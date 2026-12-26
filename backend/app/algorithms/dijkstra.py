"""Independent Dijkstra's algorithm implementation for baseline route comparison."""

from __future__ import annotations

import heapq
import time
from typing import Dict, List, Set, Tuple

from app.algorithms.astar import AStarResult
from app.algorithms.cost_model import (
    RouteStrategy,
    build_routing_config,
    compute_step_cost,
)
from app.algorithms.grid import Coord, Grid, MovementMode
from app.algorithms.path_reconstruction import compute_path_length, reconstruct_path


def dijkstra_search(
    grid: Grid,
    start: Coord,
    goal: Coord,
    movement_mode: str | MovementMode = MovementMode.EIGHT_DIRECTIONAL,
    strategy: str | RouteStrategy = RouteStrategy.SHORTEST,
    risk_weight: float | None = None,
    allow_hazards: bool = True,
) -> AStarResult:
    """Find an optimal path on a 2D Grid using Dijkstra's algorithm (no heuristic)."""
    config = build_routing_config(
        movement_mode=movement_mode,
        strategy=strategy,
        risk_weight=risk_weight,
        allow_hazards=allow_hazards,
    )
    grid.validate_start_and_goal(start, goal, allow_hazards=config.allow_hazards)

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
            algorithm="dijkstra",
            strategy=config.strategy.value,
            movement_cost=0.0,
            risk_cost=0.0,
            total_cost=0.0,
            total_risk_score=0.0,
        )

    priority_queue: List[Tuple[float, int, Coord]] = []
    counter = 0
    heapq.heappush(priority_queue, (0.0, counter, start))

    came_from: Dict[Coord, Coord] = {}
    dist_scores: Dict[Coord, float] = {start: 0.0}
    mov_scores: Dict[Coord, float] = {start: 0.0}
    risk_cost_scores: Dict[Coord, float] = {start: 0.0}
    raw_risk_scores: Dict[Coord, float] = {start: 0.0}
    visited: Set[Coord] = set()
    discovered_set: Set[Coord] = {start}
    expanded_count = 0

    while priority_queue:
        current_dist, _, current = heapq.heappop(priority_queue)

        if current in visited:
            continue

        if current == goal:
            path = reconstruct_path(came_from, current)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            total = round(current_dist, 6)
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
                algorithm="dijkstra",
                strategy=config.strategy.value,
                movement_cost=round(mov_scores[current], 6),
                risk_cost=round(risk_cost_scores[current], 6),
                total_cost=total,
                total_risk_score=round(raw_risk_scores[current], 6),
            )

        visited.add(current)
        expanded_count += 1

        neighbors = grid.get_neighbors(
            current[0],
            current[1],
            config.movement_mode,
            allow_hazards=config.allow_hazards,
        )
        for neighbor, step_mov in neighbors:
            if neighbor in visited:
                continue

            _, step_risk_cost, raw_risk = compute_step_cost(
                grid, neighbor, step_mov, config
            )
            tentative_dist = current_dist + step_mov + step_risk_cost

            if tentative_dist < dist_scores.get(neighbor, float("inf")):
                came_from[neighbor] = current
                dist_scores[neighbor] = tentative_dist
                mov_scores[neighbor] = mov_scores[current] + step_mov
                risk_cost_scores[neighbor] = risk_cost_scores[current] + step_risk_cost
                raw_risk_scores[neighbor] = raw_risk_scores[current] + raw_risk

                counter += 1
                heapq.heappush(priority_queue, (tentative_dist, counter, neighbor))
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
        algorithm="dijkstra",
        strategy=config.strategy.value,
    )
