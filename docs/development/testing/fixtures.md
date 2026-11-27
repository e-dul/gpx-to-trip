# Testing: fixtures and their maintenance

What a fixture holds, and how it changes. A section of the [testing
approach](index.md), cited by its number.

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

### The scenario format

One format for every level, `scenario.json`, read by `load_scenario` in
`scripts/testing/grade_run.py`, which refuses an unknown key or a wrong type:

| Key | Holds |
|---|---|
| `format`, `id`, `level`, `record` | required: format 1; `L1`, `L2a`, `L2b` or `L3`; whose dialogue the run holds, `driven` or `trial` |
| `description`, `track`, `source` | what it is, the track, the recorded run it came from (`run_id`, `tool_version`) |
| `state`, `script`, `messages` | where it starts (§ 5) and what drives it: L1's command script, L2a's rider messages |
| `expect` | `{property: {"fails": "<the open bug>"}}`: a strict expected failure, *xfail* while it fails and a *fail* once it passes |
| `labels` | `[{id, label, measures, judge}]`, `judge` where code or the model grader can tell (§ 5, § 7, § 13), reported as k of n trials with no threshold (`labels_k_of_n`) |
| `baseline` | the file of tracked figures a run's difference is reported against, never failed |
| `opening`, `date`, `rider`, `turns`, `stop`, `probes` | L3 only, the smoke run (§ 13): the first message as written, the ride's date, the rider's brief as preferences with a strength, the turning points, the caps, the track's probe file |

L1's `state` holds `cut` (`run_closed`) and `recordings`, the folders its
requests are answered from (`{scenario}` is its own folder); its `script` is
`script.json`: `steps`, each `{seq, command, status, argv, place, must, faults}` with
`{run}`, `{runs}`, `{scenario}` and `{repo}` in `argv`, `place` copying an input
into the run where the recorded run had it, and `base` naming the script whose
steps run first (§ 6). An L2a case in `tests/fixtures/trials/` holds `state`
as a script and the step it stops at (`cut: step`, `until`, `skip`), its `messages` and its
`labels`, each label with a `judge` or none, to be read by hand; it is run by
the planner evaluation (§ 5), whose loader checks those keys and that the
state is `documents_only`. An L2b case in `tests/fixtures/workers/` holds the same
`state` and the brief taken there (`brief: {worker, kind}`), its labels each
with a `judge`, and `benchmark.json` as its baseline; it is run by the worker
benchmark (§ 7), whose loader checks those keys as well. An L3 scenario in
`tests/fixtures/smoke/` holds no `state` and no baseline: the smoke run
(§ 13) starts from its `opening`, and its caps are the tracked reference.

