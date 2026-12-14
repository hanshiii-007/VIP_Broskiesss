
import networkx as nx


class QuantumNetwork:
    def __init__(self):
        self.graph = nx.Graph()

    def add_node(self, node):
        self.graph.add_node(node)

    def add_link(self, node1, node2, qber, distance):
        self.graph.add_edge(
            node1,
            node2,
            qber=qber,
            distance=distance,
            active=True
        )

    def display_network(self):
        print("\n--- Q-NET GUARDIAN NETWORK ---")

        for node1, node2, data in self.graph.edges(data=True):
            print(
                f"{node1} <-> {node2} | "
                f"QBER: {data['qber']}% | "
                f"Distance: {data['distance']} km | "
                f"Active: {data['active']}"
            )


def create_default_network():
    network = QuantumNetwork()

    network.add_node("Alice")
    network.add_node("Relay1")
    network.add_node("Relay2")
    network.add_node("Bob")

    network.add_link("Alice", "Relay1", 25.0, 10)
    network.add_link("Relay1", "Bob", 1.0, 10)
    network.add_link("Alice", "Relay2", 0.8, 15)
    network.add_link("Relay2", "Bob", 0.9, 15)

    return network


if __name__ == "__main__":
    network = create_default_network()
    network.display_network()
