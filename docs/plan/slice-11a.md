# Slice 11a — stabilization and improvements

**Status: triaged (2026-12-21), not designed yet.** The fixes and small
improvements that earlier slices found and did not take. Its place in the
sequence is PLAN.md § Slice order's: after slice 11, before slice 12.

**To pick up:** design the scope below (§ *Scope*), topic by topic, each
rule change with its table of the decisions it touches (§ Triage, batch 8).
Suggested build order: B's *what is current* rule first (the readings'
carry rests on it) with the D-96 extension; then A, D, C, E and F; G's
skill cut last, once the tool changes have made its lines unneeded; then
the closing run. § *The items as found* holds each item's evidence;
§ *Triage* each decision with its reasons; the item texts before the
triage are at b6bbca7.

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
- *What is current*: one rule, a document current while what it read is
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
- An after-ride item belongs to the day whose night's area it is near.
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
  and each `D-` entry it changes is amended.
- In the closing run (multi-day, driven; `review-run`):
  - `resolve-stops` runs only after a request version that changes what it
    reads, and `select-variant` only where the rider's answer moves the
    split;
  - no python reads a saved command response or a run document for what a
    command of this slice returns, and no refusal is one the D-96
    extension repairs;
  - each `field_unknown` is reviewed, and none is on a name this slice
    unified;
  - the meal's place is the rider's pick before its services research;
  - an after-ride item is listed after the riding ends, outside the riding
    time, on the day whose night's area it is near.
- The closing run's report is also read for one line slice 11 could only
  check offline (closed 2026-12-21): *Decisions and trade-offs* names each
  wish the plan holds only as an assumption as not served (SKILL.md step 9;
  the rider's «after main evelation gains add 5min stop» in
  `20261221T143734Z-multi-day-alt`).
