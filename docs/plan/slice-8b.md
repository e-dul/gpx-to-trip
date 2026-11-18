# Slice 8b — the settlement as a label, the discovery request, and stop lines that name a town

**Status: built, closing replay done** (2026-11-18): tasks 1–16, package
0.13.0; the file leaves for docs/plan/history.md once committed. Stop placement, held here from 2026-11-17, was split out to
docs/plan/slice-8d.md on 2026-11-18 once the design was settled: the two
halves share only the services around a stop (task 7 here, read by 8d's
backups), and discovery has to land first in any case.
The settlement work's earlier parts — the natural-feature categories (slice 7d
task 13) and the area-based variant (slice 7e task 20, D-58) — are built; how
it came to be this slice is in docs/plan/history.md.

It is the one statement of the settlement work;
docs/plan/engineering.md § *A settlement is a category* keeps only the bound on
its wording.

## What the slice is for

**OpenStreetMap maps `place=city|town|village|hamlet` and nothing in this
project queries it, while two documents assume it does.** `survey`'s
docstring and docs/specification.md §3 both say the discovery pass locates
settlements; `CATEGORIES` (src/gpx_to_trip/places.py:44) has no settlement
category. A settlement is inferred from the density of the other categories'
candidates (D-27) and never found.

**And a decision may read better over a settlement than over one place inside
it**: *Srebrna Góra — three mapped food options, X, Y and Z* rather than a meal
stop committed to one café; *Bielawa* rather than km 41.2; a mapped `place=town`
naming the overnight area D-27's density already selected.

**The bound** is D-11, D-29 and L-08, stated at docs/plan/engineering.md
§ *A settlement is a category*: three mapped restaurants are three mapped
restaurants, never a promise that food will be found.

## The evidence: a rider's line names a town, and nothing can read it

- **Żabka in Świdnica** — slice 7e task 21, run
  `20261113T203317Z-single-day` (owner, 2026-11-14). "short stop 10min for
  snack in Żabka in Świdnica": `resolve-stops` matched 26 Żabkas, offered five
  from the route start, and none of the twenty in Świdnica at km 62–64.7. The
  planner went to the places file. `at_km` is the rider's own kilometre, never
  estimated (D-55), so "in Świdnica" cannot narrow the match.
- **Towns stay positions** — run `20261114T144756Z-single-day`
  (docs/plan/engineering.md § *What the Bardo–Świdnica rider run found*): the
  rider's Bardo and Świdnica walks resolved as km 0 and the track's end.
- **Lunch in Bielawa** — slice 7e task 5 (2026-11-12): until there is a
  settlement category the agent reads such a line as the facility's category
  with the town as `name`, so the category keeps a shop called *Bielawa* from
  matching, and an unresolved line's reason points here
  (`resolve._SETTLEMENT_NOTE`).
- **A kilometre that does not settle a name tie** —
  `20261118T111127Z-single-day-alt`, request v4. "Dino, km 64.7 (snack and
  resupply): 10 min", read with `at_km: 64.7`, came back unresolved: "one of 9
  places with this name". Only one Dino (way/396073834, km 64.697, 246 m off)
  is within reach of km 64.7; every other is 2.9 km of reach or more away. The
  cause (read 2026-11-18): `exact` in `resolve._resolve_one` groups the
  matches by object, the single-match branch needs exactly one object, and the
  kilometre only labels the options afterwards — the one in reach is labelled
  "one of 9 places with this name" and nothing checks that it is the only one
  in reach. D-55 says a kilometre the rider gave settles the match. Same run: a
  line resolved to an **unnamed** place gives the plan stop the line's own text
  as its name ("Viewpoint, km 42.2: 5 min").

## What procedure §6 already settles

The *time in the area* rule (docs/trip-planning/procedure.md § 6) answers three
of the design points, and nothing here decides them again:

- **The unit.** *"Allow the time against the area, name what is in it, and
  leave which of them the rider actually walks into to the rider."* A stop
  stated over a settlement is that rule with a name on the area — D-26's
  alternatives in procedure form — not a new permission.
- **The duration does not grow with the town.** The rule frames it as the
  rider's own wandering time, an hour, never a function of how much is in the
  area.
- **No hours check over a settlement**: *"an hour in a dense area does not
  depend on any one of them being open"*.

## The query cost, as the code has it

Read 2026-11-18. The cache key is one chunk's query text
(`overpass_cache.cache_key`), and that text holds every tag filter of the
category, so any change to a category's tags or radius changes every chunk's
text and re-queries the whole category. The chunk boundaries move with it:
D-24 sizes a chunk at `budget // filter_count` vertices, so one more filter on
`supplies` takes it from 84 vertices a chunk to 70 (about 93 km of thinned line
to about 78). On route 2 (96 km) every category is one or two chunks, so in
practice a category's query is the whole route. A miss costs
`find-places-along-route` 117–174 s cold (`20261116T120150Z`,
`20261116T191702Z`, the latter with 2 of 10 categories uncached) against 2–4 s
from the cache.

| Category | Radius m | Filters | Vertices a chunk | ≈ km a chunk |
| --- | --- | --- | --- | --- |
| rest | 600 | 6 | 70 | 41 |
| food | 1200 | 5 | 84 | 75 |
| supplies | 1500 | 5 | 84 | 93 |
| water | 400 | 3 | 140 | 111 |
| overnight | 4000 | 10 | 42 | 123 |
| natural | 2500 | 6 | 70 | 129 |
| attraction | 2500 | 5 | 84 | 156 |
| toilets | 600 | 1 | 420 | 251 |

## Decisions (owner, 2026-11-18)

1. **A settlement is a label, not an object.** No membership radius, no new
   reach point: a D-27 window keeps its span, its `at_km` and its reach cost.
2. **The label is span membership.** A window's label is every `place` node
   whose `at_km` falls inside its span, by rank and then route order —
   *Świdnica*, or *Pieszyce, Bielawa*. A city yields a long window, possibly
   one per category, a town a short one, two villages may share one; the
   window is the settlement's extent as the route sees it, which is why no
   radius is needed. No node inside the span, no label: the cluster stays a
   kilometre range and is never called a town. Windows of different
   categories carrying the same label are grouped under one name. Labelled:
   the D-27 windows, A-18's area breaks, and each planned stop — a stop takes
   the nearest node within the `settlement` radius (1.5 km, decision 3).
   **What is "in" a label**: for a window, the places inside its span; for a
   stop, the places within the `settlement` radius of it, ordered by detour.
   It is the reach tasks 7 and 8 use, and it needs no reach budget, so
   docs/plan/slice-8d.md's removal of D-31 leaves it as it is.
3. **One category, `settlement`**, matching `place=city|town|village|hamlet`
   with `place` kept as a tag. It is a label source, not a service: left out
   of `route_windows` and of the gap rows the way `overnight` is. Radius
   1.5 km (the `supplies` radius) as a starting figure, adjusted later.
4. **A window's time comes from the rider only**: a stop line ("an hour in
   Świdnica", decision 5) or a spare-time answer (D-68), whose typed
   destination is docs/plan/slice-8d.md's. A-16's sixty minutes stays a
   density threshold and never becomes stop time; a derived allowance would be
   a time nobody gave.
5. **A town in a stop line.** The town is a field of its own,
   `StopReading.settlement`: "Żabka in Świdnica" reads `name: Żabka,
   settlement: Świdnica`, "stop in Bielawa" reads `settlement: Bielawa` alone.
   Splitting it out of `name` in code would guess at the rider's words.
   - A line naming no facility resolves to the settlement as a position, with
     what is in it listed (procedure §6's rule): at the node's `at_km`, with
     no reach test and no detour, because the label stands for the route's
     span, not for the node.
   - A line naming a facility narrows its candidates to the town's: the places
     inside the spans labelled with that town, or, where the town has no D-27
     window, within 1.5 km of its node. A hamlet and a city take the same
     radius in that fallback; a radius per `place` rank is the alternative,
     kept in docs/plan/engineering.md § *A settlement is a category*.
6. **The query unit is a tag group, chunked as D-24 chunks.** A category is
   one or more tag groups, merged by `survey`'s deduplication; each group
   sizes its chunks from its own filter count, so a new group costs one query
   and leaves every other group's text and boundaries as they were. Chunks of
   a fixed length in kilometres are not adopted: D-24 rejected that width as
   the same limit in the wrong unit. Tiles stay later: they would be shared by
   any route over the same ground, but every run so far re-used one track.
7. **A petrol station is not in the first pass.** One with a shop is already
   in `supplies` through its `shop` tag — the Orlen at km 45.2 in
   `20261114T144756Z-single-day` was found that way, on a non-trading Sunday.
   `amenity=fuel` is a tag group fetched on demand, when a line or the rider
   names a station (decision 8).
8. **A first pass, and categories fetched on demand.**

   | Category | First pass | Reader |
   | --- | --- | --- |
   | food, supplies, rest, attraction, settlement | yes | breaks, the meal, D-27's windows, D-65's readings, the label |
   | natural | yes, for now | breaks settle on it (the pond shore at km 24.5); `resolve-stops` reads named features |
   | overnight | on demand | `stages.overnight_areas`; a single day ends at the track's end |
   | water | on demand | decision 9 |
   | toilets | on demand | nothing reads it; queried today (`20261118T111127Z`: 10 found) |
   | fuel (tag group) | on demand | a line or the rider naming a station |

   **The trigger is the request record**, never a tool flag (D-54's rule for a
   rider-owned fact): `RiderPreferences.extra_categories`, the categories the
   agent maps the rider's words onto ("water every 20 km", "toilet stops"),
   the words kept in `stated` as for `interest_categories`; and `overnight`,
   derived for any request that is not single-day. A rider who asks during the
   run gets a new request version with the category added, and
   `find-places-along-route` fetches only the categories missing from the
   current places version, writing a new version so `query-places` keeps
   reading one document. A reading that asks for one — a long combined gap on
   a hot day — needs a weather or season input that does not exist, and is
   later. **A category not searched reads as not searched, never as
   none found** (D-04): in `CategoryResult`, in a gap's
   `longest_gap_unknown_categories`, in the sources register and in the
   report. Later uses are tag groups outside the first pass and need nothing
   new: `shop=bicycle`, pharmacy, ATM, a railway station to bail out to.
9. **Water is answered from supplies and food.** Route 2
   (`20261118T111127Z`): one water place in 96 km, at km 0.5, named "pas d'eau,
   elle est HS" — a broken tap — so every run reported a 95.7 km water gap
   while D-35's cover listed 52 supplies and 32 food places inside it. The
   cover becomes the answer rather than a warning beside one category: one
   row, *water: from supplies and food, longest gap X km, water points not
   searched*, its gap computed over the union of the two categories. Water
   points join the union once fetched. `water_available` is researched only on a
   stretch that answer leaves thin. vision.md's "where food and water come
   from" is met by the combined answer; a route with no shops is what the
   later trigger fetches water for. Until it exists the report says *water
   points not searched*.
10. **The radii stay as they are in this slice.** The question of the radii
    against the reach budget is replaced by docs/plan/slice-8d.md's detour
    measured as time, which removes the reach budget; the tag groups make a
    later radius change cheap, since one group re-queries alone.

## The tasks

In the order that makes each next one safe.

1. **A kilometre settles a name tie.** With `at_km` given, the exact matches
   are cut to those within reach before the single-match test; two or more
   left stay a judgement. Done when: a regression test of nine same-named
   places with one in reach resolves it, and one with two in reach does not.
   **Done 2026-11-18**: tests/unit/test_resolve.py's Dino pair; the earlier
   test that the kilometre only orders a shared name (owner, 2026-11-12) is
   replaced, and D-55 amended.
2. **An unnamed place is not named after the line.** A line resolving to an
   unnamed place names the stop by its category and kilometre, or leaves the
   name null and the report says so. Done when: the *Viewpoint, km 42.2: 5 min*
   case is a test. **Done 2026-11-18**: by category and kilometre
   (*attraction at km 42.2*), since `PlannedStop.name` and `StopAddition.name`
   are required; `stages._stop_name`. A position outcome has no place and keeps
   the line.
3. **The query unit is a tag group** (decision 6). Done when: a test with
   `MemoryCache` shows a tag group added to a category misses only that
   group's chunks; the first cold run after the change is the only full miss.
   **Done 2026-11-18**: tests/unit/test_overpass_cache.py
   `test_a_tag_group_added_to_a_category_misses_only_its_own_chunks`, and D-24
   amended. Every existing category became one group with its filters
   unchanged, so there is no full miss at all: the 34 query texts over the
   three example tracks hash the same before and after.
4. **The settlement category** (decision 3), with the whole request's cost
   checked against D-24's budget and recorded here.
   **Done 2026-11-18**: D-83; `Category.service` false keeps it out of gaps,
   gap cover, `route_windows` and `resolve-stops`. Cost at the 420 budget, all
   categories, by `overpass.group_queries`:

   | Track | km | settlement requests (statements) | pass requests | pass statements |
   | --- | --- | --- | --- | --- |
   | example/single-day.gpx (route 1) | 64.7 | 1 (176) | 10 | 1970 |
   | example/single-day-alt.gpx (route 2) | 96.2 | 1 (284) | 11 | 3051 |
   | example/multi-day.gpx | 180.9 | 2 (420, 80) | 17 | 5348 |

   No chunk of any category passes 420. At D-24's 0.05–0.075 s a statement,
   settlement adds about 9–21 s to a cold route 2 pass; not yet measured live.
5. **First pass and on demand** (decisions 7, 8). Done when: a run that never
   fetched water reports no water gap and no "no water"; a fetch writes a new
   places version.
   **Done 2026-11-18**: D-84; `Category.first_pass`, `places.searched_categories`,
   `RiderPreferences.extra_categories` (on-demand names only), `--categories`
   removed, a call carrying what the newest pass answered. Tests:
   `test_a_pass_without_a_request_is_the_first_pass_and_water_reads_not_searched`
   and `test_a_category_the_request_adds_is_fetched_alone_into_a_new_pass`
   (tests/cli/test_cli_places.py). Not done here: `amenity=fuel` (decision 7),
   which a stop line naming a station triggers and so waits for task 9; and a
   *not searched* row in `places/sources-<N>.json`, which stays a list of
   retrievals — the report's Source register section is told to name each
   unsearched category instead.
6. **Water from supplies and food** (decision 9). Done when: the route 2
   fixture carries no 95.7 km water gap and reads *water points not searched*.
   **Done 2026-11-18**: D-35 amended; `PlaceSurvey.water_summary`, the `water`
   row in the pass and the response, `long_service_gap` for water from it.
   tests/fixtures/places/route-2-services.json (route 2's 56 supplies, 34 food
   and 1 water place, positions only) reads *Water: from supplies and food,
   longest gap 23.4 km, water points not searched*: km 24.6–48.0, against
   95.7 km before.
7. **The label, and the services around a stop** (decision 2). Each labelled
   window, area break and planned stop carries its settlement names and what
   is in reach: a count and up to three names per category. Done when:
   `propose-stages` on route 1 labels the Świdnica windows once, grouped.
   **Done 2026-11-18**: D-83 amended; `settlements` module, `StopSpan` and
   `PlannedStop` `settlements`/`near`, `DayCharacteristics.settlements`, the
   stage responses' rows. Run `20261118T165839Z-single-day-8b7` (route 1,
   single day): `settlement` one cold query, 28 nodes in 52 s, the rest
   cached except `rest`, which timed out at 121 s on the public endpoint. The
   day's settlements read *Świdnica, km 63–64.7: attraction, food, natural,
   supplies* once, with nine more groups (Bardo, Bielawa km 36–40, …); the
   stops read Wilcza, Srebrna Góra and Ostroszowice. Seven of the ten groups
   are `natural` windows alone — ponds — which a reader of the day may find
   noisy; whether `natural` windows belong in the groups is task 10.
8. **The empty settlement is a result.** A `place` node with nothing mapped in
   reach reads *a mapped settlement, nothing mapped in it*, distinct from
   unmapped road — the one case where the category adds information no
   density measure can.
   **Done 2026-11-18**: D-83 amended; `settlements.empty_reading`, appended to
   a labelled stop's notes by `stages.label_stops` and shown as the stage
   responses' `settlement_reading`. Route 1 has no such stop — every stop of
   both variants in `20261118T165839Z-single-day-8b7` has something mapped
   around it — so the case is tests only until a sparser route shows one.
9. **A stop line's town** (decision 5). `StopReading.settlement`;
   `resolve-stops` narrows a facility to the named town's, and resolves a line
   naming only a town to the settlement. `_SETTLEMENT_NOTE` is retired. Done
   when: "Żabka in Świdnica" offers only Świdnica's Żabkas, and "lunch in
   Bielawa" resolves to Bielawa.
   **Done 2026-11-18**: D-83 and D-55 amended, the open question at
   docs/specification.md § 6 answered. `StopReading.settlement`,
   `PositionResolution.settlement`, `resolve._town`; `resolve-stops` reads the
   windows from the pass's route-bins table. Run
   `20261118T165839Z-single-day-8b7`, request v2 with both lines, offline:
   *Żabka in Świdnica* offers 18 Żabkas, all inside Świdnica's windows
   (km 63–64.7) and none from the start — still a judgement among 18; *lunch in
   Bielawa* resolves to a position at Bielawa's node, km 38.2, listing its food
   places. Żabkas at km 62.x fall outside the windows, which are the town's
   extent as the route sees it (decision 2). `amenity=fuel` on demand
   (decision 7) is not built: nothing reads a station from a line yet. It
   went to docs/plan/engineering.md § *A settlement is a category* (owner,
   2026-11-18).
10. **A group with nothing to stop for is not listed.** A day's settlement
    group is listed only where its span holds a service (food, supplies, rest)
    or an attraction; a `natural`-only group is left out of
    `DayCharacteristics.settlements`. The label itself is unchanged: stops and
    area breaks still take it (decision 2). Evidence: run
    `20261118T172107Z-single-day`, 5 of 11 groups `natural` alone (Żdanów,
    Jemna, Piskorzów/Dorotka, Lutomia Dolna/Stachowiczki, Opoczka/Makowice);
    docs/plan/pass-8b-1.md P1-02 (owner, 2026-11-18). Done when: a route 1
    regression test lists none of those five and still lists Bardo, Bielawa
    and Świdnica.
    **Done 2026-11-18**: D-83 amended; `settlements.group_windows`.
    tests/unit/test_settlements.py over stages-v4's 33 windows. There
    Opoczka/Makowice also holds a `rest` window and stays listed; the
    natural-only fifth is Rudnica/Grodziszcze.
11. **The report names what was not searched.** `save-report` writes one
    *not searched* row per category the plan's pass did not search into the
    Source register, from `places.searched_categories`, as it writes the
    notice: code-owned, not the agent's prose, and the register's `TO WRITE`
    marker loses its clause asking for them. `sources-<N>.json` stays a list
    of retrievals (task 5). Evidence: run `20261118T172107Z-single-day`, where
    the row exists only because the agent wrote it; docs/plan/pass-8b-1.md
    P1-03 (owner, 2026-11-18). Done when: a report test on a single-day pass
    carries *not searched* rows for overnight, water and toilets, and none for
    a category the pass searched. A run's report changes, so a version bump.
    **Done 2026-11-18**: D-84 amended; `report.not_searched`, and
    `cli_plan._plan_pass_unsearched` follows the plan's `derived_from` back to
    its pass. tests/unit/test_report.py.
12. **The pass says what it fetched.** The `find-places-along-route`
    message states, beside the counts, how many categories came from the
    cache (with the age range) and how many were queried (with their time):
    *6 categories: 5 from cache (1 h–5 days old), 1 queried (125 s)*. The
    per-chunk lines and `events.jsonl` already hold it; the message is what an
    agent reads. Evidence: run `20261118T172107Z-single-day`, where `rest` was
    queried for 125 s and the agent told the rider the pass was all cached;
    docs/plan/pass-8b-1.md P1-04 (owner, 2026-11-18). Done when: a CLI test
    with a partly cached pass shows both counts in the message.
    **Done 2026-11-18**: D-84 amended; `cli_places._fetch_sentence`.
    tests/cli/test_cli_places.py
    `test_the_message_says_what_came_from_the_cache_and_what_was_queried`.
13. **A kilometre given beside a town wins** (decision 5 amended, D-83). A
    line naming only a town, read with an `at_km` — the rider's, or the
    route's start or end — resolves to a position at that kilometre, the
    settlement as its label. A kilometre outside the town's span (outside
    1.5 km of its node where the town has no span) comes back unresolved,
    the conflict between the two named. One rule with D-55, no exception for
    the ends. Evidence: run `20261118T172107Z-single-day`, *"30min in Bardo
    to see the Town"* read at km 0 resolved to the node's km 0.52, past
    `OFF_RIDE_TOLERANCE_KM`, so a before-ride visit read as an in-ride break;
    docs/plan/pass-8b-1.md P1-05 (owner, 2026-11-18). A position resolved to
    a settlement carries the node's source id (P1-11: the Bardo and Świdnica
    walks cited nothing although `osm-settlement-1` holds both nodes). Done
    when: tests for Bardo at km 0 (position 0, label Bardo, before the ride,
    citing the settlement source), a kilometre inside the span, and one
    outside it (unresolved).
    **Done 2026-11-18**: D-83 and D-55 amended; `resolve._Town.holds`,
    `stages._decided` citing `osm-settlement-<N>`. Tests in
    tests/unit/test_resolve.py and tests/unit/test_stages.py.
14. **Options are ordered by offset, named first** (decision 2's "ordered by
    detour", with offset standing in until docs/plan/slice-8d.md measures the
    detour as time). One rule for every option list `resolve-stops` returns —
    a shared name with no kilometre, and the places in a town: by offset,
    named places listed, unnamed ones counted (*+7 unnamed*) rather than
    listed. Evidence: run `20261118T172107Z-single-day` — the Żabka 13 m off
    not among the five shown (route order from km 62.27); Bielawa's food led
    by Siesta 964 m off; Świdnica's ten options all unnamed;
    docs/plan/pass-8b-1.md P1-06–P1-08 (owner, 2026-11-18). Done when: route 1
    fixtures show the Żabka at km 64.35 first, Przystań. Tu before Siesta, and
    Świdnica's options named with an unnamed count.
    **Done 2026-11-18**: D-55 amended; `resolve._ordered(by_offset=…)`,
    `considered_unnamed` on the position and unresolved outcomes. The order
    by kilometre is kept where the rider gave one. Tests in
    tests/unit/test_resolve.py.
15. **A stop's `near` names leave out the minor kinds.** The names beside a
    stop skip D-78's minor kinds (memorials, wayside crosses and shrines,
    artwork); the counts keep them. Evidence: run
    `20261118T172107Z-single-day`, Świdnica's and Bardo's names led by
    memorials; docs/plan/pass-8b-1.md P1-10 (owner, 2026-11-18). Done when: a
    test where a memorial is nearer than a castle names the castle and counts
    both.
    **Done 2026-11-18**: D-83 amended; `places.MINOR_KINDS` moved from
    `ranking` so both read one list. tests/unit/test_settlements.py.
16. **A placed break is counted where it was placed** (pass 8b-1 P1-13,
    moved from docs/plan/slice-8d.md task 0, owner 2026-11-18). In `stages-v2`
    the rule meal matched at km 39.904 for its 2.00 h mark and the rider's
    lunch at km 39.94 both read 12:14, where the lunch is 12:44. The cause
    (read when built): `place_day_stops` probed a decided stop's arrival
    against the day's breaks at their rule marks, not at the places they took.
    Done when: a regression test of that layout gives the lunch the meal's
    30 min.
    **Done 2026-11-18**: `stops.place_day_stops` probes against the placed
    breaks; tests/unit/test_stops.py, which reads 10:59 for both without the
    fix.

Tasks 1–9 are package 0.12.0, tasks 10–16 0.13.0. The closing run was driven
by the owner on 2026-11-18: run `20261118T172107Z-single-day`, closed
`complete`, with the cache observation re-checked in
`20261118T181259Z-single-day`; outcomes in docs/plan/pass-8b-1.md P1-01–P1-04.
Tasks 10–16 came out of it.

**The replay that closes tasks 10–16** (owner, 2026-11-18: offline, not a new
driven run), on 0.13.0, over a scratch copy of that run, with every network
call refused:

- `resolve-stops` fresh, nothing carried: *30min in Bardo* reads km 0,
  labelled Bardo; *Żabka in Świdnica* offers the one 12.9 m off first;
  Bielawa's food is led by Przystań. Tu (38 m), with 1 unnamed counted;
  Świdnica's walk lists named places, with 189 unnamed counted.
- `propose-stages`: the day lists Bardo, Bielawa, Pieszyce, Krzyżowa,
  Opoczka/Makowice and Świdnica (11 groups before); Świdnica's names lead
  with *Pozostałości Reduty Ogrodowej* where the memorials had led; the
  Świdnica walk cites `osm-settlement-1`. The Bardo walk still cites nothing,
  because the run's candidates v9 carry the agent's `settle-stop --position 0`
  decision, which has no town on it; a fresh resolution would carry Bardo.
- `save-report`: *Not searched* rows for overnight, water and toilets.
- `find-places-along-route` in a fresh run with the request v3: *6
  categories: 6 from cache (2 h-5 days old)*, and nothing sent.

The package takes a minor version: the places document, the request
(`extra_categories`), the stop reading (`settlement`), the variant's windows
and the plan's stops change in a way a reader of a run must see.

**What docs/specification.md gains**, each as its task is built: a `D-` entry
for the settlement as a label and a category (decisions 1–3, 5); D-24 amended
for the tag group as the query unit (decision 6); a `D-` entry for the first
pass, the request trigger and *not searched* (decisions 7, 8); D-35's cover as
the water answer (decision 9); and the open question at
docs/specification.md § 6 (*Is a settlement a discovered category…*) closed.

**The run that closes it**: route 1 (Bardo–Świdnica) with "short stop 10 min
for snack in Żabka in Świdnica" and "lunch in Bielawa" in the request. Observe:
both lines resolve without the places file; the day's windows and stops read
as towns; the sources register and the report say *not searched* for water,
overnight and toilets; a cached re-run re-queries nothing.

## Deliberately not in this slice

- **Stop placement** — the rider's rhythm, the merge of marks, the detour as
  time, the weight per purpose, backups between stops: docs/plan/slice-8d.md.
- **The day summary naming the towns along the way.** That is `render-report`,
  still deferred. This slice emits the data; the prose is later.
- **`rank-candidates`.** A settlement is a candidate generator's input, not the
  ranking rule, which stays in docs/plan/engineering.md.
- **Administrative boundaries and `addr:city`** as membership: decision 2 needs
  neither. What a boundary would give and cost, and when to revisit it, is
  docs/plan/engineering.md § *A settlement is a category*.

## What it would hand the slices after it

- **docs/plan/slice-8d.md**: the label on a stop, which its backups and
  spare-time destination read.
- **docs/plan/slice-10.md**, which names 8b its likeliest prerequisite: an
  overnight area that may be the settlement a decision is stated over, and a
  locked boundary — *day 2 ends in Nowy Sącz* — that cannot resolve until
  discovery finds a town (docs/plan/engineering.md § *Multi-day: what to settle
  before it is built*).
- **docs/plan/slice-9a.md**, whose multi-day decision rests on what 8b left of
  the settlement category.
- **Research direction**: one topic for the food question in a settlement
  instead of eight independent cafés, so procedure §5's "research a service
  only where the day turns on it" becomes a test over a settlement — for
  whichever slice next touches the research funnel after 8a.
