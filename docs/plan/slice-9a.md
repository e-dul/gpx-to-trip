# Slice 9a — V1 refocused: the finish line restated, multi-day decided, everything else cut to after it

**Status: draft (2026-11-16), not started.** Runs after slice 9 and before
slice 10 (owner, 2026-11-16); PLAN.md § Slice order is to carry it. By then
8a, 8b, 8c and 9 have run, and what is left of the queue is 10, 11 and 12 plus
whatever those slices leave open.

## Why it is a slice

**The plan grows faster than V1 closes.** Each run's findings become the next
slice's register (PLAN.md § Planning the next slice), so every slice ends with
more open items than it started with: 8a alone carried about twenty-six on
2026-11-16. The open V1 acceptance items sit in slices 10, 11 and 12 and in
milestones 5 and 7, and none of the slices before 9a closes one directly.

docs/vision.md § The riskiest unknown sets the order: *"the thinnest
end-to-end run that exercises it comes before any widening of scope.
Deterministic breadth that does not advance it is not progress."* Its
§ Success is a **multi-day** exchange with a correction, and no run has
planned more than one day. Whether V1 keeps that bar is the largest scope
question left, and this slice decides it.

The planning load is the second cost: docs/plan/engineering.md is 1,966
lines, docs/specification.md 3,047, the procedure 1,140 (2026-11-16), and a
slice file is read whole before work starts.

## The finish line, as PLAN.md states it on 2026-11-16

A first reading, checked again in task 1 against what 8a–9 changed.

| V1 acceptance item | State | Where the rest is |
| --- | --- | --- |
| One GPX and explicit preferences produce a saved itinerary | single-day only | slice 10 |
| A coordinator delegates to at least two research workers | built (slice 6, D-36) | — |
| Route and schedule calculations use deterministic tools | built | — |
| Daily start times and overnight areas appear in the result | start times built; no tool proposes an area since D-61 | slice 10 (R-04) |
| Material researched claims retain source references | built (D-37, D-41, D-64) | — |
| The report includes the notice and verification tasks | notice emitted; checklist written by the agent | slice 11 |
| One correction preserves a locked decision or exposes a conflict | built (D-72), run on a single day (slice 8, second run) | the vision's correction is multi-day: slice 10 |
| Incomplete research does not become fabricated certainty | rules built (D-04, D-29); milestone 5's failed-call exercise not run | milestone 5 |
| README and the demo reflect the working implementation | not started | slice 12, milestone 7 |

Milestone 4's *Done when* is a complete multi-day plan; milestone 5's adds the
correction, a failed research call and "a small regression check"; PLAN.md
§ Explicitly deferred already names *"a large evaluation framework"*.

## Tasks, in order

1. **Read the top layer against the finish line.** docs/vision.md,
   PLAN.md § Goal, § V1 demonstration acceptance, milestones 4–7 and
   § Explicitly deferred, docs/specification/index.md §6, README.md. Correct the
   table above where the code or a run says otherwise, and record where two of
   those documents disagree on what V1 is. docs/executive-summary.md was
   deleted 2026-11-20 (docs/plan/history.md).
2. **Decide whether V1 is multi-day.** Two outcomes, each with what follows:
   - **Multi-day stays the bar.** Slice 10 is V1, and docs/vision.md
     § Success, milestone 4's *Done when* and the acceptance list stand.
     The research budget across days (§ *Not decided*) goes to slice 10
     with it.
   - **V1 is single-day.** Slice 10 moves to docs/plan/future.md as V1.1;
     docs/vision.md § Success, milestone 4's *Done when* and the acceptance
     items on overnight areas and the correction are rewritten to a single
     day, and R-04 is recorded as untested in V1. This changes the vision,
     so it is the owner's decision, recorded with its reason in the documents
     it changes.
   What it rests on: what 8b left of the settlement category, slice 10's file,
   and docs/plan/engineering.md § *Multi-day: what to settle before it is
   built*.
3. **One classification per open item.** Every open item in the slice files
   left after 9 and in docs/plan/engineering.md gets one of three, measured
   against the bar task 2 set:
   - **V1** — an acceptance item fails without it;
   - **V1, cheap** — not required, but a run on the V1 path pays for its
     absence every time, and it costs under a day;
   - **later** — everything else, moved to docs/plan/future.md as one line
     with the commit its full text is at, the way docs/plan/history.md cites a
     deleted slice.
4. **The slice order rewritten to the V1 path** in PLAN.md § Slice order, each
   remaining slice's *Done when* naming the acceptance item it closes. A slice
   left with no acceptance item is merged or moved to later.
5. **A scope rule until V1 closes**, in PLAN.md § Working approach: a new run
   finding enters a slice only if it blocks an acceptance item; otherwise it
   goes to docs/plan/future.md. A planning rule, not a product one, so not a
   `D-` entry.
6. **The done items closed.** PLAN.md milestone boxes that a run has already
   exercised are ticked with the run named; slice files emptied by task 3 are
   deleted into docs/plan/history.md.

## A first classification of what follows 9, for task 3 to confirm or overturn

Not decided, and written on 2026-11-16, before 8a–9 ran.

| Slice | If multi-day stays V1 | If V1 is single-day | Why |
| --- | --- | --- | --- |
| 10, multi-day and the overnight area | **V1** | **later** (V1.1) | three acceptance items and the vision's success exchange rest on it |
| 11, the report emitted by code | **V1**, cut to the checklist and the source register | same | the acceptance item names verification tasks; the rider-facing register and the template can follow |
| 12, viewer and recording | **V1** for the recording and the README; the viewer as a development aid open | same, recorded on a single-day run | the README/demo acceptance item |

## What discovery fetches by default (owner, 2026-11-20)

To classify under task 3, then build where task 4 places it. Measured on both
routes' runs (`20261118T172107Z-single-day`, `20261120T075846Z-single-day-alt`)
by matched tag, followed through the ranking, the briefs and the plan.

- **On demand, like water taps and toilets (D-84):** artwork (sculptures,
  murals, statues, dwarfs), wayside crosses and shrines, memorials. That is
  `places.MINOR_KINDS`: 160 and 151 places, every one cut by the ranking and
  none researched. The trigger is the request's
  `preferences.extra_categories` from the rider's words ("murals", "roadside
  shrines").
- **Still fetched, filtered:** water only where it has a name, without
  wastewater, basins, rivers, streams or canals (363 and 634 found, 92–96%
  unnamed, none researched; a rider asks for a lake by name, so all-water on
  demand would break "stop at the lake in Bielawa"). `historic=building` only
  with a name (107 on route 1, 87 unnamed).
- **Unchanged:** food, supplies, rest (bus stops and shelters carry the
  breaks), peaks, named attractions, settlements.
- **The rider is told what is not fetched.** Today they learn it only from
  the report's *Not searched* rows (D-84), after the plan. Discovery's
  response names the on-demand categories each with its description, from
  `places.CATEGORIES`, and §1's first summary says them in one line ("not
  searched unless you ask: water taps, toilets, artwork, roadside crosses
  and shrines, memorials"), so the list comes from the code and is never
  written into the procedure.
- **What it costs:** D-83's settlement counts stop counting the minor kinds,
  so a village holding only those reads emptier in the density windows.
- **The decision:** D-84 amended (the new on-demand kinds and the rider being
  told), D-83 for the counts. Discovery's queries, the pass and a response
  change: a minor version.

## What it deliberately leaves out

- **No code and no product behaviour.** Task 3 may name a fix; it is built in
  the slice the fix lands in.
- **No new design.** An item classified V1 keeps its existing design note; this
  slice decides only whether and when.
- **No deletion of a finding's evidence.** A later item keeps its measurement,
  by commit reference if not by text.

## Done when

A planning slice has no request-level outcome of its own (PLAN.md § Planning
the next slice asks for one or for this reason); it holds the slices after it
to one instead.

- Whether V1 is multi-day is recorded with its reason, and docs/vision.md
  § Success, milestone 4's *Done when* and § V1 demonstration acceptance agree
  with it.
- Every acceptance item names the slice or milestone that closes it, or is
  ticked with the run that showed it.
- Every slice in § Slice order names the acceptance item its *Done when*
  closes, and no slice lacks one.
- Every open item in the files task 3 read has one classification, and every
  **later** item is in docs/plan/future.md, by line and commit.
- `git diff --stat` on docs/plan/ shows more lines removed than added.

## Not decided

- **Whether the code-structure refactor is V1**, if 8c leaves any of it, given
  the owner's stated preference for a code base they can read.
- **Whether the viewer is built before the recording**, as a development aid
  (slice 12 § *Not decided*).
- **The research budget across the days of a trip** (owner, 2026-11-17; moved
  from slice 8a (docs/plan/history.md)). A-17's cap is one figure per run today, and its
  research plans spend it in turn: slice 8's runs gave the first plan 17 of
  40 retrievals and the second plan the 23 left. A research plan already
  covers one day (`ResearchPlan.day`), so the code can hold a plan per day; the
  open decision is whether the cap is per day or per trip, and how much a later
  day's plan may take from what an earlier day left. The other half of the
  owner's note, handling the topics so a budget buys more, is 8a's (the floor
  and cap per candidate). Under task 2: with slice 10 if multi-day stays V1,
  and with it to docs/plan/future.md if not. The design does not start here
  (§ *What it deliberately leaves out*).
