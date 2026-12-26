"""Open-Meteo free weather observation adapter (no API key required)."""

from __future__ import annotations

from datetime import datetime, timezone

from app.disaster_data.base import (
    AdapterFetchResult,
    NormalizedObservation,
    fetch_with_retry,
)

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def fetch_open_meteo_observations(
    latitude: float,
    longitude: float,
) -> AdapterFetchResult:
    """Fetch current precipitation, rain, and wind observations from Open-Meteo."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "precipitation,rain,wind_speed_10m,temperature_2m,weather_code",
        "timezone": "UTC",
    }
    try:
        resp = fetch_with_retry(OPEN_METEO_URL, params=params, timeout_s=10.0)
        payload = resp.json()
        current = payload.get("current") or {}
        if not current:
            return AdapterFetchResult(
                status="error",
                error="Open-Meteo response missing 'current' weather block.",
            )

        time_str = current.get("time")
        observed_at = (
            datetime.fromisoformat(time_str.replace("Z", "+00:00")).replace(
                tzinfo=timezone.utc
            )
            if time_str
            else datetime.now(timezone.utc)
        )
        rain = float(current.get("rain") or 0.0)
        precip = float(current.get("precipitation") or 0.0)
        wind = float(current.get("wind_speed_10m") or 0.0)
        temp = current.get("temperature_2m")

        observations = []
        if rain >= 10.0 or precip >= 15.0:
            sev = "Critical" if max(rain, precip) >= 35.0 else "High"
            observations.append(
                NormalizedObservation(
                    external_id=f"openmeteo:rain:{latitude:.3f}:{longitude:.3f}:{observed_at.isoformat()}",
                    hazard_type="heavy_rainfall",
                    latitude=latitude,
                    longitude=longitude,
                    severity=sev,
                    observed_at=observed_at,
                    confidence="model_forecast_current",
                    data_quality="observed",
                    intensity_value=max(rain, precip),
                    intensity_unit="mm/h",
                    raw_summary=f"Open-Meteo rain={rain} mm, precip={precip} mm, wind={wind} km/h",
                )
            )
        elif wind >= 50.0:
            sev = "Critical" if wind >= 75.0 else "High"
            observations.append(
                NormalizedObservation(
                    external_id=f"openmeteo:wind:{latitude:.3f}:{longitude:.3f}:{observed_at.isoformat()}",
                    hazard_type="severe_weather",
                    latitude=latitude,
                    longitude=longitude,
                    severity=sev,
                    observed_at=observed_at,
                    confidence="model_forecast_current",
                    data_quality="observed",
                    intensity_value=wind,
                    intensity_unit="km/h",
                    raw_summary=f"Open-Meteo high wind={wind} km/h, temp={temp} C",
                )
            )
        else:
            observations.append(
                NormalizedObservation(
                    external_id=f"openmeteo:clear:{latitude:.3f}:{longitude:.3f}:{observed_at.isoformat()}",
                    hazard_type="weather_observation",
                    latitude=latitude,
                    longitude=longitude,
                    severity="Low",
                    observed_at=observed_at,
                    confidence="model_forecast_current",
                    data_quality="observed",
                    intensity_value=precip,
                    intensity_unit="mm/h",
                    raw_summary=f"Open-Meteo precip={precip} mm, wind={wind} km/h, temp={temp} C",
                )
            )

        return AdapterFetchResult(status="success", observations=observations)
    except Exception as exc:
        return AdapterFetchResult(status="error", error=str(exc))
