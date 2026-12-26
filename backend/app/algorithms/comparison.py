"""Route comparison engine evaluating A* against Dijkstra on identical inputs."""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.algorithms.astar import AStarResult, astar_search
from app.algorithms.cost_model import RouteStrategy
from app.algorithms.dijkstra import dijkstra_search
from app.algorithms.grid import Coord, Grid, MovementMode


@dataclass
class ComparisonResult:
    """Side-by-side comparison of A* and Dijkstra on identical grid and config."""

    astar_result: AStarResult
    dijkstra_result: AStarResult
    optimal_costs_match: bool
    explored_nodes_diff: int
    expanded_nodes_diff: int
    execution_time_diff_ms: float


def compare_algorithms(
    grid: Grid,
    start: Coord,
    goal: Coord,
    movement_mode: str | MovementMode = MovementMode.EIGHT_DIRECTIONAL,
    strategy: str | RouteStrategy = RouteStrategy.BALANCED,
    risk_weight: float | None = None,
    allow_hazards: bool = True,
) -> ComparisonResult:
    """Run both A* and Dijkstra on identical inputs and compare their outputs."""
    astar_res = astar_search(
        grid=grid,
        start=start,
        goal=goal,
        movement_mode=movement_mode,
        strategy=strategy,
        risk_weight=risk_weight,
        allow_hazards=allow_hazards,
    )
    dijkstra_res = dijkstra_search(
        grid=grid,
        start=start,
        goal=goal,
        movement_mode=movement_mode,
        strategy=strategy,
        risk_weight=risk_weight,
        allow_hazards=allow_hazards,
    )

    if astar_res.success and dijkstra_res.success:
        costs_match = math.isclose(
            astar_res.total_cost,
            dijkstra_res.total_cost,
            rel_tol=1e-6,
            abs_tol=1e-6,
        )
    else:
        costs_match = astar_res.success == dijkstra_res.success

    return ComparisonResult(
        astar_result=astar_res,
        dijkstra_result=dijkstra_res,
        optimal_costs_match=costs_match,
        explored_nodes_diff=dijkstra_res.explored_nodes - astar_res.explored_nodes,
        expanded_nodes_diff=dijkstra_res.expanded_nodes - astar_res.expanded_nodes,
        execution_time_diff_ms=round(
            dijkstra_res.execution_time_ms - astar_res.execution_time_ms, 4
        ),
    )
