"""Run: PYTHONPATH=. python demo.py   -> prints the power-failure scenario from the seed city."""
from pathlib import Path
from app.services.analysis_service import analyze
from app.services.graph_service import build_graph, load_seed

g = build_graph(*load_seed(Path(__file__).resolve().parents[1] / "simulator" / "city_seed.json"))
a = analyze(g, {"power-a": 5})
print(f"Overall impact (heuristic): {a.overall_score}/100\n")
for i in a.impacts:
    print(f"{i.status:9} {i.score:5.1f}  {i.name:28} {i.explanation}")
print("\nRecovery order:")
for r in a.recommendations:
    print(f"{r.priority}. {r.name:28} score {r.score}  {r.reason}")
print("\nAfter Substation A recovers:", analyze(g, {}).overall_score)
