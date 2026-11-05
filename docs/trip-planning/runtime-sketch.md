# Runtime sketch

Status: **being retired.** The design is written and slices 1 and 2 have built
part of it, so the authority has moved: what is implemented is specified in
docs/specification.md under Key decisions, and this file is the record of what
was predicted. Where the two disagree, the specification is right and this file
is history.

Working material for PLAN.md milestone 3.1, "Sketch the coordinator, research
workers, and deterministic tools". It was the design that 3.2 onward implements
against, and the place where a blocked item became visible before any
`.claude/` configuration was written.

## What has overtaken it

| Section | State |
|---|---|
| §1 control flow | updated below as slices land; the step-by-step contract is docs/trip-planning/procedure.md |
| §2 components | **superseded in part.** What exists is one agent and one skill, not two roles and three skills — see *Divergences* |
| §3 worker contracts | **superseded.** The research contract is docs/trip-planning/research-worker.md with one definition per topic in `.claude/agents/`, plus D-17; the audit contract is still only here |
| §4 tool verdicts | updated below; `save-worker-result` (D-17) and `save-plan` (D-13) are built |
| §5 artifacts, §6 lifecycle | updated below; what a closed run holds is now observable in `runs/` |
| §7 open questions | still open, and still routed around |
| §8 changes elsewhere | all recorded except the audit sign-off, which PLAN.md 4.1 now tracks |

It goes away when the audit agent has a home in procedure.md and §3's audit
contract has moved into the specification. Nothing else here is load-bearing.

## Divergences from what was predicted

Recorded rather than quietly corrected, because the gap between the two is the
useful part of having sketched it.

- **Two research agents, and no audit agent.** `research-sights` and
  `research-services` exist, one per topic; the audit agent does not. §7 and
  §9's delegated passes are PLAN.md 4.1 work.
- **One skill, not three.** `plan-trip` wraps the procedure. The research
  contract went **into** the agent definition rather than into a separate
  research skill — the opposite of §2's reasoning, and so far the simpler
  arrangement: one file the worker reads, with the brief supplying what varies.
  The second worker is what revisited it: the shared part is now
  docs/trip-planning/research-worker.md, read by every research worker, and a
  definition holds only its own topic. Still not a skill.
- **No slash command.** The skill is invoked directly and runs `new-run` as its
  first step, which is what §2's command existed to guarantee.
- **One brief, not two — resolved.** Slice 2 ran a single brief with no
  candidates on purpose, and slice 6 split the topics: the sights and the
  resupply half of the services, both briefs issued in one step, with the
  budget distributed between them in a research plan (D-36). The overnight half
  waits for multi-day.
- **`save-plan` was not deferrable** (§4 called it deferred with a stated gap).
  The first run showed the gap was the plan being hand-written, so it was built
  immediately (D-13).

## What the sketch has to settle

- [x] **Review docs/trip-planning/procedure.md — HUMAN. Signed off
      2026-11-01.** No longer blocking; the remaining items can proceed.
      The procedure is the contract the coordinator and the workers are written
      against. The version signed off is the one with ten steps, a per-step
      contract block naming what each step takes, gives, and who owns which
      decision, place discovery at §3 before stage proposal, the whole-trip
      review at §7, the single bounded revision loop back to §4, and the
      *Reading user input* rules. A later restructuring of the steps or of
      their ownership needs a fresh sign-off; wording changes inside a step do
      not.
- [x] Map procedure §1–§10 to a single control flow — §1.
- [x] Name the components and their files — §2.
- [x] Define the worker context contract — §3.
- [x] Give a verdict on each milestone 4.1 tool — §4.
- [x] Describe the artifact and state flow — §5.
- [x] Place the run lifecycle and working notes in the flow — §6.
- [x] State what stays open on purpose, and how the skeleton routes around
      each — §7.

## 1. Control flow

One pass through the procedure, with the single revision loop §7 and §8 share.
Eleven subcommands exist: `schema`, `inspect-route`,
`find-places-along-route`, `evaluate-day`, `save-worker-result`, `save-plan`,
`validate-plan`, `export-days`, `new-run`, `append-note`, `close-run`.
Everything in the *Code, missing* column has a verdict in §4.

*Walked* replaces the original *Skeleton* column: it says which slice has run
the step for real, against `example/request.single-day.json`. "no" is a step no
run has reached yet, not a step that failed.

| Step | Code, exists | Code, missing | Delegated | Coordinator judgement | Walked |
|---|---|---|---|---|---|
| §1 request | `new-run`, `save-request` | — | — | preference vs hard limit; which gap to ask about and which to carry as a labelled assumption; whether the request is coherent | slice 1, by eye; `save-request` built after the first human-driven attempt (D-42) |
| §2 route | `inspect-route`, with the profile artifact | the route-total-against-limits contradiction check | — | whether the track is a usable backbone; whether it plausibly is the trip described | slice 1 |
| §3 discovery | `find-places-along-route` | `locate-on-route` | — | only the name matches code cannot make, and declaring one unresolved | slice 3 |
| §4 stages | — | `propose-stages` | — | the order and the recommendation; the distance-against-climbing trade and its recorded reason; which candidate becomes the proposed overnight area | no |
| §5 research | §3's `places.json` as input; `save-worker-result` | `locate-on-route` | research agent, once per brief | what is worth researching inside the budget; when the evidence is strong enough; how to state a conflict it cannot settle | slice 2, with no candidates |
| §6 schedule | `evaluate-day` once per day, with its derived stop budget; `save-plan` | — | — | which *researched* stops belong to which day and for how long; whether a derived break moves or goes; what buffer this trip warrants; how to word an assumption | slice 1 |
| §7 review | `validate-plan`'s `trip_is_continuous`; the day figures | — | audit agent, pass 1 | none — the judgement is the delegated work; the coordinator acts on the outcome | no |
| §8 validate | `validate-plan` | — | — | how to revise within the existing constraints; when a conflict is the user's call; when to stop and report a partial result | slice 1 |
| §9 report | `export-days`, `save-plan` | `render-report` | audit agent, pass 2 | what the report foregrounds and how the trip is described | slice 1, report by hand |
| §10 corrections | `validate-plan`, `save-plan` versioning | — | — | what the change means, which parts it touches, how far back to re-enter | no |

Two predictions this table got wrong, both fixed above. §6's stop times were
assumed to come from researched stops alone; a day with no research turned out
to need a derived budget or it reported riding as touring (A-12, D-14). And
§10's versioning arrived with `save-plan` in slice 1 rather than waiting for
4.x, so corrections are closer than this row suggests — a second `save-plan`
call in one run already produces `plan-v2.json` without overwriting `v1`.

Four things this mapping makes explicit.

**§3 and §5 are different passes, not one step called twice.** §3 is
deterministic: one Overpass query per category per chunk, positions along the
track, gaps measured once over the whole route, no model involved. §5 is the
expensive pass, delegated, bounded by a research budget, and it runs only after
the boundaries exist. That separation is D-10, and it is the reason §3 precedes
§4 at all. Nothing in §3 is a research worker, however often the word appears
in both steps.

**§4 and §6 both price days, with different inputs.** `propose-stages` prices
*candidate* spans from the track alone — distance, ascent, estimated riding
time — to compare whole boundary sets before any stop exists. `evaluate-day`
builds the *actual* day budget in §6, with the researched stops' durations and
the buffer, which only exist once §5 has run. Same arithmetic in `schedule`,
two different questions; neither call substitutes for the other.

**Only §5, §7 and §9 delegate**, and to two roles: §5 to the research agent,
§7 and §9 to the audit agent. Every other step is a tool call plus coordinator
judgement in the planning context.

**§7 and §8 are the one revision loop**, back to §4 and forward again through
§6. At most one restaging round from each, after which a plan that still does
not hold is reported as a partial result with the conflict stated. The loop is
why coordinator position has to live in files (§5): the second pass through §4
must know which set it already rejected and which days the first round
researched.

## 2. Components

Two agent roles, three skills, one command. Named here; created in 3.2–3.4.

### Agents — `.claude/agents/`

**Research agent.** Runs §5 in its own context, one invocation per brief. Two
briefs, so two bounded delegated runs per round:

1. attractions,
2. overnight areas and resupply.

That is specification.md §4.4's split carried as briefs rather than as two
agent definitions. One definition, because both briefs follow the same contract
(§3) and differ only in what they look for; two invocations, because a worker
holding both topics at once cannot be given a budget either of them can spend.

**Audit agent.** Invoked twice, in a context that has not just built the plan.
That is the point of separating it: procedure §7 warns that revision biases the
evidence toward the set researched first, so an auditor reading the saved plan
and the run directory — not the planning transcript — is what makes the warning
operable rather than a note in a document.

- **Pass 1, §7.** The whole-trip judgement on the assembled plan. Returns one
  of three outcomes: accept, take another candidate set from §4, or stop and
  state the conflict.
- **Pass 2, after §9.** The persisted plan version and the rendered report,
  audited against the request: does the report describe the plan it came from;
  are the required notice, the source register and the verification checklist
  present; does each figure carry the provenance class it was assigned where it
  arose; does the report say which round the plan comes from and which days rest
  on inherited research or on none. The purpose is to catch here what would
  otherwise come back as a correction in §10.

  Pass 2 is bounded deliberately. Its outcome is either "the report stands" or
  discrepancies recorded against the plan for the user to see. It never
  re-enters §4. §7 and §8 already permit at most one restaging round each, and
  a third loop after the plan is saved would break that bound.

  Pass 2 has no home in procedure.md yet. See §8.

### Skills — `.claude/skills/`

**Planning skill.** The coordinator's entry point; wraps the whole procedure.
It loads docs/trip-planning/procedure.md rather than restating it
(specification.md §4.5: avoid duplicate copies of workflow instructions), and
adds only what the procedure cannot know — which subcommand serves which step,
and the artifact paths in §5.

**Research skill.** The §5 contract: the brief format, the budget, the evidence
rules, and the `WorkerResult` the agent must return. Kept out of the agent
definition so the coordinator writing a brief and the agent answering it read
one copy.

**Audit skill.** Both audit contracts in one place: what each pass examines,
what the assessment must record, pass 1's three outcomes, pass 2's verdict, and
the bound that stops pass 2 re-entering §4.

### Command — `.claude/commands/`

One slash command wrapping the planning skill, so a run starts with a typed
command rather than a prose request. It takes the track and the request file,
and its first action is `new-run` — before §1, so that the request-reading
itself is recorded (§6).

### Permission surface

| Component | Needs | Must not have |
|---|---|---|
| Coordinator | `Bash(uv run gpx-to-trip …)`; read and write inside `runs/` | web access — research is delegated, and a coordinator that can search will |
| Research agent | web search and fetch; write only its own result file | any `gpx-to-trip` subcommand that writes the plan; read access to other workers' results, which would make two briefs one |
| Audit agent | read `runs/`; `Bash(uv run gpx-to-trip validate-plan …)` | any write path to the plan, the request, or the report it is judging |

The settings file that expresses this is 3.2/3.3 work. Two of the three rows
are restrictions rather than grants, and they are the load-bearing part: a
worker that can write a plan, or an auditor that can fix what it found, removes
the boundary the role exists to create.

## 3. Worker context contracts

### Research agent

**In** — bounded route context, never the track: the day's span as kilometres
along the route, the §3 candidates inside it with their `at_km` and `offset_m`,
the category gaps that touch the span, the user's interests and mandatory stops,
the hard and preferred limits that bear on a stop's duration, and the research
budget.

**Out** — a `WorkerResult`: `worker`, `task`, `candidates`, `sources`,
`uncertainties`, `failed_research`, `budget_note`. The last two are not
optional politeness: an exhausted or blocked worker reports through them, which
is what keeps "nothing suitable was found" distinct from "the budget ran out
before anyone looked".

**Persisted** by `save-worker-result` into `runs/<run>/workers/`, so a worker's
output enters the run only through the model boundary. A worker writing raw JSON
would make `extra="forbid"` decorative.

**Budget** — the number itself is open (specification.md §6). The skeleton uses
a stated provisional figure rather than the agent's discretion, because
`budget_note` can only report against a number that exists. §7 records what the
skeleton uses.

### Audit agent

**In, pass 1** — the assembled plan, the request it answers, the run directory,
and docs/trip-planning/lessons.md.

**In, pass 2** — the same, plus the persisted plan version and the rendered
report.

**Out, both passes** — the assessment procedure §7 requires: what was examined,
what it found, what it changed, and what it deliberately left. Pass 1 adds one
of the three outcomes; pass 2 adds its verdict and any discrepancies.

**Persisted** — unsettled, and a finding of this sketch rather than something to
improvise at runtime. `append-note --phase validation` writes prose, and D-06c
forbids prose holding state the coordinator then acts on. Nothing in `models.py`
fits: `Plan` carries `open_questions` and `verification_tasks` but no
assessment, and `WorkerResult` is shaped for candidates and sources. Either a
model gains an assessment record or the audit result becomes an artifact of its
own with a model behind it. 3.4 or 4.1 has to close this before the audit agent
can do more than advise.

## 4. Verdicts on the milestone 4.1 tools

| Tool | Verdict | Outcome |
|---|---|---|
| `read-request` | pull forward | **built, as `save-request`** (D-42). Slices 1–6a read the request by eye from a hand-written `example/request.single-day.json`, so no run ever exercised §1 from prose; the first human-driven attempt hit it at once. The verdict was right and the gap is closed |
| `save-worker-result` | pull forward | **built**, slice 2 (D-17) |
| `propose-stages` | pull forward, without detour costing | not built; no slice has needed §4 |
| `locate-on-route` | skeleton works without it | **held.** Slice 3's brief is restricted to candidates discovery positioned, so nothing needs placing |
| `save-plan` | deferred, with a stated gap | **wrong, built in slice 1** (D-13). See *Divergences* |
| `render-report` | deferred, with a stated gap | not built; the report is still agent prose, and the gap is now D-16 |

**`read-request` — pull forward. Built as `save-request` (D-42).** §1 cannot
start from prose, and the verdict was right about why: the `TripRequest` model
existed and `schema --model trip-request` published it, but nothing loaded
anything into it, so the coordinator read the request by eye and every later
check read a request nobody validated.

What the six runs hid is that they were all handed the same hand-written
`example/request.single-day.json`, so §1 never ran from prose at all. The first
human-driven attempt stopped on it in one move — the skill demanded a file the
procedure never asked for.

What was built is the boundary rather than the loader: `save-request` takes the
request the agent drafted from the rider's words together with where each value
came from, refuses one carrying a value nothing accounts for, and refuses a
track that does not resolve. What the sketch imagined and this does not do is
own the start-time resolution and the day dates; `TripRequest.start_time_for`
already resolves a day's start time, and the dates follow from a start date
A-11 may have assumed, which is a plan assumption rather than a request field.

**`save-worker-result` — pull forward.** It is the model boundary 3.3 exists to
demonstrate, and `runs/<run>/workers/` stays empty until it exists.

**`propose-stages` — pull forward, deliberately without detour costing.** It
enumerates boundary sets from the elevation profile, the hard and preferred
limits, §3's service gaps and the placed constraints, and prices each candidate
day along the track with the existing `schedule` arithmetic. Detour costing
stays open (§7) and is not allowed to block the step: a candidate overnight
area's `offset_m` is reported *beside* the day it belongs to, never folded into
that day's distance or budget. D-11 and development.md § places both forbid
presenting a straight line as a riding cost.

TODO, carried as a working assumption in specification.md: a boundary set
ignores the ride to and from the overnight area, so a day's real load is
understated by that detour. The figure is shown as uncosted rather than
omitted, and improving it is the open routing question, not a defect in the
tool.

**`locate-on-route` — skeleton works without it.** §3 already returns `at_km`
for everything it found, so the skeleton places candidates from discovery
output alone. A researched coordinate §3 did not find is recorded as unplaced
and attached to the day as an open question (§6 of the procedure). Nothing
estimates a position: a guessed kilometre becomes a stage boundary.

**`save-plan` — deferred, gap stated.** *Superseded: built in slice 1.* The
reasoning below was wrong in a specific way worth keeping. It treated "the
coordinator writes the plan and `validate-plan` checks it" as sufficient, but
`validate-plan` checks a plan against **itself** — so a figure mistyped between
the tool that measured it and the file that recorded it produced a consistent
and confidently wrong plan that passed every check. The first run made that
obvious and the tool was built immediately (D-13).

> The skeleton writes the plan as a run artifact and validates it with
> `validate-plan`. What is unverified without the tool: R-06's versioning. The
> skeleton therefore does not exercise corrections, which is why §10 is 4.x
> work.

**`render-report` — deferred, gap stated.** The skeleton's report is agent
prose. What is unverified without the tool: the required notice, the source
register and the verification checklist are emitted by code so they cannot be
omitted or paraphrased away (procedure §9, **Code owns**). Until it exists,
those three are the audit agent's pass-2 checklist — which is a weaker
guarantee than code, and is recorded as such rather than treated as equivalent.

**The §2 contradiction check — deferred, gap stated.** Procedure §2 puts the
route-total-against-recorded-limits check in code, so an infeasible request is
found before the research budget is spent. `schedule.check_limits` checks one
day, not a route against a permitted day count. Until `propose-stages` derives
the permitted counts, the skeleton finds the conflict at §4 instead of §2 —
later than the procedure intends, and before any research, which is the part
that matters.

## 5. Artifacts and state

What exists in `runs/<timestamp>-<slug>/` as the flow proceeds. Every row is a
file; nothing in this table lives in the conversation.

| After | Artifact |
|---|---|
| command start | `manifest.json`, `input/` with the track and request copied in, empty `exports/` and `workers/`, `events.jsonl` |
| §1 | the validated request, with resolved start times and day dates |
| §2 | `route/profile-<slug>.json`, the full-resolution elevation profile |
| §3 | `places/query-<category>-<chunk>.overpassql`, `places/raw-<category>-<chunk>.json`, `places/places.json`, `places/sources.json` |
| §4 | the candidate boundary sets, ordered, with each set's day loads and the recommendation's reason |
| §5 | `workers/<worker>-<n>.json`, one per brief per round |
| §6 | `plans/plan-v<N>.json`, written by `save-plan` |
| §7 | the audit assessment and its outcome (see §3 — where it lives is unsettled) |
| §8 | the validation report, with the round it came from |
| §9 | `report.md`, `exports/day-*.gpx` |

**The run keeps its own copy of what it fetched.** §3's raw Overpass responses
are run artifacts, and they stay so once the cross-run cache exists (PLAN.md,
Engineering improvements). The two are not alternatives: the cache exists to
avoid re-asking, and the run's copy exists so the run remains reproducible
after the cache is pruned or expires. A run that could only be read with a live
cache beside it would not be a record of anything.

Three facts about the run directory the coordinator has to compensate for,
because the tools do not:

- `exports/` is created by `new-run` but nothing writes there on its own.
  `export-days --out-dir` has to be pointed at it explicitly, or the day files
  land outside the run.
- `plans/` and `workers/` are created by `save-plan` and `save-worker-result`
  on first use, not by `new-run`. A run with neither directory reached neither
  step.
- `manifest.json`'s `artifacts` list is refreshed only by `new-run` and
  `close-run`, so mid-run it lags. To know what exists, read the directory, not
  the manifest.

**Coordinator state stays in files.** Which candidate set is live, which round
staged each day, which round researched it and how far that research went — all
read back from the artifacts above, never carried in the conversation. Two
reasons, and both are procedural rather than architectural: the revision loop
replays §4 with the first round's evidence already on disk, and procedure §7
requires each day to record which round staged and researched it, precisely so
a revised plan is not judged with dense evidence around the boundaries of the
set it replaced. State in a transcript cannot satisfy that, and D-06c forbids
notes satisfying it instead.

## 6. Run lifecycle and working notes

`new-run` runs first, before §1, from the slash command — so reading the
request is itself recorded. Every subsequent subcommand takes `--run`.

`append-note --phase <phase>` at the points its vocabulary already names:
`request`, `route`, `stages`, `research`, `schedule`, `validation`, `report`,
`correction`, `lesson`. What belongs in a note is why — why a candidate set was
rejected, why a boundary undershoots the preferred distance, what stayed
unresolved. What does not belong there is anything the plan depends on: that
goes in the plan, the request, or a worker result, where the checks can see it
(D-06c).

A `lesson` note applies to that run alone until a person promotes it into
docs/trip-planning/lessons.md. The tool says so on every lesson note, and 3.4
reviews the run's notes rather than the transcript.

`close-run --status complete|abandoned` at **every** exit from procedure
*Completion*, not only the successful one. The three exits are a proposed plan
with verification tasks, a partial result with stated gaps, and a specific
question needed to continue — and the last two are the ones most likely to
leave a run open, since neither feels like an ending.

## 7. What stays open, and how the skeleton proceeds anyway

| Open question | How the skeleton routes around it |
|---|---|
| Detour costing (specification.md §6) | `propose-stages` prices days along the track only; an overnight candidate's `offset_m` is reported beside the day, uncosted, never inside it (§4) |
| Research budget (§6) | the brief states a provisional number, so `budget_note` has something to report against; the figure is the coordinator's to state, not the agent's discretion. Slice 2 used ten minutes and the worker reported two spent, which is the mechanism working; what the number should be is still open, and slice 3 adds a search count because minutes alone do not bound a public API |
| How later user input reaches the request record (§6) | `save-request` writes `input/request-record-<n>.json` and is re-run per correction rather than patching a request in place (D-42), so the version the rider corrected survives beside the one that replaced it. What it still cannot represent — a constraint's position, that a value arrived mid-run — is an open question on the plan rather than something honoured only in conversation, and that half is docs/plan/slice-7.md |
| What a partly measured route should do to stage selection (§6, partly settled) | the profile already reports unknown coverage per bin, so a boundary cannot be chosen across unknown terrain while appearing to respect an ascent limit; the skeleton warns and plans, and does not refuse |
| Where the audit assessment is persisted (§3) | the skeleton treats pass 1 as advisory and records its outcome as a note plus an open question on the plan, which is weaker than a checked record and is stated as such |

Two items that used to be here are gone: the elevation profile exists, and how
overnight candidates are generated is settled as a discovery pass (D-10) against
OpenStreetMap (D-11).

No component on the skeleton path waits on any of the five above.

## 8. What this sketch changes elsewhere

Recorded in specification.md — Key decisions for an accepted decision, Working
assumptions for a provisional one:

- the research and audit context contracts, and `save-worker-result` as the
  only way a worker's output enters a run (§3);
- `propose-stages` costing days along the track only, with an overnight
  candidate's offset reported uncosted beside the day (§4), which amends §6's
  detour-costing entry: it is no longer a blocker, it is a known understatement
  of a day's load;
- the magnitude of that understatement being acceptable for V1 — provisional,
  revisit when a real route puts an overnight candidate kilometres off the
  track;
- the role split: two agent roles and three skills, with §5's two topics
  carried as briefs to one research agent. This amends §4.4's "Initial workers:
  1. Attractions research. 2. Overnight-area and resupply research." and
  touches A-02, which is phrased about research workers only.

Recorded in PLAN.md: 4.1's `propose-stages` is no longer blocked; 3.3/3.4's
"second research worker" wording and the V1 acceptance line "delegates to at
least two focused research workers" should say what the second delegation is,
since two research briefs plus an audit pass is three delegated runs, not two
workers.

**Needs a fresh human sign-off, stated here rather than applied.** The
post-§9 audit pass (§2) has no home in procedure.md: §9 ends at save-and-report
and §10 begins at the user's correction. Adding a review pass after §9 changes
the procedure's structure and the ownership of §9, which the signed-off item in
*What the sketch has to settle* says needs a new sign-off. procedure.md is
unchanged until then.

This is the one open item that still blocks something, and it no longer blocks
any current slice: the audit pass is PLAN.md 4.1 work, tracked there, and
D-16 records why it is a delegated pass rather than a check. Nothing in slices
1–3 waits on it.

## Done when

As written, and all four met:

- [x] Every item in PLAN.md 3.2, 3.3 and 3.4 maps to a named component here.
- [x] No component on the skeleton path depends on an undecided open question.
- [x] Each milestone 4.1 tool has a verdict — and now an outcome beside it.
- [x] Anything the sketch settled is recorded in specification.md: Key
      decisions for an accepted decision, Working assumptions for a provisional
      one.

## Retiring this file

Two things have to move before it can be deleted, and both are the audit
agent's:

- §2's audit agent and §3's audit context contract go into the specification,
  once the audit pass has a home in procedure.md (§8's sign-off).
- §2's permission surface goes wherever the settings file lives, since two of
  its three rows are restrictions and restrictions belong with the
  configuration that enforces them.

Everything else here is either implemented and specified, or recorded above as
a divergence worth keeping. Do not add to this file: a new design decision
belongs in docs/specification.md, and what a slice is to do belongs in PLAN.md
§ Next action.
