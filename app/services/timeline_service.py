"""Time-aware failure projection.

Each node has `backup_minutes`: how long it keeps running on reserve (battery, generator,
stored water) after its supply is lost. A reported root fails at t=0.

For a REQUIRES edge u -> v (v has no healthy backup):
    supply_lost[v] = max( fail_time[u], redundancy_floor[v] )
    fail_time[v]   = supply_lost[v] + backup_minutes[v]      (earliest over all u)

redundancy_floor[v] = the latest failure time among v's own REDUNDANT sources: while a backup
source is still alive, v keeps getting supply. Floors depend on times and times on floors, so
we iterate until stable (floors only grow, so this converges; capped for safety).
Dijkstra handles cycles because times never decrease along an edge.
Backup durations are modeled assumptions. DEGRADED nodes get no time.
"""
import heapq

import networkx as nx

from app.services.propagation_service import Reach


def _dijkstra(g, eligible, failed, floors):
    times = {r: 0 for r in failed}
    heap = [(0, r) for r in failed]
    heapq.heapify(heap)
    while heap:
        t, u = heapq.heappop(heap)
        if t > times[u]:
            continue
        for v in g.successors(u):
            if v in failed or v not in eligible or g[u][v]["dep_type"] != "REQUIRES":
                continue
            cand = max(t, floors.get(v, 0)) + g.nodes[v]["backup_minutes"]
            if cand < times.get(v, float("inf")):
                times[v] = cand
                heapq.heappush(heap, (cand, v))
    return times


def failure_times(g: nx.DiGraph, reach: dict[str, Reach], failed: dict[str, int]) -> dict[str, int]:
    eligible = {n for n, r in reach.items() if r.status in ("FAILED", "AT_RISK")}
    floors: dict[str, int] = {}
    times = _dijkstra(g, eligible, failed, floors)
    for _ in range(len(g) + 1):
        new = {}
        for v in times:
            if v in failed:
                continue
            reds = [u for u in g.predecessors(v) if g[u][v]["dep_type"] == "REDUNDANT"]
            if reds and all(u in times for u in reds):   # a backup that never fails gives no floor
                new[v] = max(times[u] for u in reds)
        if new == floors:
            break
        floors = new
        times = _dijkstra(g, eligible, failed, floors)
    return times
