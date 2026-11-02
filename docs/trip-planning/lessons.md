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
them between trips — is a separate, deferred capability (PLAN.md, V1.1). Until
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

Open, and deliberately so. The cache is designed — key, expiry, and how a
cached answer stays distinguishable from a fresh one — under *Overpass cache*
in PLAN.md, Engineering improvements. It is not built, because this lesson says
to wait for a run that demonstrates the need, and the discovery slice's first
live run is what produces the figure. Having the design settled is not the same
as having the evidence.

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

Open. The options and what each would cost are under *Daylight* in PLAN.md,
Engineering improvements, and the choice between them has to be made before
anything is built: a check in `validate` or a field on the request changes what
counts as a feasible day, while a stated non-goal leaves it with the rider. A
report cannot carry this on its own, because a report is written after the
figures are fixed and this decides which figures are acceptable.

## L-07 — `finish_time` is not when the rider stops riding

`evaluate-day` returns one `finish_time` covering riding, stops and buffer. A
stop placed at the route's end — a museum or a church in the destination town —
therefore pushes it past the moment the ride actually finished. On the slice-3
day, riding ended about 15:38 and `finish_time` read 16:17, the difference being
a 40-minute church visit on foot.

The figures were right and the sentence drawn from them was not: the report
read `finish_time` as a riding time and warned the rider about riding in the
dark. Nothing was wrong with the schedule, the plan or the checks. The fault
was entirely in reading one number as answering a question it does not answer.

Open. The options are under *Daylight* in PLAN.md: a separate riding-end time
in the schedule response, which would make the daylight question answerable
against the right figure, or a documented rule that a report derives it. It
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

The distinction generalises past these two tags — a crowd-sourced description of
what a place *is* ages well, and a crowd-sourced statement of when it is *open*
does not — and it is the same distinction a research cache would have to be
built on, which is why *Does the cache extend to research?* in PLAN.md says its
granularity is the claim and not the page.
