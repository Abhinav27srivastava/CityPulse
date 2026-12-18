"""FastAPI layer over the engine. State is in memory (no database/Redis yet)."""
from dataclasses import asdict
from pathlib import Path

import json

import networkx as nx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services import baseline_service, spof_service
from app.services.analysis_service import analyze
from app.services.graph_service import build_graph, load_seed

ROOT = Path(__file__).resolve().parents[2]
STATIC = Path(__file__).parent / "static"

app = FastAPI(title="InfraPulse (simulation / decision support)")
GRAPH = build_graph(*load_seed(ROOT / "simulator" / "city_seed.json"))
FAILED: dict[str, int] = {}   # currently failed root nodes -> severity
LOG: list[dict] = []


class FailureIn(BaseModel):
    node_id: str
    severity: int = Field(5, ge=1, le=5)


class RecoveryIn(BaseModel):
    node_id: str


def _layers() -> dict[str, int]:
    try:
        return {n: i for i, gen in enumerate(nx.topological_generations(GRAPH)) for n in gen}
    except nx.NetworkXUnfeasible:
        return {n: 0 for n in GRAPH}


def _state() -> dict:
    a = analyze(GRAPH, FAILED)
    status = {i.node_id: i.status for i in a.impacts}
    layers = _layers()
    return {
        "nodes": [{"id": n, "name": d["name"], "type": d["type"], "criticality": d["criticality"],
                   "recovery_minutes": d["recovery_minutes"], "backup_minutes": d["backup_minutes"], "latitude": d["latitude"], "longitude": d["longitude"], "layer": layers[n],
                   "status": status.get(n, "OPERATIONAL")} for n, d in GRAPH.nodes(data=True)],
        "edges": [{"source": u, "target": v, "type": d["dep_type"], "strength": d["strength"]}
                  for u, v, d in GRAPH.edges(data=True)],
        "failed": FAILED,
        "overall_score": a.overall_score,
        "impacts": [asdict(i) for i in a.impacts],
        "recommendations": [asdict(r) for r in a.recommendations],
        "timeline": a.failure_timeline,
        "log": LOG[-30:],
    }


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/state")
def state():
    return _state()


@app.get("/api/analysis/spof")
def spof():
    return {"severity": 5, "note": "Single-node failures only; simulated, heuristic scores.",
            "ranking": spof_service.rank(GRAPH)}


@app.get("/api/analysis/baseline")
def baseline(scenario: str | None = None):
    scenarios = json.loads((ROOT / "simulator" / "scenarios.json").read_text())
    name = scenario or next(iter(scenarios))
    if name not in scenarios:
        raise HTTPException(404, "Unknown scenario")
    sc = scenarios[name]
    out = baseline_service.compare(GRAPH, sc["failures"])
    names = {n: d["name"] for n, d in GRAPH.nodes(data=True)}
    return {"scenario": name, "title": sc["title"], "scenarios": {k: v["title"] for k, v in scenarios.items()},
            "reported_order": [names[f["node_id"]] for f in sc["failures"]], **out}


@app.post("/api/simulator/failure")
def failure(body: FailureIn):
    if body.node_id not in GRAPH:
        raise HTTPException(404, "Unknown node")
    FAILED[body.node_id] = body.severity
    LOG.append({"action": "FAILURE", "node": GRAPH.nodes[body.node_id]["name"], "severity": body.severity})
    return _state()


@app.post("/api/simulator/recovery")
def recovery(body: RecoveryIn):
    if body.node_id not in FAILED:
        raise HTTPException(409, "Node is not currently failed")
    del FAILED[body.node_id]
    LOG.append({"action": "RECOVERY", "node": GRAPH.nodes[body.node_id]["name"]})
    return _state()


@app.post("/api/simulator/reset")
def reset():
    FAILED.clear()
    LOG.clear()
    return _state()


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")
