"""§6: the selected variant again, with the adjustments applied (D-60).

Recomputed from the variant's own split rather than edited, so the whole set of
adjustments is applied each time and nothing stacks. A move or a settle stays
inside its day and within A-18's riding minutes either side of the break's
mark (``_window_issue``); the services an adjustment took a break away from are
reported (``_adjustments_removed``, D-89).
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from typing import Any

from gpx_to_trip.constants.pacing import AREA_STRETCH_H
from gpx_to_trip.day.split import day_ends
from gpx_to_trip.legs import riding_h_at_km
from gpx_to_trip.models.plan import DayPlan
from gpx_to_trip.models.request import TripRequest
from gpx_to_trip.models.stages import BreakAdjustment, StageVariant
from gpx_to_trip.models.stop_candidates import StopCandidate
from gpx_to_trip.route_table import overnight_areas
from gpx_to_trip.stage.proposal import build_day, build_variant
from gpx_to_trip.stage.readings import route_windows
from gpx_to_trip.stops.backups import only_service_removed
from gpx_to_trip.types.pacing import TripPacing
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.result import Issue
from gpx_to_trip.types.route import Span, ViewBin
from gpx_to_trip.types.stops import StopContext


def adjust_variant(
    view: Sequence[ViewBin],
    variant: StageVariant,
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    context: StopContext,
    adjustments: Sequence[BreakAdjustment],
) -> tuple[StageVariant | None, list[Issue]]:
    """The selected variant again, with §6's adjustments applied (D-60).

    Recomputed from the variant's own split rather than edited, so the whole set
    of adjustments is applied each time and nothing stacks. Neither adjustment
    changes a day's time: a decline places the break without the place, a
    settle gives the break the chosen place at its own minutes. A visit asking
    for more than its break is reported, ``visit_exceeds_break``, for the rider
    to decide -- added time is a request line, not an adjustment (D-38).

    None with the errors where an adjustment names a day, a break or a place
    the variant and the pass do not hold: the set is applied whole or not at all.
    """
    split, by_day, issues = _checked(view, variant, pacing, context, adjustments)
    if any(issue.severity == "error" for issue in issues):
        return None, issues

    adjusted = build_variant(
        view,
        day_ends(view, overnight_areas(view, context.discovered.places)),
        split,
        request,
        pacing,
        candidates,
        context,
        AREA_STRETCH_H if variant.area_based else None,
        route_windows(view, context.discovered),
        by_day,
    )
    issues += _adjustments_removed(variant, adjusted, by_day, context.discovered)
    return adjusted, issues + _detours_past_breaks(adjusted.days)


def adjust_day(
    view: Sequence[ViewBin],
    variant: StageVariant,
    request: TripRequest,
    pacing: TripPacing,
    candidates: Sequence[StopCandidate],
    context: StopContext,
    adjustments: Sequence[BreakAdjustment],
    day: int,
) -> tuple[DayPlan | None, list[Issue]]:
    """Day ``day`` of ``adjust_variant``'s variant, the other days not built.

    The whole set of adjustments is checked as ``adjust_variant`` checks it,
    and refused alike; only the day is built, with its own adjustments, which
    is the day ``adjust_variant`` builds (``build_day``). For ``fit-stops``,
    which prices a draft by its day built once per prefix.
    """
    split, by_day, issues = _checked(view, variant, pacing, context, adjustments)
    if any(issue.severity == "error" for issue in issues):
        return None, issues
    built, _, _ = build_day(
        view,
        day_ends(view, overnight_areas(view, context.discovered.places)),
        split,
        day,
        request,
        pacing,
        candidates,
        context,
        AREA_STRETCH_H if variant.area_based else None,
        route_windows(view, context.discovered),
        by_day.get(day, ()),
    )
    issues += _adjustments_removed(
        variant,
        variant.model_copy(update={"days": [built]}),
        {day: by_day[day]} if day in by_day else {},
        context.discovered,
    )
    return built, issues + _detours_past_breaks([built])


def _checked(
    view: Sequence[ViewBin],
    variant: StageVariant,
    pacing: TripPacing,
    context: StopContext,
    adjustments: Sequence[BreakAdjustment],
) -> tuple[tuple[int, ...], dict[int, list[BreakAdjustment]], list[Issue]]:
    """The variant's split, the adjustments by day, and what checking the whole set found."""
    issues: list[Issue] = []
    places = context.discovered.by_reference()
    # A day's end_km is the bin's own end, rounded as DayPlan records it.
    index_at = {round(b.to_km, 3): i for i, b in enumerate(view)}
    split = tuple(index_at[round(day.end_km, 3)] for day in variant.days[:-1])
    bounds = [-1, *split, len(view) - 1]
    spans = {
        number: Span(tuple(view[a + 1 : b + 1]))
        for number, (a, b) in enumerate(itertools.pairwise(bounds), start=1)
    }
    located: dict[str, tuple[int, dict[str, Any]]] = {
        str(stop.get("break_id")): (day.day, stop)
        for day in variant.days
        for stop in (day.schedule or {}).get("stops") or []
    }
    by_day: dict[int, list[BreakAdjustment]] = {}
    for adjustment in adjustments:
        where = {"break_id": adjustment.break_id}
        if adjustment.break_id not in located:
            issues.append(
                Issue(
                    code="break_not_found",
                    severity="error",
                    message=(
                        f"{variant.variant_id} has no break {adjustment.break_id!r}. A break is "
                        "named by the break_id its day's schedule.stops carries; one that is "
                        "gone was absorbed or re-placed by a later proposal, so the adjustment "
                        "is about a break this variant does not have."
                    ),
                    detail={**where, "breaks": sorted(located)},
                )
            )
            continue
        number, rule_stop = located[adjustment.break_id]
        by_day.setdefault(number, []).append(adjustment)
        if adjustment.action == "move":
            issue = _window_issue(
                adjustment, float(adjustment.at_km or 0.0), number, rule_stop, spans, pacing
            )
            if issue is not None:
                issues.append(issue)
            continue
        if (adjustment.osm_type, adjustment.osm_id) not in places:
            issues.append(
                Issue(
                    code="adjusted_place_not_discovered",
                    severity="error",
                    message=(
                        f"{adjustment.osm_type}/{adjustment.osm_id} is not in the pass the "
                        "proposal was built from, so it has no position to place a break at."
                    ),
                    detail={**where, "osm_type": adjustment.osm_type, "osm_id": adjustment.osm_id},
                )
            )
            continue
        if adjustment.action == "settle":
            place = places[(adjustment.osm_type, adjustment.osm_id)]
            issue = _window_issue(adjustment, place.at_km, number, rule_stop, spans, pacing)
            if issue is not None:
                issues.append(issue)
                continue
        minutes = float(rule_stop.get("minutes") or 0.0)
        if (
            adjustment.action == "settle"
            and adjustment.minutes is not None
            and adjustment.minutes > minutes
        ):
            issues.append(
                Issue(
                    code="visit_exceeds_break",
                    severity="warning",
                    message=(
                        f"The place settled for break {adjustment.break_id} asks for "
                        f"{adjustment.minutes:.0f} minutes "
                        f"and the break holds {minutes:.0f}. The break takes it at its own "
                        f"minutes; the other {adjustment.minutes - minutes:.0f} are the "
                        "rider's to approve, as a request line with its minutes."
                    ),
                    detail={
                        **where,
                        "break_minutes": minutes,
                        "asked_minutes": adjustment.minutes,
                        "extra_minutes": adjustment.minutes - minutes,
                    },
                )
            )
    return split, by_day, issues


def _detours_past_breaks(days: Sequence[DayPlan]) -> list[Issue]:
    """Each settle whose detour is longer than its break, as the day's placement records it.

    The response is what the agent reads: a run on route 2 settled Dino 705 m
    off the track and nothing on the wire said so.
    """
    return [
        Issue(**found)
        for day in days
        for found in ((day.schedule or {}).get("placement") or {}).get("issues") or []
        if found.get("code") == "detour_exceeds_stop_time"
        and found.get("detail", {}).get("document") is None
    ]


def _adjustments_removed(
    before: StageVariant,
    after: StageVariant,
    by_day: Mapping[int, Sequence[BreakAdjustment]],
    discovered: Discovered,
) -> list[Issue]:
    """The services a day's moves and settles took its breaks off (D-89).

    Read against the selected variant's day, break by break: a moved or settled
    break that took a shop or food place before and none of that category
    after is what the adjustment took away, and ``only_service_removed`` says
    so where no stop takes it and it is the stretch's only one. A decline is
    the rider's or the agent's no to that place, not a removal. A run on route 2
    moved break 1 from Rabat (km 22.3), the only shop before the
    meal, to a pond shore, and nothing said so.
    """
    places = {f"{t}/{i}": p for (t, i), p in discovered.by_reference().items()}
    issues: list[Issue] = []
    for number, adjustments in by_day.items():
        old = next((d for d in before.days if d.day == number), None)
        new = next((d for d in after.days if d.day == number), None)
        if old is None or new is None:
            continue
        changed = {a.break_id: a for a in adjustments if a.action in ("move", "settle")}
        now = {s.break_id: s for s in new.stops if s.break_id}
        lost = []
        for stop in old.stops:
            adjustment = changed.get(stop.break_id)
            ref = stop.placement.place_ref if stop.placement else None
            if adjustment is None or ref not in places:
                continue
            moved = now.get(stop.break_id)
            taken = moved.placement.place_ref if moved and moved.placement else None
            if taken in places and places[taken].category == places[ref].category:
                continue  # one shop for another: nothing taken away
            lost.append((places[ref], _adjustment_words(adjustment)))
        issues += only_service_removed(new.stops, discovered, new.start_km, new.end_km, lost)
    return issues


def _adjustment_words(adjustment: BreakAdjustment) -> str:
    """A move or a settle, as the finding names the change."""
    if adjustment.action == "move":
        return f"break {adjustment.break_id} was moved to km {adjustment.at_km:g}"
    return f"break {adjustment.break_id} was settled on {adjustment.osm_type}/{adjustment.osm_id}"


def _window_issue(
    adjustment: BreakAdjustment,
    to_km: float,
    number: int,
    rule_stop: Mapping[str, Any],
    spans: Mapping[int, Span],
    pacing: TripPacing,
) -> Issue | None:
    """Why a ``move`` or a ``settle`` cannot be applied, or None where it can (D-60, D-65).

    The break goes to ``to_km`` -- the move's kilometre, the settled place's --
    which stays inside the day and within A-18's riding minutes either side of
    the break's mark, a meal's, an area's and a researched place's alike:
    further than that changes where the day's time goes, which is a request
    change, not an adjustment. A place further off is the rider's line with
    its minutes, after their yes.
    """
    action = adjustment.action
    where = {"break_id": adjustment.break_id}
    span = spans.get(number)
    mark = rule_stop.get("after_h")
    if span is None or not isinstance(mark, int | float):
        return Issue(
            code=f"{action}_unplaceable",
            severity="error",
            message="The break has no riding-time mark to move it from.",
            detail=where,
        )
    if not span.from_km <= to_km <= span.to_km:
        return Issue(
            code=f"{action}_outside_the_day",
            severity="error",
            message=(
                f"km {to_km:g} is outside day {number} (km {span.from_km:g}-"
                f"{span.to_km:g}); a break stays inside its day."
            ),
            detail={**where, "at_km": to_km},
        )
    legs = span.legs()
    leg_times = [pacing.speed.riding_time_h(leg.distance_km, leg.ascent_m) for leg in legs]
    reached = riding_h_at_km(to_km, legs, leg_times)
    if reached is None or abs(reached - float(mark)) > AREA_STRETCH_H + 1e-6:
        minutes = None if reached is None else round(abs(reached - float(mark)) * 60.0, 1)
        return Issue(
            code=f"{action}_beyond_stretch",
            severity="error",
            message=(
                f"km {to_km:g} is {minutes} riding minutes from the break's mark; a {action} "
                f"stays within {AREA_STRETCH_H * 60:.0f} (A-18). Further than that changes "
                "where the day's time goes, which is the rider's: a request line with its "
                "minutes, after their yes."
            ),
            detail={**where, "at_km": to_km, "minutes": minutes},
        )
    return None
