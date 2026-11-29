import sys
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from attack_executors import (
    MASTER_SEED,
    PROTOCOL_SHARE_FEATURES,
    _Context as AttackContext,
    _base_metadata,
    _repair_relationship_ordering,
    execute_attack,
    validate_multimodal_alignment,
)
from phase2b_config import get_config, load_configs, load_registry
from phase2b_test_utils import make_synthetic_input
from preprocessing import ROUNDTRIP_REL_TOLERANCE, apply_preprocessing, load_frozen_preprocessing, roundtrip_audit


class Phase2B3RemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()
        cls.configs = load_configs(registry=cls.registry)

    def setUp(self):
        self.attack_input = make_synthetic_input(self.registry)

    def execute(self, config_id, attack_input=None, severity_id=None):
        config = get_config(config_id, self.configs)
        return execute_attack(
            config_id,
            severity_id or config.severity_ids[0],
            "r01",
            attack_input or self.attack_input,
            configs=self.configs,
            registry=self.registry,
        )

    def test_frozen_preprocessing_matches_registry_and_roundtrips(self):
        frozen = load_frozen_preprocessing()
        for block in ("network", "radio"):
            self.assertEqual(list(frozen[block]["feature_names"]), list(self.registry.feature_order[block]))
        names = self.attack_input.feature_names["network"]
        values = self.attack_input.values["network"]
        standardized = apply_preprocessing(values, names, "network")
        self.assertEqual(standardized.dtype, np.float32)
        self.assertTrue(np.isfinite(standardized).all())
        audit = roundtrip_audit(values, names, "network", "raw")
        self.assertTrue(audit["roundtrip_ok"])
        self.assertIn("training rows only", audit["preprocessing_transform"])

    def test_raw_and_model_feature_spaces_share_the_same_raw_attack(self):
        raw_result = self.execute("C01", severity_id="s10")
        standardized = {
            block: apply_preprocessing(values, self.attack_input.feature_names[block], block)
            for block, values in self.attack_input.values.items()
        }
        model_input = replace(self.attack_input, values=standardized, feature_space="model")
        model_result = self.execute("C01", attack_input=model_input, severity_id="s10")
        for block in self.attack_input.values:
            np.testing.assert_allclose(
                raw_result.raw_values[block],
                model_result.raw_values[block],
                rtol=ROUNDTRIP_REL_TOLERANCE,
                atol=ROUNDTRIP_REL_TOLERANCE,
                equal_nan=True,
            )
            expected = apply_preprocessing(model_result.raw_values[block], self.attack_input.feature_names[block], block)
            np.testing.assert_allclose(model_result.values[block], expected, rtol=0, atol=1e-6)
            self.assertEqual(model_result.values[block].dtype, np.float32)
        self.assertEqual(model_result.feature_space, "model")
        self.assertEqual(model_result.output_feature_space, "standardized_zscore")
        self.assertEqual(model_result.metadata["input_feature_space"], "model")
        self.assertEqual(model_result.metadata["attack_domain"], "raw")
        self.assertFalse(model_result.metadata["validation_status"]["ok"] is False)

    def test_ambiguous_feature_space_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "feature_space"):
            execute_attack(
                "C01",
                "s10",
                "r01",
                replace(self.attack_input, feature_space="ambiguous"),
                configs=self.configs,
                registry=self.registry,
            )

    def test_c12_alignment_rejects_pairs_without_independent_mapping(self):
        paired_only = replace(
            self.attack_input,
            scenario_ids=None,
            row_index=None,
            radio_records=None,
            radio_scenario_ids=None,
            radio_row_index=None,
            radio_mapping_verified=False,
            radio_mapping_validation=None,
        )
        result = validate_multimodal_alignment(paired_only)
        self.assertFalse(result["ok"])
        self.assertTrue(result["checks"]["paired_ids_match"])
        self.assertFalse(result["checks"]["independent_mapping_evidence_present"])
        self.assertFalse(result["checks"]["radio_mapping_flag_verified"])

    def test_c12_alignment_rejects_reversed_relative_order_from_records(self):
        records = self.attack_input.radio_records.copy()
        records.loc[records["radio_window_id"] == "S1@1", "timestamp_s"] = 3
        records.loc[records["radio_window_id"] == "S1@3", "timestamp_s"] = 1
        records.loc[records["radio_window_id"] == "S2@5", "timestamp_s"] = 7
        records.loc[records["radio_window_id"] == "S2@7", "timestamp_s"] = 5
        inconsistent = replace(self.attack_input, radio_records=records, radio_scenario_ids=None, radio_row_index=None)
        result = validate_multimodal_alignment(inconsistent)
        self.assertFalse(result["ok"])
        self.assertFalse(result["checks"]["within_scenario_relative_order_consistent"])

    def test_report_filter_excludes_rows_outside_target_windows(self):
        extra = self.attack_input.radio_records.iloc[-1].copy()
        extra["radio_window_id"] = "SX@999"
        extra["scenario"] = "SX"
        extra["timestamp_s"] = 999
        records = pd.concat([self.attack_input.radio_records, pd.DataFrame([extra])], ignore_index=True)
        result = self.execute("C07", attack_input=replace(self.attack_input, radio_records=records))
        report_filter = result.metadata["radio_report_filter"]
        self.assertEqual(report_filter["total_record_rows"], len(records))
        self.assertEqual(report_filter["excluded_window_count"], 1)
        self.assertEqual(report_filter["excluded_record_rows"], 1)
        self.assertIn("SX@999", report_filter["excluded_window_ids"])

    def test_kpi_specific_streams_are_recorded_as_child_streams(self):
        result = self.execute("C07")
        streams = result.metadata["rng_streams"]
        self.assertIn("subset__radio", streams)
        self.assertIn("subset__radio__report_row_subset__kpi_dlMcs", streams)
        child = streams["subset__radio__report_row_subset__kpi_dlMcs"]
        self.assertEqual(child["derivation"], "domain_separated_child_of_frozen_stream")
        self.assertEqual(child["purpose"], "report_row_subset")
        self.assertNotEqual(child["child_seed"], streams["subset__radio"]["stable_seed"])

    def test_relationship_repair_is_scoped_to_attacked_records(self):
        config = get_config("C01", self.configs)
        values = {block: array.copy() for block, array in self.attack_input.values.items()}
        context = AttackContext(
            config=config,
            severity_id="s10",
            realization_id="r01",
            master_seed=MASTER_SEED,
            registry=self.registry,
            attack_input=self.attack_input,
            values=values,
            original_values={block: array.copy() for block, array in values.items()},
            metadata=_base_metadata(config, "s10", "r01", MASTER_SEED, self.attack_input),
        )
        names = list(self.attack_input.feature_names["network"])
        min_column = names.index("min_len")
        values["network"][0, min_column] = 300.0
        values["network"][1, min_column] = 300.0
        context.metadata["_modified_record_set"] = [self.attack_input.sample_ids["network"][1]]
        repaired = _repair_relationship_ordering(context, values)
        self.assertEqual(repaired["network"][0, min_column], 300.0)
        self.assertLess(repaired["network"][1, min_column], 300.0)
        self.assertIn("restored only on records modified", context.metadata["support_notes"][-1])

    def test_c05_preserves_four_share_semantics_without_grok_constraint(self):
        result = self.execute("C05")
        names = list(result.feature_names["network"])
        values = result.raw_values["network"]
        share_columns = [names.index(name) for name in PROTOCOL_SHARE_FEATURES]
        np.testing.assert_allclose(values[:, share_columns].sum(axis=1), 1.0, rtol=0, atol=1e-9)
        grok_column = names.index("gtp_frac")
        np.testing.assert_allclose(values[:, grok_column], self.attack_input.values["network"][:, grok_column], rtol=0, atol=1e-9)
        self.assertFalse(np.allclose(values[:, share_columns + [grok_column]].sum(axis=1), 1.0))

    def test_integer_and_boolean_semantics_are_preserved_in_raw_domain(self):
        names = list(self.attack_input.feature_names["network"])
        integer_columns = [names.index(name) for name in ("pkts", "n_src", "n_dst", "n_sport", "n_dport")]
        for config_id in ("C01", "C04"):
            result = self.execute(config_id)
            values = result.raw_values["network"]
            for column in integer_columns:
                np.testing.assert_allclose(values[:, column], np.rint(values[:, column]), rtol=0, atol=0)
