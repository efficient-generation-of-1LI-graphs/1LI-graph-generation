
import ast
from pathlib import Path

import networkx as nx

def get_file_line_count(filepath: str | Path) -> int:
    with open(filepath, mode="rb") as file:
        return sum(1 for _ in file)


def read_graph_batches(
    filepath: str | Path, 
    batch_size: int,
    sparse6: bool
):
    batch = []

    mode, encoding = ("rb", None) if sparse6 else ("r", "utf-8")

    with open(filepath, mode=mode, encoding=encoding) as file:
        for line in file:
            if not line.strip():
                continue

            G = parse_graph_from_line(line, sparse6)

            batch.append(G)

            if len(batch) >= batch_size:
                yield batch
                batch = []

        if batch:
            yield batch

def parse_graph_from_line(line: str, sparse6: bool):
    if sparse6:
        line = line.rstrip(b"\r\n")

        G = nx.MultiGraph(nx.from_sparse6_bytes(line))

        return G
    
    edgelist = ast.literal_eval(f"[{line.strip()}]")[0]

    G = nx.MultiGraph(edgelist)

    return G
