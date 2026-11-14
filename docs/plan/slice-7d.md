# Slice 7d — an artifact is addressable, §3 collects, and three wrong figures go

**Status: closed 2026-11-14**, when docs/plan/slice-7e.md's closing run was read (§ *The closing run's reading*). **Tasks 1-14 built 2026-11-10.** The naming mechanism, the write guard,
the per-pass discovery identity, the numbered artifacts of `propose-areas`,
`match-stops` and `evaluate-day`, `export-days` inside the run, the manifest's
mapping and `save-report`, `Result.run_id`, the containment split and
`close-run`'s required-call check, the three defects, the natural-feature
categories, the contract's self-description, and the traceability
demonstration. The policy is in docs/specification.md as D-43 to D-48, and D-22
is superseded. What is not here is in § Deliberately not in this slice: §3.1
and §4 are docs/plan/slice-7e.md, and the closing run is that slice's.

**Created 2026-11-09, on the project owner's decision, after
docs/trip-planning/procedure.md was revised to 1.2v. It is the next slice as of
2026-11-09**, docs/plan/slice-7a.md tasks 1-7 being done; what that slice
shipped is listed in PLAN.md § Next action, and three of its propositions
touched the same code this slice does — `arrival` on a placed stop,
`match-stops` on a stated-stops day, and `--avg-speed-kmh`. It is the first of the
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
One helper that names a call's output, writes it, records what produced it, and
returns the path, adopted by every writer. D-02d is what asks for it. It lives
in `runs`, not `cli_support`: the helper writes through `Run`, and
docs/development.md's module table gives `cli_support` exactly one dependency,
`result`. What `cli_support` holds is the one line that turns an argparse
`Namespace` into the parameter mapping, which keeps that dependency intact.

The reason is docs/plan/slice-7e.md. That slice decides the standing of
`evaluate-day`, `propose-areas` and `match-stops` — the §4/§6 division is what
their artifacts belong to — so a rename written into each of the three by hand
is work 7e may undo. Written as a mechanism, an absorbed tool costs two lines of
adoption and every tool 7e adds is born compliant.

The same constraint applies to the manifest mapping: **it must not hardcode the
document kinds**, because 7e adds variants to it.

## The decisions taken on 2026-11-10

Eight questions this slice left open were settled with the project owner before
it started. They are stated here because every task below depends on at least
one. docs/specification.md got the ones that are product rules — the naming policy
(7d-1, 7d-2) as **D-43 and D-44**, the per-document manifest row (7d-3) as
**D-45**, run identity (7d-6) as **D-46**, and alongside them the write guard
(7d-7) as **D-47** and the no-migration rule (7d-8) as **D-48**, written on
2026-11-10 once the helper existed. The numbers below exist so the
tasks can cite them and are not specification ids.

**7d-1. A document a tool writes is named by a per-kind call sequence, and the
sequence is project policy rather than this slice's convention.**
`<kind>[-<discriminator>]-<NNN>.json`, counted by glob over that kind in the
run, the way `_plan_versions` ([cli_plan.py:928](../../src/gpx_to_trip/cli_plan.py#L928))
already counts plans. Parameters in the filename were considered and rejected:
they read well for the one or two a `propose-areas` call distinguishes and
become unreadable at `match-stops`' four. **The parameters move into the
document and into the manifest row instead**, which is what makes the name
disposable.

**7d-2. A number is not a version.** `-v<N>` means one document superseded an
earlier one — a plan, a day, a request record, a report. A bare `-<NNN>` means a
separate call whose output supersedes nothing: `areas-cafe-002` answers a
different question from `-001` rather than correcting it. Two punctuations, two
meanings, applied to every document a tool writes, so that 7e's variants inherit
the distinction instead of inventing one.

**7d-3. The manifest carries a row per document** — path, kind, the call's
parameters, `derived_from`, and when it was written. This is the price of 7d-1:
with the parameters out of the name, nothing else can answer *which call
produced this*, and task 6's mapping has nothing to map without it. The row is
written by the same helper that writes the document, so a writer cannot record
one and forget the other, and the kinds are data in the row rather than a list
in the code (§ The one design constraint).

**7d-4. `derived_from` names artifacts inside this run only.** No freshness
field, and no second relation beside it. engineering.md § Observability and
reuse asks whether this is the relation cross-run reuse needs; the answer is
that D-06d forbids a run reading another run's output at all, so there is no
second consumer to design for. If that reuse is ever built it adds its own
per-claim freshness record beside this relation rather than inside it.

**7d-5. `save-report` writes the template and the agent fills it in place.** The
tool assigns `report-v<N>.md`, writes the parts code owns — the required notice,
the register and checklist headings, and a header naming the plan version and
that plan's `derived_from` — and leaves markers for the prose. The agent edits
the file; a body passed on the command line would be the stdout redirect of
task 4 in another form. What this buys beyond task 6 is run-to-run
comparability: the structure is identical across runs because code wrote it.
Taking the body into the tool is future work and is not in this slice.

**7d-6. Run identity is `manifest.run_id`; `--run` stays a path.** A run id as
the argument would need a runs directory to resolve against and only `new-run`
has one, so accepting an id puts configuration on every command. Two
consequences are tasks here: the containment check generalises
(task 10), and every response whose call named a run carries the run id
(task 14).

**7d-7. A closed run is immutable at the write, not at an audit.**
`Run.write_json` and `write_text` refuse when the manifest status is not
`in_progress`. One guard, two call sites, every writer inherits it (task 7).

**7d-8. No run is migrated.** The helper writes the layout 7d-1 to 7d-3
describe and readers accept only it; a run written before them stays readable
as a record and is not an input to the new tools. The alternative is a
compatibility branch in every reader, which 7e would then inherit in each tool
it adds. This is also why task 8 demonstrates on a fixture run rather than on
an existing one.

## The tasks

**Suggested order** (reviewable diffs, widest edit last): 11, 13 → the `Run`
helper and 7d-7's write guard → 1, 2, 3, 4, 9 → 6 → `save-report` → 14 → 10 →
12 → 8, then the specification rows 7d-1 to 7d-3 and 7d-6 ask for.

**1. Per-pass discovery identity.** D-22 is lifted and replaced: a pass is a
numbered call under 7d-1 whose parameters are in its document and its manifest
row, every consumer names the pass it read, and
`--replace-places` goes with the refusal behind it
([cli_places.py:211](../../src/gpx_to_trip/cli_places.py#L211)). The three sites
are the fixed `places/places.json`
([cli_places.py:323](../../src/gpx_to_trip/cli_places.py#L323)),
`route-bins-<track>.json`
([:410](../../src/gpx_to_trip/cli_places.py#L410)), and `_route_bins`'
`sorted(glob)[0]` ([cli_day.py:809](../../src/gpx_to_trip/cli_day.py#L809)).
docs/plan/slice-x.md § §2, §3; docs/plan/slice-7a-map.md F5.

**2. `propose-areas`' artifact records `--core-factor`, `--allowance-min` and
`--look-min`**, so a second call at a different core factor cannot destroy the
first and a reader can tell the two apart. Under 7d-1 the three are in the
document and the manifest row, not in the name
([cli_day.py:789](../../src/gpx_to_trip/cli_day.py#L789)). P5's other half;
docs/plan/slice-7a-map.md F2.

**3. `match-stops`' artifact records `--reach-budget-m`, `--target`, `--date`
and `--research`**, so a rematch does not destroy the evidence of the first
match. Four parameters is the case 7d-1 was decided on: they go in the document
and the row, and the artifact is numbered
([cli_places.py:962](../../src/gpx_to_trip/cli_places.py#L962)). Same finding.

**4. `evaluate-day` writes its own artifact and returns the path.** The shell
redirect goes, and with it the convention that lives in SKILL prose rather than
in a tool; the visit re-run becomes a second named artifact rather than a second
redirect. docs/plan/slice-7a-map.md F1, S3 — the strongest case in P5 — and
docs/plan/slice-x.md § §9, §10's D-02d paragraph.

**5. The three silent newest-input fallbacks report the choice.**
`match-stops --research`, `merge-research --research-plan` and
`propose-areas --bins` each fall back to the run's newest matching artifact and
record the path without ever saying the choice was made for the caller.
7d-1 makes *newest* definable — the highest number for that kind, rather than
`sorted(glob)[0]` or a modification time — so each states which document it
took and on what parameters. docs/plan/slice-7a-map.md F3.

**6. The manifest maps documents to a plan version and a report, and the report
is versioned.** The mapping is read off the per-document rows 7d-3 adds, and the
report stops being the last unversioned document in the chain
([slice-x.md](slice-x.md) § §9, §10) through a **`save-report` command**: it
assigns `report-v<N>.md` by the rule `save-plan` already uses
([cli_plan.py:883](../../src/gpx_to_trip/cli_plan.py#L883)), writes the notice,
the register and the checklist headings itself, names the plan version and that
plan's `derived_from` in a header, and leaves markers for the prose the agent
writes in place (7d-5). Nothing about the report's path or its required contents
is then held in SKILL.md prose, which is task 4's defect in its last location.
docs/plan/engineering.md § Observability and reuse carries the decision; its
*Open* paragraph is answered by 7d-1 and 7d-4.

**7. A closed run is immutable.** docs/plan/slice-7c.md, *A closed run is
immutable* — nothing is removable from a closed run, rather than the manifest's
list being re-verified. 7d-7 puts the guard in `Run.write_json` and
`write_text`, which is also why `artifacts()` staying an `rglob` is harmless:
the listing is derived, and what is prevented is the write.

**8. A figure reaching a §9 report comes from an artifact**, demonstrated by
re-deriving one. **The demonstration is an isolated check, not a run**: the
property is per document — the report header names a plan version, that plan's
row names the documents it was built from, and each row names the call's
parameters — so a fixture run built through the helper, a plan saved over it and
a `save-report` is enough to re-derive a published figure from the artifact the
row names. A whole-run replay would prove nothing the helper does not already
hold. docs/plan/slice-7c.md, *A figure reaching the report comes from an
artifact*. This is a constraint on docs/plan/slice-7e.md as well, not only a
task here.

**9. `export-days` writes inside the run and takes its boundaries from the
plan.** `--out-dir` is required, unchecked and can write a day's GPX anywhere
while `<run>/exports/` stays empty (docs/plan/slice-7a-map.md S2), and the
boundaries are retyped on the command line at the last step of the run (D8).
The shape: **`--run` becomes required and `--out-dir` goes**, the destination
being `<run>/exports/`, which is what that directory was created for;
**`--boundaries-km` becomes optional**, read from the run's current plan
version when omitted and kept as an override only for a track with no plan,
with the response stating which of the two it used. A silent override would
reintroduce the retyping.

**10. The run holds its own documents, and the rule that a call without
`--run` did not happen becomes checkable.** `--run` stays optional on
`inspect-route`, `validate-plan` and `export-days` —
`cli_support.add_run_option`'s reason is good and an exploratory call is
legitimate — and `evaluate-day` loses the option with task 4, since it now
writes. The rule moves to where it can be enforced: **`close-run` refuses
`complete` while a required command has no `tool_call` event**, which is one
check on the one call whose subject is the run, and is not a `validate-plan`
check (§ What it must not become). Beside it, `assemble-day`'s containment check
generalises: `_check_inputs_in_run`
([cli_day.py:455-488](../../src/gpx_to_trip/cli_day.py#L455)) becomes
`runs.inputs_outside`, applied to every command that reads a run document, and
**splits by severity** — a warning where D-28's reasoning holds, an error for
the documents this slice makes addressable, because a schedule or a bins
document taken from outside the named run is a provenance break rather than an
exploratory choice. That also closes S4: with the pairing recorded in the
manifest row and a foreign path refused, a day can no longer be assembled from a
schedule that is not its own. 7d-6 is the decision. docs/plan/slice-7a-map.md
S1, S4.

**11. Three defects.** P1 — `_decided_arrival` counts the decided stops before a
derived one. P2 — `match-stops` places a day whose stops the rider stated
instead of refusing it. F6 — the density rule reads an unknown bin count as a
measured `0` in the core and extension tests
([places.py:714-728](../../src/gpx_to_trip/places.py#L714)), so a window's span
stops at an uncounted kilometre as though the route had thinned out there, with
the two narrower sites at [cli_day.py:688](../../src/gpx_to_trip/cli_day.py#L688)
and [:765](../../src/gpx_to_trip/cli_day.py#L765). P1 and P2 are
docs/plan/slice-7a.md § *The selected work*; F6 is docs/plan/slice-7c.md's
density entry, and the four `or 0.0` sites that are **not** defects are listed
there so this is three lines of fix and not a sweep.

**12. What the contract states about itself.** `maxLength` travels with the
field it binds; `inspect-route`'s own `distance_km` can be handed back to
`evaluate-day --to-km`; `request_provenance_names_no_value` stops firing on
`HANDED_OVER_FIELDS`; `selected_by: planner | rider` on `ResearchCandidate`.
All four are docs/plan/slice-7c.md, with the finding behind each. Alongside
them, and bounded rather than a sweep: `MODELS`
([models.py:1231](../../src/gpx_to_trip/models.py#L1231)) publishes 17 of 24
contracts, and **the two of the seven that the agent writes are published**
while the rest stay internal with a line in `MODELS` saying so — publishing a
model nothing hands over invites a caller to construct it, and withholding one
the agent must write is the defect. The manifest's own shape joins them,
because 7d-3 makes it a document 7e adds kinds to. docs/plan/slice-7a-map.md R7.

**13. The natural-feature categories.** `natural=water`,
`landuse=reservoir`, `natural=peak`, `natural=beach` in `CATEGORIES`. Moved
here from docs/plan/slice-8b.md on 2026-11-09: it is a tag filter with no rider
text sent anywhere, it is the cheapest finding in either pass, and it is the one
that made a day `provisional`. The settlement half of that slice stays there and
is 7e's question.

**14. The response names the run.** `Result` gains `run_id`, carried in the
envelope beside `status`, `command` and `message`
([result.py:108](../../src/gpx_to_trip/result.py#L108)), set from
`manifest.run_id` whenever the call named a run and `null` otherwise. 7d-6 is the
reason; Done-when's *every consumer names the artifact it read* is otherwise
checkable only by a reader who already knows which run it was in. **This is the
slice's widest edit** — the envelope is asserted on in most of the test suite —
and it is here rather than deferred because every tool returning a path is
touched by this slice anyway. The number was the closing run's until
2026-11-10; see § Deliberately not in this slice.

## What it must not become

**A validation slice.** docs/plan/slice-7c.md § *What it must not become* states
the reason and it carries here unchanged: a check per finding makes
`validate-plan` the place every lesson lands, which AGENTS.md's last rule
exists to prevent.

**Fourteen renames.** See § The one design constraint. If the helper is not the
deliverable, 7e redoes three of these tasks.

## The closing run's reading (2026-11-14)

Read on docs/plan/slice-7e.md's closing run, `runs/20261114T110140Z-single-day`
(task 21, run 3), against § Done when.

- **No tool output overwritten** — held. The manifest has 41 document rows,
  each a numbered call or a `-v<N>` revision: requests v1–v3, stop candidates
  v1–v4, stages v1–v4, selections v1–v3, plans v1–v2, reports v1–v2, exports
  001–002, each later one naming what it `supersedes`. **Three agent drafts at
  fixed paths were overwritten**: `stops/readings.json` (three times),
  `stages/selection-draft.json` (three), `plans/day-1-judgement.json` (two).
  Nothing is lost, because each tool copies the draft into its own output, but
  `plan-v1`'s row and `report-v1`'s header name `plans/day-1-judgement.json`,
  which now holds plan v2's judgement. Recorded in docs/plan/engineering.md
  § *What the closing run of slice 7e found*.
- **Every consumer names what it read** — held: `resolve-stops`,
  `propose-stages`, `select-variant`, `save-research-plan`, `merge-research`,
  `save-plan` and `export-days` each name the request, pass, stages or plan
  version in the response and in the row's `derived_from`.
- **The report carries a version `save-report` assigned** — held:
  `report-v2.md` supersedes `report-v1.md`, and each header names its plan
  version and that plan's inputs.
- **A figure in the report traces to a saved artifact** — held, re-derived:
  report v2's lunch arrival 13:23 equals `plan-v2.json`'s day-1 stop, which
  equals `1d-preferred` in `stages-v4.json`, the variant `selection-v3.json`
  names. The same for every stop's arrival and the 64.651 km distance.
- **A run document taken from another run is refused** — not exercised: no
  call in this run offered one. `tests/test_traceability.py` shows it over a
  fixture, which is what § Done when asks.
- **The four writers still choosing their own path.** `save-research-plan`,
  `save-worker-result` and `merge-research` write `workers/` documents with no
  manifest row; they stay with docs/plan/slice-8a.md § *Carried in*, which
  rebuilds that step. `inspect-route`'s profile is deliberate: one per run, a
  function of the track alone, and named by the plan's `route_summary_path`.

## Done when

- **No tool output in a closed run is overwritten by a second call**, and every
  consumer's response names the artifact it read and the run it is in.
- **One naming policy covers every document a tool writes** — a numbered call
  under 7d-1, or a `-v<N>` revision under 7d-2 — with its parameters in the
  document and in the manifest row rather than in the name, and no tool
  choosing its own path.
- **`evaluate-day`'s schedule is an artifact the tool wrote**, and no document
  in the run arrives by shell redirect.
- **The manifest says which documents produced a plan version and a report**,
  read off a row per document, and the report carries a version because
  `save-report` assigned it.
- **A figure in the report traces to a saved artifact**, demonstrated by
  re-deriving one.
- **A closed run's artifacts cannot change**, refused at the write.
- **A run document taken from another run is refused**, and a run that is
  missing a required command's event does not close `complete`.
- **A caller reading only `schema --model` cannot be refused by a bound it could
  not see**, and `inspect-route`'s own figures can be passed to the tools that
  consume them.
- **P1, P2 and F6 are fixed with a regression test each**, on the scenarios the
  passes named.
- **A rider-named natural feature can be positioned**, which pass 2's reservoir
  could not be.
- **Every demonstration above is an isolated check over a fixture run**, not an
  end-to-end planning run and not a replay of an existing one (7d-8). The
  planning run that reads this slice's result is docs/plan/slice-7e.md's closing
  run; see § Deliberately not in this slice.

## Deliberately not in this slice

- **§3.1 and §4** — docs/plan/slice-7e.md.
- **The closing run.** Dropped from this slice on 2026-11-10, on the project
  owner's decision. `.claude/skills/plan-trip/SKILL.md` declares that it walks
  §1, §2, §3, §5, §6, §8 and §9 only and tells the agent not to improvise §4,
  and 7e task 19 is what maps the 1.2v procedure onto it — so a run closing
  this slice would have measured an agent improvising from procedure prose
  rather than the two steps, and the measurement 7e wanted could not have come
  out of it. **docs/plan/slice-7e.md's closing run is the one run, read by
  three slices** — that slice, this one's traceability criteria, and
  docs/plan/slice-7a.md's three distillation criteria.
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
inventing — 7d-1 to 7d-3 as policy, so a variant artifact and a §3.1 artifact are
born compliant — and the traceability criteria its closing run is read against.
docs/plan/slice-7b.md gets the precondition it names — a tool whose
value is being run at several settings does not inherit `propose-areas`'
overwrite. docs/plan/slice-7f.md gets the register rows this slice did not take.
