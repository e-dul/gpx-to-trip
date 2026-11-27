"""The live probes: places known independently, which a discovery pass over their track must hold.

    uv run python scripts/testing/probes.py RUN [--probes FILE] [--json]
    uv run python scripts/testing/probes.py --live TRACK [--work DIR] [--json]

Testing § 13, *The smoke run*. A recording cannot show that an answer was
wrong; only a place known independently can. A probe file is
`tests/fixtures/probes/<track stem>.json`: each probe a `name`, a `category`,
an optional `tag` the place carries, and `at_km`, matched within the file's
`tolerance_km`. A probe is never chosen from a tool's output.

One function, `check`, reads a pass (`places/places-<NNN>.json`) and returns
each probe's pass or miss, for three callers: `record_responses.py`, which
writes nothing for a fresh run that misses one; `tests/network/test_live_probes.py`,
the standalone command, which runs discovery live (`--live`); and the smoke
run, before the planner starts and on the run's own register.

The first form checks a run's newest pass; the second runs discovery live
over a track in a scratch run, the cache off, and checks it.

Exit codes: 0 every probe held; 3 one missed; 1 not checked, the reason on stderr.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
PROBES = REPO / "tests" / "fixtures" / "probes"
EXIT_OK, EXIT_FAILED, EXIT_MISSED = 0, 1, 3


def probe_file(track: str | Path) -> Path | None:
    """The probe file of a track, by its stem; None where the track has none."""
    path = PROBES / f"{Path(track).stem}.json"
    return path if path.is_file() else None


def load(path: Path) -> dict[str, Any]:
    """A probe file, its probes checked; a ValueError naming what is wrong."""
    document = json.loads(path.read_text(encoding="utf-8"))
    probes = document.get("probes")
    if not isinstance(probes, list) or not probes:
        raise ValueError(f"{path}: no probes")
    for probe in probes:
        if not (
            isinstance(probe, dict)
            and isinstance(probe.get("name"), str)
            and isinstance(probe.get("category"), str)
            and isinstance(probe.get("at_km"), int | float)
        ):
            raise ValueError(f"{path}: a probe is not {{name, category, at_km}}: {probe!r}")  # noqa: TRY004
    if not isinstance(document.get("tolerance_km"), int | float):
        raise ValueError(f"{path}: no tolerance_km")  # noqa: TRY004
    return document


def check(places: dict, probes: dict) -> list[dict[str, Any]]:
    """Each probe against a pass: held where a place of its name, category and tag lies in reach.

    A name is matched whole, case-folded. A miss says what came nearest: the
    same name elsewhere, or nothing of that name.
    """
    tolerance = probes["tolerance_km"]
    rows = []
    for probe in probes["probes"]:
        named = [
            p
            for p in places.get("places") or []
            if (p.get("name") or "").casefold() == probe["name"].casefold()
            and p.get("category") == probe["category"]
            and all((p.get("tags") or {}).get(k) == v for k, v in (probe.get("tag") or {}).items())
        ]
        near = [p for p in named if abs(p["at_km"] - probe["at_km"]) <= tolerance]
        if near:
            found = min(near, key=lambda p: abs(p["at_km"] - probe["at_km"]))
            rows.append({**probe, "held": True, "found_km": found["at_km"]})
        elif named:
            kms = ", ".join(f"{p['at_km']:g}" for p in named)
            rows.append({**probe, "held": False, "reason": f"found at km {kms}, not in reach"})
        else:
            rows.append({**probe, "held": False, "reason": "not in the pass"})
    return rows


def newest_pass(run: Path) -> Path | None:
    """The run's newest discovery pass, by the manifest's number."""
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    rows = [d for d in manifest.get("documents") or [] if d.get("kind") == "places"]
    if not rows:
        return None
    return run / max(rows, key=lambda d: d.get("number") or 0)["path"]


def run_track(run: Path) -> str | None:
    """The track a run was opened on, as its manifest records it."""
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    return (manifest.get("inputs") or {}).get("track")


def check_run(run: Path, path: Path | None = None) -> list[dict[str, Any]] | None:
    """A run's newest pass against its track's probes; None where the track has no probe file.

    A ValueError where the run holds no pass.
    """
    path = path or probe_file(run_track(run) or "")
    if path is None:
        return None
    places = newest_pass(run)
    if places is None:
        raise ValueError(f"{run} holds no discovery pass")
    return check(json.loads(places.read_text(encoding="utf-8")), load(path))


def _cli(*argv: str, cwd: Path) -> dict:
    done = subprocess.run(
        ["uv", "run", "gpx-to-trip", *argv], cwd=cwd, capture_output=True, text=True, check=False
    )
    try:
        envelope = json.loads(done.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError(f"gpx-to-trip {argv[0]}: {done.stderr.strip()[-300:]}") from exc
    if envelope.get("status") == "error":
        raise ValueError(f"gpx-to-trip {argv[0]}: {envelope.get('message')}")
    return envelope


def live(track: Path, work: Path | None = None) -> tuple[Path, list[dict[str, Any]]]:
    """Discovery live over ``track`` in a scratch run, the cache off; the run and each probe.

    A ValueError where the track has no probe file or discovery returned no pass.
    """
    path = probe_file(track)
    if path is None:
        raise ValueError(f"{track} has no probe file in {PROBES}")
    work = work or Path(tempfile.mkdtemp(prefix="probes-"))
    created = _cli(
        "new-run",
        "--slug",
        "probes",
        "--track",
        str(track.resolve()),
        "--runs-dir",
        str(work),
        cwd=REPO,
    )
    run = Path(created["data"]["path"])
    _cli("find-places-along-route", str(track.resolve()), "--run", str(run), "--no-cache", cwd=REPO)
    return run, check_run(run, path) or []


def report(rows: list[dict[str, Any]]) -> list[str]:
    lines = []
    for row in rows:
        mark = "held  " if row["held"] else "MISSED"
        where = f"km {row['found_km']:g}" if row["held"] else row["reason"]
        lines.append(f"{mark} {row['name']} ({row['category']}, km {row['at_km']:g}): {where}")
    return lines


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path, nargs="?", help="A run whose newest pass is checked.")
    parser.add_argument("--probes", type=Path, help="A probe file (default: the run's track's).")
    parser.add_argument("--live", type=Path, help="Run discovery live over this track first.")
    parser.add_argument("--work", type=Path, help="Where the live run is made (default: a temp).")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.live is not None:
            run, rows = live(args.live, args.work)
            print(f"live pass: {run}", file=sys.stderr)
        elif args.run is not None:
            rows = check_run(args.run, args.probes)
            if rows is None:
                print(f"{args.run}: its track has no probe file", file=sys.stderr)
                return EXIT_FAILED
        else:
            parser.error("a run or --live TRACK")
    except (OSError, ValueError, KeyError) as exc:
        print(f"probes: {exc}", file=sys.stderr)
        return EXIT_FAILED
    print(json.dumps(rows, ensure_ascii=False) if args.json else "\n".join(report(rows)))
    return EXIT_OK if all(r["held"] for r in rows) else EXIT_MISSED


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
