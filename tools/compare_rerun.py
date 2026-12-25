"""R1: compare the outputs of a rerun of notebook 07 with the stored ones (reads only).

    python tools/compare_rerun.py FOLDER_OF_THE_RERUN [--out FILE.csv]
"""
import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

STORED = Path(__file__).resolve().parents[1] / "Results" / "trust_aware_fusion"
RANKING = ("roc_auc", "pr_auc", "sensor_ood_auroc")  # depend only on the order of the scores, so ties matter
LIMIT = 1e-6


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else ""


def compare(new: Path) -> pd.DataFrame:
    rows = []
    for name in sorted({p.name for p in STORED.iterdir()} | {p.name for p in new.iterdir()}):
        a, b = STORED / name, new / name
        row = {"file": name, "stored": a.exists(), "rerun": b.exists(), "rows": "", "identical_bytes": False, "cells_above_limit_ranking": "", "largest_ranking": "", "cells_above_limit_other": "",
               "largest_other": "", "text_equal": "", "sha256_stored": digest(a), "sha256_rerun": digest(b)}
        if a.exists() and b.exists():
            row["identical_bytes"] = a.read_bytes() == b.read_bytes()
            if name.endswith(".csv"):
                x, y = pd.read_csv(a), pd.read_csv(b)
                row["rows"] = f"{len(x)}/{len(y)}"
                if list(x) == list(y) and len(x) == len(y):
                    numbers = [c for c in x if pd.api.types.is_numeric_dtype(x[c]) and not pd.api.types.is_bool_dtype(x[c])]
                    rest = [c for c in x if c not in numbers]
                    p, q = x[numbers].to_numpy(float), y[numbers].to_numpy(float)
                    gap = np.where(np.isnan(p) & np.isnan(q), 0, np.abs(p - q))
                    gap = np.where(np.isnan(gap), np.inf, gap)
                    ranking = np.array([c.startswith(RANKING) for c in numbers])
                    for name_, mask in (("ranking", ranking), ("other", ~ranking)):
                        row[f"cells_above_limit_{name_}"] = int((gap[:, mask] > LIMIT).sum())
                        row[f"largest_{name_}"] = float(f"{np.max(gap[:, mask], initial=0):.3g}")
                    row["text_equal"] = x[rest].equals(y[rest])
                else:
                    row["text_equal"] = "layout differs"
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    table = compare(args.folder)
    print(table.drop(columns=["sha256_stored", "sha256_rerun"]).to_string(index=False))
    if args.out:
        table.to_csv(args.out, index=False, lineterminator="\n")
