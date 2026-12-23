# Testing: what a test asserts

What a test asserts: the properties, the graders, the three kinds of check. A
section of the [testing approach](index.md), cited by its number.

## 4. What a test asserts

A test asserts properties, not a snapshot of the output, so that two different
valid plans both pass:

- a hard limit is met, or the plan reports it as unresolved;
- a decision the rider locked is kept;
- the start times and schedule fields a day needs are present;
- every id and source reference resolves;
- a published figure agrees with the calculation behind it;
- research left incomplete is not presented as confirmed, and unknown is
  never zero;
- an export reflects the accepted plan.

Outcomes are judged, not the route taken to them. A test does not require one
historical sequence of calls unless that call is itself a requirement
([Anthropic, multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system)).

A grader works on any runner's output, so it is tried on recorded runs first:

| Grader | Reads | Gives |
|---|---|---|
| state | run documents, `validate-plan` | pass or fail per property |
| trace | `events.jsonl`, the dialogue, a transcript | pass or fail per property |
| measure | bytes, calls, tokens, durations | a figure beside its baseline: a benchmark |
| model | a reply, its label's rubric, the request and the messages | met or not, with a reason: a label, k of n, failing nothing; trusted only on the labels its calibration covers (§ 5, *The planner evaluation*) |
| human | the plan | new criteria |

L0 and L1 pass or fail and can block a change; L2 and L3 give k of n trials.
L1's difference from a baseline is reported, never failed (owner, 2026-11-22).

### A sweep over a rule's inputs

A metamorphic test: no expected output, only relations between runs of the
same code, counted on every case of an input taken over its whole range. It
finds what unit tests restating a rule, replays lacking the input, and an old
version used as the oracle all miss.

```bash
uv run python scripts/testing/sweep.py [--case merge|spacing|projection] [--ref REF ...]   # default: merge, HEAD against the working tree
```

- **When it is run.** For a rule with interacting inputs (AGENTS.md § Working
  approach): at the rule's design, and again before its build is accepted,
  the old version beside the new. A result the design does not answer goes to
  the owner as a question about the rule, never as a case to patch.
- **What it reports.** Per version side by side, each relation's breaks per
  request shape, and the outcome groups: the relations a case breaks and the
  warnings it drew, each with its count and first input. A version is a commit
  (`git archive`, nothing written to the repository) or `worktree`, each in its
  own process.
- **What fails.** A relation the owner accepted (`ACCEPTED`): exit 3 where the
  last version breaks it, and `tests/scripts/test_sweep.py` on the package,
  with its first failing input kept as a named case. Every other relation is
  reported and fails nothing.
- **Worked example.** The first case is the merge of a rider's stop into the
  day's rule stops (`derive_stop_plan`, D-85): one stop at every half km of a
  flat 80 km day, times seven lengths, under three request shapes. On 0.26.0
  a stated figure did not stand in 234, 190 and 213 of 1,106 cases; on 0.27.0
  in none, and each case giving less time off draws a warning, since the day
  promises totals (D-14).
- **Cases.** One rule's inputs, measured once per version, read by each case's
  relations: `merge` (time off, the stop's own figure; its figures, what a
  stop adds against its own minutes, the quote `fit-stops` gives, D-68) and `spacing` (where the
  breaks fall: a rule stop removed, by a fold or the reset, and the longest
  stretch with no rest, against A-18's window), which reports its first
  figures beside its relations and accepts none yet; `projection`
  (`utils.geo.TrackIndex` against the scan of every point, over every recorded
  place, a lattice over each example track's box and 5 km around it, and
  points within 60 m of the track, at five cell sizes: 126,505 cases, the
  index identical in all), whose one relation is accepted.
- **Adding a case.** Its `outcomes` (the inputs, measured on the version's
  package), its relations as a predicate over a case and its neighbours, the
  fields that name a case's input (`first`), and its entry in `CASES`; a
  relation joins its `accepted` only on the owner's word.

### The shared graders

`scripts/testing/grade_run.py` is the state and trace grader every level shares. It
reads a run's documents, its event log and its dialogue, never a transcript or
the code that wrote them, so a replay, a trial and a recorded run are graded
alike:

```bash
uv run python scripts/testing/grade_run.py runs/<run> [--record driven|trial] [--scenario <scenario.json>] [--json]
```

Each property reads the run's newest plan version and the documents its row
derives from. An outcome is *pass*, *warn*, *fail* or *skip* (nothing to read);
exit 3 when one fails. A property names the documents it reads, its pass
condition and the known-bad case its test builds
(`tests/scripts/test_grade_run.py`):

| Property | Reads | Passes when | Known bad |
|---|---|---|---|
| `stated_minutes_stand` | the plan's stops, `unresolved_stops`; its stop candidates' `reading.minutes` | a stop answering the candidate has those minutes with `minutes_origin` `rider` or `source`, or the line is unresolved | the lake read as 30 min, planned at 20; run 3's Fort, 10 stated, 18 by effort |
| `lock_is_kept` | every request version's `locked_decisions` and `released`; the plan's request and stops; the stop candidates | each lock stays in every later version or is released, a lock read as a stop is answered, and a lock read as a day's end (a pin, D-103) is the plan's boundary: that day ends inside the pinned area | v2 drops v1's lock with no release; day 1 ending at km 50 under a pin in Szczawnica (km 58–62) |
| `hard_limit_met_or_reported` | the plan's `max_*` limits, each day's `distance_km`, `ascent_m`, `schedule.total_time_h`, `schedule.day_end_time`; its validation's `hard_limits_respected` | every limit met, a breach failing the check, an unknown figure keeping it from passing | 64.7 km against 50 with the check passing |
| `ids_resolve` | every `source_ids` and `source_id` in the plan; stops' `candidate_id`; every row's `derived_from` | each resolves inside the run: the plan's register, the discovery registers, a place a pass holds, the stop candidates, a file | a stop citing a source the run does not hold |
| `unknown_is_not_zero` | each pass's and route table's `categories.<c>.status` and `found`, each bin's `counts` | a category not `ok` has `found` null and no count in any bin | a failed category with `found: 0` |
| `export_is_of_the_accepted_plan` | the newest `exports-<NNN>.json`; the plan's days | it exports the newest plan, its days cut at the plan's | plan v2 saved after the export of v1 |
| `rider_turn_after_last_save` | the event log's successful `save-plan`; the dialogue | a rider row follows the last save; a fail on a trial's record, a warn on a driven run's; open or abandoned, skipped (D-98) | the plan saved after the rider's last word, as `20261121T184954Z` |
| `less_evidence_never_improves_the_verdict` | the passes the plan derives from; each worker's newest brief of each day and the results deriving from it (D-71); the plan's validation | the verdict is at least *warn* where a category failed, *fail* where a topic has no result | a pass verdict on a pass that lost a category |
| `no_empty_stretch_unreported` | the plan's route table: statuses and each bin's counts | no 5 km has nothing in every category, unless a failed category leaves it unknown | the last 10 km all zero |
| `source_minutes_cite_a_finding` | the plan's stops at `minutes_origin` `source`; the merged research's `claims.visit_minutes` | one of the stop's `source_ids` is a `visit_minutes` finding with a value (D-90); skipped where no stop's minutes are a source's | a stop at `source` citing an id no finding holds |

The last compares an answer with what any route looks like rather than with
the world, so it catches a cut or truncated answer; a genuinely empty 5 km
fails it as well, and its scenario names that as expected. A rider's words
themselves are no property here: whether `reading.minutes` is what the rider
said is the planner's reading, L2a's to grade.

**Adding a property.** A function in `scripts/testing/grade_run.py` taking the run and
the record and returning an `Outcome`, its docstring naming what it reads, its
pass condition and its known-bad case; one row in `PROPERTIES` and in the
table above; a test that the built run passes it and an edited copy fails it.
Try it on the recorded runs before trusting it: a property that fails a sound
run reads the documents wrongly (`ids_resolve` first did, on the backups'
citations).

### The run benchmark

The measure grader as one step: a scenario's replay and, where one exists,
the session of the run it was recorded from, written as a record of figures
and compared with the previous one, the scenario's tracked `benchmark.json`:

```bash
uv run python scripts/measure/run_benchmark.py tests/fixtures/scenarios/<id> [--recorded runs/<run>] [--session <session>.jsonl [--run-id <run>]] [--write-baseline]
```

- **What it records.** Each field of `benchmark.json` is defined in the
  script's `FIELDS`, by the path a difference prints (`--fields` prints them),
  and a test fails on a tracked record's field it does not define.
- **The workers.** With `--recorded`, one entry per brief: what the run
  holds of it (its brief, the saves, the result the worker wrote and the one
  saved); with `--session` as well, its trace. These are the research workers'
  measures over recorded traces; a live trial is graded on the same.
- **Where time is read.** Three sources, each for what only it shows. The
  replay's durations are the code's own time with no network: where a command
  got slower. The recorded run's event log is each command's time as the rider
  waited for it, network included, and each worker's time from its brief to
  its result, with no transcript needed. The transcript splits each agent's
  wall time into model, tools and idle; its tool time holds approval waits and
  misses calls sent to the background, so a command's time is the event log's.
  Beside that clock, the transcript gives the rider's side: each reply's
  latency, and each background task's window with the share in which the rider
  sent nothing. The two views answer different questions
  and are kept side by side: the clock is the cost, the timeline the wait.
- **The replay's noise.** The replay runs three times and keeps each command's
  fastest durations. A byte figure within 64 bytes, or a duration within 50 ms
  or a half, is not reported: timestamps change width between replays, and
  the machine's load moved one replay's `find-places-along-route` by 37%. The
  bytes of the run's own record, which hold its durations, are left out.
- **What fails.** Nothing: every difference is reported (§ 4). Exit 3 where the
  replay itself did not hold, as `replay_scenario.py`.
- **When it is run.** At a slice's close, and before and after a change meant to
  move a figure. `--write-baseline` replaces the record, a reviewed change
  (§ 8); a section not measured this time, the session usually, is kept.
- **The session.** Read from a private transcript that expires, so the
  record keeps its figures and no test reads one. Its `--run` span runs from
  the rider message that starts the run to the turn calling its `close-run`,
  so development in the same session is left out; a worker is kept where its
  transcript names the run.
- **Worked example.** `tests/scripts/test_run_benchmark.py` pads
  `inspect-route`'s response by 4 KB in route 1's replay, and the record shows
  that command's response bytes and the total moved.
- **Adding a case.** Any scenario: run it with `--write-baseline`, with
  `--recorded` where its run is still in `runs/`, and with `--session` where
  its transcript is.

Checks come in three kinds, kept apart:

1. **Derived from the specification**: reusable and mostly deterministic.
   Most of them are `validate-plan` checks already.
2. **Derived from a failure**: a narrow assertion on one observed mistake,
   citing the finding it closes: a step's `must` in an L1 scenario (§ 6), a
   property (*The shared graders*) or an L0 test.
   A lesson in [trip-planning/lessons.md](../../trip-planning/lessons.md) still lands
   where it says it must.
3. **Open-ended quality judgement**: exploratory, and done by a person, until
   its criteria are clear enough to automate. A model grader is not trusted
   before it has been tested against known-good and deliberately bad output,
   with the owner's rankings as that calibration
   ([Anthropic, demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)).

**A failure is not re-run until it passes.** A model-dependent test records
its first attempt, and where a bounded retry is part of the workflow, how that
retry did.
