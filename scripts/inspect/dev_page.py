"""A run's dev page: its intermediate data as one HTML file, in the procedure's step order.

    uv run python scripts/inspect/dev_page.py runs/<run> [--out PATH]

A development script, not a package command: the planner never sees it. It
reads the run's documents and writes nothing into the run, so a closed run
gets a page too; by default the page goes beside the run, as
`runs/<run-id>-dev.html`. What the page holds is `gpx_to_trip.report.dev_page`'s.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.report.dev_page import dev_page
from gpx_to_trip.runs import Run, open_run
from gpx_to_trip.utils.geo import Point


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("run", type=Path, help="The run's folder.")
    parser.add_argument(
        "--out", type=Path, default=None, help="Where the page goes (default: beside the run)."
    )
    args = parser.parse_args(argv)
    run = open_run(args.run)
    out = args.out or run.path.with_name(f"{run.path.name}-dev.html")
    out.write_text(dev_page(run, run_track(run)), encoding="utf-8")
    print(out)
    return 0


def run_track(run: Run) -> list[Point] | None:
    """The run's own copy of its track, as its manifest names it; None where it cannot be read."""
    try:
        manifest = json.loads(run.manifest_path.read_text(encoding="utf-8"))
        return load_track(run.path / manifest["inputs"]["track"]).points
    except (OSError, ValueError, KeyError, TypeError):
        return None


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
