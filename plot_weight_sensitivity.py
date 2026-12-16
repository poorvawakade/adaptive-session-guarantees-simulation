"""Plot results/weight_sensitivity.csv -> results/fig_weight_sensitivity.png"""
import csv
from collections import defaultdict
import matplotlib.pyplot as plt

rows = list(csv.DictReader(open("results/weight_sensitivity.csv", encoding="utf-8")))
groups = defaultdict(list)
for r in rows: groups[r["weights"]].append(r)
colors = ["#d62728", "#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e"]
markers = ["o", "s", "^", "D", "v"]
fig, axes = plt.subplots(2, 1, figsize=(7, 7.2), sharex=True)
for ax, key, lab in ((axes[0], "ryw", "RYW violation rate (%)"), (axes[1], "mr", "MR violation rate (%)")):
    for (name, g), c, m in zip(groups.items(), colors, markers):
        g = sorted(g, key=lambda r: float(r["strong_share_mean"]))
        x = [float(r["strong_share_mean"]) for r in g]
        y = [float(r[key + "_mean"]) for r in g]
        e = [float(r[key + "_ci"]) for r in g]
        ax.errorbar(x, y, yerr=e, marker=m, color=c, label=name, capsize=3, linewidth=1.4, markersize=6, alpha=.9)
    ax.set_ylabel(lab); ax.grid(alpha=.3)
axes[1].set_xlabel("Requests executed in Strong mode (%)")
axes[0].legend(title="weights (M, W, A)", fontsize=8, title_fontsize=8)
axes[0].set_title("Weight sensitivity of the risk score (10% migration, 30 runs, 95% CI)", fontsize=10)
fig.tight_layout(); fig.savefig("results/fig_weight_sensitivity.png", dpi=150)
