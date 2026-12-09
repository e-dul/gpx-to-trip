# Slice 9c — the third consolidation, and the findings placed in it

**Status: batches A, B and C done; the closing run left** (2026-12-09).
Scope triaged 2026-12-07 (§ *Scope, triaged*). Batch A: tasks 1–5, 8, 9 (a),
11 and 17 (0.51.0), task 10's measurement, the first replay. Batch C: every
answer applied where it says. Batch B: tasks 6, 7, 9 (b), 10's trims and 19
(0.52.0), the second replay with task 10's re-count, then 12 (0.53.0), 13
(0.54.0), 14 (0.55.0), 15 (0.56.0) and 18 (0.57.0, its sanity trial passed).
Left: the closing run at the slice's close, which shows tasks 12–15's
outcomes, gives task 18's data and task 10's transcript figures, and decides
task 12's `--verbose`; its review with task 9 (b)'s skill; the close-out.
**Budget warnings**: two stay until the next consolidation (owner,
2026-12-09): D-68 (78 of 75 lines, grown by task 15) and this file (cleared
when it is emptied at close). It is the consolidation slice the cadence in
PLAN.md § Planning the next slice calls for after slice 8c; its place in the
sequence is PLAN.md § Slice order's. Unlike 8c it also holds findings that
change behaviour, which the owner placed here (tasks 12–18).

**The closing run** (`20261209T160114Z-single-day`, 0.57.0, route 1,
driven; reviewed 2026-12-09, findings placed in slices 10, 11, 11a and
future/v2.md):

- **Met**:
  - Task 12: the short view, the `*` error, `duration_min`, and the first
    reply after the answers (15 s against 145 s). `--verbose` is not
    added (D-02e).
  - Task 14 (D-65).
  - Task 15 (b) and (c) (D-14a; D-68 kept at its line budget).
  - Task 18: no record under a brief's id, so the case never came up.
- **Partial**:
  - Task 12's rows: nested `*` lists are still parallel, and are now in
    11a.
  - Task 13: the planner left the flag off and quoted no figure (D-60).
    The rider's own margin was counted twice, now in slice 10. The
    default's statement was not shown, because the rider stated a buffer.
- Task 10's transcript figures are in § *The load in 9c*.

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

In this order: tasks 1–11 change no behaviour, shown by two replays (§ Batches);
tasks 12–17 change behaviour and end in a run.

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
2. **The triage method written down once.** Done 2026-12-07:
   docs/documentation.md § How a document stays current, the paragraph *A
   register is triaged by marks, and the agent checks before it moves*: the
   marks, what the agent checks for each, a move checked at both ends with its
   citations rewritten (history.md excepted), and an outgrown entry split into
   lettered ids. Slice 10b's triage cites it.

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
   no behaviour and no wire shape; each of its commits bumps the patch version
   (owner, 2026-12-08). Its rules are a `D-` entry first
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
       `from ..types.places import Place`. 580 `src` lines are
       relative imports (grep, 2026-12-08). A path then names its layer and stays
       valid when a module moves, so no move recounts dots. Ruff's
       `TID252` (`ban-relative-imports = "all"`) is the lint; the
       architecture test asserts it too. Whether `pyproject.toml`
       enables the rule family, and whether its fix covers
       `from . import x`, is checked first.
     - **A name is imported from the module that defines it**, never
       through a re-exporting `__init__`. Today `src` has 116 direct
       `from .models.<topic> import` sites and 2 through the `models`
       facade; tests have 92 through it and scripts 5
       (grep, 2026-12-08).
     - **`__init__.py` of `constants/`, `utils/` and `types/` is empty.**
       The exceptions are `cli` re-exporting `main` and `models` keeping
       `MODELS`, the schema registry.
     - **No aliased import** of a package name (`import x as y`,
       `from m import n as o`): one name, one path, one module object.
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
     "geo stands alone" test carries over), and the test and script
     imports of the `models` facade are rewritten to direct paths. The docstring of
     `models/__init__.py` ("an import site names `models` and not the
     topic") is already false in `src` and is corrected.
   - **Stages**, each green on `uv run pytest` and `uv run ruff check .`
     before the next, each a change of its own, moves kept apart from
     edits so `git blame -M` follows them:

     | # | Stage | Size (grep, 2026-12-03) | Risk |
     |---|---|---|---|
     | 0 | Relative imports to absolute, nothing else | about 580 lines in most of the 80 modules; wrapping adds some | low: type checker and suite |
     | 1 | The layer tests in `tests/repo/test_architecture.py`: a layer map (a module's layer is its first path segment), the import rules above, a test that every module has a layer, and a shared-definition test (a dataclass or constant two or more modules import is in `types` or `constants`, or on the allowlist). The `D-` entry. The known violations start on an allowlist the later stages empty | tests and one spec entry | low |
     | 2 | `models` decoupled: the `places` vocabulary to `constants/places.py`, `clock.zone` to `utils/clock.py`, `text` to `utils/text.py`, `geo` to `utils/geo.py` | about 25 source files (`text` 9 importers, `clock` 14, `geo` 11), about 4 test files | low |
     | 3 | Every core module's constants: `places.py` split, the public constants to `constants/`, the module-only ones private, the utilities (§ *Task 5's design pass*, the map under (b), owner 2026-12-08) | about 86 constants moved, 73 renamed | medium: a value built from another constant moves with it |
     | 4 | The pure-data dataclasses to `types/`, 55 by the same map, `result` first | the widest edit | medium on volume, low on risk |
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
     `types`. Slice 10b § *From slice 9c*.
   - **Effects.** Runtime behaviour is unchanged: the risk is an import
     cycle, which `test_no_import_cycle` catches, and pydantic schemas
     are unaffected as no `models` class moves. History of a moved file
     follows with `git log --follow` per file only. Citations such as
     `src/gpx_to_trip/day_load.py:42` in documents go stale for a moved
     module and are fixed in stage 5. Stages 3 and 4 are done while no
     other slice is editing `places` or `result`.
   - **Done when.** Every module has a layer and the layer tests pass
     with an empty allowlist apart from the entries of § *The map under
     (b)*, *The allowlist that stays*, each with its reason; no relative import
     is left in `src`; no re-exporting `__init__` is imported from inside
     `src`; `uv run pytest` and `uv run ruff check .` pass; no scenario's
     document differs from the base commit's
     (docs/development/testing/index.md § 6, *Two versions*).
   - **Decided (owner, 2026-12-08):** stages 0–5 in order, by § *Task 5's
     design pass*, rule (b): a core module holds logic, in small files.
6. **The skill and the procedure index, by the owner's notes.** No rule
   changes, so a run does nothing differently; the replay before task 12
   shows it.
   - The text fixes of § *The owner's review notes*: what is the
     specification's and restated in the skill goes, a rule stated as a note
     becomes a rule, commands stop heading the procedure.
   - The rows *to be clarified*, answered by the owner (§ Batch C): § 5
     after research dropped, § 7 no change, § 10's closed-run list out of
     the skill, § 4's `selection-draft.json` kept and explained in one line.
   - The procedure index's precedence paragraph (lines 3–6) moves to
     docs/documentation.md, which already states the precedence; this
     changes no run (§ *What a planning run reads at its start*).
   - SKILL.md is the budget test's largest planning document over budget
     (920 lines against 867, 51.5 KB on 2026-12-07; at 9e's measure
     SKILL.md was 11.3k tokens of the first call, about 45 KB). Cutting the
     restated specification is its trim.
   - **Built 2026-12-09, `1ac4994`.** SKILL.md 918 → 864 lines, 51.4 →
     48.5 KB, off the budget warnings. `## Commands` became `## Every call`
     (the run-only rule from § 0 as a rule, `append-note` once with its
     phases) and `## The steps`; each step's note block a line naming its
     phase. Cut where a `D-` entry or the procedure holds it: § 1's quote
     rules to the field mapping, the set-aside kinds to the pass's
     `left_out`, § 3's empty-answer narrative, § 3.1's "never estimate",
     § 4.1's research bullet and the reasons beside `locked_decisions` and
     `selected_by: rider`, § 5's opening. Rewritten: § 3.1's unresolved line
     as who settles when; § 4's choice citing D-59 for why the draft is a run
     document; § 4.1's "one exchange" as one message, follow-ups before
     research; § 5b's same message as running at once; § 6's
     `minutes_origin` values, "merge first" removed (`research_not_merged`
     refuses it), the readings as what to act on (a `move`), "three kinds of
     adjustment"; § 9's `--boundaries-km` warning as what `export-days`
     reads. Done when: the tool-written inventory (events, places, stages,
     input, exports) out, `close-run`'s refusal named. The precedence
     sentence in docs/documentation.md § layers. Left to task 13: § 4's
     buffer line and § 6's D-60 line. Checks: `uv run pytest` 2148 passed,
     ruff clean; the replay before task 12 is the behaviour check.
     Tool candidate: the empty-category `/status` check done by
     `find-places-along-route`, moved to slice 11a (owner, 2026-12-09).
7. **Command discovery: `--help` against docs/development/tools.md** (owner's
   note, 2026-12-05: «improve/simplify commands discovery and common/basic
   information access, consider `uv run gpx-to-trip --help` covering part of
   development/tools.md»). Today `uv run gpx-to-trip --help` lists the 30
   commands with one line each, and tools.md (1318 lines, over its budget of
   1211) holds § The response and each command's section. The task decides
   what `--help`, top level and per command, carries so a development
   session reads it in place of part of tools.md: the commands, their flags
   and one line each from the parser, tools.md keeping the response contract
   and each command's design. Decided (owner, 2026-12-08): the CLI is the
   reference, with `--help --verbose` for the detail (§ Batch C). The planner's side, a
   response's shape read at one deliberate miss, is task 12's.
   - **Built 2026-12-09, uncommitted.** Each command's *Reads*, *Writes*
     and *Decisions* moved from tools.md into its `add_command` call
     (`cli.parsing.Manual`, required keywords, the three local-facts
     paragraphs as `detail`). `--help --verbose` appends them and `--field`'s
     full rules; `--verbose` is listed beside `-h` in every options list
     (owner, 2026-12-09: as `--help` is), and `--field`'s help is one line.
     `--verbose` without `--help` is refused (`invalid_arguments`). The top
     level lists the commands under eleven planning steps
     (`cli.app.COMMAND_GROUPS`; the CLI refuses to start with a command
     outside it), then the envelope, `--run`, `--field` and the network
     commands once. tools.md 1308 → 316 lines: how to read the help, § The
     response, § How a command is built; `scripts/repo/tools_manual.py` and
     `tests/repo/test_tools_manual.py` deleted, `tests/cli/test_cli_help.py`
     in their place. Pointers updated: AGENTS.md, QuickStart.md,
     docs/documentation.md test 6, development/index.md, architecture.md.
     No version bump: no command or artifact changed. Checks: `uv run
     pytest` 2179 passed, ruff clean. Left: tools.md's budget baseline
     (1061) is the owner's to lower.
8. **The README's data sources** (owner's note, 2026-12-05: «OSM is mentioned
   in readme as data source, add wiki and geosearch»). README.md:95 names
   OpenStreetMap through the Overpass API as the place data; Wikipedia and
   Wikidata appear only in the privacy list (README.md:100, the prefetch),
   and the geosearch for linkless sights (slice 9b) not at all. A text fix:
   each source the package queries, what it gives, and its licence or
   attribution where it has one.
9. **Self-improvement made part of the setup** (owner's note, 2026-12-05:
   «Self tooling and improving pipeline - make pipeline build tools it uses
   along a way and improve - human input should be limited to setup and
   potential experiment/test ideas (self review + post planning?)»; split
   2026-12-07: a pilot here, the main part V2, docs/plan/future/v2.md § *The
   planning workflow's structure*. Scoped by the owner, 2026-12-08: «we
   already do self improvement partially. Each run evaluation/analysis has
   this point "Tool Gaps" I want to make that part of setup without me
   always calling it out + also for development»). Two parts, both asked for
   without the owner calling them out:
   - **(a) Self-review asks what could become a tool.** One item in
     .claude/skills/dev/self-review.md, and a *Tool candidates* line in the
     report it asks for. The item covers what the task did by hand that a
     development or test tool could do: a scratch script, a search or count
     repeated, a sequence of commands run more than once, a check made by
     eye. Each candidate is named with how often it was needed and what it
     would replace. It is proposed, not built, unless the task covers it, and it goes to
     the slice that would build it, like any finding. Example from this
     slice's design (2026-12-08): the AST walk over the package (the readers
     of each definition, the dataclass classification, the field check),
     written four times in the scratchpad for task 5. Candidate:
     `scripts/repo/definitions.py`, which stage 1's test and the next
     consolidation could share.
   - **(b) A run review skill**, `.claude/skills/review-run/`, kept simple
     to start (owner, 2026-12-08). It is for development only: started by
     the owner, or by a slice's closing-run step, and never by `/plan-trip`.
     It writes down the template the owner has used for each run so far:
     > summarize run id and observed issues, check coverage vs slice-*
     > my feedback:
     > -
     > Also check transcripts stats, errors during execution and potential missing tools.

     Its sections, in that order:
     - *The run*: its id, route, package version, and outcome;
     - *Observed issues*, each checked against the slice files
       (`docs/plan/slice-*.md`) and the registers: already held (where), or
       new;
     - *The owner's feedback*: left empty for the owner to fill, and read
       before the review is closed;
     - *Transcript stats*: `transcript_stats.py` and `run_stats.py`, as
       figures;
     - *Errors during execution*: refused and failed calls, with their
       retries;
     - *Missing tools*: where the planner worked around a missing command,
       and what the owner or the agent did by hand that a script could do.
     Each new finding is marked for the owner's triage, with the slice
     proposed for it. The skill reads docs/trip-planning/run-layout.md and
     the scripts' own help, and holds no rule of the procedure. The slices'
     closing-run step (PLAN.md § Planning the next slice) cites it. More
     sections (cost against the last run, the plan against the request)
     come only when a review shows they are needed.
   - **Done when**: (a) is in self-review.md, and this slice's later batch A
     reports carry the line. (b), run on route 1's
     `20261207T162340Z-single-day`, holds at least what slice 9b's review of
     that run found by hand (§ *From slice 9b*), its errors and missing
     tools included. It names what the hand review missed, or says it missed
     nothing.
   - **(b) built 2026-12-09, uncommitted.** .claude/skills/review-run/SKILL.md,
     the template's sections in order; PLAN.md § Planning the next slice cites it.
     *Decided while building*: the review is a file,
     `docs/plan/review-<run-id>.md`, deleted once its findings have homes
     (docs/documentation.md § A finding lives in one place); the skill reads
     the last report too, since the doubled «Świdnica» is only there.
     `transcript_stats.py` gained a *Failed calls* table (the error codes of
     a command's envelope, or the harness's error, and whether its class was
     called again), tested: no script listed the failed calls, and the hand
     review's two `--field` misses and its denied write are only in the
     transcript. Run on `20261207T162340Z-single-day`, the review deleted
     uncommitted once its findings had homes (owner, 2026-12-09: the two new
     ones in tasks 12 and 15, a tool candidate in slice 11a). It held every issue
     and error the hand review found, and two it missed (the rider's answer
     arriving three times before a 145 s first reply; the planner reading
     D-14 from the specification). *Coverage of the slice* added as § 3
     (owner, 2026-12-09): the hand review's table of what each of the
     slice's tasks did in the run, the template's «check coverage vs
     slice-*», which the six sections lacked. Checks: `uv run pytest`
     passed, ruff clean.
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
   - **Trims built 2026-12-09, uncommitted.** No budget warning left.
     docs/specification/research.md 1157 → 974 (its budget), by content: the
     "split on/from" history lines, slice citations, rules stated as their
     history (D-36's second budget, D-76's old bar as rejected lines), D-80's
     network module (architecture.md's), the record and field inventories
     (D-79's brief, D-80b–c's records, D-96's repair codes, D-78b's
     `query-ranking` fields), what §4.1 shows (procedure §4.1 lists it), the
     issue codes beside prose that states the check, and wording. One
     paragraph deleted as superseded: D-17's "a brief states what it does not
     contain", written when the planner wrote briefs; D-79's derived brief
     and D-70's undelegated topic replaced it. testing/assertions.md 304 →
     192: the run benchmark's 104-row field table moved to
     `run_benchmark.py`'s `FIELDS` (`--fields` prints it; the test that every
     tracked field is defined reads it), as task 7 moved tools.md to `--help`;
     two report-window rows were there twice. The script is 851 lines, no
     budget covering scripts.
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
    Done 2026-12-08: **some**, 2 of 59 submissions (§ *Task 11 as it
    stands*); the contract's sentence comes back as task 18.

**Before task 12:** `uv run pytest` and the offline replays pass as before
(docs/development/testing/index.md § 6), the consolidation's *Done when*.

- First replay, 2026-12-08, `ecee586`..`84eb1ba`: `uv run pytest` 2149 passed
  (5 deselected, 8 xfailed), `uv run ruff check .` clean, no scenario differs
  (12 of 12).
- Second replay, 2026-12-09, `e64364b`..`2daee16` and the working tree
  (task 10's trims, uncommitted): `uv run pytest` 2180 passed (5 deselected,
  8 xfailed), `uv run ruff check .` clean, no scenario differs (12 of 12).

12. **What a response carries.** One minor version for the response shapes it
    changes. Joined from § *What a response repeats*, § *`--field` over list
    items of different keys*, § *Finding a response's shape costs a failed
    call*, § *The planner reads every response whole* and § *One name for a
    stop's minutes*:
    - **a short response by default** (owner, 2026-12-08, option 2 of
      «leads with»): every command's default `data` is what the planners'
      filters kept (a save: status, issues, path, version and what the next
      step needs, as a brief's worker and path; `query-places`: name,
      category, `at_km`, `offset_m`, `detour_min`, `tags`, the OSM
      reference (`tags` kept: the planner read them in 9 of its 11
      `query-places` calls with `--field`, to tell what a place is);
      `validate-plan`: the checks that warn or fail, and the count that
      pass;
      `query-ranking`: ref, name, rank, `at_km`, `first_line`;
      `resolve-stops`: outcome, candidates, resolution), and it stops
      repeating what a path and version would do (`places_read.parameters`,
      absolute paths, `propose-stages`' `pacing` but the applied buffer and
      its source, which task 13 reads). The short response lists the paths
      it left out (key names, no values), so knowing what is there costs a
      line, and `--field` resolves against the full data. Measured on route
      1's responses (2026-12-08): `query-ranking` 11.8 → about 4.0 KB,
      `query-places` 4.3 → 3.2, `save-research-plan` 6.2 → 4.1. **Wildcard
      fields come back as rows** (owner, 2026-12-08): several `--field`
      paths under one `*` list are zipped into one list of objects,
      `{"places":[{"name":…,"at_km":…,"tags":…}, …]}`, in place of one
      parallel list per path that the planner pairs up by index (route 1's
      run: 20 wildcard calls, one with six paths of the same places). D-02e
      (the projection), `--field`'s help (`cli/support.py`) and tools.md
      § *Reading one figure* amended with it; the short responses amend
      D-02b–D-02d where they say what a response carries.
      **`--verbose`**,
      a common flag returning the full response: not built; decided at the
      closing run (owner, 2026-12-08), § Batch C's task 12 line;
    - a `*` step's error names the item and how many hold the key, option
      (a), decided (owner, 2026-12-08); option (b), every key on every item,
      dropped, since it makes responses larger;
    - one skill line: an unknown path's error lists the keys at that level;
    - one name for a stop's minutes in the stages document, the response and
      the skill: `duration_min`, the stored name, so only the response
      changes and stored runs need nothing (owner, 2026-12-08).

    Decided (owner, 2026-12-08): no investigation of why batch F's planner
    stopped piping first (§ Batch C).
    - **The first reply after the request's answers** (run review of
      `20261207T162340Z-single-day`, issue 5; moved here by the owner,
      2026-12-09). The rider's answer is in the dialogue three times
      (16:26:21, 16:26:31, 16:28:10, the same text); the planner's first
      words after it came 145 s later. Between them: two `schema` calls (one
      `--field 'schema.$defs'`, 15.4 KB, one `field_unknown`), three
      `query-places`, a write the harness denied (fixed in 0.50.0),
      `save-request`. Either the rider re-sent while waiting or the harness
      queued it again; the dialogue cannot tell. For this task: the reads in
      that reply are what the short responses and the `*` error cut; the
      closing run measures the reply again (`transcript_stats.py`' *Replies*
      table), and its review says whether a repeat recurs.
   - **Built 2026-12-09, 0.53.0, uncommitted.** *The short view*
     (`cli/short.py`): with no `--field`, `data` is the command's view and
     `omitted` lists by path what it left out; `--field` reads the whole data.
     Every view cuts a read record (`places_read` …) to its path (owner,
     2026-12-09, after the example: the path kept, not the record dropped)
     and writes run paths relative to the run. A command's own cut is a
     `Shape` in `SHAPES`, per the table agreed 2026-12-09, with what the skill
     reads kept against it: `save-request`'s `track`, `find-places`'
     `endpoint`, `inspect-route`'s profile but its bins, and at §4.1
     `summary_tier`, `name_only`, `alternative`, `standing`,
     `represented_by`. Route 1's responses 319 → 194 KB (39% less):
     `resolve-stops` 62.6 → 23.0, `save-request` 24.4 → 10.2, `rank-candidates`
     40.3 → 29.4, `propose-stages` 72.0 → 60.8 (its variants whole).
     Tests and the harnesses read the whole data through `main(argv,
     full=True)`, no command-line flag; `replay_scenario.py` passes it only
     to a package that takes it, so `replay_versions.py` still replays an
     older one. *`--field`*: several paths under one `*` come back as rows; a
     `*` error names the first item lacking the path and how many hold it.
     *One name*: `propose-stages`' stop rows and `query-break` say
     `duration_min`. The skill: the short view, rows, one deliberate miss,
     no repeat after `field_unknown`. D-02b and D-02e amended (the narrower
     default D-02e had rejected is now its rule, with the measurement),
     tools.md § *The short view*. Suite 2190 passed; no scenario's document
     differs from `2daee16`. Left for the closing run: the share of
     responses read whole and their bytes, and whether the planner fetched
     omitted paths one by one (`--verbose`'s decision).
13. **The buffer: the planner's figure stated, never stacked, never copied;
    the day's end said once** (§ *The buffer stacks on the rider's own
    margin*, § *The final plan states two end times again*, § *A buffer per
    day, flat whatever the day's length*; shape decided by the owner,
    2026-12-08).
    - **The case.** Route 1, 2026-12-07: «reach end of route at latest at
      16:00, then spend some time round town and limit is 16:40». The request
      held `max_finish_time: 16:40` and the town walk as the day's last stop.
      The planner passed `--buffer-minutes 45` on all 13 `propose-stages`
      calls, pacing recording `buffer_h: flag`; at v6 the walk ended 15:58,
      +45 = 16:43, and the planner offered to cut a stop. The rider set 25.
    - **Why.** The planner is never shown the default: SKILL.md § 4 says
      «else yours, judged from the profile…», `--help` says «the project's
      default applies» with no figure, and the one 45 it reads is the example
      sentence (SKILL.md § 4, validation.md: «ends 16:36, its 45 min buffer
      included»). The copied figure reads in the run as a choice.
    - **No new limit** ((a) dropped, owner, 2026-12-08). `max_finish_time`,
      the rider's stops and `limits.buffer_minutes` hold the case: the last
      stop's arrival is the end of the route, and a rider who gives only
      «route by 16:00» has a 16:00 finish.
    - **(b) The planner's figure is stated, and does not stack.** Where the
      rider gives no buffer, the first proposal states the planner's figure
      and why, as the rider's to change; their answer is
      `limits.buffer_minutes`. One rule on every day (owner, 2026-12-08: «ok,
      lets try»): where the day ends in a stop the rider can shorten before
      a fixed point (time in town before a train), the figure stated is 0,
      and the planner says the stop is the margin. In route 1's run the town
      walk would have been the margin, and no 16:43.
    - **(c) No figure to copy.** The example sentence in SKILL.md § 4 and
      validation.md loses its 45; the default is read from a tool, not from
      prose.
    - **The default reaches the planner where it already reads** (owner,
      2026-12-08: «good enough»; a separate `query-defaults` command was
      weighed and not taken: a new command, a registry beside the constants
      and one more call a run, for what the response already carries). In
      route 1's run the planner passed `--buffer-minutes 45` on its first
      `propose-stages` call, read `request-record --example` (no
      descriptions) and never opened `propose-stages --help`. So:
      - **the skill routes it to the response**: SKILL.md § 4's buffer line,
        in place of the example, says to propose without `--buffer-minutes`,
        read the buffer applied and its source (`default`) from the
        response's pacing, put that figure to the rider as theirs to change,
        and pass the flag only for a reason of its own, said with it;
      - **the response keeps the applied buffer and its source**, which
        task 12's removal of `propose-stages`' `pacing` leaves in;
      - **backup, generated from the constant**: the flag's default in
        `--help` (argparse's `%(default)s`), and the request schema's
        descriptions of fields that fall back to a code default naming the
        figure from the constant (`buffer_minutes`, the pacing facts), the
        hand-written «None means A-12's ten» replaced. Nothing sends the
        planner to them.
      - Not covered: a rider-fact default (speed, rest rate) is not in front
        of the planner at step 1, `--example` carrying no descriptions. If
        needed, `--example` comes with the defaults of the fields it leaves
        empty; no command.
    - **The day's end said once**: the plan's message at step 10 states it as
      §4.1 does.
    - **D-60's rule reworded** (owner, 2026-12-08, on *where a day's time is
      spent is the agent's; how much a day holds is the rider's*: «not really
      true, maybe it's source of planning struggles»). The run is the
      counter-example: the planner set how much of the day was held back.
      Reworded: the rider's facts set the day's load; the planner fills only
      what the rider left unstated, says so, and offers it as the rider's to
      change. (b) is that rule in the procedure.
    - **Kept as is.** The units: `DEFAULT_BUFFER_H` and pacing's `buffer_h`
      stay in hours for now (owner, 2026-12-08), beside
      `limits.buffer_minutes` and `--buffer-minutes`. The shape: one flat
      figure a trip, until a run shows a short day hurt by it.
    - **Done when**: in the closing run the first proposal states the buffer
      as the rider's to change, no planner buffer stands on a shortenable
      last stop, no document quotes a buffer figure for the planner to
      copy, and the planner omits `--buffer-minutes` unless it states its
      own reason.
   - **Built 2026-12-09, 0.54.0, `ef3c06c`.** *The skill*: SKILL.md § 4's
     buffer line routes to the response (propose without the flag, read
     `pacing`'s buffer and source and the day's `buffer`, state it as the
     rider's to change, 0 before a shortenable last stop, the flag only with
     a reason said); the example sentence there and in validation.md lost
     its 45; step 10 presents each day's end in that one sentence at
     `day_end_time`. *The procedure*: stops.md § 6's agent line says the
     default is read from the proposal and stated as the rider's (D-60).
     *D-60*: the rule reworded, the buffer its case, with route 1's run.
     *Backup*: `--buffer-minutes`' help and the request schema's
     `buffer_minutes`, `avg_speed_kmh`, `rest_minutes_per_hour`,
     `rest_minutes_per_climb_step` and `food_minutes_per_hour` name their
     figure from the constant; A-12's rest and food figures moved from
     `pacing.py`'s private names to `constants/pacing.py` for it. Tests: one
     per description, one for the help. **Decided while building**: the
     help's figure is an f-string from `DEFAULT_BUFFER_H`, not argparse's
     `%(default)s`, since the flag's default is `None` (omitted is the
     default's source); the help's «the planner's margin» became «the
     buffer» (validation.md's one name). Minor bump: what the planner is
     told changed, and a run's `tool_version` is what tells the closing run
     from route 1's. **Check**: `uv run pytest` 2196 passed (5 deselected, 8
     xfailed); `ruff check` and `ruff format --check` clean;
     `replay_versions.py --ref 0907156`: no scenario's document differs.
     Left for the closing run: the four *Done when* outcomes, each a
     planner behaviour no replay shows. Tool candidates: none.
     Missed, fixed 2026-12-09: SKILL.md § 6's D-60 line, which task 6 left
     to this task, still stated the old rule; reworded to D-60's.
14. **What is at a rider's stop** (§ *What is at a rider's stop*).
    Decided (owner, 2026-12-08): (a), a reading of the rest facilities within
    a short reach (100 m) on a rider's rest stop resolved to a natural place,
    described by kind and distance, named or not, never offered as a place
    elsewhere. Built in `propose-stages`' stop readings beside the meal
    backup (`stop_backups`), D-65 amended; checked on a fixture from the
    Przełęcz Wilcza case. One reading for every stop (what serves its purpose at the
    stop, else the nearest before and after, replacing the meal backup and
    D-65's branch for a rider's stop) was weighed and not taken: the less
    risky change first, the merge not critical.
   - **Built 2026-12-09, 0.55.0, `1afb1ff`.** `stop_backups.rest_at_stop`:
     a rider's stop (a `candidate_id`) serving a rest, its place a discovered
     `natural` one, reads every `rest` place within `REST_AT_STOP_M` (100 m,
     constants/stops.py) of that place, nearest first, each as `kind` (the
     matched tag), `name`, `distance_m` and `tags`; an empty list where none
     is there, None where rest was not searched. `variant_readings` lists it
     as `reading: rest_at_stop`, `rider_stop: true`, so `propose-stages` and
     `adjust-variant` both carry it. D-65 gained the bullet; SKILL.md § 4 says
     to tell it, never to search by name. Tests: three in
     test_stop_backups.py on the pass's own coordinates (picnic site 20 m,
     shelter 31 m, the «Wilcza» bus stop 1.7 km back left out; an empty and
     an unsearched pass; the stops it does not read). On a scratch copy of
     `20261207T162340Z-single-day`, `propose-stages` returns the reading on
     both variants, the picnic site and the shelter. **Decided while
     building**: the distance is from the stop's place, not the track (both
     sit ~45 m off it); the planner is told that where the reading lists a
     place the stop serves its rest and the `stop` entry's alternatives are
     not put to the rider: that entry still offers the bus stop 1.7 km back,
     the wrong suggestion this task is about, and the merge that would drop
     it in code was not taken. Toilets are not read: their category is on
     demand, and «rest facilities» named shelters, picnic sites and benches.
     **Check**: `uv run pytest` 2199 passed; `ruff` clean;
     `replay_versions.py --ref 0907156`: no scenario's document differs
     (readings are response-only). Tool candidates: none. Left for the
     closing run: whether the planner tells the stop from the reading.
15. **Minutes asked before places are proposed** (§ *Minutes asked before
    places are proposed*), a rider-visible change of D-68. Decided (owner,
    2026-12-08):
    - **(b)**: D-68's «never where» becomes «with some proposition whenever
      possible»: the question about the room comes with the ranked places
      already held, priced by `fit-stops`, unresearched and said so. The cost
      (a place shown before research may prove closed or guided only) is
      accepted: the rider sees where to direct research, for example nothing
      special along the way and the time spent in one town.
    - **(c)**: a comparison with the model's break or food minutes is said
      only past a threshold, never «for your information»: the rider's
      figure short of the model's by more than 5 min (owner, 2026-12-08).
      **With it, the floor's words in the response** (run review of
      `20261207T162340Z-single-day`, issue 6; moved here by the owner,
      2026-12-09): to put `stop_time_below_effort_floor` to the rider, the
      planner searched docs/specification/ for D-14 twice (8.6 KB), since
      SKILL.md says «as D-14 says» and the issue's `detail` carries the
      figures, not the sentence. The sentence (c) settles is the issue's own
      `message`, said by the response, and the skill points at it rather
      than at D-14.
    - **Ranking before the question**: `rank-candidates` and
      `prefetch-references` run before §4.1 on a day whose room is asked
      about, as the fill path does today (owner, 2026-12-08; route 1's run
      already ranked before its §4.1 message). A re-rank after a request
      change is a new ranking version (D-44).
    - **(d), raised by the owner**: the model's estimates move between
      proposals and read as odd figures; moved to docs/plan/future/v2.md
      § *The model's minutes: round figures that hold* (owner, 2026-12-08:
      the slice's scope kept small).
   - **Built 2026-12-09, 0.56.0, `7919da0`.** *(b)*: D-68's «whether, not
     where» became «the question comes with a proposal» (the old rule moved
     to *Rejected*); procedure research.md § 4.1 and SKILL.md § 4.1 ask the
     room's question with the ranked places of the entry's windows, in a
     `fit-stops` draft at the rider's minutes or a length the planner states
     as its own, each place's cost said and none researched. *Ranking
     before the question*: no change; SKILL.md § 4.1 already runs step 5a's
     ranking and prefetch first. *(c)*: `FLOOR_TOLD_PAST_MIN` (5 min,
     constants/stops.py): `stop_time_below_effort_floor` and
     `food_time_below_model` are raised only past it and past the rounding;
     their `message` is D-14a's approved sentence, said as given, and the
     skill points at the message, not at D-14. D-14a amended for both.
     Tests: the two message tests rewritten to the sentences, one threshold
     test (41 owed: 35 said, 36 not); `test_a_stop_holding_the_meal_counts_to_food_alone`'s
     visit cut from 40 to 30 min, its food 5.0 short and so no longer said,
     the test's point (the split) unchanged. **Decided while building**: the
     tail is said from its figure («the last 1 h of riding»), not as D-14a's
     «the last hour», so the sentence never states a figure the code does
     not hold; the stated length in a draft before the rider gives one is
     the planner's, said as such (`fit-stops` takes no stop without
     minutes). **Check**: `uv run pytest` 2200 passed; `ruff` clean;
     `replay_versions.py --ref ef3c06c`: in 11 scenarios the floor messages
     change wording only; route-2 and route-2-finish-by-detours lose a
     break shortfall of 3.3 min and a food shortfall of 2.1 min (stages and
     plan v1), the case (c) removes; route-1-nothing-retrieved unchanged.
     Left for the closing run: whether the room's question with places cuts
     the exchanges before the first proposal (route 1: seven). Tool
     candidates: none.
16. **A repeated query refused** (§ *A repeated query is refused, and
    discovery loses the category*). Decided (owner, 2026-12-08): (b), left to
    the cache (D-20); no code change. Closed by recording it in the option's
    entry.
17. **`--budget test` dropped** (D-36; the owner's note on SKILL.md § 5).
    Checked 2026-12-07: dead in use. Three runs chose it, all of
    2026-11-13/14; no run since, no scenario, trial set or script uses it;
    only its own tests (test_cli_research.py, test_cli_research_plan.py)
    call it. It goes from both `save-research-plan` and `rank-candidates`.
    Done 2026-12-08, 0.51.0 (§ *State of batch A*).
18. **The contract's sentence on a worker's own record, back** (task 11's
    outcome; owner, 2026-12-08). One sentence in research-worker.md: a worker
    writes its own record under a source id the brief gave only where its
    reading differs from the run's (D-41's `conflicting`, or a reading the
    run's record lacks). It changes what a worker reads, so it comes after the
    second replay; a worker trial is its check, on the owner's go for cost.
   - **Built 2026-12-09, 0.57.0, uncommitted.** research-worker.md, the
     bullet on citing a prefetched page or a discovery source: «Write your
     own record under that id only where your reading differs from the
     run's: `status: "conflicting"` where the mapped value lost to the
     operator's page, or a reading the run's record lacks. It then replaces
     the run's.» Read against D-41 («a worker's own record of the same id
     wins and is never overwritten») and `worker_review._carried_sources`:
     no conflict. Minor bump: what a worker is told changed, and a result may
     now carry such a record. **Check**: `uv run pytest -m repo` passed.
     Committed in `1f4a025`.
   - **Closed by (owner, 2026-12-09)**: a minimal sanity trial now; the
     data from the closing run's worker results (a record under an id the
     brief gave, and whether its reading differs from the run's); more
     trials only where the closing run leaves a doubt. The k = 2–3 trial
     is dropped; the empty and url-only cases never apply the sentence.
   - **Sanity trial, 2026-12-09**, `1f4a025`, one trial each
     (`~/gpx-trial-workers-9c/results/`): `sights-constant` cited
     `osm-attraction-1` and `prefetch-1-17` by the brief's ids and wrote
     no record under either (its four records have ids of its own);
     `services-constant` found nothing and cited nothing. Every measure
     inside the baseline's range but `sights-constant`'s turns (17 against
     7–11) and tool time (93 s against 30–46 s, the same 12 web calls);
     labels as the baseline's spread (S-11 0 of 1 against 1 of 3). Cost
     $0.175 + $0.075. Tool candidate: a `worker_trial.py` figure counting
     a submission's records under an id the brief gave (counted here by a
     scratch script, as task 11 did), moved to slice 10a § *Found meanwhile*
     (2026-12-09).

19. **The modules over budget split** (owner, 2026-12-08; from task 10's
    warnings). Over the 800-line module budget: models/request.py 917,
    models/research.py 948, models/stops.py 944, request.py 1072, resolve.py
    1116, runs.py 810. Split by topic, by task 5's rule (b), a core module
    holding logic in small files; no behaviour or wire shape changes, so it
    comes before the second replay, which shows it.
   - **Built 2026-12-09, uncommitted.** Seven moves, each importing one
     way, the names imported from their new module (no re-export):
     `cli/support` → `cli/parsing` (the parser, the manual, `--field`,
     `emit`; 613 + 271); `runs` → `run_inputs` (which document a call read,
     the inputs outside or since revised; 658 + 170); `request` → `request_versions`
     (the amendment, locks, line edits; 722 + 382); `resolve` →
     `resolve_match` (§3.1's match rule, `resolve_one` and `stop_window_km`;
     671 + 471); `models/request` → `models/request_record` (570 + 366);
     `models/research` → `models/research_plan` (724 + 248); `models/stops`
     → `models/stop_candidates` (587 + 388, `candidate_id` stays). Each new
     module has its docstring, `__all__` and architecture.md row, and each
     core one its test file, the tests moved, none rewritten (count
     unchanged). The models package's one-way import paragraph was wrong
     before the split (`stops` imports `country_facts`, `research` `stops`)
     and now states the graph as it is. No module is over 800 lines.

**Closing run** (owner, 2026-12-08): a driven run on route 1 with
`20261207T162340Z-single-day`'s request, and task 18's worker trial (k = 2–3)
on the same go; its findings are the next register, reviewed with task 9 (b)'s
skill.

## Batches (proposed, 2026-12-07)

The open tasks grouped by who can do them. Two replays (owner, 2026-12-08):
one after batch A's tasks that change no behaviour (4, 8, 11, 5), one before
task 12, after the rest of 1–11 (6, 7, 9 (b), 10's trims). Reordered so batch
A closes without batch B (owner, 2026-12-08): task 10 measured now, task 17
built before the second replay, which then compares against 17's commit; the
second replay and task 18 moved to batch B.

### Batch A: mechanical, for a cheaper model with design hints

Designed 2026-12-08 so a cheaper model can deliver each task without a
design choice of its own. Model: Sonnet 5.5, one task per session, started
with `/dev`. Each brief below stands alone: what to read, what to do, the
check, and where to stop. The agent reviews each result (the diff, the check
re-run, self-review.md) before it reaches the owner.

**Rules for every brief.**

- Change only the files the brief names, plus a citation the change makes
  stale. Leave the result uncommitted; the owner commits.
- Task 5 is committed step by step, so `git blame -M` follows the moves. At
  each commit the brief names, the session runs
  `uv run python scripts/repo/bump_version.py patch`, checks, and **stops**;
  the owner commits, and only then does it go on (owner, 2026-12-08). The
  bump changes `pyproject.toml` and `uv.lock`, both in the commit.
- A step whose outcome differs from the brief's (a count off by more than a
  few, a test failing for a reason the brief does not name, a name or file
  not where it says) is **stopped and reported**, never decided: that is a
  design question, and it goes back to the agent.
- Report the commands run and their results, and what was left unverified.
- Never weaken a test or an assertion to pass a check.

**Order**: 9 (a), so that every later report carries its line; then 4, 8,
11, 5 (stages 0–5); then the first replay; then 10, measured after the
refactor; then 17, which changes behaviour. Batch A closes on 10's table,
17's check and the owner's reading of task 8.

Why 10 does not wait for task 6 (owner, 2026-12-08): its run figures come from
the recorded runs' transcripts, which no document change moves until the next
live run. Only the document bytes and the budget warnings change after task 6,
and those are re-counted at the second replay (§ *The two replays*).

#### State of batch A, 2026-12-08

Committed: 9 (a), 4, 8 and 11's record in `bd5f1e4`, task 5 in `540569f`
..`84eb1ba`; the first replay passed (§ *Tasks*, *Before task 12*). Reviewed
by the agent, 2026-12-08: 9 (a), 4 and 8 as built, with one clause added to
README.md's Wikipedia line; 11 decided by the owner, below.

| Task | State |
|---|---|
| 9 (a) | built: .claude/skills/dev/self-review.md |
| 4 | built, D-48. Beyond the brief (owner): the first paragraph's two refusals reworded as what a reader undertakes, because they contradicted the new paragraph |
| 8 | done, README.md § Sources and attribution; approved by the owner, 2026-12-08 |
| 11 | done: some, 2 of 59; the sentence back as task 18 (§ *Task 11 as it stands*) |
| 5 | built, stages 0–5 (D-102), 0.50.23; the move script deleted in `84eb1ba` |
| 10 | measured: § Evidence, *The load in 9c*. Left: the trims (batch C), and steps 3 and 4 again at the second replay |
| 17 | done, 0.51.0: below |

Seen while building, each placed by the agent's review (owner, 2026-12-08):

- D-48 against testing § 6, *What it cannot replay*: no
  conflict. A replay re-runs every command, and 0.23.0 changed the request
  record's shape; D-48's example is three commands reading documents of
  unchanged shape.
- README.md's Wikipedia attribution: the clause added.
- The shipped local facts' sources: docs/plan/engineering.md § *The sources
  the repository ships*.
- *Tool candidate* `scripts/repo/check.py`: not built; task 5's brief chains
  the three commands in one line.

Task 17, built by the agent (owner, 2026-12-08: batch A finished without
delegating):

- `RESEARCH_BUDGETS`, `DEFAULT_BUDGET_NAME` and the test figures became one
  `RESEARCH_BUDGET`; `ResearchBudget` keeps its cap, reason and quotas, without
  `name`. `review_research_plan` defaults to it; the two handlers no longer
  pass a budget, so `cli/research_plan.py`'s refusal, message and data
  builders lost their `budget` parameter.
- Removed on the wire: `budget` in the ranking document, in `rank-candidates`'
  and `save-research-plan`'s responses (saved and refused), in the logged
  call parameters, and in the `research_quota_unbudgeted` and
  `research_budget_applied` details. Messages name the cap or "the research
  budget", not a budget's name.
- Documents: SKILL.md § 5a's line gone; tools.md's two help blocks
  regenerated (`scripts/repo/tools_manual.py`), its response tables never
  listed the key; D-36's paragraph on the test budget replaced by one saying
  there is one budget and nothing names it, amended in place; A-17's row
  names `RESEARCH_BUDGET`.
- Tests: `test_the_test_budget_lowers_the_cap_and_every_quota_from_one_flag`
  removed; `test_the_budget_fills_the_quotas_the_plan_leaves_out` asserts the
  key is gone. **Decided while building**: two tests in test_cli_research.py
  used `--budget test` only to make a re-rank differ from the first (D-44: an
  identical re-rank is no new version), and test that a prefetched page is
  carried across it (D-80, rule 2). Kept, not removed: a helper re-ranks on
  smaller quotas by patching `RESEARCH_BUDGET` in `cli/research.py`.
- **Check**: `uv run pytest` 2148 passed (5 deselected, 8 xfailed; one test
  fewer, the one removed); `uv run ruff check .` and `ruff format --check`
  clean; the brief's grep finds nothing outside docs/plan/;
  `replay_versions.py --ref 84eb1ba`: 11 of 12 scenarios differ only by
  `/budget: removed` in each `places/ranking-v*.json`, and
  route-1-nothing-retrieved, which ranks nothing, not at all. Its commit is
  the second replay's base.
- Tool candidates: none.

#### Task 9 (a): self-review asks what could become a tool

- **Read**: .claude/skills/dev/self-review.md; task 9 above.
- **Do**: add one checklist item before the last (*Report per task*), its
  substance as task 9 (a) states it, in the file's own style: a criterion,
  not an intent. Add *tool candidates* to the last item's list of what the
  report holds.
- **Check**: `uv run pytest -m repo`; the diff is two items' worth of text.

#### Task 4: D-48 says shape

- **Read**: docs/specification/runs.md § D-48 (line 218, 19 lines);
  docs/documentation.md § How a document stays current.
- **Do**: add one paragraph after D-48's first paragraph, its substance:
  the line is held by the shape of the documents, not by a version number.
  No reader compares `tool_version`; it identifies the code that wrote a run
  (runs.py:782, cli/run.py:68). A document of an older minor version that
  still has the current shape is read: a 0.14.0 run was accepted by
  `propose-stages`, `validate-plan` and `save-report` on 0.24.0 (slice 9's
  analysis, 2026-11-22). The version names where a break may happen; the
  shape is what a reader checks. Amend the heading only if it now says
  something false; it does not.
- **Check**: the entry stays under 70 lines;
  `uv run pytest -m repo` passes; `grep -rn "tool_version" src` still shows
  no comparison.
- **Stop if**: any `src` code compares `tool_version` or a package version
  read from a document.

#### Task 8: the README's data sources

- **Read**: README.md § Sources and attribution (from line 93);
  `src/gpx_to_trip/overpass.py:62`, `prefetch.py:141` and `:164`,
  `prefetch_geosearch.py:62`.
- **Do**: rewrite the section's first paragraph as a short list, one line per
  source the package queries, each with what it gives and its terms:
  - OpenStreetMap through an Overpass API server (the default endpoint is
    `overpass.py`'s `DEFAULT_ENDPOINT`): the places along the route. © OpenStreetMap
    contributors, Open Database License. The reports carry the attribution.
  - Wikipedia, its page summaries (the prefetch): what a place is. Text
    under CC BY-SA 4.0.
  - Wikidata, an entity's data (the prefetch): identity and links. **CC0**,
    no attribution required. The earlier hint (CC BY-SA) was wrong for
    Wikidata.
  - Wikipedia's geosearch (`prefetch_geosearch`, slice 9b): the articles
    near a sight that has no link of its own. Same terms as Wikipedia.
  - The websites OpenStreetMap lists for a place (the prefetch): the
    operator's own page, under its own terms.
  Keep the paragraph's closing sentence, the one saying that presence in
  OpenStreetMap is not verification. In the privacy list, add the
  geosearch to the **Prefetch** line: it sends a candidate's coordinates to
  Wikipedia.
- **Check**: each URL in the list opens to the provider's licence or
  copyright page; `uv run pytest -m repo` passes. The owner reads it.
- **Stop if**: the code queries a source the list does not name
  (`grep -rn "https://" src/gpx_to_trip`).

#### Task 11: the override counted

- **Read**: `worker_review._carried_sources` (worker_review.py:680) and
  where its result is saved (worker_review.py:672: the saved file is the
  worker's sources **plus** the carried ones); `cli/worker_results.py:217`
  (the register is the run's `places/sources-NNN.json`, and the brief's
  prefetch sources are added to it).
- **The trap**: a saved `workers/worker-result-*.json` already holds the
  carried records, so counting ids shared with the register counts the tool's
  own additions. Count from what the **worker** submitted.
- **Do**: a script in the scratchpad (not the repository), with
  `uv run python`, over every `runs/*/`:
  1. The worker's submissions: `workers/inbox/*.json` (a repair counts as
     its own submission). Where a run has no inbox file for a saved result,
     use the saved result and count a shared id only where its record
     differs from every register version's record of that id. A
     byte-equal record is the tool's addition and is not counted.
  2. The register: the union of the ids in every `places/sources*.json` of
     the run, and of the prefetch sources the run's briefs name.
  3. Per submission: the source ids that are also in the register.
  The trial sets (`tests/fixtures/workers/*`) hold figures and no results;
  say so, and name trial result directories only if the owner gives one.
- **Result**: a table in § *Leftovers of slice 9b's review* under task 11:
  run, worker, submission file, shared ids. Below it a line saying whether
  the count is none or some, and the outcome task 11 names for that case.
  Record the script's command in the line, not the script.
- **Stop if**: a submission does not parse as a worker result, or a run
  stores sources somewhere else.

#### Task 10: the load measured

- **Read**: task 10 above; § *Tokens*, § *What a planning run reads at its
  start*, § *The budget warnings*; docs/development/testing/index.md § 4
  (*The run benchmark*); `scripts/measure/run_benchmark.py --help`,
  `transcript_stats.py --help`, `run_stats.py --help`.
- **Do**, offline only:
  1. The session transcripts: for the latest recorded run of each route
     (route 1 `20261207T162340Z-single-day`; route 2 the latest
     `*-single-day-alt` in `runs/`), find the transcript under
     `~/.claude/projects/-home-emil-gpx-to-trip/` by grepping the `.jsonl`
     files for the run id. Development sessions name the id too (8 files
     for route 1's, 19 for route 2's on 2026-12-08), and some of them also
     run `close-run` on a scratch copy. The run's transcript is the one whose
     first user message is the `/plan-trip` command **and** that has a
     `close-run` call naming the id; on 2026-12-08 that was exactly one file
     per run (`65b389bd…` for route 1, `e4872a9f…` for route 2's
     `20261203T090048Z-single-day-alt`).
  2. Per run: `run_benchmark.py <scenario> --recorded runs/<run> --session
     <jsonl>` for the coordinator's first call, the call at `close-run`, and
     output to `close-run`; `transcript_stats.py <jsonl> --run <run-id>` for
     the workers' first and largest call and their fixed reads (the
     `research-worker.md` size); `run_stats.py runs/<run>` for the run data
     per layer.
  3. The development session's default load: the bytes of what AGENTS.md
     § Project context names as the default (PLAN.md § Orientation and
     § Next action, this slice file, AGENTS.md, the dev skill and its two
     files, MEMORY.md), with `wc -c`.
  4. `uv run pytest tests/repo/test_doc_budget.py -rw`: the warnings now,
     against § *The budget warnings*' 22.
- **Result**: one table under § Evidence, `#### The load in 9c`: row per
  figure, columns 8c's figure (§ *Tokens*: 59k first call, 167k/215k/188k at
  `close-run`; workers 5.6k and 4.9k first call; 9e's 50.9k and 54.0k first
  call on 2026-11-26), today's, and the difference. Tokens as bytes ÷ 4
  where no transcript gives them, marked so. Mark a growth over 8c **grew**;
  naming its reason is batch C's.
- **Not in this batch**: the worker's fixed load live (testing § 7's empty
  cases). They are trials, which cost money, and they wait for the owner's go.
- **After task 6** (at the second replay, batch B): steps 3 and 4 re-run and
  added to the table as a column; the transcript figures stay until the
  closing run.
- **Stop if**: no transcript holds a run's id, or more than one matches the
  rule in step 1. Record the gap and go on.

#### Task 5: the layers, stages 0–5

The design pass (below) settles what the stages move. Each stage is one
session, and each of its commits is green: no commit fails the suite. Before
each stage, `git status` is clean. A stage with no commit named inside it is
one commit. Before each commit, this passes:
`uv run pytest -q && uv run ruff check . && uv run ruff format --check .`. After each stage,
`uv run python scripts/testing/replay_versions.py --ref ecee586` reports no
difference in any scenario (docs/development/testing/index.md
§ 6, *Two versions*). A difference stops the stage; it is not explained away.
The base commit is `ecee586` (owner, 2026-12-08): no `src` change since tasks
1–3. Replayed against itself on 2026-12-08, no scenario differs, once the
prefetch's `started_s` and `ended_s` were normalised as clock values
(`scripts/testing/replay_scenario.py`, `CLOCK_KEYS`); before that every
replay of a route 1 or route 2 scenario differed by a millisecond.

- **Stage 0, relative imports to absolute.** In `pyproject.toml` add
  `[tool.ruff.lint.flake8-tidy-imports]` `ban-relative-imports = "all"` and
  add `TID252` to the lint selection (`[tool.ruff.lint] extend-select`). Run
  `uv run ruff check src --select TID252 --fix --unsafe-fixes`, then
  `uv run ruff check . --fix` (import sorting), then `uv run ruff format .`.
  Measured on a scratch copy, 2026-12-08: 1452 fixes in 87 files, `from .
  import x` becoming `from gpx_to_trip import x`, and 16 import blocks
  re-sorted afterwards; tests have no relative import. Nothing else changes
  in this stage. Aliases stay until stage 2.
- **Stage 1, the layer tests, the `D-` entry and the rules in the
  development documents.** Write the tests and the entry as the design pass
  gives them. In the same change, state the rules where a developer reads
  them (owner, 2026-12-08):
  - docs/development/architecture.md § The package: a paragraph *The
    layers* before the table, with the layer order, what each layer may
    import, and the shared-definition rule with the allowlist's meaning (a
    definition that does I/O or logic stays in its module, with a reason).
    Its rules paragraph names the new tests beside the existing ones.
  - docs/development/index.md § Conventions: one bullet with the import
    conventions: absolute imports; a name imported from the module that
    defines it, never through a package `__init__`; no alias but the
    `cli/app.py` group modules; `constants/`, `utils/`, `types/` named by
    domain, with no suffix; a core module holds logic, in small files, and
    a constant only it reads is private. It cites the `D-` entry and architecture.md for
    the layers rather than restating them.
  The test, the entry and the two documents say the same thing at the same
  commit. Each violation found today goes on the
  allowlist, with the stage that empties it as its reason. Generate it from
  the test's own failure output, never type it. The test reports its count
  per rule, and each is checked against the design pass's figure for that
  rule (2026-12-08): public UPPER_CASE names in core modules 159; public
  dataclasses in core modules 87: 55 move to `types`, 20 stay for good
  (§ *The allowlist that stays*), and 12 the map places elsewhere (checked
  2026-12-08): 8 leave whole with `geo` and `clock` to `utils` in stage 2
  (`Point`, `Segment`, `BoundingBox`, `TrackPosition`, `ElevationProfile`,
  `ElevationStats`, `ProfileBin`, `SunTimes`), and 4 are row shapes going to
  `constants` in stage 3 (`places.Category`, `Narrowing`, `TagGroup`;
  `ranking.Funnel`). A dataclass outside these four groups is a stop; aliases 6; `models` importing a core module, 3
  edges (`places`, `clock`, `text`); imports through the `models` package 97
  lines (tests 92, scripts 5; the test may count names, so compare lines).
  Definitions of `geo`, `clock`, `text` and `output`, which leave whole in
  stage 2, are reported apart if the test counts them. One rule's count off
  by more than a few is a stop. The existing tests in the same file are
  readied for the moves: `_row` maps `constants.*`, `utils.*` and
  `types.*` each to one row, as it maps `models.*`. The test must fail
  on a planted violation; check that once and remove it. One import is
  allowed by name, not on the allowlist: `scripts/testing/replay_scenario.py`'s
  `from gpx_to_trip.recorded import ENVIRONMENT`, because the harness also
  runs the base commit's package, which has no `constants/` (stage 3).
- **Stage 2, `models` decoupled and the utilities moved.** `git mv` of
  `geo.py`, `clock.py` and `text.py` to `utils/`, with every import of them
  rewritten in the same commit; the moved files' own text changes only in
  their imports, so git still sees a rename. A commit of the move alone would
  fail the suite. In the same commit, `test_geo_stands_alone` reads
  `utils.geo`, and architecture.md's table gains the `utils` row (and the
  `constants` row with `constants/places.py`), placed above `models`, which
  imports them: `test_the_package_table_lists_each_module_below_what_it_imports`
  fails on a package with no row. Then the `places` vocabulary that `models/base.py`
  reads moves to `constants/places.py` (only the names `models` imports, with
  what they are built from). The aliases go in the same stage (design pass,
  *aliases*). The imports of the `models` facade in tests (92) and scripts
  (5) are rewritten to direct paths. No shim module is left at an old path.
- **Before stage 3: the move script** (owner, 2026-12-08), built by the
  agent, not this batch, once stage 1 is committed:
  `scripts/repo/move_definitions.py <source module> <destination file>
  <name> ...`. It moves each definition's text unchanged (the comment above
  it, decorators, body); adds to the destination the imports the moved text
  uses, copied from the source's; **stops** where a moved definition uses a
  name that stays in a core module; rewrites every `from gpx_to_trip.<source>
  import …` in `src`, `tests` and `scripts`, splitting a line that holds
  moving and staying names; re-imports a name into the source where the
  source still uses it; then runs `uv run ruff check --fix` and
  `uv run ruff format`. It leaves `module.NAME` uses (31 on 2026-12-08), the
  private renames and documents to the session, which the layer test's
  failures list. Checked on the `pacing` domain file: suite green, the replay
  with no difference, each comment moved with its definition in the diff.
  **Built 2026-12-08**, with `tests/scripts/test_move_definitions.py`. Its
  check on the `pacing` row (the six `pacing` constants to
  `constants/pacing.py`): 22 files written, 19 importers rewritten, the six
  allowlist entries removed, each comment moved with its definition; the suite
  (2137), `ruff check`, `ruff format --check` and the replay against `ecee586`
  (no scenario differs) passed; then reverted, the move being stage 3's to
  commit. What a session does with it:
  - `--dry-run` first, per map row; then the same call without it.
  - A new core module (`place_rules`) needs `--docstring`; a new
    `constants/` or `types/` file gets a default one, which the session
    rewrites to say what the file holds.
  - Its *Check by eye* list names a definition taken from inside a group of
    lines, whose comment sits above the group. On the `pacing` row:
    `DEFAULT_MEAL_MINUTES`, under the meal rule's comment with
    `DEFAULT_MEAL_INTERVAL_H`, which stays (renamed private). The session
    copies the part of the comment that describes the moved figure; it never
    moves a staying line to keep a group whole.
  - A refusal is a stop: a definition reading a name its module keeps (move
    them together, or the map is wrong), an import holding a comment.
  Counted 2026-12-08 against the map: per-name moves about 115 definitions,
  about 315 import sites. A whole-module move (`result`, `check_result`,
  `output`, `research_constants`) needs no script: `git mv` and one `sed` of
  the module path over the absolute imports.
- **Stage 3, the constants.** By § *The map under (b)*: the whole-module
  moves, `places.py`'s split, the 86 constants, the 73 renamed private,
  and the utilities. The package `__init__`'s `USER_AGENT` and `CONTACT` move
  to `constants/network.py`, which imports the version, and their readers are
  rewritten (owner, 2026-12-08, after stage 1). A `constants/` module needs no
  test file of its own; any other module that moves takes its test file with
  it, renamed to its dotted path (owner, 2026-12-08, after stage 2).
  `STRATEGIES` takes its type `StageStrategy` from `models.stages` to
  `constants/route.py`, which the map missed; `fetch_time_s` joins the replay's
  clock keys, being a sum of measured times that differed by a millisecond on
  one run of four (owner, 2026-12-08). One commit per domain file; a new package's row
  joins architecture.md's table in its first commit; a per-name move is one
  `move_definitions.py` call per map row, never by hand. `replay_scenario.py` keeps
  `from gpx_to_trip.recorded import ENVIRONMENT`: the harness also runs the
  base commit's package, which has no `constants/`.
- **Stage 4, the dataclasses to `types/`**, by § *The map under (b)*:
  `result` first, then one domain file per commit, each by
  `move_definitions.py`; the allowlist as the map gives it.
- **Stage 5, documents.** docs/development/architecture.md § The package:
  the descriptions of the rows stages 2–4 added and moved (the rows
  themselves came with each move), and the `models/__init__.py`
  docstring line (the rules were written in stage 1). Every document citing a moved
  module's path: `grep -rn "gpx_to_trip/\(places\|geo\|clock\|text\|output\|result\|check_result\|research_constants\)\.py"
  docs .claude README.md`, and every document naming a moved or renamed
  constant or class by name (`grep -rlw <name> docs .claude README.md` over
  the map's names; a sample on 2026-12-08 found 3 files outside docs/plan/).
  Citations in docs/plan/history.md stay as they are. The
  allowlist ends with only the entries the design pass names.
  `scripts/testing/sweep.py`'s docstring says that a `--ref` older than the
  moved paths does not run: each move rewrote the script's imports, and no
  fallback is added (owner, 2026-12-08).
  `scripts/repo/move_definitions.py` is deleted (slice 10b § *From slice 9c*).

#### The two replays

- **First**, batch A, after tasks 4, 8, 11 and 5: done 2026-12-08.
  **Second**, batch B, before task 12, after tasks 6, 7, 9 (b), what task
  10 trims and 19; the consolidation's *Done when*. Task 17 is committed before it
  (owner, 2026-12-08), so the second replay compares against 17's commit,
  not `ecee586`: 17's own check covers its difference, and the second
  replay then shows that what came after it changes nothing.
- **Do**, each time: `uv run pytest`; `uv run ruff check .`;
  `uv run python scripts/testing/replay_versions.py --ref <base>`: `ecee586`
  for the first, the base commit of task 5's brief; task 17's commit for the
  second. At the second, also task 10's steps 3 and 4 (§ *Task 10*, *After
  task 6*).
- **Result**: a line under § Tasks' *Before task 12*: the commit range, the
  suite's count, and "no scenario differs". Any difference is a stop: tasks
  1–11 and 19 change no behaviour.

#### Task 17: `--budget test` dropped

After the first replay, before the second (owner, 2026-12-08): it changes
behaviour, so it is checked against `84eb1ba`, and the second replay is then
based on its commit (§ *The two replays*).

The line numbers below were written before task 5's commits and have moved
by a few lines (`cli/research.py:273` is `:270` at `84eb1ba`); find each by
the name it cites, and stop only where the name is gone. The writer of the
ranking document's `budget` is `ranking.py:71`'s parameter, which
`cli/research.py` passes.

- **Read**: D-36 and D-36a (docs/specification/research.md);
  `models/research.py:37–112`; `cli/research_plan.py:336` and
  `cli/research.py:71`; `models/ranking.py:196`.
- **Do**: remove the `--budget` flag from `save-research-plan` and
  `rank-candidates`. Remove the `test` budget, `TEST_RETRIEVAL_CAP`,
  `TEST_WORKER_QUOTAS`, the `test` reason text, and the tests that call them
  (test_cli_research.py, test_cli_research_plan.py). Then SKILL.md § 5's
  mention, tools.md's two command sections, and D-36's sentences about the
  test budget, amended in place. Then a minor version:
  `uv run python scripts/repo/bump_version.py minor`.
- **The budget's name goes too** (owner, 2026-12-08: design pass item 3).
  With one budget left, `RESEARCH_BUDGETS` and `DEFAULT_BUDGET_NAME` become
  one `RESEARCH_BUDGET`, and `ResearchBudget.name` is removed. Removed with
  it:
  - the ranking document's `budget` field (`models/ranking.py:196`) and its
    writer (`cli/research.py:168`);
  - the `budget` key of `rank-candidates`' response (`cli/research.py:273`)
    and of `save-research-plan`'s saved and refused responses
    (`cli/research_plan.py:485`, `:601`);
  - `budget` in the logged call parameters (`cli/research.py:186`,
    `cli/research_plan.py:527`);
  - the `budget` key in the details of `research_plan_review`'s issues
    (`:178`, `:199`), and the budget's name in its messages (`:147`, `:171`,
    `:190`) and in the save message (`cli/research_plan.py:555`). A message
    then names the cap or the quota, not the budget.
  The cap, `cap_reason`, the quotas, `allocated` and `unallocated` stay.
  The schema descriptions that say "the run's budget" (`models/research.py`
  `:544`, `:608`, `:616`) are kept, because the cap and the quotas are still
  the budget. tools.md's response tables for both commands lose the key.
  The example under the design pass's item 3 shows the result.
- **Check**: `uv run pytest`; `grep -rn "budget\.name\|RESEARCH_BUDGETS\|DEFAULT_BUDGET_NAME\|--budget" src scripts tests .claude docs`
  finds nothing outside docs/plan/; `replay_versions.py --ref 84eb1ba`
  differs only by the removed key. The result names its commit, the second
  replay's base.

### Task 5's design pass (2026-12-08, for the owner's approval)

Measured on the working tree with an AST walk (scripts in the scratchpad,
not kept). Counts are of `from <module> import <name>` sites; stage 1's test
counts `<module>.<name>` access as well, so a few more may surface. A name the
test flags that this list lacks is reported, not moved.

**Layers and the rules stage 1 asserts** (`tests/repo/test_architecture.py`,
alongside today's tests, which stay):

- A module's layer is its first path segment under `gpx_to_trip`:
  `constants`, `utils`, `models`, `types`, `cli`; every other module is
  `core`; the package `__init__` is its own and imports nothing internal but
  the version.
- Order `constants` → `utils` → `models` → `types` → `core` → `cli`. A module
  imports its own layer or one to its left; `test_no_import_cycle` covers
  imports within a layer.
- External imports: `constants` and `utils` the standard library only
  (`sys.stdlib_module_names`); `models` adds `pydantic`; `types` the
  standard library only.
- No relative import in `src` (`ImportFrom.level > 0`).
- No name imported through a package `__init__`. `from gpx_to_trip.models
  import X` fails unless `X` is a submodule. Exceptions: `gpx_to_trip.__version__`,
  `gpx_to_trip.cli.main` and `gpx_to_trip.models.MODELS`. Applies to `tests`
  and `scripts` as well.
- A name is imported from the module that defines it, in `src`, `tests` and
  `scripts`, not from a module that only imports it, with
  `replay_scenario.py`'s `ENVIRONMENT` allowed (owner, 2026-12-08, after
  stage 1).
- `constants/__init__.py`, `utils/__init__.py`, `types/__init__.py` hold a
  docstring and nothing else.
- No alias of a package name, with one exception: a module imported under
  its group's prefix in `cli/app.py` (`from gpx_to_trip.cli import route as
  cli_route`, 14 sites), where the group modules share names with core
  modules. The other five (`hours as hours_reader` in five stop modules, and
  `ENVIRONMENT as RECORDINGS` in `cli/app.py`) are removed in stage 2: the
  module is imported as `hours`. Where a local variable is called `hours`,
  the local is renamed (`opening`), not the module.
- **Definitions by kind** (rule (b), owner 2026-12-08): a `core` module
  defines no public UPPER_CASE module-level name, and no dataclass that is
  off the allowlist. Its public names are functions and logic classes. A
  constant only its own module reads is private (`_X`). A private
  dataclass (`_Job`) is not counted. A definition in `constants`, `utils`,
  `models` or `types` passes. The test reads the syntax alone, with no
  reader count.
- **Core logic stays in small modules** (owner, 2026-12-08): a stage moves
  definitions down a layer and never merges core logic into a bigger
  module. Where a module loses its constants and types, what is left stays
  in that module. Logic that has to leave (`places.py`'s functions) goes to
  a new small module, split further if it passes the 900-line module budget
  or holds rules for different readers.

**The `D-` entry, the next free id (101 is the last on 2026-12-08): The package is layered; a core module holds logic, and its constants and
records sit below it** (docs/specification/tools.md, beside D-01; a row in index.md §9).
The rules above in a paragraph. Then the reason: `models` is the contract,
and it imported three runtime modules. A constant or record defined
in a core module couples every reader to that module's logic, and a module
mixing them is harder to read than either part. A path that
names its layer stays valid when a module moves. Then what is allowed: a
dataclass that carries I/O or logic stays in its module, on the test's
allowlist with a reason.

**The split across every module** (owner, 2026-12-08: «places are not
the only file to address, it should be much wider»). The first file map
moved only what two or more modules share. Measured on 2026-12-08 over the
57 core modules (AST walk; a reader is a `from … import` or a `module.name`
access in `src`, `tests` or `scripts`):

| Public definitions in core modules | Read by another module | Read only by their own |
|---|---|---|
| UPPER_CASE constants: 159 | 85 (57 from `src`, 28 only from tests or scripts) | 74 |
| dataclasses: 87 | 58 | 29 |

The rule that decides where a definition lives, one of:

- **(a) Shared by two or more modules**, as above: 19 constants and about 25
  dataclasses move. The other 66 constants and 33 dataclasses that another
  module reads stay in a logic module, and that reader still imports the
  logic module to get a figure or a record.
- **(b) By kind, with "public" meaning "read elsewhere"**: a core module's
  public names are its functions and its logic classes. Every public
  constant is in `constants/` and every public pure-data dataclass in
  `types/`. A constant nothing outside its module reads becomes private
  (`_X`) and stays beside the code it tunes, so its comment stays where it
  is used. A dataclass is public when a public function takes or returns
  it, whether or not a reader names it. Pure data means its methods read
  only its own fields. One that does I/O, applies a formula or calls a
  domain function stays, on the allowlist with its reason. The test needs
  no reader count: a core module defines no public UPPER_CASE name and no
  dataclass off the allowlist. About 85 constants and about 75 dataclasses
  move, and 74 constants are renamed private.
- **(c) By kind, every public constant moved**: like (b), but the 74
  constants only their own module reads move too. Nothing is renamed, but a
  module's tuning figures move away from their only reader.

Recommended: **(b)**. It is one rule by kind, like (c), and the test checks
it from the syntax alone. Unlike (a) it leaves no case where a module's
contract sits inside its logic. Unlike (c) it moves no figure away from
the only code that reads it. Effort today, apart: (b) and (c) are about
three times (a)'s moves, in the same stages 3–4.

**The map under (b)** (written 2026-12-08, from the AST walk of that day; a
name the stage's test flags that the map lacks is reported, not placed).
Destination files are by domain, so `constants/` and `types/` do not mirror
the core module by module. Each core module keeps its functions and logic
classes, in the file it is in now: no logic is merged into another module.

*Moves whole:*

| From | To |
|---|---|
| `geo.py`, `clock.py`, `text.py`, `output.py` | `utils/` under the same name, their constants and dataclasses with them |
| `result.py` (with `Severity`, `SEVERITIES`, the exit codes, `worst_severity`, `status_for`, `count_phrase`) | `types/result.py` |
| `check_result.py` | `types/check_result.py` |
| `research_constants.py` | `constants/research.py` |
| `places.py` | split three ways: `constants/places.py` (every constant, and `Narrowing`, `TagGroup`, `Category` as row shapes), `types/places.py` (`Place`, `Discovered`), and `place_rules.py`, a new core module (every function, and `CategoryResult`). `places.py` is deleted |

*Constants*, 86 to `constants/<domain>.py` (85 below, and `MIN_INTERVAL_S`). These are the ones another module, a
test or a script reads:

| File | From |
|---|---|
| `places` | `places.*` (above); `discovery.CARRY_PARAMETERS`, `DEFAULT_SEGMENT_KM`; `settlements.SETTLEMENT_RADIUS_M`; `survey.DEFAULT_GAP_WARNING_KM`, `CENTRE_TOLERANCE_FRACTION`; `weights.CANDIDATE_WEIGHTS` |
| `route` | `day_split.STRATEGIES`, `MAX_DAY_COUNTS`; `legs.OFF_RIDE_TOLERANCE_KM`; `route.DEFAULT_GAP_THRESHOLD_M`, `MAX_REPORTED_ITEMS`, `SUMMARY_PROFILE_BINS`; `route_table.STRETCH_BREAK_KM` |
| `pacing` | `pacing.DEFAULT_FLAT_SPEED_KMH`, `DEFAULT_ASCENT_PENALTY_H_PER_1000M`, `DEFAULT_BUFFER_H`, `DEFAULT_MEAL_MINUTES`, `AREA_STRETCH_H`, `PACING_PARAMETERS`; `day_load.LIMIT_FIELDS` |
| `stops` | `name_rule.DEFAULT_PICKS`; `stop_backups.BACKUPS_PER_STRETCH`, `BACKUP_CATEGORIES`; `stop_marks.MARK_TOLERANCE_H`, `RULE_PURPOSES`, `STATED_ORIGINS`; `stop_match.AREA_OPTIONS`; `stops.DEFAULT_STOP_TARGETS` |
| `research` | `research_constants.*` (whole); `ranking.FUNNELS` with its row shape `Funnel`; `ranking_order.CLUSTER_FACTOR` |
| `network` | `overpass.DEFAULT_ENDPOINT`, `DEFAULT_QUERY_TIMEOUT_S`, `DEFAULT_QUERY_BUDGET`, `DEFAULT_RETRY_AFTER_S`, `RETRY_DELAYS_S`, `BODY_HEAD_CHARS`; `overpass_cache.CACHE_FORMAT_VERSION`, `TTL_WITH_ELEMENTS`, `TTL_EMPTY`; `prefetch_pace.WIKIMEDIA_IN_FLIGHT`, `WIKIMEDIA_PER_MINUTE`, `RETRY_CEILING_S`, `REFUSED_STATUSES`; `prefetch_page.MAX_BODY_BYTES`, `MAX_TEXT_CHARS`; `recorded.ENVIRONMENT` |
| `runs` | `runs.DEFAULT_RUNS_DIR`, `REQUIRED_FOR_COMPLETE`; `assemble.SCHEDULE_ONLY_STOP_FIELDS`; `examples.EXAMPLE_STOP_LINES`, `PLAN_TOOL_FIELDS`; `local_facts_store.DEFAULT_PROPOSALS_DIR` |
| `result` | `report.REQUIRED_NOTICE`, `MARKER`, `REGISTER_HEADING`, `BACKUPS_HEADING`, `CLAIMS_HEADING`, `SECTIONS`, `WRITTEN_MARKERS` |

A constant a test patches by name counts as read elsewhere, which the
first walk missed: `prefetch.MIN_INTERVAL_S` (10 patches) moves to
`constants/network.py`, not private, so 86 move and 73 are renamed. A test
patches a constant in the module that **reads** it
(`monkeypatch.setattr(prefetch, "MIN_INTERVAL_S", 0.0)` keeps working,
because `prefetch` binds the name on import), never in `constants/`, where a
patch changes nothing the code reads. The same holds for
`overpass_cache.CACHE_FORMAT_VERSION`.

A constant keeps its comment. A value built from another constant takes
that constant with it; the walk found one case, `report.REGISTER_HEADING`,
already in the list.

*Constants renamed private*, 73. They stay in their module as `_NAME`
and are read only there: brief 4, checks_days 1, checks_limits 1,
day_split 2, day_stops 1, discovery 1, local_facts 1, local_facts_store 1,
overpass 2, pacing 6, prefetch 2, prefetch_geosearch 3, prefetch_pace 1,
prefetch_page 1, ranking_order 9, reach 1, recorded 2, report 3, request 6
(its `REFUSAL_REASONS` among them), resolve 3, route 1, route_table 3,
runs 5, settlements 1, stage_readings 1, stop_decided 1, survey 2,
weights 1. The stage lists them by name from the test's failures.

*The two `REFUSAL_REASONS`*: under (b) the earlier proposal of one table in
`constants/refusals.py` is dropped. `request`'s table is read only by
`request` and becomes `_REFUSAL_REASONS`. The research one moves with
`constants/research.py`. Two tables, two readers, no clash of names.

*Dataclasses*, 55 to `types/<domain>.py`. Each is pure data: its methods read
only its own fields, or call a utility or a constant, **and its fields hold
no core class** (corrected 2026-12-08, the gap review: the first list
checked method calls only, and four of its dataclasses hold a core record,
which would have made `types` import `core`). A dataclass that a moving one
holds moves with it:

| File | Dataclasses |
|---|---|
| `places` | `Place`, `Discovered` (from places); `PlacesAnswer`; `Gap`, `GapCoverage`; `CandidateWeight` |
| `route` | `Span`; `Track`; `Leg`; `RouteSummary`; `DensityBin`, `DensityWindow`, `DensityScan`, `DensityBinScore`, `RouteBin`, `RouteBinTable`, `ViewBin`, `ServiceStretch` |
| `pacing` | `DaySchedule` |
| `stops` | `StopContext`; `Verdict`; `InReach`; `Resolution`; `Pricing`, `PricedStop`; `Mark` |
| `research` | `RankingQuery`; `Researched`, `Merge`, `PrefetchAnswer`; `ResearchPlanReview`; `ResearchQuery`; `Intake`; `WorkerReview` |
| `network` | `CachedResponse`, `FetchResult`, `Chunk`, `GroupQuery`; `Fetched`, `Carried`, `Earlier`, `Prefetched`; `Refused` |
| `runs` | `Document`, `DocumentRead`; `Label`; `RequestReview`; `BreakReach` |
| `result` | `Issue`, `Result` (with `result.py`); `CheckResult`, `ValidationReport` (with `check_result.py`); `DayContent`, `StopRow`, `StopCounts` |

*Dataclasses renamed private*: none. The three first listed (`StopRow`,
`DensityBinScore`, `PricedStop`) are held by a moving dataclass and move
with it.

*The allowlist that stays*, each with its reason:

| Definition | Reason |
|---|---|
| `runs.Run` | file I/O: it is the run directory |
| `local_facts.LocalFacts`, `local_facts.DayFacts` | read the store; apply the ban and early-closing rule (D-101) |
| `pacing.TripPacing`, `SpeedModel`, `RestModel` | the pacing formulas and their assumptions |
| `place_rules.CategoryResult` | applies the set-aside rule |
| `survey.PlaceSurvey` | computes gaps and summaries |
| `discovery.StretchView` | emits a finding (`stretch_longer_than_resupply_every`) |
| `report.WrittenContent` | builds the report's lines |
| `recorded.Replay` | reads recordings from disk |
| `brief.BriefInputs` | holds `LocalFacts` |
| `day_load.DayLoad` | holds `TripPacing` and `StopAddition` |
| `stops.Placed` | holds `DecidedStop` and `StopMatch` |
| `variants.Proposed` | holds `TripPacing` |
| `stop_match.StopPosition`, `StopMatch`, `stop_decided.DecidedStop`, `stop_plan.StopPlan`, `stop_marks.StopAddition` | the five stop classes: slice 10b's stop lifecycle collapse changes them |

**Utilities.** A function that uses no package name and only the standard
library, and that two modules read or that repeats another, goes to
`utils/`. Found on 2026-12-08:

- `output.py` whole (`dumps`, `JSON_INDENT`, 5 readers) to `utils/output.py`.
- Repeated: `geo._rounded` and `route_table._round_or_none` (the same body)
  become one function; `stop_marks.distinct` and
  `research_merge._union` (order-keeping dedupe) become one;
  `report._duration` repeats `clock.duration_text` from hours, and calls
  it if the report's text stays byte-identical. If the text changes, stop
  and report it.
- `check_result.join_numbers` (2 readers) goes to `utils/text.py`.
- Not moved: a helper with one reader (`local_facts_store.read_json`,
  `overpass_cache._write_atomically`, `runs._first_line`), and a function
  that is stdlib-only but applies a domain table (`weights.purpose_of`,
  `places.contact_tags`). Those are domain logic.

**For the owner, with this pass:**

1. **Approved (owner, 2026-12-08): `place_rules.py`.** The new core module's name, for the functions left of `places.py`:
   `place_rules.py`. The other option is to keep them in `places.py`, which
   then holds no definitions. That reads as the same module under a changed
   meaning, and slice 10b's sync names `places` as moved. Recommended:
   `place_rules.py`.
2. **Approved (owner, 2026-12-08): the exception.** Module aliases in `cli/app.py`: allowed as the one exception (above),
   or removed by importing the groups as `from gpx_to_trip import cli` and
   calling `cli.route.register`. The exception adds one case to the rule;
   removing it adds a qualified name at 14 call sites. Recommended: the
   exception, since the aliases exist because the names clash.
3. **Approved (owner, 2026-12-08): remove.** Task 17's `budget` field: keep it (always `"default"`), or remove it
   from the ranking document and the responses in the same minor version.
   With one budget, the field names nothing. Removing it is a stored-shape
   change, which D-48 allows at a minor version. Recommended: remove;
   task 17's brief carries it out.

   Example, route 1's `20261207T162340Z-single-day`. Removed: `"budget":
   "default"` in `places/ranking-v2.json` (`models/ranking.py:196`); the
   `budget` key in `rank-candidates`' response (`cli/research.py:273`) and in
   `save-research-plan`'s saved and refused responses
   (`cli/research_plan.py:485`, `:601`); `"budget"` in the call's logged
   `args` (`events.jsonl`, `{"budget": "default", "day": 1}` becomes
   `{"day": 1}`). Unchanged: the research plan's `retrieval_cap: 40` and
   `cap_reason` ("A-17: one run's research is capped at 40 retrievals…"),
   and the response's `cap`, `cap_reason`, `allocated`, `unallocated`. Those
   are the figures, and the name was only a label for them. The save
   message's "on the default budget" goes. A reader of a 0.50 ranking
   on the new version: the field is gone from the model, and `StrictModel`
   refuses an unknown key, so the old ranking is not an input (D-48), as for
   any break.

4. **Approved (owner, 2026-12-08): (b).** The rule for the split across
   every module, (a), (b) or (c) of § *The split across every module*.
   Stage 1's rule and the `D-` entry are written for (b). With it: core
   logic is kept in smaller files, never merged into bigger ones.

All four settled (owner, 2026-12-08): task 5's *Not decided* (whether the
first delivery stops after stage 2) is dropped, and stages 0–5 run in order.

### Batch B: complex, with impact that needs more validation

| Task | Why | Validation |
|---|---|---|
| 12, what a response carries | Response shapes, one minor version: what a response leads with and stops repeating, a `*` step's error naming the item (option (a)), a stop's minutes as `duration_min` in the response, `propose-stages`' pacing cut to the applied buffer and its source | replays re-recorded; a live run shows whether the planner reads less |
| 13, the buffer and the day's end | The planner's buffer stated as the rider's to change and 0 before a shortenable last stop, no figure to copy, the default read from the response, the day's end said once; D-60 reworded | D-60 and the procedure amended, the generated descriptions and `--help` default tested, the closing run |
| 14, what is at a rider's stop | A reading of the rest facilities within 100 m of a rider's rest stop at a natural place, named or not: in `propose-stages`' stop readings beside the meal backup (`stop_backups`), D-65 amended | a fixture from the Przełęcz Wilcza case |
| 15, minutes before places | Options (b) and (c), a rider-visible change of D-68: the room's question with ranked places priced by `fit-stops` (the fill path §4.1 already has), so `rank-candidates` and `prefetch-references` run before §4.1 on a day with room (owner, 2026-12-08; route 1's run already did), and a floor comparison only past 5 min | the procedure and `fit-stops`' pricing; only a live run shows it |
| 7, command discovery | The top-level `--help` grouped by step with the envelope, `--run`, `--field` and the network commands once; `--help --verbose` with *Reads*, *Writes*, *Decisions*; tools.md cut to the contract and how a command is built | repo tests; the second replay |
| 9 (b), the run review skill | A new development skill whose sections decide what every later review looks at | run on route 1's last run, against slice 9b's hand review of it |
| 6, the skill's text fixes | The specification restated in SKILL.md cut: no rule changes, but what the planner reads does | a replay cannot show the model's behaviour; the closing run does |
| 19, the modules split | Six modules over the 800-line budget split by topic; a move, no behaviour | the suite, then the second replay |
| The second replay | The gate between the tasks above that change no behaviour (6, 7, 9 (b), 10's trims, 19) and task 12; moved from batch A (owner, 2026-12-08) | § *The two replays*, based on task 17's commit |
| 18, the worker contract's sentence | One sentence in research-worker.md; moved from batch A (owner, 2026-12-08), since it closes only on a live trial | a worker trial, its cost on one go with the closing run |

Order inside the batch: 6, 7, 9 (b), 10's trims and 19; the second replay;
then 12–15 and 18.

### Batch C: the owner's answers

Taken one by one before batch B, which needs them.

- Task 6: the three rows *to be clarified* (§ 5 after research, § 7, § 10),
  and D-60 to review. **§ 5 after research, dropped** (owner, 2026-12-08:
  the note's point is not remembered); its row deleted. **§ 7, no change**
  (owner, 2026-12-08: «keeping draft in relevant folder has value»): a
  judgement stays in `plans/`, beside the documents it feeds; the drafts'
  four places (`drafts/`, `stages/`, `plans/`) left until a simple rule
  shows. **§ 10, decided** (owner, 2026-12-08): the closed-run
  list leaves SKILL.md; `close-run` already refuses `complete` without the
  calls in `REQUIRED_FOR_COMPLETE` (constants/runs.py), and checking the
  research calls where a run researched is code, for the slice that builds
  it. **D-60, decided** (owner, 2026-12-08): reviewed inside task 13.
  **§ 4's `selection-draft.json`, decided** (owner, 2026-12-08): the file
  stays, the choice and its reason being a run document read by
  `select-variant`; the text fix says so in one line. **§ 5b's planner
  finding** (asking the rider while the workers run, D-98, underused):
  moved to docs/plan/future/v2.md § *Asking the rider while the workers
  run* (owner, 2026-12-08).
- Task 7: whether tools.md's command list is generated from the parser or
  points to `--help`. **Decided** (owner, 2026-12-08): the CLI is the
  reference, read on demand. The top-level `--help` groups the commands by
  planning step and states the envelope, `--run`, `--field` and the network
  commands once; each command's `--help` stays short, and `--help --verbose`
  adds *Reads*, *Writes* and *Decisions* (moved from tools.md's rows) and
  `--field` in full. tools.md keeps how to learn a command, the response
  contract and how a command is built; its generated help blocks, the
  generator and its test go, and the test that every command has a section
  becomes one that every command's verbose help has the three lines. A
  response's `data` shape on demand stays task 12's.
- Task 10: what is trimmed and which budget changes. Measured 2026-12-08
  (§ *The load in 9c*); cutting the context stays the aim, whatever the cost
  in money shows (owner, 2026-12-08). **Decided** (owner, 2026-12-08): the
  budgets adjusted by the owner (`tests/repo/test_doc_budget.py`: slice 2000,
  module 800, `D-` entry 75, key-document allowance 200). Task 10 takes the
  documents over budget: SKILL.md (918/917) and research.md (1157/974)
  trimmed by content, carefully; tools.md (1308/1261) by task 7;
  testing/assertions.md (304/253). The modules go to task 19.
- Task 12: whether to find first why batch F's planner stopped piping.
  **Decided** (owner, 2026-12-08): no investigation first. Counted in the
  transcripts, `gpx-to-trip` commands: smoke 12-03 (0.41.0) 92% piped, 46%
  through a Python filter, 17% with `--field`; smoke 12-07 (F) 0%, 0%, 29%;
  the driven run 12-07 (F) 0%, 0%, 50% (102 of 202). F's planner narrows by
  `--field` instead of pipes; what costs is the rest read whole (saves,
  `schema`, `query-places`) and the failed `--field` calls. The closing run
  measures the share of responses read whole and their bytes.
  **`--verbose`, decided at the closing run** (owner, 2026-12-08: a common
  flag returning the full response beside the short default). Not built in
  task 12: the short response's list of omitted paths already says what is
  there, and `--field` fetches any of it, so `--verbose` is a second way to
  the same data, a case for every command's tests, and a flag a planner can
  pass on every call out of habit, as route 1's planner passed
  `--buffer-minutes 45`, undoing the saving. The closing run's review
  decides: added if the planner fetched most omitted paths one by one.
- Task 13: the owner's note to review and update (marker removed 2026-12-08) on § *A buffer per day,
  flat whatever the day's length*. **Decided** (owner, 2026-12-08): task
  13's text, consolidated: (a) dropped, (b) and (c), D-60 reworded, the
  units kept in hours for now, the shape flat.
- Task 16: options (a)–(c). **Decided** (owner, 2026-12-08): (b), the cache
  (D-20) covers it; the case needs a second run on the same track within
  minutes with `--no-cache`, a development flag.
- The closing run: smoke or driven, and task 18's worker trial on the same
  go for cost. **Decided** (owner, 2026-12-08): driven, on route 1 with the
  request of `20261207T162340Z-single-day`, so task 13's case compares
  directly; task 18's worker trial at k = 2–3 on the same go.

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

#### The load in 9c

Task 10, measured 2026-12-08 at `84eb1ba` (package 0.50.23), offline. The
runs are the latest of each route: route 1 `20261207T162340Z-single-day`
(package 0.49.0, transcript `65b389bd…`) and route 2
`20261203T090048Z-single-day-alt` (0.41.0, `e4872a9f…`). Their figures
predate task 5 and move only with the next live run. Commands:
`run_benchmark.py <scenario> --recorded runs/<run> --session <jsonl>
--run-id <run>`, `transcript_stats.py <jsonl> --run <run>`, `run_stats.py`
over the four runs (8c's 1 and 2 beside these), `wc -c`. Documents in KB as
bytes ÷ 1000, run data in the script's KB (÷ 1024); tokens are the
transcripts', none estimated. The 8c column is § *Tokens*' and slice 8c's
closing figures (history.md, `86cbcc8`); a pair is route 1 / route 2, and
route 1's 8c figure is run 1's, run 3's beside it where it differs. The last
column is task 10's steps 3 and 4 at the second replay, after tasks 6, 7, 10's
trims and 19, with the change from *Today*; the transcript figures wait for
the closing run.

| Figure | 8c | Today | Difference | Second replay (2026-12-09) | Closing run (2026-12-09, 0.57.0, route 1) |
|---|---|---|---|---|---|
| Planning load: SKILL.md + procedure/ | 102.2 KB (41.3 + 60.9) | 119.6 KB (51.5 + 68.1) | +17.4 KB, **grew** | 116.3 KB (48.5 + 67.9), −3.3 KB | — |
| procedure/'s new files | — | user-input.md 4.2, corrections.md 2.3 | part of the above | — | — |
| research-worker.md | 16.7 KB | 14.9 KB | −1.8 KB | 14.9 KB, level | 15.6 KB as the workers read it |
| Development session's default load | 51.5 KB (PLAN.md 2.3, slice 35.4, 13.8 loaded automatically) | 127.6 KB (PLAN.md's two sections 3.9, this file 100.0 before this section, AGENTS.md and CLAUDE.md 7.8, the dev skill and its two files 11.7, MEMORY.md 4.2) | +76.1 KB, **grew**; this file is 78% of it | 155.0 KB (PLAN.md 3.9, this file 127.4, AGENTS.md and CLAUDE.md 7.8, the dev skill 11.7, MEMORY.md 4.2), +27.4 KB, **grew**: this file +27.4 | — |
| Coordinator, first call | 59k (9e: 50.9k / 54.0k) | 42.6k / 40.4k (skill 12.9k / 12.2k, harness 29.5k / 27.9k) | −16.4k / −18.6k | — | 42.2k (skill 12.6k, harness 29.4k) |
| Coordinator after the start reads (turn 4) | 58–59k (§ *What a planning run reads at its start*) | 56.7k / 58.4k | about level | — | 62.8k |
| Coordinator at `close-run` | 167k (188k) / 215k | 303.1k / 218.2k | +136k / +3k, **grew** | — | 218.1k |
| Coordinator output to `close-run` | 44.5k (62.9k) / 68.8k | 85.2k / 88.2k | +40.7k / +19.4k, **grew** | — | 78.3k |
| Coordinator calls to `close-run` | 68 (81) / 87 | 158 / 105 | +90 / +18, **grew** | — | 112 |
| research-sights: calls, first → largest, output | 6, 5.6k → 76k, 41k / 7, 5.6k → 88k, 50k | 19, 5.1k → 86.6k, 41.1k / 17, 5.9k → 77.4k, 41.4k | route 1 largest +10.6k, calls +13, **grew**; route 2 first +0.3k, calls +10, **grew** | — | 18, 5.1k → 76.2k, 31.7k |
| research-services: the same | 9, 4.9k → 43k, 16k / 7, 4.9k → 41k, 16k | 9, 4.6k → 24.4k, 7.5k / 9, 5.1k → 36.7k, 13.6k | route 2 first +0.2k, calls +2, **grew**; the rest lower | — | 10, 4.6k → 26.4k, 9.2k / 11, 4.6k → 23.9k, 6.3k (two plans) |
| Run files | 105 (119) / 137 | 146 / 111 | +41 / −26; route 1 **grew** | — | 139 |
| Run bytes | 8664 KB / 6237 KB | 5451 KB / 6320 KB | −3213 / +83; route 2 **grew** | — | 5776 KB |
| Tool responses | 207 KB (229) / 359 KB | 443 KB / 365 KB | +236 / +5, **grew** | — | 385 KB |
| Budget warnings | 22 (2026-12-07) | 28 | +6: below | 0, −28 | 2 |

**How the planner was started changes what the figures mean** (owner,
2026-12-08). 8c's run 3 coordinator ran on `claude-opus-5-5` (transcript
`988a1da9`; 8c's runs record no model); both runs here ran on
`claude-sonnet-5-5` at `high` effort, as their manifests'
`planner_model`/`planner_effort` say. Tokens compare across models, cost does
not: a run here costs less overall, on the cheaper model, even where its tokens
grew. That does not make cutting the context wrong. A token not read is saved
on any model, and the trims are still batch C's to name. A later comparison
states each run's model and effort beside its figures.

Seen with the figures, not their reasons (batch C names those):

- **Route 1's run went through more rounds.** Logged calls 50 against 8c run
  1's: `propose-stages` 2 → 7, `save-plan` 1 → 5, `validate-plan` 2 → 5,
  `query-places` 5 → 15; 89 calls in all. Its layers grew with them (KB, 8c
  run 1 → today): stages 143.5 → 572.4, exports 186.1 → 558.4, plan 29.3 →
  254.3, discovery 311.6 → 592.8, report 9.5 → 43.1, request 13.0 → 43.5,
  validation 8.8 → 36.1. The prefetch fell 6352.0 → 1952.6.
- **Route 2's workers read more at the start**: research-worker.md was 19.0
  KB in that run (0.41.0), and source-records.md 3.1 KB beside it; today
  research-worker.md is 14.9 KB, and route 1's workers (0.49.0) read only it.
- **The warnings**:
  - documents 6 → 7: this file is new (1573 lines, budget 1000), and
    docs/specification/research.md grew from 1112 to 1158 lines;
  - `D-` entries 10 → 0, cleared 2026-12-07;
  - modules 6 → 21, because task 5 lowered the module budget from 900 to 600
    lines (`7f58ca5`, D-102). Five of the six over 900 still are
    (resolve.py 1116, request.py 1072, models/research.py 977,
    models/stops.py 944, models/request.py 917); report.py went 940 → 762.
- **Not measured**: a worker's fixed load live (testing § 7's empty cases).
  Those are trials, so they wait for the owner's go on cost.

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
- **Options** (decided 2026-12-08, task 13: (a) dropped, (b) and (c)): (a) a typed limit for the end of the
  riding, apart from the day's end, checked by code; (b) the planner's
  buffer does not stack on a margin the rider keeps before a fixed point,
  and the first proposal states it with its figure as the rider's to
  change; (c) the procedure's example sentence carries no figure the planner
  copies.

#### A buffer per day, flat whatever the day's length

For task 13. Moved from docs/plan/future/v2.md (owner, 2026-12-07), with
§ *The buffer stacks on the rider's own margin*, from slice 9b's driven run.

Raised 2026-11-14 (owner), from runs 1 and 2 of slice 7e. When the room before
a deadline is put to the rider, and when the buffer is named in the report, is
D-68's spare-time rule, which carries that evidence. What is left is the
buffer's shape, and where the buffer is stated.

`DEFAULT_BUFFER_H = 0.75` (src/gpx_to_trip/pacing.py:30) is a flat figure per
day, set by the agent with `propose-stages --buffer-minutes` where the rider
states none (D-57, D-74); run 1 used
1.0 h. A 2-hour day and an 8-hour day get the same contingency.

Its two open questions, the flat shape and where the buffer is stated, moved
to slice 10 § *The rider's margin counted twice* (2026-12-09).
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
  to the cache (D-20); (c) nothing. **Decided (owner, 2026-12-08): (b).**

#### Leftovers of slice 9b's review of the worker documents

- **The override path** (9b's batch F; task 11): the contract's sentence
  letting a worker's own record replace the register's went; the code that
  does it (`worker_review._carried_sources`) was not checked against the
  replays.
- Two of the owner's 2026-12-03 notes on the skill, rows of the table below.

#### Task 11 as it stands (stopped 2026-12-08)

**Why stopped.** The brief's *Stop if*: 29 files do not parse with the current
`WorkerResult`. 28 are saved results of runs of 2026-11-05 to 11-16, of older
shapes (`failed_research`, `runtime_s`, `visit_minutes`); one is
`20261123T200022Z-single-day-alt`'s inbox `research-services-plan-1.json`
(`kind: shop`), whose `-repair-1` file parses.

**Provisional count**, every file read as plain JSON: **some**, 2 of 59
submissions (14 inbox files; 45 saved results of runs with no inbox).

| Run | Worker | File | Shared id | The worker's record against the run's |
|---|---|---|---|---|
| `20261105T093110Z-single-day` | sights | `workers/research-sights-1.json` | `osm-attraction-1` | `conflicting`, with its own claim about the mapped opening hours |
| `20261120T075846Z-single-day-alt` | services | `workers/worker-result-research-services-001.json` | `prefetch-2-2` | tier `official` against `unknown`, hours read for the ride date |

- Each worker's record says something the run's does not; the first is the
  case D-41 names.
- Since the contract's sentence went (`748b51a`, 2026-12-06): one run,
  `20261207T162340Z-single-day`, no shared id in its 3 submissions.
- The trial sets (`tests/fixtures/workers/*`) hold no results: nothing counted.
- Not in the brief: `runs/<run>-results/` holds the submissions of 7 runs from
  before the inbox. Their only hit is the same `prefetch-2-2`, which agrees
  with the brief's saved-result rule for those runs.
- Method, the script being in a session's scratchpad: the register is every
  `places/sources*.json` of the run and the prefetch records its briefs cite,
  from the prefetch each brief's manifest row names; an inbox file counts every
  shared id; a saved result counts one only where its record, nulls dropped,
  equals no register record of that id.

**Decided (owner, 2026-12-08):**

1. A file failing the current model counts, read as plain JSON: all 59 kept,
   28 failing it. Older shapes are records under D-48, and the question is
   whether a worker has ever done this. The stop was the brief's wording:
   *Stop if* meant another storage layout, not an older shape.
2. *Some*: the contract's sentence comes back, task 18, after the second
   replay, since it changes what a worker reads.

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
| SKILL.md § 4 (buffer) | "why is it here?" | text fix, with task 13's buffer line |
| SKILL.md § 6 | "not really true, maybe it's source of planning struggles, something to review" (*where a day's time is spent is yours; how much is the rider's*, D-60) | D-60, reviewed in task 13 |

### The budget warnings

For task 10. `uv run pytest tests/repo/test_doc_budget.py`, 2026-12-07, 22
warnings:

| Kind | Over budget |
|---|---|
| Documents | docs/specification/research.md 1112 lines (budget 924); .claude/skills/plan-trip/SKILL.md 920 (867); testing § 4 304 (203); testing § 5 193 (190); testing § 7 215 (190); docs/development/tools.md 1318 (1211) |
| `D-` entries (budget 70 lines) | D-84 83; D-29 72; D-36 90; D-77 80; D-78 128; D-79 97; D-80 175; D-14 83; D-40 98; D-55 102. Cleared 2026-12-07: each split into lettered entries at its paragraphs, unchanged (D-80a–c, D-78a–b, D-14a, D-36a, D-40a, D-55a, D-77a, D-79a, D-84a), D-29 trimmed by one sentence of history |
| Modules (budget 900 lines) | models/request.py 917; models/research.py 979; models/stops.py 944; report.py 940; request.py 1084; resolve.py 1147 |

## What it deliberately leaves out

- New tools, checks or planning rules beyond tasks 12–19: a finding that
  needs code goes to the slice that builds it.
- Re-deciding V1's scope. 9c follows PLAN.md § V1 scope and records where an
  item no longer fits it; changing it is the owner's.

## Done when

- **Tasks 1–11, the consolidation's form** (PLAN.md § Planning the next
  slice): the load re-measured against 8c's closing figures, each growth
  named with its reason; the suite and the offline replays pass as before.
- **Tasks 12–15 and 18**: each its outcome in the closing run, or the
  reason it did not show; task 12's `--verbose` decided there.
- **The slice as a whole** (owner, 2026-12-08):
  - every task of batches A and B built or closed with its reason, and every
    batch C answer applied where it says;
  - the second replay passed (no scenario differs from task 17's commit but
    as the tasks before it name) before task 12 starts;
  - `uv run pytest` and `uv run ruff check .` pass on the last commit;
  - each budget warning of `tests/repo/test_doc_budget.py` cleared or named
    with the reason it stays, SKILL.md and the specification trimmed by
    content, never by a budget raised;
  - the closing run closed `complete`, task 18's trial recorded beside it,
    and the run reviewed with task 9 (b)'s skill, each new finding placed
    in a slice or a register;
  - this file emptied by docs/documentation.md's rule, its line in
    docs/plan/history.md, and PLAN.md § Next action naming the next slice.

## Not decided

- **Its position**, decided (owner, 2026-11-27): after 9e, 9d and 9b, before
  10 (PLAN.md § Slice order).
- Task 9's main part, a pipeline that builds its own tools: V2,
  docs/plan/future/v2.md § *A pipeline that builds its own tools*. Its first
  part is this slice's: task 9 (a), built in batch A, and task 9 (b), the run
  review skill, in batch B (owner, 2026-12-08).
