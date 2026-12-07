# Slice 9c — the third consolidation, and the findings placed in it

**Status: not started; scope triaged by the owner on 2026-12-07** (§ *Scope,
triaged*). It is the consolidation slice the cadence in PLAN.md § Planning the
next slice calls for after slice 8c; its place in the sequence is PLAN.md
§ Slice order's. Unlike 8c it also holds findings that change behaviour, which
the owner placed here (tasks 12–17). Tasks 1–11 change none, and a replay shows
it before task 12 starts.

## Why it is a slice

Every slice ends with more open items than it started with (slice 9a,
docs/plan/history.md), and each run's findings land in the registers whether or
not a slice takes them. Slice 8c triaged docs/plan/engineering.md from 2,052
to 873 lines and moved what no slice before V1 needs to the future register (597 lines, 2026-11-20; docs/plan/future/
since 2026-12-07). Slices 9 and 9b will add their own findings. PLAN.md
§ V1 scope says by topic what is V1, and that is only useful if the registers
are then rearranged to follow it. Without a slice that
does it, the planning load grows back as it did between 7g and 8c, when the
skill and the procedure went from 96.5 KB to 122 KB.

## Scope, triaged (owner, 2026-12-07)

The review of this file's earlier list. Each line is the owner's decision; a
moved item is in full at its destination.

- **The layers stay** (task 5). The stop and place outlook (the stop lifecycle
  collapse, one place reference) and the pyreverse review went to slice 10b,
  at lower priority and deferred (slice 10b § *From slice 9c*).
- **Closed slice files**: already done for 9e, 9d and 9b (task 3).
- **What 8c named as left**: dropped. docs/plan/history.md's 8c row names
  nothing as left, and what 8c deferred is in the registers task 1 triages.
- **Slice 9b's findings stay here**, and the remaining tasks are put in one
  list (tasks 12–17).
- **The final plan's two end times** join the buffer (task 13): not a
  duplicate of 9d's entry 18, which reached §4.1's wording; the same cause,
  the buffer named twice and the rider's margin not seen.
- **X-12** (every backup reads "0 min out and back") removed: slice 11 holds
  it, § *Backups a rider can choose between*.
- **A break rhythm dropped where the rider's own stops are close**: V2,
  docs/plan/future/v2.md § *What a day's stop time may contain*.
- **T-2** (D-48's compatibility line held by shape, not version): D-48
  amended to say shape (task 4).
- **Responses**: one task (task 12).
- **What a planning run reads, and the step files**: the split by reader and
  a cheaper model with a dedicated script go to V2 (docs/plan/future/v2.md § *The
  planning workflow's structure*); the precedence paragraph's move and the
  measurement stay (tasks 6 and 10).
- **The owner's review notes on the skill and the specification**: the text
  fixes are this slice's (task 6), the structural notes V2 (future/v2.md, as
  above), the unclear ones asked, `--budget test` dropped (task 17).
- **The owner's note of 2026-12-05**: command discovery (task 7) and the
  README's sources (task 8) here; a pilot of the pipeline building its own
  tools here (task 9), the main part V2 (future/v2.md, as above).
- **The worker's own record overriding the register's** (slice 9b's
  leftover): checked here, a count of the results that use it (task 11).

## Tasks

In this order: tasks 1–11 change no behaviour and end in a replay that shows
it; tasks 12–17 change behaviour and end in a run.

1. **The triage of the registers, by 8c's method.** The owner marks each
   item of a register `[DONE?]`, `[FUTURE]` or `[DROP]`, or names the slice
   it goes to; the agent checks each `[DONE?]` against the code and records
   what it found ("open, checked <date>: …" where it is not done), moves each
   item to where the mark says, and rewrites every citation of a moved
   section in the same change. Registers, in this order:
   - docs/plan/engineering.md — as the owner's staged pass of 2026-12-05 left
     it (476 → 389 lines); the rest of its triage, its `[V1?]` and `[V2?]`
     tags and what 8c kept with "checked 2026-11-20", is slice 10b's (owner,
     2026-12-07).
   - docs/plan/future/ (split by version 2026-12-07, index.md) — against PLAN.md § V1
     scope: an item in V1 there leaves for the slice that builds it; each
     `[V2?]` and `[V3?]` placement is put to the owner. Its `[DONE?]` marks
     were checked against the code on 2026-12-07: the built items deleted
     (among them *Whether development instructions reach a planning worker*,
     answered by `omitClaudeMd: true`), the rest rewritten to what is left.
     Read against every row of § V1 scope on 2026-12-07: no item there is V1;
     each that names V1 says V1 leaves it out.
   - docs/trip-planning/lessons.md — each lesson still `Open`, and each that
     has landed where it said it must.
   - docs/specification/index.md §6 open questions, and the `D-` entries
     amended so often that the entry no longer reads as one decision. The
     owner's notes on §4.6 and §6 were this item's: §4.6 moved to
     docs/development/architecture.md § Runtime evolution (owner,
     2026-12-07). §6 taken one by one (owner, 2026-12-07); a question leaves §6 for
     the register that holds it, or becomes a `D-` entry:
     - the cheap stop: removed from §6; its home is docs/plan/future/v2.md
       § *Stops and days*, the specification keeping D-90's deferral.
     - A-12's stop budget: removed from §6; the terms and direction of an
       override joined *Settled since* (D-54, D-81, D-85), whether it is right
       stays A-12's Provisional status and v2.md's *Refine the rest and meal
       rule*. Noted, not decided: half of A-12's trigger («a rider states their
       own pattern») has fired, in the smoke run's «snack breaks at shops every
       ~25 km».
     - Where a constraint's position lives: removed. A named stop's position
       is the stop candidates' (D-25, D-55); a locked day end is slice 10's
       MD-6 and engineering.md's *A locked boundary*; a limit over part of the
       route is task 13 (a).
     - How a rider narrows a run: removed. The priority is D-53; the exclusion
       is docs/plan/future/v2.md § *A rider narrowing what is researched*.
     - §6 itself: no questions kept; it says where they live (§5's
       Provisional, the plan), *Settled since* dropped (§9 lists the ids), and
       docs/documentation.md's rule for an unsettled question rewritten to
       match.
   - PLAN.md's milestone checklists: skipped until the next triage, slice
     10b's (owner, 2026-12-07).
2. **The triage method written down once.** 8c ran it by hand across one
   session. Before task 1 repeats it, docs/documentation.md § How a document
   stays current states the marks, what the agent verifies for each, and that
   a move rewrites its citations, so a fourth consolidation cites it rather
   than re-deriving it.
3. **Closed slice files removed.** Checked 2026-12-07: 9e, 9d and 9b are
   deleted, each with its line in docs/plan/history.md. What is left: a slice
   closed before 9c closes, emptied by docs/documentation.md's rule and
   deleted, a finding its file still holds going to a register first.
4. **D-48 says shape** (T-2, from slice 9's analysis, 2026-11-22). D-48's
   compatibility line is held by document shape, not by version: no reader
   compares `tool_version`. A 0.14.0 run was accepted by `propose-stages`,
   `validate-plan` and `save-report` on 0.24.0. Closed by amending D-48 to say
   shape; a check on the line was the other option, which is code.
5. **The layers enforced: `constants`, `utils`, `models`, `types`** (owner,
   2026-12-03; proposed, not yet built; kept here, owner 2026-12-07). A
   refactor of where definitions live and how they are imported. It changes
   no behaviour and no wire shape, so no version bump unless a stage turns
   out to change one. Its rules are a `D-` entry first
   (docs/development/architecture.md § The package: a rule change is argued in
   a `D-` entry before `tests/repo/test_architecture.py` is edited).
   - **Why.** `models` is meant to be the contracts and nothing else, yet
     three edges leave it (measured 2026-12-03): `models/base.py` imports
     `CATEGORIES`, `MINOR_KIND_NAMES` and `ON_DEMAND` from `places`,
     `models/request.py` imports `clock.zone`, and `models/stops.py`
     imports `text.slug`. `places.py` (568 lines) holds both constants
     (`CATEGORIES`, `Category`, `TagGroup`, `MINOR_KIND_NAMES`,
     `ON_DEMAND`, `LABEL_CATEGORIES`) and runtime types (`Place`, used in
     25 files, `CategoryResult`, `Discovered`, used in 14). The pyreverse
     fan-in figures (`places` 12, `result` 10 at 0.22.3; slice 10b § *From
     slice 9c*) are the same coupling seen from the other side.
   - **The layers**, each importing only the ones to its left:
     `constants` (the standard library only) → `utils` (that, and
     `constants`) → `models` (those, pydantic and its sibling models) →
     `types` (`constants`, `utils`, `models`) → the core modules →
     `cli`. A lower layer never imports a core module or `cli`.
   - **Conventions, enforced by test:**
     - **Absolute imports** inside `src`:
       `from gpx_to_trip.types.places import Place`, never
       `from ..types.places import Place`. Today 522 `src` imports are
       relative and none absolute. A path then names its layer and stays
       valid when a module moves, so no move recounts dots. Ruff's
       `TID252` (`ban-relative-imports = "all"`) is the lint; the
       architecture test asserts it too. Whether `pyproject.toml`
       enables the rule family, and whether its fix covers
       `from . import x`, is checked first.
     - **A name is imported from the module that defines it**, never
       through a re-exporting `__init__`. Today `src` has 116 direct
       `from .models.<topic> import` sites and 2 through the `models`
       facade; tests have 86 through it.
     - **`__init__.py` of `constants/`, `utils/` and `types/` is empty.**
       The exceptions are `cli` re-exporting `main` and `models` keeping
       `MODELS`, the schema registry.
     - **No aliased import** of a package name (`import x as y`,
       `from m import n as o`), and no `from gpx_to_trip import <module>`
       from the new layers: one name, one path, one module object.
   - **Names are `constants/<domain>.py` and `types/<domain>.py`**, with no
     `_constants` or `_types` suffix (owner, 2026-12-03): the folder
     already says the kind. `models/request.py` beside `request.py`
     already has the same basename in two layers, so the convention is
     the package's own.
   - **What moves to `types`** is a dataclass that is pure data and is
     imported by two or more modules: no file access, no store or model
     call, no computation beyond its fields. A `LocalFacts` (11 users),
     `TripPacing` (11) or `Run` (21) carries logic or I/O and stays in
     its module, on a short allowlist with a reason per entry. A frozen
     row-shape dataclass a constant table needs (`Category`, `TagGroup`)
     is stdlib and sits in `constants`.
   - **Decided (owner, 2026-12-03):** `geo` moves to `utils/geo.py`
     (imports only the standard library, so it is a utility, and its
     `Point`, `Segment` and `BoundingBox` then sit below `types`; the
     "geo stands alone" test carries over), and the 86 test imports of
     the `models` facade are rewritten to direct paths. The docstring of
     `models/__init__.py` ("an import site names `models` and not the
     topic") is already false in `src` and is corrected.
   - **Stages**, each green on `uv run pytest` and `uv run ruff check .`
     before the next, each a change of its own, moves kept apart from
     edits so `git blame -M` follows them:

     | # | Stage | Size (grep, 2026-12-03) | Risk |
     |---|---|---|---|
     | 0 | Relative imports to absolute, nothing else | about 522 lines in most of the 80 modules; wrapping adds some | low: type checker and suite |
     | 1 | The layer tests in `tests/repo/test_architecture.py`: a layer map (a module's layer is its first path segment), the import rules above, a test that every module has a layer, and a shared-definition test (a dataclass or constant two or more modules import is in `types` or `constants`, or on the allowlist). The `D-` entry. The known violations start on an allowlist the later stages empty | tests and one spec entry | low |
     | 2 | `models` decoupled: the `places` vocabulary to `constants/places.py`, `clock.zone` to `utils/clock.py`, `text` to `utils/text.py`, `geo` to `utils/geo.py` | about 25 source files (`text` 9 importers, `clock` 14, `geo` 11), about 4 test files | low |
     | 3 | `places.py` split into `constants/places.py` and `types/places.py` (nothing left of `places`). The `pacing`, `survey`, `geo` and `route` constants to `constants/`. The two `REFUSAL_REASONS` (`request.py`, `research_constants.py`) become one | about 33 source files, about 25 test files | medium: a `Place` method that reads `CATEGORIES` decides where it goes |
     | 4 | The shared data-only dataclasses to `types/`: `Issue`, `Result` and `Refusal` first (43 source files, 28 test files), then `Leg`, `ViewBin`, `DensityBin`, `Span`, `StopContext`, `CheckResult`, `CandidateWeight` and the rest the test lists | the widest edit | medium on volume, low on risk |
     | 5 | docs/development/architecture.md's table and rules paragraph, the `models/__init__.py` docstring, citations of a moved module (about 40 documents mention `places`; about 5 name a module by file), the allowlist emptied | documents | low |

   - **The stop classes stay out of stage 4.** The stop lifecycle collapse
     and `PlaceRef` change the same classes (`StopPosition`, `StopMatch`,
     `DecidedStop`, `StopPlan`, `StopAddition`), and they are now slice 10b's,
     after this slice (owner, 2026-12-07). Stage 4 leaves those five out, on
     the allowlist with that reason, so a dataclass is not moved and then
     removed.
   - **Overlap with slice 10b.** 10b's items 2 (a static architecture
     check), 3 (direct imports), 4 (value types into `models/`) and 5
     (utilities out of `models/`) cover the same ground, and its item 4
     moves value types *into* `models` where stage 4 moves them into
     `types`. § *For slice 10b to sync*.
   - **Effects.** Runtime behaviour is unchanged: the risk is an import
     cycle, which `test_no_import_cycle` catches, and pydantic schemas
     are unaffected as no `models` class moves. History of a moved file
     follows with `git log --follow` per file only. Citations such as
     `src/gpx_to_trip/day_load.py:42` in documents go stale for a moved
     module and are fixed in stage 5. Stages 3 and 4 are done while no
     other slice is editing `places` or `result`.
   - **Done when.** Every module has a layer and the layer tests pass
     with an empty allowlist apart from the logic-carrying dataclasses
     and the five stop classes, each with its reason; no relative import
     is left in `src`; no re-exporting `__init__` is imported from inside
     `src`; `uv run pytest` and `uv run ruff check .` pass; a replayed run
     (docs/development/testing/index.md § 6) is byte-identical to its
     record.
   - **Not decided.** Whether the first delivery stops after stage 2
     (the `models` rule with the smallest diff), as proposed, or runs
     through stage 3.
6. **The skill and the procedure index, by the owner's notes.** No rule
   changes, so a run does nothing differently; the replay before task 12
   shows it.
   - The text fixes of § *The owner's review notes*: what is the
     specification's and restated in the skill goes, a rule stated as a note
     becomes a rule, commands stop heading the procedure.
   - The rows *to be clarified* are put to the owner one by one, each
     answer applied or moved.
   - The procedure index's precedence paragraph (lines 3–6) moves to
     docs/documentation.md, which already states the precedence; this
     changes no run (§ *What a planning run reads at its start*).
   - SKILL.md is the budget test's largest planning document over budget
     (920 lines against 867, 51.5 KB on 2026-12-07; at 9e's measure
     SKILL.md was 11.3k tokens of the first call, about 45 KB). Cutting the
     restated specification is its trim.
7. **Command discovery: `--help` against docs/development/tools.md** (owner's
   note, 2026-12-05: «improve/simplify commands discovery and common/basic
   information access, consider `uv run gpx-to-trip --help` covering part of
   development/tools.md»). Today `uv run gpx-to-trip --help` lists the 30
   commands with one line each, and tools.md (1318 lines, over its budget of
   1211) holds § The response and each command's section. The task decides
   what `--help`, top level and per command, carries so a development
   session reads it in place of part of tools.md: the commands, their flags
   and one line each from the parser, tools.md keeping the response contract
   and each command's design. Not decided: whether tools.md's command list is
   generated from the parser or points to `--help`. The planner's side, a
   response's shape read at one deliberate miss, is task 12's.
8. **The README's data sources** (owner's note, 2026-12-05: «OSM is mentioned
   in readme as data source, add wiki and geosearch»). README.md:95 names
   OpenStreetMap through the Overpass API as the place data; Wikipedia and
   Wikidata appear only in the privacy list (README.md:100, the prefetch),
   and the geosearch for linkless sights (slice 9b) not at all. A text fix:
   each source the package queries, what it gives, and its licence or
   attribution where it has one.
9. **A pilot: the pipeline builds a tool it uses** (owner's note, 2026-12-05:
   «Self tooling and improving pipeline - make pipeline build tools it uses
   along a way and improve - human input should be limited to setup and
   potential experiment/test ideas (self review + post planning?)»; split
   2026-12-07: a pilot here, the main part V2, docs/plan/future/v2.md § *The
   planning workflow's structure*). In 9c: one tool this slice's own work
   needs, built by the agent as the work reaches it, and a few lines on what
   it saved and what the owner still had to do. Candidates, not decided: the
   move of a register item with every citation of it rewritten (tasks 1–3),
   or task 10's measurement in one command.
10. **The load re-measured, against 8c's figures.** By the same method (bytes,
    tokens as bytes ÷ 4) and with 8c's run statistics tool where 8c built it:
    the documents a development session loads, the coordinator's fixed load,
    a worker's fixed load, and the run data per layer on one run of each
    route. Whatever grew past 8c's closing figure is either trimmed here or
    named with the reason it grew. `tests/repo/test_doc_budget.py`'s warnings
    are read and each is cleared or its budget changed with a reason
    (§ *The budget warnings*).
    A worker's fixed load, live: the empty cases of testing § 7, *The worker
    benchmark, live* (`peak_context_tokens`, about 15k on 2026-11-26).
    The run and session figures come from `scripts/measure/run_benchmark.py
    --session` (testing § 4, *The run benchmark*), whose span ends at the turn
    calling `close-run`, as § *Tokens*' hand count did; its first-call split
    by source is slice 9e's C-1 measure. Recorded for routes 1 and 2
    (2026-11-26): the coordinator's first call 50.9k and 54.0k, SKILL.md 11.3k
    and 11.2k of it. The starting load is more than the first call:
    § *What a planning run reads at its start*.
11. **The worker's own record overriding the register's** (slice 9b's
    leftover, § *Leftovers of slice 9b's review*; owner, 2026-12-07: the check
    runs here). When a worker cites a source, the tool adds the run's own
    record of it; a worker that wrote its own record under the same id keeps
    it, and the run's is not added (`worker_review._carried_sources`, D-41: a
    worker may mark a source `conflicting` where the mapped value lost to the
    operator's page). Batch F removed the contract's sentence telling workers
    so (research-worker.md now says the run resolves a citation, «so you need
    not carry it»), so the code keeps a path no worker is told of. The check:
    in the recorded worker results and the worker trial sets, count the
    results carrying a source whose id is also in the run's register, and
    record the count. None: the path is unused, and the slice that next
    touches D-41 decides whether it goes. Some: the contract's sentence comes
    back, or the worker's record is losing the run's, each named with the
    results found.

**Before task 12:** `uv run pytest` and the offline replays pass as before
(docs/development/testing/index.md § 6), the consolidation's *Done when*.

12. **What a response carries.** One minor version for the response shapes it
    changes. Joined from § *What a response repeats*, § *`--field` over list
    items of different keys*, § *Finding a response's shape costs a failed
    call*, § *The planner reads every response whole* and § *One name for a
    stop's minutes*:
    - a response leads with what the planners' filters kept, and stops
      repeating what a path and version would do (`places_read.parameters`,
      absolute paths, `propose-stages`' `pacing`);
    - a `*` step's error names the item and how many hold the key, option
      (a); every key on every item, option (b), decided with the shapes
      above;
    - one skill line: an unknown path's error lists the keys at that level;
    - one name for a stop's minutes in the stages document, the response and
      the skill.

    Not decided: whether to find first why batch F's planner stopped piping
    (§ *The planner reads every response whole*).
13. **The buffer on the rider's own margin, and the day's end said once**
    (§ *The buffer stacks on the rider's own margin*, § *The final plan states
    two end times again*). Options (a)–(c) there, recommended together; the
    plan's message at step 10 states the day's end as §4.1 does.
    § *A buffer per day, flat whatever the day's length* holds the open shape
    and comes with it.
14. **What is at a rider's stop** (§ *What is at a rider's stop*).
    Recommended: (a), a reading of the rest facilities within a short reach.
15. **Minutes asked before places are proposed** (§ *Minutes asked before
    places are proposed*), a rider-visible change of D-68. Recommended: (b)
    with (c).
16. **A repeated query refused** (§ *A repeated query is refused, and
    discovery loses the category*). Options (a)–(c) there; not decided.
17. **`--budget test` dropped** (D-36; the owner's note on SKILL.md § 5:
    «imho dead feature, never used»).

**Closing run**: a run on route 1, smoke or driven, the owner's choice on
cost, whose findings are the next register.

## Evidence

### From slice 8c's closing runs (2026-11-21)

Moved from the 8x register (owner, 2026-11-22). The cost factors (C-1 to C-3)
and the tool gaps (G-1 to G-8) moved to slice 9e (owner, 2026-11-27). X-12
went to slice 11 (owner, 2026-12-07). Runs 1–3 are slice 8c's closing runs on
package 0.23.7: `20261121T181202Z-single-day` (route 1),
`20261121T184954Z-single-day-alt` (route 2) and `20261121T192906Z-single-day`
(route 1).

#### Tokens

Coordinator: calls to `close-run`, context at the first call → at
`close-run` (the session's peak), output to `close-run` (the session's). Each
worker: calls, context at the first and the largest call, output. The method
is slice 9e § Cost factors'.

**Changed 2026-11-21:** the coordinator column used to give `transcript_stats`'
turns and its "largest" context, which include the review turns after the
close and which were read at different moments of each review: run 1's 194k was
neither its value at the close nor its peak. All three runs were recomputed
from their transcripts on one basis. Only the value at `close-run` compares
across runs; the peak grows with whatever development discussion follows. The
8d baseline is left as recorded (turns and peak), since its session mixed
development and planning throughout.

| # | Coordinator | research-sights | research-services | Files / responses |
|---|---|---|---|---|
| 8d baseline | 208 turns, 60k → 400k peak, 133k out (the session also held development work) | 7, 6k → 77k, 40k | 7, 5k → 33k, 13k | 103 files, 6.1 MB; responses 141.6 KB |
| 1 | 68 calls, 59k → 167k (237k), 44.5k out (73.8k) | 6, 5.6k → 76k, 41k | 9, 4.9k → 43k, 16k | 105 files, 8.7 MB (prefetch 6.35 MB); responses 207 KB |
| 2 | 87 calls, 59k → 215k (276k), 68.8k out (88.5k) | 7, 5.6k → 88k, 50k | 7, 4.9k → 41k, 16k | 137 files, 6.2 MB (prefetch 3.2 MB, the marketdino.pl page 815 KB); responses 359 KB |
| 3 | 81 calls, 59k → 188k (277k so far), 62.9k out (102.6k so far) | 6, 5.6k → 73k, 42k | 7, 4.9k → 44k, 23k | 119 files, 8.8 MB (prefetch 6.1 MB, the marketdino.pl page stored twice, 1.6 MB: X-32); responses 229 KB |

What run 1 showed:
- **The coordinator came out lighter.** Its session peak fell from 400k to
  237k, and its session output from 133k to 74k: both are whole-session
  figures, as the baseline's are. It stood at 167k at `close-run`. `schema` reads came to 22.8 KB over 9 calls,
  against 51 KB over 12.
- **The workers are unchanged.**
  - `research-worker.md` is the largest fixed item, 17.4 KB per worker.
  - Services also read `worker-result.schema.json` (6.8 KB) even though it had
    the example.
  - Sights spent its tokens on web results (30 KB) and on the writing turn.

What run 2 showed:
- **The coordinator grew with the corrections**, not with the route.
  - Three §10 rounds brought 7 `propose-stages` calls (85 KB) and 8 `query-break` calls (43.5 KB). The total response bytes rose from 207 to 359 KB.
  - At `close-run` its context was 215k; its session peak, 276k, came during the review turns after the close.
- **The workers repeat run 1.**
  - Both ran on `claude-haiku-5-5`.
  - `research-worker.md` was again 17.4 KB per worker.
  - Services again read `worker-result.schema.json` (6.8 KB) even though it had the example.
  - Sights' web results came to 33.9 KB.

What run 3 showed:

- **The coordinator sits between runs 1 and 2.** One §10 round: 188k at `close-run`, against 167k and 215k. Its `schema` reads came to 19.8 KB over 8 calls. The session peak, 277k so far, again comes from the review turns after the close.
- **The workers repeat runs 1 and 2.**
  - Both ran on `claude-haiku-5-5`.
  - `research-worker.md` was 17.4 KB per worker.
  - Services did not read `worker-result.schema.json` this time.
  - Sights' web results came to 24.8 KB; 6 of its 12 candidates found nothing.
- **The coordinator was idle for the whole research wait**: about 2 min for services, 3.3 min for sights (X-29).

#### What a planning run reads at its start

For task 10. Measured 2026-11-23 from run 3's transcript, `988a1da9`, closed
at call 81, and today's `5f2263f9`. At calls 1–3 it reads the procedure index
(10.9 KB, whole), vision.md § Non-negotiables (about 1.4 KB),
procedure/request.md (4.7 KB) and `schema --model request-record --example`,
together about 18 KB, 5–6k tokens. These are fixed load as well: they are
re-read on every later call, about 0.4–0.5M per run on top of the skill. The
real starting load is therefore about 58–59k, not the 53.0k measured at the
first call. The other six step files (route, places, stops, stages, research,
validation, 45 KB) were never read in run 3, although SKILL.md tells the
coordinator to read the step's file at each step. What follows from that, the
step files against SKILL.md and the split by reader, is V2
(docs/plan/future/v2.md § *The planning workflow's structure*).

In the index, which is read: the precedence paragraph (lines 3–6, which names
docs/development/index.md) and § *How to read a step* (2.4 KB) speak to whoever
maintains the step files. They describe the documents' layout, not planning,
and a coordinator that reads no step file gains nothing from them. The
precedence paragraph's move is task 6.

### What a response repeats

8c 2.1's measurement, 2026-11-20, package 0.18.0. For task 12. Every response
that reads the discovery pass carries `places_read.parameters` (365 B:
endpoint, query budget, bin size, categories) where its path and version would
do. Paths are absolute (120–130 B each, 260–670 B a response) where
run-relative would do. `propose-stages` returns the trip's `pacing` (1.5 KB),
which is fixed after §1 and is in the document. About 2–3 KB a call. A
response's shape changes: a minor version.

### From slice 9d (2026-12-03)

Small bugs from slice 9d's closing runs (owner, 2026-12-03: 9c takes them;
one that does not fit its scope moves again). Evidence: route 2's
re-recording (run `20261203T090048Z-single-day-alt`, the owner driving,
0.41.0, planner Sonnet 5.5 at high; session `e4872a9f`), 11
`field_unknown` refusals of about 105 calls, each a retry turn.

#### `--field` over list items of different keys

For task 12.

- **What happens.** A `*` step needs every item to hold the key
  (`cli/support.py`, `project`: "one stop missing a field is an error, not
  a gap"), and the error lists the failing item's keys without its index,
  so it reads as "no such field". 5 of the 11: `resolve-stops`'
  `candidates.*.outcome.name`, `.at_km`, `.considered` (an outcome's keys
  differ by resolution: matched, position, unresolved) and `query-places`'
  `places.*.tags.opening_hours`, `.tourism` (a place's tags hold only what
  it has: «Available at that level: historic»).
- **Options.** (a) The error names the item and how many hold the key
  («item 3 of 7 lacks `name`; 4 hold it»): a message, no case added.
  (b) The items carry every key, `null` where it does not apply: the case
  removed at its source, a response-shape change and a minor version.
  Recommended: (a) now, (b) with § *What a response repeats*.

#### One name for a stop's minutes

For task 12. It joined the place reference before that went to slice 10b
(owner, 2026-12-07); a field rename on the wire belongs with task 12's minor
version, and 10b changes no response.

- **What happens.** The stored stages document holds a stop's
  `duration_min`; `propose-stages`' response calls it `minutes`; skill §6
  says `duration_min` ("its `minutes_origin` says whose its `duration_min`
  is"). The planner's first read guessed `stops.*.km` and
  `stops.*.duration_min`; the error listed `at_km` and `minutes`.
- **Fix, proposed.** One name in the document and the response, the
  skill with it: a field rename on the wire.

#### Finding a response's shape costs a failed call

For task 12.

- **What happens.** 5 of the 11 were guessed paths (`stops.*.km`,
  `days.*.spare_time`, which is on the variant, `variants.0.issues`,
  `exports.*.path`, `--field '*'`), and twice the planner sent `--field
  'nothing'` on purpose, to get the error's list of keys.
- **Fix, proposed.** One skill line: an unknown path's error lists the
  keys at that level, so one deliberate miss reads a response's shape. No
  new option.
- **Seen with it.** After each `field_unknown` the planner called the
  command again, though the error said «The call itself ran (ok) … Written
  to `<path>`» (slice 9d's entry 39, built at 0.40.0): 7 repeats in the run,
  each `revision_unchanged`, so none wrote a version (D-44). The repeats
  cost turns, not documents; the message did not stop them.

#### The final plan states two end times again

For task 13 (owner, 2026-12-07: not a duplicate; joins the buffer).

- **What happens.** Entry 18 of slice 9d (the day's three end times and
  two margins confuse the rider) was fixed in batch A: one sentence for
  the day's end. In route 2's re-recording it held until the last message
  («the day ends 16:08 with the 20 min buffer»); the final plan's read
  «riding is done by 16:07 and the day ends 16:22, both including the 20
  min buffer», two end times, the buffer in both, the Żabka stop after the
  ride between them. The smoke run of the same day (route 1) stated it in
  one sentence throughout.
- **Where.** The skill's step 10, where the saved plan is presented, which
  batch A's wording at §4.1 did not reach; the Żabka stop is step 7's
  case (D-39: a visit with no riding after it is `off_ride_time_h`, and
  the day ends at `day_end_time`).
- **Fix, proposed.** The plan's message states the day's end as §4.1
  does, in one sentence at `day_end_time`, its buffer named once, a visit
  after the ride named as such.

### From slice 9b (2026-12-07)

Placed here by the owner at slice 9b's close (2026-12-07: «ok 9c»). The
evidence for tasks 13–16 is the driven run `20261207T162340Z-single-day`
(0.49.0, route 1, the owner driving).

#### The planner reads every response whole

For task 12.

- **What happens.** Every smoke run before slice 9b's batch F piped most
  `gpx-to-trip` commands, many through an inline Python filter (12-03: 63
  commands, 58 piped, 29 filtered). Both runs on F, 12-07, piped none (77
  and 74 commands), and the second had Claude Code 2.1.334, the version
  the earlier runs filtered under, so the harness is not the cause. Peak
  context grew 195k → 245k and 275k, most of it whole responses. Evidence
  in slice 9b's open item 6 (docs/plan/history.md, `d904df6`).
- **What the filters kept**, all earlier runs: a save's `status` and
  `issues` (`code`, `severity`, `message`); `schema` for one field
  (`properties`, `description`, `required`, `enum`); `query-places` as a
  few fields a place (`name`, `tags`, `osm_type`/`osm_id`, `at_km`,
  `offset_m`, `detour_min`, `category`); `query-ranking` (`name`, `rank`,
  `at_km`, `ref`, `first_line`, `worker`); `resolve-stops` (`outcome`,
  `candidates`, `resolution`).
- **Fix, proposed** (9b's option (b)): responses that lead with what the
  filters kept, each a change to a command's response
  (docs/development/tools.md); or first, why F's planner stopped (its
  skill and procedure diff 7e6a49e..748b51a holds no line on piping).

#### What is at a rider's stop

For task 14.

- **What happens.** The rider named a stop at Przełęcz Wilcza for a rest.
  `resolve-stops` matched the pass by name (`natural=saddle`,
  node/7298057791, 31 m off the track, km 10.5). The same pass holds an
  unnamed `tourism=picnic_site` (43 m) and `amenity=shelter` (47 m), in
  `places-002`'s `rest` category. The stop's `readings` were null: nothing
  says what a rider's stop offers. The planner searched by name
  (`query-places --name "Wilcza"`) and offered the bench at the "Wilcza" bus
  stop, km 8.8; the rider corrected it («there should be picnic spot at
  wilcza przelecz»), and only then did a search by position (`--at-km 10.5
  --within-km 0.5`) find both.
- **Cost.** One question round, and a wrong suggestion put to the rider.
- **Options.** (a) A reading on a rider's rest stop resolved to a natural
  place (a saddle, a peak, a lake): the rest facilities within a short reach
  (a roof, a picnic site, a bench), as a meal stop whose window holds no food
  gets `food_before`, `food_after` and `shops_in_window`; one reading kind,
  no rule. (b) The procedure tells the planner to search by position around
  a named stop; nothing checks it. Recommended (a).

#### Minutes asked before places are proposed

For task 15. To analyse (owner, 2026-12-07); a rider-visible change of D-68.

- **What happens.** SKILL.md §4 and D-68: for a day whose `spare_time` is
  `ask`, ask *whether* to fill the room and with how many minutes, «never
  where»; where is §5c's proposal after research. The run held 7 exchanges
  about time figures before and around the first proposal: how much of the
  117 min of room to give to stops, asked before any proposal; whether the 60
  min are on top of the rider's two stops; breaks 20 min against the model's
  41 (effort floor); three readings of «wilcza and przelecz»; breaks 40
  against 41, «effectively there»; lunch 30 against the model's 33, «just for
  your information»; options a/b/c (shorten the walk, drop a stop, cut the
  buffer) where the blocker was the planner's own buffer. Asked «how much
  more I should allocate?», the planner answered «60 min still looks
  sensible» and named no place; the proposal came after research, 13 min
  after the first question.
- **The owner**: «first question was reasonable to make me aware of total
  budget, but then few other ones before first plan proposition felt like
  too much, I can ignore them it's not a major issue»; «without your plan
  propositions there is little to choose from».
- **Options.** (a) D-68 as it is. (b) The fill proposal with the question:
  the ranked places the prefetch reached, priced by `fit-stops` at the
  rider's or a default minutes, so the rider picks stops rather than a
  figure; the first question about the total stays. (c) With either, a floor
  comparison (effort, food) said only past a threshold, never "for your
  information". Recommended (b) with (c).

#### The buffer stacks on the rider's own margin

For task 13. The owner: «not first times it happen»; «ok lets try 9c».
§ *A buffer per day, flat whatever the day's length* below holds the open
shape and comes with it.

- **What happens.** The rider wrote «finish ~16:00 in Świdnica to catch
  train 17:00, with 20min buffer», then «reach end of route at latest at
  16:00, then spend some time round town and limit is 16:40, that will leave
  me 20min to get to train». The planner typed 16:40 as `max_finish_time`;
  «the route by 16:00» has no typed field and went to `stop_preferences`,
  checked by hand at each proposal. It passed `--buffer-minutes 45` on every
  `propose-stages`: 45 is `DEFAULT_BUFFER_H`, and validation.md and SKILL.md
  §4 quote «its 45 min buffer included» as the sentence to say. The 45 min
  stood on top of the rider's own 40 min between 16:00 and 16:40. It
  surfaced when request v6 ran 4 min over 16:40: the planner offered to
  shorten the walk, drop a stop, or cut its buffer to 40; the rider: «why do
  you need to cut anything from stops? there is a lot of time unitl
  16:40...», then «your 45min buffer can be just 25min and we are good».
- **Earlier**: slice 7e's runs 1 and 2 (future/v2.md, raised 2026-11-14); 7f's
  «keep 20min buffer» (D-74); 9d's batch A (one sentence for the day's end);
  § *The final plan states two end times again* above.
- **Options**, recommended together: (a) a typed limit for the end of the
  riding, apart from the day's end, checked by code; (b) the planner's
  buffer does not stack on a margin the rider keeps before a fixed point,
  and the first proposal states it with its figure as the rider's to
  change; (c) the procedure's example sentence carries no figure the planner
  copies.

#### A buffer per day, flat whatever the day's length

For task 13. Moved from docs/plan/future/v2.md (owner, 2026-12-07), with
§ *The buffer stacks on the rider's own margin*, from slice 9b's driven run.

[NOTE: review and update]
Raised 2026-11-14 (owner), from runs 1 and 2 of slice 7e. When the room before
a deadline is put to the rider, and when the buffer is named in the report, is
D-68's spare-time rule, which carries that evidence. What is left is the
buffer's shape, and where the buffer is stated.

`DEFAULT_BUFFER_H = 0.75` (src/gpx_to_trip/pacing.py:30) is a flat figure per
day, set by the agent with `propose-stages --buffer-minutes` where the rider
states none (D-57, D-74); run 1 used
1.0 h. A 2-hour day and an 8-hour day get the same contingency.

- [ ] Whether a flat buffer per day is the right shape. The figure itself was
      not exercised on slice 8's second route (the agent set 0.5 h; slice 9's
      verdict table, docs/plan/history.md); the shape is decided here. Slice 7f's rule uses the buffer as its threshold, so a change of
      shape changes when the rider is asked.
- [ ] Whether the buffer is stated only where it changes something. D-68 states
      it once per day, because `finish_time` and `day_end_time` include it and
      an unstated buffer is an hour the reader cannot see. Leaving it out on a
      day where it changes nothing needs an end time without the buffer from
      code (moved from slice 7f, 2026-11-16).
- [x] Where a buffer the rider states lives: `limits.buffer_minutes`, the
      flag refused where it is set (D-74, 0.39.0). Raised 2026-11-15 from slice 7f's
      closing run: the rider said "keep 20min buffer", and D-54 makes the
      buffer the planner's setting (then `--buffer-h`), not a request field, so the
      rider's figure survives only as the stage selection's reason and a note.
      Pacing's `sources` reads `buffer_h: flag`, so a reader of the run cannot
      tell it from a figure the agent chose. Two shapes: a rider fact,
      `rider.buffer_h`, read by `propose-stages` with the flag as an override
      (amends D-54); or the flag kept and its origin recorded — `sources`
      gaining `rider` beside `request`, `flag` and `default`, the quote in the
      selection. The second is smaller; the first lets `save-request` account
      for it under D-42.

#### A repeated query is refused, and discovery loses the category

For task 16.

- **What happens** (2026-12-07, after the run, live). `find-places-along-route
  --no-cache` over route 1 twice, a minute apart: the second call's
  `attraction`, `rest` and `natural` came back in 0.5 s as an HTML page (the
  endpoint's duplicate-query refusal, testing's bench note), recorded as
  `failed` with no retry, D-11 not retrying a body that is not JSON. Three
  of six categories lost; `food`, `supplies` and `settlement` answered.
- **When it bites.** A planning run does not repeat a query, but a second
  run over the same track within minutes with the cache off or missed does.
- **Options.** (a) Recognise the page and retry after a wait; (b) leave it
  to the cache (D-20); (c) nothing. Not decided.

#### Leftovers of slice 9b's review of the worker documents

- **The override path** (9b's batch F; task 11): the contract's sentence
  letting a worker's own record replace the register's went; the code that
  does it (`worker_review._carried_sources`) was not checked against the
  replays.
- Two of the owner's 2026-12-03 notes on the skill, rows of the table below.

### The owner's review notes on the skill and the specification (2026-12-03)

For tasks 6 and 1. Inline notes, kept as commit `ab53f74` (tag
`notes-2026-12-03`, branch `docs-review`; `git show notes-2026-12-03:<path>`
reads each in the text it was written against). Those that bear on the worker
contract or the brief are slice 9b's § *From the owner's review of the worker
documents* (docs/plan/history.md). An entry is deleted when resolved; the tag
stays. The structural rows (the skill split, the repeated "quoted verbatim"
rules abstracted, the state machine) went to V2 (owner, 2026-12-07;
docs/plan/future/v2.md § *The planning workflow's structure*).

| Anchor | Owner's words | Kind |
| --- | --- | --- |
| SKILL.md § Commands; § 0 | "why commands are top header for procedure?"; "common commands like append notes could be here"; "skill implements procedure but doesn't have to 100% mirror structure imho" | text fix |
| SKILL.md § 0, "Another run's `plans/`… are not inputs" | "more like rule not a note" | text fix |
| SKILL.md § 1, quote rules; § 3.1 "Never estimate a position"; § 4.1 "resolve-stops reads those lines"; § 5a "selected_by: rider"; "An unnamed place is not a research candidate"; § 4.1 "how much here is just rewritten spec?" | "are those more general rules or only dedicated to request? do they have to be so specific?"; "sounds like spec to me"; "another spec?"; "how much here is just rewritten spec?" | text fix: what belongs in the spec, not the skill |
| SKILL.md § 1 (`extra_categories`) | "should all potential categories be mentioned here?" (the pass now names what it set aside in its response) | text fix |
| SKILL.md § 3, "An empty answer deserves one check" | "are technical details relevant here? is service message not clear enough?" | text fix |
| SKILL.md § 3.1 | "rewrite to cleaner decision criteria: when planner vs when rider" (unresolved line) | text fix |
| SKILL.md § 4 (buffer; choose) | "why is it here?"; "what is criteria for choice? why intermediate manual draft is required?" | text fix, and a question on `selection-draft.json` |
| SKILL.md § 4.1 | "it doesn't always close as one exchange, so this can be misleading" | text fix |
| SKILL.md § 5 (opening); `--budget test` | "no need to set expectations about research depth here or quote research worker"; "imho dead feature, never used" | text fix; the feature dropped (task 17, D-36) |
| SKILL.md § 5b | "why in same message is important/relevant?"; "this is missed opportunity to make better use of time, need better specification to increase usage. In multi day overlap per day will also naturally fill that space" | text fix; a planner finding |
| SKILL.md § 5 (after research) | "review question scope?" | to be clarified |
| SKILL.md § 6 | "not sure if I understand this logic" (`minutes_origin`); "does it suggest another merge?"; "what 'read' means in this case?"; "always 3 adjustments?"; "not really true, maybe it's source of planning struggles, something to review" (*where a day's time is spent is yours; how much is the rider's*, D-60) | text fix; D-60 to review |
| SKILL.md § 7 | "run as separate arg and in path, why?"; "*judgement*json is not versioned?" | to be clarified |
| SKILL.md § 8 | "so why mentioning `--boundaries-km`?" | text fix |
| SKILL.md § 10, the closed-run list | "mechanical tasks that can be done in code, but is this even checked after closing?" | to be clarified; code leaves for its slice |

### The budget warnings

For task 10. `uv run pytest tests/repo/test_doc_budget.py`, 2026-12-07, 22
warnings:

| Kind | Over budget |
|---|---|
| Documents | docs/specification/research.md 1112 lines (budget 924); .claude/skills/plan-trip/SKILL.md 920 (867); testing § 4 304 (203); testing § 5 193 (190); testing § 7 215 (190); docs/development/tools.md 1318 (1211) |
| `D-` entries (budget 70 lines) | D-84 83; D-29 72; D-36 90; D-77 80; D-78 128; D-79 97; D-80 175; D-14 83; D-40 98; D-55 102. Cleared 2026-12-07: each split into lettered entries at its paragraphs, unchanged (D-80a–c, D-78a–b, D-14a, D-36a, D-40a, D-55a, D-77a, D-79a, D-84a), D-29 trimmed by one sentence of history |
| Modules (budget 900 lines) | models/request.py 917; models/research.py 979; models/stops.py 944; report.py 940; request.py 1084; resolve.py 1147 |

## For slice 10b to sync

Recorded here, the owner moving each when asked.

- **10b's items 2–5 against task 5.** 10b item 2's static architecture check
  and task 5's layer tests in `tests/repo/test_architecture.py` check the
  same rule: one of them, decided when 10b starts, with task 5's tests built.
  Item 3's direct imports are task 5's convention, and the 35 test and script
  imports of `gpx_to_trip.models` its decision (rewritten). Item 4 moves value
  types (`pacing`, `result`, `places`) into `models/`, where task 5 moves
  `places`' types to `types/` and its constants to `constants/`: 10b's item 4
  reads task 5's result. Item 5's utilities out of `models/` meet task 5's
  stage 2.

## What it deliberately leaves out

- New tools, checks or planning rules beyond tasks 12–17: a finding that
  needs code goes to the slice that builds it.
- Re-deciding V1's scope. 9c follows PLAN.md § V1 scope and records where an
  item no longer fits it; changing it is the owner's.

## Done when

- **Tasks 1–11, the consolidation's form** (PLAN.md § Planning the next
  slice): the load re-measured against 8c's closing figures, each growth
  named with its reason; the suite and the offline replays pass as before.
- **Tasks 12–17**: each its outcome in the closing run, or the reason it
  did not show.

## Not decided

- **Its position**, decided (owner, 2026-11-27): after 9e, 9d and 9b, before
  10 (PLAN.md § Slice order).
- The pilot's tool (task 9); the first delivery of task 5; option (a) or (b)
  of the `*` error and the piping question (task 12); task 16's option.
