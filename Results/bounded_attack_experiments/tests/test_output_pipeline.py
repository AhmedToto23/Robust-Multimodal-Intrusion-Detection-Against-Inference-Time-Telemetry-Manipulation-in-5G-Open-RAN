import csv
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from evaluation_harness import EvaluationHarness, OUTPUT_SCHEMAS
from phase2b_test_utils import make_synthetic_input
from output_pipeline import (
    PILOT_RESULTS_DIR,
    PROBABILITY_OUTPUT_ENABLED,
    OutputPipelineError,
    PilotOutputPipeline,
)


def blank_row(schema_name, **overrides):
    row = {field: "" for field in OUTPUT_SCHEMAS[schema_name]}
    row.update(overrides)
    return row


class PilotOutputPipelineTests(unittest.TestCase):
    def setUp(self):
        PILOT_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        self.output_dir = Path(tempfile.mkdtemp(prefix="test_pilot_", dir=PILOT_RESULTS_DIR))
        self.pipeline = PilotOutputPipeline(self.output_dir)

    def tearDown(self):
        shutil.rmtree(self.output_dir, ignore_errors=True)

    def provenance(self, evaluation_id):
        return {
            "evaluation_id": evaluation_id,
            "design_version": "phase2a.v1",
            "rng_streams": {"subset__network": {"stable_seed": 1}},
            "bound_source_records": {"pkts": {"source": "E"}},
            "provenance_complete": {
                "rng_streams": {"subset__network": {"stable_seed": 1}},
                "bound_source_records": {"pkts": {"source": "E"}},
                "severity": {"id": "s10", "value": 0.1},
                "configuration_id": "C01",
                "target_block": "network",
                "realization_id": "r01",
                "design_version": "phase2a.v1",
            },
        }

    def test_initialize_creates_only_declared_outputs(self):
        self.pipeline.initialize({"design_version": "phase2a.v1", "case_count": 0})
        names = {path.name for path in self.output_dir.iterdir()}
        self.assertEqual(names, set(OUTPUT_SCHEMAS) | {"attack_provenance.json", "progress_ledger.jsonl", "failure_ledger.jsonl"})
        self.assertFalse(PROBABILITY_OUTPUT_ENABLED)
        self.assertFalse(any("probability" in name.lower() for name in names))
        manifest = json.loads((self.output_dir / "execution_manifest.json").read_text(encoding="utf-8"))
        self.assertFalse(manifest["probability_output_enabled"])

    def test_success_rows_provenance_and_resume_are_recorded(self):
        self.pipeline.initialize({"design_version": "phase2a.v1", "case_count": 2})
        evaluation_id = "C01__network_network__s10__r01__mlp__network__101"
        self.pipeline.record_success(
            evaluation_id,
            blank_row("attack_metadata.csv", evaluation_id=evaluation_id, configuration_id="C01"),
            [blank_row("evaluation_metrics.csv", evaluation_id=evaluation_id, configuration_id="C01")],
            [blank_row("per_scenario_metrics.csv", evaluation_id=evaluation_id, scenario="S1")],
            blank_row("realization_summary.csv", configuration_id="C01", realization_id="r01"),
            self.provenance(evaluation_id),
        )
        self.assertEqual(self.pipeline.completed_ids(), {evaluation_id})
        metadata_lines = (self.output_dir / "attack_metadata.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(metadata_lines), 2)
        provenance = json.loads((self.output_dir / "attack_provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(provenance[evaluation_id]["evaluation_id"], evaluation_id)
        self.assertEqual(provenance[evaluation_id]["provenance_complete"]["configuration_id"], "C01")
        self.assertEqual(
            [path.name for path in self.output_dir.glob("*.tmp")],
            [],
        )

    def test_c12_complete_stream_and_bound_provenance_round_trips_through_csv(self):
        harness = EvaluationHarness()
        case = next(case for case in harness.expand_cases() if case.config_id == "C12")
        result = harness.generate_attack(case, make_synthetic_input(harness.registry))
        flat = harness.collect_attack_metadata(result)
        self.pipeline.initialize({"design_version": "phase2a.v1", "case_count": 1})
        self.pipeline.record_success(
            case.evaluation_id,
            flat,
            [],
            [],
            blank_row("realization_summary.csv", configuration_id="C12", realization_id=case.realization_id),
            harness.collect_attack_provenance(result, case),
        )
        with self.pipeline.path("attack_metadata.csv").open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1)
        row = rows[0]
        streams = json.loads(row["rng_streams_json"])
        bounds = json.loads(row["bound_source_records_json"])
        self.assertEqual(streams, result.metadata["rng_streams"])
        self.assertEqual(bounds, result.metadata["bound_source_records"])
        self.assertEqual(int(row["rng_stream_count"]), len(streams))
        self.assertEqual(int(row["bound_source_record_count"]), len(bounds))
        self.assertGreater(len(streams), 1)
        self.assertGreater(len(bounds), 1)

    def test_failure_is_ledgered_and_not_treated_as_complete(self):
        self.pipeline.initialize({"design_version": "phase2a.v1", "case_count": 1})
        evaluation_id = "C12__multimodal_both__s10__r01__mlp__multimodal__101"
        self.pipeline.record_failure(evaluation_id, "mapping rejected", {"config_id": "C12"})
        failures = (self.output_dir / "failure_ledger.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(failures), 1)
        self.assertIn("mapping rejected", failures[0])
        self.assertEqual(self.pipeline.completed_ids(), set())

    def test_output_directory_cannot_escape_pilot_results(self):
        with self.assertRaises(OutputPipelineError):
            PilotOutputPipeline(PILOT_RESULTS_DIR.parent / "legacy_results")


if __name__ == "__main__":
    unittest.main()
