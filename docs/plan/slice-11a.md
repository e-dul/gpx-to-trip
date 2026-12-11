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
    as for several. D-02e and `--field`'s help amended with it.
- **One name for a ranking's list** (review § 2 issue 11).
  - **The problem.** `rank-candidates` calls it `top`, and `query-ranking`
    calls it `entries`. The planner used `topics.*.top.*` on
    `query-ranking` after using it on `rank-candidates`, and got
    `field_unknown`.
  - **Proposal.** One name in both responses.
- **A brief's paths all absolute, or all run-relative** (review § 2 issue
  13).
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

## What it deliberately leaves out

- Any change to what a rider is asked or told: those go to the slice that
  owns the topic.

## Done when

To be written when the slice is designed.
