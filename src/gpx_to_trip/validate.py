"""Deterministic plan validation.

These checks confirm that a plan is consistent with its own recorded data and
constraints. They do not confirm that a plan agrees with reality: no check here
establishes that a route is rideable or that accommodation exists.

``validate_plan`` lists every check in order and combines them into a
``ValidationReport`` of ``pass``, ``warn`` or ``fail`` (``types.check_result``). The
checks live by what they read: ``checks.days`` the days as a chain,
``checks.limits`` the request's limits, ``checks.sources`` the claims and their
sources, ``checks.stops`` the placement a stop recorded, ``checks.run`` what the
caller read from the run. What may become a check at all is D-28, which also
lists those rejected. The list of checks is in the state snapshot
(``scripts/repo/state_summary.py``), read off a run of ``validate_plan``.
"""

from __future__ import annotations

from gpx_to_trip.checks.days import (
    check_distances_consistent,
    check_has_days,
    check_start_times,
    check_trip_is_continuous,
)
from gpx_to_trip.checks.limits import check_hard_limits, check_off_preferred_days_give_a_reason
from gpx_to_trip.checks.run import (
    check_pins_are_boundaries,
    check_plan_inputs_are_current,
    check_request_reaches_the_plan,
    check_research_answered,
    check_searched_categories_answered,
    check_worker_findings_reach_the_plan,
)
from gpx_to_trip.checks.sources import (
    check_claims_are_verified_or_leads,
    check_claims_have_sources,
    check_derived_sources_name_their_original,
    check_overnight_is_area,
    check_provisional_days_name_their_blocker,
    check_source_ids_resolve,
    check_uncertainty_visible,
)
from gpx_to_trip.checks.stops import (
    check_area_stops_name_their_density,
    check_derived_stops_report_their_search,
    check_stop_hours_allow_the_arrival,
    check_stops_avoid_declined_places,
)
from gpx_to_trip.day.figures import trip_figures
from gpx_to_trip.models.plan import Plan
from gpx_to_trip.models.research import WorkerResult
from gpx_to_trip.models.stop_candidates import StopCandidate
from gpx_to_trip.types.check_result import CheckStatus, ValidationReport
from gpx_to_trip.types.pacing import TripPacing
from gpx_to_trip.types.result import Issue


def validate_plan(
    plan: Plan,
    pacing: TripPacing | None = None,
    worker_results: list[WorkerResult] | None = None,
    unanswered_topics: list[Issue] | None = None,
    stop_candidates: list[StopCandidate] | None = None,
    superseded: list[dict[str, str]] | None = None,
    failed_categories: list[str] | None = None,
    research_days: set[int] | None = None,
) -> ValidationReport:
    """Run every check against ``plan`` and combine the results.

    ``worker_results`` are the run's own saved results, passed in by the
    caller: this module reads models and never the filesystem, so the one check
    that compares a plan against what a worker recorded is given them rather
    than going looking. Passing none is not the same as there being none --
    the check then reports itself unverifiable rather than passing (D-04's rule
    applied to a check). ``unanswered_topics`` are the caller's
    ``research.unanswered_topics`` over the run's research plans (D-71), and
    None is no run read; ``research_days`` the days those plans name (D-109).

    ``stop_candidates`` and ``superseded`` follow the same rule (D-56): the
    candidates version the plan's row names -- an empty list where it names
    none -- and the documents in the plan's derivation that the run has since
    revised. None means nobody looked, and each check then says so.
    ``failed_categories`` are those of the plan's discovery pass whose query
    failed, and None is no such pass read.

    ``pacing`` is the caller's, for a plan that recorded none: the pacing a
    plan's days were built at is the plan's own and is read first.

    The report carries §7's figures as well (:func:`trip_figures`), at the
    pacing and on the stop lines the checks read, with no verdict (D-108).
    """
    pacing = TripPacing.from_assumptions(plan.pacing) or pacing or TripPacing()
    lines = None if stop_candidates is None else [c for c in stop_candidates if not c.day_end]
    checks = [
        check_has_days(plan),
        check_start_times(plan),
        check_distances_consistent(plan),
        check_trip_is_continuous(plan),
        check_hard_limits(plan, pacing),
        check_overnight_is_area(plan),
        check_claims_have_sources(plan),
        check_source_ids_resolve(plan),
        check_derived_sources_name_their_original(plan),
        check_uncertainty_visible(plan),
        check_provisional_days_name_their_blocker(plan),
        check_derived_stops_report_their_search(plan),
        check_area_stops_name_their_density(plan),
        check_off_preferred_days_give_a_reason(plan),
        check_claims_are_verified_or_leads(plan),
        check_stop_hours_allow_the_arrival(plan),
        check_stops_avoid_declined_places(plan),
        check_worker_findings_reach_the_plan(plan, worker_results),
        check_research_answered(unanswered_topics, plan, research_days),
        check_request_reaches_the_plan(plan, lines),
        check_pins_are_boundaries(plan, stop_candidates),
        check_plan_inputs_are_current(superseded),
        check_searched_categories_answered(failed_categories),
    ]

    if any(check.status == "fail" for check in checks):
        status: CheckStatus = "fail"
    elif any(check.status == "warn" for check in checks):
        status = "warn"
    else:
        status = "pass"

    return ValidationReport(status=status, checks=checks, figures=trip_figures(plan, pacing, lines))
