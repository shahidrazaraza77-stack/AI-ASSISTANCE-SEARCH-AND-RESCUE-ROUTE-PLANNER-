# AI-Assisted Search & Rescue Route Planner

An intelligent geographical route-planning and emergency operations simulation platform built with **React**, **Leaflet / OpenStreetMap**, **FastAPI**, **SQLite / SQLAlchemy**, and a custom **Risk-Aware A\* & Dijkstra Pathfinding Engine**.

> **Disclaimer:** This system is a decision-support and educational simulation tool. It does not replace professional emergency dispatch, provide live GPS tracking or automated hazard detection, follow real-world road networks, or guarantee real-world route safety.

## Key Features
- **Interactive GIS Map:** OpenStreetMap / OpenTopoMap layers, click-to-place Rescue Teams, Victims, Obstacles, Hazard Zones, and Destinations, plus automatic bounds-fitting route polylines.
- **Dual Routing Engines:** Switch between **Real-World OpenStreetMap Road Network** routing (OSMnx + GraphML cache + street-geometry A*/Dijkstra) and **Legacy 24×24 Grid Approximation** (`Manhattan` / `Octile` heuristics).
- **Risk-Aware A* & Dijkstra Engine:** Custom Python `heapq` A* and independent Dijkstra baseline with `shortest`, `balanced`, and `safest` strategies.
- **Dynamic Rerouting & Multi-Victim Planning:** Path/edge invalidation detection + rerouting and heuristic multi-victim visitation.
- **SQLite Persistence:** Full CRUD for teams, victims, obstacles, hazard zones, missions, and unified `road_network` / `grid` route history.

## Running Locally

### Backend (FastAPI)
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
- Swagger UI: `http://127.0.0.1:8000/docs`

### Frontend (React + Vite)
```powershell
cd frontend
npm run dev
```
- App URL: `http://127.0.0.1:5173`

### Automated Tests
```powershell
.\backend\.venv\Scripts\python.exe -m pytest -v
```

# AI-ASSISTANCE-SEARCH-AND-RESCUE-ROUTE-PLANNER-
