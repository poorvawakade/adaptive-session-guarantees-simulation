import csv
import math
from pathlib import Path

import matplotlib.pyplot as plt


PROJECT_DIR = Path(__file__).resolve().parent
INPUT_FILE = PROJECT_DIR / "results_additional_experiments.csv"
OUTPUT_DIR = PROJECT_DIR / "results"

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

FACTORS = {
    "replication_factor": {
        "values": [2, 3, 4],
        "tick_labels": ["2", "3", "4"],
        "xlabel": "Replication factor",
        "title": "Effect of replication factor on policy performance",
    },
    "read_ratio": {
        "values": [0.9, 0.8, 0.7],
        "tick_labels": ["90/10", "80/20", "70/30"],
        "xlabel": "Read/write ratio",
        "title": "Effect of read/write ratio on policy performance",
    },
    "num_clients": {
        "values": [20, 40, 60],
        "tick_labels": ["20", "40", "60"],
        "xlabel": "Number of clients",
        "title": "Effect of client count on policy performance",
    },
    "num_nodes": {
        "values": [4, 6, 8],
        "tick_labels": ["4", "6", "8"],
        "xlabel": "Number of nodes",
        "title": "Effect of node count on policy performance",
    },
}

METRICS = [
    (
        "latency_mean",
        "latency_ci",
        "Average latency (time units)",
        "(a) Latency",
        1,
    ),
    (
        "overhead_mean",
        "overhead_ci",
        "Average consistency overhead\n(checks/request)",
        "(b) Consistency overhead",
        1,
    ),
    (
        "ryw_mean",
        "ryw_ci",
        "RYW violation rate (%)",
        "(c) Read-Your-Writes violations",
        100,
    ),
    (
        "mr_mean",
        "mr_ci",
        "MR violation rate (%)",
        "(d) Monotonic Reads violations",
        100,
    ),
]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 12,
    "axes.titlesize": 12,
    "axes.labelsize": 11,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
})


def load_rows(filename):
    required = {"factor_name", "factor_value", "policy"}

    for mean_column, ci_column, *_ in METRICS:
        required.update({mean_column, ci_column})

    rows = []

    with filename.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = reader.fieldnames or []

        if len(fieldnames) != len(set(fieldnames)):
            raise ValueError("The CSV contains duplicate column names.")

        missing = required - set(fieldnames)
        if missing:
            raise ValueError(f"Missing CSV columns: {sorted(missing)}")

        for line_number, row in enumerate(reader, start=2):
            converted = {
                "factor_name": row["factor_name"].strip(),
                "policy": row["policy"].strip().lower(),
                "factor_value": float(row["factor_value"]),
            }

            for mean_column, ci_column, *_ in METRICS:
                converted[mean_column] = float(row[mean_column])
                converted[ci_column] = float(row[ci_column])

            numeric_values = [
                value for key, value in converted.items()
                if key not in {"factor_name", "policy"}
            ]

            if not all(math.isfinite(value) for value in numeric_values):
                raise ValueError(
                    f"Non-finite numeric value on line {line_number}"
                )

            if converted["factor_name"] not in FACTORS:
                raise ValueError(
                    f"Unexpected factor on line {line_number}: "
                    f"{converted['factor_name']}"
                )

            if converted["policy"] not in POLICIES:
                raise ValueError(
                    f"Unexpected policy on line {line_number}: "
                    f"{converted['policy']}"
                )

            for mean_column, ci_column, *_ in METRICS:
                if converted[mean_column] < 0:
                    raise ValueError(
                        f"Negative mean on line {line_number}: "
                        f"{mean_column}"
                    )

                if converted[ci_column] < 0:
                    raise ValueError(
                        f"Negative CI margin on line {line_number}: "
                        f"{ci_column}"
                    )

            for rate_column in ("ryw_mean", "mr_mean"):
                if not 0 <= converted[rate_column] <= 1:
                    raise ValueError(
                        f"{rate_column} must be a fraction between "
                        f"0 and 1 on line {line_number}."
                    )

            rows.append(converted)

    return rows


def get_row(rows, factor, value, policy):
    matches = [
        row for row in rows
        if row["factor_name"] == factor
        and row["policy"] == policy
        and math.isclose(
            row["factor_value"], value, abs_tol=1e-9
        )
    ]

    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one row for {factor}={value}, "
            f"policy={policy}; found {len(matches)}."
        )

    return matches[0]


def validate_rows(rows):
    expected_count = sum(
        len(settings["values"]) * len(POLICIES)
        for settings in FACTORS.values()
    )

    if len(rows) != expected_count:
        raise ValueError(
            f"Expected {expected_count} data rows; found {len(rows)}."
        )

    for factor, settings in FACTORS.items():
        for value in settings["values"]:
            for policy in POLICIES:
                get_row(rows, factor, value, policy)

    print(f"Validated {len(rows)} policy/configuration rows.")
    print("CI columns are used directly as 95% CI margins.")

    for factor, settings in FACTORS.items():
        print(f"\n{settings['xlabel']}: Adaptive results")
        print("Value     Latency    Overhead    RYW (%)    MR (%)")

        for value, tick_label in zip(
            settings["values"], settings["tick_labels"]
        ):
            row = get_row(rows, factor, value, "adaptive")
            print(
                f"{tick_label:<9} "
                f"{row['latency_mean']:.6f}   "
                f"{row['overhead_mean']:.6f}    "
                f"{100 * row['ryw_mean']:.4f}    "
                f"{100 * row['mr_mean']:.4f}"
            )


def plot_factor(rows, factor, settings):
    fig, axes = plt.subplots(2, 2, figsize=(11, 8.5))
    fig.suptitle(settings["title"], fontsize=15, y=0.98)

    # Equally spaced positions preserve the intended category order.
    x_positions = list(range(len(settings["values"])))

    for ax, (
        mean_column,
        ci_column,
        ylabel,
        panel_title,
        scale,
    ) in zip(axes.flat, METRICS):

        for policy in POLICIES:
            selected = [
                get_row(rows, factor, value, policy)
                for value in settings["values"]
            ]

            means = [
                row[mean_column] * scale
                for row in selected
            ]
            ci_margins = [
                row[ci_column] * scale
                for row in selected
            ]

            ax.errorbar(
                x_positions,
                means,
                yerr=ci_margins,
                color=COLORS[policy],
                marker=MARKERS[policy],
                linestyle=LINESTYLES[policy],
                label=LABELS[policy],
                linewidth=1.8,
                markersize=6,
                capsize=4,
                capthick=1.1,
                elinewidth=1.1,
                clip_on=False,
            )

        ax.set_title(panel_title, loc="left", pad=10)
        ax.set_xlabel(settings["xlabel"])
        ax.set_ylabel(ylabel)

        ax.set_xticks(x_positions)
        ax.set_xticklabels(settings["tick_labels"])
        ax.set_xlim(-0.2, len(x_positions) - 0.8)

        ax.set_axisbelow(True)
        ax.grid(axis="y", linestyle="--", alpha=0.3)
        ax.set_ylim(bottom=0)
        ax.margins(y=0.15)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.94),
        ncol=3,
        frameon=False,
    )

    fig.text(
        0.5,
        0.018,
        "Mean with 95% confidence intervals; 30 runs per configuration\n"
        "Migration = 10%; Adaptive threshold T = 1; "
        "other parameters held at base values",
        ha="center",
        fontsize=10,
    )

    fig.tight_layout(
        rect=(0, 0.085, 1, 0.88),
        h_pad=2.0,
        w_pad=2.0,
    )

    filename_stem = f"fig_additional_{factor}"

    for extension in ("png", "pdf"):
        output_path = OUTPUT_DIR / f"{filename_stem}.{extension}"
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"Saved: {output_path.name}")

    plt.close(fig)


if __name__ == "__main__":
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    rows = load_rows(INPUT_FILE)
    validate_rows(rows)

    for factor, settings in FACTORS.items():
        plot_factor(rows, factor, settings)

    print("\nCompleted: four PNG figures and four PDF versions.")
    print("Output folder: results")
    print("CSV files and simulation code were not modified.")