# Slice 9 — a benchmark, so plan quality stops being one person's opinion

**Status: not started, and not designed yet.** Named here so the commitment
survives the session that made it. PLAN.md § Planning the next slice names the
registers to read and the shape this file takes once the design is made.

**Why it keeps moving back.** It was slice 5 until three objections landed.
A benchmark written now would formalise one person's expectations in its first
iteration, before there is evidence of what a good plan contains — and worse,
it would encode **A-14 and A-15 as expected behaviour** while slice 4's own
run proved them wrong. Nor can it honestly measure a workflow whose
final step is a person copying figures into a `DayPlan` by hand: that measures
the person. And a benchmark built on the one route every figure in this
project was fitted to would encode that fit as the standard — which is slice
8's question, and the reason this one comes after it.

Slice 5 replaces the matching rule and removes the hand-assembly; slice 6
closes 3.4 and stops a researched fact going missing; slice 7 puts the rider
in the run; slice 8 finds out which rules are route-specific. Then there is
something stable to encode.

Its core is establishing a benchmark: a way to say whether a plan is good that
does not depend on the reader happening to know the route.

**It also guards single-day planning** (owner, 2026-11-16): regression
coverage over recorded single-day runs, so a change that breaks a single-day
plan fails a test rather than a later run. That is why slices 10 and 11 come
after it — multi-day and the report change what single-day planning rests on,
and build faster against a suite that says when they broke it.

**And it settles how a change is tested** (owner, 2026-11-18): testing methods
that keep development stable and limit the owner's role. The approach, the
suites and the assumptions they rest on are docs/development/testing.md; this slice builds
the first of them. Why a passing check is not enough, and the constraints on
the benchmark's design, are that file's § 1 and § 9.

## What it has to produce, at minimum

A route whose answers are known independently of the tools, a statement of
what a good plan for it contains, and a way to run the workflow against it and
see the difference.

Whether that is one reference route with a hand-written expected plan, several
routes scored on specific properties, or a set of regression fixtures over
recorded retrievals is exactly the design question the slice opens.

## Proposed scope (waits for the design stage)

A proposal, not the design (2026-11-19). Each item names the docs/development/testing.md
section it builds and a provisional *Done when*; the design stage confirms,
cuts or reorders them.

1. **Offline discovery: a cache miss is an error** (testing § 5). Today
   `fetch_cached` queries live on a miss, and the 8b replay had to patch
   `overpass.fetch`. Done when: a CLI test with an empty cache and the
   offline switch fails with a named issue code and sends nothing. A command
   changes, so a version bump.
2. **Fixture runs.** Two recorded single-day runs, one per route, trimmed to
   the documents the command chain reads plus the raw responses, kept under
   `tests/fixtures/runs/`. Route 1: `20261118T172107Z-single-day`. Route 2: a
   run on the current layout, chosen at design. Needs engineering.md's
   *Re-derive `places.json` from a run's recorded raw responses* so discovery
   replays without the cache.
3. **Workflow regression suite** (testing § 2, § 4, § 6). The replay as pytest:
   the chain re-run over each fixture run, asserting properties, not
   snapshots. The first assertions are slice 8b's tasks 10–16 before/after
   figures and the pass-8b-1 findings routed to 8c, 8d and 9b. Done when:
   reverting any one of 8b's fixes fails a test.
4. **Planner evaluation** (testing § 2, § 5). A documented command that runs
   the plan-trip skill on a fixture run's request, with discovery offline and
   saved worker results in place of research, recording the first attempt.
   Five scenarios: a normal plan, a known conflict, missing information, a
   revision that must keep a locked decision, and incomplete evidence. Done
   when: one scenario runs from that command and writes a result a test reads.
5. **Worker evaluation**: § *A benchmark for the research workers* below,
   live on a fixed brief. The fake (testing § 7) only if live variance hides
   what is measured.
6. **The labelled set**: § *A labelled set for the weight per purpose* below.
7. **`example/single-day-tests/` retired or converted.** Its scenarios name
   `evaluate-day`, removed in 0.2.0, and carry a hand-written date reset; no
   test reads them (testing § 5).

8. **One regression step over the scripts** (owner, 2026-11-20; a
   proposal). The development scripts each measure one thing and are run by
   hand: `scripts/run_stats.py` (a run's layers and calls),
   `scripts/transcript_stats.py` (what a session read and spent),
   `scripts/state_summary.py`, `scripts/tools_manual.py`,
   `scripts/bench_endpoints.py`, and the offline replay of a recorded run.
   Organised into one documented step, run at a slice's close or after a
   change to the procedure, the skill or a tool contract: replay the fixture
   runs (item 3), run the statistics over the replay and the last planning
   session, and compare each figure with the previous step's record, so that
   a growth in a response, a document or a worker's load shows as a diff
   rather than a remeasurement by hand. Done when: one command runs the step
   and writes a record the next run compares against. Where the record lives
   (a tracked file, or the slice file) is the design's.

**Open for the design**, each with a recommendation:

- *A fixture after a layout change.* D-48 migrates no run. Recommended: a
  fixture run is rebuilt by replaying its inputs through the current commands,
  so D-48 stands and no migration script exists. Alternative: small migration
  scripts for test fixtures only, which amends D-48.
- *Who starts a planner evaluation.* Each trial spends model tokens.
  Recommended: the owner, at a slice's close or after a change to the
  procedure, the skill, a tool contract or the model, never in the routine
  suite.
- *Where a trial session runs.* Outside this repository's Claude project, so
  the development memory and CLAUDE.md stay out of it. How the skill runs
  without a person in the loop is not checked yet.
- *The benchmark's form*: § *What it has to produce, at minimum* above.

- *A known-answer probe for retrieval* (from L-05, retired 2026-11-21). A
  query that returns a plausible, wrong answer passes every check of the plan
  against itself: the linestring `around` matched nothing for 50 km over two
  runs, every figure consistent. Self-checks cannot catch the class; a probe
  whose answer is known, or a figure a person recognises as wrong, can.
  Recommended: one probe per category in the fixture runs (item 2).

**Out of scope**: an HTTP-recording library, a migration framework, model
graders (testing § 4), and a separately maintained end-to-end suite.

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

This falls under docs/development/testing.md § 9's first assumption: web search and
fetch answers change between runs, and recording them means a stub
that replays a recorded retrieval to the worker; nothing in the repository
does that yet. Without that stub, the behavioural half (order, cap, reads,
off-brief queries, tokens) can still be compared across repeated live runs on
one brief, with what was found reported beside it and not scored. Which of
the two the slice builds is part of its design.

**Its first case, handed over by slice 8a** (2026-11-18): does naming the
example in the brief (0.11.0, D-79 amended) stop the workers reading the
16.6 KB schema, and what does that save against the second run's 57.8k and
23.7k output tokens? Slice 8a closed its token target as not met.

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

Slices 5 to 8 are what it rests on. Slice 5 takes the measured defects out of
slice 4 (docs/plan/history.md) § *What slice 4's run exposed* and replaces A-14 and A-15
with one reach budget; it also makes a day machine-assembled, so a run's
figures come from a tool rather than from whoever walked it. Slice 6 closes
3.4's second worker. Slice 7 is the first run a rider drives rather than
reviews, which is the only run that can show whether the workflow answers a
person. Slice 8 ran a second route and handed this slice the list of which
constants turned out to be route-specific, § *What slice 8's second route
judged* above — without which a benchmark cannot tell a rule from a
coincidence.

One thing it rests on that is not a slice. A benchmark is the first thing in
the project that depends on the code's shape not moving, and slice 8 is the
last slice that changed what the constants mean — so the module boundaries
should be settled in between, not after. Both of the questions this rested on
are settled: where a stop lives is D-40, and `places` was split into four
modules by slice 7e (docs/plan/history.md) task 8a, ahead of `propose-stages`. What is left
of the precondition is not to move a boundary between 8 and 9 without reason.

Three items in docs/plan/engineering.md are this slice's own groundwork rather
than slice 5's: *Re-derive `places.json` from a run's recorded raw responses,
offline* — the honest half of the caching question, and the mechanism a fixture
needs — plus the regression-set and single-agent-baseline items under
§ Evaluation and agent design.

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
