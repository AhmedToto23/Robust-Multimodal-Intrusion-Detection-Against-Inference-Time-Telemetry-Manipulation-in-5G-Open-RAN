"""Draw architecture.png: the trust-aware fusion flow of trust_fusion.py + 07_trust_aware_fusion.ipynb.

Run from the repository root:  python tools/generate_architecture.py
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

NET, RAD, FUSE, OFF, OUT = "#dbeafe", "#dcfce7", "#fef3c7", "#f3f4f6", "#fde2e2"
fig, ax = plt.subplots(figsize=(13, 13.6))
ax.set_xlim(0, 13)
ax.set_ylim(0.2, 13.8)
ax.axis("off")


def box(x, y, w, h, title, body="", color=OFF, dashed=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=color, ec="#374151", lw=1.3, ls="--" if dashed else "-"))
    ax.text(x, y + (h / 2 - 0.25 if body else 0), title, ha="center", va="center", fontsize=11.5, weight="bold")
    if body:
        ax.text(x, y - 0.22, body, ha="center", va="center", fontsize=9.8, linespacing=1.5)


def arrow(x1, y1, x2, y2, dashed=False):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color="#374151", lw=1.3, ls="--" if dashed else "-"))


box(6.5, 13.25, 7.6, 0.8, "Aligned 1-second window (network + radio)",
    "UTC-second alignment; split by scenario", OFF)
for x, c, name, n in [(3.1, NET, "Network", 29), (9.9, RAD, "Radio", 32)]:
    k = name[0] if name == "Network" else "R"
    box(x, 11.8, 4.6, 1.15, f"{name} features  Z_{k}  ({n})",
        "saved training median imputation\n+ standardisation", c)
    box(x, 10.2, 4.6, 0.95, f"{name}-only model (saved)", f"attack probability  P_{k}", c)
    box(x, 7.95, 4.6, 2.2, f"{name} reliability estimator",
        "Mahalanobis distance (Ledoit-Wolf)\ntop-15% feature deviation\n"
        f"training-median match (dropout)\nentropy of P_{k}\n"
        f"excess over clean training quantile → anomaly A_{k}", c)
    arrow(6.5 + (-1.7 if x < 6.5 else 1.7), 12.83, x, 12.39)
    arrow(x, 11.2, x, 10.69)
    arrow(x, 9.71, x, 9.07)
    side = x - 2.55 if x < 6.5 else x + 2.55
    ax.plot([x - 2.32 if x < 6.5 else x + 2.32, side, side], [11.8, 11.8, 8.6], color="#374151", lw=1.3)
    arrow(side, 8.6, x - 2.32 if x < 6.5 else x + 2.32, 8.6)

box(6.5, 5.65, 8.6, 1.45, "Trust scores with disagreement gate",
    "β_eff = β (1 + γ |P_N − P_R|)\nT_N = exp(−β_eff · A_N)        T_R = exp(−β_eff · A_R)", FUSE)
arrow(3.1, 6.83, 4.4, 6.4)
arrow(9.9, 6.83, 8.6, 6.4)

box(4.0, 3.45, 5.4, 1.45, "Adaptive late fusion",
    "P_F = (π_N T_N P_N + π_R T_R P_R)\n/ (π_N T_N + π_R T_R + ε)\nif both weights ≈ 0: mean of P_N, P_R", FUSE)
box(10.0, 3.45, 4.6, 1.45, "Uncertainty check",
    "uncertain  iff\nT_N < τ_unc  AND  T_R < τ_unc", FUSE)
arrow(5.2, 4.9, 4.5, 4.21)
arrow(7.8, 4.9, 9.3, 4.21)

box(4.0, 1.6, 5.4, 1.0, "Forced decision", "attack if P_F ≥ 0.5, else benign\n(used for the main metrics)", OUT)
box(10.0, 1.6, 4.6, 1.0, "Selective decision", "“uncertain” if flagged,\notherwise the forced decision", OUT)
arrow(4.0, 2.71, 4.0, 2.12)
arrow(10.0, 2.71, 10.0, 2.12)
arrow(6.72, 1.6, 7.68, 1.6)

ax.text(6.5, 0.55, "Fitted on clean training data: reference statistics.   "
        "Calibrated on clean validation data: β and τ_unc (limited to set ranges).",
        ha="center", fontsize=10, style="italic")
fig.savefig("docs/figures/architecture.png", dpi=160, bbox_inches="tight", facecolor="white")
print("wrote docs/figures/architecture.png")
