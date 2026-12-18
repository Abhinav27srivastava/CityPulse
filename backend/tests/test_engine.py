from pathlib import Path

import pytest

from app.domain import Edge, Node
from app.services.analysis_service import analyze
from app.services.graph_service import build_graph, load_seed
from app.services.propagation_service import propagate

SEED = Path(__file__).resolve().parents[2] / "simulator" / "city_seed.json"


@pytest.fixture
def city():
    nodes, edges = load_seed(SEED)
    return build_graph(nodes, edges)


def small(edges, ids="ABCD"):
    nodes = [Node(i, i, "POWER", 3, 60) for i in ids]
    return build_graph(nodes, edges)


def status(result):
    return {i.node_id: i.status for i in result.impacts}


def test_power_failure_statuses(city):
    s = status(analyze(city, {"power-a": 5}))
    assert s["power-a"] == "FAILED"
    assert s["pump-a"] == s["signals-a"] == s["tower-a"] == "AT_RISK"
    # backups keep these partly running
    assert s["hospital"] == "DEGRADED"           # generator is healthy
    assert s["treatment-plant"] == "DEGRADED"    # pump B is healthy
    assert s["dispatch"] == "DEGRADED"           # tower B is healthy
    assert "power-b" not in s and "pump-b" not in s  # unrelated nodes untouched


def test_only_root_is_failed(city):
    s = status(analyze(city, {"power-a": 5}))
    assert [n for n, v in s.items() if v == "FAILED"] == ["power-a"]


def test_redundancy_lost_when_backup_also_affected(city):
    s = status(analyze(city, {"power-a": 5, "power-b": 5}))
    assert s["treatment-plant"] == "AT_RISK"     # both pumps lost


def test_inactive_edge_ignored():
    g = small([Edge("A", "B", "REQUIRES", 1, True), Edge("B", "C", "REQUIRES", 1, False)])
    assert set(propagate(g, {"A": 5})) == {"A", "B"}


def test_degraded_by_is_degraded_and_terminal():
    g = small([Edge("A", "B", "DEGRADED_BY", .5), Edge("B", "C", "REQUIRES", 1)])
    r = propagate(g, {"A": 5})
    assert r["B"].status == "DEGRADED" and "C" not in r


def test_cycle_terminates():
    g = small([Edge("A", "B"), Edge("B", "C"), Edge("C", "A")])
    r = propagate(g, {"A": 4})
    assert r["A"].status == "FAILED" and r["B"].status == r["C"].status == "AT_RISK"


def test_disconnected_nodes_unaffected():
    g = small([Edge("A", "B")])
    assert set(propagate(g, {"A": 5})) == {"A", "B"}


def test_stronger_path_wins():
    g = small([Edge("A", "D", "REQUIRES", .2), Edge("A", "B", "REQUIRES", 1),
               Edge("B", "D", "REQUIRES", .9)])
    assert propagate(g, {"A": 5})["D"].strength == pytest.approx(.9)


def test_recovery_recalculates_not_resets(city):
    both = analyze(city, {"power-a": 5, "power-c": 5})
    after = analyze(city, {"power-c": 5})  # power A restored
    assert status(after).get("pump-a") is None
    assert status(after)["fire-station"] == "AT_RISK"  # still hit by power C
    assert after.overall_score < both.overall_score
    assert analyze(city, {}).impacts == []


def test_recommendation_ranking(city):
    rec = analyze(city, {"power-a": 5}).recommendations
    assert rec[0].node_id == "power-a" and rec[0].priority == 1
    scores = [r.score for r in rec]
    assert scores == sorted(scores, reverse=True)
    assert all(city.nodes[r.node_id]["name"] for r in rec)


def test_scores_in_range_and_explained(city):
    a = analyze(city, {"power-a": 5})
    assert 0 < a.overall_score <= 100
    assert all(0 <= i.score <= 100 and i.explanation for i in a.impacts)


def test_lower_severity_lowers_score(city):
    assert analyze(city, {"power-a": 2}).overall_score < analyze(city, {"power-a": 5}).overall_score


def test_invalid_input_rejected(city):
    with pytest.raises(ValueError):
        propagate(city, {"nope": 3})
    with pytest.raises(ValueError):
        propagate(city, {"power-a": 9})
    with pytest.raises(ValueError):
        build_graph([Node("A", "A", "POWER", 3, 60)], [Edge("A", "Z")])
