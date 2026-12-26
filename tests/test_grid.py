"""Unit tests for 2D Grid representation and movement-model neighbors."""

import math
import pytest

from app.algorithms.grid import (
    CELL_BLOCKED,
    CELL_WALKABLE,
    DIAGONAL_COST,
    ORTHOGONAL_COST,
    Grid,
    MovementMode,
    parse_movement_mode,
)


def test_grid_dimensions_and_bounds():
    grid = Grid(width=6, height=4)
    assert grid.width == 6
    assert grid.height == 4
    assert grid.in_bounds(0, 0)
    assert grid.in_bounds(3, 5)
    assert not grid.in_bounds(-1, 0)
    assert not grid.in_bounds(4, 0)
    assert not grid.in_bounds(0, 6)


@pytest.mark.parametrize("width,height", [(0, 5), (5, 0), (-3, 4), (4, -1)])
def test_invalid_grid_dimensions(width, height):
    with pytest.raises(ValueError):
        Grid(width=width, height=height)


def test_add_and_remove_obstacles():
    grid = Grid(width=4, height=4)
    grid.add_obstacle(1, 2)
    assert grid.get_cell(1, 2) == CELL_BLOCKED
    assert not grid.is_walkable(1, 2)

    grid.remove_obstacle(1, 2)
    assert grid.get_cell(1, 2) == CELL_WALKABLE
    assert grid.is_walkable(1, 2)


def test_invalid_obstacle_position():
    grid = Grid(width=3, height=3)
    with pytest.raises(ValueError):
        grid.add_obstacle(3, 0)
    with pytest.raises(ValueError):
        grid.remove_obstacle(0, -1)


def test_four_vs_eight_directional_neighbors():
    grid = Grid(width=3, height=3)
    n4 = grid.get_neighbors(1, 1, MovementMode.FOUR_DIRECTIONAL)
    assert len(n4) == 4
    assert all(cost == ORTHOGONAL_COST for _, cost in n4)

    n8 = grid.get_neighbors(1, 1, MovementMode.EIGHT_DIRECTIONAL)
    assert len(n8) == 8
    diag_costs = [cost for (r, c), cost in n8 if r != 1 and c != 1]
    assert len(diag_costs) == 4
    assert all(math.isclose(c, DIAGONAL_COST) for c in diag_costs)


def test_diagonal_corner_cutting_prevented():
    # Block (0, 1) and (1, 0) around (0, 0); (1, 1) must NOT be reachable diagonally from (0, 0)
    grid = Grid(width=3, height=3, obstacles=[(0, 1), (1, 0)])
    n8 = grid.get_neighbors(0, 0, MovementMode.EIGHT_DIRECTIONAL)
    coords = [coord for coord, _ in n8]
    assert (1, 1) not in coords


def test_invalid_movement_mode():
    with pytest.raises(ValueError):
        parse_movement_mode("hexagonal")
