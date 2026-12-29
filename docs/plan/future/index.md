# Future versions

Proposed directions, not commitments. PLAN.md § Where the rest of the plan
lives says when this folder is read: when a version reaches it, not before.
V2 has reached it: v2.md and direction.md are what PLAN.md § V2 scope is
cut from; nothing in V3 or later is a prerequisite for it. Reprioritise it from
experience with the working workflow and actual trips, and do not implement a
future feature unless it is part of the active task.

## How it is organised

One file per version. V3 and V4 each in two parts: **Product** (what a rider
or an organiser gets) and **Engineering** (the notes behind it: tooling gaps,
design questions, measurements). V2 by category instead (owner, 2026-12-25),
eight from the backend to development tooling. An item is in exactly one
version's file.

| File | Version | Holds |
| --- | --- | --- |
| [v2.md](v2.md) | V2 — The planner as a core: a typed backend, its frontends and experiments | the backend and its runtime, the frontends, testing and evaluation, what a request and a plan hold, discovery, research, the day's schedule and multi-day, development tooling |
| [v3.md](v3.md) | V3 — Broader trip composition | feedback and preferences remembered, transport, information refresh, weather and time zones, scope needing separate decisions; reliability, runs compared, Overpass, places data, research across runs |
| [v4.md](v4.md) | V4 — Groups and collaboration | several tracks combined, a routed detour, group planning, collaboration |

Beside the version files:

| File | Holds |
| --- | --- |
| [direction.md](direction.md) | the owner's direction for after V1, the planner as a core for technical experiments, with the evidence and the experiments so far; read when V2 is scoped |
| [research/router-cascade.md](research/router-cascade.md) | an outside research note on routers and model cascades, the reference direction.md reads |

V1's scope is PLAN.md at `4081d4a`, closed at 1.0.0; PLAN.md § V2 scope is
the base scope now. An item stays in its version's file until a slice takes
it, and then leaves this folder for that slice. Engineering detail for an item goes to
docs/plan/engineering.md, in a note naming the item; the item stays here.

## Deferred past every version so far

Moved from PLAN.md § Explicitly deferred, 2026-12-15. Not planned for any
version; the rest of that list is in the files above (rest days and
preference memory in v3.md; weather, transport, information refresh,
accommodation, rideability and booking, reliability in v3.md; several tracks
and groups in v4.md; a polished UI is v2.md's *Planner dynamic UI*, provider
portability its *A harness-neutral planner*).

- Global optimisation and sophisticated stage selection.
- Advanced opening-hour and arrival-window checks.
- Production-grade deployment and observability.
- A formal architecture model beyond docs/development/architecture.md, and a
  large evaluation framework.

## Marks

- **The owner's placement is the file.** A version tag the owner wrote on an
  item (`[V3]`) is not repeated once the item is in that version's file.
- **`[V2?]`, `[V3?]`**: the item had no version (most come from the earlier
  *Engineering, not scheduled*), so the file is a recommendation, the owner's
  call. The reason is the item's own text.
- **checked <date>**: the item was read against the code that day and says
  what is built and what is left. The owner's `[DONE?]` marks were checked so
  on 2026-12-07: the built items deleted, the rest rewritten to what is left.
- **`[NOTE: …]`**: the owner's note, kept where it was written until it is
  reviewed.

## Index

### V2 — [v2.md](v2.md)

Grouped by category (owner, 2026-12-25), in place of Product and Engineering.

**1. Backend and runtime**

| Section | What it is | Marks |
| --- | --- | --- |
| Runtime and integration | the CLI's cost and mcpfs, a typed entry per command, a worker bound to its run; run documents: a draft overwritten at its path, the readings rewritten whole at a correction, stderr in a response | |
| The procedure as a state machine | the owner's note on SKILL.md § 10, what is left of the workflow's structure (the rest dropped 2026-12-25, text at `ac97a06`) | |
| A harness-neutral planner | V2 prepares for it by direction.md's experiments 2–4; references and the deferred reading | |
| Cheaper models and further delegation | not pursued (owner, 2026-12-24); the measurements direction.md reads | |

**2. Frontends and presentation**

| Section | What it is | Marks |
| --- | --- | --- |
| Planner dynamic UI | V2's way to the plan: a simple, dynamic UI over the core; the busy console, a real map | |
| A chat viewer on the Agent SDK | a local page holding the conversation and a live view of the run | |
| The report's wording | provenance in a rider's words, rewording an entry, PDF | |

**3. Testing and evaluation**

| Section | What it is | Marks |
| --- | --- | --- |
| Test levels: from slice 10a's close | planner cases, a labelled set, regression thresholds, the rider model | |
| Testing below the command line | a replay on the core functions | |
| Logic review under regression tests: keeping solutions simple | a review by a value's chain, fixes one rule at a time, guards; one rule for a document's inputs, dropped | |
| Judging a whole trip | the audit agent: a separate context auditing the plan and the report; a whole-run judge: one model grader of a whole run | |

**4. What a request and a plan can hold**

| Section | What it is | Marks |
| --- | --- | --- |
| Planner parameters are configured, not hardcoded | one mechanism for profiles and a run's resolved parameters | |
| Rest days | rest days as days of their own, with dates recalculated | |
| The plan opens as a recommendation and is specified by the rider | a plan left open for the rider to specify | |
| Better scheduling and fallback options | the rider's own place names, untrusted input, A-12 refined, fallbacks | |
| What the request asks and a stop records | a line without minutes asked before the first proposal; a stop's choice with its reason | |
| A rider narrowing what is researched | a request field excluding a research topic, which a check reads | |

**5. Discovery and places**

| Section | What it is | Marks |
| --- | --- | --- |
| Discovery: one query for several categories | a faster discovery pass: five query forms, a bench and its pass criteria; an Overpass error page retried, and whether the retries clear gateway faults; a rider-named place, a city's boundary; a query shown unsent, what `query-places` cannot be asked | |
| Systematic candidate selection | spread, clusters as areas, a cluster's most notable member | |
| A settlement: what slice 8b left out | radius per rank, administrative boundaries, labels, minor kinds | |

**6. Research**

| Section | What it is | Marks |
| --- | --- | --- |
| Research as a list of small tasks | research issued by code as small tasks; the worker's scope; a search result as a source; one worker or two; a worker over its quota, closed | |
| Services research for small shops | whether a chain's standard hours settle a shop's hours | |
| Research: evidence and the prefetch | what a research cache may hold, with a V2 pilot; the geosearch review; the prefetch's timeout | |
| A country knowledge base for planning | the owner's notes on the local-facts store and its extraction | |

**7. Day schedule and multi-day rules**

| Section | What it is | Marks |
| --- | --- | --- |
| What a day's stop time may contain | meals, a meal's place preference, where the breaks fall, break rhythm, the model's minutes rounded, a stop serving several needs, the final hour | |
| Stops and days | the two-minute stop; the stop a placement pass carries; a stop's notes restating its placement; a climb's start | |
| Multi-day: not in the basic version | a loop track, a position relative to a day, the overnight area (time near it, a stop on a day's end, evening food, its description, equipment, a night's options), the request's day section, the buffer, days in parallel | |

**8. Development tooling and hygiene**

| Section | What it is | Marks |
| --- | --- | --- |
| A pipeline that builds its own tools | tool candidates and run reviews built on; the analysis not yet written | |
| Development tool candidates | a derived cache and run inventory; a plan draft from a saved plan; an old run's reports in two places | |
| The sources the repository ships | the sources the shipped local facts quote, and the terms a public repository may have to name | |

### V3 — [v3.md](v3.md)

**Product**

| Section | What it is | Marks |
| --- | --- | --- |
| Multiple tracks and connections | deviations from supplied tracks explained | |
| Outbound and return transport | transport to the start and from the finish | |
| Information refresh | rechecking an existing plan's facts | |
| Weather and time zones | weather as an optional service; routes across a zone boundary | |
| Separate scope decisions | accommodation offers, rideability, booking | |
| Feedback and preference memory | feedback after the trip; preferences remembered with approval | |
| Research phrasing written by code | phrases code writes that a model should | NOTE |

**Engineering**

| Section | What it is | Marks |
| --- | --- | --- |
| Reliability | failed and interrupted runs, retries, resume | |
| Runs compared and grouped | what differs between two versions; runs grouped | |
| Discovery and Overpass | a local instance, rotating instances | NOTE |
| Places and data | petrol stations, a GPX's own ascent | |
| Research | Wikipedia over MCP, N workers, facts across runs, stops added after research, a town's sights, reusing a previous run's worker results | NOTE |
| Runtime | where an installation keeps its data | |
| What can leave the planner's context mid-run | the mechanisms that remove content, the measured peaks, profiling where tokens go | |
| Mutation testing | a framework seeding faults | V3? |

### V4 — [v4.md](v4.md)

| Section | What it is | Marks |
| --- | --- | --- |
| Multiple tracks: sections and connectors | several tracks, sections combined and connected | |
| A routed detour | road distance from a routing engine in place of the straight line | |
| Basic group planning | an organiser and participant profiles | |
| Advanced collaboration and planning, later | subgroups, collaborative editing, monitoring | |
