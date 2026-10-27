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

## 1. Repository setup

- [x] Add README.md, LICENSE, AGENTS.md, and this plan.
- [x] Add the latest executive summary under docs/.
- [x] Add docs/trip-planning-procedure.md.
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

## 2. Implementation research

Goal:
Understand enough of the chosen harness to implement the first workflow.
Do not turn this stage into an exhaustive survey.

Read and take brief notes:

- [ ] Anthropic — Building effective agents.
- [ ] Claude Code — Skills and subagents.
- [ ] Claude Agent SDK overview, to understand what is available if direct
      Claude Code execution becomes limiting.
- [ ] Anthropic — Writing effective tools for agents.

Answer these implementation questions:

- [x] How will the coordinator invoke Python tools?
- [ ] How will it delegate to workers and collect structured results?
- [ ] Which search/research tools are available to workers?
- [ ] How will sources survive delegation?
- [x] Where will run artifacts and plan versions be saved?
- [ ] What tool permissions and spending limits are needed?

Record accepted decisions in docs/specification.md under Key decisions, and
unresolved questions under Open questions. See docs/development.md for the
code structure those decisions produced.

Starting preference:
Use Claude Code with a planning skill, focused subagents, and Python tools.
Move to an SDK or graph runtime only if a specific limitation blocks progress.

Done when:
The initial execution approach is chosen and a small delegation/tool-call
experiment has run successfully.

## 3. Minimal route and artifact tools

- [x] Parse the example GPX and expose a structured route summary.
- [x] Calculate distance and available elevation statistics in code.
- [x] Report missing or problematic input data.
- [x] Define minimal request, plan, source, and worker-result models.
- [x] Save outputs in a separate directory for each run.
- [x] Add basic constraint and schedule calculations.
- [x] Add focused tests for the deterministic operations.

Keep models and tools small. Do not implement a general routing platform
or comprehensive itinerary optimiser.

Done when:
The tools can process the example input, save structured results, and
report basic constraint violations without an LLM.

## 4. Multi-agent workflow

Target structure:

Coordinator
├── Attractions research worker
├── Overnight-area and resupply research worker
└── Deterministic route, schedule, validation, and export tools

- [ ] Add the trip-planning entry point.
- [ ] Connect the coordinator to the route tools.
- [ ] Give each worker a bounded task, relevant route context, constraints,
      expected output format, and work budget.
- [ ] Implement attractions research delegation.
- [ ] Implement overnight-area and resupply research delegation.
- [ ] Require workers to return candidates, original source references,
      uncertainties, and failed or incomplete research.
- [ ] Have the coordinator combine results into a proposed plan.
- [ ] Validate calculations and recorded constraints using code.
- [ ] Save worker results, sources, the structured plan, and a readable report.
- [ ] Include the experimental notice and user-verification checklist.
- [x] Support daily GPX exports for the selected stage boundaries.

Real delegation is required:
Workers must execute bounded tasks in separate agent contexts.
Do not simulate delegation with role-labelled sections in one response.

Sequential worker execution is acceptable initially. Parallel execution,
automatic retries, and sophisticated recovery are optional.

Done when:
One command or prompt runs the example from GPX and request through actual
worker delegation to saved plan artifacts and a report.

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

## 6. Demo GIF

- [ ] Choose a short, representative scenario.
- [ ] Prepare a clean run with public-safe input and output.
- [ ] Capture the request, worker delegation, validation, and final report.
- [ ] Include a brief correction if it remains readable.
- [ ] Remove secrets and sensitive information from the recording.
- [ ] Label edited or accelerated playback.
- [ ] Add the GIF to the README with the exact command or prompt used.
- [ ] Include a static example report so the GIF is not the only way to
      inspect the result.

Done when:
A visitor can quickly understand what the project does and see evidence
that the multi-agent workflow actually runs.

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

Milestones 1 and 3 are complete. The deterministic tools run as `gpx-to-trip`
subcommands that return a uniform JSON response, process the example input, and
report constraint violations without an LLM.

CLAUDE.md points at AGENTS.md for development instructions. That records only
the development harness; the runtime harness remains milestone 2's question.

Next: milestone 2. Choose how delegation will work, then run a small
experiment in which a coordinator delegates one bounded research task and
receives a structured, source-backed result.

The tool-invocation and artifact-storage decisions are already settled by the
implementation and recorded in docs/specification.md under Key decisions.

Still open: stage boundary proposals. `evaluate-day` scores boundaries it is
given but does not choose them, because how candidate overnight areas are
generated and how detour costs are calculated remain open questions in
docs/specification.md.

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

- [ ] Improve riding-time estimates and expose their assumptions.
- [ ] Add opening-hour and arrival-window checks.
- [ ] Integrate weather information with explicit forecast limitations.
- [ ] Improve fallback suggestions for unavailable stops or services.
- [ ] Revalidate affected days when new information changes feasibility.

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
