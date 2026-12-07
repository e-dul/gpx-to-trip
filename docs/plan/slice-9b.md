# Slice 9b — discovery and ranking: what reaches research

**Status: in progress.** Batch A (tasks 1, 2) built 2026-12-03; B (tasks
3, 4, 5, with 8) 2026-12-04, 0.43.0; C (tasks 6, 7, 11) 2026-12-04, 0.44.0;
D (tasks 9, 10, 12, 13) 2026-12-05, 0.46.0, its build decisions accepted by
the owner as they stand and read at the driven run (owner, 2026-12-05). Each
has its design and as-built sections below. Batch F, the last, which takes
E's task 17 and G's task 20, designed 2026-12-05 (§ *Batch F's design*),
built 2026-12-06, 0.47.0, with the worker documents' rewrite (§ *Batch F as
built*); its build decisions are the owner's to review, after the owner's
own test run (owner, 2026-12-07). Worker trial sets
1–3 run 2026-12-07 (§ *Measuring what reaches research*, *Sets 2 and 3*);
the smoke run on F the same day, closed with every label met; of the items
open after them (*Open after sets 1–3*), 1, 4, 6 (c) and 8 built
2026-12-07, 0.48.0, and 7 moved to docs/plan/future.md; sets 4 and 5
run 2026-12-07 (T5 dropped, sets 6 and 8 moved to slice 10a), set 5 rerun
with the links asked for, item 9 built and `sights-constant`'s baseline
written, 0.49.0; item 2 decided (c); item 3's `services-constant` baseline
written and item 6 (a) run, (b) moved to slice 9c; the driven run done
2026-12-07 (§ *The driven run*), its four fixes built; left: the review of
F's build decisions, the Overpass bench and § *The close*. Task 18 dropped and task 19 and T7 moved to
docs/plan/future.md, V2 (2026-12-05). What the batches change for the rider
is read at the driven run at the slice's close (§ *Batches*). Filed 2026-11-18 (owner) as the
research-funnel findings of pass 8b-1. Its place in the sequence is
PLAN.md § Slice order.

**Scope** (owner, 2026-11-27, 2026-11-30): what reaches research — the
discovery pass, the ranking, the prefetch and the brief — and the worker's
result contract. Tasks 14, 15 and the brief-fault reading are here because,
with a fixed retrieval quota, they change which pages are read, not what
research costs; task 17 because what the tool could derive is about 3% of
the writing turn, so it is designed with the `notes` cap, one change of the
WorkerResult contract. Task 18 is dropped (owner, 2026-12-05): research
redesigned as a list of small tasks is docs/plan/future.md's, V2.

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

**A smoke run comes before the driven run** (owner, 2026-12-06): route 1's
smoke scenario (testing § 13) on the code under test, after the worker trials,
so a handoff F's code or the rewritten worker documents broke shows before
the owner drives. It needs the owner's go, as the trials do; what it finds is
fixed or filed before the driven run.

**The driven run comes at the slice's close** (owner, 2026-12-03), after
the batches and the smoke run: task 1's live Overpass time is read from its `overpass_query`
events, and every batch's rider-visible outcome from the same run.

**F's code first, the worker documents and the trials once**
(owner, 2026-12-05; E merged into F the same day). Both batches change the same worker documents —
research-worker.md and both definitions, § *From the owner's review* — and
both move the worker baselines. The code is built and replayed in
increments; the documents are rewritten once, after F's code, against the
final result contract and brief, with the skill's §5 text, and the live
worker trials run once after that. Between the code and the rewrite the
worker documents describe the old result fields, which only a live run
would read. Nothing waits on a measure first: the worker's web calls are counted
by `scripts/measure/transcript_stats.py` in a driven run and by
`worker_trial.py`'s hook in a trial.

**The slice's outcome** (moved from a closing *Not decided* note,
2026-12-05): a rider's stop whose hours research settles on the first round,
measured on route 1 with the same request — the fortress, S-7 in the worker
trials.

**The close** (owner, 2026-12-05), after F, T3–T6 (§ *Measuring what
reaches research*), the smoke run and the driven run, evaluated before the
slice closes:

1. Each test's outcome is recorded against the question it decides, and the
   driven run against the slice's outcome above.
2. An outcome that picks between options the design already holds (a page's
   text in the brief or not, a chain's homepage left to the store) is built
   here, as one closing increment.
3. An outcome that changes a rule or calls for new work goes to the next
   slice or to docs/plan/future.md, with its evidence.
4. The owner approves the final state.

**The batches are building blocks; the decision is the slice's close**
(owner, 2026-12-05). The scope is spread over batches to keep each
increment small, so a batch's build is not the verdict on the research it
feeds. The closing decision is taken with all the data in place: the driven
run, and the trials of § *Measuring what reaches research*.

| Batch | Tasks | After | Why this cut |
|---|---|---|---|
| **A. Discovery** | 1, 2 | — | 1 changes every query's text, so every cache key (D-20) and every Overpass recording (D-100): re-recorded once, at the end of A, and every later sweep and replay reads the new places. 2 moves the minor kinds' cut from the ranking into the pass; filtered after the fetch it changes no query (engineering.md), a name clause in the query would. |
| **B. The ranking** | 3, 4, 5 | A | 3's sweep over `historic` values and 4's filter read the pass after 2. 5 decides what is lifted and which member represents a cluster, which is what the prefetch then fetches. |
| **C. Candidates with no starting point** | 6, 7, 11 | B | 11's geosearch gives a linkless candidate a page, so 6's rule ("no `website`/`wikipedia`/`wikidata`") is fitted after 11 is designed, or it is fitted to a gap 11 closes. 7 is the same candidates reaching the plan. |
| **D. The prefetch** | 9, 10, 12, 13 | B, C | All four decide what the prefetch fetches and what it settles, given the ranking and what the run already holds. 12(a), a prefetch moving a place down or out, feeds back into B's order and needs its `D-` entry. |
| ~~E. The worker contract~~ | — | — | Merged into F (owner, 2026-12-05): task 18 dropped, and what is left of 17 is small. |
| **F. The brief and the worker's result** | 14, 15, 16, 17, 20 | D | Each changes the brief the code writes or what the worker writes, so the constant cases' `brief` digest and the worker baseline move once, and the worker documents are rewritten once (below). 15's "a prefetch counts only for the claim it answered" needs D's record of what it answered, and 13's filter decides who is left to order; 16's members' facts are a D fetch. 17(b), reversed at F's design, records an unwritten claim as never reached, against the candidate's own list, which 14 introduces. From 17 besides: (c) the tool fills `name` and `at_km`; the bar and the ride date checked at save (§ *From the owner's review*); (a) and (e) as text only, in the rewrite. 20 reads the prefetch record D writes, as 15 does. |
| ~~G. Independent~~ | — | — | Emptied (owner, 2026-12-05): 8 built with B, 19 moved to docs/plan/future.md (V2), 20 folded into F. |

### What batch B's design hands the other batches

Written at B's design (2026-12-03) for each later batch's design to read;
the evidence is § *Batch B's design*.

- **C (tasks 6, 7, 11).** B's second band (a place without a `wikipedia` or
  `wikidata` tag ranks after every place with one, in its priority group)
  answers task 6's "does a candidate with no starting point rank lower":
  it does. What is left to 6 is whether it reaches the first round at all.
  The starting point B reads is a tag, so a page that 11's geosearch finds
  for a linkless place comes after the ranking: whether that moves the
  place back into the first band is a re-order after the prefetch, D's
  12(a), not B's. `website` is not a starting point in B's band (it lifted
  a restaurant in a listed building on route 1); 6 states its rule with
  `website` (D-79's `starting_points`), so the two are reconciled at C.
- **D (tasks 9, 10, 12, 13, 16).**
  - *Clusters* (owner, 2026-12-03): "cluster items should be ranked,
    prefetched, then consulted with the rider". B leaves the
    representative's notability to D: Kościół Pokoju (UNESCO, `heritage=1`)
    stays absorbed under Stara synagoga on route 1, both carrying a starting
    point and the synagogue nearer (97 m against 630 m). `heritage=1` is the
    one value that separates them (`heritage=2` is on about 30 town
    buildings of route 1, a clinic among them); not adopted in B.
  - *A cluster of hills.* Route 1's km 10–11 cluster is 43 peaks and saddles
    and no attraction: the density counts `natural` in reach, so a ridge is a
    "centre". For D's cluster rework.
  - *The rider's choice at §4.1* (owner, 2026-12-03: "with better ranking
    maybe top 16 can be used? … what I ment was to give user more choice,
    not sure if that's best way"). Today §4.1 names the places research
    would take, about the quota. Three ways to offer more:
    (a) a longer list in rank order, say 16, the first 12 marked; ranks are
    dealt round-robin over the quota's spans, so ranks 13–16 are the second
    picks of the first four spans only, the start of the day;
    (b) one runner-up per pick, from the same span ("Pałac w Rudnicy, or
    Fort Wysoka Skała nearby"): a like-for-like swap at the same point of
    the day, the count following the quota, at the cost of up to twice the
    names in the message;
    (c) a cluster's members, the owner's "consulted with the rider" above.
    Each needs the prefetch to reach what is shown, so every name carries
    its first line. Recommended (accepted, 2026-12-03): (b), designed in D
    with (c), one exchange and one prefetch scope. B leaves
    `prefetch.DEFAULT_LIMIT` at 20.
  - *The prefetch limit* (measured at B's design). The limit is 20
    candidates *with a reference*, both topics interleaved by rank, so it
    is shared between the sights and the services. Picked per limit on the
    replays (sights under B's order with the rider lift, in brackets those
    within the top 12; services unchanged):

    | Route, order | limit 12 | limit 16 | limit 20 |
    | --- | --- | --- | --- |
    | route 1, today | sights 6 (2 of the top 12), services 6 | 6 (2), 10 | 8 (2), 12 |
    | route 1, B | sights 10 (10), services 2 | 14 (12), 2 | 17 (12), 3 |
    | route 2, today | sights 6 (5), services 6 | 7 (5), 9 | 8 (5), 12 |
    | route 2, B | sights 8 (8), services 4 | 8 (8), 8 | 8 (8), 12 |

    B's order front-loads the sights that carry a reference: 12 of the top
    12 on route 1 (2 today), 8 on route 2 (5 today). At 20, B already reaches
    the first 17 sights of route 1 and all 8 of route 2 with a reference;
    the services' share falls to shop websites at ranks 18–45 (task 10: "a
    chain's corporate site says nothing about one shop"). A limit per topic
    is tasks 9 and 12(c)'s; (b) above sets how far the sights' must reach.
  - *Moved ranks move the prefetch recordings*: places newly in the top
    need a live prefetch record or stand-ins at B's build.
- **F (tasks 14, 15).** B lifts the rider's stops, a rest at a pass
  included (route 1's Przełęcz Wilcza), into the sights ranking; what such a
  stop is asked is 14's claims per candidate, so a lifted break costs
  `identity` alone once 14 lands.
- **G (tasks 8, 19; 19 since moved to docs/plan/future.md).** The lifted entries carry trigger `rider` in the
  sights topic, so task 8 (`trigger` always present on `top`, null where
  unset) is built with B. 19's town query reads clusters whose members are
  now ordered by B's key. A set-aside kind (B's item 1) is invisible to
  `query-places`: route 2's Kolumna Maryjna (`historic=monument`) would not
  have come up when the rider asked about Żmigród; 19 decides whether a town
  query reads the set-aside places too.

### What batch C's design hands the other batches

Written at C's design (2026-12-04); the evidence is § *Batch C's design*.

- **D (tasks 9, 12, 16).**
  - *A geosearched page does not re-band.* A linkless sight that geosearch
    gives an article keeps its rank in the second band; moving it up is a
    re-order after the prefetch, 12(a).
  - *The geosearch reach is the sights' quota, apart from the limit*
    (amended at the build, owner, 2026-12-04; rule 2). C geosearches the
    linkless sights among the sights topic's first ranks, as many as its
    quota; the limit of 20 and the services are not involved. The limit per
    topic (tasks 9, 12(c)) may fold the two together.
  - *Cluster members.* The owner's note (§ *From the owner's review*, row
    16, 5, D: "every item in cluster should be covered by prefetch") is
    C's acceptance rule applied to a cluster's members: an article by a
    shared name word, within 300 m.
- **F (task 15).** Whether a linkless candidate's first-round retrieval
  comes before a page-holder's second. C keeps D-77 as it is: every
  candidate one retrieval before any a second, so the rider's and the
  quota's linkless candidates take theirs; the trials' four failed there.

### What batch D's design hands the other batches

Written at D's design (2026-12-05); the evidence is § *Batch D's design*.

- **F (tasks 14, 15, 16).**
  - *What a page answered* (rule 4): the prefetch record's claim per entry
    is what task 15's "a prefetch counts only for the claim it answered"
    reads. Only a tag-reached Wikipedia summary answers, and only
    `identity`; a geosearched page and a website answer nothing. D leaves
    the first round and the floor as they are: a prefetched page still
    takes its candidate out of the first round, until 15 decides.
  - *A cluster's tiers* (rule 6): only tier 1, the representative, is a
    candidate; tiers 2 and 3 are the rider's at §4.1. Task 16's "a member
    nothing checks is not in the brief" follows.
  - *The tests* T1–T6 (§ *Measuring what reaches research*) are recorded
    with F, whose brief change moves every baseline; T1 and T2 are offline.
- **G (task 19, since moved to docs/plan/future.md).** A town standing for a large cluster (rule 6c): a
  position, no research candidate; the town query decides it, the V2 idea
  in docs/plan/future.md § *Systematic candidate selection*.
- **Outside the batches: Biedronka's and Żabka's facts in the store**
  (owner, 2026-12-05: "biedronka and zabka should also get fixed opening
  hours in facts store if possible"). The store grows by the extraction
  skill only, each run on the owner's go (D-101 §8). It holds Dino's
  standard hours; for Biedronka only the 2026-12-06 trading Sunday and "the
  hours on its website are indicative; a shop's current hours are posted at
  the shop", so a Biedronka standard would be a lead at best; Żabka nothing.
  Sources: the runs that cited them (`20261123T200022Z`,
  `20261130T123033Z`) or pages the owner names. With them, rule 7 skips
  those brands' homepages; their shop pages are still fetched.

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

### Batch B's design

Owner, 2026-12-03, over tasks 3, 4 and 5: rules 1–7 decided, the open
choices by the recommendations ("ok follow recommendations"); rules 6 and 7
from the review of what the weight does (owner: "maybe also weights needs
adjustments"). Item 0, what
the rider chooses from at §4.1, moved to D (*The rider's choice*, below).

**What the ranking does today.** Inside a span, `ranking._key` orders by the
rider's priority category, then named before unnamed, then the nearer to the
track; the spans are filled round-robin (D-78). Nothing in the order reads
what a place is or whether it can be researched, and the research ranking
never reads `weights.py`, which places stops only. So task 3 is two halves in
two modules: the research order (Grób rank 3 of 77) and the stop weight
(`weights.place_class` makes `historic=tomb` a `sight`, which is how the 1-h
rest went to Grób).

**The rules.**

1. **A glance is a minor kind, set aside by discovery** (decided: one
   mechanism, task 3). The minor kinds (D-84) grow by the values the sweep
   found, grouped under kind names: `memorial` adds `monument`, `tomb` and
   `grave`; a new `marker` holds `stone`, `boundary_stone` and `milestone`; a
   new `exhibit` holds `cannon`, `aircraft`, `tank`, `locomotive`,
   `railway_car`, `vehicle`, `plough` and `roadroller`. `MINOR_KINDS` becomes
   kind name → tag pairs, and a multi-valued tag matches by any of its `;`
   values: `memorial;monument` (Pomnik poległych, route 1, rank 5 today)
   escapes batch A's exact match, a local fix with it.
   - *How a set-aside kind comes back* (batch A, as built): the rider's words
     go into `preferences.extra_categories` as the kind's name ("penance
     crosses" is `marker`); `save-request` writes the version; the next
     `find-places-along-route` moves that kind's places back from the carried
     pass, with no query. A stop the rider names is matched among the
     set-aside places by `resolve-stops` whatever the request says (D-84,
     `Discovered.set_aside`).
   - *A kind brought back is ranked, not put first.* A restored place is an
     ordinary place of the pass: it ranks as any attraction under rule 2,
     and almost no glance carries a `wikipedia` or `wikidata` tag, so it
     lands in the second band, behind every place with a page; at a quota of
     12 it may not reach research. Putting it first is the interest list's
     (rule 3): a rider who wants roadside shrines first names
     `wayside_shrine` in both fields. Each field keeps one meaning:
     `extra_categories` brings a kind back, `interest_categories` puts it
     first (decided as recommended; rejected: naming a kind in
     `extra_categories` also puts it first, one field with two meanings).
     For a stop, a restored place weighs as the `glance` class, 0.5 for a
     break or a visit (rule 7), where today it weighs nothing; intended, the
     rider asked.
   - *The weight's glance exclusions go* (owner: "if possible remove
     weights"). A minor kind is in the pass only where the rider asked for
     it, so it is weighed as an ordinary class (rule 7): `place_class`'s
     `None` for a minor kind and `candidate_weight`'s exclusions of a minor
     kind from `priority` and `preferred` are removed, and D-87's "neither
     lifts a minor kind" with them. A-19's fifth case (a break at an
     artwork, Skrzat Milicki Stawek) is restated as discovery's: the artwork
     is not in a pass whose request did not ask for it.
     `test_case_5_a_break_does_not_settle_on_an_artwork` and
     `test_a_minor_kind_takes_no_kind_priority_or_preference` change with
     it. `settlements.py`'s use of `minor_kind` (a settlement's names leave a
     minor kind out, D-83) stays.
   - Rider-visible: two new names the request accepts, more kinds in the
     pass's `left_out` line.
2. **A place with a starting point ranks first** (decided, option (a):
   "not perfect but good enough as an improvement"; task 3). Inside each
   priority group the spread runs twice: first over the places carrying a
   `wikipedia` or `wikidata` tag, round-robin over the spans, then over the
   rest. A span's only place no longer outranks a denser span's best unless
   both are of one band. `website` does not count (on route 1 it lifted
   Restauracja Wieża, a restaurant in a listed building). D-78's "rejected:
   a tag-prominence score" is amended: this is an order by what research
   can start from, the test the cluster representative already used, not a
   summed score; the order without it put the rider's fortress 100th.
   Rejected: (b) the starting point as a tie-break inside a span with the
   spread unchanged (the fortress reaches 16, Grób stays 2: its span holds
   nothing with a page); (c) nothing here and task 4's priority instead (the
   linkless Ruiny wieży, 4.3 km off, Wiszący wiadukt and Esplanada stay in the
   top 10).
3. **Interest by what a place is** (decided as recommended, task 4; owner:
   "user not requesting that yet is not reasonable reason to defer").
   `interest_categories` names discovery's categories (D-53), and
   `attraction` holds castles, museums and viewpoints alike. The classes
   `weights.place_class` already draws inside `attraction` become values the
   request accepts beside the categories: *historic* (a `historic` tag:
   castles, palaces, manors, churches, ruins, forts, archaeological sites),
   *viewpoint* (`tourism=viewpoint`), *museum* (`museum`, `gallery`, `zoo`,
   `aquarium`, `theme_park`); `attraction` still covers all four. The minor
   kinds' names are accepted too, for a rider who wants a kind first (rule
   1). Both recorded requests state such interests in words: route 1
   "interesting historic places close to my path", route 2 "palaces would be
   welcome", "nice viewpoints would be welcome", "time outside and activity
   instead of guided tours"; both were mapped to `attraction`. Measured with
   rules 1, 2 and 4, the top 16:
   - route 1, `historic` for `attraction`: no change; 14 of the 16 are
     already historic, the other two the rider's lifted lake and pass;
   - route 2, `historic` and `viewpoint` for `attraction`: three palaces in
     (NATURUM's open-air museum, tagged `historic`; Pałac w Suchej Wielkiej;
     Dwór w Siedlcu), two museums and Opuszczony Drewniany Dom out, matching
     "palaces welcome" and "instead of guided tours". The one named viewpoint
     is already a cluster's representative; most viewpoints are unnamed and
     reach the plan as the pass-by list.

   The cases it adds: a second level of the vocabulary D-53 publishes;
   `priority_rank` takes the place, not its category, and every caller reads
   the one predicate (`ranking`, `resolve`, `stops`, the weight's `priority`
   term); the classes renamed to the interest's names (`sight` → `historic`,
   `view` → `viewpoint`; `glance` added, rule 7). Removed: the agent's mapping of "historic places"
   onto all of `attraction`. Rider-visible and a stored shape (the request's
   enum): the skill's §1 mapping examples and D-53 change with it.
4. **The rider's stops rank first** (decided as recommended; task 5). Every
   stop of the selected day that a request line asked for is lifted to the
   head of its funnel, in route order:
   - a stop resolved to a place lifts that place as its own entry, never a
     cluster member (the rider named it, not the centre);
   - a stop resolved to a position inside a cluster's span lifts the cluster
     (route 1's Bardo and Świdnica);
   - a position outside every cluster lifts nothing;
   - a place the cut keeps out (`unnamed`) stays cut, and
     `research_candidate_unsearchable` still reports it; a declined place is
     never a rider's stop.
   All of the rider's stops, a break included (route 1's Przełęcz Wilcza),
   one rule; what a break is asked is task 14's. No new input: the ranking
   reads the selected day it already takes (`candidate_id`, `resolution`,
   `placement.place_ref`), today for the services only. The lifted entries
   carry trigger `rider`, so task 8 is built with B. Build detail:
   `apply_ranking`'s departure count (`within`) leaves out the lifted rider
   entries, or the planner draws false departures.
5. **A cluster's representative is the member the order puts first**
   (decided; task 5): priority, then the starting point, then a name, then
   the nearer, one key for both. It replaces "the first member carrying a
   starting point, then the order", under which a peak with a Wikidata tag
   stood for a cluster of attractions under an attraction priority. On the
   two routes it changes one cluster: route 1's km 20–21 from the peak
   Chochoł Mały to Kawaler, a work of the fortress. Which member is the most
   notable is left to D (owner: "claster items should be ranked, prefetched,
   then consulted with ridder"; § *What batch B's design hands the other
   batches*).
6. **A place the rider picks for research reaches the plan** (decided,
   owner, 2026-12-03, with no new request field: "there should be already
   preferences that impact weights").
   - *The problem.* An addition at §4.1 is a request version naming the
     place, carried by the research plan as `selected_by: rider` (D-67).
     Stop placement reads neither: its one link to research is the
     `researched` term (D-60). A pick becomes a stop only where the rider
     gave a stop line (placed by decision, lifted by rule 4), or where a
     rule-placed break's window holds it and it wins the weight. Inside a
     window a researched pick usually wins already (a researched palace
     with Wikidata under an attraction priority: 1 + 1.0 + 0.5 + 0.25 + 0.5
     + 0.5 = 3.75 for a break, a named viewpoint 3.25); where research spent
     nothing on it (`quota_spent`) the two tie at 3.25 and the smaller detour
     decides. Outside every window no weight helps: "a weight orders; it
     never admits" (D-87). The asymmetry: a decline holds for the whole plan
     (`declined_places`, read by the ranking, placement, `resolve-stops` and
     `validate-plan`); an addition holds for research only.
   - *(1) The weight.* The `priority` term (+0.5) also counts a place the
     rider named: `selected_by: rider` in the run's newest research plan,
     read as placement reads the merged research for `researched`. No request
     field and no new term; with rule 3, `priority` reads "the rider's
     interest: a class, a category, or a place they named". It decides the
     tie above.
   - *(2) A reading.* A place the rider picked that no stop of the day takes
     is reported with what a stop there would cost, its minutes and its
     detour, priced by code. §5 puts it to the rider in the message that
     carries the fill proposal (procedure §5, D-68). The pattern of the
     proposal's readings `supplies_gap` and D-89's stretch whose only shop no
     stop takes (`variants.py`): code finds the gap, the rider decides
     whether to stop.
   - Rejected: a request field of wanted places, the mirror of
     `declined_places` (owner: no new field); an addition at §4.1 made a
     stop line (it commits a stop and its minutes before research, where the
     rider may only want to know); the procedure alone, §5 told to offer
     each pick (nothing checks it).
   - Rider-visible: the reading's question in §5's message.
7. **The weight's classes** (decided, owner, 2026-12-03). What a place is
   worth to a break and a visit (`KIND_WEIGHTS`), today → after:

   | Class | Break | Visit |
   | --- | --- | --- |
   | `viewpoint` (today `view`) | 1.25 → 1.0 | 1.25 → 1.0 |
   | `historic` (today `sight`) | 1.0 | 1.0 |
   | `museum` | — | 0.75 → 1.0 |
   | `attraction` (the rest) | 0.75 | 0.75 |
   | `glance` (new: the minor kinds) | nothing → 0.5 | nothing → 0.5 |

   - *Viewpoint equal to historic* (owner: "viewpoint probably should be
     equal to historic"). The 1.25 rested on no verdict: the rider's two
     picks over a roof (A-19's cases 1 and 2) were a viaduct and a palace,
     both `historic`. Equal, the rider's interest (rule 3) breaks the tie
     for each rider.
   - *Museum for a visit* (owner: "how museum will be selected for tour?
     just visit?"). The weight never chooses a museum: rule placement makes
     breaks, meals and resupply, and a visit stop comes from a stop line or
     the fill, its place named. The visit table orders only the
     alternatives of a visit position ("1 h in Świdnica") and
     `query-break`'s options. Whether a place offers a guided tour, a walk
     or an outside look is research's `visit_forms` claim, read against
     `stop_preferences`; no tag tells them apart. A museum stays nothing to
     a break, a door seen from outside.
   - *The glance class* (owner: "minor kinds should get some weights"). A
     glance is a single object looked at in passing, not a place visited:
     the minor kinds of rule 1 (wayside crosses and shrines; `memorial`:
     memorials, monuments, tombs, graves; `marker`: penance crosses,
     boundary stones, milestones; `exhibit`: cannons, aircraft, tanks and
     other vehicles on display; artwork). It is in the pass only where the
     rider asked for its kind, and then worth a short stop, below a sight.
     An ordinary class: it takes `priority` and `preferred` as any other, so
     a rider who wants shrines first names `wayside_shrine` as an interest
     too.
   - *Contactable stays at 0.25, equal to documented* (owner: "cantacable is
     probably worth more than documented"; not adopted). At 0.5 alone A-19's
     case 3 fails: without the rider's `prefer`, Dino becomes a plain
     break's pick, its one `website` the chain's `marketdino.pl`, which says
     nothing of this shop (task 10). All four changes together pass, but
     only because another change offsets it. A website's value is to
     research, a place a worker starts from: the ranking's (rule 2), not the
     stop's.
   - The class names are the interest names (rule 3): one vocabulary for
     the request and the weight. Comfort, `named`, `documented`,
     `researched`, `preferred` and `shut_on_arrival` are unchanged.
   - *Measured 2026-12-03:* `tests/unit/test_weights.py`'s case and fixture
     tests (A-19's six cases and the D-31 picks), each change patched alone
     and all four together: view equal, museum equal and glance at 0.5 each
     pass 7 of 7; contactable at 0.5 fails case 3 alone and passes in the
     combination.

**Done when** (relations, on both routes' replays):

- no place of a minor kind is in the sights ranking unless the request
  names its kind;
- within each priority group, every ranked place carrying a `wikipedia` or
  `wikidata` tag ranks before every one without, the rider's lifted entries
  apart;
- route 1's rider places and clusters hold the first ranks, in route order,
  each with trigger `rider`;
- no cluster holding an attraction is represented by a `natural` place under
  an attraction priority;
- a request naming `historic` orders every historic place of `attraction`
  before its other places, in the ranking and in a stop's `priority` term,
  and a request naming `attraction` orders as before rule 3;
- A-19's six cases hold under rule 7's figures, and `weight-cases.json`
  gains Grób Powstańca as a 1-h rest with `prefer: [attraction]` (slice 8e's
  closing run on route 2), which the break does not take;
- a place the rider adds for research weighs `priority` at placement, and
  one no stop of the day takes is a reading of the proposal with its
  minutes and detour;
- `replay_versions.py` shows differences in the ranking, the prefetch, the
  briefs and the departures only, each explained in the as-built record.

**Decisions it amends:** D-78 (the bands, the rider's lift, the
representative, the rejected list), D-84 (the kinds and their groups), D-87
(the glance clause goes; `priority` reads the rider's named places; the
class figures), A-19 (case 5 restated; the class table), D-53 (the classes
and kinds as interest values), D-67 (an addition reaches placement, and the
reading of a pick no stop takes).

**Measured 2026-12-03** (the sweep). Both scenarios replayed offline at
0.42.0 (`replay_scenario.py`), the sights topic of the newest ranking
re-ranked offline under each candidate rule. The `historic` values in reach
(sights funnel, day 1):

| `historic` value | route 1: in reach / named / `wikipedia` or `wikidata` | route 2 |
| --- | --- | --- |
| castle | 15 / 13 / 9 | 8 / 8 / 3 |
| manor | 3 / 2 / 0 | 8 / 8 / 2 |
| fort, fortification | 26 / 25 / 2 | 2 / 2 / 0 |
| church, cathedral, monastery, synagogue | 10 / 10 / 8 | 2 / 2 / 2 |
| ruins, archaeological_site | 14 / 10 / 1 | 30 / 11 / 1 |
| yes, building | 25 / 19 / 1 | 30 / 11 / 5 |
| stone, boundary_stone | 17 / 8 / 0 | 6 / 3 / 0 |
| tomb, monument, memorial;monument | 4 / 4 / 1 | 5 / 3 / 0 |
| cannon, aircraft, tank, plough, roadroller | 8 / 0 / 0 | 8 / 5 / 0 |

Where the cases land (today → rules 1, 2, 4 and 5):

| Place | Route | Today | B |
| --- | --- | --- | --- |
| Twierdza Srebrna Góra, the rider's stop (castle, `wikipedia`, 40 m) | 1 | 100: its span went to Esplanada Fortu Rogowego, 4 m off | 1 (10 without the lift) |
| The km 20–21 cluster (the fortress's works) | 1 | 200, represented by a peak | represented by Kawaler |
| Pomnik poległych (`memorial;monument`) | 1 | 5 | set aside |
| The four linkless candidates of task 6 (Wiszący wiadukt, Pomnik poległych, Pawilon parkowy, Ruiny Fortu Witoszowskiego) | 1 | all in the top 12 | none in the top 14 |
| Grób Powstańca (tomb, 708 m) | 2 | 2: the only named place of its span | set aside (35 as a ranked glance) |
| Zamek w Żmigrodzie; Pałac Kornów | 2 | 12; 11 | 1; 6 |

B's top 12, route 1: the fortress, Jezioro Bielawskie, Przełęcz Wilcza, the
Bardo and Świdnica clusters (the rider's), Fort Ostróg, the palaces of
Rudnica, Ostroszowice, Bielawa (Dwór obronny), Nowizna and Krzyżowa,
Grodzisko. Route 2: Zamek w Żmigrodzie, two churches (km 45.8, 50.7), the
palace at km 71.3, Pałac Kisslingów, Pałac Kornów, the church at km 96.1,
then the second band (Baszta, Cmentarzysko, the fishery museum, the Staw
Krzysztof viewpoint, Dwór w Kaszycach).

| Finding | Evidence |
| --- | --- |
| A glance class alone barely moves the order | the fortress stays 100th on route 1; Grób leaves rank 2 |
| The starting-point band is the lever | the fortress 10th without the lift; the linkless four out of the top 12; route 2's palaces at 4–6 |
| `heritage` does not separate places | `heritage=2` on about 30 town buildings of route 1; `heritage=yes` on route 2's penance cross; `heritage=1` on Kościół Pokoju alone |
| The representative's rule moves one cluster of nine | route 1 km 20–21 only |

### Batch B as built

Built 2026-12-04, 0.43.0, from the design above, rules 1–7 and task 8; the
review the same day found three faults, fixed as recommended (owner, 2026-12-04:
"fix all of them according to recommendation"), below. `uv run pytest` offline: every test passes; `ruff check` and `ruff
format` clean. Not run: the live prefetch (no network call was made) and the
driven run, which is the slice's close.

**Where each rule landed.**

| Rule | Where |
|---|---|
| 1 minor kinds | `places.MINOR_KINDS` (name → tag pairs, a `;` list matched by any value), `minor_kind` returns the name, `set_aside_kind`; `MINOR_KIND_DESCRIPTIONS` for `marker` and `exhibit`; the glance exclusions of `weights.place_class` and `candidate_weight` are gone |
| 2 starting point first | `ranking._group` and `_rank_topic`: one round of the spread per (interest, band) group, in order |
| 3 interest by class | `places.attraction_class`, `interest_names`, `priority_rank(categories, priority, tags, ref)`; `models.InterestName` for `interest_categories`; callers in `ranking`, `resolve._ordered` and `weights.candidate_weight` |
| 4 the rider's stops | `ranking._rider_stops`, `_rank_topic`; trigger `rider`; `apply_ranking`'s bound counts the lifted entries apart |
| 5 representative | `ranking._clusters` sorts members by `_key` |
| 6 a pick reaches the plan | `support.rider_picks` appends the picks' refs to `priority` in `adjust-variant` and `query-break`; `variants.research_pick_readings`, returned by `fit-stops` and `adjust-variant`; `support.pick_minutes` |
| 7 class weights | `weights.KIND_WEIGHTS`; weight-cases gains case 7 |
| task 8 | `cli/research._topic_rows`: `trigger` always present |

**Decided while building** (each by the design's recommendation):

- *The rider's lift reads the services funnel too* (design: "today for the
  services only" read as both): a stop a request line asked for that is a food or
  supplies place heads the services, trigger `rider`, before the meal and
  sole-backup triggers; the same code serves both topics. Rider-visible: route 2's
  meals at Rabat and Dino went from `meal` to `rider`, and the skill took only
  `meal` and `sole_backup` entries, so the planner would have left the rider's own
  meal places out of research. Fixed by the review: the skill's §4.1 and §5 and
  D-88 name `rider` entries beside them; D-67's services line too.
- *The band applies to the services as to the sights*, one rule. The key is
  priority, shop before tap, band, name, the nearer, so a shop stays before a tap
  inside a span.
- *The groups are strict rounds.* Priority was a sort inside a span, so a
  priority-1 place at depth 0 of one span outranked a priority-0 place at depth 1
  of another; with the band added, "every place with a page before every one
  without, inside a group" needs the rounds.
- *A pick reaches the weight as a reference in `priority`*, not as a new
  parameter threaded through ten call sites: `interest_names` takes the place's
  own `node/1` as one more name. The ranking's own priority never carries one, so a
  re-rank does not lift a pick.
- *A pick's minutes are the confirmed `visit_minutes` or unknown* (R-02).
- *An ordering of categories reads a class as its category* (the review's second
  fault). The break readings (D-65) and an area's options order categories, not
  places, and still compared names: with `interest_categories: [historic]`, the
  mapping the skill now gives "historic places", they put `natural` before
  `attraction`. `places.category_priority_rank` counts `attraction` as
  prioritised where a class or a minor kind inside it is named;
  `stop_readings` reads it.
- *A set-aside place a stop line named is priced* (the review's third fault).
  `fit-stops` and the `research_pick` reading read `Discovered.named`, the kept
  places and the set-aside ones, as `resolve-stops` does (D-84): route 2's
  Kolumna Maryjna, a stop the rider accepted on a `historic=monument`, was refused
  `fit_stop_place_unknown`.

**What the replays show** (route 1 and route 2, 0.43.0 against 0.42.0):

| Relation | Route 1 | Route 2 |
|---|---|---|
| top of the sights order | five rider entries in route order (Bardo, Przełęcz Wilcza, Twierdza Srebrna Góra, Jezioro Bielawskie, Świdnica), then Fort Ostróg and the palaces | Zamek w Żmigrodzie, Wieża Widokowa, the viewpoint at Staw Krzysztof, Pałac w Skarszynie, Pałac Kornów, then the churches and palaces with a page |
| the fortress | rank 3, trigger `rider` (100 today) | |
| a minor kind ranked | none | none |
| clusters represented by a `natural` place under an attraction priority | km 10–11, 43 peaks and saddles and no attraction (D's cluster rework) | none |
| prefetch | 21 references instead of 20 | |

Both replays differ from 0.42.0 in more than the ranking, the prefetch, the
briefs and the departures: rule 1 widens what the pass sets aside, so
`places-001`, the route bins, the stages' `near` counts and settlements, the plan's
`near` counts, the stop candidates and the validation's leads move with it (route 1's
attraction `found` 169 → 140, route 2's 128 → 109), and route 1's *Krzyżowa km 56.5*
line now resolves to its palace: the town's span narrows and the second "Pałac" is
no longer inside it.

**Changed inputs of the scenarios, reviewed apart** (the planner's recorded
choices met places the pass now sets aside):

- route 1: the plan names one candidate fewer (Pomnik poległych, `memorial;monument`);
  the sights result's two mentions of it go; two citations are renumbered by URL
  (`prefetch-3-4` → `-10`, `-12` → `-14`); seven prefetch stand-ins added;
  step 75's expected status `ok`; research-faults' counts 21.
- route 2: the fit drafts drop three places the pass sets aside that only the
  planner had proposed (Grób Powstańca, AN-2, Krzyż Pokutny); Kolumna Maryjna, a
  stop the rider accepted, stays, priced from the set-aside places; five citations
  renumbered by URL.
- every baseline rewritten (route 1's family: two prefetch counts, one stop-candidates
  version fewer; route 2's unchanged).

### 3. A grave or a stone cross weighs as a palace

*Built* 2026-12-04, 0.43.0 (§ *Batch B as built*); designed (owner, 2026-12-03: § *Batch B's design*, rules 1 and 2;
proposed from slice 8e's closing runs, moved from the open-findings file, then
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

*Built* 2026-12-04, 0.43.0 (§ *Batch B as built*); designed (owner, 2026-12-03: § *Batch B's design*, rule 3: the classes
inside `attraction` as `interest_categories` values, not a filter of its
own). Decided before (item 5, P1-19).

- **What happens.** The rider's "interesting historic places" mapped to
  `attraction`, whose top 12 carried a viewpoint pavilion, an energy centre
  and memorials the planner had to leave out.
- **Fix.** `historic` as an interest category, read by `rank-candidates` as a
  filter over attraction tags (`historic=*`, `heritage`, a Wikipedia link
  preferred); discovery unchanged.

### 5. The ranking hid what the rider asked for

*Built* 2026-12-04, 0.43.0 (§ *Batch B as built*); designed (owner, 2026-12-03: § *Batch B's design*, rules 4 and 5; the
most notable member left to D). To be clarified at this slice's design
before that (owner, 2026-11-22, from the 8x register). X-23, slice 8c's run 3.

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
- **Fix.** § *Batch B's design*, rules 4 (the rider's stops lifted) and 5
  (the representative by the order's key); D-78 amended.

### Batch C's design

Owner, 2026-12-04, over tasks 6, 7 and 11: "1b; 2b; 3 a; 4 ok", with one
question on 2 open (*Open*, below). Measured on the route 1 and route 2
replays at 0.43.0 (`replay_scenario.py`, offline), and a live Wikipedia
geosearch (`pl`, 300 m, up to 5 results) at every linkless sight of each
route's top 24 and each brief's candidates, about 55 calls, only the example
tracks' places' coordinates sent.

**What B left** (linkless: no `wikipedia` or `wikidata` tag), the top 12 of
the sights:

| Route | The rider's | Others |
|---|---|---|
| 1 | Przełęcz Wilcza (rank 2) | none |
| 2 | Wieża Widokowa, Punkt Widokowy na Staw Krzysztof, Pałac w Skarszynie (2–4) | Baszta, Cmentarzysko (11–12; route 2 holds 8 sights with a tag) |

Task 6's four trial failures rank 19, 22 and 28 and set aside. They are in
the replayed briefs only because the scenarios replay the planner's research
plan recorded before B.

**The geosearch sweep.** About 30 linkless sights, the nearest article
within 50 m (task 11 as filed):

| Outcome | Places |
|---|---|
| right (3) | Przełęcz Wilcza → *Przełęcz Wilcza* 12 m; Pałac Pieszyce → *Zamek w Pieszycach* 2 m; Pałac w Suchej Wielkiej → its own article 0 m |
| related (2) | Baszta → *Zamek w Żmigrodzie* 40 m; Fort "Ostróg" → *Ostróg (góra)* 5 m |
| wrong (2) | Wiszący wiadukt → *Przełęcz Srebrna* 28 m; Lapidarium → a church 20 m |
| nothing within 50 m (~23) | villages, parishes, a school, a station at 100–270 m, or nothing |

The tagged places as a control:

- *In a town the nearest is often another building*: Stara synagoga (a
  convent 42 m, the synagogue 43 m), Kościół Pokoju (a parish 42 m, the
  church 48 m), Dwór w Bielawie (Pałac Sandreckich 7 m).
- *Many tagged articles are not within 300 m at all*: Rudnica,
  Ostroszowice, Jodłownik, Owiesno, Nowizna.
- *About 10 of the 55 calls were refused* (`cirrussearch-too-busy-error`),
  at 4 s between calls. Geosearch runs on Wikipedia's search service; the
  REST summaries do not.

**The rules.**

1. **A linkless sight's article is the nearest within 300 m whose title
   shares a word of its name** (decided, option (b); task 11). Words of a
   kind (pałac, zamek, kościół, ruiny, w, …) do not count; words match by
   stem (*Pieszyce* matches *Pieszycach*). On the sweep it accepts the three
   right articles and Fort "Ostróg" → *Ostróg (góra)*, the fort's hill; it
   rejects both wrong ones and Baszta's castle; in the town controls it
   takes the synagogue over the convent and the church over the parish.
   - The accepted article's summary is fetched, a `crowd_sourced` source as
     any Wikipedia summary (D-80). The filed "one to three articles as
     leads" is dropped: past 50 m the hits are villages and parishes, noise
     to the worker.
   - A fetched page is the candidate's one retrieval (D-77): it leaves the
     first round. It does not move the place's rank (12(a), D).
   - Rejected: (a) the nearest within 50 m, as filed (3 right, 2 related,
     2 wrong; a wrong page reaches the worker as the place's own; the viaduct
     was the 2026-11-18 case); (c) no geosearch (route 1's rider stop and two
     of the planner's picks stay without a page).
2. **The prefetch geosearches the linkless sights within the limit's reach**
   (decided, option (b); task 11; *amended at the build*, below). The limit
   picks as today, 20 candidates with a tag reference; every linkless sight
   ranked up to the last place it picks is geosearched too. Sights only: for a shop or a tap the hits were
   villages and parishes. A refused geosearch is retried once after a pause,
   then recorded `prefetch_failed` as any failed fetch; the candidate stays
   without a page, unknown, not "no article".
   - Rejected: (a) a coordinate as one more reference under the limit (route
     1's five linkless sights of the top 20 take slots, the services get
     none); (c) every linkless sight of the ranking (about 200 calls on route
     1, against a service already refusing).
   - The reach goes to D's limit per topic (§ *What batch C's design hands
     the other batches*).
   - *Amended at the build* (owner, 2026-12-04). Built as written, route 2's
     replay geosearched 31 sights in its first prefetch call and 40 in its
     second: only 8 of its sights carry a tag, so shops' websites filled the
     limit and its 20th pick fell at position 76 of the merged order, about
     rank 38 per topic (route 1's at 40, 5 geosearches). The owner: "why
     shops would push that down? why additional complexity of 20th pick from
     ranking get mixed into merged list to complicate logic? why 20th what
     sets that specific number?", then "I mostly agree, key thing from my
     perspective: at this point work on top N sights ranking to improve
     research with geosearch; don't mix in shops; it should be initially
     small improvement for research." **The reach is the sights topic's
     first ranks, as many as its quota** (12 on the default budget, 5 on
     the test one), apart from the limit and the services. A call makes at
     most that many geosearches (route 1: 1, route 2: 4 then 5). Cost: Fort
     "Ostróg" (route 1, rank 20) and Pałac w Suchej Wielkiej (route 2, rank
     31) are out of reach.
3. **Task 6 is closed by B's band and rule 1** (decided, option (a)). No
   planner pick without a link is left in route 1's top 12; route 2's two
   are there because its first band runs out at 8. A pick out of order
   already needs a `note` (`research_departure_unexplained`). The rider's
   linkless stops stay: the rider named them, and D-19 lets a worker search
   an OSM name. Whether a linkless candidate's first retrieval comes before a
   page-holder's second is F's task 15.
   - *`website` against the band*: D-79's `starting_points` is what a worker
     opens, and a website opens; B's band is what identifies a place, and a
     website lifted Restauracja Wieża on route 1. Both stay; D-78 says the
     difference in one sentence.
   - Rejected: (b) `save-research-plan` warns about or drops a planner's
     candidate with no page after the prefetch (a code and a case; route 2's
     research falls to 8 and the rider's); (c) linkless candidates last in
     the brief's order (changes nothing alone: D-77's first round is the
     question, F's 15).
4. **Task 7: no new rule** (decided as recommended). The recorded case was
   the rider's: the planner offered "5 min at the viewpoint at km 34.9", the
   rider accepted "try all extra stops", and the stops were placed by
   decision. B ranks named sights with a page first, and D-78 already says
   an unnamed place is never a research candidate. What is left:
   - *The label*: `day_stops._stop_name` writes "attraction at km 34.9",
     where the five other paths that name a stop use `survey.place_label`
     ("Viewpoint (unnamed, OSM node/1976894395)"); one labeller. Told, never
     asked.
   - *The skill's §5a* points to D-78 instead of restating it (the owner's
     note "another spec?").
   - *A town position's alternatives*: not reproduced at 0.43.0. Route 1's
     replay offers the Świdnica walk nothing and the Świdnica meal
     restaurants, which is a meal's purpose. Closed.

5. **Geosearch is accepted as intermediate, and recorded for V2**
   (decided, owner, 2026-12-04: "I'm mainly concerned with geo search
   stability … without real tests I'm not able to confirm workarounds are
   required. We can accept that as intermediate and V2 should review and
   potentially improve. At this point data collection and/or logging is
   required"). Rules 1 and 2 are built as they are, a single retry the only
   workaround; what the runs record is what V2 reviews.
   - *What the prefetch record holds per geosearch* (`prefetch-<NNN>.json`,
     beside the fetches it already records): the candidate, the coordinate
     and radius sent; every attempt, each with its HTTP status, the API's
     error code where it gave one (`cirrussearch-too-busy-error`, a 429) and
     its time; every article returned with its distance, and for each whether
     rule 1 accepted it, and why not (no shared name word); the outcome:
     `accepted`, `no_match` (articles returned, none shares a word), `empty`
     (none returned) or `failed` (refused after the retry). The raw response
     is saved under `workers/prefetch/` as any fetch's is.
   - *Stability* is read from the attempts: refused calls, retries, calls
     failed after the retry, per run and per hour.
   - *Accuracy* is read from the returned articles: what rule 1 accepted and
     rejected can be judged afterwards, by the owner or a later sweep, with
     no new call.
   - *`run_stats.py`* gains the geosearch line: made, accepted, `no_match`,
     `empty`, `failed`, retries.
   - Rider-visible: nothing. A stored shape: the prefetch record's entries.
   - *A reviewed store of a place's article* (owner's question: "how about
     saving mappings into local facts store? cooridnates + OSM name +
     link?") is V2's, with the review: a mapping per OSM reference with its
     name and coordinate, or a reviewed "no article", read after the tag and
     before geosearch. It corrects what rule 1 cannot (Baszta → *Zamek w
     Żmigrodzie*; Wiszący wiadukt "none") and spares a stored place the
     call. Against it: a second source of a reference; entries that go stale
     when OSM renames or moves a place; coverage of extracted runs' places
     only, so a new route gets geosearch alone; and, in a future-public
     repository, a run's mapped places together trace its track. Upstream,
     a reviewed mapping is a `wikipedia` tag in OSM, an external write and
     the owner's by hand. The prefetch records above already hold each
     run's accepted and rejected mappings, so the store can be built from
     them later. Moved to docs/plan/future.md § *Observability and reuse*,
     *Review the prefetch's geosearch* (owner, 2026-12-04).

**Done when** (both routes' replays):

- a linkless sight within the prefetch's reach has a page only from an
  article whose title shares a word of its name: Przełęcz Wilcza has one on
  route 1, and route 2's five none (amended with rule 2's reach: Pałac
  Pieszyce, Pałac w Suchej Wielkiej, Wiszący wiadukt and Lapidarium are out
  of it; the rule's verdicts on them are unit cases);
- a geosearched candidate is not in `first_round`, and its rank is
  unchanged;
- a refused geosearch is a `prefetch_failed` entry, the candidate's other
  references unchanged;
- every geosearch is in the prefetch record with its attempts, the articles
  returned and their verdicts, and its outcome; `run_stats.py` counts them
  (rule 5);
- no stop is named "`<category> at km …`" where `survey.place_label` names it
  otherwise;
- `replay_versions.py` shows differences in the prefetch, the briefs, the
  first round and the stop labels only, each explained in the as-built
  record.

**Decisions it amends:** D-80 (geosearch as a reference, its acceptance and
its reach, what its record holds; the coordinate sent to Wikipedia, as
P1-20 decided), D-78 (the `website` sentence).

**Build detail.** A third kind in `prefetch.references`, two steps as the
`wikidata:` one is (the geosearch, then the summary); the name rule as one
function; the retry; the record of rule 5 and its `run_stats.py` line;
tests. The replays stop on `recording_missing` for the
geosearch URLs: recorded live (about 30 calls, on the owner's go) or
stand-ins.

### Batch C as built

Built 2026-12-04, 0.44.0, from the design above, rule 2's reach amended by
the owner during the build. `uv run pytest` offline: every test passes;
`ruff check` and `ruff format` clean. The replays' 8 geosearches were then
recorded live (owner's go, 2026-12-04: "Live recordings - ok go"). Not run:
the driven run, which is the slice's close.

**Where each rule landed.**

| Rule | Where |
|---|---|
| 1 the name rule | `prefetch.name_match`: kinds by `_KINDS` (a palace and a castle one kind), qualifiers, the place phrase after `w`/`na`/…, stems by `_same`; verdicts `no_shared_word`, `parish`, `settlement` |
| 1 the geosearch | `prefetch.references(..., geosearch=True)` gives a `geosearch` reference; `prefetch_all` searches (`_search`), judges (`_verdicts`), then fetches the accepted summary with `found_by: geosearch`; `fetch_source` says so in the limitation |
| 2 the reach | `prefetch.chosen` returns the picks, the refs geosearched and the skipped; `geosearch_reach(topic.quota)` |
| 2 the retry | `_search`: one retry after the server's `Retry-After`, at most `GEOSEARCH_RETRY_S` (5 s, `retry_wait`); `geosearch_entry` makes a refused one a failed fetch, so `prefetch_failed` names it |
| 3 `website` | D-78's one sentence |
| 4 the label | `day_stops._stop_name` reads `survey.place_label` through the pass's places (`assess_day(..., places=)`, `_decided`); the category-and-kilometre form only where no pass is at hand. The skill's §5a points to D-78 |
| 5 the record | `models.Geosearch`, `GeosearchAttempt`, `GeosearchArticle`; `Prefetch.geosearches`; `PrefetchedReference.found_by`; the last response saved as `workers/prefetch/prefetch-raw-geosearch-<call>-<n>`; `run_stats.py`'s geosearch line; `extract_scenario.py` authors a geosearch's stand-in from its record |
| spec | D-80's *A linkless sight is geosearched*; D-78's website sentence |

**Decided while building** (each told, never asked, except the reach):

- *The reach* (owner; rule 2's amendment).
- *Rule 1 needed two refinements to give the design's own verdicts on the
  full OSM names.* The sweep's controls had been read on short names; on the
  ranking's names "Kościół Pokoju w Świdnicy" shares *Świdnicy* with the
  parish 42 m away, nearer than the church at 48 m, and "Pałac w Skarszynie"
  shares *Skarszyn* with *Skarszyn (gmina)*. So: where both the name and the
  title say which place they are, those words must meet (a shared town is
  not enough); where one says only where it is, a shared word and a shared
  kind are enough; a parish's and a settlement's article are never taken.
  On the sweep's 53 places it gives every verdict the design states, and on
  the tagged controls it takes the tagged article or nothing: *Pałac w
  Czachowie* for Pałac Kisslingów, *Pałac w Nowiźnie* for Pałac Nowizna,
  never a wrong one.
- *A geosearched page is never joined to the same page a tag named*: the
  source tells each candidate how it reached the page.
- *Two places at one coordinate share one search in a call*, each judged by
  its own name; `made` counts it once.
- *`made` counts a geosearch as one fetch and its accepted summary as
  another*; `no_match` and `empty` are not failures and add no entry to
  `fetched`.
- *The worker's brief is unchanged*: a geosearched page reaches it as any
  prefetched page, the source's limitation saying how it was found.

**What the replays show** (0.44.0 against 0.43.0, route 1 also replayed at
HEAD with its own fixtures, documents compared):

| | Route 1 | Route 2 |
|---|---|---|
| geosearched per call | Przełęcz Wilcza | first call 4: Baszta, dawna Straż Graniczna, Cmentarzysko, Muzeum Tradycji Rybactwa; second 5: Wieża Widokowa, Punkt Widokowy na Staw Krzysztof, Pałac w Skarszynie, Baszta, Cmentarzysko |
| accepted | *Przełęcz Wilcza*, 12 m | none: Baszta's castle, Skarszyn's three settlement pages, Muzeum's *Ruda Sułowska* and dawna Straż Graniczna's *Czarny Las* rejected, the rest empty |
| refused | none | one: Punkt Widokowy na Staw Krzysztof, `cirrussearch-too-busy-error`, answered on the retry |
| prefetch | 22 fetches, 23 made, every later source id one higher | the record only |
| briefs, first round, plan | ids renumbered; nothing else (Przełęcz Wilcza is not in the recorded research plan) | unchanged |
| stop labels | no unnamed place resolved | none |

**Changed inputs of the scenarios, reviewed apart:**

- route 1's sights result: two citations renumbered by URL (`prefetch-3-10`
  → `-11`, `-14` → `-15`);
- research-faults' all-fail step: two 503s per request instead of one, the
  geosearch's retry included; `made` and `failed` 21 → 22;
- geosearch recordings, live (2026-12-04, through the prefetch's own search,
  so each holds the attempts the tool makes): one on route 1, seven on
  route 2; 1 of 8 refused, then answered on the retry. Przełęcz Wilcza's
  summary is an authored stand-in, as every prefetched page is
  (`record_responses.py`: a third party's page is not kept);
- every baseline rewritten (`prefetch-raw` +6 on route 1's family, +9 on
  route 2's).

**The owner on what is left** (2026-12-04):

- *Whether anyone waits for the prefetch*: "it delays when reasearch start,
  so yes I will notice that" (against my "probably not": the plan is saved
  only once the prefetch has finished). The geosearch adds about 3 s a call
  on route 1 and 6–12 s on route 2, estimated from the prefetch's measured
  1.35 s per fetch and 5 s per retry; the driven run reads the record's
  times.
- *A server's `Retry-After`* is waited, at most 5 s (owner: "yes, but max
  5s"): `prefetch.retry_wait`, honoured only to wait less. A User-Agent with
  contact details, and caching and batching across runs, are V2's
  (docs/plan/future.md § *Observability and reuse*, *Review the prefetch's
  geosearch*).

- *Fort "Ostróg" and Pałac w Suchej Wielkiej out of reach*: "ok it's
  something worth to see in practice, before it didn't get any attention
  also". Read at the driven run.
- *Every re-rank geosearches the same sights again*: "will be done in next
  batch", with task 10.

### 6. Candidates no web search identifies reach the first round

*Built* 2026-12-04, 0.44.0 (§ *Batch C as built*); designed (owner, 2026-12-04: § *Batch C's design*, rule 3: closed by B's
band and rule 1, the first round's order to task 15). *To be clarified*
before that (slice 9e's worker trials, 2026-11-30).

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

*Built* 2026-12-04, 0.44.0 (§ *Batch C as built*); designed (owner, 2026-12-04: § *Batch C's design*, rule 4: one labeller,
the skill's §5a pointing to D-78, the town position closed). *To be
clarified* before that (slice 9e's worker trials, 2026-11-30).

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

*Built* 2026-12-04, 0.43.0, with batch B (§ *Batch B as built*, option (a));
proposed (owner, 2026-12-03; route 2's re-recording): the trigger is the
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

### Batch D's design

Owner, 2026-12-05, over tasks 9, 10, 12 and 13 and what B and C handed D:
"1 b; 2 a; 3 a; 4 a; … 6a i; 6c ok; 7 ok; 8 b"; 5 and 9 "recommendation is
ok", 6b "N=5 vs N=10 should be checked"; on the review of the written
design, "1a; 2a; fixes ok" (the shared span, the failed fetch). Measured on the 12 driven runs of
§ *Measuring what reaches research* and on the two latest runs' research
plans (below). D builds blocks: what it changes in research is read at F's
trials and the slice's driven run (§ *Batches*).

**What the prefetch reached, against what research took.** The two latest
driven runs, before B's order:

| Run | Plan candidates | With a prefetched page | With a tag and no page | Prefetch calls | URLs fetched again | Per call | Websites of the fetches |
| --- | --- | --- | --- | --- | --- | --- | --- |
| route 2, `20261203T090048Z` | 12 | 5 | 0 | 2 | 14 of 20 | 19 s | 13–14 of 20 |
| route 1, `20261123T204155Z` | 13 | 5 | 2: Twierdza Srebrna Góra (the rider's stop, rank 89 then), Kościół Pokoju (in a cluster) | 3 | 20 of 20, each time | 25 s | 13 of 21 |

The rest of the plan candidates had no tag: route 2's linkless sights and
Rabat, route 1's four task-6 failures and Pałac Pieszyce. How the workers
used what was prefetched is § *Measuring what reaches research*: 33 of 43
sights citations are `identity` from Wikipedia, and 11 of 12 services
`hours` citations rest on Dino's homepage, a fact the store holds.

**The rules.**

1. **The prefetch fetches per topic, by what is read** (decided, option
   (b); tasks 9, 12(c), B's and C's hand-offs on the limit).
   - *Sights*: the topic's first ranks, as many as its quota (the picks:
     the rider's stops, then the order's first round across the spans, a
     span with no place in that round skipped — so a span may hold two
     picks or none, `ranking._rank_topic`), each pick's alternative (rule
     5), and the summary tier of each picked cluster (rule 6). The geosearch reaches the linkless among
     the picks and alternatives (C's reach widened by the alternatives).
   - *Services*: the trigger entries only, `rider`, `meal` and
     `sole_backup`, the ones research takes (D-88). Not the `spread`.
   - `DEFAULT_LIMIT` (20) and the merged order of both topics
     (`in_rank_order`) go.
   - Rejected: (a) the 20 kept and a top-up added (a second path, the shops'
     websites still filling 13–14 of 20 fetches); (c) a limit per topic (a
     figure nothing measured; the owner at C's build: "why 20th what sets
     that specific number?").
   - *Watch*: the alternatives about double the sights' fetches, and the
     rider waits for the prefetch (owner, 2026-12-04). The fetch count and
     time of the new scope against today are measured at the build;
     concurrent fetches stay docs/plan/future.md's.
2. **A reference is fetched once per run** (decided, option (a); task 10;
   C's "every re-rank geosearches the same sights again").
   - A fetch already made in the run is carried into a later call, by how
     the page was found and its URL, with its source id and its retrieval
     time; a geosearch's search by its coordinate, the verdict judged again
     by the rule (no call). The record names a carried entry and the call
     it came from.
   - *A failed fetch is not carried* (owner, 2026-12-05, option (a)): the
     next call that needs the reference tries it again, once. A failure is
     no evidence, and the public servers' failures are mostly transient
     (D-11's retries). Cost: a dead site's timeout on each call, at most
     10 s × 2–3 calls a run. Rejected: (b) carried as failed for the run
     (one bad moment loses the page for the whole run).
   - The brief reads one prefetch record: the top-up's (rule 3), which
     holds every candidate's page, carried or new. Gone:
     `research_prefetch_other_ranking`, `prefetch: not_run` after a re-rank,
     and the skill's "prefetch again" after one.
   - Rejected: (b) a cache across runs with a maximum age (needs D-06d
     amended; V2, docs/plan/future.md § *A store of facts across runs*).
     Within a run D-06d is not in play: the evidence is the run's own.
3. **`save-research-plan` tops up its candidates' pages** (decided, option
   (a); task 9). Before writing the briefs it fetches the references its
   candidates still lack (a rider's §4.1 addition, a candidate past the
   prefetch's scope), carrying the rest (rule 2), and records the call as a
   prefetch: always, one with every page carried where nothing is missing,
   so the brief names one record. It becomes the second command that goes
   online; the planner runs nothing more. A failed fetch saves the plan
   with `prefetch_failed`, as today; `--no-prefetch` switches the top-up off
   too, D-80's comparison kept; the replays take the prefetch transport in
   `save-research-plan`. Case: route 1's rider stop, Twierdza Srebrna Góra,
   reached research with its `wikipedia` tag unfetched.
   - Rejected: (b) a warning and the planner running the prefetch again for
     the plan (a step and a case).
4. **A page reached by the place's own tag settles `identity`** (decided,
   option (a); tasks 13, 15).
   - The prefetch record says, per entry, the claim it answered:
     `identity`, `confirmed`, citing the prefetch source, only for a
     Wikipedia summary reached by the candidate's own `wikipedia` or
     `wikidata` tag. A geosearched page and a website answer nothing here:
     the name rule's match, and a chain's or operator's page, stay the
     worker's to read.
   - The brief reads it directly, since the first brief is written before
     any merge: `identity` is dropped as D-79 drops a confirmed claim, and a
     candidate with no other claim is `settled`. The merge reads it too, as
     a finding citing the prefetch source; a candidate settled by the
     prefetch alone has a merged entry with no worker result. Who has
     `identity` alone is task 14's (F).
   - Unchanged in D: the first round and the floor (D-77, D-80: a
     prefetched page is a candidate's one retrieval). The first round by
     open claim is task 15's (F).
   - Why code may say it: "OpenStreetMap links this object to this article,
     and the article exists" is the tag and a fetch, not a reading of the
     page (D-11 holds). D-76's bar admits a `crowd_sourced` source for
     `identity`.
   - Rejected: (b) nothing recorded, left to F (F's task 15 then has no
     record of what a prefetch answered).
5. **Each sight pick carries one alternative** (decided, option (a); B's
   accepted (b), designed here; the shared span, owner, 2026-12-05, option
   (a)). A rider's stop carries none: the rider chose it. Every other pick
   of the sights topic gets the next sight of its span by rank that is not
   a pick, a different one for each pick sharing the span; where the span
   runs out, the pick has none, never one from a neighbour. `top` and
   `query-ranking` carry it beside the pick, with its first line once
   prefetched. Services have none: their candidates are the triggers.
   Start simple and see whether it needs more (owner).
   - *Never the pick itself* (owner, 2026-12-05, option (a)): a place the
     prefetch's name rule (`prefetch.name_match`) matches to the pick within
     300 m is skipped. Case: route 1's Fort Ostróg (`relation/2140630`) drew
     Fort "Ostróg" (`way/183553494`), one fort mapped as three objects at
     km 17.827. Rejected: (b) a fixed distance alone (skips a different
     place next door); (c) left to task 20's identity merge (the rider sees
     the pairing meanwhile).
   - Rejected: one alternative per span, shared by its picks (fewer names;
     the one-to-one swap lost).
   - Rejected: (b) the planner choosing from `query-ranking --from-rank`
     (a judgement per pick, a call per span, nothing checking it).
6. **A cluster is a funnel of its own** (decided; 6b to measure; B's
   hand-off, task 16, the owner's review row "16, 5, D"). Its members are in
   the order B's key gives them (`ranking_order.order_key`: priority, a
   reference, a name, then `heritage=1`, then the nearer — below).

   | Tier | Members | What they get | Where |
   | --- | --- | --- | --- |
   | 1 | the first, the representative | research, as a candidate | the brief, the plan |
   | 2 | the next N carrying a `wikipedia` or `wikidata` tag | the prefetched summary and first line, no research | §4.1: in `top` beside the cluster's pick, and `query-ranking` |
   | 3 | the rest | the name, nothing fetched | `query-ranking`; a count at §4.1 |

   - *6a* (option (i)): one member researched. The rider may add a second at
     §4.1, a request line as any addition, taking a slot of the quota.
     Rejected: (ii) two by default (route 1's three clusters take three of
     the sights' 12 slots).
   - *6b*: **N = 10, monitored** (owner, 2026-12-05). Measured below: N = 5
     against 10 is +2 fetches (about 3 s) on route 1 and none on route 2,
     and N = 5 cut Świdnica's tagged members after its fifth (Kościół Pokoju
     6th before the `heritage=1` key, Katedra and Cmentarz żydowski after
     it). Monitored at the driven run and after: tier 2's size per picked
     cluster and the seconds it adds to the prefetch.
   - *6c*: a town standing for a large cluster is a position (D-83), no
     research candidate: task 19's (G, since moved to docs/plan/future.md), with the V2 idea in
     docs/plan/future.md § *Systematic candidate selection*.
   - *`heritage=1` before the distance* in the one key (owner, 2026-12-05:
     "I would prefer to put heritage=1 before distance in cascade of
     filter. More refined solution is part of V2"). Among members alike in
     priority, reference and name, distance decided the order, so in
     Świdnica's cluster Kościół Pokoju (UNESCO, 630 m) came 7th of 37.
     `heritage=1` is on it alone on both routes (`heritage=2` on 32 places
     of route 1 and 25 of route 2 is not used). The key orders spans and
     chooses representatives, so it moves both: replayed offline with the
     key patched, route 1's Świdnica cluster is represented by Kościół
     Pokoju, which the rider's town stop there (a position, so it lifts the
     cluster's representative) now lifts instead of Stara synagoga; the
     synagogue joins tier 2; the other three clusters and ranks 1–13 are
     otherwise unchanged. Amends D-78's key. Rejected: Wikidata sitelinks,
     article length or page views ordering tier 2 (a call, and a notability
     measure; V2, docs/plan/future.md § *Systematic candidate selection*);
     distance alone.
   - Rejected: geosearch for linkless members (the calls C's reach was cut
     to avoid).
7. **A chain's homepage gives way to the store** (decided, option (a);
   task 12(b)). A shop's `website` that is its brand's homepage (no path)
   is not fetched where the store holds facts for that `brand` in the
   country of the place's stretch (D-101); the record names it skipped and
   why. With no country on the stretch, no store file, or no facts for the
   brand, the homepage is fetched. A shop's own page (`zabka.pl/…/sklep/…`, `biedronka.pl/…shop,id,…`)
   is fetched, since it carries that shop's hours; a brand the store does
   not hold yet is fetched, so extraction keeps a source.
   - The text kept of a page (trimmed to its hours lines or not) and the
     Wikipedia summary against the full article are not decided here: T1
     and T4 (§ *Measuring what reaches research*). D keeps today's text and
     extract.
   - Rejected: (b) every branded homepage skipped (a chain new to the store
     loses its one page); (c) as today (route 2's six runs read the store's
     fact from an 800 KB page).
8. **A prefetched page moves no place** (decided, option (b); task 12(a)).
   Code reports only what a fetch is (failed, no article, a disambiguation);
   whether a summary's "ruins" or "closed" matters is the planner's at §4.1,
   from the first line. No new `D-` entry. As C's geosearched page, which
   does not re-band.
   - Rejected: (a) a re-order from the summary's words (a judgement in code
     against D-11; no recorded case).
9. **A cluster of natural places stays as it is** (decided, option (a)).
   Route 1's km 10–11 run of 43 peaks and saddles is a cluster with a peak
   for its representative; the tiers apply to it as to any cluster, and N
   bounds what it costs. The owner sees value in a natural cluster as an
   area worth seeing (V2: docs/plan/future.md § *Systematic candidate
   selection*).
   - Fallback, if 6b shows the ridge's peaks taking tier 2 on real picks:
     (b) tier 2 skips `natural` members, one filter in the tier step.
   - Rejected: (c) natural places not counted in the density (the cluster
     rule changes, B's clusters, baselines and recordings move again).

10. **The prefetch's pace and identity** (owner, 2026-12-05: "all
    approved"; the address and the ceiling the owner's). Wikimedia's
    guidance (mediawiki.org, *Wikimedia APIs/Rate limits*, edited
    2026-11-08; *API:Etiquette*): rate limits "apply across all sites and
    platforms, including requests to the Action API and REST APIs, and are
    enforced per user", per minute — unidentified ("no identifying
    characteristics other than IP address") 10 requests a minute, a
    compliant User-Agent 200; "limit the number of concurrent requests to 3
    or fewer" is a best practice, its scope not stated; "respect the
    Retry-After header", and without one "wait at least five seconds". Our
    User-Agent carries no contact, so it is the unidentified tier, and the
    live calls already make about 40 requests a minute. Most of a call is
    the fixed 1 s pause before every fetch: 10.0–18.8 s of 19.9–27.3 s on
    three live calls, a Wikipedia summary taking 0.1–0.6 s.
    - *a, built ahead as 0.44.2* (owner, 2026-12-05: every run on 0.44.1
      lost Wikipedia pages). `gpx_to_trip.USER_AGENT` and `CONTACT`, one
      constant both network modules import; D-80's bounding paragraph
      says why; `test_prefetch` holds the two modules to it. Verified: the
      suite and every scenario's replay pass (2031), and a live prefetch
      on route 1's scratch state with the released package made 23
      fetches, none refused (29.7 s; the two failures the genuine 404 and
      Wikidata entity).
    - *a. The User-Agent* carries the project's address:
      `gpx-to-trip/<version> (gpx.to.trip.planner@gmail.com)`, the
      repository's URL beside it once public; one constant in a neutral
      module for both network modules (`overpass.py` and `prefetch.py`
      each hold an identical string with no contact today). A project
      address, public by intent.
    - *b. One Wikimedia budget*: every request to `*.wikipedia.org` and
      `www.wikidata.org` — summaries, geosearches, Wikidata entities — at
      most 3 in flight and 200 a minute (the safe reading of the cap's
      unstated scope).
    - *c. Within it*, summaries and Wikidata entities go without a fixed
      pause; geosearches one at a time, 1 s apart (the search service
      refused about 1 in 5 calls in C's sweep).
    - *d. Other servers* run beside Wikimedia, each one request at a time,
      1 s apart, as today; a shared URL is fetched once (D-80).
    - *e. A refused request* (429, 503, the search service's busy error):
      the server's `Retry-After` honoured up to **15 s** and one retry
      (owner: "server asking for 10s is still ok, but 30 is not worth
      it"); asking more, no retry, the fetch recorded failed and the
      candidate unknown; no header, 5 s. It replaces C's "at most 5 s",
      which retried early when a server asked more.
    - *e2. Every Wikimedia request* is covered by e; websites stay
      unretried (slow chain sites settled nothing in slice 8a's runs).
    - *f. The record*: per fetch its start, end and outcome; per refusal
      the `Retry-After` received, the wait, the retry's outcome, a refusal
      over the ceiling marked; the call's elapsed time beside the sum of
      its fetch times; a refusal line in `run_stats.py`. It is the
      monitoring of the ceiling and of N.
    - *g. Ids in the planned order*: `prefetch-<call>-<n>` and the record's
      entries follow the order the fetches were planned in, not the order
      they finish, so a replay numbers sources as the run did; the
      transport stays a parameter, the suite and replays offline and in
      order.
    - *h. Unchanged*: the 10 s timeout per fetch, the geosearch reach and
      the name rule. A shorter website timeout stays docs/plan/future.md's,
      its *concurrent across hosts* half done here.
    - *i. Measured before and after, fetching alone*: the prefetch run live
      on each route's state, built offline by the replay (discovery from
      the recordings, no model), the same ranking before and after, the
      runs alternated so a warmed cache favours neither; the call's time,
      per-fetch times and refusals.
    - *Before, measured 2026-12-05* (0.44.1, live, each route's replayed
      state on a scratch copy, its newest ranking; only
      `prefetch-references` sent anything):

   | Route | User-Agent | Made | Failed | Call | Inside the fetches |
   | --- | --- | --- | --- | --- | --- |
   | 1 | today's, no contact | 23 | 8: **6 Wikipedia summaries refused, HTTP 429**, a hostel's 404, a Wikidata entity with no Polish article | 37.3 s | 13.3 s |
   | 1 | with the project's address, today's pacing | 23 | 2: the 404 and the Wikidata entity | 34.1 s | 10.6 s |
   | 2 | with the project's address, today's pacing | 20 | 2: two Wikidata entities with no Polish article; 5 geosearches answered, none refused | 28.8 s | 7.9 s |

      **The unidentified tier is enforced now**: today's User-Agent lost 6
      of route 1's Wikipedia pages in one call, where the recorded runs up
      to 2026-12-03 drew no 429. The address alone removed every refusal.
      Route 2's "before" was taken with the address only, so as not to draw
      refusals again; it is the baseline the pacing is measured against.
      About two thirds of each call is still the pause between fetches.
    - Rider-visible: a shorter wait before research. Amends D-80 (the pause,
      the User-Agent, the retry) and D-11 (the user agent's contact).

**Built in two increments** (owner, 2026-12-05). *1*: rule 1 cut down
(the sights' picks and the services' triggers, no alternatives and no tier
2), rules 2, 3, 4 and 7, the `heritage=1` key, and rule 10 — what reaches
research and its pace, the first wait shorter (route 1 16 fetches against
23). *2*: rules 5 and 6, the alternatives and the cluster's tiers at
N = 10, about 21 fetches more on route 1 and 11 on route 2, measured
against increment 1's pace. Increment 2 does not touch the brief, so it may
run beside E.

**Measured before the build** (2026-12-05, offline: both routes' scenarios
replayed at 0.44.0, the newest ranking of each — route 1's v3, route 2's v2
— read against the rules; time at the prefetch's 1.35 s per fetch, an
accepted geosearch's summary not counted).

- *The picks.* 5 of each route's 12 are the rider's stops. Spans holding
  two picks or none: route 1 spans 3 and 7 two, 2 and 4 none; route 2 span
  0 three, 9 and 11 two, four spans none. Every other pick has an
  alternative (7 of 7 on each route).
- *The alternatives are linkless*: 6 of 7 on route 1, 7 of 7 on route 2.
  B's band puts a span's places with a page first, so the next in a span is
  most often without one: an alternative reaches §4.1 with a first line
  only where its geosearch is accepted. Geosearches per call: route 1 1 → 7,
  route 2 4–5 → 12.
- *An alternative can be the pick itself.* Route 1's Fort Ostróg
  (`relation/2140630`, rank 6) gets Fort "Ostróg" (`way/183553494`, rank 20)
  as its alternative: two OpenStreetMap objects of one fort at km 17.827, a
  third (`node/4818813251`, "Ostróg") ranked 84. Open, below.
- *Clusters* (members after the representative carrying a tag):

  | Route | Cluster | Members | Natural | Tagged after the representative | Picked |
  | --- | --- | --- | --- | --- | --- |
  | 1 | km 0–1, Bardo (Kościół pw. Nawiedzenia NMP) | 23 | 12 | 3 | yes, rider |
  | 1 | km 10–11, the ridge (Radosz, rank 70) | 12 | 12 | 0 | no |
  | 1 | km 19–21, Twierdza Srebrna Góra | 28 | 13 | 4 | yes, rider |
  | 1 | km 64–64.7, Świdnica (Stara synagoga) | 37 | 3 | 7 | yes, rider |
  | 2 | km 24–27 (Muzeum Tradycji Rybactwa, rank 13) | 21 | 17 | 0 | no |
  | 2 | km 34–35 (Punkt Widokowy na Staw Krzysztof) | 6 | 5 | 0 | yes, rider |
  | 2 | km 77–78 (Pałac Kisslingów w Czachowie) | 6 | 1 | 0 | yes |
  | 2 | km 89–91 (Pałac Kornów) | 18 | 12 | 2 | yes, rider |
  | 2 | km 94–96.2 (Kościół pw. Świętych Jakuba i Krzysztofa) | 11 | 0 | 2 | yes |

- *N = 5 against N = 10.* Tier 2 holds 12 against 14 summaries on route 1,
  4 and 4 on route 2: +2 fetches, about 3 s, on route 1 only. The two are
  Świdnica's 6th and 7th tagged members, and the 6th is **Kościół Pokoju**
  (UNESCO), the case B handed D: N = 5 leaves it out of tier 2.
- *Natural members in tier 2*: route 1's Różańcowa Góra (Bardo), Chochoł
  Mały (a `ceb:` article, a bot stub), Gołębia and Przełęcz pod Gołębią (the
  fortress) — 4 of 14, at N = 10 pushing no attraction out. The ridge and
  route 2's natural cluster are not picked; route 2's one natural picked
  cluster (km 34–35) has no tagged member. Rule 9's fallback condition, the
  ridge's peaks in tier 2 on real picks, is not met.
- *Fetches and time per call*:

  | Route | Today | New: sights (picks and alternatives) | New: services (triggers) | Tier 2 at N = 10 | New total |
  | --- | --- | --- | --- | --- | --- |
  | 1 | 23 made, about 31 s, three calls (93 s) | 20 (13 without alternatives), 7 geosearches | 3 | 14 | 37, about 50 s, then carried |
  | 2 | 19–20 made, about 26–27 s, two calls (53 s) | 19 (12 without alternatives), 12 geosearches | 3, Dino's homepage skipped by the store | 4 | 26, about 35 s, then carried |

  The first call grows by about 19 s on route 1 and 8 s on route 2 — the
  wait before §4.1's answer is used — and a run's total falls (93 → about
  50 s, 53 → about 35 s), since a re-rank carries what was fetched (rule
  2). Of the growth, the alternatives are 7 fetches (about 9 s) on each
  route, tier 2 the rest.

**What the rider sees.** At §4.1, each sight pick's alternative and each
picked cluster's tier 2 with first lines (owner's decisions 5 and 6).
Wherever a stop's claims are shown, one settled by its own tag's summary
has `identity` confirmed with its Wikipedia source, where today it reads
"lead, not verified" (rule 4). The skill's §4.1 and §5a say how they are
shown and drop "prefetch again".

**Done when** (both routes' replays; what it does to research is read at
F's trials and the driven run):

- every plan candidate with a `wikipedia`, `wikidata` or `website`
  reference holds a page in its brief, a failed fetch naming it, or a
  homepage skipped because the store holds its brand;
- no URL and no geosearch is fetched twice in a run: a re-rank with the
  same candidates makes no fetch;
- the services' prefetch holds the trigger entries only, and no homepage of
  a brand the store holds;
- every sight pick, its alternative and its cluster's tier 2 carry a first
  line in `top` or `query-ranking` where a page was found;
- a tag-reached summary's candidate has `identity` confirmed in the merge,
  citing the prefetch source, and is not asked it in the brief;
- `replay_versions.py` shows differences in the prefetch, the ranking's
  response, the briefs and the merged claims only, each explained in the
  as-built record.

**Decisions it amends:** D-80 (the scope per topic, the limit gone, reuse
in a run, the top-up, the homepage skipped, the `identity` a tag-reached
summary settles), D-76 (`identity`'s funnel step), D-79 (the brief reads the
run's pages by candidate; `research_prefetch_other_ranking` retired), D-78
(the alternative, a cluster's tiers); docs/development/tools.md
(`prefetch-references` loses `--limit`, its scope read from the ranking;
`save-research-plan` goes online).

**Build detail.** `prefetch.chosen` takes the topic sets; a run-level index
of fetches by `(found_by, url)` and of geosearches by coordinate; the top-up
inside `save-research-plan` through the same function; `PrefetchedReference`
gains the claim it answered and a carried entry's origin; the merge reads
the prefetch record's findings; the ranking's alternative and tiers in
`ranking_order`, carried by `top` and `query-ranking`; tests. Moved ranks
and new tier-2 fetches need recordings or stand-ins at the build.

### Batch D as built: increment 1 (2026-12-05)

Rule 1 cut down (sights picks, services triggers), rules 2, 3, 4, 7, the
`heritage=1` key and rule 10 b–i. Rules 5 and 6 are increment 2's, below.

- *Modules*: `prefetch_pace` (budget, lanes, retry); `cli.prefetching`, shared
  by `prefetch-references` and `save-research-plan`, no other group importing
  it (architecture test and architecture.md amended); `prefetch-references`
  loses `--limit`.
- *Decided at the build, for the owner's review*: a worker answering an
  `identity` the plan's prefetch settled is saved with a warning
  (`worker_claim_settled`), its finding standing over the prefetch's, not
  refused: it read the page the brief handed over. `query-ranking` takes first
  lines from every prefetch of the run, not only the newest.
- *Fixtures (review before commit)*: 8 new stand-ins from live answers, titles
  and distances only (Kościół Pokoju's summary and site, 6 geosearches) and 2
  accepted summaries; the recorded workers' `prefetch-<call>-<n>` citations
  remapped to the new ids by URL (route 1: 4, route 2: 3); route 2's services
  result cites Dino's homepage as its own fourth retrieval (rule 7 leaves the
  page to the store); route-1-research-faults step 4001 expects 1 made, 14
  carried, 2 refused. T2's case now holds the store's facts, no homepage.
- *Measured live, fetching alone* (same ranking, a first call, alternated):

  | Route | Code | Made | Refused | Call | Inside the fetches |
  | --- | --- | --- | --- | --- | --- |
  | 1 | 0.44.2 | 24 | 0 | 31.1, 32.5 s | 8.1, 9.5 s |
  | 1 | increment 1 | 16 | 0 | 2.1, 2.3 s | 7.0, 7.9 s |
  | 2 | 0.44.2 | 20 | 0 | 31.1, 33.1 s | 13.0, 15.0 s |
  | 2 | increment 1 | 12, Dino's homepage left | 0 | 8.1, 6.0 s | 9.7, 7.5 s |

  Route 2's call is now its five geosearches, 1 s apart, and its slowest site.

### Batch D as built: increment 2 (2026-12-05)

Rules 5 and 6 at N = 10. With increment 1, batch D is built.

- *Modules*: `name_rule`, the name rule moved out of `prefetch_geosearch` so
  the ranking reads it (a network module's importers are limited), with the
  picks' count (`picks_reach`); `ranking_order` gains `alternatives`,
  `summary_tier` and `name_only`. `RankedPlace.alternative` and
  `RankedCluster.summary_tier` are in the ranking document.
- *Shown*: `top` and `query-ranking` carry `alternative`, and beside a
  representative `summary_tier` and `name_only` (tier 3's count);
  `query-ranking` fills each one's `first_line`. The skill's §4.1 shows them.
- *Prefetched*: after every topic's picks, so the picks' ids and the recorded
  workers' citations hold (no remap); the alternatives geosearched where
  linkless; tier 2 its summary only, a member's `website` not fetched (the
  design's 14 on route 1 counted summaries).
- *Decided at the build, for the owner's review*: `name_only` leaves out a
  member the rider named (its own entry). The same-place check takes the name
  rule's match either way round, within 300 m.
- *On the replays* (newest rankings): route 1's 7 alternatives (Fort Ostróg's
  Fort "Ostróg" skipped, Wiadukt Srebrnogórski taken), tier 2 3 + 4 + 7;
  route 2's 7 alternatives, tier 2 2 + 2. Route 2's Cmentarzysko (rank 12)
  takes another Cmentarzysko 448 m off as its alternative: two archaeological
  sites at km 16.5, past the 300 m bound, so two places by the rule.
- *Fetches added to the first call* (offline): route 1 17 (4 geosearches, 13
  summaries; Wikidata's three resolve to no Polish article), route 2 14 (10
  geosearches, 4 summaries), none accepted by the name rule. Not timed live.
- *Fixtures*: 31 stand-ins from live answers of 2026-12-05, titles and
  distances only; route-1-research-faults step 4001 expects 4 made, 4
  failed, 27 carried, 8 refused (each request it lacks refused twice).
- *Monitoring* (rule 6b): `run_stats.py`'s prefetch line adds tier 2's size
  per picked cluster and the fetches and seconds it adds ("Tier 2 (D-78):
  0/0/2/2 per picked cluster, 4 fetches made" on route 2's replay).
- *`replay_versions.py --ref 899732f`* (0.44.2 against both increments, the
  12 scenarios): 0.44.2 no longer holds on today's fixtures (the stand-ins,
  the remapped citations, step 4001's figures); the working tree holds all
  12. The documents that differ, and why:
  - *rankings*: `summary_tier` and `alternative` added; Świdnica's cluster
    reordered by the `heritage=1` key, Kościół Pokoju its representative.
  - *prefetch records*: the per-topic scope, `limit` gone; `carried`,
    `refused`, `homepages`, `fetch_time_s`, `research_plan` added; later
    calls carry instead of fetching (route 1's second and third: 4–5 made
    against 23); the top-up record is a new document ("only after").
  - *briefs*: `answered` on tag-reached summaries, `identity` dropped from
    those candidates' claims; ids renumbered with the scope; route 2's two
    Dino shops hold no page (rule 7, the store's chain facts), so its first
    round names 4 where it named 2.
  - *merged candidates and plans*: the prefetch's `identity` findings cite
    the prefetch sources, so stops carry 1–2 more `source_ids`, and the
    check `claims_verified_or_leads` counts one lead fewer.
  - *validation, route 2*: `claims_verified_or_leads` pass → warn: Dino's
    homepage is now the services worker's own `official` source with no
    period (increment 1's fixture edit), so the check reports it as
    untestable, which it is.
  - *research plan, route 1*: Kościół Pokoju's `rank` null → 5 (the
    heritage key ranks it as the cluster's representative).
  Nothing else differs. The scenario baselines are rewritten to these
  figures (11 changed).
- *Tests*: a CLI case for an alternative's `first_line` in `query-ranking`
  (set in the stored ranking: the fixture holds no span past its picks).
- *Accepted* (owner, 2026-12-05): both increments' build decisions and
  fixtures as they stand, "I will see that in action later"; what it does
  to research is read at F's trials and the driven run.

### 9. Prefetch tops up the research plan's candidates

*Built* 2026-12-05, 0.46.0 (§ *Batch D as built*); designed (owner, 2026-12-05: § *Batch D's design*, rules 1–3). *Decided*
before that. Item 1, P1-15.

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

*Built* 2026-12-05, 0.46.0 (§ *Batch D as built*); designed (owner, 2026-12-05: § *Batch D's design*, rule 2; the cross-run
cache V2's). *Proposed* before that (owner, 2026-11-30, from slice 9d #22).
Item 4 before 2026-11-27, P1-18, X-32.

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

*Built* 2026-12-04, 0.44.0 (§ *Batch C as built*); designed (owner, 2026-12-04: § *Batch C's design*, rules 1, 2 and 5;
the store of mappings V2's). *Decided* before that. Item 6, P1-20.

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

*Built* 2026-12-05, 0.46.0 (§ *Batch D as built*); designed (owner, 2026-12-05: § *Batch D's design*, (a) as rule 8, (b) as
rule 7 with the text's form left to T1 and T4, (c) as rule 1). *Not yet
triaged* before that (the prefetch format review, 2026-11-21, measured
offline on the recorded runs since 2026-11-18, with no worker run). Item 12.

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

*Built* 2026-12-05, 0.46.0 (§ *Batch D as built*); in part: designed (owner, 2026-12-05: § *Batch D's design*, rule 4: a
tag-reached summary settles `identity`; who has `identity` alone is task
14's). *Proposed* before that (owner, 2026-12-01, from slice 9d's § Design,
round 4, item 16): it decides what reaches research, as tasks 9 and 10 do.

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

### Batch F's design

Designed 2026-12-05 (owner), in three rounds: tasks 14, 15, 16, 17 (E's,
merged) and 20 (G's, folded). Task 18 was dropped in the same session
(§ 18). Answer lines: "1a; 2a; 3b"; 4 the owner's own rule (below); "5.
good enough to start"; "6 ok"; "7 a"; "8 ok", then at the intake; the
intake by the owner's comments; "kind … option a"; "10 a". A
clarification round the same day: "1a; 2a; 3 ok; 4. why is that relevant
for research?; 5. fixture".

**What was read before deciding** (2026-12-05):

- *The planner's `question` already does the work of claims per
  candidate.* In the recorded briefs most candidates carry one, often all
  (12 of 12, 8 of 8, 4 of 4), and it holds three things: scope ("is the
  exterior viewable freely for a short stop?", "open … and is it outside
  only?"), the stop's minutes and arrival ("The rider's 30 min meal at Dino,
  km 48: open at about 11:26 on 2026-12-03?"), and the why ("Rank 13, taken
  ahead of churches/memorials", "Rider's must"), which D-79 keeps out of a
  brief.
- *S-7's failure is depth, not the first round.* In `sights-constant` the
  fortress carries no prefetched page, so it is already in `first_round`;
  its one retrieval was the operator's homepage, the hours page it links
  would have been a second, and the 5 retrievals left after the first round
  went elsewhere in 3 of 3 trials.
- *Refused saves.* 5 of 66 `save-worker-result` calls in the recorded runs,
  and the smoke run's missing names: `kind` outside the list 3
  (`20261120T075846Z` `shop`, `20261121T192906Z` `restaurant`,
  `20261123T200022Z` `shop`, repaired by the coordinator as
  `research-services-plan-1-repair-1.json`), `name` missing on all 8
  candidates 1 (smoke run `20261130T132422Z`, refused twice, then a scripted
  repair), a citation resolving nowhere 1 (`20261105T093110Z`), a control
  character inside a JSON string 1 (`20261115T075629Z`). Four of six were
  repairable from what the run holds.
- *Nothing reads the worker's `kind`* after the merge: it is copied onto the
  finding (`research_merge.py`); a stop's kind is the planner's and stop
  placement's (`stop_marks`).
- *A claim below its bar stays `confirmed` in the merge.* The merge warns
  (`worker_claim_below_bar`) and keeps the status, and `brief._settled`
  treats `confirmed` as done, so a later brief never asks it again;
  validation makes it a lead only at the plan.
- *The prefetch holds the article title.* Route 1's recording holds «Pałac w
  Krzyżowej», reached by way/256692653's own `wikipedia` tag, for the stop
  the plan calls «Pałac».

**Rules.**

1. **A candidate carries its own claims** (task 14; answer 1a). The planner
   lists each candidate's claims in the research plan, the topic's list
   being the default, and `save-research-plan` checks the list is a subset
   of the topic's. §4.1 already shows the rider "the claims research would
   settle about it", so the rider narrows them there ("no tours means a lot
   of research can be skipped"). A candidate with no open claim — after the
   run's merged research and the prefetch's answer — is not in the brief,
   as `derive_brief` already does. Task 13's leftover follows: a roadside
   look carries `identity` alone, its tag-reached summary answers it, and it
   takes no quota.
   - *Rejected*: claims derived by code from the stop (the rider's stop
     preferences are free text only the agent reads, D-62); a fixed rule
     from the stop's length (a threshold that is not a real choice).
2. **Claims in a fixed order, and a candidate stops where its premise
   fails** (tasks 14, 15; answers 2a, 5). A candidate's claims are listed
   identity, access, hours, water_available, visit_minutes, visit_forms. An
   `identity` that is `not_found` or an `access` that is `contradicted` ends
   the candidate. After a closed access the tool fills the claims after it
   `not_applicable`, citing the `access` sources: no hours apply to a closed
   place. So `hours` is asked only where access may be open, and the worker
   needs only "in the listed order".
   - *An unwritten claim was never reached* (17(b) reversed, clarification
     round, answer 1a). `not_found` is the worker's to write where it looked;
     with rounds, a quota that runs out leaves later claims of a researched
     candidate unattempted, and `not_found` there would assert a search that
     never happened. `not_researched` gains an optional `claim`, and the
     intake fills one entry per unwritten claim of a candidate the result
     returned, with the existing reasons: `quota_spent`, or
     `nothing_searchable` after an `identity` that is `not_found`. Rejected: a
     new claim status (`not_reached`), a value every reader of the vocabulary
     would handle.
   - *Rejected*: a second research pass for `hours` (the rider waits twice).
3. **The brief carries the claims, not the planner's question** (answer 3b;
   the clarification round). Per candidate its `claims` (rule 1), and no
   free line: the planner's note stays in the research plan as its record,
   and the why stays out of the brief (D-79). What the questions carried
   goes where it is already decided: their scope is the claims; a stop's
   arrival is code's, which reads a place's hours at that arrival after
   research (D-39's arrivals, `hours.py`), so the worker reports the hours
   on the ride date; whether a visit fits the stop's minutes is the
   coordinator's (D-60: report what a visit costs, never whether the day can
   afford it). The recorded "guided tour times …, whether a cyclist can join
   a tour around 10:30" becomes `visit_forms` and `hours`, read against the
   arrival by code. `notes` then hold what the claims cannot carry.
   - *Rejected*: `question` kept; one free line kept beside the claims; the
     stop's minutes and arrival in the brief (owner: "why is that relevant
     for research?" — nothing the worker settles depends on them, and no run
     document holds a draft day before research to compute them from).
4. **The spending order is rounds of claims** (task 15; the owner's rule:
   "every candidate has a go in first round. Prefetch can limit claims list
   but shouldn't be included to researcher retrievals, it doesn't matter if
   prefetch happened or not just do what brief said, keep logic simpler").
   The brief's `order` replaces `first_round`: items `"<ref> <claim>"`,
   round *k* holding each candidate's *k*-th open claim, the candidates in
   priority order (the rider's, then the plan's, which is the ranking's;
   `_in_spending_order`). P1 with [identity, access] and P2 with [access,
   hours, visit_minutes] give `P1 identity, P2 access, P1 access, P2 hours,
   P2 visit_minutes`.
   - The prefetch only removes claims from a list; it is never a retrieval
     and never meets the floor, so `first_round`'s exclusion and
     `floor_issues`' `prefetched` credit go (D-80 and D-77 amended).
   - An item is a turn, and a turn is one retrieval (clarification round,
     answer 2a): a page answering `access` and `hours` together leaves `P2
     hours` settled, skipped; a page a search found is fetched on the
     candidate's next turn or in the pass below. The fortress's homepage is
     fetched on its `access` turn and the hours page it links on its `hours`
     turn. The quota stays counted in retrievals.
   - After the last round, quota left goes back over the unsettled items in
     the same order, up to each candidate's cap (owner: "lets see that in
     practice").
   - `worker_not_breadth_first` holds unchanged: no candidate's *k*+1-th
     before every candidate with *k* open claims had its *k*-th.
   - S-7 is reached through rule 1, not an exception: with most sights a
     look carrying `identity` alone, often prefetched, round 2 is short and
     the fortress's `hours` early. If the sweep at the build still shows a
     rider's `hours` far back, the lever is the order inside a round.
   - *Rejected*: every candidate one retrieval with the prefetch counting
     only for its claim (the floor's arithmetic kept, the fortress's second
     less likely: 11 owed of quota 12 on `sights-constant`); a rider's stop
     followed to its cap before any other's first (an exception the rounds
     make unnecessary).
   - *The sweep* (free, offline) runs at the build, once rule 1 exists: per
     recorded brief, with the claims each plan's `question` implies, who has
     which turn and who is left at zero.
5. **A cluster's members leave the brief** (task 16; answer 7a). The
   `cluster` keeps its id and span; the worker answers what the centre
   offers from the representative's page. 2 of 7 trial results named a
   member, and the names were 20% of route 1's brief (1.6 of 8.2 KB). Tier
   2 is the rider's at §4.1 (D's rule 6).
6. **The intake repairs what the run determines** (task 17; the owner:
   "merge should be fault tolerant and patch worker results using brief or
   prune unreliable data … Another way is to pre merge check that implement
   repair so merge can be simpler"). `save-worker-result` reads the
   worker's file leniently, repairs it, and saves the repaired result; the
   raw file stays as written (D-96), each repair is an issue with its own
   code (the trials count them, `save_codes`), and the saved document lists
   what changed.
   - *Repaired*: `name`, `at_km` and the reference's form from the brief and
     discovery, whatever the worker wrote (its name kept as
     `name_as_returned`; a worker's own find, with no reference, keeps the
     name it wrote, its only identity); a control character inside a JSON string, read
     leniently; a `kind` outside the list saved as `other` (answer: option
     a, the worker keeps setting `kind`); a `confirmed` claim below its
     claim's bar, or whose source states a period that excludes the brief's
     ride date, saved as `lead`; a source stating no period stays
     `confirmed`, validation's *untestable* verdict unchanged (D-29;
     clarification round, answer 3) (answer 8, moved to the intake: the merge then
     has nothing to adjust, and a later brief asks the claim again).
   - *Kept, with a warning*: a claim the brief did not ask, reported as
     bought outside the plan; the merge's refusal (`worker_claim_not_asked`)
     becomes that warning, and two findings on one claim already merge to
     `contradicted` where they disagree.
   - *Refused, the coordinator's to repair* (owner: "coordinator can be
     final fallback"): a file not readable as JSON, a result naming another
     brief, a citation resolving nowhere (the tool cannot tell a typo from
     an invention; saved, it would fail validation's `source_ids_resolve`
     at the plan), a candidate with a reference discovery never found or a
     position without a reference. 1 in 66 recorded saves; the candidate
     case never.
   - *Not built until a case*: value-shape repairs (`"45 min"`, a missing
     `tier`, a value over 300 characters); batch 1 named the rules, and no
     recorded save since broke them.
   - D-96 amended: routine repairs are the tool's, the coordinator's repair
     file the fallback for a refusal. D-17 unchanged.
   - *Rejected*: a candidate that looks invented dropped and the rest saved
     (the signal is the strongest one, the case unseen, and the coordinator
     is the fallback); an unresolved citation removed with its claim made
     `not_found` (not a repair the tool can justify).
7. **17(a) and (e) as text**, in the rewrite: the services worker's
   "dependency" section goes (a dependency is the coordinator's to state,
   D-15, and the worker may not read what it rests on); top-level
   `uncertainties` are not asked as copies of a candidate's; `notes` hold
   what the claims cannot carry (rule 3). No derived field and no cap are
   built.
8. **A stop is named by its article's title** (task 20; answer 10a).
   `merge-research` names a candidate by its tag-reached article's title
   where the prefetch answered `identity` (D's rule 4), recorded as named
   from the prefetch with the OSM name kept beside it; `resolve-stops` and
   the report read the merged name. A code-fetched title is not a worker's
   string, so D-41's objection does not hold; a geosearched page answers
   nothing, a linkless place keeps its OSM name, and so does a stop no
   research merged. «Pałac w Krzyżowej» is
   unique where two places in Krzyżowa are «Pałac».
9. **One rewrite, after the code** (§ *Batches*): research-worker.md, both
   definitions and the skill's §5 text, by the review rows tagged F
   (§ *From the owner's review*). The contract's field list is deleted and
   points to the example: the model stays the one copy, through the example
   and the schema (owner: "not 100% convinced but lets see").

**`D-` entries**: D-77 (the order in rounds of claims, a turn one
retrieval; the prefetch no retrieval; `not_researched` per claim), D-80 (a
prefetched page no longer a candidate's one), D-79 (the brief's fields: claims and
`order`; no question, no members), D-96 (routine repairs the tool's), D-41 (a name from a tag-reached
title).

**Increments**: (1) the intake (rule 6), alone on the save step; (2) rules
1, 2, 3 and 5, the brief's content, with the research plan's claims; (3)
rule 4, the order, with the sweep; (4) rule 8; then the rewrite (rule 9),
T3–T6, the driven run and § *The close*.

**Done when** (both routes' replays unless named):

- a candidate's brief entry lists only its plan's claims, in rule 2's order,
  and a candidate whose claims are all settled or answered is absent;
- the brief's `order` lists each candidate's *k*-th open claim before any
  *k*+1-th, the rider's candidates first in each round, and no prefetched
  page is counted as a retrieval;
- a brief carries no planner's free text and no cluster member's name;
- on a test fixture — `sights-constant`'s plan with per-candidate claims as
  its recorded `question` lines imply, a look carrying `identity` alone —
  the fortress, a rider's stop with open `hours`, has its `hours` in the
  brief's second round or earlier (the replays' recorded plans predate
  per-candidate claims, so they show the rounds' order only);
- an unwritten claim of a returned candidate is saved as never reached
  (`not_researched` with its claim), not `not_found`;
- a recorded result saved without names, or with `kind` `shop`, is saved
  repaired, each repair an issue; a claim below its bar is saved `lead`; an
  unresolved citation is still refused;
- an unasked claim is saved and merged with a warning;
- the Krzyżowa stop is named «Pałac w Krzyżowej»;
- at § *The close*: T3–T6 and the driven run read S-7, the slice's outcome.

### Batch F as built (2026-12-06)

Increments 1–4 and the rewrite (rule 9), 0.47.0. T3–T6, the live worker
trials and the driven run are left, each on the owner's go.

- *Modules*: `worker_intake` (rule 6, rule 2's filling), between
  `research_merge` and `worker_review` in architecture.md's table;
  `research_constants.CLAIM_ORDER`; `brief.spending_order`;
  `resolve.named_by_research`. Stored shapes added:
  `ResearchCandidate.claims`, `NotResearched.claim`, `Candidate.name_as_returned`
  and `WorkerResult.repairs` (both tool-filled, out of the worker's schema),
  `ResultRepair`, `MergedCandidate.name_from: prefetch` with `osm_name`;
  `BriefCandidate.question`, `BriefCluster.members` and
  `WorkerBrief.first_round` removed, `WorkerBrief.order` added.
- *Issue codes*: `worker_result_control_character`,
  `worker_reference_form_repaired`, `worker_kind_outside_list`,
  `worker_name_from_discovery`, `worker_position_from_discovery`,
  `worker_claim_after_closed_access`, `worker_claim_never_reached` (info);
  `worker_claim_below_bar` (now a repair) and `worker_claim_outside_ride_date`
  (warning); `research_candidate_claims_outside_topic` (error);
  `worker_claim_not_asked` is a warning against a brief too.
- *`D-` entries amended*: D-41 (a name from a tag-reached title), D-76 (the
  bar at save), D-77 (rounds of claims, a premise that fails, a claim never
  reached), D-79 (claims per candidate, no free line, no members, the
  warning), D-80 (a prefetched page no retrieval), D-96 (routine repairs the
  tool's); the index's D-96 title.
- *Rewritten* (rule 9): research-worker.md 17.9 → 13.7 KB, research-sights.md
  5.6 → 3.9 KB, research-services.md 3.3 → 2.5 KB (a first cut to 8.0, 2.2
  and 1.7 KB dropped guidance the brief and the tool do not carry — the
  coordinator's boundary, a missing example, the identity fields, the bar's
  reasons, where a sight's hours are — and was redone at the owner's word,
  2026-12-06: "rewrite may be too aggressive"); the skill's §4.1 and §5
  and procedure §5 where they named `first_round`, the note, the repairs and
  the stop's name. The contract's field list is gone, the example the one
  copy. The review rows tagged F that the rewrite answers are listed below,
  to delete at the owner's reading of the rewrite.
- *Decided at the build, for the owner's review*:
  1. *A research title names the stop over the reading's name.*
     `day_stops._stop_name` puts the rider's reading first; a reading's name
     is the agent's match key, and on both routes' final candidates every
     given reading name equals the mapped name (7 of 7 on route 1, 9 of 9 on
     route 2) except where research named the place. So a place whose
     resolved name differs from the pass's is called by the resolved name;
     nothing else moves. Rider-visible on the replays: route 1 «Pałac» →
     «Pałac w Krzyżowej»; route 2 «Pałac Kornów» → «Pałac Kornów w
     Pawłowicach», «Pałac» → «Pałac w Rzędziszowicach».
  2. *The merge names from the title even where a worker answered
     `identity`*: the title is code's whatever the claim's finding. Route 1's
     merge also renames Bardo's church to «Bazylika Nawiedzenia Najświętszej
     Maryi Panny w Bardzie» and «Dwór obronny w Bielawie» to «Dwór w
     Bielawie», the second less telling than the mapped name.
  3. *A reading is not matched by the title*: `resolve-stops` matches on the
     mapped names as before and names the matched place after. A rider
     writing «Pałac w Krzyżowej» resolves only through `settlement` as
     today; matching by title would add a `NameTag`.
  4. *Repairs that leave what a claim says are info*; the two that change a
     status are warnings, so a replay's step status does not move for a
     renamed candidate.
  5. *A reference nothing in the run holds* gets its ref as a name, so the
     review refuses it as undiscovered rather than the model as nameless.
  6. *The bar is checked at the intake with or without a brief*;
     `worker_claim_unreported` no longer fires against a brief (every
     unwritten claim is filled), and still does against a topic.
  7. *An unreadable merge at `resolve-stops`* refuses with
     `research_unreadable`, as `adjust-variant` and `save-plan` do.
  8. *The example result still shows `name` and `at_km`*: the tool overwrites
     both for a briefed candidate, and a worker's own find needs its name.
- *The sweep* (rule 4, offline): both recorded plans saved again with the
  claims each `note` implies — a pass-by `identity` alone. Turns, the quota
  ending after turn 12 (sights) and 5 (services); a page answering two claims
  skips the second, so these are the latest each turn can fall:

  | Route, topic | Candidates, turns | A rider's `hours` at turn | Left out by the prefetch |
  | --- | --- | --- | --- |
  | 1, sights | 8, 13 | fortress 9 (round 2) | 2 palaces (identity answered) |
  | 1, services | 2, 4 | — | — |
  | 2, sights | 8, 17 | Pałac Kornów 13, Wieża 16 | none |
  | 2, services | 4, 8 | Rabat 5, Dino 6 | — |

  Route 1 meets the outcome's premise. Route 2 puts five rider sights in the
  first round, so two rider `hours` fall past the quota and the rider's Dino
  past the services' 5, unless pages settle two claims at once. The design's
  lever is the order inside a round; not changed here, read at the trials.
- *`replay_versions.py --ref HEAD`* (the 12 scenarios): what differs is the
  briefs (`question`, `members`, `first_round` gone; `order` added), the
  plans' candidate `claims` (filled with the topic's list), the saved
  results (`repairs`, `name_as_returned`; route 1 sights 4 names, route 2 1),
  the merges (`name_from: prefetch`: route 1 6 candidates, route 2 3), the
  stop candidates, stages, plans and validation of the renamed stops (item 1),
  and the prefetch records' timings by a millisecond. No recorded result
  needed a status repair or a never-reached claim: their workers answered
  every claim the briefs asked. Baselines rewritten (11 changed: the repair
  codes in the save steps); route-1-nothing-retrieved holds.
- *Tests*: `test_worker_intake.py` (each repair, the refusals);
  `test_cli_refusals.py`, route 2's recorded services result saved without
  names and with `kind: shop`, and an unresolved citation still refused;
  `test_cli_brief_rounds.py`, route 1's plan with the implied claims (the
  fortress's `hours` in round 2, one turn a candidate a round, the pass-bys
  the prefetch settled left out); the brief's claims, rounds and the
  prefetch as no turn; the research plan's default and refusal; the floor no
  longer credited for a prefetched page.
- *Not done*: T3–T6 and the live trials (the worker baselines and the
  constant cases' `brief` digest move there); whether `sights-empty` and
  `services-empty` stay (the review row); the smoke run on route 1, then the
  driven run (§ *Batches*).
- *Review rows the rewrite answers*: § *From the owner's review*, every row
  tagged F or 17 but the dropped 18's and the `retrieved_at` one (now said:
  at the fetch, in UTC): the bar, the field list, research failures, the
  whole-document rewrite, the repair files, the dependency section, a
  definition's scope, *Stay inside your topic*, the bar paragraph, *nothing to
  research*, the override path (now `contradicted`, both cited; the code
  keeping a worker's own record is unchanged, not yet checked against the
  replays), the brief followed as given, `question`, the narrowed claims,
  `hours` after `access`, the stop between claims, the prefetch as no
  confirmation, and *say what to do*.

### 14. Claims per candidate

*Built* 2026-12-06, 0.47.0 (§ *Batch F as built*). *Designed* (owner, 2026-12-05: § *Batch F's design*, rules 1–3). *Decided*
before that. Item 2, P1-16; item 10's first half.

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

*Built* 2026-12-06, 0.47.0 (§ *Batch F as built*). *Designed* (owner, 2026-12-05: § *Batch F's design*, rule 4, the owner's
rounds of claims). *Decided* before that. Item 3, P1-17; item 10's second half; X-14, X-06.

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

*Built* 2026-12-06, 0.47.0 (§ *Batch F as built*). *Designed* (owner, 2026-12-05: § *Batch F's design*, rule 5). *Proposed*
before that (owner, 2026-11-30).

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

*Built* 2026-12-06, 0.47.0 (§ *Batch F as built*). *Designed* (owner, 2026-12-05: § *Batch F's design*, rules 2, 6 and 7: (b)
in rule 2, reversed: an unwritten claim is never reached; (c) in rule 6's
intake; (a) and (e) as text). *Decided* before
that (P1-21 a–c, e), designed here with the research rework (owner,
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
    it; with `notes` (1.8–3.2 KB) counted whole,
    about 30–40% (the sources' fields, 0.9–1.5 KB, stay the worker's: task
    18 is dropped). The writing turn is 24–29k output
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

*Dropped* (owner, 2026-12-05). Neither fix considered — a hook logging the
web calls, nor one entry per web call written by the worker — makes research
find more: the worker's count has matched the trials' hook every time (12
of 12), the invented `retrieved_at` is read only for order and a date, and
the source fields are 0.9–1.5 KB of a 12–15 KB result whose output is three
quarters thinking. The exact count a measurement needs is
`scripts/measure/transcript_stats.py`'s in a driven run and the trial
hook's in a trial. The cases (the invented times of 8c's closing runs, the
services worker spending 3–4 retrievals and writing no source) and the
redesign that records each retrieval by construction are
docs/plan/future.md § *Research as a list of small tasks*. Its text is at
`0e6d872`.

## The planner and the plan

### 19. A question after research: the planner searches on its own

*Moved* to docs/plan/future.md § *Research as a list of small tasks*, *A
town's sights after research* (owner, 2026-12-05): not blocking, close to
the cluster logic the redesigned research wants, kept there in full.

### 20. A stop keeps its bare OSM name

*Built* 2026-12-06, 0.47.0 (§ *Batch F as built*). *Designed* (owner, 2026-12-05: § *Batch F's design*, rule 8). *Folded into
F* before that (owner, 2026-12-05): the rule left is that a stop is named by
its tag-reached Wikipedia article's title where the prefetch answered
`identity` (D's rule 4), and by its OSM name otherwise. A code-fetched title
is not a worker's string, so D-41's objection does not hold; a geosearched
page answers nothing, and a linkless place keeps its OSM name. Route 1's
prefetch recording holds «Pałac w Krzyżowej» for way/256692653. It changes
what the rider reads; the design names where the title is read (the merge
or `resolve-stops`) and how it settles the two «Pałac» in Krzyżowa.
*Proposed* before that (slice 8e's closing runs, owner, 2026-11-23).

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

## Measuring what reaches research

*Proposed* (2026-12-05, at batch D's design); the owner decides which tests
run and when. The prefetch and the store of local facts (D-101) are, for
some cases, a cheaper replacement for research and a way to make it more
efficient. Nothing so far measures how much, or in what form a page serves a
worker best.

### The funnel, as the owner states it

ranking (the rider's interests first, then the most notable places) →
geosearch (a page for a linkless sight) → prefetch (basic information,
identification), with the store's chain and calendar facts beside it →
§4.1, the rider narrowing or adding on the first lines → research (the
specific claims, only where still open). Geosearch and the prefetch are time
the rider waits before research starts (owner: "it delays when research
start, so yes I will notice that"); concurrent fetches across hosts and
research starting as pages arrive are future improvements (docs/plan/future.md
§ *The prefetch fetches one URL at a time*).

### What the recorded runs show

Measured 2026-12-05 on the 12 driven runs from `20261118T073335Z` to
`20261203T090048Z` holding a prefetch and worker results (every brief
`prefetch: used`); smoke runs before 2026-11-30 are left out, since their
sandbox lost the websites (testing/isolation.md).

| | Sights | Services |
| --- | --- | --- |
| Brief candidates holding a prefetched page | 42 | 19 |
| …of which no claim cites the page | 6 (all on or before 11-21) | 1 (11-18) |
| Claims stating a value | 129 | 36 |
| …citing a prefetch source | 43 (33%) | 20 (56%) |
| …citing only prefetch | 34 | 13 |
| Breakdown of the prefetch citations | `identity` from Wikipedia 33, `identity` from a website 3, `visit_forms` 4, `hours` from a website 2, `access` from a website 1 | `hours` from a website 12, `identity` from a website 6, `access` from a website 2 |
| A prefetched URL fetched again by the worker | 0 | 1 (11-18) |

- *A Wikipedia summary is read for `identity`, little else*; Wikipedia
  never gave `hours` or `access`. The summaries are 20–43 KB of a run's
  3.8–9.0 MB prefetch layer; the websites are the rest.
- *Every text file a brief named was read*: 11 of 11 unique files, 6–19 KB
  each — the marketdino.pl homepage on 6 runs, spitzberg.pl on 2 (its links
  led to the hours page fetched next), Tkalnia's hotel page, a Żabka shop
  page, the Muzeum Tradycji Rybactwa page. Task 12's "a worker read 0–1 text
  files" counts how often a brief carried one, not how much workers want them.
- *A Wikipedia entry carries its `extract` and no `text`*, and is read as an
  identity check while counting as the candidate's one retrieval: in slice
  9e's trials the prefetched palaces went `not_researched` in 4 of 7 ("carry
  no text in the brief"; task 15).
- *The store and the prefetch duplicate one fact.* 11 of the 12 services
  `hours` citations rest on Dino's homepage, `lead` "chain standard Mon–Sat
  06:00–22:30" in all but one (11-20, `confirmed` from the chain's
  homepage). On `20261203T090048Z` the services brief carried Dino's two
  chain facts from the store (D-101 §5) and the homepage, about 800 KB raw
  on every prefetch call; the worker read the page and wrote the store's
  fact as a lead.
- *What a page costs a worker.* WebFetch hands the worker a smaller model's
  answer, 0.2–2.2 KB (about 1 KB typical); a search result is 2–5.5 KB
  (task 12). A prefetched text file is read whole, 6–19 KB, but spends no
  quota and is recorded by code (D-80). Which is cheaper per claim settled
  is not measured.

### What exists to measure with

No test of the prefetch's format exists (engineering.md, future.md, slice
9c and the testing documents checked 2026-12-05); task 12's offline review
(2026-11-21) is the only evidence, and it ran no worker.

| Case | Brief | Baseline | Prefetch in its brief | A format trial on it tests |
| --- | --- | --- | --- | --- |
| `sights-constant` | route 1, `20261123T204155Z`, 11 candidates, quota 12 | 3 trials, 0.41.0, Haiku: 12 web calls, about 31k output tokens, $0.17–0.20 and 2.6–3.1 min each; S-7 (the fortress's hours) 0 of 3 | 4 Wikipedia extracts, no website text | Wikipedia only: extract against full article, and whether a prefetched palace is skipped |
| `services-constant` | the same run, 2 candidates, quota 5 | 3 trials: 3 web calls, about 8k output tokens, $0.08 and 0.8–1 min each; S-11 2 of 3 | Przystań. Tu's Facebook page (0 bytes), Łukowa with no link | nothing: no readable website |

`save-research-plan --no-prefetch` (D-80's switch for comparison) exists and
no trial or run has used it. Slice 9e's 7 earlier sights trials read the
same brief.

### Two questions the tests answer

1. **Is a page shared through the brief, or the worker's own fetch, the
   better way for a worker to read it?** Proposed: the Wikipedia extract is
   shared (small, settles identity); a website reaches the brief as its link
   and the lines around hours and price words (task 12(b)), depth left to
   WebFetch; decided on T4.
2. **Workers with more responsibility.** (a) Workers geosearch and prefetch
   themselves: proposed against, since code does it with no tokens,
   deterministically and recorded, and C's name rule rejected every wrong
   page where the trial workers' searches found "other villages of the same
   name". (b) Code still fetches; the brief carries more candidates, each
   with its first line and what the prefetch settled, and the worker decides
   which need research. Valid and close to the owner's long-term direction
   (§ *From the owner's review*, row 15 "delegate research to smaller
   research tasks"). It replaces D-77's floor with "a candidate its page
   settles needs no retrieval", and the worker's judgement replaces task
   14's claims per candidate; the early runs broke a given order until code
   handed it over. Its test, T7, moved to docs/plan/future.md § *Research
   as a list of small tasks* (owner, 2026-12-05); batch D
   builds what both paths need, the record of what a prefetch answered.

### The tests

Costs from the recorded trials: a sights trial about $0.18 and 2.8 min, a
services trial about $0.08 and 1 min (Haiku). Batch F changes the brief, so
the `brief` digest and every baseline move with it: a live trial before F is
recorded again after it.

| # | Test | Decides | Cost | Proposed timing |
| --- | --- | --- | --- | --- |
| T1 | Offline: where the hours and price lines sit in the 11 text files workers read | whether a page cut to its hours lines loses anything (task 12(b)) | free | done 2026-12-05, below |
| T2 | A worker case from route 2's `20261203T090048Z` services brief (Dino's homepage with its chain facts) | needed by every website test: `services-constant` has no readable page | free | done 2026-12-05, below |
| T3 | T2's case, k=3 live | the baseline T4 and T5 read against | about $0.25 | with F |
| T4 | Format (its Wikipedia arm moved to slice 10a 2026-12-07, owner). Websites on T2's case: none / full text (the hours-lines arm dropped after T1). Wikipedia on `sights-constant`: extract / full article. k=3 each; tokens per page read from the transcripts | question 1: text against WebFetch on tokens, claims and quota | about $0.50 + $0.55 | with F |
| T5 | *Dropped 2026-12-07 with `services-route-2` (owner): F's store already replaces the homepage (D-80, D-101).* Store against homepage: T2's case with and without the Dino homepage, the chain facts in both, k=3 | whether the store replaces a chain's homepage with no loss | about $0.25 | with F |
| T6 | *Moved to slice 10a 2026-12-07 (owner).* Prefetch on and off (`--no-prefetch`) on `sights-constant`, k=3 | the prefetch's whole value in quota and tokens | about $0.55 | with F |

Read on each: `web_calls`, `retrievals_spent`, output and writing-turn
tokens, the claims citing prefetch by claim and status, and the case's label
(S-7, S-11). Each run needs the owner's go; the costs above are on the
main session's Opus, re-estimated with it on Sonnet in § *Ready for the
worker trials* below (2026-12-07).

**T1, done** (2026-12-05). The 11 text files read (6 of them Dino's
homepage on as many runs), each line matched for a time range, an hours
word or a weekday with a figure, a price word, or a link to an hours,
ticket or menu page, kept with one line either side:

- *The hours are not where a cut could find them cheaply.* The matched
  lines start at line 1 (Dino's header: "Markety czynne: pon-sob
  6:00-22:30") to line 16, and the cut keeps 29–64% of a page (2.1–8.5 KB
  of 5.7–18.6 KB): a weekday word matches promotions and navigation too.
- *A cut loses claims.* The Muzeum Tradycji Rybactwa page (11-30) gave its
  worker four claims — `identity`, `access`, `hours`, `visit_forms` (the
  exhibitions) — and only `hours` is in the matched lines; Tkalnia's page
  (11-21) gave `access` (the hotel's address, reservations by phone), which
  no hours or price word matches.
- *A page can hold no hours at all.* The Żabka shop page (11-30) has none
  in its text (the hours are drawn by script); the worker wrote `identity`
  as a lead.
- So: a page is kept whole. T4's "hours lines only" arm is dropped (owner,
  2026-12-05); its website arms are none and full text.

**T2, done** (2026-12-05). `tests/fixtures/workers/services-route-2/`: the
route 2 scenario replayed to step 48 (`save-research-plan`), the services
brief as it was written — 4 candidates (Rabat and Dino the rider's, Dino
and Zajazd Żmigródek the planner's), quota 5, ride date 2026-12-04, both
Dinos carrying the homepage's text and the store's two chain facts. Label
S-11 as `services-constant`'s. The state builds offline
(`tests/scripts/test_worker_trial.py`); no trial run, no baseline yet (T3).
It holds no shop page of its own (Żabka's and Biedronka's were route 2's
11-23 and 11-30 runs, not this one), so a shop page's arm needs another
case if it is wanted.

**Ready for the worker trials** (2026-12-07, offline; nothing run live).
What a trial reads, beyond S-7 and S-11 (testing § 7, *A case*):

| Label or measure | Case | Reads | Catches |
| --- | --- | --- | --- |
| S-12 `condition_stated` | `sights-constant` | Krzyżowa's notes or claims state booking or a guided tour only | the rewrite's section on unschedulable sights dropping its effect |
| S-13 `contact_for_lead` | `sights-constant` | the fortress's `hours` not confirmed → a phone or email in its notes; not judged when confirmed | *A lead the rider can close in a phone call* |
| S-14 `first_round_in_order` (dropped 2026-12-07, item 4: it read `retrieved_at`) | the three constant cases | each candidate's first source, by `retrieved_at`, in the brief's `order` | turn order beyond `worker_not_breadth_first` |
| `prefetched_fetched` | every case, from the trace | a `WebFetch` of a URL the brief prefetched | D-80's "do not fetch its `url` again" |
| `below_bar` | every case, from the save | trials whose `confirmed` the intake saved as a `lead` | the signal the intake's repair hides |

Limits, each a proxy for a model grader: S-12 and S-13 match words and
patterns; S-14 trusts the worker's `retrieved_at` (it has no clock), leaves
out a candidate with a failed search (no time) and a prefetched page carried
into the file, and reads only round one, since a source does not name its
claim. On route 1's recorded result (0.31.0): S-12 missed (Krzyżowa not
reached), S-13 not judged (the hours confirmed), S-14 met on Pieszyce and
Pokoju, the fortress being left out for its failed search; that worker also
fetched the prefetched kosciolpokoju.pl homepage again. Not labelled: a
mapped opening time contradicted with both cited — no case has known-wrong
mapped hours.

*The old documents cannot be run on F's code.* 3217b10's research-worker.md
tells the worker to spend `first_round` and answer each `question`, and F's
brief has neither, so that arm would test documents against a brief they do
not describe. The rewrite is measured with F as one change: the *before* set
on 3217b10 (code and documents), the *after* on F, the same day.

The sets, in order (the empty cases first: cheap, no web), three trials an
arm (owner, 2026-12-07). The main session that hands the brief over runs on
Sonnet at high (testing § 7): on Opus it cost $0.034–0.080 a trial, and at
Sonnet's half price about $0.02–0.04. Each trial's estimate is 0.41.0's
worker cost (Haiku: sights $0.12–0.13, services $0.043, empty $0.003) plus
that; F's brief may move the worker's share, which the sets now record.

| # | Set | Worktree | Trials | A trial | Set |
| --- | --- | --- | --- | --- | --- |
| 1 | `sights-empty`, `services-empty`: the rewrite's fixed load | 3217b10 and F | 3 an arm, 12 | about $0.02 | about $0.25 |
| 2 | T8: `sights-constant`, before and after F | 3217b10 and F | 3 an arm, 6 | about $0.15 | about $0.90 |
| 3 | T8: `services-constant`, before and after F | 3217b10 and F | 3 an arm, 6 | about $0.06 | about $0.35 |
| 4 | T3 (recut): `sights-constant` on real pages, its post-F baseline and T4's full-text arm | F | 3 | about $0.15 | about $0.45 |
| 5 | T4 websites, no text (recut): `sights-url-only` | F | 3 | about $0.15 | about $0.45 |
| 6 | T4 Wikipedia, the full article: moved to slice 10a (owner, 2026-12-07) | — | — | — | — |
| 7 | T5: dropped with `services-route-2` (owner, 2026-12-07) | — | — | — | — |
| 8 | T6, `--no-prefetch`: moved to slice 10a (owner, 2026-12-07) | — | — | — | — |

Sets 1–3, the rewrite's question, about $1.50; 4–8, the prefetch's, about
$0.90 for 4 and 5 alone, about $2.40 in all: T5 dropped, and 6 (the
Wikipedia full article) and 8 (T6, prefetch off) moved to slice 10a
(owner, 2026-12-07: «set 6 and 8 can go to slice 10a to review it then with
more data based on current solution»), the test set's objective being
which way of giving a worker a website is the more efficient, the page
prefetched or the worker's own fetch. Wikipedia summaries and the
geosearch stay prefetched whatever it decides, since a summary settles
`identity` by code (D-80). The website arm is built (`sights-url-only`,
below). A set's figures move by three trials' spread:
read a label's k of n beside the trials' own results (testing § 7).

**T3–T5 on F, recut 2026-12-07** (owner: «cut a sights case with website
text for T3–T5»). Item 1's pages make `sights-constant` itself the case
with website text: its brief carries Kościół Pokoju's homepage (20 KB of
text, real from the smoke runs' pages) beside nine Wikipedia summaries,
and no other sights state holds a website (route 2's sights brief has
none). So no new state was cut; the arm was:

- *T3*: `sights-constant` on the real pages (`--pages-from
  ~/gpx-trial-smoke/results/runs`), k=3: its post-F baseline (item 3, for
  the sights) and T4's full-text arm, one set for both.
- *T4, websites*: `sights-url-only`, a new case on the same state, the
  brief kind `url-only` (`worker_trial.author_url_only`): the constant
  brief with its prefetched websites taken out and their addresses left as
  starting points, written as the next brief version, so the worker reads
  the page by its own fetch; everything else is the constant brief's, and
  a website that answered a claim is refused, since taking it out would
  make the brief ask more. Label S-15, on both cases: Kościół Pokoju's
  `access` `confirmed` on `kosciolpokoju.pl`, the judge now reading a
  prefetched page cited by its id as well. The homepage holds no hours or
  entry terms, but links to its visiting page (`/zwiedzanie/`): with the
  text the worker can follow the link, without it it fetches the homepage
  and gets WebFetch's answer. `access` is the label, not `hours`: Kościół
  Pokoju is the tenth of ten candidates, so its round-one turn is reached
  within the quota of 12 and its `hours`, round two, mostly is not. The
  route 1 run's own result scores S-15 not met (its `access` a lead). The
  arm differs by one page of ten candidates: read S-15, the candidate's own
  retrievals and the tokens of the turns on it before the set's totals.
- *T5, store against homepage*: dropped, and `services-route-2` with it
  (owner, 2026-12-07). Not a sights question, and on F its premise is
  gone: the store holds Dino's facts, so the homepage is left unfetched
  (D-80, D-101; `test_a_chains_homepage_the_store_holds_is_left_unfetched_with_why`
  holds it) and the case's brief carried no page.

**Set 1, run 2026-12-07** (the owner's go; 12 trials, $0.27). The *before*
arm on 3217b10 with F's runner and worker fixtures copied in, the *after* on
748b51a with this change's 11 files copied in, both `dirty`; workers on
Haiku, the handover on Sonnet at high. Medians, before → after, 3 trials an
arm:

| Case | Peak context | Output | Writing turn | Worker s | Trial $ (worker $) |
| --- | --- | --- | --- | --- | --- |
| `services-empty` | 15,564 → 12,516 | 1,867 → 1,522 | 837 → 756 | 10.6 → 8.8 | 0.025 → 0.020 (0.0033 → 0.0025) |
| `sights-empty` | 15,099 → 13,486 | 1,624 → 1,531 | 913 → 806 | 9.4 → 9.1 | 0.020 → 0.020 (0.0029 → 0.0027) |

- *The rewrite cut the fixed load*: peak context 1.6–3.0k lower, outside
  the *before* arm's min–max in both cases (services 14.4–16.1k →
  12.4–13.6k; sights 15.0–16.3k → 13.0–14.1k); output lower for services,
  inside the spread for sights. No schema read, no web call, no refused save
  in either arm.
- *New after F*: `worker_silent_about_finding_nothing` in 1 of 3 of each
  case — an empty result saying why only in `task` («nothing to research»),
  with `uncertainties` empty. The rewrite cut the empty-result guidance to
  one paragraph (the review row on *nothing to research*); an empty brief is
  a trial input only, since a topic with no candidates gets no worker
  (D-70). Not changed; it bears on whether the empty cases stay (the review
  row).
- *A refused read*: one `sights-empty` worker tried to read
  `workers/inbox` before writing; the path hook refused it, and the write
  that followed held.
- *The handover on Sonnet* costs about $0.017 a trial (Opus: $0.034–0.043):
  an empty trial is $0.020, the worker's share 12%. One *before* trial cost
  $0.041, its handover alone $0.038.
- The *after* arm's sets are the empty cases' baselines (owner,
  2026-12-07), replacing 0.33.1's.

**Sets 2 and 3, run 2026-12-07** (the owner's go; 12 trials, $0.68). As set
1's arms. Medians (min–max where it matters), before → after:

| | `sights-constant` | `services-constant` |
| --- | --- | --- |
| Output | 36.3k → 25.7k (23.2–40.7k) | 9.4k → 6.0k |
| Writing turn | 23.1k → 13.3k | 6.0k → 3.6k |
| Peak context | 72.0k → 57.2k | 26.2k → 21.8k |
| Retrievals | 12 → 12 | 2 → 3 (2–5) |
| Candidates returned | 4 → 1 (1, 1, 4) | 2 → 0 |
| Sources written | 4 → 1 | 0 → 0 |
| Worker s | 183 → 201 | 50 → 44 |
| Trial $ | 0.169 → 0.174 | 0.050 → 0.059 |
| Labels | S-7 0 → 1 of 3; S-12 3 → 1 of 3; S-13 0 of 3 → 1 of 2; S-14 3 of 3 | S-11 2 → 0 of 3; S-14 3 of 3 |
| Save codes | `worker_not_breadth_first` both; after F also `worker_claim_never_reached`, `worker_name_from_discovery`, `worker_citation_resolved_from_the_run` | before `worker_candidate_without_source`; after `worker_found_nothing` |

- *The writing turn halved and the output fell by a third*: task 17's
  aim, outside the *before* arm's spread in the median for both cases. No
  refused save, no schema read after F (1 of 3 before), no prefetched page
  fetched again, no `confirmed` saved as a `lead`.
- *The fortress's hours, the slice's outcome*: 1 of 3 after F confirmed on
  forty.pl's hours page (trial 2, via its visiting rules and the hours
  page); 0 of 3 before. In the other two the worker reached forty.pl and kept
  the hours a `lead`, the hours page linked and not fetched before the quota
  ran out.
- *Fewer candidates returned*: F's `order` puts all ten candidates in round
  one, where 3217b10's `first_round` held three (those with no prefetched
  `identity`). Ten of twelve retrievals went to round one; most were searches
  that read no page, which the contract records as `failed_research`, and a
  candidate with no source is left out. What the searches said lands in
  `uncertainties` (Krzyżowa's booking among them, which S-12, reading the
  candidate, misses). In services, `identity` `not_found` ends a candidate's
  turns (rule: a premise that fails), so neither candidate is returned and
  S-11 has no candidate text to read; before F both were returned with no
  source (`worker_candidate_without_source`).
- *Every prefetched page in the trial states is a stand-in.* The recordings
  keep no page: each Wikipedia entry's `extract` reads «An authored stand-in:
  the summary is not kept.», and each website's `text` file the same; route
  2's Dino homepage too (53 of route 1's 54 prefetch recordings). Both arms
  read the same stand-ins, so sets 1–3 compare fairly, but a brief that
  drops `identity` as answered by a prefetch gives the worker nothing to read
  for it, unlike a live run. T3–T5 rest on Dino's homepage text and T4's
  Wikipedia arm and T6 on the extracts: as built, sets 4–8 would measure
  stand-ins. Not run.

**Where this stands** (2026-12-07, to pick up from). Run: worker sets 1–3
(the rewrite and F against 3217b10) and the smoke run on F; not run: sets
4–8 and the driven run. Found: F halves the worker's writing turn and cuts
its fixed load; the fortress's hours confirmed in 1 of 3 trials (0 before)
and in the smoke run; the smoke run closed with every label met. Open, each
below in full with its options:

| # | Item | Recommended | Blocks |
| --- | --- | --- | --- |
| 1 | Trial states hold stand-in pages, not the prefetched ones | built 2026-12-07: recorded runs' pages in place of the stand-ins (`page_runs`, `--pages-from`); T3–T4 recut on `sights-constant` and the new `sights-url-only`; T5 dropped (§ *T3–T5 on F*) | sets 4–8 |
| 2 | F's `order` returns few candidates: searches that open no page are no source | (c) unchanged (owner, 2026-12-07); on real pages 2–7 returned, 1–4 on stand-ins; (a) moved to docs/plan/future.md | — |
| 3 | The constant cases' baselines | written 2026-12-07 (owner): `sights-constant` set 4, `services-constant` a set on recorded pages | — |
| 4 | `retrieved_at` invented by the worker | built 2026-12-07, 0.48.0: (c) breadth from the counts, S-14 dropped; (d) the date written, the save's time given; (b) dropped | — |
| 5 | The planner's peak context 195k → 245k | read (done): mostly item 6, research +19 KB | — |
| 6 | The planner stopped filtering responses; what its filters kept | (c) built 2026-12-07; (a) run 2026-12-07: no filtering on 2.1.334 either, so not the harness; (b) moved to slice 9c | — |
| 7 | A chain shop (Dino, Żabka) researched for what the brief already holds | moved to docs/plan/future.md, V2 (owner, 2026-12-07) | — |
| 8 | A candidate with nothing to search it by but its name | built 2026-12-07, 0.48.0: address and contact as leads (`Place.contact`, kept out of the ranking and `query-places`), `near` the nearest settlement | — |
| 9 | A website prefetched with no text (a Facebook page built by JavaScript): the worker is barred from fetching it | built 2026-12-07, 0.49.0: (a), left out of `prefetched`, the worker fetches it; its description kept as the lead `website_description` | — |

**Open after sets 1–3** (put to the owner 2026-12-07, kept for the owner's
return; nothing decided):

1. **Real pages for the trial states.** *Problem*: the committed recordings
   keep no prefetched page (above), so a trial's brief marks `identity`
   answered by a page the worker cannot read, and no test of the prefetch's
   format or value is valid. *Example*: `sights-constant` after F, trial 3's
   uncertainties: «Prefetched Wikipedia summaries are not kept in the run
   (text null, marked as stand-ins)»; `services-route-2`'s Dino homepage is
   a stand-in, so T3–T5's premise (a brief with readable website text) does
   not hold. *Options*:
   (a) a local, untracked page store from the recorded runs (each run's
   `workers/prefetch/` pages, keyed by URL), read by `trial_state` when
   present and the stand-in used otherwise — as the smoke run's offline
   briefs under `runs/.evidence/`; adds a case where the state reads outside
   the fixtures (testing § 7 says nothing is read from `runs/`), keeps the
   trial offline and the pages as on the run's date; the repository stays
   free of third-party pages;
   (b) the prefetch run live when the state is built; adds the network and
   the web's drift to the state, the two arms of a set then needing one
   fetch shared between them;
   (c) sets 4–8 moved to docs/plan/future.md with this evidence; removes the
   prefetch's measure from 9b's close.
   *Recommended*: (a), since without real pages no prefetch test is valid,
   and it costs no live call. *Effort*: a small runner change and a copy
   step.
   *Built 2026-12-07* (owner's go, option (a), with no copy step): the runner
   reads the pages where the runs keep them. `replay_scenario.recorded_pages`
   maps each prefetch document's fetched URL to its raw file;
   `with_pages` swaps the body into the stand-in of the same key, the
   attempts, times and statuses kept, so the replay makes the same requests
   (both cases' replays hold at every step with the pages in).
   `worker_trial.page_runs` reads the scenario's own run first, then every
   run in the source checkout's `runs/` and in `--pages-from` folders,
   newest first by the run's stamp; `--stand-ins` keeps the old state; the
   trial's `pages` version counts real pages and stand-ins left, and is
   compared. Testing § 7 says so. Coverage, with the smoke runs added
   (`--pages-from ~/gpx-trial-smoke/results/runs`): route 1's state 35
   real and 15 stand-ins (the rest geosearch and Wikidata answers, already
   authored from their records, and two pages no run fetched), every page
   in `sights-constant`'s brief real (the fortress's, Kościół Pokoju's
   summary and its website text among them); from the checkout's runs
   alone 18 real, Kościół Pokoju's two stand-ins. Route 2's 13 real of 34.
   *Found while building, bearing on T3–T5*: on F, `services-route-2`'s
   brief carries no prefetched page at all, since the store holds Dino's
   facts and the chain's homepage is left unfetched (D-80, D-101; a test
   holds it), and `services-constant`'s only one is Przystań. Tu's Facebook
   page, which has no text (item 9). So T3's and T5's premise, a services
   brief with the Dino homepage's text, does not hold on F, and T4's
   websites arm has no services case with a readable page: the sets need a
   case cut where a website's text reaches the brief (a sights one:
   Kościół Pokoju's, 20 KB, or Fort Ostróg's), or T5 compared at the
   brief's level (store facts with and without), before they run. Recut
   the same day: § *T3–T5 on F*, above.
2. **Fewer candidates returned under F's `order`.** *Problem*: with the
   quota spread over every candidate's first claim, most turns are searches
   that open no page, recorded as `failed_research`; a candidate with no
   source is left out, so a result returns one candidate of ten. *Example*:
   `sights-constant` after F returned 1, 1 and 4 candidates (before F: 3–4,
   the quota on three `first_round` candidates); Krzyżowa's booking reached
   only `uncertainties`. *Options*:
   (a) a search result that states the claim counts as a source (tier and
   bar as any page; `identity` from a summary would meet its bar, `hours`
   would stay a `lead`); adds a source kind with no page read;
   (b) round one narrowed again to what no page answers, as 3217b10's
   `first_round` was; removes the rider-first breadth F designed;
   (c) unchanged, the uncertainties carrying what searches said; the merge
   and the planner read fewer candidates.
   *Recommended*: decide at the close (item 3 of § *The close*: a rule
   change goes to the next slice or future.md with its evidence), after
   decision 1, since stand-ins also leave `identity` unread.
   *On real pages* (sets 4 and 5, after item 1): a prefetched page cited by
   its `source_id` counts as a source the same as one fetched, so a
   candidate with no retrieval of its own is returned on it. The sets
   returned 7, 3 and 4 candidates (set 4), 7, 2 and 5 (set 5), 4, 3 and 4
   (set 5 again), against 1, 1 and 4 on stand-ins, with 1 to 9 prefetched
   sources carried a trial. Most of the problem was the stand-ins; what is
   left is a search whose snippet states a claim, still no source (a).
   *Decided 2026-12-07* (owner: «go item 2 (c)»): (c), unchanged; (a) moved
   to docs/plan/future.md, § *A search result as a source*, with this
   evidence.
3. **The constant cases' baselines.** *Problem*: the after-F sets of
   `sights-constant` and `services-constant` were measured on stand-in
   pages. *Options*: write them now as the post-F baselines; or hold them
   until 1 and 2 are settled. *Recommended*: hold.
   *Written 2026-12-07 for `sights-constant`* (owner: «ok», after sets 4
   and 5): set 4, the full text on recorded pages
   (`worker-sights-constant-20261207T130327Z.json`), is its baseline, with
   `--set … --write-baseline`; no new trials. `services-constant` keeps its
   earlier baseline: no set on recorded pages has been run for it.
   *Written 2026-12-07 for `services-constant`* (owner: «run item 3 set»):
   three trials on recorded pages, 0.49.0, Claude Code 2.1.335, $0.22
   (`worker-services-constant-20261207T142058Z.json`), written as its
   baseline in place of 0.41.0's. Against that: retrievals 3 → 5, sources
   written 0 → 1 median, candidates 1 → 1, output 8.3k → 6.8k, S-11 2/3 →
   1/3. *S-11 read*: the brief carries no `trading_day` (a Saturday, a
   restaurant and a café, no shop), so naming the weekday is incidental;
   trial 1 wrote «Saturday 2026-11-28», trials 2 and 3 the date alone. The
   label measures the trading day only where the brief carries one.
   *Item 9 on this case*: Przystań. Tu's Facebook page, now out of
   `prefetched`, was fetched by the worker in every trial, and WebFetch read
   its title alone («the page body did not render»): `identity` a `lead`
   twice, the candidate left out once. So WebFetch reads a Facebook page no
   better than the prefetch did: item 9 traded the meta description (with
   the address) for the page's title, at one retrieval.
4. **`retrieved_at` is invented by the worker** (added after the smoke run
   on F, as is 5). *Problem*: the contract
   tells the worker to set `retrieved_at` "as you fetch it", and the worker
   has no clock, so the times are made up; the turn order is read from
   them by `worker_not_breadth_first` (where the counts do not settle it)
   and by the trials' S-14. *Example*: the smoke run's sights result dates
   forty.pl's hours page 09:50 and Kościół Pokoju's page 09:35, after the run
   ended at 09:15; services dates Dino's homepage 09:12:00. *Options*:
   (a) the tool stamps each source from the session's own record of the
   fetch (the hooks or the transcript), the worker's field dropped; adds a
   dependency of the intake on the harness, which the code boundaries
   forbid for `src/` (it could live in the coordinator's step instead);
   (b) the worker writes sources in the order fetched and the tool reads
   order from the list, `retrieved_at` kept as an optional note; removes the
   clock, keeps one more rule for the worker;
   (c) the order no longer checked: `worker_not_breadth_first` from the
   counts only, S-14 dropped; removes a check that reads invented data;
   (d) the owner's (2026-12-07): «retrieved at could be just date, or
   intake can overwrite it (when only date is provided without time) to more
   specific timestamp that will be good enough». The worker writes the date
   only, which it can know (the session states it; the brief's `created_at`
   carries it), and the intake, where a value has no time, stamps its own
   clock's, the save time, a bound the fetch cannot be later than. What
   reads the field supports it: D-29's bar needs `retrieved_at` set
   (`Source.verifies`), and the report prints its date only
   (`report.py`, «retrieved YYYY-MM-DD»); only the order checks read the
   time. In building: `retrieved_at` is a `datetime`, and pydantic 2.14
   takes a bare date as midnight (checked 2026-12-07: `"2026-12-07"` →
   `2026-12-07 00:00:00`), which a stated 00:00 cannot be told from, so
   the intake reads the raw value before the model; and a date the worker
   gets wrong too, which the intake
   could hold to the brief's date and the save's. It removes the invented
   time but gives no fetch order: every source of one save carries one
   stamp, so it goes with (c), or (b) where order is still wanted.
   *Recommended*: (c) now, since a check on made-up times reports nothing,
   with (d) as the field's fix (owner's proposal), and (b) weighed with item
   2. *Effort*: small for (c) and (d).
   *Built 2026-12-07* (owner's go, (c) and (d)), 0.48.0. (c):
   `worker_not_breadth_first` reads the counts only (`worker_review`); its
   timed-order branch, test and the specification's words on it went, and
   S-14 with its judge left the three constant cases. (d): the contract
   asks for the date (research-worker.md; the schema's field description;
   the example result's `"2026-06-01"`), and `save-worker-result` gives a
   source dated without a time the save's time (`worker_intake._stamp`),
   silently where the date is the brief's day, the save's or one between,
   as the repair `worker_retrieved_at_outside_the_run` otherwise; a written
   time is kept (D-96 amended). The intake reads the raw value, since the
   model takes a bare date as midnight.
   *(b) dropped* (owner, 2026-12-07). A source list holds only pages
   opened, not the searches F's turns mostly are, so its order is not the
   worker's turns unless item 2 makes a search result a source; and with
   the quota spent, the counts already show a candidate left at zero
   (`worker_not_breadth_first`, `worker_rider_candidate_unresearched`).
   Where the turn order is wanted, a trial can read it from its trace,
   which holds every `WebSearch` and `WebFetch` in order from the
   transcript: offline, no worker rule (not built).
5. **The planner's peak context grew.** *Problem*: the smoke run on F
   peaked at 245k against 195k on 0.41.0, in fewer turns (76 against 99),
   and the workers wrote 64.3k against 43.0k; one run each, not read
   further. *Example*: the two runs' records,
   `smoke-route-1-baseline-20261207T090058Z-run-1.json` and
   `-20261203T083007Z-run-1.json` in `~/gpx-trial-smoke/results`.
   *Options*: read the run's transcript for what entered the context (a
   response, a document read whole, the workers' reports) before deciding
   anything; or wait for the driven run to show whether it holds.
   *Recommended*: read the transcript first, offline
   (`scripts/measure/transcript_stats.py`), since a 26% rise in one step
   is a cost on every later turn.
   *Read 2026-12-07* (`transcript_stats.py` on both sessions, the owner's
   reading being «prefetch is much larger and there is more context for
   research candidates»): tool results in the planner's context 189.8 KB
   → 314.6 KB (≈48.6k → 80.5k tokens) over 106 → 124 calls. The research
   step's share grew about 19 KB (`query-research` 10.0 KB, new;
   `save-worker-result` 1.5 → 8.9; `save-research-plan` 1.3 → 5.3;
   `merge-research` 7.4 → 4.7); the prefetch's own response stayed small in
   the planner's context (0.6 → 1.7 KB; 12.7 → 21.4 KB as written). The
   rest is spread: `schema` 10.0 → 28.5 KB, runtime documents 43.6 → 57.7,
   `validate-plan` 2.7 → 14.8, `query-places` 11.9 → 20.7, `settle-stop`
   5.5 → 13.5, `propose-stages` 12.9 → 20.4, other 10.8 → 20.4, run files
   18.1 → 25.1. On 0.41.0 the planner piped most responses (`(piped)` in
   the classes) and read them cut; on F it piped none. For the workers the
   reading holds: the sights brief carried 11 prefetched pages against 3
   (live extracts and a website's text), the brief 7.3 → 9.4 KB, and the
   sights worker's window 133 → 302 s. Whether the unpiped responses are
   the planner's choice that run or something F's text changed: item 6.
6. **The planner stopped filtering responses** (read 2026-12-07; the owner:
   «it's also another trigger for tools creation or fine tuning»).
   *Problem*: every earlier smoke run piped most commands, many through an
   inline Python filter printing a few fields; the run on F piped none and
   read every response whole, which is most of item 5's growth.
   *Evidence*, `gpx-to-trip` commands per run (piped / through a Python
   filter):

   | Run | Planner, Claude Code | Commands | Piped | Python-filtered |
   | --- | --- | --- | --- | --- |
   | 11-27 ×2 baseline, 11-27 ×2 lake-edit | Opus, 2.1.331 | 33–56 | 22–43 | 15–35 |
   | 11-28 baseline | Opus, 2.1.331 | 51 | 39 | 1 |
   | 11-30 baseline | Opus, 2.1.331 | 54 | 44 | 22 |
   | 11-30 baseline | Sonnet high, 2.1.332 | 64 | 60 | 37 |
   | 12-03 baseline (0.41.0) | Sonnet high, 2.1.334 | 63 | 58 | 28 |
   | 12-07 baseline (F, 0.47.0) | Sonnet high, 2.1.335 | 77 | 0 | 0 |

   Every response in every run opens with uv's `VIRTUAL_ENV=… does not
   match` warning (the trial environment's, not the tool's); the earlier
   planners dropped it with `tail -n +2` before parsing, the F planner read
   through it. The skill and procedure diff 7e6a49e..748b51a holds no line
   on piping or reading responses; Claude Code moved 2.1.334 → 2.1.335 (the
   first call's harness context 24,663 → 24,751 tokens; its changelog names
   nothing on Bash output). The cause is not settled: the skill's F text,
   the harness, or one run.
   *What the filters asked for* (all earlier runs, by command; the field
   names the filters read): `schema` 40 (`properties`, `description`,
   `required`, `enum` — a field's shape, not the whole schema);
   `query-places` 24 (`name`, `tags`, `osm_type`/`osm_id`, `at_km`,
   `offset_m`, `detour_min`, `category`); `save-request` and
   `save-worker-result` 17 each (`status`, `issues` `code`/`severity`,
   `message`); `query-ranking` 15 (`name`, `rank`, `at_km`, `ref`,
   `first_line`, `worker`); `resolve-stops` 13 (`outcome`, `candidates`,
   `resolution`); `select-variant` 11; `append-note` 10; `save-research-plan`
   and `save-plan` 8 each; others fewer. Read as tool input: a save is read
   for its status and issues alone, `schema` for one field, `query-places`
   for a table of a few fields per place.
   *Options*: (a) settle the cause first — the smoke run once more on F
   with Claude Code 2.1.334 (still installed,
   `~/.local/share/claude/versions/2.1.334`, as the runner's `cli_path`),
   about $3; (b) act on the filters whatever the cause: responses that
   lead with what the filters kept (a save's status and issues; `schema`
   for one field, which `--example` partly is; `query-places` as a compact
   table), each a change to a command's response
   (docs/development/tools.md); (c) the uv warning removed from the trial
   environment (`VIRTUAL_ENV` unset in the smoke and trial runners), a
   testing fix for slice 10a whatever else is chosen.
   *Recommended*: (c) as a fix; (a) before (b), since (b) is several
   response changes, and whether F's planner would filter again under
   2.1.334 decides whether the filters still describe what it wants.
   *Built 2026-12-07* (owner's go, (c)): the smoke run's and the planner
   trial's sessions set `VIRTUAL_ENV` empty (the SDK puts `options.env`
   over the inherited environment); uv prints no warning with it empty,
   unset or the project's own, and does with the runner's
   (checked by hand); a test holds both runners to it. The worker trial
   runs no Bash. (a) and (b) stay open.
   *Decided 2026-12-07* (owner: «a before slice is closed then b either drop
   or move to another slice»): (a) runs before the close, on the owner's go
   for the run; its outcome decides (b), dropped if F's planner filters
   again under 2.1.334, else moved to a later slice with the evidence.
   *(a) run 2026-12-07* (the owner's go, «run … item 6 (a)»): the smoke
   worktree as it ran F that morning (0.47.0, commit 748b51a with the same
   copied files, the `VIRTUAL_ENV` warning still printed), `route-1-baseline`,
   one run, with Claude Code 2.1.334 put first on `PATH` (the runner takes
   `shutil.which("claude")`); every version the set records the same as the
   morning's but `claude_code`. Set
   `~/gpx-trial-smoke/results/smoke-route-1-baseline-20261207T141744Z.json`.
   `gpx-to-trip` commands, piped and Python-filtered (the table's count,
   which gives 63 / 58 / 29 on 12-03's run):

   | Run | Claude Code | Commands | Piped | Python-filtered | Peak context |
   | --- | --- | --- | --- | --- | --- |
   | 12-07 morning (F, 0.47.0) | 2.1.335 | 77 | 0 | 0 | 245k |
   | 12-07 afternoon (F, 0.47.0) | 2.1.334 | 74 | 0 | 0 | 275k |

   The run closed with every label met and every property passing or
   skipped, 865 s, 67k output tokens. *Read*: the harness is not the cause;
   both F runs read every response whole, under either version, so what
   changed is F (its skill and procedure text, or what its responses
   hold), not Claude Code. Two runs, not a measure of how often. By the
   owner's rule, (b) moves: slice 9c, § *From slice 9b (2026-12-07)*, with
   this evidence and the filters' fields above.
7. **A chain shop researched for what the brief already holds**: moved to
   docs/plan/future.md, V2, § *Services research for small shops* (owner,
   2026-12-07: «item #7 is going to fail now move to future V2»), with its
   example, options and recommendation as filed here.
8. **A candidate with nothing to search it by but its name** (owner
   2026-12-07, on the smoke run's services brief: «some research items need
   better starting point; at_km doesn't provide any hint for researcher,
   could get settlement it belongs to or address; name is not unique id»).
   *Problem*: a brief candidate carries `name`, `at_km` and its tags split
   into `starting_points` (`website`, `wikipedia`, `wikidata`) and `leads`
   (the rest of what `survey.KEPT_TAGS` keeps). `at_km` means nothing on the
   web, and the kept tags drop every `addr:*`, `phone` and `contact:*` the
   Overpass answer holds, so a candidate with no website is searched by its
   name and a town the worker guesses. *Example*: the smoke run on F, the
   services brief (`workers/brief-research-services-v1.json`), quota 5:

   | Candidate | In OSM, dropped before the brief | Nearest settlement node (along-route distance) | The worker's search, and what came of it |
   | --- | --- | --- | --- |
   | Café Przełęcz `way/183553497`, km 17.2 | nothing beyond `amenity=cafe` | Nowa Wieś Kłodzka, 2.7 km | «Café Przełęcz kawiarnia», no place named: nothing found |
   | Sklep «Dorota» `node/1389690511`, km 22.8 | nothing | Srebrna Góra, 0.1 km | «Sklep Dorota Bielawa Dzierżoniów sklep spożywczy»: the wrong towns, nothing found |
   | Cukrem i solą `way/1123446311`, km 40.3 | nothing | Bielawa, 2.4 km | «"Cukrem i solą" Bielawa»: a namesake food truck in Iława, rightly set aside |
   | Przystań. Tu `node/7651466474`, km 39.9 | `phone=+48 600 773 290` | Bielawa, 2.1 km | address from the prefetched Facebook extract; the worker's note names «by phone» as the contact that would close `hours`, without the number |
   | Dino `way/488569479`, km 44.1 | `addr:street=Ogrodowa`, `addr:housenumber=52`, `addr:city=Pieszyce`, `addr:postcode=58-250` | Pieszyce, 0.6 km | the chain's homepage; uncertainty: «no store address found on the chain's site», `identity` `not_found` |

   Three of five got nothing, one search on wrong towns; the Dino's store
   could not be tied to the chain's page though OSM held its address. Every
   figure in the third column comes from the run's own discovery
   (`settlement` is in the first pass, D-84), with no new query.
   *Options*:
   (a) keep `addr:*`, `phone` and `contact:*` in `KEPT_TAGS`: in the
   Overpass answer already, so no query or cache change; they reach the
   brief as leads (a phone is a lead to quote, not a page to open, so not a
   starting point). Covers only what mappers tagged: here one address and
   one phone of five;
   (b) the nearest of the run's settlement nodes as one more lead: its
   name and its distance (and, if wanted, the next larger town), as a
   search term, not membership. No new brief field (owner 2026-12-07: «no
   need for new fields in brief, it could be another lead or starting
   point»): `leads` and `starting_points` are already maps, so it is one
   more key. A lead, not a starting point, since a starting point is a
   page the worker opens and a settlement's name is a term it searches;
   its key must not be an OSM tag's, so it never reads as mapped data
   (`near`, say). The same for (d)'s coordinates. Covers every candidate on a
   route whose settlements were found. Not D-83's rejected `addr:city`
   membership or the 1.5 km stop label (`settlements.label_point`): a café
   2.7 km from Nowa Wieś Kłodzka is not in it but is searched by it, so the
   distance is stated and there is no radius;
   (c) reverse geocoding (Nominatim) in the prefetch: an address for every
   candidate, but a new outside service with a 1-per-second limit, its own
   failures and cache, and the post town on rural addresses
   (docs/plan/future.md § *A settlement*);
   (d) `lat`/`lon` as leads: unambiguous, and lets a worker match a
   result's map pin, but no search engine takes coordinates as a query;
   cheap beside (a) or (b), little alone;
   (e) unchanged: the worker guesses a town from the route or the topic.
   *Recommended*: (a) and (b) together, both offline and from data the run
   already holds; (d) with them if cheap; (c) only if a run shows candidates
   (a) and (b) leave without a usable term. Measured by a services trial
   state with Sklep «Dorota» and Café Przełęcz (`services-route-2` dropped
   with T5, 2026-12-07), the
   label a found-by-name count, on item 1's real pages.
   *Bears on*: item 7 (b): with the store's address, a branded shop's
   identity could be matched to the chain's store locator, or settled from
   OSM with the address quoted; and the worker documents' search guidance,
   which would name the settlement lead as a search term.
   *Built 2026-12-07* (owner's go, (a) and (b)), 0.48.0, D-79 amended. (a)
   went into a field of its own, not `KEPT_TAGS`: the ranking copies a
   place's tags and `query-places` prints them, so 163 of the smoke run's
   1,442 places carrying 17.7 KB of address and contact would have reached
   the planner's context (item 6). `Place.contact` holds `addr:*`,
   `contact:*` (one level: `addr:city:simc`, a register code, left out),
   `phone` and `email`, written only where present; `query-places` leaves
   it out; the brief puts it in `leads`. (b): `leads.near`, the nearest
   named settlement node in a straight line, with its `place` kind and
   distance (`settlements.nearest`), from the run's own pass. Route 2's
   services brief now: Dino «Trzebnicka 14, Zawonia», `near` «Zawonia
   (village), 0.0 km»; a Dino at `addr:place` Ujeździec Wielki is `near`
   «Ujeździec Mały (village), 1.6 km», so the address is the better term
   where one is mapped. research-worker.md names both as search terms and
   a phone or email as the contact that closes a lead. (d), coordinates,
   not built and skipped (owner, 2026-12-07: «not now, skip it»).
9. **A website prefetched with no text: a page built by JavaScript**
   (owner 2026-12-07, asked why some prefetched entries carry an `extract`
   and others a `.md` file). *How the forms differ*, by kind
   (`prefetch.py`, `read_response` and `page_text`): `wikipedia` fetches the
   summary API's JSON, so the entry holds the article's opening as `extract`
   (cut at 600 characters) and no text file, the summary being text already;
   `website` fetches the HTML, so `extract` is the page's meta description
   (empty when the page has none) and `text` a `.md` file of the visible
   text with links kept, cut at 20,000 characters, too large to inline.
   *Problem*: a page whose HTML holds no visible text yields no text file,
   so the entry is a meta description only. *Example*: the smoke run on F,
   Przystań. Tu `node/7651466474`, `website` its Facebook page: 549 KB of
   HTML saved, `page_text` on it returns an empty string, `extract` 117
   characters («… 58-260 Bielawa ul. Wysoka 1», follower counts, no hours).
   The worker: «the prefetch held no text file. The extract shows no opening
   hours»; `hours` `not_found`, and «the quota did not allow a second read
   of that URL», since D-80 tells it not to fetch a prefetched URL again.
   The same run's other two websites read: Fort Ostróg 3.5 KB of text,
   Kościół Pokoju 20 KB (cut, its meta description empty). Facebook is often
   a small Polish venue's only `website` tag, so this recurs in services.
   *Ties to question 1 and T4* (owner: the scheduled tests were to decide
   whether a URL alone is better than prefetched raw or Markdown text,
   since earlier measurement suggested the worker's WebFetch is efficient):
   task 12 measured WebFetch handing the worker a smaller model's answer of
   0.2–2.2 KB, about 1 KB typical, against a prefetched text file read
   whole at 6–19 KB (§ *What the recorded runs show*); which is cheaper per
   claim settled is unmeasured, and T4's websites arm (none against full
   text) is that test. A page with no text is the case where the prefetch
   adds least and the D-80 rule costs most: it bars the fetch that could
   read it. Whether WebFetch reads a Facebook page any better is itself
   unknown.
   *Options*:
   (a) a prefetched website with no text is not prefetched for the brief:
   its URL stays a starting point, no `prefetched` entry, so the worker may
   fetch it; the meta description is lost or kept as a lead;
   (b) keep the entry but lift D-80's «do not fetch again» where `text` is
   null, the extract marked as a page's description, not its content;
   (c) known JavaScript-built hosts (facebook.com, instagram.com) skipped
   by the prefetch by host: a list to maintain, and the address in the
   description lost;
   (d) the whole website path decided by T4: if a URL alone wins, every
   website leaves the prefetch and this case with it;
   (e) unchanged.
   *Recommended*: decide with T4 (d), which needs item 1's real pages; if
   websites stay prefetched, (a) or (b) for the empty-text case, (a) the
   simpler since it adds no exception to D-80. A trial label for it: the
   `prefetched_fetched` row already counts a WebFetch of a prefetched URL.
   *Bears on*: item 1, T4, item 8 (the description's address is the same
   kind of search term).
   *Built 2026-12-07* (owner: «ok», after sets 4 and 5 kept the text),
   0.49.0: (a). `brief.py` leaves a `website` entry with no `text` out of a
   candidate's `prefetched`; its URL stays among the `starting_points`, so
   D-80's bar does not reach it and the worker's own WebFetch reads it.
   Whether WebFetch reads a Facebook page better is still unmeasured.
   Specification D-80's paragraph and
   `test_a_website_with_no_text_is_left_to_the_workers_own_fetch`.
   *Its description kept as a lead, 2026-12-07* (owner: «keep the meta
   description as a lead for no-text websites», then «ok, add it no need to
   bump version»), after the `services-constant` set (item 3) showed
   WebFetch reading Przystań. Tu's Facebook page as its title alone, 3 of 3,
   where the left-out entry's description held its address («58-260 Bielawa
   ul. Wysoka 1») and the place maps none. `brief._described` puts the
   entry's `extract` among the candidate's leads as `website_description`,
   a key no OSM tag has, as `near`; none where the page has no description.
   research-worker.md's `leads` bullet names it a search term; specification
   D-80's paragraph and the same test. Still 0.49.0 (owner).
   *Measured 2026-12-07* (owner: «run services-constant set»): three
   trials against item 3's new baseline, only `instructions` and `brief`
   differing, $0.23
   (`worker-services-constant-20261207T145640Z.json`, not written as the
   baseline). The description reached every brief. Every worker searched
   by the address («"Przystań. Tu" Bielawa ul. Wysoka 1»), none before; the
   search found the address shared by a lakeside campsite (Camping Sudety,
   Sudecka Plaza) and the name only in Wrocław, so `identity` stayed a
   `lead` from the page's title (twice; once the candidate left out) and
   `hours` `not_found`, as before. Each still fetched the Facebook page and
   read its title alone. Cost, retrievals (4–5) and candidates (0–1) as the
   baseline's; S-11 0/3, incidental as before (no `trading_day`). One
   off-brief word, «Kraszewskiego», a street searched for Łukowa that no
   brief field holds; its first appearance in the transcript is the
   worker's own query, so it came from no page read (a guessed address,
   a search term only, written nowhere in the result). *Read*: the worker uses the lead as meant, a search
   term, and it bought a clue (the campsite), not a settled claim; the
   retrieval spent fetching the page stays spent.
   *Then* (owner: «add the docs sentence about not refetching
   description-only pages»): research-worker.md's `leads` bullet says the
   run already fetched such a page, that fetched again it gives its title,
   and to spend the turn on a search instead. Evidence: 6 of 6 fetches
   today read the title alone. Advice, not a bar: the URL stays a starting
   point, and no check counts the fetch. Unmeasured.

**Sets 4 and 5, run 2026-12-07** (the owner's go: «run set 4 then 5 to
unblock progress»; 6 trials, $0.97). 0.48.0 in
`~/gpx-trial-workers/repo` (this change's files copied in, `dirty`),
`--pages-from ~/gpx-trial-smoke/results/runs`, workers on Haiku, the
handover on Sonnet at high; sets
`results/worker-sights-constant-20261207T130327Z.json` and
`worker-sights-url-only-20261207T131456Z.json`. The arms differ by one
page, Kościół Pokoju's homepage (20.6 KB of text: no hours, a link to
`/zwiedzanie/`). Medians, full text → URL only:

| Measure | Set 4, full text | Set 5, URL only |
| --- | --- | --- |
| S-15, Kościół Pokoju's `access` confirmed on its site | 3 of 3 | 0 of 3 |
| S-7, the fortress's `hours` on forty.pl | 2 of 3 | 3 of 3 |
| Trial $ (worker $) | 0.166 (0.142) | 0.153 (0.133) |
| Peak context | 79.0k | 69.1k |
| Output tokens | 35.5k | 36.9k |
| Writing turn | 21.5k | 23.4k |
| Retrievals spent | 12 | 12 |
| Candidates returned | 4 | 5 |
| Worker s | 202 | 231 |

*On Kościół Pokoju itself*, from the transcripts and the saved results:
with the text, each worker read the file once (no retrieval), followed its
link with one `WebFetch` of `/zwiedzanie/` (a 1.8–2.0 KB answer) and
confirmed `access`, `hours` and `visit_minutes` there, the November row
(Mon–Sat 09:00–16:30, so the ride date's Saturday), the donation ticket
(18 zł) and wheelchair access: 3 of 3. With the URL only, each spent one
`WebFetch` on the homepage (a 0.9–1.5 KB answer from WebFetch's model),
which named a booking widget and a «Zwiedzanie» section but not its
address, and no worker followed it: `access` a `lead` twice, the
candidate left out once (in `failed_research`: «states no visiting
hours»), `hours` never. The same one retrieval each way; the text cost
about 10k tokens of context and about $0.013 a trial, 8%.

*Read*: on this page the prefetched text wins, and why is specific: the
text keeps the page's links, WebFetch's answer drops them, so the worker
could go one page deeper only with the text. S-7's 2 → 3 is the fortress,
not this page, and within three trials' spread. One page and three trials
a side: a strong signal on the one thing measured, not a measure of
websites in general (a page whose own text holds the answer would favour
WebFetch's cheaper answer). It answers question 1 for websites as built:
prefetched text, kept whole (T1), and it bears on item 9 (a page with no
text has no links either) and on the worker documents (a WebFetch prompt
asking for the page's links to its visiting or hours pages would be the
URL arm's remedy; built and rerun below).

**Set 5 again, with the links asked for, run 2026-12-07** (the owner:
«apply the draft and rerun set 5»). research-worker.md § *Spending the
quota* gained the paragraph «A fetched page comes back as an answer to what
you asked»: on an operator's page, ask for the open claims and the links to
its visiting, opening-hours, ticket or contact pages. Same case
(`sights-url-only`), same pages (`--pages-from` the smoke runs), 0.49.0,
three trials, $0.45 (set
`worker-sights-url-only-20261207T135506Z.json`).

| Measure | Set 4, full text | Set 5, URL only | Set 5 again, links asked |
| --- | --- | --- | --- |
| S-15 | 3/3 | 0/3 | 0/3 |
| S-7 | 2/3 | 3/3 | 3/3 |
| `/zwiedzanie/` named in WebFetch's answer | (in the text) | 0/3 | 3/3 |
| `/zwiedzanie/` fetched | 3/3 | 0/3 | 0/3 |
| Cost per trial (median) | $0.166 | $0.153 | $0.151 |
| Peak context (median) | 79k | 69k | 68k |
| Retrievals spent | 12 | 12 | 12 |

*What changed*: every worker now asked for the links, and every answer
listed `https://kosciolpokoju.pl/zwiedzanie/`, with the visitor contact
(zwiedzanie@kosciolpokoju.pl, +48 603 331 578). *What did not*: no worker
fetched it. Kościół Pokoju's homepage was its first-round turn, ninth of
the order, and the quota of 12 ran out in round two on the turns before
its own: the fortress's hours page, Bardo's parish site, a search for
Ostroszowice. Each worker wrote the link as unread in its notes and the
claims as `not_researched` (`quota_spent`): `access` a `lead` twice, and
once `not_found`, though that worker had read the page and found the
contact.

*Read*: the documents' remedy works, and the gap is now the quota, not the
links. With the text, the homepage cost no retrieval, which left one for
`/zwiedzanie/`. With the URL, the homepage takes the turn that the text
would have left for the deeper page. For a candidate whose answer is one
link deep, the prefetched text buys one retrieval of depth. It costs about
11k tokens of peak context and $0.015 a trial. That keeps question 1's
answer, prefetched text for websites, and keeps the new paragraph for every
page the worker fetches itself: since item 9, that includes a website with
no text. Still three trials and one page a side.

**The smoke run on F, 2026-12-07** (the owner's go; `route-1-baseline`, one
run, 748b51a with this change's files copied in, planner Sonnet at high;
`~/gpx-trial-smoke/results/smoke-route-1-baseline-20261207T090058Z.json`).
Closed, reliable, in 742 s on 6 rider messages; every label met (Wilcza,
the fortress, the lake, speed 19, the 40-min meal, the shop breaks); every
property passed, `source_minutes_cite_a_finding` skipped; no complaint.
Against the 2026-12-03 run on 0.41.0 (891 s): planner output 66.4k (71.2k),
76 turns (99), cache read 11.7M (12.1M), peak context 245k (195k), workers'
output 64.3k (43.0k). Priced at the published rates, about $3.2 (planner
$2.8: cache read $1.17, write $0.98, output $0.66; workers about $0.3; the
rider model about $0.1); the record holds tokens, not dollars.

- *The slice's outcome is met here*: the fortress's `access`, `hours`
  (Apr–Jun, Sep–Oct 10:00–18:00, for the June ride) and `visit_forms`
  `confirmed` on forty.pl's hours page; Kościół Pokoju's `access` and
  `hours` confirmed on its own page. Live, the prefetch carried real
  Wikipedia extracts and Fort Ostróg's website text, unlike the trial
  states.
- *The sights worker*: 11 candidates, 9 of them `selected_by: rider`
  (the opening's historic places), quota 12, 19 turns in `order`; 5
  candidates returned, 2 sources of its own retrievals and 3 carried from
  the run, 10 failed searches. Saved with `worker_rider_candidate_unresearched`,
  `worker_candidate_below_floor` and `worker_not_breadth_first`: Przełęcz
  Wilcza and Fort Ostróg got no retrieval of their own, their claims
  answered from the run's records (a discovery source, the fort's
  prefetched page), which F stopped crediting toward the floor. The same
  pattern as sets 2 and 3: round one spread over every candidate, most
  turns a search that opened no page (*Open after sets 1–3*, item 2).
- *`retrieved_at` is invented*: the fortress's hours page is dated 09:50 and
  Kościół Pokoju's 09:35, after the run ended at 09:15; services' Dino page
  09:12:00. The worker has no clock, so S-14 and `worker_not_breadth_first`'s
  order rest on figures the worker makes up.
- *The intake's bar*: `worker_claim_below_bar` repaired three claims
  (Fort Ostróg's two, Przystań. Tu's one), each a `confirmed` saved as a
  `lead`.
- *Services*: 5 candidates, quota 5, spent 5; Dino's `hours` a `lead` from
  the chain's homepage (the store's chain standard), Przystań. Tu's
  `identity` a `lead`; Café Przełęcz, Cukrem i solą and Sklep «Dorota» not
  found by name.

State left for the return: both trial worktrees in place
(`~/gpx-trial-workers/repo` at 748b51a with this change's files copied in,
`~/gpx-trial-workers-before/repo` at 3217b10 with F's runner and worker
fixtures); the sets in each `results/`; the empty cases' baselines written.

Every row is live and needs the owner's go. Before the sets: the
runner's changes and the labels are committed or copied into both
worktrees, the *before* worktree with the new runner over 3217b10's
(its `scripts/` and `tests/fixtures/workers/` from F). S-14 reads `order`,
which 3217b10's brief lacks: it is not judged on the *before* arm.

**The smoke run needs no change for F** (checked 2026-12-07, offline).
`route-1-baseline` matches its stops through the register's names
(`place_ref`), so F's renamed stops move no label; no property or runner
reads `first_round`, `question` or `members`; `test_smoke_run.py` and
`test_rider_model.py` pass on F. Its last run (2026-12-03, 0.41.0) closed in
891 s of the 1460 s cap and 71k of 110k output, room for F's longer turn
list. Two limits it keeps: the sandbox refuses a prefetch of a place's own
website (testing § 13), so its briefs carry Wikipedia only and F's website
path (a prefetched page read, not fetched) is the driven run's to show; and
no smoke label reads research, so the slice's outcome, the fortress's hours
on the first round, is read in the run's merge by hand. The trial directory
`~/gpx-trial-smoke/repo` is at 7e6a49e (0.41.0) and is re-made at F.

**The driven run, 2026-12-07** (the owner driving, route 1,
`20261207T162340Z-single-day`, 0.49.0, planner Sonnet 5.5 at high, workers
Haiku 5.5 at medium; session `65b389bd`). A December ride (Tue 8 Dec),
start 09:00, 20 km/h, done by 16:40 for a 17:00 train; `historic` and
`viewpoint` as interests, artwork brought back. Closed and accepted on plan
v5: 11 stops, the day done 16:18 with the rider's 25 min buffer. 13 rider
messages, 8 request versions, 5 plan versions, 3 reports.

- *The owner's verdict*: «overall planning was ok, no major issues without
  recovery with useable plan at the end»; «nice feedback along the way»;
  responsive until the wait on research, the prefetch responsive enough.
- *Figures* (`run_stats.py`, `transcript_stats.py`): wall 34 min 56 s,
  model 11 min 50 s, tools 1 min 13 s, waiting on the rider or a worker
  21 min 53 s. Planner 101 turns, 85.2k output, peak context 303k, cache
  read 19.6M, write 300k (the smoke run on F: 76 turns, 66.4k, 245k,
  11.7M). Sights worker 16 turns, 41.1k output, 12 of 12 retrievals,
  4 min 29 s, about 150 s of it with the rider waiting; services 9 turns,
  7.5k, 5 of 5, 55 s. Prefetch 32.6 s in the background: 48 fetches,
  6 failed, 4 refused; 11 geosearches, 4 accepted.
- *The slice's outcome, met a second time*: the fortress's `access`, `hours`
  («Nov–Mar daily 10:00–17:00», forty.pl's hours page) and `visit_forms`
  confirmed on the first round. The rider read it as "period not stated":
  the page's season carries no year, which `Source.covers` could not test
  (fix 3 below).
- *Where the Fort Ostróg facts at §4.1 came from* (the owner's question):
  the prefetch of the fort's OSM `website`, `spitzberg.pl` (`prefetch-1-5`),
  whose meta description is the first line the planner quoted («Zwiedzanie
  w roli jeńca oflagu z przewodnikiem w mundurze. Bilety 35/30 zł»). D's
  rule as designed: a website answers no claim and gives a first line. The
  977 KB page's text also held other forts (Fort Gerharda, Świnoujście),
  so only the description was the place's.

| Batch, task | Read in the run | Outcome |
| --- | --- | --- |
| A, 1: boxes | 6 requests, 152 s live (circles on 2026-11-13: 126 s, 9 requests) | not met; bench below |
| A, 2: what is left out | told in the first summary; artwork restored from the carried pass in 80 ms, no query | met |
| B, 3 and 4: interests, the rider's stops lifted | `historic`, `viewpoint`; the fortress `selected_by: rider`, 6 departures noted | met |
| B, 6: a rider's pick reaches the plan | the rider accepted the list («list looks great»), recorded as the planner's picks | not exercised |
| C: geosearch | 11 made, 4 accepted | works |
| D: first lines, a runner-up per pick, clusters | at §4.1 with their sources; "Swaps and additions"; cluster members in one line | met |
| F: claims per candidate | Fort Ostróg narrowed to `identity` and `access` | met |
| F: the intake | the bar's repair and names from discovery worked; `tier: crowd-sourced` refused the services result, repaired by hand | partial; fix 2 |
| F: `worker_candidate_below_floor`, `worker_not_breadth_first` | Fort Ostróg no retrieval; 3 second retrievals before 4 firsts | as the smoke run and sets 2–3 |
| 20: stop names | «Pałac w Krzyżowej» | met |

Calls lost to errors: `validate-plan` failed `source_ids_resolve` twice on
`prefetch-1-*` records the stops cited through the merge, copied in by hand
(fix 1); one refused worker save (fix 2); two `--field` paths that did not
resolve (slice 9c's § *Finding a response's shape costs a failed call* and
§ *`--field` over list items of different keys*); one write to the
harness's scratchpad denied by a permission rule (fix 4).

**What the owner decided on it** (2026-12-07), from the run's list:

1. *The Overpass time*: a quick bench in the background, and monitored
   («this is something to monitor and double check what else is different
   in benchmark, maybe it's just busy time at server side»). Below.
2. *Four local fixes*, built the same day (below).
3. *A period stated for every year* is tested by `validate-plan`: built
   (fix 3).
4. *What is at a rider's stop*, *asking minutes before proposing places*
   and *the buffer*: slice 9c's (§ *Appendix: for slice 9c*).
5. *The time reminders*: «first question was reasonable to make me aware
   of total budget, but then few other ones before first plan proposition
   felt like too much, I can ignore them it's not a major issue»; with the
   9c item.
6. *The doubled «Świdnica»*: «make sense, but should have more descriptive
   name - probably report generation issue»: fix 4.

**The driven run's fixes as built** (2026-12-07, unreleased):

1. *`save-plan` fills the prefetch's records*: `cli.support.run_sources`
   reads every prefetch document's `sources` beside discovery's registers
   and the workers' results; the merge cites them since D (a page that
   answered `identity` is a finding).
   `test_save_plan_fills_a_prefetch_record_a_stop_cites`.
2. *A `tier` spelled with a hyphen is read*: `Source`'s `tier` takes
   `crowd-sourced` as `crowd_sourced`, wherever a source is read.
   `test_a_tier_spelled_with_a_hyphen_is_read`.
3. *A season with no year*: `applies_to` takes ISO 8601's month-days,
   `--11-01/--03-31`, a period repeated every year that wraps the year's
   end; one month-day is that day of every year. `Source.covers` reads it
   after the dated forms, so the intake's demotion and
   `claims_verified_or_leads` read one answer. The field's description, the
   worker contract (research-worker.md § *Settling a claim*, the bar) and D-29 say
   so. *Decided while building*: the ISO form, not month names in the
   page's words: «Nov–Mar», «listopad–marzec» and «winter» would each need
   a reading of their own. Whether a worker writes it is unverified until a
   live run. `test_a_period_stated_for_every_year_is_tested`.
4. *A position stop is named by its purpose* in the report's table: «Meal
   in Świdnica», «Time in Świdnica» (`report._POSITION_PURPOSE`); a place
   keeps its name. *Decided while building*: the purpose word, not the
   rider's line, which is a quote («then another 30min in Świdnica to walk
   around») too long for a cell. Not changed: a meal at a place that is
   not a food place («Jezioro Bielawskie») still reads by the place's name.
   `test_a_position_stop_is_named_by_what_it_is_for`. Beside it, the skill
   names `<run>/drafts/` for drafts and run-layout.md lists the folder: the
   planner had tried the harness's scratchpad, refused by a permission
   rule.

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
| 17 (b, c), F | research-worker.md § The bar | "should researcher contain that rules or a tool postprocessing results? do we need to spend time/tokens on cheap reasoning?" | design input | F is designed; the bar and the status checks move to `save-worker-result` |
| 17, F | research-worker.md § What you return, § A status per claim | "potentially something to autogenerate in compact form"; "so many rules to follow and ignore" | design input | F: the field list is generated from the model |
| 17, F | research-worker.md § What you return | "research failures deserves a section to remove duplication with skills" | text fix | F's rewrite of both definitions |
| 17, F | research-worker.md, all | "take document as whole and rewrite/reorganize to minimize repetition and create cleaner sections" | text fix | F, so the document is rewritten once; repeats named: quota ("3rd time"), the first-round order ("heavy overlap with before you start"), "nothing to research" ("in multiple places") |
| 17 (c), F | plan-trip/SKILL.md § 5c (merge); "are repairs really needed??" | the repair files of D-96 | structural | 17(c) lands: with `name` and the reference filled by the tool, the refused saves behind a repair go |
| 17 (a), F | research-services.md § What a dependency with no answer obliges you to say | "I'm quite confused why this section exist, what is a dependency?" | text fix | 17(a), as text: the section goes; a dependency is the coordinator's to state (D-15) |
| 18 (dropped) | research-worker.md § What each candidate costs ("Set `retrieved_at`…") | "how and when?" | design input | task 18 dropped (2026-12-05); F's rewrite says when `retrieved_at` is set, and research as small tasks (docs/plan/future.md, V2) records each retrieval by construction |
| F | research-sights.md § Why this topic is the deep one; research-worker.md (opening, "what is researched at all is the brief's"); both definitions (opening) | "depth depends on brief"; "fair point but skills partially overwrite that"; "imho a lot of things are covered in research-worker.md" | text fix | F's rewrite: a definition holds only what neither the brief nor the contract carries (where a chain's hours are found, what makes a sight unschedulable), nothing that sets scope or depth |
| F | research-worker.md § The rules that matter more than the result ("Stay inside your topic"); both definitions (opening) | "probably not relevant when brief is introduced" | text fix | F's rewrite: the rule and its two restatements go; `save-worker-result` already refuses a claim the brief did not ask of that candidate |
| F | research-worker.md § What the brief already hands you ("A claim is `confirmed` only on a source meeting its bar … `applies_to` covering the ride date") | "again candidate for tool to aply logic" | design input | F: `save-worker-result` saves a `confirmed` as a `lead` when its source is below the claim's bar or its `applies_to` does not cover the ride date (the ride date read from the brief); the paragraph leaves the contract |
| 14, 17, F | research-worker.md § What you research, and what you do not (after the worker's own find); § What you are given ("is still yours to answer"); § When you have nothing to research | "to much effort to save noting, I guess it's only useful to benchmark workers"; "probably can be handled better"; "so much content to cover nothign to research. Also in multiple places" | design input | F: the section shrinks to one line, the empty result with its reason (a topic with no candidates gets no worker, D-70); 14: a candidate the day does not depend on does not reach the brief; F's baselines: whether the `sights-empty` and `services-empty` worker cases stay |
| F | research-worker.md § What the brief already hands you ("You *may* carry your own record of it, and it then wins over the register's") | "how and when?" | design input | F: the override path leaves the contract (a mapped value the operator contradicts is the claim's `contradicted`, both cited); the code letting a worker's record replace the register's (`worker_review.py`, `_carried_sources`) is checked against the replays before it goes |
| 14, F | research-services.md (opening), research-sights.md; research-worker.md § Before you start | "brief now specifies what to check … maybe better to trust that more"; "tldr; if you get a brief follow it"; "Is brief really so open for interpretation?" | design input | 14: the worker defers to the brief's list |
| 14, F | research-worker.md § The brief, `question` | "not clear to me, why question is needed?" | structural | 17(e): `notes` answers the `question`; keep or drop the field |
| 14, F | research-sights.md § What you are to settle | "potentially scope should be narrowed on brief/plan generation"; "rider preferences can help to limit claims to check, no tours means a lot of research can be skipped. Optionally scheduled later when rider changes mind" | design input, new | 14: the claims a candidate carries follow `stop_preferences`; a later change re-opens them |
| 14, F | research-sights.md § What you are to settle (2) | "potentially separate, if there is potential access, then check hours" | design input | 14: `hours` asked only where `access` is open |
| 14/15, F | research-sights.md § What you are to settle (after 3) | "where is cut off? when claim X fails don't start X+1" | design input, new | 15: a stop rule between a candidate's claims, with the quota's design |
| 15, F | research-sights.md § Why this topic is the deep one; § What you are to settle (1); research-worker.md § Before you start ("which is why `first_round` leaves it out") | "is prefetch from wiki a presence confirmation?"; "is this still required when prefetch has basic info?"; "something to address, mentioned in other documents is prefetch confirmation for any claim?" | design input | 15: a prefetch counts only for the claim it answered (with 12, 13) |
| 15, F | research-sights.md § Where your depth stops (after "A lead the rider can close") | "both breadth first and quota sometimes fail. My long term idea: delegate research to smaller research tasks (opening hours, separate from costs etc), write research iteratively to be more responsive and enforce breadth first, also more dynamic or open for new research tasks. heavy report io can be replaced this way. Paired with a research cache 'knowledge_repository' across research items and runs (chains of stores, country shop opening hours standards)" | direction | moved to docs/plan/future.md § *Research as a list of small tasks* (V2, owner, 2026-12-05); the cross-run cache is task 10's, which needs D-06d amended |
| 16, 5, D | research-sights.md § Where your depth stops (cluster) | "clusters are bit confusing at the moment, every item in cluster should be covered by prefetch, then representatives are just research topics. In the end cluster can be presented in more comprehensive way and brief is cleaner" | design input | 16's fix, with 11 (geosearch gives every member a page) and 5 (the representative) |
| 15, 7, 19 | research-worker.md § What you research, and what you do not | "that opens whole new path for research and candidates, is that justified to consider? It doesn't have ranking etc." (a candidate the worker finds, `osm_*` null) | rule question | with 19, in docs/plan/future.md § *Research as a list of small tasks*: whether a worker's own find may reach the plan |
| 14 | research-worker.md § What you research, and what you do not; § The quota | "again, not really useful to point out what researcher shouldn't check. More focus on what it should do" (three places) | text fix | F's rewrite: say what to do, not what to leave |
| 5, 4 | research-worker.md § Only what the brief carries | "looking for things rider mentioned should happen before brief if it has to" | design input | 5: what the rider asked for is lifted before the brief is written |
| 2 | plan-trip/SKILL.md § 1 (`extra_categories`) | "should all potential categories be mentioned here?" | text fix | G (skill text); the pass names what it set aside in its response |
| 7 | plan-trip/SKILL.md § 5a, "An unnamed place is not a research candidate" | "another spec?" | text fix | 7 decided: the rule's wording follows |
| 1 | plan-trip/SKILL.md § 3, "An empty answer deserves one check" | "are technical details relevant here? is service message not clear enough?" | text fix | the tool's warning says it; the skill drops the detail |
| 8 | research-services.md § Research your brief, as given | "are details like 'stretch between the day's stops holds' needed? it's going to be outdated at some point" | text fix | 8: the triggers are in the response; the definition says it in general terms |

## Appendix: for slice 9c (2026-12-07)

From the driven run (§ *The driven run*), decided by the owner for slice
9c; kept here until the owner asks for the move (each row names its place
in 9c). Run `20261207T162340Z-single-day`.

### 1. What is at a rider's stop (to 9c, a new finding)

- **What happens.** The rider named a stop at Przełęcz Wilcza for a rest.
  `resolve-stops` matched the pass by name (`natural=saddle`, node/7298057791,
  31 m off the track, km 10.5). The same pass holds an unnamed
  `tourism=picnic_site` (43 m) and `amenity=shelter` (47 m), in
  `places-002`'s `rest` category. The stop's `readings` were null: nothing
  says what a rider's stop offers. The planner then searched by name
  (`query-places --name "Wilcza"`) and offered the bench at the "Wilcza" bus
  stop, km 8.8, as the place to rest; the rider corrected it («there should be
  picnic spot at wilcza przelecz»), and only then did a search by position
  (`--at-km 10.5 --within-km 0.5`) find both.
- **Cost.** One question round, and a wrong suggestion put to the rider.
- **Options.** (a) A reading on a rider's rest stop resolved to a natural
  place (a saddle, a peak, a lake): the rest facilities within a short reach
  (a roof, a picnic site, a bench), as a meal stop whose window holds no food
  gets `food_before`, `food_after` and `shops_in_window`; adds one reading
  kind, no rule. (b) The procedure tells the planner to search by position
  around a named stop; nothing checks it. Recommended (a) (owner, 2026-12-07:
  «ok 9c»).

### 2. Minutes asked before places are proposed (to 9c, a rule question, to analyse)

- **What happens.** SKILL.md §4 and D-68: for a day whose `spare_time` is
  `ask`, ask *whether* to fill the room and with how many minutes, «never
  where»; where is §5c's proposal after research. In the run, 7 exchanges
  about time figures before and around the first proposal: how much of the
  117 min of room to give to stops, asked before any proposal; whether the 60
  min are on top of the rider's two stops; breaks 20 min against the model's
  41 (effort floor); three readings of «wilcza and przelecz»; breaks 40
  against 41, «effectively there»; lunch 30 against the model's 33, «just for
  your information»; options a/b/c (shorten the walk, drop a stop, cut the
  buffer) where the blocker was the planner's own buffer. When the rider
  asked «how much more I should allocate?», the planner answered «60 min
  still looks sensible» and named no place; the proposal came after research
  (16:44), 13 min after the first question.
- **The owner** (2026-12-07): «first question was reasonable to make me
  aware of total budget, but then few other ones before first plan
  proposition felt like too much, I can ignore them it's not a major issue»;
  earlier: «without your plan propositions there is little to choose from».
- **Options.** (a) Keep D-68 as it is. (b) Put the fill proposal with the
  question: the ranked places the prefetch reached, priced by `fit-stops` at
  the rider's or a default minutes, so the rider picks stops rather than a
  figure; the first question about the total stays. (c) With (a) or (b), say
  a floor comparison (effort, food) only where the difference is larger than
  a threshold, never "for your information". Recommended (b) with (c); a
  rider-visible change of D-68, so analysed in 9c before a rule is chosen.

### 3. The buffer, again (to 9c; future.md § *A buffer per day* is the open shape)

- **What happens.** The rider wrote «finish ~16:00 in Świdnica to catch
  train 17:00, with 20min buffer», then clarified «reach end of route at
  latest at 16:00, then spend some time round town and limit is 16:40, that
  will leave me 20min to get to train». The planner typed 16:40 as
  `max_finish_time`; «the route by 16:00» has no typed field and went to
  `stop_preferences`, checked by hand at each proposal. It passed
  `--buffer-minutes 45` on every `propose-stages`: 45 is `DEFAULT_BUFFER_H`
  (0.75 h), and validation.md and SKILL.md §4 quote «its 45 min buffer
  included» as the sentence to say. So the 45 min stood on top of the
  rider's own 40 min between 16:00 and 16:40. It surfaced when request v6
  ran 4 min over 16:40: the planner offered to shorten the walk, drop a stop,
  or cut its buffer to 40; the rider: «why do you need to cut anything from
  stops? there is a lot of time unitl 16:40...», then «your 45min buffer can
  be just 25min and we are good». The owner: «not first times it happen,
  maybe it wasn't fixed before»; «thi issue felt familiar».
- **Earlier**: slice 7e's runs 1 and 2 (future.md § *A buffer per day*,
  raised 2026-11-14); 7f's «keep 20min buffer» (D-74, `limits.buffer_minutes`);
  slice 9d's batch A (one sentence for the day's end); 9c's § *The final plan
  states two end times again*.
- **Options.** (a) A typed limit for the end of the riding, apart from the
  day's end, so «the route by 16:00» is checked by code. (b) The planner's
  buffer does not stack on a margin the rider already keeps before a fixed
  point, and the first proposal states it with its figure, as the rider's to
  change. (c) The procedure's example sentence carries no figure the planner
  copies. Recommended all three (owner, 2026-12-07: «ok lets try 9c»), with
  future.md's open shape (a flat buffer per day) taken into 9c.
