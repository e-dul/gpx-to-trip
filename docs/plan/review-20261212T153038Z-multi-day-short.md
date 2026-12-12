# Review of run 20261212T153038Z-multi-day-short

Input to triage (docs/documentation.md § A finding lives in one place):
deleted once each finding has its home.

## 1. The run

- **Id:** `20261212T153038Z-multi-day-short`, driven by the owner.
- **Route:** `example/multi-day-short.gpx` (as edited in the working tree):
  152.6 km, 89 m of climbing, point to point, Odolanów to Głogów.
- **Package:** 0.61.0, commit `4b6cbe8`, with uncommitted changes. Procedure 1.10v.
- **Models:** the planner was Sonnet 5.5 at high effort; the four workers
  were Haiku 5.5 at medium (two sights, two services).
- **Outcome:** `complete`. Plan v4 accepted («accepted, good enough»), with
  report v3 and exports 003.
- **What the rider asked:** a multi-day plan at 20 km/h on the first
  weekend of June 2027. Over the run they added a start at 09:00, about
  80 km a day with 100 km at most, two days with night 1 in Żmigród, a
  17:00 soft finish with a 20 min buffer, viewpoint breaks, no churches or
  museums with tours, resupply and snack stops, and town time in Żmigród
  and Głogów.

## 2. Observed issues

**New**

1. **The opening waited on discovery.** The planner sent its first message
   at 15:34:43, 249 s after the rider's. From 15:31:04 to 15:34:13 it sat in
   one `until` loop waiting for discovery. The questions it then asked
   (start time, day count, a deadline) did not depend on discovery. The
   skill says «Read both responses before step 3.1», and
   procedure/request.md:49 puts «what discovery leaves out» in the same
   opening. Together they hold the whole read-back until discovery returns.
   Owner: «while waiting for discovery results nothing else really happen».
   `[triage: 10]` (batch B writes the opening's time-frame question, D-105).
2. **An opening question asked several things at once.** Question 2 asked
   for the day count, the daily distance and a deadline («How many days, or
   how far per day? … Is there a latest finish or deadline, such as a train
   home on Sunday?»). The rider's answer, «No deadlines per day yet», left
   the day's length open, which led to issue 3. Owner: «2 questions (which
   asked about 3-4 different things at same time)». `[triage: 10]` (batch
   B, with issue 1).
3. **The planner claimed "no room" when there was no deadline.** The
   planner wrote «Neither day has room to fill, so I'm not asking about
   spare time». Day 1 ended at 15:12, and sunset was at 21:03. The rider
   asked: «1st day has a lot of time to allocate, why are you claiming
   this???». The planner admitted: «I read an empty "spare time" result as
   "no room"». D-68 says: «Neither set, no deadline and no entry». The
   response has no `spare_time` entry with no deadline, so "unknown" and
   "none" look the same. Owner: it «should ask about more info to specify
   day length etc before claiming». Partly held: D-105's skill row (slice-10
   § The skill, rule by rule) asks for the daily time frame in the opening.
   What is new is the absent entry and the planner's reading of it.
   `[triage: 10]` (batch B).
4. **The rider's yes to a chosen evening meal was dropped.** At [45] the
   planner asked «do you want me to place a day 1 evening meal or the day 2
   Głogów meal at a chosen place?». The rider answered «2 yes» at [49]. The
   next messages, [50] and [52], went to research and the budget. Plan v2's
   day 1 has no meal. The rider asked again at [58]: «add meal stop in
   zmigrod, doesn't have to be specific place». Owner: «meal proposition in
   zmigrod was skipped». Related and held: slice-11a.md § *The meal offered
   as a choice, apart from research*. `[triage: 10]` (batch B, D-107's
   evening).
5. **A proposed place said nothing about what it is.** The fill at [27]
   and the revisions at [29] and [31] list «Knapska | 10 | 0.2». Research
   later found it is «a 129 m peak, the highest point of the Milicz ponds
   reserve», possibly needing a permit. At [29] the planner did say that
   Łysa Górka and Świętne are «mapped only as natural places». For Knapska
   it said nothing. Owner: «Knapska without context in plan proposition
   doesn't say anything about place». On the report side this is held:
   slice-11.md § *Bare names* (RP-6). In the proposal it is new.
   `[triage: 11a]`.
6. **The snack stops proposed did not answer the gaps they were asked
   for.** At [35] the planner asked about the shop gaps: day 1 km 3–37.6
   and day 2 km 119–139. The rider answered «plan around carry enough +
   propose some snack stops». The day 1 proposal was Gospoda 8 ryb at
   km 57.3, outside both gaps. Owner: «not sure what was a reason to add
   this». The rider then asked to «save alternatives in plan details». They
   reached the report only as one checklist line, while *Backups between
   stops* lists 25 stretches beside it. Held: slice-11.md § *Backups a rider
   can choose between* (X-12) and future/v2.md (R-04's alternatives are
   V2). The gap-blind proposal is new. `[triage: 11a]`.
7. **Every export call wrote files identical to the last.** Plans v2, v3
   and v4 share the boundary at km 78.0. `exports/day-1-00{1,2,3}.gpx` are
   byte-identical (md5 `7b994e3a…`), and so are `day-2-00{1,2,3}.gpx`:
   0.64 MB for two distinct files. Owner: «multiple exactly same files in
   export - split looks ok». `[triage: 11a]`.
8. **A day's research plan was refused because the run's newest ranking
   was the other day's** (`research_ranking_other_day`, 16:16:32). The
   planner works both days side by side, but the run holds one newest
   ranking. It had to rank day 1 again and save the plan again. Near
   slice-10.md batch D § *Called once per day, nothing new*, which says
   `rank-candidates --day N` is called once per day. In this run it was
   called 12 times. `[triage: 10]` (batch D).
9. **Open questions cannot be amended.** To mark the open questions
   settled at the close, the planner tried `--amend` with `open_questions`
   (`amend_field_unknown`). It then saved a full record v11, which was
   refused twice (`request_replacement_invalid`, «the line is already in
   input/request-record-v10.json, so it is no edit»), cleared the `replaces`
   entries and saved again. That took three calls and one request version
   that only refreshed `open_questions`. `[triage: 11a]`.
10. **The planner read the package's local-facts file instead of calling
    `query-local-facts`.** At 16:43 it ran `grep -rli "trading"
    src/gpx_to_trip/data` and then `json.load(open('src/gpx_to_trip/data/local-facts/PL.json'))`.
    Neither SKILL.md nor the procedure names `query-local-facts`.
    `[triage: 11a]`.
11. **Each rider answer re-ran the whole chain.** For two days the run
    wrote 13 request versions, 19 stop-candidate versions, 15 stage
    proposals (2.5 MB), 13 selections of the same pinned split and 4 plans.
    It made 17 `resolve-stops`, 17 `fit-stops` and 12 `rank-candidates`
    calls. The session took 192 turns and peaked at 367k tokens (§ 5).
    Owner: «existing infrastructure is almost enough to make things work
    imho, but it feels complicated». `[triage: 11a]` (owner, 2026-12-12).
12. **What looked like a reach for other runs was the blocked wait for
    discovery** (owner's screen, 2026-12-12). At turn 5 the harness refused
    `sleep 60; cat <task output> | head -c 300; ls
    /home/emil/gpx-to-trip/runs/20261212T153038Z-multi-day-short`, with
    «Blocked: sleep 60 … use Monitor with an until-loop». The terminal cut
    the path short to `runs/…`, so it read as a listing of every run. The
    call named only this run. It is the same wait as issue 1: the skill
    gives the planner no way to wait for a background command. Folded into
    issue 1. `[triage: 10]`.

**Held**

13. **Both days in every message, all mixed together.** From [14] to [57]
    each planner message covered both days. The longest ran 2.5–3.7 KB, and
    [45] held the saved state, both days' town plans, the research status
    and three questions. Owner: «planning 2 days in parallel is manageable
    but can be confusing» and «too much information at same time, mixed
    together». Held: D-106, days worked in order, whose skill text is batch
    D's. The confusion is measured on the first runs (slice-10.md
    § *Decided in the walk*, the messages' starting form; batch E § *The
    runs*, *Measured on each*). This run's figures are in § 3.
14. **One finish time for the trip.** The rider gave «day 1 ride should end
    ~17:00 … day 2 ~19:00». The planner said «The tool can only store one
    finish time for the whole trip», and the rider settled on 17:00 for
    both (two messages, [22] to [24]). Held: D-105, slice-10.md batch B
    § *A day's own limits*.
15. **Post-ride time counted against the day's soft finish.** The walk was
    first placed before the day's end and counted as riding ([43]). Day 1
    then ends at 17:56 against the 17:00 preferred finish, shown as a soft
    overrun «by design». Held: D-107, slice-10.md batch B § *The evening at
    an overnight area*.
16. **A trip-wide research cap.** The 40 retrievals went 12 + 12 + 5 + 5 to
    the two days' sights and services, and the Głogów plan, saved first,
    took the last 6. The Żmigród plan the rider had asked for was refused
    (`research_cap_exhausted`), and the planner's lesson says to save the
    rider's plan first. Held: MD-4, 40 a day, slice-10.md batch D.
17. **Sunday trading on a year the store lacks.** 6 June 2027 is a Sunday.
    The planner found this itself after plan v1 («Found by me, not by
    tools»), and the lesson asks for it before day 2 is presented. Held:
    future/v3.md § Places and data (trading rules invisible to the hours
    reading) and future/v2.md (the store's 2027 year, option (a)).
18. **The selection repeats itself.** There were 13 selections of one
    pinned split. selection-v13's reason still reads «proposed again after
    the rider's round-1 answers (request v4)». Held: slice-10.md batch A,
    step 5 *Not built*: the selection citing the request version holding
    the pins.
19. **The report's stop names and end times.** Rows read «Time in Viewpoint
    at km 16.3, 10 min (accepted: «day 1 take ones with 2min or less
    detour…»)» and «Time in Walk around the town centre…». The day line
    says «riding done by 16:09, the day done by 16:09». Held: slice-11.md
    § *A stop's name repeats the rider's line* and § *The day line gives
    three end times*.
20. **The worker read the contract from the project root.** Sights worker
    `ab355…` read `/home/emil/gpx-to-trip/workers/contract/…`, and the
    worker-paths hook refused it twice. Its `failed_research` then used
    `query`/`note` in place of `what` and was refused (`invalid_plan`, 12
    errors). The planner wrote `research-sights-plan-2-repair-1.json` beside
    it (D-96 kept). Held: slice-11a.md § *A brief's paths all absolute, or
    all run-relative* (now a third occurrence).

Graders: 9 pass, 1 skip, no `warn` or `fail`. The lesson notes are issues
16 and 17.

## 3. Coverage of the slice

Slice 10, active. Batch 0 and batch A are built (steps 1–7, 0.60.2 to
0.61.0). This run is batch E's *First, once batch A is built* run on
`multi-day-short.gpx`.

| Task | Read in this run by | Outcome |
| --- | --- | --- |
| 0 · The rider's margin counted twice | no margin before a fixed point was stated | not exercised |
| 0 · 9c task 13's default buffer path | [8] «The 45 min buffer is the project's default, not yours. Tell me if you want a different one.» The rider set 20 | met |
| 0 · The cap counted once it may be spent | research plans 1–6. Plan 5 (never delegated) counted until plan 6 recorded it as not delegated, as built | met |
| 0 · `plan_inputs_are_current` on the plan's own inputs | validate-plan 1–4 over 13 request versions: no such warning | met |
| 0 · A result checked against the plan it answers | both days' sights plans saved before delegation, both results saved, no `worker_brief_mismatch` | met |
| A · The outline (D-104) | [8]: one line per permitted count (2, 3), the starting split, two other areas for night 1. Response 10.9 KB | met |
| A · No one-kilometre day | the 3-day line is 41 / 78 / 43 km | met |
| A · Two variants, one split | `2d` and `2d-area-based`, as decision 6 keeps | met |
| A · MD-1, the split sees the rider's stops | no stops before the split | not exercised |
| A · MD-2, each day's own finish window | one start time for both days | not exercised |
| A · MD-6, the pin | «Day 1 ends in Żmigród», a locked line quoting the rider. Plan boundary km 78.0; `lock_is_kept` pass. One retry on the draft's shape (§ 6) | met |
| A · The area's name | Żmigródek, Żmigród, Radziądz, «near Ryczeń» | met |
| A · The overnight detour, half on each day | Żmigród is 63 m off the route | not exercised |
| A · Splits the planner names (`--splits`) | [10] Żmigród against Radziądz, 6.5 KB | met |
| A · `select-variant` once every night is pinned | 13 selections, free-text reasons, one stale (issue 18); citing the request version not built | partial |
| A · A stated day count is a lock | «2 days looks reasonable» saved as a fixed count | met |
| A · Step 7, the text (the outline's message, the pick as a locked line) | [8], [10], [12] | met |
| E · *Measured on each*: the rider's answers before the first plan | 15 rider messages before plan v2 was shown ([57]), 3 after it | measured |
| E · The time the rider waited | the first reply came 249 s after the rider's message, 205 s of it discovery. The longest later wait was 178 s ([53]→[57]) | measured |
| E · Where one message held two days | every message from [14] to [57]; issue 13 | measured |
| E · Workers side by side | two sights workers at once (216 s and 192 s), two services workers at once (55 s and 91 s) | measured |
| E · The stage proposal's size | outline 10.9 KB with no count (est. 10). With the count and `--splits`, 6.5 KB (est. 4). Pinned 14.9 KB at first, growing to 34.6 KB with the stops (est. 15–20). Documents 64–217 KB, 15 versions, 2.5 MB | measured |
| E · The session's load | § 5: two days peaked at 367k, against the estimate of some 300k for three | measured |

## 4. The owner's feedback

- planner was trying to get access to other runs - rejected → issue 12
- while waiting for discovery results nothing else really happen, why
  nothing from request is discussed? then I get 2 questions (which asked
  about 3-4 different things at same time) that potentially can be
  addressed in meantime → issues 1, 2
- spare time or buffer completely wrong, it should ask about more info to
  specify day length etc before claiming "Neither day has room to fill, so
  I'm not asking about spare time." → issue 3
- planning 2 days in parallel is manageable but can be confusing → issue 13
- existing infrastructure is almost enough to make things work imho, but
  it feels complicated. → issue 11
- too much information at same time, mixed together → issue 13
- meal proposition in zmigrod was skipped → issue 4
- Knapska without context in plan proposition doesn't say anything about
  place → issue 5
- "snack at Gospoda 8 ryb" not sure what was a reason to add this,
  probably optional recommendation outside stops but in report is
  something not supported - or covered by report "Backups between stops"
  and not handled by planner well → issue 6
- multiple exactly same files in export - split looks ok → issue 7

## 5. Transcript stats

The last reviewed figures are from slice-10.md batch E § *The session's
load* (one day, `20261209T160114Z`, measured 2026-12-09).

| Planner | This run (2 days) | Last reviewed (1 day) |
| --- | --- | --- |
| Turns | 192 | — |
| Context at the first call | 44,658 | 42k |
| Context at the peak | 366,612 | 218k (3 days estimated at some 300k) |
| Tool results | 306.7 KB (≈78,520 tokens), 195 calls | about 55k |
| Output tokens | 188,112 | 78k |
| Cache read (summed) | 35,655,184 | — |
| Wall time | 94 min 52 s: model 31 min 10 s, tools and approvals 7 min 37 s, idle 56 min 5 s | — |

| Worker | Turns | First / peak context | Output | Cache read | Wall (model / tools) | Retrievals |
| --- | --- | --- | --- | --- | --- | --- |
| research-sights `ac58e…` (day 2) | 10 | 5,121 / 69,928 | 37,021 | 280,763 | 3 min 36 s (2:45 / 0:49) | 12 web calls |
| research-sights `ab355…` (day 1) | 17 | 5,121 / 58,523 | 26,394 | 426,662 | 3 min 11 s (2:03 / 1:09) | 12 web calls, 12 spent |
| research-services `a4a51…` (day 2) | 10 | 4,617 / 25,931 | 5,179 | 151,408 | 0 min 55 s (0:29 / 0:25) | 6 web calls, 6 spent against a quota of 5 |
| research-services `a34b2…` (day 1) | 9 | 4,617 / 47,341 | 15,874 | 221,775 | 1 min 31 s (1:11 / 0:18) | 5 web calls |

**Largest results (planner):** procedure/research.md 17.7 KB; report-v1.md
15.6 KB; a python read of `stages3.json` 11.5 KB; procedure/stages.md
10.5 KB; procedure/index.md 9.4 KB. Every worker's largest was
research-worker.md at 15.6 KB, then a prefetched page (11.3–11.6 KB) or its
brief.

**Run (`run_stats`):** 240 files, 8.2 MB. Tool responses 1,263 KB; stages
2,533 KB over 15 files; propose-stages 15 calls, 386.9 KB of responses, the
largest 33.8 KB. Discovery took 232 s over two calls, 7 Overpass queries,
none cached.

## 6. Errors during execution

| Call | Error | Retried, and how it ended |
| --- | --- | --- |
| Bash `sleep 60; cat …` (turn 5) | harness: «Blocked: sleep 60 … use Monitor with an until-loop» | yes, as an `until` loop that blocked 3 min. A refusal as designed. The skill gives no way to wait while asking (issue 1) |
| `save-request` v1 | `request_field_stated_and_assumed`: start_date both stated and assumed | yes, saved. As designed |
| `resolve-stops` | `invalid_plan`: `readings.0.day_end.kind` extra input `'other'` | yes, saved. The day-end reading is new in 0.60.6, and the planner guessed a field. `schema` had the shape |
| python over `ranking-v2.json` | `KeyError: 'ranked'` | yes, via `query-ranking`. A script over a run document (§ 7) |
| `query-places --field places.*.name` | `field_unknown` | yes. As designed |
| `save-request --amend` ×2 | `amend_change_unaccounted`: `preferences.interest_categories` without the rider's words | yes, saved. As designed: the quote was missing |
| `save-research-plan` day 1 | `research_ranking_other_day` | yes, after ranking day 1 again. A tool could have prevented it (issue 8) |
| `save-worker-result` sights plan 2 | `invalid_plan`, 12 errors: `failed_research` used `query`/`note` | yes, through `…-repair-1.json`. It came from the contract path (issue 20) |
| worker `ab355…` Read of `workers/contract/…` ×2 | worker-paths hook refusal | no, the worker went on without the contract. Held (issue 20) |
| `save-research-plan` Żmigród | `research_cap_exhausted` | no. The rider was told, and plan 6 recorded Głogów as not delegated. Held (issue 16) |
| `save-request --amend` open_questions | `amend_field_unknown` | yes, as a full record (issue 9) |
| `save-request` v11 | `request_replacement_invalid` ×2 | yes, after clearing `replaces`. A tool could have prevented it (issue 9) |
| python over `plan-v1.json` | exit 1 after printing the keys | yes. A script over a run document (§ 7) |

`run_stats` statuses: `save-request` error 5, `resolve-stops` error 1,
`save-research-plan` error 2, `save-worker-result` error 1. All of them are
in the table above.

## 7. Missing tools

- **A query over the stage proposal.** About 30 python calls read a
  response kept in `$TMPDIR` (`stages*.json`, `qr.json`, `discovery.json`)
  or a run document (`ranking-v2.json`, `plan-v1.json`). One over
  `stages3.json` took 72 s. Most read a proposal's days, stops and room,
  which no `query-*` command returns. A `query-stages`, or `--field` on
  `propose-stages`, would replace them. slice-11.md § *The report's inputs
  have no query command* proposed `query-plan` and was closed for the
  report only. `[triage: 11a]` (§ *The commands reviewed: one
  responsibility each, responses tuned*).
- **Waiting on discovery:** a polling loop over the task's output file and
  `places/` (2 calls, 3 min 30 s), in place of a notification. Not a
  missing tool: the skill would ask its questions while discovery runs and
  read the result when the harness reports it done. Part of issue 1.
  `[triage: 10]`.
- **Local facts:** read from `src/gpx_to_trip/data/local-facts/PL.json` by
  grep and python (2 calls). `query-local-facts` exists, so the gap is the
  skill's text (issue 10). `[triage: 11a]`.
- **A weekday worked out by hand:** `datetime.date(2027,6,5).strftime('%A')`
  (1 call, under a second), to read «first weekend of June». It was right
  and cost nothing, so no tool. `[triage: none]`.
- **Done by hand in this review:**
  - Finding identical exports by md5 (one call). It goes away with
    issue 7. `[triage: none]`.
  - Rendering `dialogue.jsonl` to read it, and counting messages, questions
    and the days per message for § 3's *Measured on each*. slice-10.md
    batch E proposes `dialogue_stats.py` once this repeats. This is the
    first time, so it is recorded there as one occurrence, not built yet.
    `[triage: 10]` (batch E).
  - Matching the refused call the owner saw on screen to the transcript
    (issue 12). `transcript_stats` listed it among the failed calls, but it
    cuts the call to its first 150 characters, and that cut off the run
    path. A failed call shown whole, or a `--call <turn>` option, would
    have answered it directly. `[triage: 10b]` (where slice 10's
    `replay_versions.py` additions went).
