# Testing: what a test asserts

What a test asserts: the properties, the graders, the three kinds of check. A
section of the [testing approach](index.md), cited by its number.

## 4. What a test asserts

A test asserts properties, not a snapshot of the output, so that two different
valid plans both pass:

- a hard limit is met, or the plan reports it as unresolved;
- a decision the rider locked is kept;
- the start times and schedule fields a day needs are present;
- every id and source reference resolves;
- a published figure agrees with the calculation behind it;
- research left incomplete is not presented as confirmed, and unknown is
  never zero;
- an export reflects the accepted plan.

Outcomes are judged, not the route taken to them. A test does not require one
historical sequence of calls unless that call is itself a requirement
([Anthropic, multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)).

A grader works on any runner's output, so it is tried on recorded runs first:

| Grader | Reads | Gives |
|---|---|---|
| state | run documents, `validate-plan` | pass or fail per property |
| trace | `events.jsonl`, the dialogue, a transcript | pass or fail per property |
| measure | bytes, calls, tokens, durations | a figure beside its baseline: a benchmark |
| human | the plan | new criteria |

L0 and L1 pass or fail and can block a change; L2 and L3 give k of n trials.
L1's difference from a baseline is reported, never failed (owner, 2026-11-22).

Checks come in three kinds, kept apart:

1. **Derived from the specification**: reusable and mostly deterministic.
   Most of them are `validate-plan` checks already.
2. **Derived from a failure**: a narrow assertion on one observed mistake,
   citing the finding it closes. This is the regression set in
   [plan/slice-9.md](../../plan/slice-9.md) § Evaluation and agent design.
   A lesson in [trip-planning/lessons.md](../../trip-planning/lessons.md) still lands
   where it says it must.
3. **Open-ended quality judgement**: exploratory, and done by a person, until
   its criteria are clear enough to automate. A model grader is not trusted
   before it has been tested against known-good and deliberately bad plans,
   with the owner's rankings as that calibration
   ([Anthropic, demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)).

**A failure is not re-run until it passes.** A model-dependent test records
its first attempt, and where a bounded retry is part of the workflow, how that
retry did.
