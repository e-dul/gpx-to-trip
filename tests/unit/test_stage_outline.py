"""§4's outline: each count's starting split weighed, and each night's other areas (D-104)."""

from __future__ import annotations

import pytest
from helpers.place_helpers import _place
from helpers.stage_helpers import PACING, _pins, _request, _view
from pydantic import ValidationError

from gpx_to_trip.models.stages import AskedSplit, AskedSplits, NamedNight
from gpx_to_trip.route_table import overnight_areas
from gpx_to_trip.stage.outline import asked_splits, outline, outline_summary
from gpx_to_trip.stage.proposal import DaySchedules
from gpx_to_trip.types.places import Discovered
from gpx_to_trip.types.stops import StopContext

# Three single-bin areas, nights at km 50, 60 and 70 of 120.
VIEW = _view(120, {49: 2, 59: 2, 69: 2})


def test_a_line_per_count_over_one_holds_the_starting_split():
    request = _request(preferred_distance_km=60, max_distance_km=65)
    lines = outline(DaySchedules(VIEW, request, PACING), [1, 2, 3])

    assert [line.day_count for line in lines] == [2, 3]
    # Three days at 60 km: 50 / 20 / 50 has the smallest largest distance from it.
    assert [[d.to_km for d in line.days] for line in lines] == [[60.0, 120.0], [50.0, 70.0, 120.0]]
    assert lines[1].night_sources == ["starting", "starting"]
    two = lines[0]
    assert two.nights == ["area-km59"]
    assert (two.largest_delta_km, two.delta_sum_km) == (0.0, 0.0)
    assert [(d.day, d.night) for d in two.days] == [(1, "area-km59"), (2, None)]
    assert two.meets_hard_limits is True


def test_a_night_shows_the_nearest_area_either_side_with_both_days_it_changes():
    """Decision 2: both days' loads, and a hard limit they break, shown, not hidden."""
    request = _request(preferred_distance_km=60, max_distance_km=65)
    (line,) = outline(DaySchedules(VIEW, request, PACING), [2])
    (night,) = line.other_areas

    assert (night.night, night.area_id) == (1, "area-km59")
    assert night.before is not None and night.after is not None
    assert night.before.area_id == "area-km49"
    assert [(d.day, d.from_km, d.to_km) for d in night.before.days] == [
        (1, 0.0, 50.0),
        (2, 50.0, 120.0),
    ]
    assert night.before.meets_hard_limits is False  # day 2 is 70 km against 65
    assert night.after.area_id == "area-km69"
    assert [d.to_km for d in night.after.days] == [70.0, 120.0]


def test_a_side_with_no_area_between_the_neighbouring_nights_is_none():
    (line,) = outline(DaySchedules(VIEW, _request(preferred_distance_km=40), PACING), [3])

    assert line.nights == ["area-km49", "area-km69"]
    first, second = line.other_areas
    # Night 1 may move to km 60 but not past night 2; night 2 back to km 60 only.
    assert first.before is None and first.after is not None
    assert first.after.area_id == "area-km59"
    assert second.before is not None and second.before.area_id == "area-km59"
    assert second.after is None


def test_an_outline_day_carries_the_overnight_legs_it_borders():
    """D-49, D-103: the outline's figures are the ones the limit check reads."""
    (line,) = outline(DaySchedules(VIEW, _request(preferred_distance_km=60), PACING), [2])

    first, last = line.days
    assert first.schedule["detour_m"] == pytest.approx(200.0)
    assert last.schedule["detour_m"] == pytest.approx(200.0)
    assert first.schedule["distance_km"] == pytest.approx(60.2)
    # The rule's breaks are placed once a split is pinned, not in the outline.
    assert "stops" not in first.schedule and "assumptions" not in first.schedule


def test_a_pinned_night_holds_in_every_line_and_shows_no_other_areas():
    """D-103: the rider's night is chosen; the other nights are still the starting rule's."""
    pins = _pins(VIEW, {1: 50.0})
    lines = outline(
        DaySchedules(VIEW, _request(preferred_distance_km=60), PACING, pins=pins), [2, 3]
    )

    assert [line.nights[0] for line in lines] == ["area-km49", "area-km49"]
    two, three = lines
    assert two.night_sources == ["pinned"] and two.other_areas == []
    assert three.night_sources == ["pinned", "starting"]
    assert [night.night for night in three.other_areas] == [2]
    # The second night may move back to km 60, never before the pinned first.
    assert three.other_areas[0].before is not None
    assert three.other_areas[0].before.area_id == "area-km59"


def _asked(*splits: tuple[int, dict[int, str]]) -> AskedSplits:
    return AskedSplits(
        splits=[
            AskedSplit(
                day_count=count,
                nights=[NamedNight(night=n, area_id=a) for n, a in nights.items()],
            )
            for count, nights in splits
        ]
    )


def test_an_asked_split_holds_the_named_nights_and_the_rule_places_the_rest():
    """D-104: the rider names a night; the planner weighs the split, not the rider."""
    request = _request(preferred_distance_km=40)
    lines, issues = asked_splits(
        DaySchedules(VIEW, request, PACING), _asked((3, {2: "area-km59"}), (2, {1: "area-km69"}))
    )

    assert issues == []
    three, two = lines
    assert three.nights == ["area-km49", "area-km59"]
    assert three.night_sources == ["starting", "asked"]
    assert [d.to_km for d in three.days] == [50.0, 60.0, 120.0]
    assert two.nights == ["area-km69"] and two.night_sources == ["asked"]
    # An asked night still shows its neighbours, for the rider to weigh.
    assert [night.night for night in two.other_areas] == [1]


def test_an_asked_split_keeps_the_riders_pins():
    pins = _pins(VIEW, {1: 50.0})
    lines, issues = asked_splits(
        DaySchedules(VIEW, _request(), PACING, pins=pins), _asked((3, {2: "area-km69"}))
    )

    assert issues == []
    assert lines[0].nights == ["area-km49", "area-km69"]
    assert lines[0].night_sources == ["pinned", "asked"]


@pytest.mark.parametrize(
    ("asked", "pinned", "reason"),
    [
        ((2, {1: "area-km80"}), {}, "area-km80"),
        ((3, {1: "area-km59"}), {1: 50.0}, "pinned elsewhere"),
        ((3, {1: "area-km69", 2: "area-km59"}), {}, "route order"),
    ],
    ids=["unknown-area", "moves-a-pin", "out-of-order"],
)
def test_an_asked_split_that_cannot_be_weighed_says_why(asked, pinned, reason):
    pins = _pins(VIEW, pinned) if pinned else ()
    lines, issues = asked_splits(DaySchedules(VIEW, _request(), PACING, pins=pins), _asked(asked))

    assert lines == []
    (issue,) = issues
    assert issue.code == "asked_split_not_weighed"
    assert reason in issue.message
    assert issue.detail == {"split": 1, "day_count": asked[0]}


def test_an_asked_night_named_by_a_place_is_weighed_at_its_area():
    """D-104: the rider's word; held by an area, or the nearest one, said so (D-103)."""
    villages = [
        _place(69.4, "settlement", 1, name="Wola", tags={"place": "village"}),
        _place(64.0, "settlement", 2, name="Pole", tags={"place": "village"}),
    ]
    context = StopContext(Discovered(places=villages, radius_m={}, source_ids={}))
    asked = AskedSplits(
        splits=[
            AskedSplit(day_count=2, nights=[NamedNight(night=1, place="Wola")]),
            AskedSplit(day_count=2, nights=[NamedNight(night=1, place="Pole")]),
        ]
    )

    lines, issues = asked_splits(DaySchedules(VIEW, _request(), PACING, context=context), asked)

    assert [line.nights for line in lines] == [["area-km69"], ["area-km59"]]
    (issue,) = issues
    assert (issue.code, issue.detail) == (
        "asked_night_nearest_area",
        {"split": 2, "night": 1, "area_id": "area-km59"},
    )
    with pytest.raises(ValidationError, match="exactly one"):
        NamedNight(night=1, area_id="area-km59", place="Pole")


def test_an_asked_split_names_each_night_once_before_its_last_day():
    with pytest.raises(ValidationError, match="named twice"):
        AskedSplit(
            day_count=3,
            nights=[NamedNight(night=1, area_id="a"), NamedNight(night=1, area_id="b")],
        )
    with pytest.raises(ValidationError, match="night"):
        AskedSplit(day_count=2, nights=[NamedNight(night=2, area_id="a")])
    with pytest.raises(ValidationError):
        _asked(*[(2, {1: "area-km59"})] * 4)


def test_one_day_has_no_outline():
    assert outline(DaySchedules(VIEW, _request(days=1), PACING), [1]) == []


def test_a_count_with_too_few_nights_has_no_line():
    assert outline(DaySchedules(VIEW, _request(), PACING), [5]) == []


def test_the_summary_rows_each_day_and_names_only_the_areas_it_shows():
    request = _request(preferred_distance_km=60, max_distance_km=65)
    lines = outline(DaySchedules(VIEW, request, PACING), [2])
    summary = outline_summary(lines, overnight_areas(VIEW))

    (line,) = summary["outline"]
    night = line["nights"][0]
    assert night["before"]["days"][1]["breaks"] == ["max_distance_exceeded"]
    assert line["days"][0]["distance_km"] == pytest.approx(60.2)
    assert line["days"][0]["riding_day"]["text"] == "4 h 46 min"
    assert set(summary["outline_areas"]) == {"area-km49", "area-km59", "area-km69"}
    assert summary["outline_areas"]["area-km59"]["night_offset_m"] == 200.0
