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
    - *A query over the stage proposal.* About 30 python calls read a saved
      `propose-stages` response or a run document (`stages*.json`,
      `ranking-v2.json`, `plan-v1.json`) for a proposal's days, stops and
      room; one took 72 s. A candidate: `query-stages`, or `--field` on
      `propose-stages`. Slice 11's `query-plan` (§ *The report's inputs
      have no query command*) was closed for the report only.

- **One name for a ranking's list** (review § 2 issue 11).
  - **The problem.** `rank-candidates` calls it `top`, and `query-ranking`
    calls it `entries`. The planner used `topics.*.top.*` on
    `query-ranking` after using it on `rank-candidates`, and got
    `field_unknown`.
  - **Proposal.** One name in both responses.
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
    one. The report's side is slice 11's RP-6 (§ *Bare names*).
- **Stops proposed for a gap fall in the gap.**
  - **The problem.** The planner asked about the shop gaps (day 1 km
    3–37.6, day 2 km 119–139); the rider answered «plan around carry enough
    + propose some snack stops». Day 1's proposal was Gospoda 8 ryb at
    km 57.3, outside both gaps. Owner: «not sure what was a reason to add
    this». The alternatives the rider asked to «save in plan details»
    reached the report only as one checklist line, beside *Backups between
    stops*.
  - **Proposal.** A stop proposed for a stated gap is chosen inside it, or
    the message says none is. Alternatives a rider can choose between stay
    slice 11's (X-12, § *Backups a rider can choose between*) and R-04's,
    V2.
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
  every day's draft first. The draft's form is slice-11.md's *A day's stops
  in one form*.
- **The evening and the buffer in one unclear sentence.** «Szczawnica: 40
  min meal from 16:04, then a 1 h walk until 16:44 + 1 h. Both are locked,
  and day 1 ends 18:29 with the buffer. Day 1 has no finish time.» [36].
  Owner: «not sure what it means». «Locked» is the request's word for the
  rider's lines; «16:44 + 1 h» is a sum left undone; «no finish time» means
  no limit to check the end against; and the 45 min buffer sits between the
  ride's end and the evening (report: «riding done by 16:48, the day done by
  18:28»), which the sentence does not say. The report's half is
  slice-11.md § *The day line gives three end times*.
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
- **`--field` guessed and refused**, five times (`propose-stages`,
  `query-places`, `resolve-stops` twice, `query-ranking`): seen again for
  *`--field` rows over nested lists* and *One name for a ranking's list*.
- **Locked lines read twice.** `resolve-stops` refused readings that
  repeated the locked lines (`stop_lock_read_twice`, as designed); the
  planner then edited `stops/readings.json` by python, twice, to drop them.
  The refusal could name the lines to drop, or the reading skip locked
  lines itself.
- **Several places by name.** `query-places` takes one name; the planner
  looped it in python three times, for Szczawnica's walk options and
  Niedzica's neighbours. Several names, or a category within a span.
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
  21 failed. Whether the prefetch is worth its time at all is slice 10a's
  item 7 (a smoke run with it off).

## What it deliberately leaves out

- Any change to what a rider is asked or told: those go to the slice that
  owns the topic.

## Done when

To be written when the slice is designed.
