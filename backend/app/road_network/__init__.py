"""OpenStreetMap road-network acquisition, caching, and spatial utilities."""

from app.road_network.downloader import download_osm_graph
from app.road_network.graph_builder import build_road_graph_from_networkx
from app.road_network.graph_manager import RoadGraphManager
from app.road_network.graph_utils import (
    RoadGraph,
    compute_edge_hazard_risks,
    create_metric_buffer,
    find_blocked_edge_ids,
    find_nearest_node,
    haversine_distance_m,
    reconstruct_road_geometry,
    validate_lat_lng,
)
from app.road_network.road_edge import RoadEdge
from app.road_network.road_node import RoadNode

__all__ = [
    "RoadEdge",
    "RoadGraph",
    "RoadGraphManager",
    "RoadNode",
    "build_road_graph_from_networkx",
    "compute_edge_hazard_risks",
    "create_metric_buffer",
    "download_osm_graph",
    "find_blocked_edge_ids",
    "find_nearest_node",
    "haversine_distance_m",
    "reconstruct_road_geometry",
    "validate_lat_lng",
]
