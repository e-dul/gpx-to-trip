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
- **docs/specification/index.md §6 Open questions** — what is unsettled, and §5 for
  which assumptions a slice would be resting on.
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
  belongs in the regression set (docs/plan/slice-9.md § Evaluation and
  agent design), not only in prose.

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
whose findings are the next slice's first register.

**A consolidation slice after every two or three feature slices** (owner,
2026-11-14, from slice 7g): it changes no product behaviour, reads
`tests/repo/test_doc_budget.py`'s warnings, empties and deletes the closed slice
files into docs/plan/history.md, and re-measures the planning load. 7g was the
first; docs/plan/slice-8c.md is the second, docs/plan/slice-9c.md the
third. **Its *Done when* is the one exception to the request-level outcome
above** (owner, 2026-11-20): a consolidation serves no request, so it holds
the load re-measured against the previous consolidation's figures, each growth
named with its reason, and no behaviour changed — the suite and the offline
replays pass as before.

A slice that has to run between two that already have files takes a letter
rather than a number — `6a` runs after 6 and before 7. The numbers are cited
from docs/specification/, docs/plan/engineering.md, docs/plan/future.md and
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
8c  dev load, planning load, then code structure           part 1 designed
    └── 9   the benchmark, regression coverage, testing methods
        └── 9a  V1 refocused: multi-day decided, the rest cut   draft
            └── 9b  research spends on what the day turns on  placeholder
                └── 9c  the third consolidation             placeholder
            └── 10  multi-day, the overnight area            placeholder
                └── 11  the report emitted by code           placeholder
                    └── 12  the demo: viewer and recording   placeholder
```

- **8d ran before 8c** (owner, 2026-11-19) and closed 2026-11-20, so 8c's
  triage of docs/plan/engineering.md decides the stop-placement notes against
  8d built, and its moves break no pointer 8d's design rested on.
- **9a decides whether V1 is multi-day, before slice 10 is built** (owner,
  2026-11-16). It is a planning slice: it restates the finish line against
  § V1 demonstration acceptance, classifies every open item as V1 or later,
  and rewrites this order to the V1 path, so scope stops growing faster than
  V1 closes. docs/plan/slice-9a.md.

The slice's file is then started with: what it is for, the tasks in the order
that makes each next one safe, what it deliberately leaves out, and the
done-conditions as things observable in the closed run. It is a brief written
as the work starts, not a design to be finished or approved first — a slice is
defined by a command to run and an outcome to observe, and the file records
what that turned out to be.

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
  `command` on an unrecognised flag; 4 is built for a single day, and
  multi-day, overnight areas and a report emitted by code are what is left of
  it; 5 is exercised on single days; 6 onward is not started.

### Where the rest of the plan lives

- **`docs/plan/slice-<n>.md`** — one file per slice: what it is for, the
  tasks, the decisions it settled, and what it hands the next one. Its status
  is § Slice order; the letter convention is § Planning the next slice.
- **docs/plan/history.md** — one row per closed and deleted slice or planning
  document: what it was, the commit holding its text, the decisions it
  produced.
- **docs/plan/engineering.md** — design notes for work not yet begun, each
  waiting for the slice that needs it. Reference material, not a reading list.
- **docs/plan/future.md** — V1.1 and beyond, and the engineering notes no
  slice before V1 needs. Proposed directions, not commitments.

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
sketched and the direction recorded in docs/specification/index.md §4.6; the sketch is
retired, and its one unbuilt design, the audit agent, is docs/plan/slice-11.md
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

- [x] Read Anthropic — Writing effective tools for agents. Already checked off
      in 3.1; the duplicate is bookkeeping, not a second reading.
- [ ] Review tool names, descriptions, inputs, outputs, and error messages. Not
      done as a pass. Individual fixes have landed where a run exposed one,
      which is not the same as having reviewed the surface.
- [x] **A response can be read without reprocessing it.** `--field <path>`,
      repeatable, on every subcommand, narrowing `data` and leaving the
      envelope's other four keys alone (D-02e). Registered once in `cli` for
      every subcommand a module registered, so a new command gets it by
      existing. slice 7a (docs/plan/history.md) task 6; the measurement that chose this
      over a text renderer or a narrower default is in that task.
- [x] Settle the subcommand naming convention: **verb-first, kept** (owner,
      2026-11-20). 24 subcommands, all verb-first; a rename would touch the
      skill, the procedure and every recorded run's event names.
- [ ] Make `command` in the envelope report the subcommand on every path,
      including argparse failures (D-02 promises one vocabulary). Mostly true
      now: a missing positional and a bad argument type both report the
      subcommand. One path remains — an **unrecognized flag** reports
      `gpx-to-trip`, because argparse rejects it before the subparser is
      resolved (still so, checked 2026-11-20). An unknown subcommand reporting
      `gpx-to-trip` is correct, since there is none. Slice 8c 1.6.
- [x] Cap or summarise `segment_point_counts`, and label truncated
      collections as truncated.
- [x] Let `evaluate-day` take the track and a span rather than distance and
      ascent copied from `inspect-route` (D-02c). The command is retired since
      (D-61); a day is built from the track by `propose-stages`.
- [x] Extend the milestone 2 tests to cover any changed interface. Every
      interface changed so far carries tests: `evaluate-day` from a track
      (D-02c), the truncated collections, `FetchResult` and the cache flags,
      and the chunk spans.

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

- [x] ~~`read-request`~~ — replaced by `save-request`, which validates the
      request the agent drafted from the rider's words into a numbered
      `RequestRecord`, every value saying whose it is (D-42, D-69), and by
      `schema --model` for its shape.
- [x] An elevation profile from `inspect-route`: ascent and descent per bin
      along the route, the full resolution saved as a run artifact and a coarse
      summary in the response (D-02d, D-09). Required by R-07 — a stage
      boundary cannot trade distance against climbing from a route total.
- [x] ~~`locate-on-route`~~ — not needed. A researched place must be one the
      run discovered, which already carries its position (D-37); a place the
      rider names is positioned by `resolve-stops` (§3.1); a detour is twice
      the straight-line offset (D-49).
- [x] `find-places-along-route` — the cheap discovery pass (D-10): candidate
      overnight, water, food, supplies, attraction, rest, and toilet places
      near the track with their positions along it and the service gaps between
      them, from OpenStreetMap through Overpass (D-11).
- [x] `propose-stages` — stage variants for the whole route, each day carrying
      its stops and schedule, every variant returned (D-57, D-58); the agent
      records its choice with `select-variant` (D-59). Exercised on single days
      only.
- [x] A break's position read against what is near it — each rule-placed
      break's best stretch within reach of its mark, a rider's stop read
      against its purpose, and the agent's `move` in §6. It reports; no rule
      moves a stop (D-31). Built by slice 7b (docs/plan/history.md) as D-65.
- [x] `save-worker-result` — validate a worker's output against the
      `WorkerResult` model and write it into the run. Workers writing raw
      JSON would bypass the model boundary the architecture requires.
      Brought forward with the first delegation. It refuses a result whose
      citations do not resolve, warns about a candidate carrying no source,
      and treats an empty result as information rather than a defect — the
      warning is reserved for an empty result that explains nothing, which a
      reader cannot tell from research that never ran.
- [x] `save-plan` — validate and persist a `Plan`, and write a new version
      rather than overwriting one (R-06; milestone 5 exercises corrections).
      Brought forward from this milestone: the first spine run showed the plan
      was hand-written, so the model was enforced only by `validate-plan` after
      the fact (D-13).
- [ ] `render-report` — produce the readable report from a saved plan,
      including the source register, the experimental notice, and the
      verification checklist. These must be emitted by code so they cannot
      be omitted or paraphrased away. **Partly:** `save-report` writes the
      notice and the section skeleton (`report.SECTIONS`) and warns on an
      unvalidated plan (D-66); the register, the checklist and the day table
      are still `TO WRITE` markers the agent fills. Slice 11
      (docs/plan/slice-11.md).
- [ ] A report that reads as the rider's document, not the planner's. The
      first spine run's report carries every §9 obligation and still reads as
      developer output: check codes, requirement ids, and run-relative paths on
      the page a rider takes on the ride. Two parts, and the template is what
      makes it repeatable rather than a matter of who wrote it:
      - [ ] Settle the register the report is written in — what a rider is
            shown about provenance, and in what words, given that the
            distinction between measured, estimated and unverified is the one
            thing the project cannot drop (§9, docs/specification/index.md §2).
      - [ ] A report template `render-report` fills, so two runs produce
            comparably structured reports and no obligation depends on the
            agent remembering it. The template is what carries §9's four
            obligations — the notice, the source register, the preparation and
            verification checklist, and the provenance class on each statement
            (D-16). None of them is then the agent's to drop.
      Slice 11.
- [ ] An audit pass over the finished plan and report, from the rider's point
      of view: does this read as a trip someone would ride, and does the report
      say what it needs to say to be acted on. Judgement, so it is a delegated
      pass rather than a check — a check can confirm the template was filled,
      not that it communicates (D-16). Pairs with the §7 whole-trip review. The
      design is docs/plan/slice-11.md § *The audit agent*, which carries
      both passes, the bound on the second, where an assessment would be
      persisted, and the procedure sign-off it waits on. Slice 11, possibly
      its own.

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
- [x] Give every riding day an explicit start time and a time budget that
      includes visits, meals, other stops, and buffer (R-03; D-38–D-40, D-60).
- [ ] Keep overnight suggestions area-based (R-04). Nothing proposes an
      overnight area since `propose-areas` was retired (D-61); single-day runs
      have not needed one. Slice 10.
- [x] Make proposed detours from the supplied track explicit (R-01): a stop's
      reach cost and detour, twice the offset (D-31, D-49).
- [x] Validate the assembled plan and its recorded constraints using code,
      and surface violations instead of relaxing them (R-02). `validate-plan`,
      its verdict bound to the plan version (D-66).
- [x] Link researched claims in the report to saved source records (R-05;
      D-37, D-41, `claims_verified_or_leads`).
- [x] Handle clarification when the request is underspecified: §1 drafts the
      request from the rider's words (D-42), §4.1 asks before research (D-67,
      experimental).
- [ ] Include the experimental notice and user-verification checklist. The
      notice is emitted by code; the checklist is written by the agent (4.1,
      `render-report`). Slice 11.
- [x] Support daily GPX exports for the selected stage boundaries.

- [x] Trade distance against climbing when proposing stages, and record the
      reason with the boundary (R-07): `boundary_reason`, checked by
      `off_preferred_days_give_a_reason`.
- [x] Settle the research budget for procedure §5: a bar per claim with a cap
      on cost (D-29), A-17's 40 retrievals, pre-allocated per topic and checked
      against the spend (D-36), one budget across a run's plans (D-64).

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
worker delegation to a complete multi-day plan, validated in code, with
sources and a readable report. Every calculation, persistence step, and
report section in that path runs through a tested tool, not model prose.
Whether V1 keeps the multi-day clause is slice 9a's to decide, and this
condition with it.

## 5. Exercise the V1 scenario

Use one manageable example trip. Avoid designing a large evaluation suite
before the basic workflow works.

"One trip" bounds the suite, not the evidence. A second single-day route was
slice 8's work (docs/plan/history.md), because every constant in the project
was fitted to one track; its verdicts are docs/plan/slice-9.md § *What slice
8's second route judged*. The correction clause below was exercised there, the
first run a rider drove on a route the figures were not tuned for.

Single-day runs (slices 8 to 8d, both routes) have exercised what does not
need a second day; the rest waits on the slice named.

- [x] Run a complete planning scenario using live research. Single day.
- [x] Inspect worker outputs and source references. Single day.
- [x] Check that every riding day has an explicit start time (R-03).
- [ ] Check that overnight suggestions are areas, not accommodation offers.
      Slice 10.
- [x] Check that timing calculations include stops and buffer (D-38–D-40).
- [x] Check that unresolved facts and constraints remain visible. Single day.
- [ ] Exercise one correction:
      "Keep the overnight area, start Day 2 at 10:00, add this attraction,
      and stay within the daily time limit." Single-day corrections ran in
      slices 8 to 8d; this one needs a second day. Slice 10.
- [ ] Save a new plan version and show the changes or remaining conflict.
      Versions are saved (R-06); showing what changed between two is
      docs/plan/future.md § Runs compared and grouped.
- [ ] Exercise one failed research/tool call and return an honest partial
      result or actionable error. Not exercised deliberately.
- [ ] Add a small regression check for the demonstration's critical outputs.
      Slice 9.

Use recorded research fixtures for repeatable checks where useful.
Clearly distinguish fixture-based runs from live research.

Done when:
The main scenario and correction work, actual delegation is observable,
and no critical issue prevents demonstrating the result.

## 6. Demo GIF and static run viewer

A plan is a route, places along it, and the gaps between them; those read off a
map in a second and off JSON slowly. The viewer exists to make the demo legible
and, before that, to make a run inspectable while developing — the whole-trip
judgement in procedure §7 is the kind of thing a map answers and a transcript
does not.

### 6.1. Static run viewer

- [ ] Build one static page that renders a run: the track, the places found
      with their categories, the service gaps, the elevation profile, the day
      exports, and the plan once one is saved.
- [ ] Keep it outside the package. It reads a run's saved artifacts and the run
      manifest, imports nothing from `src/`, and writes nothing. Anything it
      can display therefore has to exist in an artifact, which is the same
      boundary D-06c draws for notes.
- [ ] Serve it from a local static file server; no application server, no
      session state, no second interface to the tools.
- [ ] Draw the searched corridor and the service gaps explicitly, and show
      unmeasured elevation as unknown rather than flat. A blank region of a map
      reads as "nothing is there" when it means "nothing was searched", which
      is D-04's rule with more at stake than in text.
- [ ] Attribute OpenStreetMap contributors on the map and respect the tile
      provider's usage policy (ODbL, D-11).
- [ ] Record that tile requests disclose roughly where the route is to the tile
      provider. Acceptable for a page opened locally; a decision to take before
      anything is hosted or a private track is viewed.
- [ ] Add a check that a closed run contains the artifacts the viewer expects,
      so the contract is tested without a browser.

Read-only on purpose. Clicking a candidate set, adjudicating which place a
name meant, or anything else that feeds a choice back into planning is not part
of this milestone, and the deferred "polished UI" is still deferred.

Depends on: the track, places and profile views work on the artifacts that
exist today; the plan and stage views need `save-plan` and `propose-stages`
from milestone 4.1.

### 6.2. The recording

- [ ] Choose a short, representative scenario.
- [ ] Prepare a clean run with public-safe input and output.
- [ ] Capture the request, worker delegation, validation, and final report.
- [ ] Show the viewer beside the terminal, so the result is visible as a route
      and not only as output.
- [ ] Include a brief correction if it remains readable.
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
- [ ] A coordinator delegates to at least two focused research workers.
- [ ] Route and schedule calculations use deterministic tools.
- [ ] Daily start times and overnight areas appear in the result.
- [ ] Material researched claims retain source references.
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

**Slice 8c is active**, the second consolidation (docs/plan/slice-8c.md), in
its three parts: a development session lighter and the documents (its
engineering.md triage done 2026-11-20), then a planning and research session
lighter, then the code structure. Its § *Checks for the next test run* holds
what slice 8d's closing run left unexercised. The closed slices, last 8d on
2026-11-20, are docs/plan/history.md.

**Where findings live.** A finding goes to the slice that fixes it
(docs/documentation.md § How a document stays current), not here.
