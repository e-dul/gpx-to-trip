# Slice 8e — stabilization: what the checks let through, and what went on without the rider

**Status: not started** (opened 2026-11-22, owner). Its scope is decided; a
design marked *proposed* below is not. It runs before slice 9, so the benchmark
does not record these faults as expected behaviour. Its place in the sequence
is PLAN.md § Slice order.

## Why it is a slice

Runs 1–3 are slice 8c's closing runs on package 0.23.7:
`20261121T181202Z-single-day` (route 1), `20261121T184954Z-single-day-alt`
(route 2) and `20261121T192906Z-single-day` (route 1).

They closed `complete` while a hard-limit check read a shorter day than the
plan's, a run was closed on a plan the rider had not seen, and the rider's
minutes and open choices were settled without them. Checking those findings
against the code on 2026-11-22 found two more (N-1, N-2).

## Tasks, in order

1. **The limit check reads the whole day** (X-25, N-1). The stops' detour time
   counts in the recomputed day, and a missing buffer makes the limit
   unverifiable rather than counting as zero.
   *Done when* a regression test fails each reproduced case on the old code.
2. **Worker results inside the run, the hook confined to it** (X-11, N-2).
   Proposed:
   - The path is `runs/<run>/workers/inbox/<worker>-plan-<N>.json`.
   - The hook anchors reads and writes to the project and to a run that is
     `in_progress`: a worker's Write does not pass `RunClosedError`.
   - `merge-research --result` and `validate-plan --worker-result` refuse an
     inbox path, so only `save-worker-result` takes a raw result in.
   - The raw file is kept and listed in `artifacts`, with no document row: the
     saved result is transformed, so it is the only record of what the worker
     wrote.
   - D-17 and D-91 are amended. research-worker.md, which today refuses a path
     inside a run, changes with them, as do the skill, run-layout.md and
     architecture.md. A minor version.
   - Existing `<run>-results/` directories stay readable by `run_stats.py`.

   *Done when* tests cover a write outside the run, into a closed run and
   through a symlink, and both refusals.
3. **An amendment accepts a self-quoting field** (X-02).
   *Done when* `spare_time_taken` amends with no `stated` key, under test.
4. **The rider's stated minutes stand** (X-20). D-55 says nothing adjusts
   them and D-85 says a fold keeps the longer length: D-85 is amended.
   *Done when* a replay of run 3 keeps Fort Ostróg's 10 min.
5. **The compact day carries its issues and daylight** (G-2).
   *Done when* a `propose-stages` response holds both, under test.
6. **The run keeps its dialogue** (owner, 2026-11-22: option a, a hook on
   `close-run`). A run holds tool calls and no conversation: in runs 1–3, 0 of
   the 17 planner messages the rider answered and 6 of the rider's 18
   multi-word messages were stored whole. The question behind X-19 and the
   challenge behind X-27 were in no file of their runs.
   - The hook reads the session's `transcript_path` and writes
     `dialogue.jsonl` into the run before it closes. It is harness
     configuration in `.claude/`, never `src/`. An abandoned session runs the
     same script by hand.
   - It starts from `scripts/export_dialogue.py` (experimental, owner,
     2026-11-22), which reproduces the backfill: it takes a closed run and writes
     beside it. Still to build: the write inside an open run, the abandoned
     session, finding the run, and the two record types below.
   - One row per text block, `{ts, role, text}`, `role` being `rider` or
     `planner`, verbatim, from the `/plan-trip` call (its arguments are the
     first rider row) to the close. A rider's record is a user record with
     `origin.kind` `human` and no `isMeta`: task notifications and worker
     hand-backs are user records too. Left out: tool calls and results,
     thinking, sidechains, system reminders and IDE context blocks.
   - The hook cannot read the run from the command's `--run`: all three
     recorded closes passed `$R`. It has to find the open run the session
     created, and refuse rather than guess between two.
   - To check when building: a rider message queued mid-turn and a tool
     rejection's feedback are stored as other record types. Runs 1–3 had
     neither.
   - A new `D-` entry, since a run then holds the rider's words whole, and a
     minor version. `runs/` stays untracked; a dialogue is scrubbed before it
     becomes a fixture (run 3's holds a contact address research found).
   - Runs 1–3 were backfilled on 2026-11-22 as `runs/<run>-dialogue.jsonl`,
     beside the closed runs, from transcripts that may expire about
     2026-12-21.

   *Done when* `tests/scripts/test_export_dialogue.py` also covers what is
   still to build, a driven run closes with its dialogue in `artifacts`, and
   the script is no longer marked experimental.
7. **The rider's turn** (X-15, X-27, X-28, X-29). The last saved plan is
   accepted before the close, a question about a proposal ends the turn, an
   open choice is offered before it is saved, and what does not depend on
   research is asked while the workers run.
   *Done when* a check over the dialogue and `events.jsonl` fails a close
   with no rider turn since the last `save-plan` (of the backfilled runs, run
   2 alone fails it), and each other new rule names its test or the `D-` entry
   that makes it judgement.
8. **Daylight is a hint** (X-19; owner, 2026-11-22: "daylight should be a
   hint for user to potentially adjust, as very specific preference only
   considered in prose").
   - The planner gives it as a hint the rider may adjust the plan by, from the
     computed figures: never from memory, never as a question or a choice of
     finish.
   - What the rider says about daylight stays prose, in their words
     (`notes`), and the agent weighs it. No finish time or other typed value
     is derived from it, and no check reads it.
   - This answers engineering.md § *Daylight*'s open question: a day need not
     end in daylight, and `validate-plan` does not re-check it. D-75 is
     amended, the skill follows, and that section is deleted.
   - Proposed, not decided: `finish_after_dusk` drops from warning to info,
     worded as the hint.

   *Done when* D-75 holds the rule, and a driven run in which the rider
   mentions dusk records their words, no finish time from them and no question
   about daylight.
9. **A meal line without minutes takes the meal's length** (X-09; owner,
   2026-11-22): `kind: meal` takes `rider.meal_minutes`, else A-12's 30.
   `kind: food` stays as it is. D-85 is amended.
   *Done when* both kinds are under test.
10. **A lock on a stop line** (X-10; owner, 2026-11-22). A lock identical to a
    stop line locks that stop and is read once; changing the line needs the
    release. D-55 and D-72 are amended.
    *Done when* one stop results and an unreleased edit is refused, under test.
11. **A lost settle is said at the proposal** (X-16; owner, 2026-11-22).
    `propose-stages` reports `settle_not_carried` per variant. D-89 is amended.
    *Done when* a replay of run 2 reports its three lost places before
    `select-variant`.
12. **Spare time reads the preferred finish** (X-17; owner, 2026-11-22). The
    deadline is the nearest the rider stated: `preferred_finish_time`,
    `max_finish_time`, or the start plus `max_day_duration_h`. D-68 and D-74
    are amended.
    *Done when* a replay of run 2 gives `ask` with 106 and 79 min at stages v6
    and v7, and run 1 still gives `suggest`.
13. **Quotes per stop line** (X-31; owner, 2026-11-22). Each `mandatory_stops`
    line has its own quotes, and code carries them across an amendment.
    Keying by the line's text is not enough: in runs 1–3 the amendments edited
    an existing line 10 times (6 extended, 4 rewritten), and each would have
    dropped that line's quotes, run 3's meal at v3 and v4 among them.
    Proposed shape: a list of quotes per line, and an amended line names the
    line it replaces, as a release names its lock, so code carries that list
    and appends the new words. D-42 and D-69 are amended; a minor version.
    It is last because recorded runs need converting to replay after it, and
    tasks 4, 11 and 12 replay them.
    *Done when* a replay of run 3's amendments keeps every earlier quote of
    the meal line byte for byte.

## What it deliberately leaves out

- Research quality (9b), the other tool gaps and the cost (9c).
- Whether a mark folds into a rider's stop just beyond A-18's window (X-28's
  second half): D-85's, not decided.

## Done when

The tasks above hold, and a driven run closes on a plan version the rider
accepted, every length the rider stated unchanged in it, with no worker file
beside the run.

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
| X-11 | Worker results are written outside the run, to `<run>-results/` (D-17, D-91, `.claude/hooks/worker-paths.py`). The directory outlives `close-run`, and neither the manifest nor a copy of the run carries it. | 1, 2, 3 | Seen again in runs 2 and 3. The proposed fix is task 2. |
| X-02 | The skill says `spare_time_taken` has "no `stated` key of its own". `save-request --amend` refuses one without it (`amend_change_unaccounted`). | 1 | The tool is wrong, reproduced 2026-11-22: `amend_record` does not read `SELF_QUOTING_FIELDS`, which the record's own review does. |
| X-20 | **A rider stop's minutes were replaced without asking.** The line "then also Dino in Zawonia" was read at 15 min. After the fold it became 20 min (the meal mark), then 22 min at `minutes_origin: effort` once the rest mark folded in too. The rider did not see that the stop had changed. | 2, 3 | D-85: the longer length wins. Related to X-09. Run 3: the rider's «Allocate 10min for Twierdza and Fort each» gave Fort Ostróg 18 min (`minutes_origin: effort`), because the 1-h rest mark folded into it. No issue was raised. The coordinator noticed and asked, and the rider kept 18, but the request line still says 10. |
| X-15 | **The run was closed on a version the rider had not seen.** The rider wrote "make 5min stops into 10min, and propose something at end of route. Other than that lock that plan in", then picked the Żabka over the proposal. The coordinator then built v3 (its own choice of Żabka, new times, Zawonia at 22 min) and validated, exported and closed it in one turn without asking. The owner's words: "why run was closed with changes I didn't approve?" | 2 | The skill's §10 asks for acceptance before closing; nothing checks it. Proposed, not decided: the last `save-plan` before `close-run` is shown and accepted again, and a test fails where `close-run` follows a `save-plan` with no rider turn between them. **Not repeated in run 3**: plan v2 was shown with its open question, and the run was closed on the rider's reply. X-27 is the same failure one step earlier. **Left out of slice 8c** (owner, 2026-11-21): not consolidation, and fixed with the other skill items here (X-15, X-27, X-28, X-29). |
| X-27 | **The coordinator answered the rider's challenge and went on in the same turn.** The rider asked «"Ride past everything else on the way" why this is a suggestion?». The coordinator answered, then saved v4 with its own pick and built and reported plan v1 before the rider could react (owner: "got answer but no option to react"). | 3 | A rider's question about a proposal ends the turn, with the options laid out. Neither the procedure nor the skill says so. The same shape as X-15, earlier in the run. **Left out of slice 8c** (owner, 2026-11-21): not consolidation, and fixed with the other skill items here (X-15, X-27, X-28, X-29). |
| X-28 | **The coordinator filled an open choice itself, and the proposal clustered the stops.** For «+20 for something interesting close» it picked Srebrna Góra village. With the 1-h rest break placed at Fort Ostróg (km 17.8), 1.7 km before the rider's fortress stop (km 19.6), the mark did not fold, being outside A-18's 15-min window. Plan v1 held three of four stops in km 17.8–22.8. The rider corrected it: «most stops are planned in first ~22km, this is not right». | 3 | A rider-visible pick is asked or offered, not taken. Whether a rule mark should fold into a rider stop just beyond its window is D-85's. |
| X-29 | **Nothing happens while research runs** (owner: "what can happen while waiting for research results?"). Run 3 spent a §5 round afterwards asking the tour length that research did not find, and the stop pattern question came only at §10. | 3 | Proposed: a §5 step "while the workers run", asking what does not depend on research: a fallback length for a visit no source may state, how the stops are spread over the day, and the choices the rider left open. |
| X-19 | **"Finish before dusk" has no field** (D-75 leaves a daylight rule undecided). The coordinator made it a worked-out `preferred_finish_time` of 16:32 from the computed civil dusk. The rider then said "I said soft 17:00 nothing about dusk, so ignore dusk", although their reply had read "soft 17:00, finish before dusk". The question had offered the two as alternatives. | 2, 3 | Traced 2026-11-22 in the three sessions: at §1 the coordinator raised the sun itself each time, from memory and before any tool had computed it, and no skill or procedure line asks it to. In runs 2 and 3 its question offered dusk as a finish and the reply became a limit. In run 3 it then argued from that limit against visits («almost no daylight left»). Run 3: «Before dusk, but not a hard requirement» took a request version of its own (v2), worked out to 16:36 from `stages-v1`'s civil dusk, which had to be read by script (G-2). Checked 2026-11-22: the derived field bounds the whole day (D-74), so run 3's plan v2 warned for the walk after arrival, which the rider had put «ok even after dusk»; its `finish_time` 15:47 was before dusk. `finish_after_dusk` (D-75) already reads the riding day alone. |
| X-09 | A rider's meal line with no minutes took 14 min of effort share and raised `stop_time_below_effort_floor` (the floor is 20). An empty `rider.meal_minutes` means A-12's 30 elsewhere. | 1 | D-85 / A-12: which one a rider-placed meal takes. Checked 2026-11-22: `MEAL_STOP_KINDS` holds `food` beside `meal`, so a default by that set would also give a snack line 30 min. |
| X-10 | The rider said "exactly lock that" of a proposed stop. A matching `locked_decisions` line would make §3.1 read the same stop twice, so the lock was held as the stop line's quoted reply. | 1, 2 | How a lock on a stop line is written. In run 2 the rider said "lock that plan in" of the whole plan. No lock was written; it was taken as acceptance (X-15). |
| X-16 | **A rider's stop absorbs the rule break beside it (D-85), and the place that break was settled to goes without a word.** In v2, three settled places (shelter km 19.5, bus stop km 48.0, Dwór w Siedlcu km 82.7) were dropped. In v1, the coordinator's §5 message offered Skarszyn and Kornów as break places, and in the same message proposed two visits whose lines moved those breaks out of reach. Only `save-plan`'s `settle_not_carried` reports it, 6 times over the run. The rider was told afterwards. | 2 | Recorded as a lesson in the run's notes. `propose-stages` could name the settles a new line makes unreachable before the rider is asked. |
| X-17 | **`spare_time` was empty in every proposal**, although v2 and v3 ended 1 h 46 min and 1 h 19 min before the rider's soft 17:00 (`preferred_finish_time`). So the D-68 question was never asked; the coordinator offered the room in prose. | 2, 3 | Checked 2026-11-22: D-68 and `stages.spare_time` read only `max_finish_time` and `max_day_duration_h`. Run 3: empty in all five proposals, with a soft 16:36 from request v2 on: the day ended at 14:58, 15:10 and 15:43 (98, 86 and 53 min of room), then at 16:47, past it. |
| X-31 | **`stated.mandatory_stops` is one string for every line.** With five lines, each with its question and reply, the quotes are joined by `\|` in one string, which cannot be read back per line. | 3 | Related to G-5: a line could be keyed by index. Checked 2026-11-22: an amendment to any line drops the whole quote (`amend_record`), so the coordinator writes all of it again. In run 3 the meal's unchanged quote lost «(project default 30 min)» at v3 and two of its three offered options at v4, and v5 still holds the dropped village's pick. |
| N-1 | `hard_limits_respected` reads a missing `buffer_h` as zero (`_stored_float`, `default=0.0`). | check of 2026-11-22 | Reproduced on run 3's plan v2: with the buffer removed, a 16:15 maximum passes on a day ending 16:47. Whether `save-plan` can write such a plan is not checked. |
| N-2 | The workers' path hook is not confined to the project or the run: `fnmatch`'s `*` crosses `/`. | check of 2026-11-22 | The sights worker's hook allows a write to `/tmp/any-results/research-sights-x.json` and to another run's results, and a read of another run's brief. The hook knows the worker and not its run, so two open runs would still share access after task 2. |

### Tool gap

| Gap | Calls, KB (run 1) | Run 2 | Run 3 | Why kept |
|---|---|---|---|---|
| G-2 Per-day issues (`stop_time_below_effort_floor`, `break_absorbed_by_rider_stop`) are only in `stages-v*.json`, not in `propose-stages`' response | 2, 4.9 | 1, 4.1. `stages-v1.json` was opened for `schedule.daylight` (the response's days carry `sunset` only, not sunrise or civil dusk), for `spare_time` and for the issues | 1, grep of `stages-v1.json` for `daylight`, to derive the «before dusk» finish (X-19) | Correctness: a §4.1 question is missed unless the coordinator goes looking for it. |
