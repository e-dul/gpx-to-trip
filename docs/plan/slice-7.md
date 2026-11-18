# Slice 7 — the rider drives the run, and what they say reaches the record

> **Closed 2026-11-11, for bookkeeping.** The body below is the slice as it
> stood and is not maintained. Where each part went:
>
> | Task | Where it is answered |
> |---|---|
> | 1–2, run from an incomplete request and record where input went | pass 1 (docs/plan/history.md), pass 2 (docs/plan/history.md) |
> | 3, how input reaches the record; *arrived later*; a confirmed assumption | D-42: another version, the version is the mark, `assumed` → `stated` |
> | 3, the position of a named stop | slice 7e (docs/plan/history.md) tasks 3–4 |
> | 3, the position of a stretch constraint | docs/specification.md §6, open |
> | 4, a check reads a constraint from the conversation | slice 7e (docs/plan/history.md) task 4b |
> | 5, one correction after the plan exists | slice 8 (docs/plan/history.md) task 3 |
> | 6, a rider's narrowing as data | the research plan (D-36), slice 7e (docs/plan/history.md) tasks 1 and 7, D-67's subtraction checkpoint, slice 8a (docs/plan/history.md)'s addition half |

**Status: in progress, and interrupted deliberately.** Split out of the former
slice 7, whose second half is now slice 8 (docs/plan/history.md). This half needs nothing
nobody has: it runs on the track and the request the project already has.

**Its measurement half has happened and its build half waits.** Tasks 1 and 2
— run from an incomplete request, record where each piece of input ended up —
are what pass 1 (docs/plan/history.md) and pass 2 (docs/plan/history.md) did, from the rider's own
prose rather than from a file, and both recorded the same thing from the other
end: the rider is not in the loop, so the mid-run input this slice exists to
structure was never given. Tasks 3 to 6 — somewhere for a constraint to live, a
check that reads one, a correction, a scope narrowing — come after
slice 7a (docs/plan/history.md), on the project owner's decision that the system is
reviewed before more mechanism is added to it. **They run after
slice 7e (docs/plan/history.md)**, which changes the request contract both of them build
on — PLAN.md § Slice order states the sequence and the reason.

Every run so far was an agent walking a procedure with the rider reading the
result afterwards. procedure § *Reading user input* says words arrive at three
points — in the request, as answers to questions asked while planning, and as
corrections after a plan exists — and **no run has exercised the second.**
Every request was a complete file written before the run began.

## What the slice is for

**A constraint that arrives mid-run is honoured by the agent and verified by
nobody.**

`TripRequest` is a flat snapshot of the request file. It has nowhere to record
that a value arrived later, nowhere to put a constraint's position along the
route, and no history. Every deterministic check reads the request a plan was
built from, so a limit stated in answer to a question, a confirmed assumption,
or the position of a named stop supplied in conversation reaches the plan
through the agent's memory and through nothing a check can see. That is
docs/specification.md §6's open question, and this slice is where it stops
being a paper question.

It was split from the second route for two reasons. The route half is blocked
on an input only the project's owner can supply, and this half is not — so
pairing them held a runnable slice behind a dependency. And they test
different things: one asks whether the figures generalise, the other whether
the workflow answers a person. Running them together would have left a failure
in either explained by the other.

## Why it comes before the second route and before the benchmark

The staged research design rests on it. docs/plan/engineering.md § *Research
is staged* has the rider's reaction at stage 4 as the filter that makes a deep
pass affordable, and D-28 records the same gap from the other end: a rider who
wants only one category researched has nowhere to say so in a form a check can
read, so a deliberately narrow run and a run that skipped the work are the
same record. Both wait on this slice's answer.

## The tasks

**1. Run the slice from an incomplete request**, so the agent has to ask. Same
track, same commands, nothing new built yet — the first run's job is to
produce the evidence the rest of the slice is built on. At least one ambiguous
phrase the agent has to state its reading of, and at least one constraint
supplied in conversation rather than in the file.

**2. Record where each piece of mid-run input ended up.** For every answer the
rider gave: whether it reached the request record, whether any check read it,
and if not, where it was held instead. This is the measurement the design
decision rests on, so it goes in this file and not only in the run.

**3. Give constraints somewhere to live.** Either constraints gain structure
of their own — a position, a source, whether the value arrived with the
request or later — or the request is rebuilt from a separate record of
clarifications. The measurement in task 2 decides which; both are named in
§6 and neither is chosen in advance here, because choosing before the run
would be designing against a supposition.

One half of this no longer has to be invented. A rider's narrowing of *what
gets researched* lands in the research plan slice 6 (docs/plan/history.md) writes — a
topic dropped, a quota lowered, a candidate list cut — which is already an
artifact a check reads. What stays open here is the rest: a limit, a position,
a confirmed assumption, none of which the research plan is about.

What the choice may not do: silently rewrite the request file the run was
opened with. §1 requires the user's constraints recorded as given, and a
record that is edited in place loses the distinction between what was asked
for at the start and what was agreed during planning — which is the
distinction R-06 protects when a correction has to preserve accepted
decisions.

**4. A check reads at least one mid-run constraint.** The point of task 3 is
that the deterministic side can see it. One check that fails when a
conversationally supplied constraint is violated is the whole of the proof;
which constraint depends on what the run in task 1 produced.

**5. One correction after the plan exists**, which is milestone 5's correction
clause, exercised against a request that has two kinds of constraint in it.

**6. Scope the run, as a rider would.** The narrowing D-28 names — research
only what the rider asked for — stated in conversation and written into the
run's research plan (slice 6 (docs/plan/history.md)) as the topics, quotas and candidate
lists that run reflects. This is what turns the typed-scope question from a
deferred `D-` candidate into something a check can read: a deliberately narrow
run and a run that skipped the work stop being the same record, because the
plan says which topics were asked for and the results say what they spent.

## Done when, all observable in the closed run

- **At least one constraint reached the plan from the conversation**, and the
  run record shows how it got there and that a check read it.
- **At least one ambiguous phrase was stated back** in terms the rider could
  correct, and the statement is in the run.
- **The request record distinguishes what arrived when.** A reader can tell an
  original constraint from one agreed during planning, without reading the
  conversation.
- **A rider's narrowing of scope is in the record as data**, so a later check
  can tell it from work that was skipped.
- **One correction after the plan preserved the accepted decisions** (R-06),
  including the ones that arrived mid-run.
- `validate-plan` exits `0` and the run closes `complete`.

## Deliberately not in this slice

- **What a day's stop time may contain.** slice 6a (docs/plan/history.md) runs before
  this slice, so a day here keeps its derivation when the rider asks for a
  visit. This slice neither fixes nor revisits it.
- **A second route.** slice 8 (docs/plan/history.md), which is where every constant
  fitted to one track gets a verdict. This slice deliberately stays on the
  track whose figures are known, so that anything odd in the run is the
  conversation and not the route.
- **The staged research funnel.** This slice supplies the one thing it is
  blocked on; building the stages is later work
  (docs/plan/engineering.md § *Research is staged*).
- **The research cap's enforcement.** A-17 is a figure, not yet a mechanism,
  and a run the rider drives is a poor place to meet a cap for the first time.
- A formal statement of what a good plan contains — docs/plan/slice-9.md.
- Multi-day, still blocked on detour costing.
- **Isolating a run from the ones before it.** D-06d forbids reading another
  run's output and nothing enforces it. It starts to matter exactly here — a
  rider's answers mid-run are the first input a previous run could not have
  supplied — but building the enforcement is not this slice's work. Say what
  the run relied on instead.

## What it hands the slices after it

A request record that can hold what a person said, which slice 8 needs because
a rider driving a second route is the only acceptance that route has, and
which slice 9 needs because a benchmark over a workflow nobody can talk to
measures the walkthrough rather than the product.
