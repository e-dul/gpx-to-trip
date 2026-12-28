"""The recording's renderer, on a small hand-written transcript: what each beat selects and refuses.

Chrome and ffmpeg stay out: the frames' look is checked by eye on a real run.
"""

from __future__ import annotations

import importlib.util
import sys

import pytest
from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "demo" / "render.py"
_spec = importlib.util.spec_from_file_location("render", _SCRIPT)
render = importlib.util.module_from_spec(_spec)
sys.modules["render"] = render
_spec.loader.exec_module(render)

SESSION = REPO_ROOT / "tests" / "fixtures" / "demo" / "session.jsonl"


@pytest.fixture(scope="module")
def read():
    return render.read(SESSION)


def _beat(*events, **given):
    return {"caption": "a beat", "events": list(events), **given}


def _select(read, *beats):
    events, roots = read
    return render.select({"beats": list(beats)}, events, roots)


def test_the_entry_point_is_the_command_as_typed_then_the_skill_started(read):
    """The Claude Code command keeps its name; the skill's own text, paths and all, is one line."""
    beat = _select(read, _beat({"who": "command"}, {"who": "skill"}))[0]
    assert [text for _, text in beat.shown] == [
        "/plan-trip @example/multi-day.gpx Plan this track over three days.",
        "Skill plan-trip started",
    ]


def test_events_are_read_from_the_main_chain_only_and_without_the_harness(read):
    events, roots = read
    assert [e.who for e in events] == [
        "command",
        "skill",
        "call",
        "planner",
        "rider",
        "call",
        "planner",
        "planner",
        "planner",
        "planner",
        "planner",
    ]
    assert not any("worker's own" in e.text or "task-notification" in e.text for e in events)
    assert roots == {"/home/rider/trial/run-1"}


def test_a_call_is_one_line_without_the_shell_prefix_and_a_worker_by_its_type(read):
    beat = _select(
        read, _beat({"who": "call", "has": "new-run"}, {"who": "call", "has": "Research day 1"})
    )[0]
    assert [text for _, text in beat.shown] == [
        "Bash(gpx-to-trip new-run --track example/multi-day.gpx)",
        "Agent(research-sights: Research day 1 sights)",
    ]


def test_a_beats_caption_carries_the_span_of_its_events_in_the_run(read):
    beat = _select(
        read, _beat({"who": "call", "has": "Research day 1"}, {"who": "planner", "has": "merged"})
    )[0]
    assert beat.seconds == 600
    assert render.caption_text(beat, 3) == "3 · a beat · 10 min of the run"
    single = _select(read, _beat({"who": "rider", "has": "8 h"}))[0]
    assert render.caption_text(single, 1) == "1 · a beat"


def test_events_are_shown_in_transcript_order_whatever_the_cut_lists_order(read):
    beat = _select(read, _beat({"who": "rider", "has": "8 h"}, {"who": "command"}))[0]
    assert [e.who for e, _ in beat.shown] == ["command", "rider"]


def test_a_message_keeps_the_lines_named_and_marks_each_cut_once(read):
    kept = {
        "who": "planner",
        "has": "Planning from this",
        "keep": ["Planning", "|---", "| |", "| Limit"],
    }
    text = _select(read, _beat(kept))[0].shown[0][1]
    assert text == (
        "**Planning from this:**\n\n| | | Source |\n|---|---|---|\n| Limit | none | assumed |"
        "\n\n«…»"
    )


def test_a_session_path_is_made_relative_to_where_the_session_ran(read):
    text = _select(read, _beat({"who": "planner", "has": "merged"}))[0].shown[0][1]
    assert text == "The research is merged. Your brief was runs/r1/workers/brief-1.json."


@pytest.mark.parametrize(
    ("has", "what"),
    [
        ("rider@example.org", "an e-mail address"),
        ("elsewhere", "a home directory"),
        ("GPX_TO_TRIP_CONTACT", "a variable's value"),
        ("scratch copy", "a /tmp/ path"),
    ],
)
def test_text_still_private_after_the_rewrite_is_refused_naming_the_beat(read, has, what):
    with pytest.raises(render.CutError, match=f"beat 1 \\(a beat\\): planner .*holds {what}"):
        _select(read, _beat({"who": "planner", "has": has}))


def test_a_private_line_left_out_by_keep_renders(read):
    kept = {"who": "planner", "has": "rider@example.org", "keep": ["The plan is saved"]}
    assert _select(read, _beat(kept))[0].shown[0][1] == "The plan is saved.\n\n«…»"


@pytest.mark.parametrize(
    ("event", "count"),
    [({"who": "planner", "has": "no such words"}, 0), ({"who": "planner", "has": "The"}, 2)],
)
def test_an_event_matching_none_or_several_is_refused(read, event, count):
    with pytest.raises(render.CutError, match=f"matches {count} events, not one"):
        _select(read, _beat(event))


def test_a_card_holding_private_text_is_refused(read):
    with pytest.raises(render.CutError, match="the card holds an e-mail address"):
        _select(read, {"caption": "end", "card": "Write to me@example.org"})
