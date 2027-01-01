# Engineering improvements

Design notes for work not yet begun, each waiting for the slice that needs it.
Reference material, not a reading list. PLAN.md § Where the rest of the plan
lives says when this file is read.

A note here is deleted once the work is built and the reasoning has become a
`D-` entry (docs/specification/index.md §9 lists them). Restating it afterwards is the
duplication docs/vision.md forbids.

Prioritise these when they solve problems encountered during real runs,
rather than building them all in advance.

**Scope** (owner, 2026-12-29). V1 closed at 1.0.0, so V2 is the base
scope: a note here is engineering detail for work V2 takes, or one no version
holds yet. V3 is the next candidate for what V2 leaves. The items themselves
stay in their version's file (docs/plan/future/v2.md, its slices first and
then by category; V3 and later the other files of docs/plan/future/); a note
here names the item or slice it serves rather than restating it. A tag on a
heading covers what is under it.

- **[V2]**: a V2 category or slice holds the work the note serves.
- **[V2?]**, **[V3?]**: the owner's call, the tag being the recommendation and
  its reason the topic's last line or the line under its heading.

## Observability and reuse [V3]

The run event log exists (D-06a) and is the evidence the items below need.
*Reuse a previous run's worker results* is V3:
docs/plan/future/v3.md § *Reusing a previous run's worker results*; the token profile is V3 too: docs/plan/future/v3.md § *What can leave the planner's context mid-run* (*Profile where a run's tokens go*).

## Proof that a change has its intended effect [V2]

Owner, 2026-12-29: unit tests check what the code delivers; the assumption
behind a change may still not give the effect it was made for. Serves v2.md
§ 3 *Testing and evaluation*; first used by slice 17.

**Today.** A sweep proves a rule's relation over its input range and keeps
it once accepted (merge: 234 of 1,106 cases broken on 0.26.0, none on
0.27.0). `replay_versions.py --expect` proves a change makes the named
differences and only those, on the scenarios' inputs with decisions
scripted. A dry run covers a shape no scenario holds; a strict expected
failure reproduces a live fault before its fix. These still let slice 8e
(16 replays) and 11a (14 replays, three faults at its closing run) through:
evidence held only for the inputs it covered.

**Gaps.** (1) A task's claim is prose and a shell argument, lost after the
run, so a later change can undo it unseen. (2) Nothing checks that every
difference in a slice was claimed. (3) A change aimed at the model (the
procedure, the skill, a field the planner reads) has no proof below L2a/L3,
since L1 scripts the decisions. Agreement with the world (testing § 1) stays
with probes and closing runs.

**Proposal.** A duty on each change, not a level: testing § 2's levels are
what is real and what is controlled, and proof is a relation across them.

- **A task's claim has two parts**, written before it is built: what changes,
  as `--expect` patterns; what keeps holding, as a scenario property, an
  accepted sweep relation or a dry-run assertion, named in *Done when*.
  Patterns are not stored past the change, since the next version moves their
  ref; what must last is a property.
- **A slice closes on one replay against its start**: `--ref` the previous
  slice's closing commit, every task's patterns given. A difference no task
  claimed fails it; a pattern that matched nothing is a claim not shown. A
  structural slice gives no patterns. `--expect-file` reads them from the
  slice file's block.
- **A model-facing change names an L2a case as its proof**, k trials before
  and after on the owner's go. Until planner cases are cheap (v2.md § *Test
  levels: from slice 10a's close*), it states its effect unproven below L3
  and the closing run's review checks the claim.

**Lands in** testing § 6 (*Two versions*: the slice-close replay), AGENTS.md
§ Working approach's table (the claim in both columns), PLAN.md § Slices (a
slice's *Done when* holds the replay) and the `review-run` skill (claims
checked against the run); `--expect-file` in `replay_versions.py`. Cost: one
offline replay per slice close, about 2 × 50 s. *Rejected:* a level of its
own; stored pattern files per scenario; mutation testing (v3.md), which
measures the tests, not a change's effect.

## Two development tools for comparing versions [V2]

Serves v2.md, slice 18 and § *From slice 16's build*. Both were done by hand in
slice 16; neither changes the package.

- **`replay_versions.py --jobs N`.** Scenarios are independent, so each can be
  a process of its own, the results printed in scenario order with one exit
  code for all. Six at a time took 77 s for 16 scenarios. The time per command
  is measured under load then, so a timing comparison stays at one job.
- **A run's queries against the short views** (D-02e), a script in
  `scripts/measure/`. From each run's `events.jsonl` it takes the `query-*`
  calls and gives two tables. *Coverage*: the `--field` paths asked, against
  the `Shape` each command has now; a field that was renamed or merged (a
  reference for `osm_type` and `osm_id`) needs a stated equivalence, and a
  whole object asked for (`tags`) is counted apart, since the event does not
  say which part was wanted. *Size*: the same calls without `--field` under
  two commits, on copies made by `open_copy.py`. 161 calls took 47 s, six at
  a time.

## Two stops of one kind on a day [V2?]

Watched, not planned (owner, 2026-12-30): built only if it happens again. Each run
review looks for it in the dialogue, a rider's words that name a stop by its kind
and a correction after them, and adds the run here.

**Seen once**, `20261230T112847Z-multi-day-short`. Day 2 held Grodzisko Kędzie and
Grodzisko Lechitów-Sądowel, both shown as «(archaeological site)», one the rider's
and one the planner's rest. «drop archaeological site» fitted both. The planner
dropped the right one and said which it had kept, and the rider still wrote once
more to confirm: one message lost, nothing wrong in the plan.

**Before it** (checked 2026-12-30 in the recorded dialogues): riders dropped a stop
by a kind or a short name in four messages of three runs (`20261123T204155Z`,
`20261203T090048Z` twice, `20261221T143734Z`), each understood the first time.

**If it returns**: the planner asks which one where a rider's words fit two stops,
or the table tells two of a kind apart. Neither is designed. V2? because it costs
a turn, which is what V2 cuts.

## Requests throttled to respect the open services [V2]

Serves slice 17, all seven proposals in its scope (owner, 2026-12-31): docs/plan/slice-17.md.

Owner, 2026-12-30. OpenStreetMap's Overpass servers, Wikipedia and Wikidata are free
and run for everyone. The package has to stay a light user of them by its own code,
whoever calls it, a development script included.

**What happened** (2026-12-30). A scratch script looked up every ranked place of a
two-day route through `prefetch_all`: 300 to 400 requests to pl.wikipedia.org in 35
minutes, no contact in the client name. After the first minute about 10 a minute got
through. In the pass that counted them, 27 were refused (429, `Retry-After` 14 to 19 s)
and the calls went on. Then the connection itself failed, and the owner could not open
Wikipedia at home for a while that evening. Whether that was a block was never confirmed.

**How it came to that**: small choices, none stopped by a check.

- Two missing answers were asked for; every ranked place was looked up instead, and the
  owner was not asked first.
- The list was not read before it was sent. Of its 271 named sights with no article link,
  118 were ponds and other water.
- The answers were not read either. Of the 254 searches saved, 107 held Wikipedia's «Search
  is currently too busy», from the first minute on, and were stored as results.
- The contact was left out, and what that costs was not said.
- A steady 10 answers a minute was seen, suspected to be a limit, then explained away.
- Refusals were retried, and two more passes started after them.

**What the package does now** (D-80b, D-11): Wikimedia at most three in flight and 200
a minute, a geosearch 1 s apart, a refusal waited out up to 15 s and tried once more;
Overpass a 429 retried once.

**Built since** (2026-12-31 and 2027-01-01; docs/plan/slice-17.md § *Tasks*, 1): a service's wait holds
every request to it, a missing contact is warned of, and scripts ask through one module that stops
at the second refusal. No cap, by the owner's decision. Proposal 2, one budget a machine, is designed
in that slice's task 9 (2027-01-01), for the package's commands. The list below is as it was before.

**What it lacked**, as read in the code:

- **It does not stop.** A request refused twice fails alone, and the next one is sent.
- **The budget is one call's.** `Pace` is made anew by each `prefetch_all`, so two
  commands, two runs or a script's loop each have their own.
- **No total.** Nothing bounds how many requests a call, a run or a day sends.
- **200 a minute is the documented limit, not the one met.** About 10 got through
  without a contact; whether a contact raises it is not known.
- **A missing contact is silent.** With `GPX_TO_TRIP_CONTACT` unset the requests go out
  under the tool's name and version only.
- **`record_responses.py --pages` has its own pace**: 0.5 s apart, `Retry-After` not
  read, and a 429 or a «too busy» written as the page's recorded answer.

**Proposed**, for the design to decide:

1. **Stop at a refusal.** One refused again after its wait ends that service's requests
   for the call; the places left are reported as not looked up, never as having no
   article.
2. **One budget a machine**, kept in the cache folder with the time a server asked to
   wait until, read by every call before it sends.
3. **A cap on a call and on a day**, from what recorded runs send; past it the call says
   so and asks for an explicit flag.
4. **A lower pace with no contact**, and a warning naming the variable.
5. **One way out.** Scripts and tests with `network` use the same budget; none opens a
   connection of its own.
6. **Say what will be sent before a large batch**: the count by service and by kind of
   place, so a list of ponds is seen before it goes out.
7. **The search kept to the top ranks**, as D-80c has it. Of the 147 searches answered, 5
   found an article the name rule takes: 3 of 58 for ponds and other water, 2 of 89 for
   the rest. So the long tail finds almost nothing, and ponds do no worse than other
   sights: a rule against ponds is not supported. One route; a normal run on it sends 24.

Kin: an answer cached across runs, docs/plan/future/v2.md § *Review the
prefetch's geosearch* (*Cache and batch*), which sends fewer requests in the first
place. To check at the design: what Overpass's next category does after a second 429,
and Wikimedia's current limits, read from its documentation.
