"""Runnable synthetic road-graph demonstration comparing road_astar and road_dijkstra."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.algorithms.road_astar import road_astar_search  # noqa: E402
from app.algorithms.road_cost_model import (  # noqa: E402
    ROAD_HAZARD_SEVERITY_SCORES,
    RouteStrategy,
    build_road_routing_config,
)
from app.algorithms.road_dijkstra import road_dijkstra_search  # noqa: E402
from app.road_network.graph_utils import (  # noqa: E402
    RoadGraph,
    compute_edge_hazard_risks,
    find_blocked_edge_ids,
    haversine_distance_m,
)
from app.road_network.road_edge import RoadEdge  # noqa: E402
from app.road_network.road_node import RoadNode  # noqa: E402


def build_synthetic_street_graph() -> RoadGraph:
    """Create a small directed street network with one-way and two-way roads."""
    nodes = [
        RoadNode(1, 30.3160, 78.0300),
        RoadNode(2, 30.3160, 78.0340),
        RoadNode(3, 30.3190, 78.0340),
        RoadNode(4, 30.3130, 78.0320),
        RoadNode(5, 30.3130, 78.0360),
        RoadNode(6, 30.3160, 78.0380),
    ]
    g = RoadGraph(nodes=nodes)
    coords = {n.id: (n.latitude, n.longitude) for n in nodes}

    def add_seg(eid: str, u: int, v: int, oneway: bool = False, name: str = "Street"):
        d = haversine_distance_m(*coords[u], *coords[v])
        g.add_edge(RoadEdge(eid, u, v, d, oneway=oneway, highway="residential", name=name))
        if not oneway:
            g.add_edge(RoadEdge(f"{eid}_rev", v, u, d, oneway=False, highway="residential", name=name))

    add_seg("e12", 1, 2, oneway=True, name="Central Ave (One-Way)")
    add_seg("e26", 2, 6, oneway=False, name="East Blvd")
    add_seg("e14", 1, 4, oneway=False, name="South St")
    add_seg("e45", 4, 5, oneway=False, name="Bypass Rd")
    add_seg("e56", 5, 6, oneway=False, name="Recovery Ln")
    add_seg("e23", 2, 3, oneway=False, name="North Spur")
    add_seg("e36", 3, 6, oneway=False, name="Ridge Rd")
    return g


def main() -> None:
    graph = build_synthetic_street_graph()
    blocked = find_blocked_edge_ids(graph, [(30.3160, 78.0360, 60.0)])  # blocks e26
    risks = compute_edge_hazard_risks(
        graph, [(30.3130, 78.0340, 120.0, ROAD_HAZARD_SEVERITY_SCORES["High"])]
    )

    print("=== Phase 9: Synthetic Road-Network A* vs Dijkstra Demo ===")
    print(f"Nodes: {graph.node_count} | Directed Edges: {graph.edge_count}")
    print(f"Blocked Edges: {sorted(blocked)} | Hazard-Affected Edges: {risks}\n")

    for strategy in (RouteStrategy.SHORTEST, RouteStrategy.BALANCED, RouteStrategy.SAFEST):
        cfg = build_road_routing_config(
            strategy=strategy,
            blocked_edge_ids=blocked,
            edge_risk_scores=risks,
        )
        a_res = road_astar_search(graph, 1, 6, cfg)
        d_res = road_dijkstra_search(graph, 1, 6, cfg)
        print(f"--- Strategy: {strategy.value.upper()} ---")
        print(
            f"A*       -> Nodes: {a_res.node_ids}, Dist: {a_res.distance_m}m, "
            f"RiskCost: {a_res.risk_cost}, Total: {a_res.total_cost}, Explored: {a_res.explored_nodes}"
        )
        print(
            f"Dijkstra -> Nodes: {d_res.node_ids}, Dist: {d_res.distance_m}m, "
            f"RiskCost: {d_res.risk_cost}, Total: {d_res.total_cost}, Explored: {d_res.explored_nodes}"
        )


if __name__ == "__main__":
    main()
