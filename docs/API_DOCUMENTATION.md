# API Documentation — AI-Assisted Search & Rescue Route Planner

> **Notice:** This API is a decision-support and educational simulation service. Grid paths and optional geographic coordinate conversions are discrete spatial approximations and do not follow actual road networks or guarantee real-world safety.

## Interactive Swagger UI

Start the backend server and open:
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`

---

## Endpoints

### 1. `GET /health`
System health check.

**Response (`200 OK`):**
```json
{
  "status": "healthy",
  "service": "AI-Assisted Search & Rescue Route Planner",
  "environment": "development",
  "version": "0.1.0"
}
```

---

### 2. `GET /api/routes/health`
Verifies routing service availability and lists supported algorithms, strategies, and movement modes.

**Response (`200 OK`):**
```json
{
  "status": "healthy",
  "supported_algorithms": ["astar", "dijkstra"],
  "supported_strategies": ["shortest", "balanced", "safest"],
  "supported_movement_modes": ["4-directional", "8-directional"]
}
```

---

### 3. `POST /api/routes/plan`
Calculates an optimal route on a 2D grid using A* or Dijkstra.

**Request JSON:**
```json
{
  "grid": [
    [0, 0, 0, 2, 0],
    [0, 1, 1, 2, 0],
    [0, 0, 0, 0, 0]
  ],
  "start": [0, 0],
  "goal": [2, 4],
  "algorithm": "astar",
  "movement_mode": "8",
  "strategy": "balanced",
  "allow_hazards": true
}
```

**Response (`200 OK`):**
```json
{
  "success": true,
  "algorithm": "astar",
  "strategy": "balanced",
  "movement_mode": "8-directional",
  "start": [0, 0],
  "goal": [2, 4],
  "path": [[0, 0], [1, 0], [2, 1], [2, 2], [2, 3], [2, 4]],
  "geo_path": null,
  "movement_cost": 5.414214,
  "risk_cost": 0.0,
  "total_risk_score": 0.0,
  "total_cost": 5.414214,
  "path_length": 5,
  "explored_nodes": 12,
  "expanded_nodes": 6,
  "execution_time_ms": 0.14,
  "message": "Optimal path found."
}
```

---

### 4. `POST /api/routes/compare`
Runs both A* and Dijkstra on identical grid, movement, and risk inputs.

**Request JSON:** Same as `POST /api/routes/plan` without `algorithm`.

**Response (`200 OK`):** Returns `astar`, `dijkstra`, `optimal_costs_match`, `explored_nodes_diff`, `expanded_nodes_diff`, and `execution_time_diff_ms`.

---

## Validation & Error Codes
- **`422 Unprocessable Entity`:** Empty/non-rectangular grid, invalid cell values (must be `0`, `1`, or `2`), out-of-bounds `start`/`goal`, invalid `algorithm`/`strategy`/`movement_mode`, or negative `risk_weight`/`risk_matrix` entries; invalid coordinates, priority, status, or non-positive radius on resource endpoints.
- **`400 Bad Request`:** `start` or `goal` is placed on a blocked cell (or hazard cell when `allow_hazards=false`).
- **`404 Not Found`:** No valid path exists between `start` and `goal`, or referenced resource/foreign key ID does not exist.
- **`409 Conflict`:** Duplicate unique resource (e.g., duplicate `RescueTeam.name`).

---

## Persistent Resource & Route History Endpoints (Phase 7)

All resource endpoints support full CRUD (`GET` list, `GET /{id}`, `POST` returning `201`, `PUT /{id}`, `DELETE /{id}` returning `204`):
- **Rescue Teams:** `/api/teams`, `/api/teams/{id}`
- **Victims:** `/api/victims`, `/api/victims/{id}`
- **Obstacles:** `/api/obstacles`, `/api/obstacles/{id}`
- **Hazard Zones:** `/api/hazards`, `/api/hazards/{id}`
- **Missions:** `/api/missions`, `/api/missions/{id}`
- **Route History:**
  - `GET /api/routes/history` — List persisted `RouteRecord` entries
  - `GET /api/routes/history/{id}` — Retrieve a single `RouteRecord`
  - `DELETE /api/routes/history/{id}` — Delete a `RouteRecord`
  - Pass `"persist": true` (and optional `"mission_id"`) to `POST /api/routes/plan` to save successful routes.

### 5. `POST /api/routes/reroute`
Checks whether `original_path` is invalidated on the updated grid (blocked cells, disallowed hazards, corner-cutting, or changed endpoints) and recalculates an alternative route using A* or Dijkstra. Returns `404` if no alternative route exists.

### 6. `POST /api/routes/multi-victim`
Plans a multi-stop rescue route from `start` across `victims` using a `nearest_neighbor` or `priority_first` heuristic, with optional `return_to_base` or `final_destination`. Unreachable victims are explicitly reported in `unreachable_victims` rather than silently skipped.

---

## OpenStreetMap Road-Network Endpoints (Phase 10)
- `POST /api/road-network/download` — Download and cache a bounded OSM road network (by `min_lat/max_lat/min_lng/max_lng` or `center_lat/center_lng/radius_km`).
- `GET /api/road-network/status` — Check if a road graph is loaded, node/edge counts, bounds, cache path, and optional `covers_area`.
- `POST /api/road-network/plan` — Snap coordinates to nearest road nodes and calculate a street-following route via `road_astar` or `road_dijkstra` (with optional `persist=true`).
- `POST /api/road-network/compare` — Compare `road_astar` and `road_dijkstra` on identical graph and cost model.
- `POST /api/road-network/reroute` — Check whether `original_edge_ids` are invalidated by updated obstacles/hazards and recalculate.
