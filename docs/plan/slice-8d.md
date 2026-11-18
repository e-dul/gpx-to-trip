# Slice 8d — stop placement: the rider's rhythm, one merge of marks, and the detour as time

**Status: designed in its decisions, not started** (owner, 2026-11-18). Split
out of docs/plan/slice-8b.md on 2026-11-18, after the design; it runs after
slice 8c (PLAN.md § Slice order), which keeps the consolidation cadence after
8a and 8b. Its items came to 8b from slice 8a on 2026-11-17 (owner), when 8a
was refocused on research: they change where a stop is placed or how long it
is — `derive_stop_plan`, `absorb_breaks`, `place_day_stops`,
`candidate_weight`, `adjust-variant` and procedure §6 — rather than the
research funnel. 8a's funnel hands this slice its inputs (the stage-1 cut, the
per-stretch services rollup, the pass-by list) and reads nothing back; 8b
hands it the settlement label on a stop.

## Decisions (owner, 2026-11-18)

### 1. Two models of a day's breaks, and the effort model as the floor

**The effort model** is A-12 (`schedule.derive_stop_plan`): a budget of
minutes per hour ridden plus minutes per 200 m climbed over everything but the
final hour; a mark at each whole riding hour, every second one the meal. Today
the meal's 20–30 minutes are reserved out of that budget first and the rest is
split evenly over the other marks; that changes below. **The custom model** is
the rider's own rhythm (decision 2), which places the breaks and gives their
length.

- **Nothing stated about breaks: the effort model.** It is tuned by the rider
  where they state it: `RiderFacts.rest_minutes_per_hour` replaces the hourly
  figure, as today, and **a new `RiderFacts` field replaces the climbing
  figure** (proposed name `rest_minutes_per_climb_step`, the 200 m step staying
  the project's; zero allowed; None means A-12's five).
- **The meal sits beside the budget, in every case** (owner, 2026-11-18). The
  budget is the breaks'; the meal takes its own minutes beside it, stated or
  A-12's 30 with its 20 floor. "5 min per hour" became 3-minute breaks because
  the meal was served out of the rider's budget first (docs/plan/engineering.md,
  *"5 min per hour" became 3-minute breaks*); a rider giving a per-hour figure
  means breaks, and one rule for the stated and the default day is the reason
  it holds for both. A default day grows by its meal's minutes, so A-12's
  10 min an hour is re-checked on the closing run, and A-12's wording changes.
- **A stated rhythm: the custom model places the breaks, per component.** A
  stated rhythm replaces the effort model's rest marks, a stated meal its meal
  mark, and what the rider left unstated comes from the effort model — a 28 km
  rhythm with no meal takes the effort model's meal at 2 h. A rhythm with no
  length ("a break every 20 km") takes its length from the effort budget split
  over the rhythm's marks. **A stated meal is a rider stop line of kind meal**
  ("lunch in Bielawa, 40 min"), as D-63 already reads it; no meal field is
  added. A meal stated by the clock alone ("lunch around 13:00") is deferred.
- **The effort model is then the floor.** Its budget, tuned or not, is computed
  from riding and climbing alone and compared with the day's break minutes —
  rhythm breaks and the rider's stops, a visit included, since a 40-minute
  fortress stop is rest. A stop's detour (decision 4) is riding and does not
  count; the meal is checked against its own floor, not against the budget. A
  shortfall is a warning finding, `stop_time_below_effort_floor`, with both
  figures. It **proposes and never places**: the shortfall goes to the rider
  where D-68's spare time goes ("this day's climbing suggests about 18 more
  minutes; lengthen the breaks at km X, Y?"). Totals only: a gap check between
  breaks would flag every break of a 28 km rhythm, which at 18 km/h is 1.5 h
  apart.

### 2. The break rhythm is a rider field

The interval in the unit the rider used, as `RouteInterval`, and the length of
a break: proposed `RiderPreferences.break_every` as `{every: RouteInterval,
minutes, prefer: [category]}`. "Joined with resupply or viewpoint" is
`prefer: [supplies, attraction]`, which the weight per purpose (decision 5)
settles on. `resupply_every` stays a separate field (decided 2026-11-18) and
gains `as: stops | backups`, **defaulting to `backups`**: a stop is time the
rider did not assign. "Resupply about every 30 min as optional" is then
`resupply_every` with `backups`; "snack breaks joined with resupply or
viewpoint every 28km" is `break_every` with `prefer`.

### 3. One merge of marks, whichever model produced them

- **Marks**: rest marks from the rhythm or the effort model's hours; the meal
  mark from the stated meal or the effort model's 2 h; resupply marks from
  `resupply_every` with `as: stops` only; the rider's own stops, fixed.
- **Merge**: precedence rider stop > meal > break > resupply. A lower mark
  inside A-18's ±15 riding minutes of a higher one folds into it, keeps the
  longer length and adds its purpose — a meal that is also the resupply, a
  break that prefers a shop. This is D-63 generalised; a rider line with no
  minutes that names a placed break inherits the break's minutes instead of the
  zero floor (the lock case below).
- **Reset**, in both models: the rest interval counts from the last stop
  placed, whatever its kind; the meal interval counts only from the last meal,
  so frequent breaks never push the meal back. A rider stop at km 24 pushes a
  28 km rhythm break to km 52, not km 28; an effort break no longer falls
  2.8 km before the rider's fortress visit.
- **Lengths**: the rider's under a rhythm; under the effort model the break
  budget split over the rest marks the merge left. The floor is computed
  before the merge, so a merge cannot hide a shortfall.

### 4. The detour is time, and the reach budget goes

D-31's admissibility, `0.2 × along + 2 × offset ≤ 1000 m`, bounds a fortress
and a roadside chapel alike, measures a straight line, and never appears in the
day's time. It is replaced by:

1. **No reach limit beyond the category radius**: nothing past it is
   discovered.
2. **A stop's time is its minutes plus the detour**, `2 × offset / speed` at
   the flat speed or the rider's `avg_speed_kmh`, carried as
   `PlannedStop.detour_min` beside `duration_min` so the origin of the stated
   minutes (decision 6) stays clean, and summed into the day's time. A
   straight-line figure is a lower bound and is labelled so. The report reads
   "XYZ 15 min (5 min detour)".
3. **A detour longer than the stop's minutes is a warning**,
   `detour_exceeds_stop_time`, which the agent puts to the rider; their yes
   keeps it with the time counted.
4. **An auto-settled break settles only on a candidate whose detour is within
   its minutes**, ordered by value per purpose and then by the smaller detour;
   one past that is offered as an option and never placed silently. The
   warning's threshold is the bound, with no new constant. A stop over a
   settlement (docs/plan/slice-8b.md decision 5) carries no detour.
5. **Along the route**: no cost for a stop the rider named; for a rule break,
   bounded by the merge window. D-31's 0.2 weight goes.
6. **`resolve-stops`'** "within reach of km X" becomes "inside the window
   around km X". Its tie fix (docs/plan/slice-8b.md task 1) ships first on the
   current budget.

This supersedes D-31 and changes A-18's options and 8a's stage-1 cut. It also
answers *The category radii against the reach budget* (below) by deleting one
of its two sides.

### 5. A weight per purpose

Comfort for a break, value for a sight, what it sells for a meal or resupply,
with the kind term, D-65's priority and the `researched` figure fitted
together on both routes, not one route at a time (owner, 2026-11-18: the
priority enters the weight, revisiting D-65's choice). The components per
purpose are defined at the build and recorded as an `A-` entry.

**Fitted against the rider corrections already recorded** (owner,
2026-11-18), each a unit test over fixture places; the fit passes when the
weights reproduce the rider's pick:

| Case | Run | Rule's pick | Rider's pick | Purpose |
| --- | --- | --- | --- | --- |
| 1 | `20261114T144756Z`, break km 16 | roofed shelter (2.0) | Srebrna Góra viaduct (1.75) | break |
| 2 | same, break km 44.6 | roofed bus stop | Pieszyce palace | break |
| 3 | slice 8, route 2 | shelter 1.6 km on | Zawonia shops | break joined with resupply |
| 4 | `20261113T203317Z`, meal km 36 | Dino supermarket | a restaurant ("a proper lunch") | meal |
| 5 | slice 8's verdicts | an artwork | rejected | break |

Five cases from two routes can be reproduced by weights that still choose
badly on a third; the labelled set that would show it is docs/plan/slice-9.md
§ *A labelled set for the weight per purpose*.

### 6. Where a visit's minutes come from

**Design, settled 2026-11-09**, out of slice 7a's P8. Three origins, in
precedence order: the rider's own figure (`StopReading.minutes`, D-55), a
source's (`visit_minutes` with its source id, P8), and none, which is zero —
the stop is ridden past. The floor is already applied to a rider's stop line
with no minutes (`stages._additions`). The fallback is zero and not A-12's
budget, because a researched visit is an addition beside that budget (D-38).
`stop_preferences` is a stance, never a figure, and nothing reads it (verified
2026-11-17). Left: an origin field on `PlannedStop`, and the three-row rule as
one `D-` entry cited from §1, §3.1, §5 and §6. A zero-minute stop as a kind of
its own is deferred; 8a's pass-by list is the first thing that would emit one.

### 7. What the tools report and refuse

- **A meal mark in a food gap** is a reading `propose-stages` emits for §4.1,
  `meal_in_food_gap`, like D-65's: the mark's stretch holds no `food`, and the
  rider is asked the meal's time or place. It is the same reading as the
  backups' "the day holds a food gap" (§ *Backups between stops*), not a
  second one. The detour as time does not answer it: the restaurants were
  20 km along the route, outside the merge window.
- **A move, a settle or a merge that removes a stretch's only service** is a
  finding, `only_service_removed`, naming the service and the stretch.
- **A settle whose place a rider stop now holds** is a finding,
  `settle_not_carried`, as `resolve-stops` reports a decided outcome it cannot
  carry (D-55, `stop_decision_not_carried`).
- **Spare time the rider agreed is a typed record**, and `save-plan` refuses
  a plan that drops it (owner, 2026-11-18). The answer is kept in the request
  as `spare_time_taken: [{day, minutes, stated}]` rather than only as the
  `mandatory_stops` lines derived from it (D-68). The destination is a stop
  line naming a settlement ("20 min in Świdnica", docs/plan/slice-8b.md
  decision 5); `propose-stages` lists each day's labelled windows with the
  room left, and the agent proposes one. A plan holding no line for minutes the
  rider agreed is refused, `spare_time_not_placed`, unless the rider's release
  is recorded in their words, as D-72 takes a released lock.

## From pass 8b-1 (owner, 2026-11-18)

Decided in the triage of run `20261118T172107Z-single-day`
(docs/plan/pass-8b-1.md, which holds the evidence until it is emptied).

- **A placed break timed by where it was placed** (P1-13) moved to
  docs/plan/slice-8b.md task 16 and is built: a decided stop is reached after
  the day's breaks at the places they took. The merge of marks (decision 3)
  inherits it.
- **A decided stop survives an edit that keeps its place** (P1-12), beside
  decision 7's `settle_not_carried`. `resolve._carry_decisions` keeps a
  `settle-stop` decision only for the same `candidate_id` — a hash of the
  line's text — with an identical reading, so a correction that changed only
  the minutes ("…; merge total 40min") dropped the lunch's place
  (`stop_decision_not_carried`) and an agent missing the warning would plan it
  at Bielawa's node, km 38.2, not the lake. Carried where the reading's place
  fields are unchanged — name, settlement, category, `at_km`, kind — whatever
  the words or minutes, reported as `info` (*carried across an edited line*);
  a changed place field still drops it. The warning names `settle-stop`, not
  `save-stop-candidates`.

## The tasks

In the order that makes each next one safe.

Each new `Issue` code, field and `D-` entry is named in the decisions above.

1. **The effort model's rider fields** (decision 1): the climbing field, and
   the meal beside the budget. A-12 amended.
2. **The break rhythm and `resupply_every.as`** (decision 2), D-54's typed
   fields, read by `propose-stages`.
3. **The merge of marks** (decision 3), replacing `absorb_breaks`, with the
   stop's `placement` saying which rule placed it — the rider's rhythm, the
   effort model, a merge — so the report's day table reads it from the stop,
   not from prose.
4. **The floor** (decision 1): `stop_time_below_effort_floor`, and the
   proposal it hands §4.1.
5. **The detour as time** (decision 4): `detour_min`,
   `detour_exceeds_stop_time`, the settle bound, `resolve-stops`' window. A new
   `D-` superseding D-31.
6. **The weight per purpose** (decision 5), fitted on both routes.
7. **Backups between stops, and research only where the day turns on it**
   (§ *Backups between stops*, below).
8. **What a move takes away, and a settle no longer carried** (decision 7:
   `only_service_removed`, `settle_not_carried`), and the `meal_in_food_gap`
   reading.
9. **The visit's origin** (decision 6).
10. **Spare time's typed record** (decision 7): `spare_time_taken`,
    `spare_time_not_placed`, and the labelled windows with their room.
11. **A decided stop carried across an edited line** (§ *From pass 8b-1*).
    Done when: a test where only the minutes change keeps the settled place
    with the `info` issue, and one where the settlement changes drops it.

The package takes a minor version: the request's rider fields and the plan's
stops change shape. The run that closes it is route 2 with the request the
8a runs used ("snack breaks joined with resupply or viewpoint every 28km",
"quick 5min stops", "resupply about every 30 min as optional"), plus the hints
below.

## The evidence

### The rider's rhythm places the breaks

Run `20261118T073335Z-single-day-alt`. The rider asked for "snack breaks joined
with resupply or viewpoint every 28km" and "quick 5min stops". Breaks were
placed at whole riding hours (A-12); they landed near 22, 48 and 66 km only
because 22 km/h × 1 h is about 22 km. `resupply_every` steered the services
ranking alone, and the 5 minutes went to `stop_preferences`, which nothing
reads. The rider then corrected two breaks from 4 minutes to 10 and 15. The
report said the stops followed the rhythm, and no tool had read it.
**Repeated in `20261118T111127Z-single-day-alt`** (same request, same route):
`resupply_every: {km: 28}` steered the ranking only, the breaks again sat at
whole riding hours, and the 28 km held only because the rider's own stops
filled the gaps. The rider again corrected a break's minutes: the Dino snack at
km 64.7, from 4 to 10. It answers part of docs/plan/engineering.md § *A
rule-derived break is a proposal*: where the rider stated a pattern, the
pattern is the placement.

### A meal mark that falls in a food gap

Same run. The meal mark at 2 h riding fell at km 44–48, 10:15, inside a
56.5 km stretch with no food mapped (km 24.6–81.1). Only grocery shops were in
reach; a move reaches ±15 riding minutes, so the nearest restaurants (km 24.5,
km 81.1) were out of reach. The agent asked the rider at §4.1 (shop meal,
km 24 early, or a named meal at km 81), which worked but rested on the agent
noticing. Decision 7's `meal_in_food_gap` answers it.

### A short break settles on comfort where something worth a look is in reach

Run `20261114T144756Z-single-day` (the owner riding; engineering note § *What
the Bardo–Świdnica rider run found*): breaks sit at whole riding hours with the
budget split into equal shares, so v1 took a roofed shelter at km 16.1 and a
roofed bus stop at km 44.6, while the D-65 reading for the first break said
"km 16-17 holds 5 attraction, 3 rest … against none at km 15-16". The rider
rejected both and the agent settled them by hand to the Srebrna Góra viaduct
and Pieszyce palace. Rule breaks also ignored the rider's own stops: in v3 one
fell 2.8 km before the fortress visit and another 4 km after a 40-minute meal,
and D-63 made only the meal give way. Decisions 3 and 5 answer it.

**The lock case** (run `20261116T161840Z-single-day-alt`). The rider fixed a
break already placed — "stop at 48.0 is obligatory, don't move it", the meal at
Dino. As a request line with no minutes that is the zero floor, and D-63 makes
the rule meal beside it give way, so the meal's 30 minutes would vanish. The
agent joined the line with the rider's earlier "~30min" to keep them. The same
holds for any `locked_decisions` line naming a placed stop, since
`resolve-stops` reads those lines as stops too (D-72). Decision 3 answers it.

### What `candidate_weight` measures

`weights.candidate_weight` sums how completely a place is mapped, not what it
is (read 2026-11-17):

- **Rest places win breaks.** `roofed` and `seating` (+0.75 together) only ever
  apply to rest places, so a named shelter (2.0) outweighs a named viewpoint
  (1.5) — the shelter-over-viaduct result above.
- **`contactable` rewards services.** On route 2, 18 supplies places carry a
  `website` and one attraction does.
- **No term for the kind of place.** Slice 8's verdicts ("did not hold"): the
  rest break went to an artwork, the meal to a convenience shop scored like any
  named place, and the Zawonia shops lost to a shelter 1.6 km on. D-65's
  priority does not reach the weight either.

**The category radii against the reach budget.** Of route 2's 659 natural and
234 attraction candidates many lay 0.8–2.3 km off; under D-31 nothing more than
500 m off the track is reachable by a break whatever its position along the
route, so the palaces at Blizocin and Sucha Wielka at 1.6 km were searched for
nothing a plan could use. Decision 4 removes the budget; the radius is the one
bound.

### Resupply against a long food gap

Slice 8's triage, 2026-11-16, both runs on route 2: the food gap was 56.5 km
and the longest supplies gap 25.6 km, and the rider named Zawonia (km 64.5, 5
shops) and Siedlec (km 82.5, 2 shops) both times, though discovery held both.
"Snack breaks joined with resupply or viewpoint" and "resupply about every 30
min as optional" went to `stop_preferences`. The optional resupply list was a
scratch script: shops within 400 m per 11 km.

**A move that takes away the only service.** In the first run on route 2 the
agent moved break 1 from Rabat (km 22.3), the only shop between km 0 and the
meal at km 48, to a pond shore at km 24.5. The move fit A-18's window; nothing
said it removed the stretch's only resupply. In `20261118T111127Z-single-day-alt`
the rider's 5-min stop at Platforma widokowa (km 24.0) absorbed the rule rest
at Rabat (D-63), the only shop between km 2 and km 47; no tool reported it.
Decision 7's `only_service_removed` answers it.

### Backups between stops

Three runs on route 2 stated it unprompted (the quotes above, and Zawonia and
Siedlec named by the rider both times). Asking before reading what the rider
already said adds a question and answers nothing.

- **Backups between stops, from the places file.** Per stretch between planned
  stops, the supplies and food discovered in it, ordered by detour and capped
  by the `A-` count below, carried on the plan and listed in the report. They become stops only where the rider asked for
  stops (`resupply_every.as`). This replaces the scratch list.
- **Web research only where the day turns on it.** The services brief takes a
  stretch whose backups hold one option or none, and the meal, rather than
  everything the ranking put forward: procedure §5's rule made a selection in
  code.
- **§4.1 asks only when the request is silent** and the day holds a food gap,
  or a supplies gap longer than the rhythm — a reading `propose-stages` emits,
  like D-65's.
- **Its figures are an `A-` assumption** — how many backups — fitted on runs,
  not a separate mode beside the plan.

### A break adjustment that no longer applies

Slice 8, both runs. **The break half is built (package 0.6.0):** an adjustment
names its break by `break_id`, and one naming a break the variant no longer
holds is refused (`break_not_found`). **The place half:**
`adjustment-v1`'s meal settled to Dino was orphaned when a rider line named
that place, and only a note said so. **Repeated in
`20261118T111127Z-single-day-alt`:** `adjustment-v1` settled `d1-rest-3.00h`
to Dino km 64.7; the rider's later Dino line absorbed that break, and
`save-plan` built plan v2 without the adjustment and without a word.
Decision 7's `settle_not_carried` answers it.

### Spare time the rider gives

Slice 8's second run. "Yes, 20 min" became four `mandatory_stops` lines
`derived` from the answer (km 24.0, 42.2, 68.1, 90.5), spread along the route
rather than at the dense stretch the day ends in, onto places research had not
settled, and the rider saw them only in the final stop table. **The exchange
half is in the runtime texts** (2026-11-18): the placement is proposed in the
message that follows the merge (procedure §5, SKILL.md step 5c), and the
rider's yes is the words the stop lines quote. What was left — minutes the
rider gives entered the day only as `mandatory_stops` lines, and no step read
the §6 proposal back before `save-plan` — is decision 7's typed record and
refusal.

## Hints for the run, carried from slice 8

Rows of slice 8's guide (docs/plan/history.md § *What to say during the run*)
that its second route's second run left uncovered.

| When | What to say | What it exercises now | Observe |
| --- | --- | --- | --- |
| §1 | **A locked decision that names a place**, for example "lunch stays in the km 48 village". Say it at §1, not as a correction. | D-72's lock check, and `resolve-stops` reading the lock as a stop. | Whether the lock keeps the meal's minutes (decision 3) or takes the zero floor. |
| §10 | **A correction that moves or releases the lock.** | D-72: refused unless carried verbatim or named in `released` with your words. | The refusal, or the release in your words, in the new request version. |
| §4 | Ask for the **area-based variant**. | A-18's ±15 minutes and `AREA_OPTIONS = 3`. | Whether each break's three options are ones you would choose between. |
| §4.1 | **Yes to spare time, with a figure.** | D-68; where the minutes go is §6's proposal. | Whether the proposal is shown before the plan is saved, and whether it starts from the dense stretch the day ends in. |
| §9 | Nothing to say. Read the report. | The A-06 and `DEFAULT_GAP_THRESHOLD_M` rows of slice 8's verdicts: not a priority (owner, 2026-11-16). | Whether the report notes the ascent's dependence on the filter and the track's straight-line gaps. |

Retest what slice 8's second run failed: resupply the rider had to name. Not
yet shown in a run: a decided **place** kept across a re-run, so settle a place
and then correct the request.

## Deliberately not in this slice

- **A routed detour**: road distance from a routing engine would replace the
  straight line, but it is an external service and a new data transfer;
  docs/plan/future.md if a run shows the lower bound misleads.
- **A gap check between breaks** against the effort model (decision 1).
- **A meal stated by the clock alone** ("lunch around 13:00", decision 1).
- **The labelled set for the weights**: docs/plan/slice-9.md.
- **`toilets` as a first-pass reader** (owner, 2026-11-06); it is fetched on
  demand (docs/plan/slice-8b.md decision 8).
