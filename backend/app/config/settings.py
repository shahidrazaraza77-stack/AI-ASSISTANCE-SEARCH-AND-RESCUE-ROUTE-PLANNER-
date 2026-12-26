"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized backend settings."""

    app_name: str = "AI-Assisted Search & Rescue Route Planner"
    app_version: str = "0.1.0"
    environment: str = "development"
    database_url: str = "sqlite:///./sar_planner.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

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
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
