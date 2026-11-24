# Testing: workers apart from the planner

How the research workers and the planner are tested apart. A section of the
[testing approach](index.md), cited by its number.

## 7. Research: workers apart from the planner

| Area | How it is tested |
|---|---|
| External adapters (Overpass, the prefetch) | Real parsing code against recorded response bodies, through the `transport` parameter every external call takes (§10). No HTTP-recording library is needed. |
| Research workers | A real model on a controlled brief (§ 2, L2b) |
| The planner | A real model with saved worker results in place of research |
| A few integration cases | The planner and the workers together |

Recording a worker's whole exchange would test a historical trace, not how the
worker behaves now. HTTP replay also breaks on legitimate variation: a model
words its queries differently each run, and an unmatched request fails in
replay-only mode ([vcrpy usage](https://vcrpy.readthedocs.io/en/latest/usage.html)).

**Variable research is answered by a fixture-backed fake, not by sequential
stubs.** A stub that returns A on the first call and B on the second encodes one
call order. A fake takes a structured request (the candidate, the claim, the
route interval, the date) and answers from a small frozen dataset:

| Situation | The fake's answer |
|---|---|
| A request the dataset covers | The matching findings |
| A covered scope with nothing in it | An explicit empty or inconclusive result |
| A valid request outside the dataset's coverage | A fixture-coverage error |
| An invalid request | A refusal; the test judges how the planner handles it |
| Repeated requests past the spend | The research budget, enforced |

A fixture-coverage error is not proof that the planner failed, and it is never
turned into "no results" evidence. A test asserts the coverage it needs and how
the findings were used, not the exact calls, unless a call is itself a
requirement.

Contract drift is caught by validating real and fake results against the same
`WorkerResult` contract, by keeping realistic partial and error results in the
dataset, and by keeping a few real handoff tests.
