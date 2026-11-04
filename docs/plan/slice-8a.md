# Slice 8a — the cheap stop, and the research funnel that pays for it

**Status: not started, and not designed yet.** Named here so the commitment
survives the session that made it, the way docs/plan/slice-9.md was. It runs
after docs/plan/slice-8.md; PLAN.md § Next action carries the order and says
why a letter rather than a number.

The design notes are written and are not copied here: the two halves are
§ *Research is staged, and each stage has its own claim and its own bar* and
§ *A two-minute stop is a different kind of offer, and nothing can make one*
in docs/plan/engineering.md. Restating them would be the duplication
docs/vision.md forbids. What this file holds is why they are one slice and what
has to be true before it starts.

## What it is for

**Every stop this project can place is ten minutes or more, and a plan that
offers nothing cheaper is not the plan a rider would make.** On a 64.7 km day
with 406 attraction candidates, the slice-5 plan offered one visit and an area
and said nothing about the hundred small things in between — a viewpoint, a
bridge, a marker, two to five minutes and worth stopping for anyway.

## Why the two halves are one slice

The argument runs both ways, which is what makes them one piece of work rather
than two with a dependency.

**The funnel is what a cheap stop can afford.** Researching a hundred
candidates individually is beyond A-17's cap, so the only evidence a
two-minute stop could rest on today is a tag and a position. Stage 3 — a
shallow confirm in bulk whose whole claim is "still operating" — is exactly the
depth a viewpoint needs and no more. Nobody needs opening hours for a view.

**The cheap stops are what the funnel's narrowing is about.** Stage 4 is the
rider reacting to a narrowed set, and 406 candidates is not something a person
can react to. A handful of cheap stops, each with its cost and what its tags
say it is, is.

## What has to be true before it starts

- **docs/plan/slice-7.md has run.** Stage 4 is a rider answering mid-run, which
  `TripRequest` cannot record today (docs/specification.md §6). Without it the
  funnel's narrowing is driven by something only the agent knows.
- **docs/plan/slice-8.md has run.** Both tuning knobs — the cost threshold
  under D-31 and the weight under D-32 — are figures fitted to one route, and
  how many candidates survive the shallow pass is what decides whether the
  output is a handful or the list this must not become. Tuning them on the
  route they were fitted to would encode that fit twice.
- **docs/plan/slice-6a.md has run.** It brings the three criteria into one step
  and puts a research component in the candidate weight, so the selection this
  slice makes is a threshold over an existing figure rather than a new rule.
- **docs/plan/slice-6.md has run.** It gives a candidate an OSM identity, which
  is what lets a shallow bulk pass report against the places discovery already
  positioned instead of by name.

## What the design has to answer, and does not yet

- **A status per claim on a candidate**, which one boolean cannot carry:
  "exists: confirmed, hours: unknown" is the state nearly everything is in
  after a shallow pass. Named in docs/plan/engineering.md § *Research is
  staged* as one of two model changes the funnel needs; the other is the
  rider's narrowing, which slice 7 supplies.
- **What it costs the rider to be told**, rather than what it costs to stop. A
  suggestion a rider has to evaluate while riding has a cost, and this project
  has no way to measure it. It is the open question in the cheap-stop note and
  it is why "a handful per day, spread along it" is a constraint on the output
  rather than a preference.
- **How the accounting is tested.** Given a recorded shallow pass, the
  continuation requests exactly the claims still unresolved and nothing already
  settled, and A-17's cap counts every stage's retrievals and not only the deep
  one. That is offline-testable; wall-clock is not, and a latency assertion
  would encode one afternoon's Overpass load as a requirement.

## What it must not become

A list. Scores of two-minute suggestions is a list of places, which is what the
density rule exists to avoid reporting (D-27). The honest output is a handful
per day, each with its cost and what its tags say it is, and each explicitly
**not** established to be worth the stop — because nothing researched them
beyond "still there".
