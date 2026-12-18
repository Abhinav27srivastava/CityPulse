from pathlib import Path

from app.domain import Edge, Node
from app.services.analysis_service import analyze
from app.services.graph_service import build_graph, load_seed
from app.services.propagation_service import propagate
from app.services.timeline_service import failure_times

SEED = Path(__file__).resolve().parents[2] / "simulator" / "city_seed.json"


def g_of(backups, edges):
    nodes = [Node(i, i, "POWER", 3, 60, backup_minutes=b) for i, b in backups.items()]
    return build_graph(nodes, edges)


def times(g, failed):
    return failure_times(g, propagate(g, failed), failed)


def test_chain_adds_backup_times():
    g = g_of({"A": 0, "B": 60, "C": 120}, [Edge("A", "B"), Edge("B", "C")])
    assert times(g, {"A": 5}) == {"A": 0, "B": 60, "C": 180}


def test_earliest_path_wins():
    g = g_of({"A": 0, "B": 500, "C": 100},
             [Edge("A", "B"), Edge("A", "C"), Edge("C", "B")])
    assert times(g, {"A": 5})["B"] == 500   # direct: 0+500; via C: 100+500


def test_no_backup_fails_immediately():
    g = g_of({"A": 0, "B": 0}, [Edge("A", "B")])
    assert times(g, {"A": 5})["B"] == 0


def test_cycle_terminates():
    g = g_of({"A": 0, "B": 30, "C": 30}, [Edge("A", "B"), Edge("B", "C"), Edge("C", "A")])
    t = times(g, {"A": 5})
    assert t == {"A": 0, "B": 30, "C": 60}


def test_degraded_nodes_get_no_time():
    g = g_of({"A": 0, "B": 90}, [Edge("A", "B", "DEGRADED_BY", .5)])
    assert "B" not in times(g, {"A": 5})


def test_seed_power_a_timeline():
    g = build_graph(*load_seed(SEED))
    t = {x["node_id"]: x["fail_after_minutes"] for x in analyze(g, {"power-a": 5}).failure_timeline}
    assert t == {"signals-a": 0, "pump-a": 120, "tower-a": 240}


def test_seed_power_b_cascade_is_slower_and_deeper():
    g = build_graph(*load_seed(SEED))
    t = {x["node_id"]: x["fail_after_minutes"] for x in analyze(g, {"power-b": 5}).failure_timeline}
    assert t["pump-b"] == 120 and t["tower-b"] == 240 and t["ops-center"] == 240
    assert t["telecom-core"] == 480 and t["traffic-center"] == 540
    assert t["tower-a"] == 720 and t["dispatch"] == 1200   # cascade through telecom


def test_timeline_sorted_and_empty_when_no_failure():
    g = build_graph(*load_seed(SEED))
    tl = [x["fail_after_minutes"] for x in analyze(g, {"power-b": 5}).failure_timeline]
    assert tl == sorted(tl)
    assert analyze(g, {}).failure_timeline == []


def test_redundant_source_keeps_node_alive_longer():
    # v needs a (dies at 60) but also has backup source b (dies at 300): v lasts until 300
    g = g_of({"R": 0, "a": 60, "b": 300, "v": 0},
             [Edge("R", "a"), Edge("R", "b"), Edge("a", "v"), Edge("b", "v", "REDUNDANT", 1)])
    assert times(g, {"R": 5})["v"] == 300


def test_deadline_in_recommendations():
    g = build_graph(*load_seed(SEED))
    rec = {r.node_id: r for r in analyze(g, {"power-a": 5}).recommendations}
    assert rec["power-a"].deadline_minutes == 120 and rec["power-a"].deadline_node == "Water Pump A"
    assert rec["tower-a"].deadline_minutes == 240 and rec["tower-a"].deadline_node == "Telecom Tower A"
    assert rec["signals-a"].deadline_minutes is None   # already down, nothing left to save
