"""FastAPI router for India-wide OpenStreetMap PBF regional extraction and routing."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.database.session import get_db
from app.road_network.india_region_manager import IndiaRegionManager
from app.schemas.india_data import (
    IndiaDataStatusResponse,
    IndiaExtractRequest,
    IndiaRegionSummary,
    IndiaRouteRequest,
)
from app.schemas.road_route import RoadRouteCompareResponse, RoadRouteResponse
from app.services.resource_service import ensure_mission_exists, save_road_route_record
from app.services.road_routing_service import compare_road_routes, plan_road_route

router = APIRouter(prefix="/api/india-data", tags=["India PBF Road Network"])

_settings = get_settings()
india_region_manager = IndiaRegionManager(
    pbf_path=_settings.resolved_osm_pbf_path,
    cache_dir=_settings.resolved_india_cache_dir,
)


def get_india_region_manager() -> IndiaRegionManager:
    """Dependency returning the IndiaRegionManager singleton."""
    return india_region_manager


def _to_region_summary(entry) -> IndiaRegionSummary:
    min_lat, max_lat, min_lng, max_lng = entry.bounds
    return IndiaRegionSummary(
        region_id=entry.region_id,
        bounds={
            "min_lat": min_lat,
            "max_lat": max_lat,
            "min_lng": min_lng,
            "max_lng": max_lng,
        },
        node_count=entry.node_count,
        edge_count=entry.edge_count,
        file_size_bytes=entry.file_size_bytes,
        extraction_time_s=entry.extraction_time_s,
        extracted_at=entry.extracted_at,
        cache_path=str(entry.cache_path),
    )


def _resolve_regional_graph(manager: IndiaRegionManager, request: IndiaRouteRequest):
    if request.region_id:
        try:
            graph = manager.load_region(request.region_id)
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Regional graph '{request.region_id}' not found.",
            ) from exc

        for entry in manager.list_cached_regions():
            if entry.region_id == request.region_id:
                min_lat, max_lat, min_lng, max_lng = entry.bounds
                s_ok = min_lat <= request.start_lat <= max_lat and min_lng <= request.start_lng <= max_lng
                g_ok = min_lat <= request.goal_lat <= max_lat and min_lng <= request.goal_lng <= max_lng
                if not s_ok and not g_ok:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Selected region '{request.region_id}' does not cover start or destination coordinates. "
                            "Extract a region covering both endpoints."
                        ),
                    )
                if not s_ok:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Start point is outside selected region '{request.region_id}'. "
                            "Extract a region covering both endpoints."
                        ),
                    )
                if not g_ok:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Destination is outside selected region '{request.region_id}'. "
                            "Extract a region covering both endpoints."
                        ),
                    )
                break
        return graph

    entry = manager.find_covering_region(
        request.start_lat, request.start_lng, request.goal_lat, request.goal_lng
    )
    if entry is None or entry.graph is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "No extracted India regional graph covers both start and destination coordinates. "
                "Extract a region covering both endpoints via POST /api/india-data/extract."
            ),
        )
    return entry.graph


@router.get("/status", response_model=IndiaDataStatusResponse)
def india_data_status(
    manager: IndiaRegionManager = Depends(get_india_region_manager),
) -> IndiaDataStatusResponse:
    """Return India PBF file availability and cached regional graph count."""
    available, size_bytes = manager.pbf_available()
    regions = manager.list_cached_regions()
    return IndiaDataStatusResponse(
        pbf_available=available,
        pbf_path=str(manager.pbf_path),
        pbf_size_bytes=size_bytes,
        cached_region_count=len(regions),
        active_region_id=manager.active_region_id,
        message=(
            "India PBF dataset ready for regional extraction."
            if available
            else "India PBF dataset file not found."
        ),
    )


@router.get("/regions", response_model=List[IndiaRegionSummary])
def list_india_regions(
    manager: IndiaRegionManager = Depends(get_india_region_manager),
) -> List[IndiaRegionSummary]:
    """List all cached regional graphs extracted from the India PBF dataset."""
    return [_to_region_summary(e) for e in manager.list_cached_regions()]


@router.post("/extract", response_model=IndiaRegionSummary)
def extract_india_region(
    request: IndiaExtractRequest,
    manager: IndiaRegionManager = Depends(get_india_region_manager),
) -> IndiaRegionSummary:
    """Extract and cache a bounded regional RoadGraph from india-latest.osm.pbf."""
    has_endpoints = all(
        v is not None
        for v in (request.start_lat, request.start_lng, request.goal_lat, request.goal_lng)
    )
    try:
        if has_endpoints:
            entry = manager.ensure_covering_region(
                start_lat=request.start_lat,  # type: ignore[arg-type]
                start_lng=request.start_lng,  # type: ignore[arg-type]
                goal_lat=request.goal_lat,  # type: ignore[arg-type]
                goal_lng=request.goal_lng,  # type: ignore[arg-type]
                buffer_km=request.buffer_km,
                force_refresh=request.force_refresh,
            )
        else:
            assert request.min_lat is not None and request.max_lat is not None
            assert request.min_lng is not None and request.max_lng is not None
            entry = manager.extract_or_load_region(
                min_lat=request.min_lat,
                max_lat=request.max_lat,
                min_lng=request.min_lng,
                max_lng=request.max_lng,
                force_refresh=request.force_refresh,
            )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return _to_region_summary(entry)


@router.post("/route", response_model=RoadRouteResponse)
def plan_india_route(
    request: IndiaRouteRequest,
    db: Session = Depends(get_db),
    manager: IndiaRegionManager = Depends(get_india_region_manager),
) -> RoadRouteResponse:
    """Calculate a road-network route on an extracted India PBF regional graph."""
    graph = _resolve_regional_graph(manager, request)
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

    if request.persist:
        saved = save_road_route_record(db, response, mission_id=request.mission_id)
        response.route_record_id = saved.id

    return response


@router.post("/compare", response_model=RoadRouteCompareResponse)
def compare_india_routes(
    request: IndiaRouteRequest,
    manager: IndiaRegionManager = Depends(get_india_region_manager),
) -> RoadRouteCompareResponse:
    """Compare road_astar and road_dijkstra on an extracted India PBF regional graph."""
    graph = _resolve_regional_graph(manager, request)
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
