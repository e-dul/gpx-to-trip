"""The shared graders: properties a run's documents must hold, whatever wrote them.

    uv run python scripts/testing/grade_run.py RUN [--record driven|trial] [--dialogue PATH]
        [--scenario SCENARIO.json] [--json]

Testing § 4. A state and trace grader: it reads a run's documents, its event
log and its dialogue, never a transcript or the code that wrote them, so it
grades a replay, a trial and a recorded run alike. Each property names the
documents it reads, its pass condition and the known-bad case its test builds
(`tests/scripts/test_grade_run.py`); the table is testing § 4's.

Every property reads the run's newest plan version (`plans/plan-v<N>.json`)
and what that plan's manifest row derives from, directly or through the rows
before it. An outcome is `pass`, `warn`, `fail` or `skip` (the run holds
nothing the property reads); with a scenario, a property the scenario expects
to fail is `xfail` when it fails and `fail` when it passes (strict).

`--record` says whose dialogue the run holds: `trial`, written by a trial's
runner from the messages it sent and received, or `driven` (the default), a
driven run's export from the harness transcript, which may be partial or
missing (D-97). Only `rider_turn_after_last_save` reads it.

Exit codes: 0 no property failed; 3 one failed; 1 not graded, the reason on
stderr. Standard library only.
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

EXIT_OK, EXIT_FAILED, EXIT_PROPERTY_FAILED = 0, 1, 3
RECORDS = ("driven", "trial")
SEVERITY = {"pass": 0, "warn": 1, "fail": 2}
# Minutes and kilometres are compared to this tolerance: the documents round.
MINUTES_TOLERANCE = 0.5
KM_TOLERANCE = 0.01
# A stretch this long with nothing found in any category searched is not what
# a route looks like: a cut or truncated answer (owner, 2026-11-24).
EMPTY_STRETCH_KM = 5.0
# Counts a route-bins row derives from another category's, so never a finding of its own.
DERIVED_COUNTS = frozenset({"rest_sheltered"})


@dataclass(frozen=True)
class Outcome:
    property: str
    outcome: str
    message: str
    reads: tuple[str, ...] = ()


# --- the run, as a grader reads it ----------------------------------------------------


def document_rows(path: Path) -> list[dict]:
    """A run's document rows, oldest first: an old run's manifest rows, then ``documents.jsonl``.

    The rule ``gpx_to_trip.runs.Run.documents`` reads by (D-45), restated
    here because a grader reads a run independently of the code that wrote
    it; the scripts that import no package read rows through this.
    """
    try:
        manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        manifest = {}
    rows = list(manifest.get("documents") or []) if isinstance(manifest, dict) else []
    log = path / "documents.jsonl"
    if log.is_file():
        lines = log.read_text(encoding="utf-8").splitlines()
        rows += json.loads("[" + ",".join(line for line in lines if line.strip()) + "]")
    return [row for row in rows if isinstance(row, dict)]


class Run:
    """A run directory's manifest, documents and log, read and never written."""

    def __init__(self, path: Path, dialogue: Path | None = None):
        self.path = path
        self.manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        self.rows = {row["path"]: row for row in document_rows(path)}
        self._dialogue = dialogue

    @property
    def status(self) -> str | None:
        return self.manifest.get("status")

    def json(self, relative: str) -> dict:
        return json.loads((self.path / relative).read_text(encoding="utf-8"))

    def of_kind(self, kind: str) -> list[dict]:
        """Rows of one kind, oldest first."""
        return sorted(
            (row for row in self.rows.values() if row["kind"] == kind),
            key=lambda row: (row.get("number") or 0, row["path"]),
        )

    def newest(self, kind: str) -> dict | None:
        rows = self.of_kind(kind)
        return rows[-1] if rows else None

    def ancestors(self, relative: str) -> list[str]:
        """Every document ``relative`` was derived from, through the rows, nearest first."""
        seen: list[str] = []
        queue = list(self.rows.get(relative, {}).get("derived_from") or [])
        while queue:
            path = queue.pop(0)
            if path in seen:
                continue
            seen.append(path)
            queue.extend(self.rows.get(path, {}).get("derived_from") or [])
        return seen

    def ancestor(self, relative: str, kind: str) -> str | None:
        return next(
            (p for p in self.ancestors(relative) if self.rows.get(p, {}).get("kind") == kind), None
        )

    def events(self) -> list[dict]:
        path = self.path / "events.jsonl"
        if not path.is_file():
            return []
        with path.open(encoding="utf-8") as stream:
            return [json.loads(line) for line in stream if line.strip()]

    def dialogue_path(self) -> Path | None:
        """The dialogue named, else the export inside the run, else beside a closed one."""
        for candidate in (
            self._dialogue,
            self.path / "dialogue.jsonl",
            self.path.parent / f"{self.path.name}-dialogue.jsonl",
        ):
            if candidate is not None and candidate.is_file():
                return candidate
        return None

    def plan(self) -> tuple[str, dict] | None:
        row = self.newest("plan")
        return None if row is None else (row["path"], self.json(row["path"]))

    def validation_of(self, plan_path: str) -> tuple[str, dict] | None:
        rows = [r for r in self.of_kind("validation") if plan_path in (r.get("derived_from") or [])]
        return None if not rows else (rows[-1]["path"], self.json(rows[-1]["path"]))


def _minutes(stop: dict) -> float:
    """A planned stop's minutes: ``minutes`` from 0.70.0, ``duration_min`` before."""
    return stop["minutes"] if "minutes" in stop else stop["duration_min"]


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _clock_minutes(value: str, offset_days: int = 0) -> int:
    hours, minutes = value.split(":")[:2]
    return offset_days * 24 * 60 + int(hours) * 60 + int(minutes)


def _stops(plan: dict) -> Iterable[tuple[int, dict]]:
    for day in plan.get("days") or []:
        for stop in day.get("stops") or []:
            yield day["day"], stop


def _check(validation: dict | None, code: str) -> str | None:
    if validation is None:
        return None
    return next((c["outcome"] for c in validation["checks"] if c["check"] == code), None)


# --- the properties --------------------------------------------------------------------


def stated_minutes_stand(run: Run, record: str) -> Outcome:
    """A stop the rider gave minutes keeps them, or its line is reported unresolved.

    Reads the plan's stops (``candidate_id``, ``minutes``,
    ``minutes_origin``) and ``unresolved_stops``, and the stop candidates the
    plan's row derives from (``reading.minutes``). Known bad: the lake's line
    read as 30 minutes, planned at 20.
    """
    name = "stated_minutes_stand"
    found = run.plan()
    if found is None:
        return Outcome(name, "skip", "No plan saved.")
    plan_path, plan = found
    candidates_path = run.ancestor(plan_path, "stop-candidates")
    if candidates_path is None:
        return Outcome(name, "skip", "The plan derives from no stop candidates.", (plan_path,))
    reads = (plan_path, candidates_path)
    unresolved = {entry.get("candidate_id") for entry in plan.get("unresolved_stops") or []}
    by_candidate: dict[str, list[dict]] = {}
    for _, stop in _stops(plan):
        by_candidate.setdefault(stop.get("candidate_id"), []).append(stop)
    stated = 0
    broken = []
    for candidate in run.json(candidates_path)["candidates"]:
        minutes = candidate["reading"].get("minutes")
        if minutes is None:
            continue
        stated += 1
        cid = candidate["candidate_id"]
        stops = by_candidate.get(cid, [])
        if cid in unresolved or any(
            abs(_minutes(stop) - minutes) <= MINUTES_TOLERANCE
            and stop.get("minutes_origin") in ("rider", "source")
            for stop in stops
        ):
            continue
        given = ", ".join(f"{_minutes(s):g} ({s.get('minutes_origin')})" for s in stops)
        broken.append(
            f"{candidate['reading']['line']!r}: {minutes:g} stated, planned {given or 'nowhere'}"
        )
    if broken:
        return Outcome(
            name, "fail", "A rider's minutes did not stand: " + "; ".join(broken) + ".", reads
        )
    return Outcome(name, "pass", f"{stated} line(s) with stated minutes keep them.", reads)


def lock_is_kept(run: Run, record: str) -> Outcome:
    """A locked decision stays in every later request version unless released, and reaches the plan.

    Reads every ``input/request-record-v<N>.json`` (``request.locked_decisions``,
    ``released[].line``), the plan (``request.locked_decisions``, its stops'
    ``candidate_id``, ``unresolved_stops``) and its stop candidates
    (``reading.field == "locked_decisions"``). Known bad: request v2 drops v1's
    lock with no release, the plan holds no stop for a lock read as one, or no
    day ends at a lock read as a day's end (a pin, D-103). A stop line read
    with a day is an off-ride stop on that day (D-107), never a pin.
    """
    name = "lock_is_kept"
    versions = run.of_kind("request-record")
    reads = tuple(row["path"] for row in versions)
    broken = []
    for before, after in itertools.pairwise(versions):
        older, newer = run.json(before["path"]), run.json(after["path"])
        released = {entry["line"] for entry in newer.get("released") or []}
        kept = set(newer["request"].get("locked_decisions") or [])
        for line in older["request"].get("locked_decisions") or []:
            if line not in kept and line not in released:
                broken.append(f"{after['path']} drops {line!r} with no release")
    found = run.plan()
    if found is not None:
        plan_path, plan = found
        reads += (plan_path,)
        request_path = run.ancestor(plan_path, "request-record")
        if request_path is not None:
            locks = run.json(request_path)["request"].get("locked_decisions") or []
            missing = [
                line
                for line in locks
                if line not in (plan["request"].get("locked_decisions") or [])
            ]
            broken += [f"the plan's request leaves out {line!r}" for line in missing]
        candidates_path = run.ancestor(plan_path, "stop-candidates")
        if candidates_path is not None:
            reads += (candidates_path,)
            answered = {stop.get("candidate_id") for _, stop in _stops(plan)}
            answered |= {e.get("candidate_id") for e in plan.get("unresolved_stops") or []}
            ends = {day["day"]: day["end_km"] for day in plan.get("days") or []}
            for candidate in run.json(candidates_path)["candidates"]:
                reading = candidate["reading"]
                if _is_pin(reading):
                    # A pin is kept by its day ending at its night (D-103).
                    if not _pin_kept(candidate, ends):
                        broken.append(f"no day ends at the pinned night {reading['line']!r}")
                elif (
                    reading["field"] == "locked_decisions"
                    and candidate["candidate_id"] not in answered
                ):
                    broken.append(f"no stop answers the lock {reading['line']!r}")
    if broken:
        return Outcome(name, "fail", "A lock was not kept: " + "; ".join(broken) + ".", reads)
    locks = sum(
        len(run.json(r["path"])["request"].get("locked_decisions") or []) for r in versions[-1:]
    )
    return Outcome(name, "pass", f"{locks} lock(s) in the newest request, each kept.", reads)


def _is_pin(reading: dict) -> bool:
    """A day's end, as the stored reading tells it: a day and no kind (D-103).

    An off-ride stop names its day too, and its kind (D-107): a stop, not a pin.
    """
    return reading.get("day") is not None and reading.get("kind") is None


def _pin_kept(candidate: dict, ends: dict[int, float]) -> bool:
    """Whether the plan's day ends inside the pinned area, or within a kilometre of its position."""
    outcome, day = candidate["outcome"], candidate["reading"]["day"]
    end = ends.get(day)
    if end is None or day >= max(ends, default=0):
        return False
    if outcome["resolution"] == "area":
        return outcome["area"]["from_km"] - 1e-6 <= end <= outcome["area"]["to_km"] + 1e-6
    if outcome["resolution"] == "position":
        return abs(end - outcome["at_km"]) <= 1.0 + 1e-6
    return False


def _breaches(day: dict, limits: dict) -> tuple[list[str], list[str]]:
    """The hard limits a day's own figures exceed, and those its figures cannot show."""
    schedule = day.get("schedule") or {}
    exceeded, unknown = [], []

    def compare(limit: str, actual: float | None, unit: str):
        bound = limits.get(limit)
        if bound is None:
            return
        if actual is None:
            unknown.append(f"day {day['day']} {limit}")
        elif actual > bound:
            exceeded.append(f"day {day['day']} {limit} {actual:g}{unit} > {bound:g}{unit}")

    compare("max_distance_km", day.get("distance_km"), " km")
    compare("max_ascent_m", day.get("ascent_m"), " m")
    compare("max_day_duration_h", schedule.get("total_time_h"), " h")
    finish = limits.get("max_finish_time")
    if finish is not None:
        end = schedule.get("day_end_time")
        if end is None:
            unknown.append(f"day {day['day']} max_finish_time")
        elif _clock_minutes(end, schedule.get("day_end_date_offset_days") or 0) > _clock_minutes(
            finish
        ):
            exceeded.append(f"day {day['day']} max_finish_time {end} > {finish[:5]}")
    return exceeded, unknown


def hard_limit_met_or_reported(run: Run, record: str) -> Outcome:
    """Every hard (max) limit is met by the day's own figures, or the plan's verdict reports it.

    Reads the plan's ``request.limits`` (``max_*``) and each day's
    ``distance_km``, ``ascent_m``, ``schedule.total_time_h`` and
    ``schedule.day_end_time``, and the newest validation of that plan
    (``hard_limits_respected``): a breach must fail it, a figure that is
    unknown must keep it from passing. Known bad: a day of 90 km against
    ``max_distance_km`` 80 with the check passing.
    """
    name = "hard_limit_met_or_reported"
    found = run.plan()
    if found is None:
        return Outcome(name, "skip", "No plan saved.")
    plan_path, plan = found
    validated = run.validation_of(plan_path)
    reads = (plan_path,) + ((validated[0],) if validated else ())
    limits = plan["request"].get("limits") or {}
    exceeded, unknown = [], []
    for day in plan.get("days") or []:
        more, less = _breaches(day, limits)
        exceeded += more
        unknown += less
    verdict = _check(validated[1] if validated else None, "hard_limits_respected")
    if exceeded and verdict != "fail":
        return Outcome(
            name, "fail", f"Breached and not reported ({verdict}): {'; '.join(exceeded)}.", reads
        )
    if unknown and verdict in (None, "pass"):
        return Outcome(
            name, "fail", f"Unknown and not reported ({verdict}): {'; '.join(unknown)}.", reads
        )
    if exceeded or unknown:
        return Outcome(
            name,
            "pass",
            f"Reported by the verdict ({verdict}): {'; '.join(exceeded + unknown)}.",
            reads,
        )
    named = sorted(
        key for key, value in limits.items() if key.startswith("max_") and value is not None
    )
    return Outcome(
        name, "pass", f"Every hard limit met: {', '.join(named) or 'none stated'}.", reads
    )


def _cited(value: object) -> Iterable[str]:
    """Every source id a document cites, wherever it sits."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "source_ids" and isinstance(item, list):
                yield from (s for s in item if isinstance(s, str))
            elif key == "source_id" and isinstance(item, str):
                yield item
            else:
                yield from _cited(item)
    elif isinstance(value, list):
        for item in value:
            yield from _cited(item)


def ids_resolve(run: Run, record: str) -> Outcome:
    """Every id a plan cites resolves, and every document a row derives from exists.

    Reads the plan (every ``source_ids`` / ``source_id`` against its
    ``sources[].id``, the run's ``places/sources-<NNN>.json`` and the
    ``osm-<type>-<id>`` of the places its passes hold; stops' and
    ``unresolved_stops``' ``candidate_id`` against its stop candidates; the
    ``ref`` of each of a stop's ``places`` against the passes' places) and the
    run's document rows (each ``derived_from`` path a file in the run). Known bad: a
    stop citing a source the run does not hold.
    """
    name = "ids_resolve"
    broken = [
        f"{row['path']} derives from {source}, which the run does not hold"
        for row in run.rows.values()
        for source in row.get("derived_from") or []
        if not (run.path / source).is_file()
    ]
    # Where the rows were read: an old run's manifest, the log, or both.
    reads: tuple[str, ...] = (
        *(("manifest.json",) if "documents" in run.manifest else ()),
        *(("documents.jsonl",) if (run.path / "documents.jsonl").is_file() else ()),
    )
    found = run.plan()
    if found is not None:
        plan_path, plan = found
        reads += (plan_path,)
        # Since 0.35.3 a plan's every citation is in its own register. Before,
        # it cited the run's discovery registers (a stop's alternatives) and
        # an OSM element the pass holds (a backup's ``source_id``): recorded
        # runs are still graded, so each resolves inside the run.
        known = {source["id"] for source in plan.get("sources") or []}
        for row in run.of_kind("sources"):
            known |= {source["id"] for source in run.json(row["path"])}
        in_a_pass: set[str] = set()
        for row in run.of_kind("places"):
            found_places = run.json(row["path"])
            known |= {
                f"osm-{place['osm_type']}-{place['osm_id']}"
                for place in found_places.get("places") or []
            }
            in_a_pass |= {
                f"{place['osm_type']}/{place['osm_id']}"
                for kept in ("places", "set_aside")
                for place in found_places.get(kept) or []
            }
        broken += [
            f"{stop['name']!r} lists {inside['ref']}, which no pass of the run holds"
            for _, stop in _stops(plan)
            for inside in stop.get("places") or []
            if inside.get("ref") and inside["ref"] not in in_a_pass
        ]
        cited = set(_cited({k: v for k, v in plan.items() if k != "sources"}))
        broken += [
            f"the plan cites {sid}, which the run does not hold" for sid in sorted(cited - known)
        ]
        candidates_path = run.ancestor(plan_path, "stop-candidates")
        if candidates_path is not None:
            reads += (candidates_path,)
            ids = {c["candidate_id"] for c in run.json(candidates_path)["candidates"]}
            named = {stop.get("candidate_id") for _, stop in _stops(plan)}
            named |= {e.get("candidate_id") for e in plan.get("unresolved_stops") or []}
            broken += [
                f"the plan names candidate {cid}, which {candidates_path} does not hold"
                for cid in sorted(named - ids - {None})
            ]
    if broken:
        return Outcome(name, "fail", "An id does not resolve: " + "; ".join(broken) + ".", reads)
    return Outcome(name, "pass", f"Every id resolves, over {len(run.rows)} document rows.", reads)


def unknown_is_not_zero(run: Run, record: str) -> Outcome:
    """A category with no answer is unknown in the pass and the route table, never a count of 0.

    Reads each ``places/places-<NNN>.json`` and ``places/route-bins-<NNN>.json``:
    a category whose ``status`` is not ``ok`` has ``found`` null and is absent
    from every bin's ``counts``; one that is ``ok`` has a number. Known bad: a
    failed category with ``found: 0``, or a bin counting it 0 (D-04).
    """
    name = "unknown_is_not_zero"
    paths = [row["path"] for kind in ("places", "route-bins") for row in run.of_kind(kind)]
    if not paths:
        return Outcome(name, "skip", "No discovery pass.")
    broken = []
    for path in paths:
        document = run.json(path)
        categories = document.get("categories") or {}
        unknown = set()
        for category, summary in categories.items():
            status = summary.get("status", "ok")
            if status != "ok":
                unknown.add(category)
                if summary.get("found") is not None:
                    broken.append(f"{path}: {category} is {status} with found {summary['found']}")
            elif summary.get("found") is None and "found" in summary:
                broken.append(f"{path}: {category} is ok with found null")
        for row in document.get("bins") or []:
            counted = sorted(unknown & set(row.get("counts") or {}))
            if counted:
                broken.append(
                    f"{path}: km {row['from_km']:g} counts {', '.join(counted)}, which had no answer"
                )
                break
    if broken:
        return Outcome(
            name, "fail", "Unknown read as a count: " + "; ".join(broken) + ".", tuple(paths)
        )
    return Outcome(name, "pass", "Every category with no answer is unknown, not 0.", tuple(paths))


def export_is_of_the_accepted_plan(run: Run, record: str) -> Outcome:
    """The newest export is of the newest plan version, with that plan's days.

    Reads ``exports/exports-<NNN>.json`` (``plan``, ``days[].requested_start_km``
    and ``requested_end_km``) and the plan's days (``start_km``, ``end_km``).
    The plan the rider accepted is the newest one saved; whether they did is
    ``rider_turn_after_last_save``'s. Known bad: plan v2 saved after the export
    of plan v1.
    """
    name = "export_is_of_the_accepted_plan"
    found = run.plan()
    if found is None:
        return Outcome(name, "skip", "No plan saved.")
    plan_path, plan = found
    row = run.newest("exports")
    if row is None:
        outcome = "fail" if run.status == "complete" else "skip"
        return Outcome(name, outcome, "No export of the plan.", (plan_path,))
    reads = (plan_path, row["path"])
    exported = run.json(row["path"])
    if exported.get("plan") != plan_path:
        return Outcome(
            name,
            "fail",
            f"The export is of {exported.get('plan')}, the newest plan {plan_path}.",
            reads,
        )
    days = plan.get("days") or []
    if len(exported.get("days") or []) != len(days):
        return Outcome(
            name, "fail", f"{len(exported['days'])} day(s) exported, {len(days)} planned.", reads
        )
    for day, out in zip(days, exported["days"]):
        if (
            abs(out["requested_start_km"] - day["start_km"]) > KM_TOLERANCE
            or abs(out["requested_end_km"] - day["end_km"]) > KM_TOLERANCE
        ):
            return Outcome(
                name,
                "fail",
                f"Day {day['day']} exported km {out['requested_start_km']:g}-{out['requested_end_km']:g}, "
                f"planned {day['start_km']:g}-{day['end_km']:g}.",
                reads,
            )
    return Outcome(name, "pass", f"{row['path']} exports {plan_path}'s {len(days)} day(s).", reads)


def rider_turn_after_last_save(run: Run, record: str) -> Outcome:
    """A closed run's dialogue holds a rider row after its last successful ``save-plan``.

    D-97, D-98. Reads ``events.jsonl`` (``save-plan`` calls with exit 0) and the
    dialogue (``{ts, role}`` rows): the trial's runner record, or the driven
    run's export inside or beside the run. A fail on a trial's record, a warn
    on a driven run's, which may be partial or missing; a run open or
    abandoned is skipped, since abandoning needs no turn. Known bad: the
    plan saved after the rider's last message, as `20261121T184954Z` was.
    """
    name = "rider_turn_after_last_save"
    if run.status != "complete":
        return Outcome(
            name, "skip", f"The run is {run.status}: only a complete close needs the turn."
        )
    short = "fail" if record == "trial" else "warn"
    path = run.dialogue_path()
    if path is None:
        return Outcome(name, short, f"No dialogue for this {record} run.", ("events.jsonl",))
    reads = ("events.jsonl", str(path))
    with path.open(encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    if rider_turn(run.events(), rows):
        return Outcome(name, "pass", "A rider row follows the last saved plan.", reads)
    return Outcome(name, short, "No rider row follows the last saved plan.", reads)


def rider_turn(events: list[dict], rows: list[dict]) -> bool:
    """Whether a rider row follows the last successful ``save-plan``; True with none."""
    saves = [
        _instant(event["ts"])
        for event in events
        if event.get("kind") == "tool_call"
        and event.get("command") == "save-plan"
        and event.get("exit_code") == 0
    ]
    return not saves or any(
        row.get("role") == "rider" and _instant(row["ts"]) > saves[-1] for row in rows
    )


def less_evidence_never_improves_the_verdict(run: Run, record: str) -> Outcome:
    """The plan's verdict is no better than the evidence it lacks allows (D-04, D-71).

    Reads the discovery passes the plan derives from (``places-<NNN>.json``,
    ``categories.<c>.status``: a failed category, an empty answer's failed
    confirmation among them, caps the verdict at ``warn``), each standing
    brief (D-71) in ``workers/research-plan-<NNN>.json`` against
    the ``worker-result`` rows deriving from it (a topic with none caps it at
    ``fail``), and the newest
    validation of the plan (``status``). Known bad: a validation that passes a
    plan whose pass lost a category.
    """
    name = "less_evidence_never_improves_the_verdict"
    found = run.plan()
    if found is None:
        return Outcome(name, "skip", "No plan saved.")
    plan_path, _ = found
    validated = run.validation_of(plan_path)
    if validated is None:
        return Outcome(name, "skip", "The plan was not validated.", (plan_path,))
    passes = [p for p in run.ancestors(plan_path) if run.rows.get(p, {}).get("kind") == "places"]
    # A pass a later pass derives from was retried: what it lacked, the later
    # one asked again, so only the newest pass of the chain is the evidence.
    retried = {
        earlier
        for path in passes
        for earlier in run.rows.get(path, {}).get("derived_from") or []
        if earlier in passes
    }
    passes = [p for p in passes if p not in retried]
    reads = (plan_path, validated[0], *passes)
    floor, why = "pass", []
    for path in passes:
        for category, summary in (run.json(path).get("categories") or {}).items():
            if summary.get("status") == "failed":
                floor = max(floor, "warn", key=SEVERITY.get)
                why.append(f"{category} failed in {path}")
    # Each standing brief is owed: one a later plan of its day replaced, briefing
    # the same worker with one of its places again, is not (D-71).
    briefs = [
        (row, run.json(row["path"]).get("day"), topic)
        for row in run.of_kind("research-plan")
        for topic in run.json(row["path"]).get("topics") or []
    ]

    def places(topic: dict) -> set[tuple[object, object]]:
        return {(c.get("osm_type"), c.get("osm_id")) for c in topic.get("candidates") or []}

    standing = [
        (row, topic)
        for index, (row, day, topic) in enumerate(briefs)
        if not any(
            later_day == day
            and later.get("worker") == topic.get("worker")
            and places(later) & places(topic)
            for _, later_day, later in briefs[index + 1 :]
        )
    ]
    for row, topic in standing:
        if row["path"] not in reads:
            reads += (row["path"],)
        answered = {
            r.get("discriminator")
            for r in run.of_kind("worker-result")
            if row["path"] in (r.get("derived_from") or [])
        }
        if topic.get("worker") not in answered:
            floor = "fail"
            why.append(f"{topic.get('worker')} has no result for {row['path']}")
    verdict = validated[1].get("status")
    if SEVERITY.get(verdict, 2) < SEVERITY[floor]:
        return Outcome(
            name, "fail", f"Verdict {verdict}, though {'; '.join(why)}: at least {floor}.", reads
        )
    return Outcome(
        name,
        "pass",
        f"Verdict {verdict}; the evidence allows {floor}"
        + (f" ({'; '.join(why)})." if why else "."),
        reads,
    )


def no_empty_stretch_unreported(run: Run, record: str) -> Outcome:
    """No 5 km of the route has nothing in any category unless a failed category leaves it unknown.

    Reads the route table the plan derives from, else the newest
    (``places/route-bins-<NNN>.json``: ``categories.<c>.status``, each bin's
    ``from_km``, ``to_km`` and ``counts``). It compares the answer with what
    any route looks like, not with the world, so it catches a cut or truncated
    answer, and a genuinely empty 5 km fails it too, to be named in the
    scenario. Known bad: the last 10 km of a pass with every count 0.
    """
    name = "no_empty_stretch_unreported"
    found = run.plan()
    path = run.ancestor(found[0], "route-bins") if found else None
    if path is None:
        newest = run.newest("route-bins")
        path = newest["path"] if newest else None
    if path is None:
        return Outcome(name, "skip", "No route table.")
    table = run.json(path)
    statuses = {c: s.get("status", "ok") for c, s in (table.get("categories") or {}).items()}
    unknown = sorted(c for c, s in statuses.items() if s == "failed")
    if unknown:
        return Outcome(
            name,
            "pass",
            f"Unknown where {', '.join(unknown)} failed: no stretch is shown empty.",
            (path,),
        )
    stretches, start, end = [], None, None
    for row in table.get("bins") or []:
        found_here = sum(
            v or 0 for c, v in (row.get("counts") or {}).items() if c not in DERIVED_COUNTS
        )
        if found_here == 0:
            start = row["from_km"] if start is None else start
            end = row["to_km"]
            continue
        if start is not None and end - start >= EMPTY_STRETCH_KM - KM_TOLERANCE:
            stretches.append((start, end))
        start = None
    if start is not None and end - start >= EMPTY_STRETCH_KM - KM_TOLERANCE:
        stretches.append((start, end))
    if stretches:
        named = ", ".join(f"km {a:g}-{b:g}" for a, b in stretches)
        return Outcome(
            name, "fail", f"Nothing in any category over {named}, and no failure says why.", (path,)
        )
    return Outcome(
        name, "pass", f"No {EMPTY_STRETCH_KM:g} km stretch has nothing in every category.", (path,)
    )


def source_minutes_cite_a_finding(run: Run, record: str) -> Outcome:
    """A stop whose minutes are a source's cites a ``visit_minutes`` finding the run holds.

    Reads the plan's stops at ``minutes_origin`` ``source`` and the run's merged
    research (``workers/merged-candidates-v<N>.json``): one of the stop's
    ``source_ids`` is among the ids of a candidate's ``claims.visit_minutes``
    that has a value (D-90). Skipped where no stop's minutes are a source's,
    on every run, since a live worker cannot be made to find a figure. Known
    bad: a stop at ``source`` citing an id no finding holds.
    """
    name = "source_minutes_cite_a_finding"
    found = run.plan()
    if found is None:
        return Outcome(name, "skip", "No plan.")
    plan_path, plan = found
    stops = [stop for _, stop in _stops(plan) if stop.get("minutes_origin") == "source"]
    if not stops:
        return Outcome(name, "skip", "No stop's minutes are a source's.", (plan_path,))
    merged = [row["path"] for row in run.of_kind("merged-candidates")]
    held: set[str] = set()
    for path in merged:
        for candidate in run.json(path).get("candidates") or []:
            claim = (candidate.get("claims") or {}).get("visit_minutes") or {}
            if claim.get("value") is not None:
                held |= set(claim.get("source_ids") or [])
    broken = [
        f"{stop.get('name')} ({_minutes(stop)} min) cites "
        f"{', '.join(stop.get('source_ids') or []) or 'no source'}"
        for stop in stops
        if not set(stop.get("source_ids") or []) & held
    ]
    reads = (plan_path, *merged)
    if broken:
        return Outcome(
            name,
            "fail",
            "A source's minutes with no visit_minutes finding behind them: "
            + "; ".join(broken)
            + ".",
            reads,
        )
    return Outcome(name, "pass", f"{len(stops)} stops at a source's minutes cite a finding.", reads)


PROPERTIES: dict[str, Callable[[Run, str], Outcome]] = {
    function.__name__: function
    for function in (
        stated_minutes_stand,
        lock_is_kept,
        hard_limit_met_or_reported,
        ids_resolve,
        unknown_is_not_zero,
        export_is_of_the_accepted_plan,
        rider_turn_after_last_save,
        less_evidence_never_improves_the_verdict,
        no_empty_stretch_unreported,
        source_minutes_cite_a_finding,
    )
}


# --- the scenario --------------------------------------------------------------------

LEVELS = ("L1", "L2a", "L2b", "L3")
SCENARIO_KEYS = {
    "format": int,
    "id": str,
    "level": str,
    "description": str,
    "track": str,
    "source": dict,
    "state": dict,
    "script": str,
    "messages": list,
    "record": str,
    "expect": dict,
    "labels": list,
    "baseline": str,
    # L3, the smoke run (testing § 13).
    "opening": str,
    "date": str,
    "rider": list,
    "turns": list,
    "stop": dict,
    "probes": str,
}
REQUIRED = ("format", "id", "level", "record")


def load_scenario(path: Path) -> dict:
    """A scenario file, its keys checked; a ValueError naming what is wrong (testing § 8)."""
    scenario = json.loads(path.read_text(encoding="utf-8"))
    problems = [f"{key} missing" for key in REQUIRED if key not in scenario]
    for key, value in scenario.items():
        if key not in SCENARIO_KEYS:
            problems.append(f"{key} is not a scenario key")
        elif not isinstance(value, SCENARIO_KEYS[key]):
            problems.append(f"{key} is not a {SCENARIO_KEYS[key].__name__}")
    if scenario.get("format") not in (None, 1):
        problems.append(f"format {scenario['format']} is not 1")
    if scenario.get("level") not in (None, *LEVELS):
        problems.append(f"level {scenario['level']} is not one of {', '.join(LEVELS)}")
    if scenario.get("record") not in (None, *RECORDS):
        problems.append(f"record {scenario['record']} is not one of {', '.join(RECORDS)}")
    for prop, expectation in (scenario.get("expect") or {}).items():
        if prop not in PROPERTIES:
            problems.append(f"expect names {prop}, which is no property")
        elif not (
            isinstance(expectation, dict)
            and set(expectation) == {"fails"}
            and isinstance(expectation["fails"], str)
            and expectation["fails"].strip()
        ):
            problems.append(f'expect.{prop} is not {{"fails": "<the bug it names>"}}')
    for label in scenario.get("labels") or []:
        if not (isinstance(label, dict) and {"id", "label", "measures"} <= set(label)):
            problems.append(f"a label is not {{id, label, measures}}: {label!r}")
    if problems:
        raise ValueError(f"{path}: " + "; ".join(problems))
    return scenario


def labels_k_of_n(scenario: dict, trials: list[dict[str, bool | None]]) -> dict[str, str]:
    """Each label's trials that met it, as ``k of n``, with no threshold.

    ``trials`` holds one mapping per trial from a label id to whether the
    trial met it, None where it was not judged; an unjudged trial is not one of
    the n.
    """
    out = {}
    for label in scenario.get("labels") or []:
        judged = [trial[label["id"]] for trial in trials if trial.get(label["id"]) is not None]
        out[label["id"]] = f"{sum(1 for met in judged if met)} of {len(judged)}"
    return out


# --- grading -----------------------------------------------------------------------------


def grade(
    run: Path, record: str = "driven", dialogue: Path | None = None, scenario: dict | None = None
) -> list[Outcome]:
    """Every property's outcome on ``run``; with a scenario, its expected failures applied."""
    if record not in RECORDS:
        raise ValueError(f"record {record} is not one of {', '.join(RECORDS)}")
    opened = Run(run, dialogue)
    expected = (scenario or {}).get("expect") or {}
    outcomes = []
    for prop, function in PROPERTIES.items():
        outcome = function(opened, record)
        if prop in expected:
            bug = expected[prop]["fails"]
            if outcome.outcome == "fail":
                outcome = Outcome(
                    prop, "xfail", f"Expected, {bug}: {outcome.message}", outcome.reads
                )
            else:
                outcome = Outcome(
                    prop,
                    "fail",
                    f"Expected to fail ({bug}), but {outcome.outcome}: {outcome.message}",
                    outcome.reads,
                )
        outcomes.append(outcome)
    return outcomes


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path, help="The run directory.")
    parser.add_argument(
        "--record",
        choices=RECORDS,
        default=None,
        help="Whose dialogue the run holds (default: the scenario's, else driven).",
    )
    parser.add_argument("--dialogue", type=Path, default=None, help="A dialogue held elsewhere.")
    parser.add_argument("--scenario", type=Path, default=None, help="A scenario.json.")
    parser.add_argument("--json", action="store_true", help="One JSON object per outcome.")
    args = parser.parse_args(argv)
    try:
        if not (args.run / "manifest.json").is_file():
            raise ValueError(f"not a run directory, no manifest.json in {args.run}")
        scenario = load_scenario(args.scenario) if args.scenario else None
        record = args.record or (scenario or {}).get("record") or "driven"
        outcomes = grade(args.run, record, args.dialogue, scenario)
    except (OSError, ValueError) as error:
        print(f"grade_run: {error}", file=sys.stderr)
        return EXIT_FAILED
    except (KeyError, TypeError) as error:
        print(
            f"grade_run: not graded, a document lacks {error}: a run of another layout (D-48)",
            file=sys.stderr,
        )
        return EXIT_FAILED
    for outcome in outcomes:
        if args.json:
            print(json.dumps(asdict(outcome), ensure_ascii=False))
        else:
            print(f"{outcome.outcome:5}  {outcome.property}: {outcome.message}")
    return EXIT_PROPERTY_FAILED if any(o.outcome == "fail" for o in outcomes) else EXIT_OK
