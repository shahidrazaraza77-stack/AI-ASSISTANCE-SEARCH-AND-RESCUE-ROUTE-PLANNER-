# ORBIT RESCUE — Deployment Audit Report

**Project:** ORBIT RESCUE (AI-Assisted Search & Rescue Route Planner)  
**Audit Date:** 2026-12-27  
**Target Stack:** Vercel (Frontend) → Render (FastAPI Backend) → Managed PostgreSQL → Persistent OSM Storage

---

## Summary of Findings

| # | Severity | Component / File | Root Cause | Proposed Fix | Verification Method |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Critical** | `backend/app/database/database.py`, `backend/requirements.txt`, `render.yaml` | `render.yaml` points `DATABASE_URL` to ephemeral `sqlite:///./sar_planner.db`, and `psycopg[binary]` is missing from `requirements.txt`. | Add `psycopg[binary]` and `alembic`, normalize `postgres://` URLs, add PostgreSQL pooling (`pool_pre_ping`), create Alembic baseline + SQLite→PostgreSQL migration script. | `pytest`, Alembic check, `--dry-run` migration test. |
| 2 | **Critical** | `backend/app/road_network/india_region_manager.py`, `pbf_extractor.py`, `graph_manager.py` | `DEFAULT_INDIA_PBF_PATH` and cache directories are hardcoded relative to `__file__`; no `OSM_PBF_PATH`, `OSM_DATA_DIR`, `OSM_GRAPH_CACHE_DIR`, or `OSM_STORAGE_MODE` env vars. | Wire configurable OSM paths in `Settings` and inject them into `IndiaRegionManager` and `RoadGraphManager`. | Unit test + `/api/india-data/status`. |
| 3 | **High** | `backend/app/config/settings.py`, `render.yaml` | `CORS_ORIGINS` defaults only to `localhost:5173`/`127.0.0.1:5173`; production Vercel domain must be configurable. | Document `CORS_ORIGINS` in `.env.example` and `render.yaml`; keep strict origin list (no wildcard `*` with credentials). | CORS header check & docs. |
| 4 | **High** | `backend/app/main.py` | `/health` does not verify DB connectivity (`SELECT 1`), and unhandled exceptions lack a safe production JSON handler + structured logging. | Add DB `SELECT 1` probe to `/health`, structured logging, and global exception handler hiding stack traces in `production`. | `GET /health` test. |
| 5 | **Medium** | `frontend/src/services/api.js` | Falls back to `http://127.0.0.1:8000` even in production builds if `VITE_API_BASE_URL` is omitted. | Keep `127.0.0.1:8000` fallback for `DEV`, and log a clear configuration error in `PROD` if `VITE_API_BASE_URL` is missing. | `npm run build` + API check. |
| 6 | **Medium** | `render.yaml` | Multi-worker Uvicorn with `ENABLE_SCHEDULER=true` would start duplicate APScheduler instances. | Enforce `--workers 1` in `render.yaml` or configurable `ENABLE_SCHEDULER`, and document single-worker scheduler behavior. | Config inspection. |
| 7 | **Info** | `.gitignore`, `backend/data/raw/india-latest.osm.pbf` | 1.61 GB PBF is properly excluded from Git; requires persistent disk or object storage on cloud hosts. | Document persistent disk / object-storage options and mount instructions in `OSM_PBF_STORAGE_GUIDE.md`. | `git status` & docs. |
