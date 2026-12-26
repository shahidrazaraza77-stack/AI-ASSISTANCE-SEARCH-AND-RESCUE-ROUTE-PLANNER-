"""Pydantic v2 schemas for persistent search-and-rescue resources and route history."""

from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

TeamStatus = Literal["Available", "Busy", "Deployed", "Standby", "Offline"]
TeamType = Literal["Medical", "Fire", "Disaster Response", "General Rescue"]
PriorityLevel = Literal["Critical", "High", "Medium", "Low"]
VictimStatus = Literal["Pending", "In Progress", "Rescued"]
ObstacleType = Literal[
    "Blocked Road",
    "Building Collapse",
    "Flooded Area",
    "Restricted Area",
]
HazardType = Literal[
    "Flood Zone",
    "Fire Zone",
    "Structural Danger Zone",
    "Restricted Zone",
]
MissionStatus = Literal["Active", "Pending", "Completed", "Cancelled"]


class RescueTeamCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    team_leader: Optional[str] = Field(default=None, max_length=120)
    contact_number: Optional[str] = Field(default=None, max_length=40)
    team_type: TeamType = "General Rescue"
    member_count: int = Field(default=4, ge=1, le=500)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    status: TeamStatus = "Available"


class RescueTeamUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    team_leader: Optional[str] = Field(default=None, max_length=120)
    contact_number: Optional[str] = Field(default=None, max_length=40)
    team_type: Optional[TeamType] = None
    member_count: Optional[int] = Field(default=None, ge=1, le=500)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    status: Optional[TeamStatus] = None


class RescueTeamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    team_leader: Optional[str] = None
    contact_number: Optional[str] = None
    team_type: str = "General Rescue"
    member_count: int = 4
    latitude: float
    longitude: float
    status: str
    created_at: datetime
    updated_at: datetime


class TeamLocationCreate(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    accuracy_m: Optional[float] = Field(default=None, ge=0.0)
    source: Literal["browser_gps", "manual"] = "browser_gps"


class TeamLocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rescue_team_id: int
    latitude: float
    longitude: float
    accuracy_m: Optional[float] = None
    source: str
    recorded_at: datetime


class VictimCreate(BaseModel):
    identifier: str = Field(..., min_length=1, max_length=120)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    priority: PriorityLevel = "High"
    status: VictimStatus = "Pending"
    description: Optional[str] = None


class VictimUpdate(BaseModel):
    identifier: Optional[str] = Field(default=None, min_length=1, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    priority: Optional[PriorityLevel] = None
    status: Optional[VictimStatus] = None
    description: Optional[str] = None


class VictimResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    identifier: str
    latitude: float
    longitude: float
    priority: str
    status: str
    description: Optional[str]
    created_at: datetime
    updated_at: datetime


class ObstacleCreate(BaseModel):
    obstacle_type: ObstacleType
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    description: Optional[str] = None
    is_active: bool = True


class ObstacleUpdate(BaseModel):
    obstacle_type: Optional[ObstacleType] = None
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ObstacleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    obstacle_type: str
    latitude: float
    longitude: float
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class HazardZoneCreate(BaseModel):
    hazard_type: HazardType
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    severity: PriorityLevel = "High"
    radius: float = Field(default=180.0, gt=0.0, le=50000.0)
    description: Optional[str] = None
    is_active: bool = True


class HazardZoneUpdate(BaseModel):
    hazard_type: Optional[HazardType] = None
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    severity: Optional[PriorityLevel] = None
    radius: Optional[float] = Field(default=None, gt=0.0, le=50000.0)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class HazardZoneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hazard_type: str
    latitude: float
    longitude: float
    severity: str
    radius: float
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class MissionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=140)
    description: Optional[str] = None
    status: MissionStatus = "Active"
    priority: PriorityLevel = "High"
    rescue_team_id: Optional[int] = Field(default=None, gt=0)
    destination_latitude: float = Field(..., ge=-90.0, le=90.0)
    destination_longitude: float = Field(..., ge=-180.0, le=180.0)


class MissionUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=140)
    description: Optional[str] = None
    status: Optional[MissionStatus] = None
    priority: Optional[PriorityLevel] = None
    rescue_team_id: Optional[int] = Field(default=None, gt=0)
    destination_latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    destination_longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)


class MissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str]
    status: str
    priority: str
    rescue_team_id: Optional[int]
    destination_latitude: float
    destination_longitude: float
    created_at: datetime
    updated_at: datetime


class RouteRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mission_id: Optional[int]
    routing_engine: str = "grid"
    algorithm: str
    strategy: str
    movement_mode: str
    start_coordinates: List[float]
    goal_coordinates: List[float]
    original_start: Optional[List[float]] = None
    original_goal: Optional[List[float]] = None
    snapped_start: Optional[List[float]] = None
    snapped_goal: Optional[List[float]] = None
    path: List[List[float]]
    geometry: Optional[List[List[float]]] = None
    distance_m: Optional[float] = None
    movement_cost: float
    risk_cost: float
    total_risk_score: float
    total_cost: float
    path_length: int
    explored_nodes: int
    expanded_nodes: int
    execution_time_ms: float
    created_at: datetime
