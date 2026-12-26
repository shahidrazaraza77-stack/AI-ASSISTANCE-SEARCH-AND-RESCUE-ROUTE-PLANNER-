"""Automatic dynamic rerouting and alert notification service (Phase 16)."""

from __future__ import annotations

from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.algorithms.cost_model import RouteStrategy
from app.algorithms.road_astar import road_astar_search
from app.algorithms.road_cost_model import build_road_routing_config
from app.models.disaster import AlertRecord
from app.models.resources import Mission, RescueTeam, RouteRecord
from app.road_network.graph_utils import RoadGraph, find_nearest_node
from app.services.road_risk_service import get_active_road_risk_overlay


def monitor_active_missions_and_reroute(
    db: Session,
    road_graph: Optional[RoadGraph] = None,
) -> Dict[str, object]:
    """Check active missions' latest road routes against current RoadRisk overlay."""
    active_missions = list(
        db.scalars(select(Mission).where(Mission.status == "Active")).all()
    )
    blocked_ids, edge_risks, edge_explanations = get_active_road_risk_overlay(db)

    checked = 0
    rerouted_count = 0
    alerts_created = 0
    details: List[str] = []

    if road_graph is None or road_graph.edge_count == 0:
        return {
            "missions_checked": len(active_missions),
            "rerouted_missions": 0,
            "alerts_created": 0,
            "details": ["No active RoadGraph loaded for mission road-risk evaluation."],
        }

    for mission in active_missions:
        checked += 1
        latest_route = db.scalar(
            select(RouteRecord)
            .where(
                RouteRecord.mission_id == mission.id,
                RouteRecord.routing_engine.in_(["road_network", "india_pbf"]),
            )
            .order_by(RouteRecord.id.desc())
        )
        if latest_route is None or not mission.rescue_team_id:
            continue

        team = db.get(RescueTeam, mission.rescue_team_id)
        if team is None:
            continue

        # Check if mission destination or route intersects any blocked/risky edge
        # Since RouteRecord stores geometry, check if any edge along a fresh route differs or is blocked
        try:
            start_id, _ = find_nearest_node(road_graph, team.latitude, team.longitude, 1000.0)
            goal_id, _ = find_nearest_node(
                road_graph,
                mission.destination_latitude,
                mission.destination_longitude,
                1000.0,
            )
        except ValueError:
            continue

        cfg = build_road_routing_config(
            strategy=RouteStrategy.BALANCED,
            blocked_edge_ids=blocked_ids,
            edge_risk_scores=edge_risks,
        )
        new_res = road_astar_search(road_graph, start_id, goal_id, cfg)

        if not new_res.success:
            db.add(
                AlertRecord(
                    mission_id=mission.id,
                    rescue_team_id=team.id,
                    alert_type="route_blocked",
                    severity="Critical",
                    title=f"Mission #{mission.id} Route Blocked",
                    message=(
                        f"Active mission '{mission.name}' has no traversable road path "
                        "under current confirmed closures."
                    ),
                )
            )
            alerts_created += 1
            details.append(f"Mission #{mission.id}: unreachable under current closures.")
            continue

        cost_delta = abs(new_res.total_cost - latest_route.total_cost)
        if cost_delta > 1.0 or new_res.geometry != (latest_route.geometry or latest_route.path):
            db.add(
                RouteRecord(
                    mission_id=mission.id,
                    routing_engine=latest_route.routing_engine,
                    algorithm="road_astar",
                    strategy="balanced",
                    movement_mode="directed_road",
                    start_coordinates=[team.latitude, team.longitude],
                    goal_coordinates=[
                        mission.destination_latitude,
                        mission.destination_longitude,
                    ],
                    original_start=[team.latitude, team.longitude],
                    original_goal=[
                        mission.destination_latitude,
                        mission.destination_longitude,
                    ],
                    path=new_res.geometry,
                    geometry=new_res.geometry,
                    distance_m=new_res.distance_m,
                    movement_cost=new_res.distance_m,
                    risk_cost=new_res.risk_cost,
                    total_risk_score=new_res.total_risk_score,
                    total_cost=new_res.total_cost,
                    path_length=len(new_res.edge_ids),
                    explored_nodes=new_res.explored_nodes,
                    expanded_nodes=new_res.expanded_nodes,
                    execution_time_ms=new_res.execution_time_ms,
                )
            )
            reasons = [
                edge_explanations[eid]
                for eid in new_res.edge_ids
                if eid in edge_explanations
            ][:3]
            db.add(
                AlertRecord(
                    mission_id=mission.id,
                    rescue_team_id=team.id,
                    alert_type="auto_reroute",
                    severity="High",
                    title=f"Mission #{mission.id} Automatically Rerouted",
                    message=(
                        f"Route updated for {team.name}: {new_res.distance_m:.1f}m, "
                        f"total_cost={new_res.total_cost:.1f}. "
                        + (f"Factors: {'; '.join(reasons)}" if reasons else "")
                    ),
                )
            )
            rerouted_count += 1
            alerts_created += 1
            details.append(
                f"Mission #{mission.id}: rerouted (old cost={latest_route.total_cost:.1f} -> new={new_res.total_cost:.1f})."
            )

    db.commit()
    return {
        "missions_checked": checked,
        "rerouted_missions": rerouted_count,
        "alerts_created": alerts_created,
        "details": details,
    }
