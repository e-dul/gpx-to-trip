# GPX to Trip — Executive Summary
### From a GPX track to a cycling trip plan
Version 0.5 — revised working draft

This document carries the version; the filename does not, so references to it do not break on each revision.

Version 0.5 revises the planning model in three places, after implementation showed the earlier draft could not be executed as written. Daily load is now explicitly a function of ascent as well as distance (§4.2), place discovery is separated into a cheap pass before stage boundaries are chosen and deep research afterwards (§10.1, §10.3), and the elevation profile is stated as a required output with the purpose it serves (§2.3). Scope is otherwise unchanged.

Version 0.4 renamed the project from GPX Agency to GPX to Trip and the repository to `gpx-to-trip`. The scope and technical direction from version 0.3 remain unchanged, including the experimental-use disclaimer, transparent source attribution, daily start times, area-based overnight suggestions in V1, and rest days in V1.1. Claude Code / Claude Agent SDK and LangGraph remain alternative implementation paths.

## 1. Purpose and project status

GPX to Trip is an **experimental** system that turns a GPX track, user preferences, and externally researched information into a proposed cycling itinerary. The output includes daily stages, route characteristics, potential overnight areas, resupply options, selected attractions, and a preparation checklist. Users can refine the plan through conversation.

The project has two parallel objectives:

- Practical: reduce the manual work involved in organising cycling trips and help users develop more interesting, manageable itineraries.
- Technical: explore agent harnesses, tool design, delegation, context management, persistent state, interactive workflows, and evaluation.

The project name is GPX to Trip, with `gpx-to-trip` as the repository name. Name availability and potential conflicts have not been checked.

This document defines a proposed direction rather than a commitment to deliver every feature. Claude Code / Claude Agent SDK and LangGraph are alternative implementation approaches, not mandatory parts of a single stack.

### 1.1. Mandatory experimental-use notice

The project README and every generated trip report must prominently include the following notice or equivalent wording:

> GPX to Trip is an experimental project. Generated plans may contain errors, omissions, outdated information, and inaccurate estimates. All plan details must be independently verified before use, particularly route access and rideability, opening hours, resupply, overnight arrangements, and timing. Source citations and automated validation do not guarantee correctness, availability, or safety. A generated plan is a planning aid, not a confirmed itinerary.

The notice must remain visible in exported reports, rather than appearing only in repository documentation.

### 1.2. Source transparency

Both the README and generated plans must clearly disclose the external sources used in their creation.

The distinction is:

- The README documents the external materials, documentation, datasets, services, and other references used to develop the project and its planning approach.
- Each trip report documents the external sources actually used to prepare that particular plan.

Sources must not be hidden behind generic statements such as “based on online research.” Readers must be able to identify and inspect the underlying material.

A source being cited does not mean its contents have been independently confirmed.

## 2. Product concept

### 2.1. Core interaction

> I provide a GPX track, available dates, start times, and preferences for riding effort, sightseeing, and logistics. The system proposes a one-day or multi-day cycling trip, explains its decisions, identifies uncertainties, and lets me revise the result through conversation.

From V1.1 onward:

> After the trip, I can provide feedback. The system distinguishes what was planned, what actually happened, and what I liked, then uses approved preference updates in future planning.

### 2.2. Inputs

| Area | Proposed inputs |
|---|---|
| Route | One GPX track in V1; multiple tracks in a later version |
| Dates and duration | Travel dates, number of available days, or an undated planning scenario |
| Start times | A default daily start time for the whole plan, with optional per-day overrides |
| Riding effort | Preferred and maximum distance, ascent, riding time, and total day duration |
| Trip style | Relaxed sightseeing, balanced, intensive, or custom |
| Bicycle and terrain | Bicycle type, acceptable surfaces, and difficulty tolerance |
| Attractions | Interests, visit duration, and acceptable detours |
| Overnight planning | Preferences relevant to choosing potential overnight areas; optionally, user-supplied fixed overnight locations |
| Resupply | Meal preferences, shopping needs, water requirements, and dietary restrictions |
| Flexibility | Permitted route deviations, mandatory stops, and locked decisions |
| Personalisation | Optional trip history, feedback, and remembered preferences from V1.1 |
| Rest days | Number, placement preferences, or fixed dates from V1.1 |
| Participants | Multiple participant profiles and constraints in a later version |

The system distinguishes preferences from hard constraints. “Prefer approximately 70 km” is not equivalent to “never exceed 90 km.”

### 2.3. Expected output

- A proposed division into daily stages, with reasons for stage boundaries.
- Route and stage statistics, including distance, ascent, and an elevation profile.

The elevation profile is not a decoration on the report. It is what makes a stage boundary decidable: totals alone cannot tell a flat 90 km day from one with 1000 m of climbing, so the profile must report how the climbing is distributed along the route and be available before stages are proposed.
- Explicit daily start times.
- Estimated riding time, stop time, total day duration, and finish time.
- Potential overnight areas and alternative stage-ending areas.
- Resupply suggestions and stretches where no suitable services were found.
- Selected attractions, including visit duration, detour cost, and sources.
- A preparation and verification checklist.
- Explicit assumptions, uncertainties, and unresolved conflicts.
- A trip report, daily GPX files, and selected points of interest.
- A traceable record of revisions and accepted decisions.

### 2.4. Information categories

The report must distinguish:

- Source-reported facts.
- Deterministic calculations.
- Estimates.
- Model interpretations and recommendations.
- Unverified information.
- User-provided information and decisions.

The model may help select options and explain trade-offs. It must not invent current facts or replace route calculations with unsupported estimates.

## 3. Release scope

### 3.1. Proposed roadmap

| Version | Scope |
|---|---|
| V1 | One GPX, explicit preferences, default and per-day start times, route profile, stage alternatives, potential overnight areas, resupply, sourced attractions, preparation checklist, interactive corrections, report, source register, and daily GPX exports |
| V1.1 | Rest days, feedback collection, preference memory, report refresh, improved time estimation, more detailed time-window checks, weather information, and expanded fallback options |
| V2 | Outbound and return transport, combining multiple GPX tracks, selecting route sections and connectors, and basic group planning |
| Later | Advanced group scenarios, subgroups, different joining points, collaborative editing, and optional change monitoring |

Specific accommodation offers, price comparisons, and accommodation-budget optimisation are outside V1. Their possible inclusion remains a separate scope decision.

### 3.2. V1 simplifying assumptions

- One GPX track forms the route backbone.
- The original travel order is preserved.
- Attractions and services may require controlled detours.
- The system proposes feasible candidates rather than claiming a globally optimal itinerary.
- Date-dependent information remains provisional when travel dates are unknown.
- Every day has an explicit start time, whether user-provided or clearly labelled as an assumption.
- Overnight suggestions identify areas, not bookable properties.
- Missing data and conflicting requirements remain visible.
- Multiple agents are used only where they provide a demonstrable benefit.

## 4. Daily scheduling

### 4.1. Default start time and per-day overrides

V1 must support:

1. A default start time applied to every riding day.
2. An optional override for any individual day.

For example:

```text
Default daily start: 09:00
Day 1 override: 11:30
Day 3 override: 08:00
```

Times must be presented in the relevant local time zone. If the route crosses time zones, that must be handled explicitly or disclosed as an unsupported scenario.

If no start time is provided, the system must either ask for one or propose a clearly labelled assumption. It must not silently choose a start time.

### 4.2. Daily time budget

Daily planning must account for more than distance:

\[
T_{\text{day}} =
T_{\text{riding}} +
T_{\text{sightseeing}} +
T_{\text{meals}} +
T_{\text{other stops}} +
T_{\text{buffer}}
\]

The estimated finish time follows from the start time and total planned duration.

Distance alone does not set the day's load. A preferred distance may be undershot deliberately where the profile shows the climbing to pay for it: a day of 70 km with 1000 m of ascent is not the same day as 70 km on the flat, and planning that treats the preferred distance as a target to hit regardless of terrain produces days that are nominally within preference and actually too long. The reason for the shortfall is recorded with the stage boundary.

A hard limit still binds either way. Relaxing a preference to respect terrain is planning; relaxing a limit is not.

Each day should show:

- Start time.
- Distance and ascent.
- Estimated riding time.
- Planned visits and stops.
- Time buffer.
- Estimated finish time or finish-time range.
- Important assumptions and timing uncertainties.

Basic scheduling belongs in V1. More sophisticated opening-hour checks, arrival windows, and calibration of time estimates belong in V1.1.

### 4.3. Trip styles

| Style | Planning priorities |
|---|---|
| Relaxed sightseeing | Lower riding load, more visits, larger buffers, and interesting stage-ending areas |
| Balanced | Riding close to the preferred load with selected visits and practical logistics |
| Intensive | Riding closer to stated limits, fewer stops, and smaller detours |
| Custom | Independently configured effort, sightseeing, and logistical preferences |

An intensive style never overrides hard constraints.

## 5. Overnight planning in V1

### 5.1. Area-based recommendations

V1 recommends potential overnight areas rather than specific accommodation offers.

An overnight suggestion should include:

- A town, village, neighbourhood, or clearly described area.
- Its approximate position along the route.
- The effect on the preceding and following stages.
- Any proposed deviation from the original track.
- Relevant nearby services identified during research.
- Reasons for choosing the area.
- Alternative areas and their trade-offs.
- Sources and unresolved questions.

Example:

> Proposed overnight area: the vicinity of Town A. Ending the stage here keeps the day within the requested riding limit and places the following stage near identified resupply points. Accommodation availability has not been established.

### 5.2. Explicit exclusions

V1 does not provide:

- Ranked hotel or guesthouse offers.
- Room availability.
- Accommodation price estimates or budgets.
- Booking recommendations presented as confirmed options.
- Reservations, payments, or contact with accommodation providers.

Choosing an overnight area does not establish that suitable accommodation exists or is available there. The report must state this limitation.

Users may supply an already chosen accommodation location as a fixed planning constraint. That does not imply that the system has verified the property or booking.

## 6. Rest days — V1.1

Rest days become explicit itinerary elements rather than unusually short riding stages.

The proposed scope includes:

- A requested number of rest days.
- Fixed rest dates or preferred placement.
- Rest days between riding stages.
- Updated trip duration and calendar allocation.
- Recalculation of subsequent stage dates and schedules.
- Optional low-effort local activities, clearly separated from required travel.
- Explicit conflicts when the route, available dates, riding limits, and requested rest days cannot all be satisfied.

A rest day must not silently introduce relocation or additional required riding. If relocation is necessary, it must be proposed and approved as a separate itinerary change.

The initial implementation can support user-requested placement before attempting automatic recommendations.

## 7. Sources, evidence, and verification

### 7.1. Project-level source disclosure

The README must identify the external resources actually used to develop the project, including relevant:

- Architecture and implementation materials.
- Framework and SDK documentation.
- Mapping, routing, and geographic-data providers.
- Search or research services.
- Data-processing libraries.
- Adapted examples or external code.

For each resource, the README should explain its role and provide a direct reference. Attribution and applicable usage conditions should be recorded where relevant.

A recommended reading list is not a substitute for declaring resources actually used.

### 7.2. Plan-level source disclosure

Each generated report must include a source register covering all external sources used in planning, not only sources supporting the final recommendations.

Each entry should record, where applicable:

| Field | Purpose |
|---|---|
| Source identifier | Stable reference within the report |
| Title and publisher/provider | Identify the material |
| URL or dataset/service reference | Allow inspection |
| Retrieval time | Record when it was consulted |
| Applicable date or period | Record the period described by the source, if available |
| Relevant claim or planning role | Explain what it informed |
| Status | Used, conflicting, superseded, or inconclusive |
| Limitations | Record uncertainty or verification gaps |

Important claims should link directly to their supporting sources. Derived results should identify the relevant input data and calculation method.

### 7.3. No hidden evidence

The system must:

- Preserve original source references when research passes through a worker or external research service.
- Distinguish an intermediary summary from the underlying source.
- Disclose when the original source could not be inspected.
- Expose material disagreements between sources.
- Avoid treating multiple summaries of the same original source as independent confirmation.
- Avoid implying that unsuccessful research established absence.

“Nothing suitable was found within the search scope” is different from “nothing exists.”

### 7.4. Verification checklist

Every plan must include a clearly separated list of items requiring user confirmation.

Potential items include:

- Route access and rideability.
- Opening hours and seasonal restrictions.
- Water and food availability.
- Suitable accommodation within suggested overnight areas.
- User-supplied overnight arrangements.
- Timing assumptions.
- Offline maps and GPX files.
- Conditions requiring a final check shortly before departure.

## 8. Preparation checklist

V1 includes a checklist tailored to the proposed trip:

- Bicycle preparation.
- Equipment and packing.
- Documents and arrangements.
- Offline GPX and maps.
- Initial food and water supplies.
- Accommodation research and arrangements by the user.
- Outstanding verification tasks.

Checklist items may be marked:

- To do.
- Completed.
- Skipped.
- Not applicable.

A completed checklist item reflects recorded user input. It does not imply independent system verification.

## 9. Feedback, preference memory, and report refresh — V1.1

### 9.1. Feedback and memory

The system distinguishes:

1. The plan.
2. What actually happened.
3. The user’s assessment.
4. A proposed preference update.

Completing a long stage does not automatically mean the user prefers long stages.

Remembered conclusions must be inspectable, editable, removable, and optional. Explicit requirements for the current trip take precedence over historical preferences.

### 9.2. Report refresh

Refreshing information is a separate operation, for example:

> Recheck whether the attractions in this plan are available on the travel dates.

The result should show:

- What was checked.
- New sources and retrieval times.
- Changes since the previous report.
- Remaining uncertainties.
- Proposed alternatives.

A refresh must not silently replace an accepted route, overnight area, or rest-day arrangement.

## 10. Architecture and workflow

### 10.1. Main flow

```text
GPX + preferences + dates/start times + optional history
                          ↓
Route processing and data-quality checks
                          ↓
Requirement interpretation and clarification
                          ↓
Bounded place discovery along the route
  (settlements, water, resupply — positions only)
                          ↓
Candidate daily stages and overnight areas
                          ↓
Deep research of the selected attractions and services
                          ↓
Detour calculations and schedule assembly
                          ↓
Constraint and evidence validation
                          ↓
Report + source register + checklist + GPX exports
                          ↓
Correction / acceptance / refresh
                          ↓
Feedback and controlled preference updates — V1.1
```

The workflow may revisit earlier steps when new information creates a conflict.

### 10.2. Responsibilities

| Layer | Responsibility |
|---|---|
| Harness/runtime | Sessions, tools, permissions, budgets, files, logs, and communication |
| Orchestration | Execution order, delegation, pauses, retries, and completion criteria |
| Agents | Requirement interpretation, research, candidate selection, and explanations |
| Deterministic tools | GPX processing, geometry, routing, calculations, validation, and export |
| Domain state | Requirements, schedules, variants, decisions, locks, sources, and versions |
| Artifacts | Reports, GPX files, source records, checklists, and feedback |

The GPX is processed by tools. The model receives structured summaries and references rather than the entire raw XML.

### 10.3. Proposed tools

```text
inspect_route
find_places_along_route
propose_stage_boundaries
suggest_overnight_areas
evaluate_day
research_place
record_source
compare_plan_variants
validate_plan
generate_checklist
export_plan

V1.1:
insert_rest_day
refresh_report
record_feedback
propose_preference_update
```

Tool results should expose structured data, constraint violations, uncertainties, and possible corrective actions.

### 10.4. Delegation

A possible initial structure is:

```text
Coordinator
 ├─ Attractions research worker
 ├─ Overnight-area and resupply research worker
 └─ Deterministic calculation and validation tools
```

Each worker receives only the relevant route section, requirements, locked decisions, source references, output contract, and work budget.

Workers must return sources and unresolved questions alongside candidates. They do not replace deterministic calculations.

### 10.5. Interaction and versioning

Supported changes should include:

```text
SetDefaultStartTime
SetDayStartTime
SetDayBudget
RequireVisit
ExcludeVisit
SetOvernightArea
LockDecision
RequestAlternative
RefreshInformation

V1.1:
InsertRestDay
MoveRestDay
RecordFeedback
```

Every material revision should create a new plan version and explain its consequences. The system should favour local changes and preserve accepted decisions where possible.

## 11. Implementation alternatives

### 11.1. Claude Code / Claude Agent SDK

This path uses an existing agent harness while the project supplies domain tools, procedures, data contracts, persistent artifacts, and validation.

The Agent SDK provides the agent loop, tools, and context-management capabilities used by Claude Code. Subagents provide focused delegation and context isolation. [code.claude](https://code.claude.com/docs/en/agent-sdk/overview)

Proposed implementation sequence:

1. Define domain models and validation rules.
2. Implement a small deterministic toolset.
3. Build a single-agent end-to-end workflow.
4. Package the planning procedure as a reusable skill.
5. Persist domain state outside the conversation.
6. Add bounded research workers.
7. Test corrections, conflicts, missing data, and interrupted execution.
8. Add V1.1 feedback, rest days, and controlled preference updates.

The technical learning objective is to understand what the harness provides and what the application must still guarantee.

### 11.2. LangGraph

This path makes process control explicit through a stateful graph.

LangGraph documentation describes checkpoint-based persistence and interrupts for pausing execution, requesting external input, and resuming work. Its persistence model also distinguishes thread state from longer-lived stored information. [docs.langchain](https://docs.langchain.com/oss/javascript/langgraph/interrupts)

Proposed implementation sequence:

1. Define typed state and artifact references.
2. Build a small graph using synthetic data.
3. Connect GPX processing and validation.
4. Add durable persistence.
5. Implement clarification and resume behaviour.
6. Introduce research nodes or subgraphs.
7. Add plan revisions and dependency invalidation.
8. Test retries, restarts, and stale-result rejection.
9. Extend the graph with V1.1 features.

These are alternative starting points. The initial implementation should not combine two full orchestration layers without a specific need.

## 12. Evaluation

The evaluation retains three possible configurations from the previous draft: a model using prepared data, a single tool-using agent, and a coordinator with workers. Their purpose is to measure the value of additional tooling and delegation rather than assume that more agents are better.

Separate:

- Planning quality on identical prepared data.
- End-to-end performance including research.

Proposed measures:

- Hard-constraint violations.
- Schedule completeness, including daily start times.
- Quality of stage and overnight-area selection.
- Source coverage and traceability.
- Unsupported factual claims.
- Visibility of uncertainties.
- Cost and execution time.
- Stability of local corrections.
- Recovery from failed tools or incomplete research.
- Correct handling of rest days and feedback in V1.1.

V1 acceptance checks should include:

- Every day has an explicit start time.
- Overnight recommendations remain area-based.
- No accommodation offers or budgets are presented as V1 functionality.
- The experimental-use notice is present.
- The source register is included.
- Material claims are traceable.
- Unresolved verification tasks remain visible.

## 13. Limitations and responsibility boundaries

### 13.1. Route access and rideability

V1 does not comprehensively verify real-world rideability. It may report restrictions found during research, but it does not guarantee the absence of closures, obstacles, private-access restrictions, or sections requiring the bicycle to be pushed.

No detected problem is not equivalent to confirmed access.

### 13.2. Information freshness

A report represents the information available when it was prepared.

- Retrieval time does not establish that source content is current.
- No closure notice does not establish availability.
- Refreshing is an explicit operation, not continuous monitoring.

### 13.3. Overnight areas and services

An overnight-area recommendation does not confirm suitable accommodation.

A mapped shop, water point, or other service is not guaranteed to be operating at the time of arrival.

### 13.4. Estimates and data quality

Travel times and effort are estimates. Elevation and surface information depend on input quality and processing. Unknown conditions must remain unknown rather than being filled with confident assumptions.

### 13.5. Completeness and optimisation

Research operates within a bounded scope and budget. Recommendations are a selected set of options, not a complete inventory or objective ranking.

Failure to find a feasible plan does not prove that no feasible plan exists.

### 13.6. Validation

Automated validation checks consistency with recorded data and constraints. It does not establish complete agreement with reality.

A partial result with explicit gaps is preferable to a complete-looking report containing unsupported claims.

### 13.7. Privacy and memory

Conversation history, trip state, and remembered preferences are separate concerns. Data retention, deletion, and sharing require explicit design decisions.

Future group planning must not automatically expose one participant’s personal information to others.

## 14. Recommended learning materials

The earlier discussion covered agent architecture, harnesses, Claude tooling, and LangGraph. The complete earlier reading list was not recoverable, so the selection below reconstructs those themes using identifiable primary materials rather than claiming to reproduce that list verbatim.

| Material | Why it is relevant |
|---|---|
| Anthropic — Building effective agents | Start with simple, composable patterns; understand when tools, workflows, and delegation justify their complexity.  [anthropic](https://www.anthropic.com/research/building-effective-agents) |
| Anthropic — Effective harnesses for long-running agents | Study persistent artifacts and continuity across sessions. Adapt the underlying ideas to trip planning rather than copying a coding-specific workflow.  [anthropic](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) |
| Claude Agent SDK overview | Understand the capabilities supplied by the harness before implementing equivalent infrastructure yourself.  [code.claude](https://code.claude.com/docs/en/agent-sdk/overview) |
| Claude Agent SDK — Subagents | Study focused delegation, isolated context, and specialised instructions.  [code.claude](https://code.claude.com/docs/en/agent-sdk/subagents) |
| Claude — Agent Skills overview | Explore packaging the planning procedure, instructions, and supporting resources as a reusable capability.  [platform.claude](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) |
| LangGraph — Persistence | Understand checkpoints, durable state, and the distinction between thread continuity and longer-term memory.  [docs.langchain](https://docs.langchain.com/oss/python/langgraph/persistence) |
| LangGraph — Interrupts | Study the pause → user decision → resume interaction required for clarification and plan approval.  [docs.langchain](https://docs.langchain.com/oss/javascript/langgraph/interrupts) |

Suggested sequence:

1. Read Building effective agents.
2. Implement a minimal tool loop to understand the mechanics.
3. Choose one implementation path.
4. Complete a small GPX-to-report workflow.
5. Add persistent state and one clarification interaction.
6. Add delegation only after establishing a measurable single-agent baseline.

## 15. First demonstrator

The first demonstrator should deliver:

1. One GPX track and explicit preferences.
2. A default start time with an optional daily override.
3. A proposed division into daily stages.
4. A small selection of sourced attractions.
5. Potential overnight areas and resupply suggestions.
6. A report with the experimental-use notice, source register, and verification checklist.
7. A persisted plan and deterministic validation.
8. One interactive correction:

   > Keep the overnight area, start Day 2 at 10:00, add this attraction, and stay within the daily time limit.

9. A clear comparison showing what changed and whether a conflict remains.

V1.1 then extends the demonstrator with rest days and the feedback loop:

```text
Plan → trip → feedback → approved preference updates → next plan
```

The principal technical outcome is not the number of agents. It is a system whose decisions, evidence, assumptions, and revisions can be inspected, corrected, and evaluated.
