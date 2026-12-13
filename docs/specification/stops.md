# Specification: Stops

Where a day's stops go, what each takes, and how long it lasts. The
requirements, assumptions and open questions every topic reads, and the index
of decisions, are in [index.md](index.md).

### D-14 — Rest and meal stops are derived when the user states no stop time

Every day's budget and food are derived from A-12 and each stop placed along
the track; a rider's stated minutes per hour (`rider.rest_minutes_per_hour`)
replaces A-12's hourly figure, a stated figure per 200 m climbed
(`rider.rest_minutes_per_climb_step`) its climbing one, and a stated food rate
(`rider.food_minutes_per_hour`) its food one, leaving the rest of the
derivation standing. The parameters travel with the result, as a speed-model
estimate does (D-05).

Reason: R-03 requires meals and other stops in the day budget. Left silent,
the budget is zero, which makes a day of riding look like a day of touring and
puts the error in the one figure a reader acts on — the finish time. A derived figure that reports its rule is a stated assumption; a zero is
a wrong measurement.

The exclusion of the final hour is applied along the track, not to the day's
totals, because a day that climbs early and descends to the finish and a day
that climbs at the end have the same totals and different final hours.

**The budget is the breaks'; food is a rate beside it.** A meal served out
of the budget first, on the reasoning that eating is resting, turned a rider's
"5 min per hour" into two 3-minute breaks, because a rider giving a rate per
hour means breaks. Food follows the rest model instead (owner, 2026-12-01):
A-12's rate over the same counted riding, shared between the meals as the
budget is between the breaks, so a meal's length varies with the day (one of
52 at 4.5 h of riding, two of 30 at 5.06 h). A meal whose length the rider
gave keeps it — a line's figure, a meal rhythm's minutes (D-81) — and the
others share what is left; the model proposes, the rider adjusts. A mark the
budget or the food cannot pay for is no stop, and is said
(`rest_stops_rounded_away`, `meal_stops_rounded_away`). Time the rule does
not derive is named beside them (D-38).

A derived stop is a position, not a place. Before anything is searched, nothing
has been looked up there and the stop says so. Once a run has searched, it
either takes a place in reach of that position or records what was searched for
and not found; the sentence about nothing being known stops being available
either way (D-25).

Split on 2026-12-07 into this entry and D-14a.

### D-14a — The break budget and the food are floors, and a shortfall is told

Split from D-14 (2026-12-07).

**Each rate is a floor, and the day promises totals** (owner, 2026-11-23;
food 2026-12-01). After the merge (D-85) the breaks are read against the
budget and the food against the food owed, a stop's minutes counted once, to
one purpose: the meals, resupply stops and a rider's stop of a food kind or
holding the meal are food, every other stop rest. The one split is a day
under one meal interval, whose middle stop keeps the only break's share
beside the meal's. A break shortfall of more than 5 minutes, and beyond the
rounding, is put to the rider after research, in the message after the
merge, on the day as the rounds before research left it, and after a change
(procedure §5, §10), and nothing else asks about a fold. Food below its floor by as
much is told, never asked (`food_time_below_model`): the model's own meals
always meet it, so only what the rider gave or placed makes it short. **Within
5 minutes nothing is said** (owner, 2026-12-08): a run told 40 against 41 and
30 against 33, «effectively there», «just for your information», among seven
exchanges about figures before the first proposal. The next run on that route
told one shortfall, 10 min of food against 33, and nothing within the 5
(2026-12-09). **The figures' sentence is
the issue's message**, the approved wording below, so the agent says it as
given rather than rebuilding it from this entry: a run searched the
specification for this entry twice (8.6 KB) to put a shortfall to the rider.
The rest of the words are the agent's. They hold the minutes held, the model's figure and the
assumptions it comes from, then three choices — more time, reviewing those
assumptions, or leaving it — with a changed day recomputed, and name no stop
to change and promise no minutes: an added 6-minute break left a 5.9-minute
shortfall as it was or made it 19.9. They follow the day's stops, shown
first, and say which of them the breaks are, by the split above, which each
stop's kind carries: a rider told "two 5 min breaks" of a day never shown asked how
the figure was known before any stop was set, and their shop stops, which
count as food, left it where it was (owner, 2026-12-02). Approved on a recorded run with Twierdza ridden past
(owner, 2026-11-22):

> Your breaks total 35 min. The model suggests about 41 for this day: 10 min
> for each of the 2 h 14 min of riding it counts (22), plus 5 min per 200 m
> over 742 m of climbing (19). It doesn't count the last hour of riding.
>
> You could add a break, change those assumptions if they don't fit you, or
> leave it. If anything changes, I'll show you the recomputed day.

Food below its floor takes the same facts and no choices, as drafted on a
recorded run's stated 20-minute meal (owner, 2026-12-01):

> Your meal is 20 min, as you asked. For a day like this the model plans
> about 57 min of food stops: 15 min for each of the 3 h 49 min of riding it
> counts, leaving out the last hour. A longer meal or a snack stop would
> cover the other 37, if you want them.

A meal folded into a sight names the stop instead ("The meal falls at Pałac
w Ostroszowicach, a 5-min stop."). Rejected: "lengthen the breaks at km 28
and 68?", minutes a change does not keep; "either change moves or resizes the
other breaks", false under a timed rhythm; whole meals of a fixed length, food
a count while rest is a rate (4 h 50: one 30-minute meal against 57 owed);
food asked in the breaks' form, about a length the rider had just given; food
stops shortening the meals, a rule rest does not have.

### D-25 — A stop takes a place in reach of its position, or records the search

The placement step (D-40) resolves a day's rule-placed stops against the places
the run discovered, every stop in one call. What §6 may change of it is the
place — kept, declined, or settled to another — and, by the agent's `move`
within A-18's reach of the mark, the position (D-65); never its length
(procedure §6, D-60). The rule keeps the position it gave a stop and takes a
place only if one inside its window has a detour that fits its minutes (D-86);
the rule never moves a stop to find one. **A rule break's window is cut at
its neighbours** (amended, owner, 2026-12-01): it starts at
the place the stop before it took and ends at the next stop's fixed place (a
settled break, a rider's stop), else at its mark, so the stops are placed in
the order they are reached (D-86) and each is read once.

A match rewrites the stop whole: `derived` becomes false, `source_ids` gain the
category's discovery sources, `at_km` becomes the place's, the riding time it
falls after is recomputed from that, it gains the `StopPlacement` carrying the
figures the choice was made on (D-40), and `duration_min` is **unchanged**.
Matching establishes what a stop is, never how long it lasts; otherwise every
success would inflate the day (A-12).

A stop with nothing in reach keeps `derived: true` and carries a `StopSearch`:
the categories searched and at what radius, those the run has no answer
for — never searched, or failed (D-84) — and the nearest candidate of each with its distance along the route
and what reaching it would have cost.
That is the point of the whole decision. A stretch can genuinely have nothing
within reach, so a rule demanding every break be a real place would be
satisfied two bad ways -- by moving the stop until it reached one, which
distorts a schedule the riding time determined, or by naming a place nothing
established. The outcome is an attempt; a stop that stays a position is a
correct answer, and the recorded negative result is what a rider can act on.

Four things it settles:

- **One call for the whole day, not one per position.** The rule that one place
  answers one stop is global across a day's stops and cannot be applied a stop
  at a time; four calls would also be four chances to mistranscribe a figure.
  D-40 carried this to the stops the rule did not place: the same call takes
  them, so a day's stops are placed once by one arithmetic.
- **Which categories may answer which kind of stop is a parameter**, not a
  table in `constants.places`: that is planning guidance, the same boundary candidate
  ranking draws. Water is not a target by default -- a tap found within 400 m
  and presented as a break is worse than the service gap already measured.
- **The detour is in minutes, and the category radius is the only reach
  bound** (D-86). A 2.5 km attraction corridor does not send a 5-minute break 2.5 km off the
  route: the break settles only on a candidate whose detour fits its minutes,
  and offers the rest.

Two checks hold the result to its claims: `derived_stops_report_their_search`
warns when a rule-placed stop records no search, and
`area_stops_name_their_density` fails when an area stop states no measured
count over a span with its provenance -- including a `per_km` that is unknown
because the span has no length. Neither reads a stop's `at_km` against
the place it names -- that arithmetic happens once, in the placement step.

### D-26 — A choice between stops is nested, so offering one cannot inflate a day

A `PlannedStop` carries `alternatives`, a list of `StopAlternative`: stops it
could be replaced by, never stops taken as well as it. Their time is not in the
day's stop budget, because every check sums `day.stops` and nothing else.

Reason: a dense centre can be offered either as an hour's wandering or as a
visit to one known place inside it, and a rider has to be able to weigh them.
Adding both to `stops` would count both, which on a day already near its limit
fails the limit -- so the day would be made invalid by the act of offering a
choice. Nesting makes the exclusion structural rather than a rule each check
has to remember.

`StopAlternative` is deliberately not a `PlannedStop`. A self-referencing model
serves a schema whose root is a bare reference, which is what the `schema`
subcommand hands the planning agent, and the restrictions are real: an
alternative is already established, so it carries no `derived` flag and no
search, and it carries no alternatives of its own. A shared model would have to
forbid all three by a check.

### D-33 — A derived stop states the criterion that placed it, and the terrain it only happens to follow

Every stop the rest rule places carries a `criterion`: the riding-time mark
that placed it, the meal interval, the stretch since the previous stop, the
climbing over that stretch with its steepest leg, and
`placement_reads_terrain: false`. The stop's note opens with the same thing in
prose, because the note is what reaches a plan and a reader meets it there.

**The fault is a reading the rule invites and does not support.** On a recorded
run the km 10.88 break landed immediately after the route's steepest
kilometres, and the rider read it as a response to the climb. It was the 1.0 h
mark. Elevation enters the stop *budget* — 18.79 of that day's 57.57
stop-minutes came from 751.5 m of counted ascent — but never the *placement*,
and nothing in the plan said so. The same run's third stop is the other half
of it: the 3.0 h mark fell at km 36.32 where the terrain is mild, so the stop
looked forced to a distance, because it was.

So a stop now says, on the single-day route:

| Stop | Mark | Stretch | Climb | Steepest |
|---|---|---|---|---|
| rest | 1.0 h, km 10.88 | km 0–10 | 253 m | km 9–10, 76 m |
| meal | 2.0 h, km 21.87 | km 11–21 | 304 m | km 17–18, 71 m |
| rest | 3.0 h, km 36.32 | km 22–36 | 97 m | km 33–34, 23 m |

**The terrain is stated, never used.** Whether placement should consider
terrain at all is a change to the rest rule and so to A-12, and this is not
it. The figure exists so a rider can tell a decision from a coincidence, which
is what neither the plan nor the report could do before.

**Only whole legs inside the stretch are counted.** A leg that straddles the
stop carries climbing from past it, so counting it would describe route the
rider has not reached, and prorating it would assume the climbing inside it is
spread evenly, which the leg does not say. A day supplied as bare figures has
one leg, no leg fits inside any stretch, and the stop says its terrain is
unresolved rather than reporting the whole day's climbing as what it follows.

**A matched stop keeps its criterion.** The placement step rewrites a stop whole
(D-25), and the note it writes now opens with what placed the stop before
saying what was found there: "found at a café" does not say why the break is
there at all. The `criterion` field stays on the schedule's own stop and is
dropped on the way into the plan like `after_h`, the plan carrying it as the
opening of the note.

### D-38 — A day's stop time is one budget plus named additions beside it

A day's stop time is a derived budget (D-14) and, beside it, one addition per
stop the rule does not derive. The budget's own assumptions are untouched —
counted hours, counted ascent, the excluded tail, the rounding — and each
addition sits beside them carrying its name, its minutes and what placed it.
The day's schedule reports the three figures separately: `stop_budget_minutes`,
`stop_addition_minutes`, and the `stop_time_h` they sum to.

Reason: D-05. With two modes and not three, a day that gained a researched
visit had to restate its whole stop time as stated — a recorded run passed 98
minutes for a figure 58 minutes of which A-12 derived,
and the saved day then read "stated by the caller" for all of it. Nothing was
retyped and no arithmetic was wrong; what was lost was the derivation, and no
check saw it because every check recomputes the budget from the plan's own
stops.

An addition is a request line the rider approved, with its minutes, resolved by
§3.1 into a stop candidate (D-60). `propose-stages` reads that one candidate for
both the addition and the decided stop it places, so the minutes are stated
once and read twice (D-02c), and the day's stop time covers the stops it holds
by construction. The addition says what placed it — the rider's line — and
one given no length counts as zero and says so.

What it does not decide: whether a stop with no riding after it belongs in the
riding day's budget at all. That is the other half of §6's question and is open.

### D-39 — A stop with no riding on one side of it is not a break in the day

The boundary is whether any riding follows the stop, not how far along the
route it is. A stop beyond the last metre of riding is an after-ride activity
and one before the first metre is a before-ride activity; both are done off the
bike with the bike parked, at one end of the day rather than during it. It is
one rule, read from the day's own span with a 100 m tolerance for D-07's
snapping, that the day's load and validation both call, so that no two of them
can classify a stop differently.

Where the time goes: `off_ride_time_h`, a figure of its own beside riding,
stops and buffer. It does not vanish — an activity outside the ride is still
time the rider spends, and it is inside `total_time_h` — but it is outside
`riding_day_h`, which is what `max_day_duration_h` bounds, because that limit
is a limit on the day the rider rides. The narrowing of that scope is never
silent: `day_limit_excludes_off_ride_time` (info) states it, and
`off_ride_time_passes_the_day_limit` (warning) fires where the riding day is
inside the limit and the rider's whole day is not.

No arrival time is lost with it. A before-ride activity pushes
`riding_start_time` and every arrival after it back by its own length.

**Stops taken one after another arrive one after another** (owner,
2026-11-22). Off the ride, at either end, the request's line order is the
order of the arrivals, of the rows and of the detours counted. At one position
mid-ride the break comes first, then the rider's lines in their order. No stop
counts its own minutes, the order is read from positions and never from a
rounded riding mark, and a place's hours are read at that arrival. The day's
totals do not depend on it. A recorded run gave a 90-minute walk and the shop
after it one arrival, 14:09. The rider reaches that shop at 15:39, and with
a 15:00 closing it still read open.

A day
has three ends: `end_arrival`, when riding stops, buffer-free as every stop's
`arrival` is; `finish_time`, the riding day the limits bound, buffer
included; and `day_end_time`, when the rider is free. A check or a report
reading a day's end names which one it means: a report read a route-1 day's
16:17 `finish_time` as the end of riding, which had stopped 39 minutes before,
and warned of riding in the dark. A
church closing at 16:30 bounds a visit whether its minutes sit inside the ride
or after it, and all three clock times are reported so that check has figures
to read.

Reason: the rest budget exists to break up riding, and there is no riding on
one side of these stops to break up. In a recorded run a 40-minute visit at
km 64.651 — the end of the track — spent the day's rest budget and competed
against a fortress at km 19.6 and an hour's wandering for the same 8 h limit.

A-12 is decided with this rather than after it. The rest rule already excludes
the final hour of riding from the budget it derives, for the same reason; this
is that thought carried to the edge, so the two are one rule read at two
scales. A derived break can therefore never be an off-ride activity, and
`derived_stop_outside_the_ride` (warning) says so out loud if one ever is —
if it fires, one of the two rules has moved.

Unknown stays unknown. A stop with no position, or a day whose own bounds are
not given, is `"unknown"` and its time stays in the stop budget, with
`stop_addition_position_unknown` naming it. A day that counts a break twice
reads as a long day; one that moved a visit out of its budget on a guess reads
as a short one, which is the worse failure (D-04).

### D-40 — One step places every stop, against the position, the cost and the weight

A day's stops are placed in one call, by one module, against the same three
criteria whatever placed them: the position (the riding-time mark the rule
derived, or the position a decision stated), the detour to the candidate in
minutes (D-86), and what the candidate is worth (D-87), the research
component included.

The step takes the day's legs and their riding times as values, so every
caller places by the figures that budgeted the day: every variant day (D-58)
and the adjusted one (D-60), never a second placement. It resolves the day's
rule-placed positions as D-25 describes, and it also places the stops a
decision named — a rider's resolved stop, a place §6 settled a break to. Every
stop it places carries a `StopPlacement`: the position it was placed from, the
place it took, whether the detour fits the stop's minutes, the weight with its
components, and how many candidates were in reach. So the plan holds the
figures rather than prose a reader has to parse, and the arithmetic happens
once. Its `placed_by` names what placed the stop — `rhythm` or `effort`, the
rule (D-85), or `decision` — and a rule stop that took no place carries one
too, its place's figures unknown, so which rule placed it is read from the stop
either way.

**A decision is reported, not re-ranked.** For a rule-placed stop the weight
and the detour *choose* the place (D-86). For a decided one they are computed
about a place the decision already named, and `candidates_in_reach` is unknown
because nothing was ranked. A detour longer than its minutes is a warning put
to the rider and the stop stands (D-86): a worker can establish what no tag
says, and a weight that overruled that would make research worth less than a
bench. The one correction the step makes is the
position — a decided stop takes the position of the place it names, with the
stated one kept in the placement and `decided_stop_moved_to_its_place` (info)
where the two differ by more than D-07's 100 m.

**The join is the OSM reference**, read from the stop document's own
`osm_type` and `osm_id`, for the reason the research merge joins on it (D-37).
Those two fields are dropped on the way into the plan, like `after_h` and
`criterion`: they are the join, not a citation. A reference in `source_ids` is
still accepted behind them and is not where a decision should state one — a
recorded run put `osm-way-257204676` among a stop's citations and
`source_ids_resolve` failed the plan, correctly, because a place is not a
source record. A decided stop naming no
reference the run discovered has an unknown cost and an unknown weight —
`decided_stop_place_not_discovered` (info), with `unknown` saying why — never
zero and never a fit. A place research established and discovery
never matched is a legitimate case (D-04). A stop naming no reference at all
is a position by design — a town walk is the route's stretch through the town
(D-83) — so its `unknown` is kept and the reading is not raised: Bardo and
Świdnica read it on every proposal of a run and asked nothing (owner,
2026-11-30).

Reason: the three criteria were in three places. The rule placed a position,
`match-stops` resolved it, and a researched visit was chosen by hand and
entered the day as a stop document nothing weighed — so the one stop in a day
most worth inspecting was the one stop carrying no figures, and the skill had
to tell the coordinator to apply the comparison itself. A choice is
inspectable when the figures it was made on travel with it.

Split on 2026-12-07 into this entry and D-40a.

### D-40a — Placement reads a candidate's mapped hours at the arrival

Split from D-40 (2026-12-07).

**And the step reads the hours the run already holds.** A candidate's own
mapped `opening_hours`, read against the hour the rider reaches that position,
is one more component of the weight — `shut_on_arrival`, the only component
that subtracts (D-87). A mapped closure at that hour orders the candidate
behind an open one inside the same budget and buys or loses no reach, like
every other weight. The arrival is derived from the day's own figures: the
riding start, the riding hours the stop falls after, and the stops before it
whose minutes the rider has already spent. Those earlier breaks are not
optional: reading the riding time alone put a stop at the end of a 64 km day at
13:52 rather than the 14:50 the rider gets there, which is a different answer
from the same mapped value. Without the day's date a value selecting by weekday
or month cannot be read.

Three readings, and the asymmetry between them is the decision. **Unknown is
the normal case and is never a closure** (D-04): an absent value, a value using
part of the syntax the reader does not implement, a stop with no derived
arrival, or a weekday rule with no date — each is reported `unknown`, leaves
the candidate admissible, and weighs nothing either way. Only a value the
reader *does* read, saying the place is shut at that hour, carries the
component, and even then it stays a **lead**: `stop_place_mapped_shut_on_arrival`
(warning), and `claims_verified_or_leads` still says the stop is unverified.
A recorded run met a mapped `Apr-Oct` that was wrong about November, which is
why half a weight and a warning rather than a veto.

Every placed stop records the reading on its placement — the value, the moment
it was read at, the verdict, the rule that decided it and the reason — and its
note says so on every reading, including unknown. A note that mentions hours
only when they are inconvenient leaves a reader unable to tell a place checked
and open from one never checked. `validate-plan` then reports
`stop_hours_allow_the_arrival` off that record rather than reading the places
again, warning where a stop names a place the run's own data says is shut, and
counting the unknowns rather than passing silently over them. It is the one
check here that can be satisfied by a value being absent, which is why it says
how many were read.

The reader is `hours`, a module that depends on nothing: weekday and month
selectors, time ranges, `24/7` and `off`. Anything else — public holidays,
sunrise, week numbers, comments, fallback rules — makes the whole value
unreadable rather than partly believed, because a value half understood can
assert a closure it does not state.

### D-55 — §3.1 matches a rider-named stop only where no judgement is needed

`resolve-stops` takes the agent's reading of each `mandatory_stops` line, and
of each `locked_decisions` line it read as a stop, and resolves it against one
discovery pass. The agent extracts the name, the kilometre the rider gave and
the category; the tool matches only that. **A reading names its line by id**
(owner, 2026-11-30): `candidate_id(field, line)`, which `save-request` lists
per line, and the tool writes the line itself into the stored reading from
the request version it reads, so a line is never retyped. The id holds while
the line does, where an index would shift when an edit adds one. Reason: in
slice 8c's three runs the agent rebuilt the lines by script for each new
request version, 2–4 calls a run, and a retyped line is refused or drifts. `save-stop-candidates` records the
agent's or the rider's choice afterwards.

- **A name matches when it is equal once folded**: `casefold`, NFKD, combining
  marks stripped, and a table for the letters NFKD leaves whole (ł, ø, đ, ß, æ,
  œ, þ). It is compared with `name`, `alt_name`, `official_name` and
  `short_name`, and the outcome says which matched. Never a substring.
  **The fold is the package's one rule for text**: every comparison — a query's
  words, two research claims — and every identifier made from a name, a
  candidate id, a run id, a worker's file name, go through it.
- **A match is one OSM object.** Discovery stores an object once per category
  it matched; the reading's category picks the entry, and an object under
  several categories with no category read is unresolved.
- **A kilometre settles a match and never excludes a candidate.** One object
  answering the name is a match when no kilometre was given, or when it is
  inside the window around it (D-86: a quarter hour of riding at the rider's
  speed, `window_km`); otherwise every option is offered, sorted by distance
  from the kilometre. **It settles a name tie**: of several objects answering the name, the one alone inside the
  window around the kilometre is the match.
- **A category disqualifies only where the reading states one.**
  `interest_categories` (D-53) orders the options offered and never makes a
  match.
- **More than one object is a judgement** — none or two or more of them in
  reach where a kilometre was given, and the reason counts those in reach: the
  line is unresolved, with up to five alternatives — the name's matches, places sharing a whole word of it,
  places of the category within reach — and the total.
- **One order for every option list.** Where the rider's kilometre orders the
  options, nearest it first. Where none does — no kilometre given, or the
  places in a town — the rider's prioritised categories, then nearest the
  track, and only named places are
  listed: an unnamed one gives a rider nothing to choose by, so it is counted
  (`considered_unnamed`, and *N unnamed are counted, not listed* in a reason).
  On route 1 the Żabka 13 m off at km 64.35 had not been among the five
  listed from km 62.27, and Bielawa's food was led by Siesta, 964 m off.
- **A town is read apart from the place** (D-83): a reading's `settlement`
  narrows a named facility to the town's places, and a line naming only a town
  resolves to it as a position. **A kilometre given beside a town wins**, by
  this entry's rule and with no
  exception for the route's ends: the position is that kilometre with the town
  as its label, and a kilometre outside the town is unresolved with the
  conflict named.

Reason: three of an early run's five named places reached the plan because the
coordinator recognised them in the places pass, which is neither cheap nor
reproducible, and a match rule held separately by the tool
and the procedure would drift. Code settles what equality settles and offers
the rest, because procedure §3.1 leaves a doubtful match to the rider.

Rejected: substring or fuzzy matching, which settles a doubtful match in code;
a kilometre as a gate, which hides a name the rider gave behind a kilometre
they may have misremembered; a tie-break between two objects of one name
within reach of the kilometre, or with none given — the options are offered
instead; and
a tolerant, folded match of the request line itself, which would blur the one
place a misreading can be traced to.

Split on 2026-12-07 into this entry and D-55a.

### D-55a — The stop candidates document: its checks, the decisions it carries and the rider's minutes

Split from D-55 (2026-12-07).

- **Structural checks, run on creation and on every revision**: each reading's
  id names a line of the request version read (an edited line has a new id,
  so a reading of the old line is refused), every
  `mandatory_stops` line has a reading, every place is in the pass by OSM
  reference, and two lines on one place is a warning. A revision changes
  outcomes, not readings; a better reading is a new `resolve-stops` call.
- **A new call keeps what a revision decided** (route 2's run, where every call
  dropped them). A line read the same way as in
  the run's newest version keeps the outcome a decision gave it there, a place
  refilled from the pass; the response lists them as `carried`. A decided
  outcome is marked `decided` by `save-stop-candidates` when it changes one,
  never by the agent's draft, and the tool's own outcomes are made afresh. **A
  decision follows its line through an edit** (owner, 2026-11-23): the line
  the request versions' `replaces` names as its edit (D-99), followed from
  the version the decision read to the one this call reads, keeps it where it
  reads the same place fields — name, settlement, category, `at_km`, kind —
  whatever its words or minutes, `stop_decision_carried_across_edit` (info).
  A recorded run's correction "…; merge total 40min" changed only the minutes
  and dropped the lunch's place, which an agent missing the warning would have
  planned at Bielawa's node. A decision that cannot be kept — its line gone
  with no edit naming it, a place field read differently, or its place not in
  the pass — is `stop_decision_not_carried`, a warning naming `settle-stop` to
  decide it
  again.
- **The rider's minutes travel in the reading** (`StopReading.minutes`), read
  from that line's own words. They outrank every other origin of a visit's
  length, and since a revision cannot change a reading nothing adjusts them; a
  corrected figure is a new request version. None where the line gives none,
  and a range is not read: the agent asks the rider for one figure.

The document is `stops/stop-candidates-v<N>.json`, a revision (D-44), naming
the request version and the pass in itself, its row's `derived_from` and the
response; a newer request version than the one read is a warning. A run cannot
close `complete` without the call, and a request with no stop lines writes an
empty document.

### D-65 — A stop's purpose is read against what is near it, and the agent may move a break

Two readings, reported on a stop as its `alternatives` (`StopAlternative`: a
stop that could replace this one, its time the stop's own) and never applied,
both from the one placement step (D-40) when it runs for a named variant. They
name the rider's prioritised categories first, and the candidates they offer
are weighed with it (D-87):

- **A rule-placed break** reads its kilometre against the best kilometre within
  A-18's ±15 riding minutes of its mark: per kilometre —
  the route table's unit (D-23) — the discovered places of the categories its
  kind targets (D-25) within reach of the track, the best holding most of the
  rider's `interest_categories` first (D-53), then most in all. The one
  alternative is that kilometre as a `span` with its count; its note states the
  counts against the break's own kilometre, the distance and the riding minutes
  from the mark. None where no kilometre beats the break's own. The area-based
  variant carries no reading: its breaks' alternatives are already their
  options.
- **A rider's stop whose named place does not serve its kind** — a lake for a
  meal, or a line that named no place — lists the places that do, inside the
  window around the stop's position (D-86), best weight first at the arrival hour,
  the rider's priority first, as its alternatives, and says so in its note.
  Never a stretch elsewhere:
  the rider chose where. A pick completes the request (procedure, *Reading user
  input*) as a stop-candidates revision naming the place, the rider's minutes
  kept. A named place that serves the kind gets no reading. An unnamed place
  is counted in the note and never offered: nothing a rider can pick, and no
  research candidate either (D-94). A rest at Przełęcz Wilcza was offered an
  unnamed viewpoint, boundary stone and manor (owner, 2026-11-30).
- **A rider's rest at a natural place** — a saddle, a peak, a lake — also reads
  what is at it: every discovered rest place within 100 m of its place, named
  or not, by kind and distance, nearest first; none found is said, and rest not
  searched is unknown. A description of the stop, never an alternative:
  nothing in it is a place elsewhere. Where it lists one, the stop serves its
  rest (owner, 2026-12-08). The same Przełęcz Wilcza rest, its
  readings silent, was offered a bench at a bus stop 1.7 km back; the pass
  held an unnamed picnic site 20 m and a shelter 31 m from the saddle, which
  only the rider's correction found. With the reading, the next run on that
  route told both at the rider's first word, and two picnic sites within
  80 m of the rider's lake rest, with no alternative offered (2026-12-09).

**The agent may move a rule-placed break**: `adjust-variant`'s third action,
`move`, names the break and a kilometre. The break is placed again from there
through the same step, at its own minutes, the day's budget unchanged (D-60);
the breaks after it keep their marks (owner, 2026-11-14, to be revisited). A
move outside the day (`move_outside_the_day`) or further than A-18's 15 riding
minutes from the mark (`move_beyond_stretch`) is refused: further changes where
the day's time goes, which is a request change. `propose-stages` and
`adjust-variant` list the readings the agent has to act on in their response
(`readings`).

Reason: the riding-time mark decides where a break falls with no reference to
what is there. On the example track at the rider's 20 km/h the meal mark fell
at km 27.08 in four kilometres holding no food, 3.6 km past km 22–24 holding 6
of the route's 113 food candidates; two later runs put the meal at a
supermarket at km 34–36. And a rider's "lunch close to
Bielawa Lake" resolved to the lake itself: the restaurants that made it a lunch
were found by hand in the places pass the run already held.

Rejected: a score combining the counts (D-23 keeps the dimensions apart, and a
weight would be fitted to one route); a rule that moves
a break (D-86); a reading for the rider's own stop that points elsewhere on the
route; resetting the riding clock at a moved break (D-63); a type of its own
for the readings (`StopNearby`, built and dropped the same day: `StopAlternative`
already means a stop that could replace this one, and the figures it could not
hold as fields — per-category counts, the riding minutes — no check reads).

### D-85 — One merge of marks places a day's stops, whichever rule produced them

Supersedes D-63 (owner, 2026-11-18). The schedule places a day's stops in one pass along its riding
time, from four kinds of mark:

- **rest marks**, from the rider's `preferences.break_every` (D-81) where
  stated, otherwise the effort model's hours (A-12);
- **meal marks**, from `preferences.meal_every` (D-81) where stated, else
  the effort model's interval, one in the middle of a shorter day as a break
  is; a rider stop of kind `meal` is the day's meal instead, replacing the
  mark it falls before the next one of. A `food` stop is not a meal;
- **resupply marks**, from `preferences.resupply_every` with `minutes` only;
- **the rider's own stops**, fixed where they resolved.

**Precedence: rider stop > meal > break > resupply.** A mark due at or up to
A-18's quarter hour of riding before a higher one folds into it and adds its
purpose to the stop's `purposes` — a meal that is also the resupply, a rider's
stop that is also the break. A rule mark keeps the longer length. **A rider's
stop keeps its own figure** (owner, 2026-11-23), the rider's or a source's
they agreed to (D-90), over every rule's, a rhythm's minutes included: 0
like any other figure, never made 1. A line with no figure takes what the
marks it holds are owed (the lock case), a meal line its meal's length. A
break folded into a meal, the rule's or a stop holding the meal mark, is the
meal's; its share goes to the other breaks, or stays in the stop beside the
meal's where no other break stands (D-14). **Reset:** the next break is due one
interval after the last stop placed, whatever its kind; the next meal one meal
interval after the last meal, so frequent breaks never push it back. A stop
placed before a mark is due resets that clock instead of folding the mark —
unless it is a rider's stop of no minutes that nothing folded into, a stop
nobody rests at. **The clocks run on marks, not places** (owner, 2026-11-20):
a place moves a stop in its window, never the rhythm, which drifts by a window.
The effort model's marks stay out of the final riding hour; a rider's rhythm,
a break's or a meal's, places into it. The rider's stops off the ride (D-39) take part in none of it.

**Lengths:** a rhythm's are the rider's; under the effort model, or a rhythm
with no minutes, A-12's budget is split over the rest marks the merge left —
a break standing as its own stop, or one a rider's stop holds that holds no
meal — and A-12's food over the meals with no length of their own (D-14),
both computed before the merge, so a merge cannot hide a shortfall against
them. **The day promises totals, not each mark** (D-14): a fold costs
nothing the day's other stops pay for. Each rule stop says which rule placed it, `placement.placed_by:
rhythm | effort` (D-40). A fold into a rider's stop is reported as
`break_absorbed_by_rider_stop` (info, asking nothing), with both lengths and
where each folded mark was due (`folded_at_km`), and as `only_service_removed` where it leaves the stretch's
only shop or food place to no stop (D-89), and `stop_budget.absorbed_minutes`
keeps `total = derived + rounding − absorbed` checkable.

Reason: a recorded run placed the rider's 60-minute visit to Twierdza Srebrna
Góra at km 19.6 and then the rule's 1 h rest at Fort Rogowy, 400 m on and
inside the same fortress; another run's v3 put a rule break 2.8 km before the fortress visit and another 4 km after a
40-minute meal, because D-63 made only the meal give way. A rider's stated
rhythm ("snack breaks … every 28km", two runs on route 2) was read by nothing: the breaks fell at whole riding hours
and held near 28 km by the arithmetic of 22 km/h. And a rider line naming a
placed meal without minutes ("stop at 48.0 is obligatory")
took D-63's zero floor and lost the meal's 30 minutes.

D-63 rejected three things this entry adopts, each for a reason since
answered: resetting the riding clock at a rider stop, because it moves the
meal with it — the meal now keeps its own clock; absorbing a meal into a
visit — a fold now adds the meal as a purpose of the stop, and whether that
stretch holds food is `meal_in_food_gap`'s reading (D-88); and
absorbing a break into a shorter stop — the day promises totals (D-14): in a
recorded run the rider's 10 minutes at Fort Ostróg stood with the break the
fort held, their other stops paying for it (owner, 2026-11-22). The first rules
kept the longer length whoever gave it, which made those 10 minutes 18; then
the longer of two rider figures, which made a place ridden past a 5- or
20-minute stop; and `food` as the meal, under which a snack took the day's
meal.

### D-86 — A stop's detour is time, and the reach budget goes

Supersedes D-31 (owner, 2026-11-18).

1. **No reach limit beyond the category radius**: nothing past it is
   discovered. The ranking's cut on the offset goes with it.
2. **A stop's time is its minutes plus its detour**: `PlannedStop.detour_min`,
   `2 × offset_m / speed` out and back at the rider's `avg_speed_kmh` or the
   flat speed, beside `duration_min` so the origin of the stated minutes stays
   clean, and summed into the day's riding time
   (`assumptions.stop_detours`). A straight line, so a lower bound, and
   labelled so. The day table reads it as "XYZ 15 min (5 min detour)".
   **Stops are placed in the order they are reached** (amended, owner,
   2026-12-01): a candidate's arrival is the riding time to
   its own position, plus the minutes and detours of every stop before it,
   plus half its own detour, the ride out; the place chosen is read and
   published at that one arrival. A break, a settled break and a rider's stop
   add their minutes and detour as they are passed, an area break its
   minutes. The riding mark stays free of detours: the rest and meal clocks
   and the merge window read it. Before, the hours were read at the mark,
   again at an arrival without the detours, and the published arrival
   shifted after both; a recorded run read a Żabka at 14:47 and published
   15:00 minus its own detour, 14:58.
3. **A decided stop's detour longer than its minutes** is
   `detour_exceeds_stop_time` (warning), put to the rider; their yes keeps it
   with the time counted.
4. **A rule break settles on its own only where the detour fits inside its
   minutes**: candidates inside the merge window (A-18) are ordered by weight
   (D-87), then the smaller detour, and the first that fits is taken. A better
   one past that bound is offered as an alternative, never placed silently.
   The bound is the stop's own minutes, with no constant of its own. A stop
   over a settlement (D-83) carries no detour.
5. **Along the route** a rider's named stop costs nothing; a rule break is
   bounded by the merge window, a quarter hour of riding either side of its
   mark. D-31's 0.2 weight goes.
6. **`resolve-stops`' "within reach of km X"** is "inside the window around
   km X": a quarter hour of riding at the rider's speed, `window_km` in the
   stop candidates. D-55's tie fix stays.

Reason: D-31's `0.2 × along + 2 × offset ≤ 1000 m` bounded a fortress and a
roadside chapel alike, measured a straight line, and never appeared in the
day's time. On route 2, of 659 natural and 234 attraction candidates many lay
0.8–2.3 km off, and the palaces at Blizocin and Sucha Wielka 1.6 km off were
searched for nothing a plan could use, since nothing past 500 m was reachable
by a break. A detour in minutes is what the rider spends, and what a day's
time has to hold.

What D-31 fixed stays fixed: a candidate along the route is weighed rather than
gated, and a recorded day's Bielawa shops 1.8 km past the mark are inside its
window. A routed detour (road distance) would replace the straight line, but it
is an external service and a new data transfer: docs/plan/future/v3.md if a run
shows the lower bound misleads. The overnight area's detour is unchanged (D-49).

### D-87 — A candidate's weight is what it is worth to the stop's purpose

Supersedes D-32 (owner, 2026-11-18). The weight turns a discovered place into one figure for the
purpose of the stop weighing it — a break, a meal, a resupply or a visit, read
off the stop's kind — with the component names it is made of (A-19's figures).
A match orders candidates by it, then by the smaller detour (D-86); an area
break's options, a reading's alternatives, a decided stop's reported weight
and `query-break` read the same figure for the same purpose.

**The kind term is the purpose's.** D-32's weight summed how completely a
place is mapped, not what it is: a named shelter (2.0) outweighed a named
viewpoint (1.5), `contactable` rewarded services (on route 2, 18 supplies
places carried a `website` and one attraction did), and nothing said what a
place is for. The rule took a roofed shelter and a roofed bus stop where the
rider took the Srebrna Góra viaduct and Pieszyce palace, Dino where they took a
restaurant for "a proper lunch", a shelter 1.6 km past the Zawonia shops for a
break joined with resupply, and an artwork for a rest break (A-19's five
cases, each reproduced from its run's own places).

**The rider's priority and the stop's own words enter it.** `interest_categories`
(D-53) was an order the readings named first and nothing the weight read;
the weight reads it, as the ranking does (a category, a class or a minor kind),
and D-65's readings keep their order beside it. A place the rider named for
research, `selected_by: rider` in the run's newest research plan (D-67), counts
as an interest of theirs for the same term: `priority` reads a class, a
category, or a place they named, and it decides a tie between a researched pick
and another place of the window. A break rhythm's `prefer` is the stop's own
request and weighs more, and replaces the priority for that stop.

**The classes are the interest's names** (owner, 2026-12-03): `viewpoint`,
`historic`, `museum`, a plain `attraction`, `glance` (the minor kinds, D-84: in the
pass only where the rider asked for the kind) and `eats` and `sells` for the
services. A glance is an ordinary class, worth a short stop below a historic
place; a rider who wants shrines first names `wayside_shrine` as an interest too.
The figures, break / visit: `viewpoint` 1.0 / 1.0 (was 1.25: it rested on no
verdict, the rider's two picks over a roof being a viaduct and a palace, both
`historic`; equal, the rider's interest breaks the tie), `historic` 1.0 / 1.0,
`museum` nothing / 1.0 (was 0.75: the weight never chooses a museum, it orders a
visit position's alternatives and `query-break`'s options; whether a place offers
a tour is research's `visit_forms`), `attraction` 0.75 / 0.75, `glance` 0.5 / 0.5.
`contactable` stays at 0.25, equal to `documented`: at 0.5 A-19's third case
fails alone (Dino's one `website` is the chain's), and a website's value is to
research, which the ranking reads, not the stop.

**What carries over from D-32.** `researched` is the one component that is not
the place's own — a worker settled something about it, citing a source,
joined on the OSM reference alone (D-37) — and it says research happened,
never that it was favourable. The weight is not a score of how good a place
is: each component names what produced it, and it travels with those names.
`opening_hours`' presence is worth nothing (L-08); what a mapped value says
at the arrival hour is `shut_on_arrival`, the one term that subtracts.
**A weight orders; it never admits**: the window and the category radius
admit (D-86), and a researched café 1.5 km off is still eleven minutes out and
back for a five-minute stop.

**The cases pin the figures loosely.** Of 3,000 random weight sets within
±50% of these figures, 275 pass the six cases of
`tests/fixtures/places/weight-cases.json`, and they keep this table's pick in
22 of 30 windows (2026-11-22, package 0.24.0): the cases rule out weights,
they do not choose them. A-19's revisit is a labelled set of ranked windows.

### D-88 — Backups between stops, and services research only where the day turns on one

Supersedes D-82 (owner, 2026-11-19).

- **Backups.** Each day of a variant carries, per stretch between its stops —
  the day's start, each stop with a position, its end — the food and supplies
  discovered inside it, the stops' own places left out, nearest by detour first
  and capped by A-20, with the count past the cap (`DayPlan.backups`). Computed by the placement step in `propose-stages` and
  again in `adjust-variant`, so a move or a settle moves the stretches; carried
  into the plan unchanged (D-57); listed by `save-report` under its own heading.
  None is a day nothing computed, never one without backups. A backup takes no
  time: a rider who wants a shop as a stop states `resupply_every` with minutes,
  and placement makes it one (D-85).
- **What the services funnel ranks first.** `rank-candidates` ranks the
  selected variant's day and is refused without a selection
  (`ranking_without_selection`); its span is the day's, not a flag. Its
  services rank, ahead of the spread: the rider's own stops at a service, a
  stop line's restaurant or shop (trigger `rider`, D-78), then the day's
  **meal** — the place it took, else the best food inside its window — then
  each stretch's **sole backup**,
  the one option of a stretch whose backups hold one. A stretch whose backups
  hold none is listed in `thin_stretches` with nothing to research
  (`stretch_without_backups`, info). The trigger is the ranking's, not the
  worker's, and the services worker researches its brief as given.
- **What §4.1 asks.** Where the request states no `resupply_every`,
  `propose-stages`' `readings` lists each day's stretch with no `supplies` place
  longer than its stop rhythm — `break_every`'s interval, else an hour's riding
  at the trip's pace, the effort model's spacing (A-12) — as `supplies_gap`;
  a stop serving the meal whose own place is not food and whose window — A-18's
  quarter hour at the trip's pace — holds no `food` place is `meal_in_food_gap`
  in the same list, whatever the request says, with the nearest food either way
  and the shops in the window: the rider is asked the meal's time or place.
  Food not searched is unknown, and no reading. A rider who stated `resupply_every` said what they want,
  and the backups answer it. `query-places --stretches` stays the view of where
  a rider can resupply, beside the rider's `resupply_every`
  (`stretch_longer_than_resupply_every`).

Reason: two runs on route 2 had the rider name Zawonia and Siedlec both
times though discovery held both, and "resupply about every 30 min as optional"
was answered by a scratch script listing shops within 400 m per 11 km. D-82
cut the day into the rider's stretches and researched the best of each, and its
long-gap trigger never fired on either route: research was spent on stretches
holding five shops while nothing listed the shops a rider could fall back on.
Across 14 runs web research settled a service only from a chain's standard
hours and the Sunday-trading calendar, so it is worth spending where one place
is all the stretch has, and on the meal.

Rejected: D-82's triggers kept beside these (two rules, and the agent would
still take everything they put forward); backups as stops (time nobody asked
for); a supplies gap asked about whatever the request says (a question the
rider already answered).

### D-89 — What a change takes away is said, and so is a settle no longer carried

Owner, 2026-11-18.

- **`only_service_removed`** (warning). A move or a settle (`adjust-variant`,
  read break by break against the selected day) that takes a break off a shop
  or food place, and a mark the merge folds into a rider's stop with a shop or
  food place inside the folded mark's window (D-85), name that place where no
  stop takes it afterwards and it is the only one of its category in the
  stretch between the day's stops that holds it. The finding names the place,
  the stretch and the change; it is put to the rider and undoes nothing. A
  settle onto another place of the same category takes nothing away, and a
  decline is a no to that place, not a removal.
- **What a re-plan changed** (owner, 2026-11-22). `propose-stages` compares
  each variant with every stop of the run's last saved plan, in each day's
  issues. A stop is paired by what it is, never by `break_id`, which carries
  the riding time: a rider's stop by its request line, a rule's by the A-18
  window holding its old position. A place the plan held and the variant does
  not is `planned_place_reapplicable` (info) inside a break's window, naming
  the break, what it holds and its options, and `planned_place_out_of_reach`
  (warning) outside every window; a rider's stop whose unchanged line holds
  other minutes is `planned_stop_minutes_changed` (warning). These three are
  asked before a selection. The rest — a rule break's minutes or position, a
  stop with none in its window now, the day's end — is one `planned_day_changed` (info)
  a day, told and never asked, since the day promises totals (D-14). A line
  the rider changed has a new id and pairs with nothing.
- **`settle_not_carried`**. `save-plan` reads each settle of an adjustment made
  against an earlier selection, which a plan built from the current selection
  never applies: `info` where a rider's stop now holds the place, `warning`
  where no stop does, since the settle is then gone. A break of the current
  selection holding the place has carried it.

Reason: a run on route 2 moved break 1 from Rabat (km 22.3), the
only shop before the meal, to a pond shore, and another let the
rider's Platforma stop (km 24.0) absorb the rule rest at Rabat, the only shop
between km 2 and 47; nothing said either. The same run's `adjustment-v1`
settled `d1-rest-3.00h` on Dino; the rider's later Dino line absorbed that
break, and plan v2 was built without the adjustment and without a word. Its
v1 with only the speed changed, 16 to 20 km/h, kept one settled place within
reach, put two out of it and shortened the rider's Dino from 20 to 15 minutes;
only `save-plan` would have said so, after the rider's choice. Comparing
settles alone missed the minutes, and `break_id` changes with the speed.

Rejected: refusing the change (the rider may want the pond); counting food and
supplies as one service (a café is not the shop a rider needed); reading the
backups' cap (the count is the category's, over everything discovered).

### D-90 — A stop's minutes come from the rider, a source, the effort model, or nowhere

Owner, 2026-11-19. Every stop says where its length came from, `PlannedStop.minutes_origin`:

| Origin | The minutes are | How they reach the day |
| --- | --- | --- |
| `rider` | the rider's figure (D-55), a rhythm's `minutes` included, 0 a stop ridden past | a request line or rhythm |
| `source` | a source's figure the rider agreed to, its ids in the stop's `source_ids` | a request line whose reading carries `minutes_source_ids` (§5's proposal, the rider's yes) |
| `effort` | the effort model's share of the break budget or of the day's food | the merge of marks (D-85), or a `meal` line with no minutes |
| `none` | zero: no figure, so the stop is ridden past | any other line with no minutes, `food` included |

A `meal` line with no minutes is a meal with no length of its own: a meal
rhythm's minutes where the rider stated one, `rider`, else its share of the
day's food, `effort` (D-14; owner, 2026-11-22: such a line had taken 14
minutes of break share). Off the ride it is in no merge and no share, and
takes the rhythm's minutes, else A-12's 30. A meal length stated with no
place is no field: it stays in `stop_preferences`, in the rider's words,
until it becomes a meal line (procedure §4.1). `rider` and `source` are
stated lengths, which no rule figure replaces in a merge, a rhythm's minutes
included; a line with no figure takes the length and origin of what its marks
are owed (D-85). A visit never falls
back to `effort`: a line with no figure is zero, not a share of the break
budget, since a researched visit is an addition beside that budget (D-38);
a rule mark folding into it is the merge, and gives its own origin with its
minutes. `placement.placed_by` says where a stop is, this how long: they
differ for a rhythm without minutes, the lock case, a meal line without
minutes and a merge where the folded mark's length stood. A source's figure reaches the day only through
the request (D-60): `resolve-stops` refuses a reading citing an id the run's
register does not hold (`minutes_source_not_recorded`), so `source` never rests
on a retrieval nobody made (D-17). `stop_preferences` is a stance, never a
figure, and nothing scales one.

Reason: a stop's duration had three possible origins and nothing said which,
so "Zamek 15 min" read the same whether the rider said it, a site stated it, or
the budget's division produced it — and the last is a share, not a
recommendation (D-34).

Rejected: the source's figure taken from the merged research by
`propose-stages` (minutes the rider never approved, against D-60); the
effort share as a visit's fallback (an invented length for a stop nobody
timed).

### D-107 — A stop in the area a day ends in is that day's evening

*Partly built (0.61.6, 2026-12-13): the placement, the part of the day, the
evening past dusk and the evening meal. Not built: the planner reading the part from the
rider's words and asking (the skill).* Over more than one day:

- **A stop inside the overnight area a day ends in is the arriving day's**,
  after the ride: time off the bike at the day's end, outside its riding limit
  and inside the rider's day (D-39). It is the next morning's only where the
  rider says so, as their line. The rider is asked only where the choice
  matters: hours that suit the morning, an evening past dusk.
- **The area is the unit, not a kilometre.** Where in the area the rider
  sleeps is unknown (R-04), so a stop anywhere in it is the evening, before
  the night's kilometre as well as past it; a stop in the area the day starts
  from is the day before's.
- **Each stop says which part of the day it is in** (`day_part`: `ride`,
  `before_ride`, `after_ride`), and so which time it counts in: a break inside
  the riding day the limit bounds, or time off the bike at one end of it.
  The rider's words decide first — a line saying "after the ride" or
  "before we ride on" — then the area, then the kilometre (D-39). Every
  reader of the part takes it from the stop: the day's timing, the placement
  and its clock, `validate-plan`. An evening stop is reached when the riding
  ends, and its hours read at that time.
- **An evening meal is a stop line, not the ride's meal.** A meal the rider
  agrees to at the night's town is a `mandatory_stops` line in their words,
  resolved to the town as any line naming one is (D-83), its options the
  town's food places; its place is the rider's pick or left open. Off the
  ride by its part of the day, it takes part in no merge of the ride's
  breaks and leaves the day's own meal where it was; with no figure it
  takes the rider's meal rhythm's minutes, else A-12's meal (D-90).
- **An evening past dusk is told.** Where the riding ends by civil dusk and
  the day's end, its time after the ride included, is later, an info says so
  (`day_end_after_dusk`); a ride ending after dusk is `finish_after_dusk`'s.
  Information, never a limit (D-75).
- **The area's own services are the rider's ask.** The evening's food or
  anything for the night is researched where the rider asks for it (D-88's
  rider's trigger), and otherwise told as the area's mapped counts. The next
  morning's shop is the next day's first stretch, under D-88's backups.

Reason: a stop on a day's end fell to the next morning, so an evening in the
town a day arrives in landed on the wrong day; D-39 already counts a stop
with no riding on one side. Riders asked for evening and morning supplies by
name in earlier runs, and services research took them as the rider's
(owner, 2026-12-11).

Rejected: the next morning by default, as a known issue; asking the rider
every time; the area's extent as the plan's only evidence (owner,
2026-12-13): areas are built from overnight bins, not the town, and the first
run's Żmigród castle lay 1.5 km before the night's area, in another; a
`position` field (a word already taken twice: `ride_position`, a position
resolution); a day number on the stop reading, which a changed day count
would leave stale; a trigger of its own for the arriving day's evening food, where
the area holds one food place or none — with R-04's nearby services, a later
version's.
