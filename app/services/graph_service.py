"""Builds the in-memory dependency graph (NetworkX) from nodes and edges."""
import json
from pathlib import Path

import networkx as nx

from app.domain import DEP_TYPES, Edge, Node


def build_graph(nodes: list[Node], edges: list[Edge]) -> nx.DiGraph:
    """Inactive edges are ignored. Strength is clamped to [0, 1].
    Unknown endpoints or dependency types raise ValueError (fail loudly, not silently).
    If two edges connect the same pair, the later one wins (DiGraph keeps one edge per pair)."""
    g = nx.DiGraph()
    for n in nodes:
        g.add_node(n.id, name=n.name, type=n.type, latitude=n.latitude, longitude=n.longitude,
                   criticality=max(1, min(5, int(n.criticality))),
                   recovery_minutes=max(1, int(n.recovery_minutes)),
                   backup_minutes=max(0, int(n.backup_minutes)))
    for e in edges:
        if not e.active:
            continue
        if e.source not in g or e.target not in g:
            raise ValueError(f"Edge {e.source}->{e.target} references an unknown node")
        if e.dep_type not in DEP_TYPES:
            raise ValueError(f"Unknown dependency type: {e.dep_type}")
        g.add_edge(e.source, e.target, dep_type=e.dep_type,
                   strength=max(0.0, min(1.0, float(e.strength))))
    return g


def load_seed(path: str | Path) -> tuple[list[Node], list[Edge]]:
    data = json.loads(Path(path).read_text())
    return [Node(**n) for n in data["nodes"]], [Edge(**e) for e in data["edges"]]
