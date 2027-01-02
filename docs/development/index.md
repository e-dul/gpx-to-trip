# Developer guide

How the code is organised and how to work on it. Read the document a task
needs, not the directory:

| Document | Read it for |
|---|---|
| [architecture.md](architecture.md) | the modules and their dependency direction, and the flow of a run with its sizes |
| [../trip-planning/run-layout.md](../trip-planning/run-layout.md) | what each file of a run directory holds and what writes it |
| [tools.md](tools.md) | how to read a command's help, the response envelope, and how a command is built |
| [adding-a-tool.md](adding-a-tool.md) | the steps for a new tool |
| [ui.md](ui.md) | how to start each front end: the terminal, the rider page, the dev page, the web UI |
| [testing/](testing/index.md) | the testing approach by section, and the suite's layout (§ 10) |
| [workflow/](workflow/index.md) | the planning workflow as diagrams: the procedure and the skill side by side, step by step, and where the rider is asked |
| this file | the repository layout, the documentation layers, the conventions, the commands |

A module's design is in its docstring. For installation, see
[QuickStart.md](../../QuickStart.md); for why things are built this way, the
Key decisions in [specification/](../specification/index.md).

## What exists today

The deterministic package in `src/gpx_to_trip/`, which calculates, checks,
exports and records a run without an LLM, and the planning workflow that drives
it from Claude Code: the `/plan-trip` skill and the research workers in
`.claude/`, the shared procedure in `docs/trip-planning/`. PLAN.md holds what is
built and the active slice; [specification/index.md](../specification/index.md)
§4.3–§4.5 the runtime boundaries, and [architecture.md](architecture.md)
§ Runtime evolution when to change the runtime.

## Repository layout

```text
.claude/skills/dev/  Development instructions and rules, loaded on demand, never by a planning run
.claude/skills/      The planning workflow's entry point, loaded at runtime
.claude/agents/      Worker definitions, one topic each
src/gpx_to_trip/     The package: all calculation, validation, and export logic
tests/               Pytest suite, offline, against example/; folders by kind (testing § 10)
tests/fixtures/      Recorded third-party responses, so the suite needs no network
example/             Public-safe GPX tracks and example requests
tools/               What the scripts and the web UI share, a package of its own (D-111)
web/server/          The web UI's server, a package of its own; the core never depends on it (D-111)
web/client/          The web UI's client: React, TypeScript, Vite
docs/                Specification, developer guide (development/), doc layers
docs/trip-planning/  Read by the agent executing trip planning, not by this one
runs/                Generated run artifacts (git-ignored)
```

`docs/trip-planning/` is split out by reader rather than by topic: those files
are what the planning workflow loads at runtime, and the rest of `docs/` is for
developing the repository. `research-worker.md` there is the contract every
research worker reads; a worker definition in `.claude/agents/` holds only its
own topic, its depth and what triggers research at all. `docs/specification/` stays outside it because
both read it — the behavioral requirements bind the planning agent, the key
decisions bind this one.

## The documentation layers

Four documents describe behaviour — vision, specification, procedure, skill —
and which one a rule belongs in is [documentation.md](../documentation.md),
together with the placement tests and the citation direction. This directory is
the maintainer's half of the sixth test there: module boundaries, import
direction, and why the code is shaped as it is ([architecture.md](architecture.md)
and the docstrings). What a caller needs in order to invoke a subcommand is
its `--help`, and the envelope [tools.md](tools.md).

A `D-` entry in the specification holds the decision, its reason and the
alternatives rejected; `tests/repo/test_doc_budget.py` warns past `DECISION_LINES` (70).
Detail is kept over brevity (owner, 2026-11-14): an entry over the budget is
read and kept where its measurements are what the decision rests on, and only
text another layer already states is cut. `git log -p docs/specification/`
finds an entry's earlier text.

## Working on the code

```bash
uv sync                  # install, including dev dependencies
uv run pytest            # full suite, offline
uv run pytest -k geo     # one area
uv run pytest -m "not repo and not network"   # without the repository checks
uv run ruff check .      # lint
uv run ruff format .     # format
uv run python scripts/measure/run_stats.py runs/<run> ...   # what a run holds, per data layer
uv run python scripts/measure/transcript_stats.py <session>.jsonl --run <run-id>   # what a session read and spent
uv run python scripts/measure/session_cost.py <session>.jsonl [...]   # what a session cost in API dollars, estimated
uv run python scripts/measure/turn_labels.py <session>.jsonl:<run-id> [...] [--cases DIR] [--json]   # each planner turn labelled by what it authored (mapping, judgement, research, running commands, relaying), per run and step; rider messages beyond the question; each command's time
uv run python scripts/testing/grade_run.py runs/<run>   # the shared graders' properties (testing § 4)
uv run python scripts/testing/replay_versions.py [--ref <commit>] [--expect '<pattern>'] [--read-through <kind>=<module>:<class>]   # every scenario under two versions, each on its own fixtures: what differs, by the key that changed, and the first failing step (testing § 6)
uv run python scripts/measure/run_benchmark.py tests/fixtures/scenarios/<id> [--recorded runs/<run>] [--session <session>.jsonl]   # the run benchmark against its last record (testing § 4)
uv run python scripts/inspect/dev_page.py runs/<run> [--out PATH]   # a run's intermediate data as one HTML page in the procedure's step order, beside the run as runs/<run-id>-dev.html
uv run python scripts/inspect/look_up.py --service wikipedia|overpass [--run runs/<run>] [--file PLACES] [--send] PLACE...   # places by id or name at Wikipedia or OpenStreetMap: the requests counted by kind, sent only with --send, ended by the second refusal, gone on with by the same command. Never a script of your own
```

`scripts/` holds development scripts, not package commands, one folder each
by who runs them: `runtime/` what the planning skill runs during a run
(`export_dialogue.py`), `testing/` the test machinery pytest imports and a
developer runs (replay, extraction, recordings, variants, the dry run, the
graders, the sweep), `measure/` what reports a run's or a session's figures,
`inspect/` what shows a run's documents to read by eye (the dev page) and looks a
place up,
`repo/` the repository's upkeep. What another script, a test of something else or
the web UI needs is a module of `gpx_to_trip_tools` (`tools/`), imported by name;
its file here is then the command alone. `uv sync` installs the package with the
development dependencies, so a planning session needs them too.

Line length is 100. Both are configured in `pyproject.toml`; there is no
separate config file.

### Conventions

- Keep calculations, validation, and exports in deterministic code. Nothing in
  this package may call a model or depend on a harness.
- Report unknowns as unknown. Never default a missing value to zero.
- When a result depends on a parameter, return the parameter with it.
- Structured output at boundaries: a code, a severity, and detail, not a
  formatted string an agent has to parse.
- Match the surrounding module's style. Docstrings explain why a choice was
  made where that is not obvious.
- Code implements the specification and holds none of it. A decision above the
  code -- what a tool does and why -- is a `D-` entry, new or amended, and the
  code cites its id; a docstring states only how the code does it. Code, tests
  and runtime documents cite `R-`, `A-`, `D-` or `L-` ids or a procedure
  section, never a slice, a task or a plan file, by path or by name
  (`tests/repo/test_plan_citations.py`). A run is cited by its id or date.
- Imports are absolute. A name is imported from the module that defines it,
  never through a package `__init__`, and under no alias but the group modules
  in `cli/app.py`. `constants/`, `utils/` and `types/` are named by domain,
  with no suffix. A core module holds logic, in small files, and a constant
  only it reads is private (D-102; the layers are
  [architecture.md](architecture.md) § The package).
- A model that carries a place inherits `PlaceRef` (`models/base.py`) where
  the place is required; one whose place may be absent declares the
  `osm_type` and `osm_id` pair with `Place`'s field names.
- A change to a procedure step or to the planning skill changes its drawings
  in [workflow/](workflow/index.md) in the same commit.

## Where to look next

- [PLAN.md](../../PLAN.md) — where the work stands, the slices, the V2 scope; the slice
  detail, engineering notes and future versions are under [docs/plan/](../plan)
- [specification/](../specification/index.md) — requirements, assumptions, decisions
- [trip-planning/procedure/](../trip-planning/procedure/index.md) — intended runtime
  behaviour by topic; its index holds the required report notice
- [trip-planning/lessons.md](../trip-planning/lessons.md) — what runs taught us
  about plan quality, and where each lesson has to land to take effect
- [AGENTS.md](../../AGENTS.md) — instructions for agents developing the repository
