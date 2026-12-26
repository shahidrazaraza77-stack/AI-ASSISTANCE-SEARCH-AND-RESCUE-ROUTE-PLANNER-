"""Unit and API tests for Phase 14 automated hazard detection and road matching."""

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
from app.models.disaster import DataSource, HazardObservation
from app.road_network.graph_utils import RoadGraph, haversine_distance_m
from app.road_network.india_region_manager import IndiaRegionEntry, IndiaRegionManager
from app.road_network.road_edge import RoadEdge
from app.road_network.road_node import RoadNode


@pytest.fixture()
def hazard_client(tmp_path):
    db_file = tmp_path / "test_phase14.db"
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
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(settings, "enable_scheduler", False)

    # Synthetic RoadGraph around Dehradun
    g = RoadGraph(
        nodes=[
            RoadNode(1, 30.3165, 78.0322),
            RoadNode(2, 30.3210, 78.0355),
        ]
    )
    g.add_edge(
        RoadEdge(
            "e12",
            1,
            2,
            haversine_distance_m(30.3165, 78.0322, 30.3210, 78.0355),
        )
    )
    mgr = IndiaRegionManager(
        pbf_path=tmp_path / "none.pbf", cache_dir=tmp_path / "cache"
    )
    mgr._memory_cache["reg1"] = g
    mgr.active_region_id = "reg1"
    mgr.get_active_region_entry = lambda: IndiaRegionEntry(
        region_id="reg1",
        bounds=(30.31, 30.33, 78.02, 78.05),
        node_count=2,
        edge_count=1,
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
    monkeypatch.undo()
    engine.dispose()


def test_hazard_processing_road_matching_and_stale_expiry(hazard_client):
    client, SessionLocal = hazard_client
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        ds = DataSource(
            name="nasa_firms",
            display_name="NASA FIRMS",
            source_type="satellite_fire",
        )
        db.add(ds)
        db.commit()
        db.refresh(ds)

        # 1. Fresh fire near road edge e12 -> POTENTIALLY AFFECTED (never auto CONFIRMED BLOCKED)
        db.add(
            HazardObservation(
                data_source_id=ds.id,
                source_name="nasa_firms",
                external_id="fire-near-road",
                hazard_type="fire",
                latitude=30.3185,
                longitude=78.0338,
                severity="High",
                confidence="high",
                observed_at=now - timedelta(hours=1),
            )
        )
        # 2. Fresh fire far from road -> OBSERVED
        db.add(
            HazardObservation(
                data_source_id=ds.id,
                source_name="nasa_firms",
                external_id="fire-far",
                hazard_type="fire",
                latitude=30.4000,
                longitude=78.1000,
                severity="Medium",
                confidence="nominal",
                observed_at=now - timedelta(hours=1),
            )
        )
        # 3. Stale observation (48h old) -> marked stale, no event created
        db.add(
            HazardObservation(
                data_source_id=ds.id,
                source_name="nasa_firms",
                external_id="fire-stale",
                hazard_type="fire",
                latitude=30.3185,
                longitude=78.0338,
                severity="High",
                observed_at=now - timedelta(hours=48),
            )
        )
        db.commit()

    res = client.post("/api/hazard-events/process?ttl_hours=24")
    assert res.status_code == 200
    pdata = res.json()
    assert pdata["events_created"] == 2
    assert pdata["observations_marked_stale"] == 1
    assert pdata["matched_road_edges"] == 1

    events = client.get("/api/hazard-events").json()
    assert len(events) == 2
    statuses = {e["status"] for e in events}
    assert statuses == {"OBSERVED", "POTENTIALLY AFFECTED"}
    assert "CONFIRMED BLOCKED" not in statuses

    near_event = next(e for e in events if e["status"] == "POTENTIALLY AFFECTED")
    assert near_event["affected_edge_ids"] == ["e12"]

    # Explicit confirmation promotes to CONFIRMED BLOCKED
    conf = client.put(f"/api/hazard-events/{near_event['id']}/confirm-blocked")
    assert conf.status_code == 200
    assert conf.json()["status"] == "CONFIRMED BLOCKED"
