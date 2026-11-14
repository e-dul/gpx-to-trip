# Slice 8c — engineering.md triaged, and its code-structure items built

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-14) so the commitment survives the session that made it. It runs
before slice 9 (PLAN.md § Slice order); PLAN.md § Planning the next slice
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

## Not decided

Its order against slice 8, 8a and 8b. Whether the triage and the refactor
are one slice or two. Its *Done when*, which needs a request-level outcome
(PLAN.md § Planning the next slice) or a stated reason a refactor slice has
none.
