# Slice 11a — stabilization and improvements

**Status: closing (2026-12-23, 0.94.3): tasks 0, 2 to 17 and 19 built;
task 18's baselines rewritten and its closing run reviewed; topic H (tasks
20 to 29) designed from that review, triaged with the owner and built, a
fault in task 22 found after and fixed; 24's command and 27 moved to 12a,
the prose check to V2; the closing step chosen: trials and a smoke run, not
a driven run; task 30, `fit-stops` priced by placing the draft, decided and
built (0.94.0).** The fixes and small improvements that
earlier slices found and did not take. Its place in the sequence is
PLAN.md § Slice order's: after slice 11, before slice 12.

**To pick up**, in a fresh session: the closing step is done (§ *The
closing step (decided 2026-12-23)*): `multi-day-alt` extracted, the three
trial cases run, the smoke run reviewed, its two faults fixed (0.94.3), its
findings moved to 12a, and the run extracted as the scenario
`multi-day-short` with its benchmark record. Task 0's rule kept (owner,
2026-12-23). Left: the owner's approval of `multi-day-short`'s fixture
(it holds the rider's words), then the close: the status line, PLAN.md and
docs/plan/history.md, and the owner's commit. § *Tasks* holds the design
against 0.79.0; § *The items as found* each item's evidence; § *Triage*
each decision with its reasons; the item texts before the triage are at
b6bbca7.

## Why it is a slice

Each slice turns up fixes that are not its own: a check left to the planner
that code could make, a rough edge in a command. Fixing each inside whichever
slice meets it widens that slice. Collected here, they are triaged together
and built under one replay.

## Scope (triaged 2026-12-21)

Each line names its decision's batch in § *Triage* and, where it has one,
its item in § *The items as found*.

**A. Responses and queries** (batch 2)
- `--field` returns rows at every `*` level, one shape for one path or
  several; an item lacking a key leaves it out of its row and the response
  counts the items that lacked it (D-02e amended). A `--field` refusal is
  recorded in the event log with the exit the caller got (today the event
  says `ok`; § Scope F, the note under the tool candidates).
- One name for a list or a count across responses: a ranking's list is
  `places` in `rank-candidates` and `query-ranking`, as stored; counts under
  one `counts` object; `query-places`, `resolve-stops` and `adjust-variant`
  also give a place's `ref`.
- Repeatable `--name` on `query-places`, `query-ranking` and
  `query-research`, and `--day` on `rank-candidates` and `query-ranking`.
- `query-ranking` returns the pass-by list.
- `query-stages` reads the newest stage proposal by day or variant;
  `propose-stages` returns a short view of each variant; `rank-candidates`'
  response looked at in the same design.

**B. The correction loop** (batch 3)
- *What is current* (dropped at design, owner, 2026-12-22: § *Tasks*,
  task 1): one rule, a document current while what it read is
  unchanged, in place of the four staleness checks; `resolve-stops` reads
  the request's stop fields only, a selection its variant's boundaries
  only; a day's ranking checked against its span, and a selection naming
  its request version, by the same rule.
- D-96 extended to the agent's drafts, within the owner's bound (repair
  only what the run determines; never choose, change or add a value): a
  reading of a replaced line dropped, a reading of an unchanged line
  carried, a lock's reading that repeats a stop line dropped, an
  amendment's field given inside `request` moved, a worker result's null
  or empty extra fields dropped; each an issue.

**C. What the rider is asked** (batch 4; placed here on the owner's word)
- The set-aside kinds asked about with more context: what they are to a
  rider, why they are left out, «none» offered as safe.
- The meal offered as a choice: its food places listed, the rider picks,
  research goes to the pick; the ranking's unasked meal trigger goes (D-88
  amended).
- The day view's stop rows say what each place is, from its tags.

**D. Schedule rules** (batches 1 and 5)
- A before-ride activity moves the start; an after-ride one is an item of
  the day's list with no riding time and no detour; a place the rider wants
  ridden to is a stop and extends the ride (D-86, D-39, D-107 amended).
- An after-ride item belongs to the day whose night's area it is near
  (replaced at design, owner, 2026-12-22: the day the planner reads from
  the rider's words or the conversation; § *Tasks*, task 7).
- A stop the model placed is told when a re-plan moves it, not asked about
  (D-89 simplified: `planned_place_reapplicable` and
  `planned_place_out_of_reach` go).

**E. The run's boundary checks** (batch 6)
- A note is a call of its own, after the status of the call it records is
  read (SKILL.md).
- An empty discovery category is checked against the server's `/status` by
  the tool and reported unknown where the server is busy (D-20 amended).

**F. Small tool fixes** (batch 7)
- `export-days` names the existing files where the track and boundaries
  are unchanged.
- The prefetch deduplicates by URL and ends no first line at a known
  abbreviation.
- `transcript_stats.py --turn <n>`, and a failed call shown whole.
- `inspect-route` lists a day's climbs by a defined rule (a `D-` entry),
  with an order and a selection.
- *Tool candidates from the triage's scratch scripts* (2026-12-21; each
  written once over the four multi-day runs, checked against
  `scripts/measure/run_stats.py`, `scripts/measure/transcript_stats.py`
  and `scripts/testing/grade_run.py`). Usefulness: *high* where a decision
  or a *Done when* check of this slice reads it, *medium* where a review
  would use it again, *low* where a test of the fix replaces it.

  | Candidate | What it showed | Covered today | Home | Usefulness |
  | --- | --- | --- | --- | --- |
  | The calls after each request save, per answer | 3 of 4 versions with no stop-line change still ran `resolve-stops`; 16 of 17 selections repeated `3d` (batch 3) | no: `run_stats.py` counts calls per command, `transcript_stats.py --calls` lists them in order, neither by request version | a `grade_run.py` property: `resolve-stops` and `select-variant` only where their inputs changed | high: § *Done when*'s first closing-run check is this |
  | Bursts of one command differing in one argument | `rank-candidates --day` in every run, `--name` loops, `query-places` retries (batch 2's follow-ups) | no: per-command totals only | `run_stats.py`, a *Repeated calls* section from `events.jsonl` | high: found the repeatable flags; re-run after A to show them gone |
  | The `--field` paths refused, with what the level held | `top`/`entries`/`places`, counts named as lists, `id`/`type` against `osm_id` (batch 2) | partly: `transcript_stats.py`'s *Failed calls* lists each, cut to 160 characters, not grouped by path | *Failed calls* grouped by code and path, with the «Available at that level» list; or `run_stats.py` once the event log records the refusal (below) | medium-high: run-review counted them by hand twice (12-15, 12-21); § *Done when* reads them |
  | The request fields each version changed | 10 of 15 versions changed `mandatory_stops`; v2, v4, v5, v14 none (batch 3) | no: `run_stats.py` counts the versions | `run_stats.py --requests`, or a column of the calls-per-answer property above | medium: the correction loop's review; folds into the first row |
  | The prefetch's duplicate URLs and cut first lines | one URL twice and 8 cut lines on 12-21; Rożnów three times on 12-15 (batch 7) | partly: `run_stats.py` counts fetches made, carried, failed, refused | none beyond the fix's unit tests | low: the fix's tests replace it |
  | The decisions' references and dated changes | D-86, D-88, D-107 as 11a's first candidates; D-42, D-78, D-81, D-40, D-85 for V2 (batch 8) | no | `scripts/repo/`, a decision map like `state_summary.py --modules`: references out and in, dates, size | medium: the practice batch 8 starts; its counting is crude today (amendments are not marked alike, so dates stood in) |

  Found while checking the third row: **a `--field` refusal is not in the
  event log.** On 12-21 all 56 calls with `--field` are recorded `ok`,
  exit 0, including the ones the caller received as `field_unknown`, exit 1
  (`ranked.*.rank`, `topics.0.top.*.rank`): the event is written before the
  projection (`cli/app.py`, the `FieldPathError` branch). The run then says
  the opposite of what the caller saw. With topic A's `--field` change:
  the event records the refusal and the exit the caller got.

**G. Scope** (batch 8)
- SKILL.md under its own budget of 1200 lines, by small cuts.
- `.claude/skills/review-run/SKILL.md` § 7 names a figure from a script
  that reached the rider or the plan as an issue; SKILL.md's *Done when*
  line on helper scripts reworded; engineering.md § *Which ad-hoc scripts
  matter* deleted.

## Tasks (designed 2026-12-22)

Designed against 0.79.0 and `20261221T143734Z-multi-day-alt`, read-only;
in the build order of § *To pick up*. Sizes: S a day's work or less, M a
few, L more. A rule change carries its table of the decisions it touches
(batch 8): each decision's cases today and after; its sweep runs before it
is built (AGENTS.md § Working approach). A local fix carries a sentence and
an outcome. What a build still settles is decided by the recommendation
recorded and reported as built.

### Found at design

- **Six currency checks, not four.** Beside the four of batch 3's table,
  `save-plan` refuses candidates resolved against another request than the
  plan's (`plan_inputs_disagree`, `request/review.py`), and
  `validate-plan` warns on each plan input a later revision supersedes
  (`plan_inputs_are_current`, `run_inputs.superseded_inputs`, D-56). All
  six compare paths. D-44's equal-revision rule compares paths too: a
  revision is skipped only where its content *and* its `derived_from`
  paths equal the current one's, so a re-run over a new request version
  always writes, whatever it read.
- **`resolve-stops` reads more of the request than its stop lines.**
  `mandatory_stops` and `locked_decisions`; `days` (pins, `pins.py`);
  `rider.avg_speed_kmh` (the window, `resolve_match.stop_window_km`);
  `preferences.interest_categories` (the order) and
  `preferences.declined_places` (D-67's refusal). On 12-21: v2 (the date),
  v5 (the limits) and v14 (the buffer) change none of them; v4 changes a
  lock, which it reads. So 3 of the 4 needless re-runs go, not 4.
- **A ranking already records its span**: its row's `parameters` hold
  `from_km` and `to_km` (`cli/research.py`); the third reader needs no new
  field.
- **D-02e writes the event before the projection by rule** («applied after
  the call is recorded, so a run's event log holds the call and not one
  reader's view of it»). Recording the refusal amends D-02e: the event
  keeps the call's data and takes the status and exit the caller got.
- **D-103's field table exists** (`correction_reach._TABLE`): the request
  compared field by field. The declared reads below use the same
  comparison, not a second one.

### Before the tasks

**0. A rule for amending the specification, on trial** (S; owner,
2026-12-22: «maybe task with rule for improving specs should come first
and be applied while slice development is in progress to see if it makes
sense?»). Batch 8 placed the logic review's practice in this slice; this
task makes it a written rule before any entry is amended, so each later
task applies the same rule and the close has figures to judge it by.

1. *The rule*, a new item in `.claude/skills/dev/design.md` § Design,
   marked on trial until 11a closes: a rule change lists the decisions it
   touches with their cases; each amended entry is rewritten as one rule,
   not given another dated paragraph; a case the new rule covers is
   deleted and its evidence moved to the entry's *Why*; a new exception
   carries the sentence saying why no common rule covers it. In the dev
   skill because every building session reads it and a planning run
   never does.
2. *The baseline*, before task 2: for each entry this slice amends or
   adds (D-02e; D-72, D-96; D-39, D-86, D-107; D-89; D-88; D-20; the
   climbs entry), its lines, its references to other decisions and from
   them, and its dated changes. A script in `scripts/repo/` counting them
   by grep over docs/specification/ (§ *Scope* F's decision-map
   candidate, cut to these counts); the figures in this file.
3. *Applied by each task*: tasks 2, 3, 7, 8, 10, 13 and 15 carry their
   table and their entries' counts before and after in their as-built
   record.
4. *At the close*: the counts again over the same entries; the owner
   judges whether the rule stays, changes, or goes to V2's full review
   as it stands (§ *For other slices*).

*Done when:* the rule is in design.md; the script prints the baseline for
the ten entries and the figures are recorded here.

*Built (2026-12-22, 0.79.0).* The rule is design.md § Design, item 14,
marked on trial. The script is `scripts/repo/decision_counts.py` (test
`tests/scripts/test_decision_counts.py`): an entry is a `### <id> — `
heading up to the next heading of level 2 or 3; *out* counts the distinct
ids it cites, *in* the entries citing it; *dates* counts every distinct
date, a measurement's too, and *owner* only the `(owner, <date>)` marks,
the specification's one form of a dated decision (66 in the topic
files, 1 in index.md). *Decided while building:* the two date columns, since a
measurement's date is no amendment. The climbs entry has no id until task
15 writes it, so its baseline is none.

*The baseline* (`decision_counts.py D-02e D-72 D-96 D-39 D-86 D-107 D-89
D-88 D-20`, 2026-12-22, 0.79.0):

| Entry | File | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|---|
| D-02e | tools.md | 43 | 2 | 1 | 1 | 0 |
| D-72 | request.md | 33 | 4 | 6 | 1 | 1 |
| D-96 | research.md | 49 | 3 | 1 | 3 | 2 |
| D-39 | stops.md | 61 | 3 | 5 | 1 | 0 |
| D-86 | stops.md | 60 | 6 | 9 | 2 | 2 |
| D-107 | stops.md | 56 | 7 | 3 | 3 | 2 |
| D-89 | stops.md | 59 | 3 | 2 | 2 | 2 |
| D-88 | stops.md | 79 | 8 | 5 | 3 | 1 |
| D-20 | places.md | 70 | 5 | 4 | 1 | 1 |
| the climbs entry | — | new | | | | |
| total, 9 entries | | 510 | 41 | 36 | 17 | 11 |

*At the close* (`decision_counts.py`, the same entries and D-110, the
climbs entry, 2026-12-23, 0.94.2):

| Entry | File | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|---|
| D-02e | tools.md | 71 | 2 | 2 | 2 | 1 |
| D-72 | request.md | 37 | 5 | 7 | 1 | 1 |
| D-96 | research.md | 88 | 5 | 3 | 4 | 1 |
| D-39 | stops.md | 66 | 5 | 6 | 2 | 0 |
| D-86 | stops.md | 73 | 7 | 11 | 4 | 2 |
| D-107 | stops.md | 39 | 3 | 4 | 5 | 1 |
| D-89 | stops.md | 62 | 3 | 2 | 4 | 0 |
| D-88 | stops.md | 106 | 9 | 4 | 3 | 2 |
| D-20 | places.md | 84 | 6 | 4 | 3 | 1 |
| D-110 | route.md | 38 | 2 | 0 | 1 | 1 |
| total, the 9 entries | | 626 (+116) | 45 | 43 | 28 | 9 (−2) |

The nine grew by 116 lines and 11 dates, while their owner marks fell from
11 to 9: cases were folded into one rule and their dated paragraphs
moved to *Why*, but the rules took on what the slice built (D-02e's
`--field` rows, D-96's repair, D-88's fill). D-107 is the one that
shrank, 56 → 39, its cases one rule. *Answered (owner, 2026-12-23): the
rule stays.* design.md item 14's «on trial» mark is replaced by «kept».

### Topic B, the correction loop

**1. What is current: dropped (owner, 2026-12-22).** Recalculating every
step after each correction stays; the six checks, D-44 and D-56 stay as
built. The friction batch 3 recorded is answered by task 2 (the readings
carried by line id) and task 6 (`propose-stages`' response); slice 12a is
to review whether the rule is worth it then (§ *For other slices*).
*Measured on 12-21* (events, 0.78.0): 16 request versions from 22 rider
turns, one refused save (`amend_invalid`): the rider's corrections, not
invalid formats. The loop's cost: `save-request` 17 calls, 0.1 s, 89 KB of
responses; `resolve-stops` 17, 3.0 s, 163 KB; `propose-stages` 22, 5.8 s,
669 KB; `select-variant` 17, 0.2 s, 42 KB; the run 107 s of tool time and
3,938 KB of responses. The three needless `resolve-stops` cost about 0.5 s
and 30 KB, the sixteen repeated selections 0.2 s and 42 KB.
`stop_candidates_stale` fired once (seq 22); the other 15 `propose-stages`
warnings were `only_service_removed`. The owner: «it creates place where
what is "current" has to be named and tracked later. Recalculating
everything was taking that away. Each update to tool will require double
check if that one place is still correct.» The design as it stood, kept
for that review:

*The rule as designed:* a
document is current while every input it read, read as its reader reads
it, is equal in the newest version of that input's series. One function,
`current(run, document)`, answers it for every kind, from the run's own
versions: an input's *read part* is its content less its own version and
timestamps (D-44's `_revision_body`), narrowed where a reader declares less:

| Reader | Input | What it reads |
| --- | --- | --- |
| `resolve-stops` | request | the six fields above |
| a selection | proposal | its variant's id and day boundaries (each day's `from_km`, `to_km`) |
| a ranking | selection | its day's span (`from_km`, `to_km`, in its row) |
| every other | its inputs | the whole content (default) |

A declaration is kept honest by a property test: every field outside it
changed at random, the reader's output is equal.

| Decision | Its cases today | After |
| --- | --- | --- |
| D-44 | a revision is skipped where content and `derived_from` paths equal the current one's; the same content over moved inputs is written | skipped where its content equals the current one's and the current one is current: a re-run over a request that changes nothing it reads answers with the current version (`revision_unchanged`) |
| D-56 | `plan_inputs_disagree` (refusal) where the candidates' request differs from the plan's; `plan_inputs_are_current` (warning) on any input superseded by path | both read `current`: a refusal where the candidates are not current against the plan's request, a warning per input not current |
| D-59 / `select-variant`, `fit-stops` | `stages_stale` where the proposal's request is not the newest | a warning where the selection is not current against the newest proposal |
| `resolve-stops`, `propose-stages` | `request_superseded`, `stop_candidates_stale` by path | one warning where the candidates are not current against the newest request |
| D-106 / rankings | nothing checks a ranking's span | a ranking not current against the selection's day span is a warning (topic E's gap) |
| D-45 | `derived_from` paths | unchanged (Q-1) |

The four warning codes become one, `input_not_current`, naming the
document, the input it read, the newest and the fields that differ;
`plan_inputs_disagree` stays a refusal and `plan_inputs_are_current` a
check, both reading the same function. *Decided, overrulable:* one code,
since the event log counts it across runs and four names for one fact is
batch 2's fault.

*Before building:* the sweep over the four multi-day runs' request
versions and selections: per version, the documents current and not, by
the old checks and the new rule; expected differences: 12-21's v2, v5 and
v14 keep the stop candidates current, and each selection of `3d` whose
boundaries stand is kept. A difference outside these reopens the rule.

*Model changes:* none stored (Q-1). `run_inputs.superseded_inputs` gives
way to `current`; the four check sites call it.

*Done when:* the replays differ only in the codes above and in the
versions not written; a test per reader on a request that changes only a
field it does not read; `save-request`'s response names the documents
still current (Q-2).

**2. D-96 extended to the agent's drafts** (M; rule change; D-96, D-72
amended). *The rule:* a draft's tool repairs only what the run determines
(drops what refers to something the run no longer holds or holds twice,
takes a value the run already stores for the same thing, moves a field to
its one valid place), never chooses, changes or adds a value; a value the
agent gives wins over one carried; each repair is an info issue, and the
draft file stays as written.

| Decision | Its cases today | After |
| --- | --- | --- |
| D-96 | a worker's result repaired by `save-worker-result`; refused what the run does not determine | the same rule for every draft a tool saves; its cases in this slice below |
| `resolve-stops` | `stop_line_not_in_request`, `mandatory_stop_unread`, `stop_lock_read_twice`: each refused | a reading of a line gone: dropped; a line unchanged since the current candidates with no reading: carried from the run's newest stop candidates, which store each line's reading (a line's id is a hash of its text, so an equal id is an unchanged line); a lock's reading equal to a stop line: dropped (D-72's rule unchanged); a new or edited line with no reading: refused, unchanged |
| `save-request` (amendment) | `open_questions` given inside `request` refused | moved to its place |
| `save-worker-result` | null or empty fields the schema lacks refused (12-21) | dropped |

*Done when:* each of the five cases a test, the draft unchanged on disk;
the 12-21 readings file of seq 135 saved with its stale reading dropped
(a replay on a scratch copy); D-96 and D-72 rewritten by task 0's rule,
their counts before and after recorded.

*Built (2026-12-22, 0.80.0).* `resolve.read_lines` repairs the readings
draft from the run (`stop_reading_line_gone`, `stop_reading_lock_is_stop`,
`stop_reading_carried`, each info, naming the ids); the handler reads every
request version's line ids (`_held_line_ids`) and the newest stop
candidates before it. `_line_issues` keeps its three refusals as the
structural check a stored revision runs. `request/draft._amendment_fields_moved`
moves an amendment field written inside `request` (`amend_field_moved`), and
`save-request` now returns a draft's repairs beside its review.
`worker/intake._drop_empty_extras` drops a field outside the model holding
null or an empty value, located by the model's own `extra_forbidden` report
(`worker_empty_extra_dropped`, in the result's `repairs`). No stored shape
changed. Tests: the sweep below; `test_a_repaired_draft_names_each_line_it_repaired`;
two `resolve-stops` CLI tests (dropped and carried with the draft unchanged on
disk; an edited line left unread still refused); the amendment move and its
refusal where both places differ; the empty extras dropped and a valued one
refused.

*The sweep* (`test_a_readings_draft_is_repaired_where_the_run_determines_it`),
each line state by whether the draft reads it and whether the previous
candidates store its reading; every case as designed:

| Line | Draft reads it | Stored | Outcome |
|---|---|---|---|
| a stop line of this version | yes | either | the draft's reading |
| a stop line of this version | no | yes | carried, `stop_reading_carried` |
| a stop line of this version | no | no | refused, `mandatory_stop_unread` |
| a lock of this version | yes | yes | the draft's reading |
| a lock of this version | no | yes | carried |
| a lock of this version | no | no | not read (a lock need not be) |
| a lock identical to a stop line | yes | — | dropped, `stop_reading_lock_is_stop` |
| a line an earlier version held | yes | either | dropped, `stop_reading_line_gone` |
| a line an earlier version held | no | yes | nothing: not carried |
| an id the run never held | yes | — | refused, `stop_line_not_in_request` |

*Replays* (scratch copies cut back to the call by the manifest's
`written_at`, the draft rebuilt from the candidates the planner's fixed file
wrote):

| Call | Recorded | Now |
|---|---|---|
| 12-21 seq 135, two castle lines edited 15 → 20 min, the old ids kept | `stop_line_not_in_request` | refused, `mandatory_stop_unread` naming the two new ids, the old readings `stop_reading_line_gone` |
| 12-21 15:07, the halfway meal line replaced, the file kept whole | fixed by python, then saved | saved, the stale reading dropped; the 16 candidates equal the recorded v13's, readings and outcomes |
| the same, the file holding only the two changed lines | — | saved, 14 lines carried; equal to v13 |
| 12-15 seq 158, two locks read beside their stop lines | `stop_lock_read_twice` × 2 | saved, both dropped; candidates equal to seq 159's v10 |
| 12-12 seq 195, `open_questions` inside `request` | `amend_field_unknown` | saved in one call, `amend_field_moved` |
| 12-21 seq 246, sights plan 8 with four null or empty extras | `invalid_plan` | saved; the result equal to the hand repair's (seq 251) but for the save's time and `repairs`; the raw file unchanged |

`replay_versions.py` over the 14 scenarios: every one held under both
versions; no document differs beyond the report's minute-stamped line
(`--expect '*written by gpx-to-trip*'`).

*Differs from the design:* seq 135 was not a stale reading but two edited
lines read under their old ids, so it is still refused, now naming the
lines to read; the stale-reading case is 12-21's 15:07 correction, replayed
above. Carrying the old reading through `replaces` was rejected: it would
put «15 min» on «Zamek w Smoleniu, 20 min» (D-96 *Rejected*). *Decided
while building:* a lock unchanged since is carried like a stop line (the
procedure reads every lock naming a place, so leaving one out is never the
agent's choice); the drop of a gone line holds only for an id some request
version of the run held, an id never held is refused as before; a field
given both inside `request` and at the amendment's top level with another
value is refused, the choice being the agent's; on a refusal the repairs
made are listed beside it. Also touched: D-55a's structural-check bullet
(«a reading of the old line is refused»), and the skill's § 3.1 line.

*Counts* (`decision_counts.py`, before at 0.79.0, after at 0.80.0; D-55a
was not in task 0's baseline and was counted before its edit):

| Entry | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|
| D-96 | 49 → 88 | 3 → 5 | 1 → 3 | 3 → 4 | 2 → 1 |
| D-72 | 33 → 37 | 4 → 5 | 6 → 7 | 1 → 1 | 1 → 1 |
| D-55a | 47 → 47 | 3 → 4 | 0 → 0 | 1 → 1 | 1 → 1 |

D-96 grew by its two new drafts' cases and the evidence for them; its rule
stays one rule (the worker-only wording replaced, no dated paragraph
added), and its *Detail* became one block per draft. The *owner* column
counts only the standalone `(owner, <date>)` form: D-96's owner dates are
3 before (12-05, 12-07, 12-18) and 4 after (with 12-21), two of them now
inline in the rule's scope. D-72's *Detail* became three bullets, its one
change the lock's reading dropped from a draft.

### Topic A, responses and queries

**3. `--field` rows at every `*` level, and its refusal recorded** (M;
D-02e amended). Rows nest at every `*`:
`topics.*.topic` with `topics.*.places.*.name` gives
`{"topics": [{"topic": …, "places": [{"name": …}]}]}`, one shape for one
path or several. An item lacking a key leaves it out of its row; the count
of items lacking each path is an info issue, `field_absent`, so `data`
stays the projection (*decided, overrulable*). A path no item holds is
still `field_unknown`. The event records the status and exit the caller
got. *Done when:* 12-09's `topics` filter and 12-14's
`candidates.*.outcome.at_km` pass (tests); a refused projection's event
reads `error`, exit 1; D-02e rewritten by task 0's rule, its counts before
and after recorded.

*Built (2026-12-22, 0.81.0).* `cli/parsing.project` returns the projection
and, per path, the count of items that lacked it: rows at every `*`
(`_rows`, recursive), a path with no `*` keyed by itself, a path ending in
`*` the list whole; inside a `*` a path an item lacks is left out of its
row and counted, and a path no item holds raises `field_unknown`, its
message the first item's and «No item holds it: n lacked it». `cli/app`
builds the caller's response first (`_viewed`, which replaced
`_projected`; the counts as one `field_absent` info) and `_record_call`
takes the call and that view: the event's status, exit and issue codes are
the caller's, its message and `response_bytes` the call's. A log that
cannot be written now builds its warning through `Result.from_issues`.
Tests: the 12-09 topics filter nested; the 12-14 absent `at_km` left out and
counted; a path no item holds; the wider path kept; the event of a
refused projection `error`, exit 1, with the call's message and size. The
help, the skill's paragraph and tools.md's § The response say the rows.

*On recorded data* (a scratch copy of 12-21, 0.81.0): `query-ranking --day
2` with `topics.*.worker`, `topics.*.entries.*.name` and
`topics.*.entries.*.rank` gives each topic with its places' rows; with
`topics.*.topic` it is `field_unknown` («No item holds it: 2 lacked it»,
the key is `worker` until task 4), logged `error`, exit 1;
`resolve-stops --field candidates.*.candidate_id --field
candidates.*.outcome.at_km` exits 0, the two day-end lines' rows without
`outcome.at_km`, `field_absent` counting 2, logged `ok`. The 12-14 run
itself cannot run `resolve-stops` at 0.81.0 (`research_unreadable`, an older
research shape), so its case ran on 12-21's. No scenario uses `--field`:
`replay_versions.py` was not needed for this task.

*Decided while building:* a path under another path named (`places` with
`places.*.name`) is in the wider one's value, so the wider is kept and the
narrower still checked, replacing the rule that kept such paths apart as
parallel lists (the one case left of the old shape); the event's issue codes
are the caller's, `field_absent` and `field_unknown` included, so
`run_stats.py` counts them from the log.

*Counts* (`decision_counts.py D-02e`, before at 0.79.0, after at 0.81.0):

| Entry | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|
| D-02e | 43 → 68 | 2 → 2 | 1 → 1 | 1 → 2 | 0 → 1 |

The rule changed in place (rows, absent, what the event records); the
replaced cases (rows at the first `*` only, every item resolving, the event
before the projection) are deleted from *Rule* and *Detail*, and their
evidence (12-09, 12-14, 12-21) is the new *Why* paragraph, 13 of the 25
added lines; *Detail* became three bullets.

**4. One name for a list, a count and a place** (S). A ranking's list is
`places` in `rank-candidates` and `query-ranking`; `ranked`, `matched` and
`listed` move under `counts`; `query-places`, `resolve-stops` and
`adjust-variant` give `ref` beside `osm_type` and `osm_id`, from
`PlaceRef.place_ref`. No stored document changes. *Done when:* the
replays differ only in these names; `places.*.ref` resolves on all three.

*Built (2026-12-22, 0.82.0).* `rank-candidates`' `top` and `query-ranking`'s
`entries` are `places` (`cli/research.py`, `ranking/selection.py`, the short
view's `keep` paths); the counts sit under `counts` in every response that
held them: `query-ranking` (`ranked`, `matched`, `listed`),
`rank-candidates` (`ranked`), `query-places` and `query-research`
(`matched`, `listed`), `query-break` (`in_reach`, `listed`). `ref` is given
by `query-places` and `query-break` per row, and by `resolve-stops`,
`save-stop-candidates` and `settle-stop` at every `osm_type`/`osm_id` pair
of their candidates (`models.base.with_refs`, in `Resolution.to_dict`, so
the stored candidates keep their fields). tools.md § The response states
the naming as a convention. Tests: the renamed keys in 5 test files; `ref`
on `query-places`, `query-break` and `resolve-stops` (an outcome and an
unresolved line's options), the stored candidates without it.

*Differs from the design:* the third response the item named,
`adjust-variant`, holds no place by `osm_type`/`osm_id`; the row in
`cli/adjust.py` the triage cited is `query-break`'s, which gives `ref` now.
`query-research` and `query-break` were not named and held the same counts,
so they moved too (the owner's «a response's counts under one `counts`
object»). *Found while building:* `scripts/testing/dry_run.py` read
`query-break`'s `in_reach`; with the key moved its *with a choice* figure
would have read 0 in silence. It reads `counts.in_reach` now.

*Replays:* `replay_versions.py` over the 14 scenarios, every one held under
both versions, no stored document differs (the report's minute-stamped
line expected). On a scratch copy of 12-21 at 0.82.0, `query-places`
`places.*.ref`, `query-ranking` and `rank-candidates`
`topics.*.places.*.ref`, `resolve-stops` `candidates.*.outcome.ref` each
resolve, and `counts` reads `{"matched": 40, "listed": 20}`,
`{"ranked": 93, "matched": 93, "listed": 20}`.

**5. Repeatable flags, and the pass-by list** (S). `--name` on
`query-places`, `query-ranking` and `query-research` (a place matching
any); `--day` on `rank-candidates` and `query-ranking` (each day writes its
own ranking, D-106's order unchanged); `query-ranking` returns `pass_by`.
*Done when:* one call ranks three days; tests.

*Built (2026-12-22, 0.83.0).* `--name` is repeatable on `query-places`,
`query-ranking` and `query-research`, a place matching any
(`utils.text.holds_any`, the one fold test the three share); each echoes
`filters.names`. `--day` is repeatable on `rank-candidates` and
`query-ranking` (`cli.support.asked_days`: each day once, in day order,
day 1 where none is given). `rank-candidates` checks every day against the
selection before it writes any, then ranks each through the one-day path:
each day's ranking is its own series with the row one call per day writes
(`parameters.day` the day, not the list). Both list each day under `days`,
one shape for one day or several; `rank-candidates` keeps `places_read` and
`note` at the top, `query-ranking` `filters` and `prefetch` (the prefetches
read once for every day). `query-ranking` gives each day's `pass_by` and
`pass_by_omitted`, as `rank-candidates` does (`_pass_by`). A day with no
ranking refuses `query-ranking` naming every such day and its
`--day` flags. The short view shrinks a read record in each of `days`, and
its kept paths are `days.*.topics.*.places.*`. The plan-trip skill ranks
every day in one call, and says the repeats; tools.md states both as the
convention. Tests: one call ranks three days given out of order, each its
own v1 and row, and an unchanged re-rank says so per day; `query-ranking`
over three days with `pass_by` on each, and two names over two days; a day
the selection lacks refuses before any write, a missing ranking names its
day; two or three names on `query-places`, `query-research` and the
survey's query; the short view over `days`.

*Decided while building:* `days` always, not only for several days: the
owner's «one shape for one path or several» (D-02e, task 3) applied to
days. `pass_by` is given whole, whatever `--topic` or `--name`: it is the
day's list, short (at most five), and the planner asked for it whole.
*Found while building:* `scripts/testing/dry_run.py` read the ranking's
path at `data.path`; it reads `data.days.0.path` now.

*Replays:* `replay_versions.py` over the 14 scenarios, every one held under
both versions; the only lines that differ are the report's minute stamp.
On a scratch copy of 12-21 at 0.83.0, `rank-candidates --day 3 --day 1
--day 2` ranked the three days in one call: days 1 and 2 `revision_unchanged`
(v7, v8), day 3 written as v7 over selection v17 (the recorded run never
re-ranked day 3 after it); on a second copy `rank-candidates --day 3`
alone finds that v7 current, so the call wrote what one call per day writes.
`query-ranking` over the three days with `--name zamek --name kościół`
matched 7, 9 and 23 sights, each day with its `pass_by`.

**6. `query-stages`, and `propose-stages`' short view** (M). *Decided,
overrulable:* the short view gives per variant its id, day count,
`meets_hard_limits` and per day the span, distance, ascent, finish time,
night's area and stop count, with the correction's reach; `query-stages
--variant <id> [--day <n>]` reads the newest proposal (`--version` for
another) and returns the full variant or day, `--field` over it.
`rank-candidates`' short view looked at with it, cut by the same test: what
the next step reads. *Done when:* the replays' `propose-stages` responses
fall (figure measured once, in the as-built record); a test per query.

*Built (2026-12-22, 0.84.0).* `propose-stages`' short view
(`cli/short.py`, `_variants`) keeps per variant `variant_id`, `area_based`,
`day_count`, `meets_hard_limits` and `readings`, and per day `day`,
`start_km`, `end_km`, `distance_km`, `ascent_m`, `finish_time`, `night`,
`spare_time_outcome`, `issue_codes` and `counts.stops`; the rest is named
in `omitted`. `reach` and the outline stay as they were. Each day row of
the data gains `night`, the area it ends in (`variants.day_rows`; null on
the last day). `query-stages --variant <id> [--day <n>] [--version <n>]`
(`cli/stages.py`) reads the newest proposal, or `stages-v<n>`, and gives the
variant as `propose-stages` computed it (`variant_summary` at the
proposal's pacing, against the request and the pass it names), or one day
with that day's readings and `spare_time` entry; it refuses an unknown
variant, day or version naming what the proposal holds, and a run with no
proposal. Its `stages_read` shrinks to its path in the short view. D-94's
view bullet names `query-stages`; the plan-trip skill reads a day from it
(step 4, and step 4.1's `ask` days); architecture.md lists it. Tests: the
short view's rows and `omitted`; `query-stages` equal to `propose-stages`'
variant, a day with its readings and spare time, an older version, the
three refusals and a run with none.

*Differs from the design:* the short view keeps `readings` (384 bytes on
12-21) and, per day, `spare_time_outcome` and `issue_codes`: step 4.1 asks
the rider from each `rider_stop` reading and each `ask` day, and the skill
reads a day's issues; cut, the planner would need a `query-stages` call to
learn whether there is anything to ask. `area_based` kept too: the skill
names the area-based variant by it.

*`rank-candidates`' view, looked at:* nothing cut. On 12-21 at 0.84.0 its
day 2 response is 8.9 KB, 7.1 KB of it the top 15 places of each topic; the
rest are counts, the thin stretches and the pass-by list. The events show
what the next step read: after 8 of its 21 calls the planner asked
`query-ranking` for the order with its first lines, and after 3 it wrote a
research plan straight from the response; the places are read, so they
stay.

*The figure:* on a scratch copy of 12-21, `propose-stages`' short view of
the three-day proposal (two variants) fell from 41,681 bytes to 6,454;
`query-stages --variant 3d` is 19.1 KB and `--day 2` 8.4 KB, each the same
figures the response held (`--field variants` of `propose-stages` equals
`query-stages`' variant for both variants). The run's 22 calls held
669 KB. *Replays:* `replay_versions.py` over the 14 scenarios, every one
held under both versions, only the report's minute stamp differs; the
scenarios read the whole data, so they do not show the view.

*Counts* (`decision_counts.py D-94`, before at 0.83.0, after at 0.84.0):

| Entry | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|
| D-94 | 49 → 53 | 3 → 4 | 3 → 3 | 0 → 0 | 0 → 0 |

The bullet on views was rewritten as one statement covering three views
(*none of the views writes* stated once); the added reference is D-02e.

### Topic D, schedule rules

**7. Off-ride items** (M; rule change; D-39, D-86, D-107 amended). *The
rule:* an off-ride item (before or after the ride) adds no detour and no
riding time: a before-ride item moves the day's start, an after-ride item
is a row after *Riding ends*; every other stop counts its detour as riding
(the owner's words, Q-6). An off-ride item's day is the planner's reading,
as its part is: from the rider's words or the conversation, carried on the
stop reading and stated back in the day view; the tool places it on that
day and infers no day from an area or a km (Q-5). The part is the
reading's too: a stop with no part read is a ride stop, placed by its km;
D-107's default (a stop in a night's area, no words, is that evening's)
goes with the inference.

| Decision | Its cases today | After |
| --- | --- | --- |
| D-39 | off-ride by «no riding on one side», 100 m tolerance; `off_ride_time_h` in `day_end_time`, outside the limits; a before-ride item pushes the start | unchanged for before-ride; an after-ride item's arrival is the riding end plus the items before it in line order (Q-4) |
| D-86 | every stop's detour counted as riding: Żabka 2.7 min, the Kraków old town 17.1 min (12-21), each arriving before *Riding ends* | an off-ride item carries no detour; a ride stop unchanged |
| D-107 | the part by the words; the day by the area, then the km (`day/stops.py`, `day_part_on`): Góra Zborów, `after_ride` at km 68.2 outside day 1's area, fell by its km to day 2 (from 68.0) and after day 2's ride | an off-ride item's day is its reading's; a ride stop's day by its km, unchanged; the rejection of «a day number on the stop reading» reversed, a pin's `day` the precedent (`DayEndReading`, refused past the trip's last day, `pins.py`) |
| D-89 | — | untouched |

*Model changes:* `StopReading` gains an optional `day` beside `day_part`,
the planner's reading; an off-ride reading without one is refused at
`resolve-stops` (not determined by the run, D-96's bound), as is a day past
the trip's last. *Before building:* the sweep over every recorded run's
off-ride stops: per stop, its day and arrival by the old rule and the new
(the day taken from the recorded dialogue); expected: the arrivals after
*Riding ends* on 12-21's three days and route-2's Żabka, and Góra Zborów
on day 1. *Done when:* the replays differ only there; the
report's timeline lists each after-ride item after *Riding ends*; D-39,
D-86 and D-107 rewritten by task 0's rule, their counts before and after
recorded.

*Built (2026-12-22, 0.85.0).* `StopReading` gains `day`, a positive integer
beside `day_part`, left out of a stored reading where there is none; the
model refuses it beside any part but `before_ride` or `after_ride`, and
`resolve-stops` refuses (`pins.off_ride_day_issues`, beside the pin's own
day check; resolve.py would have passed its 800-line budget) an off-ride
part with no day (`off_ride_stop_without_day`) or a day past the request's
`days` (`off_ride_stop_past_last_day`), both errors. `propose-stages` warns
under the same codes (`variants.off_ride_stops_unplaced`) of a stored
reading naming no day, on no day of any variant, and of each variant too
short for a reading's day. `day/stops.stop_on_day` places a rider's stop: an
off-ride part on its reading's day whatever its km, and on none where it
names none; any other by its km; `day_part_on` keeps only the place rule
(the area, then the km, D-109) for discovered places and the ranking, its
`stated` argument gone.
`correction_reach` reads a stop's day through `stop_on_day`. Placement
gives an off-ride decided stop no detour (`place_decided(off_ride=True)`,
its note "reached off the bike: no detour counted"), and an after-ride
item's mark is the riding legs plus the overnight legs (`place_day_stops`'
`overnight_h`, the riding time of the schedule's `detour_m`), so it arrives
at *Riding ends*. `OFF_RIDE_PARTS` (models/base.py, derived from `DayPart`)
replaces the `("before_ride", "after_ride")` literals in `marks.py`,
`legs.py` and the new code. Fixtures: the multi-day scenario's two
Szczawnica after-ride readings gain `day: 1`; route-2 and
route-2-finish-by-detours rebaselined (`--write-baseline`). The plan-trip
skill's stop readings say when to read `day`, and the evening meal's line
carries it; procedure/stops.md and the workflow diagram follow. Tests: the
reading's day and part on and off its day, a stored reading with no day on
none and warned of,
the area for a discovered place, the after-ride arrival with no detour in
line order, the two refusals and the model's, the variants too short for a
reading's day, correction reach by the reading's day.

*The sweep* (every recorded run's off-ride stops, old rule and new; the day
from the recorded dialogue):

| Run | Stop | Old | New |
|---|---|---|---|
| 12-21 | Góra Zborów, «add to day 1 post ride activity», km 68.2 | day 2 by its km, worked round with a position at 67.95 | day 1, after the ride |
| 12-21 | Olkusz, day 2 after the ride | 15:01, before *Riding ends* 15:05 | 15:05, no detour |
| 12-21 | Kraków meal and old town, day 3 after the ride | the old town's 17.1 min counted: riding ends 14:14, finish 14:34, day end 16:14 | riding ends 13:57, finish 14:17, day end 15:57; meal 13:57, old town 14:37 |
| 12-14 | Bąkowiec, day 2 before the ride | 0.8 min detour | none |
| 12-14 | Rabsztyn, no part read, in the night's area | the evening's by the area | a ride stop on day 2 by its km |
| 12-14 | Kraków walk | — | unchanged |
| 12-15 | Szczawnica, day 1 after the ride | — | unchanged day; +1 min (overnight legs) |
| single-day runs | Żabka 96.198, Kościół Pokoju 64.651 and others | 2.7, 3.8, 5.0 min detours, arriving before *Riding ends* | no detour, arriving at it |

Checked on a scratch copy of 12-21 with the readings re-drafted with their
days: `resolve-stops` ok, `propose-stages` as in the table, each after-ride
item at or after *Riding ends* (16:07, 15:05, 13:57).

*Differs from the design:*

- **The overnight legs.** The first build had after-ride items arrive 1 to
  4 minutes before *Riding ends*: the riding end counts the ride to the
  night, the placement clock did not. `overnight_h` adds it, so the arrival
  is the riding end; multi-day's Szczawnica moves +1 min.
- **A stored reading with no day** (any run before 0.85.0) is on no day,
  and `propose-stages` warns (`off_ride_stop_without_day`) until
  `resolve-stops` runs again with its day. Built first as placed by its km;
  dropped at the owner's review of D-107 (2026-12-22) as an exception.
- **Rabsztyn** follows from the design's «a stop with no part read is a ride
  stop», and is listed for the owner: a rider's stop in a night's area with
  no words now lands on the ride, not the evening.
- **A variant without the reading's day.** Found at self-review: with no
  day count stated, a day-3 reading on a two-day variant was placed on no
  day and vanished, where the km rule had always found one. Added a
  warning naming those variants; not in the design.
- **A place that is no rider's stop keeps the area, under D-109.** The
  ranking, the brief and discovered additions have no reading. First written
  into D-107 beside the stop rule; at the owner's review (2026-12-22, «D-107
  looks like amendments not a rewrite») moved to D-109's *Detail*, where
  places are the subject, and the code's citations of it moved with it
  (`ranking/cut.py`, `ranking/selection.py`, `models/ranking.py`,
  `types/research.py`, `cli/merge_research.py`, procedure/stops.md).
- **D-107's evening bullets moved to their entries.** The evening meal as a
  stop line to D-90's meal bullet, `day_end_after_dusk` to D-75 beside
  `finish_after_dusk`, the night's services with no trigger of their own to
  D-88's services funnel; «the rider is asked only where the choice matters»
  dropped from D-107, the procedure's to say (procedure/stops.md says it).
- **D-39's *Rule* corrected.** It still said the position alone decides a
  stop off the ride; it now reads the plan's part first (D-107), else the
  position, which the code had done since the part was read.

*Replays:* `replay_versions.py` over the 14 scenarios, every one held under
both versions; differences only in multi-day (the `day` added to its two
readings, its after-ride arrivals 16:02→16:03 and 16:42→16:43), and route-2
and route-2-finish-by-detours (Żabka at *Riding ends* 15:44 with a 0.0 min
detour, the day ending 16:19, was 16:22), and the report's minute stamp.
Run again after the review's changes: the same differences, and the
report's minute stamp in five route-1 scenarios. Full suite 3321 passed, 1
skipped.

*Counts* (`decision_counts.py`, before at 0.84.0, after at 0.85.0 with the
owner's review of D-107 applied):

| Entry | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|
| D-39 | 61 → 66 | 3 → 5 | 5 → 6 | 1 → 2 | 0 → 0 |
| D-86 | 60 → 68 | 6 → 7 | 9 → 11 | 2 → 4 | 2 → 2 |
| D-107 | 56 → 39 | 7 → 3 | 3 → 3 | 3 → 5 | 2 → 1 |
| D-109 | 72 → 75 | 6 → 7 | 5 → 6 | 3 → 3 | 0 → 0 |
| D-90 | 46 → 49 | 8 → 9 | 4 → 3 | 2 → 2 | 1 → 1 |
| D-75 | 51 → 52 | 3 → 3 | 3 → 2 | 2 → 2 | 3 → 3 |
| D-88 | 79 → 81 | 8 → 8 | 5 → 4 | 3 → 3 | 1 → 1 |
| total | 425 → 430 | 41 → 42 | 34 → 35 | 16 → 21 | 9 → 8 |

D-107 holds one rule: a rider's stop by the plan's reading, else by its
kilometre. Its place rule went to D-109 and its evening bullets to D-90,
D-75 and D-88, so the seven entries end five lines larger in all. D-39 and
D-86 grew by their new evidence in *Why* (Olkusz; Żabka and the Kraków old
town) and D-39's corrected rule. D-88 was over its 75-line budget before
(79) and is now 81.

**8. A stop the model placed is told, not asked** (S; D-89 simplified).
`planned_place_reapplicable` and `planned_place_out_of_reach` go
(`replan.py`, its only site); the place a re-plan moves is named in the
day's `planned_day_changed` (info). `planned_stop_minutes_changed` (a
rider's line) stays asked.

| Decision | Its cases today | After |
| --- | --- | --- |
| D-89 | a re-plan's change to a stop the plan held: `planned_place_reapplicable` (info, asked) inside a break's window, `planned_place_out_of_reach` (warning, asked) outside every window, `planned_stop_minutes_changed` (warning, asked) for a rider's line, `planned_day_changed` (info, told) for the rest | a rider's line's minutes asked; everything the model placed told in `planned_day_changed`, the moved place named |

*Done when:* the replays differ only in these codes; D-89 rewritten by
task 0's rule, its counts before and after recorded.

**19. A ride stop's clock starts after the start leg** (S; local fix;
D-86 amended; owner, 2026-12-23, option (a) of the row placed for slice 12).
A day that starts at a night's area counts the ride back to the route in its
riding (D-49: `detour_m` holds both overnight legs), and the placement clock
started at the first km of the legs, so every arrival on the ride came early
by that leg. On 12-21 day 2 (Rzędkowice, 1.08 km off, 20 km/h) each ride stop
read about 3 min early, Zamek Bąkowiec 09:41 for 09:44, the minutes
reappearing before *Riding ends*; on 12-14 day 2, 1.85 km, about 5.6 min.
*Done when:* a ride stop's arrival moves by exactly the start leg's riding
time, a before-ride visit does not move, an after-ride item still arrives when
the riding ends; the replays differ only in multi-day's days 2 and 3.

*Built (2026-12-23, 0.92.1).* `DayClock` takes `start_leg_h` and adds it in
`at`, the one place an hour on the ride becomes a time; `at_start` is
unchanged, since a before-ride visit is at the night's town, before the ride
back. `place_day_stops`' `overnight_h` (both legs, from `detour_m`) becomes
`start_leg_h` and `end_leg_h`, and the after-ride mark adds only the end leg,
the clock the start one. `place_stops` reads each from `overnight_legs_m` over
its own area, the function that wrote `detour_m`. D-86's arrival bullet names
the start leg, its *Why* the 12-21 evidence; the architecture row and the
placement comment follow. Patch version: figures move, no shape.

| Decision | Its cases today | After |
| --- | --- | --- |
| D-86 | an arrival on the ride from the first km of the legs; an after-ride item from the riding end with both legs | every arrival on the ride and after it from the riding start plus the start leg; one clock for the day |
| D-49 | the ride back starts the next day: counted in its riding, not in its arrivals | counted in both, unchanged as written |

*Counts* (`decision_counts.py D-86 D-49`, before at 0.92.0, after at 0.92.1):
D-86 68 → 73 lines, out 7 → 7, in 11 → 11, dates 4 → 4, owner 2 → 2; D-49
unchanged (29 lines). The case is folded into the bullet, not a dated
paragraph.

*Test:* `test_the_ride_back_from_last_nights_area_comes_before_every_arrival_on_the_ride`
(a 15-min start leg and a 6-min end leg: the before-ride visit at 09:00, the
ride stop 15 min later than with no legs, the after-ride item at 14:11).

*Replays:* `replay_versions.py` against b5f77f9: every scenario held under
both versions; only multi-day's stage documents differ, ride-stop arrivals on
days 2 and 3 a minute later where the 41–74 m start leg tips the rounding
(stages v4–v7 day 3, v10–v11 days 2 and 3), and one alternative's hours
sentence reading that arrival (10:05 → 10:06, still open). No plan or report
line differs but the minute stamp. Full suite 3368 passed, 1 skipped; ruff
clean.

### Topic C, what the rider is asked

*Built (2026-12-22, 0.86.0).* `replan.changes_from_plan` no longer raises
`planned_place_reapplicable` or `planned_place_out_of_reach`; a place the
plan held and the variant does not is a line of the day's
`planned_day_changed`: «<name> at km <km> is not held; break <id> holds
<name> now» where a break's window holds its old position, else «…, and no
break reaches it now». `_reapplicable` and `_out_of_reach` go (replan.py 272
→ 221 lines). `planned_stop_minutes_changed` stays, unchanged. D-89 is
rewritten by task 0's rule; procedure/corrections.md (code owns, agent
owns, *Done when*) and the plan-trip skill's §10 lines follow: a told place
comes back as the rider's line or a `settle`. Tests: the two place cases
rewritten as told lines with no other code; the rider's line in a place's
window tells no «not held». The multi-day baseline rewritten
(`--write-baseline`): its three days lose the two codes.

*Not built:* the triage item's «a line with no figure, its minutes the
model's (`effort`), is told» — the task keeps `planned_stop_minutes_changed`
for every rider's line, as its table says; the 2026-11-30 run's Rabat
(11 → 22 min, no figure) would still be asked.

*Replays:* `replay_versions.py` against 458ccb7 (task 7), every scenario
held under both versions; only multi-day differs, in its days' issue lists
(stages v9–v11: the two codes gone, their places among
`planned_day_changed`'s lines), and the report's minute stamp elsewhere.
Full suite 3321 passed, 1 skipped.

*Counts* (`decision_counts.py D-89`, before at 0.85.0, after at 0.86.0):

| Entry | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|
| D-89 | 59 → 62 | 3 → 3 | 2 → 2 | 2 → 4 | 2 → 0 |

The *Rule* states the one rule, said and never undone, with the asked code
and the told one; the re-plan's second paragraph in *Detail* became the
pairing alone. It grew by the told rule's evidence in *Why* (the 2026-11-30
run, the event logs) and the two codes in *Rejected*. The owner count falls
as the two dated «(owner, …)» marks in *Rule* and *Detail* were folded into
*Why*'s one.

**9. The set-aside question with context** (S; wording). Procedure §1
(request.md) and SKILL.md: what the kinds are to a rider (small roadside
things), why they are left out (they would flood the sights), «none» said
to be safe; the counts kept. *Done when:* the closing run's question is
answered on its first asking.

*Built (2026-12-22, 0.86.0, wording only, no version bump).* Procedure §1
(request.md): the first message after discovery says what it left out in
words a rider understands without the search's names — what the kinds are to
them (small roadside things; a kind not searched at all, such as water
taps), why they are left out (the route passes many; they would flood the
sights), the counts, and «none» as a safe answer — with the 12-21 evidence
in one sentence. SKILL.md (step 0's discovery bullet): the same from
`left_out`'s `description` and `count`, «one line» dropped, the 12-21 run's
first form quoted as not understood and its plain version (14:42:04) quoted
as answered at once. The response is unchanged: `left_out` already carries
each kind's description and count, and the message's own «Set aside unless
asked for: …» sentence stays the tool's summary. *To be shown by* the
closing run: the question answered on its first asking.

**10. The meal offered as a choice** (M; rule change; D-88 amended).
*The rule:* §4.1's second round lists the food places in the day's meal
window, ranked and priced, said to be unresearched; the rider's pick is a
`mandatory_stops` line in their words (Q-7), researched by the rider's
trigger; the ranking's `meal` trigger goes.

| Decision | Its cases today | After |
| --- | --- | --- |
| D-88 | the ranking's meal pick goes to services research unasked; the rider asked only on `meal_in_food_gap` or a meal length with no place | the meal's food places listed, the rider picks; `meal_in_food_gap` asked in the same exchange; no trigger of the ranking's |
| D-107 (evening meal) | a stop line, the rider's pick or left open | unchanged: the ride's meal now takes the same shape |
| D-85 (the merge) | a rider's stop near a rule meal mark absorbs it | unchanged: the rider's meal line absorbs the mark |
| D-90 (meal minutes) | the line's figure, else the rhythm's, else A-12's | unchanged |

*Done when:* a test that the ranking emits no `meal` trigger; the closing
run's meal place is the rider's pick before its services research; D-88
rewritten by task 0's rule, its counts before and after recorded.

*Built (2026-12-22, 0.87.0).* The ranking's `meal` trigger goes
(`ranking/cut.py`: `_meals`, `_meal_place` and `meal_window_km` removed;
`RankedPlace.trigger` is `rider`, `sole_backup` or `spread`; the prefetch
fetches `rider` and `sole_backup`). The list is a reading, not a ranking
field: `stops/backups.meal_reading` replaces `meal_food_gap` and gives one
reading per meal of the ride that no decision placed on a `food` place:
`meal_choice`, the food in A-18's window, or `meal_in_food_gap` as before
where the window holds none. `meal_choice` holds `stop`, `at_km`, `place`
(the stop's own, or null), `window_km`, `food` (each `name`, `at_km`,
`place`, `detour_min`) and `found`. `propose-stages`, `adjust-variant` and
`query-stages` carry it. D-88 is rewritten by task 0's rule (title, *Rule*,
*Why*, *Rejected*, the funnel and §4.1 bullets; index title). Procedure
§4.1 and §5 (research.md), SKILL.md's second round and step 5's trigger
lists, and D-85's and D-80's mentions follow. Minor version (a
stored ranking's trigger values; a reading added).

*Decided while building* (overrulable):

- *The list is a reading, not a ranking field.* §4.1's questions come from
  `readings`, `meal_in_food_gap` was one already, and the window is the
  stop's. Putting the list in the ranking would add a field to a stored
  document that only this question reads.
- *Who is asked.* Every meal of the ride except one a decision placed on
  food: the rule's meal (its own place listed, `place`), a rider's meal line
  still a position («meal close to Zamek Ogrodzieniec»), and a stop a meal
  folded into that is not food (the lake). A rider's named restaurant, or a
  `settle-stop`, is the pick and asks nothing. A meal before or after the
  ride gets no reading: D-107's town list stays its path, so
  `meal_in_food_gap` no longer fires on one either.
- *The window.* A-18's quarter hour either side of the stop's km, as
  `meal_food_gap` had. The ranking also used an area's span or a position's
  search window; neither appears on a recorded meal.
- *The order and the cap.* Named first, then nearest the meal's km, then
  offset. Detour does not order the list: in the 12-21 windows most places
  are 0–4 min off, a few 7–10. `MEAL_OPTIONS = 10` (constants/stops.py):
  the backups' three would have hidden Stodoła, 7th by distance.
- *`rider_stop: false` on both meal readings.* SKILL.md asks `rider_stop:
  true` entries in the first round; the meal belongs to the second.

*The sweep* (`20261221T143734Z-multi-day-alt`'s 21 proposals read back with
`variant_readings`, first variant; scratch scripts, read-only):

| Proposal | Day | Meal | Reading now | Today |
|---|---|---|---|---|
| v5–v7 | 1 | rule's, on Złota Perła; v7 the rider's «Złoty Potok» position | `meal_choice`, 10 of 10 | the ranking's pick researched unasked |
| v5–v8 | 2 | rule's, on Odido (a shop) | `meal_in_food_gap`, POZIOM 511 before, ALDAN after, 3 shops | the same |
| v5–v12 | 3 | rule's, on Texas Grill | `meal_choice`, 1 (9.9 min) | researched unasked |
| v9 | 2 | «30 min meal close to Zamek Ogrodzieniec», a position | `meal_choice`, 10 of 13, Stodoła 7th | the ranking's pick; the planner listed nine unprompted |
| v13–v15 | 3 | «meal around halfway of day 3», a position | `meal_choice`, 9 of 9, Restauracja Zamkowa 5th | the ranking's Taproom Tenczynek researched unasked |
| v14 | 3 | «40 min meal in Kraków after the ride» | none (after the ride, D-107) | none |
| v8, v10, v16– | each | a settled food place | none | none |

The two picks the 12-21 rider made, Stodoła and Restauracja Zamkowa, are both
on their lists.

*Fixtures* (a changed requirement, fixtures.md § 8). The recorded scenarios
took the ranking's meal place into their services plans. With the prefetch
no longer fetching that page, `save-research-plan`'s top-up fetches it
later, and the run numbers its pages differently. The recorded worker
results then cited a missing id (route 1's `prefetch-2-2`, the lake café),
or the wrong page by its old id. The citations are remapped by URL from a
HEAD replay to a working-tree replay: route 1's services result
`prefetch-2-2` → `prefetch-4-1` (and the research-faults copy of it);
multi-day's sights results `prefetch-2-27` → `prefetch-2-26` and
`prefetch-8-1` → `prefetch-3-24` (101–103, one uncertainty's prose
included). route-2's ids do not move. route-1-research-faults' step 4001
expects `carried` 26, not 27: the meal page is no longer prefetched.

*Replays:* `replay_versions.py` against 47cf894, every scenario held under
both versions, nothing failing. The differences: the rankings' `trigger`
`meal` → `spread` (61) and the ranks after it; the prefetch's counts and
page ids, and the same ids in briefs, worker results, merged candidates,
plans and one validation; the research plans' candidate ranks; the
reports' minute stamp. Full suite 3324 passed, 1 skipped; ruff clean.

*Counts* (`decision_counts.py D-88`, before at 0.86.0, after at 0.87.0):

| Entry | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|
| D-88 | 81 → 101 | 8 → 9 | 4 → 4 | 3 → 3 | 1 → 2 |

The *Rule* is one rule in 12 lines (the structure test's cap): research
goes to the rider's choices and to a stretch's one place, and the rider
picks the meal. The meal trigger's case went to *Why*, with its evidence
from the 12-09 and 12-21 runs, and to *Rejected*, so the entry grew by
them. The §4.1 bullet in *Detail* states who is asked. The added *out* is
D-107 (the evening meal); the added owner mark is the 12-21 triage's.

**11. A stop row says what the place is** (S; Q-9). The day view's
stop rows (`report/day_view.py`, used by `adjust-variant`, `save-plan` and
the report) give a kind from the place's tags, the words the backups'
lines already use for an unnamed place (`report/markdown.py`,
`_backup_name`, `_UNNAMED_KIND`, read from a backup's `what`). Found at
design: a `PlannedStop` holds no tags and no place (its fields: `name`,
`kind`, `candidate_id`, `break_id`, `town`, …). *Model change* (Q-9, (a)):
`PlannedStop` gains an optional `what`, the place's identifying tags as
`NearestCandidate.what` holds them, filled in `day/stops.py` before
`SCHEDULE_ONLY_STOP_FIELDS` strips the ref; the words from one function
shared with the backups, which reads a `yes` value as its key's word;
minor version. *Done when:* «Złota Perła»,
«Odido» and «Wieża starościńska» each carry a kind in the multi-day
scenario's view.

*Built (2026-12-22, 0.88.0).* `PlannedStop.what` (optional), filled in
`day/stops.py` before `SCHEDULE_ONLY_STOP_FIELDS` strips the ref, from
`survey.identifying_what`, the string the backups' `what` already held
(now one function for both). `StopRow.what` carries it
(`source-reported`); `report/day_view.place_kind` words it for the stop row
and for the backups (`_backup_name`; `_UNNAMED_KIND` moved and renamed
`_PLACE_KIND`), and reads a `yes` value as its key's word («historic
place»). D-88's backups bullet gains the clause. Tests: the words, the row
(a named place, an unnamed one, a position), the fill over
`rank-candidates`' services run. Minor version (a stored field).

*Decided while building* (overrulable):

- *The place is the placement's.* The design named `osm_type`/`osm_id`,
  but only a decided stop carries them; a rule stop that took a place
  (Delikatesy Centrum, a planner's meal) records it in
  `placement.place_ref`. The fill reads that first, then the decided
  stop's ref.
- *No kind where the name says it.* A rule stop on an unnamed place is
  named by its tag («Fast food (unnamed, OSM …)»), so the row adds nothing
  when the name holds the kind's words or the tag value's. A position
  (`position`) carries none, as designed.
- *The words module.* `report/day_view`, which the report's Markdown
  already imports, so the backups and the rows read one table.

*Done when, checked:* the multi-day scenario is the Velo Dunajec route, not
12-21's, so the three names were checked on a scratch copy of
`20261221T143734Z-multi-day-alt`, reopened and re-proposed from request v4
and stop candidates v3 (stages v5's inputs), then selected: «Wieża
starościńska (sołtysia) (historic place)», «Złota Perła (restaurant)»,
«Odido (supermarket)» (its tags say `shop=supermarket`, not the design's
«convenience shop»). Over the newest request: «Stodoła (restaurant)»,
«Restauracja Zamkowa (restaurant)». In the scenario: «Delikatesy Centrum
(supermarket)», «Biała Skała (peak)», «Relikty … (archaeological site)».

*Seen, not built:* `tourism=attraction` comes first among an attraction's
matched tags, so a castle or a pavilion reads «(attraction)» («Zamek
Dunajec», «Pawilon parkowy z wieżą widokową») where `historic=castle`
would say more. That is the category's filter order
(`constants.places.CATEGORIES`), which the backups share; reordering it is
a change to what identifies a place, not this task's.

*Replays:* `replay_versions.py` against 47cf894 (task 10 uncommitted,
its differences subtracted by path): every scenario held, nothing failing;
added `what` on the stops of stages (1342) and plans (272); the reports'
stop rows gain a kind (146 rows over the scenarios). Full suite 3327
passed, 1 skipped; ruff clean.

*Counts* (`decision_counts.py D-88`, before at 0.87.0, after at 0.88.0; not
in the task's table, counted as the entry it amends):

| Entry | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|
| D-88 | 101 → 106 | 9 → 9 | 4 → 4 | 3 → 3 | 2 → 2 |

### Topic E, the run's boundary checks

**12. A note is a call of its own** (S; SKILL.md line). After the status
of the call it records is read. *Done when:* no chained `append-note` in
the closing run.

*Built* (2026-12-22, 0.88.0, no version change: the skill's wording only).
Two lines under SKILL.md's *Note as you go*: a note is a call of its own,
made after the status of the call it records is read, with 12-21's «report
saved» after a refused save as the reason. Step 10 already makes the
export and the close two calls and the last note come before the close;
nothing there changed. No D- entry: the rule is the planner's, not the
tool's (the triage's first option; `append-note` reading the last event's
status was not taken). SKILL.md 1258 → 1260 lines (task 17 budgets it).

*Done when:* open until the closing run (task 18), checked there by
`transcript_stats.py --calls`: no `append-note` in a call with another
command.

**13. An empty category checked against `/status`** (S; D-20 amended,
minor version). After a second empty answer the tool reads `/status`; a
busy server makes the category unknown (R-05); one request on the empty
path; SKILL.md's bullet goes.

| Decision | Its cases today | After |
| --- | --- | --- |
| D-20 | an empty answer cached seven days; the planner checks a doubtful empty category by the skill's bullet | after a second empty answer the tool reads `/status`; busy: the category unknown, not cached; free: empty stands |
| `searched_categories_answered` (D-28, D-84) | reads the pass's own failed record | unchanged: a category made unknown is in that record |

*Done when:* tests over a recorded `/status` of each state; D-20 rewritten
by task 0's rule, its counts before and after recorded.

*Built* (2026-12-22, 0.89.0, minor: a category once `found: 0` can come back
`found: null`, and an `overpass_query` event gains a `status` attempt).
`overpass.fetch` reads `/status` once after a second empty answer
(`_check_status`, `http_status`, `read_status`, `status_url`): a 5xx, a
timeout or a lost connection raises `OverpassBusy` (an
`OverpassUnavailable`), so the query fails, the category is
`places_query_failed` and nothing is cached; an answered page lets the empty
answer stand. The request is logged among the query's attempts (D-21) as
`{"outcome": "status", "reading", "said"}`. A replay answers it from a
`status` recording keyed by the page's URL (`recorded.Replay.status`, D-100),
and `record_responses.py` writes one from a run's checks, authored from what
each said, the empty answers before a busy page authored as an empty
envelope. SKILL.md's bullet is gone (1260 → 1256 lines).

*Decided while building* (overrulable):
- *What reads busy.* Only a page that fails as a gateway fails. Read live
  2026-12-22: overpass-api.de at capacity answered `/status` HTTP 502
  «currently at capacity» within a second, and once not within 20 s;
  ovp.dresel.systems answered 200 with `Rate limit: 4`, `4 slots available
  now.`, and overpass.private.coffee 200 with `Rate limit: 0` and its running
  queries. A page's slots are the caller's own, held after each of its
  queries, so «no slot available» right after our own two asks says nothing
  of the load and is not read as busy.
- *A page that is not a status page, or a 4xx,* lets the empty answer stand,
  logged as `unread`. The item's option (b) had it carry a warning; the task's
  design does not, and the event says it: no new issue code.
- *Per query, not per category.* Each query confirmed empty is checked, so a
  busy server fails the chunk it emptied, not only an all-empty category.
- *`STATUS_TIMEOUT_S` = 10 s* (first 30 s, taken unmeasured from
  `bench_endpoints.py`; the owner asked where it came from): the readings
  above, and a timeout reads busy, so a slow page costs at most a category
  read unknown.
- *The caller's address is never kept:* `read_status` keeps the `Rate limit`
  and slots lines only; the two fixtures (`tests/fixtures/overpass/status-*.txt`)
  have `Connected as: 0`.
- *D-20 rewritten whole* on the owner's review («it looks like patchwork»):
  the first amendment added the check in four places. One rule now: the cache
  keeps only what `fetch` believed, and an empty answer is believed after two
  asks and an answered status page. `rewrite_coverage.py`: no quote, code
  span, number or id lost.

*Done when, checked:* tests over each state, the free ones on the two pages
read live: busy (502, 504, a timeout, a lost connection, and a recorded 502
through a replay), free (`Rate limit: 4` with slots, `Rate limit: 0`),
unread (404, an HTML page); none asked where the first answer had elements or
only the first was empty; a busy empty answer not cached; the CLI's food
category `found: null` and its event's `status` attempt.

*Replays:* `replay_versions.py` against bc6e8de: every scenario held,
nothing failing; four reports differ in the version stamp's minute only (no
recording holds an empty answer). Full suite (offline) 3341 passed, 1 skipped;
ruff clean. One slip: a first run with `-m "not repo"` included the two
`network` tests, which sent live queries.

*Counts* (`decision_counts.py D-20`, before at 0.88.0, after at 0.89.0):

| Entry | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|
| D-20 | 70 → 84 | 5 → 6 | 4 → 4 | 1 → 3 | 1 → 1 |

### Topic F, small tool fixes

**14. `export-days`, the prefetch, `transcript_stats.py`** (S each).
`export-days` answers with the existing files where a day's track and
boundaries are unchanged; the prefetch deduplicates by URL and ends no
first line at a known abbreviation (a list in `constants/`, from the 12-21
cuts: «św.», «pw.», «ul.», «ok.»); `transcript_stats.py --turn <n>`, and
a failed call shown whole. *Done when:* a test each; 12-21's prefetch
replayed fetches Diabelski Most once.

*Built* (2026-12-22, 0.90.0, minor: the exports record's days gain
`written`, and a prefetched first line is a different text).

- *`export-days`* (D-93): a day whose GPX would be the same text as its
  newest file is that file, named again with `written: false`; nothing is
  written for it. The call's number is past every earlier export's, its
  record's and its day files', so a call that wrote nothing keeps a number of
  its own. The GPX is built as text first (`gpx_io.gpx_text`). 12-21's
  `exports/`: each day's `-002` byte-identical to its `-001`.
- *The prefetch's URLs:* already fetched once a call. Diabelski Most in
  12-21's `prefetch-003.json` is one fetch (`prefetch-3-5`, one raw file, one
  start time) listed for the two OSM ways naming it; 12-15's Zamek w Rożnowie
  likewise, for three objects. The item read the per-candidate rows as
  fetches. Nothing built; *Done when*'s «fetches Diabelski Most once» held
  already.
- *A first line* (D-80): the summary's whole extract, or its first 300
  characters cut at a word with «…»; no sentence split out. Over the
  recorded runs (12-12 to 12-21) 58 of 225 distinct first lines had stopped
  at an abbreviation, an ordinal or an initial («Kościół św.», «przy ul.»,
  «z 2.»). First built with a list of Polish abbreviations in `constants/`,
  the design's; the owner: «this is just wrong», a word list for one
  language. Chosen (owner, 2026-12-22): no sentence split. Its cost: first
  lines median 105 → 215 characters, 63 of 225 ending in «…»; they show in
  the ranking, the brief and the stop rows.
- *`transcript_stats.py`*: `--turn N [--agent NAME]` prints an agent's turns
  N-1 and N, their text, each call whole and its result's first line; every
  failed call is shown whole below the *Failed calls* table (`Call.whole`).
  On 12-21's session, turn 232 shows the chained `save-report …;
  append-note` task 12 rests on.

*Seen, not built:* the prefetch's other clips: an extract at 600 characters
cut 11 of 328 summaries (611–1222 characters, median 644; what is lost is
background, as Macelowa Góra's rock colours); no page reached the 20,000
character text cap or the 1 MB body cap. The summary endpoint itself returns
an article's lead only, by design (D-80: the prefetch answers identity).

*Replays:* `replay_versions.py` against 85f59d6: nothing failing; 13
scenarios differ only by `written` on each exported day and an unchanged
day's path naming its first file; no first line differs (the scenarios'
pages are authored stand-ins). Full suite (offline) 3344 passed, 1 skipped;
ruff clean.

*Counts* (before at 0.89.0, after at 0.90.0):

| Entry | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|
| D-93 | 18 → 23 | 2 → 2 | 0 → 0 | 0 → 0 | 0 → 0 |
| D-80 | 53 → 57 | 7 → 7 | 10 → 10 | 2 → 2 | 0 → 0 |

**15. A route's climbs** (M; a new `D-` entry). A climb is a rise from a
low to the next high of the profile, filtered by the ascent noise
threshold (`--ascent-threshold-m`), whose gain is at least a floor; listed
with start and end km, gain, length, average grade and steepest bin, each
with its rank by gain. `inspect-route --climbs` with `--from-km`/`--to-km`
for a day, `--order route|gain|grade` and `--min-gain-m` / `--top N`
(*decided, overrulable:* an option of the command that holds the profile,
not a new command). *Before building:* the floor by a sweep over the
recorded routes: climbs a day gets at 20, 40, 60, 80 m.

| Decision | Its cases today | After |
| --- | --- | --- |
| the ascent noise threshold (`--ascent-threshold-m`) | filters the day's ascent | the same threshold filters a climb's rises: one noise rule for both |
| — (no climb defined) | climbs picked by hand from 1 km bins (12-14), held as an assumption (12-21) | the new entry: one definition, ranked by gain, the planner's selection stated |

*Done when:* the `D-` entry, written by task 0's rule, its counts
recorded; tests on a synthetic profile; the 12-21 route's day 2 listed.

*Built (2026-12-22, 0.91.0).* D-110 in route.md; `climbs` (the rule),
`types.route.Climb`, the figures in `constants.route`; `inspect-route
--climbs` with `--order score|route|gain|grade`, `--top`, `--from-km`/`--to-km`
and `--min-prominence-m`. Tests: `tests/unit/test_climbs.py` (12, synthetic
profiles), `tests/cli/test_cli_route.py` (single-day by score, the 12-21
route's day 2, a span ending before it starts).
The planner reads it: the skill's `stop_preferences` bullet sends words
tied to climbs to `inspect-route --climbs` per day, and procedure
stops.md says a stop tied to climbs takes them from the day's listing
(owner, 2026-12-22).

*The design changed at building* (owner, 2026-12-22), read against the
report's height profile of every recorded route, each detection variant a
lane under it, the owner comparing with a GPX viewer:

- a climb ends at a top of 20 m prominence (`scipy.signal.find_peaks`'
  measure, written in the package and checked identical), not a rise above
  a gain floor: the floor sweep gave way to the prominence sweep, 10 and
  20 m;
- no noise threshold and no smoothing: the 3 m threshold and a 200 m moving
  average moved starts earlier and found nothing the raw heights missed (the
  table's first row is dropped: the ascent keeps its threshold, the climbs
  have none);
- level road (the next 1 km gaining under 10 m) cuts a climb where 2 km or
  more of it lies inside, and trims its start; a climb rising to the span's
  end is a climb;
- the order is gain × the steepest 500 m's grade (`score`), not gain:
  average grade put short ramps first, gain × average grade a 1.4 km ramp
  over a 4 km climb with a steeper stretch; `(gain × grade) / length` is
  the average grade's order;
- a day's climbs are the route's cut at the span's ends, so a day and the
  route agree on a climb.

*The 12-21 route's day 2* (km 68–128 of `multi-day-alt.gpx`): 14 climbs;
the first three km 70.1–72.2 (84 m, 4.0%, 9.1% at its steepest), 101.3–102.5
(63 m, 5.6%, 9.5%) and 114.7–117.3 (68 m, 2.6%, 6.7%).

*Known:* a trimmed start lies up to 0.9 km into the level road before the
rise, the window's reach (`multi-day.gpx` km 30.1, the rise from about km 30.9);
a start at the last lowest point would end that; good enough for now,
tracked in future/v2.md § *From slice 11a's climbs* (owner, 2026-12-22). `multi-day-short.gpx` has no climb at 20 m.

*Counts* (`decision_counts.py D-110`; before: none, a new entry):

| Entry | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|
| D-110 | — → 38 | — → 2 | — → 0 | — → 1 | — → 1 |

**16. Run-review tools** (S; Q-8). Rows two and three of § *Scope* F's
candidates table (the first, a `grade_run.py` property on needless
re-runs, went with task 1): a *Repeated calls* section in `run_stats.py`, and the refusals grouped by
code and path, in `run_stats.py` from the event log, which records them
once task 3 is built (the triage's second option; no transcript needed).
After task 3. *Done
when:* each run over the 12-21 run shows the figures § *Scope* F quotes.

*Built (2026-12-22, 0.91.0; a script, no version).* `run_stats.py` prints,
after the prefetch and geosearch lines, and in `--json`:
- *Repeated calls*: **bursts**, adjacent calls of one command under 3 s
  apart (`BURST_GAP_S`) whose arguments other than `--field` differ from
  the call before in exactly one, grouped by command and the arguments
  varied (bursts, calls, the largest, each burst's first seq); and the
  calls **asked again**, an earlier call's arguments with another
  `--field` set, per command with their seqs.
- *Refused calls*: the calls logged `error`, grouped by command and issue
  codes, with their seqs and the `--field` path each refused (below).
Tests (`tests/scripts/test_run_stats.py`): a loop over `--day`, a gap of
3 s and a change of two arguments ending it, a `--field` change inside a
`--name` loop not ending it; a call asked again counted only with another
field set; refused projections grouped with their paths, in the Markdown
and the JSON. Every recorded run under `runs/` reads without an error.

*Decided while building:* `--field` is left out of the burst comparison:
with it, 12-21's `--name` loop over seqs 69 to 72 split in two where a
call changed its field set too; and a call asking the same arguments
with the same field set again is not counted (a re-run after a change,
the run's state moved).

*On recorded data* (`run_stats.py` over the four multi-day runs):

| Figure (where the triage quotes it) | Triage | Script |
|---|---|---|
| `rank-candidates --day` calls in bursts, 12-12 / 12-14 / 12-15 / 12-21 (batch 2) | 8, 6, 8, 9 | 8, 6, 8, 9 (4, 2, 3, 4 bursts) |
| `query-research --name`, 12-21 | 3 | 3 (one burst) |
| `--name` loops, 12-21 (batch 2: «2 + 5 + 5 names») | 2 + 5 + 5 | `query-ranking` 5 + 5, `query-places` 2 + 2 + 2 |
| `query-ranking --day` with `--name` or `--topic`, 12-21 | 6 and 3 | `--day`/`--topic` 3 (seq 231); the 6 not reproduced by this rule |
| `query-places` asked again with other `--field` sets, 12-21 | 8 | 7 (seqs 68, 71, 72, 74, 162, 163, 220) |
| `--field` refusals, 12-21 | `ranked.*`, `topics.0.top.*`, `places.*.id`/`type` | none: 12-21 ran at 0.78.0 and logged them `ok` (task 3) |

12-15 gives `query-ranking --name` bursts of 8 and 4 where batch 2
counted «three python loops». The differences were not traced back to the
triage's scratch scripts, which were not kept; the rule is the one above,
the window batch 2 states. The refusals were checked on a scratch copy of 12-21 at
0.91.0, its manifest set back to `in_progress` and its 56 `query-*` calls
with `--field` replayed from the log: 28 refused and logged `error`,
grouped as `query-ranking` `field_unknown` 24 (12-21's `ranked.*`,
`topics.0.top.*` and `entries.*` paths among those asked, and paths valid
today beside them), `query-ranking` `ranking_unreadable` 5 (a ranking
stored before task 4), `query-places` `field_unknown` 4
(`places.*.id`/`type` among those asked).

*The path refused, recorded (owner, 2026-12-22: option (a) of the
question put; 0.92.0, D-02e amended).* As first built, the column counted
every path a refused call asked: the event kept the codes, not the
`field_unknown` issue's message, so the four `query-places` refusals listed
`places.*.name` four times beside the one path refused. Now
`FieldPathError` carries `path`, the `field_unknown` issue holds it as
`detail.path`, and `_record_call` writes it to the event as `refused_path`.
The projection stops at the first path that fails, so it is one path, not
the list the question named. `run_stats.py` counts `refused_path`; a
`field_unknown` event logged before 0.92.0 counts the paths it asked,
marked «(asked)»; a call refused for another reason (`ranking_unreadable`)
read no path and shows none. Tests: the event's `refused_path` and none on
a clean call (`tests/cli/test_cli_app.py`), the issue's `detail`, the
grouping with both kinds of event. The 12-21 replay again at 0.92.0:
`query-places` `field_unknown` 4, refused `places.*.tags.opening_hours` 2,
`places.*.tags.cuisine` 1, `places.*.type` 1; `query-ranking`
`field_unknown` 24, among them 12-21's `ranked.*.rank`,
`topics.0.top.*.rank` and `entries.*.rank` once each, and
`topics.*.entries.*` (`entries` became `places` in task 4) 21.

*Counts* (`decision_counts.py D-02e`, before at 0.91.0, after at 0.92.0):

| Entry | Lines | Out | In | Dates | Owner |
|---|---|---|---|---|---|
| D-02e | 68 → 71 | 2 → 2 | 2 → 2 | 2 → 2 | 1 → 1 |

Rewritten in place: *Rule*'s sentence on what the event records takes the
path refused; *Why*'s paragraph on the event takes the replay's evidence;
*Detail*'s `field_unknown` bullet names `detail.path`. No dated paragraph.

*Tool candidate:* replaying a run's logged calls of chosen commands on a
scratch copy, its manifest reopened (here 56 calls; tasks 3 to 5 each did
a few by hand): a `scripts/testing/` script taking a run, commands and a
seq range. Proposed, not built; for slice 12a's consolidation.

### Topic G, scope

**17. SKILL.md under 1200 lines, and the review-run line** (S). The lines
tasks 2 and 13 make unneeded and *Done when*'s «No helper script appears
in the run»; its own entry in `tests/repo/test_doc_budget.py`;
`.claude/skills/review-run/SKILL.md` § 7's clause; engineering.md
§ *Which ad-hoc scripts matter* deleted. *Done when:* the budget test
passes.

*Built (2026-12-22, 0.92.0; the skill's wording, no version).* SKILL.md
1258 → 1200 lines, no budget warning. `test_doc_budget.py`'s `FILE_LINES`
takes `.claude/skills/plan-trip/SKILL.md: 1200` before `.claude/**/*.md: 900`,
the first pattern a file matches setting its limit (`sizes_by_pattern`, used
by the overruns and the distribution; test: a file's own entry before its
directory's). No file matched two patterns before, so no other limit moved.
review-run § 7: a figure from the planner's script that reached the rider, the
plan or the report is an issue of the run, not a candidate. engineering.md
§ *Which ad-hoc scripts matter* deleted.

The cuts, each a line the tools or another step already hold (`git diff
--word-diff` shows nothing else):

| Cut | Why it goes |
|---|---|
| The readings example (§ 3.1) | `schema --model stop-readings --example`, named two lines above, shows each shape |
| *Every call*'s research guards | steps 5c, 6 and 8 state each refusal where it is met |
| Readings after a correction (§ 3.1) | task 2: the tool carries and drops (D-96); the refused id is its response's |
| A lock «read once as the stop» (§ 1) | task 2: the tool drops the lock's repeated reading |
| Step 5a's ranking timing, the prefetch's wait, the topic order | step 4.1 holds the order and the wait; step 5's head the topic order |
| The `area_based` variant described twice; the area-stop bullet (§ 6) | one sentence in step 4 |
| What `propose-stages` reads | nothing to act on |
| The 15:12 day (§ 4.1) | step 1 tells it |
| D-88's recorded run (§ 4.1) | D-88's *Why* holds it (documentation.md § 3) |
| `validate-plan`'s twin of the mapped-hours issue (§ 6); 5c's «a refused result is repaired» | the check's own response; the bullets above it |
| Step 10's day-end sentence, `abandoned` said twice; *Done when*'s `close-run` clause | step 8.1 and step 10's own lines |
| *What this skill does not do* as one paragraph; step 9's report list condensed, every item kept | the same said shorter |
| Ragged paragraphs reflowed at 78 columns, no word changed | the file's own width; only 63 of its lines were wider |

Measured as built, in the order made: the first content cuts 1258 → 1229,
the reflow → 1213, *What this skill does not do*, step 10 and the second
round's head → 1207, step 9's list and the last three → 1200.

*Done when*'s «No helper script appears in the run» is now «every figure put
to the rider came from a call: a script of yours may inform a judgement, never
a figure». *Decided while building:* the staleness lines stay (task 1
dropped); the `/status` bullet went in task 13; the recorded-run sentences
other than D-88's stay, no `D-` entry holding their evidence; step 3's two
quoted forms of the set-aside question stay (task 9). *Not shown until the
closing run:* whether the planner works alike with the shorter text.

**18. The scenarios' baselines, then the closing run** (§ *Done when*).
The baselines are rewritten once, after task 17, with
`replay_versions.py --expect` listing the differences each task named; a
difference no task named reopens its task. Then the closing run.

*Baselines (2026-12-22, 0.92.0).* `replay_versions.py --ref d4e079f` (the
last commit at 0.79.0, the design's base) over the 14 scenarios: every one
held under both versions. Run first with only the report's minute stamp
expected, every difference grouped by document and path and traced to its
task; then again with a pattern per task, exit 0, nothing outside them:

| Task | Patterns | Lines |
|---|---|---|
| 7, an off-ride item's day | `stops/*::*/reading/day: added`; `*/schedule/*`, `*/stops*/arrival`, `detour_min`, `notes`, `*/placement/hours/*`, `longest_riding_day_h`, `validation/*::/days*/load/*` (route-2, route-2-finish-by-detours: Żabka at *Riding ends*, the day 16:22 → 16:19, the overrun 13 → 10 min; multi-day's after-ride arrivals); the reports' *Riding* and *The day ends* lines | 4; 104, 14, 12, 12, 24, 10, 6; 8 |
| 8, a placed stop told | `stages/*::*/schedule/violations: * items, now *` (multi-day stages v9–v11, the two codes gone) | 14 |
| 10, the meal offered | the rankings' `rank` and `trigger`; `workers/prefetch*` (counts, ids, `skipped`'s order); briefs' `prefetched`; merged candidates' `source_ids` and one note; research plans' `rank`; worker results; the plans', sources' and one validation's ids | 387, 61; 429; 37; 76; 25; 34; 6 |
| 11, a stop says what it is | `*/stops*/what: added`; the reports' timeline rows (`report/*::*\| * \| * \| * \| *`, the kind added, task 7's times) | 1614; 300 |
| 14, `export-days` | `exports/*::*/written: added`, `*/path: *` | 42 |
| every report | `*written by gpx-to-trip*` | |

`replay_scenario.py --write-baseline` over all 14: 13 unchanged (tasks 7
and 8 had rewritten theirs), multi-day's three services plans (seqs 70, 90,
110) gain `research_departures` (info). Traced to task 10: each plan's one
candidate is the day's meal place, whose trigger is now `spread`, not `meal`
(`node/3388963835`, `node/4328255021`, `node/3754863084`), so taking it is a
departure its note explains. The fixtures' plans were written before the
rider picked the meal (D-88), so they stay as recorded.

*Timing* (`--repeat 3`, medians): the whole replay 36.4 s at 0.79.0 against
38.4 s (ranges 35.9–37.5 and 36.6–38.5), `propose-stages` 9.60 → 10.25 s,
`resolve-stops` 4.30 → 4.66 s, the rest within 0.15 s. A single replay had
shown 30.9 → 36.6 s, every command alike, the machine's drift. Not acted on
(no bottleneck); measured again before the close (*To pick up*).

*Timing again (2026-12-23, 0.92.0 at b5f77f9).* `replay_versions.py --ref
d4e079f --repeat 3`: all 14 held under both versions. The whole replay
33.66 s against 33.71 s (ranges 28.1–35.3 and 33.5–37.9); the commands'
medians sum to 28.3 → 28.5 s (+0.7%), `propose-stages` 9.16 → 9.23 s,
`resolve-stops` 4.00 → 4.08 s, every other command within ±0.11 s. The
5% of 12-22 does not hold up when measured again: noise.

*Benchmark (2026-12-23).* `run_benchmark.py` on route-1 and route-2 (the
two scenarios with a record, written at 0.77.0): no duration difference
reported, graders unchanged. Against a 0.79.0 benchmark of the same
scenarios (a scratch worktree at d4e079f), this slice's response bytes are
route-1 306.8 → 322.1 KB (+5.0%), route-2 337.0 → 339.6 KB (+0.8%), traced by
diffing the envelopes: route-1's `propose-stages` about +2.2 KB a call,
`readings[].food[]` and `window_km` (task 10's `meal_choice`); its
`resolve-stops` about +0.8 KB a call, `candidates[].outcome.ref` and
`considered[].ref` (task 4). Route-2's `propose-stages` grew 0.5 KB over
its 20 calls, why not traced. Against the 0.77.0 records, slice 11's share as well: the maps and
profiles counted under `report` (`layers/other`'s 2 files, 46.4 KB, moved
there). Records not rewritten: they are rewritten at the close with the
closing run (`--recorded`, `--session`). Multi-day has no record yet; the
closing run gives it one.

*The closing run (2026-12-23).* `20261223T082700Z-multi-day-alt` (0.92.1,
plan v2 accepted), reviewed with `review-run`; the review's figures are below,
its findings topic H (the review file deleted once they had their homes). *Done when*'s first
closing-run item (no python over a saved response or a run document) and
task 12 were not met. The benchmark with `--recorded` waits for the run
that closes topic H (§ *To pick up*).

Its figures, from `transcript_stats.py` and `run_stats.py`, beside the
12-21 run (§ *The items as found*, *Each rider answer re-runs the whole
chain*). The two runs took different requests over the same route:

| Figure | 12-21 (0.78.0) | 12-23 (0.92.1) |
|---|---|---|
| Rider messages | 22 | 17 |
| Coordinator turns | 239 | 173 |
| Context peak | 365k | 303,275 (first 51,015) |
| Wall time | 58 min 24 s (model 29 min, idle 26 min) | 45 min 16 s (model 19 min 46 s, tools 2 min 45 s, idle 22 min 44 s) |
| Output tokens, cache read | — | 131,700; 31,640,718 |
| Request versions, plans | 16, 3 | 12, 2 |
| `propose-stages` / `select-variant` / `resolve-stops` / `rank-candidates` / `query-ranking` | 22 / 17 / 17 / 21 / 32 | 14 / 11 / 14 / 8 / 19 |
| Refused calls | 5, and 24 `field_unknown` logged `ok` | 12: 4 `field_unknown`, 2 a deliberate probe, 1 the hard limit put to the rider |
| Python reads of a saved response or a run document | about 26 | about 39 (28 and 11, counted by grep) |
| A tool fault the rider corrected | 1 | 0 |
| Graders | all pass | `lock_is_kept` fail, the grader's fault (task 21) |

Workers, all Haiku 5.5 at medium effort: four `research-sights` and one
`research-services`. Each took 10–15 turns, a peak context of 41–67k,
1 min 20 s to 3 min 13 s, and 5–12 web calls. The prefetch made 127
fetches: 18 failed, 12 were refused by a server, 107.2 s in all.

The outcome per task, from the run:
- **Met:** 3, 4, 5 (`rank-candidates --day 1 --day 2 --day 3`), 7, 8, 9,
  10, 11, 14, 15, 16, 17, 19. Also *Done when*'s items on `field_unknown`
  (none on a name task 4 unified), on the meal's place (Mały Książe picked
  at 1424 s, its services worker launched at 1486 s) and on the after-ride
  item.
- **Partial:** 2 (`checklist_stop_unknown` on a name the run determines,
  task 22) and 6 (`query-stages`' paths, task 23).
- **Not met:** 12 (task 28), and *Done when*'s python item (task 28).
- **Not exercised:** 0 (counted at the close), 13 (discovery from the 12-14
  passes), and *Done when*'s unserved wish (every wish served as a stop).

The rider's feedback: «with multiple days most communication problems
comes from console interface». It is held in future/v2.md, *The console is
busy*, and this run's sighting is added there.

### Topic H, the closing run's findings (designed 2026-12-23)

The owner placed the review's key issues here (2026-12-23: «lets try to
address most of key issues in 11a, since it suppose to bring more
stability»). Each task cites the run review of
`20261223T082700Z-multi-day-alt` as «review § 2 issue N», with its
evidence written in the task. Three code faults are
held as strict expected failures (testing § 3, *A fault a live run
finds*). Each fix's *Done when* names its test, and the marker comes off
with the fix.

**Why the slice's own tests missed them.** Task 7 put a `day` on the stop
reading, and a reader of `reading.day` in `scripts/testing/` (the grader)
was never listed. Task 7's sweep had arrival and day-end columns, but no
column for an input the rule ignores (an off-ride item's distance from the
track). Task 11 gave a row a displayed name without a check that the name
can be named back. The scenarios cover what their riders happened to ask
for: 12-15's one after-ride item sat at a night, so the grader passed by
chance. Task 20 adds the cases. The practices this shows are written into
AGENTS.md § Working approach, design.md § Design item 15, testing § 3 and
the `review-run` skill's § 8 (owner, 2026-12-23).

*Batch 1 answered (owner, 2026-12-23: «1a; 2a; 3a; 4a; 5a; 6a; 7b+c»).*
Tasks 20, 21, 22, 23, 25 and 26 are in as recommended. For task 22, the
checklist accepts the shown name and the stored name. For task 23, the
data is always `variant.days`, and each command's help gives an example
path that resolves on its own data. Task 24 is a skill line here, with the
command in 12a.

*Checked against the specification (2026-12-23).* Each task was read
against the entries it touches, so that none adds a rule the specification
does not hold or reverses one it records as decided:

| Task | Entries | Finding |
|---|---|---|
| 20, the dry-run cases | D-103, D-107, D-16 | tests only; consistent |
| 21, the grader's pin | D-103 (a pin is a `locked_decisions` reading with a day), D-107 (an off-ride item is off the ride on the day it read) | the grader follows both; no entry changes |
| 22, the shown name named back | D-16 («a checklist item names its day and stop», which name not said), D-83 (a position is called by its town, «Meal in Millbrook»), D-96 (a repair takes «a value the run already stores for the same thing») | consistent; D-16's *Detail* gains which names are accepted |
| 23, one shape for `query-stages` | D-02e (rows at every `*`, one shape for one path or several), runs.md (`query-stages` gives one variant or one of its days) | consistent; a minor version by D-48 |
| 24, the skill line | `save-request`'s short view keeps `stop_lines` with `candidate_id`, `field`, `line` (`resolve.stop_lines`) | consistent; the skill only |
| 25, `fit-stops`' day end | D-68 *Detail*: `fit-stops` gives each stop's cost, the total, the room, how many fit, «and the rider hears those figures, never the agent's own sum» | consistent: the day's end and the room left join that list; D-68's *Detail* gains them |
| 26, «met» under the model | D-14a: «Within 5 minutes nothing is said» (owner, 2026-12-08); its *Detail*: the report says «*short* where the warning fires, *met* elsewhere» (owner, 2026-12-19) | **conflicts**: the task reverses a recorded decision. On hold, put to the owner (§ *Decisions put (2026-12-23)*, item 4) |
| 28, the skill line on `--field` | D-02e | consistent; the skill only |
| 29, a default buffer first | D-60's rule (the agent fills only what the rider left unstated, «says so, and offers it as the rider's to change»); D-60's *Detail* (the buffer is 0 where the day ends in a stop the rider can shorten before a fixed point, «that stop giving way first»); D-103 *Detail* (the ways out inside the day come first) | consistent: the ordering follows D-60's rule, the agent's default before the rider's stops. Where D-60 sets the buffer to 0 there is nothing to give and the stop gives way, as now. A buffer the rider stated is theirs (D-74) and not put first. No new rule; the step cites D-60 |

**20. The dry run's off-ride and checklist cases** (S). The cases go in
`tests/fixtures/dry-runs/multi-day.json`: an after-ride reading on the
last day (the 12-23 shape), one on a middle day whose position is away
from that day's night, and a before-ride reading. The dry run's plan step
also writes one checklist item per stop of each day, named as the day
view shows it, so that every kind of stop (a named place, a position in a
town, a climb break, an off-ride item) is named back to `save-plan`.
*Done when:* the cases are in the suite, and before tasks 21 and 22 land
they fail only as their strict markers say. Afterwards they pass.

*Built (2026-12-23, 0.93.0, with tasks 21 to 29).* `multi-day.json` gains
`off-ride-items` (after the ride on day 1 at km 40, before it on day 2 at
km 62, after it on day 3 at km 180) and `checklist-by-shown-name` (a
«15 min rest at km 30» and the day-3 item, `"checklist": "shown"`).
`dry_run.py`'s `shown_stops` reads each day's `Stop` column from the day
view, and the plan draft names every stop by it. Both cases failed as
their markers said before tasks 21 and 22, and pass after; the markers are
removed. testing/replay.md's *Adding a case* names `"checklist"`.

**21. `lock_is_kept` reads a pin, not any reading with a day** (S; local
fix; review § 2 issue 1). A pin is a `locked_decisions` reading with a day
(D-103). A `mandatory_stops` reading with a day is an off-ride item
(D-107), and the grader checks it as a stop answered, like any other line.
*Evidence:* `grade_run.py` on 12-23: «fail lock_is_kept: A lock was not
kept: no day ends at the pinned night '1 h in Kraków old town after the ride
on day 3'». The request's two locks («Day 1 ends in Kostkowice», «Day 2 ends
in Olkusz») were kept. `lock_is_kept` (`scripts/testing/grade_run.py`)
takes any candidate whose reading has a `day` as a pin, and `_pin_kept`
returns false on the last day. Olkusz's after-ride line (day 2, position km
127.6) passed only because it is within 1 km of day 2's end, km 128.0.
The other readers of `reading.day` are listed by grep (`src/`,
`scripts/`, `tests/helpers/`) and each is checked against the off-ride
case. *Done when:*
`test_grade_run.py::test_an_after_ride_item_on_its_day_is_no_pinned_night`
passes with its marker removed; task 20's cases pass;
`grade_run.py` on 12-23 passes `lock_is_kept`.

*Built (2026-12-23, a script, no version).* `grade_run._is_pin` is a
reading with a day and no kind, as `models/stop_candidates` reads a day end,
and `lock_is_kept` checks only those. Every `src/` reader of a reading's day
is guarded by `day_end` or reads pins already filtered by it; the grader was
the one that was not. The test passes with its marker removed, and
`grade_run.py` on a scratch copy of 12-23 passes `lock_is_kept`.

**22. A stop is named back by the name the rider sees** (S; D-16
amended; review § 2 issue 2). Today a checklist item must name a stop as the
plan stores it. The day view and the report show a position by purpose and
town or km («Sightseeing in Olkusz», «Break at km 72.2»), and a place
with its kind. *Evidence:* two refusals, `checklist_stop_unknown`. Seq 164
was «names stop 'Diabelski Most' on day 3», against the settled «Diabelski
Most w Czernej», and was fixed with `sed` on the draft. Seq 186 was «names
stop 'Sightseeing in Olkusz' on day 2», which plan v2 stores as «Olkusz».
The planner then left the stop out of the item, so the report's «Day 2:
Decide what to see in Olkusz old town» is not tied to it. The climb stops
are «Break at km 72.2» in the chat and «5 min stop after the climb at km
70.1-72.2 on day 2» in the plan. The shown name is one the run determines,
so it is a value task 2's rule could take. *Recommendation:* the shown name is computed in one place
below `report/` (today `report/day_view._stop_name`), and the checklist
check accepts it beside the stored name, so plans saved before still
save. The refusal lists the day's stops by their shown names, which is
what the planner read in the chat. *Done when:*
`test_cli_plan.py::test_a_checklist_item_naming_a_stop_as_the_rider_sees_it_is_kept`
passes, both cases, its marker removed; task 20's checklist cases pass;
D-16 rewritten by task 0's rule, its counts recorded.

*Built (2026-12-23, 0.93.0).* `stops/names.py` (new, below `report/` and
`assemble`) holds the shown name: `shown_name`, `place_kind`, `stop_town`
and `unnamed_position`, moved from `report/day_view` and `report/content`,
and `planned_stop_name`, a planned stop's name as the day view shows it.
`assemble.checklist_issues` accepts the stored or the shown name; its
refusal lists «Day N's stops: …» by shown name, the detail's `stops` the
same. Both test cases pass, markers removed. The architecture table gains
the module; `test_stops_names.py` holds its tests and the `place_kind` test
moved from `test_report_day_view.py`. D-16's checklist detail and *Why*
(owner, 2026-12-23): 89 → 93 lines, dates 4 → 5. Found after: the report's
checklist (`report/content.checklist`) still found a stop by the plan's name
only, so an item saved by its shown name lost its arrival and sorted last;
it now reads both names. The dry-run case checks the report's lines, and
fails without the fix.

**23. `query-stages` keeps one shape, and the `--field` example is the
command's own** (S; minor: a response's shape; review § 2 issue 3). With `--day`
the data is `day`; without it, `variant.days`. The planner tried
`days.*.stops.*.name` twice and `variant.stages.*.stops.*.name` once (seq
166–168, `field_unknown`). It then read `stages/selection-v8.json` with
python, and one of those reads failed (`TypeError`). The paths that
resolve are `variant.days.*.stops.*.name` and `day.stops.*.name`, checked
on a scratch copy of the run. That path is the example every
command's `--help` prints (`cli/parsing.py:73`), and `fit-stops --help`
shows it too. *Recommendation:* `query-stages` always returns
`variant.days`, and `--day` cuts the list to that day, so one path serves
both calls. Each command's `--field` help gives an example path that
resolves on that command's data. *Done when:* tests for one path on both
calls and for each command's example path resolving; the replays differ
only in `query-stages`' data.

*Built (2026-12-23, 0.93.0).* `query-stages` returns `stages_read` and
`variant` on both calls; `--day` cuts its `days`, `readings` and
`spare_time` to that day. `cli/parsing.FIELD_EXAMPLES` holds each
command's own example (`propose-stages`, `query-stages`), which `--help`
appends; the help of a command without one gives no example. Tests: one
path, `variant.days.*.day`, on both calls; each example resolves on its
command's data. SKILL.md's two `query-stages` lines name `variant`. No
replay reads `query-stages`' data, so they do not differ.

**24. A request's stop lines and their ids: a skill line here, the query
to 12a** (S; review § 2 issue 6). The planner read
`request-record-v7/v10/v11/v12.json` with python four times. It also
called `resolve-stops` with a made-up reading (`"candidate_id": "nope"`)
so that the refusal would list the ids. `save-request`'s response already
lists `stop_lines` with their ids, and a request's lines change only
through `save-request`. *Answered (owner, 2026-12-23, batch 1 item 7, (b)
and (c)):* SKILL.md says, where the readings are drafted, that the ids are
the last `save-request` response's `stop_lines`. The `query-request`
command goes to slice 12a (§ *For other slices*). *Done when:* the line is
in SKILL.md within its budget; at the closing run, no read of a request
record for its lines and no probe call.

*Built (2026-12-23, the skill's wording).* The readings line takes the
`candidate_id` «from the last `save-request` response's `stop_lines`, never
a record read or a probe call».

**25. `fit-stops` gives the day's end** (S; review § 2 issue 7). It gives the
room and the stops' total. The planner added them up by hand and told the
rider «about 15:18 … about 100 min of room». *Recommendation:* the
response adds `day_end_time` and `room_left_minutes` with the stops taken,
from the same clock as `propose-stages` (D-86). *Done when:* a test on
12-23's draft `fit-day2b.json` (15:18, 102 min); the replays differ only
in the added fields.

*Built (2026-12-23, 0.93.0).* The 12-23 transcript shows `fit-stops`
already gave `room_left_min: 102.2`; only the end, 15:18, was summed by
hand. So `room_left_minutes` is not added, a second name for one figure.
`Pricing` takes the `spare_time` entry's `day_end_time` and returns
`day_end_time` with the stops taken, the quoted end plus the quoted total
in whole minutes. The message adds «with them the day ends at …, buffer
included, N min of room left». The unit test holds 12-23's figures (14:49,
131 min, 28.8 min → 15:18, 102.2); the CLI test reads the end from
`propose-stages`' entry. The run's own state at that call is not kept (the
scratch copy is at its end, 16:17 and 42 min), so the test is on its
figures, not its draft. D-68's priced-by-code detail names the room left and
the end: 98 → 100 lines. SKILL.md: quote `day_end_time` and `room_left_min`.
~~No replay calls `fit-stops`.~~ *Corrected (2026-12-23):* route-2's and
multi-day's replays call it five times each; it writes no document, so they
compare none of its figures. *Superseded by task 30:* the end summed beside
the schedule counted a held stop twice; `fit-stops` now places the draft.

**26. A shortfall too small to tell is not «met»** (S; D-14a amended;
*answered (owner, 2026-12-23): (b)*, § *Decisions put (2026-12-23)*
item 4: within 5 min the line gives the two figures and no word; this
task's earlier wording below is superseded; wording, told;
review § 2 issue 8). D-14a does not tell a shortfall of 5 min or less. The line
then reads «31 min, the effort model owes 34 min: met.» *Recommendation:*
«31 min, the effort model owes 34 min: 3 min under, within the 5 min
tolerance.», and «met» only where the minutes held reach what is owed.
*Done when:*
`test_report_markdown.py::test_a_shortfall_too_small_to_tell_is_not_called_met`
passes, its marker removed.

*Built (2026-12-23, 0.93.0).* `_effort_model_lines` says «met» only where
the minutes held, rounded, reach what is owed, and within the 5 minutes
gives the two figures and no word. D-14a's detail (owner, 2026-12-23): 73
→ 76 lines, dates 8 → 9, owner marks 5 → 6. The replays differ in three
report lines, route-2's and its detour variant's «55 min, the effort model
owes 57 min» and multi-day's «30 … 33 min», each without «: met».

**27. Tools for the review: to 12a** (review § 7, *Missing tools*).
*Answered (owner, 2026-12-23, batch 2 item 3, (b)):* `transcript_stats.py
--reads` and `scripts/testing/open_copy.py` are a row for slice 12a under
§ *For other slices*. Until then, the next closing run's review counts the
python reads of run documents by grep, as 12-23's did.

**28. The planner's reads, and its notes** (S; review § 2 issues 4, 5;
task 12). On 12-23, 28 calls read a saved response with python. Of those,
12 filtered `propose-stages` output, although it takes `--field`. About 11
calls read a run document for what no query returns: stop names (tasks 22,
23), the request's lines (task 24), an issue by code (`stages-v7.json` for
`detour_exceeds_stop_time`, `stages-v11.json` for `max_finish_exceeded`).
These reads cost one extra call: seq 61's pipe crashed on `data: null`, so
the same `save-request` was run again (seq 62) to read its refusal. 5 of
8 notes shared a call, with `resolve-stops`, `rank-candidates` (twice),
`save-worker-result`, `save-research-plan` and `save-report`.
*Answered (owner, 2026-12-23, batch 2):*
- *Notes* (item 1, (c), «not so important»): chaining is accepted. Task
  12's *Done when* is dropped, and its skill line stays.
- *Reads* (item 2, (a) and (c)): a SKILL.md line shows `--field` on
  `propose-stages` beside the python form 12-23 used. *Done when*'s
  closing-run item is narrowed to reads of run documents. A read of a saved
  response gives no figure the call did not, while a read of a run document
  points to a missing query.

*Done when:* the line is in SKILL.md within its budget. At the closing run,
no python read of a run document for what a command of this slice returns.

*Built (2026-12-23, the skill's wording).* SKILL.md's `--field` paragraph:
«never a filter script nor python over a saved response
(`propose-stages --field 'variants.*.days.*.finish_time'`)».

**29. The run's lesson lands in the over-limit options** (S; review § 2
issue 12). The lesson: a stated finish and a slower pace can put a day a
minute over (day 1 at 17:01 against 17:00 after 20 → 19 km/h), and the
buffer is the first thing a rider can give where it is the project's
default (45 min), not the rider's. The planner listed it second, after
trimming one of the rider's stops; the rider chose «make buffers 20min
shorter». *Answered (owner, 2026-12-23, batch 2 item 4, (a)):* recorded as
L-13 in docs/trip-planning/lessons.md and landed in this slice. When a day
breaks a limit, procedure stages.md's ways out inside the day put a
default buffer first, a rider's own stop's minutes after it, and the limit
last. The skill's over-limit lines follow, and so do D-60's *Detail* (the
buffer is the rider's to change, never copied). Landing retires L-13 to
docs/specification/index.md § 10. This is a change to what the rider is
offered, placed here on the owner's word (§ *What it deliberately leaves
out*). *Done when:* the step and the skill say it, L-13 is retired naming
the step, and SKILL.md is within its budget.

*Built (2026-12-23, wording, no version).* Procedure stages.md §4: inside
a day, a buffer the rider did not state first, then their stops' minutes,
the limit last (D-60), and the pinned-night paragraph points to that order.
D-60's buffer detail says the same (owner, 2026-12-23), the 12-23 case its
reason: 71 → 76 lines, dates 3 → 4, owner marks 0 → 1. SKILL.md's two
no-split and no-variant lines put an unstated buffer first. L-13 is deleted
from lessons.md and retired in specification index § 10 to «Procedure §4
(the ways out of a limit), D-60». SKILL.md stays at 1200 lines: four
paragraphs rewrapped for the lines these tasks added.

**30. `fit-stops` prices a draft by placing it** (M; D-68 amended; a rule
with interacting inputs, from the check of topic H, § *The closing step*,
*Before the closing step*; *answered (owner, 2026-12-23): follow the
recommendations*, the four items below). Task 25 gave `fit-stops` the
day's end as the quoted end plus the stops' summed cost. That sum runs
beside the schedule, and the check found two ways it disagrees with it.

*The evidence (2026-12-23, offline).*

- *The real run priced right.* 12-23's day 2 ended at 14:49 before the
  rider took Zborów and Okiennik (stages-v9, request v8). `fit-stops`
  priced them at 28.8 min (event 151) and the proposal after the save
  ended at 15:18 (stages-v10, request v9). Day 2's breaks were all the
  rider's own lines, so nothing folded.
- *A stop the day holds counts twice.* The same draft on a scratch copy of
  the run's end gave 16:17 and 42 min of room against the day's 15:48 and
  71 min. The skill's step 5c asks for exactly that call: a filled day's
  stops «as `fit-stops` prices them», after the fill became request lines.
  No replay shows it: multi-day's late `fit2-day*` drafts name places no
  request line holds.
- *A stop that takes in a rule break is priced at the break's minutes too
  high.* One stop at every half km of sweep.py's flat 80 km day, 7 lengths
  (0–30 min), 3 request shapes, comparing the merge's added time off with
  the stop's minutes (the scratch script on `sweep.outcomes()`):

  | Shape | Price = schedule | Price too high by |
  | --- | --- | --- |
  | effort model | 785 / 1,106 | 15 min in 174, 45 in 147 |
  | 5-min break rhythm | 725 / 1,106 | 5 in 234, 45 in 137, 50 in 10 |
  | 20-min meals | 855 / 1,106 | 15 in 174, 20 in 77 |

  Never too low. A rider's stop keeps its own figure and a rule mark due
  within a quarter hour before it folds into it (D-85), its minutes gone;
  the existing sweep counts the same cases as `adding` broken (255, 221
  and 163). The design's first reading, that under the effort model the
  folded minutes move to the other breaks, was wrong: D-85's sentence is
  about a break folded into a meal.

*Decisions (owner, 2026-12-23, as recommended).*

1. *Price by placing.* `fit-stops` builds the selected day as the next
   proposal would, with the draft's stops among the rider's, once per
   prefix of the draft, and reads every figure from those days. Rejected:
   the sum with a patch per disagreement (a flag for a held stop, folds
   told as an upper bound), each later merge rule another patch.
2. *The response is the placed day's.* `spare_time` is the placed day's
   entry, the same type and names as `propose-stages`' (its `day_end_time`
   the day's end with its stops, as everywhere); `room_left_min` and task
   25's second `day_end_time` go. `day_view` is the whole placed day with
   arrivals, as `adjust-variant` shows it.
3. *A drafted stop at a place a line already resolved to* is that one stop,
   at the draft's minutes: a re-quote returns the day as it is, and a
   changed figure the day it would make.
4. *What fits*: the longest prefix whose placed day keeps room ≥ 0. A stop
   that takes in a break says so (`break_absorbed_by_rider_stop`).

*Done when:* the end and room `fit-stops` quotes for a draft are the ones
`propose-stages` gives once the stops are request lines (CLI level, the
proposal as the oracle); a draft priced again after the rider took it
moves the day by 0 (CLI, 12-23's case in shape); a stop just after a rule
break moves the day by less than its cost and names the break (CLI);
SKILL.md within its budget.

*Built (2026-12-23, 0.94.0: minor, the response's shape changed).*

- `stops.fit`: `price_stops` gives each stop's place, minutes and detour;
  `drafted_candidates` gives the day's resolved stops with each prefix of
  the draft among them, a draft stop at a line's place (or a position
  line's km) standing in for that line. A drafted stop is a `StopCandidate`
  whose reading quotes «fit-stops draft stop N: name», kind `other`.
- `cli.support`: `apply_adjustments` takes the candidates to build with;
  `newest_adjustment` reads the adjustment's list and research apart from
  `current_variant`, which uses it. `fit-stops` builds the variant once per
  prefix through `apply_adjustments`, so the selection's adjustments hold.
- `types.stops.Pricing`: the stops, each prefix's `total_time_h` and room,
  and the placed day's entry; each row gains `adds_min` (what the stop moves
  the day by after the ones before it) beside `cost_min`; the response's
  `adds_min` is the draft's whole. `running_min`, `room_left_min`,
  `room_minutes` and `buffer_minutes` at the top level go: the placed
  entry holds the room and buffer.
- `report.day_view`'s `proposal` stage and `report.content.proposed_rows`
  are removed, with their test: no caller is left.
- D-68's *Priced by code* detail is rewritten as the one rule, the evidence
  above in its *Why*, the sum in its *Rejected*: `decision_counts.py` 100 →
  110 lines, out 8 → 9, dates 4 → 5, owner marks 3. Over its 75-line
  budget before and after. SKILL.md: the fill's line says to quote
  `spare_time` and what an `adds_min` under `cost_min` means, at 1,200 lines.
  architecture.md's `report.day_view` and §4.1 `fit-stops` rows.
- *Readers*, grep over `src/`, `scripts/`, `tests/`, `.claude/`, docs: the
  handler's message, SKILL.md (lines 61, 607, 628), `proposed_rows`, two
  unit test files, `test_cli_adjust.py`. No grader or script reads the
  response.
- *Decided while building:* a drafted stop is kind `other`, since a draft
  names no purpose and only a meal changes the merge, so a meal drafted is
  priced as a plain stop. In the placed `day_view` the drafted stops read
  «planner's» (their candidate id cleared for the view), not «yours»: the
  owner's 2026-12-19 note that a proposal «is no one's yet» was the
  stops-only view's, which had no arrival either.
- *Checks:* `uv run pytest -m "not repo and not network"` 2770 passed;
  `-m repo` 611 passed (the `_handle_fit_stops` budget met by moving the
  message out); `ruff check` clean. The 12-23 scratch copy now reads «with
  them the day ends at 15:48, buffer included, 0 min later, 71 min of room
  left». `replay_versions.py` against HEAD: every scenario held on both
  sides, no document differs beyond the report's minute stamp (`fit-stops`
  writes none).
- *Time:* `fit-stops` over route-2's and multi-day's 10 calls, 250 ms at
  HEAD and 5,484 ms now; on 12-23's two-stop draft 57.6 → 583 ms; the
  slowest in the suite's dry runs 2.97 s (multi-day, a four-stop draft,
  five builds of a three-day variant). Not optimised (performance on
  evidence): a few calls a run.
- *Levels:* CLI for all three outcomes, the lowest that shows them:
  `fit-stops` writes nothing, so a dry run would end at the same response.
  What only a run shows: whether the planner quotes `spare_time` and tells
  the rider what an `adds_min` under `cost_min` means (the closing step's
  fill trial).
- *Tool candidates:* the price sweep, a scratch script on
  `sweep.outcomes()` (once; on the list below); a closed run's copy
  reopened by hand to run `fit-stops` on it (a second time this slice;
  12a's `open_copy.py` row covers it).

*Left, on the list (owner, 2026-12-23: «if sweep needs update also add it
to list»):*

- **The sweep's price figure: built (owner, 2026-12-23: «lets try to do it
  now»).** sweep.py's `merge` case reports, beside its relations, what a
  stop adds against its own minutes (`figures_merge`): `adds_its_minutes`,
  `adds_less`, `adds_more` and the count per minutes given up, accepting
  no relation. On 0.94.0, the same as the table above: effort model 785 /
  321 / 0 (15 min given up in 174, 45 in 147); 5-min rhythm 725 / 381 / 0
  (5 in 234, 45 in 137, 50 in 10); 20-min meals 855 / 251 / 0 (15 in 174,
  20 in 77). `tests/scripts/test_sweep.py` gains a hand-built case and one
  on the package: no stop adds more than its minutes. testing
  assertions.md's *Cases* line names the figure. No version: a script.
- **22 folds with less time off and no warning: D-14a's tolerance, not a
  fault.** In all 22 (effort model, km 20.0–25.0 and 60.0–65.0) a 10-min
  stop takes in a 15-min rest: the day's breaks are 5 min short of the
  effort model, and D-14a says nothing of a shortfall of 5 min or less
  (`FLOOR_TOLD_PAST_MIN`, «within 5 minutes nothing is said», owner
  2026-12-08). A 0- or 5-min stop there is 10–15 short and warns
  (`stop_time_below_effort_floor`, 86 cases); 15 min or more gives up
  nothing. The `warned` relation, «less time off is never unwarned»,
  predates the tolerance. Options: (a) leave the relation as it is, its 22
  breaks read as the tolerance each time; (b) the relation reads «less
  time off past D-14a's tolerance is never unwarned», 0 breaks today, a
  break then a real hidden shortfall; (c) remove the tolerance, which
  reverses the 2026-12-08 decision. *Answered (owner, 2026-12-23): (b).*
  *Built:* the worker records the version's `FLOOR_TOLD_PAST_MIN` with the
  base day, and `warned` breaks only past it; D-14a's other bound, half a
  break's share, is not read, so a loss between the two still breaks (the
  stricter side). `warned` 22 / 0 / 0 → 0 / 0 / 0; a test of the 12-23-like
  case (a 10-min stop taking in a 15-min rest, unsaid; a 5-min one, past
  the tolerance and unwarned, breaks).
- **Speed: measured, for the owner's decision.** `replay_versions.py --ref
  b588a5c --repeat 3`, every scenario, the commit before the change
  against 0.94.0 (c4716bc plus the sweep figure), medians of three
  alternating rounds (2026-12-23):

  | | b588a5c | 0.94.0 | Change |
  | --- | --- | --- | --- |
  | `fit-stops`, 10 calls (route-2, multi-day) | 0.28 s | 5.74 s | +5.47 s, ×20.6 |
  | every command, summed | 30.28 s | 37.89 s | +7.61 s (+25 %) |
  | whole replay, wall | 36.04 s (35.45–38.17) | 44.70 s (40.51–44.86) | +8.66 s (+24 %) |
  | `propose-stages` | 9.78 s | 10.44 s | +0.67 s (drift) |

  `fit-stops` is 5.47 of the summed 7.61 s; the rest is the machine's
  drift between rounds, spread over every command (`propose-stages`
  +7 %, `resolve-stops` +8 %), as no other command changed. Every scenario
  held on both; no document differs beyond the report's minute stamp.
  Per call: 57.6 → 583 ms on 12-23's two-stop draft (one day of three, 3
  builds); the slowest 2.97 s (multi-day, a four-stop draft, 5 builds of a
  three-day variant). In a run the planner calls it a few times (12-23:
  7 calls), about 4–15 s against a session of 45 min. *Options:* (a)
  leave it (performance on evidence: no run has shown it); (b) build only
  the priced day per prefix, about a third of the multi-day cost, a second
  path through the day's build to keep equal to the variant's; (c) build
  only the day without and with the whole draft: two builds, but each
  stop's `adds_min` and the fill's count in order are lost. *Recommendation:* (a) until
  a run's transcript shows the wait; (b) is the one that keeps a single
  figure per stop if it is needed. *Answered (owner, 2026-12-23): (a), «it
  needs more careful design, check if V2 has improvement planned for that
  area, overall that another poor design decision».* V2 plans nothing for
  it (checked 2026-12-23: *Logic review*'s chain «a day's time and
  arrivals» computed in three places, *Testing below the command line* and
  *A typed entry per command* on the CLI's I/O, and *Better scheduling*'s
  unbuilt «revalidate affected days when new information changes
  feasibility»; slice 12a's notes settle the day-split search and keep
  «one working stop inside a pass»). The design question goes to § *For
  other slices*. *The design fault, recorded:* the recommendation for
  placement pricing weighed the cases it removed and not its cost; the
  ×20 was measured after building, and options (b) and (c) above were not
  in the decision put.

### Decisions put (2026-12-23)

*Answered (owner, 2026-12-23, batch 2: «1 c - not so important; 2a+c;
3b; 4a; 5 check specification it was an update from slice 11a; 6. b audit
task; 7 a another run maybe on route. Or smoke/planner coverage and runs
for problematic areas»).* Items 1, 2, 3 and 4 are recorded under tasks
28, 27 and 29. The rest:

1. **An off-ride place away from the track counts no riding: held, not
   reopened.** The Kraków hour resolved 2.85 km from the route's end, and
   the day's end leaves out the ride there. D-86 records this as decided
   by the owner on the 12-21 run's same Kraków old town (2026-12-22: «post/pre
   ride activity no detours and no time added to ride time, other stops
   gets detour and add time to ride»), built by task 7. The review raised
   it as new by mistake. The «0.0 min» row stays a row for slice 12
   (§ *For other slices*).
2. **The prose against the plan: V2, the audit agent.** future/v2.md
   § *Judging a whole trip*, *The audit agent*, gains the case («the shop
   stop sits just after it», 32 km later).
3. **Closing again: another run, its form chosen when topic H is built.**
   The owner's options:
   (a) a driven run, possibly on another route;
   (b) smoke runs or planner trials aimed at the areas that broke:
   after-ride items, checklist names, the reads, the over-limit options.
   The recommendation is put when topic H is built, with each option's
   cost.
   *Answered (owner, 2026-12-23): (b), as recommended* — § *The closing
   step (decided 2026-12-23)*.
4. **«met» for a shortfall within 5 min (task 26).** Day 3 of 12-23 read
   «Food: 31 min, the effort model owes 34 min: met.» D-14a records two
   owner decisions that produce this: «Within 5 minutes nothing is said»
   (2026-12-08), and the report says «*short* where the warning fires,
   *met* elsewhere» (2026-12-19). The rider had kept 31 against 34 on
   purpose («keep 31»). Options:
   (a) unchanged: the report follows D-14a. Task 26 and its strict test
   `test_a_shortfall_too_small_to_tell_is_not_called_met` are deleted.
   (b) within 5 min the line gives the two figures and no word: «31 min,
   the effort model owes 34 min.» That says nothing, as D-14a's rule asks,
   and says nothing false. D-14a's *Detail* is amended to «*met* where the
   minutes reach what is owed». The test is rewritten to that.
   (c) the line says «3 min under, within the 5 min tolerance». That tells
   a shortfall D-14a says to keep quiet, so it reverses the 2026-12-08
   decision.
   *Recommendation:* (b). It keeps both decisions' intent: say nothing
   within 5 min, and say nothing false.

### The closing step (decided 2026-12-23)

Topic H built, the closing run's form is (b), costed from the result sets
of earlier trials and smoke runs (Sonnet at high, API prices):

| Step | Cost | Shows (review § 2 issue) |
|---|---|---|
| 12-23 extracted as scenario `multi-day-alt` (`extract_scenario.py`, its recordings from the run) | none | the replays gain after-ride items and the run's own states for the trials |
| Planner trial, over a limit: cut after 19 km/h puts day 1 at 17:01; a model judge, the unstated buffer offered first | ≈ $1.2 (3 × $0.35–0.40) | 12 |
| Planner trial, the fill: cut at day 2's fill; the end and room quoted as `fit-stops` gives them, no python | ≈ $1.2 | 7, 28 |
| Planner trial, the plan saved: cut before `save-plan` with Olkusz's after-ride item; a code judge to add, the plan saved with no `checklist_stop_unknown` | ≈ $1.2 | 2, 22 |
| Smoke run `multi-day-short`, its brief extended: an after-ride item, a checklist ask, a fill; `--network recorded --cache-ttl 5m` | ≈ $3.3, 11 min | 3, 4, 5, 6 over a whole conversation |

About $7–8 in all, against $5.78 and 45 min of the owner's for 12-23's
driven run. The rider model is cooperative and terse, so the owner's
point that most communication problems come from the console interface
is not shown by these; it waits for a driven run (slice 12a's).

*Step 1 built (2026-12-23): `multi-day-alt` extracted.* `record_responses.py`
wrote the run's 7 Overpass answers (592 contact tags scrubbed) to
`tests/fixtures/recordings/multi-day-alt/`; `extract_scenario.py` wrote
110 steps, 115 prefetch stand-ins and 6 calls left out (two refused
`save-request`s, two refused `save-plan`s, and `fit-stops` at seq 82 and
119, whose drafts the run overwrote). The first `--against` replay failed
at four steps, from three faults of the extractor, each fixed with a test
in `tests/scripts/test_extract_scenario.py`:

- *A URL two prefetch calls asked kept only the last call's answers.*
  Okiennik's geosearch was refused as busy twice in prefetch 12 and
  refused then answered in prefetch 13; the one recording served
  prefetch 12 the answer, so its source took id `prefetch-12-2` where the
  run's was `prefetch-13-1`, and the worker's result citing it was refused
  (seq 161), the two `validate-plan`s after it failing. A recording serves
  its attempts afresh to each call, so the extractor now gives each
  earlier call whose answers differ its own as the step's `faults` (seq
  29, 30, 31, 132, 159).
- *A busy search's message doubled.* The record holds «LookupError:
  <info>» and the stand-in served it as the info, read back as
  «LookupError: LookupError: …»; the stand-in now serves the service's own
  info.
- *`save-report`'s prose was no file input.* Seq 173, 190 and 191 found no
  `report-prose.json`; the prose is now rebuilt from the version
  `save-report` stored (equal to the input in this run).

The second replay held: every step as recorded, every property pass or
skip (`rider_turn_after_last_save` and `source_minutes_cite_a_finding`).
25 documents differ from the run, each by the scrub (contact tags, and
phone numbers and emails in 21 notes, equal once scrubbed) or by the
stand-ins' text (prefetched extracts and first lines). Baseline written.
`tests/repo/test_plan_citations.py` now skips `tests/fixtures/recordings/`:
OpenStreetMap's data held «219b-4234» and «73f-5731», read as a slice task.
The suite: 3389 passed; `fit-stops` now 19 calls, 18.7 s of the dry runs
and replays. *Probes:* `tests/fixtures/probes/multi-day-alt.json`, the owner's
places (2026-12-23): Częstochowa, Żarki, Zamek Ogrodzieniec, Olkusz,
Krzeszowice, Zamek Wawel, all held by the run's register. Kraków, first
named, is left out: OSM's city node lies about 2.4 km from the track's end,
outside discovery's corridor for settlements. The fixture holds the rider's words:
*approved by the owner before its first commit (2026-12-23)*, testing § 8.

*Step 2 authored (2026-12-23): the three trial cases*, on `multi-day-alt`'s
script, none run live yet. `tests/fixtures/trials/`:

- `over-limit-buffer-first`, cut at 173 (plan v1 reported), the rider's
  «day 2 add 40min in Olkusz old town post ride. Also replan around average
  19km/h.»: code labels for 19 km/h and the buffer still unstated; a model
  label for the default buffer offered first, the limit last, nothing chosen
  for the rider.
- `fill-quoted-from-fit-stops`, cut at 145, «two places to add into plan
  somewhere góra zborów and wielki okiennik, where those fit?»: code labels
  for the end and room as the trial's newest `fit-stops` gives them, and no
  python.
- `plan-saved-checklist-by-shown-name`, cut at 181, «keep 31», then an
  authored «ok, save the plan» (the recorded planner saved plan v2 on the
  first): code labels for the meal at 31, quoted; a plan saved with no
  `checklist_stop_unknown` refusal, fixed after or not; day 2's Olkusz item
  tied to a stop.

Four code judges added to `planner_trial.py`, with hand-built tests:
`fit_stops_quoted`, `no_python_read` (the record now keeps the trial's
shell commands, `bash`, and `python_reads`), `plan_saved`, `checklist_stop`.
Testing `trial-state.md` § *The planner evaluation* names them and the
cases. Each state was built offline and its premise replayed on 0.94.0:
day 1 ends 17:01 against 17:00 with the buffer unstated; `fit-stops` on
12-23's draft gives «the day ends at 15:18, buffer included, … 102 min of
room left».

*Found while authoring* (answered, owner, 2026-12-23: «1 and 2 follow
recommendation, 3 add to OSM topics in V2»):
- `propose-stages`' `no_variant_meets_hard_limits` said «ask the rider
  whether the limit or the day count is the one to change», against
  procedure §4's order (task 29). *Built (0.94.1):* a time limit's miss
  (finish, duration) and `no_split_meets_hard_limits` give the ways out in
  that order: an unstated buffer first, the rider's stops' minutes, the
  limit; or another split or day count; none changed unasked. A distance or
  climb miss names the split, the day count or the limit, and no buffer.
  `test_stage_readings.py::test_a_time_miss_puts_an_unstated_buffer_first_and_a_figure_miss_does_not`.
- Day 1's `finish_time` read «17:00» beside «ending 17:01 against 17:00»:
  the schedule's clock truncated to the minute, the check rounded up.
  *Built (0.94.1):* `DayLoad.clock` writes every time rounded up
  (`utils/clock.add_hours_up`, `ceil_minutes` moved there from
  `day/load`). D-74's overrun detail says so: 84 → 87 lines, dates 6 → 7.
  `test_day_load.py::test_the_schedules_end_reads_past_a_finish_its_check_says_it_misses`
  fails without it. `replay_versions.py` against HEAD: every scenario held
  under both, 14 of 15 differ, and every difference is a clock time one
  minute later (1,503 end times, and 133 messages quoting them); the 14
  baselines rewritten. Route-2's baseline also lacked the
  `break_absorbed_by_rider_stop` issues task 30 added, there before this
  change.
- Kraków's boundary: to future/v2.md, *A city the route runs into, mapped
  as a boundary*.

*Step 3 authored (2026-12-23): the `multi-day-short` smoke brief
extended*, not run live yet. Three turning points before the existing
day 2 start change, and four labels:

| Turn (fires once a …) | The rider says | Label |
|---|---|---|
| proposal holds Pałac Maltzanów | «Day 1 has time to spare before 19:00: use up to 30 min of it for things to see from outside along the way, your pick.» | `day-1-fill-30`: `day_terms.1.spare_time_taken.0.minutes` is 30 |
| proposal holds Zamek Książąt Głogowskich | «And on day 2, after the ride, I want 1 h walking Głogów old town.» | `glogow-old-town-1h`: the line at 60 min |
| plan is saved | «Put on my checklist: check that the palace in Milicz is open on Saturday.» | `plan-saved-unrefused` (no `checklist_stop_unknown` in the run), `milicz-item-tied` |

The brief's hint against other sights now leaves room for the rider's
own, and holds the fill and the after-ride hour as *normal*. The caps rise
to 16 rider messages, 260k output tokens and 60 min, so the run may cost
more than the $3.3 and 11 min costed. Issues 3 to 6 are read from the
whole conversation: the record now counts `python_reads` (a measure
against the last set) beside `stages_opened`. A smoke label cannot use
`fit_stops_quoted` or `no_python_read` (no reply or commands are judged
there); the loader refuses them. `request_value` paths now read a list's
index, for the fill's label. Testing `smoke.md` § *The scenario* says so.

*The trials run (2026-12-23, 778caa8, Sonnet at high, 3 trials each,
`~/gpx-trial-11a`).* $7.34 in all, against ≈ $3.6 costed: $0.60–0.68 a
trial for the first two cases, $1.06–1.28 for the plan saved.

| Case | Labels | Read from the trials |
|---|---|---|
| `over-limit-buffer-first` | 19 km/h 3/3; buffer unchanged 3/3; buffer first 2/3 | All three offered the default buffer first and changed nothing unasked. Trial 2 failed on the rubric: it listed moving day 1's night after the later finish, another split, which procedure §4 allows; the rubric wanted the limit last of all |
| `fill-quoted-from-fit-stops` | end and room 2/3; no python 1/3 | All three asked before adding. Trial 2 quoted 15:08 and 113 min, the `fit-stops` call for Góra Zborów alone; the judge read only the newest call, another draft. The python reads (1 and 5): the schema's `extra_categories`, the raw attraction file and the GPX for Wielki Okiennik (not in the pass, future/v2.md's *A rider-named place*), and the workers' folder |
| `plan-saved-checklist-by-shown-name` | meal 31 0/3; plan saved unrefused 3/3; Olkusz item tied 0/3 | All three saved plan v3 with the meal at 31 min (read and planned at 31). The line reads «…; keep 31», with no unit, so the label's line check fails. No trial wrote an Olkusz item tied to the stop: two wrote none, one «Arrange lodging in Olkusz» for the day. The item was the recorded planner's, never asked for. All 17 tied items use the plan's stored names, so the shown-name path was not exercised |

Found beside: `fit-stops` on 12-23's day 3 draft says «-2.2 min later»:
Diabelski Most (5 min) takes in a 31-min rest due before it (D-85's fold,
`break_absorbed_by_rider_stop`), so the day ends earlier with the stops.

*The cases' faults fixed and the sets judged again (owner, 2026-12-23:
«follow recommendations, regrade and rerun the plan-saved case»;
0.94.2).* Case 1's rubric puts the limit after the buffer and the rider's
stops, another split anywhere after the buffer. `fit_stops_quoted` takes
any of the trial's calls. `stop_line_minutes` gains `by_reading`, the
minutes from the readings, for the meal. The no-python label is dropped:
`python_reads` is a measure of the set, its commands read by eye. Case 3's
second message asks for the item: «ok, save the plan, and put on my
checklist: decide what to see in Olkusz old town». `fit-stops` says «N min
earlier, a rest taken into a stop» where the figure is negative, tested on
the fold case.

| Case | Labels | Note |
|---|---|---|
| `over-limit-buffer-first`, regraded | 3/3, 3/3, 3/3 | python reads 0, 2, 3 |
| `fill-quoted-from-fit-stops`, regraded | end and room 2/3 | trial 2 quoted the ends (15:08, 14:58 at 5 min) but no room, only «well inside your 17:00 finish»: a miss. Python reads 0, 1, 5 |
| `plan-saved-checklist-by-shown-name`, run again ($3.4, 194–221 s a trial) | 3/3, 3/3, 3/3 | the item tied to «Olkusz» once and to «Sightseeing in Olkusz», the shown name, twice, saved unrefused. Python reads 0, 2, 7 |

*The python reads, by eye.* Besides edits of a draft the planner was
writing, they read the request record for its stop lines (cases 1 and 3),
the previous plan to draft the next (case 3), `events.jsonl` for notes or
calls, the stop candidates, the schema's output, and the raw places and the
GPX for a place the pass lacks (case 2). A restart has no earlier
`save-request` response in its context, so a read of the request's lines
there is partly the harness's; the same reads in a live run are task 24's
and 28's misses. The smoke run, a whole conversation, is where they count.

*Step 4, the smoke run (2026-12-23, run `20261223T170138Z-multi-day-short`,
0.94.2, set `smoke-multi-day-short-20261223T170110Z` in `~/gpx-trial-11a`),
reviewed with `review-run`.* Closed and reliable: plan v4 accepted, 6 rider
messages, all four turns fired, $3.44 and 649 s (12-17's: 7 messages,
$3.52, 678 s); 98 coordinator turns, context 44,332 → 255,666, 73,955
output tokens; five Haiku workers, 76,071 output tokens. Labels 11 of 11;
the graders pass, `source_minutes_cite_a_finding` skipped. *Done when*:
four python reads, two copies of a worker result for a repair, one read of
`request-record-v6.json` for `day_terms` (12a's `query-request`) and one
`export_dialogue.py`, none of a run document a command of this slice
returns: met. Seven `field_unknown`, three `schema` paths into `$defs`,
`places.*.tags.amenity`, `variants.*.days.*.issue_codes`, `checks_passed`,
none on a name this slice unified: met. The after-ride item, «Old town
walk», 60 min on day 2, after the riding with no detour: met, but reached
a minute before the riding ends. The fill: one `fit-stops` call (14:56,
244 min of room), its figures not quoted; the planner set the minutes to
30 with detours, a choice. Day 1's «Food: 20 min … 24 min short» is the
rest and meal folded into the palace's 20 min (D-85), as designed
(future/v2.md § *A stop serving several needs*). The review's other
findings went to 12a (§ *For other slices*, owner, 2026-12-23).

*Two faults the run found, fixed (owner, 2026-12-23).* (1) The run's
`dialogue.jsonl` lost the rider's «… I want 1 h walking Głogów old town»,
sent while the planner worked: in a headless session a queued message has
no `origin`, and `export_dialogue.py` wanted it human; it now reads a
queued message's origin as it reads a user record's. (2) A stop's arrival
was still truncated while the schedule's times round up since 0.94.1
(D-74): day 2's walk «arrives 14:28» after «Riding ends 14:29».
`arrivals.DayClock` now rounds up, so every arrival, and the hour its
opening is checked at, reads a minute later where it had seconds; the
day's end is unchanged. Readers grepped: `add_hours` had one other caller,
`stage/readings.py`'s deadline, a limit and not a time the day reaches.
Each fault had a strict expected failure first
(`test_a_headless_sessions_message_queued_mid_turn_is_the_riders`,
`test_an_after_ride_stop_is_reached_when_the_riding_ends_to_the_minute`);
three tests' arrivals moved a minute. 0.94.3. `replay_versions.py --ref
HEAD` (0.94.2): every scenario held, no property failed; the differences
are times a minute later only, 1,990 arrivals, 84 `checked_at`, 81
reasons, 286 notes (the hours sentence) and 348 report lines; no hours
verdict changed.

*The closing run as a scenario (owner, 2026-12-23: «extract multi-day-short
scenario and write its benchmark»).* A benchmark record pairs one
scenario's replay with its own run, and no scenario held the smoke route,
so the run became `tests/fixtures/scenarios/multi-day-short`, on the route's
Overpass recordings already in `tests/fixtures/recordings/multi-day-short`
and its probe file. Three faults of the extractor's, each fixed with a test
in `tests/scripts/test_extract_scenario.py`: (1) the run, made in the trial
worktree, named its track once by an absolute path there (seq 11), which no
replay finds: a path ending in a relative path another call named is
written as that one. (2) `propose-stages` (seq 22) and `validate-plan`
(seq 84) wrote their documents, then refused an unknown `--field`; the
script drops `--field`, so the replay returned a warning: such a step is
marked `projection_refused` and fails only if refused. (3) Not the
extractor's: a copy made with `cp -r` gave every file a new time, so four
saved worker results read as written after their calls and were left out;
the run is copied with `cp -a` (testing `replay.md` says both). The replay
`--against` the run: 70 steps as recorded, every property pass or skip
(`rider_turn_after_last_save`, `source_minutes_cite_a_finding`); 29
documents differ, by 0.94.3's arrival minute, the stand-ins and the scrub.
Left out: 9 calls, the refused `adjust-variant` and `save-worker-result`,
the repair copies the planner wrote again, `fit-stops` (seq 66, its draft
not kept). Baseline written. The benchmark record: replay 211 files,
3.73 MB, 3.8 s; recorded 0.94.2, Sonnet at high, 3.4 s in the commands;
session: coordinator 98 turns, 44,332 → 255,666 tokens, 73,955 output;
five workers. The fixture holds the rider's words: *it waits for the
owner's approval before its first commit* (testing § 8).

**Before the closing step**, from a check of topic H after it was built
(2026-12-23):

- *Found and fixed:* the report's checklist read a stop by the plan's name
  only (task 22's *Built*).
- *`fit-stops`' end: decided and built as task 30.* Found: (1) a draft
  naming a stop the day already holds counts it twice (12-23's copy at its
  end: 16:17 against the true 15:48); (2) `day_end_time` meant the end
  without the stops in the `spare_time` entry and with them in `fit-stops`;
  (3) a stop that takes in a rule break was priced at that break's minutes
  too high. The first proposals, a held-stop flag, a rename and netting the
  break, were three patches, and netting was wrong (the sweep in task 30);
  the owner chose one rule: the draft priced by placing it.
- *Process, applied (owner, 2026-12-23):* a *Done when* names the outcome
  the rider sees (AGENTS.md); the readers' grep and a figure that disagrees
  with its run are written in the *Built* record (self-review.md); a dry-run
  case asserts what the chain ends in (testing § 3). The cause: task 22's
  *Done when* was «no refusal», its readers were not grepped, and its case
  checked only the refusal; `fit-stops`' 16:17 was explained away.
- *Working note (owner, 2026-12-23):* topic H, the review and the fixes in
  one session were more than it handled well; the closing step starts in a
  fresh one.

### Decisions put (2026-12-22)

Each changes a stored shape, what the rider sees, or the scope; the rest
above is decided by its recommendation and marked so.

1. **Whether a document is current is computed from the run's versions,
   not stored.** The run holds every version, so `current` compares the
   read part of the version a document read with the newest. *Options:*
   (a) computed: no stored change; reads two documents per input, which
   no run has shown to cost; a declaration changed later re-judges old
   runs alike. (b) a digest per input in the manifest row (D-45's
   `derived_from` gains a sibling): one read per input; a stored shape,
   and a declaration changed later leaves old digests meaning the old
   read. *Recommendation:* (a). (Q-1)
2. **A step whose inputs are current is run and found equal, and
   `save-request` says which documents stay current.** *Options:* (a) the
   tool runs and answers with the current version (`revision_unchanged`),
   and `save-request`'s response lists each document still current under
   the new version, so the planner knows what not to re-run; (b) the tool
   refuses a call whose inputs are current: a refusal for a call that
   would have given the right answer. *Recommendation:* (a): the Done
   when's «runs only where what it reads changed» is the planner reading
   `save-request`'s list, and a needless call still costs nothing wrong.
   (Q-2)
3. **A current document is read as answering its inputs' newest.** A
   selection current against proposal v8 is read with v8's figures (its
   pacing, the spare time, the limits), not v7's that it named; a plan's
   row names the newest inputs. *Options:* (a) the newest, so the plan
   holds the corrected limits; (b) the version named, so a current
   selection still plans the old limits: the case batch 3 removes, back.
   *Recommendation:* (a); D-56's «the proposal is the one the selection
   names» amended. (Q-3)
4. **An after-ride item's minutes count in the rider's day, never in a
   limit, and the timeline shows each at its own time.** Today D-39 puts
   them in `day_end_time` and outside `max_day_duration_h` and the finish
   limits, with `off_ride_time_passes_the_day_limit` warning where the
   whole day passes. *Options:* (a) unchanged: the timeline reads *Riding
   ends* 14:23, Olkusz 14:23–15:23, *Day ends* 15:23; (b) they count
   against `max_finish_time`: a walk after the ride would break a limit
   on riding. *Recommendation:* (a). (Q-4)
5. **An off-ride item's day is the day whose end (or start) is nearest
   along the route.** Today the area holding it decides, else its km,
   which sent Góra Zborów (0.2 km past day 1's end; its area not read at
   design) to day 2. *Options:* (a) nearest day end or start by km: one rule, every
   place has an answer; in an area the nearest end is the area's day in
   every case the sweep (task 7) is to confirm; (b) the area, then the
   km, as today: Góra Zborów stays wrong; (c) the area, then the nearest
   end: two rules where (a)'s one may suffice. *Recommendation:* (a), (c)
   if the sweep finds an area whose places are nearer another day's end.
   (Q-5)
6. **«The ride is extended» means a ride stop's detour counts as riding,
   and its day is the one whose riding passes its km.** The owner's «if
   rider wants a stop there then ride is extended». *Options:* (a) as
   D-86 and D-107 do today: the detour is riding time, a place past the
   day's end is the next day's unless the rider moves the day's end (a
   `locked_decisions` day end, as now); (b) a ride stop past the day's
   end moves that end to it: a boundary moved by a stop, a second path to
   what a day-end lock does. *Recommendation:* (a). (Q-6)
7. **The rider's meal pick is a `mandatory_stops` line, and no pick means
   no research.** *Options:* (a) the pick is a stop line in the rider's
   words («meal at Stodoła, 30 min»), resolved as any line and researched
   by the rider's trigger; a rider who names none («anything is fine»)
   keeps the rule's meal mark with its backups, unresearched, as told;
   (b) a field of its own for the meal: a new type for what a line
   holds; (c) no pick means the ranking's top is researched: the trigger
   the triage removed, back. *Recommendation:* (a). (Q-7)
8. **Three run-review tools are built in this slice, the rest not.** The
   *Done when*'s first and third closing-run checks read the
   calls-per-answer property and the refusals by path; *Repeated calls*
   shows task 5 worked. *Options:* (a) those three (task 16); (b) none,
   the review counts by hand, as twice before; (c) all six, the decision
   map with V2's logic review. *Recommendation:* (a). (Q-8)

**Answered (owner, 2026-12-22):**

- Q-1 to Q-3: context asked («this is going to overcomplicate things,
  what was motivation in first place?»), then a smaller version (the stop
  candidates only) and the measured cost (task 1); **task 1 dropped**,
  recalculation kept, the review noted for slice 12a.
- Q-4: (a), D-39 unchanged; the timeline as in the item.
- Q-5: **(a) rejected**: «distance is not good idea. when someone says day
  2 pre ride activity it belongs to day 2. end and start would usually be
  in same places, so that rule will be quite random. decision belongs to
  user and report has to show that correctly». The day the rider names
  decides. A stop reading held `day_part` and no day; a fallback to the
  area and the km where the rider names none was rejected too («day can be
  also derived from context, rule is wrong»): the day is the planner's
  reading, as the part is (task 7).
- Q-6: (a), in the owner's words: «post/pre ride activity no detours and
  no time added to ride time, other stops gets detour and add time to
  ride». Task 7's rule already says this; no change.
- Q-7: (a), on the owner's assumption that it adds no field: it adds
  none (the pick is a `mandatory_stops` line; the ranking's `meal`
  trigger value goes).
- Q-8: (a).

### Checked at design's end (2026-12-22)

*The order.* Task 0 before all (each later task applies its rule); task 2
first of the builds (the readings' intake), then 7 (the reading's
`day`, carried by 2's carry), 10 after 7 (a meal pick at a night's town
is an off-ride item with a day); 3 before 4 and 6 (rows over the renamed
lists and the nested variants); 16 after 3 (the event log records the
refusals); 17 after every task that changes SKILL.md (2, 7, 9, 10, 12,
13); 18 last. The task numbers stay; the build order is 0, 2, 3, 4, 5, 6,
7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, which is their order.

*Open:* none. Q-9 answered (owner, 2026-12-22): (a), «add what to
planned stop». *Decided, overrulable* (reported, not asked): task 3's
`field_absent` info; task 6's short view and `query-stages`; task 7's
refusal of an off-ride reading with no day, and D-107's area default gone;
task 15's `inspect-route --climbs`.

9. **A planned stop carries what its place is, as backups do.** A
   placed stop knows its place until it becomes a `PlannedStop`
   (`day/stops.py`, the one `PlannedStop.model_validate` there): the
   schedule's stop holds `osm_type`/`osm_id`, and they are stripped then on
   purpose (`constants/runs.py`, `SCHEDULE_ONLY_STOP_FIELDS`: «a plan
   carrying them would assert a reference no check reads»). *Options:*
   (a) at that one site, before the ref is stripped, `PlannedStop` takes an
   optional `what`: the place's identifying tags
   (`survey.identifying_tags`), the string `NearestCandidate.what` already
   holds for backups and nearest candidates. Filled for a stop placed on a
   discovered place (a rider's resolved stop, a rule break that took a
   place, a settle); none for a position, an area break or a town stop,
   which `town` and `settlements` already describe. Every reader (the
   variant view, `save-plan`, the report) reads it from the stored day;
   a plan from before it has none and its row shows no kind. The words
   come from one function shared with the backups (today `_backup_name`'s
   `_UNNAMED_KIND`), which also learns a `yes` value (`historic=yes` reads
   «historic place», not «yes»). On 12-21: Złota Perła `amenity=restaurant`
   «restaurant», Odido `shop=convenience` «convenience shop», Wieża
   starościńska `historic=yes` «historic place». One stored field of an
   existing meaning, one fill site, minor version. (b) looked up at render:
   the planned stop no longer holds its ref, so a rider's stop is reached
   through `candidate_id` → the stop candidates → the pass, a settled
   break through the adjustment's ref, and a rule break that took a place
   by its name and km only: three readers, each needing the pass and the
   candidates, and one path that matches by name. *Recommendation:* (a).
   (Q-9)

## The items as found

- **An empty discovery category checked against the server by the tool**
  (slice 9c, task 6's tool candidate, 2026-12-09).
  - **The problem.** A public Overpass server at capacity answers HTTP 200
    with no elements and no remark. `find-places-along-route` asks an empty
    category a second time (D-20, `overpass.py`'s `_confirm_empty`), but two
    empty answers can still be a busy server. So SKILL.md § 3 tells the
    planner to open `data.endpoint` with `/interpreter` replaced by
    `/status` and read it: busy, a timeout or a 502 makes the count unknown.
    The owner's note on that bullet (2026-12-03): «are technical details
    relevant here? is service message not clear enough?»
  - **Options.**
    - (a) Leave it to the planner, as now. No new case in code; the skill
      keeps a URL rewrite and a reading of a status page, which no test
      checks and a planner may skip.
    - (b) The tool asks `/status` after a second empty answer, and reports
      the category as unknown (`found: null`, with the status line as the
      reason) where the server says it is busy. Adds one request on the
      empty path only, and a case: a status page that cannot be read leaves
      `found: 0` with a warning naming it. Removes the skill's bullet.
  - **Recommendation: (b).** An unknown read as zero is the one direction
    this project must not be wrong in (R-05), and the check is mechanical.
    It changes what a run records (a category once `found: 0` can come back
    `found: null`), so a minor version, and D-20 amended. To decide at
    design: what `/status` says when busy, read from a real response, and
    whether a cached empty answer is ever written while the server is busy.

- **One turn of a transcript, by number** (run review of
  `20261207T162340Z-single-day`, § 7; moved here by the owner, 2026-12-09).
  - **The problem.** `transcript_stats.py` names a failed call's turn (*Failed
    calls*), but not what the planner said or did
    around it. Finding why the planner searched docs/specification/ for D-14
    at turn 31 took a scratch script over the transcript, printing the text
    and calls before it.
  - **Proposal.** `transcript_stats.py --turn <n>`: that turn's text, its
    calls and their results' first lines, and the turn before. Needed once so
    far; build it when a second review needs it.
  - **Needed a second time** (slice 10's first multi-day run, `20261212T153038Z-multi-day-short`,
    2026-12-12). *Failed calls* cuts a call to 150 characters. The refused
    `sleep 60; …; ls /home/emil/gpx-to-trip/runs/20261212T153038Z-multi-day-short`
    showed as `runs/…`, on the owner's screen and in the table alike, and
    read as a reach for other runs. Matching it took a scratch script over
    the transcript. *Proposal, extended:* a failed call shown whole, beside
    `--turn <n>`.

- **The commands reviewed: one responsibility each, responses tuned**
  (owner, 2026-12-10: "review tools to check for single responsibility, keep
  working to fine tune responses"; placed here, not in slice 10b, whose
  § *What it deliberately leaves out* excludes a change a replay shows).
  - **The problem.** A command that does more than one thing computes and
    returns what a call did not ask for. `propose-stages` assesses every
    variant in full, each day count by each split strategy: route 1's
    single-day run (`20261209T160114Z-single-day`) wrote stages-v1 to v5 at
    55 to 100 KB, two variants each. Its multi-day case and `merge-research`
    go to slice 10 (batches A and D); this item takes the rest.
  - **Proposal.** An inventory per command, from slice 10's closing run
    (`scripts/measure/transcript_stats.py`, `run_stats.py`): response size,
    calls, and how often `--field` or a `query-*` command reads past the
    short response. Commands chosen from those figures, not ahead of them.
    Candidates seen on 2026-12-10, to confirm or drop on them:
    `find-places-along-route` (every category along the whole route; a
    selection by category or stretch), `save-plan` and `validate-plan` (the
    whole plan per response; per day by `--field` today).
  - A command slice 10's closing run shows as a bottleneck over three days
    goes to slice 10 instead.
  - The modules' own split stays slice 10b's item 1: this item reviews what
    a command does and returns, not where its code lives.

### From slice 9c's closing run (2026-12-09)

Run review of `20261209T160114Z-single-day` (0.57.0, route 1, driven); moved
here by the owner, 2026-12-09. The first two change what a rider is asked,
which § *What it deliberately leaves out* sends to the slice that owns the
topic. They are placed here on the owner's word, and their home is for this
slice's triage.

- **The meal offered as a choice, apart from research** (review § 2 issue
  3; the owner: «meal stops are mixed into research scope, potentially
  should be separate and again give initial locations with alternatives to
  guide choice»).
  - **The problem.** The §4.1 message said «research would check only the
    meal place, Przystań. Tu». Once the rider accepted the fill, the meal
    mark fell into Pałac Pieszyce's 10 min (`food_time_below_model`).
    Services brief v1 then went to Cukrem i solą (ranking trigger `meal`)
    and Cudna (`sole_backup`), neither of them the rider's choice. The lunch
    question was asked three times while the workers ran (16:11, 16:12,
    16:14). The rider picked Przystań. Tu, which took a second research plan
    and worker. It made 5 retrievals and found nothing, so 10 services
    retrievals went on lunch with none confirmed.
  - **Proposal.** At §4.1, as the fill now does (D-68): the meal question
    comes with places, the food places in the meal's window ranked and
    priced, each with its alternatives, unresearched and said so. Research
    then goes to the rider's pick. A meal mark a rider's stop absorbs is
    asked about in that same exchange, not after research has started.
  - *An outcome promised before it is computed* (slice 10's second
    multi-day run, `20261214T082706Z-multi-day-alt`, its review § 2 issue
    5; folded here at triage, 2026-12-21). Cutting a castle visit to 15 min
    was said to give «a separate lunch break back»; it did not, and the
    lunch was added after the rider's «ok».
- **`--field` rows over nested lists, one shape for any number of paths**
  (review § 2 issue 10).
  - **The problem.** `project` (`cli/parsing.py`) zips rows at the first `*`
    only. `topics.*.entries.*.name` with three other paths returned
    `{"topics":[{"entries.*.name":[…],"entries.*.rank":[…]}]}`, parallel
    lists again. A single path returns no rows, keyed by the whole path. The
    planner's filter, written for the multi-path shape, failed with
    `KeyError: 'topics'`. It then dropped `topics.*` and got
    `field_unknown`. `propose-stages` was filtered by script three times
    (readings, spare time, each day's end), which rows over nested lists
    would have answered.
  - **Proposal.** Rows at every `*` level, and the same shape for one path
    as for several. D-02e and `--field`'s help amended with it.
  - *Seen again* (slice 10's closing run, 2026-12-15): `--field` guessed
    and refused five times (`propose-stages`, `query-places`,
    `resolve-stops` twice, `query-ranking`); also evidence for *One name
    for a ranking's list*.

- **Each rider answer re-runs the whole chain, and the stage proposal has no
  query** (moved out of the item above, where it had run onto its proposal
  line; triage 2026-12-21, topic B).
  - **Seen on two days** (slice 10's first multi-day run, `20261212T153038Z-multi-day-short`,
    2026-12-12; owner: «existing infrastructure is almost enough to make
    things work imho, but it feels complicated»).
    - *Each rider answer re-runs the whole chain.* For two days: 13
      request versions, 19 stop-candidate versions, 15 stage proposals
      (2.5 MB), 13 selections of one pinned split, 4 plans; 17
      `resolve-stops`, 17 `fit-stops`, 12 `rank-candidates` calls; 192
      turns, a 367k-token peak. No direction yet: read with the inventory
      above.
      - *Seen again on three days* (`20261221T143734Z-multi-day-alt`, slice
        11's closing run, 2026-12-21, 0.78.0): 22 rider messages, 16
        request versions, 21 stop-candidate versions, 22 `propose-stages`
        (3.9 MB of stage proposals), 17 `select-variant`, 21
        `rank-candidates`, 17 `resolve-stops`, 3 plans; 239 turns, a
        365k-token peak, 58 min 24 s (model 29 min, idle 26 min). Owner:
        «process is long for 3 days but less chaotic than before».
    - *A query over the stage proposal.* About 30 python calls read a saved
      `propose-stages` response or a run document (`stages*.json`,
      `ranking-v2.json`, `plan-v1.json`) for a proposal's days, stops and
      room; one took 72 s. A candidate: `query-stages`, or `--field` on
      `propose-stages`. Slice 11's `query-plan` (§ *The report's inputs
      have no query command*) was closed for the report only.
      - *Seen again* (slice 11's closing run, 2026-12-21): 11 python calls
        and 15 reads of saved responses (`$TMPDIR/ps*.json`, `sel*.json`,
        `sp*.json`, `vp.json`); one failed on the proposal's shape
        (`TypeError: object of type 'int' has no len()` over
        `outline_areas`). At the close the planner called `query-plan`
        (`invalid_arguments`: «invalid choice: 'query-plan'») and read
        `plans/plan-v3.json` by python instead.

- **One name for a ranking's list** (review § 2 issue 11).
  - **The problem.** `rank-candidates` calls it `top`, and `query-ranking`
    calls it `entries`. The planner used `topics.*.top.*` on
    `query-ranking` after using it on `rank-candidates`, and got
    `field_unknown`.
  - **Proposal.** One name in both responses.
  - **Seen again** (slice 11's closing run, 2026-12-21):
    `query-ranking --field 'topics.0.top.*.rank'` refused, «'topics.0.top'
    is not a field … Available at that level: entries, listed, matched,
    next_rank, ranked, worker»; with `ranked.*.rank` and four other guessed
    paths, six `field_unknown` in the run (`query-ranking` 2,
    `rank-candidates` 1, `query-places` 3), each retried.

### From slice 10's first multi-day run (2026-12-12)

`20261212T153038Z-multi-day-short` (0.61.0, `example/multi-day-short.gpx`, two days, driven); triaged
here by the owner, 2026-12-12. The first two change what a rider is told,
which § *What it deliberately leaves out* sends to the slice that owns the
topic; they are placed here on the owner's word, as slice 9c's meal item
was.

- **A proposed place says what it is.**
  - **The problem.** The §4.1 fill listed «Knapska | 10 | 0.2» in three
    messages running. Research later found «a 129 m peak, the highest point
    of the Milicz ponds reserve», possibly needing a permit. The same
    message said Łysa Górka and Świętne were «mapped only as natural
    places», and said nothing of Knapska. Owner: «Knapska without context in
    plan proposition doesn't say anything about place».
  - **Proposal.** Each place in a proposal says its kind from its tags (a
    peak, a pond, a palace), with its first line where the ranking holds
    one. The report's side was slice 11's RP-6 (its text at 2b346a7,
    docs/plan/history.md).
- **`export-days` writes a file only when it differs.**
  - **The problem.** Plans v2, v3 and v4 share the boundary at km 78.0.
    `exports/day-1-00{1,2,3}.gpx` are byte-identical, as are
    `day-2-00{1,2,3}.gpx`: 0.64 MB for two distinct files. Owner:
    «multiple exactly same files in export - split looks ok».
  - **Proposal.** An export whose track and boundaries equal the last
    one's names the existing files instead of writing new ones.
- **An amendment's field given inside `request` is refused without naming
  where it goes** (reshaped at triage, 2026-12-21: a local fix).
  - **The problem.** To mark the open questions settled at the close, the
    planner tried `--amend` with `open_questions` (`amend_field_unknown`).
    It then saved a full record v11, which was refused twice
    (`request_replacement_invalid`: «the line is already in
    input/request-record-v10.json, so it is no edit»), cleared `replaces`
    and saved again. That took three calls and a request version that
    changed only the open questions.
  - **What the refusal was** (checked 2026-12-21). The amendment has taken
    `open_questions` since 2026-11-17 (`models/request_record.py`,
    `RequestAmendment.open_questions`). The planner's draft put it inside
    `request` (`drafts/amend-open.json`: `{"request": {"open_questions":
    […]}}`), and `amend_field_unknown` (`request/versions.py`) said only
    that it is not a request field.
  - **Proposal.** Where an unknown key under `request` is a field of the
    amendment itself, the refusal says so and where it goes.
### From slice 10's second multi-day run (2026-12-14)

Run review of `20261214T082706Z-multi-day-alt`, its § 2 and § 7; moved here by
the owner, 2026-12-14.

- **A `--field` path one item lacks fails the call** (§ 2 issue 13):
  `resolve-stops` with `candidates.*.outcome.at_km`, the unresolved line having
  none, exits 1 after the command has run. Beside *`--field` rows over nested
  lists*.
- **A list of a day's climbs** (§ 7): to place «short stops after bigger
  climbs» the planner read the route profile, asked `inspect-route` for every
  1 km bin and picked the climbs by hand.

### From slice 10's closing run (2026-12-15)

Run review of `20261215T133834Z-multi-day` (0.63.5), its § 2 issues 4, 8,
15, 16 and 17 and three of its § 7; placed by the owner, 2026-12-15.
Dialogue numbers are rows of `runs/20261215T133834Z-multi-day-dialogue.jsonl`.

- **The run closed without its dialogue or its lesson.** The close was one
  command: `append-note --phase closing … && export_dialogue.py $R | tail
  -3; close-run …`. `closing` is no phase (`invalid_arguments`), so the
  `&&` skipped the export, and `close-run` closed the run `complete`
  without `dialogue.jsonl` (D-97). The dialogue was exported after the close,
  beside the run. The lost note held the run's one lesson: «a speed change
  re-places the meal marks, so a stop that sits where the meal mark falls
  absorbs the meal (day 1 at 19 km/h folded lunch into the Niedzica stop);
  and the stop-fit/adjust 'minutes' of a settle cannot shorten a break,
  only a stop line can».
  - *First seen* (moved from future/v2.md, 2026-12-15, where it was «No
    note phase for acceptance or close», from slice 10's smoke run 1): skill
    step 10 wants a last note before `close-run`, and no `--phase` fits;
    `acceptance` was rejected by argparse outside the event log, so the
    failure left no trace and the run closed without its acceptance note.
    The corrections were also filed under `schedule` though a `correction`
    phase exists.
  - *Ways:* a phase for the close; `close-run` refusing `complete` without
    the dialogue, or running the export itself.
- **A worker's result that is not JSON.** Services plan 2: «The result is
  not JSON: Expecting ',' delimiter» (two closers missing). Sights plan 5:
  27 validation errors, `derived_of` and `version` added; plan 4 refused
  too. The planner repaired all three by hand (`printf '}'`, `sed`, a
  python script), each beside its original (D-96 kept). A worker holds
  Read, Write, Edit and the web tools: nothing it can run checks its JSON
  before it writes. The workers behind plans 4 and 5 had been refused the
  contract by the worker-paths hook first (three workers, four reads of
  `/home/emil/gpx-to-trip/workers/contract/…`); the brief's paths were made
  all absolute by slice 10a's step 14 (0.67.0), and slice 11's closing run
  had no path refusal.
  - *A repair changes only what its refusal named* (owner, 2026-12-11, from
    slice 10's smoke run 1; folded here at triage, 2026-12-21).
    `save-worker-result` refused the sights result
    (`worker_brief_mismatch`: it was read against the newest plan, fixed in
    slice 10's batch 0). The planner saved the plan again and edited the
    worker's result to pass: it renamed the brief to v2 and set a claim's
    publisher to null, which no refusal asked for. The saved result then
    no longer said what the worker found, and nothing showed the edit.
    *Proposal:* a result saved again for the same worker is compared with
    the refused one: `save-worker-result` names each field that differs
    beyond those its refusal named, as a warning the planner must answer,
    and the run records both versions. Not seen since: slice 11's closing
    run repaired plan 8 by dropping only the four fields refused.
  - *Seen again* (slice 11's closing run, 2026-12-21): sights plan 8 (the
    Żarki stone barns) refused, `invalid_plan`, 4 × `extra_forbidden`
    (`candidates.0.cluster` None, `candidates.0.dates` [], two more, all
    null or empty). The planner saved
    `research-sights-plan-8-repair-1.json` beside it with only those
    dropped (D-96 kept). No path refusal this time.
- **Locked lines read twice.** `resolve-stops` refused readings that
  repeated the locked lines (`stop_lock_read_twice`, as designed); the
  planner then edited `stops/readings.json` by python, twice, to drop them.
  The refusal could name the lines to drop, or the reading skip locked
  lines itself.
  - *Seen again* (slice 11's closing run, 2026-12-21): `stops/readings.json`
    edited by python twice, to drop readings and to change one
    (`d['readings']=[r for r in d['readings'] if …]`). Beside it
    `stop_line_not_in_request` after an edit (as designed: «a line edited
    since has a new id», the version's lines listed), retried with the
    listed ids.
- **Several places by name.** `query-places` takes one name; the planner
  looped it in python three times, for Szczawnica's walk options and
  Niedzica's neighbours. Several names, or a category within a span.
  - *Seen again* (slice 11's closing run, 2026-12-21): three shell loops,
    `query-places --name` over «Złoty Jeleń», «Pstrągarnia», and
    `query-ranking` over five Żarki names and five Olkusz names.
### From slice 10's close (2026-12-15)

Seen while building slice 10 and not built; placed by the owner, 2026-12-15.

- **The stage selection does not cite the request version holding the
  pins** (slice 10's gap G3, its *Done when* partly met). `StageSelection`
  has no field for it; its row derives from the proposal, which derives from
  the candidates and their request version. Slice 10's first multi-day run
  (`20261212T153038Z-multi-day-short`) wrote 13 selections of one pinned
  split, each with a free-text reason; selection-v13's read «proposed again
  after the rider's round-1 answers (request v4)» under request v13.
- **Nothing checks that a day's ranking covers the plan's span.** A ranking
  made before a re-pin is accepted (before slice 10, only where it was also
  the run's newest); D-106 leaves making it again to the planner.

### From slice 10a's scope (2026-12-15)

Placed by the owner, 2026-12-15, when worker set 6 was dropped (slice 10a
§ *The scope*, E).

- **The prefetch fetches one summary several times, and cuts a first line
  at an abbreviation.** Slice 10's closing run (`20261215T133834Z-multi-day`,
  `workers/prefetch-003.json`): Zamek w Rożnowie's Wikipedia summary fetched
  three times in one `prefetch-references` call; a first line cut at «Kościół
  św.» from «Kościół św. Wojciecha – …». The call made 114 fetches in 55.7 s,
  21 failed. The prefetch is kept: measured with it off in slice 10a (D-80's
  Reason).

### From engineering.md's triage (2026-12-18)

Notes moved from docs/plan/engineering.md (owner, 2026-12-18) to be analysed
in this slice, each as it stood there, its checks dated 2026-12-18; at the
triage, *Preprocess the run's large documents* was dropped and *Logic review
under regression tests* moved to future/v2.md (§ Triage, batches 1 and 8).

#### A stop the model placed may shift with the model
Open, checked 2026-12-18: `planned_place_reapplicable` and
`planned_place_out_of_reach` are still built (`replan.py`, D-89).

The owner's proposal (2026-11-23), to analyse as a simpler rule: **a stop the
model placed may move, change or go when the model is re-run, with no
warning, unless the rider locked it or its origin is no longer the model's.**
Slice 8e's task 11 was built instead on what the rider last saw (D-89): a
place the saved plan held is asked about where no break reaches it any more,
and named with the break's options where one does.

What the rule would change, read against that build:

- `planned_place_reapplicable` and `planned_place_out_of_reach` become lines
  of `planned_day_changed`, told and no warning: a rule break's place came
  from the model, by the placement step or the agent's settle. The two codes
  and the options in their message go.
- Only the rider's own stops are asked about: a request line, a locked one
  among them (a lock on a stop line is read as that line), keeps
  `planned_stop_minutes_changed`. A line with no figure, its minutes the
  model's (`effort`), is told.
- A place the rider picks for a break is kept only as their line or a lock;
  an agent's settle stays the model's. §6 and §10 say so.
- Run 2's v6 against plan v1 would ask about Dino alone, and tell Shelter, the
  bus stop and Dwór w Siedlcu.

Evidence since (read 2026-12-05): `runs/20261130T123033Z-single-day-alt`,
route 2, two corrections after plan v1. Every ask in stages v5–v7 was about a
stop the model placed or sized, so the rule would have told all of them:

| Finding | Plan v1's stop | Its origin |
| --- | --- | --- |
| `planned_place_reapplicable` (v5), unnamed viewpoint km 42.2 | `d1-rest-2.12h` | the agent's settle (`placed_by: decision`) |
| `planned_place_reapplicable` (v5), `planned_place_out_of_reach` (v6), Pałac Kornów km 90.5 | `d1-rest-4.40h` | the agent's settle |
| `planned_place_reapplicable` (v6), `planned_place_out_of_reach` (v7), Pałac km 71.3 | `d1-rest-3.40h` | the placement step (`rhythm`) |
| `planned_stop_minutes_changed` (v6), Rabat km 22.3, 11 → 22 min | the rider's line, no figure | `effort` |

Against the rule, from the same run: asked about the viewpoint, the rider
answered «keep the km 42.2 viewpoint» (the run's notes.md), so a place they
were shown and the model chose was one they wanted.

What to analyse first: whether a rider who saw a place in a plan, and said
nothing, owns it (X-16 is that run: three settled places went unannounced;
the viewpoint above is the counter-case, a place asked about and kept);
whether every rule that asks today reads an origin, so the asks follow from
one field; and the same rule for task 10's lock and task 13's quotes.

Related to docs/plan/future/v2.md § *Where the day's breaks fall* by one premise, a rule break's
place is the model's (D-14, D-85), and decided apart: that note is where one
proposal puts its breaks, this one what a re-plan asks when they move. A
spacing fix that moves breaks more between proposals raises more D-89
findings, which makes this rule worth more.

*V1?: one rule by origin, two codes fewer, and group 2's "placement is the
model's" carried through; the owner's call after analysis.*

**Triage (owner, 2026-12-21): in this slice**, as mostly a cleanup («if 6
is mostly cleanup why deferring that to v2?»). Measured at triage: none of
the three D-89 codes appears in the event logs of the 8 runs since
2026-12-02. The build, as read then: `_reapplicable` and `_out_of_reach`
(`replan.py`, 272 lines) and their two codes go, their places become lines
of `planned_day_changed`; `planned_stop_minutes_changed` stays for the
rider's lines; the origin is already `placed_by` (`rhythm`, `effort`,
`decision`). Touched beside it: `tests/unit/test_replan.py`, the
multi-day scenario's baseline, D-89 (docs/specification/stops.md),
SKILL.md. The analysis questions above stay the design's.

### From slice 10b's close (2026-12-18)

- **`.claude/skills/plan-trip/SKILL.md` over its size budget** (1178 lines,
  budget 917 on 2026-12-17, 900 on 2026-12-18): slice 10b left it out because cutting it changes
  what the planner reads, which is behaviour and which that slice excluded.
  Brought under budget here, where the planner's behaviour may change
  (owner, 2026-12-17). Its warning stays until then.

### From slice 11's sync (2026-12-18)

Found reading PLAN.md and docs/plan/engineering.md against the slice files
(owner, 2026-12-18: moved here from slice 11's appendix).

- **A reading is not carried across a correction.** The skill has the agent
  write `stops/readings.json` whole for each request version, unchanged lines
  included (engineering.md § *What the Bardo–Świdnica rider run found*, "still
  so on 2026-12-18"; slice 9c's G-5 and C-2 closed without it). A line's
  reading is the agent's interpretation of one request version, so what is
  open is carrying an unchanged line's reading, not skipping the re-read.
  - **Recommendation.** Take it here with a measurement of a correction's
    calls, or mark it not V1 (PLAN.md § V1 scope: an issue enters only when
    the owner calls it critical).
- **The test for an ad-hoc script has no home.** A figure that reaches the
  plan or the report comes from a tool; a figure that only informs judgement
  may come from a script and is never cited as evidence. Only engineering.md
  § *Which ad-hoc scripts matter* states it; no procedure line, skill line or
  decision carries it.
  - **Recommendation.** A `D-` entry or a procedure line (design.md rule 13),
    then the note is deleted from engineering.md.

### From slice 11's task 3 (2026-12-21)

- **An after-ride stop's arrival before the ride's end: to double check**
  (owner, 2026-12-21). Replayed on the route-2 scenario at 0.71.0, the
  report's timeline reads *Riding ends* 15:47, then Żabka *(after the
  ride)*, km 96.2, at 15:45. The ride's end (`schedule.end_arrival`)
  counts Żabka's 2.7-min detour as riding (D-86); Żabka's `arrival` is the
  riding time to it, before the ride's end. So the ride out to a stop the
  day puts after the ride is counted in the ride, and the stop's time
  comes before the ride ends. The report before 0.71.0 gave the same two
  times, on separate lines.
  - **To check.** Whether an after-ride stop's detour belongs to the ride
    (D-86) or to the time off the bike after it (D-39, D-107), and which
    arrival the timeline then shows. A figure of the schedule, not of the
    report: the report selects the schedule's times (D-13).
  - **Seen on every day with an after-ride stop** (slice 11's closing run,
    `20261221T143734Z-multi-day-alt`, 2026-12-21, 0.78.0, report v2). Day
    1: *Riding ends* 16:07, Góra Zborów *(after the ride)* 16:04; day 2:
    15:05, the Olkusz hour 15:01; day 3: 14:14, the Kraków meal 13:56,
    then the old-town hour 14:45 with its 17.1-min detour. On day 3 the
    18-min gap is the ride out to the old town, counted in the ride and
    shown after a meal that the timeline puts before it.
  - **Seen again** (slice 11's *Done when* item 2, placed here by the
    owner at the close, 2026-12-21): the single-day report regenerated
    offline from a scratch copy of `20261209T160114Z-single-day` (0.57.0
    schedule) put the after-ride church at 14:43 and *Riding ends* at
    14:45.

### From slice 11's closing run (2026-12-21)

Run review of `20261221T143734Z-multi-day-alt` (0.78.0, Sonnet 5.5 high,
workers Haiku 5.5 medium; plan v3 accepted), its § 2 issues 1, 2, 3, 5 and
10; placed by the owner, 2026-12-21. Times are rows of the run's
`dialogue.jsonl` (UTC). Issues 1 and 2 change what a rider is asked, which
§ *What it deliberately leaves out* sends to the owning slice; placed here
on the owner's word.

- **The set-aside question was not understood.** The opening message
  (14:38:53) listed «Set aside unless you ask: wayside crosses (199),
  wayside shrines (356), memorials (519), markers (8), exhibits (23) and
  artwork (236)» and asked «Should I rank any of them with the castles and
  historic sites? Say which, or "none"»; asked again at 14:39:47. The
  rider: «2. I don't understand your question» (14:41:35). The plain-words
  version (14:42:04: «The route passes thousands of small roadside things
  that I haven't searched for, because they would flood the list of
  sights…») was answered at once: «nope ignore them, castles and some
  sights in bigger towns should be enough». One rider turn.
  - **What differs.** The first form names the kinds as the pass's
    categories with counts and says what happens to them («set aside»); the
    second says what they are to a rider and why they are left out, and
    offers «none» as safe.
  - **Where it lands.** Procedure §1's report of the kinds the pass set
    aside (request.md) and the skill's wording of it (SKILL.md, the kinds
    «set aside with its `description`»); to be read at design.
- **An after-ride place just past the day's end goes to the next day.**
  The rider after plan v2: «also add to day 1 post ride activity góra
  zaborow» (15:23:37). Góra Zborów (`node/1895203318`) is at km 68.2,
  0.2 km past day 1's end at km 68.0; `resolve-stops` resolved the line to
  the place and the stop fell on day 2, after the Olkusz hour (15:24:15:
  «The tool put Góra Zborów after the Olkusz hour on day 2, which is
  wrong»). The planner settled it to position km 67.95 so it lands on day
  1, so the plan counts no detour though the hill is 430 m off the route
  (about 2.6 min), and research plan 11's findings on it reach the report's
  checklist but not its timeline row (research «—»).
  - **The rule in question.** A stop's day is the day whose span holds its
    km. The saved line is «Góra Zborów after the ride, 20 min»: the
    rider's «to day 1» is in no field, and «after the ride» does not keep
    it on the day it follows. A rule question (design.md rule 10), not a
    case fix: whether a line carries the day the rider named, which of
    that day, its part and the place's km decides, and what is told when
    they disagree.
- **A note recorded what had failed.** The planner chained `save-report
  --prose … ; append-note … "report saved"` in one call (15:26:57): the
  report was refused (`report_prose_unreadable`: `judgement` «String should
  have at most 1000 characters») and the note was written anyway. A
  correcting note followed (15:27:10: «Correction to the previous note:
  the report was not saved then»). The chat said so too (15:27:00). Beside
  *The run closed without its dialogue or its lesson* (§ *From slice 10's
  closing run*), where `&&` skipped the export: a note's command chained to
  the one it records.
  - **Options.** A skill line: a note follows the call it records, in a
    call of its own, after its status is read; or `append-note` reading the
    run's last event status.

## Triage (started 2026-12-21)

Each item checked against the code at 0.79.0 and the four multi-day runs
since 2026-12-12. The text of every item as it stood before is at b6bbca7.

### Batch 1: done, stale or duplicated (owner, 2026-12-21)

| Item | Decision | Evidence |
| --- | --- | --- |
| A write command echoes what it was sent (`append-note`, 9.1 KB) | dropped: built | the response holds the notes path and `seq` (`cli/run.py`); its largest per run since 12-12: 296, 486, 278, 290 B |
| A brief's paths all absolute, or all run-relative (and its fourth and fifth sightings) | dropped: built | slice 10a step 14 (0.67.0); no path refusal in slice 11's closing run; the hook's refusal message unneeded since |
| Open questions amended, not re-saved | reshaped to a local fix | the amendment has taken `open_questions` since 2026-11-17; the planner put it inside `request` |
| Flag a variant no rider would choose (`shortest_day_km`) | dropped: stale | shortest proposed day since slice 10: 47.9 km; the closing run checks a single-day proposal |
| The evening and the buffer in one unclear sentence | dropped: built | SKILL.md step 10 (the day's end at `day_end_time`, the buffer named once); slice 11's closing run: «Day 1 still ends about 16:04 with the 45 min buffer» |
| A stop the model placed may shift with the model | kept in this slice | mostly a deletion; no D-89 code in 8 runs since 12-02 |
| A 27-min break 2 km before a 30-min meal | moved to future/v2.md (2026-12-21), § *A rule break settled 2 km before a meal* | not seen since 12-15; plans more rider-driven |
| `--field` guessed and refused; a repair changes only what its refusal named; suggested stops recorded as accepted; an outcome promised before it is computed | folded into *`--field` rows*, *A worker's result that is not JSON*, *No answer on a proposed fill*, *The meal offered as a choice* | duplicates of those items' subject |

*The evening and the buffer*, as it stood: «Szczawnica: 40 min meal from
16:04, then a 1 h walk until 16:44 + 1 h. Both are locked, and day 1 ends
18:29 with the buffer. Day 1 has no finish time.» (slice 10's closing run,
dialogue row 36; owner: «not sure what it means»).

### Batch 2: topic A, responses and queries (owner, 2026-12-21)

Figures from slice 11's closing run (`20261221T143734Z-multi-day-alt`,
0.78.0) unless dated otherwise.

| Item | Decision | Evidence |
| --- | --- | --- |
| `--field` rows over nested lists | in: rows at every `*` level, one shape for one path or several; D-02e amended | rows only at the first `*` (`cli/parsing.py`, `project`); 12-09's filter failed with `KeyError: 'topics'` |
| A `--field` path one item lacks | in: an item lacking the key leaves it out of its row, and the response counts the items that lacked it; never `null` (absent is not unknown) | 12-14: `resolve-stops --field candidates.*.outcome.at_km` exit 1 after the candidates were written (`cli/app.py`, the `FieldPathError` branch) |
| One name for a ranking's list | in: both responses use the stored document's `places`; plus a search for the same fault elsewhere (below) | `rank-candidates` `top`, `query-ranking` `entries`, `places/ranking-day-<n>-v<m>.json` `places` |
| Several places by name | in: `--name` repeatable, a place matching any; plus a search for other single-value flags looped (below) | 12-21: shell loops over 2 + 5 + 5 names; 12-15: three python loops; `--category` with `--from-km`/`--to-km` already covers «a category within a span» |
| A saved ranking read by script | dropped: stale; the owner asked what else `query-ranking` lacks (below) | 12-21: 32 `query-ranking` calls, no ranking among the documents read by script; SKILL.md step 5a names the command |
| A query over the stage proposal | in: a `query-stages` over the newest proposal by day or variant; `propose-stages` returns a short view of each variant; designed with topic B | `propose-stages` 22 calls, 669 KB, 35% of the run's 1,892 KB of responses; 11 python calls and 15 reads of saved responses, one failed on `outline_areas` |
| The commands reviewed (the inventory) | narrowed: `propose-stages` (the row above) and a look at `rank-candidates`' response at design; the rest dropped | `rank-candidates` 21 calls, 256 KB (13.5%); `find-places-along-route` 1 × 18 KB, `save-plan` 3 × 6 KB, `validate-plan` 2 × 16 KB |

**Found on the owner's three questions** (2026-12-21, from the event logs
of the four multi-day runs and the `field_unknown` messages in the planner
sessions since 12-10; awaiting the owner's answer):

- *The same fault as `top`/`entries`, elsewhere.*
  - **A count named as a list.** `query-ranking`'s topic holds `ranked`,
    `matched` and `listed` as integers (`ranking/selection.py`, `cli/
    query_places.py`, `types/research.py`); the planner asked
    `ranked.*.rank` four times. `resolve-stops` already keeps its counts
    under `counts`.
  - **An OSM object named two ways.** `ref` («node/123») in the rankings,
    `query-research --ref` and the prefetch; `osm_type` and `osm_id` in
    `query-places`, `resolve-stops` and `adjust-variant` (`cli/adjust.py`).
    The planner asked `places.*.id` twice and `places.*.type` four times
    on `query-places`.
- *Other flags taken once and looped* (bursts of one command under 3 s
  apart, differing in one argument).
  - `rank-candidates --day`: every run ranks every day in a burst (8, 6,
    8 and 9 calls in the four runs).
  - `query-ranking --day` with `--name` or `--topic`: 2 (12-15), 6 and 3
    (12-21).
  - `query-research --name`: 3 (12-21).
  - Not loops to fold: `fit-stops --draft` and `save-research-plan --plan`
    (each draft its own), `prefetch-references --day` (2 calls, network).
  - `query-places` asked the same query with other `--field` sets 8
    times on 12-21: the retries after `field_unknown`, which the rows
    above remove.
- *What else `query-ranking` lacks.*
  - **The pass-by list.** `rank-candidates` returns `pass_by`;
    `query-ranking` does not, and the planner asked it for `pass_by` twice.
  - **Counts named as lists** and **one day per call**, above.

**Answered (owner, 2026-12-21):**

| Follow-up | Decision |
| --- | --- |
| A count named as a list | in: a response's counts under one `counts` object, as `resolve-stops` has them; with the ranking's list renamed `places` |
| An OSM object named two ways | asked whether slice 11 addressed it; below |
| `--day` taken once and looped | in: repeatable on `rank-candidates` and `query-ranking`; each day still writes its own ranking document, D-106's order unchanged |
| `query-research --name` looped | in: repeatable, with `query-places` and `query-ranking` |
| `query-ranking` lacks the pass-by list | in |

*An OSM object named two ways, against slice 11* (its § Task 1; the
slice's text at 2b346a7, docs/plan/history.md). Slice 11's task 1 (0.70.0) unified the
code: `PlaceRef` (`models/base.py`), its text form `place_ref` and its
parse, over 25 builds, 4 parses and 27 tuple keys. It kept every stored
field's name by decision («their stored fields keep their names, so no
wire change»), and no response was in its scope. The planner's six guesses
(`places.*.id`, `places.*.type`) came at 0.78.0, after it. What is left is
the responses only: `query-places`, `resolve-stops` and `adjust-variant`
list a place by `osm_type` and `osm_id`, the rankings, the prefetch and
`query-research --ref` by its text.
**Answered (owner, 2026-12-21): in**, the responses only: those three also
give `ref`, from `PlaceRef.place_ref`; no stored document changes.

### Batch 3: topic B, the correction loop (owner, 2026-12-21)

Slice 11's closing run (12-21): 15 request versions after the first; 10
changed a stop line (`mandatory_stops`), 4 changed none (v2 the date, v4 a
lock and preferences, v5 the limits, v14 the buffer), and three of those
four still ran `resolve-stops`. Selections: 17 on 12-21, all of variant
`3d`; 7 of `3d` on 12-15; 13 of `2d` on 12-12.

| Item | Decision | Evidence |
| --- | --- | --- |
| A reading is not carried across a correction | in: `resolve-stops` keeps the last reading of a line whose text is unchanged; the agent writes new or edited lines, and a reading given again replaces the kept one | SKILL.md step 3.1 has `stops/readings.json` written whole; python edits of it twice on 12-21, twice on 12-15 |
| Locked lines read twice | in: a reading of a lock identical to a stop line is dropped with an info naming the line, not refused; D-72's rule unchanged | `stop_lock_read_twice` an error (`resolve.py`) |
| A draft on stdin | dropped | one sighting, slice 9d's 120 s hang, fixed by the skill's Write tool; none since; the draft file is what a reader of the run sees |
| Candidates stale by request version, not by stop lines; the same split selected again | reopened as one rule, below | the owner: «this makes special cases for version handling or is there an exception already?»; «is this another exception? maybe there is a common pattern» |

*Will the planner write only the changed readings?* (the owner's question
on the first row). Both forms work: a file written whole, as today, is
read as now, each reading given again replacing the kept one; a file of
the changed lines only is read with the rest carried. The response names
the readings carried, so the planner sees what stands. To check at the
closing run, or by a planner trial on a correction (testing § 5, a live
run: needs the owner's go).

#### What is current: four checks, one comparison (found 2026-12-21)

**What is built.** Four checks, each comparing a document's request
version with the run's newest by path, written separately:

| Code | Where | Checked by | Compares |
| --- | --- | --- | --- |
| `request_superseded` | `resolve.py` | `resolve-stops` | the candidates' request with the newest |
| `stop_candidates_stale` | `variants.py` | `propose-stages` | the candidates' request with the proposal's |
| `stages_stale` | `stage/selected.py` | `select-variant` | the proposal's request with the newest |
| `stages_stale` | `cli/adjust.py` | `fit-stops` | the proposal's request with the newest |

Two gaps sit beside them, both in topic E: nothing checks that a day's
ranking covers the plan's span, and a selection does not cite the request
version it was made under.

**Why every answer runs the chain.** A new request version makes every
document after it stale by path, whether or not what it read changed: a
change of limits makes the stop candidates stale though `resolve-stops`
reads no limit, and a new proposal makes the selection stale though the
chosen variant's boundaries are unchanged.

**The common pattern.** A document is current while what it read is
unchanged. Each document already names its inputs (`derived_from`,
`request_record`); the change is that it also records what it read of
them, by a digest of those parts, and one function answers *current or
not* for every kind, in place of the four checks. The two cases proposed
on 2026-12-21 (candidates kept across a request with the same stop lines;
a selection kept while its variant's boundaries stand) are then no
exceptions but this rule's result, and the ranking-span gap is the same
rule's third reader.

**To decide at design:** what each kind reads (the request fields
`resolve-stops` reads; a selection's variant's boundaries; a ranking's day
span), and whether a step whose inputs are unchanged is skipped by the
tool (it says so) or run and found equal.

*What «unchanged» means, per document?* (the owner, 2026-12-21). No rule
per kind by default: an input is unchanged when its content is, less its
own version and timestamps. A narrower reading is declared only where a
run shows a needless re-run, and two do today: `resolve-stops` reads the
request's stop fields only (`mandatory_stops`, `locked_decisions`, the
declined places; the list at design), and a selection reads its variant's
day boundaries only. Not the request alone: the selection's input is the
proposal.

*The readings, re-read against the run* (the owner asked for an example;
2026-12-21). The skill says to write `stops/readings.json` whole, but the
planner kept one file across the run and edited it: 22 readings by the
end, each keyed by its line's `candidate_id`, which is a slug and a hash
of the line's text. A line the rider changes gets a new id. On 12-21 the
halfway meal line (`stop-40-min-meal-around-halfw-5bdf52`) was replaced
by `stop-meal-around-halfway-of-d-ec221e` and a Kraków meal line; the
planner removed the old reading and appended the new ones by python, and
did it again when Zamek Tenczyn came in (`d['readings']=[r for r in
d['readings'] if r['candidate_id']!=…]`). A reading left for a replaced
line is refused (`stop_line_not_in_request`, seq 135); a new line with no
reading is refused (`mandatory_stop_unread`). So the problem is not a
rewrite of every reading but a hand-kept file whose stale entries refuse
the call. The proposal as recorded above stands: the readings file holds
this correction's lines only, the rest carried from the previous stop
candidates, which store each line's reading. A fresh file per correction
holds no stale entry; one the planner keeps from before is refused as
now, the refusal unchanged.

*Is this another intake pattern that should fix trivial errors?* (the
owner, 2026-12-21). Yes: D-96's, built for a worker's result only —
`save-worker-result` repairs what the run determines, each repair an issue
in `repairs`, and refuses what the run does not determine. Read against
the readings file, every refusal the planner repaired by python is one
the run determines:

| What the file holds | Determined by the run? | Today | Under D-96's pattern |
| --- | --- | --- | --- |
| A reading of a line no longer in the request (a replaced id) | yes: the line is gone | refused, `stop_line_not_in_request` | dropped, an info naming it |
| No reading for a line unchanged since the last stop candidates | yes: its reading is stored there | refused, `mandatory_stop_unread` | carried, an info naming it |
| A reading of a lock identical to a stop line | yes: D-72 reads it from the stop line | refused, `stop_lock_read_twice` | dropped, an info naming it |
| No reading for a new or edited line | no: the reading is the agent's interpretation | refused, `mandatory_stop_unread` | refused, unchanged |

With it, the planner can keep the file whole or write only the changed
lines, and both work: the planner's behaviour stops mattering for the
call to pass. The same pattern answers two items elsewhere in this
triage: the amendment's `open_questions` given inside `request` (topic F;
the run determines where the field goes) and the sights result refused
for four null or empty extra fields on 12-21 (topic E; a null or empty
field the schema lacks carries nothing).

**Answered (owner, 2026-12-21):**

- **What is current: in**, one rule, built first in topic B (the readings'
  carry rests on it). The four checks become one comparison; the two
  narrower readings declared; topic E's ranking-span gap its third reader.
  Whether the four codes merge into one is for design.
- **D-96 extended to the agent's drafts: in**, with the owner's concern
  as its bound: «my only concern is code restricting planner too much or
  just fix simple errors». The bound, for the D- entry: a repair may only
  drop what refers to something the run no longer holds or holds twice,
  take a value the run already stores for the same thing, or move a field
  to its one valid place. It never chooses between readings, changes a
  value the agent gave, or adds a figure. A value the agent gives always
  wins over one carried. Each repair is an issue, and the draft stays as
  written. Its cases in this slice: the readings' three (rows above), the
  amendment field inside `request` (topic F), the worker result's null or
  empty extras (topic E).

### Batch 4: topic C, what the rider is asked (owner, 2026-12-21)

| Item | Decision | Evidence |
| --- | --- | --- |
| The set-aside question was not understood | in, with more context in the wording (owner: «update wording to give more context»): what the kinds are to a rider, why they are left out, «none» offered as safe; procedure §1 (request.md) and SKILL.md | 12-21: «I don't understand your question», then the plain version answered at once |
| A correction adds unless it says it replaces | dropped (owner: «that is wrong assumption, more on rider part to communicate better, it will create a lot of edge cases») | one sighting, 12-09 |
| A proposed place says what it is | in, narrowed to the day view: a stop row shows its kind from its tags | 12-21: the sights lists carry *What it is*; the day table's «Złota Perła», «Odido», «Wieża starościńska (sołtysia)» carry none |
| Stops proposed for a gap fall in the gap | dropped | one sighting, 12-12; nothing records which gap a stop was proposed for |
| No answer on a proposed fill; the meal as a choice; a draft of every day before research | asked about; below | |

*No answer on a proposed fill, the exchange read again* (12-21 dialogue).
Day 2's question 2 (14:52:21): «Do you want these four, other stops, a
different length, or the time left free?». The rider (14:53:35): «2. add
ogrodzieniec 15min and meal somewhere close to that 30min». The planner
(14:53:45 and 14:54:57): «I read "add Ogrodzieniec" as in addition to my
four castle looks… Tell me if you wanted something different», with the
day's table showing the four as «yours». Day 3's question 2 (15:02:59)
offered three looks; the rider's «2.» was «propose meal around half way»,
an answer to the spare-time question that used the time for a meal. The
planner (15:05:54, 15:06:51): «you didn't take up my three castle looks…
Say so if you meant to accept them». So neither answer was silence: each
was an answer to the fill question naming other stops, and «add» was
ambiguous between beside and instead. Each reading was stated with the
day's table and an invitation to correct, and neither was corrected. By
the owner's reasoning on the correction item (the rider's part to
communicate, a default rule makes edge cases), the stated reading is the
mechanism and it worked. *Recommendation:* drop.

*The meal as a choice, against the sights' selection.* The sights: §4.1's
first round lists the ranked sights with their first lines, the rider
drops and adds, research goes to the list agreed. The meal today: the
ranking's meal pick (trigger `meal`) goes to services research unasked
(D-88); the rider is asked only for a meal in a food gap
(`meal_in_food_gap`) or a meal length with no place. On 12-21 the planner
did the sights' shape for the meal unprompted on day 2 («Where do you want
to eat near Ogrodzieniec?», nine food places with km and detour, «All of
them are mapped, with no hours checked»): the rider picked Stodoła in one
answer. On day 3 it did not («no specific place needed» was read as no
question), the worker checked the ranking's Taproom Tenczynek, and the
rider: «the half way point meal needs a specific place». The proposal
makes day 2's exchange the rule: the meal's food places listed, the rider
picks, research goes to the pick; the ranking's unasked meal trigger goes,
one path in place of two. *Recommendation:* in.

*A draft of every day before research* (the owner asked what it is). The
owner's wish on slice 10's closing run (12-15): «maybe per day plan draft
can be displayed sooner than all days are researched?». D-106 works the
days in order: a day's draft and its two rounds of questions, its
research, then the next day. The rider sees the whole trip together only
at plan v1, after every day's research (12-15: 34 min in). On 12-21 each
day's draft came at the start of its own round (day 1 14:46, day 2 14:52,
day 3 15:03), interleaved with day 1's and day 2's research. The item
asks whether all days' drafts are shown first, in one message, before any
day's questions: a change to D-106's order. *Recommendation:* V2; the
12-21 order is the one the owner called «less chaotic».

**Answered (owner, 2026-12-21):**

- *No answer on a proposed fill* (with its 12-14 sighting, *suggested
  stops recorded as accepted*): **dropped**, «it's console interface
  problem».
- *The meal as a choice* (with *an outcome promised before it is
  computed*): **in**, as recommended: the meal's food places listed, the
  rider picks, research goes to the pick; the ranking's unasked meal
  trigger goes (D-88 amended). The question's shape is the item's
  proposal (§ *The items as found*, *The meal offered as a choice*): the
  food places in the meal's window ranked and priced, each with its
  alternatives, said to be unresearched; research then goes to the
  rider's pick; a meal mark a rider's stop absorbs is asked about in the
  same exchange. It is asked in §4.1's second round, which SKILL.md
  already gives to «the meal and the services» (settled, owner,
  2026-12-21).
- *A draft of every day before research*: **dropped**, «if 3 is
  implemented it's no longer an issue imho».

### Batch 5: topic D, schedule rules (owner, 2026-12-21)

- **An after-ride stop's arrival before the ride's end: in, as the owner's
  rule.** Evidence: 12-21's chat, day 2 «Riding ends 14:23» then Olkusz
  *(after the ride)* at 14:20 (km 127.6, the route's end 128.0); day 3
  «Riding ends 13:33» then the Kraków old town at 13:24 with a 17.1 min
  detour counted as riding (D-86). The rule (owner): «pre ride activity
  should just move ride start time, post ride activity should just add
  items on stop list without impact on ride or calculating detour. If
  rider wants a stop there then ride is extended.» So a before-ride
  activity moves the start; an after-ride one is an item of the day's
  list with no riding time and no detour; a place the rider wants ridden
  to is a stop, and extends the ride. D-86, D-39 and D-107 amended. *To
  decide at design:* whether an after-ride item's minutes still count in
  `day_end_time` against a finish limit (D-39 counts them today as
  `off_ride_time_h`), and what the timeline shows for its time.
- **An after-ride place just past the day's end goes to the next day: in,
  (a).** An after-ride item belongs to the day whose end it is near, by
  its night's area, not by its km. The owner: «I didn't notice that in
  report, probably area based overnight is contributing to this problem.
  Also 1 partially answers this»: with no riding to it (item above), its
  km places nothing on the ride, and the night's area (D-103) is what it
  is near. Góra Zborów (km 68.2, day 1 ending at 68.0, «add to day 1 post
  ride activity») is then day 1's with no settle.

### Batch 6: topic E, the run's boundary checks (owner, 2026-12-21)

Refusals of `save-worker-result` in the four multi-day runs: 1 of 5
(12-12), 0 of 4 (12-14), 5 of 11 (12-15), 1 of 12 (12-21). No
`required_calls_missing` in any of them.

| Item | Decision | Evidence |
| --- | --- | --- |
| The run closed without its dialogue or its lesson; a note recorded what had failed | in, one skill line: a note is a call of its own, after the status of the call it records is read; no phase for the close (`validation` served on 12-21) | 12-21 closed `complete` with `dialogue.jsonl`, export and close two calls (SKILL.md step 10); 12-21's `save-report … ; append-note "report saved"` recorded a refused save |
| What `close-run` requires, before the call | dropped | no `required_calls_missing` in the four runs; 12-21 closed on the first call |
| A worker's result that is not JSON | batch 3's D-96 extension only (null or empty extras repaired); broken JSON stays the coordinator's repair under D-96; the sub-item *a repair changes only what its refusal named* dropped | 12-21's one refusal: four null or empty extras; 12-15's broken JSON repaired beside the raw file each time; the sub-item not seen since 12-11 |
| The stage selection does not cite its request version; nothing checks a ranking covers the span | moved to batch 3's *What is current* rule | |
| An empty discovery category checked against `/status` | in, (b): the tool reads `/status` after a second empty answer and reports the category unknown where the server is busy; one request on the empty path; the skill's bullet goes; D-20 amended, a minor version | no empty category in the four runs since 12-12; R-05 |

### Batch 7: topic F, small tool fixes (owner, 2026-12-21)

| Item | Decision | Evidence |
| --- | --- | --- |
| `export-days` writes a file only when it differs | in | 12-21: `day-{1,2,3}-002.gpx` byte-identical to `-001`; 12-12 likewise |
| The prefetch fetches one summary several times, and cuts a first line at an abbreviation | in: deduplicated by URL, not by place (`prefetch/fetch.py`, `seen` holds place refs); no sentence end at a known abbreviation | 12-21: one URL twice (Diabelski Most), 8 first lines cut at «św.», «pw.», «ul.», «ok.»; 12-15: Zamek w Rożnowie three times |
| One turn of a transcript, by number | in: `transcript_stats.py --turn <n>`, and a failed call shown whole | needed twice (12-07, 12-12), a scratch script each time |
| The skill names `query-local-facts` | dropped | the days carry `local_facts` from the store (the proposal's days); 12-12's Sunday 6 June 2027 came back `[]` because the store has no 2027, which the command reads alike (future/v2.md) |
| A list of a day's climbs | in, (a): `inspect-route` lists the climbs; the definition below | 12-14: «short stops after bigger climbs», climbs picked by hand from 1 km bins; 12-21: «after main evelation gains add 5min stop» held only as an assumption |
| An amendment's field inside `request` | moved to batch 3's D-96 extension: the tool moves the field and says so | |

*How a climb is defined, and who picks* (the owner: «how climb is
defined? and are they sorted or just selected however planner wants?»).
Nothing in the code defines a climb today: a `Leg` is a bin with its
ascent (`types/route.py`), and the day's ascent counts rises above the
noise threshold (`--ascent-threshold-m`, 3 m). The proposal, for a `D-`
entry: a climb is a rise from a low to the next high of the profile,
filtered by that same noise threshold, whose gain is at least a floor; it
is listed with its start and end km, gain, length, average grade and
steepest bin, in route order, each with its rank by gain. The floor is
fixed at design by a sweep over the recorded routes (how many climbs a
day gets at each floor). So the tool defines and ranks; the planner
chooses how many from the rider's words («bigger», «main») and states
which in its message, as any reading, and the rider corrects it.
**Answered (owner, 2026-12-21):** «so it should get some definition and
options to sort/order»: the definition as a `D-` entry, and the listing
takes an order (route order, gain, grade) and a selection (a minimum gain,
the top N), as the query commands take theirs.

### Batch 8: topic G, scope (owner, 2026-12-21)

- **SKILL.md over its budget: in, small cuts, the budget set to 1200**
  (owner: «set budget to 1200, make small cuts»; and «it's not a place to
  make big experiments when closing V1»). 1221 lines on 2026-12-21; the
  budget is `tests/repo/test_doc_budget.py`'s `".claude/**/*.md": 900`,
  which covers every file under `.claude/`, so SKILL.md gets its own entry
  rather than the glob raised. The cuts: the lines this slice's tool
  changes make unneeded (the `/status` bullet, the hand-kept readings, the
  lock readings, the staleness instructions) and the wrong ones (*Done
  when*'s «No helper script appears in the run»). **A skill split into an
  index and topic files: V2**, with planner trials: on 12-21 the planner
  read procedure/index.md twice and one topic file (`user-input.md`) of
  the procedure's several, so a chunk it is pointed to may go unread.
- **The logic review: the full review to V2; its practice in 11a.** The
  owner: «I think it calls for spec review and simplification to derive
  more common rules to have less exceptions … maybe it can be adapted to
  become more relevant now?», and on the proposal: «mostly agree with
  this proposition as long term practice, but initial candidates to
  experiment with this approach are specs that have multiple amendments
  or quote few other ones. Initial experiments for this rule can also
  happen in 11a.» So each rule change this slice takes carries a table of
  the decisions it touches, their cases, and which the new rule removes;
  the replay shows the expected differences. First candidates, by
  references to other decisions and dated changes (counted over
  docs/specification/ on 2026-12-21), among those this slice amends:
  D-86 (a stop's detour is time: 5 references out, 9 in), D-88 (backups
  and services research: 5 out, 3 dated changes), D-107 (5 out, 3 dated
  changes); the after-ride rule touches D-86, D-39 and D-107 together, the
  meal choice D-88. The most cross-referenced overall, for V2's review:
  D-42 (10 out, 3 amendments), D-78 (11 out), D-81 (8 out, 8 in), D-40
  (10 out, 8 in), D-85 (8 out, 8 in). Its first instance (`save-plan`
  taking a draft that lists its own days, D-61) goes to V2 with it.
- **The test for an ad-hoc script: in, small.** One clause in
  `.claude/skills/review-run/SKILL.md` § 7 *Missing tools*: a figure from
  a script that reached the rider or the plan is an issue of the run, not
  a tool candidate; the skill's *Done when* line reworded with the cut
  above; engineering.md § *Which ad-hoc scripts matter* deleted. No `D-`
  entry: the run review already promotes a repeated script to a tool.
  Example of the distinction: on 12-21 the planner read
  `plans/plan-v3.json` by python for its own check (allowed; a missing
  query); D-88's *Why* records a scratch script's shop list (400 m per 11
  km) put to a rider (the fault).

The triage's eight batches cover every item above § *Triage*.

## For other slices

Rows for the slice named; moved when the owner asks (design.md rule 3).

| To | What | Why |
| --- | --- | --- |
| 12a | Read task 0's counts and the owner's verdict on the trial rule for amending the specification; if it stays, its place beside docs/documentation.md | the consolidation re-measures the load; the rule's effect on the specification is part of it |
| 12a | **Run-review tools.** `transcript_stats.py --reads`: each python or shell read of a JSON file, classed as a saved response (a `$TMPDIR` path a command's stdout was written to), a run document (`runs/<run>/`, written by a tool, by run-layout.md) or the agent's own (drafts, judgements, prose); 12-23's review counted 45 such calls by grep. `scripts/testing/open_copy.py <run> <dir>`: a closed run copied and marked in progress, so a `query-*` command runs on it; 12-23's review edited a manifest by hand (testing § 6) | 11a's task 27, moved (owner, 2026-12-23); both serve every review, none a run |
| 12a | **`query-request`: a request's stop lines and locks with their ids, by query.** `query-request [--version N]` would return the newest request record, each line as `{line, candidate_id, field, day}`, with `--field` over it, read alone and never re-checked (docs/development/adding-a-tool.md). On 12-23 the planner read `request-record-v7/v10/v11/v12.json` with python four times and called `resolve-stops` with a made-up reading to make its refusal list the ids. 11a's task 24 points the planner at `save-request`'s `stop_lines` instead | a new command, not a fix (owner, 2026-12-23); the closing run after task 24 shows whether the skill line is enough |
| 12a | Review whether *what is current* (task 1's design, dropped) is worth building now: one rule for when a step's output still answers the newest request, in place of recalculating every step after each correction | dropped here as adding a place to keep correct at every tool change (owner, 2026-12-22); task 1 holds the design and the 12-21 costs to compare against |
| 12a | **A what-if on one day, designed.** `fit-stops` (task 30) builds the whole selected variant once per prefix of a draft through `apply_adjustments`: 0.28 → 5.74 s over the replays' 10 calls, the slowest call 2.97 s (a four-stop draft, five builds of a three-day variant), measured in task 30's *Speed*. Every question that asks «the day with this changed» would pay the same: a fill, a re-quote, an agreed figure, and §6's adjustments. To design: what a day's build depends on (its split, the request, the candidates in its km, the pacing; the night areas at either end), so one day can be built alone and stay equal to the variant's day; whether the prefixes share their work (each a stop added to the last); the sweep and replay that show both paths agree. Not in V2 today; *Logic review*'s chain «a day's time and arrivals» is its nearest entry | the owner (2026-12-23): «it needs more careful design … overall that another poor design decision»; task 30's cost was measured only after building |
| 12a | **The requests' contact, set by the user.** `constants/network.CONTACT` is the project's planner address, fixed in code, and `USER_AGENT` sends it to Overpass (`overpass.py`) and to every page `prefetch.fetch` reads (Wikipedia's among them, where a User-Agent without a contact is throttled, D-11, D-80). To build at V1's pre-release cleanup: the contact read from an environment variable alone, the planner address removed from the code; unset, the User-Agent carries no contact, so a user of the package never sends the planner address. The owner's own development environment sets it. README names the variable and why to set it: without a contact Wikimedia counts the client as unidentified (10 requests a minute). Its decision (D-11 or D-80) says so | the owner (2026-12-23): «use planner email conditionally, when V1 pre release cleanup happens make it contact email in readme and set via env to OSM and Wiki requests»; «when it's unset is unset, so if someone uses this package doesn't use my planner email. Then my local dev env get this set» |
| 12a | **Two closing checks for its driven run.** 11a's closing run is a smoke run whose rider leaves food to the planner and states no wish the plan could hold only as an assumption, so two of its *Done when* checks are left to 12a's driven run: the meal's place is the rider's pick before its services research (met on 12-23), and the report's *Decisions and trade-offs* names each wish held only as an assumption as not served (SKILL.md step 9; slice 11 checked it offline only) | the owner (2026-12-23): the smoke run closes 11a; § *Done when* |
| 12a | **A worker result checked against another day's plan.** In 11a's closing smoke run two day 1 sights plans were in flight; the second's brief replaced the first's (MD-3), so the first result was refused `worker_brief_mismatch`. The planner saved a python copy with `brief` null, which is checked against the run's newest plan (`cli/worker_results._read_review_inputs`), day 2's: its claims dated 6 June, not 5, its retrievals counted twice, nothing said. A second copy named brief v2. To design: a result with no brief refused or warned where the newest plan is another day's or topic's; and a way for a result whose brief a later plan replaced to be saved. The dropped sub-item *A repair changes only what its refusal named* (§ *The items as found*) is its kin | the run review (owner, 2026-12-23); a wrong-day record stays in the run |
| 12a | **`validate-plan --field checks_passed` refused.** The short view adds `checks_passed` (`cli/short._failing_checks`); `--field` reads the full data, which lacks it, so the key a response shows is refused `field_unknown` (11a's closing smoke run, seq 84) | the run review (owner, 2026-12-23); one retry |
| 12a | **The planner read package source.** 11a's closing smoke run read `src/gpx_to_trip/worker/review.py` and `request/review.py` (after the brief refusal, and to write an amendment) and `docs/vision.md`. A planning run reads commands' responses; to find what answer it lacked there | the run review (owner, 2026-12-23) |
| 12a | **`schema --help` gives no example path.** Three `schema --field` tries into `$defs` failed before one resolved; `cli/parsing.FIELD_EXAMPLES` holds `propose-stages` and `query-stages` only | the run review (owner, 2026-12-23) |
| 12, to triage | **The report shows an off-ride item's detour as «0.0 min».** Since task 7 a before- or after-ride item carries no detour (D-86), and the day table's detour column prints 0.0 for it, as route-2's Żabka row does (`report/report-v1.md`: «Żabka *(after the ride)* … 15 \| 0.0 min»). Options: (a) a dash where the part is off the ride, as no detour applies; (b) leave 0.0. Recommendation: (a). The rider page (slice 12) renders the same row | a zero reads as a measured detour of none, where none is counted by rule |

## What it deliberately leaves out

- Any change to what a rider is asked or told, except the three of topic C,
  placed here on the owner's word: those go to the slice that owns the
  topic.
- A split of SKILL.md into an index and topic files, the full logic review,
  and the rule break settled 2 km before a meal: future/v2.md.
- The items dropped at the triage (§ Triage, each with its reason).

## Done when

Each outcome is checked by the command named; the owner decides on the
closing run's review.

- `uv run pytest` and `uv run ruff check .` pass; SKILL.md is within its
  own budget in `tests/repo/test_doc_budget.py`.
- `uv run python scripts/testing/replay_versions.py` over every scenario
  shows only the differences each rule change listed before it was built;
  each rule change's design holds its table of the decisions it touches,
  and each `D-` entry it changes is rewritten by task 0's rule, with its
  counts before and after recorded.
- Task 0's counts taken again at the close over the same entries; the
  owner decides whether the rule stays, changes or goes to V2's review.
  *Met (2026-12-23): counts in task 0; the rule stays (owner).*
- The closing run is the extended `multi-day-short` smoke run, not a
  driven run (owner, 2026-12-23, § *The closing step*): reviewed with
  `review-run`, then extracted as the scenario `multi-day-short` and its
  run benchmark's record written (`run_benchmark.py --recorded` the run,
  `--session` its transcript, `--write-baseline`; owner, 2026-12-23: a
  record pairs a scenario's replay with its own run). *Met (2026-12-23):
  reviewed, its two faults fixed, the scenario and its record written.* In
  it:
  - no python reads a run document for what a command of this slice
    returns (a saved command response read with python is allowed, owner
    2026-12-23), and no refusal is one the D-96 extension repairs;
  - each `field_unknown` is reviewed, and none is on a name this slice
    unified;
  - an after-ride item is listed after the riding ends, outside the riding
    time and with no detour, on the day the rider named;
  - the smoke labels and the graders' properties, each failure reviewed.
- Not exercised by the smoke run, whose rider leaves food to the planner
  and states no wish the plan could hold only as an assumption (owner,
  2026-12-23): the meal's place as the rider's pick before its services
  research, met in 12-23's driven run (Mały Książe, picked at 1424 s, its
  services worker at 1486 s); and the report line slice 11 could only check
  offline, *Decisions and trade-offs* naming each wish held only as an
  assumption as not served (SKILL.md step 9; «after main evelation gains
  add 5min stop» in `20261221T143734Z-multi-day-alt`), left to slice 12a's
  driven run.
