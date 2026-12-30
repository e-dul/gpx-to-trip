"""The session cost script, on small transcripts built in a temporary directory."""

from __future__ import annotations

import json

import pytest

from gpx_to_trip_tools import session_cost as cost


def _call(message_id, model, *, fresh=0, output=0, read=0, write_5m=0, write_1h=0):
    usage = {
        "input_tokens": fresh,
        "output_tokens": output,
        "cache_read_input_tokens": read,
        "cache_creation_input_tokens": write_5m + write_1h,
        "cache_creation": {
            "ephemeral_5m_input_tokens": write_5m,
            "ephemeral_1h_input_tokens": write_1h,
        },
    }
    return {
        "type": "assistant",
        "message": {"id": message_id, "model": model, "usage": usage, "content": []},
    }


def _write(path, entries):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")


def test_a_call_logged_twice_is_priced_once_and_each_kind_at_its_rate(tmp_path):
    transcript = tmp_path / "s.jsonl"
    first = _call("m1", "claude-sonnet-5-5", fresh=1_000_000)
    again = _call("m1", "claude-sonnet-5-5", fresh=1_000_000, output=1_000_000)
    other = _call("m2", "claude-sonnet-5-5", read=1_000_000, write_5m=1_000_000, write_1h=1_000_000)
    _write(transcript, [first, {"type": "user", "message": {"content": []}}, again, other])

    spend = cost.session_cost(transcript)[("session", "sonnet")]

    assert spend.turns == 2
    assert spend.usd["input"] == pytest.approx(2.00)
    assert spend.usd["output"] == pytest.approx(10.00)
    assert spend.usd["cache_read"] == pytest.approx(0.10)
    assert spend.usd["cache_write"] == pytest.approx(2.00 * 1.25 + 2.00 * 2.0)


def test_workers_are_read_beside_the_session_and_kept_apart(tmp_path):
    transcript = tmp_path / "s.jsonl"
    _write(transcript, [_call("m1", "claude-sonnet-5-5", output=1000)])
    _write(
        tmp_path / "s" / "subagents" / "agent-a.jsonl",
        [_call("w1", "claude-haiku-5-5", output=1000)],
    )

    spends = cost.session_cost(transcript)

    assert set(spends) == {("session", "sonnet"), ("workers", "haiku")}


def test_a_haiku_call_past_its_long_prompt_takes_the_higher_rate(tmp_path):
    transcript = tmp_path / "s.jsonl"
    _write(
        transcript, [_call("m1", "claude-haiku-5-5", fresh=1000, read=150_000, output=1_000_000)]
    )

    spend = cost.session_cost(transcript)[("session", "haiku")]

    assert spend.usd["output"] == pytest.approx(2.50)


def test_a_model_with_no_price_leaves_the_total_unknown_not_zero(tmp_path):
    transcript = tmp_path / "s.jsonl"
    _write(
        transcript,
        [
            _call("m1", "claude-sonnet-5-5", output=1000),
            _call("m2", "some-other-model", output=1000),
        ],
    )

    spends = cost.session_cost(transcript)

    assert spends[("session", "some-other-model")].usd is None
    assert spends[("session", "some-other-model")].output == 1000
    assert cost.total(spends) is None
    assert "unknown" in cost.render(transcript, spends)


def test_each_turn_has_its_own_cost_and_one_with_no_price_is_unknown(tmp_path):
    transcript = tmp_path / "s.jsonl"
    _write(
        transcript,
        [
            _call("m1", "claude-sonnet-5-5", fresh=1_000_000),
            _call("m1", "claude-sonnet-5-5", fresh=1_000_000, output=1_000_000),
            _call("m2", "some-other-model", output=1000),
            _call("m3", "<synthetic>"),
        ],
    )
    _write(
        tmp_path / "s" / "subagents" / "agent-a.jsonl",
        [_call("w1", "claude-haiku-5-5", output=1000)],
    )

    costs = cost.turn_costs(transcript)

    assert costs == {"m1": pytest.approx(12.00), "m2": None, "m3": 0.0}


@pytest.mark.xfail(
    strict=True,
    reason="a session once stopped: the harness's own empty turn makes the total unknown",
)
def test_a_turn_with_no_token_leaves_the_total_known(tmp_path):
    transcript = tmp_path / "s.jsonl"
    _write(
        transcript,
        [_call("m1", "claude-sonnet-5-5", fresh=1_000_000), _call("m2", "<synthetic>")],
    )

    assert cost.total(cost.session_cost(transcript)) == pytest.approx(2.00)


def test_a_missing_transcript_exits_2(tmp_path, capsys):
    assert cost.main([str(tmp_path / "none.jsonl")]) == 2
    assert "not a transcript" in capsys.readouterr().err
