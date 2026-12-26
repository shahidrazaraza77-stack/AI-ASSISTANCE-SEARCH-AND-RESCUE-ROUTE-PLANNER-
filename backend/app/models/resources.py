"""SQLAlchemy 2.x ORM models for search-and-rescue resources and route history."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class RescueTeam(Base):
    """Persistent rescue team staging record."""

    __tablename__ = "rescue_teams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    team_leader: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    contact_number: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    team_type: Mapped[str] = mapped_column(
        String(48), default="General Rescue", nullable=False
    )
    member_count: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Available", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    missions: Mapped[List["Mission"]] = relationship(
        "Mission", back_populates="rescue_team"
    )
    locations: Mapped[List["TeamLocation"]] = relationship(
        "TeamLocation", back_populates="rescue_team", cascade="all, delete-orphan"
    )


class TeamLocation(Base):
    """Timestamped GPS or manual location history record for a RescueTeam."""

    __tablename__ = "team_locations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    rescue_team_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("rescue_teams.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    accuracy_m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(
        String(32), default="browser_gps", nullable=False
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    rescue_team: Mapped["RescueTeam"] = relationship(
        "RescueTeam", back_populates="locations"
    )


class Victim(Base):
    """Persistent victim location record (non-personal identifier only)."""

    __tablename__ = "victims"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    identifier: Mapped[str] = mapped_column(String(120), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    priority: Mapped[str] = mapped_column(String(24), default="High", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="Pending", nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class Obstacle(Base):
    """Persistent obstacle / blocked-area record."""

    __tablename__ = "obstacles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    obstacle_type: Mapped[str] = mapped_column(String(64), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class HazardZone(Base):
    """Persistent simulated or manually entered hazard-zone record."""

    __tablename__ = "hazard_zones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    hazard_type: Mapped[str] = mapped_column(String(64), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), default="High", nullable=False)
    radius: Mapped[float] = mapped_column(Float, default=180.0, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )


class Mission(Base):
    """Persistent rescue mission record."""

    __tablename__ = "missions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="Active", nullable=False)
    priority: Mapped[str] = mapped_column(String(24), default="High", nullable=False)
    rescue_team_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("rescue_teams.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    destination_latitude: Mapped[float] = mapped_column(Float, nullable=False)
    destination_longitude: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    rescue_team: Mapped[Optional["RescueTeam"]] = relationship(
        "RescueTeam", back_populates="missions"
    )
    routes: Mapped[List["RouteRecord"]] = relationship(
        "RouteRecord", back_populates="mission", cascade="all, delete-orphan"
    )


class RouteRecord(Base):
    """Persistent calculated route history record."""

    __tablename__ = "route_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    mission_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("missions.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    routing_engine: Mapped[str] = mapped_column(
        String(32), default="grid", nullable=False
    )
    algorithm: Mapped[str] = mapped_column(String(32), nullable=False)
    strategy: Mapped[str] = mapped_column(String(32), nullable=False)
    movement_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    start_coordinates: Mapped[list] = mapped_column(JSON, nullable=False)
    goal_coordinates: Mapped[list] = mapped_column(JSON, nullable=False)
    original_start: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    original_goal: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    snapped_start: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    snapped_goal: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    path: Mapped[list] = mapped_column(JSON, nullable=False)
    geometry: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    distance_m: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    movement_cost: Mapped[float] = mapped_column(Float, nullable=False)
    risk_cost: Mapped[float] = mapped_column(Float, nullable=False)
    total_risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    total_cost: Mapped[float] = mapped_column(Float, nullable=False)
    path_length: Mapped[int] = mapped_column(Integer, nullable=False)
    explored_nodes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expanded_nodes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    execution_time_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    mission: Mapped[Optional["Mission"]] = relationship(
        "Mission", back_populates="routes"
    )
