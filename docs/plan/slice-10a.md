# Slice 10a — multi-day test coverage, and the test levels stabilised

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-27) so the commitment survives the session that made it. Its place in
the sequence is PLAN.md § Slice order's: after slice 10 builds multi-day,
before slice 11.

## Why it is a slice

Slice 9's levels are built on single-day runs: both recorded routes, every
replay, the planner cases and the smoke draft are one day. Slice 10 adds
stages across days and the overnight area between them, which no test level
covers yet. And each level is a draft or newly delivered, so its faults show as
it is used; they are gathered here rather than fixed inside whichever slice
meets them.

## What it would hold

- **Multi-day at each level**, from slice 10's closing run: its recordings
  and an L1 replay; the dry run on `tests/fixtures/dry-runs/multi-day.json`;
  a property for what only a multi-day plan can break (an overnight area
  stated as an area, R-04; a day boundary kept); a planner case on a decision
  across days, if one takes judgement; a smoke scenario over
  `example/multi-day.gpx`.
- **Model graders for the smoke run's checklist lines** (owner, 2026-11-27):
  not needed to start slice 9's smoke run. The lines that are judgement on
  text (which times are quoted, D-67 and D-86; the report's wording, D-68;
  a figure the planner worked out quoted; a complaint answered with a
  compromise and its impact) become model labels one at a time, each once the
  owner ranks at least two replies for it, one good and one bad, as slice 9
  task 8's trust set did. A label reports and fails nothing until the grader
  agrees with that ranking (testing § 4), then leaves the checklist. A judge
  of the whole run is V2 (docs/plan/future.md § *A whole-run judge*).
- **Stabilisation of the test infrastructure**: fixes to the runners,
  graders, fixtures and probes that slices 9b, 9c, 9d and 10 find while using
  them. Each is listed below as it is found, with its source, so it is not
  fixed in passing elsewhere.

## Found meanwhile

| Found in | What | Starting point |
|---|---|---|
| Slice 9 task 9, the rider model's offline check (2026-11-27) | The brief holds the owner's answers from the whole run, so the rider model answers before a question is asked and the check's 0 of 2 turns are mostly that | Brief facts unlocked as the conversation reaches them: a proposal with time allocations opens the rider's reasoning on stop times |
| Slice 9 task 9, the smoke run (2026-11-27) | The rider's accept rule («ok, show me the final plan» before a save; «plan accepted» only to a plan said saved or final) is confirmed offline only: the live run that would show it was cut by the session's usage limit, before a plan was proposed | The next smoke test iteration: one run of `route-1-lake-edit`, `rider_turn_after_last_save` passing on it |

Its *Done when*, to be refined: slice 10's multi-day run replays offline and
is graded by the shared properties, the smoke scenario over the multi-day
track runs from one command, and every row above is fixed, moved or dropped
with a reason.
