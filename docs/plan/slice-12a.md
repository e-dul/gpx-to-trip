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

- **The stop lifecycle collapsed into one shape** (10b's batch 2 design,
  *Decisions* 1; owner: «maybe 12a? with updated content?»). Slice 10b moves
  the five stop classes (`StopPosition`, `StopMatch`, `DecidedStop`,
  `StopAddition`, `StopPlan`) into the layers and leaves the shape: a day's
  stops are stored with working keys `PlannedStop` lacks (`rule`, `prefer`,
  `after_h`), and `StopAddition` is stored as `stop_additions` in stage and
  plan documents with `minutes` where `PlannedStop` has `duration_min` (the
  three multi-day runs of 12-12, 12-14 and 12-15). One shape changes stored
  documents, so this slice's "changes no product behaviour" gains it as its
  named exception: the rider sees nothing new, the documents' shape
  changes, and the replays run with the differences expected
  (`replay_versions.py --expect`). Its source: docs/plan/engineering.md
  § *Stop and place models — the outlook*, item 1. Slice 11's place
  reference (`PlaceRef`, `PlaceOnRoute`) is the same kind of change; this
  slice's design reads whether 11 made it.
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

## Tool candidates

- **A rewrite's coverage check: built in slice 10b** (owner, 2026-12-17,
  its batch 4's *Decisions* 1): `scripts/repo/rewrite_coverage.py <file>
  [--ref <commit>] [--dropped <json>]` prints the quotes, code spans,
  numbers and ids of a file's old text its rewrite lacks. Used on 10b's
  specification rewrite, where it found only build records and place names
  dropped, as intended. This slice's register triage uses it.

## What it deliberately leaves out

- Behaviour: any change a replay shows is a fault of the slice, but the
  stop shape's expected differences (§ *Moved from slice 10b*).
- The skill, the procedure and the workers' contract.

## Not decided

Its scope beyond the standing work, its tasks and order, and its *Done
when*, beyond the consolidation's own (PLAN.md § Planning the next slice):
the load re-measured, each growth named, the suite and the offline replays
passing as before.
