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
