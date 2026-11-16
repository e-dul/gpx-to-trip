# Slice 8c — the second consolidation: engineering.md triaged, the load trimmed, closed slices removed, and the code-structure items built

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-14) so the commitment survives the session that made it. It runs
before slice 9 (PLAN.md § Slice order), as the consolidation slice the cadence
in PLAN.md § Planning the next slice calls for; that section also
names the registers to read and the shape this file takes once it is designed.

## Why it is a slice

docs/plan/engineering.md is the largest plan file (1,806 lines on 2026-11-14)
and grows with its done items still in it. docs/plan/slice-7g.md consolidates
the other documents and leaves this one out, because triaging it means
deciding item by item, and some items are code rather than prose. The code is
refactoring that changes no product behaviour, which is why it was moved out of
7g's documentation slice and into this one.

## What it would hold

- **The triage.** Each item in docs/plan/engineering.md is deleted if done,
  sent to the slice that fixes it or to docs/plan/future.md if open, or kept
  as a design note with the slice that will need it named.
- **The code-structure items**, in that file's § Code structure: *The handlers
  take the shape* (7g's former task 10, the 7e handlers included), then *The
  `cli_*` modules become a package*, and *`models` is one file — split it into
  a package by topic*.
- **The planning load trimmed further** (owner, 2026-11-14). docs/plan/slice-7g.md
  task 7.3 met a 100 KB target — SKILL.md and procedure.md at 96,535 bytes by
  7a's method — and stopped short of the first 70 KB target, because the rest is
  procedure §6 (14 KB) and §4 (8 KB), the contract text. Trimming resumes here
  without losing detail: the restatements of `D-` rules (cite the id), prose
  for steps the skill does not run (§7), what the tools already enforce. No §9
  obligation lost; re-measured by the same method.
- **Closed slice files removed** (owner, 2026-11-14): emptied by
  docs/documentation.md's rule and deleted, each leaving its line in
  docs/plan/history.md, as 7g did for thirteen. On 2026-11-14 that is
  docs/plan/slice-7g.md and docs/plan/slice-7.md, closed and not yet removed,
  and whichever slices close before this one starts.
- **PLAN.md reviewed again for smaller tasks** (owner, 2026-11-16). The
  milestone checklists hold open items too small to be a slice of their own —
  §3.5's interface pass (the naming convention, `command` on an unrecognised
  flag), and whatever else the review finds. Each is either picked up here,
  given to the slice that touches it, or named as left; PLAN.md's checklists
  are updated to say which.

## Not decided

Its order against slice 8, 8a and 8b. Whether the triage and the refactor
are one slice or two. Its *Done when*, which needs a request-level outcome
(PLAN.md § Planning the next slice) or a stated reason a refactor slice has
none.
