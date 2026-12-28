# Slice 13 — the recording, and the publication check

**Status: scoped, not started (2026-12-27).** Scope, tasks and *Done when*
agreed with the owner; RC-1 and RC-4 to RC-12 decided the same day. The
slice closes V1 as 1.0.0 (task 8). Scope agreed in outline by the owner on
2026-11-22, split from slice 12 the same day. PLAN.md § V1 scope is the
scope and § Slice order its place.

**Design state by task** (§ Design still open holds each open point):

| Task | State |
|---|---|
| 1 CI | built on 3.12 (RC-13), not pushed: the push is the owner's go |
| 2 The scenario | decided (owner, 2026-12-28), ready to build |
| 3 The renderer | done: built, its GIF's concept approved (owner, 2026-12-28) |
| 4 The smoke run | ready once 2 and 3 are done; costs a go |
| 5 The static example | small points, decided by recommendation at build |
| 6 README and documents | one rule (the procedure check's differences), else writing |
| 7 The publication check | ready to build |
| 8 V1 closed as 1.0.0 | ready to build; a GitHub release open (RC-12) |

**To pick up:** task 1 pushed on the owner's go, its *Done when* checked on
GitHub; task 2's dry run, then task 4's live run asked for.
§ Tasks holds the order, § Findings from the scoping the evidence,
§ The recording's edit the recording's shape.

## Why it is a slice

PLAN.md § 6.2 is untouched: no recording shows the workflow running. It needs
what the slices before it build, a multi-day run with a correction (slice 10),
the report (slice 11) and the rider page (slice 12, closed 2026-12-24:
docs/plan/history.md; D-16).

## What it would hold

- **The recording** (PLAN.md § 6.2): a public-safe scenario from request to
  report, with delegation and validation visible, the rider page beside the
  terminal and a brief correction, edited playback labelled. Played by a
  smoke run and rendered from its transcript (§ The recording's edit).
- **Its scenario**: docs/vision.md § Success's exchange, with the daily limit
  its correction refers to and its request does not state.
- **The GIF and a static example report** in MD with its map, in the README
  with the prompt used.
- **Continuous integration on GitHub** (owner, 2026-12-25; moved from
  docs/plan/future/v2.md, where it was marked early V2). Today every
  development session runs `uv run pytest` and `uv run ruff check .` by
  hand: the dev skill's self-review requires both before a change is
  reported done. CI runs the same on the repository, so a push or a pull
  request on `origin` (GitHub) shows the result without a local session.
  What is known for its design:
  - *It runs on a clean checkout.* A fresh clone of `ac97a06` passed with
    no `runs/` and no untracked file (2026-12-25): `uv sync`, then
    `uv run pytest`, 3468 passed and 2 skipped in 100 s with
    `-n auto` on 16 threads, and `uv run ruff check .` clean. A hosted
    runner has fewer cores, so expect several minutes.
  - *What it runs is the configured default.* `pyproject.toml`'s `addopts`
    leaves out the `network` tests, so CI reaches no outside service; the
    `repo` tests, which check the repository's documents, run with the rest.
    Slice 9's replays and benchmarks run from commands, so CI calls them
    unchanged; the live trials and smoke runs stay by hand, on the owner's
    go.
  - *Settled with the publication check:* Actions minutes are free on a
    public repository and limited on a private one, so the repository's
    visibility decides the cost; `requires-python` is `>=3.11`, so the
    versions run are chosen at design.
- **The last task: milestone 7's publication check** (owner, 2026-11-22).

## Findings from the scoping (2026-12-27)

- **The repository is private**: `api.github.com/repos/e-dul/gpx-to-trip`
  answers 404 without credentials. CI runs on the private Actions allowance
  until the publication check makes it public, which is this slice's step.
- **The scenario's request exists**: `example/request.json` is vision
  § Success's request on `example/multi-day.gpx` (Velo Dunajec, three days,
  09:00 and 11:00 on day 1, 70 and 90 km, historic sites) and holds
  `max_day_duration_h: 8.0`, the limit the correction refers to. No run has
  played the exchange as written: slice 10's closing run
  (`20261215T133834Z-multi-day`) made another correction, on day 1.
- **A report's paths are public-safe**: *About this report* names paths
  inside the run only (`plans/plan-v4.json`, `input/request-record-v7.json`),
  no home directory (`20261226T201739Z-multi-day-short`, report v3).
- **What the publication check finds today**:
  - every one of 473 commits carries the owner's personal address as author;
  - 42 tracked files under `tests/fixtures` hold the owner's words
    (`tests/fixtures/dialogues/*.json`, `"stated"` fields); Q-5's approval
    (slice 9) covers fixtures added after it, not these;
  - the example tracks' source is recorded for one only:
    `multi-day-alt.gpx` names pobierzgpx.pl; the others are Locus Map exports
    with none, their redistribution terms unknown;
  - no `runs/`, `private/`, `*.private.*`, `local-facts-proposals/` or `.env`
    in any commit; the tracked "emil" matches are OSM place names (August Emil
    Fieldorf, Emilia Wojtyła).
- **CI needs no history**: the `repo` tests call only `git ls-files`
  (`tests/repo/test_doc_budget.py:68`), so a shallow checkout serves.
  Local sessions run Python 3.12; the floor is 3.11.
- **The README describes intentions**: "Status: early development", *Planned
  first version*, *Initial development target*. Milestone 7 is its rewrite.
- **Three of the four open acceptance boxes** (a saved itinerary, the notice
  with verification tasks, the README matching the demo) are ticked on the
  recorded run: reports carry *Notice* and *Preparation and verification*
  already. The fourth rests on RC-6.
- **Tools**: ffmpeg is installed. The smoke run's transcript and
  `scripts/measure/transcript_stats.py --calls` give every call in time
  order, the workers' included.

## The recording's edit

The owner's concern (2026-12-27): a live run is long, most of it waiting, and
shown whole it is boring and too long to show anything relevant; it works
only edited and beside the report page.

**The recording is a smoke run, rendered from its transcript** (owner,
2026-12-27; RC-1). A smoke run (testing § 13) plays the scenario live, the
planner, the research workers and the tools real, the rider a model given a
brief; its session transcript holds each message, call and worker launch
with its time, and its run directory each report version. A script renders
the GIF from both, so the edit is a choice of events, not a cut in a
capture, costs no model call and can be redone until it reads well.

- **The scenario.** `tests/fixtures/smoke/vision/`: the opening is vision
  § Success's request on `example/multi-day.gpx`; the 8 h daily limit is in
  the rider's brief at *normal*, said when the planner asks; the correction
  is a turn after `{"plan_saved": true}`. The rider's words come from the
  brief and a model, so the recording quotes none of the owner's.
- **The renderer.** A script under `scripts/` that reads the transcript
  (`transcript_stats.py`'s parsing reused) and the run's report versions:
  a terminal-like pane on the left drawn from the selected events, the
  rider page on the right from `scripts/inspect/pages.py`'s screenshots,
  composed by ffmpeg. The page changes at the event that saves the report.
  A long message is shortened with a visible «…»; a caption bar names the
  beat and the real time it took, from the transcript's timestamps («12 min
  of research»).
- **The label.** «Rendered from the session transcript of a live run; the
  rider is a model given a brief; shortened and sped up.» The pane is not
  Claude Code's own screen, and the label says so.
- **The storyboard**, about 60–90 s, each beat a few seconds:
  1. the opening, the request in one sentence, typed as the Claude Code
     command it is: `/plan-trip @example/multi-day.gpx` and the request,
     then the `plan-trip` skill starting, one line; the caption says the
     session is Claude Code, started headless by `smoke_run.py` with this
     first message (owner, 2026-12-28: the entry point shown plainly, «maybe
     not very interesting but it will be honest»);
  2. the planner's request summary, its values marked as the rider's or
     assumed, and its questions answered;
  3. the delegation: two research workers started, their time in the
     caption;
  4. validation passing, or its warnings named;
  5. the rider page v1: the trip's map and the days' table;
  6. the correction;
  7. what changed and what was kept, the rider page v2: day 2 at 10:00, the
     attraction added, the night kept (or the conflict shown), *Changed since
     plan version 1*;
  8. an end card: the repository and the example report.
- **Rejected:** a capture of the terminal (asciinema, a screen grab) while
  the owner drives. It needs the owner's hour at the keyboard, a take cannot
  be repeated without it, its cuts are time ranges in a waiting screen, and
  it quotes the owner. The owner's own session transcript feeds the same
  renderer if a human rider is wanted later.

## Design still open

Listed at scoping (2026-12-27) with the recommendation each is to be
designed by; decided in the task's design, before it is built.

**Task 3, the renderer.** Designed 2026-12-28 on a one-beat prototype;
**decided (owner, 2026-12-28): as recommended**, beat 1 showing the Claude
Code entry point (§ The recording's edit). The questions as listed at scoping are at 372adf5.

*The prototype.* Beat 7 of `20261227T112712Z` (the rider's correction, the
planner's two progress notes and its version 3 summary; the rider page v2,
then v3), built in a scratch folder: three frames, each an HTML page with the
transcript pane on the left and the rider page in an iframe on the right,
screenshot by headless Chrome at 1280×720 and joined by ffmpeg (concat with
held durations, a 128-colour palette, 10 fps). Chrome took 0.7–1.2 s a
frame, ffmpeg 1.4 s; 9.6 s of GIF weigh 105 KB. The storyboard's eight beats
need about 30–40 frames: about 30 s to render and about 1–1.5 MB, the map
frames heavier. No model call. What it showed:

- The page opened at its top shows the title and *Notice*; what a beat is
  about (the days' table, *Changed since*) is lower. A view needs a place on
  the page (item 4).
- A planner message is long, and its first lines are not the beat: the
  prototype run's summaries are 2.0–3.4 KB, a table per day. Cut at nine
  lines, beat 7 showed day 1's unchanged table and cut day 2's, the day that
  changed. What a message keeps is the cut list's choice (item 1).
- The messages hold no path. In the prototype transcript every string shaped
  like a home directory, a `/tmp/` path or an e-mail address is in a call
  (the workers' brief paths in `Agent` prompts, `Read` and `Write` paths), a
  tool result or a harness entry (the skill's base directory; the session
  context, which holds the owner's e-mail address), none in the rider's or
  the planner's text. Redaction acts on what a frame shows (item 3).
- markdown-it-py, already a dependency, renders a message's tables in the
  pane as the chat shows them.

1. *How a beat's events are chosen*: a cut list, one JSON per rendered run,
   naming for each beat its caption, the events it shows, and the rider
   page's version and view. An event is named by who wrote it (rider,
   planner, or a call by its tool or command) and a phrase its text holds,
   not by an entry's uuid, so the list reads as the storyboard; a phrase
   matching no event or more than one is refused, the beat named. A message
   is shown whole or by `keep`, the phrases of its lines kept, the rest a
   «…». A caption's real time is the span of the beat's events in the
   transcript, first timestamp to last; a delegation beat's is the workers'
   windows (`transcript_stats.py`'s background tasks). Rejected: rules
   finding the beats in any transcript, which pay only when many runs are
   rendered, and V1 renders one.
2. *How the pane is drawn*: each frame an HTML page screenshot in headless
   Chrome, as prototyped. The cheaper variant, PIL drawing the text, needs
   no browser but its own wrapping, draws no table, and its font is unlike
   the page beside it; Chrome costs about 30 s a render and no money, so the
   variant saves nothing that matters.
3. *What redaction matches*: one rule over the text a frame shows. A path
   under the run's worktree (the `cwd` the transcript's entries carry) is
   rewritten relative to it (`runs/<id>/…`, `docs/…`); then a frame still
   holding a home directory (`/home/…`, `~/…`), a `/tmp/` path, an e-mail
   address or a `GPX_TO_TRIP_*` variable with a value is refused, the event
   and the match named, and the cut list's `keep` leaves the line out. No
   line is dropped silently. The harness's entries (the skill's text, the
   session context, task notifications) are never shown: a cut list cannot
   name them.
4. *The rider page's views*: by a phrase on the page. The frame's copy of
   the page is scrolled so the first element holding the phrase is at the
   top: `The trip as a whole` for the map, `Day's time` for the days' table,
   `Changed since` for the change. The copy is written beside the frames
   with a `<base>` at the run's report folder, so its maps resolve, as
   `pages.py` writes its measured copy. The report's headings carry no ids,
   so an anchor would be a report change; a crop by pixels breaks with each
   report version.
5. *The GIF's budget*: frames at 1280×720, the pane's text at 15 px: GitHub
   shows a README image at its column's width, about 880 px, so the
   prototype's 13 px reads at about 9 px. 10 fps, each frame held, no typing
   effect; 128 colours. At most 3 MB; the prototype extrapolates to
   1–1.5 MB. Only the final GIF is committed.
6. *Where it lives*: the script `scripts/demo/render.py` (a new folder: it
   is neither an inspection nor a measurement), its cut list
   `docs/media/demo-cut.json` beside the GIF `docs/media/demo.gif`, both
   tracked, so a recut is reproducible from the run; the fixtures under
   `tests/fixtures/demo/`.

*The test*, unit level (testing § 2): a fixture transcript of a few
hand-written entries, one each holding a home directory, an e-mail address
and a variable's value, and a fixture cut list: the events each beat
selects, the captions' times, each refusal. Chrome and ffmpeg stay out of
the test; the prototype run's GIF is the owner's look.

**Task 2, the scenario.** Designed 2026-12-28 from the cached places of
slice 10's run on the same track (`20261215T133834Z-multi-day`,
`places/places-001.json`, 180.9 km); the fit is checked on a dry run in the
build. **Decided (owner, 2026-12-28): as recommended.**

1. *The attraction, and how the correction names it*: the royal castle ruins
   in Nowy Sącz (OSM `Ruiny Zamku Królewskiego w Nowym Sączu`, a castle with
   Wikidata), km 113.0, 64 m off the track, named in the correction. The
   correction's sentence, vision § Success's with the attraction named:
   «Keep the overnight area, start day 2 at 10:00, add the royal castle
   ruins in Nowy Sącz, and stay within my daily time limit.» Why this place:
   - a historic site, the request's interest;
   - open ruins, so no opening hours enter the beat when day 2 moves an hour
     later;
   - on day 2 under any split the request allows: day 1, from 11:00 at
     70 km preferred, ends around km 60–75 (slice 10's run ended it at
     Szczawnica, km 60.3), and day 2, at most 90 km, ends past km 113 unless
     day 1 ends before km 23.

   Seen and not chosen: St Clare's church in Stary Sącz (km 101.7, 0.9 km
   off), already a planner's stop in slice 10's run, so adding it shows
   little; the Gothic House museum in Nowy Sącz (km 112.7), whose hours
   would enter the beat. The alternative of naming no place («add the X near
   Y» from the planner's offer) adds a turn.
2. *The labels*: the existing judges only, so no grader task:
   - the night kept: `day_kept` on day 1. The vision's «the overnight area»,
     singular, is the night day 2 starts from; day 1 unchanged holds it and
     says more. The night after day 2 may move to fit the attraction, and the
     caption says so if it does;
   - day 2 at 10:00, day 1 at 11:00, the trip's start at 09:00, the 8 h
     limit recorded: `request_value` on `day_terms.2.start_time`,
     `day_terms.1.start_time`, `default_start_time` and
     `limits.max_day_duration_h`;
   - the castle on day 2: `place_in_plan`, day 2, `Zamku Królewskiego`;
   - every day researched: `days_researched` on days 1 to 3.

   That every day stays within 8 h is `validate-plan`'s own check, read in
   the review, not a label.
3. *A correction that cannot fit 8 h*: expected to fit. Moving the start
   changes no day's length; the castle adds a stop of about 20 min. Slice
   10's day 2 on this track was 72 km in 7 h 22 min with its buffer, but
   2 h 35 min of it were stops that run's rider asked for (an hour in Nowy
   Sącz, a meal); this scenario's rider asks for none. The dry run settles
   it before the live run: the plan's day 2 with the castle at 20 min under
   8 h with the night kept. If it is not, the castle stays and the GIF shows
   the conflict put to the rider, which § Done when's second item allows.

Decided at build, by recommendation: the brief gives dates when asked (the
other smoke scenarios are dated, so hours research is real), a speed, the
8 h limit at *normal*, and a hint that the planner's picks are fine.

**Task 5, the static example** (decided by recommendation at build).

1. Both plan versions' reports copied, the first proposal and the
   corrected one, so *Changed since plan version 1* points at something;
   no HTML, which GitHub shows as source.
2. *About this report*'s run paths are code spans, not links, so none
   breaks; `example/README.md` says the report is 1.0.0's and not
   regenerated, so a later version's output may differ.

**Task 6, README and documents.**

1. *What the procedure check does with a difference.* The documents
   follow what is built; a difference that is a product fault goes to the
   owner under § V1 scope's rule (in V1 only when the owner calls it
   critical, else V2). The method: the procedure index's step table, step
   by step, each difference recorded here as found.
2. The README's outline goes to the owner with its first draft, the topics
   with it.
3. *The README's motivation and what V1 covered* (owner, 2026-12-28), a
   section of its own near the top. The owner's take: an initial
   experiment whose result can be useful for planning (the motivation:
   interesting places to see along routes the owner already planned, and
   the food, supplies and overnight options near them); simple
   experimentation with an LLM and its integration with tools; work in a
   repository with almost no human-written code; and the problems of
   adding many features fast without mechanisms for quality, then the move
   towards a more stable workflow. Offered to the owner with it, not yet
   answered: the split between the model and the code (every figure from a
   tested tool, unknowns kept unknown) as the experiment's main finding; a
   plan revised, not regenerated, as vision § Success's target; the quality
   mechanisms named concretely (the specification, slices with *Done when*,
   the offline suite, replays, smoke runs with a model rider); what a run
   costs in time and API spend; what V1 is not (no booking, no navigation,
   tested on Polish and Slovak routes). The owner's notes on the draft
   (2026-12-28): the trips are planned on well-known existing tracks, or
   around a few places the owner wants to explore; the aim was a repeatable
   result with clear limits rather than invented information in a nice
   package; *What V1 is not* adds that it is neither the most efficient
   solution nor high-quality code, which later versions may change; the
   tested scope is Poland, the theoretical limit OSM's coverage. The
   README's text is task 6's.

## Tasks

In the order that makes each next one safe.

1. **CI.** A GitHub Actions workflow on each push and pull request:
   `uv sync`, `uv run pytest`, `uv run ruff check .`, the configured default
   (no `network` tests), on Python 3.12 (RC-13). *Done when*: a push
   to `wip_v1` is green on GitHub and a deliberate ruff failure on a scratch
   branch is red. First, because it needs no model and every later commit
   then passes through it.
2. **The scenario, offline.** The attraction the correction adds, a day-2
   place on Velo Dunajec from `find-places-along-route`; whether day 2 at
   10:00 with it fits 8 h with the night kept, checked with the commands on
   a dry run. Then `tests/fixtures/smoke/vision/scenario.json`: the opening,
   the brief, the correction's turn, the labels the grader checks.
   *Done when*: the correction's sentence is fixed with the attraction
   named, the expected outcome (lock kept, or the conflict shown) written
   here, and the scenario passes the scenario format's checks (testing § 8).
3. **The renderer, offline, prototyped at no model cost** on the transcript
   of 12b's second closing run, `20261227T112712Z` (`multi-day-short`, a
   correction to day 2's start, 11 of 12 labels; under
   `~/.claude/projects/-home-emil-gpx-trial-12b-close2-run-20261227T112712Z`).
   *Done when*: a GIF of that run following the storyboard's beats, two
   panes, captions with real times, the label; its size and length measured;
   the owner judges whether a rendered transcript reads well before task 4's
   money is spent. A test over a small fixture transcript checks the events
   selected for each beat.
   **Redaction** (PLAN.md § 6.2, *remove secrets and sensitive
   information*): that transcript holds about 760 absolute paths
   (`/home/<user>/gpx-trial-12b-close2/…`, `~/.claude/projects/…`) and two
   mentions of `GPX_TO_TRIP_CONTACT`. The renderer rewrites a path to the
   run's or the repository's relative one, drops an environment line, and
   refuses to render while a selected event still holds a home directory,
   an e-mail address or a variable's value; the test feeds it each.
4. **The smoke run, live**: `smoke_run.py tests/fixtures/smoke/vision` from
   a trial worktree, on the owner's go. Cost: a three-day run with a
   correction, about $6–10 by the two-day runs' $3.5–5. Reviewed with
   `review-run`; the GIF rendered by task 3's script. A take that misses a
   strong label is run again, each run on the owner's go. *Done when*:
   § Done when's first two items on the run, the grader's labels met, the
   GIF follows the storyboard, and the renderer's redaction check passes on
   the run's own transcript, the owner looking at the GIF for anything it
   missed.
5. **The static example.** The run's `report-v<N>.md` and its map folder
   under `example/` as written (RC-4), with the opening and the correction
   used. *Done when*: it opens from the README on GitHub with its maps
   drawn.
6. **Milestone 7: the README and the documentation**, each of PLAN.md § 7's
   boxes by name:
   - README.md: what works apart from what is planned; the GIF, with the
     opening and the correction used, and that the run was driven by
     `smoke_run.py` with a model as the rider, the command a user types being
     `/plan-trip` with the same opening; the example report; who made it, by
     role (RC-10);
   - installation, credentials and required tools: `uv`, a Claude Code login,
     `GPX_TO_TRIP_CONTACT`, bubblewrap for the launcher's sandbox, and the
     demo command;
   - the coordinator, the research workers and the deterministic tools, in
     brief;
   - the external services and development materials actually used;
   - the generated files and how to inspect a run (the report, the rider
     page, `notes.md`, `exports/`, the dev page);
   - the known limitations and what the rider verifies by hand, checked
     against what is built;
   - **the operating procedure checked against what is built**:
     docs/trip-planning/procedure/ step by step against
     `.claude/skills/plan-trip/SKILL.md` and the commands' `--help`, each
     difference fixed or recorded here (the largest part of this task);
   - QuickStart verified from a clean clone;
   - stale instructions removed;
   - PLAN.md § 5's failed-call box marked not V1 (RC-6). **The repository's GitHub topics**
   (owner, 2026-12-27): proposed with the README, as a list for the owner,
   and set on the repository (*About*) at publication, on the owner's go,
   since it is an external write. Starting list: `cycling`, `bikepacking`,
   `gpx`, `trip-planner`, `route-planning`, `openstreetmap`, `overpass-api`,
   `multi-agent`, `ai-agents`, `claude-code`, `llm`, `python`.
7. **Milestone 7: the publication check, last.** History and tracked files
   for the findings above (RC-7 to RC-9); a scan of every commit for keys,
   tokens and credentials (`gitleaks` over the whole history, or a pattern
   grep of `git log -p --all` if it is not installed), its findings put to
   the owner; attribution (OSM in the example's maps, the tracks' sources);
   then the repository made public on the owner's explicit go.
8. **V1 closed as 1.0.0** (owner, 2026-12-27; RC-12). Every PLAN.md box this
   slice settles ticked with its evidence: § 5's *Done when* and § 6.2's
   boxes on task 4's run (the box «beside the terminal» reworded to the
   rendered transcript, RC-1), § 7's boxes on task 6 and 7, and the V1
   acceptance boxes: 1 and 2 on task 4's run, 3 on RC-6's evidence named in
   the box, 4 on the README. PLAN.md's orientation says V1 is complete,
   § V1 scope's *Still open* column is emptied (RC-5, RC-11), § Slice order
   loses its placeholder; slice 13's row in docs/plan/history.md;
   `uv run python scripts/repo/bump_version.py 1.0.0`; the tag `v1.0.0` on
   the closing commit, pushed on the owner's go. *Done when*: the owner
   approves the closed state (PLAN.md § Planning levels and approval), the
   tag is on GitHub and CI is green on it.

## Built

**Task 1, CI** (2026-12-28, not pushed). `.github/workflows/ci.yml`: on each
push and pull request, `actions/checkout`, `astral-sh/setup-uv` with Python
3.12 (RC-13; first written for 3.11) and its cache, `uv sync --locked`, `uv run ruff check .`,
`uv run pytest` (the configured default, no `network` tests); read-only
permissions, a run cancelled by a newer one on the same ref, 30 min at most.
Tried on a fresh clone of 372adf5 under Python 3.11.18: ruff clean,
**22 failed**, 3611 passed, 2 skipped in 2 min 6 s on 16 threads. Two
causes, RC-13:

- 14 in `tests/scripts/` (`test_move_definitions.py`,
  `test_state_summary.py`): `scripts/repo/move_definitions.py:114` and
  `scripts/repo/state_summary.py:143` read `ast.TypeAlias`, new in 3.12.
  Development scripts only.
- 8 in `tests/unit/test_stops_plan.py` and `test_stops_marks.py`: a meal
  of 37 min on 3.11 where 3.12 gives 38. Five flat hours owe 75 min of
  food over two meals, 37.5 each, rounded (`stops/plan.py:215`); the
  activity hours are `sum(leg_times)` (`stops/plan.py:72`), and Python 3.12
  made `sum()` of floats compensated, so 3.11's total lies a hair under
  and the half rounds down. **The package plans differently by Python
  version from the same input.** `math.fsum` there makes the 8 pass on
  3.11 (tried on the clone); any other float sum in the package can
  differ the same way where its value lands on a rounding edge, and no
  test shows which.

Then, on RC-13 (owner, 2026-12-28): `requires-python = ">=3.12"`,
QuickStart's prerequisite, CI on 3.12, `uv lock` (the lock's 3.11-only
fork of `rpds-py` dropped, no other package changed). Ruff, its target
read from `requires-python`, then asked for 3.12's type parameters in one
place: `read_model` in `cli/support.py`, its `TypeVar` removed. The full
suite on 3.12: 3649 passed, 1 skipped; ruff clean. No package version:
nothing a run records changes.

**Task 3, the renderer** (2026-12-28). `scripts/demo/render.py`, as
designed, reusing `scripts/runtime/export_dialogue.py`'s reading of the
rider's and the planner's text and `scripts/inspect/pages.py`'s browser
call; listed in the dev skill's commands. Tests:
`tests/scripts/test_demo_render.py` over `tests/fixtures/demo/session.jsonl`
(15: the events read and those left out, the command and the skill line,
a call's line, the captions' times, `keep`, the path rewrite, each refusal,
a match of none or several, a card). Decided while building:

- a delegation beat's time is the span of its events, like every beat's
  (the launches to the planner's «research is merged»), not the workers'
  windows: one rule;
- an event kind `skill`, the harness's skill-loading record shown as
  «Skill plan-trip started», and `command`, the `/plan-trip` call as typed:
  beat 1's entry point (owner, 2026-12-28);
- `keep` keeps the blank lines between kept lines; a run of lines left out
  is one «…» paragraph, rows left out of a table one «…» after it;
- the rider page's copy is checked for the same refusals as the pane;
- the label reads «Rendered from the session transcript of a live Claude
  Code run; the rider is a model given a brief; shortened and sped up.»

The prototype run rendered from a cut list of the storyboard's eight beats
(in the scratch folder, not tracked: the final cut list is task 4's):
17 frames, 60 s, 0.38 MB, 11 s to render. The size is well under the
design's 1–1.5 MB estimate: the frames held, not animated, compress.
The owner's look (2026-12-28): «gif concept is ok, we can start work from
that».

## What it deliberately leaves out

- A failed call and a partial result in the recording (owner, 2026-11-22).
  Exercising them is slice 9 task 3a.
- CI on more than one Python version (RC-5, RC-13).

## Decisions

Saved from the scope discussion (owner, 2026-11-22), each with its starting
point.

| Id | Question | Starting point |
|---|---|---|
| RC-1 | Is the recording live or replayed? | **Decided (owner, 2026-12-27):** a live smoke run of the scenario, the rider a model, rendered from its transcript, labelled as such (§ The recording's edit). |
| RC-2 | Where is the example report, and may it quote the rider? | Under `example/`, since `runs/` is untracked; any of the owner's words approved by them before the commit, as slice 9's Q-5 proposes for fixtures. |
| RC-3 | Does "keep the overnight area" hold (MD-6)? | Decided in slice 10 (D-103): the night the rider pins is the day's boundary, or the conflict is put to the rider. |

Recommendations from the scoping (2026-12-27), for the owner:

| Id | Question | Recommendation |
|---|---|---|
| RC-4 | RC-2 restated: where the example goes | **Decided (owner, 2026-12-27):** `example/report/`, a tracked copy of the smoke run's report and its maps as written. Its paths are safe (§ Findings) and the rider's words are a model's (RC-1). |
| RC-5 | Which Python versions CI runs | **Decided (owner, 2026-12-27):** one version, 3.11, the floor `requires-python` declares (RC-11). Development runs 3.12, so CI covers the version no session runs. **Superseded by RC-13:** 3.12. |
| RC-6 | Whether a live run with a failed research call is V1 (slice 11's sync row) | **Decided (owner, 2026-12-27): not V1**, kept simple. PLAN.md § 5's box is marked not V1 in task 6; the acceptance line rests on testing § 6's offline fault scenarios and the unknowns live runs report (`20261226T201739Z-multi-day-short`: «mapped without a name, so it could not be researched»), and the smoke run's own. |
| RC-7 | Whether the 42 fixtures quoting the owner go public as they are | **Decided (owner, 2026-12-27):** reviewed again in task 7, each quote naming a place, a date or a person put to the owner. The review changes the tracked files only: what earlier commits hold stays in the history, which is published as it is (RC-8). |
| RC-8 | Whether the commit author address stays in a public history | **Decided (owner, 2026-12-27):** the history is kept, its hashes cited by docs/plan/history.md and the slice files. Its 473 commits carry the owner's personal address, public with the repository. GitHub's noreply address for new commits dropped (owner, 2026-12-27): with the address in every earlier commit it hides nothing; it would matter only for a fresh or rewritten history, or as the account's default for other repositories. |
| RC-9 | The example tracks' sources | **Decided (owner, 2026-12-27):** each track's source in `example/README.md`. Each is the owner's own route or a well-known public route with minor edits (owner); the file names which, and for a public route its name and where it was taken from (`multi-day-alt.gpx`: pobierzgpx.pl). |
| RC-10 | Who made it | **Decided (owner, 2026-12-27):** the README says plainly that Claude Code is the developer and ED the product owner. The roles, as proposed and confirmed (owner, 2026-12-27): *product owner and tester* (ED): the vision and scope, every decision put to the owner, the driven runs and their feedback, acceptance; *developer* (Claude Code): the code, the tests, the documents, the specification and procedure as drafted for the owner's decisions, the reviews of runs; and apart from both, *the planner and the research workers* (Claude, through Claude Code at run time): the product's own agents, not its authors. Only 2 of 473 commits carry a Claude co-author trailer, so the roles are stated in the README, not left to the history. |
| RC-11 | Whether `requires-python` is raised to 3.12 (from RC-5) | **Decided (owner, 2026-12-27):** kept at `>=3.11`, CI runs 3.11; no strong preference except one version. **Superseded by RC-13 (owner, 2026-12-28):** raised to `>=3.12`. |
| RC-13 | Which Python CI runs, now that 3.11 fails (§ Built, task 1) | **Decided (owner, 2026-12-28): (a)**, `>=3.12`, CI on 3.12 (§ Built). The options were: (a) `requires-python` raised to `>=3.12` and CI on 3.12, the version every session and run uses: the case removed, the two scripts fixed by it, a 3.11 user refused at install. (b) The floor kept at 3.11: `math.fsum` at `stops/plan.py:72` and the scripts guarded, CI on 3.11; plans then match across versions only where a test pins them, the other float sums unchecked, and every later replay is recorded on 3.12 while CI runs 3.11. Recommended: (a), RC-11's «no strong preference except one version» with the evidence it lacked. |
| RC-12 | How V1 is closed | **Decided (owner, 2026-12-27):** version 1.0.0 with the tag `v1.0.0` (task 8). A GitHub release with notes is not decided; the tag is enough to name the point the README describes. |

From slice 11's sync (2026-12-18, owner): **a failed research or tool call in
a live run** has no slice. PLAN.md § 5's second checkbox says it is exercised
offline only (testing § 6's fault scenarios), the recording leaves it out
(above), and the V1 acceptance line "Incomplete research does not become
fabricated certainty" rests on it. Either a live fault run goes here, a cost
the owner approves (memory: ask before costly validation runs), or § 5's box
is marked not V1.

From slice 12's sync (2026-12-23, owner): **the rider page is the MD
report converted to HTML**, `report/report-v<N>.html`, its maps linked to
the `report-v<N>/` folder rather than inlined, so it is shipped with that
folder. Both the MD and the HTML name the run's id and paths in *About this
report*, so a static example report (RC-2) published as written carries
them; whether they are public-safe is RC-2's and milestone 7's check.

## Done when

1. The smoke run's report serves the request (three days, the start
   times, 70 and 90 km, historic sites) or names what it does not serve.
2. The correction is a new plan version with the pinned night kept, day 2
   at 10:00 and the attraction in it, or the conflict put to the rider.
3. A visitor finds the GIF, the prompt used and the example report from the
   README; the GIF runs about 60–90 s, the transcript's pane beside the
   rider page, labelled as rendered from a live run with a model as the
   rider. The owner judges it shows the workflow.
4. CI is green on the published branch.
5. Milestone 7's boxes ticked or marked with why not; no secret in any
   commit; the topics set and the repository public, on the owner's go.
6. V1 closed: PLAN.md's boxes ticked with their evidence, the package at
   1.0.0 and tagged `v1.0.0`.
