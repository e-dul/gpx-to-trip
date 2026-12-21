"""Render a run's maps and height profiles to PNG, to check them by eye.

    uv run --with cairosvg python scripts/testing/render_svgs.py RUN [--out DIR] [--all]
        [--width PX]

The SVGs `save-report` draws for a report, in `report/report-v<N>/` beside
it (`map.svg`, `map-day-<d>.svg`, `profile…`): by default the newest
report's, with `--all` every report's. Each becomes `report-v<N>-<name>.png`
in `--out` (default: a new temporary folder); the PNGs' paths are printed, one
a line. Nothing is written into the run.

cairosvg is not a project dependency: run the script through `uv run --with
cairosvg`. Exit codes: 0 rendered; 1 not rendered, the reason on stderr.
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
from collections.abc import Iterable
from pathlib import Path

EXIT_OK, EXIT_FAILED = 0, 1
_REPORT = re.compile(r"^report-v(?P<version>\d+)$")


def chosen(folders: Iterable[str], every: bool = False) -> list[str]:
    """The report folders whose drawings to render: the newest by number, or every one.

    A folder not named `report-v<N>` is left out.
    """
    versions = sorted(
        (int(match["version"]), name)
        for name in folders
        if (match := _REPORT.match(name)) is not None
    )
    picked = versions if every else versions[-1:]
    return [name for _, name in picked]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("run", type=Path, help="The run's folder.")
    parser.add_argument("--out", type=Path, help="Where the PNGs go (default: a temporary folder).")
    parser.add_argument("--all", action="store_true", help="Every version, not only the newest.")
    parser.add_argument("--width", type=int, default=1600, help="The PNG's width in px.")
    args = parser.parse_args(argv)

    if not args.run.is_dir():
        print(f"render_svgs: no run folder at {args.run}", file=sys.stderr)
        return EXIT_FAILED
    report = args.run / "report"
    folders = chosen(
        (path.name for path in report.glob("report-v*") if path.is_dir()), every=args.all
    )
    names = [
        f"{folder}/{svg.name}"
        for folder in folders
        for svg in sorted((report / folder).glob("*.svg"))
    ]
    if not names:
        print(f"render_svgs: no map or profile SVG in {args.run}", file=sys.stderr)
        return EXIT_FAILED
    try:
        import cairosvg
    except ImportError:
        print(
            "render_svgs: cairosvg is missing: run with `uv run --with cairosvg`", file=sys.stderr
        )
        return EXIT_FAILED
    out = args.out or Path(tempfile.mkdtemp(prefix="render-svgs-"))
    out.mkdir(parents=True, exist_ok=True)
    for name in names:
        target = out / (name.removesuffix(".svg").replace("/", "-") + ".png")
        cairosvg.svg2png(url=str(report / name), write_to=str(target), output_width=args.width)
        print(target)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
