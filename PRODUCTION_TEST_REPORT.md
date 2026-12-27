# ORBIT RESCUE — Production Test Report

**Test Date:** 2026-12-27

## 1. Backend Automated Tests (`pytest`)
- **Command:** `.\backend\.venv\Scripts\python.exe -m pytest -v`
- **Scope:** 17 test modules (`tests/test_astar.py` through `tests/test_deployment_readiness.py`)
- **Database Tested:** Isolated temporary SQLite databases (PostgreSQL URL normalization & `psycopg` pooling configured; live PostgreSQL instance not provisioned locally).

## 2. Frontend Production Build (`vite build`)
- **Command:** `Set-Location frontend; npm run build`
- **Result:** `✓ built in 6.52s` (`1654` modules transformed, zero errors).
- **Chunks:** `LandingPage-Bh8bXVnl.js` (`20.34 kB`), `App-7Nq9mp4t.js` (`274.93 kB`), `OrbitGlobe3D-DdcEcq7F.js` (`550.51 kB`), `index-C-AAZG3x.js` (`149.07 kB`).

## 3. SQLite → PostgreSQL Migration Dry-Run
- **Command:** `.\backend\.venv\Scripts\python.exe backend\scripts\migrate_sqlite_to_postgres.py --source sqlite:///./backend/sar_planner.db --target sqlite:///./backend/sar_planner.db --dry-run`
- **Result:** Exit code `0`, `0` failures (`rescue_teams: 1`, `team_locations: 3`, `victims: 3`, `obstacles: 3`, `hazard_zones: 2`, `missions: 3`, `route_records: 22`, `data_sources: 4`, `monitoring_jobs: 10`, `hazard_observations: 10`).
