# Slice 9b — discovery and ranking: what reaches research

**Status: in progress.** Batch A (tasks 1, 2) built 2026-12-03; its live
time and what the rider sees are read at the driven run at the slice's close
(§ *Batches*). Batches B–G not started. Filed 2026-11-18 (owner) as the
research-funnel findings of pass 8b-1. Its place in the sequence is
PLAN.md § Slice order.

**Scope** (owner, 2026-11-27, 2026-11-30): what reaches research — the
discovery pass, the ranking, the prefetch and the brief — and the worker's
result contract. Tasks 14, 15 and the brief-fault reading are here because,
with a fixed retrieval quota, they change which pages are read, not what
research costs; task 17 because what the tool could derive is about 3% of
the writing turn, so it is designed with the `notes` cap and the sources
from a log of the web calls (task 18), one change of the WorkerResult
contract.

## Why it is a slice

Run `20261118T172107Z-single-day` (route 1, the owner riding) spent its whole
research budget — sights 12 of 12, services 5 of 5 — and established opening
hours for the ride date at none of the rider's stops: the fortress the rider
stops 30 min at, the lunch place, the snack place. The quota went to claims the
day did not need (hours of palaces seen from outside), to places prefetch
could have answered for free, and to a second retrieval on one candidate while
the rider's own stop had none. The worker spent 100.6k tokens doing it (the
services worker 38.4k), much of it writing each fact up to three times.

Pass 8b-1 held the evidence and the triage (P1-15–P1-21), and is deleted
(docs/plan/history.md); what each item needs is restated here.

## How a task reads

One numbered list, grouped by where in the funnel the change lands. Each
task carries its **status**: *built* (designed, then built, with the date: the
suite green and the scenarios replayed; the driven run still to read it),
*designed* (a decided rule and how it is built, agreed with the owner), *decided* (owner, 2026-11-18, pass 8b-1's
items), *proposed* (a finding filed here with a proposed fix, not yet
decided) or *to be clarified* (a finding with no fix yet). The trailing tag
names where it came from: `item N` is this file's numbering before
2026-12-03, `P1-`, `X-` and `9d #` the pass,
register or slice entry it was filed under.

The runs cited most:

- route 1's `20261118T172107Z-single-day` (§ *Why it is a slice*);
- slice 8c's closing runs on 0.23.7: run 1 `20261121T181202Z-single-day`
  (route 1), run 2 `20261121T184954Z-single-day-alt` (route 2), run 3
  `20261121T192906Z-single-day` (route 1);
- slice 8e's closing runs on 0.31.0: `20261123T200022Z-single-day-alt`
  (route 2) and `20261123T204155Z-single-day` (route 1);
- slice 9e's worker trials: seven live `sights-constant` trials on one brief
  (route 1, 11 candidates, quota 12), six on 0.34.0 with batch 1, one on
  0.33.5 (`879c756`); their cost is slice 9e's as-built record (history.md,
  `95ee8af`);
- route 2's re-recording, `20261203T090048Z-single-day-alt` (the owner
  driving, 0.41.0, planner Sonnet 5.5 at high; session `e4872a9f`).

## Batches

Proposed (2026-12-03), in funnel order: each batch reads what the one
before it produces. G's tasks wait on nothing and go in any gap.

**A's re-recording needs no planning run** (2026-12-03). Each scenario's
script runs discovery once, after `new-run` and before any request, so a
recording holds the default categories only. Per track — `example/single-day.gpx`
(`tests/fixtures/recordings/single-day/`) and `example/single-day-alt.gpx`
(`single-day-alt/`) — `new-run`, `find-places-along-route --no-cache`, then
`scripts/testing/record_responses.py` (refused when a probe place is missed)
and the recordings' diff, reviewed apart. route-1-sparse-points' recordings
are not live: `scripts/testing/derive_variants.py` authors them from route
1's, so it is rerun after route 1 is recorded (corrected 2026-12-03). Then, offline and as a separate
reviewed change, the 12 scenarios replayed and their baselines rewritten;
a prefetch stand-in is added only where a replay stops on
`recording_missing` for a URL. The prefetch recordings are keyed by URL and
do not move with the queries.

**The driven run comes at the slice's close** (owner, 2026-12-03), after
the batches: task 1's live Overpass time is read from its `overpass_query`
events, and every batch's rider-visible outcome from the same run.

| Batch | Tasks | After | Why this cut |
|---|---|---|---|
| **A. Discovery** | 1, 2 | — | 1 changes every query's text, so every cache key (D-20) and every Overpass recording (D-100): re-recorded once, at the end of A, and every later sweep and replay reads the new places. 2 moves the minor kinds' cut from the ranking into the pass; filtered after the fetch it changes no query (engineering.md), a name clause in the query would. |
| **B. The ranking** | 3, 4, 5 | A | 3's sweep over `historic` values and 4's filter read the pass after 2. 5 decides what is lifted and which member represents a cluster, which is what the prefetch then fetches. |
| **C. Candidates with no starting point** | 6, 7, 11 | B | 11's geosearch gives a linkless candidate a page, so 6's rule ("no `website`/`wikipedia`/`wikidata`") is fitted after 11 is designed, or it is fitted to a gap 11 closes. 7 is the same candidates reaching the plan. |
| **D. The prefetch** | 9, 10, 12, 13 | B, C | All four decide what the prefetch fetches and what it settles, given the ranking and what the run already holds. 12(a), a prefetch moving a place down or out, feeds back into B's order and needs its `D-` entry. |
| **E. The worker contract** | 17 (a, c, e), 18 | — | One change of what the worker writes: one minor version, one rewrite of both worker definitions. Before F so that 18's log, the one exact count of what research spent, is F's measure. |
| **F. The brief** | 14, 15, 16, 17 (b) | D, E | Each changes the brief the code writes, so the constant cases' `brief` digest and the worker baseline move once. 15's "a prefetch counts only for the claim it answered" needs D's record of what it answered, and 13's filter decides who is left to order; 16's members' facts are a D fetch. 17(b) fills an unwritten claim `not_found` against the candidate's own list, which 14 introduces. |
| **G. Independent** | 8, 19, 20 | — | 8, a field always present, is a local fix. 19(a) is the skill's text; 19(c), a town query over the ranking's clusters, comes after B. 20 is D-41's merge, the identity read from what research or the prefetch confirmed. |

## Discovery

### 1. Discovery queries circles where boxes answer faster and miss less

*Built* 2026-12-03 (designed: owner, 2026-12-03; proposed 2026-11-27, from slice 9d #28;
the Overpass review, 2026-11-26). The design is § *Design* at the end of
the task.

- **What happens.** A category's corridor is a union of one `around` per
  thinned vertex per exact filter (D-11, D-51), bounded by statements per
  request (D-24). The server's cost follows the statement count, and above
  the query floor the vertices are spaced at 0.75 × radius, which leaves part
  of the radius uncovered (D-52's known limitation).
- **Case.** Benched on both example tracks (below): padded bounding boxes over
  5 km of track returned every object the circles did, in 25 comparisons out
  of 25. They also found places within the radius that the circles missed:
  `attraction` 12 on route 1 and 27 on route 2, `food` 9 and `overnight` 5 on
  route 1. They answered 1.3–5× faster for every category except
  `overnight` on route 1.
- **Cost.** Of a whole pass. The circles' figures are the package's own
  query construction; the times are the cold passes' live seconds per
  category, scaled by each category's measured box-to-circle ratio. Where a
  category was not benched, the ratio is that of the closest benched one:
  `toilets` as `water`, `supplies` as `food`, `natural` as `attraction`.

  | Route | Length | Circles: requests, statements, live s | Boxes 5 km: requests, statements, estimated s |
  | --- | --- | --- | --- |
  | route 1 (`single-day.gpx`, 2026-11-13) | 64.7 km | 10, 1970, 121 | 9, 630, ≈ 50 |
  | route 2 (`single-day-alt.gpx`, 2026-11-16) | 96.2 km | 11, 3051, 171 | 9, 900, ≈ 50 |

  `rest`, the slowest category, needs two requests today on both routes and
  one as boxes: it took 49 s and 69 s live, ≈ 11 and 15 s estimated. The
  saving grows with route length, which is what slice 10's multi-day routes
  multiply.
- **Fix.** A rule to design, not a local fix: it restates D-11 (the geometry),
  D-24 (the request bound becomes a box count, or an area), and D-52 (the query
  floor and its spacing go, since a box padded by the query radius covers it
  on any track shape). The open questions:
  - the segment length: fixed (5 km measured best overall; 10 km faster but
    up to 60% of the answer discarded), or derived from the radius;
    `overnight` at 4000 m is where a box's area outgrows its statements;
  - the local filter: an element kept by its centre's distance to the track,
    against D-52's centre tolerance; *centre outside*, an object the circles
    matched by a part, was 1 in all runs;
  - `discovery`'s check that the endpoint returned nothing outside what was
    asked: with boxes, places outside the radius are expected, so the check
    reads the box rather than the circle;
  - the request bound and the failure unit: one request per category is
    fewer failure points, but a larger loss when one fails;
  - every query's text changes, so every cache key does (D-20): one cold pass
    per track after the change.

  The declared timeout stays at 120 s (owner, 2026-11-26). It is decided
  after this, from live box durations: a full `rest` request took 104 s live
  against 28 s in the bench, and nothing is known yet of the box form's live
  factor.
- **How.** A rule designed before it is built (AGENTS.md § Working
  approach): the rule in a sentence, a sweep over segment length and radius
  on both tracks, then a replay.
- **Done when.** A discovery pass on each example route returns every place
  the circles' pass returned within each category's radius, plus those the
  circles missed. The pass's Overpass time falls on both routes, measured in a
  driven run's `overpass_query` events, not in the bench. `replay_versions.py`
  shows the differences in the places documents, and each one is a gained
  place.

**Design** (owner, 2026-12-03). The rule: the track is cut into 10 km
stretches of route distance; each stretch's bounding box, over every track
point in it and padded by the category's own radius, is one rectangle, and a
query holds one exact statement per tag value per rectangle; a returned place
is kept by its centre's distance to the track, within the radius and the
centre tolerance. The open questions above, answered:

- *Segment length:* fixed at 10 km (owner, 2026-12-03, from the sweep
  below): the fastest of 2.5, 5 and 10 km in every category on both routes,
  `overnight` at 4000 m included, so no rule derived from the radius. Shorter
  stretches at a wide radius overlap and the server scans the same ground
  again: `overnight` on route 2 took 30.9 s at 5 km against 12.1 s as
  circles and 5.4 s at 10 km. The cost is transfer filtered locally, up to
  60% of an answer.
- *The query floor goes* (D-52 replaced): each category is queried at its
  own radius, `water` at 400 m and `rest` at 600 m. The floor existed to
  space vertices further apart, and a rectangle has none to space; a smaller
  radius is a smaller area. Discovery stops thinning the track.
- *The local filter stays:* the 0.75 × radius centre tolerance
  (`centre_tolerance_for`) is what a category accepts, not a property of the
  query's shape.
- *The endpoint check reads the rectangles:* a place past the radius is
  expected, since a rectangle's corners reach past it; the
  `places_outside_radius` warning counts a place whose centre lies outside
  every rectangle of its request (1 in all bench runs).
- *The request bound stays a statement budget* (D-24's reason rewritten, not
  its mechanism): a rectangle counts as a vertex did, so `rest`'s 7 values
  over the 96 km route are 10 rectangles, 70 statements, one request; the
  budget holds 600 km of `rest` and 420 km of `overnight` per request.
  The budget stays as the server-load cap; it no longer predicts the time.
  The failure unit does not change: a failed request already fails its whole
  category (`cli/places.py`), so more requests bound each one's time, not
  what a failure loses.
- *A pass is carried by its segment length:* `segment_km` replaces
  `vertex_spacing_m` in the carry parameters and the places document, and
  `--segment-km` replaces `--vertex-spacing-m`. A pass of the circles'
  geometry is not carried, so it is fetched again.
- *The decisions it restates:* D-11 (how it queries), D-52 (replaced; its
  known limitation closed), D-24 (the reason), D-20 (every key moves once).

The order inside batch A: (1) the sweep, done 2026-12-03 (below); route 2's
probe file added (`tests/fixtures/probes/single-day-alt.json`); the
decisions rewritten 2026-12-03 (D-11, D-24, D-84, D-83, D-78; D-52 retired);
(2) task 1 built 2026-12-03, its replays red until (4); (3) task 2 built 2026-12-03;
(4) one minor version, then the re-recording and the baselines (§ *Batches*),
done 2026-12-03.

**Task 1 as built** (2026-12-03). The rectangles are `geo.track_segments`
and `geo.padded_box` (pure, so `discovery` builds them without importing the
network module), chunked and written by `overpass.chunk_segments` and
`build_query`. The pass records `segment_km`; `vertex_spacing_m` and
`query_radius_m` are gone from it, and the `overpass_query` event carries
`boxes` for `vertices`. `--segment-km` replaced `--vertex-spacing-m`. The
bench keeps its own circles builder. Every replay of a recorded scenario,
the refusal cases, the planner and smoke fixtures and the dry runs stop at
discovery until the recordings are made again (58 errors, 29 failures,
all at `find-places-along-route`). Two findings for (4):
`route-1-discovery-faults` injects a fault into "one chunk of two", and every
category of route 1 is now one request, so that case needs another way to
fail one request of two (a smaller `--query-budget` in its script); and
three CLI tests that wanted two requests now pass a budget that splits.

**Task 2 as built** (2026-12-03). The name filters are a `Narrowing` on the
tag group, written into the query by `overpass._tag_filters`
(`nwr["historic"]["historic"!="building"]`, a second statement for named
`historic=building`, and named `natural=water` without the five excluded
water values). The minor kinds are set aside after the fetch by
`places.set_aside` unless `extra_categories` names them; those names are now
accepted there (`OnDemandCategory`). The pass keeps the set-aside places
(`set_aside` in the detail, counts in the summary, `kept_kinds` on the pass
row), so a later request that names a kind gets it back from the carry with
no query (`test_a_minor_kind_is_set_aside_named_and_restored_without_a_query`).
The response's `left_out` lists categories not searched and kinds set aside,
and the message adds one sentence; the skill and the procedure say it once in
the first summary. The ranking's minor-kind cut, `Funnel.minor_kinds` and
`minor_kinds_cut` are gone (D-78). Its replays, too, wait for (4): the query
text changed again.

**Step (4) as done** (2026-12-03). 0.42.0. Both routes recorded live
(`--no-cache`, six requests each, probes held); route-1-sparse-points
derived again, its six stale recordings removed. `route-1-discovery-faults`
step 3002 runs at `--query-budget 40`, which splits attraction, rest and
natural into two requests each; those six are recorded live into the
scenario's own `recordings/`. Two prefetch stand-ins added. Two findings,
both settled by the owner the same day:
(a) the recorded worker results cite prefetch pages by position, and the
new ranking moves them: four citations renumbered by URL, `osm-food-2` read
as `osm-food-1` (food is one request now), and the Bielawa manor page, which
the third prefetch no longer fetches, carried into the sights result as the
record the run held (D-41), so `test_worker_trial` counts 6 sources, not 5;
(b) a stop the rider names was lost when its kind was set aside (route 2's
"Smok Podróżnik", `tourism=artwork`): `resolve-stops` now matches a name
among the set-aside places too, never a nameless line's options, and a stop
matched there is found by reference (`Discovered.set_aside`, D-84 amended).
All 12 scenarios replay with every step as recorded; baselines rewritten
(one request per category; route 2's prefetch holds 15 texts, not 17).

**Measured 2026-12-03** (the sweep). `bench_endpoints.py --endpoint
https://ovp.dresel.systems/api/interpreter --pause-s 5 --geometry-form around
--geometry-form bbox --bbox-km 2.5 --bbox-km 5 --bbox-km 10 --named-filters`,
eight categories, each at its own radius with no query floor; 76 requests,
none failed, one reading each. Seconds over the circles' first-chunk span
(40–96 km); *gained* is within the radius and not in the circles' answer;
*discarded* is the share of the 10 km answer outside the radius.

| Category @ m | route 1: circles / 2.5 / 5 / 10 km | route 2: circles / 2.5 / 5 / 10 km | Gained (route 1 / 2) | Discarded at 10 km |
| --- | --- | --- | --- | --- |
| water @ 400 | 17.3 / 2.5 / 2.3 / 1.4 | 16.2 / 4.6 / 1.7 / 1.1 | 0 / 0 | 0 / 0 |
| rest @ 600 | 39.2 / 8.8 / 6.3 / 2.3 | 31.1 / 8.4 / 11.2 / 2.8 | 2 / 1 | 55% / 16% |
| food @ 1200 | 16.6 / 7.8 / 4.8 / 2.6 | 74.3 / 19.5 / 7.2 / 3.6 | 9 / 0 | 15% / 41% |
| supplies @ 1500 | 10.4 / 7.4 / 4.1 / 2.6 | 37.6 / 12.3 / 9.4 / 9.0 | 14 / 2 | 20% / 52% |
| attraction @ 2500 | 12.8 / 12.0 / 7.2 / 4.1 | 20.7 / 12.3 / 8.5 / 7.6 | 12 / 27 | 11% / 32% |
| natural @ 2500 | 10.0 / 13.0 / 5.6 / 3.2 | 31.7 / 35.7 / 7.2 / 5.3 | 48 / 30 | 34% / 37% |
| settlement @ 1500 | 11.7 / 8.0 / 5.6 / 3.4 | 22.1 / 10.9 / 10.0 / 3.2 | 0 / 4 | 48% / 39% |
| overnight @ 4000 | 9.3 / 15.8 / 6.6 / 3.8 | 12.1 / 61.5 / 30.9 / 5.4 | 5 / 0 | 19% / 60% |

Task 2's name filters (`--named-filters`, the query form of task 2's
design):

| | route 1 | route 2 |
| --- | --- | --- |
| `natural` within radius, plain → named | 584 → 199 | 680 → 76 |
| `attraction` within radius, plain → named | 422 → 326 (96 unnamed historic buildings) | 261 → 260 |
| 10 km seconds, plain → named | natural 3.2 → 3.5, attraction 4.1 → 3.7 | natural 5.3 → 7.3, attraction 7.6 → 10.2 |

| Finding | Evidence |
| --- | --- |
| Boxes lose nothing the circles find | *missed* 0 in 48 comparisons, both tracks |
| 10 km is fastest everywhere | 22 of 22 category–route pairs, 2–10× the circles |
| Short stretches at a wide radius are slower than circles | `overnight` route 2: 2.5 km 61.5 s, 5 km 30.9 s, circles 12.1 s |
| The name filters cut the pass, not the time | up to 9× fewer places kept; the `!=` clauses cost about what the transfer saves |
| Single readings are noisy | `rest` route 2: 5 km 11.2 s, slower than 2.5 km's 8.4 s |

**Measured 2026-11-26.** `scripts/measure/bench_endpoints.py --geometry-form
around --geometry-form bbox --bbox-km KM`: the circles' first chunk at the budget, and boxes over the
same route span, each padded by the radius, one exact statement per filter
per box. `water` and `rest` at 1200 m (what D-52 sends them at), the rest at
their own radius. One reading each.

| Category @ m | single-day: circles s (statements) / 2 km / 5 km | single-day-alt: circles / 5 km / 10 km | Gained within radius (run 1 / run 2) |
| --- | --- | --- | --- |
| water @ 1200 | 20.8 (168) / 10.8 / 3.9 | 10.8 (267) / 2.5 / 1.4 | 0 / 0 |
| rest @ 1200 | 63.4 (336) / 32.9 / 14.8 | 30.9 (420) / 6.7 / 4.0 | 18 / 11 |
| food @ 1200 | 43.3 (280) / 26.9 / 12.8 | 27.5 (420) / 6.0 / 6.6 | 9 / 0 |
| attraction @ 2500 | 15.7 (135) / 15.1 / 7.1 | 18.5 (210) / 6.5 / 4.1 | 12 / 27 |
| overnight @ 4000 | 7.8 (170) / 16.9 / 14.6 | 12.5 (270) / 9.6 / 6.4 | 5 / 0 |

| Finding | Evidence |
| --- | --- |
| Boxes lose nothing the circles find | *missed* 0 in all 25 comparisons, both tracks |
| 5 km boxes are faster but for the widest radius on one track | 1.3–5× on both tracks; `overnight` @ 4000 slower on single-day (7.8 → 14.6 s), faster on single-day-alt (12.5 → 9.6 s) |
| Boxes find places within the radius the circles miss | `attraction` 12 and 27, `food` 9, `overnight` 5: the D-52 gap at 0.75 × r spacing. `rest` and `water` gains are within 1200 m, not their own radius |
| The cost is transfer, discarded locally | at 5 km, 0–28% of an answer outside the radius (`overnight` single-day-alt 39 of 67); at 10 km up to 60% |
| Cost no longer follows statements | 10 km beat 5 km except `food`; `overnight` @ 4000 ran slower in fewer statements than the circles: area and density, not statement count |
| `overpass-api.de` is 6–9× slower, boxes too, same objects | 140-statement budget: `rest` circles 9.6 / 58.0 s, boxes 3.9 / 36.0 s; `attraction` boxes 7.2 / 55.2 s; circles 502. Equal digests on every pair answered |
| `ovp.dresel.systems` lags | `timestamp_osm_base` 2026-11-24T21:21:23Z against `overpass-api.de`'s 2026-11-26T13:15:02Z |

### 2. Discovery's defaults

*Built* 2026-12-03 (designed: owner, 2026-12-03; decided 2026-11-22, slice 9a's triage: in
V1, built here). Item 13.

- **Fix.** The minor kinds kept on demand, the two name filters, and the
  rider told what is left out. What is decided, its measurements and the
  decisions it amends are docs/plan/engineering.md § *What discovery fetches
  by default*.
- **Design** (owner, 2026-12-03). What engineering.md left open:
  - *The pass sets the minor kinds aside.* The `attraction` query is
    unchanged (`historic=*` returns them whatever is asked); after the fetch,
    a place of `MINOR_KINDS` goes to a `set_aside` list of its category in
    the places document, counted per kind. No reader reads it but the carry:
    a later request naming a kind moves its places back from the carried
    pass, with no query. A flag on each place was the alternative, and would
    make every reader filter it, the two readings of one pass D-73 rejected.
  - *How the rider asks:* `preferences.extra_categories` accepts the four
    kind names, `artwork`, `memorial`, `wayside_cross` and
    `wayside_shrine`, beside the on-demand categories.
  - *The ranking stops cutting them.* A minor kind in the pass is there
    because the rider asked, so it ranks as any attraction, and
    `weights.py`'s glance rule keeps its visit short. The ranking's
    `minor_kind` cut and `minor_kinds_cut` go; D-83's counts stop counting
    them as engineering.md says.
  - *The two name filters go into the query*, not after the fetch: unnamed
    water is 92–96% of what `natural=water` returns and none of it is
    researched, so it is not transferred. `["natural"="water"]["name"]` with
    an exact `!=` clause per excluded `water` value (wastewater, basin,
    river, stream, canal); `historic` as two statements,
    `["historic"]["historic"!="building"]` and
    `["historic"="building"]["name"]`. Batch A re-records once anyway, so the
    query change costs nothing more. The minor kinds stay a filter after the
    fetch, since they come back without a query.
  - *The rider is told* as engineering.md says: the response names the
    categories not searched and the kinds set aside, each with its
    description from the code, and §1's first summary says them in one line.
  - *Decisions:* D-84 amended (the kinds set aside, how a pass records them,
    the rider told), D-83 (the counts), D-78 (no minor-kind cut in the
    ranking).

## The ranking

### 3. A grave or a stone cross weighs as a palace

*Proposed* (slice 8e's closing runs, moved from the open-findings file, then
slice 9d's, owner, 2026-11-23).

- **What happens.** `weights.place_class` (`src/gpx_to_trip/weights.py`)
  makes every attraction with a `historic` tag a `sight` at 1.0, whatever its
  value; `MINOR_KINDS` (`src/gpx_to_trip/places.py`) cuts only
  `wayside_cross`, `wayside_shrine`, `memorial` and `artwork`. The ranking
  takes one candidate per span first, so the only place in a sparse span
  ranks ahead of the palaces of a dense one.
- **Case.** With `break_every.prefer: [attraction]` the 1-h rest went to Grób
  Powstańca Wielkopolskiego (`historic=tomb`, km 19.3) in stages v1 and to
  Krzyż Pokutny (`historic=stone`, km 85.4) in v2; the rider declined both.
  In the research ranking Grób is rank 3 of 77, ahead of every palace but the
  Żmigród ruins; in the 2026-11-18 runs on the same tags it was unranked, so
  a ranking change between then and 2026-11-20 moved it, not the data.
- **Cost.** The rider's first sight of the plan is its dullest stops, and a
  §4.1 round goes to declining them. The owner: "grób and Krzyż used to be
  much lower on list".
- **Fix.** A rule change: which `historic` values are a sight and which a
  glance, and whether a span's lone candidate outranks a denser span's best.
  A sweep over the recorded passes' `historic` values first. Designed with
  task 4, which reads the same values.

### 4. `historic` as an interest category

*Decided*. Item 5, P1-19.

- **What happens.** The rider's "interesting historic places" mapped to
  `attraction`, whose top 12 carried a viewpoint pavilion, an energy centre
  and memorials the planner had to leave out.
- **Fix.** `historic` as an interest category, read by `rank-candidates` as a
  filter over attraction tags (`historic=*`, `heritage`, a Wikipedia link
  preferred); discovery unchanged.

### 5. The ranking hid what the rider asked for

*To be clarified* at this slice's design (owner, 2026-11-22, from the 8x
register). X-23, slice 8c's run 3.

- **What happens.** A `mandatory_stops` place is not lifted by the ranking,
  and a cluster's representative is not its most notable member: the first
  member in the order with a `wikipedia` or `wikidata` tag, else the first
  (D-78, D-87).
- **Case.** The rider's must-see, Twierdza Srebrna Góra, ranked 103 of 164.
  Kościół Pokoju w Świdnicy (UNESCO) was absorbed into
  `cluster-km-64-64.651`, represented by Stara synagoga. Both reached
  research only as departures the coordinator wrote. The top 12 held an
  unnamed-kind natural spot (Sitarz), a penance cross and two minor OSM
  objects with no web presence.
- **Fix.** None proposed yet: D-78 / D-87 amended.

### 6. Candidates no web search identifies reach the first round

*To be clarified* (slice 9e's worker trials, 2026-11-30).

- **What happens.** Four of the brief's 11 candidates carry no Wikipedia or
  website tag and no prefetched page: Wiszący wiadukt (km 16.1), Pomnik
  poległych w I Wojnie Światowej (km 22.8), Pawilon parkowy z wieżą widokową
  (km 31.6) and Ruiny Fortu Witoszowskiego (km 63.7). All four are in the
  brief's `first_round`.
- **Case.** All four are in `failed_research` in all 7 trials ("no page
  identifying this structure"; "results were other villages of the same
  name"); one result also returned them as candidates with every claim
  `not_found`.
- **Cost.** Retrievals spent on searches that come back empty, while the
  prefetched palaces wait (task 15).
- **Fix.** The rule to sweep: a candidate with no starting point
  (`website`, `wikipedia`, `wikidata`) is the likeliest to fail; whether
  that lowers its rank, or keeps it out of the first round. Bears on task 3
  (the ranking weighs a minor `historic` object as a sight), task 7 and
  task 15, the first round by open claim.

### 7. Unnamed places reach the plan as stops

*To be clarified* (slice 9e's worker trials, 2026-11-30).

- **What happens.** A place OSM holds with no name becomes a planned stop
  labelled by its kind and kilometre, with no research behind it.
- **Case.** Driven run `20261130T123033Z-single-day-alt` (route 2, 0.35.0;
  slice 9e's as-built record at `95ee8af`): plan v2 holds "attraction at km 34.9"
  and "attraction at km 42.2", 5 minutes each, after the rider asked to "try
  all extra stops"; plan v1 held "Viewpoint (unnamed, OSM
  node/8253428553)". Every stop of the plan reads "lead, not verified".
- **Cost.** A rider is sent to a place nobody can name or check, and the
  rider's complaint that "interesting stops are omitted" was answered with
  places research cannot reach (*An unnamed place is not a research
  candidate*, the skill's step 5a).
- **A town position offered restaurants** (from slice 9d, owner,
  2026-11-30). The Świdnica walk, a town position (D-83), is offered
  restaurants as its alternatives (unnamed places are out of them since
  slice 9d's batch C, 0.35.3). Whether a town position gets an alternatives
  reading at all is a rule for this task.
- **Fix.** The ranking's weight for an object with no name or starting
  point, with task 6. The spare time the run left unused is slice 9d #35.

### 8. A ranking's triggers are not in its response

*Proposed* (owner, 2026-12-03; route 2's re-recording): the trigger is the
ranking's output that decides what services research gets.

- **What happens.** Skill §5 says "the services' candidates are the
  ranking's triggers" (D-88): `meal`, `sole_backup`, `spread`. The planner
  asked `rank-candidates` for `topics.*.top.*.trigger` and was refused,
  twice. `top` carries `trigger` only where it is set (`cli/research.py`,
  `_topic_rows`, `**({"trigger": …} if p.trigger else {})`), as the stored
  ranking (`places/ranking-v<N>.json`, `topics[].places[].trigger`) does,
  so a `*` over any topic holding an entry without one fails: the sights
  topic always.
- **Cost.** A retry turn each, and the planner choosing the services
  without reading what triggered them.
- **Options.** (a) `trigger` on `rank-candidates`' `top`, always present
  (null on a sight); (b) the skill §5 points to `query-ranking` for it.
  (a) is recommended: the skill reads `top` at that step.
- **Related.** Slice 9c § *`--field` over list items of different keys*,
  the same refusal across responses; option (a) here is its option (b)
  for this one response.

## The prefetch

### 9. Prefetch tops up the research plan's candidates

*Decided*. Item 1, P1-15.

- **What happens.** The prefetch fetches the ranking's top 20 (D-80), not
  the candidates the plan selects.
- **Case.** In the run, Zamek w Bardzie (a cluster member) and Kościół
  Pokoju (cut out of reach) both carried an OSM `wikipedia` tag and arrived
  unfetched; the worker spent a retrieval on the Zamek summary.
- **Fix.** The ranking prefetch stays, because §4.1 shows its first lines;
  `save-research-plan` then fetches what its own candidates still lack
  before writing the briefs. Designed with task 10: both decide what a
  prefetch fetches given what the run already holds.

### 10. Every re-rank fetches the same references again

*Proposed* (owner, 2026-11-30, from slice 9d #22). Item 4 before
2026-11-27, P1-18, X-32.

- **What happens.** A changed request means a new rank (skill §5a), and a new
  rank means a new `prefetch-references` (`research_prefetch_other_ranking`),
  even where the candidates are the same.
- **Case.** Slice 8e's second closing run (`20261123T204155Z-single-day`,
  0.31.0): three rankings and three prefetches, 20 candidates each, 78 s of
  the run's ~82 s of tool time. The prefetch layer is 66 files and 9.0 MB of
  the run's 12.0 MB (one raw Dino page 799 KB), nearly all of it never read by
  an agent.
- **Seen earlier.** Route 1's run of 2026-11-18 fetched the same 21
  references twice (`prefetch-001`, `-002`, 30 KB each, 26 s) after a
  request version that changed one stop's minutes. Slice 8c's run 3
  (X-32): the re-rank after §4.1 refetched all 20 references,
  marketdino.pl's 834,554-byte page stored twice, 1.6 MB of a 6.1 MB
  prefetch layer and about 25 of its 50 s. A chain's corporate site says
  nothing about one shop.
- **Cost.** About 25 s per request version before research, and the largest
  layer of every run.
- **Fix, proposed.** Carry a reference already fetched in the run into the
  new prefetch, by candidate and URL, as discovery carries a pass. Keep the
  text extract and not the raw HTML, or cap its size. A cross-run research
  cache by claim with a maximum age needs D-06d amended
  (docs/plan/engineering.md, *Reuse a previous run's worker results*) and
  is not this fix.

### 11. Prefetch geosearches a candidate with no link

*Decided*. Item 6, P1-20.

- **What happens.** A candidate without a `wikipedia`/`wikidata` tag reaches
  the worker with no page; its name search returned a village, the town and
  a railway line on Polish inflection.
- **Fix.** A Wikipedia `list=geosearch` at its coordinate (300 m): the
  nearest one to three articles with their distance as leads, and the
  summary of the nearest within about 50 m (a starting figure) fetched. Only
  a coordinate is sent, which D-19 already allows for Overpass.
- **Checked 2026-11-18.** Geosearch found *Zamek w Pieszycach* at 2 m and
  *Pałac w Grodziszczu (powiat ząbkowicki)* at 177 m, and no article for the
  viaduct (nearest *Przełęcz Srebrna*, 28 m) — correctly none.

### 12. What the prefetch hands the worker, and what it is for

*Not yet triaged* (the prefetch format review, 2026-11-21, measured offline
on the recorded runs since 2026-11-18, with no worker run). Item 12.

- **The question** was whether the website text should be raw, stripped (as
  now) or markdown. The measurements put it elsewhere:
  - *The worker never sees a fetched page.* WebFetch converts the page to
    markdown and has a smaller model answer the worker's prompt. The worker
    gets that answer, 0.2–2.2 KB, about 1 KB typical. Searches cost the
    worker more than fetches: 2–5.5 KB each, 21 KB against 6 KB for sights in
    `20261121T192906Z`.
  - *Stripped text is the right form of a page.* Over 17 unique recorded pages,
    the raw HTML is 3.8 MB, the stripped text 135 KB and markdownify's output
    173 KB (+28%, nearly all link and image URLs). Markdown adds headings
    only: div-based hours grids are lost in both, and markdownify ran the
    cells together (ODIDO: `06:00 - 20:0006:00 - 20:00`). Main-content
    extraction (trafilatura) is 3.4× smaller than stripped text but dropped
    the hours on both Biedronka pages. The two JavaScript-only pages
    (Instagram, Facebook) give 0 bytes in every form.
  - *The website text earns little.* Each call fetched 10–13 websites, and a
    worker read 0–1 of the text files (2, 1 and 0 per run across the three
    2026-11-21 runs). Where one was read, its links pointed to the pages the
    worker fetched next (`spitzberg.pl/godziny-otwarcia/`,
    `hoteldebowy.pl/…/menu-tkalnia`).
  - *Claims citing a prefetch source:* sights 2–4 of 20–30 claims, services
    1–2 of 6–9. Of these, 0–3 per worker cite only prefetch. Their claim
    names were not counted.
  - *The cost is elsewhere.* A format change moves the worker's peak context
    (73–88k) by under 2%. The cost is in the writing call's reasoning (slice
    9c C-3).
- **Its other roles.** Besides the worker's input, the prefetch:
  - narrows research at §4.1 through `first_line`;
  - settles `identity` (D-76);
  - meets a candidate's floor without spending the quota (D-77, D-80);
  - records a source that code can check against a saved copy (D-80);
  - decides the cluster representative, by tag, not by fetched data.

  The Wikipedia summaries carry those roles; the website text mostly does not.
- **Options.**
  - (a) *Prefetch narrows the candidates*, not only labels them: a summary
    showing a place as closed or ruined moves it down or out before
    selection. This needs a `D-` entry, because it moves a judgement into
    the funnel; D-11 holds if code reports and the coordinator decides.
  - (b) *Shrink the website side*: the brief carries its links and the lines
    around hours and price words, or no text at all, leaving pages to
    WebFetch. The raw response and its `Source` stay, for D-80's provenance
    and the floor.
  - (c) *Fetch fewer*: 3–5 of the 20 prefetched candidates reach the sights
    brief. This bears on tasks 9 and 10: fetch what the plan selects, or the
    ranking's top per category.

  Recommended: (b) and (c) within this slice, (a) as an open question.
  Unmeasured: whether page format changes how much a worker reasons. That
  needs slice 9's worker benchmark.

### 13. A candidate the prefetch already settles still takes research

*Proposed* (owner, 2026-12-01, from slice 9d's § Design, round 4, item 16):
it decides what reaches research, as tasks 9 and 10 do.

- **What happens.** Every candidate a research plan carries takes a share
  of the research cap (D-36, A-17), whatever its stop needs. For a short
  stop at a roadside sight, a 5-min look, what the stop needs is that the
  place exists and can be reached; it needs no hours. The prefetch (run
  before §4.1) often holds that already, and research then retrieves it
  again.
- **Case.** Entry 35 of slice 9d (run `20261130T123033Z-single-day-alt`,
  route 2, 0.35.0): the rider asked for "many small stops for attractions",
  5 min each, and named 11 of them for plan v2, 1 h 40 min. Under slice 9d's
  batch E the fill places such stops before research (round 4, items 8 and
  9), so they all enter the research plan, and the cap spreads over 11 more
  candidates.
- **Cost.** A quota spent confirming what the run holds, taken from the
  candidates whose hours or access are in question.
- **Fix, proposed.** A filter after the prefetch: a candidate whose
  prefetch already confirms what its stop needs (it exists, it can be
  reached) takes no further research and no quota. Until it is built, slice
  9d's fill stops enter the research plan as any candidate, the cap
  unchanged.

## The brief

### 14. Claims per candidate

*Decided*. Item 2, P1-16; item 10's first half.

- **What happens.** Every candidate of a topic is asked the topic's whole
  claim list.
- **Case.** 6 of the run's 8 failed sights searches were hours or visit
  lookups for palaces and a viaduct seen from outside.
- **Fix.** `ResearchCandidate.claims`, the topic's list as its default; a
  pass-by carries `identity` alone. The claim vocabulary is unchanged.
- **The worker must defer to the brief's list** (item 10, slice 8d's
  closing run 1, `20261120T075846Z-single-day-alt`, 0.14.0). The plan asked
  for `identity`, `access` and `visit_forms`, because the rider wanted 5-min
  outdoor looks, not visits. The worker reported missing `hours` and
  `visit_minutes` as "a brief fault to fix": its definition lists those
  claims for the sights topic, and it does not defer to the brief's list.
- **Measure** (testing § 7, *The worker benchmark, live*): with task 15.
  The "brief fault" reading has no measure yet: it needs a label with a
  judge on the result's `failed_research` (§ 7, *Adding a case*).

### 15. The first round follows the open claims

*Decided*. Item 3, P1-17; item 10's second half; X-14, X-06.

- **What happens.** The brief's `first_round` lists the candidates not
  prefetched (D-77, `brief.py`), so a prefetch that answered `identity`
  takes a candidate out of the first round whatever claim is still open.
- **Case.** The run's first round (viaduct, Grodziszcze, Pieszyce, Zamek,
  Kościół Pokoju) left out the fortress because its prefetch had answered
  identity; its hours stayed open and got search snippets only.
- **Fix.** The brief's `first_round` puts the rider's stops with open hours
  or access first; a prefetch counts only for the claim it answered.
- **A prefetched candidate is skipped, its page an extract only** (slice
  9e's worker trials, 2026-11-30). The 4 prefetched candidates (the Bardo
  basilica, Pałac w Ostroszowicach, Dwór obronny w Bielawie, Pałac in
  Krzyżowa) each carry one Wikipedia page with an `extract` and no `text`
  file. None is in `first_round`, since the prefetch met their floor.
  Ostroszowice and Bielawa were `not_researched` in 4 of 7 trials, the
  basilica in 1; one worker wrote that their prefetched pages "carry no text
  in the brief". A candidate is counted as covered by a page the worker
  cannot read past its first lines. Bears on task 12.
- **The rider's key question stays open** (X-14, slice 8c's runs 1 and 2).
  The sights worker never fetched the fortress's hours page, although the
  operator's home page linked to it. It spent retrievals on low-value places
  (Lapidarium, Miejsce Hrabiowskie), and the rider's key question stayed
  open. Both workers ran on `claude-haiku-5-5`; whether that is the model or
  the brief (nothing marks which claim matters most) is not established, to
  be checked by slice 9's controlled research-worker tests with the model as
  an axis, not decided from a driven run. In run 2 (Haiku again) sights
  spent 6 of 12 retrievals on searches that found nothing, and Pałac Kornów
  got none (`quota_spent`); no candidate got hours or a visit length. Run 3
  (Haiku again): the fortress operator's page gave the tour forms and a
  booking link, but no Sunday times or length; 6 of 12 sights found nothing
  (a pond, a viewpoint pavilion and an energy centre among them), and
  Jezioro Bielawskie got no retrieval (`quota_spent`).
- **The worker deepens before it goes wide** (`worker_not_breadth_first`).
  Slice 8d's closing run 1 (item 10): Zamek w Żmigrodzie got a second
  retrieval while six candidates had none. Slice 8e's closing runs:
  way/101874509 took a second retrieval while seven candidates had none —
  Pałac Kornów two searches; the viewpoints at km 2.1 and km 34.6, Sucha
  Wielka, Haukohl and Skarszyn one or none, all five with nothing found; in
  the second, the fortress, the rider's stop, took a second retrieval while
  four candidates had none. Every accepted live save on 2026-11-26 carried
  the warning, and slice 8c's runs 1–3 (X-06) too: both workers in runs 1
  and 3, sights in run 2, the rider's fortress deepened first; sights also
  drew `worker_claim_below_bar` in run 1. The warning works; whether a
  rider's stop may take its second retrieval first is the worker contract's,
  and this task's first round.
- **Measure**, tasks 14 and 15 (testing § 7, *The worker benchmark, live*):
  both change the brief the code writes, so the constant cases' `brief`
  digest moves with them. Read `web_calls`, `retrievals_spent` and the S-7
  label (the fortress's hours, 0 of 3 on 2026-11-26) on `sights-constant`,
  and `save_codes` for the order.

### 16. A cluster's members ride in the brief unchecked

*Proposed* (owner, 2026-11-30).

- **What happens.** A candidate that stands for a ranking cluster carries
  the cluster's span and up to 30 member names in the brief
  (`brief.MAX_CLUSTER_MEMBERS`). No step checks a member, and whether a
  worker reads the names is not known.
- **Measured on route 1** (`sights-constant`'s brief, 2026-11-30): 3
  cluster candidates carry 52 member names, 1.6 KB of the 8.2 KB brief
  (20%). Of slice 9e's 7 trial results, 2 name a member, one each; 5 name
  none. Route 2's brief not yet measured.
- **Fix, proposed** (owner). A member nothing checks is not in the brief;
  what the report or the coordinator needs of it is basic knowledge gathered
  without a retrieval, from its Wikipedia link where it has one (the
  prefetch's kind of source).
- It changes the brief the code writes, so the constant cases' `brief`
  digest moves with it.

## The worker's result

### 17. A worker writes each fact once

*Decided* (P1-21 a–c, e), designed here with the research rework (owner,
2026-11-30). Item 7.

- **What happens.** A worker writes the same fact in several fields, and
  fields the tool could fill.
- **Case.** In the run the fortress's hours were in `notes` (497 chars), its
  `uncertainty` (106) and a top-level entry (371), with `failed_research` a
  fourth wording.
- **Fix.**
  - (a) A candidate's open claim is its `uncertainty`; the result's
    top-level `uncertainties` is derived by `save-worker-result`.
  - (b) An unwritten claim of a researched candidate is filled `not_found`
    by the tool.
  - (c) The worker writes the reference; the tool fills name, kind and
    kilometre from the pass (D-37 already rejects a mismatch).
  - (e) `notes` answers the brief's `question` for the candidate and
    nothing else, with a character cap.

  The worker's reading load is slice 8c's (P1-21 d). It changes the
  WorkerResult contract the worker writes (a minor version) and the worker
  definitions' text.
- **`notes` repeat the claims** (owner, 2026-11-30). In four
  `sights-constant` results of 2026-11-26 and 2026-11-30, `notes` is
  1.8–3.2 KB of 12.5–14.9 KB, the largest field after the claims
  (2.4–3.0 KB).
- **A worker writes its candidates without `name`** (smoke run
  `20261130T132422Z`, route 1, 0.35.0, the planner on Sonnet at high). The
  sights worker (Haiku, medium) wrote all 8 candidates with their OSM
  reference, kind and claims and no `name`; `save-worker-result` refused
  twice (`invalid_plan`), and the coordinator copied the names from the
  brief by script: two refused saves and a coordinator editing a worker's
  result. Not seen in the 9 `sights-constant` trials or the other smoke
  runs. (c) removes the field the worker can leave out, as merging already
  names a candidate from discovery (`name_from`).
- **Read against the code** (slice 9e, 2026-11-30), for its design:
  - (c) `kind` is not mechanical: discovery's categories (`supplies`,
    `natural`, `toilets`) are not the stop kinds (`resupply`, `meal`,
    `other`), a place can hold several, and food against meal is a
    judgement. Batch 1 named the kinds in the contract, and 6 trials since
    wrote none outside it. Merging already names a candidate from
    discovery (`name_from`), the worker's name kept as `name_as_returned`.
  - A source's `candidate_refs` is what a retrieval was spent on (D-77's
    floor, `research.py`'s spend count), so it stays the worker's; a
    candidate's `source_ids` can be derived from it and the claims.
  - Derivable besides (a): `not_researched` (a brief candidate with no
    claim and no `failed_research` entry), `task`, `brief`; `budget_note`
    and a source's `claim` and `applies_to` need not be written. Kept in
    the stored model and out of the schema the worker writes, the
    scenarios' recorded results still validate.
  - Reach, on four `sights-constant` results (12.1–16.6 KB): the derivable
    fields are 2.4–3.3 KB (16–22%), top-level `uncertainties` 1.4–1.7 KB of
    it; with `notes` (1.8–3.2 KB) and the sources from a log (task 18),
    about 40–50%, `notes` counted whole. The writing turn is 24–29k output
    in the trials with `Edit`, mostly reasoning: the derivable fields alone
    are about 3% of it.
- **A sights worker's cost is its thinking, not its result** (slice 9e's
  worker trials, 2026-11-30). Nine `sights-constant` trials (0.33.5 to
  0.35.0, slice 9e's as-built record at `95ee8af`, *Where a sights worker's
  output goes*), the thinking read from each transcript's
  `output_tokens_details`:
  - thinking is 74–82% of output in every trial (23.7–35.2k of
    30.8–43.2k); the result is 5–7k tokens of the writing turn;
  - results are 11.6–16.6 KB before slice 9e and 13.5–18.1 KB after,
    `notes` 1.6–3.3 KB and sources 3.2–5.7 KB throughout;
  - the writing turn's thinking spreads 13.4–26.0k on identical inputs;
    its median moved from 17.5k (4 trials) to 21.3k (5), a lean inside the
    spread. It would fit the stricter value rules batch 1 named in the
    contract (kind enum, bare number, 300 characters, `tier`, "refused and
    nothing saved"); the thinking is redacted, so this is not confirmed.

  About 25–35k output a sights worker, three quarters of it thinking no
  document keeps. So writing each fact once shrinks the 5–7k the worker
  writes, not the 18–26k it thinks. The lever on the thinking is the worker's effort
  (`effort: medium`, pinned in both definitions by slice 9e) and how many
  rules a value is checked against before the write; a lower effort needs
  its own trials, labels included, since less thinking may also mean claims
  read less carefully.
- **Measure** (testing § 7, *The worker benchmark, live*):
  `sights-constant` and `services-constant`, `writing_turn_output_tokens`
  and `output_tokens` before and after, the result's tokens and the
  thinking read apart, since `writing_turn_output_tokens` is mostly the
  second.

### 18. A worker writes its sources and counts its retrievals by hand

*Proposed* (from slice 9e's design, owner, 2026-11-30), with task 17.

- **What happens.** A worker writes each source whole (id, title,
  publisher, URL, retrieval time) and `retrievals_spent` as its own count
  (D-36: counted as they happen, failed ones included). No record of the
  worker's web calls exists in a run; only `worker_trial.py`'s hook sees
  them, in a trial.
- **Case.** In four `sights-constant` results, the sources' id, title,
  publisher, URL and retrieval time are 0.9–1.5 KB of 12.5–14.9 KB. The
  trials' own count matched the worker's (12 web calls, 12 retrievals), so
  no wrong count is seen yet.
- **A worker invents a retrieval time** (slice 9d #33, dropped there
  2026-11-30 as this task's case). In slice 8c's closing runs (0.23.7,
  X-07) the services worker set `retrieved_at` to `2026-11-21T00:00:00Z`
  because it had no clock time; in run 2 both workers wrote round times
  (`19:30:00Z`, `19:45:00Z`) and said they were approximate; in run 3
  sights wrote `00:00:00Z` on all six sources. An invented time where
  unknown belongs (D-04).
- **A services worker spends retrievals and writes no source** (slice 9d's
  worker trials, 2026-12-02, 0.41.0; sets
  `worker-services-constant-20261202T165653Z`, baseline 2026-11-26): 0
  sources in 6 trials and in the baseline's 3, each spending 3–4
  retrievals.
- **Fix, proposed.** A `PostToolUse` hook on `WebFetch|WebSearch` in each
  worker definition logs each call's URL, time and outcome into the run;
  `save-worker-result` fills `url`, `retrieved_at`, `publisher` and
  `retrievals_spent` from it, a claim cites a URL, and the worker writes a
  source's `title`, `tier` and `limitations` only. The worker then writes
  no time, and what it read is recorded whether it writes a source or not.
- **Why here.** The log is the one exact count of what research spent, the
  measure the quota's design (tasks 14 and 15) reads.
- **Open.** The log's place under D-91, and what a result saved without its
  log (a replay) falls back to; that fallback must not bring a rounded
  `retrieved_at` back.

## The planner and the plan

### 19. A question after research: the planner searches on its own

*Proposed* (owner, 2026-12-03; route 2's re-recording): who researches and
how a town's attractions are found is the funnel this slice designs.

- **What happens.** After research had closed, the rider asked «is there
  more to see in Żmigród instead? 30-40min there could be interesting
  alternative». In one turn the planner ran six `query-places` calls, one
  per tag (`historic=castle`, `monument`, `memorial`, `tourism=attraction`,
  `viewpoint`, `artwork`) over km 0–4, since one call lists the 20 quickest
  to reach, and one `WebSearch` («Żmigród co zobaczyć zabytki park pałacowy
  zamek rynek ratusz»). Its reply listed the palace ruins, the Rynek and
  Kolumna Maryjna, the dragon sculptures, and cited five web pages.
- **What reached the plan.** Nothing uncited: the Zamek stop cites the
  sights worker's sources (`research-sights-1-zmigrod`), its 25 min is the
  rider's, and the column and the dragon went in as unresearched leads,
  the sights quota spent. Neither the skill nor the procedure says whether
  the planner may search the web itself.
- **What the geo search could not give.** What is worth seeing: OSM tags
  find what is there, not what ranks. The ranking already treats a town
  centre as one candidate (`cluster`).
- **Options.** (a) Allowed for finding candidates, written in the skill:
  nothing from it reaches the plan without a worker's source (as the run
  behaved; the source checks enforce it). (b) Forbidden; a follow-up brief
  to a worker instead, a worker run for each such question. (c) A town
  query over the ranking's clusters, one call where six were made. (a) is
  recommended now, (c) with this slice's funnel.

### 20. A stop keeps its bare OSM name

*Proposed* (slice 8e's closing runs, owner, 2026-11-23).

- **What happens.** A stop takes its name from the pass or the merged
  candidate, which is the OSM `name`.
- **Case.** The Krzyżowa stop is "Pałac" (way/256692653) in the plan and in the
  report's *Verified and leads*, while its merged identity holds «Historic
  palace in Krzyżowa village» from the Wikipedia article «Pałac w Krzyżowej».
  `resolve-stops` also needed `settlement: Krzyżowa` and a settle, since two
  places in Krzyżowa are called «Pałac».
- **Seen again** (slice 9e's worker trials, 2026-11-30): the workers renamed
  "Pałac" (way/256692653) to "Pałac w Krzyżowej" or "Pałac (Krzyżowa)" in 7
  of 7 results.
- **Cost.** The rider reads a stop that names nothing.
- **Fix.** A rule question: whether a confirmed identity's title may name a
  stop (D-41 keeps names from the merge, not a worker's string).

## From the owner's review of the worker documents (2026-12-03)

Inline notes on the worker definitions, the shared contract and the skill,
kept as commit `ab53f74` (tag `notes-2026-12-03`, branch `docs-review`): the
commit's parent is the text they were written against, so
`git show notes-2026-12-03:<path>` reads each note in place. An entry cites
it as *path § section*; the quoted words are the owner's. An entry is deleted
when its task resolves it, and the tag stays as history. What is not 9b's is
slice 9c's § *From the owner's review of the skill and the specification*.

| Task / batch | Anchor | Owner's words | Kind | Revisit when |
| --- | --- | --- | --- | --- |
| 17 (b, c), E | research-worker.md § The bar | "should researcher contain that rules or a tool postprocessing results? do we need to spend time/tokens on cheap reasoning?" | design input | E is designed; the bar and the status checks move to `save-worker-result` |
| 17, E | research-worker.md § What you return, § A status per claim | "potentially something to autogenerate in compact form"; "so many rules to follow and ignore" | design input | E: the field list is generated from the model |
| 17, E | research-worker.md § What you return | "research failures deserves a section to remove duplication with skills" | text fix | E's rewrite of both definitions |
| 17, E | research-worker.md, all | "take document as whole and rewrite/reorganize to minimize repetition and create cleaner sections" | text fix | E, so the document is rewritten once; repeats named: quota ("3rd time"), the first-round order ("heavy overlap with before you start"), "nothing to research" ("in multiple places") |
| 17 (c), E | plan-trip/SKILL.md § 5c (merge); "are repairs really needed??" | the repair files of D-96 | structural | 17(c) lands: with `name` and the reference filled by the tool, the refused saves behind a repair go |
| 17 (a), E | research-services.md § What a dependency with no answer obliges you to say | "I'm quite confused why this section exist, what is a dependency?" | text fix | 17(a): top-level `uncertainties` derived, the section rewritten |
| 18, E | research-worker.md § What each candidate costs ("Set `retrieved_at`…"); "You *may* carry your own record" | "how and when?" | design input | 18: the log gives the order and the time, the worker writes neither |
| 14, F | research-services.md (opening), research-sights.md; research-worker.md § Before you start | "brief now specifies what to check … maybe better to trust that more"; "tldr; if you get a brief follow it"; "Is brief really so open for interpretation?" | design input | 14: the worker defers to the brief's list |
| 14, F | research-worker.md § The brief, `question` | "not clear to me, why question is needed?" | structural | 17(e): `notes` answers the `question`; keep or drop the field |
| 14, F | research-sights.md § What you are to settle | "potentially scope should be narrowed on brief/plan generation"; "rider preferences can help to limit claims to check, no tours means a lot of research can be skipped. Optionally scheduled later when rider changes mind" | design input, new | 14: the claims a candidate carries follow `stop_preferences`; a later change re-opens them |
| 14, F | research-sights.md § What you are to settle (2) | "potentially separate, if there is potential access, then check hours" | design input | 14: `hours` asked only where `access` is open |
| 14/15, F | research-sights.md § What you are to settle (after 3) | "where is cut off? when claim X fails don't start X+1" | design input, new | 15: a stop rule between a candidate's claims, with the quota's design |
| 15, F | research-sights.md § Why this topic is the deep one; § What you are to settle (1); research-worker.md § Before you start ("which is why `first_round` leaves it out") | "is prefetch from wiki a presence confirmation?"; "is this still required when prefetch has basic info?"; "something to address, mentioned in other documents is prefetch confirmation for any claim?" | design input | 15: a prefetch counts only for the claim it answered (with 12, 13) |
| 15, F | research-sights.md § Where your depth stops (after "A lead the rider can close") | "both breadth first and quota sometimes fail. My long term idea: delegate research to smaller research tasks (opening hours, separate from costs etc), write research iteratively to be more responsive and enforce breadth first, also more dynamic or open for new research tasks. heavy report io can be replaced this way. Paired with a research cache 'knowledge_repository' across research items and runs (chains of stores, country shop opening hours standards)" | direction | after 9b: needs 18's log first; the cross-run cache is task 10's, which needs D-06d amended |
| 16, 5, D | research-sights.md § Where your depth stops (cluster) | "clusters are bit confusing at the moment, every item in cluster should be covered by prefetch, then representatives are just research topics. In the end cluster can be presented in more comprehensive way and brief is cleaner" | design input | 16's fix, with 11 (geosearch gives every member a page) and 5 (the representative) |
| 15, 7, 19 | research-worker.md § What you research, and what you do not | "that opens whole new path for research and candidates, is that justified to consider? It doesn't have ranking etc." (a candidate the worker finds, `osm_*` null) | rule question | 19 is decided: whether a worker's own find may reach the plan |
| 14 | research-worker.md § What you research, and what you do not; § The quota | "again, not really useful to point out what researcher shouldn't check. More focus on what it should do" (three places) | text fix | E/F rewrite: say what to do, not what to leave |
| 5, 4 | research-worker.md § Only what the brief carries | "looking for things rider mentioned should happen before brief if it has to" | design input | 5: what the rider asked for is lifted before the brief is written |
| 2 | plan-trip/SKILL.md § 1 (`extra_categories`) | "should all potential categories be mentioned here?" | text fix | G (skill text); the pass names what it set aside in its response |
| 7 | plan-trip/SKILL.md § 5a, "An unnamed place is not a research candidate" | "another spec?" | text fix | 7 decided: the rule's wording follows |
| 1 | plan-trip/SKILL.md § 3, "An empty answer deserves one check" | "are technical details relevant here? is service message not clear enough?" | text fix | the tool's warning says it; the skill drops the detail |
| 8 | research-services.md § Research your brief, as given | "are details like 'stretch between the day's stops holds' needed? it's going to be outdated at some point" | text fix | 8: the triggers are in the response; the definition says it in general terms |

## Not decided

Its design, its order against 9, and its *Done when* — a request-level
outcome would be a rider's stop whose hours research settles on the first
round, measured on route 1 with the same request.
