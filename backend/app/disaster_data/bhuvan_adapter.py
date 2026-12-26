"""ISRO / NRSC Bhuvan / NDEM configurable geospatial feed adapter."""

from __future__ import annotations

from datetime import datetime, timezone

from app.disaster_data.base import (
    AdapterFetchResult,
    NormalizedObservation,
    fetch_with_retry,
)


def fetch_bhuvan_observations(feed_url: str) -> AdapterFetchResult:
    """Fetch flood/disaster observations from a configured Bhuvan/NDEM GeoJSON/JSON feed."""
    if not feed_url or not feed_url.strip():
        return AdapterFetchResult(
            status="unconfigured",
            error="BHUVAN_FEED_URL is not configured; NRSC Bhuvan/NDEM layers require configured endpoint.",
        )

    try:
        resp = fetch_with_retry(feed_url.strip(), timeout_s=10.0)
        data = resp.json()
        features = data.get("features", []) if isinstance(data, dict) else []
        observations = []
        for idx, feat in enumerate(features):
            props = feat.get("properties") or {}
            geom = feat.get("geometry") or {}
            coords = geom.get("coordinates") or []
            if len(coords) < 2 or not isinstance(coords[0], (int, float)):
                continue
            lng, lat = float(coords[0]), float(coords[1])
            obs_str = props.get("observed_at")
            observed_at = (
                datetime.fromisoformat(obs_str.replace("Z", "+00:00"))
                if obs_str
                else datetime.now(timezone.utc)
            )
            observations.append(
                NormalizedObservation(
                    external_id=str(props.get("id") or f"bhuvan:{idx}:{lat:.4f}:{lng:.4f}"),
                    hazard_type=str(props.get("hazard_type") or "flood"),
                    latitude=lat,
                    longitude=lng,
                    severity=str(props.get("severity") or "High"),
                    observed_at=observed_at,
                    confidence=str(props.get("confidence") or "satellite_derived"),
                    data_quality="official_geospatial",
                    raw_summary=str(props.get("summary") or "Bhuvan/NDEM flood observation"),
                )
            )
        return AdapterFetchResult(status="success", observations=observations)
    except Exception as exc:
        return AdapterFetchResult(status="error", error=str(exc))
