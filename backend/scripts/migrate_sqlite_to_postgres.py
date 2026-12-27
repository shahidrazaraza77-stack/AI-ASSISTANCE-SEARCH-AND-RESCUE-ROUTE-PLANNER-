"""Non-destructive SQLite to PostgreSQL migration utility for ORBIT RESCUE.

Usage:
    python backend/scripts/migrate_sqlite_to_postgres.py --source sqlite:///./backend/sar_planner.db --target postgresql+psycopg://... --dry-run
    python backend/scripts/migrate_sqlite_to_postgres.py --source sqlite:///./backend/sar_planner.db --target postgresql+psycopg://...
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List

from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config.settings import normalize_database_url  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.models.disaster import (  # noqa: E402
    AlertRecord,
    DataSource,
    HazardEvent,
    HazardObservation,
    MonitoringJob,
    RoadRisk,
)
from app.models.resources import (  # noqa: E402
    HazardZone,
    Mission,
    Obstacle,
    RescueTeam,
    RouteRecord,
    TeamLocation,
    Victim,
)

# Dependency-ordered ORM models so parent foreign keys always exist first
ORDERED_MODELS = [
    RescueTeam,
    TeamLocation,
    Victim,
    Obstacle,
    HazardZone,
    Mission,
    RouteRecord,
    DataSource,
    MonitoringJob,
    HazardObservation,
    HazardEvent,
    RoadRisk,
    AlertRecord,
]


def migrate_data(source_url: str, target_url: str, dry_run: bool = True) -> Dict[str, Any]:
    """Copy records from source SQLite DB to target DB while preserving IDs and timestamps."""
    src_engine = create_engine(normalize_database_url(source_url), future=True)
    dst_engine = create_engine(normalize_database_url(target_url), future=True)

    if not dry_run:
        Base.metadata.create_all(bind=dst_engine)

    src_inspector = inspect(src_engine)
    src_tables = set(src_inspector.get_table_names())

    report: Dict[str, Any] = {"dry_run": dry_run, "tables": {}}

    with Session(src_engine) as src_sess, Session(dst_engine) as dst_sess:
        for model in ORDERED_MODELS:
            table_name = model.__tablename__
            if table_name not in src_tables:
                report["tables"][table_name] = {"source": 0, "inserted": 0, "skipped": 0, "failed": 0}
                continue

            rows = src_sess.execute(select(model)).scalars().all()
            inserted = 0
            skipped = 0
            failed = 0

            dst_existing_ids = set()
            if not dry_run and inspect(dst_engine).has_table(table_name):
                dst_existing_ids = {
                    r[0] for r in dst_sess.execute(text(f'SELECT id FROM "{table_name}"')).fetchall()
                }

            for row in rows:
                if row.id in dst_existing_ids:
                    skipped += 1
                    continue

                if dry_run:
                    inserted += 1
                    continue

                try:
                    data = {col.name: getattr(row, col.name) for col in model.__table__.columns}
                    dst_sess.add(model(**data))
                    inserted += 1
                except Exception as exc:
                    failed += 1
                    print(f"[ERROR] {table_name} id={row.id}: {exc}", file=sys.stderr)

            if not dry_run:
                dst_sess.commit()
                if not normalize_database_url(target_url).startswith("sqlite") and rows:
                    dst_sess.execute(
                        text(
                            f"SELECT setval(pg_get_serial_sequence('\"{table_name}\"', 'id'), "
                            f"COALESCE((SELECT MAX(id) FROM \"{table_name}\"), 1), true)"
                        )
                    )
                    dst_sess.commit()

            report["tables"][table_name] = {
                "source": len(rows),
                "would_insert" if dry_run else "inserted": inserted,
                "skipped": skipped,
                "failed": failed,
            }

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Migrate ORBIT RESCUE SQLite data to PostgreSQL.")
    parser.add_argument("--source", required=True, help="Source SQLite URL, e.g. sqlite:///./backend/sar_planner.db")
    parser.add_argument("--target", required=True, help="Target PostgreSQL URL")
    parser.add_argument("--dry-run", action="store_true", help="Inspect and report counts without writing")
    args = parser.parse_args()

    result = migrate_data(args.source, args.target, dry_run=args.dry_run)
    print("Migration Report:", result)


if __name__ == "__main__":
    main()
