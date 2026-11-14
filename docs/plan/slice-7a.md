# Slice 7a — the system is reviewed and its decisions are written down, before anything else is added

**Status: closed 2026-11-14**, when docs/plan/slice-7e.md's closing run was read (§ *The closing run's reading*). Started 2026-11-06; tasks 1-7 done 2026-11-09. It
runs after docs/plan/slice-7.md's
measurement half — the two human-driven passes, docs/plan/pass-1.md and
docs/plan/pass-2.md — and before its build half. PLAN.md § Slice order carries
the sequence; the letter is identity, not sequence, which is why a slice that runs
before part of 7 can still be 7a. Not `6b`: two tracked sentences record 6b
becoming docs/plan/slice-8b.md, and reusing the letter would make both
ambiguous.

**No slice waits on its answer any more.** docs/plan/slice-7b.md —
`suggest-stops`, the terrain-and-density reading at the moment a stop's
position is decided — sits exactly on the line between a judgement a tool may
hold and one the agent keeps, and was not to be built until this slice recorded
that division. **With task 3 deferred (2026-11-09) that precondition is
lifted**: 7b draws the line for its own tool, and this slice's remaining
dependency on it is only task 5's cut, which it already had.

## What the slice is for

**Two passes produced forty-nine findings, and implementing them as features
would add capability to a system whose decisions are recorded nowhere a reader
can check.** The project owner's judgement, and the premise of this slice: the
planning *output* improves more from making every decision's criteria explicit
and from cutting what the planner has to read than from another capability on
top of what is there.

Three measurements already support it.

- **pass 2's headline.** The plan was better *because the request carried more
  constraints* — a planner that is good when told everything and poor when told
  a little is inverted, because the work this project exists to do is the part
  the rider has not specified.
- **pass 1 § *Reading the tools*.** Real arithmetic lives in three places and
  everything else is a validating serializer, so every judgement that changes
  the plan sits with the agent — on criteria that exist in no artifact. Which
  of those is a rule a tool can hold is recorded there as open, and it is this
  slice's question.
- **What planning mode loads.** `.claude/skills/plan-trip/SKILL.md` is 41.6 kB
  and docs/trip-planning/procedure.md is 45.3 kB: about 87 kB, some 22k tokens,
  before a single run artifact is read, with docs/specification.md's 112 kB
  consulted selectively on top. pass 1 § *Where a stop comes from* is the
  demonstration that the opposite is also true — a derivation three findings
  turned on existed only in the code, and was written down for the first time
  by a reader who had to reconstruct it.

## Why it is a slice and not a pass between slices

The `places` split in docs/plan/engineering.md § *Code structure* is correctly
not slice work because it ends in no run. This does — **in
docs/plan/slice-7e.md's closing run, not one of its own** (task 8). **The run
plans the request again, after the distillation, against the same track**, and
is compared with `runs/20261105T200405Z-single-day` on three things: what the
planner had to load, whether each decision in the new run traces to a recorded
criterion, and whether any §9 obligation was lost in the cutting. If the
shorter procedure produces the worse plan, the slice says so — which is the
whole reason it ends in a run rather than in four documents.

## The tasks, in the order that makes each next one safe

**1. A dependency and flow map.** What depends on what inside
`src/gpx_to_trip/`, and how a run's artifacts flow between the steps that write
and read them. docs/development.md § The package states the dependency
direction and `.claude/rules/self-review.md` asks every change to keep it;
**nothing enforces it**, so the rule is checked by whoever remembers. This is
also where *is `places` one module or three* gets a measurement rather than a
reading of the file.

**The import-direction test is cancelled** (2026-11-09, owner's decision). The
task ends in the map, not in a test; the direction stays a rule in
docs/development.md kept by review. What the test would have asserted remains
recorded in docs/plan/slice-7a-map.md § *What the test will hold, once it is
written*, and the drift it existed to catch is a triage item in
docs/plan/slice-x.md § *What slice-7a-map.md found and this file does not
carry*.

**The table is corrected and the task's own half is closed** (2026-11-09).
docs/development.md § The package now carries all four disagreements the map
measured, each re-verified against the current source rather than against the
map: `assemble` imports `schedule`; `cli` imports `gpx_io` for `GpxError` and so
is not purely an assembler of the five groups; `research` is imported by
`cli_day`, `cli_places` and `cli_plan`; `hours` is a leaf with exactly one
consumer. M2 and M3 were corrected rather than recorded as accepted, on the
owner's decision — both were omissions a reader could not see past, not errors.
**docs/plan/slice-7a-map.md is not updated and will not be**: it is the record
of how the drift was found, and it goes stale as the code moves. § The package
against the code is what the Done-when item means.

**The code-structure half is distributed, not done here** (owner,
2026-11-09). Part 2's `places` split is **docs/plan/slice-7e.md task 8a**,
because `propose-stages` consumes the two clusters it would move, and the
measurement behind it is in docs/plan/engineering.md § *Is `places` one module
or three*, which that note could not establish by reading the file.
`density_windows` is **kept for now** with a line in the same note to check it
later: it has no caller in `src/` and eight references in
`tests/test_places.py`, so deleting it is work in the tests rather than a
deletion. `BoundingBox` has a docstring. `C1`, `C1b` and `C3` are task 3 rows
and need no decision. **`R1` is deliberately not taken up**: reconciling
docs/development.md § runs' layout table row by row stays unassigned in
docs/plan/slice-x.md. **`C4` is dropped as a finding** (owner, 2026-11-09):
`Issue` and `Place` are base types, so holding them widely is their role rather
than a coupling defect, and `C3` is the half that is one.

**Task 1 is closed.** What it produced: docs/plan/slice-7a-map.md, four
corrections to docs/development.md § The package, the `places` measurement with
its verdict, and three rows handed to task 3.

**2. What data each step actually uses.** For procedure §1–§10: the artifacts
the step reads, what it writes, the decision it makes, and on what. pass 1
§ *Where a stop comes from* is the prototype and the proof that this is not
documentation for its own sake — three findings in that pass turn on a
two-stage derivation that was written down nowhere.

docs/plan/slice-7a-map.md Part 6 is this task, and **the task is closed there**
(2026-11-09). The analysis is a **pre-1.2v snapshot and is not re-verified**:
the map is frozen, and what outlives it is not the per-step table but the data
each judgement had in front of it, which task 3's register carries. The owner's
decision: procedure.md already states every step's **Takes**, **Gives**,
**Code owns** and **Agent owns**, so a second per-step table is the duplication
docs/vision.md forbids and task 5 then has to cut.

Of the three things the 1.2v revision left it owing, one is done and two are
not this slice's:

- **§9's *"Takes: the validated plan"* is split** (D4). docs/trip-planning/procedure.md
  §9 now states persistence and the report as separate takes: a version is
  saved before §8 can validate it, because `validate-plan` reads a saved plan
  and `save-plan` checks structure and not truth. The minimal fix of the two —
  the order is right and the sentence was wrong, and renumbering the procedure
  so the numbers match the run order would rewrite what eight documents cite.
- **The §3.1 row is not written here.** §3.1 is docs/plan/slice-7e.md tasks
  3–7, tool included, and a row for a step whose tool is unbuilt belongs with
  the slice that builds it.
- **The two visit-document paths are not reconciled** (S5, owner's decision).
  [cli_day.py:111](../../src/gpx_to_trip/cli_day.py#L111) says the visit
  document also goes to `assemble-day --stops`; SKILL § 6 says it must not,
  because `match-stops --stop` already put it in the day. Both are coherent
  about different flows, nothing checks the difference, and following both
  places the stop in the day twice — no duplicate-stop check exists in
  `assemble` or `validate`. It is not fixed because matching, days and
  schedules are rewritten in docs/plan/slice-7e.md and the two commands the
  conflict is between become obsolete there; the obligation that **a visit
  contributes once** is recorded as that slice's, so the rewrite carries it
  rather than inheriting the defect.

**3. The decision register — deferred out of this slice** (owner,
2026-11-09). Every judgement that changes the plan, with its owner, its
criteria, the constant behind it, the `D-` or `A-` that backs it, and whether
any check can see it. **It is not built here, and the slice claims nothing from
it.**

The shape, its inputs and the case for and against are in
docs/plan/engineering.md § *The decision register, and why it is not a
document*, which is this slice's whole output on the subject: most of the
content already exists as docs/plan/slice-7a-map.md Part 6's **Agent decides**
rows, its real output is the division docs/plan/pass-1.md § *Reading the tools*
asks for, and each row lands in procedure.md, `validate` or
docs/specification.md rather than in a file of its own. The note waits there
for the slice that needs it, which is what docs/plan/engineering.md is for.

**What the deferral costs, stated rather than absorbed.** Two Done-when items
are dropped below. docs/plan/slice-7b.md's precondition changes: the division
is no longer recorded here, so that slice draws its own line and hands a weight
to docs/plan/slice-8.md as it already plans to. `D1`'s seven **Code owns**
clauses with no code, `D2`, `D5`'s §6-against-D-25 conflict, `D6`'s three
criterion-less decisions and `D7` keep the engineering note as their holder and
no slice as their owner — recorded in docs/plan/slice-x.md rather than closed.
Task 7's eight propositions are implemented on the findings that produced them,
which is what they rested on before the register was proposed.

**4. The constants register — dropped, not moved** (owner, 2026-11-09), after
the entry was checked against what produced it. **Nothing asked for it.**
Neither pass mentions a constant; the task was written in the same commit as the
brief, justified only by *"the list docs/plan/slice-8.md reads should exist
before it runs"*; and docs/plan/slice-7a-map.md `R9` defers to this task rather
than demanding it, so the only two citations were each other's.
docs/plan/slice-8.md already carries the list — ten figures, each with its one
route named, written before this task existed — and **49 of the package's 71
module-level constants already carry their provenance in a comment above the
line**, with A-12, A-16 and A-17 in docs/specification.md as well, so a table
would be a third statement of the same sentence. What was genuinely missing is
whether any route-fitted figure is absent from that list of ten, and that is
now a line in docs/plan/slice-8.md § *What it tests* — an hour's reading inside
the slice that needs it. The 1.2v cut this task carried goes with it.

**5. Distil what planning mode loads — measured here, cut after
docs/plan/slice-7e.md** (owner, 2026-11-09). The procedure's 1.2v changes are
not yet mapped onto SKILL.md, so a cut now would be made against a skill about
to be rewritten against §3.1 and §4. **This slice records the baseline and the
analysis; the cut itself is re-measured once 7e has landed.**

**The baseline, measured 2026-11-09.** The method is **bytes, with tokens as
bytes ÷ 4** — no tokenizer runs offline, and the ratio is the standard English
estimate. What is counted is what the skill *mandates* before starting:

| Loaded | Bytes |
| --- | --- |
| `.claude/skills/plan-trip/SKILL.md` | 39,175 |
| docs/trip-planning/procedure.md | 61,331 |
| docs/vision.md § Non-negotiables — the section, not the file | 1,353 |
| **total** | **101,859 ≈ 25.5k tokens** |

docs/specification.md (111 kB) is **excluded by decision**: the skill says to
consult it, never to read it whole, so a selective read is unmeasurable and
counting it would make any cut look trivial. The figure in § *What the slice is
for* — 86.9 kB, 22k — is the stale one.

**The premise the task was written on does not hold, and this is the task's
main result.** It assumed the cutting would be driven by what is stated twice.
Measured directly:

- **Near-verbatim duplication is 9 sentence pairs**, out of SKILL.md's 245
  sentences against procedure.md's 412 (6-gram overlap ≥ 0.3). One is exact:
  *"A day resting on a topic that produced nothing is provisional, whatever the
  other topic returned."*
- **Paraphrase duplication is 16 decision ids cited in both documents**, each
  stating its rule in its own words in both — D-31, D-32, D-38, D-40 and A-12
  most clearly. That is a real breach of docs/documentation.md's third test
  (cite the id, do not re-argue it) and it totals **27 sentences, 3,621 bytes,
  9.2% of SKILL.md**.
- So **deduplication yields at most 3.5% of the load**, and it is the hardest
  3.5% to remove: each restatement is the sentence where a flag meets a rule,
  which docs/documentation.md's first test puts in the skill.

**Where the weight actually is: 24.2% of procedure.md describes steps the skill
declares it does not run.**

| Section | Bytes | What SKILL.md says about it |
| --- | --- | --- |
| §3.1 Resolve what the rider named | 3,039 | no tool exists |
| §4 Propose stages | 7,060 | *"nothing chooses stage boundaries"* |
| §7 Review the trip as a whole | 3,336 | *"needs a delegated audit pass"* |
| §10 Handle corrections | 1,418 | *"one pass only"* |
| **total** | **14,853** | all four under § *What this skill does not do* |

That is also where the 1.2v revision's growth went — §3.1 is new and §4 nearly
doubled — which answers the third decision this task owed with a measurement
instead of a preference: §3.1 and §4 are 10.1 kB of load for work that cannot
currently happen.

**So the cut is a loading decision, not a deletion**, and that is what makes it
7e's successor rather than this slice's work. Deleting the 3.6 kB of
restatement is the only cut that *stays* cut; having the skill name the
procedure sections for the steps it runs is worth 14.9 kB and weakens
*"procedure.md is the contract"* — and 10.1 kB of it comes back the moment 7e
gives §3.1 and §4 their tools. **Which is the reason to measure again after
7e**: by then the §3.1 and §4 prose is live, SKILL.md has been rewritten
against it, and a cut made then is made once.

**The honest conclusion, recorded whichever way the cut goes:** these documents
are not bloated by duplication. They are large because the procedure describes
eleven steps while the skill runs seven, and because both layers state the same
rules in their own vocabulary by design.

**6. A projection over tool responses.** `--field`, or `--format text`, or a
response that carries less by default — pass 1 recorded that getting three
figures out of `evaluate-day` took a throwaway script and that this happened at
nearly every step, and **pass 2 recorded the consequence**: a report published
an arrival time estimated by hand. The envelope itself is right and is not
being changed (D-02, and the owner's standing preference for one
self-describing shape per tool). This is milestone 3.5's unfinished
tool-interface pass, and it belongs here because it is friction removal, not a
capability.

**Built 2026-11-09: `--field <path>`, repeatable, on every subcommand** —
D-02e, with QuickStart.md § *Reading one figure* as the caller's statement of
it. The decisions, all the owner's: a field selector rather than a text
renderer or a lighter default; the **five keys kept** and only `data` narrowed,
so `issues` cannot be projected away; paths **relative to `data`**, dotted, with
list indexes as steps; **read-only**, applied after the call is recorded, so the
event log holds the call and not the view; and an unresolved path an **error**
(`field_unknown`, exit 1), never a null. **Registered once** in
[cli.py](../../src/gpx_to_trip/cli.py) over `subparsers.choices` rather than
declared per command: it is a property of the envelope, so a new subcommand
gets it by existing and it shows in every `--help`.

**What it is measured against.** `evaluate-day` over
`example/single-day.gpx` returns 6,440 bytes in 148 pretty-printed lines, 23
keys under `data`, of which `data.stops` alone is 3,025 bytes — 47%. The three
figures pass 1 needed come back in 290 bytes. **The measurement also ruled out
one of the three candidate mechanisms**: nothing in that 6.4 kB is padding, so a
narrower default would delete the derivation D-02c keeps rather than shorten a
response.

**What it does not fix.** A projection cannot reach a figure that does not
exist, so pass 2's wrong arrival needs **P3** — an approximate per-stop
arrival on the stop — and this task only removes the reprocessing. Both are
needed for that finding to close.

**The option is the general mechanism, not a per-command entry**, and the sweep
it suggests is recorded rather than done: four other flags are declared in two
or more command modules — `--places` (5), `--ascent-threshold-m` (3), `--day`
and `--bin-km` (2 each) — each repeating the flag and its default while the
help text states why *that* command reads it. docs/plan/engineering.md
§ *Options declared more than once* holds the measurement; it is milestone
3.5's surface review rather than this slice's.

**7. Implement the selected improvements.** **P5 moved out on 2026-11-09**: its
redirect half and its `propose-areas` half are both docs/plan/slice-7d.md, which
generalises them to D-02d's rule for every writer rather than fixing two names.
The remaining eight are this task's. The list **is** written, in
§ *The selected work* below: the first tier of the propositions the two passes
yielded, chosen by consequence rather than by convenience, on the project
owner's decision of 2026-11-06. Each entry still carries the register row that
justifies it, which is why the work comes after tasks 1–6 and not before them.

**What the owner settled on 2026-11-09, out of reviewing
docs/plan/slice-7a-map.md against the open questions.**

- **P3 lands on the planned stop in `assemble-day`'s day**, not in
  `evaluate-day`'s response. The map's `S6` is the reason: *"`report.md` is the
  deliverable and the only required artifact outside the tool chain. Nothing
  writes it, nothing reads it, and no check sees it"* — and pass 2's wrong
  published arrival was a figure in that file. In the plan the arrival reaches
  the report and `validate` can see it. **The buffer convention is stated in
  §9**, where the report is written: a published time is buffer-free, with the
  buffer stated once.
- **P4 replaces the speed model rather than calibrating it** — **built
  2026-11-09**, A-05a. A stated average is `distance / avg_speed` with no
  climbing penalty, and a day says which of the two models produced its
  figures. Calibration is what both passes effectively attempted and it gives
  figures a rider does not recognise. The relocation pass 1 measured — the meal
  mark from km 23.26 to km 27.08, out of the only restaurant cluster — is not
  avoided by this and is not meant to be: a stop's position *is* a riding-time
  mark, so a day ridden faster has its breaks elsewhere. What the change
  removes is a day whose hours are the rider's while its recorded model is the
  project's. The map had nothing on this one; the two passes remain its whole
  evidence.
- **P7 collects per-worker spend as data, serialised in files** — **built
  2026-11-09**. The map's `S8` is the reason the fields alone would not have
  been enough: *"the spend figures, the cached-answer ages and the per-call
  `duration_ms` a reader is told to check are all read by eye. P7's
  `runtime_s`/`tokens` lands in the same place."* So the fields are on
  `WorkerResult` and therefore in the result file, and the response returns the
  three axes together under `data.cost`.

  **The first attempt asked the workers for both figures and neither could
  supply one** — their tools are `Read`, `Write`, `WebSearch` and `WebFetch`,
  so there is no clock, and no model can see its own token usage; a slash
  command like `/context` is the client's and not callable by an agent. Asking
  anyway would have produced two permanent nulls and a warning that fires on
  correct behaviour, and worse, invited an invented figure — the fault P8 was
  about. So each axis sits with the party that can know it: the worker counts
  retrievals, **the caller times the delegation** (`--runtime-s`), and the
  tokens wait on the harness, recorded as an item on docs/plan/slice-x.md's
  `R4`.

  **What is deliberately not built**: nothing totals the axes across workers or
  across runs — that is the cross-run reading the owner wants next, and
  `merge-research`'s own spend report stays retrievals-only until
  docs/plan/slice-8a.md's funnel needs more. Collection starts now so the data
  exists to read.
- **P8 landed as the §6 sentence, the sourced figure, and §1 recording the
  rider's stop preference** (2026-11-09). The example settled the first part:
  §6 *permitted* pass 1's 45 minutes, so that sentence changed rather than
  gaining a clause. The figure is three fields — `visit_minutes`,
  `visit_minutes_source_id`, `visit_time_unknown` — on `Candidate`,
  `CandidateFinding` and `MergedCandidate`: a figure with no source is refused,
  two workers disagreeing leave the merged figure null with each figure on its
  own finding, and looked-for-and-absent is a different answer from never
  asked. `stop_preferences` is a rider-only field at §1, recorded and reasoned
  about nowhere yet. No `validate` check — nothing could compare a duration
  against a figure until the figure existed, and docs/plan/slice-7c.md's *a
  reported figure comes from an artifact* is where that check belongs. The
  precedence — the rider's figure, a sourced figure, zero — and what is *not*
  an origin are docs/plan/slice-8a.md § *Where a visit's minutes come from*,
  whose row 1 is docs/plan/slice-7e.md task 4a and whose floor is 8a's own.

**The bound was widened with that selection, deliberately and once.** The
earlier bound — every change is a deletion, a consolidation, a check or a
projection — selected for what was easy to fit rather than for what a rider
gets, and it put two defects producing wrong figures today outside the slice.
What remains excluded is a new **rule**: the kind weight, a density term,
anything that changes how a plan is decided rather than whether its figures are
right and its evidence is kept. Those go to the slice that needs them, with the
register entry this slice wrote as their input.

**8. The closing run is docs/plan/slice-7e.md's closing run, read by three
slices** (decided 2026-11-09, moved from 7d to 7e on 2026-11-10). It runs after
7d's alignment and the three defect fixes, because a run that plans 1.2v
through tools that overwrite each other cannot show where a figure came from,
and after 7e, because §3.1 and §4 have no tools until that slice builds them
and the skill does not contain the two steps until it maps them — so a 7d run
would have measured an agent improvising from procedure prose. **One run, three
readers**: the three criteria of § *Why it is a slice* are read here, 7d's
traceability criteria in that file, 7e's variant comparison in its own, no file
restating another. This slice is not finished until that run is read.

## The selected work

The two passes yielded forty-nine findings. These nine are task 7's list,
**selected on 2026-11-06** by consequence rather than by what fits the slice:
an earlier draft ranked candidates by the old bound and the owner rejected it,
because that selects for convenience rather than for what a rider gets. The
three questions the selection answered:

1. does it produce a wrong figure, or lose evidence, in a run today;
2. does every run hit it, or only a request shaped a particular way;
3. what does it cost — a tie-break, never the reason an entry ranks higher,
   and never a reason to defer: a cheap fix is fine to take alongside a larger
   one, and several of these are an hour each.

**P1 to P7 are each wrong output or lost evidence in every run**, and four of
them fall outside the slice's original bound, which is why that bound was
widened rather than the entries dropped — see task 7. **P8 and P9 are here for
a different reason**: both are a sentence of rule in §6 that was decided by the
findings themselves, both were assigned on 2026-11-06 because they are small
enough to finish inside this slice rather than wait for one of their own, and
neither is a new rule in the sense task 7 excludes — each states what the
procedure already meant.

| # | Proposition | In bound | Finding |
| --- | --- | --- | --- |
| P1 | **Done 2026-11-09.** An arrival counts the day's stop additions, so an opening hour is checked against the hour the rider actually arrives. The fix is in `arrival_times` ([stops.py:993](../../src/gpx_to_trip/stops.py#L993)), not in `_decided_arrival` as the map had it: both paths read `day["stops"]` and neither saw `day["stop_additions"]`, and `_decided_arrival` delegates, so one fix covers the derived stops and the decided ones. An addition counts where its mark is strictly earlier, which also stops a decided stop placed from an addition's own document counting that addition against its own arrival. An addition nothing can place makes every arrival unknown rather than optimistic | no — a defect fix | pass 1 § *A derived stop's arrival does not count the decided stops before it* |
| P2 | **Done 2026-11-09.** `match-stops` places a day whose stops the rider stated. `day_has_no_stops` now refuses only a call with nothing to place in either list — no derived stops **and** no `--stop` document — and the message says where a stated day's stops arrive. The map confirmed this is restoring what §6 assigns to code rather than extending it: *Code performs* includes the position, the reach cost and the weight *"for rule-placed and decided stops alike (D-40)"* | no — a defect fix | pass 2 § *`match-stops` cannot place a day whose stops the rider stated* |
| P3 | **Done 2026-11-09.** `arrival` on a planned stop — about when the rider reaches it, `HH:MM`, written by `match-stops` for every stop it places and carried into the plan by `assemble-day`. Approximate by decision and **buffer-free**, with §9 stating the convention once: the day's `buffer_h` absorbs the difference and `finish_time`/`day_end_time` are the figures that include it. A stop nothing could place carries no arrival. It lands on the plan rather than in `evaluate-day`'s response because the map's `S6` says nothing reads `report.md` and no check sees it — in the plan the figure reaches both the report and `validate` | partly — a projection plus a §9 rule | decided; pass 2 § *The report published a wrong arrival time*, pass 1 § *An early finish offered no time* |
| P4 | **Done 2026-11-09.** `--avg-speed-kmh` on `evaluate-day` and `validate-plan`, and a stated average **replaces** the model rather than calibrating it (owner's decision: calibration is what both passes effectively attempted and it gives figures a rider does not recognise). The riding time is the distance at that average, the climbing carries no penalty — the rider's own average already contains it — and `assumptions.model` reads `stated-average-speed` with `avg_speed_kmh` in place of the two parameters (A-05a). Two places read the model back rather than re-deciding it: `stops.day_legs`, so a stop is moved by the figures that placed it, and `validate._day_speed_model`, so a day is not rechecked against a model it was never built with. **The stops move with the speed, which is accepted**: a stop's position is a riding-time mark, so pass 1's relocation from km 23.26 to km 27.08 is the arithmetic working, not a defect | no — a new parameter | decided; pass 1 § *A stated average speed has nowhere to go* |
| P5 | An artifact's name carries what distinguishes the call, so a second call cannot silently destroy the first — `propose-areas` per `--core-factor`, the fixed `day-1-schedule.json` redirect | yes, a check | pass 2 § *Evidence the run does not hold*, § *Smaller things* |
| P6 | A tool response can be read without reprocessing it — **done 2026-11-09**, `--field` (D-02e) | yes — it is task 6 | pass 1 § *Reading a tool response*, and pass 2's wrong published figure as its consequence |
| P7 | **Done 2026-11-09.** `runtime_s` and `tokens` on `WorkerResult`, serialised into `workers/<worker>-<n>.json`, with `data.cost` returning the three axes together. **Each axis belongs to the party that can know it**, which the first implementation got wrong: the retrievals are the worker's count; the **wall time is the caller's**, measured around the delegation and passed as `save-worker-result --runtime-s`, because a research worker's tools are `Read`, `Write`, `WebSearch` and `WebFetch` and none is a clock; **tokens nothing supplies yet** — no model sees its own usage, the figure is in the harness transcript, and the field is where it will land. Missing runtime warns (`worker_runtime_unreported`), a measured figure disagreeing with a stated one is saved and both reported (`worker_runtime_restated`), and a missing token count reports nothing because nobody withheld it. **A fourth figure is derived from the run itself** (owner's suggestion, 2026-11-09): `elapsed_since_plan_s`, the gap between the research plan and the result, which costs nothing because both timestamps are already there — an upper bound covering the briefs and any parallel worker, so it keeps its own field, never fills `runtime_s`, and downgrades the missing-measurement issue to `info`. Neither new axis is capped | no — new fields | decided; pass 2 § *A worker reports one axis of its cost* |
| P8 | **Done 2026-11-09**, in three parts. The §6 sentence **changed** rather than gaining a clause: *"its duration is an estimate unless a source gives one, and it is labelled as such"* is what made pass 1's 45 minutes compliant, and it now reads that the duration is the figure a source gave for a visit of that form or the rider's own, with no source meaning a question rather than a number. The figure has somewhere to live: **`visit_minutes`, `visit_minutes_source_id` and `visit_time_unknown` on `Candidate`, `CandidateFinding` and `MergedCandidate`** — a figure with no source is refused, and looked-for-and-absent is distinct from never-asked. And §1 **records `stop_preferences`**, the rider's own words about what stops are for, as a rider-only field nothing reasons about yet. The precedence as a whole is docs/plan/slice-8a.md § *Where a visit's minutes come from* | yes — a §6 rule, three contract fields and one request field | pass 1 § *An unsourced duration was invented for a reduced visit* |
| P9 | **Done 2026-11-09.** Three kinds of unknown, told apart by **who can settle them**: a preference the rider has not stated and a decision that is theirs are **asked** — each settled in a sentence, at no cost — while a fact about the world is **retrieved** (§5) or carried as a verification task naming what would settle it. A decision is never filed as an uncertainty or an open question in place of asking it, and where the rider cannot be reached it is recorded as a question put to them. Stated as **D-04a** (whose unknown it is, beside D-04's unknown-stays-unknown), in procedure §6 with §9's reporting half and in SKILL § 7; `DayJudgement.uncertainties` and `Plan.open_questions` carry it in the published schema, where an agent writing the document meets it. **No check**: which kind an unknown is cannot be read off prose, and a heuristic over wording would be the invention the rule is against | yes — a §6/§9 rule, and small | pass 1 § *A decision was filed as an uncertainty instead of being asked* |

## What the propositions not selected became

The rest of the two passes' proposition list was moved on 2026-11-06 rather
than left ranked behind the selection, so nothing waits here for a slice that
has already chosen its work.

- **The categories discovery does not query** — a natural feature
  (`natural=water`, `peak`, `beach`), a settlement (`place=*`), and `toilets`,
  which is defined and has never been queried — went to
  docs/plan/slice-8b.md, which already owned the settlement half. The
  natural-feature gap is the cheapest finding in either pass and the one that
  made a day `provisional`, so it is first among that slice's categories rather
  than an addition to it.
- **The kind component in `candidate_weight`, and a density term over
  `route-bins-*.json`** stay with docs/plan/slice-7b.md. They are rules, which
  is the one class this slice still excludes, and 7b is the slice that reads
  density at the moment a stop's position is decided.
- **Everything else** — §3's local match of a rider-named stop, the rule that a
  reported figure comes from an artifact, `maxLength` in the published schema,
  the `--to-km` trap, a closed run being immutable, the
  `request_provenance_names_no_value` message, and `selected_by` on
  `ResearchCandidate` — went to **docs/plan/slice-7c.md**, written for them.
  They are one slice because they are one subject: what the contract states,
  and what the run can show. Not docs/plan/slice-8.md, whose whole job is
  judging route-fitted constants against a second route, and none of these is a
  constant.

## The closing run's reading (2026-11-14)

Read on docs/plan/slice-7e.md's closing run, `runs/20261114T110140Z-single-day`
(task 21, run 3), against `runs/20261105T200405Z-single-day`. The two requests
differ: the closing run's was new rider words, as the owner had the runs
varied on 2026-11-14. The ride is the same track, with the same fortress,
lake and Świdnica walk.

- **What the planner had to load.** SKILL.md 38,122 bytes, procedure.md
  64,377 and vision.md § Non-negotiables, all read whole: about 104 KB,
  against task 19's 107,691. On top of that come about 13 KB of development
  instructions (CLAUDE.md, AGENTS.md, both `.claude/rules/` files and the
  owner's memory index). They load into the coordinator's session and
  planning needs none of them; the workers drop them with `omitClaudeMd`,
  which the coordinator cannot. The schemas, eight of them, were read on
  demand and not measured. The context was about 185k at close, which is
  docs/plan/slice-7e.md task 21's cost reading. The cut is
  docs/plan/slice-7g.md task 7's.
- **Each decision traces to a recorded criterion** — mostly. The variant and
  buffer are traced by `selection-v<N>.json`'s reason and alternatives, the
  research distribution by a note per candidate in `research-plan-1.json`, and
  the rider's answers by request versions. Two decisions have no field where
  they are made. Which of 26 Żabka shops (`save-stop-candidates` takes no
  reason) lives only in the day judgement and a note. The reading of
  "Saturday" as 2026-11-21 lives only in the plan's assumptions, because
  `save-request` refuses a field that is both stated and assumed, so a stated
  value cannot carry its interpretation. Both are in docs/plan/engineering.md
  § *What the closing run of slice 7e found*.
- **No §9 obligation lost by the planner.** The notice, register and
  checklist are present, every marker is replaced, published times are
  buffer-free with the buffer stated, and questions are kept apart from
  verification tasks. **The tool breaks one**: `save-report`'s header puts
  internal paths and the run id in the rider's report. Recorded in
  docs/plan/engineering.md § *What the closing run of slice 7e found*.
- **The shorter procedure did not plan it worse.** The comparison is
  docs/plan/slice-7e.md's reading.

## Done when, all observable in the closed run

- **docs/development.md § The package agrees with the code** — **met
  2026-11-09**: the four disagreements the map measured are corrected in the
  table and the prose, each re-verified by re-extracting the imports. The map
  itself is frozen, so what the item asserts is the table against the source,
  not the table against the map. With the import-direction test cancelled
  (task 1) the direction stays a rule kept by review, so this is the one
  Done-when item that ends in a document rather than in a check.
- **Every procedure step names the data it uses and the decision it makes**, so
  no decision's data path is discoverable only by reading the source — **met
  2026-11-09, by the ten steps of docs/plan/slice-7a-map.md Part 6 plus
  procedure.md's own per-step contract**. §3.1 is excluded by decision: it is
  docs/plan/slice-7e.md's, tool included. The map's reading is a pre-1.2v
  snapshot and no document replaces it, because what task 3 needs from it is
  the data behind each judgement and not the table.
- ~~**Every plan-changing judgement is in the decision register.**~~ Dropped
  2026-11-09 with task 3; docs/plan/engineering.md § *The decision register,
  and why it is not a document* holds what it would have been.
- ~~**Every constant is in the constants register.**~~ Dropped 2026-11-09 with
  task 4; completing docs/plan/slice-8.md § *What it tests* is what replaces
  it, there.
- **What planning mode loads is measured, by a stated figure and a stated
  method** — **met 2026-11-09**: 101,859 bytes, ≈ 25.5k tokens, with
  docs/specification.md excluded as a selective read. **Smaller is not this
  slice's**: the cut waits for docs/plan/slice-7e.md to map the 1.2v procedure
  onto SKILL.md, and is re-measured then (task 5). So no §9 obligation can be
  lost to cutting here, because nothing is cut here.
- **A tool response can be read without reprocessing it** — **met
  2026-11-09**: `--field` on every subcommand (D-02e), with the three figures
  pass 1 needed coming back in 290 bytes of the 6,440 the full response
  carries.
- **None of the implemented improvements is a new rule.** The register row each
  was to cite is dropped with task 3, so what justifies an entry is the pass
  finding in § *The selected work*, which is where it came from.
- **The seven entries of § *The selected work* are implemented, or refused in
  this file with the reason.** P1 and P2 are regression-tested on the scenarios
  the passes named: a day whose addition moves a later stop across a mapped
  opening boundary, and a day every one of whose stops the rider stated. P3's
  arrival is approximate by decision, so what is asserted is its existence and
  one convention — a published time is buffer-free — not a precision; both are
  asserted as of 2026-11-09, the convention in procedure.md §9 and the figure
  by a day whose first break reads 09:00 against a 45-minute buffer and a
  14:35 finish.
- **docs/plan/slice-7e.md's closing run plans the request again and is compared
  against `runs/20261105T200405Z-single-day`**, with this slice's third of the
  comparison in this file — including the honest outcome if the distilled
  procedure planned it worse.
- `validate-plan` exits `0` and the run closes `complete`.

## Deliberately not in this slice

- **The pass 1 and pass 2 feature fixes that were not selected**, each named
  with the slice that owns it, so the exclusion is a destination rather than a
  deferral. This slice gives each of them a register row to be designed
  against. Folding them in would make the slice the complexity it was created
  to prevent.
  - **Rules, which is the one class the widened bound still excludes:** a
    density term over `route-bins-*.json` → docs/plan/slice-7b.md, which is
    where a stop's position reads terrain and density and which already waits
    on this slice's division; whether an addition displaces the break next to
    it → docs/plan/slice-8.md, with the stop-budget notes in
    docs/plan/engineering.md § *What a day's stop time may contain*; **the kind
    component in `candidate_weight`** → docs/plan/slice-8.md as well, assigned
    there on 2026-11-06 because docs/plan/slice-7b.md refuses it as belonging
    with the placement weights and slice 8 is the slice that holds them. An
    earlier draft of this file sent it to 7b, which that slice's own § *Deliberately
    not in this slice* contradicts.
  - **The categories discovery does not query** — a natural feature, a
    settlement, and water derived from supplies and food coverage rather than
    searched as a category of its own → docs/plan/slice-8b.md, which already
    owned the settlement and took the rest on 2026-11-06.
  - **What the contract states, what the run can show, and three decided
    rules** — §3's local match of a rider-named place, a reported figure coming
    from an artifact, `maxLength` in the published schema, the `--to-km` trap,
    a closed run being immutable, the `request_provenance_names_no_value`
    message, `selected_by` on `ResearchCandidate`, and — assigned 2026-11-06 —
    the **subtraction checkpoint**, the handling of an **activity at a day's
    end**, and reading **what a relocated stop is near** →
    **docs/plan/slice-7c.md**.
  - **The research findings** → docs/plan/slice-8a.md's funnel, with both pass
    files now naming it as their owner.
  - **Two things are deferred rather than assigned**, both on 2026-11-06: the
    plan opening as a recommendation, because the run's own data and a bumped
    version carry a plan's state well enough for now
    (docs/plan/pass-1.md § *The plan opens as a recommendation and is specified
    by the rider*); and whether project `CLAUDE.md`/`AGENTS.md` reach a
    planning worker's context, now in docs/plan/future.md.
  - **The controlled brief** — pass 1 § *What a controlled brief has to
    answer* and pass 2 § *A worker's starting context*, the same question from
    two sides, and the owner's own stated priority out of pass 1 → it joined
    docs/plan/slice-8a.md on 2026-11-06, with the owner's note that it may be
    split out again at the design stage. It was the last finding from either
    pass without a destination, so **every finding both passes produced now has
    one**.
  - **The three defects are *in* this slice, not excluded.** `_decided_arrival`
    ignoring `stop_additions`, the report's mixed buffer conventions with no
    per-stop arrival anywhere in a run, and `match-stops` refusing a day whose
    stops the rider stated — the third costing a whole day's reach costs,
    candidate weights and hours-against-arrival checks rather than one figure.
    They are P1, P2 and P3 of § *The selected work*, and they are the reason
    the bound was widened: a bound that put a wrong figure outside the slice
    was selecting for convenience.
  - **The stated-average speed is no longer excluded** either. The owner
    decided on 2026-11-06 that the speed model is a tuning parameter and a
    stated average is one of its parameters, wanted at once; it is P4, and
    docs/plan/pass-1.md § *A stated average speed has nowhere to go* carries
    the decision and the flag.
- **The 1.2v alignment itself.** docs/plan/slice-7d.md is the artifact-identity
  half and docs/plan/slice-7e.md is §3.1 and §4; this slice hands the first its
  distillation and the second its registers, and implements neither. Written
  2026-11-09, when the owner's priority became aligning with the revised
  procedure as soon as possible.
- **The checkpoint between the cheap pass and the dear one**, and **the
  controlled brief** — pass 1's own sections, each a slice's worth of design,
  and both better specified once the decision register says who owns what.
- **Slice 7's build half.** Constraints gaining structure, and a check that
  reads a mid-run constraint, are docs/plan/slice-7.md tasks 3–6 and come after
  this.
- **Verdicts on the route-fitted constants.** This slice lists them;
  docs/plan/slice-8.md is where a second route judges them.
- **Formal architecture documentation.** Deferred in PLAN.md and still
  deferred; what this slice writes is a map and two registers, each with a
  reader and a use.
- **A second route, and multi-day**, the latter still blocked on detour
  costing.

## What it hands the slices after it

**Much less than it promised, because both registers are gone** — task 3
deferred, task 4 dropped. What it does hand on: a corrected module table, the
`places` measurement, three defects fixed and five more propositions
implemented, the per-step reading in docs/plan/slice-7a-map.md Part 6, and —
the one thing every later slice gets — a smaller thing to load.
docs/plan/slice-8a.md still gets the stage boundaries stated rather than
inferred, which is docs/plan/slice-7e.md's doing as much as this slice's.

**What it no longer hands on, named so nobody waits for it**:
docs/plan/slice-7.md's build half does not get a list of the decisions a
mid-run constraint would have to reach; docs/plan/slice-7b.md does not get the
division between a judgement a tool may hold and one the agent keeps, and draws
its own; docs/plan/slice-8.md completes its own constants list, inside § *What it
tests*;
docs/plan/slice-7c.md has no register to check its schema and evidence entries
against; and docs/plan/slice-9.md does not get a written statement of what each
decision was supposed to be made on, which docs/plan/engineering.md § *The
decision register, and why it is not a document* records as the benchmark's one
unmet dependency.
