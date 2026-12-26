# Road Network Engine Design (Phase 9)

> **Important Distinction:** Road networks are downloaded from **OpenStreetMap** via OSMnx and cached locally as GraphML files. They represent static street topology and do **not** include live traffic, real-time road closures, or live GPS tracking. Hazard scores and blocked areas are manually supplied or simulated inputs.

## 1. Grid Routing vs. Road-Graph Routing
- **Grid Routing (Phases 4–8):** Discretizes a bounding box into a uniform 2D matrix (`24x24` in the UI). Useful for off-road or rapid spatial approximation, but paths do not follow actual streets.
- **Road-Graph Routing (Phase 9):** Represents real street intersections as `RoadNode`s and directed street segments as `RoadEdge`s with real metre lengths, one-way flags, road classifications, and `LineString` geometries.

## 2. Architecture (`backend/app/road_network/`)
- `road_node.py` & `road_edge.py`: Immutable dataclasses for nodes `(id, lat, lng)` and directed edges `(edge_id, u, v, length_m, oneway, highway, name, geometry)`.
- `downloader.py`: Bounded OSMnx 2.x Overpass downloader (`max_bbox_deg=0.25`, `requests_timeout=30`) with error handling.
- `graph_builder.py`: Converts OSMnx/NetworkX `MultiDiGraph` into `RoadGraph` while preserving geometry, lengths in metres, and directionality.
- `graph_manager.py`: Caches graphs in memory and as `.graphml` files under `data/processed/osm_cache/` so Overpass is never queried on every route request.
- `graph_utils.py`: Haversine distance, `find_nearest_node()` with `max_snap_distance_m` validation (prevents silent distant snapping), `reconstruct_road_geometry()`, and PyProj Azimuthal Equidistant (`aeqd`) metre-based buffers (`create_metric_buffer`) for Shapely `LineString` intersection.

## 3. Road A* & Road Dijkstra
- **Road A* (`road_astar.py`):** Custom `heapq` implementation using $f(n) = g(n) + h(n)$ where $h(n)$ is the straight-line Haversine geodesic distance in metres to the goal node. Because every edge cost is $\ge \text{length\_m} \ge \text{geodesic\_step}$, $h(n)$ is strictly admissible.
- **Road Dijkstra (`road_dijkstra.py`):** Independent `heapq` implementation ($h(n) = 0$) sharing `RoadRoutingConfig` and `compute_road_edge_cost()`.

## 4. Risk-Aware Road Cost Model (`road_cost_model.py`)
$$\text{Total Edge Cost} = \text{Road Distance (m)} + (\text{Risk Weight} \times \text{Edge Hazard Score})$$
- **Defaults:** `SHORTEST = 0.0`, `BALANCED = 50.0` m/risk-unit, `SAFEST = 300.0` m/risk-unit.
- **Obstacles:** Edges intersecting blocked buffers are excluded (`None`) without mutating the cached `RoadGraph`.

## 5. Refreshing Cached Road Data
Call `RoadGraphManager.get_or_download_graph(..., force_refresh=True)` (or `POST /api/road-network/download` with `"force_refresh": true`), or delete the `.graphml` file in `data/processed/osm_cache/`.

## 6. Phase 10 FastAPI & Frontend Integration
- **Endpoints:** `/api/road-network/download`, `/api/road-network/status`, `/api/road-network/plan`, `/api/road-network/compare`, and `/api/road-network/reroute`.
- **Persistence:** Successful road routes can be persisted to `route_records` with `routing_engine="road_network"`, `distance_m`, `snapped_start`, `snapped_goal`, and `geometry`.
- **Frontend Toggle:** `RoutePlanner` supports switching between `Road Network (OpenStreetMap)` and `Grid Approximation (Legacy)`, rendering exact street geometries on React Leaflet and fitting map bounds automatically.
