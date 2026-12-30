"""Show runs in the web UI, on this machine: closed ones played back, open ones up to now."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import uvicorn

from gpx_to_trip_web.api.app import OSM_TILES, create_app
from gpx_to_trip_web.library.runs import Library, NotFound, projects_folder

ROOT = Path(__file__).resolve().parents[4]
RUNS = ROOT / "runs"
CLIENT = ROOT / "web" / "client" / "dist"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gpx-to-trip-web", description=__doc__)
    parser.add_argument(
        "run", nargs="?", help="the run to open first, by its id or folder; the newest without it"
    )
    parser.add_argument("--transcript", type=Path, help="the session that planned it; found if not")
    parser.add_argument("--port", type=int, default=8710)
    parser.add_argument("--no-tiles", action="store_true", help="draw the route on a blank ground")
    args = parser.parse_args(argv)
    if args.transcript is not None and args.run is None:
        parser.error("--transcript needs the run it belongs to")
    if not (CLIENT / "index.html").is_file():
        print(
            "The client is not built. Run once, and after a change to it:\n"
            "  npm --prefix web/client ci && npm --prefix web/client run build",
            file=sys.stderr,
        )
        return 1
    try:
        library, opened = _library(args.run, args.transcript)
    except NotFound as problem:
        print(problem, file=sys.stderr)
        return 1
    app = create_app(library, opened, None if args.no_tiles else OSM_TILES, CLIENT)
    print(f"{opened}: http://127.0.0.1:{args.port} (Ctrl+C stops it)")
    # A page listening to a run holds its connection open: not waited for at the end.
    uvicorn.run(
        app, host="127.0.0.1", port=args.port, log_level="warning", timeout_graceful_shutdown=1
    )
    return 0


def _library(run: str | None, transcript: Path | None) -> tuple[Library, str]:
    """The runs to list, and the one to open first: the run named, or the newest playable."""
    folder = None
    if run is not None:
        inside = RUNS / run
        folder = inside if (inside / "manifest.json").is_file() else Path(run).resolve()
    given = {folder: transcript} if folder is not None and transcript is not None else None
    library = Library(RUNS, projects_folder(), given)
    if folder is not None:
        opened = library.add(folder)
        library.open(opened)  # its problem is said here, not in the browser
        return library, opened
    playable = next((entry for entry in library.entries() if entry.problem is None), None)
    if playable is None:
        raise NotFound(f"no run in {RUNS} has a conversation to show")
    return library, playable.name


if __name__ == "__main__":
    raise SystemExit(main())
