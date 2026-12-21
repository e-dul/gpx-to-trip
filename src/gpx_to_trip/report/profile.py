"""A report's height profile drawn as SVG, from the map's own content: height along the km.

Beside each map, in its style: the track's height per day in the day's
colour, the stops as pins numbered as on the map and in the timeline,
merged where they would overlap, each day's end a square, and the towns and
each day's start and end as named pins above. From ``MapContent.profile``
and the km each stop, end and name carries; nothing computed but the
drawing's positions. No profile where the track records no heights.
"""

from __future__ import annotations

import bisect
from xml.sax.saxutils import escape

from gpx_to_trip.constants.result import MAP_ATTRIBUTION, MAP_DAY_COLOURS
from gpx_to_trip.report.svg import stop_markers
from gpx_to_trip.types.report import MapContent

_WIDTH, _HEIGHT = 800, 280
_LEFT, _RIGHT = 56, 16
_TOP, _BOTTOM = 96, 226
_PIN_TOP = 84
_MIN_RISE_M = 50.0
_EDGE_KM = 0.05
_TICK_STEPS = (1, 2, 5, 10, 20, 25, 50, 100, 200)


def profile_svg(content: MapContent, title: str) -> str:
    """The height profile as a standalone SVG document, or "" where the map has none."""
    samples = sorted(point for _, line in content.profile for point in line)
    if len(samples) < 2:
        return ""
    kms = [km for km, _ in samples]
    first, last = kms[0], kms[-1]
    low = min(h for _, h in samples)
    high = max(max(h for _, h in samples), low + _MIN_RISE_M)

    def x(km: float) -> float:
        return _LEFT + (km - first) / max(last - first, 1e-6) * (_WIDTH - _LEFT - _RIGHT)

    def y(metres: float) -> float:
        return _BOTTOM - (metres - low) / (high - low) * (_BOTTOM - _TOP)

    def height_at(km: float) -> float:
        i = min(max(bisect.bisect_left(kms, km), 0), len(kms) - 1)
        return samples[i][1]

    out = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{_WIDTH}" height="{_HEIGHT}" '
            f'viewBox="0 0 {_WIDTH} {_HEIGHT}" font-family="sans-serif">'
        ),
        f"<title>{escape(title)}</title>",
        f'<rect width="{_WIDTH}" height="{_HEIGHT}" fill="#ffffff"/>',
    ]
    out += _axes(first, last, low, high, x, y)
    for day, line in content.profile:
        colour = (
            MAP_DAY_COLOURS[(day - 1) % len(MAP_DAY_COLOURS)] if content.day is None else "#c0392b"
        )
        path = " ".join(f"{x(km):.1f},{y(h):.1f}" for km, h in line)
        base = f"{x(line[-1][0]):.1f},{_BOTTOM} {x(line[0][0]):.1f},{_BOTTOM}"
        out += [
            f'<polygon points="{path} {base}" fill="{colour}" fill-opacity="0.12"/>',
            (
                f'<polyline points="{path}" fill="none" stroke="{colour}" stroke-width="2.5" '
                'stroke-linejoin="round"/>'
            ),
        ]
    for label in content.labels:
        # A day's end is its own km, a few metres past the last height
        # sampled: within the tolerance it is pinned at the profile's edge.
        if first - _EDGE_KM <= label.at_km <= last + _EDGE_KM:
            km = min(max(label.at_km, first), last)
            out += _name_pin(label.name, x(km), y(height_at(km)), label.emphasis)
    for end in content.ends:
        ex, ey = x(end.at_km), y(height_at(end.at_km))
        out.append(
            f'<rect x="{ex - 5:.1f}" y="{ey - 5:.1f}" width="10" height="10" fill="#222222"/>'
        )
    out += stop_markers(
        [(stop.number, x(stop.at_km), y(height_at(stop.at_km)) - 16) for stop in content.stops]
    )
    out.append(
        f'<text x="{_WIDTH - 8}" y="{_HEIGHT - 8}" font-size="10" text-anchor="end" '
        f'fill="#666666">{escape(MAP_ATTRIBUTION)}</text>'
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def _axes(first: float, last: float, low: float, high: float, x, y) -> list[str]:
    """The height's range on the left and the km along the bottom, on light rules."""
    out = []
    for metres in (low, high):
        out += [
            (
                f'<line x1="{_LEFT}" x2="{_WIDTH - _RIGHT}" y1="{y(metres):.1f}" y2="{y(metres):.1f}" '
                'stroke="#e0e0e0"/>'
            ),
            (
                f'<text x="{_LEFT - 6}" y="{y(metres) + 4:.1f}" font-size="10" text-anchor="end" '
                f'fill="#666666">{metres:.0f} m</text>'
            ),
        ]
    step = next((s for s in _TICK_STEPS if (last - first) / s <= 10), _TICK_STEPS[-1])
    km = (int(first // step) + 1) * step if first % step else first
    while km <= last:
        out.append(
            f'<text x="{x(km):.1f}" y="{_BOTTOM + 16}" font-size="10" text-anchor="middle" '
            f'fill="#666666">km {km:g}</text>'
        )
        km += step
    return out


def _name_pin(name: str, px: float, py: float, emphasis: bool) -> list[str]:
    """A settlement's pin: a thin rule up from the profile to its name, slanted above.

    The name rises to the right, or to the left where it would run past the
    right edge (about 6.5 px a character at this size).
    """
    weight = ' font-weight="bold"' if emphasis else ""
    leftward = px + 2 + 0.82 * 6.5 * len(name) > _WIDTH - 4
    tx, angle = (px - 2, 35) if leftward else (px + 2, -35)
    anchor = ' text-anchor="end"' if leftward else ""
    return [
        (
            f'<line x1="{px:.1f}" x2="{px:.1f}" y1="{_PIN_TOP}" y2="{py:.1f}" stroke="#9a9a9a" '
            'stroke-dasharray="2,2"/>'
        ),
        f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="#555555"/>',
        (
            f'<text x="{tx:.1f}" y="{_PIN_TOP - 4}" font-size="11" fill="#333333"{weight}{anchor} '
            f'transform="rotate({angle} {tx:.1f} {_PIN_TOP - 4})">{escape(name)}</text>'
        ),
    ]
