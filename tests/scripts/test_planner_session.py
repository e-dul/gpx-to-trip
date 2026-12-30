"""The planning session's environment: what a session started in a folder may not read."""

from __future__ import annotations

import importlib.util
import sys

from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "runtime" / "planner_session.py"
_spec = importlib.util.spec_from_file_location("planner_session", _SCRIPT)
session = importlib.util.module_from_spec(_spec)
sys.modules["planner_session"] = session
_spec.loader.exec_module(session)


def _tree(tmp_path):
    cwd = tmp_path / "repo"
    projects, scratch = tmp_path / "projects", tmp_path / "scratch"
    own = session.project_folder(cwd)
    for folder in (projects / "-other", projects / own / "dev-session", projects / own / "memory"):
        folder.mkdir(parents=True)
    (projects / own / "dev-session.jsonl").write_text("{}")
    for folder in (scratch / "-other" / "s1", scratch / own / "dev-session"):
        folder.mkdir(parents=True)
    (scratch / "loose-file.json").write_text("{}")
    return cwd, projects, scratch, own


def test_every_transcript_and_scratch_there_at_the_start_is_denied(tmp_path):
    cwd, projects, scratch, own = _tree(tmp_path)
    denied = session.denied(cwd, projects, scratch)
    assert set(denied) == {
        projects / "-other",
        projects / own / "dev-session",
        projects / own / "dev-session.jsonl",
        projects / own / "memory",
        scratch / "-other",
        scratch / own / "dev-session",
    }
    # Its own folders are not denied whole: its transcript, made after, is read at the close.
    assert projects / own not in denied and scratch / own not in denied


def test_a_session_taken_up_again_reads_its_own_files_and_no_other(tmp_path):
    cwd, projects, scratch, own = _tree(tmp_path)
    (projects / own / "dev-session-2.jsonl").write_text("{}")
    anew = session.denied(cwd, projects, scratch)
    again = session.denied(cwd, projects, scratch, resumed="dev-session")
    assert set(anew) - set(again) == {
        projects / own / "dev-session",
        projects / own / "dev-session.jsonl",
        scratch / own / "dev-session",
    }
    assert set(again) < set(anew)


def test_a_folder_is_denied_with_its_contents_and_a_file_by_itself(tmp_path):
    _, projects, _, own = _tree(tmp_path)
    rules = session.read_rules([projects / "-other", projects / own / "dev-session.jsonl"])
    assert rules == [
        f"Read(/{projects / '-other'}/**)",
        f"Read(/{projects / own / 'dev-session.jsonl'})",
    ]


def test_the_launch_reaches_any_host_and_reads_no_other_session():
    settings = session.launch_settings(REPO_ROOT)
    sandbox = settings["sandbox"]
    assert sandbox["network"]["allowedDomains"] == session.DOMAINS
    assert sandbox["failIfUnavailable"] and not sandbox["allowUnsandboxedCommands"]
    reads = [rule for rule in settings["permissions"]["deny"] if rule.startswith("Read(")]
    assert len(reads) == len(sandbox["filesystem"]["denyRead"])
    assert session.TOOLS[: len(session.PLANNING_TOOLS)] == session.PLANNING_TOOLS


def test_the_launch_refuses_the_commands_that_write_the_store_of_local_facts():
    """D-101: the store grows by a reviewed extraction, never from a planning session."""
    deny = session.launch_settings(REPO_ROOT)["permissions"]["deny"]
    for command in ("save-local-facts", "merge-local-facts"):
        assert f"Bash(uv run gpx-to-trip {command}:*)" in deny
        assert f"Bash(gpx-to-trip {command}:*)" in deny


def test_no_session_approves_a_file_write_by_path_unseen():
    """An allowed Write or Edit is approved for any path; `acceptEdits` approves the folder's."""
    assert not set(session.allowed(session.TOOLS)) & {"Write", "Edit"}
    assert set(session.allowed(session.TOOLS)) | {"Write", "Edit"} == set(session.TOOLS)
    launcher = (REPO_ROOT / "scripts" / "runtime" / "plan_trip.sh").read_text(encoding="utf-8")
    assert '--allowedTools "$allowed"' in launcher


def test_the_launcher_and_the_web_ui_run_one_model_and_effort():
    launcher = (REPO_ROOT / "scripts" / "runtime" / "plan_trip.sh").read_text(encoding="utf-8")
    assert f"\nmodel={session.MODEL}\neffort={session.EFFORT}\n" in launcher


def test_the_launcher_starts_the_session_whose_id_the_run_records():
    launcher = (REPO_ROOT / "scripts" / "runtime" / "plan_trip.sh").read_text(encoding="utf-8")
    assert "export GPX_TO_TRIP_PLANNER_SESSION\n" in launcher
    assert '--session-id "$GPX_TO_TRIP_PLANNER_SESSION"' in launcher
