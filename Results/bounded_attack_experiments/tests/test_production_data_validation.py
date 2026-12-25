import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from attack_executors import execute_attack
from phase2b_config import load_configs, load_registry
from phase2b_test_utils import make_synthetic_input
from production_data_validation import (
    ProductionDataValidationError,
    validate_attack_input_mapping,
    validate_production_data,
    validate_radio_mapping,
)


class ProductionDataValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()
        cls.configs = load_configs(registry=cls.registry)

    def test_actual_frozen_datasets_validate_without_inference(self):
        result = validate_production_data()
        self.assertEqual(result.status, "VERIFIED")
        self.assertTrue(result.ok)
        self.assertTrue(all(result.checks.values()))
        self.assertEqual(result.errors, ())
        self.assertTrue(result.metadata["radio_mapping"]["checks"]["scenario_timestamp_consistent"])
        self.assertEqual(result.metadata["radio_mapping"]["target_count"], 4139)

    def test_radio_mapping_validation_rejects_scenario_mismatch(self):
        attack_input = make_synthetic_input(self.registry)
        records = attack_input.radio_records.copy()
        first_id = str(records.iloc[0]["radio_window_id"])
        records.loc[records["radio_window_id"] == first_id, "scenario"] = "MISMATCH"
        result = validate_radio_mapping(records, attack_input.sample_ids["radio"])
        self.assertFalse(result.ok)
        expected = "radio records disagree with scenario@timestamp encoded in radio_window_id"
        self.assertTrue(any(error.startswith(expected) for error in result.errors), result.errors)
        with self.assertRaises(ProductionDataValidationError):
            result.require_verified()

    def test_trusted_flag_does_not_override_independent_mapping_validation(self):
        attack_input = make_synthetic_input(self.registry)
        records = attack_input.radio_records.copy()
        first_id = str(records.iloc[0]["radio_window_id"])
        records.loc[records["radio_window_id"] == first_id, "timestamp_s"] += 99
        poisoned = replace(
            attack_input,
            radio_records=records,
            radio_mapping_verified=True,
        )
        self.assertTrue(poisoned.radio_mapping_verified)
        result = validate_attack_input_mapping(records, poisoned.sample_ids["radio"])
        self.assertFalse(result.ok)
        with self.assertRaises(ValueError):
            execute_attack("C07", "d1", "r01", poisoned, configs=self.configs, registry=self.registry)


if __name__ == "__main__":
    unittest.main()
