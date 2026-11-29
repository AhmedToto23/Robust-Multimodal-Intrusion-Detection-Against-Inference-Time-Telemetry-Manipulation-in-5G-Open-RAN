import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from attack_rng import DESIGN_VERSION, STREAM_NAMES, make_generator, make_seed_spec, reproducible_metadata, seed_from_spec, stable_seed


class AttackRngTests(unittest.TestCase):
    def setUp(self):
        self.base = dict(
            master_seed=20260,
            family="bounded_additive",
            config_id="C01",
            severity_id="s10",
            realization_id="r01",
            modality="network",
            target_block="network",
            stream_namespace="subset",
        )

    def test_same_spec_produces_same_seed_and_draws(self):
        spec_a = make_seed_spec(**self.base)
        spec_b = make_seed_spec(**self.base)
        self.assertEqual(seed_from_spec(spec_a), seed_from_spec(spec_b))
        np_a = make_generator(spec_a).uniform(size=5)
        np_b = make_generator(spec_b).uniform(size=5)
        self.assertTrue((np_a == np_b).all())

    def test_seed_is_within_uint32_range(self):
        spec = make_seed_spec(**self.base)
        seed = seed_from_spec(spec)
        self.assertGreaterEqual(seed, 0)
        self.assertLess(seed, 2**32)

    def test_every_domain_component_changes_the_seed(self):
        changes = {
            "master_seed": 20261,
            "family": "bounded_multiplicative",
            "config_id": "C02",
            "severity_id": "s20",
            "realization_id": "r02",
            "modality": "multimodal",
            "target_block": "both",
            "stream_namespace": "direction",
        }
        base_seed = seed_from_spec(make_seed_spec(**self.base))
        for key, value in changes.items():
            kwargs = dict(self.base)
            kwargs[key] = value
            if key == "modality":
                kwargs["target_block"] = "both"
            with self.subTest(key=key):
                self.assertNotEqual(base_seed, seed_from_spec(make_seed_spec(**kwargs)))

    def test_design_version_is_part_of_domain(self):
        spec_v2 = make_seed_spec(**self.base, design_version="phase2a.v2")
        self.assertNotEqual(seed_from_spec(make_seed_spec(**self.base)), seed_from_spec(spec_v2))
        self.assertEqual(spec_v2.design_version, "phase2a.v2")

    def test_model_seed_and_architecture_are_rejected(self):
        with self.assertRaises(ValueError):
            make_seed_spec(**self.base, model_seed=7)
        with self.assertRaises(ValueError):
            make_seed_spec(**self.base, architecture="mlp")

    def test_namespace_validation_allows_only_declared_streams(self):
        kwargs = dict(self.base)
        kwargs["stream_namespace"] = "noise_legacy"
        with self.assertRaises(ValueError):
            make_seed_spec(**kwargs)
        self.assertIn("subset", STREAM_NAMES)
        self.assertIn("direction", STREAM_NAMES)
        self.assertIn("correlation", STREAM_NAMES)
        for namespace in STREAM_NAMES:
            kwargs = dict(self.base)
            kwargs["stream_namespace"] = namespace
            self.assertEqual(make_seed_spec(**kwargs).stream_namespace, namespace)

    def test_metadata_contains_all_components_and_exclusions(self):
        spec = make_seed_spec(**self.base)
        metadata = reproducible_metadata(spec)
        for key in self.base:
            self.assertIn(key, metadata)
        self.assertEqual(metadata["design_version"], DESIGN_VERSION)
        self.assertEqual(metadata["domain"], "attack")
        self.assertIn("stable_seed", metadata)
        self.assertIn("seed_preimage", metadata)
        self.assertEqual(
            metadata["excluded_inputs"],
            {
                "test_labels": False,
                "model_predictions": False,
                "model_architecture": False,
                "model_seed": False,
            },
        )

    def test_stable_seed_normalizes_none_and_booleans(self):
        self.assertEqual(stable_seed("a", None), stable_seed("a", None))
        self.assertNotEqual(stable_seed("a", None), stable_seed("a", "null"))
        self.assertEqual(stable_seed("a", True), stable_seed("a", True))
        self.assertNotEqual(stable_seed("a", True), stable_seed("a", "bool:true"))
        self.assertNotEqual(stable_seed("a", False), stable_seed("a", "false"))
        self.assertNotEqual(stable_seed("a", 1), stable_seed("a", "1"))


if __name__ == "__main__":
    unittest.main()
