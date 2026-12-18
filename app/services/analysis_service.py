"""One entry point: current failed set -> propagation, scores, recommendations.

A RECOVERY event simply removes the node from the failed set and re-runs analysis,
so remaining failures keep their effects instead of everything turning green.
"""
from dataclasses import dataclass

import networkx as nx

from app.services import impact_service, propagation_service, recovery_service, timeline_service


@dataclass
class Analysis:
    impacts: list
    overall_score: float
    recommendations: list
    failure_timeline: list  # [{node_id, name, fail_after_minutes}] for non-root nodes, earliest first


def analyze(g: nx.DiGraph, failed: dict[str, int]) -> Analysis:
    if not failed:
        return Analysis([], 0.0, [], [])
    reach = propagation_service.propagate(g, failed)
    impacts = impact_service.build_impacts(g, reach)
    times = timeline_service.failure_times(g, reach, failed)
    timeline = sorted(({"node_id": n, "name": g.nodes[n]["name"], "fail_after_minutes": t}
                       for n, t in times.items() if n not in failed),
                      key=lambda x: (x["fail_after_minutes"], x["node_id"]))
    return Analysis(impacts, impact_service.overall_score(g, impacts),
                    recovery_service.recommend(g, impacts, times), timeline)
