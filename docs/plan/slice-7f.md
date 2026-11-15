# Slice 7f — two decided rules, the open findings, and the test suite's layout

**Status: built, awaiting its closing run (2026-11-14).** Every item is done
and committed (`7cf23f7`); § *How to close it* is what is left. Created 2026-11-09
as a destination for what slice 7c's dissolution and the slice-7a map left
over (docs/plan/history.md); triaged 2026-11-14, when four entries that later
work had settled were dropped and one moved to docs/plan/engineering.md. Its
place in the sequence is PLAN.md § Slice order's. The letter is identity, not
sequence.

It holds two kinds of work and says so: two rules the owner decided on
2026-11-06 that need a home in the procedure and the tools, and the findings
no other slice took. The test suite's layout is the third part, added
2026-11-14.

## How to close it

Left on 2026-11-14 to pick up later. In order:

1. **The closing run** (PLAN.md: a slice ends in a run). The owner drives it,
   because §4.1 is an exchange with the rider. One single-day request with a
   `max_day_duration_h` and sights on the route, through `/plan-trip`. Look
   for: the §4.1 exchange — the coverage and the named heavy spend, D-65's
   readings, every `ask` day in one exchange; a decline landing in `interests`
   in a new request version, never `locked_decisions`; `spare_time` in the
   `propose-stages` and `adjust-variant` responses; `fee` among a place's tags
   in `places-<NNN>.json`; `validation/validation-<NNN>.json` written by
   `validate-plan --run` and no `report_plan_unvalidated` on the report. Its
   findings are slice 8's first register.
   - **Run 2026-11-15** (Bardo–Świdnica, one day, `max_day_duration_h` 8 to a
     17:00 train): closed `complete`, plan v3 accepted. Its findings are
     docs/plan/slice-8.md § *Found by slice 7f's closing run*; L-12 is its
     lesson. On D-67: the rider declined two single places by name, Bardo
     basilica and Kościół Pokoju; both reached `interests` in request v2 and
     stayed out of both research plans; nothing was declined by kind. The
     owner's verdict: consulting before research keeps the rider involved and
     means fewer correction rounds — one round after the report, which added
     the two palaces the first pass's budget had not reached.
2. **Empty this file** (docs/documentation.md § *A slice closes by emptying its
   file*). The measurements are in D-66, D-67 and D-68 already. Move:
   § *The decided rules*' "What slice 8's run is to show" to
   docs/plan/slice-8.md § *What it tests*; the buffer-free end time left open
   under the spare-time rule to docs/plan/engineering.md § *A buffer per day,
   flat whatever the day's length*; anything the closing run found to its
   owning slice. Multi-day and R4 have moved already.
3. **Fix what cites this file**, or `test_every_cited_plan_file_exists` fails
   once it is gone: docs/plan/engineering.md § *A buffer per day…* (cite D-68
   instead); docs/plan/slice-7g.md, two places (point at
   docs/plan/history.md); PLAN.md § Slice order (drop 7f) and § Next action
   (slice 8 next).
4. **Delete the file and add its row to docs/plan/history.md**: what it was,
   last changed, the commit holding its full text, and D-66–D-68, with the
   closing run's id as slice 7b's row has one.
5. `uv run pytest` and `uv run ruff check .`.

## The decided rules

Each was argued by a pass and decided by the owner on 2026-11-06.

- [x] **The subtraction checkpoint — experimental.** *Finding*: pass 1 spent 4
      of 12 retrievals on the Świdnica tower, deselected it once research came
      back, and gave the three free outdoor candidates matching the rider's
      interest in viewpoints none. *Built 2026-11-14 as D-67*: procedure §4.1,
      SKILL.md step 4.1, no code. The agent names what research would cover and
      the places it would spend most on, and asks what to leave out; a decline
      goes to `interests` in a new request version. Every part that changes a
      research tool or model, and the addition half, is docs/plan/slice-8a.md's.
      - **Where it sits differs from the design**, which said §3.2, after §3:
        `save-research-plan` runs at §5 on the chosen days, and D-65's readings
        come from `propose-stages`, so the question point is after §4 — the
        same point as the spare-time question. The three are one exchange,
        §4.1, rather than two.
      - **What slice 8's run is to show**, for slice 8a's stage 4: what a rider
        declines — single places or kinds; whether a decline in `interests`
        holds through stages and adjustment; whether the general question with
        the named heavy spend gets an answer the agent can act on.
- [x] **A day with spare time asks the rider whether to fill it.** Widened from
      "an activity at a day's end is offered" (owner, 2026-11-14). *Built
      2026-11-14 as D-68, package 0.3.2*, with the worked D-39 example in the
      entry: `stages.spare_time`, returned per variant by `propose-stages` and
      `adjust-variant`; asked at procedure §4.1; the §9 report rule and
      `report.SECTIONS` say what the buffer means only on a `suggest` day.
      - **The room is measured with the buffer included**, correcting the
        design, which measured slack without it: with the buffer left out, a
        day under one buffer of slack already passes `max_day_duration_h` once
        the buffer is counted, so `suggest` would have fired only on days
        breaking the limit. The owner's wording — "ends before the deadline even
        with buffer included" — is what is built.
      - **A key of its own, `spare_time`, not `readings`**: readings are stops
        with alternatives, the room is per day, and one list of two shapes
        would have to be told apart by every reader.
      - **The buffer is still stated once per day.** The design said not to
        state it where it changes nothing, but `finish_time` and
        `day_end_time` include it, so an unstated buffer is an hour the reader
        cannot see — the mixed-convention fault §9 exists to prevent. Leaving
        it out needs a buffer-free end time from code; open, with
        docs/plan/engineering.md § *A buffer per day, flat whatever the day's
        length*.
      - **Multi-day is not decided here**: docs/plan/engineering.md
        § *Multi-day: what to settle before it is built*.
- [x] **`fee` joins `survey.KEPT_TAGS`** (owner, 2026-11-14). In the Overpass
      answer already, so no query or cache entry changes. Built 2026-11-14,
      package 0.3.2.

## Open findings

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

- **`R4`, no `.claude/settings.json`** — moved to docs/plan/slice-8a.md
  § Carried in on 2026-11-14 (owner): the controlled brief draws the same
  boundary, and permissions set before it would be rewritten.

- **A check per entry.** A check for every finding would make `validate-plan`
  the place every lesson lands, which AGENTS.md § Product context rules out: a
  lesson takes effect only where it says it must.
- **The controlled brief and the research funnel** — docs/plan/slice-8a.md.
- **`R2`, decisions at function level** — docs/plan/engineering.md § *The
  decision register, and why it is not a document*.
