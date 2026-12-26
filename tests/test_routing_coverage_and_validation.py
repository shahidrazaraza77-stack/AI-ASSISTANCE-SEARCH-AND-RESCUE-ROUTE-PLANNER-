"""Regression tests for common routing validation, OSMnx/India PBF coverage, and Grid routing."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import networkx as nx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.api.india_data import get_india_region_manager
from app.api.road_network import get_road_graph_manager
from app.main import app
from app.road_network.graph_manager import ActiveGraphEntry, RoadGraphManager
from app.road_network.graph_utils import RoadGraph, compute_covering_bbox
from app.road_network.india_region_manager import IndiaRegionEntry, IndiaRegionManager
from app.road_network.road_edge import RoadEdge
from app.road_network.road_node import RoadNode
from app.schemas.road_route import RoadNetworkDownloadRequest


def _make_synthetic_directed_graph(disconnected: bool = False) -> RoadGraph:
    """Create a small directed RoadGraph around Dehradun test coordinates."""
    nodes = [
        RoadNode(id=1, latitude=30.3000, longitude=78.0530),
        RoadNode(id=2, latitude=30.3100, longitude=78.0440),
        RoadNode(id=3, latitude=30.3210, longitude=78.0355),
    ]
    edges = [
        RoadEdge(
            edge_id="1->2",
            u=1,
            v=2,
            length_m=1400.0,
            oneway=True,
            highway="primary",
            name="Test Road A",
        ),
    ]
    if not disconnected:
        edges.append(
            RoadEdge(
                edge_id="2->3",
                u=2,
                v=3,
                length_m=1450.0,
                oneway=True,
                highway="primary",
                name="Test Road B",
            )
        )
    return RoadGraph(nodes=nodes, edges=edges, network_type="drive")


def test_download_request_covers_both_endpoints():
    req = RoadNetworkDownloadRequest(
        start_lat=30.29989,
        start_lng=78.05319,
        goal_lat=30.3210,
        goal_lng=78.0355,
        buffer_km=1.5,
    )
    assert req.min_lat < 30.29989 < req.max_lat
    assert req.min_lat < 30.3210 < req.max_lat
    assert req.min_lng < 78.0355 < req.max_lng
    assert req.min_lng < 78.05319 < req.max_lng


def test_compute_covering_bbox_rejects_oversized_span():
    with pytest.raises(ValueError, match="exceeds the maximum regional span"):
        compute_covering_bbox(30.0, 78.0, 31.0, 79.0, buffer_km=1.5, max_span_deg=0.25)


def test_osmnx_failed_refresh_preserves_previous_graph(tmp_path):
    mgr = RoadGraphManager(cache_dir=tmp_path)
    prev_graph = _make_synthetic_directed_graph()
    mgr.active_entry = ActiveGraphEntry(
        graph=prev_graph,
        bounds=(30.29, 30.33, 78.03, 78.06),
        network_type="drive",
        cache_path=tmp_path / "prev.graphml",
        downloaded_at=datetime.now(timezone.utc),
    )

    with patch(
        "app.road_network.graph_manager.download_osm_graph",
        side_effect=RuntimeError("Overpass unavailable"),
    ):
        with pytest.raises(RuntimeError, match="Overpass unavailable"):
            mgr.get_or_download_graph(30.29, 30.33, 78.03, 78.06, force_refresh=True)

    assert mgr.active_entry is not None
    assert mgr.active_entry.graph is prev_graph


def test_osmnx_empty_download_preserves_previous_graph(tmp_path):
    mgr = RoadGraphManager(cache_dir=tmp_path)
    prev_graph = _make_synthetic_directed_graph()
    mgr.active_entry = ActiveGraphEntry(
        graph=prev_graph,
        bounds=(30.29, 30.33, 78.03, 78.06),
        network_type="drive",
        cache_path=tmp_path / "prev.graphml",
        downloaded_at=datetime.now(timezone.utc),
    )

    empty_nx = nx.MultiDiGraph()
    with patch("app.road_network.graph_manager.download_osm_graph", return_value=empty_nx):
        with pytest.raises(ValueError, match="empty"):
            mgr.get_or_download_graph(30.29, 30.33, 78.03, 78.06, force_refresh=True)

    assert mgr.active_entry.graph is prev_graph


def test_validate_endpoint_across_all_three_engines(tmp_path):
    road_mgr = RoadGraphManager(cache_dir=tmp_path / "osm")
    india_mgr = IndiaRegionManager(
        pbf_path=tmp_path / "missing.pbf",
        cache_dir=tmp_path / "india",
    )

    app.dependency_overrides[get_road_graph_manager] = lambda: road_mgr
    app.dependency_overrides[get_india_region_manager] = lambda: india_mgr
    try:
        client = TestClient(app)

        # 1. Road: no graph loaded
        r = client.post(
            "/api/routes/validate",
            json={
                "routing_engine": "road",
                "start_lat": 30.3000,
                "start_lng": 78.0530,
                "goal_lat": 30.3210,
                "goal_lng": 78.0355,
            },
        )
        assert r.status_code == 200
        assert r.json()["error_code"] == "NO_GRAPH_LOADED"
        assert r.json()["route_available"] is False

        # 2. Road: loaded graph covering both & connected
        road_mgr.active_entry = ActiveGraphEntry(
            graph=_make_synthetic_directed_graph(disconnected=False),
            bounds=(30.295, 30.325, 78.030, 78.060),
            network_type="drive",
            cache_path=tmp_path / "osm" / "test.graphml",
            downloaded_at=datetime.now(timezone.utc),
        )
        r = client.post(
            "/api/routes/validate",
            json={
                "routing_engine": "road",
                "start_lat": 30.3000,
                "start_lng": 78.0530,
                "goal_lat": 30.3210,
                "goal_lng": 78.0355,
                "max_snap_distance_m": 50.0,
            },
        )
        assert r.status_code == 200
        data = r.json()
        assert data["error_code"] == "OK"
        assert data["route_available"] is True
        assert data["connected"] is True

        # 3. Road: destination outside coverage
        r = client.post(
            "/api/routes/validate",
            json={
                "routing_engine": "road",
                "start_lat": 30.3000,
                "start_lng": 78.0530,
                "goal_lat": 30.3500,
                "goal_lng": 78.0355,
            },
        )
        assert r.json()["error_code"] == "DESTINATION_OUT_OF_COVERAGE"
        assert r.json()["start_covered"] is True
        assert r.json()["destination_covered"] is False

        # 4. Road: disconnected directed graph
        road_mgr.active_entry.graph = _make_synthetic_directed_graph(disconnected=True)
        r = client.post(
            "/api/routes/validate",
            json={
                "routing_engine": "road",
                "start_lat": 30.3000,
                "start_lng": 78.0530,
                "goal_lat": 30.3210,
                "goal_lng": 78.0355,
                "max_snap_distance_m": 50.0,
            },
        )
        assert r.json()["error_code"] == "DISCONNECTED_GRAPH"
        assert r.json()["coverage_valid"] is True
        assert r.json()["connected"] is False

        # 5. India PBF: cached region covering only start
        region_id = "testreg1"
        g_india = _make_synthetic_directed_graph(disconnected=False)
        india_mgr._memory_cache[region_id] = g_india
        india_mgr.active_region_id = region_id
        (tmp_path / "india" / f"region_{region_id}.graphml").write_text("<graphml/>")
        (tmp_path / "india" / f"region_{region_id}.meta.json").write_text(
            json.dumps(
                {
                    "region_id": region_id,
                    "bounds": [30.295, 30.315, 78.030, 78.060],
                    "node_count": 3,
                    "edge_count": 2,
                    "extraction_time_s": 0.1,
                    "extracted_at": "2026-12-26T00:00:00+00:00",
                }
            )
        )
        # 5a. India PBF: explicit region_id covering only start reports DESTINATION_OUT_OF_COVERAGE
        r = client.post(
            "/api/routes/validate",
            json={
                "routing_engine": "india",
                "start_lat": 30.3000,
                "start_lng": 78.0530,
                "goal_lat": 30.3210,
                "goal_lng": 78.0355,
                "region_id": region_id,
            },
        )
        assert r.json()["error_code"] == "DESTINATION_OUT_OF_COVERAGE"

        # 5b. India PBF: auto-select MUST NOT fall back to Dehradun for Bhopal endpoints
        r = client.post(
            "/api/routes/validate",
            json={
                "routing_engine": "india",
                "start_lat": 23.254876,
                "start_lng": 77.488362,
                "goal_lat": 23.25335,
                "goal_lng": 77.48602,
            },
        )
        assert r.json()["error_code"] == "NO_COVERING_REGION"
        assert r.json()["graph_loaded"] is False
        assert r.json()["start_snap_distance_m"] is None

        # 6. Grid: always dynamically covers both endpoints
        r = client.post(
            "/api/routes/validate",
            json={
                "routing_engine": "grid",
                "start_lat": 30.29989,
                "start_lng": 78.05319,
                "goal_lat": 30.3210,
                "goal_lng": 78.0355,
            },
        )
        assert r.json()["error_code"] == "OK"
        assert r.json()["route_available"] is True
    finally:
        app.dependency_overrides.clear()


def test_india_ensure_covering_region_reuses_and_extracts(tmp_path):
    """Verify Dehradun cache is not reused for Bhopal, and Bhopal extracts & routes."""
    india_mgr = IndiaRegionManager(
        pbf_path=tmp_path / "india.pbf",
        cache_dir=tmp_path / "india",
    )
    (tmp_path / "india.pbf").write_bytes(b"mock")

    dehradun_g = _make_synthetic_directed_graph(disconnected=False)
    india_mgr._memory_cache["dehradun1"] = dehradun_g
    (tmp_path / "india" / "region_dehradun1.graphml").write_text("<graphml/>")
    (tmp_path / "india" / "region_dehradun1.meta.json").write_text(
        json.dumps(
            {
                "region_id": "dehradun1",
                "bounds": [30.295, 30.325, 78.030, 78.060],
                "node_count": 3,
                "edge_count": 2,
                "extraction_time_s": 0.1,
                "extracted_at": "2026-12-26T00:00:00+00:00",
            }
        )
    )

    with patch(
        "app.road_network.india_region_manager.extract_region_from_pbf"
    ) as mock_extract:
        reused = india_mgr.ensure_covering_region(30.3000, 78.0530, 30.3210, 78.0355)
        assert reused.region_id == "dehradun1"
        mock_extract.assert_not_called()

    bhopal_nodes = [
        RoadNode(id=101, latitude=23.254876, longitude=77.488362),
        RoadNode(id=102, latitude=23.25335, longitude=77.48602),
    ]
    bhopal_edges = [
        RoadEdge(
            edge_id="101->102",
            u=101,
            v=102,
            length_m=293.3,
            oneway=False,
            highway="residential",
            name="Bhopal Road",
        ),
        RoadEdge(
            edge_id="102->101",
            u=102,
            v=101,
            length_m=293.3,
            oneway=False,
            highway="residential",
            name="Bhopal Road",
        ),
    ]
    bhopal_road_g = RoadGraph(nodes=bhopal_nodes, edges=bhopal_edges, network_type="drive")
    bhopal_nx = nx.MultiDiGraph()
    bhopal_nx.graph["crs"] = "EPSG:4326"
    for n in bhopal_nodes:
        bhopal_nx.add_node(n.id, y=n.latitude, x=n.longitude)
    bhopal_nx.add_edge(101, 102, key=0, length=293.3, oneway=False, highway="residential")

    with patch(
        "app.road_network.india_region_manager.extract_region_from_pbf",
        return_value=(bhopal_nx, bhopal_road_g),
    ) as mock_extract:
        extracted = india_mgr.ensure_covering_region(
            23.254876, 77.488362, 23.25335, 77.48602, buffer_km=1.5
        )
        mock_extract.assert_called_once()
        _, kwargs = mock_extract.call_args
        assert kwargs["min_lat"] < 23.25335 < 23.254876 < kwargs["max_lat"]
        assert kwargs["min_lng"] < 77.48602 < 77.488362 < kwargs["max_lng"]
        assert extracted.region_id != "dehradun1"
        assert extracted.graph is not None

        reused_bhopal = india_mgr.find_covering_region(
            23.254876, 77.488362, 23.25335, 77.48602
        )
        assert reused_bhopal is not None
        assert reused_bhopal.region_id == extracted.region_id
