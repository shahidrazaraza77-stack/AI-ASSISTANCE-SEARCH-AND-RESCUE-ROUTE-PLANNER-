"""Convert NetworkX/OSMnx road graphs into the internal RoadGraph representation."""

from __future__ import annotations

from typing import List, Tuple

import networkx as nx

from app.road_network.road_edge import RoadEdge
from app.road_network.road_node import RoadNode
from app.road_network.graph_utils import RoadGraph, haversine_distance_m


def build_road_graph_from_networkx(
    nx_graph: nx.MultiDiGraph | nx.DiGraph,
    network_type: str = "drive",
) -> RoadGraph:
    """Convert an OSMnx/NetworkX directed graph into a RoadGraph instance."""
    graph = RoadGraph(network_type=network_type)

    for raw_id, data in nx_graph.nodes(data=True):
        node_id = int(raw_id)
        lat = float(data["y"])
        lng = float(data["x"])
        street_count = int(data["street_count"]) if "street_count" in data else None
        graph.add_node(
            RoadNode(
                id=node_id,
                latitude=lat,
                longitude=lng,
                street_count=street_count,
            )
        )

    is_multi = nx_graph.is_multigraph()
    edge_iter = (
        nx_graph.edges(keys=True, data=True)
        if is_multi
        else ((u, v, 0, data) for u, v, data in nx_graph.edges(data=True))
    )

    for u_raw, v_raw, key, data in edge_iter:
        u = int(u_raw)
        v = int(v_raw)
        u_node = graph.nodes[u]
        v_node = graph.nodes[v]

        if "length" in data and data["length"] is not None:
            length_m = float(data["length"])
        else:
            length_m = haversine_distance_m(
                u_node.latitude, u_node.longitude, v_node.latitude, v_node.longitude
            )

        geom_coords: List[Tuple[float, float]] = []
        if "geometry" in data and data["geometry"] is not None:
            # Shapely LineString stores (lng, lat); convert to (lat, lng)
            geom_coords = [(float(y), float(x)) for x, y in data["geometry"].coords]
        else:
            geom_coords = [
                (u_node.latitude, u_node.longitude),
                (v_node.latitude, v_node.longitude),
            ]

        highway_raw = data.get("highway", "unclassified")
        highway = (
            ",".join(str(x) for x in highway_raw)
            if isinstance(highway_raw, list)
            else str(highway_raw)
        )
        name_raw = data.get("name")
        name = (
            ", ".join(str(x) for x in name_raw)
            if isinstance(name_raw, list)
            else (str(name_raw) if name_raw is not None else None)
        )

        edge_id = f"{u}->{v}:{key}"
        graph.add_edge(
            RoadEdge(
                edge_id=edge_id,
                u=u,
                v=v,
                length_m=length_m,
                oneway=bool(data.get("oneway", False)),
                highway=highway,
                name=name,
                geometry=geom_coords,
            )
        )

    return graph
