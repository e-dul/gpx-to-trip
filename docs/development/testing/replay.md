# Testing: replaying a recorded run, offline

Replaying a recorded run's commands, offline: L1, as a regression and in its
manual form. A section of the [testing approach](index.md), cited by its
number.

## 6. Replaying a recorded run, offline

A recorded run's commands are run again, with no skill, worker or network: the
cheapest evidence between a unit test and a rider run.

### The workflow regression (L1)

A scenario in `tests/fixtures/scenarios/` is a recorded run's commands, each
step's input beside it, and the recordings its requests are answered from
(D-100). `uv run pytest` replays every one (`tests/scenarios/`), and one runs
alone with its report:

```bash
uv run python scripts/testing/replay_scenario.py tests/fixtures/scenarios/<id> [--baseline] [--against runs/<run>]
```

- **Whose clock.** The steps run on the recording's: the wall clock moved to
  the scenario's `source.run_id` stamp, ticking from there
  (`replay_scenario.recorded_start`, `time-machine`), so a value the run
  wrote by its own day, a worker's date-only `retrieved_at` checked against
  the brief's day and the save's (D-96), reads as it did then on any later
  day. `perf_counter` and `monotonic` stay the machine's: the durations
  reported and the fetch pacing are real. A scenario with no `run_id`
  replays on today's clock.
- **What fails.** A step whose status is not the recorded one (a step marked
  `projection_refused`, refused in the run for its `--field` alone, which the
  script drops, fails only if refused), a step that
  breaks its authored expectation (`must`: codes it returns or not, a value its
  data holds, the decision it cites), any property of § 4, and, in a recorded
  run's own script (no `base`, no `faults`), a probe of its track (§ 13) the
  replayed pass misses. A failure means
  the tools no longer compose as the run had them: read the step's message
  first.
- **What is reported.** The difference from the scenario's `baseline.json`,
  figures only: what a change moved, never failed (owner, 2026-11-22).
  `--write-baseline` replaces it, a reviewed change (§ 8). At the end of the
  session, the slowest commands over every replay and dry run: each command's
  total `duration_ms`, its share and its longest call with the scenario that
  made it. Every one is a command a planning run calls, answered offline, so
  it is the code's own time; it fails nothing, and is where a bottleneck shows
  first (`find-places-along-route` was 77% on 2026-11-26). Read the figures
  from a serial run (`uv run pytest -n 0`): under the default parallel run
  they carry the workers' load, about twice as long.
- **Worked example.** Undoing the rule that a rider's stated minutes stand
  makes route 1's request v2 propose no variant within the 16:40 finish: steps
  41, 42 and 49 fail on route 1's own recorded input.
- **Adding a case.** From a run: `uv run python scripts/testing/extract_scenario.py
  runs/<run> --out tests/fixtures/scenarios/<id> --recordings
  tests/fixtures/recordings/<route>`, the recordings first made by
  `scripts/testing/record_responses.py` (D-100), then `--against runs/<run>` until every
  difference is explained, then `--write-baseline`. Copy a run with its file
  times (`cp -a`): a file written after the call that read it is a refused
  attempt, left out. A path the run named from another checkout (a trial
  worktree) is written as the relative path another call named it by. An authored case is a
  `script.json` whose `base` names another's: its steps run after the base's,
  each with the status and `must` its rule gives, and its own inputs beside it.
  A fault is a step's `faults`: a recording's name or a pattern of names
  (`overpass-*`) to the attempts it serves for that call alone, built from its
  own answer (`answer`, `empty`, `remark`, `broken`) or written as an attempt
  is (`{"status": 504}`, `{"error": "timed out"}`); the scenarios
  `route-1-discovery-faults`, `route-1-research-faults` and
  `route-1-nothing-retrieved` hold one case per kind of incomplete data.
  The owner approves a fixture holding their words before its first commit.
- **Variants.** For a fault no recorded input holds, `scripts/testing/derive_variants.py`
  derives route 1's track along one axis each, the same every time, and an
  authored scenario replays it (`route-1-elevation-missing`,
  `route-1-sparse-points`, `route-1-two-stops-one-place`); `--check` fails on
  a committed variant the script would not derive.

### Two versions

For a change that must alter no output, such as a faster algorithm, or one
whose every difference is named before it is run, every scenario is replayed
under a commit's version and under the working tree's, each in its own
process and several at a time, and every document and every step's response
compared:

```bash
uv run python scripts/testing/replay_versions.py [--ref <commit>] [--scenario <id> ...] [--expect '[<doc>::]<line>' ...] [--read-through <kind>=<module>:<class> ...] [--full] [--repeat N]   # default: HEAD against the working tree
```

- **A version is its package and its fixtures.** `--ref`'s `src/`,
  `tests/fixtures/` and `example/` are extracted together, so a change that
  converts a fixture with the code replays each side on the inputs it reads;
  the harness is the working tree's. A scenario the ref does not hold is
  reported as new.
- **What fails.** Exit 3 where a document differs beyond the expected, one
  version holds a document the other does not, or a version's replay does
  not hold. JSON documents are compared as `--against` compares them, times,
  the seconds a message says its call took, ids and the run's own paths
  normalised; `.md` documents (the report, a
  prefetched page's text) as a text diff normalised the same way. Each
  step's whole response is kept beside the run
  (`responses/<seq>-<command>.json`) and compared the same way, step by
  step, so what a command answers and no document holds (`fit-stops`, the
  `query-*` commands, a response field beside a document) shows too; each
  side's root and work folder are normalised with the run's name, and a
  package before 0.53.0, which prints its short view, has its responses
  left uncompared. Two replays of one version differ in none, so a
  difference is the change's. A response's figure that counts a file naming
  a path (a brief's `bytes`) depends on that path's length, the same on both
  sides here (`a/w0`, `b/w0`).
- **Expected differences.** `--expect` is a pattern over a difference's line
  as the report prints it (`*/day_part: added`), optionally narrowed to
  documents (`validation/*::*/checks: 22 items, now 23`) or to a command's
  responses (`responses/*-fit-stops::*`); what it matches is
  counted and left out, and a pattern that matched nothing is named.
  `--read-through` reads both sides' documents of a kind through the working
  tree's model first, for a stored shape the change renamed
  (`request-record=gpx_to_trip.models.request_record:RequestRecord`); a
  document the model refuses shows as `<unreadable>`.
- **What it shows that the regression does not.** A property passes and
  `baseline.json` holds plan figures only, so a fault that moves a place by a
  track point passes both: seeded on 2026-11-26 (one place in 20 on the next
  point), it passed every property and route 1's baseline, and moved 21 to 23
  documents per scenario here.
- **What is reported.** One table over all scenarios: a row each key that
  changed, with the kinds of document it is in, its lines, its scenarios and an
  example. Then per scenario how many documents and responses differ, and with
  `--full` where (a text document's changed lines by number); where a version
  did not hold, its first failing step: the command, the status recorded and
  the one returned, and the message; per pattern the lines it left out.
- **Time** is reported with `--repeat N` alone, which replays one after
  another, since times under load mislead: per command the time in each
  version, and each version's whole replay, its process's wall and CPU time.
  Each version is replayed N times, alternating and swapping which goes first
  each round; the figures are the medians, the whole replay's with its range,
  and the documents compared are the first round's. One round is noise for a
  small change: the machine's clock drifts under its power limit by more than
  a 5% gain. On 2026-12-16 the
  day records built only when read (`DaySchedules`) showed `propose-stages`
  15.9 s against 16.2 s in one pass, and 9.2 s against 8.4 s as the median of
  three over `multi-day` and `route-1`.
- **When it is run.** By hand, before a change that must alter nothing, or alter
  only what it names, is accepted; about a minute, six replays at a time. And at
  a slice's close, once, with `--ref` the previous slice's closing commit and
  every task's patterns (owner, 2026-12-29): a difference no task claimed fails
  the close, and a pattern that matched nothing is a claim not shown. A task's
  own replay holds only for that task, and slices 8e and 11a passed theirs with
  faults in them. Checked on slice 10's own cases (2026-12-15): 0.61.5 against
  0.61.4 with `--expect '*/day_part: added'` left the 3174 keys out and showed
  only the new dusk info; 0.61.1 against 0.61.0, each on its own fixtures and
  both the request records and the plans read through, differs in no document.
  `tests/scripts/test_replay_versions.py` tests its parts on one replay.

### The dry run (L1, draft)

A scenario replays what a run did; a dry run makes up the decisions a run
would take, the same way each time, so a track or a shape of request no
scenario holds goes through every command before a rider does, and the figures
fitted to the recorded routes are read on one they were not fitted to. A file
in `tests/fixtures/dry-runs/` names a track, a request, where discovery is
answered from and its cases: each case is the request with a patch, the
readings of its stop lines and a research order. `uv run pytest` runs every one
(`tests/scenarios/test_dry_runs.py`), and one runs alone with its report:

```bash
uv run python scripts/testing/dry_run.py tests/fixtures/dry-runs/<id>.json [--case ID] [--json]
```

- **What it decides for the run.** The request file is the rider's words, every
  field stated; the first variant that meets every hard limit; nothing
  adjusted and no stop priced but where the case's `adjust` and `fit` say
  (below); each research topic the ranking's first three candidates, each
  worker an empty result naming its brief, one retrieval spent; one assumption in the plan saying
  all this. A refusal stops the case, except in research, which the plan goes
  on without.
- **What is reported.** Per case, each figure's value and whether the run
  exercised it: the chunks per category against `DEFAULT_QUERY_BUDGET`, the
  gap warnings, the ascent at 0, 1 and 3 m, the point gaps, the bins, the day
  counts and splits offered, every split that meets the hard limits against
  the variants that do, the windows, the buffer read, whether a weight chose a
  break's place over a nearer one, the breaks and meals, the research
  allocations. Whether a figure *held* is the owner's. Over every case, the
  *gaps*: each warning or refusal by command and code, with the first case and
  input that drew it; a gap the script's own inputs cause is listed in the
  file's `by_the_script` and reported apart. The shared graders (§ 4) run on
  each plan.
- **What fails.** A figure the file's `judged` names that no longer agrees with
  the value a route's earlier judgement recorded (exit 3), and in the suite a
  case that does not reach its report or a property that fails. A fault the
  dry run found and no slice has fixed is a strict expected failure naming its
  id: it passes the day the fix lands, and then fails until the marker goes.
- **Discovery.** From `recordings` (D-100); from `synthetic` places, one per
  tag group every so many km, served as recordings of the queries the command
  itself sends, so its retry and parsing run; or `--live --keep DIR` for a new
  route: the first case queries the endpoint with the cache off and its
  answers are kept as recordings (`scripts/testing/record_responses.py`), which the
  other cases read, and the file then names them: live once (`network`).
- **Worked example.** `multi-day.json` drives `example/multi-day.gpx` over
  synthetic places: two 90-minute stops and 6.5 h days leave 3 splits that meet
  every limit (one ends days at km 42 and 106), and `propose-stages` offers no
  variant that does (slice 10's MD-1).
- **Adding a case.** A case in an existing file: its `id`, a `request` patch (a
  null removes a key), `readings` for any stop line, `research` if it is the
  order under test, `"checklist": "shown"` to name every stop back in the
  plan's checklist as the day view shows it, `adjust` for an
  `adjust-variant` after `select-variant` (a break by `day` and `break`
  index, moved `by_km` or settled at `query-break`'s first place, or a
  `break_id` sent as written), `prose` for `save-report --prose` (the
  agent's sections, written for the saved plan's version), `fit` for a
  `fit-stops` per entry (a stop on
  `day` at its `start` or `end` kilometre or its `break`'s mark), neither
  stopping the case and a command that raises recorded as a `crash` step,
  `look_up` for a `look-up-place` per entry over synthetic places (a `name` at
  `at_km`, an `article`'s page id or a map object's `tags`, D-123),
  and `observe` saying what it looks for; then a test in
  `tests/scenarios/test_dry_runs.py` asserting the sound behaviour. A new route:
  a file whose discovery is first `--live --keep tests/fixtures/recordings/<route>`,
  the recordings scrubbed and reviewed as § 8 says, then named in `recordings`.

### The manual form

On a copy of a run, for what no scenario holds. Use it at a slice's close
whose change a recorded run shows and no scenario does.

The method:

1. **Copy the run to the scratchpad, reopened**
   (`uv run python scripts/testing/open_copy.py runs/<id> <scratch>`): a call
   naming a run whose status is not `in_progress` is refused before it runs, a
   read as a write (D-47). The original is never written to.
2. **Go back to before a call**, to run it again or with a changed draft:
   `--before <seq>`, the call's number in `events.jsonl`. A command reads the
   newest document of a kind, so on a whole copy the run's later ones would
   answer it. The copy then holds the rows, files and events from before the
   call; its notes, drafts and workers' inbox stay as at the run's end. The
   tool prints the setting that turns the network off. A run from before
   `documents.jsonl` (0.96.0) is refused.
3. **Re-run the deterministic commands on the copy** from the repository, so
   the request's track resolves, with `uv run gpx-to-trip <command> --run
   <copy>` and the flags `events.jsonl` recorded. A run before 1.2.0 may hold a
   buffer flag, `--buffer-minutes`, or `--buffer-h` in hours before 0.39.0:
   save it in the copy's request instead, `limits.buffer_minutes` under
   `assumed` (D-74). Each writes a new
   revision, so before and after sit side by side.
4. **Read a library function's outcome without writing it** where a command
   would also record: a scratch script loads the run's documents, calls the
   function and prints each outcome. Over every recorded run it reads them with
   `gpx_to_trip_tools.recorded_runs`, each through today's model or with the
   reason it does not read; `uv run python scripts/measure/recorded_runs.py`
   counts both per kind, and `--rankings` shows each day's first sights and
   clusters as recorded and as today's code orders them.
5. **Run discovery from recordings** (D-100): make them from the run
   (`uv run python scripts/testing/record_responses.py runs/<id> --out <scratch>/rec`)
   and set `GPX_TO_TRIP_RECORDINGS=<scratch>/rec` for the call; a query they
   do not hold is `recording_missing` and nothing is sent. It runs in a fresh
   `new-run --runs-dir <scratch>/replay/runs`, with the recorded request record
   written in through `open_run(...).write_revision("request-record", ...,
   directory="input")`.
6. **Report a before/after table per task**, and copy the figures a decision
   rests on into the slice file or the `D-` entry, because the scratch copy is
   not kept.

**What it cannot replay:**

- anything that reads the web: the research workers and the agent's own
  lookups;
- discovery that sends a query the run did not: a changed track, radius or
  chunking builds other query text, which its recordings do not hold
  (`recording_missing`), and recordings for it are authored or re-recorded;
- a run from another compatibility line (D-48): from 0.23.0, any run recorded
  before it, the request record's predecessors included;
- a command whose inputs the change itself altered upstream, until the
  upstream command is replayed first.

**Against the previous commit** (slice 8c 3.1 d, five times): the same calls
on two scratch copies of the run, one with the previous commit's code from a
`git worktree` on `PYTHONPATH`, one with the working tree, then the responses
and every document written compared with clock figures normalised. A
refactor is then shown to change nothing, call by call. The prefetch replays
from the run's recorded raw responses served back for their URLs, and a
command blocked by a stale document replays from a fresh one written by the
command before it (`propose-stages` before `select-variant`).

Nor does a replay judge the plan. It shows the change working on real data,
not that the result is good.
