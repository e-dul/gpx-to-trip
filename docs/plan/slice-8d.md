# Slice 8d — stop placement: the rider's rhythm, one merge of marks, and the detour as time

**Status: built in 0.14.0** (2026-11-19), tasks 1–11, P1–P24 decided. **A
first closing run was held on 2026-11-20** (`20261120T075846Z-single-day-alt`,
route 2, accepted by the rider). It is partial: its request differs from the
closing request below (27 km / 20 min, no `resupply_every`), and tasks 10 and
11 and four of the five hints went unexercised. Its placement findings, § *Closing run 1*,
await triage; its research findings are slice 9b's. Findings 1, 2 and 4
are built in 0.15.0 (2026-11-20); 3, 5 and 6 wait on the owner. Split
out of slice 8b on 2026-11-18, after the design; it runs before slice 8c
(PLAN.md § Slice order, owner 2026-11-19), so 8c's triage reads the
stop-placement notes against 8d built and its moves do not break what this
file cites. Its items came to 8b from slice 8a on 2026-11-17 (owner), when 8a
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
settles on. `resupply_every` stays a separate field (decided 2026-11-18), of
the same shape (owner, 2026-11-19: a resupply rhythm is a kind of break
rhythm): both are `StopRhythm {every, minutes, prefer}`. **A resupply rhythm
without `minutes` is backups**, the default, since a stop is time the rider did
not assign; with the rider's `minutes` each interval is a stop of that length
(P7): a shop stop's length is not a break's and not the effort budget's, and
no figure stands in for it. The `as: stops | backups` first designed here was
only whether `minutes` is present, so it went. "Resupply about every 30 min as
optional" is then `resupply_every` without minutes; "snack breaks joined with
resupply or viewpoint every 28km" is `break_every` with `prefer`.

### 3. One merge of marks, whichever model produced them

- **Marks**: rest marks from the rhythm or the effort model's hours; the meal
  mark from the stated meal or the effort model's 2 h; resupply marks from
  `resupply_every` with `minutes` only; the rider's own stops, fixed.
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
   settlement (D-83) carries no detour.
5. **Along the route**: no cost for a stop the rider named; for a rule break,
   bounded by the merge window. D-31's 0.2 weight goes.
6. **`resolve-stops`'** "within reach of km X" becomes "inside the window
   around km X". Its tie fix (D-55, built in 8b) stays.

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
  line naming a settlement ("20 min in Świdnica", D-83); `propose-stages` lists each day's labelled windows with the
  room left, and the agent proposes one. A plan holding no line for minutes the
  rider agreed is refused, `spare_time_not_placed`, unless the rider's release
  is recorded in their words, as D-72 takes a released lock.

## From pass 8b-1 (owner, 2026-11-18)

Decided in the triage of run `20261118T172107Z-single-day`
(pass 8b-1, deleted 2026-11-18: docs/plan/history.md; each item restates its evidence).

- **A placed break timed by where it was placed** (P1-13) moved to
  slice 8b task 16 and is built: a decided stop is reached after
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

## What this slice takes from docs/plan/engineering.md

Restated here (2026-11-19) so slice 8c's triage can delete or move those notes
without this file losing what it rests on. 8c checks each note against the
`D-` entries this slice records and deletes what they close.

- **"5 min per hour" became 3-minute breaks** (§ *What the Bardo–Świdnica
  rider run found*, run `20261114T144756Z-single-day`). The budget was
  3.31 counted h × 5 = 16.6 min plus a climbing surcharge of about 19 min, 36
  in all; the 30-minute meal came out of it first, leaving 6, split 2 × 3. The
  pacing also contradicts itself: the speed side charges no climbing for a
  rider's own `avg_speed_kmh` ("already contains it"), while the rest side adds
  A-12's surcharge on top of the rider's own `rest_minutes_per_hour`.
  **Closed by decision 1**: the meal sits beside the budget, and the climbing
  figure is the rider's to state, zero included. The contradiction stays where
  the rider states the hourly figure and not the climbing one; the A-12
  amendment says so (proposal P13).
- **A derived budget is a floor, and a rider's own times go above it**
  (L-11, docs/trip-planning/lessons.md). It asked four things. *Which direction
  is a defect*: below the floor is a warning, above it is the rider's
  (decision 1). *What the override is*: a stated rhythm or stated stops,
  checked against the floor rather than replacing it (decision 1); the
  `stop_minutes` parameter of `schedule.py:732` keeps D-14's "a caller who
  states a budget has decided" for callers outside the request, and is not
  read by `propose-stages` (proposal P12). *Whether a rider stop discharges the
  floor*: yes, a visit included (decision 1). *Whether spacing is a rule of its
  own*: deferred (§ *Deliberately not in this slice*). *Unmeasured climbing*:
  the day's `rest_time_ascent_unverifiable` already says the budget holds only
  its hourly part, and the floor is that budget (P11). L-11 lands with task 4.
- **A rule-derived break is a proposal to the rider, not a placed stop**
  (owner, 2026-11-15, from slice 7f's closing run): a rider who named every
  stop still got the rule's breaks beside them — an 11-minute break 0.4 km
  after a 30-minute stop, a 30-minute meal 0.7 km before the rider's lake stop,
  "close together and almost same place, could be merged". The note asked
  that it be a focused analysis, not settled in passing by a slice touching
  A-12, D-63 or §4.1. This slice is that analysis for three of its four
  questions: *what a merge is* (decision 3: one stop, several purposes, the
  longer length, the rider's minutes kept), *what it does to the budget*
  (decision 1), and *what stays derived* (the effort model where the rider
  stated nothing). *Where the proposition is put* is answered for the floor's
  shortfall only (§4.1, decision 1); a rule break put to the rider as a
  question rather than placed is not built here (proposal P14).
- **The final hour's rules reviewed together** is not taken. It touches this
  slice in one place, a rhythm mark falling in the final hour (proposal P10).

## Proposals to settle before the build

From the readiness review of 2026-11-19, each with the recommendation the build
takes unless the owner decides otherwise. **Decided by the owner on 2026-11-19: P1, P5
and P6 as recommended; P2 by decision 4.1, which already settles it.** P3, P4, P8,
P10 and P12–P17 as recommended; P7, P9 (option B, which amends P1) and P11 as revised.
P18–P23, task 7's design, put to the owner and accepted as recommended on 2026-11-19; P24, task 9's, option A.

| # | Question | Recommendation | Task |
| --- | --- | --- | --- |
| P1 **decided** | `PlannedStop.placement` exists (`StopPlacement`, D-40): `placed_by: rule \| decision`, and `reach_budget_m` (required), `reach_cost_m`, `within_budget`, `weighted_cost_m` from D-31. Decision 4 deletes their basis; task 3 asks for "which rule placed it". | `placed_by: rhythm \| effort \| decision`, the rule that placed the mark a merge kept (P9 drops `merge`: a merged stop shows it by its `purposes`). The four reach fields replaced by `detour_min` (decision 4.2) and `within_stop_time: bool \| None` (decision 4.4's bound); `weight` stays, now the purpose's. `PlannedStop.detour_min` is the one figure; `StopPlacement` cites it rather than repeating it. `PlannedStop.derived` is kept and unchanged. | 3, 5 |
| P2 **decided** | The stage-1 cut: `ranking.REACH_OFFSET_M` (500 m) is `DEFAULT_REACH_BUDGET_M / OFFSET_COST_WEIGHT`, and `NEAR_REACH_OFFSET_M` 800 m. | Decision 4.1: the category radius is the one bound, so both offset constants and the `out_of_reach` reason go from `ranking`. What research spends on is bounded by task 7 (research only where the day turns on it), not by an offset. | 5 |
| P3 **decided** | The overnight detour (`stages.py:577-599`) uses `OFFSET_COST_WEIGHT` too. | Out of scope: the overnight's detour stays as built, its constant moved to `stages`. Added to § *Deliberately not in this slice*. | 5 |
| P4 **decided** | "Comfort for a break, value for a sight" contradicts cases 1 and 2, where the rider took a viaduct and a palace for a break. | A break's weight is comfort plus value; `break_every.prefer` adds the weight of the preferred category for that purpose (case 3). The components, written as the `A-` entry before the fit, not after it. | 6 |
| P5 **decided** | `candidate_weight` also feeds D-65's per-bin reading (`weights.py:3`); the weight per purpose changes what D-65 reports. | D-65 reads the weight of the purpose of the mark it reports on. D-65 amended. | 6 |
| P6 **decided** | Task 11's match: `candidate_id` hashes the line's text (`resolve.py:654-664`), so an edited line has a new id and nothing pairs old with new. Two lines can share their place fields. | Pair a dropped decision with a new line only where exactly one new line has the same place fields — name, settlement, category, `at_km`, kind — and no decision of its own. Two or more: dropped, `stop_decision_not_carried` as today. | 11 |
| P7 **decided** | A resupply mark (`resupply_every` with minutes) that folds into nothing has no length (decision 3's *Lengths* covers rest marks), and a resupply rhythm is usually denser than a break rhythm, so most do not fold. | `resupply_every` takes the rider's `minutes`; without them it is backups, never a stop, so a stop's length is always the rider's and the agent asks at §1 where the rider wants stops. No fallback figure (AGENTS.md: no time the input did not provide). The minutes count toward the floor like any stop. | 2, 3 |
| P8 **decided** | A stated meal below A-12's 20-minute floor ("lunch, 15 min"): decision 1 checks it "against its own floor" without a code. | The rider's figure stands; `stop_time_below_effort_floor` carries a `meal` component with both figures. No second code. | 4 |
| P9 **decided** | The origin field (decision 6) has no name, and decision 6's three rows cover a visit only: a break's minutes can also come from the effort model (an effort break, a rhythm with no length, decision 1). | Option B: `PlannedStop.minutes_origin: rider \| source \| effort \| none` on every stop, naming where the length that stood came from (after a merge, the longer one's). The source id in `source_ids`. `none` with `duration_min` 0 is the stop ridden past. `placed_by` (P1) says where the stop is, this how long; they differ for a rhythm with no length (`rhythm`, `effort`), the lock case (`decision`, `effort`) and a merge whose longer length was the lower mark's. `merge` leaves `placed_by`: decision 3's added purpose is `PlannedStop.purposes` (`rest`, `meal`, `resupply`, `visit`), and more than one is a merge. Decision 6's rule stays: a visit never falls back to `effort`. | 3, 9 |
| P10 **decided** | A rhythm mark in the final riding hour, which the effort model leaves unbroken (A-12, `unbroken_tail_h`). | Placed: the rider's rhythm outranks the rule's tail. The tail still bounds the effort budget and the effort model's own marks. A-12's amendment says so; § *The final hour's rules* stays open. | 3 |
| P11 **decided** | Unmeasured climbing (a GPX without elevation; the route summary reads "ascent unknown", never 0) understates the floor. | Nothing added: the day already carries `rest_time_ascent_unverifiable`, and the floor is the budget it describes. | 4 |
| P12 **decided** | `schedule.evaluate_day`'s `stop_minutes` replaces the derivation (D-14). | Kept for callers outside the request; nothing in `propose-stages` passes it. Noted in the A-12 amendment, no new rule. | 1 |
| P13 **decided** | A rider stating `avg_speed_kmh` and `rest_minutes_per_hour` but no climbing figure still pays A-12's surcharge. | Kept: None means A-12's five (decision 1). Reported in `pacing.sources` as `default`, so a reader sees it was not the rider's. | 1 |
| P14 **decided** | A rule break beside a rider stop as a question to the rider rather than a placed stop. | Not built: the merge folds it (decision 3), and the floor's shortfall is the one proposition (decision 1). The rest goes back to engineering.md for 8c's triage with this slice's answers. | — |
| P15 **decided** | Fixtures for the fit: cases 3 and 5 name no run, and the places come from untracked runs on a private route. | Slice 8's two runs are `20261116T120150Z-single-day-alt` and `20261116T161840Z-single-day-alt` (docs/plan/history.md); which holds each case is read from the runs at task 6 and named in the table. Each case a fixture of OSM places with name, tags, `offset_m` and `at_km` relative to the mark; no track geometry, no rider text. | 6 |
| P16 **decided** | `_afford_meals` (fewer meals when the budget is short) loses its reason once the meal is beside the budget. | Deleted with task 1; a meal always gets its minutes. | 1 |
| P17 **decided** | D-63's direction changes: today a rider stop absorbs a break only if at least as long; the merge folds the lower into the higher and keeps the longer length. | D-63 superseded by the merge's `D-` entry rather than amended. | 3 |
| P18 **decided** | Where task 7's backups live. | `DayPlan.backups: list[StretchBackups] \| None`, one per stretch between stops (start, each stop with a position, end), `found` before the cap, `places` as `NearestCandidate`; None is a day nothing computed. The stops' own places left out, read from `StopPlacement.place_ref`, added for it. | 7 |
| P19 **decided** | How many backups. | A-20: three per stretch, food and supplies together, by detour. | 7 |
| P20 **decided** | When they are computed. | By the placement step in `propose-stages` and `adjust-variant`; `save-plan` carries them unchanged; `validate-plan` does not recheck. | 7 |
| P21 **decided** | "The report lists them." | `save-report` writes *Backups between stops* from the plan, a line per stretch, no marker. | 7 |
| P22 **decided** | Research only where the day turns on it. | Option A: the services' triggers are `meal` and `sole_backup` from the selected day; `need` and `dependency` go with `LONG_GAP_KM`; D-82 superseded by D-88; `rank-candidates` refused without a selection, its span the day's, `--from-km`/`--to-km` gone. Recorded rankings load with their old triggers null. | 7 |
| P23 **decided** | When §4.1 asks about services. | `supplies_gap` in `readings` where the request states no `resupply_every` and a day's stretch with no `supplies` place is longer than `break_every`'s interval, else an hour's riding; the food half is task 8's `meal_in_food_gap` in the same list. | 7, 8 |
| P24 **decided** | How a source's minutes reach a stop (task 9's `source` row): no path set one. | Option A: through the request (D-60) -- the rider's yes to §5's proposal is a line whose reading carries `minutes_source_ids`; `resolve-stops` checks each against the run's register. Option B, `propose-stages` reading the merge, rejected. | 9 |

## The tasks

In the order that makes each next one safe.

Each new `Issue` code, field and `D-` entry is named in the decisions above or
in § *Proposals to settle before the build*. **Spec** names the entries a task
records, amends or supersedes in docs/specification.md.

1. **The effort model's rider fields** (decision 1): the climbing field, and
   the meal beside the budget. **Built 2026-11-19**, versioned 0.14.0:
   `RiderFacts.rest_minutes_per_climb_step`, the meal beside the budget,
   `StopPlan.break_budget_minutes` (the floor task 4 reads), `_afford_meals`
   deleted; A-12, D-14, D-34 and D-54 amended.
   Spec: A-12 amended (P10, P12, P13).
   Done when: a test where `rest_minutes_per_hour: 5` on run
   `20261114T144756Z-single-day`'s day gives 5 per hour to breaks and the meal
   its own 30, not 2 × 3; a climbing figure of zero removes the surcharge;
   `_afford_meals` is gone (P16).
2. **The break rhythm and the resupply rhythm as one `StopRhythm`** (decision
   2, P7), read by `propose-stages`.
   Spec: D-81 amended (both rhythms are preferences, not rider facts, so D-54
   is untouched). **Built 2026-11-19**, versioned 0.14.0: `StopRhythm`
   for both fields, the pre-0.14.0 bare interval read as `{every:
   <interval>}` (backups), the readers (`rank-candidates`, `query-places`) on
   `.every`. `propose-stages` reads them in task 3, which places by them;
   until then they are recorded and not yet placed.
   Done when: the closing request's three lines save as `break_every:
   {every: {km: 28}, minutes: 5, prefer: [supplies, attraction]}` and
   `resupply_every: {every: {minutes: 30}}`, and `stop_preferences` holds
   neither.
3. **The merge of marks** (decision 3), replacing `absorb_breaks`. **Built
   2026-11-19**, versioned 0.14.0: `derive_stop_plan` merges in one pass
   (`_merge_marks`); the rhythms ride on `TripPacing`, so the split, the
   adjustment's replay and the validation place by them too;
   `PlannedStop.purposes` uses `StopKind` (`attraction` for a visit);
   `StopPlacement.placed_by: rhythm | effort | decision`, a recorded `rule`
   read as `effort`, and a rule stop that took no place carries a placement
   with its figures unknown; `AREA_STRETCH_H` moved to `schedule`; D-85
   supersedes D-63, D-40 and A-18 amended. Found in the build: a mark due at
   the same riding time as a higher one goes first and folds, so ties are not
   decided by float noise; a break folded into the rule's meal is the meal's
   and takes no share of the budget, or the meal would swallow it (the
   "3-minute breaks" fault again). Each stop carries `placement.placed_by`,
   which rule placed it (P1), and `purposes`, what it serves (P9), so the
   report's day table reads both from the stop, not from prose.
   Spec: D-85 superseding D-63 (P17); D-40 and A-18 amended.
   Done when: tests over the evidence's cases — a rider stop at km 24 pushes a
   28 km rhythm break to km 52; a rest mark 2.8 km before a 40-minute visit
   folds into it; the lock case keeps the meal's 30 minutes; frequent breaks do
   not move the meal; a rhythm with no length takes the effort budget's share;
   a mark in the final hour is placed under a rhythm (P10).
4. **The floor** (decision 1): `stop_time_below_effort_floor`, and the
   proposal it hands §4.1. **Built 2026-11-19**, versioned 0.14.0:
   `schedule._effort_floor`, in the day's violations; §4.1 in the skill and
   the procedure; A-12 and L-11. Found in the build: a rider's line with no
   minutes that nothing folds into reset the break clock and left the effort
   model's own day below its floor, so it now resets nothing (D-85);
   breaks holding a rounded share of the budget are allowed half a minute
   each. Left: `validate-plan` does not recheck the floor on a day changed
   after `propose-stages` (L-11).
   Spec: A-12's amendment cites it. L-11 updated to say it landed here.
   Done when: a day whose rhythm breaks and rider stops sum below the effort
   budget carries the warning with both figures and the meal component (P8);
   the finding never adds a stop.
5. **The detour as time** (decision 4): `detour_min`,
   `detour_exceeds_stop_time`, the settle bound, `resolve-stops`' window, and
   the offset cut gone from the ranking (P2). **Built 2026-11-19**, not yet
   versioned: D-86 supersedes D-31 (retired), A-18, D-25, D-32's use, D-40,
   D-49's wording and D-65 amended. `stops.detour_min` and `window_km`;
   `PlannedStop.detour_min`; `StopPlacement.within_stop_time` in place of the
   four reach fields; `StopSearch.window_km`; the day timed again with its
   stops' detours as riding (`assumptions.stop_detours`); the ranking's
   `out_of_reach` cut and `near_reach` gone; `resolve-stops` loses
   `--reach-budget-m` and records `window_km`; `query-places` and
   `query-break` list `detour_min`. Records saved before 0.14.0 read with the
   reach fields dropped. Found in the build: with nothing costed along the
   window, equal candidates tied, and a break the agent moved took a place
   back at its old mark, so the last tie-break is the nearer place. Left:
   an arrival does not count the detours of the stops before it (the day's
   end time does); `query-break` has no legs and times its window on the
   flat.
   Spec: a new `D-` superseding D-31; A-18 amended (its options inside the
   window and the category radius).
   Done when: the report reads "XYZ 15 min (5 min detour)" and the day's time
   holds the detour; a settle refuses to auto-place a candidate whose detour
   exceeds the stop's minutes and offers it as an option; a stop over a
   settlement has no detour; `DEFAULT_REACH_BUDGET_M`, `reach_cost_m`,
   `REACH_OFFSET_M` and `NEAR_REACH_OFFSET_M` are gone from `stops`, `resolve`
   and `ranking`.
6. **The weight per purpose** (decision 5), fitted on both routes. **Built
   2026-11-19**, versioned 0.14.0: A-19's figures in `weights.py`, read
   for the stop's purpose by matching, area options, readings, decided stops
   and `query-break`; a break rhythm's `prefer` rides on the rule stop; the
   rider's `interest_categories` enter the weight; D-87 supersedes D-32
   (retired), D-65 amended. The fit: `tests/fixtures/places/weight-cases.json`
   holds every candidate inside each case's window from its run, and replays
   D-31's pick for all five as the runs recorded it. Cases 2-5 reproduce the
   rider's pick; case 1 takes Fort Ostróg, a fortress on the track, with the
   viaduct tied second -- accepted as "a sight, not the shelter" (owner,
   2026-11-19). P5 was moot: D-65's readings count places and never read the
   weight.
   Spec: the components as an `A-` entry (P4); D-32 superseded; D-65 amended
   (P5).
   Done when: the five cases of decision 5's table pass as unit tests over
   their fixtures (P15), with the weights recorded before the fit is run.
7. **Backups between stops, and research only where the day turns on it**
   (§ *Backups between stops*, below). **Built 2026-11-19**, not yet
   versioned, as P18–P23 (owner, 2026-11-19: recommendations accepted):
   `DayPlan.backups`, `stops.day_backups`, `StopPlacement.place_ref`,
   `BACKUPS_PER_STRETCH`; the ranking's `meal` and `sole_backup` triggers and
   `thin_stretches`, `rank-candidates` reading the selection
   (`ranking_without_selection`, `ranking_day_not_selected`,
   `ranking_without_backups`, `stretch_without_backups`); the `supplies_gap`
   reading; the report's *Backups between stops*; `read_selected` moved to
   `cli_support`. A-20 and D-88 recorded, D-82 retired; procedure §4.1 and §5,
   the skill, the services worker and QuickStart amended. Not yet shown on a
   run: whether three backups by detour read as a choice (A-20's revisit).
   **Offline replay** (2026-11-19, scratch copy of
   `20261118T111127Z-single-day-alt`, stages-v5, `1d-preferred` ranked through
   `rank_candidates`, since `select-variant` now refuses it: the meal beside the
   budget pushes it past the duration limit, task 1's known effect). Its six
   stretches hold 16, 4, 2, 8, 10 and 13 backups, so no `sole_backup` fires and
   services research shrinks to the meal; the meal folded into the rider's
   km 42.2 stop finds no food within ±5.5 km (A-18's window at 22 km/h), the
   km 24.6–81.1 food gap, which task 8's `meal_in_food_gap` reads. The request
   states `resupply_every`, so no `supplies_gap` reading, as designed.
   Spec: the backup count as an `A-` entry; procedure §5's selection rule
   cited from it.
   Done when: the plan carries, per stretch between stops, the supplies and
   food discovered in it by detour, capped by the `A-` count, and the report
   lists them; the services brief holds only stretches whose backups hold one
   option or none, and the meal; §4.1's reading fires only where the request
   is silent and the day holds a food gap or a supplies gap longer than the
   rhythm.
8. **What a move takes away, and a settle no longer carried** (decision 7:
   `only_service_removed`, `settle_not_carried`), and the `meal_in_food_gap`
   reading. **Built 2026-11-19**, versioned 0.14.0: D-89 for the two
   findings, D-88 states the reading; the merge records where each folded mark
   was due (`folded_at_km` on `break_absorbed_by_rider_stop`). Decided within
   the go: food and supplies counted per category, so a café does not stand in
   for the shop; a settle onto a place of the same category, and a decline, take
   nothing away; `settle_not_carried` is `info` where a rider's stop holds the
   place and `warning` where none does; the meal reading fires whatever the
   request says. **Offline replay** (the scratch copy of
   `20261118T111127Z-single-day-alt` above): `1d-preferred`'s meal at km 42.2
   reads `meal_in_food_gap` with food at km 24.6 before and km 81.1 after, the
   evidence's gap; `only_service_removed` does not fire for the Platforma fold,
   since under D-86 the stretch also holds Sklep spożywczo-przemysłowy (km 19.0,
   0.7 km off), which D-31's 500 m reach hid — the unit tests carry the
   evidence's case on its own figures.
   Done when: tests over the evidence's cases — the move from Rabat (km 22.3)
   to the pond shore, the Platforma stop absorbing the Rabat rest, the meal
   mark at km 44–48 inside the km 24.6–81.1 food gap, `adjustment-v1`'s Dino
   settle on a place a rider line now holds.
9. **The visit's origin** (decision 6, P9). **Built 2026-11-19**, versioned 0.14.0, with P24 option A
   (owner, 2026-11-19: a source's figure reaches the day through the request,
   D-60 kept): `PlannedStop.minutes_origin`, set by the merge (the longer
   length's), `StopAddition.minutes_origin`, `StopReading.minutes_source_ids`
   (refused without minutes; `resolve-stops` refuses an id the run's register
   does not hold, `minutes_source_not_recorded`); the compact row's
   `minutes_origin`; `run_sources` and `worker_result_paths` moved to
   `cli_support`. D-90 recorded, cited from procedure §1, §3.1, §5 and §6.
   Spec: one `D-` entry for the three-row rule, cited from §1, §3.1, §5 and §6.
   Done when: a stop with the rider's minutes, one with a source's, an effort
   break, and a visit with neither each carry their `minutes_origin`, and the
   last is zero, not the effort share.
10. **Spare time's typed record** (decision 7): `spare_time_taken`,
    `spare_time_not_placed`, and the labelled windows with their room. **Built 2026-11-19**, versioned 0.14.0: `SpareTimeTaken`
    `{day, minutes, stated, lines, released}` on `TripRequest`, self-quoting
    (no `stated` key), its lines checked against `mandatory_stops` until
    released, one entry per day; `request.spare_time_issues` in `save-plan`,
    joined by `candidate_id`, refusing fewer placed minutes than agreed;
    `spare_time` entries' labelled `windows`, the one the day ends in first.
    D-68 amended, the release citing D-72. Decided within the go: `lines` names
    which stop lines hold the minutes, since nothing else told a spare-time
    line from any other; a release takes the rider's words on the entry, not a
    separate list.
    Spec: D-68 amended; the release cites D-72.
    Done when: `save-plan` refuses a plan with agreed minutes and no stop line
    holding them, and accepts it with the release in the rider's words.
11. **A decided stop carried across an edited line** (§ *From pass 8b-1*, P6). **Built 2026-11-19** in 0.14.0: `resolve._carry_decisions`
    pairs a dropped decision with the one line reading its place fields that no
    other decision claims, `stop_decision_carried_across_edit` (info); two such
    lines, or a changed field, drop it; the warning names `settle-stop`. D-55
    amended.
    Done when: a test where only the minutes change keeps the settled place
    with the `info` issue, one where the settlement changes drops it, and one
    where two new lines share the place fields drops it.

The package took a minor version, 0.13.0 to 0.14.0, once at the end (2026-11-19), since
no run fell between tasks: the request's rider fields and the plan's stops
change shape. A-12's meal beside the budget lengthens every default day by its
meal's minutes, so existing expected durations change with task 1; that is
the rule changing, recorded in the A-12 amendment, not an assertion weakened.
The run that closes it is route 2 with the request the 8a runs used ("snack
breaks joined with resupply or viewpoint every 28km", "quick 5min stops",
"resupply about every 30 min as optional"), plus the hints below. Where a
task's check can be shown without the rider, an offline replay of a recorded
run comes first (docs/plan/slice-9.md).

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
  stops (`resupply_every` with `minutes`). This replaces the scratch list.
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

## Closing run 1 (2026-11-20)

Run `20261120T075846Z-single-day-alt`, package 0.14.0, route 2. The request:
start 08:00, `max_finish_time` 15:10, 22 km/h, `break_every {every: {km: 27},
minutes: 20, prefer: [supplies, attraction]}`, `interest_categories:
[attraction]`. At §4.1 the rider declined three sights (request v2). At §10
the rider added two stop lines, Platforma widokowa at 15 min and Pałac Kornów
at km 90.5 (request v3). Plan v1 validated at exit 0 with two warnings and was
accepted. Offline replays ran on a scratch copy of the run. `uv run pytest`
passed: 1261 tests.

### Findings, by impact

1. **A declined place is still placed as a stop.** Only `save-research-plan`
   reads `preferences.declined_places`; the ranking, `propose-stages`,
   `adjust-variant`, `save-plan` and `validate-plan` do not. Replay: with
   Platforma widokowa (node/11221890615) declined and its line removed,
   `d1-rest-1.23h` still settles on it, and no issue is raised. This is
   rider-visible and breaks a stated preference. **Built 2026-11-20 in
   0.15.0** (D-67 amended): `RiderPreferences.declined_keys` feeds the
   placement's `exclude`, `resolve-stops` refuses a line naming a declined place
   (`stop_line_names_declined_place`), and `validate-plan` gains
   `stops_avoid_declined_places` (fail). Replayed on a scratch copy: the break
   takes NATURUM (km 24.5) instead, and the Platforma line is refused.
2. **The coordinator published a wrong finish.** The response's `days` rows
   put `arrival` (buffer-free) beside `finish_time` / `day_end_time`, which
   include the buffer, with no label telling them apart. The coordinator added
   the 45 min buffer a second time and told the rider "15:05, 5 min of room".
   The real figures were 14:21 with 49 min of room. It was corrected in the
   report and in a `lesson` note. The fix belongs in the response (a labelled
   field, or `finish_time` without the buffer beside it), not in more prose in
   the skill. **Built 2026-11-20 in 0.15.0**: the day's `schedule.end_arrival`
   (with `end_arrival_date_offset_days`) is buffer-free and in the response's
   `days` rows. Procedure §9 and the skill's step 4 name which time is which.
   Replayed: `end_arrival` 13:41, `finish_time` 14:26, buffer 45 min.
3. **A break's `prefer: [supplies]` cannot beat a named sight** when the
   request lists `attraction` in `interest_categories`. A-19 gives a shop no
   kind term for a break, so an unnamed shop scores 1.75 (preferred only)
   against Pałac's 3.25 (sight, named, documented, priority). Replay with
   `prefer` narrowed to `[supplies]`: `d1-rest-3.23h` still takes Pałac, 932 m
   off the track. The rider's "snack breaks … at shops etc." took a manual
   settle. This is a sixth case for A-19's revisit and the labelled set of
   docs/plan/slice-9.md.
4. **An arrival omits the detours of the stops before it** (task 5's *Left*,
   now shown on a run). Pałac Kornów is published at 13:11. Counting the
   earlier detours (1.3 + 1.7 + 0.1 min) gives 13:14. The day's end time does
   count them. **Built 2026-11-20 in 0.15.0** (D-86 amended):
   `stops._count_earlier_detours` shifts each arrival over the day's final stops
   in riding order. Hours are still read at the arrival before the shift.
   Replayed on the unadjusted proposal: Dino 10:25 → 10:26, Pałac Kornów
   13:11 → 13:19, the latter after 8.1 min of earlier detours, the 5.1-min Pałac
   among them.
5. **A meal stated by length alone has no field.** "single stop for a major
   meal ~30min" names no place, so it is not a stop line (decision 1). It went
   to `stop_preferences`, which nothing reads; the effort model's 30 min matched
   only by coincidence. It sits beside the deferred "meal by the clock alone".
6. **The rest clock resets from the meal's mark, not from its place** —
   open, possibly by design. `_merge_marks` sets `clock["any"] = mark.h`.
   With the meal mark at 2.00 h (km 44) settled at Dino (km 48), the next
   rhythm break fell due at km 71, 23 km after the stop the rider actually
   made. Decision 3 says "from the last stop placed".

The run's four research findings moved to docs/plan/slice-9b.md § *From
slice 8d's closing run 1* (owner, 2026-11-20): the ranking keeping declined
places, `plan_inputs_are_current` after a stop line added past research, the
worker contract's `kind` example, and the sights worker against narrowed
`claims`.

Judgement calls of the coordinator, unchecked by any tool: Pałac Kornów's
5 min were read from an earlier quote ("quick 5min stops in interesting
places"), so the stop carries `minutes_origin: rider` although its own line
states no length. "cut snack breaks to 20min each at shops etc." kept
`prefer: [supplies, attraction]` rather than narrowing it to `[supplies]`.

### Coverage

| Task | Shown | Result |
| --- | --- | --- |
| 1 | yes | Meal 30 min beside 40 min of breaks |
| 2 | yes | `break_every` saved as `StopRhythm` |
| 3 | yes | Rider stop at km 24 absorbed the km 27 mark; the meal's precedence held; reset is finding 6 |
| 4 | yes, not triggered | Breaks 40 min against `break_budget_minutes` 38.4 |
| 5 | yes | `detour_min` and `within_stop_time` held; day end counts detours; arrivals do not (finding 4) |
| 6 | yes | Viewpoint over shelter at break 1; finding 3 at break 2 |
| 7 | yes | Backups in the report; services research shrank to the meal; no `supplies_gap` (longest gap 23.4 km < 27) |
| 8 | partly | `meal_in_food_gap` fired with food before and after as in the evidence (km 24.6 and km 81.1); `only_service_removed` and `settle_not_carried` not triggered |
| 9 | partly | `rider` and `effort` shown; `source` and `none` not |
| 10 | no | `spare_time` outcome `suggest`, not asked |
| 11 | no | |

Hints: the rider did not have to name resupply (the backups covered it).
Unexercised: the lock at §1, its release, the area-based variant, and a yes
to spare time.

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

- **The overnight area's detour** (`stages.py:577-599`): it stays as built,
  `0.2 × along + 2 × offset` folded into the day's distance (P3).
- **A rule break put to the rider as a question** rather than placed (P14).
- **A routed detour**: road distance from a routing engine would replace the
  straight line, but it is an external service and a new data transfer;
  docs/plan/future.md if a run shows the lower bound misleads.
- **A gap check between breaks** against the effort model (decision 1).
- **A meal stated by the clock alone** ("lunch around 13:00", decision 1).
- **The labelled set for the weights**: docs/plan/slice-9.md.
- **`toilets` as a first-pass reader** (owner, 2026-11-06); it is fetched on
  demand (D-84).
