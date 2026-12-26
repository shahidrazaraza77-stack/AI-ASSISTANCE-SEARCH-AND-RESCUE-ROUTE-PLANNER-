"""FastAPI router for OpenStreetMap road-network download, status, and routing."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.road_network.graph_manager import RoadGraphManager
from app.schemas.road_route import (
    RoadNetworkDownloadRequest,
    RoadNetworkStatusResponse,
    RoadRerouteRequest,
    RoadRerouteResponse,
    RoadRouteCompareResponse,
    RoadRouteRequest,
    RoadRouteResponse,
)
from app.services.resource_service import ensure_mission_exists, save_road_route_record
from app.services.road_routing_service import (
    compare_road_routes,
    get_road_network_status,
    plan_road_route,
    prepare_road_network,
    reroute_road_route,
    road_graph_manager,
)

router = APIRouter(prefix="/api/road-network", tags=["Road Network (OSM)"])


def get_road_graph_manager() -> RoadGraphManager:
    """Dependency returning the active RoadGraphManager instance."""
    return road_graph_manager


def _require_loaded_graph(
    manager: RoadGraphManager,
    start_lat: float,
    start_lng: float,
    goal_lat: float,
    goal_lng: float,
):
    entry = manager.active_entry
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No OpenStreetMap road network is loaded. Download a road network first.",
        )
    start_covered = manager.covers_point(start_lat, start_lng)
    goal_covered = manager.covers_point(goal_lat, goal_lng)
    if not start_covered and not goal_covered:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Both start and destination coordinates are outside the loaded road network bounds. "
                "Download a road network covering both endpoints."
            ),
        )
    if not start_covered:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Start point is outside the loaded road network coverage. "
                "Download a road network covering both endpoints."
            ),
        )
    if not goal_covered:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Destination is outside the loaded road network coverage. "
                "Download a road network covering both endpoints."
            ),
        )
    return entry.graph


@router.post("/download", response_model=RoadNetworkStatusResponse)
def download_road_network_endpoint(
    request: RoadNetworkDownloadRequest,
    manager: RoadGraphManager = Depends(get_road_graph_manager),
) -> RoadNetworkStatusResponse:
    """Download and cache an OpenStreetMap road network for a bounded area."""
    try:
        return prepare_road_network(manager, request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/status", response_model=RoadNetworkStatusResponse)
def road_network_status_endpoint(
    min_lat: Optional[float] = Query(default=None, ge=-90.0, le=90.0),
    max_lat: Optional[float] = Query(default=None, ge=-90.0, le=90.0),
    min_lng: Optional[float] = Query(default=None, ge=-180.0, le=180.0),
    max_lng: Optional[float] = Query(default=None, ge=-180.0, le=180.0),
    manager: RoadGraphManager = Depends(get_road_graph_manager),
) -> RoadNetworkStatusResponse:
    """Return loaded/cached road network metadata and optional area coverage."""
    return get_road_network_status(manager, min_lat, max_lat, min_lng, max_lng)


@router.post("/plan", response_model=RoadRouteResponse)
def plan_road_route_endpoint(
    request: RoadRouteRequest,
    db: Session = Depends(get_db),
    manager: RoadGraphManager = Depends(get_road_graph_manager),
) -> RoadRouteResponse:
    """Calculate a real street-following route using road_astar or road_dijkstra."""
    graph = _require_loaded_graph(
        manager, request.start_lat, request.start_lng, request.goal_lat, request.goal_lng
    )
    if request.persist and request.mission_id is not None:
        ensure_mission_exists(db, request.mission_id)

    try:
        response = plan_road_route(graph, request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not response.success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": response.message,
                "algorithm": response.algorithm,
                "explored_nodes": response.explored_nodes,
            },
        )

    if not response.geometry:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Road route succeeded but returned empty geometry.",
        )

    if request.persist:
        saved = save_road_route_record(db, response, mission_id=request.mission_id)
        response.route_record_id = saved.id

    return response


@router.post("/compare", response_model=RoadRouteCompareResponse)
def compare_road_routes_endpoint(
    request: RoadRouteRequest,
    manager: RoadGraphManager = Depends(get_road_graph_manager),
) -> RoadRouteCompareResponse:
    """Compare road_astar and road_dijkstra on identical graph and cost model."""
    graph = _require_loaded_graph(
        manager, request.start_lat, request.start_lng, request.goal_lat, request.goal_lng
    )
    try:
        comp = compare_road_routes(graph, request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not comp.astar.success and not comp.dijkstra.success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": comp.astar.message},
        )
    return comp


@router.post("/reroute", response_model=RoadRerouteResponse)
def reroute_road_endpoint(
    request: RoadRerouteRequest,
    db: Session = Depends(get_db),
    manager: RoadGraphManager = Depends(get_road_graph_manager),
) -> RoadRerouteResponse:
    """Recalculate a road-network route after obstacle or hazard updates."""
    graph = _require_loaded_graph(
        manager, request.start_lat, request.start_lng, request.goal_lat, request.goal_lng
    )
    if request.persist and request.mission_id is not None:
        ensure_mission_exists(db, request.mission_id)

    try:
        res = reroute_road_route(graph, request)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if not res.rerouted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": res.updated_route.message,
                "invalidation_reasons": res.invalidation_reasons,
            },
        )

    if request.persist:
        saved = save_road_route_record(
            db, res.updated_route, mission_id=request.mission_id
        )
        res.updated_route.route_record_id = saved.id

    return res
