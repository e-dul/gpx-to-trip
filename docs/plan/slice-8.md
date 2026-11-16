# Slice 8 — a second route, and the constants fitted to one

**Status: designed; tasks 1–4 wait on one input only this project's owner can
supply, the second track.** Meanwhile slice 7f's closing run's findings are
fixed here (D-69–D-71, packages 0.3.4–0.4.0). Split out of the former slice 7,
whose other half was closed on 2026-11-11 into slice 7e (docs/plan/history.md)
and D-42.

Every figure in this project was fitted to one 64.7 km track.

## What the slice is for

**Nothing yet distinguishes a rule from a property of Bardo–Świdnica.**

Slice 4 said it plainly about its own acceptance: the judgement was the
rider's, against their own knowledge of this route, and "it is not a method,
it does not scale past one route". The same is true of the constants. They
were each measured, honestly, on one route — which is exactly the condition
under which a measurement and a coincidence look identical.

## What it tests, named so the slice cannot quietly pass

Each of these is a figure or rule whose evidence is one route. The slice's
value is the list shrinking, whichever way each entry goes.

**Complete this list before choosing the route, against the constants
themselves rather than against memory.** Count the module-level constants in
`src/gpx_to_trip/` afresh when the list is completed — 71 on 2026-11-09, with
49 carrying their provenance in a comment, and more since — because a figure
nobody noticed cannot get a verdict. That is an hour's
reading, not a register: slice 7a (docs/plan/history.md) task 4 proposed one, and it was
dropped on 2026-11-09 because this list is it and a table would be a third copy
of a sentence already written at the constant and, for A-12, A-16 and A-17, in
docs/specification.md as well.

- **`DEFAULT_QUERY_BUDGET = 420`** exact-match statements — the largest
  request measured, `rest` over 60 vertices on this route (D-24, D-51;
  [overpass.py:71](../../src/gpx_to_trip/overpass.py#L71)). A route of a
  different shape bounds a request differently; `natural`'s pass tags took this
  route from 108 to 162 statements, still one chunk (package 0.3.3).
- **The reach budget's weights** — `0.2` on along-route distance and `2 ×`
  on offset, fitted in slice 5 to three cases on this route.
- **The kind of place a candidate is, which `candidate_weight` has no term
  for.** Assigned here on 2026-11-06, and it is the one entry in this list
  that **adds** a component rather than judging one. The reason it is here:
  slice 7b (docs/plan/history.md) refuses it as belonging with the placement weights,
  and this is the slice that holds them. `weights.candidate_weight` has seven
  components — `roofed`, `seating`, `named`, `documented`, `contactable`,
  `researched`, `shut_on_arrival` — and none is what the place *is*, so the
  `abc` shop that became pass 1's meal scored 1.5 on `named` alone, exactly
  what a petrol station scored and exactly what a restaurant with no mapped
  bench would have scored. A second route is where a kind component can be
  fitted without encoding this route twice, and narrowing the meal's targets
  (`stops.DEFAULT_STOP_TARGETS`, `food` and `supplies`) to `food` is not the
  fix: with nothing then in reach the meal reverts to a bare position, which
  is worse.
  pass 1 (docs/plan/history.md) § *A shop and a restaurant are worth the same to a meal
  stop*.
- **A-16's factor of 2 and the background it is measured against.** Slice 4
  found factors of 2, 3 and 4 return the identical pair of windows, and
  recorded the honest caveat: "this route does not discriminate between that
  rule and the absolute `≥ 40`. Both pick the same two centres." A second
  route is the cheapest thing that can. Since slice 7e (docs/plan/history.md) task 9
  every window carries `peak_ratio`, the highest factor it survives, so the
  verdict is read off one run against the map rather than by re-running at
  several factors. Two questions go with it: whether the windows' score should
  carry weights, and whether windows across categories should combine. **The
  need is now stated** (owner, 2026-11-15, from slice 7f's closing run): not
  every category matters equally, so a per-km count — 75 attraction, 43 rest
  and 11 natural objects in Bardo's first kilometre — read as one density
  over-weights the plentiful categories (a bench, a wayside cross) against the
  scarce ones a day turns on. A cumulative, weighted view across categories is
  the candidate; the weights are the same question as the kind component
  above, and are fitted once, together.
- **A-18's ±15 riding minutes** — how far an area-based break's stretch runs
  either side of its derived mark (slice 7e (docs/plan/history.md) task 9), set at a
  quarter of A-12's hour between breaks so neighbouring stretches never share
  a candidate. Whether the options it offers are ones
  a rider would choose between is a question for the map.
- **A duration-balanced strategy — open, not decided (owner, 2026-11-13).**
  `preferred` and `balanced` aim at distances, so a rider's two-hour visit
  moves no boundary; it only loads its day. A strategy aiming at equal riding
  days in hours — riding, stops and the rider's additions — would shorten the
  day holding a visit by itself, a candidate steering the split through
  figures rather than a new input (slice 7e (docs/plan/history.md) task 15). Whether it
  earns a place beside the four is for a second route to show.
- **The `rest` extent, and "do not narrow".** Justified by 315 benches of 498
  and a longest gap of 8.6 km, both this route's numbers.
- **`DEFAULT_GAP_WARNING_KM = 30.0`** against a route whose dry stretch
  happened to be 43.7 km.
- **A-12's stop budget** — ten minutes per hour ridden plus five per 200 m
  climbed. No ride data supports or contradicts it (docs/specification.md §6),
  and one route's terrain cannot.
- **`PROFILE_PLACES_BIN_KM = 15.0`** and the 1 km row width, chosen because
  this route's clusters are visible at 1 km and hidden at 15.
- **`DEFAULT_BUFFER_H = 0.75`** — a day's contingency, flat whatever the day's
  length, with no ride behind it. Run 1 of slice 7e ended about three buffers
  short of its deadline. Whether the buffer should be flat at all is
  docs/plan/engineering.md § *A buffer per day, flat whatever the day's
  length*.
- **A-17's research cap of 40 retrievals.** A guard set against one route's
  one run, which spent 21. A denser route with more candidates worth
  shortlisting is the first thing that can say whether the figure bounds
  anything real.
- **D-67's checkpoint before research — experimental**, for slice 8a's stage
  4 (moved from slice 7f, 2026-11-16): what a rider declines, single places or
  kinds; whether a decline in `interests` holds through stages and
  adjustment; whether the general question with the named heavy spend gets an
  answer the agent can act on. Slice 7f's closing run gave one route's answer:
  two single places declined by name, both held out of both research plans,
  nothing declined by kind.

## Found by slice 7f's closing run, for this slice's register

Run 2026-11-15, Bardo–Świdnica, one day, driven by the owner through
`/plan-trip`; three request versions, two research passes, plan v3 accepted.
The owning slice of an open entry is assigned when this slice's tasks are
written.

**Open:**

- **A draft named `research-plan-*.json` breaks the research plan reads.**
  `workers/research-plan-draft.json` crashed `save-research-plan` with
  `invalid literal for int() with base 10: 'draft'`. The same version parse is
  in `research.latest_research_plan` and `cli_plan._research_plans`, and
  `_research_plan_count` counts the draft as a version.
- **`save-plan` does not bring in the discovery records its days cite.** The
  first plan failed `source_ids_resolve` on `osm-attraction-1`, `osm-food-1`,
  `osm-rest-1` and `osm-rest-2`, which the stops carry and only the places
  artifact's register holds; the agent copied them into the draft by hand.
- **`merge-research` cannot join a worker owning topics in two research
  plans.** After the second pass it warned `merged_worker_without_topic`, the
  pass-2 findings carry no claims, and the palace stops cite only
  `osm-attraction-1` while their sources sit unattached in the plan's register.
  `research.topic_for` joins by candidates because "a result does not name its
  plan", so a place shortlisted in pass 1 and asked for again in pass 2 sits in
  both topics and the join is ambiguous (reproduced 2026-11-16 on 0.4.0).
  D-71's `research_plan_version` is what makes the join exact; `topic_for` does
  not read it yet.
- **`claims_have_sources` warns on a rider's own position stops** — 30 minutes
  in Bardo before riding, the walk in Świdnica after it — in every plan
  version. They have no source by nature, so the warning is carried noise.

**Closed:**

- The worker cannot find the places artifact: the services definition and the
  brief name `places/places-<NNN>.json` (2026-11-15).
- A stop settled on a name the resolver rejected ("Przełęcz Wilcza" on the bus
  stop "Wilcza"): resolved by `natural` retrieving passes (0.3.3).
- A buffer the rider states: recorded in docs/plan/engineering.md § *A buffer
  per day, flat whatever the day's length*.
- A worker's invalid JSON: refused by `save-worker-result`, as it should be.
- Overpass refusing a repeated query as `duplicate_query`: not relevant to
  planning, which never repeats a query (owner, 2026-11-16). A benchmark that
  repeats one waits between readings — `scripts/bench_endpoints.py --pause-s`
  exists for that.
- Report prose carrying model knowledge: skipped (owner, 2026-11-15).
- Route-endpoint `at_km`: stays a number, the route's own kilometre (owner,
  2026-11-15; the skill's §3.1).
- A limit derived from the rider's words: D-69. Its reader, the report, is
  slice 11's.
- A rider's ask in the services topic: researched whatever the trigger (the
  research-services definition, 2026-11-15).
- A topic with no candidates: recorded without a worker, D-70.
- Commands chained past a refusal: D-71.

## The tasks

**1. A second single-day track, public-safe, in an area the rider knows.** The
knowing is not optional: it is what caught slice 3's three query faults when
no check could, and it is the only acceptance this project has until slice 9.
It goes in `example/` beside `single-day.gpx`, with its own request file.
Choose a route that differs in a way the list above would feel — flatter or
steeper, sparser or denser, a different country if the tagging culture
differs.

**2. Plan it, without reading the first route's figures across.** Same
commands, same procedure, nothing new built. The discovery pass runs live,
because the cache holds only the first track.

**3. The rider drives it**, using what slice 7e (docs/plan/history.md) and D-42 built:
an incomplete request, a constraint supplied mid-run, a scope the rider
narrows — and **one correction after the plan exists** (procedure §10, R-06),
which no run has exercised: a new plan version against an amended request,
with every accepted decision preserved, including the ones that arrived
mid-run. On an unfamiliar
route this is no longer only an exercise of the input path — it is how the
rider's knowledge of the area reaches a run whose figures nothing else
validates.

A check that a newer request version keeps every lock of the one before it,
or names the lock the rider released, lands here (from slice 7e (docs/plan/history.md)).

**4. Record, per entry in the list above, whether the figure held.** In the
run's notes as `lesson` notes, then promoted into this slice's own § *What the
second route taught* — because the run directory is not tracked and this is
the slice's entire output.

## Done when, all observable in the closed run

- **A second track and request are in `example/`**, and a run over them closed
  `complete` with `validate-plan` at exit 0.
- **Every entry in the list above has a verdict** — held, or did not hold with
  the figure the second route gives instead, or not exercised because this
  route could not discriminate either. The third is a real answer and has to
  be said rather than omitted.
- **Where the two routes disagree, the plan says which figure it used and
  why** — a constant that changed between routes without anything recording it
  is the fault this slice exists to find.
- **The rider's own knowledge of the area is in the run as findings**, not
  only in their reading of the report afterwards.

## Deliberately not in this slice

- **Fixing what the list exposes.** The slice measures; a figure that turns
  out to be route-specific becomes a lesson and a `D-` entry, and whoever
  changes it owns the next slice. Fixing on discovery would mean tuning two
  routes' worth of constants in a run whose job is to find them.
- **A third route, or any suite.** Milestone 5's instruction against designing
  a large evaluation suite before the workflow works still stands; the suite
  is slice 9's question.
- Multi-day — docs/plan/slice-10.md.
- A formal statement of what a good plan contains — that is slice 9.

## What it hands slice 9

The list above, with a verdict each. A benchmark cannot tell a rule from a
coincidence without it, which is why it comes after this slice and not before.

## The dependency this slice cannot resolve by itself

The second track. It has to be public-safe, since the repository is
future-public and AGENTS.md § Repository hygiene forbids private GPX, and it
has to be somewhere the rider can judge the answers. Nobody else can pick it.
