# Slice 6 — the second research worker, and milestone 3 closed

**Status: closed.** `runs/20261105T093110Z-single-day`, 38 artifacts,
`validate-plan` exit 0, run closed `complete`. The only slice that closes a
milestone: milestone 3's done-condition clause — real research delegated to two
focused subagents, combined into one saved result — now holds. What is left of
milestone 3 is its §3.5 tool-interface sweep, which is not a slice.

What task 1 shipped, and the two decisions it settled beyond the brief:
`save-research-plan` and the `research` module, recorded as D-36 in
docs/specification.md. Beyond the two checks the brief named, the artifact also
refuses two topics that share a name or a worker — `save-worker-result` derives
a result's path from the worker's own name, so one worker owning two topics
would make task 4's attribution impossible — and warns on a candidate whose
discovered position falls outside the span the plan states, since the span is
the one figure in it a planner types. A candidate carries its OSM reference
alone and is named, categorised and positioned from `places/places.json`, which
is the `Candidate` half of task 2 reached from the planning side.

What task 2 shipped, recorded as D-37: `osm_type`/`osm_id` on `Candidate`,
given together or not at all; three refusals in `save-worker-result` (a
reference the run never discovered, a position without a reference, and a
reference with no places artifact to check it against); and `merge-research`,
which writes `workers/merged-candidates-<n>.json` — one candidate per
reference, named and positioned from discovery, with each worker's finding
attributed to its topic's claims through the research plan. The claims come
from the plan rather than the result, so task 1's artifact is what makes a
finding say what it answers; merging without one is a warning, not an
invention.

What task 3 shipped: `retrievals_spent` on `WorkerResult`, reported against the
quota its topic stated in `save-worker-result` and summed against the cap in
`merge-research` — all three warnings, since the retrievals are spent by the
time a result exists and A-17 is enforced on the distribution instead. The
worker definitions are `research-sights` (deep) and `research-services`
(shallow, triggered by `longest_gap_covered_by` rather than by judgement), each
holding only its own topic; the contract they share moved to
docs/trip-planning/research-worker.md, which is also what keeps two definitions
from being two copies. `research-places` is trimmed to that pointer and marked
superseded — it stays only until task 4 makes the skill issue both briefs, and
task 4 deletes it.

What task 4 shipped: `.claude/skills/plan-trip/SKILL.md` §4 is now three
sub-steps — distribute the budget (`save-research-plan`), issue both briefs in
one step, then take each result through `save-worker-result` and join them with
`merge-research`. The four assertions the slice named are gone, including
"`<run>/workers/` holds one validated worker result", which now reads as the
research plan, one result per worker and the merged list, with the two spends
as the evidence that neither topic's budget went on the other's purpose. A
worker that fails or returns nothing is named per topic, in the skill and in
procedure §5 — the part worth watching in the run. `research-places.md` is
deleted; PLAN.md 3.4 and docs/trip-planning/runtime-sketch.md no longer point
at it, and 3.4's two boxes stay unticked because what is left is the run.

What tasks 5 and 6 shipped, both as checks in `validate`, since the brief's
side of task 5 landed with task 4:

- **`claims_verified_or_leads`** (task 5's done-condition) — a researched stop
  is verified for the day it is planned for by an `official`, retrieved source
  whose `applies_to` covers that date; everything else is reported as a lead.
  `Source.verifies` and `Source.covers` hold the predicate, and they return
  **None for untestable**: an `applies_to` with no date in it says nothing, and
  reading it as coverage would be D-04's fault applied to a period. An
  overnight area is out of scope — it is not a dated claim.
- **`worker_findings_reach_the_plan`** (task 6) — a conflicting source absent
  from the plan's register, or unsuccessful searches against a plan carrying no
  uncertainty, open question or verification task at all. The seam is decided
  as the brief said: `validate_plan(plan, speed_model, worker_results)` is
  given the models, the cli reads `workers/` for `--run` or takes
  `--worker-result`, and passing none makes the check unverifiable rather than
  a pass.

## What the slice is for

Milestone 3's done-condition requires the skill to delegate "real research to
**two** focused subagents". One exists. PLAN.md § 3 records the second worker
as "the whole of what stands between here and this milestone being done" — and
now points here for it.

It is not bookkeeping. Procedure §5 requires a depth and a bound per purpose
and says the purposes do not share a pot; slice 4 ran them as one brief with
two bounds and recorded that separate workers are the better shape. The reason
is that the cheap question eats the dear one: confirming café hours would spend
the budget that establishes whether a fortress is worth the detour.

## Why the premise is demonstrated rather than assumed

Slice 4's run spent both bounds in full and neither borrowed from the other —
**18 retrievals for the sights, 3 searches for the one service the day turns
on**. That is the evidence the purposes are separable in practice, not only in
principle, and it is why the quotas below are 12 and 5 rather than halves. It
also produced the finding one pot would have buried: Krzyżowa is
*unschedulable*, a 90–120 minute tour arranged by email.

## What the slice changes about how research is asked for

Two workers made three things visible that one worker hid, and all three are
in this slice because they are what make two workers safe rather than merely
two.

**The brief is prose.** It exists only in the transcript: the coordinator
composes it per the skill's own list, so nothing in the run records what a
worker was asked, what it was allowed to spend, or what was deliberately left
out. With one worker that is a gap in the record. With two it is also the only
place a shared cap could be enforced.

**A candidate has no identity.** `Candidate` carries `name`, `kind`, `at_km`,
`source_ids`, `notes` and `uncertainty` and no OSM reference, while
`places.json` carries `osm_type` and `osm_id` per place. So a worker's finding
joins back to discovery by name string — which is how slice 5's ASCII-folded
`Katedra sw.` became a fault rather than a typo, and how two workers could
research one place twice without anything noticing.

**A-17 is a cap across all workers** and nothing holds a counter. Two workers
in flight cannot read a shared one, so pre-allocation is the only enforceable
reading of it.

## The tasks

**1. The research plan becomes an artifact.** A `save-research-plan`
subcommand writing `workers/research-plan-<n>.json`: the run, the day, the
span, the cap with A-17 named as its reason, and one entry per topic carrying
the worker that owns it, its depth, its retrieval quota, the claims it is to
settle, and its candidate list taken from `places/places.json` by OSM id and
`at_km` rather than retyped. The planner **distributes**, the worker
**researches** — the same boundary `rank-candidates` draws between ranking and
selecting, and the reason this is its own call: it lands in `events.jsonl`
with its parameters, so what was asked is reproducible.

Two checks fall out, both reading recorded data on both sides and needing no
list of exceptions, which is the test D-28 sets:

- the quotas sum to no more than the cap — **A-17 becomes enforceable for the
  first time**;
- no `(osm_type, osm_id, claim)` appears in two topics. **The claim is part of
  the key, and that is the whole subtlety.** One object can legitimately match
  two categories — `Place.key` includes the category for that reason — and a
  node that is both `food` and `attraction` raises two different questions: is
  it worth the detour, and is it still open for resupply. Two workers settling
  *different aspects* of one place is not duplicated spend; it is the normal
  case, and the merge in task 2 is what joins them. What the check forbids is
  two topics buying the **same** claim about the same place, which is the only
  form of it that wastes a quota and the only form that can produce two
  answers nothing adjudicates. Both sides are recorded — the ids and the claim
  lists are in the research plan — so no exception list is needed.

Quotas for this run: **12 for the sights, 5 for the services**, 17 against a
cap of 40. Say in the run that the cap therefore binds nothing here: this
slice tests the accounting, not the limit. A denser route is what tests the
figure (docs/plan/slice-8.md).

**2. A candidate carries its OSM identity, and results merge on it.**
`osm_type` and `osm_id` on `Candidate`, nullable, because a worker returning
something discovery did not position is an existing and deliberate path — it
comes back with `at_km` null and its position unestablished. What is not
allowed is an id nothing in the run holds: `save-worker-result` **refuses** a
candidate whose `(osm_type, osm_id)` is absent from `places/places.json`. An
error rather than a warning, and it needs no exception: null is the documented
way to say "discovery did not have this", so a wrong id is either a
fabrication or a transcription fault, and both are worse in a plan than in a
refusal.

**What the merge produces.** One candidate per `(osm_type, osm_id)`, with the
`source_ids` of every topic that researched it, its `at_km` and category from
the place rather than from either worker, and each worker's findings kept
attributable to the claim it was asked for. That is enough for this slice: a
plan needs a name, a position and resolvable citations, and the claim-level
disjointness above is what keeps two findings from contradicting each other
inside one merged candidate.

What it deliberately does not build is a **status per claim** on the candidate
— "exists: confirmed, hours: unknown", which is the state nearly everything is
in and which one boolean cannot say. docs/plan/engineering.md § *Research is
staged* records it as one of two model changes the funnel needs, and it belongs
with the funnel (slice 8a) rather than here: without the staged pass there is
no third status for it to carry.

What this buys beyond the merge: **a worker's spelling can no longer reach the
plan at all.** A stop's name comes from `place_label` over the merged place —
the OSM `name`, or the matched tag's value for an unnamed one — so the
fold-and-retype class of fault stops being something to check and becomes
something that cannot happen.

**3. Two worker definitions, each owning one topic.** Sights deep, services
shallow — and shallow is usually none at all, because for food, water and
resupply the discovery pass has already answered the question the day asks. A
service is researched only where the day turns on it: one shop across a long
gap, a stretch whose only water is a single tap. The trigger is data, not
judgement — the gap finding's `covered_by` (D-35), now in `places/places.json`
beside the counts, so a water gap holding shops within 300 m of the track is
visibly not a dependency.

Each result reports what it spent: **`retrievals_spent` on `WorkerResult`**,
against the quota its topic stated. Today `budget_note` is free text, so
"neither worker borrowed from the other" is prose; with both numbers recorded
it is a figure. Not derived from `len(sources)` — one record per retrieval
means a retrieval that produced nothing usable lands in `failed_research` as a
sentence, so the subtraction would undercount.

Both definitions keep slice 4's fix: a worker refuses an output path inside a
run directory, so it cannot bypass the model boundary even when the brief is
wrong.

**4. The skill issues both briefs in one step.** Both run concurrently because
delegating twice already does that; PLAN.md § 3.4 says why nothing has to be
built for it and this file does not restate the argument. What the slice does
put on the coordinator: keeping the two results attributable with both in
flight — which the per-worker path `save-worker-result` already derives from
the result's own `worker`, so the two definitions must use **distinct worker
names** — and reporting a worker that fails or returns nothing without that
silence reading as the other's answer. That is the part worth watching in the
run.

Four places in `.claude/skills/plan-trip/SKILL.md` assert the thing this slice
removes, and they are the work rather than a footnote: "One brief, one
delegation"; "One brief, two bounds — not one pot"; "Splitting the purposes
across separate workers is the better shape and is not this slice"; and
"`<run>/workers/` holds one validated worker result".

**5. The brief hands over what discovery already retrieved, with the standing
procedure §5 requires.** `website` as a starting point, so the budget goes on
fetching the operator rather than on finding them — the tag L-08 measured as
the one that paid, and the reason `contactable` is a weight component at all.
`opening_hours` as a claim to verify, marked as one, carrying the discovery
query's source id, never as an answer. The asymmetry is the point: a
crowd-sourced description of what a place *is* ages well and a crowd-sourced
statement of when it is *open* does not.

The risk this introduces, and the done-condition that catches it: handing a
worker an opening time invites it back as established fact. D-29 is the test —
verification is an `official` source with `applies_to` covering the ride date
— so a candidate whose only source is the discovery query is a lead and is
reported as one.

**6. Nothing a worker recorded goes missing on the way to the plan.** The one
check class D-28 names as generalising: a worker result carrying unsuccessful
searches or a conflicting source against a plan carrying none is a dropped
fact. Severity `warn` — a plan may legitimately carry fewer claims than were
researched, but not fewer failures. It lands here rather than in slice 5
because this is the slice where two results are merged into one plan, which is
where a fact is actually at risk.

**The seam it opens, decided once.** `validate_plan(plan, speed_model)` reads
the plan and nothing else; this is the first check wanting a run artifact. The
cli loads `workers/*.json` and passes models in, so the package keeps off the
filesystem. What the check reports with no worker result passed is the
decision: silently passing is D-04's fault applied to a check, so the outcome
is an unverifiable issue in the shape of `max_ascent_unverifiable`.

**7. Run the slice**, same day, same request.

## What this slice decides about two provisional assumptions

- **A-02** — "Attractions and logistics can be researched by separate
  workers." This slice is its test, not its application. Its falsifier is
  coordination problems reducing result quality, which is what task 4 watches.
  A verdict goes in § What the run exposed either way.
- **A-04** — "Sequential worker execution is sufficient initially." Overtaken
  rather than confirmed: both workers run at once because that is what
  delegating twice does, and no scheduling was built. Once the run closes, A-04
  is updated to say concurrent execution is what shipped.

## The defect it ships with, named rather than discovered

A day that gains a researched visit has to restate its whole stop budget as
stated, because `evaluate_day` takes a derived budget or a stated one and not a
derived budget plus an addition — so the day drops `stop_budget` and with it
A-12's counted hours and ascent. Two workers exist to produce more researched
visits, so this slice meets the defect more often than slice 5 did, and it is
accepted for one more run rather than fixed here: fixing it rewrites
`match_stops`, the criterion prose and the stop composition, which is
docs/plan/slice-6a.md. Every plan this slice produces says in the run which of
its stop time was derived and which restated.

**Since closed:** slice 6a's task 1 built the third mode as D-38, so a day
after this one adds a visit with `--stop-addition` and keeps the derivation.
This slice's own run still carries the restated budget, which is what it
shipped with.

## Done when, all observable in the closed run

- **A research plan is in the run** carrying both topics, their quotas, their
  claims and their candidate lists by OSM id, and the two checks pass: the
  quotas sum within A-17, and no place is in both topics.
- **Two worker results are in the run**, each from its own definition, each
  written by `save-worker-result`, each naming its own quota and its own
  `retrievals_spent`, and each attributable to its topic although both ran at
  once.
- **Neither worker's budget was spent on the other's purpose**, readable from
  the two numbers rather than asserted.
- **Every researched candidate joins back to discovery by OSM id**, and no
  stop in the plan is named by a string a worker typed. Where both workers
  researched one place, the plan carries one candidate citing both, and the run
  shows which claim each of them answered.
- **Milestone 3's done-condition holds in full** — the clause outstanding since
  the milestone was written.
- **Every unsuccessful search and conflicting source in either worker result
  reaches the plan**, and the new check says so rather than a reader checking
  by hand.
- **An `opening_hours` value from discovery is either verified against an
  official source or carried as a lead**, and the plan says which.
- A plan still cites its sources, `validate-plan` exits `0`, and the run closes
  `complete`.

## Deliberately not in this slice

- **The overnight half of the second worker.** docs/specification.md §4.4 names
  the initial workers as attractions and *overnight-area and resupply*
  research. This slice delivers the resupply half only, because a single-day
  run has no overnight boundary to research. The overnight half waits for
  multi-day, which is blocked on detour costing (docs/specification.md §6).
- **Anything that makes the concurrency explicit machinery** — no scheduling,
  no fan-out abstraction, no dependency graph. Pre-allocating one cap between
  two topics is not machinery: it is the only form A-17 can take with two
  workers in flight. What engineering.md § Runtime and integration still keeps
  for later is a dependency *between* purposes, or a budget redistributed
  mid-run.
- **Research as a factor in stop matching.** A researched place should order
  candidates within reach and must not buy reach — the same argument that keeps
  the candidate weight out of admissibility. It is a weight component and it
  belongs with the single matching step, which is docs/plan/slice-6a.md.
- **`rank-candidates`.** The planner still selects by hand from
  `places/places.json`; the research plan records the selection, which is the
  auditability half. The reproducible *rule* stays in
  docs/plan/engineering.md § Systematic candidate selection.
- A third worker, the audit pass, and research-evidence snapshots.
- The two-minute cheap stop and the staged research funnel.

## What it hands the slices after it

**docs/plan/slice-6a.md** gets merged, OSM-keyed, research-annotated
candidates, which is what a single matching step has to optimise over; without
the merge it has only geometry.

**docs/plan/slice-7.md** gets the artifact its narrowing lands in. A rider who
wants only one category researched has somewhere to say so that a check can
read — a topic dropped, a quota lowered, a candidate list cut — which is the
gap D-28 names from the other end and which slice 7 would otherwise have had
to invent a second mechanism for.


## What the run established

`runs/20261105T093110Z-single-day`, same track and same
`example/request.single-day.json` as slice 5. 38 artifacts, `validate-plan`
exit 0 with two warnings and no failures, closed `complete`.

- **Two workers, two topics, both in flight, and both results attributable.**
  `workers/research-sights-1.json` and `workers/research-services-1.json`, each
  filed under its own worker name, each naming its topic and its quota in the
  response that saved it. Nothing had to be built for the concurrency.
- **The quotas held and the cap bound nothing, as predicted.** 12 to the sights
  and 5 to the services, 17 of 40; `research_cap_headroom` said so in the run
  rather than leaving a reader to subtract. Spends: **12 of 12 and 4 of 5.**
  Neither topic's budget went on the other's purpose, which is now two figures
  in `merge-research`'s `data.spend` instead of a sentence in `budget_note`.
- **`retrievals_spent` earned its existence on the first run that had it.** The
  services result reports **4 retrievals against 0 source records**: four
  searches that each returned something unusable, reported as sentences in
  `failed_research`. A figure derived from `len(sources)` would have read zero.
- **The merge neutralised the slice-5 fault rather than the worker avoiding
  it.** Every name the sights worker returned was ASCII-folded — `Twierdza
  Srebrna Gora`, `Kosciol Pokoju w Swidnicy`, `Katedra sw. Stanislawa i sw.
  Waclawa` — and every merged candidate carries the diacritics from
  `places.json`, with the worker's own spelling kept beside it as
  `name_as_returned`. The plan's visit stop is named `Twierdza Srebrna Góra`
  because it was copied from the merged candidate.
- **D-29's bar was applied to a real plan for the first time, and it
  discriminated.** `claims_verified_or_leads` passed the fortress visit — the
  operator's own pages, retrieved, with a winter season of 1 November to 31
  March covering the assumed ride date — and warned that the day's three
  matched breaks rest only on leads, each citing a crowd-sourced discovery
  query and nothing else. That is what D-11 says presence in OpenStreetMap is.
- **The dropped-fact check passed against both results**, and the seam worked
  as designed: `validate-plan --run` found the two results, and the sights
  worker's `conflicting` record for the discovery query reached the plan's
  register. Without `--run` the same plan reports the check unverifiable.
- **The services topic had a real dependency this time, and the figures gave it
  one.** Not the 43.7 km water gap — `longest_gap_covered_by` reports 66 shops
  and 30 food inside it, so it was read and deliberately not researched (D-35)
  — but **km 1.2 to 17.2, 16.0 km with no food, shop or water within 500 m of
  the track**, containing the day's steepest 6 km. Slice 5 concluded no service
  needed researching; the same rule, applied to the same data, found one here.
- **Research changed the plan rather than decorating it.** Kościół Pokoju's
  mapped `Apr-Oct` is wrong about November — the parish publishes
  `listopad i marzec: 9.00 - 16.30` — so believing the mapped value would have
  called the route's headline sight closed. Fort Ostróg came back
  *unschedulable* as a walk-up stop: a booked, guide-led tour with schedules
  published for April to June only.

### The two provisional assumptions this slice was the test of

- **A-02 — attractions and logistics can be researched by separate workers.**
  Held. Its falsifier was coordination problems reducing result quality, and
  none appeared: the topics shared no input, neither read the other's output,
  the two results merged without contradiction, and the only failure in the
  research step was a citation rule, not a coordination one. The spends show
  each topic doing its own work.
- **A-04 — sequential worker execution is sufficient initially.** Overtaken
  rather than confirmed, as the brief expected: both workers ran at once
  because that is what delegating twice does, and no scheduling exists.

## What the run exposed

Five things, each naming where it has to land. The first two are new fault
classes; the last three are the open questions arriving with measurements
attached.

**1. The brief asks a worker for a citation the boundary refuses.** The sights
result was **refused on its first submission** — `worker_source_ids_resolve`,
because two candidates cited `osm-attraction-1`, the discovery query whose
mapped `opening_hours` the brief handed over as a lead, while the result
carried no `Source` with that id. Two rules the project holds separately met
for the first time: procedure §5 says hand a discovered opening time over
*carrying the discovery query's source id*, and D-17 says a result's citations
resolve *within the result*. Both are right; nothing said which the worker
satisfies, so the brief asked for something the boundary rejects. The refusal
is in `events.jsonl` before the accepted save, and the worker amended its own
result — the coordinator did not repair it, because a result the coordinator
repairs is a result the boundary no longer checks. **Where it lands:** a
decision, either in docs/trip-planning/research-worker.md and procedure §5
(the worker carries the discovery query as a `Source` of its own, with status
`conflicting` where the mapped value lost) or in `save-worker-result` (ids
resolve against the run's `places/sources.json` as well as the result's own).
Not left to the worker to guess. **Owned by docs/plan/slice-6a.md, task 7**,
which states both options and the argument for each; it is there because it is
a decision nobody owned and every brief that follows §5 trips over it until it
is made, not because it is about stop time.

**2. A matched stop can name a place the run's own data says is closed when the
rider gets there.** `match-stops` gave the day's meal to **Stodoła**, node
3287073971, km 23.36, 20 m off the track, whose tags in this run's
`places.json` read `opening_hours = Mo-Th off; Fr-Sa 16:00-24:00; Su
16:00-22:00`. The assumed ride date is a Friday and the rider passes before
midday: the restaurant opens four hours later. Nothing in the chain notices —
the reach budget is distance (D-31) and the candidate weight is tags (D-32),
and neither reads `opening_hours` even where discovery retrieved it. The plan
carries the contradiction as an uncertainty and a verification task because a
person read it, not because anything checked it. **Where it lands:** a check in
`validate` comparing a matched stop's own mapped hours against the hour the day
reaches it, or a component in the match weight. It is the same class as L-06 —
a plan that passes every check and still cannot be ridden as written — and the
data to catch it was in the run before any brief was written. **Owned by
docs/plan/slice-6a.md, task 6**, which is where the single placement step
already knows both the arrival hour and the candidate's tags and merely fails
to put them together.

**3. A verified visit's fixed departures are not representable.** The plan can
say the fortress tour takes 70 minutes, the operator's own figure, but not
"only if you make the 11:00 departure". The run measured what the alternative
costs — `plans/day-1-schedule-with-visit-and-wait.json`, 8.73 h against an 8.0
h hard limit, `max_duration_exceeded` — so the condition is stated in prose and
checked by nobody. **Where it lands:** with the stop-time question
(docs/plan/slice-6a.md), as a constraint a stop can carry.

**4. The restating defect bit, exactly as the brief said it would.** Taking the
70-minute visit meant passing 128 minutes as `--stop-minutes`, of which 58 was
the rule's own derivation, so the day's schedule block reads "stated by the
caller" for a figure mostly derived. Both evaluations are in the run and the
plan says which is which in its assumptions. **Where it lands:**
docs/plan/slice-6a.md, which already owns it.

**5. The three sights worth visiting are all at the last metre of the ride.**
Kościół Pokoju is open 09:00–16:30 on the ride date and takes about 40 minutes
by its operator's figure, against a 16:45 finish — so the one sight research
verified at the end of the route does not fit after this day's riding, and
nothing in a `DayPlan` can carry a before- or after-ride activity anyway.
`propose-areas` found both its areas at the ends too (km 0.0–1.0 and km
63.0–64.651). **Where it lands:** docs/plan/slice-6a.md, the
before-and-after-ride half of the same question.

### Not a defect, recorded so it is not mistaken for one

- **Both briefs went out in two consecutive messages rather than one.** The
  workers ran concurrently as the step intends, but SKILL.md §4b says one
  message and the run did not do that. Nothing in the artifacts depends on it;
  it is in `notes.md` so the run does not read as if the step was followed
  exactly.
- **Nothing enforces that a visit stop is copied from the merged candidate
  list.** This run read `workers/merged-candidates-1.json` to build
  `plans/day-1-visit.json`, so no name or position was retyped, but a
  coordinator typing them by hand would produce the same file and no check
  would see the difference. A candidate for a later slice, not a fault of this
  one.
