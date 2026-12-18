from pathlib import Path

import pytest

from app.domain import Edge, Node
from app.services.baseline_service import compare, evaluate
from app.services.graph_service import build_graph, load_seed

SEED = Path(__file__).resolve().parents[2] / "simulator" / "city_seed.json"


def toy():
    nodes = [Node("A", "A", "POWER", 1, 100), Node("B", "B", "POWER", 5, 100),
             Node("C", "C", "POWER", 5, 10, backup_minutes=0)]
    return build_graph(nodes, [Edge("B", "C")])


FAILS = [{"node_id": "A", "severity": 5}, {"node_id": "B", "severity": 5}]


def test_hand_computed_totals():
    g, failed = toy(), {"A": 5, "B": 5}
    # fix A then B: A 1x100min, B 5x200min, C 5x200min  = (100+1000+1000)/60 = 35.0
    assert evaluate(g, failed, ["A", "B"])["weighted_outage_hours"] == 35.0
    # fix B then A: B 5x100, C 5x100, A 1x200 = 1200/60 = 20.0
    assert evaluate(g, failed, ["B", "A"])["weighted_outage_hours"] == 20.0


def test_compare_ranks_strategies():
    r = {s["key"]: s for s in compare(toy(), FAILS)["strategies"]}
    assert r["first_reported"]["weighted_outage_hours"] == 35.0
    assert r["priority"]["weighted_outage_hours"] == 20.0
    assert r["search"]["weighted_outage_hours"] == 20.0
    assert r["priority"]["improvement_vs_first_reported_pct"] == pytest.approx(42.9, abs=0.1)


def test_reserve_outlasting_repair_means_no_dependent_outage():
    nodes = [Node("B", "B", "POWER", 5, 60), Node("C", "C", "POWER", 5, 10, backup_minutes=300)]
    g = build_graph(nodes, [Edge("B", "C")])
    # only B itself is down (5 x 1h); C's reserve outlasts the repair
    assert evaluate(g, {"B": 5}, ["B"])["weighted_outage_hours"] == 5.0


def test_invalid_order_rejected():
    with pytest.raises(ValueError):
        evaluate(toy(), {"A": 5, "B": 5}, ["A"])


def test_search_is_never_worse_than_other_strategies_on_seed():
    g = build_graph(*load_seed(SEED))
    fails = [{"node_id": n, "severity": 5} for n in ["tower-b", "pump-b", "power-a", "power-b"]]
    r = {s["key"]: s["weighted_outage_hours"] for s in compare(g, fails)["strategies"]}
    assert r["search"] <= min(r["first_reported"], r["criticality"], r["priority"])
    assert r["first_reported"] > r["search"]


def test_total_repair_time_same_for_all_strategies():
    g = build_graph(*load_seed(SEED))
    fails = [{"node_id": n, "severity": 5} for n in ["tower-b", "signals-a", "power-c", "power-b"]]
    ends = {s["schedule"][-1]["end"] for s in compare(g, fails)["strategies"]}
    assert len(ends) == 1
