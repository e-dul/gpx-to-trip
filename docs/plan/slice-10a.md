# Slice 10a — multi-day test coverage, and the test levels stabilised

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-27) so the commitment survives the session that made it. Its place in
the sequence is PLAN.md § Slice order's: after slice 10 builds multi-day,
before slice 11.

## Why it is a slice

Slice 9's levels are built on single-day runs: both recorded routes, every
replay, the planner cases and the smoke draft are one day. Slice 10 adds
stages across days and the overnight area between them, which no test level
covers yet. And each level is a draft or newly delivered, so its faults show as
it is used; they are gathered here rather than fixed inside whichever slice
meets them.

## What it would hold

- **Multi-day at each level**, from slice 10's closing run: its recordings
  and an L1 replay (built in slice 10: `tests/fixtures/scenarios/multi-day`,
  recordings `multi-day`, with no probe file guarding them yet); the dry run on `tests/fixtures/dry-runs/multi-day.json`;
  a property for what only a multi-day plan can break (an overnight area
  stated as an area, R-04; a day boundary kept); a planner case on a decision
  across days, if one takes judgement; a smoke scenario over
  `example/multi-day.gpx`.
- **Model graders for the smoke run's checklist lines** (owner, 2026-11-27):
  not needed to start slice 9's smoke run. The lines that are judgement on
  text (which times are quoted, D-67 and D-86; the report's wording, D-68;
  a figure the planner worked out quoted; a complaint answered with a
  compromise and its impact) become model labels one at a time, each once the
  owner ranks at least two replies for it, one good and one bad, as slice 9
  task 8's trust set did. A label reports and fails nothing until the grader
  agrees with that ranking (testing § 4), then leaves the checklist. A judge
  of the whole run is V2 (docs/plan/future/v2.md § *A whole-run judge*).
- **More planner cases from the script** (slice 9, seen and not built,
  owner 2026-11-26: replay and the planner trial together support more
  focused tests). Every scenario step where the recorded model decided (a
  step with a `place` input: readings, a selection draft, an amended
  request) holds the recorded planner's answer, so a case cut just before it
  can be judged by the trial's document against that input on the fields
  named (the lake line's minutes, the speed), with no grader and no
  hand-written judge. The fault scripts and the authored variants of
  testing § 6 are states a live run cannot reach on demand, each a starting
  point for such a case. Built when multi-day wants more cases.
  - *Planner cases as exploratory tests* (owner, 2026-12-15, from slice 10's
    close): beyond the six `planner_trial.py` cases, "with this run's
    context, the rider says «…»: what does the planner do" — the rider's
    words mapped to a request change, a reading, a command or a question,
    over a set of utterances per decision point, the multi-day ones from
    slice 10's closing run (a night named by a village, the day-2
    correction, the day order after the pin). The same cases under a cheaper
    model are the first measure of where one is enough. Chosen by a
    measurement first: a script beside `transcript_stats.py` labels each
    planner turn of the recorded runs and the closing run by what it did —
    mapping (the rider's words to a request change, a reading, a pin, a
    selection), running commands (choosing the next and its arguments,
    reading the response), judgement (§7, a recommendation, the report's
    prose), research (plans, briefs, reading results), relaying (telling,
    nothing decided) — and sums turns, tokens and time per label: the test
    of "the planner mostly maps input to actions", the decision points the
    cases cover first, and the work a cheaper model might take.
- **A labelled set for quality** (slice 9, open without blocking). Until it
  exists L2 tests compliance and not quality (accepted for the drafts, owner
  2026-11-25). The seed is S-7, S-10 and S-11, the labels of
  `tests/fixtures/workers/` and `tests/fixtures/trials/`; the first expansion
  is about 12 ranked windows, contested ones and a few stable controls. It is
  also A-19's revisit: five corrections from two routes can be reproduced by
  weights that still choose badly on a third (D-87, *The cases pin the
  figures loosely*). A label measures judgement only where the planner could
  have made the choice before the rider said it; otherwise the same words
  make a compliance case.
- **When an L2 rate counts as a regression** (slice 9, open without
  blocking): not before two baseline rounds of a case.
- **Stabilisation of the test infrastructure**: fixes to the runners,
  graders, fixtures and probes that slices 9b, 9c, 9d and 10 find while using
  them. Each is listed below as it is found, with its source, so it is not
  fixed in passing elsewhere.
  - *The replay's two gaps* (owner, 2026-12-15, from slice 10's close):
    `replay_versions.py` compares JSON documents only, never the report
    `.md` (checked by hand twice for 0.63.3 and 0.63.4); and every
    scenario's baseline differs from its replay by changes older than slice
    10's batch E (`pins_are_boundaries` added, `plan_inputs_are_current`
    warn to pass, fit-stops and validate-plan codes), so a new difference
    hides among them: the baselines re-recorded as a reviewed change.

## The driven run's checklist

From slice 9 (owner, 2026-11-24): slice 8c's run checks that no script can
show, because each is the rider's or the coordinator's judgement on text.
Every other row has a home in testing § 13, *The carried checks*. A line is
read in each driven run until a model label replaces it (§ *What it would
hold*, model graders).

| Built in | What to do in the run | Observe |
| --- | --- | --- |
| D-68 (the branches beside `ask`) | Give a finish that leaves less room than one buffer. | `suggest`, and whether the report says what the room could go to. |
| D-72 (a release) | At §10, **move or release a lock**. | The refusal (`request_lock_dropped`), or the release in your words in `released`. |
| A-18 | Ask for the **area-based variant**. | Whether each break's three options are ones you would choose between. |
| A-20 | Read the report's *Backups between stops*. | Whether three backups by detour read as a choice. |
| A-12 | A day with no stated stop pattern. | Whether ten minutes an hour still holds; a default day is longer by its meal's 30 min than before 0.14.0. |
| D-67, D-86 | Quote a day's times. | `end_arrival` is quoted beside stop arrivals and `finish_time` with the buffer, never the buffer added twice. |
| 0.6.0's compact responses | Plan a day through a correction round. | The coordinator quotes no figure it worked out itself (the calls are the smoke run's check). |

## Found meanwhile

| Found in | What | Starting point |
|---|---|---|
| Slice 9 task 9, the rider model's offline check (2026-11-27) | The brief holds the owner's answers from the whole run, so the rider model answers before a question is asked and the check's 0 of 2 turns are mostly that | Brief facts unlocked as the conversation reaches them: a proposal with time allocations opens the rider's reasoning on stop times |
| Slice 9 task 6a, the rider's timeline (2026-11-26) | Closer to what the rider lived, with gaps still (owner). Not in the record: the coordinator's idle time split by what ended it, the rider's message or a task's return. By hand for both routes: the rider's own turns 44% and 49% of the run, the waits for replies 48% and 40%, background waits with nothing sent 3% and 7% | The owner checks it against the next driven runs, while the run is fresh; then the split by cause in `transcript_stats.py`'s timeline |
| Slice 9's design measures (2026-11-22, re-checked 2026-11-27) | Issue codes no test names: 9 of 155 at 0.24.0, six of them never executed; 4 of 144 literal `code="…"` in `src/` on 0.33.5 (`plan_unreadable`, `profile_detail_unwritable`, `request_replacement_invalid`, `worker_candidate_not_in_brief`) | A test each where the code is reachable; one never reachable is a question for the code |
| Slice 9b batch B's review (2026-12-04) | `fit-stops` prices a place the pass set aside (`Discovered.named`, D-84) with no command-level test: only route 2's replay covers it (step 76, Kolumna Maryjna, a `historic=monument` the rider accepted as a stop) | A test in `tests/cli/test_cli_stages.py` beside `test_fit_stops_refuses_a_place_off_the_pass_or_outside_the_day`: a spare-time run whose pass holds a set-aside place, priced with its detour, and a place in neither list still refused `fit_stop_place_unknown` |
| Slice 9b, the prefetch's tests (2026-12-07) | Two worker sets moved here (owner: «set 6 and 8 can go to slice 10a to review it then with more data based on current solution»), outside 9b's test objective, which is the website's method alone (the page prefetched or the worker's own fetch, sets 4 and 5): set 6, T4's Wikipedia arm, the extract against the full article (how much of a summary to give, its arm not built); set 8, T6, `sights-constant` with `--no-prefetch` against the prefetch on (the prefetch's whole value in quota and tokens, Wikipedia's `identity` settled by code included). Each about $0.45 for k=3 on Haiku with the handover on Sonnet. 9b's sets 4 and 5 and its driven run are the data the review starts from. *Slice 10's closing run* (`20261215T133834Z-multi-day`, 2026-12-15): 9 calls, 114 fetches, 21 failed, 55.7 s, all in the background. The owner: the prefetch for Zamek w Rożnowie «is just confirming wiki entry exist and returns nothing useful besides it» — its summary is one sentence of what the place is, and the hours and visiting rules came from the workers' own searches; the first lines did serve the rider's shortlists before research. Seen in the same file (`workers/prefetch-003.json`): that summary fetched three times in one call, and a first line cut at an abbreviation («Kościół św.» from «Kościół św. Wojciecha – …») | Review with 9b's sets 4 and 5 and the runs since: drop either set the data answers; otherwise build set 6's full-article arm and run both on the real pages (`worker_trial.py --pages-from`), `sights-constant`'s set 4 as their baseline |
| Slice 9b, the worker trials' cost (2026-12-07) | Models below Opus where a test can afford them (owner: "check work on downgrading remaining test from opus"). Done in 9b: the worker trial's main session, which only hands the brief over, moved from the default Opus (20–45% of a constant trial's cost, over 90% of an empty one's) to Sonnet at high; the planner trial's planner from Opus at Claude Code's default effort to Sonnet at high, as the smoke run's, with `--planner-model` and `--planner-effort`. Left on Opus: the planner trial's model grader and the rider model's offline-check grader (`GRADER_MODEL`, task 8's grader), whose trust rests on the owner's ranking of replies graded on Opus. Not yet read: whether the planner cases' labels hold on Sonnet (their baselines are 0.33.3 on Opus) | Run each planner case once on Sonnet and read its labels against its Opus baseline; then the graders: their trust set (`--trust`) graded on Sonnet, moved only where it ranks as Opus did; and the launcher's own default (`scripts/runtime/plan_trip.sh`, Opus at medium) is the rider's, not a test's, so it stays out |
| Slice 9 task 9, the smoke run (2026-11-27) | The rider's accept rule («ok, show me the final plan» before a save; «plan accepted» only to a plan said saved or final) is confirmed offline only: the live run that would show it was cut by the session's usage limit, before a plan was proposed | The next smoke test iteration: one run of `route-1-lake-edit`, `rider_turn_after_last_save` passing on it |
| Slice 9c task 18, the worker sanity trial (2026-12-09) | A `worker_trial.py` figure: the records a result writes under a source id its brief gave, and whether each one's reading differs from the run's. Counted twice by a scratch script, once for task 11's 59 past results (2 such records) and once for the sanity trial (0). The worker contract allows such a record only where its reading differs (D-41), and no trial set holds that case | With the worker sets' review here: the figure in the trial's summary, and a trial case where the mapped hours lose to the operator's page, if one of route 1's runs gives the page |

| Slice 10's closing run (2026-12-15) | `test_days_never_researched_are_reported` (`tests/scenarios/test_dry_runs.py`, the dry run's `research-last-day-only` case) is still an expected failure: with only day 3 answered, neither `merge-research` nor `validate-plan` says days 1 and 2 were never researched. The closing run researched every day, so the day loop gave no case of it; moved here (owner, 2026-12-15) as a potential coverage point | Decide with the multi-day levels: the check (`research_answered` over every day of the plan, not only those with a research plan), or the test dropped as a case the day loop leaves no way to |

| Slice 10's batch E, 0.63.2 (2026-12-15) | No test asserts that the correction-reach table (D-103) names every `TripRequest` field, so its `unnamed` fallback, every day reached, is met only by a new field | A repository test listing the request's fields, failing on one the table does not map |

Its *Done when*, to be refined: slice 10's multi-day run replays offline and
is graded by the shared properties, the smoke scenario over the multi-day
track runs from one command, and every row above is fixed, moved or dropped
with a reason.
