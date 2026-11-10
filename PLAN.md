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
- **docs/specification.md §6 Open questions** — what is unsettled, and §5 for
  which assumptions a slice would be resting on.
- **Milestones 1–7 below** — what the checklists still have unticked.
- **What a human-driven pass found** — the project owner planning a trip by
  hand against this procedure, and the scenarios that pass suggests. The
  first two are docs/plan/pass-1.md and docs/plan/pass-2.md. They outrank
  every register above them for the same reason the previous slice's run
  does: they are observed rather than anticipated, and they are the only
  register that can tell a plan that passes every check from a plan a rider
  would use. Six agent-run slices over one track have stopped telling us
  much — the sixth produced a plan of much the same quality as the fifth —
  so this is where the next evidence comes from. A scenario it yields
  belongs in the regression set (docs/plan/engineering.md § Evaluation and
  agent design), not only in prose.

A candidate becomes the next slice by being one thin path through the whole
procedure that ends in a closed run directory. Prefer the one that removes a
*fault class* over the one that removes an inconvenience, and the one whose
premise some run has already demonstrated over the one that sounds necessary.

A slice that has to run between two that already have files takes a letter
rather than a number — `6a` runs after 6 and before 7. The numbers are cited
from docs/specification.md, docs/plan/engineering.md, docs/plan/future.md and
the slice files themselves, so renumbering to keep the digits in order would
rewrite twenty references and buy nothing. **A letter is not always after the
whole of its number**: 7a to 7f run between slice 7's two halves, which the
convention alone does not say. § Slice order is the sequence; § Next action is
the state of the active one.

### Slice order

**The one statement of the sequence.** It was derivable from nine status lines
and stated nowhere until 2026-11-09, which left two of those lines stale — the
cost docs/plan/slice-7a-map.md M1 describes. A slice file names its own
neighbours and cites this list rather than restating the rest of it.

```
7   measurement half — pass 1, pass 2                     done
└── 7a  tasks 1-7: the review, the cut, the fixes          done; task 8 is 7e's run
    └── 7d  artifact identity, §3 collects, three defects     done
        └── 7e  §3.1 resolves, §4 proposes stages            next
            └── 7   build half — tasks 3-6: the rider drives the run
                ├── 7b  the fused view, scored
                ├── 7f  the decided rules, and the triage
                └── 8   the second route judges the constants
                    └── 8a  the research funnel and the controlled brief
                        └── 8b  the settlement as a category and a unit
                            └── 9   the benchmark
```

- **7a's closing run is 7e's closing run** (that file's task 8, moved from 7d
  on 2026-11-10 because the skill contains no §3.1 or §4 until 7e maps it), so
  7a is not finished until 7e's run is read; its tasks 1–7 finish before 7d
  starts.
- **7's build half runs after 7e**, decided 2026-11-09: tasks 3 and 4 give a
  mid-run constraint somewhere to live and a check that reads one, and 7e
  changes the request contract under both — the place-kind field with
  provenance, and a clarification landing as a new request-record version.
  Building the constraint store first means building it against a shape 7e
  replaces.
- **7b and 7f run after that half and are both deferrable.** 7b needs 7e only
  (its reporting half is 7e task 14); 7f needs 7d and 7e. Either may be
  overtaken by 8 if a second route's verdict makes a constant urgent.
- **8b's two halves are split**: the natural-feature categories are 7d task 13
  and the settlement as a decision's unit is 7e task 20, because an area-based
  variant rests on it. What is left in 8b is the settlement category and its
  fitted radius, which is why it stays behind 8.

The slice's file is then started with: what it is for, the tasks in the order
that makes each next one safe, what it deliberately leaves out, and the
done-conditions as things observable in the closed run. It is a brief written
as the work starts, not a design to be finished or approved first — a slice is
defined by a command to run and an outcome to observe, and the file records
what that turned out to be.

## Orientation

Read this section and § Next action. Everything else in this file is the
milestone checklists; the working detail lives in docs/plan/, read when the
work reaches it.

- **§ Next action** — the active slice in one paragraph, and where its
  detail is. § Planning the next slice above is what to read when there is no
  active slice yet.
- **§ Where the slices got to** — one paragraph per finished slice. With
  `runs/` untracked, this and the slice files are the only history there is.
- **Milestones 1–7** — the checklists. 1 and 2 are complete; 3's runtime
  skeleton is complete and its §3.5 tool-interface pass is not; 4 onward is
  not started.

### Where the rest of the plan lives

- **`docs/plan/slice-<n>.md`** — one file per slice: what it was for, the
  tasks, the decisions it settled, what its run established, and what it
  handed the next slice. The slice's tracked record. Slices 4, 5 and 6 are
  closed, and so is 6a; 7 is in progress — its measurement half is the two
  human-driven passes and its build half waits; 7a's tasks 1-7 are done and its
  task 8 is 7e's closing run; **7d is next** and 7e follows it, both aligning
  the code
  with the procedure's 1.2v revision; 7b is split, its reporting half now 7e's and its scoring half named
  and not designed; 7c is dissolved, each of its findings naming the slice that
  owns it; 7f is a destination, not a design; 8 is designed and not started; 8a
  and 9 are named and not designed; 8b — the settlement slice, which was 6b
  until it was deferred — is a premise and a set of questions, halved on
  2026-11-09. **The sequence is § Working approach § Slice order**, which this
  list does not restate. A letter means a slice that runs after that number —
  before the next one, or between that number's own halves, as 7a to 7f do —
  the numbers are identity, not sequence, which is why deferring a slice
  renames its letter and nothing else.
- **docs/plan/engineering.md** — design notes for work not yet begun, each
  waiting for the slice that needs it. Reference material, not a reading list.
- **docs/plan/future.md** — V1.1 and beyond. Proposed directions, not
  commitments.

Deferred, and the reason this file still carries some inventory in prose: a
`cache ls` / `runs ls` subcommand returning the usual JSON envelope, so the
cache and run inventory is derived instead of transcribed. Until it exists,
that inventory is in the slice file that produced it.

### What leaves this file, and where it goes

Nothing stays here forever. A design note becomes a `D-` entry in
docs/specification.md when it is built, and the note is then deleted. An
observation from a run becomes a lesson in docs/trip-planning/lessons.md when a
person promotes it. A rule the agent has to follow becomes a step in
docs/trip-planning/procedure.md. Restating any of them here afterwards is the
duplication docs/vision.md forbids.

**And one constraint on all three, because `runs/` and `.cache/` are
gitignored:** a run directory is not a durable record and may be deleted at any
time. So a measurement a decision rests on is copied into a tracked file —
the slice file, the specification, or lessons.md — before the run is cited. A
run id is provenance; it is never a pointer to content a reader has to open.
This is the same reason docs/trip-planning/lessons.md exists: it is how a
lesson survives a run.

### The state of the code a session will not guess

Milestones 1 and 2 are complete. The deterministic tools run as `gpx-to-trip`
subcommands returning one JSON envelope without an LLM; the runtime direction
is docs/specification.md §4.3–§4.6, with accepted decisions under Key
decisions. Every subcommand takes `--run`, and a call made without it is absent
from the record.

What a session reading older notes will get wrong. The evidence for each is in
the slice file that measured it.

- **A run normally starts from a track alone.** `new-run --track <gpx>` and
  then `save-request`, which writes the request §1 established into
  `input/request-record-<n>.json` (D-42). `new-run --request` is for a rider
  who wrote their own file and is not the usual path; a session reading an
  older note will see every slice-1-to-6a run opened with one, because every
  one of them was handed the same example request.
- **`cli.py` is no longer one module.** `main`, the exception mapping and the
  event log are in `cli`; the subcommands are in `cli_route`, `cli_places`,
  `cli_day`, `cli_plan` and `cli_run`, each registering its own parsers through
  `add_subcommands`; the envelope and `--run` are in `cli_support`. A day's
  span and its legs are in the `day` module, not at the command line, and
  where its stops go is the `stops` module -- one step and one concern since
  D-40, holding what was split between `places` and `day` before it. A note
  that names a function in `cli.py`, or stop matching in `places` or `day`,
  means whichever of these now holds it; docs/development.md § The package has
  the table.
- A corridor query is a **union of one circle per vertex**, not one `around`
  over a linestring. The linestring form is valid Overpass, is accepted by
  `overpass-api.de`, and matches nothing (L-05). Do not "simplify" it back.
- **Vertex spacing is derived per category** at 0.75 of its own radius
  (`places.vertex_spacing_for`). `--vertex-spacing-m` overrides it for every
  category at once.
- **A request is bounded by `--query-budget` statements, default 304** (D-24),
  and the route length per request is derived from that and the category's own
  spacing. `--chunk-km` is gone; it was the same limit in the wrong unit.
- **An empty answer is re-queried once** before it is believed (L-04). A
  confirmed empty answer still reports as a zero. A category that will not
  answer at all is `found: null`, not `0`.
- **`cli_places` calls `fetch_cached`, not `fetch`** (D-20), and `retrieved_at` comes
  off the returned `FetchResult` — a caller that reads a clock instead would
  date a month-old cached answer as newly retrieved.
- **The cache is deliberately outside `fetch`**, not at its transport seam, or
  L-04's confirmation would be served from the entry the first attempt just
  wrote and the guard would vanish with every test still passing.
  `test_an_empty_answer_is_still_confirmed_when_the_cache_is_warm` is the one
  that notices. Entries live in `.cache/overpass/` beside the run directories,
  shared by every run over the same track.
- **`events.jsonl` carries an `overpass_query` event per query** (D-21), and a
  chunk's `from_km`/`to_km` are route kilometres from `geo.decimate_indices`,
  not distances along the thinned line.
- **A run searched once refuses a second search** (D-22). `--replace-places` is
  the deliberate override, and the check runs before the first query.
- **`places/route-bins-<track>.json` is the table a day is read from** (D-23).
  Its terrain is **recomputed** by the same `elevation_profile` call the route
  step uses — not read from `route/profile-*.json` and not written into it,
  which would be L-09 one step out.
- **`rest` carries five tag filters** and `KEPT_TAGS` retains `shelter`,
  `covered`, `bench`, `heritage`, `ref:nid`, `wikidata`, `wikipedia`,
  `website` and `opening_hours` beyond what a category matched on. Do not
  narrow `rest`: `shelter` and `bench` share one tag filter, so dropping
  benches saves no query cost. The discrimination a rider needs happens at
  match time, from the kept tags. A brief passes `website` as a starting point
  and `opening_hours` only as a claim to verify (L-08, procedure §5).
- **The `discovery` note phase exists**, between `route` and `stages`.
- **L-06 and L-07 have to be read together:** a day's `finish_time` includes
  stops at the route's end, so it is **not** when the rider stops riding.
- **§6 has tools now**: `match-stops` (D-25), `propose-areas` (D-27) and
  nested `alternatives` (D-26). `validate` never reads a stop's `at_km`, which
  is why the matching arithmetic happens once, in `match-stops`.
- **A-14 and A-15 are superseded but not yet replaced.** Slice 4's run showed
  the along-track tolerance is a gate where it should be a cost, and threw away
  a town to prove it. The replacement rule is measured and written up in
  docs/plan/slice-4.md § What slice 4's run exposed; no code implements it yet.

Stage boundary proposals remain blocked on detour costing alone
(docs/specification.md §6), which no slice so far has needed.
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
- [x] Sketch the coordinator, research workers, and deterministic tools. The
      sketch is retired and deleted: what was built is specified under Key
      decisions, and what only it held is docs/plan/engineering.md § *What the
      runtime sketch held, and nothing else did*.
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

- [x] Read Claude Code — Skills.
- [x] Create .claude/skills/plan-trip/SKILL.md.
- [x] Have the skill load the shared trip-planning procedure.
- [x] Connect the existing `gpx-to-trip` route-inspection subcommand.
- [x] Run the skill against the public-safe example GPX.
- [x] Save the structured route summary.

The skill walks the spine — procedure §1, §2, §6, §8, §9 — on one track and
one day, with no research and no stage boundary to choose. See § Where the
slices got to. Of the two lessons that run recorded, the hand-written plan was
answered by `save-plan` (D-13); that a plan with no evidence passes the four
source checks vacuously is still unpromoted, and slice 3 is the first run whose
plan carried enough evidence for those checks to mean anything.

Reference:

- [Claude Code — Skills](https://code.claude.com/docs/en/skills)

### 3.3. Exercise real delegation

- [x] Read Claude Code — Create custom subagents.
- [x] Define one bounded research worker.
- [x] Give it relevant route context, constraints, an output contract,
      and a research budget.
- [x] Confirm its research tools and permissions are available. The first
      delegation deliberately ran with none, to exercise the empty-evidence
      path before adding a live dependency; slice 3's delegation then ran with
      them. Evidenced in `runs/20261102T183155Z-single-day/workers/`: ten
      source records, six against operators' own sites, a `budget_note`
      reporting 10 of 12 retrievals spent, and six entries in
      `failed_research`.
- [x] Run a real delegated research task.
- [x] Preserve candidates, original source references, uncertainties,
      and any incomplete research in the saved result.

The worker was `.claude/agents/research-places.md`, the single-brief worker the
topic workers replaced in slice 6; `save-worker-result` is the only way a
worker's output enters a run, and it refuses a result whose citations do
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

- [x] Add the second research worker. `.claude/agents/` holds
      `research-sights` (deep) and `research-services` (shallow), one topic
      each, with their shared contract in
      docs/trip-planning/research-worker.md. The resupply half only:
      docs/specification.md §4.4's second worker also covers overnight areas,
      which a single-day run has no boundary to research.
- [x] Run both workers from the coordinator. Both briefs issued in one step in
      `runs/20261105T093110Z-single-day`, both workers in flight at once, each
      result filed under its own worker name and attributable to the topic that
      asked for it. Spends 12 of 12 and 4 of 5 against pre-allocated quotas, so
      neither topic's budget went on the other's purpose as a figure rather
      than an assertion (D-36).
- [x] Combine their results into a minimal saved proposal and report.
      `merge-research` joins both on the OSM reference (D-37); plan version 1
      validates at exit 0 and `report.md` carries 17 source records, the
      checklist and the notice. What the run established and the five things it
      exposed are in docs/plan/slice-6.md.
- [x] Inspect the artifacts manually. Repeatedly, and it is what caught the
      three query faults no check could see.
- [x] Review the run's `events.jsonl` and `notes.md` rather than the
      transcript, and say whether they were enough to diagnose what happened.
      The verdict is recorded under *Tooling gaps the slice-3 runs exposed*
      in docs/plan/engineering.md:
      they held what was needed, and reading them took four ad-hoc scripts and
      a dozen one-line readers, so the gap is a tool to read a run back rather
      than anything missing from the records. Per-query Overpass timings were
      the one thing genuinely absent, now D-21.
- [x] Record concrete failures and the next implementation tasks. L-04 to L-08,
      the tooling gaps and *Systematic candidate selection* in
      docs/plan/engineering.md, and slice 4's definition in
      docs/plan/slice-4.md.
- [x] Promote anything the run taught about plan quality into
      docs/trip-planning/lessons.md. L-04 to L-08 from slice 3, L-09 from the
      cache work, each carrying where it has to land.

Sequential execution is acceptable.
Do not add parallelism, automatic retries, or another runtime merely
to complete this experiment.

The constraint is against building machinery, not against the harness's own
default. Delegating twice in one step already runs both workers at once, so
serialising them is what would have to be built — and nothing needs it: the
two briefs share no input, neither reads the other's output, and no worker
writes to the run, because docs/trip-planning/research-worker.md has every
worker refuse an output path inside a run directory and the coordinator alone
calls `save-worker-result`. What the
line forbids is scheduling, a fan-out abstraction or a dependency graph, which
slice 6 does not add (docs/plan/slice-6.md).

Reference:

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
      existing. docs/plan/slice-7a.md task 6; the measurement that chose this
      over a text renderer or a narrower default is in that task.
- [ ] Settle the subcommand naming convention before 4.1 adds six more tools;
      `append-note` and `close-run` follow the existing verb-first names and
      are part of whatever sweep this decides;
      resource-first names group the route, schedule, and artifact families.
- [ ] Make `command` in the envelope report the subcommand on every path,
      including argparse failures (D-02 promises one vocabulary). Mostly true
      now: a missing positional and a bad argument type both report the
      subcommand. One path remains — an **unrecognized flag** reports
      `gpx-to-trip`, because argparse rejects it before the subparser is
      resolved. An unknown subcommand reporting `gpx-to-trip` is correct, since
      there is none.
- [x] Cap or summarise `segment_point_counts`, and label truncated
      collections as truncated.
- [x] Let `evaluate-day` take the track and a span rather than distance and
      ascent copied from `inspect-route` (D-02c).
- [ ] Improve interfaces based on problems observed during the experiment.
      Partly, and the outstanding ones are named rather than open-ended: the
      five items under *Tooling gaps the slice-3 runs exposed* in
      docs/plan/engineering.md, of which
      assembling a day is the one that removes a fault class rather than an
      inconvenience.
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

Status: every clause holds except *two* subagents. One worker does real
research with real tools, and its result reaches a plan through
`save-worker-result` with sources and uncertainties intact. The second worker
is the whole of what stands between here and this milestone being done, and
slice 6 owns it (docs/plan/slice-6.md).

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
- [ ] `suggest-stops` — read the terrain and candidate density the run already
      holds (`places/route-bins-<track>.json`, D-23) against the positions
      `evaluate-day` derived, so where a stop goes is decided with what is at
      that kilometre in view. Today nothing reads the join at the moment of the
      decision: the placement step sees distance, ascent and two speed
      parameters, and `propose-areas` sees one category's counts and no
      terrain. It reports; it does not move a stop (D-31). The design note is
      docs/plan/engineering.md § `suggest-stops`, the slice is
      docs/plan/slice-7b.md.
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
      not that it communicates (D-16). Pairs with the §7 whole-trip review. The
      design is docs/plan/engineering.md § *The audit agent*, which carries
      both passes, the bound on the second, where an assessment would be
      persisted, and the procedure sign-off it waits on.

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
      stated number rather than the worker's discretion. **Settled on paper
      and not yet enforced:** D-29 makes the standard a bar per claim with a
      cap on cost, A-17 sets the cap at 40 retrievals across all workers, and
      docs/plan/slice-6.md is where the cap is pre-allocated between topics and
      a run first checks that it was respected.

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

"One trip" bounds the suite, not the evidence. A second single-day route is
slice 8's work (docs/plan/slice-8.md), because every constant in the project
was fitted to one track and nothing yet distinguishes a rule from a property
of that track. The correction clause below is exercised in slice 7
(docs/plan/slice-7.md), the first run a rider drives rather than reviews, and
again in slice 8 on a route the figures were not tuned for.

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

**docs/plan/slice-7e.md: §3.1 resolves and §4 proposes stages — and its closing
run, read by three slices.** docs/plan/slice-7d.md is **built (2026-11-10)**:
every document a tool writes is named by the run, per call, with its parameters
in a manifest row (D-43 to D-45); a closed run refuses every write (D-47); the
response carries `run_id` (D-46); `evaluate-day` writes its own schedule and
`export-days` writes inside the run, taking its boundaries from the plan;
`save-report` versions the report and writes what code owns; a run document
taken from another run is refused and `close-run` will not close `complete`
while a required call is missing; the three wrong figures and the
natural-feature categories are fixed; and a published distance and arrival are
re-derived from the artifacts their rows name. D-22's refusal is superseded by
the numbering that removed the collision.

**Why 7d came first.** It aligned the code with the procedure's 1.2v
revision — artifact identity, §3 collecting rather than matching, and the three
defects its own list names — because docs/plan/slice-7a.md's tasks 1-7 are
done and its **task 8 is 7e's closing run**, read by three slices: 7a's third
asks what the planner had to load and whether any §9 obligation was lost; 7d's
asks whether each figure can be traced to the call that produced it; 7e's
compares a variant-based plan with the rider's own boundaries. A run that plans
1.2v through tools that overwrite each other cannot answer the second, which is
why the alignment comes first, and the skill contains no §3.1 or §4 until 7e
maps it, which is why the run is 7e's and not 7d's (moved 2026-11-10). docs/plan/slice-7e.md (§3.1 and §4)
follows it, and the distillation 7a measured is cut there.

**What 7a shipped**, so 7d starts from it rather than re-finding it: `--field`
on every subcommand (D-02e); a per-stop `arrival` in the plan, buffer-free, with
§9's convention; arrivals that count the day's stop additions; `match-stops`
placing a day whose stops the rider stated; `--avg-speed-kmh` replacing the
speed model (A-05a); a worker's cost on three axes, each held by the party that
can know it; a visit's minutes sourced or asked and never invented; D-04a on
whose unknown an item is; and docs/development.md § The package corrected
against the code. The two registers are gone — the decision one deferred into
docs/plan/engineering.md, the constants one dropped into docs/plan/slice-8.md's
own list — so no later slice should wait for either.

### How the two human-driven passes got us here

**docs/plan/slice-6a.md is closed, and the next action is not a slice: it is a
human-driven test pass by the project owner.** Six agent-run slices have each
ended in a closed run over the same track, and the last one produced a plan
whose quality is much like the one before it — the machinery around it got
better and what a rider would actually do with the output did not. What a
seventh agent run would measure is not clear; what a person riding the
procedure by hand would find is. So the next planning input is that pass, and
the scenarios it suggests become the regression set under § Planning the next
slice's sixth register.

**The pass has started, and its findings are in docs/plan/pass-1.md.** Run
`runs/20261105T155642Z-single-day`, closed `complete` with `validate-plan` at
exit 0 — and judged "overall experience is poor" by the owner reading it as a
rider. Twenty-one findings, each naming where it lands, and four sections of
guidance the owner gave while reading the output.

**The findings.** Two are defects in code, one of them the mirror of a defect
slice 6a fixed. A stated average speed has nowhere to go — and worse, the speed
assumption relocates every stop, so honouring the rider's 20 km/h slid the meal
mark from km 23.26 to km 27.08, out of the only restaurant cluster on the
route and into a convenience shop. A shop and a restaurant are worth the same
to a meal stop, because the candidate weight has no term for the kind of place.
Nothing may move a break toward the food although §6 says the planner may. An
unsourced visit duration. Water manufacturing a dependency D-35 then
neutralises. An area proposed twice and taken neither time, while slice 6a's
run covered Świdnica and this one left it empty. And the rider was never asked
to accept the plan.

**The four sections of guidance and reference**, which is what the next slice
reads:
§ *The plan opens as a recommendation and is specified by the rider* — the
stance the findings sit inside, and closer to docs/vision.md § Success's real
target than a plan that arrives finished; § *A checkpoint between the cheap
pass and the dear one* — the rider sees what is on the route and says what is
worth going deeper on before the expensive pass runs, which procedure
§ *Reading user input* already licenses at §3 and no skill has ever used, and
which this run prices at 4 of 12 retrievals spent on a candidate research then
discarded while the stated interest in viewpoints got none; and § *What a
controlled brief has to answer*. The last is the owner's own
priority: the brief is the only part of the research chain that is neither an
artifact nor checked at a boundary, so the run cannot show what either worker
was asked; and § *Where a stop comes from, and on what data*, which records the
derivation three of the findings turn on and which existed only in the code.

**A second pass has run, and its findings are in docs/plan/pass-2.md.** Run
`runs/20261105T200405Z-single-day`, closed `complete`, 42 artifacts,
`validate-plan` exit 0 with one carried warning, day 1 `provisional` — the same
track as pass 1, planned from prose with three follow-up answers. The owner's
verdict was that this plan is better **because the request carried more
constraints**, which is the pass's headline and an uncomfortable one: a planner
that is good when told everything and poor when told a little is inverted,
because the work the project exists to do is the part the rider has not
specified.

**It resolves three of pass 1's open findings.** An area is takeable and both
were taken; an end-of-route area with slack in front of it is schedulable and
D-39 is the reason; and the density rule's refusal at Srebrna Góra — its best
kilometre reaching 1.55 against the required 2.0, because a fortress is one
object and not a cluster — is informative rather than merely strict.

**It adds twenty-eight of its own.** The ones producing a wrong figure today:
`match-stops` refuses a day whose stops the rider stated, so a rider who
arrives having decided his whole day gets none of D-40's arithmetic — no reach
cost, no candidate weight, and no reading of mapped hours against the hour of
arrival, which is the check slice 6a added; and the report published an arrival
time estimated by hand, because no artifact in the run carries a per-stop
arrival at all. The stated-average speed finding recurs and pass 2 took the
other branch pass 1 had already named wrong, so two runs now demonstrate that
neither is acceptable. Discovery holds no category for a lake, a summit or a
settlement — the first left a day `provisional`, the last leaves every brief
unable to say which town the rider is in. A research worker reports
`retrievals_spent` and neither its runtime nor its tokens, which are the two
axes that actually bound a run. And the schema output the skill calls the
contract omits the 300-character bound both passes were refused by.

**The two runs are also the project's first uncontaminated comparison** —
§ *What the two runs measure against each other*: the same track, with
byte-identical discovery served from cache in both, so every difference is
downstream of the same evidence. Worth reading before any claim about speed.
Pass 1's three hours against pass 2's twenty-two minutes is a single
160-minute pause and not throughput; excluding it the two runs did comparable
agent-time, and tool compute is 0.2% of either.

**That is the reason slice 7 was waiting for.** docs/plan/slice-7.md is the
designed candidate and its premise — a constraint that arrives mid-run is
honoured by the agent and verified by nobody — is two of the pass's findings
verbatim; docs/plan/slice-6b.md became docs/plan/slice-8b.md on the owner's
decision, because nothing makes it critical.

**And the two passes named one new slice, docs/plan/slice-7b.md.** The owner's
reading after pass 2: the planner should be given data supporting the decision,
and the option of several readings to reason about. The gap is narrower than it
sounds, because the data exists — `places/route-bins-<track>.json` has carried
terrain and candidate density per kilometre since slice 4, by D-23, and the
step that decides where a stop goes reads none of it. On this route that is
worth a measured 6 food candidates against none: the 2.0 h meal mark sits in
km 22–24 at the 16 km/h default and in the empty km 24–28 stretch at the
rider's stated 20 km/h, which is three of pass 1's findings in one figure.
`suggest-stops` is the tool, it reports rather than moves a stop (D-31), and
7b runs after 7a and before 7's build half — 7a first has to record which
judgements a tool may hold, which is the line this tool sits on.

**The two passes' findings were sorted into slices on 2026-11-06, and that
added one more.** docs/plan/slice-7a.md § *The selected work* takes the seven
that produce a wrong figure or lose evidence in every run — which widened that
slice's own bound, because the earlier bound put two of them outside it and was
therefore selecting for what was easy to fit rather than for what a rider gets.
**docs/plan/slice-7c.md was new**, and held what the contract states about
itself and what a closed run can show (**dissolved 2026-11-09 — see below**;
its entries stay stated there and name their new owners): the 300-character bound absent from the
published schema, the `--to-km` trap both passes hit on first use, a reported
figure coming from a saved artifact, a closed run being immutable, §3's local
match of a rider-named place, and `selected_by` on a research candidate. Not
folded into docs/plan/slice-8.md, whose job is route-fitted constants and none
of these is a constant. docs/plan/slice-8b.md took the categories discovery
does not query — a natural feature first, since that is the cheapest finding in
either pass and the only one that made a day `provisional` — and
docs/plan/slice-8a.md's funnel took the research findings, with the two passes'
own files now naming it as their owner. The rules went where the slice that
holds them is: a density term with 7b, an addition displacing the break next to
it and **the kind component in `candidate_weight`** with 8, the latter because
7b refuses it as belonging with the placement weights.

**Every finding both passes produced now has a destination.** The last was the
**controlled brief** — pass 1 § *What a controlled brief has to answer* and
pass 2 § *A worker's starting context*, the same question from two sides, and
the owner's own priority out of pass 1: nothing produces a brief, validates one
or stores it, so a run cannot show what either worker was asked. It joined
docs/plan/slice-8a.md, which may split it out again at the design stage, and it
belongs with the funnel because a brief is per stage — emitting stage 3's is
nearly the same work as emitting stage 5's, and a stage-3 pass over hundreds of
cheap candidates is what makes a hand-typed brief impossible. Two findings were deferred rather than
assigned: the plan opening as a recommendation, because a run's own data and a
bumped version carry a plan's state well enough for now, and whether project
`CLAUDE.md`/`AGENTS.md` reach a planning worker's context, now in
docs/plan/future.md. Three decided rules joined 7c on 2026-11-06 — the
subtraction half of the §3 checkpoint, the handling of an activity at a day's
end, and reading what a relocated stop is near — and two small §6 rules joined
7a as P8 and P9.

**The pass has already paid for itself once, before it started.** Asked how to
begin, the owner's first observation was that a rider should not have to hand
over a request in JSON — which is what SKILL.md §1 demanded and what
procedure §1 never asked for: *Takes: the user's own words*. Six slices had
each been handed the same hand-written `example/request.single-day.json`, so no
run ever exercised §1 from prose, and the runtime sketch had predicted exactly
this gap and carried `read-request` as **not built**. It is
built now, as `save-request` (D-42): the agent drafts the request from what the
rider said, the record says which values are theirs and which are labelled
assumptions, and the tool refuses a request carrying a value nothing accounts
for — or a track that does not resolve, which is a failure caught before a
query is spent rather than at §2. The skill's §1 is rewritten to draft, show,
ask, then save. One finding, one defect in the entry point, before a single
test run.

**What 6a left behind, in one paragraph.** Its run is
`runs/20261105T150133Z-single-day`, closed `complete`, 37 artifacts,
`validate-plan` exit 0, three warnings all carried in the plan, day 1
`provisional` because the day's only meal candidate publishes nothing. What it
established and the four things it exposed are in **docs/plan/slice-6a.md**
§ *What the run established* and § *What the run exposed* — including two
defects in this slice's own code that the run found and the whole test suite
did not. A day's stop time is now one budget plus the additions named beside
it (D-38), so a researched visit no longer restates the derivation as stated —
the defect slice 5's run measured and slice 6's run met again. And a stop with
no riding on one side of it is time off the bike at one end of the day rather
than a break in it (D-39): `off_ride_time_h` sits outside the riding day
`max_day_duration_h` bounds and inside the time the rider spends, one rule
classifies it in `evaluate-day`, `assemble-day` and `validate-plan`, and A-12's
excluded final hour was decided with it. And research is now a weight
component rather than reach: `researched` +0.5 under D-32, joined on the OSM
reference, read by both `match-stops` and `propose-areas`, ordering what is in
reach and buying none of it. And every stop of a day is now placed in one call
against all three criteria (D-40): `match-stops` takes the stops a decision
placed as well as the positions the rule derived, and each stop carries the
position, the cost, the budget, the weighted cost and the weight's components
it was chosen on — so the researched visit the skill used to have the
coordinator weigh by hand is weighed by the same arithmetic as the breaks
around it, reported rather than re-ranked. Where a stop lives was settled with
it: placement is the `stops` module, `day` is the span module, and candidate
weighting and what a place is called stay in `places`. And that step now reads
the hours the run already holds: a candidate mapped shut at the hour the day
reaches it carries `shut_on_arrival`, the one weight component that subtracts,
so an open place orders ahead of it inside the same budget — the fault slice
6's run measured, where a midday meal went to a restaurant whose own tags said
`Mo-Th off`. Unknown stays unknown: an absent value, syntax the `hours` reader
does not implement, a missing `--date` and a stop with no derived arrival are
all reported rather than read as either open or shut. A mapped closure is a
lead — `stop_place_mapped_shut_on_arrival`, and
`stop_hours_allow_the_arrival` on the finished plan — because this run's own
`Apr-Oct` was wrong about November. And the citation rule a §5 brief and the
save boundary disagreed about is settled as D-41: a cited source id resolves in
the result **or** in the run's own discovery register, and the record is copied
into the saved result, so a brief can hand over the discovery query's id
without the worker retyping it or amending its own result to get past the
check. The rejected option — requiring the worker to carry that record — is
recorded beside D-17 so it is not re-proposed.

**One behaviour change a reader of an older run should know about:** a plan
whose end-of-route visit sat in the day's stop budget — the slice-5 and slice-6
runs — now fails `assemble-day` with `off_ride_time_disagrees_with_schedule`
until the visit is passed as a `--stop-addition`. That is the fix working, not
a regression.

**Slice 6 is closed, and milestone 3's runtime skeleton
is complete: entry point, two real workers, a combined saved result.** What is
left of milestone 3 is §3.5, the tool-interface pass, which is a sweep rather
than a slice — the named items are in its own checklist.
`runs/20261105T093110Z-single-day`, 38 artifacts, `validate-plan` exit 0, run
closed `complete`. Two workers owned one topic each, both briefs went out in
one step, both results came back attributable with 12 of 12 and 4 of 5
retrievals spent against pre-allocated quotas, and `merge-research` joined them
on the OSM reference — which is where every ASCII-folded name a worker returned
stopped, discovery's spelling winning. Research changed the plan rather than
decorating it: the mapped `Apr-Oct` hours of the route's headline sight are
wrong about November, and one fort turned out unschedulable as a walk-up stop.
What the run established, the verdicts on A-02 and A-04, and the five things it
exposed are in **docs/plan/slice-6.md** § *What the run established* and
§ *What the run exposed*.

**docs/plan/slice-6a.md is where all five things slice 6's run exposed
landed.** Three were already its subject — the restated stop budget, now built
as D-38, the before- and after-ride activity, and research as a weight rather
than reach — and the two new fault classes were added as tasks 6 and 7: a stop
checked against the opening hours the run already holds, and the citation rule
that a §5 brief and `save-worker-result` disagree about. Both live in the five
hundred lines that slice rewrites anyway, which is why they are there rather
than in a slice of their own. Its premise is now measured over three runs.

**docs/plan/slice-8b.md — the settlement slice, which was 6b — is proposed and
now sits after slice 8 and slice 8a.** It was moved on the project owner's
decision because nothing makes it critical: the one thing that put it before
slice 7 was that the placement step and the hours weight would otherwise be
written twice, and both are built as D-40. Its membership radius is also better
chosen after docs/plan/slice-8.md, which is where a constant fitted to one
track meets a second one. The premise is the project owner's reading rather
than a run's measurement: OpenStreetMap maps
`place=city|town|village|hamlet`, nothing here queries it, and two documents
already say the discovery pass locates settlements. With it a stop could be
stated over a settlement and its places offered as D-26 alternatives — *three
mapped food options in Srebrna Góra* — rather than committed to one place
inside it, and a research topic could be scoped to a settlement rather than to
eight separate cafés. It is a premise and a list of questions, not a design:
the questions are in docs/plan/slice-8b.md and the detail under *A settlement
is a category, and may be the unit a decision is stated in* in
docs/plan/engineering.md, and docs/specification.md §6 carries it as open.

**docs/plan/slice-7a.md's tasks 1-7 are done, and its task 8 is slice 7d's
run: the system was reviewed and what the review justified was implemented.** The project
owner's judgement after the two passes, and the reason it comes before the
rest: implementing forty-nine findings as features would add capability to a
system whose decisions are recorded nowhere a reader can check, and the output
improves more from making every decision's criteria explicit and from cutting
what the planner has to read. It ran after slice 7's measurement half and
before its build half. **What the six review tasks turned into, as of
2026-11-09**: the dependency and flow map is done and its import-direction test
cancelled, with the four places docs/development.md § The package disagreed
with the code corrected; what data each step uses is done in
docs/plan/slice-7a-map.md Part 6, as a pre-1.2v snapshot nothing replaces; the
**decision register is deferred** to docs/plan/engineering.md § *The decision
register, and why it is not a document*, with no slice owning it and
docs/plan/slice-7b.md's precondition lifted; the **constants register is
dropped**, because docs/plan/slice-8.md § *What it tests* is that list already
and 49 of the package's 71 module-level constants carry their provenance at the
line; what planning mode loads is **measured and not cut** — 101,859 bytes,
≈ 25.5k tokens, of which only 3.6 kB is duplication while 14.9 kB is procedure
prose for steps the skill declares it does not run, so the cut follows
docs/plan/slice-7e.md's mapping and is re-measured there; and the projection
over tool responses shipped as `--field` on every subcommand (D-02e), which
closes one item of milestone 3.5.

**Task 7 implemented eight of the nine propositions the two passes yielded**
(P5 went to docs/plan/slice-7d.md): an arrival that counts the day's additions,
`match-stops` placing a day whose stops the rider stated, a per-stop `arrival`
in the plan with §9's buffer-free convention, `--avg-speed-kmh` replacing the
speed model (A-05a), `--field`, the three axes of a worker's cost with each
figure held by the party that can know it, a visit's minutes coming from a
source or the rider and never from between them, and D-04a on whose unknown an
item is. The bound was widened once, deliberately: a new *rule* still goes to
the slice that needs it, and a defect producing a wrong figure is in.
**Task 8's closing run is slice 7e's closing run, read by three slices**, so
this slice closes when that run is read.

**Then two slices align the code with the procedure's 1.2v revision, which is
the owner's priority as of 2026-11-09.** procedure.md was revised that day —
§3 collects and no longer matches, §3.1 resolves what the rider named, §4
proposes variants that carry their days' stops, and no tool output is
overwritten — and two of those steps have no tool behind them.
docs/plan/slice-x.md is the statement of what the revision implies and was
divided the same day rather than ranked:

- **docs/plan/slice-7d.md** — an artifact is addressable, §3 collects, and three
  wrong figures go. Per-pass discovery identity (D-22 lifted), `evaluate-day`
  writing its own artifact instead of a shell redirect, the manifest mapping and
  a versioned report, a closed run immutable, a reported figure traceable to an
  artifact, and the defects P1, P2 and the density rule's unknown-as-zero. Its
  deliverable is the naming **mechanism** D-02d asks for, not fourteen per-tool
  renames, because 7e decides the standing of the three tools involved. It ends
  in tests and a replay rather than a planning run: the end-to-end run was
  dropped on 2026-11-10 and is 7e's.
- **docs/plan/slice-7e.md** — §3.1 resolves what the rider named, and §4
  proposes stages. `StopCandidate`, the matching tool and its artifact, the
  request's place-kind field, `propose-stages` with variants that carry their
  days' stops and one that is area-based throughout, D-40 restated wherever
  placement runs, the §4 / §6 division reorganised, and detour costing resolved.
  It ends in the closing run that three slices read, through the skill its task
  19 maps onto the 1.2v procedure.

Three files were re-divided with them, on the same day and for the same reason:
docs/plan/slice-7c.md is **dissolved** and each of its thirteen findings names
the slice that owns it; docs/plan/slice-7b.md is **split**, its reporting half
becoming 7e's input because an area-based variant rests on it; and
docs/plan/slice-8b.md's natural-feature categories moved to 7d while the
settlement as a decision's unit became 7e's question. docs/plan/slice-7f.md is
the destination for the three decided rules that only need a home and the map
findings no register disposed of.

## Where the slices got to

One paragraph each, and where it became a rule the detail is in
docs/trip-planning/lessons.md and docs/specification.md; restating it here
would be the duplication docs/vision.md forbids.

Slices 4 onward also have a file of their own under docs/plan/. Slices 1–3 do
not: they predate the convention, and apart from these paragraphs and what was
promoted into the specification and lessons, their detail exists only in run
directories that are not tracked. The paragraphs below are therefore the whole
of what survives them.

**Slice 1** (3.2) built `.claude/skills/plan-trip/SKILL.md` and walked
procedure §1, §2, §6, §8, §9 on `example/request.single-day.json`. It produced
`save-plan` (D-13) once the run showed the plan was hand-written, and the
derived stop budget (A-12, D-14) once it showed a day of riding being reported
as a day of touring.

**Slice 2** (3.3) added §5: one delegated brief to
`.claude/agents/research-places.md` — the single-brief worker, since replaced
by the two topic workers — with `save-worker-result` (D-17) as the
only way its output enters a run. It ran deliberately with no candidate list,
to exercise the path where research establishes nothing before adding a live
dependency. The day went provisional (D-15) and the report said nothing was
looked for rather than that nothing is there.

**Slice 3** (3.4, discovery) is done in `runs/20261102T183155Z-single-day`,
closed `complete`, `validate-plan` at exit 0, two researched stops citing five
of eleven source records, and day 1 provisional naming seven unresolved items.
`runs/20261102T175438Z-single-day` is an earlier walk, superseded;
`runs/20261102T170721Z-single-day` is `abandoned` after a re-query overwrote
its own discovery evidence, now L-09.

What it cost and what it bought: **the discovery query was wrong in three ways
and nothing in the project could tell.** All three reported a false negative as
`found: 0`, and a rider who knew the area caught what no check could — the
route went from 221 candidates to 406, and its first 50 km from none to dozens.
The fixes are in `overpass.build_query`, `places.vertex_spacing_for` and
`places.bins`; the reasoning is L-04 and L-05; the state they left the code in
is under § The state of the code a session will not guess. L-03's figure,
which unblocks the cache: **54 s** per category over a 65 km route, reproduced
across two runs, against 77–116 s while the query was wrongly split in two.

Lessons L-04 to L-08 are promoted and carry their landing places. The
tag-retention finding landed as `places.KEPT_TAGS` and as *Systematic candidate
selection* in docs/plan/engineering.md, not as a lesson. Smaller fixes: the
missing `discovery` note phase, span errors that rounded a track length until
the message contradicted itself, and a worker told to run a command it had no
shell for.

**Slice 4** (3.4, matching and areas) and **slice 5** (3.4, scheduling) are in
docs/plan/slice-4.md and docs/plan/slice-5.md. Slice 5 closed as
`runs/20261104T165920Z-single-day`, 36 artifacts, `validate-plan` exit 0: no
figure in the plan was typed by hand, all three derived breaks took a place
where slice 4 left one a bare position, every stop said what placed it, and the
gap warning named what covers the stretch it reports — which is what decided
that no service needed researching. Two of the three defects it exposed are
fixed; the one left is the load-bearing one, and docs/plan/slice-6a.md owns it.

**Slice 6** (3.4, the second research worker) completed milestone 3's runtime
skeleton in
`runs/20261105T093110Z-single-day`: 38 artifacts, `validate-plan` exit 0, run
`complete`. Two topics with a worker each, both briefs issued in one step, the
retrieval cap pre-allocated as 12 and 5 of 40 in a research plan that is now an
artifact (D-36), and both results joined on the OSM reference (D-37). The
spends — 12 of 12 and 4 of 5 — are what make "neither worker borrowed from the
other" a measurement; the services result's 4 retrievals against 0 source
records are why `retrievals_spent` is not derived from `len(sources)`.

What it cost and what it bought: **the merge is what stopped a worker's
spelling reaching the plan.** Every name the sights worker returned was
ASCII-folded, and every merged candidate carries discovery's own. Research
changed the plan rather than decorating it — the route's headline sight is
mapped `Apr-Oct` and the parish publishes November hours, so the mapped value
would have called it closed — and the run found two new fault classes: a brief
asking a worker for a citation `save-worker-result` refuses, and a matched meal
stop naming a restaurant the run's own tags say opens four hours after the
rider passes. Both are in docs/plan/slice-6.md § *What the run exposed* with
where they have to land. A-02 held; A-04 was overtaken by concurrent execution
nobody had to build.

**Slice 6a** (what a day's stop time may contain) is closed in
`runs/20261105T150133Z-single-day`: 37 artifacts, `validate-plan` exit 0, run
`complete`, day 1 `provisional`. It answered docs/specification.md §6's *What
may a day's stop time contain?* with four decisions — one budget plus named
additions (D-38), a stop with no riding on one side of it as time off the bike
at one end of the day (D-39), one step placing every stop against the position,
the reach cost and the candidate weight (D-40), and a citation resolving in the
result or in the run's own discovery register (D-41) — and settled where a stop
lives with them: placement is the `stops` module and `day` is the span module.

What the run bought: **the two faults slice 6 measured are both gone, and the
run found two more in this slice's own code.** A brief handed over the
discovery query's source id and all three citations saved on first submission;
the hours the run already holds are read at the hour the rider arrives, and the
cathedral the plan takes carries the disagreement between its mapped midday
closure and the parish's own page rather than hiding it. The new two are a
decided stop's join sitting in `source_ids`, which failed
`source_ids_resolve` on a place reference that is not a source record, and an
arrival computed from the riding time alone, which read a stop at the end of a
64 km day at 13:52 instead of 14:50. Both were fixed in the run with a
regression test each, and both passed the whole suite before and after — which
is the argument for slices ending in a run. Two smaller things are open in
docs/plan/slice-6a.md § *What the run exposed*: a draft left in `workers/` is
counted as a research plan, and a brief asked both workers to run a command
neither has a tool for.

**Slice 7a** (tasks 1-7) and **slice 7d** are built and **end in no run of
their own**: 7a's task 8 and 7d's traceability criteria are read on
docs/plan/slice-7e.md's closing run, decided 2026-11-10. What 7a shipped is in
§ Next action.

**Slice 7d** (an artifact is addressable) made every document a tool writes
named by the run rather than by the tool: `<kind>[-<discriminator>]-<NNN>` for
a call, `-v<N>` for a revision, with the call's parameters and `derived_from`
in a manifest row per document — D-43 to D-45, which also superseded D-22's
refusal, since numbering removed the collision the refusal existed to prevent.
Beside that: a closed run refuses every write (D-47), every response carries
`run_id` (D-46), `evaluate-day` writes its own schedule and `export-days`
writes inside the run taking its boundaries from the plan, `save-report`
versions the report and writes the parts code owns, a run document taken from
another run is refused and `close-run` will not close `complete` while a
required call is missing, and no run is migrated (D-48). Three wrong figures
went with it — a derived stop's arrival counting the decided stops before it, a
stated-stops day `match-stops` refused, and the density rule reading an
uncounted kilometre as a measured zero — along with the natural-feature
categories that left pass 2's reservoir unpositionable, and the contract's own
self-description: length bounds in the published schema, the published model
set corrected to what a caller writes, and the manifest's shape published.
Checked by an isolated demonstration over a fixture run, re-deriving a
published distance and a published arrival from the artifacts their rows name.
**Five writers still choose their own paths** — `save-request`,
`save-research-plan`, `save-worker-result`, `merge-research` and
`inspect-route`'s profile — which docs/plan/slice-7e.md task 21 either adopts
or records as deliberate.
