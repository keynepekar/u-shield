"""Render the paired comparison across seeds 42–44 from the verified aggregate reports."""
import json
from statistics import mean
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

targets = ("ICMP", "SYN", "UDP")
roots = (Path("."), Path("seed-43"), Path("seed-44"))
reports = [
    [json.loads((root / target / "comparison.json").read_text(encoding="utf-8")) for root in roots]
    for target in targets
]
arms = ("held_out", "exposed")
colors = ("#A3472C", "#11786C")
labels = ("Target absent from training", "Target represented in training")
ink, muted, grid = "#1B2B4A", "#465878", "#DDE5F2"
plt.rcParams.update({"font.size": 13, "font.family": "DejaVu Sans", "text.color": ink,
                     "axes.labelcolor": ink, "xtick.color": ink, "ytick.color": muted})
fig, axes = plt.subplots(1, 2, figsize=(13.2, 6.2), facecolor="#F4F7FC")
fig.subplots_adjust(left=.08, right=.97, top=.68, bottom=.19, wspace=.29)
for ax, title, metric in zip(axes, (
        "Attacks flagged with SL rejection", "Benign rows withheld by SL rejection"),
        ("attack_recall", "benign_abstention_rate")):
    ax.set_facecolor("white")
    ax.set_title(title, fontweight="bold", fontsize=14, loc="left", pad=12)
    ax.set_axisbelow(True)
    ax.set_ylim(0, 110)
    ax.set_yticks(range(0, 101, 20))
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.grid(axis="y", color=grid, linewidth=.8)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks(range(3), targets, fontweight="bold")
    for idx, (arm, color, label) in enumerate(zip(arms, colors, labels)):
        observations = [
            [100 * run["arms"][arm]["metrics"]["random_forest"]["sl_support"]["ood"]["rates"][metric]
             for run in runs]
            for runs in reports
        ]
        rates = [mean(values) for values in observations]
        spread = ([rate - min(values) for rate, values in zip(rates, observations)],
                  [max(values) - rate for rate, values in zip(rates, observations)])
        offset = -0.17 if idx == 0 else 0.17
        ax.bar([i + offset for i in range(3)], rates, width=.29, color=color, label=label, zorder=3)
        ax.errorbar([i + offset for i in range(3)], rates, yerr=spread, fmt="none",
                    color=ink, linewidth=1.2, capsize=4, zorder=4)
        for i, (rate, values) in enumerate(zip(rates, observations)):
            ax.text(i + offset, max(values) + 2, f"{rate:.1f}%" if rate else "0%",
                    ha="center", fontsize=10, color=color, fontweight="bold")
fig.text(.075, .95, "U-SHIELD    /    PAIRED TRAINING EXPERIMENT",
         fontsize=10, color=muted, fontweight="bold")
fig.text(.075, .87, "Training exposure changes which alerts survive rejection",
         fontsize=22, fontweight="bold")
fig.text(.075, .815, "Same test records and training budget within each pair  ·  Random forest  ·  Seeds 42–44",
         fontsize=12, color=muted)
handles, names = axes[0].get_legend_handles_labels()
fig.legend(handles, names, loc="lower center", bbox_to_anchor=(.51, .09),
           frameon=False, ncol=2, fontsize=11)
fig.text(.075, .04, "Exploratory CICIoT2023  ·  68 CSV files  ·  Bars show the mean and whiskers show the range across three seeds",
         fontsize=10, color=muted)
fig.savefig("rejet-exposition-3-seeds.png", dpi=180, facecolor=fig.get_facecolor())
