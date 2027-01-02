# Specification: Research workers

A worker's brief and result, the source records and claims it returns, and
what a tool repairs in its draft. The requirements and assumptions every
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
article's title, less a trailing parenthesis, where that title extends
discovery's name; otherwise it keeps discovery's name, and the whole title
stays in the source's.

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
to a worker's spelling does not hold. Only an extension renames
(owner, 2026-12-27) because the merge runs after the rider has seen the
place: a closing run proposed «Pałac Maltzanów» and «Ruiny zamku w
Miliczu», and the plan showed «Pałac w Miliczu» and «Zamek w Miliczu». Of
57 recorded places named from a title, 28 had the same name, 5 an extended
one («Pałac» → «Pałac w Krzyżowej»), and 24 another name: «ruins» lost three
times, the words telling two places apart twice («Zamek Dolny w Rożnowie»),
a different name or type six times («Janosikowy Skok» → «Zbójnicki Skok»).

**Rejected.** Requiring the worker to carry the discovery query as a `Source`
of its own (self-contained, but provenance retyped is provenance that can
diverge, L-08; copying at the boundary gets the self-containment). A worker
that chooses to carry it is still right to, which is why its own record wins.
For the name (2026-12-27): the title always, which renames what the rider was
shown; OpenStreetMap's name always, which leaves two places called «Pałac» in
one village; the title beside OpenStreetMap's name, a field more for every
reader of a stop's name; the first name shown kept, a record of what was shown
across commands, and a place first shown after the merge still renamed.

**Rests on.** D-17, D-22.

**Detail.**

- A record copied from the register is reported as
  `worker_citation_resolved_from_the_run` (info), naming the ids.
- **A place is named by its article's title where the prefetch reached it by
  the place's own tag** (owner, 2026-12-05), **and only where the title
  extends its name** (owner, 2026-12-27): the title, case folded, begins with
  the whole OpenStreetMap name and adds words after it. `merge-research`
  names such a candidate by the title (`name_from: prefetch`), discovery's
  name kept in `osm_name`, and `resolve-stops` calls a stop on it so
  (`save-stop-candidates` and `settle-stop` alike): «Pałac w Krzyżowej» where
  OpenStreetMap says «Pałac», as another place in the same village does. A
  title that is another name («Pałac Maltzanów», «Pałac w Miliczu») or adds
  words before the name («Ostrężnik», «Zamek Ostrężnik») leaves the name the
  rider was shown. A
  geosearched page answers nothing (D-80), so a linkless place keeps its
  OpenStreetMap name, as does a place no research merged. The worker's own
  name for a candidate it returns is kept as `name_as_returned` and never
  names a stop.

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
  representative's page, and the rider picks among the members at §4.1 (D-78a);
  a member the rider picked is asked about itself, with no cluster. On route 1 the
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
stands (D-71).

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
- A result naming a brief that no longer stands is refused; one naming none
  takes the worker's one standing brief, and is refused while two stand
  (D-71). Each day's plan standing beside the next is the same rule (D-106).
- A claim the brief did not ask, one the prefetch already settled (the
  worker's standing over it at the merge) and a candidate the brief does not
  hold are saved with a warning; the floor is checked against the brief's
  candidates, its prefetched records resolve as the discovery register's do
  (D-41), and `elapsed_since_plan_s` runs from the brief's write.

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
- **The stop readings** (`resolve-stops`, `apply-change`), a line named as
  D-55 says:
  - *Repaired*: a reading of a line an earlier request version held and this
    one does not is dropped (`stop_reading_line_gone`); a reading of a lock
    identical to a stop line is dropped, the stop read once from its stop line
    (`stop_reading_lock_is_stop`, D-72); a line unchanged since the run's newest
    stop candidates with no reading takes the reading stored there
    (`stop_reading_carried`). The file may hold every line or only the lines a
    correction changed.
  - *Refused*: an id no request version of the run held, and a new or edited
    `mandatory_stops` line with no reading: the reading is the agent's.
- **A request amendment** (`save-request --amend`, `apply-change`): a field of the amendment
  written inside `request` is moved to its place (`amend_field_moved`); one
  given in both places with different values is refused as an unknown request
  field.

### D-124 — A source the worker writes quotes the line that settles its claim

**Rule.** A worker puts the line that settles a claim in the `claim` of the
source record it writes, word for word in the page's own language, between «
and », and asks a page it fetches for that line. Where the page gave no such
line, nothing is quoted. A page the brief prefetched needs no quote: the run
keeps its text. No tool refuses a source without a quote.

**Why.** A worker reads a fetched page through a summary, and the run keeps
neither, so a stated hour could not be checked later. A quote was worth having
only if it is the page's wording and not the summary's. Measured on
2027-01-01, one sights brief, six trials with the rule and three without: 32 of
33 quotes stood in the page's own text, one had lost a word, and the trials
without the rule quoted nothing. Output tokens and cost stayed inside the spread
of the trials without it.

**Rejected.** Keeping every fetched page's text: not needed for the quotes to be
true, and left open for later. Refusing a source without a quote: 6 of 16 settling
sources had none, four of them known only from search results, and a worker
pressed for a line may write one.

**Rests on.** D-12, D-17.

**Detail.**

- The quote serves a reader; it confirms nothing by itself, and the bar for a
  `confirmed` claim is unchanged (D-29).
- The trials quoted four pages of three sites, and no shop or café: whether services'
  sources can be quoted is not known.
