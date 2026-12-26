"""Comprehensive unit tests for the A* pathfinding engine and geo-grid mapping."""

import math
import pytest

from app.algorithms.astar import astar_search
from app.algorithms.grid import DIAGONAL_COST, Grid, MovementMode
from app.utils.geo import GeoBoundingBox, geo_to_grid, grid_to_geo


def _assert_valid_path(grid: Grid, path: list[list[int]], start: tuple[int, int], goal: tuple[int, int]):
    assert len(path) >= 1
    assert tuple(path[0]) == start
    assert tuple(path[-1]) == goal
    for r, c in path:
        assert grid.in_bounds(r, c)
        assert grid.is_walkable(r, c)


def test_empty_grid_eight_directional():
    grid = Grid(width=5, height=5)
    res = astar_search(grid, (0, 0), (4, 4), MovementMode.EIGHT_DIRECTIONAL)
    assert res.success is True
    _assert_valid_path(grid, res.path, (0, 0), (4, 4))
    assert res.path_length == 4
    assert math.isclose(res.path_cost, 4.0 * DIAGONAL_COST, rel_tol=1e-6)


def test_straight_path_four_directional():
    grid = Grid(width=6, height=3)
    res = astar_search(grid, (1, 0), (1, 5), MovementMode.FOUR_DIRECTIONAL)
    assert res.success is True
    _assert_valid_path(grid, res.path, (1, 0), (1, 5))
    assert res.path_length == 5
    assert math.isclose(res.path_cost, 5.0)


def test_path_with_one_obstacle():
    grid = Grid(width=5, height=5, obstacles=[(1, 2)])
    res = astar_search(grid, (1, 0), (1, 4), MovementMode.FOUR_DIRECTIONAL)
    assert res.success is True
    _assert_valid_path(grid, res.path, (1, 0), (1, 4))
    assert [1, 2] not in res.path
    assert math.isclose(res.path_cost, 6.0)


def test_path_with_multiple_obstacles():
    matrix = [
        [0, 0, 0, 0, 0],
        [0, 1, 1, 0, 0],
        [0, 0, 0, 0, 0],
        [0, 1, 0, 1, 0],
        [0, 0, 0, 0, 0],
    ]
    grid = Grid.from_matrix(matrix)
    res = astar_search(grid, (0, 0), (4, 4), MovementMode.EIGHT_DIRECTIONAL)
    assert res.success is True
    _assert_valid_path(grid, res.path, (0, 0), (4, 4))
    assert res.explored_nodes >= len(res.path)


def test_completely_blocked_destination():
    grid = Grid(width=4, height=4, obstacles=[(3, 3)])
    with pytest.raises(ValueError, match="Goal position"):
        astar_search(grid, (0, 0), (3, 3))


def test_blocked_starting_position():
    grid = Grid(width=4, height=4, obstacles=[(0, 0)])
    with pytest.raises(ValueError, match="Start position"):
        astar_search(grid, (0, 0), (3, 3))


def test_start_equals_destination():
    grid = Grid(width=4, height=4)
    res = astar_search(grid, (2, 2), (2, 2))
    assert res.success is True
    assert res.path == [[2, 2]]
    assert res.path_cost == 0.0
    assert res.path_length == 0


def test_out_of_bounds_start():
    grid = Grid(width=4, height=4)
    with pytest.raises(ValueError, match="Start"):
        astar_search(grid, (-1, 0), (2, 2))


def test_out_of_bounds_goal():
    grid = Grid(width=4, height=4)
    with pytest.raises(ValueError, match="Goal"):
        astar_search(grid, (0, 0), (4, 2))


def test_four_directional_vs_eight_directional_cost():
    grid = Grid(width=4, height=4)
    res4 = astar_search(grid, (0, 0), (3, 3), MovementMode.FOUR_DIRECTIONAL)
    res8 = astar_search(grid, (0, 0), (3, 3), MovementMode.EIGHT_DIRECTIONAL)
    assert res4.success and res8.success
    assert math.isclose(res4.path_cost, 6.0)
    assert math.isclose(res8.path_cost, 3.0 * DIAGONAL_COST, rel_tol=1e-6)
    assert res8.path_cost < res4.path_cost


def test_diagonal_corner_cutting_blocked_in_astar():
    # Wall blocks (0,1) and (1,0); path from (0,0) to (1,1) is unreachable without corner-cutting
    grid = Grid(width=3, height=3, obstacles=[(0, 1), (1, 0)])
    res = astar_search(grid, (0, 0), (1, 1), MovementMode.EIGHT_DIRECTIONAL)
    assert res.success is False
    assert res.path == []


def test_no_available_path():
    # Vertical wall completely splits 5x5 grid at col 2
    obstacles = [(r, 2) for r in range(5)]
    grid = Grid(width=5, height=5, obstacles=obstacles)
    res = astar_search(grid, (0, 0), (4, 4), MovementMode.EIGHT_DIRECTIONAL)
    assert res.success is False
    assert res.path == []
    assert "unreachable" in res.message.lower()


def test_invalid_movement_mode_in_astar():
    grid = Grid(width=3, height=3)
    with pytest.raises(ValueError, match="Unsupported movement mode"):
        astar_search(grid, (0, 0), (2, 2), movement_mode="diagonal-only")


def test_different_rectangular_grid_dimensions():
    grid = Grid(width=12, height=4)
    res = astar_search(grid, (0, 0), (3, 11), MovementMode.FOUR_DIRECTIONAL)
    assert res.success is True
    _assert_valid_path(grid, res.path, (0, 0), (3, 11))
    assert math.isclose(res.path_cost, 14.0)


def test_geo_to_grid_and_back():
    bounds = GeoBoundingBox(min_lat=30.30, max_lat=30.34, min_lng=78.01, max_lng=78.05)
    # Northwest corner maps to (0, 0)
    assert geo_to_grid(30.34, 78.01, bounds, width=10, height=10) == (0, 0)
    # Southeast corner maps to (9, 9)
    assert geo_to_grid(30.30, 78.05, bounds, width=10, height=10) == (9, 9)

    lat, lng = grid_to_geo(0, 0, bounds, width=10, height=10)
    assert bounds.contains(lat, lng)
    assert geo_to_grid(lat, lng, bounds, width=10, height=10) == (0, 0)

    # Out-of-bounds geo coordinate raises ValueError
    with pytest.raises(ValueError):
        geo_to_grid(31.00, 78.02, bounds, width=10, height=10)
