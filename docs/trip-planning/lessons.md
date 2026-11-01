# Planning lessons

What real planning runs have taught us about producing a good plan, as opposed
to a valid one.

A lesson arrives here by being noticed during a run, recorded with
`append-note --phase lesson`, and then promoted into this file by a person.
Promotion is deliberate: a run's notes are one observation, and an observation
is not yet a rule. Nothing reads this file automatically.

Each lesson says where it has to end up to take effect:

- **A check**, when it can be decided from the plan's own data. It becomes a
  deterministic check in `validate`, and the specification records it.
- **A procedure step**, when it needs judgement. It becomes a step in
  docs/trip-planning/procedure.md the agent has to carry out.
- **Open**, when neither is settled yet.

Runtime preference memory — inferring preferences from feedback and carrying
them between trips — is a separate, deferred capability (PLAN.md, V1.1). Until
it exists, this file is how a lesson survives a run.

## L-01 — A plan of sound days is not a sound trip

Every per-day check can pass while the trip makes no sense as a journey: a
stretch of the track in no day at all, or the same stretch in two, produces
days that are each internally consistent.

Landed as a check: `trip_is_continuous` in `validate`, required by R-01. Gaps
and overlaps between consecutive days fail; a first day that does not start at
the route start warns.

## L-02 — The shape of the trip needs its own judgement

Continuity is necessary but not sufficient. A continuous, limit-respecting plan
can still be a bad trip: the hardest day last, every point of interest on one
day and none on the next, an overnight area chosen for its distance alone.
Whether the days make sense *as a sequence* cannot be decided from the plan's
own numbers.

Landed as a procedure step: review the trip as a whole before validating, and
record the assessment. See docs/trip-planning/procedure.md §7.

## L-03 — Repeated lookups along a track are the expensive part

Deterministic recalculation is cheap and reproducible; researching points along
the route is neither. If replanning becomes slow or costly, the figures in each
run's `events.jsonl` show where the time actually went.

Open. Caching such lookups is deferred until a run demonstrates the need
(PLAN.md, Engineering improvements).
