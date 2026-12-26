"""FastAPI router for RoadRisk, Auto-Rerouting Alerts, and Multi-Team Coordination."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.india_data import get_india_region_manager
from app.api.road_network import get_road_graph_manager
from app.database.session import get_db
from app.models.disaster import AlertRecord, RoadRisk
from app.road_network.graph_manager import RoadGraphManager
from app.road_network.india_region_manager import IndiaRegionManager
from app.road_network.graph_utils import RoadGraph
from app.schemas.disaster import (
    AlertRecordResponse,
    CoordinationResponse,
    RoadRiskResponse,
    RoadRiskSummaryResponse,
)
from app.services.auto_reroute_service import monitor_active_missions_and_reroute
from app.services.coordination_service import coordinate_multi_team_rescue
from app.services.resource_service import get_record_or_404
from app.services.road_risk_service import calculate_road_risks

router = APIRouter(tags=["Disaster Intelligence"])


def _get_active_road_graph(
    india_mgr: IndiaRegionManager,
    osm_mgr: RoadGraphManager,
) -> Optional[RoadGraph]:
    active_india = india_mgr.get_active_region_entry()
    if active_india and active_india.graph is not None:
        return active_india.graph
    if osm_mgr.active_entry is not None:
        return osm_mgr.active_entry.graph
    return None


@router.post("/api/road-risks/calculate", response_model=RoadRiskSummaryResponse)
def calculate_road_risks_endpoint(
    db: Session = Depends(get_db),
    india_mgr: IndiaRegionManager = Depends(get_india_region_manager),
    osm_mgr: RoadGraphManager = Depends(get_road_graph_manager),
) -> RoadRiskSummaryResponse:
    """Calculate time-decayed, confidence-weighted RoadRisks from active HazardEvents."""
    graph = _get_active_road_graph(india_mgr, osm_mgr)
    return calculate_road_risks(db, road_graph=graph)


@router.get("/api/road-risks", response_model=List[RoadRiskResponse])
def list_road_risks(
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> List[RoadRisk]:
    """List calculated RoadRisk records with explanations."""
    stmt = select(RoadRisk).order_by(RoadRisk.risk_score.desc())
    if active_only:
        stmt = stmt.where(RoadRisk.is_active.is_(True))
    return list(db.scalars(stmt).all())


@router.post("/api/missions/monitor-reroute")
def monitor_missions_endpoint(
    db: Session = Depends(get_db),
    india_mgr: IndiaRegionManager = Depends(get_india_region_manager),
    osm_mgr: RoadGraphManager = Depends(get_road_graph_manager),
) -> dict:
    """Evaluate active missions against RoadRisk and auto-reroute if affected."""
    graph = _get_active_road_graph(india_mgr, osm_mgr)
    return monitor_active_missions_and_reroute(db, road_graph=graph)


@router.get("/api/alerts", response_model=List[AlertRecordResponse])
def list_alerts(
    unacknowledged_only: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> List[AlertRecord]:
    """List rescue team alerts and auto-reroute notifications."""
    stmt = select(AlertRecord).order_by(AlertRecord.id.desc())
    if unacknowledged_only:
        stmt = stmt.where(AlertRecord.is_acknowledged.is_(False))
    return list(db.scalars(stmt).all())


@router.put("/api/alerts/{alert_id}/acknowledge", response_model=AlertRecordResponse)
def acknowledge_alert(
    alert_id: int,
    db: Session = Depends(get_db),
) -> AlertRecord:
    """Mark an AlertRecord as acknowledged."""
    alert = get_record_or_404(db, AlertRecord, alert_id, "AlertRecord")
    alert.is_acknowledged = True
    db.commit()
    db.refresh(alert)
    return alert


@router.post("/api/coordination/assign", response_model=CoordinationResponse)
def assign_teams_endpoint(
    strategy: str = Query(default="balanced"),
    include_busy: bool = Query(default=False),
    db: Session = Depends(get_db),
    india_mgr: IndiaRegionManager = Depends(get_india_region_manager),
    osm_mgr: RoadGraphManager = Depends(get_road_graph_manager),
) -> CoordinationResponse:
    """Run priority-greedy multi-team to multi-victim rescue coordination."""
    graph = _get_active_road_graph(india_mgr, osm_mgr)
    return coordinate_multi_team_rescue(
        db, road_graph=graph, strategy=strategy, include_busy=include_busy
    )
