import copy
import hashlib
from itertools import combinations
from collections.abc import Iterable
import lmdb
import pynauty
import networkx as nx

from schmidt_2edge import (
    is_2_edge_connected
)

def get_graph_cert(G: nx.MultiGraph):
    cert = pynauty.certificate(to_bipartite_graph(G))
    return cert

def accept_unique_graphs(
    graphs: Iterable[nx.MultiGraph], 
    check_1LI: bool, 
    sparse6: bool, 
    txn: lmdb.Transaction,
    output_file: str | Path
) -> int:
    accepted = 0

    for G in graphs:
        if check_1LI and not is_1LI_graph(G):
            continue

        cert = get_graph_cert(G)
        key = hashlib.blake2b(cert, digest_size=32).digest()
        inserted = txn.put(key, cert, overwrite=False)

        if not inserted:
            if txn.get(key) != cert:
                raise RuntimeError("Certificate hash collision detected.")

            continue

        output_file.write(
            parse_graph_to_output(G, sparse6)
        )

        accepted += 1

    return accepted

def to_bipartite_graph(G: nx.MultiGraph):
    nodes = list(G.nodes())
    node_ids = {node: i for i, node in enumerate(nodes)}

    n = len(nodes)
    m = G.number_of_edges()

    adjacency = {i: set() for i in range(n + m)}

    for i, (u, v) in enumerate(G.edges()):
        if u == v:
            raise ValueError("Self-loops require a different encoding")

        edge_node = n + i
        u_id = node_ids[u]
        v_id = node_ids[v]

        adjacency[u_id].add(edge_node)
        adjacency[v_id].add(edge_node)
        adjacency[edge_node].update((u_id, v_id))

    return pynauty.Graph(
        number_of_vertices=n + m,
        directed=False,
        adjacency_dict=adjacency,
        vertex_coloring=[
            set(range(n)),
            set(range(n, n + m)),
        ],
    )

def generate_bubble_addition_graphs(G: nx.MultiGraph):
    nodes = list(G.nodes())
    new_node = max(nodes) + 1

    bubble_addition_graphs = []

    for node in nodes:
        G_new = copy.deepcopy(G)
        G_new.add_node(new_node)
        G_new.add_edges_from([
            (node, new_node), 
            (node, new_node)
        ])
        bubble_addition_graphs.append(G_new)

    return bubble_addition_graphs

def generate_new_vertex_graphs(G: nx.MultiGraph):
    edges = list(G.edges(data=False))
    n = max(G.nodes)

    new_vertex_graphs = []
    
    for edge in edges:
        G_new = copy.deepcopy(G)
        G_new.remove_edges_from([edge])
        G_new.add_node(n+1)
        G_new.add_edges_from([
            (n+1, edge[0]), 
            (n+1, edge[1])
        ])
        new_vertex_graphs.append(G_new)

    return new_vertex_graphs

def generate_new_edge_graphs(G: nx.MultiGraph):
    nodes = list(G.nodes())

    new_edge_graphs = []

    for (i, j) in combinations(nodes, 2):
        G_new = copy.deepcopy(G)
        G_new.add_edges_from([(i,j)])
        new_edge_graphs.append(G_new)
    
    return new_edge_graphs

def is_1LI_graph(G: nx.MultiGraph):
    return is_2_edge_connected(G)

def parse_graph_to_output(G: nx.MultiGraph, sparse6: bool) -> str | bytes:
    if sparse6:
        return nx.to_sparse6_bytes(G)

    return f"{list(G.edges())}\n"
