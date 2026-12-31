# Slice 17 — places and faster discovery

**Status: scoped, not designed (2026-12-31).** The scope is the owner's of
2026-12-30, moved here from docs/plan/future/v2.md § *The slices*, widened on
2026-12-31 (§ *Settled by the owner*). Slice 16 closed on 2026-12-31.

**To pick up:** its design. Read § *Settled by the owner*, § *What it holds*, § *What is
already known* and § *Open, for the design*. Each item's evidence is still where its row
names it, most of it in v2.md, and moves here at the design. No task is written yet.

## What it is for

The planner misses places a rider can name, hides the best-known one behind a lesser
one, and offers places the rider cannot easily reach. What it does learn about a place
is sometimes lost before the report. This slice mends that in the core, and shortens the
wait for the first proposal on a new track. It comes between two planner slices so that
a difference in a run is traced to the core.

## What it holds

The headings are v2.md's unless a file is named. *Edge* is where the item stops in this slice.
*Impact* is an estimate (2026-12-31) from what the recorded runs show: L, it changes what
a rider gets or waits for on most trips of its kind; M, on some trips, or it prevents a
known fault; S, rarely, or a small gain.

**A. Places found**

| # | Item | Impact | What improves | Edge | Detail |
|---|---|---|---|---|---|
| 1 | A place the rider names outside the discovery pass becomes a place of the run, with its distance from the track, so it can be a stop and be researched | L | a must-see the rider names is planned and researched | near the route only | *A rider-named place the discovery pass lacks*; *Better scheduling and fallback options*, first item |
| 2 | A city the track enters is named, found by its boundary | M | the end of a trip and a stop in a large city are named; two of the five example tracks end in a city the pass does not name | the name only; which shops belong to a town stays as D-83 has it (v3.md § *A settlement: what slice 8b left out*) | *A city the route runs into, mapped as a boundary* |
| 3 | A place across a river or lake is marked as such, its detour shown as a minimum | M | fewer offers the rider has to refuse; the longest stretch without food nearer the truth | marked, never priced: a real detour needs a router, V4 (v4.md § *A routed detour*) | *A place across the river priced as near* |

**B. Places ranked and offered**

| # | Item | Impact | What improves | Edge | Detail |
|---|---|---|---|---|---|
| 4 | A cluster is represented by its most notable member | M | the right sights are researched and offered first | the choice inside a cluster; the order of a day's list stays | *Systematic candidate selection*, fourth item |
| 5 | A cluster is offered as an area, a natural one or a town included, and an hour in a dense area is proposed | M | sightseeing in old towns that does not hang on one opening hour | the minutes stay the rider's to change | the same, second and third items; *Better scheduling and fallback options*, *Time in a dense area* |
| 13 | Two dense stretches a kilometre apart are joined into one cluster | S | an old town split in two is offered once | seen on route 1 only | *Systematic candidate selection*, first item |

**C. What is known reaches the plan**

| # | Item | Impact | What improves | Edge | Detail |
|---|---|---|---|---|---|
| 6 | What research finds on a place inside the rider's stop is told at that stop | M | the report tells what research found on a must-see | | *A finding on a place inside the rider's stop* |
| 7 | A block's places to see are kept in the plan and shown at its stop, each with what research found | L | the report can be followed during a town block | no catalogue of sights: V3 | *The places to see during a block have no home* |
| 17 | A stop's stored reason stays within its length on a long track | M | a rider's stop is not refused for a text the code wrote | the reason's wording only | § *What is already known*, *A stop refused* |

**D. The wait, and the services asked**

| # | Item | Impact | What improves | Edge | Detail |
|---|---|---|---|---|---|
| 8 | The bench for one query over several categories. If it fails its criteria: overnight areas and towns first, the rest in the background | L | the wait for the first proposal on a new track; unproven until the bench runs | the criteria were fixed on 2026-12-13 and are not changed after the run | *Discovery: one query for several categories* |
| 9 | A shorter timeout for the prefetch's websites than for Wikipedia | S | up to about 5 s less on a prefetch that meets a slow website | | *A shorter timeout for the prefetch's websites* |
| 10 | The review of the prefetch's geosearch | S | sights without an article link get the right page, with fewer refused requests | reads recorded runs, sends nothing; a change it recommends is built here only if small | *Review the prefetch's geosearch* |
| 14 | Our requests to the open services are limited by the package itself, scripts included | M | no access cut off by a service; nothing a rider sees | all seven proposals of the note, refined at the design | docs/plan/engineering.md § *Requests throttled to respect the open services* |

**E. Evidence, and what a developer can see**

| # | Item | Impact | What improves | Edge | Detail |
|---|---|---|---|---|---|
| 11 | The research pilot: the source's decisive line quoted in its record | S | whether a stated hour or price can be checked later; a measurement | one sentence in the worker definitions; keeping whole pages is V3 | *Does the cache extend to research?* |
| 12 | The first use of *Proof that a change has its intended effect* | M | development: a change that misses its aim is seen before the closing run | the claims of this slice's own changes, and the closing replay | docs/plan/engineering.md, that section |
| 15 | A discovery query is shown without being sent | S | development: finding a fault in a query | | *What discovery's commands cannot show*, first item |
| 16 | `query-places` answers by offset from the track, a place's cache age, its coordinates, and counts per tag | S | fewer planner workarounds and file searches | by id or by a name outside the pass is item 1's | the same, second item |

## Done when

As approved, on the closing run or as named:

- On `multi-day-alt`, a rider's Okiennik Wielki is a researched place in the plan, and
  the plan names Kraków where the trip ends (1, 2)
- Zamek Ogrodzieniec ranks ahead of the chapel (4)
- The bench's own criteria decide the query form (8)
- The first proposal within its target, at most 3 min on a track not in the cache. Like
  V2's other targets, a miss is reported with its reason and does not hold the slice open
- The pilot's figures say whether pages need keeping (11)

Proposed with this draft, for the items that had no outcome:

- Asked for things to see during a town block, the rider finds them at that stop in the
  report, with the hours and prices research found (7)
- In a replay of `20261230T112847Z-multi-day-short`, the stop at the Żmigród park tells
  the visit's 1.5 to 2 hours and the paid tower, and no longer says nothing was found (6)
- On `multi-day`'s track, Czchów and Melsztyn castles are marked as across the river, and
  the rider is told so before any research is spent on them (3)
- A dense old town on the route is offered as time in the area, with how many places it
  holds and over what stretch (5)
- The geosearch review ends in a decision: kept, changed or dropped (10)
- A service that refuses again after its wait gets no further request in that call, and
  the places left are reported as not looked up (14)
- The expected failure of 17 passes, its marker removed
- The closing run is the first to follow two lines slice 16 added to the skill last: the
  read-back is sent before the nights, and a rest after a climb is named for it
- One replay against slice 16's closing commit, `a971ffa`, shows no difference that no task claimed,
  and every claim is seen (12)

## What is already known

Checked on 2026-12-31 against the code (core 1.6.0) and the recorded runs.

**The first proposal.** The six runs since 2026-12-07 that queried Overpass live, from
`new-run` to the first `propose-stages`:

| Run | Track | Discovery | Overnight and settlements alone | First proposal |
|---|---|---:|---:|---:|
| `20261207T162340Z-single-day` | 65 km | 151 s | — | 336 s |
| `20261212T153038Z-multi-day-short` | 153 km | 232 s | 50 s | 444 s |
| `20261214T082706Z-multi-day-alt` | 189 km | 404 s | 128 s | 448 s |
| `20261215T133834Z-multi-day` | 181 km | 325 s | 95 s | 355 s |
| `20261226T201739Z-multi-day-short` | 153 km | 104 s | 35 s | 161 s |
| `20261226T205705Z-single-day` | 65 km | 58 s | — | 130 s |

- **Two of the six already met 3 min with today's queries.** The same track took 232 s
  and 104 s on two days, so the server's speed moves the figure more than a query form
  may. One closing run can neither show nor refute an improvement; forms are compared
  within the same hour, as the bench does.
- **The wait is not all discovery.** The last column holds the rider's own reply where
  the planner asked something first, which was not separated here. The 212 s beyond
  discovery on 2026-12-12 include one.
- **A cached track hides it.** Overpass answers are kept 30 days (D-20);
  `find-places-along-route` has `--no-cache` and `--refresh`.

**The places.**

- *Okiennik Wielki* is in neither `multi-day-alt` run's places; «Okiennik», another rock,
  is. The settlements end at Rząska, a village; Kraków is only part of other places' names.
- *A second track ends in an unnamed city.* `single-day-alt` ends at 51.148, 17.086, about
  6 km from the centre of Wrocław; its last settlement in the pass is Ramiszów Osiedle
  Przylesie, 6 km before the end. That the point lies inside the city is read from the
  coordinates, not yet from OpenStreetMap.
  The scenario's recorded answers therefore lack both, and new ones have to be fetched.
- *The castle loses to the chapel by 107 m.* Both carry a Wikipedia article, so the order
  falls to the distance from the track: chapel 170.5 m, castle 277.8 m. `order_key`
  (`ranking/order.py`) counts only `heritage=1`, a world heritage site; the castle has
  `heritage=2`.
- `query-places --name` reads the pass alone, and no command looks a name up elsewhere.
- The pass fetches no rivers.
- *The straight line finds the known cases* (a prototype, 2026-12-31). A place is across
  water where the line from the track's nearest point to it crosses a river or canal of
  OpenStreetMap. On `20261230T144124Z-multi-day`'s places in a box of about 22 × 22 km on
  the Dunajec it marks both castles, Bar Taurus and the unnamed shop at km 145.6. It marks
  186 of the box's 481 places (39%), small rivers included; lakes were not tried. One query
  for rivers, bridges and larger water took 5.5 s and 0.5 MB; a whole track is not measured.

**A stop refused for the code's own text** (17; slice 16's closing run,
`20261231T123411Z-multi-day-alt`). `_left_out` (`resolve_match.py`) counts the places a match
leaves out by 10 km stretch, so on a long track its sentence passes the 300 characters
a reason may have. «Jasna Góra» on day 1 was refused with `invalid_plan`, about 20 s of the
rider's wait, and the planner read two source files to find a way round. Held by a strict
expected failure, `test_a_reason_counting_a_long_tracks_stretches_stays_within_its_length`
in `tests/unit/test_resolve_match.py`.

**In the same run**, two more cases for 1 and 16: the planner worked out Okiennik Wielki's
distance with a script over the GPX and told the rider 550 m where the pass says 565 m,
and read the places file by script three times, for places near a coordinate, one place
by its id, and those in Kraków's old town.

**The prefetch.**

- One 10 s timeout for every site (`_FETCH_TIMEOUT_S`, `prefetch/fetch.py`).
- The runs hold enough for the geosearch review: 220 searches in 12 runs, 2026-12-07 to
  2026-12-30, those carried over inside a run not counted. 24 found an article, 70 found
  none that matched by name, 94 found nothing near, 32 failed. The first attempt was
  refused in 76 (35%). Not read yet: whether the 24 are right, and the refusals by hour.

**The bench.** `bench_endpoints.py` has no `--plan-form` yet: the variants, the sorting of
a combined answer and their tests are to be built before anything is measured.

**The pilot.** Neither worker definition asks for a quoted line today. At least 50 of the
273 sources in December's runs say they were read through a summary of the page, so a
"quoted" line may be the summary's wording and not the page's. A quote settles nothing
until it is checked against the page's own text.

## Settled by the owner (2026-12-31)

1. **The limits on our requests to the open services are in scope, all seven proposals**
   of the engineering note, which no slice held (14). The design refines them. They bear
   on 1, 2 and 8, which all send requests: 60 for the bench alone.
2. **The three notes of v2.md's category 5 that the approved list left out are in scope**
   (13, 15, 16). The design refines them.
3. **One slice or two is decided once the design is complete**, from its tasks. For that
   decision: 16 items (17 with slice 16's closing run) are many for a slice meant to be
   small; one closing run can show 1 to 7 together; and if 8 needs the background form, that part changes how the planner
   runs the first steps, so it is the likeliest to stand alone.
4. **A place across water is marked, not priced** (3; refined at the design). Its detour
   stays D-49's straight line, shown as a minimum: "at least 6 min, across the river". The
   planner does not propose such a place as an easy stop, and says so where it offers one.
   *Rejected:* pricing the way over the best bridge, a poor man's router. It checks neither
   that a road joins the track, the bridge and the place, nor that the bridge suits a bike,
   so its figure (20.8 min for Czchów castle against 6.1) looks surer than it is; it found
   no way for 69 of the 186 places. *Rejected:* dropping every such place, which loses
   those with a bridge beside them.

## Open, for the design

1. **How a named place is looked up** (1). Sending the rider's words to a service is what
   D-19 forbids today: it needs the rider's agreement, a line in the report on what was
   sent where, and escaping. The other way fetches the names near the route and matches
   them here, which sends no words and more requests. Privacy, so the owner decides.
2. **What tells the most notable member** (4): `heritage`, the number of Wikipedia
   languages, an article's length or views, a town's own page. D-78 turned down a summed
   score of tags; this must not bring it back.
3. **Which water earns a mark** (3). The main risk is too many marks: at 39% of places a
   mark means little, and a small river with a bridge beside the place is marked like the
   Dunajec. To consider: only wide rivers and lakes, and what in OpenStreetMap tells a wide
   one. Also what the query adds to discovery's time on a whole track, which 8 is to cut;
   how the mark reads in the chat and the report; and what it does to a stretch without
   food, which such a shop must not shorten unsaid.
4. **Which boundary names a city** (2): in Poland a town and the rural gmina around it
   often share a name, the `admin_level` to ask differs by country, and a boundary query's
   cost was never measured. V3's boundaries as membership (v3.md § *A settlement: what
   slice 8b left out*) rest on the same three, so what is found here is written there.
   Names only in this slice; membership stays V3 (owner, 2026-12-31).
5. **What the stop stores** (5, 6, 7). All three put places inside a stop that is not a
   place itself, so one shape should serve them. The plan's shape changes, and the report,
   the rider page, the web page and the graders read it.
6. **What the first proposal needs** (8): the note says overnight areas and towns are
   enough, but `propose-stages` also places breaks and backups from the other categories.
   Whether the first proposal may lack them is the rider's to feel, so the owner's.
7. **What the 3 min is measured from and to**, with the rider's own reply left out, so
   that a figure before and after means the same.
8. **What each of the seven request limits becomes** (14): the figures for a call's and a
   day's cap, the lower pace without a contact, where the shared budget is kept, and how a
   rider's run goes on when it is reached.
9. **How far 13, 15 and 16 go**: whether joining two stretches changes clusters on the
   other tracks, and which of the `query-places` filters a run has needed.
10. **What the skill and the procedure must say** for 1, 5 and 7. Only what a new command
    or field needs: the planner's way of working is not changed here.
11. **Whether a quoted line can be trusted** (11): the pilot counts the quotes found in the
    page's own text, beside those only in its summary. Worth some design effort, a minor
    improvement if any (owner, 2026-12-31).
12. **One slice or two** (§ *Settled by the owner*, 3): put to the owner with the tasks.

## What needs the owner's go

| What | Size |
|---|---|
| The bench, live | 10 requests a round, 3 rounds, two times of day: 60 Overpass requests |
| The pilot's trials | about $1.10 (two worker cases, three trials each) |
| New recorded answers for `multi-day-alt` | a few requests, counted at the design |
| The closing run | a 3-day trip on `multi-day-alt`, discovery not from the cache; who drives it is settled at the design |

## Decisions it touches

To be amended, not worked around: D-19 (the rider's words), D-49 (the detour), D-78 (the
ranking), D-80 with its lettered entries (the prefetch), D-83 (settlements), and D-11 and
D-24 if the query form changes.

## What it deliberately leaves out

- **Where breaks fall, a stop's length, a stop serving several needs**, two places side
  by side priced as one detour: slice 22.
- **Code choosing the next step**: slice 19.
- **A radius by town size, a spread by a shallow research pass, research as small tasks,
  facts kept across trips**: V3.
- **A routed detour**: V4.
- **Development tools**: slice 18 holds its candidates; this slice builds only what
  the bench and the closing replay need.
