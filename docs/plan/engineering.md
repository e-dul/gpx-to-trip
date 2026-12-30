# Engineering improvements

Design notes for work not yet begun, each waiting for the slice that needs it.
Reference material, not a reading list. PLAN.md § Where the rest of the plan
lives says when this file is read.

A note here is deleted once the work is built and the reasoning has become a
`D-` entry (docs/specification/index.md §9 lists them). Restating it afterwards is the
duplication docs/vision.md forbids.

Prioritise these when they solve problems encountered during real runs,
rather than building them all in advance.

**Scope** (owner, 2026-12-29). V1 closed at 1.0.0, so V2 is the base
scope: a note here is engineering detail for work V2 takes, or one no version
holds yet. V3 is the next candidate for what V2 leaves. The items themselves
stay in their version's file (docs/plan/future/v2.md, its slices first and
then by category; V3 and later the other files of docs/plan/future/); a note
here names the item or slice it serves rather than restating it. A tag on a
heading covers what is under it.

- **[V2]**: a V2 category or slice holds the work the note serves.
- **[V2?]**, **[V3?]**: the owner's call, the tag being the recommendation and
  its reason the topic's last line or the line under its heading.

## Observability and reuse [V3]

The run event log exists (D-06a) and is the evidence the items below need.
*Reuse a previous run's worker results* is V3:
docs/plan/future/v3.md § *Reusing a previous run's worker results*; the token profile is V3 too: docs/plan/future/v3.md § *What can leave the planner's context mid-run* (*Profile where a run's tokens go*).

## Proof that a change has its intended effect [V2]

Owner, 2026-12-29: unit tests check what the code delivers; the assumption
behind a change may still not give the effect it was made for. Serves v2.md
§ 3 *Testing and evaluation*; first used by slice 17.

**Today.** A sweep proves a rule's relation over its input range and keeps
it once accepted (merge: 234 of 1,106 cases broken on 0.26.0, none on
0.27.0). `replay_versions.py --expect` proves a change makes the named
differences and only those, on the scenarios' inputs with decisions
scripted. A dry run covers a shape no scenario holds; a strict expected
failure reproduces a live fault before its fix. These still let slice 8e
(16 replays) and 11a (14 replays, three faults at its closing run) through:
evidence held only for the inputs it covered.

**Gaps.** (1) A task's claim is prose and a shell argument, lost after the
run, so a later change can undo it unseen. (2) Nothing checks that every
difference in a slice was claimed. (3) A change aimed at the model (the
procedure, the skill, a field the planner reads) has no proof below L2a/L3,
since L1 scripts the decisions. Agreement with the world (testing § 1) stays
with probes and closing runs.

**Proposal.** A duty on each change, not a level: testing § 2's levels are
what is real and what is controlled, and proof is a relation across them.

- **A task's claim has two parts**, written before it is built: what changes,
  as `--expect` patterns; what keeps holding, as a scenario property, an
  accepted sweep relation or a dry-run assertion, named in *Done when*.
  Patterns are not stored past the change, since the next version moves their
  ref; what must last is a property.
- **A slice closes on one replay against its start**: `--ref` the previous
  slice's closing commit, every task's patterns given. A difference no task
  claimed fails it; a pattern that matched nothing is a claim not shown. A
  structural slice gives no patterns. `--expect-file` reads them from the
  slice file's block.
- **A model-facing change names an L2a case as its proof**, k trials before
  and after on the owner's go. Until planner cases are cheap (v2.md § *Test
  levels: from slice 10a's close*), it states its effect unproven below L3
  and the closing run's review checks the claim.

**Lands in** testing § 6 (*Two versions*: the slice-close replay), AGENTS.md
§ Working approach's table (the claim in both columns), PLAN.md § Slices (a
slice's *Done when* holds the replay) and the `review-run` skill (claims
checked against the run); `--expect-file` in `replay_versions.py`. Cost: one
offline replay per slice close, about 2 × 50 s. *Rejected:* a level of its
own; stored pattern files per scenario; mutation testing (v3.md), which
measures the tests, not a change's effect.

## Two stops of one kind on a day [V2?]

Watched, not planned (owner, 2026-12-30): built only if it happens again. Each run
review looks for it in the dialogue, a rider's words that name a stop by its kind
and a correction after them, and adds the run here.

**Seen once**, `20261230T112847Z-multi-day-short`. Day 2 held Grodzisko Kędzie and
Grodzisko Lechitów-Sądowel, both shown as «(archaeological site)», one the rider's
and one the planner's rest. «drop archaeological site» fitted both. The planner
dropped the right one and said which it had kept, and the rider still wrote once
more to confirm: one message lost, nothing wrong in the plan.

**Before it** (checked 2026-12-30 in the recorded dialogues): riders dropped a stop
by a kind or a short name in four messages of three runs (`20261123T204155Z`,
`20261203T090048Z` twice, `20261221T143734Z`), each understood the first time.

**If it returns**: the planner asks which one where a rider's words fit two stops,
or the table tells two of a kind apart. Neither is designed. V2? because it costs
a turn, which is what V2 cuts.
