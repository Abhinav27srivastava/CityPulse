# CityPulse

### Detect the Failure. Predict the Impact. Restore Smarter.

**CityPulse** is a simulation-based city infrastructure monitoring and decision-support platform that demonstrates how a failure in one urban infrastructure system can trigger cascading disruptions across other essential services.

It models electricity, water supply, telecommunications, traffic and emergency services as an interconnected dependency graph.

When an infrastructure component fails, CityPulse identifies potentially affected services, projects when they may become unavailable based on modeled backup durations, calculates impact scores and recommends a priority order for restoration.

> **Important:** CityPulse is a simulation and decision-support prototype. All infrastructure data, backup durations, repair times and scores are modeled assumptions or heuristics, not real-world measurements or validated predictions. It does not control actual infrastructure.

---

## Key Features

### 1. Failure Propagation
- Simulates infrastructure failures and identifies downstream dependencies.
- Marks affected components as `AT_RISK` or `DEGRADED`.
- Only the reported failed component is marked `FAILED`.
- Handles redundant backups, multiple dependency paths and cycles.

### 2. Time-Aware Failure Projection
- Models backup capacity using `backup_minutes`.
- Represents battery backup, generators and stored water.
- Estimates when dependent services may become unavailable.
- Provides an interactive time slider to explore future infrastructure states.

### 3. Impact Scoring
Calculates a heuristic impact score using:

`(Criticality / 5) × Path Strength × (Severity / 5) × 100`

Each affected component includes a plain-language explanation of its impact.

### 4. Recovery Recommendations
Ranks infrastructure restoration priorities using:

`Criticality × (1 + Affected Downstream) / Repair Time`

- Considers criticality, downstream impact and estimated repair time.
- Displays estimated restoration durations.
- Provides deadlines based on projected service failure times.

### 5. Single Point of Failure (SPOF) Analysis
- Simulates individual node failures.
- Identifies components with significant downstream impact.
- Ranks infrastructure components to highlight potential weak points.

### 6. Repair-Order Comparison
Simulates a multi-failure storm with one repair crew and compares four restoration strategies:

- First Reported, First Fixed
- Highest Criticality First
- Greedy Priority Heuristic
- Optimized Order (searches all possible orders within the simulation)

Strategies are compared using **criticality-weighted outage-hours**.

Results are calculated dynamically, not hardcoded.

### Key Finding

The greedy priority heuristic can outperform the first-reported-first-fixed approach, while highest-criticality-first may perform better in certain scenarios.

The searched order provides the best result within the simulation model. This demonstrates why recovery strategies should be measured rather than assumed to be optimal.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | HTML, SVG, JavaScript |
| Backend | Python, FastAPI |
| Graph Engine | NetworkX |
| Algorithms | BFS/DFS, Dijkstra-based timeline analysis |
| APIs | FastAPI REST APIs |
| Data Storage | JSON seed files, in-memory state |
| Testing | Pytest (39 tests) |

### Architecture

**01 — Input Layer**
- Simulated infrastructure failure events
- City infrastructure data from JSON files

**02 — Core Engine**
- Failure propagation
- Time-aware failure projection
- Impact scoring
- Recovery recommendations
- SPOF and repair-order analysis

**03 — Data Layer**
- JSON seed files
- In-memory simulation state

**04 — Output Layer**
- Interactive city infrastructure dashboard
- SVG dependency graph
- Simulation and recovery controls

### AI / ML

CityPulse does not currently use a machine learning model. Its analysis is based on graph algorithms, dependency rules and heuristic scoring.

### Future Technology Scope

PostgreSQL, Redis Streams, WebSockets and cloud deployment are planned enhancements. They are not part of the current implementation.

---

## Getting Started

### Prerequisites

- Python 3.10 or higher
- Git
- VS Code (recommended)

### 1. Clone the Repository

```bash
git clone https://github.com/Abhinav27srivastava/CityPulse.git
cd CityPulse
```

### 2. Navigate to Backend

```bash
cd backend
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate the Environment

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

**Mac/Linux:**

```bash
source .venv/bin/activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Python Path

**Windows PowerShell:**

```powershell
$env:PYTHONPATH="."
```

**Mac/Linux:**

```bash
export PYTHONPATH=.
```

### 7. Start the Application

```bash
python -m uvicorn app.main:app --reload
```

Open the dashboard:

http://127.0.0.1:8000/

API documentation:

http://127.0.0.1:8000/docs

---

## Running Tests

Run the automated test suite:

```bash
python -m pytest -q
```

The project includes 39 automated tests covering the implemented simulation and analysis features.

## Running the Demo Scenario

To print the base scenario in the terminal:

```bash
python demo.py
```

---

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Application health check |
| GET | `/api/state` | Infrastructure graph, statuses, impacts and recommendations |
| POST | `/api/simulator/failure` | Simulate a node failure |
| POST | `/api/simulator/recovery` | Recover a failed node |
| POST | `/api/simulator/reset` | Reset the simulation |
| GET | `/api/analysis/spof` | Single Point of Failure ranking |
| GET | `/api/analysis/baseline?scenario=storm_1` | Repair-order comparison |

### Example Failure Request

```json
{
  "node_id": "power-a",
  "severity": 5
}
```

### Example Recovery Request

```json
{
  "node_id": "power-a"
}
```

---

## How the Model Works

### Dependency Graph

An edge `A → B` means **B depends on A**.

### Dependency Types

- **REQUIRES:** If A is affected, B may become `AT_RISK`. A healthy redundant backup can reduce the impact.
- **DEGRADED_BY:** B operates at reduced capacity when its dependency is affected.
- **REDUNDANT:** Represents an alternate or backup dependency.

### Failure Timeline

The projected failure time of a dependent component is based on:

`Time Supply Is Lost + Backup Duration`

The engine uses Dijkstra-based timeline analysis to calculate projected failure times while handling dependency cycles.

### Recovery Simulation

When a recovery event occurs, the recovered node is removed from the failed set and the infrastructure state is recalculated. Other independent failures remain active.

---

## Project Structure

```text
CityPulse/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── domain.py
│   │   ├── services/
│   │   │   ├── graph_service.py
│   │   │   ├── propagation_service.py
│   │   │   ├── timeline_service.py
│   │   │   ├── impact_service.py
│   │   │   ├── recovery_service.py
│   │   │   ├── analysis_service.py
│   │   │   ├── spof_service.py
│   │   │   └── baseline_service.py
│   │   └── static/
│   │       └── index.html
│   │
│   ├── tests/
│   ├── requirements.txt
│   └── demo.py
│
├── simulator/
│   ├── city_seed.json
│   └── scenarios.json
│
└── README.md
```

### Simulated Infrastructure Dataset

- 18 infrastructure nodes
- 27 dependency relationships
- Multiple infrastructure categories
- Multi-failure storm scenarios

---

## Limitations

CityPulse is currently a prototype with the following limitations:

- Simulation state is stored in memory and resets when the application restarts.
- No persistent database is currently implemented.
- No Redis event queue or WebSocket integration.
- The dashboard uses HTML, SVG and JavaScript rather than React.
- Infrastructure dependencies, backup durations and repair times are modeled assumptions.
- The repair-order model assumes one repair crew, no travel time and simultaneous initial failures.
- SPOF analysis currently evaluates individual node failures.

These limitations define the current prototype scope and provide opportunities for future development.

---

## Future Scope

Potential future enhancements include:

1. **PostgreSQL Integration:** Persistent storage for infrastructure nodes, incidents and simulation history.
2. **Redis Streams:** Asynchronous event processing, retries and reliable event handling.
3. **WebSocket Integration:** Real-time dashboard updates.
4. **React Dashboard:** A more modular and scalable frontend.
5. **Cloud Deployment:** Online access to the CityPulse platform.
6. **Real Infrastructure Data:** Integration with authorized sensor feeds and validated infrastructure datasets.
7. **Geospatial Visualization:** OpenStreetMap-based infrastructure mapping.

---

## Development & AI Assistance

CityPulse was developed as a simulation-based software prototype using Python, FastAPI, NetworkX, HTML, SVG and JavaScript.

AI tools assisted with brainstorming, code development, debugging and documentation. The team reviewed, tested and refined the implementation, including its failure propagation, impact analysis and recovery algorithms.

All infrastructure data and simulation outcomes are modeled assumptions, not real-world measurements.

---



**Project:** CityPulse
**GitHub:** https://github.com/Abhinav27srivastava/CityPulse

---

# CityPulse

### A city is only as resilient as the connections that keep it running.