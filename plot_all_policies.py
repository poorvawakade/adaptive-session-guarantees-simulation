import csv
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


PROJECT_DIR = Path(__file__).resolve().parent
INPUT_FILE = PROJECT_DIR / "results" / "summary_all_policies.csv"
OUTPUT_DIR = PROJECT_DIR / "results"

THRESHOLD = 1
BASE_MIGRATION = 0.1

POLICIES = ["weak", "adaptive", "strong"]

COLORS = {
    "weak": "#1f77b4",
    "adaptive": "#ff7f0e",
    "strong": "#2ca02c",
}

LABELS = {
    "weak": "Weak",
    "adaptive": "Adaptive",
    "strong": "Strong",
}

MARKERS = {
    "weak": "o",
    "adaptive": "s",
    "strong": "^",
}

LINESTYLES = {
    "weak": "-",
    "adaptive": "--",
    "strong": "-.",
}

METRICS = [
    (
        "avg_latency",
        "Average latency (time units)",
        "Average latency",
        1,
        "latency",
    ),
    (
        "avg_overhead",
        "Average consistency overhead\n(checks/request)",
        "Average consistency overhead",
        1,
        "overhead",
    ),
    (
        "ryw_violation_rate",
        "RYW violation rate (%)",
        "RYW violation rate",
        100,
        "ryw",
    ),
    (
        "mr_violation_rate",
        "MR violation rate (%)",
        "MR violation rate",
        100,
        "mr",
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
    with filename.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required = {"policy", "migration_prob", "threshold", "n_runs"}

        for metric, *_ in METRICS:
            required.update({
                f"{metric}_mean",
                f"{metric}_ci_low",
                f"{metric}_ci_high",
            })

        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"Missing CSV columns: {sorted(missing)}")

        rows = []

        for line_number, row in enumerate(reader, start=2):
            converted = {
                key: float(row[key])
                for key in required
                if key != "policy"
            }
            converted["policy"] = row["policy"].strip().lower()

            if converted["policy"] not in POLICIES:
                raise ValueError(
                    f"Unexpected policy on line {line_number}: "
                    f"{converted['policy']}"
                )

            numeric_values = [
                value for key, value in converted.items()
                if key != "policy"
            ]
            if not all(math.isfinite(value) for value in numeric_values):
                raise ValueError(
                    f"Non-finite numeric value on line {line_number}"
                )

            rows.append(converted)

    selected = [
        row for row in rows
        if math.isclose(row["threshold"], THRESHOLD, abs_tol=1e-9)
    ]

    if not selected:
        raise ValueError(f"No results found for threshold T={THRESHOLD}")

    return selected


def get_row(rows, migration_prob, policy):
    matches = [
        row for row in rows
        if math.isclose(
            row["migration_prob"], migration_prob, abs_tol=1e-9
        )
        and row["policy"] == policy
    ]

    if len(matches) != 1:
        raise ValueError(
            "Expected exactly one result for "
            f"migration={migration_prob}, policy={policy}, "
            f"T={THRESHOLD}; found {len(matches)}."
        )

    return matches[0]


def metric_values(row, metric, scale):
    average = row[f"{metric}_mean"]
    lower = row[f"{metric}_ci_low"]
    upper = row[f"{metric}_ci_high"]

    if lower > average + 1e-10 or upper < average - 1e-10:
        raise ValueError(
            f"Invalid CI for {metric}, policy={row['policy']}, "
            f"migration={row['migration_prob']}"
        )

    lower_error = max(0.0, average - lower) * scale
    upper_error = max(0.0, upper - average) * scale

    return average * scale, lower_error, upper_error


def format_axes(ax, ylabel, title):
    ax.set_ylabel(ylabel)
    ax.set_title(title, pad=12)
    ax.set_axisbelow(True)
    ax.grid(axis="y", linestyle="--", alpha=0.3)
    ax.set_ylim(bottom=0)
    ax.margins(y=0.15)


def save_figure(fig, filename_stem, n_runs):
    fig.text(
        0.5,
        0.015,
        f"Mean with 95% confidence intervals; "
        f"{n_runs} runs per configuration; T = {THRESHOLD}",
        ha="center",
        fontsize=9,
    )

    fig.tight_layout(rect=(0, 0.055, 1, 1))

    for extension in ("png", "pdf"):
        output_path = OUTPUT_DIR / f"{filename_stem}.{extension}"
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"Saved: {output_path.name}")

    plt.close(fig)


def plot_base_bar(rows, metric, ylabel, title, scale, filename_stem):
    selected = [
        get_row(rows, BASE_MIGRATION, policy)
        for policy in POLICIES
    ]

    values = [
        metric_values(row, metric, scale)
        for row in selected
    ]

    means = np.array([value[0] for value in values])
    lower_errors = np.array([value[1] for value in values])
    upper_errors = np.array([value[2] for value in values])

    x_positions = np.arange(len(POLICIES))
    fig, ax = plt.subplots(figsize=(7.2, 5.2))

    ax.bar(
        x_positions,
        means,
        width=0.62,
        color=[COLORS[policy] for policy in POLICIES],
        edgecolor="black",
        linewidth=0.6,
        yerr=np.array([lower_errors, upper_errors]),
        capsize=5,
        error_kw={"elinewidth": 1.2, "capthick": 1.2},
    )

    ax.set_xticks(x_positions)
    ax.set_xticklabels([LABELS[policy] for policy in POLICIES])
    ax.set_xlabel("Policy")

    format_axes(
        ax,
        ylabel,
        f"{title} at {BASE_MIGRATION * 100:g}% migration",
    )

    span = max(float(np.max(means + upper_errors)), 0.01)
    offset = span * 0.035

    for x, average, error in zip(
        x_positions, means, upper_errors
    ):
        label = f"{average:.2f}" if scale == 100 else f"{average:.3f}"
        ax.text(
            x,
            average + error + offset,
            label,
            ha="center",
            va="bottom",
            fontsize=10,
        )

    ax.set_ylim(top=span * 1.22)
    save_figure(fig, filename_stem, int(selected[0]["n_runs"]))


def plot_metric_vs_migration(
    rows, metric, ylabel, title, scale, filename_stem
):
    migration_probs = sorted({
        row["migration_prob"] for row in rows
    })
    x_values = np.array(migration_probs) * 100

    fig, ax = plt.subplots(figsize=(7.2, 5.2))

    for policy in POLICIES:
        selected = [
            get_row(rows, migration_prob, policy)
            for migration_prob in migration_probs
        ]

        values = [
            metric_values(row, metric, scale)
            for row in selected
        ]

        means = [value[0] for value in values]
        lower_errors = [value[1] for value in values]
        upper_errors = [value[2] for value in values]

        ax.errorbar(
            x_values,
            means,
            yerr=np.array([lower_errors, upper_errors]),
            color=COLORS[policy],
            marker=MARKERS[policy],
            linestyle=LINESTYLES[policy],
            label=LABELS[policy],
            linewidth=1.8,
            markersize=7,
            capsize=4,
            capthick=1.2,
            elinewidth=1.2,
            clip_on=False,
        )

    ax.set_xlabel("Migration probability (%)")
    ax.set_xticks(x_values)
    ax.set_xticklabels([f"{value:g}" for value in x_values])

    format_axes(ax, ylabel, f"{title} versus migration probability")
    ax.legend(loc="best", frameon=True)

    save_figure(fig, filename_stem, int(rows[0]["n_runs"]))


def validate_rows(rows):
    run_counts = {row["n_runs"] for row in rows}
    if run_counts != {30.0}:
        raise ValueError(
            f"Expected 30 runs per configuration; found {run_counts}"
        )

    migration_probs = sorted({
        row["migration_prob"] for row in rows
    })

    for migration_prob in migration_probs:
        for policy in POLICIES:
            row = get_row(rows, migration_prob, policy)
            for metric, _, _, scale, _ in METRICS:
                metric_values(row, metric, scale)

    print("\nBase configuration read from CSV:")
    print("Migration = 10%; T = 1; 30 runs")
    print("Policy      Latency   Overhead   RYW (%)   MR (%)")

    for policy in POLICIES:
        row = get_row(rows, BASE_MIGRATION, policy)
        print(
            f"{LABELS[policy]:<11} "
            f"{row['avg_latency_mean']:>7.6f}   "
            f"{row['avg_overhead_mean']:>8.6f}   "
            f"{100 * row['ryw_violation_rate_mean']:>7.4f}   "
            f"{100 * row['mr_violation_rate_mean']:>7.4f}"
        )


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = load_rows(INPUT_FILE)
    validate_rows(rows)

    for index, (metric, ylabel, title, scale, short_name) in enumerate(
        METRICS, start=1
    ):
        plot_base_bar(
            rows,
            metric,
            ylabel,
            title,
            scale,
            f"fig{index}_{short_name}_base_all_policies",
        )

        plot_metric_vs_migration(
            rows,
            metric,
            ylabel,
            title,
            scale,
            f"fig{index + 4}_{short_name}_vs_migration_all_policies",
        )

    print("\nCompleted: eight PNG graphs and eight PDF versions.")
    print("CSV files and simulation code were not modified.")