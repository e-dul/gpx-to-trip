"""A plan as save-plan writes one, and the report content built from it."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from gpx_to_trip.models.plan import Plan
from gpx_to_trip.report.content import report_content
from gpx_to_trip.types.report import Metadata, ReportContent

METADATA = Metadata("run", 1, "plans/plan-v1.json", ())


def content(
    plan: Plan | None = None, discovery: Mapping[str, Any] | None = None, **kw: Any
) -> ReportContent:
    """Version 1 of a report on ``plan``, with no run behind it beyond what is passed."""
    return report_content(1, kw.pop("metadata", METADATA), plan, discovery=discovery, **kw)


def written_plan() -> Plan:
    """A day as save-plan writes one: its schedule, a stop each side of the riding."""
    schedule = {
        "start_time": "09:00",
        "riding_start_time": "09:30",
        "riding_time_h": 3.5,
        "stop_time_h": 0.75,
        "buffer_h": 1 / 6,
        "end_arrival": "14:45",
        "finish_time": "14:55",
        "day_end_time": "16:30",
        "assumptions": {
            "off_ride": {
                "before_ride_minutes": 30,
                "after_ride_minutes": 40,
                "ride_from_km": 0.0,
                "ride_to_km": 64.7,
                "tolerance_km": 0.1,
            }
        },
        "daylight": {
            "known": True,
            "sunrise": "07:27",
            "sunset": "15:53",
            "civil_dusk": "16:31",
        },
    }
    return Plan.model_validate(
        {
            "title": "Example Town to Example Lake",
            "request": {
                "title": "t",
                "track": "t.gpx",
                "default_start_time": "09:00:00",
                "limits": {"max_distance_km": 80, "max_finish_time": "16:40:00"},
            },
            "pacing": {"speed": {"avg_speed_kmh": 19.0}, "sources": {"avg_speed_kmh": "request"}},
            "days": [
                {
                    "day": 1,
                    "date": "2026-11-28",
                    "start_km": 0.0,
                    "end_km": 64.7,
                    "distance_km": 64.7,
                    "ascent_m": 838,
                    "schedule": schedule,
                    "boundary_reason": "The route ends in Example Town.",
                    "assumptions": ["The average includes the climbs."],
                    "uncertainties": ["Whether the café opens on 28 November."],
                    "stops": [
                        {
                            "name": "Example Town walk",
                            "at_km": 0.0,
                            "arrival": "09:00",
                            "minutes": 30,
                            "minutes_origin": "rider",
                        },
                        {
                            "name": "Example | Castle",
                            "at_km": 19.6,
                            "arrival": "10:46",
                            "minutes": 25,
                            "minutes_origin": "source",
                            "detour_min": 0.3,
                            "source_ids": ["castle-official"],
                        },
                        {
                            "name": "Rest stop",
                            "at_km": 40.0,
                            "arrival": "12:30",
                            "minutes": 20,
                            "minutes_origin": "effort",
                            "derived": True,
                        },
                        {
                            "name": "Example Lake meal",
                            "at_km": 64.7,
                            "arrival": "14:45",
                            "minutes": 40,
                            "minutes_origin": "rider",
                        },
                    ],
                }
            ],
            "sources": [
                {
                    "id": "castle-official",
                    "title": "Example Castle - visiting",
                    "publisher": "example.org",
                    "url": "https://example.org/castle",
                    "retrieved_at": "2026-11-23T10:00:00Z",
                    "tier": "official",
                },
            ],
            "assumptions": ["Time zone Europe/Warsaw."],
            "verification_tasks": ["Check the forecast for Saturday 28 November 2026."],
        }
    )
