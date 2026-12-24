# Slice 12a — the fifth consolidation: structure and maintenance

**Status: not started; scope decided (owner, 2026-12-24).** A
placeholder (owner, 2026-12-17) so the consolidation after slices 11, 11a
and 12 is planned. The rows that change behaviour moved to slice 12b
(owner, 2026-12-24), so this slice changes none and needs no run. Its place
in the sequence is PLAN.md § Slice order's: after slice 12, before slice
12b.

**To pick up:** § *Tasks*, batch 0, the baseline.

## Why it is a slice

PLAN.md § Planning the next slice: a consolidation after every two or three
feature slices. Slices 11, 11a and 12 add the report's content core, its MD
and HTML renderers, and the stabilisation between them. This slice applies
slice 10b's structure work to what they add, so the package that slice 13
records and publishes has kept the shape 10b gave it. It changes no
product behaviour, which a replay over every scenario shows (testing § 6).

## Tasks (proposed 2026-12-24)

In the order that makes each next one safe: the baseline before any change,
the tools the later batches use, the code before the documents that
describe it. Each row's text is in § *The items as found*, by its heading.
None changes what a command returns or the report shows; the two stored
shapes it changes on purpose are named in the replay with `--expect`.

| Batch | Tasks | Shown by |
|---|---|---|
| 0 Baseline | `replay_versions.py --repeat 3` against 7731e8d and against HEAD, which settles *the replay's time across slice 11* (§ *Moved from slice 11*); `test_doc_budget.py`'s size distribution and warnings beside 10b's (§ *Decided at scoping*, *The state at scoping*); the manifest's document rows measured on the `multi-day` replay (§ *Moved from slice 10b*, *the two costs*) | the figures recorded here |
| 1 Tools | `replay_versions.py --full`; `scripts/testing/open_copy.py`; `transcript_stats.py --errors` and `--reads`; the pages at set widths and in print (§ *Tool candidates*, *Run-review tools*) | each run once on a recorded run; a test where the script has one |
| 2 Code structure | the dependency table and definition map recomputed; one working stop inside a pass (no stored change); one model for hours read at a moment (a stored change); the dev page's modules (`report/dev_page`, `dev_html`, `dev_svg`) in a subpackage of their own, by 10b's family rule; `save-report`'s logic out of `cli/` (`_handle_save_report` 133 lines, `cli.deliverables` fan-out 25); the shared options `--places`, `--bin-km` and `--ascent-threshold-m` declared once (§ *From the registers' triage*); the dataclass rule, the families and `cli/`'s content checked (§ *The items as found*, *A consolidation's standing work*) | `tests/repo`; the replay: no document differs but the hours' `placement.hours`, named |
| 3 Two designs | the manifest's document rows, designed on batch 0's figures and built step by step (owner, 2026-12-15: «can be addressed step by step»); a what-if on one day, its design looked at again (owner, 2026-12-24; § *Moved from slice 11a*): what a day's build depends on, whether `fit-stops`' prefixes share their work, the sweep and replay that show one day built alone equals the variant's day | the replay: only the manifest differs, named; the what-if's design put to the owner before any build |
| 4 Documents | the registers triaged by marks (engineering.md, future/, lessons.md, the specification), with `rewrite_coverage.py`; the specification over budget: `research.md` and `stops.md` split by topic, D-16, D-68 and D-88 rewritten as one rule each (design.md item 14), the other ten recorded (§ *Decided at scoping*, item 3); `future/v2.md` and `plan-trip/SKILL.md` under their limits; the amendment rule (design.md item 14) placed beside docs/documentation.md, its counts read again with `decision_counts.py`; what the triage finds that changes behaviour sent to slice 12b (§ *For other slices*) | `tests/repo`; the owner's marks |
| 5 Close | the load re-measured with each growth named; the closed slice files of 11, 11a and 12 checked (already deleted, each with its history.md row); this slice's row in history.md; PLAN.md | § *Done when* |

## What it deliberately leaves out

- Behaviour: any change a replay shows is a fault of the slice, but a
  stored shape this slice changes on purpose (the hours' model, § *Moved
  from slice 11*), named with `--expect`. The rows that change behaviour
  are slice 12b's (owner, 2026-12-24).
- The skill, the procedure and the workers' contract.
- A closing run: a consolidation serves no request (PLAN.md § Planning the
  next slice); slice 12b ends in one.

## Done when

The consolidation's own (PLAN.md § Planning the next slice), each at the
level that shows it:

- The load re-measured against slice 10b's figures (§ *Decided at scoping*, *The
  state at scoping*): the planning load, research-worker.md, the
  development session's default load, the package, the size distribution;
  each growth named with its reason.
- No behaviour changed: `uv run pytest` passes, and
  `replay_versions.py --ref <the slice's first commit>` over every
  scenario shows no difference but those named with `--expect` (the hours'
  model, the manifest's rows).
- Each of `test_doc_budget.py`'s warnings at the baseline either gone or
  kept with its reason recorded here; no `src/` module over 800 lines.
- The registers triaged: every item marked by the owner and moved, its
  move checked at both ends.

## Decided at scoping (owner, 2026-12-24)

### Put to the owner

1. **What is current** (one rule for when a step's output still answers the
   newest request; § *Moved from slice 11a*). Dropped in 11a (owner,
   2026-12-22) as one more place to keep correct at every tool change;
   nothing new found since. Recommended: moved to future/v2.md with 11a's
   design and the 12-21 run's costs. **Answered (owner, 2026-12-24): V2;**
   moved to future/v2.md § *What is current*, with the two gaps it would
   close (a ranking's span unchecked after a correction; four checks
   written apart), neither seen in a run.
2. **A what-if on one day** (`fit-stops` builds the whole variant once per
   prefix of a draft, 0.28 → 5.74 s over the replays' 10 calls). The owner
   said it needs careful design; 5.74 s is no bottleneck by the rule of
   optimising on evidence. Recommended: its design questions recorded in
   engineering.md or future/v2.md, no design in this slice. **Answered
   (owner, 2026-12-24): kept in this slice, as the point to take another
   look at the design** (§ *Tasks*, batch 3).
3. **The specification over budget.** (a) `research.md` and `stops.md`
   split by topic, and the three entries over 100 lines (D-16 the report's
   prose, D-68 the room's question and pricing a draft, D-88) rewritten as
   one rule each by design.md item 14, the rest recorded; (b) all 13
   rewritten, about 1,100 lines reviewed; (c) recorded only. Recommended:
   (a): the three grew by 11a's dated amendments, the case item 14 is for.
   **Answered (owner, 2026-12-24): (a).**
4. **Two tool candidates each needed once** (a plan draft from a saved
   plan; an old run's reports in two places). Recommended: not built, a
   line each in engineering.md; neither has come back, and the second meets
   only copies of runs before 0.78.0. **Answered (owner, 2026-12-24): a
   note in V2;** moved to future/v2.md § *From slice 12a's scoping*.

### The state at scoping (2026-12-24, 0.95.0, at 22b6d97)

Measured before any change, beside slice 10b's close (b2c92cb). Batch 0
measures again with the replay.

| Figure | 10b | Now | Difference |
|---|---|---|---|
| Planning load: SKILL.md + procedure/ | 155.1 KB (69.6 + 85.5) | 161.3 KB (73.3 + 88.0) | +6.2 KB, grew |
| research-worker.md | 16.5 KB | 16.5 KB | none |
| Package, without `__init__`s | 125 modules, 44,557 lines, 70 at the root | 150 modules, 50,557 lines, 32 at the root | +25 modules (`report/` 18), +6,000 lines |
| Modules over 800 lines | 0 | 0 | nearest: `resolve` 775, `report.dev_page` 774, `cli.places` 761, `utils.geo` 750 |
| Largest fan-out | `cli.stages` 25 | `cli.deliverables` 25 | |
| Specification | 5,307 lines | 6,203 lines | +896 |
| Budget warnings | 13 | 18 | below |

`test_doc_budget.py`'s 18 warnings: files `specification/research.md` 1,355
and `stops.md` 1,149 (limit 1,000), `future/v2.md` 2,270 (2,000),
`plan-trip/SKILL.md` 1,201 (1,200); 13 entries over 75 lines, against 7 at
10b's close: grown D-68 99 → 111, D-74 85 → 90, D-101 84 → 88; new D-16 116,
D-88 107, D-96 89, D-20 85, D-60 77, D-14a 77; kept D-57 90, D-11 84, D-85
81, D-42 77; one handler, `cli/deliverables._handle_save_report` 133 (limit
120). `tests/repo`: 611 passed.

The closed slice files of 11, 11a and 12 are already deleted, each with its
row in docs/plan/history.md: the standing task is a check.

The dev page's modules (`report/dev_page`, `dev_html`, `dev_svg`) have no
importer in `src/`; `scripts/inspect/dev_page.py` is their one reader.

## For other slices

| Row | To | State |
|---|---|---|
| What batch 4's register triage finds that changes behaviour | slice 12b, § *From slice 12a* | at batch 4 |

## The items as found

What each task rests on, as it was placed here, with its evidence.

### A consolidation's standing work

A consolidation's standing work (PLAN.md § Planning the next slice):

- `tests/repo/test_doc_budget.py`'s warnings read, and its size
  distribution (built in slice 10b, batch 0) compared with 10b's figures.
- The closed slice files emptied and deleted into docs/plan/history.md.
- The planning load re-measured against slice 10b's figures, each growth
  named with its reason.

Slice 10b's kinds of work, re-run on what slices 11, 11a and 12 add, using
the tools 10b built (docs/plan/history.md has its row):

- The dependency table and definition map, recomputed: the modules with
  high fan-out and many lines.
- No public dataclass in a core module but in a file module: slice 10b
  replaces the layer allowlist with that rule (its batch 2, task 2.1).
- The module families checked against 10b's subpackages (its 2.2): a new
  core module placed in its family, a family of three or more at the root
  made a subpackage.
- `cli/` modules holding only parsing, the run's reads and writes, and the
  response.
- Modules under the size budget.
- The registers triaged by marks (docs/documentation.md § How a document
  stays current): docs/plan/engineering.md, docs/plan/future/,
  docs/trip-planning/lessons.md, the specification's entries.


### Moved from slice 10b (owner, 2026-12-17)

- **The stop lifecycle collapsed into one shape: moved to slice 11**
  (owner, 2026-12-19: built with the place reference `PlaceRef`, «to
  simplify the core», as slice 11's task 1). Its text is slice 11's
  § *Tasks*, task 1, and § *Left to design*; this item's earlier text is in
  git history at 8c0a966. The stored shape is done (0.70.0); what is left
  came back, § *Moved from slice 11*.
- **The two costs, as slice 10b left them** (owner, 2026-12-15 and
  2026-12-17: «both are things to track and improve, lets work on their
  design later … Waiting for tests is sometimes annoying for me. Also
  manifest is embarrassing on design level, even if has no serious impact»).
  - *The manifest.* 10b built option (a), the file list at `close-run` only
    (its 2.5): an open run's manifest lists no files, a closed one what it
    did. What stays for this slice is the manifest's document rows:
    `documents` is re-read and re-parsed by nearly every command
    (`Run.documents`, `Run.latest_document`) and by the test scripts
    (`grade_run.py`, `extract_scenario.py`, `restart_summary.py`,
    `run_stats.py`), often several times a command, and its structure the
    owner finds overbuilt («document entries are also overbuild imho,
    structure could be simpler. But it can be addressed step by step»).
    Measured before 2.5, on the `multi-day` replay (98 commands): 219
    writes listed 27,754 paths, about 11% of the replay's time; the closing
    run's manifest was 94 KB, 265 artifacts and 211 document rows.
  - *The day-split search.* Settled in 10b (its 5.1), nothing moves here:
    after 2.4 the search builds 252 schedules on the `multi-day` replay
    (27,859 before), and `DaySchedules.windows` (0.69.3) removed the
    largest remaining repeat (`propose-stages` 15.96 → 9.92 s over 10b's
    replays, whole replay 44.9 → 35.8 s). `derive_stop_plan` per day with a
    time limit no longer calls for a design.
- **What 10b's specification rewrite left over budget** (10b's 5.3,
  2026-12-18; recorded, not a decision): `specification/research.md` (1,305
  lines) and `stops.md` (1,084) over the 1,000-line limit, and seven entries
  over 75 lines (D-68 99, D-57 90, D-74 85, D-11 84, D-101 84, D-85 81, D-42
  77), each a rule whose Detail lists its cases; and two merge candidates
  the writers reported (D-84a's last paragraph; D-28's, kept as they are by
  the owner, 2026-12-18). The size was not 10b's aim, so none was cut for it.

### Moved from slice 11 (owner, 2026-12-20)

What slice 11's task 1 (0.70.0, 7731e8d) left of the stop and place
models; docs/plan/engineering.md § *Stop and place models — the outlook*,
item 3, points here.

- **One working stop inside a pass.** Task 1 made the stored stop one shape
  (a stop addition is the stop answering a rider's line, stored once, D-38)
  and did not settle the classes a stop passes through on its way to a
  `PlannedStop`, which its design left to the build by design.md rule 11.
  Today: a rule break is a bare `dict` in `schedule.stops` with working keys
  (`after_h`, `criterion`, `rule`, `prefer`, the place pair, dropped by
  `SCHEDULE_ONLY_STOP_FIELDS`); a rider's stop is a `StopAddition`
  (`types/stops.py`), merged with the rule's marks as `Mark`s
  (`stops/marks.py`) and turned into a `dict` again (`day/stops.py`,
  `_decided`); matching reads a `StopPosition`, three fields copied from the
  dict, and returns a `StopMatch` (`stops/match.py`); a decided stop is a
  `DecidedStop`, the dict with the `Place` it names (`stops/decided.py`);
  the pass returns `Placed` (`stops/placement.py`) and `PlannedStop` is
  validated from its dicts. Uses at 0.70.0: `StopAddition` 20 in 7
  modules, `StopMatch` 21 in 3, `Mark` 19 in 3, `StopPosition` 9 in 3,
  `StopPlan` 9 in 3, `Placed` 7 in 4, `DecidedStop` 6 in 2. *Starting
  point, not checked against the code:* one typed working stop in place of
  the `dict`, `StopAddition` and `StopPosition`; `StopMatch`, `StopPlan`
  and `Placed` kept, as records of a pass rather than of a stop. None is
  stored, so the replays show no difference.
- **One model for hours read at a moment** (task 1's survey).
  `types.stops.Verdict` (reading, reason, rule, checked_at, local facts as
  objects) and `models.stops.StopHours` (the same and `opening_hours`, local
  facts as ids) are one record twice, the second built from the first
  (`hours.py`). A stored shape: `StopHours` is in every placed stop's
  `placement.hours`.
- **The replay's time across slice 11** (owner, 2026-12-21). At 0.77.0,
  `replay_versions.py --ref 7731e8d` (the last commit before slice 11), one
  replay per version, took 38.1 s against 30.4 s, with every command about
  15–25 % slower, ones slice 11 did not touch included: `propose-stages`
  8.54 → 10.22 s, `resolve-stops` 3.78 → 4.55 s,
  `find-places-along-route` 3.61 → 4.30 s, `rank-candidates` 2.29 → 2.78
  s. Each task's own replay against the commit before it showed no such
  step, and a uniform slowdown may be machine load. **Check again** with
  `--repeat 3` (medians, alternating) against 7731e8d and against the
  slice's last commit; if it holds, find which commit brought it
  (`replay_versions.py --ref` on each of slice 11's commits) and what
  changed in a path every command takes (the run's event log, the stored
  shapes read and written, the models' validation, `effort_model_minutes`
  added to every schedule). Only `save-report` was meant to grow (0.35 s a
  call on the multi-day scenario: the maps and profiles).

### Moved from slice 11a (owner, 2026-12-23)

Slice 11a's rows for this slice; its text, with the tasks and runs named
here, is at the commit docs/plan/history.md gives. Its rows that change
behaviour moved to slice 12b (owner, 2026-12-24): `query-request`, the
requests' contact, the two closing checks, a worker result checked against
another day's plan, `validate-plan --field checks_passed`, the planner
reading package source, `schema --help`'s example path.

- **The rule for amending the specification** (11a's task 0). Its counts
  were taken at 11a's close (626 lines, +116; owner marks 11 → 9) and the
  owner kept the rule (`.claude/skills/dev/design.md` item 14). The
  consolidation re-measures the load: read the counts again with
  `decision_counts.py`, and give the rule its place beside
  docs/documentation.md.
- **Run-review tools** (11a's task 27, moved). `transcript_stats.py
  --reads`: each python or shell read of a JSON file, classed as a saved
  response (a `$TMPDIR` path a command's stdout was written to), a run
  document (`runs/<run>/`, by run-layout.md) or the agent's own (drafts,
  judgements, prose); the 12-23 driven run's review counted 45 such calls by
  grep. `scripts/testing/open_copy.py <run> <dir>`: a closed run copied and
  marked in progress, so a `query-*` command runs on it; that review edited
  a manifest by hand (testing § 6). Both serve every review, none a run.
- **A what-if on one day, designed.** `fit-stops` (D-68, priced by placing
  the draft) builds the whole selected variant once per prefix of a draft
  through `apply_adjustments`: 0.28 → 5.74 s over the replays' 10 calls,
  the slowest call 2.97 s (a four-stop draft, five builds of a three-day
  variant). Every question that asks «the day with this changed» would pay
  the same: a fill, a re-quote, an agreed figure, and §6's adjustments. To
  design: what a day's build depends on (its split, the request, the
  candidates in its km, the pacing; the night areas at either end), so one
  day can be built alone and stay equal to the variant's day; whether the
  prefixes share their work; the sweep and replay that show both paths
  agree. Not in V2; *Logic review*'s chain «a day's time and arrivals» is
  its nearest entry. The owner (2026-12-23): «it needs more careful design
  … overall that another poor design decision»; the cost was measured only
  after building.

### Moved from slice 12 (owner, 2026-12-23)

Its one row, *the agent's decisions as a list, an item a decision, each
capped*, moved to slice 12b (owner, 2026-12-24): it changes a stored
document and what the rider sees.

### From the registers' triage (owner, 2026-12-24)

- **Options declared more than once** (from future/v2.md § *The
  interface*; found by slice 7a's task 6 on 2026-11-09, re-counted
  2026-11-22, 2026-12-18 and 2026-12-24). `--field` is added once for every
  subcommand rather than per command (D-02e), on the owner's rule that
  multiplying a common option into per-command entries is obsolete. Three
  flags still are:

  | Flag | Declared in | What repeats |
  | --- | --- | --- |
  | `--places` | 7 modules at 2026-12-24: `cli.merge_research`, `query_places`, `research`, `research_plan`, `stages`, `stop_candidates`, `worker_results` | the flag, `default=None`, and a help saying it is the run's own pass by default; most then state why that command reads it |
  | `--ascent-threshold-m` | `cli.places`, `cli.route` | the flag and its default |
  | `--bin-km` | `cli.places`, `cli.route` | the flag and its default |

  `--run` is the pattern to copy: one
  `cli.parsing.add_run_option(parser, required=...)`, the required or
  optional half of the help chosen by the argument. *The change*:
  `add_places_option(parser, why)` and its two siblings in `cli.parsing`,
  the flag, the default and the shared clause there, the per-command
  reason passed in, because that reason is the command's own and is why
  these were not shared in the first place. *Shown by*: no `--help` text
  changes but the shared clause's wording, pinned by a test; the replay
  shows no difference. The review of the whole tool surface it belonged to
  was dropped (owner, 2026-12-18).

### Tool candidates

- **A rewrite's coverage check: built in slice 10b** (owner, 2026-12-17,
  its batch 4's *Decisions* 1): `scripts/repo/rewrite_coverage.py <file>
  [--ref <commit>] [--dropped <json>]` prints the quotes, code spans,
  numbers and ids of a file's old text its rewrite lacks. Used on 10b's
  specification rewrite, where it found only build records and place names
  dropped, as intended. This slice's register triage uses it.
- **A run's errors with their messages** (slice 11's closing run's review,
  `20261221T143734Z-multi-day-alt`, 2026-12-21, § 7; placed by the owner).
  The review's table of errors (call, error, retried, how it ended) needed
  each failed call's message, and the tools give less:
  `transcript_stats.py`'s *Failed calls* gives a code or the message's
  first line, and `run_stats.py` counts statuses only. The review pulled
  the messages from the session transcript and the run's `events.jsonl` by
  two ad-hoc python scripts, and rendered `dialogue.jsonl` to text by a
  third. In that run the messages carried the finding: `field_unknown` ×6
  named the fields available at the level guessed, `amend_invalid` named
  the two lines in two `spare_time_taken` entries, `invalid_plan` the four
  `extra_forbidden` fields. **Proposal:** `transcript_stats.py --errors`,
  one row per failed call, the worker's ones included: the call, its code,
  its whole message, whether the same call followed. It would replace the
  first two scripts; the dialogue as text is a separate candidate, not
  proposed until a second review needs it.
- **The replay's differences whole** (slice 11's tasks 13 to 18, 0.79.0,
  2026-12-21; moved at its close). `replay_versions.py` cuts a changed
  value at about 80 characters, in `--json` too: route-2's backup note
  changed at 0.79.0 and its whole value had to be reasoned out from the
  other differences. A `--full` (or the values whole in `--json`) would
  replace it. Needed once.
- **A run's pages at set widths and in print** (slice 12, tasks 2 and 3,
  2026-12-23; moved at its close). Each look at the rider page and the dev
  page was by hand: a headless Chrome screenshot at 375 px (and 1200 px for
  the dev page), cut into parts to read, the page printed to PDF, and
  Pillow's check that nothing reaches the screen's right edge; done twice
  per rider page and five times for the dev page. **Proposal:** a script
  over a run's report pages and its dev page doing the three, for slice
  13's recording and any later change to the stylesheets. It needs a
  browser, so it is a development script, never a test.
