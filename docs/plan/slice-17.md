# Slice 17 — places and faster discovery

**Status: in design (2026-12-31).** The scope is the owner's of
2026-12-30, moved here from docs/plan/future/v2.md § *The slices*, widened on
2026-12-31 (§ *Settled by the owner*). Slice 16 closed on 2026-12-31.

**To pick up, on 2027-01-01: send the second full session of the query benchmark.** The owner's
go is given (2026-12-31). The first went out on 2026-12-31 from about 17:10 local time, so send
this one at another time of day, the morning say. It takes 75 minutes, 44 timed queries and 43 small:

```bash
uv run python scripts/measure/bench_plan_forms.py --session full-2 --form set --form broad --minutes 75 --send --out .cache/bench/full-2
uv run python scripts/measure/bench_plan_forms.py --report .cache/bench/full-1 .cache/bench/full-2
```

Exit 3 means refused twice: the same command later sends the rest. `full-2` asks other stretches
than `full-1`, so the server has not just answered them. A form passes with the same places, no
timeout and at most 0.7 of today's time in both sessions.

**Then:** the second server's pilot (§ *The query benchmark*); § *Draft tasks* rewritten as the
final tasks. The geosearch is decided before its task is built (§ *What is already known*,
*What the prefetch is worth*). Read § *Settled by the owner* first. Each item's evidence is
still where its row names it, most of it in v2.md, and moves here at the design.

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
| 8 | The query's structure benchmarked, then the kinds the first proposal needs asked first and the rest in the background; a second server where the first fails; the search started before the request is saved | L | the wait for the first proposal on a new track; unproven until the benchmark runs | the pass marks are not changed after a run | § *The query benchmark*; § *Settled by the owner*, 8 to 10; *Discovery: one query for several categories* |
| 9 | A shorter timeout for the prefetch's websites than for Wikipedia | S | up to about 5 s less on a prefetch that meets a slow website | | *A shorter timeout for the prefetch's websites* |
| 10 | The review of the prefetch's geosearch | S | sights without an article link get the right page, with fewer refused requests | reads recorded runs, sends nothing; a change it recommends is built here only if small | *Review the prefetch's geosearch* |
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
- *The addresses already name the city* (read offline, 2026-12-31). Shops and lodgings carry
  the town of their address. Counting those within 300 m of the track:

  | Track | Named by addresses, missing among the settlements |
  |---|---|
  | `multi-day-alt` | Kraków, 16 places from km 183.5 to the end; Zawiercie, 8 from km 71.9 to 80.4; Trzebniów, 1 |
  | `multi-day` | Zgłobice, 1 |
  | `multi-day-short` | none |

  `multi-day` ends near Tarnów, not shown to be in it: 8 addresses in its last 3 km, none within 300 m
  of the track. At `single-day-alt`'s end 22 places give Wrocław and none another town.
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
- *To decide before the task is built* (owner, 2026-12-31): the geosearch out of every prefetch
  and kept on demand, as the owner leans, or dropped. Proposed and not agreed: summaries and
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
   Each lookup is recorded in the run. OpenStreetMap first, Wikipedia where it lacks the
   place; two that fit are asked about; the name is escaped. D-19 and README's table of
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
11. **Item 13 is dropped**: clusters are good enough as they are, and no way was seen to
    improve them without a loss elsewhere.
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
25. **The owner drives the closing run**, three days on `multi-day-alt`, discovery not from the
    cache. The quoted-line pilot (11) stays, done last.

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
  The status page read free. A fallback that refuses like this has to be told from a busy one.
- **Full.** v2.md's marks, fixed 2026-12-13: the same places, no timeout, at most 0.7 of
  today's time in both sessions.
- **Read by eye:** a form's extra places (ways and relations whose centre is past the kind's
  own rectangles), and whether time falls with the visits to an area.
- **After it:** two queries at once, a test of its own on the form kept.

## Draft tasks

Proposed 2026-12-31; the owner has not reviewed what each recommends. In build order:

| Task | Items |
|---|---|
| Our requests limited, a shorter website timeout | 14, 9 |
| Small fixes: the reason's length, a query shown unsent, `query-places` | 17, 15, 16 |
| A cluster's places asked about as equals | 4 |
| A place the rider names | 1 |
| The city a track enters | 2 |
| Places inside a stop | 6, 7 |
| A dense area suggested as a stop | 5 |
| A faster first proposal | 8 |
| The geosearch review, the quoted-line pilot | 10, 11 |
| Claims, the replay and the closing run | 12 |

## Open, for the design

1. *Settled:* how a named place is looked up (§ *Settled by the owner*, 5).
2. *Settled:* what stands for a cluster (the same, 6). Open: how the planner's question
   reads where a cluster holds many places.
3. *Moved to V3*: which water earns a mark.
4. *Settled:* addresses name the city (§ *Settled by the owner*, 17). Open: how many places must agree.
   Membership by boundary stays V3 (owner, 2026-12-31).
5. **What the stop stores** (5, 6, 7). All three put places inside a stop that is not a
   place itself, so one shape should serve them. The plan's shape changes, and the report,
   the rider page, the web page and the graders read it.
6. *Settled:* what reads as a busy server, and the second group (§ *Settled by the owner*, 19, 21).
7. **What the 3 min is measured from and to**, with the rider's own reply left out, so
   that a figure before and after means the same.
8. *Settled:* the request limits (the same, 18).
9. *Settled:* how far 15 and 16 go (the same, 21).
10. *Settled:* what the planner's instructions may change (the same, 22).
11. **Whether a quoted line can be trusted** (11): the pilot counts the quotes found in the
    page's own text, beside those only in its summary. Worth some design effort, a minor
    improvement if any (owner, 2026-12-31).
12. *Settled for now:* one slice (§ *Settled by the owner*, 12).

## What needs the owner's go

| What | Size |
|---|---|
| The query benchmark, live | the pilot, 26 Overpass requests, given; two full sessions of 44 timed and 43 small, given |
| The pilot's trials | about $1.10 (two worker cases, three trials each) |
| New recorded answers for `multi-day-alt` | a few requests, counted at the design |
| The closing run | a 3-day trip on `multi-day-alt`, discovery not from the cache, driven by the owner |

## Decisions it touches

To be amended, not worked around: D-19 (the rider's words), D-78 (the
ranking), D-80 with its lettered entries (the prefetch), D-83 (settlements, and time in a
dense area), D-11 (the second server), D-84 (what the first pass holds), and D-24 if the query form changes.

## What it deliberately leaves out

- **Where breaks fall, a stop's length, a stop serving several needs**, two places side
  by side priced as one detour: slice 22.
- **Code choosing the next step**: slice 19.
- **A radius by town size, a spread by a shallow research pass, research as small tasks,
  facts kept across trips**: V3.
- **A routed detour, and places across a river or lake**: V3 (v3.md § *A routed detour*).
- **Development tools**: slice 18 holds its candidates; this slice builds only what
  the bench and the closing replay need.
