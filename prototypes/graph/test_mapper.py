"""The model node without a model: a stand-in returns the answer, code does the rest."""

from __future__ import annotations

import json
from typing import Any

import deciders
import mapper
import pytest
from cases import CASES, TURN_CASES, judge
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from mapper import Decision, Mapped, NightsQuestion, check
from nodes import RECORDED, Steps
from pydantic_ai.messages import ModelResponse, TextPart
from pydantic_ai.models.function import FunctionModel
from spike import RUNNERS, compare
from spike import runner as module

from gpx_to_trip.runs import open_run

AREAS = [
    {"area_id": "a", "name": "Bardo", "named_by": "inside", "from_km": 10.0, "to_km": 12.0},
    {"area_id": "b", "name": "Srebrna", "named_by": "nearest", "from_km": 20.0, "to_km": 21.0},
    {"area_id": "c", "name": "Srebrna", "named_by": "inside", "from_km": 22.0, "to_km": 23.0},
]


def stand_in(nights=(), leftover=(), escalate=None):
    """A decider that is no model at all: the boundary holds no prompt."""
    answer = Mapped(nights=list(nights), leftover=list(leftover), escalate=escalate)
    return lambda question: Decision(answer, "stand-in")


@pytest.mark.parametrize(
    ("nights", "leftover", "reason"),
    [
        (["a", "c"], ["lunch in\nBardo"], None),
        (["a", "x"], [], "not a listed area: x"),
        (["a"], [], "1 night(s) chosen for [3] day(s)"),
        ([], [], "0 night(s) chosen for [3] day(s)"),
        (["c", "a"], [], "the nights are not in route order"),
        (["a", "a"], [], "the nights are not in route order"),
        (["a", "b"], [], "near Srebrna (km 20) cannot be pinned by its name"),
        (["a", "c"], ["dinner"], "leftover not in the rider's words: ['dinner']"),
    ],
)
def test_an_answer_code_cannot_use_is_an_escalation(nights, leftover, reason):
    mapped = Mapped(nights=nights, leftover=leftover, escalate=None)
    assert check(mapped, "Bardo, Srebrna,  lunch in Bardo", AREAS, [3]) == reason


QUESTION = NightsQuestion("Which nights?", "Bardo and Srebrna", AREAS, [3])


def pydantic_ai_model(respond):
    return FunctionModel(lambda messages, _: ModelResponse(parts=[TextPart(respond(messages))]))


class ChatStandIn(BaseChatModel):
    """LangChain's side: JSON is sent as the call of the bound tool, other text as text."""

    respond: Any

    @property
    def _llm_type(self) -> str:
        return "stand-in"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        text = self.respond(messages)
        if text.startswith("{"):
            call = {"name": "Mapped", "args": json.loads(text), "id": "1"}
            message = AIMessage("", tool_calls=[call])
        else:
            message = AIMessage(text)
        return ChatResult(generations=[ChatGeneration(message=message)])


# Each library's decider, and its stand-in for a model.
LIBRARIES = {
    "pydantic-ai": (deciders.pydantic_ai, pydantic_ai_model),
    "langchain": (deciders.langchain, lambda respond: ChatStandIn(respond=respond)),
}


def answering(library, cwd, *texts, seen=None):
    """The library's decider over a model that gives each text in turn, the last one repeated."""
    left = list(texts)

    def respond(messages):
        if seen is not None:
            seen.append(str(messages))
        return left.pop(0) if len(left) > 1 else left[0]

    decider, model = LIBRARIES[library]
    return decider(cwd, model(respond))


@pytest.mark.parametrize("library", LIBRARIES)
def test_a_language_model_answers_behind_the_same_boundary(library, tmp_path):
    text = json.dumps({"nights": ["a", "c"], "leftover": [], "escalate": None})
    seen = []
    decision = mapper.decide(answering(library, tmp_path, text, seen=seen), QUESTION)
    assert decision.refused is None
    assert decision.mapped == Mapped(nights=["a", "c"], leftover=[], escalate=None)
    assert decision.confidence is None
    [sent] = seen
    assert "Bardo and Srebrna" in sent
    assert "Never choose for them" in sent


@pytest.mark.parametrize("bad", ["Sure!", '{"nights": "a"}'])
@pytest.mark.parametrize("library", LIBRARIES)
def test_an_answer_out_of_shape_is_asked_again_then_escalated(library, bad, tmp_path):
    text = json.dumps({"nights": ["a", "c"], "leftover": [], "escalate": None})
    seen = []
    repaired = mapper.decide(answering(library, tmp_path, bad, text, seen=seen), QUESTION)
    assert repaired.refused is None
    assert len(seen) == 2
    seen.clear()
    never = mapper.decide(answering(library, tmp_path, bad, seen=seen), QUESTION)
    assert never.refused.startswith("no valid answer")
    assert len(seen) == 2


@pytest.mark.parametrize("library", LIBRARIES)
def test_an_answer_in_shape_and_wrong_is_ours_to_refuse(library, tmp_path):
    text = json.dumps({"nights": ["a", "x"], "leftover": [], "escalate": None})
    decision = mapper.decide(answering(library, tmp_path, text), QUESTION)
    assert decision.refused == "not a listed area: x"


def test_the_judge_tells_a_wrong_choice_from_a_cautious_one():
    case = next(c for c in CASES if c.id == "option-a")
    right = Mapped(nights=list(case.nights), leftover=["For the extras"], escalate=None)
    assert judge(case, right, None)[0] == "right"
    assert judge(case, right.model_copy(update={"leftover": []}), None)[0] == "lost"
    assert judge(case, right.model_copy(update={"nights": ["area-km60"]}), None)[0] == "wrong"
    assert judge(case, None, "unsure")[0] == "cautious"
    undecided = next(c for c in CASES if not c.nights)
    assert judge(undecided, None, "a question")[0] == "right"
    assert judge(undecided, right, None)[0] == "wrong"


def at_the_pause(runner, scenario, work, decider):
    """The run at the question the nights answered: every recorded split asked first."""
    steps = Steps(scenario, work, decider)
    steps.setup()
    module(runner).advance(steps)
    for index in range(len(RECORDED[scenario].answers) - 1):
        module(runner).advance(steps, steps.answer(index))
    return steps


def says(text):
    return {"kind": "message", "before": "Which nights?", "message": text}


@pytest.mark.parametrize("runner", RUNNERS)
def test_nights_mapped_from_text_reach_the_replays_selection(runner, tmp_path):
    nights = ["area-km63", "area-km126"]
    steps = at_the_pause(runner, "multi-day-alt", tmp_path, stand_in(nights))
    said = says("Recommended is fine")
    assert module(runner).advance(steps, said) is None
    found = compare(steps)
    # Only the quote differs: the recorded planner put its own question into it.
    assert set(found) == {"input/request-record-v2.json"}
    assert all("quotes" in line for line in found["input/request-record-v2.json"])


@pytest.mark.parametrize("runner", RUNNERS)
def test_a_longer_message_locks_its_nights_and_keeps_the_rest(runner, tmp_path):
    rest = "2. Nowy Sącz 1h stop"
    nights = ["area-km60", "area-km132"]
    steps = at_the_pause(runner, "multi-day", tmp_path, stand_in(nights, [rest]))
    assert module(runner).advance(steps, says(f"1. lock both with 3 day plan. {rest}")) is None
    run = open_run(steps.run)
    request = run.read_json(run.latest_document("request-record")["path"])["request"]
    assert request["days"] == 3
    chosen = run.read_json(run.latest_document("stages")["path"])["variants"][0]
    ends = [day["overnight"]["area"] for day in chosen["days"][:2]]
    assert ends == ["Szczawnica", "Gródek nad Dunajcem"]


@pytest.mark.parametrize("runner", RUNNERS)
def test_an_escalation_asks_again_and_changes_nothing(runner, tmp_path):
    decider = stand_in(escalate="asks about another split")
    steps = at_the_pause(runner, "multi-day-alt", tmp_path, decider)
    before = steps.run.joinpath("documents.jsonl").read_text("utf-8")
    waiting = module(runner).advance(steps, says("is there a variant in Rabsztyn?"))
    assert waiting["escalated"] == "asks about another split"
    assert steps.run.joinpath("documents.jsonl").read_text("utf-8") == before
    # And the pause still takes the recorded answer.
    assert module(runner).advance(steps, steps.answer(0)) is None
    assert compare(steps) == {}


@pytest.mark.skipif(not TURN_CASES.is_dir(), reason="the recorded messages are not tracked")
@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_a_case_is_solvable(case, tmp_path):
    """Its expected answer passes the checks against the scenario's real areas."""
    steps = Steps(case.scenario, tmp_path)
    steps.setup()
    steps.propose()
    run = open_run(steps.run)
    held = run.read_json(run.latest_document("stages")["path"])
    message = case.recorded()["message"]
    assert all(word in message for word in case.kept)
    if case.nights:
        mapped = Mapped(nights=list(case.nights), leftover=list(case.kept), escalate=None)
        # A run at an earlier pause may weigh other day counts than the rider settled on.
        counts = {*held["day_counts"], len(case.nights) + 1}
        assert check(mapped, message, held["areas"], sorted(counts)) is None
