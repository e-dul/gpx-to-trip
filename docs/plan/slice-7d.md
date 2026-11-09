# Slice 7d — an artifact is addressable, §3 collects, and three wrong figures go

**Status: created 2026-11-09, on the project owner's decision, after
docs/trip-planning/procedure.md was revised to 1.2v.** It is the first of the
two slices that align the code with that revision: this one is the alignment
that is a rename, a path and a `Result` field, and docs/plan/slice-7e.md is the
one that is §3.1 and §4. It runs after docs/plan/slice-7a.md tasks 1–7 and
before 7e; PLAN.md § Slice order carries the sequence. The letter is identity,
not sequence.

Its entries were gathered in docs/plan/slice-x.md (§§1–3 and §9/§10),
docs/plan/slice-7c.md (the contract and evidence half) and
docs/plan/slice-7a.md § *The selected work* (P1, P2, P5). Each is cited where
it is stated and is not restated here, which is docs/documentation.md's rule.

## What it is for

**The 1.2v revision's one structural demand on the code is that no tool output
is overwritten and every consumer can name what it read.** Today the run holds
the opposite in five places: `places/places.json` is a fixed path a second pass
destroys, `route-bins-<track>.json` is keyed by track rather than by the
parameters that produced it, `plans/areas-<category>.json` ignores the three
figures that distinguish the call, `plans/day-<n>-stops.json` ignores four, and
the one document a day's arithmetic rests on exists only because the caller
redirected stdout.

**It is also the prerequisite of everything after it.** §6 cannot take a
variant while a schedule is a redirect; docs/plan/slice-7b.md cannot be run at
two parameter settings while `propose-areas` overwrites itself, which that file
names as its own precondition; and no correction can show what differed between
two iterations while two passes share a path.

**Three defects produce a wrong figure in a run today**, and they are here
rather than in a slice of their own because each is an hour and each is already
decided: P1, P2 and the density rule's unknown-as-zero.

## The one design constraint

**What this slice delivers is the mechanism, not fourteen per-tool renames.**
One helper that derives an artifact's name from the call's distinguishing
parameters, writes it, and returns the path, in `runs`/`cli_support`, adopted by
every writer. D-02d is what asks for it.

The reason is docs/plan/slice-7e.md. That slice decides the standing of
`evaluate-day`, `propose-areas` and `match-stops` — the §4/§6 division is what
their artifacts belong to — so a rename written into each of the three by hand
is work 7e may undo. Written as a mechanism, an absorbed tool costs two lines of
adoption and every tool 7e adds is born compliant.

The same constraint applies to the manifest mapping: **it must not hardcode the
document kinds**, because 7e adds variants to it.

## The tasks

**1. Per-pass discovery identity.** D-22 is lifted and replaced: a pass is named
by its parameters, every consumer names the pass it read, and
`--replace-places` goes with the refusal behind it
([cli_places.py:211](../../src/gpx_to_trip/cli_places.py#L211)). The three sites
are the fixed `places/places.json`
([cli_places.py:323](../../src/gpx_to_trip/cli_places.py#L323)),
`route-bins-<track>.json`
([:410](../../src/gpx_to_trip/cli_places.py#L410)), and `_route_bins`'
`sorted(glob)[0]` ([cli_day.py:809](../../src/gpx_to_trip/cli_day.py#L809)).
docs/plan/slice-x.md § §2, §3; docs/plan/slice-7a-map.md F5.

**2. `propose-areas`' artifact carries `--core-factor`, `--allowance-min` and
`--look-min`**, so a second call at a different core factor cannot destroy the
first. P5's other half; docs/plan/slice-7a-map.md F2.

**3. `match-stops`' artifact carries `--reach-budget-m`, `--target`, `--date`
and `--research`**, so a rematch does not destroy the evidence of the first
match. Same finding.

**4. `evaluate-day` writes its own artifact and returns the path.** The shell
redirect goes, and with it the convention that lives in SKILL prose rather than
in a tool; the visit re-run becomes a second named artifact rather than a second
redirect. docs/plan/slice-7a-map.md F1, S3 — the strongest case in P5 — and
docs/plan/slice-x.md § §9, §10's D-02d paragraph.

**5. The three silent newest-input fallbacks report the choice.**
`match-stops --research`, `merge-research --research-plan` and
`propose-areas --bins` each fall back to the run's newest matching artifact and
record the path without ever saying the choice was made for the caller.
docs/plan/slice-7a-map.md F3.

**6. The manifest maps documents to a plan version and a report, and the report
is versioned.** The decision and its open parts are docs/plan/engineering.md
§ Observability and reuse, *The manifest says which documents produced a plan
version and a report*. The report is the last unversioned document in the chain
([slice-x.md](slice-x.md) § §9, §10).

**7. A closed run is immutable.** docs/plan/slice-7c.md, *A closed run is
immutable* — nothing is removable from a closed run, rather than the manifest's
list being re-verified.

**8. A figure reaching a §9 report comes from an artifact**, demonstrated on a
run that re-derives one. docs/plan/slice-7c.md, *A figure reaching the report
comes from an artifact*. This is a constraint on docs/plan/slice-7e.md as well,
not only a task here.

**9. `export-days` writes inside the run and takes its boundaries from the
plan.** `--out-dir` is required, unchecked and can write a day's GPX anywhere
while `<run>/exports/` stays empty (docs/plan/slice-7a-map.md S2), and the
boundaries are retyped on the command line at the last step of the run (D8).

**10. `--run` on the four commands that make it optional** —
`inspect-route`, `evaluate-day`, `validate-plan`, `export-days` — is either
checked or recorded as an accepted exemption with the register row behind it.
The reason for the option is good and documented in
`cli_support.add_run_option`; what is undecided is SKILL.md's rule that a call
without it did not happen. docs/plan/slice-7a-map.md S1.

**11. Three defects.** P1 — `_decided_arrival` counts the decided stops before a
derived one. P2 — `match-stops` places a day whose stops the rider stated
instead of refusing it. F6 — the density rule reads an unknown bin count as a
measured `0` ([places.py:714-728](../../src/gpx_to_trip/places.py#L714)), with
the two narrower sites at [cli_day.py:688](../../src/gpx_to_trip/cli_day.py#L688)
and [:765](../../src/gpx_to_trip/cli_day.py#L765). P1 and P2 are
docs/plan/slice-7a.md § *The selected work*; F6 is docs/plan/slice-7c.md's
density entry, and the four `or 0.0` sites that are **not** defects are listed
there so this is three lines of fix and not a sweep.

**12. What the contract states about itself.** `maxLength` travels with the
field it binds; `inspect-route`'s own `distance_km` can be handed back to
`evaluate-day --to-km`; `request_provenance_names_no_value` stops firing on
`HANDED_OVER_FIELDS`; `selected_by: planner | rider` on `ResearchCandidate`.
All four are docs/plan/slice-7c.md, with the finding behind each. Optional
alongside them: `MODELS` ([models.py:1044](../../src/gpx_to_trip/models.py#L1044))
publishes 17 of 24 contracts, and two of the seven unpublished are written by
the agent (docs/plan/slice-7a-map.md R7).

**13. The natural-feature categories.** `natural=water`,
`landuse=reservoir`, `natural=peak`, `natural=beach` in `CATEGORIES`. Moved
here from docs/plan/slice-8b.md on 2026-11-09: it is a tag filter with no rider
text sent anywhere, it is the cheapest finding in either pass, and it is the one
that made a day `provisional`. The settlement half of that slice stays there and
is 7e's question.

**14. The closing run, read by two slices.** Pass 2's request re-planned over
the same track and compared against `runs/20261105T200405Z-single-day`:
every published figure traceable to an artifact (this slice), and
docs/plan/slice-7a.md's three distillation criteria — what the planner had to
load, whether each decision traces to a recorded criterion, and whether a §9
obligation was lost in the cutting (that slice, whose Done-when cites this run).
**§3.1 and §4 are performed by hand and what that costs is recorded**, which is
docs/plan/slice-7e.md's design input.

## What it must not become

**A validation slice.** docs/plan/slice-7c.md § *What it must not become* states
the reason and it carries here unchanged: a check per finding makes
`validate-plan` the place every lesson lands, which AGENTS.md's last rule
exists to prevent.

**Fourteen renames.** See § The one design constraint. If the helper is not the
deliverable, 7e redoes three of these tasks.

## Done when

- **No tool output in a closed run is overwritten by a second call**, and every
  consumer's response names the artifact it read.
- **`evaluate-day`'s schedule is an artifact the tool wrote**, and no document
  in the run arrives by shell redirect.
- **The manifest says which documents produced a plan version and a report**,
  and the report carries a version.
- **A figure in the report traces to a saved artifact**, demonstrated by
  re-deriving one.
- **A closed run's artifacts cannot change.**
- **A caller reading only `schema --model` cannot be refused by a bound it could
  not see**, and `inspect-route`'s own figures can be passed to the tools that
  consume them.
- **P1, P2 and F6 are fixed with a regression test each**, on the scenarios the
  passes named.
- **A rider-named natural feature can be positioned**, which pass 2's reservoir
  could not be.
- **The closing run is closed `complete` with `validate-plan` at exit 0**, and
  its comparison is written in this file and in docs/plan/slice-7a.md, neither
  restating the other.

## Deliberately not in this slice

- **§3.1 and §4** — docs/plan/slice-7e.md. This slice runs them by hand in its
  closing run and records the cost.
- **The standing of `evaluate-day`, `propose-areas` and `match-stops`.** Whether
  each survives the §4/§6 division is 7e's decision; this slice changes how they
  write, not whether they exist.
- **The settlement as a decision's unit** — docs/plan/slice-8b.md, and 7e task
  20 is where an area-based variant makes it load-bearing.
- **The fused terrain-and-density view** — docs/plan/slice-7b.md, whose
  reporting half is 7e's input.
- **Anything that changes how a plan is decided.** The bound docs/plan/slice-7a.md
  § task 7 states holds here: a new rule goes to the slice that needs it.

## What it hands the slices after it

docs/plan/slice-7e.md gets a naming mechanism every new tool adopts instead of
inventing, and a measurement of what §3.1 and §4 cost an agent performing them
by hand. docs/plan/slice-7b.md gets the precondition it names — a tool whose
value is being run at several settings does not inherit `propose-areas`'
overwrite. docs/plan/slice-7f.md gets the register rows this slice did not take.
