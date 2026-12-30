"""The turn labeller's rules, on single calls and on a small transcript built in a temporary directory."""

from __future__ import annotations

import importlib.util
import json
import sys

import pytest
from helpers.paths import REPO_ROOT

_SCRIPT = REPO_ROOT / "scripts" / "measure" / "turn_labels.py"
_spec = importlib.util.spec_from_file_location("turn_labels", _SCRIPT)
labels = importlib.util.module_from_spec(_spec)
sys.modules["turn_labels"] = labels
_spec.loader.exec_module(labels)
labels = sys.modules["turn_labels"]  # the module the script runs

RUN = "20261120T000000Z-x"
R = f"runs/{RUN}"


def _bash(command):
    return {"name": "Bash", "input": {"command": command}}


@pytest.mark.parametrize(
    ("use", "label", "step"),
    [
        # A draft written is labelled by its document, not by the command that reads it.
        (
            {"name": "Write", "input": {"file_path": f"/r/{R}/stops/readings.json"}},
            "mapping",
            "§3.1 named stops",
        ),
        (
            {"name": "Write", "input": {"file_path": f"/r/{R}/drafts/fit-day2.json"}},
            "judgement",
            "§4.1 day's stops",
        ),
        (
            _bash(f"cat > {R}/drafts/research-plan-day3.json <<'E'\n{{}}\nE"),
            "research",
            "§5 research",
        ),
        # Python building an amendment, its path a concatenation.
        (
            _bash(
                "python3 - <<'E'\nimport json\nR='/r/'\njson.dump(a, open(R+'drafts/amend-3.json','w'))\nE"
            ),
            "mapping",
            "§1 request",
        ),
        (
            _bash(f"sed -i 's/a/b/' {R}/drafts/plan-draft.json; gpx-to-trip save-plan x"),
            "judgement",
            "§7 plan",
        ),
        # Running a command on a draft written in an earlier turn is running a command.
        (
            _bash(f"gpx-to-trip select-variant {R}/stages/selection-draft.json --run {R}"),
            "running commands",
            "§4 stages",
        ),
        # A response saved to the temporary folder is no document.
        (
            _bash(f"gpx-to-trip propose-stages --run {R} > $TMPDIR/st.json"),
            "running commands",
            "§4 stages",
        ),
        # JSON echoed into a command authors it.
        (
            _bash(f"echo '{{\"readings\": []}}' | gpx-to-trip resolve-stops - --run {R}"),
            "mapping",
            "§3.1 named stops",
        ),
        # A decision named in the arguments.
        (
            _bash(f"gpx-to-trip settle-stop stop-1 --place node/2 --run {R}"),
            "mapping",
            "§3.1 named stops",
        ),
        (_bash(f"gpx-to-trip append-note --run {R} --text why"), "relaying", "notes"),
        (
            {"name": "Agent", "input": {"subagent_type": "research-sights"}},
            "research",
            "§5 research",
        ),
        (
            _bash(f"python3 -c 'import json; print(json.load(open(\"{R}/x.json\")))'"),
            "running commands",
            labels.NO_STEP,
        ),
    ],
)
def test_a_call_is_labelled_by_what_it_authors(use, label, step):
    found, found_step, _ = labels.label_call(use)
    assert (found, found_step) == (label, step)


def _rider(text, before):
    return labels.RiderMessage(index=1, at_s=0.0, text=text, planner_before=before)


@pytest.mark.parametrize(
    ("text", "before", "flags"),
    [
        # Two answers to two questions; «10 min» is a figure, not item 10.
        ("eat in Kraków edge, 10 min at Lewiatan", "Where to eat? Shall I plan 10 min?", []),
        (
            "1 sights are ok; 2. ok; 3. top3; Also add post ride activity in Kraków 1h",
            "A? B?",
            ["more items", "addition"],
        ),
        # «add» answering «Shall I add both?» adds nothing.
        ("ok, add both with those minutes", "Shall I add both on day 2?", []),
        # A go after a status message is not unprompted.
        ("ok, go ahead and build the plan", "Once the rocks come back, I'll merge them.", []),
        (
            "two places to add into plan, where do they fit?",
            "When the result arrives, I'll merge.",
            ["unprompted", "addition"],
        ),
    ],
)
def test_a_message_beyond_the_question_is_flagged(text, before, flags):
    rider = _rider(text, before)
    labels._flag([_rider("the request", ""), rider])
    assert rider.flags == flags


def _assistant(message_id, at, blocks, output=10, stop=None):
    usage = {"input_tokens": 1, "cache_read_input_tokens": 99, "output_tokens": output}
    return {
        "type": "assistant",
        "timestamp": at,
        "message": {"id": message_id, "usage": usage, "content": blocks, "stop_reason": stop},
    }


def _tool_use(use_id, command):
    return {"type": "tool_use", "id": use_id, "name": "Bash", "input": {"command": command}}


def _human(at, text):
    return {
        "type": "user",
        "timestamp": at,
        "origin": {"kind": "human"},
        "message": {"role": "user", "content": text},
    }


def test_a_transcript_is_split_into_labelled_turns_and_rider_messages(tmp_path):
    at = "2026-11-20T10:00:{:02d}+00:00".format
    entries = [
        _human(at(0), "plan this"),
        _assistant("m1", at(10), [_tool_use("u1", f"gpx-to-trip new-run --run {R}")]),
        {
            "type": "user",
            "timestamp": at(12),
            "message": {"content": [{"type": "tool_result", "tool_use_id": "u1", "content": "{}"}]},
        },
        _assistant("m2", at(20), [{"type": "text", "text": "Which night?"}], stop="end_turn"),
        _human(at(40), "the first; also add a castle"),
        _assistant(
            "m3",
            at(45),
            [
                {
                    "type": "tool_use",
                    "id": "u2",
                    "name": "Write",
                    "input": {"file_path": f"/r/{R}/stops/readings.json"},
                }
            ],
        ),
        {
            "type": "user",
            "timestamp": at(46),
            "message": {"content": [{"type": "tool_result", "tool_use_id": "u2", "content": "ok"}]},
        },
        _assistant("m4", at(50), [_tool_use("u3", f"gpx-to-trip close-run --run {R}")]),
        {
            "type": "user",
            "timestamp": at(51),
            "message": {"content": [{"type": "tool_result", "tool_use_id": "u3", "content": "{}"}]},
        },
    ]
    transcript = tmp_path / "session.jsonl"
    transcript.write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")

    result = labels.analyse(transcript, RUN)

    assert [t["label"] for t in result["turns"]] == [
        "running commands",
        "relaying",
        "mapping",
        "running commands",
    ]
    # Model time is the gap before each turn's record; the rider's 20 s is idle.
    assert [t["model_s"] for t in result["turns"]] == [10.0, 8.0, 5.0, 4.0]
    assert result["turns"][0]["tool_s"] == 2.0
    rider = result["riders"][1]
    assert rider["planner_before"] == "Which night?"
    assert rider["turns"] == [3, 4]
    assert rider["flags"] == ["addition"]
    cases = labels.write_cases(result, tmp_path / "cases")
    case = json.loads(cases.read_text(encoding="utf-8"))
    assert case["documents_written"] == [f"/r/{R}/stops/readings.json"]
    assert case["turn_labels"] == {"mapping": 1, "running commands": 1}
