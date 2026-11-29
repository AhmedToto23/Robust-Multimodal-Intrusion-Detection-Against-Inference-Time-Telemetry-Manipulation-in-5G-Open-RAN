import inspect
import sys
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from attack_executors import (
    PROTOCOL_SHARE_FEATURES,
    TCP_FLAG_FEATURES,
    AttackInput,
    execute_attack,
    supported_config_ids,
)
from phase2b_config import AttackConfig, get_config, load_configs, load_registry
from phase2b_test_utils import make_synthetic_input


class Phase2BExecutorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()
        cls.configs = load_configs(registry=cls.registry)
        cls.config_by_id = {config.config_id: config for config in cls.configs}

    def test_all_twelve_configurations_dispatch_and_validate(self):
        for config in self.configs:
            with self.subTest(config=config.config_id):
                attack_input = make_synthetic_input(self.registry)
                original = {
                    block: np.array(values, copy=True)
                    for block, values in attack_input.values.items()
                }
                original_records = attack_input.radio_records.copy()
                result = execute_attack(
                    config.config_id,
                    config.severity_ids[0],
                    "r01",
                    attack_input,
                    configs=self.configs,
                    registry=self.registry,
                )
                self.assertIn(config.config_id, supported_config_ids())
                self.assertEqual(result.metadata["config_id"], config.config_id)
                self.assertTrue(result.metadata["validation_status"]["ok"])
                self.assertEqual(set(result.values), set(attack_input.values))
                for block, values in attack_input.values.items():
                    self.assertEqual(result.values[block].shape, values.shape)
                    self.assertEqual(result.sample_ids[block], attack_input.sample_ids[block])
                    self.assertEqual(result.feature_names[block], attack_input.feature_names[block])
                    self.assertTrue(np.array_equal(values, original[block]))
                self.assertTrue(attack_input.radio_records.equals(original_records))

    def test_repeated_executions_are_deterministic_and_realizations_differ(self):
        attack_input = make_synthetic_input(self.registry)
        first = execute_attack("C01", "s10", "r01", attack_input, configs=self.configs, registry=self.registry)
        second = execute_attack("C01", "s10", "r01", attack_input, configs=self.configs, registry=self.registry)
        third = execute_attack("C01", "s10", "r02", attack_input, configs=self.configs, registry=self.registry)
        self.assertTrue(np.array_equal(first.values["network"], second.values["network"]))
        self.assertEqual(first.metadata["rng_streams"], second.metadata["rng_streams"])
        self.assertNotEqual(
            first.metadata["rng_streams"]["subset__network"]["stable_seed"],
            third.metadata["rng_streams"]["subset__network"]["stable_seed"],
        )

    def test_executor_seed_does_not_depend_on_model_seed_or_architecture(self):
        parameters = inspect.signature(execute_attack).parameters
        self.assertNotIn("model_seed", parameters)
        self.assertNotIn("architecture", parameters)
        result = execute_attack("C01", "s10", "r01", make_synthetic_input(self.registry), configs=self.configs, registry=self.registry)
        for stream in result.metadata["rng_streams"].values():
            self.assertFalse(stream["excluded_inputs"]["model_architecture"])
            self.assertFalse(stream["excluded_inputs"]["model_seed"])

    def test_protocol_and_tcp_relationship_validation(self):
        c05 = execute_attack("C05", "c04", "r01", make_synthetic_input(self.registry), configs=self.configs, registry=self.registry)
        share_columns = [c05.feature_names["network"].index(name) for name in PROTOCOL_SHARE_FEATURES]
        shares = c05.raw_values["network"][:, share_columns]
        self.assertTrue(np.allclose(shares.sum(axis=1), 1.0))
        self.assertTrue(np.all(shares >= 0.0))
        c06 = execute_attack("C06", "u50", "r01", make_synthetic_input(self.registry), configs=self.configs, registry=self.registry)
        names = c06.feature_names["network"]
        flags = c06.raw_values["network"][:, [names.index(name) for name in TCP_FLAG_FEATURES]]
        tcp = c06.raw_values["network"][:, names.index("tcp_frac")]
        self.assertTrue(np.all(flags <= tcp[:, None] + 1e-9))
        self.assertTrue(np.all(flags.sum(axis=1) <= tcp + 1e-9))

    def test_radio_recompute_uses_flag_bounds_and_excludes_saturation(self):
        result = execute_attack("C08", "d005", "r01", make_synthetic_input(self.registry), configs=self.configs, registry=self.registry)
        names = result.feature_names["radio"]
        pusch = result.raw_values["radio"][:, names.index("puschSnr_mean")]
        self.assertFalse(np.any(pusch == self.registry.saturation_code))
        for record in result.metadata["bound_source_records"].values():
            self.assertFalse(record["physical_limit"])
            self.assertIn("flag", record["source"])

    def test_missingness_records_introduced_values_and_promotion(self):
        network = execute_attack("C09", "frac10", "r01", make_synthetic_input(self.registry), configs=self.configs, registry=self.registry)
        missing_record = network.metadata["primitive_records"][0]
        self.assertGreater(missing_record["introduced_missing_cells"], 0)
        self.assertEqual(missing_record["pre_existing_missing_cells"], 0)
        self.assertIsNotNone(network.metadata["requested_perturbation_fraction"])
        radio = execute_attack("C10", "k2", "r01", make_synthetic_input(self.registry), configs=self.configs, registry=self.registry)
        self.assertGreater(radio.metadata["perturbation_fractions"]["radio_missing_kpis"]["realized"], 0)

    def test_drift_requires_explicit_ordering_and_joint_ids(self):
        attack_input = make_synthetic_input(self.registry)
        result = execute_attack("C11", "s10", "r01", attack_input, configs=self.configs, registry=self.registry)
        self.assertEqual(result.metadata["drift_progress"]["scope"], "within_scenario_row_index")
        joint = execute_attack("C12", "s10", "r01", attack_input, configs=self.configs, registry=self.registry)
        self.assertEqual(joint.sample_ids["network"], attack_input.sample_ids["network"])
        self.assertEqual(joint.sample_ids["radio"], attack_input.sample_ids["radio"])
        self.assertNotEqual(
            joint.metadata["rng_streams"]["subset__network"]["stable_seed"],
            joint.metadata["rng_streams"]["subset__radio"]["stable_seed"],
        )

    def test_c12_executor_uses_serialized_configuration_features(self):
        c12 = get_config("C12", self.configs)
        serialized = AttackConfig.from_dict(c12.as_dict())
        self.assertEqual(serialized, c12)
        original = execute_attack(
            "C12",
            "s10",
            "r01",
            make_synthetic_input(self.registry),
            configs=self.configs,
            registry=self.registry,
        )
        restored = execute_attack(
            "C12",
            "s10",
            "r01",
            make_synthetic_input(self.registry),
            configs=tuple(serialized if item.config_id == "C12" else item for item in self.configs),
            registry=self.registry,
        )
        self.assertTrue(np.array_equal(original.values["network"], restored.values["network"]))
        self.assertTrue(np.array_equal(original.values["radio"], restored.values["radio"]))
        self.assertEqual(original.metadata["rng_streams"], restored.metadata["rng_streams"])

        narrowed = replace(
            c12,
            network_features=("pkts",),
            features=("pkts",) + tuple(c12.radio_features),
        )
        narrowed_result = execute_attack(
            "C12",
            "s10",
            "r01",
            make_synthetic_input(self.registry),
            configs=tuple(narrowed if item.config_id == "C12" else item for item in self.configs),
            registry=self.registry,
        )
        selection = next(
            record
            for record in narrowed_result.metadata["primitive_records"]
            if record.get("operation") == "feature_subset_selection"
        )
        self.assertEqual(selection["selected_features"], ["pkts"])

    def test_evaluation_metadata_never_changes_attack_rng_or_values(self):
        metadata = {
            "architecture": "cnn",
            "model_seed": 505,
            "evaluation_id": "case-001",
        }
        annotated = execute_attack(
            "C01",
            "s10",
            "r01",
            make_synthetic_input(self.registry),
            configs=self.configs,
            registry=self.registry,
            evaluation_id="case-001",
            evaluation_metadata=metadata,
        )
        plain = execute_attack(
            "C01",
            "s10",
            "r01",
            make_synthetic_input(self.registry),
            configs=self.configs,
            registry=self.registry,
        )
        other = execute_attack(
            "C01",
            "s10",
            "r01",
            make_synthetic_input(self.registry),
            configs=self.configs,
            registry=self.registry,
            evaluation_id="case-002",
            evaluation_metadata={"architecture": "gru", "model_seed": 404},
        )
        self.assertTrue(np.array_equal(annotated.values["network"], plain.values["network"]))
        self.assertTrue(np.array_equal(annotated.values["network"], other.values["network"]))
        self.assertEqual(annotated.metadata["rng_streams"], plain.metadata["rng_streams"])
        self.assertEqual(annotated.metadata["evaluation_metadata"], metadata)
        self.assertEqual(annotated.metadata["execution_id"], "case-001")
        self.assertEqual(annotated.metadata["evaluation_id"], "case-001")
        self.assertEqual(
            annotated.metadata["attack_execution_id"],
            plain.metadata["attack_execution_id"],
        )

    def test_invalid_inputs_fail_clearly(self):
        base = make_synthetic_input(self.registry)
        no_mapping = replace(base, radio_mapping_verified=False)
        with self.assertRaises(ValueError):
            execute_attack("C07", "d1", "r01", no_mapping, configs=self.configs, registry=self.registry)
        no_order = replace(base, row_index=None)
        with self.assertRaises(ValueError):
            execute_attack("C11", "s10", "r01", no_order, configs=self.configs, registry=self.registry)
        bad_pairing = replace(base, paired_sample_ids=[("x", "y")])
        with self.assertRaises(ValueError):
            execute_attack("C12", "s10", "r01", bad_pairing, configs=self.configs, registry=self.registry)
        bad_order = AttackInput(
            values={"network": base.values["network"]},
            feature_names={"network": list(reversed(base.feature_names["network"]))},
            sample_ids={"network": base.sample_ids["network"]},
        )
        with self.assertRaises(ValueError):
            execute_attack("C01", "s10", "r01", bad_order, configs=self.configs, registry=self.registry)


if __name__ == "__main__":
    unittest.main()
