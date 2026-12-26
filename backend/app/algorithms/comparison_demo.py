"""Runnable Phase 5 demonstration comparing strategies and A* vs Dijkstra."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.algorithms.astar import astar_search  # noqa: E402
from app.algorithms.comparison import compare_algorithms  # noqa: E402
from app.algorithms.cost_model import RouteStrategy  # noqa: E402
from app.algorithms.grid import (  # noqa: E402
    CELL_BLOCKED,
    CELL_HAZARD,
    RISK_LEVELS,
    Grid,
    MovementMode,
)


def render_risk_grid(
    grid: Grid,
    start: tuple[int, int],
    goal: tuple[int, int],
    path: list[list[int]] | None = None,
) -> str:
    """Render grid with S=Start, G=Goal, #=Blocked, H=Hazard, *=Path, .=Walkable."""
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
            elif grid.get_cell(r, c) == CELL_HAZARD:
                tokens.append("H")
            else:
                tokens.append(".")
        lines.append("  " + " ".join(tokens))
    return "\n".join(lines)


def main() -> None:
    grid = Grid(
        width=7,
        height=5,
        obstacles=[(1, 2), (2, 2), (3, 4)],
        hazards=[
            (0, 3, RISK_LEVELS["high"]),
            (1, 3, RISK_LEVELS["high"]),
            (3, 2, RISK_LEVELS["medium"]),
        ],
    )
    start = (0, 0)
    goal = (4, 6)

    print("=== Phase 5: Risk-Aware Routing & A* vs Dijkstra Demonstration ===")
    print("Scenario: 5x7 grid, Start=[0, 0], Victim=[4, 6]")
    print("Blocked : [[1, 2], [2, 2], [3, 4]]")
    print("Hazards : High(6.0) at [0, 3], [1, 3]; Medium(3.0) at [3, 2]\n")
    print("Original Grid (S=Start, G=Goal, #=Blocked, H=Hazard, .=Walkable):")
    print(render_risk_grid(grid, start, goal))

    for strategy in (
        RouteStrategy.SHORTEST,
        RouteStrategy.BALANCED,
        RouteStrategy.SAFEST,
    ):
        res = astar_search(
            grid,
            start,
            goal,
            movement_mode=MovementMode.EIGHT_DIRECTIONAL,
            strategy=strategy,
        )
        print(f"\n--- A* Strategy: {strategy.value.upper()} ---")
        print(f"Path           : {res.path}")
        print(f"Movement Cost  : {res.movement_cost}")
        print(f"Risk Cost      : {res.risk_cost} (Raw Risk Score: {res.total_risk_score})")
        print(f"Total Cost     : {res.total_cost}")
        print(f"Explored Nodes : {res.explored_nodes} | Time: {res.execution_time_ms} ms")
        print(render_risk_grid(grid, start, goal, res.path))

    comp = compare_algorithms(
        grid,
        start,
        goal,
        movement_mode=MovementMode.EIGHT_DIRECTIONAL,
        strategy=RouteStrategy.BALANCED,
    )
    print("\n=== A* vs Dijkstra Comparison (Balanced Strategy) ===")
    print(f"Optimal Costs Match : {comp.optimal_costs_match}")
    print(
        f"A*       -> Total Cost: {comp.astar_result.total_cost}, "
        f"Explored: {comp.astar_result.explored_nodes}, "
        f"Expanded: {comp.astar_result.expanded_nodes}, "
        f"Time: {comp.astar_result.execution_time_ms} ms"
    )
    print(
        f"Dijkstra -> Total Cost: {comp.dijkstra_result.total_cost}, "
        f"Explored: {comp.dijkstra_result.explored_nodes}, "
        f"Expanded: {comp.dijkstra_result.expanded_nodes}, "
        f"Time: {comp.dijkstra_result.execution_time_ms} ms"
    )
    print(f"Explored Nodes Diff (Dijkstra - A*): {comp.explored_nodes_diff}")
    print(f"Execution Time Diff (ms)           : {comp.execution_time_diff_ms}")


if __name__ == "__main__":
    main()
