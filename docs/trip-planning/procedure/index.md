# Trip-planning operating procedure

Version: 1.11v. Its history is in git.

This document describes the intended behavior of the agent executing trip
planning. It is separate from AGENTS.md, which governs development.

## Purpose

Turn a GPX track and explicit user requirements into a proposed cycling
itinerary with inspectable calculations, sources, assumptions, and revisions.
Cooperate with the rider to refine the proposal until it matches their
expectations.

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
- **What a harness may shape.** A harness carries out each step in its own
  way: how the step's questions are grouped into messages and when each is
  sent, the order of its own actions inside the step, what runs beside what,
  and what the rider is shown and in what form, so the rider's time goes as
  far as it can. It may not change who decides, a decision's place in the
  order of steps, or what a step's *Done when* requires. A way of doing a
  step that would serve any harness — a question asked at another point,
  work run beside a question — is not kept as one harness's: it is written
  into the step, so a reader of the procedure meets it.
- The user owns the constraints. No step relaxes a hard limit or a locked
  decision; a step that cannot proceed without changing one exposes the
  conflict and asks.

A run wraps all ten steps. See *Working notes* for when it is created, what is
recorded as it proceeds, and when it closes.

## Procedure

Each step is in the file of its topic, the same topics as
docs/specification/, and corrections, which can reach every other step. Read
the file of the step at hand.

A step's number names it; the order steps run in is each step's *Takes*.
In three places it is not the numbers' order: §2 and §3 start as soon as
the run is open, beside §1's opening, which never waits for them (§1); §5's
first stages — the cut, the order, the prefetch — run before §4.1, which
shows their result; and §9 saves a plan version before §8 validates it and
§7 reviews it, since both take the saved plan.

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
| §10 Handle corrections | [corrections.md](corrections.md) |

How the rider's words are read, whichever step asks — what an answer does to
the request, the form of a stop line made from one, the rider's turn, and when
to ask — is
[user-input.md](user-input.md), applied by every step that asks.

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

Close the run when the rider has accepted the last saved plan, or when
planning is abandoned, stating which (D-98). An acceptance or a word to close
given before the last save does not cover it: present the saved plan and wait
for the rider. Whether a reply accepts the plan is judgement, and abandoning
needs no turn. The run keeps the session's dialogue
(D-97). A correction is applied inside the run (§10): a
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
