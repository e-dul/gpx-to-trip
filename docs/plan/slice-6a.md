# Slice 6a — what a day's stop time may contain

**Status: closed. All eight tasks are done (D-38, D-39, D-32 extended, D-40,
D-41), and the run is `runs/20261105T150133Z-single-day`, closed `complete`
with 37 artifacts and `validate-plan` at exit 0.
Runs after docs/plan/slice-6.md and before docs/plan/slice-7.md.** A letter rather than a number because the numbers are
identity and are cited from docs/specification.md, docs/plan/engineering.md and
four other slice files; PLAN.md § Next action carries the order.

## What the slice is for

**A day's stop time has one shape and has to carry three kinds of thing.**

The defect is measured, not anticipated. `evaluate_day` takes a derived budget
or a stated one and not a derived budget plus an addition, so the slice-5 run
adding a 40-minute visit had to pass 98 minutes and the day's schedule block
then read "Stop time was stated by the caller, not derived" for a figure 58
minutes of which the rule derived. Nothing was retyped and no arithmetic is
wrong; what is lost is the provenance D-05 requires an estimate to carry, and
no check sees it because every check recomputes the budget from the plan's own
stops. The function's own docstring records it for whoever edits it.

Three sides of one question, filed in three places on purpose so a later
session meets it whichever way it comes:

- docs/specification.md §6, *What may a day's stop time contain?*
- docs/plan/engineering.md § *What a day's stop time may contain* — a stop at
  the very start or end of a route is a before- or after-ride activity rather
  than a break in the day.
- docs/plan/slice-5.md § *What the run exposed* — the measurement above.

Whichever slice took one had to read all three. This is that slice.

**And it takes two faults slice 6's run measured**, because both live in the
five hundred lines this slice rewrites anyway. They are tasks 6 and 7 below;
docs/plan/slice-6.md § *What the run exposed* has the measurements. The second
is not about stop time at all and is here because it is a one-line decision
nobody owns and every brief that follows procedure §5 trips over it until it is
made.

## Why it comes before the rider drives a run

Slice 6 exists to produce more researched visits — two workers, two purposes,
a deep bound for the sights. Slice 7 then puts a rider in the run who can ask
for one. Every such day restates its whole stop budget as stated, so the figure
a reader most wants the derivation of is the figure that loses it, and the
frequency rises with each of the next two slices rather than falling.

It also needs what slice 6 produces. The matching step below weighs what
research established about a candidate, and before the OSM-keyed merge there is
nothing to weigh: a worker's finding joins to a discovered place by name.

And the half of this question that is blocked waits on slice 7 rather than on
this slice — the two-minute stop needs the staged funnel's shallow pass and a
rider to react to it, which is docs/plan/slice-8a.md. The deterministic half
could ship alone, which docs/plan/engineering.md says in those words.

## The tasks

**1. A derived budget takes a named addition and says which part came from
where.** *Built, as D-38.* `evaluate-day --stop-addition <file>`, repeatable,
reads the day's additions from the stop documents they are stated in — the same
documents `assemble-day --stops` takes, so the minutes are stated once rather
than retyped into a total, and the day's stop time covers the stops it holds by
construction. The response carries `stop_budget_minutes`,
`stop_addition_minutes` and the `stop_time_h` they sum to, and
`assumptions.stop_budget` is untouched. A stop with no note is refused: minutes
with nothing behind them are what the mode exists to prevent. `assemble-day`'s
`stop_time_disagrees_with_schedule` now names the additions whose stops are
missing, because that is a different fix from re-evaluating the day. `evaluate_day` gains the third mode it does not have: a `StopPlan`
plus additions, each named, each carrying what placed it. The day's
`stop_budget` assumptions survive — counted hours, counted ascent, the
excluded tail, the rounding — and the addition sits beside them rather than
replacing them. A caller who states a whole budget still overrides, because a
caller who states one has decided; what stops being the only way to add
anything is that override.

**2. A stop with no riding after it is not a break in the day.** *Built, as
D-39.* `schedule.ride_position` is the one rule — the day's own span, 100 m of
tolerance for D-07 — and `evaluate-day`, `assemble-day` and `validate-plan` all
call it, so no two of them can classify a stop differently. The time goes to
`off_ride_time_h`, a figure of its own: outside `riding_day_h`, which is what
`max_day_duration_h` now bounds, and inside `total_time_h`. The narrowing is
stated rather than silent (`day_limit_excludes_off_ride_time`, and
`off_ride_time_passes_the_day_limit` where the riding day fits and the whole
day does not). Arrival times survive: `riding_start_time` moves back by a
before-ride activity, `finish_time` is the end of the riding day, and
`day_end_time` is when the rider is free. A-12 went in with it — the rest rule
can never place a break outside the ride, and `derived_stop_outside_the_ride`
says so out loud if it ever does. The honest
boundary is not a distance but whether any riding follows, which makes it
checkable from the plan's own figures. Where the time goes is the decision: the
candidate shape is a figure of its own beside riding, stops and buffer, because
`max_day_duration_h` is a limit on the day the rider rides. It must not vanish
— an activity outside the ride is still time the rider spends — and it must not
quietly remove the arrival time an opening hour is checked against: the church
closing at 16:30 bounds the visit whether its minutes sit inside the ride or
after it.

A-12 is decided with it rather than after it. The rest rule already excludes
the final hour of riding from the budget it derives, for the same reason a stop
beyond the last metre is not a break; bolting one onto the other would leave
two rules disagreeing about the same edge.

**3. Research becomes a weight component, not reach.** *Built, as a
`researched` +0.5 component in D-32.* The join is the OSM reference alone
(D-37), read from the run's newest `workers/merged-candidates-<n>.json` by
`research.researched`, and a candidate counts when a worker's finding about it
cites at least one source — a claim with no record behind it established
nothing checkable. `match-stops --research` and `propose-areas` both read it, so
the component reaches both places a candidate is weighed rather than one.
Admissibility is untouched: it is the unweighted cost, and a researched café
three kilometres off-route is still three kilometres off-route. The component
says research *happened*, never that it was favourable — a finding that a fort
is an unschedulable ruin weighs the same as one that it opens at nine, which no
tool can tell apart, so declining a place research ruled out stays the
coordinator's judgement and procedure §6 and the skill now say so. What the
figure 0.5 should be is slice 8's question, like every other weight. A candidate the workers
established something about should order the candidates within reach and must
not become reachable: admissibility stays on the unweighted cost, the same
argument D-32 already makes for the tag weight — letting a weight buy reach
would make the budget mean something different for a place carrying more of
them. So it is one more component beside `named`, `documented` and
`contactable`, and a researched café three kilometres off-route is still three
kilometres off-route.

**4. One step places a stop against all three criteria.** *Built, as D-40.*
`match-stops` places every stop of the day in one call and each one carries a
`StopPlacement`: the position it was placed from, the reach cost, the budget,
whether the cost is inside it, the weighted cost the choice was made on, the
weight with its components, and how many candidates were in reach. A stop a
decision placed — a researched visit, something the rider asked for — goes in
through `--stop <file>`, the same document `assemble-day --stops` takes, and
keeps the place the decision named: its cost and weight are *reported*, not
re-ranked, because a worker can establish what no tag says. A cost over the
budget is a warning and the stop stands; a stop naming no OSM reference the run
discovered has an unknown cost and weight rather than a zero one. The skill no
longer tells the coordinator to apply the comparison by hand, which is what
task 4 was for. Position from the
riding time, reach cost in metres, and the weight that now knows what research
established — `min(reach_cost_m / weight)` inside the budget, with the research
component inside the weight. Today the three are in three places: the rule
places a position, `match-stops` resolves it on geometry alone, and a
researched visit is chosen by hand and enters as a stop document. The single
step is what makes the choice inspectable and the arithmetic happen once.

The research plan slice 6 writes is what makes this honest in the other
direction: the derived stop positions exist before research runs, since
`plan_stops` needs only the day's distance, ascent and speed model, all fixed
once the stages are chosen. So a topic can carry the breaks its candidates are
in reach of, and procedure §5's "research a service only where the day turns on
it" becomes a reach test over a measured gap rather than the agent's eye.

**5. Settle where a stop lives, while rewriting it.** *Built, with task 4, and
recorded in D-40 and docs/development.md § The package.* Placement is `stops`:
the primitives that were in `places` and the prose and issue builders that were
in `day`, which `day` is now free of — it is the span module. Candidate
weighting stays in `places`, which the density rule reads as well and which
would otherwise import `stops` back; so does what a place is called, which
`research` reads. The larger question, whether `places` is one module or three,
is unchanged and still waits for the window between slices 8 and 9. Stop
matching was 206
lines in `places` and 294 in `day`, on a line the dependency order drew rather
than the concern, and candidate weighting is a concept two consumers need and
neither owns. docs/plan/engineering.md § *Code structure* has the measurement
and the arithmetic of what a split would buy. It goes here because this slice
rewrites those same five hundred lines: settling it while rewriting them is
nearly free, and doing it separately means touching them twice. The larger
question — whether `places` is one module or three — is not this slice's and
waits for the window between slices 8 and 9.

**6. A matched stop is checked against the hours the run already holds.**
*Built, inside D-40.* The weight took it, as this task preferred: a candidate
whose own mapped `opening_hours` say it is shut at the hour the day reaches it
carries `shut_on_arrival`, the one weight component that subtracts, so an open
place orders ahead of a shut one inside the same budget and reach is untouched.
The arrival comes from the day's own figures and `--date`; the reader is
`hours`, which gives up on the syntax it does not implement, so unknown covers
an absent value, an unreadable one, a missing date and a stop with no derived
arrival, and none of them is a closure. A mapped closure is half a weight and
`stop_place_mapped_shut_on_arrival`, a warning, because the value is
crowd-sourced — this run's own `Apr-Oct` was wrong about November. The
`validate` check went in **as well as** the weight, not instead of it: the
weight orders candidates and cannot help a stop whose only reachable place is
shut, so `stop_hours_allow_the_arrival` reports that on the finished plan off
the placement record, counting the unknowns rather than passing silently.
Slice 6's run gave the day's meal to a restaurant whose own tags in that run's
`places.json` read `opening_hours = Mo-Th off; Fr-Sa 16:00-24:00; Su
16:00-22:00`: on the ride date the rider passed it before midday and it opened
at 16:00. The reach budget is distance (D-31) and the candidate weight is tags
(D-32), and neither reads `opening_hours` even where discovery retrieved it, so
nothing in the chain noticed. A person did.

This belongs to the single placement step, not beside it. The step already
knows the hour the day reaches a stop — that is what task 2 keeps unchanged for
a stop outside the riding day — and it already reads the candidate's tags for
the weight. What it does not do is put the two together.

**What the check reads, and what it must not do.** `opening_hours` is
crowd-sourced and often absent, so a missing value is unknown and never a
closure: a candidate with no mapped hours stays admissible and is reported as
unknown, which is the normal case. A candidate whose mapped hours **say** it is
shut at the hour the day arrives is the case worth acting on, and there are two
honest shapes for it — a component in the weight, so an open place outranks a
shut one inside the same budget, or a check in `validate` that reports the
contradiction on the finished plan. Prefer the weight, because it changes the
stop rather than annotating it, and add the check as well if the weight cannot
express "shut" without inventing a number for "unknown".

Either way the mapped value stays a **lead**: this is not verification, it is
the run refusing to contradict data it already holds (D-11, D-29). A stop whose
place is open by its mapped hours is still unverified, and
`claims_verified_or_leads` still says so.

**7. The citation rule a brief and the boundary disagree about, settled.**
*Built, as D-41: the second option.* `save-worker-result` resolves a cited id
against the run's own `places/sources.json` as well as the result's sources,
copies what it finds into the saved result verbatim, and names the ids with
`worker_citation_resolved_from_the_run`. So the result stays self-contained —
which is the one real argument for the first option — without a worker
retyping a register the brief just handed it, and a worker's own record of the
same id still wins, which is how it says the mapped value lost to the operator.
The deciding argument and the rejected option are in docs/specification.md
beside D-17. Slice 6's sights result was refused on its first submission:
`worker_source_ids_resolve`, because two candidates cited the discovery query
whose mapped `opening_hours` the brief had handed over as a lead, and the
result carried no `Source` with that id. Procedure §5 requires the brief to
hand a discovered opening time over *carrying the discovery query's source id*;
D-17 requires a result's citations to resolve *within the result*. Both are
right, nothing said which the worker satisfies, and the worker amended its own
result to get past it.

Two ways to settle it, and the slice picks one rather than leaving it to the
worker:

- the worker carries the discovery query as a `Source` of its own, with the
  same id and status `conflicting` where the mapped value lost to the operator
  — stated in docs/trip-planning/research-worker.md and procedure §5; or
- `save-worker-result` resolves a citation against the run's own
  `places/sources.json` as well as the result's sources, so handing over a
  source id handed over its record too.

The second is less to ask of a worker and puts the rule where it is enforced;
the first keeps `WorkerResult` self-contained, which is what D-17 was written
for. Whichever is chosen, the deciding argument goes in the specification
beside D-17, and the loser is recorded as rejected so it is not re-proposed.

**8. Run the slice**, same day, same request, same track. *Done:
`runs/20261105T150133Z-single-day`, `example/request.single-day.json`,
`example/single-day.gpx`, ride date Friday 2026-11-06.*

## Done when, all observable in the closed run

- **A day with a researched visit carries both the derivation and the
  addition.** The plan shows A-12's counted hours and ascent, the derived
  total, and the visit as a named addition with what placed it — and a reader
  can see which minutes came from the rule without opening an earlier schedule
  response.
- **A stop with no riding after it is outside the riding day's budget**, is
  still counted as time the rider spends, and the arrival time its opening
  hours were checked against is unchanged.
- **One call places every stop**, and the plan records the cost, the weight and
  the weight's components for each — including the research component, so a
  stop taken because research established something says so.
- **A researched place did not buy reach.** Demonstrable from a case in the
  run, or stated as not exercised on this route, which is a real answer.
- **No stop in the plan names a place the run's own data says is shut when the
  rider arrives**, and a stop whose hours are unmapped is reported as unknown
  rather than treated as either open or shut. Where the route offers no such
  case, the run says the rule was not exercised instead of implying it passed.
- **A brief can hand over a discovery source id without the result being
  refused for it**, and the run shows a lead citing where the lead came from.
  The refusal that opened this is in slice 6's run; this run has no equivalent
  one.
- `validate-plan` exits `0`, the run closes `complete`, and
  docs/specification.md §6's *What may a day's stop time contain?* is answered
  with a `D-` entry rather than still open.

## Deliberately not in this slice

- **The two-minute cheap stop and the staged research funnel** —
  docs/plan/slice-8a.md. Its stage 4 is a rider reacting to a narrowed set,
  which waits on slice 7, and its two thresholds are figures fitted to one
  route, which waits on slice 8.
- **Tuning the reach budget, the cost weights or the candidate weights.** This
  slice adds a component and a mode; what the figures should be is slice 8's
  question, and tuning them on the one route they were fitted to would encode
  that fit twice.
- **Whether `places` is one module or three.** The window for that is between
  slices 8 and 9.
- Multi-day and `propose-stages`, still blocked on detour costing.
- Daylight, `render-report`, and the audit pass.

## What it hands the slices after it

docs/plan/slice-7.md gets a day whose figures keep their provenance when the
rider asks for a visit mid-run, which is the first run where someone can.
docs/plan/slice-8a.md gets the cost threshold and the weight it selects cheap
stops with, as one step rather than three — and, from task 6, a weight that
already knows the difference between a place with no mapped hours and one
mapped as shut, which is the distinction a shallow pass over hundreds of cheap
candidates has to make without spending a retrieval on any of them.

## What the run established

`runs/20261105T150133Z-single-day`, closed `complete`, 37 artifacts,
`validate-plan` exit 0 with 13 of 16 checks passed and three warnings, all
three carried in the plan. Same request, same track and the same discovery
counts as the slice-6 run (113 food, 5 water, 141 supplies, 498 rest, 406
attraction over 7 Overpass queries, none cached). The run directory is not
tracked, so what the slice rests on is copied here.

**A day's stop time carries both halves, and the visit sits outside the riding
day.** 58 minutes derived by the rest rule from this day's own 3.88 counted
hours and 751 m of counted ascent, plus one named 40-minute addition for the
cathedral visit — `stop_budget_minutes: 58`, `stop_addition_minutes: 40`, and
`assumptions.stop_budget` still carrying the derivation (D-38). The visit is at
km 64.651, the end of the ride, so its minutes went to `off_ride_time_h: 0.667`
outside the 6.60 h riding day the 8 h limit was checked against, with
`day_limit_excludes_off_ride_time` stating the narrowing and `day_end_time`
16:15 against a `finish_time` of 15:35 (D-39). No figure had to be restated as
stated by the caller, which is the defect slices 5 and 6 both met.

**One call placed every stop, and the plan holds the figures.** Three
rule-placed breaks all took a discovered place — a roofed shelter at km 10.54
(cost 163 m, weight 1.5, 5 candidates in reach), Restauracja "Koniuszy" at km
23.26 (315 m, 2.0 named+researched, 12 in reach) and Bielawa Plac Kościelny at
km 38.28 (481 m, 2.5, 38 in reach) — and the researched visit went through the
same call as a decided stop (921 m of the same 1000 m budget, reported rather
than ranked, 40 minutes untouched). None stayed a position, so no search block
arose on this route. Every one carries its `placement`, so the plan and the
report state the cost, the budget, the weighted cost, the weight's components
and the candidates in reach without recomputing anything (D-40).

**A researched place bought no reach.** The `researched` component appears on
two of the four stops and in both cases on a candidate already inside the
budget. Not exercised the other way: no case arose on this route where
research would have had to reach further, which is a real answer rather than a
demonstration.

**The hours rule was exercised and did not decide.** Of the twelve food and
supplies candidates in reach of the 11:14 meal break, two carry mapped hours
the reader finds shut at that hour (`Mo off; Tu-Th 14:00-20:00; Fr-Sa
13:00-22:00` and `Mo-Th off; Fr-Sa 16:00-24:00; Su 16:00-22:00` — the second is
the value slice 6's run gave the day's meal to), two it finds open and eight
are unknown. The cheapest candidate carries no hours at all, so it won on cost
either way: the component ordered the shut ones behind without changing the
choice. Where the rule did bite is the cathedral the plan takes: its mapped
`10:00-12:00,15:30-17:45` reads shut at the 14:50 arrival while the parish's
own page says 10:00–17:45 continuous, so `stop_place_mapped_shut_on_arrival`
and `stop_hours_allow_the_arrival` both fired, the operator won, and the
disagreement is in the day's uncertainties and the report's checklist rather
than dropped. Unknown behaved as unknown throughout: three of the four stops
report `unknown` and none of them was read as either open or shut.

**A brief handed over a discovery source id and nothing was refused.** Both
worker results cited the discovery query ids their briefs handed them — the
services result `osm-food-1` and `osm-supplies-1`, the sights result
`osm-attraction-1` — carried no `Source` of their own for them, and saved on
first submission with `worker_citation_resolved_from_the_run`, each record
copied into the saved result (D-41). Slice 6's run refused the equivalent
submission and the worker amended its own result to get past it. Nothing was
amended here.

**What research was worth, measured again.** Sights spent 12 of 12 retrievals
and settled four things that changed the plan: Twierdza Srebrna Góra is open on
the ride date but guided-only at fixed times and costs about 2 h 15 min, so it
is named as out of the day rather than scheduled; Fort Ostróg runs April to
June only and is not scheduled at all; Kościół Pokoju is open in November and
its own mapped `Apr-Oct` hours were wrong, the same tag being wrong about the
same month as in slice 6; and the cathedral's Mass times for the ride date
itself are published and clear of the arrival. Services spent 4 of 5 and
settled nothing: no operator publication exists for the day's only meal
candidate, so day 1 is `provisional` with that in its `uncertainties` (D-15).
Neither topic borrowed from the other.

## What the run exposed

Four things, two of them defects in code this slice wrote, both fixed inside
the run with a regression test each. Both are the kind only a run finds: the
whole suite passed before and after, because a test written from the same
assumption as the code shares its error.

- **A decided stop's join does not belong in `source_ids`.** Joining on an OSM
  reference there put `osm-way-257204676` among the stop's citations and
  `validate-plan` failed `source_ids_resolve` — correctly, because a place
  reference is not a source record. The join now reads `osm_type` and `osm_id`
  on the stop document, the pair a `Candidate` already carries, and
  `assemble-day` and `evaluate-day --stop-addition` drop them as schedule-only
  fields. **Landed:** D-40, `stops._decided_place`, `assemble`, and the skill
  and QuickStart lines that told a planner to use `source_ids`.
- **An arrival that ignores the day's earlier breaks is the wrong hour.** The
  decided stop's hours were read at 13:52, the riding time alone, rather than
  at the 14:50 the rider reaches the end of a day holding 58 minutes of breaks.
  On another value that is a different verdict. **Landed:** D-40 and
  `stops._decided_arrival`, which now counts every stop earlier in the day.
- **A draft left in `workers/` is counted as a research plan.** The version
  counter globs `research-plan-*.json`, so a draft document sitting there made
  the first saved plan come out as version 2 with no version 1 behind it. The
  run holds `research-plan-1.json` only because the draft and that artifact
  were deleted and the plan re-saved from outside the run. **Open:** either the
  counter matches the names the tool itself writes, or `save-research-plan`
  refuses a run whose `workers/` holds a document it did not write. Nothing
  about it is enforced today.
- **A brief asked both workers to run a command neither can run.** Both briefs
  said to check the result against `uv run gpx-to-trip schema --model
  worker-result`; `research-sights` and `research-services` have no shell tool,
  so both read the models in `src/` instead and said so. **Open:** either the
  worker definitions get the schema in their own context, or the skill stops
  telling a brief to ask for it.
