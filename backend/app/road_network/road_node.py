"""Road network node representation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class RoadNode:
    """Represents a road intersection or endpoint in WGS84 coordinates."""

    id: int
    latitude: float
    longitude: float
    street_count: Optional[int] = None

    def __post_init__(self) -> None:
        if not (-90.0 <= self.latitude <= 90.0):
            raise ValueError(f"Invalid node latitude: {self.latitude}")
        if not (-180.0 <= self.longitude <= 180.0):
            raise ValueError(f"Invalid node longitude: {self.longitude}")
