# Specification: Validation and the report

What a check reads, a verdict, and what a report says and how precisely. The
requirements, assumptions and open questions every topic reads, and the index
of decisions, are in [index.md](index.md).

### D-16 — The report's §9 obligations are carried by a template, and audited

The experimental notice, the source register, the preparation and verification
checklist, and the per-statement provenance classes are emitted from a report
template rather than reproduced by the agent, so none of them depends on the
agent remembering it. Whether the resulting plan and report make sense *to a
rider* is then a delegated audit pass, not a deterministic check.

Reason: these four obligations are not decidable from the plan's own data —
whether a notice reads prominently, or a trip reads as sensible, is judgement.
A check can confirm a template was filled; only a reader can confirm it
communicates. Splitting them this way keeps the mechanical half enforceable and
names the other half as judgement rather than leaving it to whoever writes the
report.

Status: `save-report` writes the template -- the notice, the section headings
and a header naming the plan version and stating its granularity (places,
areas, positions; an area-level plan says it is a proposition to refine), with
*To refine with the rider* added where the plan holds an area -- and the agent
fills the prose; the
audit pass is a later slice. Until it exists, whether the report communicates
rests on the agent following procedure §9.

### D-28 — A check reads recorded data; whether a plan covered enough is judgement

A check in `validate` compares recorded fields against each other or against a
named run artifact. It never asks whether the work behind them was adequate.
Three conditions, all required: both sides recorded, decidable offline without
a model, and one fixed severity. The diagnostic is that **a check needing a
list of exceptions to stay correct is a quality judgement wearing a check's
clothes**.

This settles §6's question about what a check can say about what a plan left
out. The answer is almost nothing, and the reason is docs/vision.md's own
division: validity is deterministic and never negotiable, quality is judgement
carried out as a step someone performs and records. A plan omitting a category
is legitimate on a short day where no rest stop was placed at all, legitimate
where the rider wanted only resupply, and a defect where neither is true — and
no deterministic check can tell the three apart from the plan's own figures.

**So the obligation moves to the tools, not away from the problem.** A tool
makes the omission legible in fields, and the model reasons over it and is
accountable for the reasoning (R-05, and procedure §8's statement that the
checks do not confirm a plan agrees with the world). `StopSearch` is the
pattern already built: the categories a stop's kind admits and this run
searched, the ones it did not, the radius each was discovered within, and the
nearest candidate of each in or out of reach. A reader — human or model — can
see what was not looked for. Nothing in the record claims that silence is
acceptable.

One check class does generalise, because both its sides are data and it needs
no exceptions: **nothing recorded in a run artifact is silently absent from
the plan.** A worker result carrying unsuccessful searches against a plan
carrying none is a dropped fact, and dropping it is how R-05's "research that
failed or conflicted stays visible" fails in practice. Severity `warn`, since
a plan may legitimately carry fewer claims than were researched; what it may
not do is carry fewer *failures*.

Built as `worker_findings_reach_the_plan`. Two forms, both exact: a worker
source with status `conflicting` whose id is not in the plan's register, and
unsuccessful searches recorded against a plan carrying no uncertainty, open
question or verification task anywhere. **And the seam it opens, decided
once:** `validate_plan` is given the worker results by the caller rather than
reading them, so the package keeps off the filesystem; the cli loads
`workers/` for `--run` and takes `--worker-result` otherwise. With none passed
the check is **unverifiable**, in the shape of `max_ascent_unverifiable` —
silently passing would assert an agreement nobody looked for, which is D-04's
rule applied to a check.

Rejected with it, and recorded so they are not re-proposed: a check that the
plan states which categories were discovered, a check that a researched
candidate declares its misses, a check that a requested constraint was
addressed, and a check that an uncertainty names what would resolve it. Each
reads intent, and each needed exceptions for a short day, a narrowed request,
or research deliberately switched off.

And no waiver flag on the plan. A plan that marks its own omission as
mitigated is a self-report no check can contradict. Scope belongs on the
request, where the rider put it — which is what §6's post-request input
question now also blocks.

### D-34 — A derived figure is rounded to the precision the rule has, and says what it is

A derived stop's `duration_min` is rounded to the minute and its position to
the metre, and its note states what the duration is: a share of a budget
divided between the breaks that share it, or the rest model's meal, which
sits beside the budget (A-12).

**Why it is not cosmetic.** `duration_min: 13.785585942258145` was `27.571 /
2` — what the budget had left after the meal took its 30 (as A-12 read before
2026-11-19), split between two rest stops. Fourteen digits assert a care about the length that nothing in the
rule has, and a rider reads it as a recommendation for this break at this
place. The figure is a remainder, and the plan has to say so.

**The day's stop time is what its stops take.** Rounding each stop and leaving
the day's budget at the unrounded figure would put a day at odds with the
breaks inside it, and every check recomputes the budget from the stops
(`hard_limits_respected`). So `total_minutes` is the sum of the rounded stops
— 58 on the single-day route — while `derived_total_minutes` (57.571) and
`rounding_min` (+0.429) keep the rule's own derivation checkable against the
parameters that produced it.

**A break that rounds to nothing is reported, not dropped.** A budget too
small to divide that many ways is a finding — `rest_stops_rounded_away`,
`meal_stops_rounded_away`, severity `warning` — because a break the budget did
owe disappearing without a word is the shape of fault this project exists to
avoid.

**Only derived figures.** A measurement is not rounded for presentation: a
distance, an ascent and a riding time carry the precision of the arithmetic
that produced them, and a day's schedule still reports them in full. The
rounding here is of figures the rule *chose*, where the digits claim a
decision that was never made.

### D-35 — A report says what the run did, not what the code does

Two reports were written by the code's own shape rather than by what the run
found, and both misled a reader of slice 4's closed run.

**A gap in one category is not a gap in everything.** The day warned about
43.7 km with no water from km 19.7 to 63.4 while the rider passed 26 shops
within 300 m of the track at km 38.2, several with recorded opening hours,
because the finding never cross-referenced the other categories. So a reported
gap now carries `longest_gap_covered_by` — every other searched category with
candidates inside the stretch, its count, and the one of them nearest the
*track* — and `longest_gap_unknown_categories`, the categories whose own query
failed and are therefore unknown inside it rather than empty (D-04). The
warning says it in prose too, and where nothing covers the stretch it says
that instead of leaving the silence to be read as emptiness.

On the slice-4 route the water gap now reads: rest 235 (nearest km 32.6, on
the track), attraction 115, supplies 66 (nearest km 58.9 at 10 m off), food 30.
Every covering category is listed rather than the largest few, because a cap
by count is exactly what would drop the one that matters — food or supplies
for a gap in water.

The nearest candidate is the one nearest the track, not the one nearest a
point inside the gap: a gap has no reference position, and what a rider can
act on is how far off the route the closest of them is.

**Water's cover is its answer** (amended 2026-11-18, slice 8b decision 9).
Route 2 (`20261118T111127Z`) reported a 95.7 km water gap from its one water
place, a tap at km 0.5 mapped as out of order, while 52 supplies and 32 food
places stood inside it. Water is now one row of its own, `water` beside
`categories` in the pass and the response: `answered_from` the sources it was
answered from — `supplies`, `food`, and `water` points once fetched (D-84) —
the `longest_gap` over their union, `unknown_categories` for a source that
failed or was not searched, and `water_points`, the taps' status. The message
reads *Water: from supplies and food, longest gap 23.4 km, water points not
searched* on route 2. Water points keep their count and have no gap of their
own; `long_service_gap` for water is the row's. Which stretch the row leaves
thin enough to research `water_available` on is the agent's judgement
(procedure §5); a route with no shops is what a later trigger fetches water
points for.

**And the summary reaches the artifact, not only the response.** The slice-5
run exposed this: the pass's own places document carried radius, status and
found per category and no gap at all, while `events.jsonl` records an issue's code
without its detail — so a reader opening a closed run could see that
`long_service_gap` had fired and not what covered the stretch. The artifact now
carries the same per-category summary the response does, gaps included.
Recomputing it from the places is doing the work again rather than reading what
the run established, which is the argument that already keeps an unmatched
stop's whole search (D-25) and the density rule's rejected windows (D-27).

**A source register row is prose a rider can act on.** "OpenStreetMap food
data near the route" came from a format string while `CATEGORIES` already
carried a description of every category that nothing read. The row is now
built from it: *"Restaurants, cafes, bars, pubs and takeaways, within 1.2 km of
the route (OpenStreetMap)"*, and the `claim` from the same description, so the
OpenStreetMap rows read like the research rows beside them.

A description stays an **enumeration** of what the tags select. A caveat
inside it would read as part of what was searched for, and the caveats belong
to the source's `limitations`, where a reader looks for them and where the
Open Database License attribution and "presence is not verification" already
sit.

### D-56 — A plan names what it answers, and validation reads it back

A plan version's row names the request record it answers and the
`stop-candidates` version its stops answer, ahead of the day documents. `save-plan`
takes both by flag, defaulting to the run's newest, and refuses three things: a
run with no request record, a draft whose `request` differs from the record — a
copy that differs is a retyped figure — and candidates resolved against a
different request version than the plan answers.

- **What the run holds is filled, not retyped** (amended 2026-11-16, slice 8):
  a draft with no `request` takes the record's, and every source id a day
  cites, or a worker marked `conflicting` (D-28), that the draft's `sources`
  lack is copied from the run's discovery registers and saved worker results
  (`sources_filled`). An id the run does
  not hold stays missing, so `source_ids_resolve` still fails on it. Slice 7f's
  closing run and both runs of slice 8 merged both into the draft by script.

- **A stop names the candidate it answers** (`PlannedStop.candidate_id`), and
  a line no stop answers is in `Plan.unresolved_stops` with a reason. The join
  is the id, never a name.
- **`request_reaches_the_plan`** fails when a mandatory stop was never resolved,
  when a resolved line is neither a stop nor unresolved, or when the plan names
  an id the candidates do not hold; a candidate in both warns. A plan that names
  no candidates version answered none. Whether a stop sits where its candidate
  resolved is §6's (slice 7e (docs/plan/history.md) task 15), not this check's.
- **`plan_inputs_are_current`** walks the plan's `derived_from` transitively
  and warns on every document a later revision supersedes, naming the newest:
  a plan answering `request-record-v1` when the run holds `-v2` answers a
  request the rider has since changed. It reads the rows' `supersedes`, so it
  needs no clock and is not a freshness policy (D-45). A document reached only
  through the revision that replaced it is not stale — a revision derives from
  the version it revises — and its own inputs are still walked (slice 7e run 2). Re-running the steps
  from the earliest superseded document is the agent's call (§10).
- **Both checks read the plan's own row**, not the run's newest documents, and
  report themselves unverifiable when there is no run or the plan is not one
  of its documents.

Reason: nothing checked that a plan answered its request — three of pass 2's
named places reached the plan because the coordinator recognised them — and a
request the rider corrected left every plan built on the earlier version
looking current. The derivation chain 7d built (D-43 to D-45) already holds
both facts; this reads them.

Rejected: matching plan stops to request lines by name; reading the
newest candidates at validation, which checks a plan against a document it never
claimed to answer; and a supersession that fails, since only §10 can say
whether a revision changes the plan.

### D-66 — A validation verdict is a run document, bound to the plan version it checked

`validate-plan` with `--run`, on a plan version the run saved, writes its
verdict as `validation/validation-<NNN>.json`: the plan's path, the overall
status and every check. Its row's `derived_from` names that plan version, which
is the binding. A verdict that cannot be bound — `--run` names a plan the run
did not save, or the run is closed — is `validation_not_recorded` (warning),
and the verdict stays in the response. Without `--run` the call is exploratory
and records nothing, as any calculation tool's does.

`save-report` reads the newest verdict bound to the plan version it names. None,
or one whose status is neither `pass` nor `warn`, is `report_plan_unvalidated`
(warning); a verdict that covers the plan joins the report's `derived_from`.

Reason: a verdict lived only in the response, and `save-report` took the run's
newest plan without asking whether it was validated, so a report could name a
plan whose checks never ran, or ran on an earlier version (FLW-08/09, external
review of 2026-11-08).

**The package is 0.3.1** with it: a run records verdicts, and a reader of one
written by 0.3.0 must not read their absence as a plan never validated.

Rejected: refusing the report (an unvalidated report still serves the rider,
and the warning says what is missing); naming the verdict
`validation-v<N>.json` after the plan (a document's number is its call, and the
plan version is in the row, as for every other derived document); reading the
verdict off `events.jsonl` (the event records the call, not which version it
checked).
