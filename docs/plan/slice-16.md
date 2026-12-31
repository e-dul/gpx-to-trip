# Slice 16 — a cheaper planner, same control

**Status: designed 2026-12-30, its decisions settled by the owner**
(§ *Settled by the owner*). All tasks are built and run, core 1.6.1, web UI 0.1.9.

**To pick up:** the owner's approval of the closed state: the targets missed and the
artwork wish lost, both in task 11. `~/gpx-trial-16-before` and `~/gpx-trial-16-after` hold both smoke sets.

## What it is for

After most of the rider's answers the planner runs the same four to six commands,
one per turn, before it can reply. This slice puts them in one call and removes the
turns spent trimming responses and looking up schemas. The planner still decides
everything it decides today; code taking over the steps is slice 19.

## What it holds

- The chain after an answer in one call, over typed entries of its commands
- The planner's own buffer in the request, as every limit is, and the rider's words never
  replaced by an assumption
- Responses that need no cutting down, and fewer schema lookups
- A stop left at zero for want of a length reported, and asked about with one suggested
- One query over several days
- No notes on a stop, which nothing reads
- The page following the day the chat is about
- Two small faults of the report
- A replaced research brief no longer played back as a worker still out
- A stopped session's cost total known, and a summarised context reported
- What a full context costs on three days, measured

## Done when

- Three smoke runs before and three after show clearly fewer planner turns
  (§ *How the change is measured*)
- The owner then plans a 3-day trip on the page to an accepted plan, every wish in the
  plan or named as not served; its turns, cost and median wait stand beside the
  targets, a miss with its reason
- In a replay, the one call leaves the same documents as the separate commands
- The three expected-failure tests this slice takes pass, their markers removed

## What is already known

**The targets**, and the runs they are compared with. The planner's model was
Sonnet 5.5 in the *Today* runs and Sonnet 5.6 in the two of 2026-12-30:
`20261230T144124Z-multi-day`, called *the page run* below, and
`20261230T154923Z-single-day`.

| | Today | Page, 3 days | Terminal, 1 day | Target |
|---|---:|---:|---:|---:|
| Planner turns a rider message | 11.6 | 12.7 | 10.3 | at most 9 |
| Cost a rider message | $0.39 | $0.51 | $0.39 | at most $0.30 |
| Median wait for an answer | 50 s | 82 s | 53 s | at most 40 s |

**From earlier slices**, moved here from docs/plan/future/v2.md:

- **A line with no minutes** (slice 7e's closing run). A `meal` line takes the
  meal's length, any other counts 0 (D-90), so a fortress visit was asked about after
  the first proposal and the stages were proposed twice.
- **A stop's `notes` restate its `placement`** (slice 7e's runs): the same sentences
  on every stop, in `stops/marks.py`, `stops/match.py`, `stops/placement.py` and
  `hours.py`, their figures already fields.
- **Four small faults, mended by task 1**: a day's riding a minute apart in the report,
  «1 places to stay mapped», a stopped session's unknown cost total, and a summarised
  context `transcript_stats.py` did not report. In the page run the context went from
  367,525 to 12,047 tokens at minute 33, inside a 338 s answer, and 9 of the run's 12
  failed calls followed.
- **A replaced brief plays back as a worker never finished**
  (`20261230T154923Z-single-day`): the planner corrected its sights plan 5 s after the
  first and only the second brief went to a worker, but `workers`
  (`view/conversation.py`) counts every brief. A newer brief of the same worker and day
  proves nothing: day 2 of `20261230T144124Z-multi-day` had two, both worked. A live
  trip is not touched. Kin: in the run of 2026-12-12 a worker stays out, its result
  filed under another research plan.
- **One query over several days or breaks** (slice 12b's closing run): `query-stages`
  and `query-break` take one; `query-ranking` already repeats `--day`.

## What was checked for the design

On six recorded runs in `runs/`, 917 to 922 planner turns depending on how the script
splits a turn: `20261215T133834Z-multi-day`, `20261221T143734Z-multi-day-alt`,
`20261223T082700Z-multi-day-alt`, `20261230T112847Z-multi-day-short` and the two above.

| Finding | Figure |
|---|---|
| Turns whose every call is a chain command or its draft | 269 of 922 (29%), first uses included |
| Rounds from an amended request to a new proposal | 32, taking 160 turns: 5 each |
| Schema lookups | 72 turns hold one, 44 nothing else |
| A note written in a turn of its own | 39 turns, 11 of them in the page run |
| `query-places` and `query-ranking` calls narrowed with `--field` | 97 of 105, 75 of 85 |

- **The chosen variant never changed after the first choice.** All 53 saved selections name
  their run's first variant id, and its days end at the same kilometres in every later
  proposal. Each run wrote one to four different reasons over 3 to 17 selections, so most
  repeat an earlier one.
- **The readings can go in with the correction.** A line's id is computed from its
  field and text alone (`models/stops.py`, `candidate_id`), so a reading can name its
  line by the text. Today the planner waits for `save-request` to return the id.
  `resolve-stops` already carries the reading of an unchanged line.
- **The commands are not what is slow.** Their medians are 4 to 232 ms; the time is the
  model's, a turn per command.
- **The core is already apart from the files.** `propose`, `resolve_stops`,
  `check_selection` and `drafted_record` take values. The handlers read the run, call
  them and write.
- **All eleven schema examples together are 9 KB**, about 2,500 tokens, headers included.
- **A visit with no minutes** stood in the first readings of two of the six runs: a
  castle park and a snack.
- **The page already draws every chosen day**, map and profile, a day no message has
  shown marked «(draft)» (D-117). It opens on the whole trip and stays there until the
  rider picks a day, and it shows no times or stops as a table.

**What this can save**, on the page run's 166 turns and 13 messages:

- Turns: the chain's 9 full rounds took 41 turns and would take 9; notes and schema-only
  turns are 11 and 4 more. That leaves about 120, or 9.2 a message. Reaching 9 also
  needs some of the roughly 18 calls that asked again for other fields.
- **Cost: the target will probably be missed.** The planner's $6.55 is $2.93 reading the
  context, $2.18 writing it and $1.44 output. A quarter to a third fewer turns cuts
  the first by about that share and the other two by less: roughly $0.40 a message
  against $0.51. What is left is the size of the context, 176k tokens on an average
  turn, which this slice measures and does not redesign.
- **Wait: probably missed too**, and the roughest estimate: about 60 s against 82 s. A
  full round took a median of 30 s in that run and one call should take about 10 s, so
  only answers that change the request get faster.

## The design

**1. One call carries a rider's answer to a new proposal.** `apply-change` takes one
draft, a `RequestChange`, with any of these parts: `amendment`, `readings`, `settled`
(a line and its place or position), `selection`, `rank_days`. It runs, in this order,
save the request, resolve the stops, settle, propose, select, rank. **A step runs where the
draft holds its part, or where what it reads is newer than what it wrote.** An empty draft
so finishes a chain that stopped, and a new discovery pass is read. The separate commands
stay, and the planner uses one: the first request is saved apart, since discovery runs
between its save and its readings. The first proposal already comes from the call (owner,
2026-12-31).
A changed track is refused before anything is written: the pass is of the old one.

**2. A reading in the draft names its line by its text**, as the amended request holds
it, and the field it is in, since a locked stop's text is in two. Code gives it the id. A
line that is not in the request is refused, as today. The reading is the type the stop
candidates already store (`StopReading`, `DayEndReading`); only `settled` needs a new one.

**3. The drafts are checked before anything is written.** The amendment is applied, the
stops are resolved and each settled line is settled in memory, by the code the steps run.
If one is refused, the run is as it was and the whole draft is sent again. A check of the
readings alone lets four refusals through, each after the request is saved: a mandatory
line unread, an off-ride stop with no day or past the last, a line at a declined place.

**4. After that, the call stops at the first step that cannot go on.** What was written
stays, since the rider did say it. The response names the steps done, the one that
stopped and why, and the parts still to send. A line left unresolved does not stop it: it
is reported and the days are proposed without the place, as now. The exit code follows
the issues: a stop for a choice is no error, a step that failed after a write is exit 3
with the data, and a response with no data wrote nothing.

**5. The choice of variant is carried only where it is the same choice.** With no
`selection` in the draft, the newest one is written again if the new proposal holds its
variant, with the same day ends, inside the hard limits, and no
`planned_stop_minutes_changed`, which the rider is asked before a selection (D-89).
Otherwise the call stops after the proposal and the planner chooses. The first choice is always the planner's. D-59 is
amended.

**6. Ranking is of the days the draft names.** The planner knows which day is being
discussed. Ranking every day would write a newer ranking under research already done.

**7. A step is a function; a command and the chain both call it.** A new layer `steps/`,
between the core and `cli/`, holds one function per step: it takes the run and a typed
input, reads the documents, calls the core, writes, and returns the `Result`. No
`argparse`, no printing. v2.md's two descriptions differ on who does the reading and
writing. The step does, because each step reads what the one before it wrote. Only the
chain's six commands move: v2.md's five, and `settle-stop`, which stood between
resolving and proposing in every run read.

**8. One call is one event, which lists its steps.** The `tool_call` event of
`apply-change` gains `steps`, each with its command, status, exit code, time and issue
codes. A reader that asks which commands a run made reads them through one helper; one
that measures calls reads the call. The first are `missing_required_commands`
(`runs.py`), without which a run could not close, `restart_summary` and the page's
`recording.py`.

**9. The response is what the reply needs:** the lines that changed and any unresolved,
the reach of the change, each chosen day's `day_view`, its row, its own issues and the
variant's `readings` (what §4.1 tells and asks), each ranked day's candidates by name, and
every issue. Where the call stops at the choice, every variant's rows instead of the chosen
one's. The rest is under `omitted` (D-02e).

**10. A query's short view is whole enough to read as it is.** Narrowing a first call
costs no turn; coming back for another field does. So a default holds what the recorded
`--field` calls asked for and what the skill shows the rider, and the skill (task 8) says
to read it as it is.
- `query-places`: reference, name, category, kilometre, offset, detour, the tags that say
  what kind of place it is (`shop=convenience`) and `opening_hours` as OpenStreetMap
  writes it.
- `query-ranking`: rank, reference, name, kilometre, offset, trigger, first line, and a
  sight's alternative, its cluster's other sights and the count of unnamed ones.
  `standing` and `represented_by` only when asked by name or reference: a page of the
  order holds ranked places alone.
- `query-stages`: all but each day's settlement list.
- `apply-change` names what it left out once per key of each part.

**11. `schema --model` repeats**, one shape for one model or several, and the skill asks
for the examples in one call at the start. A draft refused for its shape is told each
field and what is wrong with it, in one sentence.

**12. A note goes in the same turn as the next call**, as a second call beside it, and a
draft's Write in the same turn as its command, before it. Skill text only. «One command per call» stands.

**13. A stop left at zero is reported by the proposal.** `propose-stages` warns
`stop_without_minutes`, naming each of the rider's stops nothing gave a length, and the
planner asks in the first message that shows the stop's day, with a length suggested. A
stated 0 is not reported. The model giving such a stop a length itself is slice 22's
(v2.md § *A rider's stop with no length*). *Rejected:* the warning at `resolve-stops`,
which cannot know that a break will give the line its length and asked in 498 of 1,170
swept cases where one did; the question in the message about the nights, which a one-day
trip and a stop added later do not have.

**14. Code writes no `notes` on a stop or an alternative.** Nothing reads them: not the
report, the page or a command's response. The field stays, empty, so older 1.x runs still
read (D-48). *Rejected:* keeping a sentence for each fact no field holds, which nobody
would read either, and which another of the run's documents holds or gives.

**15. The page opens the day the last message showing any day shows**, the whole trip
where that shows several, and that day's table under its profile. The rider's own pick
holds until the conversation moves to another day. The day is drawn as last adjusted.
D-117 is amended (owner, 2026-12-31).

**16. A worker is out from the call that starts it, not from its brief.** The recording
gains the transcript's `Agent` calls, each matched to the brief its prompt names. A run
with no transcript shows no worker out; its result is a step all the same.

### Where the code is

As of task 3, for task 4. A step takes a `Run` and typed values, and records its call's
options itself, under the names the command always had:

| Command | Step | Core it calls |
|---|---|---|
| `save-request` | `steps/request.py`, `save_request`; its checks alone, `checked_request` | `request.draft`, `request.review` |
| `resolve-stops`, `settle-stop` | `steps/stops.py`, `resolve_readings`, `settle_line`; the readings' checks alone, `checked_readings` | `resolve` |
| `propose-stages`, `select-variant` | `steps/stages.py`, `propose_stages`, `select_variant` | `variants`, `stage.selected` |
| `rank-candidates` | `steps/ranking.py`, `rank_days` | `ranking` |
| `apply-change` (task 4) | `steps/change.py`, `apply_change` | `stage.selected`, `choice_to_make` |

- **What the steps read a run through** is `steps/reading.py`; no other step module is
  imported by a step (`tests/repo/test_architecture.py`), so the chain's own module is that
  rule's one exception, or its function sits in `cli`.
- **A step raises `Refusal` and other errors**; `_dispatch` in `cli/app.py` turns them into
  results. The chain needs that per step, to name the one that stopped, so the mapping moves
  below `cli`.
- **The `tool_call` event is written in `cli/app.py`** (`_record_call`), once a process.
- **The chain's drafts have models already**: `StopReadings`, `StageSelection`, and the
  request amendment in `models/request_record.py`. `schema --model <name> --example` shows
  each.

### Cases walked through the rules

| The rider or the run | What the call does |
|---|---|
| «Add the castle, 10 min» | amendment and reading; all steps; one turn |
| «The Żabka at km 40», its place already listed | `settled` in the same draft |
| The new stop's name matches two places | proposes, reports the line; the next call holds only `settled` |
| A new avoided road, no stop touched | no readings; earlier ones carried |
| «Sleep in the next town instead» | the day ends differ, so it stops after the proposal |
| The stop pushes the day over a hard limit | request saved; stops at the selection with the violation |
| Nights not chosen yet | stops after the proposal, as nothing is selected |
| A misspelt line in a reading | refused, nothing written |
| The change gives a planned stop other minutes, its line unchanged | stops after the proposal; the rider is asked, then a draft with only `selection` |
| Discovery run again after a call stopped for it | an empty draft resolves, proposes and repeats the choice |
| Another track | refused, nothing written |

## How the change is measured

**The smoke runs decide whether the planner got cheaper; the owner's run judges the
plan and the experience.** An improvement the smoke runs do not show would be easy to
miss in one real run (owner, 2026-12-30), so the owner's run waits for them.

- **What runs**: `multi-day-short` (testing § 13), `--web --network recorded --trials 3`,
  before task 3 and after task 8. Same route, wishes and corrections, and the same
  planner model, effort, rider model, Claude Code and SDK; a version that had to move is
  named beside the result.
- **What is compared**: each set's median and range of planner turns, cost without the
  rider model, and median wait. The record holds no wait; `transcript_stats.py` reads it
  from the sessions. The targets a message are not used here: the scenario packs its
  wishes into about 6 messages, so it takes 11 to 16 turns for each.
- **What counts as clearly fewer**, fixed before the first run: the median of turns at
  least 20% lower, and every run after below every run before. The estimate is about a
  quarter. All labels and properties that passed before still pass.
- **Cost and wait are reported, not decided on.** Five earlier runs, on different
  versions, took 80 to 104 turns and $3.30 to $4.71: three runs a side can show a quarter
  fewer turns, and a fifth less cost only roughly.
- **If it is not met**, the turns after `apply-change` are read to see where they went.
  The owner then chooses: mend and run the set again, or close with the figure and the
  reason. The page work and the owner's run wait for that choice.
- **What it costs**: about $4 and 11 minutes a run, $24 for both sets. Each set needs the
  owner's go.
- **Known before the start**: the run of 2026-12-30 on 1.0.1 (95 turns, $3.80) is not
  counted, its code was not committed. It was marked unreliable because the recordings
  had no answer for two places its planner picked, and each miss failed a
  `save-research-plan` call. The recordings now hold 336 files, but 107 of the 254
  geosearches among them are Wikipedia's «too busy», not an answer, and 17 were never
  fetched. A place with either fails the call that asks for it. No more are fetched
  (docs/plan/engineering.md § *Requests throttled to respect the open services*). Both sets
  use the same recordings, in `~/gpx-trial-16-before/recordings`, unchanged. A miss costs
  about a turn: a run with one still counts, and the miss is named.

**The set before** (2026-12-30, core 1.0.2 at `d169435`, Sonnet 5.6 at high, Claude Code
2.1.358, SDK as locked), `smoke-multi-day-short-20261230T183210Z.json` in
`~/gpx-trial-16-before/results`:

| | Run 1 | Run 2 | Run 3 | Median |
|---|---:|---:|---:|---:|
| Planner turns | 88 | 83 | 93 | 88 |
| Cost without the rider model | $3.93 | $3.23 | $3.44 | $3.44 |
| Median wait | 74 s | 79 s | 43 s | 74 s |
| Rider messages | 6 | 6 | 8 | 6 |
| Full rounds of the chain, and their turns | 6, 22 | 5, 21 | 8, 33 | |

- All three closed with the plan accepted and no property failed. Run 2 had one miss, a
  «too busy» answer, and missed one label, `milicz-item-tied`: the judge took the item
  «Pack food and water at the start: no shop is mapped near the route until Milicz» for
  one about the palace, so it is the label's fault and not the planner's. Every other
  label was met.
- **The rule in figures**: a median of at most 70 turns after, and no run above 82.
- **It can be met, with little to spare.** One turn a round would save 57 of the 264 turns,
  22%; notes and schema-only turns are 15 more. The estimate is then 61 to 68 turns a run.

### Repeating the smoke set

Task 9, on the owner's go, from the repository with tasks 3 to 8 committed:

```bash
B=~/gpx-trial-16-before; T=~/gpx-trial-16-after
mkdir -p $T && git worktree add --detach $T/repo HEAD
cp -r $B/recordings $T/recordings        # the same files, none fetched
(cd $T/repo && uv sync)
cd $T/repo && uv run --group trials python scripts/testing/smoke_run.py \
  tests/fixtures/smoke/multi-day-short --network recorded --web --trials 3 \
  --against $B/results/smoke-multi-day-short-20261230T183210Z.json
```

**Two runs come first** (owner, 2026-12-31), settled before either ran:

1. One `route-1-lake-edit`, `--web --network recorded`, its pages from
   `~/gpx-trial-smoke-14/recordings/single-day`: a stop changed during the run, on one day.
   It has no set before it, so it checks behaviour and not savings.
2. One `multi-day-short`, by the command above with `--trials 1`.
3. On the owner's go, two more `multi-day-short` (`--trials 2`).

- **Stop after either of the first two** if the planner mostly leaves `apply-change` unused,
  gets stuck on a refusal, or loses a change of the rider's; after the second also at 83
  turns or more, since the rule of § *How the change is measured* is then missed.
- **The second run counts as the first of the three** if nothing the planner runs or reads
  changes after it. If something does, it does not count and three new ones are run.

Three multi-day runs take about 35 minutes, one after another, in the background. Then:

- **Turns, cost, labels and misses** are in `$T/results/smoke-*-run-<n>.json`: `cost.turns`,
  `dollars.session_usd`, `labels`, `recording_misses`. Read `labels` there for every run:
  the printed table leaves an unreliable run out.
- **The wait** is the *Waits* line of `transcript_stats.py <transcript> --run <run id>`;
  the transcript is `~/.claude/projects/*/<session>.jsonl`, the session in the same file.
- **The rounds** come from `$B/chain_rounds.py <session>:<run id> …`, a scratch script
  that already counts `apply-change`. It gave the last row of the table above.
  It starts a round at every `apply-change`, so rounds do not compare with the set before;
  the turns spent on the chain do (23, 21 and 33 before).
- **Say if something other than the slice moved**: `versions` in both records names the
  model, Claude Code and the SDK.

**The set after** (2026-12-31, core 1.5.2 at `68d3076`; the model, Claude Code, the SDK and
the rider model as in the set before), in `~/gpx-trial-16-after/results`:

| | Run 1 | Run 2 | Run 3 | Median | Median before |
|---|---:|---:|---:|---:|---:|
| Planner turns | 66 | 59 | 65 | 65 | 88 |
| Turns spent on the chain | 9 | 7 | 9 | 9 | 23 |
| Cost without the rider model | $3.28 | $3.07 | $3.01 | $3.07 | $3.44 |
| Median wait | 48 s | 46 s | 31 s | 46 s | 74 s |
| Rider messages | 9 | 8 | 8 | 8 | 6 |

**The rule is met**: the median of turns is 26% lower, the longest run after (66) is below
the shortest before (83), and every label with a judge and every property that applies
passed in all three.

- After the first `save-request` every change went through `apply-change`, 8, 6 and 8
  calls; none was refused and no command of the chain was run by itself.
- *The wait* is part of the same work told over more messages: 8 or 9 of the rider's
  against 6, 6 and 8.
- *Read by hand*: the rider picked day 2's meal before its services were researched, in all
  three. No rider said the wish for a rest after climbs, so its label was not tried.
- Run 1 is marked unreliable for one recording miss, on `save-research-plan`, as run 2 of
  the set before was. It counts.
- *A result that waits* (D-98) came up twice, once each in runs 2 and 3. The planner saved it and
  ended the turn with no message, as told; Claude Code answered «Your previous response had
  no visible output» and made it write one. It wrote a line pointing at the open question
  and told no finding. So the finding waits, and silence is not possible in this harness. *Changed 2026-12-31*
  (owner; D-98 amended): the skill asks for that one line. The set was run without it; the
  closing run is the first with it.
- `adjust-variant` was refused three times in runs 2 and 3 for research not yet merged
  (`research_not_merged`), and once in the set before; each was mended in a call.
- The single-day run before the set, `route-1-lake-edit`: 44 turns, 7 on the chain, $2.09, a
  median wait of 75 s, 5 rider messages, every label passed.
- The skill says every call takes `--run`, and `schema` refused it, once in the single-day
  run and once in run 3. *Built 2026-12-31, core 1.6.0* (owner; D-92 amended): `schema` takes
  an optional `--run`, which records the call and changes no answer. The set measures 1.5.2,
  without it.

## Settled by the owner (2026-12-30)

1. **Code repeats the choice of variant when nothing about it changed**: the same nights,
   inside the limits. Anything else goes back to the planner (rule 5). *Rejected:* the
   planner writing it in every draft, which would choose before seeing the new proposal.
2. **Research that returns while a question is open with the rider waits**, whichever day
   it is about (widened by the owner, 2026-12-31, from another day's). Days still overlap;
   the result is saved, its finding opens the planner's next message, and the turn ends with
   one line that points back to the question. With no
   question open it is told at once. This is skill
   text, so the planner can slip until slice 20 makes it certain. *Rejected:* a day
   finished, research included, before the next begins, about 1 to 5 min of waiting a
   batch; and leaving it all to slice 20.
3. **The page switches to the day being discussed**, until the rider picks one, with that
   day's table under the profile (rule 15). *Rejected:* only marking the day on its
   button.
4. **The smoke runs decide the improvement**, before the owner's run (§ *How the change is
   measured*).
5. **The planner's own buffer goes in the request**, in the field the rider's goes in:
   `limits.buffer_minutes`, or a day's own, under `assumed` with the reason. A day's value
   comes first, then the trip's, then the project's 45 min. `--buffer-minutes` is removed
   (tasks 3a, 3b).
   *Why:* `RequestChange` has no part for the flag, so `apply-change` would have gone back
   to 45 min in silence after a correction. 22 of 206 recorded proposals pass it, in 4
   runs; in the 2 that kept it the request never held the figure. The planner already
   saved its own buffer as assumed, unasked, in `20261230T154923Z-single-day`.
   *Checked before the decision:* the flag and an assumed value give the same figures in
   36 of 36 cases (4 buffers, 3 finish times, 3 day overrides). A prototype without the
   flag, its fixtures converted, holds in all 16 replays: only the request's value, its
   label and the recorded option differ, no distance, time, stop or report. Its tests fail
   only where they or the skill use the flag.
   *Cost:* a buffer changed mid-run is a request version, so the stops are resolved again.
   *Rejected:* the chain repeating the newest proposal's buffer, a rule with an exception
   for a buffer the rider states; a `buffer_minutes` part of the draft, which the planner
   has to remember each time.
6. **An assumption never replaces the rider's value, and the rider's words replace an
   assumption**, for every field of the request (task 3a, with the cases found).

## Tasks

- [x] **1. The small faults.** The two in the report; the cost total; the summarised
  context in `transcript_stats.py`. *Done when* the three expected-failure tests pass
  with their markers removed, and an L0 test on a written transcript shows a summary with
  its tokens, seconds and the failed calls after it.
  *Built 2026-12-30, core 1.0.2.* The trip figures keep their hours unrounded, as a day's
  stored schedule does; more decimals would still have split a day falling on a half
  minute. Readers of those hours (grep for the four keys over `src/`, `web/server/src`,
  `tools/`, `scripts/`, `tests/helpers/`): only `report/trip.py`. `validate-plan`'s
  response now shows them long, 5.0567… for 5.06. A turn with no token costs nothing in
  `session_cost`, one rule for the total and for each turn. Replays of all 16 scenarios
  against `a8838ef` differ only in those hours, the riding time in 6 report rows, and «1
  place to stay» in the reports and day views. On the page run of 2026-12-30
  `transcript_stats.py` gives the hand-made figures: 367,525 to 12,047 tokens, 46 s, 9 of
  12 failed calls after it; the cost total is $6.66. Tool candidates: none.
- [x] **2. The smoke runs before.** On a commit holding task 1 and nothing later, on the
  owner's go. *Done when* three counted runs are written as one set, with their medians
  and ranges in this file.
  *Run 2026-12-30*, $11.17 with the rider model: § *How the change is measured*, *The set
  before*. No version moved.
- [x] **3. The steps layer** (rule 7). Six commands moved behind typed inputs, their
  handlers thin; the layer in `architecture.md` and its import test. *Done when* every
  scenario's replay (L1) differs in nothing from the version before, and L0 tests call
  each step with no `argparse`.
  *Built 2026-12-30*, no version moved. The design reviewed against the code first; it
  held, with four things added:
  - D-102 amended, since the layers are its rule: `steps` between the core and `cli`.
  - `save-stop-candidates` moved too, a seventh: it and `settle-stop` write through one
    revision, which would otherwise be split over two layers.
  - All of `cli/support.py` that reads a run moved to `steps/reading.py`, not only what the
    steps need, so there is one place for it.
  - The checks of a request and of its readings are functions apart from the write. Rule 3
    needs both before anything is saved, and a step that reads, checks and writes in one
    could not give them.

  Replays of all 16 scenarios against `d169435` differ in no document and no response. The
  command tests pass with no expectation changed; the tests of moved functions moved with
  them. One order changed: a `--splits` file that cannot be read is now refused before a
  missing request or table is, where both are wrong. Tool candidates: none.
- [x] **3a. An assumption never replaces the rider's value**, before 3b, since the flag's
  refusal is the buffer's only guard today. Two rules, for every field of the request
  (§ *Settled by the owner*, 6):
  - `save-request` refuses a value under `assumed` that replaces one the rider stated or
    that follows from their words (`derived`), and a day's assumed value over the trip's
    value from the rider. Found by the check: a stated 25 min buffer became an assumed 10,
    and a stated 80 km maximum an assumed 100, with no issue. An assumed day value beats
    the rider's trip value, also where the rider states the trip's later: that version
    must not keep the assumed day value unsaid.
  - In an amendment, the rider's words for a value replace its assumption. Today «20 is
    fine» on an assumed 20 is refused, `request_field_stated_and_assumed`, since the value
    does not change and its old account stays.

  D-42 and D-105 amended. No recorded version (185) replaces a rider's value with an
  assumption of the same field. *Done when* an L0 sweep over the trip's and a day's value,
  each none, assumed, derived or stated, in both orders of saving, for the buffer and one
  other limit, never plans on an assumption where the rider gave a value; an L0 test
  confirms an assumed value in the rider's words; and the replays differ in nothing.

  *Built* (core 1.1.0, the skill and the procedure's user-input.md with it):
  - `assumption_issues` in `request/versions.py`, run by `save_issues` on amended and whole
    records alike: one error, `request_assumption_over_rider`, naming each value, the
    rider's, and their words. Whose a value is follows the longest key naming it.
  - Decided while building: a day's assumed value is refused beside the rider's trip value
    even where the two are equal, and is never dropped by itself. "You pick" is the rider's
    words, so `derived`.
  - An account given in an amendment replaces the one held at the same key. This also lets
    the rider confirm a derived value, refused before as `request_field_derived_and_quoted`.
  - The sweeps cover the buffer, the maximum distance and the start time. Without the check
    36 of the file's 238 cases fail; without the replaced accounts, 37.
  - Readers' grep: `"assumed"|\.assumed\b|amend_record|save_issues` over `src`, `tools`,
    `scripts`, `tests/helpers`, `web`. Outside `request/`, only `steps/request.py`, which
    counts and lists the accounts, the model's readers of older records, and
    `extract_scenario.py`, which copies them; none needed a change.
  - All 16 replays against `ae0a8e6`: no document and no response differs.
  - Seen and not built: an amendment may clear a value the rider stated with no words, and
    the next may then assume it, or the days may assume it in the same one.
  - Tool candidates: a read of every recorded document of a kind through today's model,
    with a check over it. Written by hand twice for this change.
- [x] **3b. The buffer only in the request** (§ *Settled by the owner*, 5). Removed:
  `--buffer-minutes`, `check_buffer` with its two refusals, the flag's branch in
  `trip_pacing`, `buffer_minutes` in the proposal's parameters and in `inputs_changed`.
  Added: `assumed` as a source in the stored pacing, for the trip and for each day, read
  back by `from_assumptions`, so an adjusted day says the same as the proposed one; older
  runs' `flag` still reads (D-48). D-74 amended; the skill's lines on the flag, stages.md
  § 4 and testing/replay.md follow. Mended with it:
  - An assumed buffer alone silences `request_states_no_limits`, though a buffer bounds no
    day.
  - A change of the trip's buffer is said to reach a day that has its own
    (`correction_reach._limits`).

  Fixtures: route 1's fourth and fifth amendments hold 15 and 10 min, route 2's first
  request 20, all assumed; the flag goes from every script. *Done when* the replays (L1)
  differ only in the request's buffer, its account, its source label, the reach naming it
  and the recorded option; L0 tests show the label for the trip and for a day, after an
  adjustment too, and each of the two mended; and the repository check finds no flag the
  skill names and no command has.

  *Built* (core 1.2.0; D-74, D-103's table, the skill, stages.md § 4, corrections.md and
  testing/replay.md with it):
  - `trip_pacing` takes the paths the record holds as assumed (`assumed_values`, by 3a's
    longest key). The stored pacing says `assumed` for the trip's buffer and lists the days
    whose own is assumed, `assumed_buffer_days`, only where there is one. A day's own
    buffer not listed is the rider's, so an older record reads as it did. The short
    response of `propose-stages` keeps both.
  - Decided while building: a buffer the rider states bounds no day either, so it too
    leaves `request_states_no_limits` standing.
  - Replays of all 16 scenarios against `535e659`: they hold, and differ only in the
    request's buffer and its account, the label with one sentence explaining it, the reach
    naming it, the recorded option, and the day's limits `validate-plan` lists. No distance,
    time, stop or report differs.
  - Removed with the flag: three tests of it and the refusals `buffer_invalid` and
    `buffer_stated_by_rider`. A negative buffer is refused by the request's own type.
  - Readers' grep: `buffer_minutes|buffer-minutes|check_buffer|"flag"|buffer_h` over `src`,
    `tools`, `scripts`, `tests/helpers`, `web`. `cli/short.py`, `correction_reach.py`,
    `request/review.py`, `dry_run.py` and `sweep.py` changed. The rest read the figure and
    not its label.
  - Only a driven run shows whether the planner writes its own buffer as assumed; task 9's
    runs do.
  - Tool candidates: the replays' differences grouped by path and counted over all
    scenarios. Done by hand twice in this slice, and what the *Done when* is judged on.
- [x] **4. `apply-change`** (rules 1 to 6, 8, 9). `RequestChange` in `models` and
  `schema`, with `SettledLine`; D-59, D-55 and D-96 amended and D-122 for the call; the
  event's readers: `missing_required_commands`, `restart_summary`, the page's
  `recording.py`, `run_stats`, `extract_scenario`, `turn_labels`, `transcript_stats`. *Done
  when*
  - L0 tests hold each row of *Cases walked through the rules*, and a sweep over the
    draft's parts and what the run holds never ends on a document behind what it reads;
  - an L0 test closes a run `complete` whose steps ran only inside the call;
  - an L1 test runs the chain rounds of `multi-day` and `route-1` both ways and finds the
    same documents, parameters and timestamps apart;
  - a dry-run case carries one call to the report and the graders.

  *Reviewed against the code before building* (2026-12-30), rules 1 to 5, 8 and 9 changed
  by it:
  - Rule 1 read as "a step runs where the draft has its part or an earlier step wrote"
    left 22 of 192 cases (32 drafts, 6 states of a run) on documents behind their inputs;
    by what each step reads, none.
  - Rule 5 without D-89 would have selected `stages-v12` of `20261223T082700Z-multi-day-alt`,
    whose Kraków meal went from 31 to 34 min. Three of 198 recorded proposals hold such a
    stop. The 47 later selections of the six runs all keep the variant and its day ends.
  - `planned_day_changed`, told and in no `day_view`, stood in 17 of 126 later selections.

  *Built 2026-12-30* (core 1.3.0, web UI 0.1.8; D-122 new; D-59, D-55, D-96, D-102 and
  D-06a amended):
  - Run: the 11 rounds of `multi-day` and `route-1`, each by its commands and by one call,
    leave the same documents over the same inputs. The sweep takes 32 drafts over 5 states
    of a run, 16 of them accepted in each, and none ends on a document behind its inputs.
    Replays of all 16 scenarios against `de965b2`: no document or response differs.
  - Tried on a copy of `20261223T082700Z-multi-day-alt`: a note added and day 1 ranked is
    one call and a 20 KB response, 4.5 KB of it the ranking and 3.7 KB the list of what was
    left out. An empty draft after it writes nothing.
  - Cases against the design's table: each of the eleven has its L0 test. Added: the four
    refusals rule 3 names, a settled place not in the pass, a settled line not in the
    request, and a change with no words for it. None removed. The dry-run case is
    `answer-in-one-call` of `multi-day`.
  - Decided while building:
    - The exceptions a command turns into results moved to `refusals.py`, so each step
      inside the call is refused as its command is.
    - A choice taken again names, as its row's draft, the selection it repeats, and drops
      the rider's words for a split over a limit, since the new one is inside it.
    - A line that was ambiguous and is settled by the same draft is not reported as open.
    - The ranking in the short view keeps each place's rank, reference, name, kilometre,
      trigger and alternative. It was 19 KB of a 27 KB response before the cut.
  - Readers' grep: `"tool_call"|issue_codes|["command"]|get("command")` over `src`,
    `scripts`, `tools`, `web/server`. Changed: `missing_required_commands`,
    `restart_summary`, `recording.py`, `run_stats`, `extract_scenario`, `turn_labels`,
    `transcript_stats`. Left, since they count calls or look for `save-plan`,
    `save-worker-result` or a missing recording: `grade_run`, `run_benchmark`,
    `replay_versions`, `planner_trial`, `worker_trial`, `smoke_run`, `record_responses`.
    `dry_run` and `replay_scenario` read their own steps.
  - Mended with it, in `extract_scenario`: an account in the same words as before was left
    out of a rebuilt amendment though its value had changed (`route-1`, the buffer from 15
    to 10 min), and the rider's words for a split over a limit were left out of a rebuilt
    selection. Either would have had the replay refused.
  - `restart_summary` changed, so a trial's next set starts a new baseline.
  - Seen and not built: a choice taken again leaves an earlier `adjust-variant` behind, as
    a new selection by its own command does (22 of 126 later selections in the six runs).
    For task 5: whether `omitted` needs every path.
  - Only a driven run shows whether the planner uses the call; task 8 tells it to and
    task 9's runs show it.
  - Tool candidates: the replay comparison run per scenario in parallel, done by hand once
    here (77 s for 16 scenarios, six at a time); `--jobs N` on `replay_versions.py` would
    replace it.
- [x] **5. Responses, queries and schemas** (rules 10, 11). `--day` repeats on
  `query-stages`. D-02e and D-92 amended. *Done when*
  - L0 tests show one call over two days equal to two calls, two models in one `schema`
    call equal to two calls, each new short view holding its listed fields, and a
    misshapen draft refused with each field named and no library text;
  - the `--field` calls of the six runs, read against the new defaults, are counted:
    at most about five of the 97 `query-places` ones ask for a field left out.

  *Reviewed against the code and the six runs before building* (2026-12-30), both rules
  changed by it:
  - 52 query calls came back for other fields, 36 of them after narrowing their own first
    call. A smaller default would have saved none of those.
  - The first lists missed 45 of 97 narrowed `query-places` calls, nearly all asking for
    tags, and 22 of 75 of `query-ranking`, whose list also dropped what the skill shows
    the rider with each sight.
  - `query-stages` had no short view: 25 KB for three days, 3 to 6 KB of it settlement
    lists no call asked for; 11 of its 34 calls were repeats.
  - *Dropped:* the example on a misshapen draft. The planner's drafts were refused for
    their shape about five times; the three that could be followed were each mended
    straight from the message.
  - *Dropped:* `--break` repeating. Two breaks in a row were asked twice, in one run, and
    it changes the response's shape.

  *Built 2026-12-30* (core 1.4.0; D-02e and D-92 amended):
  - The recorded `--field` calls against the new defaults: of 97 `query-places` calls 66
    ask only for fields the default holds and one for a position it leaves out. The other
    30 read `tags` whole, which the default answers with `kind` and `opening_hours`;
    whether that was all they wanted the record does not say. So the count is met if it
    was, and not shown otherwise. `query-ranking`: 74 of 75.
  - Default responses, the runs' queries replayed on copies: `query-places` 220 to 187 KB
    over 91 calls, `query-ranking` 222 to 203 KB over 58, `query-stages` 139 to 118 KB
    over 12. `apply-change` on one recorded answer: 20.1 to 18.3 KB, `omitted` 116 to 37.
  - The replays of all 16 scenarios against `c40be9d`: no document differs, and three
    responses, each a misshapen worker result's refusal in its new words.
  - Decided while building: `kind` is a list, every filter of its category a place answers,
    since one tag chosen hid a castle behind `tourism=attraction`. `query-stages` leaves
    out each day's settlement list only; a stop's own town stays. `schema` answers
    `models`, each by its name, for one model as for several, so a path says which it reads
    (`models.plan.schema`; owner, 2026-12-30, a list before).
  - Readers' grep: `["schema"]|["example"]|["settlements"]|data.schema|data.example` and
    `"day"` beside `args` over `src`, `tools`, `scripts`, `tests/helpers`, `web`. Nothing
    outside the CLI reads them; changed: the example path in `cli/parsing.py`, one line of
    the skill, docs/development/tools.md.
  - For task 8: the skill says to read a query's default as it is, and to ask for the
    examples a step needs in one call.
  - Only a driven run shows whether the planner stops asking again; task 9's do.
  - Tool candidates: old and new default sizes of a run's recorded queries, and those
    calls' `--field` paths against a view, both by scratch script here;
    `replay_versions.py --jobs N`, needed a second time.
- [x] **6. A stop with no minutes** (rule 13). *Done when* an L0 test reports exactly the
  rider's stops at 0 that nobody gave a length, over every kind, a length absent, 0 and
  stated, and positions on and off a break and the ride; `apply-change` reports it once;
  and the replays differ only by the warning.

  *Reviewed against the code and the recorded runs before building* (2026-12-31), rule 13
  changed by it:
  - Of the recorded lines that are no meal, 8 had no length: 3 sights, 3 shop stops, 2
    snacks. «A visit» would have missed 5.
  - It saves no turns: in the two runs behind the rule, the answer that gave the length
    also added stops, so the stages were proposed again anyway.
  - The first redesign gave a snack or a shop stop a break's length. The owner: the same
    problem as slice 22's (2026-12-31). Split: the report here, the length there, with the
    prototype's figures. No day changes here, so task 9 compares the same planning.

  *Built 2026-12-31* (core 1.5.0, an issue code added; D-90 amended; procedure §3.1 and
  §4.1, the skill's steps 4, 4.1 and 5c, the two drawings):
  - `stops_without_minutes` in `variants.py`, read off the placed stops: one issue naming
    each stop's line, day and variants. No stored document changes.
  - Replays of all 16 scenarios against `c83e3e5`: no document differs, and two responses,
    `propose-stages` 106 and 129 of `multi-day-alt`, whose shop stop had no length. Its
    script expects the code there now, and its baseline is rewritten.
  - Cases: the L0 sweep takes 7 kinds, 3 lengths and 7 positions. Added beside it: a stop
    added with no length through `apply-change`, and its length clearing the report.
  - Decided while building: 1.5.0 and not a patch, since an issue code is added
    (self-review.md); the skill has the answer "you pick" take the length suggested; the
    procedure's §4.1 asks it in the first round, or in whichever message first shows the
    day. Task 8 has nothing left of rule 13.
  - With the nights not pinned there is no variant, so no report: the stop is named once
    its day is proposed.
  - Readers' grep: `issue_codes|\.code ==|"code"\]` over `web/server/src`, `tools`,
    `scripts`: they count or list codes, and none names this one.
  - Only a driven run shows whether the planner asks with a length suggested; task 9's do.
  - Tool candidates: a proposal of a recorded run made under two versions of the code from
    a named request and stop version, by scratch script here; `replay_versions.py --jobs N`,
    needed a third time.
- [x] **7. The stop notes** (rule 14). Alone, so its difference in the replays is only
  its own. *Done when* the replays differ in `notes` and nothing else, and an L0 test
  shows no stop or alternative code writes carries one.

  *Reviewed against the code and the recorded runs before building* (2026-12-31), rule 14
  and the *Done when* changed by it: they had the report take over what the notes said, and
  the report never read them. Nor did the page, or a command's response in seven recorded
  runs (two matched to their sessions weakly). So it saves no turns and no context, only 6
  to 17% of the stage and plan documents of three runs, and the code that wrote them.

  *Built 2026-12-31* (core 1.5.1, a patch: no shape changes; D-33, D-34, D-40, D-40a and
  D-65 amended):
  - Gone from `stops/`, `day/stops.py` and `hours.py`: every note, and what only wrote
    one (`hours_sentence`, `criterion_sentence`, `unmatched_note`, a move's
    `moved_from_km`).
  - Replays of all 16 scenarios against `81f4785`: only `notes` differ, and no response.
  - Cases: one L0 test over stops matched, left a position, offered as an area, decided,
    moved, settled and declined, and both kinds of reading. 28 assertions on a note's text
    went, some replaced by one on the field. What no field holds is asserted no more: a
    purpose reading's counts, a move's old kilometre, how far a better stretch is.
  - Decided while building: `not_searched` said the notes tell which searches failed
    (D-84); it names the discovery document, which holds it.
  - Readers' grep: `.notes`, `["notes"]` and `.get("notes")` over `src`, `tools`,
    `scripts`, `web` and `tests/helpers`. The hits are a research plan's and candidate's, a
    stage proposal's inputs', a restart summary's and the chat's; none a stop's.
  - Seen and not built: the planner is told to move a break to a better stretch and given
    no figure for it, v2.md § *A better stretch for a break, named without its figures*
    (slice 22).
  - Tool candidates: which text of a run's documents reached the planner in a command's
    result, by scratch script here.
- [x] **8. The skill and the procedure** (rules 1, 11, 12, and § *Settled by the
  owner*, 2). The matching procedure steps read first; the workflow drawings
  updated. *Done when* the repository checks pass, one of them that every draft the skill
  names is in its opening examples call, and an L0 test shows the call's response holds the
  buffer; whether the planner uses the call is read in task 9's runs.

  *Reviewed against the code and six recorded runs before building* (2026-12-31); the owner
  settled rule 1's first proposal, § *Settled by the owner* 2 and the *Done when*:
  - 46 of 76 turns with a note held nothing else, and 71 turns held a schema lookup. Over
    78 sessions 1,294 of 1,642 drafts already ran in the turn that wrote them.
  - All ten examples in one call are about 8 KB.
  - The first proposal through the call saves up to four more turns a run. The buffer it
    has to state was not in the call's response.

  *Built 2026-12-31* (core 1.5.2, a patch: a short view keeps three more fields; D-98,
  D-106 and D-122 amended):
  - The skill: § *A change of the request is one call*, which the steps point to; one
    examples call at step 0 and no lookup per step; a response read as it comes; a note
    beside the next call; a result that waits. The procedure's § *The rider's turn* has the
    last in its own words. Both workflow drawings follow.
  - Decided while building: the ranking in the call's response holds what was left and cut
    (`counts`, `cut`), which the first round tells the rider; the skill asked for counts
    "per category", which no command gives. Two command blocks of the skill were broken
    (`select-variant`, `adjust-variant`).
  - Cases: the response's buffer and its source, and the ranking's counts; the opening
    through the call, stopped at the choice, then chosen and ranked; every draft the skill
    names in the opening call, each with an example; no other example lookup.
  - Replays of all 16 scenarios against `2cb4f00`: no document or response differs. None
    calls `apply-change`, so they show only that nothing else moved.
  - Readers' grep: `_CHANGE_KEPT`, `_CHANGE_RANKED` and `pacing` over `src`, `tools`,
    `scripts`, `web` and `tests/helpers`; nothing reads the short view but the planner.
  - Not reached: the skill is 1,227 lines (1,229 before) against its budget of 1,200. Its
    anecdotes and repeats went; what is left to cut is instructions.
  - Seen and not built: with the nights unpinned, `to_send` names `selection` though there
    is no variant to select.
  - Tool candidates: none.
- [x] **9. The smoke runs after.** On the owner's go. *Done when* the second set stands
  beside the first in this file, the rule of § *How the change is measured* is met or the
  owner has chosen what follows, and the corrections in those runs went through
  `apply-change`.
  *Run 2026-12-31*, $12.26 with the rider model and the single-day run: § *How the change
  is measured*, *The set after*. The rule is met.
- [x] **10. The page** (rules 15, 16, and the call's steps in its progress line).
  *Done when* server tests show the day opened at each message of a written dialogue and
  a replaced brief not shown as a worker, and a client test shows the rider's own pick
  kept until the conversation moves on.

  *Reviewed against the code and 20 recorded runs before building* (2026-12-31); the owner
  settled the first three:
  - Rule 15 opened the whole trip at a message showing no day. 51 of 140 messages show
    none, 32 of them while one day is discussed. Such a message now changes nothing: 50
    changes of the open day against 79.
  - A pick held for good ended the following. It now holds until another day is discussed.
  - After `adjust-variant` the page drew the day as before it, so 9 messages of the six
    multi-day smoke runs would have stood beside a table with a stop they had replaced.
  - The page read a plan's days as a variant's, so its table would have said «—» for all
    research.
  - A one-day trip has no day to pick, so its table would never have shown.
  - The progress line has named the call's steps since task 4. In playback they were up to
    24 steps at one time, each changing nothing.

  *Built 2026-12-31* (web UI 0.1.9; the core as it was; D-117 amended):
  - `MapView` gains `discussed` and `tables`; `Recording` gains `agents`, and `then`, the
    run as it stood at a time, for the core to apply an adjustment to.
  - On those runs: no two playback steps at one time (60 for 84 in the longest smoke run
    after), and nobody out at the end, the two replaced briefs included. The page's table
    against the message's, for each day a message shows: 117 of 137 lack no row. Of the
    20, 14 are 0.78.0's, whose stop names were worded otherwise, 2 messages hold no table,
    2 quote a name without its marks and 2 show an offer or a merged place.
  - Seven messages offer stops the page does not hold: `fit-stops` writes no document. The
    line over the table says so.
  - Decided while building: the profile and the table scroll together under the map; a
    call's one step in playback is named by its last; a worker called again after a loss is
    two, the first ended by the loss; an adjustment that no longer applies leaves the track
    alone, as unreadable days do.
  - Cases: the table is the one `adjust-variant` gives; a plan's rows are the report's; a
    one-day trip; a pick spent once the day changes, not kept for its return.
  - Readers' grep: `\.workers|workers\(` and `profiles|drafts` over `web`, `tools`,
    `scripts`: `chat/underWay.ts`, which lists those not finished, and `route/`.
  - Seen and not built: `DAY_LINE` also takes a sentence opening with a day that holds a
    speed, «Day 3 meal …: At 19 km/h», once in these runs and about that day.
  - Only a driven run shows whether the days are easier to follow: task 11.
  - Tool candidates: the page's table against each message's, over recorded runs, by
    scratch script here; a screenshot of the web UI at a step, taken by hand.
- [ ] **11. The closing run**, once task 9 is settled. The owner plans three days on the
  page and judges the plan and whether the days are easier to follow. *Done when*
  § *Done when* holds, and the review gives the context's size over the run, its share
  of the cost, and what was asked or read again after any summary.

  *Run 2026-12-31*, `20261231T123411Z-multi-day-alt`, on core 1.6.0 from `0d07ec8` with
  uncommitted changes: Częstochowa to Kraków, 189.5 km, discovery from the cache. Plan v3
  accepted, 22 of 23 checks, no grader failed.

  | | This run | Page run, 12-30 | Target |
  |---|---:|---:|---:|
  | Planner turns, rider messages | 141, 13 | 166, 13 | |
  | Turns a rider message | 10.8 | 12.7 | at most 9 |
  | Planner cost a rider message | $0.54 | $0.51 | at most $0.30 |
  | Median wait for an answer | 86 s | 82 s | at most 40 s |
  | Stops in the request | 44 | 18 | |

  - **The targets are missed.** Turns fell; cost and wait did not. The two runs are on
    different tracks, and this request is over twice as long, so each change was larger to
    write and to read back. The rest is slices 19 to 21.
  - **The context**: 45.0k tokens at the first turn, 365.6k at the largest. Of the
    planner's $7.04, reading it again took $2.83 (40%), what enters it $2.58 (37%), output
    $1.63 (23%). The six workers cost $0.17 together.
  - **The summary** came at 2,296 s, inside an answer: 367.7k tokens to 25.3k, 38 s of that
    answer's 132 s. After it the planner loaded the skill again, read the request and its
    last draft whole (25 KB) and searched its own transcript three times. The rider was
    asked nothing twice. The context was back at about 290k by the end.
  - **Every wish in the plan or named as not served: partial.** The rider asked for
    «artwork, statues and murals»; a sculpture was researched for it and never mentioned
    again.
  - **The owner's judgement**: the stops proposed are really good, the table under the map
    is a good idea, and the days no longer feel mixed, which needs more runs to be sure.
  - **Where its findings went**: three small ones to task 12; the others to slice 17
    (docs/plan/slice-17.md, item 17) and to slices 18, 19, 20 and 22 (v2.md § *From slice
    16's closing run*).

- [x] **12. Three small fixes from the closing run** (owner, 2026-12-31).
  *Done when* a day's own map and profile have the colour the whole trip gives that day
  (L0), nothing else a run writes changes (replays), and the skill asks for the two
  behaviours below, the second tried on a copy of the run.

  - *The opening sent at once.* The first answer took 83 s, though the request was saved at
    41 s: the planner held the read-back until the nights were ready. It is now sent as
    text of its own once the request is saved, and the nights follow in the same turn.
  - *A rest after a climb named for it.* Nine rows read «Break at km 72.2». The skill now
    has such a stop read with a name and settled at the climb's top, and it shows as «Rest
    after the climb to km 72».
  - *The day's colour.* A day's own map and profile were red whatever the day.

  *Built 2026-12-31* (core 1.6.1; the web UI as it was, its days already coloured so):
  - Cases: days 1, 2, 3 and 7 against the whole trip's drawing, map and profile; 2 and 3
    fail on the code before.
  - All 16 scenarios replayed against `0d07ec8`: no document or response differs. The tool
    does not compare drawings, so the closing run's report was written again on a copy:
    of its eight, only day 2's and day 3's map and profile differ, and only in colour.
  - On the copy, a reading with the name and no kilometre, settled in the same draft,
    is placed at km 72.19.
  - Procedure §1 and §3.1 and the skill's workflow drawing say the same.
  - Readers' grep: `MAP_DAY_COLOURS|c0392b|2c6fbb` over `src`, `web`, `tools`, `scripts` and
    `tests`: `dev/svg.py`, a red of its own; `dev/page.py` and the web client's
    `TripMap.tsx`, which already colour by day.
  - Not shown by any run yet: the two lines of the skill. The smoke figures and task 11's
    were measured before them; slice 17's closing run is the first to follow them.
  - The skill is 1,233 lines against its budget of 1,200.
  - Tool candidates: drawings compared by `replay_versions.py`; by hand once here.

## Versions

Core 1.1.0 at task 3a, which adds a refusal; 1.2.0 at 3b, which removes an option; 1.3.0
at task 4, which adds a command and a draft; 1.4.0 at task 5, which changes an option and
the shape of a response; 1.5.0 at task 6, which adds an issue code; 1.5.1 at task 7,
where only text goes; 1.5.2 at task 8, where a short view keeps three more fields; 1.6.0 during task 9, which
adds an option to `schema`; 1.6.1 at task 12, where only a drawing's colour changes. Web UI: a patch
at task 4, whose steps the page reads as commands (0.1.8), and at task 10. Task 3 moved none, its replays showing no difference, and neither do 2, 9
and 11.

## Order

1 comes first, so both smoke sets are read by the same scripts. 2 comes before any
change to what the planner runs. 3 comes before 4, so a move and a new behaviour are
never compared at once, and 7 stays apart from both for the same reason. 3a comes before
3b, which takes away the buffer's guard, and both before 4, which then needs no rule for
the buffer. 8 needs 4, 5 and 6; 9 needs 3 to 8, 3a and 3b included; 10 needs 4's event and 9's result; 11 needs all, and 12 comes from what 11 found.

## What it deliberately leaves out

- **Code choosing the next step**, and entries for the other commands: slice 19.
- **Keeping a long run's context small**: V3 (docs/plan/future/v3.md § *What can leave
  the planner's context mid-run*); task 11 holds this slice's figures for it.
- **A stop's choice carrying its reason**: v2.md § *What the request asks and a stop
  records*.
- **Places to see during a block**: slice 17.
- **A length from the model for a snack or a shop stop**: slice 22 (v2.md § *A rider's
  stop with no length*).
- **A different model for the planner**: slice 21.
