# ORBIT RESCUE — AI-Assisted Search & Rescue Route Planner

[![ORBIT RESCUE CI](https://github.com/shahidrazaraza77-stack/AI-ASSISTANCE-SEARCH-AND-RESCUE-ROUTE-PLANNER-/actions/workflows/ci.yml/badge.svg)](https://github.com/shahidrazaraza77-stack/AI-ASSISTANCE-SEARCH-AND-RESCUE-ROUTE-PLANNER-/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![Three.js](https://img.shields.io/badge/Three.js-WebGL_3D-000000?logo=threedotjs&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

A full-stack geospatial route-planning, disaster intelligence, and emergency operations simulation platform built with **React**, **Three.js**, **Leaflet / OpenStreetMap**, **FastAPI**, **PostgreSQL / SQLite**, **PyOsmium / OSMnx**, and a custom **Risk-Aware A\* & Dijkstra Pathfinding Engine**.

> **Disclaimer:** This system is an academic, portfolio, and decision-support simulation tool. It does not replace professional emergency dispatch, provide live satellite imagery, guarantee real-world route safety, or automatically detect real-world road closures without verified external feeds.

<p align="center">
  <img src="docs/images/orbit-globe.jpg" alt="ORBIT RESCUE 3D Earth & Glowing Satellite Orbits" width="760" />
  <br />
  <em>ORBIT RESCUE — Interactive Three.js 3D Earth with glowing orbital paths, satellite telemetry, and live geospatial markers</em>
</p>

---

## Live Services & Architecture

- **Backend API (Render):** `https://orbit-rescue-api.onrender.com`
- **API Docs (Swagger UI):** `https://orbit-rescue-api.onrender.com/docs`
- **Health Check:** `https://orbit-rescue-api.onrender.com/health`

```mermaid
flowchart LR
    Browser["Browser (React + Three.js + Leaflet)"] -->|HTTPS + CORS| Vercel["Vercel Frontend (Vite SPA)"]
    Browser -->|HTTPS API Calls| Render["Render FastAPI Backend (Uvicorn)"]
    Render -->|SQLAlchemy + psycopg| Postgres["Managed PostgreSQL / SQLite"]
    Render -->|PyOsmium / GraphML| OSM["OSM PBF & Regional Graph Cache"]
    Render -->|APScheduler / HTTPX| Feeds["Open-Meteo + Optional FIRMS/IMD/Bhuvan"]
```

---

## Core Capabilities

### 1. Three Independent Routing Engines
- **India PBF Regional Road Network (Offline OSM):** Streaming two-pass **PyOsmium** extractor over `india-latest.osm.pbf` with boundary-crossing way preservation, one-way/reverse-oneway (`-1`) directionality, atomic **GraphML** regional caching, and automatic covering-region selection.
- **OSMnx Road Network (Online Overpass):** Bounded OpenStreetMap drivable graph download with local GraphML caching, actual node-bounds verification, and non-empty graph protection.
- **Legacy 24×24 Grid Approximation:** Independent spatial grid routing supporting 4-directional (**Manhattan**) and 8-directional (**Octile**) movement with diagonal corner-cut prevention and multi-victim planning.
- **Common Routing Validation (`/api/routes/validate`):** Unified pre-flight diagnostics reporting graph load status, bounding-box coverage for start/destination, nearest-node snap distances (in metres), and directed graph connectivity before route execution.

### 2. Custom Risk-Aware Pathfinding (No External Shortest-Path Solvers)
- **Custom `heapq` A\* & Independent Dijkstra:** Implemented from scratch in Python for both 2D grids (`astar.py`, `dijkstra.py`) and directed OSM road graphs (`road_astar.py`, `road_dijkstra.py`).
- **Admissible Heuristics:** Manhattan / Octile distances on grids and straight-line Haversine distance on road graphs.
- **Three Routing Strategies:** `shortest`, `balanced`, and `safest` (modeled non-negative hazard penalties via **PyProj** `aeqd` metric buffers and **Shapely** edge intersections).
- **Side-by-Side Comparison:** `/api/road-network/compare`, `/api/india-data/compare`, and `/api/routes/compare` verify optimal cost equality between A* and Dijkstra.

### 3. ORBIT RESCUE 3D Command Interface
- **3D Satellite Intelligence Overview:** Lazy-loaded **Three.js** WebGL Earth (`OrbitGlobe3D.jsx`) using NASA Blue Marble surface, normal, specular, and cloud textures with Fresnel atmospheric glow, India sector focus, smooth zoom/drag controls, and live clickable SQLite markers.
- **10 Operational Modules:** `Overview`, `Live Rescue Map`, `Route Planner`, `Rescue Teams` (with browser Geolocation GPS updates), `Victims`, `Missions`, `Hazard Zones`, `Disaster Intel`, `Analytics`, and `Settings`.

### 4. Disaster Intelligence, Road Risk & Coordination
- **Data Ingestion:** Live **Open-Meteo** weather adapter, plus configurable adapters for **NASA FIRMS** (`FIRMS_MAP_KEY`), **IMD** (`IMD_FEED_URL`), and **NRSC Bhuvan/NDEM** (`BHUVAN_FEED_URL`), scheduled via APScheduler.
- **Hazard Event Processing:** Normalization, deduplication, stale expiry, and explicit distinction between `OBSERVED`, `POTENTIALLY AFFECTED`, and `CONFIRMED BLOCKED` road states.
- **Automatic Rerouting & Alerts:** Monitors active missions against updated road-risk scores and creates `AlertRecord` notifications when rerouting is triggered.
- **Multi-Team Coordination:** Priority-ordered greedy heuristic assignment of available rescue teams to pending victims.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 18, Vite 5, Three.js, React Leaflet, Leaflet, OpenStreetMap / OpenTopoMap, Lucide React |
| **Backend** | Python 3.13, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.x, APScheduler, HTTPX |
| **Geospatial & Graph** | PyOsmium, OSMnx, NetworkX (graph storage only), Shapely, PyProj |
| **Database** | SQLite (`sar_planner.db`) |
| **Testing** | Pytest, FastAPI `TestClient` (`93` automated tests) |
| **Deployment** | Vercel (Frontend), Render (Backend) |

---

## Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── algorithms/       # Custom A*, Dijkstra, cost models, comparison
│   │   ├── api/              # FastAPI routers (routes, road_network, india_data, resources, intel)
│   │   ├── config/           # Pydantic settings
│   │   ├── database/         # SQLAlchemy engine, base, session
│   │   ├── disaster_data/    # Open-Meteo, NASA FIRMS, IMD, Bhuvan adapters
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── road_network/     # PyOsmium PBF extractor, OSMnx downloader, GraphML managers
│   │   ├── schemas/          # Pydantic v2 request/response schemas
│   │   ├── services/         # Routing, validation, risk, rerouting, coordination services
│   │   └── main.py           # FastAPI application entrypoint
│   └── requirements.txt
├── frontend/
│   ├── public/textures/      # Earth surface, normal, specular, and cloud textures
│   ├── src/
│   │   ├── components/       # OrbitGlobe3D, MapView, Sidebar, Topbar, TacticalUI, tables
│   │   ├── layouts/          # DashboardLayout
│   │   ├── pages/            # All 10 operational pages
│   │   ├── services/         # API client & demo helpers
│   │   ├── styles/           # ORBIT RESCUE glassmorphic design system
│   │   └── utils/            # Grid <-> WGS84 coordinate utilities
│   └── package.json
├── docs/                     # Algorithm, API, Database, and Road-Network documentation
├── tests/                    # 16 Pytest modules (93 tests)
├── PROJECT_ROADMAP.md
├── render.yaml
└── frontend/vercel.json
```

---

## Quick Start

### 1. Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **Optional Environment Variables (`backend/.env`):**
  - `FIRMS_MAP_KEY` — NASA FIRMS active fire API key
  - `IMD_FEED_URL` — Registered IMD feed endpoint
  - `BHUVAN_FEED_URL` — NRSC Bhuvan/NDEM feed endpoint
- **India PBF Dataset (Optional Offline Routing):** Place `india-latest.osm.pbf` in `backend/data/raw/india-latest.osm.pbf` to enable nationwide regional extraction.

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

- **App URL:** `http://127.0.0.1:5173`
- **Production Build:** `npm run build`

### 3. Automated Tests

```powershell
.\backend\.venv\Scripts\python.exe -m pytest -v
```

---

## Documentation

- [API Documentation](docs/API_DOCUMENTATION.md)
- [Algorithm Design](docs/ALGORITHM_DESIGN.md)
- [Database Design](docs/DATABASE_DESIGN.md)
- [Road Network Design](docs/ROAD_NETWORK_DESIGN.md)
- [Project Roadmap & Verification Status](PROJECT_ROADMAP.md)
