# Slice 13 — the recording, and the publication check

**Status: in progress (2026-12-29).** Tasks 1 to 5 are done; task 6, the
README and documents, is next. Scope, tasks and *Done when*
agreed with the owner on 2026-12-27 (RC-1, RC-4 to RC-12 decided that day,
RC-13 on 2026-12-28). The slice closes V1 as 1.0.0 (task 8). PLAN.md
§ V1 scope is the scope and § Slice order its place.

**State by task** (§ Built holds what each done task built; § Design still
open, each open point):

| Task | State |
|---|---|
| 1 CI | **done** (2026-12-28): green on `wip_v1` at `32485d1`, red on a deliberate ruff failure; Python 3.12 (RC-13) |
| 2 The scenario | **done** (2026-12-28): `tests/fixtures/smoke/vision/`; a dry run fits the correction in 5 h 53 min of 8 h |
| 3 The renderer | **done** (2026-12-28): `scripts/demo/render.py`; the GIF's concept approved by the owner on `20261227T112712Z` |
| 4 The smoke run | **done** (2026-12-29): take 2 `20261228T195705Z-multi-day`, its GIF `docs/media/demo.gif` accepted at 101 s (owner); take 1 `20261228T182036Z-multi-day` set aside; both reviews' findings closed and the reviews removed, never committed (owner, 2026-12-29); what they found is in § Built, task 4 |
| 5 The static example | **done** (2026-12-29): `example/report/`, take 2's final report; the tracks' sources in `example/README.md` (RC-9); its *Done when* (opens from the README on GitHub, maps drawn) is checked with task 6's README and a push |
| 6 README and documents | **in progress**: README.md's first draft with the owner (2026-12-29), its outline and motivation as in § Design still open, task 6; the procedure check and QuickStart from a clean clone done (§ Built, task 6); PLAN.md § 5's failed-call box marked not V1 (RC-6), a V2 item in future/v2.md § 3; the README checked against what is built; stale instructions removed; what is left is the owner's look at the README draft |
| 7 The publication check | after 6; ready to build |
| 8 V1 closed as 1.0.0 | last; whether a GitHub release goes with the tag is open (RC-12) |

**To pick up: task 6**, README and documents (§ Tasks, task 6; § Design
still open, task 6). First the README's outline and first draft to the
owner, its motivation from § Design still open, task 6, item 3; the
procedure check, step by step, alongside it.

§ Tasks holds the order and each *Done when*.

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
   1–1.5 MB. **Raised to 4 MB (owner, 2026-12-28)** for a smoother scroll
   of the end card's page (§ Built, task 4). Only the final GIF is committed.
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
   no HTML, which GitHub shows as source. **Superseded (owner,
   2026-12-28):** the final version only, MD only.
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
4. *Decided (owner, 2026-12-29):* the launcher (`scripts/runtime/plan_trip.sh`)
   defaults to Sonnet at high, the recorded run's and the smoke runs'
   setting, so the README's demo command is the GIF's; built the same day,
   its comment, the README's line and the testing documents that named
   Opus at medium updated. The GitHub topics are set by the owner.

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

*Done when* met (owner, 2026-12-28): `wip_v1` at `32485d1`, pushed by the
owner, green in about 5 min; a scratch branch `ci-red-check` adding an
unused import to `scripts/demo/render.py` red at `ruff check` (F401), then
deleted. No pull request is needed: the workflow runs on every push.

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
(below; the final cut list is task 4's):
17 frames, 60 s, 0.38 MB, 11 s to render. The size is well under the
design's 1–1.5 MB estimate: the frames held, not animated, compress.
The owner's look (2026-12-28): «gif concept is ok, we can start work from
that».

The prototype's cut list, the model for task 4's (`--check` prints each
beat's events and caption without a browser):

```json
{
 "format": 1,
 "run_id": "20261227T112718Z-multi-day-short",
 "label": "Rendered from the session transcript of a live Claude Code run; the rider is a model given a brief; shortened and sped up.",
 "beats": [
  {"caption": "the request, typed as the /plan-trip command in Claude Code", "hold_s": 7, "events": [{"who": "command"}, {"who": "skill"}, {"who": "call", "has": "new-run"}]},
  {"caption": "what the planner will plan from: each value the rider's, or assumed", "hold_s": 9, "events": [{"who": "planner", "has": "Planning from this", "keep": ["Planning from this", "| |", "|---", "| Dates", "| Start", "| Distance", "| Night", "| Stops", "| Country"]}]},
  {"caption": "delegation: research workers started in the background", "hold_s": 9, "events": [{"who": "call", "has": "Research day 1 sights)"}, {"who": "call", "has": "Research day 1 extra sights"}, {"who": "call", "has": "Research day 2 sights"}, {"who": "call", "has": "Research day 2 food"}, {"who": "planner", "has": "The research is merged"}]},
  {"caption": "the plan saved and validated", "hold_s": 6, "events": [{"who": "call", "has": "validate-plan runs/20261227T112718Z-multi-day-short/plans/plan-v1.json"}, {"who": "planner", "has": "The plan passes its hard limits"}]},
  {"caption": "the rider page, version 1: the trip's map", "hold_s": 8, "page": {"version": 1, "at": "The trip as a whole"}, "events": [{"who": "planner", "has": "Here is your final plan", "keep": ["Here is your final plan", "**Day 1**", "**Day 2**", "**Checks:**"]}]},
  {"caption": "the correction", "hold_s": 6, "page": {"version": 2, "at": "Day's time"}, "events": [{"who": "rider", "has": "One change before I accept"}, {"who": "planner", "has": "Moving day 2 to a 10:00 start"}]},
  {"caption": "what changed and what was kept: day 2 at 10:00, day 1 as it was", "hold_s": 10, "page": {"version": 3, "at": "Day's time"}, "events": [{"who": "rider", "has": "One change before I accept"}, {"who": "planner", "has": "I've moved day 2 to a 10:00 start", "keep": ["I've moved day 2", "**Day 2**", "What changed on day 2"]}]},
  {"caption": "github.com/e-dul/gpx-to-trip", "hold_s": 5, "card": "**GPX to Trip** — a cycling trip planner built on Claude Code\n\nThe example report and the prompt used are in the README."}
 ]
}
```

**Task 4, the smoke run** (2026-12-28, in progress). Take 1,
`20261228T182036Z-multi-day`: $6.71, 9 of 9 labels; the castle entered plan
v1 before the correction (its review, removed 2026-12-29).
Rendered from it for the owner's feedback (owner, 2026-12-28: «use this
take», a second run decided after). The owner's notes on the first GIF and
what was done:

- dark mode for the rider page: set aside (owner);
- the ranking and the research per day: three beats from the planner's
  messages; first shown beside the dev page, then without it (owner: «just
  a noise»), the track staying beside them;
- a link to the example report: the end card names
  `example/report/report-v2.md`, MD only, task 5's point 1 kept (owner: a);
- the correction and what changed: one beat, the days' table of page v1,
  then of v2 (owner: the first GIF's view was better);
- the report after the replan: the end card beside page v2 scrolled from
  its top until *Decisions and trade-offs* has ended (owner); then smoother,
  60 steps of about 130 px, held 1 s where it starts and stops, the budget
  4 MB (owner);
- before the first plan, the track as given: its map and height profile in
  one line, no day or stop; then named as the report's maps are, from the
  run's first discovery pass (owner).

Built in `render.py` for them: a beat's `page` a list, shown in turn; a page
`through` a section in `steps`, from the top until the section ends at the
pane's foot, held `PAUSE_S` (1 s) at its first and last step; a card
with a page; a line above the page naming it; the track view
(`report.map.track_profile`, which takes a discovery pass and names its
start, its end and the towns between by `report_maps`' own rule, moved into
one helper; the dev page passes none and is unchanged, so no package
version). The dev page as a page was built and removed
the same day, nothing else showing it. Decided while building: a table row
kept brings its header and delimiter rows, so a cut list names no `|---`
(two tables of one message shared that line); the compaction summary is not
the rider's (`export_dialogue`, the review's item 3); a shell prefix joined
by `&&` is cut as one joined by `;`.

Take 2 (2026-12-28, the owner's go): the brief declines an evening visit
in Nowy Sącz before the correction and takes the planner's visit lengths,
and the correction turn is `verbatim` (smoke_run.py's `verbatim_answer`,
testing § 13), so the recording quotes vision's sentence. $5.96, 9 of 9
labels, closed by acceptance at 12 rider messages, no compaction. The
planner put night 2 at Gródek (km 133), so the castle was mid-day 2 and in
its own proposal, accepted; the correction found it there and moved day 2
to 10:00, which made a conflict (the Gothic House reached 4 min before its
mapped close), dropped by the rider in v3. Its GIF from a cut list of nine
beats, the conflict a beat of its own: 86 frames, 91 s, 3.54 MB.

Take 2 chosen (owner, 2026-12-28: «take 2 looks ok»), with these notes
and what was done:

- after the nights are agreed, the map with the days in their colours: a
  beat for the split (the planner's options, the rider's «A.»), and beside
  it and the three beats after, a page `{"split": N}`: plan version N's days
  as the report's trip map draws them (`report_maps` with no day rows, so no
  stop), from the run's first discovery pass;
- the profile's last name over the one before it: the report's own profile
  did it too («Ostrów» over «Wojnicz», «Szczawnica» against «Krościenko nad
  Dunajcem»), each name placed alone. Fixed in `report/profile.py`: the
  start's and nights' names placed first, then the towns by km, a town left
  out where its name would touch one placed (slanted alike under 21 px
  apart, or rising towards each other across the same width); the map keeps
  every name. Tried on take 2's run: of its eight drawings only the trip's
  and day 1's profiles change. 0.104.1, a patch: a report's drawing changes
  and nothing else; run-layout.md's profile row says so. Seen and left: a
  long name at the profile's top edge is clipped («Krościenko nad Dunajcem»);
- the correction's and the settled conflict's right pane, a map that said
  nothing of the change: day 2's stops table in v1, v2 and v3 instead (owner;
  also for the beat after). A phrase inside a table now scrolls to the
  table's head.

The GIF: 10 beats, 89 frames, 101 s, 3.67 MB.

Its rider pages redrawn with 0.104.1 (owner, 2026-12-28), so the GIF shows
the fixed profile: on a copy of the run, each report version's maps and
profiles drawn again by the package from that version's own plan, its
discovery pass, its validation figures and the track (save-report's readers
and `report_maps`, `map_svg`, `profile_svg`), the pages' words untouched;
the GIF rendered from the copy. All 12 maps came out byte for byte as the
run wrote them, so the inputs were read as save-report read them; of the 12
profiles, the trip's and day 1's in each version changed. The run itself
keeps its 0.104.0 drawings. A recut from the run as written shows the old
profile until it is redrawn the same way. Task 5's example report is the
run's as written (RC-4); whether it takes the redrawn drawings is task 5's
to settle with the owner.

The GIF's weight (the frames' added size, measured 2026-12-28): the scroll's
60 frames about 45 KB each, 2.7 MB of 3.43; beats 1–7 0.69 MB, the
largest a change of rider page (about 80 KB). Tried and not taken: 26, 60
and 120 steps gave 1.85, 3.41 and 6.06 MB; no dithering saved under 1%;
16 colours took 120 steps from 6.06 MB to 4.4 MB and lost the maps' colours;
the palette from whole frames (`stats_mode=full`) 2%; a palette per frame
was 7 times larger. A scroll is costly in a GIF, which cannot encode a
picture moved. That measurement was on an 8-beat cut (82 frames, 82 s,
3.43 MB); the committed GIF is the 10-beat cut above, 101 s and 3.67 MB.

Its length accepted (owner, 2026-12-29): 101 s, over § Done when's «about
60–90 s», kept as it is. The reviews' findings closed (owner, 2026-12-29):
take 1's four fixed by take 2's brief, the reader fix and the `verbatim`
turn; take 2's, the castle already in day 2 before the correction, accepted
as the run is, no new take (§ Done when's second item met; `example/README.md`
and the GIF say so).

**Task 5, the static example** (2026-12-28). `example/report/report-v3.md`
and `report-v3/`, take 2's accepted version (owner: «just take final report
version»), its drawings the redrawn ones (0.104.1, § Built, task 4; offered
to the owner with the copy, the text the run's as written but for the
run's id, taken out of *About this report* (owner: the id names nothing
published)). 268 KB. Its
eight image links resolve beside it; no home directory, `/tmp/` path,
e-mail address or variable in it; the phone numbers it holds are a parish's
and a museum's, from the research. `example/README.md` written: the run and
how it was driven, the opening and the correction as sent, that the report
is not regenerated, the redrawn drawings, OpenStreetMap's attribution. The
tracks' sources (RC-9) added on the owner's word (2026-12-29), a table
under *The tracks*: `multi-day.gpx` the official Velo Dunajec, shortened
to start in Nowy Targ; `multi-day-short.gpx` the Barycz Valley trail, edited
to finish in Głogów; `multi-day-alt.gpx` from pobierzgpx.pl and
`single-day-alt-loop.gpx` from velomapa.pl, as their files name;
`single-day.gpx` and `single-day-alt.gpx` the owner's own routes.

**Task 6, the procedure check** (done, 2026-12-29: ten differences, nine
fixed in the text, P-8 moved to V2; the procedure at 1.11v,
`docs/development/workflow/procedure.md` saying it matches). The procedure
(docs/trip-planning/procedure/, 1.10v) read against
`.claude/skills/plan-trip/SKILL.md`, step by step in the index's table, each
difference with its likely reason, put to the owner in batches (memory: no
document wins by default). Last aligned in slice 9f (2026-12-10); both have
changed since.

*Batch 1: the index, the run, §1 and user-input.md*. **Decided (owner,
2026-12-29): P-1 to P-3 as recommended**, applied the same day, the
procedure at 1.11v. `docs/development/workflow/procedure.md` says it matches
1.10v; updated when the check ends.

- P-1, *the order of the steps.* The skill's opening sentence walks «§1 …
  §7 with §8, and §9 in that order», while its own steps save (§9) before
  validating (§8), review the trip (§7) after validation, and start §2 and
  §3 before §1's read-back. The index's «In two places it is not the
  numbers' order» names two of those (§5's first stages before §4.1, §9's
  save before §8). Both texts describe an order older than the steps.
  Recommended: the index names every place, the skill's sentence says «in the
  order of the steps below».
- P-2, *daylight at §1* (D-75). request.md: daylight is not raised or asked
  at §1, and what the rider says of it is kept in their words, never made a
  finish time. The skill says so only at step 4.1 (`finish_after_dusk`), so
  a first message saying «home before dark» has no rule at §1, beside a rule
  that turns a finish into `limits.max_finish_time`. Likely the skill's
  trim (b5f77f9) or never carried. Recommended: one line in the skill's §1.
- P-3, *the index's Purpose and V1 boundaries.* The purpose's second
  sentence has typos («expecations», «proposition»); «V1 boundaries» names
  the version the README now calls 1.0.0. Recommended: the typos fixed, the
  heading kept (V1 is the plan's term, and the procedure is read by the
  planner, not the visitor).

No difference: the run's opening and the multi-day save before discovery
(D-84); the read-back, one thing per question, the daily time frame (D-104,
D-105); day counts (D-103); day terms and their read-back (D-72, D-105);
the derived deadline and buffer (D-69, D-74); start date and stretches
(A-11, D-101); lessons stay in the run (index, skill § Report to the user).

*Batch 2: §2, §3 and §3.1*. **Decided (owner, 2026-12-29): P-4 and P-5 as
recommended**, applied the same day; P-4's missing words added to
future/v2.md § What the request asks and a stop records.

- P-4, *the rider's pick at §3.1.* stops.md says an answer given here
  «reaches the request record rather than stopping in the conversation», and
  user-input.md counts «which of two places of the same name was meant» as an
  answer that extends the request record. What is built records the pick in
  the stop candidates (D-55: `save-stop-candidates` «records the agent's or
  the rider's choice»; the skill's `settle-stop`), which is the record
  `propose-stages` and the checks read, but holds none of the rider's words:
  those stay in `dialogue.jsonl`. An answer that adds words about the place
  («at the market square») is a line amended in the request, as user-input's
  form says and the skill's §1 applies. The procedure is older than
  `settle-stop`. Recommended: stops.md and user-input.md follow what is
  built (a pick reaches the stop candidates; words about the place, the
  request); the rider's words for a pick in no record noted for V2, not
  critical, the dialogue keeping them.
- P-5, *re-asking a cached answer.* places.md: «a stop that turns on
  something that changes is re-asked rather than read from [the store]». No
  rule in the skill or the code says when: the skill names `--refresh` as
  «the deliberate re-ask»; the store keeps an answer 30 days, an empty one 7
  (`constants/network.py`), its age carried into the source record (R-05,
  D-12). What changes for a stop (hours, open or closed) is §5's research,
  read from live pages. Recommended: places.md says what is built (the
  store's own expiry, the age kept as evidence, what changes researched in
  §5), the sentence's promise dropped.

No difference: §2's verdict on the track (one-way for a loop, a length
unlike the trip) and missing elevation counted flat (D-09); §3's first pass
and what a later request adds (D-84), what is sent (D-19), unknown against
none found, `offset_m` never a detour, a pass its own artifact (D-22), the
left-out kinds told in rider words; the gaps and the density, read at §4
(`windows`, D-94) and §5a (clusters); §3.1's readings by id, nothing
matched by judgement (D-55), no guessed position, off-ride parts (D-107).

*Batch 3: §4, §4.1 and §5*. **Decided (owner, 2026-12-29): P-6 and P-7 as
recommended**, applied the same day.

- P-6, *a yes to a fill with no figure.* research.md §4.1: «A yes without a
  figure cannot reach the day … so the figure is asked in the same
  question», «a yes is recorded in the request — the day, the minutes, the
  rider's words», and a fill answered for the trip «carries a figure that
  applies per day». D-68 as amended (owner, 2026-12-27) records the lines,
  not a figure: the rider's figure where they gave one («up to 30 min» is
  30), none for an «ok» to a proposal, whose minutes are the lines'. The
  skill follows D-68 (`spare_time_taken`, `minutes` left out for «ok»). The
  procedure was not updated with the amendment. Recommended: research.md
  says D-68's rule: the question asks whether and how much, a yes to a
  proposal records its lines and the rider's figure only where given; a
  trip-wide answer reaches each day as that day's lines.
- P-7, *research that undermines a night.* research.md §5: research that
  undermines a chosen day end is put to the rider in the message after the
  merge, the boundary kept, what research found recorded as an uncertainty
  on that day and in the overnight suggestion; restaging is the rider's
  correction (§10). The skill says none of it at step 5c; its pins keep the
  night (a pinned night «moves only as a new locked line»), so nothing is
  moved silently, but nothing tells the planner to say it or record it.
  Rare in what is built: a night's services are researched only where the
  rider asks (D-107). Recommended: one line in the skill's 5c message list.

No difference: §4's outline, pins and asked splits (D-103, D-104), the
ways out in order (D-60), the buffer (D-74, D-94), the selection and its
reason (D-59), a violating variant kept only in the rider's words (D-57);
§4.1's two rounds and their content (D-65, D-67, D-68, D-88, D-89, D-90),
one day at a time (D-106), what does not depend on research (D-98), the
floors after the merge (D-14); §5's funnel and ranking order (D-78), the
budget (D-36, D-64, D-77), briefs not composed (D-79), no-candidate topics
(D-70), the boundary and the merge (D-41, D-96, D-109), a failed topic
offered both ways (skill step 8, D-71), the message after the merge.

*Batch 4: §6 to §9*. **Decided (owner, 2026-12-29): P-8 is V2** (a bigger
gap than one line), an item in future/v2.md § Better scheduling and fallback
options, the procedure's §6 text kept as the intent; **P-9 as recommended**,
applied the same day, its reason a V2 item beside P-8's.

- P-8, *time in a dense area.* stops.md §6: where candidates are packed
  close, time in the area («an hour in the old town») is a better stop than
  one visit, the density measured, the duration the rider's, any
  established place in it offered beside the allowance. The skill never
  says to offer one: its fill proposes «the ranked places in the entry's
  labelled `windows`», place by place. What is built allows it: a stop line
  at a town («Sightseeing in Nowy Sącz», take 2's dry run) resolves to the
  settlement (D-83), its minutes the rider's. Recommended: one line in the
  skill's §4.1 fill: a window with a high `peak_ratio` in a town may be
  offered as time in the town at the rider's minutes, beside its
  established places, never a figure of the planner's.
- P-9, *a warning carried across revisions.* validation.md §8's *Done
  when*: «A warning that survived a revision is reported as carried, with
  the plan version it first appeared in». Nothing built does it:
  `validate-plan` records a verdict per version (D-66) with no link to an
  earlier one's issues, and the skill says nothing of it. Recommended:
  validation.md drops the obligation from *Done when* and keeps the reason
  as a V2 item (`validate-plan` naming a warning's first version), not
  critical: each version's verdict is recorded and the report carries the
  newest.

No difference: §6's three adjustments (D-60, D-65, D-86), whose minutes
(D-90), only shops (D-89), detours over the stop (D-86), the reduced form
asked with both forms (skill 5c), off-ride parts (D-39, D-107), mapped
hours a lead (D-40, L-08), asked against retrieved (D-04a); §7's review on
the same call (D-108), a change proposed and never applied (D-103); §8's
exits, the over-limit split (D-57), `research_answered` (D-71); §9's
template and the agent's prose (D-13, D-16, D-66), the buffer's one name.

*Batch 5: §10, the skill's ending and the index's Completion*. **Decided
(owner, 2026-12-29): P-10 as recommended**, applied the same day.

- P-10, *a partial result against the skill's Done when.* The skill's
  *Done when* asks `plan-v<N>.json` to validate at exit `0` and the run to
  be `complete`; its own step 8 and step 10, and the index's *Completion*,
  close a partial result `complete` on the rider's acceptance: a plan on a
  split the rider kept over a hard limit fails `hard_limits_respected` by
  design (D-57), a topic the rider took the plan without fails
  `research_answered` (D-71). A planner reading the list last would take a
  partial result for an unfinished run. Recommended: the line reads
  «validates at exit `0`, or is a partial result reported as one, each
  check it fails named in the report» (the report already opens with a
  partial result's gaps, D-57).

No difference: §10's re-entry at the earliest step reached (R-06), the
reach per kind of change from `propose-stages`' `reach` (D-103), the
previous plan's stops compared before a selection (D-89), the floors
(D-14), what changed and what was kept said (D-95), locks released only in
the rider's words (D-72); an uneven trip after a pace change is step 8.1's
review on every saved version; the close on acceptance (D-98), the
dialogue export (D-97); the required notice as the report prints it.

**Task 6, QuickStart from a clean clone** (2026-12-29). `git clone` of
`ffd023e` from the local repository into a scratch folder, then
QuickStart's commands as written: `uv sync` (0.7 s, every package from uv's
cache, so a machine with an empty cache was not tried), `uv run pytest`
3676 passed and 2 skipped in 2 min 4 s, `uv run ruff check .` clean,
`state_summary.py` written to the untracked `docs/generated/state.md`,
`gpx-to-trip --help`, a command's `--help`, `schema --model trip-request`,
the Python example (180.9 km, 874 m) and `bench_endpoints.py --dry-run`;
the clone left clean. Found and fixed: the clone URL's placeholder
(`your-account`, now `e-dul`); *What is not here yet*, which listed the
research, the request loading, the report and the workers as missing,
replaced by a pointer to the README; `ruff format .` reformatting a Python
sketch in `docs/plan/future/research/router-cascade.md`, formatted. Not
tried: the clone over HTTPS from GitHub, private until task 7.

**Task 6, the README against what is built** (2026-12-29). Each claim of
the draft read against the code or a run. Held: the Overpass default
(`constants/network.py`), the contact in every User-Agent and Wikimedia's
10 a minute without one (`utils/network.py`, `constants/network.py`),
geosearch for a linkless sight (`prefetch`), the launcher's settings
(`planner_session.py settings`: sandbox on, `failIfUnavailable`, every
session transcript denied, `--strict-mcp-config`), the run's folders, the
report's notice, register and checklist (`example/report/report-v3.md`),
the workers' model. Corrected: «the other commands make no network
requests» left out `save-research-plan`, which fetches what a rider's added
place lacks (`cli/research_plan.py`); the climbing sentence now says a
rider's own average speed carries no climbing penalty (A-05a), rest per
climb still counted (A-12); «a few places a day» is the day's retrieval
budget (`DEFAULT_RETRIEVAL_CAP`, A-17); *Preparation and verification* is a
section, not the plan's end, and the register closes the report before
*About this report*.

**Task 6, stale instructions removed** (2026-12-29). A search of every
tracked document outside docs/plan/, docs/specification/ and the fixtures
for the README's old sections, «planned», «not yet», «early development»,
the clone placeholder and 3.11. Fixed: QuickStart's pointer to the README's
*Getting started* (now *Quick start*); the dev skill's § Scope, which said
the README lists planned capabilities (it now describes what is built, the
plans in docs/plan/); AGENTS.md's reading row «README.md for the status»
(now «for what works»). Already fixed in this task: QuickStart's *What is
not here yet* and clone URL, the launcher's default in the testing
documents. Left: the matches that name planned work in the plan files or
describe history; `docs/generated/` is git-ignored, its old drawings
untracked. Seen for task 7: future/v2.md § The sources the repository
ships says the shipped local facts quote pages the package never queries,
an attribution question for the publication check.

**Task 7, the publication check** (in progress, 2026-12-29). Findings, put to
the owner the same day. **Decided (owner, 2026-12-29):** T-2 (a), left as
it is, as RC-8; T-3 published as it is, the dates and places not private;
T-4 as recommended, the README's line added; T-5 the owner merges
`wip_v1` into `main` before the repository is made public. Left: the
merge, the topics and the visibility, each the owner's on GitHub.

- T-1, *keys, tokens and credentials*: none. `gitleaks detect --log-opts=--all`
  (gitleaks found at `/usr/bin/gitleaks` on the owner's word; the first
  `which` missed it): 478 commits, no leaks. `--no-git` over the working
  tree: 326 findings, every one under the git-ignored `runs/`, none in a
  tracked file. Before it, `git log -p --all` (480 commits, 49 MB) grepped for AWS, Anthropic,
  OpenAI-style, GitHub, Slack, Google and Hugging Face key shapes, private
  key blocks, bearer tokens, `api_key|secret|token|password = <value>`, the
  model providers' variables with a value, and file names like `.env`,
  `*.pem`, `id_rsa` or `credentials`. The one variable with a value is
  `GPX_TO_TRIP_CONTACT=you@example.com`. E-mail addresses in the history:
  the project's address, `example.*` placeholders, and two public addresses
  of places from research (a parish and a museum).
- T-2, *the owner's user name in paths.* `/home/emil/…` in 13 tracked
  fixture files (worker results citing their brief's path: scenarios
  `multi-day-alt`, `multi-day-short`, `route-1`, `route-1-research-faults`),
  `-home-emil-…` or `~/gpx-trial…` in docs/plan/slice-13.md and
  testing § 7, and 53 lines of the history.
- T-3, *the owner's words in fixtures* (RC-7). The 42 files: 39 with
  `stated`, `quotes` or `from_words` (request records and scenario inputs)
  and the 3 dialogue fixtures, which hold each row's time and role and no
  text. 155 distinct quotes, none naming a person. Dates: «date is dec 4tf
  2026», «lets consider it starting july 5th 2027», «… may 3rd 2027»,
  «Saturday 5 and Sunday 6 June 2027», «Saturday», «on Friday», «Tomorrow
  at 9:00». Places: on the six example tracks, the owner's own two routes
  included (Bardo, Srebrna Góra, Bielawa, Świdnica and a 17:00 train there;
  Żmigród, Milicz), and Głogów.
- T-4, *attribution.* Held: OpenStreetMap on every map and profile of the
  example report (8 of 8) and in its register; Wikipedia's licence in the
  report; the tracks' sources in example/README.md (RC-9); the recordings
  under tests/fixtures are authored stand-ins (Wikipedia extracts «not
  kept», websites' bodies under 250 characters). Open: the shipped local
  facts (`src/gpx_to_trip/data/local-facts/PL.json`) are facts from
  zielonalinia.gov.pl (25 citations), biedronka.pl and marketdino.pl, each
  with its URL and retrieval date; the README's *Sources and attribution*
  names only what the package queries.
- T-5, *what a visitor sees.* `origin/main` is at `26caa79` (2026-10-26),
  470 commits behind `origin/wip_v1`; GitHub shows the default branch's
  README, so a public repository shows the October one.

**Task 2, the scenario** (2026-12-28). A scratch dry run (testing § 6,
`scripts/testing/dry_run.py`) of `example/request.json` at 18 km/h on
`tests/fixtures/recordings/multi-day`, two cases:

| Case | Day 1 | Day 2 | Day 3 |
|---|---|---|---|
| first plan | 11:00–16:16 (5 h 16 min), 61.0 km, ends Szczawnica km 61.0 | 09:00–14:37 (5 h 37 min), km 61–123, ends near Wola Kurowska | 09:00–14:24 (5 h 24 min), to km 180.9 |
| the correction: night 1 locked at km 61, day 2 at 10:00, the castle ruins 20 min at km 113.0 | as the first plan | 10:00–15:53 (5 h 53 min), the castle at 14:05 | as the first plan |

Validation `warn` on both, its only check `research_answered` (the dry run
does no research). **Expected outcome: the night kept, day 2 at 10:00 with
the castle, 2 h 7 min under 8 h**; the conflict beat is not expected. One
difference in the dry run is not a fit question: with no place given for
the reading, the stop shows as «Sightseeing in Nowy Sącz»; the
`castle-on-day-2` label needs the live planner to settle the stop at the
OSM place, as `20261227T112712Z` settled the Milicz palace.

`tests/fixtures/smoke/vision/scenario.json`, loaded clean by
`smoke_run.load_scenario` (no test reads the smoke folders, so that call
is the check). Decided at build, by recommendation:

- the opening is vision's request word for word as the `/plan-trip`
  command with `@example/multi-day.gpx`;
- dates Tuesday 8 to Thursday 10 June 2027, weekdays, so no Polish Sunday
  trading enters the beats; 18 km/h; the 8 h limit at *normal*;
- the correction as a turn after `plan_saved`: «Keep the overnight area,
  start day 2 at 10:00, add the royal castle ruins in Nowy Sącz, and stay
  within my daily time limit.»; the kept night and day 2's change are
  *strong* in the brief, so the rider complains if a plan drops them;
- the probes are the track's own, `tests/fixtures/probes/multi-day.json`;
- caps 16 rider messages, 300,000 output tokens, 3600 s;
- nine labels on existing judges: `night-1-kept` (`day_kept` day 1),
  day 2 at 10:00, day 1 at 11:00, the trip's start at 09:00, 70 and 90 km,
  the 8 h limit (`request_value`), `castle-on-day-2` (`place_in_plan`,
  «Zamku Królewskiego»), `every-day-researched` (`days_researched` 1–3).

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
