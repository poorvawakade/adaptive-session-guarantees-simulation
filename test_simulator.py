from simulator import DistributedStorageSimulator

sim = DistributedStorageSimulator(
    num_nodes=4,
    num_clients=2,
    num_keys=2,
    replication_factor=2,
    policy="weak",
    threshold=1,
    seed=42
)

client = sim.clients[0]
key = 0

print("Initial store at every node:")
for node in sim.nodes:
    print(f"Node {node.node_id}: {node.store}")

print("Client starts at node:", client.preferred_node)
print("Replicas for key 0:", sim.key_replicas[key])

sim.handle_write(client, key, value="test_value", policy_override="weak")
print("After weak write:", sim.get_metrics())

new_node = (client.preferred_node + 1) % sim.num_nodes
client.migrate(new_node)

value, version, latency, checks, mode = sim.handle_read(
    client, key, policy_override="weak"
)

print("After migration read:")
print("Value:", value)
print("Version:", version)
print("Mode:", mode)
print("Metrics:", sim.get_metrics())