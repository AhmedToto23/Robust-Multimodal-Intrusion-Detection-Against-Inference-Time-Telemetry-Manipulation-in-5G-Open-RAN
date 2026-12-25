"""R8: do the differing control runs depend on the number of threads? Refits only the 16 runs that differ.

    python tools/check_control_threads.py --out FILE.csv

Notebooks 08 and 09 fitted the forests with n_jobs=-1; tools/run_payload_ablation.py uses n_jobs=1.
"""
import argparse
import json
from pathlib import Path

import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits

from rerun_payload_controls import KEYS, ROOT, THRESHOLD, stored_runs
from run_payload_ablation import make_folds, make_model, metrics

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise SystemExit("output exists; it is not overwritten")
    df = pd.read_csv(ROOT / "Multimodal Datasets/multimodal_dataset_v2.csv")
    split = pd.read_csv(ROOT / "Results/split_manifest.csv")
    columns = {"network": json.loads((ROOT / "Network Dataset/network_feature_columns.json").read_text(encoding="utf-8"))["feature_cols"],
               "multimodal": json.loads((ROOT / "Multimodal Datasets/multimodal_feature_columns_v2.json").read_text(encoding="utf-8"))["profiles"]["A"]["columns"]}
    folds = {(p, f): (train, test) for p, f, train, test in make_folds(df, split.partition)}
    runs = pd.read_csv(ROOT / "Results/payload_ablation_v1/runs.csv").query("variant == 'with'")
    j = runs.merge(stored_runs(), on=KEYS, suffixes=("", "_stored"))
    differing = j[(j.fp != j.fp_stored) | (j.fn != j.fn_stored)]
    y, rows = df.is_attack.to_numpy(), []
    for r in differing.itertuples():
        train, test = folds[r.protocol, r.fold]
        x = df[columns[r.feature_set]]
        for threads in (1, 2, 4, 8):
            model = make_model(r.model)
            if r.model == "rf":
                model.set_params(randomforestclassifier__n_jobs=threads)
            with threadpool_limits(threads):
                p = model.fit(x.iloc[train], y[train]).predict_proba(x.iloc[test])[:, 1]
            m = metrics(y[test], p >= THRESHOLD)
            rows.append({**{k: getattr(r, k) for k in KEYS}, "threads": threads, "sklearn": sklearn.__version__, "fp": m["fp"], "fn": m["fn"], "fp_stored": r.fp_stored,
                         "fn_stored": r.fn_stored, "windows_exactly_at_threshold": int((p == THRESHOLD).sum()), "windows_within_1e-9": int((abs(p - THRESHOLD) < 1e-9).sum())})
    table = pd.DataFrame(rows)
    table["changed"] = (table.fp - table.fp_stored).abs() + (table.fn - table.fn_stored).abs()
    table.to_csv(args.out, index=False)
    print(table.pivot_table(index=KEYS, columns="threads", values="changed").to_string())
    print(table[table.threads == 1][["fold", "feature_set", "model", "windows_exactly_at_threshold", "windows_within_1e-9"]].to_string(index=False))
