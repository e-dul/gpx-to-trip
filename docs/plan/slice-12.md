# Slice 12 — HTML views: the rider page and the dev page

**Status: closed 2026-12-24 at 0.95.0 (owner); this is its final text.**
Tasks 1 to 4 built, every *Done when* met, the owner's checks given. The
rider page is the MD report converted to HTML (owner, 2026-12-23, § Decisions
for the owner). Split from the recording, now slice 13, on 2026-11-22.

**Where its contents went at the close:** the rider page's rule, reasons and
rejected strategies in D-16, the flat stretches in D-09, the off-ride
detour's dash in D-107's detail; the dev page's design choices in
`report/dev_page.py`'s docstring; the screenshot and print script to slice
12a's *Tool candidates*; the rider page's layout extras, the print break and
the flat stretches the chat and the trip's profile do not name to
future/v2.md § *The report's wording*; the budget warnings it leaves (the
plan-trip skill, `_handle_save_report`, D-16) to slice 12a's standing work.
No lesson: nothing here was a planner's behaviour.

## Why it is a slice

PLAN.md § 6.1 is untouched. A plan is a route, places along it and the gaps
between them, which read off a map in a second and off JSON slowly: so the
rider gets a page that opens in any browser, the recording gets something to
show, and development gets a run it can inspect.

## What the code holds today

Read 2026-12-23 at 0.94.3.

- **The content core holds values, the MD renderer holds the words.**
  `report/content.py` builds `ReportContent` and returns no text (D-16).
  Every sentence the rider reads is written in the MD renderer, in the same
  expressions as its Markdown: `report/markdown.py` (553 lines),
  `report/day_view.py` (200), `report/trip.py` (190), `report/document.py`
  (220); for example `f"- **Distance:** {day.distance_km:.1f} km{out}{climbing}."`.
  A second renderer on the core would have to write the words again, or
  the words would first have to leave the MD renderer.
- **Slice 11 meant the words to leave the renderer, and its build did not
  record the change.** Its design, from its start to its close (its text at
  `2b346a7^`, docs/plan/history.md's row, § *The design, as a starting
  point*): «The content core says what the report holds, with no markup. A
  renderer lays it out and words nothing», drawn as `content core -> MD +
  map SVG`, `-> HTML (slice 12)`. Its task 5, the MD renderer, was specified
  as layout only, and its record names no decision to word in the renderer;
  only the agent's prose was given a structure for every renderer
  (`ProseBlock`).
- **The MD is code's alone, escaped, and read back by nobody.** Code writes
  the whole report; the agent's prose is a document of its own, made plain
  text on ingest and escaped like every quoted text (`report/escaping.py`);
  procedure §9: «The rendered report is not the agent's to review or edit».
- **The maps are drawn once, as SVG files.** `map_svg` and `profile_svg`
  are written under `report/report-v<N>/` and the MD links them
  (`cli/deliverables.py:261`). The SVGs have a `viewBox`, so a page can
  scale them to its width.
- **Missing elevation reaches no report.** D-09 holds the profile flat where
  the track has no height, and `inspect-route`'s `partial_elevation` says
  so; the report's day reads «562 m of climbing» whatever the coverage. The
  height profile breaks its line where a point has no height
  (`map.py`'s `_height_runs`), and leaves the whole profile out where a day
  has heights for under half its points, with nothing said.
- **What the dev page would read.** A discovery pass stores every place with
  its category, km and offset (multi-day-alt, 2026-12-23: 4,039 places), and
  per category its status, radius, count, longest gap and the count over the
  warning. `survey.stretch_gaps` gives every stretch between consecutive
  places, as `report/gaps.py` already uses it per day. The stage proposals,
  selections, plan versions, validations and exports are run documents
  `runs.Run` reads by kind.
- **What reads the report's files.** `grep -rn 'REPORT_FOLDER\|report-v'`
  over `src/`, `scripts/`, `tests/helpers/`: `cli/run.py` (the kind
  `report`), `run_stats.py` (the layer), `transcript_stats.py` and
  `run_benchmark.py` (a `report-v<N>.md` read marks the report window),
  `render_svgs.py` (the `report-v<N>/` folders), `planner_trial.py` (the
  `report` kind's newest document). None globs the folder for every file,
  so an `.html` beside the `.md` breaks none of them; each is rechecked in
  task 2.
- **The package depends on `gpxpy` and `pydantic` only** (pyproject.toml):
  no Markdown library.

## The design

- **The report and the views divide by reader.** What the rider needs to
  decide, ride or verify is report content, on the rider page. How the
  planner got there is the dev page's.
- **The rider page is the MD report converted to HTML.** `save-report`
  converts the MD it has just written into `report-v<N>.html` beside it: the
  same content, every word, path and section as the MD has them, its maps
  linked to the same `report-v<N>/` files. The page adds a stylesheet that
  only adjusts widths, so the page reads on a phone: a side margin, a text
  width, images and wide tables kept inside the screen. The notice, the
  checklist, print and the closing metadata's paths are as the converter
  renders the MD, changed only where they break the HTML.
- **The converter renders no raw HTML.** Text the MD quotes is already
  escaped; the converter is set to pass no HTML through, so a name holding
  a tag reads as text on the page as in the MD.
- **The dev page is a separate file**, never a hidden part of the rider
  page. It is written by a development script, outside the run, from the
  run's documents, so a closed run can be viewed and nothing in the run
  changes. Its words are its own: no rider reads it.
- **Python owns the content and the geometry.** Both pages open as a file:
  offline, no server, no tiles, no script that recomputes a figure.

The prototype's rider page (2026-11-22, scratch, not kept; owner: "starting
point to refine") had a tinted notice, the agent's text marked by a side
rule, a vertical timeline per day with a badge for what is not verified, a
card per place and checklist boxes. Of these, a converted page keeps what
the MD already says; the layout extras are left out (§ What it deliberately
leaves out). Its faults (HV-1, 2026-11-22): at 375 px it had no side margin
and the map did not fill the width; in print the map took most of the first
of two pages. The first two are the stylesheet's; print is as the browser
renders it.

## Decisions for the owner

All answered on 2026-12-23.

1. **The rider page and the report's paths.** *About this report* lists the
   run id, the plan's and the validation's paths and the documents the
   report was built from; PLAN.md § 6.1 said no id or path of the run
   reaches the rider page. Proposed: (a) drop them from the report, MD
   included, the manifest's `derived_from` holding the same list; (b) keep
   them in the MD and leave them out of the HTML.
   **Decided (owner): the rider page shows them as the MD does.** First
   answered as «keep the paths in the HTML source, but don't render them»,
   then, with the conversion below, «taken from MD as they are, unless they
   really break HTML rendering». PLAN.md § 6.1 relaxed to match.
2. **An off-ride stop's detour reads «0.0 min»** (moved from slice 11a,
   owner, 2026-12-23). A before- or after-ride item carries no detour
   (D-86), and the day table's detour column prints 0.0 for it, as route-2's
   Żabka row does (`report/report-v1.md`: «Żabka *(after the ride)* … 15 |
   0.0 min»). A zero reads as a measured detour of none, where none is
   counted by rule. Options: (a) a dash where the stop is off the ride, as
   no detour applies; the dash already means «this row has no such value»
   in the timeline (the night's row, *Riding ends*); (b) leave 0.0.
   **Decided (owner): (a).** A renderer's rule on `StopRow.riding`, so the
   MD, the rider page and the chat's day view change together; the stored
   `detour_min` stays as it is.
3. **How the rider page is made.** Four strategies were weighed: a
   document tree with a writer per format (Pandoc's model; the first
   design, rewriting the MD renderer's 1,160 lines into blocks); a worded
   view model with a layout per format (slice 11's first intent); templates
   per format over a phrase catalogue; converting the MD. PLAN.md § 6.1
   ruled out the last: «never by converting or parsing the MD». That rule
   came with slice 11's «The output is never edited or parsed» (commit
   `305e945`, 2026-11-22), when the agent filled `TO WRITE` markers by
   editing the MD in place and matching edited text back to blocks «will
   generate a lot of issues» (owner); its premise went when code came to
   write the whole report (D-16). What a converted page cannot do without
   post-processing its HTML: the agent's text marked apart, a badge per
   cell, a labelled timeline at phone width, a card per place, one file
   with its SVGs inlined. What the HTML adds over a rendered MD is mainly
   that it opens in any browser.
   **Decided (owner): convert the MD; the stylesheet adjusts widths only;
   the notice, print, the checklist and the paths are the MD's as the
   converter renders them, unless they really break the HTML.** PLAN.md
   § 6.1 and its V1 scope row relaxed to match.

## Tasks

In the order that makes each next one safe. A task's model changes are named
in it (design.md rule 12); its *Done when* names its level (testing § 2).

### 1. The report's changes: elevation not measured, and the off-ride dash

- **Where elevation was not measured** (§ 6.1, D-09). The content core
  gives each day its stretches with no height in the track, from the track
  it already reads (`MapContent`'s height runs): `DayContent` gains
  `flat_km`, the stretches as (from km, to km), empty where every point has
  a height and None without a track. A stretch shorter than 0.1 km, one
  missing point, is not one. The day's climbing line names them («km
  12.0–15.0 has no height in the track and is counted flat»); the profile
  draws them as a dashed line at the held level, labelled, instead of a
  break; a day left without a profile says why.
- Readers of `flat_km` listed by grep over `src/`, `scripts/` and
  `tests/helpers/` before building.
- **Decision 2**: the timeline's detour cell reads «—» for a stop off the
  ride.
- A patch version: a run's text changes, the contract as it was.

*Done when* (L0 and L1): on `route-1-elevation-missing` the report names the
flat stretch on its day and its profile draws it dashed (L0 over the
scenario's track, and the replay's report diff showing it); route-2's Żabka
row reads «—» in the report and in the day view (L1 replay).

#### Task 1 as built (0.94.4, 2026-12-23)

A patch version: the report's text and its profile change, the contract as
it was.

- **Model changes.** `DayContent.flat_km` added: the day's stretches with
  no height, (from km, to km), empty where every point has one, None
  without a track. `MapContent.flat` added: (day, from km, to km), the
  stretches the profile draws. `utils.geo.unmeasured_stretches(points,
  cumulative)` finds them over the whole track: from the last point with a
  height before a stretch to the first after it, to the track's end at an
  end; the content core cuts them to each day and drops those under
  `MIN_FLAT_STRETCH_KM` (0.1, `constants/route.py`). `day_contents` takes
  the track; `stage_day_contents` and `save-plan`'s day view pass none, so
  the chat's day line says nothing of it (below).
- **The text.** «- **Distance:** 64.7 km, 708 m of climbing; km 20.0–40.0
  has no height in the track and is counted flat.» Several read «km a–b,
  km c–d and km e–f have … are counted flat»; a day with heights for under
  half its km adds «, so the day has no height profile».
- **The profile.** A dashed line at the level held across the stretch, then
  a dashed step to the first height after it; «no height, counted flat»
  below the line, above it where the line lies on the floor. A pin or stop
  inside the stretch stands on the held level. A stretch at the track's
  start holds the first height after it, with no step.
- **The detour.** `day_view._stop_cells`: «—» where `StopRow.riding` is not
  `during` (D-86: off the ride no detour applies); `detour_min` stored as
  it was. The MD, the chat's day views and the rider page share the cell.
- **D-09 amended** as one rule (design.md rule 14): where it is flat is
  said, in the route's summary and in the report per day, its profile
  dashed or left out. `decision_counts.py D-09`: 24 lines before, 27 after;
  ids out 2 → 2, in 4 → 4, dates 1, owner marks 0.
- **Readers** (`grep -rn "DayContent(\|MapContent(\|\.flat_km\|\.flat\b"`
  over `src/`, `scripts/`, `tests/helpers/`): the content core (the one
  constructor), `report/map.py` (`report_maps`, `profiled`),
  `report/markdown.py` (`_flat_text`), `report/profile.py`, and the value
  classes in `constants/result.py` (`calculated` for both). No script or
  helper reads either type's fields.
- *Decided while building:*
  - **The profile's coverage rule is by km, from `flat_km`**
    (`map.profiled`): a day has a profile where its flat stretches cover at
    most half its distance. It was by the thinned points carrying a height;
    the text and the drawing now read one source, so «so the day has no
    height profile» cannot disagree with the drawing.
  - **The whole trip's profile is still left out when any day lacks one**,
    as before; only that day's line says why. On a trip of several days the
    trip's profile then goes without a word of its own.
  - **The chat's day line does not name the stretches**: the variant and
    plan day views are built without the track (`flat_km` None). The
    report is the task's scope; giving the day views the track is a
    possible follow-up, not built.
  - **L1 by a dry-run file, not the scenario's replay.** A run's track is
    fixed at `new-run` (`_run_track` reads the manifest's), and
    `route-1-elevation-missing` runs on route 1's run with the partial
    tracks passed to single commands, so its report reads the full track
    whatever steps are added. `tests/fixtures/dry-runs/route-1-elevation-part.json`
    runs the chain on `elevation-part.gpx` from route 1's recordings to
    `save-report`; `test_dry_runs.py` reads its report and profile.
- *Checked:* `uv run pytest` 3431 passed, 1 skipped; `ruff check .` and
  `ruff format --check .` clean. `replay_versions.py` (HEAD): every
  scenario held under both; the only differences are the detour cell, «0.0
  min» → «—», on every off-ride row (route-2's and route-2-finish-by-detours'
  Żabka row; route-1's Bardo and Świdnica rows across its variants) and the
  closing line's time. No scenario's report gained the flat-stretch line,
  for the reason above. The dry run's profile rendered to PNG and read by
  eye: the dash at 677 m from km 20 to 40, the step down to 300 m, stop 3
  and Bielawa on the dashed level, the label clear of both.
- *L0 added:* `test_utils_geo` (stretches at the ends and between heights;
  the scenario's track: one stretch km 20–40; no height: one stretch),
  `test_report_content` (the scenario's tracks through the content core,
  the day's line and the profile; no track: `flat_km` None),
  `test_report_map` (the stretch carried; the km rule), `test_report_profile`
  (the dashed line's three points, a pin on the held level),
  `test_report_markdown` (one, three and a whole-day stretch),
  `test_report_day_view` (the off-ride dash, a riding stop's 0.0 kept).
- *Tool candidates:* none. The profile was rendered by hand with cairosvg
  twice before `render_svgs.py` was found to take a dry run's folder too.
- *Left for the owner:* the wording above, and the profile by eye
  (`dry_run.py tests/fixtures/dry-runs/route-1-elevation-part.json`, then
  `render_svgs.py` on the case's run folder the report names).

### 2. The rider page

`save-report` converts the MD it writes into `report-v<N>.html` beside it,
and names it in its response and the manifest row.

- **The converter.** `markdown-it-py` (MIT), a new dependency: CommonMark,
  which the MD's escaping is written for (`report/escaping.py`: backslash
  escapes, hard breaks, `<url>` links), with GFM tables enabled and raw
  HTML disabled. Python-Markdown was weighed and not taken: it is not
  CommonMark, and the MD's escapes and table cells rely on it.
- **The page.** A small HTML document around the converted body: a charset,
  a viewport for phones, the report's first heading as its title, and a
  stylesheet of widths only: a side margin and a text width, images scaled
  to the width with their `viewBox` kept, a table wider than the screen
  scrolled inside it. No script, no external font or stylesheet; the maps
  linked as the MD links them, so the page is read beside its
  `report-v<N>/` folder.
- **Readers.** The response's new key and the manifest's file list, checked
  against each reader § What the code holds today names; a minor version
  (the response and the run's files change). `_handle_save_report` is
  already over its budget (130 lines of 120, `test_doc_budget.py`), so the
  writing of the HTML goes into a helper beside `_write_maps`.
- A dry-run case carries a plan through `save-report` to both files and the
  graders (AGENTS.md § Working approach, a new stored document).

*Done when*: (L0) the page converted from a report of each shape the MD
tests use holds the MD's text, its tables as tables and its images linked;
a place name holding `<script>` shows as text; nothing outside the page and
its `report-v<N>/` folder is referenced; (L1) every scenario's replayed run
has a rider page for each report version; (owner, by eye) `multi-day-alt`'s
and `route-2`'s rider pages opened as files at 375 px and printed, and
anything that breaks the HTML named.

#### Task 2 as built (0.95.0, 2026-12-23)

A minor version: the response gains `page` and a report's row names a new
file.

- **The converter.** `report/html.py`, `report_html(markdown)`:
  `markdown-it-py` (MIT, 4.4.0 locked; `>=3` declared, with `mdurl`), the
  `commonmark` preset with `html` off and `table` enabled. The page: a
  doctype, `lang="en"`, a charset, a viewport, the first heading's text as
  its title, and a stylesheet of widths only: the body 48rem at most with a
  1rem side padding, images `max-width: 100%` and `height: auto`, a table
  (and a `pre`) a block scrolled inside the screen, a code span or link
  wrapped anywhere. No script, no link to a stylesheet or font.
- **`save-report`.** `_write_page` beside `_write_maps` writes
  `report/report-v<N>.html` from the MD's text before the MD's row; the row
  names it after the maps, as it names them (the report's parts with no row
  of their own); the response's `page` is its run path; the message names
  it; the help's *Writes* names it. The row's inputs are now one filtered
  list (`inputs`), and a report on no plan names its page alone where it
  named nothing. `_handle_save_report` 130 → 133 lines (budget 120, a
  warning, as before).
- **Readers** (`grep -rn 'REPORT_FOLDER\|report-v' src/ scripts/
  tests/helpers/` and `grep -rn derived_from scripts/ tests/helpers/`):
  `render_svgs.py` globs `report-v*` folders only (`is_dir`), unchanged;
  `transcript_stats.py` and `run_benchmark.py` mark the report window on
  any `report-v` read, so a read of the page would mark it as the MD's does
  (the planner reads neither); `run_stats.py` lays `report/` out as the
  report layer and counts derived_from reads, the page counted once per
  version; `planner_trial.py`'s state cut strips `report/report-*.md`, and
  now `report/report-*.html` too; `grade_run.py`'s `ids_resolve` checks the
  row's every path is a file (the page is); `cli/run.py`'s `report` is a
  note phase, not a file. Tests pinning the report row's list exactly
  (`test_cli_deliverables` ×3, `test_cli_stages`, `test_traceability`)
  name the page.
- **Documents.** D-16 amended as one rule: its *Rule* (rewritten within
  its 12 lines) says `save-report` converts the report into the rider page;
  *Why* decision 3's reason; *Rejected* the three strategies not taken;
  *Detail* the page's shape and task 1's profile rule.
  `decision_counts.py D-16`: 93 lines before, 114 after (budget 75, a
  warning; it was over before); ids out 1 → 2, in 1, dates 5, owner marks
  1 → 4. `run-layout.md` gains the page's row; `architecture.md` the
  `report.html` module and the dependency's reason; `escaping.py`'s
  docstring no longer says the output is never parsed.
- *Decided while building:*
  - **The page is named in the report's row, not in a row of its own**, as
    the maps are: one rule for the report's parts.
  - **Links wrap anywhere.** At 375 px route-2's register URLs ran past the
    screen's edge; wrapping is a width adjustment, so the stylesheet holds
    it. After it, no pixel column at the right edge is drawn on either
    page.
  - **`lang="en"`**: the report's own words are English.
- *After the owner's look (2026-12-23):* the tables' layout was right and
  no rule was drawn between rows or columns, which the MD draws with its
  pipes. The stylesheet rules every cell (`th, td`: a 1px grey border, a
  small padding; the table's borders collapsed); D-16's detail and the
  stylesheet test say so. A change to decision 3's «widths only», named by
  the owner as breaking the page.
- *L0 added* (`test_report_html.py`, over four report shapes: no plan, one
  day with its maps linked, with the agent's prose, two days): the page's
  words are the MD's in order (an image's alt, a link's target and a
  numbered item's number left to the markup); a `<tr>` per table row and a
  `<table>` per table; each image linked as the MD links it; nothing
  loaded from outside (`src` only under `report-v1/`, no script, link,
  iframe, object or embed, a link only an `http(s)` address); a stop name
  holding `<script>` and `<b>` shows as text; raw HTML in an MD not passed
  through; the title and viewport; the stylesheet's properties only those
  of width; the prose's lists and breaks kept.
- *L1 added:* every scenario's replay has a page beside each report
  version (`test_workflow_regression`); every dry-run case's report has
  one, a table in it (`test_dry_runs._reached_the_report`).
- *Checked:* `uv run pytest` 3448 passed, 1 skipped; ruff clean.
  `replay_versions.py` against HEAD (`ae3b22b`, task 1 committed during
  this task): every scenario held under both; each report differs only in
  its closing line's time (the tool compares JSON and `.md` documents, not
  the page or the response). The pages of `multi-day-alt` (v3) and
  `route-2` (v1) replayed into the scratchpad, opened in headless Chrome at
  375 px and printed to PDF.
- *Seen at 375 px:* a side margin; the maps and profiles scaled to the
  width; the trip table and the stop tables scroll sideways inside the
  screen, their cells wrapped; the notice is the converter's blockquote,
  indented about 40 px each side.
- *Seen in print (A4/Letter, Chrome):* route-2's first page holds the
  heading, the notice and *The trip as a whole*'s heading, and is otherwise
  blank: the trip's map, a tall drawing scaled to the width, takes the
  second page whole (HV-1's print fault, left to the browser by decision
  3). The tables fit the printed width.
- *Found at the owner's look, moved:* *Decisions and trade-offs* reads as
  one block; the agent wrote it so, nothing stripped. Decided (owner,
  2026-12-23): `decisions` a list, an item suggested at about 60 words
  and refused over 100; planned in slice 12a (§ *Moved from slice 12*),
  with the evidence and the options weighed.
- *Seen, not built:* the skill's §9 line on what `save-report` writes does
  not name the page, and the procedure leaves §9 untouched (task 4), so the
  planner does not tell the rider the page exists. Whether it should is the
  owner's.
- *Tool candidates:* the 375 px screenshot, the print, and the check that
  nothing reaches the screen's right edge were run by hand twice per page
  (headless Chrome, then Pillow). A script over a run's report pages doing
  the three would replace it for task 3's dev page and slice 13. Proposed,
  not built.
- *Left for the owner:* the two pages opened as files at 375 px and
  printed, and anything that breaks the HTML named; in particular the print
  page break before the map and the notice's indent.

### 3. The dev page

`scripts/inspect/dev_page.py runs/<run> [--out PATH]` writes one HTML file,
by default `runs/<run-id>-dev.html` beside the run, as a session's dialogue
is kept; the renderer is the package's (`report/dev_page.py`), so it is
tested offline and a V2 viewer can call it (future/v2.md § *Planner dynamic
UI*). It is not a `gpx-to-trip` command: the planner never sees it.

What it shows, by § 6.1's list (HV-2), in the procedure's step order
(docs/trip-planning/procedure/index.md's step table), so a run is reviewed
step by step (owner, 2026-12-23; a starting point). A section per step
whose run documents hold data; a step that only talks to the rider (§4.1)
has none. Sections marked *added* came with the order, not § 6.1's first
list; kept (owner, 2026-12-23), and § 6.1 lists them. More corrections are
expected once a first version is seen (owner).

1. **§1 The request** (*added*): each request version, its limits and the
   rider's lines, the version a plan read marked.
2. **§2 The route**: the track's figures and the elevation profile with
   task 1's flat stretches and the track's coverage.
3. **§3 The places found, by category**: a map per category, its corridor
   drawn as the track stroked at the category's search radius, its places as
   dots, and its gaps over the warning drawn on the track; a category not
   searched or failed drawn as no corridor and said so. One map per category
   rather than one map of all: 4,039 places in eight categories on one
   800 px map read as noise, and a page has no toggle. Then **the service
   gaps**: per category every stretch between places (`survey.gaps`' rule,
   through `survey.stretch_gaps` over the pass's km as `report/gaps.py`
   calls it: the package's own, not a second implementation) over the
   warning, and the five longest, in a table with km.
4. **§3.1 What the rider named** (*added*): each named stop and the place it
   resolved to, or why not.
5. **§4 The stages**: each stage proposal's variants, a row per day (km,
   distance, climbing, the night), the chosen one marked, and each
   adjustment with the variant it produced.
6. **§5 Research** (*added*): per researched stop the merged claims with
   their sources and verdict, and the workers' failures.
7. **§6 The schedule**: each plan version's days and stops, a stop's
   candidate id and place ref beside its name.
8. **§7–8 The review and validation**: each plan version's verdict, the
   days it changed and the documents it was built from, paths shown.
9. **§9 The report and exports**: each report version, and each export
   record with its files per day.

§10's corrections show as versions in the sections they changed, not as a
section of their own.

Its words and layout are its own, plain, in one file with its SVGs inline
and no script.

*Done when* (L0): over a fixture run, the page holds a map per searched
category, the gaps the pass's per-category summary counts over the warning
(the same count), each plan version and each export, the sections in the
procedure's step order; (owner, by eye) the
dev pages of `multi-day-alt` and `route-2` opened as files.

#### Task 3 as built (0.95.0, 2026-12-23): a first version

No version: no command and nothing a run records changes.

- **Modules.** `report/dev_page.py`, `dev_page(run, track)`: the nine
  sections in step order, each from the run's documents by kind through
  the manifest's rows, a section left out where its documents hold
  nothing; one HTML file, its SVGs inline, no script, no `src` or `href`.
  `report/dev_svg.py`, `corridor_svg`: a category's map. Both listed in
  `architecture.md`. `scripts/inspect/dev_page.py runs/<run> [--out PATH]`
  loads the run's track and writes `runs/<run-id>-dev.html` beside the run.
- **Changes elsewhere.** `Run.read_json(relative)`: the run's own reader of
  a JSON document, None where it cannot be read. A package module below
  the command line opens no file and lists no run directory
  (`test_architecture.py`, D-22, D-43), so the page reads through it and
  finds the route profile among `Run.artifacts()`; the script loads the
  track. `report.svg._projection` → `projection` and `report.map._kept`
  → `thinned`, now shared; `report.map.track_profile(points)`: the whole
  track's height as profile content, its flat stretches by task 1's rule.
- **What each section shows.**
  - §1: each request version, the first whole and each later one by the
    lines it added (+) and dropped (−), «as before» for unchanged days,
    limits and stated fields; the plan versions that read it.
  - §2: each `route/profile-*.json`'s figures; the track's point count,
    its stretches with no height, and its height profile.
  - §3: the newest pass (earlier ones named); per category its status,
    radius, count, longest gap and gaps over the warning as the pass
    counts them beside the page's own count (`survey.stretch_gaps` over
    the pass's km); a corridor map per category, two to a row; then per
    category every gap at or over the warning and the five longest.
  - §3.1: the newest stop candidates: each line, its field, its
    resolution, the place it resolved to (name, OSM ref, km, offset,
    matched on) or the outcome's fields, the places considered as a count
    and the distinct reasons they were set aside.
  - §4: each stage proposal, its inputs, a row per variant and day (km,
    distance, climbing, stops, night), «(chosen)» where a selection read
    it, with the selection's reason; «No variant offered» where none was;
    each adjustment document with its adjustments.
  - §5: the newest merge, a row per place with its claims, undated and per
    date, each with its status, value and sources; the workers' failed and
    not researched items.
  - §6: each plan version's days and stops: arrival, km, name, kind,
    minutes, candidate id, place ref.
  - §7–8: per plan version the days changed from the version before, what
    it was built from, and each validation of it with its status and every
    check that did not pass.
  - §9: each report version with what its row names; each export record,
    its plan and boundaries, a row per day.
- *Decided while building:*
  - **The newest discovery pass only**, earlier ones named: a pass
    replaces the one before.
  - **§1 by change**: on `multi-day-alt` twelve versions repeated up to 25
    lines each; the first draw was 23,000 px tall, with this and the
    tables below 16,500.
  - **An adjustment's variant is not shown**: `stages/adjustment-v<N>.json`
    stores the adjustments only, and the variant is computed by
    `adjust-variant` from the selection; the page says so rather than
    recompute. Storing it, or computing it here through
    `stage.apply_adjustments`, is the owner's.
  - **Category colours** from the report's day colours, in the pass's
    category order; the corridor a light blue, the gaps the report's red.
- *Tests* (L0 over route-2's scenario replayed offline,
  `tests/unit/test_report_dev_page.py`): the sections in step order; a map
  per category, a corridor per searched one; per category the gaps over
  the warning counted by `stretch_gaps` equal the pass's count and the
  page's two columns; every plan version and export shown; no script,
  link, image, frame, `src` or `href`; the run's files byte-identical
  after; the script writing beside the run. `test_report_dev_svg.py`: the
  corridor twice the radius wide, none where not searched, the places as
  dots, a gap drawn over its km only. `test_runs.py`: `read_json`.
- *Checked:* `uv run pytest` 3457 passed, 1 skipped; ruff clean. Pages
  written for `runs/20261223T082700Z-multi-day-alt` and route-2's
  `runs/20261203T090048Z-single-day-alt` (0.6 s each), every section
  present in both, and the first read in headless Chrome at 1200 px: §1
  to §9 as above, food's one gap over 30 km (km 87.3–117.6) in red on its
  map and counted 1 by the pass and the page.
- *Tool candidates:* the full-page screenshot cut into parts for reading,
  done five times; with task 2's, a script over a run's pages (rider and
  dev) doing screenshots at set widths, the print and the edge check.
  Proposed, not built.
- *Left for the owner:* both pages opened as files
  (`runs/20261223T082700Z-multi-day-alt-dev.html`,
  `runs/20261203T090048Z-single-day-alt-dev.html`) and the corrections
  expected of a first version: what each section shows, what it leaves
  out (the drafts, the rankings, the briefs, the research plans, the
  prefetch), the adjustment's variant.
- *After the owner's look (2026-12-23):*
  - **§1 Stated with values** (1.1): each stated field as
    `field = value: «the rider's words»`, the value read from the
    request at the field's path; a later version shows the fields added
    (+) and dropped (−), as the rider's lines do.
  - **§2 climbs** (1.2): `climbs.find_climbs` over the track at the
    default prominence (20 m), the count found and the 12 highest by score
    in route order: km, gain, length, average and steepest grade, score.
    On `multi-day-alt` 35 found. Not marked on the profile.
  - **The header's «nothing here is the rider's» dropped**: §1 quotes the
    rider's words.
  - Test added: each stated field with its value, the climbs' count and
    the highest-scoring climb's km. `uv run pytest` 3458 passed,
    1 skipped; ruff clean; both pages written again.
  - Proposed and answered: the owner chose the area bands, the ranking
    section and the fetched cell, and added climb pins on the profile; the
    adjustment's variant stays unshown (the recommendation: its plan's days
    are §6's, the days it changed §7–8's).
- *Second round (owner, 2026-12-23), built:*
  - **Overnight areas** (1.3): the newest stage proposal's areas as
    translucent yellow (`#e6b800`, no category's colour) bands along the
    track, unnamed, **on the overnight map only** (owner: «overnight areas
    should be only on overnight plot, when other areas will be used then
    other categories should get marks»; the first draw banded every map).
    An areas table in §4 under the proposals: id, name, size, km, night km,
    places to stay, isolated.
  - **Climb pins** on §2's profile: each listed climb's top pinned with its
    number, in the report's stop pins (`replace(content, stops=...)`, no
    change to `report.profile`); the table gains a `#` column. Pins that
    would overlap merge as the report's do («7–8»).
  - **§5 The ranking, per day**, before §5 Research: each day's newest
    ranking; per topic the worker, categories, quota and the funnel's counts
    (ranked, cut by reason, unranked or clustered, outside the day,
    clusters), then the ranked places to twice the quota and any further
    one the newest merge holds, «researched» marked; the pass-by list by
    name with the omitted count.
  - **Fetched** column in §5 Research: per place every page the prefetch
    passes fetched for it, once each, as `source id · kind · title` with
    its first line as a tooltip (a `title` attribute; still no script),
    failed ones as `failed · kind · error`, geosearches by outcome; then a
    table of the prefetch passes: ranking, made, failed, carried, refused,
    skipped, geosearches.
  - Tests: the pins equal the listed numbers; on the short multi-day
    scenario (replayed, 3.5 s) the bands on the overnight map only and
    every area in §4's table, each day's newest ranking with «researched»
    matching the merge (7 rows marked); on route-2 every fetched page of a
    researched place shown and every prefetch pass listed;
    `test_report_dev_svg.py`: a band over its km only. `uv run pytest`
    3463 passed, 1 skipped; ruff clean; both pages written again
    (`multi-day-alt` 570 KB).
  - *Seen:* `dev_page.py` is 814 lines, over the 800-line module budget
    (`test_doc_budget.py`, a warning). Splitting §5 into its own module
    (with the shared table helpers) is the remedy; not done, the owner's.

### 4. Documents

PLAN.md § 6.1's items ticked as each is shown (relaxed 2026-12-23 for
decisions 1 and 3); docs/trip-planning/run-layout.md (the HTML beside the
report); D-16's detail: the rider page is the report converted, with its
reason (decision 3); the procedure's §9 untouched (the planner reads
neither page); README's status.

#### Task 4 as built (2026-12-24)

No version: documents only.

- **PLAN.md § 6.1**: all six items ticked, each checked against what is
  built: the rider page converted (task 2); the dev page in step order
  (task 3, two rounds of the owner's corrections); both written by the
  package (`report/html.py`, `report/dev_page.py`), no script, nothing
  fetched; the corridor and gaps on the dev page's category maps and the
  flat stretches on both profiles (tasks 1, 3); OpenStreetMap attributed
  on the rider page's maps and register and on every dev page map
  (`dev_svg` draws `MAP_ATTRIBUTION`); both pages tested offline
  (`test_report_html.py`, `test_report_dev_page.py`). Item 1's
  «a stylesheet that adjusts widths only» now names the table rules the
  owner added at task 2's look, as D-16's detail does.
- **run-layout.md and D-16**: already as the task asks, written with
  task 2 (the page's row; D-16's rule, reason, rejected and detail). The
  dev page is outside the run and gets no row.
- **The procedure's §9**: untouched.
- **README**: the run directory's sentence names the HTML page and the
  maps' folder; *What is not finished yet* rewritten, as it was stale
  against PLAN.md § Orientation (it said only single-day trips were planned
  end to end and the agent wrote most of the report): multi-day planning
  basic, split by the rider's overnight areas (D-103, D-104); §7 code's
  figures and the planner's judgement, no independent audit (D-108,
  future/v2.md); the pages without a basemap or interactivity.
- **The dev page script listed**: `scripts/inspect/dev_page.py` in the
  dev skill's commands and docs/development/index.md's, and `inspect/` in
  the latter's description of `scripts/`.
- *Checked:* `grep -rn 'scripts/inspect'` outside docs/plan/ found only
  `architecture.md`'s row before the change; the listed command run on
  route-2's run, writing the page to a scratch path; `uv run pytest` 3463
  passed, 1 skipped, the budget warnings the same 18 as before the change;
  ruff clean. *Tool candidates:* none.
- *The owner's answers (2026-12-24)*, on the three carried from tasks 2
  and 3, built:
  - **`report/dev_page.py` over its budget** (814 lines of 800): the small
    formatting helpers moved, not §5 (owner: «how about moving smaller
    utils?»), into `report/dev_html.py`: `table` (with its private `_cell`),
    `Html`, `code`, `json_text`, `value_text`, `km_span`, `gap_text`, made
    public as `_projection` and `_kept` were when shared; `_read` and
    `_readers` stay, as they read the run. Moved by
    `scripts/repo/move_definitions.py`, renamed after. `dev_page.py` 768
    lines; `architecture.md` gains the row; `test_report_dev_html.py`
    (six tests: a cell escaped and its lines broken, an `Html` cell as
    written, no rows read «None.», a code span escaped, an unknown a dash and
    0 as 0, a gap's text). Both pages written again are byte-identical to
    those written before the move.
  - **The planner names the HTML page** (owner: «ok»): the skill's step 9
    says `report-v<N>.html` is the same report as a web page, to be named
    to the rider with the MD and read by neither (D-16). The procedure's §9
    stays as it is: it names no format or path, so the page's path is the
    skill's. The workflow drawings name commands only and do not change.
    The skill is now 1,201 lines, one over its 1,200 budget (a warning):
    reflowing the step's two paragraphs saved no line.
  - **The rider page at 375 px and in print**: good enough (owner).
- *Checked:* `uv run pytest` 3469 passed, 1 skipped; ruff clean; budget
  warnings 18, the same count as before: `dev_page.py`'s gone, the skill's
  added.

## What it deliberately leaves out

- A basemap (tile requests disclose where the route is), interactivity,
  anything that feeds a choice back into planning.
- The prototype's layout extras on the rider page: the agent's text marked
  apart, a badge per cell, a vertical timeline at phone width, a card per
  place, print styling, one file with its SVGs inlined (decision 3). Each
  needs either the words out of the MD renderer or the converted HTML
  post-processed.
- The rider page as a step of the planner: the agent neither reads nor
  quotes it, as it does not read the MD report back (§9).
- The recording: slice 13.

## Done when

On two runs already recorded, each replayed offline into a closed run:
`multi-day-alt` (three days) and `route-2` (a single day, with the
after-ride Żabka row decision 2 changes). For each, the rider page shows
what the rider asked for, or names it as not served, as its MD report does,
converted from it, checked by the owner at phone width and in print; and
the dev page renders offline from that run. The replayed runs hold today's
documents; `route-2`'s recorded run (2026-12-03) predates the report's
content core (owner, 2026-12-23: a single-day sample is required too). No new driven run is needed: the slice changes what
is written from a run's documents, not how a run makes them, so a replay
shows it (owner, 2026-12-23). A driven run is optional, the owner's or
slice 13's first.

## Decided while designing

Each the stated recommendation, to overrule.

- **The order inside the slice: the report's changes, the rider page, then
  the dev page.** The question saved on 2026-11-22, whether the dev page is
  built earlier, was tied to slice 11's run review, which reads «a plan's
  days and stops printed for a run review» through slice 11's timeline
  (slice 11's sync, 2026-12-18); slices 11 and 11a are closed, and the
  timeline is the report's. The dev page needs nothing from task 2, so it
  can move before it if a run review needs it first.
- **The dev page is written by a script, not by `close-run`**: a closed run
  is not written to, and a run made before this slice gets a page too.
- **Rejected: one map of every category on the dev page**, for the reason
  in task 3.
