"""Unit and API tests for India-wide OSM PBF regional extraction and routing."""

from __future__ import annotations

import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import app.models.resources  # noqa: F401
from app.api.india_data import get_india_region_manager
from app.database.base import Base
from app.database.session import get_db
from app.main import app as fastapi_app
from app.road_network.graph_builder import build_road_graph_from_networkx
from app.road_network.india_region_manager import IndiaRegionManager
from app.road_network.pbf_extractor import (
    _is_drivable_way,
    _parse_oneway,
    build_nx_graph_from_extracted_ways,
    extract_region_from_pbf,
)


def _synthetic_extracted_nx():
    kept_ways = [
        (1001, [1, 2, 3], {"highway": "primary", "oneway": "yes", "name": "Rajpur Rd"}),
        (1002, [1, 4, 3], {"highway": "residential", "name": "Detour Ln"}),
        (1003, [3, 5], {"highway": "secondary", "oneway": "-1", "name": "Reverse Way"}),
    ]
    coords = {
        1: (30.3165, 78.0322),
        2: (30.3185, 78.0335),
        3: (30.3210, 78.0355),
        4: (30.3165, 78.0365),
        5: (30.3225, 78.0370),
    }
    return build_nx_graph_from_extracted_ways(kept_ways, coords)


def test_drivable_filter_and_oneway_parsing():
    assert _is_drivable_way({"highway": "primary"}) is True
    assert _is_drivable_way({"highway": "footway"}) is False
    assert _is_drivable_way({"highway": "residential", "access": "private"}) is False
    assert _is_drivable_way({"highway": "residential", "access": "private", "emergency": "yes"}) is True

    assert _parse_oneway({"highway": "primary", "oneway": "yes"}) == (True, False)
    assert _parse_oneway({"highway": "primary", "oneway": "-1"}) == (False, True)
    assert _parse_oneway({"highway": "tertiary", "junction": "roundabout"}) == (True, False)
    assert _parse_oneway({"highway": "residential"}) == (True, True)


def test_pbf_missing_and_bbox_limit_validation(tmp_path):
    with pytest.raises(FileNotFoundError):
        extract_region_from_pbf(tmp_path / "missing.osm.pbf", 30.31, 30.33, 78.02, 78.04)

    fake_pbf = tmp_path / "dummy.osm.pbf"
    fake_pbf.write_bytes(b"")
    with pytest.raises(ValueError, match="max_bbox_deg"):
        extract_region_from_pbf(fake_pbf, 28.0, 30.0, 77.0, 79.0)


def test_synthetic_pbf_graph_connectivity_and_reverse_oneway():
    nx_g = _synthetic_extracted_nx()
    rg = build_road_graph_from_networkx(nx_g)

    # Way 1003 has oneway=-1 (3 -> 5 becomes directed 5 -> 3)
    assert any(e.v == 3 for e in rg.neighbors(5))
    assert not any(e.v == 5 for e in rg.neighbors(3))

    # Way 1001 is oneway=yes (1 -> 3 via intermediate shape node 2)
    e13 = [e for e in rg.neighbors(1) if e.v == 3][0]
    assert len(e13.geometry) == 3  # Preserves intermediate node 2 geometry!


@pytest.fixture()
def india_api_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_india.db"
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

    fake_pbf = tmp_path / "india-latest.osm.pbf"
    fake_pbf.write_bytes(b"PBF_PLACEHOLDER")
    manager = IndiaRegionManager(pbf_path=fake_pbf, cache_dir=tmp_path / "india_cache")

    nx_g = _synthetic_extracted_nx()
    rg = build_road_graph_from_networkx(nx_g)
    monkeypatch.setattr(
        "app.road_network.india_region_manager.extract_region_from_pbf",
        lambda **kwargs: (nx_g, rg),
    )

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    fastapi_app.dependency_overrides[get_db] = override_db
    fastapi_app.dependency_overrides[get_india_region_manager] = lambda: manager

    with TestClient(fastapi_app) as client:
        yield client, manager

    fastapi_app.dependency_overrides.clear()
    engine.dispose()


def test_india_api_extract_cache_route_and_compare(india_api_client):
    client, _ = india_api_client

    st = client.get("/api/india-data/status").json()
    assert st["pbf_available"] is True
    assert st["cached_region_count"] == 0

    # Route before extraction -> 400
    pre = client.post(
        "/api/india-data/route",
        json={
            "start_lat": 30.3165,
            "start_lng": 78.0322,
            "goal_lat": 30.3210,
            "goal_lng": 78.0355,
        },
    )
    assert pre.status_code == 400

    # Extract region
    ext = client.post(
        "/api/india-data/extract",
        json={"center_lat": 30.31875, "center_lng": 78.03385, "radius_km": 2.0},
    )
    assert ext.status_code == 200
    reg_id = ext.json()["region_id"]
    assert Path(ext.json()["cache_path"]).exists()

    # List regions
    regs = client.get("/api/india-data/regions").json()
    assert len(regs) == 1 and regs[0]["region_id"] == reg_id

    # Plan A* and Compare A* vs Dijkstra
    route = client.post(
        "/api/india-data/route",
        json={
            "start_lat": 30.3165,
            "start_lng": 78.0322,
            "goal_lat": 30.3210,
            "goal_lng": 78.0355,
            "algorithm": "astar",
            "strategy": "balanced",
            "persist": True,
        },
    )
    assert route.status_code == 200
    assert len(route.json()["geometry"]) >= 2

    comp = client.post(
        "/api/india-data/compare",
        json={
            "start_lat": 30.3165,
            "start_lng": 78.0322,
            "goal_lat": 30.3210,
            "goal_lng": 78.0355,
            "strategy": "balanced",
        },
    )
    assert comp.status_code == 200
    assert comp.json()["optimal_costs_match"] is True
    assert math.isclose(
        comp.json()["astar"]["total_cost"],
        comp.json()["dijkstra"]["total_cost"],
        rel_tol=1e-6,
    )
