from simulator import DistributedStorageSimulator
import random
import csv
import os

def run_multi_configuration_experiments(
    migration_probs=None,
    num_nodes=4,
    num_clients=20,
    num_keys=10,
    replication_factor=2,
    num_requests=1000,
    read_ratio=0.8,
    base_latency=1.0,
    extra_latency=0.2,
    threshold=1,
    policies=None,
    seed_base=42
):
    if migration_probs is None:
        migration_probs = [0.1, 0.2, 0.3, 0.4]

    if policies is None:
        policies = ["weak", "strong", "adaptive"]

    os.makedirs("results", exist_ok=True)
    summary_rows = []

    for mp in migration_probs:
        for policy in policies:
            sim = DistributedStorageSimulator(
                num_nodes=num_nodes,
                num_clients=num_clients,
                num_keys=num_keys,
                replication_factor=replication_factor,
                base_latency=base_latency,
                extra_latency=extra_latency,
                threshold=threshold,
                policy=policy
            )

            random.seed(seed_base)

            for _ in range(num_requests):
                client = random.choice(sim.clients)
                key = random.randint(0, num_keys - 1)

                if random.random() < mp:
                    new_node = random.randint(0, num_nodes - 1)
                    client.migrate(new_node)
                else:
                    client.migrated = False

                if random.random() < read_ratio:
                    sim.handle_read(client, key, policy_override=policy)
                else:
                    current_version = 0
                    if key in sim.key_replicas:
                        rid = sim.key_replicas[key][0]
                        result = sim.nodes[rid].read(key)
                        if result is not None:
                            current_version = result[1]
                    new_version = current_version + 1
                    new_value = f"value_{new_version}"
                    sim.handle_write(client, key, new_value, new_version, policy_override=policy)

            metrics = sim.get_metrics()
            summary_rows.append({
                "migration_prob": mp,
                "policy": policy,
                "avg_latency": metrics["avg_latency"],
                "avg_overhead": metrics["avg_overhead"],
                "ryw_violation_rate": metrics["ryw_violation_rate"],
                "mr_violation_rate": metrics["mr_violation_rate"],
                "total_requests": metrics["total_requests"],
            })

    fieldnames = summary_rows[0].keys()
    with open("results/summary.csv", mode="w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summary_rows)

    print("Multi-configuration experiments completed. Results saved to results/summary.csv")


if __name__ == "__main__":
    run_multi_configuration_experiments(
        migration_probs=[0.1, 0.2, 0.3, 0.4],
        num_nodes=4,
        num_clients=20,
        num_keys=10,
        replication_factor=2,
        num_requests=1000,
        read_ratio=0.8,
        base_latency=1.0,
        extra_latency=0.2,
        threshold=1,
        policies=["weak", "strong", "adaptive"],
        seed_base=42
    )