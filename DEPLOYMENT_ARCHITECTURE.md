# ORBIT RESCUE — Deployment Architecture

## System Architecture Diagram

```mermaid
flowchart LR
    Browser["Browser (React + Three.js + Leaflet)"] -->|HTTPS + CORS| Vercel["Vercel Frontend (Vite SPA)"]
    Browser -->|HTTPS API Calls| Render["Render FastAPI Backend (Uvicorn --workers 1)"]
    Render -->|SQLAlchemy + psycopg| Postgres["Managed PostgreSQL (DATABASE_URL)"]
    Render -->|PyOsmium / GraphML| Disk["Persistent OSM Storage (OSM_DATA_DIR)"]
    Render -->|APScheduler / HTTPX| Feeds["External Feeds (Open-Meteo, optional FIRMS/IMD/Bhuvan)"]
```

## Service Responsibilities & Data Flow

1. **Vercel Frontend (`frontend/`):** Serves the landing page (`/`) and operational dashboard (`/dashboard`) from `dist/`. Sends API requests to `VITE_API_BASE_URL`.
2. **Render Backend (`backend/`):** Runs FastAPI (`uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`), executes custom `heapq` A* & Dijkstra routing, validates coverage, processes hazard events, and schedules disaster sync.
3. **Managed PostgreSQL:** Persists `rescue_teams`, `team_locations`, `victims`, `obstacles`, `hazard_zones`, `missions`, `route_records`, `data_sources`, `monitoring_jobs`, `hazard_observations`, `hazard_events`, `road_risks`, and `alert_records`.
4. **Persistent OSM Storage:** Stores `india-latest.osm.pbf` (1.61 GB) and extracted regional `.graphml` caches (`OSM_GRAPH_CACHE_DIR`).

## Recommended Deployment Order

1. Provision Managed PostgreSQL on Render and run `alembic upgrade head`.
2. (Optional) Migrate existing SQLite records using `backend/scripts/migrate_sqlite_to_postgres.py --dry-run` then without `--dry-run`.
3. Deploy Backend on Render (`render.yaml`) and verify `GET /health` returns `{"status": "healthy", "database": "connected"}`.
4. Deploy Frontend on Vercel (`frontend/` root) with `VITE_API_BASE_URL` set to the Render URL.
5. Set `CORS_ORIGINS` on Render to the deployed Vercel URL and re-verify end-to-end.
