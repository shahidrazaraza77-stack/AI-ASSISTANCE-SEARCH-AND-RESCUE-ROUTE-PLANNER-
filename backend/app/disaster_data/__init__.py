"""Disaster data collection adapters package."""

from app.disaster_data.base import AdapterFetchResult, NormalizedObservation
from app.disaster_data.bhuvan_adapter import fetch_bhuvan_observations
from app.disaster_data.imd_adapter import fetch_imd_observations
from app.disaster_data.nasa_firms_adapter import fetch_nasa_firms_observations
from app.disaster_data.open_meteo_adapter import fetch_open_meteo_observations

__all__ = [
    "AdapterFetchResult",
    "NormalizedObservation",
    "fetch_bhuvan_observations",
    "fetch_imd_observations",
    "fetch_nasa_firms_observations",
    "fetch_open_meteo_observations",
]
