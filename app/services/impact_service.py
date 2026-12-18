"""Impact scoring (heuristic, NOT a validated prediction).

node score    = criticality/5 * path_strength * severity/5 * 100      (0-100)
overall score = 100 * sum(node_score/100 * criticality) / sum(criticality of all nodes)
                i.e. the share of the city's total criticality weight that is hit.
"""
from dataclasses import dataclass

import networkx as nx

from app.services.propagation_service import Reach


@dataclass
class NodeImpact:
    node_id: str
    name: str
    type: str
    criticality: int
    status: str
    score: float
    explanation: str


def node_score(criticality: int, strength: float, severity: int) -> float:
    if not (1 <= criticality <= 5 and 0 <= strength <= 1 and 1 <= severity <= 5):
        return 0.0
    return round(min(100.0, criticality / 5 * strength * severity / 5 * 100), 1)


def _explain(g: nx.DiGraph, node: str, r: Reach) -> str:
    if r.parent is None:
        return f"Reported failure (severity {r.severity}/5)."
    parent = g.nodes[r.parent]["name"]
    return {
        "REQUIRES": f"Requires {parent}, which is affected; no healthy backup available." if r.status == "AT_RISK"
                    else f"Requires {parent}, which is affected, but a healthy backup keeps it partly running.",
        "DEGRADED_BY": f"Capacity reduced because {parent} is affected.",
        "REDUNDANT": f"{parent} was a backup for this service; resilience is reduced.",
    }[r.dep_type]


def build_impacts(g: nx.DiGraph, reach: dict[str, Reach]) -> list[NodeImpact]:
    out = [NodeImpact(n, g.nodes[n]["name"], g.nodes[n]["type"], g.nodes[n]["criticality"],
                      r.status, node_score(g.nodes[n]["criticality"], r.strength, r.severity),
                      _explain(g, n, r)) for n, r in reach.items()]
    return sorted(out, key=lambda i: (-i.score, i.node_id))


def overall_score(g: nx.DiGraph, impacts: list[NodeImpact]) -> float:
    total = sum(d["criticality"] for _, d in g.nodes(data=True))
    if total == 0:
        return 0.0
    hit = sum(i.score / 100 * i.criticality for i in impacts)
    return round(min(100.0, 100 * hit / total), 1)
