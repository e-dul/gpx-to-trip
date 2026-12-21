"""Each day's longest stretch with no shop and with no food, over the route (RP-5).

The backups between stops say what a stretch between two stops holds, and
miss what matters to a rider: a day's 56.5 km with no food was split across
stretches some of which had food just off them (single-day-alt, 2026-12-02).
The same rule discovery runs over the whole route (``survey.gaps``) is run
here per day, over the day's km, on the pass's own places: a place counts
as far off the route as discovery searched for it (food 1.2 km, shops
1.5 km), so the figure needs no distance of its own.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from gpx_to_trip.constants.places import CATEGORIES, DEFAULT_GAP_WARNING_KM
from gpx_to_trip.survey import longest_gap, stretch_gaps
from gpx_to_trip.types.report import ServiceGap

# The categories a day's gaps are read for: somewhere to buy food, somewhere to eat.
_GAP_CATEGORIES = ("supplies", "food")


def day_service_gaps(
    discovery: Mapping[str, Any] | None, from_km: float, to_km: float
) -> tuple[ServiceGap, ...] | None:
    """The day's longest stretch with no shop and with no food, between ``from_km`` and ``to_km``.

    A category the pass did not search, or whose query failed, is said so
    and measures nothing. None where the pass behind the plan was not found.
    """
    if discovery is None:
        return None
    warning = float(discovery.get("gap_warning_km") or DEFAULT_GAP_WARNING_KM)
    places = discovery.get("places") or []
    found = []
    for category in _GAP_CATEGORIES:
        entry = (discovery.get("categories") or {}).get(category) or {}
        status = entry.get("status")
        radius = entry.get("radius_m") or CATEGORIES[category].radius_m
        if status in ("not_searched", "failed") or not entry:
            found.append(ServiceGap(category, status or "not_searched", None, None, None, warning))
            continue
        at_km = [float(p["at_km"]) for p in places if p.get("category") == category]
        worst = longest_gap(stretch_gaps(at_km, from_km, to_km))
        found.append(
            ServiceGap(
                category,
                "searched",
                float(radius),
                None if worst is None else worst.from_km,
                None if worst is None else worst.to_km,
                warning,
            )
        )
    return tuple(found)
