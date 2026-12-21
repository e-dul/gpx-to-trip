# Slice 12a — the fifth consolidation: structure and maintenance

**Status: not started, and not designed yet.** A placeholder (owner,
2026-12-17) so the consolidation after slices 11, 11a and 12 is planned.
Its place in the sequence is PLAN.md § Slice order's: after slice 12, before
slice 13's recording and publication check.

## Why it is a slice

PLAN.md § Planning the next slice: a consolidation after every two or three
feature slices. Slices 11, 11a and 12 add the report's content core, its MD
and HTML renderers, and the stabilisation between them. This slice applies
slice 10b's structure work to what they add, so the package that slice 13
records and publishes has kept the shape 10b gave it. It changes no
product behaviour, which a replay over every scenario shows (testing § 6).

## What it would hold

A consolidation's standing work (PLAN.md § Planning the next slice):

- `tests/repo/test_doc_budget.py`'s warnings read, and its size
  distribution (built in slice 10b, batch 0) compared with 10b's figures.
- The closed slice files emptied and deleted into docs/plan/history.md.
- The planning load re-measured against slice 10b's figures, each growth
  named with its reason.

Slice 10b's kinds of work, re-run on what slices 11, 11a and 12 add, using
the tools 10b built (docs/plan/history.md has its row):

- The dependency table and definition map, recomputed: the modules with
  high fan-out and many lines.
- No public dataclass in a core module but in a file module: slice 10b
  replaces the layer allowlist with that rule (its batch 2, task 2.1).
- The module families checked against 10b's subpackages (its 2.2): a new
  core module placed in its family, a family of three or more at the root
  made a subpackage.
- `cli/` modules holding only parsing, the run's reads and writes, and the
  response.
- Modules under the size budget.
- The registers triaged by marks (docs/documentation.md § How a document
  stays current): docs/plan/engineering.md, docs/plan/future/,
  docs/trip-planning/lessons.md, the specification's entries.

## Moved from slice 10b (owner, 2026-12-17)

- **The stop lifecycle collapsed into one shape: moved to slice 11**
  (owner, 2026-12-19: built with the place reference `PlaceRef`, «to
  simplify the core», as slice 11's task 1). Its text is slice 11's
  § *Tasks*, task 1, and § *Left to design*; this item's earlier text is in
  git history at 8c0a966. The stored shape is done (0.70.0); what is left
  came back, § *Moved from slice 11*.
- **The two costs, as slice 10b left them** (owner, 2026-12-15 and
  2026-12-17: «both are things to track and improve, lets work on their
  design later … Waiting for tests is sometimes annoying for me. Also
  manifest is embarrassing on design level, even if has no serious impact»).
  - *The manifest.* 10b built option (a), the file list at `close-run` only
    (its 2.5): an open run's manifest lists no files, a closed one what it
    did. What stays for this slice is the manifest's document rows:
    `documents` is re-read and re-parsed by nearly every command
    (`Run.documents`, `Run.latest_document`) and by the test scripts
    (`grade_run.py`, `extract_scenario.py`, `restart_summary.py`,
    `run_stats.py`), often several times a command, and its structure the
    owner finds overbuilt («document entries are also overbuild imho,
    structure could be simpler. But it can be addressed step by step»).
    Measured before 2.5, on the `multi-day` replay (98 commands): 219
    writes listed 27,754 paths, about 11% of the replay's time; the closing
    run's manifest was 94 KB, 265 artifacts and 211 document rows.
  - *The day-split search.* Settled in 10b (its 5.1), nothing moves here:
    after 2.4 the search builds 252 schedules on the `multi-day` replay
    (27,859 before), and `DaySchedules.windows` (0.69.3) removed the
    largest remaining repeat (`propose-stages` 15.96 → 9.92 s over 10b's
    replays, whole replay 44.9 → 35.8 s). `derive_stop_plan` per day with a
    time limit no longer calls for a design.
- **What 10b's specification rewrite left over budget** (10b's 5.3,
  2026-12-18; recorded, not a decision): `specification/research.md` (1,305
  lines) and `stops.md` (1,084) over the 1,000-line limit, and seven entries
  over 75 lines (D-68 99, D-57 90, D-74 85, D-11 84, D-101 84, D-85 81, D-42
  77), each a rule whose Detail lists its cases; and two merge candidates
  the writers reported (D-84a's last paragraph; D-28's, kept as they are by
  the owner, 2026-12-18). The size was not 10b's aim, so none was cut for it.

## Moved from slice 11 (owner, 2026-12-20)

What slice 11's task 1 (0.70.0, 7731e8d) left of the stop and place
models; docs/plan/engineering.md § *Stop and place models — the outlook*,
item 3, points here.

- **One working stop inside a pass.** Task 1 made the stored stop one shape
  (a stop addition is the stop answering a rider's line, stored once, D-38)
  and did not settle the classes a stop passes through on its way to a
  `PlannedStop`, which its design left to the build by design.md rule 11.
  Today: a rule break is a bare `dict` in `schedule.stops` with working keys
  (`after_h`, `criterion`, `rule`, `prefer`, the place pair, dropped by
  `SCHEDULE_ONLY_STOP_FIELDS`); a rider's stop is a `StopAddition`
  (`types/stops.py`), merged with the rule's marks as `Mark`s
  (`stops/marks.py`) and turned into a `dict` again (`day/stops.py`,
  `_decided`); matching reads a `StopPosition`, three fields copied from the
  dict, and returns a `StopMatch` (`stops/match.py`); a decided stop is a
  `DecidedStop`, the dict with the `Place` it names (`stops/decided.py`);
  the pass returns `Placed` (`stops/placement.py`) and `PlannedStop` is
  validated from its dicts. Uses at 0.70.0: `StopAddition` 20 in 7
  modules, `StopMatch` 21 in 3, `Mark` 19 in 3, `StopPosition` 9 in 3,
  `StopPlan` 9 in 3, `Placed` 7 in 4, `DecidedStop` 6 in 2. *Starting
  point, not checked against the code:* one typed working stop in place of
  the `dict`, `StopAddition` and `StopPosition`; `StopMatch`, `StopPlan`
  and `Placed` kept, as records of a pass rather than of a stop. None is
  stored, so the replays show no difference.
- **One model for hours read at a moment** (task 1's survey).
  `types.stops.Verdict` (reading, reason, rule, checked_at, local facts as
  objects) and `models.stops.StopHours` (the same and `opening_hours`, local
  facts as ids) are one record twice, the second built from the first
  (`hours.py`). A stored shape: `StopHours` is in every placed stop's
  `placement.hours`.
- **The replay's time across slice 11** (owner, 2026-12-21). At 0.77.0,
  `replay_versions.py --ref 7731e8d` (the last commit before slice 11), one
  replay per version, took 38.1 s against 30.4 s, with every command about
  15–25 % slower, ones slice 11 did not touch included: `propose-stages`
  8.54 → 10.22 s, `resolve-stops` 3.78 → 4.55 s,
  `find-places-along-route` 3.61 → 4.30 s, `rank-candidates` 2.29 → 2.78
  s. Each task's own replay against the commit before it showed no such
  step, and a uniform slowdown may be machine load. **Check again** with
  `--repeat 3` (medians, alternating) against 7731e8d and against the
  slice's last commit; if it holds, find which commit brought it
  (`replay_versions.py --ref` on each of slice 11's commits) and what
  changed in a path every command takes (the run's event log, the stored
  shapes read and written, the models' validation, `effort_model_minutes`
  added to every schedule). Only `save-report` was meant to grow (0.35 s a
  call on the multi-day scenario: the maps and profiles).

## Tool candidates

- **A rewrite's coverage check: built in slice 10b** (owner, 2026-12-17,
  its batch 4's *Decisions* 1): `scripts/repo/rewrite_coverage.py <file>
  [--ref <commit>] [--dropped <json>]` prints the quotes, code spans,
  numbers and ids of a file's old text its rewrite lacks. Used on 10b's
  specification rewrite, where it found only build records and place names
  dropped, as intended. This slice's register triage uses it.
- **A run's errors with their messages** (slice 11's closing run's review,
  `20261221T143734Z-multi-day-alt`, 2026-12-21, § 7; placed by the owner).
  The review's table of errors (call, error, retried, how it ended) needed
  each failed call's message, and the tools give less:
  `transcript_stats.py`'s *Failed calls* gives a code or the message's
  first line, and `run_stats.py` counts statuses only. The review pulled
  the messages from the session transcript and the run's `events.jsonl` by
  two ad-hoc python scripts, and rendered `dialogue.jsonl` to text by a
  third. In that run the messages carried the finding: `field_unknown` ×6
  named the fields available at the level guessed, `amend_invalid` named
  the two lines in two `spare_time_taken` entries, `invalid_plan` the four
  `extra_forbidden` fields. **Proposal:** `transcript_stats.py --errors`,
  one row per failed call, the worker's ones included: the call, its code,
  its whole message, whether the same call followed. It would replace the
  first two scripts; the dialogue as text is a separate candidate, not
  proposed until a second review needs it.
- **The replay's differences whole** (slice 11's tasks 13 to 18, 0.79.0,
  2026-12-21; moved at its close). `replay_versions.py` cuts a changed
  value at about 80 characters, in `--json` too: route-2's backup note
  changed at 0.79.0 and its whole value had to be reasoned out from the
  other differences. A `--full` (or the values whole in `--json`) would
  replace it. Needed once.
- **A plan draft from a saved plan** (the same build). An offline re-save
  of a recorded run's plan, as slice 11's last *Done when* check did, needs
  the saved plan less the fields `save-plan` fills (`PLAN_TOOL_FIELDS`),
  written by hand each time. Needed once there, and at each offline check
  of a report after a change to the plan's shape.
- **An old run's reports in two places** (slice 11, 0.78.0, seen and not
  built). A run from before 0.78.0 that gets a new report numbers it from
  1 in `report/` while its old ones stay at the top (report-v9 at the top,
  then `report/report-v1.md`). Only a replay or review on an old run's
  copy meets it; a live run is written by one version.

## What it deliberately leaves out

- Behaviour: any change a replay shows is a fault of the slice, but a
  stored shape this slice changes on purpose (the hours' model, § *Moved
  from slice 11*), named with `--expect`.
- The skill, the procedure and the workers' contract.

## Not decided

Its scope beyond the standing work, its tasks and order, and its *Done
when*, beyond the consolidation's own (PLAN.md § Planning the next slice):
the load re-measured, each growth named, the suite and the offline replays
passing as before.
