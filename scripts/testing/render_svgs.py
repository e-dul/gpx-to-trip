"""Render a run's maps and height profiles to PNG, to check them by eye.

    uv run --with cairosvg python scripts/testing/render_svgs.py RUN [--out DIR] [--all]
        [--width PX]

The SVGs `save-report` writes beside the report (`map-v<N>.svg`,
`map-day-<d>-v<N>.svg`, `profile-…`): by default the newest version of each,
with `--all` every version. Each becomes `<name>.png` in `--out` (default: a
new temporary folder); the PNGs' paths are printed, one a line. Nothing is
written into the run.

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
_REVISION = re.compile(r"^(?P<family>.+)-v(?P<version>\d+)\.svg$")


def chosen(names: Iterable[str], every: bool = False) -> list[str]:
    """The SVG names to render, sorted: each family's newest version, or every version.

    A family is the name without its version (`map-day-2`); a name with no
    version is left out.
    """
    newest: dict[str, tuple[int, str]] = {}
    picked = []
    for name in names:
        match = _REVISION.match(name)
        if match is None:
            continue
        if every:
            picked.append(name)
            continue
        version = int(match["version"])
        family = match["family"]
        if family not in newest or newest[family][0] < version:
            newest[family] = (version, name)
    return sorted(picked if every else (name for _, name in newest.values()))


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
    names = chosen((path.name for path in args.run.glob("*.svg")), every=args.all)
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
        target = out / (Path(name).stem + ".png")
        cairosvg.svg2png(url=str(args.run / name), write_to=str(target), output_width=args.width)
        print(target)
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
