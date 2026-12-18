import pytest
from fastapi.testclient import TestClient

from app.main import app

c = TestClient(app)


@pytest.fixture(autouse=True)
def _reset():
    c.post("/api/simulator/reset")


def test_initial_state_all_operational():
    s = c.get("/api/state").json()
    assert len(s["nodes"]) == 18 and {n["status"] for n in s["nodes"]} == {"OPERATIONAL"}


def test_failure_then_recovery():
    s = c.post("/api/simulator/failure", json={"node_id": "power-a", "severity": 5}).json()
    st = {n["id"]: n["status"] for n in s["nodes"]}
    assert st["power-a"] == "FAILED" and st["pump-a"] == "AT_RISK" and s["overall_score"] > 0
    assert s["recommendations"][0]["node_id"] == "power-a"
    s = c.post("/api/simulator/recovery", json={"node_id": "power-a"}).json()
    assert {n["status"] for n in s["nodes"]} == {"OPERATIONAL"} and s["overall_score"] == 0


def test_recovery_keeps_other_failures():
    c.post("/api/simulator/failure", json={"node_id": "power-a", "severity": 5})
    c.post("/api/simulator/failure", json={"node_id": "power-c", "severity": 5})
    s = c.post("/api/simulator/recovery", json={"node_id": "power-a"}).json()
    st = {n["id"]: n["status"] for n in s["nodes"]}
    assert st["pump-a"] == "OPERATIONAL" and st["fire-station"] == "AT_RISK"


def test_validation_errors():
    assert c.post("/api/simulator/failure", json={"node_id": "nope"}).status_code == 404
    assert c.post("/api/simulator/failure", json={"node_id": "power-a", "severity": 9}).status_code == 422
    assert c.post("/api/simulator/recovery", json={"node_id": "power-a"}).status_code == 409


def test_state_includes_timeline():
    s = c.post("/api/simulator/failure", json={"node_id": "power-a", "severity": 5}).json()
    t = {x["node_id"]: x["fail_after_minutes"] for x in s["timeline"]}
    assert t == {"signals-a": 0, "pump-a": 120, "tower-a": 240}
    assert c.post("/api/simulator/reset").json()["timeline"] == []


def test_spof_endpoint():
    r = c.get("/api/analysis/spof").json()
    assert len(r["ranking"]) == 18 and r["ranking"][0]["rank"] == 1 and "note" in r


def test_baseline_endpoint():
    r = c.get("/api/analysis/baseline").json()
    keys = {s["key"] for s in r["strategies"]}
    assert {"first_reported", "criticality", "priority", "search"} <= keys and r["assumptions"]
    assert c.get("/api/analysis/baseline?scenario=nope").status_code == 404
    assert len(r["scenarios"]) >= 3
