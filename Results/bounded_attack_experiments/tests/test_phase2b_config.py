import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from phase2b_config import (
    ARCHITECTURES,
    CONDITIONS,
    DERIVED_STAT_SUFFIXES,
    EXPECTED_EVALUATIONS,
    EXPECTED_FAMILIES,
    MASTER_SEED,
    MODALITIES,
    MODEL_SEEDS,
    RADIO_SOURCE_KPIS,
    REALIZATIONS,
    SEVERITY_COUNTS,
    AttackConfig,
    calculate_frozen_evaluation_count,
    calculate_valid_evaluation_count,
    condition_modality,
    get_config,
    load_configs,
    load_registry,
)
from phase2b_test_utils import NETWORK_BASE


class Phase2BConfigurationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()
        cls.configs = load_configs(registry=cls.registry)

    def test_exactly_twelve_unique_configurations_are_loaded(self):
        self.assertEqual(len(self.configs), 12)
        ids = [config.config_id for config in self.configs]
        self.assertEqual(ids, [f"C{index:02d}" for index in range(1, 13)])
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_configuration_matches_frozen_grid(self):
        for config in self.configs:
            with self.subTest(config=config.config_id):
                self.assertEqual(config.family, EXPECTED_FAMILIES[config.config_id])
                self.assertEqual(len(config.severity_ids), SEVERITY_COUNTS[config.config_id])
                self.assertEqual(config.expected_evaluations, EXPECTED_EVALUATIONS[config.config_id])
                self.assertTrue(set(config.model_conditions).issubset(CONDITIONS))
                self.assertTrue(config.features)
                self.assertTrue(config.stream_namespaces)

    def test_harness_dimensions_are_frozen(self):
        self.assertEqual(ARCHITECTURES, ("mlp", "cnn", "lstm", "gru", "resmlp", "ft_transformer"))
        self.assertEqual(MODALITIES, ("network", "radio", "multimodal"))
        self.assertEqual(MODEL_SEEDS, (101, 202, 303, 404, 505))
        self.assertEqual(len(CONDITIONS), 5)
        self.assertEqual(REALIZATIONS, tuple(f"r{index:02d}" for index in range(1, 6)))
        self.assertEqual(MASTER_SEED, 20260)

    def test_registry_supports_every_configured_feature(self):
        for config in self.configs:
            modality = "network" if config.config_id in {"C01", "C03", "C05", "C06", "C09", "C11"} else "radio" if config.config_id != "C12" else None
            features = [name for name in config.features]
            if config.config_id == "C12":
                network_features = [name for name in features if name in self.registry.feature_order["network"]]
                radio_features = [name for name in features if name in self.registry.feature_order["radio"]]
                self.registry.assert_supported(network_features, "network")
                self.registry.assert_supported(radio_features, "radio")
            else:
                self.registry.assert_supported(features, modality)

    def test_unsupported_features_are_rejected(self):
        with self.assertRaises(KeyError):
            self.registry.assert_supported(["not_a_registered_feature"])
        self.assertTrue(set(NETWORK_BASE) == set(self.registry.feature_order["network"]))

    def test_c12_serializes_exact_network_and_radio_features(self):
        config = get_config("C12", self.configs)
        expected_network = ("pkts", "bytes", "tcp_payload_mean", "udp_len_mean")
        expected_radio = tuple(
            f"{kpi}_{suffix}" for kpi in ("rsrq", "pcmax", "pucchSnr") for suffix in DERIVED_STAT_SUFFIXES
        )
        self.assertEqual(config.network_features, expected_network)
        self.assertEqual(config.radio_features, expected_radio)
        self.assertEqual(config.source_kpis, ("rsrq", "pcmax", "pucchSnr"))
        self.assertEqual(config.features, expected_network + expected_radio)
        self.assertNotIn("udp_payload_mean", config.features)
        serialized = config.as_dict()
        restored = AttackConfig.from_dict(serialized)
        self.assertEqual(restored, config)
        self.assertEqual(restored.as_dict(), serialized)
        self.registry.assert_supported(restored.network_features, "network")
        self.registry.assert_supported(restored.radio_features, "radio")

    def test_serialized_configuration_rejects_mismatched_feature_groups(self):
        payload = get_config("C12", self.configs).as_dict()
        payload["network_features"] = list(payload["network_features"][:-1])
        with self.assertRaises(ValueError):
            AttackConfig.from_dict(payload)
        payload = get_config("C12", self.configs).as_dict()
        payload["radio_features"] = list(payload["radio_features"])
        payload["radio_features"][0] = payload["network_features"][0]
        with self.assertRaises(ValueError):
            AttackConfig.from_dict(payload)

    def test_evaluation_counts_are_calculated_from_condition_semantics(self):
        frozen = calculate_frozen_evaluation_count(self.configs)
        valid = calculate_valid_evaluation_count(self.configs)
        self.assertEqual(frozen, 3 * valid)
        self.assertEqual(valid, 10950)
        self.assertEqual(frozen - valid, 21900)
        self.assertTrue(all(condition_modality(value) in MODALITIES for value in CONDITIONS))
        for config in self.configs:
            for condition in config.model_conditions:
                self.assertIn(condition_modality(condition), MODALITIES)


    def test_serialized_config_rejects_duplicate_features(self):
        payload = get_config("C12", self.configs).as_dict()
        payload["network_features"] = list(payload["network_features"]) + [payload["network_features"][0]]
        with self.assertRaisesRegex(ValueError, "duplicate network_features"):
            AttackConfig.from_dict(payload)

    def test_serialized_config_rejects_duplicate_severities_and_conditions(self):
        payload = get_config("C01", self.configs).as_dict()
        payload["severity_ids"] = list(payload["severity_ids"]) + [payload["severity_ids"][0]]
        with self.assertRaisesRegex(ValueError, "duplicate severity_ids"):
            AttackConfig.from_dict(payload)
        payload = get_config("C01", self.configs).as_dict()
        payload["model_conditions"] = list(payload["model_conditions"]) + [payload["model_conditions"][0]]
        with self.assertRaisesRegex(ValueError, "duplicate model_conditions"):
            AttackConfig.from_dict(payload)

    def test_serialized_config_rejects_unsupported_features(self):
        payload = get_config("C01", self.configs).as_dict()
        payload["features"] = list(payload["features"]) + ["not_registered"]
        payload["network_features"] = list(payload["network_features"]) + ["not_registered"]
        with self.assertRaisesRegex(ValueError, "invalid network feature group"):
            AttackConfig.from_dict(payload)

    def test_serialized_config_rejects_incorrect_modality_and_target_block(self):
        payload = get_config("C01", self.configs).as_dict()
        payload["modality"] = "radio"
        with self.assertRaisesRegex(ValueError, "does not match target block"):
            AttackConfig.from_dict(payload)
        payload = get_config("C01", self.configs).as_dict()
        payload["target_block"] = "radio"
        with self.assertRaisesRegex(ValueError, "target block disagrees with radio"):
            AttackConfig.from_dict(payload)

    def test_serialized_config_rejects_invalid_c12_feature_groups(self):
        payload = get_config("C12", self.configs).as_dict()
        payload["network_features"] = [
            payload["network_features"][0],
            payload["network_features"][1],
            payload["network_features"][2],
            "rsrq_mean",
        ]
        with self.assertRaisesRegex(ValueError, "C12 network feature group"):
            AttackConfig.from_dict(payload)
        payload = get_config("C12", self.configs).as_dict()
        payload["radio_features"] = list(payload["radio_features"][:-1])
        with self.assertRaisesRegex(ValueError, "C12 radio feature group"):
            AttackConfig.from_dict(payload)

    def test_serialized_config_must_match_frozen_registry(self):
        payload = get_config("C01", self.configs).as_dict()
        payload["title"] = "tampered title"
        with self.assertRaisesRegex(ValueError, "differs from the frozen registry"):
            AttackConfig.from_dict(payload)


if __name__ == "__main__":
    unittest.main()
