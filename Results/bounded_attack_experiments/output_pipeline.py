from __future__ import annotations

import csv
from io import StringIO
import json
import os
from pathlib import Path
import tempfile
from typing import Iterable, Mapping, Optional, Sequence

from evaluation_harness import OUTPUT_SCHEMAS

BASE_DIR = Path(__file__).resolve().parent
PILOT_RESULTS_DIR = BASE_DIR / "pilot_results"
PROBABILITY_OUTPUT_ENABLED = False

CSV_FILES = (
    "attack_metadata.csv",
    "evaluation_metrics.csv",
    "per_scenario_metrics.csv",
    "realization_summary.csv",
)
JSON_FILES = ("execution_manifest.json", "attack_provenance.json")
JSONL_FILES = ("progress_ledger.jsonl", "failure_ledger.jsonl")
OUTPUT_FILE_NAMES = CSV_FILES + JSON_FILES + JSONL_FILES
PROVENANCE_REQUIRED_FIELDS = (
    "rng_streams",
    "bound_source_records",
    "severity",
    "configuration_id",
    "target_block",
    "realization_id",
    "design_version",
)


class OutputPipelineError(ValueError):
    pass


def _cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, sort_keys=True, separators=(",", ":"))
    return str(value)


class PilotOutputPipeline:
    def __init__(self, output_dir: Optional[Path] = None):
        resolved_root = PILOT_RESULTS_DIR.resolve()
        target = resolved_root if output_dir is None else Path(output_dir).resolve()
        if not target.is_relative_to(resolved_root):
            raise OutputPipelineError(f"output directory must stay inside {resolved_root}")
        target.mkdir(parents=True, exist_ok=True)
        self.output_dir = target

    def path(self, name: str) -> Path:
        if name not in OUTPUT_FILE_NAMES:
            raise KeyError(f"unknown pilot output: {name}")
        return self.output_dir / name

    def initialize(self, manifest: Mapping[str, object]) -> None:
        self.write_manifest(manifest)
        for name in CSV_FILES:
            path = self.path(name)
            if not path.exists():
                self._atomic_write_text(path, self._header_line(name))
        for name in JSONL_FILES:
            path = self.path(name)
            if not path.exists():
                self._atomic_write_text(path, "")
        provenance_path = self.path("attack_provenance.json")
        if not provenance_path.exists():
            self._atomic_write_text(provenance_path, "{}\n")

    def write_manifest(self, manifest: Mapping[str, object]) -> None:
        payload = dict(manifest)
        payload["probability_output_enabled"] = PROBABILITY_OUTPUT_ENABLED
        self._atomic_write_json(self.path("execution_manifest.json"), payload)

    def completed_ids(self) -> set[str]:
        completed: set[str] = set()
        path = self.path("progress_ledger.jsonl")
        if not path.exists():
            return completed
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get("status") == "success":
                completed.add(str(record["evaluation_id"]))
        return completed

    def pending_cases(self, cases: Iterable[object]) -> tuple[object, ...]:
        completed = self.completed_ids()
        return tuple(case for case in cases if getattr(case, "evaluation_id", None) not in completed)

    def record_success(
        self,
        evaluation_id: str,
        metadata_row: Mapping[str, object],
        metric_rows: Sequence[Mapping[str, object]] = (),
        scenario_rows: Sequence[Mapping[str, object]] = (),
        realization_row: Optional[Mapping[str, object]] = None,
        provenance: Optional[Mapping[str, object]] = None,
    ) -> None:
        if provenance is not None:
            self._validate_provenance(evaluation_id, provenance)
        self._append_csv("attack_metadata.csv", [metadata_row])
        if metric_rows:
            self._append_csv("evaluation_metrics.csv", metric_rows)
        if scenario_rows:
            self._append_csv("per_scenario_metrics.csv", scenario_rows)
        if realization_row is not None:
            self._append_csv("realization_summary.csv", [realization_row])
        if provenance is not None:
            self._merge_provenance(evaluation_id, provenance)
        self._append_jsonl(
            "progress_ledger.jsonl",
            {"evaluation_id": evaluation_id, "status": "success"},
        )

    def record_failure(
        self,
        evaluation_id: str,
        error: object,
        case: Optional[Mapping[str, object]] = None,
    ) -> None:
        self._append_jsonl(
            "failure_ledger.jsonl",
            {
                "evaluation_id": evaluation_id,
                "status": "failure",
                "error": str(error),
                "case": dict(case or {}),
            },
        )
        self._append_jsonl(
            "progress_ledger.jsonl",
            {"evaluation_id": evaluation_id, "status": "failure"},
        )

    def _validate_provenance(self, evaluation_id: str, provenance: Mapping[str, object]) -> None:
        if provenance.get("evaluation_id") not in (None, evaluation_id):
            raise OutputPipelineError("provenance evaluation_id does not match completed case")
        complete = provenance.get("provenance_complete")
        if not isinstance(complete, Mapping):
            raise OutputPipelineError("provenance_complete is missing")
        missing = [name for name in PROVENANCE_REQUIRED_FIELDS if name not in complete]
        if missing:
            raise OutputPipelineError(f"provenance_complete missing fields: {missing}")
        if not isinstance(complete.get("rng_streams"), Mapping) or not complete["rng_streams"]:
            raise OutputPipelineError("provenance_complete.rng_streams is empty")
        if not isinstance(complete.get("bound_source_records"), Mapping):
            raise OutputPipelineError("provenance_complete.bound_source_records is invalid")

    def _merge_provenance(self, evaluation_id: str, provenance: Mapping[str, object]) -> None:
        path = self.path("attack_provenance.json")
        payload = json.loads(path.read_text(encoding="utf-8")) if path.exists() and path.stat().st_size else {}
        if not isinstance(payload, dict):
            raise OutputPipelineError("attack_provenance.json is not a JSON object")
        payload[evaluation_id] = json.loads(json.dumps(provenance, sort_keys=True, default=str))
        self._atomic_write_json(path, payload)

    def _header_line(self, name: str) -> str:
        output = StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(OUTPUT_SCHEMAS[name])
        return output.getvalue()

    def _append_csv(self, name: str, rows: Sequence[Mapping[str, object]]) -> None:
        fields = OUTPUT_SCHEMAS[name]
        path = self.path(name)
        existing: list[dict[str, str]] = []
        header: Optional[list[str]] = None
        if path.exists() and path.stat().st_size:
            with path.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                header = list(reader.fieldnames or ())
                existing = [dict(row) for row in reader]
        if header is not None and header != list(fields):
            raise OutputPipelineError(f"{name} header does not match the frozen schema")
        prepared = []
        for row in rows:
            missing = [field for field in fields if field not in row]
            if missing:
                raise OutputPipelineError(f"{name} row missing fields: {missing}")
            prepared.append({field: _cell(row[field]) for field in fields})
        output = StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(fields)
        for row in existing + prepared:
            writer.writerow([row[field] for field in fields])
        self._atomic_write_text(path, output.getvalue())

    def _append_jsonl(self, name: str, record: Mapping[str, object]) -> None:
        path = self.path(name)
        previous = path.read_text(encoding="utf-8") if path.exists() else ""
        line = json.dumps(record, sort_keys=True, default=str) + "\n"
        self._atomic_write_text(path, previous + line)

    def _atomic_write_json(self, path: Path, payload: object) -> None:
        text = json.dumps(payload, sort_keys=True, indent=2, default=str) + "\n"
        self._atomic_write_text(path, text)

    def _atomic_write_text(self, path: Path, text: str) -> None:
        descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
        os.close(descriptor)
        temporary = Path(temporary_name)
        try:
            temporary.write_text(text, encoding="utf-8")
            os.replace(temporary, path)
        finally:
            if temporary.exists():
                temporary.unlink()
