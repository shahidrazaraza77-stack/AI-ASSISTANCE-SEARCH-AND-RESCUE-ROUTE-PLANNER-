"""Heuristic multi-team and multi-victim rescue coordination service (Phase 17)."""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.algorithms.cost_model import RouteStrategy
from app.algorithms.road_astar import road_astar_search
from app.algorithms.road_cost_model import build_road_routing_config
from app.models.resources import RescueTeam, Victim
from app.road_network.graph_utils import (
    RoadGraph,
    find_nearest_node,
    haversine_distance_m,
)
from app.schemas.disaster import CoordinationAssignment, CoordinationResponse
from app.services.road_risk_service import get_active_road_risk_overlay

_PRIORITY_RANK = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}


def coordinate_multi_team_rescue(
    db: Session,
    road_graph: Optional[RoadGraph] = None,
    strategy: str = "balanced",
    include_busy: bool = False,
) -> CoordinationResponse:
    """Assign available RescueTeams to pending Victims using a priority-greedy heuristic."""
    team_stmt = select(RescueTeam)
    if not include_busy:
        team_stmt = team_stmt.where(RescueTeam.status == "Available")
    available_teams = list(db.scalars(team_stmt).all())

    pending_victims = list(
        db.scalars(select(Victim).where(Victim.status != "Rescued")).all()
    )
    pending_victims.sort(key=lambda v: _PRIORITY_RANK.get(v.priority, 99))

    blocked_ids, edge_risks, _ = get_active_road_risk_overlay(db)
    cfg = build_road_routing_config(
        strategy=RouteStrategy(strategy),
        blocked_edge_ids=blocked_ids,
        edge_risk_scores=edge_risks,
    )

    used_team_ids = set()
    assignments: List[CoordinationAssignment] = []
    unassigned_victims: List[int] = []

    for victim in pending_victims:
        best_team = None
        best_cost = float("inf")
        best_dist = 0.0
        best_risk = 0.0
        best_geom: List[List[float]] = []
        best_engine = "haversine_estimate"

        for team in available_teams:
            if team.id in used_team_ids:
                continue

            if road_graph is not None and road_graph.edge_count > 0:
                try:
                    s_id, _ = find_nearest_node(
                        road_graph, team.latitude, team.longitude, 1000.0
                    )
                    g_id, _ = find_nearest_node(
                        road_graph, victim.latitude, victim.longitude, 1000.0
                    )
                    res = road_astar_search(road_graph, s_id, g_id, cfg)
                    if res.success and res.total_cost < best_cost:
                        best_cost = res.total_cost
                        best_dist = res.distance_m
                        best_risk = res.risk_cost
                        best_geom = res.geometry
                        best_team = team
                        best_engine = "road_astar"
                        continue
                except ValueError:
                    pass

            # Fallback geodesic estimate if no road graph covers the pair
            est_dist = haversine_distance_m(
                team.latitude, team.longitude, victim.latitude, victim.longitude
            )
            if est_dist < best_cost:
                best_cost = round(est_dist, 2)
                best_dist = round(est_dist, 2)
                best_risk = 0.0
                best_geom = [
                    [team.latitude, team.longitude],
                    [victim.latitude, victim.longitude],
                ]
                best_team = team
                best_engine = "haversine_estimate"

        if best_team is not None:
            used_team_ids.add(best_team.id)
            assignments.append(
                CoordinationAssignment(
                    team_id=best_team.id,
                    team_name=best_team.name,
                    victim_id=victim.id,
                    victim_identifier=victim.identifier,
                    victim_priority=victim.priority,
                    routing_engine=best_engine,
                    distance_m=best_dist,
                    total_cost=best_cost,
                    risk_cost=best_risk,
                    geometry=best_geom,
                )
            )
        else:
            unassigned_victims.append(victim.id)

    unassigned_teams = [t.id for t in available_teams if t.id not in used_team_ids]

    return CoordinationResponse(
        assignments=assignments,
        unassigned_victim_ids=unassigned_victims,
        unassigned_team_ids=unassigned_teams,
        note=(
            "Priority-ordered greedy assignment heuristic (minimizes per-victim road cost). "
            "Does not guarantee globally optimal multi-team MILP assignment."
        ),
    )
