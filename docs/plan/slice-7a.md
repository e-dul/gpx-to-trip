# Slice 7a — the system is reviewed and its decisions are written down, before anything else is added

**Status: started 2026-11-06.** It runs after docs/plan/slice-7.md's
measurement half — the two human-driven passes, docs/plan/pass-1.md and
docs/plan/pass-2.md — and before its build half. PLAN.md § Slice order carries
the sequence; the letter is identity, not sequence, which is why a slice that runs
before part of 7 can still be 7a. Not `6b`: two tracked sentences record 6b
becoming docs/plan/slice-8b.md, and reusing the letter would make both
ambiguous.

**One slice already waits on its answer.** docs/plan/slice-7b.md —
`suggest-stops`, the terrain-and-density reading at the moment a stop's
position is decided — sits exactly on the line this slice has to draw between a
judgement a tool may hold and one the agent keeps, and is not built until that
division is recorded here.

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
docs/plan/slice-7d.md's run, not one of its own** (task 8). **The run plans
pass 2's request again, after the distillation, against the same track**, and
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

**2. What data each step actually uses.** For procedure §1–§10: the artifacts
the step reads, what it writes, the decision it makes, and on what. pass 1
§ *Where a stop comes from* is the prototype and the proof that this is not
documentation for its own sake — three findings in that pass turn on a
two-stage derivation that was written down nowhere.

docs/plan/slice-7a-map.md Part 6 is this task, and it owes three things after
the 1.2v revision: a **§3.1 row** — the procedure now has eleven steps and the
map reads ten; §9's *"Takes: the validated plan"* **split**, because one
sentence covers the report and the plan version and a reader cannot tell which
(D4); and the **two visit-document paths stated**, after which one of
[cli_day.py:111](../../src/gpx_to_trip/cli_day.py#L111) and SKILL § 6 is wrong
and gets fixed (S5).

**3. The decision register.** Every judgement that changes the plan, with: who
owns it — a rule in code, or the agent — the criteria it is made on, the
constant behind it if there is one, the `D-` or `A-` that backs it, and
**whether any check can see it**.

Its input is the **function level**, which docs/plan/slice-7a-map.md calls its
own main missing piece (R2): a judgement sits in a function, so the register
cannot be built at module granularity. Four map findings are rows rather than
prose — D6's three decisions resting on no recorded criterion, D7's
`close-run --status`, D10's artifacts naming no step, and S1's four commands
where `--run` is optional. And **five entries of docs/plan/slice-x.md are
already register answers** — the §3.1 match rule, D-40's scope, D-25 against
§6's three verbs, where a placeless preference lives, and detour costing — so
the register either absorbs each as settled or contradicts it; the second is a
result, like a decision with no criterion. This is the architecture review, and it is
what answers pass 1's open question: the kind weight and a density term are
rules a tool can hold, "is this fort worth the detour" is not, and the division
is the output rather than a preference for more tools. A decision with no
recorded criterion is listed as having none; that is a result, not a gap to
fill with a plausible rule.

**4. The constants register, with provenance.** Each figure, where it lives,
what it was fitted to, and what evidence it has. They are scattered across
`overpass.py`, `places.py`, `schedule.py` and `stops.py`, and
docs/plan/slice-8.md's entire job is giving each a verdict against a second
route — so the list it reads should exist before it runs. **The register is cut
at the 1.2v tool set**: `propose-stages`' own constants are excluded by date
rather than missing, and docs/plan/slice-7e.md adds them.

**5. Distil what planning mode loads.** Measured before and after. The cutting
is driven by what tasks 2–4 expose as stated twice, not by a target length: a
sentence in SKILL.md that restates procedure.md, a step whose criteria are now
in the register, a `D-` paraphrased in three places. docs/vision.md already
forbids the duplication; this is the first pass that measures it.

**The baseline is re-measured against 1.2v before the cut, and the figure in
§ What the slice is for is the stale one.** SKILL.md is 39.4 kB and
procedure.md 61.2 kB — 100.6 kB, some 25k tokens — against the 86.9 kB / 22k
recorded there: the 1.2v revision added 8.3 kB on top of 7.6 kB added since the
figure was written. Three things land with the measurement: the **method**
(bytes or tokens, and whether the selective docs/specification.md reads count),
the **stated-twice list re-derived against the 1.2v text** rather than against
sentences that have moved, and a decision on whether **§3.1 and §4's new prose
counts against the target** or is excluded as not-yet-live. The second decision
is what unblocks docs/plan/slice-7e.md task 19: SKILL.md's §3.1 entry is output
of the cut under the first reading and an addition to defer under the second.

**6. A projection over tool responses.** `--field`, or `--format text`, or a
response that carries less by default — pass 1 recorded that getting three
figures out of `evaluate-day` took a throwaway script and that this happened at
nearly every step, and **pass 2 recorded the consequence**: a report published
an arrival time estimated by hand. The envelope itself is right and is not
being changed (D-02, and the owner's standing preference for one
self-describing shape per tool). This is milestone 3.5's unfinished
tool-interface pass, and it belongs here because it is friction removal, not a
capability.

**7. Implement the selected improvements.** **P5 moved out on 2026-11-09**: its
redirect half and its `propose-areas` half are both docs/plan/slice-7d.md, which
generalises them to D-02d's rule for every writer rather than fixing two names.
The remaining eight are this task's. The list **is** written, in
§ *The selected work* below: the first tier of the propositions the two passes
yielded, chosen by consequence rather than by convenience, on the project
owner's decision of 2026-11-06. Each entry still carries the register row that
justifies it, which is why the work comes after tasks 1–6 and not before them.

**The bound was widened with that selection, deliberately and once.** The
earlier bound — every change is a deletion, a consolidation, a check or a
projection — selected for what was easy to fit rather than for what a rider
gets, and it put two defects producing wrong figures today outside the slice.
What remains excluded is a new **rule**: the kind weight, a density term,
anything that changes how a plan is decided rather than whether its figures are
right and its evidence is kept. Those go to the slice that needs them, with the
register entry this slice wrote as their input.

**8. The closing run is docs/plan/slice-7d.md's run, read by two slices**
(decided 2026-11-09). It runs after that slice's alignment and the three defect
fixes, because a run that plans 1.2v through tools that overwrite each other
cannot show where a figure came from — and because §3.1 and §4 have no tools, so
the run performs them by hand and records what that costs as
docs/plan/slice-7e.md's design input. **One run, two readers**: the three
criteria of § *Why it is a slice* are read here, the traceability criteria
there, neither file restating the other.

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
| P1 | `_decided_arrival` counts the decided stops before a derived one, so an opening hour is checked against the hour the rider actually arrives | no — a defect fix | pass 1 § *A derived stop's arrival does not count the decided stops before it* |
| P2 | `match-stops` places a day whose stops the rider stated, instead of refusing it — reach cost, candidate weight and hours-against-arrival on a stated-stops day | no — a defect fix | pass 2 § *`match-stops` cannot place a day whose stops the rider stated* |
| P3 | An approximate per-stop arrival exists as a figure, and a published time is buffer-free with the buffer stated once | partly — a projection plus a §6 rule | decided; pass 2 § *The report published a wrong arrival time*, pass 1 § *An early finish offered no time* |
| P4 | `--avg-speed-kmh`: the speed model's parameters include a stated average | no — a new parameter, and already started | decided; pass 1 § *A stated average speed has nowhere to go* |
| P5 | An artifact's name carries what distinguishes the call, so a second call cannot silently destroy the first — `propose-areas` per `--core-factor`, the fixed `day-1-schedule.json` redirect | yes, a check | pass 2 § *Evidence the run does not hold*, § *Smaller things* |
| P6 | A tool response can be read without reprocessing it | yes — it is task 6 | pass 1 § *Reading a tool response*, and pass 2's wrong published figure as its consequence |
| P7 | `runtime_s` and `tokens` on `WorkerResult`, recorded and enforced nowhere — an unreported spend is unknown, not zero, and research is 31% of a run's wall time | no — new fields | decided; pass 2 § *A worker reports one axis of its cost* |
| P8 | A reduced visit takes the worker's own figure or becomes a question — a figure nobody stated is not an estimate but an invention, and `validate-plan` cannot tell them apart | yes — a §6 rule, and small | pass 1 § *An unsourced duration was invented for a reduced visit* |
| P9 | A preference or a decision is asked, a fact about the world is retrieved, and a decision is never recorded as an uncertainty | yes — a §6/§9 rule, and small | pass 1 § *A decision was filed as an uncertainty instead of being asked* |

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

## Done when, all observable in the closed run

- **The dependency map and docs/development.md § The package agree**, with the
  three disagreements the map measured (M1–M3) either corrected in the table or
  recorded as accepted. With the import-direction test cancelled (task 1) the
  direction stays a rule kept by review, so this is the one Done-when item that
  ends in a document rather than in a check.
- **Every procedure step names the data it uses and the decision it makes**, so
  no decision's data path is discoverable only by reading the source — eleven
  steps after 1.2v, §3.1 included.
- **Every plan-changing judgement is in the decision register** with an owner,
  its criteria, and whether a check sees it — the ones resting on no recorded
  criterion named as such.
- **Every constant is in the constants register** with what it was fitted to.
- **What planning mode loads is smaller, by a stated figure**, and the closing
  run lost no §9 obligation to the cutting.
- **A tool response can be read without reprocessing it.**
- **Each implemented improvement cites the register row that justified it**, and
  none of them is a new rule.
- **The seven entries of § *The selected work* are implemented, or refused in
  this file with the reason.** P1 and P2 are regression-tested on the scenarios
  the passes named: a day whose addition moves a later stop across a mapped
  opening boundary, and a day every one of whose stops the rider stated. P3's
  arrival is approximate by decision, so what is asserted is its existence and
  one convention — a published time is buffer-free — not a precision.
- **docs/plan/slice-7d.md's closing run plans pass 2's request and is compared
  against `runs/20261105T200405Z-single-day`**, with this slice's half of the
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

Every slice after this one gets a register entry instead of a reading of the
code: docs/plan/slice-7.md's build half gets the list of decisions a mid-run
constraint would have to reach, docs/plan/slice-8.md gets the constants with
their provenance already assembled, docs/plan/slice-8a.md gets the stage
boundaries stated rather than inferred, docs/plan/slice-7c.md gets the registers
its schema and evidence entries are checked against, and docs/plan/slice-9.md
gets the one thing a benchmark cannot do without — a written statement of what each decision
was supposed to be made on.
