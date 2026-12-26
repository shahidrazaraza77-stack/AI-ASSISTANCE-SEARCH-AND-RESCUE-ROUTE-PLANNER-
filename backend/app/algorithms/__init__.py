"""Pathfinding algorithms package."""

from app.algorithms.astar import AStarResult, astar_search
from app.algorithms.comparison import ComparisonResult, compare_algorithms
from app.algorithms.cost_model import (
    DEFAULT_STRATEGY_WEIGHTS,
    RouteStrategy,
    RoutingConfig,
    build_routing_config,
    compute_step_cost,
    parse_route_strategy,
)
from app.algorithms.dijkstra import dijkstra_search
from app.algorithms.grid import (
    CELL_BLOCKED,
    CELL_HAZARD,
    CELL_WALKABLE,
    DIAGONAL_COST,
    ORTHOGONAL_COST,
    RISK_LEVELS,
    Coord,
    Grid,
    MovementMode,
    parse_movement_mode,
)
from app.algorithms.heuristics import get_heuristic, manhattan_distance, octile_distance
from app.algorithms.path_reconstruction import compute_path_length, reconstruct_path

__all__ = [
    "AStarResult",
    "CELL_BLOCKED",
    "CELL_HAZARD",
    "CELL_WALKABLE",
    "ComparisonResult",
    "Coord",
    "DEFAULT_STRATEGY_WEIGHTS",
    "DIAGONAL_COST",
    "Grid",
    "MovementMode",
    "ORTHOGONAL_COST",
    "RISK_LEVELS",
    "RouteStrategy",
    "RoutingConfig",
    "astar_search",
    "build_routing_config",
    "compare_algorithms",
    "compute_path_length",
    "compute_step_cost",
    "dijkstra_search",
    "get_heuristic",
    "manhattan_distance",
    "octile_distance",
    "parse_movement_mode",
    "parse_route_strategy",
    "reconstruct_path",
]
