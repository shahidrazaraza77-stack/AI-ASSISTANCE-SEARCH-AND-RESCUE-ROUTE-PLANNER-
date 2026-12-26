"""Phase 5 unit tests for risk-aware routing, Dijkstra, and A* comparison."""

import math
import pytest

from app.algorithms.astar import astar_search
from app.algorithms.comparison import compare_algorithms
from app.algorithms.cost_model import RouteStrategy, build_routing_config
from app.algorithms.dijkstra import dijkstra_search
from app.algorithms.grid import (
    CELL_BLOCKED,
    DIAGONAL_COST,
    RISK_LEVELS,
    Grid,
    MovementMode,
)


def _assert_no_blocked_cells(grid: Grid, path: list[list[int]]) -> None:
    for r, c in path:
        assert grid.in_bounds(r, c)
        assert grid.get_cell(r, c) != CELL_BLOCKED


def test_shortest_route_without_hazards():
    grid = Grid(width=5, height=5)
    res = astar_search(grid, (0, 0), (4, 4), strategy=RouteStrategy.SHORTEST)
    assert res.success is True
    assert res.risk_cost == 0.0
    assert res.total_risk_score == 0.0
    assert math.isclose(res.total_cost, 4.0 * DIAGONAL_COST, rel_tol=1e-6)


def test_route_avoids_high_risk_cells():
    # Direct row 0 has critical hazard at (0, 2); detour via row 1 is safer
    grid = Grid(width=5, height=3, hazards=[(0, 2, RISK_LEVELS["critical"])])
    shortest = astar_search(
        grid, (0, 0), (0, 4), MovementMode.FOUR_DIRECTIONAL, RouteStrategy.SHORTEST
    )
    safest = astar_search(
        grid, (0, 0), (0, 4), MovementMode.FOUR_DIRECTIONAL, RouteStrategy.SAFEST
    )
    assert shortest.success and safest.success
    assert [0, 2] in shortest.path
    assert [0, 2] not in safest.path
    assert safest.total_risk_score == 0.0
    assert safest.movement_cost > shortest.movement_cost


def test_balanced_route_and_risk_score():
    # Row 0 has a low risk cell (1.0) at (0, 2); detour via row 1 adds 2.0 movement cost.
    # With risk_weight=1.0, balanced prefers row 0 (total=4+1=5 vs detour=6).
    # With risk_weight=5.0, balanced detours around (0, 2) (detour=6 vs 4+5=9).
    grid = Grid(width=5, height=3, hazards=[(0, 2, RISK_LEVELS["low"])])
    low_weight = astar_search(
        grid,
        (0, 0),
        (0, 4),
        MovementMode.FOUR_DIRECTIONAL,
        RouteStrategy.BALANCED,
        risk_weight=1.0,
    )
    high_weight = astar_search(
        grid,
        (0, 0),
        (0, 4),
        MovementMode.FOUR_DIRECTIONAL,
        RouteStrategy.BALANCED,
        risk_weight=5.0,
    )
    assert [0, 2] in low_weight.path
    assert math.isclose(low_weight.total_cost, 5.0)
    assert [0, 2] not in high_weight.path
    assert math.isclose(high_weight.total_cost, 6.0)


def test_multiple_hazard_severities():
    # Top path has critical (10.0); middle has medium (3.0); bottom is blocked
    grid = Grid(
        width=5,
        height=3,
        obstacles=[(2, 2)],
        hazards=[
            (0, 2, RISK_LEVELS["critical"]),
            (1, 2, RISK_LEVELS["medium"]),
        ],
    )
    res = astar_search(
        grid, (1, 0), (1, 4), MovementMode.FOUR_DIRECTIONAL, RouteStrategy.SAFEST
    )
    assert res.success is True
    assert [1, 2] in res.path
    assert [0, 2] not in res.path
    assert res.total_risk_score == 3.0


def test_allow_hazards_false_treats_hazards_as_impassable():
    grid = Grid(width=3, height=3, hazards=[(0, 1, 5.0), (1, 0, 5.0), (1, 1, 5.0)])
    res = astar_search(
        grid,
        (0, 0),
        (2, 2),
        MovementMode.EIGHT_DIRECTIONAL,
        RouteStrategy.SAFEST,
        allow_hazards=False,
    )
    assert res.success is False
    assert res.path == []


def test_risk_aware_four_and_eight_directional():
    grid = Grid(width=4, height=4, hazards=[(1, 1, RISK_LEVELS["high"])])
    res4 = astar_search(
        grid, (0, 0), (2, 2), MovementMode.FOUR_DIRECTIONAL, RouteStrategy.SAFEST
    )
    res8 = astar_search(
        grid, (0, 0), (2, 2), MovementMode.EIGHT_DIRECTIONAL, RouteStrategy.SAFEST
    )
    assert res4.success and res8.success
    assert [1, 1] not in res4.path
    assert [1, 1] not in res8.path


def test_dijkstra_empty_grid_and_obstacles():
    empty = Grid(width=5, height=5)
    res_empty = dijkstra_search(empty, (0, 0), (4, 4), MovementMode.EIGHT_DIRECTIONAL)
    assert res_empty.success is True
    assert res_empty.algorithm == "dijkstra"
    assert math.isclose(res_empty.total_cost, 4.0 * DIAGONAL_COST, rel_tol=1e-6)

    blocked = Grid(width=5, height=5, obstacles=[(r, 2) for r in range(5)])
    res_blocked = dijkstra_search(blocked, (0, 0), (4, 4))
    assert res_blocked.success is False


def test_dijkstra_diagonal_corner_cutting_prevention():
    grid = Grid(width=3, height=3, obstacles=[(0, 1), (1, 0)])
    res = dijkstra_search(grid, (0, 0), (1, 1), MovementMode.EIGHT_DIRECTIONAL)
    assert res.success is False


def test_astar_vs_dijkstra_optimal_cost_equality():
    grid = Grid(
        width=7,
        height=6,
        obstacles=[(1, 2), (2, 2), (3, 2), (4, 4)],
        hazards=[
            (0, 3, RISK_LEVELS["high"]),
            (4, 2, RISK_LEVELS["medium"]),
            (3, 4, RISK_LEVELS["low"]),
        ],
    )
    for mode in (MovementMode.FOUR_DIRECTIONAL, MovementMode.EIGHT_DIRECTIONAL):
        for strategy in (
            RouteStrategy.SHORTEST,
            RouteStrategy.BALANCED,
            RouteStrategy.SAFEST,
        ):
            comp = compare_algorithms(
                grid=grid,
                start=(0, 0),
                goal=(5, 6),
                movement_mode=mode,
                strategy=strategy,
            )
            assert comp.optimal_costs_match is True
            assert comp.astar_result.success is True
            assert comp.dijkstra_result.success is True
            _assert_no_blocked_cells(grid, comp.astar_result.path)
            _assert_no_blocked_cells(grid, comp.dijkstra_result.path)


def test_starting_cell_risk_not_charged():
    # Even if start cell has a hazard score, entering start does not add risk penalty
    grid = Grid(width=3, height=1, hazards=[(0, 0, RISK_LEVELS["critical"])])
    res = astar_search(
        grid, (0, 0), (0, 2), MovementMode.FOUR_DIRECTIONAL, RouteStrategy.SAFEST
    )
    assert res.success is True
    assert res.total_risk_score == 0.0
    assert res.risk_cost == 0.0


def test_invalid_risk_weight_and_hazard_validation():
    with pytest.raises(ValueError, match="non-negative"):
        build_routing_config(strategy=RouteStrategy.BALANCED, risk_weight=-1.0)

    grid = Grid(width=3, height=3, obstacles=[(1, 1)])
    with pytest.raises(ValueError, match="non-negative"):
        grid.add_hazard(0, 1, risk_score=-2.0)

    with pytest.raises(ValueError, match="blocked"):
        grid.add_hazard(1, 1, risk_score=3.0)


def test_zero_risk_backward_compatibility():
    grid = Grid(width=4, height=4, obstacles=[(1, 1)])
    p4_style = astar_search(grid, (0, 0), (3, 3))
    p5_style = astar_search(
        grid, (0, 0), (3, 3), strategy=RouteStrategy.SHORTEST, risk_weight=0.0
    )
    assert p4_style.path == p5_style.path
    assert math.isclose(p4_style.path_cost, p5_style.total_cost)
