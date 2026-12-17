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
the tools 10b builds (slice-10b.md § *Scope triage*):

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
- **The two costs, if slice 10b does not design them** (owner, 2026-12-17:
  «both are things to track and improve, lets work on their design later.
  If not here then 12a will take something. Waiting for tests is sometimes
  annoying for me. Also manifest is embarrassing on design level, even if
  has no serious impact»): the run manifest's file list rebuilt at every
  write, and `propose-stages`' day-split search. Their full text, figures
  and options are in slice-10b.md § *Left in scope, decided at design*; they
  are copied here whole if 10b closes without them.

## Tool candidates

- **A rewrite's coverage check** (owner, 2026-12-17; seen in slice 10b's
  rewrite by batch, the same day). A plan file or register rewritten in a
  new structure must keep every detail ("store discussions in full"). In
  10b's rewrite a scratch script compared the committed text with the new
  one for every `«…»` quote, code span and number: its first pass found
  four details lost (an owner quote with its context, a field example, a
  sample's version, a scope note), restored before the rewrite was
  reported. Needed once so far; it would replace reading the two versions
  side by side. Proposed, not built: a script under `scripts/repo/` taking a
  file and a git ref, printing what of the old text the new one lacks. Its
  first use would be this slice's register triage.

## What it deliberately leaves out

- Behaviour: any change a replay shows is a fault of the slice, but the
  stop shape's expected differences (§ *Moved from slice 10b*).
- The skill, the procedure and the workers' contract.

## Not decided

Its scope beyond the standing work, its tasks and order, and its *Done
when*, beyond the consolidation's own (PLAN.md § Planning the next slice):
the load re-measured, each growth named, the suite and the offline replays
passing as before.
