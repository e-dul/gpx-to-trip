# Slice 7b — the data behind a stop's position, read where the decision is made

**Status: proposed 2026-11-06 by the project's owner; split 2026-11-09 and the
reporting half moved.** Named here so the commitment survives the session that
made it, the way docs/plan/slice-8a.md and docs/plan/slice-9.md were. PLAN.md
§ Slice order carries the sequence, and the letter is identity rather than
sequence.

**The split.** The procedure's 1.2v revision makes §4 propose a variant that is
area-based throughout, resting on the density figure for a whole trip rather
than for one stop — so **the fused view is an input to `propose-stages`, not an
addition after it**, and the reporting half is slice 7e (docs/plan/history.md) task 14.
What stays here is the question that half cannot answer: whether the view is
*scored* at the moment a position is decided, and on what. A scoring version
introduces a fitted constant, which § *Why 7b and not 8a or a later letter*
below already sends to docs/plan/slice-8.md.

The design note is **docs/plan/engineering.md § `suggest-stops` — the fused view
exists and the placement step does not read it**, and is not restated here:
that would be the duplication docs/vision.md forbids. This file holds why it is
a slice, why it is this one and not 8a or 8c, and what has to be true before it
starts.

## What it is for

**Where a stop goes is decided without reference to what is at the kilometre it
lands on, and the data that would say has been in every run since slice 4.**
`places/route-bins-<track>.json` carries, per kilometre, `ascent_m`,
`descent_m`, the elevation range, per-category candidate `counts` and
`riding_min`. The join is D-23, taken because "the reading a day is made from
is terrain and density together". `evaluate-day` places positions from
distance, ascent and two speed parameters; `propose-areas` reads one category's counts and none of the
terrain; nothing reads the join. The measurement is in the design note: this
route's 2.0 h meal mark moves from a two-kilometre descent holding 6 food
candidates to a four-kilometre stretch holding none, purely because the rider
stated his own average speed.

Three of pass 1's findings are that one absence seen from three sides — the
kind weight, the movable break, and the speed assumption relocating every
mark — and pass 1 says so itself.

## Why it is a slice and not a feature inside another

It adds one capability across every step it touches — §3 writes the bins, §6
reads them, §9 reports what the reading changed — and it ends in a closed run
whose plan a reader can compare against pass 1's and pass 2's over the same
track. That is the slice test in PLAN.md § Working approach.

## Why 7b and not 8a or a later letter

- **Not inside docs/plan/slice-8a.md.** That slice's unit is the *cheap stop* —
  an additional two-minute offer that costs the schedule nothing. This one is
  about the position of the stops the day already has, which touches the budget
  and the arithmetic D-31 and D-40 own. Different fault class, and 8a's own
  prerequisite is the research funnel, which this needs none of.
- **Not after docs/plan/slice-8.md.** That slice exists to find out which
  constants are properties of Bardo–Świdnica. A *reporting* version of this
  tool introduces no fitted constant at all — it emits the columns the bins
  already hold, which is also what D-23's first rule requires of the table — so it is not waiting on a second route. A *scoring* version
  is, and the design note keeps the two apart for that reason. If the slice
  turns out to need a weight, the weight is handed to slice 8 rather than
  fitted here.
- **No longer after slice 7a (docs/plan/history.md)** (2026-11-09). Both reasons are
  gone: 7a's division question is deferred with its task 3, and its task 5 now
  measures what planning mode loads rather than cutting it — the cut follows
  slice 7e (docs/plan/history.md), which this slice already runs after. The skill entry
  for this tool is written with 7e's mapping, not against a pending cut.

## What has to be true before it starts

All three preconditions are now owned elsewhere, which is the other half of the
2026-11-09 split: this slice waits on them rather than scoping them.

- ~~**slice 7a (docs/plan/history.md) has recorded the division**~~ between a judgement a
  tool may hold and one the agent keeps. **Lifted 2026-11-09**: that was 7a
  task 3 and the task is deferred, so this slice draws the line for its own
  tool — it holds the *data* behind a judgement and leaves the judgement where
  procedure §6 puts it, which is the division this tool would have been checked
  against. docs/plan/engineering.md § *The decision register, and why it is not
  a document* is where the general question waits.
- **The artifact-naming fault is fixed.** `propose-areas` overwrites its
  artifact per call (pass 2 (docs/plan/history.md) § *Smaller things*), and a tool whose
  value is being run at several settings must not inherit that.
  **slice 7d (docs/plan/history.md) task 2 fixes it, through the mechanism its
  § The one design constraint states**, so this slice no longer has to choose
  between fixing both and naming only its own.
- **The multi-day question is answered by `propose-stages`.** The bins are
  route-wide and cumulative from the route start with no day boundary; a day's
  marks are day-relative. A variant now states the boundaries
  (slice 7e (docs/plan/history.md) task 8), so the earlier sentence — *"a first version
  takes a span and `propose-stages` stays out of this slice"* — is struck:
  the span comes from a variant, and the reporting view is read by that slice
  before this one scores anything.

## Deliberately not in this slice

- Moving a stop. D-31 stands: the rule does not move a break to reach a place,
  and the agent may with the reason recorded.
- A kind component in `candidate_weight`. It is a separate fix to a separate
  finding and belongs with the placement weights.
- `rank-candidates`. The candidate selection rule stays open
  (docs/plan/engineering.md § *Systematic candidate selection*); this slice
  reads counts, not a ranking.
- Any new query. Everything it reads is already written by §2 and §3.

## Done-conditions, as things observable in a closed run

To be settled when the slice starts, in this shape: a run over
`example/single-day.gpx` at the rider's 20 km/h whose notes show the tool
reporting the km 24–28 food desert against the km 22–24 cluster, the agent's
recorded decision about it, and a plan a reader can set beside pass 1's. And
the same reading produced at two parameter settings without either overwriting
the other.
