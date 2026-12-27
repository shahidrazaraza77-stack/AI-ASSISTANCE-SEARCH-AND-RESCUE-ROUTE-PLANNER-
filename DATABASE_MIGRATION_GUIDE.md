# Database Migration Guide (SQLite → Managed PostgreSQL)

## 1. Schema Management (Alembic)

Alembic is configured in `backend/alembic.ini` and `backend/alembic/env.py`, reading `DATABASE_URL` via `Settings.normalized_database_url` (converting `postgres://` and `postgresql://` to `postgresql+psycopg://`).

```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
```

## 2. Migrating Existing SQLite Records

Use `backend/scripts/migrate_sqlite_to_postgres.py` to copy records non-destructively in foreign-key dependency order while preserving IDs and timestamps:

### Dry-Run (Recommended First)
```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\migrate_sqlite_to_postgres.py `
  --source sqlite:///./backend/sar_planner.db `
  --target postgresql+psycopg://USER:PASS@HOST:5432/DBNAME `
  --dry-run
```

### Execute Migration
```powershell
.\backend\.venv\Scripts\python.exe backend\scripts\migrate_sqlite_to_postgres.py `
  --source sqlite:///./backend/sar_planner.db `
  --target postgresql+psycopg://USER:PASS@HOST:5432/DBNAME
```

- Existing IDs in the target table are **skipped** (never overwritten).
- PostgreSQL `SERIAL` sequences are automatically synchronized (`setval`) after import.

## 3. Backup & Restore

- **Backup:** `pg_dump "$DATABASE_URL" > orbit_rescue_backup.sql`
- **Restore:** `psql "$DATABASE_URL" < orbit_rescue_backup.sql`
