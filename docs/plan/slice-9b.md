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

Evidence and the triage are in docs/plan/pass-8b-1.md P1-15–P1-21 until that
file is emptied; what each item needs is restated here so it does not depend
on it.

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

## Not decided

Its design, its order against 9 and 9a, and its *Done when* — a request-level
outcome would be a rider's stop whose hours research settles on the first
round, measured on route 1 with the same request.
