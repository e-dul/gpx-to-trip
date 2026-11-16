# Slice 8 — a second route, and the constants fitted to one

**Status: ready to be closed; the triage is done (owner, 2026-11-16).** Every
task is done: the runs and the example track are committed, the verdicts are
confirmed, and the lock check is built. Every open entry of both runs is fixed
in package 0.5.0 or has an owner, in § *The triage*. The second track is `example/single-day-alt.gpx`,
with its request `example/request.single-day-alt.json`, and its first run
closed `complete` on 2026-11-16 (§ *Found by the second route's first run*).
Its second run, the guide in § *The next run on this route*, closed `complete`
the same day (§ *Found by the second route's second run*).
Tasks 2 and 3 ran in it, and the list was completed against the code on
2026-11-16. Task 4's verdicts are in § *What the second route taught*, confirmed
by the owner on 2026-11-16. The request-lock check of task 3 is
built (D-72, package 0.5.0). Slice 7f's closing run's
findings are fixed here (D-69–D-71, packages 0.3.4–0.4.0). Split out of the former slice 7,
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
49 carrying their provenance in a comment; 102 on 2026-11-16, 53 of them bare
numbers, read against their comments, and 28 of them are on this list —
because a figure nobody noticed cannot get a verdict. That is an hour's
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
  stop*. The components' own figures go with it — `CANDIDATE_WEIGHTS`
  `roofed` 0.5, `seating` 0.25, `named` 0.5, `documented` 0.25, `contactable`
  0.25 ([weights.py:37](../../src/gpx_to_trip/weights.py#L37)), each argued
  from one slice-4 case — and so does `stops.DEFAULT_STOP_TARGETS`, which lets
  an artwork answer a rest break.
- **`DEFAULT_REACH_BUDGET_M = 1000.0`**, the budget the two weights above are
  spent against: "where the bounds it replaces already stood", 500 m off the
  track ridden out and back
  ([stops.py:97](../../src/gpx_to_trip/stops.py#L97)). It fixes how far a
  break's match may reach along the route — 5 km — and how far off it, and a
  meal in a stretch with nothing near the track is the case it was not argued
  on.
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
  above, and are fitted once, together. `WINDOW_CORE_FACTOR = 1.0`, the
  factor a day's windows are found at, is the same entry, and so is
  **`DEFAULT_DENSITY_MIN_CANDIDATES = 6`** — "an hour's wandering at roughly
  ten minutes a look" ([route_table.py:36](../../src/gpx_to_trip/route_table.py#L36)),
  which counts a bench and a castle as one look each.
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
- **The category radii** in `places.CATEGORIES` — overnight 4000 m, water
  400 m, food 1200 m, supplies 1500 m, attraction and natural 2500 m, rest and
  toilets 600 m ([places.py:44](../../src/gpx_to_trip/places.py#L44)). No
  comment gives a measurement for any of them. Two of them sit against the
  reach budget: an attraction or natural candidate past 500 m off is found and
  can never answer a break.
- **`DEFAULT_GAP_WARNING_KM = 30.0`** against a route whose dry stretch
  happened to be 43.7 km.
- **A-12's stop budget** — ten minutes per hour ridden plus five per 200 m
  climbed. No ride data supports or contradicts it (docs/specification.md §6),
  and one route's terrain cannot. The rest of A-12 is the same entry:
  `DEFAULT_UNBROKEN_TAIL_H = 1.0`, the meal at every second hour
  (`DEFAULT_MEAL_INTERVAL_H = 2.0`) of 20 to 30 minutes, and a break at every
  riding hour, which is what places every stop
  ([pacing.py:36](../../src/gpx_to_trip/pacing.py#L36)). Starting figures in
  the speed model's class, and the hourly mark is the reason nothing is
  placed in a ride's first hour, however dense it is.
- **`DEFAULT_ASCENT_THRESHOLD_M = 3.0`** (A-06) — elevation change below 3 m
  is noise. Its premise is "consumer GPS elevation jitters by a metre or two
  per sample" ([geo.py:21](../../src/gpx_to_trip/geo.py#L21)), and both routes
  so far were drawn in a route planner, whose elevations come from a terrain
  model and do not jitter. The threshold is applied whatever produced the
  track.
- **`DEFAULT_GAP_THRESHOLD_M = 500.0`** — consecutive points this far apart
  "suggest a recording gap or a straight-line jump"
  ([route.py:31](../../src/gpx_to_trip/route.py#L31)), with no measurement
  behind it. A planner-drawn track thins points along straight roads, so the
  warning may be reading the planner's export rather than a gap in the route.
- **`PROFILE_PLACES_BIN_KM = 15.0`** and the 1 km row width, chosen because
  this route's clusters are visible at 1 km and hidden at 15.
  `validate.BOUNDARY_TOLERANCE_KM = 1.0` is the row width again (D-23), and it
  follows whatever verdict the row width gets.
- **`DEFAULT_BUFFER_H = 0.75`** — a day's contingency, flat whatever the day's
  length, with no ride behind it. Run 1 of slice 7e ended about three buffers
  short of its deadline. Whether the buffer should be flat at all is
  docs/plan/engineering.md § *A buffer per day, flat whatever the day's
  length*.
- **A-17's research cap of 40 retrievals.** A guard set against one route's
  one run, which spent 21. A denser route with more candidates worth
  shortlisting is the first thing that can say whether the figure bounds
  anything real. The quotas inside it, `DEFAULT_WORKER_QUOTAS` 12 for the
  sights and 5 for the services, are "the shape slice 4's spend supports"
  ([models.py:85](../../src/gpx_to_trip/models.py#L85)), the same one run.
- **D-67's checkpoint before research — experimental**, for slice 8a's stage
  4 (moved from slice 7f, 2026-11-16): what a rider declines, single places or
  kinds; whether a decline in `interests` holds through stages and
  adjustment; whether the general question with the named heavy spend gets an
  answer the agent can act on. Slice 7f's closing run gave one route's answer:
  two single places declined by name, both held out of both research plans,
  nothing declined by kind.

**Left off the list, and why** (2026-11-16 reading). The other 74 constants do
not rest on one route's evidence:

- **Definitions, names and limits of the data**: tag lists, field tuples,
  file names, exit codes, the notice, `MAX_LINE_CHARS` and its siblings,
  `CACHE_FORMAT_VERSION`.
- **What a response or a document carries**: `MAX_REPORTED_ITEMS`,
  `SUMMARY_PROFILE_BINS`, `MAX_ALTERNATIVES` and its stretch, `AREA_OPTIONS`.
  These were sized for a reader's context, and the owner set
  `MAX_ALTERNATIVES` (2026-11-14).
- **Measured against the endpoint, not a route**: the query and HTTP
  timeouts, the retry, `VERTEX_SPACING_FRACTION`, `QUERY_RADIUS_FLOOR_M`
  (D-52) and `DEFAULT_VERTEX_SPACING_M`. The figures are in
  docs/plan/engineering.md § *Query cost*.
- **Tolerances inherited from D-07's track snapping**:
  `OFF_RIDE_TOLERANCE_KM` and `DECIDED_POSITION_TOLERANCE_KM`.
- **Operational**: the cache TTLs and `MAX_MINIMUM_SEARCH`.
- **Not testable by a single-day route**: `MAX_DAY_COUNTS` and
  `UNBOUNDED_DAY_COUNTS`, which belong to docs/plan/slice-10.md.
- **No route's evidence at all, and not exercised by either**: A-05's
  `DEFAULT_FLAT_SPEED_KMH = 16.0` and `DEFAULT_ASCENT_PENALTY_H_PER_1000M`.
  Both riders stated a speed, which replaces the model (A-05a). The figures
  wait on ride data (docs/specification.md §6), and no route can settle them.
- **Not a measurement of anything**: the test research budget.

## The triage

The open entries of slice 7f's closing run and of both runs on the second
route, each with where it went (owner, 2026-11-16). The sections after this
one are the evidence as found; this table is what became of it.

| Finding | Outcome |
| --- | --- |
| A rule-placed break's arrival and hours read at its mark | Fixed, 0.5.0: read where its place is reached |
| `resolve-stops` drops what `save-stop-candidates` decided | Fixed, 0.5.0: D-55 amended, `carried`, `stop_decision_not_carried` |
| The spare-time deadline and the day limit read from different starts | Fixed, 0.5.0: a finish is a clock time, D-74 |
| `save-plan` does not bring in discovery records or the request | Fixed, 0.5.0: D-56 amended, `sources_filled` |
| `research-plan-draft.json` crashes the research-plan reads | Fixed, 0.5.0: `research.numbered_documents` |
| `merge-research` cannot join a worker across two plans | Fixed, 0.5.0: `topic_for` joins by the stamped plan (D-71) |
| `settle` past the reach budget is silent | Fixed, 0.5.0: `decided_stop_beyond_reach_budget` in `adjust-variant`'s response |
| A before-ride visit's arrival is its end | Fixed, 0.5.0 |
| Places queried by ad hoc Python | Fixed, 0.5.0: `query-places`; benches no longer queried, D-73 |
| A sun time from model knowledge in the report | Fixed, 0.5.0: D-75; weather stays open, docs/plan/engineering.md § *Daylight* |
| The question tool's four options cut a choice silently | The skill's §4.1, judgement |
| An out-of-order tap counted as water | Closed: the mapper wrote "pas d'eau, elle est HS" into the tap's `name`; no tag says it, so no code can |
| Resupply as a need; `stop_preferences` read by nothing | docs/plan/slice-8a.md § *Carried in* |
| The kind of place; the category radii against the reach budget | docs/plan/slice-8a.md § *Carried in* |
| A break adjustment keyed by its number, orphaned by a re-proposal | docs/plan/slice-8a.md § *Carried in* |
| Spare time the rider gives has no typed destination | docs/plan/slice-8a.md § *Carried in* |
| An unnamed candidate goes unresearched | docs/plan/slice-8a.md § *Carried in* |
| A rider line without minutes absorbs a placed break; rider visits displace every rule break | docs/plan/slice-8a.md § *Carried in* (already there) |
| Research settled 3 of 9 candidates on 12 retrievals | docs/plan/slice-8a.md, the per-candidate floor and cap (already there) |
| A town cannot be resolved | docs/plan/slice-8b.md (already there) |
| `claims_have_sources` and `claims_verified_or_leads` carried every round | docs/plan/slice-8c.md, high priority |
| A stop's name falls back to the request line | docs/plan/slice-8c.md, high priority |
| `retrieved_at: null`; Wikipedia tier `unknown` | docs/plan/slice-8c.md, high priority |
| A run's context reached about 230k tokens | docs/plan/slice-8c.md, high priority |
| Nothing placed in the dense first hour | docs/plan/engineering.md § *The final hour's rules*, now both ends |
| A place's identity conflicting across its sources | docs/plan/future.md § *Information refresh* |
| The other ad hoc tools: compact day, validation details, request delta, settle a stop | docs/plan/slice-8c.md, top priority |
| Hand arithmetic in rider questions; the stop table retyped in the report | docs/plan/slice-8c.md, top priority (the compact day); a note in docs/plan/slice-11.md |
| Research asked about the visit the rider did not want | docs/plan/slice-8a.md § *Carried in* |
| The agent moved a break off the only shop before the meal | docs/plan/slice-8a.md § *Carried in*, for the design stage |
| The ascent threshold; the point gaps; the buffer the agent set | Not a priority (owner), as the verdicts say |

## Found by slice 7f's closing run, for this slice's register

Run 2026-11-15, Bardo–Świdnica, one day, driven by the owner through
`/plan-trip`; three request versions, two research passes, plan v3 accepted.
The owning slice of an open entry is assigned when this slice's tasks are
written.

**Open at the run (see § *The triage*):**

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

## Found by the second route's first run

Run `20261116T120150Z-single-day-alt`, 2026-11-16, on package 0.4.0:
`example/single-day-alt.gpx`, Żmigród – Ruda Sułowska – northern Wrocław,
96.2 km one way, flat, made by a route planner (VeloPlanner). One day, driven
by the owner through `/plan-trip`. Three request versions, two research passes,
and one correction after the plan existed (§10: plan v1 kept, plan v2
accepted). The request came from the rider's own words; its §1 version is
`example/request.single-day-alt.json`. These are one run's readings, not this
slice's verdicts.

### The owner's feedback

- **The plan is usable, with little friction on the rider's side**: five
  questions and one correction.
- **Resupply options were missed, or the requirement was unclear.** A route
  with little food should be planned with more resupply to compensate. The
  rider had to name Zawonia (km 64.5) and Siedlec (km 82.5) themselves.
  Discovery held both: 5 shops at km 64.5–64.7 and 2 at km 82.5–82.7. The
  causes:
  - **No tool reads `stop_preferences`.** "Snack breaks joined with resupply
    or viewpoint" lived only in the agent's memory.
  - **The agent moved break 1 off the only shop before the meal** (Rabat,
    km 22.3) to the pond shore at km 24.5. The run had no other shop stop
    between km 0 and km 48.
  - **No step reads the gaps against the day.** The food gap was 56.5 km and
    the longest supplies gap 25.6 km. §5 uses gaps only to decide whether to
    research a shop. Nothing turns a sparse stretch into backup resupply
    places, and the report has no resupply list.
- **Review the total elevation gain.** The 241 m `inspect-route` reports is
  A-06's 3 m filter. Recomputed from the same track, the figure depends
  mostly on the filter:

  | Filter | Ascent |
  | --- | --- |
  | none | 342 m |
  | 1 m | 291 m |
  | 2 m | 259 m |
  | 3 m (A-06) | 241 m |
  | 5 m | 212 m |

  The elevation is the planner's smoothed map data, not GPS noise, so A-06's
  premise does not hold for this track. The 8 straight-line gaps of over
  500 m can only lose climbing, never add it. The effect on this plan is
  small: at a stated speed the climb costs no riding time (A-05a), only stop
  budget at 5 min per 200 m. A-06's revisit trigger is a trusted source for the
  same track; VeloPlanner's own ascent figure for this route would be that
  source.
- **Żmigród castle and park were skipped, though a walk or ride round them is
  worth it.** Three causes:
  - **Research asked about the visit the rider does not want**: whether the
    tower can be climbed, and when. It found no published hours, and the agent
    dropped the place. Seeing the palace-park complex, the tower and the ruins
    from outside needs no hours, and no claim asked about it. Discovery mapped
    the complex at km 1.45, the tower at km 1.6, a viewpoint and the dragon
    sculptures.
  - **The question tool takes at most four options.** The agent cut Żmigród
    from the five-minute-stop question without saying so.
  - **A dense stretch at the start is offered to nobody.** km 0–3 has the
    route's highest `peak_ratio`: rest 7.68, natural 7.59. Breaks fall on
    riding hours, and spare time points at the dense stretch a day ends in. A
    visit before riding is supported (D-39), but nothing prompts for one.

### Open at the run (see § *The triage*)

- **A rule break placed past its mark omits the rider's stops before it.** In
  stages-v2 and stages-v3 the meal at Rabat (km 48.08, mark km 44) arrived at
  11:14. The 5-minute rider stops at km 34.9 and 42.2 were not counted; the
  stops after it did count them. Once `adjust-variant` settled the meal to
  Dino (km 47.97), its arrival was 11:24, which matches the pace. The plan was
  right only because the stop became a decision.
- **Each `resolve-stops` call drops the outcomes `save-stop-candidates`
  decided.** stop-candidates v4 returned both viewpoints to `position`, and
  they were pinned again by hand-edited JSON.
- **An adjustment draft is re-applied by break number after a re-proposal.**
  Nothing checks that break *n* is still the break the reason was written for.
- **`settle` past the reach budget is silent.** Dino cost 1410 m against
  1000 m (`within_budget: false`), and no issue was raised.
- **A tap tagged out of order counts as water found** ("pas d'eau, elle est
  HS", km 0.5). The water gap opens at km 0.5 instead of km 0.
- **An unnamed candidate goes unresearched.** The worker searches by name, so
  the two viewpoints (km 34.9 and 42.2) were never looked up, though the brief
  carried their coordinates. Skarszyn palace dropped out of the result as
  "nothing found".
- **`claims_verified_or_leads` warned in both plan versions**, 7 entries
  each. D-29 asks for an official source whose `applies_to` covers the ride
  date, and no rural shop or sight on this route publishes one. Like
  `claims_have_sources` above, the warning is carried noise.
- **The report published a sunset time from model knowledge** ("about 15:50"),
  plus hand conversions ("4 h 22 min", "about 16 km on"). The stop table was
  retyped from the plan. This is the closed "report prose carrying model
  knowledge" entry, recurring; a time is the case the skill forbids.

**Done with ad hoc Python, each one a missing tool or a missing view:**

- Places queried by category, tag and km stretch, for the shortlist and for
  the shops near km 48, 64.5 and 82.5. Procedure §3's "candidates near a given
  point or stretch" has no command.
- The discovery response summarised into per-category gaps and bins.
- A variant's days and stops read from `stages-v<N>.json`, because the
  responses carry readings, not stops.
- Brief details collected per candidate: name, km, offset, website, mapped
  hours and source id. The passing times were the agent's own arithmetic from
  the pace.
- A stop pinned to a place by editing the stop-candidates JSON.
- Discovery and worker sources merged into the plan draft, and the request
  copied in: the "`save-plan` does not bring in the discovery records" entry
  above.
- Report prose spliced in by regex, and report v2 rebuilt from v1's prose.

## What the second route taught

One verdict per entry of § *What it tests*, from runs
`20261116T120150Z-single-day-alt` and `20261116T161840Z-single-day-alt` and the
owner's feedback on them (§ *Found by the second route's first run*, § *Found
by the second route's second run*). **Drafted by the agent from two runs and
confirmed by the owner, 2026-11-16.** A row left **not exercised** is this
route's answer, as § *Done when* allows (owner, 2026-11-16): a later route or a
multi-day run is what can discriminate it. None of the figures changed
between the two routes, so every plan in both used the same values.

| Entry | Verdict | What decides it |
| --- | --- | --- |
| `DEFAULT_QUERY_BUDGET = 420` | **Held** | Every category answered in budget-sized chunks: `rest` in 3, `food` in 2, the rest in 1. No request failed, and none was given up on. |
| Reach budget weights, 0.2 along and 2× off | **Not exercised** | No break chose between a candidate further along and one further off. Each rule match was the nearest in its kind: km 22.34 (+0.34 km), km 48.08 (+4.08 km, 855 m), km 66.15 (+0.15 km). |
| Kind of place, and the weights' figures | **Did not hold** | The gap the entry names showed in every break. The rest break went to an artwork ("Skrzat Milicki Stawek"), the meal to a convenience shop scored like any named place, and break 3 to a shelter. A rider asking for snack breaks joined with resupply had no way to say it, and the shops at km 64.5 lost to a shelter 1.6 km on. Second run: the rest break took a shop (Rabat, km 22.3) only because it was nearest, and it gave way to a rider viewpoint at km 24 (D-63). Zawonia was again named by the rider, not proposed. No figure follows from either run: the fault is the missing term, not a value. |
| `DEFAULT_REACH_BUDGET_M = 1000` | **Held** for rule matches; the agent's overrun recurs | Every rule match in both runs was within budget (second run: 138 m, 855 m, 144 m). In both runs the agent chose Dino (km 47.97) at 1410 m over Rabat at 855 m for better evidence of its hours: as a `settle`, and in the second run also as the rider's fixed stop. The budget is not built to weigh evidence, and neither overrun raised an issue (§ *Open*). |
| A-16's factor and the minimum of 6 | **Not exercised** | First run: one day and no spare time, so nothing read the windows. They did find the start cluster, km 0–3 (rest 7.68, natural 7.59), which nothing used. Second run: the rider gave 20 minutes of spare time, but the agent placed them as four 5-minute stops without reading the windows. The figure was reachable, and it was the agent that skipped it. |
| A-18's ±15 riding minutes | **Held**, as far as exercised | The move of break 1 by 2.5 km to the Ruda Sułowska ponds fit inside it. The area variant was not chosen, so whether its options are ones a rider would choose between is not answered. |
| Duration-balanced strategy | **Not exercised** | A single day has no split to balance. |
| `rest` extent, "do not narrow" | **Held** on gap length; **narrowed** by the owner (D-73) | 467 rest places, longest gap 9.6 km against the first route's 8.6 km, and a shelter answered a break. Benches were most of the category and none of what a question asked for, so `amenity=bench` is no longer queried (owner, 2026-11-16). |
| Category radii | **Did not hold** against the reach budget | Of 659 natural and 234 attraction candidates, many lay 0.8–2.3 km off, past anything a break can reach: the mounds and the palaces at Blizocin and Sucha Wielka at 1.6 km. They were searched for nothing a plan could use. Water at 400 m found one tap, out of order; a wider radius would not change that, because rural taps are not mapped. No new figure: the radius and the budget need to agree, and which one moves is a decision. |
| `DEFAULT_GAP_WARNING_KM = 30.0` | **Held** | It flagged the food gap (56.5 km), which the day turned on. It also flagged the water gap (95.7 km), but its `covered_by` reported the 52 shops inside it, which is what let the run read that gap correctly. |
| A-12's stop budget, meal and hourly mark | **Held** for the budget, **did not hold** for the hourly mark | One meal for 4.4 h of riding, as the rider wanted, and the rider accepted the pattern. The hourly mark put nothing in the first hour, where the route's best stretch is (Żmigród castle and park, km 0–3). Its 4-minute breaks were also shorter than the rider's 5-minute looks, so each look became a request line. Second run: the same. The first hour again had nothing, and the rider filled it with a before-ride walk themselves. Once the 5-minute looks and the fixed meal arrived as request lines, they displaced every rule break: v2's derived budget is 0, and nothing in the plan says the derived rest was replaced. |
| `DEFAULT_ASCENT_THRESHOLD_M = 3.0` (A-06) | **Did not hold** for planner-drawn tracks | Ascent is 342 m with no threshold, 291 m at 1 m and 241 m at 3 m, on elevations from a terrain model, which do not jitter. The trusted figure A-06's revisit trigger asks for (VeloPlanner's own ascent for this route) was not retrieved, so the route gives no replacement value. It shows that the threshold should depend on where the track's elevations came from. **Owner, 2026-11-16: not a priority.** Taking VeloPlanner's figure as the ascent would break assumptions, because the per-day and per-bin ascents would no longer add up to it. The possible direction is to adjust the threshold automatically until the computed ascent matches the planner's figure (docs/plan/engineering.md § *The ascent figure a GPX input carries*). Until then, the report notes the discrepancy. |
| `DEFAULT_GAP_THRESHOLD_M = 500` | **Not exercised** | 8 gaps were reported (largest 1.2 km), but none was checked against a map, so whether they are gaps or a planner's thinned straight roads is not known. **Owner, 2026-11-16: not a priority.** The report notes the gaps; no map check is planned. |
| 15 km places bins, 1 km rows | **Held** | The 15 km bins showed the food absence (none in km 30–75) at a glance; the 1 km rows found the clusters at km 0–3 and km 24–25. |
| `DEFAULT_BUFFER_H = 0.75` | **Not exercised** | First run: no deadline. Second run: a hard 15:00, but the agent set 0.5 h, so the default was not read. A 0.5 h buffer was the threshold that turned v2's room into `suggest`; the room figure itself is 20 min short (§ *Found by the second route's second run*). |
| A-17's cap of 40, quotas 12 / 5 | Cap **not exercised**, quotas **held as bounds**; the sights quota fell short of 9 candidates in the second run | 22 of 40 spent across both passes: the cap bound nothing. Both quotas were spent in full (12, 5, then 5 in pass 2). Whether 12 was enough for 7 sights is not answered: the two viewpoints went unsearched because they had no name, not for want of quota. Second run: 12 of 40 spent, with services not delegated (D-70). The sights quota was spent in full on 9 candidates (3 fetches, 9 searches) and settled 3. Four got one failed search or none, including the heavy spend (the km 24.0 platform, no operator page opened). The quota bound the work, and 12 does not settle 9 candidates' three claims each. Whether the fix is a larger quota or fewer candidates is open. |
| D-67 checkpoint | **Held** as a mechanism, decline by kind included | Second run: "Skip museums/skansen" was declined by kind, reached `interests` quoted, and stayed out of the research plan. First run: the rider answered in one exchange, kept the selection and declined nothing. The two places it named as the heavy spend, Żmigród tower and the Ruda Sułowska platform, both returned nothing usable. Both were framed as entry questions, so the checkpoint confirmed what research would ask, not whether that was the right question (the Żmigród entry in § *The owner's feedback*). |

**What the second route adds that no entry covered:**

- Resupply as a rider's preference has nowhere to go. `stop_preferences` is read by nothing, and no rule turns a long food gap into more resupply.
- Research's claims are about entry and hours. A place worth seeing from outside is dropped when its hours are unknown.
- The run gave the agent more to do outside the tools than the first one: seven jobs were done in ad hoc Python (§ *Open*).
- Spare time the rider agrees to fill has nowhere to go. §6 cannot add minutes, so the rider's figure became request lines, and the placement reached the rider only in the final review (second run).

## The next run on this route

A guide for the owner's second run on `example/single-day-alt.gpx`. Its job is
the entries the first run left **not exercised**, and the parts of task 3 it
did not reach. Same commands and same procedure: nothing is built for it. Where
a check does not exist yet, the run shows the gap, and that is a finding.

### Before the run

- **The trusted ascent figure** and **the 8 point gaps**: not pursued (owner,
  2026-11-16; the A-06 and `DEFAULT_GAP_THRESHOLD_M` rows in § *What the
  second route taught*). The report notes both.
- **Start from `example/request.single-day-alt.json`** and change it in
  conversation, not in the file, so §1 runs again from the rider's words.

### What to say during the run, and what each one exercises

| When | What to say | What it exercises | Observe |
| --- | --- | --- | --- |
| §1 | **A hard end**: a train from Wrocław at a stated time, tight enough that the day is under an hour of room. | `DEFAULT_BUFFER_H`, the `spare_time` outcome `suggest`, and a limit derived from your words (D-69). | `max_day_duration_h` is under `derived`, not `stated`. The report states the buffer once, beside the finish, and says the margin is smaller than the contingency. |
| §1 | **A locked decision**, for example "lunch stays in the km 48 village". | Task 3's request-lock check, which does not exist yet. | Whether `resolve-stops` places the lock, and whether anything notices it at the correction below. |
| §1 | **A visit before riding**: "a walk round Żmigród castle and park before we set off, 20 min". | D-39 (time off the bike at the start of the day), and the start cluster that A-12's hourly mark never reaches. | The visit sits outside the riding day's limit, inside the rider's day, and is named in the day's note. |
| §1 | **Resupply stated as a need**, for example "a shop at least every 25 km". | Whether the request can carry it at all (`stop_preferences` is read by nothing). | Where the agent puts it, and whether any break moves because of it. A line nobody reads is the finding. |
| §4 | Ask for the **area-based variant**. | A-18's ±15 minutes and `AREA_OPTIONS = 3`. | Whether each break's three options are ones you would actually choose between. |
| §4.1 | **Decline a kind**, for example "no churches or monuments". | D-67's decline by kind, which no run has done. | It reaches `interests` in a new request version with your words quoted, and is absent from both research plans. |
| §4.1 | Say yes to the spare-time question with a figure, if it is asked. | D-68 and L-12, and A-16's windows at the day's end. | Where the agent proposes the minutes: first the dense stretch the day ends in (the Wrocław edge, km 90–96). |
| §5 | Nothing to say. Watch the brief. | Research framed for an outside visit as well as for entry. | Whether Żmigród's claim asks "can it be seen and walked round", not only "is the tower open". |
| §10 | **One correction that touches the lock**: move lunch elsewhere, or a change that would shift it. | R-06 and the lock check. | The new request either keeps the lock or names its release in your words. Nothing checks this today, so check by hand and record what happened. |

### Retest what the first run found

- **Resupply.** Without prompting, does the plan carry the Zawonia shops
  (km 64.5) and Siedlec (km 82.5) as resupply or backups? The first run
  needed you to name both.
- **The meal's arrival.** In the unadjusted proposal, compare the meal's
  arrival with the pace, counting your stops before it. The first run's
  rule-placed meal was 10 minutes early (§ *Open*).
- **Pins kept.** After every `resolve-stops`, check that the stops pinned
  earlier stayed pinned (§ *Open*).
- **Unnamed viewpoints.** Whether research reaches a candidate with no name.
- **Report figures.** No time in the report that the plan does not hold,
  sunset included.

### Still not exercisable on this route

- The duration-balanced strategy and `MAX_DAY_COUNTS` need several days
  (docs/plan/slice-10.md).
- The reach weights need a break with a real choice between a candidate
  further along and one further off. This route may not offer one; say so if
  none appears.
- A-05's speed model needs a rider who states no speed. Leaving the pace out
  for one run would exercise it, at the cost of the run's realism.

### After the run

Record each observation as a `lesson` note before closing. Then update
§ *What the second route taught*: an entry exercised for the first time gets
its verdict replaced, not a second row.

## Found by the second route's second run

Run `20261116T161840Z-single-day-alt`, 2026-11-16, package 0.4.0, same
track. One day, driven by the owner through `/plan-trip` from the rider's words
(not from `example/request.single-day-alt.json`). Five request versions, one
research pass, three propose/select rounds, and one correction after the plan
existed: plan v1 kept, plan v2 accepted, closed `complete`. `validate-plan`
gave 17 of 19 pass and 2 warn in both versions, none fail.

The request: start 08:00 with a 20-minute Old Town walk; a hard finish at
15:00; 22 km/h; one ~30-minute meal; snack breaks joined with resupply or a
viewpoint; short 5-minute looks. At §4.1 the rider declined museums and the
skansen, chose a shop picnic at km 48, and said "Yes, 20 min" to the spare
time. At §10 they fixed the km 48.0 meal, added "10 min resupply in Zawonia",
and asked for optional resupply about every 30 minutes in the report.

### The owner's feedback on the second run

- **Spare time was asked about, but no proposition came back.** The rider
  gave 20 minutes. The agent turned them into four `mandatory_stops` lines,
  `derived` from "Yes, 20 min": km 24.0, 42.2, 68.1 and 90.5. They reached the
  rider only inside the final stop table, labelled "assumed". The cause is
  structural:
  - §4.1 may ask only "whether and how many" (D-68).
  - §6's three adjustments keep minutes fixed, so the rider's minutes have no
    typed destination.
  - No step reads the §6 proposal back to the rider before `save-plan`.

  The agent also spread the minutes over the route instead of starting from
  the dense stretch the day ends in, as D-68 says, and onto places research
  had not settled. In v2 the room fell to `suggest`, partly because of the
  deadline fault below, and the report proposed nothing for it beyond the
  optional resupply list.
- **The context reached ~230k tokens.** The agent's estimate of what filled
  it:
  - Fixed costs, ~45k: procedure.md read whole (1138 lines), the skill, and
    seven schema dumps.
  - An unfiltered places dump for km 0–2.5, ~8k: about 200 rows of benches
    and ponds.
  - Stages and plan dumps across three rounds, ~15k.
  - The correction round, ~25k.

  What grows with the route:
  - Discovery's bins and gap issues grow with length.
  - Place listings grow with density (`places-001.json` is 411 KB for 1489
    places).
  - Stages and plan grow with days × variants × stops (`stages-v*.json` is
    ~110 KB for one day).
  - Everything grows with correction rounds.

  The coarse profile does not grow: about 11 bins at any length. No
  measurement from earlier sessions exists to compare against. The cheapest
  cuts are a places query and a plan summary in place of file dumps, and
  reading the procedure by section.

### Recurring from the first run

Each entry below is still open:

- **`resolve-stops` drops the outcomes `save-stop-candidates` decided.** It
  happened on all 3 calls: Old Town back to `unresolved`, the km 42.2
  viewpoint back to `position`.
- **The rule-placed meal's arrival is wrong in the unadjusted proposal.** The
  first run's diagnosis was "omits the rider's stops before it". This run
  shows the cause is that the arrival is the time at the **mark**, not at the
  matched place:
  - stages-v1 meal at Rabat km 48.08, mark km 44: 10:24, which is
    08:20 + 2 h + 4 min.
  - stages-v2, same stop: 10:30, which is 10:20 + two 5-minute rider stops.
    The rider stops are counted.

  In both, the 4.1 km from the mark to the place (about 11 riding minutes) is
  missing. Settled as a decision, Dino at km 47.97 arrives at 10:40, which
  matches the pace.
- **Unnamed viewpoints go unresearched** (km 34.9 and 42.2). Pałac w Skarszynie
  again returned nothing.
- **`settle` past the reach budget is silent.** Dino at km 47.97 cost 1410 m
  against 1000 m, as the v1 adjustment and then as a decision in v2.
- **The out-of-order tap counts as water** (water gap km 0.5–96.2).
- **`claims_have_sources` warns on the rider's own position stop** (the Old
  Town walk), and **`claims_verified_or_leads`** warns with 5 entries, then 6.
- **`research-plan-*.json` in `workers/` crashes `save-research-plan`**
  (slice 7f's entry).
- **`save-plan` does not bring in discovery records.** Both discovery and
  worker sources were copied into the draft by hand.
- **The report carried model knowledge** ("dark around 16:00"). The agent
  also used hand arithmetic in rider questions ("4 h 22 min", "~45–60 min of
  stops", "~10:25").

### New in this run

- **The spare-time deadline and the day limit read `max_day_duration_h` from
  different starts.**
  - `spare_time` measures the deadline from `start_time`: 08:00 + 6.67 h =
    14:40.
  - The limit check measures the riding day, which starts after a
    before-ride visit (D-39): 08:20 + 6.67 h = 15:00.
  - The rider's 15:00 was derived for the riding day, so the room is reported
    20 minutes short. In v2 that turned `ask` into `suggest`: 28 minutes
    against 48.
- **A rider's stop line without minutes counts as 0**: slice 8a's planned
  floor (§ *Where a visit's minutes come from*, row 3). A rule break beside a
  rider stop gives way to it (D-63). Together they mean "stop at 48.0 is
  obligatory, don't move it" would delete the meal. Fixing a placed stop's
  position while keeping its minutes is not expressible. The agent joined the
  line with the rider's earlier "~30min". `locked_decisions` lines are read as
  stops, so they have the same problem. Owned by slice 8a, as a second case of
  its "a rider stop absorbing the break" (§ *Carried in*).
- **Rider visits displace every rule break.** v2's stop budget is 0. A-12's
  rest and the only shop stop before the meal (Rabat, km 22.3) were gone once
  the 5-minute stops arrived. The plan does not say the derived rest was
  replaced.
- **An agent-settled adjustment is orphaned by a re-proposal.**
  `adjustment-v1` (meal settled to Dino) was superseded when the rider's line
  named that place. Only a note says so.
- **A stop's name falls back to the request line or the reading.** The plan
  carries "5 min at the viewpoint at km 42.2", and "Zawonia" for a Dino.
- **A before-ride visit's `arrival` is its end** (08:20), not its start
  (08:00).
- **A town cannot be resolved** ("Żmigród Old Town", "Zawonia"): there is no
  settlement category (slice-8b). "Zawonia" matched a rest place, a stop
  170 m off the track, and was settled by hand to a shop.
- **Worker sources carry `retrieved_at: null`**, and Wikipedia is tier
  `unknown`.
- **The worker found an identity conflict that no tool can check.** The
  wikidata tag on the "Ruiny Kościoła Ewangelickiego" way (km 56.9) points to
  a Catholic church in Kuźniczysko. The worker asked for the OSM geometry to
  be compared with the Wikidata coordinates.
- **Research spent 12 of 12 and settled 3 of 9 candidates.** The heavy spend
  (the km 24.0 platform) got one search and no operator page.

**Done with ad hoc Python**, each one a missing tool or view. These are the
first run's seven again (§ *Open* above), plus:

- **Request versions built by patching the previous record** (v2–v5), and
  stop-candidate outcomes rewritten by hand three times.
- **The optional resupply list**: shops within 400 m per 11 km (≈ 30 min at
  22 km/h), computed by a scratch script. It is the first rider-asked figure
  in a report that no tool in the run produced.
- **Validation details** read from `validation/validation-00N.json`, because
  the response does not carry them.

### What the guide asked for, and what this run covered

Against § *The next run on this route*:

| Guide item | Covered | What happened |
| --- | --- | --- |
| Before: trusted ascent figure | No | Nothing in the run records VeloPlanner's figure. |
| Before: map check of the 8 point gaps | No | The gaps are reported as before and carried as a verification task. |
| Before: start from the request file | No | The run started from the rider's words; the file was not read. |
| §1 a hard end, room under an hour | **Yes** | "I need to finish 15:00 at latest", answered as hard. `max_day_duration_h` 6.6667 sits under `derived` (D-69). Room 50 min (`ask`) in v1 and 28 min (`suggest`) in v2. Report v2 says the margin is smaller than the contingency. `DEFAULT_BUFFER_H` was not read: the agent set `--buffer-h 0.5`. |
| §1 a locked decision | Partly, at §10 instead | "Stop at 48.0 is obligatory, don't move it" arrived as a correction. It went into `mandatory_stops`, not `locked_decisions`, because of the 0-minute fault above. No lock check exists. |
| §1 a visit before riding | **Yes** | The 20-minute Old Town walk: `before_ride`, `off_ride_time_h` 0.33, outside the limit, inside the rider's day, named in the day's assumptions. Research settled the castle as seen from outside. The walk itself stayed a position at km 0, not tied to the castle and park candidates. |
| §1 resupply stated as a need | **Yes, and the finding holds** | It was stated twice: "snack breaks joined with resupply or viewpoint" (§1), and "resupply … every ~30min as optional" (§10). Both went to `stop_preferences`, which nothing reads. No break moved for either. The 30-minute list was made by script. |
| §4 area-based variant | No | Not asked for; the agent chose the named variant. |
| §4.1 decline a kind | **Yes** | "Skip museums/skansen" reached `interests` in request v3 with the words quoted. The four museum and skansen candidates are absent from the one research plan. |
| §4.1 yes to spare time with a figure | **Yes, but placed wrongly** | "Yes, 20 min" (L-12 held: the figure came with the yes). The agent placed it as four 5-minute stops along the route, not at the dense end stretch (km 90–96), and showed no proposal (owner's feedback above). A-16's windows were not read. |
| §5 research framed for an outside visit | **Yes** | Claim 1 was "what a rider sees from outside or in a 5-minute stop". The Żmigród result says the tower and park are visible from the street. |
| §10 a correction touching the lock | Partly | The correction created the lock rather than moving it. R-06 held: plan v1 kept, v2 against request v5. Nothing checked lock preservation. |
| Retest: resupply without prompting | **No** | Zawonia was named by the rider again. Siedlec (km 82.5–82.7) appears only in the optional list. The one shop break the proposal had (km 22.3) was displaced by a rider stop (D-63). |
| Retest: the meal's arrival | **Yes, fault confirmed** | The arrival is the mark's, not the place's (above). |
| Retest: pins kept | **No** | Dropped on every `resolve-stops`. |
| Retest: unnamed viewpoints | **No** | Not researched. |
| Retest: report figures | **No** | A darkness time from model knowledge; stop tables generated from the plan by script. |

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
