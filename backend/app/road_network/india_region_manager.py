"""Regional GraphML cache manager for India-wide OSM PBF extraction."""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import osmnx as ox

from app.road_network.graph_builder import build_road_graph_from_networkx
from app.road_network.graph_utils import (
    RoadGraph,
    compute_covering_bbox,
    compute_graph_bounds,
)
from app.road_network.pbf_extractor import (
    DEFAULT_INDIA_PBF_PATH,
    extract_region_from_pbf,
)

DEFAULT_INDIA_CACHE_DIR = (
    Path(__file__).resolve().parents[2] / "data" / "processed" / "india_regions"
)


@dataclass
class IndiaRegionEntry:
    """Metadata and loaded RoadGraph for an extracted Indian region."""

    region_id: str
    bounds: Tuple[float, float, float, float]
    node_count: int
    edge_count: int
    cache_path: Path
    file_size_bytes: int
    extraction_time_s: float
    extracted_at: str
    graph: Optional[RoadGraph] = None


class IndiaRegionManager:
    """Manages thread-safe atomic GraphML caching for India PBF regional graphs."""

    def __init__(
        self,
        pbf_path: Path | str = DEFAULT_INDIA_PBF_PATH,
        cache_dir: Path | str = DEFAULT_INDIA_CACHE_DIR,
    ) -> None:
        self.pbf_path = Path(pbf_path)
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._memory_cache: Dict[str, RoadGraph] = {}
        self._locks: Dict[str, threading.Lock] = {}
        self._locks_guard = threading.Lock()
        self.active_region_id: Optional[str] = None

    def _get_lock(self, key: str) -> threading.Lock:
        with self._locks_guard:
            if key not in self._locks:
                self._locks[key] = threading.Lock()
            return self._locks[key]

    @staticmethod
    def region_key(
        min_lat: float,
        max_lat: float,
        min_lng: float,
        max_lng: float,
    ) -> str:
        raw = f"{min_lat:.5f}:{max_lat:.5f}:{min_lng:.5f}:{max_lng:.5f}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def pbf_available(self) -> Tuple[bool, int]:
        if self.pbf_path.exists():
            return True, self.pbf_path.stat().st_size
        return False, 0

    def list_cached_regions(self) -> List[IndiaRegionEntry]:
        entries: List[IndiaRegionEntry] = []
        for meta_file in sorted(self.cache_dir.glob("region_*.meta.json")):
            try:
                data = json.loads(meta_file.read_text(encoding="utf-8"))
                graphml_path = self.cache_dir / f"region_{data['region_id']}.graphml"
                if not graphml_path.exists():
                    continue
                entries.append(
                    IndiaRegionEntry(
                        region_id=data["region_id"],
                        bounds=tuple(data["bounds"]),  # type: ignore[arg-type]
                        node_count=data["node_count"],
                        edge_count=data["edge_count"],
                        cache_path=graphml_path,
                        file_size_bytes=graphml_path.stat().st_size,
                        extraction_time_s=data.get("extraction_time_s", 0.0),
                        extracted_at=data["extracted_at"],
                    )
                )
            except Exception:
                continue
        return entries

    def load_region(self, region_id: str) -> RoadGraph:
        if region_id in self._memory_cache:
            self.active_region_id = region_id
            return self._memory_cache[region_id]

        graphml_path = self.cache_dir / f"region_{region_id}.graphml"
        if not graphml_path.exists():
            raise FileNotFoundError(f"Cached region {region_id} not found.")

        nx_graph = ox.load_graphml(filepath=graphml_path)
        road_graph = build_road_graph_from_networkx(nx_graph, network_type="drive")
        self._memory_cache[region_id] = road_graph
        self.active_region_id = region_id
        return road_graph

    def extract_or_load_region(
        self,
        min_lat: float,
        max_lat: float,
        min_lng: float,
        max_lng: float,
        force_refresh: bool = False,
    ) -> IndiaRegionEntry:
        """Extract a regional graph from India PBF (or reuse validated GraphML cache)."""
        region_id = self.region_key(min_lat, max_lat, min_lng, max_lng)
        lock = self._get_lock(region_id)

        with lock:
            graphml_path = self.cache_dir / f"region_{region_id}.graphml"
            meta_path = self.cache_dir / f"region_{region_id}.meta.json"

            if not force_refresh and graphml_path.exists() and meta_path.exists():
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                graph = self.load_region(region_id)
                return IndiaRegionEntry(
                    region_id=region_id,
                    bounds=tuple(meta["bounds"]),  # type: ignore[arg-type]
                    node_count=graph.node_count,
                    edge_count=graph.edge_count,
                    cache_path=graphml_path,
                    file_size_bytes=graphml_path.stat().st_size,
                    extraction_time_s=meta.get("extraction_time_s", 0.0),
                    extracted_at=meta["extracted_at"],
                    graph=graph,
                )

            t0 = time.perf_counter()
            nx_graph, road_graph = extract_region_from_pbf(
                pbf_path=self.pbf_path,
                min_lat=min_lat,
                max_lat=max_lat,
                min_lng=min_lng,
                max_lng=max_lng,
            )
            elapsed_s = round(time.perf_counter() - t0, 3)

            # Atomic GraphML write
            tmp_graphml = self.cache_dir / f"region_{region_id}.graphml.tmp"
            ox.save_graphml(nx_graph, filepath=tmp_graphml)
            os.replace(tmp_graphml, graphml_path)

            extracted_at = datetime.now(timezone.utc).isoformat()
            meta_payload = {
                "region_id": region_id,
                "bounds": [min_lat, max_lat, min_lng, max_lng],
                "node_count": road_graph.node_count,
                "edge_count": road_graph.edge_count,
                "extraction_time_s": elapsed_s,
                "extracted_at": extracted_at,
            }
            tmp_meta = self.cache_dir / f"region_{region_id}.meta.json.tmp"
            tmp_meta.write_text(json.dumps(meta_payload, indent=2), encoding="utf-8")
            os.replace(tmp_meta, meta_path)

            self._memory_cache[region_id] = road_graph
            self.active_region_id = region_id

            return IndiaRegionEntry(
                region_id=region_id,
                bounds=(min_lat, max_lat, min_lng, max_lng),
                node_count=road_graph.node_count,
                edge_count=road_graph.edge_count,
                cache_path=graphml_path,
                file_size_bytes=graphml_path.stat().st_size,
                extraction_time_s=elapsed_s,
                extracted_at=extracted_at,
                graph=road_graph,
            )

    def get_active_region_entry(self) -> Optional[IndiaRegionEntry]:
        if self.active_region_id is None:
            return None
        for entry in self.list_cached_regions():
            if entry.region_id == self.active_region_id:
                entry.graph = self.load_region(entry.region_id)
                return entry
        return None

    def find_covering_region(
        self,
        start_lat: float,
        start_lng: float,
        goal_lat: float,
        goal_lng: float,
    ) -> Optional[IndiaRegionEntry]:
        """Return active or cached region whose actual node bounds cover both endpoints."""
        candidates: List[IndiaRegionEntry] = []
        seen_ids = set()
        active = self.get_active_region_entry()
        if active is not None:
            candidates.append(active)
            seen_ids.add(active.region_id)
        for entry in self.list_cached_regions():
            if entry.region_id not in seen_ids:
                candidates.append(entry)
                seen_ids.add(entry.region_id)

        for entry in candidates:
            min_lat, max_lat, min_lng, max_lng = entry.bounds
            if not (
                min_lat <= start_lat <= max_lat
                and min_lng <= start_lng <= max_lng
                and min_lat <= goal_lat <= max_lat
                and min_lng <= goal_lng <= max_lng
            ):
                continue

            if entry.graph is None:
                entry.graph = self.load_region(entry.region_id)
            actual_bounds = compute_graph_bounds(entry.graph)
            if actual_bounds is None:
                continue
            a_min_lat, a_max_lat, a_min_lng, a_max_lng = actual_bounds
            if (
                a_min_lat <= start_lat <= a_max_lat
                and a_min_lng <= start_lng <= a_max_lng
                and a_min_lat <= goal_lat <= a_max_lat
                and a_min_lng <= goal_lng <= a_max_lng
            ):
                self.active_region_id = entry.region_id
                return entry
        return None

    def ensure_covering_region(
        self,
        start_lat: float,
        start_lng: float,
        goal_lat: float,
        goal_lng: float,
        buffer_km: float = 1.5,
        force_refresh: bool = False,
    ) -> IndiaRegionEntry:
        """Reuse a covering cached region or extract a new one covering both endpoints."""
        if not force_refresh:
            existing = self.find_covering_region(
                start_lat, start_lng, goal_lat, goal_lng
            )
            if existing is not None:
                return existing

        min_lat, max_lat, min_lng, max_lng = compute_covering_bbox(
            start_lat=start_lat,
            start_lng=start_lng,
            goal_lat=goal_lat,
            goal_lng=goal_lng,
            buffer_km=buffer_km,
        )
        return self.extract_or_load_region(
            min_lat=min_lat,
            max_lat=max_lat,
            min_lng=min_lng,
            max_lng=max_lng,
            force_refresh=force_refresh,
        )
