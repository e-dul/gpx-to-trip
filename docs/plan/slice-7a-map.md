# Slice 7a task 1 — the dependency and flow map

**Status: drafted 2026-11-07. The test is cancelled, so this file is the whole
of task 1.** task 1 asked for two maps and one test; the test was held back so
the map could be analysed first, and on 2026-11-09 it was cancelled outright
(docs/plan/slice-7a.md task 1). Nothing is frozen around the map, and
§ *What the test will hold, once it is written* stands as a record of what was
decided and not built.

**Parts 5 and 6 are read against the pre-1.2v procedure.** docs/trip-planning/procedure.md
was revised the day after this file was drafted. S3, S4, D3, D4 and D5 describe
a §4/§6 division the revision replaces; docs/plan/slice-x.md is where that
revision's implications are gathered, and its § *What slice-7a-map.md found and
this file does not carry* is the triage of what here it does not take up.

## How it was derived

Both maps are read out of the source, not out of the documentation: the module
graph by walking every `ast.Import`/`ast.ImportFrom` in `src/gpx_to_trip/*.py`
and resolving the relative ones, the artifact graph by locating every
`run.write_json`/`run.write_text`/`write_gpx` call and every argument that names
a path. That matters because the point of the task is to find where
docs/development.md § The package and the code disagree, and a map built by
reading the prose cannot.

## Part 1 — the module dependency map

The graph is **acyclic**, and every edge runs from a higher level to a lower
one. Level is the longest path to a leaf, not a layer anyone declared.

| Level | Modules | Imports from |
| --- | --- | --- |
| 0 | `geo`, `result`, `models`, `hours`, `runs` | nothing in the package |
| 1 | `gpx_io`, `places`, `request`, `schedule`, `cli_support` | level 0 only |
| 2 | `route`, `overpass`, `assemble`, `day`, `validate`, `research` | levels 0–1 |
| 3 | `stops`, `overpass_cache` | levels 0–2 |
| 4 | `cli_route`, `cli_places`, `cli_day`, `cli_plan`, `cli_run` | levels 0–3 and `cli_support` |
| 5 | `cli` | the five `cli_<group>` modules, plus `cli_support`, `gpx_io`, `result`, `runs` |

Edges as the code has them:

| Module | Imports (internal) |
| --- | --- |
| `geo`, `result`, `models`, `hours`, `runs` | — |
| `gpx_io` | `geo` |
| `places` | `geo` |
| `request` | `models`, `result` |
| `schedule` | `models`, `result` |
| `cli_support` | `result` |
| `route` | `geo`, `gpx_io`, `result` |
| `overpass` | `geo`, `places` |
| `overpass_cache` | `overpass` |
| `assemble` | `models`, `result`, **`schedule`** |
| `day` | `geo`, `gpx_io`, `result`, `schedule` |
| `validate` | `models`, `result`, `schedule` |
| `research` | `models`, `places`, `result` |
| `stops` | `day`, `geo`, `gpx_io`, `hours`, `models`, `places`, `result`, `schedule` |
| `cli_route` | `cli_support`, `geo`, `gpx_io`, `models`, `result`, `route`, `runs` |
| `cli_places` | `cli_support`, `geo`, `gpx_io`, `models`, `overpass`, `overpass_cache`, `places`, **`research`**, `result`, `runs`, `schedule`, `stops` |
| `cli_day` | `assemble`, `cli_support`, `day`, `geo`, `models`, `places`, **`research`**, `result`, `runs`, `schedule`, `stops` |
| `cli_plan` | `cli_support`, `geo`, `gpx_io`, `models`, `research`, `result`, `runs`, `schedule`, `stops`, `validate` |
| `cli_run` | `cli_support`, `models`, `request`, `result`, `runs` |
| `cli` | `cli_day`, `cli_places`, `cli_plan`, `cli_route`, `cli_run`, `cli_support`, `gpx_io`, `result`, `runs` |

### Where it disagrees with docs/development.md § The package

Three disagreements, none of them a cycle and none of them a violation of the
stated direction — which is the finding: **the direction held, and the table
drifted anyway.** Nothing checks the table.

| # | The table says | The code does | Severity |
| --- | --- | --- | --- |
| M1 | `assemble` depends on `models`, `result` | it also imports `schedule` (`ride_position`, to place a stop in the day's riding time) | the table understates a real edge |
| M2 | `stops` depends on `hours` | correct, and it is the **only** importer of `hours`. The table's § *stops* paragraph says `hours` is a leaf like `geo`; true, but a leaf with one consumer | accurate, worth stating |
| M3 | `research` is listed with `cli_<group>`'s generic rule | `research` is imported by three `cli_` groups (`cli_day`, `cli_places`, `cli_plan`), not one. The table's prose names `overpass` as the module with a single `cli_` consumer and says nothing about `research` | the generic rule covers it, but the reader cannot see the fan-out |

Also recorded, because the table does not say it and a change breaks it:
`gpx_io` is imported by `cli` itself (for `GpxError` in the exception mapping),
so `cli` is not purely an assembler of the five groups.

### Reverse dependencies — what a change can reach

| Module | Importers |
| --- | --- |
| `result` | 15 modules — everything but `geo`, `models`, `hours`, `runs`, `gpx_io`, `places`, `overpass`, `overpass_cache` |
| `models` | 11 |
| `geo` | 10 |
| `schedule` | 7 (`assemble`, `day`, `stops`, `validate`, `cli_day`, `cli_places`, `cli_plan`) |
| `gpx_io` | 7 |
| `runs` | 6 (`cli` and all five groups) |
| `cli_support` | 6 |
| `places` | 5 (`overpass`, `research`, `stops`, `cli_day`, `cli_places`) |
| `research` | 3 |
| `stops` | 3 |
| `day` | 2 (`stops`, `cli_day`) |
| `overpass` | 2 (`overpass_cache`, `cli_places`) |
| `assemble`, `hours`, `overpass_cache`, `request`, `route`, `validate` | 1 each |

`validate` having exactly one importer (`cli_plan`) and `assemble` exactly one
(`cli_day`) is the shape the registers will have to account for: the two
modules that decide whether a plan is sound are each reachable from one command
only.

## Part 2 — the `places` measurement

Task 1 asks for a measurement rather than a reading of the file.
`places.py` is 1207 lines and 46 top-level names. Partitioning them by the
consumer that needs them gives three clusters:

| Cluster | Lines | What it is | Consumed by |
| --- | --- | --- | --- |
| **A — the category vocabulary and one survey** | 466 | `Category`, `CATEGORIES`, `TagFilter`, `place_from_element`, `KEPT_TAGS`, `within_radius`, `dedupe`, `vertex_spacing_for`, `CategoryResult`, `PlaceSurvey`, `Gap`/`GapCoverage`/`gaps`/`longest_gap`/`gap_coverage`, `is_sheltered` | `cli_places` (all of it), `overpass` (`Category` alone) |
| **B — what a candidate is worth** | 178 | `Place`, `candidate_weight`, `CandidateWeight`, `CANDIDATE_WEIGHTS`, `is_researched`, `identifying_tags`, `place_label`, `bin_candidate_weights` | `stops`, `research`, `cli_day`, `cli_places` |
| **C — the route table and the density rule** | 377 | `RouteBin`, `RouteBinTable`, `route_bins`, `DERIVED_COUNTS`, `DensityBin`, `density_bins_from_rows`, `DensityWindow`, `DensityBinScore`, `DensityScan`, `density_scan`, `density_windows` | `cli_places` (`route_bins`), `cli_day` (`density_scan`, `density_bins_from_rows`) |

**14 cross-cluster references, and 11 of them are to two value types.** The
full list:

- A→B, 7 references, every one of them to `Place`.
- B→A, 2 references, both to `Category` (`identifying_tags`, `place_label`).
- C→A, 2: `DERIVED_COUNTS`→`is_sheltered`, `route_bins`→`CategoryResult`.
- C→B, 2, both `Place`.
- B→C, 1: `bin_candidate_weights`→`DensityBin`.

**The verdict the measurement gives: three modules over one leaf, not one
module and not three.** Move `Place`, `Category`, `CATEGORIES`, `TagFilter`,
`CategoryResult` and `is_sheltered`/`SHELTER_TAGS` into a types leaf and
12 of the 14 edges disappear. What is left is two edges: `identifying_tags`
and `place_label` reading `Category` (which the leaf absorbs too), and
`bin_candidate_weights` reading `DensityBin` — the one genuine ordering
question, and it has one consumer (`cli_day`), so it can live in the bins
module without anyone importing backwards.

That makes the split **acyclic without a compatibility shim**, which is the
thing docs/plan/engineering.md § *Code structure* could not establish by
reading the file. It is still not slice work by that section's own test — it
ends in no run — and this file does not do it; it records that the split is
available and what it costs.

Two names the measurement found on the way, both for task 7 or for a deletion:

- **`density_windows` (places.py:776) has no caller in `src/`.** Only
  `tests/test_places.py` references it. It is the pre-`density_scan` form of
  the same rule.
- **`gap_coverage` and `is_sheltered` are internal only**, reached from
  `PlaceSurvey` and `DERIVED_COUNTS` respectively. Neither is part of the
  module's surface, and a split should not promote them to one.

## Part 3 — the artifact flow map

Every path below is relative to the run directory. `--run` is how a command
learns the directory; a command given no `--run` writes nothing (`inspect-route`
with neither `--run` nor `--profile-out` says so as `profile_detail_not_persisted`).

| Command | Reads | Writes |
| --- | --- | --- |
| `new-run` | the request and track given on the command line, **copied** rather than referenced | `manifest.json`, `input/<request>`, `input/<track>`, and the empty `input/`, `exports/`, `workers/` |
| `save-request` | a request record on the command line | `input/request-record-<n>.json` |
| `inspect-route` | the GPX | `route/profile-<track-slug>.json`, or `--profile-out` |
| `find-places-along-route` | the GPX; the Overpass endpoint or `--cache-dir` | `places/places.json`, `places/sources.json`, `places/query-<category>-<chunk>.overpassql`, `places/raw-<category>-<chunk>.json`, `places/route-bins-<track-slug>.json` |
| `save-research-plan` | a research plan; `places/places.json` | `workers/research-plan-<n>.json` |
| `save-worker-result` | a worker result; `places/places.json`, `places/sources.json` | `workers/<worker-slug>-<n>.json` |
| `merge-research` | `workers/<worker>-*.json`, the newest `workers/research-plan-*.json`, `places/places.json` | `workers/merged-candidates-<n>.json` |
| `evaluate-day` | the GPX, figures on the command line, and **`--stop-addition FILE`, a stop document** ([cli_day.py:103](../../src/gpx_to_trip/cli_day.py#L103)) | **nothing** |
| `propose-areas` | `places/route-bins-*.json`, `places/places.json` | `plans/areas-<category>.json` |
| `match-stops` | an `evaluate-day` response **as a file**, `--stop` documents, `places/places.json`, the newest `workers/merged-candidates-*.json` | `plans/day-<n>-stops.json` |
| `assemble-day` | an `evaluate-day` response as a file, `--stops` documents (the `match-stops` artifact, areas), a `--judgement` document | `plans/day-<n>-v<version>.json` |
| `save-plan` | a plan document, `--day` files | `plans/plan-v<version>.json` |
| `validate-plan` | a plan document, `--worker-result` files | nothing |
| `export-days` | the GPX, boundaries on the command line | `--out-dir/<prefix>-<n>.gpx` |
| `append-note` | — | `notes.md` |
| `close-run` | `manifest.json` | `manifest.json` |
| `schema` | — | nothing |

Every write also appends to `events.jsonl` and refreshes `manifest.json`'s
artifact listing.

The chain, with the joins that matter:

```
input/<track>.gpx ─┬─> inspect-route ──> route/profile-<slug>.json
                   ├─> find-places-along-route ──> places/places.json ─┐
                   │                               places/sources.json │
                   │                               places/route-bins-<slug>.json ─┐
                   ├─> evaluate-day ──> (envelope only, no artifact) ──┐          │
                   └─> export-days ──> exports/<prefix>-<n>.gpx        │          │
                                                                       │          │
places/places.json ──> save-research-plan ──> workers/research-plan-<n>.json      │
                  └──> save-worker-result ──> workers/<worker>-<n>.json           │
                                                   └──> merge-research ──> workers/merged-candidates-<n>.json
                                                                                  │          │
   (evaluate-day envelope) + places.json + merged-candidates ──> match-stops ──> plans/day-<n>-stops.json
                           route-bins + places.json ──> propose-areas ──> plans/areas-<category>.json
                                                                                  │          │
   (evaluate-day envelope) + day-<n>-stops.json + areas-*.json + judgement ──> assemble-day ──> plans/day-<n>-v<v>.json
                                                                 └──> save-plan ──> plans/plan-v<v>.json
                                                                           └──> validate-plan (+ workers/<worker>-*.json)
```

### What the flow map shows

| # | Finding | Where it lands |
| --- | --- | --- |
| F1 | **`evaluate-day` writes no artifact, and two later commands require its response as a file.** `match-stops` and `assemble-day` both take it as a positional path, and `assemble-day` reads every figure of a day out of it. So the one document the day's arithmetic rests on exists only because the caller redirected stdout. The name is not unchosen — `.claude/skills/plan-trip/SKILL.md` § 6 prescribes `<run>/plans/day-<n>-schedule.json` and says why — but **no code holds it**: `assemble-day` warns only that an input is outside the run (`day_input_outside_the_run`), never about where inside it or under what name. This is the mechanism behind P5, and it is why F2 and S4 are possible | P5, and the §9 evidence rule |
| F2 | **Two writes are not distinguished by what distinguishes the call.** `plans/areas-<category>.json` ignores `--core-factor`, `--allowance-min` and `--look-min`, so a second `propose-areas` at a different core factor destroys the first; `plans/day-<n>-stops.json` ignores `--reach-budget-m`, `--target`, `--date` and `--research`, so a rematch destroys the evidence of the first match. Against this, `assemble-day`, `save-plan`, `save-research-plan`, `merge-research` and `save-worker-result` all version or count | P5 exactly |
| F3 | **Three commands default to the run's own newest input silently.** `match-stops --research`, `merge-research --research-plan` and `propose-areas --bins` each fall back to the newest matching artifact. The response records the path used, so a run can be read back, but the *choice* is not an issue anywhere — a stale merged-candidates file is read without a word | task 3's register: a decision with no check that sees it |
| F4 | **`validate-plan` and `evaluate-day` are the two commands that write nothing.** For `validate-plan` that is the §8 contract. For `evaluate-day` it is F1 | — |
| F5 | **`places/places.json` is the single join for everything downstream of discovery** — five commands read it, and four of them refuse without it. It has no version, and that is held by a refusal rather than by a name: [cli_places.py:211](../../src/gpx_to_trip/cli_places.py#L211) refuses a second search while any `places/` artifact exists, and `--replace-places` is the deliberate override that then rewrites the document every later artifact was derived against. L-09 is the run that cost. So the join is protected where `plans/day-<n>-stops.json` and `plans/areas-<category>.json` are not (F2) — the same risk, answered in one place and not the other two | task 3, and slice 7c's immutability entry |
| F6 | Not a flow finding but found while reading the writers: **seven sites coerce an unknown to zero, and one of them reaches a reported figure.** The real one is the density rule, [places.py:714–728](../../src/gpx_to_trip/places.py#L714): an unknown bin count reads as `0` in the core test, in the window extension test and in the window's `total` and `weighted` sums, so `DensityWindow.count` can span bins whose count is unknown and is reported as a measured count — only the per-bin `role: "unknown"` in `DensityScan` says otherwise. Narrow: [cli_day.py:688](../../src/gpx_to_trip/cli_day.py#L688) and [:765](../../src/gpx_to_trip/cli_day.py#L765) report `per_km` as `0.0` for a zero-span window. **Not defects**, on a second reading: [schedule.py:578](../../src/gpx_to_trip/schedule.py#L578) and [:582](../../src/gpx_to_trip/schedule.py#L582) sit behind a guard that returns `ascent_m: None` when any leg inside the stretch is unmeasured, so the `or 0.0` is unreachable as a default and only reads like one; `assemble.py:222` and `research.py:576` are sort keys and report nothing | docs/plan/slice-7c.md, as one entry |

## What the test will hold, once it is written

Deliberately not written yet. What the map says it should assert, so the
decision is recorded before the code:

1. **The level order above.** An import from a module at level *n* to one at
   level ≥ *n* fails, computed from the graph rather than from a hand-written
   allowlist, so the test cannot drift from the map the way the table did.
2. **`overpass` and `overpass_cache` are imported by `cli_places` alone**, which
   is what keeps the suite runnable offline.
3. **Nothing in the package imports `cli`**, and no `cli_<group>` imports
   another.
4. **The table in docs/development.md § The package is the fixture.** The test
   should read it, not restate it — otherwise there are two maps again, and M1
   is what happens to the one nothing checks.

## Part 4 — the class map

**80 classes in `src/gpx_to_trip/`, in 18 modules.** The responsibility column
is what the class is *for*, not what it holds; the relations column is
composition only (`→` holds, `←` is held by), derived from the field
annotations rather than from the prose, which is why `Category` shows no
holder: `CATEGORIES` is a dict literal and no annotation names it.

Four kinds, and the kind is load-bearing:

- **contract** — a `StrictModel` (pydantic, unknown fields rejected). These and
  only these cross a tool boundary, and `schema --model` publishes them.
- **value** — a frozen dataclass. Internal, never serialised except through a
  `to_dict` the class owns.
- **error** — an exception.
- **service** — a mutable object with behaviour (three of them, all at the
  edges: the parser, the two caches).

### Level 0 — the leaves

#### `result` — the response envelope

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `Issue` ([result.py:34](../../src/gpx_to_trip/result.py#L34)) | value | One thing worth the caller's attention: `code`, `severity`, `message`, `detail`. The single wire format for a route finding, a schedule violation and a failed check alike | ← `Result`, `RouteSummary`, `DaySpan`, `StopPlan`, `DaySchedule`, `AssembledDay`, `Placed`, `Merge`, `RequestReview`, `ResearchPlanReview` — **10 holders, the most-held class in the package** |
| `Result` ([result.py:98](../../src/gpx_to_trip/result.py#L98)) | value | What every subcommand returns. `status` and `exit_code` are derived in `from_issues`, never passed | → `Issue` |

#### `models` — every contract that crosses a boundary

The request, in §1 order:

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `StrictModel` ([models.py:36](../../src/gpx_to_trip/models.py#L36)) | contract | The base that rejects unknown fields, so a misspelled key is an error and not a silent loss | ← base of the 24 below |
| `DailyLimits` ([models.py:102](../../src/gpx_to_trip/models.py#L102)) | contract | One riding day's preferences and hard limits, kept distinct | ← `TripRequest` |
| `TripRequest` ([models.py:115](../../src/gpx_to_trip/models.py#L115)) | contract | The rider's request: route, dates, limits, interests, mandatory stops, locked decisions | → `DailyLimits`; ← `RequestRecord`, `Plan` |
| `RequestRecord` ([models.py:165](../../src/gpx_to_trip/models.py#L165)) | contract | The request *plus where every value came from* — `stated`, `assumed`, `open_questions`. The one thing a `TripRequest` cannot say afterwards (D-42) | → `TripRequest`; ← `RequestReview` |

Evidence:

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `Source` ([models.py:237](../../src/gpx_to_trip/models.py#L237)) | contract | One external source actually consulted, with its status, tier and the claim it covers | ← `Plan`, `WorkerResult` |

One stop, which is where the contracts are densest — seven classes for one stop
because the three criteria of D-40 are each recorded as figures:

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `NearestCandidate` ([models.py:330](../../src/gpx_to_trip/models.py#L330)) | contract | The closest discovered place of one category to a stop that stayed a position — the negative result, kept | ← `StopSearch` |
| `StopSearch` ([models.py:371](../../src/gpx_to_trip/models.py#L371)) | contract | What was looked for at an unfilled stop and not found, including what was *not* searched | → `NearestCandidate`; ← `PlannedStop` |
| `StopWeight` ([models.py:422](../../src/gpx_to_trip/models.py#L422)) | contract | What a candidate was worth, and which components said so | ← `StopPlacement` |
| `StopHours` ([models.py:438](../../src/gpx_to_trip/models.py#L438)) | contract | What the run's own mapped hours say about the moment the day arrives | ← `StopPlacement` |
| `StopPlacement` ([models.py:476](../../src/gpx_to_trip/models.py#L476)) | contract | The three criteria one stop was placed against, as figures, plus `placed_by: rule \| decision` (D-40) | → `StopWeight`, `StopHours`; ← `PlannedStop` |
| `StopSpan` ([models.py:556](../../src/gpx_to_trip/models.py#L556)) | contract | The area a stop covers when it is a stretch of route rather than a point | ← `PlannedStop`, `StopAlternative` |
| `StopAlternative` ([models.py:583](../../src/gpx_to_trip/models.py#L583)) | contract | A stop that could *replace* another, never one taken as well | → `StopSpan`; ← `PlannedStop` |
| `PlannedStop` ([models.py:606](../../src/gpx_to_trip/models.py#L606)) | contract | A stop placed in the schedule with the time it consumes, and all of its evidence | → `StopSearch`, `StopPlacement`, `StopSpan`, `StopAlternative`; ← `DayPlan` |

The plan:

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `OvernightArea` ([models.py:660](../../src/gpx_to_trip/models.py#L660)) | contract | A suggested overnight **area** — never a property, price or booking | ← `DayPlan`, `DayJudgement` |
| `DayPlan` ([models.py:674](../../src/gpx_to_trip/models.py#L674)) | contract | One riding day: span, figures, stops, overnight, assumptions, and whether it is provisional | → `PlannedStop`, `OvernightArea`; ← `Plan`, `AssembledDay` |
| `Plan` ([models.py:706](../../src/gpx_to_trip/models.py#L706)) | contract | A versioned trip plan, carrying its own request and its own sources (D-13) | → `TripRequest`, `DayPlan`, `Source` |
| `DayJudgement` ([models.py:1000](../../src/gpx_to_trip/models.py#L1000)) | contract | What a day carries that no tool can calculate: the date, the assumptions, the uncertainties, the overnight area, provisional or not. It arrives separately *because* it is not computable | → `OvernightArea`; root |

Research, in the order the §5 funnel runs:

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `ResearchCandidate` ([models.py:840](../../src/gpx_to_trip/models.py#L840)) | contract | One place a topic is to research, identified as *discovery* identified it — so a finding can be joined back | ← `ResearchTopic` |
| `ResearchTopic` ([models.py:879](../../src/gpx_to_trip/models.py#L879)) | contract | One purpose, one worker, its own depth and its own retrieval quota | → `ResearchCandidate`; ← `ResearchPlan` |
| `ResearchPlan` ([models.py:921](../../src/gpx_to_trip/models.py#L921)) | contract | How one run's research is distributed **before any of it is spent**, with the cap and the reason for it | → `ResearchTopic`; ← `ResearchPlanReview` |
| `Candidate` ([models.py:730](../../src/gpx_to_trip/models.py#L730)) | contract | One option a worker returned, before the coordinator selects | ← `WorkerResult` |
| `WorkerResult` ([models.py:970](../../src/gpx_to_trip/models.py#L970)) | contract | The structured result of one bounded research task: candidates, sources, uncertainties, failed research, retrievals spent | → `Candidate`, `Source`; root |
| `CandidateFinding` ([models.py:773](../../src/gpx_to_trip/models.py#L773)) | contract | What one worker returned about one place, against the claims it was asked for | ← `MergedCandidate` |
| `MergedCandidate` ([models.py:798](../../src/gpx_to_trip/models.py#L798)) | contract | One place with every worker's findings joined on its OSM reference, and `name_from` saying whose name it carries | → `CandidateFinding`; ← `MergedCandidates`, `Merge` |
| `MergedCandidates` ([models.py:825](../../src/gpx_to_trip/models.py#L825)) | contract | The run's research joined into the one list the coordinator selects from | → `MergedCandidate`; root |

#### `geo` — the arithmetic everything rests on

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `Point` ([geo.py:25](../../src/gpx_to_trip/geo.py#L25)) | value | One track point; elevation optional and often absent | ← `Track`, `Chunk` |
| `BoundingBox` ([geo.py:34](../../src/gpx_to_trip/geo.py#L34)) | value | A track's extent. **The only class in the package with no docstring** | root |
| `ElevationStats` ([geo.py:42](../../src/gpx_to_trip/geo.py#L42)) | value | Ascent, descent, extremes, *and the noise threshold that produced them* — the figure is never reported without its threshold | root |
| `ProfileBin` ([geo.py:159](../../src/gpx_to_trip/geo.py#L159)) | value | Elevation change over one stretch, carrying both its own ascent and the cumulative ascent to its end | ← `ElevationProfile`, `RouteBin` |
| `ElevationProfile` ([geo.py:218](../../src/gpx_to_trip/geo.py#L218)) | value | How a route's climbing is distributed along it; `coarsen` merges bins by addition so totals survive (D-09) | → `ProfileBin`; ← `RouteSummary` |
| `TrackPosition` ([geo.py:418](../../src/gpx_to_trip/geo.py#L418)) | value | Where something sits in relation to the track: `at_km`, `offset_m`, `point_index` | root |

#### `hours` and `runs`

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `Verdict` ([hours.py:75](../../src/gpx_to_trip/hours.py#L75)) | value | What one `opening_hours` value says about one moment, **and why** — `unknown` where the syntax is not implemented, never a partial belief (D-40) | ← `StopMatch` |
| `Run` ([runs.py:49](../../src/gpx_to_trip/runs.py#L49)) | value | A run directory and its subdirectories; the only writer of artifacts, events and notes | root — filesystem-only, imports nothing in the package |

### Level 1

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `GpxError` ([gpx_io.py:15](../../src/gpx_to_trip/gpx_io.py#L15)) | error | A GPX file that cannot be read or holds no usable track. Mapped to an envelope in `cli` | — |
| `Track` ([gpx_io.py:20](../../src/gpx_to_trip/gpx_io.py#L20)) | value | A flattened track — every segment of every track in file order — retaining the segment counts so `route` can report gaps | → `Point`; root |
| `SpeedModel` ([schedule.py:64](../../src/gpx_to_trip/schedule.py#L64)) | value | Distance and ascent → riding time, and the assumptions it did it on | root |
| `Leg` ([schedule.py:100](../../src/gpx_to_trip/schedule.py#L100)) | value | One stretch of a riding day with the climbing recorded *inside* it | ← `DaySpan` |
| `RestModel` ([schedule.py:129](../../src/gpx_to_trip/schedule.py#L129)) | value | A day's riding → its rest and meal stops (A-12, D-14) | root |
| `StopPlan` ([schedule.py:189](../../src/gpx_to_trip/schedule.py#L189)) | value | The rest and meal stops derived for one day, with the activity it was derived from and the rounding it cost | → `Issue`; root |
| `StopAddition` ([schedule.py:674](../../src/gpx_to_trip/schedule.py#L674)) | value | Stop time added **beside** the budget, and what placed it | root — P1's subject: `_decided_arrival` does not count these |
| `DaySchedule` ([schedule.py:707](../../src/gpx_to_trip/schedule.py#L707)) | value | The computed time budget for one riding day — 21 fields, and `ascent_known` so an unknown ascent is visible rather than absent | → `Issue`; root, and the response `evaluate-day` returns without writing (F1) |
| `JsonArgumentParser` ([cli_support.py:41](../../src/gpx_to_trip/cli_support.py#L41)) | service | An `ArgumentParser` whose usage error arrives in the response envelope instead of on stderr | — |

#### `places` — 13 classes, and the three clusters of Part 2

Cluster A, the category vocabulary and the survey:

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `Category` ([places.py:34](../../src/gpx_to_trip/places.py#L34)) | value | What one category looks for and how far from the route it may be | held only by the `CATEGORIES` literal; read by `overpass`, `stops`, `research` |
| `Place` ([places.py:297](../../src/gpx_to_trip/places.py#L297)) | value | One place found near the route, positioned against it, with its retained tags | ← `CategoryResult`, `Discovered`, `StopMatch`, `DecidedStop` — **the type 7 of the 14 cross-cluster references point at** |
| `Gap` ([places.py:334](../../src/gpx_to_trip/places.py#L334)) | value | A stretch with no place of one category found near it | root |
| `GapCoverage` ([places.py:353](../../src/gpx_to_trip/places.py#L353)) | value | What *another* category found inside a gap this one reports | root, internal to `PlaceSurvey` |
| `CategoryResult` ([places.py:413](../../src/gpx_to_trip/places.py#L413)) | value | What the pass established about one category — including `error`, so a failed query is not an empty result | → `Place`; ← `PlaceSurvey` |
| `PlaceSurvey` ([places.py:1074](../../src/gpx_to_trip/places.py#L1074)) | value | Everything the discovery pass established for one route; writes `places/places.json` | → `CategoryResult`; root |

Cluster B, what a candidate is worth:

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `CandidateWeight` ([places.py:808](../../src/gpx_to_trip/places.py#L808)) | value | One candidate's weight with the tags that produced it | ← `StopMatch.weight()`; mirrors the `StopWeight` contract |

Cluster C, the route table and the density rule:

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `DensityBin` ([places.py:565](../../src/gpx_to_trip/places.py#L565)) | value | One stretch and what was counted in it, **for density alone** | root; the one B→C reference (`bin_candidate_weights`) |
| `DensityWindow` ([places.py:592](../../src/gpx_to_trip/places.py#L592)) | value | A stretch dense enough in one category to be spent time in — a run of route, not a table row. `per_km` is `None` for a zero span | ← `DensityScan`; mirrors the `StopSpan` contract |
| `DensityBinScore` ([places.py:633](../../src/gpx_to_trip/places.py#L633)) | value | One kilometre with the figures the rule computed for it and the `role` it played | ← `DensityScan` |
| `DensityScan` ([places.py:656](../../src/gpx_to_trip/places.py#L656)) | value | Every window the rule considered **and what it decided about each** — the rejected ones kept as a measured negative | → `DensityWindow`, `DensityBinScore`; root |
| `RouteBin` ([places.py:908](../../src/gpx_to_trip/places.py#L908)) | value | Terrain, candidate density and accrued stop time over one stretch | → `ProfileBin`; ← `RouteBinTable` |
| `RouteBinTable` ([places.py:942](../../src/gpx_to_trip/places.py#L942)) | value | Every bin of a route with what discovery found in each; writes `places/route-bins-<slug>.json` | → `RouteBin`; root |

### Level 2

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `RouteSummary` ([route.py:49](../../src/gpx_to_trip/route.py#L49)) | value | The deterministic summary of one GPX track — 21 fields, elevation coverage reported apart from the totals | → `ElevationProfile`, `Issue`; root |
| `DaySpan` ([day.py:35](../../src/gpx_to_trip/day.py#L35)) | value | One day's distance and ascent **however they were obtained**, with `source` saying which | → `Leg`, `Issue`; root |
| `AssembledDay` ([assemble.py:53](../../src/gpx_to_trip/assemble.py#L53)) | value | One built day plus what assembling it found, including `dropped_fields` — a dropped field is listed, never dropped quietly | → `DayPlan`, `Issue`; root |
| `CheckResult` ([validate.py:55](../../src/gpx_to_trip/validate.py#L55)) | value | The outcome of one check, as `pass`/`warn`/`fail`; `to_issue` converts it to the wire format | ← `ValidationReport` |
| `ValidationReport` ([validate.py:78](../../src/gpx_to_trip/validate.py#L78)) | value | The combined outcome of validating one plan | → `CheckResult`; root |
| `RequestReview` ([request.py:40](../../src/gpx_to_trip/request.py#L40)) | value | A request record and what is wrong with it; `refused` is the gate `save-request` applies (D-42) | → `RequestRecord`, `Issue`; root |
| `ResearchPlanReview` ([research.py:79](../../src/gpx_to_trip/research.py#L79)) | value | A research plan with its candidates resolved, and what is wrong with it | → `ResearchPlan`, `Issue`; root |
| `Researched` ([research.py:375](../../src/gpx_to_trip/research.py#L375)) | value | Which places a run's research settled something about and which it did not — `without_a_source` is the second list on purpose | root |
| `Merge` ([research.py:479](../../src/gpx_to_trip/research.py#L479)) | value | Every worker's findings joined on the places the run discovered; `refused` when a candidate names a place the run never found | → `MergedCandidate`, `Issue`; root |

#### `overpass` — the only networked module

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `OverpassError` ([overpass.py:76](../../src/gpx_to_trip/overpass.py#L76)) | error | A query that could not be completed | base of the two below |
| `OverpassRateLimited` ([overpass.py:84](../../src/gpx_to_trip/overpass.py#L84)) | error | Refused under the server's per-IP rate limit — distinct because the caller's answer differs | → `OverpassError` |
| `OverpassUnavailable` ([overpass.py:88](../../src/gpx_to_trip/overpass.py#L88)) | error | No answer twice: overloaded, or unreachable from here | → `OverpassError` |
| `CachedResponse` ([overpass.py:93](../../src/gpx_to_trip/overpass.py#L93)) | value | A response a cache held, **with the time it was actually fetched** — so a cached answer's age is knowable | root |
| `ResponseCache` ([overpass.py:100](../../src/gpx_to_trip/overpass.py#L100)) | protocol | What `fetch_cached` needs of a cache and nothing more — which is what lets `overpass_cache` sit above `overpass` without `overpass` knowing it | implemented by `MemoryCache`, `FileCache` |
| `FetchResult` ([overpass.py:126](../../src/gpx_to_trip/overpass.py#L126)) | value | One answer and whether it came from the network or a cache | root |
| `Chunk` ([overpass.py:147](../../src/gpx_to_trip/overpass.py#L147)) | value | One stretch of route queried in a single request, so one failure does not cost the route | → `Point`; root |

### Level 3

| Class | Kind | Responsibility | Relations |
| --- | --- | --- | --- |
| `MemoryCache` ([overpass_cache.py:75](../../src/gpx_to_trip/overpass_cache.py#L75)) | service | A cache for the length of the process | implements `ResponseCache` |
| `FileCache` ([overpass_cache.py:112](../../src/gpx_to_trip/overpass_cache.py#L112)) | service | Entries as one JSON document each under `root` | implements `ResponseCache` |
| `StopPosition` ([stops.py:117](../../src/gpx_to_trip/stops.py#L117)) | value | Where a rule placed a stop, and what kind of stop it is | ← `StopMatch` |
| `StopMatch` ([stops.py:135](../../src/gpx_to_trip/stops.py#L135)) | value | What a discovered place did or did not establish at one stop's position — including `nearest` and `taken_elsewhere`, the negatives. Builds the `StopPlacement` contract in `placement()` | → `StopPosition`, `Place`, `Verdict`; ← `Placed` |
| `Discovered` ([stops.py:360](../../src/gpx_to_trip/stops.py#L360)) | value | The places a run found **with the radius each category was searched at**, so an absence can be qualified | → `Place`; root |
| `DecidedStop` ([stops.py:688](../../src/gpx_to_trip/stops.py#L688)) | value | A stop a *decision* placed, with the place the run's own data holds for it and the document it came from | → `Place`; ← `Placed` |
| `Placed` ([stops.py:703](../../src/gpx_to_trip/stops.py#L703)) | value | Every stop of one day after one placement pass — rule-placed and decision-placed together, on the same three criteria (D-40) | → `StopMatch`, `DecidedStop`, `Issue`; root, and what writes `plans/day-<n>-stops.json` |

### What the class map shows

| # | Finding | Where it lands |
| --- | --- | --- |
| C1 | **The dataclass/contract boundary is crossed by four mirror pairs, each converted by hand**: `CandidateWeight`→`StopWeight` ([stops.py:199](../../src/gpx_to_trip/stops.py#L199) **and** [stops.py:895](../../src/gpx_to_trip/stops.py#L895) — the same conversion written twice), `hours.Verdict`→`StopHours` ([stops.py:1081](../../src/gpx_to_trip/stops.py#L1081)), `DensityWindow`→`StopSpan` ([cli_day.py:683](../../src/gpx_to_trip/cli_day.py#L683)), `CheckResult`→`Issue` ([validate.py](../../src/gpx_to_trip/validate.py)). Only the last is a named method on the class. A field added to one side is silently absent on the other | task 3, and slice 7c's schema entry |
| C1b | **One contract is constructed in the CLI layer and nowhere else**: `StopSpan` at [cli_day.py:683](../../src/gpx_to_trip/cli_day.py#L683). Every other `StrictModel` is built inside the package. docs/development.md's rule that a handler is prose and parsing is not broken by it, but the span a stop carries is then shaped by `propose-areas` rather than by the module that owns spans | task 3 |
| C2 | **Four classes describe a day and none holds another**: `DaySpan` (how far), `DaySchedule` (how long), `DayJudgement` (what no tool can say), `DayPlan` (the result). The join happens in `assemble_day` from three documents, which is exactly why `assemble-day` exists — and why F1's missing schedule artifact is load-bearing | task 2 |
| C3 | **Five classes identify a place and each identifies it differently**: `Place` (`osm_type`+`osm_id`+`at_km`+`offset_m`), `ResearchCandidate` (the same, required), `Candidate` (optional OSM reference), `MergedCandidate` (optional, plus `name_from`), `NearestCandidate` (no OSM reference at all — `category`+`name`+`source_id`). The merge refuses on a reference the run never discovered, so the optionality in `Candidate` is where an unjoinable finding enters | task 3; `selected_by` on `ResearchCandidate` is already slice 7c's |
| C4 | **`Issue` has ten holders and `Place` four; nothing else exceeds two.** Those two types are the package's real coupling, and an import-direction test does not see it — a change to either reaches almost everything while every import stays legal | the test's limits, stated |
| C5 | **45 of the 80 are roots** — held by nothing — and 35 of those are a value or a contract rather than an exception, a protocol or a service; each is what some function returns. That is the shape the package is supposed to have, and it means the class map and the flow map are the same map read two ways: a root class is a tool response or an artifact | — |
| C6 | **`BoundingBox` ([geo.py:34](../../src/gpx_to_trip/geo.py#L34)) is the only class with no docstring.** Every other one states its responsibility, which is the reason this part of the map could be read out of the source at all | a one-line fix |
| C7 | **`ResponseCache` is the only Protocol**, and it is what keeps the one networked module from depending on the cache that wraps it. It is the pattern the `places` split of Part 2 does *not* need — the split comes out acyclic on a types leaf alone | Part 2's verdict |

## Part 5 — the flow SKILL.md requires, and what Part 3 was missing

Part 3 was read out of the code, so it holds only the edges a command makes.
`.claude/skills/plan-trip/SKILL.md` prescribes a flow with **twelve more nodes
and three loops**, and most of the missing nodes are documents the agent writes
by hand: **a flow map built from the code cannot see the half of the run that no
tool writes**, and that half is where the figures a plan rests on are assembled.

**Those nodes were already documented, and this part should have started from
that.** docs/development.md § runs § *The layout of a closed run* lists every
path a run holds with what writes it, the hand-written ones included, derived
from a closed run of 32 artifacts. Reading it afterwards changed two rows below
and found a third thing: it names one node this file had missed —
`plans/day-<n>-schedule-with-visit.json` — and **its own `evaluate-day` row is
stale**, saying the tool *"takes a derived budget or a stated one and not a
derived budget plus an addition, so adding a visit means restating the whole
stop budget"*, which `--stop-addition`
([cli_day.py:103](../../src/gpx_to_trip/cli_day.py#L103)) and D-38 contradict.
That is M1 again in the other direction: the layout table is a map nothing
checks either.

### The nodes no command writes

| Node | Written by | Read by | Named where |
| --- | --- | --- | --- |
| `<record.json>` | the agent, from the rider's own words | `save-request` | SKILL § 1. **Location unspecified** — only the `input/request-record-<n>.json` it becomes is in the run |
| `<run>/plans/day-<n>-schedule.json` | **a shell redirect** of `evaluate-day` | `match-stops`, `assemble-day` | SKILL § 6, which names the path and says why `plans/` and not the run root; docs/development.md § runs lists it |
| `<run>/plans/day-<n>-schedule-with-visit.json` | **a second shell redirect** of `evaluate-day`, re-run with a visit's time | `assemble-day` | **docs/development.md § runs only.** SKILL § 7 requires the re-run (loop 1) and names no path for it |
| `<run>/plans/day-<n>-judgement.json` | the agent — the date, assumptions, uncertainties, overnight area, provisional | `assemble-day --judgement` | SKILL § 7, which requires it inside the run |
| `<run>/plans/day-<n>-visit.json` | the agent | `match-stops --stop` **and** `evaluate-day --stop-addition` | SKILL § 6 and § 7 |
| `<research-plan.json>` | the agent, selecting from `places/places.json` | `save-research-plan` | SKILL § 4a. Location unspecified |
| the worker's result | a research worker, **deliberately outside the run** | `save-worker-result` | SKILL § 4b: a worker writing into `<run>/workers/` is the one thing the boundary exists to prevent |
| `<draft.json>` | the agent; its `request` is **copied back out of** `input/request-record-<n>.json` | `save-plan` | SKILL § 7. Location unspecified |
| `<run>/report.md` | the agent, by hand | nobody | SKILL § 9. **The only artifact the Done-when list requires that no command writes and no check reads** |
| `<run>/notes.md` | `append-note` | nobody | write-only; five phases are prescribed (`request`, `discovery`, `research`, `schedule`, `validation`) |
| `<run>/events.jsonl` | every command, via [cli.py:121](../../src/gpx_to_trip/cli.py#L121) | nobody in `src/` — `Run.events()` has no caller outside tests | SKILL § Done when checks it by eye |
| `places/places.json`, read **back** | — | the agent, for §4a candidate selection and for each category's `longest_gap_covered_by` | SKILL § 4a |
| `workers/research-plan-<n>.json`, read **back** | — | the agent, to compose both briefs "read back from the research plan rather than composed afresh" | SKILL § 4b |

### The loops

Part 3's chain is a line. The prescribed flow is not:

1. **`evaluate-day` runs at least twice for one day, and the second run is
   mandatory.** Once for the figures (§ 5), once redirected to
   `plans/day-<n>-schedule.json` (§ 6), and again whenever a visit was added:
   *"If you added a visit after evaluating, re-run `evaluate-day` with its time
   and assemble from that response"* (§ 7), because `assemble-day` fails when
   the stops total more than the schedule's own stop time covers.
2. **`match-stops` runs again when a stop is decided on**, with `--stop`.
3. **`validate-plan` at exit 3 sends the agent back to `assemble-day` and
   `save-plan`**, which version; the schedule redirect does not.

### What the comparison shows

| # | Finding | Where it lands |
| --- | --- | --- |
| S1 | **Four commands make `--run` optional, and they are exactly four of the commands whose events the Done-when list requires**: `inspect-route` ([cli_route.py:96](../../src/gpx_to_trip/cli_route.py#L96)), `evaluate-day` ([cli_day.py:126](../../src/gpx_to_trip/cli_day.py#L126)), `validate-plan` ([cli_plan.py:887](../../src/gpx_to_trip/cli_plan.py#L887)), `export-days` ([cli_plan.py:958](../../src/gpx_to_trip/cli_plan.py#L958)). `cli_support.add_run_option`'s docstring gives the reason — an exploratory call outside a run is legitimate — and it is a good reason. The consequence is that SKILL.md's *"a call without it did not happen as far as the run is concerned"* is a rule only the agent keeps, on the four calls where forgetting it is invisible | task 3: a decision with no check that sees it |
| S2 | **`export-days --out-dir` is required, unchecked, and can write the day's GPX anywhere** while `<run>/exports/` — which Done-when requires to hold one GPX per riding day — stays empty. `assemble-day` has `day_input_outside_the_run` for its *inputs*; nothing is the equivalent for this output, and the run would record the export event with a path outside itself | a check; sits with P5 |
| S3 | **The schedule redirect is the one unversioned document in a chain of versioned ones**, and the two documents disagree on whether loop 1 even writes a second file. `save-request`, `save-research-plan`, `save-worker-result`, `merge-research`, `assemble-day` and `save-plan` all version or count. `plans/day-<n>-schedule.json` is a fixed name written by a shell redirect; docs/development.md § runs says the re-run goes to `day-<n>-schedule-with-visit.json` *"and both responses stay, because the first is where the derivation is"*, while SKILL § 7 — the file the agent actually follows — requires the re-run and names no second path. So whether the mandatory re-run destroys the schedule the first `match-stops` resolved against depends on which document was read, and `plans/day-<n>-stops.json` (F2, also fixed-name) may then belong to a schedule the run no longer holds. **Nothing in code holds either convention** | **P5, and it is the strongest case in it** |
| S4 | **A day's figures can be assembled from a schedule that is not the day's.** `assemble-day` reads every figure from the document it is given and checks only that the stops fit the schedule's stop time. With both the schedule and the stops artifact at fixed names and rewritten by loop 1, the pairing of the two is held by nothing — and SKILL.md § 7's *"Pass the schedule the day actually holds"* is the only statement of the requirement | task 3; the check belongs with P5 |
| S5 | **The tool's own help and SKILL.md give different instructions for the visit document.** [cli_day.py:111](../../src/gpx_to_trip/cli_day.py#L111) says of `--stop-addition` that *"the same file goes to `assemble-day --stops`"*; SKILL.md § 6 says *"do not pass the visit document to `assemble-day` as well: this call's artifact already carries it."* Both are right about their own path — the help assumes the visit did not go through `match-stops --stop`, SKILL.md assumes it did — and neither says which path it is describing. The outcomes differ by a stop placed in the day twice | task 2, which has to state the two paths; then one of the two texts is wrong and gets fixed |
| S6 | **`report.md` is the deliverable and the only required artifact outside the tool chain.** Nothing writes it, nothing reads it, and no check sees it, while §9's labelling rule — every statement marked source-reported, calculated, estimated, model recommendation, unverified or user-supplied — applies to it alone. pass 2's wrong published arrival time was a figure in this file | P3 and P6: the projection exists so a report can be written without reprocessing |
| S7 | **Eight of the twelve nodes are written by hand, and three of those have no prescribed location at all** — see § *The hand-written nodes* below. Two commands persist the path of such a document into the run, and only one of them warns: `assemble-day` records all three of its input paths and raises `day_input_outside_the_run` ([cli_day.py:461](../../src/gpx_to_trip/cli_day.py#L461)), while `save-request` writes `source: str(args.record)` ([cli_run.py:252](../../src/gpx_to_trip/cli_run.py#L252)) into `input/request-record-<n>.json` — the path of the one document whose location nothing prescribes — and says nothing | task 2; the warning's coverage is a register row |
| S8 | **`notes.md` and `events.jsonl` are write-only inside the package**, and both are load-bearing in Done-when. The spend figures, the cached-answer ages and the per-call `duration_ms` a reader is told to check are all read by eye. P7's `runtime_s`/`tokens` lands in the same place | P6, P7 |

### The hand-written nodes

Eight of Part 5's twelve nodes are produced outside the tool chain. `notes.md`
and `events.jsonl` are written by commands, and the two read-back edges are
reads, not nodes — which is why the count here is eight and not twelve.

| Node | Written by | Location | Prescribed where | Path persisted into the run? |
| --- | --- | --- | --- | --- |
| `<record.json>` — the drafted `RequestRecord` | the agent, from the rider's own words | **unspecified** | SKILL § 1 names the artifact it becomes, not where the draft lives | **yes, unwarned** — `save-request` writes `source: str(args.record)` ([cli_run.py:252](../../src/gpx_to_trip/cli_run.py#L252)) |
| `<research-plan.json>` — the budget distribution | the agent, selecting from `places/places.json` | **unspecified** | SKILL § 4a | no |
| `<draft.json>` — the plan draft, carrying `title` and the request copied back out of `input/request-record-<n>.json` | the agent | **unspecified** | SKILL § 7 | no |
| the worker's result | `research-sights` / `research-services` | **a scratch path outside the run**, and no path beyond that | SKILL § 4b, which gives the reason: a worker writing into `<run>/workers/` is what the boundary exists to prevent | no — `save-worker-result` writes a checked copy and does not record where the original was |
| `<run>/plans/day-<n>-schedule.json` | a **shell redirect** of `evaluate-day` | prescribed, inside the run | SKILL § 6, with the reason a day's documents do not sit at the run root | yes — `assemble-day` records it, and warns only if it is outside the run |
| `<run>/plans/day-<n>-judgement.json` | the agent — date, assumptions, uncertainties, overnight area, provisional | prescribed, inside the run | SKILL § 7 | yes, as above |
| `<run>/plans/day-<n>-visit.json` | the agent | prescribed, inside the run | SKILL § 6 and § 7; read by `match-stops --stop` **and** `evaluate-day --stop-addition` (S5) | yes, as above, when passed to `assemble-day --stops` |
| `<run>/report.md` | the agent, by hand | prescribed, inside the run | SKILL § 9 | n/a — nothing reads it (S6) |

Three of the eight are the §9 labelling rule's whole surface at once: the
report, the judgement and the visit are where a figure can be stated without a
tool having produced it. The other five are inputs a tool validates.

## Part 6 — what data each step uses (task 2)

docs/trip-planning/procedure.md § How to read a step makes **Takes**, **Gives**,
**Code owns**, **Agent owns** and **Not settled here** the contract.
`.claude/skills/plan-trip/SKILL.md` says which part of it runs and with which
commands, and that *"where the two disagree, the procedure wins and this file is
wrong."* This part puts the two beside the code: per step, the artifacts it
reads, what it writes, the decision it makes and on what — and, where they
differ, what the procedure assigns to code against what code performs.

**The numbering does not line up, and that is worth stating once.** SKILL.md
runs seven of the ten steps (§1, §2, §3, §5, §6, §8, §9) in eleven numbered
sections of its own:

| SKILL step | Procedure step | Commands |
| --- | --- | --- |
| 0. Open the run | none — § Working notes | `new-run` |
| 1. Establish the request | §1 | `save-request`, `append-note` |
| 2. Inspect the route | §2 | `inspect-route` |
| 3. Discover places | §3 | `find-places-along-route` |
| 4a/4b/4c. Research | §5 | `save-research-plan`, `save-worker-result`, `merge-research` |
| 5. Assemble the schedule | §6 | `evaluate-day` |
| 6. Resolve the breaks | §6 | `evaluate-day` (redirected), `match-stops`, `propose-areas` |
| 7. Build each day, then save the plan | §6, **and §9's persistence** | `assemble-day`, `save-plan` |
| 8. Validate | §8 | `validate-plan` |
| 9. Export and report | §9 | `export-days`, `report.md` by hand |
| 10. Close the run | none — § Working notes | `close-run` |
| — | §4, §7, §10 | not run; SKILL § *What this skill does not do* |

Three consequences: **§6 is three SKILL steps**, which is why a day's figures
pass through four documents before reaching a plan; **§9's persistence runs
inside SKILL step 7, before §8 validates**, so the plan version is written and
then validated rather than the reverse the procedure's *"Takes: the validated
plan"* implies; and **the run's own lifecycle is outside the numbered
contract**, so `close-run --status complete | abandoned` — a judgement — has no
step that states its criteria.

### Step 0 — open the run (no procedure step)

| | |
| --- | --- |
| **Reads** | the track, and `--request` where the rider wrote one; both **copied** into `input/` rather than referenced |
| **Writes** | `manifest.json`, `input/<track>`, `input/<request>`, the empty `input/`, `exports/`, `workers/` |
| **Decision** | none in code. The run slug and whether a run is `complete` or `abandoned` at the end are the agent's, on no recorded criterion |
| **Code performs** | the copy, the timestamped id, `source_commit`/`source_dirty` passed in by `cli_run` |

### Step §1 — establish the request

| | |
| --- | --- |
| **Reads** | the rider's own words — **not an artifact**. `schema --model trip-request`, `schema --model request-record` as the contract |
| **Writes** | `input/request-record-<n>.json`, one per version the rider corrected |
| **Code performs** | `review_request` and D-42's refusal of a value nothing accounts for; the track resolving to a readable file; `TripRequest.start_time_for` resolving a day's start from the default and its overrides |
| **Agent decides** | preference vs hard limit — **on the rider's own wording**, quoted into `stated`; ask vs carry a labelled assumption — on *"critical enough to ask or small enough to carry"*, which names no threshold; whether the request is coherent enough to proceed — no criterion recorded anywhere |
| **Not settled here** | where a named stop sits (§3); the day count (§4) |

Two of §1's **Code owns** clauses have no code:

- *"deriving day dates from the start date."* `request.py:231` warns
  `request_has_no_start_date` and nothing derives a date. `DayPlan.date`
  arrives from the hand-written `day-<n>-judgement.json`, so a date the
  procedure assigns to calculation is in practice a judgement.
- *"deriving which kinds of place the request implies from its interests,
  limits and mandatory stops."* Nothing in `src/` does this. SKILL § 3 assigns
  it to the agent instead — *"`attraction` where the request shows an interest
  in sights"* — with the criterion stated as *search what the day turns on*.

### Step §2 — inspect the route

| | |
| --- | --- |
| **Reads** | `input/<track>.gpx` only |
| **Writes** | `route/profile-<slug>.json` (full resolution); the response carries the summary, the coarse profile and the findings |
| **Code performs** | every figure, the noise threshold reported with the ascent, elevation coverage apart from the totals, which stretches have no elevation at all |
| **Agent decides** | whether the track is usable as a backbone — **on the response's own findings**: recording gaps, several tracks in one file, no elevation anywhere; and whether the track plausibly is the trip described, which is raised as a question, not settled |

Two more **Code owns** clauses with no code, both for the same reason:

- *"whether the track returns to where it started."* `RouteSummary` carries
  `start` and `end` coordinates and nothing compares them.
- *"the mechanical contradiction check — the route's length and climbing
  against the recorded hard limits."* **`inspect-route` never receives the
  request**, so this check cannot exist in this step. It exists one step later
  and against a different subject: `schedule.evaluate_day` checks a day's
  limits, and `validate._check_hard_limits` checks the plan's. SKILL § 2 assigns
  the route-level contradiction to the agent — *"If the route total already
  breaks a hard limit… Report it; do not plan around it (R-02)."*

### Step §3 — discover places along the route

| | |
| --- | --- |
| **Reads** | the track; the category list, chosen by the agent; `--cache-dir` where a query was already asked |
| **Writes** | `places/places.json`, `places/sources.json`, `places/query-<category>-<chunk>.overpassql`, `places/raw-<category>-<chunk>.json`, `places/route-bins-<slug>.json` |
| **Code performs** | the queries, the chunking against `--query-budget` (D-24), dedup, positions along the track, the gaps over the whole route, `longest_gap_covered_by`, one source record per retrieval, and the refusal of a second search (D-22, L-09) |
| **Agent decides** | which categories — on *what the day turns on*, with an unsearched category staying visible by name (D-25); `--refresh` — on whether the day turns on something that may have changed; `--replace-places` — on whether the earlier answer is meant to go; and whether an empty answer is believed, on the endpoint's own status page |

**§3's named-constraint half is not built.** The step's **Gives** promises *"a
position for each named constraint that could be matched and a named unresolved
constraint for each that could not"*, and **Code owns** *"the unambiguous name
matches"*. `mandatory_stops` appears in `src/` only in `models.py` (validation)
and `request.py` (provenance): **nothing ever matches a rider-named place to a
discovered one**, and none of `validate`'s 16 checks reads `mandatory_stops`,
`interests` or `locked_decisions`. SKILL § 3 does not mention the matching at
all. It is slice 7c's, as *§3's local match of a rider-named stop*.

### Step §4 — propose stages

Not run, and no command exists. **Takes** the profile, the §3 candidates and
gaps, the limits and the placed constraints; **Gives** several ordered boundary
sets. Blocked on detour costing (docs/specification.md §6). SKILL says to ask
the rider where the days end rather than choosing, so for a multi-day request
the boundaries are user-supplied and the step's **Code owns** — permitted day
counts, the enumeration, each day's load — does not exist.

### Step §5 — research selected stops and services

| | |
| --- | --- |
| **Reads** | `places/places.json` — by the agent, for selection and for each category's longest gap and `longest_gap_covered_by`; `workers/research-plan-<n>.json` — **read back** by the agent to compose both briefs; the workers' scratch results, deliberately outside the run; `places/sources.json`, so a cited id may resolve in the run's own discovery register (D-41) |
| **Writes** | `workers/research-plan-<n>.json`, `workers/<worker>-<n>.json` (one per worker), `workers/merged-candidates-<n>.json` |
| **Code performs** | the quota arithmetic against A-17's cap of 40 and the refusal of quotas over it; the refusal of a candidate the run never discovered, of a citation resolving nowhere, and of a position without a reference; the join on the OSM reference; the spend report per topic |
| **Agent decides** | which candidates and which claims per topic — **on a `note` per candidate, because the reproducible rule is not built and SKILL says so**; the quota split — on *12 sights and 5 services*, justified by slice 4 having spent 18 and 3; whether the day turns on a service at all — on D-35, the longest gap against what covers it; when evidence is strong enough to plan on — **no recorded criterion**; whether to drop `provisional` — on D-15, only where research settled something the day depends on |

The pre-allocation is the step's own structural decision: two workers in flight
cannot read a shared counter, so the cap is distributed here or not enforced at
all. What the code cannot see is the second axis of the spend — P7.

### Step §6 — assemble the schedule (three SKILL steps)

| | |
| --- | --- |
| **Reads** | the track and the day's span; the limits the request states; `plans/day-<n>-schedule.json` (the redirect) — by `match-stops` and `assemble-day`; `places/places.json`; the newest `workers/merged-candidates-*.json`; `places/route-bins-*.json`; `plans/day-<n>-visit.json` — by `match-stops --stop` **and** `evaluate-day --stop-addition`; `plans/day-<n>-stops.json`; `plans/areas-<category>.json`; `plans/day-<n>-judgement.json`; `input/request-record-<n>.json` — read back for the plan draft's `request` |
| **Writes** | nothing from `evaluate-day`; `plans/day-<n>-stops.json`; `plans/areas-<category>.json`; `plans/day-<n>-v<N>.json`; `plans/plan-v<N>.json` |
| **Code performs** | all the arithmetic and the assumptions behind it; the derived rest and meal budget where none was stated (A-12, D-14); an addition named beside the budget rather than folded into it (D-38); an activity at a day's end counted off the bike (D-39); the position, the reach cost and the candidate weight in one pass for rule-placed and decided stops alike (D-40); the mapped `opening_hours` read against the arrival; the density rule over the route bins (D-27, A-16); the version on every day and every plan |
| **Agent decides** | which researched stops belong to the day **and how long to allow for each — the criterion for the duration is nowhere, which is P8**; whether a finding rules a place out, *because no tool can tell a fort worth visiting from an unschedulable ruin*; whether to accept a mapped closure — on D-29, verify or carry it as a lead; what buffer the trip warrants, against the `--buffer-hours` default; the day's date, assumptions, uncertainties, overnight area and provisional flag, written as the judgement document |

**The one place the procedure and the implementation assign a decision
differently.** §6 **Agent owns** *"whether a derived break should move,
lengthen, or go, with the reason recorded."* SKILL § 6 removes two thirds of
that: a stop *"is **never moved** further"* to find a place (D-25), and
*"matching establishes what a stop is, never how long it lasts — a match that
lengthened the stop would inflate the day every time it succeeded."* Both
halves are D-25, which states them in those words. The
code implements SKILL. By SKILL's own preamble the procedure wins and SKILL is
wrong; by the decisions the runs produced, D-25 and D-34 are right. **Recorded,
not resolved** — it is a register row, and whichever way it goes one of the two
documents changes.

### Step §7 — review the trip as a whole

Not run; needs a delegated audit pass. Its **Code owns** half is partly built
but lives in §8: *"continuity along the supplied track"* is
`validate._check_trip_is_continuous`. Its **Agent owns** half — whether effort
is distributed across the trip and not only within a day, whether interests are
spread rather than crowded, whether the trip has somewhere to arrive — has no
artifact and no check.

### Step §8 — validate

| | |
| --- | --- |
| **Reads** | `plans/plan-v<N>.json`; `workers/<worker>-*.json` via `--run` |
| **Writes** | nothing. Exit `0` / `3` / `1` is the outcome |
| **Code performs** | 16 checks and the verdict. *"Whether the plan passes is not the agent's assessment to make or to summarise differently"* |
| **Agent decides** | how to revise within the constraints; when a conflict needs the rider; when to stop and report a partial result |

`--run` is optional here (S1), and without it the two research-aware checks —
`worker_findings_reach_the_plan` and `claims_verified_or_leads` — report
themselves unverifiable. So the one step whose **Code owns** line is absolute
can be run in a form that checks less, and nothing records that it was.

### Step §9 — save and report

| | |
| --- | --- |
| **Reads** | the plan draft and `--day` files (`save-plan`, in SKILL step 7); the track and the boundaries (`export-days`); the plan, `places/sources.json` and the workers' records — **by the agent**, to write the report |
| **Writes** | `plans/plan-v<N>.json`; `exports/<prefix>-<n>.gpx`; `report.md` **by hand** |
| **Code performs** | persistence and versioning; the exports, with boundaries snapped to recorded track points (D-07) |
| **Agent decides** | what the report foregrounds and how the trip is described, in the rider's terms rather than the project's |

**§9 is where a Code-owns line and the implementation diverge most.** The
procedure says code owns *"emitting the register, the checklist, the notice, and
the exports, so none of them can be omitted or paraphrased away"*, and that
*"where a statement came from is derived from where its value sits in the plan,
not asserted after the fact."* **Only the exports are emitted by code.** The
source register, the preparation and verification checklist, the required
notice and the §9 provenance labels are all written by hand into `report.md`,
which no command writes and no check reads (S6). pass 2's published arrival
time was a figure in this file.

Two smaller ones in the same step: `export-days` takes `--boundaries-km` **on
the command line and not from the plan**, so a day boundary is retyped by the
agent and nothing compares the exports with the plan's days; and `--out-dir` is
unchecked against the run (S2).

### Step §10 — handle corrections

Not run; one pass only. **Code owns** versioning rather than overwriting —
which exists, on every `save-` command — plus *"revalidating affected results"*
and *"showing what differs between versions"*. **No diff exists**: nothing in
`src/` compares two plan versions or two day versions, although both are
deliberately kept.

### What the step-by-step reading shows

| # | Finding | Where it lands |
| --- | --- | --- |
| D1 | **Seven clauses on a Code owns line have no code.** §1's day dates and implied place kinds; §2's loop detection and route-level contradiction check; §3's unambiguous name matches and its named-unresolved-constraint output; §9's register, checklist and notice. Five of the seven are performed by the agent instead, and the procedure's own § How to read a step says a figure on that line *"is never produced by model arithmetic"* | task 3: each is a register row whose owner is wrong in one of the two documents |
| D2 | **A rider's `mandatory_stops`, `interests` and `locked_decisions` reach the plan and no check reads them.** All 16 `validate` checks are about the plan's internal consistency and its sources. So the question *does this plan answer the request* is asked by nothing — which is also §7's **Agent owns** half, and §7 is not run | task 3; slice 7c owns the §3 half |
| D3 | **§6 is three SKILL steps and four documents**, and the procedure's `Takes` line names none of them because it describes information, not formats. The consequence is S3 and S4: the pairing of a schedule with the stops resolved against it is held by no artifact name and no check | P5 |
| D4 | **§9's persistence runs before §8 validates.** `save-plan` is in SKILL step 7; `validate-plan` in step 8. The procedure's §9 *"Takes: the validated plan"* describes the report, not the plan version — the version is written first and validated after, and the exit-3 loop writes another. Nothing is wrong with the order; what is missing is that one sentence covers both and a reader cannot tell which | task 2's own output: the procedure sentence needs splitting |
| D5 | **The procedure grants a judgement the implementation removed.** §6 **Agent owns** *"whether a derived break should move, lengthen, or go"*; SKILL § 6 and the code forbid moving it and forbid lengthening it on a match, both under D-25. One of the two documents is wrong by its own rule | a register row; one document changes |
| D6 | **Three agent decisions rest on no recorded criterion at all**: whether the request is coherent enough to proceed (§1), when research evidence is strong enough to plan on (§5), and how long to allow for a researched stop (§6). The third is P8 — `validate-plan` cannot tell a worker's figure from an invented one | task 3, and P8 |
| D7 | **The run's lifecycle is specified outside the ten steps**, so `close-run --status complete` — the claim that the spine ran end to end — is an agent judgement against a Done-when list no code reads | task 3 |
| D8 | **`export-days` takes its boundaries from the command line, not from the plan.** A day boundary is retyped by the agent at the last step of the run, and `_check_trip_is_continuous` checks the plan's own days rather than the exported files. SKILL § 7's *"do not retype a figure anywhere"* applies to assembly and stops short of the export | a check; sits with P5 |
| D9 | **Two steps are not run and each leaves a code half stranded.** §7's continuity check lives in §8; §10's revalidation and version diff do not exist although every artifact is versioned for them. The versioning is therefore paid for and not yet used | docs/plan/future.md, and slice 7's build half |
| D10 | **Nothing a step writes records which step wrote it.** The artifact names carry a subject (`places`, `workers`, `plans`) and the event log carries a command, but no artifact says *this is §6's output*, so this table is the only mapping from a procedure step to the data it used — and it is prose, which is what task 1's test exists to avoid for the module graph | task 5: a map nothing checks is the drift M1 demonstrates |

## What this map does not cover — items to review

**My judgement on the question asked: the map is accurate on what it measured
and is not a complete picture of the architecture.** Parts 1, 3 and 4 are
computed from the source and hold; Parts 5 and 6 are line-verified against the
two documents. What it is missing falls into one honest category and one
avoidable one.

The avoidable one first, because it is the same fault the map diagnoses:
**two sections of docs/development.md already held what Parts 3 and 5 set out
to establish**, and I built them before reading them. § runs § *The layout of a
closed run* is the run's data flow with a writer per path; § cli is the
response, exception and event path. The map is better for having been measured
independently — it found the stale `evaluate-day` row that way — but Part 5's
node list should have been a reconciliation against that table, not a
discovery, and two of its rows are now corrected above.

| # | Not covered | Why it matters | Cost to add |
| --- | --- | --- | --- |
| R1 | **The reconciliation with docs/development.md § runs' layout table.** Done for two rows above; not done row by row. The table also documents two superseded run-root paths (`day-<n>.json`, `day-<n>-with-visit.json`) that Part 3 does not mention | It is the analogue of M1 for the artifacts, and the stale `evaluate-day` row proves the drift is already there | an hour; it is a diff of two tables |
| R2 | **The function level.** The map stops at modules and classes. pass 1 § *Reading the tools* says real arithmetic lives in three places and everything else is a validating serializer, and **this map never names the three** | Task 3 is a register of judgements, and a judgement sits in a function. Module granularity cannot answer *where is this decided* | the main missing piece; a day's work |
| R3 | **The Overpass cache as a node.** `.cache/overpass` sits beside `runs/`, outside every run, shared across runs, and Part 3 has no node for it. Evidence enters a run from a store the run does not hold — mitigated by the source record carrying the answer's age, which is why it is a gap and not a defect | A cross-run store is the one data-flow edge that leaves the run directory. L-03's 54 s is what it exists for | small |
| R4 | **The harness side.** `.claude/agents/research-sights.md` and `research-services.md`, docs/trip-planning/research-worker.md, and the fact that **there is no `.claude/settings.json`** although AGENTS.md says permissions belong in `.claude/`. A worker is a participant in the flow — it writes the one node deliberately outside the run — and the map treats it as a black box | AGENTS.md § Code boundaries makes this layer part of the system by design. Slice 8a's controlled brief is about exactly this boundary | medium; and it may belong to slice 8a rather than here |
| R5 | **`tests/` is unmapped**, and three modules have no test file of their own: `research` (787 lines, the §5 funnel), `day`, `cli_support`. docs/development.md § Testing exists and is unread by this map | Task 1 ends in a test. Where the suite is thin is where the import-direction test is the only guard | small |
| R6 | **The response, exception and exit-code path.** `main` → `emit` → `exit_code`, the seven-exception mapping, `_record_call`, `duration_ms` measured around the handler, `run_log_unwritable` as a warning rather than a failure. Documented in § cli; absent here. **It also documents the rationale for S1** — *"`--run` is optional on the calculation tools and required where the run is the subject of the call"* — so S1 stands as a finding but is not an undocumented decision | P6 is a projection over tool responses, and the envelope's edges are where it lands | small |
| R7 | **The published contract surface.** `MODELS` ([models.py:1044](../../src/gpx_to_trip/models.py#L1044)) publishes **17 of the 24** contracts to `schema --model`. The seven unpublished are `NearestCandidate`, `StopSearch`, `StopWeight`, `StopSpan`, `MergedCandidate`, `ResearchCandidate`, `ResearchTopic` — and the last two are **written by the agent**, inside a research plan, so their schema is reachable only nested inside `research-plan` | Slice 7c owns `maxLength` in the published schema; which models are published at all is the same subject | small |
| R8 | **Multi-day.** Every map here is single-day. `save-plan --day` repeats, `export-days` takes interior cuts, §4 is unbuilt and the boundaries come from the rider. The per-day loop and what is shared between days (places, research, route bins) is not drawn | docs/plan/slice-7a.md's closing run is single-day, so this is not blocking — but the registers will be read by a multi-day slice | medium |
| R9 | **The constants' locations.** Named in passing (`DEFAULT_REACH_BUDGET_M`, `CANDIDATE_WEIGHTS`, `DEFAULT_DENSITY_CORE_FACTOR`, the speed and rest model defaults) and not inventoried | It is task 4, so this is a sequencing note, not an omission: task 4 reads this map and produces that list |
| R10 | **`example/`** and what the slices ran against (`example/request.single-day.json`), and the `runs/` directory as a corpus — 23 run directories, of which the map cites two | The closing run compares against `runs/20261105T200405Z-single-day`; what the other runs can still be compared on is unstated | small |

Two further things I would want a second reading of before the registers are
built on this map:

- **D5 and the §6 ownership conflict.** I recorded that the procedure grants a
  judgement D-25 removes, and deliberately did not resolve it. It changes one
  of the two documents, and which one is the owner's call.
- ~~**F6's `schedule.py:582`.**~~ Checked: it is guarded, and F6 is corrected
  above. The one site that reaches a reported figure is the density rule's
  treatment of an unknown bin count, now an entry in docs/plan/slice-7c.md.
