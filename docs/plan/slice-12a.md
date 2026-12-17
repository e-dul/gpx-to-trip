# Slice 12a — the fifth consolidation: structure and maintenance

**Status: not started, and not designed yet.** A placeholder (owner,
2026-12-17) so the consolidation after slices 11, 11a and 12 is planned.
Its place in the sequence is PLAN.md § Slice order's: after slice 12, before
slice 13's recording and publication check.

## Why it is a slice

PLAN.md § Planning the next slice: a consolidation after every two or three
feature slices. Slices 11, 11a and 12 add the report's content core, its MD
and HTML renderers, and the stabilisation between them. This slice applies
slice 10b's structure work to what they add, so the package that slice 13
records and publishes has kept the shape 10b gave it. It changes no
product behaviour, which a replay over every scenario shows (testing § 6).

## What it would hold

A consolidation's standing work (PLAN.md § Planning the next slice):

- `tests/repo/test_doc_budget.py`'s warnings read, and its size
  distribution (built in slice 10b, batch 0) compared with 10b's figures.
- The closed slice files emptied and deleted into docs/plan/history.md.
- The planning load re-measured against slice 10b's figures, each growth
  named with its reason.

Slice 10b's kinds of work, re-run on what slices 11, 11a and 12 add, using
the tools 10b builds (slice-10b.md § *Scope triage*):

- The dependency table and definition map, recomputed: the modules with
  high fan-out and many lines.
- The layer allowlist: no entry added since 10b without its reason.
- `cli/` modules holding only parsing, the run's reads and writes, and the
  response.
- Modules under the size budget.
- The registers triaged by marks (docs/documentation.md § How a document
  stays current): docs/plan/engineering.md, docs/plan/future/,
  docs/trip-planning/lessons.md, the specification's entries.

## Tool candidates

- **A rewrite's coverage check** (owner, 2026-12-17; seen in slice 10b's
  rewrite by batch, the same day). A plan file or register rewritten in a
  new structure must keep every detail ("store discussions in full"). In
  10b's rewrite a scratch script compared the committed text with the new
  one for every `«…»` quote, code span and number: its first pass found
  four details lost (an owner quote with its context, a field example, a
  sample's version, a scope note), restored before the rewrite was
  reported. Needed once so far; it would replace reading the two versions
  side by side. Proposed, not built: a script under `scripts/repo/` taking a
  file and a git ref, printing what of the old text the new one lacks. Its
  first use would be this slice's register triage.

## What it deliberately leaves out

- Behaviour: any change a replay shows is a fault of the slice.
- The skill, the procedure and the workers' contract.

## Not decided

Its scope beyond the standing work, its tasks and order, and its *Done
when*, beyond the consolidation's own (PLAN.md § Planning the next slice):
the load re-measured, each growth named, the suite and the offline replays
passing as before.
