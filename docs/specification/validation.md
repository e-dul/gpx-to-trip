# Specification: Validation and the report

What a check reads, a verdict, and what a report says and how precisely. The
requirements and assumptions every topic reads, and the index
of decisions, are in [index.md](index.md).

### D-16 — The report's §9 obligations are carried by a template, and audited

**Rule.** The experimental notice, the source register, the preparation and
verification checklist, and the per-statement provenance classes are emitted
from a report template, never reproduced by the agent: `save-report` writes
them and every figure the plan holds, and converts that report into the
rider page, the same report as HTML. The agent's prose — an intro, the
decisions and trade-offs, the trip's judgement, what was left out — is a
document of its own for one plan version, each section optional and capped,
refused rather than cut; code renders it as plain text, and a section not
written is left out. Whether the plan and report make sense *to a rider* is
judgement: a delegated audit pass's, and until there is one it rests on the
agent following procedure §9.

**Why.** These four obligations are not decidable from the plan's own data —
whether a notice reads prominently, or a trip reads as sensible, is judgement.
A check can confirm a template was filled; only a reader can confirm it
communicates. Splitting them this way keeps the mechanical half enforceable and
names the other half as judgement rather than leaving it to whoever writes the
report.

Code writes the figures because a figure the agent copies from the plan is one
no check catches (D-13). With the agent writing them, the report took 5–7
turns and 0.73–1.05M tokens of context in three smoke runs, 2–3 of the turns
projections of the plan and the sources; with code writing them, 2 turns and
0.30M in two runs (0.34.0, 0.35.0), and no projection.

The prose is asked for before the report, as a document, so the agent's text
stays a record of the run and the flow has one step (owner, 2026-12-19). A
cap is refused and never cut: code does not drop text the agent believes it
wrote. The caps are the reports' since 0.34.0 (2026-12-19: the why 160–415
words, the judgement 189–207, left out 117–325), at 6.5 characters a word.
Full register rows only for what the places rest on: one run read about 101
distinct sources and cited 15, 75 of the rest prefetch summaries. A checklist
item names its day and stop because, appended at each correction, a run's
list ran day 1, 2, 3, 1, 2, 2, 1, 2 with three arrivals stale (2026-12-21).
The shown name is accepted because a planner names a stop as it showed it to
the rider: a run's «Sightseeing in Olkusz», the plan's «Olkusz», was refused
and the item left without its stop (2026-12-23).

The rider page is the MD converted because code writes the whole report and
nothing edits it: what it quotes is escaped, so the conversion says what
the MD says and no second renderer words it again (owner, 2026-12-23). The
earlier rule against converting the MD came with markers the agent filled
by editing the report in place, whose edited text could not be matched
back to its blocks; it went when code came to write the whole report.

**Rejected.** For the rider page (owner, 2026-12-23): a document tree with
a writer per format, which meant rewriting the MD renderer's 1,160 lines
into blocks; a worded view model with a layout per format; templates per
format over a phrase catalogue. Each writes the report's words a second
time or moves them out of the renderer first; what they add over a converted
page (the agent's text marked apart, a badge per cell, a card per place, one
file with its drawings inlined) the converter cannot do without
post-processing its HTML. Markers in the written report for the agent to replace by
editing the file in place: the agent's text was kept nowhere but in the
report, and a report could reach the rider with a marker left. A skill line
to rewrite the checklist in order at each save, the guard that run failed; a
check for retyped times, which over 36 runs' plans flagged 103 times in 21,
nearly all quoted opening hours, and missed a stale one matching another day.

**Rests on.** D-13.

**Detail.** The audit pass is V2's (docs/plan/future/v2.md § *The audit
agent*). The provenance classes are a legend plus exceptions (owner,
2026-11-22): the legend gives the class of each kind of figure that has
one, and a value is marked only where its class varies, a stop's minutes.
The template holds the notice and the section headings in the
rider's order: the intro and a partial result's gap, the notice, the trip
as a whole with its judgement, each day, the decisions, then the checklist,
the assumptions, what was left out, the backups, the register, and last
*About this report*, the one section naming the run, the tool version, the
plan version with its verdict, the days a revision changed, the documents
it was built from and the agent's prose document (2026-12-21). The report,
the agent's prose and its stored copies live in the run's `report/`, and a
report's maps and profiles in `report/report-v<N>/` under its version: they
are its parts, with no versions of their own (2026-12-21). An
area-level plan says at the top that it is a proposition to refine, and
each area stop is written whole: its stretch, its count, its options and
the choice put to the rider. The prose is plain text: markup is taken out
as `save-report` reads it, every word kept, before the caps are checked;
paragraphs, line breaks and lists stay, and it is escaped like every text
the report quotes. A section not written is named in the metadata
(2026-12-21). The figures are
each day's distance, ascent, times, limits, sun times and `boundary_reason`,
the stop table with each stop's research verdict and source tiers, the plan's
assumptions, open questions, verification tasks and uncertainties (a task with
the day and stop it is about, ordered by them, the stop's arrival written
beside it; 2026-12-21; the stop named as the plan holds it or as the day view
shows it, `save-plan` refusing any other with the day's shown names), and the
register with fixed attribution for OpenStreetMap and Wikipedia (owner,
2026-11-28): a row per distinct source a place the report shows rests on,
with each time the run read it, and every other record the run holds counted
by where it was read and by tier, so what was read and not cited stays
visible without being listed (2026-12-21). Beside the report,
`save-report` draws the maps and height profiles as SVGs the report embeds:
one of the whole trip and, on a plan of several days, one per day under the
day's heading; the track from the input GPX, each stop numbered as its day's
timeline, each day's end, the towns from discovery, OpenStreetMap
attribution. A profile is drawn for a day whose track has heights for at
least half its km, a stretch without drawn dashed at the level held, and a
day without one says why (D-09; 2026-12-23). The rider page,
`report-v<N>.html` beside the MD, holds every word, path and section the MD
holds: CommonMark with tables, raw HTML not passed through, the maps linked
from `report-v<N>/` as the MD links them, and a stylesheet that adjusts
widths, so it reads on a phone, and rules a table's cells, as the MD's
pipes do; no script and nothing fetched. The
notice, the checklist, print and the closing metadata's paths are as the
converter renders them (owner, 2026-12-23). The planner reads neither the
MD report nor the page back (procedure §9).
The timeline is also how a day's stops are shown in the chat, in one
layout at every stage, code's and quoted as is: the stops a draft proposes,
priced and not scheduled (no arrival); the selected or adjusted variant's,
before research (no research column); the saved plan's (owner, 2026-12-19;
2026-12-21).

### D-28 — A check reads recorded data; whether a plan covered enough is judgement

**Rule.** A check in `validate` compares recorded fields against each other
or against a named run artifact, and never asks whether the work behind them
was adequate. Three conditions, all required: both sides recorded, decidable
offline without a model, and one fixed severity. A check needing a list of
exceptions to stay correct is a quality judgement wearing a check's clothes.
What a plan left out is made legible by the tools, in fields, and the model
reasons over it and is accountable for the reasoning. One check class does
generalise: **nothing recorded in a run artifact is silently absent from the
plan.** A check of that class given nothing to read is unverifiable, never a
pass. A plan carries no waiver flag; scope belongs on the request.

**Why.** It answers what a check can say about what a plan left out: almost
nothing, by docs/vision.md's own division — validity is deterministic and
never negotiable, quality is judgement carried out as a step someone
performs and records. A plan omitting a category is legitimate on a short day
where no rest stop was placed at all, legitimate where the rider wanted only
resupply, and a defect where neither is true — and no deterministic check can
tell the three apart from the plan's own figures. So the obligation moves to
the tools, not away from the problem (R-05, and procedure §8's statement that
the checks do not confirm a plan agrees with the world). `StopSearch` is the
pattern: the categories a stop's kind admits and this run searched, the ones
it did not, the radius each was discovered within, and the nearest candidate
of each in or out of reach. A reader — human or model — can see what was not
looked for, and nothing in the record claims that silence is acceptable.

The class that generalises needs no exceptions because both its sides are
data. A worker result carrying unsuccessful searches against a plan carrying
none is a dropped fact, and dropping it is how R-05's "research that failed
or conflicted stays visible" fails in practice. An unverifiable check is in
the shape of `max_day_duration_unverifiable`: silently passing would assert
an agreement nobody looked for, which is D-04's rule applied to a check. A
plan that marks its own omission as mitigated is a self-report no check can
contradict; the request is where the rider put the scope, which is what
D-42's post-request input, another request version, also requires.

**Rejected.** And recorded so they are not re-proposed: a check that the
plan states which categories were discovered, a check that a researched
candidate declares its misses, a check that a requested constraint was
addressed, and a check that an uncertainty names what would resolve it. Each
reads intent, and each needed exceptions for a short day, a narrowed request,
or research deliberately switched off. A waiver flag on the plan.

**Rests on.** R-05, D-04, D-42.

**Detail.** The checks of the class that generalises:

- **`worker_findings_reach_the_plan`**, severity `warn`, since a plan may
  legitimately carry fewer claims than were researched; what it may not do
  is carry fewer *failures*. Two forms, both exact: a worker source with
  status `conflicting` whose id is not in the plan's register, and
  unsuccessful searches recorded against a plan carrying no uncertainty,
  open question or verification task anywhere. The check is given the
  worker results by its caller rather than reading them, so the package
  keeps off the filesystem; with none passed it is **unverifiable**.
- **`searched_categories_answered`** (owner, 2026-11-22): a category
  recorded `failed` in the discovery pass behind the plan warns, naming it,
  and the check is unverifiable where no pass is read. A warning and never a
  failure, since the run may have no way to mend it. It reads a recorded
  failure and no coverage, so it is not the rejected check on which
  categories were discovered: a run whose `rest` query failed five ways
  closed `complete` with nothing naming it.
- **`research_answered`** (D-71): a topic of each day's newest research plan
  with no saved result fails, naming it, and the check is unverifiable
  without `--run`. A fail, unlike the two warnings, because the run can
  always mend it: a worker that searched and found nothing answers with an
  empty result. A day with stops that no research plan names warns, naming
  it (D-109): its stops come from discovery alone, and no other check says
  so.

### D-34 — A derived figure is rounded to the precision the rule has, and says what it is

**Rule.** A derived stop's `minutes` is rounded to the minute and its
position to the metre, and its note states what the duration is: a share of
a budget divided between the breaks that share it, or a share of the day's
food divided between its meals, beside the budget (A-12). The day's stop
time is what its stops take: `total_minutes` is the sum of the rounded
stops, while `derived_total_minutes` and `rounding_min` keep the rule's own
derivation checkable. A break or a meal that rounds to nothing is reported,
not dropped. Only derived figures are rounded: a distance, an ascent and a
riding time carry the precision of the arithmetic that produced them.

**Why.** `duration_min: 13.785585942258145` was `27.571 / 2`, a budget's
remainder split between two rest stops. Fourteen digits assert a care about
the length that nothing in the rule has, and a rider reads it as a
recommendation for this break at this place. The figure is a remainder, and
the plan has to say so. Rounding each stop and leaving the day's budget at
the unrounded figure would put a day at odds with the breaks inside it, and
every check recomputes the budget from the stops (`hard_limits_respected`).
A break the budget did owe disappearing without a word is the shape of fault
this project exists to avoid. A measurement is not rounded for presentation:
the rounding here is of figures the rule *chose*, where the digits claim a
decision that was never made.

**Rests on.** A-12, D-14.

**Detail.** On the single-day route `total_minutes` is 58, while
`derived_total_minutes` is 57.571 and `rounding_min` +0.429. A budget or a
day's food too small to divide that many ways is a finding —
`rest_stops_rounded_away`, `meal_stops_rounded_away`, severity `warning`. A
day's schedule still reports its measurements in full.

### D-35 — A report says what the run did, not what the code does

**Rule.** A report states what the run found, never the shape of the code
that found it. A gap in one category carries every other searched category
with candidates inside the stretch (`longest_gap_covered_by`: its count, and
the one of them nearest the *track*) and the categories whose own query
failed (`longest_gap_unknown_categories`), and the warning says it in prose,
or says that nothing covers the stretch. Water's cover is its answer: a row
of its own in the pass, its gap over the union of its sources. The pass's
document carries the per-category summary the response does, gaps included.
A source register row is prose a rider can act on, built from the category's
description, which stays an enumeration of what the tags select.

**Why.** Two reports were written by the code's own shape rather than by
what the run found, and both misled a reader of a recorded run. The day
warned about 43.7 km with no water from km 19.7 to 63.4 while the rider
passed 26 shops within 300 m of the track at km 38.2, several with recorded
opening hours, because the finding never cross-referenced the other
categories. Route 2 reported a 95.7 km water gap from its one water place, a
tap mapped as out of order, while 52 supplies and 32 food places stood
inside it. A gap has no reference position, and what a rider can act on is
how far off the route the closest candidate is. The event log records an
issue's code without its detail, so a pass whose document held no gap let a
reader of a closed run see that a gap had fired and not what covered the
stretch. Recomputing it from the places is doing the work again rather than
reading what the run established, which is the argument that already keeps
an unmatched stop's whole search (D-25) and the density rule's rejected
windows (D-27). A caveat inside a description would read as part of what was
searched for; the caveats belong to the source's `limitations`, where a
reader looks for them and where the Open Database License attribution and
"presence is not verification" already sit.

**Rejected.** A cap on the covering categories by count, which is exactly
what would drop the one that matters — food or supplies for a gap in water.
The candidate nearest a point inside the gap. A register row from a format
string ("OpenStreetMap food data near the route").

**Rests on.** D-04, D-84.

**Detail.**

- **The covering categories, as reported** on the first route: rest 235
  (nearest km 32.6, on the track), attraction 115, supplies 66 (nearest km
  58.9 at 10 m off), food 30.
- **Water's row**: the sources it was answered from (supplies, food, and
  water points once fetched, D-84), the longest gap over their union, the
  sources unknown because they failed or were not searched, and the water
  points' status. Water points keep their count and have no gap of their
  own. Which stretch the row leaves thin enough to research
  `water_available` on is the agent's judgement (procedure §5); a route with
  no shops is what a later trigger fetches water points for.
- **A register row**, for example: *"Restaurants, cafes, bars, pubs and
  takeaways, within 1.2 km of the route (OpenStreetMap)"*, and the `claim`
  from the same description, so the OpenStreetMap rows read like the
  research rows beside them.

### D-56 — A plan names what it answers, and validation reads it back

**Rule.** A plan version's row names the request record it answers and the
`stop-candidates` version its stops answer, ahead of the day documents, the
run's newest unless the caller names another. `save-plan` refuses three
things: a run with no request record, a draft whose `request` differs from
the record, and candidates resolved against a different request version
than the plan answers. What the run holds is filled, not retyped. A stop
names the candidate it answers (`PlannedStop.candidate_id`), and a line no
stop answers is in `Plan.unresolved_stops` with a reason; the join is the
id, never a name. `request_reaches_the_plan` and `plan_inputs_are_current`
read the plan's own row, not the run's newest documents.

**Why.** Nothing checked that a plan answered its request — three of an
early run's named places reached the plan because the coordinator
recognised them — and a request the rider corrected left every plan built on
the earlier version looking current. The derivation chain (D-43 to D-45)
already holds both facts; this reads them. A copy that differs is a retyped
figure. Three recorded runs had merged the request and the sources into the
draft by script. A backup or nearest candidate had carried its place as
`source_id: "osm-node-…"`, which no source record holds, and two recorded
plans carried 28 and 27 ids the check never read (owner, 2026-11-30). Read
through the whole chain, the currency check warned on every plan of a run
with more than one round, each holding the newest of every input (12 to 17
earlier versions listed, through a research plan built on an earlier
request), and the planner checked it by hand and explained it to the rider
three times (2026-12-09).

**Rejected.** Matching plan stops to request lines by name; the derivation
walked transitively, which reports what the plan's inputs already answer;
reading the newest candidates at validation, which checks a plan against a
document it never claimed to answer; and a supersession that fails, since
only §10 can say whether a revision changes the plan.

**Rests on.** D-43, D-44, D-45.

**Detail.**

- **What is filled**: a draft with no `request` takes the record's, and
  every source id a day cites, or a worker marked `conflicting` (D-28), that
  the draft's `sources` lack is copied from the run's discovery registers
  and saved worker results (`sources_filled`). An id the run does not hold
  stays missing, so `source_ids_resolve` still fails on it.
- **A day cites wherever an id sits**: its stops and their spans, a stop's
  alternatives, the nearest candidates a position's search reports, the
  backups between its stops and its overnight area. Each is copied in and
  each is checked, so a plan's citations resolve in its own register. A
  backup or nearest candidate joins its place by `osm_type` and `osm_id`,
  and cites its category's discovery records.
- **`request_reaches_the_plan`** fails when a mandatory stop was never
  resolved, when a resolved line is neither a stop nor unresolved, or when
  the plan names an id the candidates do not hold; a candidate in both
  warns. A plan that names no candidates version answered none. Whether a
  stop sits where its candidate resolved is §6's, not this check's.
- **`plan_inputs_are_current`** reads the plan's own `derived_from` and
  warns on each input a later revision supersedes, naming the newest: a plan
  answering `request-record-v1` when the run holds `-v2` answers a request
  the rider has since changed. It reads the rows' `supersedes`, so it needs
  no clock and is not a freshness policy (D-45). An input's own inputs are
  not read: they were current when it was built, and a revision since
  reaches the plan only through one of its own inputs being revised;
  candidates resolved against another request than the plan's are
  `save-plan`'s refusal (`plan_inputs_disagree`). Re-running the steps from
  the earliest superseded document is the agent's call (§10).
- **Both checks** report themselves unverifiable when there is no run or the
  plan is not one of its documents.

### D-66 — A validation verdict is a run document, bound to the plan version it checked

**Rule.** `validate-plan` with `--run`, on a plan version the run saved,
writes its verdict as `validation/validation-<NNN>.json`: the plan's path,
the overall status and every check. Its row's `derived_from` names that plan
version, which is the binding. A verdict that cannot be bound — `--run` names
a plan the run did not save — is `validation_not_recorded` (warning), and the
verdict stays in the response. A closed run refuses the call (D-47). Without
`--run` the call is exploratory and records nothing, as any calculation
tool's does. `save-report` reads the newest verdict bound to the plan version
it names: none, or one whose status is neither `pass` nor `warn`, is
`report_plan_unvalidated` (warning); a verdict that covers the plan joins the
report's `derived_from`.

**Why.** A verdict lived only in the response, and `save-report` took the
run's newest plan without asking whether it was validated, so a report could
name a plan whose checks never ran, or ran on an earlier version (external
review of 2026-11-08).

**Rejected.** Refusing the report (an unvalidated report still serves the
rider, and the warning says what is missing); naming the verdict
`validation-v<N>.json` after the plan (a document's number is its call, and
the plan version is in the row, as for every other derived document);
reading the verdict off `events.jsonl` (the event records the call, not which
version it checked).

**Rests on.** D-43, D-47.

### D-108 — §7 is code's figures across the days and the planner's judgement, shown with the plan

**Rule.** The review of the trip as a whole (procedure §7) is code's figures
per day and the planner's judgement on them, recorded and shown with the
plan. `validate-plan` returns the figures beside the checks, as `days` and
`lines_on_no_day`, and records them with the verdict; the hard-limit check
reads the same load, so the two never differ. `save-report` lays them out as
*The trip as a whole*, with a marker for the judgement. The judgement changes
nothing and says so, or proposes a change the rider decides (D-103).

**Why.** The step was not run at all — the harness left it to a delegated
audit never built, and the closing message, where the rider accepts or
corrects, stood in for it. A trip of several days nobody judged as a trip
falls short of a complete multi-day plan.

**Rejected.** Leaving §7 out with the report naming what it left unchecked;
a delegated audit pass (a later version's, with a wider review of the trip).

**Rests on.** D-66, D-103.

**Detail.**

- **Code's figures, per day**: the load against the day's start (distance,
  climbing, riding time), the rider's interests and stops it holds, where it
  ends.
- **The planner's judgement on them**: the effort across the days, interests
  spread or crowded, the last day an arrival or what remained, the request
  answered. On one day it is short: whether the plan gives what was asked,
  and whether the ride ends in an arrival.
- **Shown with the plan.** §7 and §8 both read the saved plan and may run
  together; the rider hears the plan, the checks' outcome and the judgement
  in one message.
