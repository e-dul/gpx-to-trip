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

Each slice ends by recording what the run taught in the run's own notes. A
lesson reaches docs/trip-planning/lessons.md only when a person promotes it.

## 1. Repository setup

- [x] Add README.md, LICENSE, AGENTS.md, and this plan.
- [x] Add the latest executive summary under docs/.
- [x] Add docs/trip-planning/procedure.md.
- [x] Establish the Python package and dependency management.
- [x] Add a minimal test setup.
- [x] Ignore credentials, private inputs, caches, and generated runs.
- [x] Add public-safe GPX examples.
- [x] Add a small example request with explicit preferences and start times.
- [x] Add a thin CLAUDE.md referencing shared development instructions,
      if Claude Code is the initial harness.

Done when:
A fresh checkout can install dependencies and run a minimal test.
The example input is safe to publish.

## 2. Minimal route and artifact tools

- [x] Parse the example GPX and expose a structured route summary.
- [x] Calculate distance and available elevation statistics in code.
- [x] Report missing or problematic input data.
- [x] Define minimal request, plan, source, and worker-result models.
- [x] Save outputs in a separate directory for each run.
- [x] Add basic constraint and schedule calculations.
- [x] Add focused tests for the deterministic operations.
- [x] Record every tool call in the run's event log, with its arguments,
      duration, response size, and outcome (D-06a).
- [x] Give a run working notes and a deliberate open/closed status (D-06b).
- [x] Check that the riding days chain into one journey, not only that each
      day is sound (R-01).

Keep models and tools small. Do not implement a general routing platform
or comprehensive itinerary optimiser.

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

### 3.1. Understand the approach

- [x] Read Anthropic — Building effective agents (for the patterns; the tooling
      it describes is outdated).
- [x] Read Anthropic — Effective context engineering for AI agents.
- [x] Read Anthropic — Writing effective tools for agents.
- [x] Read Claude Code — Extend Claude Code.
- [x] Sketch the coordinator, research workers, and deterministic tools.
      docs/trip-planning/runtime-sketch.md, now being retired: what has been
      built is specified under Key decisions, and the file records what was
      predicted and where that diverged.
- [x] Record the initial direction in docs/specification.md.

References:

- [Anthropic — Building effective agents](https://www.anthropic.com/research/building-effective-agents)
  (December 2024; the post now carries a notice that much of the tooling
  landscape it describes has changed. The workflow-versus-agent patterns still
  hold, so keep it for those and take current practice from the two posts
  below.)
- [Anthropic — Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- [Anthropic — Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents)
- [Claude Code — Extend Claude Code](https://code.claude.com/docs/en/features-overview)

### 3.2. Create the planning entry point

- [ ] Read Claude Code — Skills.
- [x] Create .claude/skills/plan-trip/SKILL.md.
- [x] Have the skill load the shared trip-planning procedure.
- [x] Connect the existing `gpx-to-trip` route-inspection subcommand.
- [x] Run the skill against the public-safe example GPX.
- [x] Save the structured route summary.

The skill walks the spine — procedure §1, §2, §6, §8, §9 — on one track and
one day, with no research and no stage boundary to choose. First run:
`example/request.single-day.json`, closed complete, plan validated at exit 0
with nine of ten checks passing. Two lessons are recorded in that run and
await promotion: a plan with no evidence passes the four source checks
vacuously, and the plan is hand-written because no `save-plan` exists.

Reference:

- [Claude Code — Skills](https://code.claude.com/docs/en/skills)

### 3.3. Exercise real delegation

- [ ] Read Claude Code — Create custom subagents.
- [x] Define one bounded research worker.
- [x] Give it relevant route context, constraints, an output contract,
      and a research budget.
- [ ] Confirm its research tools and permissions are available. Not yet: the
      first delegation ran with no retrieval tools on purpose, to exercise the
      empty-evidence path before adding a live dependency.
- [x] Run a real delegated research task.
- [x] Preserve candidates, original source references, uncertainties,
      and any incomplete research in the saved result.

The worker is `.claude/agents/research-places.md`; `save-worker-result` is the
only way its output enters a run, and it refuses a result whose citations do
not resolve. The first delegation ran deliberately with **no candidate list**,
because place discovery is held back to the next slice: the path worth testing
first is the one where research establishes nothing, since that is where a
worker is most likely to invent a place and nothing downstream could detect it.
It returned zero candidates with its reasons recorded, the day went
provisional, and the report says nothing was looked for rather than that
nothing is there.

Reference:

- [Claude Code — Create custom subagents](https://code.claude.com/docs/en/sub-agents)

### 3.4. Establish the multi-agent skeleton

- [ ] Add the second research worker.
- [ ] Run both workers from the coordinator.
- [ ] Combine their results into a minimal saved proposal and report.
- [ ] Inspect the artifacts manually.
- [ ] Review the run's `events.jsonl` and `notes.md` rather than the
      transcript, and say whether they were enough to diagnose what happened.
- [ ] Record concrete failures and the next implementation tasks.
- [ ] Promote anything the run taught about plan quality into
      docs/trip-planning/lessons.md.

Sequential execution is acceptable.
Do not add parallelism, automatic retries, or another runtime merely
to complete this experiment.

Reference:

- [Claude Code — How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)

### 3.5. Improve tool interfaces

- [ ] Read Anthropic — Writing effective tools for agents.
- [ ] Review tool names, descriptions, inputs, outputs, and error messages.
- [ ] Settle the subcommand naming convention before 4.1 adds six more tools;
      `append-note` and `close-run` follow the existing verb-first names and
      are part of whatever sweep this decides;
      resource-first names group the route, schedule, and artifact families.
- [ ] Make `command` in the envelope report the subcommand on every path,
      including argparse failures (D-02 promises one vocabulary).
- [x] Cap or summarise `segment_point_counts`, and label truncated
      collections as truncated.
- [x] Let `evaluate-day` take the track and a span rather than distance and
      ascent copied from `inspect-route` (D-02c).
- [ ] Improve interfaces based on problems observed during the experiment.
- [ ] Extend the milestone 2 tests to cover any changed interface.

Reference:

- [Anthropic — Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents)

Done when:
A planning skill processes the example route through a Python tool,
delegates real research to two focused subagents, and saves a combined
result with source references and visible uncertainties.

This is a runtime skeleton, not completion of the V1 planning features.

### Deferred reading

Read these when a concrete implementation question makes them relevant:

- Effective harnesses for long-running agents:
  session continuity and handoff artifacts.
- Claude Agent SDK:
  embedding and programmatic runtime control.
- LangGraph persistence and interrupts:
  evaluating explicit orchestration and recovery.

Do not require SDK or LangGraph research before building the initial
Claude Code workflow.

## 4. Complete the planning workflow

Milestone 3 produces the runtime skeleton — entry point, two real workers,
a combined saved result. This milestone turns that skeleton into a plan that
satisfies the behavioral requirements in docs/specification.md §3.

Target structure:

Coordinator
├── Attractions research worker
├── Overnight-area and resupply research worker
└── Deterministic route, schedule, validation, and export tools

### 4.1. Tools this milestone needs

Milestone 2 built `inspect-route`, `evaluate-day`, `validate-plan`,
`export-days`, and `new-run`. The behavior below needs more than those, and
each of these belongs in deterministic code rather than in model output:

- [ ] `read-request` — load and validate a trip request file into the
      `TripRequest` model, resolving default and per-day start times.
      The model exists; nothing exposes it to an agent.
- [x] An elevation profile from `inspect-route`: ascent and descent per bin
      along the route, the full resolution saved as a run artifact and a coarse
      summary in the response (D-02d, D-09). Required by R-07 — a stage
      boundary cannot trade distance against climbing from a route total.
- [ ] `locate-on-route` — place a researched coordinate against the track and
      report its distance along the route and its detour cost. Required by
      R-01 and by any assignment of a candidate to a day. The arithmetic exists
      as `geo.project_onto_track`, used by `find-places-along-route`; what is
      missing is a subcommand and the detour cost.
- [x] `find-places-along-route` — the cheap discovery pass (D-10): candidate
      overnight, water, food, supplies, attraction, rest, and toilet places
      near the track with their positions along it and the service gaps between
      them, from OpenStreetMap through Overpass (D-11).
- [ ] `propose-stages` — generate candidate stage boundaries for the whole
      route. `evaluate-day` scores boundaries it is given; nothing proposes
      them. Blocked on the open questions below.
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
      be omitted or paraphrased away.
- [ ] A report that reads as the rider's document, not the planner's. The
      first spine run's report carries every §9 obligation and still reads as
      developer output: check codes, requirement ids, and run-relative paths on
      the page a rider takes on the ride. Two parts, and the template is what
      makes it repeatable rather than a matter of who wrote it:
      - [ ] Settle the register the report is written in — what a rider is
            shown about provenance, and in what words, given that the
            distinction between measured, estimated and unverified is the one
            thing the project cannot drop (§9, specification.md §2).
      - [ ] A report template `render-report` fills, so two runs produce
            comparably structured reports and no obligation depends on the
            agent remembering it. The template is what carries §9's four
            obligations — the notice, the source register, the preparation and
            verification checklist, and the provenance class on each statement
            (D-16). None of them is then the agent's to drop.
- [ ] An audit pass over the finished plan and report, from the rider's point
      of view: does this read as a trip someone would ride, and does the report
      say what it needs to say to be acted on. Judgement, so it is a delegated
      pass rather than a check — a check can confirm the template was filled,
      not that it communicates (D-16). Pairs with the §7 whole-trip review; the
      runtime sketch already carries it as the audit agent's second pass, which
      needs the procedure sign-off recorded there.

Keep each one small and in the existing response envelope (D-02). Do not add
tools beyond what the workflow below actually calls.

These follow the naming convention settled in 3.5. Tools that can return an
unbounded collection write the artifact into the run directory and return a
path with a bounded summary, as `export-days` does (D-02b). `locate-on-route`
takes a list of coordinates in one call rather than one call per candidate.

### 4.2. Workflow behavior

- [ ] Propose stage boundaries for the whole route, not a single day.
- [ ] Give every riding day an explicit start time and a time budget that
      includes visits, meals, other stops, and buffer (R-03).
- [ ] Keep overnight suggestions area-based (R-04).
- [ ] Make proposed detours from the supplied track explicit (R-01).
- [ ] Validate the assembled plan and its recorded constraints using code,
      and surface violations instead of relaxing them (R-02).
- [ ] Link researched claims in the report to saved source records (R-05).
- [ ] Handle clarification when the request is underspecified.
- [ ] Include the experimental notice and user-verification checklist.
- [x] Support daily GPX exports for the selected stage boundaries.

- [ ] Trade distance against climbing when proposing stages, and record the
      reason with the boundary (R-07).
- [ ] Settle the research budget for procedure §5 and record it as a working
      assumption: how many candidates get deep research, how many lookups each,
      whether the budget is per worker or per run, and what a worker returns
      when it runs out. `WorkerResult.budget_note` and `failed_research` are
      the fields an exhausted worker reports through, so the budget must be a
      stated number rather than the worker's discretion. Open in
      docs/specification.md §6.

Depends on an open question:
Stage boundary proposals need a way to cost detours. `evaluate-day` scores
boundaries it is given but does not choose them, and `find-places-along-route`
reports a straight-line offset, not a riding cost. That question is open in
docs/specification.md §6 and is now the only one blocking the first item here.

No longer blocking: candidate overnight areas come from the discovery pass
(D-10) against OpenStreetMap (D-11), and the elevation profile the proposal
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

## 5. Exercise the V1 scenario

Use one manageable example trip. Avoid designing a large evaluation suite
before the basic workflow works.

- [ ] Run a complete planning scenario using live research.
- [ ] Inspect worker outputs and source references.
- [ ] Check that every riding day has an explicit start time.
- [ ] Check that overnight suggestions are areas, not accommodation offers.
- [ ] Check that timing calculations include stops and buffer.
- [ ] Check that unresolved facts and constraints remain visible.
- [ ] Exercise one correction:
      "Keep the overnight area, start Day 2 at 10:00, add this attraction,
      and stay within the daily time limit."
- [ ] Save a new plan version and show the changes or remaining conflict.
- [ ] Exercise one failed research/tool call and return an honest partial
      result or actionable error.
- [ ] Add a small regression check for the demonstration's critical outputs.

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
- Formal architecture documentation and a large evaluation framework.

## Next action

**Slice 3 — discovery feeds research.** The first slice whose plan rests on
something outside this repository.

Run, from a clean working tree:

```bash
/plan-trip example/request.single-day.json
```

With procedure §3 added before §5: `find-places-along-route` against the live
Overpass API for the attractions category, then one research brief carrying the
candidates it positioned.

Done when, all observable in the closed run directory:

- `events.jsonl` holds the `find-places-along-route` call with its duration.
  That duration is the figure L-03 asks for, and the cache is built next with
  it in hand — not before.
- `workers/research-places-1.json` holds either at least one candidate with a
  source whose `tier` is set, or a `failed_research` entry saying why not. Both
  are acceptable outcomes; a candidate with no source is not.
- The brief carried **only OSM-derived names** (D-19), and said so.
- `claims_have_sources` and `source_ids_resolve` pass over real content, with
  the plan's `sources` resolving every `source_ids` a stop cites.
- The report's source register is **not empty**, for the first time.
- Day 1 drops `provisional` only if research actually established something.
  If it did not, the day stays provisional and the report says why.
- `validate-plan` exits `0`; the run closes `complete`.

Deliberately not in this slice: the Overpass cache (designed under Engineering
improvements, built after this run produces the figure), `locate-on-route`,
stage boundaries, a second worker, `render-report`, and the audit pass.

Before it runs: this is the first call that leaves the machine. Read-only GET
requests to the public Overpass API, bounded by its usage policy, for the
attractions category along one public example track. No request text is
searched (D-19).

### Where slice 3 got to

Done, in `runs/20261102T175438Z-single-day`, closed `complete` with
`validate-plan` at exit 0. The plan carries two researched stops citing five
source records out of a register of ten, `claims_have_sources` and
`source_ids_resolve` passed over real content, and the report's source register
is not empty. Day 1 stayed `provisional`, naming seven unresolved items — the
assumed date above all, which every opening hour depends on.

The L-03 figure, measured: **62 s** for one category over a 65 km route, one
query. Earlier calls on the same route took 77–116 s while the query was
split in two. The cache can now be built against that.

What the slice cost, and why it was worth more than the plan: **the discovery
query was wrong, and nothing in the project could tell.** Three defects, each
reporting a false negative as `found: 0`:

- `around:` with a coordinate list — the documented linestring form — is
  accepted by `overpass-api.de` and matches nothing. 27 correct vertices at a
  2500 m radius returned no elements while one of those same vertices returned
  36. Fixed by emitting one circle per vertex, unioned (`build_query`). The
  route went from 221 candidates to 406, and the first 50 km from none to
  dozens — a user who knew the area spotted the gap, no check did.
- One fixed vertex spacing for every radius sent 177 vertices for a 2500 m
  search. Spacing is now derived per category at 0.75 of its own radius
  (`places.vertex_spacing_for`), which keeps the corridor at ~93% of the radius
  at its narrowest and cut the attraction query from 177 vertices to 27.
- The last per-bin count dropped every place projecting onto the route's end,
  so a destination town reported 48 of its 201 candidates.

Also fixed: the `discovery` note phase was missing, so §3 had nowhere to record
what it found; span errors rounded the track length to one decimal and so
rejected 64.651 as "past 64.7"; and `research-places` told its worker to run a
command it has no shell for.

Three lessons are in the run awaiting promotion: an overloaded Overpass answers
HTTP 200 with no elements and no remark, which arrives as `0` rather than as
unknown; discovery discards the `heritage`, `ref:nid`, `wikidata`,
`opening_hours` and `website` tags that would let code rank candidates, leaving
selection to unrecorded judgement and making the worker re-search what was
already retrieved; and the schedule has no daylight model, so a 16:17 finish on
3 November passes every check while putting the last stretch after dusk.

### Where slices 1 and 2 got to

Slice 1 (3.2) built `.claude/skills/plan-trip/SKILL.md` and walked procedure
§1, §2, §6, §8, §9 on `example/request.single-day.json`. It produced
`save-plan` (D-13) once the run showed the plan was hand-written, and the
derived stop budget (A-12, D-14) once it showed a day of riding was being
reported as a day of touring.

Slice 2 (3.3) added §5: one delegated brief to `.claude/agents/research-places.md`
and `save-worker-result` (D-17) as the only way its output enters a run. It ran
deliberately with **no candidate list**, because the path worth testing before
adding a live dependency is the one where research establishes nothing — where
a worker is most likely to invent a place and nothing downstream could detect
it. The worker returned empty with its reasons recorded, the day went
provisional (D-15), and the report said nothing was looked for rather than that
nothing is there.

Context a new session needs: milestones 1 and 2 are complete, and the
deterministic tools run as `gpx-to-trip` subcommands returning one JSON
envelope without an LLM. The runtime direction is in docs/specification.md
§4.3–§4.6, with the accepted decisions under Key decisions. Every subcommand
takes `--run`, and a call made without it is absent from the record. Stage
boundary proposals remain blocked on detour costing alone
(docs/specification.md §6), which no slice so far has needed.

## Future versions

These are proposed directions, not commitments or prerequisites for the
current milestone. Reprioritise them based on experience with the working
workflow and actual trips.

Do not implement future features unless they are part of the active task.

### V1.1 — Refine plans and learn from trips

#### Rest days

- [ ] Represent rest days explicitly, rather than as short riding stages.
- [ ] Support user-selected rest dates or positions between riding days.
- [ ] Recalculate subsequent dates and schedules.
- [ ] Expose conflicts between trip duration, riding limits, and rest days.
- [ ] Keep optional local activities separate from required travel.
- [ ] Do not introduce relocation without an explicit decision.

#### Feedback and preference memory

docs/trip-planning/lessons.md is the manual stand-in: an observation recorded
during a run becomes a rule only when a person promotes it. This section is
what would replace that with something automatic.

- [ ] Collect feedback after planning and after the trip.
- [ ] Distinguish the original plan, actual execution, user assessment,
      and proposed preference updates.
- [ ] Ask for approval before promoting inferred preferences into memory.
- [ ] Allow remembered preferences to be inspected, edited, deleted,
      or disabled.
- [ ] Keep explicit requirements for the current trip above historical
      preferences.
- [ ] Use feedback to improve time and effort estimates where appropriate.

#### Information refresh

- [ ] Recheck selected facts for an existing plan as a separate operation.
- [ ] Record new sources, retrieval times, and changes.
- [ ] Show unresolved questions and proposed alternatives.
- [ ] Preserve accepted routes, overnight areas, and other locked decisions
      unless the user approves a change.

#### Better scheduling and fallback options

- [ ] Research the rider's own place names, not only OSM-derived ones (D-19).
      Lifting the constraint needs three things, none of them optional: the
      rider's agreement to the transfer, recorded where a check can see it;
      disclosure in the report of what was sent to which service; and escaping
      for any user string that reaches a query language, since Overpass QL is
      built as text today and nothing user-supplied enters it yet.
- [ ] Harden the untrusted-input boundary beyond the structural cases D-18
      covers. The caps stop line breaks and runaway length; they do not stop a
      well-formed sentence that reads as an instruction. What would help, in
      order of value: quoting the rider's words in a brief so their boundary is
      unambiguous, keeping retrieved page text out of any position where it
      could be read as direction, and a worker that reports an apparent
      instruction rather than acting on it.
- [ ] Improve riding-time estimates and expose their assumptions.
- [ ] Refine the rest and meal rule (A-12). Ten minutes per hour plus five per
      200 m climbed, a meal every second hour, and nothing in the final hour is
      a starting figure settled without any ride data behind it. What it needs:
      real ride times to calibrate against, a way for a rider to state their
      own pattern rather than one `--stop-minutes` scalar that cannot say
      "longer lunch, fewer breaks", and a decision on whether a long climb
      should move a break rather than only lengthen it.
- [ ] Match a derived break to a real place once discovery has run, so a stop
      at a kilometre becomes a stop somewhere that exists (A-13).
- [ ] Add opening-hour and arrival-window checks.
- [ ] Integrate weather information with explicit forecast limitations.
- [ ] Improve fallback suggestions for unavailable stops or services.
- [ ] Revalidate affected days when new information changes feasibility.
- [ ] Support routes that cross a time-zone boundary: carry the zone with each
      day's times and say which zone a start or finish time is in. V1 declines
      such a route instead (procedure §1, A-03).

### V2 — Broader trip composition

#### Multiple tracks and connections

- [ ] Accept multiple GPX tracks.
- [ ] Support selecting route sections and combining them.
- [ ] Calculate or research connectors between sections.
- [ ] Explain deviations from supplied tracks.
- [ ] Validate continuity and preserve the provenance of route sections.

#### Outbound and return transport

- [ ] Include transport to the start and from the finish.
- [ ] Research relevant bicycle-carriage requirements and restrictions.
- [ ] Incorporate transport timing into the itinerary.
- [ ] Keep researched options separate from confirmed arrangements.

#### Basic group planning

- [ ] Support one organiser and multiple participant profiles.
- [ ] Distinguish shared and individual constraints.
- [ ] Expose conflicts instead of silently averaging preferences.
- [ ] Record accepted group compromises.
- [ ] Define who may view participant information and approve changes.

### Later — Advanced collaboration and planning

- [ ] Support subgroups and different joining or departure points.
- [ ] Explore collaborative editing and decision approval.
- [ ] Consider optional monitoring of changes to relevant trip information.
- [ ] Explore more advanced stage selection and optimisation where simpler
      methods demonstrably fall short.
- [ ] Consider richer interfaces after the CLI or conversational workflow
      proves useful.

### Separate scope decisions

These require explicit product, data-provider, and implementation decisions.
They are not automatically included in the versions above.

- Specific accommodation offers, price comparisons, and budget optimisation.
- More extensive route-access and rideability checks.
- Booking, payment, or contacting providers on the user's behalf.

## Engineering improvements — driven by observed needs

Prioritise these when they solve problems encountered during real runs,
rather than building them all in advance.

### Reliability

- [ ] Improve handling of failed, interrupted, and partially completed runs.
- [ ] Add bounded retries and clearer recovery paths.
- [ ] Reject stale worker results after requirements change.
- [ ] Improve dependency tracking for local plan corrections.
- [ ] Add restart/resume support where session continuity is insufficient.

### Observability and reuse

The run event log exists (D-06a) and is the evidence these items need. Build
them when the figures in it, or a real replanning session, show the need.

- [ ] Aggregate the event log: calls per command, durations, response sizes,
      and recurring issue codes. Deferred until there are real runs to
      aggregate; the raw log is readable in the meantime.
- [ ] Cache the Overpass lookups along a track. See *Overpass cache* below for
      the design; only the lookups are worth caching, because deterministic
      recalculation is cheap and reproducible, so caching a tool's output would
      add staleness risk for no gain.
- [ ] Reuse a previous run's worker results when replanning the same track,
      rather than researching again. Needs `derived_from` in the manifest and a
      freshness policy, so a reused finding is not presented as newly verified.
- [ ] Group runs above the run directory when more than one trip is planned at
      a time. A-08 assumes one; until that breaks, the timestamped run id and
      the manifest status are enough.

#### Systematic candidate selection

Discovery positions hundreds of candidates and a research brief can afford a
handful. Slice 3 chose six of 406 by hand, on criteria stated in prose, with
nothing able to check them — the selection is the least inspectable step in the
whole workflow, and it decides what the plan can possibly know.

The data to decide it deterministically is now kept: `heritage` and `ref:nid`
give listing status, `wikidata` and `wikipedia` give a prominence signal, and
`name` separates a mapped object from an anonymous one. What is missing is the
rule.

- [ ] Rank candidates in code, from the kept tags and the geometry: listing
      status, whether the object is named, distance from the track, and how
      the day's span covers it. Code owns the ranking; the agent still owns
      which ranked candidates are worth a brief and why.
- [ ] Report the ranking with the candidates, so a brief's selection can be
      read against it and a departure from it has to be stated.
- [ ] Decide what a cluster is. 80 wayside chapels in the first 1.5 km and 200
      objects in the last kilometre each dominated a route's counts while
      saying one thing, not hundreds; a ranked list that does not collapse them
      is as unusable as an unranked one.
- [ ] Pass `website` and `opening_hours` into the brief where discovery already
      has them, so a worker's budget goes on what is not already known. On the
      slice-3 run twelve searches went on hours and official pages that had
      been retrieved and discarded.

Not a prerequisite for anything: a hand-built brief works, it is just not
reproducible. This matters when a run has to be defended or repeated.

#### Daylight

- [ ] Decide whether a riding day has to end in daylight, and make it
      checkable. The slice-3 plan finishes at 16:17 on 3 November at 50.8°N and
      passes every check, including an 8 h limit it uses 7.3 h of; it would be
      ridden to its end after dusk. The figures confirm the day fits its stated
      limits and say nothing about the light, because the project has no notion
      of sunset.
- [ ] Choose where it lands before building it: a check in `validate` that
      needs a date and a location for the day, a field on the request, or a
      stated non-goal that leaves it to the rider. The first two change what
      counts as a feasible day, so this is not a reporting change.
- [ ] Until then, say it in the report. The slice-3 report foregrounds the
      finish time and states that no daylight check exists, which is the most
      the procedure can do without a model.

#### Overpass cache

Designed 2026-11-02, deliberately not built. It lands after the discovery
slice's first run, because L-03 says caching waits until a run demonstrates the
need and that run is what produces the figure. Settling the design early costs
nothing; building it early would override a recorded lesson to save work nobody
has measured.

It also reduces load on a free public service, which matters for Overpass's
usage policy independently of speed.

**Key** — `sha256(cache_format_version, endpoint, query_body)`. The query body
already encodes the category tags, the radius and the thinned corridor for that
chunk, so geometry and tags are in the key by construction, and a change to
`build_query` misses rather than returning the answer to a different question.

**Not keyed on the request.** One request produces one query per category per
chunk, so a request digest is not unique per entry. It also changes with the
start date, the title or a limit, none of which affect any query — so
replanning the same track would miss everything, and replanning is the one
session where hits matter (L-03). Two different requests over the same track
share identical queries and should share entries. The track digest, the
category and the chunk span are stored as **metadata**, so entries can be
pruned per track and read per run without being part of the key.

**Layout** — `.cache/gpx-to-trip/overpass/<nn>/<digest>.json`, already
git-ignored, holding `{meta, response}` with the response raw and unparsed.
Written to a temporary file and renamed, so a future parallel worker cannot
read half an entry.

**Expiry** — every entry stores `fetched_at`. 30 days for a result with
elements, 7 for an empty one, since "nothing found" is the answer most likely to
be wrong and the cheapest to re-ask. Past that it is a miss.

**A failure is never cached.** Storing a timeout would turn a transient outage
into a persistent "unknown" for a month, which is the opposite of what
`places_query_failed` means.

**A hit is not a fresh retrieval.** The entry's age travels with the response
into the `Source` record's `retrieved_at`, so a report can never show cached
evidence as newly checked (R-05, D-12).

**The run says which it was.** A hit is an event in `events.jsonl` carrying the
entry's age. Without that the log shows a two-millisecond Overpass query that
never happened, and L-03's figures stop meaning anything.

**The run keeps its own copy regardless.** A run's raw responses stay run
artifacts, so the run is readable after the cache is pruned or expires. The
cache avoids re-asking; it is not where a run's evidence lives.

**Controls** — `--cache-dir`, `--no-cache`, and `--refresh` to force a miss and
rewrite.

**The invariant to test** — a hit and a miss produce identical `data`. The only
permitted differences are the reported retrieval time and the cache field
itself.

### Evaluation and agent design

- [ ] Grow a small regression set from actual failures.
- [ ] Compare planning on fixed evidence with end-to-end live research.
- [ ] Measure constraint violations, source traceability, correction stability,
      latency, and cost.
- [ ] Compare the multi-agent workflow with a single-agent baseline.
- [ ] Refine worker responsibilities and context boundaries using results.
- [ ] Add parallel execution where it provides practical value.

### Runtime and integration

- [ ] Evaluate Agent SDK or explicit graph orchestration if the initial
      harness becomes limiting.
- [ ] Consider MCP when sharing domain tools across clients becomes useful.
- [ ] Add provider adapters when a second provider is actually needed.
- [ ] Improve structured logging while protecting private trip data.
- [ ] Add packaging or deployment options when someone needs to run the
      project outside the initial development environment.

### Documentation and demonstrations

- [ ] Update setup instructions and known limitations as behavior changes.
- [ ] Add representative examples for new capabilities.
- [ ] Refresh the demo GIF when the user-visible workflow changes materially.
- [ ] Keep runtime procedures aligned with implemented behavior.
