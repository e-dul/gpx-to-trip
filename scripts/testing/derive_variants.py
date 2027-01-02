"""Route 1's variants for the L1 regression: its track edited along one axis each.

    uv run python scripts/testing/derive_variants.py [--check]

Testing § 6. The recorded scenarios cannot show a fault their inputs lack, so
each variant is derived from route 1's track, the same way every time, and
replayed by an authored scenario after route 1's own chain:

- `route-1-elevation-missing`: the track with no elevation from km 20 to 40,
  and with none at all (D-09). Its points are where they were, so discovery
  sends route 1's own queries and its recordings answer them;
- `route-1-sparse-points`: one point kept every `SPARSE_SPACING_M` along the
  track, so every pair of points is a straight line longer than the gap
  threshold. Its queries are other ones, never fetched, so each is answered
  from route 1's own recorded places (`authored_answer`): the elements of the
  recordings with the same tag filters whose position lies inside one of the
  query's rectangles, which is what Overpass's bounding box selects. Route 1's
  rectangles cover every one of its points padded by the radius, so a sparse
  rectangle's corner past them can hold a place route 1 never fetched.
  The places stay the ones the rider's stops were named after. The rider's
  readings are route 1's last, each kilometre moved to the same spot on the
  sparse track (`moved_readings`), as a rider drawing it would have given it.

Each output is written into its scenario's `inputs/` and `recordings/`;
`--check` writes nothing and exits 3 where a written file differs from what
this script derives, so a fixture edited by hand is seen. Exit codes: 0
written or the same; 3 differs; 1 not derived, the reason on stderr.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

from gpx_to_trip.utils.geo import Point, haversine_m

REPO = Path(__file__).resolve().parents[2]
TRACK = REPO / "example" / "single-day.gpx"
SCENARIOS = REPO / "tests" / "fixtures" / "scenarios"
REQUEST = SCENARIOS / "route-1" / "inputs" / "005-request-v1.json"
READINGS = SCENARIOS / "route-1" / "inputs" / "064-readings.json"
ELEVATION_GAP_KM = (20.0, 40.0)
SPARSE_SPACING_M = 800.0
RECORDINGS = REPO / "tests" / "fixtures" / "recordings" / "single-day"
BOX = re.compile(r"nwr(\[[^(]*\])\(([-\d.]+),([-\d.]+),([-\d.]+),([-\d.]+)\)")
AUTHORED_AT = "2026-11-25T00:00:00+00:00"
POINT = re.compile(r'<trkpt lat="([-\d.]+)" lon="([-\d.]+)">.*?</trkpt>\n?', re.DOTALL)
ELEVATION = re.compile(r"\s*<ele>[^<]*</ele>")


def _points(text: str) -> list[tuple[re.Match, float]]:
    """Each track point's block and its distance along the track, in km."""
    out, along, previous = [], 0.0, None
    for match in POINT.finditer(text):
        here = Point(lat=float(match.group(1)), lon=float(match.group(2)))
        if previous is not None:
            along += haversine_m(previous, here)
        out.append((match, along / 1000.0))
        previous = here
    return out


def _rewritten(text: str, block) -> str:
    """``text`` with each point block replaced by ``block(index, match, km)``, or dropped on None."""
    parts, last = [], 0
    for index, (match, km) in enumerate(_points(text)):
        parts.append(text[last : match.start()])
        replaced = block(index, match, km)
        if replaced is not None:
            parts.append(replaced)
        last = match.end()
    parts.append(text[last:])
    return "".join(parts)


def without_elevation(text: str, from_km: float | None = None, to_km: float | None = None) -> str:
    """The track with no elevation between ``from_km`` and ``to_km``; everywhere without them."""

    def block(index: int, match: re.Match, km: float) -> str:
        inside = from_km is None or from_km <= km <= to_km
        return ELEVATION.sub("", match.group(0)) if inside else match.group(0)

    return _rewritten(text, block)


def sparse(text: str, spacing_m: float) -> str:
    """The track with one point kept every ``spacing_m`` along it, and its last."""
    points = _points(text)
    kept, last_km = set(), None
    for index, (_, km) in enumerate(points):
        if last_km is None or (km - last_km) * 1000.0 >= spacing_m or index == len(points) - 1:
            kept.add(index)
            last_km = km
    return _rewritten(text, lambda index, m, km: m.group(0) if index in kept else None)


def _query(text: str) -> tuple[tuple[str, ...], list[tuple[float, float, float, float]]]:
    """A query's tag filters and its rectangles, each ``(south, west, north, east)``."""
    found = BOX.findall(text)
    filters = tuple(sorted({f for f, *_ in found}))
    boxes = sorted({tuple(float(v) for v in bounds) for _, *bounds in found})
    return filters, boxes


def recorded_elements() -> dict[tuple, dict[tuple, dict]]:
    """Route 1's recorded elements, by the tag filters of the query that found them."""
    out: dict[tuple, dict[tuple, dict]] = {}
    for path in sorted(RECORDINGS.glob("overpass-*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        filters, _ = _query(document["key"])
        bodies = [a["body"] for a in document["attempts"] if "body" in a]
        for element in json.loads(bodies[-1])["elements"] if bodies else []:
            out.setdefault(filters, {})[(element["type"], element["id"])] = element
    return out


def authored_answer(query: str, recorded: dict[tuple, dict[tuple, dict]]) -> list[dict]:
    """The recorded elements a query selects: inside one of its rectangles."""
    filters, boxes = _query(query)
    if filters not in recorded:
        raise ValueError(f"route 1 recorded no query with the filters {filters}")
    out = []
    for element in recorded[filters].values():
        where = element if "lat" in element else element.get("center") or {}
        if "lat" not in where:
            continue
        if any(s <= where["lat"] <= n and w <= where["lon"] <= e for s, w, n, e in boxes):
            out.append(element)
    return sorted(out, key=lambda e: (e["type"], e["id"]))


def sparse_recordings(track: Path, request: dict) -> dict[str, str]:
    """Every query discovery sends over ``track``, answered from route 1's places, by file name."""
    from gpx_to_trip.constants.network import DEFAULT_QUERY_BUDGET
    from gpx_to_trip.discovery import category_geometry, select_categories
    from gpx_to_trip.gpx_io import load_track
    from gpx_to_trip.models.request import TripRequest
    from gpx_to_trip.overpass_query import group_queries
    from gpx_to_trip.place_rules import searched_categories
    from gpx_to_trip.recorded import recording, recording_name
    from gpx_to_trip.utils.geo import cumulative_distances_m

    points = load_track(track).points
    distances = cumulative_distances_m(points)
    parsed = TripRequest.model_validate(request)
    wanted = searched_categories(parsed.days, parsed.preferences.extra_categories, True)
    recorded = recorded_elements()
    out = {}
    for category in select_categories(wanted, []).values():
        segments = category_geometry(category, points, distances)
        for query in group_queries(category, segments, query_budget=DEFAULT_QUERY_BUDGET):
            elements = authored_answer(query.query, recorded)
            body = json.dumps(
                {
                    "version": 0.6,
                    "generator": "scripts/testing/derive_variants.py, from route 1's recordings",
                    "osm3s": {
                        "timestamp_osm_base": AUTHORED_AT,
                        "copyright": "The data included in this document is from "
                        "www.openstreetmap.org. The data is made available under ODbL.",
                    },
                    "elements": elements,
                },
                ensure_ascii=False,
            )
            attempt = {
                "status": 200,
                "body": body,
                "fetched_at": AUTHORED_AT,
                "content_type": "application/json",
            }
            document = recording(
                "overpass",
                query.query,
                [attempt] * (1 if elements else 2),
                AUTHORED_AT,
                "authored: route 1's recorded places this query selects (scripts/testing/derive_variants.py)",
            )
            out[recording_name("overpass", query.query)] = json.dumps(document, ensure_ascii=False)
    return out


def moved_readings(readings: dict, original: str, moved: str) -> dict:
    """``readings`` with each kilometre at the same spot on the ``moved`` track."""
    from gpx_to_trip.utils.geo import TrackIndex, cumulative_distances_m, point_at_km

    def track(text: str) -> list[Point]:
        return [Point(lat=float(m.group(1)), lon=float(m.group(2))) for m, _ in _points(text)]

    before, after = track(original), track(moved)
    along = cumulative_distances_m(before)
    moved_track = TrackIndex(after)
    out = []
    for reading in readings["readings"]:
        if reading.get("at_km") is not None:
            spot = point_at_km(before, along, reading["at_km"])
            reading = {**reading, "at_km": round(moved_track.project(spot).at_km, 3)}
        out.append(reading)
    return {"readings": out}


def derived() -> dict[Path, str]:
    """Every file this script writes, by path, with its text."""
    text = TRACK.read_text(encoding="utf-8")
    missing = SCENARIOS / "route-1-elevation-missing" / "inputs"
    thin = SCENARIOS / "route-1-sparse-points"
    out = {
        missing / "elevation-part.gpx": without_elevation(text, *ELEVATION_GAP_KM),
        missing / "elevation-none.gpx": without_elevation(text),
        thin / "inputs" / "sparse.gpx": sparse(text, SPARSE_SPACING_M),
    }
    readings = json.loads(READINGS.read_text(encoding="utf-8"))
    moved = moved_readings(readings, text, out[thin / "inputs" / "sparse.gpx"])
    out[thin / "inputs" / "readings.json"] = json.dumps(moved, ensure_ascii=False, indent=1) + "\n"
    request = json.loads(REQUEST.read_text(encoding="utf-8"))["request"]
    with tempfile.TemporaryDirectory() as scratch:
        track = Path(scratch) / "sparse.gpx"
        track.write_text(out[thin / "inputs" / "sparse.gpx"], encoding="utf-8")
        for name, text in sparse_recordings(track, request).items():
            out[thin / "recordings" / name] = text
    return out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="Compare; write nothing.")
    args = parser.parse_args(argv)
    try:
        files = derived()
    except (OSError, ValueError, KeyError) as error:
        print(f"derive_variants: {error!r}", file=sys.stderr)
        return 1
    if args.check:
        differing = [
            str(p.relative_to(REPO))
            for p, t in files.items()
            if not p.is_file() or p.read_text("utf-8") != t
        ]
        print(json.dumps({"differing": differing}, indent=1))
        return 3 if differing else 0
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    print(json.dumps({"written": [str(p.relative_to(REPO)) for p in files]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
