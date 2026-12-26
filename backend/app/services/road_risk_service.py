"""Intelligent road-risk calculation service (Phase 15)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, Optional, Set, Tuple

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.algorithms.road_cost_model import ROAD_HAZARD_SEVERITY_SCORES
from app.models.disaster import HazardEvent, RoadRisk
from app.road_network.graph_utils import RoadGraph, find_blocked_edge_ids
from app.schemas.disaster import RoadRiskSummaryResponse

CONFIDENCE_MULTIPLIERS = {
    "high": 1.0,
    "official_bulletin": 1.0,
    "official_geospatial": 1.0,
    "model_forecast_current": 0.9,
    "nominal": 0.85,
    "medium": 0.85,
    "low": 0.65,
}


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def calculate_road_risks(
    db: Session,
    road_graph: Optional[RoadGraph] = None,
) -> RoadRiskSummaryResponse:
    """Compute time-decayed, confidence-weighted RoadRisk records from active HazardEvents."""
    now = datetime.now(timezone.utc)
    # Clear expired RoadRisks
    db.execute(delete(RoadRisk))

    events = list(
        db.scalars(select(HazardEvent).where(HazardEvent.is_active.is_(True))).all()
    )

    risks_created = 0
    blocked_edges: Set[str] = set()
    affected_edges: Set[str] = set()

    for ev in events:
        exp_dt = _ensure_utc(ev.expires_at)
        obs_dt = _ensure_utc(ev.observed_at)
        if exp_dt <= now:
            ev.is_active = False
            continue

        total_span = max(1.0, (exp_dt - obs_dt).total_seconds())
        remaining = max(0.0, (exp_dt - now).total_seconds())
        freshness = round(max(0.25, min(1.0, remaining / total_span)), 3)

        base_sev = ROAD_HAZARD_SEVERITY_SCORES.get(ev.severity, 3.0)
        conf_mult = CONFIDENCE_MULTIPLIERS.get(
            (ev.confidence or "").strip().lower(), 0.85
        )
        risk_score = round(base_sev * freshness * conf_mult, 3)
        is_blocked = ev.status == "CONFIRMED BLOCKED"

        edge_ids = list(ev.affected_edge_ids or [])
        if not edge_ids and road_graph is not None and road_graph.edge_count > 0:
            edge_ids = sorted(
                find_blocked_edge_ids(
                    road_graph, [(ev.latitude, ev.longitude, ev.radius_m)]
                )
            )
            ev.affected_edge_ids = edge_ids

        for eid in edge_ids:
            explanation = (
                f"{ev.hazard_type} ({ev.severity}, source={ev.source_name}, "
                f"status={ev.status}, freshness={freshness}, conf={conf_mult}): "
                f"{'IMPASSABLE' if is_blocked else f'risk={risk_score}'}"
            )
            db.add(
                RoadRisk(
                    edge_id=eid,
                    hazard_event_id=ev.id,
                    hazard_type=ev.hazard_type,
                    risk_score=risk_score,
                    freshness_factor=freshness,
                    is_confirmed_blocked=is_blocked,
                    explanation=explanation,
                    expires_at=exp_dt,
                    is_active=True,
                )
            )
            risks_created += 1
            if is_blocked:
                blocked_edges.add(eid)
            else:
                affected_edges.add(eid)

    db.commit()
    return RoadRiskSummaryResponse(
        risks_calculated=risks_created,
        blocked_edges=len(blocked_edges),
        affected_edges=len(affected_edges),
    )


def get_active_road_risk_overlay(
    db: Session,
) -> Tuple[Set[str], Dict[str, float], Dict[str, str]]:
    """Return (blocked_edge_ids, edge_risk_scores, edge_explanations) for active RoadRisks."""
    now = datetime.now(timezone.utc)
    rows = list(
        db.scalars(select(RoadRisk).where(RoadRisk.is_active.is_(True))).all()
    )
    blocked: Set[str] = set()
    scores: Dict[str, float] = {}
    explanations: Dict[str, str] = {}

    for rr in rows:
        if _ensure_utc(rr.expires_at) <= now:
            continue
        if rr.is_confirmed_blocked:
            blocked.add(rr.edge_id)
        else:
            scores[rr.edge_id] = max(scores.get(rr.edge_id, 0.0), rr.risk_score)
        explanations[rr.edge_id] = rr.explanation

    return blocked, scores, explanations
