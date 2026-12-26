"""Unit and API tests for Phase 13 automated disaster data collection."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import app.models.disaster  # noqa: F401
import app.models.resources  # noqa: F401
from app.database.base import Base
from app.database.session import get_db
from app.disaster_data.nasa_firms_adapter import fetch_nasa_firms_observations
from app.disaster_data.open_meteo_adapter import fetch_open_meteo_observations
from app.main import app as fastapi_app
from app.main import settings


@pytest.fixture()
def disaster_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_phase13.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _fk(conn, _rec):
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(settings, "enable_scheduler", False)

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    fastapi_app.dependency_overrides[get_db] = override_db
    with TestClient(fastapi_app) as client:
        yield client
    fastapi_app.dependency_overrides.clear()
    engine.dispose()


def test_open_meteo_and_firms_adapters_mocked(monkeypatch):
    # Mock Open-Meteo heavy rainfall response
    monkeypatch.setattr(
        "app.disaster_data.open_meteo_adapter.fetch_with_retry",
        lambda url, params=None, timeout_s=10.0: SimpleNamespace(
            json=lambda: {
                "current": {
                    "time": "2026-12-26T09:00",
                    "rain": 22.5,
                    "precipitation": 24.0,
                    "wind_speed_10m": 18.0,
                    "temperature_2m": 16.5,
                }
            }
        ),
    )
    om_res = fetch_open_meteo_observations(30.3165, 78.0322)
    assert om_res.status == "success"
    assert len(om_res.observations) == 1
    assert om_res.observations[0].hazard_type == "heavy_rainfall"
    assert om_res.observations[0].severity == "High"

    # Unconfigured FIRMS key returns clean unconfigured status
    unconf = fetch_nasa_firms_observations(30.3165, 78.0322, map_key="")
    assert unconf.status == "unconfigured"
    assert unconf.observations == []

    # Mocked FIRMS CSV response
    csv_text = (
        "latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,satellite,instrument,confidence,version,bright_ti5,frp,daynight\n"
        "30.3201,78.0351,340.5,0.4,0.4,2026-12-26,0830,N,VIIRS,high,2.0NRT,295.0,55.2,D\n"
    )
    monkeypatch.setattr(
        "app.disaster_data.nasa_firms_adapter.fetch_with_retry",
        lambda url, timeout_s=12.0: SimpleNamespace(text=csv_text),
    )
    firms_res = fetch_nasa_firms_observations(30.3165, 78.0322, map_key="DEMO_KEY")
    assert firms_res.status == "success"
    assert len(firms_res.observations) == 1
    assert firms_res.observations[0].hazard_type == "fire"
    assert firms_res.observations[0].severity == "Critical"


def test_disaster_sync_endpoints_and_deduplication(disaster_client, monkeypatch):
    sources = disaster_client.get("/api/disaster-data/sources").json()
    assert len(sources) == 4

    monkeypatch.setattr(
        "app.disaster_data.open_meteo_adapter.fetch_with_retry",
        lambda url, params=None, timeout_s=10.0: SimpleNamespace(
            json=lambda: {
                "current": {
                    "time": "2026-12-26T09:00",
                    "rain": 0.0,
                    "precipitation": 0.0,
                    "wind_speed_10m": 12.0,
                    "temperature_2m": 19.0,
                }
            }
        ),
    )

    sync1 = disaster_client.post(
        "/api/disaster-data/sync",
        json={"latitude": 30.3165, "longitude": 78.0322},
    )
    assert sync1.status_code == 200
    assert sync1.json()["sources_checked"] == 4
    assert sync1.json()["observations_added"] == 1

    # Second sync with identical timestamp must deduplicate (0 new observations)
    sync2 = disaster_client.post(
        "/api/disaster-data/sync",
        json={"latitude": 30.3165, "longitude": 78.0322},
    )
    assert sync2.status_code == 200
    assert sync2.json()["observations_added"] == 0

    obs = disaster_client.get("/api/disaster-data/observations").json()
    assert len(obs) == 1
    assert obs[0]["source_name"] == "open_meteo"

    jobs = disaster_client.get("/api/disaster-data/jobs").json()
    assert len(jobs) == 2
