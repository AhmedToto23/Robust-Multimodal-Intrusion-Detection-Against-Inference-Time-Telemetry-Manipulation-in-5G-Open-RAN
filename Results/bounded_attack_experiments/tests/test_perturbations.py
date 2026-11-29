import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from perturbations import (
    bounded_additive,
    bounded_missingness,
    bounded_multiplicative,
    fraction_clip_projection,
    integer_preserving_perturbation,
    min_mean_max_ordering_check,
    protocol_share_normalization,
    radio_statistics_from_records,
    tcp_flag_consistency_check,
    validate_feature_order,
)


class PerturbationTests(unittest.TestCase):
    def test_bounded_additive_respects_bounds_and_preserves_unselected_values(self):
        values = np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]])
        mask = np.array([[True, False], [False, True], [True, False]])
        result = bounded_additive(
            values=values,
            mask=mask,
            lower=np.array([0.0, 0.0]),
            upper=np.array([10.0, 10.0]),
            magnitude=5.0,
            direction=np.array([[-1.0, 1.0], [1.0, 1.0], [-1.0, 1.0]]),
            feature_names=["a", "b"],
            sample_ids=["w0", "w1", "w2"],
        )
        expected = np.array([[0.0, 2.0], [3.0, 9.0], [0.0, 6.0]])
        self.assertTrue(np.array_equal(result.values, expected))
        self.assertEqual(result.record["selected_features"], ["a", "b"])
        self.assertEqual(result.record["modified_records"], ["w0", "w1", "w2"])
        self.assertEqual(result.record["selected_count"], 3)

    def test_bounded_multiplicative_preserves_integer_dtype_and_bounds(self):
        values = np.array([[10, 20], [30, 40]], dtype=np.int64)
        mask = np.array([[True, False], [False, True]])
        result = bounded_multiplicative(
            values=values,
            mask=mask,
            factor=1.5,
            lower=0,
            upper=45,
            integer=True,
        )
        expected = np.array([[15, 20], [30, 45]], dtype=np.int64)
        self.assertTrue(np.array_equal(result.values, expected))
        self.assertEqual(result.values.dtype, np.dtype("int64"))

    def test_integer_preserving_perturbation_rounds_delta(self):
        result = integer_preserving_perturbation(
            values=np.array([10, 20, 30], dtype=np.int64),
            mask=np.array([True, True, False]),
            delta=np.array([1.6, -1.4, 100.0]),
            lower=0,
            upper=100,
        )
        self.assertTrue(np.array_equal(result.values, np.array([12, 19, 30], dtype=np.int64)))

    def test_bounded_missingness_sets_nan_and_records_samples(self):
        values = np.array([[1.0, 2.0], [3.0, 4.0]])
        mask = np.array([[True, False], [False, True]])
        result = bounded_missingness(
            values=values,
            mask=mask,
            feature_names=["x", "y"],
            sample_ids=["s0", "s1"],
        )
        self.assertTrue(np.isnan(result.values[0, 0]))
        self.assertTrue(np.isnan(result.values[1, 1]))
        self.assertEqual(result.values[0, 1], 2.0)
        self.assertEqual(result.values[1, 0], 3.0)
        self.assertEqual(result.record["modified_records"], ["s0", "s1"])
        self.assertEqual(result.record["missing_value"], "NaN")

    def test_fraction_clip_projection_clips_and_preserves_nan_when_requested(self):
        values = np.array([[-0.2, 0.5], [1.4, np.nan]])
        result = fraction_clip_projection(values, handle_nan="preserve")
        self.assertTrue(np.array_equal(result.values[:1], np.array([[0.0, 0.5]])))
        self.assertEqual(result.values[1, 0], 1.0)
        self.assertTrue(np.isnan(result.values[1, 1]))
        self.assertEqual(result.record["nan_count"], 1)
        with self.assertRaises(ValueError):
            fraction_clip_projection(values, handle_nan="raise")

    def test_protocol_share_normalization_sums_to_one(self):
        shares = np.array([[0.80, 0.10, 0.10], [0.50, 0.30, 0.20]])
        result = protocol_share_normalization(
            shares=shares,
            rng=np.random.default_rng(91),
            weight=0.5,
            concentration=[8.0, 8.0, 8.0],
            feature_names=["tcp_frac", "udp_frac", "icmp_frac"],
        )
        sums = result.values.sum(axis=1)
        self.assertTrue(np.allclose(sums, 1.0))
        self.assertTrue(np.all(result.values >= 0.0))
        self.assertEqual(result.record["selected_features"], ["tcp_frac", "udp_frac", "icmp_frac"])
        self.assertFalse(np.array_equal(result.values, shares))

    def test_tcp_flag_consistency_check_accepts_and_rejects(self):
        valid = tcp_flag_consistency_check(np.array([[0.05, 0.02]]), np.array([0.10]))
        invalid_sum = tcp_flag_consistency_check(np.array([[0.08, 0.08]]), np.array([0.10]))
        invalid_cap = tcp_flag_consistency_check(np.array([[0.12, 0.01]]), np.array([0.10]))
        self.assertTrue(valid["ok"])
        self.assertFalse(invalid_sum["ok"])
        self.assertFalse(invalid_sum["sum_leq_tcp_frac"])
        self.assertFalse(invalid_cap["ok"])
        self.assertFalse(invalid_cap["each_leq_tcp_frac"])

    def test_min_mean_max_ordering_check_detects_violation(self):
        result = min_mean_max_ordering_check(
            min_values=np.array([1.0, 5.0]),
            mean_values=np.array([3.0, 4.0]),
            max_values=np.array([5.0, 3.5]),
        )
        self.assertFalse(result["ok"])
        self.assertFalse(result["mean_leq_max"])
        self.assertGreater(result["max_violation_upper"], 0.0)

    def test_radio_statistics_from_records_excludes_saturation_and_recomputes(self):
        records = pd.DataFrame(
            {
                "window_id": [1, 1, 1, 2, 2],
                "puschSnr": [1.0, 3.0, 63.5, 2.0, 4.0],
            }
        )
        stats, record = radio_statistics_from_records(
            records=records,
            value_col="puschSnr",
            window_col="window_id",
            saturation_code=63.5,
            std_ddof=0,
        )
        self.assertEqual(list(stats["window_id"]), [1, 2])
        self.assertEqual(list(stats["puschSnr_n"]), [2, 2])
        self.assertTrue(np.allclose(stats["puschSnr_mean"], [2.0, 3.0]))
        self.assertTrue(np.allclose(stats["puschSnr_std"], [1.0, 1.0]))
        self.assertTrue(np.allclose(stats["puschSnr_min"], [1.0, 2.0]))
        self.assertTrue(np.allclose(stats["puschSnr_max"], [3.0, 4.0]))
        self.assertEqual(record["excluded_rows"], 1)

    def test_validate_feature_order_rejects_mismatch(self):
        self.assertTrue(validate_feature_order(["a", "b"], ["a", "b"]))
        with self.assertRaises(ValueError):
            validate_feature_order(["b", "a"], ["a", "b"])

    def test_invalid_bounds_and_missing_columns_are_detected(self):
        with self.assertRaises(ValueError):
            bounded_additive(
                values=np.array([1.0]),
                mask=np.array([True]),
                lower=np.array([2.0]),
                upper=np.array([1.0]),
                magnitude=0.1,
            )
        with self.assertRaises(KeyError):
            radio_statistics_from_records(
                records=pd.DataFrame({"window_id": [1]}),
                value_col="puschSnr",
                window_col="window_id",
            )


if __name__ == "__main__":
    unittest.main()
