"""A track's broad map answers put together from its exact ones, with nothing sent (D-100).

    uv run python scripts/testing/broad_recordings.py example/TRACK.gpx tests/fixtures/recordings/TRACK

A broad request (D-24) asks the first group's categories at once. Its answer is
authored here: every object the folder's exact answers hold for those
categories, each in the chunk whose rectangles it lies in, or in every chunk
where its centre lies in none. So a broad replay finds the places the exact one
finds, and lacks what only a server adds: the objects of no category, which the
package drops. Written for the group with `overnight`, as a search before a
request asks it, and without, as a single day's does; a set the folder holds no
exact answer for is skipped, said on stderr. Run again after the exact answers
are recorded anew.

Exit codes: 0 written; 1 nothing could be, the reason on stderr.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from gpx_to_trip.constants.places import CATEGORIES, FIRST_GROUP
from gpx_to_trip.discovery import category_geometry
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.overpass_query import broad_queries, group_queries
from gpx_to_trip.recorded import recording, recording_name
from gpx_to_trip.utils.geo import cumulative_distances_m

NOTE = (
    "Authored by scripts/testing/broad_recordings.py from this folder's exact answers; "
    "OpenStreetMap data, ODbL."
)


def _answer(folder: Path, query: str) -> tuple[dict, str]:
    """The exact query's recorded answer and when it was fetched: its last attempt."""
    document = json.loads((folder / recording_name("overpass", query)).read_text("utf-8"))
    attempt = document["attempts"][-1]
    return json.loads(attempt["body"]), attempt.get("fetched_at") or document["recorded_at"]


def _inside(element: dict, boxes: list) -> bool:
    at = element if "lat" in element else element.get("center") or {}
    return "lat" in at and any(
        box.min_lat <= at["lat"] <= box.max_lat and box.min_lon <= at["lon"] <= box.max_lon
        for box in boxes
    )


def broad_recordings(track: Path, folder: Path, names: tuple[str, ...]) -> list[dict]:
    """One recording per broad request for the categories ``names``."""
    points = load_track(track).points
    distances = cumulative_distances_m(points)
    categories = {name: CATEGORIES[name] for name in names}
    segments = {n: category_geometry(c, points, distances) for n, c in categories.items()}
    elements: dict[tuple, dict] = {}
    fetched, envelope = "", {}
    for name, category in categories.items():
        for request in group_queries(category, segments[name]):
            envelope, at = _answer(folder, request.query)
            fetched = max(fetched, at)
            elements |= {(e["type"], e["id"]): e for e in envelope["elements"]}
    # A chunk's rectangles are those of every category in it.
    chunks = [
        (requests[0].query, [box for r in requests for box in r.chunk.boxes])
        for requests in zip(*broad_queries(categories, segments).values(), strict=True)
    ]
    nowhere = {k for k, e in elements.items() if not any(_inside(e, b) for _, b in chunks)}
    made = []
    for query, boxes in chunks:
        kept = [e for key, e in elements.items() if key in nowhere or _inside(e, boxes)]
        body = json.dumps({**envelope, "elements": kept}, ensure_ascii=False, separators=(",", ":"))
        attempt = {"status": 200, "body": body, "fetched_at": fetched}
        made.append(recording("overpass", query, [attempt], recorded_at=fetched, note=NOTE))
    return made


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("track", type=Path)
    parser.add_argument("folder", type=Path, help="The track's recordings, read and added to.")
    args = parser.parse_args(argv)
    made = []
    for names in (FIRST_GROUP, tuple(n for n in FIRST_GROUP if n != "overnight")):
        try:
            made += broad_recordings(args.track, args.folder, names)
        except (OSError, ValueError) as error:
            print(f"broad_recordings: {', '.join(names)}: {error}", file=sys.stderr)
    if not made:
        return 1
    for item in made:
        path = args.folder / recording_name(item["service"], item["key"])
        path.write_text(json.dumps(item, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"wrote {len(made)} recordings to {args.folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
