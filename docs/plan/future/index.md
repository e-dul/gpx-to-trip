# Future versions

Proposed directions, not commitments. PLAN.md § Where the rest of the plan
lives says when this folder is read: when a version reaches it, not before.
None of it is a prerequisite for the current milestone. Reprioritise it from
experience with the working workflow and actual trips, and do not implement a
future feature unless it is part of the active task.

## How it is organised

One file per version, each in two parts: **Product** (what a rider or an
organiser gets) and **Engineering** (the notes behind it: tooling gaps, design
questions, measurements). An item is in exactly one version's file.

| File | Version | Holds |
| --- | --- | --- |
| [v2.md](v2.md) | V2 — Refine plans and learn from trips | what PLAN.md § V1 scope leaves out for a single rider on one track: rest days, parameters configured, scheduling, the audit agent, the UI; the engineering notes moved from docs/plan/engineering.md |
| [v3.md](v3.md) | V3 — Broader trip composition | feedback and preferences remembered, transport, information refresh, weather and time zones, scope needing separate decisions; reliability, runs compared, Overpass, places data, research across runs |
| [v4.md](v4.md) | V4 — Groups and collaboration | several tracks combined, a routed detour, group planning, collaboration |

V1 is PLAN.md § V1 scope. An item V1 takes leaves this folder for the slice
that builds it, or for docs/plan/engineering.md with a note naming its V1 row;
it is never kept here.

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

**Product**

| Section | What it is | Marks |
| --- | --- | --- |
| Rest days | rest days as days of their own, with dates recalculated | |
| A country knowledge base for planning | the owner's notes on the local-facts store and its extraction | |
| Planner parameters are configured, not hardcoded | one mechanism for profiles and a run's resolved parameters | |
| The plan opens as a recommendation and is specified by the rider | a plan left open for the rider to specify | |
| Better scheduling and fallback options | the rider's own place names, untrusted input, A-12 refined, fallbacks | |
| A rider narrowing what is researched | a request field excluding a research topic, which a check reads | |
| Judging a whole trip | the audit agent: a separate context auditing the plan and the report; a whole-run judge: one model grader of a whole run | |
| The report's wording | provenance in a rider's words, rewording an entry, PDF | |
| Planner dynamic UI | the plan through a simple, dynamic UI; richer interfaces | NOTE |

**Engineering**

Grouped by subject (consolidated 2026-12-18): multi-day, discovery, run cost
and the workflow, research, a day's stop time, the interface and runtime,
tests, and the findings by run.

| Section | What it is | Marks |
| --- | --- | --- |
| Multi-day: not in the basic version | a loop track, a position relative to a day, the overnight area (time near it, a stop on a day's end, evening food, its description, equipment, a night's options), the request's day section, the buffer, days in parallel | |
| Discovery: one query for several categories | a faster discovery pass: five query forms, a bench and its pass criteria; an Overpass error page retried, and whether the retries clear gateway faults | |
| Cheaper models and further delegation | the coordinator's model, a worker's writing turn, the report delegated | |
| The planning workflow's structure | the step files split by reader, the skill's structure, asking the rider while the workers run, a pipeline building its tools | |
| Systematic candidate selection | spread, clusters as areas, a cluster's most notable member | |
| A settlement: what slice 8b left out | radius per rank, administrative boundaries, labels, minor kinds | |
| Services research for small shops | whether a chain's standard hours settle a shop's hours | |
| Research as a list of small tasks | research issued by code as small tasks; the worker's scope; a search result as a source; one worker or two | |
| Research: evidence and the prefetch | what a research cache may hold; reusing a previous run's results; the geosearch review; the prefetch's timeout | NOTE, V2? |
| What a day's stop time may contain | meals, a meal's place preference, where the breaks fall, break rhythm, the model's minutes rounded, a stop serving several needs, the final hour | |
| Stops and days | the two-minute stop | V2? |
| Runtime and integration | the CLI's cost, a typed entry per command, a worker bound to its run, a chat viewer | NOTE |
| A harness-neutral planner | preparing for another harness; references and the deferred reading | NOTE, V2? |
| Test levels: from slice 10a's close | planner cases, a labelled set, regression thresholds, the rider model | |
| Testing below the command line | a replay on the core functions | |
| Continuous integration | none yet | V2? |
| The sources the repository ships | the sources the shipped local facts quote, and the terms a public repository may have to name | |
| Tooling gaps and run findings | a derived cache and run inventory; what past runs needed by hand, by run | |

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
| Research | Wikipedia over MCP, N workers, facts across runs, stops added after research, a town's sights | NOTE |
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
