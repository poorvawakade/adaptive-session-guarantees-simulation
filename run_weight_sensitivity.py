"""Weight-sensitivity experiment for the adaptive risk score R = wM*M + wW*W + wA*A.
Uses the unmodified simulator.py; only Client.risk_score is replaced at run time.
Run from the project folder:  python run_weight_sensitivity.py
Output: results/weight_sensitivity.csv
"""
import csv, math, os, random
from statistics import mean, stdev
import simulator
from simulator import DistributedStorageSimulator

WEIGHT_SETS = {            # (w_migration, w_read_after_write, w_session_write)
    "paper (2,2,1)": (2, 2, 1),
    "equal (1,1,1)": (1, 1, 1),
    "migration-heavy (3,1,1)": (3, 1, 1),
    "write-heavy (1,1,3)": (1, 1, 3),
    "recency-heavy (1,3,1)": (1, 3, 1),
}

def make_risk(wm, ww, wa):
    def risk_score(self, key, operation):
        m = 1 if self.migrated else 0
        w = 1 if (operation == "read" and self.last_operation == "write"
                  and self.last_operation_key == key) else 0
        a = 1 if key in self.last_written_version else 0
        return wm * m + ww * w + wa * a
    return risk_score

def one_run(seed, threshold, mig=0.1, nodes=4, clients=20, keys=10, rf=2, n=1000, rr=0.8):
    random.seed(seed)
    sim = DistributedStorageSimulator(num_nodes=nodes, num_clients=clients, num_keys=keys,
                                      replication_factor=rf, threshold=threshold,
                                      policy="adaptive", seed=seed)
    for _ in range(n):
        c = random.choice(sim.clients); k = random.randint(0, keys - 1)
        if random.random() < mig: c.migrate(random.randint(0, nodes - 1))
        else: c.clear_migration_flag()
        if random.random() < rr: sim.handle_read(c, k)
        else: sim.handle_write(c, k)
    return sim.get_metrics()

def ci(v):
    return 2.045 * stdev(v) / math.sqrt(len(v)) if len(v) > 1 else 0.0

if __name__ == "__main__":
    os.makedirs("results", exist_ok=True)
    rows = []
    for name, (wm, ww, wa) in WEIGHT_SETS.items():
        simulator.Client.risk_score = make_risk(wm, ww, wa)
        reachable = sorted({wm*m + ww*w + wa*a for m in (0,1) for a in (0,1) for w in (0,1) if w <= a})
        for T in [t for t in reachable if t > 0]:
            res = [one_run(42 + i, T) for i in range(30)]
            share = [r["strong_path_requests"] / r["total_requests"] * 100 for r in res]
            ryw = [r["ryw_violation_rate"] * 100 for r in res]
            mr = [r["mr_violation_rate"] * 100 for r in res]
            rows.append(dict(weights=name, w_migration=wm, w_raw=ww, w_session=wa, threshold=T,
                strong_share_mean=mean(share), strong_share_ci=ci(share),
                ryw_mean=mean(ryw), ryw_ci=ci(ryw), mr_mean=mean(mr), mr_ci=ci(mr), n_runs=30))
    with open("results/weight_sensitivity.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(f"{r['weights']:26s} T={r['threshold']} share={r['strong_share_mean']:5.1f}% RYW={r['ryw_mean']:.2f} MR={r['mr_mean']:.2f}")
