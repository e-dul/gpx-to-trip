# The layout of a run

What each file in a run directory holds, and which tool or agent writes it. A
planning agent reads it to know what a document is before opening one; the
order in which a run writes them, with their sizes, is
docs/development/architecture.md § The flow of a run.

Every path a run holds, with what writes it. Derived from a closed single-day
run of 32 artifacts (`20261103T173718Z-single-day`), which is where the
counts in the per-category rows come from: five categories over that track
needed seven query chunks. `<track>` is the track filename slugified,
`<category>` one of `CATEGORIES`, `<chunk>` the chunk index within a category.

A run directory is not tracked and may be deleted at any time, so this table
is the durable statement of the layout and `manifest.json` is not: the
manifest lists the same paths as bare filenames with no writer and no
description.

| Path | Writer | Holds |
|---|---|---|
| `manifest.json` | `new-run`, refreshed by every tool that writes | Run id, times, `tool_version`, source commit and dirty flag, status, the two inputs, and the artifact listing |
| `events.jsonl` | `cli.app`, automatically for every call | One event per tool call: arguments, duration, response size, status, issue codes, and `replayed` naming a test's recordings where a call was answered from them (D-100) — plus one `overpass_query` event per category chunk, with each attempt it took and that attempt's outcome (D-21) |
| `notes.md` | the agent, via `append-note` | Why a decision was made, what was rejected, what is unresolved |
| `dialogue.jsonl` | `scripts/runtime/export_dialogue.py`, run by the skill before the close | The session's rider and planner text, one `{ts, role, text}` row per block, replaced where the export runs again; by hand for a session that ended unclosed (D-97). A closed run gets it beside, `<run>-dialogue.jsonl`, as runs 1–3 of 0.23.7 hold theirs |
| `report-v<N>.md` | `save-report`, then the agent in place | The §9 report. `save-report` assigns the version and writes what code owns — the required notice, the section headings, and a header naming the plan version and the documents that version was built from — leaving a marker per section for the prose (D-16). A plan version with no passing verdict is `report_plan_unvalidated` (D-66) |
| `input/<request>.json` | `new-run`, copied | A request file the rider wrote, where there was one; most runs are opened with a track alone |
| `input/request-record-v<N>.json` | `save-request` | The request §1 established, with the rider's own words per field, the labelled assumptions, and what is still open — one version per correction (D-42); an `--amend` version names the one it amends in `derived_from` |
| `input/<track>.gpx` | `new-run`, copied | The track, copied so the run survives an edit to the original |
| `route/profile-<track>.json` | `inspect-route --run` | The per-kilometre elevation profile: ascent and descent per bin, flat where elevation is missing, and the coverage that says where that is (D-09) |
| `places/query-<category>-<chunk>-<NNN>.overpassql` | `find-places-along-route` | The query as sent, so what was asked can be read without re-asking |
| `places/raw-<category>-<chunk>-<NNN>.json` | `find-places-along-route` | The Overpass response body, unaltered |
| `places/places-<NNN>.json` | `find-places-along-route` | Every candidate kept: position along the route, offset from the track, the tags it matched on and those in `KEPT_TAGS` — plus the per-category summary the response carries, including each category's longest gap and which other categories cover it (D-35) |
| `places/sources-<NNN>.json` | `find-places-along-route` | One source record per query, including the queries that returned nothing |
| `places/route-bins-<NNN>.json` | `find-places-along-route` | The joined per-kilometre table: candidate counts per category and terrain, with no time: the trip's pace is applied by `route_view` where the request is known (D-23). `<NNN>` is the call, and the track it was built from is in the manifest row rather than in the name (D-22). Terrain is recomputed here rather than read from `route/`, so this step does not depend on `inspect-route` having run |
| `places/ranking-v<N>.json` | `rank-candidates` | A revision over the discovery pass in its row: per research topic over one day, every place with its rank or the cut's reason, the clusters, the services' triggers from the selected day and its thin stretches (D-88), and the pass-by list (D-78) |
| `stops/stop-candidates-v<N>.json` | `resolve-stops`, then `save-stop-candidates` or `settle-stop` | One candidate per request line §3.1 read: the line verbatim, the agent's reading, the outcome (a place, a position, or unresolved with the options it considered), the request version and the pass it was resolved against (D-55). `-v1` is the tool's match; a later version is the agent's choice or a re-run against a newer request |
| `plans/day-<n>-judgement.json` | the agent | The day's date, assumptions, uncertainties, overnight area, `boundary_reason` and provisional state: what no tool can calculate (`schema --model day-judgement`). It belongs in the run, not in a scratch directory: it is the input the day's prose rests on, and `save-plan --judgement` records the path it was given |
| `stages/stages-v<N>.json` | `propose-stages` | Every stage variant for the whole route and what they were computed from: the request version, the pass and the route table read, the trip's pacing, the minimum days per hard limit, the day counts tried, the overnight areas, the route view at the trip's pace and its density windows, each stored once (D-94). Each variant's days are `DayPlan`s carrying their load, violations and placed stops, with its `day_characteristics` and its verdict; one variant is area-based (D-57, D-58). A revision: a new proposal replaces the current one |
| `stages/selection-v<N>.json` | `select-variant` | The variant planning continues with, the agent's reason, and what each other variant gives up (`StageSelection`). Its row names the proposal chosen from (D-59). A revision: a new choice replaces the current one |
| `stages/adjustment-v<N>.json` | `adjust-variant` | §6's adjustments to the selected variant — every decline, settle and move, the whole set (`StageAdjustment`). Not the variant they produce: a reader applies them again from what the row names, the selection and the research merge read (D-60, D-94). A revision: a new draft replaces the last |
| `validation/validation-<NNN>.json` | `validate-plan --run` | One verdict on a plan version the run saved: the plan's path, the overall status and every check. Its row's `derived_from` names the plan version it checked, which is how `save-report` finds it (D-66) |
| `plans/plan-v<N>.json` | `save-plan` | One plan version; the version is assigned by the tool and never overwritten (D-13). A plan built from a selection records the proposal's pacing once (D-94). Its row names the request record and the stop candidates it answers, then the selection it was built from, and its adjustment where there is one, or its days, and any judgements laid over them (D-56, D-59, D-60) |
| `workers/contract/worker-result.schema.json` | `save-research-plan` | The `WorkerResult` schema a worker writes against, written once per run from the code; the brief names it so a worker need not read the models (D-64) |
| `workers/contract/worker-result.example.json` | `save-research-plan` | A valid `WorkerResult` built from the models, showing every field a worker writes: the shape to copy, the schema beside it to consult (D-79) |
| `workers/prefetch-<NNN>.json`, `workers/prefetch/prefetch-raw-<kind>-<call>-<fetch>-<NNN>.*`, `workers/prefetch/prefetch-text-<kind>-<call>-<fetch>-<NNN>.md` | `prefetch-references` | One call: each fetch of a ranked candidate's own reference with its first line, a `Source` per fetch, the failures and the elapsed time; each raw response unaltered; and a website's readable text with its links, for the worker to read (D-80). A file is named for its fetch, as its source id `prefetch-<call>-<fetch>` is, so a page several candidates share is one file under no one candidate's ref |
| `workers/brief-<worker>-v<N>.json` | `save-research-plan` | One per delegated topic, derived from the plan in its row with the ranking, the prefetch and the merged candidates it read: what the worker is to settle about which place, and nothing about why (D-79) |
| `workers/inbox/<worker>-plan-<v>.json` | a worker | A worker's raw result, at its brief's `output_path`: listed in `artifacts`, with no document row, and read as a result by nothing but `save-worker-result` (D-17). Never edited: a repair is a new file beside it (D-96). Runs before 0.29.0 hold these beside the run, in `<run>-results/` |
| `workers/research-plan-<NNN>.json` | `save-research-plan` | A numbered call: a later plan spends what the earlier left rather than replacing it (D-64, D-71), and the plan's `version` is the number in its name. Its row names the discovery pass and the earlier plans. One run's retrieval cap distributed across topics: the day, the span, the cap with its reason, and per topic the worker that owns it, its depth, its quota, its claims and its candidate list, each candidate named and positioned from the run's newest discovery pass rather than retyped (D-36) |
| `workers/worker-result-<worker>-<NNN>.json` | `save-worker-result`, or `save-research-plan` for a topic it gave no candidates (D-70) | One call per worker, the worker the discriminator; its row names the research plan it answers. One validated worker result: candidates with their OSM references, sources, uncertainties, and unsuccessful searches, plus any discovery-register record a citation resolved against, copied in verbatim (D-41) |
| `workers/merged-candidates-v<N>.json` | `merge-research` | A revision over the results it read, every one of them and the plans and pass it used in its row's `derived_from`. Every worker result joined on the OSM reference: one candidate per place, named and positioned from the discovery pass the response names, with each worker's finding against the claims its topic was given (D-37) |
| `exports/day-<n>-<NNN>.gpx` | `export-days` | One GPX per riding day, cut at recorded track points (D-07). `<NNN>` is the export call; the destination is always the run's own `exports/`, and the boundaries come from the run's current plan version unless `--boundaries-km` overrides them |
| `exports/exports-<NNN>.json` | `export-days` | What that export call did: the boundaries, which of the two sources they came from, and the plan version it read them from |

The table describes the layout as the tools write it today.
