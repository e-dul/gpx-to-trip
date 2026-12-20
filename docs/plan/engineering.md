# Engineering improvements

Design notes for work not yet begun, each waiting for the slice that needs it.
Reference material, not a reading list. PLAN.md § Where the rest of the plan
lives says when this file is read.

A note here is deleted once the work is built and the reasoning has become a
`D-` entry (docs/specification/index.md §9 lists them). Restating it afterwards is the
duplication docs/vision.md forbids.

Prioritise these when they solve problems encountered during real runs,
rather than building them all in advance.

**Categories** (proposed 2026-11-22), read from PLAN.md § V1 scope and slice
9a's triage (docs/plan/history.md). A tag on a heading covers what is under
it.

- **[V1]**: a row of the scope holds it.
- **[V1?]**, **[V2?]**: the owner's call, the tag being the recommendation and
  its reason the topic's last line or the line under its heading.
- V2 is not here: docs/plan/future/v2.md § Engineering; V3 and later the other files of docs/plan/future/.

## Observability and reuse

The run event log exists (D-06a) and is the evidence the items below need.
*Reuse a previous run's worker results* is V2:
docs/plan/future/v2.md § *Reusing a previous run's worker results*; the token profile is V3: docs/plan/future/v3.md § *What can leave the planner's context mid-run* (*Profile where a run's tokens go*).

### Which ad-hoc scripts matter
Open, checked 2026-12-18: a rule only this note states; no line of the procedure,
the skill or the specification index carries the test. Assigned 2026-12-18: slice 11a
(docs/plan/slice-11a.md § *From slice 11's sync*), to become a `D-` entry or a
procedure line, after which this note is deleted.

Every ad-hoc script a planning run needs is a tool that should exist. The test
for whether one matters is not how awkward it was: **a figure that reaches the
plan or the report has to come from a tool, and a figure that only informs the
agent's judgement may come from a script but is never cited as evidence.** The
prominence ranking in slice 3's second run was the latter and is recorded as
such. Of slice 7e's second run's scripts, the judgement drafts (research plan,
selection, adjustment) are the right shape and need nothing; clock reads and
provenance greps are bookkeeping.

### What the Bardo–Świdnica rider run found
`runs/20261114T144756Z-single-day`, a /plan-trip run driven by the owner as
rider, closed complete on plan v3 after two corrections (request v1 → v3),
read 2026-11-14. The run is untracked; the figures below are the evidence
until each item lands. Grouped by impact as first read, neither triaged nor
designed: an item is a finding, and where it may land is a proposal.

#### High: changed the plan or cost the rider a round

- [ ] [V1] **A correction rewrites `readings.json` in full.** Per round the
      readings were retyped, lines the correction did not touch included;
      nothing carries a reading forward between request versions. Re-reading
      after a correction is partly intended — a reading is the agent's
      interpretation of one request version — so what is open is carrying an
      unchanged line's reading, not skipping the re-read. The rest of what
      this run re-entered by hand has a home: stop decisions are kept by
      `resolve-stops` (D-55, `stop_decision_not_carried`); break adjustments
      keyed by number are answered by `break_id` and D-89's
      `settle_not_carried`; the request patched from the previous record is
      `save-request --amend` (D-42, amended 2026-11-17).
      Still so on 2026-12-18: the skill has the agent write `readings.json`
      whole for each request version.
      *V1: slice 11a (docs/plan/slice-11a.md § *From slice 11's sync*); slice 9c's
      G-5 and C-2, the number of calls, closed without it.*

What worked: the rule meal gave way to the rider's meal cleanly (D-85's rule
now), and the versioning kept three requests, five stop-candidate revisions
and three plans traceable.

### A settlement is a category, and may be the unit a decision is stated in

**Status: built in slice 8b** (closed 2026-11-18, docs/plan/history.md; D-83,
D-84), the bound on its wording now in D-83. What it left out is
docs/plan/future/v2.md § *A settlement: what slice 8b left out*.

## Code structure

### Stop and place models — the outlook

Counted 2026-11-12. **Twelve stop classes and six that identify a place**, each
added by the slice that needed it:

| Layer | Classes |
|---|---|
| `models`, on the wire | `PlannedStop`, `StopAlternative`, and its components `StopSearch`, `StopWeight`, `StopHours`, `StopPlacement`, `StopSpan` |
| `stops.marks`, `stops.plan`, `day.load`, `stops.match`, `stops.decided` and `stops`, internal | `StopPlan` (its stops are bare `dict`s), `StopAddition`, `StopPosition`, `StopMatch`, `DecidedStop` |
| place identity | `Place`, `Candidate`, `CandidateFinding`, `MergedCandidate`, `ResearchCandidate`, `NearestCandidate` |

Slice 7e (docs/plan/history.md) task 3 added `StopReading`, `StopCandidate`, its
three outcomes and the alternative it considered.

**What is not the problem.** `StopSearch`, `StopWeight`, `StopHours`,
`StopPlacement` and `StopSpan` are components of a `PlannedStop`; composition
is the right shape.

**What is.** Two tangles:

- **One fact, six shapes.** The OSM reference is required in some place
  classes, optional in others, absent from `NearestCandidate`; a position is
  filled by code in some and accepted from the caller in others
  (the slice-7a map (docs/plan/history.md) C3).
- **One stop's lifecycle, stage by stage, in parallel types.** A rule-derived
  `dict`, then `StopPosition` / `StopMatch`, then `DecidedStop`, then
  `PlannedStop` or `StopAddition` — a dataclass and a pydantic model for the
  same stage beside each other.

**The outlook, with where each part stands** (checked 2026-12-18):

1. **The stop lifecycle collapses into one shape: slice 11** (moved from
   slice 12a with item 2, owner, 2026-12-19). Slice 10b moved
   the five internal classes (`StopPlan`, `StopAddition`, `StopPosition`,
   `StopMatch`, `DecidedStop`) into `types/stops.py` and left the shape: they
   are still dataclasses beside `PlannedStop`, the working `dict` carries keys
   `PlannedStop` lacks, and `StopAddition` is stored as `stop_additions` with
   `minutes` where `PlannedStop` has `duration_min`. One shape changes stored
   documents, so slice 11 builds it with the place reference as one schema
   change (docs/plan/slice-11.md § *Tasks*, task 1). On the wire it is done: a `StopCandidate` on the
   request side, a `PlannedStop` on the plan side, joined by `candidate_id`.
2. **One place reference: slice 11.** A `PlaceRef` (`osm_type`, `osm_id`,
   `category`) and a resolved `PlaceOnRoute` (label, `at_km`, `offset_m`,
   always filled by code from the pass), carried by `Candidate`,
   `ResearchCandidate`, `MergedCandidate`, `StopCandidate`'s place outcome and
   `PlannedStop`'s join fields. Neither class exists yet. It renames fields on
   the wire, a schema change and a minor version, so slice 10b left it to the
   slice whose report reads places across documents. It removes C3.
3. **Until then, a new place-carrying model uses `Place`'s field names**, so
   the extraction is a move and not a rename. Kept as a rule; `StopCandidate`
   was the first.
