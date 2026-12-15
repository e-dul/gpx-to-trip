# Specification: Stages and the day's schedule

Stage variants, the selection and its adjustment, and what a day's schedule
carries. The requirements and assumptions every topic reads,
and the index of decisions, are in [index.md](index.md).

### D-15 — A day that rests on something unresolved is marked provisional

`DayPlan.provisional` says this day's figures are not to be acted on as
planned. It is a state, not a caveat: `uncertainties` says what to note about a
day, `provisional` says the day is not finished. A provisional day must record
in `uncertainties` which unresolved item makes it so, which
`provisional_days_name_their_blocker` in `validate` warns about when it does
not.

The reverse is deliberately not inferred. A benign caveat — a preference
exceeded for a stated reason — is not a blocker, and deriving the state from
any recorded uncertainty would mark finished days unfinished.

Reason: procedure §6 required both the mark and the item behind it, and nothing
carried either. A reader could not tell a day whose research had not run from
one that was complete, and no check or report could, because the distinction
existed only in prose.

### D-30 — A day is built by a tool from the run's own documents, and versioned

A plan's days are computed by `propose-stages` — each variant day's load,
clock times and placed stops in one pass (D-57, D-58) — recomputed by
`adjust-variant` (D-60), and taken by `save-plan` from the run's selection and
its adjustment rather than from the draft (D-59). Nothing between computes a
figure, and a draft that lists days of its own is saved as given, not mixed
with the selection's.

Reason: hand-assembly was the single place in the workflow where a
consistently wrong figure passed every check, because `save-plan` validates a
structure and `validate-plan` checks a plan against itself — so a day whose
figures were retyped agrees with itself and is still wrong. Early runs used a
script of about 150 lines to copy values across, which mitigated the fault
without removing it. A day assembled from one call's schedule and another
call's stops had to be refused where the two disagreed; a variant's day is one
computation, so its stops and its budget cannot come from different
evaluations.

**Versioned for the reason a plan is (D-13).** The proposal, the selection and
the adjustment are each a revision, so a day that was adjusted and the day it
replaced are both part of what the run did, and two versions side by side are
what a reader needs when they ask why a day changed.

**The judgement arrives separately from the figures.** A `DayJudgement`
document carries the date, the assumptions, the uncertainties, the overnight
area and whether the day is provisional — what no tool can calculate and
someone has to be accountable for. Its unknown fields are rejected rather than
dropped, so a misspelling cannot silently lose an uncertainty.

**A run's own documents belong in the run, and the rule is one check for every
command that reads one.** Every input whose path is not inside the run being
written is named, and the rule **splits by severity**:

- `input_outside_the_run`, an **error**, for a role that is only ever a
  document a tool wrote — a bins table, a places pass, a proposal, a plan. Such a document is addressable in the run it was written into, so one
  taken from elsewhere is a provenance break: the run would record figures read
  from a document it cannot show. Nothing is written and the call is refused.
- `input_not_in_the_run`, a **warning**, for everything else. A recorded run
  assembled a day from a judgement in a scratch directory, so the run recorded
  a path that would not exist the next day: the figures were all from tools and
  what the day's prose rested on was somewhere else, which is D-06d's rule about
  evidence one step in. Whether such a path is durable is not something the tool
  can tell — a judgement kept beside the code is fine and the same file in a
  temporary directory is not — and the same holds for a draft or a judgement
  the agent wrote. A rule that had to tell those apart would need a list
  of exceptions, which is the test D-28 sets for a check. So the fact is
  recorded and the choice stays the caller's.

### D-49 — A detour is twice the straight-line offset, and no route is found

A detour cost is `2 × offset_m`: the straight-line distance from the track to
the place, ridden out and back. It is **derived, not unknown**, so procedure
§4's invariant is satisfied by a figure rather than by a null — and it is not
an `offset_m` reported as a cost, which is the thing that invariant forbids.
A stop's detour is the same factor in minutes (D-86).

**It is an estimate and says so.** A straight line is a lower bound on the road
distance, so a detour cost under this rule understates a real one; what it
never does is understate it as zero or omit it. The overnight's figure is a
distance, half folded into each of the two days the night borders: the ride
out ends the arriving day, the ride back starts the next (D-103; owner,
2026-12-11, "50/50"); the trip's last day rides out to no night. The speed
model times it as riding. The plan's area records its offset
(`OvernightArea.offset_m`), so `hard_limits_respected` counts the same
distance; an area with no offset leaves its two days' limits unverifiable
(`overnight_detour_unverifiable`), not met.

Reason: docs/vision.md specifies no route finding, and a router is the only
thing that could do better. A cost every tool can derive from what a run
already holds is worth more than a correct cost that needs a service, a key and
a network call at the one step that must stay cheap. Revisiting it means
introducing routing, which is a V2+ question and is noted as one in
docs/plan/future/v3.md § *A routed detour*.

### D-57 — The days are proposed from the overnight areas, a limit broken returned flagged

`propose-stages` splits the route into days for §4 and writes
`stages/stages-v<N>.json`, a revision (D-44): a new proposal replaces the
current one, so D-56's supersession check sees a plan built on an earlier one.
It reads the request record, the route-bins table and the pass that table was
built from, and the stop candidates, each the newest unless the caller names
another, and names each in `derived_from`. Limits come from the request record
only. Its one setting of the agent's own is the buffer, the trip's contingency
(procedure §6), recorded in the pacing and the row's parameters (D-54: a tool's
setting, not a rider fact); an adjustment reuses the proposal's pacing.

- **A day ends in an overnight area**: a run of adjacent route-table bins each
  holding an `overnight` candidate, cut between each two towns or villages
  it holds (D-83's settlement nodes, `place` city, town or village) at the
  emptiest bin between them, which goes with the nearer one; a hamlet does
  not cut. An area is named by the town or village it holds, or, holding
  none, as near the nearest one; with none on the route, by its
  kilometres. Its night is the end of its bin with the most candidates, a
  tie to the one nearer the track, and it counts the food, supplies and
  attractions mapped inside it, as counts (R-04). An area holding the
  route's start or end is no night, so no day ends in the area it starts in.
  A day's area cites the discovery records its facts rest on: its places to
  stay, the settlement naming it, and each category it counts (R-05). Every
  day but the last has one, and `validate-plan`'s `overnight_is_area` warns
  on a day without.
- **A day count's starting split** is chosen among every combination of
  nights, each day assessed through the day arithmetic below from its own
  start and with the rider's stops: the splits meeting every hard limit, and
  among them the smallest largest distance of a day from the preferred
  distance (an even share where none is stated), then the smallest sum of
  those distances, then the nights holding more places to stay. Where no
  split meets the limits, the one missing them least: the smallest largest
  relative excess over a limit. A night the rider pinned is the only one its
  day may end at (D-103). A count with fewer nights than it needs has no split.
- **Day counts** run from the smallest count a split meets the hard limits
  with to `ceil(total / preferred) + 1`, at most four counts, none too small
  to hold the last pinned night; each count below them is recorded with the
  limit its closest split breaks (`counts_ruled_out`). A fixed `days` is the
  base, and the smallest count meeting the limits is added where it falls
  short. Where no count meets them, the counts are the preferred distance's,
  each split the closest miss. A request bounding nothing tries 1 to 3.
- **Assessed in full only once the split is the rider's**: one day, or a
  count every night of which is pinned. That split is a variant, with its
  area-based copy (D-58); every other count is the outline's line (D-104)
  and no variant. Each day is a `DayPlan` loaded through the schedule's one
  day arithmetic: riding at the trip's pace, A-12's budget over the day's own
  legs, the rider's resolved stops at their minutes (zero, and saying so,
  where none were given), the buffer, and each night's detour, half on each
  of the two days it borders (D-49). Its `schedule` carries the violations;
  `day_characteristics` the figures a day is compared by; its climbing is
  the profile's, flat where elevation is missing (D-09).
- **A split breaking a hard limit is returned flagged**, never moved or
  withheld: `meets_hard_limits` False with the figures, a warning where some
  break one, an error (exit 3) where none meets them — no variant, or no
  outline line — naming the closest miss. A plan is built on a violating
  split only on the rider's decision: a changed limit or day count is a new
  request version; keeping the split is the rider's words quoted in the
  selection (`over_limit_accepted`), which `select-variant` otherwise refuses
  and with them saves, warning. The plan built on it fails
  `hard_limits_respected`, and the report's header names it a partial result,
  each day and limit it breaks (0.63.4).

`propose-stages` is required for `complete` on every run.

Reason: nothing chose a stage boundary — the rider stated them or the agent
did — and a refusal hides the figure a rider would change: 82 km against an
80 km limit asks a different question from 300 m of climbing too many. Code
owns the arithmetic and the splits; the recommendation is the agent's, the
split the rider's (D-103). An area holds one town or village because a rider
names a night by a place (owner, 2026-12-12: "it gives clear identification
to area"): on `example/multi-day.gpx` an uncut run held Szczawnica and
Krościenko in 9 km. A split the rider keeps over their own limit is theirs
to keep (owner, 2026-12-14): the refusal left the failure path with no plan
to report, and a partial result states the gap where a refusal hid it.

Rejected: an even-split estimate of the fewest days (4 where a 3-day split
met every limit); four distance strategies, an area looked up after (a
one-kilometre day, the same split twice), every count assessed in full
(27 to 36 KB a variant, D-104); the sum alone as the measure (180.9 km in 3
days at 70: 29.1 for 70/70/41 and 60/60/61 alike); withholding a split that
breaks a limit; limit flags; a day ending at any kilometre. For the area: a
length cap (at 5 km it cut Milicz out of its own area); only candidates near
the track (1.5 km left `multi-day-short.gpx` 7 areas of 15).

### D-58 — A variant's days carry their stops, and one variant commits to stretches

`propose-stages` places every variant day's stops through D-40's one step,
with the legs the day was budgeted on, the pass the route table was built
from and the default targets.
So a variant's days are `DayPlan`s with their stops, and a chosen variant
becomes the plan's days with no placement left to do.

- **A named variant commits to places.** A rule-placed break takes the place
  in reach the weighted cost chooses, or stays a position carrying its
  search. The rider's resolved stops are decided stops carrying their
  `candidate_id`: a place outcome has its cost and weight reported against the
  place, a position outcome keeps the rider's kilometre with its figures
  unknown. Each day's `schedule.placement` records the budget, the targets,
  the date the hours were read for, and the issues; research runs after §4,
  so nothing was weighed by it.
- **One variant is area-based**: the first variant's split, `area_based`
  true, id `<n>d-area-based`. Each rule-placed break whose stretch holds a
  candidate is a `PlannedStop` with a `span` — the stretch (A-18), the count,
  the source — its options as `alternatives`, its minutes and its arrival at
  the mark; one whose stretch holds none is matched as any other. Decided stops
  are never areas. The overnights are areas in every variant, so the variants
  differ by stops only.
- **An unresolved line makes every day provisional**, each naming it in
  `uncertainties`: with no kilometre, every day is one it could fall in.
- **Each day lists where stopping makes sense**: every D-27 window overlapping
  it, per category but overnight, found at the background itself and
  accepted by A-16's occupancy, each with its `peak_ratio` — its densest
  kilometre over the background. The core factor never changes a window,
  only which are accepted, so that one figure carries every setting and no
  second run or parameter is needed. Figures with no time; which window a
  break or a visit uses is the adjust step's.

Reason: a variant whose days hold no stops leaves §6 to place every one, and
a rider shown variants cannot compare what a day offers. The area-based
variant is the one that leaves the agent most room: a break with its options
and a rough time rather than a place chosen on unweighted tags before any
research. Its stretch is not a D-27 window, because breaks fall mid-route
where windows are weak or absent — on route 1 every window at
factor 2 is a start or end town.

Rejected: an area-based variant with every stop an area regardless of its
candidates (an area of nothing fails `area_stops_name_their_density`);
choosing between place and area per stop by how many candidates are in
reach (a second rule beside the variant that already makes that choice);
density at several core factors as a parameter, which hands the agent a
setting to pick rather than a figure to read; and a window's time budget,
which comes from the rider only (D-83).

### D-59 — The agent's choice of variant is a run document, and the plan is built from it

At the end of §4 the agent records the variant planning continues with —
over more than one day among the variants of the split the rider pinned
(D-103), on one day among the day's own:
`select-variant` takes its draft — the `variant_id`, the reason, and what each
other variant gives up (`StageSelection`) — checks it against the run's newest
proposal and writes `stages/selection-v<N>.json`, a revision whose row names
that proposal. A tool reads the current selection; none takes the choice as a
flag. An id the proposal does not hold is refused, and so is a variant breaking
a hard limit: the rider's decision about it is a new request version and a new
proposal (D-57), so the refusal names the violations to take to them.

`save-plan` with no days in the draft builds the plan from the
selection — the variant's `DayPlan`s, from the proposal the selection names —
with an optional day judgement laid over each, in riding order. A judgement
names the overnight area for the rider, gives the boundary's reason, and adds
assumptions and uncertainties; it never clears a provisional day (D-15). The
area's kilometre and offset stay the proposal's and each side's sources are
kept, so nothing is retyped (D-13); a night the proposal holds no area for is
the judgement's as it stands. The plan's row names the selection and the
judgements, so `plan_inputs_are_current` reaches a superseded selection or
proposal through them. No field on `Plan` records the variant: the row states
it.

A day carries `boundary_reason`, and `validate-plan`'s
`off_preferred_days_give_a_reason` warns on every day — the last included —
more than one route-bins row (1 km) from the preferred distance without one.
It passes, saying so, where no preferred distance is stated.

The pins reach the selection through its row: the proposal it names derives
from the stop candidates, which name the request version holding the locked
lines. No field of the selection repeats them.

Reason: procedure §4 has the agent choose before §5 and §6 read the choice,
so it cannot wait for `save-plan`; and since one proposal holds every variant,
naming a document no longer names a variant. The split is the rider's
(D-103), so what is left to choose is how its days are filled. The reason rule (R-07) was prose
nothing checked.

Rejected: `save-plan --variant`, which records the choice after the steps
that need it; a `stages` field on the selection or a variant field on `Plan`,
second sources for what a row states; exempting the last day from the reason
check, a second rule to follow; and reading the tolerance from the stages
document, which a plan on the rider's own boundaries does not have.

### D-60 — §6 adjusts the selected variant, and never adds time

`adjust-variant` takes the agent's draft — every adjustment to the selected
variant, the whole set each time — and recomputes that variant from its own
split, writing `stages/adjustment-v<N>.json`, a revision whose row names the
selection and the research merge it read. The document holds the adjustments
and not the variant they produce (D-94): `query-break` and `save-plan` apply
the newest adjustment of the current selection again, from the selection and
the merge its row names, where there is one, else read the selection's
variant, and `save-plan` names it in its row. Three operations, each on one rule-placed
break, named by its `break_id` — its day, kind and riding-time mark, as the
day's `schedule.stops` and each placed stop carry it. The id
holds while the marks hold — a rider stop resets the marks after it (D-85),
which makes them a later proposal's breaks — and an adjustment naming a break the variant does not hold is refused
(`break_not_found`), so one written for a break a later proposal absorbed or
re-placed never lands on another:

- **decline** a place: it leaves that day's candidates and the break is placed
  again without it, at its own minutes.
- **settle** a break — a place or an area — to a chosen discovered place
  within A-18's reach of its mark, as a move: the break takes it at its own
  minutes, and its placement is a decision (D-40), the cost and weight
  reported, nothing ranked. A place further off is refused
  (`settle_beyond_stretch`, `settle_outside_the_day`), a meal's, an area's and
  a researched place's alike: it is the rider's line with its minutes, after
  their yes. A recorded run settled a km 21.6 rest onto km 82.7 with no word,
  the longest gap between stops going from 24.7 to 38.4 km.
- **move** a break to a kilometre within A-18's reach of its mark, placed again
  from there at its own minutes (D-65).

**The rider's facts set how much a day holds; the agent fills only what the
rider left unstated, says so, and offers it as the rider's to change. Where
the day's time is spent within that is the agent's** (reworded, owner,
2026-12-08). The buffer is the case: where the rider states none, the agent's
figure is stated in the first proposal as theirs to change, and is 0 where the
day ends in a stop the rider can shorten before a fixed point, that stop
giving way first. A run held 45 min, copied from an example sentence, on top of
the rider's own 40 between the end of the route and their limit, then offered
to cut a stop; the rider set 25 (2026-12-07). On the same request after the
reword (2026-12-09), the planner passed no buffer of its own and quoted no
figure. The rider's stated 20 min went into both the deadline and the buffer,
an open case, not yet a rule. A settled place whose stated minutes exceed its break keeps the
break's minutes and is reported, `visit_exceeds_break`, with the extra
minutes as the question to put. Once approved it is a request line with its
minutes, which §3.1 resolves and `propose-stages` counts in the day's load —
so D-38's additions beside the budget now arrive from the request, and a
visit's minutes have one way in. Speed, stop pattern and a buffer the rider
states are rider facts (D-54, D-74): a change is a request version and a new
proposal, not an adjustment.
No adjustment moves a boundary; re-staging is another selection, or a new
proposal. An adjustment naming a day, a break or a place the variant and the
pass do not hold applies nothing.

Reason: nothing changed a selected variant's days, and the chain that could —
`evaluate-day`, `match-stops`, `assemble-day` — counted a visit twice when one
document was passed to two of its steps. Recomputing from the variant keeps the
adjusted days the proposed days with only the adjustments differing.

Rejected: an *add a visit* operation, which would let the agent add time the
rider never approved; a speed or stop-time override on the command; a
duplicate-stop check in `validate-plan`, against a mechanism this removes;
moving a boundary here.

### D-61 — One chain builds a plan, and the day-level commands are retired

A plan is built by one chain: `propose-stages` → `select-variant` →
`adjust-variant` where a day needs it → `save-plan` (D-57 to D-60).
`evaluate-day`, `match-stops`, `assemble-day` and `propose-areas` are removed,
with `save-plan --day`, which only ever took `assemble-day`'s output. What only
they did moved:

- **A variant day is the full schedule record** — clock times
  (`riding_start_time`, `finish_time`, `day_end_time`), the stop budget's
  derivation, the additions and what placed them, time off the bike at either
  end — because `day_stops` builds every day through `day_load.evaluate_day`. The
  report reads `finish_time` and `day_end_time` off the plan's day.
- **A rider's stated stop pattern** is the rider's typed minutes (D-54).
- **A complete run requires** `resolve-stops`, `propose-stages` and
  `select-variant`; not `adjust-variant`, since a selected variant may need no
  change.

Reason: two chains building a day — one per day by hand-chosen spans, one per
trip from the variants — would each need the other's checks, and the older one
counted a visit twice (D-60). Everything a rider sees now comes from a variant
the agent chose and recorded.

Rejected: keeping the flags those commands took — a target is a project
default, a date the request's, an allowance a time nobody gave (D-83), a core
factor became `peak_ratio` (D-58), and a speed or stop-time flag is a rider
fact (D-54); migrating old runs (D-48); and a duplicate-stop check in
`validate-plan` against a mechanism that no longer exists.

### D-68 — A day with room before its deadline is put to the rider, with the buffer as the threshold

`propose-stages` and `adjust-variant` return `spare_time` per variant, one
entry for every day: the deadline and its source (the limit, the day's own or
the trip's), `day_end_time`, civil dusk where known (D-75), the buffer, the
room, the minutes already agreed with their words, and an outcome. Each
response names the request version it read (`request_record`); where the run
holds a newer one, `adjust-variant` and `fit-stops` warn (`stages_stale`), as
an agreement saved since is not in the figures.

- **The deadline is the whole day's**, from the day's own limits where it
  states them (D-105): the nearest of the rider's
  `preferred_finish_time`, `max_finish_time` (D-74) and the day's start plus
  `max_day_duration_h`, each stated or worked out from their words (D-69),
  against `day_end_time`, which holds the buffer and time off the bike at
  either end (D-39) — an activity after the ride is still the rider's time.
  Neither set is `no_deadline`: the room is unknown, not zero, and the day's
  time frame is asked (D-105), never read as no room. A run's planner read an
  empty entry as no room on a day ending at 15:12 with sunset at 21:03.
- **The room** is the limit less the whole day, the buffer included — the
  rider's where stated (D-74). Room of at least one buffer is `ask`: the rider is asked whether to fill it (procedure
  §4.1). Room under one buffer is `suggest`: close to the contingency, and the
  report may say what it could go to. No room is `none`, its figure kept and
  no windows listed — the limit check speaks of the overrun.
- **The question comes with a proposal** (owner, 2026-12-08). How much a day
  holds is the rider's; with the question go the ranked places the day
  already holds, from its labelled windows, the one the day ends in first,
  priced by `fit-stops` and said to be unresearched, so the rider sees where
  research would go — nothing special along the way, or the time in one
  town. A place shown may prove closed or guided only; where the time goes is
  settled by the proposal after research and at §6. A run asked how much of
  117 min to give, and to «how much more I should allocate?» answered «60 min
  still looks sensible», naming no place, its proposal 13 min later: «without
  your plan propositions there is little to choose from». A conflict a filled hour causes is reported when it happens,
  by `adjust-variant`'s day verdict and `off_ride_time_passes_the_day_limit`.
- **The fill** (owner, 2026-12-01): a deferred answer naming stops and their
  minutes ("many small stops, 5 min each") fills the room at §4.1, before
  research: as many ranked places as fit, in ranking order, more where the
  rider asks. Its stops are request lines quoting those words, no
  `spare_time_taken` entry. A deferral without such words is asked again with
  the plan. A run's plan v1 left 2 h 13 min unused and was rejected.
- **Priced by code**: a stop costs its minutes and its detour (D-86), so an
  agreed figure is day time. `fit-stops` prices the agent's draft — each
  stop's cost, the total against the figure agreed and the room, how many fit
  in order — and the rider hears those figures, never the agent's own sum.
- **The answer is a typed record**: the day's `spare_time_taken` (D-105's day entry), one entry per agreement — the minutes the rider
  agreed, their words, and the `mandatory_stops` lines placing them, which
  quote the entry itself rather than a `stated` key. A second agreement on a
  day is a second entry with its own lines, each checked against its own
  minutes; a line places one entry's minutes, never two. A run merged a 40-min
  meal and a later 30 min of short stops into one entry with both quotes in
  one `stated`, after one entry per day had refused the save (owner,
  2026-11-30). Each entry lists the
  day's labelled windows (D-83), the one the day ends in first, so the
  proposal names a place ("20 min in Świdnica") against the room. `save-plan`
  refuses a plan whose stops answering those lines, joined by `candidate_id`,
  hold fewer minutes than agreed, their detours counted (`spare_time_not_placed`), unless the entry
  carries the rider's release in their own words, as a released lock does
  (D-72). A recorded run turned "yes, 20 min" into four lines spread
  along the route that the rider saw only in the final stop table, and nothing
  read the agreement back.

**A worked example, D-39's.** A recorded run: start 09:00, a hard finish of
17:00 (`max_day_duration_h` 8), a buffer of 1.0 h, and the day free at 13:54.
The room is 3 h 06 min, three buffers: `ask`. The rider takes 90 minutes at the
end of the route. Nothing follows it but the overnight, so it is an after-ride
activity: its minutes are `off_ride_time_h`, outside the `riding_day_h` the
limit bounds and inside `total_time_h`, and `day_end_time` moves to 15:24. The
room is now 1 h 36 min, still at least a buffer. Had the rider taken three
hours, `day_end_time` would pass 17:00 while the riding day stayed inside the
limit — `off_ride_time_passes_the_day_limit`, a warning, at that call.

Reason: that run's day ended three hours inside its deadline, every check
passed, and nothing put the hours to the rider, who filled them in request v3;
another left an hour unscheduled at its route's densest stretch (km 63.0–64.7, 193
candidates). The buffer is a figure the plan already carries, so the threshold
fits no constant to a route.

Rejected: asking whether and how much, never where (until 2026-12-08: the
rider had nothing to choose between); a margin threshold of its own (a constant fitted to one route); the
agent filling the room by itself (*how much a day holds is the rider's*); the
hard limits alone (owner, 2026-11-22: a recorded run ended 106 and 78 minutes
before the rider's soft 17:00, and its `spare_time` was empty); a
`validate-plan` check (a lesson is not a check by default); a separate
question per day (a round covers every day, §4.1).

### D-75 — A day carries the sun's times, computed, not remembered

`propose-stages` and `adjust-variant` give each day `schedule.daylight`:
sunrise at the day's start point, sunset and the end of civil twilight at its
end point, on the day's date, in the zone of the request's stretch at each, with the method and
its limits stated. The arithmetic is NOAA's sunrise algorithm, within a few
minutes between the polar circles.

- **Unknown, never guessed**: no `time_zone`, no `start_date`, an unreadable
  track or a sun that does not cross the horizon gives `known: false` and the
  reason.
- **In the response**: each day row of both commands carries the record beside
  that day's issues (D-02c), and a request track that cannot be read is
  `request_track_unreadable`, a warning: a recorded run's proposal was `ok`
  with the reason in the stage document alone.
- **`finish_after_dusk`, an info**, where the riding day's `finish_time`,
  buffer included, is after civil dusk, carrying the finish, civil dusk and
  sunset.
- **Daylight is a hint, not a limit** (owner, 2026-11-22): a day need not end
  in daylight, and no check re-reads it. The agent gives it from those figures
  as a hint the rider may adjust the plan by — never from memory, never as a
  question or a choice of finish: "Your riding ends at 16:45 with the buffer,
  after dusk at 16:36 (sunset 15:59). An earlier start or lights, if you'd
  rather finish in daylight." What the rider says about daylight stays in their
  words, in the request's `notes`, and the agent weighs it; no finish time or
  other typed value is derived from it.
- **A stretch's `time_zone`** (`TripRequest.stretches`, D-101) is an IANA name,
  refused where the system knows no such zone. The agent assumes it from the
  route's country, labelled, unless the rider names it.

Reason: three recorded runs printed a sunset from
model knowledge ("about 15:50", "dark around 16:00"), the one kind of figure the
skill forbids, because nothing in a run held one. Sun times follow from a
position and a date, so they are code's (owner, 2026-11-16), and a weather
service is not needed for them. The hint: in two recorded runs the planner
raised the sun at §1 from memory and offered dusk as a finish, and the reply
became a worked-out `preferred_finish_time` the rider then disowned ("I said
soft 17:00 nothing about dusk").

Rejected: daylight as a typed limit (`finish_before_dusk`), which turns a
preference given in prose into a figure the rider never stated; a time zone
derived from the track by a dependency (timezonefinder),
which the owner declined for a request field; a fixed UTC offset, wrong across
a daylight-saving change; sun times from a weather service, which would vanish
whenever the service is absent.

### D-93 — A day's GPX is exported into the run, at the plan's boundaries

`export-days` writes only into the run's own `exports/`, as
`day-<n>-<NNN>.gpx` beside an `exports-<NNN>.json` recording the call, and
`--run` is required. Its boundaries come from the run's current plan version
unless `--boundaries-km` states them, which is for a track the run holds no
plan for; the response's `boundaries_from` says which it used. Each boundary
snaps to a recorded track point (D-07).

Reason: the days were decided in the plan, so retyping their boundaries is a
second statement of them that can disagree, and a day's GPX written outside
the run is a deliverable the run cannot show.

Rejected: an `--out-dir` (the run could not name what it delivered);
boundaries required on every call (the retyping this removes); a silent
override of the plan's boundaries by a stated list.

### D-103 — The split is the rider's, pinned by its overnight areas

*Built in part (2026-12-12): the pin — a locked line read as a day's end,
resolved to an overnight area by its town's name or kilometre, else a
position; held in every split and never moved; the days assessed in full only
once every night is pinned; checked by `validate-plan`; the skill's §4. Not
yet: a step whose result would move a pin put to the rider (§6 to §8),
restaging as a correction, a change after the pin reaching what its kind
reaches (§10), and a stated day count read by its firmness (§1). Built
(0.63.2): what a change reached, said by `propose-stages` — the request
compared with the one the previous proposal answered by the table below,
a stop's day read by D-107's scope, and each day compared with the
previous proposal's, a day changed outside the reach warned of. The pins
already keep the days the change does not reach.* Over more than one day:

- **The rider pins the split before any day is filled**, by its overnight
  areas, from the outline D-104 describes. Each night they pick is recorded
  as a locked day end in the request, in their words ("Day 1 ends in
  Ashford"), so every later proposal keeps it as a boundary and a correction
  that keeps an overnight area has nothing to do. A pin is released only in
  the rider's words (D-72).
- **Code computes the days between the pinned ends** and moves none: a day
  that breaks a hard limit between them is returned flagged, the conflict for
  the rider.
- **A step whose result would move a pinned end puts it to the rider**: a
  fill or a stop a day cannot hold, a visit asking for more than its break, a
  review that finds the trip badly spread (§7), a check failing on a day
  (§8). The ways out inside the day come first, and another split among them;
  a night the rider has just asked to keep is offered last, said as such.
- **Restaging is proposed, never applied.** A change of split §7 or §8 finds
  is the agent's proposal; the rider's yes enters as a correction (§10): the
  old pin released in their words, the new one locked, the days it moves
  recomputed, the others kept with their research. What a revision leaves to
  record is, per stop, the date and plan version its research was done for
  (D-109).
- **A change after the pin keeps the pins** and reaches what its kind reaches:
  one day's change, that day; a change of the trip's pace (speed, buffer),
  every day under the pins, told, with another split offered where a day
  breaks a limit or the days become clearly uneven; a change of the trip's
  frame (the day count, the track), the outline again.
- **A stated day count is the rider's**, as a lock is, firm as their words
  are: "over three days" fixed, "two or three days" narrowing the counts
  offered, "about three days" a preference. The planner offers another count
  only where no split of a fixed one meets the hard limits, as a conflict. A
  count picked at the outline is recorded as fixed.

On one day there is no split, and D-59's choice of variant stands.

Reason: owner, 2026-12-10: "rider will have to get options for overnight area
first to pin staging variant with specific day split, then update days scope.
Pushing over day limits either makes rider to approve staging variants change
or suggest alternative solution." Recording the pin as a locked line uses the
mechanism a locked day end needs anyway, rather than a second record of the
same decision. A day count describes the trip, not a day: a planner changing
it remakes the trip, where a preferred distance may be missed with a reason.

Rejected: the agent choosing the split (D-59's form, procedure §4 before this
entry) — the day ends are what a rider of several days decides on; the agent
restaging within a bound of one round from §7 and one from §8, with a round
recorded per day — the day ends changed without the rider, and no record
held a round; a re-split on a change of pace — the rider "may want to keep
pinned variant" (owner, 2026-12-11); a day count as a limit.

### D-104 — The outline is built from the overnight areas

Over more than one day, §4 first shows an outline built
from the overnight areas the discovery pass found, not a distance split with
an area looked up at each day's end:

- **A starting split**, from the limits and the effort model (D-57), and per
  night the nearest other area before it and the nearest after, each between
  the neighbouring nights, with both days' loads and the hard limits they
  break; a side with none says so.
- **Each area's facts, from code**: where it lies against the even or
  limit-based split; both days' loads with it (distance, climbing, riding time
  against each day's own start) and the limits they break; the places to stay
  mapped in it; the food places and shops for the evening and the next
  morning, and the things to see, mapped in it; its detour, half in each of
  its two days' distance and riding time.
- **Code weighs no preference.** The agent says each area in the rider's terms
  and recommends one against the preferences the request states; whether an
  even load is worth more than a larger place to stay is the rider's.
- **Refined as stops are**: the rider moves a day end to another area, and
  code computes that split, the following days' loads and areas with it; up
  to three splits recomputed side by side where the rider weighs them, each
  night they name held, the others the starting rule's. A night is named by
  its area or by the rider's place, resolved as a pin is (D-103): the area
  holding the place, else the nearest either side, said so (0.63.5). Splits
  for other day counts are not enumerated.
- **A day count the request does not fix** is the outline's first question: a
  line per permitted count with its starting split and its other areas, the
  agent showing the recommended count's only; a count a stated assumption
  rules out not shown.
- **Counts, not findings.** Places to stay mapped in an area never establish a
  bed (R-04); things to see near it are a density, unresearched.

Reason: owner, 2026-12-11: overnight options "at x km, y km, z km", one
closest to the split with few places, one with more and an evening but a
detour and a short second day, one average with a single shop but the best
load — "another decision funnel discussed with user considering preferences -
even load vs bigger settlement overnight". A rider picks a place to sleep,
not a kilometre; and "as with stop placement there is starting point which
rider refines with planner".
Measured on `example/multi-day-short.gpx` (137.6 km, 0.57.0, 2026-12-11):
every variant assessed in full is 27 to 36 KB of the proposal (208 KB for
3 days stated, 325 KB with no count), while the overnight areas the outline
needs are a few hundred bytes; of its 15 areas one is a cluster and most
nights have one other area or none — so a night with none is said so, and
up to two others are offered.

Rejected: several generic splits, one per strategy and day count, each
assessed in full ("propose stages needs capability to calculate more specific
variants instead of multiple generic propositions"); a per-boundary menu over
three or more days, whose combinations grow with every day; a score weighing
load against the area's size.
