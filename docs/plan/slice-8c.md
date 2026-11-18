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

## Top priority: the tools slice 8's runs did without (owner, 2026-11-16) — **done**

**All five built 2026-11-17, package 0.6.0**, before 8a (owner), so 8a's run
measures research rather than hand arithmetic. Every run on the second route
had done these by ad hoc Python or by hand — a figure or a decision the agent
produced outside the tools, the class of fault the skill's "do not retype a
figure" names. Each response is described in QuickStart.md, and each design
note in docs/plan/engineering.md is ticked. **Not yet shown in a run:** that
8a's run opens no stage or adjustment document by script and quotes no figure
it worked out itself.

- [x] **A compact day in the stage responses.** `propose-stages` and
  `adjust-variant` return `days`: clock times, durations in minutes and as text
  to quote ("4 h 22 min"), and a row per stop — `break_id`, name, kind, km,
  arrival, minutes, who placed it, reach cost, `within_budget`, hours reading.
  A rule break is named by `break_id` (day, kind, riding-time mark), which
  holds when a rider stop absorbs an earlier break and replaces the break
  number adjustments used. Was: both runs read the 110 KB `stages-v<N>.json`
  with scripts and put "4 h 22 min", "~45–60 min of stops", "~10:25" in front
  of the rider by hand.
- [x] **The candidates in reach of a break.** `query-break --break <break_id>`:
  what the break could take, with reach cost, weight and hours at its arrival.
  `query-places` answers by stretch; this answers by break.
- [x] **`validate-plan`'s checks readable as returned.** Each check is
  `{check, outcome, message, detail}`. Was: keyed `code` and `status`, read by
  nobody, so the runs opened `validation/validation-00N.json`.
- [x] **A request correction as a delta.** `save-request --amend` with a
  `request-amendment`: only the changed fields, each with its words; a changed
  value without them is refused (D-42, amended). Was: request v2–v5 of the
  second run patched from the previous record.
- [x] **Settle one stop line.** `settle-stop <candidate_id> --place TYPE/ID`
  or `--position KM`, through `save-stop-candidates`' checks. Was: outcomes
  rewritten in the whole stop-candidates document three times.

## High priority, from slice 8's triage (owner, 2026-11-16)

Findings of the second route's runs that cost every run noise or context and
change no planning rule. Each is small; together they are why they are here
first rather than last.

- **Warnings carried every round.** `claims_have_sources` warns on a rider's
  own position stop — the Old Town walk, the Bardo and Świdnica walks, "1.5h
  to walk around Świdnica" in slice 7e's run 2 — which has nothing to cite by
  nature ([validate.py:545](../../src/gpx_to_trip/validate.py#L545)), and
  `claims_verified_or_leads` warned on 5–7 entries a plan because D-29 asks
  for an official source covering the ride date and no rural shop or sight on
  the second route publishes one. Both are true and both teach a reader to
  skip warnings. Exempting a rider's line by inference (a `candidate_id` and no
  discovered place) is one more assumption about what a stop is; to consider:
  a rider's line as a source of its own kind, against an exemption in the
  check (owner, 2026-11-14; moved here from slice 8a (docs/plan/history.md)).
- **A stop's name falls back to the request line or the reading.** The plan
  carried "5 min at the viewpoint at km 42.2", and "Zawonia" for a Dino.
- **A worker's sources carry `retrieved_at: null`, and Wikipedia is tier
  `unknown`**, where docs/plan/engineering.md § *Wikipedia as a funnel stage*
  has it `crowd_sourced`. The worker definitions say both, and
  `save-worker-result` warns on a missing `retrieved_at`.
- **The context a run spends.** The second route's second run reached about
  230k tokens: about 45k fixed (procedure.md read whole at 1138 lines, the
  skill, seven schema dumps), an unfiltered places dump of about 8k, stages
  and plan dumps of about 15k across three rounds, and about 25k for the
  correction. What grows with the route is discovery's bins and gaps, the
  places listing (`places-001.json` 411 KB for 1489 places), the stage
  document (`stages-v*.json` about 110 KB a day) and every correction round.
  `query-places` and D-73 cut the places side; what is left is reading the
  procedure by section, a plan summary in place of file dumps, and
  docs/plan/engineering.md § *Preprocess the run's large documents*.
  **There is no baseline yet**: the confirmation run on 0.5.0 could not
  measure the coordinator's context, because nothing in a run records it
  (docs/plan/engineering.md § *Profile where a run's tokens go*). Its two
  workers reported 65k and 41k tokens in their completion notices. The first
  task here is a figure a run can record — the harness's own session usage
  read at close, as a note — so the cuts have something to be measured
  against.

## Not decided

Its order against slice 8, 8a and 8b. Whether the triage and the refactor
are one slice or two. Its *Done when*, which needs a request-level outcome
(PLAN.md § Planning the next slice) or a stated reason a refactor slice has
none.
