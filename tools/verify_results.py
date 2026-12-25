"""Recompute the reported results from the stored experiment records.

Read-only with respect to every historical artifact. No model is trained and no telemetry is
manipulated: the script only re-derives metrics and summaries from committed prediction files,
per-seed tables and scenario tables, and compares them with the published numbers.

    python tools/verify_results.py                 # writes docs/evidence/*
    python tools/verify_results.py --check         # exit 1 if a check fails, writes nothing
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "Results"
OUT = ROOT / "docs" / "evidence"
SPLIT_SHA256 = "e9090530e0ee8b753402d58d9829e662edafed307535d03f2deed7be25454c9e"
TARGETS = ["network", "radio", "both"]
METHODS = ["network_only", "radio_only", "early_fusion", "uniform_late_fusion", "trust_aware_fusion"]


def binary_metrics(y_true, y_pred, probability=None) -> dict:
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    result = {
        "macro_f1": f1_score(y_true, y_pred, average="macro", labels=[0, 1], zero_division=0),
        "recall": tp / (tp + fn), "fpr": fp / (fp + tn),
        "tn": tn, "fp": fp, "fn": fn, "tp": tp,
    }
    if probability is not None:
        result["pr_auc"] = average_precision_score(y_true, probability)
        result["roc_auc"] = roc_auc_score(y_true, probability)
    return result


def exact_sign_flip_p(differences) -> float:
    """Two-sided exact paired sign-flip test on the mean; units are scenarios."""
    d = np.asarray(differences, dtype=float)
    signs = np.array(list(itertools.product([1.0, -1.0], repeat=len(d))))
    return float((np.abs((signs * d).mean(axis=1)) >= abs(d.mean()) - 1e-12).mean())


def holm(p_values) -> np.ndarray:
    p = np.asarray(p_values, dtype=float)
    order = np.argsort(p)
    adjusted = np.empty_like(p)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(p) - rank) * p[index]))
        adjusted[index] = running
    return adjusted


def markdown_table_rows(path: Path, first_cells: int) -> dict:
    """Map the first `first_cells` cells of each pipe-table row to its remaining cells."""
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("|") and not re.match(r"^\|[-| :]+\|$", line):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            rows.setdefault(tuple(cells[:first_cells]), cells[first_cells:])
    return rows


class Checks:
    def __init__(self):
        self.rows = []

    def add(self, area, claim, source, difference, tolerance):
        self.rows.append({"area": area, "claim": claim, "source": source, "max_abs_difference": float(difference),
                          "tolerance": tolerance, "status": "VERIFIED" if difference <= tolerance else "FAILED"})

    def true(self, area, claim, source, condition):
        self.add(area, claim, source, 0.0 if bool(condition) else 1.0, 0.0)


def check_data(c: Checks) -> dict:
    data = pd.read_csv(ROOT / "Multimodal Datasets" / "multimodal_dataset_v2.csv")
    split = pd.read_csv(RESULTS / "split_manifest.csv")
    src = "multimodal_dataset_v2.csv + split_manifest.csv"
    digest = hashlib.sha256((RESULTS / "split_manifest.csv").read_bytes()).hexdigest()
    c.true("data", "split manifest SHA-256 equals the value stored with the deep-learning runs", "configuration_used.json", digest == SPLIT_SHA256)
    c.true("data", "manifest rows map one-to-one onto dataset rows", src, (split.sample_id.values == data.window_id.values).all())
    c.true("data", "no scenario spans two partitions", src, (split.groupby("scenario").partition.nunique() == 1).all())
    c.true("data", "2,702 / 635 / 802 windows and 22 / 6 / 7 scenarios", src,
           [int((split.partition == p).sum()) for p in ("train", "validation", "test")] == [2702, 635, 802]
           and [split[split.partition == p].scenario.nunique() for p in ("train", "validation", "test")] == [22, 6, 7])
    dates = pd.to_datetime(data.timestamp_s, unit="s").dt.date
    benign = data.is_attack == 0
    c.true("data", "no capture date contains both classes", src, not set(dates[benign]) & set(dates[~benign]))
    zero = data.tcp_payload_mean <= 0
    facts = {"attack_windows": int((~benign).sum()), "attack_zero_payload": int((zero & ~benign).sum()),
             "benign_windows": int(benign.sum()), "benign_zero_payload": int((zero & benign).sum())}
    c.true("data", "tcp_payload_mean is zero in every attack window and in 9 benign windows", src,
           facts["attack_zero_payload"] == facts["attack_windows"] and facts["benign_zero_payload"] == 9)
    rule = binary_metrics(data.is_attack[split.partition == "test"], zero[split.partition == "test"].astype(int))
    c.add("data", "one-feature rule (payload <= 0) has test macro-F1 1.0", src, abs(rule["macro_f1"] - 1.0), 0)
    return facts


def check_classical(c: Checks) -> None:
    table = pd.read_csv(RESULTS / "baseline_results.csv")
    for modality in ("network", "radio", "multimodal"):
        p = pd.read_csv(RESULTS / f"{modality}_test_predictions.csv")
        row = table[(table.modality == modality) & table.selected].iloc[0]
        m = binary_metrics(p.y_true, p.y_pred, p.p_attack)
        c.add("classical", f"{modality}: test metrics of the selected model", "baseline_results.csv",
              max(abs(m[k] - row[f"test_{k}"]) for k in m if f"test_{k}" in row), 1e-9)


def check_deep_learning(c: Checks) -> None:
    base = RESULTS / "deep_learning_comparison"
    p = pd.read_csv(base / "test_predictions.csv")
    table = pd.read_csv(base / "per_seed_metrics.csv").set_index(["architecture", "modality", "seed"])
    worst, count = 0.0, 0
    for key, g in p[p.partition == "test"].groupby(["architecture", "modality", "seed"]):
        m = binary_metrics(g.y_true, g.y_pred, g.y_probability)
        worst = max(worst, *(abs(v - table.loc[key, f"test_{k}"]) for k, v in m.items()))
        count += 1
    c.true("deep learning", "90 runs = 6 architectures x 3 inputs x 5 seeds", "test_predictions.csv", count == 90)
    c.add("deep learning", "per-seed test metrics recomputed from predictions", "per_seed_metrics.csv", worst, 1e-6)


def check_manipulation(c: Checks) -> None:
    base = RESULTS / "inference_time_attacks_release"
    d = pd.read_csv(base / "attack_results_per_seed.csv")
    c.true("manipulation", "3,300 evaluations, 22 configurations, 5 conditions", "attack_results_per_seed.csv",
           len(d) == 3300 and d.attack_id.nunique() == 22 and d.cond.nunique() == 5)
    rec = d.tp / (d.tp + d.fn)
    f1a = 2 * d.tp / (2 * d.tp + d.fp + d.fn)
    f1b = (2 * d.tn / (2 * d.tn + d.fp + d.fn)).fillna(0)
    c.add("manipulation", "macro-F1 recomputed from stored confusion counts", "attack_results_per_seed.csv", ((f1a + f1b) / 2 - d.macro_f1).abs().max(), 1e-6)
    c.add("manipulation", "recall recomputed from stored confusion counts", "attack_results_per_seed.csv", (rec - d.recall).abs().max(), 1e-6)
    rows = markdown_table_rows(base / "attack_report.md", 2)
    mean = d.groupby(["architecture", "cond"]).macro_f1.mean()
    worst = max(abs(value - float(rows[key][1])) for key, value in mean.items())
    c.add("manipulation", "report section 4: attacked macro-F1 (30 rows)", "attack_report.md", worst, 5.1e-5)


def check_fusion(c: Checks):
    base = RESULTS / "trust_aware_fusion"
    d = pd.read_csv(base / "trust_fusion_results_per_seed.csv")
    clean = pd.read_csv(base / "clean_comparison_per_seed.csv")
    rows = markdown_table_rows(base / "research_results.md", 2)
    mean = d.groupby(["attack_target", "method"])[["macro_f1", "recall", "fpr", "esr"]].mean()
    worst = max(max(abs(v.macro_f1 - float(rows[k][0])), abs(v.recall - float(rows[k][2])), abs(v.fpr - float(rows[k][3])), abs(v.esr - float(rows[k][4])))
                for k, v in mean.iterrows())
    c.add("fusion", "report section 2: all method x target means (15 rows)", "research_results.md", worst, 5.1e-5)
    rows1 = markdown_table_rows(base / "research_results.md", 1)
    cm = clean.groupby("method").macro_f1.mean()
    c.add("fusion", "report section 1: clean macro-F1", "research_results.md", max(abs(cm[m] - float(rows1[(m,)][1])) for m in METHODS), 5.1e-5)
    ab = pd.read_csv(base / "ablation_results.csv")
    ab_mean = ab.groupby(["ablation", "attack_target"]).macro_f1.mean().unstack()
    c.add("fusion", "report section 3: ablation macro-F1", "research_results.md",
          max(abs(ab_mean.loc[a, t] - float(rows1[(a,)][i])) for a in ab_mean.index for i, t in enumerate(["clean", *TARGETS])), 5.1e-5)
    other = pd.read_csv(RESULTS / "inference_time_attacks_release" / "attack_results_per_seed.csv")
    a = other[other.modality == "multimodal"].set_index(["architecture", "seed", "attack_target", "attack_id"]).macro_f1.sort_index()
    b = d[d.method == "early_fusion"].set_index(["architecture", "seed", "attack_target", "attack_id"]).macro_f1.sort_index()
    if set(a.index) == set(b.index):
        c.add("fusion", "early-fusion rows equal the independent notebook-06 records", "attack_results_per_seed.csv", (a - b.reindex(a.index)).abs().max(), 1e-6)
    else:
        c.true("fusion", "early-fusion rows share keys with the notebook-06 records", "attack_results_per_seed.csv", False)
    cal = pd.read_csv(base / "validation_calibration_summary.csv")
    c.true("fusion", "calibrated beta sits on its lower bound 0.35 in 30/30 runs", "validation_calibration_summary.csv", np.allclose(cal.beta_calibrated, 0.35))

    s = pd.read_csv(base / "trust_fusion_scenario_results.csv")
    acc = s.groupby(["attack_target", "scenario_id", "method"]).attacked_accuracy.mean().unstack()
    runs = d.groupby(["attack_target", "architecture", "seed", "method"]).macro_f1.mean().unstack()
    records = []
    for target in TARGETS:
        for baseline in ("early_fusion", "uniform_late_fusion"):
            ds = acc.loc[target].trust_aware_fusion - acc.loc[target][baseline]
            dr = runs.loc[target].trust_aware_fusion - runs.loc[target][baseline]
            arch = dr.groupby("architecture").mean()
            records.append({"target": target, "baseline": baseline, "mean_diff_macro_f1": dr.mean(),
                            "runs_better": int((dr > 0).sum()), "runs": len(dr), "architectures_better": int((arch > 0).sum()),
                            "mean_diff_macro_f1_without_cnn": arch.drop("cnn").mean(),
                            "mean_diff_scenario_accuracy": ds.mean(), "scenarios_better": int((ds > 0).sum()),
                            "scenarios": len(ds), "p_sign_flip": exact_sign_flip_p(ds)})
    paired = pd.DataFrame(records)
    paired["p_holm"] = holm(paired.p_sign_flip)
    return mean, cm, paired


def compare_single_sensor() -> pd.DataFrame:
    """Trust-aware fusion against the model of the sensor that is not manipulated (descriptive, no test)."""
    base = RESULTS / "trust_aware_fusion"
    runs = pd.read_csv(base / "trust_fusion_results_per_seed.csv").groupby(["attack_target", "method", "architecture", "seed"]).macro_f1.mean()
    s = pd.read_csv(base / "trust_fusion_scenario_results.csv")
    trust = s[s.method == "trust_aware_fusion"].groupby(["attack_target", "scenario_id"]).attacked_accuracy.mean()
    p = pd.read_csv(RESULTS / "deep_learning_comparison" / "test_predictions.csv")
    intact = (p.y_true == p.y_pred).groupby([p.modality, p.scenario_id]).mean()
    records = []
    for target, sensor in (("network", "radio"), ("radio", "network")):
        dr = runs[target, "trust_aware_fusion"] - runs[target, f"{sensor}_only"]
        arch, ds = dr.groupby("architecture").mean(), trust[target] - intact[sensor]
        records.append({"target": target, "baseline": f"{sensor}_only", "mean_diff_macro_f1": dr.mean(), "runs_better": int((dr > 0).sum()), "runs": len(dr),
                        "architectures_better": int((arch > 0).sum()), "mean_diff_macro_f1_without_cnn": arch.drop("cnn").mean(),
                        "scenarios_better": int((ds > 1e-12).sum()), "scenarios": len(ds)})
    return pd.DataFrame(records)


def check_fusion_v2(c: Checks) -> pd.DataFrame:
    """Per-modality calibration variant (version 2) against version 1; returns the paired comparison."""
    data = {v: (pd.read_csv(RESULTS / folder / "trust_fusion_results_per_seed.csv"), pd.read_csv(RESULTS / folder / "trust_fusion_scenario_results.csv"))
            for v, folder in ((1, "trust_aware_fusion"), (2, "trust_aware_fusion_v2"))}
    keys, counts = ["architecture", "seed", "attack_target", "attack_id", "method"], ["tn", "fp", "fn", "tp"]
    d1, d2 = (data[v][0].set_index(keys).sort_index() for v in (1, 2))
    same = d1.index.get_level_values("method") != "trust_aware_fusion"
    c.true("fusion v2", "the four baseline methods have the same counts as in version 1", "trust_aware_fusion_v2/trust_fusion_results_per_seed.csv",
           d1.index.equals(d2.index) and (d1.loc[same, counts] == d2.loc[same, counts]).all(axis=None))
    macro = (2 * d2.tp / (2 * d2.tp + d2.fp + d2.fn) + 2 * d2.tn / (2 * d2.tn + d2.fp + d2.fn)) / 2
    c.add("fusion v2", "macro-F1 recomputed from stored confusion counts", "trust_aware_fusion_v2/trust_fusion_results_per_seed.csv", (macro - d2.macro_f1).abs().max(), 1e-9)
    trust = {v: d[d.method == "trust_aware_fusion"] for v, (d, _) in data.items()}
    runs = {v: t.groupby(["attack_target", "architecture", "seed"]).macro_f1.mean() for v, t in trust.items()}
    scenarios = {v: s[s.method == "trust_aware_fusion"].groupby(["attack_target", "scenario_id"]).attacked_accuracy.mean() for v, (_, s) in data.items()}
    records = []
    for target in TARGETS:
        dr, ds = runs[2][target] - runs[1][target], scenarios[2][target] - scenarios[1][target]
        records.append({"target": target, "v1_macro_f1": runs[1][target].mean(), "v2_macro_f1": runs[2][target].mean(),
                        "v1_abstain": trust[1][trust[1].attack_target == target].abstain_rate.mean(), "v2_abstain": trust[2][trust[2].attack_target == target].abstain_rate.mean(),
                        "runs_better": int((dr > 0).sum()), "runs": len(dr), "scenarios_better": int((ds > 1e-12).sum()), "scenarios": len(ds), "p_sign_flip": exact_sign_flip_p(ds)})
    table = pd.DataFrame(records)
    table["p_holm"] = holm(table.p_sign_flip)
    return table


def check_mamba(c: Checks) -> None:
    base = ROOT / "reports" / "experiment_8"
    fits = pd.read_csv(base / "per_fit_results.csv")
    errors = pd.read_csv(base / "config_summary.csv")
    c.true("mamba", "400 distinct fits: 8 architectures x 5 configurations x 2 seeds x 5 folds", "per_fit_results.csv",
           len(fits) == 400 and not fits.duplicated(["arch", "config", "seed", "fold"]).any())
    c.true("mamba", "71 of 400 fits reached the 100-epoch cap", "per_fit_results.csv", int((~fits.stopped_early.astype(bool)).sum()) == 71)
    chosen = errors[errors.selected.astype(bool)]
    c.true("mamba", "C0 selected for all eight architectures", "config_summary.csv", len(chosen) == 8 and (chosen.config == "C0").all())


def check_payload_ablation(c: Checks) -> None:
    folder = ROOT / "Results/payload_ablation_v1"
    keys = ["protocol", "fold", "feature_set", "variant", "model"]
    runs, scenarios = pd.read_csv(folder / "runs.csv"), pd.read_csv(folder / "scenarios.csv")
    c.true("payload", "252 fits: 21 folds x 2 inputs x 2 variants x 3 models", "payload_ablation_v1/runs.csv", len(runs) == 252 and not runs.duplicated(keys).any())
    wrong = scenarios.assign(wrong=scenarios.n * (1 - scenarios.accuracy)).groupby(keys).wrong.sum()
    c.add("payload", "errors per run equal the sum over scenarios", "payload_ablation_v1/scenarios.csv", (runs.set_index(keys).eval("fp + fn") - wrong).abs().max(), 1e-6)
    shifted = pd.read_csv(ROOT / "Results/temporal_diagnostics/cross_superfamily_results.csv")
    stored = pd.concat([pd.read_csv(ROOT / "Results/diagnostics/runs_long.csv"), shifted.assign(fold=shifted.protocol.str[3:])])
    j = runs[runs.variant == "with"].merge(stored, on=["protocol", "fold", "feature_set", "model"], suffixes=("", "_stored"))
    changed = (j.fp - j.fp_stored).abs() + (j.fn - j.fn_stored).abs()
    c.true("payload", "control runs: 110 of 126 repeat notebooks 08/09 exactly", "runs_long.csv + cross_superfamily_results.csv", len(j) == 126 and (changed == 0).sum() == 110)
    c.true("payload", "other control runs differ in at most 2.3% of windows (PortScan: 2 of 8)", "runs_long.csv + cross_superfamily_results.csv",
           (changed / j.n_test)[j.fold != "PortScan"].max() < 0.023 and changed[j.fold == "PortScan"].max() == 2)


def metrics_from_counts(frame: pd.DataFrame) -> pd.DataFrame:
    """Accuracy, macro-F1, attack recall and false-positive rate from stored confusion counts."""
    tn, fp, fn, tp = (frame[k].astype(float) for k in ("tn", "fp", "fn", "tp"))

    def ratio(a, b):
        return (a / b.where(b > 0)).fillna(0.0)

    return pd.DataFrame({"accuracy": (tn + tp) / (tn + fp + fn + tp), "macro_f1": (ratio(2 * tp, 2 * tp + fp + fn) + ratio(2 * tn, 2 * tn + fp + fn)) / 2,
                         "attack_recall": tp / (tp + fn).where(tp + fn > 0), "fpr": fp / (fp + tn).where(fp + tn > 0)})


def largest_gap(a: pd.DataFrame, b: pd.DataFrame) -> float:
    """Largest absolute difference; infinite if a value is missing on one side only or the rows differ."""
    b = b.reindex(index=a.index, columns=a.columns)
    if len(a) != len(b) or not (a.isna() == b.isna()).all().all():
        return float("inf")
    return float((a - b).abs().max().max())


def mean_autocorrelation(data: pd.DataFrame, features, lag: int, gap: float = 2) -> pd.Series:
    """Lag-k autocorrelation per feature, averaged over runs of windows without a gap above `gap` seconds (notebook 09)."""
    rows = data.sort_values(["scenario", "timestamp_s"])
    sequence = (rows.scenario.ne(rows.scenario.shift()) | rows.timestamp_s.diff().gt(gap)).cumsum()
    values = {name: [] for name in features}
    for _, block in rows.groupby(sequence):
        if len(block) <= lag:
            continue
        for name in features:
            x = block[name].to_numpy(float)
            a, b = x[:-lag], x[lag:]
            ok = np.isfinite(a) & np.isfinite(b)
            if np.nanstd(x) > 0 and ok.sum() > 2 and a[ok].std() > 0 and b[ok].std() > 0:
                values[name].append(np.corrcoef(a[ok], b[ok])[0, 1])
    return pd.Series({name: float(np.mean(v)) for name, v in values.items()})


def check_unseen_conditions(c: Checks) -> None:
    """Notebooks 08-10: rebuild the summaries and the numbers used in the paper from per-run records."""
    diag, temporal, shift = (RESULTS / name for name in ("diagnostics", "temporal_diagnostics", "trust_fusion_shift"))
    measures = ["accuracy", "macro_f1", "attack_recall", "fpr"]
    keys = ["protocol", "feature_set", "model"]
    runs = pd.read_csv(diag / "runs_long.csv")
    groups = pd.read_csv(temporal / "cross_superfamily_results.csv")
    clean = pd.read_csv(shift / "clean_fusion_results.csv")
    attacked = pd.read_csv(shift / "attack_fusion_results.csv")
    for name, frame in (("diagnostics/runs_long.csv", runs), ("temporal_diagnostics/cross_superfamily_results.csv", groups),
                        ("trust_fusion_shift/clean_fusion_results.csv", clean), ("trust_fusion_shift/attack_fusion_results.csv", attacked)):
        c.add("unseen conditions", f"metrics recomputed from stored confusion counts ({len(frame)} rows)", name, largest_gap(metrics_from_counts(frame), frame[measures]), 1e-9)

    rebuilt = runs[keys + ["fold"]].join(metrics_from_counts(runs)).groupby(keys).agg(
        n_folds=("fold", "nunique"), macro_f1=("macro_f1", "mean"), macro_f1_std=("macro_f1", "std"), accuracy=("accuracy", "mean"),
        attack_recall=("attack_recall", "mean"), attack_recall_std=("attack_recall", "std"), fpr=("fpr", "mean"), fpr_max=("fpr", "max"))
    stored = pd.read_csv(diag / "protocol_summary.csv").set_index(keys)
    c.add("unseen conditions", "notebook 08 summary rebuilt from its runs (36 rows)", "diagnostics/protocol_summary.csv", largest_gap(rebuilt, stored), 1e-9)
    worst_fpr = rebuilt.fpr_max.xs("benign_scenario_holdout").groupby("feature_set").max()
    c.add("unseen conditions", "paper: worst false-positive rate on a held-out benign scenario (multimodal 3.8%, radio 13.6%)", "diagnostics/runs_long.csv",
          max(abs(worst_fpr["multimodal"] - 0.038), abs(worst_fpr["radio"] - 0.136)), 0.00051)
    c.true("unseen conditions", "that rate is highest for the radio models", "diagnostics/runs_long.csv", worst_fpr.idxmax() == "radio")

    recall = pd.concat([rebuilt.attack_recall, groups[keys].join(metrics_from_counts(groups)).set_index(keys).attack_recall]).sort_index()
    lines = (ROOT / "paper/tables/holdouts.tex").read_text(encoding="utf-8").splitlines()
    worst = 0.0
    for key, label in (("official_scenario_split", "Official split"), ("leave_one_attack_family", "Unseen attack family"), ("leave_one_date_out", "Unseen capture date"),
                       ("no_DoS", "DoS group unseen"), ("no_DDoS", "DDoS group unseen")):
        cells = next(line for line in lines if line.startswith(label)).rstrip("\\ ").split("&")[1:]
        for modality, cell in zip(("network", "radio", "multimodal"), cells):
            low, high = map(float, cell.split("--"))
            values = recall.loc[key, modality]
            worst = max(worst, abs(values.min() - low), abs(values.max() - high))
    c.add("unseen conditions", "paper table of recall under unseen conditions (15 ranges)", "paper/tables/holdouts.tex", worst, 0.00051)

    fused = clean[["protocol", "method"]].join(metrics_from_counts(clean)).set_index(["protocol", "method"]).attack_recall
    published = {"trust_aware_fusion": (0.252, 0.217), "uniform_late_fusion": (0.379, 0.311), "early_fusion": (0.165, 0.615)}
    gaps = [abs(fused[protocol, method] - value[i]) for method, value in published.items() for i, protocol in enumerate(("no_DDoS", "no_DoS"))]
    gaps += [abs(max(fused[protocol, "network_only"], fused[protocol, "radio_only"]) - value) for protocol, value in (("no_DDoS", 0.927), ("no_DoS", 0.272))]
    c.add("unseen conditions", "paper: recall of fusion and of the better sensor on unseen attack groups (8 values)", "trust_fusion_shift/clean_fusion_results.csv", max(gaps), 0.00051)
    summary = attacked.groupby(["protocol", "attack_target", "method"]).agg(
        macro_f1=("macro_f1", "mean"), macro_f1_worst=("macro_f1", "min"), recall=("attack_recall", "mean"), fpr=("fpr", "mean"))
    c.add("unseen conditions", "notebook 10 manipulation summary rebuilt from its runs (18 rows)", "trust_fusion_shift/attack_fusion_summary.csv",
          largest_gap(summary, pd.read_csv(shift / "attack_fusion_summary.csv").set_index(["protocol", "attack_target", "method"])), 1e-9)

    lags = pd.read_csv(temporal / "feature_autocorrelation.csv").set_index("feature")
    data = pd.read_csv(ROOT / "Multimodal Datasets" / "multimodal_dataset_v2.csv")
    again = pd.DataFrame({f"lag{k}": mean_autocorrelation(data, lags.index, k) for k in (1, 5, 15)})
    c.add("unseen conditions", "autocorrelation of 61 features recomputed from the dataset", "temporal_diagnostics/feature_autocorrelation.csv", largest_gap(again, lags), 1e-9)
    c.add("unseen conditions", "mean lag-1 autocorrelation 0.24", "multimodal_dataset_v2.csv", abs(again.lag1.mean() - 0.24), 0.005)
    c.add("unseen conditions", "design effect about 1.8, from lags 1, 5 and 15", "multimodal_dataset_v2.csv", abs(1 + 2 * again.clip(lower=0).mean().sum() - 1.8), 0.05)

    # No record below run level is stored for these two, so the paper is only compared with the stored value.
    abstain = clean[clean.method == "trust_aware_fusion"].set_index("protocol").abstain_rate
    c.add("unseen conditions", "stored value only: abstention 82.5% without DDoS and 25.2% without DoS", "trust_fusion_shift/clean_fusion_results.csv",
          max(abs(abstain["no_DDoS"] - 0.825), abs(abstain["no_DoS"] - 0.252)), 0.00051)
    c.add("unseen conditions", "stored value only: capture date predicted with balanced accuracy 0.986", "diagnostics/date_predictability.csv",
          abs(pd.read_csv(diag / "date_predictability.csv").balanced_accuracy.iloc[0] - 0.986), 0.00051)


def run():
    c = Checks()
    facts = check_data(c)
    check_classical(c)
    check_deep_learning(c)
    check_manipulation(c)
    mean, clean, paired = check_fusion(c)
    v2 = check_fusion_v2(c)
    check_mamba(c)
    check_payload_ablation(c)
    check_unseen_conditions(c)
    return pd.DataFrame(c.rows), facts, mean, clean, paired, v2


def write(checks, facts, paired, v2) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    checks.to_csv(OUT / "verification_checks.csv", index=False, lineterminator="\n")
    paired.to_csv(OUT / "fusion_paired_comparison.csv", index=False, float_format="%.6f", lineterminator="\n")
    lines = ["# Evidence verification", "", "Generated by `python tools/verify_results.py`. Historical artifacts are read, never written.", "",
             "| Area | Claim | Compared with | Max abs. difference | Status |", "|---|---|---|---:|---|"]
    lines += [f"| {r.area} | {r.claim} | `{r.source}` | {r.max_abs_difference:.2g} | {r.status} |" for r in checks.itertuples()]
    lines += ["", "## Trust-aware fusion against its baselines (post-hoc re-analysis of stored records)", "",
              "Positive = trust-aware fusion is better. Macro-F1 is averaged over 22 manipulations per run (6 architectures x 5 seeds = 30 runs). "
              "The test uses the 7 test scenarios as units (accuracy averaged over architectures, seeds and manipulations); "
              "its smallest attainable two-sided p-value is 0.0156, and Holm adjustment covers the six comparisons.", "",
              "| Manipulated | Baseline | Macro-F1 diff. | Runs better | Archs better | Diff. without CNN | Scenarios better | p | p (Holm) |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    lines += [f"| {r.target} | {r.baseline} | {r.mean_diff_macro_f1:+.4f} | {r.runs_better}/{r.runs} | {r.architectures_better}/6 | "
              f"{r.mean_diff_macro_f1_without_cnn:+.4f} | {r.scenarios_better}/{r.scenarios} | {r.p_sign_flip:.4f} | {r.p_holm:.4f} |" for r in paired.itertuples()]
    single = compare_single_sensor()
    single.to_csv(OUT / "fusion_single_sensor_comparison.csv", index=False, float_format="%.6f", lineterminator="\n")
    lines += ["", "Against the single sensor that is not manipulated (descriptive, not tested):", "",
              "| Manipulated | Intact sensor | Macro-F1 diff. | Runs better | Archs better | Diff. without CNN | Scenarios better |", "|---|---|---:|---:|---:|---:|---:|"]
    lines += [f"| {r.target} | {r.baseline} | {r.mean_diff_macro_f1:+.4f} | {r.runs_better}/{r.runs} | {r.architectures_better}/6 | "
              f"{r.mean_diff_macro_f1_without_cnn:+.4f} | {r.scenarios_better}/{r.scenarios} |" for r in single.itertuples()]
    v2.to_csv(OUT / "fusion_v2_comparison.csv", index=False, float_format="%.6f", lineterminator="\n")
    lines += ["", "## Version 2 of trust-aware fusion against version 1 (post-hoc)", "",
              "Version 1 is the main method. Same test as above; Holm adjustment covers these three comparisons.", "",
              "| Manipulated | Macro-F1 v1 | Macro-F1 v2 | Abstention v1 | Abstention v2 | Runs v2 better | Scenarios v2 better | p | p (Holm) |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    lines += [f"| {r.target} | {r.v1_macro_f1:.4f} | {r.v2_macro_f1:.4f} | {r.v1_abstain:.1%} | {r.v2_abstain:.1%} | {r.runs_better}/{r.runs} | "
              f"{r.scenarios_better}/{r.scenarios} | {r.p_sign_flip:.4f} | {r.p_holm:.4f} |" for r in v2.itertuples()]
    lines += ["", "## Payload shortcut", "",
              f"`tcp_payload_mean` is zero in {facts['attack_zero_payload']:,} of {facts['attack_windows']:,} attack windows and in "
              f"{facts['benign_zero_payload']} of {facts['benign_windows']:,} benign windows.", ""]
    (OUT / "VERIFICATION.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="do not write files; only set the exit code")
    args = parser.parse_args()
    checks, facts, _, _, paired, v2 = run()
    if not args.check:
        write(checks, facts, paired, v2)
    failed = checks[checks.status != "VERIFIED"]
    print(f"{len(checks) - len(failed)}/{len(checks)} checks verified")
    if len(failed):
        print(failed.to_string(index=False))
    return int(bool(len(failed)))


if __name__ == "__main__":
    sys.exit(main())
