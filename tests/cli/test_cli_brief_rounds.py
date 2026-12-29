"""The brief's rounds on route 1's recorded plan, with the claims its question lines imply (D-77).

The recorded plans predate per-candidate claims, so their replays show the
rounds' order only. This case authors the claims each recorded ``note``
implies -- a pass-by a look carrying ``identity`` alone, the rider's fortress
and Kościół Pokoju every claim -- and reads where the fortress's ``hours``
falls: the trials' S-7 label rests on it coming early.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import sys
from pathlib import Path

import pytest
from helpers.paths import FIXTURES, REPO_ROOT

from gpx_to_trip.cli import main
from gpx_to_trip.models.research import WorkerBrief

_spec = importlib.util.spec_from_file_location(
    "replay_scenario", REPO_ROOT / "scripts" / "testing" / "replay_scenario.py"
)
replay_scenario = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("replay_scenario", replay_scenario)
_spec.loader.exec_module(replay_scenario)

ROUTE_1 = FIXTURES / "scenarios" / "route-1"
FORTRESS = "way/183552969"
# What each recorded note asks, as claims; a ref left out keeps its topic's list.
IMPLIED = {
    "way/169602541": ["identity", "access", "hours"],  # inside the rider's town walk
    "way/125010208": ["identity"],  # pass-by
    "way/633711531": ["identity"],  # pass-by
    "way/1107414121": ["identity"],  # pass-by
    "relation/6234891": ["identity", "access"],  # near the lake stop
    "way/127477979": ["identity"],  # pass-by
    "way/256692653": ["identity"],  # pass-by
    "node/13275356762": ["identity"],  # pass-by
}


@pytest.fixture(scope="module")
def sights_brief(tmp_path_factory) -> WorkerBrief:
    work = tmp_path_factory.mktemp("rounds")
    replayed = replay_scenario.replay(ROUTE_1, work, until=52)
    assert not replayed.mismatched
    plan = json.loads((ROUTE_1 / "inputs" / "042-research-plan-draft.json").read_text("utf-8"))
    for topic in plan["topics"]:
        for candidate in topic["candidates"]:
            ref = f"{candidate['osm_type']}/{candidate['osm_id']}"
            if ref in IMPLIED:
                candidate["claims"] = IMPLIED[ref]
    draft = work / "draft.json"
    draft.write_text(json.dumps(plan), encoding="utf-8")
    # A top-up fetch is answered from the scenario's recordings, as the replay's were.
    patch = pytest.MonkeyPatch()
    patch.setitem(os.environ, replay_scenario.ENVIRONMENT, str((work / "recordings").resolve()))
    out = io.StringIO()
    try:
        with contextlib.chdir(REPO_ROOT), contextlib.redirect_stdout(out):
            main(["save-research-plan", str(draft), "--run", str(replayed.run)], full=True)
    finally:
        patch.undo()
    envelope = json.loads(out.getvalue())
    assert envelope["status"] != "error", envelope
    path = next(b["path"] for b in envelope["data"]["briefs"] if b["worker"] == "research-sights")
    return WorkerBrief.model_validate_json(Path(path).read_text("utf-8"))


def test_the_fortress_s_hours_come_in_the_second_round_or_earlier(sights_brief):
    rounds = _rounds(sights_brief)

    assert any(f"{FORTRESS} hours" in turns for turns in rounds[:2])


def test_each_round_holds_one_turn_a_candidate_the_rider_s_first(sights_brief):
    for turns in _rounds(sights_brief):
        refs = [turn.split()[0] for turn in turns]
        assert len(refs) == len(set(refs))
        assert refs[0] == FORTRESS


def test_a_pass_by_whose_identity_the_prefetch_settled_is_left_out(sights_brief):
    briefed = {c.ref for c in sights_brief.candidates}

    assert sights_brief.settled
    assert set(sights_brief.settled) <= {
        ref for ref, claims in IMPLIED.items() if claims == ["identity"]
    }
    assert not briefed & set(sights_brief.settled)


def _rounds(brief: WorkerBrief) -> list[list[str]]:
    """The order cut into rounds: a round ends where a candidate would take a second turn."""
    rounds: list[list[str]] = [[]]
    for turn in brief.order:
        if turn.split()[0] in {t.split()[0] for t in rounds[-1]}:
            rounds.append([])
        rounds[-1].append(turn)
    return rounds
