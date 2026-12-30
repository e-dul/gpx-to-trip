"""Tests for new-run, append-note, close-run and the run event log."""

from __future__ import annotations

import json
from pathlib import Path

from helpers.cli_helpers import (
    _events,
    _issue,
    _issue_codes,
    _new_run,
    _run,
    _run_exiting,
    _sound_plan,
    _write,
)

from gpx_to_trip.constants.stops import LOCKED_DECISIONS
from gpx_to_trip.models import MODELS
from gpx_to_trip.models.manifest import ManifestDocument, RunManifest
from gpx_to_trip.run_inputs import document_read, inputs_outside
from gpx_to_trip.runs import open_run
from gpx_to_trip.types.result import EXIT_CHECKS_FAILED, EXIT_INPUT_ERROR, EXIT_OK

# --- new-run -----------------------------------------------------------------


def test_new_run_creates_a_directory(capsys, tmp_path, example_request_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "new-run",
        "--slug",
        "velo-dunajec",
        "--request",
        str(example_request_path),
        "--track",
        str(multi_day_gpx),
        "--runs-dir",
        str(tmp_path / "runs"),
    )
    assert code == EXIT_OK
    assert envelope["data"]["run_id"].endswith("-velo-dunajec")
    assert (tmp_path / "runs" / envelope["data"]["run_id"] / "manifest.json").is_file()
    assert "Created run" in envelope["message"]


def test_new_run_records_the_planner_setting_its_launcher_gave(capsys, tmp_path, monkeypatch):
    monkeypatch.setenv("GPX_TO_TRIP_PLANNER_MODEL", "opus")
    monkeypatch.setenv("GPX_TO_TRIP_PLANNER_EFFORT", "medium")
    monkeypatch.setenv("GPX_TO_TRIP_PLANNER_SESSION", "a-session")
    launched = json.loads((Path(_new_run(capsys, tmp_path)) / "manifest.json").read_text())
    assert (launched["planner_model"], launched["planner_effort"]) == ("opus", "medium")
    assert launched["planner_session"] == "a-session"

    monkeypatch.delenv("GPX_TO_TRIP_PLANNER_MODEL")
    monkeypatch.delenv("GPX_TO_TRIP_PLANNER_SESSION")
    monkeypatch.setenv("GPX_TO_TRIP_PLANNER_EFFORT", "")
    _, created = _run(capsys, "new-run", "--slug", "other", "--runs-dir", str(tmp_path))
    unlaunched = json.loads(Path(created["data"]["manifest"]).read_text())
    # Null, not absent: no launcher said which (D-04).
    assert unlaunched["planner_model"] is None
    assert unlaunched["planner_effort"] is None
    assert unlaunched["planner_session"] is None


def test_new_run_missing_input_is_an_input_error(capsys, tmp_path):
    code, envelope = _run(
        capsys,
        "new-run",
        "--slug",
        "x",
        "--track",
        str(tmp_path / "absent.gpx"),
        "--runs-dir",
        str(tmp_path / "runs"),
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"not_found"}


def test_new_run_names_the_run_after_the_track(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(
        capsys,
        "new-run",
        "--track",
        str(multi_day_gpx),
        "--runs-dir",
        str(tmp_path / "runs"),
    )
    assert code == EXIT_OK
    assert envelope["data"]["run_id"].endswith("-multi-day")


def test_new_run_without_a_track_needs_a_slug(capsys, tmp_path):
    code, envelope = _run(capsys, "new-run", "--runs-dir", str(tmp_path / "runs"))
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_input"}


# --- the run event log -------------------------------------------------------


def test_new_run_records_its_own_creation(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    events = _events(run_path)
    assert [event["command"] for event in events] == ["new-run"]


def test_a_call_is_recorded_with_its_arguments_and_cost(capsys, tmp_path, multi_day_gpx):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run(capsys, "inspect-route", str(multi_day_gpx), "--run", run_path)
    assert code == EXIT_OK

    event = _events(run_path)[-1]
    assert event["kind"] == "tool_call"
    assert event["command"] == "inspect-route"
    assert event["status"] == envelope["status"]
    assert event["exit_code"] == EXIT_OK
    assert event["duration_ms"] >= 0
    assert event["response_bytes"] > 0
    assert event["args"]["gpx"] == str(multi_day_gpx)
    assert "run" not in event["args"]


def test_a_failed_call_is_recorded_too(capsys, tmp_path):
    """The calls worth reviewing afterwards are the ones that did not work."""
    run_path = _new_run(capsys, tmp_path)
    code, _ = _run(capsys, "inspect-route", str(tmp_path / "absent.gpx"), "--run", run_path)
    assert code == EXIT_INPUT_ERROR

    event = _events(run_path)[-1]
    assert event["status"] == "error"
    assert event["issue_codes"]


def test_validation_is_recorded_with_the_checks_that_failed(capsys, tmp_path):
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(_sound_plan().model_dump_json(indent=2), encoding="utf-8")

    run_path = _new_run(capsys, tmp_path / "runs")
    _run(capsys, "validate-plan", str(plan_path), "--run", run_path)

    event = _events(run_path)[-1]
    assert event["command"] == "validate-plan"
    assert isinstance(event["issue_codes"], list)


def test_a_call_without_a_run_is_simply_unrecorded(capsys, tmp_path, multi_day_gpx):
    code, envelope = _run(capsys, "inspect-route", str(multi_day_gpx))
    assert code == EXIT_OK
    assert "run_log_unwritable" not in _issue_codes(envelope)


def test_an_unwritable_log_warns_but_keeps_the_result(capsys, tmp_path, multi_day_gpx):
    """A mistyped --run must be visible, but must not discard a usable result."""
    code, envelope = _run(
        capsys, "inspect-route", str(multi_day_gpx), "--run", str(tmp_path / "absent-run")
    )
    assert code == EXIT_OK
    assert envelope["status"] == "warning"
    assert "run_log_unwritable" in _issue_codes(envelope)
    assert envelope["data"]["distance_km"] > 0


# --- append-note and close-run -----------------------------------------------


def test_a_note_is_written_and_recorded(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run(
        capsys,
        "append-note",
        "--run",
        run_path,
        "--phase",
        "stages",
        "--text",
        "Rejected a 110 km day 2: the climb pushes it past the limit.",
    )
    assert code == EXIT_OK
    notes = (Path(run_path) / "notes.md").read_text(encoding="utf-8")
    assert "Rejected a 110 km day 2" in notes
    assert envelope["data"]["phase"] == "stages"

    kinds = [event["kind"] for event in _events(run_path)]
    assert "note" in kinds


def test_every_procedure_step_that_produces_notes_has_a_phase(capsys, tmp_path):
    """A step whose phase is missing has nowhere to record what it found."""
    run_path = _new_run(capsys, tmp_path)
    for phase in ("request", "route", "discovery", "stages", "research", "schedule"):
        code, envelope = _run(
            capsys, "append-note", "--run", run_path, "--phase", phase, "--text", f"On {phase}."
        )
        assert code == EXIT_OK
        assert envelope["data"]["phase"] == phase


def test_a_phase_spelled_as_its_procedure_file_is_stored_as_the_phase(capsys, tmp_path):
    """A planner named the phase after corrections.md and was refused."""
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run(
        capsys, "append-note", "--run", run_path, "--phase", "corrections", "--text", "Moved."
    )
    assert code == EXIT_OK
    assert envelope["data"]["phase"] == "correction"


def test_a_lesson_note_says_it_is_not_yet_promoted(capsys, tmp_path):
    """A lesson that should change how planning works needs a person to promote it."""
    run_path = _new_run(capsys, tmp_path)
    _, envelope = _run(
        capsys,
        "append-note",
        "--run",
        run_path,
        "--phase",
        "lesson",
        "--text",
        "Each day was sound but the trip as a whole had no rest after the climb.",
    )
    assert "lesson_not_yet_promoted" in _issue_codes(envelope)


def test_an_unknown_note_phase_is_rejected(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run_exiting(
        capsys, "append-note", "--run", run_path, "--phase", "whatever", "--text", "x"
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"invalid_arguments"}


def test_a_note_needs_a_real_run(capsys, tmp_path):
    code, envelope = _run(
        capsys, "append-note", "--run", str(tmp_path), "--phase", "route", "--text", "x"
    )
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"not_found"}


def test_closing_a_run_marks_the_manifest(capsys, tmp_path):
    run_path = _new_run(capsys, tmp_path)
    code, envelope = _run(capsys, "close-run", "--run", run_path, "--status", "abandoned")
    assert code == EXIT_OK
    assert envelope["data"]["status"] == "abandoned"

    manifest = json.loads((Path(run_path) / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "abandoned"
    assert manifest["closed_at"]


def test_the_published_manifest_shape_is_the_one_a_run_writes(capsys, tmp_path, single_day_gpx):
    """`runs` writes plain data and imports no model, so the test is the join.

    The manifest and its rows are documents a caller reads — the rows are what
    a figure in a report is traced through — so their shapes are published.
    Nothing keeps the two together except this (D-45).
    """
    run = _new_run(capsys, tmp_path)
    _run(capsys, "inspect-route", str(single_day_gpx), "--run", run)
    _run(capsys, "save-report", "--run", run)
    _run(capsys, "close-run", "--run", run, "--status", "abandoned")

    manifest = RunManifest.model_validate_json(
        (Path(run) / "manifest.json").read_text(encoding="utf-8")
    )

    rows = [
        ManifestDocument.model_validate_json(line)
        for line in (Path(run) / "documents.jsonl").read_text(encoding="utf-8").splitlines()
    ]

    assert manifest.run_id == Path(run).name
    assert manifest.status == "abandoned"
    assert [row.kind for row in rows] == ["report"]
    assert rows[0].numbering == "version"
    assert "documents.jsonl" in manifest.artifacts
    assert "manifest" in MODELS and "manifest-document" in MODELS


def test_a_run_missing_a_required_call_does_not_close_complete(capsys, tmp_path, single_day_gpx):
    """Task 10: the rule that a call without --run did not happen, made checkable.

    One check on the one call whose subject is the run, rather than a check per
    command in `validate-plan` — which is where every lesson would otherwise
    land.
    """
    run_path = _new_run(capsys, tmp_path)
    _run(capsys, "inspect-route", str(single_day_gpx), "--run", run_path)

    code, envelope = _run(capsys, "close-run", "--run", run_path, "--status", "complete")

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"required_calls_missing"}
    missing = _issue(envelope, "required_calls_missing")["detail"]["missing"]
    # The call it did make is not listed; the ones it did not are.
    assert "inspect-route" not in missing
    assert {"save-plan", "validate-plan", "save-report", "export-days"} <= set(missing)
    # Required even for a request with no stop line to resolve (D-55).
    assert "resolve-stops" in missing
    assert "propose-stages" in missing
    # Nothing was closed: the run is still open for the calls it is missing.
    manifest = json.loads((Path(run_path) / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "in_progress"
    # And `abandoned` is always available, which is the honest word for it.
    code, _ = _run(capsys, "close-run", "--run", run_path, "--status", "abandoned")
    assert code == EXIT_OK


def test_a_failed_call_does_not_count_as_having_happened(capsys, tmp_path, single_day_gpx):
    """A recorded call that exited non-zero is not the call having been made."""
    run_path = _new_run(capsys, tmp_path)
    _run(capsys, "propose-stages", "--run", run_path)  # no request: it fails

    _, envelope = _run(capsys, "close-run", "--run", run_path, "--status", "complete")

    assert "propose-stages" in _issue(envelope, "required_calls_missing")["detail"]["missing"]


def test_a_tool_writing_into_a_closed_run_is_refused_by_name(capsys, tmp_path, single_day_gpx):
    """D-47 in the envelope: the refusal names the rule, not a bad input."""
    run_path = _new_run(capsys, tmp_path)
    _run(capsys, "close-run", "--run", run_path, "--status", "abandoned")

    code, envelope = _run(capsys, "inspect-route", str(single_day_gpx), "--run", run_path)

    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"run_closed"}
    assert "abandoned" in envelope["issues"][0]["message"]


def _snapshot(directory: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(directory)): path.read_bytes()
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


def _argv_with_closed_run(name: str, parser, run_path: str, scratch: Path) -> list[str]:
    """``name``'s call with every required argument filled and ``--run`` set.

    The values only have to parse: the refusal comes before the handler reads
    any of them. A path-like value points outside the run, so a call the gate
    let through would show as a changed file nowhere but in the run itself.
    """
    argv = [name]
    # A required group of alternatives is satisfied by its first option.
    chosen = {
        group._group_actions[0] for group in parser._mutually_exclusive_groups if group.required
    }
    for action in parser._actions:
        needed = action.required or not action.option_strings or action in chosen
        if action.dest in ("help", "run") or not needed:
            continue
        value = str(action.choices[0]) if action.choices else "1"
        if action.type is None and not action.choices:
            value = str(scratch / "input.json")
        if action.option_strings:
            argv += [action.option_strings[0], value]
        else:
            argv += [value] * (action.nargs if isinstance(action.nargs, int) else 1)
    return [*argv, "--run", run_path]


def test_every_command_naming_a_closed_run_is_refused_and_writes_nothing(capsys, tmp_path):
    """D-47: one refusal before any handler -- no event, note, track or document.

    Every subcommand that takes ``--run``, reads included: a closed run is
    inspected on a copy reopened, never through the tools.
    """
    from gpx_to_trip.cli.app import _build_parser

    run_path = _new_run(capsys, tmp_path / "runs")
    _run(capsys, "close-run", "--run", run_path, "--status", "abandoned")
    before = _snapshot(Path(run_path))
    profile = Path(run_path) / "profile.json"

    subparsers = next(
        action for action in _build_parser()._actions if action.dest == "command"
    ).choices
    commands = {
        name: parser
        for name, parser in subparsers.items()
        if any(action.dest == "run" for action in parser._actions)
    }
    assert {"close-run", "append-note", "export-days", "query-ranking", "inspect-route"} <= set(
        commands
    )
    for name, parser in commands.items():
        argv = _argv_with_closed_run(name, parser, run_path, tmp_path)
        if name == "inspect-route":
            argv += ["--profile-out", str(profile)]
        code, envelope = _run(capsys, *argv)
        assert (code, _issue_codes(envelope)) == (EXIT_INPUT_ERROR, {"run_closed"}), name
        assert _snapshot(Path(run_path)) == before, name


def test_closing_a_run_still_records_the_close_and_its_own_call(capsys, tmp_path):
    """The close is the last write the run takes, and its own call is in the log."""
    run_path = _new_run(capsys, tmp_path)

    code, _ = _run(capsys, "close-run", "--run", run_path, "--status", "abandoned")

    assert code == EXIT_OK
    tail = [(event["kind"], event.get("command")) for event in _events(run_path)[-2:]]
    assert tail == [("run_closed", None), ("tool_call", "close-run")]


# --- save-request: a request drafted from the rider's words (D-42) -----------


def _record_document(**overrides) -> dict:
    document = {
        "request": {
            "title": "Bardo to Swidnica",
            "track": "example/single-day.gpx",
            "default_start_time": "09:00",
            "limits": {"max_distance_km": 80.0},
        },
        "stated": {
            "limits": "I don't want more than 80 km",
            "default_start_time": "nine in the morning",
        },
        "source": "conversation with the rider",
    }
    document.update(overrides)
    return document


def test_save_request_writes_the_request_into_the_run(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    path = _write(tmp_path / "record.json", _record_document())

    code, envelope = _run(capsys, "save-request", path, "--run", run)

    assert code == EXIT_OK
    saved = Path(envelope["data"]["path"])
    assert saved == Path(run) / "input" / "request-record-v1.json"
    assert json.loads(saved.read_text(encoding="utf-8"))["request"]["title"] == "Bardo to Swidnica"
    assert envelope["data"]["stated"] == ["default_start_time", "limits"]
    assert envelope["data"]["source"] == "conversation with the rider"


def test_the_saved_request_states_the_ride_dates_weekday(capsys, tmp_path):
    """The 11-14 run worked out the weekday by hand; the response gives it, or null."""
    run = _new_run(capsys, tmp_path)
    undated = _write(tmp_path / "record.json", _record_document())
    _, envelope = _run(capsys, "save-request", undated, "--run", run)
    assert envelope["data"]["start_date_text"] is None

    document = _record_document()
    document["request"]["start_date"] = "2027-06-05"
    document["stated"]["start_date"] = "the fifth of June"
    dated = _write(tmp_path / "record.json", document)
    _, envelope = _run(capsys, "save-request", dated, "--run", run)
    assert envelope["data"]["start_date_text"] == "Saturday 5 June 2027"


def test_a_request_with_a_value_nothing_accounts_for_is_refused(capsys, tmp_path):
    """The fault §1 exists to prevent: a limit the planner supplied, read as the rider's."""
    run = _new_run(capsys, tmp_path)
    path = _write(
        tmp_path / "record.json",
        _record_document(stated={"default_start_time": "nine in the morning"}),
    )

    code, envelope = _run(capsys, "save-request", path, "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert envelope["data"] is None
    assert "request_field_without_provenance" in _issue_codes(envelope)
    assert "ask the rider" in envelope["message"]
    assert not (Path(run) / "input" / "request-record-v1.json").exists()


def test_a_bare_request_file_is_accepted_and_accounted_for_by_nothing(capsys, tmp_path):
    """A rider who wrote their own JSON still has a request; nothing quotes them on it."""
    run = _new_run(capsys, tmp_path)
    path = _write(tmp_path / "request.json", _record_document()["request"])

    code, envelope = _run(capsys, "save-request", path, "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert "request_field_without_provenance" in _issue_codes(envelope)


def test_each_save_writes_the_next_version(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    path = _write(tmp_path / "record.json", _record_document())

    _run(capsys, "save-request", path, "--run", run)
    _write(tmp_path / "record.json", _record_document(source="a correction"))
    _, envelope = _run(capsys, "save-request", path, "--run", run)

    assert envelope["data"]["version"] == 2
    assert (Path(run) / "input" / "request-record-v1.json").exists()
    assert (Path(run) / "input" / "request-record-v2.json").exists()


def test_saving_the_same_request_again_writes_nothing(capsys, tmp_path):
    """D-44: no version that supersedes nothing; the call names the current one."""
    run = _new_run(capsys, tmp_path)
    path = _write(tmp_path / "record.json", _record_document())

    _run(capsys, "save-request", path, "--run", run)
    code, envelope = _run(capsys, "save-request", path, "--run", run)

    assert code == EXIT_OK
    assert envelope["data"]["version"] == 1
    assert "Unchanged: input/request-record-v1.json is current" in envelope["message"]
    (unchanged,) = [i for i in envelope["issues"] if i["code"] == "revision_unchanged"]
    assert unchanged["severity"] == "info"
    assert unchanged["detail"] == {"current": "input/request-record-v1.json", "version": 1}
    assert not (Path(run) / "input" / "request-record-v2.json").exists()


def test_each_version_has_a_row_naming_what_it_supersedes(capsys, tmp_path):
    """A consumer asks the run for the newest request instead of globbing (D-44, D-45)."""
    run = _new_run(capsys, tmp_path)
    path = _write(tmp_path / "record.json", _record_document())

    _run(capsys, "save-request", path, "--run", run)
    _write(tmp_path / "record.json", _record_document(source="a correction"))
    _run(capsys, "save-request", path, "--run", run)

    rows = open_run(run).documents("request-record")
    assert [row["path"] for row in rows] == [
        "input/request-record-v1.json",
        "input/request-record-v2.json",
    ]
    assert all(row["numbering"] == "version" for row in rows)
    assert "supersedes" not in rows[0]
    assert rows[1]["supersedes"] == "input/request-record-v1.json"
    assert rows[1]["parameters"] == {"record": path}
    newest = document_read(open_run(run), "request-record")
    assert newest.chosen == "newest"
    assert newest.path == Path(run) / "input" / "request-record-v2.json"


def test_a_request_record_named_from_outside_the_run_is_an_error(capsys, tmp_path):
    """Another run's request, or a draft nothing reviewed, is not this run's (D-42)."""
    run = _new_run(capsys, tmp_path)
    foreign = _write(tmp_path / "request-record-v1.json", _record_document())

    rows = inputs_outside(open_run(run), [("request", foreign)])

    assert rows == [{"role": "request", "path": foreign, "severity": "error"}]


def test_the_call_is_recorded_in_the_event_log(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    path = _write(tmp_path / "record.json", _record_document())

    _run(capsys, "save-request", path, "--run", run)

    assert "save-request" in [event.get("command") for event in _events(run)]


def test_a_request_naming_a_track_that_does_not_resolve_is_refused(capsys, tmp_path):
    """Caught before the run spends a query on it, rather than at §2."""
    run = _new_run(capsys, tmp_path)
    document = _record_document()
    document["request"]["track"] = "example/no-such-track.gpx"
    path = _write(tmp_path / "record.json", document)

    code, envelope = _run(capsys, "save-request", path, "--run", run)

    assert code == EXIT_CHECKS_FAILED
    assert "request_track_not_found" in _issue_codes(envelope)
    assert "does not resolve" in envelope["message"]


def test_the_saved_request_reports_the_resolved_track(capsys, tmp_path):
    """The rider's spelling is recorded; a later call needs one that works."""
    run = _new_run(capsys, tmp_path)
    path = _write(tmp_path / "record.json", _record_document())

    _, envelope = _run(capsys, "save-request", path, "--run", run)

    track = envelope["data"]["track"]
    assert track["given"] == "example/single-day.gpx"
    assert Path(track["resolved"]).is_absolute()
    assert Path(track["resolved"]).is_file()


def test_a_version_that_drops_a_lock_is_refused_and_writes_nothing(capsys, tmp_path):
    """D-72: save-request compares the new version with the run's newest."""
    run = _new_run(capsys, tmp_path)
    lock = "lunch stays in the km 48 village"
    first = _record_document()
    first["request"] = {**first["request"], "locked_decisions": [lock]}
    first["quotes"] = {"locked_decisions": {lock: [lock]}}
    _run(capsys, "save-request", _write(tmp_path / "v1.json", first), "--run", run)

    code, envelope = _run(
        capsys, "save-request", _write(tmp_path / "v2.json", _record_document()), "--run", run
    )

    assert code == EXIT_CHECKS_FAILED
    assert "request_lock_dropped" in _issue_codes(envelope)
    assert not (Path(run) / "input" / "request-record-v2.json").exists()

    released = _record_document(released=[{"line": lock, "words": "eat wherever, km 48 is off"}])
    code, envelope = _run(
        capsys, "save-request", _write(tmp_path / "v2b.json", released), "--run", run
    )

    assert code == EXIT_OK
    assert envelope["data"]["released"] == [lock]
    assert envelope["data"]["locks_checked_against"] == "input/request-record-v1.json"


def test_an_amendment_changes_only_what_it_names_and_each_change_carries_its_words(
    capsys, tmp_path
):
    """D-42: a request correction as a delta, not a retyped record."""
    run = _new_run(capsys, tmp_path)
    lock = "lunch stays in the km 48 village"
    first = _record_document()
    first["request"] = {
        **first["request"],
        "notes": "Prefers quiet roads. Lunch around noon.",
        "limits": {"max_distance_km": 80.0, "max_day_duration_h": 8.0},
        "locked_decisions": [lock],
    }
    first["stated"] = {**first["stated"], "notes": "quiet roads"}
    first["quotes"] = {"locked_decisions": {lock: [lock]}}
    code, saved = _run(capsys, "save-request", _write(tmp_path / "v1.json", first), "--run", run)
    assert code == EXIT_OK, saved

    # A change with no words of its own is refused: the old quote was about 80 km.
    bare = {"request": {"limits": {"max_distance_km": 70.0}}}
    code, envelope = _run(
        capsys, "save-request", _write(tmp_path / "a.json", bare), "--amend", "--run", run
    )
    assert code == EXIT_CHECKS_FAILED
    assert _issue_codes(envelope) == {"amend_change_unaccounted"}
    assert not (Path(run) / "input" / "request-record-v2.json").exists()

    amendment = {
        "request": {"limits": {"max_distance_km": 70.0}, "notes": None},
        "derived": {
            "limits.max_distance_km": {
                "from_words": ["make it 70 km at most"],
                "reasoning": "The rider lowered the distance limit to 70 km.",
            }
        },
    }
    code, envelope = _run(
        capsys, "save-request", _write(tmp_path / "b.json", amendment), "--amend", "--run", run
    )

    assert code == EXIT_OK, envelope
    saved = json.loads(Path(envelope["data"]["path"]).read_text(encoding="utf-8"))
    assert saved["request"]["limits"] == {
        **saved["request"]["limits"],
        "max_distance_km": 70.0,
        "max_day_duration_h": 8.0,
    }
    # Carried verbatim: the lock, its quote, the start time's quote.
    assert saved["request"]["locked_decisions"] == [lock]
    assert saved["stated"]["default_start_time"] == "nine in the morning"
    # Cleared, and its quote with it, so no sentence outlives the correction.
    assert saved["request"]["notes"] is None and "notes" not in saved["stated"]
    assert "limits.max_distance_km" in saved["derived"]
    row = open_run(run).latest_document("request-record")
    assert row["derived_from"] == ["input/request-record-v1.json"]


def test_an_amendment_field_given_inside_request_is_moved_to_its_place(capsys, tmp_path):
    """D-96 for the amendment draft: a recorded run put open_questions inside request."""
    run = _new_run(capsys, tmp_path)
    first = {**_record_document(), "open_questions": ["Is the train firm?"]}
    code, saved = _run(capsys, "save-request", _write(tmp_path / "v1.json", first), "--run", run)
    assert code != EXIT_CHECKS_FAILED, saved
    draft = {"request": {"open_questions": []}}
    path = _write(tmp_path / "amend-open.json", draft)

    code, envelope = _run(capsys, "save-request", path, "--amend", "--run", run)

    assert code == EXIT_OK, envelope
    moved = next(i for i in envelope["issues"] if i["code"] == "amend_field_moved")
    assert moved["severity"] == "info"
    assert moved["detail"]["fields"] == ["open_questions"]
    assert envelope["data"]["open_questions"] == []
    assert json.loads(Path(path).read_text(encoding="utf-8")) == draft

    # Given in both places with different values, the agent chooses: refused as before.
    both = {"request": {"open_questions": ["Is the train firm?"]}, "open_questions": []}
    code, envelope = _run(
        capsys, "save-request", _write(tmp_path / "both.json", both), "--amend", "--run", run
    )
    assert code == EXIT_CHECKS_FAILED
    assert _issue_codes(envelope) == {"amend_field_unknown"}


def test_an_amendment_needs_a_request_to_amend(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    path = _write(tmp_path / "a.json", {"request": {"notes": None}})
    code, envelope = _run(capsys, "save-request", path, "--amend", "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"amend_without_request"}


SCENARIO_INPUTS = Path("tests/fixtures/scenarios/multi-day-short/inputs")


def test_query_request_answers_each_version_as_save_request_did(capsys, tmp_path):
    """Whole, --amend, whole: the answer for a version is its save's (D-42, D-44).

    ``locks_checked_against`` is the version before, whole or amended; read
    from ``derived_from`` the third would answer none.
    """
    run = _new_run(capsys, tmp_path)
    whole = str(SCENARIO_INPUTS / "003-request-record.json")
    saves = [
        ("save-request", whole),
        ("save-request", str(SCENARIO_INPUTS / "013-amendment-1.json"), "--amend"),
        ("save-request", whole),
    ]
    answers = []
    for argv in saves:
        code, envelope = _run(capsys, *argv, "--run", run)
        assert code == EXIT_OK, envelope
        answers.append(envelope["data"])
    assert [a["version"] for a in answers] == [1, 2, 3]
    assert [a["locks_checked_against"] for a in answers] == [
        None,
        "input/request-record-v1.json",
        "input/request-record-v2.json",
    ]
    assert answers[0]["stop_lines"] and answers[0][LOCKED_DECISIONS]

    for version, saved in enumerate(answers, start=1):
        code, read = _run(capsys, "query-request", "--version", str(version), "--run", run)
        assert code == EXIT_OK and read["data"] == saved, version
    code, newest = _run(capsys, "query-request", "--run", run)
    assert newest["data"] == answers[-1]
    assert "v3 of 3" in newest["message"]

    code, refused = _run(capsys, "query-request", "--version", "4", "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(refused) == {"request_version_unknown"}
    _, terms = _run(capsys, "query-request", "--field", "request.day_terms", "--run", run)
    assert terms["status"] == "ok" and "request.day_terms" in terms["data"]


def test_query_request_on_a_run_with_no_request_is_refused(capsys, tmp_path):
    run = _new_run(capsys, tmp_path)
    code, envelope = _run(capsys, "query-request", "--run", run)
    assert code == EXIT_INPUT_ERROR
    assert _issue_codes(envelope) == {"request_missing"}
