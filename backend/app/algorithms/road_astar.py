"""Manual A* search algorithm over directed OpenStreetMap road networks."""

from __future__ import annotations

import heapq
import time
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

from app.algorithms.road_cost_model import RoadRoutingConfig, compute_road_edge_cost
from app.road_network.graph_utils import (
    RoadGraph,
    haversine_distance_m,
    reconstruct_road_geometry,
)


@dataclass
class RoadRouteResult:
    """Structured result returned by road_astar_search and road_dijkstra_search."""

    success: bool
    algorithm: str
    strategy: str
    node_ids: List[int] = field(default_factory=list)
    edge_ids: List[str] = field(default_factory=list)
    geometry: List[List[float]] = field(default_factory=list)
    distance_m: float = 0.0
    risk_cost: float = 0.0
    total_risk_score: float = 0.0
    total_cost: float = 0.0
    explored_nodes: int = 0
    expanded_nodes: int = 0
    execution_time_ms: float = 0.0
    message: str = ""


def _reconstruct_node_and_edge_path(
    came_from_node: Dict[int, int],
    came_from_edge: Dict[int, str],
    goal_node_id: int,
) -> Tuple[List[int], List[str]]:
    nodes = [goal_node_id]
    edges: List[str] = []
    curr = goal_node_id
    while curr in came_from_node:
        edges.append(came_from_edge[curr])
        curr = came_from_node[curr]
        nodes.append(curr)
    nodes.reverse()
    edges.reverse()
    return nodes, edges


def road_astar_search(
    graph: RoadGraph,
    start_node_id: int,
    goal_node_id: int,
    config: RoadRoutingConfig | None = None,
) -> RoadRouteResult:
    """Find an optimal directed road-network path using A* and straight-line heuristic."""
    cfg = config or RoadRoutingConfig()
    if graph.node_count == 0:
        raise ValueError("Cannot route on an empty road graph.")
    if start_node_id not in graph.nodes:
        raise ValueError(f"Start node {start_node_id} not found in road graph.")
    if goal_node_id not in graph.nodes:
        raise ValueError(f"Goal node {goal_node_id} not found in road graph.")

    t0 = time.perf_counter()
    goal_node = graph.nodes[goal_node_id]

    if start_node_id == goal_node_id:
        start_node = graph.nodes[start_node_id]
        return RoadRouteResult(
            success=True,
            algorithm="road_astar",
            strategy=cfg.strategy.value,
            node_ids=[start_node_id],
            edge_ids=[],
            geometry=[[round(start_node.latitude, 6), round(start_node.longitude, 6)]],
            explored_nodes=1,
            expanded_nodes=0,
            execution_time_ms=round((time.perf_counter() - t0) * 1000.0, 4),
            message="Start node equals destination node.",
        )

    def heuristic_m(node_id: int) -> float:
        n = graph.nodes[node_id]
        return haversine_distance_m(
            n.latitude, n.longitude, goal_node.latitude, goal_node.longitude
        )

    open_heap: List[Tuple[float, int, int]] = []
    counter = 0
    heapq.heappush(open_heap, (heuristic_m(start_node_id), counter, start_node_id))

    came_from_node: Dict[int, int] = {}
    came_from_edge: Dict[int, str] = {}
    g_scores: Dict[int, float] = {start_node_id: 0.0}
    dist_scores: Dict[int, float] = {start_node_id: 0.0}
    risk_cost_scores: Dict[int, float] = {start_node_id: 0.0}
    raw_risk_scores: Dict[int, float] = {start_node_id: 0.0}
    closed_set: Set[int] = set()
    discovered_set: Set[int] = {start_node_id}
    expanded_count = 0

    while open_heap:
        _, _, current = heapq.heappop(open_heap)
        if current in closed_set:
            continue

        if current == goal_node_id:
            node_ids, edge_ids = _reconstruct_node_and_edge_path(
                came_from_node, came_from_edge, current
            )
            geometry = reconstruct_road_geometry(graph, edge_ids)
            return RoadRouteResult(
                success=True,
                algorithm="road_astar",
                strategy=cfg.strategy.value,
                node_ids=node_ids,
                edge_ids=edge_ids,
                geometry=geometry,
                distance_m=round(dist_scores[current], 4),
                risk_cost=round(risk_cost_scores[current], 4),
                total_risk_score=round(raw_risk_scores[current], 4),
                total_cost=round(g_scores[current], 4),
                explored_nodes=len(discovered_set),
                expanded_nodes=expanded_count,
                execution_time_ms=round((time.perf_counter() - t0) * 1000.0, 4),
                message="Optimal road-network route found.",
            )

        closed_set.add(current)
        expanded_count += 1

        for edge in graph.neighbors(current):
            if edge.v in closed_set:
                continue

            cost_parts = compute_road_edge_cost(edge, cfg)
            if cost_parts is None:
                continue

            edge_dist_m, edge_risk_penalty, edge_raw_risk = cost_parts
            tentative_g = g_scores[current] + edge_dist_m + edge_risk_penalty

            if tentative_g < g_scores.get(edge.v, float("inf")):
                came_from_node[edge.v] = current
                came_from_edge[edge.v] = edge.edge_id
                g_scores[edge.v] = tentative_g
                dist_scores[edge.v] = dist_scores[current] + edge_dist_m
                risk_cost_scores[edge.v] = risk_cost_scores[current] + edge_risk_penalty
                raw_risk_scores[edge.v] = raw_risk_scores[current] + edge_raw_risk

                counter += 1
                heapq.heappush(
                    open_heap, (tentative_g + heuristic_m(edge.v), counter, edge.v)
                )
                discovered_set.add(edge.v)

    return RoadRouteResult(
        success=False,
        algorithm="road_astar",
        strategy=cfg.strategy.value,
        explored_nodes=len(discovered_set),
        expanded_nodes=expanded_count,
        execution_time_ms=round((time.perf_counter() - t0) * 1000.0, 4),
        message="No road-network route found: destination is unreachable.",
    )
