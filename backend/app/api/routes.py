"""FastAPI router for route planning, algorithm comparison, and route history."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.india_data import get_india_region_manager
from app.api.road_network import get_road_graph_manager
from app.database.session import get_db
from app.models.resources import RouteRecord
from app.road_network.graph_manager import RoadGraphManager
from app.road_network.india_region_manager import IndiaRegionManager
from app.schemas.resources import RouteRecordResponse
from app.schemas.road_route import RouteValidationRequest, RouteValidationResponse
from app.schemas.route import (
    MultiVictimRequest,
    MultiVictimResponse,
    RouteCompareRequest,
    RouteCompareResponse,
    RoutePlanRequest,
    RoutePlanResponse,
    RouteRerouteRequest,
    RouteRerouteResponse,
    RoutesHealthResponse,
)
from app.services.resource_service import (
    delete_record,
    ensure_mission_exists,
    get_record_or_404,
    list_records,
    save_route_record,
)
from app.services.routing_service import (
    compare_routes,
    plan_multi_victim_route,
    plan_route,
    reroute,
)
from app.services.routing_validation_service import validate_routing_coverage

router = APIRouter(prefix="/api/routes", tags=["Routes"])


@router.post("/validate", response_model=RouteValidationResponse)
def validate_route_coverage_endpoint(
    request: RouteValidationRequest,
    road_manager: RoadGraphManager = Depends(get_road_graph_manager),
    india_manager: IndiaRegionManager = Depends(get_india_region_manager),
) -> RouteValidationResponse:
    """Validate coordinate coverage, snapping, and connectivity across any routing engine."""
    return validate_routing_coverage(request, road_manager, india_manager)


@router.get("/health", response_model=RoutesHealthResponse)
def routes_health() -> RoutesHealthResponse:
    """Verify routing service and supported algorithms are available."""
    return RoutesHealthResponse(
        status="healthy",
        supported_algorithms=["astar", "dijkstra"],
        supported_strategies=["shortest", "balanced", "safest"],
        supported_movement_modes=["4-directional", "8-directional"],
    )


@router.post("/plan", response_model=RoutePlanResponse)
def plan_route_endpoint(
    request: RoutePlanRequest,
    db: Session = Depends(get_db),
) -> RoutePlanResponse:
    """Calculate an optimal route using A* or Dijkstra, with optional DB persistence."""
    if request.persist and request.mission_id is not None:
        ensure_mission_exists(db, request.mission_id)

    try:
        response = plan_route(request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if not response.success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": response.message,
                "algorithm": response.algorithm,
                "strategy": response.strategy,
                "explored_nodes": response.explored_nodes,
            },
        )

    if request.persist:
        saved = save_route_record(db, response, mission_id=request.mission_id)
        response.route_record_id = saved.id

    return response


@router.post("/compare", response_model=RouteCompareResponse)
def compare_routes_endpoint(request: RouteCompareRequest) -> RouteCompareResponse:
    """Compare A* and Dijkstra on identical grid, movement, and risk parameters."""
    try:
        response = compare_routes(request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if not response.astar.success and not response.dijkstra.success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": response.astar.message,
                "astar_explored_nodes": response.astar.explored_nodes,
                "dijkstra_explored_nodes": response.dijkstra.explored_nodes,
            },
        )
    return response


@router.post("/reroute", response_model=RouteRerouteResponse)
def reroute_endpoint(
    request: RouteRerouteRequest,
    db: Session = Depends(get_db),
) -> RouteRerouteResponse:
    """Detect path invalidation after obstacle/hazard changes and recalculate."""
    if request.persist and request.mission_id is not None:
        ensure_mission_exists(db, request.mission_id)

    try:
        result = reroute(request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if not result.rerouted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": result.updated_route.message,
                "invalidation_reasons": result.invalidation_reasons,
            },
        )

    if request.persist:
        saved = save_route_record(
            db, result.updated_route, mission_id=request.mission_id
        )
        result.updated_route.route_record_id = saved.id

    return result


@router.post("/multi-victim", response_model=MultiVictimResponse)
def multi_victim_endpoint(
    request: MultiVictimRequest,
    db: Session = Depends(get_db),
) -> MultiVictimResponse:
    """Plan a multi-victim rescue route using nearest-neighbor or priority-first heuristic."""
    if request.persist and request.mission_id is not None:
        ensure_mission_exists(db, request.mission_id)

    try:
        result = plan_multi_victim_route(request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if not result.success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": "No selected victims could be reached.",
                "unreachable_victims": [u.model_dump() for u in result.unreachable_victims],
            },
        )

    if request.persist:
        summary_response = RoutePlanResponse(
            success=True,
            algorithm=result.algorithm,
            strategy=result.strategy,
            movement_mode=result.movement_mode,
            start=[request.start[0], request.start[1]],
            goal=result.combined_path[-1],
            path=result.combined_path,
            geo_path=result.combined_geo_path,
            movement_cost=result.total_movement_cost,
            risk_cost=result.total_risk_cost,
            total_risk_score=result.total_risk_score,
            total_cost=result.total_cost,
            path_length=result.total_path_length,
            explored_nodes=result.total_explored_nodes,
            expanded_nodes=0,
            execution_time_ms=0.0,
            message=result.note,
        )
        saved = save_route_record(db, summary_response, mission_id=request.mission_id)
        result.route_record_id = saved.id

    return result


@router.get("/history", response_model=List[RouteRecordResponse])
def list_route_history(db: Session = Depends(get_db)) -> List[RouteRecord]:
    """Retrieve persisted route calculation history."""
    return list_records(db, RouteRecord)


@router.get("/history/{record_id}", response_model=RouteRecordResponse)
def get_route_history_item(
    record_id: int,
    db: Session = Depends(get_db),
) -> RouteRecord:
    """Retrieve a single persisted route calculation by ID."""
    return get_record_or_404(db, RouteRecord, record_id, "RouteRecord")


@router.delete("/history/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_route_history_item(
    record_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a persisted route calculation by ID."""
    delete_record(db, RouteRecord, record_id, "RouteRecord")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
