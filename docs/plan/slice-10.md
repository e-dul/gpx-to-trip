# Slice 10 — multi-day: stages across days, and the overnight area between them

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-16) so the commitment survives the session that made it. Its place in
the sequence is PLAN.md § Slice order's; PLAN.md § Planning the next slice
names the registers to read and the shape this file takes once it is designed.

## Why it is a slice

Every run so far planned one day. `propose-stages` splits a route into days
(D-57) and a request carries `days` and per-day start times, but no run has
proposed more than one day, and nothing proposes an overnight area since
`propose-areas` was retired (D-61). Milestone 4's *Done when* is a complete
multi-day plan, and R-04 — overnight suggestions are areas, never an
accommodation offer — has no tool behind it.

## What it would hold

- **A multi-day run** over `example/multi-day.gpx` with
  `example/request.full.json` (three dated days, start-time overrides), driven
  through `/plan-trip` to a closed run.
- **An overnight area between days** (R-04): proposed by code from the
  discovery pass, stated as an area with what it offers, never as a property
  or a booking. Its relation to slice 8b's settlement category is to be
  settled first: an overnight area may be the settlement that slice states a
  decision over.
- **What docs/plan/engineering.md § *Multi-day: what to settle before it is
  built* lists**, each entry read before design: a loop track giving a place
  two positions, a position the rider gives relative to a day, a locked
  boundary (*day 2 ends in Nowy Sącz*), and time near the overnight area.
- **The buffer's shape across days**, if slice 8 has not settled it:
  docs/plan/engineering.md § *A buffer per day, flat whatever the day's
  length*.

## Not decided

Its order against slices 8a and 8b — the settlement work in 8b is the
likeliest prerequisite. It comes after slice 9, whose single-day regression
coverage it builds against (owner, 2026-11-16). Whether the overnight area is a new command or a
variant property of `propose-stages`. Its *Done when*, which needs a
request-level outcome (PLAN.md § Planning the next slice): at least, the
rider's locked boundary is in the plan or named as not served.
