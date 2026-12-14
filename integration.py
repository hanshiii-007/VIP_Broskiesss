"""Connect the existing network topology to the BB84 simulator."""
from network import create_default_network
from routing import find_safe_route
from security import link_status

LINKS = [('Alice', 'Relay1'), ('Relay1', 'Bob'),
         ('Alice', 'Relay2'), ('Relay2', 'Bob')]


def run_network(attacks, noise_rate=0.0, num_qubits=2000, simulator=None):
    if simulator is None:
        from bb84 import simulate_bb84
        simulator = simulate_bb84
    network = create_default_network()
    graph = network.graph
    for u, v in LINKS:
        data = graph[u][v]
        attack = attacks.get((u, v), 0.0)
        result = simulator(num_qubits=num_qubits, attack_rate=attack, noise_rate=noise_rate)
        # Replace every fixture QBER with the actual measured result.
        data.update(result, attack_rate=attack)
    route = find_safe_route(network, verbose=False)
    distance = sum(graph[u][v]['distance'] for u, v in zip(route, route[1:])) if route else None
    rejected = [(u, v) for u, v in LINKS if link_status(graph[u][v]) != 'NORMAL']
    return network, route, distance, rejected
