"""A height profile drawn as SVG: well-formed, the stops and towns pinned at their km."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from gpx_to_trip.report.profile import profile_svg
from gpx_to_trip.types.report import MapContent, MapEnd, MapLabel, MapStop

_NS = "{http://www.w3.org/2000/svg}"
LINE = tuple((50.0, 16.0 + i * 0.01) for i in range(101))
HEIGHTS = tuple((i * 0.7, 300.0 + 100 * (i % 20) / 20) for i in range(101))


def _view(**kw) -> MapContent:
    fields = {
        "day": 1,
        "lines": ((1, LINE),),
        "stops": (
            MapStop(1, 50.0, 16.1, 7.0),
            MapStop(2, 50.0, 16.5, 35.0),
            MapStop(3, 50.0, 16.5001, 35.05),
        ),
        "ends": (MapEnd(1, 50.0, 17.0, 70.0),),
        "labels": (
            MapLabel("Start & Co", 50.0, 16.0, True, 0.0),
            MapLabel("Midway", 50.0, 16.3, False, 21.5),
            MapLabel("Far away", 50.0, 18.0, False, 140.0),
        ),
        "profile": ((1, HEIGHTS),),
    }
    return MapContent(**{**fields, **kw})


def _texts(svg: str) -> list[str]:
    return [t.text or "" for t in ET.fromstring(svg).iter(f"{_NS}text")]


def test_the_profile_is_well_formed_with_its_range_its_km_and_its_pins():
    texts = _texts(profile_svg(_view(), "Height of day 1"))

    assert "300 m" in texts and "395 m" in texts
    assert "km 0" in texts and "km 70" in texts
    # Stops as on the map: numbered, the two 50 m apart merged into one pin.
    assert "1" in texts and "2–3" in texts
    # Towns named on their pins; one outside the profile's km is left out.
    assert "Start & Co" in texts and "Midway" in texts and "Far away" not in texts


def test_a_flat_profile_still_has_a_height_range_to_draw_in():
    flat = ((1, tuple((i * 0.7, 120.0) for i in range(101))),)

    texts = _texts(profile_svg(_view(profile=flat), "Height of day 1"))

    assert "120 m" in texts and "170 m" in texts


def test_without_heights_there_is_no_profile():
    assert profile_svg(_view(profile=()), "Height of day 1") == ""


def test_a_name_that_would_run_past_the_right_edge_rises_to_the_left():
    late = MapLabel("Gródek nad Dunajcem", 50.0, 17.0, True, 70.0)
    root = ET.fromstring(profile_svg(_view(labels=(late,)), "Height of day 1"))

    (name,) = [t for t in root.iter(f"{_NS}text") if t.text == "Gródek nad Dunajcem"]

    assert name.get("text-anchor") == "end" and name.get("transform").startswith("rotate(35 ")


def test_a_days_end_a_few_metres_past_the_last_height_is_still_named():
    end = MapLabel("End Town", 50.0, 17.0, True, 70.03)

    texts = _texts(profile_svg(_view(labels=(end,)), "Height of day 1"))

    assert "End Town" in texts


def test_a_marker_at_the_profiles_end_is_kept_whole_inside_it():
    stops = tuple(MapStop(n, 50.0, 17.0, 70.0) for n in range(10, 13))
    root = ET.fromstring(profile_svg(_view(stops=stops), "Height of day 1"))

    (marker,) = [r for r in root.iter(f"{_NS}rect") if r.get("rx")]

    assert float(marker.get("x")) + float(marker.get("width")) <= 800


def test_a_stretch_with_no_height_is_dashed_at_the_held_level_and_labelled():
    """D-09: the model holds the last height across it, and the drawing says so."""
    before = tuple((i * 0.7, 300.0 + i) for i in range(30))
    after = tuple((i * 0.7, 250.0) for i in range(50, 101))
    view = _view(profile=((1, before), (1, after)), flat=((1, before[-1][0], after[0][0]),))
    root = ET.fromstring(profile_svg(view, "Height of day 1"))

    (dashed,) = [p for p in root.iter(f"{_NS}polyline") if p.get("stroke-dasharray")]
    (start, held, end) = [tuple(map(float, xy.split(","))) for xy in dashed.get("points").split()]

    # Level from the last height before it to the km after it, then to the height there.
    assert start[1] == held[1] and held[0] == end[0] and end[1] > held[1]
    # A pin inside the stretch stands on the level held (Midway at km 21.5).
    pins = [c for c in root.iter(f"{_NS}circle") if c.get("r") == "3"]
    (pin,) = [c for c in pins if start[0] < float(c.get("cx")) < held[0]]
    assert float(pin.get("cy")) == start[1]
    assert "no height, counted flat" in _texts(profile_svg(view, "Height of day 1"))


def _named(labels) -> list[str]:
    """The names pinned above the profile: its slanted texts."""
    root = ET.fromstring(profile_svg(_view(labels=labels), "Height of day 1"))
    return [t.text or "" for t in root.iter(f"{_NS}text") if t.get("transform")]


def test_a_town_too_close_to_a_night_is_left_out_the_night_kept_whatever_their_order():
    """Two names slanted alike 1.5 km apart (about 16 px) would touch: the night's stays."""
    town = MapLabel("Szczawnica", 50.0, 16.4, False, 40.0)
    night = MapLabel("Krościenko nad Dunajcem", 50.0, 16.42, True, 41.5)
    assert _named((town, night)) == ["Krościenko nad Dunajcem"]


def test_names_rising_towards_each_other_across_the_same_width_do_not_both_stand():
    """The end's name rises left over a town's rising right: the town is left out."""
    town = MapLabel("Wojnicz", 50.0, 16.95, False, 66.0)
    end = MapLabel("Ostrów", 50.0, 17.0, True, 70.0)
    assert _named((town, end)) == ["Ostrów"]


def test_names_far_enough_apart_all_stand():
    assert _named(_view().labels) == ["Start & Co", "Midway"]


@pytest.mark.parametrize("day", [1, 2, 3, 7])
def test_a_days_own_profile_is_in_the_colour_the_whole_trip_gives_that_day(day):
    def colours(svg: str) -> list[tuple[str | None, str | None]]:
        root = ET.fromstring(svg)
        lines = [p.get("stroke") for p in root.iter(f"{_NS}polyline")]
        return list(zip(lines, [p.get("fill") for p in root.iter(f"{_NS}polygon")], strict=True))

    bare = {"stops": (), "ends": (), "labels": ()}
    whole = _view(day=None, profile=tuple((d, HEIGHTS) for d in range(1, 8)), **bare)
    own = _view(day=day, profile=((day, HEIGHTS),), **bare)

    drawn = colours(profile_svg(own, f"Height of day {day}"))
    assert drawn == [colours(profile_svg(whole, "Height"))[day - 1]]
    assert drawn[0][0] == drawn[0][1]
