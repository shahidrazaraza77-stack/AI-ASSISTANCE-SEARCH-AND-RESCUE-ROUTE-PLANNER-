# Render Backend Deployment Guide

## Blueprint (`render.yaml`)

- **Service Type:** Web Service (`python`)
- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1`
- **Health Check Path:** `/health` (verifies FastAPI + database `SELECT 1`)
- **Managed PostgreSQL:** Declared in `render.yaml` (`orbit-rescue-db`).

## Required Manual Dashboard Configuration

1. **`CORS_ORIGINS`:** Set to your Vercel frontend URL (e.g. `https://orbit-rescue.vercel.app`).
2. **Persistent Disk (Recommended for India PBF + GraphML Cache):**
   - Render's free web tier uses an **ephemeral filesystem** and `512 MB` RAM.
   - To persist `india-latest.osm.pbf` (1.61 GB) and extracted `.graphml` caches across restarts, attach a **Render Persistent Disk** (e.g. mounted at `/var/data/osm`) on a paid plan, upload `india-latest.osm.pbf` there, and set:
     - `OSM_DATA_DIR=/var/data/osm`
     - `OSM_STORAGE_MODE=persistent_disk`
3. **Optional Disaster Feed Keys:** `FIRMS_MAP_KEY`, `IMD_FEED_URL`, `BHUVAN_FEED_URL`.

## Important Operational Notes

- Keep `--workers 1` when `ENABLE_SCHEDULER=true` so APScheduler does not run duplicate sync jobs.
- If `india-latest.osm.pbf` is not mounted on Render, `/api/india-data/status` reports `pbf_available: false`, while **OSMnx Road Network** and **Legacy Grid** remain operational.
