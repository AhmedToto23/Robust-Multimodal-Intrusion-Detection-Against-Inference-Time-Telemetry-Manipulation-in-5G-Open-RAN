import sys
import unittest

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))

from metrics_aggregation import (
    PairedBatch,
    aggregate_by_model_seed,
    aggregate_paired_batch,
    binary_metrics,
    cluster_bootstrap_confidence_interval,
    multiple_comparison_correction,
    validate_paired_batch,
)


def make_batch(**overrides):
    values = {
        "clean_sample_ids": ["w1", "w2", "w3", "w4"],
        "attacked_sample_ids": ["w1", "w2", "w3", "w4"],
        "scenario_ids": ["S1", "S1", "S2", "S2"],
        "session_ids": ["session_a", "session_a", "session_b", "session_b"],
        "labels_clean": [0, 0, 1, 1],
        "labels_attacked": [0, 0, 1, 1],
        "clean_probability": [0.1, 0.8, 0.7, 0.2],
        "attacked_probability": [0.9, 0.2, 0.9, 0.1],
        "threshold": 0.5,
        "model_seed": 101,
        "config_id": "C01",
        "severity_id": "s10",
        "realization_id": "r01",
        "architecture": "mlp",
    }
    values.update(overrides)
    return PairedBatch(**values)


class MetricsAggregationTests(unittest.TestCase):
    def test_binary_metrics_records_all_denominators(self):
        result = binary_metrics([0, 0, 1, 1], [0, 1, 1, 0])
        self.assertEqual(result["confusion_matrix"], {"tn": 1, "fp": 1, "fn": 1, "tp": 1})
        self.assertEqual(result["denominators"]["accuracy"], 4)
        self.assertEqual(result["denominators"]["precision"], 2)
        self.assertEqual(result["denominators"]["recall"], 2)
        self.assertEqual(result["denominators"]["benign_fpr"], 2)
        self.assertAlmostEqual(result["accuracy"], 0.5)
        self.assertAlmostEqual(result["attack_recall"], 0.5)
        self.assertAlmostEqual(result["benign_fpr"], 0.5)
        self.assertAlmostEqual(result["macro_f1"], 0.5)

    def test_binary_metrics_handles_missing_positive_class_explicitly(self):
        result = binary_metrics([0, 0, 0], [0, 0, 0])
        self.assertEqual(result["missing_classes"], ["1"])
        self.assertIsNone(result["attack_recall"])
        self.assertEqual(result["denominators"]["attack_recall"], 0)
        self.assertEqual(result["benign_fpr"], 0.0)

    def test_paired_validation_rejects_id_reorder_and_label_mismatch(self):
        reordered = make_batch(attacked_sample_ids=["w2", "w1", "w3", "w4"])
        with self.assertRaisesRegex(ValueError, "ordering differ"):
            validate_paired_batch(reordered)
        relabeled = make_batch(labels_attacked=[0, 0, 1, 0])
        with self.assertRaisesRegex(ValueError, "labels differ"):
            validate_paired_batch(relabeled)

    def test_aggregate_paired_batch_calculates_degradation_and_group_summaries(self):
        result = aggregate_paired_batch(make_batch())
        self.assertEqual(result["status"], "VERIFIED WITH LIMITATIONS")
        self.assertEqual(result["validation"]["sample_count"], 4)
        self.assertEqual(result["paired_sample_comparisons"]["prediction_change_count"], 2)
        self.assertEqual(result["paired_sample_comparisons"]["benign_to_attack_count"], 1)
        self.assertEqual(result["paired_sample_comparisons"]["attack_to_benign_count"], 1)
        self.assertIn("accuracy", result["degradation_attacked_minus_clean"])
        self.assertEqual(len(result["per_scenario_session"]), 2)
        self.assertTrue(all(item["sample_count"] == 2 for item in result["per_scenario_session"]))
        self.assertIn("not an independent scenario-level observation", result["per_scenario_session"][0]["independence_note"])

    def test_per_seed_aggregation_separates_seed_variability(self):
        seed_101 = make_batch(model_seed=101)
        seed_202 = make_batch(model_seed=202, clean_probability=[0.2, 0.7, 0.6, 0.3], attacked_probability=[0.8, 0.3, 0.8, 0.2])
        result = aggregate_by_model_seed([seed_101, seed_202])
        self.assertEqual([item["model_seed"] for item in result["per_seed"]], [101, 202])
        self.assertTrue(all(item["sample_count"] == 4 for item in result["per_seed"]))
        self.assertIn("scenario variability", result["seed_variability_note"])

    def test_cluster_bootstrap_requires_independent_groups(self):
        insufficient = cluster_bootstrap_confidence_interval({"S1": 0.5}, confidence_level=0.95, n_bootstraps=10, seed=7)
        self.assertEqual(insufficient["status"], "UNVERIFIED")
        self.assertIsNone(insufficient["confidence_interval"])
        sufficient = cluster_bootstrap_confidence_interval(
            {"S1": 0.4, "S2": 0.6, "S3": 0.8},
            confidence_level=0.95,
            n_bootstraps=50,
            seed=7,
        )
        self.assertEqual(sufficient["status"], "VERIFIED WITH LIMITATIONS")
        self.assertEqual(sufficient["group_count"], 3)
        self.assertEqual(len(sufficient["confidence_interval"]), 2)

    def test_multiple_comparison_correction_requires_approved_method(self):
        p_values = {"h1": 0.01, "h2": 0.04, "h3": 0.03}
        holm = multiple_comparison_correction(p_values, "holm", ("holm", "bonferroni"))
        self.assertEqual(holm["adjusted_p_values"], {"h1": 0.03, "h2": 0.06, "h3": 0.06})
        bonferroni = multiple_comparison_correction(p_values, "bonferroni", ("holm", "bonferroni"))
        self.assertEqual(bonferroni["adjusted_p_values"], {"h1": 0.03, "h2": 0.12, "h3": 0.09})
        with self.assertRaisesRegex(ValueError, "not approved"):
            multiple_comparison_correction(p_values, "holm", ("bonferroni",))


if __name__ == "__main__":
    unittest.main()
