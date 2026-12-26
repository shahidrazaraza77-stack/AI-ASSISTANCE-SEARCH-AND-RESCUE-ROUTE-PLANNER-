"""FastAPI router for automated HazardEvent processing and status management."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.india_data import get_india_region_manager
from app.api.road_network import get_road_graph_manager
from app.database.session import get_db
from app.models.disaster import HazardEvent
from app.road_network.graph_manager import RoadGraphManager
from app.road_network.india_region_manager import IndiaRegionManager
from app.schemas.disaster import HazardEventResponse, HazardProcessResponse
from app.services.hazard_processing_service import process_observations_to_events
from app.services.resource_service import get_record_or_404

router = APIRouter(prefix="/api/hazard-events", tags=["Hazard Events"])


@router.post("/process", response_model=HazardProcessResponse)
def process_hazard_observations(
    ttl_hours: float = Query(default=24.0, gt=0.1, le=720.0),
    db: Session = Depends(get_db),
    india_mgr: IndiaRegionManager = Depends(get_india_region_manager),
    osm_mgr: RoadGraphManager = Depends(get_road_graph_manager),
) -> HazardProcessResponse:
    """Normalize observations into HazardEvents, expire stale ones, and match roads."""
    active_india = india_mgr.get_active_region_entry()
    road_graph = (
        active_india.graph
        if active_india and active_india.graph is not None
        else (osm_mgr.active_entry.graph if osm_mgr.active_entry else None)
    )
    return process_observations_to_events(db, road_graph=road_graph, ttl_hours=ttl_hours)


@router.get("", response_model=List[HazardEventResponse])
def list_hazard_events(
    active_only: bool = Query(default=True),
    hazard_type: Optional[str] = Query(default=None),
    event_status: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> List[HazardEvent]:
    """List normalized HazardEvent records."""
    stmt = select(HazardEvent).order_by(HazardEvent.id.desc())
    if active_only:
        stmt = stmt.where(HazardEvent.is_active.is_(True))
    if hazard_type:
        stmt = stmt.where(HazardEvent.hazard_type == hazard_type)
    if event_status:
        stmt = stmt.where(HazardEvent.status == event_status)
    return list(db.scalars(stmt).all())


@router.put("/{event_id}/confirm-blocked", response_model=HazardEventResponse)
def confirm_hazard_blocked(
    event_id: int,
    db: Session = Depends(get_db),
) -> HazardEvent:
    """Explicitly promote a HazardEvent to CONFIRMED BLOCKED after verification."""
    event = get_record_or_404(db, HazardEvent, event_id, "HazardEvent")
    if not event.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot confirm an expired or inactive hazard event.",
        )
    event.status = "CONFIRMED BLOCKED"
    db.commit()
    db.refresh(event)
    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_hazard_event(
    event_id: int,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a HazardEvent record."""
    event = get_record_or_404(db, HazardEvent, event_id, "HazardEvent")
    db.delete(event)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
