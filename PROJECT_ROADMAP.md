# Project Roadmap — AI-Assisted Search & Rescue Route Planner

> **Disclaimer:** This is a decision-support and educational simulation platform. Modeled hazard scores and routes do not guarantee real-world safety or replace professional emergency dispatch.

## Completed Phases

| Phase | Title | Status | Key Deliverables |
|---|---|---|---|
| 1 | Project Initialization & Architecture | Complete | React + Vite frontend, FastAPI backend, `.env` config |
| 2 | Frontend Command Dashboard | Complete | Dark navy UI, 8-page navigation, responsive layout |
| 3 | Interactive GIS Map | Complete | React Leaflet + OpenStreetMap/OpenTopoMap, 6 map modes, marker inspector |
| 4 | Python A* Pathfinding Engine | Complete | Manual `heapq` A*, 4/8-dir grid, Manhattan/Octile heuristics, corner-cutting prevention |
| 5 | Risk-Aware Routing & Dijkstra | Complete | `Shortest`/`Balanced`/`Safest Modeled`, independent Dijkstra, comparison engine |
| 6 | FastAPI Route Integration | Complete | `/api/routes/plan`, `/compare`, `/health`, Pydantic v2 validation |
| 7 | SQLite Database & CRUD | Complete | SQLAlchemy 2.x models, FK constraints, `/api/teams`, `/victims`, `/obstacles`, `/hazards`, `/missions`, `/routes/history` |
| 8 | Dynamic Rerouting & Multi-Victim | Complete | `/api/routes/reroute`, `/api/routes/multi-victim`, full-stack DB sync |
| 9 | OSM Road Network Engine | Complete | OSMnx, PyProj `aeqd` metric buffers, Shapely intersections, `road_astar`, `road_dijkstra` |
| 10 | Road Network API & Map Polylines | Complete | `/api/road-network/*`, `FitBoundsToRoute`, engine toggle, `RouteRecord` migration |
| 11 | India-Wide OSM PBF Integration | Complete | PyOsmium 4.4.0 streaming extractor, GraphML region cache, `/api/india-data/*`, Dehradun 2 km integration verified |
| 12 | Rescue Team Management & GPS | VERIFIED (Backend/Build) / IMPLEMENTED BUT NOT VERIFIED (Live Browser GPS) | `RescueTeams` page, map picker, `TeamLocation` history, browser Geolocation API (`/api/teams/{id}/location`) |
| 13 | Automated Disaster Data Collection | PARTIALLY CONFIGURED | `open_meteo` VERIFIED live; `nasa_firms`, `imd`, `bhuvan_ndem` adapters & APScheduler ready (awaiting API keys/URLs in `.env`) |
| 14 | Automated Hazard Detection & Mapping | VERIFIED | `HazardEvent` normalization, stale expiry, PyProj/Shapely road matching, `OBSERVED`/`POTENTIALLY AFFECTED`/`CONFIRMED BLOCKED` |
| 15 | Intelligent Road Risk Engine | VERIFIED | `RoadRisk` model, freshness decay, confidence weighting, explanations, `/api/road-risks/*` |
| 16 | Automatic Dynamic Rerouting | VERIFIED | Active mission monitoring, auto-reroute around blocked/high-risk edges, `AlertRecord` notifications (`/api/alerts/*`) |
| 17 | Multi-Team & Multi-Victim Coordination | VERIFIED | Priority-ordered greedy heuristic team-to-victim assignment (`/api/coordination/assign`) |
| 18 | Disaster Intelligence Dashboard & Deployment | IMPLEMENTED BUT NOT VERIFIED (Live Browser) / VERIFIED (Build) | `DisasterIntel` page, map hazard-event layers, `render.yaml`, `frontend/vercel.json`; `npm run build` passed |
| 19 | Routing Coverage Diagnostic & Cross-Engine Fixes | FIXED AND VERIFIED | Common `/api/routes/validate`, endpoint-covering bbox for OSMnx & India PBF, local Grid bounds filtering, RoutePlanner coverage diagnostics |
| 20 | Military / Disaster Operations Center UI Redesign | IMPLEMENTED / VERIFIED (Build & Pytest) / NOT TESTED (Live Browser) | Tactical palette & CSS Grid shell, grouped collapsible `Sidebar`, compact `Topbar` with outside-click/Esc notices, `TacticalUI`, redesigned `Overview` command dashboard |
| 21 | ORBIT RESCUE 3D Satellite Intelligence Redesign | IMPLEMENTED / VERIFIED (Build & Pytest) / NOT TESTED (Live Browser) | Deep-space glassmorphic design system, lazy Three.js `OrbitGlobe3D` with India sector & live markers, `ORBIT RESCUE` shell/breadcrumb/quick-jump search, all 10 pages unified |

> **Acceptance Audit Note:** Backend unit/integration tests (`93 passed`), live Bhopal & Dehradun India PBF integration tests (`region_a4d2af957b9b65cd` & `region_fd067e626ad4547f`), OSMnx (`4,865` nodes / `11,566` edges), Grid Approximation, and Vite production build (`npm run build`) are `VERIFIED`. Live browser UI acceptance testing is `NOT TESTED` because `chrome_devtools` could not connect (`C:\Users\shahi\AppData\Local\Google\Chrome\User Data\DevToolsActivePort` `ENOENT`).
