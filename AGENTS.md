# Development instructions

## Project context

GPX to Trip (`gpx-to-trip`) is an experimental, agent-assisted cycling
trip planner.

These instructions are for agents developing the repository, not agents
executing trip planning.

- Read docs/vision.md for what the project is for and what counts as a good
  plan; its non-negotiables outrank any feature.
- Read README.md for current status and setup.
- Read PLAN.md § Orientation and § Next action, if present, for the state of
  the code and the active slice. That is the whole of what a session needs by
  default. The rest of the file is the milestone checklists, read when the
  task at hand reaches them, not up front.
- The working detail is under docs/plan/: slice-<n>.md per slice, engineering.md
  for design notes awaiting the slice that needs them, future.md for V1.1 and
  beyond. Read the active slice's file; the others when the work reaches them.
  A slice file is tracked and a run directory is not, so a measurement
  a decision rests on belongs in the slice file until the slice closes, then in
  the decision (docs/documentation.md § How a document stays current).
- See docs/development/index.md for the conventions and the development
  documents, each read for its task: architecture.md (modules, dependency
  direction, the flow of a run), tools.md (the commands), testing.md (the
  testing approach and the suite's layout). A module's design is in its
  docstring.
- See docs/documentation.md for which document a rule belongs in; a rule
  stated in the wrong layer is inert or contradicted.
- See QuickStart.md for setup, and docs/development/tools.md for the commands:
  what each reads, writes and implements, and the response envelope.
- See docs/trip-planning/procedure.md for the intended runtime behavior.
- See docs/trip-planning/lessons.md for what runs taught us about plan quality.
- Planned capabilities are not necessarily implemented.

## Working approach

- Build small, runnable increments; avoid speculative infrastructure.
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
  supply a distance, a time, or a source the input did not provide.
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
(requirements, assumptions, open questions), then the topic file the change
touches, or single entries by id (`grep -n '^### D-85'
docs/specification/*.md`, then read from that line to the next `###` heading); and
the relevant part of docs/trip-planning/procedure.md. Do not read the whole
directory: the index's §9 says which file holds each decision.

- Treat accepted requirements as constraints.
- Treat provisional assumptions as revisable, not established facts.
- Do not silently resolve open questions that materially change behavior.
- Update the specification when an approved change alters requirements,
  assumptions, or key decisions.
- A lesson in docs/trip-planning/lessons.md takes effect only where that
  lesson says it must land: a check in `validate`, a step in the procedure, or
  open. Implementing it elsewhere leaves it inert.
