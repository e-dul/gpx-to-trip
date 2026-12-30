"""A rider's answer carried to a new proposal in one call: the steps of §1 to §4.1 it reaches, in order (D-122).

The one step that calls the others. It decides no step's outcome: which run
is read off what each document was made from (``_behind``), what a refused
draft is comes from the checks the steps themselves run, and the choice of
variant is repeated or left to the agent by ``stage.selected``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from functools import partial
from time import perf_counter
from typing import Any

from gpx_to_trip.models.request_change import RequestChange
from gpx_to_trip.models.request_record import RequestRecord
from gpx_to_trip.models.stages import StageProposal, StageSelection
from gpx_to_trip.models.stop_candidates import StopReadings
from gpx_to_trip.models.stops import candidate_id
from gpx_to_trip.refusals import attempted
from gpx_to_trip.runs import Run
from gpx_to_trip.stage.selected import choice_to_make
from gpx_to_trip.steps.ranking import rank_days
from gpx_to_trip.steps.reading import newest_request, read_model
from gpx_to_trip.steps.request import checked_request, save_request
from gpx_to_trip.steps.stages import propose_stages, select_variant
from gpx_to_trip.steps.stops import check_stops, resolve_readings, settle_line
from gpx_to_trip.types.result import Issue, Result

COMMAND = "apply-change"

# What each document of the chain is made from: it is behind where the run
# holds a newer one of any than its row names.
_MADE_FROM = {
    "stop-candidates": ("request-record", "places"),
    "stages": ("request-record", "route-bins", "stop-candidates"),
    "selection": ("stages",),
}


def apply_change(run: Run, change: RequestChange, *, draft: str) -> Result:
    """``change`` taken through the steps it reaches, up to the first that cannot go on.

    The draft is checked whole before anything is written. After that what a
    step wrote stays, and the response says where the call stopped and which
    parts are still to send. ``draft`` is the path ``change`` was read from,
    which each document's row records as its own command's would.
    """
    refused = attempted(
        COMMAND, lambda: _refused(run, change, draft) or Result.ok(COMMAND, "Can be taken.")
    )
    if refused.status == "error":
        return replace(
            refused, command=COMMAND, message=f"Refused; nothing was written. {refused.message}"
        )
    lines_before = _lines(run)
    done: list[_Ran] = []
    stopped: _Stop | None = None
    for step in _steps(run, change, draft):
        if not step.due():
            continue
        outcome = step.waits() if step.waits is not None else None
        if outcome is None:
            started = perf_counter()
            result = attempted(step.command, step.call)
            done.append(_Ran(step, result, (perf_counter() - started) * 1000.0))
            if result.data is None:
                outcome = result.issues[0].code, result.message
        if outcome is not None:
            stopped = _Stop(step, *outcome)
            break
    return _result(run, change, done, stopped, lines_before)


@dataclass(frozen=True)
class _Step:
    """One command's step: the draft's part it takes, when it runs, and what it waits for."""

    command: str
    part: str | None
    # Where the response holds what it returned.
    key: str
    due: Callable[[], bool]
    call: Callable[[], Result]
    # Why it is the agent's to do and not the call's; None where nothing is.
    waits: Callable[[], tuple[str, str] | None] | None = None


@dataclass(frozen=True)
class _Ran:
    step: _Step
    result: Result
    duration_ms: float


@dataclass(frozen=True)
class _Stop:
    step: _Step
    code: str
    because: str


def _steps(run: Run, change: RequestChange, draft: str) -> Iterator[_Step]:
    yield _Step(
        "save-request",
        "amendment",
        "request",
        lambda: change.amendment is not None,
        lambda: save_request(run, _amendment(change), draft=draft, amend=True),
    )
    yield _Step(
        "resolve-stops",
        "readings",
        "stops",
        lambda: bool(change.readings) or _behind(run, "stop-candidates"),
        lambda: resolve_readings(run, _readings(change), draft=draft),
    )
    for line in change.settled:
        yield _Step(
            "settle-stop",
            "settled",
            "stops",
            lambda: True,
            partial(
                settle_line,
                run,
                candidate_id(line.field, line.line),
                place=line.place,
                position=line.position,
                category=line.category,
            ),
        )
    yield _Step(
        "propose-stages",
        None,
        "proposal",
        lambda: _behind(run, "stages"),
        lambda: propose_stages(run),
    )
    yield _Step(
        "select-variant",
        "selection",
        "selection",
        lambda: change.selection is not None or _behind(run, "selection"),
        lambda: _select(run, change, draft),
        lambda: _choice(run) if change.selection is None else None,
    )
    yield _Step(
        "rank-candidates",
        "rank_days",
        "ranking",
        lambda: bool(change.rank_days),
        lambda: rank_days(run, sorted(set(change.rank_days))),
    )


# --- the draft, checked before anything is written ----------------------------


def _refused(run: Run, change: RequestChange, draft: str) -> Result | None:
    """Why the draft cannot be taken, by the checks its steps run; None where it can (D-122)."""
    record: RequestRecord | None = None
    if change.amendment is not None:
        checked = checked_request(run, _amendment(change), draft=draft, amend=True)
        if isinstance(checked, Result):
            return checked
        record = checked.record
        held, _ = newest_request(run)
        if held is not None and held.track != record.request.track:
            return Result.input_error(
                COMMAND,
                "change_of_track",
                f"The amendment changes the track from {held.track} to {record.request.track}. The "
                "run's places are along the old one, so save it with save-request --amend, then "
                "inspect the route and discover its places again.",
                {"from": held.track, "to": record.request.track},
            )
    resolve = record is not None or bool(change.readings) or _behind(run, "stop-candidates")
    return check_stops(run, _readings(change), change.settled, request=record, resolve=resolve)


def _amendment(change: RequestChange) -> dict[str, Any]:
    """The amendment as its author wrote it: what they left out is not set."""
    assert change.amendment is not None
    return change.amendment.model_dump(mode="json", exclude_unset=True)


def _readings(change: RequestChange) -> StopReadings:
    """The readings as ``resolve-stops`` takes them, each line's id made from its words (D-55)."""
    return StopReadings.model_validate(
        {
            "readings": [
                {
                    "candidate_id": candidate_id(reading.field, reading.line),
                    **reading.model_dump(exclude={"field", "line"}, exclude_defaults=True),
                }
                for reading in change.readings
            ]
        }
    )


# --- what the run holds -------------------------------------------------------


def _behind(run: Run, kind: str) -> bool:
    """Whether the run's newest ``kind`` was made from an older document than it now holds, or is missing."""
    row = run.latest_document(kind)
    if row is None:
        return True
    made_from = row.get("derived_from") or []
    newest = (run.latest_document(source) for source in _MADE_FROM[kind])
    return any(source is not None and source["path"] not in made_from for source in newest)


def _lines(run: Run) -> dict[str, Any]:
    """Each stop line's reading and outcome in the newest candidates, by its id."""
    row = run.latest_document("stop-candidates")
    if row is None:
        return {}
    return {c["candidate_id"]: c for c in run.read_json(row["path"])["candidates"]}


def _selection(run: Run) -> tuple[StageSelection, dict[str, Any]] | None:
    row = run.latest_document("selection")
    if row is None:
        return None
    path = run.path / row["path"]
    return read_model(path, StageSelection, "selection_unreadable", f"the selection {path}"), row


def _proposal(run: Run, path: str) -> StageProposal:
    return read_model(run.path / path, StageProposal, "stages_unreadable", f"the proposal {path}")


def _choice(run: Run) -> tuple[str, str] | None:
    """Why the agent has to choose a variant now; None where the choice made is repeated (D-59)."""
    newest = run.latest_document("stages")
    held = _selection(run)
    if newest is None or held is None:
        return "no_choice", "no variant has been chosen yet"
    selection, row = held
    return choice_to_make(
        selection, _proposal(run, row["derived_from"][0]), _proposal(run, newest["path"])
    )


def _select(run: Run, change: RequestChange, draft: str) -> Result:
    """The draft's selection saved, or the one held again: its row then names that one as its draft."""
    if change.selection is not None:
        return select_variant(run, change.selection, draft=draft)
    held = _selection(run)
    assert held is not None  # _choice found one
    selection, row = held
    # Words that kept a split over a limit say nothing of one inside them.
    return select_variant(
        run, selection.model_copy(update={"over_limit_accepted": None}), draft=row["path"]
    )


# --- the response -------------------------------------------------------------


def _result(
    run: Run,
    change: RequestChange,
    done: list[_Ran],
    stopped: _Stop | None,
    lines_before: dict[str, Any],
) -> Result:
    data: dict[str, Any] = {
        "steps": [{"command": r.step.command, "status": r.result.status} for r in done],
        "stopped": None,
        "to_send": [],
    }
    for ran in done:
        if ran.result.data is not None:
            # A settled line's version holds every line, so the last is the stops as they are;
            # what the resolution carried is only in its own.
            carried = data.get(ran.step.key, {}).get("carried")
            data[ran.step.key] = {**ran.result.data, **({"carried": carried} if carried else {})}
    if "stops" in data:
        data["stops"]["changed"] = [
            key for key, line in _lines(run).items() if lines_before.get(key) != line
        ]
    if "selection" in data:
        data["selection"]["repeated"] = change.selection is None
    issues = _issues(done)
    ran_names = ", ".join(dict.fromkeys(r.step.command for r in done))
    message = f"Ran {ran_names}." if done else "Nothing was behind, so no step ran."
    if stopped is not None:
        to_send = _to_send(run, change, stopped, done)
        data["stopped"] = {
            "at": stopped.step.command,
            "code": stopped.code,
            "because": stopped.because,
        }
        data["to_send"] = to_send
        message += (
            f" Stopped at {stopped.step.command}: {stopped.because}. Still to send: "
            f"{', '.join(to_send) or 'nothing, an empty draft goes on'}."
        )
        issues.append(
            Issue(
                code="change_stopped",
                severity="info",
                message=(
                    f"The call stopped at {stopped.step.command} ({stopped.code}); what the steps "
                    "before it wrote stays, so send only what to_send names."
                ),
                detail={**data["stopped"], "to_send": to_send},
            )
        )
    result = Result.from_issues(COMMAND, message, data, issues)
    return replace(result, steps=[_event_step(ran) for ran in done])


def _to_send(run: Run, change: RequestChange, stopped: _Stop, done: list[_Ran]) -> list[str]:
    """The draft's parts no step took, from the one that stopped; the choice, where it waits for one."""
    order = ("amendment", "readings", "settled", "selection", "rank_days")
    given = {part for part in order if getattr(change, part)}
    taken = {r.step.part for r in done if r.result.data is not None and r.step != stopped.step}
    # Lines settled one by one: sent again whole, a line already settled changes nothing.
    left = (given - taken) | ({stopped.step.part} & given)
    if stopped.step.command == "select-variant":
        left.add("selection")
    return [part for part in order if part in left]


def _issues(done: list[_Ran]) -> list[Issue]:
    """Every step's issues, each once; a line's *unresolved* only where it still is."""
    last_stops = next((r for r in reversed(done) if r.step.key == "stops"), None)
    out: list[Issue] = []
    for ran in done:
        for issue in ran.result.issues:
            superseded = (
                issue.code == "stop_unresolved"
                and last_stops is not None
                and last_stops.result.data is not None
                and issue not in last_stops.result.issues
            )
            if not superseded and issue not in out:
                out.append(issue)
    return out


def _event_step(ran: _Ran) -> dict[str, Any]:
    return {
        "command": ran.step.command,
        "status": ran.result.status,
        "exit_code": ran.result.exit_code,
        "duration_ms": round(ran.duration_ms, 1),
        "issue_codes": [issue.code for issue in ran.result.issues],
    }
