"""Common routing validation service across India PBF, OSMnx, and Grid engines."""

from __future__ import annotations

from typing import Dict, Optional, Tuple

from app.road_network.graph_manager import RoadGraphManager
from app.road_network.graph_utils import (
    RoadGraph,
    compute_graph_bounds,
    find_nearest_node,
    has_directed_path,
    haversine_distance_m,
    validate_lat_lng,
)
from app.road_network.india_region_manager import IndiaRegionManager
from app.schemas.road_route import RouteValidationRequest, RouteValidationResponse


def _bounds_dict(bounds: Optional[Tuple[float, float, float, float]]) -> Optional[Dict[str, float]]:
    if bounds is None:
        return None
    return {
        "min_lat": round(bounds[0], 6),
        "max_lat": round(bounds[1], 6),
        "min_lng": round(bounds[2], 6),
        "max_lng": round(bounds[3], 6),
    }


def _point_in_bounds(lat: float, lng: float, bounds: Tuple[float, float, float, float]) -> bool:
    min_lat, max_lat, min_lng, max_lng = bounds
    return min_lat <= lat <= max_lat and min_lng <= lng <= max_lng


def _validate_road_graph(
    routing_engine: str,
    graph: RoadGraph,
    bounds: Optional[Tuple[float, float, float, float]],
    req: RouteValidationRequest,
    region_id: Optional[str] = None,
) -> RouteValidationResponse:
    actual_bounds = bounds or compute_graph_bounds(graph)
    if graph.node_count == 0 or actual_bounds is None:
        return RouteValidationResponse(
            routing_engine=routing_engine,
            start_coordinates=[req.start_lat, req.start_lng],
            destination_coordinates=[req.goal_lat, req.goal_lng],
            graph_loaded=False,
            coverage_valid=False,
            start_covered=False,
            destination_covered=False,
            connected=False,
            route_available=False,
            node_count=0,
            edge_count=0,
            region_id=region_id,
            error_code="NO_GRAPH_LOADED",
            error_message="Loaded road graph contains zero nodes.",
        )

    start_in_bbox = _point_in_bounds(req.start_lat, req.start_lng, actual_bounds)
    goal_in_bbox = _point_in_bounds(req.goal_lat, req.goal_lng, actual_bounds)

    # Always compute actual nearest node distance even if outside bbox for accurate diagnostics
    start_node: Optional[int] = None
    start_snap_m: Optional[float] = None
    try:
        start_node, start_snap_m = find_nearest_node(
            graph, req.start_lat, req.start_lng, max_snap_distance_m=1_000_000.0
        )
    except ValueError:
        pass

    goal_node: Optional[int] = None
    goal_snap_m: Optional[float] = None
    try:
        goal_node, goal_snap_m = find_nearest_node(
            graph, req.goal_lat, req.goal_lng, max_snap_distance_m=1_000_000.0
        )
    except ValueError:
        pass

    start_snap_ok = start_snap_m is not None and start_snap_m <= req.max_snap_distance_m
    goal_snap_ok = goal_snap_m is not None and goal_snap_m <= req.max_snap_distance_m

    start_covered = start_in_bbox and start_snap_ok
    goal_covered = goal_in_bbox and goal_snap_ok
    coverage_valid = start_covered and goal_covered

    if not start_in_bbox and not goal_in_bbox:
        return RouteValidationResponse(
            routing_engine=routing_engine,
            start_coordinates=[req.start_lat, req.start_lng],
            destination_coordinates=[req.goal_lat, req.goal_lng],
            graph_loaded=True,
            coverage_valid=False,
            start_covered=False,
            destination_covered=False,
            start_snap_distance_m=start_snap_m,
            destination_snap_distance_m=goal_snap_m,
            start_snapped_node=start_node,
            destination_snapped_node=goal_node,
            connected=False,
            route_available=False,
            node_count=graph.node_count,
            edge_count=graph.edge_count,
            graph_bounds=_bounds_dict(actual_bounds),
            region_id=region_id,
            error_code="BOTH_OUT_OF_COVERAGE",
            error_message=(
                "Both start and destination coordinates are outside the loaded road network bounds. "
                "Download or extract a region covering both endpoints."
            ),
        )

    if not start_in_bbox:
        return RouteValidationResponse(
            routing_engine=routing_engine,
            start_coordinates=[req.start_lat, req.start_lng],
            destination_coordinates=[req.goal_lat, req.goal_lng],
            graph_loaded=True,
            coverage_valid=False,
            start_covered=False,
            destination_covered=goal_covered,
            start_snap_distance_m=start_snap_m,
            destination_snap_distance_m=goal_snap_m,
            start_snapped_node=start_node,
            destination_snapped_node=goal_node,
            connected=False,
            route_available=False,
            node_count=graph.node_count,
            edge_count=graph.edge_count,
            graph_bounds=_bounds_dict(actual_bounds),
            region_id=region_id,
            error_code="START_OUT_OF_COVERAGE",
            error_message=(
                "Start point is outside the loaded road network coverage. "
                "Download or extract a region covering both endpoints."
            ),
        )

    if not goal_in_bbox:
        return RouteValidationResponse(
            routing_engine=routing_engine,
            start_coordinates=[req.start_lat, req.start_lng],
            destination_coordinates=[req.goal_lat, req.goal_lng],
            graph_loaded=True,
            coverage_valid=False,
            start_covered=start_covered,
            destination_covered=False,
            start_snap_distance_m=start_snap_m,
            destination_snap_distance_m=goal_snap_m,
            start_snapped_node=start_node,
            destination_snapped_node=goal_node,
            connected=False,
            route_available=False,
            node_count=graph.node_count,
            edge_count=graph.edge_count,
            graph_bounds=_bounds_dict(actual_bounds),
            region_id=region_id,
            error_code="DESTINATION_OUT_OF_COVERAGE",
            error_message=(
                "Destination is outside the loaded road network coverage. "
                "Download or extract a region covering both endpoints."
            ),
        )

    if not start_snap_ok:
        return RouteValidationResponse(
            routing_engine=routing_engine,
            start_coordinates=[req.start_lat, req.start_lng],
            destination_coordinates=[req.goal_lat, req.goal_lng],
            graph_loaded=True,
            coverage_valid=False,
            start_covered=False,
            destination_covered=goal_covered,
            start_snap_distance_m=start_snap_m,
            destination_snap_distance_m=goal_snap_m,
            start_snapped_node=start_node,
            destination_snapped_node=goal_node,
            connected=False,
            route_available=False,
            node_count=graph.node_count,
            edge_count=graph.edge_count,
            graph_bounds=_bounds_dict(actual_bounds),
            region_id=region_id,
            error_code="START_SNAP_EXCEEDED",
            error_message=(
                f"Start point is {start_snap_m:.1f}m from the nearest road node, "
                f"exceeding max_snap_distance_m={req.max_snap_distance_m:.1f}m."
            ),
        )

    if not goal_snap_ok:
        return RouteValidationResponse(
            routing_engine=routing_engine,
            start_coordinates=[req.start_lat, req.start_lng],
            destination_coordinates=[req.goal_lat, req.goal_lng],
            graph_loaded=True,
            coverage_valid=False,
            start_covered=start_covered,
            destination_covered=False,
            start_snap_distance_m=start_snap_m,
            destination_snap_distance_m=goal_snap_m,
            start_snapped_node=start_node,
            destination_snapped_node=goal_node,
            connected=False,
            route_available=False,
            node_count=graph.node_count,
            edge_count=graph.edge_count,
            graph_bounds=_bounds_dict(actual_bounds),
            region_id=region_id,
            error_code="DESTINATION_SNAP_EXCEEDED",
            error_message=(
                f"Destination is {goal_snap_m:.1f}m from the nearest road node, "
                f"exceeding max_snap_distance_m={req.max_snap_distance_m:.1f}m."
            ),
        )

    connected = (
        start_node is not None
        and goal_node is not None
        and has_directed_path(graph, start_node, goal_node)
    )
    if not connected:
        return RouteValidationResponse(
            routing_engine=routing_engine,
            start_coordinates=[req.start_lat, req.start_lng],
            destination_coordinates=[req.goal_lat, req.goal_lng],
            graph_loaded=True,
            coverage_valid=True,
            start_covered=True,
            destination_covered=True,
            start_snap_distance_m=start_snap_m,
            destination_snap_distance_m=goal_snap_m,
            start_snapped_node=start_node,
            destination_snapped_node=goal_node,
            connected=False,
            route_available=False,
            node_count=graph.node_count,
            edge_count=graph.edge_count,
            graph_bounds=_bounds_dict(actual_bounds),
            region_id=region_id,
            error_code="DISCONNECTED_GRAPH",
            error_message=(
                "Both endpoints are covered, but no directed drivable path exists between the snapped road nodes."
            ),
        )

    return RouteValidationResponse(
        routing_engine=routing_engine,
        start_coordinates=[req.start_lat, req.start_lng],
        destination_coordinates=[req.goal_lat, req.goal_lng],
        graph_loaded=True,
        coverage_valid=True,
        start_covered=True,
        destination_covered=True,
        start_snap_distance_m=start_snap_m,
        destination_snap_distance_m=goal_snap_m,
        start_snapped_node=start_node,
        destination_snapped_node=goal_node,
        connected=True,
        route_available=True,
        node_count=graph.node_count,
        edge_count=graph.edge_count,
        graph_bounds=_bounds_dict(actual_bounds),
        region_id=region_id,
        error_code="OK",
        error_message="Both endpoints are covered, snapped, and connected on the road network.",
    )


def validate_routing_coverage(
    req: RouteValidationRequest,
    road_manager: RoadGraphManager,
    india_manager: IndiaRegionManager,
) -> RouteValidationResponse:
    """Validate coordinate ordering, coverage, snapping, and connectivity for any engine."""
    try:
        validate_lat_lng(req.start_lat, req.start_lng)
        validate_lat_lng(req.goal_lat, req.goal_lng)
    except ValueError as exc:
        return RouteValidationResponse(
            routing_engine=req.routing_engine,
            start_coordinates=[req.start_lat, req.start_lng],
            destination_coordinates=[req.goal_lat, req.goal_lng],
            graph_loaded=False,
            coverage_valid=False,
            start_covered=False,
            destination_covered=False,
            connected=False,
            route_available=False,
            error_code="INVALID_COORDINATES",
            error_message=str(exc),
        )

    if req.routing_engine == "road":
        entry = road_manager.active_entry
        if entry is None:
            return RouteValidationResponse(
                routing_engine="road",
                start_coordinates=[req.start_lat, req.start_lng],
                destination_coordinates=[req.goal_lat, req.goal_lng],
                graph_loaded=False,
                coverage_valid=False,
                start_covered=False,
                destination_covered=False,
                connected=False,
                route_available=False,
                error_code="NO_GRAPH_LOADED",
                error_message="No OSMnx road network is loaded. Download a road network covering both endpoints.",
            )
        return _validate_road_graph("road", entry.graph, entry.bounds, req)

    if req.routing_engine == "india":
        if req.region_id:
            try:
                graph = india_manager.load_region(req.region_id)
            except FileNotFoundError:
                return RouteValidationResponse(
                    routing_engine="india",
                    start_coordinates=[req.start_lat, req.start_lng],
                    destination_coordinates=[req.goal_lat, req.goal_lng],
                    graph_loaded=False,
                    coverage_valid=False,
                    start_covered=False,
                    destination_covered=False,
                    connected=False,
                    route_available=False,
                    region_id=req.region_id,
                    error_code="NO_GRAPH_LOADED",
                    error_message=f"India PBF region '{req.region_id}' was not found in cache.",
                )
            meta_bounds = None
            for e in india_manager.list_cached_regions():
                if e.region_id == req.region_id:
                    meta_bounds = e.bounds
                    break
            return _validate_road_graph("india", graph, meta_bounds, req, region_id=req.region_id)

        covering = india_manager.find_covering_region(
            req.start_lat, req.start_lng, req.goal_lat, req.goal_lng
        )
        if covering is not None and covering.graph is not None:
            return _validate_road_graph(
                "india", covering.graph, covering.bounds, req, region_id=covering.region_id
            )

        return RouteValidationResponse(
            routing_engine="india",
            start_coordinates=[req.start_lat, req.start_lng],
            destination_coordinates=[req.goal_lat, req.goal_lng],
            graph_loaded=False,
            coverage_valid=False,
            start_covered=False,
            destination_covered=False,
            connected=False,
            route_available=False,
            error_code="NO_COVERING_REGION",
            error_message=(
                f"No cached India PBF regional graph covers both endpoints "
                f"({req.start_lat:.5f}, {req.start_lng:.5f}) -> ({req.goal_lat:.5f}, {req.goal_lng:.5f}). "
                "Extracting a covering region from india-latest.osm.pbf is required."
            ),
        )

    # Legacy Grid Approximation: always dynamically covers both endpoints (independent of OSM/PBF)
    pad = 0.008
    bounds = (
        round(max(-90.0, min(req.start_lat, req.goal_lat) - pad), 5),
        round(min(90.0, max(req.start_lat, req.goal_lat) + pad), 5),
        round(max(-180.0, min(req.start_lng, req.goal_lng) - pad), 5),
        round(min(180.0, max(req.start_lng, req.goal_lng) + pad), 5),
    )
    span_m = haversine_distance_m(req.start_lat, req.start_lng, req.goal_lat, req.goal_lng)
    return RouteValidationResponse(
        routing_engine="grid",
        start_coordinates=[req.start_lat, req.start_lng],
        destination_coordinates=[req.goal_lat, req.goal_lng],
        graph_loaded=True,
        coverage_valid=True,
        start_covered=True,
        destination_covered=True,
        start_snap_distance_m=round(span_m / max(1, req.grid_size), 2),
        destination_snap_distance_m=round(span_m / max(1, req.grid_size), 2),
        connected=True,
        route_available=True,
        node_count=req.grid_size * req.grid_size,
        edge_count=0,
        graph_bounds=_bounds_dict(bounds),
        error_code="OK",
        error_message="Grid approximation dynamically covers both endpoints (no road snap limit).",
    )
