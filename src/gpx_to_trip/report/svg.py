"""A report's map drawn as SVG, from ``types.report.MapContent``: the layout, no position computed.

A flat projection scaled at the map's middle latitude, 800 px wide; on a
blank ground the track, each day in its own colour on a map of several,
the stops numbered as their day's timeline numbers them, markers closer
than a marker's width merged into one («3–5»), each day's end, the towns
named, and the attribution. Text is XML-escaped: names come from the map.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from xml.sax.saxutils import escape

from gpx_to_trip.constants.result import MAP_ATTRIBUTION, MAP_DAY_COLOURS
from gpx_to_trip.types.report import MapContent

_WIDTH = 800
_MAX_HEIGHT = 800
_MIN_HEIGHT = 240
_PAD = 40
_ATTRIBUTION_PX = 16
_MARKER_PX = 18
_LIFT_PX = 16


def map_svg(content: MapContent, title: str) -> str:
    """The map as a standalone SVG document titled ``title``."""
    points = [p for _, line in content.lines for p in line]
    if not points:
        return ""
    project, height = _projection(points)
    out = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{_WIDTH}" height="{height}" '
            f'viewBox="0 0 {_WIDTH} {height}" font-family="sans-serif">'
        ),
        f"<title>{escape(title)}</title>",
        f'<rect width="{_WIDTH}" height="{height}" fill="#ffffff"/>',
    ]
    for day, line in content.lines:
        colour = (
            MAP_DAY_COLOURS[(day - 1) % len(MAP_DAY_COLOURS)] if content.day is None else "#c0392b"
        )
        path = " ".join(f"{x:.1f},{y:.1f}" for x, y in (project(lat, lon) for lat, lon in line))
        out.append(
            f'<polyline points="{path}" fill="none" stroke="{colour}" stroke-width="3" '
            'stroke-linejoin="round" stroke-linecap="round"/>'
        )
    # Bottom to top: the towns' dots, each day's end, the stops' markers,
    # then the names, so no dot or square is painted over a marker.
    for label in content.labels:
        x, y = project(label.lat, label.lon)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#555555"/>')
    ends = [project(end.lat, end.lon) for end in content.ends]
    for x, y in ends:
        out.append(f'<rect x="{x - 5:.1f}" y="{y - 5:.1f}" width="10" height="10" fill="#222222"/>')
    placed = []
    for stop in content.stops:
        x, y = project(stop.lat, stop.lon)
        # A stop at a day's end stands just above its square, which stays seen.
        if any(math.hypot(x - ex, y - ey) < _MARKER_PX for ex, ey in ends):
            y -= _LIFT_PX
        placed.append((stop.number, x, y))
    markers = marker_groups(placed)
    out += stop_markers(placed)
    # Names last, each on a white halo, to the right of its point, or to the
    # left near the right edge, and moved clear of a marker it would cross.
    for label in content.labels:
        x, y = project(label.lat, label.lon)
        weight = ' font-weight="bold"' if label.emphasis else ""
        left = x > _WIDTH - 160
        tx = _clear_of(markers, x, y, left, _text_px(label.name))
        anchor = ' text-anchor="end"' if left else ""
        at = f'x="{tx:.1f}" y="{y - 6:.1f}" font-size="12"{anchor}{weight}'
        # The halo is a text of its own behind the name: a viewer that
        # ignores ``paint-order`` would paint a stroke over the letters.
        out += [
            f'<text {at} fill="none" stroke="#ffffff" stroke-width="3">{escape(label.name)}</text>',
            f'<text {at} fill="#333333">{escape(label.name)}</text>',
        ]
    out.append(
        f'<text x="{_WIDTH - 8}" y="{height - 8}" font-size="10" text-anchor="end" '
        f'fill="#666666">{escape(MAP_ATTRIBUTION)}</text>'
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def _projection(points: Sequence[tuple[float, float]]):
    """A flat projection of ``points`` into the map's box, and the box's height."""
    lats = [lat for lat, _ in points]
    lons = [lon for _, lon in points]
    scale_x = math.cos(math.radians((min(lats) + max(lats)) / 2))
    span_x = max((max(lons) - min(lons)) * scale_x, 1e-6)
    span_y = max(max(lats) - min(lats), 1e-6)
    k = min((_WIDTH - 2 * _PAD) / span_x, (_MAX_HEIGHT - 2 * _PAD) / span_y)
    # The attribution has a line of its own below the drawing.
    height = max(_MIN_HEIGHT, round(span_y * k + 2 * _PAD + _ATTRIBUTION_PX))
    left = (_WIDTH - span_x * k) / 2
    top = (height - _ATTRIBUTION_PX - span_y * k) / 2

    def project(lat: float, lon: float) -> tuple[float, float]:
        return left + (lon - min(lons)) * scale_x * k, top + (max(lats) - lat) * k

    return project, height


def marker_groups(
    placed: Sequence[tuple[int | None, float, float]],
) -> list[tuple[float, float, str, float]]:
    """The numbered markers as drawn: (x, y, text, width), merged where they would overlap.

    A marker is kept whole inside the drawing's 800 px: one at an edge is
    moved in rather than cut.
    """
    groups: list[tuple[tuple[float, float], list[int]]] = []
    for number, x, y in placed:
        if number is None:
            continue
        for (gx, gy), numbers in groups:
            if math.hypot(x - gx, y - gy) < _MARKER_PX:
                numbers.append(number)
                break
        else:
            groups.append(((x, y), [number]))
    drawn = []
    for (x, y), numbers in groups:
        text = number_ranges(numbers)
        width = max(_MARKER_PX, 7 * len(text) + 8)
        drawn.append((min(max(x, width / 2 + 2), _WIDTH - width / 2 - 2), y, text, width))
    return drawn


def stop_markers(placed: Sequence[tuple[int | None, float, float]]) -> list[str]:
    """Stops' markers at their (number, x, y): numbered and merged where they would overlap.

    An unnumbered stop is a dot. Shared by the map and the height profile, so a
    stop reads the same in both.
    """
    out = [
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#ffffff" '
        'stroke="#222222" stroke-width="1.5"/>'
        for number, x, y in placed
        if number is None
    ]
    for x, y, text, width in marker_groups(placed):
        out += [
            (
                f'<rect x="{x - width / 2:.1f}" y="{y - 9:.1f}" width="{width}" height="18" rx="9" '
                'fill="#ffffff" stroke="#222222" stroke-width="1.5"/>'
            ),
            (
                f'<text x="{x:.1f}" y="{y + 4:.1f}" font-size="11" text-anchor="middle" '
                f'fill="#222222">{text}</text>'
            ),
        ]
    return out


def _text_px(text: str) -> float:
    """About how wide a name is at the map's 12 px: 7 px a character."""
    return 7.0 * len(text)


def _clear_of(
    markers: Sequence[tuple[float, float, str, float]],
    x: float,
    y: float,
    left: bool,
    width: float,
) -> float:
    """Where a name at (x, y) starts (or ends, ``left``) so it crosses no marker."""
    start = x - 6 if left else x + 6
    for mx, my, _, mw in markers:
        lo, hi = (start - width, start) if left else (start, start + width)
        # The name's line runs from 12 px above its baseline (y - 6) to it.
        if abs((y - 12) - my) < 15 and lo < mx + mw / 2 and hi > mx - mw / 2:
            start = mx - mw / 2 - 3 if left else mx + mw / 2 + 3
    return start


def number_ranges(numbers: Sequence[int]) -> str:
    """``[3, 4, 5, 7]`` as «3–5, 7»: a marker's merged stops."""
    runs: list[list[int]] = []
    for n in sorted(set(numbers)):
        if runs and n == runs[-1][-1] + 1:
            runs[-1].append(n)
        else:
            runs.append([n])
    return ", ".join(str(r[0]) if len(r) == 1 else f"{r[0]}–{r[-1]}" for r in runs)
