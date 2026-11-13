import ast
import networkx as nx
import os
import shelve
import pynauty
from pathlib import Path

from graph_utils import *

GRAPH_DICT = 'graph_dict'

# def create_dict_cache(l: int, dict_index: str, nx_graph: nx.MultiGraph):
#     dirname = GRAPH_DICT

#     db_path = f"{dirname}/l_{l}.db"
#     nodes = nx_graph.nodes()
#     edges = nx_graph.edges(data=False)

#     with shelve.open(db_path, "c") as db: # create if not exists
#         val = db.get(dict_index, [])
#         val.append(
#             {
#                 "nodes": nodes,
#                 "edges": edges
#             }
#         )
#         db[dict_index] = val

def can_add_graph_to_file(g, seen_graphs, cert):
    # if is_1LI_graph(g) == False:
    #     return False
    
    if cert not in seen_graphs:
        seen_graphs.add(cert)
        return True
    return False


    # path = f"{GRAPH_DICT}/{l}/{graph_dict_key}.txt"
    
    # if is_1LI_graph(nx_graph) == False:
    #     return False

    # with shelve.open(f"{GRAPH_DICT}/l_{l}.db") as db:
    #     if graph_dict_key in db:
    #         vals = db[graph_dict_key]
    #         for val in vals:
    #             G = nx.MultiGraph()
    #             G.add_nodes_from(val["nodes"])
    #             G.add_edges_from(val["edges"])
    #             if nx.is_isomorphic(G, nx_graph):
    #                 return False

    # return True

def get_graph_dict_key(nx_graph: nx.MultiGraph):
    
    # node_count = get_node_count_str(nx_graph)
    # deg_str =  get_sorted_degree_str(nx_graph)
    # duplicate_edge_counts = get_sorted_duplicate_edge_count_str(nx_graph)
    # poly_key = get_characteristic_polynomial_key(nx_graph)

    # return f"{node_count}{deg_str}{duplicate_edge_counts}{poly_key}"
    return pynauty.certificate(to_nauty_graph(nx_graph))

def to_nauty_graph(G: nx.MultiGraph):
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

def add_graphs_to_cache(gen_graphs, seen_certs, output_file):
    accepted = 0

    for g in gen_graphs:
        if not is_1LI_graph(g):
            continue

        cert = get_graph_dict_key(g)

        if cert in seen_certs:
            continue

        seen_certs.add(cert)

        output_file.write(
            f"{list(g.nodes())}, {list(g.edges())}\n"
        )

        accepted += 1

    return accepted

def write_graphs_from_dict_files(l: int):
    db_path = f"{GRAPH_DICT}/l_{l}.db"
    print(f"Writing generated graphs to graph_cache/{l}.txt")
    
    cache_file = open(f"graph_cache_test/{l}.txt", "w")

    graph_counter = 0

    with shelve.open(db_path) as db:
        for key in db:
            key_vals = db[key]
            for val in key_vals:
                nodes = val["nodes"]
                edges = val["edges"]
                cache_file.write(f"{nodes}, {edges}\n")
                graph_counter += 1
                
    cache_file.close()
    return graph_counter

def read_graph_batches(filepath, batch_size):
    batch = []

    with open(filepath, "r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            nodes, edges = ast.literal_eval(
                f"[{line.strip()}]"
            )

            G = nx.MultiGraph()
            G.add_nodes_from(nodes)
            G.add_edges_from(edges)

            batch.append(G)

            if len(batch) == batch_size:
                yield batch
                batch = []

        # Yield any remaining graphs
        if batch:
            yield batch

def write_graphs_to_file(
    graphs: Iterable[nx.MultiGraph],
    filepath: str | Path
) -> int:
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    count = 0

    with filepath.open("w", encoding="utf-8") as file:
        for G in graphs:
            nodes = list(G.nodes())
            edges = list(G.edges())

            file.write(f"{nodes}, {edges}\n")
            count += 1

    return count