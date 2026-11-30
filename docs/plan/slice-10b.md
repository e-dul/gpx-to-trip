# Slice 10b — the fourth consolidation: the package's structure

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-30) so the commitment survives the session that made it. Its place in
the sequence is PLAN.md § Slice order's: after slice 10a, before slice 11, so
the restructuring runs under 10a's multi-day tests and slice 11 builds its
report core on the result.

## Why it is a slice

The package grew by command: a module per tool, the models gathered in one
package and later split by topic, helpers wherever their first caller was.
Some modules now hold more than one responsibility, value types sit outside
`models/`, model files carry utilities, and date and time handling is spread
over five modules. It is structure only: no command's response or document
changes, which a replay over every scenario shows (testing § 6).

## What it would hold

Owner's list, 2026-11-30; each item's current state measured that day.

1. **The dependency table first.** Per module its fan-in (package modules
   importing it), fan-out (package modules it imports) and lines, recomputed
   at the slice's start; the splits below are chosen from it. On
   2026-11-30: `stages` fan-out 13 and 1613 lines, `variants` 12, `discovery`
   and `ranking` 10; `research` 2299 lines, `stops` 2214, `cli/plan.py`
   1951; fan-in `result` 23, `places` 16, `pacing` and `geo` 11. High fan-out
   with many lines is where more than one responsibility is likeliest.
2. **A static architecture check.** `import-linter`, mollify and
   archunitpython compared on one contract (`models` imports nothing outside
   `models` and `result`), one adopted, its contracts run as a test.
3. **Direct imports, double-checked** (owner, 2026-11-30: not everywhere).
   `src/` imports models from their topic module (`from .models.stages
   import ...`) but for `cli/route.py`'s `MODELS`; 35 files in `tests/` and
   `scripts/` still import from `gpx_to_trip.models`. Which callers the rule
   is for, and whether `models/__init__.py` keeps its re-exports, decided
   here.
4. **Value types into `models/`.** `pacing`, `result` and `places` are close
   to models: value types with thin logic, `result` and `places` importing
   nothing from the package. Moved, with the logic beside a type only where
   it is a method of it; then the same search over the other modules for
   similar cases.
5. **Utilities out of `models/`.** On 2026-11-30: `models/request.py` 18
   validators, many the same line, list or quote check re-declared per class;
   `models/research.py` 9 validators, 10 methods, and two plain classes that
   are policy tables (`ResearchBudget`, `ClaimRule`, with `RESEARCH_BUDGETS`
   and `CLAIMS`); helpers called from outside (`list_items`,
   `candidate_id`). Proposed rule, § *Models, proposed*.
6. **`cli/places.py` split** (1424 lines) into the command and a core module
   without I/O; `cli/plan.py` (1951) the same.
7. **Date and time in one place.** Today in `clock`, `hours`, `schedule`,
   `stages` and `pacing`: an inventory of what each computes (sun times,
   opening hours, durations, zones, the day's clock), then merged.
8. **Script-only code out of the runtime.** Code only `scripts/` uses
   (`recorded`, five scripts and three package modules; `overpass_cache`, one
   of each) into a `gpx_to_trip.tools` subpackage, which item 2's check keeps
   the runtime from importing.

## Models, proposed

Not decided; the design starts here.

- **A field's own rule lives in its type.** `OneLine`, `BoundedText` and
  `OneLineList` already carry `max_length`; the one-line and bounded checks
  (`_one_line`, `_bounded_lines`, `_bounded_text`) join them as
  `AfterValidator`s, and a `DistinctList` type replaces `_check_distinct`
  and `_check_lines_distinct`. A model then declares no validator for a single field
  unless its message is the field's own (`mandatory_stops`' "ask the rider
  whether they meant one stop or two").
- **A model validator is for a rule across fields** (`_spare_time_lines_are_stops`).
- **A method stays when it reads only its own fields** (`declined_keys`,
  `start_time_for`, `ref`, `cited`); one that needs another document moves
  to the module that has both.
- **Policy is not a model.** `RESEARCH_BUDGETS` and `CLAIMS` go to the
  module that applies them (`research`), or a policy module if two do.

## What it deliberately leaves out

- Behaviour: any change a replay shows is a fault of the slice.
- The skill, the procedure and the workers' contract.

## Not decided

Its *Done when*, beyond a replay with no document differing and the tests
passing; the order of the items.
