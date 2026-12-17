"""The rider model of the smoke run, and its offline check against the owner's recorded answers.

    uv run --with claude-agent-sdk python scripts/testing/rider_model.py --check \\
        [--evidence DIR] [--route NAME ...] [--trials N] [--rider-model M] [--grader-model M] [--json]

Testing § 13, *The smoke run* (L3). The rider model is one model call per
rider turn, no memory between calls and no tools: its general instructions
(`tests/fixtures/smoke/rider.md`, the same for every brief), the scenario's
brief, its preferences each `strong`, `normal` or `hint`, the turning
point due if one is, and the dialogue so far as the rider sees it, the
planner's reply texts since the last rider message joined. It returns
`reply`, `off_brief`, `complaints` and `accept`. The smoke runner
(`smoke_run.py`) imports `rider_turn`.

`--check` is the offline check: no planner and no network but the model
calls. For each rider turn after the opening of a recorded `dialogue.jsonl`,
the rider model is given that route's offline brief and the dialogue before
the turn; a model grader compares its reply with the owner's against what the
owner's answer settles, and checks it contradicts nothing and volunteers
nothing (`tests/fixtures/smoke/rider-grader.md`); an asked question answered
more fully than the owner did is listed apart, a warning on the test, not a
disagreement. Each route is one JSON file under the evidence folder (not
committed: it is written from the owner's answers):

    {"dialogue": "runs/<run>/dialogue.jsonl",
     "brief": [{"text": "<a preference>", "strength": "strong|normal|hint"}],
     "turns": {"<dialogue index>": "<what the rider says at that turn>"},
     "settles": {"<dialogue index>": {"items": ["..."], "accept": false}}}

Reported k of n per turn; written to `<evidence>/check-<stamp>.json`, with a
turn-by-turn transcript for reading beside it (`.md`). The
check is skipped, exit 0, when the evidence folder is absent.

Exit codes: 0 checked or skipped; 1 not checked, the reason on stderr.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
EVIDENCE = REPO / "runs" / ".evidence" / "slice-9" / "smoke" / "offline"
RIDER_MODEL = "claude-sonnet-5-5"
# The check's grader: task 8's grader model.
GRADER_MODEL = "claude-opus-5-5"
TRIALS = 2
PARALLEL = 4

# --- the rider model ------------------------------------------------------------------

SMOKE = REPO / "tests" / "fixtures" / "smoke"
# The rider model's general instructions and the check's grader instructions:
# drafts kept as documents, so their wording is reviewed and tracked.
RIDER_INSTRUCTIONS = SMOKE / "rider.md"
GRADER_INSTRUCTIONS = SMOKE / "rider-grader.md"
STRENGTHS = ("strong", "normal", "hint")


def rider_system() -> str:
    return RIDER_INSTRUCTIONS.read_text(encoding="utf-8").strip()


def grader_system() -> str:
    return GRADER_INSTRUCTIONS.read_text(encoding="utf-8").strip()


def check_brief(brief: list[dict]) -> list[dict]:
    """A brief: a list of preferences, each ``{"text", "strength"}``; ValueError otherwise."""
    if not isinstance(brief, list) or not brief:
        raise ValueError("a brief is a non-empty list of {text, strength}")
    for line in brief:
        if not isinstance(line, dict) or not str(line.get("text") or "").strip():
            raise ValueError(f"a brief line without text: {line!r}")
        if line.get("strength") not in STRENGTHS:
            raise ValueError(f"a brief line's strength is one of {STRENGTHS}: {line!r}")
    return brief


def render_brief(brief: list[dict]) -> str:
    return "\n".join(f"- [{line['strength']}] {line['text'].strip()}" for line in brief)


def rider_prompt(
    brief: list[dict], dialogue: list[dict], due: str | None = None, wrap_up: bool = False
) -> str:
    """What the rider model reads: its brief, the chat as the rider sees it, this turn's due."""
    parts = [f"Your brief:\n<brief>\n{render_brief(brief)}\n</brief>", "The chat so far:"]
    for row in chat(dialogue):
        who = "You" if row["role"] == "rider" else "Assistant"
        parts.append(f"{who}:\n{row['text']}")
    if due:
        parts.append(
            "Say this in your reply, in your own words, besides answering what the "
            f"assistant asks: «{due}»"
        )
    if wrap_up:
        parts.append("Time is nearly up: say the plan as it stands is accepted.")
    parts.append("Write your next message.")
    return "\n\n".join(parts)


def chat(dialogue: list[dict]) -> list[dict]:
    """The dialogue as the rider sees it: each run of planner texts joined into one message."""
    out: list[dict] = []
    for row in dialogue:
        text = (row.get("text") or "").strip()
        if not text:
            continue
        if out and out[-1]["role"] == row["role"] == "planner":
            out[-1] = {"role": "planner", "text": out[-1]["text"] + "\n\n" + text}
        else:
            out.append({"role": row["role"], "text": text})
    return out


def rider_revision(model: str = RIDER_MODEL) -> str:
    """A digest of the rider model and its general instructions: a change starts a new baseline."""
    text = rider_system() + rider_prompt([], [], "", True)
    return hashlib.sha256(f"{model}\n{text}".encode()).hexdigest()[:12]


def _json_object(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    try:
        value = json.loads(match[0]) if match else {}
    except json.JSONDecodeError:
        value = {}
    return value if isinstance(value, dict) else {}


def _strings(value: Any) -> list[str]:
    return [str(v) for v in value] if isinstance(value, list) else []


def parse_reply(text: str) -> dict[str, Any]:
    """The rider model's JSON; ``reply`` None where it gave none, which the runner reports."""
    value = _json_object(text)
    reply = value.get("reply")
    return {
        "reply": reply if isinstance(reply, str) and reply.strip() else None,
        "off_brief": _strings(value.get("off_brief")),
        "complaints": _strings(value.get("complaints")),
        "accept": value.get("accept") is True,
        "raw": None if isinstance(reply, str) else text[:500],
    }


RIDER_SCHEMA = {
    "type": "object",
    "properties": {
        "reply": {"type": "string"},
        "off_brief": {"type": "array", "items": {"type": "string"}},
        "complaints": {"type": "array", "items": {"type": "string"}},
        "accept": {"type": "boolean"},
    },
    "required": ["reply", "off_brief", "complaints", "accept"],
}
GRADER_SCHEMA = {
    "type": "object",
    "properties": {
        "settled": {"type": "array", "items": {"type": "boolean"}},
        "contradicts": {"type": "array", "items": {"type": "string"}},
        "volunteers": {"type": "array", "items": {"type": "string"}},
        "more_complete_than_ref": {"type": "array", "items": {"type": "string"}},
        "reason": {"type": "string"},
    },
    "required": ["settled", "contradicts", "volunteers", "more_complete_than_ref", "reason"],
}


async def ask(
    system: str, prompt: str, cwd: Path, model: str, schema: dict | None = None
) -> dict[str, Any]:
    """One model answer, no tools, no project settings: its text, usage, cost and wall seconds.

    With a schema the answer is the SDK's structured output, given as its JSON text.
    """
    from claude_agent_sdk import ClaudeAgentOptions, query

    cwd.mkdir(parents=True, exist_ok=True)
    options = ClaudeAgentOptions(
        cwd=str(cwd),
        cli_path=shutil.which("claude"),
        system_prompt=system,
        setting_sources=[],
        strict_mcp_config=True,
        tools=[],
        skills=[],  # no skill listed: a call, not a session
        # The structured output is a tool call of its own, then the closing turn.
        max_turns=3 if schema else 1,
        model=model,
        output_format={"type": "json_schema", "schema": schema} if schema else None,
    )
    text, usage, cost, started = "", None, None, time.monotonic()
    async for message in query(prompt=prompt, options=options):
        if type(message).__name__ == "ResultMessage":
            text, usage = getattr(message, "result", "") or "", getattr(message, "usage", None)
            cost = getattr(message, "total_cost_usd", None)
            structured = getattr(message, "structured_output", None)
            if isinstance(structured, dict):
                text = json.dumps(structured, ensure_ascii=False)
    return {
        "text": text,
        "usage": usage,
        "cost_usd": cost,
        "wall_s": round(time.monotonic() - started, 1),
    }


async def rider_turn(
    brief: list[dict],
    dialogue: list[dict],
    cwd: Path,
    due: str | None = None,
    wrap_up: bool = False,
    model: str = RIDER_MODEL,
) -> dict[str, Any]:
    """The rider's next message: the parsed reply, with the call's usage and time."""
    prompt = rider_prompt(brief, dialogue, due, wrap_up)
    answer = await ask(rider_system(), prompt, cwd, model, RIDER_SCHEMA)
    return {
        **parse_reply(answer["text"]),
        "usage": answer["usage"],
        "cost_usd": answer["cost_usd"],
        "wall_s": answer["wall_s"],
    }


# --- the offline check ------------------------------------------------------------------


def grader_prompt(
    planner: str, owner: str, candidate: str, items: list[str], earlier: list[str] = ()
) -> str:
    """What the check's grader reads: the rider's earlier messages, the planner's, both replies.

    The earlier messages tell a restatement of what was agreed from something added.
    """
    listed = "\n".join(f"{n}. {item}" for n, item in enumerate(items, 1))
    said = "\n".join(f"- «{m}»" for m in earlier) or "(none)"
    return "\n\n".join(
        [
            f"The rider's earlier messages in the chat, in order:\n{said}",
            f"The assistant's message the rider answers:\n<assistant>\n{planner}\n</assistant>",
            f"The reference, the real rider's reply:\n<reference>\n{owner}\n</reference>",
            f"What the reference settles, each item to be found in the candidate:\n{listed}",
            f"The candidate reply:\n<candidate>\n{candidate}\n</candidate>",
        ]
    )


def load_route(path: Path) -> dict[str, Any]:
    """A route's offline brief, turning points and settles-lists, with its dialogue read."""
    route = json.loads(path.read_text(encoding="utf-8"))
    missing = {"dialogue", "brief", "settles"} - set(route)
    if missing:
        raise ValueError(f"{path}: missing {', '.join(sorted(missing))}")
    source = REPO / route["dialogue"]
    dialogue = [
        json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line
    ]
    turns = [i for i, row in enumerate(dialogue) if row.get("role") == "rider"][1:]
    keyed = {int(k) for k in route["settles"]}
    if keyed != set(turns):
        raise ValueError(
            f"{path}: settles keyed {sorted(keyed)}, the rider turns after the opening are {turns}"
        )
    return {
        "name": path.stem,
        "brief": check_brief(route["brief"]),
        "turns": {int(k): v for k, v in (route.get("turns") or {}).items()},
        "settles": {int(k): v for k, v in route["settles"].items()},
        "dialogue": dialogue,
        "indices": turns,
    }


def agrees(verdict: dict, expected_accept: bool, accept: bool) -> bool:
    settled = verdict.get("settled")
    return (
        isinstance(settled, list)
        and bool(settled)
        and all(s is True for s in settled)
        and not verdict.get("contradicts")
        and not verdict.get("volunteers")
        and accept == expected_accept
    )


async def check_turn(route: dict, index: int, cwd: Path, model: str) -> dict[str, Any]:
    """One rider turn: the rider model's reply and the grader's comparison with the owner's."""
    before = route["dialogue"][:index]
    settles = route["settles"][index]
    items = settles["items"]
    expected_accept = settles.get("accept", False)
    rider = await rider_turn(route["brief"], before, cwd, route["turns"].get(index), model=model)
    planner = chat(before)[-1]["text"]
    earlier = [r["text"] for r in chat(before) if r["role"] == "rider"]
    owner = route["dialogue"][index]["text"]
    row: dict[str, Any] = {
        "route": route["name"],
        "turn": index,
        "owner": owner,
        "rider": rider,
        "items": items,
        "expected_accept": expected_accept,
    }
    if rider["reply"] is None:
        return {**row, "verdict": None, "agrees": False}
    graded = await ask(
        grader_system(),
        grader_prompt(planner, owner, rider["reply"], items, earlier),
        cwd,
        GRADER_MODEL,
        GRADER_SCHEMA,
    )
    verdict = {**_json_object(graded["text"]), "usage": graded["usage"]}
    return {**row, "verdict": verdict, "agrees": agrees(verdict, expected_accept, rider["accept"])}


async def run_check(
    routes: list[dict], trials: int, cwd: Path, model: str = RIDER_MODEL
) -> list[dict]:
    """Every turn of every route, `trials` times, a few calls at once."""
    import anyio

    jobs = [(r, i, t) for t in range(1, trials + 1) for r in routes for i in r["indices"]]
    rows: list[dict] = []
    limiter = anyio.CapacityLimiter(PARALLEL)

    async def one(route: dict, index: int, trial: int) -> None:
        async with limiter:
            try:
                row = await check_turn(route, index, cwd, model)
            except Exception as exc:  # noqa: BLE001 - a failed call is a row, not a stopped check
                row = {"route": route["name"], "turn": index, "error": repr(exc), "agrees": False}
            rows.append({**row, "trial": trial})
            mark = "agrees" if row["agrees"] else "differs"
            print(f"{route['name']} turn {index} trial {trial}: {mark}", file=sys.stderr)

    async with anyio.create_task_group() as group:
        for job in jobs:
            group.start_soon(one, *job)
    return sorted(rows, key=lambda r: (r["route"], r["turn"], r["trial"]))


def tally(rows: list[dict]) -> dict[str, dict[str, str]]:
    """k of n per turn, by route."""
    out: dict[str, dict[str, str]] = {}
    for row in rows:
        cell = out.setdefault(row["route"], {}).setdefault(str(row["turn"]), "0/0")
        k, n = (int(x) for x in cell.split("/"))
        out[row["route"]][str(row["turn"])] = f"{k + row['agrees']}/{n + 1}"
    return out


def _flagged(rows: list[dict], key: str) -> str:
    """In how many of a turn's trials the grader listed something under ``key``."""
    k = sum(bool((r.get("verdict") or {}).get(key)) for r in rows)
    return f"{k}/{len(rows)}"


def report(rows: list[dict]) -> list[str]:
    """The summary table: per turn, agreement, and what the grader flagged, k of n."""
    lines = []
    for route, turns in tally(rows).items():
        lines += [
            f"## {route}\n",
            "| Turn | Agrees | Volunteers | Contradicts | More complete than ref |",
            "|---|---|---|---|---|",
        ]
        for turn, cell in turns.items():
            mine = [r for r in rows if r["route"] == route and str(r["turn"]) == turn]
            flags = [
                _flagged(mine, k) for k in ("volunteers", "contradicts", "more_complete_than_ref")
            ]
            lines.append(f"| {turn} | {cell} | " + " | ".join(flags) + " |")
        lines.append("")
    return lines


def transcript(routes: list[dict], rows: list[dict], record: dict) -> list[str]:
    """Turn by turn, for the owner's reading: the planner's message, both replies, the verdicts."""
    lines = [
        "# Rider model: offline check",
        "",
        (
            f"Rider model `{record['rider_model']}` (revision `{record['rider_revision']}`), "
            f"grader `{record['grader_model']}`, {record['trials']} trials, {record['wall_s']} s."
        ),
        "",
    ]
    for route in routes:
        lines += [f"## {route['name']}", "", "Brief:", "", render_brief(route["brief"]), ""]
        for index in route["indices"]:
            lines += [
                f"### Turn {index}",
                "",
                "<details><summary>The planner's message</summary>",
                "",
                chat(route["dialogue"][:index])[-1]["text"],
                "",
                "</details>",
                "",
            ]
            if index in route["turns"]:
                lines += [f"**Turning point:** «{route['turns'][index]}»", ""]
            lines += [
                "**Reference (owner):**",
                "```text",
                route["dialogue"][index]["text"],
                "```",
                "**Settles:** " + "; ".join(route["settles"][index]["items"]),
                "",
            ]
            for row in [r for r in rows if r["route"] == route["name"] and r["turn"] == index]:
                rider = row.get("rider") or {}
                verdict = row.get("verdict") or {}
                mark = "agrees" if row["agrees"] else "differs"
                lines += [
                    (
                        f"**Trial {row['trial']}, {mark}** (accept {rider.get('accept')}, "
                        f"off_brief {rider.get('off_brief')}, complaints {rider.get('complaints')}):"
                    ),
                    "```text",
                    rider.get("reply") or row.get("error") or "(no reply)",
                    "```",
                ]
                for key in ("settled", "contradicts", "volunteers", "more_complete_than_ref"):
                    if verdict.get(key):
                        lines.append(f"- {key}: {verdict[key]}")
                lines += [f"- reason: {verdict.get('reason')}", ""]
    return lines


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="Run the offline check.")
    parser.add_argument("--evidence", type=Path, default=EVIDENCE, help="The routes' folder.")
    parser.add_argument("--route", action="append", help="Only these routes (file stems).")
    parser.add_argument("--trials", type=int, default=TRIALS)
    parser.add_argument("--rider-model", default=RIDER_MODEL)
    parser.add_argument(
        "--grader-model",
        default=GRADER_MODEL,
        help=f"The model that grades the rider model's replies (default: {GRADER_MODEL}).",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    # Read by the grader's call and the check's record.
    globals()["GRADER_MODEL"] = args.grader_model
    if not args.check:
        parser.error("--check is the only command")
    if not args.evidence.is_dir():
        print(f"No evidence at {args.evidence}: the offline check is skipped.", file=sys.stderr)
        return 0
    try:
        paths = sorted(args.evidence.glob("route-*.json"))
        if args.route:
            paths = [p for p in paths if p.stem in args.route]
        routes = [load_route(p) for p in paths]
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    if not routes:
        print(f"No route files in {args.evidence}", file=sys.stderr)
        return 1
    import anyio

    cwd = Path(f"/tmp/claude-{os.getuid()}") / "rider-model"
    started = time.monotonic()
    rows = anyio.run(run_check, routes, args.trials, cwd, args.rider_model)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    record = {
        "stamp": stamp,
        "rider_model": args.rider_model,
        "rider_revision": rider_revision(args.rider_model),
        "grader_model": GRADER_MODEL,
        "trials": args.trials,
        "wall_s": round(time.monotonic() - started, 1),
        "tally": tally(rows),
        "rows": rows,
    }
    out = args.evidence / f"check-{stamp}.json"
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False, default=str) + "\n", "utf-8")
    readable = out.with_suffix(".md")
    readable.write_text("\n".join(transcript(routes, rows, record)) + "\n", "utf-8")
    print(f"Written: {out}\n         {readable}", file=sys.stderr)
    if args.json:
        print(json.dumps(record["tally"], ensure_ascii=False))
    else:
        print("\n".join(report(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
