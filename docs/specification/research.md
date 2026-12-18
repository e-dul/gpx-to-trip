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
- `validate` warns when a `derived` record names no original, itself or one
  that does not resolve, or a non-derived record carries one: "summaries of
  one original are not independent confirmation" is checked, not only stated.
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
file is kept and listed in a closed run's manifest `artifacts`, with no document row,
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

L-08's measurements fall out of it: OpenStreetMap `opening_hours` is
`crowd_sourced`, a lead, as both misleading values were; a `website` tag
leading to the operator's page verifies; a blog restating the operator is
`derived` (D-12). The `applies_to` clause is the load-bearing part: an official
page stating summer hours does not verify a November ride, the Kościół Pokoju
case.

**What of this is now checked.** `validate-plan`'s
`claims_verified_or_leads` reads each researched stop's cited sources against
the day it is planned for, by the four clauses above. The status clause came
from a recorded run: an official page recorded `inconclusive`, «does not cover
2026-11-14», passed as verified, the date read as the period. A stop with no
such source rests on a lead and is reported so. A period stated for every year
(«November to March») is written as ISO month-days, `--11-01/--03-31`, and
tested as repeating, wrapping the year's end: a run reported the fortress's
«Nov–Mar» hours untestable (2026-12-07). Where an `applies_to` carries no date
the coverage is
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
separately.** "Every claim is verified or marked" can spend without bound:
each answer raises a question. So a run carries a hard cap on retrievals
(A-17), and **reaching it ends research rather than extending it.** The cap is
no target and says nothing about quality. Hitting it is recorded as a declared
limit on the plan, like any other unknown: the remaining leads stay leads,
named. A silent stop at a cap would assert a completeness the run did not
reach, D-04 applied to effort.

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

**The second check's key is `(osm_type, osm_id, claim)`, not the place.** A
node that is both `food` and `attraction` raises two questions, and two topics
settling different claims about one place is the normal case, joined at the
merge. What is refused is two topics buying the same claim about the same
place: it wastes a quota and can produce two answers nothing adjudicates. Both
sides are recorded data, so the check needs no list of exceptions (D-28).

**The cap and the quotas are the code's figures, not the planner's** (A-17,
D-04), keyed on the worker, the identity already distinct across topics.
`save-research-plan` fills what the plan leaves out and reports which figure
came from where; a figure the plan states is kept and reported as an override,
so a raised budget stays visible. A topic whose worker has no quota is
**refused, not allocated zero**: a quota of zero is a topic permitted to spend
nothing, a different plan from one whose budget forgot it.

**There is one budget, and nothing names it**: the plan's `retrieval_cap`,
`cap_reason` and quotas record the figures a run was planned on. Rejected: a
second, smaller budget for development runs chosen by a flag (no run chose it
after 2026-11-14).

Two topics must also be distinguishable in the run: distinct names, and
distinct workers, since `save-worker-result` derives a result's path from the
worker's own name. A candidate whose position falls outside the span the plan
states is a warning rather than a refusal — the position came from discovery
and the span is the figure a planner typed, so the span is the one in doubt.

### D-36a — A result reports its spend, and the tool its time

A result reports `retrievals_spent`, counted as the retrievals happen rather
than derived from its sources: a retrieval that produced nothing usable is no
`Source`. `save-worker-result` reports it against the topic's quota and
`merge-research` the run's total against the cap, as warnings: the retrievals
are spent by the time a result exists, so refusing it would lose the only
record of the cost, and A-17 is enforced where it can be, on the distribution.
A spend not reported is unknown, not zero. Reaching the cap is reported as the
declared limit D-29 requires.

**Two figures, and only one of them bounded.** Beside `retrievals_spent`,
`save-worker-result` returns `elapsed_since_plan_s`, from two timestamps the
run holds. The duration is the tool's and never the worker's: a worker has no
clock, and asking for the figure would ask it to invent one (D-04), so the
field is outside the worker's schema and a value written is replaced. It
bounds the worker's time from above: it covers the briefs and any worker
running beside this one. Rejected: a dispatcher-measured `runtime_s` and a `tokens`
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
the place's own tag** (owner, 2026-12-05). `merge-research`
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

Rejected: requiring the worker to carry the discovery query as a `Source` of
its own (self-contained, but provenance retyped is provenance that can
diverge, L-08; copying at the boundary gets the self-containment). A worker
that chooses to carry it is still right to, which is why its own record wins.

### D-64 — A day's research is one budget, a run's one register, across its research plans

A run may write more than one research plan — a second pass after the rider
asks for something §5 did not cover, or another day's (D-106) — and the plans are
read together:

- **The cap is the day's.** `save-research-plan` fills a later plan's
  `retrieval_cap` with what that day's earlier plans left of the budget's, and
  cuts a quota it fills to what the topics before it left
  (`research_quota_cut_to_cap`, warning). A topic left nothing is
  `research_cap_exhausted` and the plan is refused: a quota of zero is a topic
  that may spend nothing. A figure the plan states is still kept, as an
  override.
- **An earlier topic's quota counts once it may be spent**: not where a
  result records the topic as not delegated, nor where no result answered it
  and a later plan for the same day briefs its worker again, since a result
  for the replaced brief is refused (`worker_brief_mismatch`). Code sees no delegation, only
  those two traces. Two recorded runs saved a plan again before any worker
  ran and lost 17 of the cap's 40 with nothing spent (2026-11-20, -21). A
  worker still running when its brief is replaced spends what nothing
  counts: a known limit, met in no recorded run, where every second plan was
  saved before its workers ran or after their results.
- **`merge-research` reads every plan.** A result is joined to the topic it
  answered by its worker and, where that worker owns topics in several plans,
  by the topic whose candidates hold every place it returned; ambiguous is no
  topic, reported, never a guess. Each day's spend is checked against its
  first plan's cap, which is the day's.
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

Reason for the day as the unit: with one cap for a two-day run, both days'
sights and services took 34 of the 40, day 2's next plan the other 6, and a
walk the rider asked for on day 1 was refused (2026-12-12). A single day is
the one-day case. Nothing is carried from one day to the next; the longest
trip can spend the cap once per day. Rejected: 40 for the trip (nothing left
by day 3); 40 × the days shared across the trip (nothing keeps day 1 from
taking day 3's); carry-over between days (a budget that moves, reported per
day).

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

After §4 and before each topic's `save-research-plan`, the agent shows the
rider the selection it would research for that topic, in §4.1's round for
it, from the tools' output rather than its own composition, as procedure
§4.1 lists it, and asks what to leave out and what
to add. **An addition** is a new request version naming the place, carried
as `selected_by: rider` in the first research plan, not a second pass. **A
declined place** is `preferences.declined_places` in a new request version
with the rider's words (D-42, D-81): `save-research-plan` refuses a plan
carrying one, and `rank-candidates` cuts it under its own reason, so it takes
no rank and a departure is counted from the order without it (a re-rank had
listed three declined sights again; owner, 2026-11-30). **The decline holds
for the whole plan** (a declined viewpoint had still been a break): placement
never takes one, `resolve-stops` refuses a stop line naming one, since only
the rider can say whether the stop or the decline holds, and `validate-plan`
fails a stop holding one. A declined kind is the rider's words in
`interests`. A rider who keeps the selection, and any reason given, is a note.

**An addition reaches placement** (owner, 2026-12-03, with no new request
field): the weight's `priority` term counts a place the rider named in the
day's research plans, by each worker's newest brief (D-71). Where research settled the visit and no stop of
the day takes the pick, the `research_pick` reading carries it to the rider
with its cost priced by code: the detour at the trip's pace and the
`visit_minutes` a worker confirmed (unknown otherwise, never a default). The
fill proposal (§5, D-68) asks it: code finds the gap, the rider decides. An
addition is not a stop line, which would commit a stop and its minutes before
research; a weight orders and never admits (D-87), so a pick outside every
window needs the rider's yes, a request line.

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
writes one. A topic the plan leaves out is not one with no candidates: it has
its own plan after its round (procedure §4.1, §5), and nothing is written for
it here.

Reason: a recorded run's second pass delegated a services brief with no
candidates; the worker spent about 20k tokens and no retrieval to return the
verdict the planner had written into the brief. The outcome still has to be in
the run, attributable to its topic, and distinguishable from a worker that
looked and found nothing (§5, *Done when*).

Rejected: the coordinator writing the result through `save-worker-result`
(figures retyped by hand, and indistinguishable from a worker's); skipping the
topic with no result (a topic with nothing on record reads as one never
considered).

### D-71 — Each worker's newest brief of a day is answered before its day uses research

*Amended (owner, 2026-12-15, slice 10's closing run): a plan is superseded
per worker, not per day. A later plan of the day for the other topic
supersedes nothing; research itself is never replaced, every result stays
merged (D-64). It read "a day's newest research plan", and with one topic
per plan, as the skill writes them, the services plan made the sights plan
of its day look superseded: a missing sights result would have gone
unreported, the rider's sights picks stopped counting for placement, and the
report said «research plan 3, since replaced by 4».*

`save-worker-result` stamps each result with the version of the research plan
it was saved against (`research_plan_version`, left out of the worker's
contract; `save-research-plan` stamps its not-delegated results, D-70).
A topic is owed an answer until a later plan of its day briefs the same
worker again; a topic owed with no saved result stamped with its plan's
version that answers it is unanswered, and its plan is *open*. A topic a later brief to its
worker superseded is owed nothing.

- **`merge-research` merges every saved result and names each open plan**
  (`open` in the store, `research_plan_open`, a warning): one day's research
  is never held for another day's (D-109). Results of every plan are merged
  together (D-64): a later pass extends what earlier passes established.
- **`adjust-variant` refuses** (`research_not_merged`) where a saved result
  is missing from the newest merge, whatever its day, since merging again
  always mends it; and where the draft adjusts a break of a day whose newest
  plan is open. A draft adjusting no break of that day reads nothing its
  research is still to give.
- **`validate-plan --run` fails `research_answered`** by the same rule,
  naming each unanswered topic; without `--run` the check is unverifiable.
  The fail is a verdict and no new gate: `complete` still needs one
  `validate-plan` at exit 0 (D-06b). It warns, naming the day, where a day
  with stops has no research plan at all (`never_researched`, 0.65.0): the
  ranking gives a day stops whether or not it was researched, and the
  report's empty Research column was all that showed it. A day the rider
  declined to research draws it too, and the report says so (owner,
  2026-12-15).

**Unanswered is no research, never a fact not found.** A result whose every
claim is `not_found`, an empty result of a worker that spent retrievals and a
topic not delegated (D-70) each answer a topic, and no claim's status is read
for it. A delegated result with no candidate, no source and `retrievals_spent`
0 or unknown answers nothing and reads as no saved result, for the day's
quota (D-64) too: a planner with no way to run its worker saved "no result
was returned" as that worker's result, and the plan passed every check
(owner, 2026-12-16). A run is not trapped: the worker is run again, or a new
plan records the topic as not delegated.

Reason: in a recorded run's second pass `save-worker-result` refused the sights result,
and `merge-research` and `adjust-variant`, chained on the same shell line, ran
on pass 1's sights result instead; nothing reported the gap. A rule in the
skill alone is not a check. And less evidence gave a cleaner verdict: a run's
inputs without its worker results passed 19 of 20 checks, against 18 with
the research, so `validate-plan` reads the same rule. One newest plan per day
serves a multi-day run, where each day has its own research plan; the newest
of the run alone would leave every earlier day unchecked. The merge names an
open plan rather than refusing (amended by D-109, 2026-12-14): with the days
worked in order, day 1's §6 runs while day 2's workers are out, and a refusal
held day 1 for day 2; the day an adjustment touches, and the plan's check,
still hold the open day.

Rejected: a warning alone (it exits 0, so a chained `adjust-variant` would
continue: it refuses instead); a merge refusing for an open plan (it held
every day for one); failing a
topic whose claims are all `not_found` (119 of 206 recorded claims are: what
is unavailable would fail, and the run could not mend it); every plan rather
than each day's newest (a superseded plan would fail); matching a result to
the newest plan by its worker and places (a pass-1 result overlapping pass 2's
candidates would pass for its answer); every candidate researched or named in
`failed_research` (a worker may stop at its quota).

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
- **A claim that holds on a date is merged per date** (D-109): `access`,
  `hours` and `water_available`, each "on the ride date". A finding carries
  the dates its brief asked (`on`, read by the merge from the brief, never
  the worker's), and the store holds these claims per date (`claims_on`),
  each merged as above from the findings for that date only; findings for
  different dates are never compared. `identity`, `visit_forms` and
  `visit_minutes` hold on any date and stay in `claims`. A finding whose
  brief named no date (a request with no start date) answers its dated claims
  for no date: they stay on the finding, unknown on every date
  (`merged_claim_undated`, a warning). A merge written before this rule
  files them in `claims` and does not read: `merge-research` run again
  re-reads its results and briefs.
- **`save-worker-result` reports**, as warnings, a claim the brief or topic
  did not ask for and an asked claim a returned candidate leaves out where
  nothing accounts for it (`worker_claim_not_asked`, `worker_claim_unreported`),
  and **saves a `confirmed` claim citing no source its bar admits as a `lead`**
  (D-96), so the merge and the next brief read it as one.
- A visit's cost is the `visit_minutes` claim, never a field of its own.

Reason: one boolean, or one figure per field, could not say "identity:
confirmed, hours: unknown", the state nearly every candidate is in after a
shallow pass, nor *no hours apply*, which the sights worker's runs kept
meeting. Free-text claims were
compared by folding and checked by nothing else.

Rejected: a merge that keeps the stronger status (it picks); `unasked` as a
status a worker may write (it is the absence of an answer, not one); a
confirmed claim below its bar kept as written, with a warning (the raw file is
the worker's record, D-96).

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
counts only: a worker has no clock, so `Source.retrieved_at` orders nothing).

**The order is handed over, not left to the worker, in rounds of claims**
(owner, 2026-12-05). A candidate's claims are listed identity, access, hours,
water_available, visit_minutes, visit_forms; the brief lists the rider's
candidates first, then the planner's, and carries `order`, round *k* holding
each candidate's *k*-th open claim. A turn is one retrieval; a claim an
earlier page settled is skipped. Quota left after the last round goes back
over the unsettled turns in the same order, up to the cap. The prefetch is no
retrieval, so every candidate still has a turn in the first round (D-80). A
rider's candidate left at zero is a warning whatever its reason. A recorded
run: with the rule in the contract alone, both workers broke the order and
the rider's meal shop got nothing while a ranked supermarket got three.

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

### D-77a — A candidate stops where its premise fails, and an unwritten claim was never reached

`save-worker-result` fills each claim a returned candidate of the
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
one day's span, and writes `places/ranking-day-<D>-v<N>.json` as a revision
over the discovery pass, one series per day: ranking one day never supersedes
another's. A day's span holds the places D-107 gives it: the area it ends in,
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

### D-78a — A cluster is one ranking entry, and a funnel of its own

  - *A cluster* is a run of consecutive 1 km bins each holding at least
    `CLUSTER_FACTOR` (3) times the day's median per occupied kilometre,
    **counted in reach** (cut by name or not), when the cut kept at least two
    of its places: one ranking entry with its span, its members and a
    representative, which carries its rank. The representative is the member the
    order puts first, by the same key (priority, starting point, name,
    `heritage=1`, the nearer): under an attraction priority a peak with a
    Wikidata tag no longer stands for a cluster of attractions, and Świdnica's
    Kościół Pokoju (UNESCO, 630 m off) stands for its cluster, where by distance
    it came 7th of 37 (owner, 2026-12-05). `heritage=2`, a regional register,
    is not read; notability otherwise is V2's (sitelinks, page views). The
    ranking reports the dense and near-miss bins, so the factor is fitted from
    it.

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

Reason: the cluster factor was a starting figure. **Kept after two runs on
route 2** (2026-11-18), unfitted, because two runs on one route can fit
nothing: `CLUSTER_FACTOR`, 3. Both runs gave Żmigród km 0–2, km 24–25 and
km 56–57, the three centres expected. The km 24 cluster stood for its museum
rather than its viewpoint, a choice of representative, not of factor.

### D-78b — The sight picks carry an alternative, and the research plan reads the ranking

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

- **The pass-by list** is the ranking's: unnamed viewpoints, peaks and passes
  in reach, at most five per day, spread over it (D-27).

`save-research-plan` reads the newest ranking of the plan's day, refuses the
plan when the run holds none, records each candidate's rank and cluster, and
reports a planner's candidate taken from outside the ranked order — cut,
absorbed into a cluster, not held, or ahead of one it skipped — without a
`note`. A rider's candidate is its own reason. A candidate the ranking cut as
unnamed is reported there too, before the spend: a worker has nothing to
search (the rider's two unnamed viewpoints came back `nothing_searchable`).

### D-79 — A worker's brief is derived from the research plan, stored, and carries no why

`save-research-plan` emits one brief per topic with candidates, naming in
`derived_from` the plan, the ranking, the prefetch and the merged candidates
it read. No schema of the brief is written: no worker of six opened one
(11-18, 11-20). Nothing edits a brief: a wrong one is fixed in the plan and
emitted again.

Per candidate it carries the OSM reference (D-94), discovery's name and
position, the tags in two maps — `starting_points` (`website`, `wikipedia`,
`wikidata`, opened directly) and `leads` (every other tag, the address and
contact tags, and `near`, the nearest settlement, a search term, D-83) — and
**only the claims of its own that neither the merged research has settled nor
the plan's prefetch** (D-80), in D-77's order; a candidate with none left is
out of the brief and named in `settled`.

**A candidate carries its own claims** (owner, 2026-12-05): a subset of its
topic's in the research plan, the topic's list the default, a claim the topic
does not settle refused. The rider narrows them at §4.1: a look from the road
carries `identity` alone, which its tag-reached summary answers, so it takes
no quota. **No free line**: the planner's `note` stays in the plan; a stop's
arrival is code's (D-39) and whether a visit fits its minutes the
coordinator's (D-60). **No members**: the worker answers what a centre offers
from the representative's page; tier 2 is the rider's at §4.1 (D-78). On
route 1 the members were 20% of the sights brief and 2 of 7 trial results
named one. The brief also carries the ride date, never a passing time, the
quota, floor and cap, the contract, the output path, and whether the prefetch
was used. It carries no rider text and none of the plan's `notes`: the
rider's preferences reach the worker as each candidate's claims.

Reason: every brief so far was prose retyped from the plan, so a result that
looked wrong could not be traced to what the worker was asked. Everything a brief needs is in the
run, so a derived one cannot restate a name wrongly or mislabel a lead.

Rejected: an authored brief checked after the fact (two copies of one
selection); the rider's quotes in the brief (the worker needs only the task);
passing times (§6's reading); claims derived by code from the stop (its
preferences are free text, D-62), or from the stop's length; a free line
beside the claims; the stop's minutes and arrival (nothing the worker settles
depends on them).

### D-79a — The brief's example result and website text, and what save-worker-result reads from the brief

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

`save-worker-result` reads the result against the brief it names, and the
plan that brief was written for, while the brief stands: until a later plan
for the same day briefs its worker again. A result naming a brief that no
longer stands is refused; one naming none is read against the worker's newest
brief. Checked against the newest plan instead, a smoke run's sights result,
delegated under plan 1 while the services were planned as plan 2, was refused
(`worker_brief_mismatch`); the planner saved the plan a third time and edited
the result to name the new brief, dropping a publisher (2026-12-11). Each
day's plan standing beside the next is the same rule (D-106). A claim the brief did
not ask, one the prefetch already settled (the worker's standing over it at
the merge) and a candidate the brief does not hold are saved with a warning;
the floor is checked against the brief's candidates, its prefetched records
resolve as the discovery register's do (D-41), and `elapsed_since_plan_s` runs
from the brief's write.

### D-80 — The prefetch is code, bounded and monitored, outside A-17's cap

`prefetch-references` fetches the own references of what each topic's
research reads: the sights' picks (its first ranks, as many as the quota) and
the services' trigger entries (`rider`, `meal`, `sole_backup`), then what
§4.1 shows beside the picks (D-78): each pick's alternative and each picked
cluster's tier 2, its summary only. Per candidate: the Wikipedia summary by
its `wikipedia` tag or its `wikidata` sitelink, and its `website`. Each raw
response is saved in the run with a `Source` per fetch (Wikipedia
`crowd_sourced`, a website `unknown`), and a record of what was fetched, each
first line, what failed and the time. It asserts nothing: the claim stays the
worker's (D-11). A prefetched page is no retrieval: it takes the claim it
answered off its candidate's list and nothing else, so it meets no floor
(D-77) and counts as no worker's spend.

Bounded as discovery is: one user agent, a 10 s timeout per fetch, the pace
below. The user agent names the project, its version and its contact
address: Wikimedia refused six of one call's summaries to a client with none
(2026-12-05), and none with it. Not counted against A-17, which bounds the
agents' retrievals; monitored instead, in the run's events and the response.
Switched off, the briefs carry the same references as `starting_points` only,
and record which way it went. It runs before §4.1's first round, whose
message shows the first lines it fetched; the plan is saved after it.

What it fetches is what OpenStreetMap holds, or a geosearch sent only a
coordinate, so D-19 is not in play.

Reason: a recorded run spent 11 retrievals learning from Wikipedia
that two palaces are ruins, the claim a structured lookup makes for nothing.
A fetch by code is in the run — raw response, `Source`, a spend that is
counted rather than asserted — and testable offline. Kept on a measurement
(2026-12-17, one smoke run each way on route 1): off, the sights worker spent
its 12 retrievals confirming what places are, 7 identities and no hours or
visit time; on, the same 12 settled hours on the ride date and a visit's
length. Off saved $0.22 of $2.52.

Rejected: a limit of 20 ranked places across both topics (the shops'
websites filled 13–14 of 20 fetches; a figure nothing measured); a limit per
topic (the same); a cache across runs (D-06d); the 20 kept and a top-up beside
them (a second path); a failed fetch carried for the run (one bad moment loses
the page for the run); a re-order from a page's words (a judgement in code,
D-11); an MCP server (the run sees no call, no response and no source
until a hook records it; docs/plan/future/v3.md § *Wikipedia as a funnel
stage*); the worker's fetch counted against its quota (what the prefetch
exists to avoid); counting the prefetch against A-17 (the cap is the agents').

### D-80a — What the prefetch carries across a run, settles, and keeps as text

**A page is fetched once per run.** A call carries what the run's earlier
prefetches answered, with its source copied into the record, so a brief reads
one record; a geosearch already made is judged again by the name rule, with
no request. A failed fetch is not carried: the next call that needs it tries
it again, once (a failure is no evidence, and mostly transient). A cache
across runs is V2 (D-06d).

**`save-research-plan` tops up its candidates' pages.** Before writing the
briefs it fetches what its candidates still lack — a rider's §4.1 addition, a
candidate past the picks — and carries the rest, always recorded as a
prefetch the briefs read. A failed fetch still saves the plan, with a
warning. Case: route 1's rider stop, Twierdza Srebrna Góra, reached research
with its `wikipedia` tag unfetched.

**A summary reached by the place's own tag settles `identity`**: OpenStreetMap
links this object to the article, and the article exists — the tag and a
fetch, no reading of the page (D-11), at D-76's `crowd_sourced` bar. The brief
drops the claim (D-79), and the merge reads it as the prefetch's finding, so a
candidate settled by the prefetch alone has a merged entry with no worker
result; a worker's answer stands over it. A geosearched page and a website
answer nothing here: the name rule's match and a chain's page stay the
worker's to read.

**A chain's homepage gives way to the store.** A shop's `website` with no
path is not fetched where the store of local facts holds facts for its
`brand` in the country of its stretch (D-101); the record names it and why
(`homepages`). With no country, no store file or no facts for the brand it is
fetched, so a chain new to the store keeps its one source; a shop's own page
(`zabka.pl/…/sklep/…`) is always fetched. Route 2's six runs read the
store's fact from Dino's 800 KB homepage.

**A website is also kept as its readable text**, beside the raw response:
its visible text without markup, bounded in length. Nothing is extracted or
judged: what the page says stays the worker's to read and settle (D-11). The
brief names the file, and reading it is no retrieval. In a recorded run the
brief carried only a website's first line, so the services worker fetched
again a page the run held. The files are named for the fetch, as its source
id is: named after the first candidate it served, a chain's page shared by
every store read to another store's worker as a wrong mapping.

### D-80b — The prefetch's pace

**The pace** (`prefetch.pace`): every request to a Wikipedia or to Wikidata
draws on one budget, at most three in flight and 200 a minute (Wikimedia's
guidance, *Wikimedia APIs/Rate limits*: its limits are per client across its
sites, the three a best practice of unstated scope, read safely). Summaries
and Wikidata entities go without a fixed pause, geosearches one at a time 1 s
apart. Every other server is asked one request at a time, 1 s apart, beside
Wikimedia's. A refused Wikimedia request (a 429, a 503, the search service's
busy error) waits the server's `Retry-After` up to 15 s and is tried once
more; asking more, it is not retried and the fetch fails; with no header, 5 s
(owner, 2026-12-05: "server asking for 10s is still ok, but 30 is not worth
it"). A website is never retried. Source ids follow the order the fetches were
planned in, not the order they finish, so a replay numbers sources as the run
did. Each fetch's times and refusals are recorded, so the pace is read from
the run.

### D-80c — A linkless sight is geosearched, and matched by a name rule

**A linkless sight is geosearched.** A named sight with no `wikipedia` or
`wikidata` tag among the sights' picks is looked up by a Wikipedia geosearch
at its coordinate, 300 m, five articles. Only the coordinate is sent, so D-19
is not in play. The article taken is the nearest whose title shares a word of
the place's name: words of a kind (pałac, zamek) and qualifiers do not count,
and words match by stem (*Pałac Pieszyce* takes *Zamek w Pieszycach*). Where
both name and title say which place they are, those words must meet, so a
shared town is not enough; where one says only where it is, a shared word
and a shared kind are enough. A parish's or a settlement's article is never
taken. The summary is recorded as any Wikipedia summary, `crowd_sourced`, its
source saying OpenStreetMap names no article for the place. It answers no
claim and does not move the place's rank.

- *The reach is the sights' picks*, and a plan's linkless sight at the top-up;
  never a service. A shop's or a tap's nearest articles are villages and
  parishes.
- *A refused geosearch* is retried as D-80b says, then recorded as a failed
  fetch (a lost connection too): the candidate stays without a page,
  unknown, not "no article".
- *Every geosearch is recorded whole*: each attempt, each article returned
  with the rule's verdict on it, and the outcome, so the service's stability
  and the rule's accuracy are read afterwards with no new call.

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
pages' text (D-80), each named in the brief by an absolute path as
`output_path` is, since a worker reads a relative path against the project; `research-worker.md`, `source-records.md` and the agent
definitions. It writes only at the `output_path` of one of its own briefs that
the run's manifest lists, in the run's inbox, which `save-worker-result`
brings in (D-17); it reads its result there too. Every path is anchored to the
project, after symlinks are resolved, and a run's file to a run that is
`in_progress`: the run is the nearest directory above the path holding a
manifest. Anything else is refused, with a reason addressed to the worker:
another worker's brief or result, an inbox path no brief names, a closed run,
and every run document the brief does not name. A fault of the hook's own
refuses the call (exit 2), since an exit 1 would let it through.

What it does not bind: the hook is never given the brief the worker was
launched with, so with two runs open a worker of one may write at the path
the other's brief names for the same worker and plan version. Binding a
worker to its run is V2's (docs/plan/future/v2.md).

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

**Routine repairs are `save-worker-result`'s** (owner, 2026-12-05).
It reads the worker's file leniently, repairs what the run determines, and
saves the repaired result; the raw file stays as written, each repair is an
issue of its own, listed in the result's `repairs`. Repaired: a candidate's
`name` and `at_km`, from the brief and discovery (the worker's name kept as
`name_as_returned`; a find with no reference keeps its own), a reference in
another form, a control character inside a string, a `kind` outside the list
(as `other`), and a `confirmed` claim on no source its bar admits, or on
sources whose stated period excludes the ride date, saved as a `lead` so a
later brief asks it again; a source stating no period leaves it `confirmed`
(D-29). The claims a returned candidate left
unwritten are filled as D-77 says. A source's `retrieved_at` written as a date
alone, as the contract asks (a worker has no clock, and the smoke run on 0.47.0
dated pages after the run had ended), is given the save's time, which no fetch
comes after: silently where the date is the brief's day, the save's or one
between, and as a repair otherwise (`worker_retrieved_at_outside_the_run`); a
time the worker wrote is kept (owner, 2026-12-07). Nothing
reads order from it: the save's breadth check reads the counts (D-77). Not
built until a case: value-shape
repairs (`"45 min"`, a missing `tier`, a value over 300 characters).

**Refused, the coordinator's to repair**: a file not readable as JSON, a field
outside the model, a line break in a one-line field (a claim's `value` or
`schedule`: folding it is a value-shape repair, above; owner, 2026-12-18), a
result naming another brief, a citation resolving nowhere
(the tool cannot tell a typo from an invention), a reference discovery never
found or a position without one. The coordinator writes a new file beside the
raw one in the run's inbox, `<worker>-plan-<v>-repair-<k>.json`, and saves
that through `save-worker-result`: a procedure obligation, since no check can
tell an edited raw file from an untouched one. In the recorded runs 4 of 6
refusals were repairable from what the run holds (a `kind` outside the list
three times, every `name` missing once). Rejected: a candidate that looks
invented dropped and the rest saved (unseen, and the coordinator is the
fallback); an unresolved citation removed with its claim made `not_found`.

Reason: in a recorded run the coordinator ran `sed -i` on the services
result before saving it, and nothing in the run said what the worker had
returned. With both files kept, what the coordinator changed is a diff.

### D-106 — The days are worked through in order, and an answer for the trip covers them

*Built (2026-12-14, 0.63.0): the skill's loop over the days, the cap per day (D-64); its starting rules are measured on the closing run.* Over more than one day, once the split is pinned (D-103):

- **The order is the procedure's.** Day by day: the day's two rounds (§4.1),
  then its research (§5), joined into the trip's research (D-109). Every
  day's cut, order and prefetch run as soon as the split is pinned, since
  they read only the pinned spans; a ranking made early is made again only
  where a later answer changes what it reads. A day's research plan and
  briefs follow its rounds, one day's workers may run beside another day's,
  and research is capped per day, nothing carried between days (D-64).
- **The grouping is the harness's.** Whether what a day's research found and
  the next day's second round share a message is how questions are grouped (procedure § How
  to read a step). The skill's: one day per message, what another day's
  research found that asks nothing a line at the head of the next (owner,
  2026-12-14).
- **An answer worded for the trip covers every day it fits.** The planner
  reads whether an answer is about one day or the trip and says which; a
  later day is told what it gave and asked only what it left; a round with
  nothing left to ask is told in the next message, not given a turn. A fill
  answered for the trip carries a figure per day — all of the room, half, an
  hour — against each day's room as code computes it (D-68).

Reason: walk of the vision's three-day exchange (2026-12-11): twelve answers
before the plan, a day per message, against four or five on one day; and the
same fill question asked once a day. Ranking and the prefetch are code and
wait on no answer, so the rider never waits on them after the first day.
These are starting rules, to be measured on the first multi-day runs: the
answers before the plan, the waits, whether a message holding two days
confused the rider (owner: "it needs experiments and data collection").

Rejected: a topic across every day in one message (owner: "I think clamping
all days into one question is not best idea"); everything for a day before
the next day's ranking starts — the rider waits on code each day; every
day's research after every day's rounds — the first day's research waits for
the last day's answers; every day asking its own questions.

### D-109 — Research belongs to the place, for the whole trip

*Built (2026-12-14, 0.63.3): the merge and the dates findings are kept for
(D-71, D-76); a place's day as D-107 reads it, in the ranking, the brief and
the query, a place in a night's area briefed once with both dates; the
schedule; a stop naming what its research was done for, worked out by
`save-report` from the newest merge, and the days a revised plan changed
(0.63.3).* A run's research is one store for the trip,
keyed by place as the merge already is (D-37), and a day reads it through its
span. Nothing in it is filed by day:

- **The merge takes what is answered.** Each merge joins every saved result
  into the next version of the store and names each plan with a topic still
  being answered (D-71); one day's research is never held for another day's (D-71's
  refusal, amended). A plan left unanswered still fails the plan's check.
- **A place is researched once.** A place within reach of two days — near a
  pinned night — goes into one brief, its hours asked for both dates (the
  evening of the day that arrives, the morning of the next); its day is
  D-107's. A later day's ranking marks a place already researched, and it is
  briefed again only for what the new date asks.
- **A claim that depends on the date says which.** It holds for one date
  ("open tomorrow", an event on the 12th), or for a period read from a
  schedule ("Mon–Fri 09:00–17:00", "Apr–Oct"), building on a source's
  `applies_to` (D-29). Where a source gives a schedule, the brief asks for it
  and the `hours` claim keeps it beside its value, in the map data's
  opening-hours syntax (`schedule`); a schedule code cannot read is kept,
  warned of and unknown (D-04). A schedule whose rules all name months
  answers only inside them: the map data reads an unnamed month as shut,
  research may not.
- **A place moved to another date is read again, not researched again**,
  where its claim has a schedule covering the new date and its sources'
  stated periods do not exclude it; a claim for one date only, or a date
  outside the period, is unknown on the new date until a re-check answers
  it. Two schedules that differ on the date are a contradiction (D-76).
- **Findings for different dates are not compared.** "Open on Saturday" and
  "closed on Sunday" are both true; D-76's contradiction is between findings
  for the same date.
- **A moved date is researched for that date**, and the findings for each
  date stand. Two passes that disagree on one date are a contradiction, put
  to the rider (D-76); a re-check of one date that replaces what it names is
  V2's (owner, 2026-12-14: no run asked for one).
- **A stop names what its research was done for**: the date and the plan
  version, so a revised plan says which stops rest on research done for
  another date or an earlier version, and which on none.

Reason: a re-pin or a correction changes a day's span, and research filed by
day no longer matches its days; what research describes is a place (owner,
2026-12-11: "after plan is shifted and day span changes then research
organized by day is no longer valid … research should be merged into one per
trip source then shared/queried"). A place near a night sits in two days'
spans and would be researched twice (owner: "sights close to end will be
duplicated close to start"). Most date-bound claims are a schedule, which
code can read again for any date (owner: "assess when facts in wider time
window 'open tomorrow' vs 'open mon-fri'"). The owner: "next research
iteration can also update existing entry".

Rejected: a merge per day — invalid once a span changes, and a place near a
night split across two; a newer finding always replacing an older — a pass
that disagrees by accident would settle a contradiction in silence (D-76);
a moved place researched again in full — what its schedule already answers
is spent twice.
