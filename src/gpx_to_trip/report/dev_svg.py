"""The dev page's map of one discovery category: the corridor searched, the places found, the gaps.

A map per category, not one of all: on `multi-day-alt` 4,039 places in eight
categories read as noise on one 800 px map, and the page has no toggle
(owner, 2026-12-23). The corridor is the track stroked at the category's
search radius, so a blank stretch of map reads as searched and empty, never
as not searched (D-04); a category not searched or failed is drawn with no
corridor and says so. The stages' overnight areas are bands along the track
on the overnight map, unnamed: the places they were drawn from beside the
stretches they make (owner, 2026-12-23). Each band carries its number of
places to stay, and the areas take two colours in turn, so two that touch
read as two: an area is 1 to 2 km along the route and up to about 8 km
across (D-57), and drawn alike, touching areas ran together into one wide
area with few places (owner, 2026-12-24). Another category's map gets its
own marks once the stages use areas of it. Each stretch between places as long as the warning or longer is drawn
over the track. The projection is the report's map's
(``report.svg.projection``), so the two read alike; nothing computed but
the drawing's positions.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any
from xml.sax.saxutils import escape

from gpx_to_trip.constants.result import MAP_ATTRIBUTION
from gpx_to_trip.report.svg import projection
from gpx_to_trip.types.places import Gap
from gpx_to_trip.utils.geo import Point

# Metres in a degree of latitude, to turn a radius into the map's pixels.
_M_PER_DEGREE = 111_195.0
_WIDTH = 800
_LEGEND_PX = 22
# The overnight areas' bands, taken in turn: yellow and pink, colours none of
# the categories' dots takes.
_AREAS = ("#e6b800", "#e84393")
# The count's distance from the track, above and below in turn, in pixels.
_AREA_LABEL_PX = 9


def corridor_svg(
    track: Sequence[Point],
    cumulative_m: Sequence[float],
    kept: Sequence[int],
    places: Sequence[Mapping[str, Any]],
    radius_m: float | None,
    gaps: Sequence[Gap],
    legend: str,
    colour: str,
    areas: Sequence[tuple[float, float, int | None]] = (),
) -> str:
    """One category's map as a standalone SVG: corridor, areas, track, gaps, places, legend.

    ``kept`` are the track's indices to draw (``report.map.thinned``);
    ``radius_m`` None draws no corridor; ``areas`` (from km, to km, places
    to stay, None where unknown), in route order, and ``gaps`` are drawn over
    the track at their km.
    """
    line = [(track[i].lat, track[i].lon) for i in kept]
    dots = [(float(p["lat"]), float(p["lon"])) for p in places]
    project, height = projection(line + dots)
    total = height + _LEGEND_PX

    def path(points: Sequence[tuple[float, float]]) -> str:
        return " ".join(
            f"{x:.1f},{y + _LEGEND_PX:.1f}" for x, y in (project(lat, lon) for lat, lon in points)
        )

    out = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{_WIDTH}" height="{total}" '
            f'viewBox="0 0 {_WIDTH} {total}" font-family="sans-serif">'
        ),
        f'<rect width="{_WIDTH}" height="{total}" fill="#ffffff"/>',
        f'<text x="8" y="15" font-size="12" fill="#222222">{escape(legend)}</text>',
    ]
    if radius_m:
        lat, lon = line[0]
        px_per_m = (project(lat, lon)[1] - project(lat + 0.01, lon)[1]) / 0.01 / _M_PER_DEGREE
        out.append(
            f'<polyline points="{path(line)}" fill="none" stroke="#dbe9f6" '
            f'stroke-width="{max(1.0, 2 * radius_m * px_per_m):.1f}" stroke-linejoin="round" '
            'stroke-linecap="round"/>'
        )

    def stretch(from_km: float, to_km: float) -> list[tuple[float, float]]:
        return [
            (track[i].lat, track[i].lon)
            for i in kept
            if from_km * 1000.0 <= cumulative_m[i] <= to_km * 1000.0
        ]

    labels = []
    for n, (from_km, to_km, count) in enumerate(areas):
        band = stretch(from_km, to_km)
        if len(band) > 1:
            # Butt ends: a round cap reaches past the band's km into the next area.
            out.append(
                f'<polyline points="{path(band)}" fill="none" stroke="{_AREAS[n % 2]}" '
                'stroke-opacity="0.45" stroke-width="9" stroke-linejoin="round" '
                'stroke-linecap="butt"/>'
            )
            x, y = project(*band[len(band) // 2])
            dy = -_AREA_LABEL_PX if n % 2 == 0 else _AREA_LABEL_PX + 7
            labels.append(
                f'<text x="{x:.1f}" y="{y + _LEGEND_PX + dy:.1f}" font-size="9" '
                f'text-anchor="middle" fill="#222222">'
                f"{'unknown' if count is None else count}</text>"
            )
    out.append(
        f'<polyline points="{path(line)}" fill="none" stroke="#555555" stroke-width="1.2" '
        'stroke-linejoin="round"/>'
    )
    for gap in gaps:
        drawn = stretch(gap.from_km, gap.to_km)
        if len(drawn) > 1:
            out.append(
                f'<polyline points="{path(drawn)}" fill="none" stroke="#c0392b" '
                'stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>'
            )
    out += [
        f'<circle cx="{x:.1f}" cy="{y + _LEGEND_PX:.1f}" r="1.8" fill="{colour}"/>'
        for x, y in (project(lat, lon) for lat, lon in dots)
    ]
    out += labels
    out += [
        (
            f'<text x="{_WIDTH - 8}" y="{total - 8}" font-size="10" text-anchor="end" '
            f'fill="#666666">{escape(MAP_ATTRIBUTION)}</text>'
        ),
        "</svg>",
    ]
    return "\n".join(out) + "\n"
