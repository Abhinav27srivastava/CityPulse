<<<<<<< HEAD
# CityPulse/InfraPulse

**Detect the failure. Predict the impact. Restore smarter.**

InfraPulse is a **simulation and decision-support prototype** for city infrastructure. It models power, water,
telecom, traffic and emergency services as a dependency graph, and shows how one failure can spread to other
services, *when* each one would go dark, and in what order repairs should happen.

> All data is simulated. Backup durations, repair times and scores are modeled assumptions and heuristics,
> not measurements or validated predictions. It does not control real infrastructure.

## What it does

- **Failure propagation:** a reported failure marks dependents as `AT_RISK` or `DEGRADED`. Only the reported node is `FAILED`.
  Redundant backups, multiple paths and dependency cycles are handled.
- **Time-aware projection:** each node has `backup_minutes` (battery, generator, stored water). The engine projects when
  each service stops. A time slider in the dashboard shows the city at any hour after the failure.
- **Impact scoring:** `criticality/5 x path strength x severity/5 x 100`, with a plain-language explanation per node.
- **Recovery recommendations:** ranked by `criticality x (1 + affected downstream) / repair time`, with deadlines
  ("restore within 2h or Water Pump A goes dark").
- **Single-point-of-failure ranking:** each node is failed alone and the engine ranks which ones hurt the city most.
- **Repair-order comparison:** simulates one repair crew in a multi-failure storm and compares *first reported*,
  *highest criticality first*, a *greedy priority heuristic*, and a *search over all orders*, using
  criticality-weighted outage-hours. Computed live, not hardcoded.

### A finding worth knowing
The greedy priority heuristic beats "first reported, first fixed", but in some scenarios simple
"highest criticality first" does better. The searched order is best, but only inside the simulation model.
That is why the project measures its ordering instead of claiming it is optimal.

## Run it

Requires Python 3.10+.

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1      Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Windows PowerShell: $env:PYTHONPATH="."             Mac/Linux: export PYTHONPATH=.
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 (API docs at `/docs`).

Run the tests (39):

```bash
python -m pytest -q
```

Print the base scenario in the terminal: `python demo.py`.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | health check |
| GET | `/api/state` | graph, statuses, impacts, recommendations, failure timeline |
| POST | `/api/simulator/failure` | `{node_id, severity}` fail a node |
| POST | `/api/simulator/recovery` | `{node_id}` recover a node (others stay failed) |
| POST | `/api/simulator/reset` | reset the scenario |
| GET | `/api/analysis/spof` | single-point-of-failure ranking |
| GET | `/api/analysis/baseline?scenario=storm_1` | repair-order comparison |

## How the model works

- An edge `A -> B` means **B depends on A**.
- `REQUIRES`: if A is affected, B is `AT_RISK`, unless B has a healthy `REDUNDANT` backup, then it is only `DEGRADED`.
- `DEGRADED_BY`: B runs at reduced capacity. `REDUNDANT`: A was a backup for B.
- Failure time of B = (time its supply is lost, or when its own backup sources also fail) + `backup_minutes[B]`,
  computed with Dijkstra, so cycles terminate.
- A recovery event removes the node from the failed set and recomputes, so other failures keep their effects.

## Project structure

```
backend/app/
  main.py                      FastAPI app and routes
  domain.py                    Node and Edge objects
  services/
    graph_service.py           builds the NetworkX graph
    propagation_service.py     failure propagation engine
    timeline_service.py        time-aware failure projection
    impact_service.py          impact scoring
    recovery_service.py        recovery ranking and deadlines
    analysis_service.py        one entry point for the above
    spof_service.py            single-point-of-failure ranking
    baseline_service.py        repair-order comparison
  static/index.html            dashboard (plain HTML, SVG, JavaScript)
backend/tests/                 pytest suite
simulator/city_seed.json       18 nodes, 27 dependencies (simulated)
simulator/scenarios.json       multi-failure storm scenarios
```

## Limitations (honest status)

- State is held in memory. There is **no database, Redis event queue, WebSocket or Docker setup yet**.
- The dashboard is plain HTML/JavaScript, not a React app.
- Dependencies, backup durations and repair times are assumptions; real city data would replace them.
- The repair-order model assumes one crew, no travel time, and simultaneous failures.
- The SPOF ranking covers single-node failures only.

## Possible next steps

PostgreSQL with migrations, a Redis Streams event worker with idempotent processing and retries,
WebSocket live updates, a React dashboard, Docker Compose, and real or OpenStreetMap-based city data.

[Optional: add a short note on how the project was built, including any AI assistance, as your hackathon rules require.]
=======
# CityPulse
>>>>>>> origin/main
