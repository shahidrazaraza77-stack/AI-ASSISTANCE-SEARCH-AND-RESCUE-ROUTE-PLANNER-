"""RoadGraph data structure, snapping, geometry reconstruction, and spatial buffers."""

from __future__ import annotations

import math
from collections import deque
from typing import Dict, Iterable, List, Optional, Set, Tuple

from pyproj import CRS, Transformer
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import transform as shapely_transform

from app.road_network.road_edge import RoadEdge
from app.road_network.road_node import RoadNode

EARTH_RADIUS_M = 6_371_000.0


def validate_lat_lng(latitude: float, longitude: float) -> None:
    """Raise ValueError if latitude/longitude are outside WGS84 bounds."""
    if not (-90.0 <= latitude <= 90.0):
        raise ValueError(f"Latitude {latitude} is out of range [-90, 90].")
    if not (-180.0 <= longitude <= 180.0):
        raise ValueError(f"Longitude {longitude} is out of range [-180, 180].")


def haversine_distance_m(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float,
) -> float:
    """Compute great-circle distance in metres between two WGS84 coordinates."""
    validate_lat_lng(lat1, lng1)
    validate_lat_lng(lat2, lng2)

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return EARTH_RADIUS_M * c


class RoadGraph:
    """Directed road-network graph container independent of pathfinding algorithms."""

    def __init__(
        self,
        nodes: Iterable[RoadNode] | None = None,
        edges: Iterable[RoadEdge] | None = None,
        network_type: str = "drive",
    ) -> None:
        self.nodes: Dict[int, RoadNode] = {}
        self.adjacency: Dict[int, List[RoadEdge]] = {}
        self.edges_by_id: Dict[str, RoadEdge] = {}
        self.network_type = network_type

        if nodes is not None:
            for node in nodes:
                self.add_node(node)
        if edges is not None:
            for edge in edges:
                self.add_edge(edge)

    def add_node(self, node: RoadNode) -> None:
        self.nodes[node.id] = node
        self.adjacency.setdefault(node.id, [])

    def add_edge(self, edge: RoadEdge) -> None:
        if edge.u not in self.nodes or edge.v not in self.nodes:
            raise ValueError(
                f"Edge {edge.edge_id} references missing node ({edge.u} -> {edge.v})."
            )
        if not edge.geometry:
            u_node = self.nodes[edge.u]
            v_node = self.nodes[edge.v]
            edge = RoadEdge(
                edge_id=edge.edge_id,
                u=edge.u,
                v=edge.v,
                length_m=edge.length_m,
                oneway=edge.oneway,
                highway=edge.highway,
                name=edge.name,
                geometry=[
                    (u_node.latitude, u_node.longitude),
                    (v_node.latitude, v_node.longitude),
                ],
            )
        self.adjacency[edge.u].append(edge)
        self.edges_by_id[edge.edge_id] = edge

    def neighbors(self, node_id: int) -> List[RoadEdge]:
        """Return outgoing directed RoadEdge objects from node_id."""
        return self.adjacency.get(node_id, [])

    @property
    def node_count(self) -> int:
        return len(self.nodes)

    @property
    def edge_count(self) -> int:
        return len(self.edges_by_id)


def find_nearest_node(
    graph: RoadGraph,
    latitude: float,
    longitude: float,
    max_snap_distance_m: float = 500.0,
) -> Tuple[int, float]:
    """Snap (latitude, longitude) to the nearest RoadNode within max_snap_distance_m.

    Raises:
        ValueError: If graph is empty, coordinates are invalid, or nearest node
            is farther than max_snap_distance_m.
    """
    validate_lat_lng(latitude, longitude)
    if max_snap_distance_m <= 0.0:
        raise ValueError("max_snap_distance_m must be positive.")
    if graph.node_count == 0:
        raise ValueError("Cannot snap coordinates: road graph is empty.")

    best_node_id: Optional[int] = None
    best_dist = float("inf")

    for node_id, node in graph.nodes.items():
        dist = haversine_distance_m(latitude, longitude, node.latitude, node.longitude)
        if dist < best_dist:
            best_dist = dist
            best_node_id = node_id

    if best_node_id is None or best_dist > max_snap_distance_m:
        raise ValueError(
            f"Location ({latitude}, {longitude}) is {best_dist:.1f}m from nearest road node, "
            f"exceeding max_snap_distance_m={max_snap_distance_m:.1f}m."
        )

    return best_node_id, round(best_dist, 3)


def reconstruct_road_geometry(
    graph: RoadGraph,
    edge_ids: List[str],
) -> List[List[float]]:
    """Reconstruct continuous [lat, lng] polyline coordinates along ordered edge_ids."""
    coords: List[List[float]] = []
    for edge_id in edge_ids:
        edge = graph.edges_by_id.get(edge_id)
        if edge is None:
            continue
        for pt in edge.geometry:
            pair = [round(pt[0], 6), round(pt[1], 6)]
            if not coords or coords[-1] != pair:
                coords.append(pair)
    return coords


def create_metric_buffer(
    latitude: float,
    longitude: float,
    radius_m: float,
) -> Polygon:
    """Create a WGS84 Polygon representing a true metre-radius circle around (lat, lng).

    Uses a local Azimuthal Equidistant (aeqd) projection via PyProj so metre buffers
    are geometrically accurate rather than treating degrees as metres.
    """
    validate_lat_lng(latitude, longitude)
    if radius_m <= 0.0:
        raise ValueError(f"Buffer radius_m must be positive, got {radius_m}.")

    wgs84 = CRS.from_epsg(4326)
    local_aeqd = CRS.from_proj4(
        f"+proj=aeqd +lat_0={latitude} +lon_0={longitude} +datum=WGS84 +units=m +no_defs"
    )
    to_wgs84 = Transformer.from_crs(local_aeqd, wgs84, always_xy=True).transform
    metric_circle = Point(0.0, 0.0).buffer(radius_m)
    return shapely_transform(to_wgs84, metric_circle)


def _edge_linestring_wgs84(edge: RoadEdge) -> LineString:
    # Shapely uses (x=lng, y=lat)
    return LineString([(lng, lat) for lat, lng in edge.geometry])


def find_blocked_edge_ids(
    graph: RoadGraph,
    obstacles: Iterable[Tuple[float, float, float]],
) -> Set[str]:
    """Identify edge_ids intersecting any (lat, lng, radius_m) blocked obstacle buffer."""
    blocked: Set[str] = set()
    buffers = [create_metric_buffer(lat, lng, rad) for lat, lng, rad in obstacles]
    if not buffers:
        return blocked

    for edge_id, edge in graph.edges_by_id.items():
        line = _edge_linestring_wgs84(edge)
        if any(line.intersects(buf) for buf in buffers):
            blocked.add(edge_id)
    return blocked


def compute_edge_hazard_risks(
    graph: RoadGraph,
    hazards: Iterable[Tuple[float, float, float, float]],
) -> Dict[str, float]:
    """Map edge_id -> max intersecting hazard risk score from (lat, lng, radius_m, score)."""
    edge_risks: Dict[str, float] = {}
    hazard_buffers = [
        (create_metric_buffer(lat, lng, rad), float(score))
        for lat, lng, rad, score in hazards
    ]
    if not hazard_buffers:
        return edge_risks

    for edge_id, edge in graph.edges_by_id.items():
        line = _edge_linestring_wgs84(edge)
        for buf, score in hazard_buffers:
            if score < 0.0:
                raise ValueError(f"Hazard risk score must be non-negative, got {score}.")
            if line.intersects(buf):
                edge_risks[edge_id] = max(edge_risks.get(edge_id, 0.0), score)
    return edge_risks


def compute_graph_bounds(
    graph: RoadGraph,
) -> Optional[Tuple[float, float, float, float]]:
    """Compute actual (min_lat, max_lat, min_lng, max_lng) from graph nodes."""
    if graph.node_count == 0:
        return None
    lats = [n.latitude for n in graph.nodes.values()]
    lngs = [n.longitude for n in graph.nodes.values()]
    return (min(lats), max(lats), min(lngs), max(lngs))


def compute_covering_bbox(
    start_lat: float,
    start_lng: float,
    goal_lat: float,
    goal_lng: float,
    buffer_km: float = 1.5,
    max_span_deg: float = 0.25,
) -> Tuple[float, float, float, float]:
    """Compute a buffered WGS84 bbox covering both start and goal coordinates."""
    validate_lat_lng(start_lat, start_lng)
    validate_lat_lng(goal_lat, goal_lng)
    if buffer_km <= 0.0:
        raise ValueError("buffer_km must be positive.")

    mid_lat = (start_lat + goal_lat) / 2.0
    d_lat = buffer_km / 111.32
    cos_lat = max(0.1, math.cos(math.radians(mid_lat)))
    d_lng = buffer_km / (111.32 * cos_lat)

    min_lat = round(max(-90.0, min(start_lat, goal_lat) - d_lat), 5)
    max_lat = round(min(90.0, max(start_lat, goal_lat) + d_lat), 5)
    min_lng = round(max(-180.0, min(start_lng, goal_lng) - d_lng), 5)
    max_lng = round(min(180.0, max(start_lng, goal_lng) + d_lng), 5)

    if (max_lat - min_lat) > max_span_deg or (max_lng - min_lng) > max_span_deg:
        raise ValueError(
            f"Distance between start and destination plus {buffer_km:.1f} km buffer "
            f"exceeds the maximum regional span ({max_span_deg} deg). "
            "Select closer coordinates or use a smaller buffer."
        )
    return (min_lat, max_lat, min_lng, max_lng)


def has_directed_path(
    graph: RoadGraph,
    start_node_id: int,
    goal_node_id: int,
) -> bool:
    """Return True if goal_node_id is reachable from start_node_id via directed edges."""
    if start_node_id not in graph.nodes or goal_node_id not in graph.nodes:
        return False
    if start_node_id == goal_node_id:
        return True

    visited: Set[int] = {start_node_id}
    queue: deque[int] = deque([start_node_id])
    while queue:
        current = queue.popleft()
        for edge in graph.neighbors(current):
            if edge.v == goal_node_id:
                return True
            if edge.v not in visited:
                visited.add(edge.v)
                queue.append(edge.v)
    return False
