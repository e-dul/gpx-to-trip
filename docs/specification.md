# Product specification

Status: working specification.
Describes intended behavior, not a list of completed features.

## 1. Current target

A coordinator and focused research workers turn one GPX track and explicit
preferences into a proposed cycling itinerary.

The current priority is a working end-to-end demonstration, not optimal
planning or production-grade reliability.

## 2. Inputs and outputs

Inputs:
- One GPX track.
- Trip dates or an undated planning scenario.
- Preferred effort and hard daily limits.
- Default start time and optional daily overrides.
- Interests, mandatory stops, and fixed decisions.

Outputs:
- Structured, persisted plan.
- Daily stages and schedules.
- Overnight-area, attraction, and resupply suggestions.
- Source register and unresolved verification tasks.
- Readable report and supported GPX exports.

## 3. Behavioral requirements

### R-01 — Preserve the supplied route backbone
Preserve the original travel order.
Make proposed detours explicit.

### R-02 — Respect hard constraints
Distinguish preferences from hard limits.
Do not silently relax a hard limit to produce a complete plan.
Expose conflicts and request a decision when necessary.

### R-03 — Make daily scheduling explicit
Every riding day has a start time.
Missing start times require clarification or a labelled assumption.
Include riding, visits, meals, other stops, and buffer in the day budget.

### R-04 — Keep overnight recommendations area-based
Suggest areas rather than accommodation offers.
Do not imply that suitable accommodation has been found or is available.

### R-05 — Preserve evidence
Link material researched claims to source records.
Keep conflicting, inconclusive, and unsuccessful research visible.

### R-06 — Preserve accepted decisions during corrections
Create a new plan version for material changes.
Keep locked decisions unless the user approves changing them.
Show consequences and remaining conflicts.

## 4. Architecture constraints

- Route and schedule calculations and validation run in code.
- Models interpret, research, select, and explain.
- State persists outside conversation history.
- Workers return structured results with sources and uncertainties.
- Harness-specific configuration stays separate from shared logic.

## 5. Working assumptions

These are implementation assumptions, not user requirements or established
facts. Revisit them when evidence changes.

| ID | Assumption | Status | Revisit when |
|---|---|---|---|
| A-01 | File-based state is sufficient for the demonstrator. | Provisional | Concurrent writes or recovery become difficult. |
| A-02 | Attractions and logistics can be researched by separate workers. | Provisional | Repeated coordination problems reduce result quality. |
| A-03 | The initial demonstration uses a route within one time zone. | Demo constraint | Adding a cross-time-zone example. |
| A-04 | Sequential worker execution is sufficient initially. | Provisional | Runtime becomes a practical obstacle. |

## 6. Open questions

- How should missing or unreliable elevation affect stage selection?
- How should candidate overnight areas be generated?
- Which routing method will calculate detour costs?
- What research budget is appropriate for one run?

Do not treat unanswered questions as settled decisions.

## 7. Acceptance examples

### Start-time correction

Given:
- An existing plan with a locked overnight area.

When:
- The user changes Day 2's start time to 10:00 and requests another visit.

Then:
- Preserve the overnight area.
- Recalculate affected timing.
- Save a new plan version.
- Report a conflict if the daily limit cannot be met.

## 8. Out of scope for the current milestone

Refer to PLAN.md for future-version priorities.
List only exclusions needed to prevent ambiguity in the current behavior.

## 9. Key decisions

Record short accepted decisions and their reasons here.
Create a separate design note only when a decision needs more explanation.