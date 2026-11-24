# Testing: replaying a recorded run, offline

Replaying a recorded run's commands on a copy, offline: L1's manual form. A
section of the [testing approach](index.md), cited by its number.

## 6. Replaying a recorded run, offline

A recorded run's commands are run again on a copy, with no skill, worker or
network: the cheapest evidence between a unit test and a rider run, and L1's
manual form. Use it at every slice's close whose change a recorded run shows.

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
5. **Run discovery with the network refused.** A wrapper script replaces
   `gpx_to_trip.overpass.fetch` with one that raises, then calls
   `gpx_to_trip.cli.main`. `find-places-along-route` then answers from
   `--cache-dir runs/.cache/overpass` or fails. It runs in a fresh
   `new-run --runs-dir <scratch>/replay/runs`, with the recorded request record
   written in through `open_run(...).write_revision("request-record", ...,
   directory="input")`.
6. **Report a before/after table per task**, and copy the figures a decision
   rests on into the slice file or the `D-` entry, because the scratch copy is
   not kept.

**What it cannot replay:**

- anything that reads the web: the research workers and the agent's own
  lookups;
- discovery once the cache entries expire: 30 days with elements, 7 days empty
  (`overpass_cache.TTL_WITH_ELEMENTS` and `TTL_EMPTY`). Re-deriving
  `places.json` from the run's raw responses
  ([plan/engineering.md](../../plan/engineering.md)) removes that limit;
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
