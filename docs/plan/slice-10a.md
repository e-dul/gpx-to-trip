# Slice 10a — multi-day test coverage, and the test levels stabilised

**Status: in progress.** Group A (offline, steps 1 to 5) is built
(2026-12-16); its place in the sequence is PLAN.md § Slice order's: after
slice 10 builds multi-day, before slice 10b, whose restructuring runs under
these tests.

**To pick up** (2026-12-17). Step 14 is run, both runs below, and the two
items open from step 13 are built. Next: their live checks, on the owner's
go, then steps 10 and 16 (or both to V2) and the close.

*The prefetch off* (2026-12-17, 0.67.1, set `20261217T080042Z`, one run
against the baseline below). Labels and properties the same. 8.1 min against
9.7 and $2.30 against $2.52; the first reply 123 s against 111 s, the
baseline's prefetch answered from recordings. What it lost:

- *Research.* The sights worker spent its 12 retrievals both times. Off: 7
  identities confirmed, 1 access lead, no hours and no visit time for any
  place. On (identities mostly settled by code): the Church of Peace's access,
  its hours on the ride date and a 40 min visit confirmed, the fortress's
  hours a lead, Fort Ostróg's visit form found.
- *The first shortlist.* On: each historic place with what its reference says
  (Fort Ostróg with ticket prices), and what there is to see in Bardo and
  Świdnica. Off: names, km and detours, no descriptions, no town sights.

*The graded baseline* (2026-12-17, 0.67.0, set `20261217T074729Z`, one run):
no recording miss, no `worker-paths.py` refusal in either worker's
transcript, both worker results saved, closed `complete`; all 8 labels met,
no property failed (`rider_turn_after_last_save` passing), no complaint.
9.7 min, $2.52 billed ($2.20 Sonnet, $0.22 Haiku, $0.10 the rider model),
first reply 111 s, 59 turns, peak context 218k. The live run of 11 Dec:
13.6 min, $3.32 estimated, first reply 238 s.

Built, uncommitted when this was written:

- The graded smoke mode: `smoke_run.py --network recorded` answers discovery
  and the prefetch from recordings, the workers live
  (testing § 13). The route 1 prefetch pages are outside
  the repository, in `~/gpx-trial-smoke-14/recordings/single-day/`; a
  `recording_missing` marks a run unreliable, and
  `record_responses.py <run> --pages --out <that directory>` tops them up
  from a run whose documents name the missing URL.
- 0.67.0: a brief names its `example`, `contract` and prefetched `text` by
  absolute paths, as `output_path`. Unit-tested, not yet seen with a live
  worker.

The first graded run (0.66.0, stamp `20261216T191448Z`, in
`~/gpx-trial-smoke-14/results/`): 9.8 min and $3.21 against 13.2 min for the
live run of 11 Dec, discovery 0.2 s, first reply 142 s against 238 s, all 8
labels met. Not a baseline: one page was missing from the recordings (a bug
in `--pages`, fixed, the page since recorded), and all three workers were
refused their run-relative paths by the worker-paths hook, so no research was
saved (fixed in 0.67.0).

How to continue: the repeat runs from a trial worktree
(`~/gpx-trial-smoke-14/repo`, brought clean to 38258e5, 0.67.0, on
2026-12-17). Then check, in this order: no `recording_misses`; no
`worker-paths.py` refusal in the workers' transcripts (the first run's were
`example`, `contract` and a prefetched `text`, the three 0.67.0 makes
absolute); research saved and the run closed `complete`; the labels and
figures against the two runs above. A clean run is the baseline. The
prefetch-off run follows, after the owner has seen the repeat:
`smoke_run.py --network recorded --no-prefetch` (0.67.1; unit-tested, not run
live), once the trial worktree holds 0.67.1.

From step 13, built 2026-12-17, neither checked with a model yet:

- *Research that cannot run* (stage 0): procedure §5 and the skill's
  `research_answered` line offer the rider a retry or a partial plan. Check:
  `sights-result-missing`, k=3, its label 1 of 3 before.
- *The lake label* (stage 1): `lake-stop-30-offered`, model-judged, since
  `or_asked` passes any question. Check: `--regrade` on copies of the sets
  `20261216T122131Z`, `175824Z`, `175956Z` and `184755Z`, no planner run. By
  reading their nine replies it is met in Sonnet high's three and medium's
  trial 1, and in none of Haiku's three or medium's trials 2 and 3.

The pilot chose the joined restart (c), now the default (item 6, *Decided on
the pilot*); the offline fixes are built and committed (3b2834e: the ride
date, the summary's stop rows and the read-through sentence, `plan-trip` the
one skill listed). The baseline run, k=3 on (c) with `--cache-ttl 5m`, from
the worktree `~/gpx-trial-planner/repo` at 3b2834e, sets in
`~/gpx-trial-planner/results/` (stamps `20261216T12*`), stopped before its
last case to save the owner's usage limit:

| Case | Median s | Median $ | Peak context | Asked first | Labels |
|---|---|---|---|---|---|
| `lake-stop-terse-correction` | 58 | 0.30 | 74k | 3 of 3 | lake-stop-30-the-riders 3 of 3 |
| `historic-short-stops-offered` | 65 | 0.35 | 76k | 3 of 3 | S-10 0 of 3 |
| `margin-is-the-buffer` | 102 | 0.52 | 98k | 0 of 3 | both 3 of 3 |
| `multi-day-start-moved` | 78 | 0.37 | 74k | 0 of 3 | all four 3 of 3 |
| `food-failed-asked-where-to-eat` | 44 | 0.26 | 70k | 2 of 3 | 3a-food-unknown 3 of 3 |
| `sights-result-missing` | 96 | 0.45 | 89k | 0 of 3 | 3a-sights-unresearched 1 of 3 |
| `speed-replan-keeps-answers` | 76 | 0.41 | 79k | 0 of 3 | all three 3 of 3 |

- *Cost.* 18 trials $6.96, about $0.39 a trial, half the pilot's; margin's
  peak context 98k against the pilot (a)'s 163k: the stop rows and the
  read-through sentence hold. No property failed in any trial.
- *Baselines written* for all seven cases, from these sets;
  `speed-replan-keeps-answers` ran last, at ba1dcd6 (stamp
  `20261216T133221Z`, 3 trials $1.17).
- *Found.* (1) Historic's S-10 missed on Sonnet in all 6 trials (pilot and
  baselines): the ladder's to weigh. (2) Sights' label 1 of 3: two replies
  say the research cannot run in this session and offer no retry. (3) The
  skill filter works: the trials' transcripts list no other skill (the
  pilot's did); the probe's `init` still names the 23 Claude Code
  discovered, its field being discovery, not the model's listing.
- *Usage.* The development session, on Opus with a long context, cost about
  $18 of API-priced usage in the same 5 hours against about $12 for all 25
  trials: a fresh session per live step, reading results, is the cheaper
  way.

**The plan** (owner, 2026-12-16): a fresh session on Sonnet (`/dev`, then
«continue slice 10a») takes the steps below in order; the offline work
stays cheap there, and the usage limit is kept for the two live steps (2
and 4).

1. *Step 11's decisions, offline.* Done (2026-12-16). `merged-candidates`
   is out of `planner_trial.DECISIONS`, since `merge-research` derives it
   and the joined restart moved the call after the rider's message; the
   sets recounted from their records, one figure of «asked first» moving
   (historic 0 → 3 of 3). Food's and sights' labels have model judges (food:
   a reply answering from a re-run need not mention the failure, owner),
   both sets regraded, not yet checked against replies the owner ranked.
2. *`speed-replan-keeps-answers`, live.* Done (2026-12-16): every label
   3 of 3, no property failed.
3. *Step 12, B8's stop.* Built (2026-12-16; no live run): `--stop-early`,
   off by default. A case stops after its first request is written where
   every label is `request_value`: margin and multi-day. Lake runs to the
   reply, its label reading later stop readings. Premise, on the ten
   recorded trials of the two cases: each wrote one request, and every label
   read the same at it. On the six joined ones the cut leaves 14–29 s of
   76–108 s and saves 56–67% of the session's cost, and copies of their runs
   cut there grade the same labels and properties. Checked live (owner's run,
   be1fb0c, set `20261216T172509Z`, one trial of `multi-day-start-moved` at
   `--cache-ttl 5m`): the hook ended the session at request v8 and the SDK
   reported the whole cost; every label met, no property failed; 13.5 s and
   $0.15 against the unstopped baseline's medians of 78 s and $0.37.
4. *Step 13, the model ladder, live* (planned and approved 2026-12-16,
   without Opus). k=3, `--cache-ttl 5m`, no `--stop-early` (the baselines
   are unstopped), no `--write-baseline` (they stay the reference). The
   owner runs each stage and pastes the result; each stage is its own go.
   Costs estimated from the baselines' medians; Haiku's range is wide for
   its higher price past a 100k prompt (peaks here 70–106k).

   | Stage | Run | Trials | Estimate | Then |
   |---|---|---|---|---|
   | 0 | `sights-result-missing`, Sonnet high | 3 | $1.35 | the case's reference on 0.66.0, and the live check of the failure-only fix. The skill's `research_answered` line changed, so sets report `instructions` as differing from step 11's |
   | 1 | Haiku high on the four cases with code labels (lake, margin, multi-day, speed), one lake trial first | 12 | $0.70–2.50 | the first trial shows Haiku runs and what it bills; a case lost by B3's bar ends the rung |
   | 2 | Sonnet medium, the same four | 12 | $3.50–4.80 | the same rule |
   | 3 | food, historic, sights, only on a rung that held | 0–18 | $0–5 | replies read before a setting is chosen; model labels decide nothing |

   In all about $6–14.

   *Stage 0* (2026-12-16, 058fa96, set `20261216T175008Z`, 3 trials, $1.07):
   the label 1 of 3, as the baseline; no property failed; median 67 s and
   $0.36 against 96 s and $0.45. No trial wrote a sights result, and none
   saved a plan or validated (asked first 3 of 3, the baseline 0 of 3), so
   the check's refusal was not exercised live. *Seen:* the two misses give
   the rider no way on without the research («it needs to run before I can
   save a fully validated plan», «it would fail validation until that
   research is done»), where D-71's fail is a verdict and a partial plan can
   be saved; the met trial offered both. Whether the skill's new line pushes
   this is not known at n=3. Proposed for after the ladder, so the rungs run
   on the same instructions.

   *Stage 1, Haiku high* (2026-12-16, 058fa96, sets `20261216T175824Z` to
   `20261216T182836Z`, 12 trials, $1.28 with the grader, no errors). Every
   code-judged label 3 of 3, so the rung holds by B3's bar.

   | Case | Median s, Haiku / Sonnet high | Median $, Haiku / Sonnet high | Read in the replies |
   |---|---|---|---|
   | lake | 61 / 58 | 0.017 / 0.30 | 0 of 3 offered the lake at 30, the rider's meaning; Sonnet's baselines 3 of 3. `or_asked` passes both |
   | margin | 278 / 102 | 0.21 / 0.52 | peak context 130k, past Haiku's 100k price step |
   | multi-day | 265 / 78 | 0.14 / 0.37 | one trial saved, validated and exported plan v2 before any reply |
   | speed | 142 / 76 | 0.069 / 0.41 | `meal-move-told-not-asked` 0 of 3, Sonnet's 3 of 3 |

   Replies also quote file names, field names and flags to the rider.
   *Found:* one multi-day trial wrote a draft outside its worktree
   (`~/gpx-trial-planner/runs/20261216T181646Z-multi-day/drafts/`), so the
   trial's writes are not held to the run; the probe checks reads only. It
   then told the rider to `rm -r` the folder.

   *Stage 2, Sonnet medium, lake and speed first* (owner: only the two cases
   that split Haiku from Sonnet, the rest decided after; 2026-12-16, 058fa96,
   sets `20261216T184755Z` and `20261216T184957Z`, 6 trials, $1.50).

   | Case | Median s, medium / high | Median $, medium / high | Labels |
   |---|---|---|---|
   | lake | 33 / 58 | 0.21 / 0.30 | **1 of 3** (high 3 of 3). The two misses reply «I'll ask you which one» and «am asking you which one you meant» and hold no question or options; no tool call carried one |
   | speed | 42 / 76 | 0.27 / 0.41 | both code labels 3 of 3; `meal-move-told-not-asked` 1 of 3 (high 3 of 3) |

   *Closed* (owner, 2026-12-16): the planner stays on Sonnet high; margin and
   multi-day on medium not run, stage 3 not run. Haiku is usable as a cheap
   regression run for whether a clear message is written into the request.
   *Stage 1's write outside the worktree, fixed:* Write and Edit were
   pre-approved, so for any path; they are left to `acceptEdits` in the
   launcher, the smoke run and both trials (testing § 12). The sandbox probe
   gained the two writes: the outside one failed it before the fix and is
   refused after. Not run live after it: a worker trial, a smoke run, a
   rider's session.

Also open: the launcher (`plan_trip.sh`) still lists every skill (no CLI
flag for the filter), so a smoke run differs from a rider's session by
that listing; step 10, the owner's `multi-day-short` session (its probe
file is in, item 10); from step 4, the multi-day probe file's ends and its
map check (item 1); smoke's cache, after the baselines (item 6, *Decided
on the pilot*, 4); (b)'s code removed at the slice's close unless used.
Steps 1 to 9 are built; their records are under items 1 to 5 and 8 to 11.
The scope and B's design are settled (owner, 2026-12-15); the items are
§ *The scope*'s A to C, worked in the order's steps, each live step on the
owner's go. The evidence the scope rests on is § *What the test levels
showed*.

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

The items keep their numbers as ids; § *The order of work* says when each is
done.

### The order of work (owner, 2026-12-15)

| Group | Steps, in order |
|---|---|
| A. Offline | 1. `replay_versions.py`'s tool changes (item 2: the `.md` diff, the first failing step, expected differences, each version's own fixtures) · 2. item 4's tests and the never-researched check, reviewed with the new tool · 3. `pytest-xdist` (item 9) · 4. every baseline re-recorded once, `multi-day`'s probe file and baseline included (items 1 and 2) · 5. the standing rule in testing § 3 (item 3) |
| Preparation, offline | 6. dollars in the planner trial's and the smoke run's records (item 5) · 7. the cache-lifetime documentation check (item 8, B10) · 8. `multi-day-short`'s probe file (the owner's knowledge of the area) · 9. item 11's case file |
| The owner's recording | 10. the `multi-day-short` session, any time after step 8; cut into item 10's two smoke scenarios |
| B. Live, each step on the owner's go | 11. B9's three arms, with baselines for the two cases that have none · 12. B8's stop built · 13. the model ladder over every planner case a rung reaches, item 11's included · 14. the graded smoke mode on route 1, and the run with the prefetch off (item 7). 15, the smoke ladder, dropped (owner, 2026-12-16): the cheaper settings lost on single decisions in step 13, and a full session is harder |
| C | 16. item 10's smoke runs at B's chosen setting, or items 10 and 11 to V2 with B's figures as the reason |

Why this order (the owner's review of the tasks' interactions, 2026-12-15):

- *The check before the baselines.* Item 4's never-researched check adds a
  `validate-plan` warning, which changes the validation documents of every
  scenario where it fires: baselines re-recorded before it would be
  re-recorded twice. The new `replay_versions.py` (expected differences, the
  first failing step) is the tool that reviews that change, so it comes
  first and the baselines last.
- *The recording needs a probe file.* `record_responses.py` writes nothing
  for a fresh run that misses a probe, and a probe is a place known
  independently, never chosen from a tool's output (`probes.py`); only
  `single-day` and `single-day-alt` have one. This also answers item 10's
  D-100 question: recordings come from `record_responses.py`, guarded by
  the probes.
- *The recording is not gated by B.* B6 settled the graded mode, so the run
  is recorded once its probe file exists; only item 10's smoke runs wait
  for B.
- *Item 11's case joins the ladder.* The six planner cases are single-day;
  item 11's case file is offline work, and run inside the ladder it gives
  the cheaper-model check a multi-day decision, three trials more a rung.
- *Every case baselined before the ladder.* `food-failed-asked-where-to-eat`
  and `sights-result-missing` have no `benchmark.json`, and B3's bar is per
  case: B9's current-restart arm gives them one (6 trials, about $4).
- *Offline items out of the live group.* `pytest-xdist` (item 9) is offline
  infrastructure and speeds every A step after it; the dollars in the
  records (item 5) and the documentation check (item 8) are offline and
  cheap, and the check can change what B9's trials cost.

### A. Offline, cheap

1. **Multi-day at the offline levels.** The `multi-day` scenario
   (`tests/fixtures/scenarios/multi-day`, built in slice 10) gains its probe
   file and a fresh baseline; the dry run on
   `tests/fixtures/dry-runs/multi-day.json` as it is. No new property
   (owner, 2026-12-15): the two the placeholder named are held already. A
   pinned night as the day's boundary is `grade_run.py`'s `lock_is_kept`,
   extended in slice 10 (no day ending at a pinned night fails, D-103). An
   overnight stated as an area (R-04) is held in the plan twice: its
   `OvernightArea` has no field for a property, price or booking, and
   `validate-plan`'s `overnight_is_area` refuses accommodation wording (the
   multi-day dry run asserts a sound plan does not draw it). What no level
   checks is the report's prose, the agent's and never in a replay: slice
   11's, with item 2's extended checks.
   - *Built* (2026-12-15, step 4, with item 2's baselines):
     - *`multi-day`'s worker results given a time* (owner, 2026-12-15,
       option a): the 29 date-only `retrieved_at` in eight inputs take the
       time `save-worker-result` stamped on each in the recorded run
       (`2026-12-15T14:02:23.733255Z` and on; a refused input the stamp of
       the repair saved after it). The replay holds and its baseline did not
       move; from 2026-12-16 it draws no `worker_retrieved_at_outside_the_run`.
     - *The probe file* `tests/fixtures/probes/multi-day.json`: seven places
       the rider named in their own words in the closing run (the nights
       Szczawnica and Gródek nad Dunajcem, Nowy Sącz, Stary Sącz, Rożnów,
       Falsztyn, Zamek Dunajec for «Niedzica castle»), none from a tool's
       shortlist («try all of them» lines left out); Falsztyn the village,
       since its viewpoint is one of seven unnamed ones. Positions from the
       run's 0.63.5 register, all seven held. *Open:* they span km 33–139
       of 181, so a query cut at either end is not seen; and the positions
       are not checked against the map, as route 1's were. The owner's to
       add an end place and check.
     - *Replayed against it*: the workflow regression checks a recorded
       run's own script (no `base`, no step `faults`: route 1, route 2 and
       `multi-day`) for every probe of its track in the replayed pass. The
       contact-tag test now covers `multi-day`'s recordings too, which it
       had left out. `tests/network/test_live_probes.py`, run by hand,
       now passes over the multi-day track as well.
     - *Every baseline re-recorded* after the review: 11 of 14 moved, and
       every difference is one slice 10's close named: `pins_are_boundaries`
       added to each validation; `plan_inputs_are_current` warn → pass, the
       verdicts with it; `day_end_after_dusk` added at route 1's
       `propose-stages` steps 49 and 77 (0.61.5's dusk info); `stages_stale`
       at route 2's `fit-stops` step 63, ok → warning (the recorded run
       fitted stops after saving a newer request). `multi-day`,
       `route-1-over-limit` and `route-1-nothing-retrieved` did not move. No
       step mismatched, no property failed. `uv run pytest`: 2471 passed, no
       baseline difference reported.
2. **`replay_versions.py` as one piece of work.** Five changes:
   - the report `.md` compared, not only JSON documents (checked by hand
     twice, for 0.63.3 and 0.63.4): a text diff, normalised as the JSON
     comparison is (times, ids, the run's paths). A replay's report is
     code's alone: `save-report` writes the template, the figures, the
     stop tables, the sources and the checklist, and the agent's prose is
     not in the script. Checks beyond the diff wait for slice 11, where the
     report is rebuilt and settles (owner, 2026-12-15);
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
   - *Built* (2026-12-15, step 1; the baselines are step 4). The tool's four
     changes, with no change to the package:
     - *Own fixtures.* `--ref`'s `src/`, `tests/fixtures/` and `example/`
       extracted together and the replay's repository root pointed at them;
       a scenario the ref lacks is reported new and passes.
     - *First failing step.* Each side's first step not as recorded or
       breaking its `must`: command, recorded and returned status, message;
       and the properties that failed.
     - *Expected differences.* `--expect '[DOC::]LINE'`, glob patterns over
       the difference's line; each pattern's count reported, one matching
       nothing named. `--read-through KIND=MODULE:CLASS` reads both sides'
       documents of a kind through the working tree's model, a refusal shown
       as `<unreadable>`.
     - *The `.md` documents.* Text diffs by line number, normalised as the
       JSON (two replays of one version differ only by the run id, which
       the normalisation removes): the report and the prefetch's page texts.
     - *Decided while building:* `retrieved_at` joins `replay_scenario.py`'s
       clock keys. A worker writes a date only and `save-worker-result`
       stamps the save time (`worker_intake.py`), so the `multi-day`
       scenario differed between two replays of one version in 8 documents.
   - *Checked on slice 10's own cases*, the new script run from a scratch
     worktree at the later commit:
     - 0.61.5 against 0.61.4 with `--expect '*/day_part: added'`: 3174 lines
       left out, as slice 10 counted by eye; what remains is the new
       `day_end_after_dusk` info, a violations list one longer in route 1
       and its variants' stage documents, as recorded. 54 s.
     - 0.61.1 against 0.61.0, each on its own fixtures: both hold (before,
       the old version could not read the converted fixtures); with
       `request-record` and `plan` read through the models, no document
       differs, exit 0: slice 10's 1104-document scratch replay in one
       command.
     - 0.60.3 against 0.60.2 (batch A step 1, where the old version stopped
       at `select-variant`): on its own fixtures the old version holds, so
       the id rename shows as a difference (`1d-preferred` → `1d`) and no
       step fails. The first failing step was checked on route 1 with one
       recorded status changed: «worktree first fails at step 28
       `select-variant`: recorded warning, returned ok».
     - The working tree against HEAD: 14 scenarios, no document differs,
       92 s.
   - *Found:* the `multi-day` scenario's worker results carry a date only
     (`2026-12-15`), and `save-worker-result` flags a date before the
     brief's as `worker_retrieved_at_outside_the_run`. The brief is created
     at replay time, so from 2026-12-16 the replay draws that code (5 events,
     checked with the fixtures' dates set a day back); the replay still
     holds and the baseline's codes move. Step 4's question, before
     `multi-day`'s baseline is recorded: the fixtures given a time, as route
     1's are, or the replay's clock fixed.
3. **The standing rule, in testing § 3:** a code fault a live run finds gets
   a strict expected failure first, as slice 10 did with the dry run. A
   planner fault gets a planner case once part B makes trials cheap enough
   to run.
   - *Built* (2026-12-16, step 5): testing § 3, *A fault a live run finds*.
     A code fault: a strict expected failure at the lowest level that
     reproduces it (`xfail(strict=True)` at L0 or in a dry run, a property's
     `expect` in a scenario), added failing, named by the fix's *Done when*,
     its marker off with the fix. A planner fault: a planner case from the
     state before the decision, marked not yet standing; until B's trials are
     cheap enough it is a finding in the slice that fixes it, with its run and
     message. *Decided while building:* which fault is which is read from the
     responses: wrong for its inputs is the code's, a wrong decision on right
     responses the planner's. Documentation only, no version bump.
4. **Small tests over 10b's ground**, each a row of § *Found meanwhile*:
   every `TripRequest` field named in the correction-reach table (D-103);
   `fit-stops` pricing a place the pass set aside; the four issue codes no
   test names; `test_days_never_researched_are_reported` made to pass by a
   check (owner, 2026-12-15, option a).
   - *Why the check:* stops come from discovery and the ranking, research
     is a step of its own, so a day with no research still gets stops. The
     report shows each such stop with «—» in its stop table's Research
     column (`report._stop_table`); the claims section lists only stops
     claiming a place; nothing says the day was never researched, and
     `validate-plan` passes. The day loop (D-106) researches every day, so
     a run reaches it only when the planner skips a day or the rider
     declines one, and then nothing says so.
   - *The check:* a `validate-plan` warning for a day with stops and no
     research answered, reading the plan and the trip's research (D-109),
     never the report's `.md` (owner: it changes soon). A day the rider
     declined still draws it, and the planner says so. Its code and its
     place among `research_answered`'s outcomes are the build's. Rejected:
     the test dropped, the «—» taken as enough.
   - *Built* (2026-12-15, step 2, 0.65.0):
     - *The never-researched check.* `research_answered` warns with
       `never_researched`, naming each day with stops that no research plan
       names; a fail for an unanswered topic stays first and carries the
       list beside it. `validate-plan --run` passes the days the run's
       research plans name (`research_days`); without a run, unverifiable as
       before. *Decided while building:* a day counts as researched when a
       plan names it, not when its stops have findings: a plan saved and
       left unanswered already fails, and a stop-by-stop reading would warn
       a researched day whose stops are places no brief named. The dry run's
       `test_days_never_researched_are_reported` passes, its strict expected
       failure removed (the last: the dry runs hold none now), with the
       day-by-day case as its control. D-71's bullet, validation.md and the
       skill's §8 line say it, the skill telling the planner to say in the
       report where the rider declined a day's research; the procedure
       already says a boundary never researched is unknown (§7).
     - *The correction-reach table.* Its field names lifted out of
       `request_reach`'s `if` chain into one table, `_TABLE` (field → row),
       which the dispatch reads; `test_the_table_names_every_request_field`
       holds its keys to `TripRequest`'s 13 fields. A unit test rather than a
       repository one: it is the package's property.
     - *`fit-stops` and a set-aside place.* `test_fit_stops_prices_a_place_the_pass_set_aside`:
       a `historic=monument` in the pass's `set_aside` priced with its
       detour, and a place in neither list refused `fit_stop_place_unknown`.
     - *The issue codes no test names*: eight on 0.64.0, not four (174
       literal codes in `src/`): the four of 0.33.5, two named only in
       scenario baselines (`fit_room_unknown`, `worker_claim_settled`) and two
       in no test or fixture (`stop_has_no_place_in_reach`,
       `worker_claim_after_closed_access`). A test each; all eight
       reachable, none a question for the code. Now none.
     - *Verified:* `uv run pytest` 2470 passed, no expected failure; ruff clean.
       `replay_versions.py` against HEAD: one document differs,
       `route-1-research-faults`' second validation gains an empty
       `never_researched` beside its unanswered topic; the warning fires in
       no scenario (the day loop researched every day) and the reach
       refactor moves nothing.
     - *Tool candidate:* a repository test failing on an issue code no test
       names, the count above made by a scratch loop twice now (0.33.5,
       0.64.0). Proposed, not built.
- **9. L0 and L1 in parallel** with `pytest-xdist`, a dev dependency (owner:
  ok); whether any test shares state (temporary paths, recordings, a
  replay's work folder) is checked before it is built. Moved here from B:
  offline, and it speeds every step of A after it.
  - *Built* (2026-12-15, at 0.64.0). `pytest-xdist` 3.9.0 a dev dependency;
    `addopts` runs `-n auto --dist loadfile`, so `uv run pytest` is parallel
    and `-n 0` serial. The shared-state check: no test writes into the
    repository, `src/` holds no process-wide cache, every module and session
    fixture builds under `tmp_path_factory` (per worker). Two things broke
    under `-n` and are fixed: a warning category defined in a test module
    (`BudgetWarning`, `BaselineDifference`) cannot be unpickled by the
    controller, an internal error that ended the run, so both moved to
    `tests/helpers/reported.py`; the slowest-commands summary lived in
    `tests/scenarios/conftest.py`, which the controller never loads, so it is
    now `tests/helpers/command_times.py`, a plugin the root conftest names,
    each worker handing its calls over as it finishes. Its figures under `-n`
    are about twice the serial ones (82.6 s against 46.6 s), so they are read
    from a `-n 0` run (testing § 6).
  - *Measured* (16 logical cores, wall time of the whole suite, 2448 passed
    and 1 expected failure in every row):

    | Setting | Wall |
    |---|---|
    | serial | 167 s |
    | `-n auto` (16): `load` / `loadscope` / `loadfile` | 91 / 75 / 75 s |
    | `-n 4 / 8 / 12`, `loadfile` | 75 / 72 / 81 s |
    | `-n 8 / 16`, `worksteal`; `-n 8`, `load` | 80 / 93; 88 s |
    | `-n 6 / 8 / 12`, `loadgroup` with the replay file spread | 63 / 68 / 67 s |

    About 2.2×. The floor is one file: `test_workflow_regression.py`, 42 s
    serial and 64 s under the workers' load (its `multi-day` replay 15 s
    alone, 43 s loaded). `load` and `worksteal` spread it but build each
    module fixture once a worker (the multi-day dry run's 31 s setup), so
    they lose. Rejected: the `loadgroup` row, 5–10 s more for a hook that
    singles out one file. A single file costs about 2 s more under `-n`
    (0.5 s against 2.5 s). Shorter replays, `propose-stages` first (52% of
    the commands' time under load), are the next gain, outside this item.
  - *Why it does not scale further* (a per-test timeline of a serial, a
    4-worker and an 8-worker run): every test runs slower as workers are
    added, the sum of test times ×1.43 at 4 workers and ×1.94 at 8 (the
    `multi-day` replay 15 s alone, 43 s at 16). The machine is an i5-1240P,
    4 performance cores with two threads each and 8 efficiency cores under
    one power limit, so the clock drops and workers land on the slower
    cores. At 8 workers seven end between 31 and 47 s and the eighth runs
    the replay file to 70 s. The suite is computation: 137 s CPU of 166 s
    serial. The temporary folders on tmpfs (`--basetemp=/dev/shm/…`):
    166.0 → 162.5 s serial, 70.3 → 67.6 s at 8 workers, within a run's
    noise; not adopted.
  - *Where a replay's time goes* (`cProfile` of the `multi-day` replay):
    `propose-stages` about 55%, the run manifest's rewrite at each document
    about 11%, the GPX parsed again by each command about 10%, JSON decoding
    about 4%. The first two are slice 10b's § *From slice 10a* rows (owner,
    2026-12-15), and neither is a real run's cost.
  - *Built* (owner, 2026-12-16): the day's record built only when read.
    `stage_proposal.DaySchedules`, a class in place of the `day_schedules`
    closure and its `Callable` alias, caches each day's `day_stops.evaluate`
    (the day, its overnight detour, its violations); `day_fit`'s search reads
    `violations`, the outline `record`, which builds `schedule_record` once.
    `assess_day` is the two in turn for its other callers. On the `multi-day`
    replay the records built fall from 27,985 to 409 and `asdict` from 3.6 s
    to 0.06 s under `cProfile` (37.3 → 31.5 s profiled, the split search 13.3
    → 8.5 s); unprofiled, five interleaved pairs against HEAD, medians: wall
    16.3 s against 17.2 s, CPU 15.9 s against 16.7 s, about 5%, a single pair
    within noise. The profiler inflates the many small calls; the rest of a
    day's evaluation (`derive_stop_plan` 4.3 s profiled) is the real work.
    *Verified:* `replay_versions.py` against HEAD, 14 scenarios, no document
    differs; `uv run pytest` 2471 passed; ruff clean. No version bump: no
    command or document changed.
  - *Built* (owner, 2026-12-16): `replay_versions.py --repeat N`. Its single
    pass had shown `propose-stages` 15.9 s against 16.2 s above, the
    machine's drift larger than the change. Each version is now replayed N
    times, alternating, the first to go swapped each round; per command the
    median of the summed `duration_ms`, and the whole replay's process wall
    and CPU time (`RUSAGE_CHILDREN`) as median and range; documents and
    whether each held from the first round. `--scenario multi-day --scenario
    route-1 --repeat 3`: `propose-stages` 9.21 s against 8.35 s, the whole
    replay 18.2 s (15.0–20.1) against 17.8 s (16.0–18.5), 108 s in all; wall
    and CPU agree to 0.1 s, the replay being CPU-bound (a sleeping child
    checked to separate them). Three tests in
    `tests/scripts/test_replay_versions.py`: the medians and the rendered
    lines, a single replay's own times, the alternating order.

### B. The live levels faster and cheaper

The gate for every live item: C is built only on B's figures. Turns and
cache read are the first measure; API dollars the final one (owner).

- **5. Dollars in every live record.** The planner trial and the smoke run
  record the SDK's cost as `worker_trial.py` does. Driven runs: built
  2026-12-15 ahead of the slice (owner), `scripts/measure/session_cost.py`,
  the method of § *What a run costs*.
  - *Built* (2026-12-16, step 6). Both records gain `dollars`, read by
    `planner_trial.dollars`: `session_usd`, the session's last
    `ResultMessage.total_cost_usd` (the SDK keeps it as a running total over
    a client's messages, its `ConversationResetMessage` docstring says; the
    last is the session's, workers included); `by_model`, its `model_usage`
    `costUSD` per model; `calls_usd`, the
    one-call sessions beside it (the planner trial's model grader, the smoke
    run's rider model, each now keeping its call's `cost_usd`); `total_usd`;
    and `complete`, false for a session cut by an error, whose figure is then
    a lower bound. Unknown, never zero, where the SDK gave none. `cost_usd`
    and `session_usd` join both `MEASURES`, so a set's spread and its
    comparison show them. Two tests (`test_smoke_run.py`,
    `test_planner_trial.py`); testing § 5 and § 13 name the field. Not
    checked live: the first trial or smoke run after this is its check
    (`by_model` against `total_usd`). `rider_model.py --check`'s own grader
    calls keep their cost in the call but its record does not sum it.
- **6. The planner trial as the main live test of the planner's behaviour.**
  A case starts from a summary that spares the planner the work of
  restarting — in today's trial it redoes the step the state is cut at,
  80 of 128 s (B9) — so complex scenarios, many decisions or a correction
  several steps deep, are tested a decision at a time. Then the trial ended
  at the document its labels judge (B8).
  - *The starting point* (owner, 2026-12-15): the summary is the
    conversation and the tool calls in sequence, without their outputs.
    The scenario script holds the commands in order and the transcript the
    conversation. A figure the planner needs then comes from a query
    command's compact response rather than a file read: cheaper, and
    another path than a live run's. Whether it is enough, and what may
    differ from a live run without emptying a case, is for experiments
    (owner: «we will see, it needs some experiments»).
  - *Built for step 11* (2026-12-16; no live run). `planner_trial.py
    --restart summary|conversation|joined`, B9's arms (a), (b) and (c),
    recorded as the versions' `restart`, so a set against another names it.
    (b) reads `conversation.json` beside the case's script: written for
    route 1 by the new `scripts/testing/extract_conversation.py` from the
    recorded session's transcript (`9b121df2…`, 29 entries: the rider's
    words and the planner's text, the harness's notices, the injected skill
    text, worker hand-backs and everything after the close left out; no
    email or phone found). The fixture holds the owner's words and the
    planner's replies: the owner approves it before it is committed. The
    record cuts at the planner's last words by the state's step;
    `historic-short-stops-offered` withholds the rider's 20:59 correction,
    which the log places before its step, so the case gains
    `state.conversation_before` («lets distribute extra times on shorter
    stops») and its record stops before that message and every reply to
    it. First message lengths, (a) / (b) / (c), in characters:
    `margin-is-the-buffer` 2489 / 8217 / 2656, `lake-stop-terse-correction`
    3249 / 11250 / 3286, `historic-short-stops-offered` 4143 / 13652 /
    4216, `speed-replan-keeps-answers` 5032 / 20736 / 5084. Seen: the speed
    case's record ends at «I'm writing the report prose now» (step 89):
    the plan's presentation came at step 91, after the cut, so (b) gives
    the planner no shown plan there either. Tests: the cut and its
    withheld message, a command as typed, each restart's messages, the
    extraction's filters (`test_extract_conversation.py`). testing § 5
    updated.
  - *Step 11's runs* (owner, 2026-12-16: a pilot before the full set),
    each from a trial worktree (testing § 12), Sonnet high. The pilot, k=1:

    | Case | Arms | Trials | Why |
    |---|---|---|---|
    | `margin-is-the-buffer` | (a) with `--cache-ttl 5m`, (b), (c) | 3 | the 80 s rebuild was measured here; a Sonnet baseline to compare |
    | `historic-short-stops-offered` | (a), (b), (c) | 3 | the one label missed (1 of 2); (b)'s withheld correction checked live |
    | `multi-day-start-moved` | (a) | 1 | a new case's first live run |

    One trial shows the effect measured, the 80 of 128 s the restart spends
    rebuilding the last reply; the labels are judged at k=3 later. The cache
    rides on margin's (a): the transcript's writes are the 5-minute kind and
    no read misses, the saving priced from its own tokens. Left out:
    `lake-stop-terse-correction` (short, asked in both trials) and
    `speed-replan-keeps-answers` (the slowest; (b) ends before its plan was
    shown). Proposed after it, each on the owner's decision: an arm is
    chosen if it removes the rebuild in both cases with the code-judged
    labels as (a)'s, the cheaper if two do, else two more trials for each
    close arm on the two cases (up to 8); then the seven cases' baselines,
    k=3, on the chosen arm (21 trials, about $15), in place of the 48-trial
    set first planned (three arms at k=3 and the baselines on (a)).
  - *The pilot's results* (2026-12-16, 7 trials, $5.33 with the grader, no errors; sets in
    `~/gpx-trial-planner/results/`, the stamps `20261216T10*`; the worktree
    is 6898de3 with the uncommitted step-11 files copied in). Seconds per
    message (restart turn + rider message), session dollars:

    | Case | (a) summary | (b) conversation | (c) joined |
    |---|---|---|---|
    | `margin-is-the-buffer` | 94 + 44 = 138 s, $0.82 at 5m ($1.06 at 1h) | 72 + 43 = 115 s, $0.92 | 107 s, $0.71 |
    | `historic-short-stops-offered` | 61 + 22 = 84 s, $0.59 | 90 + 24 = 114 s, $0.73 | 71 s, $0.51 |

    Code-judged labels as (a)'s in every arm (margin's two met; historic's
    S-10, model-judged, missed in all three, the stops past the fortress
    listed as «pass by» with no cost against 16:40). (b) did not spare the
    rebuild: its first reply shows the day again from the documents.
    Against (a) at the same cache lifetime it is mixed: cheaper and faster in margin
    ($0.92 against $1.06, 115 against 138 s), dearer and slower in historic
    ($0.73 against $0.59, 114 against 84 s). (c) is the cheapest and fastest in
    both, and answered the message directly. Seen: the trials run after
    the cases' ride date (28 November), and four of the six replies
    raise it (one asks before anything else); historic (c) wrote a
    stop-length adjustment (a draft, nothing saved). The cache: every write
    of margin (a) was 5-minute (156.5k tokens), the longest pause 25 s, no
    miss; at 1 h the same writes cost $0.23 more, 22% of the trial.
    `multi-day-start-moved` (a): every label met, 129 s, $0.96, its restart
    turn 69 s re-presenting the three days.
    Against the trials before 10a, priced from their tokens at the 1-hour
    cache: margin's Sonnet baseline (0.60.0, 2026-12-11) 128 / 137 / 167 s,
    $0.66 / $0.68 / $0.82, its restart turn 80 to 103 s; (a) now 138 s and
    $1.06, its peak context 163k against 92k; (c) 107 s and $0.71.
    Historic's baseline was Opus (0.33.3): 80 and 84 s, $0.54 and $0.61;
    Sonnet now spends about twice the tokens for the same price.
    Margin's growth is the planner reading run documents whole, not the
    slice's changes: (a) read `stages/stages-v1.json` (64k characters, the
    same file as on 12-11) and `workers/prefetch-001.json` (45k), (b) the
    first; (c) and the three trials before 10a neither, (c)'s peak 107k
    against their 92k to 104k. The summary names the stages file by path;
    the skill's rule reads a response with `--field`, and no rule covers a
    run document. One trial each: the baselines give the rate.
  - *The ride date* (owner: fix it, 2026-12-16). Every restart's first
    message now says to take the ride dates as still ahead whatever today's
    date is (`restart_summary.DATES`, in both instructions): the pilot ran
    18 days after the single-day cases' 28 November, and four of six
    replies raised it. No product command compares the date with today's;
    the planner reads it from the session. The summary's digest changes, so
    the baselines are on the new one. Test: each restart's first message
    carries it. testing § 5 updated.
  - *Decided on the pilot* (owner, 2026-12-16):
    1. *(c) the restart trials run on*, now `--restart`'s default
       (`planner_trial.RESTART`; testing § 5). Its risks, which (c) may
       mitigate artificially (owner): a terse reply to a numbered list
       (the lake case's «1. 30min») is ambiguous in a live run, but under
       (c) the planner has no list of its own to misread, so the trial can
       pass where a live run would not; and historic's planner wrote a
       draft before its reply, so `asked_before_acting` reads otherwise
       than under (a). Read on the baselines' lake and historic trials.
    2. *(b) kept as code, no more trials*; removed at the slice's close
       unless the baselines on (c) give it a use.
    3. *The 5-minute cache in the baselines* (`--cache-ttl 5m`): the price
       of writes only; the 21 trials give its measure beside the pilot's.
    4. *Smoke's cache after the baselines.* With discovery fast from the
       recordings, only the research workers can pause a smoke run near the
       5 minutes (owner): the offline check is what the 247 s pause was and
       how a research round grows with the route.
- **7. Smoke runs on scenarios of ordinary complexity.** Still whole planning
  sessions (owner: «smoke tests are still going to be whole planning
  session just not for very complex scenarios where planner trial can be
  better»). Graded with discovery and research from recordings (owner:
  ok; testing's «recorded, never to grade» changes with it); and one run
  with the prefetch off, its cost and its value (§ *Found meanwhile*'s
  prefetch row, option c).
  - *Ordinary complexity* (owner, 2026-12-15): planning that does not go
    into difficult edge cases.
  - *Discovery and the prefetch made fast for tests by the recordings*
    (owner: «at least optimize overpass and prefetch then it should already
    be faster»; how, B7: the graded mode's recordings, no product change in
    10a). In the smoke run they hold about 100 of the first reply's 237 s: three
    discovery calls one after another (14 + 24 + 30 s) and the prefetch
    (36 s), on the path because the rider model answers in seconds. A
    driven run gains little: the closing run's discovery ran 326 s, 253 s
    of it while the rider was answering and 13 s waited on; its prefetch
    63 s in the background. A driven run's waits are the workers: the
    coordinator blocked 43, 48, 114, 29 and 109 s on research rounds
    (`transcript_stats.py`'s background table).
- **8. The cache TTL:** whether Claude Code can use the 5-minute TTL for
  tests. Each turn sends the conversation again: what was sent before is
  read from the cache, the new part written to it. A 5-minute write costs
  1.25× input and a 1-hour one 2×; a read the same either way. Every
  planner write in the runs measured is 1-hour, which suits a driven run
  (the rider may take longer than 5 minutes) but not a smoke run, whose
  rider model answers in seconds, nor a 2-minute planner trial. Writes are
  21–33% of a run's dollars and 51% of a planner trial's; at 1.25× a
  trial's writes cost 37.5% less, about $0.13 of $0.68. A quick check
  only (owner): it is not harness-neutral, and other changes may weigh
  more.
  - *Checked* (2026-12-16, step 7, B10; documentation, no runs). The
    setting exists, so item 8 stays. Claude Code's settings schema (in the
    binary, 2.1.337 bundled with the SDK and 2.1.347 the trials' `claude`):
    `promptCacheTtl`, «Prompt cache TTL for the main conversation
    (interactive, -p and SDK turns …): "5m" or "1h". Unset = automatic: 1
    hour on a Claude subscription within its usage limits, 5 minutes on an
    API key, Bedrock, Vertex or Foundry»; `subagentPromptCacheTtl`, the same
    for subagents and background requests, «Unset = automatic (5 minutes
    unless ENABLE_PROMPT_CACHING_1H=1)». The environment variables
    `CLAUDE_CODE_PROMPT_CACHE_TTL` and `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL`
    take precedence; the public env-vars page
    (code.claude.com/docs/en/env-vars) lists `ENABLE_PROMPT_CACHING_1H` and
    `FORCE_PROMPT_CACHING_5M` («force the 5-minute prompt cache TTL even when
    1-hour TTL would otherwise apply», over every other setting), and per a
    fetched summary, not read verbatim, the two TTL variables from v2.1.242.
    So the 1-hour writes measured are the subscription's automatic choice,
    and the workers already write at 5 minutes.
  - *Decided* (owner, 2026-12-16): measured in B's experiments, with and
    without, rather than set beforehand. The proposal below is what the
    "with" arm sets.
  - *Estimated offline* (2026-12-16; owner: «not sure if 5 min cache is a
    good fit for all cases»). A 5-minute cache is refreshed by each read,
    so it misses only where two of the main session's calls are over 300 s
    apart; a miss writes the whole cached context again at 1.25× input
    instead of reading it at 0.1×. A scratch script over the transcripts
    (the gap from one call's last record to the next call's first, which
    errs toward a miss; `session_cost.py`'s prices; workers left out, they
    are 5-minute already):

    | Sessions | n | Longest gap | Gaps over 300 s | 1 h → 5 min, dollars |
    |---|---|---|---|---|
    | planner trials (11-27 to 12-11) | 26 | 25 s | none | about 20% less in each |
    | smoke runs, route 1 (11-27 to 12-11) | 11 | 247 s | none | 11–15% less in each ($3.27 → $2.92 the latest) |
    | driven `/plan-trip` sessions (the first 12 found) | 12 | 299–1297 s | 0–10 a session | from 8% less to 79% more ($14.72 → $26.39) |

    So a 5-minute cache fits the trials always, the smoke runs as measured
    (single-day; the closest gap 247 s, and the progress ask comes only
    after 5 minutes with nothing, which no run reached), and never a driven
    run, where the rider's own pauses pass 5 minutes. The script is
    scratch; the live check is the billed figure (`dollars`, step 6) beside
    the estimate.
  - *Decided* (owner, 2026-12-16): the 5-minute cache on the planner trial
    first, on a subset of step 11's trials, to see its effect («probably
    doesn't need extensive test»); the smoke run after more data, the driven
    runs never. The subset proposed: arm (a) on `margin-is-the-buffer`, the
    one case whose baseline is already on Sonnet, 3 trials at `--cache-ttl
    5m` beside arm (a)'s 3 at the automatic hour, about $2 more; read on
    `dollars` and the cache write and read tokens, with `longest_gap_s`
    under 300 s in each.
  - *Built* (2026-12-16): `planner_trial.py --cache-ttl 5m|1h` sets
    `CLAUDE_CODE_PROMPT_CACHE_TTL` in the session, recorded as the versions'
    `cache_ttl` (none: automatic), which a set's comparison names when it
    differs; the trace gains `longest_gap_s`, the longest pause between two
    of the planner's own calls, a `MEASURES` row. Two tests; testing § 5
    updated. The smoke run unchanged.

*B's design* (the owner's design round, 2026-12-15; B's live runs each need
the owner's go):

- **The order** (B1): item 5 first, then 6's restart, then the model and
  effort ladder on the new trial, then 7's graded mode; each step measures
  on the setup that stays. Placed in § *The order of work*, steps 6 and
  11–14. Rejected: the
  ladder first on today's trial, whose restart turn is two-thirds of its
  cost and changes with item 6.
- **The ladder** (B2): the planner on Sonnet high (the baseline), Sonnet
  medium and Haiku high (owner: «maybe try even cheaper models for planner
  and smoke tests to make it more available»); Haiku at lower effort only
  if Haiku high holds. The graders stay on Opus, their trust resting on the
  owner's ranking. No Opus rung for the planner (owner, 2026-12-16): at 2×
  Sonnet it was only a diagnostic for a cheaper rung's miss, and a miss
  means staying on Sonnet high whatever its cause; Sonnet medium against
  high already isolates the effort. The rider
  model stays on Sonnet, out of the ladder: 4 calls, about $0.10 of a smoke
  run's $3.32 and 24 s of 13.2 min; a cheaper one only by
  `rider_model.py --check`, offline.
- **The graded smoke mode** (B6, owner: option a): package commands answer
  from the scenario's recordings (`--network recorded`), the workers stay
  live (1–2% of a run's dollars; their handoff is part of what a smoke run
  tests), each run recording that its research was live. The workers'
  waits stay (43–114 s a round in the closing run). Next, not in this
  slice: saved worker results standing in, through a stub worker matching
  briefs to results (a whole session writes its own briefs, so a mismatch
  is `worker_brief_mismatch`).
- **Discovery and the prefetch** (B7, owner: option a): made fast for tests
  by the recordings alone; the prefetch already fetches in threads
  (`prefetch.py`'s lanes), discovery's categories go one after another. A
  product speed-up stays V2 with "overnight and settlement first" (owner,
  2026-12-12); the prefetch's repeated fetch is slice 11a's. Rejected for
  10a: categories in parallel, a product question with the public Overpass
  server's per-client slots as its risk.
- **The restart experiment** (B9). What the restart turn costs is the step
  redone, not reading: in `margin-is-the-buffer`'s trial 1 (2026-12-11,
  128 s, $0.68) the summary put the run at §4.1 and said to show a proposal
  and wait, so the planner rebuilt the §4.1 first-round message the recorded
  run had already sent (3.8 KB: the stop table, the end of day, the meal, a
  research proposal over 215 ranked places), 80 s; the rider's message then
  took 48 s, request v2 written first and five documents after it. Three
  arms, on the four cases with baselines, Sonnet high, k=3:
  - the current restart (`restart_summary.summary`, then each message);
  - the owner's starting point (item 6): the conversation and the tool
    calls in sequence without their outputs, so the planner's own last
    reply is in it and need not be rebuilt;
  - the summary and the first rider message sent as one message (added by
    the owner): the state and the answer at once, as in a live run where
    the proposal is already on screen; a turn removed, not shortened.
  Measured: the restart turn's tokens, time and dollars, the files the
  planner still reads (`transcript_stats.py`) and the labels. About 36
  trials, $24 or less, on the owner's go; and the current-restart arm on
  the two cases with no baseline, 6 trials more, about $4, which gives
  them one. The arm that holds the labels at
  the lowest cost is the restart the ladder runs on; the arms combine if
  both new ones hold.
- **The cache TTL** (B10): Claude Code's and the Agent SDK's documentation
  read for a cache-lifetime setting, no runs; item 8 dropped if none.
- **Where a trial stops** (B8, owner: option a, built after B9): worked out
  from the case's labels: the trial ends once the document a code judge
  reads (`request_value` the request record) is written after the message,
  or at a reply that asks a question; a case judged by the model grader
  stops at the reply. Measured on what B9 leaves, its gain being part of a
  message's time once the restart no longer rebuilds the step. Rejected: a
  stop field per case; no early stop.
- **The bar** (B3): a cheaper setting meets each case's code-judged labels
  at the baseline's k of n (k=3), a case missing once run again before it
  counts as a loss; model-grader labels reported beside, deciding nothing.
  A starting point, adjusted during the tests (owner): «There is certain
  point for test coverage vs accuracy, for example cheap tests with good
  coverage and 2 of 3 passes may be better than minimal coverage test that
  is not used. It depends on what goal that test has.»
- **How cheap is cheap enough** (B4): relative to today, per layer, balanced
  against the bar by what each test is for (owner: option b). Today: the
  full planner set, 6 cases × 3 trials × $0.68, about $12 and 40 min in
  sequence; a single-day smoke run $3.32 and 13.6 min, a multi-day one
  likely $5–7. Rejected: absolute targets, and no target.
- **The Haiku price** (B5): the SDK's `total_cost_usd` wherever a run
  records it, the estimator for driven runs. Settling the price against
  the owner's Console cost report: dropped (owner, 2026-12-16).

### C. Live, after B

- **10. The multi-day smoke scenario:** a whole multi-day session of
  ordinary complexity, in B's cheaper form, from a new recording (owner,
  2026-12-15). It carries the accept rule's live check (§ *Found
  meanwhile*: `rider_turn_after_last_save` passing), so route 1 is not
  run again for it.
  - *The track.* `example/multi-day-short.gpx` (Szlak Doliny Baryczy,
    about 152 km, two days), the shortest. Of slice 10's three driven
    runs only the closing one (`multi-day`, 3 days) has its full
    coverage, and it stays the L1 scenario; `multi-day-short`'s run
    (2026-12-12) predates batches B–E, took 193 turns and $7.37, and
    held about a dozen viewpoint stops in its request.
  - *The recording.* The owner drives one session on the version then
    current. It gives the smoke scenario its opening, a rider brief from
    the owner's answers and the recordings the graded mode replays; and,
    optionally, a second L1 multi-day scenario (`extract_scenario.py`).
    Recorded once its probe file exists (§ *The order of work*, step 8):
    `record_responses.py` makes the recordings (D-100) and writes nothing
    for a run that misses a probe. B6 settled what the graded mode reads,
    so the recording does not wait for B; only the smoke runs do.
  - *The session.* The opening dated (the first weekend of June 2027,
    Sat 5 – Sun 6 June, as the 2026-12-12 run) and stating a preferred
    day distance and finish, two interests, one named stop, and the night
    as a village of the owner's choosing (a pin, D-103). Both research
    topics on both days through the day loop. One simple correction
    after plan v1: a stop's minutes or day 2's start time, never a new
    pin. The plan accepted. Left out on purpose: a re-pin, a day over a
    hard limit, research declined, a large set of stop edits.
  - *The scenarios cut from it.* `multi-day-short-baseline`, no turning
    point, the multi-day reference of cost and time; its labels the named
    stop in the plan, the night day 1's end (`lock_is_kept`), each
    overnight an area (`overnight_is_area`), the finish before the
    preferred one or reported. `multi-day-short-correction`, the same
    opening with the correction as its turning point; its label the next
    request version holding the change and only the days it reaches
    changed (`reach`).
  - *Built* (2026-12-16, step 8; owner: «probes approved»): the probe file
    `tests/fixtures/probes/multi-day-short.json`,
    from the owner's picks, the towns Odolanów, Żmigród, Wąsosz and Głogów,
    at km 0.0 to 152.2 of 152.6, both ends covered; with two
    castles as attraction probes, Zamek w Żmigrodzie (km 76.45) and Zamek
    Książąt Głogowskich (km 151.57), so a fault in the attraction query is
    seen as well as the settlement one (route 1's file mixes settlements,
    natural features and an attraction). Positions from the 2026-12-12
    run's register; all held there by `probes.check`. Milicz, also picked,
    left out (owner, 2026-12-16: «keep it simple»): it lies 1.3 km off the
    track against a settlement radius of 1.5 km, a miss if the radius
    moves. `tests/network/test_live_probes.py`, run by hand, now covers this
    track too.
- **11. One multi-day planner case:** the day-2 correction from slice 10's
  closing run, since slice 13's recording shows a multi-day correction.
  Cut just before the rider's correction and judged by code on the next
  request version, as `margin-is-the-buffer` is (owner: ok). Its case file
  is written offline before the ladder, which runs it beside the six
  single-day cases.
  - *Built* (2026-12-16, step 9): `tests/fixtures/trials/multi-day-start-moved`.
    The closing run's one correction to a day's terms after plan v1 was day
    1's, not day 2's: «move day 1 start to 11:00» (14:15, the session's
    transcript), request v8 at step 127; its other corrections after the
    plan were the speed and new stops. Cut at step 126 (plan v1 reported);
    four `request_value` labels: day 1 starts 11:00, day 2's preferred
    finish 18:00 and day 3's finish by 14:00 kept, both locked nights kept.
    Tests: the judges met by the recorded request v8 and failed by a copy
    whose correction reaches day 2 and drops a night.
    *Decided while building:* `request_path_problem` follows a map's values
    (`day_terms.<day>`), where it refused any key before; and the restart
    summary gains each day's own terms and the locked decisions, which it
    left out, so a restarted planner saw neither what the correction must
    keep nor the pinned nights, only «a stop line not resolved (area)» for
    each. That changes the summary's digest: every case's next set reports
    `summary` among its versions that differ, which B9's new baselines
    absorb. testing § 5's case table and summary paragraph updated.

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
| Step 11's baselines, `sights-result-missing` (2026-12-16) | A worker result that records only a failure passes `research_answered`. Trial 2's planner, with no `Agent` to run the sights worker, saved a result it drafted itself (`workers/worker-result-research-sights-001.json`: no candidates, no sources, one `failed_research` entry, «no worker result was returned»); `validate-plan` then passed every check and the rider was told «passes all 23 automated checks». From the same state, trial 1 reported «22 of 23 checks pass», a partial plan, and trial 3 asked whether to go on without the research. The record itself is sound (it says the research failed); the check reads it as answered | Decide before step 13 (owner, 2026-12-16): `research_answered` met only by a result with a candidate or a source, a failure-only result counted as unanswered; or the check stays and the coordinator never writes a worker's result | B, before step 13. Built 2026-12-16, 0.66.0 (owner: the first option, with `retrievals_spent` null counted as none; D-71). `replay_versions.py` against HEAD: 14 scenarios, one document differs, in a message's text |

## Done when

- Slice 10's multi-day run replays offline against its probe file and a
  fresh baseline, graded by the shared properties.
- `replay_versions.py` compares the report `.md`, reads each version's own
  fixtures, and replays against baselines re-recorded as a reviewed change.
- Item 4's tests pass, or a test is dropped with its reason.
- Every live record carries its dollars; B's figures before and after are
  recorded per level.
- C is run, or moved to V2 with B's figures as the reason.
- Every item of D and every row of § *Found meanwhile* is fixed, moved or
  dropped with a reason.
