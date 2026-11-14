# Slice 7f — the rules that only need a home, and what no register disposed of

**Status: created 2026-11-09 as a destination, not a design.** It holds what
slice 7c (docs/plan/history.md)'s dissolution left over and what
the slice-7a map (docs/plan/history.md) found that neither alignment slice takes. Runs after
slice 7d (docs/plan/history.md) and slice 7e (docs/plan/history.md), and is deferrable against
slice 8 (PLAN.md § Slice order). The letter is identity, not sequence.

**Three of its entries are decided rules needing a home; the rest are triage.**
That is two premises in one file, and it says so rather than pretending one
covers both. Which of them become one slice, and in what order, is decided when
slice 7a (docs/plan/history.md)'s registers are written — several are a register row
whose answer is the work.

## The decided rules

Each was argued by a pass and decided by the owner on 2026-11-06. The finding
behind each, moved here when slice 7c's file was deleted (docs/plan/history.md):

- [ ] **The subtraction checkpoint**, between §3's cheap pass and §5's dear one:
      the rider is shown the candidates the planner already selected, each with
      what is *not* known about it, and asked only which of them not to spend
      on. Nothing is ranked. The **addition** half stays with
      docs/plan/slice-8a.md. `selected_by` on `ResearchCandidate`, without which
      the checkpoint can never be checked, is built (slice 7d task 12).
      *Finding*: pass 1 spent 4 of 12 retrievals on the Świdnica tower,
      deselected it once research came back, and gave the three free outdoor
      candidates matching the rider's interest in viewpoints none. Nothing is
      ranked because the list shown is the planner's own selection, so it does
      not wait on `rank-candidates`. procedure § *Reading user input* already
      licenses a question at §3, and no skill has asked one.
- [ ] **An activity at a day's end is handled by its own rules.** D-39 settled
      where its time goes; what is unsettled is the offer. §6 says to offer an
      area against a named visit and nothing about an area at a day's end with
      slack in front of it, so pass 1 left an hour unscheduled at the densest
      stretch on its route (km 63.0–64.7, 193 candidates, 150 per kilometre
      against a mean of 9.67) and filed it as an `alternatives` entry under a
      stop 45 km earlier. A worked D-39 example is what the pass asked for
      alongside the rule.
- [ ] **A relocated stop is read against what is near it.** The arithmetic half
      is P4, already decided; what is here is that nothing asks what the new
      position is near. *Finding*: pass 1's 2.0 h meal mark sat at km 23.26 at
      the 16 km/h default and at km 27.08 at the rider's 20 km/h — out of the
      village holding the route's only four restaurants and into a convenience
      shop. Honouring the rider's own figure cost them lunch. Overlaps docs/plan/slice-7b.md and
      slice 7e (docs/plan/history.md) task 14 — whichever runs first, the other reads its
      result, and this entry is the reporting rule, never a move (D-31).

## The triage the slice-7a map (docs/plan/history.md) left

Each is a finding the map measured and no other slice took. Full statement and
citation: slice x (docs/plan/history.md) § *What the slice-7a map (docs/plan/history.md) found and this file does
not carry*, from which these were moved on 2026-11-09.

- [ ] **`S7` — three hand-written documents have no prescribed location**, and
      `save-request` persists the path of one of them unwarned
      ([cli_run.py:252](../../src/gpx_to_trip/cli_run.py#L252)).
- [ ] **`S8` — `notes.md` and `events.jsonl` are write-only inside the
      package**, and both are load-bearing in SKILL.md's Done-when.
      `Run.events()` has no caller outside tests.
- [ ] **`R3` — the Overpass cache is a node no map holds.** `.cache/overpass`
      sits beside `runs/`, shared across runs: evidence enters a run from a store
      the run does not hold.
- [ ] **`R4` — the harness side is a black box**, and there is no
      `.claude/settings.json` although AGENTS.md § Code boundaries says
      permissions belong in `.claude/`. May belong to docs/plan/slice-8a.md,
      whose controlled brief is this boundary.
- [ ] **`R5` — `tests/` is unmapped**, and `research` (787 lines, the §5
      funnel), `day` and `cli_support` have no test file of their own. It
      mattered less when slice 7a (docs/plan/history.md) task 1 ended in a test; with that
      test cancelled it is the open guard question.
- [ ] **`R10` — 23 run directories exist and the map cites two.** What the rest
      can still be compared on is unstated.
- [ ] **`FLW-08/09` — a validation verdict is bound to nothing.**
      `validate-plan` writes no artifact and records no plan version
      ([cli_plan.py:1113](../../src/gpx_to_trip/cli_plan.py#L1113)), and
      `save-report` takes the run's newest plan without asking whether that
      version was validated ([cli_plan.py:1145](../../src/gpx_to_trip/cli_plan.py#L1145)).
      So a report can name a plan whose checks were never run, or ran on an
      earlier version. From the external review of 2026-11-08, the one item
      of it no slice held when it was triaged on 2026-11-11.

## Deliberately not here

- **A check per entry.** slice 7c (docs/plan/history.md) § *What it must not become*
      states the reason and it carries unchanged.
- **The controlled brief and the research funnel** — docs/plan/slice-8a.md.
- **`R2`, the function level.** It is slice 7a (docs/plan/history.md) task 3's input, not
  a slice of its own: a judgement sits in a function and the decision register
  cannot be built at module granularity.
