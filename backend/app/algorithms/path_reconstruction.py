"""Path reconstruction helpers for grid-based search algorithms."""

from __future__ import annotations

from typing import Dict, List

from app.algorithms.grid import Coord


def reconstruct_path(came_from: Dict[Coord, Coord], current: Coord) -> List[List[int]]:
    """Reconstruct path from start to goal using parent-node tracking."""
    reversed_path: List[List[int]] = [[current[0], current[1]]]
    node = current
    while node in came_from:
        node = came_from[node]
        reversed_path.append([node[0], node[1]])
    reversed_path.reverse()
    return reversed_path


def compute_path_length(path: List[List[int]]) -> int:
    """Return path length in grid step units (edges between cells)."""
    return max(0, len(path) - 1)
