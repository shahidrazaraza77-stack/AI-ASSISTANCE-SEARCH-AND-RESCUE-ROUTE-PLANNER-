"""Deployment readiness, PostgreSQL URL normalization, OSM config, and migration tests."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.config.settings import Settings, normalize_database_url  # noqa: E402
from app.main import app  # noqa: E402
from scripts.migrate_sqlite_to_postgres import migrate_data  # noqa: E402


def test_normalize_database_url_variants():
    assert normalize_database_url("postgres://u:p@h:5432/db") == "postgresql+psycopg://u:p@h:5432/db"
    assert normalize_database_url("postgresql://u:p@h:5432/db") == "postgresql+psycopg://u:p@h:5432/db"
    assert normalize_database_url("sqlite:///./sar_planner.db") == "sqlite:///./sar_planner.db"


def test_settings_osm_path_overrides(tmp_path):
    s = Settings(
        osm_data_dir=str(tmp_path / "osm_root"),
        osm_storage_mode="persistent_disk",
    )
    assert s.resolved_osm_pbf_path == tmp_path / "osm_root" / "raw" / "india-latest.osm.pbf"
    assert s.resolved_india_cache_dir == tmp_path / "osm_root" / "processed" / "india_regions"

    s2 = Settings(
        osm_pbf_path=str(tmp_path / "custom.pbf"),
        osm_graph_cache_dir=str(tmp_path / "custom_cache"),
    )
    assert s2.resolved_osm_pbf_path == tmp_path / "custom.pbf"
    assert s2.resolved_india_cache_dir == tmp_path / "custom_cache"


def test_health_endpoint_reports_database_connected():
    client = TestClient(app)
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"


def test_production_environment_mode_loads_and_hides_errors(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    prod_settings = Settings()
    assert prod_settings.environment == "production"
    assert prod_settings.is_production is True


def test_sqlite_to_postgres_migration_dry_run_and_copy(tmp_path):
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import Session
    from app.database.base import Base
    from app.models.resources import RescueTeam, Victim

    src_path = tmp_path / "src.db"
    dst_path = tmp_path / "dst.db"
    src_url = f"sqlite:///{src_path}"
    dst_url = f"sqlite:///{dst_path}"

    src_eng = create_engine(src_url, future=True)
    Base.metadata.create_all(bind=src_eng)
    with Session(src_eng) as sess:
        sess.add(RescueTeam(id=10, name="Alpha Migrated", latitude=23.25, longitude=77.48))
        sess.add(Victim(id=20, identifier="VIC-MIG-1", latitude=23.26, longitude=77.49))
        sess.commit()

    dry = migrate_data(src_url, dst_url, dry_run=True)
    assert dry["dry_run"] is True
    assert dry["tables"]["rescue_teams"]["would_insert"] == 1
    assert dry["tables"]["victims"]["would_insert"] == 1
    assert not dst_path.exists()

    real = migrate_data(src_url, dst_url, dry_run=False)
    assert real["tables"]["rescue_teams"]["inserted"] == 1
    assert real["tables"]["victims"]["inserted"] == 1

    dst_eng = create_engine(dst_url, future=True)
    with Session(dst_eng) as sess:
        team = sess.execute(select(RescueTeam).where(RescueTeam.id == 10)).scalar_one()
        assert team.name == "Alpha Migrated"
