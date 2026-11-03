# Slice 5 — a benchmark, so plan quality stops being one person's opinion

**Status: the active slice. Not designed yet.** Named here so the commitment
survives the session that made it. PLAN.md § Planning the next slice names the
registers to read and the shape this file takes once the design is made.

Its core is establishing a benchmark: a way to say whether a plan is good that
does not depend on the reader happening to know the route.

## Why it comes next rather than as a later refinement

Every check the project has asks whether a plan agrees with itself —
procedure §8 is explicit that the checks "do not confirm that it agrees with
the world". Three query faults in slice 3 passed every one of them and were
caught by a rider who knew the area; the 54.6 km "gap" that was really a
broken query was measured, binned, warned about and reported, all consistently
and all wrong. That is docs/vision.md § The riskiest unknown in practice:
whether the reasoning holds up is still unmeasured, and after slice 4 the plan
has more in it to be wrong about, not less.

## What it has to produce, at minimum

A route whose answers are known independently of the tools, a statement of
what a good plan for it contains, and a way to run the workflow against it and
see the difference.

Whether that is one reference route with a hand-written expected plan, several
routes scored on specific properties, or a set of regression fixtures over
recorded retrievals is exactly the design question the slice opens.

## Two constraints it inherits

It cannot be a test over live retrievals, because the answers change and the
service is free and shared. Recorded responses are the only honest fixture,
which is the safe half of the caching question under *Does the cache extend to
research?* in docs/plan/engineering.md.

And a benchmark that only checks figures would miss everything slice 3's
faults were about. What went wrong there was a retrieval returning a plausible
answer, so the benchmark has to be able to say "this plan is coherent and
wrong".

## What slice 4 handed it

Four defects and one superseding rule, all measured, under § *What slice 4's
run exposed* in docs/plan/slice-4.md. The sharpest is that the along-track
tolerance is a gate where it should be a cost, which supersedes A-14 and A-15
together.
