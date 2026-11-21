# Slice 9c — the third consolidation: the registers triaged again, the load re-measured, closed slices removed

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-20) so the commitment survives the session that made it. It is the
consolidation slice the cadence in PLAN.md § Planning the next slice calls for
after slice 8c; its place in the sequence is PLAN.md § Slice order's. Like 8c,
it changes no product behaviour.

## Why it is a slice

Every slice ends with more open items than it started with (docs/plan/slice-9a.md
§ Why it is a slice), and each run's findings land in the registers whether or
not a slice takes them. Slice 8c triaged docs/plan/engineering.md from 2,052
to 873 lines and moved what no slice before V1 needs to docs/plan/future.md
(597 lines, 2026-11-20). Slices 9, 9a and 9b will add their own findings; 9a
classifies every open item as V1 or later, and that classification is only
useful if the registers are then rearranged to follow it. Without a slice that
does it, the planning load grows back as it did between 7g and 8c, when the
skill and the procedure went from 96.5 KB to 122 KB.

## What it would hold

1. **The triage, by 8c's method.** The owner marks each item of a register
   `[DONE?]`, `[FUTURE]` or `[DROP]`, or names the slice it goes to; the agent
   checks each `[DONE?]` against the code and records what it found ("open,
   checked <date>: …" where it is not done), moves each item to where the
   mark says, and rewrites every citation of a moved section in the same
   change. Registers, in this order:
   - docs/plan/engineering.md — what slices 9, 9a and 9b added, and what 8c
     kept with "checked 2026-11-20".
   - docs/plan/future.md — against 9a's classification: an item 9a made V1
     leaves for the slice that builds it; § Engineering, not scheduled is
     re-read for what a run since has asked for.
   - docs/trip-planning/lessons.md — each lesson still `Open`, and each that
     has landed where it said it must.
   - docs/specification/index.md §6 open questions, and the `D-` entries amended so
     often that the entry no longer reads as one decision.
   - PLAN.md's milestone checklists, as 8c 1.2 did.
2. **The triage method written down once.** 8c ran it by hand across one
   session. Before 9c repeats it, docs/documentation.md § How a document stays
   current states the marks, what the agent verifies for each, and that a move
   rewrites its citations, so a third consolidation cites it rather than
   re-deriving it.
3. **Closed slice files removed.** 8c, 9, 9a and 9b, and any other slice
   closed by then, emptied by docs/documentation.md's rule and deleted, each
   leaving its line in docs/plan/history.md. A finding a closed slice's file
   still holds goes to a register first.
4. **The load re-measured, against 8c's figures.** By the same method (bytes,
   tokens as bytes ÷ 4) and with 8c's run statistics tool where 8c built it:
   the documents a development session loads, the coordinator's fixed load,
   a worker's fixed load, and the run data per layer on one run of each
   route. Whatever grew past 8c's closing figure is either trimmed here or
   named with the reason it grew. `tests/repo/test_doc_budget.py`'s warnings
   are read and each is cleared or its budget changed with a reason.
5. **What a response repeats** (8c 2.1's measurement, 2026-11-20, package
   0.18.0). Every response that reads the discovery pass carries
   `places_read.parameters` (365 B: endpoint, query budget, bin size,
   categories) where its path and version would do. Paths are absolute
   (120–130 B each, 260–670 B a response) where run-relative would do.
   `propose-stages` returns the trip's `pacing` (1.5 KB), which is fixed after
   §1 and is in the document. About 2–3 KB a call. A response's shape
   changes: a minor version.
6. **What 8c named as left**, and what its § Order of the work deferred to a
   later consolidation.
7. **The second round of structure work: the stop and place outlook**
   (docs/plan/engineering.md § *Stop and place models — the outlook*;
   separated from 8c 3.1's `models` split, owner 2026-11-21). Two pieces, each
   its own change:
   - **The stop lifecycle collapses.** `StopPosition`, `StopMatch` and
     `DecidedStop` are the internals of `stops.place_day_stops` (D-40), and
     `StopPlan` and `StopAddition` are used by `schedule` and `stages`; all
     five are dataclasses outside `models`, live, checked 2026-11-21. A
     refactor of placement, so a run is replayed on it.
   - **One place reference** (`PlaceRef`, `PlaceOnRoute`) across the place
     classes and `PlannedStop`'s join fields. It renames fields on the wire:
     a schema change and a minor version.

## What it deliberately leaves out

- New tools, checks or planning rules: a finding that needs code goes to the
  slice that builds it. The exception is 8c's kind of refactor, and only
  where 8c named it as left.
- Re-deciding what 9a classified. 9c follows 9a's classification and records
  where an item no longer fits it; overturning it is 9a's or the owner's.

## Not decided

- **Its position.** After 9b and before 10 is the cadence's reading (9, 9b
  after 8c); after 10 is the other, if 9a's rewrite of the order puts 10
  straight after 9b. 9a's rewrite of PLAN.md § Slice order decides it.

Its *Done when* takes the consolidation's form in PLAN.md § Planning the
next slice, measured against 8c's closing figures.
