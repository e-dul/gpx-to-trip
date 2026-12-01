"""Deterministic plan validation.

These checks confirm that a plan is consistent with its own recorded data and
constraints. They do not confirm that a plan agrees with reality: no check here
establishes that a route is rideable or that accommodation exists.

``validate_plan`` combines every check into a ``ValidationReport`` of ``pass``,
``warn`` or ``fail``. ``CheckResult`` keeps that vocabulary because a check
reports an outcome, which ``Issue``'s severities have no word for;
``to_issue()`` maps across for the response, ``report.issues()`` drops the
passing ones, and ``to_dict()`` leaves out the overall status the envelope
already carries. The list of checks is in the state snapshot
(``scripts/repo/state_summary.py``), read off a run of ``validate_plan``.

A check fails only where the plan contradicts its own recorded data or
constraints; missing information warns. What may become a check at all is D-28,
which also lists those rejected. ``hard_limits_respected`` recomputes each
day's budget from the plan's own distances, stops and detours rather than
trusting a stored figure. ``overnight_is_area`` is a wordlist guard against drift, not a
guarantee. ``derived_stops_report_their_search`` warns, since a plan built
without a discovery pass is legitimate; ``area_stops_name_their_density``
fails, because an area stop *is* its measured density.
``off_preferred_days_give_a_reason`` warns on a day more than
``BOUNDARY_TOLERANCE_KM`` off the preferred distance with no
``boundary_reason`` (R-07). ``stop_hours_allow_the_arrival`` reads the
placement the step recorded (D-40), not the run's places, and reports how many
stops had hours it could read, since an unmapped value is unknown, never open.
``stops_avoid_declined_places`` fails a stop holding a place the request
declines (D-67). ``searched_categories_answered`` warns where a category of
the plan's discovery pass failed (D-28). No check reads a stop's ``at_km`` against the place it claims:
that arithmetic is the placement step's alone.
"""

from __future__ import annotations

import itertools
from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from .day_load import check_finish, check_limits
from .legs import ride_position
from .models.plan import Plan
from .models.research import WorkerResult
from .models.stops import PlannedStop, StopCandidate
from .pacing import TripPacing
from .result import Issue, Severity
from .text import fold

CheckStatus = Literal["pass", "warn", "fail"]

# Day boundaries snap to recorded track points (D-07), so positions along the
# route never line up exactly. This is the margin treated as the same place.
_POSITION_TOLERANCE_KM = 0.5

# How far from the preferred distance a day may end before its boundary needs a
# reason: one route-bins row, the width a stage boundary is chosen at (D-23).
# A constant rather than the stages document's figure, because a plan on the
# rider's own boundaries has no stages document (D-59).
BOUNDARY_TOLERANCE_KM = 1.0

# A check reports an outcome; an issue reports a gravity. The two vocabularies
# do not line up on their own, so the mapping is explicit. A passing check maps
# to a note, but :meth:`ValidationReport.issues` drops it: it belongs in the
# full report, not in what needs attention.
_SEVERITY_FOR_STATUS: dict[CheckStatus, Severity] = {
    "pass": "info",
    "warn": "warning",
    "fail": "error",
}

# Wording that would turn an area suggestion into an accommodation offer.
_OFFER_TERMS = (
    "hotel",
    "hostel",
    "guesthouse",
    "guest house",
    "b&b",
    "bed and breakfast",
    "campsite",
    "camping",
    "booking",
    "book now",
    "reserved",
    "reservation",
    "per night",
    "available room",
    "vacancy",
)


@dataclass(frozen=True)
class CheckResult:
    """The outcome of one validation check."""

    code: str
    status: CheckStatus
    message: str
    detail: dict[str, Any] = field(default_factory=dict)

    def to_issue(self) -> Issue:
        """This check as an issue, for the response envelope.

        Converts any status, including ``pass``. Filtering passing checks out
        is :meth:`ValidationReport.issues`' job, not this one's.
        """
        return Issue(
            code=self.code,
            severity=_SEVERITY_FOR_STATUS[self.status],
            message=self.message,
            detail=self.detail,
        )


@dataclass(frozen=True)
class ValidationReport:
    """The combined outcome of validating one plan."""

    status: CheckStatus
    checks: list[CheckResult]

    @property
    def failed(self) -> bool:
        return self.status == "fail"

    def to_dict(self) -> dict[str, Any]:
        """The full check report, including the checks that passed.

        The overall status is left out: the response envelope carries it, and
        repeating it here in a second vocabulary invites the two to disagree.
        Each check is keyed ``check`` and ``outcome`` on the wire, the words the
        project uses for them: ``status`` beside the envelope's own ``status``
        read as the envelope's, and a recorded run read neither name nor
        outcome out of a list keyed ``code``.
        """
        return {
            "checks": [
                {
                    "check": check.code,
                    "outcome": check.status,
                    "message": check.message,
                    "detail": check.detail,
                }
                for check in self.checks
            ]
        }

    def issues(self) -> list[Issue]:
        """The checks needing attention. Passing checks stay in the report."""
        return [check.to_issue() for check in self.checks if check.status != "pass"]


def validate_plan(
    plan: Plan,
    pacing: TripPacing | None = None,
    worker_results: list[WorkerResult] | None = None,
    unanswered_topics: list[Issue] | None = None,
    stop_candidates: list[StopCandidate] | None = None,
    superseded: list[dict[str, str]] | None = None,
    failed_categories: list[str] | None = None,
) -> ValidationReport:
    """Run every check against ``plan`` and combine the results.

    ``worker_results`` are the run's own saved results, passed in by the
    caller: this module reads models and never the filesystem, so the one check
    that compares a plan against what a worker recorded is given them rather
    than going looking. Passing none is not the same as there being none --
    the check then reports itself unverifiable rather than passing (D-04's rule
    applied to a check). ``unanswered_topics`` are the caller's
    ``research.unanswered_topics`` over the run's research plans (D-71), and
    None is no run read.

    ``stop_candidates`` and ``superseded`` follow the same rule (D-56): the
    candidates version the plan's row names -- an empty list where it names
    none -- and the documents in the plan's derivation that the run has since
    revised. None means nobody looked, and each check then says so.
    ``failed_categories`` are those of the plan's discovery pass whose query
    failed, and None is no such pass read.

    ``pacing`` is the caller's, for a plan that recorded none: the pacing a
    plan's days were built at is the plan's own and is read first.
    """
    checks = [
        _check_has_days(plan),
        _check_start_times(plan),
        _check_distances_consistent(plan),
        _check_trip_is_continuous(plan),
        _check_hard_limits(
            plan, TripPacing.from_assumptions(plan.pacing) or pacing or TripPacing()
        ),
        _check_overnight_is_area(plan),
        _check_claims_have_sources(plan),
        _check_source_ids_resolve(plan),
        _check_derived_sources_name_their_original(plan),
        _check_uncertainty_visible(plan),
        _check_provisional_days_name_their_blocker(plan),
        _check_derived_stops_report_their_search(plan),
        _check_area_stops_name_their_density(plan),
        _check_off_preferred_days_give_a_reason(plan),
        _check_claims_are_verified_or_leads(plan),
        _check_stop_hours_allow_the_arrival(plan),
        _check_stops_avoid_declined_places(plan),
        _check_worker_findings_reach_the_plan(plan, worker_results),
        _check_research_answered(unanswered_topics),
        _check_request_reaches_the_plan(plan, stop_candidates),
        _check_plan_inputs_are_current(superseded),
        _check_searched_categories_answered(failed_categories),
    ]

    if any(check.status == "fail" for check in checks):
        status: CheckStatus = "fail"
    elif any(check.status == "warn" for check in checks):
        status = "warn"
    else:
        status = "pass"

    return ValidationReport(status=status, checks=checks)


def _check_derived_stops_report_their_search(plan: Plan) -> CheckResult:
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


def _check_off_preferred_days_give_a_reason(plan: Plan) -> CheckResult:
    """A day off the preferred distance says why it ends where it does (R-07).

    Procedure §4's rule made a check: undershoot where the climbing pays for it,
    overshoot where no overnight area sits nearer, and record the reason with
    the boundary either way. Every day, the last included -- the route's end is
    a reason like any other, and one rule is easier to follow than one with an
    exception. A warning: the figures stand, the explanation is what is missing.
    """
    code = "off_preferred_days_give_a_reason"
    preferred = plan.request.limits.preferred_distance_km
    if preferred is None:
        return CheckResult(code, "pass", "No preferred distance is stated, so no day is off it.")
    missing = [
        {"day": day.day, "distance_km": day.distance_km, "off_km": round(off, 3)}
        for day in plan.days
        if abs(off := day.distance_km - preferred) > BOUNDARY_TOLERANCE_KM
        and not (day.boundary_reason or "").strip()
    ]
    if not missing:
        return CheckResult(
            code,
            "pass",
            f"Every day within {BOUNDARY_TOLERANCE_KM:g} km of the preferred "
            f"{preferred:g} km, or saying why it is not.",
        )
    return CheckResult(
        code,
        "warn",
        f"{len(missing)} day(s) end more than {BOUNDARY_TOLERANCE_KM:g} km from the preferred "
        f"{preferred:g} km without a boundary_reason saying why.",
        {"preferred_distance_km": preferred, "days": missing},
    )


def _check_area_stops_name_their_density(plan: Plan) -> CheckResult:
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


def _check_has_days(plan: Plan) -> CheckResult:
    if not plan.days:
        return CheckResult("has_days", "fail", "Plan contains no riding days.")

    numbers = [day.day for day in plan.days]
    if len(set(numbers)) != len(numbers):
        return CheckResult(
            "has_days",
            "fail",
            "Plan contains duplicate day numbers.",
            {"day_numbers": numbers},
        )
    return CheckResult("has_days", "pass", f"Plan contains {len(plan.days)} riding days.")


def _check_start_times(plan: Plan) -> CheckResult:
    """Every riding day must have an explicit start time."""
    missing = [day.day for day in plan.days if day.start_time is None]
    if missing:
        return CheckResult(
            "explicit_start_times",
            "fail",
            f"Days without an explicit start time: {_join(missing)}.",
            {"days": missing},
        )
    return CheckResult(
        "explicit_start_times", "pass", "Every riding day has an explicit start time."
    )


def _check_distances_consistent(plan: Plan) -> CheckResult:
    """Each day's distance must match its own start and end position."""
    mismatched = []
    for day in plan.days:
        span = day.end_km - day.start_km
        if span < 0:
            mismatched.append({"day": day.day, "reason": "end_km before start_km"})
        elif abs(span - day.distance_km) > _POSITION_TOLERANCE_KM:
            mismatched.append(
                {
                    "day": day.day,
                    "reason": "distance_km does not match end_km minus start_km",
                    "span_km": span,
                    "distance_km": day.distance_km,
                }
            )

    if mismatched:
        return CheckResult(
            "distances_consistent",
            "fail",
            "Day distances are inconsistent with their start and end positions.",
            {"days": mismatched},
        )
    return CheckResult(
        "distances_consistent", "pass", "Day distances match their start and end positions."
    )


def _check_trip_is_continuous(plan: Plan) -> CheckResult:
    """The days must chain into one journey along the supplied route.

    Every other check here looks at a single day. A plan can pass all of them
    while leaving a stretch of route in no day at all, or putting it in two --
    which R-01 forbids, since the supplied track is the backbone and its travel
    order is preserved. Judging whether the trip makes sense as a whole is the
    agent's job; confirming that it is one unbroken journey is code's.
    """
    if not plan.days:
        # _check_has_days already reports this; repeating it would double the
        # failure for one cause.
        return CheckResult("trip_is_continuous", "pass", "No riding days to chain.")

    days = sorted(plan.days, key=lambda day: day.day)

    numbers = [day.day for day in days]
    expected = list(range(1, len(days) + 1))
    if numbers != expected:
        return CheckResult(
            "trip_is_continuous",
            "fail",
            f"Day numbers are not consecutive from 1: {_join(numbers)}.",
            {"day_numbers": numbers, "expected": expected},
        )

    breaks: list[dict[str, Any]] = []
    for previous, current in itertools.pairwise(days):
        delta = current.start_km - previous.end_km
        if abs(delta) <= _POSITION_TOLERANCE_KM:
            continue
        breaks.append(
            {
                "between_days": [previous.day, current.day],
                "reason": "gap" if delta > 0 else "overlap",
                "ends_at_km": previous.end_km,
                "resumes_at_km": current.start_km,
                "size_km": abs(delta),
            }
        )

    covered_km = days[-1].end_km - days[0].start_km
    detail: dict[str, Any] = {
        "first_day_starts_at_km": days[0].start_km,
        "last_day_ends_at_km": days[-1].end_km,
        "covered_km": covered_km,
    }

    if breaks:
        gaps = sum(1 for entry in breaks if entry["reason"] == "gap")
        overlaps = len(breaks) - gaps
        return CheckResult(
            "trip_is_continuous",
            "fail",
            (
                f"The riding days do not chain into one journey: {gaps} gaps and "
                f"{overlaps} overlaps between consecutive days."
            ),
            {**detail, "breaks": breaks},
        )

    if days[0].start_km > _POSITION_TOLERANCE_KM:
        return CheckResult(
            "trip_is_continuous",
            "warn",
            (
                f"The days chain correctly, but the first starts {days[0].start_km:.1f} km "
                "along the track. Confirm that skipping the start is intended."
            ),
            detail,
        )

    return CheckResult(
        "trip_is_continuous",
        "pass",
        f"{len(days)} riding days chain into one journey covering {covered_km:.1f} km.",
        detail,
    )


# A time check the day's unknown buffer leaves undecided: a limit, or a preference.
_UNVERIFIABLE_CODES = ("max_day_duration_unverifiable", "preferred_finish_unverifiable")


def _check_hard_limits(plan: Plan, pacing: TripPacing) -> CheckResult:
    """Re-check every day against the request's limits, independent of stored output.

    The day's time holds its stops' detours as riding (D-86). An ascent not
    defined is considered flat and warned of (D-09). A missing buffer is neither zero nor a pass: the day
    without it fails where it is past a time limit and is unverifiable where
    it is not; a preferred finish it does not pass is unverifiable too, never
    met (D-74).

    The day a limit bounds is the day the rider rides, so a stop with no riding
    on one side of it is counted as time off the bike at one end of the day
    rather than as a break inside it (D-39). The split is recomputed from the
    plan's own positions here, as every other figure in this check is: a
    schedule that said otherwise would be the stored output this check exists
    not to trust.

    The one thing read rather than recomputed is **how** a day was paced. A day
    records its pacing whole, and recomputing it at another -- the project's
    own parameters for a day the rider's average paced (A-05a) -- would check
    it against a model it was never built with. The pacing is an input like the
    limits themselves, not stored output. A day that recorded none is checked
    at the caller's pacing, and the check says which model each day used.
    """
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    unverifiable: list[dict[str, Any]] = []
    flat: list[dict[str, Any]] = []
    off_ride: list[dict[str, Any]] = []
    models: dict[int, str] = {}

    for day in plan.days:
        breaks = 0.0
        off_ride_min = 0.0
        detour_min = sum(stop.detour_min or 0.0 for stop in day.stops)
        for stop in day.stops:
            position = ride_position(stop.at_km, day.start_km, day.end_km)
            if position in ("before_ride", "after_ride"):
                off_ride_min += stop.duration_min
                off_ride.append(
                    {
                        "day": day.day,
                        "stop": stop.name,
                        "at_km": stop.at_km,
                        "position": position,
                        "duration_min": stop.duration_min,
                    }
                )
            else:
                breaks += stop.duration_min
        stop_h = breaks / 60.0
        off_ride_h = off_ride_min / 60.0
        buffer_h = _stored_float(day.schedule, "buffer_h")
        model = pacing.speed
        models[day.day] = model.model_name
        riding_h = model.riding_time_h(day.distance_km, day.ascent_m) + detour_min / 60.0
        # The day without its buffer, where none is recorded.
        known_h = riding_h + stop_h + (buffer_h or 0.0)

        start = day.start_time or plan.request.start_time_for(day.day)
        found = [
            *check_limits(
                day.distance_km,
                day.ascent_m,
                known_h,
                plan.request.limits,
                off_ride_h=off_ride_h,
            ),
            *check_finish(start, known_h + off_ride_h, plan.request.limits),
        ]
        limits = plan.request.limits
        if (
            buffer_h is None
            and (limits.max_day_duration_h is not None or limits.max_finish_time is not None)
            and not any(v.code in ("max_duration_exceeded", "max_finish_exceeded") for v in found)
        ):
            found.append(
                Issue(
                    code="max_day_duration_unverifiable",
                    severity="warning",
                    message="This day records no buffer, so its time limit cannot be checked.",
                    detail={"limit": limits.max_day_duration_h, "actual": None},
                )
            )
        # A preference over an unknown buffer is as unknown as a limit: never met.
        if (
            buffer_h is None
            and limits.preferred_finish_time is not None
            and not any(v.code == "preferred_finish_exceeded" for v in found)
        ):
            preferred = limits.preferred_finish_time.isoformat(timespec="minutes")
            found.append(
                Issue(
                    code="preferred_finish_unverifiable",
                    severity="warning",
                    message=(
                        "This day records no buffer, so whether it ends by the preferred "
                        f"finish of {preferred} cannot be checked."
                    ),
                    detail={"limit": preferred, "actual": None},
                )
            )
        for violation in found:
            entry = {"day": day.day, **asdict(violation)}
            if violation.severity == "error":
                errors.append(entry)
            elif violation.code in _UNVERIFIABLE_CODES:
                unverifiable.append(entry)
            elif violation.code == "no_elevation":
                flat.append(entry)
            elif violation.severity == "warning":
                warnings.append(entry)

    if errors:
        return CheckResult(
            "hard_limits_respected",
            "fail",
            f"{len(errors)} hard limit violations remain in the plan.",
            {
                "violations": errors,
                "preference_violations": warnings,
                "unverifiable_limits": unverifiable,
                "considered_flat": flat,
                "off_ride_activities": off_ride,
                "speed_models": models,
            },
        )
    if unverifiable or warnings or flat:
        if unverifiable:
            hard = sum(e["code"] == "max_day_duration_unverifiable" for e in unverifiable)
            counted = " and ".join(
                part
                for part in (
                    f"{hard} hard limit check(s)" if hard else "",
                    f"{len(unverifiable) - hard} preference check(s)"
                    if len(unverifiable) > hard
                    else "",
                )
                if part
            )
            message = (
                f"{counted} could not be made, so whether they are respected is unknown: "
                + " ".join(f"Day {entry['day']}: {entry['message']}" for entry in unverifiable)
                + (
                    f" {len(warnings)} preference(s) are exceeded as well and need an explanation."
                    if warnings
                    else ""
                )
            )
        elif warnings:
            message = (
                f"Hard limits are respected, but {len(warnings)} preferences are exceeded "
                "and need an explanation."
            )
        else:
            message = "All recorded limits and preferences are respected."
        if flat:
            message += "".join(f" Day {entry['day']}: {entry['message']}" for entry in flat)
        return CheckResult(
            "hard_limits_respected",
            "warn",
            message,
            {
                "preference_violations": warnings,
                "unverifiable_limits": unverifiable,
                "considered_flat": flat,
                "off_ride_activities": off_ride,
                "speed_models": models,
            },
        )
    return CheckResult(
        "hard_limits_respected",
        "pass",
        "All recorded limits and preferences are respected."
        + (
            f" {len(off_ride)} stop(s) with no riding on one side of them were counted as "
            "time off the bike at one end of the day, outside the day limit (D-39)."
            if off_ride
            else ""
        ),
        {"off_ride_activities": off_ride, "speed_models": models},
    )


def _check_overnight_is_area(plan: Plan) -> CheckResult:
    """Overnight suggestions must stay area-based, not accommodation offers."""
    suspects = []
    for day in plan.days:
        if day.overnight is None:
            continue
        text = fold(
            " ".join(part for part in (day.overnight.area, day.overnight.rationale or "") if part)
        )
        hits = [term for term in _OFFER_TERMS if fold(term) in text]
        if hits:
            suspects.append({"day": day.day, "area": day.overnight.area, "terms": hits})

    if suspects:
        return CheckResult(
            "overnight_is_area",
            "fail",
            (
                "Overnight suggestions name specific accommodation or imply availability. "
                "V1 suggests areas only."
            ),
            {"days": suspects},
        )

    missing = [day.day for day in plan.days if day.overnight is None]
    if missing and len(missing) < len(plan.days):
        return CheckResult(
            "overnight_is_area",
            "warn",
            f"Days without an overnight area: {_join(missing)}.",
            {"days": missing},
        )
    return CheckResult("overnight_is_area", "pass", "Overnight suggestions are area-based.")


def _check_claims_have_sources(plan: Plan) -> CheckResult:
    """Researched stops and overnight areas must link to a source record.

    A stop a rule placed is exempt: it is a calculated position, not a claim
    about the world, and it has no source because none exists. Requiring one
    would make inventing a source record the easiest way to pass, which is the
    failure the source rules exist to prevent (D-12, D-14). A rider's line
    §3.1 resolved to a position is exempt for the same reason (D-29): it names
    no place to cite.
    """
    unsourced: list[dict[str, Any]] = []
    for day in plan.days:
        for stop in day.stops:
            if stop.derived or stop.resolution == "position":
                continue
            if stop.kind != "other" and not stop.source_ids:
                unsourced.append({"day": day.day, "kind": "stop", "name": stop.name})
        if day.overnight is not None and not day.overnight.source_ids:
            unsourced.append({"day": day.day, "kind": "overnight", "name": day.overnight.area})

    if unsourced:
        return CheckResult(
            "claims_have_sources",
            "warn",
            f"{len(unsourced)} researched entries carry no source reference.",
            {"entries": unsourced},
        )
    return CheckResult("claims_have_sources", "pass", "Researched entries link to source records.")


def _check_source_ids_resolve(plan: Plan) -> CheckResult:
    """Every source id the plan cites, wherever it sits, exists in its own register.

    Wherever: a stop's alternatives and the backups cite too
    (``DayPlan.cited_source_ids``), and two recorded plans carried 28 and 27
    ids this check never read.
    """
    known = plan.source_ids()
    dangling: list[dict[str, Any]] = []
    for day in plan.days:
        for source_id in sorted(day.cited_source_ids() - known):
            dangling.append({"day": day.day, "source_id": source_id})

    if dangling:
        return CheckResult(
            "source_ids_resolve",
            "fail",
            "Plan references source ids that are not in its source register.",
            {"references": dangling},
        )
    return CheckResult(
        "source_ids_resolve", "pass", "Every source reference resolves to a source record."
    )


def _check_derived_sources_name_their_original(plan: Plan) -> CheckResult:
    """A restatement must name what it restates, and the original must exist.

    Several summaries of one original source are not independent confirmation.
    Without the link they are indistinguishable from several sources, which is
    the difference between a corroborated claim and an echo.
    """
    known = plan.source_ids()
    unlinked: list[dict[str, Any]] = []
    dangling: list[dict[str, Any]] = []
    misplaced: list[dict[str, Any]] = []

    for source in plan.sources:
        if source.tier == "derived" and source.original_id is None:
            unlinked.append({"source_id": source.id, "title": source.title})
        elif source.original_id is not None:
            if source.tier != "derived":
                misplaced.append({"source_id": source.id, "tier": source.tier})
            # A record restating itself is as unusable as one pointing nowhere.
            if source.original_id not in known or source.original_id == source.id:
                dangling.append({"source_id": source.id, "original_id": source.original_id})

    problems = len(unlinked) + len(dangling) + len(misplaced)
    if problems:
        detail = {
            key: value
            for key, value in (
                ("derived_without_original", unlinked),
                ("original_does_not_resolve", dangling),
                ("original_on_non_derived_source", misplaced),
            )
            if value
        }
        return CheckResult(
            "derived_sources_name_their_original",
            "warn",
            (
                f"{problems} source records do not say what they restate, so repeated "
                "summaries of one original may be counted as independent sources."
            ),
            detail,
        )
    return CheckResult(
        "derived_sources_name_their_original",
        "pass",
        "Every restated source names the original it restates.",
    )


def _check_uncertainty_visible(plan: Plan) -> CheckResult:
    """A plan with no recorded gaps at all is more likely incomplete than perfect."""
    recorded = (
        len(plan.open_questions)
        + len(plan.verification_tasks)
        + len(plan.assumptions)
        + sum(len(day.uncertainties) + len(day.assumptions) for day in plan.days)
    )
    if recorded == 0:
        return CheckResult(
            "uncertainty_visible",
            "warn",
            (
                "Plan records no assumptions, open questions, or verification tasks. "
                "Confirm that nothing was omitted rather than resolved."
            ),
        )
    return CheckResult(
        "uncertainty_visible",
        "pass",
        f"Plan records {recorded} assumptions, open questions, or verification tasks.",
    )


def _check_provisional_days_name_their_blocker(plan: Plan) -> CheckResult:
    """A day marked provisional must say what makes it so.

    Procedure §6 requires both halves: the mark, and the unresolved item behind
    it. A day flagged provisional with nothing recorded tells a reader to
    distrust it without saying what to settle, which is a dead end rather than a
    finding. The reverse is not checked: a benign caveat is not a blocker, and
    inferring one from any recorded uncertainty would mark finished days.
    """
    silent = [day.day for day in plan.days if day.provisional and not day.uncertainties]
    provisional = [day.day for day in plan.days if day.provisional]

    if silent:
        return CheckResult(
            "provisional_days_name_their_blocker",
            "warn",
            (
                f"Day {_join(silent)} is marked provisional but records no uncertainty, so "
                "what has to be settled is not stated."
            ),
            {"days": silent},
        )
    if provisional:
        return CheckResult(
            "provisional_days_name_their_blocker",
            "pass",
            (
                f"{len(provisional)} provisional days each record what has to be settled. "
                "A provisional day's figures are not settled either."
            ),
            {"days": provisional},
        )
    return CheckResult(
        "provisional_days_name_their_blocker",
        "pass",
        "No day is marked provisional.",
    )


def _stored_float(schedule: dict[str, Any] | None, key: str) -> float | None:
    """A numeric value out of a stored schedule; None where it holds none (D-04)."""
    if not schedule:
        return None
    value = schedule.get(key)
    if value is None:
        value = (schedule.get("assumptions") or {}).get(key)
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _join(numbers: list[int]) -> str:
    return ", ".join(str(number) for number in sorted(numbers))


def _check_stop_hours_allow_the_arrival(plan: Plan) -> CheckResult:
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


def _check_stops_avoid_declined_places(plan: Plan) -> CheckResult:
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


def _check_claims_are_verified_or_leads(plan: Plan) -> CheckResult:
    """A researched claim is verified for the ride date, or it is a lead.

    Verification is a source of tier ``official`` and status ``used`` with
    ``retrieved_at`` set and ``applies_to`` covering the day the stop is planned for (D-29). Everything
    else is a lead, and a lead in a plan is not a defect -- it is the normal
    state of most of what research finds. What would be a defect is a lead
    indistinguishable from a settled claim, so this reports which entries rest
    on one and why, and leaves what to do about it above the code (D-28). The
    report marks each lead from the same verdict (``Plan.researched_stops``),
    so a lead can no longer read as settled: leads pass, counted in the
    message, and only an official source whose period cannot be tested warns,
    since that page can be read again for the ride date (D-29).

    The reason this check exists at all: §5 hands a worker the discovery pass's
    own ``opening_hours`` as a claim to verify, and handing over a time invites
    it back as established fact. A stop whose only source is the discovery
    query is a lead however plausible its hours look.

    An overnight *area* is deliberately out of scope. It is not a dated claim:
    the plan never asserts that accommodation there exists or is available, so
    a bar about the ride date has nothing to test and applying it would make
    every plan warn about the one thing it is careful not to claim.
    """
    leads: list[dict[str, Any]] = []
    untestable: list[dict[str, Any]] = []
    for day, stop, verdict in plan.researched_stops():
        # Carrying no source at all is claims_have_sources' finding, not this
        # one's: reporting it twice would make one fault look like two.
        if verdict not in ("lead", "untestable"):
            continue
        cited = [s for s in plan.sources if s.id in stop.source_ids]
        entry = {
            "day": day.day,
            "kind": "stop",
            "name": stop.name,
            "date": day.date.isoformat() if day.date else None,
            "tiers": sorted({source.tier for source in cited}),
            "source_ids": list(stop.source_ids),
        }
        (leads if verdict == "lead" else untestable).append(entry)

    detail = {"leads": leads, "period_untestable": untestable}
    if untestable:
        return CheckResult(
            "claims_verified_or_leads",
            "warn",
            (
                f"{len(untestable)} researched entries cite an official source whose period "
                "cannot be tested against the day they are planned for"
                + (f", and {len(leads)} rest on leads" if leads else "")
                + ". Verification is an official source, used, retrieved, whose applies_to "
                "covers that date (D-29): read the official page again for the ride date."
            ),
            detail,
        )
    if leads:
        return CheckResult(
            "claims_verified_or_leads",
            "pass",
            (
                f"{len(leads)} researched entries rest on leads, which the report marks as "
                "leads; no official source verifies them for the day they are planned for "
                "(D-29)."
            ),
            detail,
        )
    return CheckResult(
        "claims_verified_or_leads",
        "pass",
        "Every researched entry cites a source verifying it for the day it is planned for.",
    )


def _check_worker_findings_reach_the_plan(
    plan: Plan, worker_results: list[WorkerResult] | None
) -> CheckResult:
    """Nothing a worker recorded is silently absent from the plan.

    The one check class that generalises, because both its sides are data and
    it needs no exceptions (D-28): a worker result carrying unsuccessful
    searches or a conflicting source against a plan carrying none is a dropped
    fact, and so is a stop at a researched place that cites none of it (D-64). ``warn`` rather than ``fail``, since a plan may legitimately carry
    fewer claims than were researched; what it may not do is carry fewer
    failures.
    """
    if worker_results is None:
        return CheckResult(
            "worker_findings_reach_the_plan",
            "warn",
            (
                "No worker result was passed, so whether the plan dropped anything research "
                "recorded is unverifiable. A run with research in it has results to pass; "
                "silently passing this check would assert agreement nobody looked for."
            ),
            {"results": None},
        )

    conflicting = {
        source.id: result.worker
        for result in worker_results
        for source in result.sources
        if source.status == "conflicting"
    }
    known = plan.source_ids()
    dropped = [
        {"source_id": source_id, "worker": worker}
        for source_id, worker in sorted(conflicting.items())
        if source_id not in known
    ]
    failures = [
        {"worker": result.worker, "failed_research": len(result.failed_research)}
        for result in worker_results
        if result.failed_research
    ]
    plan_says_something = bool(
        plan.open_questions
        or plan.verification_tasks
        or plan.assumptions
        or any(day.uncertainties for day in plan.days)
    )

    # A stop that took a researched place cites what research found there: the
    # join is the placement's ref (D-37), and a stop citing discovery alone
    # reads in the report as a crowd-sourced lead research never touched.
    taken: dict[str, list[tuple[int, PlannedStop]]] = {}
    for day in plan.days:
        for stop in day.stops:
            ref = stop.placement.place_ref if stop.placement is not None else None
            if ref:
                taken.setdefault(ref, []).append((day.day, stop))
    uncited = [
        {"day": day_number, "stop": stop.name, "ref": candidate.ref(), "missing": missing}
        for result in worker_results
        for candidate in result.candidates
        if candidate.osm_type is not None and candidate.settled()
        for day_number, stop in taken.get(candidate.ref(), [])
        if (missing := sorted(set(candidate.settled()) - set(stop.source_ids)))
    ]

    problems: dict[str, Any] = {}
    if dropped:
        problems["conflicting_sources_absent"] = dropped
    if failures and not plan_says_something:
        problems["unsuccessful_searches"] = failures
    if uncited:
        problems["researched_stops_uncited"] = uncited

    if problems:
        parts = []
        if dropped:
            parts.append(
                f"{len(dropped)} conflicting sources a worker recorded are not in the plan's "
                "register"
            )
        if uncited:
            parts.append(
                f"{len(uncited)} stops took a researched place and do not cite what research "
                f"found there ({', '.join(entry['stop'] for entry in uncited)})"
            )
        if "unsuccessful_searches" in problems:
            total = sum(entry["failed_research"] for entry in failures)
            parts.append(
                f"{total} unsuccessful searches were recorded and the plan carries no "
                "uncertainty, open question or verification task at all"
            )
        return CheckResult(
            "worker_findings_reach_the_plan",
            "warn",
            f"Research recorded facts the plan does not: {'; '.join(parts)}.",
            problems,
        )
    return CheckResult(
        "worker_findings_reach_the_plan",
        "pass",
        (
            f"Everything {len(worker_results)} worker results recorded as failed or "
            "conflicting is still visible in the plan, and every stop at a researched place "
            "cites what research found there."
        ),
    )


def _check_request_reaches_the_plan(
    plan: Plan, candidates: list[StopCandidate] | None
) -> CheckResult:
    """Every line §3.1 resolved is a stop in the plan or reported unresolved (D-56).

    The first check that reads a constraint the rider gave in conversation. It
    joins on ``candidate_id`` and never on a name: a stop answers a candidate
    because it says so, and a line no stop answers has to be in
    ``unresolved_stops``. Whether the stop sits where the candidate resolved
    is not checked here -- that is §6's (D-60).
    """
    code = "request_reaches_the_plan"
    if candidates is None:
        return CheckResult(
            code,
            "warn",
            (
                "No stop candidates were read for this plan, so whether every stop the rider "
                "named reached it is unverifiable. Validate a plan the run saved, with --run."
            ),
            {"candidates": None},
        )

    resolved = {(c.reading.field, c.reading.line) for c in candidates}
    unread = [
        line for line in plan.request.mandatory_stops if ("mandatory_stops", line) not in resolved
    ]
    known = {c.candidate_id: c for c in candidates}
    answered = [
        (day.day, stop.candidate_id) for day in plan.days for stop in day.stops if stop.candidate_id
    ]
    stop_ids = {candidate for _, candidate in answered}
    unresolved_ids = {entry.candidate_id for entry in plan.unresolved_stops}
    unknown = sorted((stop_ids | unresolved_ids) - set(known))
    dropped = [
        {"candidate_id": cid, "field": c.reading.field, "line": c.reading.line}
        for cid, c in known.items()
        if cid not in stop_ids and cid not in unresolved_ids
    ]
    both = sorted(stop_ids & unresolved_ids)

    failures: dict[str, Any] = {}
    if unread:
        failures["mandatory_stops_not_resolved"] = unread
    if dropped:
        failures["candidates_dropped"] = dropped
    if unknown:
        failures["unknown_candidates"] = unknown
    if failures:
        parts = []
        if unread:
            parts.append(
                f"{len(unread)} mandatory stop(s) were never resolved by resolve-stops: "
                + ", ".join(repr(line) for line in unread)
            )
        if dropped:
            parts.append(
                f"{len(dropped)} line(s) are neither a stop nor in unresolved_stops: "
                + ", ".join(repr(entry["line"]) for entry in dropped)
            )
        if unknown:
            parts.append(
                f"{len(unknown)} candidate id(s) the candidates version does not hold: "
                + ", ".join(unknown)
            )
        return CheckResult(
            code,
            "fail",
            "The plan does not answer its request: " + "; ".join(parts) + ".",
            failures,
        )
    if both:
        return CheckResult(
            code,
            "warn",
            (
                f"{len(both)} candidate(s) are answered by a stop and listed unresolved as "
                f"well: {', '.join(both)}. One of the two is out of date."
            ),
            {"answered_and_unresolved": both},
        )
    return CheckResult(
        code,
        "pass",
        (
            f"Every one of {len(candidates)} line(s) §3.1 resolved reaches the plan: "
            f"{len(stop_ids)} as a stop, {len(unresolved_ids)} reported unresolved."
        ),
    )


def _check_plan_inputs_are_current(superseded: list[dict[str, str]] | None) -> CheckResult:
    """No document the plan was built from has been revised since (D-56).

    A plan answering ``request-record-v1`` when the run holds ``-v2`` answers a
    request the rider has since changed; only §10 can say whether that matters,
    so this warns rather than fails, and names what to re-run from.
    """
    code = "plan_inputs_are_current"
    if superseded is None:
        return CheckResult(
            code,
            "warn",
            (
                "The plan's derivation was not read, so whether any of its inputs has been "
                "revised since is unverifiable. Validate a plan the run saved, with --run."
            ),
            {"superseded": None},
        )
    if superseded:
        listed = ", ".join(f"{e['document']} (now {e['superseded_by']})" for e in superseded)
        return CheckResult(
            code,
            "warn",
            (
                f"{len(superseded)} document(s) this plan was built from have been revised: "
                f"{listed}. Re-run the steps from the earliest of them."
            ),
            {"superseded": superseded},
        )
    return CheckResult(code, "pass", "Every document the plan was built from is the newest.")


def _check_searched_categories_answered(failed: list[str] | None) -> CheckResult:
    """Every category the plan's discovery pass searched was answered (D-28, D-84).

    A warning and never a failure: the run may have no way to mend it. What
    failed is the pass's own record, so this reads no coverage and no intent;
    a category not searched is not one that failed.
    """
    code = "searched_categories_answered"
    if failed is None:
        return CheckResult(
            code,
            "warn",
            (
                "The discovery pass behind this plan was not read, so whether a category's "
                "query failed is unverifiable. Validate a plan the run saved, with --run."
            ),
            {"failed": None},
        )
    if failed:
        return CheckResult(
            code,
            "warn",
            (
                f"The query failed for {', '.join(failed)} in the discovery pass behind this "
                "plan, so it is unknown along the route, never none found. "
                "find-places-along-route asks it again; where it fails again the plan stands "
                "with that unknown named."
            ),
            {"failed": failed},
        )
    return CheckResult(
        code, "pass", "No category searched for this plan failed in its discovery pass."
    )


def _check_research_answered(unanswered: list[Issue] | None) -> CheckResult:
    """Each day's newest research plan has a saved result for every topic (D-71).

    A fail, and no gate: the run can always mend it, since a worker that found
    nothing answers with an empty result, and ``abandoned`` is always open
    (D-06b). Less evidence must not give a cleaner verdict.
    """
    code = "research_answered"
    if unanswered is None:
        return CheckResult(
            code,
            "warn",
            (
                "No run was read, so whether its research plans were answered is "
                "unverifiable. Validate a plan the run saved, with --run."
            ),
            {"unanswered": None},
        )
    if unanswered:
        topics = [issue.detail for issue in unanswered]
        named = ", ".join(
            f"{topic['topic']} ({topic['worker']}, research plan {topic['research_plan']}, "
            f"day {topic['day']})"
            for topic in topics
        )
        return CheckResult(
            code,
            "fail",
            (
                f"No saved result answers {named}. Save each with save-worker-result; a "
                "worker that found nothing saves an empty result naming why."
            ),
            {"unanswered": topics},
        )
    return CheckResult(
        code, "pass", "Every topic of each day's newest research plan has a saved result."
    )
