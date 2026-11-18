# Pass 8b-1 — route 1 driven by the owner after slice 8b tasks 1–9

**Status: triage complete (owner, 2026-11-18); destinations below.** Findings from one owner-driven run and
the owner's review of it. Not a slice: each finding is triaged one at a time
to the slice or document that answers it, and this file empties as they go.

Run: `runs/20261118T172107Z-single-day`, package 0.12.0, closed `complete`,
117 artifacts. Track `example/single-day.gpx` (Bardo → Świdnica, 64.7 km,
838 m). Request from prose plus three exchanges: 09:00 with 30 min in Bardo,
riding from 09:30; Przełęcz Wilcza 15 min; Twierdza Srebrna Góra 30 min; lunch
40 min by Jezioro Bielawskie; Żabka in Świdnica 10 min; 1 h walk in Świdnica;
the whole day by 17:00 (train); 20 km/h; historic places mentioned or ≤ 5 min.
Request v3, stop candidates v9, stages v4, selection v3, research plan 1
(sights 12/12, services 5/5), plan v1 validated exit 0 with three warnings,
day 1 `provisional`, report v1 accepted by the rider.

It doubles as slice 8b's closing run (docs/plan/slice-8b.md § *The run that
closes it*): both rider lines the slice names are in the request.

**Triage column**: *open* until decided; then the destination (a slice task,
engineering.md, future.md, a `D-` entry) or *dropped* with the reason.

## Destinations (owner, 2026-11-18)

| Destination | Findings |
| --- | --- |
| docs/plan/slice-8b.md tasks 10–16 | P1-02 (10), P1-03 (11), P1-04 (12), P1-05 and P1-11 (13), P1-06–P1-08 (14), P1-10 (15), P1-13 (16) |
| docs/plan/slice-8c.md § *From pass 8b-1* | P1-14, P1-21 (d), P1-22, P1-23, P1-24, P1-25 |
| docs/plan/slice-8d.md § *From pass 8b-1* | P1-12 (task 11) |
| docs/plan/slice-9b.md | P1-15–P1-20, P1-21 (a)–(c), (e) |
| docs/plan/engineering.md § *A settlement is a category* | P1-10's town-itinerary note; P1-09's revisit condition |
| closed here | P1-01 (met as designed), P1-04's observation (met on re-check), P1-09 (kept; its revisit condition in engineering.md) |

## Slice 8b's closing observations

| # | Observation | Outcome | Evidence |
| --- | --- | --- | --- |
| P1-01 | Both lines resolve without the places file | partly | *Żabka in Świdnica*: 20 Żabkas inside Świdnica's window (km 61–64.7), still unresolved; settled by the agent after `query-places --name zabka --at-km 64.6`. *Lunch in Bielawa*: position at Bielawa's node, km 38.216, food places listed — as task 9 states. |
| P1-02 | Windows and stops read as towns | yes, noisy | The day's `settlements` lists Świdnica once, grouped. 5 of 11 groups are `natural` alone (Żdanów, Jemna, Piskorzów/Dorotka, Lutomia Dolna/Stachowiczki, Opoczka/Makowice): task 7's open question, observed again. |
| P1-03 | *Not searched* for water, overnight, toilets | yes | Pass message and report. The report's register row exists only as agent prose (task 5 left `sources-<N>.json` a list of retrievals). |
| P1-04 | A cached re-run re-queries nothing | **no** | `rest` cold: 104 s (420 statements) and 21 s (120). `…-8b7`'s `rest` had timed out and was never cached. Five categories cached (`settlement` 1.9 ms). The agent told the rider the pass was fully cached — wrong. |

Triage: P1-01 **met as designed** — the town narrowing held (20 Żabkas, all
inside Świdnica's window, none from the start) and a judgement among them is
decision 5's intent; the places file was not opened (`query-places` was). What
remains — the obvious one not shown — is P1-06 (owner, 2026-11-18) · P1-02 → **slice 8b task 10**: a day's
settlement group is listed only where its span holds a service (food,
supplies, rest) or an attraction; the label still reaches stops and area
breaks (owner, 2026-11-18) · P1-03 → **slice 8b task 11**: `save-report`
writes a *not searched* row per unsearched category into the Source register,
from the pass's searched categories (owner, 2026-11-18) · P1-04 **met** on
re-check: the cold `rest` was the 8b7 timeout never cached, not a cache
fault; run `20261118T181259Z-single-day` (closed `abandoned`, a cache check)
served all 7 queries from cache, each under 2 ms, 1512 places, nothing sent.
The misreport → **slice 8b task 12**, the pass message states cached versus
queried (owner, 2026-11-18) · P1-03 open · P1-04 open

## Findings

### Resolve and settlements (slice 8b's design)

**P1-05 — A town-only line drops the kilometre it was given.**
*"30min in Bardo to see the Town"*, read `at_km: 0, settlement: Bardo`,
resolved to a position at km 0.52 (the node's `at_km`, decision 5). 0.52 is
past `OFF_RIDE_TOLERANCE_KM` (0.1, `schedule.py:24`), so the visit read as an
in-ride break, against the rider's "ridding from 9:30". Fixed in the run by
`settle-stop --position 0`. Świdnica came out right only because its node
projects onto the track's end. Proposed: where the reading carries the route's
start or end, keep that kilometre; the node gives the label.
Triage: → **slice 8b task 13** (owner, 2026-11-18): a given `at_km` wins, the
settlement only labels; a kilometre outside the town's span (or 1.5 km of its
node) is unresolved, the conflict named.

**P1-06 — A shared name with no kilometre lists its options in route order.**
The five shown for Żabka start at km 62.27 (359 m off); the one 13 m off at
km 64.35 (`node/647740442`) was not among them. Proposed: order by offset (or
detour) when no kilometre was given. Carries P1-01's remainder.
Triage: → **slice 8b task 14** (owner, 2026-11-18): options ordered by offset
when no kilometre was given; 8d's detour as time may replace the measure.

**P1-07 — The places "in" a town are listed by kilometre, not by detour.**
Bielawa's food: Siesta (964 m off) first, Pizzeria Czapla (86 m) and
Przystań. Tu (38 m) below it. Decision 2 says ordered by detour.
Triage: → **slice 8b task 14** (owner, 2026-11-18): the same ordering as P1-06,
one rule for every option list.

**P1-08 — Unnamed places fill a town's options.** All ten considered for
Świdnica's end are unnamed ways; Bardo's first are unnamed nodes up to 1982 m
off. A rider learns nothing from them.
Triage: → **slice 8b task 14** (owner, 2026-11-18): named places listed
first, unnamed ones counted, not listed.

**P1-09 — A stop's label follows the node radius, not the window.**
Przystań. Tu (km 39.94) is inside the Bielawa window (km 36–40) but its
`settlements` is `[]`: 1.7 km from the node, past 1.5 km. The rider's own
word for the stop is missing from it. Twierdza Srebrna Góra likewise (node at
km 22.75).
Triage: **kept as it is** (owner, 2026-11-18) — the node radius stays the
stop's label rule; it may become more of a problem later, so the next run
that shows a stop missing the town the rider named reopens it.

**P1-10 — `near` names are mostly memorials.** Żabka's and Świdnica's
attraction names are "Uczestnikom walk o wolność…", "Irena Sendlerowa", …;
Bardo's include "Jan Paweł II". `rank-candidates` already cuts these as minor
kinds (D-78); the label does not.
Triage: → **slice 8b task 15** (owner, 2026-11-18): `near` names leave out
D-78's minor kinds, the counts keep them. Plus → **engineering.md** § *Minor
kinds in a town itinerary*: when the rider asks what to see in a town, they
come in at low priority or on the rider's request.

**P1-11 — A settlement position cites no source.** The Bardo and Świdnica
walks resolved to nodes in `osm-settlement-1`, but the stops carry
`source_ids: []`, so `claims_have_sources` warns on both.
Triage: → **slice 8b task 13** (owner, 2026-11-18): the position carries the
node's source id.

**P1-12 — An edited line loses its settled place.** Request v2 changed the
lunch line's words; `stop_decision_not_carried`, one more `settle-stop`.
Correction (2026-11-18): not D-72, which is about locks. The carry rule is
`resolve._carry_decisions`: a decision is kept only for the same
`candidate_id` — a hash of the line's text — with an identical reading,
minutes included. Its warning names `save-stop-candidates` where the skill
teaches `settle-stop`.
Triage: **decided (a)** → **slice 8d task 11** (owner, 2026-11-18): carry the decision where the reading's place fields —
name, settlement, category, `at_km`, kind — are unchanged, whatever the line's
words or minutes, reported as an `info` issue (*carried across an edited
line*); a changed place field still drops it ("lunch in Bielawa" become
"lunch in Pieszyce" must not keep Bielawa's place). The warning names
`settle-stop`.

### Stages and validation

**P1-13 — Two stops at one spot show one arrival.** `stages-v2`: rule meal
at km 39.904 and the rider's lunch at km 39.94 both arrive 12:14; the second
should be 12:44. Later arrivals were right. Disappeared once the meal was
absorbed (v3), so the plan carries no wrong figure.
Cause (corrected 2026-11-18, when built): `stops.apply_match` already moves a
matched break's `after_h` to its place, but `place_day_stops` probed each
decided stop's arrival against the day's stops at their rule marks — the meal
at 2.00 h, after the lunch's ≈ 1.997 h — so the meal's 30 min were not counted.
Triage: **decided (a)** → **slice 8b task 16** (owner, 2026-11-18): a decided
stop is reached after the breaks as placed. Regression test from the
stages-v2 layout.

**P1-14 — `plan_inputs_are_current` warns on the procedure's own order.**
Procedure §5 makes the rider's post-research reply a new request version; the
ranking and research plan then read as built on superseded versions. Every
run that follows the procedure gets the warning.
Triage: **decided (a)**, destination held here (owner, 2026-11-18): the check
is field-aware — each document kind names the request fields it reads (ranking:
interests, interest categories, resupply rhythm, declined places; research
plan: preferences; stop candidates: `mandatory_stops`, `locked_decisions`), and
a newer request version makes it stale only where one of those changed.
Candidate destination: the next slice touching `validate`.

### Research funnel

**P1-15 — Prefetch reads the ranking, not the research plan.** It took the
ranking's top 20; two planner picks with OSM `wikipedia` tags went unfetched —
Zamek w Bardzie (cluster member) and Kościół Pokoju (cut out of reach). The
worker spent a retrieval on Zamek's Wikipedia summary. 7 of 12 sights arrived
prefetched.
Triage: **decided (b)**, destination held here (owner, 2026-11-18): the ranking prefetch stays (§4.1 shows its
first lines); `save-research-plan` fetches what its candidates still lack
before writing the briefs.

**P1-16 — Claims are per topic.** Hours, visit forms and visit minutes were
asked of all 12 sights; for a 5-min view from outside only identity matters.
6 of the 8 failed sights searches were hours or visit lookups for palaces and
the viaduct. Proposed: claims per candidate (`ResearchCandidate.claims`).
Triage: **decided (a)**, destination held here (owner, 2026-11-18): `ResearchCandidate.claims`, the topic's list
as its default; a pass-by carries `identity` alone. The vocabulary is
unchanged; the brief's per-candidate `claims` stops being a copy.

**P1-17 — The quota missed the stop that mattered.** `worker_not_breadth_first`:
Fort Ostróg got a second retrieval while three candidates had none. The
fortress — the rider's 30 min stop — got search snippets only, no operator
page. The brief's `first_round` (viaduct, Grodziszcze, Pieszyce, Zamek,
Kościół Pokoju) left the fortress out: its prefetch answered identity while
its hours, the question, stayed open.
Triage: **decided (a)**, destination held here (owner, 2026-11-18): `first_round` ordered by open claims — the
rider's stops with open hours or access first; a prefetch counts only for the
claim it answered.

**P1-18 — Re-ranking repeats the whole prefetch.** `prefetch-001` and `-002`,
30 KB and 21 references each, nearly the same fetches, after a request version
that changed one stop's minutes. Proposed: reuse by reference and URL, as the
Overpass cache does.
Triage: **decided: per run**, destination held here (owner, 2026-11-18): a re-rank reuses the run's own prefetch
for a reference and URL already fetched; a cross-run cache with a maximum age
only if replans show the cost.

**P1-19 — "Historic" has no category.** The rider's interest maps to
`attraction`, which also holds viewpoints, energy centres and memorials; the
ranking's top 12 carried four the planner had to leave out.
Triage: **decided (a)**, destination held here (owner, 2026-11-18): `historic` an interest category that
`rank-candidates` reads as a filter over attraction tags (`historic=*`,
`heritage`, a Wikipedia link preferred); discovery unchanged.

**P1-20 — A name-based identity lookup.** Wiszący wiadukt, Pałac Grodziszcze
and Pałac Pieszyce carry no `wikipedia`/`wikidata`/`website` tag, so prefetch
had nothing to start from. A Wikipedia search by the OSM name and the town
would send discovery's names to a new service: a D-19 question.
Checked 2026-11-18: name search (`/w/rest.php/v1/search/page`) is fuzzy on
Polish inflection — top hits a village, the town, a railway line; geosearch
(`list=geosearch`, 300 m) found *Zamek w Pieszycach* at 2 m, *Pałac w
Grodziszczu (powiat ząbkowicki)* at 177 m, and no viaduct article (nearest
*Przełęcz Srebrna*, 28 m) — correctly none.
Triage: **decided: geosearch**, destination held here (owner, 2026-11-18): prefetch geosearches each candidate
without a Wikipedia tag, records the nearest one to three articles with
distance as leads, and fetches the summary of the nearest within ~50 m (a
starting figure). A coordinate only, which D-19 already allows: no new data
flow.

**P1-21 — Worker token cost.** Sights 100.6k tokens, 18 tool uses, 261 s;
services 38.4k, 11, 72 s. Fixed reading before the first retrieval about
78 KB: agent definition 5.4 KB, `research-worker.md` 16.5 KB,
`worker-brief.schema.json` 16.9 KB, `worker-result.schema.json` 14.9 KB,
example 2 KB, brief 22.6 KB. Output: the sights result 18.9 KB; one fact
stated up to three times — fortress hours in `notes` (497 chars), the
candidate's `uncertainty` (106) and a top-level `uncertainties` entry (371),
with `failed_research` a fourth wording; every unanswered claim written as
`not_found` with null; name, kind, `at_km` restated from the brief.
Triage: **decided (a)–(e)**, destination held here (owner, 2026-11-18): (a) a fact once, in the candidate's
`uncertainty`, top-level `uncertainties` derived by `save-worker-result`;
(b) an unwritten claim of a researched candidate filled `not_found` by the
tool; (c) the worker writes the reference, the tool fills name, kind, km;
(d) the brief schema dropped from the worker's reading; (e) `notes` capped.

**P1-22 — Redundant fields in the research documents and the plan.**

- Brief candidates (12.7 KB of 22.6): `ref` beside `osm_type`/`osm_id`;
  `lat`/`lon`, `rank`, `source_ids` (the same `osm-attraction-1` twelve times)
  that no worker reads; `claims` repeated per candidate; `prefetched.first_line`
  a prefix of `extract`; cluster member lists (11 names for the fortress).
- Brief `sources` (4 KB): the prefetch records a third time.
- Stored worker result 22.5 KB against the worker's 18.9 KB (D-41 copies);
  merged candidates 28 KB restating both.
- Plan schedule (11 KB of 41 KB): `assumptions.pacing.rest` equals
  `assumptions.stops`; `assumptions.stop_additions.additions` equals
  `schedule.stop_additions`.
- Tool responses: `resolve-stops` prints ten considered places per line, most
  unnamed; `propose-stages` repeats each day's settlements in both variants.

Triage: **decided (a)**, destination held here (owner, 2026-11-18): every field with no reader removed, each
naming the reader it no longer needs — in the brief `osm_type`/`osm_id`
beside `ref`, `lat`/`lon`, `rank`, the repeated `source_ids`,
`prefetched.title`/`first_line`/`text`, cluster member lists, the top-level
`sources` copy; in the plan the second rest model and the second
`stop_additions`. Stored shapes change: a minor version.

### Procedure and conventions

**P1-23 — No form for a stop line made from an answer or an accepted
proposal.** The agent composed three: "…; at Przełęcz wilcza", "…; merge total
40min", and six "`<place>` 5 min (proposed; rider: ok for all smaller stops)".
The procedure says the reply is the words the lines quote, not how a line
joins a question to its answer.
Triage: **decided (a)**, destination held here (owner, 2026-11-18): the form
is stated in procedure § Reading user input, one line in the skill — an
answer completing a line is appended as "; <rider's words>"; an accepted
proposal is "<what was proposed> (accepted: «<reply>»)"; `stated` holds the
question and the reply. Lines stay strings. Candidate destination: procedure
1.9v and the plan-trip skill.

**P1-24 — Code and schema text cite slices and plan files.** 165 references
to a slice or `docs/plan/*` under `src/` (385 to `D-`); `models.py` alone 29
(7e, 8a, 8b). They reach the runtime agent through `schema --model`: six of
eight schemas checked carry one ("slice 8a part 3", "slice 8b decision 8",
"(task 7)"). A slice file is archived when it closes, so the citation dies
with it. Proposed: a convention in docs/development.md (cite `R-`/`A-`/`D-`/`L-`
or a procedure section), a test over `src/`, and a `D-` entry first where a
slice reference carries a reason no entry holds.
Triage: **decided (a)** (owner, 2026-11-18): the convention, a test over all
of `src/`, one sweep of the 165, a `D-` entry first where a reference carries
a reason no entry holds.

**P1-25 — Internal stage numbers in run artifacts.** Every prefetched
source's `limitations` reads "(stage 3)"; the funnel's numbering means nothing
to a reader of the run.
Triage: **decided (a)** (owner, 2026-11-18): plain words, and P1-24's test
catches "stage N" in user-visible strings; folded into P1-24's sweep.
