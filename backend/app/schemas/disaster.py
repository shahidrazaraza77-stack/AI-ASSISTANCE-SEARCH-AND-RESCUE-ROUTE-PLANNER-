"""Pydantic v2 schemas for automated disaster data sources and observations."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class DataSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    display_name: str
    source_type: str
    enabled: bool
    sync_interval_minutes: int
    last_sync_at: Optional[datetime] = None
    last_status: str
    last_error: Optional[str] = None
    observations_count: int


class HazardObservationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    data_source_id: int
    source_name: str
    external_id: str
    hazard_type: str
    latitude: float
    longitude: float
    severity: str
    confidence: Optional[str] = None
    data_quality: str
    intensity_value: Optional[float] = None
    intensity_unit: Optional[str] = None
    raw_summary: Optional[str] = None
    observed_at: datetime
    retrieved_at: datetime
    is_stale: bool


class MonitoringJobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_name: str
    status: str
    sources_checked: int
    observations_added: int
    error_message: Optional[str] = None
    started_at: datetime
    finished_at: Optional[datetime] = None


class DisasterSyncRequest(BaseModel):
    """Trigger synchronization across all or one specific disaster data source."""

    source_name: Optional[str] = None
    latitude: float = Field(default=30.3165, ge=-90.0, le=90.0)
    longitude: float = Field(default=78.0322, ge=-180.0, le=180.0)


class DisasterSyncResponse(BaseModel):
    job_id: int
    status: str
    sources_checked: int
    observations_added: int
    details: List[str]


class HazardEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    observation_id: Optional[int] = None
    source_name: str
    hazard_type: str
    latitude: float
    longitude: float
    radius_m: float
    severity: str
    confidence: Optional[str] = None
    status: str
    affected_edge_ids: List[str] = Field(default_factory=list)
    summary: Optional[str] = None
    observed_at: datetime
    expires_at: datetime
    is_active: bool
    created_at: datetime


class HazardProcessResponse(BaseModel):
    events_created: int
    events_expired: int
    observations_marked_stale: int
    matched_road_edges: int


class RoadRiskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    edge_id: str
    hazard_event_id: int
    hazard_type: str
    risk_score: float
    freshness_factor: float
    is_confirmed_blocked: bool
    explanation: str
    expires_at: datetime
    is_active: bool


class RoadRiskSummaryResponse(BaseModel):
    risks_calculated: int
    blocked_edges: int
    affected_edges: int


class AlertRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mission_id: Optional[int] = None
    rescue_team_id: Optional[int] = None
    alert_type: str
    severity: str
    title: str
    message: str
    is_acknowledged: bool
    created_at: datetime


class CoordinationAssignment(BaseModel):
    team_id: int
    team_name: str
    victim_id: int
    victim_identifier: str
    victim_priority: str
    routing_engine: str
    distance_m: float
    total_cost: float
    risk_cost: float
    geometry: List[List[float]] = Field(default_factory=list)


class CoordinationResponse(BaseModel):
    assignments: List[CoordinationAssignment]
    unassigned_victim_ids: List[int]
    unassigned_team_ids: List[int]
    note: str
