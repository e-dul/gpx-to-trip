"""What a session cost in API dollars, estimated from its harness transcript.

    uv run python scripts/measure/session_cost.py SESSION.jsonl [SESSION.jsonl ...] [--json]

A development script for this harness (Claude Code), beside
`scripts/measure/transcript_stats.py`, which reads the same transcripts for
what a session read and spent in tokens. A driven run records no cost, and a
headless one only what the SDK reports at its end; the transcript holds each
model turn's usage, so the cost can be estimated for any session after the
fact.

A session's transcript is `~/.claude/projects/<project>/<session-id>.jsonl`;
its workers are `<session-id>/subagents/agent-*.jsonl`, read with it. Each
API call is counted once, by its message id, with the usage of its last
record. Per transcript it prints, for the session itself and for its workers
together, per model family: the turns, the tokens by kind and the estimated
dollars split by kind (input, output, cache read, cache write), then the
total.

**The prices** are `PRICES`, per million tokens, from the Claude API's price
table (cached 2026-11-03): a cache read at the model's own rate, a cache write
at 1.25× input for the 5-minute TTL and 2× for the 1-hour one, Haiku's higher
rate past a 100K-token prompt. A price change is an edit of `PRICES` and its
date. Checked against the SDK's own figure on worker trials (2026-12-15): the
Sonnet session matched; the Haiku worker read about 4× below it, so a Haiku
figure is uncertain. A model with no price is reported with its tokens and no
dollars, and its transcript's total is marked incomplete: unknown, never zero.

Exit codes: 0 reported; 2 a path is not a transcript.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

# Per million tokens: input, output, cache read. Claude API price table, cached 2026-11-03.
PRICES: dict[str, tuple[float, float, float]] = {
    "opus": (4.00, 20.00, 0.20),
    "sonnet": (2.00, 10.00, 0.10),
    "haiku": (0.10, 0.50, 0.01),
}
# Haiku past a 100K-token prompt: input, output, cache read.
HAIKU_LONG = (0.50, 2.50, 0.05)
HAIKU_LONG_FROM = 100_000
WRITE_5M = 1.25
WRITE_1H = 2.0


@dataclass
class Spend:
    """One agent's calls on one model family: tokens by kind, and their dollars."""

    turns: int = 0
    input: int = 0
    output: int = 0
    cache_read: int = 0
    write_5m: int = 0
    write_1h: int = 0
    usd: dict[str, float] | None = field(
        default_factory=lambda: {"input": 0.0, "output": 0.0, "cache_read": 0.0, "cache_write": 0.0}
    )

    @property
    def total_usd(self) -> float | None:
        return None if self.usd is None else sum(self.usd.values())


def family(model: str | None) -> str | None:
    """The price family a model id belongs to, or None when it has no price."""
    for name in PRICES:
        if name in (model or ""):
            return name
    return None


def _calls(transcript: Path) -> dict[str, tuple[str | None, dict]]:
    """Each API call's model and usage by its message id, the last record's usage."""
    calls: dict[str, tuple[str | None, dict]] = {}
    for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        message = entry.get("message")
        if entry.get("type") != "assistant" or not isinstance(message, dict):
            continue
        usage = message.get("usage")
        if not usage:
            continue
        key = message.get("id") or entry.get("uuid") or str(len(calls))
        calls[key] = (message.get("model"), usage)
    return calls


def _add(spend: Spend, name: str | None, usage: dict) -> None:
    cache = usage.get("cache_creation") or {}
    write_1h = cache.get("ephemeral_1h_input_tokens", 0)
    # A record with no split is the default 5-minute TTL.
    write_5m = (
        cache.get("ephemeral_5m_input_tokens", 0)
        if cache
        else usage.get("cache_creation_input_tokens", 0)
    )
    fresh, out, read = (
        usage.get("input_tokens", 0),
        usage.get("output_tokens", 0),
        usage.get("cache_read_input_tokens", 0),
    )
    spend.turns += 1
    spend.input += fresh
    spend.output += out
    spend.cache_read += read
    spend.write_5m += write_5m
    spend.write_1h += write_1h
    if name is None or spend.usd is None:
        spend.usd = None
        return
    price_in, price_out, price_read = PRICES[name]
    if name == "haiku" and fresh + read + write_5m + write_1h > HAIKU_LONG_FROM:
        price_in, price_out, price_read = HAIKU_LONG
    spend.usd["input"] += fresh * price_in / 1e6
    spend.usd["output"] += out * price_out / 1e6
    spend.usd["cache_read"] += read * price_read / 1e6
    spend.usd["cache_write"] += (write_5m * WRITE_5M + write_1h * WRITE_1H) * price_in / 1e6


def session_cost(transcript: Path) -> dict[tuple[str, str], Spend]:
    """The session's spend and its workers', keyed by (agent, model family or the model id)."""
    spends: dict[tuple[str, str], Spend] = defaultdict(Spend)
    workers = sorted((transcript.parent / transcript.stem / "subagents").glob("*.jsonl"))
    for path, agent in [(transcript, "session")] + [(w, "workers") for w in workers]:
        for model, usage in _calls(path).values():
            name = family(model)
            _add(spends[(agent, name or str(model))], name, usage)
    return dict(spends)


def turn_costs(transcript: Path) -> dict[str, float | None]:
    """The dollars of each of the session's own turns by its message id, workers' left out.

    None where the model has no price, but 0 for a turn that used no token: the
    harness writes some under a model of its own.
    """
    costs = {}
    for turn, (model, usage) in _calls(transcript).items():
        spend = Spend()
        _add(spend, family(model), usage)
        tokens = spend.input + spend.output + spend.cache_read + spend.write_5m + spend.write_1h
        costs[turn] = spend.total_usd if tokens else 0.0
    return costs


def total(spends: dict[tuple[str, str], Spend]) -> float | None:
    """The transcript's dollars, or None when any of its models has no price."""
    values = [s.total_usd for s in spends.values()]
    return None if any(v is None for v in values) else sum(values)


def render(transcript: Path, spends: dict[tuple[str, str], Spend]) -> str:
    lines = [
        f"## {transcript.name}",
        "",
        "| Agent | Model | Turns | Output | Cache read | Write 5m | Write 1h | $ | input / output / read / write |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for (agent, name), s in sorted(spends.items()):
        usd = "unknown" if s.usd is None else f"{s.total_usd:.2f}"
        split = "—" if s.usd is None else " / ".join(f"{v:.2f}" for v in s.usd.values())
        lines.append(
            f"| {agent} | {name} | {s.turns} | {s.output / 1e3:.1f}k | {s.cache_read / 1e6:.2f}M "
            f"| {s.write_5m / 1e3:.1f}k | {s.write_1h / 1e3:.1f}k | {usd} | {split} |"
        )
    whole = total(spends)
    lines += [
        "",
        f"Total: {'unknown (a model has no price)' if whole is None else f'${whole:.2f}'}",
    ]
    return "\n".join(lines)


def to_json(costs: dict[Path, dict[tuple[str, str], Spend]]) -> str:
    return json.dumps(
        [
            {
                "transcript": str(path),
                "total_usd": total(spends),
                "spend": [
                    {"agent": agent, "model": name, **asdict(s), "total_usd": s.total_usd}
                    for (agent, name), s in sorted(spends.items())
                ],
            }
            for path, spends in costs.items()
        ],
        indent=2,
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("transcripts", type=Path, nargs="+", help="Session .jsonl transcripts.")
    parser.add_argument("--json", action="store_true", help="Print JSON instead of Markdown.")
    args = parser.parse_args(argv)
    missing = [p for p in args.transcripts if not p.is_file()]
    if missing:
        print(f"not a transcript: {', '.join(map(str, missing))}", file=sys.stderr)
        return 2
    costs = {p: session_cost(p) for p in args.transcripts}
    print(to_json(costs) if args.json else "\n\n".join(render(p, s) for p, s in costs.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
