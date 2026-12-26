"""Phase 8 backend tests for dynamic rerouting, multi-victim planning, and persistence."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import app.models.resources  # noqa: F401
from app.database.base import Base
from app.database.session import get_db
from app.main import app as fastapi_app


@pytest.fixture()
def phase8_client(tmp_path):
    """FastAPI TestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_phase8.db"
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

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    fastapi_app.dependency_overrides[get_db] = override_db
    with TestClient(fastapi_app) as client:
        yield client
    fastapi_app.dependency_overrides.clear()
    engine.dispose()


def test_dynamic_reroute_after_obstacle_and_persistence(phase8_client):
    # Initial clear 3x5 grid
    initial_grid = [[0] * 5 for _ in range(3)]
    plan_res = phase8_client.post(
        "/api/routes/plan",
        json={
            "grid": initial_grid,
            "start": [0, 0],
            "goal": [0, 4],
            "movement_mode": "4",
            "strategy": "shortest",
        },
    ).json()
    original_path = plan_res["path"]
    assert [0, 2] in original_path

    # Add obstacle at [0, 2] invalidating original_path
    updated_grid = [
        [0, 0, 1, 0, 0],
        [0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0],
    ]
    reroute_res = phase8_client.post(
        "/api/routes/reroute",
        json={
            "grid": updated_grid,
            "start": [0, 0],
            "goal": [0, 4],
            "movement_mode": "4",
            "strategy": "shortest",
            "original_path": original_path,
            "original_total_cost": plan_res["total_cost"],
            "persist": True,
        },
    )
    assert reroute_res.status_code == 200
    data = reroute_res.json()
    assert data["rerouted"] is True
    assert data["original_path_valid"] is False
    assert len(data["invalidation_reasons"]) >= 1
    assert [0, 2] not in data["updated_route"]["path"]
    assert data["updated_route"]["route_record_id"] is not None
    assert len(phase8_client.get("/api/routes/history").json()) == 1


def test_dynamic_reroute_after_hazard_change_and_no_alternative(phase8_client):
    original_path = [[0, 0], [0, 1], [0, 2]]
    hazard_grid = [
        [0, 2, 0],
        [0, 0, 0],
    ]
    res = phase8_client.post(
        "/api/routes/reroute",
        json={
            "grid": hazard_grid,
            "start": [0, 0],
            "goal": [0, 2],
            "movement_mode": "4",
            "allow_hazards": False,
            "original_path": original_path,
        },
    )
    assert res.status_code == 200
    assert res.json()["original_path_valid"] is False
    assert [0, 1] not in res.json()["updated_route"]["path"]

    # Completely blocked -> 404
    blocked_grid = [
        [0, 1, 0],
        [0, 1, 0],
    ]
    no_route = phase8_client.post(
        "/api/routes/reroute",
        json={
            "grid": blocked_grid,
            "start": [0, 0],
            "goal": [0, 2],
            "movement_mode": "4",
            "original_path": original_path,
        },
    )
    assert no_route.status_code == 404


def test_multi_victim_planning_and_unreachable_reporting(phase8_client):
    grid = [
        [0, 0, 0, 1, 0],
        [0, 0, 0, 1, 0],
        [0, 0, 0, 1, 0],
        [0, 0, 0, 1, 0],
    ]
    res = phase8_client.post(
        "/api/routes/multi-victim",
        json={
            "grid": grid,
            "start": [0, 0],
            "victims": [
                {"id": "V1", "label": "Far", "coord": [3, 2], "priority": "Low"},
                {"id": "V2", "label": "Near", "coord": [0, 2], "priority": "Critical"},
                {"id": "V3", "label": "Walled Off", "coord": [2, 4], "priority": "High"},
            ],
            "return_to_base": True,
            "ordering_strategy": "nearest_neighbor",
            "movement_mode": "4",
            "strategy": "balanced",
            "persist": True,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["visiting_order"] == ["V2", "V1"]
    assert len(data["unreachable_victims"]) == 1
    assert data["unreachable_victims"][0]["id"] == "V3"
    assert len(data["segments"]) == 3  # V2 -> V1 -> BASE
    assert data["combined_path"][-1] == [0, 0]
    assert data["route_record_id"] is not None
    assert "does not guarantee globally optimal" in data["note"].lower()
