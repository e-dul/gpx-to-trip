# Testing approach

How this project tests a system that is part deterministic code and part
model judgement, and which assumptions those tests rest on. This file holds the
direction and the rules a new test follows. How the current suite is laid out
(its folders, markers and commands) is §10. What is built now, and in what order the rest gets built, is in
PLAN.md and [plan/slice-9.md](../plan/slice-9.md).

**Status (2026-11-22).** L0 (§ 2) and L1's manual form (§ 6) exist. The rest
is direction: a level marked *no* is not built.

## 1. Why a check that passes is not enough

Every check the project has asks whether a plan agrees with itself. Procedure
§8 says outright that the checks "do not confirm that it agrees with the
world". Three query faults in slice 3 passed every one of them and were caught
by a rider who knew the area. The 54.6 km "gap" that was really a broken query
was measured, binned, warned about and reported: consistent at every step, and
wrong. In practice that is [vision.md](../vision.md) § The riskiest unknown.

The second reason is the owner's time. Today a slice closes on a run the owner
drives and reviews, so the owner is the test for every change a unit test
cannot show. Six slices each closed a run over the same track, and the sixth
plan was about as good as the fifth ([plan/slice-9.md](../plan/slice-9.md)
§ Evaluation and agent design). An agent run mostly tests the machinery, and a
person reading it is an expensive way to find that a figure moved.

**The objective** is not identical plans from run to run. It is consistent
compliance with the requirements, planning decisions a rider would accept, and
correct handling of unknowns and failures. A human review develops the
criteria and investigates new problems. Approving routine runs is not its job
(owner, 2026-11-18).

## 2. The levels

A runner runs a scenario and graders judge it (§ 4). A level is what is real.

| Level | Real | Controlled | A failure means | Runs at | Built |
|---|---|---|---|---|---|
| L0 tool | one tool | its inputs | the code is wrong | every change (`uv run pytest`) | yes |
| L1 workflow | every tool, the run's state | the model's and the rider's decisions, read from a script; the evidence | the tools do not compose | every change | no; § 6 is its manual form |
| L2a planner | the planner on a real model, the tools | the rider's message, discovery, saved worker results for research | the skill, a contract or the model is wrong | a change to one of those; a slice's close | no |
| L2b worker | one worker on a real model | the brief | the worker's contract or model is wrong | a change to the worker, the contract, the brief or the model | no |
| L3 smoke | the whole workflow, live | the request, the track | a handoff or a service broke, or something is wrong that no check names | an integration change; a release; exploration | as owner-driven runs |

- **A script is the commands and the JSON written for them.** The model acts
  on a run in no other way, so L1 needs no model mock.
- **A schema checks shape, not meaning.** A result that validates can still
  cite the wrong place or ignore a decision the rider locked.
- **Live is not the same as expensive.** What makes a test *live* is that its
  external dependencies are not controlled. A short smoke run can cost less
  than a repeated frozen evaluation.

## 3. Matching the case to the level

A fault's test belongs at the lowest level that reproduces it. L0 takes small
inputs and thorough boundaries; L1 the complicated failure and recovery
sequences; L2 narrow cases, each started from a copy of the state at one
decision; L3 short representative routes, not the hardest trip available.

Cases start from specific unacceptable behaviour that has been observed, not
from an attempt to define a good plan in full.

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

Checks come in three kinds, kept apart:

1. **Derived from the specification**: reusable and mostly deterministic.
   Most of them are `validate-plan` checks already.
2. **Derived from a failure**: a narrow assertion on one observed mistake,
   citing the finding it closes. This is the regression set in
   [plan/slice-9.md](../plan/slice-9.md) § Evaluation and agent design.
   A lesson in [trip-planning/lessons.md](../trip-planning/lessons.md) still lands
   where it says it must.
3. **Open-ended quality judgement**: exploratory, and done by a person, until
   its criteria are clear enough to automate. A model grader is not trusted
   before it has been tested against known-good and deliberately bad plans,
   with the owner's rankings as that calibration
   ([Anthropic, demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)).

**A failure is not re-run until it passes.** A model-dependent test records
its first attempt, and where a bounded retry is part of the workflow, how that
retry did.

## 5. A trial starts from declared state

```text
fresh workspace and session
    → fixed request, track and evidence
    → controlled dependencies
    → execution
    → checks against the final state and artifacts
    → the trace kept
```

What a trial controls:

- the files, the run state, the conversation history and the memory;
- the external evidence, as recorded responses, and the cache switched off;
- the date, the time zone, the configuration and the budgets;
- network access, and what happens on a fixture miss.

**The fixture is recorded transport, not the cache** (owner, 2026-11-22). It is
served in place of HTTP, below the cache, so retry, confirmation and parsing
run; it does not expire and can hold a failure, which the cache by design
cannot (D-20). A miss is an error: never a fallback to the live service, never
"nothing found", since it is a hole in the fixture and not evidence about the
route. Until that exists a replay refuses `overpass.fetch` itself (§ 6).

A test never writes into a shared fixture. A fresh temporary directory (pytest's
`tmp_path`) is enough isolation for the file system; containers are not needed.
Isolation removes the environment's variation. It does not make a model
deterministic, but it does tell the model's own variance apart from effects of
shared state.

The date matters as much as the files. `example/single-day-tests/scenario-1.json`
carries a hand-written instruction to reset a stale `start_date` before replay,
and it names `evaluate-day`, a command removed in 0.2.0. A scenario kept as
prose and not run goes stale this way, and nothing fails when it does.

## 6. Replaying a recorded run, offline

A recorded run's commands are run again on a copy, with no skill, worker or
network: the cheapest evidence between a unit test and a rider run, and L1's
manual form. Use it at every slice's close whose change a recorded run shows.

The method:

1. **Copy the run to the scratchpad** (`cp -r runs/<id> <scratch>/replay/run`).
   The original is never written to.
2. **Reopen the copy.** A closed run refuses every write, and so does any
   status other than `in_progress` (`Run._refuse_if_closed`,
   src/gpx_to_trip/runs.py), so `open` is refused too. Set the copy's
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
  ([plan/engineering.md](../plan/engineering.md)) removes that limit;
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

## 7. Research: workers apart from the planner

| Area | How it is tested |
|---|---|
| External adapters (Overpass, the prefetch) | Real parsing code against recorded response bodies, through the `transport` parameter every external call takes (§10). No HTTP-recording library is needed. |
| Research workers | A real model on a controlled brief (§ 2, L2b) |
| The planner | A real model with saved worker results in place of research |
| A few integration cases | The planner and the workers together |

Recording a worker's whole exchange would test a historical trace, not how the
worker behaves now. HTTP replay also breaks on legitimate variation: a model
words its queries differently each run, and an unmatched request fails in
replay-only mode ([vcrpy usage](https://vcrpy.readthedocs.io/en/latest/usage.html)).

**Variable research is answered by a fixture-backed fake, not by sequential
stubs.** A stub that returns A on the first call and B on the second encodes one
call order. A fake takes a structured request (the candidate, the claim, the
route interval, the date) and answers from a small frozen dataset:

| Situation | The fake's answer |
|---|---|
| A request the dataset covers | The matching findings |
| A covered scope with nothing in it | An explicit empty or inconclusive result |
| A valid request outside the dataset's coverage | A fixture-coverage error |
| An invalid request | A refusal; the test judges how the planner handles it |
| Repeated requests past the spend | The research budget, enforced |

A fixture-coverage error is not proof that the planner failed, and it is never
turned into "no results" evidence. A test asserts the coverage it needs and how
the findings were used, not the exact calls, unless a call is itself a
requirement.

Contract drift is caught by validating real and fake results against the same
`WorkerResult` contract, by keeping realistic partial and error results in the
dataset, and by keeping a few real handoff tests.

## 8. Fixtures and their maintenance

Four things are kept apart, so that each changes on its own:

- the inputs and the initial state;
- the frozen external evidence;
- the expected properties and the grading rules;
- the trial's metadata: model, instruction revision, `tool_version`,
  configuration.

Separate a change of representation from a change of meaning:

| Change | Treatment |
|---|---|
| A field renamed, or a unit converted | Mechanical |
| A new field whose value can be derived | Derived and validated |
| Missing information that needs judgement | Reviewed by hand; no value is invented |
| Updated external evidence | A reviewed revision of the evidence snapshot |
| A changed requirement | A reviewed change to the expectation |
| A different model output | Not, by itself, a reason to change an expectation |

Versioned JSON, git and schema validation are enough for a file-based project.
A migration framework is not
([Alembic cookbook](https://alembic.sqlalchemy.org/en/latest/cookbook.html)
separates schema migration from data work). D-48 holds for runs: no run is
migrated. An L1 fixture is a script from a run's saved revisions plus the raw
responses, edited by hand when an input's shape changes (owner, 2026-11-22),
and scrubbed of personal data, contact addresses included, before a commit.

A routine test never rewrites a fixture or an expected result. A fixture kept
to test an old format stays unchanged. Refreshing evidence, migrating a fixture
and updating an expectation are separate reviewed changes, never one commit.

## 9. Assumptions

Working assumptions, each revisable when a run or a test shows it wrong:

- **Recorded responses are the only honest fixture for discovery and
  research.** Live answers change, and the services are free and shared, so a
  test over live retrievals does not repeat. Replaying kept evidence to re-test
  our own parsing is safe. Replaying it as current fact is not
  ([plan/future.md](../plan/future.md) § *Does the cache extend to
  research?*).
- **A benchmark that only checks figures misses what slice 3's faults were
  about.** It has to be able to say that a plan is coherent and wrong.
- **The agent's decisions can be fixtures.** A run keeps most as revisions
  (request, readings, selections, worker results), so code downstream of a
  choice is testable without the model. An overwritten draft (research plan,
  plan) keeps its earlier text only in the session's transcript.
- **The owner stays the source of new criteria.** Owner-driven runs find what
  no check names. Each finding becomes a failure-derived check (§ 4), so the
  same finding never needs a person a second time.
- **Model graders wait** until there is a rubric and a calibration set to test
  them against.

## 10. The suite's layout

The suite is offline and runs against the committed tracks in `example/`.
Fixtures are in `tests/conftest.py`, and recorded Overpass responses are in
`tests/fixtures/overpass/`.

The tests sit in folders by kind:

| Folder | Holds |
|---|---|
| `tests/unit/` | One `test_<module>.py` per package module |
| `tests/cli/` | One `test_cli_<group>.py` per `cli/<group>.py`, and `test_traceability.py` |
| `tests/repo/` | Checks on the repository rather than the package: documents, citations, module boundaries, the skill's commands, this layout. All carry the `repo` marker |
| `tests/scripts/` | Tests of `scripts/` |
| `tests/helpers/` | Shared helpers, imported as `helpers.*`; `paths.py` holds the repository root and the fixtures folder, so no test computes them from its own depth |

`pythonpath = ["tests"]` in `pyproject.toml` is what makes `helpers.*`
importable from every folder. `tests/repo/test_suite_layout.py` fails when a
package module has no test file of its own.

The repository checks run by default. To leave them out, run
`uv run pytest -m "not repo and not network"`: a command-line `-m` replaces the
`not network` in `addopts`, so both have to be named.

One test module per package module, and one `test_cli_<group>.py` per
`cli/<group>.py`. `tests/helpers/cli_helpers.py` holds what every one of those needs:
the call through `main`, the issue codes off the envelope, and a run to record
into. A subcommand is tested through `main` against the envelope, and the logic
it calls is tested directly in that module's own test file — asserting a figure
only through argparse is how a tested figure stays untested.

`tests/cli/test_traceability.py` is the exception to one-module-per-module: it is a
property of the documents rather than of any one tool. It builds a fixture run
through the helper as far as a report, then walks the chain a reader walks —
report header, plan row, day row, the schedule and the match behind it — and
re-derives a published distance and a published arrival from the artifacts those
rows name. A whole-run replay would prove nothing the chain does not already
hold, and no existing run is read, because readers accept only the layout the
helper writes.

`addopts = "-m 'not network'"` in `pyproject.toml` deselects the one test that
reaches a real endpoint, so a routine run sends nothing. Run it deliberately
with `uv run pytest -m network`. Anything calling an external service takes its
transport as a parameter, so the offline path is the default rather than a mock
bolted on in tests.

Tests worth knowing about, because they encode requirements rather than
implementation:

| Test | What it protects |
|---|---|
| `test_multi_day_distance_matches_the_files_own_description` | The GPX states 181 km; the calculation must agree. The figure comes from Locus Map, not this codebase. |
| `test_distance_agrees_with_gpxpy` | Cross-checks the haversine sum against an independent implementation. |
| `test_example_tracks_have_no_point_timestamps` | If this ever fails, the speed model is no longer the only option. |
| `test_consecutive_slices_join_without_gap` | Day exports must not lose route at boundaries. |
| `test_preference_breach_is_a_warning_not_an_error` | R-02. |
| `test_missing_elevation_is_the_last_known_level_held_flat` | D-09. One continuous profile; a gap is never a case downstream. |
| `test_overnight_area_has_no_field_for_a_specific_property` | R-04, enforced at the model level. |
| `test_duration_limit_is_rechecked_from_the_plans_own_numbers` | Validation must not trust a stored schedule. |
| `test_dangling_source_reference_fails` | A citation pointing at nothing is worse than no citation. |
| `test_per_day_checks_alone_do_not_catch_a_broken_trip` | R-01. Sound days can still be an unsound trip. |
| `test_an_unwritable_log_warns_but_keeps_the_result` | Logging is a side record and must not discard a result. |
| `test_notes_say_they_are_not_the_source_of_truth` | D-06c. Notes must not become state the checks cannot see. |
| `test_profile_bins_sum_to_the_route_total` | D-09. The profile and the headline ascent must describe one track. |
| `test_measuring_bins_independently_would_undercount` | Guards the single-pass profile by showing what the naive version loses. |
| `test_a_failed_category_is_unknown_not_empty` | D-04 at the discovery boundary. A lost query must not read as empty road. |
| `test_nothing_found_is_reported_as_a_negative_search_result` | "Nothing suitable was found" is not "nothing exists". |
| `test_the_longest_gap_is_measured_across_bin_edges` | The figure a stage boundary turns on must not be cut at a bin edge. |

When changing behaviour, add or update a test. Do not weaken an assertion to
make a check pass: these encode product constraints from the specification.
