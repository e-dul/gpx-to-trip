# Slice 7f — two decided rules, three open findings, and the test suite's layout

**Status: next after slice 7b closes (owner, 2026-11-14).** Created 2026-11-09
as a destination for what slice 7c's dissolution and the slice-7a map left
over (docs/plan/history.md); triaged 2026-11-14, when four entries that later
work had settled were dropped and one moved to docs/plan/engineering.md. Its
place in the sequence is PLAN.md § Slice order's. The letter is identity, not
sequence.

It holds two kinds of work and says so: two rules the owner decided on
2026-11-06 that need a home in the procedure and the tools, and three findings
no other slice took. The test suite's layout is the third part, added
2026-11-14.

## The decided rules

Each was argued by a pass and decided by the owner on 2026-11-06.

- [ ] **The subtraction checkpoint**, between §3's cheap pass and §5's dear one:
      the rider is shown the candidates the planner already selected, each with
      what is *not* known about it, and asked only which of them not to spend
      on. Nothing is ranked. The **addition** half stays with
      docs/plan/slice-8a.md. `selected_by` on `ResearchCandidate`, without which
      the checkpoint can never be checked, is already built (`models.py`,
      tested in `test_models.py`). *Finding*: pass 1 spent 4
      of 12 retrievals on the Świdnica tower, deselected it once research came
      back, and gave the three free outdoor candidates matching the rider's
      interest in viewpoints none. It does not wait on `rank-candidates`: the
      list shown is the planner's own selection. procedure § *Reading user
      input* licenses a question at §3. D-65's question about a rider's stop
      whose place does not serve its purpose is asked at the same point, before
      research; the two can be one exchange with the rider.
- [ ] **An activity at a day's end is offered.** D-39 settles where its time
      goes, and D-58 lists the dense stretch a day ends in; nothing offers time
      there when the day has slack before its end. Pass 1 left an hour
      unscheduled at the densest stretch on its route (km 63.0–64.7, 193
      candidates, 150 per kilometre against a mean of 9.67) and filed it as an
      `alternatives` entry under a stop 45 km earlier. A worked D-39 example is
      what the pass asked for alongside the rule.

## Open findings

- [ ] **`R4` — no `.claude/settings.json`**, although AGENTS.md § Code
      boundaries says the planning workflow's permissions belong in `.claude/`.
      The workers' tools are set in their definitions; the coordinator's are
      not set anywhere. May move to docs/plan/slice-8a.md, whose controlled
      brief is the same boundary.
- [x] **`FLW-08/09` — a validation verdict is bound to nothing.**
      `validate-plan` writes no artifact and records no plan version, and
      `save-report` takes the run's newest plan without asking whether that
      version was validated
      (`cli_plan.py`, `_handle_save_report`). So a report can name a plan
      whose checks never ran, or ran on an earlier version. From the external
      review of 2026-11-08. *Built 2026-11-14 as D-66, package 0.3.1*: the
      verdict is a run document bound to its plan version, and `save-report`
      warns (`report_plan_unvalidated`) on a plan version without a passing
      one.

## The test suite's layout

Added 2026-11-14 (owner). The 36 test files sit flat in `tests/` and are four
kinds: module tests (24), CLI tests (six `test_cli_*.py` and
`test_traceability.py`), repository checks (`test_architecture`,
`test_documentation`, `test_doc_budget`, `test_skill_commands`) and one script
test (`test_bench_endpoints`), beside `conftest.py`, `cli_helpers.py`,
`place_helpers.py` and `fixtures/`.

- [x] **Group them by kind**: `tests/unit/`, `tests/cli/`, `tests/repo/`,
      `tests/scripts/`, the helpers in `tests/helpers/`, `conftest.py` and
      `fixtures/` where they are. Moved with `git mv` so history follows;
      `pythonpath = ["tests"]` in `pyproject.toml` so the helpers import from
      any folder; no assertion changes. docs/development.md § Testing updated.
- [x] **The repository checks run by default and are easy to skip**: a `repo`
      marker on `tests/repo/`, so `uv run pytest -m "not repo and not network"` leaves them
      out, documented beside the commands in CLAUDE.md and QuickStart.md.
- [x] **Every package module has its own test file** (the slice-7a map's
      `R5`): `research` (1,016 lines, the §5 funnel) and `cli_support` are
      tested only through the CLI today. docs/development.md § Testing already
      states one test module per package module; a check in `tests/repo/`
      makes it fail rather than read.
- **Not with it**: splitting the large files (`test_cli_plan.py` is 2,002
  lines). Move first, split afterwards if needed, so the history stays
  readable.

## Dropped on 2026-11-14, and where each went

- **A relocated stop read against what is near it** — built by slice 7b (D-65).
- **`S7`, hand-written documents with no prescribed location** — SKILL.md now
  names a path for every draft, and `save-request` recording an outside path is
  deliberate (`cli_run.py`, the comment above `write_revision`). What is left —
  a draft overwritten at its fixed path — is docs/plan/engineering.md § *What
  the closing run of slice 7e found*.
- **`S8`, `notes.md` and `events.jsonl` write-only** — `close-run` reads the
  event log (D-61); notes are for people (procedure § Working notes).
- **`R3`, the Overpass cache outside the run** — decided by D-20: every run
  keeps its own raw responses, and each source carries the cached answer's age.
- **`R10`, run directories the map did not cite** — the map is deleted, and a
  run's evidence is its own (D-06d).

## Deliberately not here

- **A check per entry.** A check for every finding would make `validate-plan`
  the place every lesson lands, which AGENTS.md § Product context rules out: a
  lesson takes effect only where it says it must.
- **The controlled brief and the research funnel** — docs/plan/slice-8a.md.
- **`R2`, decisions at function level** — docs/plan/engineering.md § *The
  decision register, and why it is not a document*.
