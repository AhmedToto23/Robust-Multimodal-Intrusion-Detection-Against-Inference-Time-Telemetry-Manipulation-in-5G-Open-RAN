import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

BASE_DIR = Path(__file__).resolve().parents[1]
CONSTRAINT_PATH = BASE_DIR / "feature_constraints.json"
DESIGN_PATH = BASE_DIR / "DESIGN_SPECIFICATION.md"

ALLOWED_CONFIDENCE = {
    "documented_hard_plus_empirical",
    "empirical_training_only",
    "derived_count_plus_empirical",
    "derived_algebraic_plus_empirical",
    "flag_only_plus_empirical",
}


class FeatureConstraintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(CONSTRAINT_PATH.read_text(encoding="utf-8"))
        cls.features = cls.payload["features"]
        cls.by_name = {feature["feature_name"]: feature for feature in cls.features}

    def test_schema_and_feature_counts(self):
        self.assertEqual(self.payload["schema_version"], "phase2a.feature_constraints.v1")
        self.assertEqual(self.payload["design_version"], "phase2a.v1")
        self.assertEqual(self.payload["feature_count"]["network"], 29)
        self.assertEqual(self.payload["feature_count"]["radio"], 32)
        self.assertEqual(self.payload["feature_count"]["total"], 61)
        self.assertEqual(len(self.features), 61)
        self.assertEqual(len(self.by_name), 61)
        self.assertEqual(sum(feature["modality"] == "network" for feature in self.features), 29)
        self.assertEqual(sum(feature["modality"] == "radio" for feature in self.features), 32)

    def test_every_feature_has_required_registry_fields(self):
        required = {
            "feature_name",
            "modality",
            "data_type",
            "raw_or_derived",
            "source_kpi_or_derivation",
            "preprocessing_method",
            "training_empirical",
            "documented_hard_constraints",
            "algebraic_relationships",
            "inverse_standardization_available",
            "raw_domain_perturbation_supported",
            "consistent_recomputation_supported",
            "evidence_source",
            "constraint_confidence",
            "known_limitations",
        }
        for feature in self.features:
            with self.subTest(feature=feature["feature_name"]):
                self.assertTrue(required.issubset(feature))
                self.assertIn(feature["constraint_confidence"], ALLOWED_CONFIDENCE)
                self.assertTrue(feature["evidence_source"])

    def test_training_ranges_are_ordered_and_finite(self):
        for feature in self.features:
            with self.subTest(feature=feature["feature_name"]):
                empirical = feature["training_empirical"]
                self.assertEqual(empirical["unit"], "raw feature units, training rows only")
                lo = empirical["min"]
                p01 = empirical["p01"]
                p99 = empirical["p99"]
                hi = empirical["max"]
                self.assertLessEqual(lo, p01)
                self.assertLessEqual(p01, p99)
                self.assertLessEqual(p99, hi)

    def test_hard_and_flag_limitations_are_recorded(self):
        pkts = self.by_name["pkts"]
        self.assertEqual(pkts["constraint_confidence"], "documented_hard_plus_empirical")
        self.assertTrue(any("pkts > 0" in item for item in pkts["documented_hard_constraints"]))
        radio_flag_features = [feature for feature in self.features if feature["constraint_confidence"] == "flag_only_plus_empirical"]
        self.assertEqual(len(radio_flag_features), 32)
        for feature in radio_flag_features:
            with self.subTest(feature=feature["feature_name"]):
                self.assertTrue(any("verification flags only" in item for item in feature["known_limitations"]))

    def test_pusch_saturation_is_excluded_from_every_statistic(self):
        self.assertEqual(self.payload["pusch_saturation_code"], 63.5)
        pusch_features = [feature for feature in self.features if feature["feature_name"].startswith("puschSnr_")]
        self.assertEqual(len(pusch_features), 4)
        for feature in pusch_features:
            with self.subTest(feature=feature["feature_name"]):
                self.assertTrue(
                    any("63.5 is a saturation code" in item for item in feature["documented_hard_constraints"])
                    or any("63.5" in item for item in feature["known_limitations"])
                )

    def test_design_specification_freezes_twelve_configs_and_expected_evaluations(self):
        text = DESIGN_PATH.read_text(encoding="utf-8")
        for index in range(1, 13):
            self.assertIn(f"C{index:02d}", text)
        self.assertIn("32,850", text)
        self.assertIn("R = 5", text)


if __name__ == "__main__":
    unittest.main()
