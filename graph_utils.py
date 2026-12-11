import networkx as nx
import pynauty
import numpy as np
import sympy as sp
import copy
from typing import List, Tuple

import time

from schmidt_2edge import (
    is_2_edge_connected
)

def get_graph_cert(nx_graph: nx.MultiGraph):
    cert = pynauty.certificate(to_bipartite_graph(nx_graph))
    return cert

def add_graphs_to_cache(graphs, check_1LI, seen_certs, output_file):
    accepted = 0

    cert_time = 0
    lookup_time = 0
    write_time = 0

    for g in graphs:
        if check_1LI and not is_1LI_graph(g):
            continue

        t = time.perf_counter()
        cert = get_graph_cert(g)
        cert_time += time.perf_counter() - t

        t = time.perf_counter()
        exists = cert in seen_certs
        lookup_time += time.perf_counter() - t

        if exists:
            continue

        seen_certs.add(cert)

        t = time.perf_counter()
        output_file.write(
            f"{list(g.nodes())}, {list(g.edges())}\n"
        )
        write_time += time.perf_counter() - t

        accepted += 1

    print(
        f"Certificate: {cert_time:.2f}s | "
        f"Lookup: {lookup_time:.2f}s | "
        f"Write: {write_time:.2f}s"
    )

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

def generate_bubble_addition_graphs(nx_graph: nx.MultiGraph):
    nodes = list(nx_graph.nodes())
    new_node = len(nodes) + 1

    bubble_addition_graphs = []

    for node in nodes:
        G = nx_graph.copy()
        G.add_node(new_node)
        G.add_edges_from([
            (node, new_node), 
            (node, new_node)
        ])
        bubble_addition_graphs.append(G)

    return bubble_addition_graphs

def generate_new_edge_graphs(nx_graph: nx.MultiGraph):
    nodes = list(nx_graph.nodes())
    n = len(nodes)

    new_edge_graphs = []

    for i in range(1, n+1):
        for j in range(1, n+1):
            if i < j:
                G = copy.deepcopy(nx_graph)
                G.add_edges_from([(i,j)])
                new_edge_graphs.append(G)
    
    return new_edge_graphs

def generate_new_vertex_graphs(nx_graph: nx.MultiGraph):
    edges = list(nx_graph.edges(data=False))
    n = len(nx_graph.nodes)

    new_vertex_graphs = []
    
    for edge in edges:
        G = nx_graph.copy()
        G.remove_edges_from([edge])
        G.add_node(n+1)
        G.add_edges_from([
            (n+1, edge[0]), 
            (n+1, edge[1])
        ])
        new_vertex_graphs.append(G)

    return new_vertex_graphs

def is_1LI_graph(G: nx.MultiGraph):
    return is_2_edge_connected(G)

def construct_graph(n, edges):
    return nx.Graph(edges)

def print_graph(G):
    print(G.nodes(), G.edges())

def parse_graph(line: string):
    nodes, lines = graph_data
    G = nx.MultiGraph()
    G.add_nodes_from(nodes)
    G.add_edges_from(lines)
    return G
