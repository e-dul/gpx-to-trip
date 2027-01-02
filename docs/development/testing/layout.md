# Testing: the suite's layout

The suite's folders, markers and commands, and the tests worth knowing. A
section of the [testing approach](index.md), cited by its number.

## 10. The suite's layout

The suite is offline and runs against the committed tracks in `example/`.
Fixtures are in `tests/conftest.py`, and recorded Overpass responses are in
`tests/fixtures/overpass/`, parsed by unit tests, and `tests/fixtures/recordings/`,
served in place of HTTP to a whole command (D-100; its README says where they
came from and how they are re-recorded).

The tests sit in folders by kind:

| Folder | Holds |
|---|---|
| `tests/unit/` | One `test_<module>.py` per package module, the dots of its path as underscores (`test_utils_geo.py`); a `constants/` module has one only where it is needed |
| `tests/cli/` | One `test_cli_<group>.py` per `cli/<group>.py`, and `test_traceability.py` |
| `tests/repo/` | Checks on the repository rather than the package: documents, citations, module boundaries, the skill's commands, this layout. All carry the `repo` marker |
| `tests/scripts/` | Tests of `scripts/` and of `gpx_to_trip_tools` |
| `tests/scenarios/` | L1 workflow regression: every scenario in `tests/fixtures/scenarios/` replayed and graded (§ 6), every dry run in `tests/fixtures/dry-runs/` run and its open faults held as strict expected failures (§ 6), and every L2a case in `tests/fixtures/trials/` checked to name a state its script reaches. `tests/helpers/command_times.py` collects every call these runs make and prints the slowest commands at the end of the session (§ 6) |
| `tests/network/` | Live checks of an external service that are their own command rather than a test of one module: the probes' discovery pass over each track with a probe file (§ 13). All carry the `network` marker |
| `tests/helpers/` | Shared helpers, imported as `helpers.*`; `paths.py` holds the repository root and the fixtures folder, so no test computes them from its own depth |

`pythonpath = ["tests"]` in `pyproject.toml` is what makes `helpers.*`
importable from every folder. `tests/repo/test_suite_layout.py` fails when a
package module outside `constants/` has no test file of its own.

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
rows name. No existing run is read: a recorded run's commands are replayed by
`tests/scenarios/` (§ 6), on its own inputs and recordings.

`addopts = "-m 'not network'"` in `pyproject.toml` deselects the tests that
reach a real endpoint, so a routine run sends nothing. Run them deliberately
with `uv run pytest -m network`. Anything calling an external service takes its
transport as a parameter, so the offline path is the default rather than a mock
bolted on in tests.

The suite runs in parallel with `pytest-xdist` (`-n auto --dist loadfile` in
`addopts`): each test file goes whole to one worker, so a module-scoped fixture
(a replayed run, a dry run) is built once, and tests share nothing but the
committed fixtures they read. `uv run pytest -n 0` runs serially, for `--pdb`
or a single quick file (a worker's start costs about 2 s). A warning category a
test raises lives in `tests/helpers/reported.py`, not in the test module: the
controller unpickles a worker's warning by its category's module, and only
`helpers.*` is importable there. For the same reason a session-wide hook (the
slowest-commands summary, `tests/helpers/command_times.py`) is a plugin the root
`conftest.py` names, not a folder's conftest, which the controller never loads.
Its figures under `-n` carry the workers' load, about twice the serial ones:
read them from a `-n 0` run.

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

### An L0 case

```bash
uv run pytest tests/unit/test_<module>.py   # one module; uv run pytest for the suite
```

- **What a failure means.** The code is wrong, or the test restates the rule
  wrongly: read the assertion against the `D-` entry it cites before changing
  either. L0 passes or fails and blocks the change (§ 4).
- **Worked example.** `utils.geo.TrackIndex` replaced a scan of every track point
  (slice 9, 0.32.8). Its 52 tests in `tests/unit/test_geo.py` hold the scan
  as the oracle and assert the same point index on every recorded place of
  both routes, random points along and far off each track, the ends, ties,
  cell edges and corners, a track doubling back and several cell sizes. Two
  seeded faults failed them: stopping one ring early (9 tests) and a bound 2%
  too optimistic (2).
- **Adding a case.** A test in the module's own file, through the function
  and not argparse; a subcommand's envelope in its `test_cli_<group>.py`
  through `tests/helpers/cli_helpers.py`. A rule with interacting inputs gets
  a sweep as well (§ 4), since a test that restates the rule shares its
  fault.
