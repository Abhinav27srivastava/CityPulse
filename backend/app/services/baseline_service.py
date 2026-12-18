"""Baseline comparison: does the engine's repair order beat simple alternatives?

Metric: criticality-weighted outage-hours = sum over nodes of criticality x hours down.

Simulation assumptions (shown in the UI, all simulated):
  * ONE repair crew, repairs one failed root at a time, taking `recovery_minutes` each, no travel time.
  * All reported failures happen at t=0 (a storm); failure time of dependents comes from the
    time-aware model (backup_minutes) on that initial failure set.
  * A dependent comes back as soon as it is no longer affected by the still-unrepaired failures.
  * DEGRADED nodes are still running and are not counted as down.

Strategies compared:
  first_reported : repair in the order failures were reported
  criticality    : highest-criticality root first
  priority       : recovery-priority heuristic, re-ranked after every repair (greedy)
  search         : best of all orders, tried inside this simulation (up to 6 failures)
The greedy heuristic is NOT guaranteed to beat simple baselines; the results show when it does not.
"search" is optimal only inside this simulation model.
"""
import itertools

import networkx as nx

from app.services.analysis_service import analyze
from app.services.propagation_service import propagate
from app.services.timeline_service import failure_times

MAX_BRUTE_FORCE = 6


def _impacted(g, failed):
    if not failed:
        return set()
    return {n for n, r in propagate(g, failed).items() if r.status in ("FAILED", "AT_RISK")}


def evaluate(g: nx.DiGraph, failed: dict[str, int], order: list[str]) -> dict:
    if sorted(order) != sorted(failed):
        raise ValueError("order must contain exactly the failed nodes")
    times = failure_times(g, propagate(g, failed), failed)
    remaining, t = dict(failed), 0
    completions, impacted, schedule = [0], [_impacted(g, remaining)], []
    for root in order:
        dur = g.nodes[root]["recovery_minutes"]
        schedule.append({"node_id": root, "name": g.nodes[root]["name"], "start": t, "end": t + dur})
        t += dur
        remaining.pop(root)
        completions.append(t)
        impacted.append(_impacted(g, remaining))
    total = 0.0
    for n, down_at in times.items():
        restored = next(completions[k] for k in range(len(impacted)) if n not in impacted[k])
        total += g.nodes[n]["criticality"] * max(0, restored - down_at) / 60
    return {"weighted_outage_hours": round(total, 2), "schedule": schedule}


def _engine_order(g, failed):
    remaining, seq = dict(failed), []
    while remaining:
        recs = analyze(g, remaining).recommendations
        pick = next(r.node_id for r in recs if r.node_id in remaining)
        seq.append(pick)
        remaining.pop(pick)
    return seq


def compare(g: nx.DiGraph, failures: list[dict]) -> dict:
    """failures: [{node_id, severity}] in the order they were reported."""
    failed = {f["node_id"]: f["severity"] for f in failures}
    reported = [f["node_id"] for f in failures]
    orders = {
        "first_reported": ("First reported, first fixed", reported),
        "criticality": ("Highest criticality first",
                        sorted(reported, key=lambda r: (-g.nodes[r]["criticality"], reported.index(r)))),
        "priority": ("Priority score, greedy (re-ranked after each repair)", _engine_order(g, failed)),
    }
    if len(reported) <= MAX_BRUTE_FORCE:
        best = min(itertools.permutations(reported),
                   key=lambda p: evaluate(g, failed, list(p))["weighted_outage_hours"])
        orders["search"] = ("Optimized order (searches all orders in the simulation)", list(best))
    results = []
    for key, (label, order) in orders.items():
        res = evaluate(g, failed, order)
        results.append({"key": key, "label": label, **res})
    base = next(r for r in results if r["key"] == "first_reported")["weighted_outage_hours"]
    for r in results:
        r["improvement_vs_first_reported_pct"] = round(100 * (base - r["weighted_outage_hours"]) / base, 1) if base else 0.0
    return {"strategies": results, "assumptions": [
        "One repair crew, repairs take each node's recovery time, no travel time.",
        "All failures occur together at t=0; dependent failure times come from modeled backup durations.",
        "Metric = sum of criticality x hours down. Degraded nodes are not counted as down.",
        "Simulated, heuristic results; 'optimized' is best only inside this model."]}
