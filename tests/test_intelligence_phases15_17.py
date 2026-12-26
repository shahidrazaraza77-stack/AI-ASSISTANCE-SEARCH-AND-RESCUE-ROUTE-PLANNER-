"""Tests for Phases 15-17: RoadRisk, Auto-Rerouting Alerts, and Team Coordination."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import app.models.disaster  # noqa: F401
import app.models.resources  # noqa: F401
from app.api.india_data import get_india_region_manager
from app.database.base import Base
from app.database.session import get_db
from app.main import app as fastapi_app
from app.main import settings
from app.models.disaster import HazardEvent
from app.models.resources import Mission, RescueTeam, RouteRecord, Victim
from app.road_network.graph_utils import RoadGraph, haversine_distance_m
from app.road_network.india_region_manager import IndiaRegionEntry, IndiaRegionManager
from app.road_network.road_edge import RoadEdge
from app.road_network.road_node import RoadNode


@pytest.fixture()
def intel_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_phase15_17.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _fk(conn, _rec):
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(settings, "enable_scheduler", False)

    # Synthetic diamond road graph: 1 -> 2 -> 3 (direct) and 1 -> 4 -> 3 (detour)
    g = RoadGraph(
        nodes=[
            RoadNode(1, 30.3165, 78.0322),
            RoadNode(2, 30.3185, 78.0335),
            RoadNode(3, 30.3210, 78.0355),
            RoadNode(4, 30.3165, 78.0370),
        ]
    )
    coords = {n.id: (n.latitude, n.longitude) for n in g.nodes.values()}
    for eid, u, v in [("e12", 1, 2), ("e23", 2, 3), ("e14", 1, 4), ("e43", 4, 3)]:
        g.add_edge(RoadEdge(eid, u, v, haversine_distance_m(*coords[u], *coords[v])))

    mgr = IndiaRegionManager(pbf_path=tmp_path / "none.pbf", cache_dir=tmp_path / "cache")
    mgr._memory_cache["reg1"] = g
    mgr.active_region_id = "reg1"
    mgr.get_active_region_entry = lambda: IndiaRegionEntry(
        region_id="reg1",
        bounds=(30.31, 30.33, 78.02, 78.05),
        node_count=4,
        edge_count=4,
        cache_path=tmp_path / "reg1.graphml",
        file_size_bytes=100,
        extraction_time_s=0.1,
        extracted_at="2026-12-26T00:00:00Z",
        graph=g,
    )

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    fastapi_app.dependency_overrides[get_db] = override_db
    fastapi_app.dependency_overrides[get_india_region_manager] = lambda: mgr

    with TestClient(fastapi_app) as client:
        yield client, SessionLocal

    fastapi_app.dependency_overrides.clear()
    engine.dispose()


def test_road_risk_auto_reroute_and_team_coordination(intel_client):
    client, SessionLocal = intel_client
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        t1 = RescueTeam(name="Alpha", latitude=30.3165, longitude=78.0322, status="Available")
        t2 = RescueTeam(name="Bravo", latitude=30.3165, longitude=78.0370, status="Available")
        v1 = Victim(identifier="V-CRIT", latitude=30.3210, longitude=78.0355, priority="Critical")
        v2 = Victim(identifier="V-MED", latitude=30.3185, longitude=78.0335, priority="Medium")
        db.add_all([t1, t2, v1, v2])
        db.commit()
        db.refresh(t1)

        mission = Mission(
            name="Evacuate V-CRIT",
            status="Active",
            priority="Critical",
            rescue_team_id=t1.id,
            destination_latitude=30.3210,
            destination_longitude=78.0355,
        )
        db.add(mission)
        db.commit()
        db.refresh(mission)

        # Initial route along e12 -> e23
        db.add(
            RouteRecord(
                mission_id=mission.id,
                routing_engine="india_pbf",
                algorithm="road_astar",
                strategy="balanced",
                movement_mode="directed_road",
                start_coordinates=[30.3165, 78.0322],
                goal_coordinates=[30.3210, 78.0355],
                path=[[30.3165, 78.0322], [30.3185, 78.0335], [30.3210, 78.0355]],
                geometry=[[30.3165, 78.0322], [30.3185, 78.0335], [30.3210, 78.0355]],
                distance_m=590.0,
                movement_cost=590.0,
                risk_cost=0.0,
                total_risk_score=0.0,
                total_cost=590.0,
                path_length=2,
            )
        )

        # Confirmed blocked event on e12
        db.add(
            HazardEvent(
                source_name="manual",
                hazard_type="flood",
                latitude=30.3175,
                longitude=78.0328,
                radius_m=80.0,
                severity="Critical",
                confidence="official_bulletin",
                status="CONFIRMED BLOCKED",
                affected_edge_ids=["e12"],
                observed_at=now - timedelta(hours=1),
                expires_at=now + timedelta(hours=23),
                is_active=True,
            )
        )
        db.commit()

    # Phase 15: Calculate RoadRisk
    rr = client.post("/api/road-risks/calculate")
    assert rr.status_code == 200
    assert rr.json()["blocked_edges"] == 1
    risks = client.get("/api/road-risks").json()
    assert risks[0]["is_confirmed_blocked"] is True
    assert "IMPASSABLE" in risks[0]["explanation"]

    # Phase 16: Monitor active missions -> auto-reroutes around e12 via e14 -> e43 & creates AlertRecord
    mon = client.post("/api/missions/monitor-reroute").json()
    assert mon["missions_checked"] == 1
    assert mon["rerouted_missions"] == 1
    assert mon["alerts_created"] == 1

    alerts = client.get("/api/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["is_acknowledged"] is False
    ack = client.put(f"/api/alerts/{alerts[0]['id']}/acknowledge").json()
    assert ack["is_acknowledged"] is True

    # Phase 17: Multi-team coordination assigns unique teams to unique victims
    coord = client.post("/api/coordination/assign").json()
    assert len(coord["assignments"]) == 2
    assigned_teams = {a["team_id"] for a in coord["assignments"]}
    assigned_victims = {a["victim_id"] for a in coord["assignments"]}
    assert len(assigned_teams) == 2
    assert len(assigned_victims) == 2
