"""Directed road network edge representation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class RoadEdge:
    """Represents a directed road segment between two RoadNodes."""

    edge_id: str
    u: int
    v: int
    length_m: float
    oneway: bool = False
    highway: str = "unclassified"
    name: Optional[str] = None
    geometry: List[Tuple[float, float]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.length_m < 0.0:
            raise ValueError(
                f"RoadEdge {self.edge_id} length_m must be non-negative, got {self.length_m}."
            )
