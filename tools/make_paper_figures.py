"""Draw the manuscript figures from stored records:  python tools/make_paper_figures.py"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "figures"
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE, AQUA, GRAY = "#257de0", "#f47230", "#00b894", "#8c8c8c"
plt.rcParams.update({"font.size": 8, "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "text.color": INK, "xtick.color": MUTED,
                     "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
                     "pdf.fonttype": 42, "savefig.bbox": "tight", "axes.titlesize": 8})
TITLES = {"network": "Network manipulated", "radio": "Radio manipulated", "both": "Both manipulated"}


def style(ax):
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def save(fig, name):
    for suffix, options in (("pdf", {"metadata": {"CreationDate": None}}), ("png", {"dpi": 200})):
        fig.savefig(OUT / f"{name}.{suffix}", **options)
    plt.close(fig)


def fusion_methods():
    d = pd.read_csv(ROOT / "Results/trust_aware_fusion/trust_fusion_results_per_seed.csv")
    mean = d.groupby(["attack_target", "method"]).macro_f1.mean()
    names = {"trust_aware_fusion": "Trust-aware fusion", "uniform_late_fusion": "Uniform late fusion", "early_fusion": "Early fusion",
             "radio_only": "Radio only", "network_only": "Network only"}
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 1.8), sharey=True, sharex=True)
    for ax, target in zip(axes, TITLES):
        for row, method in enumerate(reversed(names)):
            value = mean[target, method]
            ax.plot(value, row, "o", ms=7, color=BLUE if method == "trust_aware_fusion" else GRAY, mec="white", mew=1)
            left = value > 0.97
            ax.annotate(f"{value:.3f}", (value, row), xytext=(-7 if left else 7, 0), textcoords="offset points", va="center", ha="right" if left else "left", fontsize=7)
        ax.set_yticks(range(5), list(reversed(names.values())))
        ax.set_title(TITLES[target], loc="left")
        ax.set_xlim(0.84, 1.005)
        ax.set_ylim(-0.6, 4.6)
        style(ax)
    axes[1].set_xlabel("Mean macro-F1 (6 architectures, 5 seeds, 22 manipulations)")
    save(fig, "fusion_methods")


def scenario_differences():
    s = pd.read_csv(ROOT / "Results/trust_aware_fusion/trust_fusion_scenario_results.csv")
    a = s.groupby(["attack_target", "scenario_id", "method"]).attacked_accuracy.mean().unstack()
    scenarios = ["PortScan1", "UDP3", "TCP3", "SYN2", "DDOSTCP2", "DDOSTCP1", "Benign4"]
    windows = s.groupby("scenario_id").n_windows.first()
    fig, axes = plt.subplots(1, 3, figsize=(7.1, 2.2), sharey=True, sharex=True)
    for ax, target in zip(axes, TITLES):
        for offset, baseline, color, label in ((0.16, "early_fusion", BLUE, "vs early fusion"), (-0.16, "uniform_late_fusion", ORANGE, "vs uniform late fusion")):
            diff = a.loc[target].trust_aware_fusion - a.loc[target][baseline]
            ax.plot([diff[k] for k in scenarios], [i + offset for i in range(7)], "o", ms=6, color=color, mec="white", mew=0.8, label=label)
        ax.axvline(0, color=MUTED, lw=1)
        ax.set_yticks(range(7), [f"{k} (n={windows[k]})" for k in scenarios])
        ax.set_title(TITLES[target], loc="left")
        style(ax)
    axes[1].set_xlabel("Accuracy difference, trust-aware minus baseline")
    axes[0].figure.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.08))
    save(fig, "scenario_differences")


def holdouts():
    p = pd.read_csv(ROOT / "Results/diagnostics/protocol_summary.csv")
    x = pd.read_csv(ROOT / "Results/temporal_diagnostics/cross_superfamily_results.csv")
    p, x = p[p.model == "rf"], x[x.model == "rf"]
    rows = [("Official split", p[p.protocol == "official_scenario_split"]), ("Unseen attack family", p[p.protocol == "leave_one_attack_family"]),
            ("Unseen capture date", p[p.protocol == "leave_one_date_out"]), ("DoS group unseen", x[x.protocol == "no_DoS"]), ("DDoS group unseen", x[x.protocol == "no_DDoS"])]
    fig, ax = plt.subplots(figsize=(3.5, 2.3))
    for offset, feature_set, color in ((0.2, "network", BLUE), (0, "radio", ORANGE), (-0.2, "multimodal", AQUA)):
        ax.plot([r.set_index("feature_set").attack_recall[feature_set] for _, r in rows], [4 - i + offset for i in range(5)], "o", ms=6, color=color,
                mec="white", mew=0.8, label=feature_set.capitalize(), clip_on=False, zorder=3)
    ax.set_yticks(range(5), [name for name, _ in reversed(rows)])
    ax.set_xlim(0, 1)
    ax.set_xlabel("Attack recall (random forest)")
    style(ax)
    ax.legend(loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.35, 1.18), handletextpad=0.1, columnspacing=1)
    save(fig, "holdouts")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fusion_methods()
    scenario_differences()
    holdouts()
