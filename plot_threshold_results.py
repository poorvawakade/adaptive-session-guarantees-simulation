import csv
import math
from pathlib import Path

import matplotlib.pyplot as plt


PROJECT_DIR = Path(__file__).resolve().parent
INPUT_FILE = PROJECT_DIR / "results" / "summary_threshold_experiments.csv"
OUTPUT_DIR = PROJECT_DIR / "results"

MIGRATION_PROB = 0.3
EXPECTED_THRESHOLDS = [1, 2, 3, 4]
ADAPTIVE_COLOR = "#ff7f0e"

METRICS = [
    (
        "avg_latency",
        "Average latency (time units)",
        "Average latency versus adaptive threshold",
        1,
        "fig9_latency_vs_threshold",
    ),
    (
        "avg_overhead",
        "Average consistency overhead\n(checks/request)",
        "Consistency overhead versus adaptive threshold",
        1,
        "fig10_overhead_vs_threshold",
    ),
    (
        "ryw_violation_rate",
        "RYW violation rate (%)",
        "RYW violations versus adaptive threshold",
        100,
        "fig11_ryw_vs_threshold",
    ),
    (
        "mr_violation_rate",
        "MR violation rate (%)",
        "MR violations versus adaptive threshold",
        100,
        "fig12_mr_vs_threshold",
    ),
]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 12,
    "axes.titlesize": 13,
    "axes.labelsize": 12,
    "xtick.labelsize": 11,
    "ytick.labelsize": 11,
    "legend.fontsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
})


def load_rows(filename):
    required = {"threshold", "migration_prob", "n_runs"}

    for metric, *_ in METRICS:
        required.update({
            f"{metric}_mean",
            f"{metric}_ci_low",
            f"{metric}_ci_high",
        })

    rows = []

    with filename.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing CSV columns: {sorted(missing)}")

        for line_number, row in enumerate(reader, start=2):
            converted = {
                key: float(row[key])
                for key in required
            }

            if not all(
                math.isfinite(value)
                for value in converted.values()
            ):
                raise ValueError(
                    f"Non-finite numeric value on line {line_number}"
                )

            rows.append(converted)

    selected = [
        row for row in rows
        if math.isclose(
            row["migration_prob"], MIGRATION_PROB, abs_tol=1e-9
        )
    ]

    if not selected:
        raise ValueError(
            f"No rows found for migration probability {MIGRATION_PROB}"
        )

    return sorted(selected, key=lambda row: row["threshold"])


def metric_values(row, metric, scale):
    average = row[f"{metric}_mean"]
    lower = row[f"{metric}_ci_low"]
    upper = row[f"{metric}_ci_high"]

    if lower > average + 1e-10 or upper < average - 1e-10:
        raise ValueError(
            f"Invalid CI for {metric} at T={row['threshold']:g}"
        )

    return (
        average * scale,
        max(0.0, average - lower) * scale,
        max(0.0, upper - average) * scale,
    )


def validate_rows(rows):
    thresholds = [row["threshold"] for row in rows]

    if thresholds != EXPECTED_THRESHOLDS:
        raise ValueError(
            "Expected exactly one row for each threshold "
            f"{EXPECTED_THRESHOLDS}; found {thresholds}"
        )

    if any(row["n_runs"] != 30 for row in rows):
        raise ValueError("Expected 30 runs for every threshold.")

    for row in rows:
        for metric, _, _, scale, _ in METRICS:
            metric_values(row, metric, scale)

    print("\nAdaptive policy: migration = 30%; 30 runs")
    print("T   Latency    Overhead    RYW (%)    MR (%)")

    for row in rows:
        print(
            f"{row['threshold']:g}   "
            f"{row['avg_latency_mean']:.6f}   "
            f"{row['avg_overhead_mean']:.6f}    "
            f"{100 * row['ryw_violation_rate_mean']:.4f}    "
            f"{100 * row['mr_violation_rate_mean']:.4f}"
        )


def plot_threshold_metric(
    rows, metric, ylabel, title, scale, filename_stem
):
    thresholds = [row["threshold"] for row in rows]
    values = [
        metric_values(row, metric, scale)
        for row in rows
    ]

    means = [value[0] for value in values]
    lower_errors = [value[1] for value in values]
    upper_errors = [value[2] for value in values]

    fig, ax = plt.subplots(figsize=(7.2, 5.2))

    ax.errorbar(
        thresholds,
        means,
        yerr=[lower_errors, upper_errors],
        color=ADAPTIVE_COLOR,
        marker="s",
        linestyle="--",
        label="Adaptive",
        linewidth=1.8,
        markersize=7,
        capsize=5,
        capthick=1.2,
        elinewidth=1.2,
    )

    ax.set_xlabel("Threshold T")
    ax.set_ylabel(ylabel)
    ax.set_title(title, pad=12)

    ax.set_xticks(EXPECTED_THRESHOLDS)
    ax.set_xticklabels([
        str(threshold) for threshold in EXPECTED_THRESHOLDS
    ])

    ax.set_xlim(0.8, 4.2)
    ax.set_axisbelow(True)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.set_ylim(bottom=0)
    ax.margins(y=0.15)
    ax.legend(loc="best", frameon=True)

    fig.text(
        0.5,
        0.015,
        "Mean with 95% confidence intervals; "
        "30 runs per threshold; migration = 30%",
        ha="center",
        fontsize=9,
    )

    fig.tight_layout(rect=(0, 0.055, 1, 1))

    for extension in ("png", "pdf"):
        output_path = OUTPUT_DIR / f"{filename_stem}.{extension}"
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"Saved: {output_path.name}")

    plt.close(fig)


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    rows = load_rows(INPUT_FILE)
    validate_rows(rows)

    for metric, ylabel, title, scale, filename_stem in METRICS:
        plot_threshold_metric(
            rows,
            metric,
            ylabel,
            title,
            scale,
            filename_stem,
        )

    print("\nCompleted: four PNG graphs and four PDF versions.")
    print("CSV files and simulation code were not modified.")