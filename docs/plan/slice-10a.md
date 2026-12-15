# Slice 10a — multi-day test coverage, and the test levels stabilised

**Status: scoped (owner, 2026-12-15), not started.** Its place in the
sequence is PLAN.md § Slice order's: after slice 10 builds multi-day, before
slice 10b, whose restructuring runs under these tests.

**To pick up:** part A first (offline, cheap): § *The scope*, items 1–4. Part
B (live tests made faster and cheaper) is designed before it is built, its
open design questions listed under it; part C waits for B's figures. The
evidence the scope rests on is § *What the test levels showed*.

## Why it is a slice

Slice 9's levels are built on single-day runs: both recorded routes, every
replay, the planner cases and the smoke draft are one day. Slice 10 adds
stages across days and the overnight area between them, which no test level
covers yet. And each level is a draft or newly delivered, so its faults show as
it is used; they are gathered here rather than fixed inside whichever slice
meets them.

A third reason came from the scope review (owner, 2026-12-15): the live
levels cost too much in money and time to be scheduled («Live tests needs
update to be potentially faster and cheaper, otherwise I'm hesitant to
schedule them»). Making them cheaper is part B.

## What the test levels showed (2026-12-15)

Read from slices 9b to 10's texts (at d904df6, c9adc4f, d936dfa, 95ee8af,
d366051), the trial and smoke records under `~/gpx-trial-*/results/`, and
the session transcripts; nothing live was run. The owner: the usage below is
partly underestimated, the overall impression the same.

### Which levels were used

| Level | Used in 9b–10 | What it gave |
|---|---|---|
| L0 tool (`uv run pytest`) | every build step; slice 10 2212 → 2313 tests | the floor under everything |
| L1 dry run with strict expected failures | the whole of slice 10 | the 8 multi-day faults reproduced offline before slice 10 began; each fix's *Done when* named its test, the markers 8 → 1; the one left is item 4's |
| L1 `replay_versions.py` | almost every step: ~20 mentions in slice 10, 6–9 in each earlier slice | the main regression net: what a change moved, e.g. 3174 `day_part` keys added and one new dusk info on 0.61.4 |
| L0 sweep | slice 10's design: the starting split, its measure, the research scope | several decisions rested on it; its runs did live discovery (3.5–5.6 min a track), some readings done with scratch scripts |
| L3 smoke run (rider model) | slice 10's smoke run 1 (2026-12-11); 9e's cost measurements | found the buffer counted twice before the owner drove a multi-day run; an Overpass error page |
| L2a planner trial | one new case in slice 10, `margin-is-the-buffer` (0.60.0, Sonnet), cut from smoke run 1's finding | three of the other cases baselined on 0.33.3 on Opus, two with no baseline: stale after every skill change since |
| L2b worker trial | 9b only (sets 1–5); none in slice 10 (owner) | used while the workers changed; they did not change in slice 10 |
| `grade_run.py` | run by `review-run` on each reviewed run; one property extended (`lock_is_kept`) | cheap; caught none of slice 10's faults |
| Driven runs (owner) | three in slice 10, reviewed with `review-run` | the source of most findings: the reviews filled slices 11, 11a and future/v2.md |
| `run_benchmark.py`, probes, the grader trust set | benchmark for cost in 9c and 9e; probes not since 9b; trust set not since slice 9 | measurement, run when a question needs it |

### Lessons

1. **Reproduce offline, then fix** (owner: agreed, cheap and effective). The
   dry run with strict expected failures was the best return in slice 10:
   each fault a test before any code, the test saying when the fix was done.
2. **`replay_versions.py` carried every step, and its gaps cost hand work
   each time** (owner: agreed). Expected differences filtered by eye three
   times (slice 10 steps 4–6); the first failing step found by hand from step
   timings; a stored-shape change (0.61.1) needed a scratch replay of 1104
   documents, since both versions get today's fixtures; the `.md` report
   never compared; the baselines stale.
3. **Live runs find the faults; the live test levels barely ran.** Driven
   runs and smoke run 1 found the planner's faults (the buffer counted twice,
   the day order, a no-deadline day's question); the planner level that
   would hold them ran once in slice 10, and that once worked: a smoke
   finding became `margin-is-the-buffer`. The owner: this needs the live
   levels improved first, to be a better proposition.
4. **A level with no case in the area changed is not run.** Worker trials,
   probes and the trust set had none in slice 10's area, and leaving them
   alone was right.
5. **A sweep that discovers live cannot be repeated offline.** Slice 10's
   sweeps did live discovery on the example tracks each time.

### What a run costs

Estimated from each session's transcript: the usage of every assistant
message (deduplicated by message id), the session's and its subagents',
priced per model from the Claude API's price table (cached 2026-11-03, per
MTok): Opus 5.5 $4 in, $20 out, $0.20 cache read; Sonnet 5.5 $2, $10, $0.10;
Haiku 5.5 $0.10, $0.50 (prompts up to 100K); cache writes 1.25× input for the
5-minute TTL and 2× for the 1-hour. Checked against the SDK's own figure on
worker trials: the Sonnet session matches ($0.018 against $0.018); the Haiku
worker reads about 4× lower ($0.03 against $0.134), so its price is
uncertain. It is 1–2% of a run.

| Run | Planner turns | Cache read | $ | Cache read / write / output |
|---|---|---|---|---|
| route 2, 12-03 (`20261203T090048Z-single-day-alt`) | 92 | 12.5M | 3.04 | 41% / 28% / 29% |
| route 1, 12-07 (`20261207T162340Z-single-day`) | 102 | 19.9M | 4.11 | 48% / 29% / 21% |
| route 1, 12-09 (`20261209T160114Z-single-day`) | 101 | 14.3M | 3.14 | 46% / 28% / 25% |
| multi-day short, 12-12 (`20261212T153038Z-multi-day-short`) | 193 | 35.8M | 7.37 | 49% / 25% / 26% |
| multi-day alt, 12-14 (`20261214T082706Z-multi-day-alt`) | 90 | 17.7M | 4.07 | 44% / 33% / 22% |
| multi-day, 12-15 (`20261215T133834Z-multi-day`, closing) | 171 | 30.1M | 5.61 | 54% / 21% / 24% |
| smoke `route-1-baseline`, 12-11 (0.59.0) | 110 | 15.2M | 3.32 | 46% / 28% / 25% |
| planner trial `margin-is-the-buffer`, one trial, 12-11 | 26 | 1.8M | 0.68 | 26% / 51% / 22% |

The planner was Sonnet and the workers Haiku in every row.

- **A smoke run costs what a driven run costs.** It saves the owner's time,
  not money.
- **Cache read is the largest share**: turns × context, so the levers are
  fewer turns and a smaller context. The owner: smaller-scope planner tests
  can start from a summary of the context instead of reading a lot.
- **Every cache write is the 1-hour kind** (2× input, against 1.25× for the
  5-minute one). An automated run answers in seconds; whether Claude Code
  can use the 5-minute TTL for tests is to check.
- Only `worker_trial.py` records dollars (the SDK's `total_cost_usd`); the
  planner trial and the smoke run record tokens only.

### Where each level spends its time

| Level | Now | Where it goes | Candidate wins |
|---|---|---|---|
| L0 + L1, `uv run pytest` | 2 min 48 s, 2443 tests (2026-12-15, 16 cores) | the longest test is the multi-day replay, 14.5 s; the dry run's setup 9.6 s; inside the replays `propose-stages` is 41% of the commands' 43 s; the rest a long tail | `pytest-xdist` (owner: ok); gain not measured |
| L2a planner trial | $0.68, 128 s a trial | the restart turn, before the rider's message: about 66% of the cost and 80 of 128 s (`messages_s` 80 and 48); the message's 50 s writes the judged request first, then four more decision documents | the restart from a summary that answers what the planner reads now; then the trial ended at the judged document; the 5-minute TTL |
| L2b worker trial | sights $0.16, 250 s; services $0.07, 60 s; empty briefs ~10 s (SDK-billed, 2026-12-14) | sights is model time: 40k output tokens, three quarters of it thinking (slice 9e) | the workers' effort, measured |
| L3 smoke run | $3.32, 13.6 min (single day) | model 10.4 min (77%), tools 1.5, idle 1.7; the first reply at 237 s: three discovery calls one after another (14 + 24 + 30 s) and the prefetch (36 s); the sights worker's window 260 s | discovery and research from recordings; the planner's turns cheaper |

## The scope (owner, 2026-12-15)

### A. Offline, cheap

1. **Multi-day at the offline levels.** The `multi-day` scenario
   (`tests/fixtures/scenarios/multi-day`, built in slice 10) gains its probe
   file and a fresh baseline; the dry run on
   `tests/fixtures/dry-runs/multi-day.json` as it is; two graded properties
   for what only a multi-day plan can break: an overnight stated as an area
   (R-04), and each pinned night the plan's day boundary (`grade_run.py`'s
   `lock_is_kept` checks only that a locked line reaches the plan).
2. **`replay_versions.py` as one piece of work.** Five changes:
   - the report `.md` compared, not only JSON documents (checked by hand
     twice, for 0.63.3 and 0.63.4);
   - the baselines re-recorded as a reviewed change: every scenario's
     baseline differs from its replay by changes older than slice 10's
     batch E (`pins_are_boundaries` added, `plan_inputs_are_current` warn
     to pass, fit-stops and validate-plan codes), so a new difference hides
     among them (owner, 2026-12-15, from slice 10's close);
   - the first step that fails under each version named (found by hand
     once from step timings and missing documents);
   - expected differences given to it (a key added to a document), so only
     the rest is reported (filtered by eye three times, slice 10 steps 4–6)
     — this and the one before moved from slice 10b (owner's agreement
     2026-12-12, moved 2026-12-15);
   - each version replayed on its own fixtures, a stored shape read through
     the newer model (slice 10's 0.61.1 tool candidate: both versions get
     today's fixtures, so 1104 documents were compared by a scratch replay).
   Done before slice 10b, whose refactor it is the check of.
3. **The standing rule, in testing § 3:** a code fault a live run finds gets
   a strict expected failure first, as slice 10 did with the dry run. A
   planner fault gets a planner case once part B makes trials cheap enough
   to run.
4. **Small tests over 10b's ground**, each a row of § *Found meanwhile*:
   every `TripRequest` field named in the correction-reach table (D-103);
   `fit-stops` pricing a place the pass set aside; the four issue codes no
   test names; `test_days_never_researched_are_reported` decided (the check,
   or the test dropped).

### B. The live levels faster and cheaper

The gate for every live item: C is built only on B's figures. Turns and
cache read are the first measure; API dollars the final one (owner).

- **5. Dollars in every live record.** The planner trial and the smoke run
   record the SDK's cost as `worker_trial.py` does. Driven runs: built
   2026-12-15 ahead of the slice (owner), `scripts/measure/session_cost.py`,
   the method of § *What a run costs*; the Haiku price against the SDK's
   figure is still to settle.
- **6. The planner trial as the main live test of the planner's behaviour.**
   A case starts from a summary of the context that answers what the planner
   reads now (`restart_summary.summary` exists; the planner still reads its
   state for 80 of 128 s), so complex scenarios — many decisions, a
   correction several steps deep — are tested a decision at a time. Then the
   trial ended at the document its labels judge.
- **7. Smoke runs on scenarios of ordinary complexity.** Still whole planning
   sessions (owner: «smoke tests are still going to be whole planning
   session just not for very complex scenarios where planner trial can be
   better»). Graded with discovery and research from recordings (owner:
   ok; testing's «recorded, never to grade» changes with it); and one run
   with the prefetch off, its cost and its value (§ *Found meanwhile*'s
   prefetch row, option c).
- **8. The cache TTL:** whether Claude Code can use the 5-minute TTL for
   tests. A check; nothing changed without the owner.
- **9. L0 and L1 in parallel** with `pytest-xdist`, a dev dependency (owner:
   ok).

*Open for B's design, not scope* (owner): the model and the effort each live
level runs on (Haiku tried for the planner and the smoke run, «maybe try even
cheaper models for planner and smoke tests to make it more available»); the
bar a cheaper setting must meet; how cheap is cheap enough. B's live runs
each need the owner's go.

### C. Live, after B

- **10. The multi-day smoke scenario:** a whole multi-day session over
    `example/multi-day.gpx` of ordinary complexity, in B's cheaper form. It
    carries the accept rule's live check (§ *Found meanwhile*:
    `rider_turn_after_last_save` passing), so route 1 is not run again for
    it.
- **11. One multi-day planner case:** the day-2 correction from slice 10's
    closing run, since slice 13's recording shows a multi-day correction.

If B does not make them cheap enough, both go to V2 with B's figures as the
reason.

### D. Listed here, triaged at the close

Each is decided when 10a closes, with B's figures: fixed, moved or dropped
with a reason (owner: «should be triaged in Done When»). The recommendation
made at the scope review is kept beside each.

- **Model graders for the smoke run's checklist lines** (owner, 2026-11-27):
  not needed to start slice 9's smoke run. The lines that are judgement on
  text (which times are quoted, D-67 and D-86; the report's wording, D-68;
  a figure the planner worked out quoted; a complaint answered with a
  compromise and its impact) become model labels one at a time, each once the
  owner ranks at least two replies for it, one good and one bad, as slice 9
  task 8's trust set did. A label reports and fails nothing until the grader
  agrees with that ranking (testing § 4), then leaves the checklist. A judge
  of the whole run is V2 (docs/plan/future/v2.md § *A whole-run judge*).
  *Recommended at the scope review:* V2, beside the whole-run judge; each
  grader needs the owner's ranking first, the checklist is read by hand in
  each driven run meanwhile, and slice 13's recording is a driven run.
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
  *Recommended at the scope review:* V2 ("more cases" is outside V1 in
  PLAN.md § V1 scope); B's cheaper-model runs answer the cheaper-model
  question more directly than the turn labels; the multi-day utterances go
  with it as its first cases. Item 6 changes the cost this rests on: decide
  with its figures.
- **A labelled set for quality** (slice 9, open without blocking). Until it
  exists L2 tests compliance and not quality (accepted for the drafts, owner
  2026-11-25). The seed is S-7, S-10 and S-11, the labels of
  `tests/fixtures/workers/` and `tests/fixtures/trials/`; the first expansion
  is about 12 ranked windows, contested ones and a few stable controls. It is
  also A-19's revisit: five corrections from two routes can be reproduced by
  weights that still choose badly on a third (D-87, *The cases pin the
  figures loosely*). A label measures judgement only where the planner could
  have made the choice before the rider said it; otherwise the same words
  make a compliance case. *Recommended at the scope review:* V2 (the
  "larger labelled set" PLAN.md § V1 scope leaves out).
- **When an L2 rate counts as a regression** (slice 9, open without
  blocking): not before two baseline rounds of a case. *Recommended at the
  scope review:* V2, with the labelled set; the two rounds are live trials.
- The rows of § *Found meanwhile* not placed in A, B or C: the rider model
  answering before it is asked; the worker trials' cost (models below Opus;
  part of it now B's design); the worker-trial figure for records under a
  source id its brief gave. *Recommended at the scope review:* V2 each; the
  first back in 10a if item 10's run shows it distorts the test.

### E. Dropped (owner, 2026-12-15)

- **The rider's timeline split by cause** (§ *Found meanwhile*, slice 9 task
  6a). By hand for both routes: the rider's own turns 44% and 49% of the
  run, the waits for replies 48% and 40%, background waits with nothing sent
  3% and 7%. What it lacked, the coordinator's idle time split by what ended
  it, is now mostly in `transcript_stats.py`: each reply's wait from the
  rider's message (its first text and its end), and each background task's
  window split into rider, blocked, other and working time (the smoke run
  above: the first reply at 237 s, the sights worker's 260 s window 20 s
  blocked). Options were to build the rest of the split, or drop it; dropped,
  since the waits table answers what the rider waits for and why.
- **Worker set 6** (T4's Wikipedia arm, the extract against the full
  article), from the prefetch row of § *Found meanwhile*. Slice 9b's sets 4
  and 5 (2026-12-07, $0.97) answered the website question: with the page's
  text prefetched the worker confirmed Kościół Pokoju's visiting rules 3 of 3,
  with the URL only 0 of 3 — the text keeps the page's links, so one
  retrieval reaches the page below; set 5 again with links asked for: the
  link named 3 of 3, fetched 0 of 3, the quota of 12 spent first. Set 6's
  question is answered by the owner's reading of the closing run: the
  Wikipedia summary «is just confirming wiki entry exist and returns nothing
  useful besides it». Options were (a) both sets run, (b) both dropped, (c)
  set 6 dropped and set 8's question measured in B; (c) chosen. Set 8's
  question, what the prefetch is worth, is item 7's run with the prefetch
  off: it now has a time side, 36 of the smoke run's first 237 s, and 55.7 s
  in the closing run's background (114 fetches, 21 failed). The two faults
  the same row records went to slice 11a.

### F. Bookkeeping

- The driven run's checklist below moves to testing § 13, *The carried
  checks*, when 10a closes.
- Moved here from slice 10b: its `replay_versions.py` additions (item 2).
  Moved to slice 11a: the prefetch's two faults (E).

## The driven run's checklist

From slice 9 (owner, 2026-11-24): slice 8c's run checks that no script can
show, because each is the rider's or the coordinator's judgement on text.
Every other row has a home in testing § 13, *The carried checks*. A line is
read in each driven run until a model label replaces it (§ *The scope*, D,
model graders).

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

Each row's place in § *The scope* is in its last column.

| Found in | What | Starting point | In the scope |
|---|---|---|---|
| Slice 9 task 9, the rider model's offline check (2026-11-27) | The brief holds the owner's answers from the whole run, so the rider model answers before a question is asked and the check's 0 of 2 turns are mostly that | Brief facts unlocked as the conversation reaches them: a proposal with time allocations opens the rider's reasoning on stop times | D |
| Slice 9 task 6a, the rider's timeline (2026-11-26) | Closer to what the rider lived, with gaps still (owner). Not in the record: the coordinator's idle time split by what ended it, the rider's message or a task's return. By hand for both routes: the rider's own turns 44% and 49% of the run, the waits for replies 48% and 40%, background waits with nothing sent 3% and 7% | The owner checks it against the next driven runs, while the run is fresh; then the split by cause in `transcript_stats.py`'s timeline | E, dropped |
| Slice 9's design measures (2026-11-22, re-checked 2026-11-27) | Issue codes no test names: 9 of 155 at 0.24.0, six of them never executed; 4 of 144 literal `code="…"` in `src/` on 0.33.5 (`plan_unreadable`, `profile_detail_unwritable`, `request_replacement_invalid`, `worker_candidate_not_in_brief`) | A test each where the code is reachable; one never reachable is a question for the code | A, item 4 |
| Slice 9b batch B's review (2026-12-04) | `fit-stops` prices a place the pass set aside (`Discovered.named`, D-84) with no command-level test: only route 2's replay covers it (step 76, Kolumna Maryjna, a `historic=monument` the rider accepted as a stop) | A test in `tests/cli/test_cli_stages.py` beside `test_fit_stops_refuses_a_place_off_the_pass_or_outside_the_day`: a spare-time run whose pass holds a set-aside place, priced with its detour, and a place in neither list still refused `fit_stop_place_unknown` | A, item 4 |
| Slice 9b, the prefetch's tests (2026-12-07) | Two worker sets moved here (owner: «set 6 and 8 can go to slice 10a to review it then with more data based on current solution»), outside 9b's test objective, which is the website's method alone (the page prefetched or the worker's own fetch, sets 4 and 5): set 6, T4's Wikipedia arm, the extract against the full article (how much of a summary to give, its arm not built); set 8, T6, `sights-constant` with `--no-prefetch` against the prefetch on (the prefetch's whole value in quota and tokens, Wikipedia's `identity` settled by code included). Each about $0.45 for k=3 on Haiku with the handover on Sonnet. 9b's sets 4 and 5 and its driven run are the data the review starts from. *Slice 10's closing run* (`20261215T133834Z-multi-day`, 2026-12-15): 9 calls, 114 fetches, 21 failed, 55.7 s, all in the background. The owner: the prefetch for Zamek w Rożnowie «is just confirming wiki entry exist and returns nothing useful besides it» — its summary is one sentence of what the place is, and the hours and visiting rules came from the workers' own searches; the first lines did serve the rider's shortlists before research. Seen in the same file (`workers/prefetch-003.json`): that summary fetched three times in one call, and a first line cut at an abbreviation («Kościół św.» from «Kościół św. Wojciecha – …») | Review with 9b's sets 4 and 5 and the runs since: drop either set the data answers; otherwise build set 6's full-article arm and run both on the real pages (`worker_trial.py --pages-from`), `sights-constant`'s set 4 as their baseline | E: set 6 dropped; set 8's question B, item 7; the two faults slice 11a |
| Slice 9b, the worker trials' cost (2026-12-07) | Models below Opus where a test can afford them (owner: "check work on downgrading remaining test from opus"). Done in 9b: the worker trial's main session, which only hands the brief over, moved from the default Opus (20–45% of a constant trial's cost, over 90% of an empty one's) to Sonnet at high; the planner trial's planner from Opus at Claude Code's default effort to Sonnet at high, as the smoke run's, with `--planner-model` and `--planner-effort`. Left on Opus: the planner trial's model grader and the rider model's offline-check grader (`GRADER_MODEL`, task 8's grader), whose trust rests on the owner's ranking of replies graded on Opus. Not yet read: whether the planner cases' labels hold on Sonnet (their baselines are 0.33.3 on Opus) | Run each planner case once on Sonnet and read its labels against its Opus baseline; then the graders: their trust set (`--trust`) graded on Sonnet, moved only where it ranks as Opus did; and the launcher's own default (`scripts/runtime/plan_trip.sh`, Opus at medium) is the rider's, not a test's, so it stays out | D; the planner's model is B's design |
| Slice 9 task 9, the smoke run (2026-11-27) | The rider's accept rule («ok, show me the final plan» before a save; «plan accepted» only to a plan said saved or final) is confirmed offline only: the live run that would show it was cut by the session's usage limit, before a plan was proposed | The next smoke test iteration: one run of `route-1-lake-edit`, `rider_turn_after_last_save` passing on it | C, item 10 |
| Slice 9c task 18, the worker sanity trial (2026-12-09) | A `worker_trial.py` figure: the records a result writes under a source id its brief gave, and whether each one's reading differs from the run's. Counted twice by a scratch script, once for task 11's 59 past results (2 such records) and once for the sanity trial (0). The worker contract allows such a record only where its reading differs (D-41), and no trial set holds that case | With the worker sets' review here: the figure in the trial's summary, and a trial case where the mapped hours lose to the operator's page, if one of route 1's runs gives the page | D |
| Slice 10's closing run (2026-12-15) | `test_days_never_researched_are_reported` (`tests/scenarios/test_dry_runs.py`, the dry run's `research-last-day-only` case) is still an expected failure: with only day 3 answered, neither `merge-research` nor `validate-plan` says days 1 and 2 were never researched. The closing run researched every day, so the day loop gave no case of it; moved here (owner, 2026-12-15) as a potential coverage point | Decide with the multi-day levels: the check (`research_answered` over every day of the plan, not only those with a research plan), or the test dropped as a case the day loop leaves no way to | A, item 4 |
| Slice 10's batch E, 0.63.2 (2026-12-15) | No test asserts that the correction-reach table (D-103) names every `TripRequest` field, so its `unnamed` fallback, every day reached, is met only by a new field | A repository test listing the request's fields, failing on one the table does not map | A, item 4 |

## Done when

- Slice 10's multi-day run replays offline and is graded by the shared
  properties, the two multi-day ones included.
- `replay_versions.py` compares the report `.md`, reads each version's own
  fixtures, and replays against baselines re-recorded as a reviewed change.
- Item 4's tests pass, or a test is dropped with its reason.
- Every live record carries its dollars; B's figures before and after are
  recorded per level.
- C is run, or moved to V2 with B's figures as the reason.
- Every item of D and every row of § *Found meanwhile* is fixed, moved or
  dropped with a reason.
