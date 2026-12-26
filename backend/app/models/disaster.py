"""SQLAlchemy 2.x models for automated disaster data sources and observations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DataSource(Base):
    """Configuration and synchronization health for an external disaster feed."""

    __tablename__ = "data_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_type: Mapped[str] = mapped_column(String(48), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sync_interval_minutes: Mapped[int] = mapped_column(
        Integer, default=30, nullable=False
    )
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_status: Mapped[str] = mapped_column(
        String(32), default="never_synced", nullable=False
    )
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    observations_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    observations: Mapped[List["HazardObservation"]] = relationship(
        "HazardObservation", back_populates="data_source", cascade="all, delete-orphan"
    )


class HazardObservation(Base):
    """Normalized raw observation retrieved from an external disaster/weather feed."""

    __tablename__ = "hazard_observations"
    __table_args__ = (
        Index("ix_obs_source_ext", "source_name", "external_id"),
        Index("ix_obs_observed_at", "observed_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    data_source_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("data_sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_name: Mapped[str] = mapped_column(String(64), nullable=False)
    external_id: Mapped[str] = mapped_column(String(160), nullable=False)
    hazard_type: Mapped[str] = mapped_column(String(48), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), default="Medium", nullable=False)
    confidence: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    data_quality: Mapped[str] = mapped_column(
        String(48), default="observed", nullable=False
    )
    intensity_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    intensity_unit: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    raw_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    is_stale: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    data_source: Mapped["DataSource"] = relationship(
        "DataSource", back_populates="observations"
    )


class MonitoringJob(Base):
    """Execution log for scheduled or manual disaster-data synchronization runs."""

    __tablename__ = "monitoring_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_name: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    sources_checked: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    observations_added: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    finished_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class HazardEvent(Base):
    """Normalized geospatial hazard event derived from observations or verified reports."""

    __tablename__ = "hazard_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    observation_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("hazard_observations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_name: Mapped[str] = mapped_column(String(64), nullable=False)
    hazard_type: Mapped[str] = mapped_column(String(48), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    radius_m: Mapped[float] = mapped_column(Float, default=250.0, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), default="Medium", nullable=False)
    confidence: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    # OBSERVED | POTENTIALLY AFFECTED | CONFIRMED BLOCKED
    status: Mapped[str] = mapped_column(
        String(32), default="OBSERVED", nullable=False
    )
    affected_edge_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )


class RoadRisk(Base):
    """Calculated dynamic risk score for a road edge from active HazardEvents."""

    __tablename__ = "road_risks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    edge_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    hazard_event_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("hazard_events.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    hazard_type: Mapped[str] = mapped_column(String(48), nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    freshness_factor: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    is_confirmed_blocked: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class AlertRecord(Base):
    """Operational warning or auto-reroute notification for rescue teams."""

    __tablename__ = "alert_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    mission_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("missions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    rescue_team_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("rescue_teams.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    alert_type: Mapped[str] = mapped_column(String(48), nullable=False)
    severity: Mapped[str] = mapped_column(String(24), default="High", nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_acknowledged: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
