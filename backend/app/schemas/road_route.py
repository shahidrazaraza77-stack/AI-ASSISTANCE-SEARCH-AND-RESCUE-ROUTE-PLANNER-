"""Pydantic v2 schemas for OpenStreetMap road-network endpoints."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, model_validator


class RoadNetworkDownloadRequest(BaseModel):
    """Input schema for POST /api/road-network/download (bbox, center+radius, or endpoints)."""

    min_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    max_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    min_lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    max_lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    center_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    center_lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    radius_km: float = Field(default=1.5, gt=0.1, le=12.0)
    start_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    start_lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    goal_lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    goal_lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    buffer_km: float = Field(default=1.5, gt=0.1, le=10.0)
    network_type: Literal["drive", "walk", "bike", "all"] = "drive"
    force_refresh: bool = False

    @model_validator(mode="after")
    def resolve_and_validate_bounds(self) -> "RoadNetworkDownloadRequest":
        has_bbox = all(
            v is not None
            for v in (self.min_lat, self.max_lat, self.min_lng, self.max_lng)
        )
        has_endpoints = all(
            v is not None
            for v in (self.start_lat, self.start_lng, self.goal_lat, self.goal_lng)
        )
        has_center = self.center_lat is not None and self.center_lng is not None

        if not has_bbox and not has_endpoints and not has_center:
            raise ValueError(
                "Provide (min_lat, max_lat, min_lng, max_lng), (start_lat, start_lng, goal_lat, goal_lng), or (center_lat, center_lng)."
            )

        if not has_bbox and has_endpoints:
            mid_lat = (self.start_lat + self.goal_lat) / 2.0  # type: ignore[operator]
            d_lat = self.buffer_km / 111.32
            cos_lat = max(0.1, math.cos(math.radians(mid_lat)))
            d_lng = self.buffer_km / (111.32 * cos_lat)
            self.min_lat = round(max(-90.0, min(self.start_lat, self.goal_lat) - d_lat), 5)  # type: ignore[arg-type]
            self.max_lat = round(min(90.0, max(self.start_lat, self.goal_lat) + d_lat), 5)  # type: ignore[arg-type]
            self.min_lng = round(max(-180.0, min(self.start_lng, self.goal_lng) - d_lng), 5)  # type: ignore[arg-type]
            self.max_lng = round(min(180.0, max(self.start_lng, self.goal_lng) + d_lng), 5)  # type: ignore[arg-type]
        elif not has_bbox and has_center:
            d_lat = self.radius_km / 111.32
            cos_lat = max(0.1, math.cos(math.radians(self.center_lat)))  # type: ignore[arg-type]
            d_lng = self.radius_km / (111.32 * cos_lat)
            self.min_lat = round(max(-90.0, self.center_lat - d_lat), 5)  # type: ignore[arg-type]
            self.max_lat = round(min(90.0, self.center_lat + d_lat), 5)  # type: ignore[arg-type]
            self.min_lng = round(max(-180.0, self.center_lng - d_lng), 5)  # type: ignore[arg-type]
            self.max_lng = round(min(180.0, self.center_lng + d_lng), 5)  # type: ignore[arg-type]

        if self.min_lat >= self.max_lat:  # type: ignore[operator]
            raise ValueError("min_lat must be strictly less than max_lat.")
        if self.min_lng >= self.max_lng:  # type: ignore[operator]
            raise ValueError("min_lng must be strictly less than max_lng.")
        return self


class RoadNetworkStatusResponse(BaseModel):
    """Status of the currently loaded or cached OpenStreetMap road network."""

    loaded: bool
    cached: bool
    cache_path: Optional[str] = None
    node_count: int = 0
    edge_count: int = 0
    bounds: Optional[Dict[str, float]] = None
    network_type: Optional[str] = None
    downloaded_at: Optional[datetime] = None
    covers_area: Optional[bool] = None
    message: str


class RoadObstacleInput(BaseModel):
    """Circular blocked area intersecting road edges."""

    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    radius_m: float = Field(default=30.0, gt=0.0, le=50000.0)


class RoadHazardInput(BaseModel):
    """Simulated hazard zone intersecting road edges."""

    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    radius_m: float = Field(default=150.0, gt=0.0, le=50000.0)
    severity: Literal["Low", "Medium", "High", "Critical"] = "High"


class RoadRouteRequest(BaseModel):
    """Input schema for POST /api/road-network/plan and /compare."""

    start_lat: float = Field(..., ge=-90.0, le=90.0)
    start_lng: float = Field(..., ge=-180.0, le=180.0)
    goal_lat: float = Field(..., ge=-90.0, le=90.0)
    goal_lng: float = Field(..., ge=-180.0, le=180.0)
    algorithm: Literal["astar", "dijkstra"] = "astar"
    strategy: Literal["shortest", "balanced", "safest"] = "balanced"
    risk_weight: Optional[float] = Field(default=None, ge=0.0)
    allow_hazards: bool = True
    max_snap_distance_m: float = Field(default=500.0, gt=0.0, le=5000.0)
    obstacles: List[RoadObstacleInput] = Field(default_factory=list)
    hazards: List[RoadHazardInput] = Field(default_factory=list)
    persist: bool = False
    mission_id: Optional[int] = Field(default=None, gt=0)


class RoadRouteResponse(BaseModel):
    """Structured response for a road-network route calculation."""

    success: bool
    algorithm: str
    strategy: str
    original_start: List[float]
    original_goal: List[float]
    snapped_start: Optional[List[float]] = None
    snapped_goal: Optional[List[float]] = None
    start_node_id: Optional[int] = None
    goal_node_id: Optional[int] = None
    start_snap_distance_m: Optional[float] = None
    goal_snap_distance_m: Optional[float] = None
    node_ids: List[int] = Field(default_factory=list)
    edge_ids: List[str] = Field(default_factory=list)
    geometry: List[List[float]] = Field(default_factory=list)
    distance_m: float = 0.0
    movement_cost: float = 0.0
    risk_cost: float = 0.0
    total_risk_score: float = 0.0
    total_cost: float = 0.0
    steps: int = 0
    explored_nodes: int = 0
    expanded_nodes: int = 0
    execution_time_ms: float = 0.0
    warnings: List[str] = Field(default_factory=list)
    message: str
    route_record_id: Optional[int] = None


class RoadRouteCompareResponse(BaseModel):
    """Side-by-side comparison of road_astar and road_dijkstra."""

    astar: RoadRouteResponse
    dijkstra: RoadRouteResponse
    optimal_costs_match: bool
    explored_nodes_diff: int
    expanded_nodes_diff: int
    execution_time_diff_ms: float


class RoadRerouteRequest(RoadRouteRequest):
    """Input schema for POST /api/road-network/reroute."""

    original_edge_ids: List[str] = Field(..., min_length=1)
    original_total_cost: Optional[float] = Field(default=None, ge=0.0)


class RoadRerouteResponse(BaseModel):
    """Result of dynamic road-network rerouting."""

    rerouted: bool
    original_path_valid: bool
    invalidation_reasons: List[str]
    original_edge_ids: List[str]
    updated_route: RoadRouteResponse
    cost_difference: Optional[float] = None


class RouteValidationRequest(BaseModel):
    """Input schema for POST /api/routes/validate across all three routing engines."""

    routing_engine: Literal["india", "road", "grid"]
    start_lat: float = Field(..., ge=-90.0, le=90.0)
    start_lng: float = Field(..., ge=-180.0, le=180.0)
    goal_lat: float = Field(..., ge=-90.0, le=90.0)
    goal_lng: float = Field(..., ge=-180.0, le=180.0)
    max_snap_distance_m: float = Field(default=500.0, gt=0.0, le=5000.0)
    region_id: Optional[str] = None
    grid_size: int = Field(default=24, ge=4, le=100)


class RouteValidationResponse(BaseModel):
    """Structured diagnostic response for routing coverage, snapping, and connectivity."""

    routing_engine: str
    start_coordinates: List[float]
    destination_coordinates: List[float]
    graph_loaded: bool
    coverage_valid: bool
    start_covered: bool
    destination_covered: bool
    start_snap_distance_m: Optional[float] = None
    destination_snap_distance_m: Optional[float] = None
    start_snapped_node: Optional[int] = None
    destination_snapped_node: Optional[int] = None
    connected: bool
    route_available: bool
    node_count: int = 0
    edge_count: int = 0
    graph_bounds: Optional[Dict[str, float]] = None
    region_id: Optional[str] = None
    error_code: str
    error_message: str
