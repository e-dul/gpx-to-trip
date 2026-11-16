# Slice 11 — the report emitted by code, written for the rider

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-16) so the commitment survives the session that made it. Its place in
the sequence is PLAN.md § Slice order's; PLAN.md § Planning the next slice
names the registers to read and the shape this file takes once it is designed.

## Why it is a slice

§9 says code emits the source register and the verification checklist "so none
of them can be omitted or paraphrased away". `save-report` writes the notice
and the section skeleton (`report.SECTIONS`) and warns on an unvalidated plan
(D-66); the register, the checklist and the day table are `TO WRITE` markers
the agent fills by retyping figures from the plan. Retyping is where run 2 of
slice 7e's arrival defect surfaced, and where slice 7f's run carried facts
from model knowledge into prose that no check reads. PLAN.md milestone 4.1's
`render-report` and *A report that reads as the rider's document* are the
unticked items.

## What it would hold

- **`save-report` emits the register, the checklist and the day table**:
  docs/plan/engineering.md, *`save-report` emits the register, the checklist
  and the day table* — one row per `Source`, one line per verification task,
  per day a figures table with each figure's class from the pacing's
  `sources`, arrivals buffer-free and the buffer once.
- **The register the report is written in** — what a rider is shown about
  provenance, and in what words, keeping measured, estimated and unverified
  apart (§9, docs/specification.md §2), without check codes, requirement ids
  or run paths on the page a rider takes on the ride.
- **A template** the command fills, so two runs produce comparable reports and
  no §9 obligation depends on the agent remembering it (D-16).
- **The figures the report reads, and the ones it must not recompute**
  (slice 8's triage, 2026-11-16). Both runs on the second route retyped the
  stop table from the plan and converted hours by hand ("4 h 22 min", "about
  16 km on"). Slice 8c's compact day (docs/plan/slice-8c.md § *Top priority*)
  is the per-day view the day table can be emitted from, and the day's
  `schedule.daylight` (D-75) is the only source of a sun time. Design the day
  table against those two rather than against the plan's raw documents. The
  confirmation run on 0.5.0 quoted the right sun times (07:12, 16:01, 16:38)
  but copied them into the prose by hand: the template is what should insert
  them.
- **Possibly the audit pass** from the rider's side: docs/plan/engineering.md
  § *The audit agent*. Judgement, so a delegated pass rather than a check.

## Not decided

Its order against slice 10 — a multi-day report has overnight areas to present,
which argues for 10 first. It comes after slice 9, whose single-day regression
coverage it builds against (owner, 2026-11-16). Whether the audit pass is in this slice or its own.
Its *Done when*, which needs a request-level outcome: at least, every figure
the report states is read from the plan, none retyped.
