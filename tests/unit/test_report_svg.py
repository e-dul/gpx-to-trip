"""A map drawn as SVG: well-formed, every stop drawn, overlapping markers merged, text escaped."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from gpx_to_trip.report.svg import map_svg, number_ranges
from gpx_to_trip.types.report import MapContent, MapEnd, MapLabel, MapStop

_NS = "{http://www.w3.org/2000/svg}"
LINE = tuple((50.0, 16.0 + i * 0.01) for i in range(101))


def _view(stops, labels=()):
    return MapContent(
        None, ((1, LINE),), tuple(stops), (MapEnd(1, 50.0, 17.0, 71.7),), tuple(labels)
    )


def _texts(svg: str) -> list[str]:
    """The texts a reader sees: a name's halo behind it left out."""
    return [t.text or "" for t in ET.fromstring(svg).iter(f"{_NS}text") if t.get("fill") != "none"]


def test_the_svg_is_well_formed_and_every_stop_is_drawn():
    stops = [MapStop(n, 50.0, 16.0 + n * 0.2, n * 14.3) for n in range(1, 5)]

    svg = map_svg(_view(stops, [MapLabel("Town & <Co>", 50.0, 16.5, True, 35.8)]), "The trip")

    texts = _texts(svg)
    assert [t for t in texts if t.isdigit()] == ["1", "2", "3", "4"]
    assert "Town & <Co>" in texts
    ends = [r for r in ET.fromstring(svg).iter(f"{_NS}rect") if r.get("width") == "10"]
    assert len(ends) == 1
    assert any("OpenStreetMap" in t for t in texts)


def test_markers_that_would_overlap_merge_into_one_naming_each_stop():
    stops = [
        MapStop(1, 50.0, 16.2, 14.3),
        MapStop(2, 50.0, 16.2001, 14.31),
        MapStop(3, 50.0, 16.2002, 14.32),
    ]

    texts = _texts(map_svg(_view(stops), "Day 1"))

    assert "1–3" in texts and "1" not in texts


def test_unnumbered_stops_are_dots():
    svg = map_svg(_view([MapStop(None, 50.0, 16.3, 21.5)]), "The trip")

    assert len(list(ET.fromstring(svg).iter(f"{_NS}circle"))) == 1


@pytest.mark.parametrize(
    ("numbers", "text"),
    [([3], "3"), ([3, 4, 5], "3–5"), ([7, 3, 4], "3–4, 7"), ([2, 2], "2")],
)
def test_merged_numbers_read_as_ranges(numbers, text):
    assert number_ranges(numbers) == text


def _drawn(svg: str) -> list[ET.Element]:
    return list(ET.fromstring(svg))


def test_no_town_dot_or_end_square_is_painted_over_a_marker():
    # A stop at the trip's end, in a town named there: the order is dot,
    # square, marker, name, and the marker stands above the square.
    stops = [MapStop(9, 50.0, 17.0, 71.7)]
    labels = [MapLabel("End Town", 50.0, 17.0, True, 71.7)]

    elements = _drawn(map_svg(_view(stops, labels), "The trip"))

    kinds = [
        "dot"
        if e.tag == f"{_NS}circle"
        else "end"
        if e.tag == f"{_NS}rect" and e.get("width") == "10"
        else "marker"
        if e.tag == f"{_NS}rect" and e.get("rx")
        else "name"
        if e.tag == f"{_NS}text" and e.text == "End Town"
        else None
        for e in elements
    ]
    order = [k for k in kinds if k]
    assert order == ["dot", "end", "marker", "name", "name"]
    end = next(e for e, k in zip(elements, kinds, strict=True) if k == "end")
    marker = next(e for e, k in zip(elements, kinds, strict=True) if k == "marker")
    assert float(marker.get("y")) + 18 <= float(end.get("y"))


def test_a_name_moves_clear_of_a_marker_it_would_cross_and_a_marker_stays_inside():
    stops = [MapStop(n, 50.0, 16.0 + n * 0.0001, 0.0) for n in range(10, 13)]
    labels = [MapLabel("Start Town", 50.0, 16.0, True, 0.0)]

    elements = _drawn(map_svg(_view(stops, labels), "The trip"))

    marker = next(e for e in elements if e.tag == f"{_NS}rect" and e.get("rx"))
    name = next(e for e in elements if e.tag == f"{_NS}text" and e.text == "Start Town")
    left, width = float(marker.get("x")), float(marker.get("width"))
    assert left >= 0 and float(name.get("x")) >= left + width


@pytest.mark.parametrize("day", [1, 2, 3, 7])
def test_a_days_own_map_is_in_the_colour_the_whole_trip_gives_that_day(day):
    lines = tuple((d, LINE) for d in range(1, 8))
    whole = map_svg(MapContent(None, lines, (), (), ()), "The trip")
    own = map_svg(MapContent(day, ((day, LINE),), (), (), ()), f"Day {day}")

    def strokes(svg: str) -> list[str | None]:
        return [p.get("stroke") for p in ET.fromstring(svg).iter(f"{_NS}polyline")]

    assert strokes(own) == [strokes(whole)[day - 1]]
    assert len(set(strokes(whole)[:3])) == 3
