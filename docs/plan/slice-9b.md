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
   *Measure*, items 2 and 3 (testing § 7, *The worker benchmark, live*):
   both change the brief the code writes, so the constant cases' `brief`
   digest moves with them. Read `web_calls`, `retrievals_spent` and the S-7
   label (the fortress's hours, 0 of 3 on 2026-11-26) on `sights-constant`.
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
   *Measure* (testing § 7, *The worker benchmark, live*): `sights-constant` and `services-constant`,
   `writing_turn_output_tokens` and `output_tokens` before and after.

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
    *Measure* (testing § 7, *The worker benchmark, live*): `sights-constant`, `save_codes`
    for the order. The "brief fault" reading has no measure yet: it needs a
    label with a judge on the result's `failed_research` (§ 7, *Adding a
    case*).
11. **The worker contract's example invites an invalid `kind`.** The services
    worker wrote `kind: "shop"`, and `save-worker-result` refused the result
    until the worker rewrote it. The schema holds the enum, but
    `worker-result.example.json` shows only an `attraction` candidate. Item
    7(c) removes the error class, since the tool would then fill `kind` from the
    pass.
    *Measure* (testing § 7, *The worker benchmark, live*): `refused_saves` and `save_codes`.
    Route 1's services brief holds a café and a restaurant, no shop, so it
    cannot show this fault: a services case from route 2's brief is needed
    first (§ 7, *Adding a case*).

## From the prefetch format review (2026-11-21)

Measured offline on the recorded runs since 2026-11-18, with no worker run.
**Not yet triaged.**

12. **What the prefetch hands the worker, and what it is for.** The
    question was whether the website text should be raw, stripped (as now) or
    markdown. The measurements put the question elsewhere:
    - *The worker never sees a fetched page.* WebFetch converts the page to
      markdown and has a smaller model answer the worker's prompt. The worker
      gets that answer, 0.2–2.2 KB, about 1 KB typical. Searches cost the
      worker more than fetches: 2–5.5 KB each, 21 KB against 6 KB for sights in
      `20261121T192906Z`.
    - *Stripped text is the right form of a page.* Over 17 unique recorded pages,
      the raw HTML is 3.8 MB, the stripped text 135 KB and markdownify's output
      173 KB (+28%, nearly all link and image URLs). Markdown adds headings
      only: div-based hours grids are lost in both, and markdownify ran the
      cells together (ODIDO: `06:00 - 20:0006:00 - 20:00`). Main-content
      extraction (trafilatura) is 3.4× smaller than stripped text but dropped
      the hours on both Biedronka pages. The two JavaScript-only pages
      (Instagram, Facebook) give 0 bytes in every form.
    - *The website text earns little.* Each call fetched 10–13 websites, and a
      worker read 0–1 of the text files (2, 1 and 0 per run across the three
      2026-11-21 runs). Where one was read, its links pointed to the pages the
      worker fetched next (`spitzberg.pl/godziny-otwarcia/`,
      `hoteldebowy.pl/…/menu-tkalnia`).
    - *Claims citing a prefetch source:* sights 2–4 of 20–30 claims, services
      1–2 of 6–9. Of these, 0–3 per worker cite only prefetch. Their claim
      names were not counted.
    - *The cost is elsewhere.* A format change moves the worker's peak context
      (73–88k) by under 2%. The cost is in the writing call's reasoning (slice
      9c C-3).

    Besides the worker's input, the prefetch serves five other roles:
    - It narrows research at §4.1 through `first_line`.
    - It settles `identity` (D-76).
    - It meets a candidate's floor without spending the quota (D-77, D-80).
    - It records a source that code can check against a saved copy (D-80).
    - It decides the cluster representative, by tag, not by fetched data.

    The Wikipedia summaries carry those roles; the website text mostly does not.
    Options:
    - (a) *Prefetch narrows the candidates*, not only labels them: a summary
      showing a place as closed or ruined moves it down or out before
      selection. This needs a `D-` entry, because it moves a judgement into
      the funnel; D-11 holds if code reports and the coordinator decides.
    - (b) *Shrink the website side*: the brief carries its links and the lines
      around hours and price words, or no text at all, leaving pages to
      WebFetch. The raw response and its `Source` stay, for D-80's provenance
      and the floor.
    - (c) *Fetch fewer*: 3–5 of the 20 prefetched candidates reach the sights
      brief. This bears on items 1 and 4: fetch what the plan selects, or
      the ranking's top per category.

    Recommended: (b) and (c) within this slice, (a) as an open question.
    Unmeasured: whether page format changes how much a worker reasons. That
    needs slice 9's worker benchmark.

## From slice 8c's closing runs (2026-11-21)

Moved from the 8x register (owner, 2026-11-22), **to be clarified at this
slice's design**. Runs 1–3 are slice 8c's closing runs on package 0.23.7:
`20261121T181202Z-single-day` (route 1), `20261121T184954Z-single-day-alt`
(route 2) and `20261121T192906Z-single-day` (route 1).

Where an item above already holds the fault, the row is its evidence: X-32 is
item 4's, X-08 item 8's, X-01 item 9's, X-26 item 11's and 7(c)'s, X-06 items 3
and 10's, X-14 items 2 and 3's.

| Id | Issue | Runs | Note |
|---|---|---|---|
| X-01 | `plan_inputs_are_current` warns about `request-record-v1`. It reaches v1 only through v2's amend lineage and through `stop-candidates-v2`, an ancestor of the current v4. Re-running a step cannot clear it. | 1, 2, 3 | Fires on every run amended at §4.1. Known as P1-14, slice 9b item 9. In run 2 it warned on all three validations: the research plan was built on selection-v2 and request v4, and v5–v7 added only stop lines taken from that research, a speed and some minutes. In run 3 it warned on both plans, for the same reason: research was built on v3, and v4 and v5 added only stop lines and minutes. |
| X-04 | The path hook refused the services worker's read of `workers/prefetch-002.json`, although the brief names it as the prefetch document. | 1 | D-91 allows only the page texts. Not seen in run 2: services read only a page text. |
| X-05 | The research cap fell from 40 to 23 between research plan v1 and v2, with nothing spent: "17 of 23 retrievals allocated". | 1 | Checked 2026-11-22: as D-64 specifies, every saved plan's allocation counts, delegated or not, so the fix amends D-64. |
| X-06 | Both workers got `worker_not_breadth_first`, and sights got `worker_claim_below_bar`. | 1, 2, 3 | In run 2 only sights got it: the castle had a second retrieval while 6 candidates had none. No `worker_claim_below_bar`. In run 3 both workers got it: sights deepened the fortress before 7 candidates had one retrieval, services Przystań. Tu before abc. |
| X-07 | The services worker set `retrieved_at` to `2026-11-21T00:00:00Z` because it had no clock time. | 1, 2, 3 | An invented time where unknown belongs (D-04). In run 2 both workers wrote round times (`19:30:00Z`, `19:45:00Z`) and said in their reports that they were approximate. In run 3 sights wrote `00:00:00Z` on all six of its sources and services wrote `19:44` and `19:45`. |
| X-08 | `rank-candidates` on a request carrying `declined_places` still ranks them (Sitarz stays #2). They are refused only at `save-research-plan`. | 1 | — |
| X-14 | The sights worker never fetched the fortress's hours page, although the operator's home page linked to it. It spent retrievals on low-value places (Lapidarium, Miejsce Hrabiowskie), and the rider's key question stayed open. Both workers ran on `claude-haiku-5-5`. Whether that is the model or the brief (nothing marks which claim matters most) is not established. | 1, 2 | To be checked by slice 9's controlled research-worker tests, with the model as an axis. Not to be decided from a driven run. In run 2 (Haiku again) sights spent 6 of 12 retrievals on searches that found nothing, and Pałac Kornów got none (`quota_spent`). No candidate got hours or a visit length. Run 3 (Haiku again): the fortress operator's page gave the tour forms and a booking link, but no Sunday times or length. 6 of 12 sights found nothing (a pond, a viewpoint pavilion and an energy centre among them), and Jezioro Bielawskie got no retrieval (`quota_spent`). |
| X-23 | **The ranking hid what the rider asked for.** The rider's must-see, Twierdza Srebrna Góra, ranked 103 of 164. Kościół Pokoju w Świdnicy (UNESCO) was absorbed into `cluster-km-64-64.651`, represented by Stara synagoga. Both reached research only as departures the coordinator wrote. The top 12 held an unnamed-kind natural spot (Sitarz), a penance cross and two minor OSM objects with no web presence. | 3 | D-78 / D-87: a `mandatory_stops` place is not lifted by the ranking, and a cluster's representative is not its most notable member. |
| X-26 | **The services result was refused** over `candidates[*].kind` (`restaurant`, `shop`), which is outside the vocabulary (`food`, `resupply`, …). The coordinator relabelled it by `sed` and saved it again. | 3 | A worker-written field fixed by the coordinator. The example or the contract should show the vocabulary. |
| X-30 | **The date's trading rules are unknown to the code.** 22 Nov 2026 is a non-trading Sunday. OSM maps the Dino at km 34.1 as open Mon–Sun 06:00–23:00. The services worker established the closure from zielonalinia.gov.pl, but only for the three candidates it was given. | 3 | `hours` from OSM reads open on a day when the law closes most shops. |
| X-32 | **A re-rank refetches the whole prefetch, and a chain store's page is stored whole each time.** The re-rank after §4.1 required a second `prefetch-references` (`research_prefetch_other_ranking`), which fetched all 20 references again. marketdino.pl, linked from a Dino shop candidate, is stored twice at 834,554 bytes (`prefetch-raw-website-1-9-001.html`, `2-9-001.html`): 1.6 MB of the 6.1 MB prefetch layer, and about 25 of its 50 s. Run 2 holds the same page once. | 2, 3 | A cache across prefetch passes, as discovery has across runs, would answer the second pass. A chain's corporate site says nothing about one shop. |

## From slice 9a's triage (2026-11-22)

13. **Discovery's defaults** (owner, 2026-11-22: in V1, built here). The minor
    kinds kept on demand, the two name filters, and the rider told what is
    left out. What is decided, its measurements and the decisions it amends
    are docs/plan/engineering.md § *What discovery fetches by default*.

## To sync with slice 9 (2026-11-22)

Moved from slice 9's appendix (owner, 2026-11-22). Proposed, not decided.

- **Y-6. A worker change needs a baseline first.** Slice 9 task 6's baseline
  is recorded before an item here changes a worker. X-14 is that benchmark's
  seed label S-7, *the fortress's hours page is found*.
  *Recorded 2026-11-26* (0.33.2): task 6's over recorded traces in route 1's
  and route 2's `benchmark.json`, task 7's live in the four cases of
  `tests/fixtures/workers/`. S-7 was met in 0 of 3 live trials. Which case
  and measure each item reads: testing § 7, *What each kind of change should
  move*.

## From slice 8e's closing runs (2026-11-23)

The runs are slice 8e's two closing runs on package 0.31.0:
`20261123T200022Z-single-day-alt` (route 2) and
`20261123T204155Z-single-day` (route 1). Moved from the open-findings file,
now slice-9d.md (owner, 2026-11-23). Proposed, not decided.

### A grave or a stone cross weighs as a palace

- **What happens.** `weights.place_class` (`src/gpx_to_trip/weights.py`)
  makes every attraction with a `historic` tag a `sight` at 1.0, whatever its
  value; `MINOR_KINDS` (`src/gpx_to_trip/places.py`) cuts only
  `wayside_cross`, `wayside_shrine`, `memorial` and `artwork`. The ranking
  takes one candidate per span first, so the only place in a sparse span
  ranks ahead of the palaces of a dense one.
- **Case.** With `break_every.prefer: [attraction]` the 1-h rest went to Grób
  Powstańca Wielkopolskiego (`historic=tomb`, km 19.3) in stages v1 and to
  Krzyż Pokutny (`historic=stone`, km 85.4) in v2; the rider declined both.
  In the research ranking Grób is rank 3 of 77, ahead of every palace but the
  Żmigród ruins; in the 2026-11-18 runs on the same tags it was unranked, so
  a ranking change between then and 2026-11-20 moved it, not the data.
- **Cost.** The rider's first sight of the plan is its dullest stops, and a
  §4.1 round goes to declining them. The owner: "grób and Krzyż used to be
  much lower on list".
- **Fix.** A rule change: which `historic` values are a sight and which a
  glance, and whether a span's lone candidate outranks a denser span's best.
  A sweep over the recorded passes' `historic` values first.

### A worker writes a kind outside the vocabulary

- **What happens.** A worker's result is validated only by
  `save-worker-result`, after the worker has finished; the contract's schema
  in `workers/contract/` is not applied when the worker writes.
- **Case.** research-services wrote `kind: "shop"` for three candidates;
  `save-worker-result` refused, and the coordinator saved a repair
  (`research-services-plan-1-repair-1.json`, `shop` → `resupply`) beside it.
- **Cost.** One refused call and a repair each time, and the coordinator
  editing a worker's claim set by its own reading of the vocabulary.
- **Fix.** Local: the worker definition names the enum, or the contract's
  example carries one of each kind.

### A worker writes text where the contract allows a number

- **What happens.** The same gap as the kind above: the contract's schema is
  applied only at `save-worker-result`.
- **Case.** The first live sights trial of slice 9's worker benchmark
  (`sights-constant`, 2026-11-26): a claim's `value` held a sentence where
  the schema allows a number, and the save was refused (`invalid_plan`).
- **Cost.** In a run, a refused call and a repair, the coordinator editing a
  worker's claim.
- **Fix.** With the kind above: the worker definition or the contract's
  example says which claims take a number.
- **Measure** (testing § 7, *The worker benchmark, live*): `sights-constant`'s
  `refused_saves` and `save_codes`.

### The sights worker deepened before it went wide

- **What happens.** `worker_not_breadth_first` (warning): way/101874509 had a
  second retrieval while seven candidates had none.
- **Case.** Pałac Kornów got two searches; the viewpoints at km 2.1 and
  km 34.6, Sucha Wielka, Haukohl and Skarszyn one or none, and all five came
  back with nothing found.
- **Cost.** The quota goes to the rider's own stop first, and the candidates
  the rider was to choose from come back empty.
- **Fix.** None in code: the warning works. Whether a rider's stop may take
  its second retrieval first is the worker contract's.
- **Measure** (testing § 7, *The worker benchmark, live*): `sights-constant`'s `save_codes`.
  Every accepted live save on 2026-11-26 carried `worker_not_breadth_first`.
- **Seen again** in the second closing run: the fortress (the rider's stop)
  took a second retrieval while four candidates had none.

### A stop keeps its bare OSM name

- **What happens.** A stop takes its name from the pass or the merged
  candidate, which is the OSM `name`.
- **Case.** The Krzyżowa stop is "Pałac" (way/256692653) in the plan and in the
  report's *Verified and leads*, while its merged identity holds «Historic
  palace in Krzyżowa village» from the Wikipedia article «Pałac w Krzyżowej».
  `resolve-stops` also needed `settlement: Krzyżowa` and a settle, since two
  places in Krzyżowa are called «Pałac».
- **Cost.** The rider reads a stop that names nothing.
- **Fix.** A rule question: whether a confirmed identity's title may name a
  stop (D-41 keeps names from the merge, not a worker's string).

## Not decided

Its design, its order against 9, and its *Done when* — a request-level
outcome would be a rider's stop whose hours research settles on the first
round, measured on route 1 with the same request.
