# Slice 8b — the settlement as a category and a unit, and stop placement

**Status: proposed, not designed.** Runs after docs/plan/slice-8a.md
(PLAN.md § Slice order). Two halves: the settlement, below, and stop
placement, taken from 8a on 2026-11-17 (§ *Stop placement, taken from 8a*).
The settlement work's earlier parts — the natural-feature categories (slice 7d
task 13) and the area-based variant (slice 7e task 20, D-58) — are built; how
it came to be this slice is in docs/plan/history.md.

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

## Stop placement, taken from 8a

**Moved from docs/plan/slice-8a.md on 2026-11-17 (owner)**, when 8a was
refocused on research. These items change where a stop is placed or how long
it is, which is `place_day_stops`, `candidate_weight`, `adjust-variant` and §6
rather than the research funnel. They share this slice with the settlement
because both change what a stop is stated over; the two halves can be split
again at the design stage. 8a's funnel hands this half its inputs — the
stage-1 cut, the per-stretch services rollup, the pass-by list — and reads
nothing back.

### The rider's rhythm places the breaks; the rest model is a guideline

**Decided** (owner, 2026-11-18), from run `20261118T073335Z-single-day-alt`.
The rider asked for "snack breaks joined with resupply or viewpoint every 28km"
and "quick 5min stops". Breaks were placed at whole riding hours (A-12). They
landed near 22, 48 and 66 km only because 22 km/h × 1 h is about 22 km.
`resupply_every` steered the services ranking alone, and the 5 minutes went to
`stop_preferences`, which nothing reads. The rider then corrected two breaks
from 4 minutes to 10 and 15. The report said the stops followed the rhythm,
and no tool had read it.

Where the rider states a rhythm, it places the breaks: an interval in the unit
they used and a length, carried the way `resupply_every` is (D-54's typed rider
field). A-12's hourly budget becomes the guideline for a day the rider said
nothing about, and the comparison the report makes against a stated rhythm
(too few minutes for the riding, a gap the rhythm leaves). It is no longer the
figure a stated rhythm is cut to.

To settle in the design: the field and its unit (`km` or `minutes`, one of
them, as `RouteInterval`); whether `resupply_every` and the break rhythm are
one field or two ("snack breaks joined with resupply" says one); how the meal
sits in a rhythm; what becomes of `rest_minutes_per_hour` (the item *"5 min per
hour" became 3-minute breaks* in docs/plan/engineering.md § *What the
Bardo–Świdnica rider run found*); and D-63's absorption against rhythm-placed
breaks. It answers part of engineering.md § *A rule-derived break is a
proposal*: where the rider stated a pattern, the pattern is the placement.

**Repeated in `20261118T111127Z-single-day-alt`** (same request, same route).
`resupply_every: {km: 28}` steered the ranking only, and the breaks again sat
at whole riding hours. The 28 km held because the rider's own stops filled the
gaps. The rider again corrected a break's minutes: the Dino snack at km 64.7,
from 4 to 10.

The report then says which rule placed each break: the rider's rhythm, or the
guideline where they stated none. The report template's day table would carry
it from the stop's `placement`, not from prose.

### A meal mark that falls in a food gap

Same run. The meal mark at 2 h riding fell at km 44–48, 10:15, inside a
56.5 km stretch with no food mapped (km 24.6–81.1). Only grocery shops were in
reach. A move reaches ±15 riding minutes, so the nearest restaurants (km 24.5,
km 81.1) were out of reach. The agent asked the rider at §4.1 (shop meal,
km 24 early, or a named meal at km 81), which worked but rested on the agent
noticing. To decide:

- whether §4.1 asks the meal's time or place whenever the mark's stretch holds
  no `food`, as a reading `propose-stages` emits like D-65's;
- or whether a rhythm-placed day (above) places the meal where the rider's
  words put it.

### Where a visit's minutes come from

**Design, settled 2026-11-09**, out of slice 7a's P8: pass 1's plan carried
45 minutes for a reduced visit, a figure between the worker's sourced 15–20 and
its 70 + 40, labelled an estimate and passing every check.

**Three origins, in precedence order.** The rider's own figure outranks a
source's, a source's outranks none, and none is zero. Row 1 is
`StopReading.minutes` (D-55), row 2 is `visit_minutes` with its source id (P8),
both built. Row 3, nobody gave one, is zero: the stop is ridden past. The floor
is already applied to a rider's stop line with no minutes
([stages.py:457](../../src/gpx_to_trip/stages.py#L457)).

**Two things act on those origins and are not among them**: the rider's
`stop_preferences`, a stance and never a figure, which nothing reads yet
(verified 2026-11-17: no reader in `src/`); and the rider reading the first
version of the plan, which is what actually resolves row 3. The fallback is
zero and not A-12's day budget, because a researched visit is an addition
beside that budget (D-38).

**What is left** (owner, 2026-11-17: the run now talks with the rider more, and
a visit's recovered minutes do not become stop time by themselves, so the
rider's answer resolves most of row 3):

1. **A stop has no origin field.** `PlannedStop.duration_min` is a bare
   figure; nothing says which row produced it.
2. **The precedence needs a `D-`.** D-55 states row 1's half; the three-row
   rule, the zero floor included, is one decision in docs/specification.md,
   cited from §1, §3.1, §5 and §6.
3. **A zero-minute stop as a kind of its own**, lower value now: it still takes
   an arrival and reads opening hours that mean nothing for riding past, and
   `validate`'s stop-time checks would see zeroes. 8a's pass-by list is the
   first thing that would emit one.

### A short break settles on comfort where something worth a look is in reach

Run `20261114T144756Z-single-day` (the owner riding; engineering note § *What
the Bardo–Świdnica rider run found*): breaks sit at whole riding hours with the
budget split into equal shares, so v1 took a roofed shelter at km 16.1 and a
roofed bus stop at km 44.6, while the D-65 reading for the first break said
"km 16-17 holds 5 attraction, 3 rest … against none at km 15-16". The rider
rejected both breaks and the agent settled them by hand to the Srebrna Góra
viaduct and Pieszyce palace. Rule breaks also ignore the rider's own stops: in
v3 one falls 2.8 km before the fortress visit and another 4 km after a
40-minute meal, and D-63 makes only the meal give way.

To consider: a window of ±15 riding minutes around each mark (A-18) in which
the break takes the best-valued spot; the priority entering the weight, which
revisits D-65's choice (owner); a rider stop inside the window absorbing the
break; and fewer, longer breaks, decided with the meaning of
`rest_minutes_per_hour`, whose equal shares produced the three-minute breaks.

**Absorption has a second case, where the zero floor does harm** (run
`20261116T161840Z-single-day-alt`). The rider fixed a break already placed —
"stop at 48.0 is obligatory, don't move it", the meal at Dino. As a request
line with no minutes that is row 3's zero, and D-63 makes the rule meal beside
it give way, so the meal's 30 minutes would vanish. The minutes exist and are
the break's; the agent joined the line with the rider's earlier "~30min" to
keep them. The same holds for any `locked_decisions` line naming a placed stop,
since `resolve-stops` reads those lines as stops too (D-72).

### What `candidate_weight` measures, and the kind of place

[weights.py:75](../../src/gpx_to_trip/weights.py#L75) sums how completely a
place is mapped, not what it is (read 2026-11-17):

- **Rest places win breaks.** `roofed` and `seating` (+0.75 together) only ever
  apply to rest places, so a named shelter (2.0) outweighs a named viewpoint
  (1.5). That is the shelter-over-viaduct result above: a sight, a park or a
  shop in reach is as valid a break.
- **`contactable` rewards services.** On route 2, 18 supplies places carry a
  `website` and one attraction does.
- **No term for the kind of place.** Slice 8's verdicts ("did not hold"): the
  rest break went to an artwork, the meal to a convenience shop scored like any
  named place, and the Zawonia shops lost to a shelter 1.6 km on. D-65's
  priority does not reach the weight either.

Proposal: a weight per purpose — comfort for a break, value for a sight, what
it sells for a meal or resupply — rather than one figure fitted to all, with
the kind term, D-65's priority and the `researched` figure fitted together, not
one route at a time.

**The category radii against the reach budget.** Of route 2's 659 natural and
234 attraction candidates many lay 0.8–2.3 km off, past anything a break can
reach (the palaces at Blizocin and Sucha Wielka at 1.6 km), searched for
nothing a plan could use. The radius and the budget have to agree; which one
moves is the decision. 8a's stage-1 cut uses the same reach figure.

### Resupply against a long food gap

Slice 8's triage, 2026-11-16, both runs on the second route: the food gap was
56.5 km and the longest supplies gap 25.6 km, and the rider named Zawonia
(km 64.5, 5 shops) and Siedlec (km 82.5, 2 shops) both times, though discovery
held both. "Snack breaks joined with resupply or viewpoint" and "resupply about
every 30 min as optional" went to `stop_preferences`, which nothing reads. The
optional resupply list was a scratch script: shops within 400 m per 11 km.
8a's funnel B decides what is researched and what the rider is shown; this
half decides what becomes a stop: a rule that turns a long food gap or the
rider's stated rhythm — `TripRequest.preferences.resupply_every`, defined by
docs/plan/slice-8a.md § *Rider preferences in one submodel* — into resupply
stops or backups, and the report's resupply
list (`query-places` gives the rows).

**A move that takes away the only service.** In the first run on the second
route the agent moved break 1 from Rabat (km 22.3), the only shop between km 0
and the meal at km 48, to a pond shore at km 24.5. The move fit A-18's window;
nothing said it removed the stretch's only resupply. Whether a move, a settle
or a rider stop that displaces a break reports the service it takes away is
the question.

**The absorption case, `20261118T111127Z-single-day-alt`.** The rider's 5-min
stop at Platforma widokowa (km 24.0) absorbed the rule rest at Rabat km 22.3
(D-63), the only shop between km 2 and km 47. No tool reported it; the
coordinator noticed it only while writing the selection reason.

### A break adjustment that no longer applies

Slice 8, both runs. A draft was re-applied by break number after a
re-proposal, and nothing checked that break *n* was still the break its reason
was written for. **The break half is built (package 0.6.0):** an adjustment
names its break by `break_id` — day, kind, riding-time mark — and one naming a
break the variant no longer holds is refused (`break_not_found`). **Open: the
place half.** `adjustment-v1`'s meal settled to Dino was orphaned when a rider
line named that place, and only a note said so; nothing reports a settle whose
place a rider stop now holds, as `resolve-stops` reports a decided outcome it
cannot carry (D-55, `stop_decision_not_carried`). **Repeated in
`20261118T111127Z-single-day-alt`:** `adjustment-v1` settled `d1-rest-3.00h`
to Dino km 64.7. The rider's later Dino line absorbed that break, and
`save-plan` built plan v2 without the adjustment and without a word; only a
note said so.

### `resolve-stops` with a kilometre that should settle a name tie

`20261118T111127Z-single-day-alt`, request v4. "Dino, km 64.7 (snack and
resupply): 10 min", read with `at_km: 64.7`, came back unresolved: "one of 9
places with this name". Only one Dino (way/396073834, km 64.697, 246 m off) is
within reach of km 64.7; every other Dino in the list is 2.9 km of reach or
more away. D-55 says a kilometre the rider gave settles the match, so this
looks like a bug in `resolve`. The coordinator settled it with `settle-stop`.

Same run: a line that resolves to an **unnamed** place gives the plan stop the
line's own text as its name. The report's stop read "Viewpoint, km 42.2:
5 min".

### Spare time the rider gives has no typed destination

Slice 8's second run. "Yes, 20 min" became four `mandatory_stops` lines
`derived` from the answer (km 24.0, 42.2, 68.1, 90.5), spread along the route
rather than at the dense stretch the day ends in, onto places research had not
settled, and the rider saw them only in the final stop table.

**The exchange half is in the runtime texts** (2026-11-18, after run
`20261118T073335Z-single-day-alt`, where "where" cost a second question). The
placement is proposed in the message that already follows the merge
(procedure §5, SKILL.md step 5c), and the rider's yes is the words the stop
lines quote. What is left here is the typed destination: minutes the rider
gives still enter the day only as `mandatory_stops` lines. §4.1 may ask only
whether and how many (D-68), §6's adjustments keep minutes fixed, and no step
reads the §6 proposal back before `save-plan`. Belongs with
docs/plan/engineering.md § *A rule-derived break is a proposal*, whose analysis
is the same question.

### Hints for the run, carried from slice 8

Rows of slice 8's guide (docs/plan/history.md § *What to say during the run*)
that its second route's second run left uncovered; 8a's rows are in its own
file.

| When | What to say | What it exercises now | Observe |
| --- | --- | --- | --- |
| §1 | **A locked decision that names a place**, for example "lunch stays in the km 48 village". Say it at §1, not as a correction. | D-72's lock check, and `resolve-stops` reading the lock as a stop. | Whether the lock keeps the meal's minutes or takes the zero floor (absorption, above). |
| §10 | **A correction that moves or releases the lock.** | D-72: refused unless carried verbatim or named in `released` with your words. | The refusal, or the release in your words, in the new request version. |
| §4 | Ask for the **area-based variant**. | A-18's ±15 minutes and `AREA_OPTIONS = 3`. | Whether each break's three options are ones you would choose between. |
| §4.1 | **Yes to spare time, with a figure.** | D-68; where the minutes go is §6's proposal. | Whether the proposal is shown before the plan is saved, and whether it starts from the dense stretch the day ends in. |
| §9 | Nothing to say. Read the report. | The A-06 and `DEFAULT_GAP_THRESHOLD_M` rows of slice 8's verdicts: not a priority, noted in the report (owner, 2026-11-16). | Whether the report notes the ascent's dependence on the filter and the track's straight-line gaps. |

Retest what slice 8's second run failed: resupply the rider had to name. Not
yet shown in a run: a decided **place** kept across a re-run, so settle a place
and then correct the request.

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
