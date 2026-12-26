"""Geographical coordinate <-> 2D grid cell mapping utilities.

Note: Grid-based paths are discrete spatial approximations over a bounding box
and do not claim to follow actual road networks.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

from app.algorithms.grid import Coord


@dataclass(frozen=True)
class GeoBoundingBox:
    """Axis-aligned geographical bounding box in WGS84 degrees."""

    min_lat: float
    max_lat: float
    min_lng: float
    max_lng: float

    def __post_init__(self) -> None:
        if not (-90.0 <= self.min_lat < self.max_lat <= 90.0):
            raise ValueError(
                f"Invalid latitude bounds: min_lat={self.min_lat}, max_lat={self.max_lat}."
            )
        if not (-180.0 <= self.min_lng < self.max_lng <= 180.0):
            raise ValueError(
                f"Invalid longitude bounds: min_lng={self.min_lng}, max_lng={self.max_lng}."
            )

    def contains(self, lat: float, lng: float) -> bool:
        """Return True if (lat, lng) lies inside or on the boundary of this box."""
        return (
            self.min_lat <= lat <= self.max_lat
            and self.min_lng <= lng <= self.max_lng
        )


def geo_to_grid(
    lat: float,
    lng: float,
    bounds: GeoBoundingBox,
    width: int,
    height: int,
) -> Coord:
    """Convert geographical (lat, lng) to grid (row, col).

    Row 0 corresponds to the northern edge (max_lat); row (height - 1) to min_lat.
    Col 0 corresponds to the western edge (min_lng); col (width - 1) to max_lng.
    """
    if width <= 0 or height <= 0:
        raise ValueError("Grid width and height must be positive integers.")
    if not bounds.contains(lat, lng):
        raise ValueError(
            f"Coordinates ({lat}, {lng}) lie outside bounding box {bounds}."
        )

    lat_frac = (bounds.max_lat - lat) / (bounds.max_lat - bounds.min_lat)
    lng_frac = (lng - bounds.min_lng) / (bounds.max_lng - bounds.min_lng)

    row = min(height - 1, max(0, int(lat_frac * height)))
    col = min(width - 1, max(0, int(lng_frac * width)))
    return (row, col)


def grid_to_geo(
    row: int,
    col: int,
    bounds: GeoBoundingBox,
    width: int,
    height: int,
) -> Tuple[float, float]:
    """Convert grid (row, col) back to the cell-center geographical (lat, lng)."""
    if width <= 0 or height <= 0:
        raise ValueError("Grid width and height must be positive integers.")
    if not (0 <= row < height and 0 <= col < width):
        raise ValueError(
            f"Grid cell ({row}, {col}) is out of bounds for {height}x{width}."
        )

    lat_step = (bounds.max_lat - bounds.min_lat) / height
    lng_step = (bounds.max_lng - bounds.min_lng) / width

    lat = bounds.max_lat - (row + 0.5) * lat_step
    lng = bounds.min_lng + (col + 0.5) * lng_step
    return (round(lat, 6), round(lng, 6))
