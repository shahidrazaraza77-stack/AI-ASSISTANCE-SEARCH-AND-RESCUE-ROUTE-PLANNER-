"""Database engine configuration (SQLite & PostgreSQL) and initialization."""

from __future__ import annotations

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from app.config.settings import get_settings
from app.database.base import Base

settings = get_settings()
db_url = settings.normalized_database_url
is_sqlite = db_url.startswith("sqlite")

engine_kwargs = {"future": True}
if is_sqlite:
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_recycle"] = 300
    engine_kwargs["pool_size"] = 5
    engine_kwargs["max_overflow"] = 10

engine = create_engine(db_url, **engine_kwargs)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Enforce foreign-key constraints on every SQLite connection."""
    if is_sqlite:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    future=True,
)


def check_db_connectivity() -> tuple[bool, str]:
    """Run a lightweight SELECT 1 probe to verify database connectivity."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "connected"
    except Exception as exc:
        return False, str(exc)


def _apply_sqlite_migrations() -> None:
    """Safely add new columns to existing SQLite tables without dropping data."""
    if not is_sqlite:
        return

    new_route_columns = {
        "routing_engine": "VARCHAR(32) NOT NULL DEFAULT 'grid'",
        "original_start": "JSON",
        "original_goal": "JSON",
        "snapped_start": "JSON",
        "snapped_goal": "JSON",
        "geometry": "JSON",
        "distance_m": "FLOAT",
    }
    new_team_columns = {
        "team_leader": "VARCHAR(120)",
        "contact_number": "VARCHAR(40)",
        "team_type": "VARCHAR(48) NOT NULL DEFAULT 'General Rescue'",
        "member_count": "INTEGER NOT NULL DEFAULT 4",
    }
    with engine.begin() as conn:
        team_rows = conn.exec_driver_sql("PRAGMA table_info(rescue_teams)").fetchall()
        existing_team_cols = {row[1] for row in team_rows}
        for col_name, col_ddl in new_team_columns.items():
            if col_name not in existing_team_cols:
                conn.exec_driver_sql(
                    f"ALTER TABLE rescue_teams ADD COLUMN {col_name} {col_ddl}"
                )

        rows = conn.exec_driver_sql("PRAGMA table_info(route_records)").fetchall()
        existing = {row[1] for row in rows}
        for col_name, col_ddl in new_route_columns.items():
            if col_name not in existing:
                conn.exec_driver_sql(
                    f"ALTER TABLE route_records ADD COLUMN {col_name} {col_ddl}"
                )


def init_db() -> None:
    """Import all ORM models, create tables, and apply safe SQLite column migrations."""
    import app.models.disaster  # noqa: F401
    import app.models.resources  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _apply_sqlite_migrations()
