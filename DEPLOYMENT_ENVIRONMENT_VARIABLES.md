# ORBIT RESCUE — Environment Variables Reference

> **Security Rule:** Never commit `.env` files or place real secret values in documentation or `VITE_*` variables.

## Backend Environment Variables (`backend/.env` / Render)

| Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `ENVIRONMENT` | Yes (Prod) | `development` | Set to `production` on Render to suppress stack traces in HTTP 500 responses. |
| `LOG_LEVEL` | No | `INFO` | Python logging level (`INFO`, `WARNING`, `ERROR`). |
| `DATABASE_URL` | Yes (Prod) | `sqlite:///./sar_planner.db` | Managed PostgreSQL URL (`postgres://` or `postgresql://` normalized to `postgresql+psycopg://`). |
| `CORS_ORIGINS` | Yes (Prod) | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed browser origins (set to your exact Vercel URL). |
| `OSM_STORAGE_MODE` | No | `local` | `local`, `persistent_disk`, or `object_storage_cache`. |
| `OSM_DATA_DIR` | No | `backend/data` | Base directory for raw PBF and processed GraphML caches. |
| `OSM_PBF_PATH` | No | `<OSM_DATA_DIR>/raw/india-latest.osm.pbf` | Explicit path to the India PBF file. |
| `OSM_GRAPH_CACHE_DIR` | No | `<OSM_DATA_DIR>/processed/india_regions` | Directory for extracted `.graphml` and `.meta.json` caches. |
| `ENABLE_SCHEDULER` | No | `true` | Enables APScheduler background disaster sync (use `--workers 1`). |
| `SYNC_INTERVAL_MINUTES` | No | `30` | Interval in minutes between scheduled disaster sync jobs. |
| `FIRMS_MAP_KEY` | Optional | `""` | NASA FIRMS active fire API key. Unconfigured if omitted. |
| `IMD_FEED_URL` | Optional | `""` | Registered IMD feed URL. Unconfigured if omitted. |
| `BHUVAN_FEED_URL` | Optional | `""` | NRSC Bhuvan/NDEM feed URL. Unconfigured if omitted. |

## Frontend Environment Variables (`frontend/.env` / Vercel)

| Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `VITE_API_BASE_URL` | Yes (Prod) | `http://127.0.0.1:8000` (DEV only) | Public HTTPS URL of the deployed Render FastAPI service (e.g. `https://orbit-rescue-api.onrender.com`). |
