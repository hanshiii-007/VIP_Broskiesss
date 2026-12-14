"""Distance-weighted routing after filtering rejected links."""
import networkx as nx
from security import MAX_QBER, link_status


def find_safe_route(network, source='Alice', destination='Bob', verbose=True):
    graph = network.graph
    safe_graph = nx.Graph()
    safe_graph.add_nodes_from(graph.nodes(data=True))
    for u, v, data in graph.edges(data=True):
        if link_status(data) == 'NORMAL':
            safe_graph.add_edge(u, v, **data)
    try:
        route = nx.shortest_path(safe_graph, source, destination, weight='distance')
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        route = []
    if verbose:
        if route:
            distance = sum(safe_graph[u][v]['distance'] for u, v in zip(route, route[1:]))
            print('Selected Path:', ' -> '.join(route), '| Distance:', distance, 'km')
        else:
            print('No eligible communication route available!')
    return route


if __name__ == '__main__':
    from network import create_default_network
    find_safe_route(create_default_network())
