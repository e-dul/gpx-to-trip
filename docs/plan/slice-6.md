# Slice 6 — the second research worker, and milestone 3 closed

**Status: not started. Designed.**

The smallest slice on the list, and the only one that closes a milestone.

## What the slice is for

Milestone 3's done-condition requires the skill to delegate "real research to
**two** focused subagents". One exists. PLAN.md § 3 records the second worker
as "the whole of what stands between here and this milestone being done" — and
now points here for it.

It is not bookkeeping. Slice 4 ran the two research purposes as one brief with
two bounds, deliberately, and recorded that splitting them across separate
workers is the better shape and the next slice's work. The reason is that the
cheap question eats the dear one: confirming café hours would spend the budget
that establishes whether a fortress is worth the detour.

## Why the premise is demonstrated rather than assumed

Slice 4's run spent both bounds in full and neither borrowed from the other —
**18 retrievals for the sights, 3 searches for the one service the day turns
on**. That is the evidence the purposes are separable in practice, not only in
principle. It also produced the finding that one pot would have buried:
Krzyżowa is *unschedulable*, a 90–120 minute tour arranged by email.

## The tasks

**1. Two worker definitions, each with its own depth and budget.** Sights deep,
services shallow — and "shallow" is usually none at all, because for food,
water and resupply the discovery pass has already answered the question the day
asks. A service is researched only where the day turns on it: one shop across a
long gap, a stretch whose only water is a single tap.

**2. Two results into the run, both through `save-worker-result`.** The model
boundary is the whole point and it already works: in slice 4 it validated 6
candidates, 14 sources and 12 unsuccessful searches and raised nothing. Both
definitions keep slice 4's fix — a worker refuses an output path inside a run
directory, so it cannot bypass the boundary even when the brief is wrong.

**3. The skill issues both briefs in one step**, with the per-purpose bounds
that procedure §5 already requires. Both workers run concurrently, because
that is what delegating twice already does and serialising them would be the
thing that has to be built. Nothing in the design argues for an order: the two
briefs share no input, neither reads the other's output, and no worker touches
the run — `research-places.md` refuses an output path inside a run directory
and the coordinator alone calls `save-worker-result`, so every write to
`events.jsonl` and `notes.md` is serialised through the coordinator whatever
the workers do.

What this does put on the slice: the coordinator has to keep the two results
attributable with both in flight, and has to report a worker that fails or
returns nothing without that silence being mistaken for the other's answer.
That is the part worth watching in the run.

**4. Nothing a worker recorded goes missing on the way to the plan.** The
check D-28 names: a worker result carrying unsuccessful searches or a
conflicting source against a plan carrying none is a dropped fact. It lands
here rather than in slice 5 because this is the slice where two results have
to be merged into one plan, which is where a fact is actually at risk of being
lost — with one worker there was nothing to drop it against. Severity `warn`:
a plan may legitimately carry fewer claims than were researched, but not fewer
failures.

**5. Run the slice**, same day, same request.

## Done when, all observable in the closed run

- **Two worker results are in the run**, each from its own definition, each
  written by `save-worker-result`, each with its own stated bound, and each
  attributable to its brief although both ran at once.
- **Neither worker's budget was spent on the other's purpose**, readable from
  the two results rather than asserted.
- **Milestone 3's done-condition holds in full** — this is the clause that has
  been outstanding since the milestone was written.
- **Every unsuccessful search and conflicting source in either worker result
  reaches the plan**, and the new check says so rather than a reader checking
  by hand.
- A plan still cites its sources, `validate-plan` exits `0`, and the run closes
  `complete`.

## Deliberately not in this slice

- **Anything that makes the concurrency explicit machinery.** The two workers
  run at once because that is the default; this slice adds no scheduling, no
  fan-out abstraction and no dependency graph. docs/plan/engineering.md
  § Runtime and integration keeps *Add parallel execution where it provides
  practical value* for the case where something has to be built — a third
  worker, a dependency between purposes, or a budget shared across workers.
- A third worker, the audit pass, and research-evidence snapshots.
- Any change to what research is *for*; this slice changes who asks, not what
  is asked.
