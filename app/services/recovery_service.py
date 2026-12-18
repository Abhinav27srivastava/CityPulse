"""Recovery recommendations (transparent heuristic, not an optimal schedule).

priority score = criticality * (1 + impacted services downstream of it) / recovery_minutes
Only FAILED and AT_RISK nodes are candidates (DEGRADED nodes still work).
"""
from dataclasses import dataclass

import networkx as nx

from app.services.impact_service import NodeImpact


@dataclass
class Recommendation:
    priority: int
    node_id: str
    name: str
    score: float
    downstream_impacted: int
    estimated_minutes: int
    reason: str
    deadline_minutes: int | None = None   # restore within this long or something goes dark
    deadline_node: str | None = None


def recommend(g: nx.DiGraph, impacts: list[NodeImpact],
              times: dict[str, int] | None = None) -> list[Recommendation]:
    impacted_ids = {i.node_id for i in impacts}
    times = times or {}
    rows = []
    for i in impacts:
        if i.status not in ("FAILED", "AT_RISK"):
            continue
        downstream = len(nx.descendants(g, i.node_id) & impacted_ids)
        minutes = g.nodes[i.node_id]["recovery_minutes"]
        score = round(i.criticality * (1 + downstream) / minutes, 4)
        reason = (f"Criticality {i.criticality}/5; restoring it helps {downstream} other affected "
                  f"service(s); estimated {minutes} min.")
        if i.status == "AT_RISK":
            reason += " Fully benefits only once its failed upstream components are restored."
        # deadline: earliest future failure among this node itself and what depends on it
        due = [(times[n], n) for n in (nx.descendants(g, i.node_id) | {i.node_id})
               if n in times and times[n] > 0 and (n != i.node_id or i.status == "AT_RISK")]
        dl, dl_node = min(due) if due else (None, None)
        rows.append((score, i.criticality, i.node_id, i.name, downstream, minutes, reason,
                     dl, g.nodes[dl_node]["name"] if dl_node else None))
    rows.sort(key=lambda r: (-r[0], -r[1], r[2]))
    return [Recommendation(k + 1, nid, name, score, d, m, reason, dl, dln)
            for k, (score, _, nid, name, d, m, reason, dl, dln) in enumerate(rows)]
