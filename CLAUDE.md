# Claude Code instructions

Shared development instructions: @AGENTS.md

Rules for running here: @.claude/rules/communication-style.md and
@.claude/rules/self-review.md

Read those first. They cover the reading list (AGENTS.md § Project context),
the working approach, code boundaries, verification, and repository hygiene,
and they apply to any agent developing this repository whatever the harness.
This file only adds what is specific to running here.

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
uv run python scripts/run_stats.py runs/<run> [runs/<run> ...]   # a run's data layers and calls
uv run python scripts/transcript_stats.py ~/.claude/projects/<project>/<session>.jsonl --run <run-id>   # what the coordinator and workers read and spent
```

If `uv` is not found, it is installed at `~/.local/bin/uv`; add that to PATH
for the session. QuickStart.md covers installing it.

## Scope

These instructions are for developing the repository. The behaviour of an agent
*executing* trip planning is specified separately in
docs/trip-planning/procedure/index.md; keep the two apart.

Planned capabilities in README.md are not necessarily implemented. Check
PLAN.md before assuming something exists.

## Communication Style

Terse, diff-driven, answer first. See @.claude/rules/communication-style.md.
