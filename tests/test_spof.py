from pathlib import Path

import networkx as nx

from app.services.graph_service import build_graph, load_seed
from app.services.spof_service import rank

SEED = Path(__file__).resolve().parents[2] / "simulator" / "city_seed.json"


def test_covers_every_node_sorted_and_ranked():
    g = build_graph(*load_seed(SEED))
    r = rank(g)
    assert {x["node_id"] for x in r} == set(g.nodes)
    scores = [x["impact_score"] for x in r]
    assert scores == sorted(scores, reverse=True)
    assert [x["rank"] for x in r] == list(range(1, len(r) + 1))


def test_substations_outrank_leaf_nodes():
    g = build_graph(*load_seed(SEED))
    by = {x["node_id"]: x for x in rank(g)}
    assert by["power-b"]["impact_score"] > by["signals-a"]["impact_score"]
    assert by["power-b"]["affected"] > by["pump-a"]["affected"]
    assert by["signals-a"]["affected"] == 0 and by["hospital"]["affected"] == 0


def test_does_not_mutate_graph():
    g = build_graph(*load_seed(SEED))
    before = (nx.to_dict_of_dicts(g), dict(g.nodes(data=True)))
    rank(g)
    assert before == (nx.to_dict_of_dicts(g), dict(g.nodes(data=True)))
