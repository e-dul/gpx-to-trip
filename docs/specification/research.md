# Specification: Research

The funnel from ranked candidates to a worker's verified claims, and what a
source record says. The requirements and assumptions every
topic reads, and the index of decisions, are in [index.md](index.md).

### D-12 — A source record says what kind of source it is, and never how good

`Source` carries a `tier` — `official`, `crowd_sourced`, `editorial`,
`derived`, or `unknown` — and a `derived` record carries `original_id`, the
source it restates.

How they are used:

- `status` and `tier` are separate axes. `status` is what this plan did with
  the source (used, conflicting, superseded, inconclusive); `tier` is what the
  source is. A superseded record is still an official one.
- A tool that knows its own tier sets it: every record written by
  `find-places-along-route` is `crowd_sourced` (D-11). A tier nobody
  established stays `unknown` rather than being inferred from a URL (D-04).
- `derived_sources_name_their_original` in `validate` warns when a `derived`
  record names no original, when the original does not resolve, when a record
  restates itself, or when a non-derived record carries one. This makes the
  procedure's "multiple summaries of one original source are not independent
  confirmation" checkable rather than only stated.
- One record per retrieval, not per claim; the per-claim link is `source_ids`
  on the stop or overnight area (R-05).

What it deliberately does not do: there is no credibility score, weight, or
confidence number anywhere in the register. A tier is a fact about a source; a
score would be the model asserting a confidence the project cannot justify,
which is the failure the evidence rules exist to prevent. A report prints the
tier next to the claim and leaves the weighing to the reader.

Reason: before this, a plan could hold a municipality's own notice and two
restatements of one blog post and render all three identically as "source
reported". That makes an echo indistinguishable from corroboration, which is
the one thing the source register exists to keep apart.

### D-17 — A worker's output enters a run only through `save-worker-result`

It validates against the `WorkerResult` model and writes
`workers/worker-result-<worker>-<NNN>.json`. It is the one command that takes
a result by path: `merge-research` and `validate-plan` read the results the run
saved, and take none. The worker writes its raw result into the run, at its
brief's `output_path`, `workers/inbox/<worker>-plan-<v>.json` (D-91). The raw
file is kept and listed in the manifest's `artifacts`, with no document row,
so no reader takes it for a result. A result citing a source id that resolves neither
in the result nor in the run's own discovery register is refused and nothing is
written (D-41). A candidate with no source is stored with a
warning. An empty result is `info`; the warning is reserved for an empty result
recording neither `failed_research` nor `uncertainties`.

Reason: §4.5 keeps worker output behind the model boundary, and a result read
from wherever a caller names would bypass it. Results beside the run, in
`<run>-results/` until 0.29.0, outlived `close-run`, and neither the manifest
nor a copy of the run carried them. The severities follow R-05: a
dangling citation is evidence resolving to nothing, so it must not be stored,
while finding nothing is a legitimate outcome and only becomes a defect when
the result cannot be told from research that never ran.

A brief states what it does not contain, and why — an empty candidate list is
described in words rather than passed as an empty field. A worker left to infer
why a field is empty is the one most likely to fill it, and an invented place
at a plausible kilometre is undetectable downstream. This is a procedure
obligation, not a check: nothing in the plan's own data can establish it.

Rejected: refusing the inbox path at `merge-research --result` and
`validate-plan --worker-result` and keeping the flags (a copy of the result
from anywhere else would pass).

### D-19 — Research searches OSM-derived names only, for now

A research brief may carry only candidate names that came from place discovery,
which is OpenStreetMap data and already public. Text the rider wrote — a
mandatory stop, an interest, a name in the notes — is not searched in this
version, even when it is plainly the thing worth researching. A worker that
cannot research a candidate for this reason records it in `failed_research`
naming the constraint, so the gap does not read as a search that found nothing.

Reason: searching a rider's own words sends a place out of their actual trip to
a third party. On a private track that is a personal-data transfer, and
AGENTS.md does not permit enabling one without authorisation. Starting with
public data keeps the capability useful while the question is still open.

Status: the constraint is the current decision, not the intended end state. A
later iteration lifts it, and what that needs is recorded in
docs/plan/future/v2.md § *Better scheduling and fallback options* — the
rider's agreement, disclosure in the report of what was sent where, and
escaping for any user string that reaches a query language.

### D-29 — A claim is verified by a source that covers the ride date; research is bounded by a cap, not a quota

What makes a lead verified is answerable from fields that already exist on
`Source`: **a claim is verified when a source of tier `official` carries it,
with `retrieved_at` set and `applies_to` covering the date it is planned for.
A source whose `status` is not `used` verifies nothing: a page recorded as
`inconclusive`, `conflicting` or `superseded` did not establish the claim.
Everything else is a lead, and a lead reaches a plan marked as one or not at
all.**

**The bar is per claim type, not per place.** "This exists" and "this opens at
09:00" are different claims with different volatility, and a single verified
flag per place cannot carry "exists: confirmed, hours: unknown" — which is the
normal state of nearly every candidate. The granularity is therefore the claim.

Each of L-08's measurements falls out of it: OpenStreetMap `opening_hours` is
`crowd_sourced` and so a lead, which is what both misleading values were; a
`website` tag leading to the operator's own page produces verification, which
is why that tag paid; a blog restating the operator is `derived` and
`original_id` already stops three restatements reading as three sources
(D-12). The `applies_to` clause is the load-bearing part and the one a run can
skip today: an official page retrieved in March stating summer hours is not
verification for a November ride, which is exactly the Kościół Pokoju case.

**What of this is now checked.** `validate-plan`'s
`claims_verified_or_leads` reads each researched stop's cited sources against
the day it is planned for: tier `official`, `status` `used`, `retrieved_at`
set, and `applies_to` covering that date. The status clause came from a
recorded run: an official menu page recorded `inconclusive`, its `applies_to` saying it
"does not cover 2026-11-14", passed as verified because the date in that
sentence was read as the period. A stop with no such source rests on a lead and
is reported as doing so. A period a page states for every year, with no year
(a season's hours, "November to March"), is written as ISO month-days,
`--11-01/--03-31`, and tested as a period repeated every year, wrapping the
year's end: run `20261207T162340Z` found the fortress's December hours on the
operator's page and reported them untestable, its «Nov–Mar» carrying no date
(2026-12-07). Where an `applies_to` carries no date the coverage is
**untestable** and reported as that rather than as either answer — free text
with no date in it says nothing, and calling it coverage would be D-04's fault
applied to a period. An overnight area is out of scope: it is not a dated
claim, and the plan is careful never to assert that accommodation there exists.
The check reports; what to do about a lead stays above the code (D-28).

**A lead is marked by code, and passes.** The report's
*Verified and leads* marks each researched stop from the check's own verdict,
so the check passes on leads and warns only on an untestable period. A
position stop (`resolution: position`) makes no claim about a place and is
left out of both source checks. Reason: every run warned here (3 of 4 stops
in one) while nothing marked a lead.

**A retrieval count is not the standard.** L-08 measured one run settling more
than another while finishing with two of its twelve retrievals unspent, so a
quota measures spending and not adequacy. Depth is spent where a lead has to
become a claim, which is a shortlist, and the rest of the plan carries leads
with the operator's contact as a verification task for the rider — procedure
§5's existing requirement, and the anti-goal that this project is no
replacement for the rider's own verification.

**But adequacy per claim gives no stop condition, so cost is capped
separately.** A rule stating only "every claim is verified or marked" can
spend without bound: each answer raises a question, and a run deepening one
more place is always locally justified. So a run carries a hard cap on
retrievals (A-17), and **reaching it ends research rather than extending it.**
The cap is not a target and says nothing about quality: a run may finish far
under it, as a recorded run's did. What matters is that hitting it is recorded as a
declared limit on the plan, in the same form as any other unknown — the
remaining leads stay leads, named, and the plan says research stopped because
the cap was reached. A silent stop at a cap would assert completeness the run
did not reach, which is D-04's rule applied to effort instead of to figures.

### D-36 — A research plan is an artifact, and the cap is pre-allocated across topics

A brief that exists only in the transcript leaves nothing in a run recording
what a worker was asked, what it was allowed to spend, or what was left out.
`save-research-plan` writes `workers/research-plan-<NNN>.json`: the run, the day,
the span, the cap with its reason, and one topic per purpose carrying the
worker that owns it, its depth, its retrieval quota, the claims it is to
settle, and its candidate list. The planner distributes and the worker
researches — the boundary `rank-candidates` draws between ranking and
selecting — and the call retrieves nothing.

**A candidate is given as an OSM reference and named from discovery.** Its
name, categories and position are read from the discovery pass the call read,
and a value the caller states in those fields is replaced. A reference the run
never discovered is refused rather than stored: nothing in the run holds it, so
it is a fabrication or a transcription fault, and both are worse in a plan than
in a refusal.

**This is what makes A-17 enforceable.** The cap is a figure across all
workers, and two workers in flight cannot read a shared counter, so
pre-allocation is the only form it can take: the quotas are checked to sum
within the cap, and a distribution over it is refused. The sum against the cap
is reported either way, because a cap that binds nothing in a run has to say so
rather than be read as a limit that held.

**The second check's key is `(osm_type, osm_id, claim)`, not the place.** One
object can legitimately match two categories, and a node that is both `food`
and `attraction` raises two different questions — is it worth the detour, and
is it still open for resupply. Two topics settling *different* claims about one
place is the normal case, and the merge in the plan is what joins them. What is
refused is two topics buying the *same* claim about the same place, the one
form that wastes a quota and the one form that can produce two answers nothing
adjudicates. Both sides are recorded data — the ids and the claim lists are in
the artifact — so the check needs no list of exceptions, which is the test D-28
sets.

**The cap and the quotas are the code's figures, not the planner's** (A-17):
a planner typing them into every plan states a figure nothing measured (D-04).
They are keyed on the *worker*, because that is the identity the plan already
requires to be distinct across topics, and `retrieval_cap` and
`retrieval_quota` are optional in the document: `save-research-plan` fills what
the plan leaves out and reports which figure came from where. A figure the plan
does state is kept and reported as an override, so raising a budget stays
visible in the artifact rather than becoming indistinguishable from the
default. A topic whose worker the budget has no quota for is **refused and not
allocated zero**: a quota of zero is a topic permitted to spend nothing, which
is a different plan from one whose budget forgot it.

**And a second named budget, `test`, is what makes the step developable.**
Lowering the figures for a development run meant editing prose a model may or
may not follow, in two documents; the test budget lowers the cap and every
quota together, and the plan records which budget it
was planned on, so a run planned on the test figures is never read as a run
planned on A-17's.
The test figures are not a measurement of anything and say so at the constant.

Two topics must also be distinguishable in the run: distinct names, and
distinct workers, since `save-worker-result` derives a result's path from the
worker's own name. A candidate whose position falls outside the span the plan
states is a warning rather than a refusal — the position came from discovery
and the span is the figure a planner typed, so the span is the one in doubt.

Split on 2026-12-07 into this entry and D-36a.

### D-36a — A result reports its spend, and the tool its time

Split from D-36 (2026-12-07).

**And what it makes checkable afterwards.** A result reports
`retrievals_spent`, counted as the retrievals happen rather than derived from
`len(sources)`: a retrieval that produced nothing usable lands in
`failed_research` and not as a `Source`, so the subtraction would
undercount the spend. `save-worker-result` reports that figure against the
quota its topic stated, and `merge-research` reports the run's total against the
cap. All three are warnings rather than refusals, deliberately: the retrievals
are already spent by the time a result exists, so refusing to save it would
lose the only record of what it cost, and A-17 is enforced where it can be — on
the distribution, before anything is spent. A spend not reported is unknown and
not zero, and it leaves the run's own cost unknown with it. Reaching the cap is
reported as the declared limit D-29 requires it to be.

**Two figures, and only one of them bounded.** `save-worker-result` returns
`data.cost`: `retrievals_spent`, the worker's own count, and
`elapsed_since_plan_s`, the gap between the run's research plan and the result,
computed from two timestamps the run already holds. The duration is the tool's
and never the worker's — a research worker's tools are `Read`, `Write`,
`Edit`, `WebSearch` and `WebFetch`, none of them a clock, and asking for the figure
would ask it to invent one (D-04) — so the field is left out of the schema a
worker writes against, and a value a worker writes is replaced. It bounds the
worker's own time from above: it covers the briefs and any worker running
beside this one. Rejected: a dispatcher-measured `runtime_s` and a `tokens`
field — a recorded run's two durations agreed within 3 s, and nothing could
fill `tokens`. Only retrievals are capped (A-17); the time is collected to be
read, because research was 31% of one run's wall time and no artifact in that
run said so.

### D-37 — A candidate carries its OSM identity, and results merge on it

Joined back to the discovery pass by name string, a worker's finding turns an
ASCII-folded spelling into a fault rather than a typo -- `Katedra sw.` in a
recorded run -- and lets two workers research one place twice with nothing
noticing.

`Candidate` therefore carries `osm_type` and `osm_id`, given together or not at
all. **Null is the documented way to say the discovery pass did not have this
place**, and such a candidate comes back with `at_km` null and its position
unestablished — a deliberate path, since a worker may find something discovery
never positioned. `save-worker-result` refuses the two forms that are not that
path: a reference this run never discovered, which is a fabrication or a
transcription fault, and a position without a reference it could have come
from, which is a figure the run never measured (D-04 applied to a position).
A result naming discovered places when the places artifact cannot be read is
refused too: an unchecked reference is not a reference.

`merge-research` joins the results. **One candidate per `(osm_type, osm_id)`**,
carrying the sources of every finding about it, its name, categories and
position taken from the discovery pass the response names rather than from
either worker, and
each worker's finding kept attributable to the claims its topic was given in
the research plan (D-36). Two workers settling different claims about one place
is the normal case and merges into one candidate citing both; the claim-level
disjointness D-36 enforces is what keeps two findings inside it from
contradicting each other.

What this buys beyond the merge: **a worker's spelling can no longer reach the
plan at all.** A stop's name comes from the merged candidate, which is the
discovered place's label — the OSM `name`, or the matched tag's
value for an unnamed one — so the fold-and-retype class of fault stops being
something to check and becomes something that cannot happen. The worker's own
wording is kept on the finding as `name_as_returned`, which is a record and
never a name. A status per claim on the merged candidate is D-76's.

### D-41 — A citation resolves in the result or in the run's own discovery register

`save-worker-result` resolves a cited source id against the result's own
sources **and** against the register the run's discovery pass wrote, resolved
by the run rather than by a filename. A record it finds
there is copied into the saved result verbatim, with
`worker_citation_resolved_from_the_run` (info) naming the ids, so the stored
artifact is self-contained while the worker was not asked to retype a register
it was handed a pointer to. An id that resolves in neither is refused exactly
as before: the rule widens where a citation may resolve, never whether it has
to (D-17).

**A place is named by its article's title where the prefetch reached it by
the place's own tag** (owner, 2026-12-05, slice 9b task 20). `merge-research`
names such a candidate by the article's title (`name_from: prefetch`),
discovery's name kept in `osm_name`, and `resolve-stops` calls a stop on it so
(`save-stop-candidates` and `settle-stop` alike): «Pałac w Krzyżowej» where
OpenStreetMap says «Pałac», as another place in Krzyżowa does. The title is a
string code fetched, not a worker's, so the objection to a worker's spelling
does not hold; a geosearched page answers nothing (D-80), so a linkless place
keeps its OpenStreetMap name, as does a place no research merged. The
worker's own name for a candidate it returns is kept as `name_as_returned`
and never names a stop.

A worker's own record of the same id wins and is never overwritten. Its
`status` is a statement about its own research — `conflicting` where the mapped
value lost to the operator — and replacing it with the register's `used` would
destroy the one thing the worker established about it. Nothing is rewritten in
that register either; this step reads it (D-22).

Reason: procedure §5 requires a brief to hand a discovered opening time over
*carrying the discovery query's source id*, so the worker does not spend a
retrieval rediscovering it, and D-17 requires a result's citations to resolve.
Nothing said which the worker satisfies. In a recorded run the sights result was
refused on its first submission — `worker_source_ids_resolve` — and the worker
amended its own result to get past it, which is a worker editing provenance to
satisfy a tool: the fault class this decision removes.

**Rejected, and recorded so it is not re-proposed:** requiring the worker to
carry the discovery query as a `Source` of its own. It keeps `WorkerResult`
self-contained by construction, which is the one real argument for it, but it
asks a worker to restate a record the run already holds and the brief just
handed it — provenance retyped is provenance that can diverge, and a worker
transcribing a title, a tier and a licence note is doing the work this project
spent a tag budget on not repeating (L-08). Copying the record at the boundary
gets the self-containment without the retyping. A worker that *chooses* to
carry it is still right to, which is why its own record wins.

### D-64 — A run's research is one budget and one register, across its research plans

A run may write more than one research plan — a second pass after the rider
asks for something §5 did not cover — and research is still one thing:

- **The cap is the run's.** `save-research-plan` fills a later plan's
  `retrieval_cap` with what the run's earlier plans left of the budget's, and
  cuts a quota it fills to what the topics before it left
  (`research_quota_cut_to_cap`, warning). A topic left nothing is
  `research_cap_exhausted` and the plan is refused: a quota of zero is a topic
  that may spend nothing. A figure the plan states is still kept, as an
  override.
- **`merge-research` reads every plan.** A result is joined to the topic it
  answered by its worker and, where that worker owns topics in several plans,
  by the topic whose candidates hold every place it returned; ambiguous is no
  topic, reported, never a guess. The spend is checked against the first
  plan's cap, which is the run's.
- **A stop cites what research established about its place.** `adjust-variant`
  reads the newest merge's source ids per OSM reference, and a rule-placed or
  decided stop that takes a researched place adds them to its `source_ids`, so
  `claims_verified_or_leads` can see an `official` source on it. `save-plan`
  does the same for a selection nothing adjusted, joining on the place the
  stop took and moving nothing; `worker_findings_reach_the_plan` warns on a
  stop at a researched place that cites none of it. The ids are those of the
  claims answered about the place, never a `not_found` one's or one cited only
  beside the claims: a source that settled nothing about a place is no
  evidence about it, and a recorded run's trading-Sunday calendar, cited on a
  restaurant whose hours were not found, "verified" it for the day. Two
  recorded runs that adjusted nothing saved every researched stop citing
  discovery alone.

- **The workers' contract is in the run.** `save-research-plan` writes the
  `WorkerResult` schema once to `workers/contract/worker-result.schema.json`
  and returns its path; the brief names it. A worker has no shell to run
  `schema`, and reading `models.py` for three models cost 90 KB.

Reason: a recorded run wrote a second plan for the Świdnica
visit. It got a fresh test cap and the run spent 11 of 10; the merge read only
the newest plan and reported the first plan's services worker as owning no
topic; and the fortress the first pass verified from the operator's pages
cited only the discovery query, so the plan read it as a lead.

Rejected: merging only the newest plan's results, which drops what the first
pass established.

### D-67 — Before research, the rider hears what it would spend on, and narrows and adds to it

After §4 and before `save-research-plan`, the agent shows the rider the
selection it would research, from the tools' output rather than its own
composition (procedure §4.1, the funnel's research question): the counts per category the
ranking left (D-78), the ranked names with the prefetch's first line labelled
*Wikipedia* (D-80), the claims each would settle and each claim's lead; for
the services, each day's `supplies_gap` reading and the stretch view beside the
rider's `resupply_every`, and the rider's own services, the meal and the sole backups the ranking put first (D-88).
It asks what to leave out and what to add. **An addition** is a new request
version naming the place, and the plan carries it as `selected_by: rider` — in
the first research plan, not a second pass. **A declined place** is
`preferences.declined_places` in a new request version with the rider's words
(D-42, D-81), and `save-research-plan` refuses a plan carrying one
(`research_plan_declined_place`). `rank-candidates` cuts it under its own
reason (`declined`), read from the request the selection was proposed from,
so it takes no rank and a departure is counted from the order without it: a
re-rank after a decline had listed three declined sights again, and the
places taken after them read as departures (owner, 2026-11-30). **The decline holds for the whole plan**
(a declined viewpoint had still been a break): stop placement never takes a declined
place, `resolve-stops` refuses a stop line naming one
(`stop_line_names_declined_place`), since the rider has asked for the stop and
against the place and only they can say which holds, and `validate-plan` fails
a stop holding one (`stops_avoid_declined_places`). A declined kind is the rider's words in
`interests`. A rider who keeps the selection, and any reason given, is a note.

**An addition reaches placement** (owner, 2026-12-03, with no new request field).
Its one link to a stop was a rule-placed break's window and the `researched`
term; now the weight's `priority` term also counts a place the rider named,
`selected_by: rider` in the run's newest research plan of each day, read where
placement reads the merged research (`adjust-variant`, `query-break`). Where
research settled the visit and no stop of the day takes the pick, the
`research_pick` reading carries it to the rider with what a stop there would cost,
priced by code: the detour at the trip's pace and the `visit_minutes` a worker
confirmed (unknown otherwise, never a default). `fit-stops` and `adjust-variant`
return it with the day's readings, so the message that carries the fill proposal
(§5, D-68) asks it: code finds the gap, the rider decides whether to stop. An
addition is still not a stop line, which would commit a stop and its minutes
before research, where the rider may only want to know. A weight orders and
never admits (D-87), so a pick outside every window needs the rider's yes, a
request line.

That the question was asked is the agent's judgement; no check reads it. The
run shows it in the request versions or the note.

Reason: an early run spent 4 of 12 retrievals on the Świdnica tower and dropped it
once research came back, while three free outdoor candidates matching the
rider's interest in viewpoints got none. The general question alone would not
have caught it — the rider likes viewpoints — and the named heavy spend does.

Rejected: the agent's own prose as what is shown (nothing checks it); the
topic's claims once per topic (they tell no candidate from another); a
category counterpart to `interest_categories` (too broad — the tower is a kind
the rider likes); recording a decline as a note alone (no later step reads it),
as the research plan's omission alone (it does not say why, and the place stays
in the places pass for a break to land on), or in `locked_decisions`
(`resolve-stops` reads those lines as stops, so "skip the tower" would resolve
to the tower).

### D-70 — A topic with no candidates is recorded, not delegated

`save-research-plan` writes a `WorkerResult` itself for each topic the plan
gives no candidates, at the path a worker's would take
(`workers/worker-result-<worker>-<NNN>.json`), and names them in the response's
`not_delegated`. The result spends 0, carries `delegated: false` — a field
left out of the worker's contract — and in `budget_note` the planner's reason
from the plan's `notes` beside each category's longest gap and what covers it,
read from the discovery pass. `save-worker-result` refuses a result claiming
`delegated: false` (`worker_result_claims_not_delegated`): only the tool
writes one. Procedure §5's "both briefs in one step" holds for the topics with
candidates.

Reason: a recorded run's second pass delegated a services brief with no
candidates; the worker spent about 20k tokens and no retrieval to return the
verdict the planner had written into the brief. The outcome still has to be in
the run, attributable to its topic, and distinguishable from a worker that
looked and found nothing (§5, *Done when*).

Rejected: the coordinator writing the result through `save-worker-result`
(figures retyped by hand, and indistinguishable from a worker's); skipping the
topic with no result (a topic with nothing on record reads as one never
considered).

### D-71 — Each day's newest research plan is answered in full before research is used

`save-worker-result` stamps each result with the version of the research plan
it was saved against (`research_plan_version`, left out of the worker's
contract; `save-research-plan` stamps its not-delegated results, D-70).
`merge-research` refuses, writing nothing, where a topic of the newest
research plan of any day has no saved result stamped with that plan's version
(`research_topic_unanswered`). A plan superseded by a later plan of its day is
owed nothing. `validate-plan --run` fails its `research_answered` check by the
same rule, naming each such topic; without `--run` the check is unverifiable.
The fail is a verdict and no new gate: `complete` still needs one
`validate-plan` at exit 0 (D-06b). Results of every plan are still merged together
(D-64): a later pass extends what earlier passes established. `adjust-variant`
refuses where the run holds a research plan and its newest merge was made for
an earlier one, or none was made (`research_not_merged`). A topic a worker
found nothing for is answered by an empty result naming why, so the refusal
never traps a run. **Unanswered is no saved result, never a fact not found:**
a result whose every claim is `not_found`, an empty result and a topic not
delegated (D-70) each answer a topic, and no claim's status is read for it.

Reason: in a recorded run's second pass `save-worker-result` refused the sights result,
and `merge-research` and `adjust-variant`, chained on the same shell line, ran
on pass 1's sights result instead; nothing reported the gap. A rule in the
skill alone is not a check. And less evidence gave a cleaner verdict: a run's
inputs without its worker results passed 19 of 20 checks, against 18 with
the research, so `validate-plan` reads the same rule. One newest plan per day
serves a multi-day run, where each day has its own research plan; the newest
of the run alone would leave every earlier day unchecked.

Rejected: a warning (it exits 0, so a chained line continues); failing a
topic whose claims are all `not_found` (in the 14 recorded results that hold
claim statuses, 119 of 206 claims are `not_found`, and 13 of the results hold
one: what is unavailable would fail, and the run could not mend it); every
plan rather than each day's newest (a plan superseded unanswered would fail);
matching a
result to the newest plan by its worker and places (a pass-1 result whose
places overlap pass 2's candidates would pass for its answer); requiring every
candidate to be researched or named in `failed_research` (a worker may stop at
its quota, and a skipped candidate is already reported there).

### D-76 — A claim is from a fixed vocabulary and carries one of six statuses

A research topic's claims are drawn from `identity`, `access`, `visit_forms`,
`hours`, `visit_minutes` and `water_available`, replacing free text.
Each claim has the funnel step that asks it (the prefetch's
shallow confirm for `identity`, research for the rest; D-78). The prefetch
settles `identity` `confirmed` where a Wikipedia summary was reached by the
place's own `wikipedia` or `wikidata` tag (D-80); otherwise the worker does and its bar: the source tiers a `confirmed`
status may rest on — `official` only for `access`, `hours` and
`water_available` (D-29). A worker's candidate and a merged candidate carry
`claims`, one `ClaimFinding` per claim answered: a status, the sources it
rests on, and a value shaped by the claim (minutes, a list of forms, one line).

- **Statuses**: `lead`, `confirmed`, `contradicted`, `not_found`,
  `not_applicable` (no hours apply: a park, a ruin seen from the road). Any but
  `not_found` cites a source; `lead` and `confirmed` state a value. `unasked`
  is never written: it is what a claim no finding answered reads as
  (`MergedCandidate.status`). A closure is `contradicted` on `identity` or
  `access`, and a lead until an official source settles it (D-40).
- **The merge never picks.** `not_found` gives way to
  any other status; findings agreeing on a value are one claim, `confirmed`
  where one confirmed it; any other difference in status or value is
  `contradicted`, with no value, every finding kept and the newest plan's
  first. `merge-research` reports, per claim, how many candidates stand at
  each status (`data.claims`), and every contradicted claim
  (`merged_claim_contradicted`, a warning).
- **`save-worker-result` reports**, as warnings, a claim the brief or topic
  did not ask for and an asked claim a returned candidate leaves out where
  nothing accounts for it (`worker_claim_not_asked`, `worker_claim_unreported`),
  and **saves a `confirmed` claim citing no source its bar admits as a `lead`**
  (`worker_claim_below_bar`, D-96; amended 2026-12-05, slice 9b): kept
  `confirmed`, the merge carried it and a later brief never asked it again,
  validation making it a lead only at the plan.
- A visit's cost is the `visit_minutes` claim, never a field of its own.

Reason: one boolean, or one figure per field, could not say "identity:
confirmed, hours: unknown", the state nearly every candidate is in after a
shallow pass, nor *no hours apply*, which the sights worker's runs kept
meeting. Free-text claims were
compared by folding and checked by nothing else.

Rejected: a merge that keeps the stronger status (it picks); `unasked` as a
status a worker may write (it is the absence of an answer, not one). A
confirmed claim below its bar kept as written, with a warning (the worker's
words as the record), was the rule until 2026-12-05: the raw file is that
record (D-96), and the saved status is what the merge and the next brief read.

### D-77 — Every candidate gets one retrieval before any gets a second, and none more than its cap

A research topic's quota is spread inside it: every candidate gets at least
one retrieval (the floor), every candidate's one is spent before any
candidate's second (breadth first), and no candidate takes more than the
topic's `candidate_cap`, X. `save-research-plan` fills X as it fills the
quotas, `max(2, 2 × ceil(quota / candidates))`, with `candidate_cap_reason`; a
cap the plan states itself is an override and needs its reason
(`research_candidate_cap_unexplained`). A topic listing more candidates than
its quota cannot meet the floor and is refused
(`research_candidates_over_quota`), so ranking and cutting the list comes
before the deep pass.

The spend is attributed per candidate. A worker's `Source` and each
`failed_research` entry name the candidates they served in `candidate_refs`,
and a retrieval serving two counts for both; the figure is derived from those
records, leaving out what was carried in from
the discovery register (D-41). A candidate left at zero says why in
`not_researched`: `quota_spent` or `nothing_searchable`. A ref naming no
candidate of the topic or the result is refused
(`worker_candidate_ref_unknown`).

`save-worker-result` reports, as warnings since the retrievals are spent,
a planned candidate at zero with no reason (`worker_candidate_below_floor`), one
over its cap (`worker_candidate_over_cap`), and a second retrieval while a
candidate still owed its one had none (`worker_not_breadth_first`, from the
counts only: a worker has no clock, so `Source.retrieved_at` orders nothing,
slice 9b item 4).

**The order is handed over, not left to the worker, in rounds of claims**
(owner, 2026-12-05, slice 9b task 15). A candidate's claims are listed
identity, access, hours, water_available, visit_minutes, visit_forms. The
brief lists the rider's candidates first, then the planner's in the plan's
order, and carries `order`: turns `"<ref> <claim>"`, round *k* holding each
candidate's *k*-th open claim in that order — P1 with [identity, access] and
P2 with [access, hours, visit_minutes] give `P1 identity, P2 access, P1
access, P2 hours, P2 visit_minutes`. A turn is one retrieval; a claim an
earlier page already settled is skipped, and a page a search found is fetched
on the candidate's next turn. Quota left after the last round goes back over
the unsettled turns in the same order, up to the cap. Every candidate has a
turn in the first round: the prefetch only takes claims off a list and is
never a retrieval, so it neither meets the floor nor removes a candidate from
the first round (D-80). A rider's candidate left at zero, whatever its
`not_researched` reason, is `worker_rider_candidate_unresearched` (warning).
A recorded run: with the rule in the contract alone, both workers broke the
order, one went over its cap, and the rider's meal shop got nothing while a
ranked supermarket got three. Still warnings, for the reason above.

Reason: D-36's quota bounds a topic and nothing inside it. In every run
measured, one place took the topic's budget and 2–6 candidates got none; one
spent 7 of 12 on the fortress, and the rider's two palaces then cost a second
pass of 11. X is a starting figure (owner, 2026-11-17). **Kept after two runs
on route 2** (2026-11-18): X
was 2 in both topics. The first run's services worker took 3 for one Dino;
the second run's workers kept every candidate at 2 or under. Revisit when a
topic's quota is well above its candidate count, where the formula first
gives more than 2.

Rejected: a cap alone (the first candidates still take the quota before the
last is reached); the cap as a sentence in the brief (nothing checks it); the
spend reported by the worker beside its records (it could disagree with
them); a singular `candidate_ref` (a page serving two candidates could count
for one).

Split on 2026-12-07 into this entry and D-77a.

### D-77a — A candidate stops where its premise fails, and an unwritten claim was never reached

Split from D-77 (2026-12-07).

**A candidate stops where its premise fails, and an unwritten claim was never
reached.** `save-worker-result` fills each claim a returned candidate of the
brief left unwritten: after an `access` that is `contradicted`, the claims
after it `not_applicable`, citing the `access` sources (no hours apply to a
closed place); after an `identity` that is `not_found`, a `not_researched`
entry per claim with `nothing_searchable`; any other, a `not_researched`
entry with its `claim` and `quota_spent` (`worker_claim_never_reached`,
info). `not_found` stays the worker's, where it looked: written by the tool it
would assert a search that never happened. Rejected: a new claim status
(`not_reached`), a value every reader of the vocabulary would handle; a
second research pass for `hours` (the rider waits twice); a rider's stop
followed to its cap before any other's first (an exception the rounds make
unnecessary); every candidate one retrieval with the prefetch counting for
its claim (the fortress's second less likely: 11 owed of quota 12 on route 1's
trial brief).

### D-78 — Code ranks a day's candidates by the rider's stops, priority, a starting point and spread, and the plan cites the ranking

`rank-candidates` is the cut and the order of the research funnel, per topic over
one day's span, and writes `places/ranking-v<N>.json` as a revision over the
discovery pass. The topics are the funnels:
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

- **The cut is on facts discovery holds**: unnamed (sights only — an
  unnamed shop stays and ranks below a named one). A cut place is kept in the
  ranking with its reason, counted per reason. A minor kind is not cut
  (owner, 2026-12-03): the pass holds one only where the rider asked (D-84). Its offset is no reason (D-86): the
  category radius is the one bound, and a place 1.6 km
  off is a visit's to weigh by its detour, not the ranking's to cut.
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
    can fetch and a worker can start from. `website` is not one: it lifted a
    restaurant in a listed building. A website stays among the brief's
    `starting_points` (D-79), which are what a worker opens; the band is what
    identifies a place. In each round the day is cut into one
    equal span per retrieval of the topic's budgeted quota, and the spans are
    filled round-robin by the key priority, a name, a world heritage site
    (`heritage=1`), then the nearer, so a
    span's only place no longer outranks a denser span's best unless both are of
    one band. This is an order by what research can start from, the test the
    cluster representative already used, not a summed score.

Reason: the plan's candidate list was one person's reading of hundreds of
places, and in every run measured the rider added the places research missed
at a second pass's cost. A tag score put the fortress 39th, so the ranking is
read and departed from, never trusted.

Rejected: ranking inside `find-places-along-route` (re-ranking would cost a
live query); a tag-prominence score (the order by a starting point is not one: it
is a band, not a sum; the order without it put the rider's fortress 100th, and
the starting point as a tie-break inside a span left a span's lone linkless
place at rank 2); dropping cut places from the document
(the pass-by list and a rider's interest both read them); a request field
restoring a minor kind (reversed 2026-12-03: D-84's request names them); density over every
place the corridor holds (off-track hills raised route 1's median to 9.5, made
a pass a cluster and left the fortress out at every factor).

Split on 2026-12-07 into this entry and D-78a, D-78b.

### D-78a — A cluster is one ranking entry, and a funnel of its own

Split from D-78 (2026-12-07).

  - *A cluster* is a run of consecutive 1 km bins each holding at least
    `CLUSTER_FACTOR` (3) times the day's median per occupied kilometre,
    **counted in reach** (cut by name or not), when the cut kept at least two
    of its places: one ranking entry with its span, its members and a
    representative, which carries its rank. The representative is the member the
    order puts first, by the same key (priority, starting point, name,
    `heritage=1`, the nearer): under an attraction priority a peak with a
    Wikidata tag no longer stands for a cluster of attractions, and Świdnica's
    Kościół Pokoju (UNESCO, 630 m off) stands for its cluster, where by distance
    it came 7th of 37 (owner, 2026-12-05). `heritage=2`, a regional register on
    dozens of a route's places, is not read. Which member is the most notable is
    otherwise not decided here (Wikidata sitelinks, page views: V2). The ranking reports the dense and near-miss bins with their
    counts, so the factor is fitted from it.

- **A cluster is a funnel of its own**, its members in the order's key. Tier
  1, the representative, is researched. Tier 2, the next `_SUMMARY_TIER_SIZE`
  (10, monitored) members carrying a `wikipedia` or `wikidata` tag, gets the
  prefetched summary and first line and no research. Tier 3, the rest, is the
  name alone, counted at §4.1 (`name_only`). A member the rider named is its
  own entry, in no tier. The rider may add a second member at §4.1, a request
  line taking a slot of the quota. Ten, not five: five cut Świdnica's tagged
  members after its fifth, Kościół Pokoju sixth before the `heritage=1` key,
  and ten costs 2 summaries more on route 1 and none on route 2. Rejected: two
  members researched by default (route 1's three clusters take three of the
  sights' 12 slots); ordering tier 2 by sitelinks or page views (a call, and a
  notability measure: V2); geosearching linkless members.

Reason: the cluster factor and the minor kinds were starting figures. **Kept
after two runs on route 2** (2026-11-18), unfitted, because two runs on one
route can fit nothing:

- *`CLUSTER_FACTOR`, 3.* Both runs gave Żmigród km 0–2, km 24–25 and
  km 56–57, the three centres expected. The km 24 cluster stood for its
  museum rather than its viewpoint, a choice of representative, not of factor.
- *The minor kinds.* 52 cut on route 2 (wayside crosses 15, shrines 15,
  artworks 14, memorials 8); neither rider asked for one. Moved into the
  pass, 2026-12-03 (D-84).

### D-78b — The sight picks carry an alternative, and the research plan reads the ranking

Split from D-78 (2026-12-07).

- **Each sight pick carries one alternative** (owner, 2026-12-05). The
  picks are the topic's first ranks, as many as its quota. A rider's stop has
  none: the rider chose it. Every other pick takes the next sight of its span
  by rank that is no pick and no other pick's alternative, so picks sharing a
  span get different ones; where the span runs out the pick has none, never
  one from a neighbouring span. A place the name rule (`name_rule`, D-80)
  matches to the pick within 300 m is the pick mapped as another object and is
  skipped: route 1's Fort Ostróg drew Fort "Ostróg", one fort at km 17.827.
  Services have none: their candidates are the triggers (D-88). Rejected: one
  alternative per span, shared by its picks; the planner choosing from
  `query-ranking --from-rank` (a judgement per pick, nothing checking it).

- `rank-candidates`' `top` and `query-ranking` carry beside each entry its
  `alternative`, and beside a representative its `summary_tier` and
  `name_only`; `query-ranking` adds each one's prefetched `first_line`.
- **The pass-by list** is the ranking's: unnamed viewpoints, peaks and passes
  in reach, at most five per day, spread over it (D-27).

`save-research-plan` refuses a plan when the run holds no ranking
(`research_plan_without_ranking`) or the newest ranks another day
(`research_ranking_other_day`), fills `ranking` and `ranking_version` and each
candidate's `rank` and `cluster`, and reports a planner's candidate taken from
outside the ranked order — cut, absorbed into a cluster, not held, or ahead of
one it skipped — without a `note` (`research_departure_unexplained`). A
rider's candidate is its own reason.

A candidate of either kind that
the ranking cut as `unnamed` is reported at `save-research-plan`
(`research_candidate_unsearchable`, a warning): it has nothing a worker can
search, so the report comes before the spend instead of after it, as
`worker_rider_candidate_unresearched`. A recorded run: the rider's two
unnamed viewpoints reached the sights brief and came back
`nothing_searchable`.

### D-79 — A worker's brief is derived from the research plan, stored, and carries no why

`save-research-plan` emits one brief per topic with candidates,
`workers/brief-<worker>-v<N>.json` through `write_revision`, with the plan,
the ranking, the prefetch and the merged candidates it read in
`derived_from`, and `research_plan_version` inside.
No schema of the brief is written: its fields are named plainly, and no
worker of six opened one (11-18, 11-20). Nothing edits a brief: a wrong one is fixed in the plan and emitted
again. The delegation names the worker and the brief's path.

Per candidate it carries the OSM reference (D-94), discovery's name, `at_km`,
`selected_by`, the discovery source ids, the tags in
two maps — `starting_points` (`website`, `wikipedia`, `wikidata`, opened
directly, D-19 not in play) and `leads` (every other tag, to confirm or
contradict, with the place's address and contact tags, which discovery keeps
apart from its tags so neither the ranking nor `query-places` carries them,
and `near`, the nearest settlement node in a straight line with its distance:
a search term, not membership, D-83; slice 9b item 8) — a cluster's id and
span, the plan's own prefetch's pages, and
**only its own claims the run's merged research has not yet `confirmed` or
found `not_applicable`, nor the plan's prefetch settled** (`identity` from the
place's own tag, D-80; the page names the claim it `answered`), in D-77's
order; a candidate with none left is out of the brief and named in `settled`.

**A candidate carries its own claims** (owner, 2026-12-05, slice 9b task 14).
The planner lists each candidate's `claims` in the research plan, a subset of
its topic's, the topic's list being the default; `save-research-plan` fills
the default, puts the list in D-77's order and refuses a claim the topic does
not settle (`research_candidate_claims_outside_topic`). §4.1 shows the rider
what research would settle about each place, so the rider narrows it there: a
look from the road carries `identity` alone, which its tag-reached summary
answers, so it takes no quota. **No free line**: the planner's `note` stays in
the plan as its record and does not reach the brief — its scope is the
claims, a stop's arrival is code's (D-39, `hours.py` reads a place's hours at
it after research), and whether a visit fits the stop's minutes is the
coordinator's (D-60). **No members**: the worker answers what a centre offers
from the representative's page; tier 2 is the rider's at §4.1 (D-78). On route
1 the members were 20% of the sights brief and 2 of 7 trial results named one.
Rejected: claims derived by code from the stop (the rider's stop preferences
are free text, D-62); a fixed rule from the stop's length; `question` kept, or
one free line beside the claims; the stop's minutes and arrival in the brief
(nothing the worker settles depends on them). The brief also carries
the ride date, never a passing time, the quota, the floor, the cap, the
contract, an output path beside the run, and whether the prefetch was used.

It carries no rider text and none of the plan's `notes`: the rider's
preferences reach the worker as each candidate's claims, which retires
D-18's question of where the rider's words end inside a brief.

Reason: every brief so far was prose retyped from the plan, so a result that
looked wrong could not be traced to what the worker was asked. Everything a brief needs is in the
run, so a derived one cannot restate a name wrongly or mislabel a lead.

Rejected: an authored brief checked after the fact (two copies of one
selection); the rider's quotes in the brief (the worker is the simpler model
and needs only the task); passing times (whether the rider passes inside the
hours is §6's reading).

Split on 2026-12-07 into this entry and D-79a.

### D-79a — The brief's example result and website text, and what save-worker-result reads from the brief

Split from D-79 (2026-12-07).

The brief's candidates are in spending order with `order` (D-77), and a prefetched website's entry
names its readable `text` (D-80). A website the prefetch read no text from (a
page drawn by script, as a Facebook page is) is left out of the brief, its
address still a starting point, so the worker may fetch it: carried, it would
bar that fetch and give a description with no links. Its description, where
it has one, is kept among the candidate's leads as `website_description`
(D-79): a page of this kind often states its address there, which the map may
not hold. The text is kept because
a worker follows its links: on slice 9b's sets 4 and 5 (2026-12-07), Kościół
Pokoju's homepage text led each worker to its visiting page and `access`,
`hours` and `visit_minutes` confirmed, 3 of 3, where its address alone,
fetched with WebFetch, gave an answer with no links and no claim confirmed,
for the same one retrieval (owner, 2026-12-07). Beside the result's schema,
`save-research-plan` writes `workers/contract/worker-result.example.json`, a
valid `WorkerResult` built from the models (`brief.example_result`) showing
every field a worker writes. The worker copies its shape and opens the schema
only for a field it lacks. In a recorded run each worker read the 16.6 KB schema
before any search, and composing the result was the costliest turn (33k of the
sights worker's 56k output tokens).
**The example names no real place.** Its places are placeholders: an
`Example` name, an id below 100, an `example.org` page. Drawn from route 2's
run, its "Krzyż Pokutny Siedlec" was searched by a sights worker on route 2. A
test holds it to no word of a tracked example route's name. **And the brief
names it**, as `example`, ahead of `contract`, the schema, the place for a
field the example does not show.

`save-worker-result` reads the worker's brief for the newest plan: it stamps
`WorkerResult.brief` and refuses a result naming another
(`worker_brief_mismatch`); saves a claim the brief did not ask of that
candidate with a warning, bought outside the plan (`worker_claim_not_asked`;
two findings on one claim already merge to `contradicted` where they
disagree), and one the plan's prefetch settled, read from the page the brief
handed over, with `worker_claim_settled`, standing over the prefetch's in the
merge; flags a candidate the brief does not hold as an addition
(`worker_candidate_not_in_brief`); checks the floor against the brief's
candidates; resolves the brief's prefetched records as it does the discovery
register's (D-41); and measures `elapsed_since_plan_s` from the brief's
write.

### D-80 — The prefetch is code, bounded and monitored, outside A-17's cap

`prefetch-references` fetches the own references of what each topic's
research reads: the sights' first ranks, as many as the quota (the picks), and
the services' trigger entries (`rider`, `meal`, `sole_backup`; not the
`spread`); then, after every topic's picks so their ids hold, what §4.1 shows
beside the sights' picks (D-78): each pick's alternative, geosearched where
linkless, and each picked cluster's tier 2, its summary only. Per candidate: the Wikipedia REST summary by its `wikipedia` tag,
or by its `wikidata` tag's sitelink, and its `website`. It
saves each raw response under `workers/prefetch/`, a `Source` per fetch
(Wikipedia `crowd_sourced`, a website `unknown`, each naming its
`candidate_refs`), and `workers/prefetch-<NNN>.json` with what was fetched,
each fetch's first line, what failed, and the elapsed time. It asserts
nothing: the summary reaches the worker as a source the run holds, and the
claim stays the worker's (D-11). A prefetched page is no retrieval: it takes
the claim it answered off its candidate's list and nothing else, so it meets
no floor (D-77, amended 2026-12-05, slice 9b task 15), and the merge counts it
as no worker's spend.

Bounded as discovery is: one user agent, a 10 s timeout per fetch, the
pace below. The user agent names the project,
its version and a contact address, the project's own: Wikimedia counts a
client with no contact as unidentified, 10 requests a minute, and refused six
of one call's Wikipedia summaries with HTTP 429 for it (2026-12-05); with the
address, none. Not counted against A-17, which
bounds the agents' retrievals; monitored instead, the call in `events.jsonl`
and its fetches and time in the response. Switched off for comparison, the
briefs carry the same references as
`starting_points` only, and each records which way it went. The call may run
in the background while the rider is asked §4.1's question; the plan is saved
after it.

**`prefetch` is the second module that touches the network**, imported only
by `cli.prefetching` — shared by `prefetch-references` and
`save-research-plan`'s top-up, imported by no other group — and not through
`overpass` (`tests/repo/test_architecture.py`). What it fetches is what OpenStreetMap
holds, or a geosearch sent only a coordinate, so D-19 is not in play.

Reason: a recorded run spent 11 retrievals learning from Wikipedia
that two palaces are ruins, the claim a structured lookup makes for nothing.
A fetch by code is in the run — raw response, `Source`, a spend that is
counted rather than asserted — and testable offline.

Rejected: a limit of 20 ranked places across both topics (the shops'
websites filled 13–14 of 20 fetches; a figure nothing measured); a limit per
topic (the same); a cache across runs (D-06d); the 20 kept and a top-up beside
them (a second path); a failed fetch carried for the run (one bad moment loses
the page for the run); a re-order from a page's words (a judgement in code,
D-11); an MCP server (the run sees no call, no response and no source
until a hook records it; docs/plan/future/v3.md § *Wikipedia as a funnel
stage*); the worker's fetch counted against its quota (what the prefetch
exists to avoid); counting the prefetch against A-17 (the cap is the agents').

Split on 2026-12-07 into this entry and D-80a, D-80b, D-80c.

### D-80a — What the prefetch carries across a run, settles, and keeps as text

Split from D-80 (2026-12-07).

**A page is fetched once per run.** A call carries what the run's earlier
prefetches answered, by how the page was found and the reference as planned,
with its source id and retrieval time; its entry names the call it came from
(`carried_from`) and its source is copied into the record, so a brief reads
one record. A geosearch already made at a coordinate is judged again by the
name rule, no request. A failed fetch is not carried: the next call that
needs it tries it again, once (a failure is no evidence, and the servers'
are mostly transient). A re-rank with the same candidates makes no fetch. A
cache across runs is V2 (D-06d).

**`save-research-plan` tops up its candidates' pages.** Before writing the
briefs it fetches the references its candidates still lack — a rider's §4.1
addition, a candidate past the scope — geosearching a linkless sight as the
picks are, and carries the rest. It records the call as a prefetch always
(`research_plan` naming the plan), one with every page carried where nothing
is missing, and the briefs read that record. A failed fetch saves the plan
with `prefetch_failed`; `--no-prefetch` switches the top-up off too. Case:
route 1's rider stop, Twierdza Srebrna Góra, reached research with its
`wikipedia` tag unfetched.

**A summary reached by the place's own tag settles `identity`.** Its entry
says so (`answered: identity`): OpenStreetMap links this object to the
article, and the article exists — the tag and a fetch, no reading of the page
(D-11), at D-76's `crowd_sourced` bar. The brief drops `identity` for the
candidate (D-79), and the merge reads it as a finding of the prefetch's
citing the source, so a candidate settled by the prefetch alone has a merged
entry with no worker result; a worker's answer to it stands over it. A
geosearched page and a website answer nothing here: the name rule's match and
a chain's page stay the worker's to read. The candidate keeps its turns for
the claims left (D-77): a prefetched page is not its one retrieval.

**A chain's homepage gives way to the store.** A shop's `website` with no
path is not fetched where the store of local facts holds facts for its
`brand` in the country of its stretch (D-101); the record names it and why
(`homepages`). With no country, no store file or no facts for the brand it is
fetched, so a chain new to the store keeps its one source; a shop's own page
(`zabka.pl/…/sklep/…`) is always fetched. Route 2's six runs read the
store's fact from Dino's 800 KB homepage.

**A website is also kept as its readable text**, beside the raw response: the
page's visible text with its links, scripts and markup dropped, a table row on
one line, bounded in length. Nothing is extracted or
judged: what the page says about hours or access stays the worker's to read
and settle (D-11). The brief names the file per prefetched entry, the worker
path hook admits it, and reading it is no retrieval. In a recorded run the brief
carried only a website's first line (a name, a chain's slogan, or nothing),
so the services worker fetched again a page the run held. A website stays
tier `unknown`, and every URL is fetched once per run. The raw and the text are named for the fetch, as its source
id `prefetch-<call>-<fetch>` is: named after the first candidate it served, a
chain's page shared by every store read to the worker of another store as a
wrong mapping.

### D-80b — The prefetch's pace

Split from D-80 (2026-12-07).

**The pace** (`prefetch_pace`): every request to a Wikipedia or to Wikidata
draws on one budget, at most three in flight and 200 a minute (Wikimedia's
guidance, *Wikimedia APIs/Rate limits*: its limits are per client across its
sites, the three a best practice of unstated scope, read safely). Summaries
and Wikidata entities go without a fixed pause, geosearches one at a time 1 s
apart. Every other server is asked one request at a time, 1 s apart, beside
Wikimedia's. A refused Wikimedia request (a 429, a 503, the search service's
busy error) waits the server's `Retry-After` up to 15 s and is tried once
more; asking more, it is not retried and the fetch fails; with no header, 5 s
(owner, 2026-12-05: "server asking for 10s is still ok, but 30 is not worth
it"). A website is never retried. Source ids and entries follow the order the
fetches were planned in, not the order they finish, so a replay numbers
sources as the run did; with a transport given (a test, a replay) the
requests run in that order. The record holds per fetch its start, end and
refusals (`Retry-After`, the wait, a refusal over the ceiling marked), and
per call its time beside the sum of its fetches' (`fetch_time_s`); a line of
`run_stats.py` counts them per run. Measured before (0.44.1, with the
address): route 1 34.1 s a call, 10.6 s inside the fetches.

### D-80c — A linkless sight is geosearched, and matched by a name rule

Split from D-80 (2026-12-07).

**A linkless sight is geosearched.** A named sight with no `wikipedia` or
`wikidata` tag among the sights topic's first ranks, as many as its quota (12
on the default budget), is looked up by a Wikipedia `list=geosearch` at its
coordinate, 300 m, five articles, in the ranking's language. Only the
coordinate is sent, as Overpass is sent one, so D-19 is not in play. The
article taken is the nearest whose title shares a word of the place's name
(`prefetch.name_match`): words of a kind (pałac, zamek, kościół) and
qualifiers (stara, pw) do not count, and words match by stem (*Pieszyce* is
*Pieszycach*, so *Pałac Pieszyce* takes *Zamek w Pieszycach*). Where both the
name and the title say which place they are, those words must meet, so a
shared town is not enough. Where one says only where it is ("Pałac w Suchej
Wielkiej"), a shared word and a shared kind are enough; a palace and a castle
are one kind. A parish's article is never taken, nor a settlement's (one bare
word, or disambiguated as a gmina or a village). The accepted article's summary
is fetched and recorded as any Wikipedia summary, `crowd_sourced`, its entry
`found_by: geosearch` and its source's limitation saying OpenStreetMap names
no article for the place. It answers no claim, so the candidate keeps every
turn (D-77). It does not move the place's rank.

- *The reach is the sights' picks*, and a plan's linkless sight at the top-up;
  never a service. A shop's or a tap's nearest articles are villages and
  parishes.
- *A refused geosearch* (the search service's `cirrussearch-too-busy-error`, a
  429, a lost connection) is retried once, after the server's `Retry-After` up
  to 15 s and after 5 s without one, then recorded as a failed fetch
  (`prefetch_failed`); a server asking more than 15 s is not retried: the candidate stays without a page,
  unknown, not "no article". Two places at one coordinate share one search in a call.
- *Every geosearch is recorded whole* in `prefetch-<NNN>.json`'s
  `geosearches`: the coordinate and radius, every attempt with its status,
  the API's error code and its time, every article returned with its distance
  and the rule's verdict (`no_shared_word`, `parish`, `settlement`,
  `nearer_accepted`), and the outcome (`accepted`, `no_match`, `empty`,
  `failed`). The last response is saved under `workers/prefetch/`.
  `run_stats.py` counts them per run. The service's stability and the rule's
  accuracy can then be read afterwards with no new call.

Reason: a linkless candidate reached the worker with no page, and its name
search returned a village, the town and a railway line on Polish inflection.
A sweep of both example routes (2026-12-04) found the nearest article within
50 m right for three of seven, related for two and wrong for two (a viaduct
given its pass). The name rule took the three right ones and the fort's hill,
and rejected both wrong ones. About one call in five was refused at 4 s
between calls, so geosearch is accepted as intermediate: the record is what
its review reads.

Rejected: the nearest article within 50 m (a wrong page reaches the worker as
the place's own); one to three nearby articles as leads (past 50 m they were
villages and parishes); geosearch reaching as far as the limit's last pick
(on a route with few tagged places, shops' websites pushed it to rank 38 and
40 geosearches a call); every linkless sight (about 200 calls a run).

### D-91 — A research worker reads and writes an allow-list of paths

A hook on each research worker's definition (`.claude/hooks/worker-paths.py`)
narrows the Read, Write and Edit the definition grants to paths. A worker reads
its own brief, the contract the brief names and its example, the prefetched
pages' text (D-80), `research-worker.md`, `source-records.md` and the agent
definitions. It writes only at the `output_path` of one of its own briefs that
the run's manifest lists, in the run's inbox, which `save-worker-result`
brings in (D-17); it reads its result there too. Every path is anchored to the
project, after symlinks are resolved, and a run's file to a run that is
`in_progress`: the run is the nearest directory above the path holding a
manifest. Anything else is refused, with a reason addressed to the worker:
another worker's brief or result, an inbox path no brief names, a closed run,
and every run document the brief does not name. A fault of the hook's own
refuses the call (exit 2), since an exit 1 would let it through.

What it does not bind: the hook is given the tool call and the working
directory, never the brief the worker was launched with, so with two runs
open a worker of one may write at the path the other's brief names for the
same worker and plan version. Binding a worker to its run is V2's
(docs/plan/future/v2.md).

Reason: a worker that opened `places/places-*.json` (411 KB on route 2) or
another topic's result spent its context on what the brief had already cut,
and a field it needs that the brief lacks is a fault in the brief, which a
refusal shows. Enforced in the harness rather than in the package, because it
governs an agent's tools (AGENTS.md § Code boundaries).

Rejected: a deny-list of heavy documents (every new document would be readable
until named); trusting the worker definition's prose (nothing would fail); a
path pattern for the inbox (any file there would pass, where the brief names
the one asked for); refusing workers while more than one run is open (an
interrupted run would block every later run's workers).

### D-96 — A worker's raw result is never edited; a repair is the tool's, the coordinator's the fallback

**Routine repairs are `save-worker-result`'s** (owner, 2026-12-05, slice 9b
task 17). It reads the worker's file leniently, repairs what the run
determines, and saves the repaired result; the raw file stays as written, each
repair is an issue with its own code, and the saved result lists them in
`repairs`. Repaired: a candidate's `name` and `at_km` from the brief and
discovery, whatever the worker wrote (`worker_name_from_discovery`,
`worker_position_from_discovery`; its own name kept as `name_as_returned`, and
a worker's own find with no reference keeps the name it wrote), the
reference written in another form (`worker_reference_form_repaired`), a
control character inside a JSON string (`worker_result_control_character`), a
`kind` outside the list saved as `other` (`worker_kind_outside_list`), and a
`confirmed` claim on no source its bar admits (`worker_claim_below_bar`) or on
sources whose stated period excludes the brief's ride date
(`worker_claim_outside_ride_date`) saved as a `lead`, so a later brief asks it
again; a source stating no period leaves it `confirmed`, validation's
*untestable* verdict unchanged (D-29). The claims a returned candidate left
unwritten are filled as D-77 says. A source's `retrieved_at` written as a date
alone, as the contract asks (a worker has no clock, and the smoke run on 0.47.0
dated pages after the run had ended), is given the save's time, which no fetch
comes after: silently where the date is the brief's day, the save's or one
between, and as a repair otherwise (`worker_retrieved_at_outside_the_run`); a
time the worker wrote is kept (owner, 2026-12-07, slice 9b item 4). Nothing
reads order from it: the save's breadth check reads the counts (D-77). Not
built until a case: value-shape
repairs (`"45 min"`, a missing `tier`, a value over 300 characters).

**Refused, the coordinator's to repair**: a file not readable as JSON, a field
outside the model, a result naming another brief, a citation resolving nowhere
(the tool cannot tell a typo from an invention), a reference discovery never
found or a position without one. The coordinator writes a new file beside the
raw one in the run's inbox, `<worker>-plan-<v>-repair-<k>.json`, and saves
that through `save-worker-result`. The repair is the coordinator's judgement:
no check can tell an edited raw file from an untouched one, so this is a
procedure obligation, not a check. In the recorded runs 5 of 66 saves were
refused, and 4 of the 6 refusals counted with the smoke run's were repairable
from what the run holds: a `kind` outside the list three times, every `name`
missing once. Rejected: a candidate that looks invented dropped and the rest
saved (the case is unseen, and the coordinator is the fallback); an
unresolved citation removed with its claim made `not_found` (not a repair the
tool can justify).

Reason: in a recorded run the coordinator ran `sed -i` on the services
result before saving it, and nothing in the run said what the worker had
returned. With both files kept, what the coordinator changed is a diff.
