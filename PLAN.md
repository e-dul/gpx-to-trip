# Development plan

## Goal

Build a working multi-agent V1 workflow that turns one GPX track and
explicit preferences into a proposed cycling itinerary.

Prioritise a demonstrable end-to-end workflow over architecture completeness,
planning quality, or polished presentation.

V1 does not have to be perfect. It must make its limitations visible and
must not invent facts, hide constraint violations, or claim verification
that did not happen.

## Working approach

- Work on one milestone at a time.
- Keep tasks small enough to implement and exercise in a focused session.
- Use the simplest implementation that supports the demonstration.
- Read materials just in time; research should unblock implementation.
- Start with a thin coordinator-and-tools path, then add real delegation.
- A single-agent path is a stepping stone, not the final milestone.
- Use files for persisted state initially unless a concrete need requires more.
- Avoid framework comparisons, abstractions, and infrastructure without
  a demonstrated need.
- Mark tasks complete only after running the relevant check or scenario.

Milestone 3 onward is built in **slices**: one thin path through the whole
procedure, end to end, finishing with a closed run directory someone can open.
A slice is not a layer. It adds one capability across every step it touches
rather than completing one step for every future capability, and it is defined
by a command to run and an outcome to observe — never by a document describing
what it would do. What a slice deliberately leaves out is stated, so a missing
piece is a decision rather than an oversight.

Each slice ends by recording what the run taught in the run's own notes, and
then by writing the part that outlives the run into the slice's file under
docs/plan/ — the run directory is not tracked. A lesson reaches
docs/trip-planning/lessons.md only when a person promotes it.

### V1 scope

Decided by the owner, 2026-11-22.

**What this table doesn't list is not in V1.** An issue found before V1 closes
enters only when the owner calls it critical, and is then added here. Row
order is not build order. *Not in V1* means V2.

| Topic | Where | In V1 | Not in V1 | Still open |
|---|---|---|---|---|
| Stabilization | 8e, closed 2026-11-23 | tasks 1–19 (19, a closed run takes no write: added as critical) | | |
| 8e's open findings | 9d, closed 2026-12-03 | its local fixes, and the rules it holds to design first | | |
| Testing | 9, closed 2026-11-27; 10a | tasks 1–10 and 3a, at the depth each states: delivered or draft; 10a's multi-day levels and fixes | refinement, more cases, larger labelled set | |
| Research | 9b, closed 2026-12-07 | tasks 1–17 and 20 (18 dropped, 19 to future/v3.md) | research as a list of small tasks (future/v2.md) | |
| Consolidation | 9c | tasks 1–17 as triaged 2026-12-07: the registers, the layers, the load, the text fixes of the review of the planning-rule notes, and the findings of 9d and 9b placed there | the review's structural notes, the step files split by reader (future/v2.md) | the stop and place outlook and pyreverse, deferred to 10b |
| Run cost | 9e, closed 2026-11-30 | C-1 session load, C-2 number of calls, the report written by code, and small fixes that reduce them | other small fixes, CLI interface review; cheaper models and more delegation (future/v2.md); a worker's writing (C-3) and research spent where the day turns, slice 9b's | |
| Discovery defaults | 9b, closed 2026-12-07 | minor kinds kept on demand, two name filters, rider told | | |
| Multi-day stages | 10 | select a variant and plan stops over its days: MD-1, MD-2, MD-5, one driven 3-day run | loop track, position relative to a day, time near the overnight area | how far the split fix goes |
| Multi-day research | 10 | research for each day, cap per day: MD-3, MD-4 | | the cap's figures |
| Overnight area | 10 | area's name and source | rest of MD-7, MD-8 | |
| Correction | 10 | the day-2 correction, limited, known issues stated, with an example request | more stability, diff between plan versions | whether a locked day end holds (MD-6) |
| Multi-day tests | 10 | one scenario | more scenarios | |
| Report | 11 | complete MD report from a content core: map, timeline, short catalogue, source register, checklist, provenance classes as a legend plus exceptions; the agent's cuts and reasoning applied before rendering; no internal paths, ids or codes | wording, rewording one generated entry, audit of the agent's edits, PDF | |
| HTML views | 12 | second renderer on the same core: rider page, separate dev page | basemap, interactivity | design, refined from the 2026-11-22 prototype |
| Recording | 13 | multi-day run with a correction shown on the rider page, static example report in MD | a failed call shown | |
| Documentation | every slice; milestone 7 in 13 | updated in each slice, final check before publishing as slice 13's last task | | |

### Planning the next slice

Six registers hold the candidates, and they are the whole of what designing a
slice needs to read:

- **the previous slice's file, § What the run exposed** — defects the last run
  found, each naming where it has to land. The most load-bearing input,
  because it is measured rather than anticipated.
- **docs/trip-planning/lessons.md** — any lesson marked `Open`, which is a
  decision nobody has made yet.
- **docs/plan/engineering.md** — design notes waiting for the slice that needs
  them. A note here is a candidate, not a commitment.
- **docs/specification/index.md §5** — the assumptions a slice would be
  resting on, each Provisional one with what would revise it.
- **Milestones 1–7 below** — what the checklists still have unticked.
- **What a human-driven pass found** — the project owner planning a trip by
  hand against this procedure, and the scenarios that pass suggests. The
  first two are pass 1 (docs/plan/history.md) and pass 2 (docs/plan/history.md). They outrank
  every register above them for the same reason the previous slice's run
  does: they are observed rather than anticipated, and they are the only
  register that can tell a plan that passes every check from a plan a rider
  would use. Six agent-run slices over one track have stopped telling us
  much — the sixth produced a plan of much the same quality as the fifth —
  so this is where the next evidence comes from. A scenario it yields
  belongs in the regression set (docs/development/testing/ § 6, *The
  workflow regression*), not only in prose.

A candidate becomes the next slice by being one thin path through the whole
procedure that ends in a closed run directory. **Its *Done when* holds at least
one outcome about the request**, observable in the closed run — what the rider
asked for is in the plan, or named as not served — and never only
`validate-plan` at exit 0, which checks the plan against itself. Prefer the one that removes a
*fault class* over the one that removes an inconvenience, and the one whose
premise some run has already demonstrated over the one that sounds necessary.

**Small, and ending in a run** (owner, 2026-11-13). 7e was the exception — a
restructure of §3.1 to §6 — and a major refactor may be another. Otherwise a
slice is small enough to end in a test run the owner or the agent drives,
whose findings are the next slice's first register: the run is reviewed with
the `review-run` skill (.claude/skills/review-run/), its findings marked for
triage.

**A consolidation slice after every two or three feature slices** (owner,
2026-11-14, from slice 7g): it changes no product behaviour, reads
`tests/repo/test_doc_budget.py`'s warnings, empties and deletes the closed slice
files into docs/plan/history.md, and re-measures the planning load. 7g was the
first; 8c the second, 9c the third (docs/plan/history.md). **Its *Done when* is the one exception to the request-level outcome
above** (owner, 2026-11-20): a consolidation serves no request, so it holds
the load re-measured against the previous consolidation's figures, each growth
named with its reason, and no behaviour changed — the suite and the offline
replays pass as before.

A slice that has to run between two that already have files takes a letter
rather than a number — `6a` runs after 6 and before 7. The numbers are cited
from docs/specification/, docs/plan/engineering.md, docs/plan/future/ and
the slice files themselves, so renumbering to keep the digits in order would
rewrite twenty references and buy nothing. **A letter is not always after the
whole of its number**: 7a to 7g ran inside slice 7, between its measurement
half and the build half they replaced, which the convention alone does not
say. § Slice order is the sequence; § Next action is
the state of the active one.

### Slice order

**The one statement of the sequence.** A slice file names its own neighbours
and cites this list rather than restating it. Closed slices leave it: the ones
deleted are in docs/plan/history.md.

```
10  multi-day, the overnight area                    rules decided, not designed
├── 10a multi-day test coverage, test fixes          placeholder
├── 10b the package's structure                      placeholder
└── 11  the report: content core, MD, map            placeholder
    └── 11a stabilization and improvements           placeholder
        └── 12  HTML views                           placeholder
            └── 13  the recording                    placeholder
```

- **One after another to 10** (owner, 2026-11-27): the cost first (9e,
  closed), so that the fixes after it run on the cheaper workflow and its
  figures are their baseline; 9d's fixes under slice 9's regression (9d,
  closed); 9b's discovery change (closed)
  re-records every scenario's recordings (a new query text misses every
  recording, D-100), so it comes after the fixes; 9c consolidates the three
  before multi-day. 10b after 10a (owner, 2026-11-30): the restructuring
  runs under 10a's multi-day tests, and slice 11 builds on its layout.
- **9f before 10** (owner, 2026-12-09): the procedure and the skill handle
  multi-day transparently before any multi-day code, and are checked against
  each other; most of slice 10's questions are answered there first.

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

## Orientation

Read this section and § Next action. Everything else in this file is the
milestone checklists; the working detail lives in docs/plan/, read when the
work reaches it. How a note leaves this file, and why a measurement is copied
out of a run before it is cited, is docs/documentation.md § How a document
stays current.

- **§ Next action** — the active slice in one paragraph, and where its
  detail is. § Planning the next slice above is what to read when there is no
  active slice yet.
- **Milestones 1–7** — the checklists. 1 to 3 are complete but for §3.5's
  interface review; 4 is built for a single day, and multi-day, overnight
  areas and a report emitted by code are what is left of it; 5 is exercised on
  single days; 6 onward is not started. Ticked items trimmed: text at 98c962e.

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
  index: what no slice before V1 needs. Proposed directions, not commitments.

Deferred, and the reason this file still carries some inventory in prose: a
`cache ls` / `runs ls` subcommand returning the usual JSON envelope, so the
cache and run inventory is derived instead of transcribed. Until it exists,
that inventory is in the slice file that produced it.

## 1. Repository setup — complete

Done when:
A fresh checkout can install dependencies and run a minimal test.
The example input is safe to publish.

## 2. Minimal route and artifact tools — complete

Done when:
The tools can process the example input, save structured results, and
report basic constraint violations without an LLM.

## 3. Implementation research and first runtime experiment

Goal:
Learn enough to build a working Claude Code workflow using a planning skill,
focused subagents, Python tools, and persisted artifacts.

Depends on milestone 2: the deterministic tools already exist, so this stage
connects them rather than building them.

Research should unblock implementation, not become an exhaustive survey.
Read and build incrementally.

### 3.1–3.4 — complete

The coordinator, the research workers and the deterministic tools were
sketched and the direction recorded in docs/development/architecture.md § Runtime evolution; the sketch is
retired, and its one unbuilt design, the audit agent, is docs/plan/future/v2.md
§ *The audit agent*. `.claude/skills/plan-trip/SKILL.md` walks every step,
§0 to §10. Two topic workers (`research-sights`, `research-services`, slice 6,
docs/plan/history.md) run in one step against pre-allocated quotas (D-36),
their results merged on the OSM reference (D-37); `save-worker-result` is the
only way a worker's output enters a run. Sequential execution is acceptable:
nothing builds scheduling, a fan-out abstraction or a dependency graph.

References, still current:

- [Anthropic — Building effective agents](https://www.anthropic.com/research/building-effective-agents)
  (December 2024; for the workflow-versus-agent patterns, the tooling it
  describes has changed)
- [Anthropic — Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- [Anthropic — Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents)
- [Claude Code — Extend Claude Code](https://code.claude.com/docs/en/features-overview)
- [Claude Code — Skills](https://code.claude.com/docs/en/skills)
- [Claude Code — Create custom subagents](https://code.claude.com/docs/en/sub-agents)
- [Claude Code — How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)

### 3.5. Improve tool interfaces

- [ ] **V2:** review tool names, descriptions, inputs, outputs, and error
      messages. Not done as a pass. Individual fixes have landed where a run
      exposed one, which is not the same as having reviewed the surface.

Subcommand names are verb-first, kept (owner, 2026-11-20).

Reference:

- [Anthropic — Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents)

Done when:
A planning skill processes the example route through a Python tool,
delegates real research to two focused subagents, and saves a combined
result with source references and visible uncertainties.

This is a runtime skeleton, not completion of the V1 planning features.

Status: every clause holds since slice 6 (docs/plan/history.md) added the
second worker. What is left of the milestone is §3.5's interface pass, which
blocks nothing.

## 4. Complete the planning workflow

Milestone 3 produces the runtime skeleton — entry point, two real workers,
a combined saved result. This milestone turns that skeleton into a plan that
satisfies the behavioral requirements in docs/specification/index.md §3.

Target structure:

Coordinator
├── Attractions research worker
├── Overnight-area and resupply research worker
└── Deterministic route, schedule, validation, and export tools

### 4.1. Tools this milestone needs

Each of these belongs in deterministic code rather than in model output:

- [ ] `save-report` — produce the readable report from a saved plan,
      including the source register, the experimental notice, and the
      verification checklist. These must be emitted by code so they cannot
      be omitted or paraphrased away. **Partly:** `save-report` writes the
      notice and the section skeleton (`constants.result.SECTIONS`) and warns on an
      unvalidated plan (D-66); the register, the checklist and the day table
      are still `TO WRITE` markers the agent fills. Slice 11
      (docs/plan/slice-11.md).
- [ ] A report that reads as the rider's document, not the planner's. The
      first spine run's report carries every §9 obligation and still reads as
      developer output: check codes, requirement ids, and run-relative paths on
      the page a rider takes on the ride. Two parts, and the template is what
      makes it repeatable rather than a matter of who wrote it:
      - [ ] **V2:** settle the register the report is written in — in what
            words a rider is shown provenance, given that the distinction
            between measured, estimated and unverified is the one thing the
            project cannot drop (§9, docs/specification/index.md §2). Its
            form is V1 and decided: a legend plus exceptions (slice 11).
      - [ ] a content core `save-report` renders from, so two runs produce
            comparably structured reports and no obligation depends on the
            agent remembering it. It carries §9's four obligations — the
            notice, the source register, the preparation and verification
            checklist, and the provenance class on each statement (D-16), the
            last as a legend plus exceptions. The agent's cuts and reasoning
            are applied before rendering, so none of the four is the agent's
            to drop.
      Slice 11.
- [ ] **V2:** an audit pass over the finished plan and report, from the
      rider's point of view: does this read as a trip someone would ride, and
      does the report say what it needs to say to be acted on. Judgement, so it is a delegated
      pass rather than a check — a check can confirm the template was filled,
      not that it communicates (D-16). Pairs with the §7 whole-trip review. The
      design is docs/plan/future/v2.md § *The audit agent*, which carries
      both passes, the bound on the second, where an assessment would be
      persisted, and the procedure sign-off it waits on.

Keep each one small and in the existing response envelope (D-02). Do not add
tools beyond what the workflow below actually calls.

Tools that can return an unbounded collection write the artifact into the run
directory and return a path with a bounded summary, as `export-days` does
(D-02b).

### 4.2. Workflow behavior

- [ ] Propose stage boundaries for the whole route, not a single day. Built
      (D-57) and run on single days only; a multi-day run has not been made.
      docs/plan/engineering.md § *Multi-day: what to settle before it is built*
      is to be read first. Slice 10.
- [ ] Keep overnight suggestions area-based (R-04). `propose-stages` proposes
      the areas; no run has needed one. Slice 10.
- [ ] Include the experimental notice and user-verification checklist. The
      notice is emitted by code; the checklist is written by the agent (4.1,
      `save-report`). Slice 11.

Nothing blocks the rest: detour cost is D-49's, candidate overnight areas come
from the discovery pass (D-10, D-11), and the elevation profile the proposal
reasons over exists.

Real delegation is required:
Workers must execute bounded tasks in separate agent contexts.
Do not simulate delegation with role-labelled sections in one response.

Sequential worker execution is acceptable initially. Parallel execution,
automatic retries, and sophisticated recovery are optional.

Done when:
One command or prompt runs the example from GPX and request through actual
worker delegation to a complete multi-day plan, basic and with its limits
stated (§ V1 scope), validated in code, with sources and a readable report.
Every calculation and persistence step in that path runs through a tested
tool, and so do the report's notice, day table, source register and checklist.
The report's other prose is the agent's in V1.

## 5. Exercise the V1 scenario

Use one manageable example trip. Avoid designing a large evaluation suite
before the basic workflow works.

"One trip" bounds the suite, not the evidence. A second single-day route was
slice 8's work (docs/plan/history.md), because every constant in the project
was fitted to one track; its verdicts are in slice 9's verdict table
(docs/plan/history.md names the commit holding it). The correction clause below was exercised there, the
first run a rider drove on a route the figures were not tuned for.

Single-day runs (slices 8 to 8d, both routes) have exercised what does not
need a second day, and on single days only: live research, worker outputs and
sources, start times, timing, visible unknowns. The rest waits on the slice
named.

- [ ] Check that overnight suggestions are areas, not accommodation offers.
      Slice 10.
- [ ] Exercise one correction:
      "Keep the overnight area, start Day 2 at 10:00, add this attraction,
      and stay within the daily time limit." Single-day corrections ran in
      slices 8 to 8d; this one needs a second day. Slice 10.
- [ ] Save a new plan version, the agent stating what changed and any
      remaining conflict (D-95). Versions are saved (R-06). **V2:** code
      comparing two, docs/plan/future/v3.md § Runs compared and grouped.
- [ ] Exercise one failed research/tool call and return an honest partial
      result or actionable error. Exercised offline: the fault scenarios of
      testing § 6 (discovery, research, nothing retrieved); not yet in a live
      run.
- [x] Add a small regression check for the demonstration's critical outputs.
      The L1 workflow regression and the shared graders (testing § 4, § 6).

Use recorded research fixtures for repeatable checks where useful.
Clearly distinguish fixture-based runs from live research.

Done when:
The main scenario and correction work, actual delegation is observable,
and no critical issue prevents demonstrating the result.

## 6. HTML views and demo GIF

A plan is a route, places along it, and the gaps between them; those read off a
map in a second and off JSON slowly. The views exist to make the demo legible
and, before that, to make a run inspectable while developing — the whole-trip
judgement in procedure §7 is the kind of thing a map answers and a transcript
does not.

### 6.1. HTML views

Slice 12 (docs/plan/slice-12.md), on slice 11's content core and map.

- [ ] Render the rider page from the same content as the MD report, the
      agent's edits already applied: never by converting or parsing the MD.
- [ ] Render a separate dev page of a run's intermediate data: the track, the
      places found with their categories, the service gaps, the elevation
      profile, the variants, the saved versions and the day exports. No id or
      path of it reaches the rider page.
- [ ] Both are written by the package and open as a file: no server, no
      script that recomputes a figure, no second interface to the tools, and
      no write to a plan. Anything shown comes from an artifact, the boundary
      D-06c draws for notes.
- [ ] Draw the searched corridor and the service gaps explicitly, and show
      where elevation was not measured, which the model counts flat (D-09).
      A blank region of a map reads as "nothing is there" when it means
      "nothing was searched", which is D-04's rule with more at stake than in
      text.
- [ ] Attribute OpenStreetMap contributors (ODbL, D-11). The map is offline
      SVG with no tiles, so opening a page discloses no location; a basemap is
      V2.
- [ ] Test both renderers offline over a fixture run, without a browser.

Read-only on purpose. Clicking a candidate set, adjudicating which place a
name meant, or anything else that feeds a choice back into planning is not part
of this milestone, and the deferred "polished UI" is still deferred.

### 6.2. The recording

Slice 13 (docs/plan/slice-13.md).

- [ ] Choose a short, representative scenario.
- [ ] Prepare a clean run with public-safe input and output.
- [ ] Capture the request, worker delegation, validation, and final report.
- [ ] Show the rider page beside the terminal, so the result is visible as a
      route and not only as output.
- [ ] Include the correction, kept brief (§ V1 scope).
- [ ] Remove secrets and sensitive information from the recording.
- [ ] Label edited or accelerated playback.
- [ ] Add the GIF to the README with the exact command or prompt used.
- [ ] Include a static example report so the GIF is not the only way to
      inspect the result.

Done when:
A visitor can quickly understand what the project does and see evidence
that the multi-agent workflow actually runs, and a run can be inspected on a
map without a browser test being required to prove it works.

## 7. Documentation update and publication check

Updated in every slice. The final check is slice 13's last task (owner,
2026-11-22).

- [ ] Update README.md to distinguish working features from planned ones.
- [ ] Document installation, credentials, required tools, and the demo command.
- [ ] Describe the coordinator, workers, and deterministic tools briefly.
- [ ] List the external services and development materials actually used.
- [ ] Explain generated files and how to inspect a run.
- [ ] Record known limitations and manual verification requirements.
- [ ] Update the operating procedure to match implemented behavior.
- [ ] Verify setup instructions from a clean environment.
- [ ] Review repository history and tracked files for secrets and private data.
- [ ] Confirm third-party attribution and redistribution requirements.
- [ ] Remove stale instructions and mark this milestone's remaining work.

Done when:
Someone else can understand the project, reproduce the example with their
own credentials, and recognise its limitations.

## V1 demonstration acceptance

- [ ] One GPX and explicit preferences produce a saved proposed itinerary.
- [x] A coordinator delegates to at least two focused research workers.
      `20261121T184954Z-single-day-alt`: both delegated, both returned.
- [x] Route and schedule calculations use deterministic tools.
      `20261123T204155Z-single-day`: every figure from a tool, plan v1 at exit 0.
- [ ] Daily start times and overnight areas appear in the result.
- [x] Material researched claims retain source references.
      `20261123T204155Z-single-day`: `claims_verified_or_leads` and
      `source_ids_resolve` pass on plan v1.
- [ ] The report includes the experimental notice and verification tasks.
- [ ] One correction preserves a locked decision or exposes a conflict.
- [ ] Incomplete research does not become fabricated certainty.
- [ ] README instructions and the demo reflect the working implementation.

## Explicitly deferred

- Comprehensive route-access and rideability verification.
- Global optimisation and sophisticated stage selection.
- Specific accommodation offers, pricing, and booking.
- Advanced opening-hour and arrival-window checks.
- Rest days, feedback memory, weather, and report refresh.
- Multiple tracks, transport, and group planning.
- A polished UI.
- Broad provider portability or multiple orchestration frameworks.
- Production-grade recovery, deployment, and observability.
- A formal architecture model beyond docs/development/architecture.md (slice 8c), and a
  large evaluation framework.

## Next action

**Slice 9c closed on 2026-12-09** (package 0.57.0), the third
consolidation with 9b's findings: the registers triaged, the layers enforced
and the large modules split, short responses by default, the buffer stated
as the rider's to change, the room's question with priced places. It closed
on the owner's driven run on route 1 (`20261209T160114Z-single-day`), and
its review's findings went to slices 10, 11, 11a and docs/plan/future/
(docs/plan/history.md).

**Slice 9f closed on 2026-12-11** (procedure 1.10v, no code): the procedure
and the skill drawn and aligned on one day (docs/development/workflow/), the
multi-day flow walked through the procedure and written as its rules (D-103
to D-109: the rider pins the split by its overnight areas, the outline, a
day's own limits, the days in order, the evening at an area, §7 on code's
figures, research as one store for the trip), and the skill's multi-day
target drawn with the code's gaps. **Next: slice 10** (docs/plan/slice-10.md),
multi-day and the overnight area, restated to stand alone, its *Done when*
and V1 scope agreed.

**Where findings live.** A finding goes to the slice that fixes it
(docs/documentation.md § How a document stays current), not here.
