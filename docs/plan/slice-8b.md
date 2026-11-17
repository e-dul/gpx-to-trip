# Slice 8b — the settlement as a category and a unit

**Status: proposed, not designed.** Runs after docs/plan/slice-8a.md
(PLAN.md § Slice order). Its earlier halves — the natural-feature categories
(slice 7d task 13) and the area-based variant (slice 7e task 20, D-58) — are
built; how it came to be this slice is in docs/plan/history.md.

This file is a placeholder with a premise, not a brief. A slice's file is
written as the work starts and records what the slice turned out to be; what is
here is the proposal, the evidence, and the decisions a design step has to
make. It is the one statement of the settlement work;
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

## The tasks

1. **Decide: a label, or an object of its own** (owner, 2026-11-10, left
   open). This decides the rest.
   - *A label* on a D-27 window that `propose-stages` already lists per day
     (docs/specification.md § D-58, *Each day lists where stopping makes
     sense*). The window keeps its span and `at_km`, D-31's reach cost is
     unchanged, and no membership rule or fitted constant is needed. Which
     windows take a label — the listed D-27 windows, A-18's area breaks, or
     both — is part of this decision.
   - *An object of its own*: a `place=*` node with a radius. It needs a
     membership rule for a node with no extent — administrative boundaries are
     relations and expensive to query, `addr:city` is sparsely tagged, and a
     fixed radius makes a hamlet and a city the same size, so the cheap
     candidate is a radius scaled by `place` rank, a fitted constant of the
     kind D-27's factor was. And it needs a point the reach cost is measured to
     (the node, the nearest member, or the member chosen, which differ by more
     than the budget).
     Slice 8's verdict that the category radii *did not hold* against the
     reach budget (docs/plan/slice-9.md § *What slice 8's second route
     judged*) is the evidence such a radius would have to answer.

   **The recommendation is the label**, on cost: it answers the reporting
   complaint — a kilometre mark where a town name belongs — without a constant
   anyone has to defend.
2. **Query the category.** `place=city|town|village|hamlet` in `CATEGORIES`,
   with its cost checked against D-24's budget, and whether four `place`
   values want one category or several. Vertex spacing derives at 0.75 of a
   category's radius (`places.vertex_spacing_for`), so a large radius is cheap
   in statements; the whole request is what needs checking.
3. **A petrol station is a supplies place.** Separate from the settlement, and
   here because it is the same kind of work — a tag filter on `CATEGORIES` —
   and changes the same request task 2 measures against D-24. `supplies`
   matches `shop=supermarket|convenience|bakery|greengrocer` and
   `amenity=marketplace` (src/gpx_to_trip/places.py:85); a station is
   `amenity=fuel`, and on a back road often the only thing open on a Sunday,
   late in the evening, or in a village with no shop at all. Run
   `20261114T144756Z-single-day` found the Orlen at km 45.2 only because it
   happened to be tagged `shop=convenience`, on a non-trading Sunday
   (docs/plan/engineering.md § *What the Bardo–Świdnica rider run found*).
   - [ ] Add `amenity=fuel` to the `supplies` tags, and say so in the category
         description — the description is what a source register row reads as
         (D-35), so a station found under "supermarkets, convenience shops,
         bakeries, greengrocers and markets" would be unexplained.
   - [ ] Decide whether a station is a `supplies` match or its own category.
         Against its own: a rider asking "where can I restock" does not care
         which it is, and a category costs a live Overpass query per run. For
         the distinction: not every station has a shop, and `shop=convenience`
         on the fuel node is the tag that says it does, so the kept tags have
         to carry it (`KEPT_TAGS`) or the answer overstates what is there.
         Same shape as `rest` and the roofed bus stop — the category admits
         the match and the answer says which kind it is.
4. **A stop line's town narrows its candidates.** `resolve-stops` uses the
   settlement a line names to narrow the facilities it matches, under
   whichever answer task 1 gives. Open with it: whether a reading names the
   town itself or a facility in it, and whether a town answers a mandatory
   stop on its own or only by a facility inside it.
5. **A window's time.** Turning a named window into *an hour in town*. D-61
   removed `propose-areas` and its `--allowance-min` and parked the allowance
   here; where the rider's wandering time now comes from — the request, or a
   derived figure — is this task's.
6. **The empty settlement is a result.** A `place=hamlet` carrying no amenity
   at all is the honest *nothing here*, today indistinguishable from unmapped
   road — the one case where the category adds information no density measure
   can.

## Deliberately not in this slice

- **The day summary naming the towns along the way.** That is `render-report`,
  still deferred. This slice emits the data; the prose is later.
- **`rank-candidates`.** A settlement is a candidate generator's input, not the
  ranking rule, which stays in docs/plan/engineering.md.
- **`toilets`**, defined and never queried; the owner deferred it on
  2026-11-06 as not needed. If that changes, the skill's §3 category list is
  the thing to change, not `CATEGORIES`.

## What it would hand the slices after it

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
