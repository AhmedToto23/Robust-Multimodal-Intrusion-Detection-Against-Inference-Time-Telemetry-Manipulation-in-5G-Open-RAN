import sys
import tempfile
import importlib.util
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

if importlib.util.find_spec("reliable_output") is None:
    raise unittest.SkipTest("reliable_output.py was never committed to this repository (see docs/KNOWN_GAPS.md)")

from reliable_output import (
    DuplicateEvaluationError,
    ProvenanceIncompleteError,
    ReliableOutputError,
    ReliableOutputPipeline,
    sha256_text,
)


def provenance(evaluation_id):
    return {
        "evaluation_id": evaluation_id,
        "provenance_complete": {
            "rng_streams": {"subset": {"stable_seed": 1}},
            "bound_source_records": {"pkts": {"source": "E"}},
            "severity": {"id": "s10", "value": 0.1},
            "configuration_id": "C01",
            "target_block": "network",
            "realization_id": "r01",
            "design_version": "phase2a.v1",
        },
    }


class ReliableOutputTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="phase2h_output_")
        self.pipeline = ReliableOutputPipeline(Path(self.temp.name) / "results")
        self.evaluation_id = "C01__network_network__s10__r01__mlp__network__101"
        self.other_id = "C02__radio_radio__s10__r01__mlp__radio__101"
        self.pipeline.initialize([self.evaluation_id, self.other_id], {"design_version": "phase2a.v1", "case_count": 2})

    def tearDown(self):
        self.temp.cleanup()

    def test_commit_records_rows_predictions_and_hash(self):
        self.pipeline.begin(self.evaluation_id)
        result = self.pipeline.record_success(
            self.evaluation_id,
            {"evaluation_metrics.csv": [{"evaluation_id": self.evaluation_id, "accuracy": 1.0}]},
            provenance(self.evaluation_id),
            [{"sample_id": "w1", "clean_prediction": 0, "attacked_prediction": 0}],
        )
        self.assertEqual(result["status"], "COMMITTED")
        self.assertEqual(self.pipeline.completed_ids(), {self.evaluation_id})
        self.assertEqual(self.pipeline.pending_ids(), {self.other_id})
        integrity = self.pipeline.verify_prediction_integrity(self.evaluation_id)
        self.assertEqual(integrity["status"], "VERIFIED")
        self.assertFalse((self.pipeline.inflight_dir / f"{self.evaluation_id}.json").exists())

    def test_duplicate_detection_and_idempotent_retry(self):
        rows = {"evaluation_metrics.csv": [{"evaluation_id": self.evaluation_id}]}
        predictions = [{"sample_id": "w1"}]
        self.pipeline.begin(self.evaluation_id)
        self.pipeline.record_success(self.evaluation_id, rows, provenance(self.evaluation_id), predictions)
        with self.assertRaises(DuplicateEvaluationError):
            self.pipeline.record_success(self.evaluation_id, rows, provenance(self.evaluation_id), predictions)
        retry = self.pipeline.record_success(
            self.evaluation_id,
            rows,
            provenance(self.evaluation_id),
            predictions,
            idempotent=True,
        )
        self.assertEqual(retry["status"], "IDEMPOTENT")

    def test_consistency_report_identifies_missing_and_unexpected_ids(self):
        self.pipeline.begin(self.evaluation_id)
        self.pipeline.record_success(self.evaluation_id, {}, provenance(self.evaluation_id))
        self.pipeline._append_jsonl(
            self.pipeline.ledger_path,
            {"evaluation_id": "C99__invalid__s10__r01__mlp__network__101", "status": "success", "prediction_sha256": None},
        )
        report = self.pipeline.consistency_report()
        self.assertEqual(report["missing_ids"], [self.other_id])
        self.assertEqual(report["unexpected_ids"], ["C99__invalid__s10__r01__mlp__network__101"])

    def test_reconcile_repairs_ledger_success_after_commit_crash(self):
        self.pipeline.begin(self.other_id)
        self.pipeline._append_jsonl(
            self.pipeline.ledger_path,
            {"evaluation_id": self.other_id, "status": "success", "prediction_sha256": None},
        )
        report = self.pipeline.reconcile()
        self.assertEqual(report["status"], "RECONCILED")
        self.assertIn(self.other_id, self.pipeline.completed_ids())
        self.assertFalse((self.pipeline.inflight_dir / f"{self.other_id}.json").exists())

    def test_incomplete_provenance_and_unbegun_commit_are_rejected(self):
        incomplete = provenance(self.evaluation_id)
        incomplete["provenance_complete"].pop("severity")
        with self.assertRaises(ProvenanceIncompleteError):
            self.pipeline.record_success(self.evaluation_id, {}, incomplete)
        with self.assertRaises(ReliableOutputError):
            self.pipeline.record_success(self.evaluation_id, {}, provenance(self.evaluation_id))

    def test_prediction_hash_mismatch_is_detected(self):
        self.pipeline.begin(self.evaluation_id)
        self.pipeline.record_success(self.evaluation_id, {}, provenance(self.evaluation_id), [{"sample_id": "w1"}])
        path = self.pipeline.predictions_dir / f"{self.evaluation_id}.json"
        path.write_text(sha256_text("tampered") + "\n", encoding="utf-8")
        self.assertEqual(self.pipeline.verify_prediction_integrity(self.evaluation_id)["status"], "FAILED")


if __name__ == "__main__":
    unittest.main()
