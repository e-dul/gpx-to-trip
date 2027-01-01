"""The report's content core: the plan read into data, each stop once, nothing internal (§9)."""

from __future__ import annotations

import dataclasses
import re
from datetime import date, datetime
from typing import Any

from helpers.paths import FIXTURES
from helpers.report_helpers import content, written_plan

from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.models.plan import DayPlan, Plan, VerificationTask
from gpx_to_trip.models.research import ClaimFinding, MergedCandidate, MergedCandidates
from gpx_to_trip.models.sources import Source
from gpx_to_trip.models.stops import PlaceInside, PlannedStop
from gpx_to_trip.report.content import day_contents, failed_searches, not_searched
from gpx_to_trip.report.markdown import day_lines
from gpx_to_trip.report.profile import profile_svg
from gpx_to_trip.types.report import Metadata


def test_the_pass_says_what_it_did_not_search_and_what_failed_apart():
    """D-35, D-84: unknown along the route, read from the pass's own status."""
    document = {
        "categories": {
            "overnight": {"status": "not_searched"},
            "food": {"status": "ok"},
            "rest": {"status": "failed"},
            "settlement": {"status": "empty"},
        }
    }

    assert [name for name, _ in not_searched(document)] == ["overnight"]
    assert [name for name, _ in failed_searches(document)] == ["rest"]


def test_each_stop_is_one_row_with_the_plans_own_arrival_and_minutes():
    (day,) = day_contents(written_plan())

    assert [(r.arrival, r.minutes) for r in day.stops] == [
        ("09:00", 30),
        ("10:46", 25),
        ("12:30", 20),
        ("14:45", 40),
    ]
    # Before and after the riding is the schedule's off-ride window, read.
    assert [r.riding for r in day.stops] == ["before", "during", "during", "after"]
    assert [r.minutes_class for r in day.stops] == [
        "user-provided",
        "source-reported",
        "estimated",
        "user-provided",
    ]
    # An official page with no period cannot verify the day (D-29).
    assert (day.stops[1].verdict, day.stops[1].tiers) == ("untestable", ("official",))
    assert (day.stops[2].verdict, day.stops[2].tiers) == (None, ())  # a rule's stop claims nothing
    # The riding ends at the buffer-free arrival, the day once, its buffer and evening included.
    assert (day.riding_ends, day.finish_time, day.day_end_time) == ("14:45", "14:55", "16:30")
    assert day.limits.max_distance_km == 80


def test_a_position_stop_keeps_its_name_and_says_it_is_a_position():
    plan = written_plan()
    stops = plan.days[0].stops
    stops[3] = stops[3].model_copy(
        update={"name": "Świdnica", "resolution": "position", "town": "Świdnica"}
    )

    (day,) = day_contents(plan)

    assert (day.stops[3].name, day.stops[3].position, day.stops[3].kind) == (
        "Świdnica",
        True,
        "other",
    )
    assert day.stops[3].settlement == "Świdnica"
    assert not day.stops[1].position


def test_a_position_named_by_its_subject_is_called_by_it_and_never_as_a_town():
    """Run 20261221T143734Z: a hill named by the reading read «Sightseeing in» it, as a town."""
    plan = written_plan()
    stops = plan.days[0].stops
    hill = {"name": "Window Rock", "resolution": "position", "settlements": ["Example Hamlet"]}
    stops[3] = stops[3].model_copy(update=hill)

    (day,) = day_contents(plan)

    assert (day.stops[3].position, day.stops[3].settlement) == (False, None)


def test_a_town_position_saved_before_its_town_was_recorded_is_still_a_town():
    plan = written_plan()
    stops = plan.days[0].stops
    old = {"name": "Millbrook", "resolution": "position", "settlements": ["Millbrook"]}
    stops[3] = stops[3].model_copy(update=old)

    (day,) = day_contents(plan)

    assert (day.stops[3].position, day.stops[3].settlement) == (True, "Millbrook")


def test_each_researched_stop_carries_the_checks_verdict():
    """D-29: a lead reaches the report as one, read where the check reads it."""
    official = Source(
        id="op",
        title="Operator",
        tier="official",
        retrieved_at=datetime(2026, 11, 1, 12, 0),
        applies_to="2026-11-05",
    )
    osm = Source(id="osm-1", title="Overpass query", tier="crowd_sourced")
    stops = [
        PlannedStop(name="Zamek", kind="attraction", at_km=12.0, source_ids=["op"]),
        PlannedStop(name="Sklep", kind="resupply", at_km=30.0, source_ids=["osm-1"]),
        PlannedStop(name="Rest stop", kind="rest", at_km=20.0, derived=True),
    ]
    plan = Plan.model_validate(
        {
            "title": "t",
            "request": {"title": "t", "track": "t.gpx", "default_start_time": "09:00"},
            "days": [
                DayPlan(
                    day=1,
                    date=date(2026, 11, 5),
                    start_km=0.0,
                    end_km=60.0,
                    distance_km=60.0,
                    stops=stops,
                ).model_dump()
            ],
            "sources": [official.model_dump(), osm.model_dump()],
        }
    )

    researched = content(plan).researched

    assert [(s.name, s.verdict, s.tiers) for s in researched] == [
        ("Zamek", "verified", ("official",)),
        ("Sklep", "lead", ("crowd_sourced",)),
    ]


def test_a_plan_not_read_leaves_every_part_code_writes_unset():
    unread = content(None, {"categories": {"water": {"status": "not_searched"}}})

    assert not unread.from_plan
    assert unread.days is unread.backups is unread.researched is unread.assumptions is None
    assert [name for name, _ in unread.register.not_searched] == ["water"]


# --- properties over the content -------------------------------------------------


def test_every_stop_is_in_the_content_once_with_the_plans_figures():
    plan = written_plan()

    built = content(plan)

    rows = [row for day in built.days for row in day.stops]
    stops = [stop for day in plan.days for stop in day.stops]
    assert len(rows) == len(stops)
    for row, stop in zip(rows, stops, strict=True):
        assert (row.name, row.arrival, row.at_km, row.minutes, row.detour_min) == (
            stop.name,
            stop.arrival,
            stop.at_km,
            stop.minutes,
            stop.detour_min,
        )
    for day, planned in zip(built.days, plan.days, strict=True):
        assert (day.distance_km, day.ascent_m) == (planned.distance_km, planned.ascent_m)
        assert day.riding_ends in (planned.schedule["end_arrival"], None)
        assert day.day_end_time == planned.schedule["day_end_time"]


def _strings(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return [s for f in dataclasses.fields(value) for s in _strings(getattr(value, f.name))]
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, (list, tuple)):
        return [s for v in value for s in _strings(v)]
    return []


def test_nothing_internal_is_held_outside_the_metadata():
    """§9: no run id, no path, no id of a requirement or a decision, no source id."""
    built = content(
        written_plan(),
        metadata=Metadata("20261215T133834Z-multi-day", 3, "plans/plan-v3.json", ("x.json",)),
    )

    held = _strings(dataclasses.replace(built, metadata=None))

    for text in held:
        assert not re.search(r"\b[DRA]-\d", text), text
        assert "133834Z" not in text and "plans/" not in text and ".json" not in text, text
        assert "castle-official" not in text, text


def test_route_1s_track_with_no_height_from_km_20_to_40_is_named_and_drawn_dashed():
    """D-09 on route-1-elevation-missing's track: the day's line names the stretch, the profile dashes it."""
    inputs = FIXTURES / "scenarios" / "route-1-elevation-missing" / "inputs"
    part = load_track(inputs / "elevation-part.gpx").points
    none = load_track(inputs / "elevation-none.gpx").points

    report = content(written_plan(), track=part)
    bare = content(written_plan(), track=none)

    ((from_km, to_km),) = report.days[0].flat_km
    assert (round(from_km), round(to_km)) == (20, 40)
    assert report.maps[0].flat == ((1, from_km, to_km),)
    assert "km 20.0–40.0 has no height in the track and is counted flat" in "\n".join(
        day_lines(report)
    )
    svg = profile_svg(report.maps[0], "Height of the trip")
    assert 'stroke-dasharray="6,4"' in svg and "no height, counted flat" in svg
    # With no height at all, no profile, and the day says why.
    assert profile_svg(bare.maps[0], "Height of the trip") == ""
    assert "so the day has no height profile" in "\n".join(day_lines(bare))
    assert content(written_plan()).days[0].flat_km is None


def test_a_position_with_places_is_told_by_its_places_and_their_sources_are_registered():
    """D-83: the plan holds which places; the report reads what is known from the merge."""
    plan = written_plan()
    stop = plan.days[0].stops[2]
    plan.days[0].stops[2] = stop.model_copy(
        update={
            "name": "Olkusz",
            "kind": "attraction",
            "resolution": "position",
            "town": "Olkusz",
            "derived": False,
            "places": [PlaceInside(ref="way/1", called="Castle", name="Zamek")],
        }
    )
    plan.verification_tasks = [VerificationTask(day=1, stop="Olkusz", text="Look.")]
    access = ClaimFinding(status="lead", source_ids=["worker-1"], value="free")
    merged = MergedCandidates(
        candidates=[
            MergedCandidate(
                osm_type="way",
                osm_id=1,
                name="Zamek",
                claims_on={plan.days[0].date: {"access": access}},
            )
        ]
    )
    source = Source(
        id="worker-1", title="Castle page", url="https://example.org/z", tier="editorial"
    )

    built = content(plan, merged=merged, retrievals=[("research", source)])

    told = next(s for s in built.researched if s.places)
    assert (told.name, told.verdict, told.minutes) == ("Sightseeing in Olkusz", None, 20)
    assert told.places[0].access == access
    assert "Castle page" in {row.source.title for row in built.register.cited}
    assert built.days[0].stops[2].inside_count == 1
