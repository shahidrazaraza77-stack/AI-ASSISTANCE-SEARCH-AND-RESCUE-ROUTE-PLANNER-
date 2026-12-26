"""Automated hazard detection, expiry, and road-segment matching service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.disaster import HazardEvent, HazardObservation
from app.road_network.graph_utils import RoadGraph, find_blocked_edge_ids
from app.schemas.disaster import HazardProcessResponse

DEFAULT_HAZARD_RADII_M = {
    "fire": 350.0,
    "flood": 500.0,
    "heavy_rainfall": 600.0,
    "severe_weather": 800.0,
    "cyclone": 1500.0,
}


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def process_observations_to_events(
    db: Session,
    road_graph: Optional[RoadGraph] = None,
    ttl_hours: float = 24.0,
) -> HazardProcessResponse:
    """Convert fresh HazardObservations into HazardEvents and expire stale records."""
    now = datetime.now(timezone.utc)
    stale_cutoff = now - timedelta(hours=ttl_hours)

    # 1. Mark stale observations
    stale_obs_count = 0
    all_obs = list(db.scalars(select(HazardObservation)).all())
    for obs in all_obs:
        if not obs.is_stale and _ensure_utc(obs.observed_at) < stale_cutoff:
            obs.is_stale = True
            stale_obs_count += 1

    # 2. Expire outdated HazardEvents
    expired_events_count = 0
    active_events = list(
        db.scalars(select(HazardEvent).where(HazardEvent.is_active.is_(True))).all()
    )
    for ev in active_events:
        if _ensure_utc(ev.expires_at) <= now:
            ev.is_active = False
            expired_events_count += 1

    # 3. Convert unprocessed, non-stale hazard observations into HazardEvents
    existing_obs_ids = {
        row[0]
        for row in db.execute(
            select(HazardEvent.observation_id).where(
                HazardEvent.observation_id.is_not(None)
            )
        ).all()
    }

    events_created = 0
    matched_edges_total = 0

    for obs in all_obs:
        if obs.is_stale or obs.id in existing_obs_ids:
            continue
        if obs.hazard_type == "weather_observation" and obs.severity == "Low":
            continue
        if not (-90.0 <= obs.latitude <= 90.0 and -180.0 <= obs.longitude <= 180.0):
            continue

        radius_m = DEFAULT_HAZARD_RADII_M.get(obs.hazard_type, 300.0)
        affected_edges: List[str] = []
        if road_graph is not None and road_graph.edge_count > 0:
            affected_edges = sorted(
                find_blocked_edge_ids(
                    road_graph, [(obs.latitude, obs.longitude, radius_m)]
                )
            )
            matched_edges_total += len(affected_edges)

        # Never automatically mark an unverified observation as CONFIRMED BLOCKED
        status = "POTENTIALLY AFFECTED" if affected_edges else "OBSERVED"
        obs_dt = _ensure_utc(obs.observed_at)

        db.add(
            HazardEvent(
                observation_id=obs.id,
                source_name=obs.source_name,
                hazard_type=obs.hazard_type,
                latitude=obs.latitude,
                longitude=obs.longitude,
                radius_m=radius_m,
                severity=obs.severity,
                confidence=obs.confidence,
                status=status,
                affected_edge_ids=affected_edges,
                summary=obs.raw_summary,
                observed_at=obs_dt,
                expires_at=obs_dt + timedelta(hours=ttl_hours),
                is_active=True,
            )
        )
        events_created += 1

    db.commit()
    return HazardProcessResponse(
        events_created=events_created,
        events_expired=expired_events_count,
        observations_marked_stale=stale_obs_count,
        matched_road_edges=matched_edges_total,
    )
