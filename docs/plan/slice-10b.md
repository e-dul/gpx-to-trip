# Slice 10b — the fourth consolidation: the package's structure

**Status: batches 0 to 3 built (2.4's two Opus tasks 2026-12-18, 0.69.2);
§ *Not decided*'s claim `value` decided (2026-12-18); 4.2 built (2026-12-18),
its three quoted place names and two merge candidates kept as they are
(owner, 2026-12-18);
batch 4's 4.1 built (2026-12-18, `4739440`), 4.3 built (2026-12-18, below);
5.2 checked, no bump left, and 5.3 measured (2026-12-18); 5.1 settled, nothing left to
design (2026-12-18); the rest of batches 4 and 5 designed (owner,
2026-12-17).**
**To pick up:** 5.4, begun 2026-12-18: PLAN.md and the appendix's rows
moved; left, in order: the owner commits this text, history.md's row names
that commit, the owner approves the final state, this file is deleted. Batches 2 and 3 moved modules: a path in a
design below may be the old one (`stage_proposal` is `stage/proposal`,
`stops` is `stops/placement`, `request` is `request/draft`, `worker_review`
is `worker/review`).
Each batch's design is under its batch, by heading: batches 0, 1 and 3
approved as drafted; 2 with the owner's answers (its *Decisions*); 4 with
4.2 redesigned on the owner's review and *Decisions* 1 to 3 taken; 5
drafted, no decision in it.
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
| 1 models | validators as field types; policy out of `models/research`, into `constants/research`; `models/__init__` exports `MODELS` only; repeated literals checked by their context, the two stop-line fields named | a validator left is a rule across fields, a field's own message, or normalising input; replay unchanged |
| 2 core | the layer allowlist replaced by a rule, the stop classes first (their one shape moved to 12a); date and time in one place; the `DaySchedules` patterns; the families of three or more as subpackages; the manifest's file list built at `close-run` only | no public dataclass in a core module but a file module's, and no allowlist; replay unchanged; gains as `--repeat` medians |
| 3 CLI and size | business logic out of the CLI, in the table's order; then the modules still over the size budget split | each `cli/` module holds parsing, the run's reads and writes, the response; no `src/` module over its budget |
| 4 documents | the rewrite coverage check (built first); the register triage; the specification in one structure, checked without the owner; the `dev` design reference | each register's marks resolved; the specification's four checks pass, measured against batch 0's distribution |
| 5 close | the day-split search designed or moved to 12a; versions; the load re-measured against 9c and the baseline; history.md | no document differs in a replay but the differences named; the suite passes; each growth named with its reason |

**Which model builds what** (owner, 2026-12-17, on the agent's judgement
from the designs, not a measurement): Sonnet at high effort by default;
Opus at medium effort where a mistake would pass the slice's checks:

- **4.2, the specification's rewrite:** the pilot and every entry named in
  four or more of history.md's rows, which list what each slice produced,
  amended or rested on (D-68 and D-71 six, D-55, D-60, D-64 and D-80 five,
  D-48, D-65, D-67 and D-76 four). Restating an amended entry as one rule means judging
  which paragraph still holds, at times from the code; a wrong reading is a
  clean, well-structured wrong rule, which the coverage check (text kept)
  and the independent comparison (text against text) do not see. The other
  entries on Sonnet once the pilot's comparison reports prove reliable.
- **2.4, the search's cache by the day's terms and the per-day fit:** the
  key must hold every input `day_stops.evaluate` reads (start time, limits,
  spare time taken, the day's pacing); a missing one reuses a wrong day
  silently, caught only by a replay whose days differ in terms.
- **5.1, the search's design, if it is still needed:** design, not a build.

Every task that claims a speed gain (2.4, 2.5, 5.3) reads `--repeat 3`
medians against batch 0's noise, never one pass, whichever model runs it.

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
  imports a moved name back into the source where the source still reads
  it; it refuses a move whose destination would need a name the source
  keeps, which `--import-back` allows unless the source also reads a moved
  name (a cycle) (corrected 2026-12-17 from the transcript, § *0.1*),
  `--into` joins an existing module (refused without it: slice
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

### Batch 0's design (2026-12-17)

Drafted 2026-12-17 at 0.67.2 (`64ea9ea`). Each choice marked *recommended* is
open to the owner's change and is otherwise built as written. No task changes
`src/`, so the package version stays; the tools are development scripts and
tests (assumption, as for 9c's scripts).

Order: 0.1 first, because batch 1 needs it; 0.5 last, because it uses 0.2
and 0.3 and is measured before any `src/` change. The owner approved the
recommendations (2026-12-17) and simplified 0.3's limits.

#### 0.1 The move script restored

- **Rule:** `scripts/repo/move_definitions.py` is the text at `84eb1ba^` with
  task 19's two changes, kept as a tool and no longer "temporary"; its test
  `tests/scripts/test_move_definitions.py` comes back with it.
- **Where task 19's changes are:** in no commit. That session (transcript
  `c3ab8cc5…`, 2026-12-09 08:30 and 08:36) copied the deleted script to its
  scratchpad and patched it there twice; both patches are in the transcript
  in full and are applied again here:
  - `--import-back`: the destination may import what the source keeps; the
    move is refused if the source would also still read a moved name (a
    cycle).
  - `--into`: the destination must exist with it and must not without it.
- **The slice's description above corrected:** the source importing a moved
  name back is the script's default, not a refusal. What it refuses without
  `--import-back` is the other direction, the destination needing a name the
  source keeps.
- **What it still does not do, left to batch 2 if a family becomes a
  subpackage:** move a whole module. Imports in `src/` are absolute
  (`test_architecture.py` forbids relative ones), 838 of them naming a
  definition (`from gpx_to_trip.x import name`), which it rewrites; 11 in
  `src/` import a module itself (`from gpx_to_trip import hours, survey`,
  also `research_merge`, `settlements`), and tests and scripts 22 more
  (10 `overpass`, 8 `prefetch`), with 7
  `monkeypatch.setattr("gpx_to_trip.…")` strings: those it lists and does
  not rewrite (counted 2026-12-17; corrected the same day from "every import
  in `src/` names a definition"). A module move is added
  when batch 2 decides on subpackages, not before.
- **Done when:** the restored test (9 cases at `84eb1ba^`) and new cases for
  `--into` (refused either way) and `--import-back` (allowed, and refused as a
  cycle) pass; a `--dry-run` of one move named for batch 1 prints its plan.

#### 0.2 The dependency table and the definition map, in `state_summary.py`

- **Rule:** `scripts/repo/state_summary.py` already parses the package's
  import graph and line counts for its snapshot; the table is its module
  table with fan-in and fan-out added, not a third parser beside it and
  `test_architecture.py`'s.
- **Premise checked (2026-12-17):** its parser gives this file's figures:
  fan-out `cli.stages` 25 (980 lines), `cli.support` 24, `day_stops` 23,
  `variants` 22; fan-in `types.result` 56, `types.places` 34. `models.stops`
  is 28, not 29: it leaves `models/__init__.py` out. It also lists `cli.app`
  at 22, which the figures above left out: the dispatcher, whose fan-out is
  its job, so it is read past, not split.
- **The two parsers stay apart:** a script does not import from `tests/`,
  and the test's graph counts `__init__` modules where the snapshot does not.
  The difference is one count per package and is named in the script's
  docstring.
- **Shape, recommended:**
  - the snapshot's module table (`docs/generated/state.md`, untracked) gains
    *Fan-in* and *Fan-out* columns, its order unchanged;
  - `--modules` prints the same rows to stdout, sorted by fan-out then lines,
    and writes nothing: the view the splits of batches 2 and 3 are chosen
    from;
  - `--definitions MODULE` prints the definition map: each top-level
    definition with its line, its length and the module's own definitions it
    uses, and writes nothing. Task 19's 13-line scratch (same transcript,
    08:25) is its first form; the module is named as `variants` or
    `cli/stages.py`, as the move script reads it.
  - Not built: who outside the module imports each definition (the move
    script's dry run shows it per move), and a graph drawing (pyreverse,
    dropped).
- **Done when:** `state_summary.py --modules` and `--definitions variants`
  run; a new `tests/scripts/test_state_summary.py` checks fan-in and fan-out
  and a definition's uses on a package built in `tmp_path` (the script has no
  test today).

#### 0.3 File limits by directory, and the size distribution, in `test_doc_budget.py`

**File limits by directory** (owner, 2026-12-17: `KEY_DOCUMENT_LINES` at most
10 entries, a few directories sharing a limit).

- **Rule:** one table, `FILE_LINES`, maps a glob to the lines any one file
  it matches may hold; a file over its limit is a warning. It replaces
  `KEY_DOCUMENT_LINES` (34 files, each at its size when it was split, plus
  `KEY_DOCUMENT_ALLOWANCE`'s 200 lines), `SLICE_LINES` and `MODULE_LINES`.
  The item budgets stay as they are: a `D-` entry 75 lines, a `cli/` handler
  120, PLAN.md § Orientation 120, a slice citing one other slice.
- **Why:** the per-file figures went stale. On 2026-12-17 engineering.md is
  380 lines against its 1839, tools.md 333 against 1061, PLAN.md 368 against
  812, so those can grow by hundreds of lines before they warn, while
  `docs/development/testing/` files grew from 26–79 lines to 192–282 with no
  warning because their figures were re-taken; and a new file (procedure's
  `user-input.md`, the `workflow/` drawings) has no figure at all.
- **The table, recommended** (tracked files, 2026-12-17; over = warns today):

  | Glob | Lines per file | Files | Largest | Over |
  |---|---:|---:|---|---|
  | `docs/specification/*.md` | 800 | 10 | research.md 1155 | research.md, stops.md 970 |
  | `docs/trip-planning/**/*.md` (procedure, worker contract) | 300 | 14 | procedure/research.md 283 | — |
  | `docs/development/**/*.md` | 500 | 18 | workflow/skill.md 473 | — |
  | `docs/plan/**/*.md` (slices, registers, future/) | 2000 | 12 | future/v2.md 2027 | future/v2.md |
  | `.claude/**/*.md` (skills, agents) | 900 | 8 | plan-trip/SKILL.md 1178 | SKILL.md |
  | `*.md` (repository root) | 400 | 5 | PLAN.md 368 | — |
  | `docs/*.md` | 400 | 2 | documentation.md 166 | — |
  | `src/gpx_to_trip/**/*.py` | 800 | 125 | cli/stages.py 980 | the six modules of batch 3 |

  Eight entries, every tracked document covered (checked: none left out).
- **What the warnings become:** the specification's two largest files stay
  (batch 4's cleanup); `stages.md` (635 of its old 616) no longer warns, being
  well under a file's 800; `SKILL.md` stays, until slice 11a (§ *Dropped or
  moved*); `future/v2.md` is new, read in batch 4's triage of `future/`. 500
  for `docs/development/` keeps the two `workflow/` drawings (473 and 411)
  quiet; at 400 they would warn, and no item asks to cut them.
- **What is given up:** a small file growing inside its directory's limit
  (a testing file from 26 to 280 lines) no longer warns. The distribution
  below, compared at each consolidation, is where that growth shows.

**The size distribution.**

- **Rule:** one line per `FILE_LINES` entry, and one for specification
  entries and one for `cli/` handlers: how many, total lines, median, 90th
  percentile, the largest by name, and how many are over their limit. Ten
  lines, the kinds being the limits' own, so there is no second list to keep;
  skill sections are dropped (the skill is outside this slice).
- **How it is shown:** a warning category of its own, `BudgetDistribution` in
  `tests/helpers/reported.py`, one warning per line, filtered out by default
  in `pyproject.toml` and shown with `uv run pytest
  tests/repo/test_doc_budget.py -W
  default::helpers.reported.BudgetDistribution -rw`. The suite's output keeps
  only the items over their limit; the distribution is read at a
  consolidation. *Rejected:* always shown (ten lines in every run for a figure
  read twice a slice); a separate script (it would repeat the entry-splitting
  rules, which then drift).
- **Done when:** the files of the table's *Over* column, the `D-` entries
  and handlers over budget, and nothing else, warn; the command above prints
  the ten lines; tests check a glob's limit on `tmp_path` files and the
  distribution's figures on a small text (`decision_overruns`' entry
  splitting reused, so an entry is counted the same way in both).

#### 0.4 The planner's calls in time order, in `transcript_stats.py`

- **Rule:** `--calls` prints every call of the kept span, one row each, in
  the order they started: seconds from the span's first record, duration, the
  agent (coordinator, or the worker's name), the class, the summary the
  script already keeps (command or path), result bytes, and refused or
  failed. The workers' calls interleave with the coordinator's, which is what
  the review rebuilt by hand.
- **What changes inside:** `Call` keeps a start offset beside its `seconds`;
  the rest is read already. Offsets only, never clock time, as the rider's
  timeline does; summaries are those the largest-results list already prints.
- **Done when:** `--calls` (and `--calls --json`) on the transcript of
  `20261214T082706Z-multi-day-alt` lists the calls in start order with the
  workers inside their windows; `tests/scripts/test_transcript_stats.py` gains
  a case on its fixture transcript.

#### 0.5 The baseline

Measured at the slice's first commit, before any `src/` change; recorded here
as a table, as 9c's § *The load in 9c* was, its rows reused so batch 5 reads
one against the other.

- **The replay:** `replay_versions.py --repeat 3` with the tree clean, which
  replays the same version on both sides. It records each scenario's median
  time and, from the two identical sides, the drift between them: the noise
  a later gain must exceed.
- **The offline load, by 9c's method** (bytes ÷ 1000, `wc -c`): SKILL.md +
  procedure/; research-worker.md; the development session's default load
  (PLAN.md § Orientation, this file's head, AGENTS.md and CLAUDE.md, the dev
  skill and its two files, MEMORY.md); the budget warnings (7 on 2026-12-17,
  under the old figures; counted again under 0.3's limits) and 0.3's
  distribution; 0.2's summary (modules, lines, the 70 root modules,
  the largest fan-out and fan-in).
- **The transcript rows, recommended:** measured once now, carried to batch
  5 unchanged and labelled so. This slice changes nothing the planner or a
  worker reads (§ *What it deliberately leaves out*), so a live closing run
  could only show model variance, and the growth since 9c is slices 10's and
  10a's, measured on runs that exist: route 1's last single-day run
  (`20261209T160114Z-single-day`, 9c's closing column) and the latest
  multi-day run (`20261215T133834Z-multi-day`, a new row group with no 9c
  figure). Each with its model and effort, as 9c asked of a later
  comparison. *Rejected:* a driven closing run, which costs money and
  measures nothing this slice moved.
- **Done when:** the table is in this file under § *The baseline*, each row
  with its 9c figure and the difference, each growth marked **grew** (its
  reason is batch 5's).

### The baseline

Measured 2026-12-17 at `f1b442c` (package 0.67.2), before any change of the
slice. Documents in KB as bytes ÷ 1000; tokens are the transcripts', none
estimated.

**The replay**, `replay_versions.py --repeat 3` on a clean tree: 14 scenarios,
all held on both sides, no document differs. The tool gives medians per
command and for the whole replay, not per scenario. Both sides ran the same
code, so the last column is the noise a gain must exceed.

| Median of 3 | First side | Second side | Drift |
|---|---:|---:|---:|
| Whole replay, wall | 44.3 s (39.6–44.5) | 45.6 s (45.0–53.7) | +1.3 s, +3%; the six passes 39.6–53.7 |
| `propose-stages` | 15.63 s | 15.85 s | +1% |
| `find-places-along-route` | 4.53 s | 4.94 s | +9% |
| `resolve-stops` | 4.40 s | 4.71 s | +7% |
| `rank-candidates` | 2.72 s | 2.77 s | +2% |
| `prefetch-references` | 2.17 s | 2.20 s | +2% |
| `save-research-plan` | 1.62 s | 1.84 s | +13% |
| `export-days` | 1.20 s | 1.26 s | +5% |
| `save-plan` | 1.08 s | 1.12 s | +4% |

**The offline load**, beside 9c's last offline figures (its second replay,
2026-12-09):

| Figure | 9c | Baseline | Difference |
|---|---|---|---|
| Planning load: SKILL.md + procedure/ | 116.3 KB (48.5 + 67.9) | 155.1 KB (69.6 + 85.5) | +38.8 KB, **grew** |
| research-worker.md | 14.9 KB | 16.5 KB | +1.6 KB, **grew** |
| Development session's default load | 155.0 KB, the whole slice file in it | 28.0 KB (§ Orientation 1.2, this file's head 1.3, AGENTS.md and CLAUDE.md 8.2, the dev skill and its two files 12.5, MEMORY.md 4.8) | −127.0 KB; the default is now the file's head. With the whole file (97.7 KB), 124.4 KB |
| Budget warnings | 0 | 7 under the limits of that day; 13 under 0.3's | not comparable across the two sets of limits |
| Package | — | 125 modules and 44,557 lines without `__init__`s, 70 at the root; largest fan-out `cli.stages` 25, largest fan-in `types.result` 56 | no 9c row |

**The size distribution**, under 0.3's limits:

| Kind | Items | Lines | Median | p90 | Largest | Over |
|---|---:|---:|---:|---:|---|---:|
| `docs/specification/*.md` | 10 | 5,307 | 473.5 | 970 | research.md 1,155 | 2 over 800 |
| `docs/trip-planning/**/*.md` | 14 | 1,859 | 105 | 276 | procedure/research.md 283 | 0 over 300 |
| `docs/development/**/*.md` | 18 | 3,420 | 170 | 411 | workflow/skill.md 473 | 0 over 500 |
| `docs/plan/**/*.md` | 12 | 5,496 | 234.5 | 1,569 | future/v2.md 2,027 | 1 over 2,000 |
| `.claude/**/*.md` | 8 | 1,712 | 84 | 1,178 | plan-trip/SKILL.md 1,178 | 1 over 900 |
| `*.md` | 5 | 785 | 129 | 368 | PLAN.md 368 | 0 over 400 |
| `docs/*.md` | 2 | 292 | 146 | 166 | documentation.md 166 | 0 over 400 |
| `src/gpx_to_trip/**/*.py` | 131 | 44,975 | 294 | 660 | cli/stages.py 980 | 6 over 800 |
| Specification entries | 133 | 4,900 | 36 | 64 | D-68 86 | 3 over 75 |
| `cli/` handlers | 252 | 6,987 | 21 | 57 | places.py `_fetch_category` 111 | 0 over 120 |

This file grew after the measurement, by this section.

**The transcript rows**, measured once and carried to batch 5 unchanged. Route
1's run is the one 9c closed on, so its figures are 9c's closing column; the
multi-day run has no 9c figure.

| Figure | Route 1, `20261209T160114Z-single-day` (0.57.0) | Multi-day, `20261215T133834Z-multi-day` (0.63.5) |
|---|---|---|
| Coordinator's model, effort | `claude-sonnet-5-5`, high | `claude-sonnet-5-5`, high |
| Coordinator, first call | 42.2k (skill 12.6k, harness 29.4k) | 49.1k (skill 17.1k, harness 31.8k) |
| Coordinator after the start reads (turn 4) | 62.8k | 62.6k |
| Coordinator at `close-run` | 218.1k | 308.3k |
| Coordinator output to `close-run` | 78.3k | 132.8k |
| Coordinator calls to `close-run` | 112 | 178 |
| research-sights: calls, first → largest, output | 18, 5.1k → 76.2k, 31.7k | three (`claude-haiku-5-5`, medium): 16–18, 5.1k → 43.1–51.5k, 17.1–26.3k |
| research-services: the same | 10, 4.6k → 26.4k, 9.2k / 11, 4.6k → 23.9k, 6.3k | three (the same model): 9–11, 4.6k → 23.7–25.8k, 4.4–8.1k |
| Run files | 139 | 265 |
| Run bytes | 5,776 KB | 9,674 KB |
| Tool responses | 385 KB | 1,324 KB |

### Batch 0 as built (2026-12-17)

No `src/` change and no version bump.

- **0.1** `move_definitions.py` restored with both patches; its 9 tests back,
  4 added. The dry run of 1.2's move plans 9 files and 7 importers, and lists
  what 1.2 does by hand: the two `monkeypatch` lines in
  `test_cli_research.py` and three comments of split groups. 1.1 first, or
  `models/__init__`'s `__all__` entries are left too.
- **0.2** `state_summary.py --modules` and `--definitions`, 5 tests.
- **0.3** `FILE_LINES` and the distribution as designed; the warnings are the
  13 the table predicts.
- **0.4** `transcript_stats.py --calls`, 2 tests. On
  `20261214T082706Z-multi-day-alt`: 216 calls in start order, the four
  workers' 64 inside their windows. A call with no result is not listed, as
  in the script's other views.
- **0.5** the tables above. Decided while building: the replay's per-command
  medians stand for the design's "each scenario's median time", which the
  tool does not give; a run of it per scenario was not worth a second tool.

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

### Batch 1's design (2026-12-17)

Drafted 2026-12-17 at 0.67.2, every figure measured that day. Each choice
marked *recommended* is open to the owner's change and is otherwise built as
written. Three changes alter what a command can answer, none of them in a
recorded run; they are put to the owner under *Decisions* below, because this
slice changes no response.

Order: 1.1 first, so the later moves meet a short `__init__`; 1.2 is the move
script's first use; 1.3 and 1.4 last.

#### 1.1 `models/__init__` exports `MODELS` only

- **Rule:** `models/__init__.py` imports what `MODELS` maps and nothing else,
  and `__all__` is `["MODELS"]`.
- **Today:** `__all__` lists 130 names, and the module imports 34 classes
  that `MODELS` maps plus about 100 more for `__all__` alone. Only `MODELS` is
  imported through the package (`cli/route.py`, five test files), which
  `test_architecture.py`'s *no name is imported through a package init*
  already enforces.
- **The docstring:** most of its paragraphs describe single models
  (`DailyLimits`' preferred and max, `OvernightArea`'s forbidden fields,
  `RouteSummary.profile`, `StopReadings` and `StopCandidate`, `RunManifest`,
  the bounded types). Each is checked against its own module's docstring
  and moved there where it is missing; what stays is `MODELS` and the
  topics' one-way imports.
- **Also:** docs/development/architecture.md's `models` row says "`models`
  re-exports them and holds `MODELS`"; it then says only the second (found
  at batch 2's design, 2026-12-17).
- **Done when:** `__all__` holds `MODELS`; ruff finds no unused import; the
  architecture test passes unchanged.

#### 1.2 Policy out of `models/research`, into `constants/research`

- **Rule:** the research figures and the claim table are vocabulary, so
  they live in `constants/research.py`, which D-102 defines as "figures and
  vocabularies, with the row shapes their tables need" and which already
  holds the research funnels (`Funnel`, `FUNNELS`) keyed by worker as the
  budget is.
- **What moves** (lines 35–145 of `models/research.py`, about 110 lines):
  `DEFAULT_RETRIEVAL_CAP`, `RETRIEVAL_CAP_REASON`, `DEFAULT_WORKER_QUOTAS`,
  `ResearchBudget` with `RESEARCH_BUDGET`, `ClaimRule`, `CLAIMS` and
  `DATED_CLAIMS`. `ResearchBudget.quota_for` stays a method: it reads only
  its own fields.
- **Who reads them:** `research_plan_review` and `cli/research` the budget,
  `worker_intake` `CLAIMS`, `research_merge` and `models/research` itself
  `DATED_CLAIMS` (its `MergedCandidate` validator). A model importing
  `constants` is downward, as the layers allow.
- **§ *Models, proposed* amended:** it sent policy "to the module that
  applies them, or a policy module if two do". Three modules apply these
  and D-102's `constants` layer is that module, so no new one.
- **Also:** `models/research.py` falls from 846 lines to about 740, under
  the 800 budget: one of batch 3's six size warnings goes with it.
- **Done when:** the move script made the move (no hand edits but the
  docstrings); `models/research.py` defines only models and their helpers;
  replay unchanged.

#### 1.3 A field's own check lives in its type

- **Rule:** `OneLine`, `BoundedText`, `OneLineList` and `BoundedTextList`
  carry their character checks as `AfterValidator`s beside their
  `max_length`; the repeated checks become types (`QuoteMap`, the claims
  map, a distinct list); a model declares a validator only for a rule across
  fields, a field's own message, or normalising input (an older document,
  a second spelling).
- **The 53 validators, by kind:**
  - *a bounded field's check through a helper* (`_one_line`,
    `_bounded_text`, `_bounded_lines`), 13: go to the types;
  - *a distinct list*, 4 with a generic message (`StopRhythm.prefer`,
    `RiderPreferences`' three category lists, `ResearchCandidate.claims`,
    `ResearchTopic.claims`): a `DistinctList` type;
  - *a shared map check called from two classes*, 4 (`_check_quotes` for
    the two `quotes` fields, `_check_claim_values` for `Candidate.claims` and
    `CandidateFinding.claims`): `QuoteMap` and a claims type carry them;
  - *a field's own message*, 12, stay: `mandatory_stops`' and
    `locked_decisions`' repeated line ("ask the rider whether they meant one
    stop or two"), one reading per line, the non-blank checks that say what
    to write (`from_words`, `reasoning`, `words`, provenance,
    `over_limit_accepted`), the provenance and derived keys, an undated
    claim, an OSM tag, a known time zone, stretches in order;
  - *a rule across fields*, 13 model validators, stay;
  - *normalising input*, 7, stay: five read a document from before 0.36.0,
    0.38.0 or 0.61.1 (`before` mode), one accepts a tier's other spelling,
    one drops a day's empty entry.
  21 go; what stays is each one's rule.
- **The messages stay the same (tested).** A type's validator reads
  `info.field_name` and a list type indexes its items itself, so a refusal
  says `mandatory_stops[2] must be a single line; it contains a line break`
  as today: checked on pydantic 2.14.1 for a field, a list, a model in a
  list and a union, and the JSON schema came out the same. This matters
  because `request_versions` shows the planner only `msg`, never pydantic's
  location.
- **Where a helper's own account differs:** `Derivation` and `LockRelease`
  name their fields `derived.from_words` and `released.words` in the
  bounded check; under the type the same check says `from_words[0]` and
  `words`. Only for a control character, which no rider types; named, not
  asked.
- **What it removes from `models/base.py`:** `_one_line`, `_bounded_text`
  and `_bounded_lines` stop being imported by other modules (they are
  private names imported today); `_check_distinct` and
  `_check_lines_distinct`' generic half leave `models/request.py`.
- **Done when:** no model declares a validator outside the four kinds
  that stay; the tests that assert refusal messages pass unedited (but the
  claims wording, *Decisions* 2); replay unchanged.

#### 1.4 Repeated literals checked by their context

- **The problem as measured:** no static type checker runs, and some
  vocabularies are checked by nothing at runtime either. `Issue` is a
  dataclass, so `severity="eror"` passes silently; so does `row["severity"]
  == "eror"`. 131 strings are values of a `Literal` in the package; 76 of
  them recur in three or more modules, at 1,391 sites. Most of those are
  ordinary words that a dict key also uses (`"name"` 85 sites, `"day"` 80,
  `"error"` is also a recording's key), so a constant per value would
  rewrite half the package for little.
- **Rule, recommended:** a repository test reads each string literal by its
  context and checks it against the vocabulary that defines it, where the
  context names one: a keyword (`severity="…"`), an attribute or key
  compared (`issue.severity == "…"`, `row["severity"] in (…)`,
  `.get("severity")`), a dict entry (`{"severity": "…"}`). Contexts at the
  start: `severity` → `types.result.SEVERITIES`, `category` →
  `constants.places.CATEGORIES`. The literals stay as they read today.
- **Premise tested** (a prototype over `src/`, 2026-12-17): it reads 202 of
  the 204 severity sites (175 written, 29 compared) and 17 category sites,
  and finds no misspelling today. A context must name one vocabulary:
  `field` does not (8 false alarms in `worker_intake`, where it names other
  models' fields), nor `status` (check outcomes, source status and run
  status share it), so those are left out.
- **The stop-line fields named, recommended:** `"mandatory_stops"` and
  `"locked_decisions"` have no such context, so they become
  `MANDATORY_STOPS` and `LOCKED_DECISIONS` in `constants/stops.py`, with
  `STOP_LINE_FIELDS` moved beside them from `models/stop_candidates`. Of
  their 29 sites, `@field_validator`'s arguments stay literal (pydantic
  refuses an unknown field when the class is built), and so do the
  examples' request dicts (validated as model input); the rest use the
  names.
- *Rejected:* a constant per repeated value (`ERROR`, `WARNING`, …): about
  300 sites rewritten for the severities and outcomes alone, and nothing
  keeps the next literal out without the test anyway. `Issue` checking its
  severity in `__post_init__`: catches a write only on a path a test runs,
  and none of the 29 comparisons. A static type checker: the package was
  never checked, and its first run would be its own slice.
- **Done when:** the test is in `tests/repo/`, fails on a planted
  misspelling of each context, and passes on the package; the two names
  are used at every site above; replay unchanged.

#### Decisions

All three as recommended (owner, 2026-12-17: «follow recommendations»).

1. **The 45 bounded fields with no check today.** Of 64 fields typed
   `OneLine`, `BoundedText` or a list of them, 45 have only their length
   checked: a stage's `area_id`, a selection's `reason`, a claim's `value`,
   an unresolved stop's `reason` accept a line break now. With the check in
   the type they refuse one. No recorded document holds such a value (2,899
   documents under `runs/` and `tests/fixtures/` scanned), so no replay
   changes. *Options:* (a) the type checks wherever it is used, one rule;
   (b) a second type name for the checked form, keeping today's 19 fields
   checked and the 45 not, which adds a type for a difference nobody chose.
   *Recommended:* (a). The `OneLine` name already states the rule.
2. **The research plan's duplicate-claim message.** Today "a candidate names
   each claim once" and "a topic names each claim once"; under the distinct
   list type, "claims names identity more than once", the form the three
   request lists already use. *Recommended:* the type's form, which also
   names the claim repeated.
3. **`schema` shows the length where it is already checked.** `from_words`,
   `reasoning`, `words` and the provenance values are typed `str` and
   bounded by a helper; typed `BoundedText`, `schema --model request-record`
   gains `maxLength: 4000` on them, which the planner reads (SKILL.md tells
   it to). No document changes, no replay calls `schema`. *Options:* (a)
   type them, the schema stating a bound already enforced, as `base.py`'s
   note on the bounded types asks; (b) a type with the check and no
   `max_length` for these four, which keeps the schema and adds a type.
   *Recommended:* (a).

### Batch 1 as built (2026-12-17)

0.68.0. Against `c61b530`, the replay differs in no document.

- **1.1** `__all__` is `["MODELS"]`. Of the init docstring's facts, three were
  in no module and moved: `RouteSummary`'s elevation reading, the `dt` import
  in `models/plan`, the test that holds `RunManifest` to the manifest.
- **1.2** by the move script; `models/research.py` is 735 lines. The two
  `monkeypatch` lines needed nothing: `cli/research` still binds the name. A-17's
  path and the architecture row follow the move.
- **1.3** 53 validators to 32, 6 cases of tests added. Every published schema and
  99 refusal messages were diffed against the commit before: the only
  differences are *Decisions* 2 and 3. Decided while building:
  - *Decision 3's bound is stated, not moved:* `max_length` would refuse first,
    as `String should have at most 4000 characters`, and the planner is shown
    `msg` alone. The four fields keep `check_bounded_text` in their validator
    and publish `maxLength` through `STATES_TEXT_BOUND`, so no message
    changed, `from_words`' and `words`' included.
  - *`DayJudgement`'s two lists* take `BoundedEntries`, the same check with no
    `max_length`: `BoundedTextList` would have put bounds in their schema.
  - *A constraint goes before the validator.* `Field(...)` added after a type
    that ends in one leaves the schema or rewords its refusal:
    `FitStop.place` spells its type out for its `pattern`, and
    `ResearchCandidate.claims` takes `DISTINCT` after its `min_length`.
- **1.4** `tests/repo/test_vocabulary_literals.py`; the two names and
  `STOP_LINE_FIELDS` in `constants/stops`. `Literal`s stay literal beside the
  sites the design names.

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
    design: *designed* (§ *2.1*), no list; a dataclass stays in core only in
    a file module, which covers `runs.Run` and `recorded.Replay`, and every
    other entry moves. The entries on 2026-12-17, by group:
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
  these five classes out of its moves. *Designed* (§ *2.1*, batch 2's
  *Decisions* 1): this slice moves the five classes into the layers; their
  collapse into one shape changes stored documents and moved to slice 12a.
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

### Batch 2's design (2026-12-17)

Drafted 2026-12-17 at 0.67.2, every figure measured that day. Each choice
marked *recommended* is open to the owner's change and is otherwise built as
written; *Decisions* below holds the three that change the slice's scope.

Order: 2.1 (the stop classes first), then 2.5 (in `runs`, which 2.1
leaves in core), 2.3 and 2.4, which change the inside of modules; 2.2 last, because it moves every path, and batch 3 then
puts the modules it makes into the families directly.

#### 2.1 The layer allowlist replaced by a rule

- **Rule:** a public dataclass in a core module moves to `types/` with each
  method whose calls stay inside what `types` may import (`constants`,
  `utils`, `models`, `types`); a method that needs a core function becomes a
  function in core beside its callers; a dataclass stays in core only in a
  module the architecture test already allows to read or write files.
- **Why that last clause is enough:** the two classes that do I/O,
  `runs.Run` and `recorded.Replay`, sit in modules on
  `test_architecture.py`'s `FILE_MODULES` (`runs`, `gpx_io`,
  `overpass_cache`, `recorded`, `local_facts_store`). The test reads that
  set for the record rule too, so the `dataclass` entries leave
  `tests/helpers/layer_allowlist.py`. Its other rules are empty on
  2026-12-17, so the file and `_check`'s allowlist half go with them, and a
  migration, if one comes, is tracked in its slice rather than in a list the
  tests read. This answers "what replaces the list" above.
- **The 17 entries under the rule** (what each one's methods call, read
  from the AST):

  | Class | Methods (lines) | Calls into core | Under the rule |
  |---|---|---|---|
  | `pacing.SpeedModel`, `RestModel` | 5 (47), 2 (32) | none | to `types/pacing.py` with their methods |
  | `pacing.TripPacing` | 6 (100) | its module's `_recorded_rhythm` | the same; the helper goes with it |
  | `local_facts.DayFacts`, `LocalFacts` | 4 (45), 2 (6) | its module's `day_facts` | to `types/`; the store's reading is `local_facts_store`'s |
  | `discovery.StretchView` | 2 (24) | none (builds an `Issue`, a type) | to `types/` |
  | `stop_marks.StopAddition` | 2 (12) | none | to `types/stops.py` |
  | `stop_decided.DecidedStop` | none | — | to `types/stops.py` |
  | `stop_match.StopPosition` | `weight` (10) | `weights.candidate_weight`, `purpose_of` | to `types/`; `weight` a function in `stop_match` |
  | `stop_match.StopMatch` | `weight`, `delta_km`, `detour_min`, `placement` (34) | `reach.detour_min`, `hours.stop_hours` | to `types/`; `delta_km` stays a method, the other three functions |
  | `place_rules.CategoryResult` | 3 (14) | its module's `set_aside`, `set_aside_kind` | to `types/places.py`; the three functions in `place_rules` |
  | `survey.PlaceSurvey` | 7 (165) | its module's `gaps`, `longest_gap`, `gap_coverage` | read at build: those three are kilometre arithmetic, which `utils` takes if it knows no trip; else the methods become functions |
  | `report.WrittenContent` | 1 (7) | four of `report`'s line builders | to `types/result.py`; the method a function |
  | `stop_plan.StopPlan`, `stops.Placed`, `day_load.DayLoad`, `variants.Proposed`, `brief.BriefInputs` | — | hold one of the above | follow it |
  | `runs.Run`, `recorded.Replay` | — | file I/O | stay, by the clause |

- **The stop classes first:** the five of the slice's first group, then
  `Placed` and `StopPlan` that hold them. A placement refactor in form only,
  so the replay over every scenario is its check.
- **Done when:** no public dataclass is in a core module but the two file
  modules'; `layer_allowlist.py` is gone; architecture.md § The package
  states the rule in place of the list; replay unchanged.

#### 2.2 Families of modules into subpackages

- **Rule, recommended:** a name family of three or more core modules is a
  subpackage of the core, its modules named without the prefix; a family of
  two stays at the root.
- **The families** (70 root modules on 2026-12-17): `stops` 8 (`stops` and
  the seven `stop_*`), `prefetch` 5, `checks` 5, `day` 4, `stage` 4,
  `research` 4, `ranking` 3: 33 modules in 7 subpackages, 37 left at the
  root. The two-module families (`worker_`, `route_`, `resolve`, `request`,
  `report`, `overpass`, `local_facts`) stay: a package of two adds a level
  and groups little.
- **What it rewrites:** about 300 import lines naming a family module in
  `src/`, `tests/` and `scripts/`, the 33 imports of a module itself and the
  7 `monkeypatch` strings (batch 0's count), and 166 references in tracked
  documents (`stop_match`, `stop_match.py`). The move script gains a module
  mode for it: one module to its new path, every import and string rewritten,
  the documents listed for a rewrite by the same table. Batch 0 left that mode
  to this decision.
- **How it sits with D-102:** `test_architecture.py` reads a module's layer
  from its first path segment and calls anything outside the layer names
  core, so `stops.match` is core with no change. The architecture test's
  package table (architecture.md § The package) is rewritten by subpackage.
  A family's `__init__` holds a docstring only, the family's design, which is
  what the layers' `__init__`s hold.
- **Inside a family** (owner, 2026-12-17): its modules may be merged or
  reorganised as the subpackage is made, where the definition map shows a
  split that no longer serves; each merged module stays under the 800-line
  budget and holds one responsibility its docstring can state, and each
  merge is named with its reason in the as-built record.
- **Naming:** each module's new name is chosen at build, from its docstring
  (`stop_match` → `stops/match.py`; `stops` itself, the placement step, →
  `stops/placement.py`; `prefetch` → `prefetch/run.py` or its docstring's
  word).
- **Done when:** no core module at the root has a family name of three or
  more; the suite and replay pass; architecture.md's table lists the
  subpackages; no tracked document names a moved module by its old path
  (a grep over the 33 old names).

#### 2.3 Date and time: what is still spread

- **What 9c already did:** the sun's times, zones, adding hours, a window to
  a finish and the duration text are in `utils/clock` (`sun_times`, `zone`,
  `add_hours`, `finish_window_h`, `duration_text`). Slice 9c's measurement
  ("sun times in `hours`, `stage_readings` and `report`") counted readers:
  `hours` holds the word "sunrise" as an unreadable `opening_hours` token,
  `report` formats `stage_readings`' figures, and only `stage_readings` calls
  `sun_times`.
- **Rule:** a clock time is written as text and read back from text in
  `utils/clock`: `clock_text` (`HH:MM`, None as None) and its reader. What is
  left today: 6 `strftime("%H:%M")` (`stops` 3, `report` 2, `hours` 1),
  `stage_readings`' inner `clock`, `arrivals._clock` and
  `report_trip._clock`, read at build for which are this. The timestamps of
  `recorded` and `overpass_cache` are a file's clock, not a day's, and stay.
- **Also:** `hours.easter_sunday` is calendar arithmetic that knows no trip:
  to `utils/clock`.
- **Not moved:** durations in `pacing` (the riding formulas, the domain) and
  `arrivals.DayClock` (a day's clock across midnight, built from legs).
- **Done when:** no `strftime` or `fromisoformat` for a day's clock outside
  `utils/clock`; replay unchanged.

#### 2.4 The `DaySchedules` patterns

- **Rule:** each pattern is read across the package as a question, and a
  change is kept only when the replay shows no document differing and, for a
  speed claim, `replay_versions.py --repeat 3`'s medians beat batch 0's
  measured noise.
- **The closures:** `day_fit`'s `assess` closure (`stage_proposal.py:311`)
  becomes `DaySchedules.fit`, its cache a field of the object;
  `day_split` keeps taking a callable, so `types.route.Assess` stays as that
  injection point (as `Transport` does), and the caller passes
  `schedules.fit`. `stage_readings.Locate` is read the same way.
- **The search's repeated work removed** (5.1's option (a), moved here by
  the owner, 2026-12-17): one `DaySchedules` a `propose-stages` call, shared
  by `offered`, `propose_variants` and the outline, where each builds its
  own today; and the search's fit cached by the stretch, `last` and the
  day's terms (`TripRequest.for_day` without its number), the record still
  by day. Measured on the `multi-day` replay (5.1): 27,859 evaluations, of
  them 9,373 repeated inside one call and about 9,600 distinct by terms, so
  about −66%. Every figure is still computed by the one rule; the replay
  shows no document differing, and the gain is read as `--repeat 3`
  medians against batch 0's noise.
- **Model for this and the shared cache above:** Opus at medium effort
  (§ *Which model builds what*); the rest of 2.4 on Sonnet.
- **A day's fit reads its schedule only where its terms set a hard time
  limit** (5.1's no-time-limit case, moved here by the owner, 2026-12-17:
  «makes sense, add to batch 2»). A day whose terms set neither
  `max_day_duration_h` nor `max_finish_time` can miss only
  `max_distance_km` and `max_ascent_m`; its fit is those two checks over
  the stretch's distance (its overnight legs included) and ascent, with no
  stop plan built. `day_load.check_limits` is split so the fit calls the
  distance and ascent checks themselves, never passing a time it did not
  compute; `evaluate_day` calls both parts, its violations unchanged. One
  case added, exact: the replay shows no document differing. Measured
  reason (5.1): 8 of 26 recorded runs end with no hard time limit on any
  day, and the `multi-day` scenario's six heavy calls set none, so none of
  their 27,000 evaluations read the stop plan they built. Built after the
  shared cache above, each gain read on its own.
- **The discarded halves:** the 12 `x, _ = …` unpackings of 2026-12-17, each
  read for whether the half thrown away costs work; one that does becomes two
  named functions.
- **Serialise at the edge:** each `asdict` (5) and each `to_dict` inside a
  loop or a cached function whose caller reads one field.
- **Memoised as state:** a cache in a closure's dict becomes a field of the
  object that holds its inputs.
- **Done when:** each finding listed in the as-built record with its
  outcome (changed, or read and left with the reason); replay unchanged; any
  gain claimed as medians.

#### 2.5 The manifest's file list built once, at `close-run`

Added 2026-12-17 (owner, on 5.1's context: «I would add simple fix a) to
start then think about more in 12a if required. On the other hand document
entries are also overbuild imho, structure could be simpler. But it can be
addressed step by step.»). Option (a) of § *Left in scope, decided at
design*.

- **Rule:** a run's manifest lists its files (`artifacts`) once, when the
  run is closed; a document written during the run adds its row and walks
  nothing.
- **Premise checked (2026-12-17):** nothing reads `artifacts` while a run is
  open. Its readers: `close-run`'s response (`cli/run.py:247`, the list and
  its count), and `worker_trial.py` and `planner_trial.py`, which patch it
  only to keep it in step when they edit a run, and need not once it is
  built at the close. `replay_versions.py` compares the documents a
  manifest's rows list, not the file list. The walk itself is
  `Run.update_manifest` (`runs.py:444`), called from `_write_document` at
  each write: 219 writes and 27,754 paths listed on the `multi-day` replay,
  about 11% of its time (slice 10a's profile).
- **What changes, named:** an open run's manifest holds an empty
  `artifacts`; a closed run's is as today. Two tests assert the list on a
  run not closed through `close-run` (`test_runs.py`'s
  `test_update_manifest_lists_artifacts`, `test_cli_plan.py` near line
  1338); they move to the close. research.md's sentence (a worker's inbox
  file "listed in the manifest's `artifacts`", line 45) and run-layout.md's
  row hold for a closed run, and say so. A minor version (5.2): what a run
  records changes.
- **Not here:** the document rows, read and parsed again by nearly every
  command, and a structure the owner finds overbuilt; slice 12a, step by
  step (this file's appendix).
- **Done when:** no walk outside `close-run`; the replay shows no document
  differing; `close-run`'s response lists what it listed before, checked on
  a replayed run; the multi-day replay's time read against batch 0's
  medians.

#### Decisions

The owner's answers (2026-12-17): 1 to slice 12a, its content updated
(«maybe 12a? with updated content?»), synced by this file's appendix; 2 as
recommended, and a family's modules may be merged or reorganised inside it
(2.2); 3 neither dropped: both stay to be designed later in this slice, or
in 12a if not here (§ *Left in scope, decided at design*).

1. **The stop lifecycle's collapse into one shape is a document change.**
   The note it comes from (engineering.md § *Stop and place models*) has a
   stop passing through a `dict`, `StopPosition`, `StopMatch`, `DecidedStop`,
   then `PlannedStop` or `StopAddition`, "a dataclass and a pydantic model
   for the same stage beside each other". Measured: the working `dict`
   carries all 21 of `PlannedStop`'s fields plus working keys (`rule`,
   `prefer`, `after_h`, …), and stage documents store a day's stops with
   those keys; `StopAddition` is stored as `stop_additions` in the stage and
   plan documents of all three multi-day runs (12-12, 12-14, 12-15), with
   `minutes` where `PlannedStop` has `duration_min`. One shape therefore
   changes stored documents, which this slice excludes, for the same reason
   one place reference went to slice 11. *Options:* (a) this slice moves the
   five classes into the layers (2.1) and the one shape goes to slice 11
   beside the place reference, both "one fact, one shape" on the wire; (b)
   the one shape kept here as a wire change, the slice's one exception.
   *Recommended:* (a), synced by this file's appendix; slice 11's design
   decides whether its report core needs it.
2. **Subpackages for the families** (2.2). *Options:* (a) families of three
   or more as subpackages, 33 modules; (b) the root stays flat and the
   architecture table carries the grouping. *Recommended:* (a): 70 modules
   at one level are read by name only, a family already says it is one, and
   the cost is a mechanical rewrite the move script makes once.
3. **The two costs left to design** (§ *Left in scope, decided at design*).
   The manifest rebuilt at every write: (c) left as it is, as at triage. It
   is 11% of an offline replay and none of a real run, whose time is the
   network's, and performance work starts from a bottleneck a run shows; and (a) and (b) change what an
   open run's manifest holds. `propose-stages`' day-split search: out, as at
   triage; 2.4's `fit` method is the part that is structure. *Recommended:*
   both dropped, their text kept in § *Dropped or moved* with the figures.

### Batch 2 as built (2026-12-17)

0.69.0. Against `36c5217`, the replay differs in no document, and the
published schemas are identical.

- **2.1** by the move script. The methods that needed the core are functions:
  `stops.match.position_weight`, `match_weight`, `match_detour_min` and
  `match_placement`, `place_rules.set_aside_counts`, `survey`'s
  `category_summary`, `water_summary`, `survey_dict` and `detail_dict` (its gap
  arithmetic takes `Place`s, so not `utils`), `local_facts.day_at`,
  `report.written_content`. `StretchView` is in `types/route` beside
  `ServiceStretch`: in `types/places` it closed an import cycle. The move
  script no longer knows the allowlist.
- **2.5** no walk outside `close-run`. On `20261215T133834Z-multi-day`, closed
  again from a copy, the list is the 265 files the old code recorded. Median
  of 3, with 2.1 alone beside it: the whole replay 42.6 → 38.8 s (−9%, past
  batch 0's +3%), `prefetch-references` 2.12 → 0.77 s, `save-research-plan`
  1.61 → 1.10 s. The trial scripts' two lines that patch `artifacts` are left:
  they also run on runs already closed.
- **2.3** `clock_text` and `read_clock` in `utils/clock`, and `easter_sunday`.
- **2.4**, the part not marked for Opus. Each pattern read:
  - *closures behind a `Callable`:* `day_fit`'s is `DaySchedules.fit`, the one
    change. `Locate` left: an injection point for the track, as `Transport` is.
  - *discarded halves:* all left. Each is a `split` or `min` key, one more
    value of a single pass, or (`_smallest_meeting`) the search's own result.
  - *serialise at the edge:* all left. The five `asdict`s are in `to_dict`s
    called where a document is built; `fit`'s `violation.to_dict()` runs once
    an error violation and feeds `limit_miss`, which also reads stored ones.
  - *memoised as state:* `day_fit`'s dict was the only one, now a field.
- **2.2** by the move script's new `--module` mode. No module merged. Names:
  `stops` → `stops/placement`, `prefetch` → `prefetch/fetch`, `ranking` →
  `ranking/cut`, every other its name without the prefix. 37 modules left at
  the root.
- **2.4's two Opus tasks** (2026-12-18, 0.69.2):
  - *One `DaySchedules` a `propose-stages` call.* It computes its own nights
    and pins (`pinned_nights`) and is built once in `variants.propose`;
    `offered`, `outline`, `asked_splits` and `propose_variants` take it in
    place of the six arguments each built their own from, so no two of them
    can be given different inputs. The tests' 106 calls rewritten by a
    scratch AST script.
  - *The fit cached by the day's terms.* Key `(before, end, last, terms)`, the
    terms `TripRequest.for_day(day)` dumped without `day`: `evaluate` reads
    the day number only through `for_day`, and `DayFit` holds none. The whole
    `TripDay` is the key, its `spare_time_taken` included, which `evaluate`
    does not read: exact, at the cost of a miss where a day states only that.
    The record stays keyed by day. Test: one stretch as day 2 and day 3
    shares a fit under the same terms, not under day 3's own limit (fails
    with the terms left out of the key).
  - *A day's fit reads its schedule only where its terms set a hard time
    limit.* `day.load.check_limits` is `check_distance_and_ascent` then
    `check_duration`, the order of its issues unchanged;
    `day.stops.stretch_violations` checks the first over the distance
    `evaluate` uses (`_ridden_km`, shared, the overnight legs included).
    Test: over four stretches and four sets of limits, the light fit equals
    the one the schedule gives under a 40 h limit, and no schedule is built
    (fails with the legs left out).
  - *Measured* against `4739440` (0.69.1), `replay_versions.py --repeat 3`,
    every scenario, no document differs:

    | Median of 3 | HEAD | Working tree | |
    |---|---:|---:|---:|
    | `propose-stages`, the shared object and the terms key | 15.96 s | 12.83 s | −20% |
    | `propose-stages`, with the per-day fit too | 16.33 s | 12.04 s | −26% |
    | Whole replay, wall, with both | 41.5 s (38.5–50.0) | 38.5 s (35.5–38.6) | −7% |

    Batch 0's noise is +1% on `propose-stages`, +3% on the whole replay; the
    per-day fit's own share, about 6 points, is read across two runs whose
    HEAD medians differ by 2%. On the `multi-day` replay, counted in
    process: 252 schedules built where 27,859 were (5.1), 9,580 fits read
    from the stretch alone, 95,862 fit calls in all, the rest cache hits.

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

### Batch 3's design (2026-12-17)

Drafted 2026-12-17 at 0.67.2, every figure measured that day. Each choice
marked *recommended* is open to the owner's change and is otherwise built as
written. No decision is put to the owner: nothing here changes a document,
a response or the slice's scope.

Order: 3.1, then 3.2, after batch 2's subpackages, so a module either task
makes goes into its family directly, and a family of two that gains a third
becomes a subpackage by 2.2's rule.

#### 3.1 Business logic out of the CLI

- **Rule:** a `cli/` function that computes a result from values already
  read, one a test could call with no run, no parsed arguments and no
  response, is core and moves to the core module of its subject; what stays
  is parsing, the run's reads and writes, and the response (its message, its
  data, the issues about the call).
- **The premise, tested on 2026-12-17, is weaker than the slice assumed.**
  Slice 9c's split took most of the logic out: a scan of `cli/` for
  top-level functions that take no `args`, read no run and build no
  `Result` found 47 (729 lines), and reading them shows most are the
  response (`_saved_message`, `_proposed_data`, `_fetch_sentence`,
  `_topic_rows`) or shared run reads (`cli/support`'s `read_selected`,
  `run_sources`, `worker_results`), which the rule keeps. Read by docstring
  in the four largest, the candidates are:
  - `support.apply_adjustments` (49 lines, a variant with its adjustments
    applied) and `current_variant` (26), for the stage family;
  - `stages._proposal_reach` (52), `_compared_with_plan` (28),
    `_other_inputs` (16): what a new proposal changes against the newest,
    where the comparison is split from the read;
  - `research_plan._evening` (18, the night's area by its kilometres),
    `_ride_date` (9), `_check_plan` (47, the plan against the budget, the
    ranking and the declined places), beside `research_plan_review`;
  - `places._search` and `_fetch_category` (51 and 111): the pass's fetch
    loop, which writes the run's evidence as it goes. It moves if, with its
    writes handed in as a callback (as `Transport` is), the loop can be
    tested without a run; otherwise it is the run's writing and stays
    (owner, 2026-12-17).
  The rest of `cli/` (15 more modules) is read the same way, in the
  dependency table's order (a `cli` module's fan-out first).
- **Its as-built record:** per `cli/` module, each definition tagged
  parsing, read, write, response or moved, from the definition map; a
  definition left that a reader might call logic is named with why it stays.
- **Done when:** the rule holds for every `cli/` module, read and recorded;
  replay unchanged.

#### 3.2 Modules over the size budget

- **Rule:** a module over 800 lines is split where the definition map shows
  a group that uses nothing below it, each part named for the one
  responsibility its docstring states, as slice 9c split the modules over its
  budget; after batch 2's subpackages, a part may instead join a module of
  its family where that reads better (2.2's merge rule).
- **The six of 2026-12-17, and what earlier tasks take:**
  - `models/research.py` 846: batch 1's policy move leaves about 740;
  - `cli/stages.py` 980: 3.1 takes about 100 lines; if it stays over, it is
    split by command (`propose-stages` and `select-variant` apart from
    `adjust-variant`, `query-break` and `fit-stops`);
  - `request.py` 842: the review (`review_request` with its track, timing
    and limit issues, `spare_time_issues`, `plan_input_issues`,
    `save_issues`, about 370 lines) apart from the accounting and the
    drafted record. A third `request` module makes the family a subpackage
    under 2.2's rule.
  - `variants.py` 831: the breaks (`break_at`, `break_reach`, 80) and the
    selection (`check_selection`, `research_not_merged`, 130) apart from the
    proposal and its readings; or the readings (`variant_readings` and its
    two helpers, `candidate_notes`, about 170) on their own. By the rule
    below, the breaks and the selection, re-measured after 2.4, which reads
    `variants` for the `DaySchedules` patterns.
  - `research_merge.py` 823: the merge's issues (`_merge_issues`,
    `claim_issues`, 222 lines) or the topics still owed (`current_topics`
    to `topic_for`, about 150) apart from the merge, inside the `research`
    subpackage. By the rule below, the issues.
  - `worker_review.py` 805: the spend (`candidate_spend`, `floor_issues`,
    `spend_issues`, `spend_report`, `_cap_reached`, about 320 lines) apart
    from the result's own checks.
- **Where a module offers two cuts** (owner, 2026-12-17): the larger group
  that uses nothing below it moves, so the module goes furthest under the
  budget with one move.
- **Done when:** no `src/` module over 800 lines (0.3's distribution shows
  none over); each new module's docstring states its responsibility; replay
  unchanged.

### Batch 3 as built (2026-12-17)

0.69.1. Against `f5a9948`, the replay differs in no document.

**3.1** Every `cli/` module read by the rule. What moved, each to the core
module of its subject, the read staying behind:

| From | To |
|---|---|
| `places`' category loop and fetch loop | `discovery.search_categories`, `answer_category`, which ask through a callable: tested with no run and no network, the owner's condition |
| `support.apply_adjustments`, `stages`' adjusted days | `stage.selected.adjusted_variant`, `days_adjusted` |
| `support.rider_picks`, `pick_minutes` | `research.query.picked_refs`, `visit_minutes` |
| `support.nearest_document` | `run_inputs` |
| `stages`' proposal reach, compared variant, other inputs | `correction_reach.proposal_reach`, `inputs_changed` |
| `research_plan._evening`, `_check_plan` | `brief.evening_of`, `ranking.selection.check_research_plan` |
| `merge_research._brief_dates`, `_on_day` | `research.merge.brief_dates`, `ranking.selection.day_membership` |
| `deliverables`' verdict reading, research counts | `report.recorded_verdict`, `research.done_for.done_counts` |
| `prefetching`'s carried index, document figures, homepage rule, top-up places; `research`'s first lines | `prefetch.records.held_by`, `prefetch_record`, `top_up_places`, `first_lines`; `prefetch.fetch.store_homepage` |
| `stop_candidates._pass_areas`, the prefetch's names | `route_table.pass_areas`, `research.merge.prefetch_names` |

What each `cli/` module holds now. In all of them `_add_*` and
`add_subcommands` are parsing, and a `_handle_*` reads, calls the core, writes
and builds the response; the other definitions:

| Module | Read | Write | Response |
|---|---|---|---|
| `adjust` | `_research_unmerged`, `_researched` | — | `_in_reach_row`, `_request_issues` |
| `app`, `parsing`, `short` | parsing, `main` with the event log, and the short view of a response | | |
| `deliverables` | `_plan_boundaries`, `_plan_validation`, `_plan_parts`, `_limit_words`, `_merged`, `_changed_since` | — | `_stop_counts`, `_report_note` |
| `local_facts` | — | — | `_counts`, `_conflict_issues` |
| `merge_research` | `_plans_prefetch_answers`, `_brief_dates`, `_prefetched_source_ids`, `_saved_results`, `_read_merge_inputs`, `_on_day` | `_write_merge` | `_open_issue`, `_merged_message`, `_merged_data` |
| `places` | `_carried`, `_places_cache` | `_search`, `_ask`, `_keep`, `_write_pass`, `_write_route_bins`, `_log_query` | the message's sentences, `_left_out` |
| `plan` | `_draft`, `_read_answers`, `_earlier_settles`, `_selected_days`, `_judged`, `_plan_answers` | `_write_plan`, `_record_validation` | `_saved_message`, `_saved_data` |
| `prefetch` | — | — | — |
| `prefetching` | `earlier_in_run`, `local_facts_of`, `switched_off`, `_fetch` | `write_prefetch`, `_store_fetches`, `_store_geosearches` | `_prefetch_data` |
| `query_places` | — | — | `_tag_filter` (parsing), `_service_stretches` |
| `research` | `_read_places`, `_with_first_lines` | `_rank_and_write` | `_topic_rows`, `_ranked_message`, `_ranked_data`, `_beside`, `_named` |
| `research_plan` | `_read_model`, `_read_places`, `_ride_date`, `_evening`, `_check_plan` | `_top_up`, `_write_*`, `_save_plan`, `_in_run`, `_with_text_paths`, `brief_output_path` | `_echoed_preferences`, `_refusal`, `_saved_message`, `_saved_data` |
| `route` | — | `_write_profile` | `_request_stop_lines` |
| `run` | `_git_output`, `_source_provenance`, `_planner_setting` | — | `_saved_message`, `_saved_data` |
| `stages` | `_read_*`, `_compared_with_plan`, `_proposal_reach`, `_other_inputs`, `_selected_variant`, `_candidates_of`, `_places_for`, `_candidates` | `_proposal` | `_proposed_message`, `_proposed_data` |
| `stop_candidates` | `_read_*`, `_pass_rows`, `_pass_windows`, `_newer_request`, `_research_names`, `_previous_candidates`, `_line_successors`, `_revised_version` | `_write_candidates`, `_save_revision` | — |
| `support` | every definition but the two at the right and `write_worker_result` | `write_worker_result` | `outside_run_issues`, `revision_unchanged` |
| `worker_results` | `_brief_prefetch_sources`, `_read_plans`, `_worker_briefs`, `_read_review_inputs` | `_write` | `_saved_message`, `_saved_data` |

Left, though a reader might call it logic:

- `support.run_sources`, the first record of an id kept over three kinds of
  document: which documents answer is the run's read (D-43).
- `plan._earlier_settles`, `stop_candidates._line_successors` and
  `stages._places_for` choose documents by their manifest rows: the same. What
  is made of the documents is already core.
- `deliverables`' day loop in `export-days`: each turn writes a file.
- `run`'s resolving of the request's track: it asks the filesystem.

**3.2** No `src/` module over 800 lines.

| Module | Before | After | Moved out |
|---|---|---|---|
| `cli/stages` | 946 | 549 | `cli/adjust` (421): `adjust-variant`, `query-break`, `fit-stops` |
| `variants` | 861 | 556 | `stage/selected` (318): the selection, the breaks, the adjusted variant |
| `research/merge` | 852 | 626 | `research/merge_issues` (236) |
| `request` | 843 | 372, as `request/draft` | `request/review` (482); the family is a subpackage, `request/versions` with it |
| `worker_review` | 805 | 443, as `worker/review` | `worker/spend` (370); the family is a subpackage, `worker/intake` with it |

The "before" column is after 3.1, which moved logic into three of them. Each
new module has its test file, its tests moved from the module it left.
`request.draft`'s `HANDED_OVER_FIELDS` went to `constants/runs`: both halves
read it.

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
  against batch 0's distribution. *Designed otherwise* (§ *4.2*, on the
  owner's review): the size is not the aim; every entry takes one
  structure, amendments restated into the rule, and four checks replace the
  owner's reading.
- **A design reference for slice work, loaded by the `dev` skill** (owner,
  2026-12-09). Asked as "an architect or designer skill instead of `dev`, to
  save context and improve the process"; recorded in the form assessed the
  same day (the dev session's slice 9f work), not decided then; *designed*
  (§ *4.3*, batch 4's *Decisions* 2): the reference file. Not yet written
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

### Batch 4's design (2026-12-17)

Drafted 2026-12-17 at 0.67.2, every figure measured that day. Each choice
marked *recommended* is open to the owner's change and is otherwise built as
written; *Decisions* below holds the two that need the owner.

Order: 4.1 first, because a triaged register may move or retire what the
specification cites; 4.2 next; 4.3 last, written from how 4.1 and 4.2 were
run. The tool of *Decisions* 1, if taken, comes before 4.2.

#### 4.1 The registers triaged by marks

- **Rule:** docs/documentation.md § How a document stays current, its
  paragraph *A register is triaged by marks*: the agent puts its
  recommendation on each item as a mark with a `?` (`[V1?]`, `[V2?]`,
  `[DROP?]`, or the slice), the owner marks, the agent moves, each move
  checked at both ends with its citations rewritten. A group per message,
  scope only (no design questions), the decisions kept in the register until
  the owner names their destination.
- **The registers on 2026-12-17, in order:**
  - **docs/plan/engineering.md**, 380 lines: 5 `[V1]`, 5 `[V1?]`, 2
    `[V2?]`, one item still "checked 2026-11-20". Known before the triage:
    § *Stop and place models — the outlook* `[V1]` is now spread over three
    slices (its item 1's layering in this slice's 2.1, its one shape in
    12a, its place reference in slice 11), so it is rewritten to what is
    left or retired with each part's destination named.
  - **docs/plan/future/**: `index.md` 1 `[DONE?]`, 1 `[NOTE]`, 1 `[V2?]`,
    1 `[V3?]`; `v2.md` 2,027 lines, 9 `[NOTE]`, 6 `[V2?]`; `v3.md` 3
    `[NOTE]`, 2 `[V3?]`; `v4.md` none. Read against PLAN.md § V1 scope as it
    stands. `v2.md` is the one register over 0.3's limit (2,000); the
    triage, not a cut, is what brings it under.
  - **docs/trip-planning/lessons.md**: one entry, L-08, landed in procedure
    §5 and D-40 and kept by the file's own rule (several decisions rest on
    it). Checked, nothing to move: a line in the record.
  - **docs/specification/index.md §6**: empty by rule since 2026-12-07 (an
    open assumption is its *Provisional* status in §5). Checked, nothing to
    move. The entries amended so often that they no longer read as one
    decision are 4.2's.
  - PLAN.md's checklists: done 2026-12-15 (above).
- **Done when:** no `?` mark and no `[NOTE …]` left unreviewed in the three
  registers; each move checked at both ends; `v2.md` under 2,000 lines or
  its excess named.
- **As built (2026-12-18, `4739440`).** Every `[DONE?]` and `[REVIEW]` of
  engineering.md and v2.md was checked against the code, each item deleted
  where built or rewritten to what is left, with its check dated.
  - **docs/plan/engineering.md**, 380 to 127 lines, no mark left: built items
    deleted (the overnight detour, the D-83 bound now in D-83); three notes
    moved to slice 11a for analysis (the large documents' cheap fix, *A stop
    the model placed may shift with the model*, the logic review); *The
    sources the repository ships* to v2.md; the stop and place outlook
    rewritten with its destinations (the lifecycle's one shape to slice 12a,
    the place reference to slice 11).
  - **docs/plan/future/v2.md**, 2,027 to 1,998 lines, under the limit:
    regrouped by subject, the duplicates merged (reuse of research, the
    meal and break items, the typed entry per command beside the command
    line, the tests together); *Feedback and preference memory* to v3.md on
    the owner's tag, and so *What can leave the planner's context mid-run*;
    the audit agent and the whole-run judge one topic, *Judging a whole
    trip*; *The tool surface reviewed as a pass* dropped (owner); built
    items deleted (MD-8, the meal's place preference); the audit agent and
    the country knowledge base's notes rewritten.
  - **Left by the owner's word**: v2.md's five `[NOTE]`s (title, the UI, the
    cache pilot, MCPFS, the harness-neutral planner), its `[V2?]` tags and
    v3.md's three `[NOTE]`s stay as they are.

#### 4.2 The specification's cleanup: one structure, checked without the owner

Redesigned 2026-12-17 on the owner's review of the first draft: «75 lines
limit is not main issue, some specs have multiple amendments that just
dilute core message, potentially all spec entries could have same structure
too. "table you mark (keep, merge, split, retire, trim)" is not going to
happen, we need something not depending on my system knowledge otherwise it
will be endless loop. On that topic potential spec loops could also be
detected.»

- **What the measurements show** (2026-12-17, the 133 entries, 4,900 of the
  specification's 5,307 lines):
  - *No common structure.* 104 entries carry no bold label; the other 29 use
    41 different ones, none shared by five entries.
  - *Amendments are woven in, not marked.* Only 2 entries name an amendment
    in words (D-71 eight times, D-109 three), yet history.md lists D-68 and
    D-71 as amended six times, D-55, D-60, D-64 and D-80 five: a changed
    rule is a paragraph added beside the old text, which is the dilution.
  - *Build history is small:* 57 lines name a version, "built" or a slice;
    64 carry a dated owner quote, a decision's own reason.
  - *Citations cannot show a loop.* Read as a graph, the entries' citations
    (396 edges) form one cycle of 76 entries and two of 2: a mention is not
    a dependency, so a loop is only detectable once an entry states what it
    rests on apart from what it mentions.
  - Over 75 lines: D-68 86, D-57 85, D-74 78; files over 800: `research.md`
    1,155, `stops.md` 970. These follow from the structure; they are not
    the aim.
- **Rule: one structure for every entry.**
  - `**Rule.**` the decision as it stands, in the present tense, in a few
    sentences: what a reader applies. No history in it: an amended rule is
    restated, never appended to.
  - `**Why.**` the reasons and the evidence the rule rests on: the
    measurement, the run, the owner's words where they are the reason.
  - `**Rejected.**` the alternatives and why, including a rule this one
    replaced where a reader might still apply the old one (one line).
  - `**Rests on.**` the ids (`R-`, `A-`, `D-`, `L-`) the rule needs to hold.
    A mention elsewhere in the text is not a dependency.
  - `**Detail.**`, where needed: the cases, figures and vocabularies its
    application needs. The build record (versions, slices, "built as") goes;
    history.md and git hold it.
- **Checked mechanically, so the owner's knowledge of the system is not the
  check:**
  1. *The structure*: a test in `tests/repo/` asserts every entry's labels
     in order, a `Rule` of at most a set number of lines (12, calibrated on
     the pilot), and no version, slice or "amended" in it.
  2. *Nothing lost*: the rewrite coverage check (*Decisions* 1) runs per
     file against the commit before; every quote, code span, number and id
     of the old text is in the new one or in the rewrite's dropped list,
     each with its reason (build history, or a duplicate of an id named).
  3. *No rule changed*: a fresh agent, given an entry's old and new text
     and nothing else, lists each rule stated in one and not the other.
     A difference it reports is fixed, or recorded as a merge or a
     retirement with its evidence. The owner reads only those reports, in
     plain words.
  4. *No loop*: the test reads every `Rests on` as a graph and fails on a
     cycle, a mutual pair included; it also fails on a cited id that §9
     does not list or §10 has retired.
- **Merges and retirements come from evidence, not from marks.** A merge
  is proposed where two entries' `Rule`s state one rule, or their `Rests
  on`s form a cycle the structure cannot break; a retirement where the code
  the rule names is gone or a later entry states the opposite (a grep, a
  test name). Each lands in §9 and §10 with its evidence, and every
  citation of a retired id is rewritten (code docstrings, the procedure,
  the skill, plan files but history.md).
- **Model:** Opus at medium effort for the pilot and the ten entries
  history.md names most (four rows or more); Sonnet at high effort for the rest once the pilot's
  comparison reports prove reliable (§ *Which model builds what*).
- **A pilot first:** the two small files, `validation.md` (7 entries) and
  `route.md` (4), rewritten and checked by 1–4, so the structure, the `Rule`
  length and the checks are calibrated on them before the other eight
  (owner, 2026-12-17: «probably both if they are small»). The
  pilot's result is shown to the owner once, as the form every entry will
  take.
- **What it may not change:** a decision. The planner reads no
  specification file, so no planning behaviour moves; the skill and the
  procedure change only where they cite a merged or retired id.
- **Done when:** the four checks pass on every file; 0.3's distribution for
  specification entries re-measured against batch 0's baseline (count,
  total, median); each merge and retirement in §9 and §10 with its
  evidence; the 75-line and file budgets read, any still over named with
  why.
- *Rejected:* the owner marking a table per entry (keep, merge, split,
  retire, trim): it depends on the owner's knowledge of 133 entries, and
  each round raises new questions (owner, above). Cutting to the 75-line
  budget: it shortens without clarifying.
- **No place names** (owner, 2026-12-18, on the pilot: «specs names specific
  places, thats something we should also try to remove»). An entry's evidence
  keeps its figures and the route it was measured on (`route 1`, the example
  track), never a town or a landmark: "km 0–1 (75)", not "km 0–1 (75,
  Bardo)". On 2026-12-18 the other eight files hold 15 (`places.md` 6,
  `research.md` 5, `stops.md` 2, `request.md` 1, `stages.md` 1, by a grep for
  the example routes' towns); removed in the rewrite, a name inside an owner
  quote kept.
- **The pilot, as built (2026-12-18, Opus at medium effort; on the owner's
  go).** `route.md` (4 entries) and `validation.md` (7), 102 → 113 and 317 →
  329 lines (a label line per part); shown to the owner as the form every
  entry takes.
  - *The tools.* `scripts/repo/rewrite_coverage.py` (*Decisions* 1), 4 tests,
    in the `dev` skill's commands: each file at a ref against the working
    tree's files together, quotes, code spans, numbers and ids, whitespace
    folded, a `--dropped` JSON of detail to reason. Built after 4.1, which
    went without it. Checks 1 and 4 are `tests/repo/test_specification_structure.py`
    over `STRUCTURED`, the files rewritten so far; the id readers moved from
    `test_documentation.py` to `tests/helpers/specification.py` for both.
  - *Calibrated.* `Rule` at most 12 lines: the pilot's longest is 11.
    `Rejected` is optional: D-07, D-08, D-16 and D-34 turned nothing down,
    and one is not invented for them. `Rests on` is ids or `None.` (D-08).
    The build record is matched by its forms (`Built (`, `built as`,
    `slice <n>`), not the word: "built from the category's description" is
    prose, which the first pattern failed on three entries. Versions stay
    allowed in `Why` as a measurement's context (D-16's "two runs (0.34.0,
    0.35.0)"), refused in `Rule`.
  - *Check 2, nothing lost:* 7 quotes, 71 code spans, 64 numbers and 30 ids
    in the old text; none lost; one dropped, `0.63.1`, D-108's *Built
    (0.63.1)*, build history.
  - *Check 3, the comparison:* one Sonnet agent per file, given the two
    texts only: 35k tokens for `route.md`, 45k for `validation.md`, 11–14 s
    each. It found one real difference (D-23: a reason the old text did not
    give, "a roof changes what a rest place is for", removed) and reported
    nothing false. It missed one: D-28's rule had widened "unverifiable with
    nothing to read" from the class's checks to every check, found on my own
    re-read and narrowed back. Run again on `route.md` after the fix (and
    the place names removed): no difference, 41k tokens. So its reports are useful and not complete;
    the rewriting agent's own re-read of each `Rule` against the old text
    stays part of the method.
  - *Check 4, no loop:* the 11 entries' `Rests on` form no cycle; every id
    live.
  - *Approved* (owner, 2026-12-18: «1-4 ok»): the form, `Rejected`
    optional, versions allowed in `Why`, the 12-line `Rule`.
- **The rest, as built (2026-12-18).** docs/documentation.md § How a document
  stays current states the structure (*A decision entry has one
  structure*); `R-` requirements keep their own form. The structure test
  reads every topic file, `STRUCTURED` gone.
  - *Who wrote what.* Seven Sonnet agents at high effort, one per file, from
    one brief (the structure, what must not change, place names, the three
    checks to run, a report), each leaving the heavy entries byte-identical;
    the ten heavy entries (D-48, D-55, D-60, D-64, D-65, D-67, D-68, D-71,
    D-76, D-80) drafted by Opus apart and spliced in after each file's agent
    ended. Agents' tokens: 54k–145k a file, 1.6–6.5 min.
  - *Check 2:* every file at `HEAD` against the working tree: nothing lost
    but build records (`0.63.0` to `0.63.5`, `0.65.0`, "Split on 2026-12-07",
    "Amends D-42", "slice 9b task 1") and place names in quotes
    ("30min in Bardo", "20 min in Świdnica", `Katedra sw.` and four more).
  - *Check 3:* one fresh Sonnet agent per file, 42k–94k tokens, 9–45 s. Four
    differences reported, all real, none false: D-49 (the speed model's
    timing widened from the overnight's distance to every detour), D-83 (an
    example label stated as a rule once its names went), D-80 (my draft:
    "the pace below", D-80b's, read as discovery's), and D-23 in the pilot.
    Each fixed. Spot-checks by Opus of the entries the writers marked
    unsure (D-84's "searched, so never *not searched*", D-87's "was 1.25"
    become "not 1.25") found nothing further.
  - *Check 4:* three loops met while writing, each broken by the rule's
    direction, the general rule never resting on its case: D-94 ← D-60
    (D-94 rests on none), D-105 ← D-68 (D-105 on D-42, D-81), D-83 ← D-55
    (D-83 on D-27); a fourth, D-30 → D-57 → D-103 → D-72 → D-42 → D-30,
    broken by its writer (D-30 on D-13). The test passes on all 133.
  - *Place names*: removed in every file but three quotations whose words
    are the evidence: «Pałac w Krzyżowej» against «Pałac» (D-80c, a title
    replacing a name), «leave Świdnica by 16:20 …» (D-74, a planner's
    reply), "Day 1 ends in Ashford" (D-103, an invented pin). Chain brands
    (Żabka, Dino, Auchan) kept.
  - *Measured* against batch 0's distribution: specification files 5,307 →
    5,872 lines, **grew** +565 (11%): each entry gains its label paragraphs,
    about four lines in 133 entries. Entries: 133, 4,900 → 5,465 lines,
    median 36 → 41, p90 64 → 71, over 75: 3 → 7 (D-68 99, D-57 90, D-74 85,
    D-11 84, D-101 84, D-85 81, D-42 77), each a rule whose Detail lists its
    cases. Files over 800: `research.md` 1,305 and `stops.md` 1,084, as
    before. The size was not the aim (above); none is cut for it.
  - *Merges and retirements:* none found on evidence. Candidates the writers
    reported, not acted on: D-84a's last paragraph and D-28's
    `searched_categories_answered` state one check; D-109's "merge takes what
    is answered" and D-71's open plan overlap. Each is one rule cited from
    two entries, not two rules.

#### 4.3 A design reference for the `dev` skill

- **Rule, recommended** (the slice's recommendation of 2026-12-09, above):
  one file beside the skill, `.claude/skills/dev/design.md`, read for
  triage and design work, as `self-review.md` is read before reporting a
  change. `SKILL.md` names when to read it; AGENTS.md is unchanged.
- **What it holds:** the planning levels (PLAN.md § Planning levels and
  approval, cited rather than copied), and the working rules for triage and
  design now in twelve development memories (15.6 KB): triage in batches,
  scope not design; discussions stored in full; other slices synced through
  an appendix; plain words before ids; a recommendation decides within a go;
  no question forms; model changes named in build steps; the rule before its
  edge cases; propose before implementing; no invented sign-off gates; one
  rule, no exceptions; code implements the specification and holds none of
  it. Each stated as a rule with its reason, in the repository's terms;
  shorter than the memories (they repeat their why and their history).
- **What leaves memory:** the twelve files and their index lines, once the
  file holds their rules (*Decisions* 2). The memory index falls from 4.8 KB.
- **Done when:** `design.md` exists and `SKILL.md` names it; the twelve
  memories are deleted and their rules found in it (read side by side); the
  load row of 0.5 re-measured: the dev skill's fixed load unchanged, a design
  session's load the file's size less the memories it replaces.

**4.3 as built (2026-12-18):** `.claude/skills/dev/design.md` (6.5 KB, 13
numbered rules in three groups: levels, asking and answering, design), each
with its reason and without quotes, session ids or dates; `SKILL.md` names it
(+0.2 KB). The twelve memories deleted (backed up in the session scratchpad
only), their index lines removed, and the eleven links to them in the
remaining memories pointed at `design.md`. `test_plan_citations.py` exempts
it as it does `SKILL.md` (it cites PLAN.md § Planning levels and approval).
Load: the memory index 4.8 → 3.0 KB, so the default load of a session falls
by 1.6 KB (the skill's fixed part +0.2 KB, the index −1.8 KB), and a design
session adds the file's 6.5 KB against the 15.6 KB of memories it replaces.
`uv run pytest` 3127 passed, `ruff` clean.

#### Decisions

Both as recommended (owner, 2026-12-17: «1. ok 2. ok»). Decision 3 is new,
from 4.2's redesign.

1. **The rewrite coverage check, from slice 12a's tool candidates.** 12a
   proposes a script that takes a file and a git ref and prints the quotes,
   code spans and numbers of the old text the new one lacks; once, in this
   slice's rewrite on 2026-12-17, a scratch version found four details lost.
   4.2 rewrites about 5,000 lines of decisions and 4.1 moves register
   items, the case it was proposed for. *Options:* (a) built here, in batch
   0's manner, before 4.2, and used for 4.1 and 4.2; 12a's row then reads
   "built in 10b"; (b) left to 12a, 4.2 checked by reading. *Recommended:*
   (a).
2. **Development memories into a tracked file.** The memories are private by
   the `dev` skill's rule (never into the repository). 4.3 folds twelve of
   them into `.claude/skills/dev/design.md`, as the owner asked on
   2026-12-09. *Options:* (a) each rule restated in the repository's terms,
   with its reason but without the owner's quotes, session ids or dates; the
   memories deleted; (b) the file points to the memories, which stay
   private, and holds only what the repository already states. *Recommended:*
   (a): the rules are about the repository's process and contain nothing
   personal, and (b) keeps the two lists the slice's options warned could
   drift apart. What they are (owner's question): development rules, how an
   agent triages, designs and reports to the owner while developing the
   repository; not the product's specification and not the planner's
   hints, so the file sits in the `dev` skill's folder, which only a
   development session reads.
3. **The independent comparison in 4.2 is a model call.** A fresh agent per
   specification file reads the old and new text: about 170k tokens of
   input for the ten files (333 KB, both versions), once per file and again
   for a file it found a difference in. It is the check that replaces the
   owner's reading, and runs inside the development session as a subagent.
   *Recommended:* run it, on a cheaper model, with the pilot's run as the
   measure of its cost and of whether its reports are useful.
   *Decided as recommended* (owner, 2026-12-17: «for decision 3 add
   recomendation note»). The pilot settles how it continues: its cost per
   file recorded in the pilot's as-built record, and each difference it
   reports checked against the two texts. A run whose reports are mostly
   wrong, or that misses a change the coverage check found, is put to the
   owner with those figures before the other eight files; otherwise it runs
   on them unasked.

## Batch 5 — close

The planning load re-measured against slice 9c's figures, each growth named
with its reason; `test_doc_budget.py`'s warnings read; the closed slice
files emptied into docs/plan/history.md; a replay over every scenario with
no document differing, and the suite passing (PLAN.md § Planning the next
slice, a consolidation's *Done when*).

### Batch 5's design (2026-12-17)

Drafted 2026-12-17 at 0.67.2. Each choice marked *recommended* is open to
the owner's change and is otherwise built as written. No decision is put to
the owner here; closing the slice is the owner's approval of its final state
(PLAN.md § Planning levels and approval).

Order: 5.1, the one design left, at the batch's start; then 5.2 to 5.4.

#### 5.1 The day-split search designed, or moved whole to 12a

Model: Opus at medium effort (§ *Which model builds what*).

- **What it settles:** § *Left in scope, decided at design*'s
  `propose-stages` day-split search, which the owner kept to be designed
  later in this slice or in 12a (batch 2's *Decisions* 3). The manifest,
  the other item, was decided on 2026-12-17: option (a) is batch 2's 2.5,
  the rest 12a's.
- **Rule:** at the batch's start, each is designed by the levels' rule: the
  rule in a sentence, its premise tested on the replays, its *Done when*.
  A design the owner approves is built here, the replay showing no
  document differing. One not designed here is copied whole into slice 12a,
  as 12a's row says, and the copy checked at both ends.
- **Where to look, and two hypotheses to measure first** (read 2026-12-17):
  the cache key of a day is `(before, end, day, last)`, so the same stretch
  between two nights is evaluated once per day number, though
  `TripRequest.for_day` gives every day the same terms unless `day_terms`
  states one; and `offered` and `propose_variants` (`stage_proposal.py`)
  each build their own `day_fit` and so their own `DaySchedules`, as
  `stage_outline` does a third, so one call may evaluate a day more than
  once. Each counted on the multi-day replay before anything is designed.
- **Measured (2026-12-17, 0.67.2):** the `multi-day` scenario replayed
  in-process (98 commands, 13.0 s) with counters on the search, a scratch
  script, not kept:
  - *Where the work is.* 14 `propose-stages` calls, 6 of them before the
    nights are pinned, at about 4,630 day evaluations each; the 8 after, 9
    each. 27,859 evaluations in all, 3.5 s: `derive_stop_plan` 1.9 s,
    `evaluate_day` 0.6 s, the rest building the day's legs and terms.
  - *Repeated work, inside one call.* Each call builds 3 or 4
    `DaySchedules` (`offered`, `propose_variants`, the outline), so 9,373
    evaluations (34%) repeat a day another cache of the same call has
    assessed: 18,486 distinct days over the 14 calls. Keyed without the day
    number, 9,264 distinct stretches; with each day's own terms, 9,588. A
    day's fit (`DayFit`: its distance, its excess, the limit missed) holds
    no day number: the split adds it (`day_split.py:207`).
  - *Data built for what the search keeps.* Each evaluation builds the whole
    `DaySchedule` with its stop plan (pickled, 1.6–7.9 KB, median 2.8 KB:
    about 78 MB over the replay) for a fit of three figures.
- **Options, from the owner's question** («maybe propositions can be lighter
  and final ones are updated with full data it needs?»):
  - (a) *Repeated work removed, the evaluation unchanged:* one `DaySchedules`
    a call, shared by the counts, the variants and the outline; and the
    search's fit cached by the stretch, `last` and the day's terms
    (`TripRequest.for_day` without its number), the record still by day.
    About 27,859 → 9,600 evaluations (−66%) with every figure computed by
    the one rule as now. Exact by construction; the replay checks it.
  - (b) *A light evaluation for the search:* the figures the hard limits
    need without the day's whole schedule. Distance and ascent need nothing
    but the stretch; the time limits need the day's stop minutes, which only
    `derive_stop_plan` computes. A second computation of those minutes would
    be a second rule for one figure, which the two would drift on. Where a
    request sets no time limit, the stop plan is not needed for the fit at
    all: exact, but a case of its own, worth it only if such requests are
    common (to count over the scenarios and the recorded requests).
  - (c) *Full data only for the final split*, the owner's second half: this
    is what the search does already for the record (built only for the days
    the outline shows, slice 10a); what is still full is the evaluation
    itself, which (a) runs a third as often and (b) would split.
  - *Recommended:* (a) first, measured with `--repeat 3` against batch 0's
    noise; (b)'s no-time-limit case only if the count shows it common.
    *Decided* (owner, 2026-12-17): (a) moved into batch 2, task 2.4.
- **The no-time-limit case, counted** (2026-12-17, the owner asking what it
  is): a day whose terms set neither `max_day_duration_h` nor
  `max_finish_time` can miss only `max_distance_km` and `max_ascent_m`,
  which `day_load.check_limits` checks from the distance (the overnight
  legs included) and the ascent alone; the stop plan, the 1.9 s of the
  evaluation, only feeds the time. Common, not rare: 8 of the 26 recorded
  runs end on a request with no hard time limit on any day (the single-day
  runs of 11-13 to 11-21, and `20261212T153038Z-multi-day-short`); and in
  the `multi-day` scenario the six heavy calls all fall between request v3
  (step 6, `max_distance_km` only) and v4 (step 24, where day 3 gains
  `max_finish_time`), so none of their 27,000 evaluations read the stop
  plan they built. *Decided* (owner, 2026-12-17): the rule per day, "a
  day's fit reads its schedule only where its terms set a hard time limit",
  moved into batch 2, task 2.4. What is left here is the search itself
  (`derive_stop_plan` per day with a time limit), if the measurements after
  batch 2 still call for it.
- **What batch 2 already gives the second:** 2.4's `DaySchedules.fit` and
  its other patterns, measured in 5.3 against batch 0's baseline; the search
  itself (`derive_stop_plan` per candidate day) is what is left.

#### 5.1 as settled (2026-12-18)

Nothing left to design; nothing moves to 12a. After 2.4, the search builds
252 schedules on the `multi-day` replay (27,859 before), so
`derive_stop_plan` per day with a time limit, what 5.1 kept open, no longer
calls for a design. Profiled over its 14 `propose` calls (4.9 s under
`cProfile`): the split's search, `offered` and the outline 1.1 s together;
`route_windows` 2.8 s (57%), computed twice a call, once in
`propose_variants` and again for the proposal's `windows` in
`variants.propose`, almost all of it `settlements.near_span` reading
`place_rules.minor_kind` over each place's tags. *Built* (owner,
2026-12-18, 0.69.3): `DaySchedules.windows`, computed once a call and read
by `propose_variants` and the proposal. Against `7bce969` (0.69.2),
`--repeat 3`, every scenario, no document differs: `propose-stages` 9.93 →
9.17 s (−8%, past batch 0's +1%); the whole replay 32.2 → 32.5 s, inside its
+3% noise, so no gain claimed for it.

The offline load on 2026-12-18 at 0.69.1, gathered before 5.3 was skipped,
for its later reading: SKILL.md + procedure/ 69.6 + 85.5 KB, research-worker.md
16.5 KB, all three as at the baseline; the development default 29.0 KB
(§ Orientation 1.2, this file's head 1.7, AGENTS.md and CLAUDE.md 8.2, the
dev skill and its two files 13.1, MEMORY.md 4.8), the skill grown by four
command lines (batch 0's tools); 6 budget warnings (13 at the baseline: no
`src/` module over 800 lines, `v2.md` under 2,000); 131 modules, 44,982
lines, 33 at the root, largest fan-out `cli.app` 23, largest fan-in
`types.result` 61.

#### 5.2 Versions

- **Rule** (owner, 2026-12-17, on the check of open decisions): the
  self-review checklist's, not slice 9c's precedent of a minor version per
  batch (0.51.0–0.57.0). A minor bump where a command's response or an
  artifact changes in a way a reader of a run can see: batch 1 (`schema
  --model request-record` gains `maxLength` on four fields) and batch 2,
  whose 2.5 changes what an open run's manifest records. A patch for
  every other batch that changes `src/` (3, and 4's rewritten citations),
  so a run's
  `tool_version` still tells the code apart. Batch 0 and the documents bump
  nothing. Each set with `bump_version.py`; history.md's row names the
  range.
- **As built (2026-12-18): nothing left to bump.** The versions were set
  with each batch's code, as the rule reads: 0.67.2 → 0.68.0 (batch 1,
  `36c5217`) → 0.69.0 (batch 2, 2.5's manifest included, `f5a9948`) → 0.69.1
  (batch 3, `99a1468`) → 0.69.2 (2.4's Opus tasks, `7bce969`) → 0.69.3 (5.1's
  `DaySchedules.windows`, `f90d929`). Batch 4 changed nothing in `src/`
  (`git diff f90d929 HEAD -- src` is empty), so 4.2's rewritten citations
  needed no patch: the repository checks, which resolve every cited id, pass.
  History.md's row names the range 0.67.2–0.69.3.

#### 5.3 The measurements against the baseline

- **The replay:** `replay_versions.py --ref <batch 0's baseline commit>
  --repeat 3` over every scenario: no document differs, but a difference a
  batch built with `--expect` and named (5.1's manifest, if built). The
  times read against batch 0's medians and its measured noise: a gain is
  named only past the noise.
- **The load:** batch 0's table (0.5) re-measured row by row, by the same
  commands: the offline load (SKILL.md and procedure/, research-worker.md,
  the development session's default load, the budget warnings, 0.3's
  distribution, 0.2's summary); the transcript rows carried, as 0.5 decided.
  Each row beside its 9c and its baseline figure; each growth marked
  **grew** and named with its reason. Expected, and checked: the
  development load changes by 4.3 (`design.md` read for design work, the
  memory index smaller); the planner's load does not move (the slice changes
  nothing it reads; batch 1's `maxLength` on four fields of `schema --model
  request-record` is the one byte it may see).
- **The budget warnings:** `test_doc_budget.py -rw` read; what is left
  named: `SKILL.md` (slice 11a's), and any specification or register file
  4.1 and 4.2 left over, with why.
- **The suite:** `uv run pytest` and `uv run ruff check .` pass.

**5.3 as built (2026-12-18, 0.69.3, on the owner's go after it was skipped
once).** Same commands as batch 0's table; the tree's `src/` is `f90d929`'s.

- **The replay:** `replay_versions.py --ref f1b442c --repeat 3`: 14
  scenarios, held on both sides, **no document differs**, so nothing needed
  `--expect`; 2.5's manifest change is not a document a scenario compares.
  Times, median of 3, beside the baseline's own noise (the two identical
  sides drifted +3% whole, +1% to +13% a command):

  | Median of 3 | Baseline side | Now | Change | Past noise |
  |---|---:|---:|---:|---|
  | Whole replay, wall | 44.9 s (39.7–45.6) | 35.8 s (31.9–36.2) | −20% | yes |
  | `propose-stages` | 15.96 s | 9.92 s | −38% | yes (2.4, 5.1) |
  | `prefetch-references` | 2.16 s | 0.88 s | −59% | yes |
  | `save-research-plan` | 1.64 s | 1.16 s | −29% | yes (noise +13%) |
  | `find-places-along-route` | 4.60 s | 4.19 s | −9% | no, noise +9% |
  | `resolve-stops` | 4.66 s | 4.51 s | −3% | no |
  | `rank-candidates` | 2.80 s | 2.73 s | −3% | no |
  | `export-days`, `save-plan` | 1.22, 1.10 s | 1.15, 1.05 s | −6%, −5% | no |

  Gains are claimed only for the four marked. `prefetch-references` and
  `save-research-plan` fell without a task aimed at them (2.5's manifest
  file list, built once at `close-run` rather than re-read by each command,
  is the likely cause; not isolated).
- **The offline load** (bytes ÷ 1000):

  | Figure | 9c | Baseline | Now | Against the baseline |
  |---|---|---|---|---|
  | SKILL.md + procedure/ | 116.3 | 155.1 (69.6 + 85.5) | 155.1 (69.6 + 85.5) | 0 |
  | research-worker.md | 14.9 | 16.5 | 16.5 | 0 |
  | Development default load | 155.0 | 28.0 | 28.0 (§ Orientation 1.2, this file's head 2.1, AGENTS.md and CLAUDE.md 8.2, the dev skill and its two files 13.5, MEMORY.md 3.0) | 0: the memory index −1.8, the skill +1.0 (batch 0's command lines, `design.md`'s pointer), this head +0.8 |
  | A design session adds | — | 15.6 of memories, read when relevant | 6.5 (`design.md`) | −9.1 |
  | Budget warnings | 0 | 13 | 11 | see below |
  | Package | — | 125 modules, 44,557 lines, 70 at the root, fan-out `cli.stages` 25, fan-in `types.result` 56 | 131 modules, 44,987 lines, 33 at the root, fan-out `cli.app` 23, fan-in `types.result` 61 | +6 modules, +430 lines; root −37; fan-out −2, fan-in +5 |

  The planner's load did not move, as expected: the slice changes nothing it
  reads. No row **grew** but the specification and the head of this file: the
  specification (below) and the head (this slice's own *To pick up*, gone at
  the close). `types.result`'s fan-in +5 is the new modules importing it.
  The transcript rows are carried from the baseline unchanged, as 0.5
  decided.
- **The distribution** against 0.3's: specification files 10, 5,307 → 5,872
  lines (**grew** +565, 4.2's label paragraphs, measured there); entries 133,
  4,900 → 5,465 lines, over 75 lines 3 → 7; `src/` modules 131 → 146
  files (the subpackages' `__init__`s), 44,975 → 45,135 lines, median 294 →
  276.5, largest `cli/stages.py` 980 → `report.py` 793, **0 over 800** (6
  at the baseline); `cli/` handlers 252 → 247, none over 120; `.claude` 8 →
  9 files (`design.md`), `docs/plan` p90 1,569 → 1,998.
- **The budget warnings, 11:** `slice-10b.md` 2,019 lines (closes with the
  slice); `plan-trip/SKILL.md` 1,178 (slice 11a's); `specification/research.md`
  1,305 and `stops.md` 1,084, over the 1,000 the limit was raised to, left by
  4.1 and 4.2 because the size was not their aim; seven entries over 75 lines
  (D-68 99, D-57 90, D-74 85, D-11 84, D-101 84, D-85 81, D-42 77), each a
  rule whose Detail lists its cases.
- **The suite:** `uv run pytest` 3127 passed, 1 skipped; `ruff check` clean
  and `ruff format --check` unchanged (run after 4.3, with `src/` untouched
  since).

#### 5.4 The close

- **Rule:** as docs/documentation.md says a slice closes: what the slice
  left open moved to its owner and checked at both ends (this file's
  appendix emptied, each row moved or its move recorded); the decisions it
  produced or amended listed (batch 4 renames and retires ids, so the row
  names §10's new retired ids); this file emptied into a history.md row
  naming the commit with its full text; PLAN.md's § Orientation and § Slice
  order updated (10b leaves the list, slice 11 is next).
- **Done when** (the batch table's): no document differs in a replay but the
  differences named; the suite passes; each growth named with its reason;
  the owner approves the final state, and the file is deleted; § *Not
  decided*'s item on a claim's `value` is decided first.

## Models, proposed

The proposal batch 1's design started from, kept as written; batch 1's
design (§ *1.2*, *1.3*) decided it on 2026-12-17, and differs from it in
three places: the `mandatory_stops` and `locked_decisions` repeated-line
check keeps its own message, so it stays a validator and only the generic
distinct checks become a type; policy goes to `constants/research`, the
layer D-102 made for vocabularies with their row shapes, not to a policy
module; and normalising input (an older document, a second spelling) is a
fourth kind of validator that stays.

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
2026-12-17). Both from slice 10a (2026-12-15). At batch 2's design (owner,
2026-12-17) neither was dropped: «both are things to track and improve,
lets work on their design later. If not here then 12a will take something.
Waiting for tests is sometimes annoying for me. Also manifest is
embarrassing on design level, even if has no serious impact». So the
triage's recommendations below, (c) and out, no longer stand: each is
designed later in this slice, or moved to slice 12a if not here. What that
changes in the reasons: the day-split search's cost is the owner's wait on
the suite and the replays, a development cost that counts even with no
rider-facing one; the manifest's walk is a design fault (a whole folder
listed to record one file) before it is a cost. The manifest was decided on
2026-12-17: option (a) below, built in batch 2's 2.5; the document rows'
structure to slice 12a.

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

The two items of § *Left in scope, decided at design*, designed at batch
5's start or moved to 12a (owner, 2026-12-17; batch 5's 5.1). What each
batch's design leaves to its build is named in it.

**To decide before the slice closes** (owner, 2026-12-17; found building 1.3):
a line break in a claim's `value` now refuses the worker's whole result.
*Decision* 1 of batch 1 put the check in `OneLine`, which `ClaimFinding.value`
is typed with, and `worker_intake` validates a result in one piece: one
candidate's `"Mon-Fri 9-17\nSat 10-14"` loses every candidate of that result
until it is repaired. No recorded run holds such a value. *Options:* (a) keep
it as built; (b) leave `ClaimFinding.value` unchecked, as before 0.68.0; (c)
fold a value's line breaks on intake.
*Decided* (owner, 2026-12-18: «analyze … and then do it»): (a), stated in
D-96's refused list. Nothing is lost: the coordinator writes a repair file
beside the raw one and saves it (D-96's path, 4 of 6 recorded refusals
repaired so), and the refusal (`invalid_plan`) names the field's path and
"must be a single line". (b) lets a line break reach what reads a value as
one line, the reason `OneLine` checks it; (c) is a value-shape repair,
which D-96 leaves "not built until a case", and a fold rewrites a worker's
words with a separator the tool cannot justify for prose. Seen, not
changed: a raw newline inside a JSON string is read leniently as D-96's
control-character repair and then refused in a one-line field, so that
repair holds only for multi-line fields. Test:
`test_a_line_break_in_a_claims_value_is_refused_naming_the_claim`.

## For other slices to sync

All moved on 2026-12-18 at the close (owner: «start closing»), each checked
at both ends: the row gone from here, present in its destination.

- **Slice 12a:** the manifest's and the day-split search's rows rewritten to
  what 10b built and settled; the coverage check recorded as built; and a new
  row for what 4.2 left over budget (the two specification files, the seven
  entries, the two merge candidates), added at the close, for the owner to
  keep or drop. The stop lifecycle's row moved on 2026-12-17.
- **Slice 11:** one place reference (a wire rename) and the plan's printed
  days and stops, under *From slice 10b*.
- **Slice 11a:** `plan-trip/SKILL.md` over its size budget, under *From slice
  10b's close*.

**The decisions this slice produced or amended, for history.md's row:** none
new and none retired (§10 unchanged: 4.2 found no merge or retirement on
evidence). Every entry was restated in one structure (4.2, docs/documentation.md
§ *A decision entry has one structure*), and these were touched by a batch's own commit (found from the diffs by
entry, not each read for its change): D-102 (2.1, 2.5), D-17 (2.5), D-74,
D-61, D-80b, D-100 (batch 2's moves), D-83 and D-06d (4.1) and D-96 (a line
break in a claim's `value` refused, 5.1). Specification
§4.5 (implementation boundaries) amended with batch 1's field types.
