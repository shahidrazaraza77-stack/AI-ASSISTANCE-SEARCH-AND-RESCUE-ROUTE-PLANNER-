"""Disaster synchronization service with deduplication and monitoring logs."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.disaster_data import (
    AdapterFetchResult,
    fetch_bhuvan_observations,
    fetch_imd_observations,
    fetch_nasa_firms_observations,
    fetch_open_meteo_observations,
)
from app.models.disaster import DataSource, HazardObservation, MonitoringJob
from app.schemas.disaster import DisasterSyncResponse

DEFAULT_SOURCES = [
    {
        "name": "open_meteo",
        "display_name": "Open-Meteo Weather API",
        "source_type": "weather",
    },
    {
        "name": "nasa_firms",
        "display_name": "NASA FIRMS (VIIRS/MODIS Active Fire)",
        "source_type": "satellite_fire",
    },
    {
        "name": "imd",
        "display_name": "India Meteorological Department (IMD)",
        "source_type": "official_weather",
    },
    {
        "name": "bhuvan_ndem",
        "display_name": "ISRO / NRSC Bhuvan & NDEM",
        "source_type": "official_geospatial",
    },
]


def ensure_default_data_sources(db: Session) -> List[DataSource]:
    """Ensure the four priority disaster data sources exist in SQLite."""
    settings = get_settings()
    existing = {ds.name: ds for ds in db.scalars(select(DataSource)).all()}
    created_any = False

    for item in DEFAULT_SOURCES:
        if item["name"] not in existing:
            db.add(
                DataSource(
                    name=item["name"],
                    display_name=item["display_name"],
                    source_type=item["source_type"],
                    enabled=True,
                    sync_interval_minutes=settings.sync_interval_minutes,
                )
            )
            created_any = True

    if created_any:
        db.commit()

    return list(db.scalars(select(DataSource).order_by(DataSource.id)).all())


def _invoke_adapter(
    source_name: str,
    latitude: float,
    longitude: float,
) -> AdapterFetchResult:
    settings = get_settings()
    if source_name == "open_meteo":
        return fetch_open_meteo_observations(latitude, longitude)
    if source_name == "nasa_firms":
        return fetch_nasa_firms_observations(
            latitude, longitude, map_key=settings.firms_map_key
        )
    if source_name == "imd":
        return fetch_imd_observations(feed_url=settings.imd_feed_url)
    if source_name == "bhuvan_ndem":
        return fetch_bhuvan_observations(feed_url=settings.bhuvan_feed_url)
    return AdapterFetchResult(status="error", error=f"Unknown source: {source_name}")


def run_disaster_sync(
    db: Session,
    latitude: float,
    longitude: float,
    source_name: Optional[str] = None,
    job_name: str = "manual_sync",
) -> DisasterSyncResponse:
    """Synchronize disaster observations from enabled sources with deduplication."""
    sources = ensure_default_data_sources(db)
    targets = [
        s
        for s in sources
        if s.enabled and (source_name is None or s.name == source_name)
    ]

    job = MonitoringJob(job_name=job_name, status="running")
    db.add(job)
    db.commit()
    db.refresh(job)

    total_added = 0
    details: List[str] = []
    errors: List[str] = []

    for ds in targets:
        result = _invoke_adapter(ds.name, latitude, longitude)
        now = datetime.now(timezone.utc)
        ds.last_sync_at = now
        ds.last_status = result.status
        ds.last_error = result.error

        added_for_source = 0
        if result.status == "success":
            for obs in result.observations:
                dup = db.scalar(
                    select(HazardObservation).where(
                        HazardObservation.source_name == ds.name,
                        HazardObservation.external_id == obs.external_id,
                    )
                )
                if dup is not None:
                    continue
                db.add(
                    HazardObservation(
                        data_source_id=ds.id,
                        source_name=ds.name,
                        external_id=obs.external_id,
                        hazard_type=obs.hazard_type,
                        latitude=obs.latitude,
                        longitude=obs.longitude,
                        severity=obs.severity,
                        confidence=obs.confidence,
                        data_quality=obs.data_quality,
                        intensity_value=obs.intensity_value,
                        intensity_unit=obs.intensity_unit,
                        raw_summary=obs.raw_summary,
                        observed_at=obs.observed_at,
                        retrieved_at=now,
                    )
                )
                added_for_source += 1
            ds.observations_count += added_for_source
            total_added += added_for_source
            details.append(f"{ds.name}: success (+{added_for_source} new observations)")
        elif result.status == "unconfigured":
            details.append(f"{ds.name}: unconfigured ({result.error})")
        else:
            errors.append(f"{ds.name}: {result.error}")
            details.append(f"{ds.name}: error ({result.error})")

    job.sources_checked = len(targets)
    job.observations_added = total_added
    job.finished_at = datetime.now(timezone.utc)
    job.status = "completed_with_errors" if errors else "completed"
    job.error_message = "; ".join(errors) if errors else None
    db.commit()

    return DisasterSyncResponse(
        job_id=job.id,
        status=job.status,
        sources_checked=job.sources_checked,
        observations_added=job.observations_added,
        details=details,
    )
