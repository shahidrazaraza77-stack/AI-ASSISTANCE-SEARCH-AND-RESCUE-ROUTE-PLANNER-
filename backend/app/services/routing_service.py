"""Service layer bridging FastAPI route endpoints with pathfinding algorithms."""

from __future__ import annotations

from typing import List, Optional

from app.algorithms import (
    CELL_BLOCKED,
    CELL_HAZARD,
    AStarResult,
    Grid,
    MovementMode,
    astar_search,
    compare_algorithms,
    dijkstra_search,
    parse_movement_mode,
)
from app.schemas.route import (
    GeoBoundsSchema,
    MultiVictimRequest,
    MultiVictimResponse,
    RouteCompareRequest,
    RouteCompareResponse,
    RoutePlanRequest,
    RoutePlanResponse,
    RouteRerouteRequest,
    RouteRerouteResponse,
    RouteSegmentResponse,
    UnreachableVictimInfo,
)
from app.utils.geo import GeoBoundingBox, grid_to_geo


def _convert_path_to_geo(
    path: List[List[int]],
    geo_bounds: Optional[GeoBoundsSchema],
    width: int,
    height: int,
) -> Optional[List[List[float]]]:
    """Convert grid [row, col] path into approximate [lat, lng] coordinates."""
    if geo_bounds is None or not path:
        return None
    bounds = GeoBoundingBox(
        min_lat=geo_bounds.min_lat,
        max_lat=geo_bounds.max_lat,
        min_lng=geo_bounds.min_lng,
        max_lng=geo_bounds.max_lng,
    )
    return [list(grid_to_geo(r, c, bounds, width, height)) for r, c in path]


def _to_route_response(
    result: AStarResult,
    start: tuple[int, int],
    goal: tuple[int, int],
    geo_bounds: Optional[GeoBoundsSchema],
    width: int,
    height: int,
) -> RoutePlanResponse:
    """Map an AStarResult dataclass into a RoutePlanResponse Pydantic model."""
    return RoutePlanResponse(
        success=result.success,
        algorithm=result.algorithm,
        strategy=result.strategy,
        movement_mode=result.movement_mode,
        start=[start[0], start[1]],
        goal=[goal[0], goal[1]],
        path=result.path,
        geo_path=_convert_path_to_geo(result.path, geo_bounds, width, height),
        movement_cost=result.movement_cost,
        risk_cost=result.risk_cost,
        total_risk_score=result.total_risk_score,
        total_cost=result.total_cost,
        path_length=result.path_length,
        explored_nodes=result.explored_nodes,
        expanded_nodes=result.expanded_nodes,
        execution_time_ms=result.execution_time_ms,
        message=result.message,
    )


def plan_route(request: RoutePlanRequest) -> RoutePlanResponse:
    """Execute A* or Dijkstra on the validated request grid."""
    grid = Grid.from_matrix(request.grid, risk_matrix=request.risk_matrix)
    search_fn = astar_search if request.algorithm == "astar" else dijkstra_search

    result = search_fn(
        grid=grid,
        start=request.start,
        goal=request.goal,
        movement_mode=request.movement_mode,
        strategy=request.strategy,
        risk_weight=request.risk_weight,
        allow_hazards=request.allow_hazards,
    )
    return _to_route_response(
        result=result,
        start=request.start,
        goal=request.goal,
        geo_bounds=request.geo_bounds,
        width=grid.width,
        height=grid.height,
    )


def compare_routes(request: RouteCompareRequest) -> RouteCompareResponse:
    """Compare A* and Dijkstra on identical grid, movement, and risk settings."""
    grid = Grid.from_matrix(request.grid, risk_matrix=request.risk_matrix)
    comp = compare_algorithms(
        grid=grid,
        start=request.start,
        goal=request.goal,
        movement_mode=request.movement_mode,
        strategy=request.strategy,
        risk_weight=request.risk_weight,
        allow_hazards=request.allow_hazards,
    )
    return RouteCompareResponse(
        astar=_to_route_response(
            comp.astar_result,
            request.start,
            request.goal,
            request.geo_bounds,
            grid.width,
            grid.height,
        ),
        dijkstra=_to_route_response(
            comp.dijkstra_result,
            request.start,
            request.goal,
            request.geo_bounds,
            grid.width,
            grid.height,
        ),
        optimal_costs_match=comp.optimal_costs_match,
        explored_nodes_diff=comp.explored_nodes_diff,
        expanded_nodes_diff=comp.expanded_nodes_diff,
        execution_time_diff_ms=comp.execution_time_diff_ms,
    )


def _check_original_path_validity(
    grid: Grid,
    original_path: List[List[int]],
    start: tuple[int, int],
    goal: tuple[int, int],
    movement_mode: str,
    allow_hazards: bool,
) -> List[str]:
    """Inspect whether an existing path remains valid on the updated grid."""
    reasons: List[str] = []
    if not original_path:
        reasons.append("Original path is empty.")
        return reasons

    if tuple(original_path[0]) != start:
        reasons.append("Start coordinate changed.")
    if tuple(original_path[-1]) != goal:
        reasons.append("Goal coordinate changed.")

    mode = parse_movement_mode(movement_mode)
    for idx, cell in enumerate(original_path):
        r, c = cell[0], cell[1]
        if not grid.in_bounds(r, c):
            reasons.append(f"Cell {cell} is out of bounds.")
            continue
        cell_type = grid.get_cell(r, c)
        if cell_type == CELL_BLOCKED:
            reasons.append(f"Cell {cell} is now blocked.")
        elif cell_type == CELL_HAZARD and not allow_hazards:
            reasons.append(f"Cell {cell} is a disallowed hazard.")

        if idx > 0 and mode == MovementMode.EIGHT_DIRECTIONAL:
            pr, pc = original_path[idx - 1]
            dr, dc = r - pr, c - pc
            if abs(dr) == 1 and abs(dc) == 1:
                if not (
                    grid.is_walkable(pr + dr, pc, allow_hazards=allow_hazards)
                    and grid.is_walkable(pr, pc + dc, allow_hazards=allow_hazards)
                ):
                    reasons.append(
                        f"Diagonal step {original_path[idx - 1]} -> {cell} is blocked by corner-cutting rule."
                    )

    return reasons


def reroute(request: RouteRerouteRequest) -> RouteRerouteResponse:
    """Detect invalidation of an original path and recalculate an updated route."""
    grid = Grid.from_matrix(request.grid, risk_matrix=request.risk_matrix)
    invalidation_reasons = _check_original_path_validity(
        grid=grid,
        original_path=request.original_path,
        start=request.start,
        goal=request.goal,
        movement_mode=request.movement_mode,
        allow_hazards=request.allow_hazards,
    )
    original_valid = len(invalidation_reasons) == 0

    updated = plan_route(request)
    cost_diff = (
        round(updated.total_cost - request.original_total_cost, 6)
        if request.original_total_cost is not None and updated.success
        else None
    )
    length_diff = (
        updated.path_length - max(0, len(request.original_path) - 1)
        if updated.success
        else 0
    )

    return RouteRerouteResponse(
        rerouted=updated.success,
        original_path_valid=original_valid,
        invalidation_reasons=invalidation_reasons,
        original_path=request.original_path,
        updated_route=updated,
        cost_difference=cost_diff,
        length_difference=length_diff,
    )


_PRIORITY_RANK = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}


def plan_multi_victim_route(request: MultiVictimRequest) -> MultiVictimResponse:
    """Plan a multi-victim rescue route using a nearest-neighbor or priority-first heuristic."""
    grid = Grid.from_matrix(request.grid, risk_matrix=request.risk_matrix)
    grid.validate_coord(request.start[0], request.start[1], label="Start")
    if not grid.is_walkable(
        request.start[0], request.start[1], allow_hazards=request.allow_hazards
    ):
        raise ValueError(f"Start position {request.start} is not traversable.")

    search_fn = astar_search if request.algorithm == "astar" else dijkstra_search

    candidates = []
    unreachable: List[UnreachableVictimInfo] = []

    for v in request.victims:
        r, c = v.coord
        if not grid.in_bounds(r, c):
            unreachable.append(
                UnreachableVictimInfo(
                    id=v.id,
                    label=v.label,
                    coord=[r, c],
                    reason="Coordinates are out of grid bounds.",
                )
            )
        elif not grid.is_walkable(r, c, allow_hazards=request.allow_hazards):
            unreachable.append(
                UnreachableVictimInfo(
                    id=v.id,
                    label=v.label,
                    coord=[r, c],
                    reason="Victim cell is blocked or a disallowed hazard.",
                )
            )
        else:
            candidates.append(v)

    if request.ordering_strategy == "priority_first":
        candidates.sort(key=lambda v: _PRIORITY_RANK.get(v.priority, 99))

    current_pos = request.start
    visiting_order: List[str] = []
    segments: List[RouteSegmentResponse] = []
    remaining = list(candidates)

    while remaining:
        if request.ordering_strategy == "priority_first":
            target = remaining.pop(0)
            res = search_fn(
                grid=grid,
                start=current_pos,
                goal=target.coord,
                movement_mode=request.movement_mode,
                strategy=request.strategy,
                risk_weight=request.risk_weight,
                allow_hazards=request.allow_hazards,
            )
            if not res.success:
                unreachable.append(
                    UnreachableVictimInfo(
                        id=target.id,
                        label=target.label,
                        coord=[target.coord[0], target.coord[1]],
                        reason="No traversable path from current rescue position.",
                    )
                )
                continue
        else:
            best_idx = None
            best_res = None
            for idx, cand in enumerate(remaining):
                res = search_fn(
                    grid=grid,
                    start=current_pos,
                    goal=cand.coord,
                    movement_mode=request.movement_mode,
                    strategy=request.strategy,
                    risk_weight=request.risk_weight,
                    allow_hazards=request.allow_hazards,
                )
                if res.success:
                    if best_res is None or (
                        res.total_cost,
                        _PRIORITY_RANK.get(cand.priority, 99),
                    ) < (
                        best_res.total_cost,
                        _PRIORITY_RANK.get(remaining[best_idx].priority, 99),
                    ):
                        best_idx = idx
                        best_res = res

            if best_idx is None or best_res is None:
                for rem in remaining:
                    unreachable.append(
                        UnreachableVictimInfo(
                            id=rem.id,
                            label=rem.label,
                            coord=[rem.coord[0], rem.coord[1]],
                            reason="No traversable path from current rescue position.",
                        )
                    )
                break

            target = remaining.pop(best_idx)
            res = best_res

        visiting_order.append(target.id)
        geo_seg = _convert_path_to_geo(
            res.path, request.geo_bounds, grid.width, grid.height
        )
        segments.append(
            RouteSegmentResponse(
                from_coord=[current_pos[0], current_pos[1]],
                to_coord=[target.coord[0], target.coord[1]],
                target_id=target.id,
                target_label=target.label,
                path=res.path,
                geo_path=geo_seg,
                movement_cost=res.movement_cost,
                risk_cost=res.risk_cost,
                total_risk_score=res.total_risk_score,
                total_cost=res.total_cost,
                path_length=res.path_length,
                explored_nodes=res.explored_nodes,
            )
        )
        current_pos = target.coord

    # Optional final destination or return-to-base leg
    final_goal = (
        request.start
        if request.return_to_base
        else request.final_destination
    )
    if final_goal is not None and segments:
        if grid.in_bounds(final_goal[0], final_goal[1]) and grid.is_walkable(
            final_goal[0], final_goal[1], allow_hazards=request.allow_hazards
        ):
            final_res = search_fn(
                grid=grid,
                start=current_pos,
                goal=final_goal,
                movement_mode=request.movement_mode,
                strategy=request.strategy,
                risk_weight=request.risk_weight,
                allow_hazards=request.allow_hazards,
            )
            if final_res.success:
                label = "Base (Return)" if request.return_to_base else "Final Destination"
                segments.append(
                    RouteSegmentResponse(
                        from_coord=[current_pos[0], current_pos[1]],
                        to_coord=[final_goal[0], final_goal[1]],
                        target_id="BASE" if request.return_to_base else "DESTINATION",
                        target_label=label,
                        path=final_res.path,
                        geo_path=_convert_path_to_geo(
                            final_res.path, request.geo_bounds, grid.width, grid.height
                        ),
                        movement_cost=final_res.movement_cost,
                        risk_cost=final_res.risk_cost,
                        total_risk_score=final_res.total_risk_score,
                        total_cost=final_res.total_cost,
                        path_length=final_res.path_length,
                        explored_nodes=final_res.explored_nodes,
                    )
                )

    combined_path: List[List[int]] = []
    for seg in segments:
        if not combined_path:
            combined_path.extend(seg.path)
        else:
            combined_path.extend(seg.path[1:])

    combined_geo_path = _convert_path_to_geo(
        combined_path, request.geo_bounds, grid.width, grid.height
    )

    total_mov = round(sum(s.movement_cost for s in segments), 6)
    total_risk_cost = round(sum(s.risk_cost for s in segments), 6)
    total_raw_risk = round(sum(s.total_risk_score for s in segments), 6)
    total_cost = round(sum(s.total_cost for s in segments), 6)
    total_len = sum(s.path_length for s in segments)
    total_explored = sum(s.explored_nodes for s in segments)

    return MultiVictimResponse(
        success=len(segments) > 0,
        algorithm=request.algorithm,
        strategy=request.strategy,
        ordering_strategy=request.ordering_strategy,
        movement_mode=parse_movement_mode(request.movement_mode).value,
        visiting_order=visiting_order,
        segments=segments,
        combined_path=combined_path,
        combined_geo_path=combined_geo_path,
        unreachable_victims=unreachable,
        total_movement_cost=total_mov,
        total_risk_cost=total_risk_cost,
        total_risk_score=total_raw_risk,
        total_cost=total_cost,
        total_path_length=total_len,
        total_explored_nodes=total_explored,
        note=(
            "Heuristic multi-victim ordering (nearest_neighbor or priority_first) "
            "plans segment-by-segment; it does not guarantee globally optimal multi-stop routing."
        ),
    )
