# Slice 11a — stabilization and improvements

**Status: not started, and not designed yet.** A placeholder (owner,
2026-12-09) for the fixes and small improvements that earlier slices find
and do not take. Its place in the sequence is PLAN.md § Slice order's: after
slice 11, before slice 12.

## Why it is a slice

Each slice turns up fixes that are not its own: a check left to the planner
that code could make, a rough edge in a command. Fixing each inside whichever
slice meets it widens that slice. Collected here, they are triaged together
and built under one replay.

## What it would hold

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
  - **A write command echoes what it was sent** (measured 2026-12-11 on the
    2026-12-09 planner session, `transcript_stats.py`): `append-note`
    returned 9.1 KB for one call, its note echoed back. A write command
    returns what it wrote by path and size, not the text it was sent.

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
- **A correction adds unless it says it replaces** (review § 2 issue 4).
  - **The problem.** «in Świdnica after kosciol 40min meal in old town» was
    read as replacing the 30 min old-town stop. The planner said so, and the
    rider corrected it: «it should be addition meal + walk». That cost
    request v5, plan v3 and report v3.
  - **Proposal.** One line in the procedure's corrections step: a new stop
    line is an addition. It replaces an existing line only where the rider
    says so or names that stop.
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
    as for several. D-02e and `--field`'s help amended with it.  - **Seen on two days** (slice 10's first multi-day run, `20261212T153038Z-multi-day-short`,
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
- **A brief's paths all absolute, or all run-relative** (review § 2 issue
  13).
  - **Taken by slice 10a, step 14** (2026-12-16, 0.67.0): all absolute. The
    hook's refusal message naming the allowed path is not built.
  - **The problem.** Services brief v2 gives `example` and `contract` as
    `workers/contract/…`, relative to the run, but `output_path` as an
    absolute path. The worker read the contract against the project root,
    and the worker-paths hook refused it twice. The worker never read the
    example or the schema, and its result passed `save-worker-result`
    anyway. The first services worker resolved the same paths correctly.
    The planner's lesson 2 blamed the refusal for the empty result, but the
    worker's `failed_research` shows five real retrievals.
  - **Proposal.** `save-research-plan` writes every path in a brief the
    same way as `output_path`. The hook's refusal message names the run
    path it would have allowed.
  - **Seen again** in slice 10's smoke run 1 (2026-12-11, 0.59.0,
    `route-1-baseline`): the services worker read the run-relative contract
    path against the project root, the hook refused it, and the result came
    back in the wrong shape for the planner to repair.
  - **Seen a third time** (slice 10's first multi-day run, `20261212T153038Z-multi-day-short`,
    2026-12-12, 0.61.0): sights worker `ab355…` read
    `/home/emil/gpx-to-trip/workers/contract/…`; the hook refused it twice;
    its `failed_research` then used `query`/`note` in place of `what` and
    was refused (`invalid_plan`, 12 errors). The planner wrote the repair
    beside it (D-96 kept).

### From slice 10's smoke run 1 (2026-12-11)

- **A repair changes only what its refusal named** (owner, 2026-12-11).
  - **The problem.** `save-worker-result` refused the sights result
    (`worker_brief_mismatch`: it was read against the newest plan, fixed in
    slice 10's batch 0). The planner saved the plan again and edited the
    worker's result to pass: it renamed the brief to v2 and set a claim's
    publisher to null, which no refusal asked for. The saved result then
    no longer said what the worker found, and nothing showed the edit.
  - **Proposal.** A result saved again for the same worker is compared with
    the refused one: `save-worker-result` names each field that differs
    beyond those its refusal named, as a warning the planner must answer,
    and the run records both versions.
- **What `close-run` requires, before the call** (review § 2 issue 14 and
  § 7).
  - **The problem.** Slice 9c batch C took the closed-run list out of
    SKILL.md § 10, since `close-run` refuses `complete` without the calls in
    `REQUIRED_FOR_COMPLETE`. Nothing tells the planner the list before the
    call. The planner grepped `src/` and read `runs.py` and
    `constants/runs.py`: 3 calls, about 5 KB of source.
  - **Proposal.** `validate-plan`'s response names the required calls the
    run has not made yet, or `close-run` gets a check that closes nothing.
    Batch C's research-call check («code, for the slice that builds it»)
    joins it.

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
- **Stops proposed for a gap fall in the gap.**
  - **The problem.** The planner asked about the shop gaps (day 1 km
    3–37.6, day 2 km 119–139); the rider answered «plan around carry enough
    + propose some snack stops». Day 1's proposal was Gospoda 8 ryb at
    km 57.3, outside both gaps. Owner: «not sure what was a reason to add
    this». The alternatives the rider asked to «save in plan details»
    reached the report only as one checklist line, beside *Backups between
    stops*.
  - **Proposal.** A stop proposed for a stated gap is chosen inside it, or
    the message says none is. Alternatives a rider can choose between are
    the report's backup lists (D-88, kept by slice 11) and R-04's, V2.
- **`export-days` writes a file only when it differs.**
  - **The problem.** Plans v2, v3 and v4 share the boundary at km 78.0.
    `exports/day-1-00{1,2,3}.gpx` are byte-identical, as are
    `day-2-00{1,2,3}.gpx`: 0.64 MB for two distinct files. Owner:
    «multiple exactly same files in export - split looks ok».
  - **Proposal.** An export whose track and boundaries equal the last
    one's names the existing files instead of writing new ones.
- **Open questions amended, not re-saved.**
  - **The problem.** To mark the open questions settled at the close, the
    planner tried `--amend` with `open_questions` (`amend_field_unknown`).
    It then saved a full record v11, which was refused twice
    (`request_replacement_invalid`: «the line is already in
    input/request-record-v10.json, so it is no edit»), cleared `replaces`
    and saved again. That took three calls and a request version that
    changed only the open questions.
  - **Proposal.** The amendment takes `open_questions`.
- **The skill names `query-local-facts`.**
  - **The problem.** The planner ran `grep -rli "trading"
    src/gpx_to_trip/data` and read `src/gpx_to_trip/data/local-facts/PL.json`
    in python: 2 calls. Neither SKILL.md nor the procedure names the
    command. The Sunday trading ban on 6 June 2027 was then found by the
    planner, not by a tool (future/v3.md § Places and data; the store's
    2027 year, future/v2.md).
  - **Proposal.** The skill names `query-local-facts` where a ride date
    meets a country's trading rules.

### From slice 10's second multi-day run (2026-12-14)

Run review of `20261214T082706Z-multi-day-alt`, its § 2 and § 7; moved here by
the owner, 2026-12-14.

- **Suggested stops are recorded as accepted without an answer** (§ 2 issue
  4). The planner asked «"ok" takes both as they are»; the rider replied with
  additions only. Every suggested castle became a `mandatory_stops` line
  quoting the planner's question and an unrelated rider line, and the report
  calls their lengths ones «the rider accepted».
- **An outcome promised before it is computed** (§ 2 issue 5). Cutting a
  castle visit to 15 min was said to give «a separate lunch break back»; it did
  not, and the lunch was added after the rider's «ok». The absorbed meal itself
  is above, *The meal offered as a choice*.
- **A `--field` path one item lacks fails the call** (§ 2 issue 13):
  `resolve-stops` with `candidates.*.outcome.at_km`, the unresolved line having
  none, exits 1 after the command has run. Beside *`--field` rows over nested
  lists*.
- **A list of a day's climbs** (§ 7): to place «short stops after bigger
  climbs» the planner read the route profile, asked `inspect-route` for every
  1 km bin and picked the climbs by hand.
- **A brief's paths** (§ 2 issue 6), seen a fourth time: the services worker
  was refused the example and the contract and wrote no result after 4
  retrievals; the coordinator saved an empty one and meal hours stayed
  unknown.

### From slice 10's closing run (2026-12-15)

Run review of `20261215T133834Z-multi-day` (0.63.5), its § 2 issues 4, 8,
15, 16 and 17 and three of its § 7; placed by the owner, 2026-12-15.
Dialogue numbers are rows of `runs/20261215T133834Z-multi-day-dialogue.jsonl`.

- **A draft of every day before research** (a rule question for D-106).
  The first view of all three days' stops came at plan v1 [28], 34 min into
  the session; day 1's first draft was [19], 22 min in. Owner: «maybe per
  day plan draft can be displayed sooner than all days are researched?»,
  and on the review: «I would like to see what proposition is, it's
  probably also impacted by overall mess. It also applies to listing day
  stops». D-106 orders a day's rounds, then its research; nothing shows
  every day's draft first. The draft's form is the chat's day view, one
  layout at every stage (D-16's detail, built by slice 11).
- **The evening and the buffer in one unclear sentence.** «Szczawnica: 40
  min meal from 16:04, then a 1 h walk until 16:44 + 1 h. Both are locked,
  and day 1 ends 18:29 with the buffer. Day 1 has no finish time.» [36].
  Owner: «not sure what it means». «Locked» is the request's word for the
  rider's lines; «16:44 + 1 h» is a sum left undone; «no finish time» means
  no limit to check the end against; and the 45 min buffer sits between the
  ride's end and the evening (report: «riding done by 16:48, the day done by
  18:28»), which the sentence does not say. The report's half was slice
  11's, built: the day's end once, at `day_end_time` with its buffer named.
- **A 27-min break 2 km before a 30-min meal** (minor; owner: «could be
  fixed but no major problem»). Day 1 v3: the rule's break at km 22.2
  (12:10, 27 min), then the rider's Margo pizzeria at km 24.3 (12:44, 30
  min): 57 min stopped in 2 km. The break was first placed at Dębno church,
  closed at that hour, and was moved to the cyclists' rest point, not
  questioned.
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
  contract by the worker-paths hook first: *A brief's paths* above, a fifth
  sighting (three workers, four reads of
  `/home/emil/gpx-to-trip/workers/contract/…`).
  - *Seen again* (slice 11's closing run, 2026-12-21): sights plan 8 (the
    Żarki stone barns) refused, `invalid_plan`, 4 × `extra_forbidden`
    (`candidates.0.cluster` None, `candidates.0.dates` [], two more, all
    null or empty). The planner saved
    `research-sights-plan-8-repair-1.json` beside it with only those
    dropped (D-96 kept). No path refusal this time.
- **`--field` guessed and refused**, five times (`propose-stages`,
  `query-places`, `resolve-stops` twice, `query-ranking`): seen again for
  *`--field` rows over nested lists* and *One name for a ranking's list*.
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
- **A saved ranking read by script.** The planner saved `rank-candidates`'
  response and read it by python per day, where `query-ranking` answers it:
  a line in the skill's step 5.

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

Three notes moved from docs/plan/engineering.md (owner, 2026-12-18) to be
analysed in this slice, each as it stood there, its checks dated 2026-12-18.

#### Preprocess the run's large documents in the tools
Measured 2026-11-13 on runs 1 and 2 of slice 7e. The run's large documents are
where the planner did its own preprocessing: it opened a 254 KB stage document
or a 584 KB places pass, filtered it with an ad-hoc script, and read the
result. Each script is work redone every run and a reading that can differ
from one run to the next. The aim is for the tool that writes a document to
hand back the preprocessed view, so the planner reads what it needs and reads
it the same way every time. One cheap fix is left, below. Run 2's `stages-v3.json` is the reference
stage document: 254 KB on disk, 148 KB compact, 131 KB of it six variants.

##### Cheap: a change in the writer, nothing downstream decides on it
- [ ] **Flag a variant no rider would choose, in the response.** With no limit
      and no day count stated, run 2 got six variants over one to three days,
      three of them an overnight 1 km after the start or 650 m before the end,
      each 22–23 KB, each read and ruled out by hand in the selection. Since
      0.6.0 the `propose-stages` response carries each variant's
      `boundaries_km` and its compact `days`, so such a day is visible without
      opening the document (checked 2026-12-18: still no `shortest_day_km`, no
      minimum day). Left: a `shortest_day_km`
      beside `longest_day_km`, small; and whether such variants should be
      proposed at all — a minimum day, or only the natural day count when the
      request fixes none — a design question that stays one.
      *V2?: unless slice 10's split fix removes such variants anyway. With the
      vision's 3 days, 70 and 90 km, a synthetic 181 km route is offered
      variants with a 5 km and a 2 km day.*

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

#### Logic review under regression tests: keeping solutions simple
To revisit (owner, 2026-11-22): the logic is likely convoluted in more places,
and "the problem is wider and requires logic review to apply proper fixes and
regression tests to assess real impact in controlled way". A review of every
batch by the owner does not scale. How it is done, below, is a proposal:
step 1 is built (slice 9: `replay_scenario.py`, `derive_variants.py`,
`sweep.py`, the properties); the chain review (2) and the guards (4) are not.

*V1?: the chain of a stop's minutes only, whose method slice 8e § To decide
already uses; the other chains are V2. Added after the scope triage, and no
row holds it.*

**The case it comes from** (0.25.0 to 0.26.0, D-09). Missing elevation was a
null at the source, and each reader grew a case for it: a verdict, four
labels, an outcome, a refusal to stage. The logic was specified, tested and
reached by the commands, and wrong: 3 unmeasured km of 65 took 71 min off a
day and passed a hard limit. The fix proposed first added exceptions; the
owner's made the profile flat at the source, about 100 lines fewer. Finding
it took a question about the rule. No test, count or reading of a diff did.

**1. A baseline that can show a change**, before any logic changes. *Built in
slice 9; kept for the reasoning behind it.*

- *Inputs.* Recorded runs cannot show a fault their inputs lack: none of
  their 27 route tables has a gap, and their proposals were identical across
  that fix. The scenarios need generated variants (slice 9 task 3's note).
- *Invariants*, which need no expected output: the recheck's day is the
  proposal's, the last arrival is the riding's end, arrivals follow the rows,
  the profile's total is the route's. On 2026-11-22 random days showed an
  arrival fault in about 1,100 of 3,000 cases where the recorded runs showed
  one, and the first two name two more of that day's faults.
- *Differences* from the baseline, by figure and verdict. A baseline is what
  the code does and not what is right, so a difference is reviewed.

**2. The review, by a value's chain and with no code changed**: from where the
value arises through every reader, across modules and decisions (elevation
crossed five modules and seven of the 101 decisions). For each chain: the rule
in one sentence, every case in the code, the input that reaches it, and keep,
delete, move to the source, or wrong. The owner reviews that table. Chains to
start from: a day's time and arrivals (computed in three places, three faults
on 2026-11-22; the overnight detour has since been built, D-49 and D-103), a stop's minutes and their
origin, limits and verdicts, absent and failed data, the request's provenance.

**3. Fixes, one rule at a time.** The expected differences are written before
the change; the replay then gives the real ones, and one not expected stops
it. The decision is amended with the code. What a planner does with the change
is not shown by this and stays slice 9's L2.

**4. Guards afterwards**, so it does not grow back: a new case has a test
reaching it through the commands; a test fails when the count of cases rises
unannounced; a task's design lists the cases it adds and removes. They do not
find wrong logic. An AST scan on 2026-11-22 counted, at 0.26.0, 727 comparisons
with `None`, 261 optional fields and 227 codes, 142 of them never seen in 39
runs and not named in the skill or procedure: a list to read in step 2, not to
delete from.

**What it rests on.** Slice 9's tasks 1–3: the replay, the properties, the
differences and the variants. The invariants above are candidates for its
properties.

**A first instance, not fixed.** `save-plan` takes a draft that lists its own
days, against D-61's one chain: it saves `ok` with no buffer and no ascent
(reproduced 2026-11-22), and none of the 31 recorded plans took that path.
Which cases go with it (the missing-buffer verdict of D-74, the
undefined-ascent warning of D-09, `validate-plan`'s three speed flags) is for
the review: validating a file no command saved reaches some of them too.

**The next sweeps** (from slice 9's sweep method, 2026-11-22; the tool is
testing § 4, *A sweep over a rule's inputs*). Rules whose inputs interact,
each a case for `scripts/testing/sweep.py` when its rule is next designed:
start time against opening hours; speed against a settle's window; a total
against each limit; a failed category against the verdict. Stop spacing, the
first named, is built as the `spacing` case and accepts no relation yet
(docs/plan/future/v2.md § *Where the day's breaks fall*).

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
  decision carries it. It sits beside *Preprocess the run's large documents*
  above.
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

### From slice 11's appendix (moved at its close, 2026-12-21)

- **A draft on stdin** (owner, 2026-11-26; from the Overpass review).
  `save-plan`, `select-variant`, `adjust-variant` and the other commands
  that take a draft read it from a path, so the coordinator writes a file
  first. A stray `cat >` in that step hung route 1's save for 120 s (slice
  9d's § 29, docs/plan/history.md; its fix is the skill's: the Write
  tool). Accepting `-` for stdin removes the file for the coordinator.
  Open: whether the run should still keep the draft as a document, since
  today the file is what a reader of the run sees. A CLI change; `cli/`
  has no stdin handling (checked 2026-12-18).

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
- **No answer on a proposed fill, read two ways.** Day 2 (14:52:21) asked
  «Do you want these four [castle looks], other stops, a different length,
  or the time left free?»; the rider answered «add ogrodzieniec 15min»
  (14:53:35), read as accepting the four too: «I read "add Ogrodzieniec" as
  in addition to my four castle looks, the same way I read day 1». Day 3
  (15:02:59) asked the same of three looks; the rider's answer said
  nothing of them (15:05:41), read as declining: «you didn't take up my
  three castle looks, so I'm not adding them as stops». Both readings were
  stated to the rider and neither was corrected, so no plan was wrong; the
  same answer shape still gave opposite plans (day 2: 75 min of planner's
  looks taken as the rider's; day 3: none).
  - **Options.** Silence on a proposal is no (the rider adds what they
    want); or it is asked again in the next message's *How I read your
    answers*. Procedure §1 makes an unanswered request question a labelled
    assumption or an open question (request.md); nothing found says how an
    unanswered fill proposal reads (procedure and SKILL.md searched,
    2026-12-21).
  - **Where it lands.** The fill's rule in procedure §4.1 and its step in
    the skill; a sweep of the recorded runs' fill answers first.
  - **Beside it, an answer split wrongly** (same run, review § 2 issue 3;
    evidence for how a rider's answer is read, no task of its own, owner
    2026-12-21). One line answered two questions: «2. propose meal around
    half way.; 3. yes add 40min meal(no specifi proposition needed) then 1h
    in Kraków old town» (15:05:41). It was saved as a 40-min halfway meal
    with no place, the «no proposition» of answer 3 attached to answer 2's
    meal. The rider: «no specific place in Krk for meal, the half way point
    meal needs a specific place» (15:07:09). The planner's «Your answers
    read as follows» showed the misreading at once, as designed; it cost
    one rider turn and request v11.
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

## What it deliberately leaves out

- Any change to what a rider is asked or told: those go to the slice that
  owns the topic.

## Done when

To be written when the slice is designed. Its closing run's report is
also read for one line slice 11 could only check offline (closed
2026-12-21): *Decisions and trade-offs* names each wish the plan holds
only as an assumption as not served (SKILL.md step 9; the rider's «after
main evelation gains add 5min stop» in `20261221T143734Z-multi-day-alt`).
