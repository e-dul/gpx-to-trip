# Slice 10b — the fourth consolidation: the package's structure

**Status: not started; scope triaged (owner, 2026-12-17), design next.**
**To pick up:** the design of batch 0, § *Batch 0 — tools and baseline*.
Begun as a placeholder (owner, 2026-11-30) so the commitment survived the
session that made it; rewritten by batch on 2026-12-17 after the scope
triage, the text before at `4e43f48`. Its place in the sequence is PLAN.md
§ Slice order's: before slice 11, which builds its report core on the result.
The restructuring runs under slice 10a's test levels, the multi-day ones
included (closed 2026-12-17).

Each item below names where it came from: *item n* is the owner's list of
2026-11-30, the others the slice or review that moved it here. Its figures
were measured on 2026-12-17 at 0.67.2 unless dated otherwise. Slice 9c's
layers (D-102: `constants/`, `types/`, `utils/`, `models/`) did or replaced
several items since 2026-11-30, and the modules the first list named
(`stages`, `research`, `result`, `places`) no longer exist under those
names.

## Why it is a slice

The package grew by command: a module per tool, the models gathered in one
package and later split by topic, helpers wherever their first caller was.
Some modules now hold more than one responsibility, value types sit outside
their layer, model files carry utilities, and date and time handling is
spread over several modules. It is structure only: no command's response or
document changes, which a replay over every scenario shows (testing § 6).

Two parts widen it beyond structure, without changing behaviour: the
specification's cleanup pass (batch 4; owner, 2026-12-15) and the triage of
the registers 9c left to it.

## The batches

The order makes each next one safe: the tools, then the models every module
imports, then the core, then the CLI over the reshaped core, then the
documents.

| Batch | Holds | Done when |
|---|---|---|
| 0 tools and baseline | the dependency table and definition map; the move script with its test; the doc budget's distribution; the planner's calls in time order; a baseline replay and planning load | the scripts run; the baseline recorded here |
| 1 models | validators as field types (§ *Models, proposed*); policy out of `models/research`; `models/__init__` exports `MODELS` only; repeated literals into `constants/` | a validator left is a rule across fields or has its own message; replay unchanged |
| 2 core | the layer allowlist reviewed, the stop lifecycle first; the package checked for code to move into the layers or subpackages; date and time in one place; the `DaySchedules` patterns; the two costs left to design if it keeps them | the allowlist holds only permanent exceptions, each with its reason; replay unchanged; gains as `--repeat` medians |
| 3 CLI and size | business logic out of the CLI, in the table's order; then the modules still over the size budget split | each `cli/` module holds parsing, the run's reads and writes, the response; no `src/` module over its budget |
| 4 documents | the register triage; the specification cleanup; the `dev` design reference | each register's marks resolved; the specification measured against batch 0's distribution |
| 5 close | the load re-measured against 9c; history.md | no document differs in a replay; the suite passes; each growth named with its reason |

## Batch 0 — tools and baseline

- **The dependency table and definition map** (item 1; definition map from
  slice 9c's task 19, 2026-12-09). Per module its fan-in (package modules
  importing it), fan-out (package modules it imports) and lines, recomputed
  at the slice's start; the splits of batches 2 and 3 are chosen from it.
  High fan-out with many lines is where more than one responsibility is
  likeliest.
  - On 2026-12-17 (an AST parse of `src/gpx_to_trip`, a scratch script that
    becomes this tool): fan-out `cli.stages` 25 (980 lines), `cli.support`
    24 (640, fan-in 13), `day_stops` 23 (606), `variants` 22 (831),
    `cli.research_plan` 21 (660), `cli.plan` and `cli.stop_candidates` 20,
    `stops` 18 (674). Fan-in `types.result` 56, `types.places` 34,
    `models.stops` 29, `models.request` and `models.plan` 26. On
    2026-11-30, for comparison: `stages` fan-out 13 and 1613 lines,
    `variants` 12, `discovery` and `ranking` 10; `research` 2299 lines,
    `stops` 2214, `cli/plan.py` 1951; fan-in `result` 23, `places` 16,
    `pacing` and `geo` 11.
  - *The definition map*, an option of the same script (a module path prints
    its map): each top-level definition of one module with its line, its
    length and the definitions of the same module it uses, from the AST. It
    chose 9c task 19's cut points (`resolve`'s match, lines 66–500, used
    nothing below it, and the rest used two of its names); a 13-line scratch
    script then, used five times. pyreverse, dropped below, does not show it:
    its graphs stop at the module and the class.
  - A command's own responsibility and its response are slice 11a's
    (§ *The commands reviewed*): they change behaviour, which this slice
    leaves out.
- **The move script, back in `scripts/repo/`** (item 9; owner, 2026-12-09:
  «10b will use that»). `move_definitions.py <source> <destination> <names>`
  moves module-level definitions with the imports they need, rewrites every
  importer in `src/`, `tests/` and `scripts/` to the defining module, and
  refuses a move that would leave the source reading a moved name or the
  destination importing the source; `--import-back` allows that one
  direction, `--into` joins an existing module (refused without it: slice
  9c's task 19 once merged into `stop_match` by mistake). Written for 9c's
  task 5, deleted with it (`84eb1ba^`, still absent 2026-12-17), used again
  for task 19's seven splits, 26–31 importers rewritten per models move.
  Batches 1–3's moves, a subpackage included, are of this kind; restored
  with its test before them.
- **`test_doc_budget.py` reports the size distribution** per document type
  (specification entries, procedure steps, skill sections, slice files,
  modules), not only the items over budget (owner, 2026-12-15; not built on
  2026-12-17): the measurement the specification cleanup (batch 4) starts
  from and is checked against.
- **The planner's calls in time order** (run review of
  `20261214T082706Z-multi-day-alt`, § 7 *Missing tools*, text at
  `0448872^`, tagged `[triage: ?]` there; owner, 2026-12-17). The reviewing
  agent rebuilt them from the transcript by hand once: `transcript_stats.py`
  gives calls by class and the slowest, no timeline. An option of that
  script. The same review printed a plan's days and stops by ad-hoc Python
  twice; that view is slice 11's (§ *For other slices to sync*).
- **The baseline:** a replay over every scenario and the planning load,
  measured against slice 9c's figures, so batch 5 can name each growth.

## Batch 1 — models

- **Utilities out of `models/`** (item 5). On 2026-11-30:
  `models/request.py` 18 validators, many the same line, list or quote check
  re-declared per class; `models/research.py` 9 validators, 10 methods, and
  two plain classes that are policy tables (`ResearchBudget`, `ClaimRule`,
  with `RESEARCH_BUDGETS` and `CLAIMS`); helpers called from outside
  (`list_items`, `candidate_id`). On 2026-12-17: 53 validators across
  `models/` (`request` 15, `request_record` 10, `stop_candidates` 7,
  `research_plan` 6, `research` 5, `stages` 5, `country_facts` 3);
  `_one_line`, `_bounded_text` and `_bounded_lines` still helpers in
  `models/base.py` called per field, `_check_distinct` and
  `_check_lines_distinct` still in `models/request.py`; `ResearchBudget`,
  `ClaimRule` and `CLAIMS` still in `models/research.py`, `RESEARCH_BUDGETS`
  gone; `list_items` now in `models/request_record.py`, `candidate_id` in
  `models/stops.py`. The rule proposed is § *Models, proposed*. It meets
  slice 9c's task 5 stage 2.
- **`models/__init__` exports `MODELS` only** (what is left of item 3). Item
  3 asked for direct imports (`from .models.stages import ...`) and left
  open which callers the rule is for and whether `models/__init__.py` keeps
  its re-exports (owner, 2026-11-30: «not everywhere»). D-102 decided it:
  only `MODELS` is imported through `gpx_to_trip.models`. On 2026-12-17 five
  test files and `cli/route.py` import `MODELS` that way and nothing else
  does (35 files did on 2026-11-30, 97 imports at 9c's task 5), but
  `__all__` still lists about 140 names. Closed but for that trim (owner,
  2026-12-17).
- **Repeated string literals as constants** (owner, 2026-12-12, seen in the
  stop candidates; from slice 10's close): no static type checker runs, so a
  `Literal` is checked only at runtime by pydantic. In `src/`, 2026-12-12 →
  2026-12-17: `"mandatory_stops"` 15 → 16 (7 files on 12-12),
  `"locked_decisions"` 9 → 13 (7), `"attraction"` 18 → 19 (10),
  `"overnight"` 11 → 15 (7), the severities `"error"` 113 → 120 (37) and
  `"warning"` 87 → 97 (32).

## Batch 2 — core

- **The layer allowlist reviewed** (item 4 recast and the allowlist note
  from slice 9c, joined; owner, 2026-12-17: «recast»).
  - *Item 4 as written* (2026-11-30): `pacing`, `result` and `places` are
    close to models: value types with thin logic, `result` and `places`
    importing nothing from the package; moved into `models/`, with the logic
    beside a type only where it is a method of it; then the same search over
    the other modules. D-102 sent value types to `types/` instead, and
    `result`'s and `places`' types are there (`types/result.py`,
    `types/places.py`); 9c's task 5 moved `places`' constants to
    `constants/`.
  - *The allowlist* (`tests/helpers/layer_allowlist.py`), reviewed here and
    unchanged until then (owner, 2026-12-08). The owner, at slice 9c's task
    5 design: «I don't like this idea but lets start update in structure and
    then resolve those later». Task 5 built it as designed: the entries its
    stages left, each with a reason.
  - *The review*: each of its 17 `dataclass` entries either moves to
    `types/` (logic beside it only as a method reading its own fields) or
    stays as a permanent exception with its reason. What replaces the list
    for those exceptions, and for a migration's tracking, is decided at
    design. The entries on 2026-12-17, by group:
    - the five stop classes (`stop_decided.DecidedStop`,
      `stop_marks.StopAddition`, `stop_match.StopMatch`,
      `stop_match.StopPosition`, `stop_plan.StopPlan`): with the stop
      lifecycle collapse, below;
    - `pacing.SpeedModel`, `RestModel`, `TripPacing` ("the pacing formulas
      and their assumptions"): to `types/`, the formulas as methods where
      they read only their own fields; the rest of item 4 as written;
    - `stops.Placed`, `day_load.DayLoad`, `variants.Proposed`,
      `brief.BriefInputs` (each holds one of the above): follow it;
    - `runs.Run` (file I/O, the run directory), `recorded.Replay` (reads
      recordings from disk), `local_facts.DayFacts` and `LocalFacts` (read
      the store, apply D-101): likely permanent;
    - `place_rules.CategoryResult` (applies the set-aside rule),
      `report.WrittenContent` (builds the report's lines),
      `survey.PlaceSurvey` (computes gaps and summaries),
      `discovery.StretchView` (emits a finding): read one by one.
- **The stop lifecycle collapses** (slice 9c's list, from
  docs/plan/engineering.md § *Stop and place models — the outlook*;
  separated from 8c 3.1's `models` split, owner, 2026-11-21). `StopPosition`,
  `StopMatch` and `DecidedStop` are the internals of `stops.place_day_stops`
  (D-40), and `StopPlan` and `StopAddition` are used by the schedule and the
  stages; all five are dataclasses outside `models` (checked 2026-11-21,
  unchanged 2026-12-17). A refactor of placement, so a run is replayed on it.
  Its own change; the first of the allowlist's groups. Slice 9c's scope
  triage moved it here (owner, 2026-12-05: «move to slice-10b»; 2026-12-07:
  lower priority than this slice's own items, deferred), and 9c kept the
  layers (`constants`, `utils`, `models`, `types`) in its task 5, which left
  these five classes out of its moves.
- **The package checked for code to move into the layers or into
  subpackages** (owner, 2026-12-17, widening item 4's "same search over the
  other modules"). Two kinds, both read from the dependency table and the
  definition map:
  - *Into the layers*: definitions the D-102 rules do not catch (a pure
    helper with no domain rule, for `utils/`; a value type that is not a
    dataclass) found in core and `cli/` modules.
  - *Core families into subpackages*: the package root holds 70 core
    modules, 44 of them in name families: `stop_*` 7 (with `stops`),
    `prefetch_*` 5, `checks_*` 5, `stage_*` 4, `research_*` 4, `day_*` 4,
    `ranking_*` 3, two each of `worker_`, `route_`, `resolve`, `request`,
    `report`, `overpass`, `local_facts`. Whether a family becomes a
    subpackage, and how that sits with D-102's layer table and
    `test_architecture.py`, is design; a moved module is a rewrite of its
    importers, the move script's work.
- **Date and time in one place** (item 7): an inventory of what each module
  computes (sun times, opening hours, durations, zones, the day's clock),
  then merged. On 2026-11-30 in `clock`, `hours`, `schedule`, `stages` and
  `pacing`; on 2026-12-17 `schedule` and `stages` are gone and `clock` is
  `utils/clock`: sun times in `hours`, `stage_readings` and `report`, zones
  only in `utils/clock`, durations in `pacing`.
- **Patterns from `DaySchedules`, for performance and readability together**
  (owner, 2026-12-16: «consider what kind of patterns can be used to improve
  performance and code quality based on the `DaySchedules` example»; from
  slice 10a). Slice 10a replaced `stage_proposal.day_schedules`, a closure
  behind a `Callable` alias returning a `(record, violations)` tuple, with
  the class `DaySchedules`: the cache its state, `violations(...)` for the
  split's search and `record(...)` for the outline, the record
  (`schedule_record`) built only when read. Same documents in every
  scenario; on the `multi-day` replay 409 records built instead of 27,985,
  `propose-stages` 9.2 → 8.4 s (median of three, `replay_versions.py
  --repeat 3`, with `route-1`). The patterns it shows, each a question for
  the reading of the modules:
  - *A closure behind a `Callable` alias* becomes a small class whose
    methods name what each caller reads. Left on 2026-12-17: `Assess`
    (`types/route.py:423`), which `day_fit` returns as a closure over the
    same keys as `DaySchedules` and could be its third method; `Locate`
    (`stage_readings.py:183`). `Transport` (`overpass.py`,
    `prefetch_geosearch.py`) is an injection point for tests and recordings,
    not this case.
  - *A tuple whose callers discard half* (`x, _ = …`): two callers wanting
    different halves suggest two named functions or accessors, and the half
    nobody wants in a loop is work done for nothing. 12 such unpackings in
    `src/` on 2026-12-16 and 2026-12-17 (`day_split.py`,
    `correction_reach.py`, `discovery.py`, `variants.py`, `stop_marks.py`,
    two in `cli/` on 12-16); each read for whether the discarded half costs
    anything.
  - *Serialise at the edge.* A record (`to_dict`, `asdict`, 5 `asdict`
    calls in `src/`) is built where it is written or shown, not inside a
    search that keeps only a figure. Its search: a `to_dict` inside a loop
    or a cached function whose caller reads one field.
  - *Memoised by its inputs, as state.* A cache keyed on a function's
    arguments held by an object with the inputs it was built from, not in a
    closure's dict, so its lifetime and its key are visible.

  How it is judged: a change of this kind alters no document, which
  `replay_versions.py` shows, and a gain is read as `--repeat`'s medians,
  never one pass (one pass showed this one as 15.9 s against 16.2 s, the
  machine's drift larger than the change), nor the profiler alone, which
  inflates many small calls (it showed `asdict` at 3.6 s for what was about
  1 s). Performance work starts from the profile, as before; readability
  alone is reason enough for the first two patterns.

## Batch 3 — CLI and size

- **Business logic out of the CLI** (item 6; owner, 2026-12-09, widening
  its first form: «`cli/places.py` split (1424 lines) into the command and a
  core module without I/O; `cli/plan.py` (1951) the same»). Slice 9c's
  module split did most of that first form: on 0.57.0 the two were 787 and
  645 lines. What is left is spread out. Largest `cli/` modules, 0.57.0 →
  2026-12-17: `stages` 772 → 980, `places` 787, `plan` 645 → 643,
  `support` 613 → 640, `research_plan` 606 → 660, and `stop_candidates`
  551. docs/development/architecture.md § The package holds a `cli.<group>`
  module to "their parsers, handlers, and response prose". Every `cli/`
  module is read for code that is none of those, nor reading or writing the
  run, and what is found moves to the package core, in the dependency
  table's order (a `cli` module's fan-out shows it first). Done when each
  `cli/` module holds only parsing, the run's reads and writes, and the
  response.
- **Modules over the size budget** (`tests/repo/test_doc_budget.py`, 800
  lines; owner, 2026-12-17): a task of their own, after the other moves.
  On 2026-12-17: `cli/stages.py` 980 (business logic out of the CLI likely
  shrinks it), `models/research.py` 846 (batch 1's policy move likely),
  `request.py` 842, `variants.py` 831, `research_merge.py` 823,
  `worker_review.py` 805 (no item touches the last four, `variants` only
  perhaps by the `DaySchedules` patterns). Each split cut where the
  definition map shows it, as slice 9c split the modules over 800 lines.
  Done when no `src/` module is over its budget.

## Batch 4 — documents

- **The triage of the registers, as slice 9c's task 1** (owner,
  2026-12-07: the same scope as 9c's, not a subset; 9c left engineering.md
  and PLAN.md's checklists to it: «ok until next consolidation triage in
  10b», «skip until next triage»). By the method in docs/documentation.md
  § How a document stays current, its paragraph *A register is triaged by
  marks, and the agent checks before it moves*. Registers, in this order:
  - docs/plan/engineering.md — its `[V1?]` and `[V2?]` tags (six and two on
    2026-12-07, five and two on 2026-12-17), what 8c kept with "checked
    2026-11-20", and what slices 9c, 10a and 10 add.
  - docs/plan/future/ — against PLAN.md § V1 scope as it then stands; the
    owner's `[V2?]` and `[V3?]` placements and `[NOTE …]`s; each `[DONE?]`
    (one, in future/index.md, 2026-12-17).
  - docs/trip-planning/lessons.md — each lesson still open, and each that
    has landed where it said it must.
  - docs/specification/index.md §6, and the `D-` entries amended so often
    that the entry no longer reads as one decision.
  - PLAN.md's milestone checklists (43 unticked on 2026-12-07), as 8c 1.2
    did: done 2026-12-15 at the owner's request (completed items cleared, V2
    items moved to docs/plan/future/, § Next action removed).
- **The specification's cleanup pass** (owner, 2026-12-15; in, as its own
  part of this batch, owner, 2026-12-17): 331 KB in 8 files on 2026-12-15
  (333 KB on 2026-12-17), 133 `R-`/`D-` entries averaging 36 lines, three
  over the 75-line budget (D-68 86, D-57 85, D-74 78), so the size is the
  count: entries merged or retired and the history kept inside them ("Built
  (0.63.x)", measurements) moved out, not text trimmed. Now that slice 10
  has closed and D-103 to D-109 are final. It also clears the
  specification's file budget warnings (2026-12-17: `research.md` 1155 of
  974 lines, `stages.md` 635 of 616, `stops.md` 970 of 949). Measured
  against batch 0's distribution.
- **A design reference for slice work, loaded by the `dev` skill** (owner,
  2026-12-09). Asked as "an architect or designer skill instead of `dev`, to
  save context and improve the process"; recorded in the form assessed the
  same day (the dev session's slice 9f work), not decided. Not yet written
  on 2026-12-17 (`.claude/skills/dev/` holds `SKILL.md`,
  `communication-style.md`, `self-review.md`).
  - *Tokens.* The `dev` skill's fixed load is about 20 KB (AGENTS.md 7.6 KB,
    the skill 4.9, communication-style.md 3.1, the memory index 4.2). What a
    design session does not need of it is about 5 KB: the commands,
    AGENTS.md's code boundaries and verification, and self-review.md (read
    only before reporting a change). A design session reads over 100 KB
    besides: PLAN.md is 30 KB, then slice files and `D-` entries. Of 12
    sessions under this project that the harness compacted since 2026-11-19
    (a grep of the transcripts for its `compact_boundary` event,
    2026-12-09), 10 were development sessions: long design sessions fill up,
    on plan files rather than on the skill.
  - *Process.* The rules for triage and design are spread over about ten
    feedback memories (triage in batches, scope not design, store
    discussions in full, other slices synced by appendix, plain words before
    ids, proceed on recommendations within a go, no question forms, and
    more) and PLAN.md § Planning levels, found one memory file at a time
    through the index.
  - *Options.* A separate skill: two "read first" lists that can drift
    apart, and a design session that turns into a build (as the 2026-12-09
    session did) needs both. A reference file beside the `dev` skill, read
    for triage and design work: one entry point, the memories on design
    folded into it and deleted from memory.
  - *Recommendation:* the reference file, written with the register triage
    above, which consolidates the development layer the same way. It is the
    development layer, so § *What it deliberately leaves out*'s "the skill"
    (the planner's) does not cover it.

## Batch 5 — close

The planning load re-measured against slice 9c's figures, each growth named
with its reason; `test_doc_budget.py`'s warnings read; the closed slice
files emptied into docs/plan/history.md; a replay over every scenario with
no document differing, and the suite passing (PLAN.md § Planning the next
slice, a consolidation's *Done when*).

## Models, proposed

Not decided; batch 1's design starts here.

- **A field's own rule lives in its type.** `OneLine`, `BoundedText` and
  `OneLineList` already carry `max_length`; the one-line and bounded checks
  (`_one_line`, `_bounded_lines`, `_bounded_text`) join them as
  `AfterValidator`s, and a `DistinctList` type replaces `_check_distinct`
  and `_check_lines_distinct`. A model then declares no validator for a
  single field unless its message is the field's own (`mandatory_stops`'
  "ask the rider whether they meant one stop or two").
- **A model validator is for a rule across fields**
  (`_spare_time_lines_are_stops`).
- **A method stays when it reads only its own fields** (`declined_keys`,
  `start_time_for`, `ref`, `cited`); one that needs another document moves
  to the module that has both.
- **Policy is not a model.** `RESEARCH_BUDGETS` (gone by 2026-12-17) and
  `CLAIMS` go to the module that applies them, or a policy module if two
  do.

## Left in scope, decided at design

Kept in the slice, the owner's final decision at design (owner,
2026-12-17). Both from slice 10a (2026-12-15); either joins batch 2 if kept.

- **The run manifest's file list rebuilt at every write** (owner,
  2026-12-15: «format is probably wasteful, could be topic for small
  optimization»). `Run.update_manifest` (`runs.py`, the walk at line 444 on
  2026-12-17) walks the whole run folder (`rglob`), sorts every path into
  `artifacts` and rewrites the manifest at each document written, so its
  cost grows with the square of the run's files. Measured on the
  `multi-day` scenario's replay (98 commands, under `cProfile`): 219 writes
  listed 27,754 paths, about 11% of the replay's time; the closing run's
  manifest is 94 KB, 265 artifacts and 211 document rows. What reads each
  part:
  - `documents`, the rows: nearly every command (`Run.documents`,
    `Run.latest_document`) and the test scripts (`grade_run.py`,
    `extract_scenario.py`, `restart_summary.py`, `run_stats.py`); each
    call reads and parses the whole file again, often several times a
    command;
  - `artifacts`, every file: only `close-run`'s response (the list and its
    count), and `worker_trial.py` and `planner_trial.py`, which keep it in
    step when they edit a run. run-layout.md and research.md say a worker's
    inbox file is listed there with no document row.
  - *Options:* (a) `artifacts` built once, at `close-run`: a closed run
    records what it does today, an open run's manifest lists no files; (b)
    the new path appended at each write, with no walk: a file written
    outside `_write_document` (inputs copied, worker inbox files) needs its
    writer to add it; (c) left as it is. Either change alters what an open
    run's manifest holds, which "structure only" excludes. Not a
    rider-facing cost: in real runs the commands' own time is the network's
    (below). Recommended at triage: (c).
- **`propose-stages`' day-split search is the offline levels' largest
  cost, not a real run's.** Under the same profile, `propose-stages` is
  about 55% of the multi-day replay: `day_split.starting_split` checks
  every candidate day once (cached, `stage_proposal.day_schedules`), 28k
  of them over 14 calls, each a full `day_stops.assess_day` whose
  `**day.to_dict()` (`dataclasses.asdict`, about 3.2 s of the profiled
  36 s) the search discards, reading only the violations. In real runs it
  is 0.5–7.1 s of a run's 64–477 s inside commands (single-day 12-09,
  multi-day 12-12, 12-14, 12-15), where `find-places-along-route` and
  `prefetch-references` hold most of it. A speed-up serves the test suite
  only; recorded, not proposed. *Partly done in slice 10a (2026-12-16):* the
  discarded record is no longer built (`DaySchedules`, batch 2); the days'
  evaluation itself, `derive_stop_plan` foremost, is unchanged. Recommended
  at triage: out.

## Dropped or moved (owner, 2026-12-17)

- **A static architecture tool** (item 2): `import-linter`, mollify and
  archunitpython compared on one contract (`models` imports nothing outside
  `models` and `result`), one adopted, its contracts run as a test. Slice
  9c's task 5 built `tests/repo/test_architecture.py` on the same rule (21
  tests, an AST parse, the D-102 layer rules and the allowlist), and 9c's
  sync note left "one of them" to this slice: the AST tests stay the check,
  the comparison dropped.
- **Script-only code out of the runtime** (item 8): code only `scripts/`
  used (`recorded`, five scripts and three package modules; `overpass_cache`,
  one of each) into a `gpx_to_trip.tools` subpackage. Its premise no longer
  holds: `recorded.from_environment` is imported by `cli/places` and
  `cli/prefetching`, `RecordingMissing` by `cli/app`, and
  `overpass_cache.FileCache` is the live cache in `cli/places`. Dropped.
- **pyreverse as a second tool** (owner, 2026-11-21). The package graph was
  to compare coupling across versions (fan-in `models` 15, `places` 12,
  `result` 10 at 0.22.3; the `cli_*` modules' fan-out 13–17 fell to ≤ 10
  after the `cli` split; edges into `runs` 8 → 0), but it resolves an import
  to the wrong module where two module names match (`from .ranking` in
  `models/__init__.py` drew `models → ranking`; `from .. import research` in
  `cli/support.py` and `cli/stages.py` drew `→ cli.research`), so both
  cycles in the 0.22.3 graph were false edges. The class graph shows no
  composition: a field typed `list[X]`, `X | None` or `Annotated[…]` draws
  no edge (`BriefCandidate.claims`, `.cluster`), so 59 of 155 classes had no edge, 67 of 70 inheritance edges
  pointed to `StrictModel`, and 113 attributes showed no type. The
  dependency table gives the coupling figures and the definition map the
  view inside a module, so pyreverse, `pylint` as a dev dependency and its
  output format are dropped. Samples stay untracked in docs/generated/
  (0.17.3 to 0.52.0, named by package version).
- **One place reference** (`PlaceRef`, `PlaceOnRoute`, from slice 9c's list,
  the outlook's second piece) across the place classes and `PlannedStop`'s
  join fields. It renames fields on the wire, a schema change and a minor
  version, where this slice changes no response or document ("a wire
  change in a structure slice", 9c's note, asked which gives way). Moved to
  slice 11, whose report core reads places across documents. The rename of a
  stop's minutes (`duration_min` against `minutes`) that used to join it
  went to slice 9c's task 12.
- **A plan's days and stops printed for a review** (the run review above,
  twice by ad-hoc Python): slice 11's report timeline is that view.
- **`.claude/skills/plan-trip/SKILL.md` over its size budget** (1178 lines,
  budget 917 on 2026-12-17): cutting it changes what the planner reads,
  which is behaviour, and this slice leaves the skill out. Its warning stays
  until slice 11a.

## What it deliberately leaves out

- Behaviour: any change a replay shows is a fault of the slice.
- The skill, the procedure and the workers' contract.

## Not decided

The order inside each batch, and each batch's design; the two items of
§ *Left in scope, decided at design*.

## For other slices to sync

Each row to be moved when the owner asks.

- **Slice 11:** one place reference (`PlaceRef`, `PlaceOnRoute`) across the
  place classes and `PlannedStop`'s join fields, a wire rename (a schema
  change and a minor version), from § *Dropped or moved* (owner,
  2026-12-17).
- **Slice 11:** a plan's days and stops printed for a run review, seen in
  the review of `20261214T082706Z-multi-day-alt` § 7 (ad-hoc Python twice);
  the report's timeline is that view, and a review reads it there rather
  than from a printer of its own (owner, 2026-12-17).
- **Slice 11a:** `.claude/skills/plan-trip/SKILL.md` over its size budget
  (1178 lines, budget 917 on 2026-12-17), left out of this slice because a
  cut changes what the planner reads; brought under budget where the
  planner's behaviour may change (owner, 2026-12-17).
