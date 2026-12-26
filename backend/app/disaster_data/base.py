"""Base structures and HTTP retry helper for disaster data source adapters."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

import httpx


@dataclass(frozen=True)
class NormalizedObservation:
    """Common normalized representation for external disaster/weather observations."""

    external_id: str
    hazard_type: str
    latitude: float
    longitude: float
    severity: str
    observed_at: datetime
    confidence: Optional[str] = None
    data_quality: str = "observed"
    intensity_value: Optional[float] = None
    intensity_unit: Optional[str] = None
    raw_summary: Optional[str] = None


@dataclass
class AdapterFetchResult:
    """Structured outcome returned by every disaster data adapter."""

    status: str  # "success" | "unconfigured" | "error"
    observations: List[NormalizedObservation] = field(default_factory=list)
    error: Optional[str] = None


def fetch_with_retry(
    url: str,
    params: dict | None = None,
    timeout_s: float = 10.0,
    max_retries: int = 2,
) -> httpx.Response:
    """Perform HTTP GET with timeout, exponential backoff, and rate-limit checks."""
    last_exc: Optional[Exception] = None
    for attempt in range(max_retries + 1):
        try:
            with httpx.Client(timeout=timeout_s) as client:
                resp = client.get(url, params=params)
                if resp.status_code == 429:
                    raise RuntimeError("Rate limit exceeded (HTTP 429).")
                resp.raise_for_status()
                return resp
        except Exception as exc:
            last_exc = exc
            if attempt < max_retries:
                time.sleep(0.4 * (2**attempt))
    raise RuntimeError(f"HTTP request failed after {max_retries + 1} attempts: {last_exc}")
