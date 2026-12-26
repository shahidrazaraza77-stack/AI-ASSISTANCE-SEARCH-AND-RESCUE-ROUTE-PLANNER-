"""Risk-aware edge cost model for OpenStreetMap road-network routing."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Set, Tuple

from app.algorithms.cost_model import RouteStrategy, parse_route_strategy
from app.road_network.road_edge import RoadEdge

# Configurable demonstration severity scores (not measured real-world probabilities)
ROAD_HAZARD_SEVERITY_SCORES: Dict[str, float] = {
    "Low": 1.0,
    "Medium": 3.0,
    "High": 6.0,
    "Critical": 10.0,
}

# Equivalent metre penalty per unit of hazard risk score
DEFAULT_ROAD_RISK_WEIGHTS_M: Dict[RouteStrategy, float] = {
    RouteStrategy.SHORTEST: 0.0,
    RouteStrategy.BALANCED: 50.0,
    RouteStrategy.SAFEST: 300.0,
}


@dataclass(frozen=True)
class RoadRoutingConfig:
    """Configuration for road-graph edge availability and risk-weighted costs."""

    strategy: RouteStrategy = RouteStrategy.SHORTEST
    risk_weight: float = 0.0
    allow_hazards: bool = True
    blocked_edge_ids: Set[str] = field(default_factory=set)
    edge_risk_scores: Dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.risk_weight < 0.0:
            raise ValueError(
                f"Road risk_weight must be non-negative, got {self.risk_weight}."
            )
        for edge_id, score in self.edge_risk_scores.items():
            if score < 0.0:
                raise ValueError(
                    f"Edge {edge_id} risk score must be non-negative, got {score}."
                )


def build_road_routing_config(
    strategy: str | RouteStrategy = RouteStrategy.SHORTEST,
    risk_weight: Optional[float] = None,
    allow_hazards: bool = True,
    blocked_edge_ids: Optional[Set[str]] = None,
    edge_risk_scores: Optional[Dict[str, float]] = None,
) -> RoadRoutingConfig:
    """Build and validate a RoadRoutingConfig."""
    parsed_strategy = parse_route_strategy(strategy)
    effective_weight = (
        DEFAULT_ROAD_RISK_WEIGHTS_M[parsed_strategy]
        if risk_weight is None
        else float(risk_weight)
    )
    if effective_weight < 0.0:
        raise ValueError(f"Road risk_weight must be non-negative, got {effective_weight}.")

    return RoadRoutingConfig(
        strategy=parsed_strategy,
        risk_weight=effective_weight,
        allow_hazards=allow_hazards,
        blocked_edge_ids=set(blocked_edge_ids or ()),
        edge_risk_scores=dict(edge_risk_scores or {}),
    )


def compute_road_edge_cost(
    edge: RoadEdge,
    config: RoadRoutingConfig,
) -> Optional[Tuple[float, float, float]]:
    """Compute (distance_m, risk_penalty_m, raw_risk) for traversing a RoadEdge.

    Returns None if the edge is blocked or intersects a disallowed hazard.
    """
    if edge.edge_id in config.blocked_edge_ids:
        return None
    if edge.length_m < 0.0:
        raise ValueError(f"Edge {edge.edge_id} has negative length {edge.length_m}.")

    raw_risk = config.edge_risk_scores.get(edge.edge_id, 0.0)
    if raw_risk < 0.0:
        raise ValueError(f"Edge {edge.edge_id} has negative risk {raw_risk}.")
    if raw_risk > 0.0 and not config.allow_hazards:
        return None

    risk_penalty_m = config.risk_weight * raw_risk
    return (edge.length_m, risk_penalty_m, raw_risk)
