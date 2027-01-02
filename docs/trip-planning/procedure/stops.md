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
  one. Looking up a named place the pass lacks.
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
- **Neither.** "Point out anything worth a look close to the route, as a
  reminder rather than a stop" is a planning preference. It stays in the request
  as a hint the planner reasons with, and nothing matches it — no tool is the
  better for trying.

A reading's minutes are the line's own figure; a line taking a figure a source
gave, after the rider's yes, names that source. With no figure a meal takes
the day's meal length — a meal rhythm's minutes, else its share of the day's
food — and any other line, a snack included, takes the length of a rule's
stop it holds or counts as zero until the rider gives one, which §4.1 asks
(D-85, D-90). A stop the rider
lengthens to be the meal is a meal line, so the meal stays there when the day
is re-planned (D-85); a snack stop is not the meal, and holds a break. A meal
length the rider gives with no place stays in their words until §4.1 makes
it a line (D-90).

Where the rider's line, or what they agreed, names places to see during a stop,
the reading lists them (D-83b): each by its reference in the discovery pass, or by
none where the map does not hold it, and by what the rider calls it, in the
language they write in. A stop that is itself a place keeps the rider's word for
it beside the map's name in the same way; a shop or a restaurant, whose name needs
no translating, has the one name. The places share the stop's time: none has
minutes of its own, and a visit research finds longer than the stop is said to the
rider, never added. Where the rider wants time for sights in a town and names
none, the town's group of sights is offered with the day, its first places named
and none marked as the pick; none picked is an answer, and the report then tells
the first ones as the map's (D-83b).

A named place the pass lacks is looked up before the rider is asked about it
(D-123), once the whole pass is in: a search by kind misses a place of another
kind or a little farther off. Only the place's name is sent, never the rider's
sentence, and never what is private: a home, a person, an address (D-19). One
place of the whole name joins the run's places and is matched as any other;
where several could be meant, the rider says which. One known only by an article
is a place too, and research checks what the map calls it.

A name nothing matches stays unresolved: ask the rider where it is, or carry it
as an unresolved constraint and report it. Never estimate a position for a place
no source located — a guessed kilometre becomes a stage boundary.

An answer the rider gives here completes the request rather than correcting it
(*Reading user input*): it creates no plan version, and it reaches a record
rather than stopping in the conversation. Which candidate they meant is
recorded in the stop candidates, the record §4 and the checks read (D-55);
what they add about the place — where it is, which side of town — is their
words appended to the line, a new version of the request.

## 6. Assemble the schedule

- **Takes:** the chosen variant with the stops §4 placed in it, its days'
  start times, loads and clock times as §4 computed them, the researched stops
  worth making, and everything still unresolved from §1, §3.1 and §5.
- **Gives:** for each riding day — start time, distance and ascent, estimated
  riding time, the stops and their durations, buffer, and an estimated finish
  time; the trip's totals; the labelled assumptions behind them; and
  every unresolved item attached to the day it affects, with a verification
  task against it and the day marked provisional; and per day the agent's
  judgement, written before the save: the overnight area named for the rider,
  on every day but the last, why the day ends where it does, its assumptions
  and uncertainties, and whether it is provisional (D-30).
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
- **Agent owns:** which day a *researched* stop near a day's end belongs to —
  inside the overnight area the day ends in, it is that day's evening, after
  the ride, unless the rider puts it in the next morning (D-109) — and the
  researched stops of a day within the break planned there — a visit asking for more is put to the rider (D-60);
  which of the variant's stops to keep, decline, or settle to another place
  within the break's reach of its mark, with the reason recorded — a place
  further off is the rider's line with its minutes, after their yes (D-60); how
  to word an assumption so a reader can judge it.
- **Not settled here:** nothing unknown becomes a number in this step, and no
  unresolved constraint is resolved by the schedule needing it. A day's
  boundaries, how much time it holds and its buffer are not changed here: those are §4's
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
minutes; or the agent moves a break to a better stretch near its mark, with the
reason recorded (D-65) — no rule moves one (D-86). Each stop says whose its
length is (D-90): quote a share of the effort budget as a share, never as
advice. A move or a settle that leaves a stretch's only shop or food place to
no stop goes to the rider before the plan is saved; so does a settle of an
earlier selection the plan no longer carries, re-applied against the current
selection or said to have been dropped (D-89). So does a decided stop whose
ride out and back is longer than the stop itself: their yes keeps it, with
the time counted (D-86). A visit asking for more than its
break is a question for the rider: approved, it is a request line with its
minutes, and §4 proposes again. A different pace or a stated stop pattern is
the rider's too, the same way.

Every stop, rule-placed or decided, is placed by one step against its position,
its detour and its worth (D-40, D-86, D-87); a decided one keeps the place the
decision named, with its figures reported. What a stop is for is read against
what is near it and reported rather than applied (D-65): a rider's stop whose
place does not serve its purpose — a lake for a lunch — is a question for the
rider at §4.1, before research is spent.

A rider's stop is on the day and in the part of it their words or the
conversation give: after the ride or before it, counted as time off the bike
at that day's end or start, with no detour, outside its riding limit and
inside the rider's day (D-39, D-86, D-107). The plan reads the part and, off
the ride, the day — "day 1 after the ride", "before we ride on" on the
morning after a night — and the tool places the stop there whatever its
kilometre; a stop with no part read is on the ride, its day the one whose
riding passes its kilometre. A stop tied to climbs ("after bigger climbs")
takes the climbs from the day's listing (D-110), and the plan says which
of them the rider's words were read as: a rest after a climb is named by that
climb wherever the stop is shown, never as a break at a kilometre. A place
found in the overnight area a day ends in, no rider's stop, is that day's
evening by the area. Ask only where the choice matters: hours that suit the morning, an evening that runs past
dusk. The area's own services — the evening's food, anything for the night —
are researched where the rider asks for them, and otherwise told as the
area's mapped counts; the next morning's shop is the first stretch of the
next day, and its backups are that day's (D-88).

A derived break is a position along the track, not a place. Say so where it
appears, and never conflate the two. A break that found nothing in reach stays
a position carrying what was searched for there (D-25), and a correct answer:
it never says nothing is known where the pass found something, because a rider
can act on "the nearest water is 3.2 km on" and can only be warned off by
"nothing has been looked up here".

Mapped opening hours that say a place is shut on arrival are a lead the plan
contradicts, never a verified closure (D-40, L-08): settle it by verifying the
hours, by taking another stop, or by keeping it and recording the
disagreement. A research finding counts in a candidate's weight whether it was
favourable or not (D-87), so where a finding rules a place out, declining that
stop is this step's judgement and the reason belongs in the note.

A researched stop whose full visit the day cannot afford is not thereby
dropped. Consider the reduced form first — seeing a place from the outside,
passing it rather than entering, a shorter route around a site than the one its
operator sells — and where that is what the day can carry, plan it and say that
is what it is. A day that silently omits the best thing on the route is worse
than one that stops briefly, and the choice between them is the rider's: it
is put to them as a question naming both forms, the reduced visit and the
full one, each with what it costs, and their answer is a line of the
request.

Two obligations come with the reduced form, and they are what keep it honest.
Its duration is the figure a source gave for a visit of that form, or the
rider's own; where no source priced it, the duration is a question for the
rider rather than a number in the plan — a figure between two sourced figures
is an invention, and the sources establishing what the place is do not
establish what a shorter visit costs. And what the reduced form does not
establish is stated: whether anything can be seen from outside, whether a site
can be entered without a ticket, whether the stop is worth making at all.
Nothing in a discovery pass or a research brief answers those by default, and a
plan that implies otherwise has invented the part the rider most needs.

Where §3 found candidates packed close together, time in the area is a better
stop than a visit to one of them. A historic town centre with scores of mapped
objects inside a kilometre presents an area worth an hour, not a choice of
which one to commit to. Allow the time against the area, name what is in it,
and leave which of them the rider walks into to the rider — the overnight rule
(R-04) applied to sightseeing. It is the more robust plan: an hour in a dense
area does not depend on any one place being open, and density is the claim
crowd-sourced data supports best (L-08).

It is suggested at §4.1, beside the single sights, and enters the plan only when
the rider takes it. The ride out to the area is part of its cost, as it is for a
single place.

Three things keep it from becoming a way of saying nothing. The density is
measured and reported, not asserted (D-25): how many named sights, within what stretch,
from which pass. The duration is the rider's (D-83b), and the sources establish
that much is there, not what wandering it costs. And the allowance never
displaces research the day could have used: where a single place in the area
*was* established and the day can afford it, the plan says both, so a rider is
choosing between an hour's wandering and a known visit. An area allowance that
papers over a research gap is a worse failure than an empty day, because it
reads as a plan.

Nothing unresolved is dropped here. A mandatory stop or locked decision §3.1
could not resolve, a place category §3 could not retrieve, research §5 could
not complete — each one stays attached
to the day it affects and is recorded as an open question of the plan, with a
verification task where a person can settle it. A day that rests on one is
marked provisional and names the item that makes it so (D-15); a caveat that
does not block the day is not a blocker.

An unknown is told apart by who can settle it (D-04a): a preference or a
decision the rider holds — a hot meal or not, whether a train time is firm — is
**asked**, for nothing; a fact about the world — whether the fortress sells a
non-guided ticket on the ride date — is **retrieved** (§5) or carried as a
verification task. A decision is never recorded as an uncertainty, and where
the rider cannot be reached it is still a question put to them. Put the
question before the expensive pass wherever the answer would change what is
worth retrieving.

Assembling the schedule never resolves one of these by choosing a value for
it. An unplaced stop does not acquire a kilometre because the day needs a
boundary, and a visit nobody timed does not acquire minutes because the budget
needs a number. If the schedule cannot be built without the missing value, that
is a gap to report, not one to fill.
