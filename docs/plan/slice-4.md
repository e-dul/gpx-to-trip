# Slice 4 — a stop is a place, or says why not

**Status: done.** The run is `runs/20261103T173718Z-single-day`, closed
`complete`, 32 artifacts, `validate-plan` exit 0.

This is the slice's own record. It is tracked, and the run directory it cites
is not — `runs/` and `.cache/` are gitignored, and a run may be deleted at any
time. So every figure a decision rests on is written out here; a run id is
provenance, never a pointer to content a reader has to open. Rules that
outlived the slice are in docs/specification.md and
docs/trip-planning/lessons.md, and are not restated here.
## What the slice was for

It stops the plan inventing the places a rider actually needs, without
pretending it can always find one.

Today a day's breaks are fictions, and they say so: *"Derived from the stop
rule, not from a place. Nothing has been looked up here; find somewhere to stop
before relying on it."* Three of the four stops in the slice-3 plan were that,
including the meal. The route had been searched for `attraction` and for
nothing else, so no run had asked where the water, the food, the shops or a
bench in the shade are — the categories a rider's day actually turns on. That
was the largest gap between what the tools can do and what a plan says, and it
is now half closed: task 3 has the four service categories discovered and
cached, and no plan has yet used one of them.

The goal is an **attempt**, not a guarantee, and the difference matters. A
stretch can genuinely have no water within 400 m, and a rule that demanded
every break be a real place would be satisfied two bad ways: by moving the stop
until it reaches one, which distorts a schedule the riding time determined, or
by naming a place nothing established. So a break keeps the position the rule
gave it, takes a discovered place only if one is in reach of that position, and
otherwise stays a position and says what was searched for within what radius.
"In reach" needs a stated along-track tolerance, not the category's offset
radius: a break at km 21.9 may become a café at km 21.5 and may not become one
at km 30.

Still one day, still `example/request.single-day.json`. Splitting a track into
days is the slice after this one at the earliest, and it stays blocked on
detour costing (docs/specification.md §6).

## The six tasks

In this order, because each makes the next one safe or possible.

**1. Build the Overpass cache. Done** — D-20, with the per-query event it
needed to be observable at all (D-21). L-03's evidence was in hand — 54 s per
category over 65 km — and this slice turns one live query per run into four or
more, so a development session would otherwise put dozens of corridor queries
through a free public service. Four decisions it settled beyond the recorded
design: the cache sits outside `fetch` rather than at its transport seam, or
L-04's confirmation of an empty answer would have been served from the entry
the first attempt just wrote; `FetchResult` carries `retrieved_at` so no caller
invents a retrieval time; the entries live in `.cache/overpass/` beside the run
directories, not inside one, where they would be a run's artifacts and inert;
and a per-query event exists because a single `tool_call` record cannot say
what any one of a category's chunks cost.

**1a. Stop a re-run destroying its own evidence (L-09). Done** — D-22. The
refusal names what is already there and runs before the first query, so it
costs nothing; `--replace-places` is the deliberate override. It earned itself
within the hour: it caught the second search in
`runs/20261103T092105Z-bins-offline` and it is what kept
`runs/20261103T091829Z-bins-check`'s collision from overwriting evidence as
well as wasting queries.

**2. Persist candidate density, binned at the profile's resolution. Done** —
D-23, as one joined table rather than a density file beside the profile,
because the reading a day is made from is terrain and density together and two
files would leave the join to whoever read them. Four decisions it settled: the
terrain is recomputed rather than copied or joined in; the rest rule's accrual
is carried per kilometre as a third dimension, with no day boundary and no
final-hour exclusion because neither exists at §3; the speed model and rest
rule arrive as callables so `places` keeps its one dependency; and
`rest_sheltered` counts only what a tag *establishes* to be roofed.

Verified offline from the warm cache: per-bin counts sum exactly to each
category's `found`, and all four clusters are visible without arithmetic —
km 0–1 (75, Bardo), km 19–20 (15, the fortress), km 56–57 (14, Krzyżowa),
km 63–65 (193, Świdnica).

**Still open from this task: the attraction-density correlation was not
measured.** The data to do it is in hand — `runs/20261103T092105Z-bins-offline`
holds attraction, food and supplies binned over the same kilometres — and the
question is whether an attraction count predicts where services will be found
before those categories are queried, which matters for a long route where every
category costs a query. A negative result is as useful. It needs no network and
blocks nothing.

**3. Discover the categories a day needs. Done** — all five queried and
cached. `rest` was probed last, at five tag filters over three chunks of 215,
205 and 170 statements: 501 elements in 224 s, no fault. D-24 has since
restranded those entries and will re-send the category as two chunks of 300 and
285, which will be the largest shape this project has sent.

It inverted the plan's own "extend the category before the run" instruction,
deliberately: the instruction exists so a run does not measure a category
nobody wants, not so nobody looks first. Querying wide once and reading the
tags is what settled the extent on counts rather than guesswork — and the
answer was **do not narrow**. Benches are 315 of 498 and look like the obvious
cut, but `shelter` and `bench` share one tag filter so dropping them saves no
query cost, and the measured longest gap is 8.6 km at km 24.1–32.6 either way.
What the data did justify is `rest_sheltered`: 76 of the 498 are established to
be under a roof, and the bin at km 63–64 holds 161 rest places of which 5 are.

**4. Let §6 use it. Done** — `match-stops` (D-25) and `propose-areas` (D-27).
Both §6 rules that no run had ever exercised now have a tool, and both were
exercised on measured data rather than hypothetically.

`match-stops` resolves a whole day in one call, because `validate` never reads
a stop's `at_km` at all and never will: a stop naming a place eight kilometres
away passes every check, so the arithmetic has to happen once, in one place,
with one event. It rewrites the day and writes it to `plans/day-<n>-stops.json`.

Exercised against the warm cache over `example/single-day.gpx`, and it changed
two decisions this file had already made by hand:

- **A matched place needs an offset bound of its own**, 500 m (A-14), separate
  from the category radius. Without it the first run sent the km 36.32 break to
  *Platforma widokowa pod Wroną*, 915 m off the track, for a fourteen-minute
  break — because `attraction` is searched at 2.5 km and nothing bounded the
  detour. The corridor is how widely the route was searched; it is not how far
  a rider will ride for a break, and no detour is costed anywhere here. 500 m
  is a kilometre out and back, which is what the along-track tolerance already
  allows.
- **The tie-break is one reach cost, not an order between two distances**
  (A-15): `2 × offset_m + |delta_m|`, the detour doubled because it is ridden
  out and back. The lexicographic "offset before delta" this file recorded gave
  the meal *Pub Wacuś* at +0.95 km and 69 m off, trading three and a half
  minutes of riding for a hundred metres of detour. The reach cost gives *Dom
  pod twierdzą* at +0.02 km and 170 m off — which is the match this file's own
  hand analysis had expected, and the evidence that the rule is right.

The two rest stops stayed positions and now carry a `StopSearch` naming what
was searched, at what radius, what the run never searched, and the nearest
candidate of each. That is the slice's first done-condition met, on this
artifact — which has no `rest` category, so the real run needs `rest`
re-queried (D-24 stranded it).

**The area allowance is built too** — `propose-areas`, D-27, A-16. The rule as
implemented:

> Background is the mean count per occupied kilometre for the category. A
> candidate window is a maximal run of kilometres at or above twice that,
> extended outward while kilometres stay at or above the background itself. It
> becomes an allowance when it holds enough candidates to fill the allowance at
> ten minutes a look — six for an hour. The score is `Σ wᵢ / span` places per
> kilometre and `Σ wᵢ / (span × 2r)` per square kilometre, every `wᵢ` being 1.

Measured on this route it returns **km 0–1 (75 candidates, 75/km, 15/km²)** and
**km 63–64.651 (193, 117/km, 23/km²)** against a background of 9.67 — Bardo and
Świdnica, and nothing else. Factors of 2, 3 and 4 return the identical pair, so
the constant is not load-bearing over that range, which is the property `≥ 40
in one kilometre` could never have. The core-plus-shoulder window is what
recovers km 63–65 at 193 where a bin threshold clipped it to km 64–65 at 178.

Honest caveat: this route does not discriminate between that rule and the
absolute `≥ 40`. Both pick the same two centres. The relative rule wins on the
indifference band, not on this route's answer.

**The allowance is an input, not a derivation.** `--allowance-min` defaults to
60 and the density answers only whether the stretch can absorb it; the
occupancy bound is then derived from the allowance rather than being a constant
someone has to defend. Deriving a *duration* from a count would propose thirty
hours for Świdnica.

Two further points settled with it. **The weights stay in the sum even at 1**,
so `rank-candidates` drops in without a rewrite — and `heritage`, `wikidata`
and `wikipedia` are already in `KEPT_TAGS`, so a first weight needs no
research. **Weighting happens at read time, never in the bins table**: the
table is per-track and shared by every run over that track (D-23), while
`interests` is per-request, so weights written into it would hand the next run
someone else's preferences.

Deliberately not taken: summing every category into one "interestingness"
figure. A bench and a museum both scoring 1 measures *built-up*, not
interesting. If that figure is wanted it should be named for what it measures —
settlement density, from `food + supplies + rest` — and used as context for
other findings rather than as a reason to stop.

And the isolated essential — one shop in a 30 km stretch — is **not** a density
finding and no density rule will ever surface it: its density is near zero.
That is the gap machinery (`places.gaps`, `longest_gap`,
`DEFAULT_GAP_WARNING_KM`), and it belongs in a day's uncertainties or as a
stop. Two findings, two mechanisms, rather than one score made to mean both.

**5. Update the skill. Done.** The instruction that stood between the run and
its purpose is gone: `.claude/skills/plan-trip/SKILL.md` said of `overnight`,
`water`, `food` and `supplies` that they "belong to §4, which does not run
here, so do not query them for completeness' sake", and a session following it
could not do task 3. The rule is now keyed to what the *day* turns on —
`food`, `water`, `supplies` and `rest` for any day being scheduled,
`attraction` where the request shows an interest in sights, `overnight` only
when a boundary is actually being chosen — and the skill names no chunk width,
because D-24 left none to name.

Five further edits it needed, four of them foreseen:

- **A new step 6, "Resolve the breaks against what was found"**, between the
  schedule and the plan draft, which did not exist in the skill at all. It
  carries `match-stops` and `propose-areas`, says why it must not be done by
  hand — `validate-plan` sums stop durations and never reads a stop's `at_km`
  — and says that research outranks the tool, since `match-stops` reads the
  discovery pass and not the worker's result. Steps 6–9 renumbered to 7–10.
- **The "call this once per run" bullet** now points at D-22's refusal and
  `--replace-places` instead of asking the agent to copy `places/` aside.
- **The `derived: true` transition stated whole**, so "once research matches
  it" cannot be read as licence to lengthen the stop: `derived` becomes false,
  `source_ids` gain the category's sources, `at_km` becomes the place's,
  `after_h` is recomputed, `duration_min` is unchanged.
- **The §5 research budget**, which the skill still described as one pot while
  procedure §5 had already required a depth and a bound per purpose. One brief,
  two bounds, and a worker that exhausts one does not borrow from the other.
- **Unforeseen: a gateway fault is not a bad query.** Today's four 502/504s
  would have invited exactly the wrong correction — narrow the category, lower
  the budget, drop it from the plan — so the skill now says the remedy is to
  wait and ask again, and that a category which still will not answer is
  `found: null`, unknown rather than empty.

**It also forced two documentation changes outside the skill**, because a rule
changed rather than only a tool arriving. Procedure §6 still read "nothing has
been looked up there and nothing is known to exist (A-13)" as the standing
statement about a derived break — the exact sentence this slice removes — so
its §6 now states the two outcomes, what an unresolved break may no longer
claim, and that resolution never changes a duration. docs/specification.md
§D-14 carried the same stale claim and now says the same thing.

**And it found a real defect in task 4's own code.** `match-stops` set the
`search` block on an unmatched stop but left the stop rule's original note
standing, so the stop read "Nothing has been looked up here" in the field a
reader sees first while carrying a search block that contradicted it — the
precise failure the slice's first done-condition names. The note is now
rewritten from the search: what was searched, within what bounds, what the
nearest candidate of any searched category was, and which categories the run
never searched, so the prose and the fields cannot disagree. The stop rule's
own wording gained "yet", since it is written before anything is searched.

## Files slice 4 has to change

Named so a later session does not have to rediscover them:

- `src/gpx_to_trip/overpass_cache.py`, `src/gpx_to_trip/overpass.py` and
  `src/gpx_to_trip/geo.py` — **done**: the cache and its seam, and
  `decimate_indices` for the chunk spans.
- `src/gpx_to_trip/places.py` — **done**: the `rest` tags, `KEPT_TAGS`,
  `route_bins`, `RouteBin`, `RouteBinTable` and `is_sheltered`.
- `src/gpx_to_trip/cli.py` — **done**: the D-22 guard, `--replace-places`,
  `--route-bin-km`, `--ascent-threshold-m` and `_write_route_bins`.
  `PROFILE_PLACES_BIN_KM` is unchanged at 15 and stays that way.
- `src/gpx_to_trip/models.py` — **done**: `StopSearch`, `StopSpan`,
  `NearestCandidate`, `StopAlternative`, the three new fields on `PlannedStop`,
  and `derived`'s docstring, which now states the whole transition instead of
  asserting that nothing has been looked up.
- `.claude/skills/plan-trip/SKILL.md` — task 5 above.
- `docs/trip-planning/procedure.md` — only if a rule changes. §3's density
  finding, §6's break-matching and §6's area allowance are already written;
  this slice exercises them rather than adding to them.
- `src/gpx_to_trip/validate.py` — **done**: both checks taken.
- `src/gpx_to_trip/places.py`, `schedule.py`, `cli.py` — **done** for task 4:
  `match_stops`, `StopPosition`, `StopMatch`, `reach_cost_m`,
  `riding_h_at_km`, and the `match-stops` subcommand.
- `docs/specification.md` — D-20, D-21, D-22 and D-23 are **done**. What
  remains: an A-entry for the cluster rule, which is deliberately not recorded
  until it is built, A-12/D-14's second outcome, and the §5 research budget's
  per-purpose bound stated below. D-25, D-26, A-14 and A-15 are **done**, and
  A-13 is marked spent.

## Decisions slice 4 settled

Recorded here only as a list of what not to re-open; each one's reasoning is in
its `D-` entry or in the run note that measured it.

- **Along-track tolerance: ±1.0 km, symmetric, one figure for every category.**
  Not the category's offset radius, which measures a different distance. Three
  reasons: A-12's marks are an hour apart so two can never compete for one
  place; 1 km is ~4 min of riding against a 15–25 min break, so the match
  cannot distort a schedule the riding time determined; and it is measurable
  from `places/places.json` alone, so a match is reproducible before a schedule
  exists. A tolerance in riding *minutes* is more correct and was rejected: it
  couples matching to the speed model, so re-running the model would change
  which places matched.
- **A matched stop takes the place's `at_km`**, and the schedule is recomputed.
  A stop at a place is at the place. "Keeps the position the rule gave it" is
  about not hunting for a place, not about refusing a ≤1 km correction.
- **A matched stop's `duration_min` does not change.** A-12's budget is fixed;
  matching changes the name and the source. Otherwise every match inflates the
  day.
- **Tie-break within tolerance: named first, then smallest `offset_m`, then
  smallest |Δkm|.** `offset_m` is a straight line and never reported as a
  detour cost. One place matches one stop; a second break near it stays a
  position and says the nearest match was taken.
- **Category-to-stop-kind mapping**, as the skill's guidance and not a code
  rule, the same boundary `rank-candidates` draws: `rest` → {rest, food,
  supplies, attraction}, `meal` → {food, supplies}. **Water is not a match
  target** — it lands as the day-level service gap §3 already measures, because
  a 400 m-radius tap dressed up as a break is worse than a stated gap.
- **The density artifact**: one joined table at
  `places/route-bins-<track>.json`, 1 km rows, response width unchanged at
  15 km — the `inspect-route` precedent. D-23.
- **The `rest` category's extent**: the six filters as probed, not narrowed,
  with `rest_sheltered` derived from the kept tags. Task 3 above says why.
- **A cluster area is carried in a `StopSpan` submodel** on `PlannedStop`, not
  in `notes` prose: §6 requires the density *measured and reported*, and prose
  puts the figures past every check. `at_km` stays a point, so every existing
  arithmetic path is untouched.
- **The unmatched stop's negative result is a `StopSearch` submodel**, for the
  same reason: the done-condition names figures the reader must get off the
  stop.

## Decisions slice 4 still has to make

The four that stood here are answered; what remains is below them.

- ~~**Does the matching happen in code or by hand?**~~ In code: `match-stops`,
  D-25. The reason stands as recorded — `validate` never reads a stop's `at_km`
  ([validate.py:266](src/gpx_to_trip/validate.py#L266) sums `duration_min` and
  nothing else), so a stop claiming a place eight kilometres away passes every
  check, and per-position calls could not apply "one place answers one stop" at
  all.
- ~~**How the area allowance and the established visit coexist**~~ — the right
  shape, D-26: `alternatives` on `PlannedStop`, a `StopAlternative` rather than
  a nested `PlannedStop`. Every check sums `day.stops` and nothing else, so the
  exclusion is structural and no check has to remember it. A self-referencing
  model was tried and rejected: it serves a schema whose root is a bare `$ref`,
  which is what `schema` hands the planning agent.
- ~~**What chunk width the skill names**~~ — none, D-24.
- ~~**What makes a cluster a cluster**~~ — the relative window rule under task
  4 above, not an absolute count. Measured, and insensitive to the factor over
  a 2× range.
- ~~**Whether `validate` gains checks for the done-conditions**~~ — both taken:
  `derived_stops_report_their_search` warns, `area_stops_name_their_density`
  fails. Neither reads a stop's `at_km` against the place it names; that stays
  in `match-stops`.
- **How the water gap is carried.** An entry in the day's `uncertainties`,
  naming the 400 m radius, and the day is **not** provisional: §6 is explicit
  that a caveat which does not block the day is not a blocker, and a rider on a
  65 km day carries bottles. Still to be done in the run.

Done when, all observable in the closed run directory:

- **No stop claims nothing is known where something is.** Every rule-placed
  break either became a discovered place in reach of its position, or says what
  was searched for within what radius and along how much track, and found
  nothing. A break that stays a position is a correct outcome; one that reads
  "nothing is known to exist here" while discovery found a café 400 m along the
  road is the failure this slice exists to remove.
- **A stop that could not be matched says so usefully.** Not "nothing was
  looked up here" — which is now untrue, because something was — but which
  categories were searched, at what radius, and what the nearest thing of each
  was and how far along the route it fell. The rider can act on that; the
  current sentence only warns them off.
- At least one stop is a **cluster area** carrying its measured density and an
  estimated duration labelled as an estimate, not a visit to one place chosen
  from the cluster.
- ~~`events.jsonl` shows the cache working~~ — **met**, in
  `runs/20261102T211911Z-cache-warm`: `attraction` 68 398 ms live against
  `water` 0.1 ms cached, and the two `water` source records carry 21:18, the
  probe's retrieval time, while the live categories carry their own. A failed
  query is never cached, and an empty answer is still confirmed under a warm
  cache. The slice's own run has to show the same.
- ~~The density artifact holds per-bin counts per category at 1 km, and the
  four clusters are visible without further arithmetic~~ — **met**, in
  `runs/20261103T092105Z-bins-offline`: km 0–1 (75), km 19–20 (15), km 56–57
  (14), km 63–65 (193), and the per-bin counts sum exactly to each category's
  `found`. The slice's own run has to show the same.
- Each category reports `found: n`, `0` or `null` distinctly, and an empty
  answer was re-queried before being believed (L-04).
- `claims_have_sources`, `source_ids_resolve` and
  `provisional_days_name_their_blocker` pass; `validate-plan` exits `0`; the
  run closes `complete`.

**The risk this slice was most likely to find, now measured.** A *narrow*
radius produces the biggest query, because spacing is derived from the radius
and cost is bound by statement count. `water` at 400 m gave 300 m spacing, 152
and 25 vertices over two chunks against `attraction`'s 27, and no
narrow-radius category had ever been run live. Probed alone in
`runs/20261102T211628Z-water-probe`: it answered in 99 s and 41 s, with no
fault. The caution L-05 attaches still holds and is not retired by this — five
water points over 64.7 km, four of them in the last 1.3 km, is also the shape a
false negative takes, and only local knowledge settles which it is. `rest` is
the one category left to probe, at 600 m.

**Research stays one brief, with a bound per purpose rather than one pot.**
Procedure §5 now requires depth and budget to be set per purpose and not shared,
because the cheap question eats the dear one: confirming café hours would spend
the budget that establishes whether a fortress is worth the detour. So the brief
carries a deep bound for the sights and a shallow one for services — and
"shallow" here usually means none at all, because for food, water and resupply
the discovery pass has already answered the question the day asks. A service is
researched only where the day turns on it: one shop across a long gap, a stretch
whose only water is a single tap. Splitting the purposes across separate
workers is the better shape and is now slice 6 (docs/plan/slice-6.md); one
brief with two bounds is what keeps this slice thin without letting the
purposes compromise each other.

**6. Run the slice. Done** — `runs/20261103T173718Z-single-day`, closed
`complete`, 32 artifacts, `validate-plan` exit 0 with 12 of 13 checks passing
and one preference warning. Every done-condition above is met and auditable
from the directory.

What the run established that no earlier run could:

- **Searching the whole day cost nothing.** All five categories, seven chunks,
  **zero live requests**, 2.4 s. The `overpass_query` events carry statement
  counts of 56, 304, 50, 88, 300, 285 and 54, every one `cached` with its own
  age from 741 s to 73172 s — D-21 and D-24 visible in one log. The source
  records carry those ages too, so the report shows the water answer as 20
  hours old and the rest answer as minutes old without anyone saying so.
- **Two of three breaks became places.** The break at km 10.88 took an unnamed
  picnic site at km 10.54, 43 m off; the meal at km 21.867 took *Dom pod
  twierdzą* at +0.02 km, 170 m off. Both kept their derived durations exactly.
- **The third break stayed a position, and both reach bounds did different
  work on it.** At km 36.32 the nearest `rest` place is 74 m off the track but
  **+1.80 km along it**, and the nearest `attraction` is **+0.13 km along** but
  1470 m off. Either bound alone would have admitted one of them. That is the
  clearest evidence the slice produced that the two measurements are not
  interchangeable (A-14).
- **D-26 was demonstrated, not assumed.** With the hour in Świdnica nested as
  an alternative to the 40-minute church visit, the plan validates at exit 0 on
  a 7.255 h day. The same hour promoted into `stops`, nothing else changed,
  fails `hard_limits_respected` with `max_duration_exceeded` at 8.255 h against
  the 8.0 limit. Nesting is the difference between offering a rider a choice and
  being invalid for having offered it.
- **Research split its bounds and both were spent in full**: 18 retrievals for
  the sights, 3 searches for the one service the day turns on, no borrowing.
  Four sights established, two not, and Krzyżowa established as *unschedulable*
  — a 90–120 minute tour arranged by email, which is a finding, not a failure.
  The water gap stayed unknown after three searches, and the day is correctly
  **not** provisional for it.

**Three things the run taught, recorded as `lesson` notes in it:**

- **The reach cost cannot tell a roof from a bench, and at km 10.54 that was
  the whole question.** A picnic site 43.2 m off and a shelter 47.0 m off sit at
  the same kilometre; reach costs are 430.4 m against 438.0 m, so **7.6 metres
  of noise** chose between them. In rain the shelter is far the better stop.
  `KEPT_TAGS` retains `shelter`, `covered` and `bench` precisely so the
  discrimination happens at match time, and match time is exactly where it does
  not happen. Where it lands: a tie-break term in `places.match_stops`. The
  shape that fits is the candidate weight `density_scan` already carries at
  1.0 — one weight per place, from its tags, serving both the window score and
  the match tie-break, which also absorbs the ranking question this slice
  deferred.
- **A matched unnamed place said nothing about itself.** The first
  `match-stops` call produced a stop reading "Unnamed rest
  (node/1394271217)" — which satisfies the done-condition to the letter and
  tells a rider nothing. Fixed during the run: `places.place_label` and
  `identifying_tags` now give "Picnic site (unnamed, OSM node/1394271217)", and
  a nearest candidate carries `what: "tourism=viewpoint"`. The done-condition
  should say a matched stop names what the place *is*.
- **My own brief broke the model boundary.** I gave the worker an output path
  inside `<run>/workers/`, so its unvalidated file entered the run by its own
  hand and `save-worker-result` wrote a second, checked copy beside it — two
  files, and nothing in the directory saying which the plan used. The boundary
  itself worked: it validated 6 candidates, 14 sources and 12 unsuccessful
  searches and raised nothing. Fixed in the skill, which now says the path goes
  outside the run, and in the worker definition, which now refuses a path
  inside one — the stronger fix, because a worker that cannot write into a run
  cannot bypass the boundary even when the brief is wrong, and the brief was
  wrong because I wrote it.

**Also fixed during the run, from a question about where the figures live:**
`propose-areas` recorded only its accepted windows, while `match-stops` records
its negative results in full. It now carries `core_per_km`, `background_per_km`
and a `rejected` list with the reason each stretch was turned down —
`places.density_scan` is the rule keeping what it rejected, and
`density_windows` is the thin wrapper over its `accepted`. On this route
`rejected` is empty, which is itself worth knowing: nothing cleared the
threshold and then failed the occupancy floor, so that path is exercised by
tests rather than by this run.

Deliberately not in this slice: `rank-candidates` and the systematic brief
selection, which improve inspectability rather than what the rider gets;
`propose-stages` and multi-day; daylight; `render-report`; the audit pass; a
second worker; and research-evidence snapshots.

**Acceptance, until there is a benchmark.** The done-conditions above are
observable in the run, and they say nothing about whether the plan is any
*good*. For this slice that judgement is the rider's, against their own
knowledge of this route — which is how the three query faults in slice 3 were
caught, and the reason that worked is that someone knew the area. It is not a
method, it does not scale past one route — which is slice 8's question — and
being one person's opinion is what slice 9 exists to replace. Record what that judgement found in the run as `lesson` notes, because
until a benchmark exists they are the only measure of plan quality the project
has.

**The chief risk to the slice itself, carried over unfixed:** assembling a day
by hand is still the one step where a wrong figure passes every check, and this
slice adds stops rather than removing them. See *Tooling gaps the slice-3 runs
exposed* in docs/plan/engineering.md. If the assembly produces a single wrong
figure, stop and build the tool before finishing the slice.

Before it runs: read-only queries to the public Overpass API along one public
example track — POSTed, since the query is the request body — bounded by its
usage policy. Four of the five categories are already in the cache, so what
remains to send is `rest`, once its tags are settled. No request text is
searched (D-19).

## What slice 4's run exposed, for whichever slice takes it

Four defects the rider found reading the closed run's own report, recorded in
`runs/20261103T173718Z-single-day` as `lesson` notes. None is a wrong figure;
all four are the plan failing to say what it did.

- **A stop never says why it is where it is.** Every derived break's criterion
  is a riding-time mark and nothing else, and the kilometre is that mark
  interpolated within the leg it lands in. Elevation enters the *budget* —
  18.79 of the day's 57.57 stop-minutes came from 751.5 m of counted ascent —
  but never the *placement*. So the km 10.88 break landing immediately after
  the route's steepest kilometres (km 8–11 at 41.9, 76.4, 76.0 and 34.0 m) is a
  coincidence of the 1.0 h mark, not a decision, and the plan cannot say "stop
  here because you have just climbed". The rider expected the climb to be the
  reason, which is the reading the rule invites and does not support. Lands in
  two places: a stop's note stating its criterion and the terrain it follows,
  and — the larger question — whether placement should consider terrain at all
  rather than only budget. The second is a change to the rest rule and so to
  A-12.
- **`duration_min: 13.785585942258145` is false precision on a remainder.**
  It is `27.571 / 2`, what the budget has left after the meal takes 30, split
  between the two rest stops. It reads as a recommendation. Round it, and have
  the stop say what it is.
- **A stop placed on time looks forced to a distance, because it is.** The
  3.0 h mark fell at km 36.32 where the terrain is mild, 74.4 m across km
  30–37, so nothing about the route chose that kilometre and the plan does not
  admit it.
- **The source register's OpenStreetMap rows are machine-generated.**
  "OpenStreetMap food data near the route" comes from a format string, while
  `CATEGORIES` already carries human descriptions nothing uses — `rest` is
  "Somewhere to stop without a service." A row should read like "Cafés,
  restaurants, bars and pubs within 1.2 km of the route (OpenStreetMap)", the
  way the research rows already read. Lands in `_overpass_source`.

**The sharpest one, found by reading the run: the along-track tolerance is a
gate where it should be a cost, and it threw away a town.** Stop 3 stayed a
bare position at km 36.32, and 1.8 km further along the route sits Bielawa —
the km 38–39 bin holds 26 supplies, 15 rest places of which 7 are sheltered,
and 2 food. Several are *nearer the track* than anything the stop rejected for
being too far off it: a sheltered bus stop 14 m off at +2.06 km, a convenience
shop 37 m at +1.96, a park 61 m, and *Pizzeria Czapla* with a website and
opening hours 86 m at +2.15. All of it was rejected on the 1.0 km along-track
tolerance, not on the 500 m offset bound.

A-14's tolerance was justified by "1 km is about four minutes of riding against
a 15–25 minute break, so the match cannot distort a schedule the riding time
determined". That justifies a tolerance on **moving the stop**; it was built as
a **gate on candidate admissibility**, and those differ. A candidate 2 km
further along distorts nothing — the rider rides those 2 km regardless and only
the break's position within the day shifts. The gate runs before the reach cost
and so discards exactly what the reach cost exists to weigh.

One budget replaces both bounds, gated on the cost rather than on raw Δkm:

```
cost = 0.2 × |Δ along route| + 2 × offset_m      (metres of equivalent riding)

Bielawa Frankowskiego   0.2×2060 + 2×14   =  440   now admissible, ranks well
picnic site (stop 1)    0.2× 340 + 2×43   =  154   still the best match
viewpoint at +0.13 km   0.2× 130 + 2×1470 = 2966   still correctly rejected
```

One number instead of A-14's two, and it keeps what A-14 actually wanted: a
bound on how much a match may add, not on where candidates may be. Along-route
distance is cheap in both directions — a stop behind the derived position is
reached earlier, not backtracked to — and the small nonzero weight is what
still stops a match ten kilometres away from moving a break relative to the
fatigue that placed it. This supersedes A-14 and A-15 together rather than
amending either.

**And a second defect in the same stretch:** the day's water uncertainty says
no water was found from km 19.7 to km 63.4 and the rider should carry bottles.
True of the `water` category, which is taps and fountains — while Bielawa at
km 38.2 has 26 shops within 300 m of the route, several with recorded opening
hours. The service-gap finding never cross-references the other categories, so
the plan warns about 43.7 km of dry route as the rider passes a supermarket
43 m off the track. Lands in the gap report in `places`, which should say which
other categories cover a gap it reports.

Two more from the same run, both already recorded above: the reach cost cannot
tell a roof from a bench (7.6 m of noise chose a picnic site over a shelter),
and the density rule's background is a mean of raw counts while every figure it
reports is per kilometre.

## The cache and the runs this slice left behind

Carried in prose because `runs/` and `.cache/` are untracked and there is no
listing command yet (PLAN.md § Where the rest of the plan lives names it as
deferred). Re-deriving any of it costs live Overpass queries, so it is written
down rather than looked up.

- **All five categories are cached under D-24**, re-queried 2026-11-03 in
  `runs/20261103T171028Z-requery`: `food` as 1 chunk of 56 statements, 113
  elements in 55 s, and `rest` as 2 chunks of 300 and 285 statements, 80
  elements in 87 s and 418 in 88 s, 498 kept. Both cross-check the splits they
  replace exactly — 113 food is what the width-50 pair held, and 498 rest with
  a longest gap of 8.6 km at km 24.1–32.6 is what the three chunks at width 20
  found. `attraction`, `supplies` and `water` were never re-queried.
- **The budget is validated, and the four gateway faults were load.** `rest`
  chunk 2 took three attempts (502, 502, 504 at 56 s) before answering, and the
  identical 300-statement chunk 1 was sent by hand with curl while the gateway
  reported free slots and answered **HTTP 200 in 93 s**. The server's status
  page said "at capacity, all query workers are busy" during the first two. So
  D-24 needs no change — but chunk 2 is the caveat D-24 states made concrete: a
  statement budget bounds the *request*, and km 35–65 holds most of this
  route's rest places, so what the gateway gave up on was the response, which
  no budget on statements can predict.
- **`runs/.cache/overpass` holds the earlier eleven entries; four chunks of
  them are still reachable** under D-24, verified offline against the stored
  digests:
  `attraction` (1 chunk, 54 statements), `supplies` (1, 88) and `water` (2,
  304 and 50), all fetched 2026-11-02 over `example/single-day.gpx`. Water's
  first chunk is the 304 the budget was set to, which is why that figure and
  not a rounder one. Do not re-query these, and do not clear the cache to tidy
  it (the stored `from_km`/`to_km` predates the span fix and nothing reads it).

- **The eleventh entry is a stub: `attraction` chunks 1–2 at width 20**, from
  the abandoned run below. Two of three chunks, so `attraction` is *not* usable
  at width 20 — only at 50.
- **`runs/20261102T211911Z-cache-warm`**, closed `complete`, holds the four
  2026-11-02 categories over the single-day track: 665 places — 406 attraction,
  113 food, 141 supplies, 5 water.
- **`runs/20261103T090811Z-rest-probe`**, closed `complete`, is the `rest`
  probe at five filters: 501 elements in 224 s over three queries of 215/205/170
  statements, 498 kept. 315 benches, 95 bus stops or platforms (82 named, 40
  `shelter=yes`), 36 shelters, 22 parks, 21 picnic tables, 9 picnic sites.
  Longest rest gap 8.6 km at km 24.1–32.6.
- **`runs/20261103T092105Z-bins-offline`** and
  **`runs/20261103T092135Z-rest-bins`**, both `complete`, are the route-bins
  table exercised entirely from cache. The first proves the per-bin counts sum
  to each category's `found`; the second shows `rest_sheltered` splitting 498
  rest places into 76 roofed ones.
- **`runs/20261103T091829Z-bins-check`**, `abandoned`, is the chunk-width
  collision: five categories at width 20 re-queried the four warm ones live.
  Stopped after two attraction chunks. Its note states the fix.
- **`match-stops` exists and has been exercised** (D-25). Over the
  `runs/20261103T092105Z-bins-offline` artifact: the meal at km 21.867 takes
  *Dom pod twierdzą* at +0.02 km and 170 m off, and both rest stops stay
  positions with a `StopSearch` that names `rest` as never searched in that
  artifact. The offset bound and the reach cost are what the run taught; see
  task 4.
- **Three findings task 4 needs are already in hand**: a 43.7 km stretch with
  no water found, from km 19.7 to km 63.4; the dense end-of-route cluster,
  measured at 178 attraction candidates in km 64–64.7 and 15 in km 63–64; and
  a shelter and a picnic site 0.34 km from the derived break at km 10.88, which
  has no food, water or supplies within 6 km. The third is the one that makes
  the slice's premise demonstrated rather than assumed.
- **The day has 42 minutes of headroom**, not more: slice 3's day is 7.295 h
  against an 8.0 h hard limit, and `_check_hard_limits` recomputes it from the
  plan's own stop durations. An area allowance of an hour *added* fails the
  limit; replacing the 40-minute stop inside the cluster passes.
