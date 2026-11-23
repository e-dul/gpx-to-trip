# Slice 8e — stabilization: what the checks let through, and what went on without the rider

**Status: every group built** (package 0.31.0; § Group 1 to 5 as built);
the closing driven run is still to do, 4b's folded into it (owner,
2026-11-23).
Group 2 was reopened on 2026-11-22 and its design decided and built on
2026-11-23 (owner); group 3 was built the same day. Opened 2026-11-22
(owner). Its scope and designs were decided (owner, 2026-11-22, after each
task was checked against the code and replayed; task 18 added the same day).
Task 19 was added later that day as critical (owner); its choice was decided
and group 4a built on 2026-11-23. It
runs before slice 9, so the benchmark does not record these faults as
expected behaviour. Its place in the sequence is PLAN.md § Slice order.

## Why it is a slice

Runs 1–3 are slice 8c's closing runs on package 0.23.7:
`20261121T181202Z-single-day` (route 1), `20261121T184954Z-single-day-alt`
(route 2) and `20261121T192906Z-single-day` (route 1).

They closed `complete` while a hard-limit check read a shorter day than the
plan's, a run was closed on a plan the rider had not seen, and the rider's
minutes and open choices were settled without them. Checking those findings
against the code on 2026-11-22 found four more (N-1 to N-4). Slice 9's
analysis found five others, moved here the same day (owner): T-1, T-4 and T-6
to T-8, with this slice's side of what that slice asked to sync (Y-1 to Y-5,
Y-8). Answering this slice's open questions found two more (N-5, N-6), and
designing the report's timeline one more (N-7), and placing development
rules one more (N-8).

## Order of work

A task's number is its id and is cited from outside this file. The order is
this table's. Each group is a minor version: each changes what a run records
or what a check returns.

| Group | Tasks | Why here |
|---|---|---|
| 1 | 1, 3, 5, 18, 17, 16, then 14 | Correctness, and what the later replays read. 18 needs 5: its warning is invisible without it. 14 reads the status 16 gives, and 15's way out of a *fail* needs 17. |
| 2 | 4, 9 | One amendment to D-85, D-90 and A-12. |
| 3 | 8, 12, 11 | What a proposal says. 8 needs 5: an info is invisible without it. |
| 4a | 19, then 2, then 15 | What a run holds. 19 first: 2 confines workers to a run that is open, and 6 writes into the run before its close. 15 reads saved results alone, as 2 leaves them. |
| 4b | 6, then 7 | The rider's turn, after 4a. 7 reads what 6 writes, from the same close hook. Split from 4a (owner, 2026-11-23): no task of either reads the other's. |
| 5 | 10, then 13 | The stored shape last, since tasks 4, 11 and 12 replay recorded runs and 13 needs their inputs converted. 13's `replaces` is fixed before 10 is built: both define what editing a line is. 10 keeps the line order 18 reads. |

A replay here stops at the proposal it names. Tasks 4, 11 and 12 change
proposals, so a recorded run's later decisions may no longer apply: slice 9
extracts its scripts after this slice and reviews each divergence (Y-4).

## Tasks

1. **The limit check reads the whole day** (X-25, N-1, N-3).
   - The stops' `detour_min` counts in the recomputed day. On the six plans of
     runs 1–3 that closes the gap to `total_time_h` to 0.0 min (1.7–14.4 min
     today).
   - A missing buffer makes a hard time limit unverifiable: a warning where
     such a limit is set. It is not zero.
   - Missing elevation is flat in the profile and an undefined ascent is
     flat, each with a warning, so no limit has a case for it (owner,
     2026-11-22, reversing N-3's fix; 0.26.0). D-09 holds the rule.
   - A known lower bound already past the limit still fails.
   - An unverifiable limit is worded as one. Today it reads "Hard limits are
     respected, but 1 preferences are exceeded".
   - D-74 is amended.

   *Done when* a regression test fails each reproduced case on the old code
   (the detours, the buffer, the wording), one holds the lower bound, and one
   holds a track with gaps to the same profile as that track filled flat.
2. **Worker results inside the run, the hook confined to it** (X-11, N-2).
   - The path is `runs/<run>/workers/inbox/<worker>-plan-<N>.json`.
   - The hook anchors reads and writes to the project and to a run that is
     `in_progress`: a worker's Write does not pass `RunClosedError`. It exits 2
     on any error of its own: an exit 1 lets the call through, as malformed
     input does today.
   - Only `save-worker-result` takes a raw result in. `merge-research --result`
     and `validate-plan --worker-result` are removed, and both commands read
     the run's saved results. The skill uses neither flag, and refusing the
     inbox path alone would pass a copy from anywhere else.
   - The raw file is kept and listed in `artifacts`, with no document row. A
     repair is a new file beside it, never an edit: in run 3 the coordinator
     ran `sed -i` on the services result before saving it. No check can see
     that, so it is judgement, under a new `D-` entry.
   - D-17 and D-91 are amended. research-worker.md, which today refuses a path
     inside a run, changes with them, as do the skill, run-layout.md, tools.md
     and architecture.md.
   - Existing `<run>-results/` directories stay readable by `run_stats.py`.

   *Done when* tests cover a write outside the project, outside the run, into
   a closed run and through a symlink, and a hook error refusing the call, and
   neither command takes a result path.
3. **An amendment accepts a self-quoting field** (X-02).
   *Done when* `spare_time_taken` amends with no `stated` key, under test.
4. **The rider's stated minutes stand** (X-20; owner, 2026-11-23, its first
   build reopened: § Group 2 as built).
   - **A stop's own figure stands** over every rule's: an effort mark, a
     rhythm's minutes and `meal_minutes`. It is the rider's, or a source's
     they agreed to (D-90). A stated 0 is a figure like any other, never made
     1 (owner: "not creating exceptions and edge cases"). A line with no
     figure takes what the marks it holds are owed: the lock case, and task
     9's meal.
   - **The day promises totals, not each mark.** A fold costs nothing the
     day's other stops pay for. The breaks are read against the budget after
     the merge, each minute counted once and the meal's share first; a stop
     holding the meal mark is read against the meal's length. A meal line is a
     meal of its own figure, so the 20-min meal floor goes.
   - **A meal** is a `meal` line or the rule's meal mark, and `food` is a stop
     like any other. A break a meal holds is the meal's, the rider's as the
     rule's.
   - A fold is reported (`break_absorbed_by_rider_stop`) with both lengths and
     asks nothing. A shortfall is put to the rider at §4.1 or §10.
   - **Code gives facts and the agent words them** (owner, 2026-11-23). The
     issue's `detail` holds the minutes held, the model's figure and its
     assumptions. D-14 holds what the words must hold, the three choices (more
     time, reviewing those assumptions, or leaving it, with the day
     recomputed) and the approved wording as its example; procedure §4.1 binds
     the agent to it, and the skill maps the `detail` fields alone. No stop is named and
     no minutes are promised: an added 6-min break left a 5.9-min shortfall as
     it was or made it 19.9. The wording, on run 1 with Twierdza ridden past:

     > Your breaks total 35 min. The model suggests about 41 for this day:
     > 10 min for each of the 2 h 14 min of riding it counts (22), plus 5 min
     > per 200 m over 742 m of climbing (19). It doesn't count the last hour
     > of riding.
     >
     > You could add a break, change those assumptions if they don't fit you,
     > or leave it. If anything changes, I'll show you the recomputed day.

     It was approved with "Either change moves or resizes the other breaks",
     which is false under a timed rhythm and is gone.
   - D-55 already says nothing adjusts the minutes. D-14, D-85, D-90 and A-12
     are amended.

   *Done when*, under test or replay: run 3's proposal after request v5 holds
   Fort Ostróg and Twierdza both at 10 min, the day ending 16:39, with no
   floor finding; run 2's at stages v3 holds Dino in Zawonia at its own
   reading's 15 over `meal_minutes` 20; a stated 0 stands through a fold and
   under a rhythm; a snack does not take the meal;
   and a shortfall's message names no stop.
5. **The compact day carries its issues and daylight** (G-2, T-1). `day_rows`
   serves `propose-stages` and `adjust-variant`.
   - A request track that cannot be read is a warning with its own code in
     both responses. Today it is `ok`, the reason only in the stage document.
   *Done when* both responses hold both, and an unresolvable track warns,
   under test.
6. **The run keeps its dialogue** (owner, 2026-11-22: option a, a hook on
   `close-run`; **reversed after the build, 2026-11-23: no hook, a logging
   script the skill runs, in `scripts/`**, "otherwise it will get triggered
   all the time". The bullets on the hook below are the design it replaced;
   § Group 4b as built is what stands). A run holds tool calls and no conversation: in runs 1–3, 0 of
   the 17 planner messages the rider answered and 6 of the rider's 18
   multi-word messages were stored whole. The question behind X-19 and the
   challenge behind X-27 were in no file of their runs.
   - The hook is a PreToolUse hook in a new `.claude/settings.json`, never
     `src/`, and not in the skill's frontmatter: a skill's hooks are gone when
     its session is left, and a resumed run would close unchecked.
   - **It covers the run the command names, whatever started the session**
     (owner, 2026-11-22): a `close-run --status complete` of an open run under
     the project's `runs/`. The run is found by its id in the command's text,
     which all 31 recorded planning closes hold (`R=runs/<id>; … --run $R`).
     A command naming two open runs is refused and told to name one. **A
     command naming no open run under `runs/` passes untouched** (owner,
     2026-11-23): the 12 of 43 recorded `complete` closes naming none were
     all development sessions, 6 only holding the words (heredocs, a grep,
     survey scripts) and 6 closing a scratch run whose id was read from a
     file. Refusing them blocked development and caught no planning close.
     A run elsewhere, such as a replay's scratch copy, is untouched, and a
     closed one is `close-run`'s own refusal. `/plan-trip` is no trigger: 7 of 22
     recorded planning closes had none.
   - It reads the session's `transcript_path` and writes `dialogue.jsonl` into
     the run before it closes, replacing its own file where a refused close is
     tried again. An abandoned session runs the same script by hand.
   - It starts from `scripts/export_dialogue.py` (experimental, owner,
     2026-11-22), which reproduces the backfill: it takes a closed run and writes
     beside it. **It becomes one standard-library file,
     `.claude/hooks/close-run.py`** (owner, 2026-11-23), so a copy of
     `.claude/` carries it (Y-3), as the workers' hook does; run by hand, it is
     the abandoned session's export. `scripts/export_dialogue.py` goes and its
     test moves to `tests/repo/`. Still to build: the write inside an open
     run, the abandoned session, finding the run, a start without
     `/plan-trip`, and the record types below.
   - One row per text block, `{ts, role, text}`, `role` being `rider` or
     `planner`, verbatim, to the close from the last rider message at or
     before the session's first record naming the run (in runs 1–3 the
     `/plan-trip` call, whose arguments are the first rider row). Where the
     session did not create the run, the dialogue is marked partial. A rider's record is a user record with
     `origin.kind` `human` and no `isMeta`: task notifications and worker
     hand-backs are user records too. Left out: tool calls and results,
     thinking, sidechains, system reminders and IDE context blocks.
   - **A message queued mid-turn is the rider's too**: an `attachment` of type
     `queued_command`, `commandMode` `prompt`, human origin, no `isMeta`. This
     project's transcripts hold 34, none also stored as a user record, and the
     script drops them all. Task 7's questions during research produce them.
   - **A rejected tool call's feedback is a rider row**, its text the reason
     alone, without the harness's wording around it. Checked 2026-11-23: 5
     user records with `toolUseResult` "User rejected tool use", the rider's
     words inside the `tool_result` text, all in development sessions; runs
     1–3 had none.
   - The transcript is written asynchronously, so the closing turn's last
     planner text can be missing. The script's docstring says so.
   - **It works from a copy of `.claude/`** outside this project (Y-3): no
     absolute path, the project taken from `CLAUDE_PROJECT_DIR`. A headless
     session's rider record stays unverified: every record in this project's
     transcripts is from the VS Code entrypoint (checked 2026-11-23).
   - A new `D-` entry, since a run then holds the rider's words whole.
     `runs/` stays untracked; a dialogue is scrubbed before it becomes a
     fixture (run 3's holds a contact address research found).
   - Runs 1–3 were backfilled on 2026-11-22 as `runs/<run>-dialogue.jsonl`,
     beside the closed runs, from transcripts that may expire about
     2026-12-21.

   *Done when* `tests/scripts/test_export_dialogue.py` covers the backfill's
   cases and what is still to build (a queued message, a rejection's
   feedback, a session started without `/plan-trip` and one that did not
   create the run among it, the transcript found), a driven run closes with
   its dialogue in `artifacts`, and the export is no longer marked
   experimental.
7. **The rider's turn** (X-15, X-27, X-28, X-29, T-4). The last saved plan is
   accepted before the close, a question about a proposal ends the turn, an
   open choice is offered before it is saved, and what does not depend on
   research is asked while the workers run.
   - Task 6's export exits 3 where no rider turn follows the last successful
     `save-plan`, and the skill then does not close `complete`; a save in the
     same call as the close fails the same test. A test with one message and
     no rider therefore closes `abandoned`, or is given a second message.
   - **The rider can always end a run** (owner, 2026-11-22: "should be able
     to close/abandon run if I want to"). `abandoned` is never refused, by a
     check or by a missing call, and needs no turn. Their word to close is
     itself the turn `complete` needs.
   - **An answer that changes a stop is a request version before the close,
     and an unclear one is asked about** (T-4). Its measure is slice 9's
     planner case of a rider changing a 10 to 18: after task 4 run 3's «keep
     fort» question no longer arises (Y-1).
   - The export's check is necessary and not sufficient, since any turn
     passes it, and it is the skill's step, not enforced. Whether the turn accepts the plan, and the other four rules, are
     judgement, under a `D-` entry.

   *Done when* the export's test, over scrubbed fixtures of the three
   backfilled dialogues and their events, exits 3 for run 2's close alone,
   and each rule left to judgement names its `D-` entry.
8. **Daylight is a hint** (X-19; owner, 2026-11-22: "daylight should be a
   hint for user to potentially adjust, as very specific preference only
   considered in prose").
   - The planner gives it as a hint the rider may adjust the plan by, from the
     computed figures: never from memory, never as a question or a choice of
     finish.
   - What the rider says about daylight stays prose, in their words
     (`notes`), and the agent weighs it. No finish time or other typed value
     is derived from it, and no check reads it.
   - `finish_after_dusk` drops from warning to info, carrying the finish, civil
     dusk and sunset. The hint's words are D-75's, and the procedure's step
     binds the agent to them, as D-14 does for the floor (owner, 2026-11-23:
     code gives facts, the agent words them).
   - This answers engineering.md § *Daylight*'s open question: a day need not
     end in daylight, and `validate-plan` does not re-check it. D-75 is
     amended, the skill follows, and that section is deleted.

   *Done when* D-75 holds the rule, the severity and the three times are under
   test, and a driven
   run in which the rider mentions dusk records their words, no finish time
   from them and no question about daylight.
9. **A meal line without minutes takes the meal's length** (X-09; owner,
   2026-11-22): `kind: meal` takes `rider.meal_minutes`, else A-12's 30, with
   that figure's origin. `kind: food` stays as it is. D-85 and D-90, whose
   `none` row says no figure is zero, are amended.
   *Done when* both kinds are under test.
10. **A lock on a stop line** (X-10; owner, 2026-11-22). A lock identical to a
    stop line locks that stop and is read once; changing the line needs the
    release. D-55 and D-72 are amended.
    *Done when* one stop results and an unreleased edit is refused, under test.
11. **A re-plan says what it changed, and a settle stays in its window**
    (X-16, N-4).
    - `propose-stages` compares each variant with every stop of the last saved
      plan: place, position and minutes. Before a first plan there is nothing
      to compare, and `save-plan`'s `settle_not_carried` stays. A rider's stop
      is paired by its request line; a rule stop by the A-18 window that holds
      its old position, the test re-applying uses, and one with no such window
      is lost (owner, 2026-11-23).
    - A place a variant no longer holds is read by the window (A-18), never by
      `break_id`, which carries the riding time and changes with the speed:
      inside a break's window it can be re-applied (info, naming the break and
      what it holds now), outside every window it is out of reach (warning).
    - An affected break's options, A-18's best three, are in the response:
      `query-break` needs a selection and the question comes before one.
    - **The rider is asked before `select-variant`**, only where a place the
      saved plan held is lost or out of reach, or a rider's stop changed its
      minutes: which planned stops are kept, with the alternatives, a stop of
      their own with minutes among them. The rest is told: a rule break's
      minutes are never asked, since the day promises totals and placement
      promises no minutes (D-14, D-85; owner, 2026-11-23). A change the rider has just stated is not asked back. The question
      ends the turn (task 7).
    - **A settle outside its break's window is refused**, by the check `move`
      has: from the mark, inside the day, with no exception for a meal, an
      area or a researched place. Such a place is the rider's line with
      minutes, after their yes (D-60). No settle in the recorded plans lies
      outside, estimated from distance and each plan's speed.
    - D-60 and D-89 are amended. The procedure's §6 and the skill follow.

    *Done when* a settle of run 2's km 21.6 break onto km 82.7 is refused, and
    the owner's speed change is a test case. That case is run 2's plan v1 with
    only the speed changed, 16 → 20 km/h, on `1d-area-based`, reported before
    `select-variant`:

    | In plan v1 | At 20 km/h |
    |---|---|
    | Shelter, km 19.5 | can be re-applied, window km 16.6–26.6 |
    | Picnic, km 31.9 | told: no stop within its window now; the meal falls at km 40.0 |
    | Bus stop, km 48.0 | out of reach |
    | Dwór w Siedlcu, km 82.7 | out of reach |
    | Dino Zawonia, 20 min | 15 min |
    | Day ends 16:52 | 15:15 |

    Replayed on 0.27.0 (2026-11-23): request v5 with only the speed changed,
    stop candidates v6. Before group 2 the day ended 15:00.
12. **Spare time reads the preferred finish** (X-17; owner, 2026-11-22). The
    deadline is the nearest of `preferred_finish_time`, `max_finish_time` and
    the start plus `max_day_duration_h`, whether stated or derived (D-69).
    D-68 and D-74 are amended.
    *Done when* a replay of run 2 gives `ask` at stages v6 and v7 and run 1
    still gives `suggest`, each with its room as measured on the version built
    (taken before rounding, so not the deadline less the displayed day end).
    On 0.27.0 (2026-11-23): 98 and 70 min in the preferred variant, 99 and 71
    in the area-based one, and 24 min for run 1.
13. **Quotes per stop line** (X-31; owner, 2026-11-22). Each `mandatory_stops`
    line has a list of quotes, and code carries it across an amendment: an
    amended line names the line it `replaces`, as a release names its lock,
    and code carries that list and appends the new words.
    Keying by the line's text is not enough: in runs 1–3 the amendments edited
    an existing line 10 times (6 extended, 4 rewritten), and each would have
    dropped that line's quotes, run 3's meal at v3 and v4 among them.
    What is converted to replay is a script's inputs (the drafts and
    amendments), once, shared with slice 9's scripts. No run is migrated
    (D-48, Y-2).
    D-42 and D-69 are amended.
    **Widened to every list field** (owner, 2026-11-23, § Group 5 decided):
    `locked_decisions`, `start_time_overrides` (keyed by day),
    `stop_preferences` and `interests` share the fault. Moved from
    engineering.md's tool gaps, where it was marked V1?.
    *Done when* a replay of run 3's amendments, converted, keeps every earlier
    quote of the meal line byte for byte, and an amendment to one item of each
    other list field keeps the other items' quotes.
14. **A failed category stays failed** (T-6).
    - The report names it, as it names one not searched, and a `validate-plan`
      check warns (owner, 2026-11-22): the run may have no way to mend it.
    - A stop's search no longer lists it as searched: today
      `discovered_places` drops only `not_searched`, so a failure reads as
      searched with none found (D-04).
    *Done when* with `rest` failed on run 1's inputs the report and the check
    both name it, the verdict is a warning, and no stop's search claims it.
15. **An unanswered research plan fails** (T-7, Y-8; owner, 2026-11-22).
    - A `validate-plan` check fails, naming each topic with no saved result in
      the newest research plan of each day. Not every plan: run 1's v1 was
      superseded unanswered and would fail.
    - **Unanswered is no saved result, never a fact not found.** A result
      whose every claim is `not_found`, an empty one saying why and a topic
      not delegated (D-70) each answer it, so what is unavailable does not
      fail and the run can always mend a failure. No check reads a claim's
      status for this: in the 14 recorded results that hold claim statuses,
      119 of 206 claims are `not_found`, and 13 of the results hold one.
    - Measured over the 39 recorded runs, 19 with a research plan: none of
      their validations and none of their final states would have failed. The
      4 refused saves were each saved again before a validation.
    - The fail is a verdict and no new gate (N-5; owner: "complete as work is
      done, result is result"). The gate that exists stays (owner,
      2026-11-22): `complete` needs one `validate-plan` at exit 0 in the run,
      so a run whose every validation failed is mended or closed `abandoned`.
      D-06b is amended to say both, and that `abandoned` is always open.
    - `merge-research` uses the same rule, which is today's over the one
      newest plan. One check serves one day and slice 10's MD-3, whose
      multi-day scenario is that slice's. D-71 is amended.
    *Done when* run 1's inputs without worker results fail naming both topics,
    each of the three kinds of answer above passes the check, the three
    recorded runs name none, and a two-day case with day 1 unanswered is
    refused at the merge.
16. **An unconfirmed empty answer is not a zero** (T-8; owner, 2026-11-22).
    - The confirmation is a request like any other: one retry, then the
      category is failed (task 14), uncached. No third status.
    - **The event log shows it.** An `overpass_query` event lists its
      attempts and each one's outcome, for any retried request. Today it holds
      the last outcome alone, so an answer after a 504 logs as one that came
      first time.
    - `_confirm_empty`'s docstring follows, and D-20 is amended.
    *Done when*, on route 2's second `food` query answering empty, then 504:
    an answer on the retry gives all 34 places, a second empty gives a
    confirmed zero for that part, a second 504 gives `food` failed and no
    cache entry, and each event lists its three attempts.
17. **A plan with two topics without candidates saves** (N-6; owner,
    2026-11-22). `_write_not_delegated` reassigns `document` in its loop, so
    the second topic crashes after the plan is saved.
    *Done when* a two-topic test saves both not-delegated results and merges.
18. **Stops taken one after another arrive one after another** (N-7; owner,
    2026-11-22).
    - Off the ride, at either end (D-39's 100 m), the request's line order is
      the order of arrivals, rows and detours. A lock read once (task 10)
      keeps its stop line's place in that order.
    - **At one position mid-ride the break comes first** (owner), then the
      rider's lines in their order. No stop counts its own minutes, and the
      order does not depend on a rounded `after_h`.
    - Hours are read at that arrival. The day's totals do not change.
    - D-39 is amended. `arrival_times`' docstring follows, and so does the
      name of `test_an_addition_at_the_same_mark_is_one_break_with_the_stop`:
      its assertion already is break first and stays.

    *Done when*, under test or replay: run 1's Żabka arrives 15:39 and, closing
    at 15:00, warns in the response; two after-ride stops 70 m apart follow
    each other; two visits before the ride, listed at km 0.08 then 0.0, are
    printed in that order with rising arrivals; two rider stops at one
    position mid-ride follow each other; and where a break is settled or
    matched onto a rider's stop at km 10, 20, 30 and 40, at 15 km/h, the
    rider's stop arrives the break's minutes after it in all four.
19. **A closed run takes no write** (N-8; owner, 2026-11-22: critical, in
    this slice).
    - It covers every path N-8 lists: the event log, the notes, the exported
      tracks and a `--profile-out` inside the run. A refusal comes before the
      first byte, so a refused `export-days` leaves no track and a refused
      close no `run_closed` event.
    - The closing call still records itself: today its `tool_call` is appended
      after the status is set, so a guard on `append_event` alone would lose it.
    - **Decided (owner, 2026-11-23): (b), a read command is refused as
      `run_closed`, one rule for every command;** inspecting or validating a
      finished run takes a copy reopened. Rejected: (a), answering and logging
      nothing, which adds a case at each unguarded writer, at both logging
      callers and for the closing call's own record. D-06a's one event per
      call is amended to open runs, and D-47 to the check before the command.

    *Done when* a test runs every subcommand that takes `--run` on a closed
    run and finds each file byte for byte as it was, and a normal close still
    logs `run_closed` and its own `tool_call`.

## Group 1 as built

Replayed offline on copies of runs 1–3, 0.24.0 against 0.25.0.

| Task | Before | After |
|---|---|---|
| 1 | six plans 1.7–14.4 min short of their day; run 3 v2 passes 16:43, and 16:15 with no buffer; run 2 v1 passes 16:30 with no ascent | 0.0 min; 16:43 fails; no buffer warns at 16:15 and fails at 12:00; no ascent is checked as flat, with a warning (0.26.0) |
| 3 | `amend_change_unaccounted` | saved |
| 5 | no day issues, `sunset` alone; no track: `ok` | both, +13–16% response bytes on single-day runs; no track: `request_track_unreadable` |
| 18 | run 1's Żabka 14:09, `open` | 15:39; closing 15:00 it is `shut`, with the warning in the day's row |
| 17 | `AttributeError` | two results saved and merged |
| 16 | empty, 504: 13 `food`, no attempts logged | 34, a confirmed 13, or `failed` and uncached; three attempts each |
| 14 | run 1 with `rest` failed: neither names it; run 2 with `food` failed: 2 searches claim it | the report and the check name it, exit 0 with the warning; no search claims it |

Of the recorded proposals 16, in 4 runs, are readable: on their 32 days no
total and no verdict changed, and the one arrival that moved is run 1's Żabka.

Decided while building, open to the owner:

- A day row's `daylight` replaces its `sunset`, and its issues carry no
  `detail` (D-02d).
- A stop's `not_searched` takes a failed category, the note saying which
  failed: no field was added.
- `overnight` failed on a request of more than one day is refused at the
  proposal (`overnight_not_searched`, worded as a failure), where it was
  staged as a route with no area.
- The report's and the check's pass is the stage proposal's. The lookup took
  the stop candidates', so a mended failure would still have warned.
- The report's backups say where `food` or `supplies` failed.

Seen, not built:

- The recheck reads a day without its overnight detour (D-49), which the
  proposal times and limits: task 1's gap, on multi-day plans.
- A soft finish over an unknown buffer still reads as respected: task 1
  names hard limits.
- A zero cached unconfirmed before 0.25.0 is served up to seven days.
  `--refresh` clears one; a cache-format bump would empty the replays' cache.
- `query-places`' stretch view counts a failed category as unserved beside
  its `unknown`.

## Group 2 as built

Built on 2026-11-22 and reopened the same day (owner: "it needs more
attention to take higher level decisions" rather than adding edge cases).
Decided on 2026-11-23 from the proposal below, and finished the same day,
package 0.27.0 still.

### What the first build got wrong

**The merge decides by position what only minutes can justify.** A stop of the
rider's removes a rule stop by standing near it (the fold) or ahead of it (the
clock's reset), however short it is. Until 0.26.0 the fold hid most of this by
lengthening the rider's stop to the mark's minutes, which was X-20's fault.
The first build removed the lengthening and left the removal.

Measured on both versions: one stated stop at each half km (158 positions) of
a flat 80 km day at 20 km/h, default pacing, against that day without it.
*Covered* adds a 40-min visit at km 70, which meets the floor.

| Stated min | A rule stop removed, both versions | of them by reset alone | Less time off, 0.26.0 | Less time off, first build | Worst, first build | Less and unwarned, first build | the same, covered |
|---|---|---|---|---|---|---|---|
| 0 | 63 | 0 | 21 | 63 | −45 min | 0 | 42 |
| 1 | 82 | 39 | 11 | 43 | −44 min | 0 | 22 |
| 10 | 82 | 39 | 11 | 43 | −35 min | 0 | 22 |
| 20 | 82 | 39 | 11 | 21 | −25 min | 21 | 21 |
| 30 | 82 | 39 | 11 | 11 | −15 min | 11 | 11 |

How it got through, for lessons.md at the close:

- "A stated 0 is a figure like any other" was designed on a 0 that nothing
  folds into, and contradicted "between two figures of the rider's the longer
  stands", under which a place ridden past became a 5- or 20-min stop.
- Task 4 reasoned about breaks; the same rule let a short visit take the
  30-min meal, which was patched with a warning.
- The unit tests restated the rules, the 16 replayed proposals lacked the
  inputs, and 40,000 random days took 0.26.0 as the oracle, which held the
  same fault. A sweep over the whole input range found it (slice 9 §
  *Input sweeps*).

### Decided (owner, 2026-11-23)

Each answer is one rule for every stop, length and mark; the method was
engineering.md § *Logic review under regression tests*, each rule written in a
sentence, then swept and replayed in scratch before any text changed.

1. **The day promises totals, not each mark.** The owner's X-20 decision
   already answered it: in run 3 at stages v5 Fort Ostróg holds a break mark
   owed 18 min and gives 10, and the decision was 10, no floor finding and a
   16:39 end, the day's other stops (58 min against about 35) paying for it.
   Under "each stop" that day would need 8 more minutes or a warning. A lost
   break is not the fault; time lost unwarned is. Where stops go stays
   positional: placement is the agent's and promises no minutes.
2. **A stop's own figure stands** over every rule's, a rhythm's minutes and
   `meal_minutes` included. A line with no figure takes what the marks it
   holds are owed.
3. **A meal has no floor of its own**: a meal line is a meal of its own
   figure, as a stated rest rate is the breaks'. A stop holding the meal mark
   is read against the meal's length; each minute counts once, the meal's
   share first.
4. **A meal** is a `meal` line or the rule's meal mark; `food` is a stop like
   any other. A break a meal holds is the meal's, the rider's as the rule's.
5. **Code gives facts and the agent words them.** The floor's rule and the
   approved wording, without its false clause, are D-14's; A-12 keeps its
   figures; procedure §4.1 cites D-14; the skill maps the `detail` fields
   (owner, 2026-11-23, by docs/documentation.md's layers: a fill-in template
   naming response keys fits no layer whole).
6. The first build is kept, amended by 1–4 in `schedule.py`, with
   `min_meal_minutes` removed from the rest model.
7. D-14, D-85, D-90 and A-12 are rewritten in one pass with the answers.

Withdrawn on 2026-11-22 as patches on one case each, and not taken: "a stated
0 takes no part in the merge", "only `kind: meal` replaces the meal mark" (4
is one definition used everywhere, and the meal mark still folds into any
stop by position) and "can move or resize".

### As built

**Sweep**, as above, over attraction, food and meal kinds × no figure, 0, 1,
5, 10, 20, 30, 60 min × default pacing, a 5-min rhythm every hour and
`meal_minutes` 20. The prototype and the final code give the same result in
every case.

| Relation, cases of 158 | First build | Final |
|---|---|---|
| a stated figure changed (0 → 5 under the rhythm, 0 → 20 under `meal_minutes` 20) | up to 67 | 0 |
| less time off, unwarned, attraction or food | up to 118 (food, 20 min) | 0 in every pacing |
| less time off, warned (0 min 63, 1–10 min 43) | the same | the same: a total accepts it |
| warned with no time lost ("Your meal is 0 min" for a snack) | up to 59 | 0 |
| rule stops removed by a `food` stop of 1–60 min | 130 | 82, an attraction's |
| a `meal` line stated under the meal's length, unwarned | 0 (warned under 20) | 118 (1–20 min), 99 (0) |

The last row is decision 3. Under the 5-min rhythm the base day already
warns, so the unwarned relation sees nothing there.

**Replay** of every proposal of runs 1–3, 14, each with its own request and
the newest stop candidates written before it (a stage document records its
request as a path and not its candidates), 0.26.0 against the final code. 4
are unchanged: run 1 v2, run 2 v1 and v2, run 3 v3. Corrected 2026-11-23: the
first replay read the request only where it was an object, so every proposal
took the newest, and run 2 v3–v5 read as unchanged.

| Proposal | 0.26.0 | Final |
|---|---|---|
| run 1 v1 | meal 14 and a floor warning, 15:50 | 30, no warning, 16:06 |
| run 2 v3, v4 | Dino in Zawonia 20, four breaks of 12, 17:17 | 15, breaks of 15, 17:24 |
| run 2 v5 | Dino 20, three breaks of 15, 17:21 | 15, breaks of 19, 17:28 |
| run 2 v6, v7 | Zawonia 22 (`effort`), 15:29 and 15:56 | 15 (`rider`), 15:22 and 15:49 |
| run 3 v1, v2 | Fort and the third break 12 each, at Krzyż pokutny (0.4 min out), 14:58 | 18 each, at Grodzisko (17.3 min out), 15:27 |
| run 3 v4 | Fort 18, 15:43 | 35, 16:00 |
| run 3 v5 | Fort Ostróg 18 (`effort`), 16:47 | 10 (`rider`), Twierdza 10, 16:39, no floor finding |

Run 2's v3–v5 follow decisions 2 and 4: Dino holds the meal mark, its own
reading's 15 stands over `meal_minutes` 20, and the break it holds is the
meal's, so its share goes to the other breaks; each day ends 7 min later.
Run 3's v1, v2 and v4 are new in the final, by decision 4: the rider's meal
line holds a break mark, whose share now goes to the rule's breaks rather than
out of the meal's 30, as a break the rule's meal holds already did. A longer
break then reaches a farther place: Grodzisko weighs 3.25 against Krzyż's
3.0, and a break takes only a place whose detour fits its own length.

**Tests:** 1453 pass. Rewritten for the decisions: the meal's length and no
floor (3 tests), a stop's own figure over a rhythm and `meal_minutes`, the
shortfall's facts in place of its wording, a short meal against 30. Added: a
line with no figure takes what its marks are owed, a snack is not the meal, a
minute counts once.

Decided while building:

- The rounding tolerance counts every stop holding a rounded share of the
  budget: the rule's breaks, and a line with no figure that took a break's. A
  stated length holds none. A test found the second.
- A meal line holding the day's only break mark leaves no rule break to take
  its share, so the day is short and warns: on a 41 km day, a 15-min meal
  line at km 20.5 against a 10.5-min budget. It follows from 3 and 4; the
  effort model's own-day test now says when.

Not verified: a driven run, a multi-day replay, the fourth run the first
build replayed, and the 38 recorded proposals that load on neither version.

Seen, not built: the placement half of decision 1, left out of this slice
(§ What it deliberately leaves out).

## Group 3 as built

Built on 2026-11-23, package 0.28.0. Replayed offline on scratch copies: every
proposal of runs 1–3, 14, each with its own request, the newest stop
candidates before it and, for the comparison, the plan newest before it.

| Task | Case | Before | After |
|---|---|---|---|
| 8 | `finish_after_dusk` | a warning, its message advising lights | an info carrying the finish, civil dusk and sunset; D-75 holds the hint's words |
| 12 | run 2 v6, v7 (soft 17:00) | no entry | `ask`, 98 and 70 min (preferred), 99 and 71 (area-based) |
| 12 | run 1 v1, v2 (hard 17:00) | `ask` 54, `suggest` 24 | the same |
| 12 | run 3 v2–v4 (soft 16:36, derived) | no entry | `ask` 69–86, then `suggest` 36 at v4 |
| 12 | run 2 v3, v4 | no entry | `suggest`, 8 min |
| 11 | run 2's km 21.6 break settled onto km 82.7 | applied, `ok` (N-4) | refused, `settle_beyond_stretch`: 183 riding minutes from its mark |
| 11 | run 2 v6 against plan v1 | nothing before `save-plan` | Shelter re-applicable (window km 16.6–26.6, with the break's options), the bus stop and Dwór w Siedlcu out of reach, Dino 20 → 15 asked; the day's end told |
| 11 | run 2 v7 against plan v2 | nothing | Dino 22 → 15 asked; Platforma re-applicable in the area variant |
| 11 | run 3 v5 against plan v1 | nothing | told: Fort Ostróg 18 → 10, now the rider's line, and the day's end |

No recorded day ends after civil dusk, so no replay shows task 8's info. Its
unit test holds the severity and the three times. Tests: 1463 pass, 12 added
(8 for the comparison and the settle, 2 for the deadline, the dusk test
rewritten). Two settle tests had placed their café 18 riding minutes from the
meal's mark and now place it inside the window.

Decided while building:

- The comparison goes into each day's issues, as the floor does: a day row
  carries the code, severity and message, so a message names the break, what
  it holds now and its options, and the detail stays in the document.
- A stop holding the plan's place is that stop's counterpart, whatever placed
  it: run 3's rule break at Fort Ostróg became the rider's line there, which
  is told and not reported as a lost place. The window pairs a stop that had
  no place.
- A last saved plan that cannot be read is `plan_unreadable`, a warning, and
  nothing is compared.
- A settle's reach is the place's position along the route against the
  break's mark, as a move's kilometre is: `settle_beyond_stretch`,
  `settle_outside_the_day`.
- The comparison is a module of its own, `replan`, rather than more of
  `stages`, already over its budget; it adds no type.

Decided after the build (owner, 2026-11-23): **task 11's picnic row keeps one
pairing rule.** Plan v1's meal at km 31.9 has no stop within its window at 20
km/h, where the meal falls at km 40 and its window is km 35–45, so it is told
as "has no stop within its window now" and the table follows. Pairing by kind
and order would mis-pair breaks whose count changes with the speed, and the
nearest stop of the kind could pair two old breaks with one new; the response
shows the meal at km 40 either way.

Not verified: a driven run (whether a planner tells dusk as the hint, asks
before `select-variant` and ends the turn), a multi-day comparison, and the
settles of recorded adjustments other than N-4's against the new window.

## Group 4a as built

Built on 2026-11-23, package 0.29.0, after the owner's go ("implement group
4a, follow recommendations"). Tests: 1477 pass, 14 added or rewritten (two
for the gate, three CLI and two unit for the research check, two for the
removed flags, the hook's file rewritten on a real project and run). Replayed
offline on scratch copies of run 1.

| Task | Case | Before | After |
|---|---|---|---|
| 19 | every subcommand taking `--run`, on a closed run | `query-ranking` logged, `append-note` wrote, `export-days` wrote tracks, a second close logged `run_closed` (N-8) | each refused `run_closed`, the run byte for byte as it was (test over the parser's commands; replayed on run 1's copy) |
| 19 | a normal close | `run_closed`, then its `tool_call` | the same |
| 2 | a worker's write | anywhere matching `*-results/<worker>-*.json` (N-2) | only at the `output_path` of one of its own briefs in an open run of the project, symlinks resolved |
| 2 | a hook error | exit 1 lets the call through | exit 2 |
| 2 | `merge-research --result`, `validate-plan --worker-result` | a path from anywhere | removed: both read the run's saved results |
| 15 | run 1, plan v1, with its saved results | no check | `research_answered` passes |
| 15 | run 1, plan v1, worker-result rows removed | 19 of 20 pass | `research_answered` fails naming research-sights and research-services |
| 15 | the 7 recorded runs whose research plans have manifest rows | — | none names an unanswered topic, runs 1–3 among them |

The 12 other runs holding a research plan predate manifest rows (0.1.0–0.5.0)
and read as holding none, as the merge reads them.

Decided while building:

- The gate is in `main`, before the handler, through
  `Run.refuse_if_closed`, which the write guard now calls; `validate-plan`'s
  branch reporting a closed run as `validation_not_recorded` became
  unreachable and went, D-66 with it.
- A brief's `output_path` is absolute, so the worker and the hook read one
  path whatever directory the run was named from. `save-research-plan`
  creates the empty inbox.
- The hook reads the run's own brief and result by the same rule: a read of a
  run file needs an open run, so a closed run refuses a worker's read too.
- The research check is `research_answered`: fail with topics, pass, or
  unverifiable (warn) without `--run`, the shape of the other two run checks.
  `research_topic_unanswered`'s detail gains `day`. The merge's row drops its
  always-null `result` parameter.
- A repair file is named `<worker>-plan-<v>-repair-<k>.json` (D-96).
- `run_stats.py` counts `workers/inbox/` with the worker results, as it does
  `<run>-results/`.

Seen and not built:

- `--field` on a refused call replaces `run_closed` with `field_unknown`, as
  on any error carrying no data: the caller never reads why it was refused.
  It predates this group.
- A run created with `--runs-dir` outside the project refuses every worker
  call: the hook anchors to the project.
- 7 of the 38 closed runs took events after their close: lesson notes in
  `20261103T090811Z-rest-probe` and `20261103T091829Z-bins-check`; notes and
  `propose-areas` in `20261103T173718Z-single-day`; a second close with
  `assemble-day`, `save-plan` and `validate-plan` in
  `20261104T165920Z-single-day`; one query each in `20261116T161840Z`,
  `20261116T191702Z` and `20261120T075846Z` (`-single-day-alt`). For slice
  9: § Appendix.

Not verified: a driven run, the only evidence that the harness passes
`CLAUDE_PROJECT_DIR` to a worker's hook and that a worker's Write lands in
the inbox; a multi-day research merge through the commands (its rule is unit
tested).

## Group 4b as built

Built on 2026-11-23, package 0.30.0. First built as a PreToolUse hook on every
Bash call; the owner reversed that the same day ("otherwise it will get
triggered all the time"): `scripts/export_dialogue.py` is a logging tool the
skill runs before the close, and `.claude/settings.json` holds no hook. Tests:
1486 pass, 16 in `tests/scripts/test_export_dialogue.py`.

| Task | Case | Before | After |
|---|---|---|---|
| 6 | runs 1–3, exported again from their transcripts | the backfills, 19, 29 and 35 rows | the same rows, byte for byte, with the new start rule |
| 6 | a queued message, a rejection's reason | dropped | rider rows |
| 6 | a session without `/plan-trip`; one begun after the run | refused | starts at the rider's message before the run is named; a `note` row marks it partial |
| 6 | an open run | refused | `dialogue.jsonl` written into it, replaced on a rerun; the session found as the project's newest transcript naming the run |
| 7 | runs 1–3, on reopened copies with each transcript cut at its close | all three closed `complete` | run 2 exits 3 (no rider message in the 29 s after plan v3); runs 1 and 3 exit 0 |
| 7 | the same from the scrubbed fixtures | — | the same, in the test |

Decided while building:

- Exit 3 for no rider turn after the last saved plan, as `validate-plan`'s
  "the checks ran and did not pass"; 1 where nothing could be exported. The
  file is written either way.
- One `note` role marks a partial dialogue, as its first row, rather than a
  field on every row: the session began after the run's `created_at`.
- The fixtures hold each row's time and role, and the run's `new-run` and
  `save-plan` calls: the rider's words and what research found stay out of the
  repository. The test builds a transcript from them.
- D-97 sits in runs.md, now over its line budget (a warning), as is the skill
  by one line.

What the reversal leaves: nothing enforces the export or its check, so a
close the skill's step was skipped for keeps no dialogue and is not stopped.
The hook's cases for a command naming no run or two, and for a save chained
with the close, went with it; the last is caught by the turn test.

Not verified: the driven run of task 6's *Done when*, which alone shows the
script finding the live session's transcript and a closed run listing
`dialogue.jsonl` in `artifacts`; whether the transcript holds the rider's
last message when the export reads it (written asynchronously); a headless
session.

## Group 5 decided

Owner, 2026-11-23, each by the recommendation put with it.

1. **Quotes are a record field of their own**, request field to item to
   its list of quotes; `stated` keeps one text per scalar field. No request
   field changes shape: the lines stay strings for every reader.
2. **Task 13 covers every list field** (above), one quote shape for all.
3. **`replaces` is stored in the record**, as `released` is, so a later
   reader sees which line became which.
5. **Run 3's converted amendments are a committed fixture**, scrubbed as
   testing.md §8 has it (place names, figures, the rider's stop wording; no
   contact data), shared with slice 9's scripts. Rebuilt from v1–v5's
   differences, since the run kept no amendment input.
6. **4b's driven run is the slice's closing run**, after every task.

4. **`replaces` says which line it is, the place fields whether the choice
   still holds** (D-55): a decision moves to the line that replaces its own,
   followed across request versions, where that line reads the same place
   fields. The search for exactly one line sharing them goes, and with it
   its two cases (two lines sharing the fields, a line another decision
   claims). A full save that edits a line naming no `replaces` drops the
   decision with `stop_decision_not_carried`. In runs 1–3 every decided line
   later edited also moved its place, so each drop stands.

## Group 5 as built

Built on 2026-11-23, package 0.31.0, task 13 then 10. D-99 is new; D-42, D-55,
D-69 and D-72 are amended. Tests: 1498 pass (13 new, one rewritten and one replaced, in
`tests/unit/test_request.py`, `tests/unit/test_resolve.py` and
`tests/cli/test_cli_places.py`); ruff clean.

| Task | Case | Before | After |
|---|---|---|---|
| 13 | run 3's v1–v5, converted (`tests/fixtures/requests/20261121T192906Z-single-day.json`) and replayed | the meal line's quote rewritten at v3 and v4, «(project default 30 min)» and two options lost | the replay rebuilds v5's request; the meal holds its v1, v3 and v4 words in order, byte for byte |
| 13 | a day added to `start_time_overrides`, a second lock | the other day's and the first lock's quotes dropped | kept; a day whose time changed needs words |
| 13 | a new or edited item with no words | an edited line passed on the old whole-field quote | `amend_change_unaccounted`, naming the item |
| 13 | a list field quoted whole in `stated` | accepted | `request_list_quoted_whole` (error) |
| 13 | `replaces` naming no edit (7 rules, 6 under test) | — | `request_replacement_invalid`, each with its reason |
| 4 | runs 1–3, every recorded `resolve-stops` after a decision, replayed on scratch copies with 0.30.0 and 0.31.0 | run 2's Dino carried at v5–v9, run 3's meal at v3; 3 dropped (run 1 v3, run 3 v4 and v7) | the same, the drop's reason reworded |
| 4 | an edit named by `replaces`, through two request versions | carried by the place-field search | carried along `replaces` (CLI test) |
| 4 | two lines sharing the decided place's fields | dropped as ambiguous | carried to the one `replaces` names |
| 4 | an edit `replaces` does not name, a moved place | carried where the fields matched / dropped | dropped, `stop_decision_not_carried` / dropped |
| 10 | a lock identical to a stop line | read as a second stop (X-10's workaround kept the lock as a quote) | one stop; reading the lock too is `stop_lock_read_twice` |
| 10 | the locked stop line edited, its lock kept | accepted | `request_locked_stop_edited` until released |

Decided while building:

- The quotes are `RequestRecord.quotes`, field to item to quotes, and the
  amendment's `quotes` holds only the new words. A quote already held is not
  appended twice.
- `replaces` applies to `mandatory_stops` and the two preference lists, not to
  `locked_decisions` (a reworded lock is a release and a new lock, D-72) nor to
  `start_time_overrides`, keyed by its day.
- `declined_places`, `interest_categories` and `extra_categories` stay quoted
  in `stated`: their items are values mapped from the rider's words, not lines
  of them.
- The whole-field refusal is in the review, not the model, so a recorded run's
  record still loads for a replay; it cannot be amended (no run is migrated).
- `save-request`'s response adds `quoted_items` and `replaces`, and its
  message counts the quoted items.
- An edit's edit is followed to its last line; an intermediate line is not a
  key of its own, since a decision read at that version follows only the
  versions after it.

Seen and not built: `src/gpx_to_trip/request.py` is past its 1000-line
budget at 1053 (a warning), as are the skill (827, budget 817), D-55 (95
lines) and request.md. A split of the provenance checks from the amendment is
the obvious cut.

Not verified: the closing driven run, which alone shows a planning agent
writing `quotes`, `replaces` and a lock on a stop line from the skill's text.

## What it deliberately leaves out

- Research quality (9b), the other tool gaps and the cost (9c).
- **Where the day's breaks fall** (owner, 2026-11-23: out of this slice).
  Group 2's totals settle the time and not the spacing: a stop of any length
  holds a mark within A-18's window, and one placed before a mark is due
  resets the clock. On the sweep's 80 km day a stated stop removes a rule stop
  at 63 positions at 0 min and 82 at 1–30 min, 39 of them by the reset alone,
  every loss now warned. And a mark just beyond the window does not fold (X-28's
  second half): run 3's v1 settled the km 15.0 rest on Fort Ostróg at km 17.8,
  1.7 km before the rider's fortress stop, and held three of four stops in km
  17.8–22.8. Rejected for now: a stop holding a mark only where its minutes
  cover it (against the owner's Fort Ostróg at 10), a settle near a rider's
  stop folding into it (couples settle and merge, unswept), a minimum gap (a
  constant fitted to one run). Slice 9's input sweeps are the method, its
  candidate relation stop spacing against the longest gap. Tracked in
  engineering.md § *Where the day's breaks fall*; the owner's simpler rule for
  what a re-plan asks, by origin, in § *A stop the model placed may shift with
  the model*.
- A close gate on the last plan's verdict (N-5; owner, 2026-11-22: "complete
  as work is done, result is result"), and counting a failed validation as
  the call `complete` needs (owner, the same day).
- Hours read before the detours of the earlier stops are added (D-86's "a
  few minutes earlier"): 11 min in run 2, its Żabka read at 14:47 for an
  arrival of 14:58. Seen while checking N-7, not decided.
- A check that a reading's minutes are in that line's own words (X-20's
  Zawonia 15): D-55's rule, the agent's judgement.

## Done when

The tasks above hold, and one driven run, its script holding a message during
research, a mention of dusk, a break folded into a timed stop, a change of
speed and a correction after the last save, closes on a plan version the rider
accepted, every length the rider stated standing as task 4 has it, with its
dialogue inside and no worker file beside the run.

## Evidence

### Runs

| # | Run | Package | Route | Session | Shape |
|---|---|---|---|---|---|
| 1 | `20261121T181202Z-single-day` | 0.23.7 | `example/single-day.gpx`, 64.7 km, 838 m | `30483ac8` | One day, six rider stops, no rule breaks, no adjustment. Request v1 → v2 at §4.1, research plan v1 → v2 (departure notes only). Plan v1 validates at exit 0, 19 of 20 checks pass. Closed complete. |
| 2 | `20261121T184954Z-single-day-alt` | 0.23.7 | `example/single-day-alt.gpx`, 96.2 km, 241 m | `3e77d866` | One day. Seven request versions, the last three §10 corrections: the rider's speed, two then five rider visits added, the visits' minutes changed. Research plan v1 only, built on request v4. Three plans, each validating at exit 0 with 18 of 20 checks passing. Closed complete on v3 before the rider had seen it (X-15). |
| 3 | `20261121T192906Z-single-day` | 0.23.7 | `example/single-day.gpx`, 64.7 km, 838 m | `988a1da9` | One day, Sunday 22 Nov (a non-trading Sunday in Poland, sunset 15:59). Five request versions: v2 a worked-out dusk finish, v3 the meal place at §4.1, v4 the tour minutes and an added stop at §5, v5 one §10 correction (stops spread along the route, a 60-min walk after arrival). Research plan v1 only, built on request v3. Two plans: v1 validates 19 of 20, v2 18 of 20, both with warnings. Closed complete on v2 after the rider accepted it («keep fort, otherise plan is ok»). |

### Issues

| Id | Issue | Runs | Note |
|---|---|---|---|
| X-25 | **`validate-plan` and the plan disagree on the day's end.** `hard_limits_respected` puts the end at 16:39; plan v2's `day_end_time` is 16:47. `validate.py` recomputes `riding_time_h` from the speed model without the stops' `detour_min`, about 7.8 min here, which `propose-stages` counts (D-86). | 3 | The check is wrong, reproduced 2026-11-22: with `max_finish_time` 16:43 that plan gives no error. A check that recomputes a figure the plan carries can disagree with the plan it passes. |
| X-11 | Worker results are written outside the run, to `<run>-results/` (D-17, D-91, `.claude/hooks/worker-paths.py`). The directory outlives `close-run`, and neither the manifest nor a copy of the run carries it. | 1, 2, 3 | Seen again in runs 2 and 3. The fix is task 2. |
| X-02 | The skill says `spare_time_taken` has "no `stated` key of its own". `save-request --amend` refuses one without it (`amend_change_unaccounted`). | 1 | The tool is wrong, reproduced 2026-11-22: `amend_record` does not read `SELF_QUOTING_FIELDS`, which the record's own review does. |
| X-20 | **A rider stop's minutes were replaced without asking.** The line "then also Dino in Zawonia" was read at 15 min. After the fold it became 20 min (the meal mark), then 22 min at `minutes_origin: effort` once the rest mark folded in too. The rider did not see that the stop had changed. | 2, 3 | D-85: the longer length wins. Related to X-09. Run 3: the rider's «Allocate 10min for Twierdza and Fort each» gave Fort Ostróg 18 min (`minutes_origin: effort`), because the 1-h rest mark folded into it. No issue was raised. The coordinator put the rider's decision back to them as a question and read «keep fort, otherise plan is ok» as 18. The owner, 2026-11-22: both Fort and Twierdza at 10 was their decision. No rest was short: their stops count toward A-12's floor, 58 min against about 35. Run 2's 15 was itself a misreading: that line states no minutes (D-55). |
| X-15 | **The run was closed on a version the rider had not seen.** The rider wrote "make 5min stops into 10min, and propose something at end of route. Other than that lock that plan in", then picked the Żabka over the proposal. The coordinator then built v3 (its own choice of Żabka, new times, Zawonia at 22 min) and validated, exported and closed it in one turn without asking. The owner's words: "why run was closed with changes I didn't approve?" | 2 | The skill's §10 asks for acceptance before closing; nothing checks it. The fix is task 7. **Not repeated in run 3**: plan v2 was shown with its open question, and the run was closed on the rider's reply. X-27 is the same failure one step earlier. **Left out of slice 8c** (owner, 2026-11-21): not consolidation, and fixed with the other skill items here (X-15, X-27, X-28, X-29). |
| X-27 | **The coordinator answered the rider's challenge and went on in the same turn.** The rider asked «"Ride past everything else on the way" why this is a suggestion?». The coordinator answered, then saved v4 with its own pick and built and reported plan v1 before the rider could react (owner: "got answer but no option to react"). | 3 | A rider's question about a proposal ends the turn, with the options laid out. Neither the procedure nor the skill says so. The same shape as X-15, earlier in the run. **Left out of slice 8c** (owner, 2026-11-21): not consolidation, and fixed with the other skill items here (X-15, X-27, X-28, X-29). |
| X-28 | **The coordinator filled an open choice itself, and the proposal clustered the stops.** For «+20 for something interesting close» it picked Srebrna Góra village. With the 1-h rest break placed at Fort Ostróg (km 17.8), 1.7 km before the rider's fortress stop (km 19.6), the mark did not fold, being outside A-18's 15-min window. Plan v1 held three of four stops in km 17.8–22.8. The rider corrected it: «most stops are planned in first ~22km, this is not right». | 3 | A rider-visible pick is asked or offered, not taken. Whether a rule mark should fold into a rider stop just beyond its window is D-85's. |
| X-29 | **Nothing happens while research runs** (owner: "what can happen while waiting for research results?"). Run 3 spent a §5 round afterwards asking the tour length that research did not find, and the stop pattern question came only at §10. | 3 | Task 7: a §5 step "while the workers run", asking what does not depend on research: a fallback length for a visit no source may state, how the stops are spread over the day, and the choices the rider left open. |
| X-19 | **"Finish before dusk" has no field** (D-75 leaves a daylight rule undecided). The coordinator made it a worked-out `preferred_finish_time` of 16:32 from the computed civil dusk. The rider then said "I said soft 17:00 nothing about dusk, so ignore dusk", although their reply had read "soft 17:00, finish before dusk". The question had offered the two as alternatives. | 2, 3 | Traced 2026-11-22 in the three sessions: at §1 the coordinator raised the sun itself each time, from memory and before any tool had computed it, and no skill or procedure line asks it to. In runs 2 and 3 its question offered dusk as a finish and the reply became a limit. In run 3 it then argued from that limit against visits («almost no daylight left»). Run 3: «Before dusk, but not a hard requirement» took a request version of its own (v2), worked out to 16:36 from `stages-v1`'s civil dusk, which had to be read by script (G-2). Checked 2026-11-22: the derived field bounds the whole day (D-74), so run 3's plan v2 warned for the walk after arrival, which the rider had put «ok even after dusk»; its `finish_time` 15:47 was before dusk. `finish_after_dusk` (D-75) already reads the riding day alone. |
| X-09 | A rider's meal line with no minutes took 14 min of effort share and raised `stop_time_below_effort_floor` (the floor is 20). An empty `rider.meal_minutes` means A-12's 30 elsewhere. | 1 | D-85 / A-12: which one a rider-placed meal takes. Checked 2026-11-22: `MEAL_STOP_KINDS` holds `food` beside `meal`, so a default by that set would also give a snack line 30 min. |
| X-10 | The rider said "exactly lock that" of a proposed stop. A matching `locked_decisions` line would make §3.1 read the same stop twice, so the lock was held as the stop line's quoted reply. | 1, 2 | How a lock on a stop line is written. In run 2 the rider said "lock that plan in" of the whole plan. No lock was written; it was taken as acceptance (X-15). |
| X-16 | **A rider's stop absorbs the rule break beside it (D-85), and the place that break was settled to goes without a word.** In v2, three settled places (shelter km 19.5, bus stop km 48.0, Dwór w Siedlcu km 82.7) were dropped. In v1, the coordinator's §5 message offered Skarszyn and Kornów as break places, and in the same message proposed two visits whose lines moved those breaks out of reach. Only `save-plan`'s `settle_not_carried` reports it, 6 times over the run. The rider was told afterwards. | 2 | Recorded as a lesson in the run's notes. Comparing settles alone is too narrow: replayed 2026-11-22 with only the speed changed, the rider's picnic moved 8 km and the Zawonia stop lost 5 min (task 11). |
| X-17 | **`spare_time` was empty in every proposal**, although v2 and v3 ended 106 and 78 min before the rider's soft 17:00 (`preferred_finish_time`). So the D-68 question was never asked; the coordinator offered the room in prose. | 2, 3 | Checked 2026-11-22: D-68 and `stages.spare_time` read only `max_finish_time` and `max_day_duration_h`. Run 3: empty in all five proposals, with a soft 16:36 from request v2 on: the day ended at 14:58, 15:10 and 15:43 (98, 86 and 53 min of room), then at 16:47, past it. |
| X-31 | **`stated.mandatory_stops` is one string for every line.** With five lines, each with its question and reply, the quotes are joined by `\|` in one string, which cannot be read back per line. | 3 | Related to G-5: a line could be keyed by index. Checked 2026-11-22: an amendment to any line drops the whole quote (`amend_record`), so the coordinator writes all of it again. In run 3 the meal's unchanged quote lost «(project default 30 min)» at v3 and two of its three offered options at v4, and v5 still holds the dropped village's pick. |
| N-1 | `hard_limits_respected` reads a missing `buffer_h` as zero (`_stored_float`, `default=0.0`). | check of 2026-11-22 | Reproduced on run 3's plan v2: with the buffer removed, a 16:15 maximum passes on a day ending 16:47. Whether `save-plan` can write such a plan is not checked. |
| N-2 | The workers' path hook is not confined to the project or the run: `fnmatch`'s `*` crosses `/`. | check of 2026-11-22 | The sights worker's hook allows a write to `/tmp/any-results/research-sights-x.json` and to another run's results, and a read of another run's brief. The hook knows the worker and not its run, so two open runs would still share access after task 2. |
| N-3 | `hard_limits_respected` passes a time limit on a day whose ascent is unknown. | check of 2026-11-22 | Reproduced on run 2's plan v1 with a 16:30 maximum: *fail* with the ascent, *pass* with `ascent_m` null. `propose-stages` reports the same day `max_day_duration_unverifiable`. Not a fault (owner, 2026-11-22): missing elevation is flat, with a warning (task 1, D-09). |
| N-4 | A settle has no window. A-18 says the window bounds where a named break may settle, and only `move` enforces it. | check of 2026-11-22 | Reproduced on run 2 at stages v6: the km 21.6 rest settled onto km 82.7 with `ok` and no issue, the longest gap between stops going from 24.7 to 38.4 km. |
| N-5 | `close-run` takes any earlier successful `validate-plan`, so a last plan that fails, or was never validated, closes `complete`. | check of 2026-11-22 | Reproduced on run 3. No recorded close did it: all 22 planning closes followed a successful validation of the last saved plan. Not a fault (owner): `complete` says the work is done and not what the verdict was. |
| N-6 | `save-research-plan` crashes where two topics have no candidates (`AttributeError` in `_write_not_delegated`). | check of 2026-11-22 | Reproduced on run 1's draft: the plan is saved with one result of two and no briefs, and the merge then refuses. The test holds one such topic. Renaming the loop's variable fixed it in scratch. |
| N-7 | Stops taken one after another share an arrival or run backwards. `place_day_stops` keeps a running total for the visits before the ride alone, and elsewhere an addition counts only at a strictly earlier mark. | 1, check of 2026-11-22 | Replayed at 0.24.0: run 1's 90-min walk and its Żabka both arrive 14:09, and with the shop closing at 15:00 it still reads `open`. At their last plan 15 recorded runs hold arrivals, 3 of them two after-ride stops, and all 3 collide (`20261113T203317Z-single-day` 14:20, `20261114T110140Z-single-day` 15:18). Removing `_addition_marks`' after-ride filter changes nothing. A running total after the ride gave 15:39 in scratch, read `shut`, the warning only in the stage document. On synthetic days: stops at km 64.58 and 64.65 share an arrival, as do two at km 30; visits listed at km 0.08 then 0.0 print 09:30 above 09:00; a break placed on a rider's stop shares its arrival at km 10 and 40 and precedes it at km 20 and 30, by how `apply_match` rounds `after_h` to four decimals. |
| N-8 | A closed run still takes writes, against D-47 and the skill. Only `Run.write_json` and `write_text` check the status. | check of 2026-11-22 | Reproduced at 0.27.0 on throwaway closed runs: `query-ranking` appended to `events.jsonl`; `append-note` returned `ok` and created `notes.md`; `export-days` wrote two GPX files and then answered refused; `inspect-route --profile-out` wrote inside the run; a second `close-run --status abandoned` was refused and still appended a `run_closed` event. A slice 8c experiment altered a real recorded run's log this way. |

### Moved from slice 9's appendix

Each reproduced again on 2026-11-22, package 0.24.0, on scratch copies.

| Id | Finding | Evidence | Task |
|---|---|---|---|
| T-1 | `propose-stages` returns `ok` with no issue, and daylight unknown, when the request's track path does not resolve. The run's own `input/` copy is not read. | Run 3 proposed from a directory without the track: no issue, the reason only in the stage document ("the track could not be read"), with `input/single-day.gpx` present. | 5 |
| T-4 | An answer about a stop's length never reached the request before the close. | Run 3: «keep fort, otherise plan is ok» was taken as 18, `request-record-v5` says 10, closed `complete`. The owner's decision was 10 (X-20), so the answer was also unclear and not asked about. | 7 |
| T-6 | A failed category is gone after discovery: the report lists only `not_searched` (`report.not_searched`) and no check reads `failed`. | Run 1 with `rest` marked failed: `propose-stages` `ok`, validation the control's 18 of 20, the report's list without it. `stop_search` gives `rest` as searched, nearest none. Slice 9's run with the query failed five ways closed `complete`. | 14 |
| T-7 | Less evidence gives a cleaner verdict: nothing checks that the research plan was answered. | Run 1 without worker results: `merge-research` refuses, then 19 of 20 checks pass against 18 with research, closed `complete`. | 15 |
| T-8 | An empty answer whose confirmation failed is returned as a confirmed zero and cached 7 days, against D-20's "a failure is never cached". | Empty, then 504: 0 elements, cached, nothing in the result telling it from two empty answers. | 16 |

### Tool gap

| Gap | Calls, KB (run 1) | Run 2 | Run 3 | Why kept |
|---|---|---|---|---|
| G-2 Per-day issues (`stop_time_below_effort_floor`, `break_absorbed_by_rider_stop`) are only in `stages-v*.json`, not in `propose-stages`' response | 2, 4.9 | 1, 4.1. `stages-v1.json` was opened for `schedule.daylight` (the response's days carry `sunset` only, not sunrise or civil dusk), for `spare_time` and for the issues | 1, grep of `stages-v1.json` for `daylight`, to derive the «before dusk» finish (X-19) | Correctness: a §4.1 question is missed unless the coordinator goes looking for it. |

## Appendix — to sync into slice 9

- **A fixture taken from a recorded run is cut at its first `run_closed`.**
  7 of 38 closed runs took events after their close, before task 19 (§ Group
  4a as built). Their manifests may also list files written after the close.
- **Inspecting or grading a closed run takes a copy reopened** (D-47): the
  state grader cannot call a tool on a recorded run.
- **A closed run without `dialogue.jsonl`, or whose last saved plan has no
  rider row after it, is a run check's finding** (D-97, D-98): the skill's
  step is not enforced, so only a check after the close sees it skipped.
