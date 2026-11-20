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
  apart (§9, docs/specification/index.md §2), without check codes, requirement ids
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
- **Report prose checked against the plan** (moved from
  docs/plan/engineering.md, 2026-11-20). In `20261114T144756Z-single-day` a
  hand-estimated passing time reached v1 and was caught only on rereading. A
  day table emitted from the plan keeps a retyped time out; whatever prose is
  left unchecked after it is this item. The sources half is built (D-56,
  `sources_filled`).
- **Possibly the audit pass** from the rider's side: § *The audit agent*
  below. Judgement, so a delegated pass rather than a check.

## Not decided

Its order against slice 10 — a multi-day report has overnight areas to present,
which argues for 10 first. It comes after slice 9, whose single-day regression
coverage it builds against (owner, 2026-11-16). Whether the audit pass is in this slice or its own.
Its *Done when*, which needs a request-level outcome: at least, every figure
the report states is read from the plan, none retyped.

## The audit agent

Moved from docs/plan/engineering.md § *What the runtime sketch held* on
2026-11-20 (owner's triage); the rest of that section was dropped.

**Status: designed in the sketch, never built, and it needs a procedure
sign-off before it can be.** D-16 records *that* the audit pass is judgement
rather than a check and why; what follows is the part D-16 does not carry.

**Why it is a separate context, which is the whole point of the role.** It
reads the saved plan and the run directory, not the planning transcript.
Procedure §7 warns that revision biases the evidence toward the set researched
first; an auditor that watched the plan being built inherits that bias, and one
reading only what the run recorded is what makes the warning operable rather
than a sentence in a document.

**Pass 1, at §7.** In: the assembled plan, the request it answers, the run
directory, and docs/trip-planning/lessons.md. Out: the assessment §7 requires —
what was examined, what it found, what it changed, what it deliberately left —
plus one of §7's three outcomes.

**Pass 2, after §9.** In: the same, plus the persisted plan version and the
rendered report. It audits the report against the plan and the request: does
the report describe the plan it came from; are the notice, the source register
and the verification checklist present; does each figure carry the provenance
class it was assigned where it arose; does the report say which round the plan
comes from and which days rest on inherited research or on none. The purpose is
to catch there what would otherwise return as a §10 correction.

**Pass 2 is bounded, and the bound is load-bearing.** Its outcome is either
"the report stands" or discrepancies recorded against the plan for the rider to
see. It never re-enters §4. §7 and §8 already permit at most one restaging
round each, and a third loop after the plan is saved would break that bound.

**Pass 2 has no home in procedure.md, and that is the blocker.** §9 ends at
save-and-report and §10 begins at the rider's correction. Adding a review pass
after §9 changes the procedure's structure and the ownership of §9 — and the
procedure was signed off on 2026-11-01 as the ten-step version with its
per-step contract, so a structural change of this kind needs a fresh sign-off
rather than an edit. It blocks nothing current: the pass is PLAN.md 4.1 work.

**Where the assessment is persisted is unsettled, and it has to be settled
before the auditor can do more than advise.** `append-note` writes prose and
D-06c forbids prose holding state the coordinator then acts on. Nothing in
`models.py` fits: `Plan` carries `open_questions` and `verification_tasks` but
no assessment, and `WorkerResult` is shaped for candidates and sources. Either
a model gains an assessment record or the audit result becomes an artifact of
its own with a model behind it.

**Its permissions** (the sketch's permission surface): read `runs/` and the
deterministic checks; no write path to the plan, the request, or the report
it is judging — an auditor that can fix what it found removes the boundary
its role exists to create.
