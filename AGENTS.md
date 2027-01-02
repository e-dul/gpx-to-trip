# Development instructions

## Project context

GPX to Trip (`gpx-to-trip`) is an experimental, agent-assisted cycling
trip planner.

These instructions are for agents developing the repository, not agents
executing trip planning.

Every session reads PLAN.md § Orientation, for where the work stands and which
slice is active, and the head of the active slice's file under
docs/plan/: its status and *To pick up*, the lines before its first `##`
heading (engineering.md holds design notes awaiting the slice that needs them,
future/ V2 and beyond, by version). That is the whole default; the rest of PLAN.md is
the scope, the planning rules and the milestone checklists, read when a task reaches them. The slice file's
other sections are read when the task names them, found by heading (`grep -n
'^##' docs/plan/slice-<n>.md`), never the whole file: a slice's records grow
with it, slice 10's to 187 KB (2026-12-15). A slice file is
tracked and a run directory is not, so a measurement a decision rests on
belongs in the slice file until the slice closes, then in the decision
(docs/documentation.md § How a document stays current).

Then read what the task needs, not whole directories. The sizes are what each
row adds to the default, measured 2026-11-20; a decision is read by id
(§ Product context).

| Task | Read | ≈ KB |
|---|---|---|
| Change a command or its response | docs/development/tools.md § The response; `uv run gpx-to-trip <command> --help --verbose`; docs/development/architecture.md; the module's docstring; the decisions its help names | 25–30 |
| Add a command | the row above, and docs/development/adding-a-tool.md with tools.md § How a command is built | 35–40 |
| Change product behaviour | docs/vision.md; docs/specification/index.md §1–8; the topic file or its entries by id; docs/trip-planning/procedure/index.md and the step's topic file it names | 35–90 |
| Add or amend a decision | docs/specification/index.md with its §9 table; the topic file; docs/documentation.md | 45–90 |
| Write or change tests | docs/development/testing/index.md and the section the test needs (§ 4 assertions, § 10 layout); the module's test file | 5–12 |
| Change a document | docs/documentation.md; that document | 8 + it |
| Change the planning workflow | the procedure step, by docs/trip-planning/procedure/index.md's step table, its step in .claude/skills/plan-trip/SKILL.md, its drawings in docs/development/workflow/, docs/trip-planning/run-layout.md; for a worker, docs/trip-planning/research-worker.md | 15–50 |
| Read a run's files | docs/trip-planning/run-layout.md; `scripts/measure/run_stats.py` for its sizes | 10 |
| Learn from past runs | docs/trip-planning/lessons.md | 3 |
| Set up the environment | QuickStart.md; README.md for what works | 12 |

docs/development/index.md lists the development documents and holds the
conventions; a module's design is in its docstring. Planned capabilities are
not necessarily implemented.

## Working approach

- Build small, runnable increments on the simplest model that covers the
  case; avoid speculative infrastructure. The simplest model has the fewest
  cases for every reader and later change. It is often not the smallest diff,
  and being cheap to build today is no reason to choose it.
- Test a behaviour change's premise before building it, and that includes its
  simplicity: list the cases it adds and removes, write the expected
  differences, then try it on recorded runs and on inputs they lack. An added
  case, or a difference not expected, reopens the decision: look for the rule,
  or the source of the value, that makes the case unnecessary. The depth
  follows the change (owner, 2026-11-23):

  | Kind of change | Before building | After building |
  |---|---|---|
  | A rule with interacting inputs (the merge, the floor, a pairing, what is asked) | the rule in a sentence, a sweep over its inputs with a column for each input the rule ignores, a replay; the owner decides what the rider sees or is promised | a replay; a dry-run case for an input shape no scenario holds; the as-built record |
  | A new field in a stored document or a response, or a new name for a thing shown | its readers listed by grep over `src/`, `tools/`, `scripts/` and `tests/helpers/`, each checked against the new case | a dry-run case carrying it through every command to the report and the graders |
  | A local fix (a severity, a deadline, a crash, a missing check) | one sentence in the task, its *Done when* an outcome | a test, a replay as verification, a few lines in the record |
  | The wording or detail of output that is told, never asked | none: the stated recommendation within the go | a line under *decided while building* |

  A change's claim is written before it is built, in two parts: what changes,
  as `--expect` patterns (testing § 6), and what keeps holding, as a property,
  a sweep's relation or a dry-run assertion named in its *Done when*. A change
  aimed at the model (the procedure, the skill, a field the planner reads)
  names a planner trial (testing § 5) as its proof, run on the owner's go, or
  says its effect is unproven until a live run.

  A *Done when* names outcomes and relations, never a figure a package
  version moves: those are measured once, in the as-built record. Slice 8e's
  merge passed its unit tests, 16 replays and 40,000 random days and was
  wrong until a sweep; its deadline task, a one-line change, carried figures
  re-measured three times. Slice 11a's off-ride items passed their tests and
  14 replays, and its closing run found the grader reading the new field as
  a pin and the checklist refusing the new names: the scenarios held only
  the shapes their riders had asked for, and the dry run (testing § 6) was
  given no case. Each *Done when* names the level that shows it (testing
  § 2), the lowest that can, and the outcome the rider sees, not only a
  tool's acceptance: slice 11a let `save-plan` accept a checklist item by
  the stop's shown name, its *Done when* «no refusal», and the report still
  read the stored name, the item losing its arrival.
- Inspect existing code and configuration before introducing conventions.
- Do not assume a library, function, or capability exists. Dependencies are
  in pyproject.toml; what is built is in PLAN.md. Read a file before relying
  on what it contains.
- Keep changes focused. Use a brief plan only when the approach is uncertain.
- Ask before materially changing scope, compatibility, cost, or privacy.
- Update relevant documentation when behavior or usage changes.
- Do not commit, push, publish, or perform destructive operations unless asked.

## Code boundaries

- Keep calculations, constraint validation, and exports in deterministic code.
- Keep core logic usable without an LLM or a specific agent framework.
- Use structured inputs and outputs at tool and persistence boundaries.
- Report unknowns as unknown. Never default a missing value to zero, and never
  supply a distance, a time, or a source the input did not provide. Missing
  elevation is the one modelled value: flat, with a warning (D-09).
- Persist trip state and sources outside conversation history.
- Keep coding instructions, runtime prompts, and harness configuration separate.
  The planning workflow's entry point, worker definitions, and permissions
  belong in `.claude/`; its shared procedure in docs/trip-planning/. Coordinator
  and worker behavior does not go into `src/`.
- Start simple; add delegation and abstractions only for demonstrated needs.

## Verification

- Use commands documented or configured in the repository; do not invent them.
- Add or update tests for changed behavior.
- Prefer offline fixtures for routine tests.
- Replay and experiment on a scratch copy of a run, read-only commands
  included (docs/development/testing/index.md § 6).
- Run a relevant scenario when changing an end-to-end workflow.
- Never weaken assertions or product constraints just to pass checks.
- Report checks actually executed, results, and anything left unverified.

## Repository hygiene

- Treat the repository as future-public.
- Never commit secrets, private GPX tracks, personal data, or private run artifacts.
- Respect third-party licenses and service terms.
- Do not enable paid services, new personal-data transfers, or external writes
  without authorization.

## Product context

Before changing product behavior, read docs/specification/index.md §1–8
(requirements, assumptions), then the topic file the change
touches, or single entries by id (`grep -n '^### D-85'
docs/specification/*.md`, then read from that line to the next `###` heading); and
docs/trip-planning/procedure/index.md with the step's topic file it names. Read neither
directory whole: the specification index's §9 says which file holds each
decision, and the procedure index's step table which file holds each step.

- Treat accepted requirements as constraints.
- Treat provisional assumptions as revisable, not established facts.
- Do not silently resolve open questions that materially change behavior.
- Update the specification when an approved change alters requirements,
  assumptions, or key decisions.
- A lesson in docs/trip-planning/lessons.md takes effect only where that
  lesson says it must land: a check in `validate`, a step in the procedure, or
  open. Implementing it elsewhere leaves it inert.
