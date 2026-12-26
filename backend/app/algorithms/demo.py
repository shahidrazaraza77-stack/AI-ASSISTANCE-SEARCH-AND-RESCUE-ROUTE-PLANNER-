"""Runnable terminal demonstration of the Phase 4 A* pathfinding engine."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running directly via `python app/algorithms/demo.py` or `python -m app.algorithms.demo`
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.algorithms.astar import astar_search  # noqa: E402
from app.algorithms.grid import CELL_BLOCKED, Grid, MovementMode  # noqa: E402


def render_grid(
    grid: Grid,
    start: tuple[int, int],
    goal: tuple[int, int],
    path: list[list[int]] | None = None,
) -> str:
    """Render a 2D grid as ASCII text (S=Start, G=Goal, #=Obstacle, *=Path, .=Walkable)."""
    path_set = {(r, c) for r, c in (path or [])}
    lines = []
    for r in range(grid.height):
        tokens = []
        for c in range(grid.width):
            coord = (r, c)
            if coord == start:
                tokens.append("S")
            elif coord == goal:
                tokens.append("G")
            elif grid.get_cell(r, c) == CELL_BLOCKED:
                tokens.append("#")
            elif coord in path_set:
                tokens.append("*")
            else:
                tokens.append(".")
        lines.append("  " + " ".join(tokens))
    return "\n".join(lines)


def main() -> None:
    matrix = [
        [0, 0, 0, 0, 0],
        [0, 1, 1, 0, 0],
        [0, 0, 0, 0, 0],
        [0, 1, 0, 1, 0],
        [0, 0, 0, 0, 0],
    ]
    start = (0, 0)
    goal = (4, 4)
    grid = Grid.from_matrix(matrix)

    print("=== AI-Assisted Search & Rescue: Phase 4 A* Demonstration ===")
    print(f"Grid Size : {grid.height}x{grid.width}")
    print(f"Start     : {list(start)}")
    print(f"Goal      : {list(goal)}")
    obstacles = [
        [r, c]
        for r in range(grid.height)
        for c in range(grid.width)
        if grid.get_cell(r, c) == CELL_BLOCKED
    ]
    print(f"Obstacles : {obstacles}\n")

    print("Original Grid (S=Start, G=Goal, #=Obstacle, .=Walkable):")
    print(render_grid(grid, start, goal))

    for mode in (MovementMode.FOUR_DIRECTIONAL, MovementMode.EIGHT_DIRECTIONAL):
        result = astar_search(grid, start, goal, movement_mode=mode)
        print(f"\n--- Mode: {result.movement_mode} ---")
        print(f"Success        : {result.success} ({result.message})")
        print(f"Calculated Path: {result.path}")
        print(f"Path Cost      : {result.path_cost}")
        print(f"Path Length    : {result.path_length} steps")
        print(f"Explored Nodes : {result.explored_nodes}")
        print(f"Expanded Nodes : {result.expanded_nodes}")
        print(f"Execution Time : {result.execution_time_ms} ms")
        print("Path Visualization (* = Path):")
        print(render_grid(grid, start, goal, result.path))


if __name__ == "__main__":
    main()
