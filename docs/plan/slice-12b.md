# Slice 12b — stabilization and improvements, the second round

**Status: not started; scope decided (owner, 2026-12-24); designed at
941965b (2026-12-24), the four items put at design answered (owner,
2026-12-24; § *Design*, *Put to the owner at design*).** Split from slice 12a (owner, 2026-12-24) to keep slices
small: 12a holds the consolidation, which changes no behaviour, and this
slice the rows that change what a command or the report does, with the
closing run. Its place in the sequence is PLAN.md § Slice order's: after
slice 12a, before slice 13.

**To pick up:** after 12a closes, re-read the code each design cites where 12a
moved it (§ *Design*, *What 12a moves under this design*) and add the rows
its register triage sends (task 7); then task 1.

## Why it is a slice

Slices 11a and 12 left fixes and small improvements that change a command, a
stored document or the report: one of them decided (the agent's decisions as
a list), the others found in 11a's closing smoke run and its review. A
consolidation changes no behaviour (PLAN.md § Planning the next slice), so
they are built here, after 12a, under one replay whose differences are
named, as 11a did. The slice ends in a run, so the package slice 13 records
has been seen by a rider and a model after its last change.

## Tasks (proposed 2026-12-24)

In the order that makes each next one safe: the local fixes first, then the
new command and the stored shape the closing run's planner will use, the
design last among the code, and the run after every change. Each row's text
is in § *The items as found*, by its name; each task's design lists its
cases at the level that shows them (design.md item 15) and is built under
one replay whose differences are named, as 11a did.

| # | Task | Kind (AGENTS.md § Working approach) | Shown by |
|---|---|---|---|
| 1 | `validate-plan --field checks_passed` refused | a local fix | L0: the key the short view shows is accepted by `--field` |
| 2 | `schema --help` gives no example path | a local fix | L0: the help names a `$defs` path that resolves |
| 3 | `query-request`: a request's stop lines and locks with their ids | a new command (docs/development/adding-a-tool.md) | L0 on a fixture's request record; the skill points to it |
| 4 | The agent's decisions as a list, an item a decision, each capped | a stored document's shape and what the rider sees (decided, owner, 2026-12-23) | the row's *Done when*: L0, the example refused as one item and accepted as its 8, a string refused and the recorded prose inputs rewritten as lists (owner, 2026-12-24); L1, a dry-run case carrying a list through `save-report` to the MD, the rider page and the graders |
| 5 | The requests' contact, set by the user | a fixed value out of the code; README and D-11 or D-80 with it | L0: with the variable unset, no request's User-Agent carries a contact; set, it carries the variable's value |
| 6 | A worker result checked against another day's plan | a rule: a brief replaced only by one listing its candidates again, one implementation for its three readers (owner, 2026-12-24) | L0 on the 12-23 case (a result with no brief, the newest plan another day's) and on the shared function |
| 7 | What 12a's register triage sends here | by each row | by each row |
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

### Task 3 — `query-request`

*What it returns.* The data `save-request` returns, for the run's newest
request record or `--version N`, read alone, never re-checked: the same
`_saved_data` (`cli/run.py`), so the two cannot drift, and the same short
view (`SHAPES["save-request"]` shared): `path`, `version`, `track`,
`stop_lines`, `open_questions`, `locked_decisions`, `note`, with
`--field request.day_terms` and the rest by `--field`.
`locks_checked_against` is the version it was derived from, read from the
manifest row.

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

*Done when* (L0): on a fixture run with two request versions, its
`stop_lines` and `locked_decisions` equal `save-request`'s response for each
version; `--version` takes the older; an unknown version is refused;
`--field request.day_terms` resolves. Replay: no difference (no recorded
call). The closing run's review counts request-record reads (§ *Scope*,
item 4).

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

### Task 5 — the requests' contact from an environment variable

*Fix* (decided, owner, 2026-12-23/24). `GPX_TO_TRIP_CONTACT`, beside
`GPX_TO_TRIP_RECORDINGS` and `GPX_TO_TRIP_PREFETCH`, read at each request:
set, the User-Agent is `gpx-to-trip/<version> (<contact>)`; unset or blank,
`gpx-to-trip/<version>`. `constants/network.CONTACT` removed; one function
both network modules call (`overpass.http_transport` and `http_status`,
lines 299 and 313; `prefetch.fetch`). Read per request, not at import, so a test sets it.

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

### Task 7 — the rows from 12a's triage

1. **`save-request --amend` compares validated values.** The amendment
   merged into the previous request as now, the merged request validated
   through `TripRequest`, and a field changed where its validated value
   differs from the previous one's (`request/versions.py:404-430`, the
   nested branch at 416 alike, a nested key by its validated value), so
   `"08:00"` equals `"08:00:00"` and `{"km": 28}` equals `{"km": 28.0,
   "minutes": null}`. *Done when* (L0): both recorded forms amend with no
   `amend_change_unaccounted`, a real change still needs its quote. Replay:
   no difference.
2. **The ride date's weekday.** `save-request`'s response and short view
   gain `start_date_text` (`utils/clock.date_text`, «Saturday 5 June 2027»),
   null without a date: a response field, its readers none but the agent.
   The plan stores no weekday (owner, 2026-12-24, item 3). *Done when*
   (L0): the response shows it; null without a date.
3. **The Overpass cache root on stderr.** `find-places-along-route` writes
   one `progress` line naming the cache root, or that the cache is off,
   before its first query (`cli/places._places_cache`). *Done when* (L0):
   the command's stderr names the root, with and without `--cache-dir`.
4. **`fit-stops` and a settle its draft folded.** The sweep adds a case:
   `move` indexes `index_of` as `settle` does (`day/stops.py:509-515`), so a
   draft folding a moved break crashes alike. Both by D-89: an adjustment
   whose break the draft's day does not hold is not carried, and the
   response names it (the D-89 wording `adjust-variant` uses). Never a
   traceback. *Done when* (L0): the reproduced draft (km 20, `multi-day`
   replay, `d1-rest-1.00h` settled) answers, naming the settle not carried;
   the same with a `move`. 12a's dry-run case changes from the crash to the
   answer (`--expect`).
5. **One bound for a draft stop at a day's end.** `stops/fit.price_stops`
   accepts `at_km` with `start_km ≤ at_km < end_km`, or `≤ end_km` on the
   last day, as `day/stops.stop_on_day` places it; otherwise
   `fit_stop_outside_the_day`. A refusal where there was an answer: a minor
   version (D-48). *Done when* (L0): a draft at a non-last day's end km is
   refused; at the last day's end km accepted. Replay: a difference only
   where a recorded draft sat at a day's end, each named.

### Task 8 — the closing run

`scripts/testing/smoke_run.py tests/fixtures/smoke/multi-day-short`,
network live, on the owner's go; about $3.50 at 11a's run
(`20261223T170138Z-multi-day-short`, $3.44). The scenario gains two rider
lines and one label each (item 4 below, agreed by the owner, 2026-12-24),
so the two closing checks have
their inputs. Reviewed with `review-run`, which answers *the planner read
package source* (what a command's response lacked) and reads the agent's
split of its decisions. *Done when*: § *Done when*.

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

## For other slices

| Row | To | State |
|---|---|---|
| What the closing run finds that only the recording can show | slice 13 | at the review |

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
here shows as a change (docs/plan/slice-12a.md § *Design*, 3.2).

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
