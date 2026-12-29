"""The rider model: everything but the model call, offline.

The call itself needs the Agent SDK and a model, and its offline check is run
by hand (`rider_model.py --check`). Here the prompt, the chat as the rider sees
it, the reply's parsing, a route file's validation and the check's tally.
"""

from __future__ import annotations

import importlib.util
import json
import sys

import pytest
from helpers.paths import REPO_ROOT

_spec = importlib.util.spec_from_file_location(
    "rider_model", REPO_ROOT / "scripts" / "testing" / "rider_model.py"
)
rider_model = importlib.util.module_from_spec(_spec)
sys.modules["rider_model"] = rider_model
_spec.loader.exec_module(rider_model)

DIALOGUE = [
    {"role": "rider", "text": "plan a day"},
    {"role": "planner", "text": "Run open."},
    {"role": "planner", "text": "1. Date?"},
    {"role": "rider", "text": "1. Saturday"},
    {"role": "planner", "text": "Saved."},
]


def test_planner_texts_since_the_last_rider_message_are_joined():
    rows = rider_model.chat(DIALOGUE)
    assert [r["role"] for r in rows] == ["rider", "planner", "rider", "planner"]
    assert rows[1]["text"] == "Run open.\n\n1. Date?"


BRIEF = [{"text": "Saturday.", "strength": "normal"}, {"text": "17:00 train", "strength": "strong"}]


def test_the_prompt_holds_the_brief_the_chat_and_the_turn_due():
    prompt = rider_model.rider_prompt(BRIEF, DIALOGUE[:3], due="say 19 km/h", wrap_up=True)
    assert "<brief>\n- [normal] Saturday.\n- [strong] 17:00 train\n</brief>" in prompt
    assert "You:\nplan a day" in prompt
    assert "Assistant:\nRun open.\n\n1. Date?" in prompt
    assert "«say 19 km/h»" in prompt
    assert "the plan as it stands is accepted" in prompt


def test_no_turn_due_and_no_wrap_up_say_nothing_of_them():
    prompt = rider_model.rider_prompt(BRIEF, DIALOGUE[:3])
    assert "Say this in your reply" not in prompt
    assert "Time is nearly up" not in prompt


def test_the_reply_is_parsed_from_its_json():
    text = 'Sure:\n{"reply": "1. Saturday", "off_brief": ["q"], "complaints": [], "accept": false}'
    parsed = rider_model.parse_reply(text)
    assert parsed["reply"] == "1. Saturday"
    assert parsed["off_brief"] == ["q"]
    assert parsed["accept"] is False
    assert parsed["raw"] is None


def test_a_reply_without_json_is_none_with_the_text_kept():
    parsed = rider_model.parse_reply("I cannot")
    assert parsed["reply"] is None
    assert parsed["raw"] == "I cannot"
    assert parsed["accept"] is False


def test_the_revision_moves_with_the_model():
    assert rider_model.rider_revision("a") != rider_model.rider_revision("b")


def _route(tmp_path, settles, brief=None):
    run = tmp_path / "runs" / "r"
    run.mkdir(parents=True)
    (run / "dialogue.jsonl").write_text(
        "\n".join(json.dumps(r) for r in DIALOGUE) + "\n", encoding="utf-8"
    )
    path = tmp_path / "route-x.json"
    path.write_text(
        json.dumps(
            {"dialogue": "runs/r/dialogue.jsonl", "brief": brief or BRIEF, "settles": settles}
        ),
        encoding="utf-8",
    )
    return path


def test_a_route_is_keyed_by_the_rider_turns_after_the_opening(tmp_path, monkeypatch):
    monkeypatch.setattr(rider_model, "REPO", tmp_path)
    route = rider_model.load_route(_route(tmp_path, {"3": {"items": ["Saturday"]}}))
    assert route["indices"] == [3]
    assert route["settles"][3]["items"] == ["Saturday"]


def test_a_route_missing_a_turn_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(rider_model, "REPO", tmp_path)
    with pytest.raises(ValueError, match="rider turns after the opening"):
        rider_model.load_route(_route(tmp_path, {}))


@pytest.mark.parametrize(
    "brief",
    [[], "a text brief", [{"text": "x", "strength": "firm"}], [{"strength": "hint"}]],
)
def test_a_brief_is_a_list_of_preferences_with_a_strength(tmp_path, monkeypatch, brief):
    monkeypatch.setattr(rider_model, "REPO", tmp_path)
    with pytest.raises(ValueError):
        rider_model.load_route(_route(tmp_path, {"3": {"items": ["x"]}}, brief or "x"))


def test_the_instructions_are_the_tracked_documents():
    assert "strong" in rider_model.rider_system()
    assert "more_complete_than_ref" in rider_model.grader_system()
    assert set(rider_model.GRADER_SCHEMA["required"]) >= {"more_complete_than_ref"}


@pytest.mark.parametrize(
    ("verdict", "accept", "expected"),
    [
        ({"settled": [True, True], "contradicts": [], "volunteers": []}, False, True),
        ({"settled": [True, False], "contradicts": [], "volunteers": []}, False, False),
        ({"settled": [True], "contradicts": ["x"], "volunteers": []}, False, False),
        ({"settled": [True], "contradicts": [], "volunteers": ["x"]}, False, False),
        ({"settled": [True], "contradicts": [], "volunteers": []}, True, False),
        ({}, False, False),
        (
            {
                "settled": [True],
                "contradicts": [],
                "volunteers": [],
                "more_complete_than_ref": ["x"],
            },
            False,
            True,
        ),
    ],
)
def test_a_turn_agrees_only_when_all_is_settled_and_nothing_added(verdict, accept, expected):
    assert rider_model.agrees(verdict, False, accept) is expected


def test_the_tally_is_k_of_n_per_turn():
    rows = [
        {"route": "route-1", "turn": 3, "agrees": True},
        {"route": "route-1", "turn": 3, "agrees": False},
        {"route": "route-1", "turn": 8, "agrees": True},
    ]
    assert rider_model.tally(rows) == {"route-1": {"3": "1/2", "8": "1/1"}}


def test_the_report_counts_what_the_grader_flagged_per_turn():
    rows = [
        {
            "route": "route-1",
            "turn": 3,
            "agrees": True,
            "verdict": {"more_complete_than_ref": ["a"]},
        },
        {"route": "route-1", "turn": 3, "agrees": False, "verdict": {"volunteers": ["b"]}},
    ]
    assert "| 3 | 1/2 | 1/2 | 0/2 | 1/2 |" in rider_model.report(rows)


def test_the_checks_grader_is_the_model_asked_for(tmp_path, monkeypatch):
    monkeypatch.setattr(rider_model, "GRADER_MODEL", rider_model.GRADER_MODEL)
    absent = str(tmp_path / "absent")
    assert rider_model.main(["--check", "--evidence", absent, "--grader-model", "other"]) == 0
    assert rider_model.GRADER_MODEL == "other"
