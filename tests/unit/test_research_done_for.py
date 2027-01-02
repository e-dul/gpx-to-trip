"""What each researched stop's research was done for: its date and research plan (D-109)."""

from __future__ import annotations

import datetime as dt

from gpx_to_trip.correction_reach import days_compared
from gpx_to_trip.models.plan import DayPlan, Plan
from gpx_to_trip.models.research import (
    CandidateFinding,
    ClaimFinding,
    FailedResearch,
    MergedCandidate,
    MergedCandidates,
    WorkerResult,
)
from gpx_to_trip.models.research_plan import ResearchCandidate, ResearchPlan, ResearchTopic
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import PlannedStop, StopPlacement
from gpx_to_trip.report.content import researched_stops
from gpx_to_trip.report.markdown import claim_lines
from gpx_to_trip.report.trip import changed_lines
from gpx_to_trip.research.done_for import research_done_for

FRIDAY, SATURDAY, SUNDAY = dt.date(2027, 6, 11), dt.date(2027, 6, 12), dt.date(2027, 6, 13)
# Each place by its name: the OSM reference its stop's placement took.
_REFS = {"castle": 1, "lake": 2, "inn": 3, "shop": 4}


def _research_plan(
    version: int, day: int, worker: str = "research-sights", osm_id: int | None = None
) -> ResearchPlan:
    return ResearchPlan(
        version=version,
        day=day,
        from_km=0.0,
        to_km=10.0,
        topics=[
            ResearchTopic(
                name=f"{worker} {day}",
                worker=worker,
                depth="deep",
                claims=["identity"],
                candidates=[ResearchCandidate(osm_type="node", osm_id=osm_id or day)],
            )
        ],
    )


def _place(source: str, on: list[dt.date], plan: int | None, schedule=None):
    """A place whose one finding cites ``source`` and the discovery source, asked for ``on``."""
    hours = ClaimFinding(
        status="lead", source_ids=[source], value="Tu-Su 10:00-17:00", schedule=schedule
    )
    return MergedCandidate(
        osm_type="node",
        osm_id=_REFS[source],
        name=source,
        claims_on={date: {"hours": hours} for date in on},
        findings=[
            CandidateFinding(
                worker="research-sights",
                task="sights",
                research_plan_version=plan,
                claims={"hours": hours},
                name_as_returned=source,
                source_ids=["osm-1", source],
                on=on,
            )
        ],
    )


def _plan(*days: tuple[int, dt.date | None, list[str]]) -> Plan:
    """Each stop on its place by reference, citing the run's one discovery source as well."""
    return Plan.model_validate(
        {
            "title": "t",
            "request": {"title": "t", "track": "t.gpx", "default_start_time": "09:00"},
            "days": [
                DayPlan(
                    day=day,
                    date=date,
                    start_km=0.0,
                    end_km=60.0,
                    distance_km=60.0,
                    stops=[
                        PlannedStop(
                            name=s,
                            kind="attraction",
                            at_km=12.0,
                            source_ids=["osm-1", s],
                            placement=StopPlacement(
                                placed_by="decision", place_ref=f"node/{_REFS[s]}"
                            ),
                        )
                        for s in sources
                    ],
                ).model_dump()
                for day, date, sources in days
            ],
            "sources": [
                Source(id=s, title=s, tier="crowd_sourced").model_dump()
                for s in {"osm-1", *(s for _, _, sources in days for s in sources)}
            ],
        }
    )


def test_research_for_the_old_date_after_a_date_change_is_named_as_another_date():
    """Day 2 moved from Saturday to Sunday: the castle's research was done for Saturday."""
    plan = _plan((2, SUNDAY, ["castle"]))
    merged = MergedCandidates(candidates=[_place("castle", [SATURDAY], 2)])

    (done,) = research_done_for(plan, merged, [_research_plan(2, 2)])

    assert (done.dates, done.on_the_date, done.from_schedule) == ([SATURDAY], False, False)
    assert not done.current
    assert claim_lines(researched_stops(plan, [done]))[0].endswith(
        "Research done for Saturday 12 June 2027, not this date."
    )


def test_a_date_its_schedule_answers_is_done_for_that_date():
    plan = _plan((2, SUNDAY, ["castle"]))
    merged = MergedCandidates(
        candidates=[_place("castle", [SATURDAY], 2, schedule="Tu-Su 10:00-17:00")]
    )

    (done,) = research_done_for(plan, merged, [_research_plan(2, 2)])

    assert (done.on_the_date, done.from_schedule, done.current) == (False, True, True)
    assert (
        "its hours read for this date from their schedule"
        in claim_lines(researched_stops(plan, [done]))[0]
    )


def test_a_stop_whose_place_was_not_researched_has_none_though_it_shares_a_source():
    """The discovery source both cite joins nothing: a stop is joined by its place."""
    plan = _plan((1, SATURDAY, ["shop"]))
    merged = MergedCandidates(candidates=[_place("castle", [SATURDAY], 1)])

    (done,) = research_done_for(plan, merged, [_research_plan(1, 1)])
    (without_merge,) = research_done_for(plan, None, [])

    assert not done.researched and not without_merge.researched
    assert claim_lines(researched_stops(plan, [done]))[0].endswith("No research was done for it.")


def test_a_worker_briefed_again_for_its_day_is_named_with_the_later_brief():
    plan = _plan((1, SATURDAY, ["castle"]), (2, SUNDAY, ["lake"]))
    merged = MergedCandidates(
        candidates=[_place("castle", [SATURDAY], 1), _place("lake", [SUNDAY], 2)]
    )
    plans = [_research_plan(1, 1), _research_plan(2, 2), _research_plan(3, 1)]

    castle, lake = research_done_for(plan, merged, plans)

    assert (castle.briefed_again, castle.current) == ({1: 3}, False)
    assert (lake.briefed_again, lake.current) == ({}, True)
    assert claim_lines(researched_stops(plan, [castle, lake]))[0].endswith(
        "Research done for this date."
    )


def test_a_later_plan_of_the_day_listing_other_places_replaces_nothing():
    """D-71: day 1's second sights plan on other places adds to the day; the first
    plan's research stays current (the 12-23 run's palace, read as briefed again)."""
    plan = _plan((1, SATURDAY, ["castle"]))
    merged = MergedCandidates(candidates=[_place("castle", [SATURDAY], 1)])
    plans = [_research_plan(1, 1), _research_plan(3, 1, osm_id=99)]

    (castle,) = research_done_for(plan, merged, plans)

    assert (castle.briefed_again, castle.current) == ({}, True)


def test_a_later_plan_for_the_other_topic_replaces_nothing():
    """D-71: day 1's services plan after its sights plan; the sights research stays current."""
    plan = _plan((1, SATURDAY, ["castle"]))
    merged = MergedCandidates(candidates=[_place("castle", [SATURDAY], 3)])
    plans = [_research_plan(3, 1), _research_plan(4, 1, worker="research-services")]

    (castle,) = research_done_for(plan, merged, plans)

    assert (castle.briefed_again, castle.current) == ({}, True)
    assert claim_lines(researched_stops(plan, [castle]))[0].endswith("Research done for this date.")


def test_research_asked_for_no_date_says_what_it_was_for():
    plan = _plan((1, SATURDAY, ["castle"]))
    merged = MergedCandidates(candidates=[_place("castle", [], 1)])

    (castle,) = research_done_for(plan, merged, [_research_plan(1, 1)])

    assert claim_lines(researched_stops(plan, [castle]))[0].endswith(
        "Research done for what the place is, not for a date."
    )


def test_a_place_near_a_night_briefed_once_is_current_on_both_days():
    """D-109: one brief, in day 1's plan, asks both dates; neither day's stop is out of date."""
    plan = _plan((1, SATURDAY, ["inn"]), (2, SUNDAY, ["inn"]))
    merged = MergedCandidates(candidates=[_place("inn", [SATURDAY, SUNDAY], 1)])

    evening, morning = research_done_for(plan, merged, [_research_plan(1, 1)])

    assert evening.current and morning.current


def test_the_days_changed_since_the_previous_plan_are_named():
    before = _plan((1, SATURDAY, []), (2, SUNDAY, ["castle"]), (3, None, []))
    after = _plan((1, SATURDAY, []), (2, FRIDAY, ["castle"]), (3, None, []))

    compared = days_compared(before.days, after.days)

    assert compared == ([2], [1, 3])
    assert changed_lines(1, compared) == [
        "- Changed since plan version 1: day 2; days 1 and 3 as they were."
    ]
    assert changed_lines(1, days_compared(before.days, before.days)) == [
        "- Changed since plan version 1: no day."
    ]
    assert days_compared(before.days, after.days[:2]) is None


def test_a_place_a_worker_searched_and_found_nothing_on_was_researched():
    """Run 20261221T143734Z: five searches for a restaurant read «No research was done for it»."""
    plan = _plan((1, SATURDAY, ["shop"]))
    merged = MergedCandidates(candidates=[_place("castle", [SATURDAY], 1)])
    result = WorkerResult.model_validate(
        {
            "worker": "research-services",
            "task": "the shop's hours",
            "candidates": [],
            "sources": [],
            "failed_research": [
                FailedResearch(what="no page names it", candidate_refs=["node/4"]).model_dump()
            ],
            "research_plan_version": 1,
        }
    )
    asked = {("research-services", 1, None): [SATURDAY]}

    (done,) = research_done_for(plan, merged, [_research_plan(1, 1)], [result], asked)
    (unasked,) = research_done_for(plan, merged, [_research_plan(1, 1)], [result])

    assert (done.researched, done.nothing_found, done.on_the_date) == (True, True, True)
    assert claim_lines(researched_stops(plan, [done]))[0].endswith(
        "Researched for this date: nothing found."
    )
    assert claim_lines(researched_stops(plan, [unasked]))[0].endswith(
        "Researched for the place: nothing found."
    )


def test_a_place_the_prefetch_identified_and_a_worker_searched_in_vain_was_researched_for_the_date():
    """Two castles searched for on the day's date read «for what the place is, not for a date»."""
    plan = _plan((1, SATURDAY, ["castle"]))
    castle = _place("castle", [], 1)
    castle.findings[0].worker = "prefetch"
    result = WorkerResult(
        worker="research-sights",
        task="the castle's access and hours",
        failed_research=[FailedResearch(what="no page names it", candidate_refs=["node/1"])],
        research_plan_version=1,
    )
    asked = {("research-sights", 1, None): [SATURDAY]}

    (done,) = research_done_for(
        plan, MergedCandidates(candidates=[castle]), [_research_plan(1, 1)], [result], asked
    )

    assert (done.on_the_date, done.nothing_found) == (True, False)
    (line,) = claim_lines(researched_stops(plan, [done]))
    assert line.endswith("Research done for this date.")
