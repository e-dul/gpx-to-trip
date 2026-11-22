# Slice 9a — V1 refocused: the finish line restated, multi-day decided, the scope set by topic

**Status: triaged and applied (owner, 2026-11-22).** The scope it set is
PLAN.md § V1 scope. The file stays while other slices cite it, and is then
closed into docs/plan/history.md.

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
planned more than one day. Whether V1 keeps that bar was the largest scope
question left, and this slice decided it: it does, in a basic form.

The planning load is the second cost: docs/plan/engineering.md is 712 lines
(1,966 on 2026-11-16, before 8c's triage), docs/specification/ and the
procedure directory 6,179 with the skill (2026-11-21), and a slice file is
read whole before work starts.

## The finish line, as PLAN.md states it

First read 2026-11-16; corrected 2026-11-21 against the code and 2026-11-22
by the triage.

| V1 acceptance item | State | Where the rest is |
| --- | --- | --- |
| One GPX and explicit preferences produce a saved itinerary | single-day only | slice 10 |
| A coordinator delegates to at least two research workers | built (slice 6, D-36); ticked 2026-11-22 | — |
| Route and schedule calculations use deterministic tools | built; box unticked | slice 8e's closing run |
| Daily start times and overnight areas appear in the result | start times built. An area is proposed: `stages.overnight_areas` groups overnight candidates into a km span and each variant day carries an `OvernightArea` the agent names (`assemble`); never run past one day | slice 10 (R-04) |
| Material researched claims retain source references | built (D-37, D-41, D-64); box unticked | slice 8e's closing run |
| The report includes the notice and verification tasks | notice emitted; checklist written by the agent | slice 11 |
| One correction preserves a locked decision or exposes a conflict | built (D-72), run on a single day (slice 8, second run) | the vision's correction is multi-day: slice 10 |
| Incomplete research does not become fabricated certainty | rules built (D-04, D-29). A failed *search* is recorded in every run (`failed_research`; 8a: 6 of 8 sights searches); a failed *tool or service* call (Overpass refusing, a worker result refused) never exercised deliberately | milestone 5, slice 9 task 3a, with slice 8e's fixes |
| README and the demo reflect the working implementation | not started | slice 12, milestone 7 |

### Where the top-level documents disagreed, as settled

1. **Day count** (PLAN.md § Goal against docs/vision.md § Success): multi-day,
   basic and limited. The vision stands.
2. **The viewer** (milestone 6 against acceptance row 9): a simple one, subject
   to its initial design.
3. **§3.5's status in PLAN.md § Orientation**: corrected; the interface review
   is V2.
4. **"Show the changes"** (milestone 5 against acceptance row 7): the
   remaining conflict is V1, the version diff V2.
5. **The recording presumes multi-day** (slice 12): it holds.
6. **No example request is the vision's exchange**: topic 4.

## Tasks, as carried out

1. **Read the top layer against the finish line.** Done, above.
2. **Decide whether V1 is multi-day.** It is, in a basic form, usable but
   limited (topics 1–4, 14, 21). docs/vision.md is unchanged.
3. **Classify what is open.** Done by topic and not by item: V1 as PLAN.md
   § V1 scope states it, further improvements V2. An item leaves a slice's
   file when that slice is designed.
4. **The slice order.** Unchanged; not this triage's to decide.
5. **The scope rule.** PLAN.md § V1 scope. A planning rule, not a product one,
   so not a `D-` entry.
6. **The done items closed.** Acceptance row 2 is ticked; rows 3 and 5 wait
   for slice 8e's closing run.

## Topics remaining for V1, for the owner's triage (2026-11-22)

Read from PLAN.md, the slice files as they stood on 2026-11-22,
docs/plan/engineering.md and docs/specification/index.md §6. *Proposal* was
the agent's. *Owner's input*, with the answers below it, is the decision. This
is triage and not design: "basic is signal to not overcomplicate things and
get usable but limited version" (owner, 2026-11-22). A topic keeps its number
when it moves. The table replaced an item-level draft of 2026-11-21, whose
text is at 98c962e.

| # | Topic | Source | What is left | Proposal | Owner's input |
|---|---|---|---|---|---|
| | **A. Multi-day** | | | | |
| 1 | Variant and stops over days | slice 10; row 1 | MD-1, MD-2, MD-5; a driven 3-day run | V1 | V1 |
| 2 | Research over days | slice 10; A-17 | MD-3, MD-4; the cap is per day, its figures defined later | V1 | V1 |
| 3 | Overnight area | slice 10; R-04; row 4 | the area's name and source; MD-7, MD-8 | V1 for name and source, the rest later | V1 name and source, V2 the rest |
| 4 | Correction and locks | slice 10; milestone 5; row 7 | MD-6; the day-2 correction; an example request that is vision § Success's exchange, with the daily limit its correction refers to; changes shown between versions | V1 in a limited form; version diff later | V1 limited usable version with known issues, V2 more stability |
| 20 | Other multi-day notes | engineering.md § Multi-day | loop track; a position relative to a day; time near the overnight area | later | V2 as more stability |
| 21 | Multi-day test coverage | slice 10 § *To sync with slice 9* | one multi-day scenario, in slice 9 task 1's format | V1, one scenario in slice 10 | V1 basic coverage for multiday, V2 extensions |
| | **B. Trust in the result** | | | | |
| 5 | Stabilization | slice 8e | its tasks, T-1, T-4 and T-6 to T-8 among them | V1, runs next | V1 |
| 6 | Regression and benchmarks | slice 9 tasks 1–3a, 5–7; row 8 | workflow regression, run and worker benchmarks | V1, decided (owner, 2026-11-22) | V1 fundamental coverage, V2 more refined version |
| 7 | Other testing levels | slice 9 tasks 4, 8–10 and § *Open for the refinement* | a draft of each level; known answers; the labelled set; budget | drafts V1, decided (owner, 2026-11-22); their expansion and the labelled set later | prably same as 6 |
| 8 | Failed tool or research call | milestone 5; row 8 | slice 9 task 3a; slice 8e tasks 14–16 | V1; decide whether the offline three close it | V1 critical issues and already planned stuff(as separate point can be moved to V2), V2 review and assess |
| 9 | Research quality | slice 9b; engineering.md § Systematic candidate selection, § Services research, § Observability and reuse | 12 items and 11 run findings; year-less pages as verified (D-29); reuse across runs | later, except invented timestamps (X-07) and declined places still ranked (item 8) | V1 critical issues and already planned stuff(as separate point can be moved to V2), V2 review and assess |
| 22 | Findings outside slice 9 | slices 8e and 9c | none left in slice 9: T-1, T-4, T-6 to T-8 are slice 8e's, T-3 is answered by its task 4, T-2 and T-5 are slice 9c's | T-1, T-3, T-4 with 8e; T-2, T-5 later | V1 |
| | **C. What the rider gets** | | | | |
| 10 | Report from code | slice 11; row 6 | day table, source register, checklist; no internal paths | V1 | V1 |
| 11 | Report template and audit | slice 11; milestone 4 | wording, template, audit agent, prose checked against the plan, a stop's `notes` repeating its `placement` | later; amends milestone 4 | V2 |
| 12 | Discovery defaults | engineering.md § *What discovery fetches by default* | fewer default kinds, and the rider told | later | V1 simple decisions |
| 13 | Planning-rule questions | engineering.md § What a day's stop time may contain, § A settlement is a category; spec §6 | final hour, meals per day, cheap stop, stop budget, settlement membership, partly measured elevation | later | V1 slice 9c reviews it, most of remaining work V2 |
| | **D. Publication** | | | | |
| 14 | Recording | slice 12; milestone 6 | a multi-day run with a correction; a static example report | V1 | V1 |
| 15 | Map viewer | slice 12; milestone 6 | the static page | later; amends milestone 6 | V1 simple version, initial design is needed to take desicion, V2 for improved version |
| 16 | Documentation and publication check | milestone 7; row 9 | README (stale on stages), clean setup, secrets, licences | V1 | V1, should be everyday practice rather than big cleanup |
| | **E. Engineering** | | | | |
| 17 | Consolidation and refactor | slice 9c; engineering.md § Code structure | registers, closed files, stop and place models | after V1 | V1 |
| 18 | Run cost and interface | slice 9c C-1 to C-3, G-1, G-6; §3.5; engineering.md § The interface, § Runtime and integration | planner environment, schema examples, compact views, CLI review | later; measured on the multi-day run | V1 for stuff planned in 9c, rest in V2 |
| 23 | Small fixes paid by each run | engineering.md § Tooling gaps and the driven runs' findings; slice 9b item 7(c) | weekday, note phases, `--amend` comparison, overwritten drafts, tool-filled `kind`, shortest day shown, stops without minutes, readings rewritten on a correction, one quote per list field | a few, picked by the owner | V1 driving down costs, V2 remaining items |
| 19 | Acceptance bookkeeping | task 6 | tick rows 2, 3, 5 with a run; close register entries already built (research on an unadjusted stop, 0.24.0) | V1, no build | need more context |

### The owner's answers on the filled column (2026-11-22)

They add to the column and win where the two differ.

1. **Versions.** V1.1 is renamed V2, "for simplicity and reasonable sync with
   semver for package". docs/plan/future.md's former V2 is V3 by consequence.
2. **Row 4.** No detail at this level: what "known issues" may include is
   slice 10's.
3. **Rows 6 and 7.** V1 is whatever slice 9 delivers; further improvements
   are V2.
4. **The rule, for row 9 and every other.** "slice 9* and critical issues
   found until V1 closes is V1, further improvements are V2".
5. **Rows 18 and 23.** "9c should address largest costs", and "9c owns all
   3": the fixed session load, the number of calls, the workers' writing.
6. **9c's position** is not decided, and not by this triage.
7. **Row 19.** Acceptance row 2 is ticked. Rows 3 and 5 are to be ticked with
   slice 8e's closing run.

### Answers to slice 9's sync rows (2026-11-22)

Slice 9's own session clears the rows there.

- **Y-5:** rows 5, 6, 8 and 22 above now read as the slices stand. The
  classification's row 8 is gone with that draft.
- **Y-8:** row 21 cites slice 10.
- **Y-10:** the fundamental coverage is whatever slice 9 delivers (answer 3).
  T-2 and T-5 are V1 in slice 9c (row 22 and answer 4).

## What it deliberately leaves out

- **No code and no product behaviour.** A fix is built in the slice it lands
  in.
- **No new design.** A topic's design is its slice's.
- **No edit to another slice to apply the scope.** Each takes it from PLAN.md
  when designed.
- **No deletion of a finding's evidence.** A V2 item keeps its measurement
  where it is until it moves.

## Done when

A planning slice has no request-level outcome of its own (PLAN.md § Planning
the next slice asks for one or for this reason); it holds the slices after it
to one instead.

- Whether V1 is multi-day is recorded, and docs/vision.md § Success, milestone
  4's *Done when* and § V1 demonstration acceptance agree with it.
- Every topic has the owner's class, and PLAN.md states the scope.
- No other slice cites this file; it is then closed into docs/plan/history.md.

## Not decided

- **Whether the viewer is built**, until slice 12's initial design.
- **Slice 9c's position.**
- **The research cap's figures per day**, and whether a day may take what
  another left: "will be defined later" (owner, 2026-11-22), in slice 10. The
  cap is per day.
