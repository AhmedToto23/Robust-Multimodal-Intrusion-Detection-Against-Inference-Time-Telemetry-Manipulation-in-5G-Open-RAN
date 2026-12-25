"""R8: refit the 126 control runs of the payload ablation and compare them with notebooks 08 and 09.

    python tools/rerun_payload_controls.py --out FOLDER

Same data, folds, settings and seed as tools/run_payload_ablation.py, all features kept. Writes one CSV named
after the scikit-learn version; it refuses to overwrite and never touches the stored results.
"""
import argparse
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from joblib import Parallel, delayed

from run_payload_ablation import ROOT, THRESHOLD, make_folds, make_model, metrics

KEYS = ["protocol", "fold", "feature_set", "model"]


def stored_runs() -> pd.DataFrame:
    shifted = pd.read_csv(ROOT / "Results/temporal_diagnostics/cross_superfamily_results.csv")
    both = pd.concat([pd.read_csv(ROOT / "Results/diagnostics/runs_long.csv"), shifted.assign(fold=shifted.protocol.str[3:])])
    return both[KEYS + ["fp", "fn"]]


def refit(x, y, train, test, key) -> dict:
    p = make_model(key["model"]).fit(x.iloc[train], y[train]).predict_proba(x.iloc[test])[:, 1]
    m = metrics(y[test], p >= THRESHOLD)
    return {**key, "n_test": len(test), "fp": m["fp"], "fn": m["fn"], "nearest_to_threshold": float(np.abs(p - THRESHOLD).min())}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    target = args.out / f"controls_sklearn_{sklearn.__version__}.csv"
    if target.exists():
        raise SystemExit(f"{target.name} exists; it is not overwritten")
    df = pd.read_csv(ROOT / "Multimodal Datasets/multimodal_dataset_v2.csv")
    split = pd.read_csv(ROOT / "Results/split_manifest.csv")
    columns = {"network": json.loads((ROOT / "Network Dataset/network_feature_columns.json").read_text(encoding="utf-8"))["feature_cols"],
               "multimodal": json.loads((ROOT / "Multimodal Datasets/multimodal_feature_columns_v2.json").read_text(encoding="utf-8"))["profiles"]["A"]["columns"]}
    y = df.is_attack.to_numpy()
    jobs = [(df[c], y, train, test, {"protocol": protocol, "fold": fold, "feature_set": name, "model": model})
            for protocol, fold, train, test in make_folds(df, split.partition) for name, c in columns.items() for model in ("lr", "rf", "hgb")]
    result = pd.DataFrame(Parallel(n_jobs=args.jobs)(delayed(refit)(*job) for job in jobs))
    result = result.merge(stored_runs(), on=KEYS, suffixes=("", "_stored"), validate="one_to_one")
    result["changed"] = (result.fp - result.fp_stored).abs() + (result.fn - result.fn_stored).abs()
    result["python"], result["sklearn"], result["numpy"], result["pandas"] = platform.python_version(), sklearn.__version__, np.__version__, pd.__version__
    assert len(result) == 126
    args.out.mkdir(parents=True, exist_ok=True)
    result.to_csv(target, index=False)
    print(f"scikit-learn {sklearn.__version__}, numpy {np.__version__}: {(result.changed == 0).sum()} of 126 repeat the stored errors exactly")


if __name__ == "__main__":
    main()
