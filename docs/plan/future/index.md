# Future versions

Proposed directions, not commitments. PLAN.md § Where the rest of the plan
lives says when this folder is read: when a version reaches it, not before.
V2 has reached it: v2.md describes the approved scope (2026-12-30), PLAN.md
§ V2 scope its index; nothing in V3 or later is a prerequisite for it. Reprioritise it from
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
| [v2.md](v2.md) | V2 — The planner as a core: a typed backend, its frontends and experiments | the scope in full: vision, targets, slices 15 to 24, what is in and out; then the detail by category |
| [v3.md](v3.md) | V3 — Broader trip composition | feedback and preferences remembered, transport, a routed detour, information refresh, weather and time zones, scope needing separate decisions; reliability, runs compared, Overpass, places data, research across runs; what V2 left out |
| [v4.md](v4.md) | V4 — Groups and collaboration | several tracks combined, group planning, collaboration |

Beside the version files:

| File | Holds |
| --- | --- |
| [direction.md](direction.md) | the owner's direction for after V1, the planner as a core for technical experiments, with the evidence and the experiments; what V2's scope was cut from |
| [research/router-cascade.md](research/router-cascade.md) | an outside research note on routers and model cascades, the reference direction.md reads |
| [research/v2-exploration.md](research/v2-exploration.md) | what slice 14's measurements and prototypes found: what needs a model, the frameworks, a smaller model, the page |

V1's scope is PLAN.md at `4081d4a`, closed at 1.0.0; PLAN.md § V2 scope is
the scope now. An item stays in its version's file until a slice takes
it, and then leaves this folder for that slice. Engineering detail for an item goes to
docs/plan/engineering.md, in a note naming the item; the item stays here.

## Deferred past every version so far

Moved from PLAN.md § Explicitly deferred, 2026-12-15. Not planned for any
version; the rest of that list is in the files above (rest days and
preference memory in v3.md; weather, transport, information refresh,
accommodation, rideability and booking, reliability in v3.md; several tracks
and groups in v4.md; a polished UI is v2.md's slices 15 and 20, provider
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

First **V2's scope**: the vision, the targets, the slices with their *Done
when*, what is in and what is not. Then the detail, by category (owner,
2026-12-25):

| Category | Sections | Slice |
| --- | --- | --- |
| 1. Backend and runtime | a typed entry per command; a worker bound to its run; run documents; the procedure as a state machine; a harness-neutral planner; cheaper models | 16, 19, 20 |
| 2. Frontends and presentation | built in slice 15; what it left | 16 |
| 3. Testing and evaluation | planner cases; testing below the command line; a live run with a failed call | 19, 20, 21 |
| 4. What a request and a plan can hold | untrusted input, a warning carried; a line without minutes, a stop's reason | 16, 20, 22 |
| 5. Discovery and places | a cluster's most notable member, hills, a declined kind; whether Overpass's retries clear a fault | 22 |
| 6. Research | whether a page's text is kept; the geosearch's matches | none |
| 7. Day schedule and multi-day rules | where breaks fall, a better stretch's figures, break rhythm, round minutes, a stop serving several needs, a stop with no length; the two-minute stop, two places at one kilometre; a declined rest; two faults of the report | 16, 22 |
| 8. Development tooling and hygiene | a pipeline that builds its own tools; tool candidates; the shipped sources | none, but for one tool |

### V3 — [v3.md](v3.md)

**Product**

| Section | What it is | Marks |
| --- | --- | --- |
| Multiple tracks and connections | deviations from supplied tracks explained | |
| A routed detour | road distance from a routing engine; a place across a river, its use case | |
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
| Research | Wikipedia over MCP, N workers, facts across runs, stops added after research, a town's sights, reusing a previous run's worker results; a visit's upper figure, two measures of a dense area, a search by area | NOTE |
| Runtime | where an installation keeps its data | |
| What can leave the planner's context mid-run | the mechanisms that remove content, the measured peaks, profiling where tokens go | |
| Mutation testing | a framework seeding faults | V3? |

**Left out of V2** (moved 2026-12-30)

| Section | What it is | Marks |
| --- | --- | --- |
| Logic review under regression tests | a review by a value's chain, its guards; one rule for a document's inputs | |
| Judging a whole trip | the audit agent; a whole-run judge | |
| A labelled set and the rider model | labels for quality, when a rate is a regression | |
| Planner parameters, rest days, an open plan, narrowed research | what a request and a plan could hold | |
| The rest and meal rule, and fallbacks | A-12 refined, fallbacks, affected days revalidated | |
| Spread by a shallow research pass; a settlement | what places could still gain | |
| Research as a list of small tasks; small shops; a country knowledge base | how research could be issued and kept | |
| Stops: what V2 does not take | meals by the clock, the final hour, the placement pass typed, a climb's start | |
| Multi-day: not in the basic version | loop tracks, the overnight area, the day section, days in parallel | |
| The report's wording; the rider page and the drawings | wording, a sights catalogue, layout, dark mode | |

### V4 — [v4.md](v4.md)

| Section | What it is | Marks |
| --- | --- | --- |
| Multiple tracks: sections and connectors | several tracks, sections combined and connected | |
| Basic group planning | an organiser and participant profiles | |
| Advanced collaboration and planning, later | subgroups, collaborative editing, monitoring | |
