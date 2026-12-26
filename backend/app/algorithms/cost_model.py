"""Risk-aware route cost model and strategy configuration."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Tuple

from app.algorithms.grid import Coord, Grid, MovementMode, parse_movement_mode


class RouteStrategy(str, Enum):
    """Supported route optimization strategies."""

    SHORTEST = "shortest"
    SAFEST = "safest"
    BALANCED = "balanced"


DEFAULT_STRATEGY_WEIGHTS = {
    RouteStrategy.SHORTEST: 0.0,
    RouteStrategy.BALANCED: 1.5,
    RouteStrategy.SAFEST: 10.0,
}


def parse_route_strategy(strategy: str | RouteStrategy) -> RouteStrategy:
    """Normalize and validate a route strategy."""
    if isinstance(strategy, RouteStrategy):
        return strategy
    if not isinstance(strategy, str):
        raise ValueError(f"Invalid route strategy: {strategy!r}")

    normalized = strategy.strip().lower()
    aliases = {
        "shortest": RouteStrategy.SHORTEST,
        "safest": RouteStrategy.SAFEST,
        "safe": RouteStrategy.SAFEST,
        "balanced": RouteStrategy.BALANCED,
    }
    if normalized not in aliases:
        raise ValueError(
            f"Unsupported route strategy {strategy!r}. Expected 'shortest', 'safest', or 'balanced'."
        )
    return aliases[normalized]


@dataclass(frozen=True)
class RoutingConfig:
    """Configuration for movement model, hazard policy, strategy, and risk weight."""

    movement_mode: MovementMode = MovementMode.EIGHT_DIRECTIONAL
    strategy: RouteStrategy = RouteStrategy.SHORTEST
    risk_weight: float = 0.0
    allow_hazards: bool = True

    def __post_init__(self) -> None:
        if self.risk_weight < 0.0:
            raise ValueError(f"Risk weight must be non-negative, got {self.risk_weight}.")


def build_routing_config(
    movement_mode: str | MovementMode = MovementMode.EIGHT_DIRECTIONAL,
    strategy: str | RouteStrategy = RouteStrategy.SHORTEST,
    risk_weight: float | None = None,
    allow_hazards: bool = True,
) -> RoutingConfig:
    """Build and validate a RoutingConfig from user/API inputs."""
    parsed_mode = parse_movement_mode(movement_mode)
    parsed_strategy = parse_route_strategy(strategy)

    effective_weight = (
        DEFAULT_STRATEGY_WEIGHTS[parsed_strategy]
        if risk_weight is None
        else float(risk_weight)
    )
    if effective_weight < 0.0:
        raise ValueError(f"Risk weight must be non-negative, got {effective_weight}.")

    return RoutingConfig(
        movement_mode=parsed_mode,
        strategy=parsed_strategy,
        risk_weight=effective_weight,
        allow_hazards=allow_hazards,
    )


def compute_step_cost(
    grid: Grid,
    entered_coord: Coord,
    movement_cost: float,
    config: RoutingConfig,
) -> Tuple[float, float, float]:
    """Compute (movement_cost, risk_penalty, raw_cell_risk) for entering a cell.

    Total Step Cost = Movement Cost + (Risk Weight * Cell Risk Score).
    The starting cell is never passed as entered_coord, so it is never charged.
    """
    if movement_cost < 0.0:
        raise ValueError(f"Movement cost must be non-negative, got {movement_cost}.")
    raw_risk = grid.get_risk(entered_coord[0], entered_coord[1])
    risk_penalty = config.risk_weight * raw_risk
    return (movement_cost, risk_penalty, raw_risk)
