"""Independent Dijkstra's algorithm over directed OpenStreetMap road networks."""

from __future__ import annotations

import heapq
import time
from typing import Dict, List, Set, Tuple

from app.algorithms.road_astar import RoadRouteResult, _reconstruct_node_and_edge_path
from app.algorithms.road_cost_model import RoadRoutingConfig, compute_road_edge_cost
from app.road_network.graph_utils import RoadGraph, reconstruct_road_geometry


def road_dijkstra_search(
    graph: RoadGraph,
    start_node_id: int,
    goal_node_id: int,
    config: RoadRoutingConfig | None = None,
) -> RoadRouteResult:
    """Find an optimal directed road-network path using Dijkstra (no heuristic)."""
    cfg = config or RoadRoutingConfig()
    if graph.node_count == 0:
        raise ValueError("Cannot route on an empty road graph.")
    if start_node_id not in graph.nodes:
        raise ValueError(f"Start node {start_node_id} not found in road graph.")
    if goal_node_id not in graph.nodes:
        raise ValueError(f"Goal node {goal_node_id} not found in road graph.")

    t0 = time.perf_counter()

    if start_node_id == goal_node_id:
        start_node = graph.nodes[start_node_id]
        return RoadRouteResult(
            success=True,
            algorithm="road_dijkstra",
            strategy=cfg.strategy.value,
            node_ids=[start_node_id],
            edge_ids=[],
            geometry=[[round(start_node.latitude, 6), round(start_node.longitude, 6)]],
            explored_nodes=1,
            expanded_nodes=0,
            execution_time_ms=round((time.perf_counter() - t0) * 1000.0, 4),
            message="Start node equals destination node.",
        )

    pq: List[Tuple[float, int, int]] = []
    counter = 0
    heapq.heappush(pq, (0.0, counter, start_node_id))

    came_from_node: Dict[int, int] = {}
    came_from_edge: Dict[int, str] = {}
    dist_costs: Dict[int, float] = {start_node_id: 0.0}
    phys_dist: Dict[int, float] = {start_node_id: 0.0}
    risk_costs: Dict[int, float] = {start_node_id: 0.0}
    raw_risks: Dict[int, float] = {start_node_id: 0.0}
    visited: Set[int] = set()
    discovered_set: Set[int] = {start_node_id}
    expanded_count = 0

    while pq:
        current_cost, _, current = heapq.heappop(pq)
        if current in visited:
            continue

        if current == goal_node_id:
            node_ids, edge_ids = _reconstruct_node_and_edge_path(
                came_from_node, came_from_edge, current
            )
            geometry = reconstruct_road_geometry(graph, edge_ids)
            return RoadRouteResult(
                success=True,
                algorithm="road_dijkstra",
                strategy=cfg.strategy.value,
                node_ids=node_ids,
                edge_ids=edge_ids,
                geometry=geometry,
                distance_m=round(phys_dist[current], 4),
                risk_cost=round(risk_costs[current], 4),
                total_risk_score=round(raw_risks[current], 4),
                total_cost=round(current_cost, 4),
                explored_nodes=len(discovered_set),
                expanded_nodes=expanded_count,
                execution_time_ms=round((time.perf_counter() - t0) * 1000.0, 4),
                message="Optimal road-network route found.",
            )

        visited.add(current)
        expanded_count += 1

        for edge in graph.neighbors(current):
            if edge.v in visited:
                continue

            cost_parts = compute_road_edge_cost(edge, cfg)
            if cost_parts is None:
                continue

            edge_dist_m, edge_risk_penalty, edge_raw_risk = cost_parts
            tentative_cost = current_cost + edge_dist_m + edge_risk_penalty

            if tentative_cost < dist_costs.get(edge.v, float("inf")):
                came_from_node[edge.v] = current
                came_from_edge[edge.v] = edge.edge_id
                dist_costs[edge.v] = tentative_cost
                phys_dist[edge.v] = phys_dist[current] + edge_dist_m
                risk_costs[edge.v] = risk_costs[current] + edge_risk_penalty
                raw_risks[edge.v] = raw_risks[current] + edge_raw_risk

                counter += 1
                heapq.heappush(pq, (tentative_cost, counter, edge.v))
                discovered_set.add(edge.v)

    return RoadRouteResult(
        success=False,
        algorithm="road_dijkstra",
        strategy=cfg.strategy.value,
        explored_nodes=len(discovered_set),
        expanded_nodes=expanded_count,
        execution_time_ms=round((time.perf_counter() - t0) * 1000.0, 4),
        message="No road-network route found: destination is unreachable.",
    )
