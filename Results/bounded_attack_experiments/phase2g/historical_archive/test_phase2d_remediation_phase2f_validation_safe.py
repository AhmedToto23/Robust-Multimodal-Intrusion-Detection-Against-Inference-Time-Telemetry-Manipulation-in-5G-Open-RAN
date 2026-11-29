from __future__ import annotations

import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from attack_executors import _integer_reconstruction_metadata, _raw_values_from_input, validate_multimodal_alignment
from evaluation_harness import EvaluationCase, build_evaluation_id
from evaluator_interface import ProductionEvaluatorAdapter
from feature_semantics import (
    INTEGER_SEMANTIC_FEATURES,
    INVERSE_ROUNDING_SAFE_FEATURES,
    INVERSE_ROUNDING_UNSAFE_FEATURES,
    NETWORK_FEATURE_SEMANTICS,
    validate_network_feature_coverage,
)
from phase2b_config import MASTER_SEED, MODEL_SEEDS, RADIO_SOURCE_KPIS, load_configs, load_registry
from perturbations import deduplicate_radio_records, radio_statistics_from_records
from preprocessing import apply_preprocessing, invert_preprocessing, load_frozen_preprocessing
from production_attack_adapter import (
    ProductionAttackInputBuilder,
    build_production_attack_input,
    multimodal_features_from_raw_values,
)
from production_data_validation import PROJECT_ROOT, RADIO_RECORDS_PATH, RADIO_WINDOWS_PATH


class _FakeRealEvaluator:
    def __init__(self):
        self.calls = []

    def predict_proba(self, case, features):
        self.calls.append((case, features))
        return np.full((features.shape[0], 2), 0.5, dtype=float)


class Phase2DRemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()
        cls.configs = load_configs()
        cls.production_input = build_production_attack_input("validation")

    def test_radio_recomputation_matches_production_windows_after_source_equivalent_dedup(self):
        records = pd.read_csv(RADIO_RECORDS_PATH, low_memory=False)
        expected = pd.read_csv(RADIO_WINDOWS_PATH, low_memory=False).set_index("radio_window_id")
        pieces = []
        first_report = None
        for kpi in RADIO_SOURCE_KPIS:
            stats, report = radio_statistics_from_records(
                records,
                value_col=kpi,
                window_col="radio_window_id",
                saturation_code=63.5 if kpi == "puschSnr" else None,
                std_ddof=0,
                deduplicate=True,
            )
            if first_report is None:
                first_report = report
            stats = stats.set_index("radio_window_id")
            pieces.append(stats[[f"{kpi}_{suffix}" for suffix in ("mean", "std", "min", "max")]])
        actual = pd.concat(pieces, axis=1)
        expected = expected[list(actual.columns)]
        self.assertEqual(actual.shape, (4590, 32))
        self.assertEqual(first_report["deduplication"]["extra_duplicate_rows"], 35)
        self.assertEqual(first_report["deduplication"]["conflicting_groups"], 0)
        delta = np.abs(actual.to_numpy(dtype=float) - expected.to_numpy(dtype=float))
        self.assertLessEqual(float(np.nanmax(delta)), 1e-9)

    def test_conflicting_duplicates_are_rejected_instead_of_silently_dropped(self):
        records = pd.DataFrame(
            {
                "scenario": ["S1", "S1"],
                "ue_id": ["ue1", "ue1"],
                "timestamp_ms": [1000, 1000],
                "file_row": [1, 2],
                "rsrq": [-10.0, -12.0],
            }
        )
        with self.assertRaisesRegex(ValueError, "ambiguous radio duplicates"):
            deduplicate_radio_records(records, payload_columns=("rsrq",))

    def test_integer_classification_covers_every_network_feature(self):
        names = list(load_frozen_preprocessing()["network"]["feature_names"])
        self.assertTrue(validate_network_feature_coverage(names))
        self.assertEqual(set(names), set(NETWORK_FEATURE_SEMANTICS))
        self.assertEqual(
            INTEGER_SEMANTIC_FEATURES,
            frozenset({"pkts", "bytes", "n_src", "n_dst", "n_sport", "n_dport"}),
        )
        self.assertIn("bytes", INVERSE_ROUNDING_UNSAFE_FEATURES)
        self.assertNotIn("bytes", INVERSE_ROUNDING_SAFE_FEATURES)

    def test_production_adapter_builds_split_locked_model_inputs_with_exact_raw_values(self):
        attack_input = self.production_input
        self.assertEqual(attack_input.feature_space, "model")
        self.assertEqual(attack_input.values["network"].shape, (635, 29))
        self.assertEqual(attack_input.values["radio"].shape, (635, 32))
        self.assertTrue(all(array.dtype == np.float32 for array in attack_input.values.values()))
        self.assertEqual(set(attack_input.values), {"network", "radio"})
        self.assertTrue(attack_input.raw_values_source.endswith("multimodal_dataset_v2.csv"))
        for block in ("network", "radio"):
            names = attack_input.feature_names[block]
            np.testing.assert_array_equal(attack_input.raw_values[block], _raw_values_from_input(attack_input, self.registry)[block])
            np.testing.assert_allclose(
                attack_input.values[block],
                apply_preprocessing(attack_input.raw_values[block], names, block),
                rtol=0,
                atol=0,
            )
        frozen = load_frozen_preprocessing()
        network_names = frozen["network"]["feature_names"]
        restored = invert_preprocessing(attack_input.values["network"], network_names, "network")
        byte_column = network_names.index("bytes")
        self.assertGreater(float(np.max(np.abs(restored[:, byte_column] - attack_input.raw_values["network"][:, byte_column]))), 0.1)
        self.assertEqual(
            _integer_reconstruction_metadata(attack_input)["source"],
            "caller_supplied_exact_raw_values",
        )
        provenance = ProductionAttackInputBuilder(partition="validation").provenance()
        self.assertEqual(provenance["partition"], "validation")
        self.assertEqual(provenance["partition_lock"], "LOCKED")
        self.assertFalse(provenance["split_unlock_attempted"])

    def test_production_adapter_rejects_split_unlock_attempt(self):
        with self.assertRaisesRegex(ValueError, "split unlocking is not supported"):
            ProductionAttackInputBuilder(partition="all")

    def test_production_c12_alignment_and_radio_mapping_are_verified(self):
        attack_input = self.production_input
        alignment = attack_input.alignment_metadata
        self.assertTrue(alignment["ok"])
        self.assertTrue(alignment["aligned_one_to_one"])
        self.assertTrue(all(alignment["checks"].values()))
        self.assertTrue(attack_input.radio_mapping_validation["ok"])
        validation = validate_multimodal_alignment(attack_input)
        self.assertTrue(validation["ok"])
        self.assertTrue(validation["production_alignment_evidence_verified"])
        self.assertEqual(validation["unverified"], [])

    def test_multimodal_assembly_is_network_then_radio_float32(self):
        assembled = multimodal_features_from_raw_values(self.production_input.raw_values)
        self.assertEqual(assembled.shape, (635, 61))
        self.assertEqual(assembled.dtype, np.float32)
        np.testing.assert_array_equal(assembled[:, :29], self.production_input.values["network"])
        np.testing.assert_array_equal(assembled[:, 29:], self.production_input.values["radio"])

    def test_production_evaluator_adapter_validates_handoff_without_tensor_loading(self):
        fake = _FakeRealEvaluator()
        adapter = ProductionEvaluatorAdapter(fake)
        case = EvaluationCase(
            architecture="mlp",
            modality="network",
            model_seed=MODEL_SEEDS[0],
            condition="network:network",
            config_id="C01",
            severity_id="s10",
            realization_id="r01",
            master_seed=MASTER_SEED,
            execution_id=build_evaluation_id("C01", "network:network", "s10", "r01", "mlp", "network", MODEL_SEEDS[0]),
        )
        scores = adapter.predict_proba(case, {"network": self.production_input.values["network"][:3]})
        self.assertEqual(scores.shape, (3, 2))
        self.assertEqual(len(fake.calls), 1)
        np.testing.assert_array_equal(scores, np.full((3, 2), 0.5))
        self.assertFalse(adapter.handoff_metadata["checkpoint_loading_performed"])
        self.assertFalse(adapter.handoff_metadata["inference_performed_by_adapter"])
        with self.assertRaisesRegex(ValueError, "feature width"):
            adapter.predict_proba(case, {"network": self.production_input.values["network"][:3, :1]})


if __name__ == "__main__":
    unittest.main()
