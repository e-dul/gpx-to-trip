"""The checks on what a plan claims and where it says the claim comes from.

A check fails only where the plan contradicts its own recorded data or
constraints; missing information warns (D-28). ``check_overnight_is_area`` is a
wordlist guard against drift, not a guarantee.
"""

from __future__ import annotations

from typing import Any

from gpx_to_trip.models.plan import Plan
from gpx_to_trip.types.check_result import CheckResult
from gpx_to_trip.utils.text import fold, join_numbers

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


def check_overnight_is_area(plan: Plan) -> CheckResult:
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

    # The trip ends on its last day, so that day has no night to name.
    nights = sorted(plan.days, key=lambda d: d.day)[:-1]
    missing = [day.day for day in nights if day.overnight is None]
    if missing:
        return CheckResult(
            "overnight_is_area",
            "warn",
            f"Days without an overnight area: {join_numbers(missing)}.",
            {"days": missing},
        )
    return CheckResult("overnight_is_area", "pass", "Overnight suggestions are area-based.")


def check_claims_have_sources(plan: Plan) -> CheckResult:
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


def check_source_ids_resolve(plan: Plan) -> CheckResult:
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


def check_derived_sources_name_their_original(plan: Plan) -> CheckResult:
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


def check_claims_are_verified_or_leads(plan: Plan) -> CheckResult:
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


def check_uncertainty_visible(plan: Plan) -> CheckResult:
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


def check_provisional_days_name_their_blocker(plan: Plan) -> CheckResult:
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
                f"Day {join_numbers(silent)} is marked provisional but records no uncertainty, so "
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
