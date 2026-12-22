"""The short response: what a command prints by default, and what it left out.

A response's ``data`` is the call's whole account, and the planner reads every
one it receives. Most of it is not what the next step reads: the discovery
call's parameters repeated by every command that reads the pass, absolute
paths, the trip's pacing after it was fixed, a ranking's density bins. So a
command prints a short view by default, the keys the planners' own filters
kept, and lists what it left out by path in ``omitted``, key names without
their values: knowing what is there costs a line, and ``--field`` reads any of
it, since ``--field`` resolves against the whole data (D-02e).

The view is applied where ``--field`` is, after the call is recorded, so a
run's event log holds the call and not the view. Nothing here changes a
document, a figure or an issue: the envelope's ``status``, ``message`` and
``issues`` are the call's whatever the view.

Every command's view does two things: a record of which document the call read
(``places_read``, ``ranking_read``, ``merged_read``, ``request_record``,
``stop_candidates``) shrinks to that document's path, at the top or in each of a
response's ``days``, and a path inside the run is written relative to it. A command's own cut, where it has one, is a
:class:`Shape` in :data:`SHAPES`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.stops import LOCKED_DECISIONS

__all__ = ["SHAPES", "Shape", "short"]

# The records of the document a call read, each a mapping holding its path.
READ_RECORDS = ("places_read", "ranking_read", "merged_read", "request_record", "stop_candidates")


@dataclass(frozen=True)
class Shape:
    """One command's cut of its data, by path; ``*`` steps over every item of a list.

    ``top`` keeps only these top-level keys, where it is given; ``drop`` removes
    each path; ``keep`` keeps only the named keys of each object at a path; and
    ``after`` is a cut no path states, given the data and the list of omitted
    paths to add to.
    """

    top: tuple[str, ...] | None = None
    drop: tuple[str, ...] = ()
    keep: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    after: Callable[[dict[str, Any], list[str]], None] | None = None


def _pacing(data: dict[str, Any], omitted: list[str]) -> None:
    """The trip's pacing cut to the buffer applied and where it came from."""
    pacing = data.get("pacing")
    if not isinstance(pacing, dict):
        return
    sources = pacing.get("sources") or {}
    omitted += [f"pacing.{key}" for key in pacing if key not in ("buffer_h", "sources")]
    omitted += [f"pacing.sources.{key}" for key in sources if key != "buffer_h"]
    data["pacing"] = {
        "buffer_h": pacing.get("buffer_h"),
        "sources": {"buffer_h": sources.get("buffer_h")},
    }


def _positions(data: dict[str, Any], omitted: list[str]) -> None:
    """A position outcome's options counted, not listed: the tool chose no place there.

    An unresolved line keeps its options, which are what the rider is asked
    to choose from (procedure §3.1).
    """
    cut = False
    for candidate in data.get("candidates") or []:
        outcome = candidate.get("outcome") if isinstance(candidate, dict) else None
        if isinstance(outcome, dict) and outcome.get("resolution") == "position":
            considered = outcome.pop("considered", None)
            if considered is not None:
                outcome["considered_count"] = len(considered)
                cut = True
    if cut:
        omitted.append("candidates.*.outcome.considered")


def _failing_checks(data: dict[str, Any], omitted: list[str]) -> None:
    """The checks that warn or fail, and how many passed."""
    checks = data.get("checks")
    if not isinstance(checks, list):
        return
    kept = [check for check in checks if check.get("outcome") != "pass"]
    if len(kept) < len(checks):
        omitted.append("checks")
    data["checks"] = kept
    data["checks_passed"] = len(checks) - len(kept)


_RESOLUTION = Shape(after=_positions)
_WORKER_COUNTS = ("spend", "carried_sources", "budget_note")

SHAPES: dict[str, Shape] = {
    "propose-stages": Shape(drop=("route_bins",), after=_pacing),
    "resolve-stops": _RESOLUTION,
    "save-stop-candidates": _RESOLUTION,
    "settle-stop": _RESOLUTION,
    "rank-candidates": Shape(
        drop=("days.*.topics.*.cluster_bins", "days.*.topics.*.clusters"),
        keep={
            "days.*.topics.*.places.*": (
                "ref",
                "name",
                "rank",
                "at_km",
                "categories",
                "trigger",
                "alternative",
                "cluster",
                "first_line",
                "summary_tier",
                "name_only",
            )
        },
    ),
    "query-ranking": Shape(
        keep={
            "days.*.topics.*.places.*": (
                "ref",
                "name",
                "rank",
                "at_km",
                "first_line",
                "trigger",
                "alternative",
                "cluster",
                "summary_tier",
                "name_only",
                "standing",
                "represented_by",
            )
        }
    ),
    "query-places": Shape(drop=("breakdown", "breakdown_omitted", "source_ids")),
    "find-places-along-route": Shape(drop=("bins", "detail", "route_bins")),
    "prefetch-references": Shape(
        drop=("geosearches",),
        keep={"fetched.*": ("candidate_ref", "name", "ok", "first_line", "error")},
    ),
    "validate-plan": Shape(after=_failing_checks),
    "save-request": Shape(
        top=(
            "path",
            "version",
            "track",
            "stop_lines",
            "open_questions",
            LOCKED_DECISIONS,
            "note",
        )
    ),
    "query-research": Shape(drop=("candidates.*.failed_research", "unreached.*.failed_research")),
    "save-worker-result": Shape(drop=_WORKER_COUNTS),
    "merge-research": Shape(drop=_WORKER_COUNTS),
    "inspect-route": Shape(drop=("profile.bins",)),
}


def short(command: str, data: Any, run_dir: Path | None) -> Any:
    """``data`` as ``command`` prints it by default, with ``omitted`` naming what was cut.

    ``data`` itself is not changed: the view is a copy, and ``--field`` reads
    the original. Data that is not an object is returned as it is.
    """
    if not isinstance(data, dict):
        return data
    view = _relative(_copy(data), run_dir)
    omitted: list[str] = []
    days = view.get("days")
    holders = [("", view)] + [
        ("days.*.", day)
        for day in (days if isinstance(days, list) else [])
        if isinstance(day, dict)
    ]
    for prefix, holder in holders:
        for key in READ_RECORDS:
            record = holder.get(key)
            if isinstance(record, dict) and "path" in record:
                omitted += [f"{prefix}{key}.{name}" for name in record if name != "path"]
                holder[key] = record["path"]
    omitted = list(dict.fromkeys(omitted))
    shape = SHAPES.get(command)
    if shape is not None:
        if shape.top is not None:
            omitted += [key for key in view if key not in shape.top]
            view = {key: value for key, value in view.items() if key in shape.top}
        for path in shape.drop:
            if _remove(view, path.split(".")):
                omitted.append(path)
        for path, kept in shape.keep.items():
            names: list[str] = []
            _retain(view, path.split("."), kept, names)
            omitted += [f"{path}.{name}" for name in dict.fromkeys(names)]
        if shape.after is not None:
            shape.after(view, omitted)
    if omitted:
        view["omitted"] = omitted
    return view


def _copy(value: Any) -> Any:
    """A deep copy of plain JSON-like data."""
    if isinstance(value, dict):
        return {key: _copy(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_copy(item) for item in value]
    return value


def _relative(value: Any, run_dir: Path | None) -> Any:
    """Every path inside the run written relative to it; anything else as it was."""
    if run_dir is None:
        return value
    prefix = f"{run_dir}/"
    if isinstance(value, str) and value.startswith(prefix):
        return value[len(prefix) :]
    if isinstance(value, dict):
        return {key: _relative(item, run_dir) for key, item in value.items()}
    if isinstance(value, list):
        return [_relative(item, run_dir) for item in value]
    return value


def _remove(current: Any, steps: list[str]) -> bool:
    """Delete the path ``steps`` reach; whether anything was there."""
    step, rest = steps[0], steps[1:]
    if step == "*":
        found = False
        for item in current if isinstance(current, list) else []:
            found = _remove(item, rest) or found
        return found
    if not isinstance(current, dict) or step not in current:
        return False
    if not rest:
        del current[step]
        return True
    return _remove(current[step], rest)


def _retain(current: Any, steps: list[str], kept: tuple[str, ...], names: list[str]) -> None:
    """Keep only ``kept`` in each object ``steps`` reach, naming the keys removed."""
    if not steps:
        if isinstance(current, dict):
            for name in [name for name in current if name not in kept]:
                names.append(name)
                del current[name]
        return
    step, rest = steps[0], steps[1:]
    if step == "*":
        for item in current if isinstance(current, list) else []:
            _retain(item, rest, kept, names)
    elif isinstance(current, dict) and step in current:
        _retain(current[step], rest, kept, names)
