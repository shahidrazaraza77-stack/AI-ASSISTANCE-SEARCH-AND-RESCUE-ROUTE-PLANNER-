"""2D Grid representation, risk scores, and movement-model utilities."""

from __future__ import annotations

import math
from enum import Enum
from typing import Iterable, List, Sequence, Tuple

Coord = Tuple[int, int]

CELL_WALKABLE = 0
CELL_BLOCKED = 1
CELL_HAZARD = 2

DIAGONAL_COST = math.sqrt(2.0)
ORTHOGONAL_COST = 1.0

# Configurable demonstration risk scores (not measured real-world probabilities)
RISK_LEVELS = {
    "none": 0.0,
    "low": 1.0,
    "medium": 3.0,
    "high": 6.0,
    "critical": 10.0,
}

_CARDINAL_DIRS: Tuple[Coord, ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
_DIAGONAL_DIRS: Tuple[Coord, ...] = ((-1, -1), (-1, 1), (1, -1), (1, 1))


class MovementMode(str, Enum):
    """Supported grid movement models."""

    FOUR_DIRECTIONAL = "4-directional"
    EIGHT_DIRECTIONAL = "8-directional"


def parse_movement_mode(mode: str | MovementMode) -> MovementMode:
    """Normalize and validate a movement mode string or enum."""
    if isinstance(mode, MovementMode):
        return mode
    if not isinstance(mode, str):
        raise ValueError(f"Invalid movement mode: {mode!r}")

    normalized = mode.strip().lower()
    aliases = {
        "4": MovementMode.FOUR_DIRECTIONAL,
        "4-dir": MovementMode.FOUR_DIRECTIONAL,
        "4-directional": MovementMode.FOUR_DIRECTIONAL,
        "four": MovementMode.FOUR_DIRECTIONAL,
        "four_directional": MovementMode.FOUR_DIRECTIONAL,
        "8": MovementMode.EIGHT_DIRECTIONAL,
        "8-dir": MovementMode.EIGHT_DIRECTIONAL,
        "8-directional": MovementMode.EIGHT_DIRECTIONAL,
        "eight": MovementMode.EIGHT_DIRECTIONAL,
        "eight_directional": MovementMode.EIGHT_DIRECTIONAL,
    }
    if normalized not in aliases:
        raise ValueError(
            f"Unsupported movement mode {mode!r}. Expected '4-directional' or '8-directional'."
        )
    return aliases[normalized]


class Grid:
    """Two-dimensional grid representing walkable, blocked, and risk-scored hazard cells."""

    def __init__(
        self,
        width: int,
        height: int,
        obstacles: Iterable[Coord] | None = None,
        hazards: Iterable[Tuple[int, int, float]] | None = None,
    ) -> None:
        if not isinstance(width, int) or not isinstance(height, int):
            raise ValueError("Grid width and height must be integers.")
        if width <= 0 or height <= 0:
            raise ValueError("Grid width and height must be positive integers.")

        self.width = width
        self.height = height
        self._cells: List[List[int]] = [
            [CELL_WALKABLE for _ in range(width)] for _ in range(height)
        ]
        self._risk_scores: List[List[float]] = [
            [0.0 for _ in range(width)] for _ in range(height)
        ]

        if obstacles is not None:
            for row, col in obstacles:
                self.add_obstacle(row, col)

        if hazards is not None:
            for row, col, risk_score in hazards:
                self.add_hazard(row, col, risk_score)

    @classmethod
    def from_matrix(
        cls,
        matrix: Sequence[Sequence[int]],
        risk_matrix: Sequence[Sequence[float]] | None = None,
    ) -> "Grid":
        """Construct a Grid from a 2D cell matrix and optional 2D risk score matrix."""
        if not matrix or not matrix[0]:
            raise ValueError("Grid matrix must be non-empty.")

        height = len(matrix)
        width = len(matrix[0])
        grid = cls(width=width, height=height)

        for r, row in enumerate(matrix):
            if len(row) != width:
                raise ValueError("All rows in grid matrix must have equal length.")
            for c, value in enumerate(row):
                if value not in (CELL_WALKABLE, CELL_BLOCKED, CELL_HAZARD):
                    raise ValueError(f"Invalid cell value {value!r} at ({r}, {c}).")
                grid._cells[r][c] = value
                if value == CELL_HAZARD:
                    grid._risk_scores[r][c] = RISK_LEVELS["medium"]

        if risk_matrix is not None:
            if len(risk_matrix) != height:
                raise ValueError("Risk matrix height must match grid matrix height.")
            for r, r_row in enumerate(risk_matrix):
                if len(r_row) != width:
                    raise ValueError("Risk matrix width must match grid matrix width.")
                for c, score in enumerate(r_row):
                    if score < 0:
                        raise ValueError(f"Risk score cannot be negative at ({r}, {c}).")
                    grid._risk_scores[r][c] = float(score)

        return grid

    def in_bounds(self, row: int, col: int) -> bool:
        """Return True if (row, col) is inside grid boundaries."""
        return 0 <= row < self.height and 0 <= col < self.width

    def validate_coord(self, row: int, col: int, label: str = "Coordinate") -> None:
        """Raise ValueError if (row, col) is out of bounds."""
        if not self.in_bounds(row, col):
            raise ValueError(
                f"{label} ({row}, {col}) is out of bounds for grid {self.height}x{self.width}."
            )

    def get_cell(self, row: int, col: int) -> int:
        """Return the cell type at (row, col)."""
        self.validate_coord(row, col)
        return self._cells[row][col]

    def get_risk(self, row: int, col: int) -> float:
        """Return the configured risk score at (row, col)."""
        self.validate_coord(row, col)
        return self._risk_scores[row][col]

    def is_walkable(self, row: int, col: int, allow_hazards: bool = True) -> bool:
        """Return True if (row, col) is in bounds and traversable under hazard policy."""
        if not self.in_bounds(row, col):
            return False
        cell = self._cells[row][col]
        if cell == CELL_BLOCKED:
            return False
        if cell == CELL_HAZARD and not allow_hazards:
            return False
        return True

    def add_obstacle(self, row: int, col: int) -> None:
        """Mark cell (row, col) as blocked."""
        self.validate_coord(row, col, label="Obstacle")
        self._cells[row][col] = CELL_BLOCKED
        self._risk_scores[row][col] = 0.0

    def remove_obstacle(self, row: int, col: int) -> None:
        """Reset cell (row, col) to walkable with zero risk."""
        self.validate_coord(row, col, label="Obstacle")
        self._cells[row][col] = CELL_WALKABLE
        self._risk_scores[row][col] = 0.0

    def add_hazard(self, row: int, col: int, risk_score: float = 3.0) -> None:
        """Mark cell (row, col) as a hazard with a non-negative risk score."""
        self.validate_coord(row, col, label="Hazard")
        if risk_score < 0:
            raise ValueError(f"Hazard risk score must be non-negative, got {risk_score}.")
        if self._cells[row][col] == CELL_BLOCKED:
            raise ValueError(f"Cannot place hazard on blocked cell ({row}, {col}).")
        self._cells[row][col] = CELL_HAZARD
        self._risk_scores[row][col] = float(risk_score)

    def remove_hazard(self, row: int, col: int) -> None:
        """Clear hazard from cell (row, col) and reset its risk score."""
        self.validate_coord(row, col, label="Hazard")
        if self._cells[row][col] == CELL_HAZARD:
            self._cells[row][col] = CELL_WALKABLE
        self._risk_scores[row][col] = 0.0

    def validate_start_and_goal(
        self,
        start: Coord,
        goal: Coord,
        allow_hazards: bool = True,
    ) -> None:
        """Validate that start and goal coordinates are in bounds and traversable."""
        self.validate_coord(start[0], start[1], label="Start")
        self.validate_coord(goal[0], goal[1], label="Goal")

        if not self.is_walkable(start[0], start[1], allow_hazards=allow_hazards):
            raise ValueError(f"Start position {start} is not traversable.")
        if not self.is_walkable(goal[0], goal[1], allow_hazards=allow_hazards):
            raise ValueError(f"Goal position {goal} is not traversable.")

    def get_neighbors(
        self,
        row: int,
        col: int,
        movement_mode: str | MovementMode = MovementMode.EIGHT_DIRECTIONAL,
        allow_hazards: bool = True,
    ) -> List[Tuple[Coord, float]]:
        """Return traversable neighbor coordinates and their movement costs.

        For 8-directional movement, diagonal corner-cutting is prevented:
        a diagonal move (r+dr, c+dc) is allowed only if both orthogonal
        neighbors (r+dr, c) and (r, c+dc) are traversable.
        """
        mode = parse_movement_mode(movement_mode)
        self.validate_coord(row, col)

        neighbors: List[Tuple[Coord, float]] = []

        for dr, dc in _CARDINAL_DIRS:
            nr, nc = row + dr, col + dc
            if self.is_walkable(nr, nc, allow_hazards=allow_hazards):
                neighbors.append(((nr, nc), ORTHOGONAL_COST))

        if mode == MovementMode.EIGHT_DIRECTIONAL:
            for dr, dc in _DIAGONAL_DIRS:
                nr, nc = row + dr, col + dc
                if (
                    self.is_walkable(nr, nc, allow_hazards=allow_hazards)
                    and self.is_walkable(row + dr, col, allow_hazards=allow_hazards)
                    and self.is_walkable(row, col + dc, allow_hazards=allow_hazards)
                ):
                    neighbors.append(((nr, nc), DIAGONAL_COST))

        return neighbors

    def to_matrix(self) -> List[List[int]]:
        """Return a shallow copy of the internal 2D grid matrix."""
        return [list(row) for row in self._cells]
