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
- V2 is not here: docs/plan/future/v2.md; V3 and later the other files of docs/plan/future/.

## Observability and reuse

The run event log exists (D-06a) and is the evidence the items below need.
*Reuse a previous run's worker results* is V3:
docs/plan/future/v3.md § *Reusing a previous run's worker results*; the token profile is V3 too: docs/plan/future/v3.md § *What can leave the planner's context mid-run* (*Profile where a run's tokens go*).
