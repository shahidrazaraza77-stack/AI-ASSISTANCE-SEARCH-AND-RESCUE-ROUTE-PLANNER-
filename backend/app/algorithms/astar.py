"""Manual A* search algorithm with risk-aware cost support for 2D rescue grids."""

from __future__ import annotations

import heapq
import time
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

from app.algorithms.cost_model import (
    RouteStrategy,
    build_routing_config,
    compute_step_cost,
)
from app.algorithms.grid import Coord, Grid, MovementMode
from app.algorithms.heuristics import get_heuristic
from app.algorithms.path_reconstruction import compute_path_length, reconstruct_path


@dataclass
class AStarResult:
    """Structured result returned by A* and Dijkstra pathfinding engines."""

    success: bool
    path: List[List[int]]
    path_cost: float
    explored_nodes: int
    expanded_nodes: int
    execution_time_ms: float
    path_length: int
    movement_mode: str
    message: str
    explored_cells: List[List[int]] = field(default_factory=list)
    algorithm: str = "astar"
    strategy: str = "shortest"
    movement_cost: float = 0.0
    risk_cost: float = 0.0
    total_cost: float = 0.0
    total_risk_score: float = 0.0


def astar_search(
    grid: Grid,
    start: Coord,
    goal: Coord,
    movement_mode: str | MovementMode = MovementMode.EIGHT_DIRECTIONAL,
    strategy: str | RouteStrategy = RouteStrategy.SHORTEST,
    risk_weight: float | None = None,
    allow_hazards: bool = True,
) -> AStarResult:
    """Find an optimal path on a 2D Grid using A* with f(n) = g(n) + h(n).

    The heuristic h(n) is the admissible movement-only distance (Manhattan or Octile),
    which remains a valid lower bound for any non-negative risk_weight.
    """
    config = build_routing_config(
        movement_mode=movement_mode,
        strategy=strategy,
        risk_weight=risk_weight,
        allow_hazards=allow_hazards,
    )
    grid.validate_start_and_goal(start, goal, allow_hazards=config.allow_hazards)
    heuristic = get_heuristic(config.movement_mode)

    t0 = time.perf_counter()

    if start == goal:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return AStarResult(
            success=True,
            path=[[start[0], start[1]]],
            path_cost=0.0,
            explored_nodes=1,
            expanded_nodes=0,
            execution_time_ms=round(elapsed_ms, 4),
            path_length=0,
            movement_mode=config.movement_mode.value,
            message="Start equals destination; zero-step path.",
            explored_cells=[[start[0], start[1]]],
            algorithm="astar",
            strategy=config.strategy.value,
            movement_cost=0.0,
            risk_cost=0.0,
            total_cost=0.0,
            total_risk_score=0.0,
        )

    open_heap: List[Tuple[float, int, Coord]] = []
    counter = 0
    heapq.heappush(open_heap, (heuristic(start, goal), counter, start))

    came_from: Dict[Coord, Coord] = {}
    g_scores: Dict[Coord, float] = {start: 0.0}
    mov_scores: Dict[Coord, float] = {start: 0.0}
    risk_cost_scores: Dict[Coord, float] = {start: 0.0}
    raw_risk_scores: Dict[Coord, float] = {start: 0.0}
    closed_set: Set[Coord] = set()
    discovered_set: Set[Coord] = {start}
    expanded_count = 0

    while open_heap:
        _, _, current = heapq.heappop(open_heap)

        if current in closed_set:
            continue

        if current == goal:
            path = reconstruct_path(came_from, current)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            total = round(g_scores[current], 6)
            return AStarResult(
                success=True,
                path=path,
                path_cost=total,
                explored_nodes=len(discovered_set),
                expanded_nodes=expanded_count,
                execution_time_ms=round(elapsed_ms, 4),
                path_length=compute_path_length(path),
                movement_mode=config.movement_mode.value,
                message="Optimal path found.",
                explored_cells=[[r, c] for r, c in sorted(discovered_set)],
                algorithm="astar",
                strategy=config.strategy.value,
                movement_cost=round(mov_scores[current], 6),
                risk_cost=round(risk_cost_scores[current], 6),
                total_cost=total,
                total_risk_score=round(raw_risk_scores[current], 6),
            )

        closed_set.add(current)
        expanded_count += 1

        neighbors = grid.get_neighbors(
            current[0],
            current[1],
            config.movement_mode,
            allow_hazards=config.allow_hazards,
        )
        for neighbor, step_mov in neighbors:
            if neighbor in closed_set:
                continue

            _, step_risk_cost, raw_risk = compute_step_cost(
                grid, neighbor, step_mov, config
            )
            tentative_g = g_scores[current] + step_mov + step_risk_cost

            if tentative_g < g_scores.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_scores[neighbor] = tentative_g
                mov_scores[neighbor] = mov_scores[current] + step_mov
                risk_cost_scores[neighbor] = risk_cost_scores[current] + step_risk_cost
                raw_risk_scores[neighbor] = raw_risk_scores[current] + raw_risk

                f_score = tentative_g + heuristic(neighbor, goal)
                counter += 1
                heapq.heappush(open_heap, (f_score, counter, neighbor))
                discovered_set.add(neighbor)

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return AStarResult(
        success=False,
        path=[],
        path_cost=0.0,
        explored_nodes=len(discovered_set),
        expanded_nodes=expanded_count,
        execution_time_ms=round(elapsed_ms, 4),
        path_length=0,
        movement_mode=config.movement_mode.value,
        message="No path found: destination is unreachable.",
        explored_cells=[[r, c] for r, c in sorted(discovered_set)],
        algorithm="astar",
        strategy=config.strategy.value,
    )
