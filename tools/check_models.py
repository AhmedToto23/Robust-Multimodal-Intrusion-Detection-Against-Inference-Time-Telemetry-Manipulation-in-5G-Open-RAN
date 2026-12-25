"""Reload the saved models and compare them with their stored clean test predictions (issues R4 and R9).

Covers the 90 deep-learning models and the three classical pipelines, including the radio XGBoost
model. Uses the intact test windows only: nothing is trained or manipulated. The deep models are
compared with 1 thread, 4 threads and the default number, because rounding depends on it. The
classical pipelines are pickle files, so load only the ones from this repository.

The radio model was saved on Linux. XGBoost stores the state of its random-number generator with 625
numbers there and expects 624 on Windows, so the file does not load on Windows ("input stream
corrupted"). In that case only the trees are loaded, in memory, and the direct load counts as failed.

    python tools/check_models.py              # writes docs/evidence/model_reproduction.csv and MODEL_REPRODUCTION.md
    python tools/check_models.py --check      # writes nothing; exit 1 if a model misses the limit
"""
from __future__ import annotations

import argparse
import importlib.metadata as metadata
import platform
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
import xgboost

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Models" / "deep_learning" / "comparison"))
import dl_comparison_models as dlc  # noqa: E402

LIMIT = 1e-6  # the tolerance of notebooks 04 to 07
ARCHS = ["mlp", "cnn", "lstm", "gru", "resmlp", "ft_transformer"]
MODALITIES = ["network", "radio", "multimodal"]
PACKAGES = ["numpy", "pandas", "scipy", "scikit-learn", "torch", "xgboost", "joblib"]


def load_classical(modality: str):
    """Return the saved pipeline and the error of the direct load ("" if it worked)."""
    original, errors = xgboost.Booster.__setstate__, []

    def setstate(self, state):
        handle = bytes(state["handle"])
        try:
            original(self, state)
        except xgboost.core.XGBoostError as error:
            errors.append(str(error).strip().splitlines()[-1])
            trees = xgboost.Booster()
            trees.load_model(bytearray(handle[handle.index(b"\x05Model{") + 6:-1]))
            self.__dict__.update(trees.__dict__)
            trees.handle = None  # the handle now belongs to self

    xgboost.Booster.__setstate__ = setstate
    try:
        pipeline = joblib.load(ROOT / "Results" / "Models" / f"{modality}_model.pkl")
    finally:
        xgboost.Booster.__setstate__ = original
    return pipeline, "; ".join(errors)


def row(kind, name, modality, seed, threads, probability, stored, stored_class, error="") -> dict:
    gap = float(np.abs(probability - stored).max())
    changed = int(((probability >= 0.5).astype(int) != stored_class).sum())
    return {"kind": kind, "model": name, "modality": modality, "seed": seed, "threads": threads, "windows": len(stored), "max_abs_difference": gap,
            "changed_decisions": changed, "direct_load_error": error, "within_limit": gap <= LIMIT and changed == 0}


def compare() -> pd.DataFrame:
    data = pd.read_csv(ROOT / "Multimodal Datasets" / "multimodal_dataset_v2.csv")
    stored = pd.read_csv(ROOT / "Results" / "deep_learning_comparison" / "test_predictions.csv").set_index(["architecture", "modality", "seed"]).sort_index()
    rows = []
    for modality in MODALITIES:
        saved = pd.read_csv(ROOT / "Results" / f"{modality}_test_predictions.csv")
        pipeline, error = load_classical(modality)
        p = pipeline.predict_proba(data.iloc[saved.row_index][list(pipeline.feature_names_in_)])[:, 1]
        rows.append(row("classical", type(pipeline.steps[-1][1]).__name__, modality, "", "", p, saved.p_attack.to_numpy(), saved.y_pred.to_numpy(), error))
    default = torch.get_num_threads()
    for arch in ARCHS:
        for modality in MODALITIES:
            checkpoint = dlc.load_checkpoint(ROOT / "Models" / "deep_learning" / "comparison" / f"{modality}_{arch}.pt")
            for seed in checkpoint["seeds"]:
                saved = stored.loc[(arch, modality, seed)]
                z = dlc.apply_preprocessing(data.iloc[saved.row_index][list(checkpoint["feature_names"])], checkpoint["preprocessing"])
                x = torch.from_numpy(np.ascontiguousarray(z, dtype=np.float32))
                model = dlc.model_from_checkpoint(checkpoint, seed).eval()
                for threads in sorted({1, 4, default}):
                    torch.set_num_threads(threads)
                    with torch.no_grad():
                        p = torch.sigmoid(model(x).double()).numpy().ravel()
                    rows.append(row("deep", arch, modality, seed, threads, p, saved.y_probability.to_numpy(), saved.y_pred.to_numpy()))
    torch.set_num_threads(default)
    return pd.DataFrame(rows)


def write(table: pd.DataFrame) -> None:
    out = ROOT / "docs" / "evidence"
    table.to_csv(out / "model_reproduction.csv", index=False, float_format="%.3g", lineterminator="\n")
    versions = ", ".join(f"{name} {metadata.version(name)}" for name in PACKAGES)
    classical, deep = table[table.kind == "classical"], table[table.kind == "deep"]
    environment = f"Python {platform.python_version()} on {platform.system()}, CPU ({torch.backends.cpu.get_cpu_capability()}); {versions}."
    lines = ["# Saved models against their stored predictions", "",
             "Generated by `python tools/check_models.py` on the 802 intact test windows. All rows: `model_reproduction.csv`.", "",
             f"Environment: {environment}", "",
             f"A model passes if no probability differs by more than {LIMIT:g} and no decision changes.", "",
             "## R4: the 90 deep-learning models", "", "| CPU threads | Models that pass | Largest difference | Changed decisions |", "|---:|---:|---:|---:|"]
    lines += [f"| {n}{' (default)' if n == torch.get_num_threads() else ''} | {int(g.within_limit.sum())} of {len(g)} | {g.max_abs_difference.max():.2g} | {g.changed_decisions.sum()} |" for n, g in deep.groupby("threads")]
    lines += ["", "The differences are rounding effects that depend on the number of threads. An earlier partial run with PyTorch 2.5.1 found up to 3.1e-6, "
              "so 87 of 90 models passed there (`docs/methodology.md`, section 11). That version was not tested again.", "",
              "## R9: the radio XGBoost model, and the other two selected classical models", "",
              "| Input | Model | File loads directly | Predictions match | Largest difference | Changed decisions |", "|---|---|---|---|---:|---:|"]
    lines += [f"| {r.modality} | {r.model} | {'NO: ' + r.direct_load_error if r.direct_load_error else 'yes'} | {'yes' if r.within_limit else 'NO'} | {r.max_abs_difference:.2g} | {r.changed_decisions} |" for r in classical.itertuples()]
    if classical.direct_load_error.any():
        lines += ["", "**R9 is not met on this system.** The file was saved on Linux with a random-generator state of 625 numbers; XGBoost on Windows expects 624. "
                  "The predictions in the table come from the 200 trees of the same file, loaded without that state. The stored file was not changed. "
                  "Notebook 04 recorded a successful load on Linux; that was not repeated here."]
    lines.append("")
    (out / "MODEL_REPRODUCTION.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="do not write files; only set the exit code")
    arguments = parser.parse_args()
    result = compare()
    if not arguments.check:
        write(result)
    print(f"{int(result.within_limit.sum())}/{len(result)} comparisons within {LIMIT:g}; largest difference {result.max_abs_difference.max():.3g}")
    failed = result[result.direct_load_error != ""]
    for r in failed.itertuples():
        print(f"NOT LOADED DIRECTLY: {r.modality} {r.model}: {r.direct_load_error}")
    sys.exit(int(not result.within_limit.all() or len(failed) > 0))
