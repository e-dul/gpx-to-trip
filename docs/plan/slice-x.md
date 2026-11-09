# Slice x — the tasks the procedure's 1.2v revision implies

**Status: distributed 2026-11-09, the same day it was created. It is the
statement of what the revision implies; it is not a slice and no longer a
candidate for one.** The owner's priority, decided that day, is aligning with
the revised procedure as soon as possible, so the entries below were divided
into two slices rather than ranked here.

| This file's section | Now owned by |
| --- | --- |
| § §1 — the place-kind field, the time-zone refusal | docs/plan/slice-7e.md tasks 1–2 |
| § §1 — the opening hint | docs/plan/slice-7e.md task 19 (the skill); docs/plan/slice-7a.md task 5 no longer gates it — that task measures and 7e maps, with the cut after |
| § §2, §3 — per-pass identity, the manifest mapping | docs/plan/slice-7d.md tasks 1–6 |
| § §2, §3 — §2 and §3 start beside §1 | docs/plan/slice-7e.md task 19 (the skill's step order) |
| § §2, §3 — candidates near a point or a stretch | docs/plan/slice-7b.md, which is the same reading at the moment a position is decided |
| § §2, §3 — the density window that spans an unretrieved bin | docs/plan/slice-7d.md task 11 (F6) |
| § §3.1 — all entries | docs/plan/slice-7e.md tasks 3–7 |
| § §4 — all entries | docs/plan/slice-7e.md tasks 8–14 |
| § §6 — both entries | docs/plan/slice-7e.md tasks 15–16 |
| § §9, §10 — the report's version, the correction that reruns | docs/plan/slice-7d.md tasks 4, 6; the rerun needs both and lands with 7e's variants |
| § §9, §10 — the area-granularity ending | docs/plan/slice-7e.md task 18 |
| § The other documents | docs/plan/slice-7e.md task 19 |
| § What slice-7a-map.md found… — the run-boundary and ownership items | docs/plan/slice-7d.md tasks 9–10; the ones that were docs/plan/slice-7a.md task 3's now hold docs/plan/engineering.md § *The decision register, and why it is not a document* and no slice (deferred 2026-11-09) |
| § What slice-7a-map.md found… — `S7`, `S8`, `R3`–`R5`, `R10` | docs/plan/slice-7f.md |
| § What slice-7a-map.md found… — `M1`–`M3`, Part 2's `places` split, `C1`/`C3`/`C4`, the two one-line items | docs/plan/slice-7a.md task 1's follow-ons, and docs/plan/engineering.md § *Code structure* for the split |

**The prose below is kept and not copied into the owning files**
(docs/documentation.md's rule), so each entry remains the place its task is
stated and the two slices cite it. It gathers everything the revision implies
for the code, the models and the other documents, in one place, so the list
survives the session that produced it.

**Overlaps are deliberate and were resolved by the division above, not by
deleting an entry.** An entry here may already be
covered by docs/plan/slice-7b.md, slice-7c.md, slice-8b.md or a note in
docs/plan/engineering.md. Nothing is de-duplicated yet: this file's job is that
nothing is lost, and the overlap is named on the entry rather than resolved by
deleting one of the two. Which of these become a slice, and in what order, is a
later decision — the letter `x` says it has no position in the sequence.

**It was never a slice.** It names no command to run and no outcome to observe
in a closed run, which is what PLAN.md § Working approach requires of one;
docs/plan/slice-7d.md and docs/plan/slice-7e.md each name both.

The revision in one line: §3 collects and no longer matches, §3.1 resolves what
the rider named, §4 proposes variants that carry their days' stops and includes
one that is area-based throughout, and no tool output is overwritten.

## §1 — the request

- [ ] **The place kinds the request implies are recorded against the
      vocabulary discovery can query.** The revision moves the derivation from
      code to the agent and keeps code holding the vocabulary, so the request
      needs a field for it with provenance (D-42). `interests` is free text
      with no relation to `places.CATEGORIES` today. Same field answers
      docs/specification.md §6's "a rider who wants only one category
      researched has nowhere to say so in a form a check can read".
- [ ] **The time-zone refusal is gone.** Check nothing in `request`,
      `validate` or the skill still refuses or warns on it; the procedure now
      assumes the track does not cross a boundary.
- [ ] **The opening hint.** §1 now requires that the rider was told once what
      the planner can use and was not required to supply it. Lands in the
      skill, not the package. Interacts with docs/plan/pass-2.md's headline —
      the planner is good when told everything and poor when told a little.

## §2, §3 — what runs from the track alone

- [ ] **§2 and §3 start beside §1.** `inspect-route` and
      `find-places-along-route` read nothing the rider wrote, so the skill's
      step order is what has to change, not the tools.
- [ ] **D-22 is lifted and replaced by per-pass identity.** Discovery may run
      several times with different parameters. `places/places.json` is a fixed
      path a second pass overwrites ([cli_places.py:323](../../src/gpx_to_trip/cli_places.py#L323)),
      `route-bins-<track>.json` is keyed by track rather than by parameters
      ([:410](../../src/gpx_to_trip/cli_places.py#L410)), and `_route_bins`
      takes `sorted(glob)[0]`
      ([cli_day.py:809](../../src/gpx_to_trip/cli_day.py#L809)). Every
      consumer names the pass it read; `--replace-places` goes.
- [ ] **The manifest maps documents to a plan version and a report, and the
      report is versioned.** The decision and its open parts are
      docs/plan/engineering.md § Observability and reuse, *The manifest says
      which documents produced a plan version and a report*. Prerequisite of
      the entry above, and of §10 below.
- [ ] **Candidates near a point or a stretch, on demand.** §3's *Gives* now
      names the derived views. Overlaps docs/plan/slice-7b.md, which is the
      same reading at the moment a position is decided, and needs no new query.
- [ ] **A density window that spans an unretrieved bin says so.** Carried by
      docs/plan/slice-7c.md. Named here because §4's area-based variant rests
      on the density figure for a whole trip rather than for one stop, which
      raises what the coercion costs.

## §3.1 — resolving what the rider named

- [ ] **`StopCandidate`.** One new model: a matched place or a position along
      the route, the words it came from, and what it is for. The broader
      cleanup of the seven Stop-shaped models (`StopSearch`, `StopWeight`,
      `StopHours`, `StopPlacement`, `StopSpan`, `StopAlternative`,
      `PlannedStop`) is a near-future item and not this one.
- [ ] **The artifact §3.1 writes**, versioned like the request record, holding
      the candidates and the names that stayed unresolved.
- [ ] **The matching tool.** Still unbuilt: three of docs/plan/pass-2.md's
      five named places reached the plan because the coordinator read
      `places.json` and recognised them. Reports a failure as its own outcome —
      which candidates were considered, how far each was from the position
      implied, why none was taken. Overlaps docs/plan/slice-7c.md § *§3 matches
      a rider-named mandatory stop locally*; the step it belongs to is now
      §3.1.
- [ ] **The rule for a match that needs no judgement**, stated in
      docs/specification.md rather than in the procedure, so the tool and the
      step cannot drift.
- [ ] **A clarification reaches the request record.** An answer given at §3.1
      completes the request and creates no plan version, so it lands as a new
      `input/request-record-<n>.json`. This is docs/specification.md §6's
      "How does user input that arrives after the request reach the request
      record?", answered by the no-overwrite rule rather than by new structure
      on `TripRequest`.
- [ ] **Where a preference that names no place lives**, and that it is carried
      through to §4 and the report as a hint rather than being matched.

## §4 — propose stages

- [ ] **`propose-stages` exists.** Permitted day counts from the route and the
      limits, the conflict when none is permitted, variant enumeration, each
      day's load, the day's stops placed within a variant, and every variant
      checked against the recorded limits. Reuses `evaluate-day`'s arithmetic
      rather than duplicating it.
- [ ] **A variant carries its days' stops** — a place where one is
      established, an area where none is — and one variant is area-based
      throughout.
- [ ] **Each variant is its own artifact**, and the plan version names the one
      it came from (manifest entry above).
- [ ] **Detour costing.** To be resolved before implementation. The two
      readings are docs/plan/engineering.md § *Two gaps between the procedure
      and the code*, second bullet; docs/specification.md §6 still calls it the
      only blocker and has to be adapted either way. Procedure §4 now states
      the invariant that holds under both: an offset is never reported as a
      cost, and an underived cost is unknown rather than zero or omitted.
- [ ] **`evaluate-day`'s existence is justified or it is refactored.** Either
      it becomes the §6 adjust path over a variant, or the shared arithmetic
      moves into `schedule` and `stops` and both subcommands are thin callers.
      docs/plan/engineering.md § *`propose-stages` — the open questions*.
- [ ] **D-40 is restated as one rule wherever placement runs**, not one step.
      Without it, §6's adjustment is a second placement contradicting the
      decision.
- [ ] **The §4 / §6 division is reorganised** rather than left implied. The
      older note, § *§4 and §6 both price days, with different inputs*, is
      written against the division the revision replaces.
- [ ] **An infeasible request is reported with the figures that show it.**
      Related: §2's contradiction check is not in code either
      (docs/plan/engineering.md § *Two gaps*), and the same day-count
      derivation answers both.

## §6 — assemble the schedule

- [ ] **§6 takes a variant whose stops are already placed** and adjusts: a
      stop declined, a researched visit added, the placement run again under a
      different assumption about speed or stop time.
- [ ] **"Move, lengthen, or go" is reconciled with D-25.** Carried by
      docs/plan/slice-7c.md, and the revision touches the same sentence: the
      verbs now describe an adjustment to a variant rather than to a derived
      break in isolation.

## §9, §10 — report and corrections

- [ ] **The report is versioned and carries its plan version's identity**, and
      says which documents it was built from. Today it is one `report.md` at a
      fixed path while plans are versioned.

      **The direction this sits in: every subcommand writes its own artifact,
      named by its parameters, and returns the path (D-02d). No output reaches
      a run by shell redirect.** The report is the last unversioned document in
      the chain, but not the only inconsistently written one:
      `evaluate-day`'s schedule arrives at `plans/day-<n>-schedule.json`
      through a redirect with a fixed name, so the naming convention lives in
      SKILL prose rather than in a tool and the mandatory re-run can destroy
      the schedule a placement resolved against
      (docs/plan/slice-7a-map.md § S3). The manifest mapping above says
      output must be addressable and never overwritten; this says who writes
      it. Both are one rule applied per tool, so a report version is not a
      special case built for the report.
- [ ] **A correction reruns earlier steps with different inputs** and the run
      can show what differed between the two iterations. Depends on per-pass
      artifacts and the manifest mapping; overlaps
      docs/plan/engineering.md § Observability and reuse, *Compare two versions
      of a day or a plan*.
- [ ] **An area-granularity recommendation is a supported ending.** Procedure
      § Completion and L-10 now allow it; the report has to present one as a
      proposition to refine and not as a specific plan with the specifics
      missing.

## The other documents

- [ ] **docs/specification.md** — D-22's replacement, the §3.1 match rule,
      D-40's wording, §6's detour entry, the request's category field, and a
      `D-` for the manifest mapping. The procedure is the newer statement until
      these land; its status line says so.
- [ ] **docs/development.md** — the module table for whatever `propose-stages`
      adds, and `stops`'s standing once placement runs in two steps.
- [ ] **.claude/skills/plan-trip/SKILL.md** — §3.1 does not exist in it, its
      line 10 declares which steps it implements, and its §4 entry says nothing
      chooses stage boundaries. **No longer constrained by
      docs/plan/slice-7a.md task 5** (2026-11-09): that task measured the load
      and left the cut until this mapping exists, because 14.9 kB of the 101.9
      kB is procedure prose for steps the skill does not run and §3.1 and §4
      are 10.1 kB of it.

## What slice-7a-map.md found and this file does not carry

**Status: triage, not work.** Added 2026-11-09 after reading
docs/plan/slice-7a-map.md against the list above. Everything the map found that
one of this file's entries already carries, supersedes or deliberately defers
is not repeated here — this section is only what neither the revision nor the
entries above reach. **Each item needs one decision: it becomes an entry above,
it moves to a named slice or document, or it is dropped with the reason
recorded.** Nothing here is scheduled by being written down.

Two framing facts, so the triage is not redone:

- **The map's inheritance is one-sided.** Every map finding the entries above
  take up comes from its flow and step registers (`F`, `S`, `D`). Nothing from
  `M1`–`M3` (module-table drift), Part 2 (the `places` measurement), `C`
  (the class map) or `R` (what the map does not cover) is carried by this file.
  That follows from where this file came from — a procedure revision, not a
  code reading — and is the gap the triage exists to close.
- **The map's own diagnosis applies to this file.** `M1`, `D10` and `R1` all
  say the same thing: a map nothing checks drifts, and the import-direction
  test that would have held one of them is cancelled
  (docs/plan/slice-7a.md task 1). The entries above add a manifest, per-pass
  artifacts, variant artifacts and a request-record chain, and no check over
  any of them.

### Run-boundary and artifact checks the D-02d rule implies but does not name

The § §9/§10 entry above states the rule — every subcommand writes its own
artifact, named by its parameters, returns the path, and no output reaches a
run by shell redirect. These are the places the map found where the rule is
violated and the entry does not say so.

- [ ] **`S2` — `export-days --out-dir` is required, unchecked, and can write a
      day's GPX outside the run** while `<run>/exports/`, which Done-when
      requires to hold one GPX per riding day, stays empty. `assemble-day` has
      `day_input_outside_the_run` for its inputs; nothing is the equivalent for
      this output, and the run records the event with a path outside itself.
- [ ] **`D8` — `export-days` takes its day boundaries from the command line,
      not from the plan.** `propose-stages` removes the reason the agent
      retypes them and leaves the retyping possible. SKILL § 7's *"do not
      retype a figure anywhere"* stops short of the export.
- [ ] **`F2`, the half not named — `plans/areas-<category>.json` ignores
      `--core-factor`, `--allowance-min` and `--look-min`.** The per-pass
      identity entry above is written against discovery; this is the same
      defect in `propose-areas`, and P5 of docs/plan/slice-7a.md named it
      explicitly.
- [ ] **`S4`'s check, which the variant supersedes in structure only.** A
      variant pairs a schedule with the stops placed in it, so the pairing
      stops being held by two fixed file names — but no check asserts that a
      day was assembled from its own figures, and §6's adjustment reopens the
      question.
- [ ] **`S1` — `--run` is optional on exactly the four commands whose events
      the Done-when list requires** (`inspect-route`, `evaluate-day`,
      `validate-plan`, `export-days`). The reason is good and documented
      (`cli_support.add_run_option`); the consequence is that *"a call without
      it did not happen as far as the run is concerned"* is a rule only the
      agent keeps, on the four calls where forgetting it is invisible.
- [ ] **`S7` — three hand-written documents have no prescribed location**, and
      `save-request` writes `source: str(args.record)`
      ([cli_run.py:252](../../src/gpx_to_trip/cli_run.py#L252)) — the path of
      the one document whose location nothing prescribes — without a warning.
      The §3.1 clarification entry above concerns the record *after*
      `save-request`, not the draft, so this is untouched.
- [ ] **`S8` — `notes.md` and `events.jsonl` are write-only inside the
      package**, and both are load-bearing in Done-when. `Run.events()` has no
      caller outside tests. The spend figures, cached-answer ages and
      `duration_ms` a reader is told to check are read by eye.

### Ownership and criteria the revision does not reassign

**None of these has an owner.** They were docs/plan/slice-7a.md task 3's rows
and that task is deferred (2026-11-09); docs/plan/engineering.md § *The
decision register, and why it is not a document* holds the shape, and each item
below still needs the one decision this section's status line asks for.

- [x] **`S5` — the tool's help and SKILL.md give opposite instructions for the
      visit document.** [cli_day.py:111](../../src/gpx_to_trip/cli_day.py#L111)
      says the same file goes to `assemble-day --stops`; SKILL § 6 says do not
      pass it. Both describe their own path and neither says which; the
      outcomes differ by a stop placed in the day twice, and nothing checks it:
      `assemble` and `validate` have no duplicate-stop check. The SKILL.md entry
      above covers §3.1 and §4 only. **Not reconciled, deliberately** (owner,
      2026-11-09): matching, days and schedules are rewritten under the §4
      entries above, and `match-stops` and `evaluate-day` are the two commands
      whose standing that rewrite decides, so fixing the help would fix prose on
      a path about to be replaced. What carries forward instead is the
      obligation — **a visit contributes once** — as an acceptance condition of
      docs/plan/slice-7e.md task 15.
- [x] **`D4` — §9's persistence runs inside SKILL step 7, before §8
      validates**, so §9's *"Takes: the validated plan"* describes the report
      and not the plan version. One sentence covers both and needs splitting.
      The §4/§6 reorganisation entry above does not reach it. **Split
      2026-11-09** under docs/plan/slice-7a.md task 2: procedure.md §9 states
      the two takes separately and the step order is unchanged, because
      `validate-plan` reads a saved plan and `save-plan` checks structure and
      not truth — the sentence was wrong, not the order.
- [ ] **`D6` — three agent decisions rest on no recorded criterion**: whether
      the request is coherent enough to proceed (§1), when research evidence is
      strong enough to plan on (§5), and how long to allow for a researched
      stop (§6, which is P8).
- [ ] **`D7` — the run's lifecycle sits outside the ten steps**, so
      `close-run --status complete` is a judgement against a Done-when list no
      code reads.
- [ ] **`D10` — nothing a step writes records which step wrote it.** The
      manifest entry above maps documents to a plan version and a report, which
      is a different mapping; `places`/`workers`/`plans` carry a subject, not a
      step.
- [ ] **`D2`'s remaining half — does this plan answer the request.** §3.1
      resolves what the rider named and the preference entry carries the rest as
      a hint, but all 16 `validate` checks are about internal consistency and
      sources. The question is §7's **Agent owns** half and §7 is not run.
- [ ] **`§2`'s loop detection.** The infeasibility entry above answers §2's
      route-level contradiction check; `D1`'s other §2 clause — loop detection
      on a *Code owns* line with no code — is dropped by silence, and dropping
      it should be a decision.

### Code structure — the whole of the map's Parts 1, 2 and 4

None of this is implied by the revision. It is here because the map measured it
and nothing else holds it.

- [x] **`M1`–`M3` and the `cli`→`gpx_io` edge — docs/development.md § The
      package disagreed with the code in four places**, none of them a cycle:
      `assemble` also imports `schedule`; `stops` is the only importer of
      `hours`; `research` is imported by three `cli_` groups, not one; `cli`
      imports `gpx_io` for `GpxError`. **The direction held and the table
      drifted anyway**, and with the test cancelled nothing checks it.
      **Corrected 2026-11-09 under docs/plan/slice-7a.md task 1**, M2 and M3 as
      corrections rather than accepted omissions, each re-verified against the
      source rather than against the map — which stays frozen. The
      development.md entry above still owes the `propose-stages` row and
      `stops`'s standing, and does not conflict with this: it adds rows for code
      that does not exist yet.
- [x] **Part 2's verdict — `places` is three modules over one leaf.** Measured,
      not read: 14 cross-cluster references, 11 of them to two value types, and
      moving `Place`, `Category`, `CATEGORIES`, `TagFilter`, `CategoryResult`
      and `is_sheltered`/`SHELTER_TAGS` into a types leaf removes 12 of the 14,
      **acyclic without a compatibility shim**. This is the map's only measured
      design conclusion. It ends in no run by docs/plan/engineering.md
      § *Code structure*'s own test, and `propose-stages` will consume clusters
      B and C, so the ordering against the §4 entry above is the decision.
      **Assigned 2026-11-09 to docs/plan/slice-7e.md task 8a**, which runs
      before task 8 for that reason; the measurement and the verdict are
      recorded in docs/plan/engineering.md § *Is `places` one module or
      three*.
- [ ] **`C1`, `C1b`, `C3` — the conversion and identity sprawl this file
      defers.** Four dataclass/contract mirror pairs converted by hand, one of
      them written twice ([stops.py:199](../../src/gpx_to_trip/stops.py#L199)
      and [:895](../../src/gpx_to_trip/stops.py#L895)); `StopSpan` built in the
      CLI layer and nowhere else; five classes that each identify a place
      differently. §3.1's `StopCandidate` adds a sixth. The seven-model cleanup
      is named above as near-future — this records what it is for.
- [x] **`C4` — `Issue` has ten holders and `Place` four, and nothing else
      exceeds two.** The package's real coupling, which no import-direction
      test would have seen; now nothing sees it. **Dropped as a finding
      2026-11-09** (owner): both are base types — the wire format every tool
      returns an issue in, and what a discovered place is — so wide holding is
      what they are for, and the count measures their role rather than a
      coupling defect. `C3`, the five classes that each identify a place
      differently, is the half that is a defect. It was to be a docs/plan/slice-7a.md
      task 3 row and that task is deferred (2026-11-09), so it has no owner.
- [x] **Two one-line items the map found on the way**, both decided
      2026-11-09: `density_windows`
      ([places.py:776](../../src/gpx_to_trip/places.py#L776)) has no caller in
      `src/` and is the pre-`density_scan` form of the same rule — **kept for
      now**, with a line in docs/plan/engineering.md § *Is `places` one module
      or three* to check it later, because its eight references in
      `tests/test_places.py` would have to move to `density_scan` first;
      `BoundingBox` ([geo.py:34](../../src/gpx_to_trip/geo.py#L34)) was the
      only class in the package with no docstring and now has one.

### The map's own `R` list — what it never covered

- [ ] **`R1` — reconcile docs/development.md § runs' layout table row by row.**
      Done for two rows; the stale `evaluate-day` row the map found proves the
      drift is already there, and the table documents two superseded run-root
      paths.
- [ ] **`R2` — the function level**, which the map calls its main missing
      piece. A judgement sits in a function, so the decision register (task 3)
      cannot be built at module granularity. pass 1 § *Reading the tools* says
      real arithmetic lives in three places and the map never names them.
      **Dormant with the register** (deferred 2026-11-09): nothing needs the
      function level until something needs the register.
- [ ] **`R3` — the Overpass cache is a node no map holds.** `.cache/overpass`
      sits beside `runs/`, shared across runs: evidence enters a run from a
      store the run does not hold, mitigated only by the source record carrying
      the answer's age.
- [ ] **`R4` — the harness side is a black box**, and **there is no
      `.claude/settings.json`** although AGENTS.md § Code boundaries says
      permissions belong in `.claude/`. A worker writes the one node
      deliberately outside the run. May belong to docs/plan/slice-8a.md.
      **One concrete item now sits here** (2026-11-09): `WorkerResult.tokens`
      exists and nothing can populate it. No model sees its own usage, and the
      figure lives in the harness's own transcript, so filling it needs a hook
      or a reader on that side — the same layer this item is about. The wall
      time was solved without the harness, by the caller measuring the
      delegation (docs/plan/slice-7a.md P7).
- [ ] **`R5` — `tests/` is unmapped**, and `research` (787 lines, the §5
      funnel), `day` and `cli_support` have no test file of their own. This
      mattered less when task 1 ended in a test; with the test cancelled it is
      the only remaining guard question.
- [ ] **`R7` — `MODELS` ([models.py:1044](../../src/gpx_to_trip/models.py#L1044))
      publishes 17 of 24 contracts to `schema --model`.** Two of the seven
      unpublished — `ResearchCandidate`, `ResearchTopic` — are written by the
      agent, so their schema is reachable only nested inside `research-plan`.
- [ ] **`R8` — every map here is single-day.** The §4 entry above makes
      `propose-stages` exist; what is shared between days (places, research,
      route bins) and what the per-day loop costs is undrawn.
- [ ] **`R10` — 23 run directories exist and the map cites two.** What the rest
      can still be compared on is unstated.
