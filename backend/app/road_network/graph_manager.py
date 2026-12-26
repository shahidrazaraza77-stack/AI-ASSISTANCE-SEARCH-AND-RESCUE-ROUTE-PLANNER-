"""Local GraphML caching and in-memory management for downloaded road networks."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Tuple

import osmnx as ox

from app.road_network.downloader import download_osm_graph
from app.road_network.graph_builder import build_road_graph_from_networkx
from app.road_network.graph_utils import RoadGraph

DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[3] / "data" / "processed" / "osm_cache"


@dataclass
class ActiveGraphEntry:
    """Metadata and graph container for the currently loaded road network."""

    graph: RoadGraph
    bounds: Tuple[float, float, float, float]  # (min_lat, max_lat, min_lng, max_lng)
    network_type: str
    cache_path: Path
    downloaded_at: datetime


class RoadGraphManager:
    """Manages loading, GraphML caching, and refreshing of RoadGraph instances."""

    def __init__(self, cache_dir: Path | str = DEFAULT_CACHE_DIR) -> None:
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._memory_cache: Dict[str, RoadGraph] = {}
        self.active_entry: Optional[ActiveGraphEntry] = None

    @staticmethod
    def _cache_key(
        min_lat: float,
        max_lat: float,
        min_lng: float,
        max_lng: float,
        network_type: str,
    ) -> str:
        raw = f"{min_lat:.5f}:{max_lat:.5f}:{min_lng:.5f}:{max_lng:.5f}:{network_type}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def cache_path_for(
        self,
        min_lat: float,
        max_lat: float,
        min_lng: float,
        max_lng: float,
        network_type: str = "drive",
    ) -> Path:
        key = self._cache_key(min_lat, max_lat, min_lng, max_lng, network_type)
        return self.cache_dir / f"road_{network_type}_{key}.graphml"

    def has_cached_graph(
        self,
        min_lat: float,
        max_lat: float,
        min_lng: float,
        max_lng: float,
        network_type: str = "drive",
    ) -> bool:
        key = self._cache_key(min_lat, max_lat, min_lng, max_lng, network_type)
        if key in self._memory_cache:
            return True
        return self.cache_path_for(min_lat, max_lat, min_lng, max_lng, network_type).exists()

    def load_from_graphml(
        self,
        file_path: Path | str,
        network_type: str = "drive",
    ) -> RoadGraph:
        """Load a cached GraphML file into a RoadGraph."""
        nx_graph = ox.load_graphml(filepath=Path(file_path))
        return build_road_graph_from_networkx(nx_graph, network_type=network_type)

    def get_or_download_graph(
        self,
        min_lat: float,
        max_lat: float,
        min_lng: float,
        max_lng: float,
        network_type: str = "drive",
        force_refresh: bool = False,
    ) -> RoadGraph:
        """Return cached RoadGraph or download and persist it to GraphML."""
        key = self._cache_key(min_lat, max_lat, min_lng, max_lng, network_type)
        bounds = (min_lat, max_lat, min_lng, max_lng)
        graphml_path = self.cache_path_for(
            min_lat, max_lat, min_lng, max_lng, network_type
        )

        if not force_refresh and key in self._memory_cache:
            graph = self._memory_cache[key]
            self.active_entry = ActiveGraphEntry(
                graph=graph,
                bounds=bounds,
                network_type=network_type,
                cache_path=graphml_path,
                downloaded_at=datetime.fromtimestamp(
                    graphml_path.stat().st_mtime, tz=timezone.utc
                )
                if graphml_path.exists()
                else datetime.now(timezone.utc),
            )
            return graph

        if not force_refresh and graphml_path.exists():
            graph = self.load_from_graphml(graphml_path, network_type=network_type)
            self._memory_cache[key] = graph
            self.active_entry = ActiveGraphEntry(
                graph=graph,
                bounds=bounds,
                network_type=network_type,
                cache_path=graphml_path,
                downloaded_at=datetime.fromtimestamp(
                    graphml_path.stat().st_mtime, tz=timezone.utc
                ),
            )
            return graph

        nx_graph = download_osm_graph(
            min_lat=min_lat,
            max_lat=max_lat,
            min_lng=min_lng,
            max_lng=max_lng,
            network_type=network_type,
        )
        graph = build_road_graph_from_networkx(nx_graph, network_type=network_type)
        if graph.node_count == 0 or graph.edge_count == 0:
            raise ValueError(
                "Downloaded OpenStreetMap road network is empty (0 nodes or 0 drivable edges). "
                "Previous cached graph (if any) was preserved."
            )
        ox.save_graphml(nx_graph, filepath=graphml_path)
        self._memory_cache[key] = graph
        self.active_entry = ActiveGraphEntry(
            graph=graph,
            bounds=bounds,
            network_type=network_type,
            cache_path=graphml_path,
            downloaded_at=datetime.now(timezone.utc),
        )
        return graph

    def covers_point(self, lat: float, lng: float) -> bool:
        """Return True if active_entry exists and its bounds contain (lat, lng)."""
        if self.active_entry is None:
            return False
        min_lat, max_lat, min_lng, max_lng = self.active_entry.bounds
        return min_lat <= lat <= max_lat and min_lng <= lng <= max_lng

    def covers_bounds(
        self, min_lat: float, max_lat: float, min_lng: float, max_lng: float
    ) -> bool:
        """Return True if active_entry covers the requested bounding box."""
        if self.active_entry is None:
            return False
        a_min_lat, a_max_lat, a_min_lng, a_max_lng = self.active_entry.bounds
        return (
            a_min_lat <= min_lat
            and max_lat <= a_max_lat
            and a_min_lng <= min_lng
            and max_lng <= a_max_lng
        )
