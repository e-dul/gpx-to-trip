# Claude Code instructions

Shared development instructions: @AGENTS.md

Rules for running here: @.claude/rules/communication-style.md and
@.claude/rules/self-review.md

Read those first. They cover the working approach, code boundaries,
verification, and repository hygiene, and they apply to any agent developing
this repository whatever the harness. This file only adds what is specific to
running here.

## Commands

Use these. Do not invent alternatives, and do not call bare `pytest` or
`python`: the project dependencies live in the uv environment, not the system
one.

```bash
uv sync                  # install, including dev dependencies
uv run pytest            # full suite, offline
uv run pytest -m "not repo and not network"   # skip the repository checks
uv run ruff check .      # lint
uv run ruff format .     # format
uv run python scripts/state_summary.py   # package snapshot, untracked
```

If `uv` is not found, it is installed at `~/.local/bin/uv`; add that to PATH
for the session. QuickStart.md covers installing it.

## Orientation

- docs/vision.md — the job, what makes a plan good, the non-negotiables
- QuickStart.md — setup, the available commands, and the response contract
- docs/development.md — code structure, module boundaries, conventions
- docs/testing.md — the testing approach: suites, assertions, fixtures
- docs/documentation.md — which document a rule belongs in, and how one
  document cites another instead of restating it
- docs/specification.md — requirements, working assumptions, accepted decisions
- docs/trip-planning/lessons.md — run observations, and where each has to land
- PLAN.md § Orientation and § Next action — the state of the code and the
  active slice. The rest of that file is the milestone checklists; read them
  when the task reaches them
- docs/plan/ — the working detail: slice-<n>.md per slice, engineering.md for
  design notes not yet begun, future.md for V1.1+. Read the active slice's
  file; the others when the work reaches them

## Scope

These instructions are for developing the repository. The behaviour of an agent
*executing* trip planning is specified separately in
docs/trip-planning/procedure.md; keep the two apart.

Planned capabilities in README.md are not necessarily implemented. Check
PLAN.md before assuming something exists.

## Communication Style

Terse, diff-driven, answer first. See @.claude/rules/communication-style.md.
