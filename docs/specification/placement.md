# Specification: Placement

A stop at a place: the search in reach of its position, the detour, the
weight, the rider-named stop, and the backups between stops. The requirements and assumptions every
topic reads, and the index of decisions, are in [index.md](index.md).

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
§6 settled a break to. Every stop it places carries a `StopPlacement`, and
**code writes no `notes`** on a stop or an alternative: the fields hold the
figures. **A decision is reported, not re-ranked.**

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

- **`notes`** stays on both models, empty, so an older plan still reads (D-48).
  Until 1.5.1 code wrote the placement there again as prose, 6 to 17% of a run's
  stage and plan documents, and neither the report, the page nor a command's
  response read it (2026-12-31). What no field of the plan holds is in the run's
  other documents: a place's distance from the track and its tags in the
  discovery pass, a moved break's old position in the adjustment and the stages
  before it, the mark's criterion in the schedule (D-33).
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
  route's stretch through the town (D-83a) — so its `unknown` is kept and the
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
weight and a warning rather than a veto. A record that holds hours only when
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
  on every reading, including unknown.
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

**Rests on.** D-83a, D-86.

**Detail.**

- **The id** is `candidate_id(field, line)`, which `save-request` lists per
  line; the line is written from the request version the tool reads, so a line
  is never retyped. In the call that also saves the line (D-122) no id is known
  yet: the reading gives the field and the exact words, the tool makes the id
  from them, and words the request does not hold are refused.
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
- **A town** (D-83a): a reading's `settlement` narrows a named facility to the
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
  with its count. None where no kilometre beats the break's own. The
  area-based variant carries no reading: its breaks' alternatives are already
  their options.
- **A rider's stop whose named place does not serve its kind** — a lake for a
  meal, or a line that named no place: the places that do, inside the window
  around the stop's position (D-86), best weight first at the arrival hour,
  the rider's priority first, as its alternatives. The rider chose where. A
  pick completes the request (procedure, *Reading user input*) as a
  stop-candidates revision naming the place, the rider's minutes kept. A named place that serves the kind gets no reading. An unnamed place
  is never offered: nothing a rider can pick, and no research candidate either
  (D-94).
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

### D-86 — A stop's detour is time, and the reach budget goes

**Rule.** A stop on the ride costs its minutes plus its detour,
`PlannedStop.detour_min`, `2 × offset_m / speed` out and back, summed into
the day's riding time (`assumptions.stop_detours`); a stop off the ride
(D-39) or over a settlement (D-83a) costs its minutes only. Nothing past the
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
  named for research, `selected_by: rider` in each standing brief of its
  day (D-67, D-71), counts as an interest of theirs for the same term:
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
minutes, and placement makes it one (D-85). Services research is spent only on
a place the rider chose or the one place a stretch has: the selected day's
ranking puts the rider's stops, then each stretch's sole backup, ahead of the
spread, and its trigger, not the worker, says why. Before it is spent, §4.1's
second round asks the rider to pick each ride's meal place from the food in
its window, unresearched, or its time where the window holds none, and, where
the request states no `resupply_every`, about each stretch with no shop longer
than the stop rhythm. The pick is a stop line, researched as theirs.

**Why.** Two runs on route 2 had the rider name two villages discovery held,
and "resupply about every 30 min as optional" was answered by a scratch script
listing shops within 400 m per 11 km. D-82's stretch-best research spent on
stretches of five shops, its long-gap trigger never firing, while nothing
listed the shops to fall back on. Across 14 runs web research settled a
service only from a chain's hours and the Sunday-trading calendar: worth it
where one place is all a stretch has, and where the rider eats. That place is
the rider's (owner, 2026-12-21): the ranking's own meal pick, researched
unasked, lost to the rider's in `20261209T160114Z-single-day`, 10 services
retrievals on lunch and none confirmed; in `20261221T143734Z-multi-day-alt`,
given no list on day 3, the rider said «the half way point meal needs a
specific place», and over its 21 proposals `meal_choice` lists both days'
picks, one 7th of 11 by distance. Over seven runs, twelve days (2026-12-19), a
stretch whose backups hold one option or none marked short stretches (km
78.0–78.0) and missed a 56.5 km stretch with no food; at `gap_warning_km` five
days are marked, 30.3 to 56.5 km. Backups show no detour: nearly all are
beside the track, «0 min out and back» helping no choice (X-12).

**Rejected.** D-82, which this entry supersedes (owner, 2026-11-19): its
triggers kept beside these (two rules, the agent taking all both put forward);
backups as stops (time nobody asked for); a supplies gap asked whatever the
request says (a question already answered); the ranking's meal pick researched
unasked (a second path to the meal's place, spent on a place nobody chose); a
field of its own for the pick (a type for a stop line's content); the meal's
list capped at the backups' three (it would have hidden the pick).

**Rests on.** A-12, A-18, A-20, D-85, D-107.

**Detail.** **Backups**: each stretch runs between the day's start, each
positioned stop and its end, the stops' own places left out, nearest by detour
first, capped by A-20 with the count past it; computed by placement at each
proposal and adjustment, moving with a stop, carried into the plan (D-57). The
report lists each by name, else in words, and km; none is a day nothing
computed. The same words follow a stop's name in a day's table
(`PlannedStop.what`, its tags read when it took the place, a `yes` by its key,
«historic place») unless the name says it. **The day's food gaps**: the report
states each day's longest stretch with no `supplies` and with no `food` place,
by `survey`'s gap rule over the pass's places (RP-5, 2026-12-21), a place
counting as far off as discovery searched, a stretch of `gap_warning_km` or
more marked; a category not searched or failed is unknown, never none (D-04).
**The funnel**: `rank-candidates` ranks the selected variant's day, refused
without one (`ranking_without_selection`); ahead of the spread, the rider's
stops at a service, the picked meal among them (trigger `rider`, D-78), then
each stretch's sole backup. One with none is in `thin_stretches`
(`stretch_without_backups`, info). A night's area has no trigger: its services
are researched where the rider asks, else told as mapped counts. **What §4.1
asks**: `readings` of `propose-stages` and `adjust-variant` hold one per
ride's meal no decision placed on a `food` place (the rule's, a rider's line
at a position, a folded stop), over A-18's quarter hour either side:
`meal_choice`, the window's food first, then nearest the meal's km, each with
its detour, capped (`MEAL_OPTIONS`), `found` the count; else
`meal_in_food_gap`, the nearest food either way and the window's shops, the
rider asked its time or place. A rule's meal on a food place is still asked,
and stays unresearched, as told, if the rider names none. A meal before or
after the ride takes the town's places (D-107); unsearched food is unknown, no
reading. Without `resupply_every`, each day's stretch with no `supplies` place
longer than its rhythm (`break_every`'s interval, else an hour at the trip's
pace, A-12) is a `supplies_gap`; with it, the backups answer, and
`query-places --stretches` shows where to resupply
(`stretch_longer_than_resupply_every`).
