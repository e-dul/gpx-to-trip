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

## Orientation

Read this section and § Next action. Everything else here is reference, read
when the work reaches it.

- **§ Next action** — the active slice: what to build, what to decide, what it
  deliberately leaves out, and how to tell it is done.
- **Milestones 1–7** — the checklists. 1 and 2 are complete; 3 is being
  delivered in slices; 4 onward is not started.
- **§ Engineering improvements** — design notes for work not yet begun, each
  waiting for the slice that needs it. Reference material, not a reading list.
- **§ Future versions** — proposed directions, not commitments.
- **§ Where slice N got to** — one paragraph each, pointing at the run and the
  lessons. The detail lives in the runs and in lessons.md.

Where things go when they leave this file, because nothing stays here forever:
a design note becomes a `D-` entry in docs/specification.md when it is built
and the note is then deleted; an observation from a run becomes a lesson in
docs/trip-planning/lessons.md when a person promotes it; a rule the agent has
to follow becomes a step in docs/trip-planning/procedure.md. Restating any of
them here afterwards is the duplication docs/vision.md forbids.

### The state of the code a session will not guess

Milestones 1 and 2 are complete. The deterministic tools run as `gpx-to-trip`
subcommands returning one JSON envelope without an LLM; the runtime direction
is docs/specification.md §4.3–§4.6, with accepted decisions under Key
decisions. Every subcommand takes `--run`, and a call made without it is absent
from the record.

Slice 3 changed things a session reading older notes will not expect:

- A corridor query is a **union of one circle per vertex**, not one `around`
  over a linestring. The linestring form is valid Overpass, is accepted by
  `overpass-api.de`, and matches nothing (L-05). Do not "simplify" it back.
- **Vertex spacing is derived per category** at 0.75 of its own radius
  (`places.vertex_spacing_for`), so a query's size scales with how narrow the
  search is. `--vertex-spacing-m` overrides it for every category at once.
- **An empty answer is re-queried once** before it is believed (L-04). A
  confirmed empty answer still reports as a zero.
- `places.KEPT_TAGS` retains `heritage`, `ref:nid`, `wikidata`, `wikipedia`,
  `website` and `opening_hours` beyond the tags a category matched on. A brief
  passes `website` as a starting point and `opening_hours` only as a claim to
  verify (L-08, procedure §5).
- `find-places-along-route` prints progress to stderr; the JSON envelope is
  still the only thing on stdout.
- The `discovery` note phase exists, between `route` and `stages`.
- L-06 and L-07 have to be read together: a day's `finish_time` includes stops
  at the route's end, so it is **not** when the rider stops riding.

Slice 4's first three tasks add these:

- **`cli` calls `fetch_cached`, not `fetch`** (D-20). It returns a
  `FetchResult`, and `retrieved_at` comes off that object — a caller that reads
  a clock instead would date a month-old cached answer as newly retrieved.
- **The cache is deliberately outside `fetch`.** `fetch` re-asks an empty
  answer before believing it (L-04) with the byte-identical query, so a cache
  moved to the `transport` seam would answer that confirmation from the entry
  the first attempt had just written, and the guard would vanish with every
  test still passing. `test_an_empty_answer_is_still_confirmed_when_the_cache_is_warm`
  is the one that notices.
- **Entries live in `.cache/overpass/` beside the run directories**, shared by
  every run over the same track. Inside a run they would be listed as its
  artifacts and would never be hit.
- **`events.jsonl` now carries an `overpass_query` event per query** (D-21):
  category, chunk, span, vertices, statements, radius, duration, outcome, and
  `cached` with the entry's age. Per-category timings no longer exist only on
  stderr.
- **A chunk's `from_km`/`to_km` are route kilometres**, from
  `geo.decimate_indices` via `chunk_track(..., positions_m=...)`. They were
  measured on the thinned line, which understated them by a different amount
  per category: `attraction` reported a 48.3 km route where `water` reported
  57.7 km, for one 64.7 km track. A chunk is bounded by the statements it
  sends, which is what the server's work scales with, so it covers more route
  than the thinned geometry it carries wherever the thinning cut corners.
- **A run searched once refuses a second search** (D-22). `--replace-places`
  is the deliberate override, and the refusal names what is already there. The
  check runs before the first query, so it costs nothing.
- **`places/route-bins-<track>.json` is the table a day is read from** (D-23):
  one row per kilometre carrying terrain, a count per category plus
  `rest_sheltered`, and `riding_min` / `rest_min_accrued` /
  `rest_min_cumulative`. The terrain is **recomputed** by the same
  `elevation_profile` call the route step uses — not read from
  `route/profile-*.json` and not written into it, which would be L-09 one step
  out. `places.route_bins` takes the speed model and the rest rule as
  *callables*, so `places` keeps its single dependency on `geo`.
- **`rest` now carries five tag filters**, `highway=bus_stop` and
  `public_transport=platform` among them, and `KEPT_TAGS` gained `shelter`,
  `covered` and `bench`. Do not narrow it: `shelter` and `bench` share one tag
  filter, so dropping benches saves no query cost, and the measured gap is
  identical with and without them. The discrimination a rider needs happens at
  match time, from the kept tags.
- **A request is bounded by `--query-budget` statements, default 304** (D-24),
  and the route length per request is derived from that and the category's own
  spacing. `--chunk-km` is gone: it was the same limit in the wrong unit, 18
  statements for `overnight` against 560 for `rest` at one width of 50 km, and
  because the width is part of the cache key a call naming categories cached at
  different widths re-queried the mismatched ones live. That cost one abandoned
  run and used to block task 5; the skill now names no width because there is
  none to name.

The cache and the runs, so tomorrow does not pay for them again:

- **All five categories are cached under D-24**, re-queried 2026-11-03 in
  `runs/20261103T171028Z-requery`: `food` as 1 chunk of 56 statements, 113
  elements in 55 s, and `rest` as 2 chunks of 300 and 285 statements, 80
  elements in 87 s and 418 in 88 s, 498 kept. Both cross-check the splits they
  replace exactly — 113 food is what the width-50 pair held, and 498 rest with
  a longest gap of 8.6 km at km 24.1–32.6 is what the three chunks at width 20
  found. `attraction`, `supplies` and `water` were never re-queried.
- **The budget is validated, and the four gateway faults were load.** `rest`
  chunk 2 took three attempts (502, 502, 504 at 56 s) before answering, and the
  identical 300-statement chunk 1 was sent by hand with curl while the gateway
  reported free slots and answered **HTTP 200 in 93 s**. The server's status
  page said "at capacity, all query workers are busy" during the first two. So
  D-24 needs no change — but chunk 2 is the caveat D-24 states made concrete: a
  statement budget bounds the *request*, and km 35–65 holds most of this
  route's rest places, so what the gateway gave up on was the response, which
  no budget on statements can predict.
- **`runs/.cache/overpass` holds the earlier eleven entries; four chunks of
  them are still reachable** under D-24, verified offline against the stored
  digests:
  `attraction` (1 chunk, 54 statements), `supplies` (1, 88) and `water` (2,
  304 and 50), all fetched 2026-11-02 over `example/single-day.gpx`. Water's
  first chunk is the 304 the budget was set to, which is why that figure and
  not a rounder one. Do not re-query these, and do not clear the cache to tidy
  it (the stored `from_km`/`to_km` predates the span fix and nothing reads it).

- **The eleventh entry is a stub: `attraction` chunks 1–2 at width 20**, from
  the abandoned run below. Two of three chunks, so `attraction` is *not* usable
  at width 20 — only at 50.
- **`runs/20261102T211911Z-cache-warm`**, closed `complete`, holds the four
  2026-11-02 categories over the single-day track: 665 places — 406 attraction,
  113 food, 141 supplies, 5 water.
- **`runs/20261103T090811Z-rest-probe`**, closed `complete`, is the `rest`
  probe at five filters: 501 elements in 224 s over three queries of 215/205/170
  statements, 498 kept. 315 benches, 95 bus stops or platforms (82 named, 40
  `shelter=yes`), 36 shelters, 22 parks, 21 picnic tables, 9 picnic sites.
  Longest rest gap 8.6 km at km 24.1–32.6.
- **`runs/20261103T092105Z-bins-offline`** and
  **`runs/20261103T092135Z-rest-bins`**, both `complete`, are the route-bins
  table exercised entirely from cache. The first proves the per-bin counts sum
  to each category's `found`; the second shows `rest_sheltered` splitting 498
  rest places into 76 roofed ones.
- **`runs/20261103T091829Z-bins-check`**, `abandoned`, is the chunk-width
  collision: five categories at width 20 re-queried the four warm ones live.
  Stopped after two attraction chunks. Its note states the fix.
- **`match-stops` exists and has been exercised** (D-25). Over the
  `runs/20261103T092105Z-bins-offline` artifact: the meal at km 21.867 takes
  *Dom pod twierdzą* at +0.02 km and 170 m off, and both rest stops stay
  positions with a `StopSearch` that names `rest` as never searched in that
  artifact. The offset bound and the reach cost are what the run taught; see
  task 4.
- **Three findings task 4 needs are already in hand**: a 43.7 km stretch with
  no water found, from km 19.7 to km 63.4; the dense end-of-route cluster,
  measured at 178 attraction candidates in km 64–64.7 and 15 in km 63–64; and
  a shelter and a picnic site 0.34 km from the derived break at km 10.88, which
  has no food, water or supplies within 6 km. The third is the one that makes
  the slice's premise demonstrated rather than assumed.
- **The day has 42 minutes of headroom**, not more: slice 3's day is 7.295 h
  against an 8.0 h hard limit, and `_check_hard_limits` recomputes it from the
  plan's own stop durations. An area allowance of an hour *added* fails the
  limit; replacing the 40-minute stop inside the cluster passes.

Stage boundary proposals remain blocked on detour costing alone
(docs/specification.md §6), which no slice so far has needed — and slice 4 is
deliberately single-day so that it still does not.

Two closed runs are worth opening before starting:
`runs/20261102T183155Z-single-day`, which is what slice 3 produced, and
`runs/20261102T170721Z-single-day`, `abandoned`, which holds the evidence for
L-04 and for L-09, what overwriting a run's own artifacts costs.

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

- [ ] Add the second research worker. `.claude/agents/` holds
      `research-places.md` alone. Slice 4 defers it and slice 5 is the
      benchmark, so it currently has no slice — while V1 acceptance requires
      two. The natural seam is the sights-versus-services split stated under
      *Research stays one brief*.
- [ ] Run both workers from the coordinator. Blocked on the above.
- [ ] Combine their results into a minimal saved proposal and report. Done for
      *one* worker in slice 3 — a plan and report citing five of eleven source
      records — so what is missing is only the second worker's half.
- [x] Inspect the artifacts manually. Repeatedly, and it is what caught the
      three query faults no check could see.
- [x] Review the run's `events.jsonl` and `notes.md` rather than the
      transcript, and say whether they were enough to diagnose what happened.
      The verdict is recorded under *Tooling gaps the slice-3 runs exposed*:
      they held what was needed, and reading them took four ad-hoc scripts and
      a dozen one-line readers, so the gap is a tool to read a run back rather
      than anything missing from the records. Per-query Overpass timings were
      the one thing genuinely absent, now D-21.
- [x] Record concrete failures and the next implementation tasks. L-04 to L-08,
      the tooling gaps, *Systematic candidate selection*, and slice 4's
      definition.
- [x] Promote anything the run taught about plan quality into
      docs/trip-planning/lessons.md. L-04 to L-08 from slice 3, L-09 from the
      cache work, each carrying where it has to land.

Sequential execution is acceptable.
Do not add parallelism, automatic retries, or another runtime merely
to complete this experiment.

Reference:

- [Claude Code — How we built our multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)

### 3.5. Improve tool interfaces

- [x] Read Anthropic — Writing effective tools for agents. Already checked off
      in 3.1; the duplicate is bookkeeping, not a second reading.
- [ ] Review tool names, descriptions, inputs, outputs, and error messages. Not
      done as a pass. Individual fixes have landed where a run exposed one,
      which is not the same as having reviewed the surface.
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
      five items under *Tooling gaps the slice-3 runs exposed*, of which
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
no slice currently owns it.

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

**Slice 4 — a stop is a place, or says why not.** The slice that stops the plan
inventing the places a rider actually needs, without pretending it can always
find one.

Today a day's breaks are fictions, and they say so: *"Derived from the stop
rule, not from a place. Nothing has been looked up here; find somewhere to stop
before relying on it."* Three of the four stops in the slice-3 plan were that,
including the meal. The route had been searched for `attraction` and for
nothing else, so no run had asked where the water, the food, the shops or a
bench in the shade are — the categories a rider's day actually turns on. That
was the largest gap between what the tools can do and what a plan says, and it
is now half closed: task 3 has the four service categories discovered and
cached, and no plan has yet used one of them.

The goal is an **attempt**, not a guarantee, and the difference matters. A
stretch can genuinely have no water within 400 m, and a rule that demanded
every break be a real place would be satisfied two bad ways: by moving the stop
until it reaches one, which distorts a schedule the riding time determined, or
by naming a place nothing established. So a break keeps the position the rule
gave it, takes a discovered place only if one is in reach of that position, and
otherwise stays a position and says what was searched for within what radius.
"In reach" needs a stated along-track tolerance, not the category's offset
radius: a break at km 21.9 may become a café at km 21.5 and may not become one
at km 30.

Still one day, still `example/request.single-day.json`. Splitting a track into
days is the slice after this one at the earliest, and it stays blocked on
detour costing (docs/specification.md §6).

Six tasks, in this order, because each makes the next one safe or possible.

**1. Build the Overpass cache. Done** — D-20, with the per-query event it
needed to be observable at all (D-21). L-03's evidence was in hand — 54 s per
category over 65 km — and this slice turns one live query per run into four or
more, so a development session would otherwise put dozens of corridor queries
through a free public service. Four decisions it settled beyond the recorded
design: the cache sits outside `fetch` rather than at its transport seam, or
L-04's confirmation of an empty answer would have been served from the entry
the first attempt just wrote; `FetchResult` carries `retrieved_at` so no caller
invents a retrieval time; the entries live in `.cache/overpass/` beside the run
directories, not inside one, where they would be a run's artifacts and inert;
and a per-query event exists because a single `tool_call` record cannot say
what any one of a category's chunks cost.

**1a. Stop a re-run destroying its own evidence (L-09). Done** — D-22. The
refusal names what is already there and runs before the first query, so it
costs nothing; `--replace-places` is the deliberate override. It earned itself
within the hour: it caught the second search in
`runs/20261103T092105Z-bins-offline` and it is what kept
`runs/20261103T091829Z-bins-check`'s collision from overwriting evidence as
well as wasting queries.

**2. Persist candidate density, binned at the profile's resolution. Done** —
D-23, as one joined table rather than a density file beside the profile,
because the reading a day is made from is terrain and density together and two
files would leave the join to whoever read them. Four decisions it settled: the
terrain is recomputed rather than copied or joined in; the rest rule's accrual
is carried per kilometre as a third dimension, with no day boundary and no
final-hour exclusion because neither exists at §3; the speed model and rest
rule arrive as callables so `places` keeps its one dependency; and
`rest_sheltered` counts only what a tag *establishes* to be roofed.

Verified offline from the warm cache: per-bin counts sum exactly to each
category's `found`, and all four clusters are visible without arithmetic —
km 0–1 (75, Bardo), km 19–20 (15, the fortress), km 56–57 (14, Krzyżowa),
km 63–65 (193, Świdnica).

**Still open from this task: the attraction-density correlation was not
measured.** The data to do it is in hand — `runs/20261103T092105Z-bins-offline`
holds attraction, food and supplies binned over the same kilometres — and the
question is whether an attraction count predicts where services will be found
before those categories are queried, which matters for a long route where every
category costs a query. A negative result is as useful. It needs no network and
blocks nothing.

**3. Discover the categories a day needs. Done** — all five queried and
cached. `rest` was probed last, at five tag filters over three chunks of 215,
205 and 170 statements: 501 elements in 224 s, no fault. D-24 has since
restranded those entries and will re-send the category as two chunks of 300 and
285, which will be the largest shape this project has sent.

It inverted the plan's own "extend the category before the run" instruction,
deliberately: the instruction exists so a run does not measure a category
nobody wants, not so nobody looks first. Querying wide once and reading the
tags is what settled the extent on counts rather than guesswork — and the
answer was **do not narrow**. Benches are 315 of 498 and look like the obvious
cut, but `shelter` and `bench` share one tag filter so dropping them saves no
query cost, and the measured longest gap is 8.6 km at km 24.1–32.6 either way.
What the data did justify is `rest_sheltered`: 76 of the 498 are established to
be under a roof, and the bin at km 63–64 holds 161 rest places of which 5 are.

**4. Let §6 use it. Done** — `match-stops` (D-25) and `propose-areas` (D-27).
Both §6 rules that no run had ever exercised now have a tool, and both were
exercised on measured data rather than hypothetically.

`match-stops` resolves a whole day in one call, because `validate` never reads
a stop's `at_km` at all and never will: a stop naming a place eight kilometres
away passes every check, so the arithmetic has to happen once, in one place,
with one event. It rewrites the day and writes it to `plans/day-<n>-stops.json`.

Exercised against the warm cache over `example/single-day.gpx`, and it changed
two decisions this file had already made by hand:

- **A matched place needs an offset bound of its own**, 500 m (A-14), separate
  from the category radius. Without it the first run sent the km 36.32 break to
  *Platforma widokowa pod Wroną*, 915 m off the track, for a fourteen-minute
  break — because `attraction` is searched at 2.5 km and nothing bounded the
  detour. The corridor is how widely the route was searched; it is not how far
  a rider will ride for a break, and no detour is costed anywhere here. 500 m
  is a kilometre out and back, which is what the along-track tolerance already
  allows.
- **The tie-break is one reach cost, not an order between two distances**
  (A-15): `2 × offset_m + |delta_m|`, the detour doubled because it is ridden
  out and back. The lexicographic "offset before delta" this file recorded gave
  the meal *Pub Wacuś* at +0.95 km and 69 m off, trading three and a half
  minutes of riding for a hundred metres of detour. The reach cost gives *Dom
  pod twierdzą* at +0.02 km and 170 m off — which is the match this file's own
  hand analysis had expected, and the evidence that the rule is right.

The two rest stops stayed positions and now carry a `StopSearch` naming what
was searched, at what radius, what the run never searched, and the nearest
candidate of each. That is the slice's first done-condition met, on this
artifact — which has no `rest` category, so the real run needs `rest`
re-queried (D-24 stranded it).

**The area allowance is built too** — `propose-areas`, D-27, A-16. The rule as
implemented:

> Background is the mean count per occupied kilometre for the category. A
> candidate window is a maximal run of kilometres at or above twice that,
> extended outward while kilometres stay at or above the background itself. It
> becomes an allowance when it holds enough candidates to fill the allowance at
> ten minutes a look — six for an hour. The score is `Σ wᵢ / span` places per
> kilometre and `Σ wᵢ / (span × 2r)` per square kilometre, every `wᵢ` being 1.

Measured on this route it returns **km 0–1 (75 candidates, 75/km, 15/km²)** and
**km 63–64.651 (193, 117/km, 23/km²)** against a background of 9.67 — Bardo and
Świdnica, and nothing else. Factors of 2, 3 and 4 return the identical pair, so
the constant is not load-bearing over that range, which is the property `≥ 40
in one kilometre` could never have. The core-plus-shoulder window is what
recovers km 63–65 at 193 where a bin threshold clipped it to km 64–65 at 178.

Honest caveat: this route does not discriminate between that rule and the
absolute `≥ 40`. Both pick the same two centres. The relative rule wins on the
indifference band, not on this route's answer.

**The allowance is an input, not a derivation.** `--allowance-min` defaults to
60 and the density answers only whether the stretch can absorb it; the
occupancy bound is then derived from the allowance rather than being a constant
someone has to defend. Deriving a *duration* from a count would propose thirty
hours for Świdnica.

Two further points settled with it. **The weights stay in the sum even at 1**,
so `rank-candidates` drops in without a rewrite — and `heritage`, `wikidata`
and `wikipedia` are already in `KEPT_TAGS`, so a first weight needs no
research. **Weighting happens at read time, never in the bins table**: the
table is per-track and shared by every run over that track (D-23), while
`interests` is per-request, so weights written into it would hand the next run
someone else's preferences.

Deliberately not taken: summing every category into one "interestingness"
figure. A bench and a museum both scoring 1 measures *built-up*, not
interesting. If that figure is wanted it should be named for what it measures —
settlement density, from `food + supplies + rest` — and used as context for
other findings rather than as a reason to stop.

And the isolated essential — one shop in a 30 km stretch — is **not** a density
finding and no density rule will ever surface it: its density is near zero.
That is the gap machinery (`places.gaps`, `longest_gap`,
`DEFAULT_GAP_WARNING_KM`), and it belongs in a day's uncertainties or as a
stop. Two findings, two mechanisms, rather than one score made to mean both.

**5. Update the skill. Done.** The instruction that stood between the run and
its purpose is gone: `.claude/skills/plan-trip/SKILL.md` said of `overnight`,
`water`, `food` and `supplies` that they "belong to §4, which does not run
here, so do not query them for completeness' sake", and a session following it
could not do task 3. The rule is now keyed to what the *day* turns on —
`food`, `water`, `supplies` and `rest` for any day being scheduled,
`attraction` where the request shows an interest in sights, `overnight` only
when a boundary is actually being chosen — and the skill names no chunk width,
because D-24 left none to name.

Five further edits it needed, four of them foreseen:

- **A new step 6, "Resolve the breaks against what was found"**, between the
  schedule and the plan draft, which did not exist in the skill at all. It
  carries `match-stops` and `propose-areas`, says why it must not be done by
  hand — `validate-plan` sums stop durations and never reads a stop's `at_km`
  — and says that research outranks the tool, since `match-stops` reads the
  discovery pass and not the worker's result. Steps 6–9 renumbered to 7–10.
- **The "call this once per run" bullet** now points at D-22's refusal and
  `--replace-places` instead of asking the agent to copy `places/` aside.
- **The `derived: true` transition stated whole**, so "once research matches
  it" cannot be read as licence to lengthen the stop: `derived` becomes false,
  `source_ids` gain the category's sources, `at_km` becomes the place's,
  `after_h` is recomputed, `duration_min` is unchanged.
- **The §5 research budget**, which the skill still described as one pot while
  procedure §5 had already required a depth and a bound per purpose. One brief,
  two bounds, and a worker that exhausts one does not borrow from the other.
- **Unforeseen: a gateway fault is not a bad query.** Today's four 502/504s
  would have invited exactly the wrong correction — narrow the category, lower
  the budget, drop it from the plan — so the skill now says the remedy is to
  wait and ask again, and that a category which still will not answer is
  `found: null`, unknown rather than empty.

**It also forced two documentation changes outside the skill**, because a rule
changed rather than only a tool arriving. Procedure §6 still read "nothing has
been looked up there and nothing is known to exist (A-13)" as the standing
statement about a derived break — the exact sentence this slice removes — so
its §6 now states the two outcomes, what an unresolved break may no longer
claim, and that resolution never changes a duration. docs/specification.md
§D-14 carried the same stale claim and now says the same thing.

**And it found a real defect in task 4's own code.** `match-stops` set the
`search` block on an unmatched stop but left the stop rule's original note
standing, so the stop read "Nothing has been looked up here" in the field a
reader sees first while carrying a search block that contradicted it — the
precise failure the slice's first done-condition names. The note is now
rewritten from the search: what was searched, within what bounds, what the
nearest candidate of any searched category was, and which categories the run
never searched, so the prose and the fields cannot disagree. The stop rule's
own wording gained "yet", since it is written before anything is searched.

### Files slice 4 has to change

Named so a later session does not have to rediscover them:

- `src/gpx_to_trip/overpass_cache.py`, `src/gpx_to_trip/overpass.py` and
  `src/gpx_to_trip/geo.py` — **done**: the cache and its seam, and
  `decimate_indices` for the chunk spans.
- `src/gpx_to_trip/places.py` — **done**: the `rest` tags, `KEPT_TAGS`,
  `route_bins`, `RouteBin`, `RouteBinTable` and `is_sheltered`.
- `src/gpx_to_trip/cli.py` — **done**: the D-22 guard, `--replace-places`,
  `--route-bin-km`, `--ascent-threshold-m` and `_write_route_bins`.
  `PROFILE_PLACES_BIN_KM` is unchanged at 15 and stays that way.
- `src/gpx_to_trip/models.py` — **done**: `StopSearch`, `StopSpan`,
  `NearestCandidate`, `StopAlternative`, the three new fields on `PlannedStop`,
  and `derived`'s docstring, which now states the whole transition instead of
  asserting that nothing has been looked up.
- `.claude/skills/plan-trip/SKILL.md` — task 5 above.
- `docs/trip-planning/procedure.md` — only if a rule changes. §3's density
  finding, §6's break-matching and §6's area allowance are already written;
  this slice exercises them rather than adding to them.
- `src/gpx_to_trip/validate.py` — **done**: both checks taken.
- `src/gpx_to_trip/places.py`, `schedule.py`, `cli.py` — **done** for task 4:
  `match_stops`, `StopPosition`, `StopMatch`, `reach_cost_m`,
  `riding_h_at_km`, and the `match-stops` subcommand.
- `docs/specification.md` — D-20, D-21, D-22 and D-23 are **done**. What
  remains: an A-entry for the cluster rule, which is deliberately not recorded
  until it is built, A-12/D-14's second outcome, and the §5 research budget's
  per-purpose bound stated below. D-25, D-26, A-14 and A-15 are **done**, and
  A-13 is marked spent.

### Decisions slice 4 settled

Recorded here only as a list of what not to re-open; each one's reasoning is in
its `D-` entry or in the run note that measured it.

- **Along-track tolerance: ±1.0 km, symmetric, one figure for every category.**
  Not the category's offset radius, which measures a different distance. Three
  reasons: A-12's marks are an hour apart so two can never compete for one
  place; 1 km is ~4 min of riding against a 15–25 min break, so the match
  cannot distort a schedule the riding time determined; and it is measurable
  from `places/places.json` alone, so a match is reproducible before a schedule
  exists. A tolerance in riding *minutes* is more correct and was rejected: it
  couples matching to the speed model, so re-running the model would change
  which places matched.
- **A matched stop takes the place's `at_km`**, and the schedule is recomputed.
  A stop at a place is at the place. "Keeps the position the rule gave it" is
  about not hunting for a place, not about refusing a ≤1 km correction.
- **A matched stop's `duration_min` does not change.** A-12's budget is fixed;
  matching changes the name and the source. Otherwise every match inflates the
  day.
- **Tie-break within tolerance: named first, then smallest `offset_m`, then
  smallest |Δkm|.** `offset_m` is a straight line and never reported as a
  detour cost. One place matches one stop; a second break near it stays a
  position and says the nearest match was taken.
- **Category-to-stop-kind mapping**, as the skill's guidance and not a code
  rule, the same boundary `rank-candidates` draws: `rest` → {rest, food,
  supplies, attraction}, `meal` → {food, supplies}. **Water is not a match
  target** — it lands as the day-level service gap §3 already measures, because
  a 400 m-radius tap dressed up as a break is worse than a stated gap.
- **The density artifact**: one joined table at
  `places/route-bins-<track>.json`, 1 km rows, response width unchanged at
  15 km — the `inspect-route` precedent. D-23.
- **The `rest` category's extent**: the six filters as probed, not narrowed,
  with `rest_sheltered` derived from the kept tags. Task 3 above says why.
- **A cluster area is carried in a `StopSpan` submodel** on `PlannedStop`, not
  in `notes` prose: §6 requires the density *measured and reported*, and prose
  puts the figures past every check. `at_km` stays a point, so every existing
  arithmetic path is untouched.
- **The unmatched stop's negative result is a `StopSearch` submodel**, for the
  same reason: the done-condition names figures the reader must get off the
  stop.

### Decisions slice 4 still has to make

The four that stood here are answered; what remains is below them.

- ~~**Does the matching happen in code or by hand?**~~ In code: `match-stops`,
  D-25. The reason stands as recorded — `validate` never reads a stop's `at_km`
  ([validate.py:266](src/gpx_to_trip/validate.py#L266) sums `duration_min` and
  nothing else), so a stop claiming a place eight kilometres away passes every
  check, and per-position calls could not apply "one place answers one stop" at
  all.
- ~~**How the area allowance and the established visit coexist**~~ — the right
  shape, D-26: `alternatives` on `PlannedStop`, a `StopAlternative` rather than
  a nested `PlannedStop`. Every check sums `day.stops` and nothing else, so the
  exclusion is structural and no check has to remember it. A self-referencing
  model was tried and rejected: it serves a schema whose root is a bare `$ref`,
  which is what `schema` hands the planning agent.
- ~~**What chunk width the skill names**~~ — none, D-24.
- ~~**What makes a cluster a cluster**~~ — the relative window rule under task
  4 above, not an absolute count. Measured, and insensitive to the factor over
  a 2× range.
- ~~**Whether `validate` gains checks for the done-conditions**~~ — both taken:
  `derived_stops_report_their_search` warns, `area_stops_name_their_density`
  fails. Neither reads a stop's `at_km` against the place it names; that stays
  in `match-stops`.
- **How the water gap is carried.** An entry in the day's `uncertainties`,
  naming the 400 m radius, and the day is **not** provisional: §6 is explicit
  that a caveat which does not block the day is not a blocker, and a rider on a
  65 km day carries bottles. Still to be done in the run.

Done when, all observable in the closed run directory:

- **No stop claims nothing is known where something is.** Every rule-placed
  break either became a discovered place in reach of its position, or says what
  was searched for within what radius and along how much track, and found
  nothing. A break that stays a position is a correct outcome; one that reads
  "nothing is known to exist here" while discovery found a café 400 m along the
  road is the failure this slice exists to remove.
- **A stop that could not be matched says so usefully.** Not "nothing was
  looked up here" — which is now untrue, because something was — but which
  categories were searched, at what radius, and what the nearest thing of each
  was and how far along the route it fell. The rider can act on that; the
  current sentence only warns them off.
- At least one stop is a **cluster area** carrying its measured density and an
  estimated duration labelled as an estimate, not a visit to one place chosen
  from the cluster.
- ~~`events.jsonl` shows the cache working~~ — **met**, in
  `runs/20261102T211911Z-cache-warm`: `attraction` 68 398 ms live against
  `water` 0.1 ms cached, and the two `water` source records carry 21:18, the
  probe's retrieval time, while the live categories carry their own. A failed
  query is never cached, and an empty answer is still confirmed under a warm
  cache. The slice's own run has to show the same.
- ~~The density artifact holds per-bin counts per category at 1 km, and the
  four clusters are visible without further arithmetic~~ — **met**, in
  `runs/20261103T092105Z-bins-offline`: km 0–1 (75), km 19–20 (15), km 56–57
  (14), km 63–65 (193), and the per-bin counts sum exactly to each category's
  `found`. The slice's own run has to show the same.
- Each category reports `found: n`, `0` or `null` distinctly, and an empty
  answer was re-queried before being believed (L-04).
- `claims_have_sources`, `source_ids_resolve` and
  `provisional_days_name_their_blocker` pass; `validate-plan` exits `0`; the
  run closes `complete`.

**The risk this slice was most likely to find, now measured.** A *narrow*
radius produces the biggest query, because spacing is derived from the radius
and cost is bound by statement count. `water` at 400 m gave 300 m spacing, 152
and 25 vertices over two chunks against `attraction`'s 27, and no
narrow-radius category had ever been run live. Probed alone in
`runs/20261102T211628Z-water-probe`: it answered in 99 s and 41 s, with no
fault. The caution L-05 attaches still holds and is not retired by this — five
water points over 64.7 km, four of them in the last 1.3 km, is also the shape a
false negative takes, and only local knowledge settles which it is. `rest` is
the one category left to probe, at 600 m.

**Research stays one brief, with a bound per purpose rather than one pot.**
Procedure §5 now requires depth and budget to be set per purpose and not shared,
because the cheap question eats the dear one: confirming café hours would spend
the budget that establishes whether a fortress is worth the detour. So the brief
carries a deep bound for the sights and a shallow one for services — and
"shallow" here usually means none at all, because for food, water and resupply
the discovery pass has already answered the question the day asks. A service is
researched only where the day turns on it: one shop across a long gap, a stretch
whose only water is a single tap. Splitting the purposes across separate workers
is the better shape and is the slice after this one; one brief with two bounds is
what keeps this slice thin without letting the purposes compromise each other.

**6. Run the slice. Done** — `runs/20261103T173718Z-single-day`, closed
`complete`, 32 artifacts, `validate-plan` exit 0 with 12 of 13 checks passing
and one preference warning. Every done-condition above is met and auditable
from the directory.

What the run established that no earlier run could:

- **Searching the whole day cost nothing.** All five categories, seven chunks,
  **zero live requests**, 2.4 s. The `overpass_query` events carry statement
  counts of 56, 304, 50, 88, 300, 285 and 54, every one `cached` with its own
  age from 741 s to 73172 s — D-21 and D-24 visible in one log. The source
  records carry those ages too, so the report shows the water answer as 20
  hours old and the rest answer as minutes old without anyone saying so.
- **Two of three breaks became places.** The break at km 10.88 took an unnamed
  picnic site at km 10.54, 43 m off; the meal at km 21.867 took *Dom pod
  twierdzą* at +0.02 km, 170 m off. Both kept their derived durations exactly.
- **The third break stayed a position, and both reach bounds did different
  work on it.** At km 36.32 the nearest `rest` place is 74 m off the track but
  **+1.80 km along it**, and the nearest `attraction` is **+0.13 km along** but
  1470 m off. Either bound alone would have admitted one of them. That is the
  clearest evidence the slice produced that the two measurements are not
  interchangeable (A-14).
- **D-26 was demonstrated, not assumed.** With the hour in Świdnica nested as
  an alternative to the 40-minute church visit, the plan validates at exit 0 on
  a 7.255 h day. The same hour promoted into `stops`, nothing else changed,
  fails `hard_limits_respected` with `max_duration_exceeded` at 8.255 h against
  the 8.0 limit. Nesting is the difference between offering a rider a choice and
  being invalid for having offered it.
- **Research split its bounds and both were spent in full**: 18 retrievals for
  the sights, 3 searches for the one service the day turns on, no borrowing.
  Four sights established, two not, and Krzyżowa established as *unschedulable*
  — a 90–120 minute tour arranged by email, which is a finding, not a failure.
  The water gap stayed unknown after three searches, and the day is correctly
  **not** provisional for it.

**Three things the run taught, recorded as `lesson` notes in it:**

- **The reach cost cannot tell a roof from a bench, and at km 10.54 that was
  the whole question.** A picnic site 43.2 m off and a shelter 47.0 m off sit at
  the same kilometre; reach costs are 430.4 m against 438.0 m, so **7.6 metres
  of noise** chose between them. In rain the shelter is far the better stop.
  `KEPT_TAGS` retains `shelter`, `covered` and `bench` precisely so the
  discrimination happens at match time, and match time is exactly where it does
  not happen. Where it lands: a tie-break term in `places.match_stops`. The
  shape that fits is the candidate weight `density_scan` already carries at
  1.0 — one weight per place, from its tags, serving both the window score and
  the match tie-break, which also absorbs the ranking question this slice
  deferred.
- **A matched unnamed place said nothing about itself.** The first
  `match-stops` call produced a stop reading "Unnamed rest
  (node/1394271217)" — which satisfies the done-condition to the letter and
  tells a rider nothing. Fixed during the run: `places.place_label` and
  `identifying_tags` now give "Picnic site (unnamed, OSM node/1394271217)", and
  a nearest candidate carries `what: "tourism=viewpoint"`. The done-condition
  should say a matched stop names what the place *is*.
- **My own brief broke the model boundary.** I gave the worker an output path
  inside `<run>/workers/`, so its unvalidated file entered the run by its own
  hand and `save-worker-result` wrote a second, checked copy beside it — two
  files, and nothing in the directory saying which the plan used. The boundary
  itself worked: it validated 6 candidates, 14 sources and 12 unsuccessful
  searches and raised nothing. Fixed in the skill, which now says the path goes
  outside the run, and in the worker definition, which now refuses a path
  inside one — the stronger fix, because a worker that cannot write into a run
  cannot bypass the boundary even when the brief is wrong, and the brief was
  wrong because I wrote it.

**Also fixed during the run, from a question about where the figures live:**
`propose-areas` recorded only its accepted windows, while `match-stops` records
its negative results in full. It now carries `core_per_km`, `background_per_km`
and a `rejected` list with the reason each stretch was turned down —
`places.density_scan` is the rule keeping what it rejected, and
`density_windows` is the thin wrapper over its `accepted`. On this route
`rejected` is empty, which is itself worth knowing: nothing cleared the
threshold and then failed the occupancy floor, so that path is exercised by
tests rather than by this run.

Deliberately not in this slice: `rank-candidates` and the systematic brief
selection, which improve inspectability rather than what the rider gets;
`propose-stages` and multi-day; daylight; `render-report`; the audit pass; a
second worker; and research-evidence snapshots.

**Acceptance, until there is a benchmark.** The done-conditions above are
observable in the run, and they say nothing about whether the plan is any
*good*. For this slice that judgement is the rider's, against their own
knowledge of this route — which is how the three query faults in slice 3 were
caught, and the reason that worked is that someone knew the area. It is not a
method, it does not scale past one route, and it is the thing slice 5 exists to
replace. Record what that judgement found in the run as `lesson` notes, because
until a benchmark exists they are the only measure of plan quality the project
has.

**The chief risk to the slice itself, carried over unfixed:** assembling a day
by hand is still the one step where a wrong figure passes every check, and this
slice adds stops rather than removing them. See *Tooling gaps the slice-3 runs
exposed*. If the assembly produces a single wrong figure, stop and build the
tool before finishing the slice.

Before it runs: read-only queries to the public Overpass API along one public
example track — POSTed, since the query is the request body — bounded by its
usage policy. Four of the five categories are already in the cache, so what
remains to send is `rest`, once its tags are settled. No request text is
searched (D-19).

### What slice 4's run exposed, for whichever slice takes it

Four defects the rider found reading the closed run's own report, recorded in
`runs/20261103T173718Z-single-day` as `lesson` notes. None is a wrong figure;
all four are the plan failing to say what it did.

- **A stop never says why it is where it is.** Every derived break's criterion
  is a riding-time mark and nothing else, and the kilometre is that mark
  interpolated within the leg it lands in. Elevation enters the *budget* —
  18.79 of the day's 57.57 stop-minutes came from 751.5 m of counted ascent —
  but never the *placement*. So the km 10.88 break landing immediately after
  the route's steepest kilometres (km 8–11 at 41.9, 76.4, 76.0 and 34.0 m) is a
  coincidence of the 1.0 h mark, not a decision, and the plan cannot say "stop
  here because you have just climbed". The rider expected the climb to be the
  reason, which is the reading the rule invites and does not support. Lands in
  two places: a stop's note stating its criterion and the terrain it follows,
  and — the larger question — whether placement should consider terrain at all
  rather than only budget. The second is a change to the rest rule and so to
  A-12.
- **`duration_min: 13.785585942258145` is false precision on a remainder.**
  It is `27.571 / 2`, what the budget has left after the meal takes 30, split
  between the two rest stops. It reads as a recommendation. Round it, and have
  the stop say what it is.
- **A stop placed on time looks forced to a distance, because it is.** The
  3.0 h mark fell at km 36.32 where the terrain is mild, 74.4 m across km
  30–37, so nothing about the route chose that kilometre and the plan does not
  admit it.
- **The source register's OpenStreetMap rows are machine-generated.**
  "OpenStreetMap food data near the route" comes from a format string, while
  `CATEGORIES` already carries human descriptions nothing uses — `rest` is
  "Somewhere to stop without a service." A row should read like "Cafés,
  restaurants, bars and pubs within 1.2 km of the route (OpenStreetMap)", the
  way the research rows already read. Lands in `_overpass_source`.

**The sharpest one, found by reading the run: the along-track tolerance is a
gate where it should be a cost, and it threw away a town.** Stop 3 stayed a
bare position at km 36.32, and 1.8 km further along the route sits Bielawa —
the km 38–39 bin holds 26 supplies, 15 rest places of which 7 are sheltered,
and 2 food. Several are *nearer the track* than anything the stop rejected for
being too far off it: a sheltered bus stop 14 m off at +2.06 km, a convenience
shop 37 m at +1.96, a park 61 m, and *Pizzeria Czapla* with a website and
opening hours 86 m at +2.15. All of it was rejected on the 1.0 km along-track
tolerance, not on the 500 m offset bound.

A-14's tolerance was justified by "1 km is about four minutes of riding against
a 15–25 minute break, so the match cannot distort a schedule the riding time
determined". That justifies a tolerance on **moving the stop**; it was built as
a **gate on candidate admissibility**, and those differ. A candidate 2 km
further along distorts nothing — the rider rides those 2 km regardless and only
the break's position within the day shifts. The gate runs before the reach cost
and so discards exactly what the reach cost exists to weigh.

One budget replaces both bounds, gated on the cost rather than on raw Δkm:

```
cost = 0.2 × |Δ along route| + 2 × offset_m      (metres of equivalent riding)

Bielawa Frankowskiego   0.2×2060 + 2×14   =  440   now admissible, ranks well
picnic site (stop 1)    0.2× 340 + 2×43   =  154   still the best match
viewpoint at +0.13 km   0.2× 130 + 2×1470 = 2966   still correctly rejected
```

One number instead of A-14's two, and it keeps what A-14 actually wanted: a
bound on how much a match may add, not on where candidates may be. Along-route
distance is cheap in both directions — a stop behind the derived position is
reached earlier, not backtracked to — and the small nonzero weight is what
still stops a match ten kilometres away from moving a break relative to the
fatigue that placed it. This supersedes A-14 and A-15 together rather than
amending either.

**And a second defect in the same stretch:** the day's water uncertainty says
no water was found from km 19.7 to km 63.4 and the rider should carry bottles.
True of the `water` category, which is taps and fountains — while Bielawa at
km 38.2 has 26 shops within 300 m of the route, several with recorded opening
hours. The service-gap finding never cross-references the other categories, so
the plan warns about 43.7 km of dry route as the rider passes a supermarket
43 m off the track. Lands in the gap report in `places`, which should say which
other categories cover a gap it reports.

Two more from the same run, both already recorded above: the reach cost cannot
tell a roof from a bench (7.6 m of noise chose a picnic site over a shelter),
and the density rule's background is a mean of raw counts while every figure it
reports is per kilometre.

### Slice 5 — a benchmark, so plan quality stops being one person's opinion

Not defined yet, and named here so the commitment survives this session. Its
core is establishing a benchmark: a way to say whether a plan is good that does
not depend on the reader happening to know the route.

Why it is the next thing after slice 4 rather than a later refinement. Every
check the project has asks whether a plan agrees with itself — procedure §8 is
explicit that the checks "do not confirm that it agrees with the world". Three
query faults in slice 3 passed every one of them and were caught by a rider who
knew the area; the 54.6 km "gap" that was really a broken query was measured,
binned, warned about and reported, all consistently and all wrong. That is
docs/vision.md § The riskiest unknown in practice: whether the reasoning holds
up is still unmeasured, and after slice 4 the plan will have more in it to be
wrong about, not less.

What it has to produce, at minimum: a route whose answers are known
independently of the tools, a statement of what a good plan for it contains,
and a way to run the workflow against it and see the difference. Whether that
is one reference route with a hand-written expected plan, several routes scored
on specific properties, or a set of regression fixtures over recorded
retrievals is exactly the design question the slice opens.

Two constraints it inherits. It cannot be a test over live retrievals, because
the answers change and the service is free and shared — recorded responses are
the only honest fixture, which is the safe half of the caching question under
*Does the cache extend to research?*. And a benchmark that only checks figures
would miss everything slice 3's faults were about; what went wrong there was a
retrieval returning a plausible answer, so the benchmark has to be able to say
"this plan is coherent and wrong".

### Where the slices got to

One paragraph each. The detail is in the runs and, where it became a rule, in
docs/trip-planning/lessons.md and docs/specification.md; restating it here
would be the duplication docs/vision.md forbids.

**Slice 1** (3.2) built `.claude/skills/plan-trip/SKILL.md` and walked
procedure §1, §2, §6, §8, §9 on `example/request.single-day.json`. It produced
`save-plan` (D-13) once the run showed the plan was hand-written, and the
derived stop budget (A-12, D-14) once it showed a day of riding being reported
as a day of touring.

**Slice 2** (3.3) added §5: one delegated brief to
`.claude/agents/research-places.md`, with `save-worker-result` (D-17) as the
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
is under § Orientation. L-03's figure, which unblocks the cache: **54 s** per
category over a 65 km route, reproduced across two runs, against 77–116 s while
the query was wrongly split in two.

Lessons L-04 to L-08 are promoted and carry their landing places. The
tag-retention finding landed as `places.KEPT_TAGS` and as *Systematic candidate
selection*, not as a lesson. Smaller fixes: the missing `discovery` note phase,
span errors that rounded a track length until the message contradicted itself,
and a worker told to run a command it had no shell for.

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
- [x] Cache the Overpass lookups along a track (D-20), with a per-query event
      in the run log (D-21). Only the lookups are cached: deterministic
      recalculation is cheap and reproducible, so caching a tool's output would
      add staleness risk for no gain.
- [ ] Reuse a previous run's worker results when replanning the same track,
      rather than researching again. Needs `derived_from` in the manifest and a
      freshness policy, so a reused finding is not presented as newly verified.
      Harder than it reads: see *Does the cache extend to research?* below, where
      the slice-3 runs show the freshness policy has to be per claim rather than
      per retrieval, because one page carries both a description that never
      changes and an opening time that changes without notice.
- [ ] Group runs above the run directory when more than one trip is planned at
      a time. A-08 assumes one; until that breaks, the timestamped run id and
      the manifest status are enough.
- [ ] **Profile where a run's tokens go, before trying to spend fewer.** The
      event log records duration per call and nothing records context cost, so
      the two resources this project actually spends are half measured. They
      diverge sharply: the `rest` probe cost 224 s and almost no tokens, while
      hand-assembling a day costs many tokens and no wall clock. A profile that
      shows both axes separates the slow work from the expensive work, and they
      are not the same work.

      Tokens are spent by the harness, not by the package, so nothing in
      `src/` measures this and nothing in it should try. The figures land in
      the run directory, where this project keeps its evidence — a usage record
      beside `events.jsonl`, written by harness configuration. Keyed by
      procedure phase, the vocabulary `append-note --phase` already defines,
      because "what did discovery cost" is the question and "what did message
      14 cost" is not.

      Four counters, not one: fresh input, cache creation, cache read, output.
      Prompt caching makes re-reading the docs at session start nearly free, so
      a single total would report startup as a major cost centre and prompt
      exactly the wrong edit — trimming the documentation a session needs.

      Per-call attribution is not available and the record has to say so: a
      tool result's cost appears in the following request, so the honest unit
      is a turn, and a per-call figure is an approximation from diffing
      cumulative usage. Good enough to find waste, not good enough to cite.

      The figure worth having is comparative, not a breakdown. A single run's
      split across prompt, docs and tool results is guessable. The same phase
      measured across runs says whether discovery is inherently expensive or
      whether one run read something it should not have. The one absolute
      number that would change a design decision is **context spent on evidence
      that did not reach the plan**: slice 3 put 406 candidates through
      discovery and six into the brief, and the cost of that discard is the
      quantitative argument for `rank-candidates` below that this file
      currently makes in prose.

      Recorded as profiling, never as a budget, and the intent stated next to
      the numbers. A target would push toward reading fewer artifacts, which is
      backwards for a project whose thesis is that figures come from evidence
      rather than memory.

#### Tooling gaps the slice-3 runs exposed

Every ad-hoc script a planning run needs is a tool that should exist. Slice 3
was walked twice and needed four scripts plus a dozen one-line readers of the
run's own files; each is listed here with what it stood in for. The test for
whether one matters is not how awkward it was: **a figure that reaches the plan
or the report has to come from a tool, and a figure that only informs the
agent's judgement may come from a script but is never cited as evidence.** The
prominence ranking in the second run was the latter and is recorded as such.
The plan assembly below was the former, which is why it comes first.

- [ ] **Assemble a day, rather than hand-copying one.** Nothing between an
      `evaluate-day` response and a valid `Plan` is a tool. The skill forbids
      retyping a figure and says why — "neither `save-plan` nor `validate-plan`
      can catch it: one checks the structure, the other checks the plan against
      itself, so a consistently wrong figure passes both" — and that leaves
      hand-assembly as the single place in the whole workflow where a wrong
      number passes every check. Both runs used a ~150-line script to copy
      values across, which mitigates the risk without removing it. A tool
      taking the day's schedule response, its stops and its uncertainties, and
      emitting the `DayPlan`, removes the class of fault entirely. `save-plan`
      validates a draft; this is what would build one.
- [ ] **Re-derive `places.json` from a run's recorded raw responses, offline.**
      This is how the per-bin counting fix was verified against the real
      407-element answer without a live query, and it needed a script that
      monkey-patched `fetch`. It is also the honest half of the caching
      question: replaying recorded evidence to re-test our own parsing is not
      the same as replaying it as current fact, and only the first is safe.
- [ ] **Read a run back.** The run directory is the project's deliverable and
      no tool inspects it. Listing the tool calls with their durations, the
      notes by phase, the worker results and the plan versions was done three
      times with inline Python. Related to the event-log aggregation item
      above, but smaller and needed sooner: this is `cat` and `jq` today.
- [ ] **Show the query without sending it.** Diagnosing the `around` fault
      meant reading a query out of a closed run directory, because there is no
      way to see what `find-places-along-route` would send. A dry run would
      have shortened that investigation and costs nothing to the server.
- [ ] **Query what discovery found.** Named candidates within a radius of the
      track, candidates inside a span, counts per tag — all needed repeatedly
      to build a brief, all done by hand. `rank-candidates` below covers the
      ranking; this is the plainer need underneath it.
- [x] **Bound a request by its statement count** — done, D-24, and the
      per-category chunk width it was first written as is not needed: with the
      budget global and the width derived, there is no per-category parameter
      left. It cost `food` and `rest` their cached entries and kept
      `attraction`, `supplies` and `water`, the budget having been set to
      water's proven 304.

- [ ] **The cache location follows the run, which makes a cold cache silent.**
      `_places_cache` derives `.cache/overpass` from `run.path.parent`, so a run
      created under a different `--runs-dir` — a scratch directory, a second
      checkout — shares nothing with the warm cache and re-queries every
      category live, with no indication beyond the timings that it is doing so.
      That cost about four minutes of needless querying on 2026-11-03. The
      sharing rule is right and the default is right; what is missing is that
      a miss on a query some *other* cache root holds is invisible. Options: an
      `--cache-dir` default anchored to the repository rather than to the runs
      directory, or a line on stderr naming the cache root at the start of a
      call, which is the cheaper half and would have caught this immediately.

- [ ] **Back off properly on a gateway fault.** `DEFAULT_RETRY_AFTER_S` is 5,
      and a 502 or 504 from the public endpoint means its queue is full — the
      server's own status page asks for exponential backoff, doubling. A retry
      five seconds later hits the same full queue and then the whole category
      is given up on, which on 2026-11-03 cost three attempts at `rest` chunk 2
      and left the category unusable while the query itself was fine. 429 is
      different: it carries `Retry-After` and that is already honoured. What
      this wants is a longer, doubling delay for the gateway statuses, and
      probably more than one retry, since the cost of waiting is far below the
      cost of re-querying a category from scratch.

#### The first run on a track waits five minutes, and the wait is usable

A cold cache costs five categories at 60–90 s each, about five minutes before
the agent has anything to plan with. The cache makes that a once-per-track
cost, which is why this is a sequencing item and not a performance one. Nothing
here is an argument for parallel queries: Overpass's usage policy asks for
minimal concurrency against the public endpoint, this repository commits to
respecting third-party service terms, and the saving would be about two minutes
once per track.

- [ ] **Start discovery before §1 finishes, and spend the wait on the
      request.** Discovery needs the track, which §0 has. It needs the category
      list, which depends on the rider's interests — but only for `attraction`.
      A riding day turns on `food`, `water`, `supplies` and `rest` whatever the
      rider is interested in, so those four can be sent on the track alone
      while §1 establishes the interests that decide the fifth. The wait is
      spent on the conversation that was going to happen anyway, no query is
      wasted, and the ordering is forced by the data rather than chosen for the
      interface. The mechanism is a background call; no new infrastructure.
- [ ] **Define what happens when a query fails mid-conversation.** The cost of
      interleaving: Overpass failing on chunk 2 of 3 while the rider is
      answering a question about preferred daily distance. Surface it
      immediately rather than finishing the question first — a failed category
      changes what the rest of the run can claim, and a run that buries that
      under a conversation ends with a gap nobody noticed.
- [ ] **Say what is happening, and never imply work that is not.** Per-chunk
      progress on stderr already states the category, the chunk, the vertex
      count and the radius, which is a true statement about a call in flight.
      What it should add is the cache's age on a hit, because that is the figure
      the rider's trust rests on. A spinner implying work the run is not doing
      is the one interface move this project cannot make, given that its whole
      posture is that unknown is reported as unknown.

Where this lands: the interleaving is a step-ordering change in
docs/trip-planning/procedure.md §3 and in the skill, not a code change. The
cache-age line is `cli`. If cold-start latency ever genuinely matters beyond
this, the answer is a local Overpass instance or a regional extract, not
concurrency — milliseconds per query, no policy question, no staleness. That is
a real option for a project that only ever asks about one region.

#### Systematic candidate selection

Discovery positions hundreds of candidates and a research brief can afford a
handful. Slice 3 chose six of 406 by hand, on criteria stated in prose, with
nothing able to check them — the selection is the least inspectable step in the
whole workflow, and it decides what the plan can possibly know.

The data to decide it deterministically is now kept: `heritage` and `ref:nid`
give listing status, `wikidata` and `wikipedia` give a prominence signal, and
`name` separates a mapped object from an anonymous one. What is missing is the
rule.

- [ ] `rank-candidates` — a subcommand of its own, reading a run's
      `places/places.json` and writing the ranking back into the run. Not part
      of `find-places-along-route`: the query is the expensive, rate-limited
      part and the ranking is pure computation over its output, so re-ranking
      with different weights or a different span must not cost a live query.
      As its own call it also lands in `events.jsonl` with its parameters,
      which is what makes the ranking a brief rests on reproducible. The name
      says the boundary: code **ranks**, the agent still **selects**, and a
      selection that departs from the ranking states why.
- [ ] Rank from the kept tags and the geometry: listing status, whether the
      object is named, distance from the track, and the span it falls in.
- [ ] Detect clusters, and treat this as part of the ranking rather than a
      later tidy-up. 80 wayside chapels in the first 1.5 km around Bardo and
      about 200 objects in the last kilometre in Świdnica each say one thing,
      not hundreds; a ranked list that does not recognise them is as unusable
      as an unranked one.
- [ ] **Bin the candidate counts at the profile's resolution, and persist
      them.** This is what makes cluster detection mechanical instead of a
      judgement, and it is the original intent behind the name
      `PROFILE_PLACES_BIN_KM`. The per-bin counts exist only in the response,
      at a 15 km default chosen for D-10's stage-boundary question — "is there
      somewhere to stay in this stretch" is a coarse question, and "where do I
      spend an hour" is not. On the slice-3 route 15 km bins report
      "km 60–75: 200" and hide that 178 of them are inside one kilometre, and
      "km 0–15: 89" while 75 are in the first. At 1 km the same data names four
      clusters outright: km 0–1 (75, Bardo), km 19–20 (15, the fortress
      complex), km 56–57 (14, Krzyżowa) and km 63–65 (193, Świdnica).
      `inspect-route` already has the right shape — a coarse profile in the
      response, every bin at 1 km in the saved artifact. `find-places-along-route`
      has the coarse summary and nothing binned in its artifact at all.
- [ ] Decide where the joined view lives, and do not join it by mutating
      `route/profile-*.json`. Terrain and density together is the view §6
      wants — flat and dense is a stop, steep and empty is not — but §2 writes
      the profile before any place is known, so §3 would have to go back and
      edit another step's artifact — the same fault as L-09, one step out.
      The density belongs in its own artifact beside the places, or in whatever
      `rank-candidates` emits, with the profile left as §2 wrote it.
- [ ] Report a cluster as a candidate in its own right, not merely collapse it.
      A dense historic centre is an area worth an hour, which procedure §6 now
      prefers over committing the day to one place inside it, so the ranking
      has to be able to emit the area alongside the individual candidates and
      carry its measured density. This is the overnight rule (R-04) applied to
      sightseeing, and it needs a modelling decision first: `PlannedStop.at_km`
      is a point, an area spans kilometres, and there is no `from_km`/`to_km`
      on a stop. For a cluster at the route's end a point is adequate; for a
      town mid-route it is not. Slice 4 answers the modelling half with a
      `StopSpan` submodel; what stays open here is the ranking *emitting* the
      area alongside the individual candidates.
- [ ] Pass `website` and `opening_hours` into the brief where discovery already
      has them, so a worker's budget goes on what is not already known.

What a first ranking must not do, measured on the slice-3 re-run rather than
supposed. Scoring 406 candidates on `heritage`, `ref:nid`, `wikidata`,
`wikipedia` and `website` put Kościół Pokoju first — it holds the only
`heritage=1` on the route — and Fort Ostróg seventh, which is right. It also
put **Twierdza Srebrna Góra 39th**, the largest and most visitable site
anywhere on the track, because nobody has tagged it `heritage` or `ref:nid`;
and seven of its top ten sat in Świdnica at km 64.65. So the tags measure how
completely an object is mapped, which correlates with significance and is not
the same thing. A ranking is a candidate generator to be read, never an
ordering to be trusted: spread along the route and cluster collapsing have to
bind it, and the agent's departure from it is a legitimate outcome rather than
an error to be designed out.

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

#### Does the cache extend to research?

Partly, and the part that does is not the part that looks obvious. Three things
get conflated under "cache web research", and they have different answers.

**Search result lists — no.** A search is not a source at all (§ Source
records: "A search that found nothing is not a source"), the result list is
volatile, and it is the cheapest unit in the budget. Nothing to gain.

**Fetched pages, replayed as current fact — no**, and this is where research
differs from Overpass. The Overpass cache is defensible because OSM facts are
comparatively stable and an entry can be dated and labelled. What §5 establishes
is the volatile class by definition: opening hours, seasonal closures, ticket
prices, whether a place can be entered. Replaying those would manufacture the
exact failure this project exists to prevent — a confident claim whose basis
expired silently. For the Overpass cache, "distinguishable from a fresh answer"
is a sufficient safeguard; for an opening time it is not, because a stale hour
is not merely old, it is wrong.

Two measurements from the slice-3 runs, rather than a supposition:

- OpenStreetMap's own `opening_hours` for Kościół Pokoju covered April to
  October. The real November hours are 09:00-16:30, two and a half hours
  shorter in the afternoon. A cached value, served confidently, would have put
  a rider at a closed door.
- `spitzberg.pl` for Fort Ostróg **was** a stale cache, served by the open web:
  a page last updated in November 2022, publishing an April-to-June season. The
  correct behaviour was to refuse to plan on it and say why. Any cache we build
  must make that refusal possible, which means the age has to be as visible as
  the content.

The cost case is weak anyway. L-03 is about lookups that repeat along a track
and across replans of one route; research runs once per plan, ten to twelve
retrievals, a few minutes. That is not the expensive part relative to what it
buys.

**Fetched content kept as evidence, never replayed — yes, and there is a real
gap.** Note the asymmetry the slice-3 runs make visible: §3 keeps the exact
query *and* the unmodified response body, while §5 keeps a `Source` record with
a URL and the worker's paraphrase. So the step whose claims are most
contestable is the one where nothing preserves what the source actually said.
If `forty.pl` changes its timetable, "guided entries at 10:20, 11:00, 12:00" is
unfalsifiable. R-05, D-12 and "disclose when an original source could not be
inspected" all point the same way.

- [ ] Snapshot what a research retrieval returned, as audit evidence that is
      never read back as fact. Extracted text with a content hash and
      `retrieved_at`, not a mirror of the page — proportionate to the audit and
      consistent with respecting third-party licences. `runs/` is git-ignored,
      so snapshots stay local; committing them would be a licensing problem,
      keeping them is not.
- [ ] Decide where it lives. It cannot go in `src/`: the fetch happens in a
      tool the package does not own, and core logic has to work without an
      agent framework. The package can define the format; the harness layer has
      to write it. This is the first thing in the project wanting to persist
      evidence from outside the package, and it is worth deciding deliberately
      rather than by accident.
- [ ] Cheapest version first, available with no infrastructure at all: require
      the decisive line verbatim in each `Source`'s `claim` or `limitations` —
      "listopad - marzec 10:00-17:00, guided entries to 15:50". That captures
      most of the audit value for the cost of a sentence in the worker's
      definition, and `save-worker-result` already validates the records.

**If a reuse cache is ever built, its granularity is the claim and not the
page.** One page carries both "an 18th-century Prussian mountain fortress",
which does not change, and "58 zł, last entry 15:50", which changes without
notice. A per-URL expiry cannot tell them apart, so it would either discard
stable description or serve stale hours. That makes the existing item above —
reusing a previous run's worker results, with `derived_from` and a freshness
policy — a per-claim problem rather than a per-fetch one, and the reason it is
harder than it looks.

**Replaying our own recorded responses is a different thing and is safe.** The
slice-3 fix to the per-bin counts was verified against the real 407-element
answer with no live query, by replaying the run's stored body through the
parser. Re-testing our own parsing against kept evidence is not replaying that
evidence as current fact; only the second is unsafe. See the tooling-gaps item
for re-deriving `places.json` offline.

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
