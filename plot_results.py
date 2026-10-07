import csv
import matplotlib.pyplot as plt
import numpy as np

def load_aggregated_results(filename="results/summary_aggregated.csv"):
    rows = []
    with open(filename, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Convert numeric fields
            for key in row:
                if key == "policy":
                    continue
                try:
                    row[key] = float(row[key])
                except ValueError:
                    pass
            rows.append(row)
    return rows

def plot_latency_vs_migration(rows):
    policies = ["strong", "adaptive"]
    colors = {"strong": "red", "adaptive": "green"}
    labels = {"strong": "Strong", "adaptive": "Adaptive"}

    plt.figure()
    for pol in policies:
        data_pol = [r for r in rows if r["policy"] == pol]
        probs = sorted(set(r["migration_prob"] for r in data_pol))
        means = []
        ci_low = []
        ci_high = []

        for p in probs:
            r = next(row for row in data_pol if row["migration_prob"] == p)
            means.append(r["avg_latency_mean"])
            ci_low.append(r["avg_latency_mean"] - r["avg_latency_ci_low"])
            ci_high.append(r["avg_latency_ci_high"] - r["avg_latency_mean"])

        plt.errorbar(
            probs, means,
            yerr=[ci_low, ci_high],
            fmt="-o",
            capsize=4,
            label=labels[pol],
            color=colors[pol]
        )

    plt.xlabel("Migration probability")
    plt.ylabel("Average latency (time units)")
    plt.title("Average latency vs migration probability")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.3)
    plt.savefig("results/latency_vs_migration.png", dpi=300)
    plt.close()

def plot_overhead_vs_migration(rows):
    policies = ["strong", "adaptive"]
    colors = {"strong": "red", "adaptive": "green"}
    labels = {"strong": "Strong", "adaptive": "Adaptive"}

    plt.figure()
    for pol in policies:
        data_pol = [r for r in rows if r["policy"] == pol]
        probs = sorted(set(r["migration_prob"] for r in data_pol))
        means = []
        ci_low = []
        ci_high = []

        for p in probs:
            r = next(row for row in data_pol if row["migration_prob"] == p)
            means.append(r["avg_overhead_mean"])
            ci_low.append(r["avg_overhead_mean"] - r["avg_overhead_ci_low"])
            ci_high.append(r["avg_overhead_ci_high"] - r["avg_overhead_mean"])

        plt.errorbar(
            probs, means,
            yerr=[ci_low, ci_high],
            fmt="-o",
            capsize=4,
            label=labels[pol],
            color=colors[pol]
        )

    plt.xlabel("Migration probability")
    plt.ylabel("Average overhead (extra checks per request)")
    plt.title("Average overhead vs migration probability")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.3)
    plt.savefig("results/overhead_vs_migration.png", dpi=300)
    plt.close()

def plot_latency_base_config(rows):
    # Use migration_prob = 0.1 as base config
    base_rows = [r for r in rows if r["migration_prob"] == 0.1]
    policies = ["strong", "adaptive"]
    colors = {"strong": "red", "adaptive": "green"}
    labels = {"strong": "Strong", "adaptive": "Adaptive"}

    x = np.arange(len(policies))

    ci_low = []
    ci_high = []
    means = []
    for p in policies:
        r = next(row for row in base_rows if row["policy"] == p)
        means.append(r["avg_latency_mean"])
        ci_low.append(r["avg_latency_mean"] - r["avg_latency_ci_low"])
        ci_high.append(r["avg_latency_ci_high"] - r["avg_latency_mean"])

    plt.figure()
    plt.bar(x, means, yerr=[ci_low, ci_high], capsize=4, color=[colors[p] for p in policies])
    plt.xticks(x, [labels[p] for p in policies])
    plt.ylabel("Average latency (time units)")
    plt.title("Average latency (base configuration, 10% migration)")
    plt.grid(True, linestyle="--", alpha=0.3, axis="y")
    plt.savefig("results/latency_base_config.png", dpi=300)
    plt.close()

def plot_overhead_base_config(rows):
    base_rows = [r for r in rows if r["migration_prob"] == 0.1]
    policies = ["strong", "adaptive"]
    colors = {"strong": "red", "adaptive": "green"}
    labels = {"strong": "Strong", "adaptive": "Adaptive"}

    x = np.arange(len(policies))

    ci_low = []
    ci_high = []
    means = []
    for p in policies:
        r = next(row for row in base_rows if row["policy"] == p)
        means.append(r["avg_overhead_mean"])
        ci_low.append(r["avg_overhead_mean"] - r["avg_overhead_ci_low"])
        ci_high.append(r["avg_overhead_ci_high"] - r["avg_overhead_mean"])

    plt.figure()
    plt.bar(x, means, yerr=[ci_low, ci_high], capsize=4, color=[colors[p] for p in policies])
    plt.xticks(x, [labels[p] for p in policies])
    plt.ylabel("Average overhead (extra checks per request)")
    plt.title("Average overhead (base configuration, 10% migration)")
    plt.grid(True, linestyle="--", alpha=0.3, axis="y")
    plt.savefig("results/overhead_base_config.png", dpi=300)
    plt.close()

if __name__ == "__main__":
    rows = load_aggregated_results("results/summary_aggregated.csv")

    plot_latency_base_config(rows)
    plot_overhead_base_config(rows)
    plot_latency_vs_migration(rows)
    plot_overhead_vs_migration(rows)

    print("Plots saved in results/ folder.")