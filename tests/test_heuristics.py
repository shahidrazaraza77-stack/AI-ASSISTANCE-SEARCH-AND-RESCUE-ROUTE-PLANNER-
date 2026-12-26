"""Unit tests for admissible heuristic functions."""

import math
import pytest

from app.algorithms.grid import MovementMode
from app.algorithms.heuristics import (
    get_heuristic,
    manhattan_distance,
    octile_distance,
)


def test_manhattan_distance():
    assert manhattan_distance((0, 0), (0, 0)) == 0.0
    assert manhattan_distance((0, 0), (3, 4)) == 7.0
    assert manhattan_distance((4, 2), (1, 5)) == 6.0


def test_octile_distance():
    assert octile_distance((0, 0), (0, 0)) == 0.0
    assert math.isclose(octile_distance((0, 0), (3, 3)), 3.0 * math.sqrt(2.0))
    assert math.isclose(octile_distance((0, 0), (2, 4)), 2.0 * math.sqrt(2.0) + 2.0)


def test_get_heuristic_selection():
    h4 = get_heuristic(MovementMode.FOUR_DIRECTIONAL)
    h8 = get_heuristic(MovementMode.EIGHT_DIRECTIONAL)
    assert h4((0, 0), (2, 3)) == 5.0
    assert math.isclose(h8((0, 0), (2, 3)), 2.0 * math.sqrt(2.0) + 1.0)


def test_get_heuristic_invalid_mode():
    with pytest.raises(ValueError):
        get_heuristic("knight-move")
