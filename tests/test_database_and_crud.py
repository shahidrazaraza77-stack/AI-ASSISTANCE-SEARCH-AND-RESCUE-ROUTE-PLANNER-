"""Database and CRUD API integration tests using an isolated temporary SQLite DB."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import sessionmaker

import app.models.resources  # noqa: F401
from app.database.base import Base
from app.database.session import get_db
from app.main import app as fastapi_app


@pytest.fixture()
def db_client(tmp_path):
    """Provide a FastAPI TestClient wired to a fresh temporary SQLite database."""
    db_file = tmp_path / "test_sar.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(test_engine, "connect")
    def _fk_pragma(dbapi_conn, _rec):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine, future=True
    )

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    fastapi_app.dependency_overrides[get_db] = override_get_db
    with TestClient(fastapi_app) as client:
        yield client, test_engine
    fastapi_app.dependency_overrides.clear()
    test_engine.dispose()


def test_database_tables_created(db_client):
    _, engine = db_client
    tables = set(inspect(engine).get_table_names())
    assert {
        "rescue_teams",
        "team_locations",
        "victims",
        "obstacles",
        "hazard_zones",
        "missions",
        "route_records",
    }.issubset(tables)


def test_rescue_team_crud_and_conflict(db_client):
    client, _ = db_client
    res = client.post(
        "/api/teams",
        json={
            "name": "Team Alpha",
            "team_leader": "Capt. Verma",
            "contact_number": "+91-9876543210",
            "team_type": "Medical",
            "member_count": 6,
            "latitude": 30.3165,
            "longitude": 78.0322,
            "status": "Available",
        },
    )
    assert res.status_code == 201
    team_data = res.json()
    team_id = team_data["id"]
    assert team_data["team_type"] == "Medical"
    assert team_data["member_count"] == 6

    # Duplicate name -> 409 Conflict
    dup = client.post(
        "/api/teams",
        json={"name": "Team Alpha", "latitude": 30.31, "longitude": 78.03},
    )
    assert dup.status_code == 409

    # Invalid coordinates / member_count -> 422
    assert (
        client.post(
            "/api/teams",
            json={"name": "Bad Team", "latitude": 95.0, "longitude": 78.0, "member_count": 0},
        ).status_code
        == 422
    )

    assert len(client.get("/api/teams").json()) == 1
    assert client.get(f"/api/teams/{team_id}").status_code == 200

    upd = client.put(f"/api/teams/{team_id}", json={"status": "Busy", "member_count": 8})
    assert upd.status_code == 200
    assert upd.json()["status"] == "Busy"
    assert upd.json()["member_count"] == 8

    # Record GPS location update -> updates team coords and appends history
    gps = client.post(
        f"/api/teams/{team_id}/location",
        json={
            "latitude": 30.3199,
            "longitude": 78.0345,
            "accuracy_m": 12.5,
            "source": "browser_gps",
        },
    )
    assert gps.status_code == 201
    assert gps.json()["accuracy_m"] == 12.5
    assert client.get(f"/api/teams/{team_id}").json()["latitude"] == 30.3199
    assert len(client.get(f"/api/teams/{team_id}/locations").json()) == 1

    # Invalid GPS coordinates / missing team
    assert (
        client.post(
            f"/api/teams/{team_id}/location",
            json={"latitude": 95.0, "longitude": 78.0},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/teams/9999/location",
            json={"latitude": 30.31, "longitude": 78.03},
        ).status_code
        == 404
    )

    assert client.delete(f"/api/teams/{team_id}").status_code == 204
    assert client.get(f"/api/teams/{team_id}").status_code == 404


def test_victim_crud_and_validation(db_client):
    client, _ = db_client
    res = client.post(
        "/api/victims",
        json={
            "identifier": "VIC-SIM-01",
            "latitude": 30.3248,
            "longitude": 78.0412,
            "priority": "Critical",
        },
    )
    assert res.status_code == 201
    vid = res.json()["id"]

    upd = client.put(f"/api/victims/{vid}", json={"status": "Rescued"})
    assert upd.status_code == 200
    assert upd.json()["status"] == "Rescued"

    # Invalid coordinates / priority / status -> 422
    assert (
        client.post(
            "/api/victims",
            json={"identifier": "BAD", "latitude": 95.0, "longitude": 78.0},
        ).status_code
        == 422
    )
    assert (
        client.put(f"/api/victims/{vid}", json={"priority": "Urgent"}).status_code
        == 422
    )
    assert client.delete(f"/api/victims/{vid}").status_code == 204


def test_obstacle_and_hazard_zone_crud_and_validation(db_client):
    client, _ = db_client
    obs = client.post(
        "/api/obstacles",
        json={
            "obstacle_type": "Blocked Road",
            "latitude": 30.3195,
            "longitude": 78.0372,
        },
    )
    assert obs.status_code == 201
    oid = obs.json()["id"]
    assert client.put(f"/api/obstacles/{oid}", json={"is_active": False}).json()["is_active"] is False
    assert client.delete(f"/api/obstacles/{oid}").status_code == 204

    haz = client.post(
        "/api/hazards",
        json={
            "hazard_type": "Flood Zone",
            "latitude": 30.3134,
            "longitude": 78.0398,
            "severity": "High",
            "radius": 220.0,
        },
    )
    assert haz.status_code == 201
    hid = haz.json()["id"]

    # Invalid negative/zero radius -> 422
    assert (
        client.post(
            "/api/hazards",
            json={
                "hazard_type": "Fire Zone",
                "latitude": 30.31,
                "longitude": 78.03,
                "radius": -10.0,
            },
        ).status_code
        == 422
    )
    assert client.delete(f"/api/hazards/{hid}").status_code == 204


def test_mission_fk_and_route_history_persistence(db_client):
    client, _ = db_client
    team = client.post(
        "/api/teams",
        json={"name": "Team Bravo", "latitude": 30.31, "longitude": 78.03},
    ).json()

    # Invalid foreign key -> 404
    bad_mission = client.post(
        "/api/missions",
        json={
            "name": "Invalid FK Mission",
            "rescue_team_id": 9999,
            "destination_latitude": 30.32,
            "destination_longitude": 78.04,
        },
    )
    assert bad_mission.status_code == 404

    mission = client.post(
        "/api/missions",
        json={
            "name": "Sector A Evacuation",
            "rescue_team_id": team["id"],
            "destination_latitude": 30.3248,
            "destination_longitude": 78.0412,
        },
    )
    assert mission.status_code == 201
    mid = mission.json()["id"]

    # Persist successful route linked to mission
    plan = client.post(
        "/api/routes/plan",
        json={
            "grid": [[0, 0, 0], [0, 1, 0], [0, 0, 0]],
            "start": [0, 0],
            "goal": [2, 2],
            "algorithm": "astar",
            "strategy": "balanced",
            "persist": True,
            "mission_id": mid,
        },
    )
    assert plan.status_code == 200
    rec_id = plan.json()["route_record_id"]
    assert rec_id is not None

    history = client.get("/api/routes/history").json()
    assert len(history) == 1
    assert history[0]["mission_id"] == mid
    assert client.get(f"/api/routes/history/{rec_id}").status_code == 200

    # Failed route with persist=True must NOT create a RouteRecord
    failed = client.post(
        "/api/routes/plan",
        json={
            "grid": [[0, 1, 0], [0, 1, 0], [0, 1, 0]],
            "start": [0, 0],
            "goal": [2, 2],
            "persist": True,
        },
    )
    assert failed.status_code == 404
    assert len(client.get("/api/routes/history").json()) == 1

    # Deleting mission cascades to RouteRecord
    assert client.delete(f"/api/missions/{mid}").status_code == 204
    assert client.get(f"/api/routes/history/{rec_id}").status_code == 404
