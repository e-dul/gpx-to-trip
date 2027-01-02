# Testing approach

How this project tests a system that is part deterministic code and part
model judgement, and which assumptions those tests rest on. This index holds
what every test reads: why a passing check is not enough, the levels, and
which level a case belongs to. Each later section is a file of its own, read
when the task reaches it. A section is cited as `testing § n` or by this
index, never by its file, so a section moves without breaking a citation. Each
section says what of it is built; what is built next is PLAN.md's.

| § | Section | File |
|---|---|---|
| §1 | Why a check that passes is not enough | here |
| §2 | The levels | here |
| §3 | Matching the case to the level | here |
| §4 | What a test asserts | [assertions.md](assertions.md) |
| §5 | A trial starts from declared state | [trial-state.md](trial-state.md) |
| §6 | Replaying a recorded run, offline | [replay.md](replay.md) |
| §7 | Research: workers apart from the planner | [research.md](research.md) |
| §8 | Fixtures and their maintenance | [fixtures.md](fixtures.md) |
| §9 | Assumptions | [assumptions.md](assumptions.md) |
| §10 | The suite's layout | [layout.md](layout.md) |
| §11 | A session started headless | [headless.md](headless.md) |
| §12 | Isolating a trial | [isolation.md](isolation.md) |
| §13 | The smoke run | [smoke.md](smoke.md) |

**Status (2026-11-27).** Every level of § 2 runs from its command, at the
depth its row's *Built* column gives. Not built: the fixture-backed fake for
variable research (§ 7) and continuous integration, so "every change" means
`uv run pytest` run by hand.

**What measures time and spend**, each where its section describes it:

| Tool | Measures | § |
|---|---|---|
| `scripts/measure/run_benchmark.py` | a scenario's replay, its recorded run and session, and its workers, against the last record | § 4, *The run benchmark* |
| the slowest-commands summary of `uv run pytest` | each command's time over every replay and dry run | § 6, *The workflow regression* |
| `scripts/testing/replay_versions.py` | every scenario under two versions, each on its own fixtures: what differs beyond the expected; with `--repeat`, each command's time, as medians of repeated alternating replays | § 6, *Two versions* |
| `scripts/testing/worker_trial.py` | one worker on a fixed brief over k live trials: its spread of tokens and time against the last set | § 7, *The worker benchmark, live* |
| `scripts/measure/quote_check.py` | the lines a set of worker trials or a run's workers quoted, each looked for in its page's own text and in what the worker read | § 7, *The worker benchmark, live* |
| `scripts/testing/planner_trial.py` | one planner decision restarted from a run's documents over k live trials: its labels, tokens and time against the last set | § 5, *The planner evaluation* |
| `scripts/testing/sweep.py` | a rule over its whole input range, per version | § 4, *A sweep over a rule's inputs* |
| `scripts/testing/smoke_run.py` | the whole workflow live against a rider model: its labels, properties, stop, tokens and time against the last set | § 13, *The smoke run* |
| `scripts/measure/transcript_stats.py`, `session_cost.py`, `run_stats.py` | a session's spend, reads and the rider's waits; its cost in dollars, estimated; a run's layers and calls | § 4, *The run benchmark*; § 11 |
| `scripts/measure/recorded_runs.py` | every recorded run's documents read through today's models: how many read, and each day's ranking ordered again by today's code | § 6, *The manual form* |
| `scripts/measure/turn_labels.py` | each planner turn of recorded runs labelled by rules on what it authored, summed per label and step; the rider messages that go beyond the question asked, and per message a case for replay | § 5, *The planner evaluation* |

## 1. Why a check that passes is not enough

Every check the project has asks whether a plan agrees with itself. Procedure
§8 says outright that the checks "do not confirm that it agrees with the
world". Three query faults in slice 3 passed every one of them and were caught
by a rider who knew the area. The 54.6 km "gap" that was really a broken query
was measured, binned, warned about and reported: consistent at every step, and
wrong. In practice that is [vision.md](../../vision.md) § The riskiest unknown.

The second reason is the owner's time. Today a slice closes on a run the owner
drives and reviews, so the owner is the test for every change a unit test
cannot show. Six slices each closed a run over the same track, and the sixth
plan was about as good as the fifth. An agent run mostly tests the machinery, and a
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
| L1 workflow | every tool, the run's state | the model's and the rider's decisions, read from a script; the evidence | the tools do not compose | every change | yes (§ 6) |
| L2a planner | the planner on a real model, the tools | the rider's message, discovery, saved worker results for research | the skill, a contract or the model is wrong | a change to one of those; a slice's close | draft: three cases with their first set (§ 5, *The planner evaluation*) |
| L2b worker | one worker on a real model | the brief | the worker's contract or model is wrong | a change to the worker, the contract, the brief or the model | over recorded traces (§ 4, *The run benchmark*) and live (§ 7, *The worker benchmark, live*) |
| L3 smoke | the whole workflow, live | the rider's opening and brief, the track | a handoff or a service broke, or something is wrong that no check names | an integration change; a release; exploration | draft: a rider model and route 1's two scenarios (§ 13); owner-driven runs |

- **A script is the commands and the JSON written for them.** The model acts
  on a run in no other way, so L1 needs no model mock.
- **A schema checks shape, not meaning.** A result that validates can still
  cite the wrong place or ignore a decision the rider locked.
- **Live is not the same as expensive.** What makes a test *live* is that its
  external dependencies are not controlled. A short smoke run can cost less
  than a repeated frozen evaluation.

Each level's section holds its command, a worked example, what its failure
means and how a case is added:

| Level or grader | Command | § |
|---|---|---|
| L0 tool | `uv run pytest` | § 10, *An L0 case* |
| L0 sweep | `scripts/testing/sweep.py` | § 4, *A sweep over a rule's inputs* |
| L1 workflow | `uv run pytest`; `scripts/testing/replay_scenario.py` | § 6, *The workflow regression* |
| L1 two versions | `scripts/testing/replay_versions.py` | § 6, *Two versions* |
| L1 dry run | `uv run pytest`; `scripts/testing/dry_run.py` | § 6, *The dry run* |
| L2a planner, and the model grader | `scripts/testing/planner_trial.py` | § 5, *The planner evaluation* |
| L2b worker | `scripts/testing/worker_trial.py`; over recorded traces, `scripts/measure/run_benchmark.py` | § 7, *The worker benchmark, live*; § 4, *The run benchmark* |
| L3 smoke, the rider model, the live probes | `scripts/testing/smoke_run.py`, `rider_model.py --check`, `probes.py` | § 13 |
| state and trace graders | `scripts/testing/grade_run.py` | § 4, *The shared graders* |
| measure: the run benchmark | `scripts/measure/run_benchmark.py` | § 4, *The run benchmark* |

## 3. Matching the case to the level

A fault's test belongs at the lowest level that reproduces it. L0 takes small
inputs and thorough boundaries; L1 the complicated failure and recovery
sequences; L2 narrow cases, each started from a copy of the state at one
decision; L3 short representative routes, not the hardest trip available.

Cases start from specific unacceptable behaviour that has been observed, not
from an attempt to define a good plan in full.

**A case set at design.** Some cases are known before anything is observed:
a change's new input shape, a new field's readers, and an input its rule
ignores. AGENTS.md § Working approach says which a change takes. Each goes
to the lowest level that holds it: a dry-run case (§ 6, *The dry run*) for a
shape no recorded scenario holds, and an L0 test or a sweep column (§ 4) for
a reader or an ignored input. A dry-run case asserts what the chain ends
in — the report's or the day view's lines — beside the command's codes: a
case that checked only `save-plan`'s refusal passed while the report lost
the item's arrival (slice 11a). A closing run that finds one of these is a
case design missed, and its review says so (the `review-run` skill).

**A fault a live run finds** (the standing rule, owner, 2026-12-15). A driven
or smoke run is not repeated, so what it found is kept as a case before
anything is fixed:

- *A code fault*, a command's response wrong for the inputs it was given,
  gets a strict expected failure first, at the lowest level that reproduces
  it: `@pytest.mark.xfail(strict=True, reason="<finding>: …")` on an L0 or dry
  run test, or a property's `expect` `{"fails": "<finding>"}` in a scenario
  (§ 8). It is added failing, which shows it reproduces the fault; the fix's
  *Done when* names it, and its marker comes off with the fix, since a strict
  marker fails the suite once the test passes. Until then every `uv run
  pytest` counts it among the expected failures. Slice 10 held its eight
  multi-day faults so in `tests/scenarios/test_dry_runs.py`, the last marker
  removed at 0.65.0.
- *A planner fault*, the planner's decision wrong on responses that were
  right, gets a planner case (L2a, § 5) started from the state before that
  decision. Not yet standing: until the planner trials are made cheap enough
  to run on each such fault (PLAN.md), it is a finding in the slice that fixes
  it, naming the run and the message.

**A worked example: one fault through the levels.** The rider wrote «Allocate
10min for Twierdza and Fort each». The proposal gave Fort Ostróg 18 minutes,
a rest mark folded in, and raised no issue; the planner then put that
decision back as a question and read «keep fort, otherise plan is ok» as 18.
Both 10s were the rider's decision (owner, 2026-11-22). These are two faults,
the code's and then the model's, and each level has its own case, on route
1's 0.31.0 run, where the rider's «1. 30min» raises the lake stop from 20 to
30 min:

| Level | Case | What only this level shows |
|---|---|---|
| L0 | a rest mark folded into a rider's stop leaves the stop's own minutes (`test_schedule`), and the sweep's `merge` case over every position and length (§ 4) | the rule is implemented, over its whole input range |
| L1 | route 1's scenario: undoing the rule fails steps 41, 42 and 49 (§ 6) | no other step overrides it |
| L2a | from the state before «1. 30min», that message (`lake-stop-terse-correction`, § 5) | the lake's 30 min is recorded as the rider's in the next request version |
| L2b | none | not every fault has a case at every level |
| L3 | the lake edit's turning point in a live run (`route-1-lake-edit`, § 13) | it holds with real research and handoffs, in the planner's own context |

