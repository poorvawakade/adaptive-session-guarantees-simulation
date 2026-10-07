import csv
import os
import matplotlib.pyplot as plt
import numpy as np


INPUT_FILE = "results/summary_all_policies.csv"
OUTPUT_DIR = "results"

POLICIES = ["weak", "adaptive", "strong"]

COLORS = {
    "weak": "#1f77b4",
    "adaptive": "#2ca02c",
    "strong": "#d62728"
}

LABELS = {
    "weak": "Weak",
    "adaptive": "Adaptive",
    "strong": "Strong"
}


def load_rows(filename):
    rows = []

    with open(filename, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            converted = {}

            for key, value in row.items():
                if key == "policy":
                    converted[key] = value
                else:
                    converted[key] = float(value)

            rows.append(converted)

    return rows


def get_row(rows, migration_prob, policy):
    for row in rows:
        if (
            row["migration_prob"] == migration_prob
            and row["policy"] == policy
        ):
            return row

    raise ValueError(
        f"Result not found for migration={migration_prob}, policy={policy}"
    )


def confidence_errors(row, metric):
    mean_value = row[f"{metric}_mean"]
    lower_value = row[f"{metric}_ci_low"]
    upper_value = row[f"{metric}_ci_high"]

    return [
        mean_value - lower_value,
        upper_value - mean_value
    ]


def plot_base_bar(rows, metric, ylabel, title, filename):
    migration_prob = 0.1
    x_positions = np.arange(len(POLICIES))

    means = []
    lower_errors = []
    upper_errors = []

    for policy in POLICIES:
        row = get_row(rows, migration_prob, policy)
        means.append(row[f"{metric}_mean"])

        errors = confidence_errors(row, metric)
        lower_errors.append(errors[0])
        upper_errors.append(errors[1])

    plt.figure(figsize=(7, 5))

    plt.bar(
        x_positions,
        means,
        color=[COLORS[policy] for policy in POLICIES],
        yerr=[lower_errors, upper_errors],
        capsize=5
    )

    plt.xticks(
        x_positions,
        [LABELS[policy] for policy in POLICIES]
    )

    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(axis="y", linestyle="--", alpha=0.35)
    plt.tight_layout()
    plt.savefig(
        os.path.join(OUTPUT_DIR, filename),
        dpi=300
    )
    plt.close()


def plot_metric_vs_migration(rows, metric, ylabel, title, filename):
    migration_probs = sorted(
        set(row["migration_prob"] for row in rows)
    )

    plt.figure(figsize=(7, 5))

    for policy in POLICIES:
        means = []
        lower_errors = []
        upper_errors = []

        for migration_prob in migration_probs:
            row = get_row(rows, migration_prob, policy)

            means.append(row[f"{metric}_mean"])

            errors = confidence_errors(row, metric)
            lower_errors.append(errors[0])
            upper_errors.append(errors[1])

        plt.errorbar(
            migration_probs,
            means,
            yerr=[lower_errors, upper_errors],
            marker="o",
            capsize=4,
            linewidth=2,
            color=COLORS[policy],
            label=LABELS[policy]
        )

    plt.xlabel("Migration probability")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.xticks(migration_probs, ["10%", "20%", "30%", "40%"])
    plt.legend()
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

    plot_base_bar(
        rows,
        metric="avg_latency",
        ylabel="Average latency (time units)",
        title="Latency comparison at 10% migration",
        filename="fig1_latency_base_all_policies.png"
    )

    plot_base_bar(
        rows,
        metric="avg_overhead",
        ylabel="Average overhead (extra checks per request)",
        title="Consistency overhead at 10% migration",
        filename="fig2_overhead_base_all_policies.png"
    )

    plot_base_bar(
        rows,
        metric="ryw_violation_rate",
        ylabel="RYW violation rate",
        title="RYW violations at 10% migration",
        filename="fig3_ryw_base_all_policies.png"
    )

    plot_base_bar(
        rows,
        metric="mr_violation_rate",
        ylabel="MR violation rate",
        title="MR violations at 10% migration",
        filename="fig4_mr_base_all_policies.png"
    )

    plot_metric_vs_migration(
        rows,
        metric="avg_latency",
        ylabel="Average latency (time units)",
        title="Latency versus migration probability",
        filename="fig5_latency_vs_migration_all_policies.png"
    )

    plot_metric_vs_migration(
        rows,
        metric="avg_overhead",
        ylabel="Average overhead (extra checks per request)",
        title="Consistency overhead versus migration probability",
        filename="fig6_overhead_vs_migration_all_policies.png"
    )

    plot_metric_vs_migration(
        rows,
        metric="ryw_violation_rate",
        ylabel="RYW violation rate",
        title="RYW violations versus migration probability",
        filename="fig7_ryw_vs_migration_all_policies.png"
    )

    plot_metric_vs_migration(
        rows,
        metric="mr_violation_rate",
        ylabel="MR violation rate",
        title="MR violations versus migration probability",
        filename="fig8_mr_vs_migration_all_policies.png"
    )

    print("All eight graphs were generated in the results folder.")