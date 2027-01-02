"""The short response: what a command prints by default, and what it left out.

A response's ``data`` is the call's whole account, and the planner reads every
one it receives. Most of it is not what the next step reads: the discovery
call's parameters repeated by every command that reads the pass, absolute
paths, the trip's pacing after it was fixed, a ranking's density bins. So a
command prints a short view by default, the keys the planners' own filters
kept, and lists what it left out by path in ``omitted``, key names without
their values: knowing what is there costs a line, and ``--field`` reads any of
it, since ``--field`` resolves against the whole data, widened by the keys the
view adds (:func:`widened`, D-02e).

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

__all__ = ["SHAPES", "Shape", "short", "widened"]

# The records of the document a call read, each a mapping holding its path.
READ_RECORDS = (
    "places_read",
    "ranking_read",
    "merged_read",
    "request_record",
    "stop_candidates",
    "stages_read",
)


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
    """The trip's pacing cut to the buffer applied, the trip's and each day's, and whose it is."""
    pacing = data.get("pacing")
    if not isinstance(pacing, dict):
        return
    sources = pacing.get("sources") or {}
    days = "assumed_buffer_days"
    omitted += [f"pacing.{key}" for key in pacing if key not in ("buffer_h", "sources", days)]
    omitted += [f"pacing.sources.{key}" for key in sources if key != "buffer_h"]
    data["pacing"] = {
        "buffer_h": pacing.get("buffer_h"),
        "sources": {"buffer_h": sources.get("buffer_h")},
        **({days: pacing[days]} if days in pacing else {}),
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


def _ranked_page(data: dict[str, Any], omitted: list[str]) -> None:
    """A page of the order without what only a lookup needs: every place on it is ranked.

    Asked by name or reference, an entry the order does not hold says why.
    """
    filters = data.get("filters") or {}
    if filters.get("names") or filters.get("refs"):
        return
    for key in ("standing", "represented_by"):
        if _remove(data, ["days", "*", "topics", "*", "places", "*", key]):
            omitted.append(f"days.*.topics.*.places.*.{key}")


def _outlines(data: dict[str, Any], omitted: list[str]) -> None:
    """Each model by its outline, the JSON Schema named by the path that reads it."""
    for name in data.get("models") or {}:
        if _remove(data, ["models", name, "schema"]):
            omitted.append(f"models.{name}.schema")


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
# What the next step reads of a saved request, saved or read again: one cut, so the
# two answers for a version cannot differ.
_REQUEST = Shape(
    top=(
        "path",
        "version",
        "track",
        "start_date_text",
        "stop_lines",
        "open_questions",
        LOCKED_DECISIONS,
        "note",
    )
)
_WORKER_COUNTS = ("spend", "carried_sources", "budget_note")

# What the next step reads of a proposed variant (procedure §4): which to
# select, and whether it meets the hard limits; and of each day its span, its
# load, its finish, its night and how many stops it holds. ``readings`` and
# each day's spare-time outcome and issue codes stay, since §4.1 asks the
# rider from them. The rest of a variant, a day's clock times and stop rows
# included, is ``query-stages --variant <id> [--day <n>]``'s.
_VARIANT_KEPT = (
    "variant_id",
    "area_based",
    "day_count",
    "meets_hard_limits",
    "readings",
    "days",
)
_DAY_KEPT = ("day", "start_km", "end_km", "distance_km", "ascent_m", "finish_time", "night")


def _variants(data: dict[str, Any], omitted: list[str]) -> None:
    """Each variant cut to what selecting one reads, each day to a row of its figures."""
    names: list[str] = []
    for variant in data.get("variants") or []:
        if not isinstance(variant, dict):
            continue
        outcomes = {
            entry.get("day"): entry.get("outcome")
            for entry in variant.get("spare_time") or []
            if isinstance(entry, dict)
        }
        for day in variant.get("days") or []:
            if not isinstance(day, dict):
                continue
            row = {key: day[key] for key in _DAY_KEPT if key in day}
            row["spare_time_outcome"] = outcomes.get(day.get("day"))
            row["issue_codes"] = [i.get("code") for i in day.get("issues") or []]
            row["counts"] = {"stops": len(day.get("stops") or [])}
            names += [f"variants.*.days.*.{key}" for key in day if key not in _DAY_KEPT]
            day.clear()
            day.update(row)
        for key in [key for key in variant if key not in _VARIANT_KEPT]:
            names.append(f"variants.*.{key}")
            del variant[key]
    omitted += list(dict.fromkeys(names))


def _proposal(data: dict[str, Any], omitted: list[str]) -> None:
    _pacing(data, omitted)
    _variants(data, omitted)


# Each step's part of ``apply-change``'s data, and the command whose view it takes.
_CHANGE_PARTS = {
    "request": "save-request",
    "stops": "resolve-stops",
    "proposal": "propose-stages",
    "selection": "select-variant",
    "ranking": "rank-candidates",
}
# What a reply to the rider's answer reads of each part beside its command's own view (D-122).
_CHANGE_KEPT = {
    "request": ("path", "version", "open_questions"),
    "stops": ("path", "version", "candidates", "changed", "carried"),
    "proposal": ("path", "version", "pacing", "reach", "variants", "outline", "outline_areas"),
    "selection": ("path", "version", "variant_id", "repeated", "day_view"),
    "ranking": ("days",),
}

# Each ranked day's candidates by name; the rest of a ranking is query-ranking's.
_CHANGE_RANKED = {
    "days.*": ("day", "path", "version", "topics"),
    "days.*.topics.*": ("worker", "quota", "counts", "cut", "thin_stretches", "places"),
    "days.*.topics.*.places.*": ("rank", "ref", "name", "at_km", "trigger", "alternative"),
}


def _change(data: dict[str, Any], omitted: list[str]) -> None:
    """Each step's answer cut to what the reply needs, by its own command's view first.

    The lines that changed or are unresolved; the variant chosen, or every one
    where the choice is still to make, each day with its issues, which the
    rider is told or asked and no ``day_view`` holds (D-89).
    """
    chosen = (data.get("selection") or {}).get("variant_id")
    for part, command in _CHANGE_PARTS.items():
        whole = data.get(part)
        if not isinstance(whole, dict):
            continue
        view = short(command, whole, None)
        names = view.pop("omitted", [])
        if part == "stops":
            told = set(whole.get("changed") or [])
            lines = view.get("candidates") or []
            view["candidates"] = [
                line
                for line in lines
                if line["candidate_id"] in told or line["outcome"]["resolution"] == "unresolved"
            ]
            if len(view["candidates"]) < len(lines):
                names.append("candidates")
        if part == "proposal":
            for variant, full in zip(view["variants"], whole["variants"], strict=True):
                for day, full_day in zip(variant["days"], full["days"], strict=True):
                    del day["issue_codes"]
                    day["issues"] = full_day["issues"]
            names = [name for name in names if name != "variants.*.days.*.issues"]
            if chosen is not None:
                view["variants"] = [v for v in view["variants"] if v["variant_id"] == chosen]
                names.append("variants")
            if whole["variants"]:
                # The nights are pinned: the outline they were pinned from is past.
                view.pop("outline", None)
                view.pop("outline_areas", None)
                names += ["outline", "outline_areas"]
        if part == "ranking":
            for path, keys in _CHANGE_RANKED.items():
                cut: list[str] = []
                _retain(view, path.split("."), keys, cut)
                names += [f"{path}.{name}" for name in dict.fromkeys(cut)]
        kept = _CHANGE_KEPT[part]
        names += [key for key in view if key not in kept]
        data[part] = {key: value for key, value in view.items() if key in kept}
        # Once per key of the part, one cut within included: a path each was a fifth of the view.
        omitted += [f"{part}.{key}" for key in dict.fromkeys(n.split(".")[0] for n in names)]


SHAPES: dict[str, Shape] = {
    "apply-change": Shape(after=_change),
    "propose-stages": Shape(drop=("route_bins",), after=_proposal),
    "resolve-stops": _RESOLUTION,
    "save-stop-candidates": _RESOLUTION,
    "settle-stop": _RESOLUTION,
    "rank-candidates": Shape(
        drop=("days.*.topics.*.clusters",),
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
                "cluster_places",
                "cluster_more",
                "cluster_area",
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
                "offset_m",
                "first_line",
                "article_search",
                "trigger",
                "alternative",
                "cluster_places",
                "cluster_more",
                "cluster_area",
                "standing",
                "represented_by",
            )
        },
        after=_ranked_page,
    ),
    "query-places": Shape(
        drop=("breakdown", "breakdown_omitted", "source_ids"),
        keep={
            "places.*": (
                "ref",
                "name",
                "category",
                "kind",
                "at_km",
                "offset_m",
                "detour_min",
                "from_near_m",
                "opening_hours",
            )
        },
    ),
    "query-stages": Shape(drop=("variant.days.*.settlements",)),
    "find-places-along-route": Shape(drop=("bins", "detail", "route_bins")),
    "prefetch-references": Shape(
        drop=("geosearches",),
        keep={"fetched.*": ("candidate_ref", "name", "ok", "first_line", "error")},
    ),
    "validate-plan": Shape(after=_failing_checks),
    "save-request": _REQUEST,
    "query-request": _REQUEST,
    "query-research": Shape(drop=("candidates.*.failed_research", "unreached.*.failed_research")),
    "save-worker-result": Shape(drop=_WORKER_COUNTS),
    "merge-research": Shape(drop=_WORKER_COUNTS),
    "inspect-route": Shape(drop=("profile.bins",)),
    "schema": Shape(after=_outlines),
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


def widened(data: Any, view: Any) -> Any:
    """``data`` with the keys only its short ``view`` holds: what ``--field`` reads.

    A view can add a key the data lacks (``checks_passed``, a position's
    ``considered_count``, a proposal day's ``counts``), and a projection of the
    data alone refused every one the caller had just read. The data wins on a
    key both hold, so every figure ``--field`` read before reads the same; two
    objects merge key by key, and two lists item by item where their lengths
    match. A list the view shortened (``validate-plan``'s ``checks``) is the
    data's, whole, since its items no longer pair.
    """
    if isinstance(data, dict) and isinstance(view, dict):
        merged = dict(data)
        for key, value in view.items():
            merged[key] = widened(data[key], value) if key in data else value
        return merged
    if isinstance(data, list) and isinstance(view, list) and len(data) == len(view):
        return [widened(item, seen) for item, seen in zip(data, view, strict=True)]
    return data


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
