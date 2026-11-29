from __future__ import annotations

import csv
import hashlib
import importlib.metadata as metadata
import json
import platform
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
ROOT = BASE.parents[1]
manifest_path = OUT / "phase2f_source_manifest.csv"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_output(args: list[str]) -> str:
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        return f"ERROR:{result.returncode}:{result.stderr.strip()}"
    return result.stdout.strip()


def read_commands() -> list[str]:
    path = OUT / "commands.txt"
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def environment_payload() -> dict:
    names = ("numpy", "pandas", "torch", "scikit-learn", "scipy")
    versions = {}
    for name in names:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = "not installed"
    return {
        "python_version": sys.version,
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "processor": platform.processor(),
        "package_versions": versions,
    }


def add_group(rows: list[dict], category: str, paths: list[Path], note: str = "") -> None:
    for path in paths:
        if path.exists():
            rows.append(
                {
                    "category": category,
                    "path": str(path.relative_to(ROOT)).replace("\\", "/"),
                    "sha256": sha256_file(path),
                    "note": note,
                }
            )
        else:
            rows.append(
                {
                    "category": category,
                    "path": str(path.relative_to(ROOT)).replace("\\", "/"),
                    "sha256": "MISSING",
                    "note": note,
                }
            )


def main() -> None:
    rows: list[dict] = []
    add_group(rows, "phase2f_source", [OUT / "run_phase2f_clean_integration.py", OUT / "build_phase2f_manifest.py"])
    add_group(rows, "phase2f_source", [BASE / "network_projection.py"])
    add_group(rows, "phase2e_runner", [BASE / "phase2e_smoke_test" / "run_phase2e_smoke_test.py"], "modified to use explicit projection helper")
    add_group(rows, "experiment_module", sorted(BASE.glob("*.py")))
    add_group(rows, "test", sorted((BASE / "tests").glob("*.py")))
    add_group(
        rows,
        "configuration_descriptor",
        [
            ROOT / "Results" / "deep_learning_comparison" / "configuration_used.json",
            ROOT / "Results" / "deep_learning_comparison" / "feature_names_and_preprocessing.json",
            ROOT / "Network Dataset" / "network_feature_columns.json",
            ROOT / "Radio Dataset" / "radio_feature_columns_v2.json",
            BASE / "DESIGN_SPECIFICATION.md",
            BASE / "feature_constraints.json",
            BASE / "PHASE2D_SOURCE_MANIFEST.csv",
            BASE / "phase2e_smoke_test" / "phase2e_source_manifest.csv",
            BASE / "PHASE2E_EVALUATOR_INTEGRATION_REPORT.md",
        ],
    )
    add_group(
        rows,
        "dataset",
        [
            ROOT / "Results" / "split_manifest.csv",
            ROOT / "Multimodal Datasets" / "multimodal_dataset_v2.csv",
            ROOT / "Radio Dataset" / "radio_clean.csv",
            ROOT / "Radio Dataset" / "radio_window_features_v2.csv",
        ],
    )
    add_group(rows, "model_source", [ROOT / "Models" / "deep_learning" / "comparison" / "dl_comparison_models.py"])
    add_group(rows, "checkpoint", sorted((ROOT / "Models" / "deep_learning" / "comparison").glob("*.pt")))
    add_group(
        rows,
        "log",
        [
            BASE / "logs" / "phase2d_tests.log",
            BASE / "phase2e_smoke_test" / "phase2e_execution.log",
            OUT / "phase2f_execution.log",
            OUT / "phase2f_tests.log",
        ],
    )
    excluded_artifacts = {manifest_path.name, "phase2f_reproducibility.json"}
    add_group(
        rows,
        "phase2f_artifact",
        sorted(
            path
            for path in OUT.iterdir()
            if path.is_file()
            and path.suffix in {".json", ".csv"}
            and path.name not in excluded_artifacts
        ),
    )

    deduplicated: dict[str, dict] = {}
    for row in rows:
        key = (row["category"], row["path"])
        deduplicated[key] = row
    final_rows = sorted(deduplicated.values(), key=lambda item: (item["category"], item["path"]))

    with manifest_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["category", "path", "sha256", "note"])
        writer.writeheader()
        writer.writerows(final_rows)

    git_commit = git_output(["git", "rev-parse", "HEAD"])
    git_status = git_output(["git", "status", "--porcelain"])
    summary = json.loads((OUT / "phase2f_summary.json").read_text(encoding="utf-8"))
    reproducibility = {
        "status": "VERIFIED WITH LIMITATIONS",
        "partition": "validation",
        "git": {
            "commit": git_commit,
            "working_tree_status": git_status.splitlines(),
        },
        "environment": environment_payload(),
        "commands": read_commands(),
        "manifest": {
            "path": str(manifest_path.relative_to(ROOT)).replace("\\", "/"),
            "sha256": sha256_file(manifest_path),
            "rows": len(final_rows),
        },
        "raw_test_log": {
            "path": "Results/bounded_attack_experiments/phase2f/phase2f_tests.log",
            "sha256": sha256_file(OUT / "phase2f_tests.log"),
        },
        "execution_log": {
            "path": "Results/bounded_attack_experiments/phase2f/phase2f_execution.log",
            "sha256": sha256_file(OUT / "phase2f_execution.log"),
        },
        "phase2f_summary": summary,
        "historical_manifests_rewritten": False,
    }
    (OUT / "phase2f_reproducibility.json").write_text(
        json.dumps(reproducibility, indent=2, default=str) + "\n", encoding="utf-8"
    )
    print(f"manifest_rows={len(final_rows)}")
    print(f"manifest_sha256={sha256_file(manifest_path)}")
    print(f"git_commit={git_commit}")
    print("phase2f_manifest_complete")


if __name__ == "__main__":
    main()
