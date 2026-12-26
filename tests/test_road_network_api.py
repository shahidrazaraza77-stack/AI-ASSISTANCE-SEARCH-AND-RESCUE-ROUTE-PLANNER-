"""Phase 10 FastAPI road-network API tests and risk-metric regression tests."""

from __future__ import annotations

import math
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import app.models.resources  # noqa: F401
from app.algorithms.cost_model import RouteStrategy
from app.algorithms.road_astar import road_astar_search
from app.algorithms.road_cost_model import build_road_routing_config
from app.algorithms.road_dijkstra import road_dijkstra_search
from app.api.road_network import get_road_graph_manager
from app.database.base import Base
from app.database.session import get_db
from app.main import app as fastapi_app
from app.road_network.graph_manager import ActiveGraphEntry, RoadGraphManager
from app.road_network.graph_utils import RoadGraph, haversine_distance_m
from app.road_network.road_edge import RoadEdge
from app.road_network.road_node import RoadNode


def _build_dehradun_synthetic_graph() -> RoadGraph:
    """Synthetic street graph around Dehradun demo coordinates (30.3165, 78.0322)."""
    nodes = [
        RoadNode(101, 30.3165, 78.0322),  # Rescue Team
        RoadNode(102, 30.3185, 78.0335),
        RoadNode(103, 30.3210, 78.0355),  # Victim
        RoadNode(104, 30.3165, 78.0365),  # Eastern detour
        RoadNode(105, 30.3210, 78.0365),
        RoadNode(106, 30.3250, 78.0400),  # Disconnected node
    ]
    g = RoadGraph(nodes=nodes)
    coords = {n.id: (n.latitude, n.longitude) for n in nodes}

    def add_two_way(eid: str, u: int, v: int, mid=None):
        geom = (
            [coords[u], mid, coords[v]]
            if mid
            else [coords[u], coords[v]]
        )
        d = haversine_distance_m(*coords[u], *coords[v])
        g.add_edge(RoadEdge(eid, u, v, d, oneway=False, geometry=geom))
        g.add_edge(
            RoadEdge(
                f"{eid}_rev", v, u, d, oneway=False, geometry=list(reversed(geom))
            )
        )

    add_two_way("r12", 101, 102, mid=(30.3176, 78.0327))
    add_two_way("r23", 102, 103, mid=(30.3198, 78.0346))
    add_two_way("r14", 101, 104)
    add_two_way("r45", 104, 105)
    add_two_way("r53", 105, 103)
    return g


@pytest.fixture()
def road_api_client(tmp_path):
    """TestClient with isolated SQLite DB and isolated RoadGraphManager."""
    db_file = tmp_path / "test_phase10.db"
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
    manager = RoadGraphManager(cache_dir=tmp_path / "osm_cache")

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    fastapi_app.dependency_overrides[get_db] = override_db
    fastapi_app.dependency_overrides[get_road_graph_manager] = lambda: manager

    with TestClient(fastapi_app) as client:
        yield client, manager

    fastapi_app.dependency_overrides.clear()
    engine.dispose()


def _load_synthetic_into_manager(manager: RoadGraphManager, tmp_path):
    graph = _build_dehradun_synthetic_graph()
    manager.active_entry = ActiveGraphEntry(
        graph=graph,
        bounds=(30.3100, 30.3300, 78.0250, 78.0450),
        network_type="drive",
        cache_path=tmp_path / "synthetic.graphml",
        downloaded_at=datetime.now(timezone.utc),
    )


def test_risk_cost_nonzero_when_traversing_hazard_edge():
    """Regression test: traversing a hazard edge must report non-zero risk_cost == total - dist."""
    g = RoadGraph(
        nodes=[
            RoadNode(1, 30.3160, 78.0300),
            RoadNode(2, 30.3160, 78.0330),
        ]
    )
    dist = haversine_distance_m(30.3160, 78.0300, 30.3160, 78.0330)
    g.add_edge(RoadEdge("haz_edge", 1, 2, dist))

    cfg = build_road_routing_config(
        strategy=RouteStrategy.BALANCED,
        edge_risk_scores={"haz_edge": 6.0},
    )
    a_res = road_astar_search(g, 1, 2, cfg)
    d_res = road_dijkstra_search(g, 1, 2, cfg)

    assert a_res.success and d_res.success
    assert a_res.risk_cost == 6.0 * 50.0  # 300.0
    assert d_res.risk_cost == 6.0 * 50.0
    assert math.isclose(a_res.total_cost, a_res.distance_m + a_res.risk_cost, rel_tol=1e-6)
    assert math.isclose(a_res.total_cost, d_res.total_cost, rel_tol=1e-6)


def test_road_status_and_graph_not_loaded_error(road_api_client):
    client, _ = road_api_client
    st = client.get("/api/road-network/status")
    assert st.status_code == 200
    assert st.json()["loaded"] is False

    res = client.post(
        "/api/road-network/plan",
        json={
            "start_lat": 30.3165,
            "start_lng": 78.0322,
            "goal_lat": 30.3210,
            "goal_lng": 78.0355,
        },
    )
    assert res.status_code == 400
    assert "no openstreetmap road network is loaded" in res.json()["detail"].lower()


def test_download_endpoint_validation_and_mocked_download(road_api_client, monkeypatch):
    client, _ = road_api_client
    import networkx as nx
    import osmnx as ox

    nx_g = nx.MultiDiGraph()
    nx_g.add_node(1, y=30.3165, x=78.0322)
    nx_g.add_node(2, y=30.3210, x=78.0355)
    nx_g.add_edge(1, 2, key=0, length=580.0, oneway=False)

    monkeypatch.setattr(
        "app.road_network.graph_manager.download_osm_graph",
        lambda **kwargs: nx_g,
    )
    monkeypatch.setattr(ox, "save_graphml", lambda g, filepath: filepath.write_text("ok"))

    res = client.post(
        "/api/road-network/download",
        json={"center_lat": 30.318, "center_lng": 78.034, "radius_km": 1.5},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["loaded"] is True
    assert data["node_count"] == 2

    # Invalid bounds -> 422
    bad = client.post(
        "/api/road-network/download",
        json={"min_lat": 30.5, "max_lat": 30.1, "min_lng": 78.0, "max_lng": 78.1},
    )
    assert bad.status_code == 422


def test_plan_compare_reroute_and_persistence(road_api_client, tmp_path):
    client, manager = road_api_client
    _load_synthetic_into_manager(manager, tmp_path)

    # Status covers Dehradun demo area
    st = client.get(
        "/api/road-network/status?min_lat=30.3165&max_lat=30.3210&min_lng=78.0322&max_lng=78.0355"
    )
    assert st.status_code == 200
    assert st.json()["covers_area"] is True

    # Plan A* road route with persistence
    plan = client.post(
        "/api/road-network/plan",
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
    assert plan.status_code == 200
    pdata = plan.json()
    assert pdata["success"] is True
    assert len(pdata["geometry"]) > 2  # Follows intermediate road geometry
    assert pdata["route_record_id"] is not None

    # Verify RouteRecord persisted with routing_engine='road_network'
    history = client.get("/api/routes/history").json()
    assert len(history) == 1
    assert history[0]["routing_engine"] == "road_network"
    assert history[0]["distance_m"] == pdata["distance_m"]

    # Compare A* vs Dijkstra
    comp = client.post(
        "/api/road-network/compare",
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

    # Reroute when obstacle blocks r12 (30.3176, 78.0327)
    reroute = client.post(
        "/api/road-network/reroute",
        json={
            "start_lat": 30.3165,
            "start_lng": 78.0322,
            "goal_lat": 30.3210,
            "goal_lng": 78.0355,
            "original_edge_ids": pdata["edge_ids"],
            "original_total_cost": pdata["total_cost"],
            "obstacles": [{"latitude": 30.3176, "longitude": 78.0327, "radius_m": 40.0}],
        },
    )
    assert reroute.status_code == 200
    rdata = reroute.json()
    assert rdata["rerouted"] is True
    assert rdata["original_path_valid"] is False
    assert rdata["updated_route"]["node_ids"] == [101, 104, 105, 103]


def test_snap_distance_and_unreachable_errors(road_api_client, tmp_path):
    client, manager = road_api_client
    _load_synthetic_into_manager(manager, tmp_path)

    # Location inside bounds but far from any road node with tight max_snap_distance_m=5m -> 400
    far_snap = client.post(
        "/api/road-network/plan",
        json={
            "start_lat": 30.3120,
            "start_lng": 78.0270,
            "goal_lat": 30.3210,
            "goal_lng": 78.0355,
            "max_snap_distance_m": 5.0,
        },
    )
    assert far_snap.status_code == 400

    # Unreachable disconnected node 106 (30.3250, 78.0400) -> 404
    unreach = client.post(
        "/api/road-network/plan",
        json={
            "start_lat": 30.3165,
            "start_lng": 78.0322,
            "goal_lat": 30.3250,
            "goal_lng": 78.0400,
        },
    )
    assert unreach.status_code == 404
