# Slice 7e — §3.1 resolves what the rider named, and §4 proposes stages

**Status: created 2026-11-09, on the project owner's decision, after
docs/trip-planning/procedure.md was revised to 1.2v.** The second of the two
alignment slices: docs/plan/slice-7d.md is the alignment that is a rename and a
path, this one is the two steps the revision added that have no tool behind
them. It runs after 7d, whose naming mechanism its artifacts adopt.
PLAN.md § Slice order carries the sequence. **It ends in the run that closes
three slices** (task 21, decided 2026-11-10): 7d's closing run was dropped
because the skill it would have run does not contain §3.1 or §4, and this slice
is where it does.

Its entries were gathered in docs/plan/slice-x.md (§1, §3.1, §4, §6) and are
cited there rather than restated, which is docs/documentation.md's rule.

**While this slice is open, check SKILL.md against the procedure before relying
on it.** The skill predates procedure 1.2v and is migrated only by task 19, so
a passage may describe the old step order or an obligation 1.2v replaced —
§3's request-keyed category list is one, found on 2026-11-11. Where the two
disagree the procedure wins (docs/documentation.md), and the disagreement is
added to task 19's list rather than worked around in the task that met it.

## What it is for

**The procedure describes two steps the code cannot run.** §3.1 resolves what
the rider named against what §3 collected — three of pass 2's five named places
reached the plan because the coordinator read `places.json` and recognised them
(docs/plan/pass-2.md § *Resolving a name the rider wrote*). §4 proposes stage
variants, and nothing chooses a stage boundary today: the rider states them, or
the agent does.

**It is where the §4 / §6 division is reorganised rather than left implied.**
The revision's §4 proposes variants that carry their days' stops, one of them
area-based throughout, and §6 adjusts a variant instead of placing stops for the
first time. docs/plan/engineering.md § *§4 and §6 both price days, with
different inputs* is written against the division this replaces and is rewritten
here.

## What has to be true before it starts

- **docs/plan/slice-7d.md has landed its naming mechanism — met 2026-11-10.**
  `Run.write_document` and `write_revision` name, write and record a document
  and hand back the path; `Run.documents` and `latest_document` read the rows;
  `runs.document_read` resolves *the one named, or the run's newest of this
  kind*; `cli_support.call_parameters` turns a `Namespace` into the row's
  parameter mapping. So a variant artifact and a §3.1 artifact are named by
  what distinguishes them without this slice deciding how, and each costs two
  lines of adoption. The policy is D-43 to D-45, D-48 is why no existing run is
  an input, and D-46 puts the run id in every response.

  **One line this slice owes the mechanism**: `runs.TOOL_WRITTEN_ROLES` is the
  severity rule for an input taken from outside the run (D-30), and a role
  absent from it is a warning rather than a refusal. **A variant and the §3.1
  match document both go in it as errors** (owner, 2026-11-10): only a tool
  writes either, so a foreign one is a provenance break and the call writes
  nothing. Where an option carries a hand-written document as well, it keeps
  its own role and stays a warning — that is why `stops` is not in the set.

  What 7d no longer hands over is a measurement of what §3.1 and §4 cost an
  agent performing them by hand: that run was dropped on 2026-11-10, so the
  design input for whether §4 needs a tool at all is docs/plan/pass-2.md's
  record of the coordinator doing it, not a fresh figure.
- **The register answers have a source — settled 2026-11-10 (owner): there is
  no register, and each answer is a `D-` row.** docs/plan/slice-7a.md task 3
  deferred the decision register and docs/plan/engineering.md § *The decision
  register, and why it is not a document* already concluded it is a pass with
  four landings rather than an artifact, one of which is *an `A-` or `D-` in
  docs/specification.md*. That is the landing for all of these: a row per
  answer beside the rule it binds, with docs/specification.md §6's question
  index pointing at it, which is how every other settled question here is
  recorded and what D-49 cost — eight lines and no new format.

  Of the five entries that were register answers, **detour costing is answered
  (D-49)** and **four are owed as rows by task 19**: the §3.1 match rule
  (task 5), D-40's scope (task 12), D-25 against §6's three verbs (task 16),
  and where a placeless preference lives (task 7). A row is what keeps the
  tool's own message and the procedure's step citing one id instead of
  restating a rule — the drift task 5 exists to prevent.
- **Detour costing is resolved — met 2026-11-10 (owner), as D-49.** A detour
  is twice the straight-line offset, out and back, which is the figure
  `stops.reach_cost_m` already applies; no routing is introduced, so nothing
  here is blocked. Procedure §4's invariant is satisfied by a derived figure
  rather than by a null. What a router would change, and what it would cost, is
  a V1.1+ note in docs/plan/engineering.md § *Two gaps between the procedure
  and the code*; this slice may not spend on it.

## Order

Decided 2026-11-11. Two tracks meet at task 9: §3.1 feeds §4 its candidates,
and §6 needs both. Pick up at the first unticked line.

**A new or rewritten command takes the shape docs/development.md § cli
states**: a handler that parses, resolves through `runs`, calls one core
function taking values, and wraps the result. That covers §3.1's tool,
`propose-stages`, and whatever task 11 makes of `evaluate-day`, `match-stops`
and `propose-areas`. The commands this slice does not touch are thinned in
docs/plan/slice-7g.md task 10, after it.

**A decision lands with the task that implements it**, as its `D-` row (task
19's half), not ahead of it: a rule fixed before its tool exists gets
rewritten when the tool does. Attached below as *+ n*.

- [ ] **1. §3.1** — 1 → 3 → 4a → 4 (+ 5's four sub-decisions) → 6, with 7
      settled alongside 1. Task 4 adds its role to `TOOL_WRITTEN_ROLES`
      (error) and itself to `REQUIRED_FOR_COMPLETE`.
- [ ] **2. §4 groundwork** — 8a (split or decline), 11's extraction
      (+ 11's where-the-arithmetic-lives), 13 (+ loop detection), 14.
      Independent of track 1; may interleave with it.
- [ ] **3. §4** — 8 → 9 (+ 12) → 10. 9 needs 14 and track 1's candidates; 10
      adds the variant role and `propose-stages` to the same two lists.
- [ ] **4. §6** — 15 (with the *a visit contributes once* pass), then 11's
      standing half, 16, 17, 18.
- [ ] **5. Close** — 19's remainder (development.md, SKILL.md mapping, then
      the re-measured cut), then 21.
- 2 done; 20 deferred to docs/plan/slice-8b.md.

**For task 21:** `runs/20261105T200405Z-single-day` was discovered with regex
filters and 0.75 × r spacing; this run uses D-51 and D-52, so diff the two
place sets before reading a stop difference as `propose-stages`'.

## The tasks

### §1 and §3.1 — what the rider named

**1. The request's place-kind field, with provenance — scope decided
2026-11-11 (owner); the field is built (D-53, `TripRequest.interest_categories`),
its reader is not.** The reader lands with task 5's category agreement, and
the task is not done until it does. D-42 moves the derivation from code to the agent and
keeps code holding the vocabulary, so the request needs a field of
`places.CATEGORIES` names; `interests` is free text with no relation to it
today. The agent maps the rider's words onto it (*lakes* → `natural`) and the
rider's quote stays in `stated`.

- **It says what the rider prioritises**, not what is excluded: a kind named
  there counts for more when §3.1 matches and when research is spent, and a
  kind left out is still searched and still eligible. So it does not answer
  docs/specification.md §6's *How does a rider narrow a run in a form a check
  can read?*, which stays with the research plan (D-36) and
  docs/plan/slice-8a.md.
- **Its first reader is §3.1**: the category agreement of task 5's fourth
  sub-decision. Its use in research is docs/plan/slice-8a.md's, and it ships
  with this reader rather than as a field nothing reads.
- **Empty means no priority**, and every behaviour stays as it is today.
- **It does not steer discovery.** Procedure §3 starts beside §1 with the whole
  vocabulary and sends nothing that came from the rider. A further pass for a
  kind the default left out stays the agent's call, as §3 allows.
- **It is not `stop_preferences`**, which is how much the rider wants to stop
  (D-42's list, docs/plan/slice-8a.md row 1's neighbour). One says which kinds
  of place, the other how long; neither becomes the other.

**2. The time-zone refusal goes — done 2026-11-10.** Nothing in `request`,
`validate` or the skill ever refused or warned on it, and procedure §1 already
assumes the track does not cross a boundary; A-03 was the one document still
saying V1 declines such a route, and it now states the assumption instead
(owner's reading: the path is within one time zone). Nothing to build.

**3. `StopCandidate`.** One model: a matched place or a position along the
route, the words it came from, and what it is for. The broader cleanup of the
seven Stop-shaped models stays a near-future item
(docs/plan/slice-x.md § §3.1), and docs/plan/slice-7a-map.md C3 is why — five
classes identify a place differently already and this adds a sixth.

**4. The matching tool, and the artifact §3.1 writes.** Named the way 7d names
every document a tool writes (owner, 2026-11-10): written through
`Run.write_document` as a **numbered call** — another match attempt stands
beside the first rather than replacing it — with the call's parameters and
`derived_from` in its manifest row, and `-v<N>` reserved for a document that
actually supersedes one (D-43, D-44). It holds the candidates and the names
that stayed unresolved. The
tool reports a failure as its own outcome: which candidates were considered, how
far each was from the position implied, why none was taken. It is what replaces
the coordinator's eye, which is neither cheap nor reproducible
(docs/plan/slice-7c.md, *§3 matches a rider-named mandatory stop locally*,
whose step is now §3.1).

**4b. A check reads the request.** `validate-plan` gains a check that every
mandatory stop and locked decision in the run's request record reaches the
plan or is reported unresolved by name, reading what task 4's artifact
resolved. It is the deterministic half of *the closing plan answers its
request* in § Done when, and it is the first check that reads a constraint
given in conversation (closed docs/plan/slice-7.md, task 4). The request
record is passed in by the caller, as worker results are, so `validate` stays
off the filesystem.

**4a. A `StopCandidate` carries the time the rider gave it**, where the rider
gave one. Assigned 2026-11-09: it is row 1 of docs/plan/slice-8a.md
§ *Where a visit's minutes come from*, the origin that outranks every other —
*"two hours at the fortress"* is the rider's figure and no source's, and
nothing may adjust it. **Its input channel already exists**: a stated visit
length arrives at §1 as a locked decision or a mandatory stop, which §3.1's
*Done when* already requires to resolve into a stop candidate carrying a place
or a position; what is new is the minutes travelling with it, and R-06 then
preserves the figure across a correction. The other origins are elsewhere: the
sourced figure and the §1 `stop_preferences` landed with docs/plan/slice-7a.md's
P8 on 2026-11-09, and the zero-minute floor is 8a's own.

**5. The rule for a match that needs no judgement**, stated in
docs/specification.md rather than in the procedure, so the tool and the step
cannot drift. **It is not one sentence**: four sub-decisions have to be stated
or the tool and §3.1 will each hold their own, which is what the rows are for
(precondition 2) —

- what makes a name a match: exact, case- and diacritic-folded, or a
  substring. An ASCII-folded name was already a fault in the slice-5 run;
- how far from the position the rider's words imply a candidate may sit, which
  the procedure's *a name nothing matches stays unresolved* does not bound;
- how many plausible candidates make it a judgement rather than a match — two
  objects answering *Bielawa* is the case that has to reach the rider instead
  of being settled by a tie-break;
- whether a category has to agree, a rider's *lake* against `natural=water`,
  which docs/plan/slice-7d.md task 13's vocabulary now makes answerable — and
  **how `TripRequest.interest_categories` (D-53) counts in it**, as a priority
  and never an exclusion. This is task 1's reader: the match tool reads the
  field and a test shows a prioritised category deciding a match it otherwise
  would not, so task 1 closes with this sub-decision.

**6. A clarification reaches the request record — decided 2026-11-11**, as
another `save-request` version (D-42; the version is the mark of having arrived
later, and no field records it). The code already does it
(`tests/test_cli_run.py:364`). What is left is the skill's §3.1 step — quote the
answer into `stated`, move a confirmed assumption out of `assumed` — which
lands with task 19's mapping. Where a constraint applies along the route stays
docs/specification.md §6's, and is task 4's to answer for a named stop.

**7. Where a preference that names no place lives**, and that it is carried
through to §4 and the report as a hint rather than being matched. Half of
docs/plan/slice-7a-map.md D2: a rider's `interests` reach the plan and no check
reads them.

### §4 — propose stages

**8a. The `places` split, decided before `propose-stages` consumes it.**
Assigned here 2026-11-09, out of docs/plan/slice-7a.md task 1's measurement.
`propose-stages` reads what a candidate is worth and the route table — clusters
B and C of that measurement — so building it first means building against the
shape the split moves. The letter says it runs **before** task 8, as PLAN.md
§ Slice order's convention allows. The measurement, the verdict (three modules
over one leaf, acyclic without a compatibility shim) and the six names that move
are in docs/plan/engineering.md § *Is `places` one module or three*; what is
open is only whether the split lands before task 8 or is deliberately declined,
and declining it is an answer this task records rather than a silence.

**8. `propose-stages` exists.** Permitted day counts from the route and the
limits, the conflict when none is permitted, variant enumeration, each day's
load, the day's stops placed within a variant, and every variant checked against
the recorded limits. It reuses `evaluate-day`'s arithmetic rather than
duplicating it.

**Design note: it reads the rider's facts from the request** (D-54), the first
tool to do so, rather than taking them as flags: `rider.avg_speed_kmh` sets
every variant's riding time and so every stop's position, and the preflight
(task 13) needs it too. A flag stays as an override, the response says which
it used, and the model is named (D-05). Two things to settle in the design:
the request record has to be resolvable through `runs` first — `save-request`
still names it by a glob count with no manifest row, which is task 21's
adoption and D-44's `-v<N>`; and `evaluate-day` still takes
`--avg-speed-kmh` (decided 2026-11-11 to leave it until task 11 settles its
standing), so a variant and a re-evaluated day must not silently run at two
speeds.

**9. A variant carries its days' stops** — a place where one is established, an
area where none is — and one variant is area-based throughout.

**10. Each variant is its own artifact**, and the plan version names the one it
came from. **The constraint this task placed on 7d is met** (checked
2026-11-10): a document's kind is a free string on `write_document` and a field
on its row, `Run.documents(kind)` filters by equality, and nothing enumerates
the kinds — so a variant needs no change to the mapping. Two halves are left,
and only the second is new work beyond adoption:

- **The variant is written through the helper**, as a numbered call rather than
  a version — enumerating variants again is another call whose answers stand
  beside the first, which is what D-44 distinguishes. Its row carries the
  parameters that produced the enumeration and `derived_from` the route table
  and the places pass it read.
- **The plan version names the variant the way the report names the plan**
  (owner, 2026-11-10). `save-report` takes no path: it resolves the run's
  current plan version itself and records it in `derived_from`, naming it in
  the response. `save-plan` does the same for the variant — `document_read`
  resolves the run's newest variant document, the row records it, and the
  response says which one, with an explicit option only as an override for a
  run holding more than one. No field on `Plan` and no path retyped: a model
  field would be a second source for what the row already states.
  `save-plan`'s row builds `derived_from` from `--day` alone today
  ([cli_plan.py:897](../../src/gpx_to_trip/cli_plan.py#L897)), so this is the
  one line of new work in the task.

**11. `evaluate-day`'s existence is justified or it is refactored.** Either it
becomes the §6 adjust path over a variant, or the shared arithmetic moves into
`schedule` and `stops` and both subcommands are thin callers.
docs/plan/engineering.md § *`propose-stages` — the open questions*. The standing
of `propose-areas` and `match-stops` is the same decision: whether a day's areas
and a day's stops are artifacts of their own once a variant carries both.

**12. D-40 is restated as one rule wherever placement runs**, not one step.
Without it, §6's adjustment is a second placement contradicting the decision.

**13. `propose-stages` starts with a preflight, and an infeasible request is
reported with the figures that show it.** Scope decided 2026-11-11 (owner):

- **The split.** `inspect-route` keeps what the GPX alone can say — the eight
  data-quality findings, elevation coverage, and `start_end_distance_m`, the
  loop figure, built 2026-11-11 with no threshold for the agent to read
  against the request. Everything that needs the request is the preflight's.
- **The preflight is `propose-stages`' first phase**, run on the complete
  inputs — route totals and coverage, the request record, §3.1's resolved
  constraints — before any variant is enumerated. It is a list of check
  functions, each returning an `Issue`, so a factor is added as one function.
  Findings come back in place of variants: a warning is reported and planning
  continues, an error stops the proposal (exit 3) so the agent clarifies with
  the rider, the answer lands as another request version (D-42), and the call
  runs again.
- **First two checks.** The day count: the minimum days each hard limit needs
  and the permitted range — a fixed `days` outside it is an error, no `days`
  is an info carrying the range task 8 enumerates over. An ascent limit over
  elevation that is largely unmeasured: unverifiable, never passed (D-04).
- **The duration limit counts riding time plus A-12's derived stop budget**,
  which is a floor (L-11), so the figure is a lower bound and counts what
  `check_limits` counts; evaluated per candidate day count, because A-12
  excludes each day's final hour. The speed model used is named (D-05).
- **Prerequisite: the request's `rider` group — built 2026-11-11 (D-54,
  `TripRequest.rider.avg_speed_kmh`); no tool reads it yet.** A typed sub-model like
  `limits`, holding rider facts a tool reads — first `avg_speed_kmh`, today
  prose in `stated` and retyped as `evaluate-day --avg-speed-kmh`. Rider-only
  provenance (an assumed average is an invented figure; A-05 is the default).
  A field joins the group only when the rider states it, a tool reads it, and
  neither the route nor the run can derive it; tool parameters stay the
  agent's, recorded per call in the manifest (D-45). Tools read it from the
  run's request record, a flag stays an override, and the response says which
  was used. **Done when its three landings exist, each stating the category
  rather than listing fields** (owner, 2026-11-11): procedure §1's *Takes*
  ends with *what the rider says about themselves that a later step computes
  with*; a `D-` entry, *Rider facts that a tool reads are typed, and grouped*,
  holds the membership rule; and SKILL §1's general bullet gains the pace
  example. SKILL §5's *pass `--avg-speed-kmh`* goes on task 19's list once
  `evaluate-day` reads the request.
- **Candidates, each added when its input exists:** start time plus the
  minimum day duration against daylight (docs/plan/engineering.md § *Daylight*),
  mandatory stops §3.1 left unresolved, locked decisions that conflict.
- **Procedure amended 2026-11-11 (owner):** §2 measures the track alone; the
  request-dependent contradiction check is §4's first act, in its *Code owns*
  and its *Done when*, still before §5.

Closes docs/plan/engineering.md § *Two gaps between the procedure and the
code*'s first bullet, which is deleted with it. The day-count function lives in
`schedule` and task 8 calls it rather than deriving its own.

**14. The terrain-and-density view `propose-stages` reads.**
docs/plan/slice-7b.md's reporting half, moved here on 2026-11-09: §4's
area-based variant rests on the density figure for a whole trip rather than for
one stop, so the fused view is an input to this slice rather than an addition
after it. The scoring half stays with docs/plan/slice-8.md, as that file already
states, and a weight is handed there rather than fitted here.

**The route-bins table does not name its speed model.** `find-places-along-route`
accrues each bin's stop time at A-05's defaults, hard-coded
([cli_places.py:427](../../src/gpx_to_trip/cli_places.py#L427)), with no flag
and nothing in the artifact saying so. For a rider who states an average
(D-54), the table's accrued stop time and every `evaluate-day` schedule are at
different speeds, so a reader comparing the two mixes models without knowing.
Discovery runs beside §1 and may precede the rider's pace, so a default there is
expected; what this view owes is that the table **names the model it used**
(D-05), and that a reader of it either recomputes at the rider's speed or
states that it did not.

### §6, §9 and the documents

**15. §6 takes a variant whose stops are already placed** and adjusts: a stop
declined, a researched visit added, the placement run again under a different
assumption about speed or stop time.

**A visit contributes once**, which is this task's acceptance condition and not
a separate task. **It is analysed and tested after `propose-stages` and §3.1
land, not before** (owner, 2026-11-10): both change which command places a
decided stop, so a fix written against today's three commands would be written
against a shape this slice replaces. What the task owes is therefore a
deliberate pass at the end — trace one visit document through the rewritten
chain, assert its minutes reach the day exactly once, and leave a regression
test on that path. Today it does not hold and nothing sees it: the help at
[cli_day.py:111](../../src/gpx_to_trip/cli_day.py#L111) sends the visit document
to `assemble-day --stops` as well, SKILL § 6 forbids exactly that because
`match-stops --stop` already placed it, and neither `assemble` nor `validate`
has a duplicate-stop check — so following both documents double-counts the
minutes the document exists to state once. S5 in docs/plan/slice-x.md was left
unreconciled for this reason: the two commands the conflict is between are the
ones task 11 decides the standing of, and the rewrite is where the obligation
lands rather than the prose.

**16. §6's *move, lengthen, or go* is reconciled with D-25.** The revision
settles which document changes — the verbs now describe an adjustment to a
variant rather than to a derived break in isolation — so what is left is the
text. docs/plan/slice-7c.md, *§6's "move, lengthen, or go" is reconciled with
D-25*, which states the two readings and asks for no flag.

**17. The §4 / §6 division is reorganised** in docs/trip-planning/procedure.md
and docs/plan/engineering.md, and the older note written against the replaced
division is rewritten rather than left standing.

**18. An area-granularity recommendation is a supported ending.** Procedure
§ Completion and L-10 allow it; the report has to present one as a proposition
to refine and not as a specific plan with the specifics missing.

**19. The documents.** docs/specification.md — the §3.1 match rule (task 5's
four sub-decisions, a row each), D-40's wording, where a placeless preference
lives (task 7), D-25 against §6's three verbs (task 16), and the request's
category field. These are the register answers, landing as rows because there
is no register (precondition 2). **Three of the original six are already
written** (2026-11-10): D-22 now states that a discovery pass is a numbered
call, with the refused alternative in a line, the manifest mapping
is D-45 beside D-43, D-44, D-46, D-47 and D-48, and §6's detour entry is
answered by D-49. A rule this slice adds cites those rather than restating
them.
docs/development.md — the module table for
whatever `propose-stages` adds, and `stops`'s standing once placement runs in
two steps. `.claude/skills/plan-trip/SKILL.md` — §3.1 does not exist in it, its
line 10 declares which steps it implements, and its §4 entry says nothing
chooses stage boundaries. Its §3 is written for the old order and contradicts
procedure §3 three times: the categories are keyed to the request's
`interests` where §3 defaults to the whole vocabulary beside §1 and §2; the
reason given, *keyed to the day rather than to completeness*, is the reverse
of §3's default; and `overnight` is held back because nothing chooses a stage
boundary, which `propose-stages` now does. Its §2 treats a route total over a
hard limit as a contradiction to report there: procedure §2 no longer owns
that check (task 13 moved it to §4's preflight), and a multi-day route over a
*daily* limit is not a conflict at all. Every other disagreement found
while the slice is open is added here. **This slice maps the 1.2v procedure onto SKILL.md,
and the distillation follows it rather than preceding it** (decided
2026-11-09): docs/plan/slice-7a.md task 5 measured the baseline — 101,859
bytes, ≈ 25.5k tokens — and found that only 3.6 kB of it is duplication, while
14.9 kB is procedure prose for steps the skill does not run, 10.1 kB of which
§3.1 and §4 make live here. A cut made before this task would be made twice,
so what this task owes is the mapping, and the cut is re-measured after it.

**20. The settlement as a decision's unit — deferred to
docs/plan/slice-8b.md, explicitly** (owner, 2026-11-10). Both halves stay
there, the category included: it is a tag filter and could have been taken here
beside docs/plan/slice-7d.md task 13's natural features, and it was
deliberately not, because the slice that owns the settlement owns the whole of
it.

What the deferral costs this slice: **an area-based variant names kilometre
marks rather than towns**, which is a reporting weakness in task 18's ending
and not a blocker — the variant rests on D-27's measured density either way,
and nothing in §4 needs a settlement to exist.

The reasoning behind the deferral is in docs/plan/slice-8b.md § *What
2026-11-10 settled about it, without moving it*: three of its four design
points are already answered by docs/trip-planning/procedure.md §6's *time in
the area* rule, and what is left is one choice — a settlement as a label on the
density window `propose-areas` already finds, or a spatial object of its own.
This file does not restate it.
**21. The closing run, read by three slices.** It runs the skill task 19
mapped, so §3.1 and §4 are executed by the tools this slice built rather than
by hand. Three readings, none restating another: a request that states no day
boundaries is planned over the same track and compared against
`runs/20261105T200405Z-single-day` (this slice); every published figure traces
to an artifact and no output was overwritten (docs/plan/slice-7d.md § Done
when); and what the planner had to load, whether each decision traces to a
recorded criterion, and whether a §9 obligation was lost in the cutting
(docs/plan/slice-7a.md task 8 and its Done-when, which is not finished until
this run is read). `validate-plan` exits `0` and the run closes `complete`.
The comparison is written once per reader, in that reader's file.

**What 7d changed about closing, which the mapped skill has to carry**
(2026-11-10). The run cannot close `complete` until each of
`runs.REQUIRED_FOR_COMPLETE` has a **successful** call recorded —
`inspect-route`, `find-places-along-route`, `evaluate-day`, `match-stops`,
`assemble-day`, `save-plan`, `validate-plan`, `save-report`, `export-days` —
and `save-report` and `export-days` are two the old skill did not run at all.
Research and `propose-areas` are deliberately not required. **`propose-stages`
and the §3.1 matching tool both join that list** (owner, 2026-11-10): §4 and
§3.1 are steps of the spine, so a run that closes `complete` without them is a
run that skipped a step while claiming it ran. Adding them is a line each in
`runs.REQUIRED_FOR_COMPLETE`, and the closing run is the first that has to
satisfy it.
After the close, every write into the run is refused (D-47), so the last note
goes before it.

**It is the first run that can find a bug, and it should be read that way.**
docs/plan/slice-6a.md's run found two defects in its own slice's code — a
decided stop's join in `source_ids` that failed `source_ids_resolve`, and an
arrival computed from the riding time alone that published 13:52 for a stop the
rider reaches at 14:50 — both fixed in the run with a regression test each,
both having passed the whole suite before and after. That is the argument for
ending a slice in a run, and 7d had none: its checks are isolated checks over a
fixture run, so **this is the first time 7d's chain runs end to end on a real
track**. What it is positioned to catch, beyond this slice's own tools: a
consumer that names a pass it did not read; a second `evaluate-day` whose day
is assembled from the first one's schedule; `export-days` taking boundaries
from a plan version that is not the one the report names; a required call the
skill makes without `--run`, which now blocks `close-run`; and a figure in the
report that traces to no row. Each is a path the fixture checks assert and no
agent has yet walked.

**A defect this run finds is fixed in the run, with a regression test**, as 6a
did — not carried to the next slice as a finding, unless it is a design
question rather than a fault.

**This task is also where 7d is checked as built rather than as reported.**
The run is the first to exercise the whole chain end to end, so it is the place
each of these is either confirmed or found wanting: no output overwritten and
every consumer naming the pass it read; one naming policy with no tool
choosing its own path — **and five writers still do**, which the task either
adopts or records as deliberate (`save-request`, `save-research-plan`,
`save-worker-result`, `merge-research`, and `inspect-route`'s profile); the
report versioned by `save-report` with every marker replaced; a foreign run
document refused; and a published figure re-derived from the artifact its row
names, which docs/plan/slice-7d.md demonstrated over a fixture run and this run
demonstrates over a real one.

## Done when

- **A rider-named place is positioned by a tool or reported unresolved by
  name**, with no coordinator reading `places.json` to do it, and a failure
  names the candidates it considered.
- **A clarification given after the request is in the run** as a request-record
  version, with no plan version created.
- **`propose-stages` proposes variants for a request that states no day
  boundaries**, each variant carrying its days' stops, one area-based
  throughout, every one checked against the recorded limits.
- **A plan version names the variant it came from.**
- **An infeasible request is refused with the day-count figures that show it.**
- **§6 adjusts a variant** — a stop declined, a visit added, a different speed
  assumption — and no step places a stop twice.
- **A detour cost is derived or reported unknown**, never an offset reported as
  a cost.
- **procedure §6 and D-25 state the same ownership of a derived break.**
- **An area-granularity ending reads as a proposition to refine.**
- **The closing plan answers its request**, read off the run and not off
  `validate-plan`'s exit code: every mandatory stop and locked decision in the
  request record is in the plan exactly once or reported unresolved by name,
  and every stated interest is either reflected in a day or named as not
  served. Pass 1 closed `complete` at exit 0 and was judged poor by the rider,
  which is the gap this criterion exists for (docs/plan/slice-7g.md task 6).
- **The closing run plans a request that states no day boundaries**, over the
  same track, through the mapped skill rather than by hand, and is compared
  against `runs/20261105T200405Z-single-day` — including the honest outcome if
  a variant-based plan is worse than the one the rider's own boundaries
  produced. It closes `complete` with `validate-plan` at exit 0, and
  docs/plan/slice-7a.md's and docs/plan/slice-7d.md's criteria are read on the
  same run (task 21). **A defect the run exposes is fixed inside it with a
  regression test**, which is docs/plan/slice-6a.md's discipline and the reason
  this slice ends in a run at all.

## Deliberately not in this slice

- **The seven Stop-shaped models' cleanup** (`StopSearch`, `StopWeight`,
  `StopHours`, `StopPlacement`, `StopSpan`, `StopAlternative`, `PlannedStop`).
  Named in docs/plan/slice-x.md § §3.1 as near-future; this slice adds
  `StopCandidate` and does not pay for the consolidation.
- **The `places` split** — three modules over one leaf, measured in
  docs/plan/slice-7a-map.md Part 2. `propose-stages` consumes two of the three
  clusters, so the ordering is a decision this slice records and
  docs/plan/engineering.md § *Code structure* owns.
- **A scoring weight over the fused view** — docs/plan/slice-8.md.
- **Multi-day beyond what a variant states.** What is shared between days
  (places, research, route bins) and what the per-day loop costs is undrawn
  (docs/plan/slice-7a-map.md R8), and a second route is docs/plan/slice-8.md.
  A loop track's double positions go with it: docs/plan/engineering.md
  § *A loop track gives a place two positions*.
- **The subtraction checkpoint and the end-of-day activity** —
  docs/plan/slice-7f.md.

## What it hands the slices after it

docs/plan/slice-8.md gets a request whose place kinds a check can read, for
the run its rider drives. docs/plan/slice-7b.md gets its scoring question separated from the
reporting view this slice consumes. docs/plan/slice-8.md gets `propose-stages`'
own constants, which belong in that slice's § *What it tests* — the register
docs/plan/slice-7a.md task 4 would have cut them from is dropped with it. docs/plan/slice-8a.md gets the stage boundaries stated rather than
inferred, which docs/plan/slice-7a.md § *What it hands the slices after it*
already promised it.
