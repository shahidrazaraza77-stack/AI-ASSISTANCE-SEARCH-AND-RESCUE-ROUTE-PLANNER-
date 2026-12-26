"""FastAPI CRUD routers for rescue teams, victims, obstacles, hazards, and missions."""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.resources import (
    HazardZone,
    Mission,
    Obstacle,
    RescueTeam,
    TeamLocation,
    Victim,
)
from app.schemas.resources import (
    HazardZoneCreate,
    HazardZoneResponse,
    HazardZoneUpdate,
    MissionCreate,
    MissionResponse,
    MissionUpdate,
    ObstacleCreate,
    ObstacleResponse,
    ObstacleUpdate,
    RescueTeamCreate,
    RescueTeamResponse,
    RescueTeamUpdate,
    TeamLocationCreate,
    TeamLocationResponse,
    VictimCreate,
    VictimResponse,
    VictimUpdate,
)
from app.services.resource_service import (
    create_record,
    delete_record,
    ensure_team_exists,
    get_record_or_404,
    list_records,
    update_record,
)

teams_router = APIRouter(prefix="/api/teams", tags=["Rescue Teams"])
victims_router = APIRouter(prefix="/api/victims", tags=["Victims"])
obstacles_router = APIRouter(prefix="/api/obstacles", tags=["Obstacles"])
hazards_router = APIRouter(prefix="/api/hazards", tags=["Hazard Zones"])
missions_router = APIRouter(prefix="/api/missions", tags=["Missions"])


# --- Rescue Teams ---
@teams_router.get("", response_model=List[RescueTeamResponse])
def list_teams(db: Session = Depends(get_db)) -> List[RescueTeam]:
    return list_records(db, RescueTeam)


@teams_router.get("/{team_id}", response_model=RescueTeamResponse)
def get_team(team_id: int, db: Session = Depends(get_db)) -> RescueTeam:
    return get_record_or_404(db, RescueTeam, team_id, "RescueTeam")


@teams_router.post("", response_model=RescueTeamResponse, status_code=status.HTTP_201_CREATED)
def create_team(payload: RescueTeamCreate, db: Session = Depends(get_db)) -> RescueTeam:
    return create_record(
        db,
        RescueTeam,
        payload,
        conflict_message="A rescue team with this name already exists.",
    )


@teams_router.put("/{team_id}", response_model=RescueTeamResponse)
def update_team(
    team_id: int,
    payload: RescueTeamUpdate,
    db: Session = Depends(get_db),
) -> RescueTeam:
    return update_record(
        db,
        RescueTeam,
        team_id,
        payload,
        "RescueTeam",
        conflict_message="A rescue team with this name already exists.",
    )


@teams_router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_team(team_id: int, db: Session = Depends(get_db)) -> Response:
    delete_record(db, RescueTeam, team_id, "RescueTeam")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@teams_router.post(
    "/{team_id}/location",
    response_model=TeamLocationResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_team_location(
    team_id: int,
    payload: TeamLocationCreate,
    db: Session = Depends(get_db),
) -> TeamLocation:
    """Record a timestamped GPS/manual location and update RescueTeam coordinates."""
    team = get_record_or_404(db, RescueTeam, team_id, "RescueTeam")
    loc = TeamLocation(
        rescue_team_id=team.id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        accuracy_m=payload.accuracy_m,
        source=payload.source,
    )
    team.latitude = payload.latitude
    team.longitude = payload.longitude
    db.add(loc)
    db.commit()
    db.refresh(loc)
    return loc


@teams_router.get("/{team_id}/locations", response_model=List[TeamLocationResponse])
def list_team_locations(
    team_id: int,
    db: Session = Depends(get_db),
) -> List[TeamLocation]:
    """Retrieve timestamped location history for a RescueTeam."""
    get_record_or_404(db, RescueTeam, team_id, "RescueTeam")
    from sqlalchemy import select

    stmt = (
        select(TeamLocation)
        .where(TeamLocation.rescue_team_id == team_id)
        .order_by(TeamLocation.id.desc())
    )
    return list(db.scalars(stmt).all())


# --- Victims ---
@victims_router.get("", response_model=List[VictimResponse])
def list_victims(db: Session = Depends(get_db)) -> List[Victim]:
    return list_records(db, Victim)


@victims_router.get("/{victim_id}", response_model=VictimResponse)
def get_victim(victim_id: int, db: Session = Depends(get_db)) -> Victim:
    return get_record_or_404(db, Victim, victim_id, "Victim")


@victims_router.post("", response_model=VictimResponse, status_code=status.HTTP_201_CREATED)
def create_victim(payload: VictimCreate, db: Session = Depends(get_db)) -> Victim:
    return create_record(db, Victim, payload)


@victims_router.put("/{victim_id}", response_model=VictimResponse)
def update_victim(
    victim_id: int,
    payload: VictimUpdate,
    db: Session = Depends(get_db),
) -> Victim:
    return update_record(db, Victim, victim_id, payload, "Victim")


@victims_router.delete("/{victim_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_victim(victim_id: int, db: Session = Depends(get_db)) -> Response:
    delete_record(db, Victim, victim_id, "Victim")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Obstacles ---
@obstacles_router.get("", response_model=List[ObstacleResponse])
def list_obstacles(db: Session = Depends(get_db)) -> List[Obstacle]:
    return list_records(db, Obstacle)


@obstacles_router.get("/{obstacle_id}", response_model=ObstacleResponse)
def get_obstacle(obstacle_id: int, db: Session = Depends(get_db)) -> Obstacle:
    return get_record_or_404(db, Obstacle, obstacle_id, "Obstacle")


@obstacles_router.post("", response_model=ObstacleResponse, status_code=status.HTTP_201_CREATED)
def create_obstacle(payload: ObstacleCreate, db: Session = Depends(get_db)) -> Obstacle:
    return create_record(db, Obstacle, payload)


@obstacles_router.put("/{obstacle_id}", response_model=ObstacleResponse)
def update_obstacle(
    obstacle_id: int,
    payload: ObstacleUpdate,
    db: Session = Depends(get_db),
) -> Obstacle:
    return update_record(db, Obstacle, obstacle_id, payload, "Obstacle")


@obstacles_router.delete("/{obstacle_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_obstacle(obstacle_id: int, db: Session = Depends(get_db)) -> Response:
    delete_record(db, Obstacle, obstacle_id, "Obstacle")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Hazard Zones ---
@hazards_router.get("", response_model=List[HazardZoneResponse])
def list_hazards(db: Session = Depends(get_db)) -> List[HazardZone]:
    return list_records(db, HazardZone)


@hazards_router.get("/{hazard_id}", response_model=HazardZoneResponse)
def get_hazard(hazard_id: int, db: Session = Depends(get_db)) -> HazardZone:
    return get_record_or_404(db, HazardZone, hazard_id, "HazardZone")


@hazards_router.post("", response_model=HazardZoneResponse, status_code=status.HTTP_201_CREATED)
def create_hazard(payload: HazardZoneCreate, db: Session = Depends(get_db)) -> HazardZone:
    return create_record(db, HazardZone, payload)


@hazards_router.put("/{hazard_id}", response_model=HazardZoneResponse)
def update_hazard(
    hazard_id: int,
    payload: HazardZoneUpdate,
    db: Session = Depends(get_db),
) -> HazardZone:
    return update_record(db, HazardZone, hazard_id, payload, "HazardZone")


@hazards_router.delete("/{hazard_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_hazard(hazard_id: int, db: Session = Depends(get_db)) -> Response:
    delete_record(db, HazardZone, hazard_id, "HazardZone")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Missions ---
@missions_router.get("", response_model=List[MissionResponse])
def list_missions(db: Session = Depends(get_db)) -> List[Mission]:
    return list_records(db, Mission)


@missions_router.get("/{mission_id}", response_model=MissionResponse)
def get_mission(mission_id: int, db: Session = Depends(get_db)) -> Mission:
    return get_record_or_404(db, Mission, mission_id, "Mission")


@missions_router.post("", response_model=MissionResponse, status_code=status.HTTP_201_CREATED)
def create_mission(payload: MissionCreate, db: Session = Depends(get_db)) -> Mission:
    ensure_team_exists(db, payload.rescue_team_id)
    return create_record(db, Mission, payload)


@missions_router.put("/{mission_id}", response_model=MissionResponse)
def update_mission(
    mission_id: int,
    payload: MissionUpdate,
    db: Session = Depends(get_db),
) -> Mission:
    if payload.rescue_team_id is not None:
        ensure_team_exists(db, payload.rescue_team_id)
    return update_record(db, Mission, mission_id, payload, "Mission")


@missions_router.delete("/{mission_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_mission(mission_id: int, db: Session = Depends(get_db)) -> Response:
    delete_record(db, Mission, mission_id, "Mission")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
