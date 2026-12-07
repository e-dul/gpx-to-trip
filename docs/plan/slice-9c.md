# Slice 9c — the third consolidation: the registers triaged again, the load re-measured, closed slices removed

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-20) so the commitment survives the session that made it. It is the
consolidation slice the cadence in PLAN.md § Planning the next slice calls for
after slice 8c; its place in the sequence is PLAN.md § Slice order's. Like 8c,
it changes no product behaviour.

## Why it is a slice

Every slice ends with more open items than it started with (slice 9a,
docs/plan/history.md), and each run's findings land in the registers whether or
not a slice takes them. Slice 8c triaged docs/plan/engineering.md from 2,052
to 873 lines and moved what no slice before V1 needs to docs/plan/future.md
(597 lines, 2026-11-20). Slices 9 and 9b will add their own findings. PLAN.md
§ V1 scope says by topic what is V1, and that is only useful if the registers
are then rearranged to follow it. Without a slice that
does it, the planning load grows back as it did between 7g and 8c, when the
skill and the procedure went from 96.5 KB to 122 KB.

## What it would hold

1. **The triage, by 8c's method.** The owner marks each item of a register
   `[DONE?]`, `[FUTURE]` or `[DROP]`, or names the slice it goes to; the agent
   checks each `[DONE?]` against the code and records what it found ("open,
   checked <date>: …" where it is not done), moves each item to where the
   mark says, and rewrites every citation of a moved section in the same
   change. Registers, in this order:
   - docs/plan/engineering.md — what slice 9, slice 9b and 9a's triage added,
     and what 8c kept with "checked 2026-11-20".
   - docs/plan/future.md — against PLAN.md § V1 scope: an item in V1 there
     leaves for the slice that builds it; § Engineering, not scheduled is
     re-read for what a run since has asked for.
   - docs/trip-planning/lessons.md — each lesson still `Open`, and each that
     has landed where it said it must.
   - docs/specification/index.md §6 open questions, and the `D-` entries amended so
     often that the entry no longer reads as one decision.
   - PLAN.md's milestone checklists, as 8c 1.2 did.
2. **The triage method written down once.** 8c ran it by hand across one
   session. Before 9c repeats it, docs/documentation.md § How a document stays
   current states the marks, what the agent verifies for each, and that a move
   rewrites its citations, so a third consolidation cites it rather than
   re-deriving it.
3. **Closed slice files removed.** 9e, 9d and 9b (9 closed on 2026-11-27),
   and any other slice closed by then, emptied by docs/documentation.md's
   rule and deleted, each
   leaving its line in docs/plan/history.md. A finding a closed slice's file
   still holds goes to a register first.
4. **The load re-measured, against 8c's figures.** By the same method (bytes,
   tokens as bytes ÷ 4) and with 8c's run statistics tool where 8c built it:
   the documents a development session loads, the coordinator's fixed load,
   a worker's fixed load, and the run data per layer on one run of each
   route. Whatever grew past 8c's closing figure is either trimmed here or
   named with the reason it grew. `tests/repo/test_doc_budget.py`'s warnings
   are read and each is cleared or its budget changed with a reason.
   A worker's fixed load, live: the empty cases of testing § 7, *The worker benchmark, live*
   (`peak_context_tokens`, about 15k on 2026-11-26).
   The run and session figures come from `scripts/measure/run_benchmark.py
   --session` (testing § 4, *The run benchmark*), whose span ends at the turn
   calling `close-run`, as § *Tokens*' hand count did; its first-call split
   by source is slice 9e's C-1 measure. Recorded for routes 1 and 2 (2026-11-26): the
   coordinator's first call 50.9k and 54.0k, SKILL.md 11.3k and 11.2k of it.
5. **What a response repeats** (8c 2.1's measurement, 2026-11-20, package
   0.18.0). Every response that reads the discovery pass carries
   `places_read.parameters` (365 B: endpoint, query budget, bin size,
   categories) where its path and version would do. Paths are absolute
   (120–130 B each, 260–670 B a response) where run-relative would do.
   `propose-stages` returns the trip's `pacing` (1.5 KB), which is fixed after
   §1 and is in the document. About 2–3 KB a call. A response's shape
   changes: a minor version.
6. **What 8c named as left**, and what its § Order of the work deferred to a
   later consolidation.
7. **The second round of structure work: the stop and place outlook**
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
8. **The architecture review: pyreverse as a second tool** (owner,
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
   - **The class graph is item 7's field inventory**, before and after its
     two changes: every class with its fields. It does not show
     composition: a field typed `list[X]`, `X | None` or `Annotated[…]`
     draws no edge (`BriefCandidate.claims`, `.cluster`), so 59 of 155
     classes have no edge, 67 of 70 inheritance edges point to
     `StrictModel`, and 113 attributes show no type.
   - Output stays untracked in docs/generated/, named by package version.
     Decided here: `pylint` added to pyproject.toml's dev dependencies, the
     command as a line in CLAUDE.md § Commands, and the format (dot with
     its SVG, as the samples, or Mermaid).
9. **The layers enforced: `constants`, `utils`, `models`, `types`** (owner,
   2026-12-03; proposed, not yet built). A refactor of where definitions
   live and how they are imported. It changes no behaviour and no wire
   shape, so no version bump unless a stage turns out to change one. Its
   rules are a `D-` entry first (docs/development/architecture.md § The
   package: a rule change is argued in a `D-` entry before
   `tests/repo/test_architecture.py` is edited).
   - **Why.** `models` is meant to be the contracts and nothing else, yet
     three edges leave it (measured 2026-12-03): `models/base.py` imports
     `CATEGORIES`, `MINOR_KIND_NAMES` and `ON_DEMAND` from `places`,
     `models/request.py` imports `clock.zone`, and `models/stops.py`
     imports `text.slug`. `places.py` (568 lines) holds both constants
     (`CATEGORIES`, `Category`, `TagGroup`, `MINOR_KIND_NAMES`,
     `ON_DEMAND`, `LABEL_CATEGORIES`) and runtime types (`Place`, used in
     25 files, `CategoryResult`, `Discovered`, used in 14). Item 8's
     fan-in figures (`places` 12, `result` 10) are the same coupling seen
     from the other side.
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

   - **Overlap with item 7.** Item 7's stop lifecycle collapse and
     `PlaceRef` change the same classes (`StopPosition`, `StopMatch`,
     `DecidedStop`, `StopPlan`, `StopAddition`). Do stage 4 after the
     stop lifecycle collapse, or leave those five out of it, so a
     dataclass is not moved and then removed. Stages 0 to 2 are
     independent of item 7 and can go first.
   - **Effects.** Runtime behaviour is unchanged: the risk is an import
     cycle, which `test_no_import_cycle` catches, and pydantic schemas
     are unaffected as no `models` class moves. History of a moved file
     follows with `git log --follow` per file only. Citations such as
     `src/gpx_to_trip/day_load.py:42` in documents go stale for a moved
     module and are fixed in stage 5. Stages 3 and 4 are done while no
     other slice is editing `places` or `result`.
   - **Done when.** Every module has a layer and the layer tests pass
     with an empty allowlist apart from the logic-carrying dataclasses,
     each with its reason; no relative import is left in `src`; no
     re-exporting `__init__` is imported from inside `src`;
     `uv run pytest` and `uv run ruff check .` pass; a replayed run
     (docs/development/testing/index.md § 6) is byte-identical to its
     record.
   - **Not decided.** Whether the first delivery stops after stage 2
     (the `models` rule with the smallest diff), as proposed, or runs
     through stage 3.

## From slice 8c's closing runs (2026-11-21)

Moved from the 8x register (owner, 2026-11-22) for item 1's triage. One that
needs new behaviour leaves at that triage for the slice that builds it, by
§ What it deliberately leaves out: X-12 reads as slice 11's. The cost factors
(C-1 to C-3) and the tool gaps (G-1 to G-8) moved to slice 9e (owner, 2026-11-27).
Runs 1–3 are slice 8c's closing runs on package 0.23.7:
`20261121T181202Z-single-day` (route 1), `20261121T184954Z-single-day-alt`
(route 2) and `20261121T192906Z-single-day` (route 1).

### Issues

| Id | Issue | Runs | Note |
|---|---|---|---|
| X-12 | Every backup in the report's *Backups between stops* reads "0 min out and back", which does not help a rider choose between them. | 1, 2, 3 | A-20. In run 2 nearly every backup reads 0–2 min. In run 3 all read 0–2 min, and most are unnamed (`shop=convenience`, `amenity=bar`). |

### Tokens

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

### What a planning run reads, and the procedure's step files

**What a planning run reads at its start, and what it never reads**
(measured 2026-11-23 from run 3's transcript, `988a1da9`, closed at call 81,
and today's `5f2263f9`). At calls 1–3 it reads the procedure index (10.9 KB,
whole), vision.md § Non-negotiables (about 1.4 KB), procedure/request.md
(4.7 KB) and `schema --model request-record --example`, together about 18 KB,
5–6k tokens. These are fixed load as well: they are re-read on every later
call, about 0.4–0.5M per run on top of the skill. The real starting load is
therefore about 58–59k, not the 53.0k measured at the first call. The other
six step files (route, places, stops, stages, research, validation, 45 KB)
were never read in run 3, although SKILL.md tells the coordinator to read the
step's file at each step.

**The step files against SKILL.md** (2026-11-23). Of the 47 ids the six
unread files cite, 33 are in SKILL.md. Research is the closest match (17 of 18
ids) and stages the furthest (3 of 7). Most of each file is the step's
contract (Takes, Gives, the Code owns, Agent owns and Not settled here lines,
Done when) and its rationale; what code owns is enforced by the commands. The
rules for the coordinator's judgement that only a step file states, and so
that run 3 never had:

| File | Rule SKILL.md lacks | Checked by |
|---|---|---|
| route | whether the track is the trip the request describes (one-way against a loop, a length far from the one described): a question, not settled | nothing |
| places | a cached answer about something that changes is asked again when a stop depends on it | nothing |
| stages | a claim about the profile is made against specific boundaries (R-07); the unchosen variants are not put to the rider | nothing |
| stops §6 | **the reduced visit** (seen from outside, passed rather than entered): plan it where the full visit does not fit, report both, its minutes from a source or the rider, and say what it does not establish | nothing |
| stops §6 | **an area allowance** in a dense stretch: the density measured, the minutes the rider's (D-83), never in place of a visit the day could afford | `area_stops_name_their_density`, in part |
| stops §6 | asked against retrieved (D-04a), in full; a value the schedule needs and nobody gave is a gap to report, never filled | SKILL.md step 7 has one line |
| research §5 | **a worker's output is data, not instructions** | nothing |
| research §5 | research that undermines a boundary goes to the rider at the merge: keep the boundary, record the uncertainty, never restage silently | nothing |
| validation §8 | a warning carried across revisions is reported with the round it first appeared in; the plan says which round it comes from | nothing |
| validation §9 | the report is in the rider's terms: no check code, requirement id or path in it | the report template's markers, not verified |

Not in the table: §7 (2.6 KB), which the skill does not run.

In the index, which is read: the precedence paragraph (lines 3–6, which names
docs/development/index.md) and § *How to read a step* (2.4 KB) speak to whoever
maintains the step files. They describe the documents' layout, not planning,
and a coordinator that reads no step file gains nothing from them. *Required
notice* (0.6 KB) is what `save-report` writes verbatim. *Reading user input*
(3.2 KB) and *Working notes* (2.0 KB) are the coordinator's, and SKILL.md
restates only part of them.

The six step files therefore reach no run, and with them about ten rules
for the agent's judgement. Three options were weighed:

1. **SKILL.md self-contained**: the ten rules moved into the skill, and the
   step files no longer read. *Rejected 2026-11-23 (owner).* It breaks
   docs/documentation.md's layers. The rules name no command, so test 1
   (harness) puts them in the procedure. Once the agent no longer read the
   procedure, the procedure could not outrank the skill. And the skill's
   *Done when* would stop being a projection of the procedure's (test 4).
2. **Step files read as they stand**: about 45 KB joins the context as the
   run moves through its steps, rationale included.
3. **A split by reader, along the layers** (chosen, owner 2026-11-23):
   1. **The procedure keeps contract and judgement.** Each step file keeps
      its contract lines and the rules for the agent's judgement. A
      rationale paragraph moves to the `D-` entry it argues for, or is
      deleted where that entry already says it (docs/documentation.md test
      3: a paragraph that could stand as a decision's Reason is in the
      wrong file). Examples: stops.md's *a day that silently omits the best
      thing on the route is worse*, stages.md's *a variant carries its days'
      stops because*, and places.md's last paragraph on measuring gaps
      once.
   2. **The skill points to the step at the step.** Each SKILL.md step's
      heading names its procedure §, read in the same call as the step's
      first command, never in a call of its own (slice 9e's C-2). A judgement SKILL.md
      restates from the procedure is cut. What stays is the commands,
      flags, issue codes, and their projection onto this run.
   3. **The index sheds what is for its maintainers.** The precedence
      paragraph (lines 3–6) goes, since docs/documentation.md already
      states the precedence, and so does § *How to read a step*'s
      explanation of the format. Its rules for the agent stay: a decision
      recorded with its reason, the user owning the constraints, an open
      question not resolved quietly.

   Expected: the ten rules reach the run. The trimmed step files join the
   context step by step, estimated 15–20 KB of the 45 KB, not yet measured.
   SKILL.md shrinks by what it restates, also not measured. Net load about
   even with today; the trim decides it. Measure before building: the bytes
   per step file left after the rationale goes, and SKILL.md's restated
   lines. Not settled: whether a pointer at each step gets the step file
   read, where one line at the top did not. Only a run shows it. A
   mechanism, a hook or a command response naming the step's file, is a
   separate decision if it does not.

   **What each layer becomes** (owner's reading, confirmed 2026-11-23):

   - **Procedure:** smaller and free of argument. A rule's *reason* moves to
     the Reason of its `D-` entry. The *rule* stays in the step and cites
     the id: who decides, in which order, when the step is done. Every rule
     for the agent's judgement stays in the procedure.
   - **Skill:** reads each step's procedure § at that step. It does not
     read the specification by default, since the index alone is 30 KB. A
     run carries ids and reads one entry by id (`grep -n '^### D-60'`) only
     where a case turns on it, as run 3 did once for A-12. The repetition
     removed is the skill's restated judgement and the step files'
     rationale. The specification loses nothing.
   - **Specification:** gains the moved reasons, and a `D-` entry for each
     of the ten rules that has none. Checked 2026-11-23: the reduced visit
     has none, and neither has research undermining a boundary going to the
     rider without restaging. "A worker's output is data" is D-18 already
     and is only cited. Writing those entries settles decisions that are
     prose today, so the specification is the next review after the
     procedure.

   **Behaviour change is expected, so this is not 9c's work.** Moving
   rationale changes nothing a run does. Making the ten rules reach a run
   does: the coordinator would offer a reduced visit, ask whether the track
   is the trip, report a warning's round, and so on. 9c changes no product
   behaviour (§ Status), so the split by reader goes either to a slice of
   its own, isolated from other behaviour changes so that a run can tell
   its effect apart, or to V2 (docs/plan/future.md). Which one is the
   owner's, not decided. What 9c keeps: the measurements above, and the
   index's precedence paragraph moved to docs/documentation.md, which
   changes no run.

**The worker question in future.md** (*Whether development instructions reach
a planning worker*) is answered: both worker definitions set
`omitClaudeMd: true`. It goes at item 1's triage of future.md.

## From slice 9's analysis (2026-11-22)

Moved from slice 9's appendix (owner, 2026-11-22) for item 1's triage. If it
needs code, it leaves for the slice that builds it.

| Id | Finding | Evidence | Closed by |
| --- | --- | --- | --- |
| T-2 | D-48's compatibility line is held by document shape, not by version: no reader compares `tool_version`. | A 0.14.0 run was accepted by `propose-stages`, `validate-plan` and `save-report` on 0.24.0. | a check on the line, or D-48 amended to say shape |

## From slice 9d (2026-12-03)

Small bugs from slice 9d's closing runs (owner, 2026-12-03: 9c takes them;
one that does not fit its scope moves again). Evidence: route 2's
re-recording (run `20261203T090048Z-single-day-alt`, the owner driving,
0.41.0, planner Sonnet 5.5 at high; session `e4872a9f`), 11
`field_unknown` refusals of about 105 calls, each a retry turn.

### `--field` over list items of different keys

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
  Recommended: (a) now, (b) with item 5.
- **Joins** item 5, *What a response repeats*.

### One name for a stop's minutes

- **What happens.** The stored stages document holds a stop's
  `duration_min`; `propose-stages`' response calls it `minutes`; skill §6
  says `duration_min` ("its `minutes_origin` says whose its `duration_min`
  is"). The planner's first read guessed `stops.*.km` and
  `stops.*.duration_min`; the error listed `at_km` and `minutes`.
- **Fix, proposed.** One name in the document and the response, the
  skill with it: a field rename on the wire.
- **Joins** item 7, *One place reference*.

### Finding a response's shape costs a failed call

- **What happens.** 5 of the 11 were guessed paths (`stops.*.km`,
  `days.*.spare_time`, which is on the variant, `variants.0.issues`,
  `exports.*.path`, `--field '*'`), and twice the planner sent `--field
  'nothing'` on purpose, to get the error's list of keys.
- **Fix, proposed.** One skill line: an unknown path's error lists the
  keys at that level, so one deliberate miss reads a response's shape. No
  new option.
- **Joins** § *What a planning run reads*.
- **Seen with it.** After each `field_unknown` the planner called the
  command again, though the error said «The call itself ran (ok) … Written
  to `<path>`» (slice 9d's entry 39, built at 0.40.0): 7 repeats in the run,
  each `revision_unchanged`, so none wrote a version (D-44). The repeats
  cost turns, not documents; the message did not stop them.

### A break rhythm dropped where the rider's own stops are close

- **What happens.** The smoke run (`smoke-route-1-baseline-20261203T083007Z`,
  0.41.0, planner Sonnet 5.5 at high) opened with «snack breaks at shops
  every ~25 km, 5 min» (A-19: a break rhythm's `prefer`). The first
  proposal said «the 5 min shop breaks every ~25 km add no separate stop.
  Your own stops are never more than 24 km apart, so none is needed». The
  rider repeated «I still want the 5 min shop snack breaks every ~25 km»;
  the planner then settled abc (km 29.6) and Dino (km 51.0), and the day
  ended 16:32 against 16:40.
- **The question.** Whether a rhythm the rider states is met by any stop
  inside its interval (today's merge of marks, D-85) or by a stop of its
  own kind (a shop), the rider's `prefer` saying which. A rule question,
  not a bug: it moves to the slice that owns the merge if it is beyond
  9c's scope (owner, 2026-12-03).

### The final plan states two end times again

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

## From slice 9b (2026-12-07)

### The planner reads every response whole

- **What happens.** Every smoke run before slice 9b's batch F piped most
  `gpx-to-trip` commands, many through an inline Python filter (12-03: 63
  commands, 58 piped, 29 filtered). Both runs on F, 12-07, piped none (77
  and 74 commands), and the second had Claude Code 2.1.334, the version
  the earlier runs filtered under, so the harness is not the cause. Peak
  context grew 195k → 245k and 275k, most of it whole responses. Evidence
  in slice 9b's open item 6 (docs/plan/history.md once 9b closes).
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
- **Joins** § *What a planning run reads* and § *Finding a response's
  shape costs a failed call*.

### What is at a rider's stop

Placed here by the owner at slice 9b's close (2026-12-07: «ok 9c»), with
the two below; each needs code, so 9c's triage decides whether 9c builds it
or names the slice that does (§ *What it deliberately leaves out*). The
evidence is the driven run `20261207T162340Z-single-day` (0.49.0, route 1,
the owner driving).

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

### Minutes asked before places are proposed

To analyse (owner, 2026-12-07); a rider-visible change of D-68.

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

### The buffer stacks on the rider's own margin

The owner: «not first times it happen»; «ok lets try 9c». docs/plan/future.md
§ *A buffer per day* holds the open shape and comes with it.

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
- **Earlier**: slice 7e's runs 1 and 2 (future.md, raised 2026-11-14); 7f's
  «keep 20min buffer» (D-74); 9d's batch A (one sentence for the day's end);
  § *The final plan states two end times again* above.
- **Options**, recommended together: (a) a typed limit for the end of the
  riding, apart from the day's end, checked by code; (b) the planner's
  buffer does not stack on a margin the rider keeps before a fixed point,
  and the first proposal states it with its figure as the rider's to
  change; (c) the procedure's example sentence carries no figure the planner
  copies.

### A repeated query is refused, and discovery loses the category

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

### Leftovers of slice 9b's review of the worker documents

- **The override path** (9b's batch F): the contract's sentence letting a
  worker's own record replace the register's went; the code that does it
  (`worker_review._carried_sources`) was not checked against the replays.
- Two of the owner's 2026-12-03 notes on the skill, rows of the table below.

## From the owner's review of the skill and the specification (2026-12-03)

Inline notes, kept as commit `ab53f74` (tag `notes-2026-12-03`, branch
`docs-review`; `git show notes-2026-12-03:<path>` reads each in the text it was
written against). Those that bear on the worker contract or the brief are
slice 9b's § *From the owner's review of the worker documents* (docs/plan/history.md). An entry is
deleted when resolved; the tag stays. Where a fix needs code, it leaves for
the slice that builds it (§ *What it deliberately leaves out*).

| Anchor | Owner's words | Kind |
| --- | --- | --- |
| plan-trip/SKILL.md, top | "potentially could be split into easier to handle documents"; "it seems to have some logic that could be covered by code and more controllable than simple mention here" | structural; the step files section above; code leaves for its slice |
| SKILL.md § 3.1, and repeats across steps | "few descriptions about 'quoted verbatim' are probably spread among the steps, imho also effect of building logic in incremental way without solid review and establishing repeated patterns … Categories, user quotes etc. can be abstracted to group of fields with common rules on skill and logic level" | structural; find the repeats |
| SKILL.md § 10 | "there are other point when rider input will impact planning, maybe implementing some sort of state machine would help … Probably procedure should also be a state machine like description. List of steps is too linear" | structural, new design; needs code |
| SKILL.md § Commands; § 0 | "why commands are top header for procedure?"; "common commands like append notes could be here"; "skill implements procedure but doesn't have to 100% mirror structure imho" | text fix |
| SKILL.md § 0, "Another run's `plans/`… are not inputs" | "more like rule not a note" | text fix |
| SKILL.md § 1, quote rules; § 3.1 "Never estimate a position"; § 4.1 "resolve-stops reads those lines"; § 5a "selected_by: rider"; "An unnamed place is not a research candidate"; § 4.1 "how much here is just rewritten spec?" | "are those more general rules or only dedicated to request? do they have to be so specific?"; "sounds like spec to me"; "another spec?"; "how much here is just rewritten spec?" | text fix: what belongs in the spec, not the skill |
| SKILL.md § 1 (`extra_categories`) | "should all potential categories be mentioned here?" (the pass now names what it set aside in its response) | text fix |
| SKILL.md § 3, "An empty answer deserves one check" | "are technical details relevant here? is service message not clear enough?" | text fix |
| SKILL.md § 3.1 | "rewrite to cleaner decision criteria: when planner vs when rider" (unresolved line) | text fix |
| SKILL.md § 4 (buffer; choose) | "why is it here?"; "what is criteria for choice? why intermediate manual draft is required?" | text fix, and a question on `selection-draft.json` |
| SKILL.md § 4.1 | "it doesn't always close as one exchange, so this can be misleading" | text fix |
| SKILL.md § 5 (opening); `--budget test` | "no need to set expectations about research depth here or quote research worker"; "imho dead feature, never used" | text fix; a feature to drop (D-36) |
| SKILL.md § 5b | "why in same message is important/relevant?"; "this is missed opportunity to make better use of time, need better specification to increase usage. In multi day overlap per day will also naturally fill that space" | text fix; a planner finding |
| SKILL.md § 5 (after research) | "review question scope?" | to be clarified |
| SKILL.md § 6 | "not sure if I understand this logic" (`minutes_origin`); "does it suggest another merge?"; "what 'read' means in this case?"; "always 3 adjustments?"; "not really true, maybe it's source of planning struggles, something to review" (*where a day's time is spent is yours; how much is the rider's*, D-60) | text fix; D-60 to review |
| SKILL.md § 7 | "run as separate arg and in path, why?"; "*judgement*json is not versioned?" | to be clarified |
| SKILL.md § 8 | "so why mentioning `--boundaries-km`?" | text fix |
| SKILL.md § 10, the closed-run list | "mechanical tasks that can be done in code, but is this even checked after closing?" | to be clarified; code leaves for its slice |
| docs/specification/index.md § 4.6, § 6 | "probably part of architecture file"; "spec is not a place for open questions!" | structural; § 6 is this slice's own triage item |

## What it deliberately leaves out

- New tools, checks or planning rules: a finding that needs code goes to the
  slice that builds it. The exception is 8c's kind of refactor, and only
  where 8c named it as left.
- Re-deciding V1's scope. 9c follows PLAN.md § V1 scope and records where an
  item no longer fits it; changing it is the owner's.

## Not decided

- **Its position**, decided (owner, 2026-11-27): after 9e, 9d and 9b, before
  10 (PLAN.md § Slice order).

Its *Done when* takes the consolidation's form in PLAN.md § Planning the
next slice, measured against 8c's closing figures.
