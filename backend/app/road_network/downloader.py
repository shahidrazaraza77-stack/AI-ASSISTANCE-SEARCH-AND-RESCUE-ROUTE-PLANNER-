"""OpenStreetMap road-network downloader using OSMnx with bounded safety checks."""

from __future__ import annotations

import osmnx as ox
import networkx as nx


def download_osm_graph(
    min_lat: float,
    max_lat: float,
    min_lng: float,
    max_lng: float,
    network_type: str = "drive",
    timeout_s: int = 30,
    max_bbox_deg: float = 0.25,
) -> nx.MultiDiGraph:
    """Download a drivable OSM road network within a bounded WGS84 bounding box.

    Note: Uses OSMnx 2.x bbox=(left, bottom, right, top) signature.
    """
    if not (-90.0 <= min_lat < max_lat <= 90.0):
        raise ValueError(f"Invalid latitude bounds: ({min_lat}, {max_lat}).")
    if not (-180.0 <= min_lng < max_lng <= 180.0):
        raise ValueError(f"Invalid longitude bounds: ({min_lng}, {max_lng}).")
    if (max_lat - min_lat) > max_bbox_deg or (max_lng - min_lng) > max_bbox_deg:
        raise ValueError(
            f"Bounding box span exceeds max_bbox_deg={max_bbox_deg} to prevent unbounded Overpass downloads."
        )

    ox.settings.requests_timeout = timeout_s
    ox.settings.use_cache = True

    try:
        return ox.graph_from_bbox(
            bbox=(min_lng, min_lat, max_lng, max_lat),
            network_type=network_type,
            simplify=True,
        )
    except Exception as exc:
        raise RuntimeError(
            f"Failed to download OpenStreetMap road network from Overpass API: {exc}"
        ) from exc
