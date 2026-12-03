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
- V2 is not here: docs/plan/future.md § *V2 — Engineering notes*.

## Multi-day: what to settle before it is built

For the slice that plans multi-day; none blocks single-day planning. The loop
track, a position relative to a day and time near the overnight area are V2:
docs/plan/future.md § *Multi-day: not in the basic version*.

- [V1?] **A locked boundary** — *day 2 ends in Nowy Sacz* (example/request.full.json).
  §3.1 reads a locked line only as a stop, and a boundary is not one; and a town
  resolves since D-83 gave discovery a settlement, as a position. The
  owner's idea (2026-11-12): read it as a stop candidate of category
  `overnight` that stands for an *area*, and let `propose-stages` treat a
  resolved one as a fixed day end. Until this is settled the day end is not
  kept, and only a line read and left unresolved warns
  (`stage_constraint_unplaced`); docs/plan/slice-10.md MD-6 measures the rest.
  *V1?: expose the conflict in V1; honouring the day end is V2. It is open in
  PLAN.md § V1 scope (MD-6), and acceptance's correction row depends on it.*

## What discovery fetches by default [V1]

**V1, as simple decisions** (owner, 2026-11-20; triaged 2026-11-22, moved from
slice 9a, docs/plan/history.md). Slice 9b builds it (owner, 2026-11-22).
Measured on both routes' runs
(`20261118T172107Z-single-day`, `20261120T075846Z-single-day-alt`) by matched
tag, followed through the ranking, the briefs and the plan.

- **Kept only on demand:** artwork (sculptures, murals, statues, dwarfs),
  wayside crosses and shrines, memorials. That is `places.MINOR_KINDS`: 160
  and 151 places, every one cut by the ranking and none researched. The
  trigger is the request's `preferences.extra_categories` from the rider's
  words ("murals", "roadside shrines").
- **They are filtered after the fetch, not left out of the query** (checked
  2026-11-22). Attractions are fetched with `historic=*`, which returns
  crosses, shrines and memorials whatever else is asked; artwork alone has a
  query value of its own (32 and 72 of the two runs' minor places). One filter
  for all four also leaves the queries, and so recordings keyed by them, as
  they are; the name filters below change them (2026-12-03). Unlike taps and toilets (D-84) these kinds are then searched and
  set aside, so *not searched* would be untrue of them.
- **Still kept, filtered:** water only where it has a name, without
  wastewater, basins, rivers, streams or canals (363 and 634 found, 92–96%
  unnamed, none researched; a rider asks for a lake by name, so all-water on
  demand would break "stop at the lake in Bielawa"). `historic=building` only
  with a name (107 on route 1, 87 unnamed). **Both filters go into the
  query** (owner, 2026-12-03, slice 9b task 2's design): what is never
  researched is not transferred, and slice 9b's batch A changes every query
  and re-records once anyway. Measured 2026-12-03: `natural` within the
  radius 584 → 199 and 680 → 76 places, `attraction` 422 → 326 on route 1,
  at about the same query time.
- **Unchanged:** food, supplies, rest (bus stops and shelters carry the
  breaks), peaks, named attractions, settlements.
- **The rider is told what is left out.** Discovery's message names the
  categories not searched (D-84), without saying what they hold, and knows of
  no kind set aside. Its response is to name both, each with its description,
  from the code and never written into the procedure, and §1's first summary
  says them in one line ("left out unless you ask: water taps, toilets,
  artwork, roadside crosses and shrines, memorials").
- **A kind the rider asks for is not cut by the ranking** (owner,
  2026-12-03, slice 9b task 2's design). It is in the pass only because the
  request named it, so it ranks as any attraction; the pass keeps the kinds
  it set aside in a `set_aside` list, from which a later request restores
  them without a query.
- **What it costs:** D-83's settlement counts stop counting the minor kinds,
  so a village holding only those reads emptier in the density windows.
- **The decisions it needs:** D-84 amended (the kinds set aside, how a pass
  records them, and the rider being told), D-83 for the counts, D-78 for the
  ranking's minor-kind cut. The pass and
  a response change: a minor version.

## Observability and reuse

The run event log exists (D-06a) and is the evidence the items below need.
*Reuse a previous run's worker results* and the token profile are V2:
docs/plan/future.md § *Observability and reuse*.

### Tooling gaps the slice-3 runs exposed

Every ad-hoc script a planning run needs is a tool that should exist. Slice 3
was walked twice and needed four scripts plus a dozen one-line readers of the
run's own files; each is listed here with what it stood in for. The test for
whether one matters is not how awkward it was: **a figure that reaches the plan
or the report has to come from a tool, and a figure that only informs the
agent's judgement may come from a script but is never cited as evidence.** The
prominence ranking in the second run was the latter and is recorded as such.

- [ ] [V1] **Re-derive `places.json` from a run's recorded raw responses, offline.**
      This is how the per-bin counting fix was verified against the real
      407-element answer without a live query, and it needed a script that
      monkey-patched `fetch`. It is also the honest half of the caching
      question: replaying recorded evidence to re-test our own parsing is not
      the same as replaying it as current fact, and only the first is safe.
      Built by slice 9 task 2, and closed here when that is (Y-9, moved from
      slice 9, 2026-11-22).

### Tooling gaps run 2 of slice 7e exposed

`20261113T203317Z-single-day` needed 24 ad-hoc scripts, read back
2026-11-13 against the rule above. What is left of them is work the procedure
gives to code, done by the agent, whose figures reached the plan or the report.

#### Code-owned work the agent did by hand

- [ ] [V1] **`save-report` emits the register, the checklist and the day table.**
      §9 says code emits the register and the checklist "so none of them can
      be omitted or paraphrased away"; `save-report` leaves both as `TO WRITE`
      markers, and the run's were typed from `plan.sources` and
      `plan.verification_tasks`. The day's figures and stop arrivals were
      pulled by script and retyped, hours converted to "h min" by hand.
      Slice 11 builds it, and decides there what a register row, a checklist
      line and a figure's class are.

The judgement drafts — research plan, selection, adjustment — are the right
shape and need nothing. Clock reads and provenance greps are bookkeeping.

### What the closing run of slice 7e found

`runs/20261114T110140Z-single-day`, read 2026-11-14 (slice 7e (docs/plan/history.md)
task 21, run 3; slice 7a (docs/plan/history.md) and slice 7d (docs/plan/history.md) § *The closing
run's reading*). The defect it found was fixed in the run; these are what it
left.

- [ ] [V2?] **A line without minutes is not asked about before the first proposal.**
      A `meal` line takes the meal's length and any other 0 before the merge
      (D-90), so the fortress visit was asked after the first proposal and the
      stages were proposed twice. §1 asking a length for every named stop, or
      `resolve-stops` reporting a line with no minutes, puts the question
      before the first proposal.
      *V2?: it costs a proposal round, but slice 9c takes the largest costs
      and no row there holds it.*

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
      *V1: slice 9c G-5 and C-2, the number of calls.*

#### Low: friction

- [ ] [V1] Budget data point for A-17 and D-36: sights exhausted 12 of 12,
      services 5 of 5, and 23 of the 40-retrieval cap went unallocated.
      *V1: evidence for slice 10's cap per day (MD-4), its figures open.*

What worked: the rule meal gave way to the rider's meal cleanly (D-85's rule
now), and the versioning kept three requests, five stop-candidate revisions
and three plans traceable.

### Tooling gaps the 8a run exposed

`runs/20261118T073335Z-single-day-alt`, slice 8a's first run
(docs/plan/history.md), read 2026-11-18. These are the ad hoc scripts the
coordinator wrote that no item above covers. The ones already covered gained
evidence and stay where they are:

- [V1] `save-report`'s register, checklist and day table (§ *Code-owned work the
  agent did by hand*): both reports' registers and checklists were typed, and
  v2's prose was patched from v1's by script.
- [V1] The worker result's cost: slice 8c 2.4, measured by the run benchmark
  over recorded traces and the worker benchmark live (docs/development/testing/,
  § 4 *The run benchmark*, § 7 *The worker benchmark, live*).

- [ ] [V2?] **`save-request --amend` compares raw values.** It refused
      `default_start_time: "08:00"` against the stored `"08:00:00"`, and
      `resupply_every: {"km": 28}` against `{"km": 28.0, "minutes": null}`, as
      changes needing a quote. Compare the validated values instead.
      *V2?: it costs a refused call, seen once in the recorded runs, and no
      row of slice 9c holds it.*
Not a tool gap, recorded so it is not re-found: `find-places-along-route`
prints progress on stderr, and the run's one unreadable response was the
coordinator merging the two streams.

### Preprocess the run's large documents in the tools

Measured 2026-11-13 on runs 1 and 2 of slice 7e. The run's large documents are
where the planner did its own preprocessing: it opened a 254 KB stage document
or a 584 KB places pass, filtered it with an ad-hoc script, and read the
result. Each script is work redone every run and a reading that can differ
from one run to the next. The aim is for the tool that writes a document to
hand back the preprocessed view, so the planner reads what it needs and reads
it the same way every time. This section is what makes those documents
expensive, and which fixes are cheap. Run 2's `stages-v3.json` is the reference
stage document: 254 KB on disk, 148 KB compact, 131 KB of it six variants.

#### Cheap: a change in the writer, nothing downstream decides on it

- [ ] [V2?] **Flag a variant no rider would choose, in the response.** With no limit
      and no day count stated, run 2 got six variants over one to three days,
      three of them an overnight 1 km after the start or 650 m before the end,
      each 22–23 KB, each read and ruled out by hand in the selection. Since
      0.6.0 the `propose-stages` response carries each variant's
      `boundaries_km` and its compact `days`, so such a day is visible without
      opening the document (checked 2026-11-20). Left: a `shortest_day_km`
      beside `longest_day_km`, small; and whether such variants should be
      proposed at all — a minimum day, or only the natural day count when the
      request fixes none — a design question that stays one.
      *V2?: unless slice 10's split fix removes such variants anyway. With the
      vision's 3 days, 70 and 90 km, a synthetic 181 km route is offered
      variants with a 5 km and a 2 km day.*

### A settlement is a category, and may be the unit a decision is stated in

**Status: built in slice 8b** (closed 2026-11-18, docs/plan/history.md; D-83,
D-84). Kept here is the bound on its wording, because every slice that names
a place over an area answers to it. What it left out is docs/plan/future.md
§ *A settlement: what slice 8b left out*.

[V1] **Three mapped restaurants are three mapped restaurants** (D-83). What D-83
does not say is how far that sharpens: only as far as the mapped hours go,
*two of three mapped as open at 12:40, one unmapped*, and never further.
*V1: a bound already in force, which slices 10 and 11 answer to.*

## What a day's stop time may contain

What a day's stop time is for, and what may be counted inside it. D-38, D-39
and slice 8d's D-85–D-90 answer most of it; the notes below are what is
left in V1's reach, and a slice taking one reads the others first, those in
docs/plan/future.md included: § *What a day's stop time may contain* (the
final hour, meals) and § Engineering, not scheduled (the two-minute stop, the
buffer's shape, the routed detour).

### What slice 8d left out of stop placement

Slice 8d (docs/plan/history.md) built the rider's rhythm, one merge of marks
and the detour as time, and left these out. Each needs a run that shows it
matters before it is designed.

- [V1?] **The overnight area's detour** stays `0.2 × along + 2 × offset` (D-49).
  *V1?: the recheck only, in slice 10 (R-02); the formula is V2. Replayed on
  0.27.0, `validate-plan` finds no hard-limit fault in a day that
  `propose-stages` fails by this detour. `select-variant` refuses that
  variant, so §8 alone misses it, and no slice holds the fix.*

### Where the day's breaks fall [V1?]

Slice 8e decided the day promises totals (D-14): its breaks together meet the
effort budget, or the rider is told. That settled the time and not the
spacing, which stays positional (D-85): a stop of any length holds a mark
within A-18's window, and one placed before a mark is due resets the break
clock. Left out of that slice (owner, 2026-11-23); a gap check between breaks
is this note's question.

- **A short stop takes a break's place.** One stated stop at each half km of
  a flat 80 km day at 20 km/h removes a rule stop at 63 positions at 0 min
  and at 82 at 1–30 min, 39 of them by the reset alone. Every loss of time is
  warned now; the plan's spacing is the poor advice, a 1-min photo stop at
  the hour mark leaving no rest near it.
- **A mark just beyond the window does not fold** (X-28's second half). Run
  `20261121T192906Z`'s v1 settled the km 15.0 rest on Fort Ostróg at km 17.8,
  1.7 km before the rider's fortress stop, and held three of four stops in km
  17.8–22.8: «most stops are planned in first ~22km, this is not right».
- **Rejected for now**: a stop holding a mark only where its minutes cover it
  (against the owner's decision that Fort Ostróg at 10 holds an 18-minute
  break); a settle near a rider's stop folding into it (couples settle and
  merge, unswept); a minimum gap (a constant fitted to one run).
- **The method**: slice 9's input sweeps, the candidate relation stop spacing
  against the longest gap between stops, with the figures above as the first
  case.
- **Swept** (slice 9 task 4a, 2026-11-25, `scripts/testing/sweep.py --case spacing`):
  the figures above reproduce on 0.26.0, 0.27.0 and 0.32.4 alike (5-min
  rhythm: 63, 53, 10), so nothing since has moved them. The candidate relation
  in five forms, cases of 1,106 (158 positions × 7 lengths), the same on both
  versions:

  | Relation | Default | 5-min rhythm | 20-min meal |
  | --- | --- | --- | --- |
  | adding a stop never removes a rule stop | 555 | 381 | 555 |
  | … only by a fold into it, never by the reset alone | 234 | 60 | 234 |
  | … never lengthens the longest gap between stops | 534 | 360 | 534 |
  | … between rests | 708 | 708 | 708 |
  | … between rests, by more than A-18's window (5 km) | 428 | 358 | 428 |

  A rest is a rule rest or meal, or a rider's stop one folded into; the base
  day's longest gap between rests is 20 km. The strict forms count the reset's
  designed shift (a stop at km 0.5 moves every rest half a km); against
  A-18's window, the rule's own figure, three kinds of case are left:
  - the reset: a 1-min stop at km 15 leaves 40 km with no rest, one at km 5.5
    25.5 km (the photo stop above);
  - a fold beyond the meal: a 30-min stop at km 40.5 takes the meal mark and
    leaves 39.5 km;
  - a stated 0: at km 35, 45 km with no rest, warned (`stop_time_below_effort_floor`),
    since the time is lost too.

  Which form should hold, if any, is the question; the last is the one that
  separates the note's two faults from the reset's shift.

*V1?: the owner's call, now answerable from the sweep; no row of PLAN.md § V1
scope holds it.*

### A stop the model placed may shift with the model [V1?]

The owner's proposal (2026-11-23), to analyse as a simpler rule: **a stop the
model placed may move, change or go when the model is re-run, with no
warning, unless the rider locked it or its origin is no longer the model's.**
Slice 8e's task 11 was built instead on what the rider last saw (D-89): a
place the saved plan held is asked about where no break reaches it any more,
and named with the break's options where one does.

What the rule would change, read against that build:

- `planned_place_reapplicable` and `planned_place_out_of_reach` become lines
  of `planned_day_changed`, told and no warning: a rule break's place came
  from the model, by the placement step or the agent's settle. The two codes
  and the options in their message go.
- Only the rider's own stops are asked about: a request line, a locked one
  among them (a lock on a stop line is read as that line), keeps
  `planned_stop_minutes_changed`. A line with no figure, its minutes the
  model's (`effort`), is told.
- A place the rider picks for a break is kept only as their line or a lock;
  an agent's settle stays the model's. §6 and §10 say so.
- Run 2's v6 against plan v1 would ask about Dino alone, and tell Shelter, the
  bus stop and Dwór w Siedlcu.

What to analyse first: whether a rider who saw a place in a plan, and said
nothing, owns it (X-16 is that run: three settled places went unannounced);
whether every rule that asks today reads an origin, so the asks follow from
one field; and the same rule for task 10's lock and task 13's quotes.

*V1?: one rule by origin, two codes fewer, and group 2's "placement is the
model's" carried through; the owner's call after analysis.*

## Code structure

### Stop and place models — the outlook [V1]

Counted 2026-11-12. **Twelve stop classes and six that identify a place**, each
added by the slice that needed it:

| Layer | Classes |
|---|---|
| `models`, on the wire | `PlannedStop`, `StopAlternative`, and its components `StopSearch`, `StopWeight`, `StopHours`, `StopPlacement`, `StopSpan` |
| `stop_marks`, `stop_plan`, `day_load`, `stop_match`, `stop_decided` and `stops`, internal | `StopPlan` (its stops are bare `dict`s), `StopAddition`, `StopPosition`, `StopMatch`, `DecidedStop` |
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

**The outlook, in the order it can land:**

1. **The stop lifecycle collapses: slice 9c item 7.** `StopPlan`,
   `StopAddition`, `StopPosition`, `StopMatch` and `DecidedStop` are live
   internals of `stop_plan`, `day_load`, `day_stops` and the placement step (D-40). On the
   wire it is done: a `StopCandidate` on the request side, a `PlannedStop` on
   the plan side, joined by `candidate_id`.
2. **One place reference: slice 9c item 7, as a change of its own**, now every
   consumer exists: a `PlaceRef` (`osm_type`, `osm_id`, `category`) and a resolved
   `PlaceOnRoute` (label, `at_km`, `offset_m`, always filled by code from the
   pass), carried by `Candidate`, `ResearchCandidate`, `MergedCandidate`,
   `StopCandidate`'s place outcome and `PlannedStop`'s join fields. It removes
   C3.
3. **Until then, a new place-carrying model uses `Place`'s field names**, so
   the extraction is a move and not a rename. `StopCandidate` is the first.

### Logic review under regression tests: keeping solutions simple [V1?]

To revisit (owner, 2026-11-22): the logic is likely convoluted in more places,
and "the problem is wider and requires logic review to apply proper fixes and
regression tests to assess real impact in controlled way". A review of every
batch by the owner does not scale. How it is done, below, is a proposal:
nothing in it is decided or built.

*V1?: the chain of a stop's minutes only, whose method slice 8e § To decide
already uses; the other chains are V2. Added after the scope triage, and no
row holds it.*

**The case it comes from** (0.25.0 to 0.26.0, D-09). Missing elevation was a
null at the source, and each reader grew a case for it: a verdict, four
labels, an outcome, a refusal to stage. The logic was specified, tested and
reached by the commands, and wrong: 3 unmeasured km of 65 took 71 min off a
day and passed a hard limit. The fix proposed first added exceptions; the
owner's made the profile flat at the source, about 100 lines fewer. Finding
it took a question about the rule. No test, count or reading of a diff did.

**1. A baseline that can show a change**, before any logic changes.

- *Inputs.* Recorded runs cannot show a fault their inputs lack: none of
  their 27 route tables has a gap, and their proposals were identical across
  that fix. The scenarios need generated variants (slice 9 task 3's note).
- *Invariants*, which need no expected output: the recheck's day is the
  proposal's, the last arrival is the riding's end, arrivals follow the rows,
  the profile's total is the route's. On 2026-11-22 random days showed an
  arrival fault in about 1,100 of 3,000 cases where the recorded runs showed
  one, and the first two name two more of that day's faults.
- *Differences* from the baseline, by figure and verdict. A baseline is what
  the code does and not what is right, so a difference is reviewed.

**2. The review, by a value's chain and with no code changed**: from where the
value arises through every reader, across modules and decisions (elevation
crossed five modules and seven of the 101 decisions). For each chain: the rule
in one sentence, every case in the code, the input that reaches it, and keep,
delete, move to the source, or wrong. The owner reviews that table. Chains to
start from: a day's time and arrivals (computed in three places, three faults
on 2026-11-22 and the overnight detour still open), a stop's minutes and their
origin, limits and verdicts, absent and failed data, the request's provenance.

**3. Fixes, one rule at a time.** The expected differences are written before
the change; the replay then gives the real ones, and one not expected stops
it. The decision is amended with the code. What a planner does with the change
is not shown by this and stays slice 9's L2.

**4. Guards afterwards**, so it does not grow back: a new case has a test
reaching it through the commands; a test fails when the count of cases rises
unannounced; a task's design lists the cases it adds and removes. They do not
find wrong logic. An AST scan on 2026-11-22 counted, at 0.26.0, 727 comparisons
with `None`, 261 optional fields and 227 codes, 142 of them never seen in 39
runs and not named in the skill or procedure: a list to read in step 2, not to
delete from.

**What it rests on.** Slice 9's tasks 1–3: the replay, the properties, the
differences and the variants. The invariants above are candidates for its
properties.

**A first instance, not fixed.** `save-plan` takes a draft that lists its own
days, against D-61's one chain: it saves `ok` with no buffer and no ascent
(reproduced 2026-11-22), and none of the 31 recorded plans took that path.
Which cases go with it (the missing-buffer verdict of D-74, the
undefined-ascent warning of D-09, `validate-plan`'s three speed flags) is for
the review: validating a file no command saved reaches some of them too.

**The next sweeps** (from slice 9's sweep method, 2026-11-22; the tool is
testing § 4, *A sweep over a rule's inputs*). Rules whose inputs interact,
each a case for `scripts/testing/sweep.py` when its rule is next designed:
start time against opening hours; speed against a settle's window; a total
against each limit; a failed category against the verdict. Stop spacing, the
first named, is built as the `spacing` case and accepts no relation yet
(§ *Where the day's breaks fall*).
