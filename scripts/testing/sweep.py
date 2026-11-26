"""A sweep over a rule's inputs: every case, every relation, grouped, for each version.

    uv run python scripts/testing/sweep.py [--case merge|spacing] [--ref REF ...] [--json]

Testing § 4, *A sweep*. A metamorphic test: no expected output, only
relations between runs of the same code. Both cases sweep one rule's inputs,
the merge of a rider's stop into the day's rule stops
(`schedule.derive_stop_plan`, D-85):

- the base: a flat 80 km day at 20 km/h, in 1 km legs, under three request
  shapes: the default, a 5-minute break every hour, a 20-minute meal;
- the axis: one stated stop at every half km from 0.5 to 79, times 0, 1, 5,
  10, 15, 20 and 30 minutes (1,106 cases a shape);
- the case (`CASES`), which names the relations counted on every case:
  `merge` the day's time off and the stop's own figure, `spacing` where the
  day's breaks fall (D-85's positional spacing, D-14's totals), with the
  figures it was first measured by.

Each `--ref` is a version: a commit, whose `src/` is extracted with `git
archive` into a temporary folder, or `worktree`, the working tree. Each runs
in its own process (`--worker`), so two versions of the package never share
one interpreter; the repository is not written to. Default: `HEAD` and
`worktree`, a change against its commit.

The report, per version side by side: each relation's breaks per shape, the
case's figures, and the outcome groups -- the relations a case breaks and the
warnings it drew -- each with its count and first input, so a person reads a
handful of rows and not thousands. A relation the case accepts fails: exit 3
where the last version breaks it. The others are reported and fail nothing,
until the owner accepts one. Exit codes: 0 no accepted relation broken; 3 one
is; 1 not run, the reason on stderr.
"""

from __future__ import annotations

import argparse
import io
import itertools
import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
DAY_KM = 80
SPEED_KMH = 20.0
POSITIONS_KM = [n / 2 for n in range(1, 159)]  # 0.5 .. 79.0
MINUTES = (0.0, 1.0, 5.0, 10.0, 15.0, 20.0, 30.0)
STOP_NAME = "The rider's stop"
# The request shapes the base day is swept under, as a request states them.
SHAPES: dict[str, dict[str, Any]] = {
    "default": {},
    "5-min rhythm": {
        "preferences": {"break_every": {"every": {"minutes": 60}, "minutes": 5}},
    },
    "20-min meal": {"rider": {"meal_minutes": 20}},
}
MERGE = {
    "stated": "a stated figure is the stop's",
    "adding": "adding a stop never gives less time off",
    "warned": "less time off is never unwarned",
    "longer": "a longer stop never gives less time off",
}
SPACING = {
    "removed": "adding a stop never removes a rule stop",
    "reset": "a rule stop is removed only by a fold into the stop, never by the reset alone",
    "gap": "adding a stop never lengthens the longest gap between stops",
    "rest_gap": "adding a stop never lengthens the longest gap between rests",
    "rest_gap_window": (
        "adding a stop never lengthens the longest gap between rests by more than the "
        "window a mark may move in (A-18)"
    ),
}


# --- the worker: one version, in its own process ------------------------------------


def _request(shape: dict[str, Any]) -> dict[str, Any]:
    request = {
        "title": "A flat 80 km day",
        "track": "none.gpx",
        "default_start_time": "09:00",
        "rider": {"avg_speed_kmh": SPEED_KMH},
    }
    for key, value in shape.items():
        request[key] = {**request.get(key, {}), **value}
    return request


def _longest_gap(at_km: list[float]) -> float:
    """The longest stretch of the day, in km, with no stop at either end but the day's own."""
    marks = sorted({0.0, float(DAY_KM), *(km for km in at_km if km is not None)})
    return round(max(b - a for a, b in itertools.pairwise(marks)), 3)


def outcomes() -> dict[str, Any]:
    """Every case of every shape on the package this process imports."""
    from gpx_to_trip.models import TripRequest
    from gpx_to_trip.pacing import trip_pacing
    from gpx_to_trip.schedule import AREA_STRETCH_H, Leg, StopAddition, derive_stop_plan

    legs = [Leg(from_km=float(k), to_km=float(k + 1), ascent_m=0.0) for k in range(DAY_KM)]

    def measured(pacing, additions) -> dict[str, Any]:
        plan = derive_stop_plan(legs, pacing, additions)
        # The rule's stops, and the rider's after the merge, which sit beside them.
        mine = [a for a in plan.additions if a.name == STOP_NAME]
        # A rest is a stop holding the break or the meal: the rule's, or the
        # rider's that a mark folded into (its purposes beyond its own kind).
        rests = [s["at_km"] for s in plan.stops if s["kind"] in ("rest", "meal")]
        rests += [
            a.at_km for a in plan.additions if {"rest", "meal"} & (set(a.purposes) - {a.kind})
        ]
        return {
            "off": round(
                sum(s["duration_min"] for s in plan.stops) + sum(a.minutes for a in plan.additions),
                3,
            ),
            "stop": mine[0].minutes if mine else None,
            "warnings": sorted({f.code for f in plan.findings if f.severity == "warning"}),
            "rule_stops": len(plan.stops),
            "folded": bool(mine)
            and bool({"rest", "meal"} & (set(mine[0].purposes) - {mine[0].kind})),
            "gap": _longest_gap(
                [s["at_km"] for s in plan.stops] + [a.at_km for a in plan.additions]
            ),
            "rest_gap": _longest_gap(rests),
        }

    out: dict[str, Any] = {}
    for name, shape in SHAPES.items():
        pacing = trip_pacing(TripRequest.model_validate(_request(shape)), buffer_h=None)
        # A-18's window, in km at the day's speed: how far a mark may move.
        window_km = AREA_STRETCH_H * SPEED_KMH
        cases = []
        for km in POSITIONS_KM:
            for minutes in MINUTES:
                addition = StopAddition(
                    name=STOP_NAME,
                    minutes=minutes,
                    placed_by="rider",
                    at_km=km,
                    minutes_origin="rider",
                )
                cases.append({"km": km, "minutes": minutes, **measured(pacing, [addition])})
        out[name] = {"base": measured(pacing, []), "cases": cases, "window_km": window_km}
    return out


# --- the relations ------------------------------------------------------------------


def broken_merge(shape: dict[str, Any]) -> list[set[str]]:
    """The merge's relations each case of one shape breaks, in the cases' order."""
    base = shape["base"]
    previous: dict[float, dict] = {}
    out = []
    for case in shape["cases"]:
        breaks = set()
        if case["stop"] != case["minutes"]:
            breaks.add("stated")
        if case["off"] < base["off"]:
            breaks.add("adding")
            # Any warning counts, so where the base day already warns (the
            # 5-minute rhythm, under the effort floor) this relation sees nothing.
            if not case["warnings"]:
                breaks.add("warned")
        before = previous.get(case["km"])
        if before is not None and case["off"] < before["off"]:
            breaks.add("longer")
        previous[case["km"]] = case
        out.append(breaks)
    return out


def broken_spacing(shape: dict[str, Any]) -> list[set[str]]:
    """The spacing's relations each case of one shape breaks, in the cases' order."""
    base = shape["base"]
    out = []
    for case in shape["cases"]:
        breaks = set()
        if case["rule_stops"] < base["rule_stops"]:
            breaks.add("removed")
            if not case["folded"]:
                breaks.add("reset")
        if case["gap"] > base["gap"]:
            breaks.add("gap")
        if case["rest_gap"] > base["rest_gap"]:
            breaks.add("rest_gap")
        if case["rest_gap"] > base["rest_gap"] + shape["window_km"]:
            breaks.add("rest_gap_window")
        out.append(breaks)
    return out


def figures_spacing(shape: dict[str, Any], per_case: list[set[str]]) -> dict[str, Any]:
    """Positions where a stop removes a rule stop, at 0 and at 1-30 min, and by the reset."""

    def positions(relation: str, stated) -> int:
        return len(
            {
                c["km"]
                for c, b in zip(shape["cases"], per_case, strict=True)
                if relation in b and stated(c["minutes"])
            }
        )

    return {
        "removes_at_0_min": positions("removed", lambda m: m == 0),
        "removes_at_1_30_min": positions("removed", lambda m: m > 0),
        "of_them_by_the_reset_alone": positions("reset", lambda m: m > 0),
        "longest_gap_base_km": shape["base"]["gap"],
        "longest_rest_gap_base_km": shape["base"]["rest_gap"],
        "longest_rest_gap_km": max(c["rest_gap"] for c in shape["cases"]),
        "window_km": shape["window_km"],
    }


# Each case: its relations, the one the owner accepted (which fails), what
# counts them, and the figures it was first measured by.
CASES: dict[str, dict[str, Any]] = {
    "merge": {
        "relations": MERGE,
        # Accepted by the owner (2026-11-23, slice 8e's group 2).
        "accepted": ("longer",),
        "broken": broken_merge,
        "figures": None,
    },
    "spacing": {
        "relations": SPACING,
        "accepted": (),
        "broken": broken_spacing,
        "figures": figures_spacing,
    },
}
RELATIONS = MERGE
ACCEPTED = CASES["merge"]["accepted"]


def broken(shape: dict[str, Any]) -> list[set[str]]:
    """The merge's relations, as ``broken_merge``: the first case's name for them."""
    return broken_merge(shape)


def report(versions: dict[str, dict[str, Any]], case: str = "merge") -> dict[str, Any]:
    """Per relation and shape the breaks of each version, the figures, and the outcome groups."""
    spec = CASES[case]
    relations = spec["relations"]
    counts: dict[str, dict[str, dict[str, int]]] = {}
    figures: dict[str, dict[str, Any]] = {}
    groups: dict[tuple, dict[str, Any]] = {}
    for ref, shapes in versions.items():
        for name, shape in shapes.items():
            per_case = spec["broken"](shape)
            row = counts.setdefault(name, {r: {} for r in relations})
            for relation in relations:
                row[relation][ref] = sum(1 for b in per_case if relation in b)
            if spec["figures"] is not None:
                figures.setdefault(name, {})[ref] = spec["figures"](shape, per_case)
            for item, breaks in zip(shape["cases"], per_case, strict=True):
                key = (name, tuple(r for r in relations if r in breaks), tuple(item["warnings"]))
                group = groups.setdefault(
                    key,
                    {
                        "shape": name,
                        "breaks": list(key[1]),
                        "warnings": list(key[2]),
                        "count": {},
                        "first": {},
                    },
                )
                group["count"][ref] = group["count"].get(ref, 0) + 1
                group["first"].setdefault(
                    ref,
                    {
                        "km": item["km"],
                        "minutes": item["minutes"],
                        "stop": item["stop"],
                        "off": item["off"],
                        "base_off": shape["base"]["off"],
                        "rest_gap": item["rest_gap"],
                        "base_rest_gap": shape["base"]["rest_gap"],
                    },
                )
    return {
        "case": case,
        "relations": relations,
        "accepted": list(spec["accepted"]),
        "versions": list(versions),
        "cases_per_shape": len(POSITIONS_KM) * len(MINUTES),
        "breaks": counts,
        **({"figures": figures} if figures else {}),
        "groups": sorted(
            groups.values(), key=lambda g: (list(SHAPES).index(g["shape"]), g["breaks"])
        ),
    }


def accepted_broken(result: dict[str, Any], ref: str) -> dict[str, dict[str, int]]:
    """Each accepted relation's breaks per shape on ``ref``, where there are any."""
    return {
        relation: {
            shape: row[relation][ref]
            for shape, row in result["breaks"].items()
            if row[relation][ref]
        }
        for relation in result["accepted"]
        if any(row[relation][ref] for row in result["breaks"].values())
    }


# --- the versions -------------------------------------------------------------------


def _source(ref: str, scratch: Path) -> Path:
    """The ``src/`` folder of ``ref``: the working tree's, or a commit's, extracted."""
    if ref == "worktree":
        return REPO / "src"
    archive = subprocess.run(
        ["git", "-C", str(REPO), "archive", ref, "src"], check=True, capture_output=True
    ).stdout
    target = scratch / ref.replace("/", "_")
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(target, filter="data")
    return target / "src"


def run_version(ref: str, scratch: Path) -> dict[str, Any]:
    """``outcomes()`` in a process importing ``ref``'s package and no other."""
    src = _source(ref, scratch)
    done = subprocess.run(
        [sys.executable, "-I", __file__, "--worker", str(src)],
        check=False,
        capture_output=True,
        text=True,
    )
    if done.returncode != 0:
        raise ValueError(f"{ref}: the worker failed: {done.stderr.strip()[-500:]}")
    return json.loads(done.stdout)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--ref",
        action="append",
        default=None,
        help="A version to sweep: a commit, or worktree (default: HEAD and worktree).",
    )
    parser.add_argument(
        "--case", choices=sorted(CASES), default="merge", help="The case swept (default: merge)."
    )
    parser.add_argument("--worker", type=Path, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--json", action="store_true", help="The groups' whole rows.")
    args = parser.parse_args(argv)
    if args.worker is not None:
        sys.path.insert(0, str(args.worker))
        # The environment's own packages (pydantic) stay importable under -I.
        print(json.dumps(outcomes()))
        return 0
    refs = args.ref or ["HEAD", "worktree"]
    try:
        with tempfile.TemporaryDirectory(prefix="sweep-") as scratch:
            versions = {ref: run_version(ref, Path(scratch)) for ref in refs}
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"sweep: {error}", file=sys.stderr)
        return 1
    result = report(versions, args.case)
    if not args.json:
        for group in result["groups"]:
            group["first"] = group["first"].get(refs[-1]) or next(iter(group["first"].values()))
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 3 if accepted_broken(result, refs[-1]) else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
