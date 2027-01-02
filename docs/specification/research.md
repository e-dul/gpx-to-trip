# Specification: Research

The research plan, its budget and the days it is worked through in, and
what the rider hears before research spends. The requirements and assumptions every
topic reads, and the index of decisions, are in [index.md](index.md).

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
  delegated, nor where no result answered it and a later brief replaced it
  (D-71), since a result for the replaced brief is refused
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
  rider named in the day's research plans, by each standing brief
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

### D-71 — Each standing brief is answered before its day uses research

**Rule.** `save-worker-result` stamps each result with the version of the
research plan it was saved against (`research_plan_version`). A brief stands,
owed an answer, until a later brief replaces it: one of its day, to the same
worker, listing one of its candidates again. A later brief sharing no candidate
adds to the day, and both stand; a plan for another day or the other topic
replaces nothing. A standing brief with no saved result stamped with its plan's
version that answers it is unanswered, and its plan is *open*. `merge-research`
merges every saved result and names each open plan; `adjust-variant` refuses
where a saved result is missing from the newest merge, or where its draft
adjusts a break of a day with a plan open; and `validate-plan --run` fails
`research_answered` by the same rule. **Unanswered is no research, never a fact
not found.**

**Why.** In a recorded run's second pass `save-worker-result` refused the
sights result, and `merge-research` and `adjust-variant`, chained on the same
shell line, ran on pass 1's sights result instead; nothing reported the gap. A
rule in the skill alone is not a check. And less evidence gave a cleaner
verdict: a run's inputs without its worker results passed 19 of 20 checks,
against 18 with the research, so `validate-plan` reads the same rule. A brief
is replaced per day, since each day of a multi-day run has its own research
plan; the newest of the run alone would leave every earlier day unchecked. Per
worker (owner, 2026-12-15, at the closing run of that day) because, read as "a
day's newest research plan", with one topic per plan, as the skill writes them,
the services plan made the sights plan of its day look superseded: a missing
sights result would have gone unreported, the rider's sights picks stopped
counting for placement, and the report said «research plan 3, since replaced by
4». Only by a brief listing a place again (owner, 2026-12-24): a run's day 1
sights plans 1, on a palace, and 3, on four other places, were both meant
(2026-12-23); read as a replacement, plan 1's result was refused and its copy
naming no brief checked against day 2's brief, its claims dated 6 June, not 5.
No scenario's two plans briefing one worker for a day share a candidate. One
function reads the rule for every reader. The merge names an open plan rather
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
it); every plan rather than the standing briefs (a replaced plan would fail);
any later brief of the day to the worker replacing the earlier (an addition
read as one); a result naming no brief checked against the newest, warned (by
another day's dates); matching a result to the newest plan by its worker and
places (a pass-1 result overlapping pass 2's candidates would pass for its
answer); every candidate researched or named in `failed_research` (a worker may
stop at its quota).

**Rests on.** D-64, D-70.

**Detail.**

- **A result's brief**: the one it names, while it stands; one naming none
  takes the worker's one standing brief, which the run determines (D-96), and
  is refused while two stand (`worker_brief_unnamed`), naming each with its
  day.
- **The stamp** is left out of the worker's contract; `save-research-plan`
  stamps its not-delegated results (D-70). A replaced brief is owed nothing; a
  result naming it is checked against the brief that replaced it, last in
  turn, and refused for not naming it (`worker_brief_mismatch`).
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
  next (owner, 2026-12-14), and nothing told while a question is open (D-98).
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
  version, and which on none. A worker's searches that found nothing count, for
  the dates its brief asked, where no worker has a finding on the place; the
  prefetch's, which names its article, is none.
