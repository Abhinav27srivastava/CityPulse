"""Failure Propagation Engine.

Semantics (edge A -> B means B depends on A):
  REQUIRES     : if A is failed/at risk, B is AT_RISK ... unless B has a healthy backup
                 (an active REDUNDANT edge from a node that is not affected), in which
                 case B is only DEGRADED.
  DEGRADED_BY  : B becomes DEGRADED (reduced capacity). Terminal.
  REDUNDANT    : A was only a backup for B, so B loses resilience: DEGRADED. Terminal.

Only FAILED and AT_RISK nodes propagate further. Reachable never means failed:
nothing except the reported root is ever marked FAILED.

Strength along a path is the product of edge strengths (times 0.5 when redundancy
absorbs part of the loss). We keep the best (worst-case) path per node using a
best-first search, so cycles and multiple paths terminate safely.
"""
import heapq
from dataclasses import dataclass

import networkx as nx

STATUS_RANK = {"DEGRADED": 1, "AT_RISK": 2, "FAILED": 3}
REDUNDANCY_FACTOR = 0.5


@dataclass
class Reach:
    status: str
    strength: float
    severity: int
    parent: str | None
    dep_type: str | None


def _has_healthy_backup(g: nx.DiGraph, node: str, affected: set[str]) -> bool:
    return any(g[u][node]["dep_type"] == "REDUNDANT" and u not in affected
               for u in g.predecessors(node))


def _better(new: Reach, old: Reach | None) -> bool:
    if old is None:
        return True
    return (STATUS_RANK[new.status], new.strength) > (STATUS_RANK[old.status], old.strength)


def propagate(g: nx.DiGraph, failed: dict[str, int]) -> dict[str, Reach]:
    """failed: {node_id: severity 1-5}. Returns every affected node (roots included)."""
    for node_id, sev in failed.items():
        if node_id not in g:
            raise ValueError(f"Unknown node: {node_id}")
        if not 1 <= sev <= 5:
            raise ValueError(f"Severity must be 1-5, got {sev}")

    # Nodes that could be hit by these failures: a backup inside this set is not healthy.
    affected_zone = set(failed)
    for r in failed:
        affected_zone |= nx.descendants(g, r)

    best: dict[str, Reach] = {}
    heap: list[tuple[float, int, str]] = []
    tick = 0
    for root, sev in failed.items():
        best[root] = Reach("FAILED", 1.0, sev, None, None)
        heapq.heappush(heap, (-1.0, tick, root)); tick += 1

    while heap:
        neg_s, _, u = heapq.heappop(heap)
        cur = best[u]
        if -neg_s < cur.strength - 1e-12 or cur.status == "DEGRADED":
            continue  # stale entry, or a non-propagating node
        for v in g.successors(u):
            if v in failed:
                continue  # a reported failure is never downgraded
            edge = g[u][v]
            w = cur.strength * edge["strength"]
            if edge["dep_type"] == "REQUIRES":
                if _has_healthy_backup(g, v, affected_zone):
                    status, w = "DEGRADED", w * REDUNDANCY_FACTOR
                else:
                    status = "AT_RISK"
            else:  # DEGRADED_BY or REDUNDANT
                status = "DEGRADED"
                if edge["dep_type"] == "REDUNDANT":
                    w *= REDUNDANCY_FACTOR
            cand = Reach(status, w, cur.severity, u, edge["dep_type"])
            if _better(cand, best.get(v)):
                best[v] = cand
                if status == "AT_RISK":
                    heapq.heappush(heap, (-w, tick, v)); tick += 1
    return best
