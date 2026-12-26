"""Admissible heuristic functions for grid-based A* pathfinding."""

from __future__ import annotations

import math
from typing import Callable

from app.algorithms.grid import Coord, MovementMode, parse_movement_mode

HeuristicFn = Callable[[Coord, Coord], float]


def manhattan_distance(a: Coord, b: Coord) -> float:
    """Compute Manhattan (L1) distance; admissible for 4-directional movement."""
    return float(abs(a[0] - b[0]) + abs(a[1] - b[1]))


def octile_distance(a: Coord, b: Coord) -> float:
    """Compute Octile distance; admissible for 8-directional movement with sqrt(2) diagonals."""
    dx = abs(a[0] - b[0])
    dy = abs(a[1] - b[1])
    return float(max(dx, dy) + (math.sqrt(2.0) - 1.0) * min(dx, dy))


def get_heuristic(movement_mode: str | MovementMode) -> HeuristicFn:
    """Select the admissible heuristic matching the given movement mode."""
    mode = parse_movement_mode(movement_mode)
    if mode == MovementMode.FOUR_DIRECTIONAL:
        return manhattan_distance
    return octile_distance
