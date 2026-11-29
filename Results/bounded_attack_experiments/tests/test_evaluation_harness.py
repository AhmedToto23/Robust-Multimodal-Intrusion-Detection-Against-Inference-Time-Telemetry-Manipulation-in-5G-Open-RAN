import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from evaluation_harness import (
    MODEL_SEEDS,
    OUTPUT_SCHEMAS,
    REQUIRED_METADATA_FIELDS,
    EvaluationCase,
    EvaluationHarness,
    HarnessConfig,
    ModelEvaluationInterface,
    build_evaluation_id,
)
from phase2b_config import (
    calculate_frozen_evaluation_count,
    calculate_valid_evaluation_count,
    condition_modality,
    load_registry,
)
from phase2b_test_utils import make_synthetic_input


class Phase2BHarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()
        cls.harness = EvaluationHarness(config=HarnessConfig())

    def test_harness_initialization_loads_no_model_modules(self):
        self.assertNotIn("torch", sys.modules)
        self.assertNotIn("tensorflow", sys.modules)
        self.assertEqual(len(self.harness.configs), 12)

    def make_case(self, **overrides):
        values = {
            "architecture": "mlp",
            "modality": "network",
            "model_seed": MODEL_SEEDS[0],
            "condition": "network:network",
            "config_id": "C01",
            "severity_id": "s10",
            "realization_id": "r01",
            "master_seed": HarnessConfig.master_seed,
            "target_block": None,
            "test_only_master_seed": False,
        }
        values.update(overrides)
        if "execution_id" not in values:
            values["execution_id"] = build_evaluation_id(
                values["config_id"],
                values["condition"],
                values["severity_id"],
                values["realization_id"],
                values["architecture"],
                values["modality"],
                values["model_seed"],
                values["master_seed"],
            )
        return EvaluationCase(**values)

    def test_configuration_expands_to_valid_semantic_combinations(self):
        cases = self.harness.expand_cases()
        valid_count = calculate_valid_evaluation_count(self.harness.configs)
        frozen_count = calculate_frozen_evaluation_count(self.harness.configs)
        independent_valid_count = sum(
            len(config.model_conditions) * len(config.severity_ids) * 6 * len(MODEL_SEEDS) * 5
            for config in self.harness.configs
        )
        self.assertEqual(len(cases), valid_count)
        self.assertEqual(valid_count, independent_valid_count)
        self.assertEqual(frozen_count, 3 * valid_count)
        self.assertEqual(len({case.execution_id for case in cases}), len(cases))
        self.assertEqual({case.architecture for case in cases}, set(HarnessConfig.architectures))
        self.assertEqual({case.modality for case in cases}, set(HarnessConfig.modalities))
        self.assertEqual({case.model_seed for case in cases}, set(MODEL_SEEDS))
        self.assertTrue(all(condition_modality(case.condition) == case.modality for case in cases))

    def test_invalid_manually_constructed_cases_are_rejected(self):
        self.assertEqual(self.make_case().modality, "network")
        invalid_cases = (
            ("config_id", {"config_id": "C99"}, "unknown configuration"),
            ("severity_id", {"severity_id": "bad"}, "severity bad"),
            ("condition", {"condition": "radio:radio"}, "condition radio:radio"),
            ("modality", {"modality": "radio"}, "model modality"),
            ("target_block", {"target_block": "radio"}, "target block radio"),
            (
                "joint_condition",
                {"condition": "multimodal:both", "modality": "multimodal", "config_id": "C01"},
                "joint condition",
            ),
            ("architecture", {"architecture": "unknown"}, "unknown architecture"),
            ("model_seed", {"model_seed": 999}, "unknown model seed"),
            ("realization", {"realization_id": "r99"}, "unknown realization"),
            ("master_seed", {"master_seed": 999}, "test-only override"),
            ("execution_id", {"execution_id": "not-a-valid-id"}, "does not match case dimensions"),
        )
        for name, overrides, message in invalid_cases:
            with self.subTest(failure=name):
                with self.assertRaisesRegex(ValueError, message):
                    self.make_case(**overrides)

    def test_explicit_test_only_master_seed_override_is_distinct_and_documented(self):
        case = self.make_case(master_seed=999, test_only_master_seed=True)
        self.assertEqual(case.master_seed, 999)
        self.assertTrue(case.test_only_master_seed)
        self.assertIn("testseed999", case.evaluation_id)
        self.assertTrue(case.as_dict()["test_only_master_seed"])

    def test_exact_integer_and_boolean_types_are_required(self):
        with self.assertRaisesRegex(ValueError, "master_seed must be an integer"):
            self.make_case(master_seed=True, execution_id="fixed-id")
        with self.assertRaisesRegex(ValueError, "master_seed must be an integer"):
            self.make_case(master_seed=1.0, execution_id="fixed-id")
        with self.assertRaisesRegex(ValueError, "test_only_master_seed must be a boolean"):
            self.make_case(test_only_master_seed=1)
        with self.assertRaisesRegex(ValueError, "test_only_master_seed is set but master_seed is the frozen seed"):
            self.make_case(test_only_master_seed=True)
        with self.assertRaisesRegex(ValueError, "master_seed must be an integer"):
            build_evaluation_id("C01", "network:network", "s10", "r01", "mlp", "network", 101, True)
        with self.assertRaisesRegex(ValueError, "harness master_seed must be an integer"):
            HarnessConfig(master_seed=True).validate()

    def test_test_only_seed_cannot_enter_normal_execution_path(self):
        case = self.make_case(master_seed=999, test_only_master_seed=True)
        with self.assertRaisesRegex(ValueError, "test-only master seed override cannot enter the normal execution path"):
            self.harness.generate_attack(case, make_synthetic_input(self.registry))
        cases = list(self.harness.expand_cases())
        cases[0] = case
        with patch.object(self.harness, "expand_cases", return_value=tuple(cases)):
            with self.assertRaisesRegex(ValueError, "test-only master seed override cannot enter the normal execution path"):
                self.harness.execution_manifest()

    def test_realization_is_shared_across_architectures_and_model_seeds(self):
        cases = [
            case
            for case in self.harness.expand_cases()
            if case.config_id == "C01"
            and case.condition == "network:network"
            and case.severity_id == "s10"
            and case.realization_id == "r01"
        ]
        first = cases[0]
        second = next(
            case
            for case in cases
            if case.architecture != first.architecture and case.model_seed != first.model_seed
        )
        first_result = self.harness.generate_attack(first, make_synthetic_input(self.registry))
        second_result = self.harness.generate_attack(second, make_synthetic_input(self.registry))
        self.assertNotEqual(first.evaluation_id, second.evaluation_id)
        self.assertEqual(first_result.metadata["rng_streams"], second_result.metadata["rng_streams"])
        self.assertTrue(
            np.array_equal(first_result.values["network"], second_result.values["network"])
        )

    def test_execution_manifest_reports_frozen_and_valid_counts(self):
        cases = self.harness.expand_cases()
        manifest = self.harness.execution_manifest()
        self.assertEqual(manifest["case_count"], len(cases))
        self.assertEqual(manifest["valid_evaluation_count"], len(cases))
        self.assertEqual(
            manifest["invalid_cartesian_combinations"],
            manifest["frozen_evaluation_count"] - manifest["valid_evaluation_count"],
        )
        self.assertTrue(manifest["case_count_matches_valid_count"])
        self.assertEqual(manifest["condition_source"], "AttackConfig.model_conditions")
        self.assertEqual(manifest["conditions"], manifest["expanded_conditions"])
        self.assertEqual(
            set(manifest["conditions"]),
            {case.condition for case in cases},
        )
        self.assertEqual(
            set(manifest["conditions"]),
            {condition for config in self.harness.configs for condition in config.model_conditions},
        )
        self.assertEqual(manifest["condition_to_modality"]["radio:radio"], "radio")

    def test_execution_manifest_rejects_case_count_mismatch(self):
        with patch("evaluation_harness.calculate_valid_evaluation_count", return_value=1):
            with self.assertRaisesRegex(
                ValueError,
                r"case count \d+ does not match frozen valid evaluation count 1",
            ):
                self.harness.execution_manifest()

    def test_alignment_validation_requires_paired_ids_for_multimodal(self):
        attack_input = make_synthetic_input(self.registry)
        checks = self.harness.validate_alignment(attack_input)
        self.assertTrue(checks["ok"])
        attack_input = replace(attack_input, paired_sample_ids=None)
        checks = self.harness.validate_alignment(attack_input)
        self.assertFalse(checks["ok"])
        self.assertFalse(checks["paired_ids_present_when_needed"])

    def test_alignment_validation_accepts_correct_pairing(self):
        checks = self.harness.validate_alignment(make_synthetic_input(self.registry))
        self.assertTrue(checks["ok"])
        self.assertEqual(checks["unverified"], [])
        self.assertTrue(checks["paired_ids_match"])
        self.assertTrue(checks["scenario_ids_agree"])
        self.assertTrue(checks["within_scenario_order_consistent"])

    def test_alignment_validation_rejects_reversed_radio_order(self):
        attack_input = make_synthetic_input(self.registry)
        reversed_input = replace(
            attack_input,
            sample_ids={
                "network": list(attack_input.sample_ids["network"]),
                "radio": list(reversed(attack_input.sample_ids["radio"])),
            },
        )
        checks = self.harness.validate_alignment(reversed_input)
        self.assertFalse(checks["ok"])
        self.assertFalse(checks["paired_ids_match"])

    def test_alignment_validation_rejects_one_mismatched_radio_id(self):
        attack_input = make_synthetic_input(self.registry)
        radio_ids = list(attack_input.sample_ids["radio"])
        radio_ids[0] = "MISMATCH@1"
        mismatched = replace(
            attack_input,
            sample_ids={
                "network": list(attack_input.sample_ids["network"]),
                "radio": radio_ids,
            },
        )
        checks = self.harness.validate_alignment(mismatched)
        self.assertFalse(checks["ok"])
        self.assertFalse(checks["paired_ids_match"])

    def test_alignment_validation_rejects_incorrect_scenario_assignment(self):
        attack_input = make_synthetic_input(self.registry)
        scenarios = list(attack_input.radio_scenario_ids)
        scenarios[0] = "OTHER"
        checks = self.harness.validate_alignment(replace(attack_input, radio_scenario_ids=scenarios))
        self.assertFalse(checks["ok"])
        self.assertFalse(checks["scenario_ids_agree"])

    def test_alignment_validation_rejects_duplicate_ids(self):
        attack_input = make_synthetic_input(self.registry)
        network_ids = list(attack_input.sample_ids["network"])
        network_ids[0] = network_ids[1]
        duplicated = replace(
            attack_input,
            sample_ids={
                "network": network_ids,
                "radio": list(attack_input.sample_ids["radio"]),
            },
        )
        checks = self.harness.validate_alignment(duplicated)
        self.assertFalse(checks["ok"])
        self.assertFalse(checks["unique_ids"])

    def test_alignment_validation_rejects_empty_inputs(self):
        attack_input = make_synthetic_input(self.registry)
        empty = replace(attack_input, sample_ids={"network": [], "radio": []})
        checks = self.harness.validate_alignment(empty)
        self.assertFalse(checks["ok"])
        self.assertFalse(checks["positive_sample_counts"])

    def test_alignment_validation_rejects_missing_pairing_metadata(self):
        attack_input = make_synthetic_input(self.registry)
        checks = self.harness.validate_alignment(replace(attack_input, paired_sample_ids=None))
        self.assertFalse(checks["ok"])
        self.assertFalse(checks["paired_ids_present_when_needed"])

    def test_attack_generation_uses_harness_dispatch_without_inference(self):
        attack_input = make_synthetic_input(self.registry)
        case = next(case for case in self.harness.expand_cases() if case.config_id == "C01")
        result = self.harness.generate_attack(case, attack_input)
        self.assertTrue(result.metadata["validation_status"]["ok"])
        self.assertNotIn("torch", sys.modules)
        self.assertIsInstance(ModelEvaluationInterface.predict_proba, object)

    def test_output_schemas_contain_required_fields(self):
        for name, fields in OUTPUT_SCHEMAS.items():
            with self.subTest(schema=name):
                self.assertTrue(fields)
                self.assertEqual(len(fields), len(set(fields)))
        metadata_fields = set(OUTPUT_SCHEMAS["attack_metadata.csv"])
        self.assertTrue(
            {
                "rng_seed",
                "rng_preimage",
                "bound_source",
                "confidence_class",
                "validation_status",
            }.issubset(metadata_fields)
        )
        self.assertIn("bound_source", metadata_fields)
        self.assertIn("confidence_class", metadata_fields)
        self.assertIn("validation_status", metadata_fields)

    def test_collected_attack_metadata_matches_schema(self):
        attack_input = make_synthetic_input(self.registry)
        case = next(case for case in self.harness.expand_cases() if case.config_id == "C01")
        result = self.harness.generate_attack(case, attack_input)
        flat = self.harness.collect_attack_metadata(result)
        for field in self.harness.output_schema("attack_metadata.csv"):
            self.assertIn(field, flat)
        self.assertEqual(flat["configuration_id"], "C01")
        self.assertEqual(flat["design_version"], result.metadata["design_version"])
        self.assertEqual(flat["evaluation_id"], case.evaluation_id)
        self.assertEqual(flat["attack_execution_id"], result.metadata["attack_execution_id"])
        self.assertEqual(flat["run_identifier"], case.evaluation_id)

    def test_flat_metadata_preserves_complete_c12_stream_and_bound_dictionaries(self):
        attack_input = make_synthetic_input(self.registry)
        case = next(case for case in self.harness.expand_cases() if case.config_id == "C12")
        result = self.harness.generate_attack(case, attack_input)
        flat = self.harness.collect_attack_metadata(result)
        streams = json.loads(flat["rng_streams_json"])
        bounds = json.loads(flat["bound_source_records_json"])
        self.assertGreater(len(streams), 1)
        self.assertGreater(len(bounds), 1)
        self.assertEqual(streams, result.metadata["rng_streams"])
        self.assertEqual(bounds, result.metadata["bound_source_records"])
        self.assertEqual(flat["rng_stream_count"], len(streams))
        self.assertEqual(flat["bound_source_record_count"], len(bounds))

    def test_flat_metadata_rejects_malformed_or_missing_provenance(self):
        case = next(case for case in self.harness.expand_cases() if case.config_id == "C01")
        result = self.harness.generate_attack(case, make_synthetic_input(self.registry))
        malformed_streams = replace(result, metadata=dict(result.metadata, rng_streams=["not-a-mapping"]))
        with self.assertRaisesRegex(ValueError, "rng_streams must be a mapping"):
            self.harness.collect_attack_metadata(malformed_streams)
        malformed_bounds = replace(
            result,
            metadata=dict(result.metadata, bound_source_records={"pkts": "not-a-mapping"}),
        )
        with self.assertRaisesRegex(ValueError, "bound_source_records\\['pkts'\\] must be a mapping"):
            self.harness.collect_attack_metadata(malformed_bounds)
        empty_streams = replace(result, metadata=dict(result.metadata, rng_streams={}))
        with self.assertRaisesRegex(ValueError, "rng_streams is empty"):
            self.harness.collect_attack_metadata(empty_streams)
        missing = dict(result.metadata)
        del missing["rng_streams"]
        with self.assertRaisesRegex(ValueError, "missing required fields"):
            self.harness.collect_attack_metadata(replace(result, metadata=missing))

    def test_provenance_collection_rejects_malformed_and_test_only_metadata(self):
        case = next(case for case in self.harness.expand_cases() if case.config_id == "C01")
        result = self.harness.generate_attack(case, make_synthetic_input(self.registry))
        malformed = replace(result, metadata=dict(result.metadata, bound_source_records="not-a-mapping"))
        with self.assertRaisesRegex(ValueError, "bound_source_records must be a mapping"):
            self.harness.collect_attack_provenance(malformed)
        test_only_metadata = dict(result.metadata)
        test_only_metadata["evaluation_metadata"] = dict(test_only_metadata["evaluation_metadata"])
        test_only_metadata["evaluation_metadata"]["test_only_master_seed"] = True
        with self.assertRaisesRegex(ValueError, "cannot be recorded as production provenance"):
            self.harness.collect_attack_provenance(replace(result, metadata=test_only_metadata))

    def test_collected_provenance_keeps_complete_joint_c12_metadata(self):
        attack_input = make_synthetic_input(self.registry)
        case = next(case for case in self.harness.expand_cases() if case.config_id == "C12")
        result = self.harness.generate_attack(case, attack_input)
        provenance = self.harness.collect_attack_provenance(result, case)
        self.assertEqual(provenance["evaluation_id"], case.evaluation_id)
        self.assertEqual(provenance["case"], case.as_dict())
        self.assertTrue(
            {"subset__network", "subset__radio", "direction__network", "correlation__radio"}.issubset(
                provenance["rng_streams"]
            )
        )
        self.assertEqual(provenance["provenance_complete"]["rng_streams"], result.metadata["rng_streams"])
        self.assertEqual(
            provenance["provenance_complete"]["bound_source_records"],
            result.metadata["bound_source_records"],
        )
        self.assertEqual(provenance["provenance_complete"]["configuration_id"], "C12")
        self.assertEqual(provenance["provenance_complete"]["target_block"], "both")


if __name__ == "__main__":
    unittest.main()
