"""India Meteorological Department (IMD) configurable feed adapter."""

from __future__ import annotations

from datetime import datetime, timezone

from app.disaster_data.base import (
    AdapterFetchResult,
    NormalizedObservation,
    fetch_with_retry,
)


def fetch_imd_observations(feed_url: str) -> AdapterFetchResult:
    """Fetch severe weather / cyclone alerts from a configured IMD JSON feed URL."""
    if not feed_url or not feed_url.strip():
        return AdapterFetchResult(
            status="unconfigured",
            error="IMD_FEED_URL is not configured; official IMD portal requires registered feed access.",
        )

    try:
        resp = fetch_with_retry(feed_url.strip(), timeout_s=10.0)
        data = resp.json()
        items = data if isinstance(data, list) else data.get("alerts", [])
        observations = []
        for idx, item in enumerate(items):
            try:
                lat = float(item["latitude"])
                lng = float(item["longitude"])
            except (KeyError, TypeError, ValueError):
                continue

            obs_str = item.get("observed_at")
            observed_at = (
                datetime.fromisoformat(obs_str.replace("Z", "+00:00"))
                if obs_str
                else datetime.now(timezone.utc)
            )
            observations.append(
                NormalizedObservation(
                    external_id=str(item.get("id") or f"imd:{idx}:{lat:.4f}:{lng:.4f}"),
                    hazard_type=str(item.get("hazard_type") or "severe_weather"),
                    latitude=lat,
                    longitude=lng,
                    severity=str(item.get("severity") or "High"),
                    observed_at=observed_at,
                    confidence=str(item.get("confidence") or "official_bulletin"),
                    data_quality="official_alert",
                    raw_summary=str(item.get("summary") or "IMD weather alert"),
                )
            )
        return AdapterFetchResult(status="success", observations=observations)
    except Exception as exc:
        return AdapterFetchResult(status="error", error=str(exc))
