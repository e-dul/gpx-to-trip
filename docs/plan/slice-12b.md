# Slice 12b — stabilization and improvements, the second round

**Status: closed (owner, 2026-12-27); tasks 1 to 7 built and task 8's run reviewed (2026-12-26), tasks 9 to 13 and 15 built, 14 dropped, the second closing run reviewed (2026-12-27); scope decided (owner, 2026-12-24); designed at
941965b (2026-12-24), the four items put at design answered (owner,
2026-12-24; § *Design*, *Put to the owner at design*); re-checked at d93dcf2
after 12a closed (2026-12-26): task 3 corrected, task 7 row 6 swept and
prototyped, task 6 given its dry-run cases, task 7 row 7 designed.** Split from slice 12a (owner, 2026-12-24) to keep slices
small: 12a holds the consolidation, which changes no behaviour, and this
slice the rows that change what a command or the report does, with the
closing run. Its place in the sequence is PLAN.md § Slice order's: after
slice 12a, before slice 13.

**To pick up:** tasks 1 to 7 are built (§ *Design*, each task's or row's
*Built*; 0.101.0) and task 8's run is done and reviewed (§ *Design*, task 8):
its three closing outcomes met. Next the four rows its review found
(§ *The items as found*, *From the closing run*): rows 1 and 2 go to design
first (a rule each), rows 3 and 4 are local. Row 1 is designed as task 9
(2026-12-27), its two decisions answered (owner, 2026-12-27: (d), and
`minutes` null on an «ok»; § *Put to the owner at design*, *Task 9*) and
built (0.102.0, task 9's *Built*). Row 2 is designed as task 10
(2026-12-27), answered (owner, 2026-12-27: (a')) and built (0.102.1, task
10's *Built*, its fixture change for the owner's review). Rows 3 and 4 and
the two rows from the route-1-baseline smoke run (§ *The items as found*,
*From the route-1-baseline smoke run*) are designed as tasks 11 to 14
(2026-12-27, at c31bbd9): 11 and 12 local, decided at design, and the
runner's wait in task 13 likewise; task 13's retry rule and task 14 are
put (§ *Put to the owner at design*, *Tasks 13 and 14*), answered
(owner, 2026-12-27: 1 (b), 2 (b)); task 15, raised at that answer, is put
(*Task 15*) and answered (owner, 2026-12-27: (a)); task 11 redesigned
at that answer; task 14 then dropped as covered by task 15, and task 13's
wait limited to a live smoke run (owner, 2026-12-27). Tasks 11, 12, 13 and 15
built (0.103.0, each task's *Built*). A second closing run followed
(2026-12-27, `20261227T112718Z-multi-day-short`, on cae26cb): tasks 9 to 13
and 15 met; its four rows are § *The items as found*, *From the second
closing run*: rows 1 and 2 built (the label's judge; `--phase
corrections`, 0.104.0), rows 3 and 4 left as they are (owner, 2026-12-27).
Closed (owner, 2026-12-27): § *Closing record*. 12a's register triage was skipped (owner, 2026-12-26), so
no more rows come from it. The code each design cites was re-read at d93dcf2
and its citations in § *Design* corrected; § *The items as found* keeps them
as found, at 941965b (row 4's `stage/adjust.py:65-84` check is now at lines
136–158).

## Why it is a slice

Slices 11a and 12 left fixes and small improvements that change a command, a
stored document or the report: one of them decided (the agent's decisions as
a list), the others found in 11a's closing smoke run and its review. A
consolidation changes no behaviour (PLAN.md § Planning the next slice), so
they are built here, after 12a, under one replay whose differences are
named, as 11a did. The slice ends in a run, so the package slice 13 records
has been seen by a rider and a model after its last change.

## Tasks (proposed 2026-12-24)

In the order that makes each next one safe: the two replay tools first, since
tasks 4, 6 and 7's rows 4 and 5 are verified by replays they change (row 6's
clock repairs sit in the two scenarios tasks 4 and 6 name differences in;
row 7 compares the `fit-stops` answers rows 4 and 5 change); then the local
fixes, the new command and the stored shape the closing run's planner will
use, the design last among the code, and the run after every change. Task 7
keeps its number and its rows are built where the table places them. Each row's text
is in § *The items as found*, by its name; each task's design lists its
cases at the level that shows them (design.md item 15) and is built under
one replay whose differences are named, as 11a did.

| # | Task | Kind (AGENTS.md § Working approach) | Shown by |
|---|---|---|---|
| 7.6 | A replay on the recording's clock (**built**, 2026-12-26) | a test-harness fix, no product change; a dev dependency (`time-machine`) | § *Design*, task 7 row 6: no `BaselineDifference` on a day after the recording; an L0 test of a date-only `retrieved_at` a day before the replay's clock |
| 7.7 | `replay_versions.py` comparing the responses, not only the documents (**built**, 2026-12-26) | a development tool, no product change | § *Design*, task 7 row 7: `tests/scripts/test_replay_versions.py`, two replays answering alike and a changed response named; first used on rows 4 and 5's replay, the changed answers named with `--expect` |
| 1 | `validate-plan --field checks_passed` refused (**built**, 2026-12-26) | a local fix | L0: the key the short view shows is accepted by `--field` |
| 2 | `schema --help` gives no example path (**built**, 2026-12-26) | a local fix | L0: the help names a `$defs` path that resolves |
| 3 | `query-request`: a request's stop lines and locks with their ids (**built**, 2026-12-26) | a new command (docs/development/adding-a-tool.md) | L0 on a fixture's request record; the skill points to it |
| 4 | The agent's decisions as a list, an item a decision, each capped (**built**, 2026-12-26) | a stored document's shape and what the rider sees (decided, owner, 2026-12-23) | the row's *Done when*: L0, the example refused as one item and accepted as its 8, a string refused and the recorded prose inputs rewritten as lists (owner, 2026-12-24); L1, a dry-run case carrying a list through `save-report` to the MD, the rider page and the graders |
| 5 | The requests' contact, set by the user (**built**, 2026-12-26) | a fixed value out of the code; README and D-11 or D-80 with it | L0: with the variable unset, no request's User-Agent carries a contact; set, it carries the variable's value |
| 6 | A worker result checked against another day's plan (**built**, 2026-12-26) | a rule: a brief replaced only by one listing its candidates again, one implementation for its three readers (owner, 2026-12-24) | L0 on the 12-23 case (a result with no brief, the newest plan another day's) and on the shared function; L1, three dry-run cases on `multi-day` (a second plan of the day, disjoint and overlapping; a result naming no brief) |
| 7 (rows 1–5) | The rows from 12a: `--amend`'s comparison, the ride date's weekday, the Overpass cache root, `fit-stops`' two faults (**built**, 2026-12-26) | by each row | by each row |
| 8 | The closing run (§ *Scope*, item 6) | a run | § *Done when*; its review with the `review-run` skill, which answers *the planner read package source* and carries the two closing checks |

## What it deliberately leaves out

- The structure, the documents' budgets and the development tools: slice
  12a.
- *What is current*: future/v2.md (owner, 2026-12-24). A what-if on one
  day: its design looked at again in slice 12a (batch 3).
- The recording and the publication check: slice 13. A fault the closing
  run finds is fixed here, before the recording, not in it.

## Done when

Each task's own *Done when* is § *Design*'s. Outcomes about the request,
observable in the closed closing run (PLAN.md § Planning the next slice):

- The report's *Decisions and trade-offs* is a list, one decision an item,
  none over the item's cap; the rider page shows it as a list (task 4).
- Each wish the plan holds only as an assumption is named in *Decisions
  and trade-offs* as not served (SKILL.md step 9).
- The meal's place is the rider's pick, asked before its services research.

And at the levels below the run:

- Each task's own outcome, at the level its row in § *Tasks* names.
- `uv run pytest` passes; `replay_versions.py --ref <the slice's first
  commit>` shows no difference but those each task names with `--expect`.

## Scope (decided, owner, 2026-12-24)

Each row checked against the code at 0.95.0 before it was put: all six
still open.

1. **The agent's decisions as a list** (task 4): in. Decided 2026-12-23;
   the recording shows the rider page.
2. **The requests' contact from an environment variable** (task 5): in.
   The owner: «contact email will be in repo readme so it's only about not
   spamming open source services with my email when someone else use
   package». The reason is the services, not the address's privacy: a
   user of the package must not send the planner address to Overpass or
   Wikimedia; the README names the address as the project's contact.
3. **`validate-plan --field checks_passed` and `schema --help`'s example
   path** (tasks 1 and 2): in. Both met in the 12-23 smoke run (one retry;
   three failed tries).
4. **`query-request`** (task 3): in, built (option a). Put against
   (b), out unless the closing run shows the planner reading request
   records again: after 11a pointed the planner at `save-request`'s
   `stop_lines`, the 12-23 smoke run read one request record, against four
   in the driven run before.
5. **A worker result checked against another day's plan** (task 6): in.
   A check that passes on the wrong data, silently (claims dated 6 June,
   not 5; retrievals counted twice). Refused or warned, and how a result
   whose brief a later plan replaced is saved, comes to the owner at
   design.
6. **The closing run** (task 8): an extended smoke run on
   `multi-day-short`, as 11a's (`20261223T170138Z-multi-day-short`,
   $3.44), its rider script given a meal the rider picks and a wish the
   plan can hold only as an assumption, so the two closing checks have
   their inputs; started only on the owner's go, reviewed with the
   `review-run` skill. The review answers *the planner read package
   source* (what answer a command's response lacked) and reads the
   agent's split of its decisions. Put against a driven run, at the
   owner's time rather than its cost.

## Not decided

- Nothing at design: the four items put to the owner are answered (§
  *Design*, *Put to the owner at design*). What building finds that changes
  a rule goes back to design (PLAN.md § Planning levels and approval).

## Design (2026-12-24, at 941965b)

Each task: the rule or fix in a sentence, the premise checked against the
code and the recorded scenarios, the model changes (design.md item 12), the
cases at the level that shows them and its *Done when* (design.md item 15).
What a design's recommendation decides without the owner (design.md item 5)
is marked *decided at design, to overrule*.

### What 12a moves under this design

12a runs first, and three of its tasks touch what these designs cite. Read
again at pick-up, not designed twice:

- **D-16** is rewritten as one rule in 12a's batch 4 (4.1): task 4 amends the
  rewritten entry, counts taken then.
- **`research.md`** is split by topic in 12a's 4.1: D-64, D-71 and D-80 may
  change file; tasks 5 and 6 cite them by id.
- **`fit-stops`** is rebuilt on a one-day build in 12a's 3.2: task 7 rows 4
  and 5 are designed against `stage/adjust.py`, `day/stops.py` and
  `stops/fit.py` at 941965b, and 12a's dry-run cases record both faults as
  they are, so the fixes here show as named changes.

### Task 1 — `--field` reads every key the short view shows

*The fault is a rule's, not one key's* (design.md item 10). `--field`
resolves against the call's whole data (`cli/app._viewed`); a `Shape.after`
can add a key the data lacks, and every such key is refused `field_unknown`.
The sweep of `cli/short.SHAPES` at 941965b finds five, in three shapes:

| Command | Key the view adds | From |
|---|---|---|
| `validate-plan` | `checks_passed` | `_failing_checks` (the 12-23 refusal, seq 84) |
| `resolve-stops`, `save-stop-candidates`, `settle-stop` | `candidates.*.outcome.considered_count` | `_positions` |
| `propose-stages` | `variants.*.days.*.spare_time_outcome`, `.issue_codes`, `.counts.stops` | `_variants` |

*Options.* (a) The view cuts and never adds: each key moved into the
command's data. Adds `considered_count` to a stored stop-candidates
outcome beside the `considered` it counts, and three derived keys to each
proposal day; a stored shape changes for a count. (b) `--field` resolves
against the whole data and, for a path the data lacks, against the short
view: one change in `_viewed`, every key either shows resolves, a future
`after` included; a path neither holds is refused as now, naming the
data's keys. **Recommended: (b)** (*decided at design, to overrule*: no
rider-visible or stored change).

*Model changes.* None. The documents that say `--field` reads the whole
data change with it: D-02e, docs/development/tools.md § *The short view*
and `cli/short.py`'s docstring. *Done when* (L0): for each of the five keys, a
`--field` on it returns the value the short view shows; a path neither holds
is refused `field_unknown`. Replay: no difference (the view is not a
document).

*Built* (2026-12-26, on d93dcf2 with rows 6 and 7; 0.97.0, minor: a refusal
removed). `cli.short.widened(data, view)`: the data with the keys only the
view holds; the data wins on a key both hold, objects merge by key, lists
item by item where their lengths match, else the data's list whole
(`validate-plan`'s `checks`, which the view shortens). `cli.app._viewed`
projects against `widened(data, short(...))` on every `--field` call, not
only after a refusal: one path, and a path the data holds reads as before.
*Decided while building:* a path neither holds is refused naming the keys
of the widened level, so `checks_passed` and `omitted` are among the keys a
refusal lists; `omitted` itself resolves, harmless. D-02e (rule, why,
detail), docs/development/tools.md § *The short view* and both modules'
docstrings say so. Readers' grep (`_viewed|cli.short import|widened|import
.*project` over `src/`, `scripts/`, `tests/helpers/`): `cli/app.py` only
(its two `_viewed` calls); no script projects. Tests
(`tests/cli/test_cli_short.py`, 3 new): the five keys through `widened` and
`project`, `considered` still read where the view cut it; `checks.*.check`
reads all checks beside `checks_passed`, `checks_failed` refused; through
`main`, `validate-plan --field checks_passed` returns the default view's
count and a path neither holds is refused `field_unknown`. *Done when*, as
run: `uv run pytest` 3495 passed, 1 skipped, 2 xfailed; `ruff check .`
clean (`ruff format --check` flags `docs/plan/future/research/router-cascade.md`,
untouched); `replay_versions.py --ref d93dcf2`: no document or response
differs in 16 of 16, both held (wall 75.4 s against 75.5 s). Tool
candidates: none.

### Task 2 — `schema --help` names a `$defs` path

*Fix.* `FIELD_EXAMPLES["schema"] = "schema.$defs.DayPlan.properties (with
--model plan)"`, tried at 941965b: it resolves; `$defs` alone is refused
naming `class, model, schema`. The example test
(`tests/cli/test_cli_stages.py`, `argv` per command) gains `schema` with
`--model plan`. *Considered and left out:* a refusal suggesting the path
where its first step exists one level down (`$defs` → `schema.$defs`):
every command's, so its own row, not this one's scope.

*Done when* (L0): the help's example resolves through `main` (the existing
test, extended). Replay: no difference.

*Built* (2026-12-26, after task 1; no package version: help text only, which
no run records). `FIELD_EXAMPLES["schema"]` as designed; `schema --help`
prints «For example: schema.$defs.DayPlan.properties (with --model plan).».
*Decided while building:* an example names the flags its path needs after
it, in brackets, and the test passes the path before the first space; the
test's argv per command now carries `--run` itself, since `schema` takes
none. Tests: `test_each_field_example_resolves_on_its_commands_data` gains
`schema` with `--model plan`. *Done when*, as run: `uv run pytest` 3495
passed, 1 skipped, 2 xfailed; `ruff check .` clean;
`replay_versions.py --ref d93dcf2`: no document or response differs in 16
of 16. Tool candidates: none.
*Swept after* (owner's ask, same day): every other `--field` example
tried on real data. `FIELD_EXAMPLES`' other two hold without a hidden
flag (`query-stages --day` still answers `variant.days`, one item); the
plan-trip skill's `propose-stages` and `query-places` paths resolve (the
latter on a copy of `20261223T082700Z-multi-day-alt`), as does
docs/development/tools.md's `inspect-route distance_km ascent_m`.
`query-local-facts`' country help named `chains.Żabka`, refused
`field_unknown`: the store's chains are `Dino` and `Biedronka`. The help
now names the tree as its detail does (`chains.<brand>`, `years.<YYYY>`),
and `FIELD_EXAMPLES["query-local-facts"] = "chains.Biedronka (with the
country PL)"`, which the example test resolves on the package's store.
`uv run pytest tests/cli tests/repo tests/unit` 2982 passed; `ruff check .`
clean.

### Task 3 — `query-request`

*What it returns.* The data `save-request` returns, for the run's newest
request record or `--version N`, read alone, never re-checked: the same
`_saved_data` (`cli/run.py`), so the two cannot drift, and the same short
view (`SHAPES["save-request"]` shared): `path`, `version`, `track`,
`stop_lines`, `open_questions`, `locked_decisions`, `note`, with
`--field request.day_terms` and the rest by `--field`.
`locks_checked_against` is the path of version N−1, the run's newest request
before N was saved, as `save-request` reports it (`cli/run.py:309-313`); null
for version 1.

*Checked at d93dcf2 (2026-12-26), on a scratch run of `multi-day-short`'s
inputs.* The two fields that `_saved_data` takes from outside the record:

- **`locks_checked_against` is not the row's `derived_from`**, the source
  this design named first. `save-request` reports the previous version on
  every save, while `derived_from` is set only on `--amend`
  (`cli/run.py:351`). On the scratch run: v1 whole (null, `[]`); v2
  `--amend` (`v1`, `[v1]`); v3 whole (`v2`, `[]`). Read from `derived_from`,
  v3 would answer null where `save-request` answered `v2`. Hence version
  N−1's path, as above.
- **`track.resolved` depends on the caller's directory.** `save-request`
  resolves a relative `track` against its working directory
  (`cli/run.py:326-327`) and refuses one that resolves to nothing: the same
  record saved from another directory was refused
  `request_track_not_found`. The resolved path is stored nowhere; the run
  keeps its own copy of the track (`manifest.json`'s `inputs.track`,
  `input/<name>.gpx`). Every later reader of the request's track resolves it
  against the caller's directory too (`cli/support.py:260` `load_track(request.track)`,
  `cli/stages.py:170`). Options: (a) resolve as `save-request` does, against
  the caller's directory, with the same rule as every other reader of the
  track: it equals `save-request`'s value when called from the same
  directory, as a planner does, and from elsewhere it gives what the other
  readers would read; (b) the run's own copy, absolute: works from anywhere,
  but answers a path `save-request` never gave, a second meaning of one
  field; (c) the resolved path stored in the record: a stored change for one
  response field. **Recommended: (a)** (*decided at design, to overrule*):
  one rule for the track's path across its readers, no stored change.

*Choice made at design.* The row's `{line, candidate_id, field, day}`: the
request holds no line's day (`resolve.stop_lines` gives `candidate_id`,
`field`, `line`); a reading's day is the stop candidates', so `day` is left
out (*decided at design, to overrule*).

*Model changes.* None. A command in `COMMAND_GROUPS` beside `save-request`;
`--version` absent from the run refused `request_version_unknown`, as
`query-stages` refuses `stages_version_unknown`; no run's request refused as
`newest_request` reports it. Manual cites D-02e, D-42, D-44.
docs/development/architecture.md's list of `cli.run`'s commands names it. The skill:
the two places it reads a request record's lines or day terms (step 1's
`stop_lines`, §3.1) name `query-request`.

*Done when* (L0): on a fixture run with three request versions, whole,
`--amend`, whole, saved and queried from one directory, its data equals
`save-request`'s response for each version, `locks_checked_against`,
`stop_lines` and `locked_decisions` included; `--version` takes an older
one; an unknown version is refused; `--field request.day_terms` resolves. Replay: no difference (no recorded
call). The closing run's review counts request-record reads (§ *Scope*,
item 4).

*Built* (2026-12-26, after task 2; 0.98.0, minor: a new command).
`query-request [--version N] --run` in `cli/run.py` beside `save-request`,
in `COMMAND_GROUPS`' §0–§1 group. `_saved_data` takes the path and version
rather than a `Document`, so both commands build their data from it; the
message's account of the record (`_accounted`) is shared too. One short view,
`short._REQUEST`, under both names. `locks_checked_against` is the
highest-numbered request row below N; `track.resolved` against the caller's
directory, option (a). The skill: step 1's save paragraph names it (rewrapped,
no line added: SKILL.md was at its 1200-line budget) and §3.1 takes
`candidate_id` from `save-request`'s or `query-request`'s `stop_lines`.
*Decided while building:* no run's request is refused `request_missing`, the
code four commands already give it; the message says `v<N> of <newest>`.
*Found while building:* docs/development/architecture.md no longer lists
`cli.run`'s commands (only its measured chain, which no run has yet), so
nothing there changed; D-02e had gone to 83 lines against its 75 with task 1,
now 74, the reason a view's key is read moved into *Rejected*, and the
`widened` detail left to its docstring. A save that changes nothing (D-44)
answers `locks_checked_against` with its own path, the newest before the
call; `query-request` for that version answers the one before it, which is
what its locks were checked against when it was written. Readers' grep
(`_saved_data|"query-stages"` over `src/`, `scripts/`, `tests/helpers/`):
`_saved_data` is per module, `cli/run.py`'s two calls only; no script keeps a
command list. Tests (`tests/cli/test_cli_run.py`, 2 new): on `multi-day-short`'s
`003-request-record` whole, `013-amendment-1` `--amend`, `003` whole again,
each `--version`'s data equals its save's whole data (`locks_checked_against`
v1, v2 for v2 and v3; `stop_lines` and `locked_decisions` non-empty), the
newest by default, `--version 4` refused `request_version_unknown`,
`--field request.day_terms` resolves; a run with no request refused
`request_missing`. *Done when*, as run: `uv run pytest` 3498 passed,
1 skipped, 2 xfailed; `ruff check .` clean; `replay_versions.py --ref
d93dcf2`: no document or response differs in 16 of 16 (wall 65.2 s against
72.5 s, every command ~10 % slower, those nothing touched too: the machine's
load). Tool candidates: none.

### Task 4 — the agent's decisions as a list

*Rule* (decided, owner, 2026-12-23): `decisions` is a list, a decision an
item, each one line, suggested at about 60 words and refused over 650
characters (100 words), at most 10 items (*recommended, decided at design,
to overrule*: the section keeps a total, as `left_out` does).

*Model changes.* `ReportProse.decisions: capped_lines(DECISIONS_ITEMS,
chars=DECISION_CHARS)`, default `[]`, replacing `capped_text(DECISIONS_CHARS)`;
`capped_lines` gains `chars`, its default `MAX_LINE_CHARS` (300), so
`left_out` is unchanged; `constants/result`: `DECISIONS_CHARS = 1300` →
`DECISION_CHARS = 650`, `DECISIONS_ITEMS = 10`. A stored document's shape
changes: a minor version.

*Readers* (grep over `src/`, `scripts/`, `tests/helpers/` at 941965b):
`cli/deliverables._read_prose` (made plain per line, as `left_out`);
`report/document.py` (a `- ` list, as `left_out`); `prose.written` (a
non-empty list reads as written, unchanged); `examples.example_report_prose`
(the 12-23 example's 8 items, shortened to placeholders);
`scripts/testing/planner_trial.report_prose` (reads through the model,
unchanged); `PROSE_SECTIONS` (unchanged). No grader reads `decisions`. The
rider page renders the MD, so it shows the list with no change of its own.
The skill's step 9 line and the field's description: a decision an item,
about 60 words. D-16 amended (design.md item 14).

*The sweep that reopens a recommendation.* Every recorded prose file holds
`decisions` as a string, and every one is over the item cap: 7 of 7, 781 to
1,235 characters (`multi-day-alt` inputs 160, 177, 178; `multi-day-short`
inputs 066, 074, 079, 088). The second recommendation, *an old string read
as one item, not refused*, holds only with the string exempt from the item
cap: a second cap, an exception. Nothing else reads a stored prose: only
`save-report --prose` validates one, and runs/ reports are not re-rendered.
Decided (owner, 2026-12-24, item 1 below): a string is refused, and the
seven recorded prose inputs are rewritten as lists.

*Done when.* L0: the 12-23 example (1,270 characters) refused as one item,
naming `decisions[0]`, and accepted as its 8; an 11th item refused; a string
`decisions` refused, `report_prose_unreadable` naming the list it needs; the
seven fixture prose inputs split on their own topics, no word changed. L1: a dry-run case carrying a list
through `save-report` to the MD (`- ` lines under *Decisions and
trade-offs*), the rider page (a `<ul>`) and `grade_run.py`. Replay:
`multi-day-alt` and `multi-day-short`'s reports and `report-prose-v<N>`
differ in that section alone (`--expect`). The agent's split is read in the
closing run.

*Built* (2026-12-26, after task 3; 0.99.0, minor: a stored document's
shape). As designed: `capped_lines(items, chars=MAX_LINE_CHARS)`;
`ReportProse.decisions: capped_lines(DECISIONS_ITEMS, chars=DECISION_CHARS)`,
default `[]`; `DECISION_CHARS = 650`, `DECISIONS_ITEMS = 10` replace
`DECISIONS_CHARS`. `_read_prose` makes `decisions` and `left_out` plain per
line in one loop; `report/document.py` writes it as `- ` lines, as
`left_out`. The example's three sentences are its three items. The field's
description, D-16 (*Why*, two lines: 75 of its 75) and the skill's prose
paragraph (rewrapped, 11 lines as before; SKILL.md 1200 of 1200) say a
decision an item, about 60 words. The seven fixture prose inputs split by a
script that asserts the items joined give the old text: `multi-day-alt`'s
one item a sentence (160: 7; 177, 178: 8, the 12-23 example's 8 topics),
`multi-day-short`'s one a paragraph (066, 074, 079, 088: 4); longest 323
characters. *Decided while building:* an item over the cap is refused
naming `decisions.0`, pydantic's spelling of `decisions[0]`; a string is
refused «Input should be a valid list», the model's own message, no
refusal of ours added; a stored prose now holds `"decisions": []` where none
was written, as `left_out`; `test_the_agents_text_is_shown_as_written` moved
its paragraph-and-list case to `judgement`, still prose, and checks the
decisions' markup per item. Readers' grep (`decisions` less `locked_` and
the manual's `decisions=` over `src/`, `scripts/`, `tests/helpers/`): the
model, `_read_prose`, `document.py`, `examples.py`, `deliverables`'
`written` list (unchanged), `planner_trial`'s `PROSE_SECTIONS` and
`report_prose` (through the model, unchanged); the trials' fixtures name
the section only. Tests: L0 (`tests/unit/test_report_document.py`) fixture
178 joined is refused at `decisions.0`, its 8 items accepted, the string
refused; (`tests/cli/test_cli_deliverables.py`) an item of 651 characters,
an 11th item and a string refused `report_prose_unreadable`, markup taken
out per item. L1: the dry run's case gains `prose` (sent with `save-report
--prose` for the saved plan's version; testing § 6 and the script's
docstring name it), on `multi-day`'s `base`;
`test_the_agents_decisions_reach_the_report_and_the_page_as_a_list`: the
MD's section is the items as `- ` lines, the page's a `<ul>` of them, every
grader passing. *Done when*, as run: `uv run pytest` 3503 passed,
1 skipped, 2 xfailed; `ruff check .` clean; `replay_versions.py --ref
d93dcf2` without `--expect`: `multi-day-alt` 6 documents and
`multi-day-short` 8 differ, `report-prose-v<N>`'s `/decisions` and the
reports' contiguous section lines alone (155–164, 103–109); with `--expect
'report/report-prose-v*.json::/decisions: *' --expect 'report/report-v*.md::*'`
none differs in 16 of 16, 29 and 48 lines left out. With `--repeat 3` the
medians are 64.7 s against 65.1 s: the worktree's 9–13 % in single
replays here and in task 3 was order on a hot CPU (owner: throttling), not
the change. Tool candidates: none.

### Task 5 — the requests' contact from an environment variable

*Fix* (decided, owner, 2026-12-23/24). `GPX_TO_TRIP_CONTACT`, beside
`GPX_TO_TRIP_RECORDINGS` and `GPX_TO_TRIP_PREFETCH`, read at each request:
set, the User-Agent is `gpx-to-trip/<version> (<contact>)`; unset or blank,
`gpx-to-trip/<version>`. `constants/network.CONTACT` removed; one function
both network modules call (`overpass.http_transport` and `http_status`,
lines 299 and 313; `prefetch/fetch.http_get`, line 79). Read per request, not at import, so a test sets it.

*Decided at design, to overrule:* no issue in a response when it is unset (a
throttled fetch already reports as a failed fetch); D-80 holds the sentence,
since the throttle is Wikimedia's, D-11 citing it; README's new
*Contact* paragraph names the project's address, the variable and why to set
it (Wikimedia counts a client with no contact as unidentified, 10 requests
a minute).

`scripts/testing/smoke_run.py` builds its session's environment empty, not
inherited (`env = {...}`, line 522), so it passes `GPX_TO_TRIP_CONTACT`
through where the runner's own environment sets it: without it the closing
run (task 8, live) fetches Wikipedia unidentified.

*Done when* (L0): `test_prefetch_fetch.py`'s identification test in two
cases, unset (no `(` in the User-Agent, Overpass and the fetch alike) and set
(the value carried); `src/` holds no e-mail address (grep). Replay: no
difference (recordings answer by URL).

*Built* (2026-12-26, after task 4; 0.99.1, patch: no run document records
the User-Agent, but a live run without the variable is throttled by
Wikimedia, so its fetches can differ). `constants/network`'s `CONTACT` and
`USER_AGENT` replaced by `CONTACT_ENVIRONMENT = "GPX_TO_TRIP_CONTACT"`;
`user_agent()` in a new `utils/network.py`, read at each call, the value
stripped. *Decided while building:* the function is in `utils`, not
`overpass`: `test_only_overpass_and_prefetch_touch_the_network` refuses one
network module importing the other, and `constants` holds no function.
`bench_endpoints.py` calls it too. `smoke_run.py` passes the runner's
variable through when set and not blank (stripped). D-80 (*Why*, *Detail*)
holds the rule, D-11's *Detail* cites it (D-80 57 → 61 lines, D-11 83 →
85); README's *Contact* paragraph under *Sources and attribution*;
architecture.md's `constants` and `utils` rows. The owner's development
environment sets the variable in `~/.bashrc` (the owner) and the untracked
`.claude/settings.local.json` (for the project's Claude Code sessions).
Readers' grep (`\bCONTACT\b|USER_AGENT|user_agent|User-Agent|GPX_TO_TRIP_CONTACT`
over `src/`, `scripts/`, `tests/helpers/`, `tests/unit/`, `tests/scripts/`):
the three requests (`overpass.http_transport`, `http_status`,
`prefetch/fetch.http_get`), `bench_endpoints.py`, `smoke_run.py` and the
tests; no other reader, and no run document records the header. Tests: L0
`tests/unit/test_utils_network.py` (unset, blank, set with spaces);
`test_prefetch_fetch.py`'s identification test, unset and set, over all
three requests (`http_status` added); `test_smoke_run.py`, the runner's
contact passed through only where set (unset, blank, set). *Done when*, as
run: `uv run pytest` 3510 passed, 1 skipped, 2 xfailed; `ruff check .`
clean; no e-mail address in `src/` (grep for any address: none);
`replay_versions.py --ref d93dcf2`: without `--expect` `multi-day-alt` 6
documents and `multi-day-short` 8 differ, task 4's; with task 4's two
`--expect` none differs, exit 0, no response differs (recordings answer by
URL). Tool candidates: none.

### Task 6 — a worker result checked against the right brief

*What the sweep shows.* The rule today is *each worker's newest brief of a
day stands* (D-71; `worker/review.standing_brief`, `research/merge.current_topics`,
and the quota in `worker/review`'s spend count read it alike). In the 12-23
run, day 1's sights plan v1 (seq 36, 1 candidate, the Milicz palace) and
plan v3 (seq 45, 4 other candidates, palaces and a ruin) shared no candidate:
the planner meant both. The rule read v3 as replacing v1, so v1's result was
refused `worker_brief_mismatch` (seq 50); the planner sent a copy with
`brief: null`, which `save-worker-result` stamps with the worker's newest
brief (day 2's, plan v4) and checks against it: claims dated 6 June, not 5,
retrievals counted twice, nothing said (seq 51). Over every scenario, two
plans brief one worker for one day twice: `multi-day-alt` v7 after v3 (day
2, 0 of 2 candidates shared) and this one (0 of 4). No recorded run holds a
re-plan of the same places. Both cases are a later plan *adding* to a day,
which the rule reads as a replacement.

*Two parts.* The null brief is a hole whatever the rule (part A); what
replaces a brief is the rule's question (part B, decided, owner,
2026-12-24, item 2: option (b)).

- **A. A result naming no brief.** Repaired to a brief only where the run
  determines it (D-96): the worker has one standing brief in the run.
  Otherwise refused, `worker_brief_unnamed`, listing the worker's standing
  briefs with their days. *Decided at design, to overrule*: a warning still
  saves claims checked against another day's dates.
- **B. A brief is replaced only by a later brief to the same worker for the
  same day that lists one of its candidates again.** A brief sharing no
  candidate with an earlier one adds to the day, and both stand, each owing
  its answer. Under it the 12-23 case's v1 and v3 both stand, and so do
  `multi-day-alt`'s v3 and v7.
- **One implementation for the three readers** (owner, 2026-12-24: «can
  code level check at least share common implementation?»). Today the rule
  is coded three times, each reading the sentence its own way:
  `worker/review.standing_brief` (over briefs, by their plans' days),
  `research/merge.current_topics` (the newest plan per day and worker), and
  `worker/review.allocated_by` (a `later` set, with the plan being saved
  passed as `briefed_next`). One function in `research/merge.py`, beside
  `current_topics`, over the run's plans in saving order, gives each topic
  the plan that replaced it, or none: `current_topics` keeps the topics it
  gives none; `standing_brief` maps the named brief to its plan and worker
  and follows it; `allocated_by` calls it with the submitted plan appended,
  and `briefed_next` goes. Its readers through `current_topics` follow
  unchanged, `unanswered_topics` (merge and `research_answered`) and
  `research/query.picked_refs`, but one: `research/done_for.py` keys the
  current topics by day and worker, one plan version a key (line 52), which
  (b) breaks, since two briefs may now stand for one day and worker. It
  reads the shared function instead: a finding's plan is briefed again
  where that function names a plan replacing it.
- **What the rider sees changes.** `DoneFor.current` is false where a
  finding's plan was briefed again (`types/research.py`), so today the
  report reads the research of a stop whose plan a later disjoint plan
  "replaced" as not current; under (b) it is current. Not checked on the
  recorded reports: in the 12-23 run the Milicz finding was saved under plan
  v3 at last (the copy naming brief v2), so whether a report showed it is
  the replay's to say, in `multi-day-short` and in `multi-day-alt` (v3 and
  v7, day 2), each difference named.
- **The skill.** Its step 5 says what a second plan of a day does: a plan
  listing other places adds to the day, one listing a place again replaces
  the earlier brief, whose result is then refused. The procedure's §5 read
  beside it (self-review.md, a skill change).
- **Standing**, in part A, is *not replaced* by the shared function,
  answered or not. `worker/review` already
  imports `research.merge`, so the dependency direction holds. L0 tests on
  the function: a disjoint later brief replaces nothing, an overlapping one
  replaces, another day's or another worker's replaces nothing; each reader
  tested through it once.

*Model changes.* None stored: a new issue code, and `allocated_by`'s
`briefed_next` and `next_day` parameters removed. *Done when* (L0, on the
12-23 case): the result naming brief v1 is saved
against plan v1 (dates 5 June); the null copy is refused while two briefs
stand, and repaired where one does. Replay: `multi-day-short` seq 50 and
51 change status, the worker results and merges after them differ, and
the report's research is current where it read as briefed again; the same
in `multi-day-alt` (each `--expect`). D-71 rewritten as one rule (design.md item 14).

*The dry-run cases* (L1, added 2026-12-26 at d93dcf2, design.md item 15). The
two recorded cases are additions on one day; no scenario holds a re-plan that
lists a place again, the case under which a brief is still replaced, nor a
result naming no brief while two briefs stand. `scripts/testing/dry_run.py`
gains one research order, `day-again`, with a case key `again` naming the
second plan and the first result: day 1 ranked once (`_rank_day`), a first
plan of the ranking's places 1–3 per topic (`CANDIDATES_PER_TOPIC`), a second
plan of day 1 for the same workers, then each result in the order the plans
were saved, then `merge-research`, the chain going on to the report. At
d93dcf2 day 1 of `multi-day.json` ranks 16 sights and 17 services places, so
both a disjoint and an overlapping second plan are drawn from the ranking
itself. Three cases in `tests/fixtures/dry-runs/multi-day.json`, each a test
in `tests/scenarios/test_dry_runs.py`:

| Case | Second plan | First result | Before (d93dcf2) | After |
|---|---|---|---|---|
| `research-day-again-other` | places 4–6: none shared | names its brief | `worker_brief_mismatch` on the first result | both saved; no `worker_brief_mismatch`; `merge-research` reports no `research_topic_unanswered`; the report's research for places 1–3 is current (`DoneFor.current`) |
| `research-day-again-same` | places 1, 4, 5: place 1 again | names its brief | `worker_brief_mismatch` | the same: the first brief replaced, its result refused, the second saved and merged; guards the replacing case |
| `research-day-again-unnamed` | places 4–6 | `brief: null` | saved, checked against the worker's newest brief, the second plan's | refused `worker_brief_unnamed`, naming both standing briefs with their days |

`research-day-again-other` and `-unnamed` are strict expected failures until
task 6 lands, as 12a recorded `fit-stops`' faults (§ *The items as found*,
rows 4 and 5), so the fix shows as an unexpected pass and removes the
marker; `-same` passes before and after. The case with one standing brief
and a null result (repaired, part A) is left to the L0 test: it needs no
second plan. *Before* is read from the rule at d93dcf2, not run:
the first run of the new order records it.

*Built* (2026-12-26, after task 5; 0.100.0, minor: a new refusal). As
designed: `research/merge.replaced_by(plans)`, the plans in saving order, maps
`(version, worker)` to the first later plan of the day briefing the worker
with one of its candidates again; `standing_version` follows it to the last.
`current_topics` keeps the topics it names none; `done_for` names a finding's
plan briefed again where it does, the standing plan as the later one;
`worker/review.allocated_by(plans, results, submitted)` reads it with the
submitted plan appended (`briefed_next` and `next_day` removed);
`standing_brief(named, briefs, plans)` follows a named brief through it, and
`standing_briefs` lists the worker's standing ones. A result naming no brief
takes the one standing brief; two or more standing, `save-worker-result`
checks it against no plan and refuses it `worker_brief_unnamed` (error,
`REFUSAL_REASONS` worded), the briefs listed with their days in `detail`.
*Decided while building:* the refusal only where the worker has briefs (a
worker with none keeps the run's newest plan, as before); a brief rewritten
for one plan counts once, the newer; the grader
(`less_evidence_never_improves_the_verdict`) is a fourth reader the design
did not list, standard library only, so it keeps its own reading, rewritten
to the rule; `research_answered`'s pass message reworded («each brief no
later one replaced»). Docs: D-71 rewritten as one rule (title, *Rule*,
*Why* with the 12-23 case, *Rejected*, a *Detail* bullet for a result's
brief; 73 → 86 lines, over its 75 budget by 11, a warning, against D-64 65
and D-79a 53 unchanged in length); D-64's quota bullet, D-79a, D-79a's
detail, placement's priority and research's addition bullet cite D-71's
standing brief; index §9's title. Skill step 5b: the wrong-brief sentence
now says what a second plan of a day does (1200 of 1200 lines, the quota
line joined to *One call per result* and `query-ranking`'s repeat sentence
shortened to pay for it); procedure §5 one sentence beside it, no command
named. The workflow drawings name no replacement rule. Readers' grep
(`current_topics|standing_brief|allocated_by|briefed_next|newest brief` over
`src/`, `scripts/`, `tests/helpers/`): the three designed readers,
`unanswered_topics` and `open_plans` and `research/query.picked_refs`
through `current_topics` (unchanged), the CLI callers, `grade_run.py`'s
property, and four comments reworded. Tests: L0 `replaced_by` (disjoint,
overlapping, another day's, another worker's; replaced in turn),
`standing_brief` (the 12-23 plans: plan 1 named stands, unnamed among three
refused, one standing repaired), the refusal's issue, `done_for` (a later
disjoint plan leaves research current), the quota (a disjoint second plan
leaves 17 counted, a re-plan listing place 11 again 5), the grader (disjoint:
both owed; overlapping: the second alone). Four tests written to the old
rule changed: two second plans now list a place again
(`test_each_days_newest_plan…`, `test_a_topic_briefed_again…`), two results
now name their brief (`test_the_merge_joins…`, `test_query_research_reads…`).
L1: `dry_run.py`'s `day-again` order, `again: {places, first_brief}`, and the
three cases, run before the change (HEAD in a scratch worktree, the new order
copied in) and after: `-other` refused `worker_brief_mismatch` twice before,
all four saved and nothing open after; `-same` refused alike both times;
`-unnamed` saved silently before, refused `worker_brief_unnamed` twice after,
the merge naming plan 1 open and `research_answered` failing. Not shown at
L1: `DoneFor.current`, since the dry run's empty results give no stop a
finding (`research_done_for` absent); shown at L0 and in the replay. The
cases pass as written, not first as strict expected failures: their *before*
was run instead. `research_departure_unexplained` is the script's, listed
under `by_the_script`. `multi-day-short`'s script: seq 50 now `ok`, seq 51
`error` with a `must` of `worker_brief_unnamed`; baseline rewritten
(`--write-baseline`, those two steps alone). *Done when*, as run: `uv run
pytest` 3524 passed, 1 skipped, 2 xfailed; `ruff check .` clean;
`replay_versions.py --ref d93dcf2` with task 4's two `--expect` and task 6's
(`plans/plan-v*.json`, `workers/merged-candidates-v*.json`,
`workers/research-plan-003.json`,
`workers/worker-result-research-sights-001.json`, `responses/45-`, `46-`,
`50-`, `51-`, every `merge-research` response, `save-report`'s
`/data/research_done_for/*`, the `research_answered` message in validations
and `validate-plan` responses): none differs, the worktree holding in every
scenario; exit 3 only because d93dcf2 no longer holds `multi-day-short`
under the grader's new reading, its plan 1 unanswered. What changed, against
HEAD: in `multi-day-short`, seq 50 saved against plan 1, the palace's
findings dated 5 June, not 6 June, and the report's line for it reads «On
Saturday 5 June …» where it read «No hours or access …»; plan 3's cap 35 → 23,
plan 1's quota of 12 counted while its brief stands (not named at design: the
rule's consequence); seq 46's refusal names plan 1 open too; `save-report`'s
current count 5 → 6. In `multi-day-alt`, `save-report`'s counts alone
(current 12 → 16): the report's wording names no later brief, so the rider's
text is unchanged. Tool candidates: the step table printed from a
`dry_run.py --json` report (each case's research steps, status and codes)
was written twice as a scratch script; a `--steps` view in `dry_run.py`
would replace it.

### Task 7 — the rows from 12a's triage

1. **`save-request --amend` compares validated values.** The amendment
   merged into the previous request as now, the merged request validated
   through `TripRequest`, and a field changed where its validated value
   differs from the previous one's (`request/versions.py:404-430`, the
   nested branch at 417 alike, a nested key by its validated value), so
   `"08:00"` equals `"08:00:00"` and `{"km": 28}` equals `{"km": 28.0,
   "minutes": null}`. *Done when* (L0): both recorded forms amend with no
   `amend_change_unaccounted`, a real change still needs its quote. Replay:
   no difference.
   *Built* (2026-12-26, 0.101.0 with rows 2–5). `amend_record` merges as
   before, collecting each key the amendment names (`_amended_days`' paths
   now candidates), validates, then keeps as changed only a key whose value
   in the validated dump differs from the previous one's; provenance is
   dropped for those alone, so a restated value keeps its quote. Tests
   (`test_request_versions.py`): `"09:00"` against `"09:00:00"`,
   `resupply_every` in its short form against its dumped one and a day's
   `"10:00:00"` against `"10:00"` amend with the request and `stated`
   unchanged; `"09:00"` with a real `max_distance_km` change names that key
   alone. Both fail on the old code. The row's `{"km": 28}` is the shape
   before `resupply_every.every`; tested on today's shape.
2. **The ride date's weekday.** `save-request`'s response and short view
   gain `start_date_text` (`utils/clock.date_text`, «Saturday 5 June 2027»),
   null without a date: a response field, its readers none but the agent.
   The plan stores no weekday (owner, 2026-12-24, item 3). *Done when*
   (L0): the response shows it; null without a date.
   *Built*. `_saved_data` adds `start_date_text`, so `query-request`
   answers it too; the short view keeps it beside `track`. Tests:
   `test_cli_run.py::test_the_saved_request_states_the_ride_dates_weekday`
   (null, then «Saturday 5 June 2027»), `test_cli_short.py`'s request view.
   *Readers* (`grep -rn start_date_text src scripts tests/helpers`): none
   but the two lines writing it. No document lists the response's keys, so
   the skill is unchanged.
3. **The Overpass cache root on stderr.** `find-places-along-route` writes
   one `progress` line naming the cache root, or that the cache is off,
   before its first query (`cli/places._places_cache`). *Done when* (L0):
   the command's stderr names the root, with and without `--cache-dir`.
   *Built*. `_search` writes `Overpass cache: <root, resolved>` once before
   its categories, or `Overpass cache: off (--no-cache)` / `(a replay)`.
   Test: `test_cli_places.py::test_the_call_names_its_cache_root_on_stderr`,
   the default, `--cache-dir` and `--no-cache`. No script parses the
   progress lines (grep over `scripts/`).
4. **`fit-stops` and a settle its draft folded.** The sweep adds a case:
   `move` indexes `index_of` as `settle` does (`day/stops.py:507-513`), so a
   draft folding a moved break crashes alike. Both by D-89: an adjustment
   whose break the draft's day does not hold is not carried, and the
   response names it (the D-89 wording `adjust-variant` uses). Never a
   traceback. *Done when* (L0): the reproduced draft (km 20, `multi-day`
   replay, `d1-rest-1.00h` settled) answers, naming the settle not carried;
   the same with a `move`. 12a's dry-run case changes from the crash to the
   answer (`--expect`).
   *Built*. `day/stops.place_stops` carries only the settles and moves
   whose break the day it builds holds; each other one is recorded in the
   day's placement `issues` (`_not_carried`): a settle `settle_not_carried`
   (D-89's code and severities: `info` where a stop of the day holds the
   place, `warning` where none does), a move `move_not_carried` (`info`, a
   new code: the break's rest is taken in the folding stop, and what the
   fold took away is already `only_service_removed`'s). `fit-stops` returns
   both from the final day. One implementation in the build, not a check in
   the handler, so any build that drops one says so; today only
   `fit-stops`' drafts reach it (a selection's own build holds its breaks).
   D-89 amended (rule, why, detail; 62 → 72 lines by `decision_counts.py`);
   `fit-stops`' help cites D-89. Tests: the dry-run case
   `test_a_draft_folding_a_settled_break_is_answered` (no xfail;
   `settle_not_carried` `warning`, the draft at a position holding no place);
   `test_cli_adjust.py::test_fit_stops_says_a_move_of_a_break_its_stop_takes_in_is_not_carried`,
   which fails on the old code with `KeyError: 'd1-rest-1.00h'`.
   *Decided while building, to overrule:* a second code for the move rather
   than one code for both (`settle_not_carried` keeps save-plan's meaning);
   the skill gains no line, the issue's message saying what to tell the
   rider (SKILL.md is at its 1,200-line budget).
5. **One bound for a draft stop at a day's end.** `stops/fit.price_stops`
   accepts `at_km` with `start_km ≤ at_km < end_km`, or `≤ end_km` on the
   last day, as `day/stops.stop_on_day` places it; otherwise
   `fit_stop_outside_the_day`. A refusal where there was an answer: a minor
   version (D-48). *Done when* (L0): a draft at a non-last day's end km is
   refused; at the last day's end km accepted. Replay: a difference only
   where a recorded draft sat at a day's end, each named.
   *Built*. `day/stops.on_day_km` is the one bound (`from_km ≤ km`, and
   `km < to_km` but on the last day), read by `stop_on_day`, `day_part_on`
   (which held it twice before) and `stops/fit.price_stops`, which takes the
   day's lastness and also refuses a km past the day's end; the epsilons
   it had are gone, so what is priced is what is placed. The refusal's
   message names the end km as the next day's start. Tests:
   `test_stops_fit.py::test_a_stop_at_a_days_end_km_is_the_days_only_on_the_last_day`;
   the dry-run case renamed
   `test_a_stop_at_a_non_last_days_end_is_refused_as_the_next_days` (no
   xfail). D-68 unchanged: its rule (a draft priced by placing it) is what
   the fix restores.
   *Rows 1–5 as run:* `uv run pytest` 3532 passed, 1 skipped, 0 xfailed,
   12 `BudgetWarning` (none new); `ruff check .` clean (`ruff format
   --check` flags `docs/plan/future/research/router-cascade.md` alone, not
   touched here). `replay_versions.py --ref HEAD` (876e7d6, tasks 1–6
   built): without `--expect`, every `save-request` response differs by
   `/data/start_date_text: added` and nothing else in 16 of 16; with
   `--expect 'responses/*-save-request::/data/start_date_text: *'` none
   differs, exit 0, wall 74.3 s against 74.5 s. Rows 1, 3, 4 and 5 change
   nothing a recorded scenario holds: no amendment restates a value in
   another form, stderr is not recorded, and no recorded draft folds an
   adjusted break or sits at a day's end. Tool candidates: none.
   *The slice's replay* (§ *Done when*; 2026-12-26, tasks 1–7 built):
   `replay_versions.py --ref d93dcf2` with task 4's two `--expect`, row 2's,
   and task 6's as its record lists them (`'*Every topic still owed*'`,
   `'responses/*-save-report::/data/research_done_for/*'`, and in
   `multi-day-short` `plans/plan-v*.json`, `workers/merged-candidates-v*.json`,
   `workers/research-plan-003.json`,
   `workers/worker-result-research-sights-001.json`, responses 45, 46, 50 and
   51, every `merge-research`): no document or response differs in 16 of 16,
   the worktree holding in every scenario; exit 3 only because d93dcf2 does
   not hold `multi-day-short` (`less_evidence_never_improves_the_verdict`), as
   task 6 recorded. Wall 71.7 s against 73.2 s. One difference inside those
   patterns that task 6's record does not name: in `multi-day-short`'s plans
   v1–v4, day 1's `placement.priority` 13 → 14 items and the Milicz palace's
   weight 2.50 → 3.00 with `priority` among its components («reported here,
   not applied»: the rider's line placed it). The palace's research now
   counts as current for plan 1, so it becomes a priority pick: task 6's
   rule working as designed, not a fault.
6. **A replay on the recording's clock** (§ *The items as found*, *From
   slice 12a*, row 6; swept and prototyped at d93dcf2, 2026-12-26). Built
   before tasks 4 and 6, whose replays name differences in the two
   scenarios this row's warnings sit in.
   - *Rule.* `replay_scenario.replay` runs a scenario's steps with the wall
     clock moved to its recording's start, the time in
     `scenario.json`'s `source.run_id` (every one of the 16 scenarios holds
     one), and ticking from there; durations are not moved.
   - *The sweep: the package's clock reads at d93dcf2.* Wall clock: 24
     reads, every one `datetime.now(UTC)`, none of `time.time`,
     `date.today` or `datetime.now()` without a zone. By what a replay does
     with each:

     | Reads | Where | Changes a replay's result? |
     |---|---|---|
     | a brief's or plan's `created_at`, a save's time | `cli/research.py:199`, `research/plan_review.py:700`, `cli/research_plan.py:236`, `cli/merge_research.py:280`, `cli/plan.py:288`, `cli/prefetching.py:148`, `worker/intake.py:110` | **yes**: `_stamp` (D-96) compares a source's `retrieved_at` date with the brief's day and the save's; the cause of the row |
     | the gap since the brief | `worker/review.py:319` | a figure only: `elapsed_since_plan_s`, a `CLOCK_KEYS` value, read by no grader |
     | run id, rows, events, close, report stamp, local facts' `created_at` | `runs.py:369, 507, 523, 592, 630, 673`, `cli/deliverables.py:141`, `cli/local_facts.py:270` | no: normalised (`CLOCK_KEYS`, ids) |
     | an Overpass answer's age, a cache entry's staleness | `discovery.py:271`, `overpass_cache.py:189, 196`, `overpass.py:549` | no: a replay answers from recordings by URL, its fetch time the recording's (`recorded.clock`), into an empty cache |
     | a page fetch's time | `prefetch/fetch.py:181, 463` | no: a replay serves recorded pages |

     Durations: `perf_counter` (`cli/app.py`, `cli/places.py`,
     `prefetch/fetch.py`, `prefetch/geosearch.py`, `cli/prefetching.py`)
     and `monotonic` with `sleep` for pacing (`prefetch/pace.py`,
     `prefetch/fetch.py:375`, `overpass.py:658`): moving them would stall
     the pacing and falsify the timings `replay_versions.py` reports, so
     the rule leaves them.
   - *The prototype.* `time_machine.travel(start, tick=True)` around the
     replay (`time-machine` moves the wall clock and leaves `perf_counter`
     and `monotonic`), each of the 16 scenarios replayed on today's clock
     and on the recording's, compared by `against_run`, the steps' status,
     the properties and `baseline.json`:

     | | today's clock | the recording's |
     |---|---|---|
     | baseline differences, `multi-day-short` | 7 (seq 27–30, 37, 38, 50: one more issue code each) | 0 |
     | baseline differences, `multi-day-alt` | 5 | 0 |
     | baseline differences, the other 14 | 0 | 0 |
     | steps not as recorded, properties failed | none | none |
     | documents differing between the two | — | the two scenarios' worker results' `repairs` alone (`multi-day-short` 6 files, e.g. `sights-002` 6 → 0; `multi-day-alt` 5 files, e.g. `sights-001` 7 → 2, the 2 left being repairs the baseline holds); the 14 others none |
     | replay time | 0.08–21.8 s a scenario | within noise of it (`multi-day-alt` 21.8 → 19.0, `multi-day` 10.9 → 11.7) |

   - *Cases it adds and removes.* Removes: a date-only value read against
     the replay's day, for every scenario recorded now or later. Adds: (1) a
     recorded run that crossed midnight UTC: its later results' dates fall
     after the moved clock's day by the hours the run took; none of the 16
     do (their baselines show 0), and the fix would be the clock moved per
     step, which the script does not record (each step's time is in the run's
     `events.jsonl`, not the scenario). (2) A trial (`planner_trial.py`,
     `worker_trial.py`) builds its state by `replay(until=…)` and then runs
     live on today's clock: its briefs are dated the recording's day, a live
     result's dates today's, inside the brief's day and the save's, so no
     repair; its `elapsed_since_plan_s` is days long, read by no grader.
   - *Options.* (a) Rewrite the two baselines: the warnings go until the
     next scenario recorded with date-only values; each baseline then
     records repairs its run never had. (b) This rule, with `time-machine`
     as a dev dependency (MIT): no product code. (b′) The same rule through
     a clock of the package's own (`utils/clock.now()` and an environment
     variable read in 15 modules): product code and a variable for a test's
     sake. (c) The replay's `figures` leave out repairs caused by the clock:
     the documents still differ from the recording's, and the clock's cause
     has to be told apart from a worker's own date mistake, which is the
     repair's whole point. **Recommended: (b)** (*decided at design, to
     overrule*: a dev dependency added).
   - *Where it goes.* In `replay()` itself, so every caller has it:
     `test_workflow_regression.py`, `replay_versions.py` (its worker loads
     the working tree's `replay_scenario`, so both versions replay on the
     recording's clock), `run_benchmark.py`, the trials and the CLI
     tests that replay a prefix. *Done when*: `uv run pytest` shows no
     `BaselineDifference` for either scenario on a day after its recording;
     a test gives a recorded result a date-only `retrieved_at` one day before
     the replay's clock and finds no `worker_retrieved_at_outside_the_run`;
     `replay_versions.py` against the slice's first commit shows no
     difference (both sides replay through the working tree's
     `replay_scenario.py`, so both run on the recording's clock).
   - *Built* (2026-12-26, on d93dcf2; no package version: nothing a run
     records changes). `replay_scenario.recorded_start(scenario)`, the
     `source.run_id` stamp or None; `replay()` runs its steps inside
     `time_machine.travel(started, tick=True)`, today's clock where None.
     `time-machine>=3.6` in the dev group (3.6.0 locked). Testing § 6,
     *The workflow regression*, says whose clock a replay runs on. Test:
     `test_workflow_regression.py::test_a_replay_on_a_later_day_reads_a_workers_dates_on_the_recordings`,
     `multi-day-short` replayed from 30 days after its recording, no
     `save-worker-result` returning `worker_retrieved_at_outside_the_run`;
     with `recorded_start` forced to None it fails (seqs 50, 51, 54, 55,
     62, 63, …). *Readers* (`grep -rn 'replay_scenario.replay\|\.replay('
     scripts tests`): the regression test, `replay_versions.py`,
     `run_benchmark.py`, `planner_trial.py`, `worker_trial.py` and the tests
     `test_cli_brief_rounds.py`, `test_cli_refusals.py` (2),
     `test_dev_page.py`, `test_planner_trial.py`, `test_smoke_run.py`: none
     compares a wall-clock value with today's; durations stay the
     machine's. *Done when*, as run: `uv run pytest` 3488 passed, 1 skipped,
     2 xfailed, warnings 11 `BudgetWarning` and no `BaselineDifference`
     (12 before: 7 in `multi-day-short`, 5 in `multi-day-alt`, counted as
     two warnings); `replay_versions.py --ref HEAD`: no document differs in
     16 of 16, both held, whole replay 61.7 s against 62.6 s;
     `ruff check .` clean. *Decided while building:* the design's *Done
     when* expected the two scenarios' `repairs` to differ from the first
     commit; they do not, since the harness is the working tree's on both
     sides, corrected above.
7. **`replay_versions.py` compares the responses** (§ *The items as found*,
   *From slice 12a*, row 7; designed at d93dcf2, 2026-12-26). Built after
   row 6, whose clock it relies on, and before tasks 1–6, whose changes it
   then checks: the response fields tasks 1, 3 and 7 row 2 add and the
   `fit-stops` answers rows 4 and 5 change.
   - *Rule.* Each replayed step keeps the command's whole response, and
     `replay_versions.py` compares the two versions' responses step by step
     as it compares their documents: normalised alike, reported beside them,
     `--expect` and `--full` applying to both.
   - *What the code does today.* `replay_scenario._steps` keeps a step's
     status, issue codes and message and drops the rest of the response
     (`scripts/testing/replay_scenario.py:306-345`); `replay_versions.compare`
     reads only the files a run's rows list (`documents()`). So a command that
     writes no document (`fit-stops`, the `query-*` commands,
     `adjust-variant`'s preview) and a response field beside a document
     (`save-report`'s, `save-request`'s `stop_lines`) are compared by status
     and codes alone.
   - *The premise: two replays of one version answer alike, normalised.*
     Tried at d93dcf2 on a scratch copy of `replay_scenario.py` keeping each
     step's response, under row 6's clock: each of the 16 scenarios replayed
     twice, the second from a `git archive` of HEAD's `src`, `tests/fixtures`
     and `example` in another folder, as `replay_versions.py`'s `--ref` side
     replays, into another work folder; each step's response compared through
     `_normalised` and `differences`.

     | Normalised | Lines differing over the 16 scenarios |
     |---|---|
     | the run's name, as documents are today | 299, in 16 of 16: `save-request`'s `track.resolved` and a request record's `parameters.record` hold each side's root |
     | and each side's root | 3, in `route-1-discovery-faults` seq 3003: a message and an issue naming the side's own `recordings` folder |
     | and each side's work folder | 0 |

     Size: 6.5 to 1,518 KB of responses a scenario (`multi-day-alt` 110 steps
     1.5 MB, `route-1-nothing-retrieved` 5 steps 6.5 KB), 8.6 MB a side. Time:
     the two replays of every scenario with the comparison took 2 min 23 s,
     against 2 min 8 s for the replays alone (row 6's sweep, 65.1 s and
     63.3 s a side), so the comparison and the process's start cost about
     15 s.
   - *Build.* `replay_scenario._steps` keeps each step's envelope (as
     `cli.main` printed it, the whole data with `WHOLE`); `replay()` and its
     other callers are unchanged, the envelope one more key of a step held in
     memory. `replay_versions.worker` writes each one to
     `<work>/responses/<seq>-<command>.json` beside the run, so the first
     round's responses stay to be compared, as its runs do. `compare` takes
     the responses as documents named `responses/<seq>-<command>`: a seq
     only one side holds is `only before` or `only after`, as a document is.
     `_normalised` is given each side's root and work folder beside the run
     names. The report holds `responses` beside `documents` and counts both
     in the exit code; `--expect 'responses/*-fit-stops::*'` narrows to a
     command as a document pattern does today.
   - *Cases it adds and removes.* Removes: a response change no document
     carries, unseen; a scratch script per check (12a's 2.5 and 3.2). Adds:
     (1) a package older than 0.53.0 answers with its short view where the
     working tree's answers whole (`WHOLE`), so every response differs: a
     `--ref` that old is compared on documents, its responses reported as
     not comparable; (2) a response is the whole data, so a change to one
     derived figure also shows in every response that carries it, named by
     one pattern.
   - *Options weighed.* (a) This rule. (b) Compare the short view a planner
     reads instead of the whole data: smaller, but the `query-*` commands'
     short views omit the very fields a `--field` reads, and a change to a
     cut field would not show. (c) Keep comparing by scratch script per
     change: no tool, and a check each time from nothing. **Recommended:
     (a)** (*decided at design, to overrule*: no product change).
   - *Done when.* In `tests/scripts/test_replay_versions.py`, beside its
     tests of documents: two replays of `route-2` differ in no response; a
     changed value in one step's response is a difference under
     `responses/<seq>-<command>`, cut at 80 characters unless `--full`; an
     `--expect` narrowed to `responses/*-<command>` counts it and leaves the
     others; a step only one side holds is `only before`. `replay_versions.py`
     at d93dcf2 against itself: no response differs. Its first use, task 7
     rows 4 and 5's replay, names the changed `fit-stops` answers with
     `--expect`.
   - *Built* (2026-12-26, on d93dcf2 with row 6; no package version).
     `Replayed.responses`, each step's envelope by `<seq>-<command>`, kept
     apart from `steps`, which `replay_scenario.py --json` and the trials
     serialise. `replay_versions.worker` writes them to
     `<work>/<scenario>/responses/<seq>-<command>.json` and adds to its row
     `places` (the side's root and work folder) and `whole`
     (`replay_scenario.WHOLE`); `compare` takes `places` to normalise beside
     the run names; `compare_responses` compares step by step, in the
     script's order; `report` holds `responses` and `responses_compared`,
     sifted with the documents' `--expect`, counted in `expected`;
     `passed` fails on a response difference; `render` says «no document or
     response differs», or how many of each, or that a side's short view
     left the responses uncompared. The script's docstring and testing § 6,
     *Two versions*, say so. Tests (`tests/scripts/test_replay_versions.py`,
     4 new): two replays of `route-2` answer alike and `report` passes; a
     changed `propose-stages` message is a difference under
     `responses/<seq>-propose-stages`, cut unless whole, and a step one side
     lacks is `only before`; an `--expect` narrowed to
     `responses/*-propose-stages` counts its line and keeps the other; a side
     with `whole` false is not compared and passes.
     *Found while building:* `save-research-plan`'s response reports each
     brief's `bytes`, and a brief names its run's path, so the figure varies
     with the work folder's path length: 18 bytes between the test's first
     two folders (`route-2…`, `route-2-again…`). `replay_versions.py`'s two
     sides (`a/w0`, `b/w0`) are equally long, which is why the premise check
     saw nothing; the test now uses equally long folders, and the figure is
     not normalised (a real size change would vanish with it). Testing § 6
     names the case. *Done when*, as run: `uv run pytest` 3492 passed,
     1 skipped, 2 xfailed, 11 `BudgetWarning`; `ruff check .` clean;
     `replay_versions.py --ref HEAD`: no document or response differs in 16
     of 16, both held (wall 63.2 s against 64.5 s). Checked on a seeded
     change (`fit-stops`' message suffixed, reverted after): `multi-day`
     reported 0 documents and 5 responses differing (`responses/46-fit-stops`,
     `92-`, `154-`, …), exit 3; with `--expect
     'responses/*-fit-stops::/message: *'` 5 lines left out, exit 0.

### Task 8 — the closing run

`scripts/testing/smoke_run.py tests/fixtures/smoke/multi-day-short`,
network live, on the owner's go; about $3.50 at 11a's run
(`20261223T170138Z-multi-day-short`, $3.44). The scenario gains two rider
lines and one label each (item 4 below, agreed by the owner, 2026-12-24),
so the two closing checks have
their inputs. Reviewed with `review-run`, which answers *the planner read
package source* (what a command's response lacked) and reads the agent's
split of its decisions. *Done when*: § *Done when*.

*Prepared* (2026-12-26). `scenario.json` gains item 4's two rider lines
(`normal`, before the hints) and three labels: `meal-picked-before-research`
and `climb-rest-named-not-served` with no judge (no kind fits; judged at the
review), and `decisions-as-list` (`report_prose`, `sections: ["decisions"]`:
§ *Done when*'s first outcome, the list read back through the model and its
caps; *decided while preparing, to overrule*). Turns and `stop` unchanged:
the meal's pick may add rider messages against the stop's 16.

*Run* (2026-12-26, on 7af9c66 with the scenario copied in, `dirty`; package
0.101.0, planner `claude-sonnet-5-6` at high, SDK 0.2.205): `multi-day-short-1-20261226T201739Z-multi-day-short`,
set `smoke-multi-day-short-20261226T201511Z.json` in `~/gpx-trial-12b/results/`.
Closed, reliable; 8 rider messages of 16, 100,378 output tokens, 990.6 s,
$4.96 ($3.44 at 11a's); every property passing but
`source_minutes_cite_a_finding` (skipped); labels 11 of 12 judged met,
`day-1-fill-30` not met; the two unjudged labels are the review's. Before
the run the SDK download stalled in the sandbox: the run then went
unsandboxed, and the SDK became the `trials` dependency group, locked at
0.2.205 (`pyproject.toml`, testing § 13).
*Reviewed* (2026-12-26, `review-run`). The three closing outcomes met:
the decisions a list of 6 items, the page's a list; the climb-rest wish
named as not served («The route has no climb long enough to count, so no
such stop is added.»); day 2's meal picked by the rider (request v5,
20:27:46) before its services research was planned (`research-plan-004`,
20:28:09). Exercised and met: tasks 1, 2, 4, 6 and task 7 rows 1–3 (row 1:
the day-2 amendment restated day 1's entry as `20` without `released`,
saved). Not exercised: task 3, task 5, task 7 rows 4–7. No package source
read; one Python call, the skill's close step. $4.96 against 11a's $3.44:
two more rider messages (a meal round each day), peak context 329k against
256k. Findings: four in § *The items as found*, *From the closing run*; the
detour of two places at one km and two tool candidates to future/v2.md.

### Task 9 — the rider's figure kept, the lines they said yes to checked

(§ *The items as found*, *From the closing run*, row 1; designed 2026-12-27
at 7af9c66 with the working tree's slice edits. The owner's decisions are
in § *Put to the owner at design*, *Task 9*.)

*The rule today, in a sentence.* A day's `spare_time_taken` entry holds one
figure, `minutes`, and `save-plan` refuses a plan whose stops on the entry's
lines, detours included, hold fewer minutes than that figure (0.5 min
tolerance), unless the entry is `released` (`request/review.spare_time_issues`,
called at `cli/plan.py:144`; D-68 *Detail*, *The record*). The figure is
therefore a floor, whatever the rider's words said.

*What the recorded entries show* (2026-12-27; every `spare_time_taken`
entry in `runs/*/input/request-record-v*.json`, and the newest plan of each
run the current model reads, replayed against the check;
scratch script `sweep_spare.py`, not kept):

- **The planner writes the lines' sum, not the rider's figure.** In each of
  the 11 entries of the three runs the current model reads (12-21
  multi-day-alt, 12-23 multi-day-alt, 12-26 closing run, 12-26 route-1
  smoke), `minutes` equals the own minutes of the stops on its lines exactly
  (45, 10, 45, 40, 10, 30, 30, 40, 25, 20, 25), detours left out. The older
  requests show the same: «day 1: ok» saved as 104.6 and 114.6, «yes lets use
  most of that time, rest … 15min, palac … 15min» as 55, «The 5 min looks at
  Fort Ostróg and the palaces.» as 25, «2. add zamek w olsztynie» as 45. The
  rider gave a figure of their own in a few entries only: «40min for a meal»,
  «quick 10min snack», «at least another 30min», «60min and we can adjust
  later», «30 min in Świdnica old town», «up to 30 min». The closing run's
  20 is that habit at work («5 + 5 + 10»); the row's account, the floor
  forcing it down, describes why a figure of 30 could not save, not why the
  planner chose 20.
- **The floor has never refused a plan.** No planning transcript under
  `~/.claude/projects/-home-emil-gpx-to-trip/` or `runs/.evidence/` holds
  `spare_time_not_placed` as a response; every hit is a development session
  reading the source. Replayed on the 11 entries' newest plans: each passes,
  because the placed figure is the lines' own minutes plus their detours
  (10.5–34.1 against 10–30), so it is above a figure that is the lines' own
  minutes by construction.
- **What the check adds over `validate-plan`'s `request_reaches_the_plan`**
  (D-56, `checks/run.py:211`; every line resolved is a stop or in
  `unresolved_stops`): an entry with no lines at `save-plan` (the closing
  run's v3–v5 state: 30 agreed, nothing placed yet); a line of the entry
  moved to `unresolved_stops`; a line's stop on another day. Each is a line
  the rider said yes to that is not a stop of its day; none needs a figure.

*The proposed rule, in a sentence* (option (d), found at design):
**`save-plan` refuses a plan where a line of an unreleased
`spare_time_taken` entry is not a stop of the entry's day, or where the
entry names no line; the entry's minutes are the rider's figure, recorded as
said and read by no check.** How the proposal compares with the figure is
told before the rider's yes, by `fit-stops` (`over_agreed_min`, the draft's
`agreed_minutes`), and the rider's yes to the lines is the agreement.
Whether the figure was a ceiling («up to»), a target («use 30 min») or a
floor («at least another 30min») stays in `stated`, read by the planner
when it drafts, never by a check.

*The sweep.* Columns: the rider's figure and its sense, the lines, the
placed minutes (own and detours) against the figure, the rider's answer;
the room and the day's deadline are ignored by every option (the deadline's
checks are `validate-plan`'s, D-74), and so is the order of the lines.

| # | Case | Now (floor) | (a) `up_to` flag | (b) `released` «up to» | (d) lines checked |
|---|---|---|---|---|---|
| 1 | «up to 30», 3 lines placed, 29.3, «ok» (the closing run) | refused unless the figure is rewritten (v6's 20) | passes | passes, the release quoting «up to» | passes, 30 kept |
| 2 | «use 30 min», proposal priced at 22, «ok» | refused; the planner must rewrite or release | refused (a target) | passes only by a release the rider never gave | passes: the rider's yes to 22 |
| 3 | «up to 30», proposal priced at 40, «ok» | passes (no upper check) | refused: the rider's yes to 40 meets a ceiling, a new amendment needed | passes | passes: the rider's yes |
| 4 | «at least another 30min» (12-02), 25 placed, «ok» | refused | refused (a target) | as 2 | passes |
| 5 | no figure («day 1: ok» to a priced proposal) | the planner must invent one (104.6) | must invent a figure and a sense | as now | passes; `minutes` null (item 2) |
| 6 | figure given, no lines yet, plan saved | refused | target refused; **ceiling passes** (0 ≤ 30): the case D-68 was made for lost | refused unless released | refused (no line) |
| 7 | a line moved to `unresolved_stops` | refused unless the rest reach the figure | target as now; ceiling passes | passes once released | refused (the line is not a stop) |
| 8 | a line's stop placed on another day | as 7 | as 7 | as 7 | refused |
| 9 | the rider gives the minutes up | `released`: passes | passes | passes | passes |
| 10 | the merge folds a break into a stop (D-85), its minutes moved | read by the floor | read by both bounds | as now | not read: no minutes summed |
| 11 | an amendment restates the entry with another figure (task 7 row 1's day-2 amendment: day 1's 20 without `released`) | saved if the words account for the key | as now | as now | as now: the figure is no check's, so restating it is harmless; the skill's wording keeps it the rider's |

(a) adds a field read by one check and an upper bound no recorded run needed
(case 3 refuses a rider's own yes), and loses case 6 for a ceiling unless it
also requires lines, which is (d)'s rule with a field on top. (b) uses
D-72's release, the rider giving the minutes up, for a rider who gave nothing
up; a released entry skips the check whole, so cases 6–8 pass with it, and
the planner must recognise «up to» each time (the closing run did not). (c)
loses the rider's figure, as the recorded entries already do. (d) removes the
floor, its tolerance and the detours' sum, and keeps every case the floor
caught in a recorded run's shape (6, 7, 8) by the lines alone.

*What it changes:*

- `request/review.spare_time_issues`: the rule above; the code stays
  `spare_time_not_placed`, its message naming the lines not answered (or
  that the entry names none) and the release as the way out; `detail` keeps
  `day`, `lines`, the unanswered lines, and the rider's figure as
  `agreed_minutes` for the message, drops `placed_minutes` and
  `detour_minutes`.
- `models/request.SpareTimeTaken`: descriptions of `minutes` («the rider's
  figure, as they said it: a ceiling, a target or a floor is in their
  words») and `lines` («save-plan refuses a plan where one is not a stop of
  this day»); the class docstring's invariant reworded (the figure kept
  apart from where it went stays; the check reads where it went).
  `minutes` becomes optional (`PositiveFloat | None`, owner, 2026-12-27,
  item 2): null where the rider took a proposal as it stood («ok»), its
  minutes the lines', priced by code and the planner's to refine.
- D-68 rewritten as one rule (design.md item 14): *Detail*, *The record*;
  *Why* gains the closing run's case and the recorded entries' figures;
  *Rejected* gains (a), (b) and the floor. `decision_counts.py D-68` before
  (74 lines, 9 out, 6 in) and after.
- `.claude/skills/plan-trip/SKILL.md`, the fill's record (lines 692–697)
  and step 5c's (855–859): `minutes` is the rider's figure in their words,
  never the lines' sum, and null where the rider's yes («ok») names no
  figure; `save-plan` refuses a line the rider said yes to that is not a
  stop of its day.
- Readers, by grep over `src/`, `scripts/`, `tests/helpers/` for
  `spare_time_taken|SpareTimeTaken|agreed_minutes`: `spare_time`'s
  `agreed` (`stage/readings.py:151`, dumped as is), `_day_value_text`
  (`readings.py:452`, sums the figures for «N min of spare time agreed»),
  `request/versions.py` (reads `stated` only), `request_record.py` and the
  model's old-format migration (move the dicts), `request/draft.py:214`
  (the example, a figure), `scripts/testing/restart_summary.py` (copies);
  `fit-stops`' `agreed_minutes` is the draft's, written by the planner. None
  reads the figure as a bound but the check. With `minutes` null:
  `_day_value_text` sums the figures given and names the entries without
  one («3 stops agreed»), `spare_time`'s `agreed` shows null, `restart_summary`
  copies it, the old-format migration moves it as it is; `fit-stops` takes no
  `agreed_minutes` for such a draft, as for the fill.
- The smoke label `day-1-fill-30` reads `minutes` 30 and needs no change.

*Done when*: L0, `tests/unit/test_request_review.py`, the sweep's cases 1,
2, 3, 6, 7, 8 and 9 (`spare_time_issues` refuses exactly 6, 7, 8); L1, a
dry-run case (testing § 6) carrying an «up to 30» entry placed at 29.3
through `save-request`, `fit-stops`, `save-plan` and the report, saved with
`minutes` 30, and an «ok» entry with `minutes` null through the same
commands; the replay (`replay_versions.py --ref` the commit before) shows
no document or response differing, since no recorded plan was refused.
What the planner writes as the figure is the next live run's (the skill's
wording), judged by `day-1-fill-30`.

*Built* (2026-12-27; 0.102.0, minor: a refusal's rule and a stored
document's field change). `SpareTimeTaken.minutes` is `PositiveFloat | None`,
default null; the class docstring, `minutes`, `lines`, `released` and
`DayTerms.spare_time_taken` reworded. `request/review.spare_time_issues`
reads the lines: an unreleased entry naming none, or naming a line no stop of
its day answers by `candidate_id`, is `spare_time_not_placed`; `detail` holds
`day`, `agreed_minutes` (the rider's figure or null), `lines` and
`lines_not_placed`; `placed_minutes` and `detour_minutes` dropped.
`stage/readings._day_value_text` sums the figures given and adds «spare time
agreed as proposed» for an entry without one. D-68 rewritten (*Why*,
*Rejected*, *Detail*'s *The record*): 74 → 88 lines, 9 out and 6 in
unchanged. SKILL.md: the fill's record (`minutes` the rider's figure, left out
on an «ok») and step 5c (never rewritten; the lines refused). The procedure
holds no part of the floor (`research.md` §4.1 and the workflow's table name
none): unchanged.
*Decided while building, to overrule:* the refusal keeps its code
`spare_time_not_placed`; the day-values phrase «spare time agreed as
proposed».
Readers' grep (`spare_time_taken|SpareTimeTaken|agreed_minutes|taken\.minutes`
over `src/`, `scripts/`, `tests/helpers/`): the check (rewritten);
`spare_time`'s `agreed` (dumps the entry, null carried); `_day_value_text`
(changed); `request/versions.py` (reads `stated`); `request_record.py` and the
model's old-format migration (move dicts); `request/draft.py`'s example (a
figure, kept); `fit-stops`' `agreed_minutes` (the draft's, the planner's;
unchanged); `restart_summary.py` (copies), `planner_trial.py` (a schema
path); no other reader of the figure.
Tests: L0 `test_request_review.py`, the sweep's cases 1, 2, 3 and 5 taken
(parametrised: «up to 30» at 29.3, «use 30» at 20, «up to 15» at 29, an «ok»
with null), 6 (no line), 7 (a line no stop answers), 8 (a line on another
day) refused, 9 (released) taken; L0 `test_stage_readings.py`, the
day-values phrase with a figure and without; L1 `test_cli_stages.py`, the
old floor's two tests replaced (a figure never summed; a line no stop answers,
`agreed_minutes` null), no-line refusal kept; L1 dry run, `multi-day.json`'s
`spare-time-up-to` and `spare-time-as-proposed`
(`test_an_agreement_is_saved_with_the_riders_figure_and_its_lines_as_day_1s_stops`):
both reach the report, the request holds 30 and null, day 1 holds the three
lines and the report's day row «3 attractions (20 min)»; on 7af9c66's
`review.py` the first case stops at `save-plan`.
*Done when*, as run: `uv run pytest` 3546 passed; `ruff check .` clean;
`replay_versions.py --ref 7af9c66`: no document or response differs in 16
of 16, wall 60.6 → 65.0 s (noise: no command's path changed but
`save-plan`'s, 1.50 → 1.52 s). The live outcome is the next run's.
Tool candidates: one, proposed: a rule replayed over every recorded run's
newest plan the current model reads (`sweep_spare.py` here, a scratch script
listing each run's entries and both rules' verdicts); needed once in this
task, and the same shape as row 6's replay on the recording's clock, which
takes scenarios only.

### Task 10 — a place keeps the name the rider was shown

(§ *The items as found*, *From the closing run*, row 2; designed 2026-12-27
at 7af9c66 with the working tree's task 9. The owner's decision is in
§ *Put to the owner at design*, *Task 10*.)

*The rule today, in a sentence* (D-41 *Detail*, owner, 2026-12-05):
**where the prefetch reached a place's article through the place's own
`wikipedia` tag, `merge-research` names the candidate by the article's title,
less a trailing parenthesis, and keeps OpenStreetMap's name in `osm_name`**
(`research/merge.merge_results`, the loop after the prefetch's findings;
`name_from: prefetch`). `resolve-stops`, `save-stop-candidates` and
`settle-stop` then call a stop on it so (`cli/stop_candidates._research_names`
→ `merge.prefetch_names`), and the variant, the plan and the report take the
stop's name from its candidate (`day/stops._stop_name`).

*When the name changes, in the closing run* (`20261226T201739Z-multi-day-short`,
`events.jsonl`): the rider's own line «palace in Milicz» resolved at
20:20:12 (seq 16), and the planner told it as «Pałac Maltzanów». The prefetch
answered at 20:21–20:23 (seq 31, 32), research merged at 20:29:05 (seq 77),
and the fill proposal at 20:29:59 still showed «Pałac Maltzanów» and «Ruiny
zamku w Miliczu». Those names came from `resolve-stops` at seq 66, which ran
before the merge. The first `resolve-stops` after the merge (seq 88, 20:30:25)
renamed both, and the plan (seq 94 on) and report show «Pałac w Miliczu» and
«Zamek w Miliczu». A name changes wherever the merge runs after the rider
first saw the place: every run, since research follows §4.1's proposals and
the rider's own lines resolve before any prefetch. Naming the place at the
prefetch instead would not help, because the rider's line resolved
3 minutes before the prefetch's answer.

*What the recorded renames show* (2026-12-27; every `name_from: prefetch`
candidate in `runs/*/workers/merged-candidates-v*.json`, 95 in 9 runs, 57
distinct places; the titles through today's `article_name`; scratch script
`sweep_names.py`, not kept):

- **28 keep their name**: the title is OpenStreetMap's name, up to case or a
  parenthesis («Zamek w Olsztynie (województwo śląskie)», «Jaskinia W
  Straszykowej Górze»).
- **5 extend it**: the title is OpenStreetMap's name with words added
  after it, the case the rule was made for: «Pałac» → «Pałac w Krzyżowej»,
  «Ratusz» → «Ratusz w Głogowie», «Diabelski Most» → «Diabelski Most w
  Czernej», «Kościół św. Idziego» → «… w Zrębicach», «Kościół św. Trójcy i
  św. Klary» → «… w Starym Sączu».
- **24 replace it**, the title another name for the place:
  - What the place is now goes missing: «Ruiny zamku w Miliczu» → «Zamek w
    Miliczu», «Ruiny Zamku Królewskiego w Nowym Sączu» → «Zamek Królewski w
    Nowym Sączu», «Ruiny murowanej strażnicy obronnej Przewodziszowice» →
    «Strażnica Przewodziszowice».
  - The part telling two places apart goes missing: «Zamek Dolny w
    Rożnowie» → «Zamek w Rożnowie» (Rożnów has two castles); «Zamek Bąkowiec
    w Morsku» → «Zamek Bąkowiec».
  - A different type: «Dwór obronny w Osetnie» → «Pałac w Osetnie»; «Ruiny
    zamku w Dubiu» → «Budowla obronna w Dubiu».
  - A different name: «Janosikowy Skok» → «Zbójnicki Skok»; «Dom Gotycki
    Muzeum Okręgowe» → «Muzeum Ziemi Sądeckiej»; «Pałac Maltzanów» → «Pałac w
    Miliczu»; «Klasycystyczny pałac Salischów» → «Pałac w Karminie».
  - A different style for the same name: «Kościół pw. Świętego Michała
    Archanioła w Dębnie» → «Kościół św. Michała Archanioła w Dębnie», «Zamek
    Bobolice» → «Zamek w Bobolicach».
  - Two where the title adds what OpenStreetMap's name lacks without
    starting with it: «Ostrężnik» → «Zamek Ostrężnik», «Kościół pw.
    Nawiedzenia Najświętszej Marii Panny» → «Bazylika … w Bardzie».

*The proposed rule, in a sentence* (the row's option (a), made exact):
**the article's title names a place only where it extends OpenStreetMap's
name, that is where it begins with the whole name, case-folded, followed by
more words; otherwise the place keeps OpenStreetMap's name, and the title
stays in its source (D-41).** The 5 extensions are renamed as today, and the
shown name is the start of the new one. The 24 replacements keep the name
the rider saw.

*The sweep.* Columns: the relation of the title to the name (equal, extends,
replaces), when the rider first saw the place (before the merge, after it,
never), and the options. Ignored by every option: the language of either
name, which worker researched the place, and whether the place became a stop.

| # | Case | Now | (a') extends only | (b) OSM's name, the title beside | (c) the first name shown kept | (d) OSM's name always |
|---|---|---|---|---|---|---|
| 1 | «Pałac» twice in Krzyżowa, shown before the merge | «Pałac w Krzyżowej» | as now: the shown name extended | «Pałac», the title in a second field read by the report | «Pałac»: the two places alike again | «Pałac»: as (c) |
| 2 | «Pałac Maltzanów», shown before the merge (the closing run) | «Pałac w Miliczu» | kept | kept, the title beside | kept | kept |
| 3 | «Ruiny zamku w Miliczu», shown before | «Zamek w Miliczu», «ruins» lost | kept | kept | kept | kept |
| 4 | «Zamek Dolny w Rożnowie», first shown after the merge | «Zamek w Rożnowie», the lower castle not told apart | kept | kept | the title, the first shown: the fault stays | kept |
| 5 | «Ostrężnik», a title adding the type in front | «Zamek Ostrężnik» | «Ostrężnik» kept (a loss) | kept, the title beside | as shown | kept |
| 6 | a title equal up to case or a parenthesis | the title | OSM's name (no change seen) | as (a') | as (a') | as (a') |
| 7 | a place no research merged, or a linkless place (geosearched, D-80c) | OSM's name | as now | as now | as now | as now |

(b) adds a field to a stop and to each reader of its name (the plan, the day
view, the checklist's matching of names, the report and the dev page) for
the one case (1) where a title says more. (c) needs a record of each name
shown, kept across `rank-candidates`, `resolve-stops` and `fit-stops`; a
place first shown after the merge (case 4) still gets the title's fault.
(d) undoes the owner's 2026-12-05 case. (a') keeps the merge's one decision
and adds one test, and case 5 is its only loss in the 57 places.

*What it changes:*

- `research/merge.py`: the renaming loop takes the title only where it
  extends `existing.name` (a module function, `extends_name(name, title)`:
  the title, case-folded, begins with the name case-folded and a space).
  `name_from: prefetch` and `osm_name` then mark only the extensions; the
  docstring's paragraph reworded.
- `models/research.MergedCandidate`: the docstring's naming sentence and
  `name_from`'s description («where the title extends OpenStreetMap's
  name»).
- D-41 *Detail*'s naming bullet rewritten as one rule, *Why* gains the
  closing run's case and the sweep's counts, *Rejected* gains (b), (c), (d);
  `decision_counts.py D-41` before and after.
- Readers, by grep over `src/`, `scripts/`, `tests/helpers/` for
  `name_from|osm_name|prefetch_names`: `merge.prefetch_names` (reads
  `name_from: prefetch`, so it narrows with the rule), its one caller
  `cli/stop_candidates._research_names` (`resolve-stops`,
  `save-stop-candidates`, `settle-stop`), `worker/intake`'s
  `worker_name_from_discovery` (a different field, a worker's name against
  discovery's: unaffected). The smoke label `milicz-on-day-1`
  (`place_in_plan`, the register's name «Pałac Maltzanów») is unaffected.

*Done when*: L0, `tests/unit/test_research_merge.py`: a title extending the
name renames it (case 1), a replacing title keeps the name with `name_from`
discovery (cases 2–5), an equal one up to case keeps it (case 6). Replay
(`replay_versions.py --ref` the commit before, with `--full`): five
scenarios hold prefetch recordings (`multi-day`, `multi-day-alt`,
`multi-day-short`, `route-1`, `route-2`), and the expected differences are
names, for the places whose title replaces OpenStreetMap's name, in their
merged candidates, stop candidates, variants, plans and reports. `multi-day-short`'s day 1 should read «Pałac
Maltzanów» and «Ruiny zamku w Miliczu»; `multi-day-alt` should keep
«Ostrężnik», «Zamek Bąkowiec w Morsku», «Zamek Bobolice» and «Zamek Rycerski
w Bydlinie», with «Diabelski Most w Czernej» unchanged. A refusal, or a
difference outside names, is a finding. No dry-run case: no new input
shape, and the recorded prefetch answers hold all three relations.

*Built* (2026-12-27, on e346473; 0.102.1, patch: names in run documents
change, no contract does). `research/merge.extends_name(name, title)`:
whether the title, case-folded, begins with the whole name and a space.
`merge_worker_results` renames a candidate from the prefetch only where it
does; `merge_worker_results`' docstring, `MergedCandidate`'s docstring and
`name_from`'s description reworded. D-41 rewritten (the *Rule*'s sentence,
*Why* with the closing run and the sweep, *Rejected* with (b), (c), (d), the
*Detail* bullet): 49 → 66 lines, 4 out, 3 in, owner marks 1 → 3.
*Decided while building:* a title that differs only in case keeps
discovery's name (the closing count's «Jaskinia W Straszykowej Górze»); the
put item's «seven» corrected to six (two types, four names, as the design
lists them).
Readers' grep (`name_from|osm_name|prefetch_names|extends_name` over `src/`,
`scripts/`, `tests/helpers/`): `merge.prefetch_names` and its caller
`cli/stop_candidates._research_names`, narrowed by the rule;
`worker/intake`'s `worker_name_from_discovery`, a different field; no script
or helper.
Tests: L0 `test_research_merge.py`, `extends_name` over seven pairs (two
extensions; another name, «ruins» dropped, a type added in front, case only,
a longer word) and the merge itself on a prefetch answer: «Pałac» named
«Pałac w Krzyżowej» (its parenthesis dropped), «Pałac Maltzanów» and «Ruiny
zamku w Miliczu» kept with `name_from` discovery.
*Fixture change, for the owner's review* (testing § 8: an input edited by
hand when what it must name changes): the first replay stopped
`multi-day-alt` at step 170 and `multi-day-short` at step 72, `save-plan`
refusing a checklist item naming a stop by its old title («Zamek w
Bobolicach», «Pałac w Miliczu»): the recorded planner copied the name the day
then showed. The `verification_tasks[].stop` of six recorded plan drafts now
name the stop as the day shows it: `multi-day-short` 062, 071, 076, 085
(«Pałac Maltzanów», «Ruiny zamku w Miliczu»), `multi-day-alt` 157, 174
(«Zamek Bobolice», «Zamek Bąkowiec w Morsku»); 12 values, nothing else.
*Done when*, as run: `uv run pytest` 3555 passed, 1 skipped; `ruff check .`
clean; `replay_versions.py --ref 7af9c66 --full` (task 9 committed between,
its replay no difference): all 16 hold; differences in `multi-day` (9
documents, 11 responses: «Janosikowy Skok» kept), `multi-day-alt` (32, 38:
«Ostrężnik», «Zamek Bobolice», «Zamek Bąkowiec w Morsku», «Zamek Rycerski w
Bydlinie»), `multi-day-short` (18, 19: «Pałac Maltzanów», «Ruiny zamku w
Miliczu», «Klasycystyczny pałac Salischów»), each `route-1` scenario but
`route-1-nothing-retrieved` (1 document each, `merged-candidates-v1.json`:
Bardo's church keeps «Kościół pw. Nawiedzenia Najświętszej Marii Panny»
rather than «Bazylika … w Bardzie»), and both `route-2` scenarios (1
document each: «Zamek w Żmigrodzie», a title equal to the name, now
`name_from` discovery with no `osm_name`, the name unchanged). Every difference is a name, a message or
day view carrying one, or one `reach` figure: `multi-day-alt`'s step 129
`propose-stages` reads 1 day differing and 2 kept against 2 and 1, since
`days_compared` compares days whole and the merge no longer renames a stop
between two proposals. Day 1 of `multi-day-short`'s report reads «Pałac
Maltzanów» and «Ruiny zamku w Miliczu», as the rider was shown.
Not seen: the live run, whose rider is told one name throughout.
Tool candidates: one, proposed: the scratch classification of a
`replay_versions.py --json` output into name differences and the rest (done
by hand here, twice); a `--expect`-like filter for «differs only in these
strings» would replace it.

### Task 11 — a track path naming the run's own copy

(§ *The items as found*, *From the closing run*, row 3; designed 2026-12-27
at c31bbd9. A local fix, *decided at design, to overrule*.)

*What happens, checked.* `save-request` resolves a relative `track` against
the caller's directory (`cli/run.py:327-328`) and refuses one that names no
file (`request/review._track_issues`, `request_track_not_found`). The
closing run's first draft named `input/multi-day-short.gpx`, the run's copy
(`manifest.json`'s `inputs.track`). From the repository that path names
nothing. The planner fixed it at once: one refused call. The rule is task 3's
(*`track.resolved` depends on the caller's directory*), and it stays.

*The options weighed.* The row's (a) offered to name the run's copy as a path
that resolves, `runs/<id>/input/<name>.gpx`. Checked against the scenarios
this time, that path breaks them. Every recorded request names the rider's
path (`example/<name>.gpx`, every draft under
`tests/fixtures/scenarios/*/inputs/` naming a `track`), and a replay rebuilds the run under a
new id, so a request naming the run's own folder would be refused on replay.
(b), a second base for a relative path inside the run, would change every
reader of `request.track` (`cli/run.py:327` and `:470`, `cli/support.py:260`,
`cli/stages.py:170`, `stage/selected.py:296` and `:324`), and they would then
disagree with `inspect-route` and `find-places-along-route`, which take the
path as given. (c) is a skill sentence for one refused call.

*Where the path came from* (re-checked 2026-12-27, the owner asking whether
task 15 covers it). The closing run's planner read `schema --model
request-record --example`, listed the run's `input/` and the repository's
`example/` folders, and wrote `input/multi-day-short.gpx`. The example's
placeholder track is `input/example.gpx` (`request/draft.example_record`),
the run copy's layout, and nothing beside it says otherwise: the field's
description is «Path to the GPX track used as the route backbone.»
(`models/request.TripRequest.track`). The fault is the information given,
the owner's point at task 15. Task 15's outline would carry the field's
description but not the example's value, so it does not cover this.

*The fix, at the source* (replacing the refusal-message branch designed
first, which patched around the example): the example's placeholder names a
track outside any run (`tracks/example.gpx`), and `track`'s description says
how it is read: the path as passed to `new-run --track`, resolved against the
caller's directory as every reader of it resolves it, never the run's own
copy under `input/`. The refusal stays as it is. *Model changes:* one field's
description; no shape changes.

*Done when* (L0): the example test that holds `example_record` to
`review_request` passes on the new placeholder; a test asserts the example's
track is not under `input/`. The next driven run's first `save-request` is
not refused `request_track_not_found` (its review). Replay: no difference (no
scenario records `schema --example`).

*Built* (2026-12-27, on c31bbd9 with tasks 12, 13 and 15; 0.103.0, minor for
task 15). `request/draft.example_record`'s track is `tracks/example.gpx`;
`TripRequest.track`'s description: «the path as given to new-run --track, read
from the directory the commands run in, never the run's own copy under
input/». Readers' grep (`example_record|input/example|tracks/example` over
`src/`, `scripts/`, `tests/helpers/`): `cli/route.EXAMPLES` and `examples.py`'s
docstring, neither reading the track. Tests: L0 `test_examples.py`, the
example's track not under `input/` or `runs/` and the description naming
`new-run --track`; the example still valid by its model and by
`review_request` (existing tests). Not seen: the next run's first
`save-request`.

### Task 12 — the skill says not to set the Bash tool's `allowed_domains`

(Row 4; designed 2026-12-27. The skill's wording, *decided at design, to
overrule*.)

*What the transcripts show* (2026-12-27; every Bash call in the three
recent planner sessions, each call written twice in a transcript, counted
once here). The closing run set `allowed_domains` on 7 of 106 calls, 11a's
run (`20261223T170138Z`) on 12 of 105, and the route-1-baseline run on none.
They named Overpass mirrors for `find-places-along-route`, Wikimedia hosts
for `prefetch-references` and `save-research-plan`, and OSM tile hosts. The
Bash tool's own description says the list applies in auto mode only and is
ignored in any other mode. Every planner session runs in `acceptEdits`
(`scripts/runtime/plan_trip.sh:38`, `smoke_run.py:549`, both trials), under a
sandbox whose network allows `"*"` (`scripts/runtime/planner_session.py:79`,
testing § 12). So the lists changed nothing: the
closing run's Overpass list left out `ovp.dresel.systems`, the server
discovery uses (`constants/network.DEFAULT_ENDPOINT`), and discovery
answered. Its one cost was the refused call, where `"*"` failed the tool's
input check. The prefetch's four failures were the proxy's 502, Wikipedia's
busy search, and an entity with no article, none of them a host the list
held back.

*The fix* (the row's (a)): one sentence in `.claude/skills/plan-trip/SKILL.md`
step 3, beside the paragraph naming the commands that use the network: the
session's settings hold the network's rule, so a call passes no
`allowed_domains`. (b), the skill naming each command's hosts, would add a
list to keep in step with the code for a setting the session ignores.
*Model changes:* none.

*Done when*: the next live planner run's transcript shows no Bash call with
`allowed_domains` (`transcript_stats.py --calls`, or the scratch count kept as
a tool candidate below), read at its review. *Tool candidate:* the scratch
count of a session's Bash calls by input key, which `transcript_stats.py
--calls` could print.

*Built* (2026-12-27). SKILL.md step 3, after the commands that use the
network: «The session's settings hold which hosts a command may reach, so
pass no `allowed_domains` to Bash.» *Decided while building:* no claim that
the sessions ignore it, since a session in auto mode applies it. The
procedure names no tool parameter, so nothing changes there; the workflow
drawings name no such step. Not seen: the next run's transcript.

### Task 13 — Overpass's `duplicate_query` page

(Smoke-run row 1; designed 2026-12-27. A rule question is put to the owner,
§ *Put to the owner at design*, *Tasks 13 and 14*, item 1. The runner's fix is
a development tool's, *decided at design, to overrule*.)

*What the server refused, measured.* The probe run
(`~/gpx-trial-12b-route1/results/probes/20261226T205536Z/…-probes/events.jsonl`)
and the planner's run (`20261226T205705Z-single-day`) sent the same six
queries (equal `digest` per category) from one address. A query's sending
time is its event's `ts` less its `duration_ms`.

| Category | Probe sent | Refused at (s after) | Answered when sent at (s after) |
|---|---|---|---|
| food | 20:55:37 | 92, 116 | 143 |
| supplies | 20:55:45 | 84, 108 | 143 |
| attraction | 20:55:51 | 79, 103 | 143 |
| rest | 20:55:59 | 71, 95 | 150 |
| natural | 20:56:08 | 62, 87 | 151 |
| settlement | 20:56:21 | 51, 75 | 146 |

All 12 refusals fell within 116 s of the same query, and all 6 answers more
than 142 s after it. Each query declares `[timeout:120]`
(`constants/network.DEFAULT_QUERY_TIMEOUT_S`). *Read as:* the server refuses a
query from one address while the same query sent less than its declared
timeout ago still holds a slot, even when that query has answered. The data
fit this reading; nothing published confirms it. future/v2.md's
bench note reached the same reading by another route («60 s apart (a repeat
too soon may be refused as a duplicate)»). Every `overpass_query` attempt in
the 68 kept runs (348 queries) was swept: these 12 are the only failed ones.
Slice 10's smoke run 1 (2026-12-11, 9 error pages of about 550 ms, the body
lost) also followed the runner's probes, which have run since 2026-11-27
(92cb8e7). It was probably the same case, but that is not shown.

*Where a duplicate can come from.* A run asks a query once: its cache serves
a repeat (D-20), and a failure is not cached. So the same text is sent twice
within 120 s only by: the runner's probes followed by the planner (both
cases seen); a planner re-running a call whose categories failed (as here,
at seq 16, refused again); `--refresh` or `--no-cache` within 2 minutes; two
runs on one track with different caches (parallel trials in two worktrees).
A client timeout does not cause one: the client waits 180 s
(`overpass._DEFAULT_HTTP_TIMEOUT_S`) against the declared 120 s.

*The runner's fix* (the row's (b)): `smoke_run.py` waits
`DEFAULT_QUERY_TIMEOUT_S` after the probes return before it starts the
session, and says so on stderr. A fixed wait, not one timed from the probes'
last send: about 10 s more on a live run, and no events read. *Only where
both sides query Overpass live* (owner, 2026-12-27: «add extra wait only
when smoke/planner tests are using network to get OSM data»). That is
`smoke_run.py --network live` alone, in its branch that runs the probes
(`smoke_run.py:1101-1104`). Under `--network recorded` the probes are
skipped and discovery answers from recordings (`GPX_TO_TRIP_RECORDINGS`,
`smoke_run.py:531-532`). `planner_trial.py` runs in a sandbox with no
network, and its «probes» check the sandbox, not Overpass. `worker_trial.py`
runs no discovery. None of them waits. *Done when*:
the next live smoke run's `overpass_query` events hold no `duplicate_query`
(its review); the runner's L0 tests run as now, since the probes run live
only.

*The rule, put to the owner.* Whether `find-places-along-route` itself
retries the page. Swept over the recorded refusals (the table's first
refusal per category), with the categories sent in sequence as the command
sends them:

| Option | The 6 recorded categories | A first refusal early in the window | Added cases |
|---|---|---|---|
| (a) retried like a gateway status, 5, 10 and 20 s | all 6 answer: food's third retry falls at 127 s, and the later categories are sent past their windows | given up after 35 s (a refusal at 10 s into it) | one message class among the retried ones (`_attempt` reads `server_error`) |
| (a2) retried once after the declared timeout, 120 s | all 6 answer, food after 120 s | answers | as (a), and a category waiting 2 minutes |
| (b) not retried; the runner's fix only; D-11 records the reading | as now: refused, the planner re-runs | as now | none |

What none of them changes: an error page with another message is still not
retried (D-11), and a category given up on still reports `null` (D-04).

*What each changes if chosen.* (a)/(a2): `overpass._request` treats an
`OverpassError` whose `server_error` names `duplicate_query` as retryable
(one constant, the message's marker, in `constants/network.py`); D-11's
*Detail* bullet on retries rewritten as one rule with the table above in
*Why*; L0 in `tests/unit/test_overpass.py` on a transport answering the page
then JSON, as the row names, with the waits read from a fake `sleep`; a
replay with a `duplicate` fault token, if `replay_scenario._faulted` gains
one. (b): D-11's *Detail* replaces «Retrying an error page like a 429 waits
until its message has been read» with the reading and its evidence; no code
in the package. In every option, D-11 is counted with `decision_counts.py
D-11` before (85 lines, 8 out, 12 in) and after, and future/v2.md's item is
already marked moved here.

*Built* (2026-12-27; no package code). `smoke_run.wait_out_probes(sleep)`:
prints why and sleeps `DEFAULT_QUERY_TIMEOUT_S`, called in the
`--network live` branch after the probes' report, so also after a miss
overridden by `--skip-probes`; the module's docstring says so in step 1.
D-11 per the owner's (b): the *Detail* bullet's last sentences rewritten as
one rule (an error page not retried; the one message read,
`duplicate_query`, and where it comes from), *Why* gains the measurement,
*Rejected* the two retries. `decision_counts.py D-11`: 85 → 97 lines, 8 out,
12 in, dates 4 → 6, owner marks 1 → 2. Readers' grep
(`wait_out_probes|DEFAULT_QUERY_TIMEOUT_S` over `scripts/`): `smoke_run.py`,
and `bench_endpoints.py`'s query texts (unaffected). Tests: L0
`tests/scripts/test_smoke_run.py`, the wait sleeping the declared timeout.
Not seen: the next live smoke run's discovery.

### Task 14 — a `--field` path starting with a wrapper's name

**Dropped** (owner, 2026-12-27: «drop 14»), on the owner's observation that
tasks 14 and 15 address one issue. Of the three wrapper refusals recorded,
both `data.` paths were guesses at `schema`'s class names, which task 15's
outline removes at the cause. The third, `record.request.preferences` on
`query-request`, recovered in one retry, since today's refusal listed
`request` among its keys, so (b) would have saved no call. Task 14 would only
have changed a refusal message no recorded run needed changed, and it adds a
case to the `--field` rule. Kept below as designed, in case a run shows a
wrapper guessed on a command other than `schema`.

(Smoke-run row 2; designed 2026-12-27. Put to the owner, § *Put to the owner
at design*, *Tasks 13 and 14*, item 2.)

*Every recorded refusal* (2026-12-27): 9 `field_unknown` events in the kept
runs (`refused_path`), and 4 `schema --field` refusals from the transcripts
of the three recent planner sessions (`schema` takes no `--run`, so it
records no event). That makes 13 in 3 runs:

| Refused path | Command | First wrong step | What the next call did |
|---|---|---|---|
| `data.schema.$defs.Limits` | schema | `data`, a wrapper | `schema.$defs.Limits.properties`: refused again (no such def), then `DailyLimits` |
| `data.schema.$defs.StopPattern` | schema | `data`, a wrapper | `schema.$defs.StopPattern`: refused again (no such def), then two more |
| `record.request.preferences` | query-request | `record`, the document's name | resolved |
| `RiderPreferences`, `schema.$defs.StopPattern`, `schema.$defs.Limits.properties` | schema | a def's name | a `$defs` path |
| `days.*.stops.*.name` ×2, `variant.stages.*.stops.*.name`, `variant.spare_time.room_minutes` | query-stages | a key of another command's data | a listed key |
| `days.*.topics.*.places.*.claims`, `places.*.name` | query-ranking | a key not held | a listed key |
| `places.*.tags.fee`, `places.*.tags.website` | query-places | an OSM tag no item holds | dropped |

Three of the 13 begin with a wrapper. Both `data.` paths held a second error
after it. So the wrapper cost one extra call in each of the two (refused at
`data`, then at the def). `record.` cost none beyond the one retry its
listed keys already gave.

*Options, with the cases each adds and removes:*

- (a) `--field` accepts a leading `data.`. It saves the extra call in both
  `data.` cases and none for `record.`. It adds a second spelling of every
  path to D-02e, the help, and the projection's keys (`data.schema…` or
  `schema…` in the answer). And it needs a check that no command's data
  holds a top-level `data` key.
- (b) The refusal looks past an unknown first step. Where a path's first
  step is not a key of the data, the refusal also tries the path without
  that step and says what it gives. If that path resolves, the refusal names
  it («`request.preferences` resolves»). If it fails further on, the refusal
  names where («`schema.$defs.Limits` is not a field … Available at that
  level: DailyLimits, …»). If its first step is unknown too, the refusal is
  as now. Nothing more is accepted; one branch in
  `cli/parsing._resolve`'s refusal at the first step, beside the envelope
  note it already makes for `status` and `issues`. It saves the extra call
  in both `data.` cases. For `record.` it names the path outright instead
  of listing keys. The other 10 are refused as now: each starts with a key
  the data holds, or is a single step, or (`days.*…` on `query-stages`,
  `places.*…` on `query-ranking`) leaves `*` first once its first step is
  dropped, which no object holds.
- (c) As now.

*Recommended: (b)*. Every `--field` command still reads a path only as
written (D-02e's reason: a mistyped path must not read as an answer), and the
one case it adds lives in a refusal. *Effort today*, apart: one branch and a
test in either (a) or (b).

*Done when* (if (b); L0, `tests/cli/test_cli_parsing.py` or the module's
test file): `data.schema.$defs.Limits` on `schema --model request-record` is
refused naming the `$defs` level's keys; `record.request.preferences` on
`query-request` is refused naming `request.preferences`; a path with an
unknown first and second step is refused as now. D-02e's *Detail* and
`FIELD_HELP` gain the sentence. Replay: no difference (a refusal's message is
recorded only in the scenarios that hold one; any difference is that text).

### Task 15 — a model's shape read by the document's own paths

(Raised by the owner at task 14's answer, 2026-12-27: the schema's
information is read the wrong way, or given without comment, and patches
then grow around it. Designed 2026-12-27 at c31bbd9; put in § *Put to the
owner at design*, *Task 15*.)

*What the planners did* (the transcripts of the route-1-baseline run and
11a's run, read in order). Neither planner ever made the plain `schema
--model request-record` call. Each read `--example`, which shows the
document's paths (`request.limits`, `request.preferences`) and no type
names. Then each wanted one field's shape and went straight to `--field`
with a guessed path:

| Run | Wanted | Calls, in order | Refused |
|---|---|---|---|
| route-1-baseline | what `request.limits` accepts | `data.schema.$defs.Limits`, `schema.$defs.Limits.properties`, `schema.$defs.DailyLimits.properties` | 2 |
| 11a | what `request.preferences` accepts | `data.schema.$defs.StopPattern` + `…TripPreferences`, `schema.$defs.StopPattern` + `…TripPreferences`, `RiderPreferences` + `StopRhythm`, `schema.$defs.RiderPreferences` + `…StopRhythm` | 3 |

Five refusals in two runs, one cause. The schema is addressed by pydantic's
class names (`$defs.DailyLimits`), and the caller knows only the document's
paths, which no response maps to those names. `data.` is the envelope's
key, and `Limits`, `StopPattern` and `TripPreferences` are names made up
from field names. The plain call would have shown the names, but it answers
the whole JSON Schema: 20 KB for `request-record`, 48 KB for `plan`, with
no view (`cli/route._handle_schema`). The skill sends the caller there «only
for a field the example does not show» (SKILL.md lines 45–46, 120–123),
which is exactly a one-field question, so `--field` is the call it reaches
for. Task 2 (`schema --help`'s `$defs` example) and task 14 (the refusal
naming the next level) each answer one symptom of this.

*The rule proposed, in a sentence:* **`schema --model M` answers an outline
of the model by the document's own paths, one line a field: its path, its
type (with the class name for an object), and the first sentence of its
description; the JSON Schema stays whole under `--field schema…`.** A
caller who knows `request.limits` from the example finds
`request.limits.max_distance_km: number|null` and the class beside
`request.limits: DailyLimits`, which is its schema's `$defs` name.

*Prototyped* (scratch `outline.py`, not kept; lists step in as `*`, a map's
key as `<key>`, each class expanded once per branch):

| Model | Lines | Outline | Schema whole |
|---|---|---|---|
| request-record | 80 | 9.8 KB | 20.0 KB |
| plan | 204 | 22.1 KB | 48.0 KB |
| worker-result | 40 | 3.2 KB | 8.4 KB |
| stop-fit | 7 | 0.6 KB | 1.7 KB |

From request-record's outline:

```
request.limits: DailyLimits
request.limits.max_day_duration_h: number|null — Hours the riding day may take: riding, breaks and the buffer, not the time off the bike before or after it (D-39)
request.day_terms.<key>.spare_time_taken.*.minutes: number|null — The rider's own figure, as they said it ('up to 30 min'), never the lines' sum; null where they took a proposal as it st…
request.preferences: RiderPreferences — What the rider wants the plan to offer: interests, priorities, declined places, a resupply rhythm
```

*Options, with the cases each adds and removes:*

- (a) The outline as `schema`'s answer, as above: `data.outline` (a list of
  lines) beside `model` and `class`. The JSON Schema moves out of the
  default view and stays readable by `--field schema…`, since task 1's
  widened projection reads the whole data. It removes the one-field
  question's guessing in both recorded cases with one call that names
  everything. It adds one function walking a schema (in `cli/short.py` as
  `schema`'s view, or beside `MODELS`), and the skill's two sentences
  change to «read the outline». `plan`'s outline is 22 KB, the largest.
- (b) `--example` also names each object's class (`types`: a map from the
  example's paths to class names). The caller still makes a second call
  into `$defs` and gets no descriptions.
- (c) `schema --field` reads the document's paths through `$ref`
  (`--field request.limits`). That gives one command a second meaning of
  `--field`, which D-02e keeps as one rule over data.
- (d) Task 14's (b) alone: each guess still costs a refusal, which now names
  the next level.

*Recommended: (a)*: the information is given by the names the caller holds,
with its comments, in one call, and no rule gains an exception. Task 14's
(b) stays for every other command. Task 2's example (`schema.$defs.DayPlan.properties`)
is kept, since it still resolves. *Effort today*, apart: the walk and its
tests, the skill's two sentences, the view's entry.

*If (a): model changes* none (a response's view; no stored document).
*Done when* (L0, the schema command's tests): for each model in `MODELS`,
the outline holds a line for every property its schema reaches (a sweep over
all 35 models, the count checked against a walk of `properties`);
`request.limits: DailyLimits` and the `max_distance_km` line are in
request-record's; `--field 'schema.$defs.DailyLimits'` still resolves. A
driven run then shows whether a planner's one-field question is answered in
one call (its review, `transcript_stats.py --errors`). Replay: no difference
(no scenario records `schema`).

*Built* (2026-12-27; 0.103.0, minor: `schema`'s default response changes).
`gpx_to_trip.outline.outline(schema)`, a new module beside `examples` (its
row in docs/development/architecture.md): one line a field,
`path: type[, required][ — first sentence]`. `schema --model` returns `outline`
in its data beside `schema`, and the short view drops `schema`
(`SHAPES["schema"]`), so `omitted` names it and `--field schema…` reads it
(task 1's widened projection). The message and the command's help say so.
SKILL.md's two sentences, docs/development/tools.md's paragraph on `schema`,
and D-92 (*Detail*, *Why*, *Rejected*; 32 → 52 lines, 1 → 2 out, owner
marks 0 → 2) changed with it.
*Decided while building* (each seen on the 35 models): a class is listed once,
at its shallowest path, breadth first, every other field holding it naming
that path. Expanded at every use, `country-facts`' outline (7.7 KB) outgrew
its schema (5.3 KB), and the first use put `DailyLimits`' fields under
`request.day_terms.<key>.limits`, not `request.limits`, the field the
route-1-baseline planner wanted. A field holding one of several classes
(`oneOf`) gets a line per class, `readings.* as LineReading — …`, its fields
under it: without it `stop-readings` was one line. `required` is marked, a
string's `format` shown (`string(date)`), and a sentence ends at a stop
followed by a capital, so «e.g. 'PL'» stays whole.
Sizes, outline against the schema whole: request-record 63 lines, 9.8 KB
against 20.1; plan 182, 23.1 against 48.1; stage-proposal 179, 21.6 against
40.8; stop-candidates 73, 9.4 against 17.3; worker-result 40, 3.6 against
8.4; country-facts 28, 2.4 against 5.3.
Readers' grep (`"schema"` over `src/`, `scripts/`, `tests/helpers/`):
`cli/parsing.FIELD_EXAMPLES` (still resolves, its test passes),
`extract_scenario.LEFT_OUT` (no scenario records `schema`), `planner_trial`
(builds the schema from the model); `tests/helpers/cli_helpers._run` reads
the whole data, so the existing schema tests read `data.schema` as before.
Tests: L0 `tests/unit/test_outline.py` (74): for each model, every property
name the schema reaches, walked apart from `outline`, has a line, and a path
repeats only under a union's classes; `request.limits` holds `DailyLimits`'
fields and the day's terms name it; `stop-readings`' two classes; a class
holding itself ends at its own line; a first sentence kept whole across
«e.g.». `test_cli_short.py`: the default view prints the outline and omits
`schema`, and `--field 'schema.$defs.DailyLimits'` resolves.
*Done when*, as run, for tasks 11 to 15: `uv run pytest` 3632 passed, 1
skipped; `ruff check .` clean (`ruff format --check` flags only
`docs/plan/future/research/router-cascade.md`, untouched);
`replay_versions.py --ref HEAD` (c31bbd9): no document or response differs in
16 of 16, both held. Not seen: a driven run's planner reading one field in
one call.
Tool candidates: two, proposed. The scratch count of a session's Bash calls
by input key (task 12; once here, and the next run's review needs it). A
per-category sending time of a run's `overpass_query` events against
another run's (task 13; `ts` less `duration_ms`, done by hand twice).

### Put to the owner at design

Answered (owner, 2026-12-24): «1a; 2. b + can code level check at least
share common implementation?; 3. a; 4. ok». Item 2's question is answered in
task 6 (*One implementation for the three readers*). The items as put:

1. **A report prose file holding `decisions` as one string** (task 4). Every
   recorded one (7 of 7, 781–1,235 characters) is over the new item cap of
   650 characters, so *read as one item* still refuses them all unless the
   old string is exempt. Options: (a) a string refused like any other wrong
   type, naming the list it needs; the seven recorded prose inputs rewritten
   as lists in the scenario fixtures, split on their own topics with no
   word changed, as the 12-23 example was: one rule, a fixture edit, the
   replay showing the reports' section as a list. (b) A string read as one
   item under the old 1,300 cap: a second cap for one shape, kept for files
   only replays send, since nothing else reads a stored prose. (c) A string
   read as one item and refused over 650: the recommendation as written,
   which refuses all seven. **Recommended: (a)**: one cap and one shape, and
   the case it removes is only ever a fixture's. Effort: the seven files
   split by hand.
2. **When a later research plan replaces a worker's brief for a day** (task
   6, part B). Today any later brief to the same worker for the same day
   replaces the earlier (D-71), and both recorded cases were additions of
   other places (0 shared candidates of 2 and of 4). Options: (a) keep the
   rule, and `save-research-plan` warns where its brief replaces an
   unanswered one, naming it, and the skill says to save a result before
   planning the same worker's next pass on that day: no rule change, and
   the 12-23 planner's two passes in flight are still one refused. (b) A
   brief is replaced only by a later brief to the same worker for the same
   day that lists one of its candidates again; a disjoint brief is an
   addition and both stand, each owing its answer: the three readers take
   the overlap, and both recorded cases stand as meant. (c) No brief is ever
   replaced: every topic owes an answer, so an abandoned pass blocks
   `adjust-variant` until it is answered, which D-71 rejected. **Recommended:
   (b)**: it serves both recorded cases and keeps D-71's reason (a re-plan of
   the same places withdraws the earlier brief); its cost is a candidate-set
   comparison in three places, which run per call over a few plans.
3. **The ride date's weekday in the plan** (task 7 row 2). The plan stores
   each day's ISO `date`; the report already shows it with its weekday.
   Options: (a) the response only (`save-request`'s `start_date_text`): no
   stored change. (b) Also a weekday field in each stored `DayPlan`: a minor
   version, a dry-run case, readers listed, for a value derived from one
   already stored. **Recommended: (a)**: the 11-14 run needed the weekday
   when reading the request, which (a) answers.
4. **The closing run's two rider lines** (task 8). To add to
   `tests/fixtures/smoke/multi-day-short/scenario.json`'s `rider`: «Day 2
   lunch: a sit-down meal of about 45 min; you pick the place from what the
   assistant offers», and «after each longer climb I like a short rest»,
   which the skill reads as the model's rest per climb, held only as an
   assumption (SKILL.md step 9). A label each, judged at the review if no
   judge kind fits (the meal asked before services research; the wish named
   as not served in *Decisions and trade-offs*). **Recommended:** these two,
   which give both closing checks their input without changing the run's
   other turns.

*Task 9* (put 2026-12-27). Answered (owner, 2026-12-27): «1d; 2 when you
show proposition ok means take it as it is and later it will be refined,
it's not ridder locked info but just planner sourced data, as most likely
code and alg propose that via model». Item 1: (d). Item 2, *read as (a), to
overrule*: an «ok» to a proposal takes the proposal as it stands, and its
minutes are the planner's data, which code priced and the planner may refine
later. They are not a figure the rider gave, so the entry's `minutes` is
null. The proposal's minutes stay recorded where they come from: in the lines
the rider said yes to, and in the stops `fit-stops` and the plan price. Only
a figure the rider stated («up to 30», «40min for a meal») is the entry's.
Refining an accepted proposal later is a new request version replacing its
lines. A stop moved along the day by step 6 still answers its line
(`candidate_id`), so (d) does not refuse it.

The items as put:

1. **What `save-plan` checks for a day the rider agreed to fill.** The
   check reads the entry's minutes as a floor. A rider who said «up to 30
   min» and accepted 29.3 min of stops cannot be recorded at 30, and the
   closing run saved 20, a figure the rider never gave. In every recorded
   run the planner wrote the accepted lines' own minutes as the figure, so
   the floor passed by construction and never refused a plan. Options: (a)
   an `up_to` flag beside the figure, the check refusing above a ceiling
   or below a target: one field more, a rider's own yes above a ceiling
   refused, and a ceiling with no lines placed passing; (b) no change, the
   planner recording «up to» as a `released`: D-72's release used for
   minutes nobody gave up, and a released entry skips the check whole;
   (c) as now; (d) the check reads the lines, not the figure: refused where
   a line the rider said yes to is not a stop of its day, or the entry
   names no line. The figure is kept as the rider said it, and `fit-stops`
   compares it with the proposal before the yes. **Recommended: (d)**: one
   rule with fewer cases (no tolerance, no detours' sum, no sense of the
   figure); it keeps each case the floor exists for (no lines yet, a line
   unresolved, a line on another day) and accepts the rider's yes in each
   sweep case (§ *Design*, task 9). D-68 amended.
2. **What `minutes` holds when the rider gave no figure.** In 12-12's run
   «day 1: ok» to a priced proposal was saved as 104.6, a sum the planner
   made. Under item 1's (d) no check reads the figure. Options: (a)
   `minutes` optional, null where the rider gave none: what the request
   holds is only what they said. The readers listed in task 9 take a null:
   `_day_value_text` counts figures only, and `spare_time`'s `agreed` shows
   null. A stored request gains a case; old records stay valid. (b)
   required, with the total `fit-stops` priced and the rider was shown
   where they gave none: no model change, but the rider's figure and a
   shown total look alike in the record. (c) required, the lines' own sum,
   as the planner writes it now. **Recommended: (a)**: unknown stays
   unknown (AGENTS.md § Code boundaries), and the planner's habit has no
   figure left to write.


*Task 10* (put 2026-12-27). Answered (owner, 2026-12-27): «a' — build task 10». The items as put:

1. **Which name a place keeps when its Wikipedia article's title differs
   from OpenStreetMap's.** Today the merge always takes the title. The
   rider then sees a place under one name in the proposals and under
   another in the plan: «Pałac Maltzanów» became «Pałac w Miliczu», and
   «Ruiny zamku w Miliczu» became «Zamek w Miliczu», losing «ruins». Of
   57 recorded places named from an article, 28 keep their name, 5 have it
   extended («Pałac» → «Pałac w Krzyżowej», the case the rule was made for),
   and 24 have it replaced. A replaced name loses «ruins» three times, loses
   what tells two places apart twice («Zamek Dolny w Rożnowie»), and is a
   different name or type six times («Janosikowy Skok» → «Zbójnicki
   Skok»; corrected from «seven» while building). Options: (a') the title only where it extends OpenStreetMap's
   name, otherwise OpenStreetMap's name: one test in the merge, and its one
   loss «Ostrężnik» not becoming «Zamek Ostrężnik»; (b) OpenStreetMap's
   name always, the title beside it: a field more in the stop and in each
   reader of its name; (c) the first name shown to the rider kept: a record
   of what was shown across three commands, and a place first shown after
   the merge still gets the title's fault; (d) OpenStreetMap's name always:
   «Pałac» twice in Krzyżowa again. **Recommended: (a')**: it keeps every
   recorded name the rider had seen except an extension that begins with
   it, and it fixes the 2026-12-05 case as before (§ *Design*, task 10).
   D-41 amended.

*Tasks 13 and 14* (put 2026-12-27). Tasks 11 and 12 are local, decided at
design. Answered (owner, 2026-12-27): «1b; 2 show me example», then, the
example shown, «b - but it looks like info provided in schemas is either
interpreted in worn way or provided without comment, then patches around
that are created». Item 1: (b), no retry, D-11 records the reading. Item 2:
(b). The remark is the rule question behind it, designed as task 15 and put
there (§ *Task 15*). The items as put:

1. **Whether discovery retries a query the server refused as a duplicate.**
   The route-1-baseline run lost its first two discovery calls. Overpass
   answered every category with an error page saying `duplicate_query`,
   and an error page is not retried (D-11). The runner's live probes had
   sent the same six queries from the same address 51–92 s before. All 12
   refusals came within 116 s of the same query, and every answer came more
   than 142 s after it. Each query declares a 120 s timeout, so the server
   refuses a repeat while the earlier one still holds its slot. It is the
   only failure in 348 recorded queries. The runner will wait 120 s after
   its probes either way (decided at design). Options: (a) retry the page on
   the gateway schedule, 5, 10 and 20 s: all 6 recorded categories answer,
   but a refusal early in the window is still given up after 35 s; (a2)
   retry it once after 120 s: every case answers, one category waits up to
   2 minutes; (b) no retry, D-11 records the reading: a planner re-running a
   failed call within 2 minutes still meets it, as this one did once.
   **Recommended: (b)**: both cases seen came from the runner's probes,
   which the wait removes. No rider's run has met it, and a retry rule
   would rest on a reading of the server that no published source confirms
   (§ *Design*, task 13). D-11 amended in every option.
2. **What `--field` does with a path that starts with a wrapper's name.**
   Planners wrote `data.schema.$defs.Limits` (the envelope's `data`) and
   `record.request.preferences` (the document's name); 3 of the 13 recorded
   refusals start so. Each `data.` path also held a second error, so it cost
   one extra call. Options: (a) accept a leading `data.`: it saves both
   extra calls, adds a second spelling of every path, and does nothing for
   `record.`; (b) where a path's first step is unknown, the refusal also
   tries the path without it and says what that gives («`request.preferences`
   resolves», or the next level's keys): it saves both extra calls, accepts
   nothing new, and leaves the other 10 refusals alone; (c) as now.
   **Recommended: (b)**: a path is still read only as written (D-02e), and
   the case it adds lives in a refusal (§ *Design*, task 14). Effort is one
   branch and a test in (a) or (b).

*Task 15* (put 2026-12-27). The items as put:

1. **How a caller reads one field's shape.** Twice a planner wanted the
   fields of one part of the request (`request.limits`,
   `request.preferences`). It knew those paths from the example and guessed
   the schema's internal class names (`Limits`, `StopPattern`), which no
   response had shown it: five refused calls in two runs. The plain
   `schema` call would have named them, but it prints the whole JSON Schema
   (20 KB for the request, 48 KB for the plan), so neither planner made it.
   Options: (a) `schema` answers an outline by the document's own paths,
   one line a field, with its type, its class name and the first sentence
   of its description (request-record 9.8 KB, plan 22 KB), the whole schema
   still readable by `--field`; (b) the example names each object's class:
   still a second call, and no comments; (c) `schema --field` reads
   document paths: a second meaning of `--field`; (d) task 14's refusal
   alone. **Recommended: (a)**: the caller is answered in the names it holds,
   with the comments, in one call (§ *Design*, task 15).

*Task 15* answered (owner, 2026-12-27): «option a». At that answer the owner
asked whether task 11 is still relevant once task 15 is added. Task 11 was
re-checked and redesigned at the example's value (§ *Design*, task 11).
Then (owner, 2026-12-27): «drop 14; for 13 add extra wait only when
smoke/planner tests are using network to get OSM data» (§ *Design*, tasks 13
and 14).

## Closing record (2026-12-27)

Closed by the owner on the second closing run's review. 0.97.0–0.104.0.

- **Met:** tasks 1 to 13 and 15 built; the closing runs
  `20261226T201739Z-multi-day-short` ($4.96) and
  `20261227T112718Z-multi-day-short` ($3.58, 11 of 12 labels, the twelfth a
  judge fault since fixed), and the route-1-baseline smoke run
  `20261226T205705Z-single-day`. Last checks: the full suite 3634 passed,
  1 skipped; `ruff check .` clean; `replay_versions.py --ref c31bbd9` 16 of 16
  scenarios with no difference.
- **Dropped:** task 14, covered by task 15 (owner, 2026-12-27).
- **Not exercised by a run:** tasks 2 and 3; task 7 rows 4 to 7. Their tests
  stand; a later run that reaches them is their first live check.
- **Left as is:** the second closing run's rows 3 (a grep over a run
  document) and 4 (the climb's rest) (owner, 2026-12-27).
- **Moved:** five tool candidates to future/v2.md (§ *For other slices*).
  The decisions: D-02e, D-11, D-16, D-41, D-68, D-71, D-80, D-89 and D-92
  amended; none new or retired.

## For other slices

| Row | To | State |
|---|---|---|
| What the closing run finds that only the recording can show | slice 13 | none at the review (2026-12-26) |
| Five development tool candidates (tasks 6, 9, 10, 12, 13) | future/v2.md § *Development tool candidates*, *From slice 12b's build* | placed at the close (2026-12-27) |

## The items as found

What each task rests on, as it was placed here, with its evidence.

### Moved from slice 12a (owner, 2026-12-24)

Rows slice 12a held from slices 11a and 12; 11a's text, with the tasks and
runs named here, is at the commit docs/plan/history.md gives.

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


- **`query-request`: a request's stop lines and locks with their ids.**
  `query-request [--version N]` would return the newest request record, each
  line as `{line, candidate_id, field, day}`, with `--field` over it, read
  alone and never re-checked (docs/development/adding-a-tool.md). On 12-23
  the planner read `request-record-v7/v10/v11/v12.json` with python four
  times and called `resolve-stops` with a made-up reading to list the ids;
  11a's closing smoke run read `request-record-v6.json` once for `day_terms`.
  11a pointed the planner at `save-request`'s `stop_lines` instead. A new
  command, not a fix (owner, 2026-12-23).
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

### From slice 12a

What 12a's register triage finds that changes behaviour, added at its close.

Rows 1–3 placed by the owner (2026-12-24), from the triage of
future/v2.md and v3.md; each checked against the code at 0.95.0 that day.

1. **`save-request --amend` compares raw values.** *What happens*: slice
   8a's first run (`20261118T073335Z-single-day-alt`, 2026-11-18) was
   refused `default_start_time: "08:00"` against the stored `"08:00:00"`,
   and `resupply_every: {"km": 28}` against `{"km": 28.0, "minutes":
   null}`, as changes needing a quote (`amend_change_unaccounted`);
   reproduced 2026-12-05 on 0.46.0 with `"09:00"` against `"09:00:00"`.
   *Why*: the amendment's raw JSON is compared with the stored request
   dumped, before validation (`request/versions.py:426`, `request.get(name)
   != value`; nested fields at line 416), so a value written in another form
   is a change, and the refusal comes before D-44's unchanged revision is
   reached. *Fix*: compare the validated values. *Cost today*: a refused
   call, seen once in the recorded runs. *Kind*: a local fix; L0 on the two
   recorded forms, the replay showing no difference.
2. **The ride date's weekday in the request response and the plan.** *What
   happens*: in `20261114T144756Z-single-day` the agent computed the
   weekday by hand, and it is what exposed the non-trading Sunday. The
   report states the date with its weekday (`report/content.py:324`) and
   the moment a place's hours are read at carries one
   (`hours._moment_text`); A-11's derived date in `save-request`'s
   response and in the plan does not: `utils/clock.date_text` is read by
   the report alone. *Kind*: a new field in a response and in a stored
   document, so its readers are listed by grep over `src/`, `scripts/` and
   `tests/helpers/` and a dry-run case carries it to the report and the
   graders (AGENTS.md § Working approach); a minor version.
3. **The Overpass cache root named on stderr.** *What happens*: without
   `--cache-dir`, `find-places-along-route` caches under `.cache/overpass`
   beside the run directory (`cli/places.py:552`, `run.path.parent`), so a
   run under another `--runs-dir` — a scratch directory, a second
   checkout — shares nothing with the warm cache and re-queries every
   category live, with nothing but the timings to show it: about four
   minutes of needless querying on 2026-11-03. *Fix*: a line on stderr
   naming the cache root at the start of a call, the cheaper half and the
   one that would have caught it. *Rejected for now*: the default anchored
   to the repository rather than to the runs directory (it moves D-20's
   rule). *Kind*: a local fix; stderr is not in a run's record, so the
   replay cannot show it: L0 on the command's stderr.

Rows 4–5 from 12a's design of its task 3.2, the one-day build for
`fit-stops` (moved by the owner, 2026-12-24); both before that change,
found by its sweep. 12a's dry-run cases record each as it is, so the fix
here shows as a change (slice 12a's 3.2, docs/plan/history.md).

4. **`fit-stops` crashes where a draft stop folds a break the newest
   adjustment settles.** *What happens*: reproduced at 941965b on a
   scratch copy of the `multi-day` scenario's replay, whose newest
   adjustment settles `d1-rest-1.00h` (a cyclists' service point at km
   22.2). A one-stop draft for day 1 at km 2 or km 20 (`{"day": 1,
   "stops": [{"name": "x", "at_km": 20.0, "minutes": 10.0}]}`) folds the
   rest mark at 1.00 h into the drafted stop (D-85's merge), so the day
   built with the draft has no break of that name, and `place_stops`
   raises `KeyError: 'd1-rest-1.00h'` (`day/stops.py:509`, `index_of`):
   a traceback, no response. The same draft at km 45 answers. The cause:
   `adjust_variant` checks each `break_id` against the selected variant
   (`stage/adjust.py:65-84`), not against the day the draft's prefix
   builds, and `place_stops` indexes the settle without a check.
   *Fix, to design here*: D-89 already holds the rule ("what a change
   takes away is said, and so is a settle no longer carried"), so the
   settle of a break the draft folded is not carried, and the response
   says so, as D-89 has it said elsewhere; never a crash. *Kind*: a local
   fix applying D-89; L0 on the reproduced draft, and 12a's dry-run case
   changes from the crash to the answer, named.
5. **A `fit-stops` draft stop at a non-last day's end kilometre is
   priced for that day and placed on the next.** *What happens*:
   `price_stops` accepts a stop at `day.start_km ≤ km ≤ day.end_km`
   (`stops/fit.py:70`, inclusive at the end), while `stop_on_day` gives a
   kilometre at the day's `to_km` to the next day unless the day is the
   last (`day/stops.py:214`). A planner who writes the day's end
   kilometre as a stop's `at_km` gets day N's figures without the stop,
   and day N+1 gains it unreported. Read from the two bounds at 941965b,
   not tried on a run. *Fix*: one bound for both: `price_stops` refuses
   a kilometre at a non-last day's end (`fit_stop_outside_the_day`, as it
   refuses one beyond the day), so what is priced is what is placed.
   This also removes the one difference 12a's one-day build has from a
   whole build (a research pick taken by the next day's stop). *Kind*: a
   local fix, a refusal where there was an answer (the package version's
   minor, by D-48's line); L0 on a draft at a non-last day's end km and at
   the last day's end km (accepted).

   *The dry-run cases for rows 4 and 5* (built in 12a, its 3.2;
   placed by the owner, 2026-12-26): `tests/scenarios/test_dry_runs.py`
   holds `test_a_draft_folding_a_settled_break_is_answered` and
   `test_a_stop_at_a_non_last_days_end_is_placed_on_the_day_it_is_priced_for`,
   each a strict expected failure (the suite's two xfails), driven by
   the `multi-day` dry run's `what-if-*` cases. Each fix shows as an
   unexpected pass, which fails the suite: the fix removes its marker.

Row 6 placed by the owner (2026-12-26), seen in 12a's batch 1 and its
cause found at its close.

6. **`multi-day-alt` and `multi-day-short` differ from their baselines
   on any day but the one they were recorded on.** *What happens*:
   `test_workflow_regression.py` warns (`BaselineDifference`) that
   `save-worker-result` steps return one issue code more than recorded:
   seven in `multi-day-short` (`/steps[27]`, `[28]`, `[29]`, `[30]`,
   `[37]`, `[38]`, `[50]` of `baseline.json`), five in `multi-day-alt`
   (`[30]`, `[47]`, `[60]`, `[80]`, `[88]`); at 0.96.0 and at 22ae6fd
   alike, so no change made it. The added code is
   `worker_retrieved_at_outside_the_run` on every one (reproduced
   2026-12-26). *Why*: the two scenarios' recorded worker results write
   each source's `retrieved_at` as a date only, `2026-12-23` (20 and 22
   such values; no other scenario has one); the replay runs on today's
   clock, so the brief's `created_at` and the save's time are the replay's
   day, and `worker/intake.py:_stamp` repairs a date before the brief's
   day (D-96). On 2026-12-23, when both baselines were written, the dates
   fell inside the run. `replay_versions.py` does not show it: both sides
   run on the same day. *Options*: (a) rewrite the two baselines
   (testing § 8): the warnings go from now on, but each baseline then
   records a repair its recorded run never had, and a scenario recorded
   later meets the same on its next day; (b) the replay gives the
   commands the recording's clock (the day of the scenario's first
   recorded call), so a replay's documents are the recording's whatever
   the day; (c) the replay's `figures` leave out repairs whose cause is
   the clock, as `replay_scenario.CLOCK_KEYS` already leaves out the
   values the clock wrote. *Recommended*: (b), the one that removes the
   class: every date-only value a recorded worker wrote is then read on
   its own day. *Kind*: a test-harness fix, no product change; shown by
   the two warnings gone on a day after the recording, and a test giving
   a recorded result a date one day before the replay's clock.

Row 7 placed by the owner (2026-12-26), a tool candidate from 12a's
batches 2 and 3.

7. **`replay_versions.py` comparing the responses, not only the
   documents.** *What happens*: a replay keeps each step's status and
   issue codes and drops the response's data
   (`scripts/testing/replay_scenario.py:329-336`), so a command that
   writes no document is not compared across two versions: `fit-stops`'
   answer, the `query-*` commands, `adjust-variant`'s preview, and a
   response field beside a document (`save-report`'s). 12a needed it
   twice and checked each by a scratch script: its 2.5 (`save-report`'s
   handler split, its *Done when* naming the response) and its 3.2 (the
   one-day build, `fit-stops`' answers unchanged; each version on its
   own run, since the old package cannot read a new run's rows). What
   the existing tools give: the scenarios' `baseline.json` holds status
   and codes, the dry-run cases assert one value each, and
   `replay_versions.py` compares the two versions' documents whole.
   *Proposal*: each replayed step keeps its response, normalised as the
   documents are (`replay_scenario`'s clock keys, ids and run paths), and
   `replay_versions.py` reports a response's differences beside the
   documents', `--expect` and `--full` applying to both. *Why here*:
   rows 4 and 5 change `fit-stops`' answers on purpose; the dry-run cases
   show the intended change, and only the comparison shows nothing else
   in the answers moved. *Kind*: a development tool, no product change;
   a test where `replay_versions.py` has one, and its first use is rows
   4 and 5's replay, the changed answers named with `--expect`.

### From the closing run (owner, 2026-12-26)

Found by the review of task 8's run (`20261226T201739Z-multi-day-short`,
set `smoke-multi-day-short-20261226T201511Z.json` in `~/gpx-trial-12b/results/`;
reviewed 2026-12-26, the review deleted once these rows were placed). Placed
here by the owner as proposed. None is a code fault: rows 1 and 2 are a rule
meeting a case it did not foresee, so they go to design (design.md item 10).

1. **A rider's «up to N» agreement is recorded as fewer minutes.** *What
   happens*: the rider gave day 1's spare time as «Use up to 30 min of it for
   things to see from outside along the way, your pick.»; request v3 saved
   `day_terms.1.spare_time_taken` with `minutes: 30` and those words. The
   planner drafted three outside-only sights at 5, 5 and 10 min, and
   `fit-stops` answered «20 min and 9.3 min of detours, 29.3 min in all;
   -0.7 min against the agreed 30». Adding them as request lines (v6), it
   rewrote the entry's `minutes` to **20**, quoting «Use up to 30 min … / ok,
   add them.»: a figure the rider never gave, saved with no refusal, since
   the stated words account for the changed key. *Why*: D-68's record reads
   an entry's minutes as a floor: `save-plan` refuses stops joined by
   `candidate_id` holding fewer minutes than agreed, detours counted
   (`spare_time_not_placed`), unless the entry carries the rider's release.
   Placed 29.3 against an entry of 30 would be refused, so the only entry
   that saves is one at or under what is placed; the rider's words set a
   ceiling. 11a's run (`20261223T170138Z-multi-day-short`) met the smoke
   label `day-1-fill-30` only because its fill, 5 + 16 min with detours,
   reached 30; this run's label failed on it. *Options, to weigh at design*:
   (a) the entry records the rider's figure and whether it is a ceiling or a
   target (`up_to`), and `save-plan` refuses only what passes a ceiling or
   falls short of a target; (b) the entry keeps the rider's figure and the
   planner gives the shortfall a `released` in the rider's words («up to»),
   no model change, the skill told so; (c) as now, the planner records the
   placed figure: the rider's 30 is lost from the request. *Recommended at
   finding*: (a) or (b), to be swept at design over the entry's readers
   (`save-plan`'s check, the report's fill line, `spare_time`'s `agreed`).
   *Kind*: a rule with interacting inputs (AGENTS.md § Working approach):
   the owner decides what the request holds. The smoke label then reads the
   rider's figure as designed.
2. **A stop's name changes between the proposal the rider accepted and the
   plan.** *What happens*: the day 1 fill was proposed and accepted («ok, add
   them») with «Pałac Maltzanów» and «Ruiny zamku w Miliczu»; the plan and
   report show «Pałac w Miliczu» and «Zamek w Miliczu».
   `merged-candidates-v1.json` holds `"name_from": "prefetch"` and
   `"osm_name": "Pałac Maltzanów"`: `merge-research` named both by their
   Wikipedia article, and `resolve-stops` and `settle-stop` call the stops
   so (D-80's detail, *A place is named by its article's title where the
   prefetch reached it by the place's own tag*, owner, 2026-12-05). That
   rule's case was a generic OpenStreetMap name made specific («Pałac» →
   «Pałac w Krzyżowej»); here a specific name («Pałac Maltzanów») became a
   generic one, and the ruins (OSM `name` «Ruiny zamku w Miliczu», its
   `alt_name` «Ruiny zamku książąt oleśnickich; Zamek w Miliczu») became
   «Zamek», which the run's own research describes as ruins. The rider's line
   «palace in Milicz» still matches, and the smoke label `milicz-on-day-1`
   passed; a rider comparing the plan with what they accepted meets two names
   they were not shown. *Options, to weigh at design*: (a) the article's
   title only where it holds more than OpenStreetMap's name (the generic case
   the rule was made for); (b) OpenStreetMap's name kept wherever it is not
   generic, the article's title beside it; (c) the name the rider was shown
   kept from the first proposal that showed it. *Kind*: a rule meeting a case
   it did not foresee (design.md item 10): what the rider sees.
3. **The first `save-request` refused for a track path the run itself
   holds.** *What happens*: the planner's draft named the run's own copy,
   `input/multi-day-short.gpx` (`manifest.json`'s `inputs.track`); it
   resolves against the caller's directory, not the run's, so
   `request_track_not_found`. The planner fixed it to
   `example/multi-day-short.gpx` at once, and told the rider «The first try
   was rejected only because of the track's file path». The mechanism is the
   one task 3's design records (*`track.resolved` depends on the caller's
   directory*), weighed there for `query-request` alone. *Options*: (a) the
   refusal's message names the track the run holds, so the retry needs no
   reasoning; (b) `save-request` accepts a path that resolves inside the run;
   (c) the skill says the request names the rider's path, never the run's
   copy. *Kind*: a local fix (one sentence, a test, a replay).
4. **The planner sets the Bash tool's network allowlist, and its first try
   was refused.** *What happens*: it ran `prefetch-references` with
   `allowed_domains` `["*.wikipedia.org", "wikipedia.org",
   "*.wikidata.org", "wikidata.org", "*.wikimedia.org",
   "parafiagadkowice.pl", "*"]`; the harness refused `"*"`
   (`InputValidationError`), and the retry dropped it. The prefetch also
   fetches official websites, which the narrowed list did not name; of its 4
   failures one was the proxy's (`Tunnel connection failed: 502 Bad
   Gateway`), two Wikipedia's `cirrussearch-too-busy-error` (held:
   future/v2.md, *Review the prefetch's geosearch*) and one an entity with
   no Polish article. The skill says nothing about `allowed_domains`.
   *Options*: (a) the skill says not to set it (the harness's settings hold
   the network's rule); (b) the skill names the domains a network command
   needs. *Kind*: the skill's wording; checked by the next run.

### From the route-1-baseline smoke run (owner, 2026-12-26)

Found by the review of `20261226T205705Z-single-day` (route-1-baseline smoke run, set `smoke-route-1-baseline-20261226T205536Z.json` in `~/gpx-trial-12b-route1/results/`; 0.101.0, network live), a run with spare resources after the
closing run, live where `--network recorded` was planned; reviewed
2026-12-26, the review deleted once these rows were placed. Closed,
reliable, labels 8 of 8, $3.20 and 828 s against 12-17's recorded $2.30 and
483 s. Placed here by the owner as proposed.

1. **Discovery refused by Overpass as `duplicate_query`, given up after one
   attempt.** *What happens*: the run's first two `find-places-along-route`
   calls (seq 9, 16) failed in all six categories: each query got
   Overpass's error page (HTTP 200) in about 0.6 s, `runtime error: open64:
   0 Success /osm3s_osm_base
   Dispatcher_Client::request_read_and_idx::duplicate_query`, one attempt
   each, since a body that is not JSON is not retried (D-11). The planner
   reran the command; the third call, 20:58:08, answered every category in
   4–15 s. It lost about 60 s and two calls and told the rider «a
   server-side hiccup». The runner's live probes (`probes.py`, cache off)
   had sent the same discovery over the same track at 20:55:36–20:56:31;
   the refused queries came 40–65 s after them, from the same address, to
   `ovp.dresel.systems`. Slice 10's smoke run 1 (route-1-baseline,
   2026-12-11, the same server, 9 of 15 error pages about 550 ms each) may
   be the same case; its kept body held no message. Moved here from
   future/v2.md § *An Overpass error page retried like a 429*, which waited
   «once a run shows it». *Options*: (a) the attempt retries an error page
   whose message is `duplicate_query` or a rate limit once after a wait, as
   a 429 is (D-11's rule changes); (b) the smoke runner waits after its
   live probes before the session starts, or records that its probes'
   queries preceded the planner's; both are proposed. *Kind*: a rule change
   (D-11) and a development tool's fix; L0 on a transport answering the
   page then JSON.
2. **A `--field` path starting with a wrapper's name is refused.** *What
   happens*: two of the run's six `field_unknown` refusals began with a
   name around the data, not in it: `schema --field
   'data.schema.$defs.Limits'` (the response envelope's `data`) and
   `query-request --field record.request.preferences` (the document's
   name). Each error listed the level's keys and the next call resolved;
   two retries. Task 2's outcome in this run is *partial*: two failed
   `schema --field` tries (the other a def that does not exist,
   `$defs.Limits`; the model is `DailyLimits`) before
   `schema.$defs.TripRequest.properties.locked_decisions` resolved, three
   at the 12-23 run. *Options, to weigh at design*: (a) `--field` accepts a
   leading `data.`, the key every response shows; (b) the refusal names
   the path without the prefix where that path resolves («did you mean
   `request.preferences`»); (c) as now. *Kind*: what every `--field`
   command accepts (cli/parsing): one implementation, a sweep over the
   commands' examples.

### From the second closing run (owner, 2026-12-27)

Found by the review of `20261227T112718Z-multi-day-short` (smoke run on
cae26cb, 0.103.0, network live; set
`smoke-multi-day-short-20261227T112225Z.json` in
`~/gpx-trial-12b-close2/results/`; reviewed 2026-12-27, the review deleted
once these rows were placed). Placed here by the owner («build the label fix
and move findings to 12b»). Closed, reliable, 7 rider messages, 68,399 output
tokens, peak context 259,485, 846.1 s, $3.58 (the 2026-12-26 run: 100,378,
329k, 990.6 s, $4.96); every grader property passing but
`source_minutes_cite_a_finding` (skipped). *Coverage:* met: tasks 1, 4, 5, 6,
9, 10, 11, 12, 13, 15 (task 9: request v4's `day_terms.1.spare_time_taken`
keeps `minutes: 30` and the rider's words beside the two accepted lines,
`save-plan` ×3 unrefused; task 10: «Pałac Maltzanów» in the stop, the
checklist and the report, «Pałac w Miliczu» only as a source's title; task
11: the first `save-request` accepted; task 12: 0 of 97 Bash calls set
`allowed_domains`; task 13: the runner's wait, 7 Overpass queries, none
failed; task 15: the request and `stop-readings` outlines read once each, no
`schema` refusal). Partial: task 7 (row 1 only: day 1's agreement kept from
v2 to v5). Not exercised: tasks 2, 3. The labels the review judges:
`meal-picked-before-research` met (the rider chose Głogów from three offered
places at about 464 s, day 2's services research went out at about 506 s, the
restaurant left to the rider); `climb-rest-named-not-served` not exercised
(row 4).

1. **The label `milicz-item-tied` failed with the tie in place.** *What
   happens*: after accepting v1 the rider asked «Also put on my checklist:
   check that the palace in Milicz is open on Saturday.» The planner merged it
   into the existing item, «Check that the palace is open on Saturday: ask the
   school secretariat (71 3840718) whether it and its grounds can be
   visited.», tied to the stop «Pałac Maltzanów» (plan v3,
   `verification_tasks`). The judge (`planner_trial.checklist_stop`) counted
   only items whose text holds «Milicz»: none did, so «no such item» was
   false. The 2026-12-26 run passed it because its stop was named «Pałac w
   Miliczu» and the item copied that name; task 10 restored the name the
   rider was shown, and the label's key word went with it. The stop carries
   «Milicz» nowhere but in the rider's line it answers (`town` null;
   `candidate_id` `stop-day-1-make-a-stop-at-the-528a50`, the line «Day 1 make
   a stop at the palace in Milicz for 20min», which plan v3's own `request`
   holds). *Options weighed*: (a) the judge's word changed to «Maltzan» in
   the scenario: a planner wording it «the palace» still fails; (b) the judge
   also reads the item's stop (owner, 2026-12-27: (b)). Read as first put,
   (b) matched the stop's name alone, «Pałac Maltzanów», and would still have
   failed: the request line is the part that names the place as the rider
   did. *Kind*: a development tool's rule; the readers of a stop's name in
   task 10's grep left out the labels whose judges match a name's words
   (`tests/fixtures/smoke/*/scenario.json`).
   *Built* (2026-12-27, no package version: a script). `checklist_stop`
   counts an item of the day where the word is in its text, in the name of
   the stop it is tied to, or in the request line that stop answers (its
   `candidate_id` against `STOP_LINE_FIELDS` of the plan's own `request`);
   every counted item must be tied, as before. The judge's other user,
   `tests/fixtures/trials/plan-saved-checklist-by-shown-name` («Olkusz», in
   both the item's text and the stop's name), is unaffected. Tests: L0
   `tests/scripts/test_planner_trial.py::test_a_checklist_item_tied_to_the_stop_of_the_named_line_counts`,
   a strict expected failure at the review, now passing: the tied item
   counts, an untied item naming Milicz in its text fails the label, a tied
   item about another place is not counted. On the two closing runs, the
   judge returns true for `20261227T112718Z` (false before) and
   `20261226T201739Z` (true before). `uv run pytest tests/scripts/test_planner_trial.py
   tests/scripts/test_smoke_run.py`: 157 passed, 1 skipped; `ruff check`
   clean.
2. **`append-note --phase corrections` refused.** *What happens*: the
   planner named the phase after the procedure's topic file,
   `corrections.md`; the choices are singular (`correction`). One retry, same
   text, `--phase correction`. *Options*: (a) `append-note` accepts the
   plural as the same phase; (b) as now: one retry, the error lists the
   choices. *Kind*: a local fix, or none.
   *Decided* (owner, 2026-12-27): (a). *Built* (2026-12-27; 0.104.0, minor:
   a refusal removed). `cli/run._phase`, the `--phase` option's type, maps a
   spelling to its phase before the choices are checked: `corrections` is
   stored as `correction`, the one topic file of the procedure spelled apart
   from its phase (the others are not phase names). The help says so. Tests:
   L0 `tests/cli/test_cli_run.py`, `--phase corrections` saved with
   `phase: correction`. `uv run pytest` 3634 passed, 1 skipped; `ruff check .`
   clean. No replay: scenarios leave `append-note` out
   (`extract_scenario.LEFT_OUT`).
3. **One schema field read through a piped `grep`.** *What happens*: for
   `research-plan`'s `selected_by` the planner ran `schema --model
   research-plan --field schema 2>/dev/null | grep -o
   '"selected_by"[^}]*}'`, though the outline's line says it whole
   («topics.*.candidates.*.selected_by: one of planner, rider — Who put this
   candidate on the list…») and the skill says «never a filter script». No
   refusal and no cost beyond the call; the other two one-field questions
   went through the outline (task 15). *Options*: (a) the skill's sentence on
   `schema` says the outline answers a field's values too; (b) as now, read
   again at the next run. *Kind*: the skill's wording, or none.
   *Decided* (owner, 2026-12-27): (b), left as is.
4. **`climb-rest-named-not-served` not exercised.** *What happens*: the rider
   model never said its brief line «After each longer climb I like a short
   rest» (`normal` strength; 42 m and 48 m of climbing over the two days), so
   the report has nothing to name and the label no input. The 2026-12-26 run
   met it. *Options*: (a) the brief marks the line `strong`, so the rider
   says it; (b) as now, the label judged where the rider says it. *Kind*: the
   scenario's (a fixture edit, testing § 8); not a fault of the planner.
   *Decided* (owner, 2026-12-27): (b), left as is.
