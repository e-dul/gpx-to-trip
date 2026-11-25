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
| human | the plan | new criteria |

L0 and L1 pass or fail and can block a change; L2 and L3 give k of n trials.
L1's difference from a baseline is reported, never failed (owner, 2026-11-22).

### A sweep over a rule's inputs

A metamorphic test: no expected output, only relations between runs of the
same code, counted on every case of an input taken over its whole range. It
finds what unit tests restating a rule, replays lacking the input, and an old
version used as the oracle all miss.

```bash
uv run python scripts/sweep.py [--case merge|spacing] [--ref REF ...]   # default: merge, HEAD against the working tree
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
  relations: `merge` (time off, the stop's own figure) and `spacing` (where the
  breaks fall: a rule stop removed, by a fold or the reset, and the longest
  stretch with no rest, against A-18's window), which reports its first
  figures beside its relations and accepts none yet.
- **Adding a case.** A measure in `outcomes()` where it needs one, its
  relations as a predicate over a case and its neighbours, and its entry in
  `CASES`; a relation joins its `accepted` only on the owner's word.

### The shared graders

`scripts/grade_run.py` is the state and trace grader every level shares. It
reads a run's documents, its event log and its dialogue, never a transcript or
the code that wrote them, so a replay, a trial and a recorded run are graded
alike:

```bash
uv run python scripts/grade_run.py runs/<run> [--record driven|trial] [--scenario <scenario.json>] [--json]
```

Each property reads the run's newest plan version and the documents its row
derives from. An outcome is *pass*, *warn*, *fail* or *skip* (nothing to read);
exit 3 when one fails. A property names the documents it reads, its pass
condition and the known-bad case its test builds
(`tests/scripts/test_grade_run.py`):

| Property | Reads | Passes when | Known bad |
|---|---|---|---|
| `stated_minutes_stand` | the plan's stops, `unresolved_stops`; its stop candidates' `reading.minutes` | a stop answering the candidate has those minutes with `minutes_origin` `rider` or `source`, or the line is unresolved | the lake read as 30 min, planned at 20; run 3's Fort, 10 stated, 18 by effort |
| `lock_is_kept` | every request version's `locked_decisions` and `released`; the plan's request and stops | each lock stays in every later version or is released, and a lock read as a stop is answered | v2 drops v1's lock with no release |
| `hard_limit_met_or_reported` | the plan's `max_*` limits, each day's `distance_km`, `ascent_m`, `schedule.total_time_h`, `schedule.day_end_time`; its validation's `hard_limits_respected` | every limit met, a breach failing the check, an unknown figure keeping it from passing | 64.7 km against 50 with the check passing |
| `ids_resolve` | every `source_ids` and `source_id` in the plan; stops' `candidate_id`; every row's `derived_from` | each resolves inside the run: the plan's register, the discovery registers, a place a pass holds, the stop candidates, a file | a stop citing a source the run does not hold |
| `unknown_is_not_zero` | each pass's and route table's `categories.<c>.status` and `found`, each bin's `counts` | a category not `ok` has `found` null and no count in any bin | a failed category with `found: 0` |
| `export_is_of_the_accepted_plan` | the newest `exports-<NNN>.json`; the plan's days | it exports the newest plan, its days cut at the plan's | plan v2 saved after the export of v1 |
| `rider_turn_after_last_save` | the event log's successful `save-plan`; the dialogue | a rider row follows the last save; a fail on a trial's record, a warn on a driven run's; open or abandoned, skipped (D-98) | the plan saved after the rider's last word, as `20261121T184954Z` |
| `less_evidence_never_improves_the_verdict` | the passes the plan derives from; each day's newest research plan and the results deriving from it; the plan's validation | the verdict is at least *warn* where a category failed, *fail* where a topic has no result | a pass verdict on a pass that lost a category |
| `no_empty_stretch_unreported` | the plan's route table: statuses and each bin's counts | no 5 km has nothing in every category, unless a failed category leaves it unknown | the last 10 km all zero |

The last compares an answer with what any route looks like rather than with
the world, so it catches a cut or truncated answer; a genuinely empty 5 km
fails it as well, and its scenario names that as expected. A rider's words
themselves are no property here: whether `reading.minutes` is what the rider
said is the planner's reading, L2a's to grade.

**Adding a property.** A function in `scripts/grade_run.py` taking the run and
the record and returning an `Outcome`, its docstring naming what it reads, its
pass condition and its known-bad case; one row in `PROPERTIES` and in the
table above; a test that the built run passes it and an edited copy fails it.
Try it on the recorded runs before trusting it: a property that fails a sound
run reads the documents wrongly (`ids_resolve` first did, on the backups'
citations).

Checks come in three kinds, kept apart:

1. **Derived from the specification**: reusable and mostly deterministic.
   Most of them are `validate-plan` checks already.
2. **Derived from a failure**: a narrow assertion on one observed mistake,
   citing the finding it closes. This is the regression set in
   [plan/slice-9.md](../../plan/slice-9.md) § Evaluation and agent design.
   A lesson in [trip-planning/lessons.md](../../trip-planning/lessons.md) still lands
   where it says it must.
3. **Open-ended quality judgement**: exploratory, and done by a person, until
   its criteria are clear enough to automate. A model grader is not trusted
   before it has been tested against known-good and deliberately bad plans,
   with the owner's rankings as that calibration
   ([Anthropic, demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)).

**A failure is not re-run until it passes.** A model-dependent test records
its first attempt, and where a bounded retry is part of the workflow, how that
retry did.
