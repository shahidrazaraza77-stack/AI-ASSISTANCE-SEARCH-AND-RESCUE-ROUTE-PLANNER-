"""NASA FIRMS active fire observation adapter (requires FIRMS_MAP_KEY env var)."""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone

from app.disaster_data.base import (
    AdapterFetchResult,
    NormalizedObservation,
    fetch_with_retry,
)

FIRMS_AREA_CSV_URL = "https://firms.modaps.eosdis.nasa.gov/api/area/csv"


def fetch_nasa_firms_observations(
    latitude: float,
    longitude: float,
    map_key: str,
    radius_deg: float = 0.25,
) -> AdapterFetchResult:
    """Fetch VIIRS_SNPP_NRT fire observations from NASA FIRMS if FIRMS_MAP_KEY is set."""
    if not map_key or not map_key.strip():
        return AdapterFetchResult(
            status="unconfigured",
            error="FIRMS_MAP_KEY is not configured in environment variables.",
        )

    min_lat = max(-90.0, latitude - radius_deg)
    max_lat = min(90.0, latitude + radius_deg)
    min_lng = max(-180.0, longitude - radius_deg)
    max_lng = min(180.0, longitude + radius_deg)
    area = f"{min_lng:.4f},{min_lat:.4f},{max_lng:.4f},{max_lat:.4f}"
    url = f"{FIRMS_AREA_CSV_URL}/{map_key.strip()}/VIIRS_SNPP_NRT/{area}/1"

    try:
        resp = fetch_with_retry(url, timeout_s=12.0)
        reader = csv.DictReader(io.StringIO(resp.text))
        observations = []
        for row in reader:
            try:
                lat = float(row["latitude"])
                lng = float(row["longitude"])
            except (KeyError, TypeError, ValueError):
                continue

            acq_date = row.get("acq_date", "")
            acq_time = str(row.get("acq_time", "0000")).zfill(4)
            try:
                observed_at = datetime.strptime(
                    f"{acq_date} {acq_time}", "%Y-%m-%d %H%M"
                ).replace(tzinfo=timezone.utc)
            except ValueError:
                observed_at = datetime.now(timezone.utc)

            frp = float(row.get("frp") or 0.0)
            conf = str(row.get("confidence") or "nominal")
            severity = "Critical" if frp >= 50.0 else ("High" if frp >= 15.0 else "Medium")

            observations.append(
                NormalizedObservation(
                    external_id=f"firms:{lat:.5f}:{lng:.5f}:{acq_date}:{acq_time}",
                    hazard_type="fire",
                    latitude=lat,
                    longitude=lng,
                    severity=severity,
                    observed_at=observed_at,
                    confidence=conf,
                    data_quality="satellite_nrt",
                    intensity_value=frp,
                    intensity_unit="MW (FRP)",
                    raw_summary=f"NASA FIRMS VIIRS fire FRP={frp} MW, confidence={conf}",
                )
            )
        return AdapterFetchResult(status="success", observations=observations)
    except Exception as exc:
        return AdapterFetchResult(status="error", error=str(exc))
