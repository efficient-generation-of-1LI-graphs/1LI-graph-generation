"""
Schmidt's chain-decomposition test for 2-edge-connectivity (and 2-vertex-connectivity),
extended to MULTIGRAPHS (parallel edges and self-loops allowed).

Reference: J. M. Schmidt, "A simple test on 2-vertex- and 2-edge-connectivity",
Information Processing Letters 113 (2013), 241-244.

Key facts (for a connected graph G with DFS tree T):
  * A chain decomposition C = (C_1, C_2, ...) is built by processing the vertices
    in DFS (pre)order.  For each vertex v and each back edge vw whose ancestor
    endpoint is v, a chain starts at v, takes vw, then walks up tree edges from w
    until it reaches a vertex already visited by some chain (or v itself).
  * G is 2-edge-connected  <=>  G is connected and every (non-loop) edge lies in some
    chain (equivalently: the bridges are exactly the tree edges not covered by a chain).
  * G is 2-vertex-connected <=>  |V| >= 3, G is connected, min degree >= 2, C_1 is a
    cycle and no other chain is a cycle.

Multigraph adaptation
  * The DFS skips exactly ONE edge from a vertex to its parent (the tree edge it arrived
    on), so a second edge between them is a back edge.  It yields the 2-cycle chain
    [u, v, u], so a doubled edge is never a bridge.  Edge keys are never inspected, so
    the result does not depend on how the keys of a MultiGraph were chosen.
  * Self-loops never matter for 2-edge-connectivity and are ignored (they are excluded
    from the edge count in the "every edge is covered" test).
  * For the 2-vertex test the graph is first collapsed to a simple graph (parallel
    edges and loops do not change vertex connectivity, but a 2-cycle chain would be
    misread as a cycle chain).

Everything runs in O(n + m) and uses an iterative DFS (no recursion limit issues).

Building multigraphs correctly
  * Use nx.MultiGraph (or make_multigraph below).  A plain nx.Graph silently merges
    repeated edges, so a "bubble" (two parallel edges) would become one ordinary edge
    and therefore a bridge:
        G = nx.MultiGraph([(0, 1), (0, 1), (1, 2), (1, 2)])   # two bubbles: 2-edge-connected
        G = nx.Graph([(0, 1), (0, 1), (1, 2), (1, 2)])        # just the path 0-1-2: bridges!

Resources used
--------------
  * NetworkX: graph container, graph6 parsing, and reference implementations
    (nx.bridges / nx.is_biconnected) to cross-check the simple-graph case.
  * nauty: `geng` generates every non-isomorphic simple graph on n vertices; its graph6
    output is read with networkx.  Optionally pynauty gives canonical certificates,
    used here to confirm the test is invariant under isomorphism.
  * Multigraphs: checked against a brute-force reference (delete one edge at a time and
    count connected components) on random multigraphs.
"""

from __future__ import annotations

import random
import shutil
import subprocess
from typing import Dict, Hashable, List, Optional, Set, Tuple

import networkx as nx

Node = Hashable
Edge = Tuple[Node, Node]


# --------------------------------------------------------------------------- #
# Core algorithm
# --------------------------------------------------------------------------- #
def _incident(G: nx.Graph, v: Node):
    """Yield the far endpoint of every edge at v (once per parallel edge).

    Edge keys are deliberately NOT used: parallel edges are interchangeable, and keys
    can be arbitrary objects (even ones that are not equal to themselves, e.g. NaN)."""
    if G.is_multigraph():
        for _, w in G.edges(v):
            yield w
    else:
        yield from G[v]


def _dfs_tree(G: nx.Graph, root: Node):
    """Iterative DFS.  Returns (order, parent, num, back) where
    back[v] lists the descendants w such that vw is a back edge with v the ancestor
    (one entry per parallel edge)."""
    num: Dict[Node, int] = {root: 0}
    parent: Dict[Node, Optional[Node]] = {root: None}
    order: List[Node] = [root]
    back: Dict[Node, List[Node]] = {}
    passed: Set[Node] = set()    # vertices whose tree edge to the parent was already skipped
    stack = [(root, _incident(G, root))]
    while stack:
        v, it = stack[-1]
        for w in it:
            if w not in num:
                num[w] = len(order)
                parent[w] = v
                order.append(w)
                stack.append((w, _incident(G, w)))
                break
            if num[w] < num[v]:              # w is an ancestor of v (self-loops: w == v, skipped)
                if w == parent[v] and v not in passed:
                    passed.add(v)            # this is the tree edge we arrived on: skip it once
                    continue
                back.setdefault(w, []).append(v)   # any other edge to an ancestor is a back edge
        else:
            stack.pop()
    return order, parent, num, back


def chain_decomposition(G: nx.Graph, root: Optional[Node] = None):
    """Schmidt chain decomposition of the component containing `root`.

    Returns (chains, parent, order) where each chain is a vertex list
    [v, w, ..., x]; the chain is a cycle iff x == v.
    """
    if G.is_directed():
        raise nx.NetworkXNotImplemented("undirected graphs only")
    if root is None:
        root = next(iter(G))
    order, parent, num, back = _dfs_tree(G, root)

    visited: Set[Node] = set()
    chains: List[List[Node]] = []
    for v in order:                      # DFS preorder
        for w in back.get(v, ()):
            visited.add(v)
            chain = [v, w]
            x = w
            while x not in visited:      # climb tree edges until a visited vertex
                visited.add(x)
                x = parent[x]
                chain.append(x)
            chains.append(chain)
    return chains, parent, order


def _chain_edges(chain: List[Node]):
    return zip(chain, chain[1:])


def find_bridges(G: nx.Graph) -> List[Edge]:
    """Bridges of G (all components): tree edges not contained in any chain.
    An edge with a parallel copy is never reported."""
    bridges: List[Edge] = []
    seen: Set[Node] = set()
    for r in G:
        if r in seen:
            continue
        chains, parent, order = chain_decomposition(G, r)
        seen.update(order)
        covered: Set[frozenset] = set()
        for c in chains:
            covered.update(frozenset(e) for e in _chain_edges(c))
        for v in order:
            p = parent[v]
            if p is not None and frozenset((p, v)) not in covered:
                bridges.append((p, v))
    return bridges


def is_2_edge_connected(G: nx.Graph) -> bool:
    """Schmidt's test: connected, at least 2 vertices, and every non-loop edge is in a chain."""
    n = G.number_of_nodes()
    if n < 2:
        return False
    root = next(iter(G))
    chains, parent, order = chain_decomposition(G, root)
    if len(order) != n:                  # not connected
        return False
    # Chains are edge-disjoint, so a simple sum counts the covered edges.
    covered = sum(len(c) - 1 for c in chains)
    return covered == G.number_of_edges() - nx.number_of_selfloops(G)


def _simplify(G: nx.Graph) -> nx.Graph:
    """Collapse parallel edges and drop self-loops."""
    H = nx.Graph()
    H.add_nodes_from(G.nodes)
    H.add_edges_from((u, v) for u, v in G.edges() if u != v)
    return H


def is_2_vertex_connected(G: nx.Graph) -> bool:
    """Schmidt's 2-vertex-connectivity test (n >= 3); multigraphs are simplified first."""
    H = _simplify(G) if (G.is_multigraph() or nx.number_of_selfloops(G)) else G
    n = H.number_of_nodes()
    if n < 3 or any(d < 2 for _, d in H.degree()):
        return False
    chains, parent, order = chain_decomposition(H, next(iter(H)))
    if len(order) != n or not is_2_edge_connected(H):
        return False
    if not chains or chains[0][0] != chains[0][-1]:
        return False                     # C_1 must be a cycle
    return all(c[0] != c[-1] for c in chains[1:])


# --------------------------------------------------------------------------- #
# Verification
# --------------------------------------------------------------------------- #
def make_multigraph(edges, nodes=()) -> nx.MultiGraph:
    """Build an nx.MultiGraph from an edge list.

    Every repeated pair becomes its own parallel edge and (u, u) is a self-loop.
    (nx.Graph would silently merge the repeats.)  `nodes` may list isolated vertices.
    """
    G = nx.MultiGraph()
    G.add_nodes_from(nodes)
    G.add_edges_from(edges)
    return G


def geng_graphs(n: int, connected: bool = False):
    """Yield all non-isomorphic simple graphs on n vertices using nauty's `geng`."""
    exe = shutil.which("geng") or shutil.which("nauty-geng")
    if exe is None:
        raise RuntimeError("nauty's geng not found on PATH")
    cmd = [exe, "-q"] + (["-c"] if connected else []) + [str(n)]
    out = subprocess.run(cmd, capture_output=True, check=True).stdout
    for line in out.split():
        yield nx.from_graph6_bytes(line)


def brute_force_bridges(G: nx.Graph) -> Set[frozenset]:
    """Reference: an edge is a bridge iff deleting that single edge (not its parallel
    copies) increases the number of connected components.  Works for multigraphs."""
    base = nx.number_connected_components(G)
    out: Set[frozenset] = set()
    if G.is_multigraph():
        edges = list(G.edges(keys=True))
    else:
        edges = [(u, v, None) for u, v in G.edges()]
    for u, v, k in edges:
        if u == v:
            continue
        H = G.copy()
        if k is None:
            H.remove_edge(u, v)
        else:
            H.remove_edge(u, v, k)
        if nx.number_connected_components(H) > base:
            out.add(frozenset((u, v)))
    return out


def brute_force_2ec(G: nx.Graph) -> bool:
    return (G.number_of_nodes() >= 2 and nx.is_connected(G)
            and not brute_force_bridges(G))


def verify(max_n: int = 7, multi_trials: int = 3000, seed: int = 0) -> None:
    # --- simple graphs: all graphs up to max_n vertices -----------------------
    for n in range(2, max_n + 1):
        try:
            graphs = list(geng_graphs(n))
            src = "nauty geng"
        except (RuntimeError, OSError):
            graphs = [g for g in nx.graph_atlas_g() if g.number_of_nodes() == n]
            src = "networkx atlas"
        bad = 0
        for G in graphs:
            ref_2ec = n >= 2 and nx.is_connected(G) and not nx.has_bridges(G)
            ok_e = is_2_edge_connected(G) == ref_2ec
            ok_v = is_2_vertex_connected(G) == (n >= 3 and nx.is_biconnected(G))
            mine = {frozenset(e) for e in find_bridges(G)}
            ref = {frozenset(e) for e in nx.bridges(G)}
            bad += (not (ok_e and ok_v)) + (mine != ref)
        print(f"simple    n={n}: {len(graphs):5d} graphs ({src}), mismatches: {bad}")

    # --- random multigraphs (parallel edges, loops, disconnected) -------------
    rng = random.Random(seed)
    bad = 0
    n_2ec = 0
    for _ in range(multi_trials):
        n = rng.randint(2, 9)
        m = rng.randint(0, 2 * n)
        G = nx.MultiGraph()
        G.add_nodes_from(range(n))
        for _ in range(m):
            G.add_edge(rng.randrange(n), rng.randrange(n))
        ref_b = brute_force_bridges(G)
        ok_b = {frozenset(e) for e in find_bridges(G)} == ref_b
        ok_e = is_2_edge_connected(G) == brute_force_2ec(G)
        S = _simplify(G)
        ok_v = is_2_vertex_connected(G) == (n >= 3 and nx.is_biconnected(S))
        n_2ec += brute_force_2ec(G)
        bad += not (ok_b and ok_e and ok_v)
    print(f"multigraph random: {multi_trials} graphs ({n_2ec} are 2-edge-connected), "
          f"mismatches: {bad}")

    # --- optional: isomorphism invariance via pynauty -------------------------
    try:
        import pynauty
        G = nx.gnp_random_graph(12, 0.25, seed=1)
        perm = list(G)
        random.Random(2).shuffle(perm)
        H = nx.relabel_nodes(G, dict(zip(G, perm)))

        def cert(X):
            idx = {v: i for i, v in enumerate(X)}
            adj = {idx[v]: [idx[w] for w in X[v]] for v in X}
            return pynauty.certificate(pynauty.Graph(len(idx), adjacency_dict=adj))

        assert cert(G) == cert(H)
        assert is_2_edge_connected(G) == is_2_edge_connected(H)
        print("pynauty: isomorphic copies give identical test results")
    except ImportError:
        print("pynauty not installed; skipped canonical-form check")


if __name__ == "__main__":
    G = nx.cycle_graph(5)
    print("C5 2-edge-connected:", is_2_edge_connected(G))
    G.add_edge(4, 5)                      # pendant edge -> bridge
    print("C5 + pendant:", is_2_edge_connected(G), "bridges:", find_bridges(G))

    # --- multigraph examples, built correctly with nx.MultiGraph ---------------
    examples = {
        "three bubbles in a row (4 vertices, 6 edges)":
            make_multigraph([(0, 1), (0, 1), (1, 2), (1, 2), (2, 3), (2, 3)]),
        "two bubbles a=m=b (3 vertices, middle degree 4)":
            make_multigraph([(0, 1), (0, 1), (1, 2), (1, 2)]),
        "doubled triangle (3 vertices, 6 edges)":
            make_multigraph([(0, 1), (0, 1), (1, 2), (1, 2), (0, 2), (0, 2)]),
        "doubled path + self-loop":
            make_multigraph([(0, 1), (0, 1), (1, 2), (1, 2), (2, 2)]),
        "doubled path + single pendant edge":
            make_multigraph([(0, 1), (0, 1), (1, 2), (1, 2), (2, 3)]),
    }
    for name, M in examples.items():
        print(f"{name}: 2-edge-connected = {is_2_edge_connected(M)}, "
              f"bridges = {find_bridges(M)}, "
              f"brute force = {brute_force_2ec(M)}")

    # Contrast: the same two bubbles built with nx.Graph lose their parallel edges.
    P = nx.Graph([(0, 1), (0, 1), (1, 2), (1, 2)])
    print(f"same edges as nx.Graph: {P.number_of_edges()} edges, "
          f"2-edge-connected = {is_2_edge_connected(P)}  (parallel edges were merged)")

    verify(7)

# def main():
#     ring = [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [(1, 10), (2, 3), (2, 4), (3, 5), (4, 6), (5, 7), (6, 8), (7, 9), (8, 10)]]

#     G = nx.MultiGraph()
#     G.add_nodes_from(ring[0])
#     G.add_edges_from(ring[1])

#     print(G.number_of_nodes(), G.number_of_edges(), type(G).__name__)
#     print(is_2_edge_connected(G))
#     print(find_bridges(G))
#     print(chain_decomposition(G)[0])

#     return

# if __name__ == "__main__":
#     main()
