"""A discovery category's map: the corridor at the search radius, its places, its gaps in red,
the overnight areas as bands."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from gpx_to_trip.report.dev_svg import corridor_svg
from gpx_to_trip.types.places import Gap
from gpx_to_trip.utils.geo import Point, cumulative_distances_m

_NS = "{http://www.w3.org/2000/svg}"
# A straight track east along 50° N, about 72 km, a point every 72 m.
TRACK = [Point(50.0, 16.0 + i * 0.001) for i in range(1001)]
CUMULATIVE = cumulative_distances_m(TRACK)
KEPT = list(range(0, 1001, 2))
PLACES = [{"lat": 50.001, "lon": 16.1}, {"lat": 49.999, "lon": 16.6}]


def _lines(svg: str) -> list[ET.Element]:
    return list(ET.fromstring(svg).iter(f"{_NS}polyline"))


def test_the_corridor_is_the_track_stroked_at_twice_the_radius():
    narrow = _lines(corridor_svg(TRACK, CUMULATIVE, KEPT, PLACES, 1000.0, [], "food", "#123456"))
    wide = _lines(corridor_svg(TRACK, CUMULATIVE, KEPT, PLACES, 2000.0, [], "food", "#123456"))

    corridor = next(p for p in narrow if p.get("stroke") == "#dbe9f6")
    wider = next(p for p in wide if p.get("stroke") == "#dbe9f6")
    # 72 km across about 720 px: 10 px a km, so 2 km wide is about 20 px.
    assert 15 < float(corridor.get("stroke-width")) < 25
    assert abs(float(wider.get("stroke-width")) - 2 * float(corridor.get("stroke-width"))) < 0.2


def test_a_category_not_searched_has_no_corridor_and_its_legend_says_so():
    svg = corridor_svg(TRACK, CUMULATIVE, KEPT, [], None, [], "water: not_searched", "#123456")

    assert not [p for p in _lines(svg) if p.get("stroke") == "#dbe9f6"]
    assert "water: not_searched" in svg


def test_the_places_are_dots_and_a_gap_is_drawn_over_its_km_only():
    gap = Gap(from_km=10.0, to_km=40.0)

    svg = corridor_svg(TRACK, CUMULATIVE, KEPT, PLACES, 1000.0, [gap], "food & co", "#123456")

    root = ET.fromstring(svg)
    dots = [c for c in root.iter(f"{_NS}circle") if c.get("fill") == "#123456"]
    assert len(dots) == len(PLACES)
    (red,) = [p for p in _lines(svg) if p.get("stroke") == "#c0392b"]
    xs = [float(xy.split(",")[0]) for xy in red.get("points").split()]
    track = next(p for p in _lines(svg) if p.get("stroke") == "#555555")
    all_xs = [float(xy.split(",")[0]) for xy in track.get("points").split()]
    span = all_xs[-1] - all_xs[0]
    assert abs((min(xs) - all_xs[0]) / span - 10 / 72) < 0.02
    assert abs((max(xs) - all_xs[0]) / span - 40 / 72) < 0.02
    assert "food &amp; co" in svg


def _bands(svg: str) -> list[ET.Element]:
    return [p for p in _lines(svg) if p.get("stroke") in ("#e6b800", "#e84393")]


def test_each_overnight_area_is_a_band_over_its_km_only():
    svg = corridor_svg(
        TRACK,
        CUMULATIVE,
        KEPT,
        PLACES,
        1000.0,
        [],
        "food",
        "#123456",
        [(20.0, 22.0, 3), (50.0, 51.0, 1)],
    )

    bands = _bands(svg)
    track = next(p for p in _lines(svg) if p.get("stroke") == "#555555")
    all_xs = [float(xy.split(",")[0]) for xy in track.get("points").split()]
    span = all_xs[-1] - all_xs[0]
    assert len(bands) == 2
    for band, (from_km, to_km) in zip(bands, [(20.0, 22.0), (50.0, 51.0)], strict=True):
        xs = [float(xy.split(",")[0]) for xy in band.get("points").split()]
        assert abs((min(xs) - all_xs[0]) / span - from_km / 72) < 0.02
        assert abs((max(xs) - all_xs[0]) / span - to_km / 72) < 0.02


def test_two_touching_areas_are_drawn_apart_each_with_its_places_to_stay():
    """The owner's reading of a run's dev page (2026-12-24): touching areas ran together."""
    areas = [(20.0, 22.0, 1), (22.0, 23.5, 4), (40.0, 41.0, None)]

    svg = corridor_svg(TRACK, CUMULATIVE, KEPT, PLACES, 1000.0, [], "overnight", "#123456", areas)

    first, second, third = _bands(svg)
    assert first.get("stroke") != second.get("stroke")
    assert all(b.get("stroke-linecap") == "butt" for b in (first, second, third))
    labels = [t.text for t in ET.fromstring(svg).iter(f"{_NS}text")]
    assert ["1", "4", "unknown"] == [t for t in labels if t in ("1", "4", "unknown")]
