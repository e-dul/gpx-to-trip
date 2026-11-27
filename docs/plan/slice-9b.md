# Slice 9b — discovery and ranking: what reaches research

**Status: not started; its items decided, its design not made** (owner,
2026-11-18). A placeholder holding the research-funnel findings of pass 8b-1
so they survive until the slice is designed. Its place in the sequence is
PLAN.md § Slice order.

**Rescoped** (owner, 2026-11-27): what research spends moved to slice 9e
(items 2, 3, 7, 10); this slice keeps what reaches research, the discovery
pass, the ranking and the prefetch, and takes slice 9d's #28.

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

Items 2, 3, 7 and 10, and the two findings on values outside the contract,
moved to slice 9e (owner, 2026-11-27): each cuts a worker's cost.

1. **Prefetch tops up the research plan's candidates** (P1-15). The ranking
   prefetch stays, because §4.1 shows its first lines; `save-research-plan`
   then fetches what its own candidates still lack before writing the briefs.
   In the run, Zamek w Bardzie (a cluster member) and Kościół Pokoju (cut out
   of reach) both carried an OSM `wikipedia` tag and arrived unfetched; the
   worker spent a retrieval on the Zamek summary.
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
## From slice 8d's closing run 1 (2026-11-20)

Run `20261120T075846Z-single-day-alt`, route 2, package 0.14.0. These findings
moved here from slice 8d's file before it closed (owner, 2026-11-20). They are **not yet
triaged**. Sorted by impact.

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

Where an item already holds the fault, the row is its evidence: X-14 is
slice 9e's items 2 and 3's. X-05, X-07 and X-30 moved to slice 9d as § 32 to
§ 34 (2026-11-27). X-01, X-04, X-08 and X-32 were merged into slice 9d's § 31,
§ 19, § 12 and § 22; X-06 and X-26 into the findings below (2026-11-27).

| Id | Issue | Runs | Note |
|---|---|---|---|
| X-14 | The sights worker never fetched the fortress's hours page, although the operator's home page linked to it. It spent retrievals on low-value places (Lapidarium, Miejsce Hrabiowskie), and the rider's key question stayed open. Both workers ran on `claude-haiku-5-5`. Whether that is the model or the brief (nothing marks which claim matters most) is not established. | 1, 2 | To be checked by slice 9's controlled research-worker tests, with the model as an axis. Not to be decided from a driven run. In run 2 (Haiku again) sights spent 6 of 12 retrievals on searches that found nothing, and Pałac Kornów got none (`quota_spent`). No candidate got hours or a visit length. Run 3 (Haiku again): the fortress operator's page gave the tour forms and a booking link, but no Sunday times or length. 6 of 12 sights found nothing (a pond, a viewpoint pavilion and an energy centre among them), and Jezioro Bielawskie got no retrieval (`quota_spent`). |
| X-23 | **The ranking hid what the rider asked for.** The rider's must-see, Twierdza Srebrna Góra, ranked 103 of 164. Kościół Pokoju w Świdnicy (UNESCO) was absorbed into `cluster-km-64-64.651`, represented by Stara synagoga. Both reached research only as departures the coordinator wrote. The top 12 held an unnamed-kind natural spot (Sitarz), a penance cross and two minor OSM objects with no web presence. | 3 | D-78 / D-87: a `mandatory_stops` place is not lifted by the ranking, and a cluster's representative is not its most notable member. |

## From slice 9a's triage (2026-11-22)

13. **Discovery's defaults** (owner, 2026-11-22: in V1, built here). The minor
    kinds kept on demand, the two name filters, and the rider told what is
    left out. What is decided, its measurements and the decisions it amends
    are docs/plan/engineering.md § *What discovery fetches by default*.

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
- **Seen earlier** (slice 8c's runs 1–3, X-06): both workers in runs 1 and 3,
  sights in run 2, the rider's fortress deepened first; sights also drew
  `worker_claim_below_bar` in run 1.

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


## From slice 9d: the Overpass review (2026-11-26)

### Discovery queries circles where boxes answer faster and miss less

- **What happens.** A category's corridor is a union of one `around` per
  thinned vertex per exact filter (D-11, D-51), bounded by statements per
  request (D-24). The server's cost follows the statement count, and above
  the query floor the vertices are spaced at 0.75 × radius, which leaves part
  of the radius uncovered (D-52's known limitation).
- **Case.** Benched on both example tracks (below): padded bounding boxes over
  5 km of track returned every object the circles did, in 25 comparisons out
  of 25. They also found places within the radius that the circles missed:
  `attraction` 12 on route 1 and 27 on route 2, `food` 9 and `overnight` 5 on
  route 1. They answered 1.3–5× faster for every category except
  `overnight` on route 1.
- **Cost.** Of a whole pass. The circles' figures are the package's own
  query construction; the times are the cold passes' live seconds per
  category, scaled by each category's measured box-to-circle ratio. Where a
  category was not benched, the ratio is that of the closest benched one:
  `toilets` as `water`, `supplies` as `food`, `natural` as `attraction`.

  | Route | Length | Circles: requests, statements, live s | Boxes 5 km: requests, statements, estimated s |
  | --- | --- | --- | --- |
  | route 1 (`single-day.gpx`, 2026-11-13) | 64.7 km | 10, 1970, 121 | 9, 630, ≈ 50 |
  | route 2 (`single-day-alt.gpx`, 2026-11-16) | 96.2 km | 11, 3051, 171 | 9, 900, ≈ 50 |

  `rest`, the slowest category, needs two requests today on both routes and
  one as boxes: it took 49 s and 69 s live, ≈ 11 and 15 s estimated. The
  saving grows with route length, which is what slice 10's multi-day routes
  multiply.
- **Fix.** A rule to design, not a local fix: it restates D-11 (the geometry),
  D-24 (the request bound becomes a box count, or an area), and D-52 (the query
  floor and its spacing go, since a box padded by the query radius covers it
  on any track shape). The open questions:
  - the segment length: fixed (5 km measured best overall; 10 km faster but
    up to 60% of the answer discarded), or derived from the radius;
    `overnight` at 4000 m is where a box's area outgrows its statements;
  - the local filter: an element kept by its centre's distance to the track,
    against D-52's centre tolerance; *centre outside*, an object the circles
    matched by a part, was 1 in all runs;
  - `discovery`'s check that the endpoint returned nothing outside what was
    asked: with boxes, places outside the radius are expected, so the check
    reads the box rather than the circle;
  - the request bound and the failure unit: one request per category is
    fewer failure points, but a larger loss when one fails;
  - every query's text changes, so every cache key does (D-20): one cold pass
    per track after the change.

  The declared timeout stays at 120 s (owner, 2026-11-26). It is decided
  after this, from live box durations: a full `rest` request took 104 s live
  against 28 s in the bench, and nothing is known yet of the box form's live
  factor.
- **Done when.** A discovery pass on each example route returns every place
  the circles' pass returned within each category's radius, plus those the
  circles missed. The pass's Overpass time falls on both routes, measured in a
  driven run's `overpass_query` events, not in the bench. `replay_versions.py`
  shows the differences in the places documents, and each one is a gained
  place.
- **Proposed home.** This slice (owner, 2026-11-27, from slice 9d #28), as a rule designed before it is built
  (AGENTS.md § Working approach): the rule in a sentence, a sweep over segment
  length and radius on both tracks, then a replay.

**Measured 2026-11-26.** `scripts/measure/bench_endpoints.py --geometry-form
around --geometry-form bbox --bbox-km KM`: the circles' first chunk at the budget, and boxes over the
same route span, each padded by the radius, one exact statement per filter
per box. `water` and `rest` at 1200 m (what D-52 sends them at), the rest at
their own radius. One reading each.

| Category @ m | single-day: circles s (statements) / 2 km / 5 km | single-day-alt: circles / 5 km / 10 km | Gained within radius (run 1 / run 2) |
| --- | --- | --- | --- |
| water @ 1200 | 20.8 (168) / 10.8 / 3.9 | 10.8 (267) / 2.5 / 1.4 | 0 / 0 |
| rest @ 1200 | 63.4 (336) / 32.9 / 14.8 | 30.9 (420) / 6.7 / 4.0 | 18 / 11 |
| food @ 1200 | 43.3 (280) / 26.9 / 12.8 | 27.5 (420) / 6.0 / 6.6 | 9 / 0 |
| attraction @ 2500 | 15.7 (135) / 15.1 / 7.1 | 18.5 (210) / 6.5 / 4.1 | 12 / 27 |
| overnight @ 4000 | 7.8 (170) / 16.9 / 14.6 | 12.5 (270) / 9.6 / 6.4 | 5 / 0 |

| Finding | Evidence |
| --- | --- |
| Boxes lose nothing the circles find | *missed* 0 in all 25 comparisons, both tracks |
| 5 km boxes are faster but for the widest radius on one track | 1.3–5× on both tracks; `overnight` @ 4000 slower on single-day (7.8 → 14.6 s), faster on single-day-alt (12.5 → 9.6 s) |
| Boxes find places within the radius the circles miss | `attraction` 12 and 27, `food` 9, `overnight` 5: the D-52 gap at 0.75 × r spacing. `rest` and `water` gains are within 1200 m, not their own radius |
| The cost is transfer, discarded locally | at 5 km, 0–28% of an answer outside the radius (`overnight` single-day-alt 39 of 67); at 10 km up to 60% |
| Cost no longer follows statements | 10 km beat 5 km except `food`; `overnight` @ 4000 ran slower in fewer statements than the circles: area and density, not statement count |
| `overpass-api.de` is 6–9× slower, boxes too, same objects | 140-statement budget: `rest` circles 9.6 / 58.0 s, boxes 3.9 / 36.0 s; `attraction` boxes 7.2 / 55.2 s; circles 502. Equal digests on every pair answered |
| `ovp.dresel.systems` lags | `timestamp_osm_base` 2026-11-24T21:21:23Z against `overpass-api.de`'s 2026-11-26T13:15:02Z |

## Not decided

Its design, its order against 9, and its *Done when* — a request-level
outcome would be a rider's stop whose hours research settles on the first
round, measured on route 1 with the same request.
