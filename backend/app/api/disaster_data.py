"""FastAPI router for automated disaster data sources, observations, and jobs."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.disaster import DataSource, HazardObservation, MonitoringJob
from app.schemas.disaster import (
    DataSourceResponse,
    DisasterSyncRequest,
    DisasterSyncResponse,
    HazardObservationResponse,
    MonitoringJobResponse,
)
from app.services.disaster_sync_service import (
    ensure_default_data_sources,
    run_disaster_sync,
)

router = APIRouter(prefix="/api/disaster-data", tags=["Disaster Monitoring"])


@router.get("/sources", response_model=List[DataSourceResponse])
def list_data_sources(db: Session = Depends(get_db)) -> List[DataSource]:
    """List configured external disaster data sources and their sync status."""
    return ensure_default_data_sources(db)


@router.post("/sync", response_model=DisasterSyncResponse)
def trigger_disaster_sync(
    payload: DisasterSyncRequest,
    db: Session = Depends(get_db),
) -> DisasterSyncResponse:
    """Manually trigger disaster data synchronization across external adapters."""
    return run_disaster_sync(
        db=db,
        latitude=payload.latitude,
        longitude=payload.longitude,
        source_name=payload.source_name,
        job_name="manual_sync",
    )


@router.get("/observations", response_model=List[HazardObservationResponse])
def list_observations(
    source_name: Optional[str] = Query(default=None),
    hazard_type: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[HazardObservation]:
    """Retrieve stored disaster/weather observations."""
    stmt = select(HazardObservation).order_by(HazardObservation.id.desc())
    if source_name:
        stmt = stmt.where(HazardObservation.source_name == source_name)
    if hazard_type:
        stmt = stmt.where(HazardObservation.hazard_type == hazard_type)
    return list(db.scalars(stmt).all())


@router.get("/jobs", response_model=List[MonitoringJobResponse])
def list_monitoring_jobs(db: Session = Depends(get_db)) -> List[MonitoringJob]:
    """Retrieve disaster monitoring synchronization job logs."""
    stmt = select(MonitoringJob).order_by(MonitoringJob.id.desc()).limit(50)
    return list(db.scalars(stmt).all())
