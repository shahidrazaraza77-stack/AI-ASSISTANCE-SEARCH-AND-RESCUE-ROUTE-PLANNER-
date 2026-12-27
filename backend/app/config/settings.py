"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]


def normalize_database_url(url: str) -> str:
    """Normalize provider PostgreSQL URLs (postgres:// -> postgresql+psycopg://)."""
    cleaned = url.strip()
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://") :]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://") :]
    return cleaned


class Settings(BaseSettings):
    """Centralized backend settings."""

    app_name: str = "AI-Assisted Search & Rescue Route Planner"
    app_version: str = "0.1.0"
    environment: str = "development"
    log_level: str = "INFO"
    database_url: str = "sqlite:///./sar_planner.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # OSM PBF & Regional Graph Storage
    osm_storage_mode: str = "local"
    osm_data_dir: str = ""
    osm_pbf_path: str = ""
    osm_graph_cache_dir: str = ""

    # Phase 13: Disaster Monitoring & External Data Sources
    firms_map_key: str = ""
    imd_feed_url: str = ""
    bhuvan_feed_url: str = ""
    sync_interval_minutes: int = 30
    enable_scheduler: bool = True
    default_monitor_lat: float = 30.3165
    default_monitor_lng: float = 78.0322

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def normalized_database_url(self) -> str:
        return normalize_database_url(self.database_url)

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() == "production"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_osm_data_dir(self) -> Path:
        if self.osm_data_dir.strip():
            return Path(self.osm_data_dir.strip())
        return _BACKEND_DIR / "data"

    @property
    def resolved_osm_pbf_path(self) -> Path:
        if self.osm_pbf_path.strip():
            return Path(self.osm_pbf_path.strip())
        return self.resolved_osm_data_dir / "raw" / "india-latest.osm.pbf"

    @property
    def resolved_india_cache_dir(self) -> Path:
        if self.osm_graph_cache_dir.strip():
            return Path(self.osm_graph_cache_dir.strip())
        return self.resolved_osm_data_dir / "processed" / "india_regions"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
