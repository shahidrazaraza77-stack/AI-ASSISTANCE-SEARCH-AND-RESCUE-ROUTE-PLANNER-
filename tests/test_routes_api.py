"""FastAPI integration tests for /api/routes endpoints."""

import math
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SAMPLE_GRID = [
    [0, 0, 0, 2, 0],
    [0, 1, 1, 2, 0],
    [0, 0, 0, 0, 0],
    [0, 1, 2, 1, 0],
    [0, 0, 0, 0, 0],
]


def test_routes_health_endpoint():
    res = client.get("/api/routes/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "astar" in data["supported_algorithms"]
    assert "dijkstra" in data["supported_algorithms"]


def test_plan_astar_success_with_geo_bounds():
    payload = {
        "grid": SAMPLE_GRID,
        "start": [0, 0],
        "goal": [4, 4],
        "algorithm": "astar",
        "movement_mode": "8",
        "strategy": "balanced",
        "geo_bounds": {
            "min_lat": 30.30,
            "max_lat": 30.34,
            "min_lng": 78.01,
            "max_lng": 78.05,
        },
    }
    res = client.post("/api/routes/plan", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["algorithm"] == "astar"
    assert data["start"] == [0, 0]
    assert data["goal"] == [4, 4]
    assert data["geo_path"] is not None
    assert len(data["geo_path"]) == len(data["path"])


def test_plan_dijkstra_success():
    payload = {
        "grid": SAMPLE_GRID,
        "start": [0, 0],
        "goal": [4, 4],
        "algorithm": "dijkstra",
        "movement_mode": "4",
        "strategy": "shortest",
    }
    res = client.post("/api/routes/plan", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["algorithm"] == "dijkstra"
    assert data["movement_mode"] == "4-directional"


def test_plan_strategies_shortest_balanced_safest():
    grid = [
        [0, 0, 2, 0, 0],
        [0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0],
    ]
    risk_matrix = [
        [0.0, 0.0, 10.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0],
    ]
    base = {
        "grid": grid,
        "risk_matrix": risk_matrix,
        "start": [0, 0],
        "goal": [0, 4],
        "algorithm": "astar",
        "movement_mode": "4",
    }
    r_short = client.post("/api/routes/plan", json={**base, "strategy": "shortest"}).json()
    r_bal = client.post("/api/routes/plan", json={**base, "strategy": "balanced"}).json()
    r_safe = client.post("/api/routes/plan", json={**base, "strategy": "safest"}).json()

    assert [0, 2] in r_short["path"]
    assert [0, 2] not in r_bal["path"]
    assert [0, 2] not in r_safe["path"]
    assert r_safe["total_risk_score"] == 0.0


def test_compare_algorithms_matching_optimal_costs():
    payload = {
        "grid": SAMPLE_GRID,
        "start": [0, 0],
        "goal": [4, 4],
        "movement_mode": "8",
        "strategy": "balanced",
    }
    res = client.post("/api/routes/compare", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["optimal_costs_match"] is True
    assert math.isclose(data["astar"]["total_cost"], data["dijkstra"]["total_cost"], rel_tol=1e-6)


def test_invalid_grids_and_coordinates():
    # Empty grid
    r1 = client.post("/api/routes/plan", json={"grid": [], "start": [0, 0], "goal": [0, 0]})
    assert r1.status_code == 422

    # Non-rectangular grid
    r2 = client.post(
        "/api/routes/plan",
        json={"grid": [[0, 0], [0]], "start": [0, 0], "goal": [0, 1]},
    )
    assert r2.status_code == 422

    # Out-of-bounds coordinates
    r3 = client.post(
        "/api/routes/plan",
        json={"grid": [[0, 0], [0, 0]], "start": [0, 0], "goal": [2, 0]},
    )
    assert r3.status_code == 422


def test_blocked_start_or_goal_returns_400():
    r_start = client.post(
        "/api/routes/plan",
        json={"grid": [[1, 0], [0, 0]], "start": [0, 0], "goal": [1, 1]},
    )
    assert r_start.status_code == 400

    r_goal = client.post(
        "/api/routes/plan",
        json={"grid": [[0, 0], [0, 1]], "start": [0, 0], "goal": [1, 1]},
    )
    assert r_goal.status_code == 400


def test_unreachable_destination_returns_404():
    walled = [
        [0, 1, 0],
        [0, 1, 0],
        [0, 1, 0],
    ]
    res = client.post(
        "/api/routes/plan",
        json={"grid": walled, "start": [0, 0], "goal": [2, 2]},
    )
    assert res.status_code == 404


def test_invalid_algorithm_strategy_mode_and_negative_weight():
    base = {"grid": [[0, 0], [0, 0]], "start": [0, 0], "goal": [1, 1]}

    assert client.post("/api/routes/plan", json={**base, "algorithm": "bfs"}).status_code == 422
    assert client.post("/api/routes/plan", json={**base, "strategy": "fastest"}).status_code == 422
    assert client.post("/api/routes/plan", json={**base, "movement_mode": "6"}).status_code == 422
    assert client.post("/api/routes/plan", json={**base, "risk_weight": -0.5}).status_code == 422


def test_hazard_traversal_enabled_vs_disabled():
    grid = [
        [0, 2, 0],
        [1, 1, 1],
    ]
    enabled = client.post(
        "/api/routes/plan",
        json={"grid": grid, "start": [0, 0], "goal": [0, 2], "allow_hazards": True},
    )
    assert enabled.status_code == 200

    disabled = client.post(
        "/api/routes/plan",
        json={"grid": grid, "start": [0, 0], "goal": [0, 2], "allow_hazards": False},
    )
    assert disabled.status_code == 404
