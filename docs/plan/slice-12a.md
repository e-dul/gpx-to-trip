# Slice 12a — the fifth consolidation: structure and maintenance

**Status: not started, and not designed yet.** A placeholder (owner,
2026-12-17) so the consolidation after slices 11, 11a and 12 is planned.
Its place in the sequence is PLAN.md § Slice order's: after slice 12, before
slice 13's recording and publication check.

## Why it is a slice

PLAN.md § Planning the next slice: a consolidation after every two or three
feature slices. Slices 11, 11a and 12 add the report's content core, its MD
and HTML renderers, and the stabilisation between them. This slice applies
slice 10b's structure work to what they add, so the package that slice 13
records and publishes has kept the shape 10b gave it. It changes no
product behaviour, which a replay over every scenario shows (testing § 6).

## What it would hold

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

## Moved from slice 10b (owner, 2026-12-17)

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

## Moved from slice 11 (owner, 2026-12-20)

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

## Moved from slice 11a (owner, 2026-12-23)

Slice 11a's rows for this slice; its text, with the tasks and runs named
here, is at the commit docs/plan/history.md gives.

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
- **`query-request`: a request's stop lines and locks with their ids.**
  `query-request [--version N]` would return the newest request record, each
  line as `{line, candidate_id, field, day}`, with `--field` over it, read
  alone and never re-checked (docs/development/adding-a-tool.md). On 12-23
  the planner read `request-record-v7/v10/v11/v12.json` with python four
  times and called `resolve-stops` with a made-up reading to list the ids;
  11a's closing smoke run read `request-record-v6.json` once for `day_terms`.
  11a pointed the planner at `save-request`'s `stop_lines` instead. A new
  command, not a fix (owner, 2026-12-23).
- **Whether *what is current* is worth building now** (11a's task 1,
  dropped). One rule for when a step's output still answers the newest
  request, in place of recalculating every step after each correction;
  dropped in 11a as adding a place to keep correct at every tool change
  (owner, 2026-12-22). 11a's task 1 holds the design and the 12-21 run's
  costs to compare against.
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
- **The requests' contact, set by the user.** `constants/network.CONTACT`
  is the project's planner address, fixed in code, and `USER_AGENT` sends
  it to Overpass (`overpass.py`) and to every page `prefetch.fetch` reads
  (Wikipedia's among them, where a User-Agent without a contact is
  throttled, D-11, D-80). To build at V1's pre-release cleanup: the contact
  read from an environment variable alone, the planner address removed from
  the code; unset, the User-Agent carries no contact, so a user of the
  package never sends the planner address. The owner's own development
  environment sets it. README names the variable and why to set it: without
  a contact Wikimedia counts the client as unidentified (10 requests a
  minute). Its decision (D-11 or D-80) says so. The owner (2026-12-23): «use
  planner email conditionally, when V1 pre release cleanup happens make it
  contact email in readme and set via env to OSM and Wiki requests»; «when
  it's unset is unset, so if someone uses this package doesn't use my
  planner email. Then my local dev env get this set».
- **Two closing checks for this slice's driven run.** 11a closed on a smoke
  run whose rider left food to the planner and stated no wish the plan
  could hold only as an assumption, so two of its checks are left here: the
  meal's place is the rider's pick before its services research (met in the
  12-23 driven run), and the report's *Decisions and trade-offs* names each
  wish held only as an assumption as not served (SKILL.md step 9; slice 11
  checked it offline only).
- **A worker result checked against another day's plan.** In 11a's closing
  smoke run (`20261223T170138Z-multi-day-short`, now the scenario
  `multi-day-short`) two day 1 sights plans were in flight; the second's
  brief replaced the first's (MD-3), so the first result was refused
  `worker_brief_mismatch`. The planner saved a python copy with `brief`
  null, which is checked against the run's newest plan
  (`cli/worker_results._read_review_inputs`), day 2's: its claims dated 6
  June, not 5, its retrievals counted twice, nothing said. A second copy
  named brief v2. To design: a result with no brief refused or warned where
  the newest plan is another day's or topic's; and a way for a result whose
  brief a later plan replaced to be saved. Kin: *a repair changes only what
  its refusal named* (12-11), dropped at 11a's triage as not seen since.
- **`validate-plan --field checks_passed` refused.** The short view adds
  `checks_passed` (`cli/short._failing_checks`); `--field` reads the full
  data, which lacks it, so a key the response shows is refused
  `field_unknown` (the same run, seq 84; one retry).
- **The planner read package source.** The same run read
  `src/gpx_to_trip/worker/review.py` and `request/review.py` (after the
  brief refusal, and to write an amendment) and `docs/vision.md`. A planning
  run reads commands' responses: find what answer it lacked there.
- **`schema --help` gives no example path.** Three `schema --field` tries
  into `$defs` failed before one resolved (the same run);
  `cli/parsing.FIELD_EXAMPLES` holds `propose-stages` and `query-stages`
  only.

## Moved from slice 12 (owner, 2026-12-23)

- **The agent's decisions as a list, an item a decision, each capped**
  (owner, 2026-12-23, decided; found at slice 12 task 2's look at the
  rider page).
  - *The problem.* *Decisions and trade-offs* reads as one block of about
    200 words on `multi-day-alt`'s rider page and in its MD. Nothing is
    stripped: the agent wrote it as one paragraph. In both runs holding a
    prose file (`20261221T143734Z-multi-day-alt`,
    `20261223T082700Z-multi-day-alt`) `intro`, `decisions` and `judgement`
    hold no line break; `report-prose-v3.json` equals the agent's
    `report-prose.json`. The skill's step 9 says paragraphs, line breaks
    and `- ` lists are kept (`.claude/skills/plan-trip/SKILL.md`, «Write
    plain text: paragraphs, line breaks …»), never asks for them, and
    neither run used them. `left_out`, the one section stored as a list
    (`capped_lines(LEFT_OUT_LINES)`, 8 lines), is the one the report shows
    as a list.
  - *The example* (12-23 run, report v3, 1,270 characters, under today's
    `DECISIONS_CHARS = 1300`, about 200 words at D-16's 6.5 characters a
    word), splitting on its own topics with no word changed into 8 items of
    15–45 words: the nights pinned to the recommended split; the finish
    time a hard limit for the whole day; the 19 km/h average and the
    shortened buffers; castle stops as looks from outside; the climb rule
    as chosen; lunch on days 1 and 3 as positions, the day 3 meal at its
    earlier length; lunch on day 2 at Podzamcze and the shop stop after it;
    the Okiennik read as the rock named, Lewiatan the planner's choice.
  - *Options weighed.* (1) `decisions` a list of strings, as `left_out`:
    code lays it out as a list in every view; a stored document's shape
    changes (minor version). (2) A skill line asking for a `- ` list: no
    code, and rests on the agent following one more line, where both runs
    ignored the option already stated. (3) Leave it. A list alone fixes the
    layout, not the split: a string, or a one-item list, holds the block as
    one item. A cap of 200 words an item would still take the example
    whole, being today's whole-section cap.
  - *Decided (owner):* option 1, an item suggested at about 60 words
    (≈390 characters, in the schema's description and example and the
    skill's line) and refused over 100 words (650 characters), so the
    example cannot stand as one item: a refused item is sent again split,
    never cut (D-16). *Recommended, to confirm at design:* at most 10
    items, so the section keeps a total as `left_out` does; a prose file
    written before reads a string `decisions` as one item, not refused,
    so replays and recorded runs still render.
  - *What it touches* (grep for `decisions` over `src/`, `scripts/`,
    `tests/helpers/`, the skill, docs/trip-planning/, 2026-12-23):
    `models/report.py` (`ReportProse.decisions`, `capped_text(DECISIONS_CHARS)`),
    `constants/result.py` (`DECISIONS_CHARS`), `cli/deliverables.py`
    (`_read_prose`: `decisions` made plain as text, to be made plain per
    line as `left_out`; the response's `prose.written`),
    `report/document.py` (`prose(text.decisions)`, to lay out a list),
    `scripts/testing/planner_trial.py` (`PROSE_SECTIONS`, a
    `report_prose` judge's sections and caps), the skill's step 9 and
    `schema --model report-prose --example`, D-16's caps (*Why*: «the why
    160–415 words»). `intro` and `judgement` are single blocks too and are
    not part of this item.
  - *Done when* (to set at design): L0, the example refused as one item
    and accepted as its 8; an old string read as one item. L1, a dry-run
    case carrying a list through `save-report` to the MD, the rider page
    and the graders. The agent's split is seen in the next driven run.

## Tool candidates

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
- **A plan draft from a saved plan** (the same build). An offline re-save
  of a recorded run's plan, as slice 11's last *Done when* check did, needs
  the saved plan less the fields `save-plan` fills (`PLAN_TOOL_FIELDS`),
  written by hand each time. Needed once there, and at each offline check
  of a report after a change to the plan's shape.
- **An old run's reports in two places** (slice 11, 0.78.0, seen and not
  built). A run from before 0.78.0 that gets a new report numbers it from
  1 in `report/` while its old ones stay at the top (report-v9 at the top,
  then `report/report-v1.md`). Only a replay or review on an old run's
  copy meets it; a live run is written by one version.

- **A run's pages at set widths and in print** (slice 12, tasks 2 and 3,
  2026-12-23; moved at its close). Each look at the rider page and the dev
  page was by hand: a headless Chrome screenshot at 375 px (and 1200 px for
  the dev page), cut into parts to read, the page printed to PDF, and
  Pillow's check that nothing reaches the screen's right edge; done twice
  per rider page and five times for the dev page. **Proposal:** a script
  over a run's report pages and its dev page doing the three, for slice
  13's recording and any later change to the stylesheets. It needs a
  browser, so it is a development script, never a test.

## What it deliberately leaves out

- Behaviour: any change a replay shows is a fault of the slice, but a
  stored shape this slice changes on purpose (the hours' model, § *Moved
  from slice 11*), named with `--expect`.
- The skill, the procedure and the workers' contract.

## Not decided

Its scope beyond the standing work, its tasks and order, and its *Done
when*, beyond the consolidation's own (PLAN.md § Planning the next slice):
the load re-measured, each growth named, the suite and the offline replays
passing as before.
