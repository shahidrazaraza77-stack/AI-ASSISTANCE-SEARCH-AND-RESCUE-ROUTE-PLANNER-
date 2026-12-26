"""Unit tests for the road-network risk-aware edge cost model."""

import pytest

from app.algorithms.cost_model import RouteStrategy
from app.algorithms.road_cost_model import (
    DEFAULT_ROAD_RISK_WEIGHTS_M,
    build_road_routing_config,
    compute_road_edge_cost,
)
from app.road_network.road_edge import RoadEdge


def test_road_cost_strategies_and_penalties():
    edge = RoadEdge("e1", 1, 2, 200.0)

    short_cfg = build_road_routing_config(
        strategy=RouteStrategy.SHORTEST, edge_risk_scores={"e1": 6.0}
    )
    bal_cfg = build_road_routing_config(
        strategy=RouteStrategy.BALANCED, edge_risk_scores={"e1": 6.0}
    )
    safe_cfg = build_road_routing_config(
        strategy=RouteStrategy.SAFEST, edge_risk_scores={"e1": 6.0}
    )

    d_s, r_s, _ = compute_road_edge_cost(edge, short_cfg)
    d_b, r_b, _ = compute_road_edge_cost(edge, bal_cfg)
    d_f, r_f, _ = compute_road_edge_cost(edge, safe_cfg)

    assert d_s == 200.0 and r_s == 0.0
    assert d_b == 200.0 and r_b == 6.0 * DEFAULT_ROAD_RISK_WEIGHTS_M[RouteStrategy.BALANCED]
    assert d_f == 200.0 and r_f == 6.0 * DEFAULT_ROAD_RISK_WEIGHTS_M[RouteStrategy.SAFEST]


def test_blocked_and_disallowed_hazard_edges():
    edge = RoadEdge("e1", 1, 2, 100.0)

    blocked_cfg = build_road_routing_config(blocked_edge_ids={"e1"})
    assert compute_road_edge_cost(edge, blocked_cfg) is None

    no_haz_cfg = build_road_routing_config(
        allow_hazards=False, edge_risk_scores={"e1": 3.0}
    )
    assert compute_road_edge_cost(edge, no_haz_cfg) is None


def test_invalid_negative_road_risk_weight():
    with pytest.raises(ValueError, match="non-negative"):
        build_road_routing_config(risk_weight=-5.0)
