"""Single-point-of-failure ranking.

For every node, simulate that node alone failing (severity 5) and measure the result.
Pure: the graph goes in, a ranking comes out, nothing is mutated or stored.
Covers single-node failures only, with simulated heuristic scores.
"""
import networkx as nx

from app.services.analysis_service import analyze


def rank(g: nx.DiGraph, severity: int = 5) -> list[dict]:
    rows = []
    for node_id, data in g.nodes(data=True):
        a = analyze(g, {node_id: severity})
        times = [x["fail_after_minutes"] for x in a.failure_timeline]
        rows.append({
            "node_id": node_id,
            "name": data["name"],
            "type": data["type"],
            "impact_score": a.overall_score,
            "affected": len(a.impacts) - 1,                    # other nodes touched
            "down_within_1h": sum(1 for t in times if t <= 60),
            "eventually_down": len(times),
        })
    rows.sort(key=lambda r: (-r["impact_score"], -r["affected"], r["node_id"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows
