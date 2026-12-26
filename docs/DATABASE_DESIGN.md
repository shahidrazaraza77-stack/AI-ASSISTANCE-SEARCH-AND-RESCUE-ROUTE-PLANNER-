# Database Design — AI-Assisted Search & Rescue Route Planner

## 1. Architecture & Configuration
- **Engine:** SQLite via SQLAlchemy 2.x (`backend/app/database/database.py`).
- **Default Development URL:** `sqlite:///./sar_planner.db` (configurable via `DATABASE_URL` in `.env`).
- **Foreign Keys:** `PRAGMA foreign_keys=ON` is executed on every SQLite connection.
- **Session Lifecycle:** `get_db()` (`backend/app/database/session.py`) injects a request-scoped `Session` and closes it in a `finally` block.
- **Initialization:** `init_db()` runs automatically during FastAPI `lifespan` startup (`Base.metadata.create_all`).

## 2. Tables & Relationships

| Table | Purpose | Key Columns & Constraints |
|---|---|---|
| `rescue_teams` | Staging locations & status | `id` (PK), `name` (UNIQUE), `latitude`, `longitude`, `status` |
| `victims` | Non-personal victim markers | `id` (PK), `identifier`, `latitude`, `longitude`, `priority`, `status` |
| `obstacles` | Blocked roads & barriers | `id` (PK), `obstacle_type`, `latitude`, `longitude`, `is_active` |
| `hazard_zones` | Simulated hazard overlays | `id` (PK), `hazard_type`, `latitude`, `longitude`, `severity`, `radius` (> 0), `is_active` |
| `missions` | Rescue mission records | `id` (PK), `name`, `status`, `priority`, `rescue_team_id` (FK -> `rescue_teams.id`, `ON DELETE SET NULL`), `destination_latitude`, `destination_longitude` |
| `route_records` | Persisted route calculations | `id` (PK), `mission_id` (FK -> `missions.id`, `ON DELETE CASCADE`), `algorithm`, `strategy`, `movement_mode`, JSON `start_coordinates`, `goal_coordinates`, `path`, cost & node metrics |

## 3. Persistence & Testing Setup
- **Route Persistence:** `POST /api/routes/plan`, `POST /api/routes/reroute`, and `POST /api/routes/multi-victim` persist a `RouteRecord` only when `persist=true` and the route succeeds. Failed route requests (`404`) are never stored.
- **Testing Isolation:** `tests/test_database_and_crud.py` overrides `get_db` with a temporary SQLite database in `pytest`'s `tmp_path`, leaving `sar_planner.db` untouched.
- **Git Hygiene:** `*.db`, `*.sqlite`, and `*.sqlite3` are excluded in `.gitignore`.
