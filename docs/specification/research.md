# Specification: Research

The funnel from ranked candidates to a worker's verified claims, and what a
source record says. The requirements and assumptions every
topic reads, and the index of decisions, are in [index.md](index.md).

### D-12 — A source record says what kind of source it is, and never how good

**Rule.** `Source` carries a `tier` — `official`, `crowd_sourced`,
`editorial`, `derived`, or `unknown` — and a `derived` record carries
`original_id`, the source it restates. `status` and `tier` are separate axes:
`status` is what this plan did with the source (used, conflicting, superseded,
inconclusive); `tier` is what the source is. There is no credibility score,
weight, or confidence number anywhere in the register; a report prints the
tier next to the claim and leaves the weighing to the reader.

**Why.** A tier is a fact about a source; a score would be the model asserting
a confidence the project cannot justify, which is the failure the evidence
rules exist to prevent. Before this, a plan could hold a municipality's own
notice and two restatements of one blog post and render all three identically
as "source reported". That makes an echo indistinguishable from
corroboration, which is the one thing the source register exists to keep
apart.

**Rests on.** R-05, D-04.

**Detail.**

- A superseded record is still an official one.
- A tool that knows its own tier sets it: every record written by
  `find-places-along-route` is `crowd_sourced` (D-11). A tier nobody
  established stays `unknown` rather than being inferred from a URL (D-04).
- `validate` warns when a `derived` record names no original, itself or one
  that does not resolve, or a non-derived record carries one: "summaries of
  one original are not independent confirmation" is checked, not only stated.
- One record per retrieval, not per claim; the per-claim link is `source_ids`
  on the stop or overnight area (R-05).

### D-17 — A worker's output enters a run only through `save-worker-result`

**Rule.** `save-worker-result` validates a result against the `WorkerResult`
model and writes `workers/worker-result-<worker>-<NNN>.json`. It is the one
command that takes a result by path: `merge-research` and `validate-plan` read
the results the run saved, and take none. A result citing a source id that
resolves neither in the result nor in the run's own discovery register is
refused and nothing is written (D-41). A candidate with no source is stored
with a warning. An empty result is `info`; the warning is reserved for an
empty result recording neither `failed_research` nor `uncertainties`.

**Why.** §4.5 keeps worker output behind the model boundary, and a result read
from wherever a caller names would bypass it. Results beside the run, in
`<run>-results/` until 0.29.0, outlived `close-run`, and neither the manifest
nor a copy of the run carried them. The severities follow R-05: a
dangling citation is evidence resolving to nothing, so it must not be stored,
while finding nothing is a legitimate outcome and only becomes a defect when
the result cannot be told from research that never ran.

**Rejected.** Refusing the inbox path at `merge-research --result` and
`validate-plan --worker-result` and keeping the flags (a copy of the result
from anywhere else would pass).

**Rests on.** R-05.

**Detail.** The worker writes its raw result into the run, at its brief's
`output_path`, `workers/inbox/<worker>-plan-<v>.json` (D-91). The raw file is
kept and listed in a closed run's manifest `artifacts`, with no document row,
so no reader takes it for a result.

### D-19 — Research searches OSM-derived names only, for now

**Rule.** A research brief may carry only candidate names that came from place
discovery, which is OpenStreetMap data and already public. Text the rider
wrote — a mandatory stop, an interest, a name in the notes — is not searched
in this version, even when it is plainly the thing worth researching. A worker
that cannot research a candidate for this reason records it in
`failed_research` naming the constraint, so the gap does not read as a search
that found nothing.

**Why.** Searching a rider's own words sends a place out of their actual trip
to a third party. On a private track that is a personal-data transfer, and
AGENTS.md does not permit enabling one without authorisation. Starting with
public data keeps the capability useful while the question is still open.

**Rests on.** D-11.

**Detail.** The constraint is the current decision, not the intended end
state. A later iteration lifts it, and what that needs is recorded in
docs/plan/future/v2.md § *Better scheduling and fallback options* — the
rider's agreement, disclosure in the report of what was sent where, and
escaping for any user string that reaches a query language.

### D-29 — A claim is verified by a source that covers the ride date; research is bounded by a cap, not a quota

**Rule.** **A claim is verified when a source of tier `official` carries it,
with `retrieved_at` set and `applies_to` covering the date it is planned for.
A source whose `status` is not `used` verifies nothing: a page recorded as
`inconclusive`, `conflicting` or `superseded` did not establish the claim.
Everything else is a lead, and a lead reaches a plan marked as one or not at
all.** The bar is per claim type, not per place. Research is bounded by a hard
cap on retrievals (A-17), not by a quota: **reaching it ends research rather
than extending it.** Hitting it is recorded as a declared limit on the plan,
like any other unknown: the remaining leads stay leads, named.

**Why.** "This exists" and "this opens at 09:00" are different claims with
different volatility, and a single verified flag per place cannot carry
"exists: confirmed, hours: unknown" — which is the normal state of nearly
every candidate. The granularity is therefore the claim. L-08's measurements
fall out of it: OpenStreetMap `opening_hours` is `crowd_sourced`, a lead, as
both misleading values were; a `website` tag leading to the operator's page
verifies; a blog restating the operator is `derived` (D-12). The `applies_to`
clause is the load-bearing part: an official page stating summer hours does
not verify a November ride, the case of a church's page.

A retrieval count is not the standard. L-08 measured one run settling more
than another while finishing with two of its twelve retrievals unspent, so a
quota measures spending and not adequacy. Depth is spent where a lead has to
become a claim, which is a shortlist, and the rest of the plan carries leads
with the operator's contact as a verification task for the rider — procedure
§5's existing requirement, and the anti-goal that this project is no
replacement for the rider's own verification.

Adequacy per claim gives no stop condition, so cost is capped separately:
"Every claim is verified or marked" can spend without bound, as each answer
raises a question. The cap is no target and says nothing about quality. A
silent stop at a cap would assert a completeness the run did not reach, D-04
applied to effort.

**Rejected.** A single verified flag per place (it cannot carry "exists:
confirmed, hours: unknown"); a retrieval quota as the standard (it measures
spending, not adequacy).

**Rests on.** R-05, A-17, D-04, D-12.

**Detail.**

- **What of this is now checked.** `validate-plan`'s
  `claims_verified_or_leads` reads each researched stop's cited sources
  against the day it is planned for, by the four clauses above. The status
  clause came from a recorded run: an official page recorded `inconclusive`,
  «does not cover 2026-11-14», passed as verified, the date read as the
  period. A stop with no such source rests on a lead and is reported so. A
  period stated for every year («November to March») is written as ISO
  month-days, `--11-01/--03-31`, and tested as repeating, wrapping the year's
  end: a run reported the fortress's «Nov–Mar» hours untestable (2026-12-07).
  Where an `applies_to` carries no date the coverage is **untestable** and
  reported as that rather than as either answer — free text with no date in it
  says nothing, and calling it coverage would be D-04's fault applied to a
  period. An overnight area is out of scope: it is not a dated claim, and the
  plan is careful never to assert that accommodation there exists. The check
  reports; what to do about a lead stays above the code (D-28).
- **A lead is marked by code, and passes.** The report's day plan marks each
  researched stop, in its timeline and in the line under it with the stop's
  hours and access, from the check's own verdict, so the check
  passes on leads and warns only on an untestable period. A position stop
  (`resolution: position`) makes no claim about a place and is left out of
  both source checks. Reason: every run warned here (3 of 4 stops in one)
  while nothing marked a lead.

### D-36 — A research plan is an artifact, and the cap is pre-allocated across topics

**Rule.** `save-research-plan` writes `workers/research-plan-<NNN>.json`: the
run, the day, the span, the cap with its reason, and one topic per purpose
carrying the worker that owns it, its depth, its retrieval quota, the claims
it is to settle, and its candidate list. The planner distributes and the
worker researches, and the call retrieves nothing. The cap is pre-allocated
across topics: the quotas are checked to sum within the cap, and a
distribution over it is refused. The cap and the quotas are the code's
figures, not the planner's (A-17, D-04), keyed on the worker; a figure the
plan states is kept and reported as an override.

**Why.** A brief that exists only in the transcript leaves nothing in a run
recording what a worker was asked, what it was allowed to spend, or what was
left out. The planner distributes and the worker researches — the boundary
`rank-candidates` draws between ranking and selecting. Pre-allocation makes
A-17 enforceable: the cap is a figure across all workers, and two workers in
flight cannot read a shared counter, so it is the only form the cap can take.
The sum against the cap is reported either way, because a cap that binds
nothing in a run has to say so rather than be read as a limit that held. A
quota of zero is a topic permitted to spend nothing, a different plan from one
whose budget forgot it.

**Rejected.** A second, smaller budget for development runs chosen by a flag
(no run chose it after 2026-11-14).

**Rests on.** A-17, D-04.

**Detail.**

- **A candidate is given as an OSM reference and named from discovery.** Its
  name, categories and position are read from the discovery pass the call
  read, and a value the caller states in those fields is replaced. A reference
  the run never discovered is refused rather than stored: nothing in the run
  holds it, so it is a fabrication or a transcription fault, and both are
  worse in a plan than in a refusal.
- **The second check's key is `(osm_type, osm_id, claim)`, not the place.** A
  node that is both `food` and `attraction` raises two questions, and two
  topics settling different claims about one place is the normal case, joined
  at the merge. What is refused is two topics buying the same claim about the
  same place: it wastes a quota and can produce two answers nothing
  adjudicates. Both sides are recorded data, so the check needs no list of
  exceptions (D-28).
- **The figures.** `save-research-plan` fills what the plan leaves out and
  reports which figure came from where; a figure the plan states is kept and
  reported as an override, so a raised budget stays visible. A topic whose
  worker has no quota is **refused, not allocated zero**.
- **There is one budget, and nothing names it**: the plan's `retrieval_cap`,
  `cap_reason` and quotas record the figures a run was planned on.
- Two topics must be distinguishable in the run: distinct names, and distinct
  workers, since `save-worker-result` derives a result's path from the
  worker's own name. A candidate whose position falls outside the span the
  plan states is a warning rather than a refusal — the position came from
  discovery and the span is the figure a planner typed, so the span is the one
  in doubt.

### D-36a — A result reports its spend, and the tool its time

**Rule.** A result reports `retrievals_spent`, counted as the retrievals
happen rather than derived from its sources: a retrieval that produced nothing
usable is no `Source`. A spend not reported is unknown, not zero.
`save-worker-result` reports it against the topic's quota and `merge-research`
the run's total against the cap, as warnings. Reaching the cap is reported as
the declared limit D-29 requires. `save-worker-result` also returns
`elapsed_since_plan_s`, from two timestamps the run holds: the duration is the
tool's and never the worker's, so the field is outside the worker's schema and
a value written is replaced. Only retrievals are capped (A-17); the time is
collected to be read.

**Why.** The retrievals are spent by the time a result exists, so refusing it
would lose the only record of the cost, and A-17 is enforced where it can be,
on the distribution. A worker has no clock, and asking for the figure would
ask it to invent one (D-04). Research was 31% of one run's wall time and no
artifact in that run said so.

**Rejected.** A dispatcher-measured `runtime_s` and a `tokens` field — a
recorded run's two durations agreed within 3 s, and nothing could fill
`tokens`.

**Rests on.** A-17, D-04, D-29, D-36.

**Detail.** Of the two figures, `retrievals_spent` is capped and the time is
not. `elapsed_since_plan_s` bounds the worker's time from above: it covers the
briefs and any worker running beside this one.

### D-37 — A candidate carries its OSM identity, and results merge on it

**Rule.** `Candidate` carries `osm_type` and `osm_id`, given together or not
at all, and `merge-research` joins the results on them: one candidate per
`(osm_type, osm_id)`, carrying the sources of every finding about it, its
name, categories and position taken from the discovery pass the response names
rather than from either worker, and each worker's finding kept attributable to
the claims its topic was given in the research plan (D-36). Null is the
documented way to say the discovery pass did not have this place; such a
candidate comes back with `at_km` null and its position unestablished.
`save-worker-result` refuses a reference this run never discovered, a position
without a reference it could have come from, and a result naming discovered
places when the places artifact cannot be read.

**Why.** Joined back to the discovery pass by name string, a worker's finding
turns an ASCII-folded spelling into a fault rather than a typo -- a cathedral's
folded name in a recorded run -- and lets two workers research one place twice
with nothing noticing. Null is a deliberate path, since a worker may find
something discovery never positioned. A reference this run never discovered is
a fabrication or a transcription fault, and a position without a reference it
could have come from is a figure the run never measured (D-04 applied to a
position); an unchecked reference is not a reference.

**A worker's spelling can no longer reach the plan at all.** A stop's name
comes from the merged candidate, which is the discovered place's label — the
OSM `name`, or the matched tag's value for an unnamed one — so the
fold-and-retype class of fault stops being something to check and becomes
something that cannot happen. The worker's own wording is kept on the finding
as `name_as_returned`, which is a record and never a name.

Two workers settling different claims about one place is the normal case and
merges into one candidate citing both; the claim-level disjointness D-36
enforces is what keeps two findings inside it from contradicting each other.

**Rests on.** D-36, D-04.

**Detail.** A status per claim on the merged candidate is D-76's.

### D-41 — A citation resolves in the result or in the run's own discovery register

**Rule.** `save-worker-result` resolves a cited source id against the result's
own sources and against the register the run's discovery pass wrote, resolved
by the run rather than by a filename. A record it finds there is copied into
the saved result verbatim, so the stored artifact is self-contained while the
worker was not asked to retype a register it was handed a pointer to. An id
that resolves in neither is refused exactly as before: the rule widens where a
citation may resolve, never whether it has to (D-17). A worker's own record of
the same id wins and is never overwritten, and nothing is rewritten in that
register (D-22). A place the prefetch reached by its own tag is named by its
article's title less a trailing parenthesis, which tells Wikipedia's
articles apart and not the route's places; discovery's name is kept in
`osm_name`, the whole title in the source's.

**Why.** Procedure §5 requires a brief to hand a discovered opening time over
*carrying the discovery query's source id*, so the worker does not spend a
retrieval rediscovering it, and D-17 requires a result's citations to resolve.
Nothing said which the worker satisfies. In a recorded run the sights result
was refused on its first submission — `worker_source_ids_resolve` — and the
worker amended its own result to get past it, which is a worker editing
provenance to satisfy a tool: the fault class this decision removes. A
worker's own record's `status` is a statement about its own research —
`conflicting` where the mapped value lost to the operator — and replacing it
with the register's `used` would destroy the one thing the worker established
about it. The title is a string code fetched, not a worker's, so the objection
to a worker's spelling does not hold.

**Rejected.** Requiring the worker to carry the discovery query as a `Source`
of its own (self-contained, but provenance retyped is provenance that can
diverge, L-08; copying at the boundary gets the self-containment). A worker
that chooses to carry it is still right to, which is why its own record wins.

**Rests on.** D-17, D-22.

**Detail.**

- A record copied from the register is reported as
  `worker_citation_resolved_from_the_run` (info), naming the ids.
- **A place is named by its article's title where the prefetch reached it by
  the place's own tag** (owner, 2026-12-05). `merge-research` names such a
  candidate by the article's title (`name_from: prefetch`), discovery's name
  kept in `osm_name`, and `resolve-stops` calls a stop on it so
  (`save-stop-candidates` and `settle-stop` alike): «Pałac w Krzyżowej» where
  OpenStreetMap says «Pałac», as another place in the same village does. A
  geosearched page answers nothing (D-80), so a linkless place keeps its
  OpenStreetMap name, as does a place no research merged. The worker's own
  name for a candidate it returns is kept as `name_as_returned` and never
  names a stop.

### D-64 — A day's research is one budget, a run's one register, across its research plans

**Rule.** A run may write more than one research plan — a second pass after
the rider asks for something §5 did not cover, or another day's (D-106) — and
the plans are read together. The cap is the day's: a later plan's
`retrieval_cap` is what that day's earlier plans left of the budget's, and an
earlier topic's quota counts once it may be spent. Nothing is carried from one
day to the next. `merge-research` reads every plan, joining a result to the
topic it answered, or to none, reported, never a guess. A stop cites what
research established about its place. The workers' contract is in the run:
`save-research-plan` writes the `WorkerResult` schema once to
`workers/contract/worker-result.schema.json` and returns its path, and the
brief names it.

**Why.** The day is the unit because, with one cap for a two-day run, both
days' sights and services took 34 of the 40, day 2's next plan the other 6, and
a walk the rider asked for on day 1 was refused (2026-12-12). A single day is
the one-day case, and the longest trip can spend the cap once per day. Plans
are read together because a recorded run wrote a second plan for a town visit:
it got a fresh test cap and the run spent 11 of 10; the merge read only the
newest plan and reported the first plan's services worker as owning no topic;
and the fortress the first pass verified from the operator's pages cited only
the discovery query, so the plan read it as a lead. A quota counts only once it
may be spent because two recorded runs saved a plan again before any worker
ran and lost 17 of the cap's 40 with nothing spent (2026-11-20, -21). Two
recorded runs that adjusted nothing saved every researched stop citing
discovery alone. A worker has no shell to run `schema`, and reading
`models.py` for three models cost 90 KB.

**Rejected.** 40 for the trip (nothing left by day 3); 40 × the days shared
across the trip (nothing keeps day 1 from taking day 3's); carry-over between
days (a budget that moves, reported per day); merging only the newest plan's
results, which drops what the first pass established.

**Rests on.** A-17, D-36.

**Detail.**

- **The cap.** `save-research-plan` cuts a quota it fills to what the topics
  before it left (`research_quota_cut_to_cap`, warning). A topic left nothing
  is `research_cap_exhausted` and the plan is refused: a quota of zero is a
  topic that may spend nothing. A figure the plan states is still kept, as an
  override.
- **When a quota may be spent**: not where a result records the topic as not
  delegated, nor where no result answered it and a later plan for the same day
  briefs its worker again, since a result for the replaced brief is refused
  (`worker_brief_mismatch`). Code sees no delegation, only those two traces. A
  worker still running when its brief is replaced spends what nothing counts:
  a known limit, met in no recorded run, where every second plan was saved
  before its workers ran or after their results.
- **The join.** Where a worker owns topics in several plans, a result is joined
  by its worker and by the topic whose candidates hold every place it
  returned; ambiguous is no topic. Each day's spend is checked against its
  first plan's cap, which is the day's.
- **A stop's citations.** `adjust-variant` reads the newest merge's source ids
  per OSM reference, and a rule-placed or decided stop that takes a researched
  place adds them to its `source_ids`, so `claims_verified_or_leads` can see an
  `official` source on it. `save-plan` does the same for a selection nothing
  adjusted, joining on the place the stop took and moving nothing;
  `worker_findings_reach_the_plan` warns on a stop at a researched place that
  cites none of it. The ids are those of the claims answered about the place,
  never a `not_found` one's or one cited only beside the claims: a source that
  settled nothing about a place is no evidence about it, and a recorded run's
  trading-Sunday calendar, cited on a restaurant whose hours were not found,
  "verified" it for the day.

### D-67 — Before research, the rider hears what it would spend on, and narrows and adds to it

**Rule.** After §4 and before each topic's `save-research-plan`, the agent
shows the rider the selection it would research for that topic, in §4.1's
round for it, from the tools' output rather than its own composition, as
procedure §4.1 lists it, and asks what to leave out and what to add. **An
addition** is a new request version naming the place, carried as `selected_by:
rider` in the first research plan, not a second pass, and it reaches placement
through the weight, never as a stop line. **A declined place** is
`preferences.declined_places` in a new request version with the rider's words
(D-42, D-81), and **the decline holds for the whole plan**. A declined kind is
the rider's words in `interests`. A rider who keeps the selection, and any
reason given, is a note. That the question was asked is the agent's judgement;
no check reads it, and the run shows it in the request versions or the note.

**Why.** An early run spent 4 of 12 retrievals on a town's tower and dropped it
once research came back, while three free outdoor candidates matching the
rider's interest in viewpoints got none. The general question alone would not
have caught it — the rider likes viewpoints — and the named heavy spend does.
A re-rank had listed three declined sights again (owner, 2026-11-30), and a
declined viewpoint had still been a break. An addition reaches placement with
no new request field (owner, 2026-12-03); it is not a stop line, which would
commit a stop and its minutes before research.

**Rejected.** The agent's own prose as what is shown (nothing checks it); the
topic's claims once per topic (they tell no candidate from another); a category
counterpart to `interest_categories` (too broad — the tower is a kind the rider
likes); recording a decline as a note alone (no later step reads it), as the
research plan's omission alone (it does not say why, and the place stays in the
places pass for a break to land on), or in `locked_decisions` (`resolve-stops`
reads those lines as stops, so "skip the tower" would resolve to the tower).

**Rests on.** D-42, D-87.

**Detail.**

- **A declined place**: `save-research-plan` refuses a plan carrying one, and
  `rank-candidates` cuts it under its own reason, so it takes no rank and a
  departure is counted from the order without it. Placement never takes one,
  `resolve-stops` refuses a stop line naming one, since only the rider can say
  whether the stop or the decline holds, and `validate-plan` fails a stop
  holding one.
- **An addition at placement**: the weight's `priority` term counts a place the
  rider named in the day's research plans, by each worker's newest brief
  (D-71). Where research settled the visit and no stop of the day takes the
  pick, the `research_pick` reading carries it to the rider with its cost
  priced by code: the detour at the trip's pace and the `visit_minutes` a
  worker confirmed (unknown otherwise, never a default). The fill proposal (§5,
  D-68) asks it: code finds the gap, the rider decides. A weight orders and
  never admits (D-87), so a pick outside every window needs the rider's yes, a
  request line.

### D-70 — A topic with no candidates is recorded, not delegated

**Rule.** `save-research-plan` writes a `WorkerResult` itself for each topic
the plan gives no candidates, at the path a worker's would take
(`workers/worker-result-<worker>-<NNN>.json`), and names them in the
response's `not_delegated`. The result spends 0, carries `delegated: false` —
a field left out of the worker's contract — and in `budget_note` the planner's
reason from the plan's `notes` beside each category's longest gap and what
covers it, read from the discovery pass. `save-worker-result` refuses a
result claiming `delegated: false` (`worker_result_claims_not_delegated`):
only the tool writes one. A topic the plan leaves out is not one with no
candidates: it has its own plan after its round (procedure §4.1, §5), and
nothing is written for it here.

**Why.** A recorded run's second pass delegated a services brief with no
candidates; the worker spent about 20k tokens and no retrieval to return the
verdict the planner had written into the brief. The outcome still has to be in
the run, attributable to its topic, and distinguishable from a worker that
looked and found nothing (§5, *Done when*).

**Rejected.** The coordinator writing the result through `save-worker-result`
(figures retyped by hand, and indistinguishable from a worker's); skipping the
topic with no result (a topic with nothing on record reads as one never
considered).

**Rests on.** D-17, D-36.

### D-71 — Each worker's newest brief of a day is answered before its day uses research

**Rule.** `save-worker-result` stamps each result with the version of the
research plan it was saved against (`research_plan_version`). A topic is owed
an answer until a later plan of its day briefs the same worker again: a plan is
superseded per worker, not per day, and a later plan of the day for the other
topic supersedes nothing. A topic owed with no saved result stamped with its
plan's version that answers it is unanswered, and its plan is *open*.
`merge-research` merges every saved result and names each open plan;
`adjust-variant` refuses where a saved result is missing from the newest merge,
or where its draft adjusts a break of a day whose newest plan is open; and
`validate-plan --run` fails `research_answered` by the same rule. **Unanswered
is no research, never a fact not found.** Research itself is never replaced:
every result stays merged (D-64).

**Why.** In a recorded run's second pass `save-worker-result` refused the
sights result, and `merge-research` and `adjust-variant`, chained on the same
shell line, ran on pass 1's sights result instead; nothing reported the gap. A
rule in the skill alone is not a check. And less evidence gave a cleaner
verdict: a run's inputs without its worker results passed 19 of 20 checks,
against 18 with the research, so `validate-plan` reads the same rule. One
newest plan per day serves a multi-day run, where each day has its own research
plan; the newest of the run alone would leave every earlier day unchecked. A
plan is superseded per worker (owner, 2026-12-15, at the closing run of that
day) because, read as "a day's newest research plan", with one topic per plan,
as the skill writes them, the services plan made the sights plan of its day
look superseded: a missing sights result would have gone unreported, the
rider's sights picks stopped counting for placement, and the report said
«research plan 3, since replaced by 4». The merge names an open plan rather
than refusing (D-109, 2026-12-14): with the days worked in order, day 1's §6
runs while day 2's workers are out, and a refusal held day 1 for day 2; the day
an adjustment touches, and the plan's check, still hold the open day. An empty
delegated result answers nothing because a planner with no way to run its
worker saved "no result was returned" as that worker's result, and the plan
passed every check (owner, 2026-12-16).

**Rejected.** A warning alone (it exits 0, so a chained `adjust-variant` would
continue: it refuses instead); a merge refusing for an open plan (it held every
day for one); failing a topic whose claims are all `not_found` (119 of 206
recorded claims are: what is unavailable would fail, and the run could not mend
it); every plan rather than each day's newest (a superseded plan would fail);
matching a result to the newest plan by its worker and places (a pass-1 result
overlapping pass 2's candidates would pass for its answer); every candidate
researched or named in `failed_research` (a worker may stop at its quota).

**Rests on.** D-64, D-70.

**Detail.**

- **The stamp** is left out of the worker's contract; `save-research-plan`
  stamps its not-delegated results (D-70). A topic a later brief to its worker
  superseded is owed nothing.
- **`merge-research`** names each open plan (`open` in the store,
  `research_plan_open`, a warning): one day's research is never held for
  another day's (D-109). Results of every plan are merged together (D-64): a
  later pass extends what earlier passes established.
- **`adjust-variant`** refuses with `research_not_merged`, whatever the missing
  result's day, since merging again always mends it. A draft adjusting no break
  of an open day reads nothing its research is still to give.
- **`research_answered`** names each unanswered topic; without `--run` the
  check is unverifiable. The fail is a verdict and no new gate: `complete`
  still needs one `validate-plan` at exit 0 (D-06b). It warns, naming the day,
  where a day with stops has no research plan at all (`never_researched`): the
  ranking gives a day stops whether or not it was researched, and the report's
  empty Research column was all that showed it. A day the rider declined to
  research draws it too, and the report says so (owner, 2026-12-15).
- **What answers a topic**: a result whose every claim is `not_found`, an
  empty result of a worker that spent retrievals and a topic not delegated
  (D-70) each answer it, and no claim's status is read for it. A delegated
  result with no candidate, no source and `retrievals_spent` 0 or unknown
  answers nothing and reads as no saved result, for the day's quota (D-64)
  too. A run is not trapped: the worker is run again, or a new plan records
  the topic as not delegated.

### D-76 — A claim is from a fixed vocabulary and carries one of six statuses

**Rule.** A research topic's claims are drawn from `identity`, `access`,
`visit_forms`, `hours`, `visit_minutes` and `water_available`, replacing free
text. Each claim has the funnel step that asks it (D-78) and its bar: the
source tiers a `confirmed` status may rest on (D-29). A worker's candidate and
a merged candidate carry `claims`, one `ClaimFinding` per claim answered: a
status, the sources it rests on, and a value shaped by the claim (minutes, a
list of forms, one line). The statuses are `lead`, `confirmed`,
`contradicted`, `not_found` and `not_applicable`; `unasked` is never written.
**The merge never picks.** A claim that holds on a date is merged per date
(D-109). A visit's cost is the `visit_minutes` claim, never a field of its own.

**Why.** One boolean, or one figure per field, could not say "identity:
confirmed, hours: unknown", the state nearly every candidate is in after a
shallow pass, nor *no hours apply*, which the sights worker's runs kept
meeting. Free-text claims were compared by folding and checked by nothing
else.

**Rejected.** A merge that keeps the stronger status (it picks); `unasked` as a
status a worker may write (it is the absence of an answer, not one); a
confirmed claim below its bar kept as written, with a warning (the raw file is
the worker's record, D-96).

**Rests on.** D-29.

**Detail.**

- **The funnel and the bar.** The prefetch's shallow confirm asks `identity`,
  research the rest. The prefetch settles `identity` `confirmed` where a
  Wikipedia summary was reached by the place's own `wikipedia` or `wikidata`
  tag (D-80); otherwise the worker does. `official` only for `access`, `hours`
  and `water_available` (D-29).
- **Statuses**: `not_applicable` is no hours apply: a park, a ruin seen from
  the road. Any but `not_found` cites a source; `lead` and `confirmed` state a
  value. `unasked` is what a claim no finding answered reads as
  (`MergedCandidate.status`). A closure is `contradicted` on `identity` or
  `access`, and a lead until an official source settles it (D-40).
- **The merge.** `not_found` gives way to any other status; findings agreeing
  on a value are one claim, `confirmed` where one confirmed it; any other
  difference in status or value is `contradicted`, with no value, every
  finding kept and the newest plan's first. `merge-research` reports, per
  claim, how many candidates stand at each status (`data.claims`), and every
  contradicted claim (`merged_claim_contradicted`, a warning).
- **Per date**: `access`, `hours` and `water_available`, each "on the ride
  date". A finding carries the dates its brief asked (`on`, read by the merge
  from the brief, never the worker's), and the store holds these claims per
  date (`claims_on`), each merged as above from the findings for that date
  only; findings for different dates are never compared. `identity`,
  `visit_forms` and `visit_minutes` hold on any date and stay in `claims`. A
  finding whose brief named no date (a request with no start date) answers its
  dated claims for no date: they stay on the finding, unknown on every date
  (`merged_claim_undated`, a warning). A merge that files them in `claims` is
  not read: `merge-research` run again re-reads its results and briefs.
- **`save-worker-result` reports**, as warnings, a claim the brief or topic did
  not ask for and an asked claim a returned candidate leaves out where nothing
  accounts for it (`worker_claim_not_asked`, `worker_claim_unreported`), and
  **saves a `confirmed` claim citing no source its bar admits as a `lead`**
  (D-96), so the merge and the next brief read it as one.

### D-77 — Every candidate gets one retrieval before any gets a second, and none more than its cap

**Rule.** A research topic's quota is spread inside it: every candidate gets
at least one retrieval (the floor), every candidate's one is spent before any
candidate's second (breadth first), and no candidate takes more than the
topic's `candidate_cap`, X. `save-research-plan` fills X as it fills the
quotas, `max(2, 2 × ceil(quota / candidates))`, with `candidate_cap_reason`; a
cap the plan states itself is an override and needs its reason
(`research_candidate_cap_unexplained`). A topic listing more candidates than
its quota cannot meet the floor and is refused (`research_candidates_over_quota`),
so ranking and cutting the list comes before the deep pass. The order is
handed over, not left to the worker, in rounds of claims.

**Why.** D-36's quota bounds a topic and nothing inside it. In every run
measured, one place took the topic's budget and 2–6 candidates got none; one
spent 7 of 12 on the fortress, and the rider's two palaces then cost a second
pass of 11. X is a starting figure (owner, 2026-11-17). **Kept after two runs
on route 2** (2026-11-18): X was 2 in both topics. The first run's services
worker took 3 for one Dino; the second run's workers kept every candidate at 2
or under. Revisit when a topic's quota is well above its candidate count,
where the formula first gives more than 2. The order is handed over because,
in a recorded run with the rule in the contract alone, both workers broke the
order and the rider's meal shop got nothing while a ranked supermarket got
three.

**Rejected.** A cap alone (the first candidates still take the quota before
the last is reached); the cap as a sentence in the brief (nothing checks it);
the spend reported by the worker beside its records (it could disagree with
them); a singular `candidate_ref` (a page serving two candidates could count
for one).

**Rests on.** D-36.

**Detail.**

- **The spend is attributed per candidate.** A worker's `Source` and each
  `failed_research` entry name the candidates they served in `candidate_refs`,
  and a retrieval serving two counts for both; the figure is derived from those
  records, leaving out what was carried in from the discovery register (D-41).
  A candidate left at zero says why in `not_researched`: `quota_spent` or
  `nothing_searchable`. A ref naming no candidate of the topic or the result is
  refused (`worker_candidate_ref_unknown`).
- **`save-worker-result` reports**, as warnings since the retrievals are
  spent, a planned candidate at zero with no reason
  (`worker_candidate_below_floor`), one over its cap
  (`worker_candidate_over_cap`), and a second retrieval while a candidate
  still owed its one had none (`worker_not_breadth_first`, from the counts
  only: a worker has no clock, so `Source.retrieved_at` orders nothing).
- **The order is in rounds of claims** (owner, 2026-12-05). A candidate's
  claims are listed identity, access, hours, water_available, visit_minutes,
  visit_forms; the brief lists the rider's candidates first, then the
  planner's, and carries `order`, round *k* holding each candidate's *k*-th
  open claim. A turn is one retrieval; a claim an earlier page settled is
  skipped. Quota left after the last round goes back over the unsettled turns
  in the same order, up to the cap. The prefetch is no retrieval, so every
  candidate still has a turn in the first round (D-80). A rider's candidate
  left at zero is a warning whatever its reason.

### D-77a — A candidate stops where its premise fails, and an unwritten claim was never reached

**Rule.** `save-worker-result` fills each claim a returned candidate of the
brief left unwritten: after an `access` that is `contradicted`, the claims
after it `not_applicable`, citing the `access` sources (no hours apply to a
closed place); after an `identity` that is `not_found`, a `not_researched`
entry per claim with `nothing_searchable`; any other, a `not_researched` entry
with its `claim` and `quota_spent` (`worker_claim_never_reached`, info).
`not_found` stays the worker's, where it looked.

**Why.** Written by the tool, `not_found` would assert a search that never
happened.

**Rejected.** A new claim status (`not_reached`), a value every reader of the
vocabulary would handle; a second research pass for `hours` (the rider waits
twice); a rider's stop followed to its cap before any other's first (an
exception the rounds make unnecessary); every candidate one retrieval with the
prefetch counting for its claim (the fortress's second less likely: 11 owed of
quota 12 on route 1's trial brief).

**Rests on.** D-76, D-77.

### D-78 — Code ranks a day's candidates by the rider's stops, priority, a starting point and spread, and the plan cites the ranking

**Rule.** `rank-candidates` is the cut and the order of the research funnel,
per topic over one day's span, and writes `places/ranking-day-<D>-v<N>.json`
as a revision over the discovery pass, one series per day: ranking one day
never supersedes another's. The cut is on facts discovery holds, and a cut
place is kept with its reason. The order is the rider's stops, then priority,
then a starting point, then spread, never by a tag score (owner, 2026-12-03).

**Why.** The plan's candidate list was one person's reading of hundreds of
places, and in every run measured the rider added the places research missed
at a second pass's cost. A tag score put the fortress 39th, so the ranking is
read and departed from, never trusted.

**Rejected.** Ranking inside `find-places-along-route` (re-ranking would cost
a live query); a tag-prominence score (the order by a starting point is not
one: it is a band, not a sum; the order without it put the rider's fortress
100th, and the starting point as a tie-break inside a span left a span's lone
linkless place at rank 2); dropping cut places from the document (the pass-by
list and a rider's interest both read them); a request field restoring a minor
kind (reversed 2026-12-03: D-84's request names them); density over every
place the corridor holds (off-track hills raised route 1's median to 9.5, made
a pass a cluster and left the fortress out at every factor).

**Rests on.** D-22, D-53, D-109.

**Detail.** A day's span holds the places D-109 gives it: the area it ends in,
past its kilometre too; a place in the area it starts from is the day
before's, kept with the cut `evening_before`. The topics are the funnels:
`research-sights` reads `attraction` and `natural`, `research-services` reads
`food`, `supplies` and `water`.

The funnel's five steps, by name:

| Step | Where | Produces | The claim it settles |
|---|---|---|---|
| the cut | `rank-candidates` | the places kept; a cut one with its reason | none: facts discovery holds |
| the order | `rank-candidates` | the ranked order, per span | none: a derived order, reproducible |
| the prefetch | `prefetch-references` (D-80) | each candidate's own reference | `identity`, the shallow confirm (D-76) |
| the research question | procedure §4.1 (D-67) | the rider's narrowing, additions and declines, in the request | none: the rider's input is the filter |
| the selection | procedure §5, `save-research-plan` (D-77, D-79) | the research plan, its briefs, the workers' research | every other claim, at D-29's bar |

- **The cut is on facts discovery holds**: unnamed (sights only — an unnamed
  shop ranks below a named one). A cut place is kept with its reason. A minor
  kind is not cut: the pass holds one only where the rider asked (D-84). Its
  offset is no reason (D-86): a place 1.6 km off is a visit's to weigh by its
  detour, not the ranking's to cut.
- **The order is the rider's stops, then priority, then a starting point, then
  spread**, never by a tag score (owner, 2026-12-03).
  - *The rider's stops head each topic*, in route order, with trigger `rider`:
    a stop of the selected day a request line asked for (`candidate_id`),
    resolved to a place lifts that place as its own entry, a cluster's member
    included; resolved to a position inside a cluster's span it lifts the
    cluster, by its representative; a position outside every cluster lifts
    nothing. A place the cut keeps out stays cut, and a declined one is never a
    stop. A break is one of them, one rule.
  - *The rest* is spread in rounds, one per group in this order: the rider's
    interest (D-53, a category, a class inside `attraction` or a minor kind),
    then a starting point, a `wikipedia` or `wikidata` tag, a page the prefetch
    can fetch and a worker can start from (`website` is not one: it lifted a
    restaurant in a listed building). In each round the day is cut into one
    equal span per retrieval of the topic's quota, and the spans are filled
    round-robin by the key priority, a name, a world heritage site
    (`heritage=1`), then the nearer, so a span's only place does not outrank a
    denser span's best unless both are of one band. An order by what research
    can start from, not a summed score.

### D-78a — A cluster is one ranking entry, and a funnel of its own

**Rule.** A cluster is a run of consecutive 1 km bins each holding at least
`CLUSTER_FACTOR` (3) times the day's median per occupied kilometre, **counted
in reach** (cut by name or not), when the cut kept at least two of its places:
one ranking entry with its span, its members and a representative, which
carries its rank and is the member the order puts first. A cluster is a funnel
of its own, its members in the order's key. Tier 1, the representative, is
researched. Tier 2, the next `_SUMMARY_TIER_SIZE` (10, monitored) members
carrying a `wikipedia` or `wikidata` tag, gets the prefetched summary and
first line and no research. Tier 3, the rest, is the name alone, counted at
§4.1 (`name_only`). A member the rider named is its own entry, in no tier.

**Why.** The cluster factor was a starting figure. **Kept after two runs on
route 2** (2026-11-18), unfitted, because two runs on one route can fit
nothing: `CLUSTER_FACTOR`, 3. Both runs gave km 0–2, km 24–25 and km 56–57,
the three centres expected. The km 24 cluster stood for its museum rather than
its viewpoint, a choice of representative, not of factor. Ten, not five: five
cut a town's tagged members after its fifth, a church sixth before the
`heritage=1` key, and ten costs 2 summaries more on route 1 and none on
route 2.

**Rejected.** Two members researched by default (route 1's three clusters take
three of the sights' 12 slots); ordering tier 2 by sitelinks or page views (a
call, and a notability measure: V2); geosearching linkless members.

**Rests on.** D-78.

**Detail.**

- **The representative** is the member the order puts first, by the same key
  (priority, starting point, name, `heritage=1`, the nearer): under an
  attraction priority a peak with a Wikidata tag no longer stands for a cluster
  of attractions, and a UNESCO church 630 m off stands for its cluster, where
  by distance it came 7th of 37 (owner, 2026-12-05). `heritage=2`, a regional
  register, is not read; notability otherwise is V2's (sitelinks, page views).
  The ranking reports the dense and near-miss bins, so the factor is fitted
  from it.
- The rider may add a second member at §4.1, a request line taking a slot of
  the quota.

### D-78b — The sight picks carry an alternative, and the research plan reads the ranking

**Rule.** Each sight pick carries one alternative (owner, 2026-12-05). The
picks are the topic's first ranks, as many as its quota. A rider's stop has
none: the rider chose it. Every other pick takes the next sight of its span by
rank that is no pick and no other pick's alternative, so picks sharing a span
get different ones; where the span runs out the pick has none, never one from
a neighbouring span. A place the name rule (`name_rule`, D-80c) matches to the
pick within 300 m is skipped. Services have none: their candidates are the
triggers (D-88). `save-research-plan` reads the newest ranking of the plan's
day, refuses the plan when the run holds none, and records each candidate's
rank and cluster.

**Why.** A place the name rule matches to the pick within 300 m is the pick
mapped as another object: route 1's fort drew its own namesake, one fort at
km 17.827. A candidate the ranking cut as unnamed is reported before the
spend, because a worker has nothing to search (the rider's two unnamed
viewpoints came back `nothing_searchable`).

**Rejected.** One alternative per span, shared by its picks; the planner
choosing from `query-ranking --from-rank` (a judgement per pick, nothing
checking it).

**Rests on.** D-78, D-80c.

**Detail.**

- **The pass-by list** is the ranking's: unnamed viewpoints, peaks and passes
  in reach, at most five per day, spread over it (D-27).
- `save-research-plan` reports a planner's candidate taken from outside the
  ranked order — cut, absorbed into a cluster, not held, or ahead of one it
  skipped — without a `note`. A rider's candidate is its own reason. A
  candidate the ranking cut as unnamed is reported there too.

### D-79 — A worker's brief is derived from the research plan, stored, and carries no why

**Rule.** `save-research-plan` emits one brief per topic with candidates,
naming in `derived_from` the plan, the ranking, the prefetch and the merged
candidates it read. Nothing edits a brief: a wrong one is fixed in the plan
and emitted again. Per candidate it carries the OSM reference (D-94),
discovery's name and position, the tags in two maps — `starting_points`
(`website`, `wikipedia`, `wikidata`, opened directly) and `leads` (every other
tag, the address and contact tags, and `near`, the nearest settlement, a
search term, D-83) — and **only the claims of its own that neither the merged
research has settled nor the plan's prefetch** (D-80), in D-77's order; a
candidate with none left is out of the brief and named in `settled`. It
carries no why: no rider text, none of the plan's `notes`, no free line, no
members.

**Why.** Every brief so far was prose retyped from the plan, so a result that
looked wrong could not be traced to what the worker was asked. Everything a
brief needs is in the run, so a derived one cannot restate a name wrongly or
mislabel a lead. No schema of the brief is written: no worker of six opened
one (11-18, 11-20).

**Rejected.** An authored brief checked after the fact (two copies of one
selection); the rider's quotes in the brief (the worker needs only the task);
passing times (§6's reading); claims derived by code from the stop (its
preferences are free text, D-62), or from the stop's length; a free line
beside the claims; the stop's minutes and arrival (nothing the worker settles
depends on them).

**Rests on.** D-36, D-77, D-80.

**Detail.**

- **A candidate carries its own claims** (owner, 2026-12-05): a subset of its
  topic's in the research plan, the topic's list the default, a claim the topic
  does not settle refused. The rider narrows them at §4.1: a look from the road
  carries `identity` alone, which its tag-reached summary answers, so it takes
  no quota.
- **No free line**: the planner's `note` stays in the plan; a stop's arrival is
  code's (D-39) and whether a visit fits its minutes the coordinator's (D-60).
- **No members**: the worker answers what a centre offers from the
  representative's page; tier 2 is the rider's at §4.1 (D-78). On route 1 the
  members were 20% of the sights brief and 2 of 7 trial results named one.
- The brief also carries the ride date, never a passing time, the quota, floor
  and cap, the contract, the output path, and whether the prefetch was used. It
  carries no rider text and none of the plan's `notes`: the rider's preferences
  reach the worker as each candidate's claims.

### D-79a — The brief's example result and website text, and what save-worker-result reads from the brief

**Rule.** The brief's candidates are in spending order with `order` (D-77),
and a prefetched website's entry names its readable `text` (D-80). A website
the prefetch read no text from is left out of the brief, its address still a
starting point, so the worker may fetch it. Beside the result's schema,
`save-research-plan` writes `workers/contract/worker-result.example.json`, a
valid `WorkerResult` built from the models (`brief.example_result`) showing
every field a worker writes; the brief names it as `example`, ahead of
`contract`, the schema, the place for a field the example does not show. The
example names no real place. `save-worker-result` reads the result against the
brief it names, and the plan that brief was written for, while the brief
stands: until a later plan for the same day briefs its worker again.

**Why.** A page drawn by script, as a Facebook page is, carried in the brief
would bar the worker's fetch and give a description with no links. The text is
kept because a worker follows its links: on trial sets 4 and 5 (2026-12-07), a
church's homepage text led each worker to its visiting page and `access`,
`hours` and `visit_minutes` confirmed, 3 of 3, where its address alone,
fetched with WebFetch, gave an answer with no links and no claim confirmed,
for the same one retrieval (owner, 2026-12-07). The worker copies the
example's shape and opens the schema only for a field it lacks: in a recorded
run each worker read the 16.6 KB schema before any search, and composing the
result was the costliest turn (33k of the sights worker's 56k output tokens).
Checked against the newest plan instead, a smoke run's sights result,
delegated under plan 1 while the services were planned as plan 2, was refused
(`worker_brief_mismatch`); the planner saved the plan a third time and edited
the result to name the new brief, dropping a publisher (2026-12-11).

**Rejected.** Checking a result against the newest plan instead of the plan its
brief was written for.

**Rests on.** D-77, D-79, D-80.

**Detail.**

- A website the prefetch read no text from (a page drawn by script, as a
  Facebook page is) keeps its address as a starting point. Its description,
  where it has one, is kept among the candidate's leads as
  `website_description` (D-79): a page of this kind often states its address
  there, which the map may not hold.
- **The example names no real place.** Its places are placeholders: an
  `Example` name, an id below 100, an `example.org` page. Drawn from route 2's
  run, its place name was searched by a sights worker on route 2. A test holds
  it to no word of a tracked example route's name.
- A result naming a brief that no longer stands is refused; one naming none is
  read against the worker's newest brief. Each day's plan standing beside the
  next is the same rule (D-106).
- A claim the brief did not ask, one the prefetch already settled (the
  worker's standing over it at the merge) and a candidate the brief does not
  hold are saved with a warning; the floor is checked against the brief's
  candidates, its prefetched records resolve as the discovery register's do
  (D-41), and `elapsed_since_plan_s` runs from the brief's write.

### D-80 — The prefetch is code, bounded and monitored, outside A-17's cap

**Rule.** `prefetch-references` fetches the own references of what each
topic's research reads, then what §4.1 shows beside the picks (D-78): per
candidate, the Wikipedia summary by its `wikipedia` tag or its `wikidata`
sitelink, and its `website`. Each raw response is saved in the run with a
`Source` per fetch and a record of what was fetched. It asserts nothing: the
claim stays the worker's (D-11). A prefetched page is no retrieval. It is
bounded as discovery is, and not counted against A-17, which bounds the
agents' retrievals; it is monitored instead, in the run's events and the
response. Switched off, the briefs carry the same references as
`starting_points` only, and record which way it went. It runs before §4.1's
first round, whose message shows the first lines it fetched; the plan is
saved after it.

**Why.** A recorded run spent 11 retrievals learning from Wikipedia that two
palaces are ruins, the claim a structured lookup makes for nothing. A fetch by
code is in the run — raw response, `Source`, a spend that is counted rather
than asserted — and testable offline. Kept on a measurement (2026-12-17, one
smoke run each way on route 1): off, the sights worker spent its 12 retrievals
confirming what places are, 7 identities and no hours or visit time; on, the
same 12 settled hours on the ride date and a visit's length. Off saved $0.22
of $2.52. The user agent names its contact because Wikimedia refused six of
one call's summaries to a client with none (2026-12-05), and none with it.
What it fetches is what OpenStreetMap holds, or a geosearch sent only a
coordinate, so D-19 is not in play.

**Rejected.** A limit of 20 ranked places across both topics (the shops'
websites filled 13–14 of 20 fetches; a figure nothing measured); a limit per
topic (the same); a cache across runs (D-06d); the 20 kept and a top-up beside
them (a second path); a failed fetch carried for the run (one bad moment loses
the page for the run); a re-order from a page's words (a judgement in code,
D-11); an MCP server (the run sees no call, no response and no source until a
hook records it; docs/plan/future/v3.md § *Wikipedia as a funnel stage*); the
worker's fetch counted against its quota (what the prefetch exists to avoid);
counting the prefetch against A-17 (the cap is the agents').

**Rests on.** D-11, D-78.

**Detail.**

- **What is fetched**: the sights' picks (its first ranks, as many as the
  quota) and the services' trigger entries (`rider`, `sole_backup`),
  then each pick's alternative and each picked cluster's tier 2, its summary
  only.
- **The record**: a `Source` per fetch (Wikipedia `crowd_sourced`, a website
  `unknown`), and what was fetched, each first line, what failed and the time.
  A first line is the summary's whole extract, or its first 300 characters
  cut at a word. Not its first sentence: where one ends depends on the
  language, and in Polish a period also follows an abbreviation (12-12 to
  12-21: 58 of 225 first lines stopped at one, «Kościół św.»).
- **No retrieval**: a prefetched page takes the claim it answered off its
  candidate's list and nothing else, so it meets no floor (D-77) and counts as
  no worker's spend.
- **The bounds**, as discovery's are: one user agent, a 10 s timeout per
  fetch, the pace D-80b sets. The user agent names the project, its version and its contact
  address.

### D-80a — What the prefetch carries across a run, settles, and keeps as text

**Rule.** **A page is fetched once per run.** A call carries what the run's
earlier prefetches answered, with its source copied into the record, so a
brief reads one record; a geosearch already made is judged again by the name
rule, with no request. A failed fetch is not carried: the next call that needs
it tries it again, once. `save-research-plan` tops up its candidates' pages
before writing the briefs, always recorded as a prefetch the briefs read; a
failed fetch still saves the plan, with a warning. A summary reached by the
place's own tag settles `identity`, at D-76's `crowd_sourced` bar; a
geosearched page and a website answer nothing here. A chain's homepage is not
fetched where the store of local facts holds facts for its `brand` in the
country of its stretch (D-101). A website is also kept as its readable text,
beside the raw response.

**Why.** A failure is no evidence, and mostly transient. OpenStreetMap links
the object to the article, and the article exists: the tag and a fetch, no
reading of the page (D-11). In a recorded run the brief carried only a
website's first line, so the services worker fetched again a page the run
held. The files are named for the fetch, as its source id is: named after the
first candidate it served, a chain's page shared by every store read to
another store's worker as a wrong mapping.

**Rests on.** D-76, D-80, D-101.

**Detail.**

- **The top-up** fetches what its candidates still lack — a rider's §4.1
  addition, a candidate past the picks — and carries the rest. Case: route 1's
  rider stop, a fortress, reached research with its `wikipedia` tag unfetched.
- **A summary reached by the place's own tag settles `identity`**: the tag and
  a fetch, no reading of the page (D-11). The brief drops the claim (D-79), and
  the merge reads it as the prefetch's finding, so a candidate settled by the
  prefetch alone has a merged entry with no worker result; a worker's answer
  stands over it. The name rule's match and a chain's page stay the worker's
  to read.
- **A chain's homepage gives way to the store.** A shop's `website` with no
  path is the homepage meant: it is fetched where there is no country, no
  store file or no facts for the brand, so a chain new to the store keeps its
  one source; the record names a homepage not fetched and why (`homepages`). A shop's own page
  (`zabka.pl/…/sklep/…`) is always fetched. Route 2's six runs read the
  store's fact from Dino's 800 KB homepage.
- **The readable text** is the page's visible text without markup, bounded in
  length. Nothing is extracted or judged: what the page says stays the
  worker's to read and settle (D-11). The brief names the file, and reading it
  is no retrieval.
- A cache across runs is V2 (D-06d).

### D-80b — The prefetch's pace

**Rule.** Every request to a Wikipedia or to Wikidata draws on one budget
(`prefetch.pace`), at most three in flight and 200 a minute. Summaries and
Wikidata entities go without a fixed pause, geosearches one at a time 1 s
apart. Every other server is asked one request at a time, 1 s apart, beside
Wikimedia's. A refused Wikimedia request (a 429, a 503, the search service's
busy error) waits the server's `Retry-After` up to 15 s and is tried once
more; asking more, it is not retried and the fetch fails; with no header, 5 s
(owner, 2026-12-05: "server asking for 10s is still ok, but 30 is not worth
it"). A website is never retried.

**Why.** The figures are Wikimedia's guidance, *Wikimedia APIs/Rate limits*:
its limits are per client across its sites, the three a best practice of
unstated scope, read safely. Source ids follow the order the fetches were
planned in, not the order they finish, so a replay numbers sources as the run
did. Each fetch's times and refusals are recorded, so the pace is read from
the run.

**Rests on.** D-80.

### D-80c — A linkless sight is geosearched, and matched by a name rule

**Rule.** A named sight with no `wikipedia` or `wikidata` tag among the
sights' picks is looked up by a Wikipedia geosearch at its coordinate, 300 m,
five articles. Only the coordinate is sent, so D-19 is not in play. The
article taken is the nearest whose title passes the name rule (`name_rule`); a
parish's or a settlement's article is never taken. The summary is recorded as
any Wikipedia summary, `crowd_sourced`, its source saying OpenStreetMap names
no article for the place. It answers no claim and does not move the place's
rank. The reach is the sights' picks, and a plan's linkless sight at the
top-up; never a service.

**Why.** A linkless candidate reached the worker with no page, and its name
search returned a village, the town and a railway line on Polish inflection. A
sweep of both example routes (2026-12-04) found the nearest article within
50 m right for three of seven, related for two and wrong for two (a viaduct
given its pass). The name rule took the three right ones and the fort's hill,
and rejected both wrong ones. A shop's or a tap's nearest articles are
villages and parishes. About one call in five was refused at 4 s between
calls, so geosearch is accepted as intermediate: the record is what its review
reads.

**Rejected.** The nearest article within 50 m (a wrong page reaches the worker
as the place's own); one to three nearby articles as leads (past 50 m they
were villages and parishes); geosearch reaching as far as the limit's last
pick (on a route with few tagged places, shops' websites pushed it to rank 38
and 40 geosearches a call); every linkless sight (about 200 calls a run).

**Rests on.** D-19, D-80, D-80b.

**Detail.**

- **The name rule.** The article taken is the nearest whose title shares a word
  of the place's name: words of a kind (pałac, zamek) and qualifiers do not
  count, and words match by stem (a palace named for its village takes the
  castle article naming the village in the locative case). Where both name and
  title say which place they are, those words must meet, so a shared town is
  not enough; where one says only where it is, a shared word and a shared kind
  are enough.
- *A refused geosearch* is retried as D-80b says, then recorded as a failed
  fetch (a lost connection too): the candidate stays without a page, unknown,
  not "no article".
- *Every geosearch is recorded whole*: each attempt, each article returned
  with the rule's verdict on it, and the outcome, so the service's stability
  and the rule's accuracy are read afterwards with no new call.

### D-91 — A research worker reads and writes an allow-list of paths

**Rule.** A hook on each research worker's definition
(`.claude/hooks/worker-paths.py`) narrows the Read, Write and Edit the
definition grants to paths. A worker reads its own brief, the contract the
brief names and its example, the prefetched pages' text (D-80), each named in
the brief by an absolute path as `output_path` is; `research-worker.md`,
`source-records.md` and the agent definitions. It writes only at the
`output_path` of one of its own briefs that the run's rows list (D-45), in the
run's inbox, which `save-worker-result` brings in (D-17); it reads its result
there too. Every path is anchored to the project, after symlinks are resolved,
and a run's file to a run that is `in_progress`. Anything else is refused,
with a reason addressed to the worker. A fault of the hook's own refuses the call
(exit 2).

**Why.** A worker that opened `places/places-*.json` (411 KB on route 2) or
another topic's result spent its context on what the brief had already cut,
and a field it needs that the brief lacks is a fault in the brief, which a
refusal shows. A worker reads a relative path against the project, so the
brief names each path as absolute. A fault of the hook's own refuses the call
since an exit 1 would let it through. Enforced in the harness rather than in
the package, because it governs an agent's tools (AGENTS.md § Code
boundaries).

**Rejected.** A deny-list of heavy documents (every new document would be
readable until named); trusting the worker definition's prose (nothing would
fail); a path pattern for the inbox (any file there would pass, where the
brief names the one asked for); refusing workers while more than one run is
open (an interrupted run would block every later run's workers).

**Rests on.** D-17, D-79.

**Detail.**

- The run is the nearest directory above the path holding a manifest.
- Refused, with a reason addressed to the worker: another worker's brief or
  result, an inbox path no brief names, a closed run, and every run document
  the brief does not name.
- **What it does not bind**: the hook is never given the brief the worker was
  launched with, so with two runs open a worker of one may write at the path
  the other's brief names for the same worker and plan version. Binding a
  worker to its run is V2's (docs/plan/future/v2.md).

### D-96 — A tool repairs a draft only where the run determines the repair; the draft stays as written

**Rule.** A draft a tool saves (a worker's result, owner, 2026-12-05; the
agent's stop readings and request amendment, owner, 2026-12-21) is read
leniently and repaired where the run determines the repair, and the file stays
as written. A repair only drops what refers to
something the run no longer holds, holds twice or that carries nothing, takes
a value the run already stores for the same thing, or moves a field to its one
valid place. It never chooses between values, changes a value the draft gave
or adds a figure, and a value the draft gives wins over one carried. Each
repair is an issue of its own. What the run does not determine is refused, and
the draft's author repairs it: the coordinator, for a worker's result, in a new
file beside the raw one.

**Why.** In a recorded run the coordinator ran `sed -i` on the services result
before saving it, and nothing in the run said what the worker had returned.
With both files kept, what the coordinator changed is a diff. In the recorded
runs 4 of 6 refusals were repairable from what the run holds (a `kind` outside
the list three times, every `name` missing once). A worker has no clock, and
the smoke run on 0.47.0 dated pages after the run had ended. A citation
resolving nowhere is refused because the tool cannot tell a typo from an
invention.

The agent's drafts were refused for what the run determines, and the planner
repaired each by hand: on 12-21 it edited `stops/readings.json` by python nine
times, two of them to drop the reading of a line the rider had replaced (two
more re-keyed a reading onto an edited line, which stays the agent's), on 12-15
twice to drop locks it had read beside their stop lines, and on 12-12
an amendment's `open_questions` written inside `request` cost three calls and
a request version. On 12-21 a sights result was refused for four null or empty
extra fields. Replayed with the repairs on copies of those runs cut back to
the call: the 12-21 readings, kept whole or holding only the changed lines,
and the 12-15 readings with the locks left in each write the candidates the
hand-edited file wrote; the sights result saves what its hand repair saved;
the 12-12 amendment saves in one call. The owner's bound: «my only concern is code restricting planner
too much or just fix simple errors».

**Rejected.** A candidate that looks invented dropped and the rest saved
(unseen, and the coordinator is the fallback); an unresolved citation removed
with its claim made `not_found`. An edited stop line given its old reading
through the request's `replaces`: it puts the old line's figures on a line
that states others (12-21: «15 min» onto «Zamek w Smoleniu, 20 min»).

**Rests on.** D-17, D-29, D-55, D-72, D-77.

**Detail.**

- **A worker's result** (`save-worker-result`), its repairs listed in the
  result's `repairs`:
  - *Repaired*: a candidate's `name` and `at_km`, from the brief and discovery
    (the worker's name kept as `name_as_returned`; a find with no reference
    keeps its own), a reference in another form, a control character inside a
    string, a `kind` outside the list (as `other`), a field outside the model
    holding null or an empty value (dropped), and a `confirmed` claim on no
    source its bar admits, or on sources whose stated period excludes the ride
    date, saved as a `lead` so a later brief asks it again; a source stating no
    period leaves it `confirmed` (D-29). The claims a returned candidate left
    unwritten are filled as D-77 says. A source's `retrieved_at` written as a
    date alone, as the contract asks, is given the save's time, which no fetch
    comes after: silently where the date is the brief's day, the save's or one
    between, and as a repair otherwise (`worker_retrieved_at_outside_the_run`);
    a time the worker wrote is kept (owner, 2026-12-07). Nothing reads order
    from it: the save's breadth check reads the counts (D-77). Value-shape
    repairs are not made until a case (`"45 min"`, a missing `tier`, a value
    over 300 characters).
  - *Refused*: a file not readable as JSON, a field outside the model holding a
    value, a line break in a one-line field (a claim's `value` or `schedule`:
    folding it is a value-shape repair, not made yet; owner, 2026-12-18), a
    result naming another brief, a citation resolving nowhere, a reference
    discovery never found or a position without one.
  - *The coordinator's repair* is a new file beside the raw one in the run's
    inbox, `<worker>-plan-<v>-repair-<k>.json`, saved through
    `save-worker-result`. That is a procedure obligation, since no check can
    tell an edited raw file from an untouched one.
- **The stop readings** (`resolve-stops`), a line named by its id (D-55):
  - *Repaired*: a reading of a line an earlier request version held and this
    one does not is dropped (`stop_reading_line_gone`); a reading of a lock
    identical to a stop line is dropped, the stop read once from its stop line
    (`stop_reading_lock_is_stop`, D-72); a line unchanged since the run's newest
    stop candidates with no reading takes the reading stored there
    (`stop_reading_carried`). The file may hold every line or only the lines a
    correction changed.
  - *Refused*: an id no request version of the run held, and a new or edited
    `mandatory_stops` line with no reading: the reading is the agent's.
- **A request amendment** (`save-request --amend`): a field of the amendment
  written inside `request` is moved to its place (`amend_field_moved`); one
  given in both places with different values is refused as an unknown request
  field.

### D-106 — The days are worked through in order, and an answer for the trip covers them

**Rule.** Over more than one day, once the split is pinned (D-103), the days
are worked through in order: day by day, the day's two rounds (§4.1), then its
research (§5), joined into the trip's research (D-109). Every day's cut,
order and prefetch run as soon as the split is pinned, since they read only
the pinned spans; a ranking made early is made again only where a later
answer changes what it reads. A day's research plan and briefs follow its
rounds, one day's workers may run beside another day's, and research is capped
per day, nothing carried between days (D-64). An answer worded for the trip
covers every day it fits.

**Why.** A walk of the vision's three-day exchange (2026-12-11): twelve
answers before the plan, a day per message, against four or five on one day;
and the same fill question asked once a day. Ranking and the prefetch are code
and wait on no answer, so the rider never waits on them after the first day.
These are starting rules, to be measured on the first multi-day runs: the
answers before the plan, the waits, whether a message holding two days
confused the rider (owner: "it needs experiments and data collection").

**Rejected.** A topic across every day in one message (owner: "I think
clamping all days into one question is not best idea"); everything for a day
before the next day's ranking starts — the rider waits on code each day; every
day's research after every day's rounds — the first day's research waits for
the last day's answers; every day asking its own questions.

**Rests on.** D-103, D-109.

**Detail.**

- **The grouping is the harness's.** Whether what a day's research found and
  the next day's second round share a message is how questions are grouped
  (procedure § How to read a step). The skill's: one day per message, what
  another day's research found that asks nothing a line at the head of the
  next (owner, 2026-12-14).
- **An answer worded for the trip covers every day it fits.** The planner
  reads whether an answer is about one day or the trip and says which; a later
  day is told what it gave and asked only what it left; a round with nothing
  left to ask is told in the next message, not given a turn. A fill answered
  for the trip carries a figure per day — all of the room, half, an hour —
  against each day's room as code computes it (D-68).

### D-109 — Research belongs to the place, for the whole trip

**Rule.** A run's research is one store for the trip, keyed by place as the
merge already is (D-37), and a day reads it through its span. Nothing in it is
filed by day. Each merge joins every saved result into the next version of the
store and names each plan with a topic still being answered (D-71): one day's
research is never held for another day's. A place is researched once, and a
place moved to another date is read again, not researched again, where its
claim has a schedule covering the new date and its sources' stated periods do
not exclude it. A claim that depends on the date says which, and
findings for different dates are not compared. A stop names what its research
was done for, the date; the research plan that asked for it is the run's data,
not the report's (§9, 2026-12-21).

**Why.** A re-pin or a correction changes a day's span, and research filed by
day no longer matches its days; what research describes is a place (owner,
2026-12-11: "after plan is shifted and day span changes then research
organized by day is no longer valid … research should be merged into one per
trip source then shared/queried"). A place near a night sits in two days'
spans and would be researched twice (owner: "sights close to end will be
duplicated close to start"). Most date-bound claims are a schedule, which
code can read again for any date (owner: "assess when facts in wider time
window 'open tomorrow' vs 'open mon-fri'"). The owner: "next research
iteration can also update existing entry".

**Rejected.** A merge per day — invalid once a span changes, and a place near a
night split across two; a newer finding always replacing an older — a pass
that disagrees by accident would settle a contradiction in silence (D-76); a
moved place researched again in full — what its schedule already answers is
spent twice.

**Rests on.** D-04, D-29, D-37, D-71, R-04.

**Detail.** A place's day, in the ranking, the brief, the query and a day's
discovered places, is its area's: in the overnight area a day ends in, that
day's evening, past the night's kilometre too; in the area it starts from,
the day before's; elsewhere its kilometre's. A place has no reading, and where
in its area the rider sleeps is unknown (R-04); a rider's stop is D-107's.

- **The merge takes what is answered.** Each merge joins every saved result
  into the next version of the store and names each plan with a topic still
  being answered (D-71); one day's research is never held for another day's
  (D-71's refusal, amended). A plan left unanswered still fails the plan's
  check.
- **A place is researched once.** A place within reach of two days — near a
  pinned night — goes into one brief, its hours asked for both dates (the
  evening of the day that arrives, the morning of the next); its day is its
  area's. A place in a night's area is briefed once with both dates. A later
  day's ranking marks a place already researched, and it is briefed again
  only for what the new date asks.
- **A claim that depends on the date says which.** It holds for one date
  ("open tomorrow", an event on the 12th), or for a period read from a
  schedule ("Mon–Fri 09:00–17:00", "Apr–Oct"), building on a source's
  `applies_to` (D-29). Where a source gives a schedule, the brief asks for it
  and the `hours` claim keeps it beside its value, in the map data's
  opening-hours syntax (`schedule`); a schedule code cannot read is kept,
  warned of and unknown (D-04). A schedule whose rules all name months answers
  only inside them: the map data reads an unnamed month as shut, research may
  not.
- **A place moved to another date is read again, not researched again**, where
  its claim has a schedule covering the new date and its sources' stated
  periods do not exclude it; a claim for one date only, or a date outside the
  period, is unknown on the new date until a re-check answers it. Two
  schedules that differ on the date are a contradiction (D-76).
- **Findings for different dates are not compared.** "Open on Saturday" and
  "closed on Sunday" are both true; D-76's contradiction is between findings
  for the same date.
- **A moved date is researched for that date**, and the findings for each date
  stand. Two passes that disagree on one date are a contradiction, put to the
  rider (D-76); a re-check of one date that replaces what it names is V2's
  (owner, 2026-12-14: no run asked for one).
- **A stop names what its research was done for**: the date and the plan
  version, worked out by `save-report` from the newest merge, so a revised plan
  says which stops rest on research done for another date or an earlier
  version, and which on none.
