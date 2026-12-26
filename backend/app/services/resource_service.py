"""Database CRUD service layer for rescue teams, victims, obstacles, hazards, missions, and routes."""

from __future__ import annotations

from typing import List, Optional, Type, TypeVar

from fastapi import HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.resources import (
    HazardZone,
    Mission,
    Obstacle,
    RescueTeam,
    RouteRecord,
    Victim,
)
from app.schemas.route import RoutePlanResponse

ModelT = TypeVar("ModelT")


def list_records(db: Session, model: Type[ModelT]) -> List[ModelT]:
    """Return all rows for the given ORM model ordered by descending ID."""
    stmt = select(model).order_by(model.id.desc())  # type: ignore[attr-defined]
    return list(db.scalars(stmt).all())


def get_record_or_404(
    db: Session,
    model: Type[ModelT],
    record_id: int,
    label: str,
) -> ModelT:
    """Fetch a record by primary key or raise HTTP 404."""
    record = db.get(model, record_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{label} with id {record_id} not found.",
        )
    return record


def create_record(
    db: Session,
    model: Type[ModelT],
    payload: BaseModel,
    conflict_message: str = "Resource conflict.",
) -> ModelT:
    """Insert a new ORM record with transaction rollback on integrity errors."""
    record = model(**payload.model_dump())
    db.add(record)
    try:
        db.commit()
        db.refresh(record)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=conflict_message,
        ) from exc
    return record


def update_record(
    db: Session,
    model: Type[ModelT],
    record_id: int,
    payload: BaseModel,
    label: str,
    conflict_message: str = "Resource conflict.",
) -> ModelT:
    """Partially update an existing ORM record."""
    record = get_record_or_404(db, model, record_id, label)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(record, field, value)

    try:
        db.commit()
        db.refresh(record)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=conflict_message,
        ) from exc
    return record


def delete_record(
    db: Session,
    model: Type[ModelT],
    record_id: int,
    label: str,
) -> None:
    """Delete an ORM record by primary key or raise HTTP 404."""
    record = get_record_or_404(db, model, record_id, label)
    db.delete(record)
    db.commit()


def ensure_team_exists(db: Session, rescue_team_id: Optional[int]) -> None:
    """Validate optional rescue_team_id foreign key."""
    if rescue_team_id is not None:
        get_record_or_404(db, RescueTeam, rescue_team_id, "RescueTeam")


def ensure_mission_exists(db: Session, mission_id: Optional[int]) -> None:
    """Validate optional mission_id foreign key."""
    if mission_id is not None:
        get_record_or_404(db, Mission, mission_id, "Mission")


def save_route_record(
    db: Session,
    response: RoutePlanResponse,
    mission_id: Optional[int] = None,
) -> RouteRecord:
    """Persist a successful route calculation in RouteRecord."""
    ensure_mission_exists(db, mission_id)
    record = RouteRecord(
        mission_id=mission_id,
        routing_engine="grid",
        algorithm=response.algorithm,
        strategy=response.strategy,
        movement_mode=response.movement_mode,
        start_coordinates=response.start,
        goal_coordinates=response.goal,
        path=response.path,
        geometry=response.geo_path,
        movement_cost=response.movement_cost,
        risk_cost=response.risk_cost,
        total_risk_score=response.total_risk_score,
        total_cost=response.total_cost,
        path_length=response.path_length,
        explored_nodes=response.explored_nodes,
        expanded_nodes=response.expanded_nodes,
        execution_time_ms=response.execution_time_ms,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def save_road_route_record(
    db: Session,
    response,
    mission_id: Optional[int] = None,
) -> RouteRecord:
    """Persist a successful road-network route calculation in RouteRecord."""
    ensure_mission_exists(db, mission_id)
    record = RouteRecord(
        mission_id=mission_id,
        routing_engine="road_network",
        algorithm=response.algorithm,
        strategy=response.strategy,
        movement_mode="directed_road",
        start_coordinates=response.original_start or [0.0, 0.0],
        goal_coordinates=response.original_goal or [0.0, 0.0],
        original_start=response.original_start,
        original_goal=response.original_goal,
        snapped_start=response.snapped_start,
        snapped_goal=response.snapped_goal,
        path=response.geometry,
        geometry=response.geometry,
        distance_m=response.distance_m,
        movement_cost=response.movement_cost,
        risk_cost=response.risk_cost,
        total_risk_score=response.total_risk_score,
        total_cost=response.total_cost,
        path_length=response.steps,
        explored_nodes=response.explored_nodes,
        expanded_nodes=response.expanded_nodes,
        execution_time_ms=response.execution_time_ms,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
