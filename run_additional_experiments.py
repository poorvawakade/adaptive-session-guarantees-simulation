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


def run_factor_experiment(factor_name, factor_values, base_config, n_runs=30, seed_base=42):
    all_rows = []
    
    for val in factor_values:
        cfg = base_config.copy()
        if factor_name == "replication_factor":
            cfg["replication_factor"] = val
        elif factor_name == "read_ratio":
            cfg["read_ratio"] = val
        elif factor_name == "num_clients":
            cfg["num_clients"] = val
        elif factor_name == "num_nodes":
            cfg["num_nodes"] = val
        
        for policy in ["weak", "adaptive", "strong"]:
            print(f"Running {factor_name}={val}, policy={policy}, runs={n_runs}")
            
            latency_vals = []
            overhead_vals = []
            ryw_vals = []
            mr_vals = []
            
            for run_id in range(n_runs):
                seed = seed_base + run_id
                
                metrics = run_one_simulation(
                    policy=policy,
                    seed=seed,
                    migration_prob=cfg["migration_prob"],
                    num_nodes=cfg["num_nodes"],
                    num_clients=cfg["num_clients"],
                    num_keys=cfg["num_keys"],
                    replication_factor=cfg["replication_factor"],
                    num_requests=cfg["num_requests"],
                    read_ratio=cfg["read_ratio"],
                    base_latency=cfg["base_latency"],
                    extra_latency=cfg["extra_latency"],
                    threshold=cfg["threshold"]
                )
                
                latency_vals.append(metrics["avg_latency"])
                overhead_vals.append(metrics["avg_overhead"])
                ryw_vals.append(metrics["ryw_violation_rate"])
                mr_vals.append(metrics["mr_violation_rate"])
            
            lat_mean, lat_low, lat_high = confidence_interval_95(latency_vals)
            oh_mean, oh_low, oh_high = confidence_interval_95(overhead_vals)
            ryw_mean, ryw_low, ryw_high = confidence_interval_95(ryw_vals)
            mr_mean, mr_low, mr_high = confidence_interval_95(mr_vals)
            
            all_rows.append({
                "factor_name": factor_name,
                "factor_value": val,
                "policy": policy,
                "latency_mean": lat_mean,
                "latency_ci": (lat_high - lat_mean),
                "overhead_mean": oh_mean,
                "overhead_ci": (oh_high - oh_mean),
                "ryw_mean": ryw_mean,
                "ryw_ci": (ryw_high - ryw_mean),
                "mr_mean": mr_mean,
                "mr_ci": (mr_high - mr_mean),
            })
    
    return all_rows


if __name__ == "__main__":
    BASE_CONFIG = {
        "num_nodes": 4,
        "num_clients": 20,
        "num_keys": 10,
        "replication_factor": 2,
        "num_requests": 1000,
        "read_ratio": 0.8,
        "migration_prob": 0.1,
        "threshold": 1,
        "base_latency": 1.0,
        "extra_latency": 0.2,
    }
    
    all_rows = []
    
    print("Starting replication factor experiment...")
    all_rows.extend(run_factor_experiment("replication_factor", [2, 3, 4], BASE_CONFIG, n_runs=30))
    
    print("Starting read ratio experiment...")
    all_rows.extend(run_factor_experiment("read_ratio", [0.9, 0.8, 0.7], BASE_CONFIG, n_runs=30))
    
    print("Starting client count experiment...")
    all_rows.extend(run_factor_experiment("num_clients", [20, 40, 60], BASE_CONFIG, n_runs=30))
    
    print("Starting node count experiment...")
    all_rows.extend(run_factor_experiment("num_nodes", [4, 6, 8], BASE_CONFIG, n_runs=30))
    
    fieldnames = ["factor_name", "factor_value", "policy", "latency_mean", "latency_ci",
                  "overhead_mean", "overhead_ci", "ryw_mean", "ryw_ci", "mr_mean", "mr_ci"]
    with open("results_additional_experiments.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)
    
    print("\nAll additional experiments completed and saved to results_additional_experiments.csv")