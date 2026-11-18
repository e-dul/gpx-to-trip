# Slice 8b — the settlement as a label, the discovery request, and stop lines that name a town

**Status: designed, not started** (owner, 2026-11-18). Runs next (PLAN.md
§ Slice order). Stop placement, held here from 2026-11-17, was split out to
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
2. **An unnamed place is not named after the line.** A line resolving to an
   unnamed place names the stop by its category and kilometre, or leaves the
   name null and the report says so. Done when: the *Viewpoint, km 42.2: 5 min*
   case is a test.
3. **The query unit is a tag group** (decision 6). Done when: a test with
   `MemoryCache` shows a tag group added to a category misses only that
   group's chunks; the first cold run after the change is the only full miss.
4. **The settlement category** (decision 3), with the whole request's cost
   checked against D-24's budget and recorded here.
5. **First pass and on demand** (decisions 7, 8). Done when: a run that never
   fetched water reports no water gap and no "no water"; a fetch writes a new
   places version.
6. **Water from supplies and food** (decision 9). Done when: the route 2
   fixture carries no 95.7 km water gap and reads *water points not searched*.
7. **The label, and the services around a stop** (decision 2). Each labelled
   window, area break and planned stop carries its settlement names and what
   is in reach: a count and up to three names per category. Done when:
   `propose-stages` on route 1 labels the Świdnica windows once, grouped.
8. **The empty settlement is a result.** A `place` node with nothing mapped in
   reach reads *a mapped settlement, nothing mapped in it*, distinct from
   unmapped road — the one case where the category adds information no
   density measure can.
9. **A stop line's town** (decision 5). `StopReading.settlement`;
   `resolve-stops` narrows a facility to the named town's, and resolves a line
   naming only a town to the settlement. `_SETTLEMENT_NOTE` is retired. Done
   when: "Żabka in Świdnica" offers only Świdnica's Żabkas, and "lunch in
   Bielawa" resolves to Bielawa.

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
