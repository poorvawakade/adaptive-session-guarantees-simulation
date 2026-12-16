from simulator import DistributedStorageSimulator
import csv
import math
import os
import random
from statistics import mean, stdev


def confidence_interval_95(values):
    n = len(values)
    average = mean(values)

    if n < 2:
        return average, average, average

    standard_deviation = stdev(values)
    standard_error = standard_deviation / math.sqrt(n)

    # t critical value for a two-sided 95% CI with n=30 runs (df=29)
    t_critical = 2.045

    margin = t_critical * standard_error
    return average, average - margin, average + margin


def run_one_simulation(
    policy,
    seed,
    migration_prob,
    num_nodes,
    num_clients,
    num_keys,
    replication_factor,
    num_requests,
    read_ratio,
    base_latency,
    extra_latency,
    threshold
):
    random.seed(seed)

    simulator = DistributedStorageSimulator(
        num_nodes=num_nodes,
        num_clients=num_clients,
        num_keys=num_keys,
        replication_factor=replication_factor,
        base_latency=base_latency,
        extra_latency=extra_latency,
        threshold=threshold,
        policy=policy,
        seed=seed
    )

    for _ in range(num_requests):
        client = random.choice(simulator.clients)
        key = random.randint(0, num_keys - 1)

        if random.random() < migration_prob:
            new_node = random.randint(0, num_nodes - 1)
            client.migrate(new_node)
        else:
            client.clear_migration_flag()

        if random.random() < read_ratio:
            simulator.handle_read(client, key)
        else:
            simulator.handle_write(client, key)

    metrics = simulator.get_metrics()

    return {
        "avg_latency": metrics["avg_latency"],
        "avg_overhead": metrics["avg_overhead"],
        "ryw_violation_rate": metrics["ryw_violation_rate"],
        "mr_violation_rate": metrics["mr_violation_rate"],
        "ryw_violations": metrics["ryw_violations"],
        "mr_violations": metrics["mr_violations"],
        "total_reads": metrics["total_reads"],
        "total_requests": metrics["total_requests"],
        "weak_path_requests": metrics["weak_path_requests"],
        "strong_path_requests": metrics["strong_path_requests"]
    }


def run_repeated_experiments(
    migration_probs=None,
    policies=None,
    n_runs=30,
    seed_base=42,
    num_nodes=4,
    num_clients=20,
    num_keys=10,
    replication_factor=2,
    num_requests=1000,
    read_ratio=0.8,
    base_latency=1.0,
    extra_latency=0.2,
    threshold=1
):
    if migration_probs is None:
        migration_probs = [0.1, 0.2, 0.3, 0.4]

    if policies is None:
        policies = ["weak", "strong", "adaptive"]

    os.makedirs("results", exist_ok=True)

    detailed_rows = []

    for migration_prob in migration_probs:
        for policy in policies:
            print(
                f"Running policy={policy}, "
                f"migration={migration_prob}, "
                f"runs={n_runs}"
            )

            for run_id in range(n_runs):
                seed = seed_base + run_id

                metrics = run_one_simulation(
                    policy=policy,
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
                    "policy": policy,
                    "migration_prob": migration_prob,
                    "threshold": threshold,
                    **metrics
                })

    detailed_path = "results/detailed_results_all_policies.csv"

    with open(detailed_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=detailed_rows[0].keys())
        writer.writeheader()
        writer.writerows(detailed_rows)

    summary_rows = []

    for migration_prob in migration_probs:
        for policy in policies:
            selected_rows = [
                row for row in detailed_rows
                if row["migration_prob"] == migration_prob
                and row["policy"] == policy
            ]

            latency_values = [
                row["avg_latency"] for row in selected_rows
            ]
            overhead_values = [
                row["avg_overhead"] for row in selected_rows
            ]
            ryw_values = [
                row["ryw_violation_rate"] for row in selected_rows
            ]
            mr_values = [
                row["mr_violation_rate"] for row in selected_rows
            ]

            latency_mean, latency_low, latency_high = confidence_interval_95(
                latency_values
            )
            overhead_mean, overhead_low, overhead_high = confidence_interval_95(
                overhead_values
            )
            ryw_mean, ryw_low, ryw_high = confidence_interval_95(
                ryw_values
            )
            mr_mean, mr_low, mr_high = confidence_interval_95(
                mr_values
            )

            summary_rows.append({
                "migration_prob": migration_prob,
                "policy": policy,
                "threshold": threshold,

                "avg_latency_mean": latency_mean,
                "avg_latency_ci_low": latency_low,
                "avg_latency_ci_high": latency_high,

                "avg_overhead_mean": overhead_mean,
                "avg_overhead_ci_low": overhead_low,
                "avg_overhead_ci_high": overhead_high,

                "ryw_violation_rate_mean": ryw_mean,
                "ryw_violation_rate_ci_low": ryw_low,
                "ryw_violation_rate_ci_high": ryw_high,

                "mr_violation_rate_mean": mr_mean,
                "mr_violation_rate_ci_low": mr_low,
                "mr_violation_rate_ci_high": mr_high,

                "n_runs": n_runs
            })

    summary_path = "results/summary_all_policies.csv"

    with open(summary_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=summary_rows[0].keys())
        writer.writeheader()
        writer.writerows(summary_rows)

    print("\nCompleted successfully.")
    print(f"Detailed results saved to: {detailed_path}")
    print(f"Summary with 95% CI saved to: {summary_path}")


if __name__ == "__main__":
    run_repeated_experiments(
        migration_probs=[0.1, 0.2, 0.3, 0.4],
        policies=["weak", "strong", "adaptive"],
        n_runs=30,
        seed_base=42,
        num_nodes=4,
        num_clients=20,
        num_keys=10,
        replication_factor=2,
        num_requests=1000,
        read_ratio=0.8,
        base_latency=1.0,
        extra_latency=0.2,
        threshold=1
    )
ADDITIONAL_CONFIGS = [
    # Replication factor experiment
    {"replication_factor": 2, "num_nodes": 4, "num_clients": 20, "read_ratio": 0.8},
    {"replication_factor": 3, "num_nodes": 4, "num_clients": 20, "read_ratio": 0.8},
    {"replication_factor": 4, "num_nodes": 4, "num_clients": 20, "read_ratio": 0.8},
    
    # Read ratio experiment
    {"replication_factor": 2, "num_nodes": 4, "num_clients": 20, "read_ratio": 0.9},
    {"replication_factor": 2, "num_nodes": 4, "num_clients": 20, "read_ratio": 0.8},
    {"replication_factor": 2, "num_nodes": 4, "num_clients": 20, "read_ratio": 0.7},
    
    # Client count experiment
    {"replication_factor": 2, "num_nodes": 4, "num_clients": 20, "read_ratio": 0.8},
    {"replication_factor": 2, "num_nodes": 4, "num_clients": 40, "read_ratio": 0.8},
    {"replication_factor": 2, "num_nodes": 4, "num_clients": 60, "read_ratio": 0.8},
    
    # Node count experiment
    {"replication_factor": 2, "num_nodes": 4, "num_clients": 20, "read_ratio": 0.8},
    {"replication_factor": 2, "num_nodes": 6, "num_clients": 20, "read_ratio": 0.8},
    {"replication_factor": 2, "num_nodes": 8, "num_clients": 20, "read_ratio": 0.8},
]    