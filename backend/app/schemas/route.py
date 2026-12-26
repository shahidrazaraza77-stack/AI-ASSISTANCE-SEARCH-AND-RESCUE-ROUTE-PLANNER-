"""Pydantic schemas for FastAPI route planning and algorithm comparison."""

from __future__ import annotations

from typing import List, Literal, Optional, Tuple

from pydantic import BaseModel, Field, field_validator, model_validator

from app.algorithms.grid import CELL_BLOCKED, CELL_HAZARD, CELL_WALKABLE


class GeoBoundsSchema(BaseModel):
    """Optional WGS84 bounding box for converting grid paths to (lat, lng)."""

    min_lat: float = Field(..., ge=-90.0, le=90.0)
    max_lat: float = Field(..., ge=-90.0, le=90.0)
    min_lng: float = Field(..., ge=-180.0, le=180.0)
    max_lng: float = Field(..., ge=-180.0, le=180.0)

    @model_validator(mode="after")
    def validate_order(self) -> "GeoBoundsSchema":
        if self.min_lat >= self.max_lat:
            raise ValueError("min_lat must be strictly less than max_lat.")
        if self.min_lng >= self.max_lng:
            raise ValueError("min_lng must be strictly less than max_lng.")
        return self


class RouteCompareRequest(BaseModel):
    """Shared validated input schema for route planning and comparison."""

    grid: List[List[int]] = Field(
        ...,
        description="2D rectangular matrix (0=walkable, 1=blocked, 2=hazard)",
    )
    risk_matrix: Optional[List[List[float]]] = Field(
        default=None,
        description="Optional 2D matrix of non-negative cell risk scores",
    )
    start: Tuple[int, int] = Field(..., description="Start cell [row, col]")
    goal: Tuple[int, int] = Field(..., description="Goal cell [row, col]")
    movement_mode: Literal["4", "8", "4-directional", "8-directional"] = Field(
        default="8",
        description="Grid movement model: '4' or '8' (or '4-directional'/'8-directional')",
    )
    strategy: Literal["shortest", "balanced", "safest"] = Field(
        default="balanced",
        description="Route optimization strategy",
    )
    risk_weight: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Optional non-negative risk multiplier overriding strategy default",
    )
    allow_hazards: bool = Field(
        default=True,
        description="Whether hazard cells (2) may be traversed with risk penalty",
    )
    geo_bounds: Optional[GeoBoundsSchema] = Field(
        default=None,
        description="Optional bounding box for approximate lat/lng path conversion",
    )

    @field_validator("grid")
    @classmethod
    def validate_grid_matrix(cls, value: List[List[int]]) -> List[List[int]]:
        if not value or not value[0]:
            raise ValueError("Grid matrix must be non-empty.")
        width = len(value[0])
        for r, row in enumerate(value):
            if len(row) != width:
                raise ValueError(
                    f"Grid must be rectangular: row {r} has length {len(row)}, expected {width}."
                )
            for c, cell in enumerate(row):
                if cell not in (CELL_WALKABLE, CELL_BLOCKED, CELL_HAZARD):
                    raise ValueError(
                        f"Invalid cell value {cell!r} at ({r}, {c}); expected 0, 1, or 2."
                    )
        return value

    @model_validator(mode="after")
    def validate_bounds_and_risk_matrix(self) -> "RouteCompareRequest":
        height = len(self.grid)
        width = len(self.grid[0])

        for label, coord in (("start", self.start), ("goal", self.goal)):
            r, c = coord
            if not (0 <= r < height and 0 <= c < width):
                raise ValueError(
                    f"{label} coordinate {coord} is out of bounds for {height}x{width} grid."
                )

        if self.risk_matrix is not None:
            if len(self.risk_matrix) != height:
                raise ValueError("risk_matrix height must match grid height.")
            for r, row in enumerate(self.risk_matrix):
                if len(row) != width:
                    raise ValueError(
                        f"risk_matrix row {r} width {len(row)} does not match grid width {width}."
                    )
                for c, score in enumerate(row):
                    if score < 0.0:
                        raise ValueError(
                            f"risk_matrix score at ({r}, {c}) must be non-negative."
                        )

        return self


class RoutePlanRequest(RouteCompareRequest):
    """Input schema for POST /api/routes/plan."""

    algorithm: Literal["astar", "dijkstra"] = Field(
        default="astar",
        description="Pathfinding algorithm: 'astar' or 'dijkstra'",
    )
    persist: bool = Field(
        default=False,
        description="When True, persist successful route calculation to RouteRecord",
    )
    mission_id: Optional[int] = Field(
        default=None,
        gt=0,
        description="Optional Mission ID to associate with the persisted RouteRecord",
    )


class RoutePlanResponse(BaseModel):
    """Structured response for a single route planning run."""

    success: bool
    algorithm: str
    strategy: str
    movement_mode: str
    start: List[int]
    goal: List[int]
    path: List[List[int]]
    geo_path: Optional[List[List[float]]] = None
    movement_cost: float
    risk_cost: float
    total_risk_score: float
    total_cost: float
    path_length: int
    explored_nodes: int
    expanded_nodes: int
    execution_time_ms: float
    message: str
    route_record_id: Optional[int] = None


class RouteRerouteRequest(RoutePlanRequest):
    """Input schema for POST /api/routes/reroute."""

    original_path: List[List[int]] = Field(
        ...,
        min_length=1,
        description="Previously calculated grid path [[row, col], ...]",
    )
    original_total_cost: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Optional previous total cost for comparison",
    )


class RouteRerouteResponse(BaseModel):
    """Comparison and updated route returned by POST /api/routes/reroute."""

    rerouted: bool
    original_path_valid: bool
    invalidation_reasons: List[str]
    original_path: List[List[int]]
    updated_route: RoutePlanResponse
    cost_difference: Optional[float] = None
    length_difference: int


class VictimTarget(BaseModel):
    """Single victim waypoint for multi-victim route planning."""

    id: str = Field(..., min_length=1)
    label: str = Field(default="")
    coord: Tuple[int, int] = Field(..., description="Grid cell [row, col]")
    priority: Literal["Critical", "High", "Medium", "Low"] = "High"


class MultiVictimRequest(BaseModel):
    """Input schema for POST /api/routes/multi-victim."""

    grid: List[List[int]]
    risk_matrix: Optional[List[List[float]]] = None
    start: Tuple[int, int]
    victims: List[VictimTarget] = Field(..., min_length=1)
    final_destination: Optional[Tuple[int, int]] = None
    return_to_base: bool = False
    algorithm: Literal["astar", "dijkstra"] = "astar"
    movement_mode: Literal["4", "8", "4-directional", "8-directional"] = "8"
    strategy: Literal["shortest", "balanced", "safest"] = "balanced"
    ordering_strategy: Literal["nearest_neighbor", "priority_first"] = "nearest_neighbor"
    risk_weight: Optional[float] = Field(default=None, ge=0.0)
    allow_hazards: bool = True
    geo_bounds: Optional[GeoBoundsSchema] = None
    persist: bool = False
    mission_id: Optional[int] = Field(default=None, gt=0)

    @field_validator("grid")
    @classmethod
    def validate_mv_grid(cls, value: List[List[int]]) -> List[List[int]]:
        return RouteCompareRequest.validate_grid_matrix(value)


class RouteSegmentResponse(BaseModel):
    """Single leg of a multi-victim rescue route."""

    from_coord: List[int]
    to_coord: List[int]
    target_id: str
    target_label: str
    path: List[List[int]]
    geo_path: Optional[List[List[float]]] = None
    movement_cost: float
    risk_cost: float
    total_risk_score: float
    total_cost: float
    path_length: int
    explored_nodes: int


class UnreachableVictimInfo(BaseModel):
    """Details for a victim that could not be reached."""

    id: str
    label: str
    coord: List[int]
    reason: str


class MultiVictimResponse(BaseModel):
    """Result of heuristic multi-victim route planning."""

    success: bool
    algorithm: str
    strategy: str
    ordering_strategy: str
    movement_mode: str
    visiting_order: List[str]
    segments: List[RouteSegmentResponse]
    combined_path: List[List[int]]
    combined_geo_path: Optional[List[List[float]]] = None
    unreachable_victims: List[UnreachableVictimInfo]
    total_movement_cost: float
    total_risk_cost: float
    total_risk_score: float
    total_cost: float
    total_path_length: int
    total_explored_nodes: int
    note: str
    route_record_id: Optional[int] = None


class RouteCompareResponse(BaseModel):
    """Side-by-side comparison response for A* vs Dijkstra."""

    astar: RoutePlanResponse
    dijkstra: RoutePlanResponse
    optimal_costs_match: bool
    explored_nodes_diff: int
    expanded_nodes_diff: int
    execution_time_diff_ms: float


class RoutesHealthResponse(BaseModel):
    """Routing service availability and capabilities."""

    status: str
    supported_algorithms: List[str]
    supported_strategies: List[str]
    supported_movement_modes: List[str]
