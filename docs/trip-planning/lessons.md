# Planning lessons

What real planning runs have taught us about producing a good plan, as opposed
to a valid one.

A lesson arrives here by being noticed during a run, recorded with
`append-note --phase lesson`, and then promoted into this file by a person.
Promotion is deliberate: a run's notes are one observation, and an observation
is not yet a rule. Nothing reads this file automatically.

Each lesson says where it has to end up to take effect:

- **A check**, when it can be decided from the plan's own data. It becomes a
  deterministic check in `validate`, and the specification records it.
- **A procedure step**, when it needs judgement. It becomes a step in
  docs/trip-planning/procedure.md the agent has to carry out.
- **Open**, when neither is settled yet.

Runtime preference memory — inferring preferences from feedback and carrying
them between trips — is a separate, deferred capability
(docs/plan/future.md, V1.1). Until
it exists, this file is how a lesson survives a run.

## L-01 — A plan of sound days is not a sound trip

Every per-day check can pass while the trip makes no sense as a journey: a
stretch of the track in no day at all, or the same stretch in two, produces
days that are each internally consistent.

Landed as a check: `trip_is_continuous` in `validate`, required by R-01. Gaps
and overlaps between consecutive days fail; a first day that does not start at
the route start warns.

## L-02 — The shape of the trip needs its own judgement

Continuity is necessary but not sufficient. A continuous, limit-respecting plan
can still be a bad trip: the hardest day last, every point of interest on one
day and none on the next, an overnight area chosen for its distance alone.
Whether the days make sense *as a sequence* cannot be decided from the plan's
own numbers.

Landed as a procedure step: review the trip as a whole before validating, and
record the assessment. See docs/trip-planning/procedure.md §7.

## L-03 — Repeated lookups along a track are the expensive part

Deterministic recalculation is cheap and reproducible; researching points along
the route is neither. If replanning becomes slow or costly, the figures in each
run's `events.jsonl` show where the time actually went.

Landed in `overpass_cache` (D-20), with a per-query event in the run log
(D-21) because a single `tool_call` record cannot say what any one of a
category's chunks cost. Built once a run demonstrated the need, which is what
this lesson asked for: having the design settled was not the same as having the
evidence.

The figures, which are a budget rather than a constant: 54 s per category over
65 km, reproduced across two slice-3 runs, and 67 s for the same category on
the same track on the day the cache was built. The duration is endpoint load,
not route size, so the number to reason from is whatever the run's own
`overpass_query` events say. A hit on that answer took 1.5 ms and carried the
age of what it served, so a cached answer is never reported as newly
retrieved.

Updated 2026-11-11: the 54 s was mostly the endpoint and the regex filter, not
the route. On `ovp.dresel.systems` with exact filters (D-51) and the query
floor (D-52), benches put a category at 3–45 s and a typical five-category
pass at about 90 s — an estimate until a cold run's events confirm it
(docs/plan/engineering.md § *Query cost*).

## L-04 — An empty answer from a loaded server is not a negative result

`find-places-along-route` distinguishes `found: 0` (nothing matched within the
radius searched) from `found: null` (the query failed), and that distinction is
the whole basis for "nothing found is not nothing there". A public Overpass
instance at capacity collapses it: it answers HTTP 200 with an empty element
list and no remark, so a dropped result is written into the run as evidence
that the route has nothing. Observed on one route at one radius, 11 minutes
after two calls that each returned hundreds of candidates.

Landed in `overpass.fetch`: an empty answer is re-queried once before it is
believed, and whichever attempt found something wins. A zero that survives the
second query is reported as a zero, so a route that really has no water still
reports none; if the second attempt fails, the first empty answer stands and
the caller reports a count nothing could confirm rather than losing the
category.

The deeper point is not fixed and may not be fixable from the response alone:
nothing in an empty body distinguishes a true zero from a dropped one, so the
retry raises the cost of the false negative without eliminating it.

## L-05 — A query shape can be wrong and every check still pass

`around:` with a list of coordinates — the documented linestring form — is
accepted by `overpass-api.de` and matches nothing. The whole first 50 km of a
route reported no attractions through two successful runs, and every figure
derived from that was internally consistent: the gap was measured, binned,
reported as a warning, and would have shaped a stage boundary. A reader who
knew the area caught it; no check could, because the project has no second
source to disagree with the first.

Landed in `overpass.build_query`: one `around` per vertex, unioned, which is
the form that answers, with the geometry thinned per category to 0.75 of its
own radius so a wide search does not pay for vertices it cannot use. A test
asserts no statement ever carries more than one coordinate pair.

What stays open is the class of fault, not this instance. A retrieval that
returns a plausible, wrong answer is invisible to deterministic checking of the
plan against itself, which is what §8 does and all it does. The protections
available are cheap ones: a sanity probe whose answer is known, or a figure a
person can recognise as wrong.

## L-06 — A day can fit its limits and still be unridable

A plan ending its ride about 15:38 on 3 November at 50.8°N passes every check
and uses 7.3 of its 8 permitted hours, and nothing in it can say whether that
is before dusk. Riding time, stops and buffer are all modelled; the light is
not, so nothing in the plan or the checks notices.

The figure to ask the question of is when riding ends, not when the day ends,
which is L-07 below. The first report written on this plan asked it of the day's
16:17 finish and told the rider the last stretch would be ridden in the dark,
when riding had been over for 39 minutes. A daylight check that read
`finish_time` would inherit that mistake, so the two lessons have to be read
together.

Open. The options and what each would cost are under *Daylight* in
docs/plan/engineering.md, and the choice between them has to be made before
anything is built: a check in `validate` or a field on the request changes what
counts as a feasible day, while a stated non-goal leaves it with the rider. A
report cannot carry this on its own, because a report is written after the
figures are fixed and this decides which figures are acceptable.

## L-07 — `finish_time` is not when the rider stops riding

A day's schedule records one `finish_time` covering riding, stops and buffer —
every variant day `propose-stages` computes carries it since slice 7e. Before
D-39, a stop placed at the route's end — a museum or a church in the
destination town — pushed it past the moment the ride actually finished. On the slice-3
day, riding ended about 15:38 and `finish_time` read 16:17, the difference being
a 40-minute church visit on foot.

The figures were right and the sentence drawn from them was not: the report
read `finish_time` as a riding time and warned the rider about riding in the
dark. Nothing was wrong with the schedule, the plan or the checks. The fault
was entirely in reading one number as answering a question it does not answer.

Partly landed. D-39 moved an activity with no riding after it out of
`finish_time` into `day_end_time`, so the church visit no longer moves the
riding finish. What is still open is that `finish_time` includes the buffer, so
it is still not the moment the rider stops riding. The options are under
*Daylight* in docs/plan/engineering.md: a separate riding-end time in the day's
schedule, which would make the daylight question answerable against the right
figure, or a documented rule that a report derives it. It
cannot be left to the report writer's care, because the writer who got it wrong
is the one this lesson came from. Any check or field that reads a day's finish
has to say which finish it means.

## L-08 — A mapped opening time is a lead; a mapped website is worth its weight

Discovery retains tags beyond those its category matched on, so that research
does not pay a search to rediscover what was already retrieved. Measured across
two runs of the same route with the same 20-minute, 12-retrieval budget, the
two tags that look equally useful are not.

`website` paid. The addresses OpenStreetMap carried let the worker fetch
operators directly instead of searching for them, saved about three lookups —
the whole of its surplus, it finished with two retrievals unspent — and settled
the one candidate an earlier run had failed on, Fort Ostróg, from the operator's
own site rather than from an undated blog.

`opening_hours` did not, and arguably cost. Both values had to be verified
anyway and both were misleading: Kościół Pokoju's covered April to October while
the real November hours are 09:00–16:30, two and a half hours shorter in the
afternoon, and the cathedral's contradicted the parish's own page and is still
unresolved. A plan trusting either would have sent a rider to a closed door or
asserted a conflict as fact.

Landed as a procedure step: docs/trip-planning/procedure.md §5 now requires a
brief to carry discovered contact details as a starting point and a discovered
opening time as a claim to verify, marked as one, with the operator's own
version winning a disagreement and the disagreement recorded.

**And, since slice 6a, in the placement step as well** (D-40). The lead is
still a lead, and it is now read rather than only handed over: a candidate
whose mapped value says it is shut at the hour the day reaches it orders behind
an open one and is warned about, while an absent or unreadable value is unknown
and never a closure. That is the narrow use the measurement supports — the run
refusing to contradict data it already holds — and not verification: both
values this lesson measured were misleading, which is why it is half a weight
and a warning rather than a veto.

The distinction generalises past these two tags — a crowd-sourced description of
what a place *is* ages well, and a crowd-sourced statement of when it is *open*
does not — and it is the same distinction a research cache would have to be
built on, which is why *Does the cache extend to research?* in
docs/plan/engineering.md says its
granularity is the claim and not the page.

## L-09 — A step re-run inside a live run destroys the evidence of the first one

`find-places-along-route` wrote `places/raw-<category>-<chunk>.json`,
`places/query-<category>-<chunk>.overpassql`, `places/places.json` and
`places/sources.json` at fixed paths. Calling it a second time in the same run
replaced all four in place. Nothing warns, nothing versions them, and the run
afterwards shows one set of evidence with no sign that an earlier one existed.

Observed in `runs/20261102T170721Z-single-day`, which had to be abandoned for
exactly this: a re-query overwrote the answers that would have shown what the
first query returned, and the run could no longer support the finding it was
opened to establish. The same shape is why slice 4's density artifact must not
be joined into `route/profile-*.json` — §2 wrote that file before any place was
known, so §3 editing it would be another step overwriting evidence it did not
produce.

What changed with the Overpass cache (D-20): a repeated discovery call now
costs nothing and returns in about a millisecond, against 54–67 s for the live
query. The risk was previously bounded by how expensive it was to re-run a
step; it no longer is. A second call is now the cheapest thing in the run, and
it is still destructive.

The distinction that matters: re-querying is legitimate, overwriting is not. A
rider's day can genuinely turn on something that may have changed since the
entry was cached, which is what `--refresh` is for. What must stop is the
re-query silently taking the place of the record of the first one.

Has to land as a check in the tool, not as a rule in the procedure: the failure
is that someone did not think about it, so an instruction to think about it is
the one remedy that cannot work. `find-places-along-route` should refuse to run
against a run that already holds `places/` artifacts unless the caller says to
replace them, and say in the refusal what is already there. Discovery runs once
per run by design, so the guard costs a check and a flag, and the legitimate
re-query stays available by being explicit. Versioning the artifacts instead —
the shape `save-plan` uses for plans (R-06) — was considered and is worse here:
it would make every reader of a run, and the static viewer, decide which set is
current.

Built as D-22, then **replaced on 2026-11-10**: the refusal and
`--replace-places` are gone and a pass is a numbered call instead, so a second
search writes `places-002` beside the first and overwrites nothing. The
versioning this lesson rejected is not what landed -- a number is another call
and supersedes nothing, so no reader has to decide which set is current. D-22
carries the replacement.

## L-10 — A good plan is not always a specific plan

A plan that names a place for everything reads as the better plan and is often
the weaker one. Where nothing has been established about the named place, the
specificity is the planner's and not the route's, and the rider gets a
proposition that is harder to argue with than it deserves — while a stretch
described as what it offers, food here, water and a bed there, something worth
an hour in that town, is a proposition they can sharpen.

So an area-level recommendation is a valid result, and a reasonable opening
rather than a shortfall: the rider refines it, and the specifics that survive
are the ones they asked for. What it must never be is a specific plan with the
specifics quietly left out.

Landed as a procedure step: §4 produces one variant that is area-based
throughout, and *Completion* lists an area-granularity recommendation among the
ways planning may finish. See docs/trip-planning/procedure.md §4 and
*Completion*. And in the report's template (§9, D-16): its header states the
plan's granularity, an area-level plan says it is one, and a plan holding an
area gets *To refine with the rider* (slice 7e task 18).

## L-11 — The derived stop budget is a minimum, not a total

From the rider reading the rule rather than from a run, with one run behind
part of it. A-12's budget is a reasonable minimum for an average person: it is
normal for a rider to want longer off the bike than that, and normal for the
times they state for their own stops — a few of them, or all — to come to
more than the rule derived. Over the budget is the expected case, not a
defect.

Until slice 8d what was built said otherwise: A-12 stated the figure as the
day's *whole* stop budget, the rider's `rest_minutes_per_hour` replaced A-12's
hourly figure without being measured against it, and no check reported a
day's stop time against the figure the rule derived.

Separately, and this is the part a run showed rather than the rider: over the
budget can still be a bad day for a reason no budget can see.
pass 1 (docs/plan/history.md) § *An addition does not displace the break next to it*
records 75 minutes of stopping inside 79 minutes of clock — a defensible
total, badly spaced. Spacing is not budget, and A-12 has no term for it.

**Landed** (slice 8d task 4, 2026-11-19) as a check in `propose-stages`:
every day's schedule carries `stop_time_below_effort_floor` (warning), into the
plan's day as `schedule.violations`, where its
breaks and the rider's stops, a visit included, take fewer minutes than A-12's
budget, or a rider's meal is under the meal floor (A-12, D-85); §4.1 puts it to
the rider and nothing places it. A stated rhythm or stated stops are checked
against the floor, never replace it. `validate-plan` does not re-derive a
day and does not read it: a day changed after `propose-stages` is not
rechecked against the floor. **Spacing stays open**: a gap check
between breaks is not built (docs/plan/slice-8d.md § *Deliberately not in this
slice*).

## L-12 — A yes to spare time without minutes is a second round

From slice 7f's closing run (2026-11-15). The day had 75 minutes of room before
a 17:00 train, and §4.1 asked whether to fill it. The rider answered
"something small along the way + Świdnica Old Town" — a yes, and where, but no
length. Nothing could act on it: a stop's minutes come from the rider or a
source (§6), never from between them, so the room stayed unallocated through
research and the first report, and the figures ("30") arrived in the
correction round after it.

Landed as a procedure step: §4.1 asks whether to fill a day with room **and
with how many minutes**, in the same question. See
docs/trip-planning/procedure.md §4.1.
