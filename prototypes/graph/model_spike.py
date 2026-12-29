"""Try the model node on the recorded messages.

    uv run python model_spike.py --prompts work/prompts            # offline: what would be sent
    uv run python model_spike.py --live --trials 3 --out work/live  # calls the model

`--live` calls the model on the installed Claude Code login and needs the
owner's go. Each outcome is one of: `right`; `cautious`, an escalation where
the rider had chosen (costs money, harms nothing); `lost`, a wish missing from
the leftover; `wrong`, nights the rider did not choose.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import deciders
import mapper
from cases import CASES, judge
from nodes import RECORDED, Steps

from gpx_to_trip.runs import open_run


def proposals() -> dict[str, dict[str, Any]]:
    """Each scenario's first proposal, replayed: the areas and the day counts."""
    out = {}
    for scenario in RECORDED:
        with tempfile.TemporaryDirectory() as folder:
            steps = Steps(scenario, Path(folder))
            steps.setup()
            steps.propose()
            run = open_run(steps.run)
            out[scenario] = run.read_json(run.latest_document("stages")["path"])
    return out


def _question(said: dict[str, Any], held: dict[str, Any]) -> mapper.NightsQuestion:
    return mapper.NightsQuestion(said["before"], said["message"], held["areas"], held["day_counts"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prompts", type=Path, help="Write each prompt here; nothing is sent.")
    parser.add_argument("--live", action="store_true", help="Call the model.")
    parser.add_argument("--case", choices=[case.id for case in CASES], help="Only this one.")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--decider", choices=deciders.DECIDERS, default="agent-sdk")
    parser.add_argument("--model", default=deciders.MODEL)
    parser.add_argument("--out", type=Path, help="With --live: where the results go.")
    args = parser.parse_args()
    if bool(args.prompts) == args.live or (args.live and not args.out):
        parser.error("one of --prompts DIR, or --live --out DIR")
    cases = [case for case in CASES if args.case in (None, case.id)]
    proposed = proposals()
    if args.prompts:
        args.prompts.mkdir(parents=True, exist_ok=True)
        for case in cases:
            said, held = case.recorded(), proposed[case.scenario]
            text = mapper.prompt(_question(said, held))
            (args.prompts / f"{case.id}.txt").write_text(f"{mapper.SYSTEM}\n---\n{text}\n", "utf-8")
            print(f"{case.id:18} {len(mapper.SYSTEM) + len(text):6} characters")
        return 0
    args.out.mkdir(parents=True, exist_ok=True)
    decider = deciders.DECIDERS[args.decider](args.out / "cwd", args.model)
    rows = []
    for case in cases:
        said, held = case.recorded(), proposed[case.scenario]
        for trial in range(args.trials):
            decision = mapper.decide(decider, _question(said, held))
            outcome, why = judge(case, decision.mapped, decision.refused)
            answer = decision.mapped.model_dump() if decision.mapped else None
            row = {"case": case.id, "trial": trial, "outcome": outcome, "why": why}
            row |= {"cost_usd": decision.cost_usd, "wall_s": decision.wall_s}
            rows.append({**row, "usage": decision.usage, "by": decision.by, "answer": answer})
            (args.out / "results.json").write_text(
                json.dumps(rows, ensure_ascii=False, indent=1), "utf-8"
            )
            print(json.dumps(row, ensure_ascii=False), flush=True)
    print(dict(Counter(row["outcome"] for row in rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
