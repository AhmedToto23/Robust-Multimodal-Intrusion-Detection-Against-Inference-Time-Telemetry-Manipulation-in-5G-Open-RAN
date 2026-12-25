"""The stored records must support the published numbers, and the checker must be able to fail."""
import numpy as np
import pandas as pd
import pytest

import verify_results as vr


def test_every_published_number_matches_its_record():
    checks, facts, *_ = vr.run()
    assert (checks.status == "VERIFIED").all(), checks[checks.status != "VERIFIED"].to_string()
    assert facts["attack_zero_payload"] == facts["attack_windows"] == 2955


def test_checker_reports_a_mismatch():
    checks = vr.Checks()
    checks.add("x", "claim", "source", 0.01, 0.001)
    checks.true("x", "claim", "source", False)
    assert [row["status"] for row in checks.rows] == ["FAILED", "FAILED"]


def test_binary_metrics_known_case():
    m = vr.binary_metrics([0, 0, 1, 1], [0, 1, 1, 1])
    assert (m["tn"], m["fp"], m["fn"], m["tp"]) == (1, 1, 0, 2)
    assert m["fpr"] == 0.5 and m["recall"] == 1.0
    assert m["macro_f1"] == pytest.approx((2 / 3 + 0.8) / 2)


def test_sign_flip_and_holm():
    assert vr.exact_sign_flip_p([1.0] * 7) == pytest.approx(2 / 128)
    assert vr.exact_sign_flip_p([1.0, -1.0]) == 1.0
    assert np.allclose(vr.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])


def test_metrics_from_counts_and_gap():
    frame = pd.DataFrame({"tn": [1, 0], "fp": [1, 0], "fn": [0, 1], "tp": [2, 3]})
    m = vr.metrics_from_counts(frame)
    assert m.macro_f1[0] == pytest.approx((2 / 3 + 0.8) / 2)
    assert m.attack_recall.tolist() == [1.0, 0.75]
    assert m.fpr[0] == 0.5 and np.isnan(m.fpr[1])
    assert vr.largest_gap(m, m) == 0
    assert vr.largest_gap(m, m.fillna(0)) == float("inf")
    assert vr.largest_gap(m, m.iloc[:1]) == float("inf")
