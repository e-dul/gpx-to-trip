# Specification: Stops

Where a day's stops go, what each takes, and how long it lasts. The
requirements, assumptions and open questions every topic reads, and the index
of decisions, are in [index.md](index.md).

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

### D-25 — A stop takes a place in reach of its position, or records the search

**Rule.** The placement step (D-40) resolves a day's rule-placed stops against
the places the run discovered, every stop in one call. What §6 may change of
it is the place — kept, declined, or settled to another — and, by the agent's
`move` within A-18's reach of the mark, the position (D-65); never its length
(procedure §6, D-60). The rule keeps the position it gave a stop and takes a
place only if one inside its window has a detour that fits its minutes (D-86);
the rule never moves a stop to find one. A rule break's window starts at the
place the stop before it took and ends at the next stop's fixed place (a
settled break, a rider's stop), else at its mark, so the stops are placed in
the order they are reached (D-86) and each is read once. A stop with nothing
in reach keeps `derived: true` and carries a `StopSearch` recording what was
searched for and not found.

**Why.** A stretch can genuinely have nothing within reach, so a rule
demanding every break be a real place would be satisfied two bad ways -- by
moving the stop until it reached one, which distorts a schedule the riding
time determined, or by naming a place nothing established. The outcome is an
attempt; a stop that stays a position is a correct answer, and the recorded
negative result is what a rider can act on. That is the point of the whole
decision. A match leaves `minutes` unchanged because otherwise every
success would inflate the day (A-12). The window is cut at its neighbours
(owner, 2026-12-01).

**Rests on.** A-12, A-18, D-86.

**Detail.**

- A match rewrites the stop whole: `derived` becomes false, `source_ids` gain
  the category's discovery sources, `at_km` becomes the place's, the riding
  time it falls after is recomputed from that, it gains the `StopPlacement`
  carrying the figures the choice was made on (D-40), and `minutes` is
  **unchanged**. Matching establishes what a stop is, never how long it lasts.
- A stop with nothing in reach carries a `StopSearch`: the categories searched
  and at what radius, those the run has no answer for — never searched, or
  failed (D-84) — and the nearest candidate of each with its distance along
  the route and what reaching it would have cost.
- What it settles:
  - **One call for the whole day, not one per position.** The rule that one
    place answers one stop is global across a day's stops and cannot be
    applied a stop at a time; four calls would also be four chances to
    mistranscribe a figure. D-40 carried this to the stops the rule did not
    place: the same call takes them, so a day's stops are placed once by one
    arithmetic.
  - **Which categories may answer which kind of stop is a parameter**, not a
    table in `constants.places`: that is planning guidance, the same boundary
    candidate ranking draws. Water is not a target by default -- a tap found
    within 400 m and presented as a break is worse than the service gap
    already measured.
  - **The detour is in minutes, and the category radius is the only reach
    bound** (D-86). A 2.5 km attraction corridor does not send a 5-minute
    break 2.5 km off the route: the break settles only on a candidate whose
    detour fits its minutes, and offers the rest.
- Two checks hold the result to its claims: `derived_stops_report_their_search`
  warns when a rule-placed stop records no search, and
  `area_stops_name_their_density` fails when an area stop states no measured
  count over a span with its provenance -- including a `per_km` that is unknown
  because the span has no length. Neither reads a stop's `at_km` against the
  place it names -- that arithmetic happens once, in the placement step.

### D-26 — A choice between stops is nested, so offering one cannot inflate a day

**Rule.** A `PlannedStop` carries `alternatives`, a list of `StopAlternative`:
stops it could be replaced by, never stops taken as well as it. Their time is
not in the day's stop budget, because every check sums `day.stops` and nothing
else. `StopAlternative` is deliberately not a `PlannedStop`: an alternative is
already established, so it carries no `derived` flag and no search, and it
carries no alternatives of its own.

**Why.** A dense centre can be offered either as an hour's wandering or as a
visit to one known place inside it, and a rider has to be able to weigh them.
Adding both to `stops` would count both, which on a day already near its limit
fails the limit -- so the day would be made invalid by the act of offering a
choice. Nesting makes the exclusion structural rather than a rule each check
has to remember.

A self-referencing model serves a schema whose root is a bare reference, which
is what the `schema` subcommand hands the planning agent, and the restrictions
are real; a shared model would have to forbid all three by a check.

**Rests on.** None.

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

### D-40 — One step places every stop, against the position, the cost and the weight

**Rule.** A day's stops are placed in one call, by one module, against the
same three criteria whatever placed them: the position (the riding-time mark
the rule derived, or the position a decision stated), the detour to the
candidate in minutes (D-86), and what the candidate is worth (D-87), the
research component included. The step takes the day's legs and their riding
times as values, so every caller places by the figures that budgeted the day:
every variant day (D-58) and the adjusted one (D-60), never a second
placement. It resolves the day's rule-placed positions as D-25 describes, and
it also places the stops a decision named — a rider's resolved stop, a place
§6 settled a break to. Every stop it places carries a `StopPlacement`, so the
plan holds the figures rather than prose a reader has to parse, and the
arithmetic happens once. **A decision is reported, not re-ranked.**

**Why.** The three criteria were in three places. The rule placed a position,
`match-stops` resolved it, and a researched visit was chosen by hand and
entered the day as a stop document nothing weighed — so the one stop in a day
most worth inspecting was the one stop carrying no figures, and the skill had
to tell the coordinator to apply the comparison itself. A choice is
inspectable when the figures it was made on travel with it.

A detour longer than a decided stop's minutes is not overruled by the weight
because a worker can establish what no tag says, and a weight that overruled
that would make research worth less than a bench.

**Rests on.** D-07, D-25, D-86, D-87.

**Detail.**

- A `StopPlacement` holds the position the stop was placed from, the place it
  took, whether the detour fits the stop's minutes, the weight with its
  components, and how many candidates were in reach. Its `placed_by` names
  what placed the stop — `rhythm` or `effort`, the rule (D-85), or `decision`
  — and a rule stop that took no place carries one too, its place's figures
  unknown, so which rule placed it is read from the stop either way.
- For a rule-placed stop the weight and the detour *choose* the place (D-86).
  For a decided one they are computed about a place the decision already
  named, and `candidates_in_reach` is unknown because nothing was ranked. A
  detour longer than its minutes is a warning put to the rider and the stop
  stands (D-86). The one correction the step makes is the position — a decided
  stop takes the position of the place it names, with the stated one kept in
  the placement and `decided_stop_moved_to_its_place` (info) where the two
  differ by more than D-07's 100 m.
- **The join is the OSM reference**, read from the stop document's own
  `osm_type` and `osm_id`, for the reason the research merge joins on it
  (D-37). Those two fields are dropped on the way into the plan, like
  `after_h` and `criterion`: they are the join, not a citation. A reference in
  `source_ids` is still accepted behind them and is not where a decision
  should state one — a recorded run put `osm-way-257204676` among a stop's
  citations and `source_ids_resolve` failed the plan, correctly, because a
  place is not a source record.
- A decided stop naming no reference the run discovered has an unknown cost
  and an unknown weight — `decided_stop_place_not_discovered` (info), with
  `unknown` saying why — never zero and never a fit. A place research
  established and discovery never matched is a legitimate case (D-04). A stop
  naming no reference at all is a position by design — a town walk is the
  route's stretch through the town (D-83) — so its `unknown` is kept and the
  reading is not raised: the town walks of a run read it on every proposal and
  asked nothing (owner, 2026-11-30).

### D-40a — Placement reads a candidate's mapped hours at the arrival

**Rule.** A candidate's own mapped `opening_hours`, read against the hour the
rider reaches that position, is one more component of the weight —
`shut_on_arrival`, the only component that subtracts (D-87). A mapped closure
at that hour orders the candidate behind an open one inside the same budget
and buys or loses no reach, like every other weight. The arrival is derived
from the day's own figures: the riding start, the riding hours the stop falls
after, and the stops before it whose minutes the rider has already spent.
**Unknown is the normal case and is never a closure** (D-04): it is reported
`unknown`, leaves the candidate admissible, and weighs nothing either way.
Only a value the reader *does* read, saying the place is shut at that hour, carries the
component, and even then it stays a **lead**: `stop_place_mapped_shut_on_arrival`
(warning), and `claims_verified_or_leads` still says the stop is unverified.

**Why.** The earlier breaks are not optional: reading the riding time alone
put a stop at the end of a 64 km day at 13:52 rather than the 14:50 the rider
gets there, which is a different answer from the same mapped value. A recorded
run met a mapped `Apr-Oct` that was wrong about November, which is why half a
weight and a warning rather than a veto. A note that mentions hours only when
they are inconvenient leaves a reader unable to tell a place checked and open
from one never checked. A value half understood can assert a closure it does
not state.

**Rests on.** D-04, D-40, D-87.

**Detail.**

- Unknown is an absent value, a value using part of the syntax the reader does
  not implement, a stop with no derived arrival, or a weekday rule with no
  date. Without the day's date a value selecting by weekday or month cannot be
  read.
- Every placed stop records the reading on its placement — the value, the
  moment it was read at, the verdict, the rule that decided it and the reason —
  and its note says so on every reading, including unknown.
- `validate-plan` then reports `stop_hours_allow_the_arrival` off that record
  rather than reading the places again, warning where a stop names a place the
  run's own data says is shut, and counting the unknowns rather than passing
  silently over them. It is the one check here that can be satisfied by a
  value being absent, which is why it says how many were read.
- The reader is `hours`, a module that depends on nothing: weekday and month
  selectors, time ranges, `24/7` and `off`. Anything else — public holidays,
  sunrise, week numbers, comments, fallback rules — makes the whole value
  unreadable rather than partly believed.

### D-55 — §3.1 matches a rider-named stop only where no judgement is needed

**Rule.** `resolve-stops` takes the agent's reading of each `mandatory_stops`
line, and of each `locked_decisions` line it read as a stop, and resolves it
against one discovery pass. The agent extracts the name, the kilometre the
rider gave and the category; the tool matches only that. **A reading names its
line by id**, and the tool writes the line itself into the stored reading. A
name matches when it is equal once folded, never a substring, and the fold is
the package's one rule for text. A match is one OSM object. A kilometre settles
a match or a name tie and never excludes a candidate; a category disqualifies
only where the reading states one. More than one object is a judgement: the
line is unresolved, its options offered in one order. A town is read apart
from the place, and a kilometre given beside a town wins.
`save-stop-candidates` records the agent's or the rider's choice afterwards.

**Why.** Three of an early run's five named places reached the plan because the
coordinator recognised them in the places pass, which is neither cheap nor
reproducible, and a match rule held separately by the tool and the procedure
would drift. Code settles what equality settles and offers the rest, because
procedure §3.1 leaves a doubtful match to the rider. A line is named by id
(owner, 2026-11-30) because in three recorded runs the agent rebuilt the lines
by script for each new request version, 2–4 calls a run, and a retyped line is
refused or drifts; the id holds while the line does, where an index would shift
when an edit adds one. An unnamed option gives a rider nothing to choose by: on
route 1 a shop 13 m off at km 64.35 had not been among the five listed from km
62.27, and a town's food was led by a restaurant 964 m off.

**Rejected.** Substring or fuzzy matching, which settles a doubtful match in
code; a kilometre as a gate, which hides a name the rider gave behind a
kilometre they may have misremembered; a tie-break between two objects of one
name within reach of the kilometre, or with none given — the options are
offered instead; and a tolerant, folded match of the request line itself, which
would blur the one place a misreading can be traced to.

**Rests on.** D-83, D-86.

**Detail.**

- **The id** is `candidate_id(field, line)`, which `save-request` lists per
  line; the line is written from the request version the tool reads, so a line
  is never retyped.
- **The fold**: `casefold`, NFKD, combining marks stripped, and a table for the
  letters NFKD leaves whole (ł, ø, đ, ß, æ, œ, þ). A name is compared with
  `name`, `alt_name`, `official_name` and `short_name`, and the outcome says
  which matched. Every comparison — a query's words, two research claims — and
  every identifier made from a name, a candidate id, a run id, a worker's file
  name, go through it.
- **One OSM object.** Discovery stores an object once per category it matched;
  the reading's category picks the entry, and an object under several
  categories with no category read is unresolved.
- **A kilometre.** One object answering the name is a match when no kilometre
  was given, or when it is inside the window around it (D-86: a quarter hour of
  riding at the rider's speed, `window_km`); otherwise every option is offered,
  sorted by distance from the kilometre. Of several objects answering the name,
  the one alone inside the window around the kilometre is the match.
- **A category.** `interest_categories` (D-53) orders the options offered and
  never makes a match.
- **Unresolved**: none or two or more objects in reach where a kilometre was
  given, and the reason counts those in reach; up to five alternatives — the
  name's matches, places sharing a whole word of it, places of the category
  within reach — and the total.
- **One order for every option list.** Where the rider's kilometre orders the
  options, nearest it first. Where none does — no kilometre given, or the
  places in a town — the rider's prioritised categories, then nearest the
  track, and only named places are listed: an unnamed one is counted
  (`considered_unnamed`, and *N unnamed are counted, not listed* in a reason).
- **A town** (D-83): a reading's `settlement` narrows a named facility to the
  town's places, and a line naming only a town resolves to it as a position. A
  kilometre given beside a town wins by this entry's rule, with no exception
  for the route's ends: the position is that kilometre with the town as its
  label, and a kilometre outside the town is unresolved with the conflict
  named.

### D-55a — The stop candidates document: its checks, the decisions it carries and the rider's minutes

**Rule.** The document is `stops/stop-candidates-v<N>.json`, a revision
(D-44), naming the request version and the pass in itself, its row's
`derived_from` and the response; a newer request version than the one read is
a warning. A run cannot close `complete` without the call, and a request with
no stop lines writes an empty document. It is checked structurally on creation
and on every revision; a new call keeps what a revision decided, and a
decision follows its line through an edit; the rider's minutes travel in the
reading, from that line's own words, and outrank every other origin of a
visit's length.

**Why.** Route 2's run, where every call dropped the decisions a revision
made, showed the carry is needed. A recorded run's correction "…; merge total
40min" changed only the minutes and dropped the lunch's place, which an agent
missing the warning would have planned at a town's node. A revision cannot
change a reading, so nothing adjusts the rider's minutes.

**Rests on.** D-44, D-55, D-99.

**Detail.**

- **Structural checks, run on creation and on every revision**: each reading
  names a line of the request version read (an edited line has a new id; a
  creation's draft is repaired first, D-96), every
  `mandatory_stops` line has a reading, every place is in the pass by OSM
  reference, and two lines on one place is a warning. A revision changes
  outcomes, not readings; a better reading is a new `resolve-stops` call.
- **A new call keeps what a revision decided.** A line read the same way as in
  the run's newest version keeps the outcome a decision gave it there, a place
  refilled from the pass; the response lists them as `carried`. A decided
  outcome is marked `decided` by `save-stop-candidates` when it changes one,
  never by the agent's draft, and the tool's own outcomes are made afresh. **A
  decision follows its line through an edit** (owner, 2026-11-23): the line
  the request versions' `replaces` names as its edit (D-99), followed from
  the version the decision read to the one this call reads, keeps it where it
  reads the same place fields — name, settlement, category, `at_km`, kind —
  whatever its words or minutes, `stop_decision_carried_across_edit` (info).
  A decision that cannot be kept — its line gone with no edit naming it, a
  place field read differently, or its place not in the pass — is
  `stop_decision_not_carried`, a warning naming `settle-stop` to decide it
  again.
- **The rider's minutes travel in the reading** (`StopReading.minutes`), read
  from that line's own words. They outrank every other origin of a visit's
  length, and since a revision cannot change a reading nothing adjusts them; a
  corrected figure is a new request version. None where the line gives none,
  and a range is not read: the agent asks the rider for one figure.

### D-65 — A stop's purpose is read against what is near it, and the agent may move a break

**Rule.** Two readings are reported on a stop as its `alternatives` and never
applied, both from the one placement step (D-40) when it runs for a named
variant; they name the rider's prioritised categories first, and the
candidates they offer are weighed with it (D-87). A rule-placed break reads its
kilometre against the best kilometre within A-18's ±15 riding minutes of its
mark. A rider's stop whose named place does not serve its kind lists the places
that do, inside the window around the stop's position, never a stretch
elsewhere. A rider's rest at a natural place also reads what is at it: a
description, never an alternative. The agent may move a rule-placed break
within the day and A-18's reach of its mark, placed again at its own minutes,
the day's budget unchanged. `propose-stages` and `adjust-variant` list the
readings the agent has to act on in their response (`readings`).

**Why.** The riding-time mark decides where a break falls with no reference to
what is there. On the example track at the rider's 20 km/h the meal mark fell
at km 27.08 in four kilometres holding no food, 3.6 km past km 22–24 holding 6
of the route's 113 food candidates; two later runs put the meal at a
supermarket at km 34–36. And a rider's lunch close to a lake resolved to the
lake itself: the restaurants that made it a lunch were found by hand in the
places pass the run already held. A rest at a mountain saddle was offered an
unnamed viewpoint, boundary stone and manor (owner, 2026-11-30). The same rest,
its readings silent, was offered a bench at a bus stop 1.7 km back; the pass
held an unnamed picnic site 20 m and a shelter 31 m from the saddle, which only
the rider's correction found. With the reading of what is at it (owner,
2026-12-08), the next run on that route told both at the rider's first word,
and two picnic sites within 80 m of the rider's lake rest, with no alternative
offered (2026-12-09). A move further than the reach is refused because it
changes where the day's time goes, which is a request change.

**Rejected.** A score combining the counts (D-23 keeps the dimensions apart,
and a weight would be fitted to one route); a rule that moves a break (D-86); a
reading for the rider's own stop that points elsewhere on the route; resetting
the riding clock at a moved break (D-63); a type of its own for the readings
(`StopNearby`, made and dropped the same day: `StopAlternative` already means a
stop that could replace this one, and the figures it could not hold as fields —
per-category counts, the riding minutes — no check reads).

**Rests on.** A-18, D-40, D-87.

**Detail.**

- **`alternatives`** are `StopAlternative`s: a stop that could replace this
  one, its time the stop's own.
- **A rule-placed break**: per kilometre — the route table's unit (D-23) — the
  discovered places of the categories its kind targets (D-25) within reach of
  the track, the best holding most of the rider's `interest_categories` first
  (D-53), then most in all. The one alternative is that kilometre as a `span`
  with its count; its note states the counts against the break's own
  kilometre, the distance and the riding minutes from the mark. None where no
  kilometre beats the break's own. The area-based variant carries no reading:
  its breaks' alternatives are already their options.
- **A rider's stop whose named place does not serve its kind** — a lake for a
  meal, or a line that named no place: the places that do, inside the window
  around the stop's position (D-86), best weight first at the arrival hour,
  the rider's priority first, as its alternatives, said so in its note. The
  rider chose where. A pick completes the request (procedure, *Reading user
  input*) as a stop-candidates revision naming the place, the rider's minutes
  kept. A named place that serves the kind gets no reading. An unnamed place
  is counted in the note and never offered: nothing a rider can pick, and no
  research candidate either (D-94).
- **A rider's rest at a natural place** — a saddle, a peak, a lake: every
  discovered rest place within 100 m of its place, named or not, by kind and
  distance, nearest first; none found is said, and rest not searched is
  unknown. Nothing in it is a place elsewhere. Where it lists one, the stop
  serves its rest.
- **The move**: `adjust-variant`'s third action, `move`, names the break and a
  kilometre. The break is placed again from there through the same step, at
  its own minutes, the day's budget unchanged (D-60); the breaks after it keep
  their marks (owner, 2026-11-14, to be revisited). A move outside the day
  (`move_outside_the_day`) or further than A-18's 15 riding minutes from the
  mark (`move_beyond_stretch`) is refused.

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

### D-86 — A stop's detour is time, and the reach budget goes

**Rule.** A stop on the ride costs its minutes plus its detour,
`PlannedStop.detour_min`, `2 × offset_m / speed` out and back, summed into
the day's riding time (`assumptions.stop_detours`); a stop off the ride
(D-39) or over a settlement (D-83) costs its minutes only. Nothing past the
category radius is discovered, and that radius is the only reach bound.
Stops are placed in the order they are reached. A rule break settles on its
own only where the detour fits inside its minutes: candidates inside the
merge window (A-18) are ordered by weight (D-87), then the smaller detour,
and the first that fits is taken; a better one past that bound is offered
as an alternative, never placed silently. A decided stop's detour longer
than its minutes is `detour_exceeds_stop_time` (warning), put to the rider;
their yes keeps it with the time counted.

**Why.** D-31's `0.2 × along + 2 × offset ≤ 1000 m` bounded a fortress and a
roadside chapel alike, measured a straight line, and never appeared in the
day's time. On route 2, of 659 natural and 234 attraction candidates many lay
0.8–2.3 km off, and two palaces 1.6 km off were searched for nothing a plan
could use, since nothing past 500 m was reachable by a break. A detour in
minutes is what the rider spends, and what a day's time has to hold.

What D-31 fixed stays fixed: a candidate along the route is weighed rather
than gated, and a recorded day's shops 1.8 km past the mark are inside its
window.

Stops are placed in the order they are reached (owner, 2026-12-01) because,
before, the hours were read at the mark, again at an arrival without the detours, and the published
arrival shifted after both; a recorded run read a shop at 14:47 and published
15:00 minus its own detour, 14:58.

A stop off the ride is reached off the bike, so a detour counted as riding
there is time the rider does not ride: route 2's Żabka, 2.7 min off, arrived
at 15:45 before *Riding ends* at 15:47, and on the 2026-12-21 run the Kraków
old town's 17.1 min moved day 3's riding end from 13:57 to 14:14. The owner
(2026-12-22): «post/pre ride activity no detours and no time added to ride
time, other stops gets detour and add time to ride».

The day's riding counts the ride back from last night's area (D-49), so its
clock does: on the 2026-12-21 run's day 2, 1.08 km off the route, every ride
stop read about 3 min early, the minutes unexplained before *Riding ends*.

**Rejected.** D-31, which this entry supersedes (owner, 2026-11-18): its reach
limit and its 0.2 weight go. A routed detour (road distance) would replace the
straight line, but it is an external service and a new data transfer:
docs/plan/future/v3.md if a run shows the lower bound misleads.

**Rests on.** A-18, D-87.

**Detail.**

- **No reach limit beyond the category radius**: nothing past it is
  discovered. The ranking's cut on the offset goes with it.
- The detour is `2 × offset_m / speed` out and back at the rider's
  `avg_speed_kmh` or the flat speed, beside `minutes` so the origin of
  the stated minutes stays clean. A straight line, so a lower bound, and
  labelled so. The day table reads it as "XYZ 15 min (5 min detour)".
- A candidate's arrival is the riding time to its own position, the ride
  back from the night the day starts at included (D-49), plus the minutes
  and detours of every stop before it, plus half its own detour, the ride
  out; the place chosen is read and published at that one arrival. A
  break, a settled break and a rider's stop add their minutes and detour as
  they are passed, an area break its minutes. The riding mark stays free of
  detours: the rest and meal clocks and the merge window read it.
- The bound on a rule break is the stop's own minutes, with no constant of its
  own.
- **Along the route** a rider's named stop costs nothing; a rule break is
  bounded by the merge window, a quarter hour of riding either side of its
  mark.
- **`resolve-stops`' "within reach of km X"** is "inside the window around
  km X": a quarter hour of riding at the rider's speed, `window_km` in the
  stop candidates. D-55's tie fix stays.
- The overnight area's detour is unchanged (D-49).

### D-87 — A candidate's weight is what it is worth to the stop's purpose

**Rule.** The weight turns a discovered place into one figure for the purpose
of the stop weighing it — a break, a meal, a resupply or a visit, read off the
stop's kind — with the component names it is made of (A-19's figures). A match
orders candidates by it, then by the smaller detour (D-86); an area break's
options, a reading's alternatives, a decided stop's reported weight and
`query-break` read the same figure for the same purpose. **The kind term is
the purpose's.** The rider's priority (`interest_categories`, D-53) and the
stop's own words enter it. **A weight orders; it never admits**: the window
and the category radius admit (D-86), and a researched café 1.5 km off is
still eleven minutes out and back for a five-minute stop.

**Why.** D-32's weight summed how completely a place is mapped, not what it
is: a named shelter (2.0) outweighed a named viewpoint (1.5), `contactable`
rewarded services (on route 2, 18 supplies places carried a `website` and one
attraction did), and nothing said what a place is for. The rule took a roofed
shelter and a roofed bus stop where the rider took a viaduct and a palace, a
chain shop where they took a restaurant for "a proper lunch", a shelter 1.6 km
past a village's shops for a break joined with resupply, and an artwork for a
rest break (A-19's five cases, each reproduced from its run's own places).

`interest_categories` (D-53) was an order the readings named first and nothing
the weight read.

`contactable` stays at 0.25, equal to `documented`: at 0.5 A-19's third case
fails alone (a chain shop's one `website` is the chain's), and a website's
value is to research, which the ranking reads, not the stop. `viewpoint` is
1.0, not 1.25, because it rested on no verdict, the rider's two picks over a
roof being a viaduct and a palace, both `historic`. `museum` is nothing for a
break and 1.0 for a visit, not 0.75, because the weight never chooses a
museum.

Of 3,000 random weight sets within ±50% of these figures, 275 pass the six
cases of `tests/fixtures/places/weight-cases.json`, and they keep this table's
pick in 22 of 30 windows (2026-11-22, package 0.24.0): the cases rule out
weights, they do not choose them. A-19's revisit is a labelled set of ranked
windows.

**Rejected.** D-32's weight, which this entry supersedes (owner, 2026-11-18).

**Rests on.** A-19, D-53.

**Detail.**

- **The rider's priority and the stop's own words enter it.** The weight reads
  `interest_categories`, as the ranking does (a category, a class or a minor
  kind), and D-65's readings keep their order beside it. A place the rider
  named for research, `selected_by: rider` in each worker's newest brief of
  its day (D-67, D-71), counts as an interest of theirs for the same term:
  `priority` reads a class, a category, or a place they named, and it decides a
  tie between a researched pick and another place of the window. A break
  rhythm's `prefer` is the stop's own request and weighs more, and replaces the
  priority for that stop.
- **The classes are the interest's names** (owner, 2026-12-03): `viewpoint`,
  `historic`, `museum`, a plain `attraction`, `glance` (the minor kinds, D-84:
  in the pass only where the rider asked for the kind) and `eats` and `sells`
  for the services. A glance is an ordinary class, worth a short stop below a
  historic place; a rider who wants shrines first names `wayside_shrine` as an
  interest too. The figures, break / visit: `viewpoint` 1.0 / 1.0 (equal to
  `historic`'s: the rider's interest breaks the tie), `historic` 1.0 /
  1.0, `museum` nothing / 1.0 (the weight orders a visit position's
  alternatives and `query-break`'s options; whether a place offers a tour is
  research's `visit_forms`), `attraction` 0.75 / 0.75, `glance` 0.5 / 0.5.
- **What carries over from D-32.** `researched` is the one component that is
  not the place's own — a worker settled something about it, citing a source,
  joined on the OSM reference alone (D-37) — and it says research happened,
  never that it was favourable. The weight is not a score of how good a place
  is: each component names what produced it, and it travels with those names.
  `opening_hours`' presence is worth nothing (L-08); what a mapped value says
  at the arrival hour is `shut_on_arrival`, the one term that subtracts.

### D-88 — Backups between stops, and services research only where the rider or the day turns on one

**Rule.** Each day of a variant carries, per stretch between its stops, the
food and supplies discovered inside it as backups (`DayPlan.backups`), which
take no time: a rider who wants a shop as a stop states `resupply_every` with
minutes, and placement makes it one (D-85). Services research is spent only
on a place the rider chose or the one place a stretch has: the ranking of the
selected day puts the rider's stops, then each stretch's sole backup, ahead of
the spread, and its trigger, not the worker, says why. Before it is spent,
§4.1's second round asks the rider to pick each ride's meal place from the
food in its window, unresearched, or its time where the window holds none,
and, where the request states no `resupply_every`, about each stretch with no
shop longer than the stop rhythm. The pick is a stop line, researched as theirs.

**Why.** Two runs on route 2 had the rider name two villages both times though
discovery held both, and "resupply about every 30 min as optional" was
answered by a scratch script listing shops within 400 m per 11 km. D-82 cut
the day into the rider's stretches and researched the best of each, and its
long-gap trigger never fired on either route: research was spent on stretches
holding five shops while nothing listed the shops a rider could fall back on.
Across 14 runs web research settled a service only from a chain's standard
hours and the Sunday-trading calendar, so it is worth spending where one place
is all the stretch has, and on the place the rider eats at.

That place is the rider's to pick (owner, 2026-12-21). Until 0.86.0 the
ranking researched its own meal pick unasked (trigger `meal`): in
`20261209T160114Z-single-day` it went to Cukrem i solą, the rider then picked
Przystań. Tu, and 10 services retrievals went on lunch with none confirmed.
In `20261221T143734Z-multi-day-alt` the planner listed day 2's food places
unprompted and the rider picked Stodoła in one answer; on day 3 it did not,
the worker checked the ranking's Taproom Tenczynek, and the rider: «the half
way point meal needs a specific place». Over that run's 21 proposals
`meal_choice` lists both picks, Stodoła 7th of 11 named by distance.

The day's food gaps are the report's: over seven runs, twelve days
(2026-12-19), a stretch whose backups hold one option or none marked short
stretches (km 78.0–78.0) and missed a 56.5 km day stretch with no food; at
`gap_warning_km` five days are marked, 30.3 to 56.5 km.

**Rejected.** D-82, which this entry supersedes (owner, 2026-11-19): its
triggers kept beside these (two rules, and the agent would still take
everything they put forward); backups as stops (time nobody asked for); a
supplies gap asked about whatever the request says (a question the rider
already answered). The ranking's meal pick researched unasked, with or
without the rider's answer: a second path to the meal's place, spent on a
place nobody chose. A field of its own for the meal pick: a type for what a
stop line holds. The meal's list capped at the backups' three: it would have
hidden Stodoła.

**Rests on.** A-12, A-18, A-20, D-85, D-107.

**Detail.**

- **Backups.** Each stretch is between the day's start, each stop with a
  position, and its end; the stops' own places are left out, nearest by detour
  first and capped by A-20, with the count past the cap. Computed by the
  placement step in `propose-stages` and again in `adjust-variant`, so a move
  or a settle moves the stretches; carried into the plan unchanged (D-57);
  listed by `save-report` under its own heading, each by its name, else by
  what it is in words, and its km, with no detour: nearly every backup is
  beside the track, so the detour read «0 min out and back» and helped no
  choice (X-12). None is a day nothing computed, never one without backups.
  The same words say what a stop's place is beside its name in a day's
  table (`PlannedStop.what`, its tags read when the stop took it; a `yes`
  read by its key, «historic place»), unless the name says it: 12-21's
  table named «Złota Perła» and «Odido» with nothing to tell a restaurant
  from a shop.
- **A day's food gaps in the report.** Beside the backups, which are
  between stops, the report states each day's longest stretch with no
  `supplies` place and with no `food` place, read over the day's km on the
  pass's own places with `survey`'s gap rule (RP-5, 2026-12-21): a place
  counts as far off as discovery searched, the line says how far, and a
  stretch of `gap_warning_km` or more is marked to consider. A category not
  searched or failed is unknown, never none (D-04). A stretch whose backups
  hold one option or none stays the services funnel's trigger above, not a
  report flag: it marks short stretches between close stops and misses a
  day's longest stretch with no food.
- **What the services funnel ranks first.** `rank-candidates` ranks the
  selected variant's day, refused without a selection
  (`ranking_without_selection`); its span is the day's, not a flag. Its services
  rank, ahead of the spread: the rider's own stops at a service, a stop line's
  restaurant or shop — the meal the rider picked among them (trigger `rider`,
  D-78) — then each stretch's **sole backup**, the one option of a stretch
  whose backups hold one. A stretch whose backups hold none is listed in
  `thin_stretches` with nothing to research (`stretch_without_backups`, info).
  The services worker researches its brief as given. A night's area has no
  trigger of its own: its services are researched where the rider asks
  (`rider`), else told as its mapped counts, and the next morning's shop is
  the next day's first stretch.
- **What §4.1 asks.** `propose-stages`' and `adjust-variant`'s `readings`
  carry one reading per ride's meal no decision placed on a `food` place —
  the rule's, a rider's meal line still a position, a stop a meal folded
  into — over A-18's quarter hour either side: `meal_choice`, the window's
  food named first, then nearest the meal's km, each with its detour, capped
  (`MEAL_OPTIONS`) with `found` the count; else `meal_in_food_gap`, the
  nearest food either way and the shops in the window, and the rider is asked
  the meal's time or place. A rule's meal on a food place is still asked; a
  rider who names none keeps it, unresearched, as told. A meal before or
  after the ride takes the town's places (D-107); food not searched is
  unknown, and no reading. Where the request states no `resupply_every`, the
  list also holds each day's stretch with no `supplies` place longer than its
  stop rhythm — `break_every`'s interval, else an hour's riding at the trip's
  pace (A-12) — as `supplies_gap`; a rider who stated `resupply_every` said
  what they want, and the backups answer it.
  `query-places --stretches` stays the view of where a rider can resupply,
  beside the rider's `resupply_every` (`stretch_longer_than_resupply_every`).

### D-89 — What a change takes away is said, and so is a settle no longer carried

**Rule.** What a change takes away is said, never undone. A move, a settle or
a fold that takes a day's only shop or food place of its stretch is
`only_service_removed` (warning), put to the rider. A re-plan compares each
variant with every stop of the run's last saved plan, in each day's issues:
a rider's stop whose unchanged line holds other minutes is
`planned_stop_minutes_changed` (warning), asked before a selection; the rest
is what the model placed or sized, one `planned_day_changed` (info) a day,
told and never asked. `save-plan` says where a settle of an adjustment made
against an earlier selection is no longer carried (`settle_not_carried`).

**Why.** A run on route 2 moved break 1 from a village's only shop before the
meal, at km 22.3, to a pond shore, and another let the rider's stop (km 24.0)
absorb the rule rest at that shop, the only one between km 2 and 47; nothing
said either. The same run's `adjustment-v1` settled `d1-rest-3.00h` on a chain
shop; the rider's later line for it absorbed that break, and plan v2 was built
without the adjustment and without a word. Its v1 with only the speed changed,
16 to 20 km/h, kept one settled place within reach, put two out of it and
shortened the rider's stop at the chain shop from 20 to 15 minutes; only
`save-plan` would have said so, after the rider's choice. Comparing settles
alone missed the minutes, and `break_id` changes with the speed.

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
  selection holding the place has carried it.

### D-90 — A stop's minutes come from the rider, a source, the effort model, or nowhere

**Rule.** Every stop says where its length came from,
`PlannedStop.minutes_origin` (owner, 2026-11-19): `rider`, `source`, `effort`
or `none`. `rider` and `source` are stated lengths, which no rule figure
replaces in a merge, a rhythm's minutes included; a line with no figure takes
the length and origin of what its marks are owed (D-85). A visit never falls
back to `effort`: a line with no figure is zero, not a share of the break
budget, since a researched visit is an addition beside that budget (D-38); a
rule mark folding into it is the merge, and gives its own origin with its
minutes. A source's figure reaches the day only through the request (D-60):
`resolve-stops` refuses a reading citing an id the run's register does not
hold (`minutes_source_not_recorded`), so `source` never rests on a retrieval
nobody made (D-17).

**Why.** A stop's duration had three possible origins and nothing said which,
so "Zamek 15 min" read the same whether the rider said it, a site stated it, or
the budget's division produced it — and the last is a share, not a
recommendation (D-34).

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
| `none` | zero: no figure, so the stop is ridden past | any other line with no minutes, `food` included |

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
