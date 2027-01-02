# SELF-REVIEW CHECKLIST

Run this before reporting a change as done. AGENTS.md states the rules; this is
the pass that catches where they were missed.

- [ ] `uv run pytest` passes and `uv run ruff check .` is clean — actually run,
      not assumed.
- [ ] Tests added or updated for the changed behavior, with no assertion
      weakened to make a check pass.
- [ ] New dependencies declared in pyproject.toml.
- [ ] Unknowns reported as unknown; no value defaulted to zero, no figure,
      time, or source invented.
- [ ] The response envelope still holds: a `Result`, with `status` and
      `exit_code` derived from the issues rather than passed in.
- [ ] Module dependency direction intact (docs/development/architecture.md § The package);
      nothing in the package calls a model or depends on a harness.
- [ ] Documentation still describes what the code does, and a settled question
      is recorded in its docs/specification/ topic file and listed in
      index.md §9.
- [ ] Code, tests and runtime documents cite an id, never a slice, a task or
      a plan file; a decision above the code is a `D-` entry first
      (docs/development/index.md § Conventions, `tests/repo/test_plan_citations.py`).
- [ ] A rule is stated at one layer and cited from the others, not restated
      (docs/documentation.md). A new acceptance
      criterion is a step's *Done when*, not prose somewhere downstream.
- [ ] The procedure and research-worker.md name no command, flag, issue code,
      response key or run path; those are the skill's. A model field only
      where the data contract is the subject (docs/documentation.md § What
      belongs where, test 1).
- [ ] A change to the planning skill or to a procedure step: the other read
      for the same step, and each difference judged for why it differs, with
      no default winner (procedure § How to read a step, *What a harness may
      shape*). A way that would serve any harness is in the procedure; the
      skill holds what only this harness runs; a procedure promise nothing
      runs is built, given to a slice, or dropped. The workflow diagrams
      (docs/development/workflow/) change in the same commit.
- [ ] A new *must* in the procedure, the skill or AGENTS.md names the check or
      test that fails when it is skipped, or the `D-` entry that makes it
      judgement.
- [ ] A correction deletes what it corrects: `git diff --stat` on the document
      it governs shows removed lines, not only added ones.
- [ ] A new model type, or a function converting one type into another, names
      in its docstring the closest existing type and the invariant that type
      cannot hold. A conversion that only copies fields is not added.
- [ ] The version of each package the change touches considered, whatever its
      size; a change to both moves both, each by its own rule, and the task's
      record names the versions. **The core** (`src/`), by what
      `replay_versions.py` would show: **minor** where the contract
      changes (a command or flag, a stored document's shape, an issue code or
      its severity, a refusal; D-48's line); **patch** where only a run's
      figures or text change, the contract as it was; **none** where nothing a
      run records changes (tests, scripts, documents, the skill's wording).
      The larger wins. A run's `tool_version` is the only thing that tells two
      runs apart (0.2.0 marks D-61). **The web UI** (`web/`), its server and
      client under one version: **patch** where what either does or shows
      changes, a new route or element included; **minor** where something that
      worked stops working as it did (the command's options, an address a
      person keeps, which runs it opens); **none** for tests, documents and
      code moved with no change in behaviour. Set either with
      `uv run python scripts/repo/bump_version.py minor|patch [--package web]`,
      never by hand; `tests/scripts/test_bump_version.py` fails where the web
      UI's files disagree.
- [ ] The change assumed wrong: the task reread against the diff, each reader
      of what changed checked, an input tried that its tests take as given,
      and a claimed *all*, *only* or count backed by the search that shows it.
      The readers' grep is written in the task's *Built* record, its pattern
      and each hit judged, so a grep not run shows; a figure that disagrees
      with the run it was tried on is a finding, not an explained gap.
- [ ] The cases AGENTS.md § Working approach's table asks of this kind of
      change are in place: the readers' grep includes `tools/`, `scripts/` and
      `tests/helpers/`, the sweep has its ignored-input columns, and a new
      input shape has a dry-run case. Each *Done when* names its level.
- [ ] Tool candidates listed: what the task did by hand that a development or
      test tool could do (a scratch script, a search or count repeated, a
      sequence of commands run more than once, a check made by eye), each with
      how often it was needed and what the tool would replace, or *none*. A
      candidate the task does not cover is proposed, not built, and goes, like
      any finding, to the slice that would build it.
- [ ] Report per task: what was run and returned, the cases added and removed
      against those the design listed, what only a driven run can show, what
      was decided while building, what was seen and not built, the tool
      candidates, and what remains open.
