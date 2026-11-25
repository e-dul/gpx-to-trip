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
uv run python scripts/replay_scenario.py tests/fixtures/scenarios/<id> [--baseline] [--against runs/<run>]
```

- **What fails.** A step whose status is not the recorded one, a step that
  breaks its authored expectation (`must`: codes it returns or not, a value its
  data holds, the decision it cites), and any property of § 4. A failure means
  the tools no longer compose as the run had them: read the step's message
  first.
- **What is reported.** The difference from the scenario's `baseline.json`,
  figures only: what a change moved, never failed (owner, 2026-11-22).
  `--write-baseline` replaces it, a reviewed change (§ 8).
- **Worked example.** Undoing the rule that a rider's stated minutes stand
  makes route 1's request v2 propose no variant within the 16:40 finish: steps
  41, 42 and 49 fail on route 1's own recorded input.
- **Adding a case.** From a run: `uv run python scripts/extract_scenario.py
  runs/<run> --out tests/fixtures/scenarios/<id> --recordings
  tests/fixtures/recordings/<route>`, the recordings first made by
  `scripts/record_responses.py` (D-100), then `--against runs/<run>` until every
  difference is explained, then `--write-baseline`. An authored case is a
  `script.json` whose `base` names another's: its steps run after the base's,
  each with the status and `must` its rule gives, and its own inputs beside it.
  A fault is a step's `faults`: a recording's name or a pattern of names
  (`overpass-*`) to the attempts it serves for that call alone, built from its
  own answer (`answer`, `empty`, `remark`, `broken`) or written as an attempt
  is (`{"status": 504}`, `{"error": "timed out"}`); the scenarios
  `route-1-discovery-faults`, `route-1-research-faults` and
  `route-1-nothing-retrieved` hold one case per kind of incomplete data.
  The owner approves a fixture holding their words before its first commit.

### The manual form

On a copy of a run, for what no scenario holds. Use it at a slice's close
whose change a recorded run shows and no scenario does.

The method:

1. **Copy the run to the scratchpad** (`cp -r runs/<id> <scratch>/replay/run`).
   The original is never written to.
2. **Reopen the copy.** A call naming a run whose status is not
   `in_progress` is refused before it runs, a read as a write (D-47,
   `Run.refuse_if_closed` in src/gpx_to_trip/runs.py). Set the copy's
   `manifest.json` `status` to `in_progress`.
3. **Re-run the deterministic commands on the copy** from the scratch
   directory, with `uv --project <repo> run gpx-to-trip <command> --run run`.
   Copy `example/` beside it so the request's track resolves, and give each
   call the flags `events.jsonl` recorded (`--buffer-h`). Each writes a new
   revision, so before and after sit side by side.
4. **Read a library function's outcome without writing it** where a command
   would also record: a scratch script loads the run's documents, calls the
   function and prints each outcome.
5. **Run discovery from recordings** (D-100): make them from the run
   (`uv run python scripts/record_responses.py runs/<id> --out <scratch>/rec`)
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
