# Architecture

How the package is organised and how a run flows through it. Each module's
docstring holds its design; this document says where each piece sits and cites
it rather than restating it. What each file of a run holds is
[trip-planning/run-layout.md](../trip-planning/run-layout.md).

## The package

Each module depends only on those above it. Nothing imports `cli.app` but `cli`,
which re-exports `main`. The rules the table follows — no cycle, the core never
imports a step or the CLI, a step never the CLI, a `cli.<group>` imports no other group, only `overpass` and `prefetch.fetch` open a connection
(`recorded` imports `urllib.error` alone, D-100),
only `runs`, `gpx_io`, `response_cache`, `recorded`, `local_facts_store` and `shared_pace` read or write files, `utils.geo` stands
alone, nothing calls a model, and this table lists every module below what it
imports — are asserted by
`tests/repo/test_architecture.py`. The same file asserts the layers below: every
module has one, the import order and each layer's external imports, no relative
import, no name through a package `__init__` or through a module that only
imports it, the new layers' empty
`__init__`s, no alias, and no public constant or dataclass in a core
module.
Today's import graph, line counts, models and checks are not kept here: `uv run
python scripts/repo/state_summary.py` writes them as an untracked snapshot of the
current commit.

**The layers** (D-102), lowest first. Each imports its own layer or one above it
here; a module's layer is the first segment of its path.

| Layer | Holds | External imports |
|---|---|---|
| constants | figures and vocabularies, with the row shapes their tables need | standard library |
| utils | functions that know nothing of a trip | standard library |
| models | the contracts | standard library, pydantic |
| types | records that are pure data | standard library |
| core | logic, in small modules | not limited by layer |
| steps | a planning command's work without the command line: read the run, call the core, write, return the `Result` | not limited by layer; no `argparse` |
| cli | the commands | not limited by layer |

A core module defines no public constant and no public dataclass: a public
figure is in `constants`, and a constant only its module reads is private; a
dataclass is in `types`, with each method that needs nothing above `types`, and
a method that needs the core is a function beside its callers. A dataclass
stays in core only in a module that reads or writes files (`runs.Run`,
`recorded.Replay`).

A family of three or more core modules is a subpackage (`stops`, `day`, `stage`,
`checks`, `research`, `ranking`, `prefetch`, `request`, `resolve`, `worker`, and `dev`, a family by its one
reader, `scripts/inspect/dev_page.py`), its `__init__` a docstring only;
the table lists its modules by their dotted names.

Each module's docstring holds its design -- what it keeps straight, the names a
change has to know, and why it is shaped as it is. The table is one line each.

| Module | Responsibility |
|---|---|
| `constants` | Figures and vocabularies, with their row shapes, one submodule a domain: `places` (the category vocabulary a request and discovery share, the minor kinds and classes, a discovery pass's parameters, what a candidate is worth), `route` (the gap and stretch thresholds, the day counts tried and the split strategies, what a summary reports, a climb's figures and orders), `pacing` (the speed model's defaults, the buffer, the meal stop, the mark window, the pacing parameters, the limit fields), `stops` (the sight picks, the backups, the mark tolerance and purposes, an area's options, which categories answer a stop), `research` (the research documents' kinds, the candidate floor, the research budget, the claim table, why a worker result is refused, each topic's funnel, what makes a cluster), `network` (the endpoint and query budgets, retries, the cache's lifetimes, the prefetch's pace and bounds, the recordings variable, the contact's variable), `runs` (where runs and proposals are written, the calls a complete run needs, the plan and stop fields a tool fills or drops, the example stop lines), `result` (what a report must carry: the notice, the headings, each section, the caps on the agent's prose) |
| `utils` | Functions that know nothing of a trip: `geo` (distance, cumulative distance, elevation statistics and profile, projection, the track point at a kilometre, the padded rectangles discovery queries, D-11; `rounded`, which keeps unknown as unknown), `text` (`fold`, a name with case, diacritics and spacing folded away, D-55; `join_numbers`; `extend_distinct`, a list extended in order without new repeats), `clock` (`add_hours`, `finish_window_h`, `duration_text`, `Moment`: a clock time, or a full moment where the date is known; IANA zones; the sun's times at a position on a date, D-75), `network` (`user_agent`, what a request names itself as, the contact read from the environment at each request, D-80; one function for both network modules), `output` (how the package writes JSON: `JSON_INDENT`, one setting for every run document and response, which a call may override) |
| `models` | The contracts, one submodule a topic: `base` (`StrictModel`, the text bounds, the shared vocabularies, `PlaceRef` and the place reference's text and key), `sources`, `request`, `request_record` (where each request value came from, the amendments, the locks), `request_change` (a rider's answer as `apply-change` takes it, D-122), `stops`, `stop_candidates` (§3.1's readings and candidates), `plan`, `report` (the agent's prose for a report), `research`, `research_plan` (the plan, its topics and their candidates), `ranking`, `stages`, `prefetch` (a candidate's references, fetched by code, D-80), `manifest`, `country_facts` (the store's files, D-101); `models` holds `MODELS` |
| `types` | Records that are pure data, one submodule a domain: `places` (`Place`, and `Discovered`, the places a run found; `Gap` and `GapCoverage`; `CandidateWeight`; `PlacesAnswer`), `result` (the response envelope and the `Issue` wire format, `Refusal` and `Refusable`), `report` (the report's content core, `ReportContent`: `DayContent`, `StopRow`, `StopCounts`, `ResearchedStop`, `Register`, `Assumptions`, `Pace`, `Metadata`, and §9's `Provenance`), `check_result` (the outcome of a plan check, `pass`, `warn` or `fail`, and the report of all of them, mapped to issues for the envelope), `route` (`Track` and `RouteSummary`, `Leg`, the route bins at discovery and at the trip's pace with `Span`, the density rule's records, `ServiceStretch`, `Climb`), `pacing` (`DaySchedule`, one day's time budget and its violations), `stops` (`StopContext`, `InReach`, `Resolution`, `Pricing` and `PricedStop`, `Mark`), `research` (a research plan's, a worker result's and the merge's reviews, what research and the prefetch settled, the ranking and research query answers, what a stop's research was done for), `network` (an Overpass request and its answer, what a prefetch call fetched, carried and was refused, and `ResponseCache`, what either network module needs of a cache), `runs` (the document a call wrote or read, a drafted request's review, a break's reach, a proposed local fact's `Label` and `LabelStatus`), `correction` (a request field's `Change` with the days D-103 gives it, and the `Reached` days of a correction) |
| `gpx_io` | Reading, slicing, and writing GPX |
| `route` | Route summaries and data-quality findings |
| `climbs` | A route's climbs by prominence, cut at level road and to a span, and the order a listing takes (D-110) |
| `place_rules` | The rules every place module shares: the categories a pass searches, the minor kinds set aside, the rider's priority, a category's result, what makes a place sheltered |
| `survey` | The discovery pass: reading Overpass elements into places, the centre tolerance, dedup, what a place is called and what kind it is, service gaps, the survey payload |
| `weights` | What a candidate is worth: tag weights and research |
| `local_facts_store` | The store of local facts as package data, the one place it is read or written: the countries it holds, one country's file, a proposal's facts labelled against it, written for review and merged (D-101) |
| `local_facts` | What a ride date is where the route is: `LocalFacts` over the request's stretches, a date's holiday, ban and early-closing status, the places a ban covers, a chain's facts as leads, a run's days (D-101) |
| `hours` | Reading one OpenStreetMap `opening_hours` value against one moment (weekdays, months, dates of the year), `PH` against the date's holiday status, a place on a ride date where the route is (`read_place`), and what a stop records and says of that reading (D-101); a research schedule read again for another date (`claim_for`, D-109) |
| `request.versions` | A request's versions: an amendment applied, and the quotes, locks and edited lines it must carry from the version before |
| `request.draft` | What §1 establishes of a draft: which of a request's values are accounted for, and the record a draft or an amendment becomes |
| `request.review` | A drafted request reviewed against where its values came from: what refuses it, what is warned of, and what a plan answering it must carry (D-42, D-69) |
| `examples` | The worked example of each draft the agent writes, for `schema --example`; the request record's is `request.draft`'s and the worker result's `brief`'s |
| `outline` | A model's JSON Schema as one line a field, by the document's own paths, for `schema --model` (D-92) |
| `overpass` | Asking OpenStreetMap: a query sent, retried, checked and cached; the first of the two network modules (D-80) |
| `overpass_query` | The text of those queries, per tag group or broad, and what of a broad answer each category asked for (D-11, D-24) |
| `response_cache` | Local cache of the open services' responses, beside the runs: Overpass's (D-20), and Wikipedia's geosearches (D-80c) |
| `recorded` | Recorded responses served in place of HTTP for a test, below the cache (D-100) |
| `pacing` | How the trip's time is paced — speed model, rest rule, buffer — and where each figure came from |
| `settlements` | A settlement as a label: what a window, an area break, a stop or a group of sights is called by, and what each category holds around it (D-83) |
| `route_table` | The per-kilometre route table, the view of it at the trip's pace, the overnight areas along it, and the density rule over it |
| `legs` | Where a day's riding time falls along its legs: the riding hour at a kilometre and back, the climbing between two points, a position on or off the ride, and the merge window around one (A-18, D-39, D-85) |
| `stops.names` | The name a stop is shown by in the day view and the report, and named back by in the checklist: a place with what it is, a position by its purpose and town or km; a place the rider named in their words by both names (D-16, D-83) |
| `stops.marks` | The merge of marks: the rest, meal and resupply marks the rule derives, merged with the rider's own stops (D-85), each stop's criterion (D-33) |
| `stops.plan` | A day's stop plan: `derive_stop_plan` places and budgets the rule's stops beside the rider's own, and reads the effort floors (A-12, D-14) |
| `day.load` | Day budgets and limit checks: `day_load` is one day's arithmetic and `evaluate_day` its full record with clock times, which `day.stops` builds every variant day through |
| `assemble` | A plan's day from a variant's day: the agent's judgement laid over it, and the stop fields left behind; what saving a plan computes (the sources it owes, the settles it does not carry, its version and day issues) and the day boundaries `export-days` cuts at |
| `reach` | What reaching a place costs: the detour in minutes, and the candidates in reach of a stop with the weight and detour each was chosen on (D-86, D-87) |
| `arrivals` | When the rider reaches each stop of a day: `DayClock`, advanced by the placement pass in the order the stops are reached, each arrival the riding time to its position (the ride back from the night the day starts at included, D-49) plus the minutes and detours of the stops before it and half its own detour (D-86), the stop additions counted where strictly earlier (D-38, D-39) |
| `stops.match` | A rule-placed stop matched to a place: the candidates in its window, the one taken, the note and the findings over a day's matches (D-25, D-86) |
| `stops.backups` | What a day has between and around its stops: backups, supplies and food gaps, the only service a declined place was (D-88, A-20) |
| `stops.readings` | What could serve a stop better, read and never applied: where a break could move, what serves a rider's stop's purpose (D-65) |
| `stops.decided` | A stop a decision placed, keeping the place the decision named; its cost and weight reported, not ranked (D-40) |
| `stops.placement` | The one placement step: a day's stops placed against the position, the reach cost and the candidate weight (D-40) |
| `resolve.lines` | The lines §3.1 reads, each with the id a reading names it by, and a draft's readings of them, repaired where the run determines the repair (D-55, D-96) |
| `resolve.match` | §3.1's match rule: one line's reading against a pass's places, folded equality in the line's window, or the options considered (D-55, D-86) |
| `resolve.pins` | §3.1's pin: a locked line read as a day's end, resolved to an overnight area or a position, and the pins checked as a set (D-103); an off-ride stop's day checked against the trip's as a pin's is (D-107) |
| `resolve.checks` | The structural checks on §3.1's readings and candidates, a creation's and a revision's alike, and the sources a stop's minutes cite (D-55) |
| `resolve.revise` | A decision on a stop line: carried to a new version, settled on one place of the pass, or revised (D-55) |
| `day.split` | §4's day counts and where each day ends: the nights a day may end at, a count's starting split, the counts offered and ruled out (D-57) |
| `day.stops` | A variant's day: its schedule assessed, its stops placed through `stops.placement` and labelled, a rule break named (D-58, D-61, D-83) |
| `stage.readings` | What a proposal says about its variants: the density windows, each day's spare time, the sun's times, the call's one verdict (D-58, D-68, D-75) |
| `stage.proposal` | §4's stage variants: the split assessed in full once it is the rider's, one day or every night pinned (D-57, D-103); a variant built day by day, each day from its own inputs (`build_day`) |
| `stage.outline` | §4's outline: each count's starting split weighed per day, and each night's other areas (D-104) |
| `stage.adjust` | §6's adjustment of the selected variant, recomputed from its own split (D-60), whole or one day of it (`fit-stops`) |
| `replan` | §10: a new proposal against the last saved plan, stop by stop: a place it no longer holds read by the breaks' windows, a rider's stop whose minutes changed, the rest told (D-89) |
| `checks.days` | The checks on a plan's days as a chain: they exist, start, measure and join up |
| `day.figures` | §7's figures per saved day: its load through `day_load`, the rider's lines it answers, its stops by kind, where it ends; `checks.limits` reads the same load (D-108) |
| `correction_reach` | What a correction reached (D-103): two request versions compared by D-103's table, a stop's day by D-107's scope, and each day of the chosen variant against the previous proposal; the records in `types.correction`, `propose-stages` returns them as `reach` |
| `checks.limits` | The checks of a day against the request's limits and preferences, on the load `day.figures` recomputes from the plan's own figures (D-39, D-74, R-07) |
| `checks.sources` | The checks on a plan's claims and the sources they cite: resolution, restatement, verification for the ride date (D-28, D-29) |
| `checks.stops` | The checks on a plan's stops against the placement they recorded: search, density, hours at the arrival, declined places (D-40, D-67) |
| `checks.run` | The checks of a plan against what its caller read from the run: worker results, stop candidates, the derivation, the discovery pass (D-56, D-64, D-71, D-84) |
| `validate` | Plan consistency and constraint checks: the ordered list of every check, combined into one report |
| `research.plan_review` | A research plan resolved against the run's discovered places: the budget and each topic's cap, the checks on its quotas, workers, claims and spans, declined places, the result of a topic not delegated |
| `research.merge_issues` | What a merge could not settle or must say: the findings over the merged candidates, and each claim's own |
| `research.merge` | The workers' results merged onto the run's places: one candidate a place, its claims settled, what the merge could not settle, what the run has researched and what it left unanswered |
| `worker.intake` | A worker's file read leniently and repaired from what the run determines before it is reviewed: names, positions, a kind, a status its sources do not support, the claims never reached (D-96) |
| `worker.spend` | What a worker's research cost: retrievals per candidate, the floor each was owed, the spend against the plan's cap (A-17, D-64) |
| `worker.review` | A worker result's review before it is saved: the brief it answers, the run's records it carries, its references, the prefetch a brief takes |
| `research.query` | The query over merged research: what a place or a topic holds |
| `name_rule` | The name rule: whether an article's title, or another object's name, names the place a name names; how many of the sights' first ranks are picks (D-80, D-78) |
| `ranking.order` | The order of a topic's ranked places (the rider's interest, a starting point), the clusters, dense cores of sights on the ground, the one a position stands in, the places the rider is shown of each and its figures as an area to spend time in, each sight pick's alternative, and the pass-by list (D-78) |
| `ranking.cut` | The cut and the funnels of the research funnel: per topic over a day, the cut, the rider's stops at the head, the services' triggers, the spans filled round-robin; the dense area a sight stands in and a town's largest, over the whole pass (D-78, D-83b) |
| `resolve.stops` | §3.1: the stops the rider named, resolved against a discovery pass where no judgement is needed; time in a dense area, and the places inside a stop (D-55, D-83b) |
| `ranking.selection` | A ranking read back and applied: the page the planner reads, a plan's departures from it, the day a ranking is for and its issues (D-78) |
| `variants` | What §4 and §6 decide about a stage variant apart from computing it: the proposal's checks and figures, §4.1's readings to the rider, what a response shows of a variant (D-57, D-65) |
| `stage.selected` | What is decided once a variant is chosen: a selection's checks, a break's reach, the variant its adjustments leave, the research an adjustment waits for (D-57, D-60, D-71, D-86) |
| `stops.fit` | What the stops the agent means to propose cost a day: each stop's minutes and detour against the day's room and the rider's agreed figure, and how many fit in order (D-68, D-86) |
| `discovery` | What a discovery pass decides and checks apart from fetching and writing: the categories and their geometry, what a previous pass carries, a category's answer filtered to its radius, the pass's issues, and the `query-places` answer and stretch view (D-11, D-67, D-84) |
| `lookup` | Looking up a place by name, apart from fetching: what counts as the whole name, the search URLs and map queries, an answer read into places, the map object that links an article, and a pass's categories with the places looked up (D-123) |
| `brief` | A worker's brief derived from the research plan, the ranking, the prefetch and the merged research (D-79) |
| `prefetch.pace` | When a prefetch request may start: one Wikimedia budget (three in flight, 200 a minute), a lane per other server a second apart, a refusal's `Retry-After` honoured up to 15 s and one retry (D-80); `SharedTurns`, what it asks where several commands share the pace |
| `shared_pace` | The Wikimedia pace the commands beside the runs keep together, by file locks and a small state file: one search at a time, three requests in flight, a refusal's wait for all, the search the planner waits for first (D-80b) |
| `prefetch.geosearch` | The prefetch's geosearch for a linkless sight: the search URL and its retry, which article is the place's by the name rule (`name_rule`), how many of the sights' first ranks are searched (D-80) |
| `prefetch.page` | What the prefetch reads of a response: a summary's extract, a page's title, description and readable text and links, whether a URL is a site's homepage (D-80) |
| `prefetch.fetch` | The prefetch: fetching a ranked candidate's own Wikipedia and website references, paced, in the order planned, carrying what the run already holds and taking a geosearch's answer from the cache; the second network module (D-80); what each topic's research reads, which a call fetches |
| `prefetch.records` | What a fetch becomes in the run: its source record, an entry per candidate it served, a refused geosearch as a failed fetch, the failures' issue (D-80) |
| `runs` | Run directories, their manifests and document rows (D-45), and the commands a run performed, a call's steps among them (`performed`) |
| `refusals` | A command or a step tried: the exception it raised as the result its caller reads (`attempted`), and a misshapen document's problems in words (`shape_problems`) |
| `run_inputs` | What a call reads from a run: the document named or the newest, the inputs outside the run, the inputs since revised |
| `report.map` | The report's maps as data (`types.report.MapContent`): the whole trip's and, on a plan of several days, each day's; the track per day thinned for drawing, each stop at its km on the track numbered as its day's timeline, each day's end, towns and cities from discovery's settlements and each day's start and end named |
| `report.svg` | A report's map drawn as SVG from `MapContent`: a flat projection 800 px wide, each day's colour, markers that would overlap merged («3–5»), the attribution; no position computed |
| `report.profile` | A report's height profile drawn as SVG from `MapContent`: height against km in each day's colour, the stops pinned above the line as on the map, the towns named on pins at their km |
| `report.gaps` | Each day's longest stretch with no shop and with no food (RP-5): `survey.stretch_gaps` over the day's km on the discovery pass's own places, at the distance it searched; a category not searched or failed said so; `types.report.ServiceGap` |
| `report.register` | The report's source register (R-05, RP-1): a row per distinct source a place the report shows rests on, with each time the run read it, and every other record the run holds counted by where it was read and by tier; `types.report.Register` |
| `report.inside` | The places to see during a stop, each with what the run's newest research found on it, read when the report is written and never kept in the plan (D-83b, D-16); `types.report.InsideRow` |
| `report.content` | The report's content core (procedure §9): the plan, its discovery pass, its research and its recorded verdict read into `types.report.ReportContent`, each value with its provenance class (`constants.result.FIELD_PROVENANCE`); nothing worded (D-13, D-16) |
| `report.verdict` | What a report cannot stand on: no saved plan, or a plan version with no verdict that passed (D-66); what the report reads of a recorded validation |
| `report.prose` | The agent's prose as plain text: its markup taken out on ingest, every word kept (`plain`), and its paragraphs, line breaks and lists read once for every renderer (`prose_blocks`, `types.report.ProseBlock`) |
| `report.escaping` | Text from the agent, the rider and sources escaped so Markdown shows it as written: a line, a table cell, the agent's paragraphs and list items |
| `report.day_view` | A day's stops as one timeline table at every stage, in the chat as in the report: a variant's (`adjust-variant`, and `fit-stops`' day placed with its draft, the drafted stops the planner's: no research), a plan's (`save-plan`, the report); the columns the stage holds, a cell a row does not hold «—», a stop's places counted, nothing computed |
| `report.markdown` | The report's sections laid out in Markdown from the content core: the legend, each day's figures and stop table, the backups, the researched stops with the places to see during each, the assumptions, the register and the checklist |
| `report.trip` | The report's section *The trip as a whole*: §7's figures from the plan's recorded validation, laid out as a table, then the agent's judgement where its prose holds one (D-108); the header's lines naming the days changed since the previous plan version and a partial result's gap |
| `report.document` | The whole report in the rider's order: the intro and what changed, `constants.result`'s notice and headings, each section from `report.markdown` and `report.trip`, the agent's prose where it was written, and the metadata last (*About this report*); the headings a version is written with |
| `report.html` | The rider page: the report's MD converted to HTML as written (CommonMark with GFM tables, raw HTML not passed through), its first heading the title, a stylesheet of widths and table rules; the package's one use of `markdown-it-py` (D-16) |
| `dev.svg` | The dev page's map of one discovery category as SVG: the track stroked at the category's search radius as its corridor, its places as dots, each gap of the warning or longer over the track; no corridor where the category was not searched or failed (D-04); the report map's projection |
| `dev.html` | The dev page's HTML pieces: a table, a cell already written as HTML, a code span, a value, a km span and a gap as shown, every text escaped |
| `dev.page` | The dev page: a run's documents read into one HTML file in the procedure's step order, its maps and profile inline, no script; for development, never the rider (`scripts/inspect/dev_page.py`) |
| `research.done_for` | What each researched stop's research was done for, worked out from the newest merge: the dates its findings were asked for, a schedule read for the stop's date, the research plans and any whose worker a later plan of its day briefed again (D-109, D-71); `types.research.DoneFor` |
| `steps.reading` | What a step or a command reads a run through: the run's selection read once for every caller acting on it (`read_selected`), a discovery pass read with the register its row names (`read_discovered`), the run's sources, picks and research documents, the issues of an input outside the run |
| `steps.places` | The discovery pass as a step reads and writes it: the newest pass whole (`newest_pass`), a pass's three documents, the places looked up that a later pass keeps, a pass with one added (`add_looked_up`, D-123), and the words a search's outcome is told in |
| `steps.request` | `save_request`, and its checks apart from the write (`checked_request`) |
| `steps.stops` | `resolve_readings`, with its readings' checks apart (`checked_readings`), `save_candidates` and `settle_line` (§3.1, D-55); a draft's readings and settled lines checked together, unwritten (`check_stops`) |
| `steps.stages` | `propose_stages` and `select_variant` (§4) |
| `steps.ranking` | `rank_days`: the selected days' candidates cut and ordered (D-78); `likely_first_day`: day 1's as it is likely to be, unwritten, for the early search (D-80c) |
| `steps.change` | `apply_change`: a rider's answer through the steps above, in order, up to the first that cannot go on; the one step that imports others (D-122) |
| `cli.parsing` | The parser every command is built on: a usage error in the envelope, each command's line and manual for `--help --verbose`, `emit`, the shared `--run` and `--field` with its projection, and the options several commands share (`--places`, `--bin-km`, `--ascent-threshold-m`), each command passing in its own reason |
| `cli.short` | The short view a command prints by default: what the next step reads, the record of a document read cut to its path, run-relative paths, and the paths left out in `omitted`; applied by `cli.app` where `--field` is |
| `cli.support` | What the groups share that reads no document of a run: a call's options as a document's row records them (`call_parameters`), the progress line, the days `--day` names, the write of a worker's result, and the warning that no contact is set |
| `cli.prefetching` | The prefetch as the run records it, shared by the two commands that go online for it: the run's earlier prefetches read and carried, a chain's homepage left to the store, a research plan's candidates as the top-up reads them, the call written (D-80) |
| `cli.<group>` | One group of subcommands: their parsers, handlers, and response prose |
| `cli.app` | `main`, the event log, parser assembly; `cli` re-exports `main` |

`utils.geo` is deliberately free of GPX and pydantic imports. It holds the arithmetic
that everything else rests on, so it stays testable in isolation and can be
cross-checked against an independent implementation.

`overpass` and `prefetch.fetch` are the only modules that open a connection:
`cli.places` imports the first, `cli.prefetching` the second (and `prefetch.records`, which reads its `host`),
`cli.look_up` both, asking Wikipedia and the map about one name (D-123), and
neither reaches through the other (D-80). `cli.prefetching` is shared by the
two commands that fetch a place's references, `prefetch-references`
(`cli.prefetch`) and `save-research-plan`'s top-up (`cli.research_plan`), and
no other group imports it; like `cli.parsing` and `cli.support` it is no group. That is what keeps the rest of the
package runnable, and the test suite runnable, without a connection; both take
their HTTP call as a parameter.

The core reads no document itself: a step or a handler reads it, through `runs` for
where it is, and passes the parsed model in. Which document a command reads is
the run's to resolve (D-43), so a core module that opened one would be making
that choice out of the run's sight.

The research modules (`constants.research`, `research.plan_review`,
`research.merge`, `worker.review`, `worker.spend`) have the widest `cli.` fan-out of any:
`cli.stages`, `cli.adjust`, `cli.research`, `cli.research_plan`, `cli.worker_results`,
`cli.merge_research` and `cli.plan` import them, with `steps.reading`, so a change
to the §5 funnel reaches seven groups.

The `cli.<group>` modules are `cli.route`, `cli.places`, `cli.look_up`, `cli.query_places`,
`cli.stop_candidates`, `cli.stages`, `cli.change`, `cli.adjust`, `cli.research`, `cli.prefetch`, `cli.research_plan`,
`cli.worker_results`, `cli.merge_research`, `cli.plan`, `cli.deliverables`,
`cli.run` and `cli.local_facts`. They are a layer, not a level: none imports
another, each imports `cli.parsing`, and `cli.support` and the steps where it needs them, and `cli.app` imports all seventeen,
registering them in the order the commands run, `cli.local_facts`'s
`query-local-facts`, `save-local-facts` and `merge-local-facts`, the store of
local facts', last. `cli.research` holds the funnel's commands before a plan,
`rank-candidates` and `query-ranking`, and `cli.prefetch` `prefetch-references`; `cli.research_plan`,
`cli.worker_results` and `cli.merge_research` hold the research plan, the
workers' results and their merge; `cli.plan` saves and validates the plan and
`cli.deliverables` writes the report and the day exports. `cli.stop_candidates`
holds §3.1's commands (`resolve-stops`, `save-stop-candidates`, `settle-stop`)
`cli.query_places` `query-places`, and `cli.look_up` `look-up-place`. `cli.stages` holds
`propose-stages`, `select-variant` and `query-stages` (§4), `cli.change`
`apply-change`, which runs the steps from the request to the ranking (D-122), and `cli.adjust` the commands on the
selected variant: `adjust-variant` (§6), `query-break` and `fit-stops`. A handler belongs to the
group its command is in, and a command moves between groups when what it is
about changes -- which is a rename, not a redesign.

## Dependencies

Few, and each one justified by what would otherwise have to be written and
trusted ([specification/index.md](../specification/index.md) §4.2). Versions are pinned in `uv.lock`, which is
committed.

| Dependency | Why |
|---|---|
| `gpxpy` | GPX reading and writing. Daily exports must emit valid GPX, so a tested library is preferred over hand-written XML. |
| `pydantic` | Validated, self-describing models at the tool and persistence boundaries. Rejects unknown fields, so a typo in an artifact fails loudly. |
| `markdown-it-py` (MIT) | The rider page converts the MD report (`report.html`). CommonMark, which the report's escaping is written for; Python-Markdown is not, and the report's escapes and table cells rely on it. Raw HTML is switched off. |

`overpass` uses `urllib.request` from the standard library rather than an HTTP
client dependency: one POST with a timeout and a few retries does not justify
one, and the module stays readable without knowing a third library.

Geodesic distance is implemented in `utils.geo` rather than imported (D-08), which is
what `test_distance_agrees_with_gpxpy` cross-checks.


## The flow of a run

A run is a chain of blocks of two kinds: a **tool**, a command and the modules
behind it, and an **LLM decision**, a procedure step the coordinator or a
worker takes. Each block reads what the earlier ones wrote and writes one
document. The chain shows where context is built: a tool's *response* enters
the coordinator's context, while the document it writes does not unless an
agent reads it. Sizes are from 8d's closing run (`20261120T075846Z-single-day-alt`,
a 90 km single day, package 0.14.0), measured with `scripts/measure/run_stats.py`;
bytes, with about 4 bytes to a token.

| Step | Block | Kind | Reads | Writes | Written | Response |
|---|---|---|---|---|---|---|
| procedure §1 | the request from the rider's words | LLM | the rider's words | `input/request-draft.json` | 1.9 KB | — |
| | `save-request` (`request`) | tool | the draft; an amendment per correction | `input/request-record-v<N>.json` | 2.5–2.9 KB ×3 | 7.6 KB, 3 calls |
| §2 | `inspect-route` (`route`, `utils.geo`) | tool | the track | `route/profile-<track>.json` | 27 KB | 4.8 KB |
| §3 | `find-places-along-route` (`discovery`, `survey`, `overpass`, `route_table`) | tool | the track, the request, the cache | `places/places-001.json`, `route-bins-001.json`, `sources-001.json`, raw answers | 353 + 46 + 7 KB, raw 427 KB | 10.1 KB |
| §3.1 | reading the rider's stop lines | LLM | the request record | `stops/readings.json` | 0.4 KB | — |
| | `resolve-stops` (`resolve.stops`, `resolve.pins`) | tool | the readings, the request, the pass, its route-bins table | `stops/stop-candidates-v<N>.json` | 1.5 KB | 3.3 KB, 2 calls |
| §4 | `propose-stages` (`stage.proposal`, `stage.outline`, `variants`, `stops.placement`, `day.load`, `pacing`) | tool | the request, the route bins, the pass, the stop candidates | `stages/stages-v<N>.json` | 189–197 KB ×2 | 22.0 KB, 2 calls |
| | choosing a variant | LLM | the proposal's response | `stages/selection-draft.json` | 1.0 KB | — |
| | `select-variant` (`variants`) | tool | the draft, the proposal | `stages/selection-v<N>.json` | 1.0 KB | 1.2 KB, 2 calls |
| §4.1 | `rank-candidates` (`ranking.cut`) | tool | the selection, the pass, the request | `places/ranking-day-<D>-v<N>.json` | 574 KB ×2 | 21.2 KB, 2 calls |
| | `prefetch-references` (`prefetch.fetch`), in two parts at once: the picks, and the alternatives to be searched for | tool | the ranking | `workers/prefetch-<NNN>.json`, raw pages, page text | 24 KB ×2, raw 2.8 MB, text 195 KB | 14.1 KB, 2 calls |
| | the research question to the rider | LLM | the ranking's and prefetch's responses | a request amendment | 0.2 KB | — |
| | `fit-stops` (`stops.fit`), for a day's room or a figure the rider agreed (also at §5) | tool | the stops drafted, the selection, its adjustment applied again with the draft's stops among the rider's, its day alone once per prefix of the draft, the pass | nothing | — | not measured |
| §5 | selecting what to research | LLM | the responses above | `workers/research-plan-draft.json` | 2.0 KB | — |
| | `save-research-plan` (`research`, `brief`) | tool | the draft, the ranking, the pass, the prefetch, the merged research | `workers/research-plan-<NNN>.json`, a brief per topic, the worker contract | 5.7 KB; briefs 3.0 and 10.5 KB; contract 33 KB | 8.7 KB, 2 calls |
| | researching a topic | LLM, a worker | its brief, the contract, the page text it names; research-worker.md 16 KB and its definition 3–5 KB | `workers/inbox/<worker>-plan-<v>.json` | 3.3 and 13.3 KB | — |
| | `save-worker-result` (`research`) | tool | a result, the plan, its brief | `workers/worker-result-<worker>-<NNN>.json` | 3.3 and 15.5 KB | 6.8 KB, 3 calls |
| | `merge-research` (`research`) | tool | every result, the plan | `workers/merged-candidates-v<N>.json` | 13.2 KB | 3.2 KB |
| §6 | the adjustments | LLM | the selection's `days`, `query-break` | `stages/adjustment-draft.json` | 0.6 KB | — |
| | `query-break` | tool | the selection, its adjustment applied again (D-94), the pass | nothing | — | 12.5 KB, 2 calls |
| | `adjust-variant` (`stage.adjust`, `variants`, `stops.placement`) | tool | the draft, the selection, the merged research | `stages/adjustment-v<N>.json` | the adjustments only (D-94), the draft's 0.6 KB | 8.4 KB, 2 calls |
| §7 | the day judgement and the plan draft | LLM | the responses above | `plans/day-1-judgement.json`, `plans/plan-draft.json` | 0.7 + 1.2 KB | — |
| | `save-plan` (`assemble`) | tool | the draft, the adjustment applied again, the newest merged research, the judgements, the request, the stop candidates | `plans/plan-v<N>.json` | 38 KB | 1.7 KB |
| §8 | `validate-plan` (`validate`) | tool | the plan, its request, stop candidates and worker results | `validation/validation-<NNN>.json` | 6.1 KB | 6.6 KB |
| §9 | `save-report` (`report`), then the prose | tool, then LLM | the plan and its verdict | `report-v<N>.md` | 9.0 KB | 1.1 KB |
| | `export-days` (`assemble`, `gpx_io`) | tool | the track, the plan | `exports/day-<n>-<NNN>.gpx` | 168 KB | 0.9 KB |
| | `close-run` (`runs`) | tool | the event log | the manifest's status | — | 4.3 KB |

Ten kinds of document are revisions, `-v<N>`, written through
`Run.write_revision` (D-44): the request record, stop candidates, stages,
selection, adjustment, ranking, brief, merged candidates, plan and report.
Every other document is a numbered call, `-<NNN>`. A revision whose content
and inputs equal the current version's is not written, whichever of the ten
it is: the call answers with the current version and `revision_unchanged`.
The rider-facing four follow the same rule. A request record or a plan saved
again unchanged names its current version. A report never matches, since its
text names its own version, so each `save-report` writes one.

What the coordinator carries besides: SKILL.md (50 KB) and the procedure
(72 KB, cited by section), and every response above, 142 KB over 38 calls in
that run. The largest documents are written for the next tool, not for a
model: the ranking (574 KB), the discovery pass (353 KB) and a stage document
(197 KB), of which an agent reads a response or a query instead (D-02c, D-02d).
What the coordinator or a worker actually opened is not in the run, since the
event log records tool calls only; `scripts/measure/transcript_stats.py` reads it, with
each turn's context and output tokens, from the harness transcript. Responses
are compact JSON from 0.18.0; at 0.14.0 stdout was about twice the logged
`response_bytes`.

## The command line

How a command is built is [tools.md](tools.md); what each reads, writes and
implements, `gpx-to-trip <command> --help --verbose`.

## Runtime evolution

Moved from docs/specification/index.md §4.6 (owner, 2026-12-07).

Migration is optional, not an automatic next phase.

Consider the Claude Agent SDK when the project needs to embed and control the
agent runtime from its own application, CLI, or service.

Consider LangGraph when explicit application-controlled transitions,
checkpointing, interruption, and recovery justify a graph-based runtime.

Before changing runtime:

1. Identify a concrete limitation of the current implementation.
2. Describe the behavior that is required.
3. Test the smallest alternative that addresses it.
4. Reuse existing tools, artifact formats, and scenarios where practical.

Increasing project complexity alone is not sufficient justification.
