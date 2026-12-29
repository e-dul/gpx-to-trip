# Development plan

## Goal

V2 — the planner as a core: a typed backend, its frontends and experiments
(docs/plan/future/v2.md, docs/plan/future/direction.md). The goal is
written here when the owner approves § V2 scope; until then it is that
direction, not a commitment.

What every version keeps from V1: a plan makes its limitations visible, and
never invents facts, hides a constraint violation, or claims a verification
that did not happen.

**V2's vision, a draft** (owner, 2026-12-29; revised by slice 14's findings,
approved with § V2 scope). The same trustworthy plan, reached cheaper,
faster and more clearly:

- *Cheaper and faster, through a responsive and clean page.* A three-day
  plan in the terminal is chaotic and hard to get right; V2 reaches the plan
  through a local page for one user.
- *Faster and local ways of deciding.* A large model only where it judges;
  the rest code, a widget, or a smaller or local model.
- *Core features improved* for a better experience.
- *Speed is every component the package controls*: the wait after each
  rider answer, discovery, the Overpass query and its cache, the command
  line, as well as the model.
- *A backend for more than one front end*: the agent, the page, and others
  over the same core.
- *Exploring technologies is an aim of its own*: a framework is chosen
  deliberately, not only the smallest option.

Held on every new path:

- *Trust as V1 set it.* A click or a smaller model's mapping passes the same
  validation; code computes every figure; unknown stays unknown.
- *The rider can still say anything.* Free text is always accepted beside
  the widgets.
- *Measured against the skill*, the baseline (decided 2026-12-25): slice
  11a's closing run cost $5.68 for the planner in 174 turns and 19 min 46 s
  of model time (docs/plan/future/direction.md). Targets are set from
  slice 14.
- *Local where it can be*, which also sends less of the trip out.
- *Development tools when they give the most impact*: not an afterthought,
  and not always first.

## Orientation

Read this section, then the head of the active slice's file: the first slice
in § Slice order, its **Status** and **To pick up**. That head is the state of
the work; this file does not repeat it. Everything else here is read when the
work reaches it: § Slices when a slice is planned or started, § V2 scope for
what V2 holds and still lacks. How a note leaves this file, and why a
measurement is copied out of a run before it is cited, is
docs/documentation.md § How a document stays current.

Where the work stands (2026-12-29): **V1 is complete**, closed by slice 13
at 1.0.0. The workflow plans single and multi-day trips from a GPX track and
a request, with real delegation to two research workers, every figure from a
tested tool, a validated plan, and a report written by code as an MD file and
a page for a browser. V1's goal, scope table, milestones 4–7 and acceptance,
each met or moved to V2, are PLAN.md at `4081d4a`; closed slices and the
commits holding their text are docs/plan/history.md. V2 is being scoped by
slice 14, an exploration whose output is the scope.

**Where findings live.** A finding goes to the slice that fixes it
(docs/documentation.md § How a document stays current), not here.

## Working approach

- Work on one milestone at a time.
- Keep tasks small enough to implement and exercise in a focused session.
- Use the simplest implementation that supports the slice's outcome.
- Read materials just in time; research should unblock implementation.
- Use files for persisted state unless a concrete need requires more.
- Avoid framework comparisons, abstractions, and infrastructure without
  a demonstrated need.
- Mark tasks complete only after running the relevant check or scenario.

## Slices

How work is cut, ordered, started and approved, whatever the version.

The work is built in **slices**: one thin path through the whole procedure,
end to end, finishing with a closed run directory someone can open. A slice
is not a layer. It adds one capability across every step it touches rather
than completing one step for every future capability, and it is defined by a
command to run and an outcome to observe — never by a document describing
what it would do. What a slice deliberately leaves out is stated, so a
missing piece is a decision rather than an oversight.

Each slice ends by recording what the run taught in the run's own notes, and
then by writing the part that outlives the run into the slice's file under
docs/plan/ — the run directory is not tracked. A lesson reaches
docs/trip-planning/lessons.md only when a person promotes it.

### Planning the next slice

Six registers hold the candidates, and they are the whole of what designing a
slice needs to read:

- **the findings placed in the slice's file** — what the last runs and their
  reviews found, each placed in the slice that fixes it. The most
  load-bearing input, because it is measured rather than anticipated.
- **docs/trip-planning/lessons.md** — any lesson marked `Open`, which is a
  decision nobody has made yet.
- **docs/plan/engineering.md** — design notes waiting for the slice that needs
  them. A note here is a candidate, not a commitment.
- **docs/specification/index.md §5** — the assumptions a slice would be
  resting on, each Provisional one with what would revise it.
- **§ V2 scope** — its rows and milestone checklists, what they still have
  unticked; until they are set, docs/plan/future/v2.md and
  docs/plan/future/direction.md § Proposed slices.
- **What a human-driven pass found** — the project owner planning a trip by
  hand against this procedure, and the scenarios that pass suggests (passes 1
  and 2, docs/plan/history.md). They outrank every register above them for
  the same reason a run does: they are observed rather than anticipated, and
  they are the only register that can tell a plan that passes every check
  from a plan a rider would use. A scenario it yields belongs in the
  regression set (docs/development/testing/ § 6, *The workflow regression*),
  not only in prose.

A candidate becomes the next slice by being one thin path through the whole
procedure that ends in a closed run directory. **Its *Done when* holds at least
one outcome about the request**, observable in the closed run — what the rider
asked for is in the plan, or named as not served — and never only
`validate-plan` at exit 0, which checks the plan against itself. Prefer the one that removes a
*fault class* over the one that removes an inconvenience, and the one whose
premise some run has already demonstrated over the one that sounds necessary.

**Small, and ending in a run** (owner, 2026-11-13). A major refactor may be
the exception. Otherwise a slice is small enough to end in a test run the
owner or the agent drives, whose findings are the next slice's first
register: the run is reviewed with the `review-run` skill
(.claude/skills/review-run/), its findings marked for triage.

**A consolidation slice after every two or three feature slices** (owner,
2026-11-14): it changes no product behaviour, reads
`tests/repo/test_doc_budget.py`'s warnings, empties and deletes the closed slice
files into docs/plan/history.md, and re-measures the planning load. 7g, 8c,
9c, 10b and 12a were the first five. **Its *Done when* is the one
exception to the request-level outcome above** (owner, 2026-11-20): a
consolidation serves no request, so it holds the load re-measured against the
previous consolidation's figures, each growth named with its reason, and no
behaviour changed — the suite and the offline replays pass as before.

A slice that has to run between two that already have files takes a letter
rather than a number — `6a` runs after 6 and before 7. The numbers are cited
from docs/specification/, docs/plan/engineering.md, docs/plan/future/ and
the slice files themselves, so renumbering to keep the digits in order would
rewrite twenty references and buy nothing. **A letter is not always after the
whole of its number**: 7a to 7g ran inside slice 7, which the convention
alone does not say. § Slice order is the sequence; the active slice's head is
its state.

### Slice order

**The one statement of the sequence.** A slice file names its own neighbours
and cites this list rather than restating it. Closed slices leave it: the ones
deleted are in docs/plan/history.md.

```
14   exploring V2: what needs a model, the architecture, the page;
     ends with the V2 scope proposal (docs/plan/slice-14.md)
```

The slice's file is then started with: what it is for, the tasks in the order
that makes each next one safe, what it deliberately leaves out, and the
done-conditions as things observable in the closed run. It is a brief written
as the work starts, not a design to be finished or approved first — a slice is
defined by a command to run and an outcome to observe, and the file records
what that turned out to be.

Every slice file opens with a head before its first `##` heading: its
**Status** and **To pick up**, the next task and the sections it needs, by
heading. A session reads only that head by default (AGENTS.md § Project
context), so each task that changes the slice's state updates *To pick up*
in the same change: what was built, what is next, where to read.

### Planning levels and approval

Work starts by naming its level and what is already settled for it. It moves
to another level on the owner's word.

| Level | Decides | Leaves | Ends with |
|---|---|---|---|
| Triage | scope, owner slice, priority, by topic | design questions: noted in the building slice, not asked | a table the owner marks |
| Design | the slice's open questions and tasks | code; other slices, synced through this slice's appendix | each rule in a sentence, its premise tested at its change's depth (AGENTS.md § Working approach), its *Done when* |
| Build | what the approved task leaves open, by the stated recommendation | scope, a stored shape, what a rider sees: the owner's; a rule found wrong: back to design | the task's as-built record |

- Triage decisions stay in the document being triaged until the owner ends
  the triage or names a destination.
- An approved move is checked at both ends: gone from the source, present at
  the destination.
- Closing a slice or a review, and deleting a note whose work is not finished,
  each need the owner's approval of the final state.

### Where the rest of the plan lives

- **`docs/plan/slice-<n>.md`** — one file per slice: what it is for, the
  tasks, the decisions it settled, and what it hands the next one. Its status
  is § Slice order; the letter convention is § Planning the next slice.
- **docs/plan/history.md** — one row per closed and deleted slice or planning
  document: what it was, the commit holding its text, the decisions it
  produced.
- **docs/plan/engineering.md** — design notes for work not yet begun, each
  waiting for the slice that needs it. Reference material, not a reading list.
- **docs/plan/future/** — V2 and beyond, one file per version with an
  index: v2.md and direction.md are what § V2 scope is cut from; V3 and later
  are proposed directions, not commitments; the index also holds what is
  deferred past every version so far.

## V2 scope

Scaffolding, filled when the owner scopes V2. **What the table doesn't list
is not in V2**; *Not in V2* means V3 or later (docs/plan/future/). An issue
found once the scope is set enters only when the owner calls it critical.
Row order is not build order.

Decided (owner, 2026-12-25; docs/plan/future/direction.md § Proposed
slices): the `/plan-trip` skill stays supported through V2, the baseline each
new path is measured against; the frontend is a local page for one user.

| Topic | Where | In V2 | Not in V2 | Still open |
|---|---|---|---|---|
| | | | | |

### Milestones

None yet: set with the approved slices, each with its checklist and its
*Done when*.

## V2 acceptance

None yet: what V2 shows at its close, each item met on a recorded run or a
named test, set with the scope.
