"""Experiment P1: classical models with and without tcp_payload_mean (docs/PROPOSED_EXPERIMENTS.md).

    python tools/run_payload_ablation.py

Folds, model settings and seed are those of notebooks 08 and 09. The "with" runs repeat their stored
results and act as a control. Refuses to write into an existing output folder.
"""
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Results" / "payload_ablation_v1"
SEED, THRESHOLD, FEATURE = 42, 0.5, "tcp_payload_mean"


def make_model(name):
    if name == "lr":
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                             LogisticRegression(C=0.1, class_weight="balanced", max_iter=5000, random_state=SEED))
    if name == "rf":
        return make_pipeline(SimpleImputer(strategy="median"), RandomForestClassifier(
            n_estimators=200, max_depth=10, min_samples_leaf=1, class_weight="balanced_subsample", random_state=SEED, n_jobs=1))
    return make_pipeline(SimpleImputer(strategy="median"), HistGradientBoostingClassifier(
        max_depth=5, learning_rate=0.1, max_iter=200, class_weight="balanced", random_state=SEED))


def make_folds(df, partition):
    date = pd.to_datetime(df.timestamp_s, unit="s", utc=True).dt.strftime("%Y-%m-%d")
    folds = [("official_scenario_split", "official", partition == "train", partition == "test")]
    folds += [("leave_one_date_out", d, date != d, date == d) for d in sorted(date[df.is_attack == 1].unique())]
    folds += [("benign_scenario_holdout", s, df.scenario != s, df.scenario == s) for s in sorted(df.scenario[df.is_attack == 0].unique())]
    folds += [("leave_one_attack_family", c, df.class_fm != c, df.class_fm == c) for c in sorted(df.class_fm[df.is_attack == 1].unique())]
    folds += [(f"no_{m}", m, df["mode"] != m, df["mode"] == m) for m in ("DoS", "DDoS")]
    return [(p, f, np.flatnonzero(tr), np.flatnonzero(te)) for p, f, tr, te in folds]


def metrics(y, attack):
    tp, fn = int((attack & (y == 1)).sum()), int((~attack & (y == 1)).sum())
    fp, tn = int((attack & (y == 0)).sum()), int((~attack & (y == 0)).sum())
    both = (tp + fn) and (fp + tn)
    return {"tn": tn, "fp": fp, "fn": fn, "tp": tp, "attack_recall": tp / (tp + fn) if tp + fn else np.nan,
            "fpr": fp / (fp + tn) if fp + tn else np.nan,
            "macro_f1": (2 * tp / (2 * tp + fp + fn) + 2 * tn / (2 * tn + fp + fn)) / 2 if both else np.nan}


def run(df, columns, protocol, fold, train, test, feature_set, variant, name):
    y = df.is_attack.to_numpy()
    model = make_model(name).fit(df[columns].iloc[train], y[train])
    p = model.predict_proba(df[columns].iloc[test])[:, 1]
    key = {"protocol": protocol, "fold": fold, "feature_set": feature_set, "variant": variant, "model": name}
    scenario = df.scenario.to_numpy()[test]
    rows = [{**key, "scenario": s, "is_attack": int(y[test][scenario == s][0]), "n": int((scenario == s).sum()),
             "accuracy": float(((p >= THRESHOLD) == y[test])[scenario == s].mean())} for s in np.unique(scenario)]
    return {**key, "n_features": len(columns), "n_train": len(train), "n_test": len(test), **metrics(y[test], p >= THRESHOLD)}, rows


def single_feature_rules(df, columns, partition):
    """Best one-threshold rule per feature, chosen by macro-F1 on the training partition and scored on the test partition."""
    y, rows = df.is_attack.to_numpy(), []
    train, test = partition == "train", partition == "test"
    for c in columns:
        x = df[c].fillna(df[c][train].median()).to_numpy()
        values = np.unique(x[train])
        cuts = (values[1:] + values[:-1]) / 2
        if len(cuts) > 200:
            cuts = np.quantile(cuts, np.linspace(0, 1, 200))
        best = max(((metrics(y[train], (x[train] > cut) == above)["macro_f1"], cut, above) for cut in cuts for above in (True, False)), default=None)
        if best:
            m = metrics(y[test], (x[test] > best[1]) == best[2])
            rows.append({"feature": c, "rule": f"attack if x {'>' if best[2] else '<='} {best[1]:.6g}", "train_macro_f1": best[0],
                         **{f"test_{k}": m[k] for k in ("macro_f1", "attack_recall", "fpr")}})
    return pd.DataFrame(rows).sort_values("train_macro_f1", ascending=False)


def main():
    if OUT.exists():
        raise SystemExit(f"{OUT.name} exists; stored results are not overwritten")
    df = pd.read_csv(ROOT / "Multimodal Datasets/multimodal_dataset_v2.csv")
    split = pd.read_csv(ROOT / "Results/split_manifest.csv")
    assert (split.sample_id == df.window_id).all()
    network = json.loads((ROOT / "Network Dataset/network_feature_columns.json").read_text(encoding="utf-8"))["feature_cols"]
    both = json.loads((ROOT / "Multimodal Datasets/multimodal_feature_columns_v2.json").read_text(encoding="utf-8"))["profiles"]["A"]["columns"]
    folds = make_folds(df, split.partition)
    for _, _, train, test in folds:
        assert not set(df.scenario.iloc[train]) & set(df.scenario.iloc[test])
    jobs = [(columns if variant == "with" else [c for c in columns if c != FEATURE], *fold, name, variant, model)
            for fold in folds for name, columns in (("network", network), ("multimodal", both)) for variant in ("with", "without") for model in ("lr", "rf", "hgb")]
    results = Parallel(n_jobs=4)(delayed(run)(df, *job) for job in jobs)
    rules = single_feature_rules(df, both, split.partition)
    OUT.mkdir()
    pd.DataFrame([r for r, _ in results]).to_csv(OUT / "runs.csv", index=False)
    pd.DataFrame([s for _, rows in results for s in rows]).to_csv(OUT / "scenarios.csv", index=False)
    rules.to_csv(OUT / "single_feature_rules.csv", index=False)
    (OUT / "config.json").write_text(json.dumps({"feature_removed": FEATURE, "seed": SEED, "threshold": THRESHOLD, "folds": len(folds), "fits": len(jobs),
        "python": platform.python_version(), "scikit-learn": sklearn.__version__, "pandas": pd.__version__, "numpy": np.__version__}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
