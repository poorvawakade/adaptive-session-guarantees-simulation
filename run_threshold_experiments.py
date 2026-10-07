from run_experiments_repeated import run_one_simulation, confidence_interval_95
import csv
import os


def run_threshold_experiments(
    thresholds=None,
    n_runs=30,
    seed_base=42,
    migration_prob=0.3,
    num_nodes=4,
    num_clients=20,
    num_keys=10,
    replication_factor=2,
    num_requests=1000,
    read_ratio=0.8,
    base_latency=1.0,
    extra_latency=0.2
):
    if thresholds is None:
        thresholds = [1, 2, 3, 4]

    os.makedirs("results", exist_ok=True)

    detailed_rows = []

    for threshold in thresholds:
        print(f"Running adaptive policy with threshold={threshold}")

        for run_id in range(n_runs):
            seed = seed_base + run_id

            metrics = run_one_simulation(
                policy="adaptive",
                seed=seed,
                migration_prob=migration_prob,
                num_nodes=num_nodes,
                num_clients=num_clients,
                num_keys=num_keys,
                replication_factor=replication_factor,
                num_requests=num_requests,
                read_ratio=read_ratio,
                base_latency=base_latency,
                extra_latency=extra_latency,
                threshold=threshold
            )

            detailed_rows.append({
                "run_id": run_id + 1,
                "seed": seed,
                "threshold": threshold,
                "migration_prob": migration_prob,
                **metrics
            })

    detailed_path = "results/detailed_threshold_results.csv"

    with open(detailed_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=detailed_rows[0].keys()
        )
        writer.writeheader()
        writer.writerows(detailed_rows)

    summary_rows = []

    for threshold in thresholds:
        selected_rows = [
            row for row in detailed_rows
            if row["threshold"] == threshold
        ]

        metric_names = [
            "avg_latency",
            "avg_overhead",
            "ryw_violation_rate",
            "mr_violation_rate"
        ]

        summary_row = {
            "threshold": threshold,
            "migration_prob": migration_prob,
            "n_runs": n_runs
        }

        for metric_name in metric_names:
            values = [
                row[metric_name] for row in selected_rows
            ]

            metric_mean, metric_low, metric_high = confidence_interval_95(
                values
            )

            summary_row[f"{metric_name}_mean"] = metric_mean
            summary_row[f"{metric_name}_ci_low"] = metric_low
            summary_row[f"{metric_name}_ci_high"] = metric_high

        summary_rows.append(summary_row)

    summary_path = "results/summary_threshold_experiments.csv"

    with open(summary_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=summary_rows[0].keys()
        )
        writer.writeheader()
        writer.writerows(summary_rows)

    print("\nThreshold experiment completed successfully.")
    print(f"Detailed results saved to: {detailed_path}")
    print(f"Summary with 95% CI saved to: {summary_path}")


if __name__ == "__main__":
    run_threshold_experiments(
        thresholds=[1, 2, 3, 4],
        n_runs=30,
        seed_base=42,
        migration_prob=0.3,
        num_nodes=4,
        num_clients=20,
        num_keys=10,
        replication_factor=2,
        num_requests=1000,
        read_ratio=0.8,
        base_latency=1.0,
        extra_latency=0.2
    )