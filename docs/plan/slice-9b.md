# Slice 9b — research spends on the question the day turns on

**Status: not started; its items decided, its design not made** (owner,
2026-11-18). A placeholder holding the research-funnel findings of pass 8b-1
so they survive until the slice is designed. Its place in the sequence is
PLAN.md § Slice order.

## Why it is a slice

Run `20261118T172107Z-single-day` (route 1, the owner riding) spent its whole
research budget — sights 12 of 12, services 5 of 5 — and established opening
hours for the ride date at none of the rider's stops: the fortress the rider
stops 30 min at, the lunch place, the snack place. The quota went to claims the
day did not need (hours of palaces seen from outside), to places prefetch
could have answered for free, and to a second retrieval on one candidate while
the rider's own stop had none. The worker spent 100.6k tokens doing it (the
services worker 38.4k), much of it writing each fact up to three times.

Pass 8b-1 held the evidence and the triage (P1-15–P1-21), and is deleted
(docs/plan/history.md); what each item needs is restated here.

## The items (decided, owner, 2026-11-18)

1. **Prefetch tops up the research plan's candidates** (P1-15). The ranking
   prefetch stays, because §4.1 shows its first lines; `save-research-plan`
   then fetches what its own candidates still lack before writing the briefs.
   In the run, Zamek w Bardzie (a cluster member) and Kościół Pokoju (cut out
   of reach) both carried an OSM `wikipedia` tag and arrived unfetched; the
   worker spent a retrieval on the Zamek summary.
2. **Claims per candidate** (P1-16). `ResearchCandidate.claims`, the topic's
   list as its default; a pass-by carries `identity` alone. The claim
   vocabulary is unchanged. 6 of the run's 8 failed sights searches were hours
   or visit lookups for palaces and a viaduct seen from outside.
3. **The first round follows the open claims** (P1-17). The brief's
   `first_round` puts the rider's stops with open hours or access first; a
   prefetch counts only for the claim it answered. The run's first round
   (viaduct, Grodziszcze, Pieszyce, Zamek, Kościół Pokoju) left out the
   fortress because its prefetch had answered identity; its hours stayed open
   and got search snippets only.
4. **A re-rank reuses the run's prefetch** (P1-18), per run, by reference and
   URL. The run fetched the same 21 references twice (`prefetch-001`, `-002`,
   30 KB each, 26 s) after a request version that changed one stop's minutes.
   A cross-run cache with a maximum age only if replans show the cost.
   *Seen again 2026-11-21* (`20261121T192906Z-single-day`): the re-rank after
   §4.1 refetched all 20 references, marketdino.pl's 834,554-byte page stored
   twice, 1.6 MB of a 6.1 MB prefetch layer and about 25 of its 50 s. The
   cross-run part, a research cache by claim with a maximum age (stable
   identities, negative results, a chain's or the calendar's facts), has its
   evidence in docs/plan/engineering.md § the item *Reuse a previous run's
   worker results*; it needs D-06d amended and is not this slice's unless
   decided.
5. **`historic` as an interest category** (P1-19), read by `rank-candidates`
   as a filter over attraction tags (`historic=*`, `heritage`, a Wikipedia link
   preferred); discovery unchanged. The rider's "interesting historic places"
   mapped to `attraction`, whose top 12 carried a viewpoint pavilion, an
   energy centre and memorials the planner had to leave out.
6. **Prefetch geosearches a candidate with no link** (P1-20). For a candidate
   without a `wikipedia`/`wikidata` tag, a Wikipedia `list=geosearch` at its
   coordinate (300 m): the nearest one to three articles with their distance
   as leads, and the summary of the nearest within about 50 m (a starting
   figure) fetched. Only a coordinate is sent, which D-19 already allows for
   Overpass. Checked 2026-11-18: geosearch found *Zamek w Pieszycach* at 2 m
   and *Pałac w Grodziszczu (powiat ząbkowicki)* at 177 m, and no article for
   the viaduct (nearest *Przełęcz Srebrna*, 28 m) — correctly none — where the
   name search returned a village, the town and a railway line on Polish
   inflection.
7. **A worker writes each fact once** (P1-21 a–c, e). (a) A candidate's open
   claim is its `uncertainty`; the result's top-level `uncertainties` is
   derived by `save-worker-result`. (b) An unwritten claim of a researched
   candidate is filled `not_found` by the tool. (c) The worker writes the
   reference; the tool fills name, kind and kilometre from the pass (D-37
   already rejects a mismatch). (e) `notes` is capped. In the run the fortress's
   hours were in `notes` (497 chars), its `uncertainty` (106) and a top-level
   entry (371), with `failed_research` a fourth wording. The worker's reading
   load is slice 8c's (P1-21 d).

## From slice 8d's closing run 1 (2026-11-20)

Run `20261120T075846Z-single-day-alt`, route 2, package 0.14.0. These findings
moved here from slice 8d's file before it closed (owner, 2026-11-20). They are **not yet
triaged**. Sorted by impact.

8. **The ranking keeps declined places, and the departure check miscounts.**
   At §4.1 the rider declined three sights (request v2). `rank-candidates` does
   not read `preferences.declined_places`, so the re-rank that a changed
   request obliges still ranked them 4, 6 and 7. `save-research-plan` took the
   next nine, and `research_departure_unexplained` fired on ranks 11 and 12,
   which were taken only because the plan skipped the declined three. The
   re-rank and the second `prefetch-references` bought nothing. This bears on
   item 4: a re-rank after a decline should cut the declined places, not repeat
   the fetch. The placement half — a declined place still placed as a stop — is
   slice 8d's finding 1.
9. **`plan_inputs_are_current` cannot be cleared on a legitimate path.** The
   rider added two stop lines after research (request v3). The research was
   ranked on request v2 and selection v1, and the plan was built on v3 and v2.
   Pałac Kornów, one of the new lines, was already a researched candidate, and
   the day's split did not change. Re-running research would have bought
   nothing, yet only a note could say so, and the warning stays. Open: whether
   the check should compare only the inputs research read, or accept a recorded
   reason. Measured in slice 8c (2.7c, 2026-11-21): comparing the request by
   the fields each kind reads clears none of the four recorded runs since
   11-18. In 8d's closing run (`20261120T075846Z-single-day-alt`) the stale
   request is also behind `stages-v1` and `stop-candidates-v1`, and v3's Pałac
   Kornów line added two km 91 shops to the selected day the ranking never saw
   (D-88), so a comparison by what each reader read would still warn there, and
   rightly.
10. **The sights worker read the brief's narrowed `claims` as a fault.** The
    plan asked for `identity`, `access` and `visit_forms`, because the rider
    wanted 5-min outdoor looks, not visits. The worker reported missing `hours`
    and `visit_minutes` as "a brief fault to fix": its definition lists those
    claims for the sights topic, and it does not defer to the brief's list. It
    was also not breadth-first (`worker_not_breadth_first`): Zamek w Żmigrodzie
    got a second retrieval while six candidates had none. This bears on items 2
    and 3, the claims per candidate and a first round by open claim.
11. **The worker contract's example invites an invalid `kind`.** The services
    worker wrote `kind: "shop"`, and `save-worker-result` refused the result
    until the worker rewrote it. The schema holds the enum, but
    `worker-result.example.json` shows only an `attraction` candidate. Item
    7(c) removes the error class, since the tool would then fill `kind` from the
    pass.

## Not decided

Its design, its order against 9 and 9a, and its *Done when* — a request-level
outcome would be a rider's stop whose hours research settles on the first
round, measured on route 1 with the same request.
