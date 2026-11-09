# Slice 8a — the cheap stop, and the research funnel that pays for it

**Status: not started, and not designed yet.** Named here so the commitment
survives the session that made it, the way docs/plan/slice-9.md was. It runs
after docs/plan/slice-8.md; PLAN.md § Slice order carries the sequence and says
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

## The controlled brief, taken on here for now

**Assigned to this slice on 2026-11-06, with the owner's note that it may be
split out at the design stage.** It was the last finding from either pass
without a destination, and the owner's own stated priority out of
docs/plan/pass-1.md. The two sides of it are that pass's § *What a controlled
brief has to answer* and docs/plan/pass-2.md § *A worker's starting context*.

**What is wrong.** Nothing produces a brief, validates one, or stores it. Both
briefs in pass 1 were prose written into a delegation prompt: the claims and
quotas were read back from `workers/research-plan-1.json`, and everything else
— which candidates may be searched under D-19, which handed-over tag is a
starting point and which is a lead, where the rider's words end, the scratch
output path, what was deliberately left out — was retyped by hand each time.
`workers/` holds the distribution and the results and nothing in between, so a
result that looks wrong cannot be traced to the brief that caused it. The
contract's § *What you are given* lists seven things a brief names and nothing
emits them.

**What that already cost, measured.** Pass 2's sights topic returned 7
candidates and 10 sources against pass 1's 3 and 7, on the same 12-retrieval
quota over the same track and the same cached discovery — 2.3 times the yield,
and the plausible cause is that pass 2's brief handed over `website`,
`wikidata` and an explicit operator path per candidate. **Plausible, not
established**, because neither brief exists. That is the largest unexplained
quality difference between the project's only two uncontaminated runs.

**Why it belongs with the funnel rather than beside it.** A brief is per stage:
stage 3's says "confirm these are still operating, here are their tagged
links", stage 5's says "establish hours and access against the ride date".
Emitting one is nearly the same code as emitting the other, and the stage
marker a candidate needs is the field both briefs are keyed to. The reverse
holds too — the funnel multiplies briefs, because a stage-3 pass over hundreds
of cheap candidates is the first thing that makes a hand-typed brief
impossible.

**What the design owns, and what already constrains it.** Everything in both
passes' briefs except the coordinator's own reasoning was already in the run —
the plan, the places artifact, the discovery sources, the request record. So a
brief a tool **emits** cannot restate a name wrongly, cannot mislabel a lead as
an answer and cannot forget D-19; what it cannot supply is *why these
candidates and not the others*, which is the one thing the planner must write.
A brief a tool emits is also a brief that can be small, which is pass 2's
shared-preamble finding answered from the same side. The questions are in
docs/plan/pass-1.md § *What a controlled brief has to answer* and are not
restated here: derived or authored, where it lives and what names it, whether
the result cites the brief it answers, whether the spend is a report or a
record, each handed-over tag's standing as a field rather than a sentence, and
how a brief marks where the rider's words end under D-18.

**Two things block N workers, both naming**, and they arrive with this: a
result's path derives from `result.worker`, `research_topic_workers_not_distinct`
refuses two topics sharing one, and each of the two agent definitions
hard-codes its own name. Splitting a topic by route span therefore needs new
definition files or a parameterised worker name.
docs/plan/pass-2.md § *Merging already scales; naming does not*.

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
- **The addition half of the rider's checkpoint.** docs/plan/pass-1.md
  § *A checkpoint between the cheap pass and the dear one* is stage 4 seen from
  the run that needed it, and its two directions are not symmetric: "not the
  tower" is cheap, safe and frees budget, while "yes the fortress" commits the
  rider to a place nothing is established about. **Decided** (owner,
  2026-11-06): subtraction ships first and outside this slice, against the
  planner's existing hand selection, where nothing has to be ranked because the
  list shown is the one the planner already chose. **Addition waits here**,
  because a rider choosing *into* a set needs that set to be worth choosing
  from — stage 2, and docs/plan/engineering.md § `rank-candidates` with its own
  recorded caveat that a tag-based ranking put the only sight worth having on
  pass 1's route 39th. A bad shortlist is worse at this step than a bad hand
  selection, because the rider's pick now carries the rider's authority.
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
