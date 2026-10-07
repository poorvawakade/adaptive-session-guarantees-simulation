from simulator import DistributedStorageSimulator
import random
import csv

def run_single_experiment(
    num_nodes=4,
    num_clients=20,
    num_keys=10,
    replication_factor=2,
    num_requests=1000,
    read_ratio=0.8,
    migration_prob=0.1,
    base_latency=1.0,
    extra_latency=0.2,
    threshold=1,
    policies=None,
    seed=None
):
    if seed is not None:
        random.seed(seed)

    if policies is None:
        policies = ["weak", "strong", "adaptive"]

    results = []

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

        for _ in range(num_requests):
            client = random.choice(sim.clients)
            key = random.randint(0, num_keys - 1)

            # Migration event
            if random.random() < migration_prob:
                new_node = random.randint(0, num_nodes - 1)
                client.migrate(new_node)
            else:
                client.migrated = False

            if random.random() < read_ratio:
                # Read
                current_version = 0
                if key in sim.key_replicas:
                    rid = sim.key_replicas[key][0]
                    result = sim.nodes[rid].read(key)
                    if result is not None:
                        current_version = result[1]

                sim.handle_read(client, key, policy_override=policy)

            else:
                # Write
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
        results.append({
            "policy": policy,
            "avg_latency": metrics["avg_latency"],
            "avg_overhead": metrics["avg_overhead"],
            "ryw_violation_rate": metrics["ryw_violation_rate"],
            "mr_violation_rate": metrics["mr_violation_rate"],
            "total_requests": metrics["total_requests"],
        })

    return results


def save_results_to_csv(results, filename="results/results.csv"):
    import os
    os.makedirs("results", exist_ok=True)
    if not results:
        return
    fieldnames = results[0].keys()
    with open(filename, mode="w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    res = run_single_experiment(
        num_nodes=4,
        num_clients=20,
        num_keys=10,
        replication_factor=2,
        num_requests=1000,
        read_ratio=0.8,
        migration_prob=0.1,
        base_latency=1.0,
        extra_latency=0.2,
        threshold=1,
        policies=["weak", "strong", "adaptive"],
        seed=42
    )
    save_results_to_csv(res)
    print("Experiment completed. Results saved to results/results.csv")
    for r in res:
        print(r)