"""Unit tests for road_astar_search on synthetic directed road graphs."""

import pytest

from app.algorithms.cost_model import RouteStrategy
from app.algorithms.road_astar import road_astar_search
from app.algorithms.road_cost_model import build_road_routing_config
from app.road_network.graph_utils import RoadGraph, haversine_distance_m
from app.road_network.road_edge import RoadEdge
from app.road_network.road_node import RoadNode


def _make_two_route_graph() -> RoadGraph:
    nodes = [
        RoadNode(1, 30.3160, 78.0300),
        RoadNode(2, 30.3160, 78.0340),
        RoadNode(3, 30.3160, 78.0380),
        RoadNode(4, 30.3130, 78.0340),
    ]
    g = RoadGraph(nodes=nodes)
    coords = {n.id: (n.latitude, n.longitude) for n in nodes}

    def d(u: int, v: int) -> float:
        return haversine_distance_m(*coords[u], *coords[v])

    g.add_edge(RoadEdge("e12", 1, 2, d(1, 2), oneway=True))
    g.add_edge(RoadEdge("e23", 2, 3, d(2, 3), oneway=True))
    g.add_edge(RoadEdge("e14", 1, 4, d(1, 4), oneway=False))
    g.add_edge(RoadEdge("e43", 4, 3, d(4, 3), oneway=False))
    return g


def test_road_astar_shortest_and_blocked_detour():
    g = _make_two_route_graph()
    res = road_astar_search(g, 1, 3, build_road_routing_config(RouteStrategy.SHORTEST))
    assert res.success is True
    assert res.node_ids == [1, 2, 3]
    assert len(res.geometry) == 3

    # Block e23 -> must detour via node 4
    blocked_cfg = build_road_routing_config(
        RouteStrategy.SHORTEST, blocked_edge_ids={"e23"}
    )
    detour = road_astar_search(g, 1, 3, blocked_cfg)
    assert detour.success is True
    assert detour.node_ids == [1, 4, 3]


def test_road_astar_hazard_avoidance():
    g = _make_two_route_graph()
    safe_cfg = build_road_routing_config(
        RouteStrategy.SAFEST, edge_risk_scores={"e12": 10.0}
    )
    res = road_astar_search(g, 1, 3, safe_cfg)
    assert res.success is True
    assert res.node_ids == [1, 4, 3]
    assert res.total_risk_score == 0.0


def test_road_astar_oneway_unreachable_and_empty():
    g = _make_two_route_graph()
    # Node 2 -> 1 is not allowed because e12 is one-way
    no_back = road_astar_search(g, 2, 1)
    assert no_back.success is False

    same = road_astar_search(g, 1, 1)
    assert same.success is True
    assert same.node_ids == [1]

    with pytest.raises(ValueError, match="empty"):
        road_astar_search(RoadGraph(), 1, 2)
