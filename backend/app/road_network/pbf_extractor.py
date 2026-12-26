"""Streaming two-pass OpenStreetMap PBF extractor using PyOsmium."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Set, Tuple

import networkx as nx
import osmium
from shapely.geometry import LineString

from app.road_network.graph_builder import build_road_graph_from_networkx
from app.road_network.graph_utils import RoadGraph, haversine_distance_m

DEFAULT_INDIA_PBF_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "raw" / "india-latest.osm.pbf"
)

DRIVABLE_HIGHWAYS: Set[str] = {
    "motorway",
    "motorway_link",
    "trunk",
    "trunk_link",
    "primary",
    "primary_link",
    "secondary",
    "secondary_link",
    "tertiary",
    "tertiary_link",
    "unclassified",
    "residential",
    "living_street",
    "service",
    "road",
}

_EXCLUDED_ACCESS = {"no", "private"}


class _StopScan(Exception):
    """Internal signal to stop Pass 2 once the nodes section ends."""


def _is_drivable_way(tags: Dict[str, str]) -> bool:
    highway = tags.get("highway", "").strip().lower()
    if highway not in DRIVABLE_HIGHWAYS:
        return False

    emergency = tags.get("emergency", "").strip().lower()
    if emergency == "yes":
        return True

    for key in ("motor_vehicle", "vehicle", "access"):
        val = tags.get(key, "").strip().lower()
        if val in _EXCLUDED_ACCESS:
            return False
    return True


def _parse_oneway(tags: Dict[str, str]) -> Tuple[bool, bool]:
    """Return (forward_allowed, backward_allowed) for an OSM way."""
    oneway = tags.get("oneway", "").strip().lower()
    junction = tags.get("junction", "").strip().lower()
    highway = tags.get("highway", "").strip().lower()

    if oneway in ("-1", "reverse"):
        return (False, True)
    if oneway in ("yes", "true", "1") or junction == "roundabout" or highway == "motorway":
        return (True, False)
    return (True, True)


class _Pass1BboxWayHandler(osmium.SimpleHandler):
    """Pass 1: Collect node IDs inside expanded bbox and keep crossing drivable ways."""

    def __init__(
        self,
        min_lat: float,
        max_lat: float,
        min_lng: float,
        max_lng: float,
    ) -> None:
        super().__init__()
        self.min_lat = min_lat
        self.max_lat = max_lat
        self.min_lng = min_lng
        self.max_lng = max_lng
        self.bbox_nodes: Set[int] = set()
        self.kept_ways: List[Tuple[int, List[int], Dict[str, str]]] = []

    def node(self, n: osmium.osm.Node) -> None:
        if not n.location.valid():
            return
        lat = n.location.lat
        lon = n.location.lon
        if self.min_lat <= lat <= self.max_lat and self.min_lng <= lon <= self.max_lng:
            self.bbox_nodes.add(n.id)

    def way(self, w: osmium.osm.Way) -> None:
        if len(w.nodes) < 2:
            return
        tags = {t.k: t.v for t in w.tags}
        if not _is_drivable_way(tags):
            return
        refs = [nr.ref for nr in w.nodes]
        if any(ref in self.bbox_nodes for ref in refs):
            self.kept_ways.append((w.id, refs, tags))


class _Pass2NodeCoordHandler(osmium.SimpleHandler):
    """Pass 2: Resolve exact (lat, lng) for all nodes referenced by kept ways."""

    def __init__(self, needed_nodes: Set[int]) -> None:
        super().__init__()
        self.needed_nodes = needed_nodes
        self.coords: Dict[int, Tuple[float, float]] = {}

    def node(self, n: osmium.osm.Node) -> None:
        if n.id in self.needed_nodes and n.location.valid():
            self.coords[n.id] = (n.location.lat, n.location.lon)
            if len(self.coords) == len(self.needed_nodes):
                raise _StopScan()

    def way(self, w: osmium.osm.Way) -> None:
        # In standard OSM PBF files, all nodes precede ways.
        raise _StopScan()


def build_nx_graph_from_extracted_ways(
    kept_ways: List[Tuple[int, List[int], Dict[str, str]]],
    node_coords: Dict[int, Tuple[float, float]],
) -> nx.MultiDiGraph:
    """Build a simplified, directed NetworkX MultiDiGraph from extracted OSM ways."""
    nx_g = nx.MultiDiGraph()
    nx_g.graph["crs"] = "EPSG:4326"

    # Identify intersection & endpoint nodes so intermediate shape points become LineString geometry
    ref_counts: Dict[int, int] = {}
    endpoint_nodes: Set[int] = set()
    for _, refs, _ in kept_ways:
        valid_refs = [r for r in refs if r in node_coords]
        if len(valid_refs) < 2:
            continue
        endpoint_nodes.add(valid_refs[0])
        endpoint_nodes.add(valid_refs[-1])
        for r in valid_refs:
            ref_counts[r] = ref_counts.get(r, 0) + 1

    graph_nodes: Set[int] = {
        nid
        for nid, cnt in ref_counts.items()
        if cnt >= 2 or nid in endpoint_nodes
    }

    for nid in graph_nodes:
        lat, lng = node_coords[nid]
        nx_g.add_node(nid, y=lat, x=lng)

    for way_id, refs, tags in kept_ways:
        valid_refs = [r for r in refs if r in node_coords]
        if len(valid_refs) < 2:
            continue

        fwd, bwd = _parse_oneway(tags)
        is_oneway = not (fwd and bwd)
        highway = tags.get("highway", "unclassified")
        name = tags.get("name")

        # Split way into segments between graph_nodes
        seg_start_idx = 0
        for idx in range(1, len(valid_refs)):
            if valid_refs[idx] in graph_nodes or idx == len(valid_refs) - 1:
                seg_refs = valid_refs[seg_start_idx : idx + 1]
                u = seg_refs[0]
                v = seg_refs[-1]
                if u != v and len(seg_refs) >= 2:
                    pts = [node_coords[r] for r in seg_refs]
                    length_m = sum(
                        haversine_distance_m(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
                        for i in range(len(pts) - 1)
                    )
                    if fwd:
                        geom_fwd = LineString([(lng, lat) for lat, lng in pts])
                        nx_g.add_edge(
                            u,
                            v,
                            osmid=way_id,
                            length=length_m,
                            oneway=is_oneway,
                            highway=highway,
                            name=name,
                            geometry=geom_fwd,
                        )
                    if bwd:
                        rev_pts = list(reversed(pts))
                        geom_bwd = LineString([(lng, lat) for lat, lng in rev_pts])
                        nx_g.add_edge(
                            v,
                            u,
                            osmid=way_id,
                            length=length_m,
                            oneway=is_oneway,
                            highway=highway,
                            name=name,
                            geometry=geom_bwd,
                        )
                seg_start_idx = idx

    return nx_g


def extract_region_from_pbf(
    pbf_path: Path | str,
    min_lat: float,
    max_lat: float,
    min_lng: float,
    max_lng: float,
    margin_deg: float = 0.015,
    max_bbox_deg: float = 0.25,
) -> Tuple[nx.MultiDiGraph, RoadGraph]:
    """Stream-extract a bounded drivable RoadGraph from an OSM PBF file in one pass."""
    path = Path(pbf_path)
    if not path.exists():
        raise FileNotFoundError(f"India PBF dataset not found at: {path}")

    if not (-90.0 <= min_lat < max_lat <= 90.0):
        raise ValueError(f"Invalid latitude bounds: ({min_lat}, {max_lat}).")
    if not (-180.0 <= min_lng < max_lng <= 180.0):
        raise ValueError(f"Invalid longitude bounds: ({min_lng}, {max_lng}).")
    if (max_lat - min_lat) > max_bbox_deg or (max_lng - min_lng) > max_bbox_deg:
        raise ValueError(
            f"Requested region exceeds max_bbox_deg={max_bbox_deg}. "
            "Extract a smaller regional bounding box."
        )

    b_min_lat = max(-90.0, min_lat - margin_deg)
    b_max_lat = min(90.0, max_lat + margin_deg)
    b_min_lng = max(-180.0, min_lng - margin_deg)
    b_max_lng = min(180.0, max_lng + margin_deg)

    # Generous pre-filter around node[0] so long crossing ways are still inspected
    pre_pad = 0.08
    p_min_lat = max(-90.0, b_min_lat - pre_pad)
    p_max_lat = min(90.0, b_max_lat + pre_pad)
    p_min_lng = max(-180.0, b_min_lng - pre_pad)
    p_max_lng = min(180.0, b_max_lng + pre_pad)

    kept_ways: List[Tuple[int, List[int], Dict[str, str]]] = []
    node_coords: Dict[int, Tuple[float, float]] = {}

    fp = (
        osmium.FileProcessor(str(path))
        .with_locations()
        .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
        .with_filter(osmium.filter.KeyFilter("highway"))
    )

    for w in fp:
        if len(w.nodes) < 2:
            continue
        loc0 = w.nodes[0].location
        if not loc0.valid():
            continue
        if not (p_min_lat <= loc0.lat <= p_max_lat and p_min_lng <= loc0.lon <= p_max_lng):
            continue

        # Exact check: at least one node inside buffered regional bbox
        in_region = False
        for nr in w.nodes:
            loc = nr.location
            if loc.valid() and (
                b_min_lat <= loc.lat <= b_max_lat
                and b_min_lng <= loc.lon <= b_max_lng
            ):
                in_region = True
                break
        if not in_region:
            continue

        tags = {t.k: t.v for t in w.tags}
        if not _is_drivable_way(tags):
            continue

        refs: List[int] = []
        for nr in w.nodes:
            if nr.location.valid():
                refs.append(nr.ref)
                node_coords[nr.ref] = (nr.location.lat, nr.location.lon)
        if len(refs) >= 2:
            kept_ways.append((w.id, refs, tags))

    if not kept_ways:
        return nx.MultiDiGraph(), RoadGraph()

    nx_graph = build_nx_graph_from_extracted_ways(kept_ways, node_coords)
    road_graph = build_road_graph_from_networkx(nx_graph, network_type="drive")
    return nx_graph, road_graph
