from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[1]
PHASE2E_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = BASE / "PHASE2D_SOURCE_MANIFEST.csv"
LOG_PATH = BASE / "logs" / "phase2d_tests.log"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_manifest() -> list[dict]:
    with MANIFEST_PATH.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    manifest_before = sha256_file(MANIFEST_PATH)
    rows = read_manifest()
    covered = {row["path"] for row in rows}
    hash_rows = []
    for row in rows:
        relative = row["path"]
        path = ROOT / relative
        actual = sha256_file(path) if path.exists() else None
        hash_rows.append(
            {
                "path": relative,
                "expected_sha256": row["sha256"],
                "actual_sha256": actual,
                "match": actual == row["sha256"],
                "exists": path.exists(),
            }
        )

    expected_log_hash = next(row["sha256"] for row in rows if row["path"] == "Results/bounded_attack_experiments/logs/phase2d_tests.log")
    actual_log_hash = sha256_file(LOG_PATH)
    log_check = {
        "expected_sha256": expected_log_hash,
        "actual_sha256": actual_log_hash,
        "match": expected_log_hash == actual_log_hash,
    }

    relevant_modules = [
        "Results/bounded_attack_experiments/attack_executors.py",
        "Results/bounded_attack_experiments/attack_rng.py",
        "Results/bounded_attack_experiments/evaluation_harness.py",
        "Results/bounded_attack_experiments/evaluator_interface.py",
        "Results/bounded_attack_experiments/feature_semantics.py",
        "Results/bounded_attack_experiments/perturbations.py",
        "Results/bounded_attack_experiments/phase2b_config.py",
        "Results/bounded_attack_experiments/preprocessing.py",
        "Results/bounded_attack_experiments/production_attack_adapter.py",
        "Results/bounded_attack_experiments/production_data_validation.py",
        "Models/deep_learning/comparison/dl_comparison_models.py",
    ]
    test_modules = [path.relative_to(ROOT).as_posix() for path in sorted((BASE / "tests").glob("test_*.py"))]
    configuration_artifacts = [
        "Results/bounded_attack_experiments/DESIGN_SPECIFICATION.md",
        "Results/bounded_attack_experiments/feature_constraints.json",
        "Results/deep_learning_comparison/configuration_used.json",
        "Results/deep_learning_comparison/feature_names_and_preprocessing.json",
        "Network Dataset/network_feature_columns.json",
        "Radio Dataset/radio_feature_columns_v2.json",
        "Results/split_manifest.csv",
    ]
    coverage_sets = {
        "relevant_imported_modules": relevant_modules,
        "test_modules": test_modules,
        "configuration_preprocessing_registry": configuration_artifacts,
    }
    coverage = {}
    missing = []
    for category, paths in coverage_sets.items():
        missing_category = [path for path in paths if path not in covered]
        coverage[category] = {
            "required": paths,
            "covered": [path for path in paths if path in covered],
            "missing": missing_category,
            "complete": not missing_category,
        }
        missing.extend(missing_category)

    supplemental = []
    for relative in sorted(set(missing)):
        path = ROOT / relative
        supplemental.append(
            {
                "path": relative,
                "role": "Phase 2E supplemental source coverage",
                "sha256": sha256_file(path) if path.exists() else "MISSING",
            }
        )

    manifest_after = sha256_file(MANIFEST_PATH)
    discrepancies = []
    mismatched = [row["path"] for row in hash_rows if not row["match"]]
    if mismatched:
        discrepancies.append(f"hash mismatches: {mismatched}")
    if not log_check["match"]:
        discrepancies.append("phase2d test log hash mismatch")
    if missing:
        discrepancies.append(f"Phase 2D manifest coverage gaps: {sorted(set(missing))}")
    if manifest_before != manifest_after:
        discrepancies.append("historical manifest changed during verification")

    status = "FAILED" if (mismatched or not log_check["match"] or manifest_before != manifest_after) else (
        "VERIFIED WITH LIMITATIONS" if missing else "VERIFIED"
    )
    payload = {
        "status": status,
        "historical_manifest": {
            "path": MANIFEST_PATH.relative_to(ROOT).as_posix(),
            "sha256_before": manifest_before,
            "sha256_after": manifest_after,
            "unchanged": manifest_before == manifest_after,
            "row_count": len(rows),
        },
        "hash_verification": hash_rows,
        "test_log_hash_verification": log_check,
        "coverage": coverage,
        "supplemental_manifest": supplemental,
        "discrepancies": discrepancies,
    }
    output = PHASE2E_DIR / "phase2d_source_snapshot_verification.json"
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    with (PHASE2E_DIR / "phase2d_snapshot_supplemental_manifest.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["path", "role", "sha256"])
        writer.writeheader()
        writer.writerows(supplemental)

    print(f"snapshot_status={status}")
    print(f"manifest_rows={len(rows)}")
    print(f"hash_mismatches={len(mismatched)}")
    print(f"test_log_hash_match={log_check['match']}")
    print(f"coverage_gaps={len(missing)}")
    for discrepancy in discrepancies:
        print(f"discrepancy={discrepancy}")
    if status == "FAILED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
