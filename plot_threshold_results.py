import csv
import os
import matplotlib.pyplot as plt


INPUT_FILE = "results/summary_threshold_experiments.csv"
OUTPUT_DIR = "results"


def load_rows(filename):
    rows = []

    with open(filename, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            rows.append({
                key: float(value)
                for key, value in row.items()
            })

    return rows


def plot_threshold_metric(rows, metric, ylabel, title, filename):
    rows = sorted(rows, key=lambda row: row["threshold"])

    thresholds = [row["threshold"] for row in rows]
    means = [row[f"{metric}_mean"] for row in rows]

    lower_errors = [
        row[f"{metric}_mean"] - row[f"{metric}_ci_low"]
        for row in rows
    ]

    upper_errors = [
        row[f"{metric}_ci_high"] - row[f"{metric}_mean"]
        for row in rows
    ]

    plt.figure(figsize=(7, 5))

    plt.errorbar(
        thresholds,
        means,
        yerr=[lower_errors, upper_errors],
        marker="o",
        capsize=5,
        linewidth=2,
        color="#2ca02c"
    )

    plt.xlabel("Threshold value (T)")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.xticks(thresholds)
    plt.grid(linestyle="--", alpha=0.35)
    plt.tight_layout()

    plt.savefig(
        os.path.join(OUTPUT_DIR, filename),
        dpi=300
    )

    plt.close()


if __name__ == "__main__":
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    rows = load_rows(INPUT_FILE)

    plot_threshold_metric(
        rows,
        metric="avg_latency",
        ylabel="Average latency (time units)",
        title="Latency versus adaptive threshold",
        filename="fig9_latency_vs_threshold.png"
    )

    plot_threshold_metric(
        rows,
        metric="avg_overhead",
        ylabel="Average overhead (extra checks per request)",
        title="Overhead versus adaptive threshold",
        filename="fig10_overhead_vs_threshold.png"
    )

    plot_threshold_metric(
        rows,
        metric="ryw_violation_rate",
        ylabel="RYW violation rate",
        title="RYW violations versus adaptive threshold",
        filename="fig11_ryw_vs_threshold.png"
    )

    plot_threshold_metric(
        rows,
        metric="mr_violation_rate",
        ylabel="MR violation rate",
        title="MR violations versus adaptive threshold",
        filename="fig12_mr_vs_threshold.png"
    )

    print("Threshold graphs generated successfully in the results folder.")