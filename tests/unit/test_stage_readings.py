"""What a proposal says about its variants: windows, spare time, daylight and the summary."""

from __future__ import annotations

from datetime import date, time

import pytest
from helpers.place_helpers import _place
from helpers.stage_helpers import _pins

from gpx_to_trip.constants.places import CATEGORIES
from gpx_to_trip.models.request import DailyLimits, Stretch, TripRequest
from gpx_to_trip.models.stop_candidates import (
    PlaceResolution,
    PositionResolution,
    StopCandidate,
    StopReading,
    UnresolvedResolution,
)
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.stage.outline import outline
from gpx_to_trip.stage.proposal import DaySchedules, propose_variants
from gpx_to_trip.stage.readings import (
    days_beyond_split,
    route_windows,
    spare_time,
    summary_issues,
    with_daylight,
)
from gpx_to_trip.types.pacing import SpeedModel, TripPacing
from gpx_to_trip.types.places import Discovered, Place
from gpx_to_trip.types.route import ViewBin
from gpx_to_trip.types.stops import StopContext
from gpx_to_trip.utils.geo import Point, elevation_profile, elevation_stats

PACING = TripPacing(speed=SpeedModel(avg_speed_kmh=20.0))


def _view(length_km: int, overnight: dict[int, int] | None = None, ascent=10.0) -> list[ViewBin]:
    """One bin per kilometre; ``overnight`` maps a bin's start km to its candidates."""
    overnight = overnight or {}
    return [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=ascent(km) if callable(ascent) else ascent,
            counts={"overnight": overnight.get(km, 0)},
            riding_min=3.0,
            overnight_offset_m=200.0 if overnight.get(km) else None,
        )
        for km in range(length_km)
    ]


def _request(**limits) -> TripRequest:
    days = limits.pop("days", None)
    return TripRequest(
        title="Test",
        track="t.gpx",
        default_start_time=time(9, 0),
        start_date=date(2026, 6, 12),
        days=days,
        limits=DailyLimits(**limits),
    )


def _candidate(line: str, at_km: float, minutes=None, resolved: bool = True):
    outcome = (
        PlaceResolution(
            osm_type="node", osm_id=1, category="attraction", at_km=at_km, offset_m=50.0
        )
        if resolved
        else UnresolvedResolution(reason="nothing found")
    )
    return StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(
            field="mandatory_stops", line=line, name=line, kind="attraction", minutes=minutes
        ),
        outcome=outcome,
    )


def _one_day(limit_h=None, ascent=10.0):
    request = _request(max_day_duration_h=limit_h)
    (variant,) = propose_variants(DaySchedules(_view(60, ascent=ascent), request, PACING), [1])
    return variant, request


def _whole_day_h() -> float:
    variant, _ = _one_day()
    return variant.days[0].schedule["total_time_h"]


def _clock_minutes(clock: str) -> int:
    hour, minute = clock.split(":")
    return int(hour) * 60 + int(minute)


def _discovered(*places: Place) -> Discovered:
    return Discovered(
        places=list(places),
        radius_m={p.category: CATEGORIES[p.category].radius_m for p in places},
        source_ids={p.category: [f"osm-{p.category}-1"] for p in places},
    )


def _food(at_km: float, osm_id: int, **overrides) -> Place:
    return _place(at_km, "food", osm_id, **overrides)


def _ZMIGROD(km: float) -> tuple[float, float]:
    return 51.47, 16.91


def _asking(limits: DailyLimits) -> TripRequest:
    """A request holding only ``limits``, the trip's: what spare_time reads a day's from."""
    return TripRequest(title="T", track="t.gpx", default_start_time="09:00", limits=limits)


def test_room_of_a_buffer_or_more_is_put_to_the_rider():
    whole = _whole_day_h()
    variant, request = _one_day(limit_h=whole + 2 * PACING.buffer_h)

    (entry,) = spare_time(variant, request)

    assert entry["outcome"] == "ask"
    assert entry["room_minutes"] == round(2 * PACING.buffer_h * 60)
    assert entry["buffer_minutes"] == round(PACING.buffer_h * 60)
    # The deadline is the day's start plus the limit, on the clock.
    assert entry["deadline"] is not None
    assert entry["day_end_time"] == variant.days[0].schedule["day_end_time"]


def test_room_under_a_buffer_is_only_suggested():
    whole = _whole_day_h()
    variant, request = _one_day(limit_h=whole + 0.5 * PACING.buffer_h)

    (entry,) = spare_time(variant, request)

    assert entry["outcome"] == "suggest"


def test_the_room_is_measured_with_the_buffer_included():
    # A day that fits only without its buffer has no room: its figure kept, no windows.
    whole = _whole_day_h()
    variant, request = _one_day(limit_h=whole - 0.5 * PACING.buffer_h)

    (entry,) = spare_time(variant, request)

    assert entry["outcome"] == "none"
    assert entry["room_minutes"] == -round(0.5 * PACING.buffer_h * 60)
    assert entry["windows"] == []
    assert entry["deadline_source"] == {"field": "max_day_duration_h", "from": "trip"}


def test_a_finish_time_is_the_deadline_the_room_is_measured_to():
    """A recorded run: 15:00 read from 08:20 made the room 20 minutes short (D-74)."""
    variant, _ = _one_day()
    schedule = variant.days[0].schedule
    end = time.fromisoformat(schedule["day_end_time"])
    finish = time(end.hour + 2, end.minute)

    (entry,) = spare_time(variant, _asking(DailyLimits(max_finish_time=finish)))

    assert entry["deadline"] == finish.isoformat(timespec="minutes")
    assert entry["room_minutes"] == 120
    assert entry["outcome"] == "ask"


def test_a_preferred_finish_alone_is_a_deadline():
    """Run 2: a soft 17:00 with the day ending 15:14 gave an empty spare_time (D-68)."""
    variant, _ = _one_day()
    end = time.fromisoformat(variant.days[0].schedule["day_end_time"])
    finish = time(end.hour + 2, end.minute)

    (entry,) = spare_time(variant, _asking(DailyLimits(preferred_finish_time=finish)))

    assert entry["deadline"] == finish.isoformat(timespec="minutes")
    assert (entry["room_minutes"], entry["outcome"]) == (120, "ask")


def test_the_nearest_of_the_three_deadlines_is_read():
    """Preferred, maximum and the duration limit, the nearest whichever it is (D-68)."""
    variant, _ = _one_day()
    schedule = variant.days[0].schedule
    end = time.fromisoformat(schedule["day_end_time"])
    start = time.fromisoformat(schedule["start_time"])
    hours = (end.hour - start.hour) + (end.minute - start.minute) / 60.0

    nearest = {
        "preferred": DailyLimits(
            preferred_finish_time=time(end.hour + 1, end.minute),
            max_finish_time=time(end.hour + 3, end.minute),
            max_day_duration_h=hours + 2.0,
        ),
        "max": DailyLimits(
            preferred_finish_time=time(end.hour + 3, end.minute),
            max_finish_time=time(end.hour + 1, end.minute),
        ),
        "duration": DailyLimits(
            preferred_finish_time=time(end.hour + 3, end.minute),
            max_day_duration_h=hours + 1.0,
        ),
    }
    for limits in nearest.values():
        (entry,) = spare_time(variant, _asking(limits))
        assert entry["room_minutes"] == 60, limits


def test_no_finish_and_no_duration_is_no_deadline_not_no_room():
    """The first multi-day run read an empty spare_time as no room, sunset 6 h away (D-68)."""
    variant, request = _one_day()

    (entry,) = spare_time(variant, request)

    assert entry["outcome"] == "no_deadline"
    assert entry["room_minutes"] is None
    assert entry["deadline"] is None and entry["deadline_source"] is None
    assert entry["day_end_time"] == variant.days[0].schedule["day_end_time"]


def test_each_day_names_its_deadlines_source_and_the_minutes_agreed():
    """Day 1 its own finish, day 2 the trip's duration; day 1's agreement with its words."""
    request = TripRequest.model_validate(
        {
            **_request(max_day_duration_h=12.0, days=2).model_dump(),
            "mandatory_stops": ["Castle, 20 min"],
            "day_terms": {
                "1": {
                    "limits": {"max_finish_time": "16:00"},
                    "spare_time_taken": [
                        {"minutes": 20, "stated": "yes, 20 min", "lines": ["Castle, 20 min"]}
                    ],
                }
            },
        }
    )
    (variant,) = propose_variants(
        DaySchedules(
            _view(120, {59: 2}), request, PACING, pins=_pins(_view(120, {59: 2}), {1: 60.0})
        ),
        [2],
    )

    first, second = spare_time(variant, request)

    assert first["deadline_source"] == {"field": "max_finish_time", "from": "day"}
    assert first["deadline"] == "16:00"
    assert [(a["minutes"], a["stated"]) for a in first["agreed"]] == [(20.0, "yes, 20 min")]
    assert second["deadline_source"] == {"field": "max_day_duration_h", "from": "trip"}
    assert second["agreed"] == []


def test_civil_dusk_is_on_every_entry_where_the_day_has_it():
    variant, request = _one_day()
    known = variant.model_copy(
        update={
            "days": [
                variant.days[0].model_copy(
                    update={
                        "schedule": {
                            **variant.days[0].schedule,
                            "daylight": {"known": True, "civil_dusk": "21:41"},
                        }
                    }
                )
            ]
        }
    )

    assert spare_time(known, request)[0]["civil_dusk"] == "21:41"
    assert spare_time(variant, request)[0]["civil_dusk"] is None


def test_the_near_miss_is_reported_with_its_figure():
    """82 km against an 80 km limit: the variant stands, the call says by how much."""
    request = _request(max_distance_km=80.0, days=1)
    variants = propose_variants(DaySchedules(_view(82), request, PACING), [1])
    (issue,) = summary_issues(variants, request, [1])

    assert variants[0].meets_hard_limits is False
    assert issue.code == "no_variant_meets_hard_limits" and issue.severity == "error"
    assert issue.detail["closest"]["limit_name"] == "max_distance_km"
    assert issue.detail["closest"]["actual"] == pytest.approx(82.0)
    assert "82 against 80" in issue.message


def test_a_time_miss_puts_an_unstated_buffer_first_and_a_figure_miss_does_not():
    """12-23: «ask the rider whether the limit or the day count is the one to change» led
    to a rider's stop trimmed first, against procedure §4's order (D-60)."""
    late = _request(max_finish_time=time(12, 0), days=1)
    (time_miss,) = summary_issues(
        propose_variants(DaySchedules(_view(82), late, PACING), [1]), late, [1]
    )
    far = _request(max_distance_km=80.0, days=1)
    (figure_miss,) = summary_issues(
        propose_variants(DaySchedules(_view(82), far, PACING), [1]), far, [1]
    )

    order = ("a buffer they did not state first", "their own stops' minutes", "the limit")
    found = [time_miss.message.index(part) for part in order]
    assert found == sorted(found)
    assert "buffer" not in figure_miss.message
    assert "another split or day count" in figure_miss.message


def test_a_finish_miss_is_named_as_the_closest():
    """Every variant past 12:00 carried `closest: null` and no miss in its message."""
    request = _request(max_finish_time=time(12, 0), days=1)
    variants = propose_variants(DaySchedules(_view(82), request, PACING), [1])
    (issue,) = summary_issues(variants, request, [1])

    closest = issue.detail["closest"]
    assert issue.code == "no_variant_meets_hard_limits"
    assert (closest["limit_name"], closest["limit"]) == ("max_finish_time", "12:00")
    assert closest["over_min"] > 0
    assert f"ending {closest['actual']} against 12:00, {closest['over_min']} min over" in (
        issue.message
    )


def test_some_variants_breaking_a_limit_warn():
    view = _view(150, {59: 2, 99: 2})  # at 85: 60+90 breaks; 60+40+50 fits
    request = _request(max_distance_km=85.0)
    two = propose_variants(DaySchedules(view, request, PACING, pins=_pins(view, {1: 60.0})), [2])
    three = propose_variants(
        DaySchedules(view, request, PACING, pins=_pins(view, {1: 60.0, 2: 100.0})), [3]
    )
    issues = summary_issues([*three, *two], request, [2, 3])

    assert [v.meets_hard_limits for v in [*three, *two]] == [True, False]
    assert [i.code for i in issues] == ["variants_break_hard_limits"]


def test_an_unpinned_split_is_the_riders_to_pin_and_said_when_none_meets_the_limits():
    """D-103: no variant over more than one day until pinned; the outline is the answer."""
    view = _view(150, {59: 2, 99: 2})
    fits = outline(DaySchedules(view, _request(max_distance_km=85.0), PACING), [3])
    breaks = outline(DaySchedules(view, _request(max_distance_km=70.0), PACING), [2])

    request = _request(max_distance_km=85.0)
    assert [i.code for i in summary_issues([], request, [3], outline=fits)] == ["split_to_pin"]
    assert [i.code for i in summary_issues([], request, [2], outline=breaks)] == [
        "split_to_pin",
        "no_split_meets_hard_limits",
    ]


@pytest.mark.parametrize("pacing", [PACING, TripPacing()], ids=["average", "default"])
@pytest.mark.parametrize("missing", [range(12), range(20, 35), range(52, 61), range(61)])
def test_a_gap_in_elevation_is_flat_and_the_day_is_timed_one_way(missing, pacing):
    """D-09: the last arrival is the riding's end, and every limit is read on the one profile."""
    points = [
        Point(50.0 + i * 0.009, 16.0, None if i in missing else 100.0 + (i % 13) * 30)
        for i in range(61)
    ]
    profile = elevation_profile(points)
    view = [
        ViewBin(
            from_km=b.from_km,
            to_km=b.to_km,
            ascent_m=b.ascent_m,
            counts={},
            riding_min=0.0,
            overnight_offset_m=None,
        )
        for b in profile.bins
    ]
    line = "a look around at the end"
    visit = StopCandidate(
        candidate_id=candidate_id("mandatory_stops", line),
        reading=StopReading(field="mandatory_stops", line=line, kind="attraction", minutes=15),
        outcome=PositionResolution(at_km=view[-1].to_km),
    )
    request = _request(max_ascent_m=2000.0, max_day_duration_h=16.0)

    variant = propose_variants(
        DaySchedules(view, request, pacing, [visit], StopContext(Discovered([], {}, {}))), [1]
    )[0]

    day = variant.days[0]
    assert day.ascent_m == pytest.approx(elevation_stats(points).ascent_m)
    arrived = day.stops[-1].arrival
    ends = day.schedule["end_arrival"]
    assert abs(_clock_minutes(arrived) - _clock_minutes(ends)) <= 1
    assert variant.meets_hard_limits is True
    assert spare_time(variant, request)[0]["room_minutes"] is not None


def test_the_summary_names_what_nothing_can_place_or_bound():
    lost = _candidate("lunch in Bielawa", 0.0, resolved=False)
    request = _request()
    variants = propose_variants(DaySchedules(_view(60), request, PACING, candidates=[lost]), [1])

    codes = {i.code for i in summary_issues(variants, request, [1, 2, 3], [lost])}
    assert codes == {"day_count_unbounded", "stage_constraint_unplaced"}


def test_no_split_at_all_is_an_error_naming_the_day_counts():
    (issue,) = summary_issues([], _request(preferred_distance_km=50.0), [3])
    assert issue.code == "no_stage_variant" and issue.severity == "error"


def test_the_route_lists_its_windows_once_with_their_strength():
    view = _view(80)
    for b in view:
        b.counts["food"] = 4  # a background of about 4.1 per occupied kilometre
    view[30].counts["food"] = 7  # a weak cluster on day 1: enough for an hour, ratio 1.7
    view[70].counts["food"] = 12  # a strong one on day 2: ratio 2.9
    view[49].counts["overnight"] = 2
    view[49] = ViewBin(**{**view[49].__dict__, "overnight_offset_m": 200.0})
    context = StopContext(_discovered(_food(30.5, 1)))
    variant = propose_variants(
        DaySchedules(view, _request(), PACING, context=context, pins=_pins(view, {1: 50.0})), [2]
    )[0]
    windows = route_windows(view, context.discovered)

    def passed(day):
        return [
            w
            for w in windows
            if w.category == "food" and w.from_km < day.end_km and w.to_km > day.start_km
        ]

    first, second = variant.days
    (weak,) = passed(first)
    (strong,) = passed(second)
    assert weak.peak_ratio < 2.0 < strong.peak_ratio  # both kept; the reader weighs them
    assert strong.count >= 12
    assert strong.source_ids == ["osm-food-1"]
    assert not [w for w in windows if w.category == "overnight"]
    # Stored once on the proposal, not per day of every variant.
    assert "windows" not in variant.day_characteristics[0].model_dump()


def test_the_suns_times_are_unknown_without_a_zone_a_date_or_a_track():
    (variant,) = propose_variants(DaySchedules(_view(60), _request(), PACING), [1])

    no_zone = with_daylight(variant, _request(), _ZMIGROD).days[0].schedule["daylight"]
    assert no_zone == {"known": False, "reason": no_zone["reason"]}
    assert "time_zone" in no_zone["reason"]

    zoned = _request().model_copy(update={"stretches": [Stretch(time_zone="Europe/Warsaw")]})
    no_track = with_daylight(variant, zoned, None).days[0].schedule["daylight"]
    assert "track" in no_track["reason"]

    undated = zoned.model_copy(update={"start_date": None})
    no_date = with_daylight(variant, undated, _ZMIGROD).days[0].schedule["daylight"]
    assert "start_date" in no_date["reason"]


def test_a_settlement_names_a_window_and_never_makes_one():
    """D-83: a label category is left out of route_windows."""
    dense = {"food": 6, "settlement": 6}
    view = [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=10.0,
            counts=dense if 20 <= km < 23 else {"food": 0, "settlement": 0},
            riding_min=3.0,
            overnight_offset_m=None,
        )
        for km in range(60)
    ]
    found = route_windows(view, Discovered(places=[], radius_m={}, source_ids={}))

    assert {w.category for w in found} == {"food"}


def test_a_window_is_called_by_the_settlement_in_it_and_unlabelled_where_none_was_searched():
    """D-83: the label is span membership; not searched is None, not no town."""
    view = [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=10.0,
            counts={"food": 6} if 20 <= km < 23 else {"food": 0},
            riding_min=3.0,
            overnight_offset_m=None,
        )
        for km in range(60)
    ]
    town = _place(21.5, "settlement", 9, name="Bielawa", tags={"place": "town"})
    bar = _food(21.2, 1, name="Bar")
    searched = Discovered(
        places=[town, bar],
        radius_m={"food": 1200.0, "settlement": 1500.0},
        source_ids={},
    )

    (window,) = route_windows(view, searched)
    assert window.settlements == ["Bielawa"]
    assert window.near["food"].count == 1 and window.near["food"].names == ["Bar"]
    assert "settlement" not in window.near

    unsearched = Discovered(places=[bar], radius_m={"food": 1200.0}, source_ids={})
    (window,) = route_windows(view, unsearched)
    assert window.settlements is None


def test_a_days_room_lists_its_labelled_windows_the_one_it_ends_in_first():
    """Decision 7: the agent proposes "20 min in Pieszyce" against the room listed."""
    dense = {range(20, 23), range(50, 53)}
    view = [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=10.0,
            counts={"food": 6 if any(km in r for r in dense) else 0},
            riding_min=3.0,
            overnight_offset_m=None,
        )
        for km in range(60)
    ]
    context = StopContext(
        Discovered(
            places=[
                _place(21.5, "settlement", 9, name="Bielawa", tags={"place": "town"}),
                _place(51.5, "settlement", 10, name="Pieszyce", tags={"place": "town"}),
                _food(21.2, 1, name="Bar"),
                _food(51.2, 2, name="Bistro"),
            ],
            radius_m={"food": 1200.0, "settlement": 1500.0},
            source_ids={},
        )
    )
    request = _request(max_day_duration_h=10.0)
    variant = next(
        v
        for v in propose_variants(DaySchedules(view, request, PACING, context=context), [1])
        if not v.area_based
    )

    (entry,) = spare_time(variant, request)

    assert entry["outcome"] == "ask"
    assert [w["label"] for w in entry["windows"]] == ["Pieszyce", "Bielawa"]
    assert entry["windows"][0]["categories"] == ["food"]


def test_a_place_the_rider_picked_for_research_that_no_stop_takes_is_read_with_its_cost():
    """D-67: an addition holds for research; a stop there is the rider's yes, priced by code."""
    from types import SimpleNamespace

    from gpx_to_trip.models.plan import DayPlan
    from gpx_to_trip.models.stops import PlaceInside, PlannedStop, StopPlacement
    from gpx_to_trip.variants import research_pick_readings

    palace = _place(12.0, "attraction", 1, name="Pałac", offset_m=300.0)
    taken = _place(14.0, "attraction", 2, name="Zamek")
    elsewhere = _place(80.0, "attraction", 3, name="Poza dniem")
    stop = PlannedStop(
        name="Zamek",
        kind="attraction",
        at_km=14.0,
        placement=StopPlacement(placed_by="decision", place_ref="node/2"),
    )
    day = DayPlan(day=1, start_km=0.0, end_km=60.0, distance_km=60.0, stops=[stop])
    variant = SimpleNamespace(days=[day])
    picks = {"node/1": 25.0, "node/2": None, "node/3": None, "node/9": None}

    found = research_pick_readings(
        variant, PACING, Discovered([palace, taken, elsewhere], 500.0, {}), picks
    )

    (reading,) = found
    assert reading["reading"] == "research_pick"
    assert (reading["day"], reading["place"], reading["name"]) == (1, "node/1", "Pałac")
    # 300 m out and back at the flat pace; the minutes are research's, never a default.
    assert reading["detour_min"] == pytest.approx(
        2 * 0.3 / PACING.speed.detour_speed_kmh * 60, abs=0.1
    )
    assert reading["minutes"] == 25.0
    unpriced = research_pick_readings(
        variant, PACING, Discovered([palace], 500.0, {}), {"node/1": None}
    )
    assert unpriced[0]["minutes"] is None
    # One listed to see during a stop has its stop (D-83).
    stop.places = [PlaceInside(ref="node/1", called="The palace")]
    assert not research_pick_readings(variant, PACING, Discovered([palace], 500.0, {}), picks)


def test_a_days_values_beyond_a_split_are_named_with_the_counts_without_it():
    request = TripRequest(
        title="T",
        track="t.gpx",
        default_start_time=time(9, 0),
        day_terms={
            2: {"start_time": "08:00"},
            3: {"limits": {"max_finish_time": "19:00"}},
        },
    )
    issues = days_beyond_split(request, [2, 3, 4])
    assert [(i.code, i.detail["day"], i.detail["counts_without"]) for i in issues] == [
        ("day_terms_beyond_split", 3, [2])
    ]
    assert issues[0].severity == "warning"
    assert "splits of 3 days or more only" in issues[0].message
    assert "max_finish_time 19:00:00" in issues[0].message
    (alone,) = days_beyond_split(request, [2])
    assert "no split weighed here" in alone.message
    assert days_beyond_split(request, [3]) == []
    assert days_beyond_split(request, []) == []


def test_a_days_agreement_is_named_by_the_riders_figure_or_as_proposed():
    """D-68: a figure is summed only where the rider gave one; an «ok» has none."""
    lines = ["5 min at the mill", "10 min at the park"]
    request = TripRequest(
        title="T",
        track="t.gpx",
        default_start_time=time(9, 0),
        mandatory_stops=lines,
        day_terms={
            3: {
                "spare_time_taken": [
                    {"minutes": 30, "stated": "up to 30 min", "lines": lines[:1]},
                    {"stated": "ok, add it", "lines": lines[1:]},
                ]
            }
        },
    )
    (issue,) = days_beyond_split(request, [2])
    assert "30 min of spare time agreed, spare time agreed as proposed" in issue.message
