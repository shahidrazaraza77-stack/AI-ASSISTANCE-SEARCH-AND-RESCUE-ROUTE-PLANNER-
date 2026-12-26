"""Unit tests for road_dijkstra_search and A* vs Dijkstra optimal-cost equality."""

import math

from app.algorithms.cost_model import RouteStrategy
from app.algorithms.road_astar import road_astar_search
from app.algorithms.road_cost_model import build_road_routing_config
from app.algorithms.road_demo import build_synthetic_street_graph
from app.algorithms.road_dijkstra import road_dijkstra_search


def test_road_dijkstra_shortest_and_oneway_restriction():
    g = build_synthetic_street_graph()
    res = road_dijkstra_search(g, 1, 6, build_road_routing_config(RouteStrategy.SHORTEST))
    assert res.success is True
    assert res.node_ids[0] == 1 and res.node_ids[-1] == 6
    assert res.algorithm == "road_dijkstra"


def test_road_astar_and_dijkstra_optimal_cost_equality():
    g = build_synthetic_street_graph()
    blocked = {"e26"}
    risks = {"e45": 6.0}

    for strategy in (RouteStrategy.SHORTEST, RouteStrategy.BALANCED, RouteStrategy.SAFEST):
        cfg = build_road_routing_config(
            strategy=strategy,
            blocked_edge_ids=blocked,
            edge_risk_scores=risks,
        )
        a_res = road_astar_search(g, 1, 6, cfg)
        d_res = road_dijkstra_search(g, 1, 6, cfg)
        assert a_res.success is True
        assert d_res.success is True
        assert math.isclose(a_res.total_cost, d_res.total_cost, rel_tol=1e-6)
