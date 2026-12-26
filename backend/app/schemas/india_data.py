"""Pydantic v2 schemas for India-wide OSM PBF regional extraction and routing."""

from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel

from app.schemas.road_route import (
    RoadNetworkDownloadRequest,
    RoadRouteRequest,
)


class IndiaDataStatusResponse(BaseModel):
    """Availability status of the India PBF dataset and cached regions."""

    pbf_available: bool
    pbf_path: str
    pbf_size_bytes: int
    cached_region_count: int
    active_region_id: Optional[str] = None
    message: str


class IndiaRegionSummary(BaseModel):
    """Metadata for a cached regional road graph extracted from India PBF."""

    region_id: str
    bounds: Dict[str, float]
    node_count: int
    edge_count: int
    file_size_bytes: int
    extraction_time_s: float
    extracted_at: str
    cache_path: str


class IndiaExtractRequest(RoadNetworkDownloadRequest):
    """Request to extract a bounded regional graph from india-latest.osm.pbf."""


class IndiaRouteRequest(RoadRouteRequest):
    """Road routing request against an extracted India PBF regional graph."""

    region_id: Optional[str] = None
