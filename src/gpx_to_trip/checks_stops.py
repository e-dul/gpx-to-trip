"""The checks on a plan's stops against what the placement step recorded.

``check_derived_stops_report_their_search`` warns, since a plan built without a
discovery pass is legitimate; ``check_area_stops_name_their_density`` fails,
because an area stop *is* its measured density.
``check_stop_hours_allow_the_arrival`` reads the placement the step recorded
(D-40), not the run's places, and reports how many stops had hours it could
read, since an unmapped value is unknown, never open.
``check_stops_avoid_declined_places`` fails a stop holding a place the request
declines (D-67). No check reads a stop's ``at_km`` against the place it claims:
that arithmetic is the placement step's alone.
"""

from __future__ import annotations

from typing import Any

from gpx_to_trip.models.plan import Plan
from gpx_to_trip.types.check_result import CheckResult


def check_derived_stops_report_their_search(plan: Plan) -> CheckResult:
    """A stop still placed by the rule has to say what was looked for there.

    "Nothing has been looked up here" stops being true the moment a run
    searches the route, and a stop that keeps saying it warns a rider off a
    place that was found four hundred metres along the road. A warning rather
    than a failure: a plan built without a discovery pass is legitimate, and
    this check cannot tell one from a plan that had the places and ignored
    them. What it can do is make the silence visible.
    """
    silent = [
        {"day": day.day, "stop": stop.name, "at_km": stop.at_km}
        for day in plan.days
        for stop in day.stops
        if stop.derived and stop.search is None
    ]
    if not silent:
        return CheckResult(
            "derived_stops_report_their_search",
            "pass",
            "Every rule-placed stop either took a discovered place or records what was "
            "searched for and not found.",
        )
    return CheckResult(
        "derived_stops_report_their_search",
        "warn",
        f"{len(silent)} rule-placed stops record no search. If this run searched the "
        "route, each of them claims nothing is known where something may be.",
        {"stops": silent},
    )


def check_area_stops_name_their_density(plan: Plan) -> CheckResult:
    """An area stop is its measured density; without the figures it is prose.

    A failure rather than a warning, because the rule that places an area
    requires the density measured and reported: an hour among "lots of sights"
    is a figure a rider cannot weigh against a named visit. The provenance is
    required for the same reason a claim needs a source -- a count with no
    origin cannot be checked against the artifact that produced it.
    """
    faults: list[dict[str, Any]] = []
    for day in plan.days:
        for stop in day.stops:
            span = stop.span
            if span is None:
                continue
            missing = []
            if span.count <= 0:
                missing.append("count")
            # A span of no length reports no density, so the figure is absent
            # rather than zero; either way the area states no measurement.
            if span.per_km is None:
                missing.append("per_km")
            if not span.source_ids:
                missing.append("source_ids")
            if span.to_km <= span.from_km:
                missing.append("span")
            if missing:
                faults.append({"day": day.day, "stop": stop.name, "missing": missing})
    if not faults:
        return CheckResult(
            "area_stops_name_their_density",
            "pass",
            "Every area stop carries a measured count over a stated span, with its source.",
        )
    return CheckResult(
        "area_stops_name_their_density",
        "fail",
        f"{len(faults)} area stops do not state the density they rest on.",
        {"stops": faults},
    )


def check_stop_hours_allow_the_arrival(plan: Plan) -> CheckResult:
    """No stop names a place the run's own data says is shut when the rider arrives.

    Read off each stop's recorded placement (D-40), never recomputed: this
    module reads models and not the run's places, and a second reading could
    disagree with the one the choice was made on.

    A warning, not a failure. ``opening_hours`` is crowd-sourced and the run
    holds it as a lead -- a run on route 1 met a mapped ``Apr-Oct`` that was
    wrong about November -- so a plan contradicting it is a thing to settle and
    not a defect established. What would be a defect is the run holding the
    contradiction and saying nothing, which is what this removes.

    A stop whose hours are unmapped, unreadable, or read without a date is
    **unknown** and passes. That is the normal case for most of what a route
    offers, and treating it as either open or shut would be the invention the
    whole chain is built to avoid (D-04).
    """
    shut: list[dict[str, Any]] = []
    unknown = 0
    read = 0
    for day in plan.days:
        for stop in day.stops:
            hours = stop.placement.hours if stop.placement else None
            if hours is None or hours.reading == "unknown":
                unknown += 1
                continue
            read += 1
            if hours.reading == "shut":
                shut.append(
                    {
                        "day": day.day,
                        "stop": stop.name,
                        "at_km": stop.at_km,
                        "opening_hours": hours.opening_hours,
                        "checked_at": hours.checked_at,
                        "reason": hours.reason,
                    }
                )
    if not shut:
        return CheckResult(
            "stop_hours_allow_the_arrival",
            "pass",
            (
                f"No stop names a place the run's own mapped hours say is shut when the "
                f"rider arrives. {read} stop(s) had hours that could be read at their "
                f"arrival and {unknown} did not, which is unknown rather than open."
            ),
            {"read": read, "unknown": unknown},
        )
    return CheckResult(
        "stop_hours_allow_the_arrival",
        "warn",
        (
            f"{len(shut)} stop(s) name a place whose own mapped hours say it is shut when "
            "the rider arrives. The value is crowd-sourced and may be wrong, so this is a "
            "lead to settle -- by verifying the hours or by taking another stop -- rather "
            "than an established closure."
        ),
        {"stops": shut, "read": read, "unknown": unknown},
    )


def check_stops_avoid_declined_places(plan: Plan) -> CheckResult:
    """No stop holds a place the plan's own request declines.

    Placement never takes a declined place and ``resolve-stops`` refuses a line
    naming one, so a stop holding one came in by a settle or by hand. A failure:
    the rider said no to the place, and a plan that stops there anyway is not
    the plan they asked for (D-67). Read off each stop's
    recorded ``place_ref``; a stop with none names no place and passes.
    """
    declined = set(plan.request.preferences.declined_places)
    held = [
        {"day": day.day, "stop": stop.name, "at_km": stop.at_km, "place_ref": ref}
        for day in plan.days
        for stop in day.stops
        if (ref := stop.placement.place_ref if stop.placement else None) in declined
    ]
    if not held:
        return CheckResult(
            "stops_avoid_declined_places",
            "pass",
            f"No stop holds one of the {len(declined)} place(s) the request declines.",
            {"declined": len(declined)},
        )
    return CheckResult(
        "stops_avoid_declined_places",
        "fail",
        (
            f"{len(held)} stop(s) hold a place the request declines: "
            + ", ".join(f"{h['stop']} (km {h['at_km']})" for h in held)
            + ". Settle the break elsewhere, or record the rider taking the decline back "
            "in a new request version."
        ),
        {"stops": held},
    )
