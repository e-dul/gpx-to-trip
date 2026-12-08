"""Shared builders of the ranking tests."""

from __future__ import annotations

from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.research import ResearchPlan, ResearchTopic
from gpx_to_trip.models.stops import PlannedStop, StopPlacement
from gpx_to_trip.ranking import (
    rank_candidates,
)


def _rank(places, quotas=None, priority=(), to_km=60.0, **kwargs):
    return rank_candidates(
        places,
        {"attraction": ["osm-attraction-1"], "natural": ["osm-natural-1"], "food": ["osm-food-1"]},
        day=1,
        from_km=0.0,
        to_km=to_km,
        quotas=quotas or {"research-sights": 3, "research-services": 2},
        budget="default",
        places_path="places/places-001.json",
        priority=priority,
        **kwargs,
    )


def _sights(ranking):
    return ranking.topic("research-sights")


def _day(stops=(), backups=None) -> DayPlan:
    return DayPlan(
        day=1, start_km=0.0, end_km=60.0, distance_km=60.0, stops=list(stops), backups=backups
    )


def _meal(at_km: float, place_ref: str | None = None, **extra) -> PlannedStop:
    return PlannedStop(
        name="Meal",
        kind="meal",
        duration_min=30.0,
        at_km=at_km,
        placement=StopPlacement(placed_by="effort", place_ref=place_ref) if place_ref else None,
        **extra,
    )


def _plan(*candidates, worker="research-sights") -> ResearchPlan:
    return ResearchPlan(
        day=1,
        from_km=0.0,
        to_km=60.0,
        topics=[
            ResearchTopic(
                name="sights",
                worker=worker,
                depth="deep",
                claims=["identity"],
                candidates=list(candidates),
            )
        ],
    )
