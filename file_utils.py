
import ast
import networkx as nx

from pathlib import Path
from typing import Iterable


def get_file_line_count(filepath: str | Path) -> int:
    with open(filepath, "r", encoding="utf-8") as file:
        return sum(1 for _ in file)


def read_graph_batches(filepath: str | Path, batch_size: int):
    batch = []

    with open(filepath, "r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            nodes, edges = ast.literal_eval(f"[{line.strip()}]")

            G = nx.MultiGraph()
            G.add_nodes_from(nodes)
            G.add_edges_from(edges)

            batch.append(G)

            if len(batch) >= batch_size:
                yield batch
                batch = []

        if batch:
            yield batch


def write_graphs_to_file(
    graphs: Iterable[nx.MultiGraph],
    filepath: str | Path,
) -> int:
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)

    count = 0

    with filepath.open("w", encoding="utf-8") as file:
        for G in graphs:
            file.write(
                f"{list(G.nodes())}, {list(G.edges())}\n"
            )
            count += 1

    return count
