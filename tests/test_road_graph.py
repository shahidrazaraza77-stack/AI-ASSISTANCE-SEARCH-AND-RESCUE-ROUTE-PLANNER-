"""Unit tests for RoadGraph construction, one-way directionality, and NetworkX conversion."""

import networkx as nx
import pytest

from app.road_network.graph_builder import build_road_graph_from_networkx
from app.road_network.graph_utils import RoadGraph
from app.road_network.road_edge import RoadEdge
from app.road_network.road_node import RoadNode


def test_basic_road_graph_construction_and_oneway():
    nodes = [
        RoadNode(1, 30.3160, 78.0300),
        RoadNode(2, 30.3160, 78.0320),
    ]
    g = RoadGraph(nodes=nodes)
    g.add_edge(RoadEdge("e12", 1, 2, 192.0, oneway=True, name="Main St"))

    assert g.node_count == 2
    assert g.edge_count == 1
    assert len(g.neighbors(1)) == 1
    assert len(g.neighbors(2)) == 0  # One-way restriction respected


def test_empty_graph_and_disconnected_roads():
    empty = RoadGraph()
    assert empty.node_count == 0
    assert empty.edge_count == 0

    g = RoadGraph(
        nodes=[RoadNode(1, 30.31, 78.03), RoadNode(2, 30.32, 78.04)]
    )
    assert g.neighbors(1) == []
    assert g.neighbors(2) == []


def test_invalid_edge_length_and_missing_node():
    with pytest.raises(ValueError, match="non-negative"):
        RoadEdge("bad", 1, 2, -10.0)

    g = RoadGraph(nodes=[RoadNode(1, 30.31, 78.03)])
    with pytest.raises(ValueError, match="missing node"):
        g.add_edge(RoadEdge("missing", 1, 99, 50.0))


def test_build_road_graph_from_networkx():
    nx_g = nx.MultiDiGraph()
    nx_g.add_node(10, y=30.3160, x=78.0300, street_count=2)
    nx_g.add_node(20, y=30.3170, x=78.0310, street_count=2)
    nx_g.add_edge(10, 20, key=0, length=145.0, oneway=True, highway="primary", name="Canal Rd")

    rg = build_road_graph_from_networkx(nx_g)
    assert rg.node_count == 2
    assert rg.edge_count == 1
    edge = rg.neighbors(10)[0]
    assert edge.length_m == 145.0
    assert edge.oneway is True
    assert edge.highway == "primary"
    assert edge.name == "Canal Rd"
