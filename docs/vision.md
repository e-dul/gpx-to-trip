# Vision

Status: stable. Established 2026-11-02.

This page says what the project is for and what counts as doing it well. It
changes when the goal changes, not when the design does. It names no tool, no
component, and no framework: those belong to docs/development.md and the code.

## The job

Someone who rides has a GPX track and a few free days. The track is the easy
part. The work that remains is deciding where each day ends, what is worth
stopping for, where food and water come from, and whether the whole thing fits
the time available — and then redoing that work every time one decision
changes.

GPX to Trip does that work and shows how it reached each answer. The track
stays the backbone (R-01); the project plans the trip around it.

One rider, one track, one trip at a time.

## Success

The project has worked when this exchange works end to end:

> Plan this track over three days. Start at 09:00, except on Day 1 when I can
> leave at 11:00. Prefer around 70 km per day, never exceed 90 km, and leave
> time for historic sites.

and then, against the plan it produced:

> Keep the overnight area, start Day 2 at 10:00, add this attraction, and stay
> within the daily time limit.

The second request is the harder half and the real target. Answering it means
the plan is a structure that can be revised, with decisions that survive the
revision (R-06) — not a document that gets regenerated.

## A valid plan is not a good trip

This is the distinction the project exists to get right.

A plan is **valid** when it breaks no rule: every day inside its limits, every
start time present, the days chaining into one unbroken journey. Code decides
validity, and decides it completely.

A plan is **good** when it is a trip someone wants to ride. Good is about the
sequence: the hard day placed where it belongs rather than last, the
sightseeing spread across the days instead of banked on one, an overnight area
chosen for what is around it and not only for the distance it makes the day.
Nothing in the plan's own numbers settles any of that.

So the two are built differently and must not be confused:

- Validity is deterministic, checked in code, and never negotiable.
- Quality is judgement, carried out as a step someone performs and records,
  and always accountable for its reasoning.

A day's load is the clearest case: distance alone makes a 90 km day on the
flat and a 90 km day with 1000 m of climbing look identical, and they are not
the same day (R-07). Treating them as the same is valid and bad.

Where this leads in practice is recorded in docs/trip-planning/lessons.md,
which only accepts what a real run demonstrated.

## Non-negotiables

These outrank every feature. A feature that cannot be built without breaking
one of them does not get built.

- **Unknown stays unknown.** No missing figure becomes zero, no absent time
  becomes an estimate, no unnamed source becomes a tier (D-04).
- **Every material claim is traceable.** A report distinguishes what a source
  said, what code calculated, what was estimated, and what the model
  recommended. Research that failed or conflicted stays visible (R-05).
- **Evidence is described, never scored.** A source carries what kind of
  source it is. It never carries a confidence number the project cannot
  justify, and three restatements of one original are not three sources
  (D-12).
- **Hard limits do not bend.** A preference exceeded is a warning; a hard
  limit exceeded is an error, and no plan is completed by quietly relaxing one
  (R-02, D-03).
- **Calculation stays in code.** Route figures and constraint checks are
  deterministic and reproducible without a model. The model interprets the
  request, researches, weighs options, and explains.
- **Overnight means an area.** Not a property, not a price, not a booking, and
  never a claim that somewhere to sleep has been found (R-04).
- **The plan announces what it is.** The experimental-use notice travels with
  every report, not only with the repository.

## Anti-goals

Named so they stop being revisited:

- No bookings, no reservations, no prices, no availability.
- No claim of an optimal route or an optimal split. The project proposes and
  explains; the rider decides.
- No replacement for the rider's own verification. A plan is a planning aid.
- No route-finding. The supplied track is the route.
- No silent inference of preferences. Nothing is remembered about a rider
  without them agreeing to it.

## The riskiest unknown

Whether an agent, given deterministic tools and a written procedure, produces
a plan whose reasoning holds up — and leaves behind enough of a record to tell
why it decided what it did.

Everything else here is a known quantity. This is not, and it sets the build
order: the thinnest end-to-end run that exercises it comes before any
widening of scope. Deterministic breadth that does not advance it is not
progress.

## What this page does not own

- Requirements, decisions, assumptions, and open questions —
  docs/specification.md.
- What the agent does, step by step — docs/trip-planning/procedure.md.
- Structure, boundaries, and conventions — docs/development.md.
- Which document a rule belongs in — docs/documentation.md.
- Milestones and what is deferred — PLAN.md, with the slice detail,
  engineering notes and future versions under docs/plan/.
- Product scope as originally proposed — docs/executive-summary.md, which
  predates this page and is superseded by the documents above wherever they
  disagree.

Nothing here is restated in those files, and nothing in them is restated here.
