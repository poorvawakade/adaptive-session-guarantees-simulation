import random


class Node:
    def __init__(self, node_id):
        self.node_id = node_id
        self.store = {}

    def read(self, key):
        return self.store.get(key)

    def write(self, key, value, version):
        existing = self.store.get(key)
        if existing is None or version >= existing[1]:
            self.store[key] = (value, version)


class Client:
    def __init__(self, client_id, preferred_node):
        self.client_id = client_id
        self.preferred_node = preferred_node
        self.migrated = False
        self.last_written_version = {}
        self.last_read_version = {}
        self.last_operation = None
        self.last_operation_key = None

    def migrate(self, new_node):
        self.migrated = new_node != self.preferred_node
        self.preferred_node = new_node

    def clear_migration_flag(self):
        self.migrated = False

    def risk_score(self, key, operation):
        migration_risk = 1 if self.migrated else 0

        read_after_write_risk = 0
        if operation == "read":
            if self.last_operation == "write" and self.last_operation_key == key:
                read_after_write_risk = 1

        session_write_risk = 1 if key in self.last_written_version else 0

        return (
            2 * migration_risk
            + 2 * read_after_write_risk
            + session_write_risk
        )

    def record_operation(self, operation, key):
        self.last_operation = operation
        self.last_operation_key = key


class DistributedStorageSimulator:
    VALID_POLICIES = {"weak", "strong", "adaptive"}

    def __init__(
        self,
        num_nodes=4,
        num_clients=20,
        num_keys=10,
        replication_factor=2,
        base_latency=1.0,
        extra_latency=0.2,
        threshold=1,
        policy="adaptive",
        seed=None
    ):
        if policy not in self.VALID_POLICIES:
            raise ValueError(
                f"Unknown policy '{policy}'. Choose weak, strong, or adaptive."
            )

        if seed is not None:
            random.seed(seed)

        self.num_nodes = num_nodes
        self.num_clients = num_clients
        self.num_keys = num_keys
        self.replication_factor = min(replication_factor, num_nodes)
        self.base_latency = base_latency
        self.extra_latency = extra_latency
        self.threshold = threshold
        self.policy = policy

        self.nodes = [Node(node_id) for node_id in range(num_nodes)]
        self.clients = [
            Client(
                client_id=client_id,
                preferred_node=random.randint(0, num_nodes - 1)
            )
            for client_id in range(num_clients)
        ]

        self.key_replicas = {}
        self.global_versions = {}

        for key in range(num_keys):
            replicas = random.sample(
                range(num_nodes),
                self.replication_factor
            )

            self.key_replicas[key] = replicas
            self.global_versions[key] = 0

            # Every node gets the initial version of every key.
            # Later, Weak writes update only the preferred node.
            for node in self.nodes:
                node.write(
                    key=key,
                    value=f"initial_value_{key}",
                    version=0
                )

        self.latencies = []
        self.extra_checks_list = []

        self.total_reads = 0
        self.ryw_violations = 0
        self.mr_violations = 0

        self.policy_counts = {
            "weak_path": 0,
            "strong_path": 0
        }

    def _replicas_for_key(self, key):
        return self.key_replicas[key]

    def _weak_read(self, client, key):
        preferred_node = self.nodes[client.preferred_node]
        result = preferred_node.read(key)

        if result is None:
            return None, 0

        value, version = result
        return value, version

    def _strong_read(self, key):
        latest_value = None
        latest_version = -1
        extra_checks = 0

        for replica_id in self._replicas_for_key(key):
            extra_checks += 1
            result = self.nodes[replica_id].read(key)

            if result is not None:
                value, version = result
                if version > latest_version:
                    latest_value = value
                    latest_version = version

        if latest_value is None:
            return None, 0, extra_checks

        return latest_value, latest_version, extra_checks

    def _choose_execution_mode(self, client, key, operation, selected_policy):
        if selected_policy == "weak":
            return "weak"

        if selected_policy == "strong":
            return "strong"

        risk = client.risk_score(key, operation)

        if risk >= self.threshold:
            return "strong"

        return "weak"

    def _record_read_consistency(self, client, key, returned_version):
        previous_written_version = client.last_written_version.get(key)
        previous_read_version = client.last_read_version.get(key)

        self.total_reads += 1

        if (
            previous_written_version is not None
            and returned_version < previous_written_version
        ):
            self.ryw_violations += 1

        if (
            previous_read_version is not None
            and returned_version < previous_read_version
        ):
            self.mr_violations += 1

        if previous_read_version is None:
            client.last_read_version[key] = returned_version
        else:
            client.last_read_version[key] = max(
                previous_read_version,
                returned_version
            )

    def handle_read(self, client, key, policy_override=None):
        selected_policy = policy_override or self.policy
        execution_mode = self._choose_execution_mode(
            client, key, "read", selected_policy
        )

        latency = self.base_latency
        extra_checks = 0

        if execution_mode == "weak":
            self.policy_counts["weak_path"] += 1
            value, version = self._weak_read(client, key)
        else:
            self.policy_counts["strong_path"] += 1
            value, version, extra_checks = self._strong_read(key)
            latency += extra_checks * self.extra_latency

        self._record_read_consistency(client, key, version)

        client.record_operation("read", key)

        self.latencies.append(latency)
        self.extra_checks_list.append(extra_checks)

        return value, version, latency, extra_checks, execution_mode

    def handle_write(self, client, key, value=None, version=None, policy_override=None):
        selected_policy = policy_override or self.policy
        execution_mode = self._choose_execution_mode(
            client, key, "write", selected_policy
        )

        if version is None:
            self.global_versions[key] += 1
            version = self.global_versions[key]
        else:
            self.global_versions[key] = max(self.global_versions[key], version)

        if value is None:
            value = f"value_{key}_v{version}"

        latency = self.base_latency
        extra_checks = 0

        if execution_mode == "weak":
            self.policy_counts["weak_path"] += 1
            preferred_node = self.nodes[client.preferred_node]
            preferred_node.write(key, value, version)
        else:
            self.policy_counts["strong_path"] += 1

            for replica_id in self._replicas_for_key(key):
                extra_checks += 1
                self.nodes[replica_id].write(key, value, version)

            latency += extra_checks * self.extra_latency

        client.last_written_version[key] = version
        client.record_operation("write", key)

        self.latencies.append(latency)
        self.extra_checks_list.append(extra_checks)

        return latency, extra_checks, execution_mode

    def get_metrics(self):
        total_requests = len(self.latencies)

        avg_latency = (
            sum(self.latencies) / total_requests
            if total_requests > 0
            else 0.0
        )

        avg_overhead = (
            sum(self.extra_checks_list) / total_requests
            if total_requests > 0
            else 0.0
        )

        ryw_violation_rate = (
            self.ryw_violations / self.total_reads
            if self.total_reads > 0
            else 0.0
        )

        mr_violation_rate = (
            self.mr_violations / self.total_reads
            if self.total_reads > 0
            else 0.0
        )

        return {
            "avg_latency": avg_latency,
            "avg_overhead": avg_overhead,
            "ryw_violation_rate": ryw_violation_rate,
            "mr_violation_rate": mr_violation_rate,
            "ryw_violations": self.ryw_violations,
            "mr_violations": self.mr_violations,
            "total_reads": self.total_reads,
            "total_requests": total_requests,
            "weak_path_requests": self.policy_counts["weak_path"],
            "strong_path_requests": self.policy_counts["strong_path"]
        }