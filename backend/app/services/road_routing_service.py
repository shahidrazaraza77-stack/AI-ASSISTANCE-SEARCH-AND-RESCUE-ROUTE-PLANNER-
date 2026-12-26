"""Service layer for OpenStreetMap road-network management and routing."""

from __future__ import annotations

import math
from typing import List, Optional

from app.algorithms.road_astar import RoadRouteResult, road_astar_search
from app.algorithms.road_cost_model import (
    ROAD_HAZARD_SEVERITY_SCORES,
    build_road_routing_config,
)
from app.algorithms.road_dijkstra import road_dijkstra_search
from app.road_network.graph_manager import RoadGraphManager
from app.road_network.graph_utils import (
    RoadGraph,
    compute_edge_hazard_risks,
    find_blocked_edge_ids,
    find_nearest_node,
)
from app.schemas.road_route import (
    RoadNetworkDownloadRequest,
    RoadNetworkStatusResponse,
    RoadRerouteRequest,
    RoadRerouteResponse,
    RoadRouteCompareResponse,
    RoadRouteRequest,
    RoadRouteResponse,
)

# Singleton manager shared across road-network API requests
road_graph_manager = RoadGraphManager()


def prepare_road_network(
    manager: RoadGraphManager,
    request: RoadNetworkDownloadRequest,
) -> RoadNetworkStatusResponse:
    """Download or load cached OSM road network for the requested bounding box."""
    assert request.min_lat is not None and request.max_lat is not None
    assert request.min_lng is not None and request.max_lng is not None

    graph = manager.get_or_download_graph(
        min_lat=request.min_lat,
        max_lat=request.max_lat,
        min_lng=request.min_lng,
        max_lng=request.max_lng,
        network_type=request.network_type,
        force_refresh=request.force_refresh,
    )
    entry = manager.active_entry
    return RoadNetworkStatusResponse(
        loaded=True,
        cached=bool(entry and entry.cache_path.exists()),
        cache_path=str(entry.cache_path) if entry else None,
        node_count=graph.node_count,
        edge_count=graph.edge_count,
        bounds={
            "min_lat": request.min_lat,
            "max_lat": request.max_lat,
            "min_lng": request.min_lng,
            "max_lng": request.max_lng,
        },
        network_type=request.network_type,
        downloaded_at=entry.downloaded_at if entry else None,
        covers_area=True,
        message="OpenStreetMap road network ready.",
    )


def get_road_network_status(
    manager: RoadGraphManager,
    min_lat: Optional[float] = None,
    max_lat: Optional[float] = None,
    min_lng: Optional[float] = None,
    max_lng: Optional[float] = None,
) -> RoadNetworkStatusResponse:
    """Return status of the active RoadGraph and whether it covers an optional area."""
    entry = manager.active_entry
    if entry is None:
        return RoadNetworkStatusResponse(
            loaded=False,
            cached=False,
            covers_area=False if min_lat is not None else None,
            message="No OpenStreetMap road network is currently loaded.",
        )

    covers: Optional[bool] = None
    if all(v is not None for v in (min_lat, max_lat, min_lng, max_lng)):
        covers = manager.covers_bounds(min_lat, max_lat, min_lng, max_lng)  # type: ignore[arg-type]

    b_min_lat, b_max_lat, b_min_lng, b_max_lng = entry.bounds
    return RoadNetworkStatusResponse(
        loaded=True,
        cached=entry.cache_path.exists(),
        cache_path=str(entry.cache_path),
        node_count=entry.graph.node_count,
        edge_count=entry.graph.edge_count,
        bounds={
            "min_lat": b_min_lat,
            "max_lat": b_max_lat,
            "min_lng": b_min_lng,
            "max_lng": b_max_lng,
        },
        network_type=entry.network_type,
        downloaded_at=entry.downloaded_at,
        covers_area=covers,
        message="Road network loaded.",
    )


def _to_road_response(
    graph: RoadGraph,
    result: RoadRouteResult,
    request: RoadRouteRequest,
    start_node_id: int,
    goal_node_id: int,
    start_snap_m: float,
    goal_snap_m: float,
) -> RoadRouteResponse:
    s_node = graph.nodes[start_node_id]
    g_node = graph.nodes[goal_node_id]

    warnings: List[str] = []
    if start_snap_m > 100.0:
        warnings.append(
            f"Start coordinate snapped {start_snap_m:.1f}m to nearest road node."
        )
    if goal_snap_m > 100.0:
        warnings.append(
            f"Destination coordinate snapped {goal_snap_m:.1f}m to nearest road node."
        )

    return RoadRouteResponse(
        success=result.success,
        algorithm=result.algorithm,
        strategy=result.strategy,
        original_start=[request.start_lat, request.start_lng],
        original_goal=[request.goal_lat, request.goal_lng],
        snapped_start=[round(s_node.latitude, 6), round(s_node.longitude, 6)],
        snapped_goal=[round(g_node.latitude, 6), round(g_node.longitude, 6)],
        start_node_id=start_node_id,
        goal_node_id=goal_node_id,
        start_snap_distance_m=start_snap_m,
        goal_snap_distance_m=goal_snap_m,
        node_ids=result.node_ids,
        edge_ids=result.edge_ids,
        geometry=result.geometry,
        distance_m=result.distance_m,
        movement_cost=result.distance_m,
        risk_cost=result.risk_cost,
        total_risk_score=result.total_risk_score,
        total_cost=result.total_cost,
        steps=len(result.edge_ids),
        explored_nodes=result.explored_nodes,
        expanded_nodes=result.expanded_nodes,
        execution_time_ms=result.execution_time_ms,
        warnings=warnings,
        message=result.message,
    )


def _build_config_for_request(graph: RoadGraph, request: RoadRouteRequest):
    blocked_ids = find_blocked_edge_ids(
        graph,
        [(o.latitude, o.longitude, o.radius_m) for o in request.obstacles],
    )
    edge_risks = compute_edge_hazard_risks(
        graph,
        [
            (
                h.latitude,
                h.longitude,
                h.radius_m,
                ROAD_HAZARD_SEVERITY_SCORES[h.severity],
            )
            for h in request.hazards
        ],
    )
    return build_road_routing_config(
        strategy=request.strategy,
        risk_weight=request.risk_weight,
        allow_hazards=request.allow_hazards,
        blocked_edge_ids=blocked_ids,
        edge_risk_scores=edge_risks,
    )


def plan_road_route(
    graph: RoadGraph,
    request: RoadRouteRequest,
) -> RoadRouteResponse:
    """Snap coordinates to RoadGraph and execute road_astar or road_dijkstra."""
    start_id, start_snap = find_nearest_node(
        graph, request.start_lat, request.start_lng, request.max_snap_distance_m
    )
    goal_id, goal_snap = find_nearest_node(
        graph, request.goal_lat, request.goal_lng, request.max_snap_distance_m
    )
    cfg = _build_config_for_request(graph, request)
    search_fn = (
        road_astar_search if request.algorithm == "astar" else road_dijkstra_search
    )
    res = search_fn(graph, start_id, goal_id, cfg)
    return _to_road_response(
        graph, res, request, start_id, goal_id, start_snap, goal_snap
    )


def compare_road_routes(
    graph: RoadGraph,
    request: RoadRouteRequest,
) -> RoadRouteCompareResponse:
    """Compare road_astar and road_dijkstra on identical graph and cost config."""
    start_id, start_snap = find_nearest_node(
        graph, request.start_lat, request.start_lng, request.max_snap_distance_m
    )
    goal_id, goal_snap = find_nearest_node(
        graph, request.goal_lat, request.goal_lng, request.max_snap_distance_m
    )
    cfg = _build_config_for_request(graph, request)

    a_res = road_astar_search(graph, start_id, goal_id, cfg)
    d_res = road_dijkstra_search(graph, start_id, goal_id, cfg)

    costs_match = (
        math.isclose(a_res.total_cost, d_res.total_cost, rel_tol=1e-6, abs_tol=1e-6)
        if (a_res.success and d_res.success)
        else (a_res.success == d_res.success)
    )

    return RoadRouteCompareResponse(
        astar=_to_road_response(
            graph, a_res, request, start_id, goal_id, start_snap, goal_snap
        ),
        dijkstra=_to_road_response(
            graph, d_res, request, start_id, goal_id, start_snap, goal_snap
        ),
        optimal_costs_match=costs_match,
        explored_nodes_diff=d_res.explored_nodes - a_res.explored_nodes,
        expanded_nodes_diff=d_res.expanded_nodes - a_res.expanded_nodes,
        execution_time_diff_ms=round(
            d_res.execution_time_ms - a_res.execution_time_ms, 4
        ),
    )


def reroute_road_route(
    graph: RoadGraph,
    request: RoadRerouteRequest,
) -> RoadRerouteResponse:
    """Check if original_edge_ids remain valid under updated obstacles/hazards and reroute."""
    cfg = _build_config_for_request(graph, request)
    reasons: List[str] = []

    for edge_id in request.original_edge_ids:
        if edge_id in cfg.blocked_edge_ids:
            reasons.append(f"Road edge {edge_id} intersects a blocked obstacle.")
        elif not cfg.allow_hazards and cfg.edge_risk_scores.get(edge_id, 0.0) > 0.0:
            reasons.append(f"Road edge {edge_id} intersects a disallowed hazard zone.")

    updated = plan_road_route(graph, request)
    cost_diff = (
        round(updated.total_cost - request.original_total_cost, 4)
        if request.original_total_cost is not None and updated.success
        else None
    )

    return RoadRerouteResponse(
        rerouted=updated.success,
        original_path_valid=len(reasons) == 0,
        invalidation_reasons=reasons,
        original_edge_ids=request.original_edge_ids,
        updated_route=updated,
        cost_difference=cost_diff,
    )
