"""Unit tests for road-network snapping, metric buffers, and geometry reconstruction."""

import pytest

from app.road_network.graph_utils import (
    RoadGraph,
    compute_edge_hazard_risks,
    find_blocked_edge_ids,
    find_nearest_node,
    haversine_distance_m,
    reconstruct_road_geometry,
    validate_lat_lng,
)
from app.road_network.road_edge import RoadEdge
from app.road_network.road_node import RoadNode


def test_nearest_node_matching_and_snap_limit():
    g = RoadGraph(
        nodes=[
            RoadNode(1, 30.3160, 78.0300),
            RoadNode(2, 30.3260, 78.0400),
        ]
    )
    node_id, dist_m = find_nearest_node(g, 30.3162, 78.0301, max_snap_distance_m=100.0)
    assert node_id == 1
    assert dist_m < 50.0

    # Far away coordinate exceeds max_snap_distance_m
    with pytest.raises(ValueError, match="exceeding max_snap_distance_m"):
        find_nearest_node(g, 30.4000, 78.1000, max_snap_distance_m=200.0)


def test_invalid_coordinates_and_empty_graph_snapping():
    with pytest.raises(ValueError):
        validate_lat_lng(95.0, 78.0)
    with pytest.raises(ValueError):
        haversine_distance_m(30.0, 185.0, 30.0, 78.0)

    empty = RoadGraph()
    with pytest.raises(ValueError, match="empty"):
        find_nearest_node(empty, 30.31, 78.03)


def test_blocked_edges_and_hazard_buffers_and_geometry():
    g = RoadGraph(
        nodes=[
            RoadNode(1, 30.3160, 78.0300),
            RoadNode(2, 30.3160, 78.0340),
            RoadNode(3, 30.3190, 78.0340),
        ]
    )
    g.add_edge(RoadEdge("e12", 1, 2, 380.0))
    g.add_edge(RoadEdge("e23", 2, 3, 330.0))

    blocked = find_blocked_edge_ids(g, [(30.3160, 78.0320, 50.0)])
    assert "e12" in blocked
    assert "e23" not in blocked

    risks = compute_edge_hazard_risks(g, [(30.3175, 78.0340, 50.0, 6.0)])
    assert risks.get("e23") == 6.0
    assert "e12" not in risks

    geom = reconstruct_road_geometry(g, ["e12", "e23"])
    assert len(geom) == 3
    assert geom[0] == [30.316, 78.03]
    assert geom[-1] == [30.319, 78.034]
