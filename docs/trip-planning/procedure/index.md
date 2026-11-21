# Trip-planning operating procedure

Version: 1.9v
Status: 1.2v revised §§1-4; 1.3v states the §4 / §6 division as built
(D-57 to D-61). §9 condensed 2026-11-14 to cite
the report template, its obligations unchanged. 1.4v adds §6's reading of
what a stop is for against what is near it, and the agent's move of a break
(D-65). 1.5v adds §4.1, one exchange with the rider before research: what
research spends on (D-67, experimental), a rider's stop whose place does not
serve its purpose, and a day's room before its deadline (D-68); and §9 says
what the buffer means only where it bears on a deadline. 1.6v has §4.1 ask
for the minutes with a yes to spare time. 1.7v makes research a funnel
per topic: §4.1's research question is its fourth step, shown from what the
first steps left, no longer experimental, and taking additions and declines as well
as subtractions (D-67, D-82); §5 is its selection (D-77–D-79), and a result
contradicting the rider's interests goes to the rider before §6. 1.8v puts
the placement of a day's agreed spare minutes into that same message, so
placing them costs no separate exchange. 1.9v has §4.1 put a day
below the effort floor to the rider (D-85), and
places a break inside its window by the detour it takes, counted in the day
(D-86, in place of D-31's reach budget); every day lists its backups between
stops, and the services are researched only where the day turns on one — its
meal and each stretch with a single backup — with §4.1's services question
asked only where a day's readings name a gap (D-88, in place of D-82); a meal
whose window holds no food is a reading too, and a change that leaves a
stretch's only shop to no stop, or a settle a new selection no longer carries,
is said (D-89). Where the specification (docs/specification/index.md and the
decisions it lists) or docs/development/index.md disagree with this document, this document is the newer
statement and they are the ones to change.

This document describes the intended behavior of the agent executing trip
planning. It is separate from AGENTS.md, which governs development.

## Purpose

Turn a GPX track and explicit user requirements into a proposed cycling
itinerary with inspectable calculations, sources, assumptions, and revisions.
Cooperate with user to refine proposition to match expecations.

## V1 boundaries

- Use one GPX track as the route backbone and preserve travel order.
- Suggest overnight areas, not accommodation offers or budgets.
- Do not make bookings, payments, or contact service providers.
- Do not claim comprehensive verification of route access or rideability.
- Rest days, preference memory, weather, report refresh, multiple tracks,
  transport planning, cross-time-zone routes, and group planning belong to
  later iterations.

## How to read a step

Each step below states what it takes, what it gives, who owns which
decision, and what must be true for it to be finished. Those six lines are the
contract; the prose around them explains why it is drawn that way.

- **Takes** and **Gives** describe information, not formats. What a tool
  literally accepts and returns is in its own interface; what is persisted is
  in the models. Naming them twice would let the copies drift.
- **Code owns** is calculation, retrieval, and checking. A figure on this line
  is never produced by model arithmetic, and code that cannot produce it
  reports it as unknown rather than supplying a value.
- **Agent owns** is judgement: choosing, interpreting, asking, explaining. A
  decision on this line is recorded with its reason, in the plan where a check
  can see it — not only in the working notes. Judgement the agent cannot
  responsibly make is recorded as an open question, not resolved quietly.
- **Not settled here** names what this step must leave alone and where it
  belongs instead. Nothing on that line may be settled in passing: a step that
  resolves another step's decision hides it from the check that was meant to
  see it.
- A step decides only what its own inputs decide. Two consequences, applied
  throughout: where stated constraints and measured data contradict each other,
  it is a check and not a judgement; and where a judgement needs a draft plan
  to be about anything, it belongs to the step that has the draft, not to the
  step where the subject first came up. What is left for the agent is genuine
  ambiguity, which has to be stated in words rather than resolved by a figure.
- **Done when** is the step's acceptance criterion: what a reader can check
  once the step is over, stated so that it holds whatever tools ran it. It is
  not a restatement of **Gives** — *Gives* says what information the step
  produces, *Done when* says what must be true of it, including the negative
  conditions that no output can show on its own. A harness may project these
  onto its own artifacts and must add no obligation of its own.
- The user owns the constraints. No step relaxes a hard limit or a locked
  decision; a step that cannot proceed without changing one exposes the
  conflict and asks.

A run wraps all ten steps. See *Working notes* for when it is created, what is
recorded as it proceeds, and when it closes.

## Reading user input

User words arrive at three points: in the request (§1), as answers to questions
asked while planning (§1, §3.1, §4.1, §8), and as corrections after a plan exists
(§10). None of them is parsed in isolation. The agent reads each one against
what is already known about this trip — the route, what has been placed, what
has been decided, which day is in question — because the same phrase means
different things in different contexts: "the castle" is one object once the
route is known, "keep that overnight area" refers to a specific day's
suggestion, "earlier" means a start time for one day and not for the trip.

So the interpretation is the agent's work, and two things follow. The reading
is stated back in terms the user can correct — which stop, which day, which
boundary it changes — rather than applied silently. And the words are kept as
given alongside the reading, so a misreading can be traced to the
interpretation rather than disappearing into it.

Input that arrives after §1 does one of three things, and they are not
interchangeable:

- It **completes** the request. Where the old mill bridge is, which of two
  places of the same name was meant. The user wanted this all along; it merely
  could not be established. The request record is extended with it, and the
  addition is marked as user-provided; the version it first appears in is the
  mark of having arrived later.
- It **confirms** a labelled assumption. The item stops being an assumption and
  becomes user-provided, which is a change of provenance, not of plan: a report
  must no longer present it as something the agent supposed.
- It **changes** what the user wants: a different limit, a new mandatory stop,
  another start time. This is a correction (§10). It creates a new plan version
  against an amended request, and the previous version is retained (R-06).

Only the third creates a version. The first two leave the plan's decisions
standing and make the record of them more complete.

A stop line made from an answer has one form, so that the line shows which
words are the rider's. An answer that completes a line is appended to it after
a semicolon, in the rider's words: "lunch in Bielawa; at the market square".
A proposal the rider accepts is the proposal followed by their reply:
"Przełęcz Wilcza 5 min (accepted: «ok for all smaller stops»)". The line stays
text, and the words kept as given hold both the question asked and the reply.

None of the three overwrites what it revises. A refined request keeps its
earlier version, and so does every tool output a plan or a report was built
from; which of those outputs a given version used is recorded rather than
inferred from what happens to be on disk. See *Working notes*.

Whichever it is, a constraint the plan has to respect reaches the request
record, not only the conversation. The deterministic checks read the request
the plan was built from; a hard limit or a locked decision that exists only in
the chat is honoured by the agent and verified by nobody. It reaches it as
another version of the record (D-42); where a constraint applies along the
route is still open — see docs/specification/index.md §6.

## Procedure

Each step is in the file of its topic, the same topics as
docs/specification/. Read the file of the step at hand.

| Step | File |
|---|---|
| §1 Establish the request | [request.md](request.md) |
| §2 Inspect the route | [route.md](route.md) |
| §3 Discover places along the route | [places.md](places.md) |
| §3.1 Resolve what the rider named | [stops.md](stops.md) |
| §4 Propose stages | [stages.md](stages.md) |
| §4.1 Ask the rider before research | [research.md](research.md) |
| §5 Research selected stops and services | [research.md](research.md) |
| §6 Assemble the schedule | [stops.md](stops.md) |
| §7 Review the trip as a whole | [validation.md](validation.md) |
| §8 Validate | [validation.md](validation.md) |
| §9 Save and report | [validation.md](validation.md) |
| §10 Handle corrections | [request.md](request.md) |

## Working notes

Create a run before planning and pass it to every tool call, so the inputs,
calculations, and their outcomes are recorded as the run proceeds.

Nothing a tool wrote is overwritten or serialised away. Every call's output is
its own artifact in the run, including a step run a second time with different
parameters, and the run records which artifacts a given plan version and a
given report were built from. Two consequences, and they are the point of the
rule: a step that reads one of several passes says which one it read, rather
than resolving to whatever is on disk; and a plan or a report can be opened
afterwards and traced to the exact inputs behind it. A report carries the
identity of the plan version it reports on.

Record working notes as you go: why a candidate was rejected, which option was
chosen over which, what remains unresolved. Notes explain the planning; they do
not hold it. Anything the plan depends on belongs in the plan, the request, or a
worker result, where the deterministic checks can see it.

Record an observation about *how planning should work* as a lesson. It applies
to this run only until a person promotes it into docs/trip-planning/lessons.md.

A run's evidence is its own. Another run's plans, notes, reports or worker
results are not inputs here, however close its track: nothing in the record
could say that the borrowing happened, so a plan resting on them would
misstate where its evidence came from (D-06d). What crosses between runs is
docs/trip-planning/lessons.md, because a person put it there. Reusing a
previous run's research is a thing this version does not do rather than a
thing it does quietly.

Close the run when the rider has accepted the plan, or when planning is
abandoned, stating which. A correction is applied inside the run (§10): a
closed run takes no further writes, and a new run cannot read its plan, so a
correction after the close would keep no accepted decision (D-47).

## Source records

What a source record holds and how its fields are used is
docs/trip-planning/source-records.md, the contract the coordinator and every
research worker share.

## Required notice

Include this notice prominently in every generated trip report and retain
it in exported reports:

> GPX to Trip is an experimental project. Generated plans may contain
> errors, omissions, outdated information, and inaccurate estimates.
> All plan details must be independently verified before use, particularly
> route access and rideability, opening hours, resupply, overnight
> arrangements, and timing. Source citations and automated validation do
> not guarantee correctness, availability, or safety. A generated plan is
> a planning aid, not a confirmed itinerary.

## Completion

Finish with either:

- A proposed plan and explicit verification tasks.
- A recommendation at area granularity, offered as a starting point to refine
  with the rider.
- A partial result with clearly identified gaps.
- A specific question needed to continue.

The second is a result, not a shortfall. A plan does not have to name a place
to be useful, and an area-level proposition the rider sharpens is often the
better opening — what it must never do is read as a specific plan with the
specifics left out.

Do not describe a generated plan as a confirmed or independently verified
itinerary.
