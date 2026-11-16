# Slice 9 — a benchmark, so plan quality stops being one person's opinion

**Status: not started, and not designed yet.** Named here so the commitment
survives the session that made it. PLAN.md § Planning the next slice names the
registers to read and the shape this file takes once the design is made.

**Why it keeps moving back.** It was slice 5 until three objections landed.
A benchmark written now would formalise one person's expectations in its first
iteration, before there is evidence of what a good plan contains — and worse,
it would encode **A-14 and A-15 as expected behaviour** while slice 4's own
run proved them wrong. Nor can it honestly measure a workflow whose
final step is a person copying figures into a `DayPlan` by hand: that measures
the person. And a benchmark built on the one route every figure in this
project was fitted to would encode that fit as the standard — which is slice
8's question, and the reason this one comes after it.

Slice 5 replaces the matching rule and removes the hand-assembly; slice 6
closes 3.4 and stops a researched fact going missing; slice 7 puts the rider
in the run; slice 8 finds out which rules are route-specific. Then there is
something stable to encode.

Its core is establishing a benchmark: a way to say whether a plan is good that
does not depend on the reader happening to know the route.

**It also guards single-day planning** (owner, 2026-11-16): regression
coverage over recorded single-day runs, so a change that breaks a single-day
plan fails a test rather than a later run. That is why slices 10 and 11 come
after it — multi-day and the report change what single-day planning rests on,
and build faster against a suite that says when they broke it.

## Why it has to happen at all

Every check the project has asks whether a plan agrees with itself —
procedure §8 is explicit that the checks "do not confirm that it agrees with
the world". Three query faults in slice 3 passed every one of them and were
caught by a rider who knew the area; the 54.6 km "gap" that was really a
broken query was measured, binned, warned about and reported, all consistently
and all wrong. That is docs/vision.md § The riskiest unknown in practice:
whether the reasoning holds up is still unmeasured, and every slice that adds
to a plan adds to what can be wrong in it.

## What it has to produce, at minimum

A route whose answers are known independently of the tools, a statement of
what a good plan for it contains, and a way to run the workflow against it and
see the difference.

Whether that is one reference route with a hand-written expected plan, several
routes scored on specific properties, or a set of regression fixtures over
recorded retrievals is exactly the design question the slice opens.

## Two constraints on its design

It cannot be a test over live retrievals, because the answers change and the
service is free and shared. Recorded responses are the only honest fixture,
which is the safe half of the caching question under *Does the cache extend to
research?* in docs/plan/engineering.md.

And a benchmark that only checks figures would miss everything slice 3's
faults were about. What went wrong there was a retrieval returning a plausible
answer, so the benchmark has to be able to say "this plan is coherent and
wrong".

## What it rests on

Slices 5 to 8 are what it rests on. Slice 5 takes the measured defects out of
slice 4 (docs/plan/history.md) § *What slice 4's run exposed* and replaces A-14 and A-15
with one reach budget; it also makes a day machine-assembled, so a run's
figures come from a tool rather than from whoever walked it. Slice 6 closes
3.4's second worker. Slice 7 is the first run a rider drives rather than
reviews, which is the only run that can show whether the workflow answers a
person. Slice 8 runs a second route and hands this slice the list of which
constants turned out to be route-specific — without which a benchmark cannot
tell a rule from a coincidence.

One thing it rests on that is not a slice. A benchmark is the first thing in
the project that depends on the code's shape not moving, and slice 8 is the
last slice that changes what the constants mean — so the module boundaries
should be settled in between, not after. Both of the questions this rested on
are settled: where a stop lives is D-40, and `places` was split into four
modules by slice 7e (docs/plan/history.md) task 8a, ahead of `propose-stages`. What is left
of the precondition is not to move a boundary between 8 and 9 without reason.

Three items in docs/plan/engineering.md are this slice's own groundwork rather
than slice 5's: *Re-derive `places.json` from a run's recorded raw responses,
offline* — the honest half of the caching question, and the mechanism a fixture
needs — plus the regression-set and single-agent-baseline items under
§ Evaluation and agent design.
