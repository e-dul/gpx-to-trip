# Procedure — Stops and the schedule

A topic of the trip-planning procedure; [index.md](index.md) holds what every step
needs and the table of steps.

## 3.1 Resolve what the rider named

- **Takes:** the request's own words (§1), the route inspection (§2), and the
  discovery pass the agent chose (§3).
- **Gives:** a file of stop candidates — each one carrying either a matched
  place or a position along the route, the words it came from, and what it is
  for — and a named unresolved constraint for every word that could not be
  resolved. A preference that names neither a place nor a kilometre stays in the
  request.
- **Code owns:** the matching, and reporting a failure to match as its own
  outcome: which candidates were considered, how far each was from the position
  implied, and why none was taken. A match either holds by the rule
  D-55 states or it does not; code never settles a doubtful
  one.
- **Agent owns:** reading each constraint the rider stated into what it names —
  a place, a position along the route, a kind of place, and what the stop is
  for — with the rider's words kept beside the reading, and never a position
  the words did not give; reviewing what the tool matched, and resolving what
  it could not — by reading the request against the route, or by asking the
  rider, offering the candidates as options where several are plausible. Deciding that
  a constraint is too uncertain to resolve, and recording it unresolved, is this
  step's judgement.
- **Not settled here:** nothing is planned, nothing is scheduled, no candidate
  is assigned to a day, and no position is estimated for a place no source
  located.
- **Done when:** every mandatory stop, and every locked decision that names a
  place or a position, is either a stop candidate carrying a place or a
  position, or recorded as unresolved by name;
  none has an estimated position; and nothing resolved here still needs
  interpreting before §4 can plan around it. Where the rider answered a question
  in this step, the answer is in the record the checks read and not only in the
  conversation.

This step deciphers; it does not plan. "I want a snack break in XYZ" asks one
question — what is XYZ, and is one candidate clearly it — and §4 is where the
answer meets a day.

Three outcomes, and they are not interchangeable:

- **A named place the pass found.** The candidate carries that place and its
  position, and §4 can plan around it.
- **A position with no name.** "After 30 km, stop for fifteen minutes" is a stop
  candidate near a kilometre; which place answers it, if any, is settled later.

A reading's minutes are the line's own figure; a line taking a figure a source
gave, after the rider's yes, names that source, and a
line with no figure is ridden past at zero (D-90).
- **Neither.** "Point out anything worth a look close to the route, as a
  reminder rather than a stop" is a planning preference. It stays in the request
  as a hint the planner reasons with, and nothing matches it — no tool is the
  better for trying.

A name nothing matches stays unresolved: ask the rider where it is, or carry it
as an unresolved constraint and report it. Never estimate a position for a place
no source located — a guessed kilometre becomes a stage boundary.

An answer the rider gives here completes the request rather than correcting it
(*Reading user input*): it creates no plan version, and it reaches the request
record rather than stopping in the conversation.

What counts as a match needing no judgement is one rule, stated in
D-55 rather than here, so that the tool and this step cannot
drift apart.

## 6. Assemble the schedule

- **Takes:** the chosen variant with the stops §4 placed in it, its days'
  start times, loads and clock times as §4 computed them, the researched stops
  worth making, and everything still unresolved from §1, §3.1 and §5.
- **Gives:** for each riding day — start time, distance and ascent, estimated
  riding time, the stops and their durations, buffer, and an estimated finish
  time or range; the trip's totals; the labelled assumptions behind them; and
  every unresolved item attached to the day it affects, with a verification
  task against it and the day marked provisional.
- **Code owns:** all of the arithmetic — durations, totals, finish times — and
  the assumptions each estimate rests on, recomputed over the chosen variant
  whenever a stop is adjusted (D-60). Also the baseline rest and meal budget,
  derived from the day's riding and climbing and placed along the track (A-12,
  D-14), so a day never carries an unstated zero for the time a rider spends
  off the bike. A stop the budget does not
  derive is named beside it rather than folded into it (D-38), and one with no
  riding on one side of it is counted as time off the bike at one end of the
  day, outside the limit on the day the rider rides and inside the time the
  rider spends (D-39).
- **Agent owns:** which *researched* stops belong to which day, within the
  break planned there — a visit asking for more is put to the rider (D-60);
  which of the variant's stops to keep, decline, or settle to another place,
  with the reason recorded; the buffer this trip warrants, one figure for the
  whole trip, set when the variants are proposed (§4) and recorded once in
  the trip's pacing (D-94); how to word an assumption so a reader can judge it.
- **Not settled here:** nothing unknown becomes a number in this step, and no
  unresolved constraint is resolved by the schedule needing it. A day's
  boundaries and how much time it holds are not changed here: those are §4's
  and the rider's (D-60).
- **Done when:** every break is either a place in reach of its position or a
  position carrying what was searched for there and not found — and none
  says nothing is known where the discovery pass found something. No match
  changed a stop's duration. Every stop in the day was placed against the
  same three criteria, including the ones this step decided on rather than
  derived. Every unresolved item is attached to the day it affects with a
  verification task against it, and a day resting on one is marked
  provisional and names the item that makes it so. Nothing unknown became a
  number.

This step is where everything earlier converges, so it carries forward more
than the days: the trip totals, the labelled assumptions from §1, and whatever
is still unresolved.

The variant arrives with its stops already placed (§4), so what happens here is
adjustment, and it changes where a day's time is spent, never how much (D-60).
A place is declined and the break placed again without it; a break is settled
to another place — one of an area's options, a researched visit — at its own
minutes; or the agent moves a break to a better stretch near its mark, within
the reach the area stretch uses, at its own minutes and with the reason
recorded (D-65) — no rule moves one (D-86). Each stop says whose its length
is (D-90): quote a share of the effort budget as a share, never as advice. A
move or a settle that leaves a stretch's only shop or food place to no stop
goes to the rider before the plan is saved; so does a settle of an earlier
selection the plan no longer carries, re-applied against the current
selection or said to have been dropped (D-89). A visit asking for more than its break is a question for the rider:
approved, it is a request line with its minutes, and §4 proposes again. A
different pace or a stated stop pattern is the rider's too, the same way.
Wherever a stop is placed, it is placed against the same three criteria — the
position, what reaching the place costs, and what the candidate is worth — by
one step, in §4 and here alike (D-40); the rules below state them once for
both.

What a stop is for is read against what is near it, and reported rather than
applied (D-65). A rule-placed break carries the best stretch for its kind
within reach of its mark beside the place it took, so a mark that fell where
nothing serves the break is visible as a choice. A stop the rider named carries,
where the place they named does not serve its purpose — a lake for a lunch —
the places nearby that do, which is a question for the rider at §4, before
research is spent: the rider chose where, and the answer fills in what is
there.

Calculate durations and finish times using code rather than model arithmetic.

A derived break is a position along the track, not a place. Say so where it
appears, and never conflate the two.

Once §3 has run, each break is resolved against what it found: a break with a
candidate in reach of its position becomes that candidate, and one with nothing
in reach stays a position and records what was searched for there (D-25). The
distinction between the two outcomes is the whole of this rule. A break that
stays a position is a correct answer — a stretch can genuinely have nothing
within reach, and a rule demanding every break be a real place would be
satisfied two bad ways: by moving the break until it reached one, which
distorts a schedule the riding time determined, or by naming a place nothing
established.

What a break may take is the places inside its window — a quarter hour of
riding either side of its mark — and the category radius discovery searched
(D-86). Along the window a candidate costs nothing: the rider covers that
ground either way. Off the route it costs its detour, ridden out and back, in
minutes the day holds beside the stop's own. The candidates are ordered by what
they are worth (D-87), then by the smaller detour, and a break takes the first
whose detour fits inside its minutes; a better one past that is offered as an
alternative, never placed silently. The window bounds where a place is found,
never how far the break travels: the position came from the day's riding time,
so a break that travelled until it found something would report a schedule
nothing decided. The stop records what decided it, so a choice between two
candidates is reconstructible rather than an outcome the agent has to be
trusted on.

What an unresolved break may no longer say is that nothing is known there. That
was true before §3 ran and is false after it. It carries instead which
categories were searched and within what radius, which were not searched at
all, and what the nearest candidate of each was and how far along the route it
fell — because a rider can act on "the nearest water is 3.2 km on" and can only
be warned off by "nothing has been looked up here". A break reading the latter
while the pass found a café four hundred metres along the road is the failure
this rule exists to prevent.

Resolution does not change a break's duration. The stop budget is set by the
day's riding and climbing (A-12); matching establishes what a stop *is*, not
how long it lasts, and a match that lengthened it would inflate the day every
time it succeeded.

The hours the run already holds are read at the hour the day arrives, and that
is the third thing a candidate is weighed on. A candidate whose own mapped
`opening_hours` say it is shut then orders behind an open one inside the same
budget and loses no reach by it. An absent value, one in syntax the reader does
not implement, and a stop whose arrival the day does not derive are all
**unknown** -- the normal case, never a closure, and never to be read as open
either. Where the value does say shut, the plan is contradicting data the run
holds and has to say so: it is a lead to settle, by verifying the hours, by
taking another stop, or by keeping it and recording the disagreement (L-08,
D-11). It is not a verified closure, and a stop whose mapped hours allow the
arrival is no more verified than one whose hours are unknown.

Every stop of the day is placed in that one step, against the same three
criteria: the position, what reaching the place costs, and what the candidate
is worth (D-40). A stop this step *decides* on rather than derives — a
researched visit, something the rider asked for — goes through it too, keeping
the place the decision named while the cost and the weight are reported about
it. The decision is not re-ranked: a worker can establish what no tag says. But
it is no longer the one stop in the day carrying no figures, and the comparison
is not the agent's to do by hand.

What §5 established orders the candidates in reach of a break and makes none of
them reachable (D-87). A candidate a worker settled something about, citing a
source, is worth one more weight component, so of two places a break could take
the researched one answers it. The component says research happened and not
that research was favourable — a finding that a place is unsuitable weighs the
same as one that it is open, because no tool can tell them apart — so where a
finding rules a place out, declining that stop is this step's judgement and the
reason belongs in the note.

A researched stop whose full visit the day cannot afford is not thereby
dropped. Consider the reduced form first — seeing a place from the outside,
passing it rather than entering, a shorter route around a site than the one its
operator sells — and where that is what the day can carry, plan it and say that
is what it is. A day that silently omits the best thing on the route is worse
than one that stops briefly, and the choice between them is the rider's: both
the reduced visit and the full one are reported, each with what it costs, so a
correction (§10) can swap them.

Two obligations come with the reduced form, and they are what keep it honest.
Its duration is the figure a source gave for a visit of that form, or the
rider's own. A figure between two sourced figures, or short of one, is not an
estimate but an invention: where no source priced the reduced form, the
duration is a question for the rider rather than a number in the plan. The
place itself being source-reported does not settle it — the sources establish
what the place is and the terms of the visit being declined, which is not the
same as establishing what a shorter visit costs. And what the reduced
form does not establish is stated: whether anything can be seen from outside,
whether a site can be entered without a ticket, whether the stop is worth
making at all. Nothing in a discovery pass or a research brief answers those by
default, and a plan that implies otherwise has invented the part the rider
most needs.

Where §3 found candidates packed close together, time in the area is a better
stop than a visit to one of them. A historic town centre with scores of mapped
objects inside a kilometre does not present the day with a choice of which one
to commit to; it presents an area worth an hour. Allow the time against the
area, name what is in it, and leave which of them the rider actually walks into
to the rider. This is the overnight rule (R-04) applied to sightseeing: an area
is the honest unit when no single thing in it has been established, and
pretending otherwise narrows the rider's day to the one place that happened to
get researched.

It is also the more robust plan, which is the real argument for it. A stop at a
named place fails outright if that place is shut on the day; an hour in a dense
area does not depend on any one of them being open. And density is the claim
crowd-sourced place data supports best — far better than it supports an opening
time (L-08) — so the allowance rests on the strongest evidence available rather
than the weakest.

Three things keep it from becoming a way of saying nothing. The density is
measured and reported, not asserted: how many candidates, within what stretch,
from which pass. The duration is the agent's estimate and is labelled as one
(§9) — the sources establish that much is there, not what wandering it costs.
And the allowance never displaces research the day could have used: where a
single place in the area *was* established and the day can afford it, the plan
says both, so a rider is choosing between an hour's wandering and a known
visit rather than being handed the vaguer of the two. An area allowance that
papers over a research gap is a worse failure than an empty day, because it
reads as a plan.

Nothing unresolved is dropped here. A mandatory stop or locked decision §3.1
could not resolve, a place category §3 could not retrieve, a stretch whose
elevation is unknown, research §5 could not complete — each one stays attached
to the day it affects and is recorded as an open question of the plan, with a
verification task where a person can settle it. A day that rests on one is
marked provisional, and says which unresolved item makes it so.

**Three kinds of unknown, and only one of them is an uncertainty.** They are
told apart by who can settle them, not by how important they are:

- A **preference** the rider holds and has not stated — a hot meal or not,
  the reduced visit or the full one, whether a tower is worth climbing. The
  rider removes it in a sentence, for nothing.
- A **decision** that is the rider's to make — is 17:00 firm, is this the day
  to go longer. Also theirs, also free.
- A **fact about the world** — whether the fortress sells a non-guided ticket
  on the ride date. The rider does not know this either, and settling it costs
  a retrieval or a phone call.

So a preference and a decision are **asked**; a fact about the world is
**retrieved** (§5) or carried as a verification task a person can settle. A
decision is never recorded as an uncertainty: filing one makes the plan look
blocked on the world when it is waiting on a question nobody put, and it spends
the rider's attention on reading a caveat instead of answering a sentence. Where
the rider cannot be reached, the decision is still a question put to them and
says so — not an unknown about the route.

Put the question before the expensive pass wherever the answer would change
what is worth retrieving: a decision taken after the budget is spent costs the
run the retrievals it would have redirected.

Provisional is `provisional` on the day, and the item behind it goes in that
day's `uncertainties` (D-15). Both halves are required: the mark says the day's
figures are not to be acted on as planned, and the item says what would settle
it. The deterministic checks warn where a day carries the mark and names
nothing. A
caveat that does not block the day — a preference exceeded for a stated reason
— is not a blocker and does not make the day provisional.

Assembling the schedule never resolves one of these by choosing a value for
it. An unplaced stop does not acquire a kilometre because the day needs a
boundary, and unknown elevation does not become zero ascent because the budget
needs a number. If the schedule cannot be built without the missing value, that
is a gap to report, not one to fill.
