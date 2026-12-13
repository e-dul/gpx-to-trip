"""§4: how many days, and where each day ends (D-57)."""

from __future__ import annotations

from datetime import date, time

import pytest

from gpx_to_trip.day_split import day_ends, limit_miss, offered_counts, starting_split
from gpx_to_trip.models.request import DailyLimits, TripRequest
from gpx_to_trip.models.stages import StageArea
from gpx_to_trip.types.route import DayFit, ViewBin


def _view(length_km: int) -> list[ViewBin]:
    return [
        ViewBin(
            from_km=float(km),
            to_km=float(km + 1),
            ascent_m=0.0,
            counts={},
            riding_min=3.0,
            overnight_offset_m=None,
        )
        for km in range(length_km)
    ]


def _area(night_km: float, candidates: int = 1, width: float = 1.0) -> StageArea:
    return StageArea(
        area_id=f"area-km{night_km - width:g}",
        from_km=night_km - width,
        to_km=night_km,
        night_km=night_km,
        candidates=candidates,
        isolated=width == 1.0,
    )


def _ends(*areas: StageArea) -> list[tuple[int, StageArea]]:
    """Each area's night as the bin index its day ends after, on 1 km bins from km 0."""
    return [(int(area.night_km) - 1, area) for area in areas]


def _assess(max_km: float | None = None):
    """A day's distance from its bins; its excess over ``max_km``, the only limit."""

    def assess(before: int, end: int, day: int, last: bool) -> DayFit:
        distance = float(end - before)
        over = (distance - max_km) / max_km if max_km and distance > max_km else 0.0
        miss = (
            {"limit_name": "max_distance_km", "limit": max_km, "actual": distance, "excess": over}
            if over
            else None
        )
        return DayFit(distance_km=distance, excess=over, miss=miss)

    return assess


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


def test_an_area_holding_the_routes_start_or_end_is_no_night():
    """A day ending in the area it starts in is no day (the one-kilometre day)."""
    view = _view(100)
    start = StageArea(
        area_id="area-km0", from_km=0.0, to_km=2.0, night_km=1.0, candidates=5, isolated=False
    )
    end = StageArea(
        area_id="area-km98", from_km=98.0, to_km=100.0, night_km=99.0, candidates=5, isolated=False
    )

    ends = day_ends(view, [start, _area(50.0), end])

    assert [(index, area.night_km) for index, area in ends] == [(49, 50.0)]


def test_the_starting_split_has_the_smallest_longest_miss_of_the_preferred_distance():
    """180 km in 3 days at 70: every split's misses sum to 30, and 60/60/60 misses by 10 at most."""
    ends = _ends(_area(60.0), _area(70.0), _area(120.0), _area(140.0))

    split = starting_split(ends, 179, 3, _assess(), lambda _day: 70.0)

    assert split.ends == (59, 119)
    assert split.meets_hard_limits is True and split.miss is None


def test_a_full_tie_goes_to_the_nights_with_more_places_to_stay():
    """59/61 and 61/59 miss 60 by the same: the night holding more places wins (D-57)."""
    ends = _ends(_area(59.0, candidates=1), _area(61.0, candidates=9))

    split = starting_split(ends, 119, 2, _assess(), lambda _day: 60.0)

    assert split.ends == (60,)


def test_the_hard_limits_come_before_the_preferred_distance():
    """120 km, preferred 40, at most 70: a night at 40 is closer but leaves an 80 km day."""
    ends = _ends(_area(40.0), _area(60.0))

    split = starting_split(ends, 119, 2, _assess(max_km=70.0), lambda _day: 40.0)

    assert split.ends == (59,)
    assert split.meets_hard_limits is True


def test_where_no_split_meets_the_limits_the_closest_miss_is_named():
    ends = _ends(_area(91.0))

    split = starting_split(ends, 169, 2, _assess(max_km=80.0), lambda _day: 85.0)

    assert split.ends == (90,)
    assert split.meets_hard_limits is False
    assert split.miss == {
        "day": 1,
        "limit_name": "max_distance_km",
        "limit": 80.0,
        "actual": 91.0,
        "excess": pytest.approx(11 / 80),
    }


def test_a_count_with_too_few_nights_has_no_split():
    assert starting_split(_ends(_area(50.0)), 149, 3, _assess(), lambda _day: 50.0) is None


def test_a_fixed_count_meeting_the_limits_is_the_only_one_offered():
    ends = _ends(_area(60.0), _area(120.0))
    counts, ruled_out = offered_counts(
        _request(days=3, max_distance_km=80.0), 180.0, ends, 179, _assess(80.0)
    )
    assert (counts, ruled_out) == ([3], [])


def test_a_fixed_count_no_split_meets_is_offered_with_the_smallest_one_that_does():
    ends = _ends(_area(60.0), _area(120.0))
    counts, _ = offered_counts(
        _request(days=2, max_distance_km=80.0), 180.0, ends, 179, _assess(80.0)
    )
    assert counts == [2, 3]


def test_counts_run_from_the_smallest_meeting_the_limits_to_the_preferred_count_plus_one():
    ends = _ends(*(_area(float(km)) for km in range(40, 180, 20)))
    counts, ruled_out = offered_counts(
        _request(max_distance_km=80.0, preferred_distance_km=50.0), 180.0, ends, 179, _assess(80.0)
    )

    assert counts == [3, 4, 5]  # the smallest meeting 80 km, to ceil(180 / 50) + 1, at most four
    assert [(r.count, r.miss["limit_name"]) for r in ruled_out] == [
        (1, "max_distance_km"),
        (2, "max_distance_km"),
    ]


def test_a_stretch_no_day_can_ride_rules_out_every_count():
    """Nights at 30 and 130: the 100 km between them breaks 80 km in any split."""
    ends = _ends(_area(30.0), _area(130.0))
    counts, ruled_out = offered_counts(
        _request(max_distance_km=80.0, preferred_distance_km=60.0), 160.0, ends, 159, _assess(80.0)
    )

    assert counts == [3, 4]  # the preferred distance's count, each split the closest miss
    assert ruled_out == []


def test_a_request_bounding_nothing_tries_a_few_counts():
    counts, ruled_out = offered_counts(_request(), 170.0, [], 169, _assess())
    assert (counts, ruled_out) == ([1, 2, 3], [])


def test_a_missed_finish_is_measured_in_hours_and_quoted_as_clock_times():
    violation = {
        "code": "max_finish_exceeded",
        "detail": {
            "limit": "15:00",
            "actual": "15:30",
            "window_h": 6.0,
            "whole_day_h": 6.5,
            "over_min": 30,
        },
    }
    assert limit_miss(violation) == {
        "limit_name": "max_finish_time",
        "limit": "15:00",
        "actual": "15:30",
        "excess": pytest.approx(0.5 / 6.0, abs=1e-4),
        "over_min": 30,
    }
    assert limit_miss({"code": "preferred_distance_exceeded", "detail": {}}) is None


def test_each_day_is_measured_from_its_own_preferred_distance():
    from gpx_to_trip.day_split import bounded, day_targets
    from gpx_to_trip.models.request import TripRequest

    request = TripRequest(
        title="T",
        track="t.gpx",
        default_start_time="09:00",
        limits={"preferred_distance_km": 60.0},
        day_terms={3: {"limits": {"preferred_distance_km": 30.0}}},
    )
    target = day_targets(request, 150.0, 3)
    assert [target(day) for day in (1, 2, 3)] == [60.0, 60.0, 30.0]

    unstated = TripRequest(
        title="T",
        track="t.gpx",
        default_start_time="09:00",
        day_terms={2: {"limits": {"max_distance_km": 50.0}}},
    )
    share = day_targets(unstated, 150.0, 3)
    assert [share(day) for day in (1, 2, 3)] == [50.0, 50.0, 50.0]
    assert bounded(unstated)
