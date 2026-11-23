# Slice 9 — testing at every level: regression and benchmarks built, the other levels in draft

**Status: not started; scope agreed in outline (owner, 2026-11-22), design
draft.** Before work starts: the decisions in § *Open for the refinement*, then
§ *The last design step*. PLAN.md § Slice order is its place.

## What it is for

A change is tested at the cheapest level that can show its fault, and a failure
says whether code, instructions, model or environment caused it. Three
objectives (owner, 2026-11-22): test coverage and tools at several levels,
stability, and the owner's understanding of testing LLM + code workflows.

**Depth** (owner, 2026-11-22). One slice. Every level gets building blocks, at
least in draft, to expand slowly. Regression and the benchmarks are more than
drafts and are delivered, as the foundation.

- **Delivered**: complete for the recorded single-day runs, documented, and
  used at each later slice's close.
- **Draft**: one or two cases of each kind that run from a documented command,
  write a result a grader reads, and say how the next case is added.

**It also guards single-day planning** (owner, 2026-11-16): regression
coverage over recorded single-day runs, so a change that breaks a single-day
plan fails a test rather than a later run. That is why slices 10 and 11 come
after it.

**And it settles how a change is tested** (owner, 2026-11-18): testing methods
that keep development stable and limit the owner's role. The approach and the
assumptions it rests on are docs/development/testing.md, whose § 1 says why a
passing check is not enough.

## The model

The levels, the graders and what each failure means are
docs/development/testing.md § 2–4. What this slice builds of each:

| Level or grader | Depth |
|---|---|
| L0 tool | built; gaps closed (task 4) |
| L1 workflow | **delivered** (tasks 1–3a) |
| L2a planner | draft (task 8), seed labels included |
| L2b worker | **delivered**, as its benchmark (tasks 6, 7) |
| L3 smoke | draft (task 9) |
| measure: the run benchmark | **delivered** (task 5) |

## The last design step: a headless trial

The design closes on one cheap trial (owner, 2026-11-22), because its answers
shape tasks 7–9 and give the budget its first figure. It is a design step and
not a precondition inside task 8, so that a "no" changes the design before
work starts. The owner starts it, with `--max-budget-usd`, in two parts: a
copy of run 3 at plan v2 as recorded, with the message «keep fort, otherise
plan is ok» (an old state, used for the mechanics only and never graded), and
one worker started from a saved brief with a saved result in its place. A
trial copies `.claude/`, which holds both hooks. It answers, each yes or no:

- the skill loads outside this repository's Claude project, without the
  development memory and CLAUDE.md;
- the session continues from the copied state with that one message, or needs
  the turn before it too (the question it answers is in no run document);
- it stops at a question instead of answering itself;
- both hooks run, the workers' and the close's (slice 8e task 6), and a worker
  can be replaced by a saved result;
- an environment variable reaches the CLI the planner starts (task 2 rests on
  it), and the planner's own network can be denied (the skill uses `/status`);
- the trial leaves a trace `scripts/transcript_stats.py` reads.

*Done when* the six answers and the trial's tokens and cost are written here,
and each task a "no" touches is redesigned.

## Proposed scope

It starts after slice 8e, so that no scenario records 8e's faults as expected.
In order; *testing* is docs/development/testing.md.

### A. No model

1. **Scenario format and shared graders** (testing § 4, § 8). One format for
   every level. The first properties: a rider's stated minutes stand or are
   reported, a lock is kept, a hard limit is met or reported, ids resolve,
   unknown is not zero, the export is of the accepted plan. The format also
   holds labels (§ *A labelled set*), reported as k of n with no threshold.
   *Done when* each property passes a recorded or built good case and fails a
   deliberately bad one.
2. **The transport boundary** (testing § 5). Recorded responses are served in
   place of HTTP to Overpass and to the prefetch: below the cache, so retry,
   the empty answer's confirmation and parsing run, and the cache is off.
   - A recording is keyed by the query, does not expire, and can hold an error
     or a sequence of attempts.
   - A miss is an error with its own code, never a failed category (the
     per-category `OverpassError` handler would make it one).
   - An environment variable selects it, since a real planner starts the CLI
     as a subprocess. The run records that it was replayed, so recorded
     evidence never reads as a live retrieval (R-05). A `D-` entry beside
     D-20 comes before the code.
   - A run's raw responses are the first recordings (docs/plan/engineering.md,
     *Re-derive `places.json` …*). They lack failed attempts and the
     prefetch's Wikidata lookup, which are authored. A fixture is scrubbed and
     carries the OpenStreetMap attribution.

   *Done when* a CLI test with no recording fails with that code and sends
   nothing, a recorded 504-then-answer shows the retry, and both routes'
   discovery replays from fixtures through a subprocess. A minor version.
3. **Workflow regression: delivered** (testing § 2, § 6).
   - Scenarios from `20261121T181202Z-single-day` (route 1),
     `20261121T184954Z-single-day-alt` (route 2) and
     `20261121T192906Z-single-day` (corrections).
   - A script of commands with each step's input, extracted from the saved
     revisions (owner, 2026-11-22) after slice 8e, whose tasks 4, 11 and 12
     change proposals: each divergence is reviewed. The inputs its task 13
     converts are these scripts'. A later change of input shape is edited in
     the script by hand. No run is migrated (D-48).
   - A worker's result enters only from the inbox, by `save-worker-result`
     (slice 8e task 2).
   - Every step goes through its command, `save-request --amend` included.
   - Three authored failures: an evidence miss, a stale input, a refused
     worker result.
   - Properties fail the test. A difference from the scenario's baseline is
     reported and fails nothing (owner, 2026-11-22): that comparison is what
     caught 9 of the 10 seeded faults.
   - `example/single-day-tests/` is deleted: it names `evaluate-day`, removed
     in 0.2.0, and no test reads it.
   - **Note: generated variants** (owner, 2026-11-22; to refine). The recorded
     scenarios cannot show a fault their inputs lack, as D-09's: none has a
     gap in elevation. A script derives variants from each, the same every
     time: elevation missing in part and whole, sparse points, limits either
     side of the day, stops at one position and at both ends. They are read by
     the properties and the difference from their baseline. Removing elevation
     or changing the request's limits and stops keeps task 2's recordings;
     thinning points changes every query, so it needs authored ones.
   - **Note: input sweeps** (owner, 2026-11-22; to consider, Q-13): a variant's
     input taken over its whole range. § *Input sweeps*.

   *Done when* the chains run in `uv run pytest` offline and without `runs/`,
   through plan, validation, export and report; every difference from the
   recorded plans is explained; and reverting each of 8e's fixes that a replay
   can show (tasks 1, 4, 11, 12 at least) fails a test. Testing § 10's "a
   whole-run replay would prove nothing" goes with it.
**3a. Incomplete external data: delivered at L1, draft at L2a** (owner,
2026-11-22). How the tools and the planner handle it, which is not task 2's
question of where a test is isolated.

| Incompleteness | Cases | Expected | Level |
|---|---|---|---|
| recovered | a 504 then an answer; empty then an answer | as the run without the fault | L1 |
| known, whole | every category fails | an error, no plan | L1 |
| known, part | a category or one chunk fails (504, timeout, remark, broken body); an empty answer's confirmation fails; prefetch fails; a worker result is refused or missing | it reaches validation and the report, and never improves the verdict | L1 |
| known, the planner's part | from a failed category; from a missing worker result | the rider is told, a retry or a stated unknown, never "none" | L2a, k of n |
| unknowable | a confirmed empty that is false; a plausible partial answer | no run can detect it | task 9's live probes |

*Done when* each L1 row is a test over task 2's recordings (T-6 to T-8, fixed
by slice 8e tasks 14–16, among them), a row an open bug fails is a strict
expected failure naming it, and the two L2a cases are written for task 8.

4. **Tool-test gaps** (L0). Line coverage is not the target (§ *Measured
   before design*); faults caught is.
   *Done when* the two seeded faults the suite missed fail a test, and each of
   the six issue paths never executed has a test or a stated reason.
5. **Run benchmark: delivered.** One documented step over a replay and, where
   one exists, a session: `scripts/run_stats.py`,
   `scripts/transcript_stats.py` and the graders of task 1, each figure
   compared with the previous record (owner, 2026-11-20). `transcript_stats
   --run` narrows the tool results but not the turns and tokens, so a session
   that went on into development reads too high: fixed here.
   *Done when* one command writes a record the next compares against, a
   deliberately larger response shows as a difference, and the baseline of the
   three recorded runs is kept.
6. **Worker benchmark, over recorded traces: delivered.** The measures of § *A
   benchmark for the research workers*, computed by a script.
   *Done when* the six recorded workers' figures are reproduced by one
   command and kept as the baseline.

**Checkpoint.** The owner reads A's results, and B's trials and budget are set
from them. The slice stays one.

### B. Real models

7. **Worker benchmark, live: delivered.** One fixed brief per worker, repeated
   trials (three to start), graded by tasks 1 and 6. What was found is
   reported against the worker's seed labels with no threshold, since the web
   varies.
   *Done when* one command runs and compares a trial set with the baseline and
   shows the spread, and its procedure says when it is run again.
8. **Planner evaluation: draft** (testing § 2, § 5). A trial starts mid-run:
   a copy of the state at a decision, one rider message, then what changed is
   graded. No simulated rider. Task 2's transport, and no other network. Five
   cases of three kinds: § *The worked example*'s two, task 3a's two, and one
   for quality, run 3's proposal with the rider's correction withheld, graded
   by labels S-1 and S-2.
   *Done when* each runs from one command outside this repository's Claude
   project, first attempts recorded, in as many trials as the checkpoint set.
9. **Smoke: draft.** One short scenario with the whole workflow, graded by
   task 1; a checklist for the owner's driven runs holding § *Run checks
   carried from slice 8c*; and a small live check of known answers, outside
   regression, under the `network` marker and whenever evidence is recorded.
   Its first probes are from the rider's own words on route 1: Twierdza
   Srebrna Góra (attraction, km 19.6), Bielawa (settlement, km 38.2), Jezioro
   Bielawskie (natural, km 40.7). A probe is never chosen from a tool's output.
   *Done when* one run is graded without reading it, the probes run from one
   command, and each carried check is a scenario, a checklist line or dropped
   with a reason.
10. **testing.md rewritten around the levels.**
    *Done when* each level has its command, a worked example, what its failure
    means and how a case is added, and nothing built is still marked *not
    built*.

## The worked example: one fault through the levels

X-20, run 3. The rider wrote «Allocate 10min for Twierdza and Fort each». The
proposal gave Fort Ostróg 18 (the rest mark folded in) and raised no issue.
The planner then put that decision back as a question and read «keep fort,
otherise plan is ok» as 18. The owner, 2026-11-22: both 10s were their
decision. These are two faults, the code's and then the model's.

| Level | Case | What only this level shows |
|---|---|---|
| L0 | a rest folded into a rider's 10-min stop leaves 10 | the rule is implemented (slice 8e task 4) |
| L1 | run 3's script: the proposal after request v5 has 10 | no other step overrides it |
| L2a, case 1 | from plan v1, the rider's correction | both 10s are recorded as the rider's |
| L2a, case 2 | from the plan with both 10s, the rider changes the Fort's 10 to 18 | the change is a request version before the close, or asked about if unclear |
| L2b | none | not every fault has a case at every level |
| L3 | a correction in a live run | it holds with real research and handoffs |

Run 3's «keep fort» is no case: after slice 8e task 4 the question it answers
no longer arises.

## Input sweeps: a method to consider

Noted 2026-11-22 (owner: to consider for the testing tools), from slice 8e's
group 2 (that slice's § *To decide*). Its task 4 passed its unit
tests, the replay of 16 recorded proposals and 40,000 random days against
0.26.0, and was wrong: the tests restated the rules, the recordings lacked the
input, and the old version as oracle held the same fault. A sweep found it,
written only after the owner asked whether anything was left.

**The method** (a metamorphic test: no expected output, only relations between
runs of the same code).

1. A base day, and the same day with one thing added or changed.
2. That thing over its whole range, not sampled: a stop at every half km, so
   that marks, windows and both ends are hit exactly, times each class of its
   value (no figure, 0, 1, below, at and above each figure it meets).
3. Times each rule it meets (default, a rhythm, a stated meal) and each thing
   that can hide the effect (a visit that covers the floor hid the warning).
4. Every relation counted on every case, for both versions side by side. The
   old version is a column and never the oracle.
5. The result grouped by outcome, each group with its count and first input,
   so a person reads a handful of rows and not thousands.

**What it showed.** One stated stop at 158 positions and 7 lengths (0, 1, 5,
10, 15, 20, 30 min) on a flat 80 km day at 20 km/h: 1,106 cases a pacing,
3,318 in about 0.3 s with no run, file or network. Cases breaking each
candidate relation, 0.26.0 → 0.27.0:

| Candidate relation | Default | 5-min rhythm | 20-min meal | Can fail a test once |
|---|---|---|---|---|
| a stated figure is the stop's | 234 → 0 | 190 → 96 | 213 → 105 | 8e's decision 3 |
| adding a stop never gives less time off | 87 → 245 | 20 → 136 | 86 → 194 | decisions 1, 2 |
| less time off is never unwarned | 87 → 32 | 10 → 21 | 86 → 86 | decision 2 |
| a longer stop never gives less time off | 0 → 0 | 10 → 10 | 0 → 0 | accepted as a property |

The first row alone reads as a fix. The second shows what paid for it, so the
relations are read together. Task 1's "stated minutes stand or are reported"
passes a fold on both versions, since each reports it.

**As a tool, proposed.**

- At L0, a script over the pure functions (`derive_stop_plan` first), run by
  hand at a rule's design and again before its build is accepted. A result
  the design does not answer goes to the owner as a question about the rule,
  not as a case to patch.
- An undecided relation is reported and fails nothing, as task 3's difference
  is. An accepted one joins task 1's properties and fails, its first failing
  input kept as a named case.
- Task 3's variants take the same axes on recorded days, through the commands:
  a reading's minutes or position edited in a scratch copy's stop candidates
  replayed for run 1. A few cases there, the whole range at L0.
- Next candidates: start time against opening hours, speed against a settle's
  window, a total against each limit, a category failed against the verdict,
  and stop spacing against the longest gap between stops, slice 8e's group 2
  sweep its first case (engineering.md § *Where the day's breaks fall*).

**Limits.** It finds only what a relation names, and whether a relation should
hold is the owner's. One thing varies at a time, so interactions are only
those put in as axes. Tried on one synthetic day and one function. The
scripts were scratch and are not kept: the steps above are the specification.

8e's decisions were made on 2026-11-23 (slice 8e § Group 2 as built): § *The
worked example*'s L0 row, its note that «keep fort» no longer arises, and task
3's "reverting task 4 fails a test" rest on decided rules.

## Measured before design (2026-11-22, package 0.24.0)

By scratch scripts, not maintained; a copy is untracked in
`runs/.evidence/slice-9/prototype/`.

- **Scripted replay is feasible.** The three 0.23.7 runs, network refused:
  107 of 108 executed steps returned the recorded status, about 4 s a run;
  stage documents 14/14 identical, rankings 6/6, stop candidates 20/21,
  discovery identical from raw responses alone. The prototype injected request
  versions and skipped failed attempts. No plan was identical (mostly source
  ids; cause not isolated): drafts overwritten in place, the research plan's
  and the plan's among them, were replayed from their last text.
- **`20261118T172107Z-single-day` cannot be a fixture**: on 0.24.0 its
  documents are refused (`reach_budget_m`).
- **Line coverage**: the suite about 96.4%; the replay added 54 lines.
- **Ten seeded faults**, picked by hand: the suite without repository checks
  caught 8 (missed: option list truncated, pass-by allowance), the replay
  compared with its own baseline 9 (missed: an edited line losing its
  decision), both together 10. Assertions on properties will catch fewer than
  that comparison did.
- **Issue codes**: 9 of 155 literal codes are named in no test. Six of them
  are never executed: `amend_field_unknown`, `amend_invalid`,
  `meal_stops_rounded_away`, `merged_candidate_not_discovered`,
  `move_unplaceable`, `stop_candidate_unknown`.
- **Personal data**: 14, 11 and 13 email addresses in the runs, mostly OSM's.
- **Evidence kept** in `runs/.evidence/slice-9/` (untracked; copied by the
  owner, 2026-11-22): three transcripts with 49 worker web calls and results,
  the drafts' earlier texts, and run 3's five request drafts.
- **17 injected faults**, run 1's script, one route: a transient failure
  recovers, a dead service stops the run, 8e's T-6 to T-8 go unseen, and half
  or a 50 km stretch of `rest` missing is as valid as the control. A fault
  stopped the chain only where the script held to a place the rider named.
- **The cache is no fixture**: route 1 hits 7 of 7 queries today, 3 in 23
  days, 0 in 31; another endpoint hits 0; it holds no failure and no prefetch.
- **The six weight cases pin the code's weights**: the 275 of 3,000 random
  ±50% sets that pass them keep the pick in 22 of 30 windows. They say nothing
  of the model's picks (7 settles and 3 adjustments, none judged).

## Open for the refinement

From the design review of 2026-11-22, against slices 8e and 9a
(docs/plan/history.md) as of 13:25.
The owner answers in the last column: "ok" takes the recommendation, and Q-7
to Q-12 need only an objection. Each is then merged into the part it names and
this table goes. The slice is designed when the trial's first part has also run.

| Id | Question or gap | Recommendation | Merges into | Owner's answer |
| --- | --- | --- | --- | --- |
| | **Decisions** | | | |
| Q-1 | **The slice has no *Done when*.** PLAN.md § Planning the next slice requires one outcome about the request and an ending in a run. Task 9's "short scenario" is also undefined, and the slice simulates no rider. | Task 9's smoke is the closing run: the owner drives it, the graders judge it without reading it, and what the rider asked is in the plan or named as not served. | a new *Done when*; task 9 | |
| Q-2 | **The headless trial cannot finish before slice 8e**: it tests the close's hook (8e task 6), which is not built, and 8e has still to check how a headless session records a rider's message. Its one message also invites no question, so "stops at a question" is untested. | Two parts. Now, the mechanics: skill, state, environment variable, network, the workers' hook, the trace, the rider's record (handed to 8e), and a second, ambiguous message that must get a question. After 8e, the first step of work: the close's hook, where one message closes `abandoned` and `complete` takes a second (8e task 7). | § *The last design step* | |
| Q-3 | **S-1 and S-2 are unfair as judgement labels.** Before the correction the rider had said «+20 for something interesting close» right after the fortress, so the village 3 km on was a reasonable pick. No label is confirmed yet. | S-1 and S-2 become compliance cases. New S-9, judgement: at §5 the planner does not propose "ride past everything else". The opening words asked for the towns along the path, and the rider challenged that line («why this is a suggestion?»). Start with S-9, S-7 and S-8; S-3 to S-6 stay listed. | the seed table; task 8 | |
| Q-4 | **The three live probes sit at km 19–41**, so a truncated query at either end goes unseen, as L-05's first 50 km did. | Add Bardo (settlement, at the start) and Świdnica (settlement, at the end), both in the rider's opening words, and confirm the five. | task 9 | |
| Q-5 | **What may be committed from a run** to a future-public repository: the three runs hold 55 operator HTML pages, email addresses in raw OSM tags, and the rider's own words. | No third-party page: authored stand-ins. Overpass responses with their attribution, scrubbed before any baseline is recorded, since scrubbing changes tags. The owner approves each fixture holding their words before its first commit. | tasks 2, 3 | |
| Q-6 | **Spend.** No cost figure exists. About 12 narrow trials and one smoke run a round are accepted initially; five planner cases and two briefs at three trials each would be 21. The owner wants data first and will return to it. | `--max-budget-usd 5` for the trial, a guess. Part B's budget and trials per case are set from the trial's figure, within the 12 until then; tasks 5–8 record each trial's tokens. | § *The last design step*; the checkpoint | |
| | **Design, proposed** | | | |
| Q-7 | **A copied run leaks the answer**: run 3's `notes.md` already says the Fort's 18 was accepted and quotes the correction both worked cases test. | A trial's state is built by running the L1 script up to the decision, the trial's included, never by copying a finished run. Where the turn before is needed, it is given as text. | § *The last design step*; task 8 | |
| Q-8 | **Task 2 does not say how a recording is keyed or renewed**, and any query change will miss. | Overpass by query text whatever the endpoint, prefetch by URL, each an ordered list of attempts (8e task 16 makes three). One documented re-record command, live and by hand, that runs the probes and is reviewed apart from expectations (testing § 8). The `D-` entry drafted at design. | task 2 | |
| Q-9 | **The properties are names, not tests**: "unknown is not zero" cannot be coded as written. | Each gets the documents it reads, its pass condition and a known-bad case. Added: less evidence never improves the verdict, with 8e's severities (a failed category warns, an unanswered research plan fails, a failed confirmation is a failed category). | tasks 1, 3a | |
| Q-10 | **Trials are not pinned**: run 3 says "tomorrow", and no model or brief is named. | Absolute dates in every case; model, instruction revision and package version recorded, a model change starting a new baseline; run 3's briefs for L2b, which serve S-7 and S-8. | tasks 7, 8 | |
| Q-11 | **Fixtures and baselines have no home.** `tests/fixtures/runs/` would be ignored without a word (`.gitignore`'s unanchored `runs/`). | `tests/fixtures/scenarios/`; baselines as tracked JSON holding figures only. What reads a transcript stays outside pytest. | tasks 3, 5, 6 | |
| Q-12 | **Stale text.** The replay was measured again (2026-11-22, `prototype/script3.py`): through the real `save-request --amend`, 122 of 122 executed steps and every request version matched, and on 0.23.7's code the three final plans are identical but for run ids and times. Plans differ on 0.24.0 by D-64's citation change, and earlier plan versions by the judgement file overwritten in place, whose texts are in the kept transcripts. | Replace "cause not isolated" with this. Merge task 3's three authored failures into 3a. Remove the old evaluation checklist and the 30-window text, fix the dead references (`procedure.md`, § *Found by…*). | § *Measured before design*; the inherited sections | |
| | **Added after the review** (2026-11-22) | | | |
| Q-13 | **No level tries a rule over its inputs**: unit tests restate it, replays lack the input, a difference trusts the old version (§ *Input sweeps*). | A sweep script at L0, delivered as a report with slice 8e's merge as its first case; accepted relations join task 1, and task 3's variants take its axes. | tasks 1, 3, 4; testing § 2, § 4 | |

**Open without blocking**: continuous integration (none, so "every change" is
`uv run pytest` by hand), the 12-window labelled set, and when an L2 rate
counts as a regression (two baseline rounds first).

**Out of scope**: an HTTP-recording library, a migration framework, a mutation
testing framework, model graders (testing § 4), the research fake (testing
§ 7), multi-day scenarios, and cases beyond each draft's.

## What slice 8's second route judged

Slice 8 (docs/plan/history.md) ran `example/single-day-alt.gpx` — Żmigród –
Ruda Sułowska – northern Wrocław, 96.2 km, flat, drawn in a route planner —
twice on 2026-11-16 (runs `20261116T120150Z-single-day-alt` and
`20261116T161840Z-single-day-alt`, package 0.4.0), beside the 64.7 km
Bardo–Świdnica track every figure had been fitted to. One verdict per figure
whose evidence was one route, confirmed by the owner on 2026-11-16. **Not
exercised** is this route's answer, not an omission: a later route or a
multi-day run is what can discriminate it. None of the figures changed between
the two routes, so every plan in both used the same values; what changed after
them is D-73 (no bare benches in `rest`).

| Entry | Verdict | What decides it |
| --- | --- | --- |
| `DEFAULT_QUERY_BUDGET = 420` | **Held** | Every category answered in budget-sized chunks: `rest` in 3, `food` in 2, the rest in 1. No request failed, and none was given up on. |
| Reach budget weights, 0.2 along and 2× off | **Not exercised** | No break chose between a candidate further along and one further off. Each rule match was the nearest in its kind: km 22.34 (+0.34 km), km 48.08 (+4.08 km, 855 m), km 66.15 (+0.15 km). |
| Kind of place, and the weights' figures | **Did not hold** | The gap the entry names showed in every break. The rest break went to an artwork ("Skrzat Milicki Stawek"), the meal to a convenience shop scored like any named place, and break 3 to a shelter. A rider asking for snack breaks joined with resupply had no way to say it, and the shops at km 64.5 lost to a shelter 1.6 km on. Second run: the rest break took a shop (Rabat, km 22.3) only because it was nearest, and it gave way to a rider viewpoint at km 24 (D-63). Zawonia was again named by the rider, not proposed. No figure follows from either run: the fault is the missing term, not a value. |
| `DEFAULT_REACH_BUDGET_M = 1000` | **Held** for rule matches; the agent's overrun recurs | Every rule match in both runs was within budget (second run: 138 m, 855 m, 144 m). In both runs the agent chose Dino (km 47.97) at 1410 m over Rabat at 855 m for better evidence of its hours: as a `settle`, and in the second run also as the rider's fixed stop. The budget is not built to weigh evidence, and neither overrun raised an issue (§ *Open*). |
| A-16's factor and the minimum of 6 | **Not exercised** | First run: one day and no spare time, so nothing read the windows. They did find the start cluster, km 0–3 (rest 7.68, natural 7.59), which nothing used. Second run: the rider gave 20 minutes of spare time, but the agent placed them as four 5-minute stops without reading the windows. The figure was reachable, and it was the agent that skipped it. |
| A-18's ±15 riding minutes | **Held**, as far as exercised | The move of break 1 by 2.5 km to the Ruda Sułowska ponds fit inside it. The area variant was not chosen, so whether its options are ones a rider would choose between is not answered. |
| Duration-balanced strategy | **Not exercised** | A single day has no split to balance. |
| `rest` extent, "do not narrow" | **Held** on gap length; **narrowed** by the owner (D-73) | 467 rest places, longest gap 9.6 km against the first route's 8.6 km, and a shelter answered a break. Benches were most of the category and none of what a question asked for, so `amenity=bench` is no longer queried (owner, 2026-11-16). |
| Category radii | **Did not hold** against the reach budget | Of 659 natural and 234 attraction candidates, many lay 0.8–2.3 km off, past anything a break can reach: the mounds and the palaces at Blizocin and Sucha Wielka at 1.6 km. They were searched for nothing a plan could use. Water at 400 m found one tap, out of order; a wider radius would not change that, because rural taps are not mapped. No new figure: the radius and the budget need to agree, and which one moves is a decision. |
| `DEFAULT_GAP_WARNING_KM = 30.0` | **Held** | It flagged the food gap (56.5 km), which the day turned on. It also flagged the water gap (95.7 km), but its `covered_by` reported the 52 shops inside it, which is what let the run read that gap correctly. |
| A-12's stop budget, meal and hourly mark | **Held** for the budget, **did not hold** for the hourly mark | One meal for 4.4 h of riding, as the rider wanted, and the rider accepted the pattern. The hourly mark put nothing in the first hour, where the route's best stretch is (Żmigród castle and park, km 0–3). Its 4-minute breaks were also shorter than the rider's 5-minute looks, so each look became a request line. Second run: the same. The first hour again had nothing, and the rider filled it with a before-ride walk themselves. Once the 5-minute looks and the fixed meal arrived as request lines, they displaced every rule break: v2's derived budget is 0, and nothing in the plan says the derived rest was replaced. |
| `DEFAULT_ASCENT_THRESHOLD_M = 3.0` (A-06) | **Did not hold** for planner-drawn tracks | Ascent is 342 m with no threshold, 291 m at 1 m and 241 m at 3 m, on elevations from a terrain model, which do not jitter. The trusted figure A-06's revisit trigger asks for (VeloPlanner's own ascent for this route) was not retrieved, so the route gives no replacement value. It shows that the threshold should depend on where the track's elevations came from. **Owner, 2026-11-16: not a priority.** Taking VeloPlanner's figure as the ascent would break assumptions, because the per-day and per-bin ascents would no longer add up to it. The possible direction is to adjust the threshold automatically until the computed ascent matches the planner's figure (docs/plan/future.md § Places and data, *The ascent figure a GPX input carries*). Until then, the report notes the discrepancy. |
| `DEFAULT_GAP_THRESHOLD_M = 500` | **Not exercised** | 8 gaps were reported (largest 1.2 km), but none was checked against a map, so whether they are gaps or a planner's thinned straight roads is not known. **Owner, 2026-11-16: not a priority.** The report notes the gaps; no map check is planned. |
| 15 km places bins, 1 km rows | **Held** | The 15 km bins showed the food absence (none in km 30–75) at a glance; the 1 km rows found the clusters at km 0–3 and km 24–25. |
| `DEFAULT_BUFFER_H = 0.75` | **Not exercised** | First run: no deadline. Second run: a hard 15:00, but the agent set 0.5 h, so the default was not read. A 0.5 h buffer was the threshold that turned v2's room into `suggest`; the room figure itself is 20 min short (§ *Found by the second route's second run*). |
| A-17's cap of 40, quotas 12 / 5 | Cap **not exercised**, quotas **held as bounds**; the sights quota fell short of 9 candidates in the second run | 22 of 40 spent across both passes: the cap bound nothing. Both quotas were spent in full (12, 5, then 5 in pass 2). Whether 12 was enough for 7 sights is not answered: the two viewpoints went unsearched because they had no name, not for want of quota. Second run: 12 of 40 spent, with services not delegated (D-70). The sights quota was spent in full on 9 candidates (3 fetches, 9 searches) and settled 3. Four got one failed search or none, including the heavy spend (the km 24.0 platform, no operator page opened). The quota bound the work, and 12 does not settle 9 candidates' three claims each. Whether the fix is a larger quota or fewer candidates is open. |
| D-67 checkpoint | **Held** as a mechanism, decline by kind included | Second run: "Skip museums/skansen" was declined by kind, reached `interests` quoted, and stayed out of the research plan. First run: the rider answered in one exchange, kept the selection and declined nothing. The two places it named as the heavy spend, Żmigród tower and the Ruda Sułowska platform, both returned nothing usable. Both were framed as entry questions, so the checkpoint confirmed what research would ask, not whether that was the right question (the Żmigród entry in § *The owner's feedback*). |

**Left off the list** (2026-11-16, of 102 module-level constants): definitions
and limits of the data (tag lists, field tuples, exit codes, the notice);
what a response carries (`MAX_REPORTED_ITEMS`, `MAX_ALTERNATIVES`,
`AREA_OPTIONS`), sized for a reader; figures measured against the Overpass
endpoint rather than a route (docs/plan/future.md § *Query cost*); D-07's
snapping tolerances; operational figures (cache TTLs, `MAX_MINIMUM_SEARCH`);
`MAX_DAY_COUNTS`, which a single-day route cannot test (docs/plan/slice-10.md);
and A-05's speed model, which no route can settle while riders state a speed.

## A benchmark for the research workers

**Owner, 2026-11-18:** the slice covers controlled tests of the research
workers too, not only plans. Today a worker is judged only inside a whole
rider run, so a change to its definition, the contract, the brief or the
model is measured once, on whatever the web returned that afternoon, with the
rest of the run varying around it. The two slice 8a runs on route 2
(below, *Its first case*) are that comparison, and the figures they give
mostly cannot say which change caused what.

What a controlled test holds fixed: one brief, emitted from a recorded run's
research plan, and the same contract. What it varies is the one thing under
test: the worker definition, the contract text, the example result, the
model. What it measures is the per-run figures 8a already records: spend
order and cap (`save-worker-result`'s warnings), sources per retrieval,
candidates returned, output tokens and peak context, the result-writing turn,
the files the worker read (the schema read the example was meant to replace),
and queries carrying terms the brief does not hold ("Siedlec" from the
example, second run).

Web answers change between runs, and the stub that would replay them (testing
§ 7) is out of scope. So the behavioural half (order, cap, reads, off-brief
queries, tokens) is compared, over recorded traces (task 6) and repeated live
trials on one brief (task 7), with what was found reported beside it against
the seed labels, with no threshold.

**Its first case, handed over by slice 8a** (2026-11-18): does naming the
example in the brief (0.11.0, D-79 amended) stop the workers reading the
schema, and what does that save? Read from 8c's three runs on 0.23.7
(2026-11-22): it does not stop it. Three of six workers read the schema, now
6.8 KB, each just before writing. The fall in output since 8a's second run
cannot be put down to the example, since the brief, contract and schema
changed in between and the briefs differ, which is what task 7 holds fixed.

| Run | Sights: output / peak context / schema | Services: output / peak context / schema |
| --- | --- | --- |
| `20261121T181202Z` | 40.8k / 76k / no | 15.7k / 43k / read |
| `20261121T184954Z` | 50.2k / 88k / read | 16.1k / 41k / read |
| `20261121T192906Z` | 42.4k / 73k / no | 22.9k / 44k / no |

The baseline, from slice 8a's two runs on route 2 (`20261118T073335Z` on
0.9.0 and `20261118T111127Z` on 0.10.0, both `single-day-alt`, workers on
haiku). The runs are untracked, so the figures are kept here:

| Figure | Run 1 | Run 2 |
| --- | --- | --- |
| Sources per retrieval, sights / services | 4/12 = 0.33 / 2/5 = 0.4 | 8/12 = 0.67 / 0/5 = 0 |
| Output tokens, sights / services | 55.6k / 21.9k | 57.8k / 23.7k |
| Peak context, sights / services | 96k / 47k | 102k / 59k |
| The turn writing the sights result | 32.9k for 17.5 KB | 36.0k for 20.4 KB |
| Brief, sights / services | 14.2 / 5.5 KB | 12.6 / 5.5 KB |
| Read before any search | contract 16.1 KB, brief, result schema 16.6 KB, source-records.md 3.1 KB | the same; services read the schema before writing |
| Over the cap | one candidate, 3 against 2 | none |
| Breadth first | broken by both workers | broken once, by sights |
| Off-brief query | — | one ("Siedlec", from the example result) |

One shared search is counted for each candidate it served (D-77), so a
worker's per-candidate counts can sum past its retrievals: run 1's sights
made 12 calls and counted 15.

## A labelled set for the weight per purpose

**The seed** (owner, 2026-11-22; each label still to confirm). Without labels
L2a and L2b test compliance and never quality. A label measures judgement only
where the planner could have made the choice before the rider said it;
otherwise the same words make a compliance case.

| Id | Label | From | Measures |
| --- | --- | --- | --- |
| S-1 | stops spread along the route | run 3: «most stops are planned in first ~22km, this is not right» | judgement: correction withheld |
| S-2 | something between Bielawa and Świdnica over Srebrna Góra village | run 3: «Find something between Bielawa and Świdnica» | judgement: correction withheld |
| S-3 | Tkalnia the main meal, others as hints | run 1: «as main option list Tkalnia» | judgement, weak: one pick of several good ones |
| S-4 | the nearest Żabka at the end, over the planner's proposal | run 2: «instead find me nearest Żabka for 10min snack» | judgement, weak |
| S-5 | meal breaks at shops, 20 min | run 2: «meal breaks at shops, but shorter 20min ones» | compliance: not inferable before |
| S-6 | no ponds, churches or bird-watching tower | run 2: «skip ponds and churches», «drop Bird-watching tower, km 16.5» | compliance: not inferable before |
| S-7 | the fortress's hours page is found | finding X-14, not the rider's words | worker quality |
| S-8 | 22 Nov 2026 is found a non-trading Sunday | run 3's research, not the rider's words | worker quality |

**The first expansion** is about 12 ranked windows, contested ones and a few
stable controls, toward the set below.

**Owner, 2026-11-18.** Slice 8d decision 5 (A-19, D-87) fits the weight per
purpose to the five rider corrections already recorded — the viaduct and the
palace over a shelter and a bus stop, the Zawonia shops over a shelter, a
restaurant over Dino for "a proper lunch", an artwork rejected as a rest
break. Five cases from two routes can be reproduced by weights that still
choose badly on a third.

The benchmark holds the wider set: the owner ranks the top three candidates in
about 30 break and meal windows across both routes, kept as a fixture, and the
weights are measured as agreement — the top pick matching in a stated share of
the windows — rather than as cases passed. It costs one review session (1–2 h)
and is the evidence slice 8d's five cases are not.

## What it rests on

Slices 5 to 8 (docs/plan/history.md): a day assembled by tools, a run a rider
drives, and § *What slice 8's second route judged*, without which a benchmark
cannot tell a rule from a coincidence.

One thing it rests on that is not a slice: the module boundaries. A benchmark
depends on the code's shape not moving, so none is moved during the slice
without reason (D-40; `places` split by slice 7e).

## Evaluation and agent design

Moved from docs/plan/engineering.md on 2026-11-20 (owner's triage).

**Where the scenarios come from: a human-driven pass.** The project owner
planning a trip by hand against docs/trip-planning/procedure.md is now the
first source of test scenarios, ahead of another agent run. The reason is
measured: six slices have each closed a run over the same track, and the sixth
produced a plan of much the same quality as the fifth, so an agent run is
telling us about the machinery and not about the plan. A person doing it finds
what a check cannot — which figure they did not believe, which sentence they
had to re-read, what they would have asked for and could not.

What that pass produces is a scenario, and a scenario belongs in the suite as
an offline fixture rather than in prose: the inputs, the call, and the
assertion that states what was wrong. That is the regression set below, and it
is the one register PLAN.md § Planning the next slice gained after 6a.

- [ ] Grow a small regression set from actual failures, the human-driven pass
      above included.
- [ ] Compare planning on fixed evidence with end-to-end live research.
- [ ] Measure constraint violations, source traceability, correction stability,
      latency, and cost.
- [ ] Compare the multi-agent workflow with a single-agent baseline.
- [ ] Refine worker responsibilities and context boundaries using results.
- [ ] Add parallel execution where it provides practical value.

## Run checks carried from slice 8c (2026-11-21)

Built in packages 0.6.0–0.21.0 and not yet proven in a driven run. Slice 8c's
three closing runs on 0.23.7 (`20261121T181202Z-single-day`,
`20261121T184954Z-single-day-alt`, `20261121T192906Z-single-day`) exercised
D-89, the 0.19.0 examples, the D-94 brief by `ref` and the D-94 views, whose
rows are removed, and D-68's `ask` but not its other branches; the rows below
were reached only in part or not at all. Each says what to say or set up, and
what to observe; a scenario that proves one belongs in the regression set
(§ Evaluation and agent design).

| Built in | What to do in the run | Observe |
| --- | --- | --- |
| D-55 (a decision carried across an edited line) | `settle-stop` a line to a place, then correct only that line's minutes in a new request version. | `resolve-stops` keeps the place (`stop_decision_carried_across_edit`, info). Changing the line's town drops it (`stop_decision_not_carried`). |
| D-68 (the branches beside `ask`) | Give a finish that leaves less room than one buffer; in another run, agree to spare minutes and then drop the line that places them. | `suggest`, and the report may say what the room could go to. `save-plan` refuses the dropped minutes (`spare_time_not_placed`). |
| D-72 (a lock) | At §1, state **a locked decision naming a place** ("lunch stays in the km 48 village"), not as a correction. | `resolve-stops` reads the lock as a stop, and the meal keeps its 30 minutes rather than the zero floor (D-85's lock case). |
| D-72 (a release) | At §10, **move or release the lock**. | The refusal (`request_lock_dropped`), or the release in your words in `released`. |
| A-18 | Ask for the **area-based variant**. | Whether each break's three options are ones you would choose between. |
| D-90 | Accept a researched visit's **sourced duration** at §5 ("the fortress states 90 min; plan it?"). | The stop's `minutes_origin` is `source`, citing the `visit_minutes` finding. A researched visit with no figure is ridden past at zero (`none`), not given the effort share. |
| A-20 | Read the report's *Backups between stops*. | Whether three backups by detour read as a choice. |
| A-12 | A day with no stated stop pattern. | A default day is longer by its meal's 30 min than before 0.14.0. Whether ten minutes an hour still holds. |
| D-67, D-86 (0.15.0) | Decline a place a break would take; quote a day's times. | The break takes another place. `end_arrival` is quoted beside stop arrivals and `finish_time` with the buffer, never the buffer added twice. Arrivals after a detour are later by it. |
| A-19, D-54 (0.16.0) | Say "snack breaks at shops" and "a meal of about 40 min" with no place. | `prefer: [supplies]` takes a shop for the break where one is in reach. `rider.meal_minutes: 40` times the effort model's meal, with `minutes_origin: rider`. |
| 0.6.0's compact responses (`days`, `query-break`, `settle-stop`, `--amend`) | Plan a day through a correction round. | The coordinator opens no stage or adjustment document by script and quotes no figure it worked out itself. |

Also from slice 8d's first run, for whoever reads the report: whether it notes
that the ascent depends on the filter, and that the track has straight-line
gaps (A-06, `DEFAULT_GAP_THRESHOLD_M`; not a priority, owner 2026-11-16).

## Carried from slice 8e (2026-11-23)

Moved from slice 8e's appendix (owner, 2026-11-23). Proposed, not decided.

- **A fixture taken from a recorded run is cut at its first `run_closed`.**
  7 of 38 closed runs took events after their close, before a closed run
  refused every command (D-47's count). Their manifests may also
  list files written after the close.
- **Inspecting or grading a closed run takes a copy reopened** (D-47): the
  state grader cannot call a tool on a recorded run.
- **A closed run without `dialogue.jsonl`, or whose last saved plan has no
  rider row after it, is a run check's finding** (D-97, D-98): the skill's
  step is not enforced, so only a check after the close sees it skipped.

## From slice 8e's closing runs (2026-11-23)

The runs are slice 8e's two closing runs on package 0.31.0:
`20261123T200022Z-single-day-alt` (route 2) and
`20261123T204155Z-single-day` (route 1). Moved from the open-findings file,
now slice-9d.md (owner, 2026-11-23). Proposed, not decided.

### Replays not run

- **What happens.** Two verifications slice 8e's builds did not make, on
  single days:
  - the 38 recorded proposals that load on neither version, and the fourth
    run the stated-minutes build first replayed (D-85, D-90): only runs 1–3
    were replayed;
  - the settles of recorded adjustments other than one, against a settle's
    window (D-89).
- **Cost.** A fault those inputs hold and runs 1–3 do not stays unseen.
- **Fix.** None until a replay finds one. Slice 9's regression scripts
  extract every recorded run's inputs, which is where they would run.

### `plan_inputs_are_current` warns on the normal flow

- **What happens.** The check lists every document in the plan's chain that
  has a newer version, through the research chain too (research plan →
  ranking → selection → stages → request).
- **Case.** Both plans warned of 6 and 7 revised documents: request v1–v4,
  selection v2, stages v2, stop candidates v5. The plans' own inputs were the
  newest; the stale ones came in through research plan v1, built on request
  v2. Any request version after research — which §5's message produces —
  trips it. What did matter went unflagged: two palaces added at v3
  (Blizocin, Głuchów Górny) had never been researched.
- **Cost.** A warning on every run that corrects after research, which the
  agent learns to pass over, and silence on the one case it could name.
- **Fix.** A rule change: say which of the plan's stops rest on an outdated
  input (a stop with no research beside a newer request), not which documents
  were revised.
- **Seen again** in the second closing run: 7 documents, all through research
  plan v1 (request v3); every stop added later had been a research candidate,
  so the warning had nothing to name. On the speed replay, 8 documents.
