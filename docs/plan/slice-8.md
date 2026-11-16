# Slice 8 — a second route, and the constants fitted to one

**Status: designed, not started. Needs one input only this project's owner can
supply.** Split out of the former slice 7, whose other half was closed
on 2026-11-11 into slice 7e (docs/plan/history.md) and D-42.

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
themselves rather than against memory.** There are 71 module-level constants in
`src/gpx_to_trip/`, 49 of them carrying their own provenance in a comment above
the line, and a figure nobody noticed cannot get a verdict. That is an hour's
reading, not a register: slice 7a (docs/plan/history.md) task 4 proposed one, and it was
dropped on 2026-11-09 because this list is it and a table would be a third copy
of a sentence already written at the constant and, for A-12, A-16 and A-17, in
docs/specification.md as well.

- **`DEFAULT_QUERY_BUDGET = 304`** — set from water's proven chunk on this
  route, as [overpass.py:60](../../src/gpx_to_trip/overpass.py#L60) records.
  A route of a different shape bounds a request differently.
- **The reach budget's weights** — `0.2` on along-route distance and `2 ×`
  on offset, fitted in slice 5 to three cases on this route.
- **The kind of place a candidate is, which `candidate_weight` has no term
  for.** Assigned here on 2026-11-06, and it is the one entry in this list
  that **adds** a component rather than judging one. The reason it is here:
  slice 7b (docs/plan/history.md) refuses it as belonging with the placement weights,
  and this is the slice that holds them. `places.candidate_weight` has seven
  components — `roofed`, `seating`, `named`, `documented`, `contactable`,
  `researched`, `shut_on_arrival` — and none is what the place *is*, so the
  `abc` shop that became pass 1's meal scored 1.5 on `named` alone, exactly
  what a petrol station scored and exactly what a restaurant with no mapped
  bench would have scored. A second route is where a kind component can be
  fitted without encoding this route twice, and narrowing `--target
  meal=food,supplies` to `food` is not the fix: with nothing then in reach the
  meal reverts to a bare position, which is worse.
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
Each entry is a defect or a gap the run met; the owning slice is assigned when
this slice's tasks are written.

- **`save-research-plan` reads any `research-plan-*.json` name as a
  version.** A draft at `workers/research-plan-draft.json` crashed it with
  `invalid literal for int() with base 10: 'draft'`.
- **`save-plan` does not bring in the discovery records its days cite.** The
  first plan failed `source_ids_resolve` on `osm-attraction-1`, `osm-food-1`,
  `osm-rest-1` and `osm-rest-2`, which the stops carry and only the places
  artifact's register holds; the agent copied them into the draft by hand.
- **`merge-research` cannot join a worker owning topics in two research
  plans.** After the second pass it warned `merged_worker_without_topic`, the
  pass-2 findings carry no claims, and the palace stops cite only
  `osm-attraction-1` while their Wikipedia and study sources sit unattached in
  the plan's register.
- **A worker cannot find the places artifact.** `ResearchCandidate`'s
  docstring and the services worker both name `places/places.json`; the file is
  `places/places-<NNN>.json`, and a worker has no shell to list the run. *Worker
  side done 2026-11-15*: the services definition names
  `places/places-<NNN>.json`, and the brief now carries the artifact's path.
  The docstring is left.
- **A worker's result can be invalid JSON**, a raw control character inside a
  string (sights, pass 2). `save-worker-result` refused it, correctly; the
  worker had not parsed what it wrote.
- **Overpass refuses a repeated query as `duplicate_query`**, an HTML error
  page in under a second, while `/api/status` reports free slots.
  `find-places-along-route` reports it as "not JSON" rather than by its name,
  and `scripts/bench_endpoints.py --repeats` sends identical text, so its third
  reading of each query was this refusal and not a latency.
- **`claims_have_sources` warns on a rider's own position stops** — 30 minutes
  in Bardo before riding, the walk in Świdnica after it — in every plan
  version. They have no source by nature, so the warning is carried noise.
- **`natural` now asks for mountain passes** (`natural=saddle`,
  `mountain_pass=yes`; package 0.3.3), because the rider's "Przełęcz Wilcza"
  named a pass no category retrieved. Measured on this track,
  `ovp.dresel.systems`, exact form, two readings each: 108 statements, 7.7 s,
  528 elements → 162 statements, 9.1–9.2 s, 537 elements, one chunk either way
  against the budget of 420. A route with more vertices reaches the budget
  sooner and splits into more chunks. In a discovery pass the extension finds the pass
  the rider meant: Przełęcz Wilcza, `natural=saddle`, km 10.54, 31 m off the
  track, among nine saddles; Przełęcz Srebrna (km 16.2) carries both tags.

The agent's own review of the run, triaged with the owner on 2026-11-15. Each
entry carries its state, so it can be picked up from here.

- *The agent chained commands past a refusal.* `save-worker-result` refused
  the pass-2 sights result, and `merge-research` and `adjust-variant` ran in the
  same shell line anyway, writing `merged-candidates-2` and `adjustment-v2`
  without it; both were rerun after the repair. *Done 2026-11-16 as D-71,
  package 0.4.0*: a result is stamped with the plan it answers;
  `merge-research` refuses a newest plan with an unanswered topic, still
  merging every pass's results together, and `adjust-variant` refuses a
  research plan with no merge of its own; the skill says one command per call,
  a non-zero exit stopping the step.
- *Report prose carried facts from model knowledge* (a sunset time, the
  dating of historic places), removed in the agent's self-review; no check
  reads report prose. *Skipped (owner, 2026-11-15).*
- **The agent settled a stop on a candidate the resolver had rejected as
  sharing a word of the name** — "Przełęcz Wilcza" on the bus stop "Wilcza".
  *Resolved for passes* by the `natural` extension above: the name now matches
  a discovered saddle. The pattern itself (agent-chosen place, resolver-rejected
  name) carries no warning.
- *Route-endpoint positions are typed by the agent.* "Starting … in Bardo"
  and "when route finish" became `at_km` 0 and 64.65 in the readings, which
  the readings' rule ("only where the rider gave one") neither allows nor
  forbids. *Decided (owner, 2026-11-15): `at_km` stays a number.* A reading
  naming "start" or "end" would be ambiguous on a multi-day trip — the route's
  or a day's — so the agent writes the route's own kilometre: 0, or the
  length `inspect-route` measured. The skill's §3.1 rule and the
  `StopReading.at_km` description say so (2026-11-15).
- *A limit derived from the rider's words is recorded as a quote.*
  `max_day_duration_h: 8` is the agent's arithmetic from "starting around
  9:00" and "before train ~17:00h", filed in `stated`; D-42 had only `stated`
  and `assumed`. *Done 2026-11-15 as D-69, package 0.3.4*: a third account,
  `derived`, field or `limits.<name>` / `rider.<name>` to the quotes and the
  reasoning. *Left*: nothing reads it yet — the report saying "from your words"
  rather than "yours" is the consumer it was built for.
- *A buffer the rider states has nowhere to live.* *Recorded* in
  docs/plan/engineering.md § *A buffer per day, flat whatever the day's
  length*, with the two shapes.
- *The services topic ignores a rider's request.* "Potential snack later
  along the way, can you recomend something" got no research in either pass,
  because the services trigger is a day's dependency and food was plentiful.
  *Done 2026-11-15, no code*: a services candidate with `selected_by: rider`
  is researched whatever the trigger says, for the same one claim, and its
  outcome never makes the day provisional (the research-services definition);
  the brief carries each candidate's `selected_by` (research-worker.md
  § *What you are given*, skill step 5b), and step 5a says to mark a rider's
  ask so. In this run the snack candidates went in as `planner`, which the fix
  also closes.
- *A services worker is delegated with nothing to do.* Pass 2's services
  topic had no candidates, and "both briefs in one step" still sent a worker,
  about 20k tokens, to return the dependency verdict. *Done 2026-11-15 as
  D-70, package 0.3.5*: `save-research-plan` records a topic with no
  candidates itself — `delegated: false`, 0 spent, the plan's reason and the
  discovery gap figures — and the skill briefs only the topics with
  candidates.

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
- Multi-day beyond what slice 7e (docs/plan/history.md)'s variants state. Detour costing
  no longer blocks it (D-49); docs/plan/engineering.md § *Multi-day: what to settle
  before it is built* is to be read before it starts.
- A formal statement of what a good plan contains — that is slice 9.

## What it hands slice 9

The list above, with a verdict each. A benchmark cannot tell a rule from a
coincidence without it, which is why it comes after this slice and not before.

## The dependency this slice cannot resolve by itself

The second track. It has to be public-safe, since the repository is
future-public and AGENTS.md § Repository hygiene forbids private GPX, and it
has to be somewhere the rider can judge the answers. Nobody else can pick it.
