# Specification: Stops

A day's stop time: the budget, the food, the criteria that place a derived
stop, and the merge of marks. The requirements and assumptions every
topic reads, and the index of decisions, are in [index.md](index.md).

### D-14 — Rest and meal stops are derived when the user states no stop time

**Rule.** Every day's budget and food are derived from A-12 and each stop
placed along the track; a rider's stated minutes per hour
(`rider.rest_minutes_per_hour`) replaces A-12's hourly figure, a stated figure
per 200 m climbed (`rider.rest_minutes_per_climb_step`) its climbing one, and a
stated food rate (`rider.food_minutes_per_hour`) its food one, leaving the rest
of the derivation standing. The parameters travel with the result, as a
speed-model estimate does (D-05). The budget is the breaks'; food is a rate
beside it, A-12's rate over the same counted riding, shared between the meals
as the budget is between the breaks. The exclusion of the final hour is
applied along the track, not to the day's totals.

**Why.** R-03 requires meals and other stops in the day budget. Left silent,
the budget is zero, which makes a day of riding look like a day of touring and
puts the error in the one figure a reader acts on — the finish time. A derived
figure that reports its rule is a stated assumption; a zero is a wrong
measurement.

The exclusion of the final hour is applied along the track because a day that
climbs early and descends to the finish and a day that climbs at the end have
the same totals and different final hours.

Food follows the rest model (owner, 2026-12-01).

**Rejected.** A meal served out of the budget, on the reasoning that eating is
resting: it turned a rider's "5 min per hour" into two 3-minute breaks,
because a rider giving a rate per hour means breaks.

**Rests on.** R-03, A-12.

**Detail.**

- A meal's length varies with the day (one of 52 at 4.5 h of riding, two of 30
  at 5.06 h). A meal whose length the rider gave keeps it — a line's figure, a
  meal rhythm's minutes (D-81) — and the others share what is left; the model
  proposes, the rider adjusts.
- A mark the budget or the food cannot pay for is no stop, and is said
  (`rest_stops_rounded_away`, `meal_stops_rounded_away`). Time the rule does
  not derive is named beside them (D-38).
- A derived stop is a position, not a place. Before anything is searched,
  nothing has been looked up there and the stop says so. Once a run has
  searched, it either takes a place in reach of that position or records what
  was searched for and not found; the sentence about nothing being known stops
  being available either way (D-25).

### D-14a — The break budget and the food are floors, and a shortfall is told

**Rule.** Each rate is a floor, and the day promises totals (owner,
2026-11-23; food 2026-12-01). After the merge (D-85) the breaks are read
against the budget and the food against the food owed, a stop's minutes
counted once, to one purpose. A break shortfall of more than 5 minutes, and
beyond the rounding, is put to the rider after research, in the message after
the merge, on the day as the rounds before research left it, and after a
change (procedure §5, §10), and nothing else asks about a fold. Food below its
floor by as much is told, never asked (`food_time_below_model`): the model's
own meals always meet it, so only what the rider gave or placed makes it
short. **Within 5 minutes nothing is said** (owner, 2026-12-08).

**Why.** A run told 40 against 41 and 30 against 33, «effectively there»,
«just for your information», among seven exchanges about figures before the
first proposal. The next run on that route told one shortfall, 10 min of food
against 33, and nothing within the 5 (2026-12-09).

The figures' sentence is the issue's message because a run searched the
specification for this entry twice (8.6 KB) to put a shortfall to the rider.
The words around it name no stop to change and promise no minutes because an
added 6-minute break left a 5.9-minute shortfall as it was or made it 19.9.
They follow the day's stops, shown first, and say which of them the breaks
are, because a rider told "two 5 min breaks" of a day never shown asked how the
figure was known before any stop was set, and their shop stops, which count as
food, left it where it was (owner, 2026-12-02).

**Rejected.** Asking "lengthen the breaks at km 28 and 68?", minutes a change
does not keep; "either change moves or resizes the other breaks", false under
a timed rhythm; whole meals of a fixed length, food a count while rest is a
rate (4 h 50: one 30-minute meal against 57 owed); food asked in the breaks'
form, about a length the rider had just given; food stops shortening the
meals, a rule rest does not have.

**Rests on.** D-14, D-85.

**Detail.**

- **What counts as food.** The meals, resupply stops and a rider's stop of a
  food kind or holding the meal are food, every other stop rest. The one split
  is a day under one meal interval, whose middle stop keeps the only break's
  share beside the meal's.
- **The figures' sentence is the issue's message**, the approved wording
  below, so the agent says it as given rather than rebuilding it from this
  entry. The rest of the words are the agent's. They hold the minutes held, the
  model's figure and the assumptions it comes from, then three choices — more
  time, reviewing those assumptions, or leaving it — with a changed day
  recomputed, and name no stop to change and promise no minutes. They follow
  the day's stops, shown first, and say which of them the breaks are, by the
  split above, which each stop's kind carries.
- Approved on a recorded run with a fortress ridden past (owner, 2026-11-22):

  > Your breaks total 35 min. The model suggests about 41 for this day: 10 min
  > for each of the 2 h 14 min of riding it counts (22), plus 5 min per 200 m
  > over 742 m of climbing (19). It doesn't count the last hour of riding.
  >
  > You could add a break, change those assumptions if they don't fit you, or
  > leave it. If anything changes, I'll show you the recomputed day.

- Food below its floor takes the same facts and no choices, as drafted on a
  recorded run's stated 20-minute meal (owner, 2026-12-01):

  > Your meal is 20 min, as you asked. For a day like this the model plans
  > about 57 min of food stops: 15 min for each of the 3 h 49 min of riding it
  > counts, leaving out the last hour. A longer meal or a snack stop would
  > cover the other 37, if you want them.

- A meal folded into a sight names the stop instead ("The meal falls at the
  palace, a 5-min stop.").
- **Every day's figures are kept** (owner, 2026-12-19) in
  `schedule.effort_model_minutes` and `validate-plan`'s `days[].load`, and
  the report says *short* where the warning fires, *met* where the minutes
  reach what is owed, and within the 5 minutes the two figures with no word:
  a run's told 6-min food shortfall had been in no report (2026-12-15), and
  «31 min, the effort model owes 34 min: met.» read as false on a run whose
  rider kept 31 (owner, 2026-12-23).

### D-33 — A derived stop states the criterion that placed it, and the terrain it only happens to follow

**Rule.** Every stop the rest rule places carries a `criterion`: the
riding-time mark that placed it, the meal interval, the stretch since the
previous stop, the climbing over that stretch with its steepest leg, and
`placement_reads_terrain: false`. The stop's note opens with the same thing in
prose, because the note is what reaches a plan and a reader meets it there.
**The terrain is stated, never used.** **Only whole legs inside the stretch are
counted**; a day supplied as bare figures has one leg, no leg fits inside any
stretch, and the stop says its terrain is unresolved rather than reporting the
whole day's climbing as what it follows. **A matched stop keeps its
criterion**: the placement step rewrites a stop whole (D-25), and the note it
writes opens with what placed the stop before saying what was found there.

**Why.** **The fault is a reading the rule invites and does not support.** On
a recorded run the km 10.88 break landed immediately after the route's
steepest kilometres, and the rider read it as a response to the climb. It was
the 1.0 h mark. Elevation enters the stop *budget* — 18.79 of that day's 57.57
stop-minutes came from 751.5 m of counted ascent — but never the *placement*,
and nothing in the plan said so. The same run's third stop is the other half
of it: the 3.0 h mark fell at km 36.32 where the terrain is mild, so the stop
looked forced to a distance, because it was.

Whether placement should consider terrain at all is a change to the rest rule
and so to A-12, and this is not it. The figure exists so a rider can tell a
decision from a coincidence, which is what neither the plan nor the report
could do before.

A leg that straddles the stop carries climbing from past it, so counting it
would describe route the rider has not reached, and prorating it would assume
the climbing inside it is spread evenly, which the leg does not say.

A note reading "found at a café" does not say why the break is there at all.

**Rests on.** A-12, D-25.

**Detail.** The `criterion` field stays on the schedule's own stop and is
dropped on the way into the plan like `after_h`, the plan carrying it as the
opening of the note.

On the single-day route a stop says:

| Stop | Mark | Stretch | Climb | Steepest |
|---|---|---|---|---|
| rest | 1.0 h, km 10.88 | km 0–10 | 253 m | km 9–10, 76 m |
| meal | 2.0 h, km 21.87 | km 11–21 | 304 m | km 17–18, 71 m |
| rest | 3.0 h, km 36.32 | km 22–36 | 97 m | km 33–34, 23 m |

### D-38 — A day's stop time is one budget plus named additions beside it

**Rule.** A day's stop time is a derived budget (D-14) and, beside it, one
addition per stop the rule does not derive. The budget's own assumptions are
untouched — counted hours, counted ascent, the excluded tail, the rounding.
The schedule reports `stop_budget_minutes`, `stop_addition_minutes` and the
`stop_time_h` they sum to. An addition is a request line the rider approved,
resolved by §3.1 into a stop candidate (D-60), and it is the day's stop that
answers that line: its `candidate_id` names the line, its `placement` what
placed it (D-40), its `minutes` the length, stored once. `propose-stages`
reads the one candidate for the addition and the stop it places, so the
minutes are stated once and read twice (D-02c). One given no length counts
as zero and says so.

**Why.** D-05. With two modes and not three, a day that gained a researched
visit had to restate its whole stop time as stated — a recorded run passed 98
minutes for a figure 58 minutes of which A-12 derived, and the saved day then
read "stated by the caller" for all of it. Nothing was retyped and no
arithmetic was wrong; what was lost was the derivation, and no check saw it
because every check recomputes the budget from the plan's own stops.

**Rests on.** D-05, D-14, D-60.

**Detail.** What it does not decide: whether a stop with no riding after it
belongs in the riding day's budget at all. That is the other half of §6's
question and is open.

Amended 2026-12-20 (0.70.0): until then each addition was also stored in
the schedule's `stop_additions` beside the stop it is, a stop's minutes
stored twice; over 435 recorded additions every one was one stop with the
same minutes.

### D-39 — A stop with no riding on one side of it is not a break in the day

**Rule.** A stop with no riding on one side of it, before the day's first
metre or after its last, is time off the bike at that end of the day, not a
break: its part is the one the plan read (D-107), else its position against
the day's own span, with a 100 m tolerance for D-07's snapping, one rule the
day's load and validation both call. Its time is `off_ride_time_h`, beside
riding, stops and buffer: inside `total_time_h`, outside `riding_day_h`,
which is what `max_day_duration_h` bounds, because that limit is a limit on
the day the rider rides. It is reached off the bike, with no detour (D-86):
a before-ride stop moves the day's start, an after-ride stop arrives when
the riding ends.

**Why.** The rest budget exists to break up riding, and there is no riding on
one side of these stops to break up. In a recorded run a 40-minute visit at
km 64.651 — the end of the track — spent the day's rest budget and competed
against a fortress at km 19.6 and an hour's wandering for the same 8 h limit.

A-12 is decided with this rather than after it. The rest rule already excludes
the final hour of riding from the budget it derives, for the same reason; this
is that thought carried to the edge, so the two are one rule read at two
scales.

A day that counts a break twice reads as a long day; one that moved a visit
out of its budget on a guess reads as a short one, which is the worse failure
(D-04).

An after-ride stop that counted its detour, and missed the ride to the
night, arrived before the riding it follows had ended: on the 2026-12-21 run
a stop in Olkusz at 15:01 against a riding end of 15:05.

**Rests on.** D-04, D-07, A-12.

**Detail.**

- An activity outside the ride does not vanish: it is still time the rider
  spends, and it is inside `total_time_h`. The narrowing of the limit's scope
  is never silent: `day_limit_excludes_off_ride_time` (info) states it, and
  `off_ride_time_passes_the_day_limit` (warning) fires where the riding day is
  inside the limit and the rider's whole day is not.
- No arrival time is lost with it, and none comes early. A before-ride
  activity pushes `riding_start_time` and every arrival after it back by its
  own length. An after-ride activity arrives when the riding ends, the ride
  to the night included, plus the minutes of the items before it.
- **Stops taken one after another arrive one after another** (owner,
  2026-11-22). Off the ride, at either end, the request's line order is the
  order of the arrivals and of the rows. At one position mid-ride the break
  comes first, then the rider's lines in their order. No stop counts its own
  minutes, the order is read from positions and never from a rounded riding
  mark, and a place's hours are read at that arrival. The day's totals do not depend on it. A recorded run gave a
  90-minute walk and the shop after it one arrival, 14:09. The rider reaches
  that shop at 15:39, and with a 15:00 closing it still read open.
- A day has three ends: `end_arrival`, when riding stops, buffer-free as every
  stop's `arrival` is; `finish_time`, the riding day the limits bound, buffer
  included; and `day_end_time`, when the rider is free. A check or a report
  reading a day's end names which one it means: a report read a route-1 day's
  16:17 `finish_time` as the end of riding, which had stopped 39 minutes
  before, and warned of riding in the dark. A church closing at 16:30 bounds a
  visit whether its minutes sit inside the ride or after it, and all three
  clock times are reported so that check has figures to read.
- A derived break can never be an off-ride activity, and
  `derived_stop_outside_the_ride` (warning) says so out loud if one ever is —
  if it fires, one of the two rules has moved.
- Unknown stays unknown. A stop with no position, or a day whose own bounds
  are not given, is `"unknown"` and its time stays in the stop budget, with
  `stop_addition_position_unknown` naming it.

### D-85 — One merge of marks places a day's stops, whichever rule produced them

**Rule.** The schedule places a day's stops in one pass along its riding time,
from four kinds of mark: rest marks, meal marks, resupply marks and the
rider's own stops, fixed where they resolved. **Precedence: rider stop > meal
> break > resupply.** A mark due at or up to A-18's quarter hour of riding
before a higher one folds into it and adds its purpose to the stop's
`purposes`. A rider's stop keeps its own figure over every rule's, a rhythm's
minutes included: 0 like any other figure, never made 1. The clocks run on
marks, not places: a place moves a stop in its window, never the rhythm. The
day promises totals, not each mark (D-14): a fold costs nothing the day's
other stops pay for. Each rule stop says which rule placed it,
`placement.placed_by: rhythm | effort` (D-40).

**Why.** A recorded run placed the rider's 60-minute visit to a fortress at
km 19.6 and then the rule's 1 h rest 400 m on and inside the same fortress;
another run's v3 put a rule break 2.8 km before the fortress visit and another
4 km after a 40-minute meal, because D-63 made only the meal give way. A
rider's stated rhythm ("snack breaks … every 28km", two runs on route 2) was
read by nothing: the breaks fell at whole riding hours and held near 28 km by
the arithmetic of 22 km/h. And a rider line naming a placed meal without
minutes ("stop at 48.0 is obligatory") took D-63's zero floor and lost the
meal's 30 minutes.

D-63 rejected three things this entry adopts, each for a reason since
answered: resetting the riding clock at a rider stop, because it moves the
meal with it — the meal now keeps its own clock; absorbing a meal into a
visit — a fold now adds the meal as a purpose of the stop, and whether that
stretch holds food is the meal's reading (D-88); and absorbing a
break into a shorter stop — the day promises totals (D-14): in a recorded run
the rider's 10 minutes at a fort stood with the break the fort held, their
other stops paying for it (owner, 2026-11-22).

The rider's stop keeping its own figure is the owner's (2026-11-23); the
clocks running on marks, not places, is the owner's (2026-11-20).

**Rejected.** D-63, which this entry supersedes (owner, 2026-11-18). Its first
rules kept the longer length whoever gave it, which made those 10 minutes 18;
then the longer of two rider figures, which made a place ridden past a 5- or
20-minute stop; and `food` as the meal, under which a snack took the day's
meal.

**Rests on.** D-14, D-39, D-81, A-12, A-18.

**Detail.**

- The marks:
  - **rest marks**, from the rider's `preferences.break_every` (D-81) where
    stated, otherwise the effort model's hours (A-12);
  - **meal marks**, from `preferences.meal_every` (D-81) where stated, else
    the effort model's interval, one in the middle of a shorter day as a break
    is; a rider stop of kind `meal` is the day's meal instead, replacing the
    mark it falls before the next one of. A `food` stop is not a meal;
  - **resupply marks**, from `preferences.resupply_every` with `minutes` only;
  - **the rider's own stops**, fixed where they resolved.
- A rule mark keeps the longer length. A rider's stop keeps the rider's figure
  or a source's they agreed to (D-90). A line with no figure takes what the
  marks it holds are owed (the lock case), a meal line its meal's length. A
  break folded into a meal, the rule's or a stop holding the meal mark, is the
  meal's; its share goes to the other breaks, or stays in the stop beside the
  meal's where no other break stands (D-14).
- **Reset:** the next break is due one interval after the last stop placed,
  whatever its kind; the next meal one meal interval after the last meal, so
  frequent breaks never push it back. A stop placed before a mark is due
  resets that clock instead of folding the mark — unless it is a rider's stop
  of no minutes that nothing folded into, a stop nobody rests at. The effort
  model's marks stay out of the final riding hour; a rider's rhythm, a break's
  or a meal's, places into it. The rider's stops off the ride (D-39) take part
  in none of it.
- **Lengths:** a rhythm's are the rider's; under the effort model, or a
  rhythm with no minutes, A-12's budget is split over the rest marks the merge
  left — a break standing as its own stop, or one a rider's stop holds that
  holds no meal — and A-12's food over the meals with no length of their own
  (D-14), both computed before the merge, so a merge cannot hide a shortfall
  against them.
- A fold into a rider's stop is reported as `break_absorbed_by_rider_stop`
  (info, asking nothing), with both lengths and where each folded mark was due
  (`folded_at_km`), and as `only_service_removed` where it leaves the stretch's
  only shop or food place to no stop (D-89), and `stop_budget.absorbed_minutes`
  keeps `total = derived + rounding − absorbed` checkable.

### D-89 — What a change takes away is said, and so is a settle no longer carried

**Rule.** What a change takes away is said, never undone. A move, a settle or
a fold that takes a day's only shop or food place of its stretch is
`only_service_removed` (warning), put to the rider. A re-plan compares each
variant with every stop of the run's last saved plan, in each day's issues:
a rider's stop whose unchanged line holds other minutes is
`planned_stop_minutes_changed` (warning), asked before a selection; the rest
is what the model placed or sized, one `planned_day_changed` (info) a day,
told and never asked. A settle or move no longer carried is said: by
`save-plan` where it was made against an earlier selection, by the build
where a stop took its break in (`settle_not_carried`, `move_not_carried`).

**Why.** A run on route 2 moved break 1 from a village's only shop before the
meal, at km 22.3, to a pond shore, and another let the rider's stop (km 24.0)
absorb the rule rest at that shop, the only one between km 2 and 47; nothing
said either. The same run's `adjustment-v1` settled `d1-rest-3.00h` on a chain
shop; the rider's later line for it absorbed that break, and plan v2 was built
without the adjustment and without a word. Its v1 with only the speed changed,
16 to 20 km/h, kept one settled place within reach, put two out of it and
shortened the rider's stop at the chain shop from 20 to 15 minutes; only
`save-plan` would have said so, after the rider's choice. Comparing settles
alone missed the minutes, and `break_id` changes with the speed. A
`fit-stops` draft at km 20 on a replayed day 1 folded the rest the newest
adjustment settled (`d1-rest-1.00h`), and the call ended in a traceback
(2026-12-24).

A place the model placed may move or go when the model runs again, and is
told: the rider's own lines are what they asked for (owner, 2026-11-23,
confirmed 2026-12-21). On the 2026-11-30 run every ask in stages v5–v7 was
about a place the model had placed or sized, and none of the asked codes
appears in the event logs of the 8 runs after 2026-12-02. A rider who wants
a told place back says so, as a line or a settle.

**Rejected.** Refusing the change (the rider may want the pond); counting food
and supplies as one service (a café is not the shop a rider needed); reading
the backups' cap (the count is the category's, over everything discovered);
asking about a place the plan held and the variant does not, inside a break's
window with its options or outside every window (`planned_place_reapplicable`,
`planned_place_out_of_reach`), since the place was the model's.

**Rests on.** D-14, D-85.

**Detail.**

- **`only_service_removed`** (warning). A move or a settle (`adjust-variant`,
  read break by break against the selected day) that takes a break off a shop
  or food place, and a mark the merge folds into a rider's stop with a shop or
  food place inside the folded mark's window (D-85), name that place where no
  stop takes it afterwards and it is the only one of its category in the
  stretch between the day's stops that holds it. The finding names the place,
  the stretch and the change; it undoes nothing. A settle onto another place
  of the same category takes nothing away, and a decline is a no to that
  place, not a removal.
- **The re-plan's pairing.** A stop is paired by what it is, never by
  `break_id`, which carries the riding time: a rider's stop by its request
  line, a rule's by the place it held, else the A-18 window holding its old
  position. `planned_day_changed` lists a place no longer held with what its
  window holds now, or that no break reaches it; a rule break's minutes or
  position; a stop with none in its window now; the day's end. A line the
  rider changed has a new id and pairs with nothing.
- **`settle_not_carried`**. `save-plan` reads each settle of an adjustment made
  against an earlier selection, which a plan built from the current selection
  never applies: `info` where a rider's stop now holds the place, `warning`
  where no stop does, since the settle is then gone. A break of the current
  selection holding the place has carried it. A day built with a stop that
  takes the settled break in (D-85; `fit-stops`' draft) has no such break, so
  the settle is not carried either, recorded in the day's placement by the
  same two severities.
- **`move_not_carried`** (info). A move whose break a stop of the day took
  in: the break's rest is taken in that stop, and what the fold took away is
  `only_service_removed`'s.

### D-90 — A stop's minutes come from the rider, a source, the effort model, or nowhere

**Rule.** Every stop says where its length came from,
`PlannedStop.minutes_origin` (owner, 2026-11-19): `rider`, `source`, `effort`
or `none`. `rider` and `source` are stated lengths, which no rule figure
replaces in a merge, a rhythm's minutes included; a line with no figure takes
the length and origin of what its marks are owed (D-85). A visit never falls
back to `effort`: a line with no figure is zero, not a share of the break
budget, since a researched visit is an addition beside that budget (D-38).
**A proposal reports each of the rider's stops left at zero with no figure**,
and the rider is asked its length, one suggested (owner, 2026-12-31). A
source's figure reaches the day only through the request (D-60), citing an id
the run's register holds (D-17).

**Why.** A stop's duration had three possible origins and nothing said which,
so "Zamek 15 min" read the same whether the rider said it, a site stated it, or
the budget's division produced it — and the last is a share, not a
recommendation (D-34). The report is the proposal's and not the reading's,
since only the merge knows whether a mark gave the line its length: of 1,170
swept cases of such a line on a ride, 498 took one.

**Rejected.** The source's figure taken from the merged research by
`propose-stages` (minutes the rider never approved, against D-60); the effort
share as a visit's fallback (an invented length for a stop nobody timed).

**Rests on.** D-14, D-38, D-60, D-85.

**Detail.**

| Origin | The minutes are | How they reach the day |
| --- | --- | --- |
| `rider` | the rider's figure (D-55), a rhythm's `minutes` included, 0 a stop ridden past | a request line or rhythm |
| `source` | a source's figure the rider agreed to, its ids in the stop's `source_ids` | a request line whose reading carries `minutes_source_ids` (§5's proposal, the rider's yes) |
| `effort` | the effort model's share of the break budget or of the day's food | the merge of marks (D-85), or a `meal` line with no minutes |
| `none` | zero: no figure, so the stop is ridden past until the rider gives one | any other line with no minutes, `food` included |

- A `meal` line with no minutes is a meal with no length of its own: a meal
  rhythm's minutes where the rider stated one, `rider`, else its share of the
  day's food, `effort` (D-14; owner, 2026-11-22: such a line had taken 14
  minutes of break share). Off the ride it is in no merge and no share, and
  takes the rhythm's minutes, else A-12's 30; an evening meal the rider agrees
  to at the night's town is such a line, resolved to the town (D-83), its
  place the rider's pick of its food places or left open, and the day's own
  meal stays where it was. A meal length stated with no
  place is no field: it stays in `stop_preferences`, in the rider's words,
  until it becomes a meal line (procedure §4.1).
- A rule mark folding into a line is the merge, and gives its own origin with
  its minutes. `resolve-stops` refuses a reading citing an id the register does
  not hold (`minutes_source_not_recorded`), so `source` never rests on a
  retrieval nobody made.
- The report is `stop_without_minutes` (warning), one issue naming every such
  stop, asked in the message that first shows its day. A stated 0 has origin
  `rider`: an answer, and not reported.
- `placement.placed_by` says where a stop is, this how long: they differ for a
  rhythm without minutes, the lock case, a meal line without minutes and a
  merge where the folded mark's length stood.
- `stop_preferences` is a stance, never a figure, and nothing scales one.

### D-107 — A rider's stop is on the day and in the part the plan read

**Rule.** A rider's stop is in the part of the day the plan read from the
rider's words or the conversation (`day_part` on its stop reading: `ride`,
`before_ride`, `after_ride`), and off the ride on the day it read (`day`);
the tool infers neither. An off-ride stop is time off the bike at that day's
start or end (D-39), with no detour (D-86). A stop with no part read is the
day's whose riding passes its kilometre, its part by its position (D-39).

**Why.** A rule that derived the day misread the rider's own. An evening in
the town a day arrives in fell to the next morning by its kilometre (owner,
2026-12-11). On the 2026-12-21 run Góra Zborów, «add to day 1 post ride
activity», lay 0.2 km past day 1's end and outside its area, and fell by its
kilometre to day 2; the planner worked round it with a position at 67.95. The
owner (2026-12-22): «when someone says day 2 pre ride activity it belongs to
day 2. end and start would usually be in same places, so that rule will be
quite random. decision belongs to user and report has to show that
correctly». A pin's `day` is the precedent, checked against the trip's days
alike (D-103).

**Rejected.** The next morning by default; asking the rider every time; the
overnight area, where the first run's castle lay 1.5 km before the night's
area, in another (owner, 2026-12-13), and a stop in the night's area with no
words read as that evening's, which made the 2026-12-14 run's Rabsztyn an
evening the rider had not asked for; the nearest day end or start along the
route; the area or the kilometre where the reading names no day (owner,
2026-12-22: «day can be also derived from context, rule is wrong»); a
`position` field (a word already taken twice: `ride_position`, a position
resolution).

**Rests on.** D-39, D-86, D-103.

**Detail.** `resolve-stops` refuses an off-ride reading naming no day
(`off_ride_stop_without_day`) or a day past the trip's stated last
(`off_ride_stop_past_last_day`), and the model a day beside any other part.
A stored reading naming no day is on no day, and `propose-stages` warns of
it, and of each variant too short for a reading's day, under the same codes.
Every reader of the part takes it from the stop: the day's timing, the
placement and its clock, `validate-plan`.
An off-ride stop's detour is shown as «—» in the report's and the chat's
timeline, not «0.0 min», which reads as a detour measured as none; the
stored `detour_min` is as it was (owner, 2026-12-23).
