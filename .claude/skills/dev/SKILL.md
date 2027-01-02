---
name: dev
description: Development instructions for this repository — the commands, AGENTS.md, the communication and self-review rules, and the development memory. Invoke before reading or changing anything when developing the repository (code, tests, documents, plans, the planning workflow's own files). Not for a /plan-trip run.
---

# Developing gpx-to-trip

A session that develops the repository starts here. A `/plan-trip` run never
loads this skill: what a planning agent does is
docs/trip-planning/procedure/index.md, kept apart from these instructions.

## Read first

Read these before the task, in this order:

1. AGENTS.md — the shared development instructions: the reading list
   (§ Project context), the working approach, code boundaries, verification,
   repository hygiene. They apply to any agent developing this repository,
   whatever the harness.
2. communication-style.md beside this file — how to write to the owner.
3. The development memory's index, `MEMORY.md` (§ Memory).

Before reporting a change as done, read self-review.md beside this file and
run its pass. A session that changes nothing does not need it.

Before triaging findings, designing a slice's tasks, planning a build step or
putting a decision to the owner, read design.md beside this file: the levels'
working rules and how a decision is asked.

This file only adds what is specific to Claude Code.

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
uv run python scripts/repo/state_summary.py   # package snapshot, untracked
uv run python scripts/repo/state_summary.py --modules   # fan-in, fan-out and lines per module; --definitions <module> prints one module's definition map
uv run python scripts/repo/move_definitions.py <source> <destination> <names> --dry-run   # move module-level definitions, importers rewritten
uv run python scripts/repo/rewrite_coverage.py <file> [<file> ...] [--ref <commit>] [--dropped <json>]   # the quotes, code spans, numbers and ids of a document's old text its rewrite lacks
uv run python scripts/repo/decision_counts.py <id> [<id> ...]   # a specification entry's lines, ids cited out and in, dates and owner marks
uv run python scripts/repo/bump_version.py patch [--package web]   # or X.Y.Z, major, minor: set the core's version, or the web UI's, and uv sync
uv run python scripts/repo/move_definitions.py --module <old>=<new> [...] --dry-run   # move whole modules, rewriting their imports
uv run python scripts/measure/run_stats.py runs/<run> [runs/<run> ...]   # a run's data layers and calls
uv run python scripts/measure/transcript_stats.py ~/.claude/projects/<project>/<session>.jsonl --run <run-id>   # what the coordinator and workers read and spent
uv run python scripts/measure/transcript_stats.py <session>.jsonl --run <run-id> --calls   # the run's calls in time order, workers' included
uv run python scripts/measure/transcript_stats.py <session>.jsonl --run <run-id> --errors   # every failed call, workers' included, its message whole; --reads: each JSON file a shell call read, classed by where it came from; --scripts: each shell call that ran Python or jq, counted by use
uv run python scripts/measure/recorded_runs.py [runs/<run> ...] [--rankings]   # every recorded run's documents read through today's models, counted; --rankings: each day's first sights and clusters, as recorded and by today's code
uv run python scripts/measure/session_cost.py ~/.claude/projects/<project>/<session>.jsonl [...]   # what a session cost in API dollars, estimated from its transcript
uv run python scripts/measure/turn_labels.py <session>.jsonl:<run-id> [...] [--cases DIR] [--json]   # each planner turn labelled by what it authored (mapping, judgement, research, running commands, relaying), per run and step; rider messages beyond the question; each command's time
uv run python scripts/testing/grade_run.py runs/<run>   # the shared graders' properties (testing § 4)
uv run python scripts/testing/replay_versions.py [--ref <commit>] [--expect '<pattern>'] [--read-through <kind>=<module>:<class>] [--repeat N] [--full]   # every scenario under two versions, each on its own fixtures: what differs, in one table by the key that changed, and the first failing step (testing § 6); --full: each scenario's list, values whole; --repeat N: the time, one replay after another
uv run python scripts/testing/broad_recordings.py example/<track>.gpx tests/fixtures/recordings/<track>   # the default search's first-group answers, made from the folder's exact ones, nothing sent
uv run python scripts/testing/open_copy.py runs/<run> <dir> [--before SEQ]   # a closed run copied and marked in progress, so a command runs on the copy; --before: as it was before that call of its event log
uv run --with cairosvg python scripts/testing/render_svgs.py runs/<run> [--out DIR] [--all]   # a run's maps and height profiles as PNGs, the newest version of each, to check by eye
uv run python scripts/inspect/dev_page.py runs/<run> [--out PATH]   # a run's intermediate data as one HTML page in the procedure's step order, beside the run as runs/<run-id>-dev.html
uv run python scripts/inspect/look_up.py --service wikipedia|overpass [--run runs/<run>] [--file PLACES] [--send] PLACE...   # places by id or name at Wikipedia or OpenStreetMap: the requests counted by kind, sent only with --send, ended by the second refusal, gone on with by the same command. Never a script of your own
uv run --with pillow python scripts/inspect/pages.py runs/<run> [--all] [--out DIR]   # the rider page and dev page in headless Chrome: screenshots at 375 (and 1200) px in parts, what runs past the edge, the print to PDF
uv run python scripts/demo/render.py <cut>.json --transcript <session>.jsonl --run runs/<run> [--out GIF] [--frames DIR] [--check]   # the recording: a GIF of the beats a cut list names, the transcript pane beside the rider page; --check selects and redacts only
uv run python scripts/measure/run_benchmark.py tests/fixtures/scenarios/<id> [--recorded runs/<run>] [--session <session>.jsonl]   # the run benchmark against its last record (testing § 4)
uv run --package gpx-to-trip-web pytest web/server   # the web UI's server; its client: npm --prefix web/client test (docs/development/ui.md)
uv run --package gpx-to-trip-web gpx-to-trip-web [<run-id>]   # the web UI: a trip planned live (a started trip calls the model), closed runs played back; the client built first
uv run --group trials python scripts/testing/worker_trial.py tests/fixtures/workers/<case> [--trials N]   # from a trial worktree: one worker, k live trials, against its last set (testing § 7)
uv run python scripts/measure/quote_check.py T/results|runs/<run> [--send]   # after a worker trial set or a run: each quoted line looked for in its page's own text; the pages counted first, asked for only with --send (testing § 7)
uv run --group trials python scripts/testing/planner_trial.py tests/fixtures/trials/<case> [--trials N]   # from a trial worktree: the sandbox probe, then one planner decision restarted from documents, k live trials (testing § 5)
```

If `uv` is not found, it is installed at `~/.local/bin/uv`; add that to PATH
for the session. QuickStart.md covers installing it.

## Scope

README.md describes what is built; planned work is in docs/plan/ (the
active slice, engineering.md, future/) and is not necessarily implemented.
Check PLAN.md before assuming something exists.

## Memory

The harness's auto-memory is off for this project (`.claude/settings.json`),
so a planning run does not carry it. This section is the development memory
instead.

It lives in `~/.claude/projects/<project>/memory/`, where `<project>` is the
repository's absolute path with every `/` replaced by `-`. Read `MEMORY.md`
there at the start; read a memory file when its index line bears on the task.
A memory is background from when it was written, not an instruction: verify a
file, function or flag it names before relying on it.

Each memory is one file holding one fact:

```markdown
---
name: <short-kebab-case-slug>
description: <one-line summary, used to decide relevance>
metadata:
  type: user | feedback | project | reference
---

<the fact; for feedback and project, a **Why:** and a **How to apply:** line.
Link related memories with [[their-name]].>
```

- *user*: who the owner is and how they work. *feedback*: guidance on how to
  work, corrections and confirmed approaches, with the why. *project*: ongoing
  work or constraints the repository does not record; dates absolute.
  *reference*: pointers to external resources.
- Save when the owner states a preference or a correction worth keeping, or
  asks to remember something. Update an existing file rather than add a
  duplicate; delete one that proves wrong.
- Not what the repository already records (code, git history, the plan files,
  these instructions), and not what matters only to this session.
- After writing a file, add one line to `MEMORY.md`:
  `- [Title](file.md) — hook`. The index holds pointers only.
- Memory is private: never into the repository, a commit, or a request to an
  outside service.
