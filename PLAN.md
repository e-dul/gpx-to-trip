# Development plan

## Goal

Build a working multi-agent V1 workflow that turns one GPX track and
explicit preferences into a proposed cycling itinerary.

Prioritise a demonstrable end-to-end workflow over architecture completeness,
planning quality, or polished presentation.

V1 does not have to be perfect. It must make its limitations visible and
must not invent facts, hide constraint violations, or claim verification
that did not happen.

## Orientation

Read this section, then the head of the active slice's file: the first slice
in § Slice order, its **Status** and **To pick up**. That head is the state of
the work; this file does not repeat it. Everything else here is read when the
work reaches it: § Planning the next slice when no slice is active, the
milestone checklists (4 to 7) for what V1 still lacks. How a note leaves this
file, and why a measurement is copied out of a run before it is cited, is
docs/documentation.md § How a document stays current.

Where V1 stands (2026-12-29): the workflow plans single and multi-day trips
from a GPX track and a request, with real delegation to two research workers,
every figure from a tested tool, and a validated plan. The package's
structure is settled (10b, closed 2026-12-18 at 0.69.3), the report is
written by code from a content core, with the agent's sections, maps and
profiles (11, closed 2026-12-21 at 0.79.0), the fixes earlier slices
found are built under one replay (11a, closed 2026-12-23 at 0.94.3), and
the report is also a page for a browser, with a dev page per run (12, closed
2026-12-24 at 0.95.0), and the consolidation after them kept the package's
structure (12a, closed 2026-12-26 at 0.96.0), and a second round of
stabilisation and improvements ended in two closing runs (12b, closed
2026-12-27 at 0.104.0), and the recording with the publication check
closed V1 (13, closed 2026-12-29 at 1.0.0). **V1 is complete**: the
demo a rendered live run, the README what is built, the repository checked
for publication. Closed
slices and the commits holding their text are docs/plan/history.md; completed
checklist items were cleared on 2026-12-15, the text before at 574eaab.

**Where findings live.** A finding goes to the slice that fixes it
(docs/documentation.md § How a document stays current), not here.

## Working approach

- Work on one milestone at a time.
- Keep tasks small enough to implement and exercise in a focused session.
- Use the simplest implementation that supports the demonstration.
- Read materials just in time; research should unblock implementation.
- Use files for persisted state unless a concrete need requires more.
- Avoid framework comparisons, abstractions, and infrastructure without
  a demonstrated need.
- Mark tasks complete only after running the relevant check or scenario.

The work is built in **slices**: one thin path through the whole procedure,
end to end, finishing with a closed run directory someone can open. A slice
is not a layer. It adds one capability across every step it touches rather
than completing one step for every future capability, and it is defined by a
command to run and an outcome to observe — never by a document describing
what it would do. What a slice deliberately leaves out is stated, so a
missing piece is a decision rather than an oversight.

Each slice ends by recording what the run taught in the run's own notes, and
then by writing the part that outlives the run into the slice's file under
docs/plan/ — the run directory is not tracked. A lesson reaches
docs/trip-planning/lessons.md only when a person promotes it.

### V1 scope

Decided by the owner, 2026-11-22.

**What this table doesn't list is not in V1.** An issue found before V1 closes
enters only when the owner calls it critical, and is then added here. Row
order is not build order. *Not in V1* means V2 (docs/plan/future/). The rows
of closed slices left the table on 2026-12-15 (text at 574eaab); what they
left out of V1 is in docs/plan/future/.

| Topic | Where | In V1 | Not in V1 | Still open |
|---|---|---|---|---|
| Recording | 13 | multi-day run with a correction shown on the rider page, static example report in MD | a failed call shown | |
| Continuous integration | 13 | the offline suite and ruff run on GitHub on each push and pull request, on Python 3.12, as each session runs them by hand | the `network` tests, live trials and smoke runs; more than one Python version | |
| Documentation | every slice; milestone 7 in 13 | updated in each slice, final check before publishing as slice 13's last task | | |

### Planning the next slice

Six registers hold the candidates, and they are the whole of what designing a
slice needs to read:

- **the findings placed in the slice's file** — what the last runs and their
  reviews found, each placed in the slice that fixes it. The most
  load-bearing input, because it is measured rather than anticipated.
- **docs/trip-planning/lessons.md** — any lesson marked `Open`, which is a
  decision nobody has made yet.
- **docs/plan/engineering.md** — design notes waiting for the slice that needs
  them. A note here is a candidate, not a commitment.
- **docs/specification/index.md §5** — the assumptions a slice would be
  resting on, each Provisional one with what would revise it.
- **Milestones 4–7 below** — what the checklists still have unticked.
- **What a human-driven pass found** — the project owner planning a trip by
  hand against this procedure, and the scenarios that pass suggests (passes 1
  and 2, docs/plan/history.md). They outrank every register above them for
  the same reason a run does: they are observed rather than anticipated, and
  they are the only register that can tell a plan that passes every check
  from a plan a rider would use. A scenario it yields belongs in the
  regression set (docs/development/testing/ § 6, *The workflow regression*),
  not only in prose.

A candidate becomes the next slice by being one thin path through the whole
procedure that ends in a closed run directory. **Its *Done when* holds at least
one outcome about the request**, observable in the closed run — what the rider
asked for is in the plan, or named as not served — and never only
`validate-plan` at exit 0, which checks the plan against itself. Prefer the one that removes a
*fault class* over the one that removes an inconvenience, and the one whose
premise some run has already demonstrated over the one that sounds necessary.

**Small, and ending in a run** (owner, 2026-11-13). A major refactor may be
the exception. Otherwise a slice is small enough to end in a test run the
owner or the agent drives, whose findings are the next slice's first
register: the run is reviewed with the `review-run` skill
(.claude/skills/review-run/), its findings marked for triage.

**A consolidation slice after every two or three feature slices** (owner,
2026-11-14): it changes no product behaviour, reads
`tests/repo/test_doc_budget.py`'s warnings, empties and deletes the closed slice
files into docs/plan/history.md, and re-measures the planning load. 7g, 8c,
9c, 10b and 12a were the first five. **Its *Done when* is the one
exception to the request-level outcome above** (owner, 2026-11-20): a
consolidation serves no request, so it holds the load re-measured against the
previous consolidation's figures, each growth named with its reason, and no
behaviour changed — the suite and the offline replays pass as before.

A slice that has to run between two that already have files takes a letter
rather than a number — `6a` runs after 6 and before 7. The numbers are cited
from docs/specification/, docs/plan/engineering.md, docs/plan/future/ and
the slice files themselves, so renumbering to keep the digits in order would
rewrite twenty references and buy nothing. **A letter is not always after the
whole of its number**: 7a to 7g ran inside slice 7, which the convention
alone does not say. § Slice order is the sequence; the active slice's head is
its state.

### Slice order

**The one statement of the sequence.** A slice file names its own neighbours
and cites this list rather than restating it. Closed slices leave it: the ones
deleted are in docs/plan/history.md.

```
(none: V1 closed as 1.0.0 on 2026-12-29; V2's slices are planned from
docs/plan/future/)
```

The slice's file is then started with: what it is for, the tasks in the order
that makes each next one safe, what it deliberately leaves out, and the
done-conditions as things observable in the closed run. It is a brief written
as the work starts, not a design to be finished or approved first — a slice is
defined by a command to run and an outcome to observe, and the file records
what that turned out to be.

Every slice file opens with a head before its first `##` heading: its
**Status** and **To pick up**, the next task and the sections it needs, by
heading. A session reads only that head by default (AGENTS.md § Project
context), so each task that changes the slice's state updates *To pick up*
in the same change: what was built, what is next, where to read.

### Planning levels and approval

Work starts by naming its level and what is already settled for it. It moves
to another level on the owner's word.

| Level | Decides | Leaves | Ends with |
|---|---|---|---|
| Triage | scope, owner slice, priority, by topic | design questions: noted in the building slice, not asked | a table the owner marks |
| Design | the slice's open questions and tasks | code; other slices, synced through this slice's appendix | each rule in a sentence, its premise tested at its change's depth (AGENTS.md § Working approach), its *Done when* |
| Build | what the approved task leaves open, by the stated recommendation | scope, a stored shape, what a rider sees: the owner's; a rule found wrong: back to design | the task's as-built record |

- Triage decisions stay in the document being triaged until the owner ends
  the triage or names a destination.
- An approved move is checked at both ends: gone from the source, present at
  the destination.
- Closing a slice or a review, and deleting a note whose work is not finished,
  each need the owner's approval of the final state.

### Where the rest of the plan lives

- **`docs/plan/slice-<n>.md`** — one file per slice: what it is for, the
  tasks, the decisions it settled, and what it hands the next one. Its status
  is § Slice order; the letter convention is § Planning the next slice.
- **docs/plan/history.md** — one row per closed and deleted slice or planning
  document: what it was, the commit holding its text, the decisions it
  produced.
- **docs/plan/engineering.md** — design notes for work not yet begun, each
  waiting for the slice that needs it. Reference material, not a reading list.
- **docs/plan/future/** — V2 and beyond, one file per version with an
  index: what no slice before V1 needs, and what is deferred past every
  version so far. Proposed directions, not commitments.

## 4. Complete the planning workflow

The runtime skeleton (milestones 1 to 3, docs/plan/history.md) became a
workflow that plans a single or multi-day trip, and its report is emitted by
code (slice 11, closed 2026-12-21: docs/plan/history.md).

### 4.1. Tools this milestone needs

Each tool belongs in deterministic code rather than in model output; the
ones this milestone needed are built (completed items cleared 2026-12-21,
the text before at 2b346a7).

Keep each one small and in the existing response envelope (D-02). Do not add
tools beyond what the workflow below actually calls.

Tools that can return an unbounded collection write the artifact into the run
directory and return a path with a bounded summary, as `export-days` does
(D-02b).

### 4.2. Workflow behavior

Real delegation is required:
Workers must execute bounded tasks in separate agent contexts.
Do not simulate delegation with role-labelled sections in one response.

Sequential worker execution is acceptable. Parallel execution, automatic
retries, and sophisticated recovery are optional.

Done when:
One command or prompt runs the example from GPX and request through actual
worker delegation to a complete multi-day plan, basic and with its limits
stated (§ V1 scope), validated in code, with sources and a readable report.
Every calculation and persistence step in that path runs through a tested
tool, and so do the report's notice, day table, source register and checklist.
The report's other prose is the agent's in V1.

## 5. Exercise the V1 scenario

Use one manageable example trip. Avoid designing a large evaluation suite
before the basic workflow works.

"One trip" bounds the suite, not the evidence. Two single-day routes and the
example multi-day track have been driven; the multi-day correction and the
overnight areas were exercised in slice 10 (docs/plan/history.md).

- [ ] Exercise one failed research/tool call and return an honest partial
      result or actionable error. **Not V1** (owner, 2026-12-27; slice 13's
      RC-6, docs/plan/history.md), kept simple: exercised offline by the fault scenarios of
      testing § 6 (discovery, research, nothing retrieved), and live runs
      report what they could not research as unknown
      (`20261226T201739Z-multi-day-short`: «mapped without a name, so it
      could not be researched»); a live run with a failed call is V2
      (docs/plan/future/v2.md § 3).

Use recorded research fixtures for repeatable checks where useful.
Clearly distinguish fixture-based runs from live research.

Done when:
The main scenario and correction work, actual delegation is observable,
and no critical issue prevents demonstrating the result. **Met** on
`20261228T195705Z-multi-day` (slice 13): the request served, the correction a new
version with the night kept, two research workers run on each of three days.

## 6. HTML views and demo GIF

A plan is a route, places along it, and the gaps between them; those read off a
map in a second and off JSON slowly. The views exist to make the demo legible
and, before that, to make a run inspectable while developing — the whole-trip
judgement in procedure §7 is the kind of thing a map answers and a transcript
does not.

### 6.1. HTML views

Slice 12 (closed 2026-12-24: docs/plan/history.md), on the MD report and
its maps (D-16).

- [x] Render the rider page by converting the MD report to HTML: its
      content as the MD has it, its closing metadata's paths included, and
      a stylesheet that adjusts widths and rules a table's cells (owner,
      2026-12-23). Converting
      is safe because code writes the whole MD and nothing edits it.
- [x] Render a separate dev page of a run's intermediate data, in the
      procedure's step order: the request versions, the track, the places
      found with their categories, the service gaps, the elevation profile,
      what the rider named and what it resolved to, the variants, the
      research's claims and failures, the saved versions and the day
      exports. What it
      shows of the run stays on it: the rider page holds the report's own
      paths and nothing more.
- [x] Both are written by the package and open as a file: no server, no
      script that recomputes a figure, no second interface to the tools, and
      no write to a plan. Anything shown comes from an artifact, the boundary
      D-06c draws for notes.
- [x] Draw the searched corridor and the service gaps explicitly, and show
      where elevation was not measured, which the model counts flat (D-09).
      A blank region of a map reads as "nothing is there" when it means
      "nothing was searched", which is D-04's rule with more at stake than in
      text.
- [x] Attribute OpenStreetMap contributors (ODbL, D-11). The map is offline
      SVG with no tiles, so opening a page discloses no location; a basemap is
      V2.
- [x] Test both pages offline over a fixture run, without a browser.

Read-only on purpose. Clicking a candidate set, adjudicating which place a
name meant, or anything else that feeds a choice back into planning is not part
of this milestone (docs/plan/future/v2.md § *Planner dynamic UI*).

### 6.2. The recording

Slice 13 (closed 2026-12-29: docs/plan/history.md): a live smoke run,
`20261228T195705Z-multi-day`, rendered from its transcript (RC-1).

- [x] Choose a short, representative scenario: vision § Success's request
      and correction on `example/multi-day.gpx`
      (`tests/fixtures/smoke/vision/`).
- [x] Prepare a clean run with public-safe input and output: the example
      track and request, a model as the rider, so no person's words; the
      example report checked for paths, addresses and variables.
- [x] Capture the request, worker delegation, validation, and final report:
      the GIF's beats, chosen by `docs/media/demo-cut.json` from the run's
      transcript (`scripts/demo/render.py`).
- [x] Show the rider page beside the rendered transcript of the session, so
      the result is visible as a route and not only as output (reworded from
      «beside the terminal»: the pane is drawn from the transcript, not
      captured).
- [x] Include the correction, kept brief (§ V1 scope): sent word for word,
      the night kept, day 2 at 10:00, the conflict it made put to the rider.
- [x] Remove secrets and sensitive information from the recording: the
      renderer refuses a frame holding a home directory, a `/tmp/` path, an
      e-mail address or a variable's value, and passed on the run's own
      transcript; the owner looked at the GIF.
- [x] Label edited or accelerated playback: on every frame and under the GIF
      in the README.
- [x] Add the GIF to the README with the exact command or prompt used.
- [x] Include a static example report: `example/report/report-v3.md`.

Done when:
A visitor can quickly understand what the project does and see evidence
that the multi-agent workflow actually runs, and a run can be inspected on a
map without a browser test being required to prove it works.

## 7. Documentation update and publication check

Updated in every slice. The final check was slice 13's (owner,
2026-11-22), closed 2026-12-29.

- [x] Update README.md to distinguish working features from planned ones:
      rewritten, each claim checked against the code.
- [x] Document installation, credentials, required tools, and the demo command
      (README § Quick start, QuickStart.md).
- [x] Describe the coordinator, workers, and deterministic tools briefly
      (README § How it works).
- [x] List the external services and development materials actually used
      (README § Sources and attribution, the shipped local facts included;
      the libraries in `pyproject.toml`).
- [x] Explain generated files and how to inspect a run (README § What a run
      writes).
- [x] Record known limitations and manual verification requirements (README
      § Limitations).
- [x] Update the operating procedure to match implemented behavior: read
      against the skill step by step, ten differences settled, procedure
      1.11v.
- [x] Verify setup instructions from a clean environment: QuickStart's
      commands from a fresh clone, the suite and ruff passing.
- [x] Review repository history and tracked files for secrets and private data:
      gitleaks over every commit, no leaks; the owner's words, paths and
      author address reviewed and published as they are (owner).
- [x] Confirm third-party attribution and redistribution requirements:
      OpenStreetMap on every map, Wikipedia's licence in the report, the
      tracks' sources in `example/README.md`, the local facts' pages in the
      README.
- [x] Remove stale instructions and mark this milestone's remaining work:
      none remains.

Done when:
Someone else can understand the project, reproduce the example with their
own credentials, and recognise its limitations.

## V1 demonstration acceptance

Met, each on a recorded run: a coordinator delegates to at least two focused
research workers (`20261121T184954Z-single-day-alt`); route and schedule
calculations use deterministic tools, and material researched claims retain
source references (`20261123T204155Z-single-day`); daily start times and
overnight areas appear in the result, and one correction preserves a locked
decision (`20261215T133834Z-multi-day`, `lock_is_kept` passing).

- [x] One GPX and explicit preferences produce a saved proposed itinerary:
      `20261228T195705Z-multi-day`, plan v3 saved, validated and accepted.
- [x] The report includes the experimental notice and verification tasks:
      `example/report/report-v3.md` § Notice and § Preparation and
      verification.
- [x] Incomplete research does not become fabricated certainty: testing § 6's
      offline fault scenarios (discovery, research, nothing retrieved);
      live runs name what they could not research as unknown
      (`20261226T201739Z-multi-day-short`: «mapped without a name, so it
      could not be researched»), and `20261228T195705Z-multi-day`'s report puts a museum's mapped
      closing 4 min after arrival to the rider rather than settling it. A
      live run with a failed call is V2 (§ 5, RC-6).
- [x] README instructions and the demo reflect the working implementation:
      the README checked against the code, the demo a live run of the
      command it shows.
