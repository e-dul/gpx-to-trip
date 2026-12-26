# Slice 12a — the fifth consolidation: structure and maintenance

**Status: batches 0 to 5 done (2026-12-26, 0.96.0); the close waits on the commit; scope and design decided (owner, 2026-12-24).**
The consolidation after slices 11, 11a and 12; the rows that change
behaviour moved to slice 12b (owner, 2026-12-24), so this slice changes
none and needs no run. Designed at 941965b, the design reviewed and its
findings applied, every item put to the owner answered (§ *Design*,
*Put to the owner at design*). Its place in the sequence is PLAN.md
§ Slice order's: after slice 12, before slice 12b.

**To pick up:** § *Put to the owner at the close*: every item answered
and moved; then this slice's row in history.md, PLAN.md's
orientation and § Slice order, and the file deleted after the commit
that holds its text. Batch 5's measurements are § *As built*, *Batch 5*:
no document differs, the load re-measured, 11 warnings each with its
reason; the register triage (4.2) not met, skipped by the owner.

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
None changes what a command returns or the report shows; the one stored
shape it changes on purpose, where the manifest's rows live (§ *Design*,
3.1), is shown by its own tests, since the replay compares the documents
the rows list and not the manifest.

| Batch | Tasks | Shown by |
|---|---|---|
| 0 Baseline | `replay_versions.py --repeat 3` against 7731e8d and against HEAD, which settles *the replay's time across slice 11* (§ *Moved from slice 11*); `test_doc_budget.py`'s size distribution and warnings beside 10b's (§ *Decided at scoping*, *The state at scoping*); the manifest's document rows measured on the `multi-day` replay (§ *Moved from slice 10b*, *the two costs*) | the figures recorded here |
| 1 Tools | `replay_versions.py --full`; `scripts/testing/open_copy.py`; `transcript_stats.py --errors` and `--reads`; the pages at set widths and in print (§ *Tool candidates*, *Run-review tools*); the dev page's overnight areas drawn as they are defined (§ *The dev page's overnight areas*) | each run once on a recorded run; a test where the script has one |
| 2 Code structure | the dependency table and definition map recomputed; the stop a pass carries: moved to V2 (§ *Design*, 2.2; owner, 2026-12-24); one model for hours read at a moment, `StopHours` in place of `Verdict` (no stored change, 2.3); the dev page's modules (`report/dev_page`, `dev_html`, `dev_svg`) a subpackage `dev/` at the root (2.4); `save-report`'s handler under the handler limit (2.5); the shared options `--places`, `--bin-km` and `--ascent-threshold-m` declared once (2.6, § *From the registers' triage*); the dataclass rule, the families and `cli/`'s content checked (§ *The items as found*, *A consolidation's standing work*) | `tests/repo`; the replay: no document differs |
| 3 Two designs | the manifest's document rows split from the run's description into an append-only `documents.jsonl`, rows unchanged (§ *Design*, 3.1; owner, 2026-12-24); a what-if on one day: one day built by one function that the variant's build also calls, `fit-stops` rebuilding only its day (3.2; owner, 2026-12-24) | the replay: no document differs, `fit-stops`' responses unchanged; 3.1's tests and dry-run case for the rows' new place |
| 4 Documents | the registers triaged by marks (engineering.md, future/, lessons.md, the specification), with `rewrite_coverage.py`; the specification over budget: `research.md` and `stops.md` split by topic (§ *Design*, 4.1), D-16, D-68 and D-88 rewritten as one rule each (design.md item 14), the other ten recorded (§ *Decided at scoping*, item 3); `future/v2.md` and `plan-trip/SKILL.md` under their limits; the amendment rule (design.md item 14) placed beside docs/documentation.md, its counts read again with `decision_counts.py`; what the triage finds that changes behaviour sent to slice 12b (§ *For other slices*) | `tests/repo`; the owner's marks |
| 5 Close | the load re-measured with each growth named; the closed slice files of 11, 11a and 12 checked (already deleted, each with its history.md row); this slice's row in history.md; PLAN.md | § *Done when* |

## What it deliberately leaves out

- Behaviour: any change a replay shows is a fault of the slice. The one
  stored shape it changes on purpose, the manifest's rows moved to
  `documents.jsonl` (§ *Design*, 3.1), the replay does not compare; its
  own tests show it. The rows that change behaviour are slice 12b's
  (owner, 2026-12-24).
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
  scenario shows no difference; the manifest's rows moved to
  `documents.jsonl` are shown by 3.1's own tests.
- Each of `test_doc_budget.py`'s warnings at the baseline either gone or
  kept with its reason recorded here; no `src/` module over 800 lines.
- The registers triaged: every item marked by the owner and moved, its
  move checked at both ends.

## Design (2026-12-24, at 941965b)

Each task's premise checked against the code before building, by
AGENTS.md § Working approach's table. Numbered by batch. A choice marked
*decided at design* is a build choice by design.md item 5 and stands
until the owner overrules it; the items that change a stored shape or
the slice's scope are § *Put to the owner at design*, all answered.

### Batch 0 — the baseline

Unchanged from § *Tasks*. Two figures added here, the baseline 3.1's
change is measured against (they no longer choose its direction), both
on the `multi-day` replay at HEAD: the time `Run._write_document`
and `Run.documents` take, by `cProfile` over the replay, beside the
replay's whole time; and the manifest's size and row count at the
replay's end. Measured on the latest recorded run
(`20261223T082700Z-multi-day-alt`): `manifest.json` 114,836 bytes,
252 document rows (173 `call`, 79 `version`) taking 106,993 of them,
244 with parameters, 541 `derived_from` paths, 323 artifacts.

### Batch 1 — tools

As § *Tool candidates* proposes them. *Shown by:* each run once on
`20261223T082700Z-multi-day-alt`; `--errors` and `--reads` each with a
unit test on a cut transcript (testing § 10), `open_copy.py` with one that
a `query-*` command runs on the copy and the original's manifest is
unchanged. The pages script needs a browser: a development script, no
test. The dev page's areas: a unit test that `corridor_svg` draws two
touching areas apart and each with its count, then the page rendered on
the same run and read by eye.

### Batch 2 — code structure

**2.1 The dependency table and definition map**: unchanged, by
`state_summary.py --modules` and `--definitions`.

**2.2 The stop a pass carries: moved to V2** (owner, 2026-12-24). The
design pass found the item's premise wrong (the `dict` is the stored
rule stop inside an untyped stored `schedule`, and placement grows a copy
of it); its trace, sweep, readers and options are in
docs/plan/future/v2.md § *Stops and days*, *The stop a placement pass
carries*.

**2.3 Hours read at a moment, one model.** *Rule:* a reading of a
place's mapped hours is `StopHours`, from the parser to the stored stop.

*Readers* (grep `-w Verdict` over `src/`, `scripts/`, `tests/` at
941965b, each hit read): 27 references. 19 in `hours.py` (`evaluate` and
`read_place` return one; `stop_hours`, `hours_sentence` and `shut_issue`
read one); 3 in `types/stops.py`, the class and the two that hold one,
`InReach.hours` and `StopMatch.hours`, beside its mention in that
module's docstring; 1 in `types/local_facts.py`'s docstring (the
closest type it names, to repoint); 3 in `tests/unit/test_types_stops.py`.
The 2 in `scripts/testing/grade_run.py` are the word in a message, not
the type. 35 quoted earlier was a looser count.

*Premise, corrected.* § *Moved from slice 11* calls this a stored change.
It is not. `Verdict.facts` holds the local facts as objects, but every
fact is registered in the day's `LocalFacts.cited` when the hours are
read (`hours.py:488`), and the only reader of `Verdict.facts` is
`stop_hours` (`hours.py:519`), which keeps their ids. `Verdict.to_dict`
has no caller found by grep (to confirm at build, then delete).
`StopHours` already holds the ids and `opening_hours`, the value
`evaluate` reads. So `Verdict` goes, `evaluate` and `read_place` return
`StopHours`, the `shut` property moves to it, and `stop_hours` goes;
the stored `placement.hours` is unchanged.

*Cost to check:* `evaluate` runs once per candidate in reach per stop;
a validated model per reading may slow `propose-stages`. Batch 0's
per-command times are the baseline; *decided at design:* if the replay's
`propose-stages` time grows by more than its run-to-run spread, build
with `model_construct` inside `hours.py`, whose own values need no
validation.

*Done when:* the replay shows no document differs; `Verdict` has no
reference in `src/`, `scripts/` or `tests/`; `propose-stages`' replay
time within batch 0's spread.

**2.4 The dev page's modules.** *Decided at design:* a subpackage
`gpx_to_trip/dev/` at the root (`page.py`, `html.py`, `svg.py`), not
`report/dev/`. They are the only modules under `report/` that read a run
directory (`report/dev_page.py` imports `Run`; every other `report/`
module renders content it is given), they render no part of the rider's
report, and their one reader is `scripts/inspect/dev_page.py`. 10b's
family rule is a family of three at the root made a subpackage; these
three are one family by their reader. By
`move_definitions.py --module`. *Done when:* `tests/repo` passes, the
three test files renamed with them, `dev_page.py` writes the same page
on `20261223T082700Z-multi-day-alt` (byte-equal).

**2.5 `save-report`'s logic out of `cli/`** (the scoped task; owner,
2026-12-24: the recommendation taken, as built below). *Premise,
checked line by line* (`cli/deliverables.py:121-255`, `:302-420`): the
handler is the run's reads (plan version and row, validation, pass,
prose, the plan's parts, the previous plan), its writes (prose, maps,
page, revision) and the response, and calls into `report/` for the
content, the issues and the template. Three helpers were taken for
logic at the review; read whole, they are:

- `_stop_counts` and `_register_counts`: `StopCounts` and `Register`
  (`types/report.py:201`, `:307`) written as the response's figures,
  field by field. Logic about a type, kept in `cli/`.
- `_changed_since`: a read of the previous plan version from the run,
  then `correction_reach.days_compared`, which is already outside
  `cli/`. A read: it stays in `cli/`.

*The change.* `_stop_counts` and `_register_counts` become `to_dict`
on `StopCounts` and `Register`, the convention the repository's records
follow (`Verdict.to_dict`, `StopPlan.to_dict`,
`EffortModelMinutes.to_dict`), so the logic leaves `cli/` for the types
it describes. *Decided at design,* against the recommendation's words
(«moved to `report/`»): `types/report.py`, not `report/`, because a
type's own figures belong with the type and a module of two
serialisers in `report/` would hold nothing else. The reads at the top
of the handler (plan version, plan row and `built_from`, validation and
verdict, pass, `_plan_parts`, `_changed_since`, over-limits) are
gathered by growing `_PlanParts` (line 335) and `_plan_parts` into the
report's inputs, not by a new type (design.md item 11). Nothing else
leaves `cli/`; `cli.deliverables`' fan-out of 25 is re-measured at the
close and named.
*Done when:* the handler under 120 lines and no helper in
`cli/deliverables.py` computes from a type what the type could say;
`save-report`'s response unchanged (the replay shows no document
differs, and the `multi-day` replay's `save-report` responses compared
by `--json`).

**2.6 Options declared once.** As § *From the registers' triage* gives
it; counts re-checked at 941965b: `--places` in the same 7 modules,
`--bin-km` and `--ascent-threshold-m` in `cli.places` and `cli.route`.
*Done when:* each flag declared once in `cli.parsing`; a unit test pins
the shared clause; no `--help` text changes but that clause (diffed over
every command's `--help --verbose`); the replay shows no difference.

**2.7 The standing checks** (dataclass rule, families, `cli/`'s
content, module sizes): unchanged; the nearest to 800 lines
(`resolve` 775, `report.dev_page` 774, `cli.places` 761, `utils.geo`
750) re-read at the close.

### Batch 3 — two designs

**3.1 The manifest's document rows: split from the run's description,
and appended.** *Rule:* `manifest.json` describes the run; the document
rows are a log in `documents.jsonl`, one line appended per document
written, never rewritten. *Decided (owner, 2026-12-24), § Put to the
owner at design, item 2.*

*The problem.* The manifest holds two things with different lives in one
file: the run's description (id, status, model, commit, inputs, and at
close the file list), written at `new-run` and at `close-run`; and one
row per document written, 252 on `20261223T082700Z-multi-day-alt`. The
rows are already an append-only log: `runs.py:354` is their one writer
and only adds one, and `close_run` (`runs.py:652`) changes the
description, never a row. But the log is stored as one document,
rewritten whole on each write: `_write_document` reads it through
`documents()`, adds the row, and `update_manifest` (`runs.py:459`) reads
and writes it again. With 252 rows that is two reads and a write of
about 110 KB per document, so the cost grows with the square of the
documents written; and `documents()` and `latest_document()`, called
from 81 places in `src/` and `scripts/` (21 in `report/dev_page.py`, 10
in `cli/support.py`), parse it again on each call. 10b measured 11 % of
the `multi-day` replay's time in the writes, before it took the file
list out (§ *Moved from slice 10b*). The read-change-write could also
lose a row where two processes write one run at once (a worker's
`save-worker-result` beside a coordinator's command): each reads the
old list and the last write drops the other's row. *Not observed* in
any run or review; read from the code. Appending removes that race and
not the other: `_next_number` reads the folder, so two writers of one
series can still take one number. Neither is a reason for the change;
the structure and the cost are.

*The example*, from `20261209T160114Z-single-day` (0.57.0, 113 rows,
139 artifacts). Today, `manifest.json`:

```json
{
  "run_id": "20261209T160114Z-single-day",
  "created_at": "2026-12-09T16:01:14+00:00",
  "tool_version": "0.57.0", "planner_model": "sonnet", "planner_effort": "high",
  "source_commit": "1f4a025…", "source_dirty": true,
  "status": "complete", "closed_at": "2026-12-09T16:32:37+00:00",
  "inputs": {"track": "input/single-day.gpx"},
  "artifacts": [ …139 paths… ],
  "documents": [
    {
      "path": "input/request-record-v2.json",
      "kind": "request-record",
      "discriminator": null,
      "numbering": "version",
      "number": 2,
      "parameters": {"record": "runs/…/drafts/amendment-v2.json", "amend": true},
      "derived_from": ["input/request-record-v1.json"],
      "written_at": "2026-12-09T16:09:37+00:00",
      "supersedes": "input/request-record-v1.json"
    },
    …112 more
  ]
}
```

After: `manifest.json` the same less `documents`, written at `new-run`
and `close-run` only; `documents.jsonl` the rows, each unchanged, one a
line:

```
{"path": "input/request-record-v2.json", "kind": "request-record", "discriminator": null, "numbering": "version", "number": 2, "parameters": {"record": "runs/…/drafts/amendment-v2.json", "amend": true}, "derived_from": ["input/request-record-v1.json"], "written_at": "2026-12-09T16:09:37+00:00", "supersedes": "input/request-record-v1.json"}
{"path": "workers/worker-result-research-services-001.json", "kind": "worker-result", "discriminator": "research-services", "numbering": "call", "number": 1, "parameters": {"worker": "research-services", "research_plan": 1}, "derived_from": ["workers/research-plan-001.json", "workers/brief-research-services-v1.json", "places/places-001.json", "places/sources-001.json"], "written_at": "2026-12-09T16:12:05+00:00"}
```

*The change.* `Run._write_document` appends the row to
`documents.jsonl`; `Run.documents` reads that file on each call, as it
reads the manifest today, so it sees every process's appends.
*Decided at design:* no cache. Caching the rows for a command is the
rejected option below with the case it adds (rows another process
appends during the command), and after the split a read parses only the
rows, not a rewrite's worth of file. If the change's timing (below)
shows the reads still a cost, the cache is a later step with that case
stated. `update_manifest` loses its `documents` caller.
`RunManifest` loses `documents`; `ManifestDocument` stays, as the
model of one line, the repo test validating a real run's
`documents.jsonl` against it as it does the manifest today. D-45
(the manifest carries a row per document) amended to the rows' new
place, rewritten as one rule (design.md item 14); run-layout.md gains the
file. The one other writer of rows, `scripts/testing/planner_trial.py:238`,
which removes rows to roll a copy of a run back for a trial, rewrites
`documents.jsonl` instead: a test's setup, not a run's write.

*Readers to change* (`manifest["documents"]`, `.documents(`,
`latest_document(` by grep over `scripts/` and `tests/helpers/` at
941965b): `grade_run`, `extract_scenario`, `restart_summary`,
`run_stats`, `replay_versions`, `replay_scenario`, `smoke_run`, `probes`,
`record_responses`, `worker_trial`, `planner_trial`; and the recorded
scenarios' fixtures, which each hold a manifest. *Decided at design:*
the scripts read the rows through `Run.documents`, never the file, so
the shape is known in one place; the fixtures are converted once by a
script run at the build. The runs in `runs/` closed before the change
are still read by the review scripts (`grade_run`, `run_stats`,
`dev_page`); `Run.documents` reads a manifest's `documents` where a run
has no `documents.jsonl`, the one place the old shape is kept, with its
reason in the docstring. *To check at build:* whether a command reads a
closed run's rows (its answer settles whether that fallback is for the
scripts only).

*The replay across the change.* `replay_versions.py` replays `--ref`'s
package and the working tree's, but its harness is the working tree's
in both (`replay_versions.py:8-15`): the old version's runs, written in
the old shape, are read by the new harness. Its `documents()`
(`replay_versions.py:213`) lists a run's documents from
`grade_run.Run(run).rows`, which reads `manifest["documents"]`
(`grade_run.py:67-68`). So `grade_run.Run` reads its rows through the
package's `Run.documents`, whose fallback reads the old side; then
both sides list the same documents, compared as before. The replay
compares the documents the rows list, never the manifest itself, so the
rows' new place shows no difference there, and `--expect` has nothing
to name: the change is shown by the tests in *Done when*, not by the
replay. A replay against the slice's first commit listing fewer
documents on either side is the fault to watch.

*Options considered and rejected*, with what each adds and removes:

- **Read once per command, the file as it is.** `Run` keeps the parsed
  rows after the first read. No stored change. Removes the repeated
  parsing, keeps the rewrite per write and the lost-row race, and adds
  a case: a cache kept right across processes. Rejected: it adds a case
  to save part of a cost the split removes whole.
- **Slimmer rows.** `numbering`, `number` and `supersedes` dropped as
  readable from the path (`-vN` a version numbered N superseding
  `-vN-1`, `-NNN` call N). Measured: 11.1 % of the rows' bytes on both
  runs (106,489 → 94,708 on `20261223T082700Z-multi-day-alt`, 44,996 →
  39,986 on `20261209T160114Z-single-day`); `parameters` and
  `derived_from`, which no name holds, take 42–44 %. After the split a
  row's size costs only the one read per command, so the saving is
  negligible; the gain left is one fact not stated twice, and one
  function writes both, so they cannot drift today. The cost: `number`
  read 10 times in `src/` and 17 in `scripts/`, `supersedes` 3 times in
  `src/`, moved to a function reading the name, and D-45 amended for
  it. Rejected for this slice (owner, 2026-12-24).
- **The names as the index**, the rows only for what a name cannot hold
  (`parameters`, `derived_from`, `written_at`). Rejected while building
  the example: `kind` and `discriminator` cannot be read back from a
  name, since the run above holds the kinds `prefetch` and
  `prefetch-raw`, so `prefetch-raw-x-001.json` is kind `prefetch-raw`
  with discriminator `x` or kind `prefetch` with discriminator `raw-x`.
  The numbering is the directory's already (`_next_number`,
  `runs.py:401`, scans the folder, so a file the manifest never
  recorded still cannot be overwritten); the rows stay the index for
  kinds.

*Batch 0's figures* (the share of the replay's time in
`_write_document` and `Run.documents`) no longer choose the direction;
they are recorded, and the replay after the change is measured beside
them.

*Done when:*

- `replay_versions.py --ref <the slice's first commit>` over every
  scenario shows no difference, each side listing the same documents
  (the count per scenario recorded beside batch 0's).
- Unit (testing § 2): a write appends one line and leaves
  `manifest.json` unchanged; `Run.documents` and `latest_document`
  return on a new run what they return on an old one holding the same
  rows in its manifest (the fallback); `grade_run.Run` lists the same
  rows on both.
- A dry-run case (testing § 6) carries a run through every command to
  `close-run`, then `grade_run.py`, `run_stats.py` and `dev_page.py` on
  it; the same three on `20261223T082700Z-multi-day-alt`, an old run,
  answer as before.
- The repo test validates a real run's `documents.jsonl` against
  `ManifestDocument`; D-45 counted with `decision_counts.py` before and
  after.
- Timed, as 3.2: the `multi-day` replay's time in `_write_document` and
  `Run.documents` beside batch 0's, by the same `cProfile` run, before
  the change is kept; a change that is not faster goes back to design.

**3.2 A what-if on one day** (owner, 2026-12-24: built in this slice;
design pass 2026-12-24). *Rule:* a day is built by one function from
that day's inputs, and a variant is its days built in order plus the
figures across them; `fit-stops` rebuilds only the day it prices and
takes the variant's other days as the current variant holds them.

*What a day's build depends on* (`stage/proposal.py:119-217`, read at
941965b): its span (from the split and the view), the night area at its
end and at its start (from the split and `day_ends`), the request's
terms for its number, the candidates, the stop context, `area_h`, and
the adjustments for that day (`adjust_variant` groups them by day,
`stage/adjust.py:65`). Nothing passes from one day's build to the next:
`previous` and `mean_ascent` feed only `DayCharacteristics`, which read
no candidate, and the variant's figures (`meets_hard_limits`, longest
day, breaches, detour total) are read from the built days afterwards.
`with_daylight` reads each day alone (`stage/readings.py:214`). A place
one stop takes is kept from another stop of the same day only
(`taken_elsewhere`, `stops/match.py:177`).

*What `fit-stops` does with the build* (`cli/adjust.py:322-400`):
`current_variant` builds the whole adjusted variant once where an
adjustment exists (`cli/support.py:344`), for the day's bounds; then
for each prefix of the draft `apply_adjustments` builds the whole
variant again, and the call reads, from each: the day (its schedule and
stops), `spare_time` of the variant filtered to the day (which reads
that day and its `day_characteristics`), and from the last
`research_pick_readings` of the variant filtered to the day, which
collects the places taken by **every** day's stops (`variants.py:413`).
The issues of a build are read only where it fails.

*The change.* `build_day`, the loop body of `build_variant`, which
calls it. `adjust_variant` gains the day to build: it checks the whole
set of adjustments as today (no build needed for that), and builds that
day only. `fit-stops` takes the current variant once, as today, and for
each prefix replaces its day by the day built with that prefix
(`model_copy` of the variant), so `spare_time` and
`research_pick_readings` read a whole variant.

*The sweep*, a column for each input the one-day path does not rebuild:

| Input | Today (whole variant per prefix) | One day per prefix | Same |
|---|---|---|---|
| a valid adjustment on another day | applied in each rebuild | applied in the current variant's build | yes |
| an invalid adjustment on another day | refused (`adjust_variant` checks all) | refused: the whole set still checked | yes |
| a draft stop inside its day, start ≤ km < end | on the day | on the day | yes |
| a draft stop at the day's start km | the day's (`stop_on_day`, `day/stops.py:214`) | the same | yes |
| a draft stop at the last day's end km | the last day's | the same | yes |
| a draft stop at a non-last day's end km | accepted by `price_stops` (inclusive bound, `stops/fit.py:70`) but placed on the **next** day; the priced day's figures leave it out | the priced day leaves it out as today; the next day, taken from the current variant, lacks it | the day's figures yes; `research_pick_readings` differs where that place is also a research pick (taken today by the next day's stop, reported after) |
| a draft stop that a line already resolved to (`_stands_in_for`) | the line's candidate dropped from every day | the same candidates; only its day rebuilt | yes: the place is in the priced day (`price_stops`' bound), so the line's stop is too, but at the boundary above |
| a draft stop that folds a break an adjustment settles | **crashes**: `KeyError` at `day/stops.py:509` | crashes alike (same `place_stops`) | yes, both wrong |
| `day_characteristics` | rebuilt, unchanged by candidates | the current variant's | yes |

*The two faults the sweep found*, both before this change and both
behaviour, moved to slice 12b § *From slice 12a*, rows 4–5 (owner,
2026-12-24):

- **A draft stop at a non-last day's end kilometre is priced for one day
  and placed on the next.** `price_stops` accepts `day.start_km ≤ km ≤
  day.end_km`; `stop_on_day` gives a kilometre at `to_km` to the next day
  unless the day is the last. A planner who types the day's end
  kilometre as a stop's `at_km` gets day N's figures without the stop.
  Not tried on a run; read from the two bounds. The fix (one bound for
  both) would also remove 3.2's one difference above.
- **`fit-stops` crashes where a draft stop folds a break that the newest
  adjustment names.** Reproduced at 941965b on the `multi-day` scenario's
  replay (a scratch copy): a one-stop draft at km 2 or km 20 of day 1
  folds the rest mark at 1.00 h into the drafted stop (D-85), the newest
  adjustment settles `d1-rest-1.00h`, and `place_stops` raises
  `KeyError: 'd1-rest-1.00h'`, a traceback, no response. The same draft
  at km 45 answers. `adjust_variant` checks a `break_id` against the
  selected variant, not against the day the prefix builds. What the
  agent should be told (the break gone, the settle not carried, D-89) is
  12b's to design.

*The cost.* Today, with an adjustment, a call builds the variant
(prefixes + 2) times; after, once and then (prefixes + 1) single days.
The slowest recorded call (a four-stop draft, three days) goes from 18
day builds to 8. Not timed on a prototype: *Done when* asks for the
replay's `fit-stops` time beside batch 0's before the change is kept,
and the change is reverted if it is not faster.

*Done when:*

- `build_variant` calls `build_day`; `fit-stops` builds only its day per
  prefix (a unit test counts the `build_day` calls).
- Unit (testing § 2): for each scenario's selected variant, each day
  built alone equals the variant's day (`DayPlan` equal).
- Dry-run cases (testing § 6), one per sweep row no scenario holds: an
  adjustment on another day, valid and invalid; a draft stop at a day's
  start km and at the last day's end km; each answers as at the slice's
  first commit. The non-last day's end km and the folded settled break
  are 12b's: the first recorded with its known difference, the second
  with its crash, so 12b's fix shows as a change.
- The replay shows no document differs and every `fit-stops` response
  unchanged; its time over the replays' `fit-stops` calls recorded
  beside batch 0's.

### Batch 4 — documents

**4.1 The specification split by topic** (the owner's (a), § *Decided at
scoping*, item 3). *Decided at design*, by the entries' lines at 941965b:

| File | Entries | Lines |
|---|---|---|
| `research.md`: the plan, its budget, the days | D-29, D-36, D-36a, D-64, D-67, D-70, D-71, D-106, D-109 | 488 |
| `workers.md` (new): briefs, results, sources, claims | D-12, D-17, D-37, D-41, D-76, D-77, D-77a, D-79, D-79a, D-91, D-96 | 523 |
| `ranking.md` (new): what research gets, the ranking and the prefetch | D-19, D-78, D-78a, D-78b, D-80, D-80a, D-80b, D-80c | 338 |
| `stops.md`: a day's stop time and the merge | D-14, D-14a, D-33, D-38, D-39, D-85, D-89, D-90, D-107 | 506 |
| `placement.md` (new): a stop at a place | D-25, D-26, D-40, D-40a, D-55, D-55a, D-65, D-86, D-87, D-88 | 637 before D-88's rewrite |

Read against docs/documentation.md (its opening, on a layer split by
topic; § *How a document stays current*): a decision is cited
by bare id, never by file, so moving an entry breaks no citation, and
`tests/repo/test_specification_index.py` keeps the index's table and the
files in step. Entries move whole (an entry outgrowing one decision
splits into lettered ids, not cut; none is split here); the index's
file table gains the three files, each named for its topic as the
others are, and §9's rows name each entry's new file. A path to
`specification/research.md` or `stops.md` anywhere else is a citation by
file, which the rule forbids: grep over `docs/`, `.claude/`, `src/`,
`scripts/` and `tests/`, each hit made a bare id or the index. Then D-16, D-68 and D-88 rewritten as one rule each (design.md
item 14), with `rewrite_coverage.py` on each and `decision_counts.py`
before and after. *Done when:* `tests/repo` passes (the doc budget and
link checks), the two file warnings gone, the three entries under 75
lines or kept with their reason here.

**4.2 to 4.4** — the register triage, `future/v2.md` and `SKILL.md`
under their limits, the amendment rule beside docs/documentation.md:
unchanged from § *Tasks*.

### Put to the owner at design

1. **Build the one-day build in this slice, or record it.** `fit-stops`
   builds the whole variant once per prefix of a draft; reading the
   build shows each day depends only on its own inputs, so the loop's
   body can be one function the variant's build also calls, and one day
   built alone is then the variant's day by construction (3.2). It adds
   no case and removes the rebuild of the other days (15 day builds → 5
   on the slowest recorded call). The time is no bottleneck (5.74 s over
   10 calls); the reason is that every later «the day with this changed»
   reuses it. Recommended: build it here, batch 3, since it changes no
   stored shape and a replay shows it. The alternative is a note in
   engineering.md with this design. *(what-if, § Moved from slice 11a)*
   **Answered (owner, 2026-12-24): built in this slice, batch 3.**
2. **The manifest's document rows: which direction.** Each document
   written reads and rewrites the whole manifest (110 KB, 252 rows on
   the latest run), because a log that is only ever appended to is
   stored as one document. Options: cache the read (no stored change;
   adds a cross-process cache case); slim the rows; split the rows into
   an append-only `documents.jsonl`. The slimming was measured at
   11.1 % of the rows' bytes, negligible once rows are appended, for
   about 30 readers moved; the names as the index fail because a kind
   cannot be read back from a name (`prefetch` beside `prefetch-raw`).
   Recommended: the split and the append alone, rows unchanged, whatever
   batch 0 measures (3.1). *(manifest rows, D-45)* **Answered (owner,
   2026-12-24): the split and the append, rows unchanged; the slimming
   rejected for this slice.**
3. **The stop a placement pass carries: in this slice, or V2.** The
   item assumed the `dict` a stop passes through is working data; it is
   the stored rule stop (13 keys, the same on all 175 stops of the 16
   scenarios' replays) inside a `schedule` that is itself an untyped
   `dict` in storage, and placement then copies it and grows the copy
   into a planned stop by setting keys in three modules. Typing the
   stored stop alone adds one or two types, removes none, and leaves
   the pass's `dict`; typing the pass too rewrites about 2,150 lines of
   the placement core for no stored or rider-visible gain; no run or
   review has shown a fault from it. Recommended: V2, with the typed
   `schedule` as its first step (2.2). *(working stop, § Moved from
   slice 11)* **Answered (owner, 2026-12-24): V2;** moved to
   future/v2.md § *Stops and days*, *The stop a placement pass carries*.

## As built

### Batch 0 — the baseline (2026-12-26, 0.95.0, at 22ae6fd)

No `src/` change. Raw outputs in the session's scratch folder, not kept;
the figures are here.

**The replay's time across slice 11: it does not hold.**
`replay_versions.py --ref 7731e8d --repeat 3`, medians, over the 14
scenarios both sides hold (`multi-day-alt` and `multi-day-short` are new
since, so the whole replay's wall time does not compare):

| Command | 7731e8d | 22ae6fd | |
|---|---:|---:|---|
| `propose-stages` | 9.62 s | 9.02 s | −6 % |
| `resolve-stops` | 4.25 s | 4.13 s | −3 % |
| `find-places-along-route` | 3.96 s | 3.82 s | −4 % |
| `rank-candidates` | 2.62 s | 2.32 s | −12 % |
| `save-research-plan` | 1.17 s | 1.06 s | −9 % |
| `export-days` | 1.14 s | 1.00 s | −12 % |
| `save-plan` | 1.06 s | 0.94 s | −11 % |
| `fit-stops` | 0.26 s | 5.38 s | the what-if (3.2) |
| `save-report` | 0.22 s | 1.80 s | the maps, profiles and page (slices 11, 12) |
| Every command | 28.60 s | 33.76 s | +5.16 s, all of it `fit-stops` and `save-report` |

The other commands together 28.08 → 26.44 s, −6 %; each within ±12 %,
`merge-research` (+7 %) and `select-variant` (+17 %) the two slower, both
under 0.31 s. The 0.77.0 measurement (38.1 against 30.4 s, every command
15–25 % slower) was one replay a side and is not reproduced: no commit
search is needed. 7731e8d's own three passes took 26.9–36.9 s wall, the
machine's drift. Every scenario held on both sides.

**The spread**, `--ref HEAD --repeat 3` (the same code both sides), all
16 scenarios: the whole replay 63.2 s (57.8–63.5) and 64.1 s
(63.0–64.5); per command, the two sides' medians within 3.5 % but
`adjust-variant` (1.08 against 1.18 s, 8.9 %). `new-run` reads 0.04
against 0.17 s on every comparison, the working-tree side always the
slower: the harness's, not the code's (to read in batch 1, not a
spread). The figures 2.3 and 3.x are judged by, 16 scenarios:

| Command | Median | | Command | Median |
|---|---:|---|---|---:|
| `propose-stages` | 14.91 s | | `rank-candidates` | 3.76 s |
| `fit-stops` | 9.25 s | | `save-research-plan` | 2.07 s |
| `resolve-stops` | 7.53 s | | `save-plan` | 1.42 s |
| `find-places-along-route` | 4.89 s | | `export-days` | 1.36 s |
| `save-report` | 3.97 s | | `adjust-variant` | 1.08 s |

**A fault in the replay, found by the spread.** The same code on both
sides reported documents differing: each report's «written by
gpx-to-trip 0.95.0 on 2026-12-26 09:55 UTC» line (every scenario), and
`repairs[].now` in the worker results of `multi-day-alt` and
`multi-day-short`, where the two replays crossed a minute. The module's
claim «two replays of one version differ in none» is false for these
two; every later batch's *no document differs* reads through it. Fixed
in batch 1, first.

**The manifest's rows** (3.1's baseline). `cProfile` over
`replay_scenario.py tests/fixtures/scenarios/multi-day` (98 commands,
30.7 s profiled): `Run._write_document` 0.61 s cumulative over 212
writes (its `update_manifest` 0.18 s), `Run.documents` 0.39 s over 1,140
calls, of which 0.06 s inside the writes (`latest_document` 314 calls,
0.10 s); together about 0.95 s, 3 % of the replay, against 11 % before
10b took the file list out. The replay's manifest at its end: 86,869
bytes, 212 rows (143 `call`, 69 `version`), the rows 91,216 bytes as
compact JSON. 3.1 is the structure's change, not the time's: the
direction was not chosen by this figure.

**The size distribution** (`test_doc_budget.py`, beside 10b's batch 0,
the one distribution 10b recorded; the limits are 0.3's but for
SKILL.md's own, 2026-12-21):

| Kind | Items | Lines | Median | p90 | Largest | Over |
|---|---:|---:|---:|---:|---|---:|
| `plan-trip/SKILL.md` (own limit) | 1 | 1,201 | | | | 1 over 1,200 |
| `docs/specification/*.md` | 10 (10) | 6,203 (5,307) | 517.5 (473.5) | 1,149 (970) | research.md 1,355 (1,155) | 2 over 1,000 |
| `docs/trip-planning/**/*.md` | 14 (14) | 1,902 (1,859) | 107.5 (105) | 276 (276) | procedure/research.md 289 (283) | 0 |
| `docs/development/**/*.md` | 18 (18) | 3,517 (3,420) | 176 (170) | 411 (411) | workflow/skill.md 473 (473) | 0 |
| `docs/plan/**/*.md` | 11 (12) | 5,159 (5,496) | 172 (234.5) | 862 (1,569) | future/v2.md 2,331 (2,027) | 1 over 2,000 |
| `.claude/**/*.md` (SKILL.md apart) | 8 (8) | 695 | 86.5 (84) | 126 | dev/design.md 126 | 0 |
| `*.md` | 5 (5) | 787 (785) | 138 (129) | 361 (368) | PLAN.md 361 (368) | 0 |
| `docs/*.md` | 2 (2) | 305 (292) | 152.5 (146) | 179 (166) | documentation.md 179 (166) | 0 |
| `src/gpx_to_trip/**/*.py` | 166 (131) | 50,714 (44,975) | 251.5 (294) | 642 (660) | resolve.py 775 (cli/stages.py 980) | 0 (6) |
| Specification entries | 134 (133) | 5,794 (4,900) | 41.5 (36) | 75 (64) | D-16 116 (D-68 86) | 13 (3) |
| `cli/` handlers | 273 (252) | 7,395 (6,987) | 19 (21) | 61 (57) | `_handle_save_report` 133 (`_fetch_category` 111) | 1 (0) |

10b's figures in brackets. The 18 warnings are the 18 at scoping, by
name (§ *The state at scoping*); `future/v2.md` 2,270 → 2,331 since, by
the moves of 2026-12-24 and -25.

### Batch 1 — tools (2026-12-26)

No version bump: nothing a run records changes (the dev page is written
beside a run by a script, never into it). `uv run pytest`: 3,477 passed;
`ruff check` clean.

- **The replay's normalisation** (batch 0's fault).
  `replay_scenario._normalised`, the one both replay scripts compare
  through, now leaves out a repair's `now` where the field it repaired is a
  clock key (a worker's date stamped at saving, D-96) and the report's
  `written … on <time> UTC` (`WRITTEN_ON`). *Shown by* two tests, and on
  the case: `multi-day-alt` replayed at 10:03 and 10:04, `compare` empty.
  Readers (`_normalised` and `differences` over `scripts/`, `tests/`):
  `replay_versions.compare`, `replay_scenario.against_run`,
  `run_benchmark.py:787` and `test_workflow_regression.py:85` (the last
  two `differences` only, unchanged by the default width).
- **`replay_versions.py --full`**: `differences` takes a width (80 by
  default, None whole), passed through `compare` and `report`. A test; run
  once, route-2 against 7731e8d: 34 of 366 lines over 200 characters, the
  longest a stop's notes whole, the kind 0.79.0 had to reason out.
- **`scripts/testing/open_copy.py <run> <dir>`**: the run copied under its
  own name, the manifest's status `in_progress` and `closed_at` removed.
  A test: `query-places` refused (`run_closed`) on a closed run answers on
  its copy, the original's manifest byte-equal. Run once on
  `20261223T082700Z-multi-day-alt`: the copy answers `query-places`, the
  original still refuses.
- **`transcript_stats.py --errors`**: each failed call of every agent, its
  codes, whether a call of its class followed, the whole message (each
  error issue's `code: message`, from the envelope's issue order, else the
  harness's text) and the call as sent; the whole message is a new field
  of `Call`. On the 12-23 run (`b6d9ec39`): 9 failed calls, 8 followed.
- **`transcript_stats.py --reads`**: each JSON file a shell call read,
  classed by where the transcript shows it came from (*saved response*: a
  command's stdout redirected to it; *own*: a `Write`, `Edit`, shell
  redirect or Python `open(…, 'w')`; *run document*: else under `runs/`;
  *other*), after `$VAR`, `os.environ['TMPDIR']` and Python's `R + '…'`
  are expanded, each use by the value last assigned before it. A file the
  call also writes is an edit, not a read. On the 12-23 run: 48 reads in
  41 calls (saved response 29, run document 10, own 9); before edits were
  left out, 65 in 45 calls, the review's grep count. A test on a cut
  transcript, one of each class.
- **`scripts/inspect/pages.py runs/<run>`** (`uv run --with pillow`):
  the newest rider page (`--all` every one) and the dev page in headless
  Chrome; screenshots at 375 px (the dev page 1200 px too), trimmed and cut
  into parts of 1,600 px; the elements past the window's right edge,
  measured in a copy of the page by a script added to it, apart from boxes
  that scroll their content in place; the print to PDF and its page
  count. No test (a browser). *Decided while building:* overflow measured
  in the page rather than by Pillow on pixels, so the element is named and
  a table scrolling in place, as `report/html.py:25` means it to, is not
  counted. Run once on a replay of `multi-day-alt` (the recorded run
  predates the HTML report): the rider page, 375 px: nothing past the
  edge, 4 tables scrolling in place, 16 PDF pages; the dev page, 1200 px:
  nothing past the edge, 27 PDF pages.
- **The dev page's overnight areas.** `corridor_svg` takes each area's
  places to stay (`candidates`, None drawn «unknown») and draws the bands
  yellow and pink in turn, ends cut square (a round cap reached 4.5 px into
  the next area), each labelled with its count, above and below the track
  in turn; the page's note says so. A unit test of two touching areas and
  an unknown count. Rendered on `20261223T082700Z-multi-day-alt` and read
  by eye: the eight runs of touching areas read apart, each count beside
  its band (the 22 areas with one place show 1).

*Seen and not built:*

- The dev page at 375 px: 32 tables run past the edge (the rider page's
  `table { display: block; overflow-x: auto }` is not in the dev page's
  stylesheet). The page is read at a desk at 1200 px, where nothing
  overflows. For the owner: a line in the dev page's stylesheet, or left.
- Where areas crowd (km 55–59, 145–151) two counts can overlap; the table
  under §4 holds them all.
- `multi-day-short` differs from its tracked baseline (`/steps[27][3]: 8
  items, now 9` and six more), a warning at HEAD too (checked by stashing
  this batch); not this slice's change. Its baseline is rewritten only as
  a reviewed change (testing § 8): for the owner, with slice 12b.
- `new-run` times 0.04 against 0.17 s in every comparison: the
  working-tree side runs its three `git` calls in a checkout
  (`cli/run.py:82-86`), the `--ref` side from a `git archive`. The harness's.

*Tool candidates:* none new. The per-command times over the scenarios
both sides hold were read from `--json` by a scratch script, once.

### Batch 2 — code structure (2026-12-26)

0.95.1 (owner, 2026-12-26: a patch): no stored document, response or
issue changes; the one text a caller sees changed is nine commands'
`--help` (2.6). `uv run
pytest`: 3,480 passed, 1 skipped; `ruff check` clean (`ruff format
--check` flags `docs/plan/future/research/router-cascade.md`, at HEAD
too). `replay_versions.py --ref HEAD` over the 16 scenarios after 2.3 to
2.6: no document differs, every scenario held on both sides.

- **2.1** `state_summary.py --modules` before the batch: largest fan-out
  `cli.deliverables` 25, then `cli.app` 23 and `day.stops`, `cli.support`
  22; largest modules `resolve` and `report.dev_page` 775, `cli.places`
  761, `utils.geo` 750. After: the same fan-outs, `cli.places` 755 (2.6),
  `dev.page` 775. `--definitions cli.deliverables` read for 2.5.
- **2.3** `Verdict` gone: `evaluate` and `read_place` return `StopHours`
  (`hours.py`), which gains the `shut` property; `Reading` moves from
  `types.stops` to `models.stops` beside it; `stop_hours` gone, its two
  callers (`stops/decided.py`, `stops/match.py`) store the reading as
  read; `InReach.hours` and `StopMatch.hours` are `StopHours`.
  `read_place`'s readings that add facts are `model_copy` of the value's
  reading, the facts as ids (each already in `LocalFacts.cited`).
  `Verdict.to_dict`'s one caller was a test (`test_hours.py`), now
  `model_dump`, which also pins `opening_hours`; `test_local_facts.py`
  reads the cited facts through the ids. *Readers* (`-w Verdict`,
  `stop_hours(` over `src/`, `scripts/`, `tests/`): none left but
  `grade_run`'s word; architecture.md's `types` row and
  `types/local_facts.py`'s docstring repointed. *Time*, `--ref HEAD
  --repeat 3`: `propose-stages` 15.67 → 15.50 s, the whole replay's
  medians 66.6 → 65.3 s; no `model_construct` needed. No document
  differed.
- **2.4** `report/dev_page`, `dev_html`, `dev_svg` → `dev/page`, `html`,
  `svg` by `move_definitions.py --module`, the three test files renamed
  (`tests/unit/test_dev_*.py`), `dev/__init__.py` a docstring;
  architecture.md names `dev` a family by its one reader, its rows
  renamed; `test_architecture.FAMILIES` gains `dev`. `dev_page.py` on
  `20261223T082700Z-multi-day-alt` writes the same page, byte-equal
  (`cmp`).
- **2.5** `StopCounts.to_dict` and `Register.to_dict` in
  `types/report.py` replace `_stop_counts` and `_register_counts`.
  `_PlanParts` holds every read about the plan (version, path,
  `built_from`, validation, pass, the plan, the merge, `done_for`,
  `changed`), with `verdict` and `over_limits` as properties; `_metadata`
  takes it. The handler 133 → 117 lines. *Decided while building:* the
  prose is read after the plan's reads, not before; both only read, so
  the response differs only where the prose is refused and the plan
  cannot be parsed, a crash either way. `save-report`'s three responses
  on the `multi-day` replay, captured under HEAD and the working tree by
  a scratch wrapper around `replay_scenario.replay`, differ only by the
  run's id and folder.
- **2.6** `add_places_option(parser, why, default)`,
  `add_bin_km_option(parser, default, of, why)` and
  `add_ascent_threshold_option(parser, why)` in `cli.parsing`; the ten
  declarations replaced. `--help --verbose` of all 31 commands diffed
  before and after, nine differ: the seven commands' `--places` now open
  «A discovery pass in the run, a places.json find-places-along-route
  wrote (default: the run's newest)» («the run's own» in three before,
  the same document: `document_read` takes the newest); `propose-stages`
  keeps its own default (the pass the route-bins table was built from);
  `inspect-route`'s and `find-places-along-route`'s `--bin-km` «Width of
  one bin of <what>, in km», their defaults kept (1.0 and 15.0);
  `--ascent-threshold-m` the route's sentence in both, `find-places`
  adding why. Nothing else changed. A test
  (`test_a_shared_option_says_its_shared_clause_in_every_command`) pins
  each clause in every command declaring it. architecture.md's
  `cli.parsing` row and tools.md (the module, and step 2's rule) name
  them.
- **2.7** No family of three at the root (pairs only: `resolve` and
  `resolve_match`, `overpass` and `overpass_cache`, `local_facts` and
  `local_facts_store`); `test_a_core_module_defines_no_public_dataclass`
  passes; `cli/`'s dataclasses are each a handler's gathered reads or a
  response's shape, as before; no module over 800 lines. The `cli/`
  content beyond `save-report` is re-read at the close with the rest.

*Seen and not built:* none new.

*Tool candidates:* the `save-report` responses compared by a scratch
wrapper (once): `replay_versions.py` compares documents, not responses,
so a task whose *Done when* names a response checks it by hand. Not
proposed until a second task needs it.

### Batch 3 — two designs (2026-12-26)

0.96.0, a minor version: a stored document's shape changes (3.1). `uv
run pytest`: 3,487 passed, 1 skipped, 2 xfailed (12b's two faults);
`ruff check` clean (`ruff format --check` flags
`router-cascade.md`, as at batch 2). `replay_versions.py --ref 22ae6fd
--repeat 3` over the 16 scenarios, both designs in: no document
differs, every scenario held on both sides, each side listing the same
documents (a list one side lacks shows as `only before`/`only after`;
none). Raw outputs in the session's scratch folder, not kept.

| Command, medians of 3 | 22ae6fd | 0.96.0 | |
|---|---:|---:|---|
| `fit-stops` | 9.26 s | 7.82 s | −16 % (3.2) |
| `prefetch-references` | 1.15 s | 0.61 s | −47 %, the most documents a call (3.1) |
| `save-research-plan` | 2.10 s | 1.83 s | −13 % |
| `propose-stages` | 15.50 s | 14.48 s | −7 % |
| Every command | 57.1 s | 52.6 s | −8 %; the processes' wall 64.7 → 58.6 s |

The other commands within ±7 %.

**3.1 The manifest's rows in `documents.jsonl`.** `Run._write_document`
appends the row, compact, to `documents.jsonl`; the manifest is written
by `create_run` and `close_run` only (`update_manifest`'s docstring says
so). `RunManifest` loses `documents`; `ManifestDocument` is a line.
D-45 rewritten as one rule, renamed *A run carries a row per document*:
`decision_counts.py` 21 → 31 lines, 2 ids out and 7 in both times (the
*Why* gains the split's evidence, the *Detail* the old shape).
run-layout.md gains the file; «manifest row» renamed in request.md,
runs.md, places.md, research.md (D-91's hook), architecture.md,
isolation.md, trial-state.md and six docstrings and comments.

- *Readers* (`\["documents"\]`, `get("documents")`, `.documents(`,
  `latest_document(` over `src/`, `scripts/`, `tests/`, `.claude/`):
  `src/` none but `runs.py`; scripts `grade_run`, `extract_scenario`,
  `restart_summary`, `run_stats`, `run_benchmark`, `probes`,
  `record_responses`, `worker_trial`, `planner_trial` (`replay_scenario`,
  `replay_versions`, `smoke_run` through `grade_run`); the tests reading
  or editing `manifest["documents"]` of a run a command wrote (57 failed
  on the first full run, in 9 files), moved to `open_run(…).documents()`
  or the file; the old-shape manifests the
  script tests build by hand kept, the fallback their reader. **Missed
  by the design's grep**: `.claude/hooks/worker-paths.py` (D-91), which
  allows a worker's write only at a brief the rows list; a live worker
  would have been refused every write. Changed with the rest, a test for
  each shape.
- *Decided while building:* `Run.documents` reads an old run's manifest
  rows **then** `documents.jsonl`'s, not «the manifest where the run has
  no log»: a copy of an old run written into again (`open_copy.py`, a
  trial's state, the benchmark's copy) would otherwise lose its old rows.
  One rule, no case per shape; the design's «to check at build» (does a
  command read a closed run's rows) is answered by this too: whatever
  reads, reads both. *Decided while building:* the scripts that import
  the package read through `open_run(…).documents()`; `grade_run.py`,
  standard library only so a grader reads a run apart from the code that
  wrote it, restates the rule in `document_rows`, which the stdlib
  scripts (`restart_summary`, `planner_trial`) read through; the hook its
  own copy, as it runs before any environment. Three places for one
  rule, each with its reason in the docstring, and a test pinning
  `grade_run`'s to the package's on both shapes. The design's «the
  fixtures converted by a script»: no fixture holds a manifest (the
  scenarios hold scripts, inputs and a `baseline.json` of counts by
  kind), so nothing to convert. `close-run`'s `artifacts` lists
  `documents.jsonl` too.
- *Time* (`cProfile` over the `multi-day` replay, batch 0's run):
  `_write_document` 0.61 → 0.30 s (215 calls, 212 rows both),
  `Run.documents` 0.39 s over 1,140 calls → 0.43 s over 928, of which
  0.04 inside the writes; together 0.94 → 0.69 s, the replay profiled
  30.7 → 25.1 s (3.2 in it). One parse of the whole log, not one a
  line: the first build read a line at a time and `Run.documents` cost
  0.80 s profiled, 0.49 ms a call on 212 rows; one parse, 0.32 ms,
  against 0.28 ms for the same rows read from a 115 KB manifest by
  22ae6fd's reader. A read is 14 % slower, a write no longer reads and
  rewrites the manifest: kept.
- *Shown by:* L0 `test_a_write_appends_one_line_and_leaves_the_manifest_unchanged`,
  `test_a_run_holding_its_rows_in_the_manifest_reads_as_one_holding_them_in_the_log`
  (an old run, and its copy written again), `grade_run`'s
  `test_the_grader_reads_the_rows_the_package_reads_in_either_place`,
  the hook's `test_a_run_before_0_96_holds_its_briefs_rows_in_the_manifest_and_is_written_alike`;
  `test_the_published_manifest_shape_is_the_one_a_run_writes` validates
  a real run's `documents.jsonl` line by line against
  `ManifestDocument`. The dry run's `base` case run with `--work`,
  closed `complete` (57 artifacts), then `grade_run.py` (exit 0),
  `run_stats.py` (every layer's *Read by tools* counted from the rows,
  `documents.jsonl` in the run record) and `dev_page.py` (written) on
  it; on `20261223T082700Z-multi-day-alt`, an old run, the three under
  HEAD's scripts and package and the working tree's answer byte-equal
  (after `ids_resolve`'s `reads` names where the rows were, the one
  difference the first comparison showed).

**3.2 A what-if on one day.** `build_day` in `stage.proposal`, the loop
body of `build_variant`, which calls it per day and sums the figures
across days from the built days. The one-day path: `adjust_day`
(`stage.adjust`, the whole set checked by `_checked` as
`adjust_variant` checks it, one day built), `adjusted_day`
(`stage.selected`), `apply_adjustments_to_day` (`cli.support`),
`day_with_daylight` (`stage.readings`, `with_daylight` mapping it);
`fit-stops` builds its day once per prefix and splices it into the
current variant (`model_copy`) for `spare_time` and
`research_pick_readings`. `apply_adjustments` loses `candidates`, its
one caller gone.

- *Decided while building:* a one-day function beside each variant
  function, sharing its checks and reads (`_checked`, `_adjusting`,
  `_researched`), rather than an optional `day` argument the design
  named, which would make each function return a variant or a day.
- *Decided while building:* the variant's `detour_m` summed from `0.0`,
  so a variant with no detour still stores `0.0`, as before.
- *Readers* (`build_variant`, `adjust_variant`, `adjusted_variant`,
  `apply_adjustments(` over `src/`, `scripts/`, `tests/`): the two
  `propose_variants` calls, `adjust_variant`, `dry_run.py:610`, the
  adjust tests; none relied on `candidates=` but `fit-stops`.
- *The cost:* with no adjustment, `fit-stops` builds 3 days for a
  two-stop draft and no variant (before: 3 variants); with one, the
  variant once and a day per prefix. Not shared between prefixes (the
  item's «whether the prefixes share their work»): not designed, the
  time no bottleneck.
- *Shown by:* L0 `test_fit_stops_builds_its_day_once_per_prefix_and_no_variant`
  (3 `build_day` calls, no `build_variant`); L1 the workflow regression
  now checks, on every scenario's replay, that each day of the selected
  variant as its newest adjustment leaves it is equal built alone
  (`DayPlan` equal; read by hand on `multi-day`, 2 adjustments, 3 days,
  `multi-day-alt` 3 days, `route-2` 1 day: all equal). L1 dry run: the
  dry run gains `adjust` and `fit` case fields and records a command
  that raises as a `crash` step (testing § 6 says so); three `multi-day`
  cases, `what-if-other-day-adjusted` (a move on day 2; stops at day
  1's start, day 3's end and day 1's end), `what-if-adjustment-refused`
  (`break_not_found`, then `fit-stops` on the selection) and
  `what-if-folds-a-settled-break` (the crash). Every `fit-stops`
  answer of the three, run on each version's own dry-run run under
  22ae6fd's package and 0.96.0's, is the same, the crash included
  (`KeyError: 'd1-rest-1.00h'`): the sweep's one predicted difference
  (`research_pick_readings` at a non-last day's end) needs a research
  pick at that place, which the case has not. Day 1's end km answers
  «0 min later», 12b's row 5, and the folded settle crashes, its row 4:
  each a strict expected failure.

*Seen and not built:* none new.

*Tool candidates:* `fit-stops` answers compared across two versions by
a scratch shell loop, once (each version on its own run: the old
package cannot read a new run's rows); responses again, the second task
after 2.5's. Proposed for slice 12b, which changes both faults' answers:
`replay_versions.py` comparing the responses of read-only commands, or
a dry run under `--ref`.

### Batch 4 — documents (2026-12-26)

**4.1 The specification split by topic.** As designed: `research.md`
(9 entries, 494 lines), `workers.md` (11, 528), `ranking.md` (8, 343),
`stops.md` (9, 512), `placement.md` (10, 610 after D-88's rewrite); each
entry moved whole, in id order, a two-line preamble per file. The index's
file table gains the three files, its topics renamed to say which half
each holds, and its *Decisions* column recounted from the files (it read
19 for `research.md`'s 28 entries, 12 for `runs.md`'s 14, and so on:
stale before this change). §9's rows name each entry's file. A path to
either file outside the specification: none (grep over `docs/`,
`.claude/`, `src/`, `scripts/`, `tests/`, top-level `*.md`; the hits in
the procedure's index and testing's index are their own topic files).
`test_specification_structure.py` counts 12 files, not 9.

**D-16, D-68 and D-88 rewritten as one rule each** (design.md item 14,
now docs/documentation.md § How a document stays current). Each *Rule*
kept or made one rule (D-16's now names the maps, profiles and page it
already held in *Detail*; D-68's names the pricing by placing); the dated
paragraphs folded into *Why*, the bullets of *Detail* into one paragraph,
the cases the rule covers deleted. `decision_counts.py`:

| Entry | File | Lines before | after | Out | In | Dates | Owner |
|---|---|---:|---:|---|---|---|---|
| D-16 | validation.md | 115 | 73 | 2 → 2 | 1 → 1 | 5 → 5 | 4 → 5 |
| D-68 | stages.md | 110 | 75 | 9 → 9 | 6 → 6 | 5 → 5 | 3 → 2 |
| D-88 | stops.md → placement.md | 106 | 74 | 9 → 9 | 4 → 4 | 3 → 3 | 2 → 2 |
| total | | 331 | 222 | 20 | 11 | 13 | 9 |

The owner column moves only by where a line breaks inside a mark
(`decision_counts.py` reads one line): every `(owner, <date>)` of the
three is kept. `rewrite_coverage.py` on each (D-88 against its old entry
in `stops.md`): nothing lost but, *decided while building*, the build
record (`0.34.0`, `0.35.0`, `0.86.0`, D-88's retired trigger `meal`), and
the restaurant names in D-88's evidence (documentation.md: evidence names
the route, never a town or a landmark: «Złota Perła», «Odido» and four
others; the run ids kept).

**The ten other entries over 75 lines: recorded, kept** (owner,
2026-12-24, § *Decided at scoping*, item 3 (a); rewriting all 13 was
(b)): D-11 84, D-20 85, D-101 88 (places.md), D-42 77, D-74 90
(request.md), D-57 90, D-60 77 (stages.md), D-14a 77, D-85 81 (stops.md),
D-96 88 (workers.md). Each is rewritten when a rule change next touches
it, by the amendment rule.

**`plan-trip/SKILL.md` 1,201 → 1,200**, its limit: one line broken mid
sentence («`minutes` where / the line / states a length») joined; no
word changed. No margin left.

**The amendment rule beside docs/documentation.md.** Its text moves to
documentation.md § How a document stays current, *An amendment rewrites
the entries it touches*, after the entry structure it amends; design.md
item 14 keeps its number (slice 12b cites it) and points there. Counts
read again, the entries 11a counted (`decision_counts.py D-02e D-72 D-96
D-39 D-86 D-107 D-89 D-88 D-20 D-110`): 626 lines at 11a's close → 635,
owner marks 9 → 11. D-88 106 → 74 (this rewrite); D-107 39 → 42 and the
owner marks by slice 12's amendments; the others unchanged.

`tests/repo`: 612 passed, 11 warnings (18 at the baseline): the two
specification files gone, D-16, D-68 and D-88 gone, `SKILL.md` gone;
left `future/v2.md` 2,331 and the ten entries above.

*Tool candidates:* `rewrite_coverage.py` compares a file with its own
old text, so an entry that moved file (D-88, `stops.md` →
`placement.md`) was compared by a scratch script over the two entries,
once; an `--entry <id> --from <old path>` option would replace it. The
split and the entry replacements were scratch scripts, once each: none.
The version: none, no document a run records changes.

**engineering.md's three notes** (owner, 2026-12-26). (i) *A correction
rewrites `readings.json` in full* moved, with its run's line, to
future/v2.md § *Runtime and integration*, *Run documents and the command
line*, its [V1] tag and V1 line dropped; the run's «what worked» line not
carried (an observation, no item). (ii) *A settlement is a category*
deleted. (iii) *Stop and place models — the outlook* deleted, its item 4
now docs/development/index.md § Conventions (`PlaceRef` in
`models/base.py`, checked). Checked at both ends: gone from engineering.md
(grep of the three headings: no hit but this file and history.md), present
at the destinations; the one citation of the deleted section (§ *Moved
from slice 11* here) rewritten. engineering.md now holds its preamble and
*Observability and reuse*'s two V3 pointers, whose «the items below» has
no items left.

**Open, the owner's:** the register triage (4.2) and `future/v2.md`
under 2,000 lines (4.3), § *Put to the owner at batch 4*.

### Put to the owner at batch 4 (2026-12-26)

1. **`future/v2.md` over its limit** (2,331 lines against 2,000; 2,270 at
   scoping, the moves of 12-24 and 12-25 since). The file is read by
   section, through future/index.md's table, only when V2 is scoped.
   Options: (a) split it into `future/v2/` by its eight categories, an
   `index.md` with today's table and a file per category (none over 500
   lines), the 25 citations of `future/v2.md § …` (13 in this file, 7 in
   the specification, 2 in slice 12b, one each in PLAN.md, slice 13,
   testing) rewritten to the category's file: one more directory, the
   warning gone while V2 grows; (b) the triage's marks (item 3) take it
   under: 331 lines moved or dropped, e.g. *Cheaper models and further
   delegation* (67 lines, «not pursued», owner 2026-12-24) or a closed
   item (*A worker overrunning its quota*, closed 2026-12-25), and it
   comes back as V2's items arrive; (c) kept over with its reason here.
   Recommended: (a), because V2 is the next version (direction.md) and is
   read by category; (b)'s cut is the owner's to make whatever the size.
   Effort: (a) one script and the citations, an hour. **Answered (owner,
   2026-12-26): skipped for now;** the warning stands.
2. **engineering.md's three notes.** (i) *A correction rewrites
   `readings.json` in full* (route-1 run of 2026-11-14; still so
   2026-12-18): tagged [V1], its slice 11a closed without it. Options:
   slice 12b; V2 § *Runtime and integration*; drop. Recommended `[V2?]`:
   no run since has shown it costing the rider a round, and V2's typed
   backend changes how a reading is stored. (ii) *A settlement is a
   category*: built (slice 8b, D-83, D-84), what it left out already in
   V2: recommended `[DONE?]`, deleted. (iii) *Stop and place models — the
   outlook*: items 1 and 2 done (0.70.0), item 3 moved to V2 (2026-12-24),
   item 4 a convention (a place-carrying model with a required place
   inherits `PlaceRef`): recommended item 4 to docs/development/index.md
   § Conventions and the section deleted. **Answered (owner, 2026-12-26):
   (i) moved, (ii) deleted, (iii) as recommended;** done (§ *As built*,
   batch 4).
3. **The marks on future/.** The sheet is future/index.md's *Marks*
   column, one row per section of v2.md, v3.md and v4.md, left empty for
   the owner (design.md item 2); v3.md's three `[NOTE: …]` are unreviewed.
   lessons.md holds L-08 alone, which four entries rest on: no mark
   recommended. The specification's entries: nothing beyond the ten
   recorded above. **Answered (owner, 2026-12-26): skipped for now.**

### Batch 5 — the close (2026-12-26, 0.96.0, at 9045e90)

No version bump: nothing a run records changes. `src/` is batch 3's
(no change since f20cc34: batch 4 touched documents, `SKILL.md`'s one
joined line and `test_specification_structure.py`'s file count).

**No behaviour changed.** `replay_versions.py --ref 22ae6fd --repeat 3`
over the 16 scenarios: no document differs, every scenario held on both
sides. `uv run pytest`: 3,487 passed, 1 skipped, 2 xfailed (12b's two
faults, § *For other slices*); `ruff check` clean. Times, medians of 3,
against batch 0's spread (the same code both sides within 3.5 % a
command, `adjust-variant` 8.9 %):

| Command | 22ae6fd | 0.96.0 | |
|---|---:|---:|---|
| `prefetch-references` | 1.15 s | 0.60 s | −48 %, past the noise (3.1) |
| `fit-stops` | 8.53 s | 8.04 s | −6 %, within it (batch 3 read −16 %) |
| `propose-stages` | 14.64 s | 15.56 s | +6 %, within it (batch 3 read −7 %) |
| `save-research-plan` | 2.01 s | 1.87 s | −7 % |
| The others | | | within ±7 % |
| Whole replay, wall | 62.6 s (56.6–63.1) | 61.1 s (58.6–61.8) | −2 %, within it |

The one gain claimed is `prefetch-references`' (3.1, the most documents
a call); `fit-stops`' (3.2) is not reproduced past the noise, so 3.2
stands on its reason (the day built alone), not on time.

**The load** (bytes ÷ 1000), beside 10b's close and this slice's
scoping:

| Figure | 10b | Scoping | Now | Against 10b |
|---|---|---|---|---|
| Planning load: SKILL.md + procedure/ | 155.1 (69.6 + 85.5) | 161.3 (73.3 + 88.0) | 161.3 (73.3 + 88.0) | **grew** +6.2, slices 11 to 12: the report's prose step and its intake, off-ride items, the meal as a choice, request intake and the data queries in SKILL.md (+3.7, after one trim); the report's prose (D-16), climbs on demand (D-110) and an empty category in the procedure (+2.5). None in this slice: `SKILL.md`'s joined line changed no byte |
| research-worker.md | 16.5 | 16.5 | 16.5 | 0 |
| Development default load | 28.0 | — | 30.8 (§ Orientation 1.6, this file's head 1.1, AGENTS.md and CLAUDE.md 9.2, the dev skill and its two files 15.3, MEMORY.md 3.6) | **grew** +2.8: AGENTS.md +1.0 (the table of change kinds, 11a), self-review.md +0.7 (the version by what a replay shows, the readers' grep and the dry-run case, 11a), the dev skill's commands +1.1 (+0.6 this slice's batch 1 tools), the memory index +0.6 (memories added since), the orientation +0.4 (slices 11 to 12a); against it, this head −1.0 (2.1 at 10b's close; this one gone with the file) |
| A design session adds | 6.5 (`design.md`) | 8.0 | 7.6 | **grew** +1.1: items 14 and 15 (11a); −0.4 this slice, item 14's text moved to documentation.md |
| Package | 131 modules, 44,987 lines, 33 at the root | 150, 50,557, 32 | 150, 50,738, 32; fan-out `cli.deliverables` 25, fan-in `types.result` 62 | **grew** +19 modules, +5,751 lines: `report/` (slices 11, 12) and `dev/` (12); +181 this slice (3.1's `documents.jsonl`, 3.2's one-day build) |

**The distribution**, against batch 0's (in brackets):

| Kind | Items | Lines | Largest | Over |
|---|---:|---:|---|---:|
| `plan-trip/SKILL.md` | 1 | 1,200 (1,201) | | 0 (1) |
| `docs/specification/*.md` | 13 (10) | 6,121 (6,203) | stages.md 695 (research.md 1,355) | 0 (2) |
| `docs/trip-planning/**/*.md` | 14 | 1,903 (1,902) | procedure/research.md 289 | 0 |
| `docs/development/**/*.md` | 18 | 3,530 (3,517) | workflow/skill.md 473 | 0 |
| `docs/plan/**/*.md` | 11 | 5,638 (5,159) | future/v2.md 2,350 (2,331) | 1 (1) |
| `.claude/**/*.md` (SKILL.md apart) | 8 | 691 (695) | dev/design.md 119 (126) | 0 |
| `*.md` | 5 | 787 | PLAN.md 361 | 0 |
| `docs/*.md` | 2 | 315 (305) | documentation.md 189 (179) | 0 |
| `src/gpx_to_trip/**/*.py` | 167 (166) | 50,896 (50,714) | dev/page.py 775 (resolve.py 775) | 0 |
| Specification entries | 134 | 5,691 (5,794) | D-74 90 (D-16 116) | 10 (13) |
| `cli/` handlers | 276 (273) | 7,379 (7,395) | `_handle_save_report` 117 (133) | 0 (1) |

**The budget warnings: 18 at the baseline, 11 now.** Gone: the two
specification files (4.1), D-16, D-68, D-88 (4.1), `SKILL.md` (4.4),
`_handle_save_report` (2.5). Kept, each with its reason: `future/v2.md`
2,350 (the owner skipped 4.3, 2026-12-26; +19 since batch 4, the
`readings.json` note moved from engineering.md); the ten entries over 75
lines (owner, 2026-12-24, § *Decided at scoping* item 3 (a)), each
rewritten when a rule change next touches it.

**The closed slice files** of 11, 11a and 12: deleted, each with its row
in history.md (rows 41–43), checked.

***Done when*, read:** the load re-measured, each growth named (above);
no behaviour changed (the replay, the suite; 3.1's tests); each warning
gone or kept with its reason; no `src/` module over 800 lines. **Not
met:** the registers triaged by marks: the owner skipped 4.2
(2026-12-26), the *Marks* column in future/index.md left empty.

*Tool candidates:* none new; the per-command table was read from the
replay's text.

### Put to the owner at the close (2026-12-26)

What is left, each needing a home before the file is deleted
(docs/documentation.md § How a document stays current); other slices
are not edited without the owner's go (design.md item 3).

1. **The register triage, skipped.** The marks on future/ (the *Marks*
   column, v3.md's three `[NOTE: …]`) and `future/v2.md` over 2,000
   lines. Options: carried to the next consolidation as its standing
   work (it is one already, PLAN.md § Planning the next slice), nothing
   moved; or a row in slice 12b. Recommended: the next consolidation,
   with the batch 4 item 1 options (split `future/v2/` by category, or
   the marks' cuts) recorded in the history row; nothing in 12b depends
   on it. **Answered (owner, 2026-12-26): skipped;** nothing moved, the
   warning stands.
2. **The two faults' dry-run cases** (§ *For other slices*, last row:
   `test_dry_runs.py`'s two strict xfails, each fix showing as an
   unexpected pass). Recommended: the row added to slice 12b § *From
   slice 12a*, beside rows 4–5 it describes. **Answered (owner,
   2026-12-26): added;** a note after 12b's row 5.
3. **Comparing responses across versions** (batches 2 and 3 compared
   `save-report`'s and `fit-stops`' responses by scratch scripts, twice).
   Recommended: a tool candidate row in slice 12b, which changes both
   faults' answers: `replay_versions.py` comparing the responses of
   read-only commands. **Answered (owner, 2026-12-26), after asking
   what it adds on top of the existing tools: added to 12b;** its row 7.
4. **`multi-day-short`'s tracked baseline differs** (`/steps[27][3]: 8
   items, now 9` and six more; a warning at 22ae6fd too, batch 1).
   Recommended: slice 12b, rewritten as a reviewed change (testing § 8)
   with its run. **Answered (owner, 2026-12-26): 12b;** its row 6. Read
   before moving: `multi-day-alt` warns as well (five steps), and the
   cause is the replay's clock, not a change: every added code is
   `worker_retrieved_at_outside_the_run`, the recorded results' date-only
   `retrieved_at` (2026-12-23) falling before a replay's brief dated the
   day it runs. The row recommends the replay giving the recording's
   clock over a rewrite of the baselines.
5. **The dev page at 375 px**: 32 tables run past the edge (batch 1); the
   page is read at 1200 px, where none does. Recommended: left, a line in
   the history row; the rider page already scrolls its tables.
   **Answered (owner, 2026-12-26): left as it is.**
6. **`rewrite_coverage.py --entry <id> --from <old path>`**, for an entry
   that moved file (needed once, D-88). Recommended: not proposed until a
   second need, a line in the history row. **Answered (owner,
   2026-12-26): skipped.**

Once answered: the moves made and checked at both ends, this slice's row
in history.md and PLAN.md's orientation and § Slice order, and the file
deleted after the commit that holds its text.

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
| A `fit-stops` draft stop at a non-last day's end kilometre priced for that day and placed on the next (`price_stops`' inclusive bound against `stop_on_day`'s; § *Design*, 3.2) | slice 12b, § *From slice 12a* | moved 2026-12-24 (owner), its rows 4–5 |
| `fit-stops` crashes (`KeyError`, no response) where a draft stop folds a break the newest adjustment settles; reproduced on the `multi-day` replay, a draft at km 2 or 20 of day 1 (§ *Design*, 3.2) | slice 12b, § *From slice 12a* | moved 2026-12-24 (owner), its rows 4–5 |
| The two rows above are now dry-run cases with a strict expected failure each (`tests/scenarios/test_dry_runs.py`: `test_a_draft_folding_a_settled_break_is_answered`, `test_a_stop_at_a_non_last_days_end_is_placed_on_the_day_it_is_priced_for`; the `multi-day` dry run's `what-if-*` cases): each fix shows as an unexpected pass, its marker then removed | slice 12b, § *From slice 12a*, rows 4–5 | moved 2026-12-26 (owner), a note after its row 5 |
| `multi-day-alt` and `multi-day-short` differ from their baselines on any day after their recording (the replay's clock against the recorded results' date-only `retrieved_at`; § *As built*, *Put to the owner at the close*, item 4) | slice 12b, § *From slice 12a* | moved 2026-12-26 (owner), its row 6 |
| `replay_versions.py` comparing the responses of commands across two versions, not only the documents (§ *As built*, *Put to the owner at the close*, item 3) | slice 12b, § *From slice 12a* | moved 2026-12-26 (owner), its row 7 |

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
item 3, pointed here (the section deleted, owner, 2026-12-26).

- **One working stop inside a pass: moved to V2** (owner, 2026-12-24).
  Its text, with slice 12a's design pass, is docs/plan/future/v2.md
  § *Stops and days*, *The stop a placement pass carries*.
- **One model for hours read at a moment** (task 1's survey).
  `types.stops.Verdict` (reading, reason, rule, checked_at, local facts as
  objects) and `models.stops.StopHours` (the same and `opening_hours`, local
  facts as ids) are one record twice, the second built from the first
  (`hours.py`). `StopHours` is stored, in every placed stop's
  `placement.hours`; replacing `Verdict` by it leaves that unchanged
  (§ *Design*, 2.3).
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

### The dev page's overnight areas (owner, 2026-12-24)

The owner, reading the dev page of `20261223T082700Z-multi-day-alt`:
«area definition look off (wide areas with low counts) or debug is
wrong». Checked the same day at 0.95.0: the definition is as decided,
and the drawing misrepresents it.

- **The definition, as D-57 decides it.** An area is a run of adjacent
  route-table bins, each holding a place to stay, cut between towns or
  villages. The overnight category's radius is 4 km
  (`constants/places.py`), and a way's centre is kept a little past it
  (`survey.centre_tolerance_for`, D-11): 28 of the run's 623 places to
  stay lie 4.0 to 7.0 km off. An area is so 1 to 2 km along the route
  and up to about 8 km across. In `stages/stages-v13.json`, 22 of 51
  areas hold one place and 38 three or fewer; 11 touch the next. D-57
  rejected the narrower corridor (1.5 km left `multi-day-short.gpx` 7
  areas of 15).
- **The drawing** (`report/dev_svg.corridor_svg`). Each area is a fixed
  9 px band over the track from its `from_km` to its `to_km`, with no
  count; touching areas run together (eight runs, km 55–59 three areas
  and 145–151 four read as one), over a corridor drawn 8 km wide. A
  reader sees a wide area with few places.
- **The fix.** Each band carries its place count, and touching areas
  are drawn apart. The table under §4 already gives the counts. No
  document a run records changes.
- **Not this item.** Whether one place to stay makes an area is D-57's,
  a product question; D-104 already shows the rider each area's count.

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
