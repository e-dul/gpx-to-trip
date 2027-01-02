# Slice 17 — places and faster discovery

**Status: being built (2027-01-01).** The scope is the owner's of
2026-12-30, moved here from docs/plan/future/v2.md § *The slices*, widened on
2026-12-31 (§ *Settled by the owner*). Slice 16 closed on 2026-12-31.

**To pick up.** Both tests with the map server were sent on 2027-01-01 and all answered
(§ *The query benchmark*, *The second day*). Tasks 1, 2 and 3 are built, and of task 8 both query
forms, the two groups and the planner's steps (its *Built*). Task 12, the cluster's definition,
task 5, its places shown, task 4, a place looked up by name, task 6, the places inside a stop, and
task 7, time in a dense area, and task 9, the geosearch, are built too; the core is 1.11.0, the web UI
0.1.11. Task 10, the quoted line, is built, and task 11's replay and closing run are done (2027-01-02). Task 13, the five
faults the closing run showed, is built (core 1.11.1). Left: the owner's word to close. Read § *Settled by the owner* first. Each
item's evidence is still where its row names it, most of it in v2.md.

## What it is for

The planner misses places a rider can name, and hides the best-known one behind a lesser
one. What it does learn about a place is sometimes lost before the report. This slice mends that in the core, and shortens the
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
| 1 | A place the rider names outside the discovery pass becomes a place of the run, with its distance from the track, so it can be a stop and be researched | L | a must-see the rider names is planned and researched | near the route only; the name may be sent (§ *Settled by the owner*, 5) | *A rider-named place the discovery pass lacks*; *Better scheduling and fallback options*, first item |
| 2 | A city the track enters is named, from the addresses of the places near it | M | the end of a trip and a stop in a large city are named; two of the five example tracks end in a city the pass does not name | the name only; which shops belong to a town stays as D-83 has it (v3.md § *A settlement: what slice 8b left out*) | *A city the route runs into, mapped as a boundary* |

**B. Places ranked and offered**

| # | Item | Impact | What improves | Edge | Detail |
|---|---|---|---|---|---|
| 4 | A cluster's places are shown as equals and the rider asked which interest them | M | the right sights are researched and offered first | the order stays as it is, inside a cluster too (§ *Settled by the owner*, 6) | *Systematic candidate selection*, fourth item |
| 5 | A cluster is offered as an area, a natural one or a town included, and an hour in a dense area is suggested | M | sightseeing in old towns that does not hang on one opening hour | in the plan only once the rider takes it | the same, second and third items; *Better scheduling and fallback options*, *Time in a dense area* |

**C. What is known reaches the plan**

| # | Item | Impact | What improves | Edge | Detail |
|---|---|---|---|---|---|
| 6 | What research finds on a place inside the rider's stop is told at that stop | M | the report tells what research found on a must-see | | *A finding on a place inside the rider's stop* |
| 7 | A block's places to see are kept in the plan and shown at its stop, each with what research found | L | the report can be followed during a town block | no catalogue of sights: V3 | *The places to see during a block have no home* |
| 17 | A stop's stored reason stays within its length on a long track | M | a rider's stop is not refused for a text the code wrote | the reason's wording only | § *What is already known*, *A stop refused* |

**D. The wait, and the services asked**

| # | Item | Impact | What improves | Edge | Detail |
|---|---|---|---|---|---|
| 8 | The query's structure benchmarked, then the kinds the first proposal needs asked first and the rest in the background; the search started before the request is saved | L | the wait for the first proposal on a new track; unproven until the benchmark runs | the pass marks are not changed after a run | § *The query benchmark*; § *Settled by the owner*, 8 to 10; *Discovery: one query for several categories* |
| 9 | A shorter timeout for the prefetch's websites than for Wikipedia | S | up to about 5 s less on a prefetch that meets a slow website | | *A shorter timeout for the prefetch's websites* |
| 10 | The review of the prefetch's geosearch | M | a shorter wait for the sights' suggestions; sights without an article link keep the page they get today | designed 2027-01-01, task 9 | *Review the prefetch's geosearch* |
| 14 | Our requests to the open services are limited by the package itself, scripts included | M | no access cut off by a service; nothing a rider sees | § *Settled by the owner*, 14 and 18 | docs/plan/engineering.md § *Requests throttled to respect the open services* |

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
- The rider is shown Zamek Ogrodzieniec and the chapel as equals and asked which interests
  them (4)
- The benchmark's own marks decide the query form (8)
- The first proposal within its target, at most 3 min on a track not in the cache. Like
  V2's other targets, a miss is reported with its reason and does not hold the slice open
- The pilot's figures say whether pages need keeping (11)

Proposed with this draft, for the items that had no outcome:

- Asked for things to see during a town block, the rider finds them at that stop in the
  report, with the hours and prices research found (7)
- In a replay of `20261230T112847Z-multi-day-short`, the stop at the Żmigród park tells
  the visit's 1.5 to 2 hours and the paid tower, and no longer says nothing was found (6)
- A dense old town on the route is offered as time in the area, with how many places it
  holds and over what stretch (5)
- The planner waits for the geosearch of the top 12 alone, and an answer is kept for 7 days (10)
- A service's "wait" holds every request to it, and no script of ours opens a connection of its
  own (14)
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

- *Okiennik Wielki* is in no `multi-day-alt` run's places by name; «Okiennik», another rock,
  is. A viewpoint without a name stands 21 m from it (`node/7058213261`), which the run of
  2026-12-31 made its stop: unnamed, so never researched. The settlements end at Rząska, a village; Kraków is only part of other places' names.
- *A second track ends in an unnamed city.* `single-day-alt` ends at 51.148, 17.086, about
  6 km from the centre of Wrocław; its last settlement in the pass is Ramiszów Osiedle
  Przylesie, 6 km before the end. That the point lies inside the city is read from the
  coordinates, not yet from OpenStreetMap.
  Okiennik Wielki is not in the scenario's recorded answers. The city is: 396 of their addresses
  give Kraków, and 50 of `single-day-alt`'s give Wrocław.
- *The addresses already name the city* (read offline, 2026-12-31). Shops and lodgings carry
  the town of their address. Counting those within 300 m of the track:

  | Track | Named by addresses, missing among the settlements |
  |---|---|
  | `multi-day-alt` | Kraków, 16 places from km 183.5 to the end; Zawiercie, 8 from km 71.9 to 80.4; Trzebniów, 1 |
  | `multi-day` | Zgłobice, 1 |
  | `multi-day-short` | none |

  `multi-day` ends near Tarnów, not shown to be in it: 8 addresses in its last 3 km, none within 300 m
  of the track. At `single-day-alt`'s end 22 places give Wrocław and none another town, but only
  one of them within 300 m, so the reach is longer (§ *Tasks*, 3).
  About one place in ten near the track has a town in its address, and one spelling differs
  (Krakow). Not a query, so nothing is added to the wait.
- *The castle loses to the chapel by 107 m.* Both carry a Wikipedia article, so the order
  falls to the distance from the track: chapel 170.5 m, castle 277.8 m. `order_key`
  (`ranking/order.py`) counts only `heritage=1`, a world heritage site; the castle has
  `heritage=2`.
- `query-places --name` reads the pass alone, and no command looks a name up elsewhere.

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

**Where discovery's time goes** (read 2026-12-31 from the six runs' events).

- *One query at a time.* The server we use, `ovp.dresel.systems`, publishes «Limit of 4
  parallel queries per IP address» and needs no key, on 4 processor cores shared by all its
  regions ([OSM wiki, Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API)).
  v3.md § *Rotating Overpass instances* held parallel queries back for such a policy.
- *Neither the statements nor the answer's size predicts a query's time.* On
  `20261214T082706Z`, `natural` took 102 s for 252 elements and `attraction` 49 s for 2,820,
  both of 120 statements.
- *Two at once, calculated* from the recorded times, supposing queries do not slow each
  other: all of discovery 404 → 207 s, 325 → 175, 232 → 125, 104 → 56 on the four
  multi-day runs.
- *Other sources.* `overpass.private.coffee` allows any project. The main
  `overpass-api.de` strongly discourages apps that only use the data. The wiki points apps
  to regional files filtered locally; Poland's is about 2 GB: V3 (v3.md § *Discovery and
  Overpass*).
- *Combining kinds returns more.* A combined query searches the widest radius of its kinds,
  so its answer is cut to each kind's own rectangles, or places past them would be gained.

**How a cluster's place is chosen** (two experiments, offline, on December's rankings and
places, 2026-12-31). The order is the rider's interest, a link, a name, `heritage=1`, then
the nearer. The chapel beats the castle by 107 m, about 45 s of riding out and back at
18 km/h.

- *Heritage weighted* (`1` 0.35, `2` 0.30, a link 0.25; the highest counting, or added to the
  link). In the ranking, either way: 9 of 47 clusters change their place and 18 of 108 top
  sights are replaced. Better: Ogrodzieniec, Kopiec Kościuszki over a ruined fort. Worse:
  Twierdza Srebrna Góra, which has no heritage tag, loses to a part of itself. Jasna Góra
  never wins. As a break's weight: 34 or 61 of 666 positions change; replayed over the 16
  scenarios, no break moves with the highest counting, and one moves on `multi-day` (km
  78.7 to 82.2) with them added.
- *No distance inside a cluster.* 38 of 47 clusters then tie for first, about four places
  typically. Broken by route order, 30 change, often to a place 1 to 3 km further off.
- *Joining stretches a kilometre apart* (the dropped item 13) joins four pairs, none a split
  town. The case it was written for would stay: Fort Ostróg's kilometre is not dense.

**Breaks and the second group** (offline, 2026-12-31). Stages proposed on copies of seven
recorded runs, the rider's stops removed so that the code places every break, with and
without `rest` and `natural`: none of the 34 breaks it placed moves, no day's end changes.
The same for a rider with no stated interest or with `natural`, on four of the runs. With
sights, food and shops removed too, all 34 change, so the comparison sees a difference where
there is one. Three tracks only. One of today's faults it cannot show: a lake or a peak the
rider names is in `natural`.

**Which stretch is a day's dense area** (a first experiment, offline, four recorded runs, 9 days,
2026-12-31). The density windows count every mapped object, an unnamed boundary stone or old
house too. The first stretch by three counts, where they differ:

| Day | All objects, as today | Named, per km | With an article, per km |
|---|---|---|---|
| `multi-day` 1 | Szczawnica (24, 9 named) | Czorsztyn (11 named) | Nowy Targ (2 linked) |
| `multi-day` 2 | Gołkowice (55, 2 named) | Nowy Sącz (9 named) | Nowy Sącz (4 linked) |
| `multi-day` 3 | Czchów (23 named) | Czchów | Wojnicz (10 linked) |
| `multi-day-alt` 2 | Zakamieńce (102, 8 named) | km 104, no town (24 named) | Olkusz (1 linked) |

On the other five days all three agree on the first: Częstochowa, Kraków, Milicz, Głogów, Świdnica. By all
objects a stretch with 67 objects and no name, Dobrogoszczyce, comes second on `multi-day-alt`'s day 1.
So today's figure alone would offer Gołkowice before Stary and Nowy Sącz. Neither other count is
right everywhere: per kilometre, Ogrodzieniec's 7 km (16 named, 4 linked) loses to Olkusz.

**How a cluster is cut** (offline, 2027-01-01; 17 days of December's runs ranked again as if the
rider had named nothing, 91 sights the riders chose, which favours 1.7.2's rule since they chose
from what it showed). Under that rule a cluster reached 8.9 km across, as distance sideways was not
counted. Jasna Góra's rank is its cluster's, in three runs of one route.

| Rule | Clusters, picked a day | Widest, km | Riders' sights in a pick or its cluster | Picks kept of 204 | Jasna Góra's rank |
|---|---|---|---|---|---|
| runs of dense kilometres (1.7.2) | 5.0, 2.6 | 8.9 | 71 | 204 | 1, 1, 11 |
| circle of 750 m, 6 named | 6.3, 2.5 | 1.5 | 66 | 189 | 19, 16, 17 |
| circle of 1 km, 8 named | 4.8, 2.1 | 2.0 | 66 | 191 | 10, 9, 19 |
| dense cores, 500 m, 6 named (1.8.0) | 3.2, 1.5 | 4.0 | 70 | 185 | 19, 16, 11 |
| dense cores, 700 m, 6 named (1.9.0) | 4.8, 2.2 | 4.7 | 72 | 185 | 10, 9, 11 |

- *The sweep*, 300 to 800 m and 4 to 10 sights. From 400 to 700 m with 5 to 8 sights the riders'
  sights covered stay at 69 to 72 and the picks kept at 185 to 190, and Ogrodzieniec and Kraków keep
  their ranks; the clusters a day go from 2.2 to 6.2. 300 m covers 64 and loses Ogrodzieniec, 10
  sights lose it too, and 800 m reaches 7.5 km.
- *Częstochowa* is why it is 700 m (owner, 2027-01-01): at 500 m the older pass splits the city, its match museum
  a cluster ranked first and Jasna Góra's 19th. At 700 m 17 clusters are over 2 km wide, not 6, some
  of them hills.
- *Circles* cut a city into several clusters, of which the day's spread takes one.
- *Tried with a distance up to 100 m wrong, so without figures here:* a rule by linked places, and
  clusters ranked before single places or by their number of links, kept fewer picks; cutting a
  circle's tail, or a core over 3 km, lost Ogrodzieniec or Jasna Góra.

**A town stop as it is stored** (`20261230T144124Z-multi-day`). Nowy Sącz, 60 min, is a position;
its five sights are in a note and in the checklist, not at the stop. The recorded places
hold all five, three of them within 300 m of the town's point and the castle and its tower
about 435 m from it, with some 50 more within 2 km, most of them unnamed memorials, shrines
and artworks.

**What the prefetch is worth** (offline, 2026-12-31, December's 15 runs with a prefetch).

- *The geosearch is most of the wait.* Over 32 calls whose fetches are timed, 881 s in all;
  the summaries and websites were done after 130 s. A call without it would take a median of 3.5 s
  against 20. Of 226 searches 24 found an article, 32 failed. Eight of those 24 became
  stops, four places: Pałac Pieszyce, Przełęcz Wilcza, Okiennik (Podzamcze) and Milicz
  Wąskotorowy; for the first two the article says little more than the name.
- *The summaries are cheap and thin.* 686 fetched, a median of 0.24 s each. 157 were of
  places in a brief, 156 of places the planner named to the rider. By a rough word test, 177 of
  the 269 different ones hold no date, age, style or superlative, only what the place is and
  where. Their use is what D-80 measured: they settle what a place is (149 of 212 sights in
  the briefs), so research spends its lookups on hours.
- *What confirms a place.* An article that OpenStreetMap links for the place settles that it exists
  (`identity`), by code. One the geosearch found settles nothing: OpenStreetMap does not
  link it, so the worker still has to confirm the place.
- *Decided 2027-01-01:* the geosearch is kept, earlier and cached (task 9). Proposed and not agreed: summaries and
  websites kept; whether an article's whole introduction says more than its summary, compared
  on ten known sights, 10 requests to Wikipedia.
- *The websites are the most used.* 110 fetched of 135 tried, a median of 0.4 s; workers
  cited 35, against 58 of the 686 summaries. Two of 153 took over 5 s.

**The quoted-line pilot.** Neither worker definition asks for a quoted line today. At least 50 of the
273 sources in December's runs say they were read through a summary of the page, so a
"quoted" line may be the summary's wording and not the page's. A quote settles nothing
until it is checked against the page's own text.

## Settled by the owner (2026-12-31)

1. **The limits on our requests to the open services are in scope, all seven proposals**
   of the engineering note, which no slice held (14). The design refines them. They bear
   on 1, 2 and 8, which all send requests: 60 for the bench alone.
2. **The three notes of v2.md's category 5 that the approved list left out are in scope**
   (13, 15, 16). The design refines them; 13 is since dropped (11 below).
3. **One slice or two is decided once the design is complete**, from its tasks. For that
   decision: 16 items (17 with slice 16's closing run) are many for a slice meant to be
   small; one closing run can show 1 to 7 together; and if 8 needs the background form, that part changes how the planner
   runs the first steps, so it is the likeliest to stand alone.
4. **A place across water moves to V3 with the router** (v3.md § *A routed detour*), as the
   use case it solves; not a main goal of this version. It was to be marked, not priced.
5. **The name of a place the rider asks for may be sent** (1): to OpenStreetMap and Wikipedia
   services to find it, and to web search to research it. Only the name and the area near
   the route, never the rider's whole sentence, never a private address or a person's name.
   Each lookup is recorded in the run. Wikipedia first, then OpenStreetMap (changed by the
   owner on 2027-01-01, task 4); two that fit are asked about; the name is escaped. D-19 and README's table of
   what is shared change with the code. *Why:* a place's name is not critical to privacy,
   and README already says what is shared. *Rejected:* fetching every named sight near the
   route and matching here.
6. **A cluster's order stays; the rider is asked** (4). There is no objective order where
   preferences decide. With no answer, today's first place stands. Looked at again only if
   it becomes an issue. *Rejected:* the number of Wikipedia languages; heritage weighted; no
   distance inside a cluster (§ *What is already known*).
7. **A planner may suggest time in a dense area** (5), and it enters the plan only when the
   rider takes it. D-83, whose window time comes from the rider only, says so in a line.
8. **The query's structure is benchmarked first** (8), then the order: a first group of
   overnight, settlement, food, supplies and attraction, two queries at a time unless a
   combined form makes that needless; then `natural`, `rest` and what the request asks for
   besides, one at a time in the background. Sights are in the first group so a sight the
   rider names is known before the first split; food and shops because the proposal tells
   them for each night's area.
9. **One query at a time while the server is busy** (8), as the default. What reads as busy
   is the design's.
10. **A second server is asked only where the first has failed after its retries** (8).
    *Rejected:* rotating between them, which splits the cache and shows each route to more
    parties. README names the second one with the code.
11. **Item 13 is dropped**: no bridging of a kilometre between dense stretches. That clusters are
    good enough as they are no longer holds (31).
12. **One slice to start** (3 above): split only if the tasks show the need.
13. **A town stop shows a list of places** (5, 6, 7), begun with real examples such as Nowy Sącz
    and adjusted from what they show.
14. **No daily cap on requests** (14). The task came from a script of ours that sent without
    control or limit; a real run spaces its calls by itself, and a chosen figure would mostly
    be wrong for one. The limits are for ad hoc scripts. What is built is reassessed.
15. **Breaks are planned only when discovery is complete** (8), both groups. The exception is
    a kind of place asked for later.
16. **The second server is `overpass.private.coffee`** (8; 10 above).
17. **The city is named by the addresses** (2), where several places agree; no boundary query.
18. **Limits without caps** (14; 14 above). In a run, a service's "wait" holds every request to it,
    not only the refused one. A missing contact is warned about. For ad hoc lookups there is a
    ready script, so that a faulty one of our own is not the easiest way: it prints what it
    would send, sends only with a flag, stops at the second refusal, resumes, and uses the
    package's connection and pace.
19. **While the second group is out** (8): the first split shows days and nights, its finish times
    approximate; a lake or peak not found yet is "still searching"; a failed second group is
    said and does not hold the plan; an early answer waits, and the rider is told; a kind asked
    for later moves no agreed break without the rider's yes.
20. **A cluster is shown as its top ten in ranked order**, each with its Wikipedia line where it has
    one, none marked as the planner's pick (4).
21. **Small ones agreed**: a long reason names its three fullest stretches and totals the rest (17);
    `query-places` by id, near a point, and with coordinates, without tag counts, cache age or
    an offset filter (16); a query printed unsent (15); 5 s for websites, 10 s for Wikipedia (9);
    a refusal or a timeout is a busy server, slowness alone is not (8); expected differences
    written before each task and one replay at the end (12).
22. **Each task lists the planner instructions it changes, and nothing else in them changes.**
    Several agreed points change what the planner says (4, 8).
23. **The second server is tried with the pilot before it is adopted** (8; 16 above), and small,
    changing queries go between the benchmark's timed ones.
24. **The first group is asked for right after `new-run`, before the request is read and saved** (8),
    by the skill, so the terminal and the page both gain. Today the search waits for the saved
    request where the rider names several days, since that is what adds `overnight`: 43, 35 and
    24 s after the rider's message in the last three multi-day runs; about 10 s is expected.
    - *Core:* `find-places-along-route` takes which group to ask for; the first holds `overnight`
      with no request saved. D-84's first pass changes with it.
    - *Skill and procedure:* step 0 starts the first group at once, then the second; the rule to
      save the request first where several days are named goes. For a trip the rider clearly
      says is one day, `overnight` is left out. What the request adds (`extra_categories`) is
      fetched once it is saved, as now.
    - *Page:* nothing, it runs the same skill. *Rejected:* its server starting the search, a second
      path for about 10 s more. *Left out for now:* starting when the file is chosen, which
      sends the route before the rider submits.
25. **A stop's list of places** (5, 6, 7): agreed in shape; the layout waits for the build (§ *Places
    inside a stop*).
26. **The city rule of task 3**: the town most addresses within 1.5 km give, by two at least, also
    where the town's map point is in the pass but too far off (2027-01-01, in place of 1 km).
27. **A dense area is a cluster** (5), in place of today's density figures (2027-01-01; 31, 32).
28. **One slice** (12 above).
29. **No second server** (8), after its pilot; 10, 16 and 23 above no longer hold.
30. **The owner drives the closing run**, three days on `multi-day-alt`, discovery not from the
    cache. The quoted-line pilot (11) stays, done last.
31. **A cluster is a dense core of named sights** (4, 5; 2027-01-01; task 12), measured on the ground
    and not along the track, with no limit on its width: a large historic centre is one cluster.
    The order between picks and inside a cluster stays (6). 700 m and 6 sights are starting
    values, checked by replays and sweeps; 500 m at first, until Częstochowa split.
32. **The cluster is what the rider is offered**, its ranked places listed for the rider to pick from
    (4, 5). *Rejected:* suggesting the fullest 1 km circle in it, a guess at the rider's interests
    and one more number without a ground.
33. **What the rider's answer on a cluster's places does** (5; 2027-01-01). The places picked are
    researched as the rider's, today's first only where it is among them; a place named from
    beyond the ten is a pick too. «None of these» leaves the cluster out of that day's research with
    a note, and declines no place. No answer: today's first is researched (6).

## The query benchmark

`scripts/measure/bench_plan_forms.py`, tested offline in
`tests/scripts/test_bench_plan_forms.py`; the pilot was sent on 2026-12-31. Its docstring holds the
forms, the order and what stops it. It prints its queries unless given `--send`.

| Session | Compares | Areas of 50 km | Requests | Spread over |
|---|---|---:|---:|---:|
| `pilot` | today's way with three combined forms | 2 | 26 | 30 min |
| `full-1`, `full-2`, at different times of day | today's way with `set` and `broad` | 4 each | 44 each, 43 small between | 75 min each |

- **Pilot.** A form is dropped where it loses a place, does not finish a query, or is not
  faster than today's in each area. None left: the structure stays, and two at once is next.
- **The pilot's result** (2026-12-31, 15:15 to 15:44 UTC; all 26 answered, no place lost). Seconds
  for both groups, one measurement each:

  | Form | jura-1 | dunajec-1 | Of today's time | |
  |---|---:|---:|---:|---|
  | `today` | 74.2 | 61.7 | 1.00 | |
  | `union` | 78.7 | 55.9 | 0.99 | dropped: slower in jura-1 |
  | `set` | 21.2 | 49.3 | 0.52 | kept |
  | `broad` | 45.6 | 43.1 | 0.65 | kept; 2 to 3.5 times the data |

  Each kept form is the faster in one area, so the pilot does not choose between them. `set`
  gained 5 places over today's and `broad` the same number, to be read by eye.
- **Between two timed requests** a small one asks for one kind of place on 5 km no session covers,
  another stretch and kind each time, so the server's last work for us is never the area
  timed next. It cannot empty the server's memory. The first pilot ran without them.
- **The second server's pilot**, `overpass.private.coffee`, sent on 2026-12-31 with them: 26
  timed and 25 small. Also to be read there: how fresh its map data is (`osm_base`), since a
  forum post says some of its machines lag.
  *First try, 16:01 to 16:03 UTC:* one answer in 13.5 s, its data two minutes old, then two HTTP 504
  within 0.1 s each, one of them for a small query, so it stopped after three requests.
  The status page read free.
  *Resumed once, 16:23 to 16:25 UTC:* stopped again. In all six requests, two answered and four
  refused with HTTP 504 in 0.1 s, small and large queries alike. The two answers came from data
  two minutes old and a week old, so more than one machine answers and one lags. Not asked again.
  *Recommended:* no second server in this slice (task 8); looked at again if runs show the first
  one failing.
- **The first full session's result** (2026-12-31, 16:06 to 17:19 UTC; all 44 answered, no place
  lost, 1 to 15 more in an area). Seconds for both groups:

  | Form | barycz-1 | dunajec-2 | jura-2 | sudety | Of today's time | |
  |---|---:|---:|---:|---:|---:|---|
  | `today` | 86.4 | 50.1 | 39.0 | 75.2 | 1.00 | |
  | `set` | 37.8 | 78.7 | 60.3 | 26.8 | 0.81 | over the mark, still compared |
  | `broad` | 13.3 | 70.7 | 58.5 | 27.9 | 0.68 | within it, barely |

  *Not clear-cut* (the owner's reading too), so nothing is chosen on it: each combined form is
  faster in two areas and slower in the other two, one measurement each.
  *The order goes with it in every area.* Where `today` went first (barycz-1, sudety) the combined forms
  took 0.15 to 0.44 of its time; where a combined form went first (dunajec-2, jura-2) they took 1.41
  to 1.57. The small queries between do not remove it. The session is balanced, two areas each way,
  but its totals mix first and later visits, and a rider's new track is always a first visit.
- **First visits only**, pilot included: three areas for `today` (jura-1, barycz-1, sudety),
  three for a combined form (`broad` in dunajec-1 and dunajec-2, `set` in jura-2). Different areas, so
  an indication, not a verdict. Mean seconds per 50 km, the range in brackets:

  | | First group | Second group |
  |---|---:|---:|
  | `today` | 62 (57 to 66) | 17 (14 to 20) |
  | combined | 27 (24 to 30) | 31 (19 to 43) |

  Combining seems to help the first group and to slow the second; the next sessions test it.
- **How near a planning run it is.** December's live discoveries took 57, 69 and 61 s per 50 km
  for the first group on three multi-day tracks, and 22 on one evening (2026-12-26): the benchmark's
  62 is near the usual day. Their second group took 18, 38 and 28, and 12 that evening: the
  benchmark's 17 is low. Not tested: a combined request in a run covers about 100 km, twice the
  benchmark's, and a run sends its requests back to back.
- **The expected effect on a new track of 150 to 190 km**, calculated, and its combined rows only as
  good as the first-visit figures above: December's seconds, the
  first group times 0.44 (27 of 62), and 83 s for the planner's own work (the closing run, with
  the maps cached). From the rider's message to the night options:

  | | Usual day | The fast evening |
  |---|---:|---:|
  | Today, all seven kinds first | 5:15 to 8:05 | 3:05 |
  | Only the first group waited for | 4:20 to 5:45 | 2:30 |
  | And that group combined | 2:40 to 3:15 | 1:55 |
  | And the search started early (decision 24, 15 to 35 s) | 2:05 to 3:00 | 1:20 to 1:40 |
- **Whole routes** (owner, 2026-12-31: a separate test, representative of a real route).
  `route-1` and `route-2` ask as a planning run does: two whole tracks (190 and 181 km), one request
  straight after another, none between. One track is asked today's way, the other with its first
  group as `broad` and its second as today; the next sitting swaps them. 11 requests each. No pass mark.
- **The whole routes' result** (2026-12-31, 17:32 to 17:35 and 17:45 to 17:51 UTC, ten minutes
  apart on the owner's word; all 22 answered, no place lost, the same map data). Seconds:

  | Track | Sitting | First group as | First group | Second group, the same queries in both |
  |---|---|---|---:|---:|
  | 190 km | `route-1` | `today` | 84.8 | 31.1 |
  | 181 km | `route-1` | `broad` | 25.0 | 26.3 |
  | 190 km | `route-2` | `broad` | 97.0 | 81.2 |
  | 181 km | `route-2` | `today` | 101.0 | 72.4 |

  *The server was 2.6 to 2.8 times slower ten minutes later*, by the second group's identical queries,
  and a repeat visit did not make up for it. Against that, `broad` took 0.44 of today's time on the 190 km
  track and 0.68 on the 181 km one, about 0.55 together; unadjusted it was the slower on the first.
  Two tracks, once each way: an indication.
  *Requests over 100 km finish*, in 60 s at most. `broad` brought 2.6 to 7.1 MB for the first group
  against 0.9 to 1.6: one request 4.8 MB, 22,554 elements.
  *With 0.55 in place of the 0.44 used in the table above*, a usual day's combined row is
  3:00 to 3:45, and 2:25 to 3:30 with the early start.
- **What `broad`'s extra data holds** (the owner's question, 2026-12-31; read from the first group's
  answers on the two whole tracks). 73% and 59% of the download is of no kind the package knows:
  parking, benches, bicycle stands, bins. The useful part is small, and any form can ask for it
  by name, so it is no reason to choose `broad`. The form is chosen on speed and reliability.
  What only `broad` gives breaks a tie: a later question near the track (a pharmacy, a
  bicycle shop) answered without a new search. The useful kinds are in v3.md § *Places and data*.
- **The second day** (2027-01-01, from 07:51 to 09:34 UTC; no refusal, no timeout, no place lost). Sent
  in the owner's order, `route-1`, `full-2`, `route-2`, ten minutes between, not the planned one.
  *`full-2`*, seconds for both groups:

  | Form | barycz-2 | dunajec-3 | jura-3 | trzebnica | Of today's time | Both sessions |
  |---|---:|---:|---:|---:|---:|---|
  | `today` | 46.2 | 44.7 | 54.8 | 68.6 | 1.00 | |
  | `set` | 26.1 | 26.1 | 26.8 | 20.1 | 0.46 | fails: 0.81 in `full-1` |
  | `broad` | 26.3 | 15.9 | 34.5 | 22.0 | 0.46 | passes: 0.68 and 0.46 |

  *What weakens it.* `route-1` had asked for dunajec-3 and jura-3 shortly before, and those are the two
  areas where a combined form went first. In `full-1` such areas were the ones combining lost (1.41 to
  1.57); here it won them, which the warm-up may explain. The other two had `today` first.
  *The whole routes*, seconds:

  | Track | Sitting | First group as | First group | Second group |
  |---|---|---|---:|---:|
  | 190 km | `route-1` | `today` | 131.1 | 21.9 |
  | 181 km | `route-1` | `broad` | 29.4 | 19.4 |
  | 190 km | `route-2` | `broad` | 58.9 | 99.2 |
  | 181 km | `route-2` | `today` | 139.6 | 29.7 |

  `broad` took 0.45 and 0.21 of today's time for the first group, unadjusted, though on the 190 km
  track it went in the slower sitting. Over both days 210 s against 457, 0.46. The sittings were about
  95 minutes apart, and the second group slowed 4.5 and 1.5 times between them, too unevenly to adjust by.
- **Both groups as `broad`, with the package's own command** (2027-01-01, 09:43 to 10:09 UTC, no cache;
  the owner's request). Seconds of the queries, no category failed:

  | Track | Sitting | Form | First group | Second group |
  |---|---|---|---:|---:|
  | 181 km | 1 | `broad` | 64.5 | 94.2 |
  | 190 km | 1 | `exact` | 93.7 | 38.6 |
  | 181 km | 2 | `exact` | 259.8 | 94.7 |
  | 190 km | 2 | `broad` | 155.0 | 115.6 |

  Over both tracks `broad` took 0.62 of exact's time for the first group (219.5 against 353.5) and 1.57
  for the second (209.8 against 133.3). The server was slower in the second sitting, so a single
  track says little: each form had it once. One exact query needed a second attempt.
  *The smoke track, `multi-day-short`* (153 km, 10:09 to 10:19 UTC, one sitting, the forms alternating):
  first group `broad` 82.9 s, `exact` 184.8; second 99.1 and 102.6. Over the three tracks 0.56 and 1.31.
  It supports `broad` for the first group and `exact` for the second.
  These answers are kept with their times in `.cache/bench/timed/multi-day-short`, for
  `--recorded-delays`; replayed, each search took what it had live, to 0.1 s.
- **`full-2` keeps `set`** (owner, 2026-12-31), so both full sessions compare the same forms.
- **Full.** v2.md's marks, fixed 2026-12-13: the same places, no timeout, at most 0.7 of
  today's time in both sessions.
- **Read by eye:** a form's extra places (ways and relations whose centre is past the kind's
  own rectangles), and whether time falls with the visits to an area.
- **After it:** two queries at once, a test of its own on the form kept.

## Places inside a stop: the proposed shape

Proposed 2026-12-31, for the owner. It serves 5, 6 and 7 with one field.

**Today** (`20261230T144124Z-multi-day`). «1 h sightseeing in Nowy Sącz: castle ruins, Smiths' Tower,
…» resolves to a position. The five sights are in the request line and in a copied checklist,
so the stop's own row can say nothing of them. What is missing is small: `resolve-stops`
already lists the sights beside the stop with their ids (`considered`): all five here, and three of
Stary Sącz's four, the market square not among them. Research
is kept per place id.

**The shape.** A stop's reading, its candidate and its planned stop gain `places`: a list of
`{ref, called, name}`, in the order the rider agreed. `ref` is the place's OpenStreetMap id in the pass,
`null` for a place the map does not hold. `called` is what the rider's line calls it, in the
language they write in; `name` is the map's own, the one on the signs. Nothing else is stored.

A stop that is itself a place gains the same `called` beside its `name` (owner, 2026-12-31). Its
`name` stays what code joins on, a checklist item's `stop` included; `called` is only shown.

- *Who fills it.* The planner, from the rider's line, as it maps every line today. Code
  refuses a `ref` the pass does not hold, and writes the `name` of one it does. The planner gives
  `called`, translating the map's name where the rider gave no word of their own.
- *What the report shows* is read from the merged research by `ref` when it is written, as for a
  stop's own place: what the place is, hours, price, length of a visit, or «not
  researched». Not copied into the plan, where it would go stale (D-16).
- *Time.* The stop's minutes are the whole block's. The places take none and add no detour.
  Where research gives lengths of visits, they are shown beside the block's time.
- *An old plan* reads as having no list.

**The three uses.**

| Item | The stop | Its `places` |
|---|---|---|
| 7 | Nowy Sącz, 60 min, a position | the five sights the rider agreed |
| 6 | the park in Żmigród, 40 min, a place | the palace ruins inside it, whose research holds the 1.5 to 2 hours and the paid tower |
| 5 | «time in the old town of …», an area: its `dense_area` (task 7's *Built* says why not `span`) | the places the rider picks, or none |

**How it reads**, written as code would from what research stored in three recorded runs. Each
line is the finding's own: its `hours`, else its `access`, then `visit_minutes`. Of 199 sights
researched in December's runs 111 have such a line, 104 characters in the median, 186 at most.
The worker's notes run to several sentences and stay out.

> **13:15 Nowy Sącz**, sightseeing, 60 min (`20261230T144124Z-multi-day`)
> - Castle ruins (Ruiny Zamku Królewskiego w Nowym Sączu): Ruins stand in a city park and can be walked round; fencing for tower works is reported, undated, so the current entry is unsettled *(not verified)*
> - Smiths' Tower (Baszta Kowalska): Ruins open to visitors at all hours, free of charge; the tower's interior and its hours are not stated *(not verified)*
> - Lutheran church (Kościół Ewangelicko-Augsburski Przemienienia Pańskiego): Visits possible by booking a date with the parish office; no entry fee; no opening hours stated
> - Old town hall ruins (Ruiny Starego Ratusza): not researched
> - Gothic House (Dom Gotycki Muzeum Okręgowe): no access or hours found

> **14:42 Park in Żmigród**, 40 min (`20261230T112847Z-multi-day-short`; its report says «Researched for this date: nothing found»)
> - Castle ruins (Zamek w Żmigrodzie): Park and ruins admitted free; tower interior paid (no price given); a visit takes 90 min or more *(not verified)*

> **14:41 Świdnica**, walk after the ride, 60 min (`20261230T154923Z-single-day`; its report gives neither's hours)
> - Church of Peace (Kościół Pokoju w Świdnicy): Sat 15 May 09:00-18:00; paid visits (18 zl adults); a visit takes 40 min
> - Cathedral (Katedra św. Stanisława i św. Wacława w Świdnicy): Sat 15 May 10:00-17:45, none during Mass

They show what the hand-written example hid. A phone number is only in the worker's notes, so
calling the Gothic House stays a checklist item. The Żmigród visit is longer than its stop, which the
rider now sees. A block whose line names no place, as Świdnica's, has a list only where the
planner fills it with what the rider agreed in the chat.

**Where it stands in the report**, tried on a copy of `20261230T144124Z-multi-day`'s page (2026-12-31;
proposed, the layout is settled when it is built):

- *The day's table* keeps one row a stop: «Sightseeing in Nowy Sącz: 5 places», with «below» under
  *Research*. No new column: the table is already wider than a phone.
- *What research found for the day's stops*, the list that is there today, gains the stop with its
  arrival and minutes, and its places nested under it.
- *Preparation and verification* keeps only what is to be done: day 2's items go from 10 to 3.
- *Both names are shown* (owner, 2026-12-31), the rider's first: «**Castle ruins** (Ruiny Zamku
  Królewskiego w Nowym Sączu)». Once where they are the same or the map has none.
  Also for a stop that is itself a place, in the day's table, in this list and in the
  checklist. A name that needs no translation, a shop's or a restaurant's, is shown once. What
  the map and the height profile have room for is seen when it is built.
- *A place with no hours and no access* still says what it is, where research or its
  Wikipedia line does: «**Szekler Gate** (Brama Szeklerska): standing wooden gate on St Kinga Square, a gift from Hungary; no
  access or hours found». Without this the move from the checklist loses it.

**Rejected.**

- *Each sight a stop of no minutes*: nine rows for two town blocks, each with a detour counted.
- *Everything within a radius of the stop*: at Nowy Sącz 300 m misses the castle and its tower
  (about 435 m) and takes in memorials nobody asked for.
- *The findings stored at the stop*: two copies, and the older one is wrong after the next
  research.
- *Text in the stop's note*, as today: no page can lay it out and no check can read it.

## Tasks

Proposed 2026-12-31, for the owner, in build order. *Instructions* are the skill and procedure lines a
task changes; nothing else in them changes. *Differences* are what the closing replay may
show, claimed before the task is built. Size: S one place in the code, M several,
L a stored shape or a new command with every reader of it.

**1. Requests held back, and a ready lookup script** (14, 9; M)

- *Core.* A service's "wait" holds every request to it, not the refused one alone. Websites time out
  after 5 s, Wikipedia after 10. A missing `GPX_TO_TRIP_CONTACT` is one warning a run.
- *Script.* `scripts/inspect/look_up.py`: places by id or name, or a file of them, against
  Wikipedia or Overpass. Prints the count by service and kind; sends with `--send`; stops at the
  second refusal; the same command resumes; uses the package's connection and pace. The `dev`
  skill's commands list it. `record_responses.py` moves to the same connection.
- *Done when.* Unit tests with a stand-in server show the shared wait and the stop. A repository
  test fails on a script that opens a connection of its own.
- *Differences:* none. *Instructions:* none. *Decisions:* D-80b, D-11.
- *Built* (the shared wait and the timeouts before; the rest 2027-01-01, 1.7.2). Nothing was sent to
  any service to build or test it.
  - *The warning* is `contact_missing`, from the first call of a run that asks a server; a replay or an
    all-cached search gives none. A new issue code, yet a patch, by the owner's rule of 2026-12-30.
  - *One way for scripts to ask*, `gpx_to_trip_tools.asking`: one pace for a whole call, ended by the
    second refusal, or by a wait over 15 s. `look_up.py` and `record_responses.py --pages` both use it.
    The core gained a `pace` to pass to `prefetch_all`, and `paced_get` made public.
  - *`record_responses.py --pages`* prints how many it will ask for. It no longer writes a Wikimedia
    refusal as a page's answer, and exits 2 with pages left.
  - *`bench_endpoints.py`* read the status page on a connection of its own; it uses the package's now.
  - *The repository test* (`tests/repo/test_connections.py`) lets one file through, `smoke_web.py`, which
    asks the web UI it started on this machine. It reads imports, so a program inside a string is not seen.
  - *Checked:* the suite; the 16 scenarios against `9a54792`, no difference; `look_up.py` printed unsent
    on `20261230T144124Z-multi-day`. Not seen: a live lookup, and the warning in a live run.
  - *Seen, not built:* `test_two_replays_of_one_version_answer_alike` fails on a busy machine. The
    prefetch's message holds its seconds, and «0.1 s» against «0.0 s» reads as a difference.

**2. Three small fixes** (17, 15, 16; S)

- *Core.* A long reason names its three fullest stretches and totals the rest. `find-places-along-route`
  prints its queries unsent with an option. `query-places` finds by id and near a point, and
  shows coordinates.
- *Done when.* The strict expected failure passes, its marker removed; each new option has a unit
  test, and the unsent one a test that nothing is sent.
- *Differences:* the shortened reason, on long tracks. *Instructions:* the two `query-places` forms.

**3. The city a track enters** (2; M)

Designed and agreed by the owner on 2027-01-01.

- *The rule.* A stop or a stretch is called by its map point, as today. Where it has none, by the
  town that most addresses within 1.5 km give, where at least two give it and no other town ties.
  Spellings count together (Krakow, Kraków), the commonest shown.
- *Core.* Worked out where a label is needed, from the addresses the pass already holds: no stored
  shape, since a town without a map object has no id to store. Read by the label of a stop and of
  a stretch, by a rider's line naming a town (its position the middle one of the town's addresses
  where no kilometre is given), by the stop's sources (the places whose addresses were used), and
  by the map's name for a day's end. A name only: which shops belong to it stays as D-83 has it.
- *Nights keep their names.* A pin takes the first area of its name (`pins.resolve_day_end`), so an
  area at km 0 to 2 called Nowy Targ would take a night meant for the one at km 4 to 5.
- *Done when.* Unit tests: a tie, one address, two spellings, a map point before addresses. On the
  recorded runs the stops in Kraków and both tracks' ends are named, and a line naming Kraków
  resolves. In the replay only an empty label gains a name; no night, break or time moves.
- *Differences:* empty labels of stops and stretches that gain a town. *Instructions:* none.
  *Decisions:* D-83.
- *Measured on 13 recorded runs*, 255 stops at a point: 221 have a map point's name. Of the 34 without,
  19 gain one at 1.5 km and 14 at 1 km. Five of the 19 are of a town whose map point is in the pass but too
  far off (Bielawa), so a name is not required to be missing from it. One rider's line was
  refused for it: Kraków, `20261221T143734Z-multi-day-alt`.
- *Tried on the five tracks' recorded answers*, 300 m to 1.5 km. At 300 and 500 m Wrocław has one
  address and is missed. At 1.5 km the names missing from the pass are Kraków, Zawiercie, Wrocław,
  Rudno, Hucisko, Maniowy and Zgłobice. Not checked against the cities' boundaries.

- *Built 2027-01-01*, as designed (`settlements.majority_town` and its readers; D-83). Replayed over
  the 16 scenarios against `65c3e8e`: 14 differ, and every changed label was empty before. No
  night, stop position or time moves. Follows from it, not claimed in the design: stretches of one
  name are grouped, so a town's listed stretch can grow (Nowy Targ from km 3 to km 0, Bielawa
  to km 41) and Kraków joins a day's list. Found while building: a town with a map point takes
  only the stretches its point lies in, or the shops counted in it would have changed.
  *Open:* a worker's brief still gives the nearest map point as the search term (`brief._near`).

**4. A place the rider names** (1; L)

Designed with the owner on 2027-01-01, who approved a new version of the pass, a place by its
article, geosearch where it helps, the check by coordinate, only the whole name as a match, and
Wikipedia before the map. The rule and its reasons are D-123.

- **Built** (2027-01-01, core 1.10.0: the command `look-up-place`, its documents and issue codes, and a
  place reference that may be `wikipedia/<page id>`). The web UI is unchanged.
  - *Seen.* On recorded answers, «Okiennik Wielki» on `multi-day-alt`: its line is unresolved, the
    lookup adds the rock at km 76.2, 544 m off the track, and the same reading then matches it; it is a
    stop of every variant, ranked first as the rider's, and briefed with «Okiennik Skarżycki» as a
    lead. A dry run takes two made-up places, one known by its article and one a map object of no known
    kind, on to the report and its pages. The 16 scenarios differ from 1.9.0 in one reworded sentence, the
    `limitations` of a prefetched source.
  - *Measured*, three live requests, none refused. Wikipedia by name 0.3 s; the map by name along
    189 km, asked together with the area around the article, 34.5 s; that area alone 7.2 s, 20 objects.
  - *Found while building.* Sources were attached by category, so every attraction would have cited each
    lookup. A looked-up place now cites its own, and no other place cites it (`sources_of`).
  - *Decided while building.* The lookup is refused while only the first group is in. A place looked up
    is never set aside as a minor kind. `--ref` takes an option from what the earlier lookup kept.
  - *Readers' grep:* `osm_type|OSM reference|OpenStreetMap|openstreetmap.org` over `src/ web/server/src
    scripts/ .claude/skills/plan-trip`, and `osm_type|way/|osm-|source_ids` over `tools/ tests/helpers`.
    Reworded: the merge's note on an identity the prefetch settled, the prefetch's source, three field
    descriptions. Changed: the eight readers of a place's sources. Sound as they are: the joins by type
    and id, the grader, and the recorder, which reads discovery's own queries and so leaves a lookup's
    answers out of a recording.
  - *Not seen:* the planner deciding to look a name up, asking between several, and a worker
    researching a place by its article; the closing run shows them. Geosearch has met no live answer.
  - *Tool candidates*, for slice 18: `look_up.py` by partial name, near a coordinate, and with the
    seconds taken (2 scratch scripts); one reader over all recorded runs (4); trying changed code on a
    copy of a run with the network off (3 trials); a kept live answer, a lookup's included, turned into a
    recording (1); two passes of one run compared (1); `replay_versions.py` run over the scenarios in
    parallel (twice by hand, 90 s).

**12. A cluster is a dense core of named sights** (4, 5; M)

- *Core.* `find_clusters` (D-78a) works on the named sights the cut kept. A sight is core when at least
  6 of them, itself included, are within 700 m. Core sights within 700 m of each other are one
  cluster, and a sight within 700 m of a core one is its edge, which extends it no further. A place
  is in one cluster at most. 6 is the six sights that fill an hour (D-27); 700 m is a starting
  value (§ *What is already known*, *How a cluster is cut*).
- *With it.* A position the rider names lifts the cluster the track passes a member of within that
  distance, the nearest to get to of several, since two can overlap along the track. The counts
  per kilometre behind the clusters leave the ranking.
- *Done when.* Unit tests: sights on both sides of the track kilometres apart are not one cluster, a
  thin tail is left out, an edge does not extend. On the recorded days the figures of the table
  above come out of the built code. The 16 scenarios replayed, each difference read. The closing
  run's clusters are judged by name.
- *Differences:* clusters, the picks they move, and what is researched and prefetched with them.
  *Instructions:* none. *Decisions:* D-78a. Before 5.
- **Built** (2027-01-01, core 1.8.0 at 500 m: a stored ranking loses fields and `rank-candidates` its
  counts; 700 m with task 5 in 1.9.0).
  - *Decided while building.* A stop at a position has a kilometre and no point, so "nearest on the
    ground" is along the track, then out to the member. A cluster's id is its representative's ref, as
    two can share their kilometres. A ranking stored before is still read, its counts dropped (D-48).
  - *Replayed.* All 16 scenarios run to the end, 15 as recorded; `route-1-research-faults` expected 26
    carried pages and now has 22, as fewer are fetched. No stop, time or day of any plan moved. What
    differs: rankings, the pages fetched, source ids, a report's source list and its page counts.
  - *Fixtures.* 31 stand-ins authored for pages no recorded run fetched, nothing sent, a geosearch
    among them answering "none" and one Wikidata id "no article", which nobody checked. Five worker
    results cite the same pages by their new ids. The baselines are not rewritten (task 11).
  - *On recorded runs*, the positions riders named, at 700 m: Olkusz gains its cluster in one run, a
    5-minute break after a climb gains a hill's and two lose theirs, and Milicz loses its own (11
    places, too far apart). A meal at Kraków's edge lifts a fort's 7 places, not 85. Szczawnica lifts
    a group of hills, as before.
  - *At 700 m* the table's figures come out of the built code. The 16 scenarios replay as recorded and
    no stop, time or day of any plan moved against 1.8.0. 19 stand-ins authored, 13 of the first 31
    removed as no scenario asks for them, nothing sent.
  - *Readers' grep:* `cluster_bins|ClusterBin|CLUSTER_FACTOR|cluster_factor|cluster_threshold` over
    `src/ tools/ scripts/ tests/ docs/`: the ranking's own modules, `cli/short.py`, two test builders.
    The dev page counts clusters only and is unchanged.
  - *Not seen:* a live run.
  - *Tool candidates:* authoring the stand-ins a replay lacks (once, 31 pages; by hand it is a replay
    per page), and mapping a fixture's cited page ids by address after the picks change (once, two
    scenarios). Both for slice 18.

**5. A cluster's places shown as equals** (4; S)

- *Core.* `query-ranking` gives a cluster's first ten places in ranked order, each with its
  Wikipedia line where the prefetch has one, and how many more there are.
- *Done when.* On `multi-day-alt` the answer holds Zamek Ogrodzieniec and the chapel together. In the
  closing run the rider is asked which interest them.
- *Differences:* that answer. *Instructions:* show the list without a pick, ask, and do what
  § *Settled by the owner*, 33 says with the answer. *Decisions:* D-78.
- **Built** (2027-01-01, core 1.9.0: in `rank-candidates` and `query-ranking`, `cluster_places` and
  `cluster_more` replace `summary_tier` and `name_only`; a stored ranking loses `summary_tier`).
  - *Seen.* On `multi-day-alt`'s day 2, the chapel's entry holds nine places, itself first and Zamek
    Ogrodzieniec second, none more; a scenario test holds it. The 16 scenarios, as in task 12's record.
  - *Decided while building.* A place the rider picked in a cluster is asked about itself: only the
    first place's brief says it stands for a cluster. A cluster the rider picked from counts as taken,
    so the next sight down is no departure. A place the rider named before is neither shown nor counted.
    A shown place without an article is not searched for near its point.
  - *Seen in the data, not changed:* Ogrodzieniec's nine hold one hotel twice, mapped as two objects.
  - *Readers' grep:* `summary_tier|name_only` over `src/ tools/ scripts/ tests/`: the shim for older
    rankings and its test. `run_stats.py` counts the shown places instead. The dev page reads neither.
  - *Not seen:* a planner offering a cluster this way, and a rider's answer, which the closing run shows.

**6. Places inside a stop, and both names** (6, 7; L)

- *Core.* The shape above, through the reading, the candidate, the planned stop, the report, the rider
  page, the web page, the dev page and `grade_run.py`. `called` on a stop that is itself a place.
- *Done when.* In replays with the readings given `places`, Nowy Sącz and Stary Sącz list their nine sights with
  what research found, and Żmigród's park tells the 1.5 to 2 hours and the paid tower. A unit
  test refuses a `ref` outside the pass. `multi-day`'s stop at km 78.7 reads «Fort remains (Relikty
  drewniano-ziemnego założenia obronnego)» in the table and the checklist, and Biedronka once. The
  pages are checked by eye.
- *Differences:* none in the scenarios as recorded; those two only where readings carry `places`.
  *Instructions:* fill `places` and `called` from the rider's line; no checklist item that only lists a sight.
  *Decisions:* D-83, D-16.
- **Built** (2027-01-01, core 1.10.1, web UI 0.1.11). A patch though a reading, a candidate and a planned
  stop gain optional fields and `stop_place_not_in_pass` a case: a document without them is unchanged.
  - *Seen.* On copies of the two runs, their readings given `places` and `called`: Stary Sącz lists four places
    and Nowy Sącz five, each with its finding or that there is none; «Fort remains (Relikty …)» is in the
    table, the research and the checklist, and Biedronka has one name. Żmigród's park tells the paid tower
    and no longer says nothing was found. The rider pages at 375 px were read by eye: nothing past the edge.
    The 16 scenarios against 72585621: no document or response differs. A dry-run case takes two places, one
    the map lacks, and a rider's word from the readings to the report, its page and the checklist.
  - *Missed: Żmigród's 1.5 to 2 hours.* The report says «a visit takes 90 min». `visit_minutes` holds one
    number, and the worker put the range, «90 is the lower bound», in its notes, which stay out of the
    report. Saying «or more» for every figure would be untrue where a source gave a plain one. It needs a
    visit's upper figure, or «at least», in the claim and in the worker's instructions: no task has it.
  - *Decided while building.* The table marks a stop «*(5 places)*» after its name, in italics as «*(after the
    ride)*» is: as «: 5 places» it read as part of the name, and a checklist item copying it was refused. A
    place searched for in vain says «researched, nothing found», apart from «not researched». A Wikipedia line
    is used only where research gives no hours, access or identity, and is marked; it is in the article's
    language. A place the request declines is refused inside a stop too. An unnamed map place takes the
    rider's word as its name. Another place added to a line keeps the decision made for that line.
  - *Decision entries* (`decision_counts.py`): D-83 83 lines to 100, D-16 75 to 82, both over the budget of
    75. D-83's rule is restated in its twelve lines, with one new paragraph under *Detail*.
  - *Readers' grep:* `\.alternatives\b|stop\.name\b|row\.name\b|planned_stop_name|shown_name` over `src/ tools/src
    scripts/ web/server/src tests/helpers`. Changed: the day view, the report's content and Markdown, the web
    map, the dev page, and the grader, which now checks each place's `ref`. Sound as they are: the joins on a
    stop's name in `assemble`, the checks, `variants`, `stops.fit` and `stops.backups`, since `name` stays the
    map's. The maps and height profiles number the stops and name none.
  - *Seen, not built:* `_rider_stops` (`ranking/cut.py`) does not lift a stop's places as the rider's own
    picks, so a sight listed in a block is researched only where it is picked otherwise. Settled in task 7.
  - *Not seen:* a planner filling `places` and `called`, and leaving sights out of the checklist. The closing run.
  - *Tool candidates*, for slice 18: a recorded run's last steps replayed on a copy with changed readings (a
    scratch script, several times), the same as task 4's trial on a copy; `replay_versions.py --jobs`, by hand again;
    several parts of a page's screenshots side by side in one picture (`pages.py`; twice).

**7. Time in a dense area** (5; M)

- *Core.* A day's clusters (task 12) are its dense areas, each given with its town, km, count and ranked
  places (32). Taken by the rider, one becomes a stop with its `span`, the rider's minutes, and
  `places` where they pick some. Which comes first where a day has several: to be designed.
- *Done when.* A replay turns one into a stop; in the closing run the planner suggests at least one
  where the day has any, and none enters the plan unasked.
- *Differences:* the new field of that answer. *Instructions:* it may be suggested beside single
  sights, minutes always asked. *Decisions:* D-83. After 12 and 6.
- **Built** (2027-01-01, core 1.10.2). A patch, as task 6 was: a reading, a candidate, a planned stop and a
  ranking's cluster gain optional fields, and a document without them is unchanged. By the letter of the
  self-review's rule a changed shape is a minor.
  - *Seen.* On a copy of `20261230T144124Z-multi-day`, its readings changed: «Sightseeing in Stary Sącz», 30 min,
    and «Sightseeing in Nowy Sącz *(2 places)*», 60 min, each with its area's 7 sights and stretch, the
    ride out to the nearest sight priced (4.3 and 0.4 min), and the two picked sights ranked as the rider's.
    Every step and the plan's validation passed. The rider page was read by eye: nothing past the edge at
    375 px. A new dry-run case, `time-in-a-dense-area`, takes one from the offer to the report.
  - *Seen in the replay.* The 16 scenarios against dad39147: no plan, stop or time differs. A ranking's
    cluster has its `settlement`, `rank-candidates` gives `cluster_area`, and the message of
    `stop_decision_carried_across_edit` names `dense_area`.
  - *Which comes first: the ranking's own order.* Over December's recorded runs it puts Częstochowa, Bardo,
    Stary Sącz and Nowy Sącz near the top, and trenches and groups of hills low. By count, 38 caves would come
    before the castle's town at Ogrodzieniec.
  - *Decided while building.* The stop has a `dense_area`, not a `span`: a span is a stretch of the track, and
    an area may lie to one side with no length along it (Rożnów, first on its day; Stary Sącz is 681 m off,
    Czchów 982 m). One id serves the offer, the pricing and the reading: its sight nearest the track, where
    the rider turns off. Its town is the settlement at least six of its sights are near, and a group of hills
    has none. A line's area is read over the whole pass, so where a night cuts one it may count more than the
    day's offer did (Olkusz: 11 and 12 against 9 and 10). A stop's `places` are lifted as the rider's own
    picks, which settles what task 6 left.
  - *Decision entries* (`decision_counts.py`): D-83 100 lines to 111, over the budget of 75; D-78 and D-78a
    about as they were (66 and 57).
  - *Readers' grep:* `StopSpan\b|\.span\b|area_km|\.resolution\b` over `src/ web/server/src tools/src scripts/
    tests/helpers`. Changed: `variants`, whose `area_km` also comes from a dense area. Sound as they are: the
    checks and the plan's model, which take a position to claim nothing, and the area breaks' readers.
  - *Not seen:* a planner suggesting an area, asking its minutes and adding none unasked. The closing run.
  - *Seen, not built:* the spare-time fill and the towns' extents still use D-27's density windows, a
    separate measure from these areas.
  - *Tool candidates*, for slice 18: a recorded run's last steps replayed on a copy with changed readings,
    needed again as in tasks 4 and 6; the clusters of every recorded run listed by day, with town, count and
    distance (a scratch script, several times); screenshots side by side, again; `replay_versions.py --jobs`, again.

**8. A faster first proposal** (8; L)

- *Core.* Two groups (§ *Settled by the owner*, 8). The first is asked right after `new-run` (24). A
  refusal or a timeout means one query at a time for the rest of that discovery. No second
  server.
- *The query's form* is the benchmark's: the one that passes both full sessions, else today's
  queries, two at a time.
- *Skill.* The split shown as days and nights, finish times approximate; breaks only when both
  groups are in; «still searching» for a lake or a peak not yet found; a failed second group said,
  not waited for.
- *Done when.* The same places as today's queries on the recorded tracks. Unit tests for the order,
  the busy server and the failed group. The closing run reports the time from `new-run` to the
  first `propose-stages`, less time only waiting for the rider, beside the 3 min. A miss is
  reported and holds nothing open.
- *Differences:* recorded queries change, so the scenarios' answers are matched again; the
  places do not. *Instructions:* steps 0 and 3 of the skill, § 3 of the procedure.
  *Decisions:* D-11, D-24, D-84.
- *Waits for* the second full session: until then the queries stay as they are, since they are its
  baseline.
- *Built* (2027-01-01). `find-places-along-route` takes `--query-form mixed|exact|broad` and
  `--first-group`. The default is `mixed`, `broad` for the first group and `exact` for the rest (owner,
  2027-01-01). Step 0 of the skill starts the first group
  right after `new-run`, then the second in the background; a ride said to be one day is one search.
  - *What the code holds to, not only the instructions:* on a first-group pass the days and nights
    are offered and no variant is (`breaks_still_searching`), and a line not matched yet is said to
    be still searched (`stops_still_searching`). Once the second is in, an empty `apply-change` draft
    matches and proposes again. A rider who names every night at the start, as the smoke scenario
    does, sees the days first and the breaks after.
  - *Checked:* on the smoke track's recorded answers the two groups give the same outline and the
    same variants as one search; the 16 scenarios show no difference, since they search once.
  - *The default's replay* (16 scenarios against 1.6.1): no place, stop or time differs. `multi-day-short`
    and `route-1`, with those built on it, run on `mixed`; the recorded answers of the others are exact, and they
    ask for it. What differs is bookkeeping: the form in a pass's row, fewer query files, two source
    records for a kind asked in two parts, and no count of first-group places outside the searched
    rectangles, which a broad request cannot tell from an outline centred there.
  - *The recorded answers:* `broad` ones for `single-day` and `multi-day-short` are made from the exact
    ones by `scripts/testing/broad_recordings.py`, with nothing sent. `single-day` has no answer for
    places to stay, so none with them.
  - *A failure costs more:* a first-group request the server refuses after every retry leaves all five
    kinds unknown, where an exact one left one. None was lost in the trials.
  - *One query at a time* after a refusal was the behaviour already: queries go one after another.
  - *The page* names every kind of a `broad` request (web UI 0.1.10).
- *The live smoke run* (2027-01-01 10:50 UTC, 1.7.0 at cb72238, `multi-day-short`, `~/gpx-trial-17`; closed,
  reliable, $4.24, 873 s, 10 rider messages). Seconds from the rider's message, beside the three live runs before:

  | | 2026-12-17 | 2026-12-26 | 2026-12-27 | 2027-01-01 |
  |---|---:|---:|---:|---:|
  | The search starts | 24 | 36 | 27 | 7 |
  | All queries, their time added | 224 | 104 | 116 | 120 |
  | The search ends | 248 | 141 | 143 | 136 |
  | The planner has the days | 268 | 165 | 160 | 94 |
  | The rider is shown the days | 332 | 365 | 345 | 108 |
  | The rider is shown day 1 with its stops | 332 | 365 | 459 | 263 |

  The days reach the rider within the 3 min aimed at, said to be approximate; breaks waited for the second
  group, 41 s later. The whole search is no shorter: the gain is the order and the early start. One run.
  *Two slips of the planner's.* The opening (45 s) said only that the search was running, with no
  read-back. And plan v2 and v3 were saved with no new export (`export_is_of_the_accepted_plan` fails); the
  days' kilometres had not changed. The second has nothing to do with this task.
  *Both mended* (2027-01-01, 1.7.1; owner: «go ahead with both fixes»). The skill's step 0 says what ends
  the turn while the search runs: the opening, never only that the search is running. Step 10's list for a
  revision had left the export out, and now names it; `close-run --status complete` is refused
  (`export_of_another_plan`) while the newest export is not of the newest plan. Refused, not warned after:
  a closed run takes no export (D-47). The next run tried both.
- *The second live smoke run* (2027-01-01 11:27 UTC, 1.7.1 at 5a14e68, `multi-day-short`, `~/gpx-trial-17-close`;
  closed, reliable, $3.76, 798 s, 9 rider messages; every label and property met, one property skipped as
  not applicable). Each of the three plan versions was exported, and the close went through.
  *Slower on the map server's side*: the queries took 194 s against 120 s, the search ended at 213 s (136),
  the rider was shown the days at 138 s (108) and day 1 with its stops at 348 s (263).
  *The opening failed again*, at 39 s, the skill's new wording in place. In both runs the planner's read-back
  is in the transcript, just before its next call, as the only readable thinking block of the session (61 and
  63 others are empty), and never reached the rider; its last message then went on as if it had been said.
  On 2026-12-27 the read-back was the turn's last message, and arrived. So the likely cause is its place
  before a call, not the wording; why it is stored so is not known (Claude Code 2.1.358, 2.1.357 before).
  *Step 0 changed for it* (owner: «go ahead with the step 0 change»): while the search runs, the opening is the
  turn's last message, no call after it. Seen to work in the next run, once.
- *The third live smoke run, both groups broad* (2027-01-01 11:54 UTC, 9a54792 with the default form set to
  `broad` in the trial folder alone, `~/gpx-trial-17-broad`; closed, reliable, $3.37, 919 s, 5 rider messages).
  The opening reached the rider, at 38 s, with every value read back.

  | Seconds of query | 1.7.0, mixed | 1.7.1, mixed | both broad |
  |---|---:|---:|---:|
  | First group, the same queries in all three | 65 | 100 | 44 |
  | Second group | 55 | 95 | 42 |
  | Second over first | 0.84 | 0.95 | 0.94 |

  Beside the server's speed that hour the second group gained nothing, as the trial found on this track. The
  places are the same 1023 in all three runs; the second group's answers were 188 KB against 110 KB. The
  rider was shown the days at 86 s, which is the first group's speed, not the form's.
  *Two labels missed, neither by the query*: `day-2-starts-at-10` and `day-1-untouched`. The rider model
  accepted before its last turning point was due, so day 2's later start was never asked for, and day 1
  changed by the fill it asked for after the first saved plan. That came of the planner's order: told that
  food and supplies were its pick, it saved a plan (463 s) before showing any day with its stops (486 s).
- *How its effect is measured.* A live smoke run starts with an empty cache, so the earlier live
  ones on `multi-day-short` are a baseline (owner, 2027-01-01): from `new-run` to discovery's end
  242 s (2026-12-17), 138 s (2026-12-26) and 138 s (2026-12-27), of which 224, 105 and 116 s searching.
  The probes ask the exact queries just before, in every live run, which can only favour the exact
  form. `--network recorded --recorded-delays` is the other measure: each map answer held back for
  as long as the server took, so two versions meet the same server.

**9. The geosearch: earlier, in the background, and cached** (10; M)

Designed with the owner on 2027-01-01. The top 12 and the choice of alternatives stay as they are; what
changes is when a sight without a link is searched for, and that an answer is kept.

- *Core.*
  1. **The cache.** Wikipedia's raw answer to a geosearch, with the time it was fetched, in the local cache
     beside the map server's (`response_cache.py`, whose rules it takes), for 7 days. A failure is never
     stored. The name rule judges the answer afresh at each reading, so a better rule mends an old match.
     A run copies each answer it uses, with the time it was first fetched.
  2. **The early search, in the background.** The top 12 without a link first, then their alternatives: of
     the whole route on a single day, once the map search is complete; of day 1 of the leading outline on a
     longer trip, once the outline is saved. It writes to the cache and never to the run. Later days need
     none: they are prefetched while day 1 is discussed.
  3. **The prefetch, once a variant is selected.** It reads the cache, searches for the top 12 still missing,
     a refused one again, and ends with them. The alternatives still missing go on in the background, and
     the planner goes on meanwhile.
  4. **Before the sights are suggested**, the planner reads the ranking again. Where that day's batch is
     still running it waits for the batch to end: each search ends in an answer or a failure, so the wait
     does too. An alternative then reads as found, no article, or failed, and a failed one is never said to
     have no article. An article found adds a description; it moves no rank (D-80c).
  5. **The research plan**, when saved, searches for a chosen place still missing, as today.
  6. **One pace for every command** (§ *The shared pace*, below).
- *The shared pace* (owner, 2027-01-01: shared files now, a process with a queue in V3, v3.md § *One process for
  the requests to open services*). D-80b's figures do not change; they hold across the commands of every
  run in the folder, where each command keeps its own today. This is engineering.md's «One budget a machine».
  - *Where.* Small files beside the runs, next to the map server's cache. No process is started.
  - *What is shared.* One geosearch at a time, 1 s apart: a lock held while one is sent, and when the last one
    ended. Three requests in flight: three locks, one taken by each request. 200 a minute: the recent
    starts. A refusal's wait: until when every command waits.
  - *Who goes first.* A search the planner waits for: the top 12, a place chosen for research,
    `look-up-place`. While a command has one to make, the early search and the alternatives send none. One
    already sent is not interrupted, so the planner's waits at most its timeout, 10 s.
  - *No place searched twice.* A command reads the cache again once it has its turn, before it sends.
  - *When it fails.* A command that dies releases its locks. Files that cannot be read or written, or a system
    without these locks (Windows), leave each command its own pace as today, with a warning; no
    planning step fails for it. A wait longer than the service asked for, as after a clock change, is dropped.
  - *One seam.* `prefetch.pace` stays the only thing asked for a turn, and a request gains one property,
    whether the planner waits for it. What decides the order behind it can then be replaced.
  - *Not in it.* The map server and the websites, recorded answers (a replay keeps its order), and the
    development scripts, which keep the pace of `asking`.
  - *Seen in the runs.* Commands overlap already: 8 of 48 calls with searches, in three runs of several days.
    Refused while overlapping 17 of 54 attempts, alone 95 of 260, so this is for Wikimedia's guidance and
    promises no fewer refusals.
- *Done when.*
  - Unit tests: a cached answer is used within 7 days and not after; a failure is not stored; the name rule is
    applied to a cached answer; the run's copy keeps the first fetch's time.
  - Two real processes against a server of the test's own: the spacing, three in flight, the shared wait, the
    planner's search first, a place both want sent once, and one process killed while the other goes on.
  - A dry run where an early search is refused: the prefetch searches again and the plan is made.
  - A replay with the cache empty gives the same articles as today, in a fixed order.
  - In the closing run: how long the prefetch waits (about 30 s today; the aim is under 10); how many
    alternatives have an answer when the planner first reads them; how many early searches no day used.
- *Differences:* when a search is made, and `cached_at` on one the cache answered. No rank, no article
  and no source: an article's summary is fetched in each run. *Instructions:* starting the early search, and reading the ranking again before the sights are
  suggested. *Decisions:* D-80 and D-80a to D-80c, and the rule against a cache across runs (D-06d).
- *Evidence*, from December's runs, nothing sent but the five requests named last.
  - *What is searched for.* 234 searches in 13 runs, 18 a run: 14 for alternatives, 2 for the top 12, 2 for
    places already chosen. With pauses and retries each takes about 5 s, a median of 72 s a run.
  - *Alternatives are seldom used, and an article helps.* Of 229 in nine runs, 20 were researched and 13
    became stops. Five of the seven places with an article found early and then researched were
    suggested after it was found (Pałac Pieszyce in four runs, Skały Grodzieckie); the rider had named the
    other two. So they are searched for still, and nobody waits at first.
  - *When.* The prefetch starts about 8 s after the selection, so starting there gains nothing. It starts
    about 4 minutes after the first map search ends, and the suggestions come about a minute after it ends.
  - *What to search for early*, ranked again by today's code over nine runs, sights without a link only:

    | Searched early | Searches | Needed later | Of all needed |
    |---|---|---|---|
    | a single day, the whole route (2 runs) | 18 | 18 | 18 of 18 |
    | several days, the whole route's top 12 (7 runs) | 12 | 10 | 10 of 119 |
    | several days, each day of the outline | 126 | 102 | 102 of 119 |
    | several days, day 1 of the outline | 49 | 40 | 40 of 48, day 1's |

  - *The cache.* Kept 7 days it would have cut the 234 searches to 179, kept 30 days to 126. These runs repeat
    a few tracks: a new track gains nothing on its first run but the early search's answers.
- *Rejected.* Dropping the geosearch, or making it only for places chosen for research: an article is part of
  why a place is suggested. The whole route's top 12 on a longer trip, and every day of the outline: the table.
  Keeping the match in place of the answer: a wrong one would stay.
- *Put off until the closing run is read: a search by area.* One request lists up to 500 articles within
  10 km, so four cover a track of 65 km. Of five sent on 2027-01-01 two answered, in 1.5 and 2.1 s, and three were
  refused as busy. The two gave what the searches by place had given for all nine places in reach, and
  matched 19 of 147 sights without a link, most of them hills and at least one wrongly. Open: how often
  it is refused, and whether a city holds more than 500.
- *Seen, not built:* the rider's stops take their ranks before the spread, so 68 of 250 stretches that hold
  sights had none among the top 12. No task has it.
- **Built** (2027-01-01, core 1.11.0: the options `--part` and `--early`, `article_search`, `cached_at`, and the
  issue codes `pace_not_shared` and `early_search_too_soon`).
  - *The cache.* `response_cache.FileCache` with one age for every entry, in `.cache/wikipedia/` beside the runs. A
    geosearch's record gains `cached_at`, left out where no cache answered. Off in a replay (D-100).
  - *Decided while building.* An article's summary is still fetched in each run: it is the source the report
    cites, and takes 0.25 s. `look-up-place`'s own search near a point is not kept: its area is another.
  - *Readers of a search with no attempts:* `run_stats` counted it as made, and `extract_scenario` left it out of
    a recording, so its replay would have asked for an answer not there. Both changed. The dev page, the
    record's totals and the recorder are sound as they are.
  - *The shared pace.* A new module, `shared_pace`, behind `prefetch.pace`; its files are in
    `.cache/wikimedia/`. `prefetch-references`, `save-research-plan` and `look-up-place` use it, all as
    commands the planner waits for; in the background are `--part alternatives` and `--early`.
  - *Shown by* real processes against a server of the test's own: one search at a time, the interval between
    them, the planner's first, a place both want sent once, a killed command holding no other back. With the
    priority taken out, and with the second look in the cache taken out, its test fails.
  - *Decided while building.* Whether the planner waits is said once for a command, not for each request: a
    command is one or the other. `look-up-place`'s search near a point now keeps the searches' interval, which
    it did not. A search refused as busy holds every command's searches, as it held its own command's.
    The warning is a new code, `pace_not_shared`.
  - *The split.* `prefetch-references --part picks` and `--part alternatives`; without `--part`, both in one call
    as before, so no scenario changes. `picks` is all but the alternatives without a link. `query-ranking` gains
    `article_search` on each place and alternative: `found`, `none`, `failed`, or null where no search has ended.
  - *Decided while building.* Both parts start at once, not the second after the first as point 3 reads: the
    shared pace already puts the picks' searches first, and the planner is spared a turn. The alternatives' cached
    answers are then read by their own part. The procedure gains one clause: a look-up that failed is told
    as not looked up.
  - *Found while building: two prefetches ending together could take one number* and overwrite each other's files.
    Since numbers exist; none of the runs held shows it, though two calls once ended 0.03 s apart. A prefetch now
    takes its number and writes under a lock on the run's folder (`Run.numbered_alone`); its test fails without it.
  - *Shown by* a recorded day of `multi-day`: the two parts hold the pages, searches and lines one call holds, and
    an alternative refused reads `failed` until a later call is answered. Replayed against HEAD, no difference.
  - *Readers of a prefetch's record* (`grep -rn "prefetch-references\|first_line" src tools web tests`): each reads every
    record of the run, so two in place of one change none.
  - *To watch in the closing run.* Over several days the picks of every day go before any day's alternatives, so day
    1's suggestions wait for those too, about 2 searches a day.
  - *The early search.* `prefetch-references --early` ranks the likely day 1 (`steps.ranking.likely_first_day`),
    unwritten, and searches for its sights without a link into the cache alone. The planner starts it once, when
    the map search and the outline are both in. Refused before that (`early_search_too_soon`); in a replay it
    searches for nothing.
  - *Measured while building*, nine runs ranked again offline, searches for day 1 of a longer trip, 48 needed:

    | Outline | Map search | Searches | Needed later |
    |---|---|---|---|
    | the first shown | whole | 46 | 37 |
    | the first shown | first part only | 65 | 34 |
    | the one settled | whole | 48 | 48 |
    | the one settled | first part only | 64 | 41 |

    So it waits for the whole map search. Of several day counts the leading line is the first that meets
    the hard limits; two of the runs offered more than one, and in one of them it was the wrong count, with no search made.
  - *Shown by* the same recorded day, answered as by a server with the cache on: after an early search answered,
    the prefetch sends no search; after one refused, it sends them again; both times the run holds what it holds
    today. That stands for *Done when*'s dry run: the steps after the prefetch read only what it holds.
  - *Replayed against `455ec526`*, the commit before this task: no document or response of the 16 scenarios differs.
    None of them calls `query-ranking`, so `article_search` is shown by its tests alone.
  - *Where it may gain little:* in the last run of December the nights were pinned 5 seconds after the map search
    ended, and the prefetch was logged 33 seconds after it.
  - *Not seen:* a live answer taken from the cache, two live commands at one pace, and a planner running the early
    search and the two parts. The closing run.
  - *Tool candidates:* none.
- *Built with task 5:* only the places of a cluster the rider is shown are fetched, one without an article not
  at all, with its unit test.

**10. The quoted line** (11; S)

- One sentence in the worker definitions asks for the line that settles a claim. Three trials on
  each of two cases, about $1.10.
- *Done when.* Counted: quotes found in the page's own text, quotes only in its summary, and the
  added cost. The figures say whether pages need keeping. Kept only if the quotes hold.
- Last before the closing run. *Needs* the owner's go.
- **Built** (2027-01-01; no version moves, no package changes). The rule stays: D-124.
  - *The sentence* is in `research-worker.md`, once, not in the two definitions: it holds for every
    worker. It has the fetch asked for the line, since a fetch answers only what it was asked. A
    prefetched page gets no quote: the run keeps its text.
  - *The count* is `scripts/measure/quote_check.py`: each quote in the page's own text, only in what the
    worker read, nowhere, or unknown where the page cannot be read.
  - *The trials* (owner: «go, run the nine sights trials»): `sights-constant`, six with the sentence, three
    without, side by side at f7f2b015, $1.44; then four pages asked for once. `~/gpx-trial-17-quotes-with-1`,
    `-with-2` and `-without`.

    | | With (6) | Without (3) |
    |---|---:|---:|
    | Quotes | 33 | 0 |
    | of them in the page's own text | 32 | |
    | Sources an answered claim cites, and how many carry a quote | 16, 10 | 9, 0 |
    | Output tokens, min / median / max | 35.3k / 38.4k / 43.3k | 34.3k / 36.5k / 41.7k |
    | Cost of a trial, median | $0.15 | $0.15 |

    The one not in the page had lost a word («jest»). The mark was 9 in 10, set before the trials.
  - *What a quote misses.* Of the twelve hours the trials confirmed for the two sights with an operator's page,
    eight have their line quoted. One trial quoted nothing, though it says it quoted a line; one quoted the
    April to October line for a November ride, and said the November one was not quoted. Its hours were right.
  - *Whether pages need keeping:* not for the quotes to be true. A third of these hours still have no line to
    check, so the question stays in v3.md, with this figure.
  - *Services were not tried.* In December's trials that case's answers rested on one Facebook page, and in the
    transcript read it gave its title alone. It needs a case with a readable page.
  - *The worker baselines are left as they are*, of 2026-12-07: the instructions, the contract and the briefs have
    changed since, so a set is compared with one of the same day.
  - *Readers of `claim`*, by grep for `.claim` and `["claim"]` over `src/`, `tools/`, `scripts/`, `web/`
    and `tests/helpers/`: none reads a source's; every hit is a claim's own name.
  - *Tool candidates:* none.

**11. Claims, the replay and the closing run** (12; M)

- Each task's *Differences* checked in one replay of all scenarios against `a971ffa`: none
  unclaimed, every claim seen.
- *The replay* (2027-01-01, the working tree against `a971ffa`): all 16 scenarios run to the end in both. In no plan
  and no proposed day does a kilometre, a minute, a night or an arrival differ. What differs is what tasks 2, 3, 4,
  5, 7, 8 and 12 claimed or recorded. Every town label that changed was empty before. One effect had not been
  written down: a search of `route-1`'s track warns `places_outside_radius` twice, not four times, put down to
  task 8's fewer queries; the places are the same. Not shown: `cached_at`, as a replay has no cache (9).
- *The smoke run before it* (2027-01-01 19:25 UTC, 1.11.0 at f7f2b015 with D-124's line, `multi-day-short`,
  `~/gpx-trial-17-final`; closed, reliable, $4.04, 744 s, 8 rider messages). Every property met but one not
  applicable. The opening reached the rider, read back. The rider was shown the days at 134 s and day 1 with its
  stops at 269 s (138 and 348 s in the second run of the day, 108 and 263 s in the first).
  - *The alternatives were never looked up.* The planner ran `--part picks` for both days and `--part alternatives`
    for neither, though the skill says to start both at once; 20 alternatives kept `article_search` null. The
    rider then asked for sights to see from outside, and the planner chose without them. Nothing false was told.
  - *The early search was left out, as the skill says:* the night was named in the opening, so the selection came
    in the turn the map search ended. This scenario cannot show it; the closing run can.
  - *The prefetch the planner waits for*, day 1's picks, took 1.6 s, with no search to make. Day 2's, in the
    background, took 15.2 s with four places searched for, one of them asked twice.
  - *The one label missed*, `milicz-item-tied`, is the label's reach: the item it met is «no shop is mapped until close
    to Milicz». The palace's own item is tied to its stop.
  - *Still not seen live:* `--early`, `--part alternatives`, a cached answer, two commands with searches at one pace.
- The owner drives three days on `multi-day-alt`, discovery not from the cache, naming Okiennik Wielki.
  Read there too: the read-back before the nights, and a rest after a climb named for it.
- **The closing run** (2027-01-02, `20270102T082147Z-multi-day-alt`, 1.11.0 at ad4e5951, the owner's, 13 rider messages,
  plan v2 accepted, 21 of 23 checks, graders 9 pass and 1 skip). Triaged by the owner the same day: five faults
  are task 13, the rest is in docs/plan/future/v2.md § *From slice 17's closing run*.

  | Task | What the run showed | Outcome |
  |---|---|---|
  | 1. Requests held back | No request refused | not exercised |
  | 2. Three small fixes | `query-places --ref` and `--at-km` used; no over-long reason, no unsent query | partial |
  | 3. The city a track enters | «Meal in Kraków» resolves at km 189.2 | met |
  | 4. A place the rider names | Okiennik Wielki found in 7.5 s at km 76.2, researched, planned | met |
  | 5. A cluster's places as equals | Podzamcze's group shown together, but asked which to check, not which interest them | partial |
  | 6. Places inside a stop | Żarki 2 and Kraków 6, each with its findings; Olkusz none (task 13) | partial |
  | 7. Time in a dense area | Suggested on day 1, none added unasked; not on day 2, where a group ranked 4th | partial |
  | 8. A faster first proposal | The nights at 128 s, against 3 min; the first group live (91 s) | met |
  | 9. The geosearch | Day 1's picks 2.7 s, its alternatives 8.7 s; none from the cache, the early search's day wrong (task 13) | partial |
  | 10. The quoted line | Most fetched pages have one; several lost their Polish letters. Not checked against the pages | partial |
  | 12. A cluster is a dense core | Five town groups right; «38 places, km 92–107» is no place for an hour | partial |

  - *Not from the cache* held for the first group alone: `rest` and `natural` were answers of 2026-12-14, so the
    second group's live time is not shown. The nights need only the first.
  - *Beside slice 16's closing run* (same track, 13 messages, its searches cached): 111 turns against 141, 8.5 a
    message against 10.8; $6.17 against $7.22, the planner's $0.46 a message against $0.54; median wait 87 s against
    86; 52 min 39 s in all against 58 min 42 s, the difference idle time. One run a side shows no trend.
  - *Both of slice 16's skill lines were seen*: the read-back first, at 51 s, and each rest named for its climb.

**13. The closing run's five faults** (owner, 2027-01-02; S each)

- **a. Sightseeing time in a town has no sights in the report.** «Post ride attractions 1h» in Olkusz was read as the
  town, with no `places`, though the ranking held an Olkusz group of 9 sights; the stop shows «—». The skill fills
  `places` only with sights a rider names. *Build:* the skill and the procedure tie such time to the town's group and
  offer its places in the same message; code flags a town sightseeing stop with none; where the rider picks none, the
  report shows the group's first few, marked on the map and not researched (owner, 2027-01-02).
- **b. A place set aside is answered as held.** `look-up-place` said the pass holds the Dragon statue, an artwork set
  aside (D-84), and `save-research-plan` then refused it: 4 more calls. *Build:* the answer says it is set aside and
  which kind to ask for.
- **c. Two castles «not for a date».** A worker looked for both on the day and found nothing; the report said they were
  not researched for it. `research_done_for` counts fruitless searches only where a place has no finding, and the
  prefetch's identity is one. *Test:* a strict expected failure in `tests/unit/test_research_done_for.py`.
- **d. A source's title is a page's menu**, some 700 characters: every `<title>` is joined, 37 on that page, one an
  icon. *Test:* a strict expected failure in `tests/unit/test_prefetch_page.py`.
- **e. The early search took the wrong outline**: day 1 of the two-day line (km 0–92), where three days were recommended
  and chosen. Task 9 had measured this risk.
- *Done when.* Each has its test, the two expected failures pass, and a replay of all scenarios differs in nothing
  unclaimed.
- **Built** (2027-01-02, core 1.11.1, a patch by the owner's rule of 2026-12-30: one new issue code, `stop_without_places`,
  information, and one optional key, `set_aside`, in `look-up-place`'s options).
  - *a.* The issue comes with the reading and names the group's figures and first five sights; the skill and the
    procedure offer them with the day. The report lists the same five under the stop, each with what is known of it.
    Over the recorded plans that still read, eight more stops gain a list, Świdnica, Bardo, Nowy Sącz and Olkusz among them.
  - *Decided while building a.* The town's group is its largest. It is information, not a warning, since picking none
    is an answer. It comes back with every later reading, so the skill says to ask once.
  - *b.* The outcome stays `held`, since a stop can be read to such a place.
  - *c.* The prefetch's finding no longer hides a worker's searches. Such a stop reads «Research done for this date», not
    «nothing found», since its article was.
  - *d.* The first title outside a drawing.
  - *e.* The first line that meets the hard limits and misses no preference: in the five recorded runs that offered several day
    counts it is the one the rider took, where the old rule was right in two. No option was needed.
  - *Replayed against `ad4e5951`*, 16 scenarios, all run to the end in both. No plan, proposed day or figure differs.
    The differences: the new issue, the lists in the reports of 12 scenarios, the register's rows for the
    sources those lists cite, and Olsztyn castle's date in `multi-day-alt` (c).
  - *Cases added:* resolve 8, report 1, the likely line 5, the lookup 2, the page's title 2, the research date 1, and a
    dry run, `sights-in-a-town-none-picked`.
  - *Readers' grep* (`researched_stops(|claim_lines(|ResearchedStop(|.dense_area|.nothing_found|likely_first_day|
    area_holding|_Head(` over `src`, `tools`, `scripts`, `web` and `tests/helpers`): the report alone reads the stop's list and
    `nothing_found`; `variants` reads a planned stop's own area, which is unchanged; no script reads any.
  - *Only a driven run shows* the planner offering the sights, and the early search used.
  - *Tool candidates:* the scenarios replayed six at a time, a script again (`--jobs N`, already a candidate for
    slice 18); the lines of a replay counted over all scenarios, by hand (also there).

**What can start before the benchmark ends:** 1, 2, 3 and 5, then 4, 6 and 7. None changes a
query it times. Tasks 1 and 4 come before any batch of requests of ours.

**One slice or two.** One, recommended: only 8 depends on the benchmark, and it can be built last.
If the owner wants something released sooner, 1 to 7 stand without it.

## Open, for the owner

Nothing: task 10's trials are run.

## What needs the owner's go

| What | Size |
|---|---|
| The query benchmark, live | the pilot, 26 Overpass requests, given; two full sessions of 44 timed and 43 small, given; two whole-route sittings of 11, sent, and the same two again on 2027-01-01, given |
| The pilot's trials | given and run 2027-01-01: nine sights trials, $1.44, and four pages |
| A smoke run on `multi-day-short` before the closing run | given 2027-01-01, up to about $4.25 |
| A recorded answer for Okiennik Wielki | sent 2027-01-01, three requests, all recorded |
| The closing run | a 3-day trip on `multi-day-alt`, driven by the owner; run 2027-01-02 |

## Decisions it touches

To be amended, not worked around: D-19 (the rider's words), D-78 with D-78a (the
ranking and its clusters), D-80 with its lettered entries (the prefetch), D-83 (settlements, and time in a
dense area), D-11 (a busy server), D-84 (what the first pass holds), and D-24 if the query form changes.

## What it deliberately leaves out

- **Where breaks fall, a stop's length, a stop serving several needs**, two places side
  by side priced as one detour: slice 22.
- **Code choosing the next step**: slice 19.
- **A radius by town size, a spread by a shallow research pass, research as small tasks,
  facts kept across trips**: V3.
- **A routed detour, and places across a river or lake**: V3 (v3.md § *A routed detour*).
- **Development tools**: slice 18 holds its candidates; this slice builds only what
  the bench and the closing replay need.
