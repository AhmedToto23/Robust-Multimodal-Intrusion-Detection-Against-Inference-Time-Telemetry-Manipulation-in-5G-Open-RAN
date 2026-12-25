"""Draw the manuscript figures from stored records:  python tools/make_paper_figures.py"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "figures"
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#8c8c8c"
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



if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    fusion_methods()
    scenario_differences()
