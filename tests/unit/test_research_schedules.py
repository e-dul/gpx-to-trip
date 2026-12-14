"""A claim's hours read again for another date from the schedule its source gave (D-109)."""

from __future__ import annotations

import datetime as dt

import pytest
from helpers.place_helpers import _place
from pydantic import ValidationError

from gpx_to_trip.hours import claim_for, schedule_answers, schedule_unreadable
from gpx_to_trip.models.research import (
    Candidate,
    CandidateFinding,
    ClaimFinding,
    MergedCandidate,
    WorkerResult,
)
from gpx_to_trip.models.sources import Source

THURSDAY, SATURDAY = dt.date(2026, 12, 10), dt.date(2026, 12, 12)

# The premise: the schedule-bearing hours values of the recorded runs (25 of
# 41), each written by hand in the syntax; every one is read, a closure on
# one date, a season bounded by days and a rule tied to Easter included:
READ = [
    "Nov-Mar 10:00-17:00",
    "Mo-Su 09:00-20:00",
    "Mo-Sa 06:00-22:30; Su 08:30-20:00",
    "Mo-Sa 06:00-22:30",
    "Mo-Fr 09:00-15:30; Sa,Su 09:00-16:00",
    "Apr-Oct Mo-Sa 09:00-18:00; Apr-Oct Su 11:30-18:00",
    "Nov Mo-Sa 09:00-16:30; Nov Su,PH 12:00-16:30",
    "Mo-Sa 06:00-23:00; Su 10:00-22:00",
    "We-Mo 10:00-18:00",
    "Mo-Fr 05:30-21:00; Sa 06:00-20:00; Su 09:30-18:00",
    "Mo 14:00-21:00; Tu-Su 12:00-21:00",
    "Mo 06:00-22:30",
    "We-Fr 10:00-17:00; Sa,Su 10:00-16:30; Mo,Tu off",
    "Mo-Su 07:00-19:00",
    "Sa 06:00-22:30",
    "Mo-We 07:30-15:30",
    "Dec-Feb Mo-Sa 10:00-15:00; Dec-Feb Su,PH 12:00-15:00",
    "Sa,Su,PH 11:00-16:00",
    "Dec-Feb Mo-Sa 10:00-15:00; Dec-Feb Su,PH 12:00-15:00; Dec 24 off",
    "Sep 23-Dec 01 We-Su 11:00-15:00",
    "Dec-Feb Mo-Sa 10:00-15:00; Dec-Feb Su,PH 12:00-15:00; Dec 24 off; easter -2 days off",
    "Nov-Mar 10:00-17:00; Nov 01 off; Dec 24-25 off; easter off",
    # The worker trials' (2026-12-14): a whole year's, as workers write them.
    (
        "Apr-Jun,Sep-Oct Mo-Su 10:00-18:00; Jul-Aug Mo-Su 10:00-19:00; "
        "Nov-Dec,Jan-Mar Mo-Su 10:00-17:00; Nov 01 off; Dec 24-25 off; easter off"
    ),
]
# ...and what stays unknown: school holidays, the sun, a year, an open end.
NOT_READ = [
    "Mo-Fr 09:00-17:00; SH off",
    "sunrise-sunset",
    "2027 Dec 24 off",
    "Mo-Fr 08:00+",
]


@pytest.mark.parametrize("schedule", READ)
def test_the_recorded_schedules_the_reader_takes(schedule):
    assert schedule_unreadable(schedule) is None


@pytest.mark.parametrize("schedule", NOT_READ)
def test_the_recorded_schedules_the_reader_leaves_unknown(schedule):
    assert schedule_unreadable(schedule) is not None
    assert schedule_answers(schedule, THURSDAY) is None


def test_a_schedule_bounded_by_dates_answers_only_between_them():
    assert schedule_answers("Sep 23-Dec 01 We-Su 11:00-15:00", dt.date(2026, 11, 19)) is True
    assert schedule_answers("Sep 23-Dec 01 We-Su 11:00-15:00", THURSDAY) is False
    assert schedule_answers("Mo-Su 10:00-17:00; Dec 24 off", dt.date(2027, 6, 5)) is True


def test_a_schedule_naming_months_answers_only_inside_them():
    """The map data reads an unnamed month as shut; research may not."""
    assert schedule_answers("Nov-Mar 10:00-17:00", THURSDAY) is True
    assert schedule_answers("Nov-Mar 10:00-17:00", dt.date(2027, 6, 5)) is False
    assert schedule_answers("Apr-Oct 09:00-18:00; Su 11:30-18:00", THURSDAY) is True


def _hours(schedule=None, value="Tue-Sun 10:00-17:00", status="lead", sources=("s1",)):
    return ClaimFinding(status=status, source_ids=list(sources), value=value, schedule=schedule)


def _castle(*findings: tuple[ClaimFinding, list[str]]) -> MergedCandidate:
    """Each finding asked for Thursday, its hours and its schedule's stated periods."""
    return MergedCandidate(
        osm_type="node",
        osm_id=1,
        name="Zamek",
        claims_on={THURSDAY: {"hours": findings[0][0]}},
        findings=[
            CandidateFinding(
                worker="research-sights",
                task="sights",
                claims={"hours": hours},
                name_as_returned="Zamek",
                on=[THURSDAY],
                schedule_applies_to=periods,
            )
            for hours, periods in findings
        ],
    )


def test_a_claim_with_a_schedule_is_read_for_another_date_without_new_research():
    castle = _castle((_hours("Nov-Mar Tu-Su 10:00-17:00"), []))

    assert claim_for(castle, "hours", SATURDAY).schedule == "Nov-Mar Tu-Su 10:00-17:00"
    assert claim_for(castle, "hours", SATURDAY).status == "lead"


def test_a_one_date_claim_or_a_date_outside_its_schedule_is_unknown():
    assert claim_for(_castle((_hours(), [])), "hours", SATURDAY) is None
    seasonal = _castle((_hours("Nov-Mar Tu-Su 10:00-17:00"), []))
    assert claim_for(seasonal, "hours", dt.date(2027, 6, 5)) is None


def test_a_schedule_the_reader_cannot_read_is_unknown_on_another_date():
    castle = _castle((_hours("Nov-Mar Tu-Su 10:00-17:00; SH off"), []))
    assert claim_for(castle, "hours", SATURDAY) is None


def test_a_schedule_whose_source_states_a_period_excluding_the_date_is_unknown():
    castle = _castle((_hours("Tu-Su 10:00-17:00"), ["2026-11-01 to 2026-12-11"]))

    assert claim_for(castle, "hours", THURSDAY) is not None  # its own date's finding
    assert claim_for(castle, "hours", SATURDAY) is None
    assert claim_for(castle, "hours", dt.date(2026, 12, 1)).schedule == "Tu-Su 10:00-17:00"


def test_two_schedules_that_differ_on_a_date_are_a_contradiction():
    """D-76: a pass that disagrees is put to the rider, never settled by the newer."""
    castle = _castle(
        (_hours("Tu-Su 10:00-17:00", sources=("s2",)), []),
        (_hours("Tu-Su 10:00-15:00", sources=("s1",)), []),
    )

    found = claim_for(castle, "hours", SATURDAY)
    assert found.status == "contradicted"
    assert found.source_ids == ["s2", "s1"]


def test_a_schedule_is_the_hours_alone():
    with pytest.raises(ValidationError, match="hours' alone"):
        Candidate(
            name="Zamek",
            claims={"access": _hours("Mo-Su 09:00-17:00")},
        )


def test_the_merge_keeps_the_periods_a_schedule_rests_on():
    from gpx_to_trip.research_merge import merge_worker_results

    result = WorkerResult(
        worker="research-sights",
        task="sights",
        candidates=[
            Candidate(
                name="Zamek",
                osm_type="node",
                osm_id=5,
                claims={"hours": _hours("Nov-Mar Tu-Su 10:00-17:00")},
            )
        ],
        sources=[
            Source(
                id="s1",
                title="Zamek - visiting",
                tier="official",
                applies_to="--11-01/--03-31",
            )
        ],
    )

    merge = merge_worker_results([result], [], [_place(1.0, "attraction", osm_id=5)])

    assert merge.candidates[0].findings[0].schedule_applies_to == ["--11-01/--03-31"]
