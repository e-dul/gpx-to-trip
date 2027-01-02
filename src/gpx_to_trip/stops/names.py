"""The name a stop is shown by, in the chat's day view and the report, and named back by (D-16, D-83).

A place is called by its name with what it is («Złota Perła (restaurant)»),
unless the name says it already. A position with no name of its own is
called by what it is for and its town, else its km («Sightseeing in
Olkusz», «Break at km 72.2»), never by the rider's line, whose text holds the
minutes and the rider's notes (RP-6). An area stop adds its stretch.

The day view words a row with :func:`shown_name`; ``save-plan``'s checklist
check accepts the same name for a stop (:func:`planned_stop_name`), since a
planner names a stop as it showed it to the rider.

Pure: a stop and its request's lines come in as values.
"""

from __future__ import annotations

from collections.abc import Mapping

from gpx_to_trip.constants.stops import STOP_LINE_FIELDS
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stops import PlannedStop, candidate_id
from gpx_to_trip.utils.text import fold

# A position stop is called by what it is for and where: its settlement says
# where and not what (run 20261207T162340Z's table held "Świdnica" twice, a
# meal and a walk), and the rider's line says both with the minutes in it
# («Meal in 40 min meal in Świdnica old town after the church», RP-6).
_POSITION_PURPOSE = {
    "meal": "Meal",
    "food": "Food",
    "rest": "Break",
    "water": "Water",
    "resupply": "Shopping",
    "attraction": "Sightseeing",
    "other": "Stop",
}

# What a place is, by the tag value its category matched on
# (``constants.places.CATEGORIES``); another value is written as its words,
# and a ``yes`` as its key's (``historic=yes``, «historic place»).
_PLACE_KIND = {
    "fast_food": "fast-food place",
    "cafe": "café",
    "convenience": "convenience shop",
    "marketplace": "market",
}


def _tag_words(what: str | None) -> str:
    """The first identifying tag's value as words: ``fast_food`` «fast food»."""
    return (what or "").split(",")[0].partition("=")[2].strip().replace("_", " ")


def place_kind(what: str | None) -> str | None:
    """What a place is in words, from its ``what`` (D-88): «convenience shop», never its tags."""
    key, _, value = (what or "").split(",")[0].partition("=")
    key, value = key.strip(), value.strip()
    if not value:
        return None
    if value == "yes":
        return f"{key.replace('_', ' ')} place"
    return _PLACE_KIND.get(value, value.replace("_", " "))


def both_names(name: str, called: str | None) -> str:
    """The rider's word and the map's name after it: «Fort remains (Relikty …)» (D-83).

    Once where there is no word, no map name, or the two are the same.
    """
    if not called or fold(called) == fold(name or ""):
        return name or called or ""
    return f"{called} ({name})" if name else called


def shown_name(
    name: str,
    *,
    kind: str,
    position: bool,
    settlement: str | None,
    at_km: float | None,
    what: str | None,
    area_km: tuple[float, float] | None = None,
    called: str | None = None,
) -> str:
    """A stop's name as a row shows it, from the values the row holds.

    Where the rider's word stands before the map's name, what the place is
    is left out: the word says it.
    """
    if position:
        purpose = _POSITION_PURPOSE.get(kind, "Stop")
        if settlement:
            name = f"{purpose} in {settlement}"
        elif at_km is not None:
            name = f"{purpose} at km {at_km:.1f}"
    # What the place is, unless the name says it already: an unnamed place is
    # named by its tag's words («Fast food (unnamed, OSM …)»).
    both = name if position else both_names(name, called)
    words = place_kind(what) if both == name else None
    name = both
    said = {words, _tag_words(what)} if words else set()
    if words and not position and not any(w and w.lower() in name.lower() for w in said):
        name = f"{name} ({words})"
    if area_km is not None:
        name = f"{name} (area, km {area_km[0]:.1f}–{area_km[1]:.1f})"
    return name


def stop_town(stop: PlannedStop, lines: Mapping[str, str]) -> str | None:
    """The town a position stop is called by, with what it is for; None where its name says it.

    A position the rider's line placed in a town is called by the town
    (``town``, D-83): «Meal in Millbrook». One the reading named by its
    subject is called by that name as it stands («Window Rock»), never as a
    town. A plan saved before ``town`` was recorded named a town position
    by its name or by the rider's line verbatim: it is in a town where
    that name, or a settlement the line names, is one of the stop's
    settlements. None for a stop that is no position, and for one in no named
    town: a renderer calls it by its name, else its km. ``lines`` maps a
    line's ``candidate_id`` to its text.
    """
    if stop.resolution != "position":
        return None
    if stop.town is not None:
        return stop.town
    settlements = stop.settlements or ()
    line = lines.get(stop.candidate_id or "")
    if line is None or stop.name != line:
        return stop.name if stop.name in settlements else None
    return next((s for s in settlements if s in line), None)


def unnamed_position(stop: PlannedStop, town: str | None, lines: Mapping[str, str]) -> bool:
    """A position with no name of its own: in a town, or named by the rider's whole line."""
    if stop.resolution != "position":
        return False
    return town is not None or stop.name == lines.get(stop.candidate_id or "")


def line_texts(request: TripRequest) -> dict[str, str]:
    """Each stop line's text by the ``candidate_id`` a stop answering it holds (D-55)."""
    return {
        candidate_id(field, line): line
        for field in STOP_LINE_FIELDS
        for line in getattr(request, field)
    }


def planned_stop_name(stop: PlannedStop, lines: Mapping[str, str]) -> str:
    """The name the day view and the report show ``stop`` by, as the plan holds it."""
    town = stop_town(stop, lines)
    span = stop.span
    return shown_name(
        stop.name,
        kind=stop.kind,
        position=unnamed_position(stop, town, lines),
        settlement=town,
        at_km=stop.at_km,
        what=stop.what,
        area_km=None if span is None else (span.from_km, span.to_km),
        called=stop.called,
    )
