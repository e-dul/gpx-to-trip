# Slice 10b — the fourth consolidation: the package's structure

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-30) so the commitment survives the session that made it. Its place in
the sequence is PLAN.md § Slice order's: before slice 11, which builds its
report core on the result. The restructuring runs under slice 10a's test
levels, the multi-day ones included (closed 2026-12-17).

## Why it is a slice

The package grew by command: a module per tool, the models gathered in one
package and later split by topic, helpers wherever their first caller was.
Some modules now hold more than one responsibility, value types sit outside
`models/`, model files carry utilities, and date and time handling is spread
over five modules. It is structure only: no command's response or document
changes, which a replay over every scenario shows (testing § 6).

## What it would hold

Owner's list, 2026-11-30; each item's current state measured that day.

1. **The dependency table first.** Per module its fan-in (package modules
   importing it), fan-out (package modules it imports) and lines, recomputed
   at the slice's start; the splits below are chosen from it. On
   2026-11-30: `stages` fan-out 13 and 1613 lines, `variants` 12, `discovery`
   and `ranking` 10; `research` 2299 lines, `stops` 2214, `cli/plan.py`
   1951; fan-in `result` 23, `places` 16, `pacing` and `geo` 11. High fan-out
   with many lines is where more than one responsibility is likeliest.
   A command's own responsibility and its response are slice 11a's
   (§ *The commands reviewed*): they change behaviour, which this slice
   leaves out.
2. **A static architecture check.** `import-linter`, mollify and
   archunitpython compared on one contract (`models` imports nothing outside
   `models` and `result`), one adopted, its contracts run as a test.
3. **Direct imports, double-checked** (owner, 2026-11-30: not everywhere).
   `src/` imports models from their topic module (`from .models.stages
   import ...`) but for `cli/route.py`'s `MODELS`; 35 files in `tests/` and
   `scripts/` still import from `gpx_to_trip.models`. Which callers the rule
   is for, and whether `models/__init__.py` keeps its re-exports, decided
   here.
4. **Value types into `models/`.** `pacing`, `result` and `places` are close
   to models: value types with thin logic, `result` and `places` importing
   nothing from the package. Moved, with the logic beside a type only where
   it is a method of it; then the same search over the other modules for
   similar cases.
5. **Utilities out of `models/`.** On 2026-11-30: `models/request.py` 18
   validators, many the same line, list or quote check re-declared per class;
   `models/research.py` 9 validators, 10 methods, and two plain classes that
   are policy tables (`ResearchBudget`, `ClaimRule`, with `RESEARCH_BUDGETS`
   and `CLAIMS`); helpers called from outside (`list_items`,
   `candidate_id`). Proposed rule, § *Models, proposed*.
6. **Business logic out of the CLI** (owner, 2026-12-09, widening this
   item's first form: «`cli/places.py` split (1424 lines) into the command and
   a core module without I/O; `cli/plan.py` (1951) the same»). Slice 9c's
   module split did most of that first form: on 0.57.0 the two are 787 and
   645 lines. What is left is spread out: the largest `cli/` modules are
   `places` 787, `stages` 772, `plan` 645, `support` 613 and `research_plan`
   606. docs/development/architecture.md § The package holds a
   `cli.<group>` module to "their parsers, handlers, and response prose".
   Every `cli/` module is read for code that is none of those, nor reading or
   writing the run, and what is found moves to the package core. Item 1's
   table is where it shows first (a `cli` module's fan-out). Done when each
   `cli/` module holds only parsing, the run's reads and writes, and the
   response.
7. **Date and time in one place.** Today in `clock`, `hours`, `schedule`,
   `stages` and `pacing`: an inventory of what each computes (sun times,
   opening hours, durations, zones, the day's clock), then merged.
8. **Script-only code out of the runtime.** Code only `scripts/` uses
   (`recorded`, five scripts and three package modules; `overpass_cache`, one
   of each) into a `gpx_to_trip.tools` subpackage, which item 2's check keeps
   the runtime from importing.
9. **The move script, back in `scripts/repo/`** (owner, 2026-12-09: «10b
   will use that»). `move_definitions.py <source> <destination> <names>`
   moves module-level definitions with the imports they need, rewrites every
   importer in `src/`, `tests/` and `scripts/` to the defining module, and
   refuses a move that would leave the source reading a moved name or the
   destination importing the source; `--import-back` allows that one
   direction, `--into` joins an existing module (refused without it: slice
   9c's task 19 once merged into `stop_match` by mistake). Written for 9c's
   task 5, deleted with it (`84eb1ba^`), used again for task 19's seven
   splits, 26–31 importers rewritten per models move. Items 4–6 and 8 are
   moves of this kind; restored with its test before them.

## Models, proposed

Not decided; the design starts here.

- **A field's own rule lives in its type.** `OneLine`, `BoundedText` and
  `OneLineList` already carry `max_length`; the one-line and bounded checks
  (`_one_line`, `_bounded_lines`, `_bounded_text`) join them as
  `AfterValidator`s, and a `DistinctList` type replaces `_check_distinct`
  and `_check_lines_distinct`. A model then declares no validator for a single field
  unless its message is the field's own (`mandatory_stops`' "ask the rider
  whether they meant one stop or two").
- **A model validator is for a rule across fields** (`_spare_time_lines_are_stops`).
- **A method stays when it reads only its own fields** (`declined_keys`,
  `start_time_for`, `ref`, `cited`); one that needs another document moves
  to the module that has both.
- **Policy is not a model.** `RESEARCH_BUDGETS` and `CLAIMS` go to the
  module that applies them (`research`), or a policy module if two do.

## From slice 9c (owner, 2026-12-07)

Moved from slice 9c's scope triage (owner, 2026-12-05: «move to slice-10b»;
2026-12-07: lower priority than this slice's own items, deferred). Slice 9c
kept the layers (`constants`, `utils`, `models`, `types`), its task 5, which
leaves the five stop classes below out of its moves. Where the layers meet
this slice's items 2–5 is the first entry below (moved from 9c's § *For slice
10b to sync*, owner, 2026-12-09; its note on the move script is item 9).

- **10b's items 2–5 against task 5.** 10b item 2's static architecture check
  and task 5's layer tests in `tests/repo/test_architecture.py` check the
  same rule: one of them, decided when 10b starts, with task 5's tests built.
  Item 3's direct imports are task 5's convention, and the 97 test and script
  imports of `gpx_to_trip.models` its decision (rewritten). Item 4 moves value
  types (`pacing`, `result`, `places`) into `models/`, where task 5 moves
  `places`' types to `types/` and its constants to `constants/`: 10b's item 4
  reads task 5's result. Item 5's utilities out of `models/` meet task 5's
  stage 2.
- **A wire change in a structure slice.** One place reference renames fields
  on the wire, a schema change and a minor version, where § Why it is a slice
  says no command's response or document changes here. Which gives way is
  this slice's to decide. The rename of a stop's minutes (`duration_min`
  against `minutes`) that used to join it went to slice 9c's task 12.
- **The layer allowlist** (`tests/helpers/layer_allowlist.py`), reviewed
  here and unchanged until then (owner, 2026-12-08). The owner, at slice 9c's
  task 5 design: «I don't like this idea but lets start update in structure
  and then resolve those later». Task 5 built it as designed: the entries
  its stages left, each with a reason (the five stop classes kept out of
  stage 4 among them). What replaces it, for the permanent exceptions and
  for a migration's tracking, is this slice's to decide, with item 2's
  static architecture check.

1. **The second round of structure work: the stop and place outlook**
   (docs/plan/engineering.md § *Stop and place models — the outlook*;
   separated from 8c 3.1's `models` split, owner 2026-11-21). Two pieces, each
   its own change:
   - **The stop lifecycle collapses.** `StopPosition`, `StopMatch` and
     `DecidedStop` are the internals of `stops.place_day_stops` (D-40), and
     `StopPlan` and `StopAddition` are used by `schedule` and `stages`; all
     five are dataclasses outside `models`, live, checked 2026-11-21. A
     refactor of placement, so a run is replayed on it.
   - **One place reference** (`PlaceRef`, `PlaceOnRoute`) across the place
     classes and `PlannedStop`'s join fields. It renames fields on the wire:
     a schema change and a minor version.
2. **The architecture review: pyreverse as a second tool** (owner,
   2026-11-21). `tests/repo/test_architecture.py` stays the check on the
   dependency direction (docs/development/architecture.md § The package);
   pyreverse reports and gates nothing. Read from the sample output in
   docs/generated/ (untracked, 0.17.3 and 0.22.3, 2026-11-21):
   - **The package graph compares coupling across versions** — fan-in
     (`models` 15, `places` 12, `result` 10 at 0.22.3), fan-out (the
     `cli_*` modules' 13–17 fell to ≤ 10 after the `cli` split), edges into
     `runs` (8 → 0). It is not read for cycles: pyreverse resolves an import
     to the wrong module where two module names match, so `from .ranking`
     in `models/__init__.py` draws `models → ranking` (likewise `request`,
     `research`, `stages`, `stops`), and `from .. import research` in
     `cli/support.py` and `cli/stages.py` draws `→ cli.research`. Both
     cycles in the 0.22.3 graph (11 core modules, 4 `cli` modules) are these
     false edges.
   - **The class graph is item 1's field inventory**, before and after its
     two changes: every class with its fields. It does not show
     composition: a field typed `list[X]`, `X | None` or `Annotated[…]`
     draws no edge (`BriefCandidate.claims`, `.cluster`), so 59 of 155
     classes have no edge, 67 of 70 inheritance edges point to
     `StrictModel`, and 113 attributes show no type.
   - **Inside one module, a definition map** (slice 9c's task 19,
     2026-12-09): each top-level definition with its line, its length and
     the definitions of the same module it uses, from the AST. It is what
     chose task 19's cut points (`resolve`'s match, lines 66–500, used
     nothing below it, and the rest used two of its names), and what
     pyreverse does not show: its graphs stop at the module and the class.
     A 13-line scratch script then, used five times; the same AST parse as
     the list above's item 1 table, so an option of that script (a module
     path prints its map) rather than a second tool.
   - Output stays untracked in docs/generated/, named by package version.
     Decided here: `pylint` added to pyproject.toml's dev dependencies, the
     command as a line in CLAUDE.md § Commands, and the format (dot with
     its SVG, as the samples, or Mermaid).

3. **The triage of the registers, as slice 9c's task 1** (owner,
   2026-12-07: the same scope as 9c's, not a subset; 9c left engineering.md
   and PLAN.md's checklists to it: «ok until next consolidation triage in
   10b», «skip until next triage»). By the method in docs/documentation.md
   § How a document stays current, its paragraph *A register is triaged by
   marks, and the agent checks before it moves*.
   Registers, in this order:
   - docs/plan/engineering.md — its six `[V1?]` and two `[V2?]` tags (2026-12-07),
     what 8c kept with "checked 2026-11-20", and what slices 9c, 10a and 10 add.
   - docs/plan/future/ — against PLAN.md § V1 scope as it then stands; the
     owner's `[V2?]` and `[V3?]` placements and `[NOTE …]`s; each `[DONE?]`.
   - docs/trip-planning/lessons.md — each lesson still open, and each that has
     landed where it said it must.
   - docs/specification/index.md §6, and the `D-` entries amended so often
     that the entry no longer reads as one decision.
   - PLAN.md's milestone checklists (43 unticked on 2026-12-07), as 8c 1.2 did.
     Done 2026-12-15 at the owner's request: completed items cleared, V2
     items moved to docs/plan/future/, § Next action removed.

## From the owner (2026-12-09)

- **A design reference for slice work, loaded by the `dev` skill.** Asked as
  "an architect or designer skill instead of `dev`, to save context and
  improve the process"; recorded in the form assessed the same day (the dev
  session's slice 9f work), not decided.
  - *Tokens.* The `dev` skill's fixed load is about 20 KB (AGENTS.md 7.6 KB,
    the skill 4.9, communication-style.md 3.1, the memory index 4.2). What a
    design session does not need of it is about 5 KB: the commands,
    AGENTS.md's code boundaries and verification, and self-review.md (read
    only before reporting a change). A design session reads over 100 KB
    besides: PLAN.md is 30 KB, then slice files and `D-` entries. Of 12
    sessions under this project that the harness compacted since 2026-11-19
    (a grep of the transcripts for its `compact_boundary` event, 2026-12-09),
    10 were development sessions: long design sessions fill up, on plan files
    rather than on the skill.
  - *Process.* The rules for triage and design are spread over about ten
    feedback memories (triage in batches, scope not design, store
    discussions in full, other slices synced by appendix, plain words before
    ids, proceed on recommendations within a go, no question forms, and
    more) and PLAN.md § Planning levels, found one memory file at a time
    through the index.
  - *Options.* A separate skill: two "read first" lists that can drift apart,
    and a design session that turns into a build (as the 2026-12-09 session
    did) needs both. A reference file beside the `dev` skill, read for triage
    and design work: one entry point, the memories on design folded into it
    and deleted from memory.
  - *Recommendation:* the reference file, written with this slice's triage
    of the registers (§ *From slice 9c*, item 3), which consolidates the development layer
    the same way. It is the development layer, so § *What it deliberately
    leaves out*'s "the skill" (the planner's) does not cover it.

## From a run review (2026-12-14)

- **Two reads a review does by hand** (run review of
  `20261214T082706Z-multi-day-alt`, § 7; placed here by the agent, the review
  proposing no slice): the planner's calls in time order
  (`transcript_stats.py` gives classes and the slowest), and a plan's days and
  stops printed.

## From slice 10's close (2026-12-15)

Moved from slice 10's § *To sync with other slices* (owner's decisions as
dated).

- **Repeated string literals as constants** (owner, 2026-12-12, seen in the
  stop candidates): no static type checker runs, so a `Literal` is checked
  only at runtime by pydantic. Counted 2026-12-12 in `src/`:
  `"mandatory_stops"` 15 times in 7 files, `"locked_decisions"` 9 in 7,
  `"attraction"` 18 in 10, `"overnight"` 11 in 7, the severities `"error"`
  113 in 37 and `"warning"` 87 in 32.
- *`replay_versions.py`'s two additions* moved to slice 10a, item 2 (owner,
  2026-12-15): the replay is the check of this slice's refactor, so it is
  finished before it.
- **The specification's cleanup pass** (owner, 2026-12-15): 331 KB in 8
  files, 133 `R-`/`D-` entries averaging 36 lines, three over the 75-line
  budget (D-68 86, D-57 85, D-74 78), so the size is the count: entries
  merged or retired and the history kept inside them ("Built (0.63.x)",
  measurements) moved out, not text trimmed. Now that slice 10 has closed
  and D-103 to D-109 are final; it widens this slice beyond "structure
  only".
- **`test_doc_budget.py` reports the size distribution** per document type
  (specification entries, procedure steps, skill sections, slice files,
  modules), not only the items over budget (owner, 2026-12-15): the
  measurement the cleanup above starts from and is checked against.

## From slice 10a (2026-12-15)

- **The run manifest's file list rebuilt at every write** (owner, 2026-12-15:
  «format is probably wasteful, could be topic for small optimization»).
  `Run.update_manifest` (`runs.py`) walks the whole run folder (`rglob`),
  sorts every path into `artifacts` and rewrites the manifest at each
  document written, so its cost grows with the square of the run's files.
  Measured on the `multi-day` scenario's replay (98 commands, under
  `cProfile`): 219 writes listed 27,754 paths, about 11% of the replay's
  time; the closing run's manifest is 94 KB, 265 artifacts and 211
  document rows. What reads each part:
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
    run's manifest holds, which this slice's "structure only" excludes: the
    owner decides whether it joins here. Not a rider-facing cost: in real
    runs the commands' own time is the network's (below).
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
  only; recorded, not proposed.
  *Partly done in slice 10a (2026-12-16):* the discarded record is no
  longer built (below, and slice 10a item 9's *Built*); the days' evaluation
  itself, `derive_stop_plan` foremost, is unchanged.
- **Patterns from `DaySchedules`, for performance and readability together**
  (owner, 2026-12-16: «consider what kind of patterns can be used to improve
  performance and code quality based on the `DaySchedules` example»). Slice
  10a replaced `stage_proposal.day_schedules`, a closure behind a `Callable`
  alias returning a `(record, violations)` tuple, with the class
  `DaySchedules`: the cache its state, `violations(...)` for the split's
  search and `record(...)` for the outline, the record (`schedule_record`)
  built only when read. Same documents in every scenario; on the `multi-day`
  replay 409 records built instead of 27,985, `propose-stages` 9.2 → 8.4 s
  (median of three, `replay_versions.py --repeat 3`, with `route-1`). The
  patterns it shows, each a question for this slice's reading of the
  modules (item 1's table):
  - *A closure behind a `Callable` alias* becomes a small class whose
    methods name what each caller reads. Left on 2026-12-16: `Assess`
    (`types/route.py`), which `day_fit` returns as a closure over the same
    keys as `DaySchedules` and could be its third method; `Locate`
    (`stage_readings.py`). `Transport` (`overpass.py`,
    `prefetch_geosearch.py`) is an injection point for tests and recordings,
    not this case.
  - *A tuple whose callers discard half* (`x, _ = …`): two callers wanting
    different halves suggest two named functions or accessors, and the half
    nobody wants in a loop is work done for nothing. 12 such unpackings in
    `src/` on 2026-12-16 (`day_split.py`, `correction_reach.py`,
    `discovery.py`, `variants.py`, `stop_marks.py`, two in `cli/`); each read
    for whether the discarded half costs anything.
  - *Serialise at the edge.* A record (`to_dict`, `asdict`, 5 `asdict` calls
    in `src/`) is built where it is written or shown, not inside a search
    that keeps only a figure. Its search: a `to_dict` inside a loop or a
    cached function whose caller reads one field.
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

## What it deliberately leaves out

- Behaviour: any change a replay shows is a fault of the slice.
- The skill, the procedure and the workers' contract.

## Not decided

Its *Done when*, beyond a replay with no document differing and the tests
passing; the order of the items.
