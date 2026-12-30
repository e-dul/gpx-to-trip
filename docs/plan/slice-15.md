# Slice 15 — the live console over today's planner

**Status: closed (2026-12-30).** The first slice of V2's scope, approved by the owner on 2026-12-30:
docs/plan/future/v2.md § *V2's scope*.

**To pick up:** nothing. Once a commit holds this text, docs/plan/history.md names that
commit and this file is deleted.

## What it is for

A trip planned live on the page: today's planner and its skill, unchanged,
behind the page that so far plays back closed runs. Every later slice of V2 is
judged on it. The look stays as it is, at least at first (owner, 2026-12-29).

## What it holds

- `session/` over the Agent SDK with today's planner and skill
- Text streamed, stop, resume after a reload and a server restart, permission
  prompts on the page
- One turn at a time, each question with an id
- The session id and the turn's end recorded with the run
- Run documents written to a temporary file and renamed
- The rider's wait added to `transcript_stats.py`, which the targets need from
  16 on
- What the page shows during a long command, discovery above all, decided in
  the slice

## Done when

- The owner plans a 3-day trip on the page from the request to an accepted
  plan, every wish in the plan or named as not served
- The server is restarted once on the way and the run goes on
- The closed run plays back the same
- The terminal's `/plan-trip` still works

## What is already known

- **`web/` plays back a closed run**: chat, route, reports, the planner's
  turns, on a FastAPI server and a React client (D-111 to D-118).
- **The page stays thin**: it knows the open question, an answer, and what is
  new in the run, so slices 19 and 20 can replace the planner behind it.
- **A tracked test needs a dialogue written for it**: the recorded ones hold the
  owner's words.
- **The console is busy, and it is the main usability issue** (owner, slices 9c,
  10 and 11a). In slice 11a's run, 20 of 39 planner messages were under 200
  characters, and questions from one day were carried into the next day's
  message. Folding the texts between calls (D-116) answers the first; showing
  every day's draft before its questions is slice 16.
- **The login** is the installed CLI's subscription, for one person on their own
  machine. Anything hosted needs an API key, billing, and the terms checked.
- **The sandbox depends on the machine**: stock Ubuntu needs the AppArmor
  profile for bubblewrap (testing § 12), and `failIfUnavailable` stops the
  session without it, so the page has to say why. macOS is untested.
- **The SDK is before 1.0**, and an update can move its options and messages.
  It stays locked in `uv.lock`; the transcript records the CLI's version.
- **Driven-run baselines** were VS Code sessions, so the first runs on the page
  are measured anew, not compared with them.

## What was checked for the design

Offline, on 2026-12-30, on the runs `20261221T143734Z-multi-day-alt`,
`20261223T082700Z-multi-day-alt` and `20261226T201739Z-multi-day-short`:

- **Discovery's progress is already in the run while it runs.** An
  `overpass_query` event is appended as each query is answered
  (`_log_query`, `cli/places.py`). In the third run, discovery took 105 s
  uncached and its seven events came 8 to 24 s apart. Other commands are
  known only at their end; the longest there was `prefetch-references`, 71 s.
- **The planner starts turns of its own**: 10, 4 and 4 task notifications in
  the three transcripts, a background command or a worker returning. So a new
  planner message can appear while the rider is typing.
- **A resumed session could not read its own transcript.**
  `planner_session.denied` refuses every transcript and session scratch there
  at the start, the resumed session's own among them (shown on a made-up
  folder). The skill's close exports the dialogue from it.
- **A view re-read during a write breaks.** With one thread rewriting a large
  document through `Run.write_json`, 284 of 336 reads were not valid JSON.
- **The planner's closing words are in no run**: 1,520, 1,909 and 1,121
  characters after `close-run`, since the export comes before the close.
- **Re-reading everything is cheap**: a run and its transcript load in 35 to
  56 ms, and the last state takes 23 to 29 ms. No incremental reading.
- **FastAPI 0.170.3, already locked, has server-sent events** (`fastapi.sse`).

From the SDK's source (0.2.205), read and not run: `include_partial_messages`
streams text; `can_use_tool` is called for a call the rules would ask about;
`interrupt()`; `session_id` and `resume`; a result's `terminal_reason` and
`origin` say whether a turn was cut and what started it. `receive_response`
stops at the first result, so the page reads `receive_messages`, or a turn the
planner starts itself would be missed.

## What the probe showed

Task 1, run on 2026-12-30: CLI 2.1.357, SDK 0.2.205, Sonnet at low, about
$0.18. The script is `runs/.evidence/slice-15/session_probe.py` (untracked). It
ran the launcher's sandbox and permission mode, with neither the skill nor the
research workers.

| Asked | Found |
|---|---|
| Text in parts | Yes: 150 words in 66 parts, the first after 0.8 s |
| The transcript at a turn's end | It holds the last text by then: 0 to 2 ms after the result, 15 turns |
| A background return | Starts a turn that `receive_messages` sees, its result marked `task-notification` |
| A message sent at that moment | Taken into the same turn, and both answered: one result for two inputs |
| A permission prompt | Reaches `can_use_tool`, allowed and refused; it came with no title, so the page writes its own sentence |
| A stop | The turn ends (`aborted_streaming`, `aborted_tools`), its partial text kept in the transcript, and the next message works |
| Background work at a stop | **A worker is killed; a command goes on**, and its return starts a turn although the rider had stopped |
| A stop in the export | **Its marker is read as the rider's words** (`[Request interrupted by user]`, and *for tool use*) |
| Killed with a command out, then resumed | Same session id and transcript; the planner is told that the command did not finish, and ran it again on «Go on.» |
| The resume itself | Sends a result with no text before any message, so a result is not a turn's end; the transcript's `end_turn` is |

What follows: the rules stand. The page says before a stop that research
under way is lost, and shows background work still out after one.

## The design

1. **The conversation is read from the session's transcript, live and closed
   alike**, by `export_dialogue`'s reading, and from `dialogue.jsonl` where the
   transcript is gone. The server writes nothing into a run. It adds only what
   no file holds yet: the text being streamed, the command running, and a
   permission prompt waiting. Closed runs then show the closing words too, up
   to the end of the turn that closed the run.
   *Rejected:* the server writing `dialogue.jsonl` as it goes. It would be a
   second writer beside the skill's export, and would need rules for a restart,
   a stop and the words after the close.
2. **The run names its session.** `new-run` records `planner_session` in the
   manifest from `GPX_TO_TRIP_PLANNER_SESSION`, as it does the model and
   effort; the page and `plan_trip.sh` both choose the session's id and set it.
   Null where no launcher did, and then the session is found by the first
   message's time, as today.
3. **The turn's end is a field of the dialogue's row**: `ends_turn`, set by the
   export from the transcript's stop reason.
4. **A message is taken only when no turn is running and it answers the newest
   planner message.** The question's id is the number of its ended turn. A
   refused message stays in the box, with the newer planner message shown above
   it. This one rule covers a double click, a second tab, a stale page and a
   turn the planner started meanwhile.
5. **A turn cut short is one state, whatever cut it**: the run is open, its
   last turn has no end, and nobody is working on it. The rider's stop and a
   server restart both give it. A background command that returns after a stop
   ends the state by starting a turn. A stop kills the research workers, so
   while one is out the page says so before stopping.
6. **The session is taken up again by the rider's next message**, not by the
   server starting or the page opening, so nothing is spent unasked. Its own
   transcript and scratch are left out of what it may not read.
7. **The browser is told that something changed, and asks for the state.** One
   stream per run carries *changed*, *text*, *prompt* and *ended*. *Changed*
   comes from the run's files growing, looked at once a second while a page
   listens, so a command, a query and a worker need no rule each. A last line
   with no line end is not read yet.
8. **A permission prompt is allowed once or refused, on the page**, and the
   turn waits for the answer. There is no *always*.
9. **The session is the launcher's**: the tools, sandbox and rules of
   `planner_session.py`, `plan-trip` the one skill, the installed `claude`,
   Sonnet at high. A run started on the page differs from a terminal's in its
   page alone.

**Open question 1, whether plain Python is enough for the chat: yes on paper.**
The page needs four kinds of event and three requests (a message, a stop, a
prompt's answer). AG-UI and Vercel's protocol bring a message and state model
of their own beside `State`, and LangGraph's help is with steps this slice does
not run. The probe bore it out for the session; the page (task 7) is the rest of the
proof.

**Where the code goes.** One app: a closed run plays back, an open one is live,
over the same chat, map, reports and debug view. No separate development
version: the debug view is that part, and a copy would be mended twice. The
folder for finding and reading runs is `library/`, on the server and in the
client, never `runs/`, which git ignores at any depth.

| | Today | After |
|---|---|---|
| Server | `library.py`, `recording.py` beside the folders | `library/`; `api/`, `view/`, `debug/` as they are, `session/` new |
| Client | `runs/`: the address and the run picker | `library/` |
| Client | `playback/` holds the page's layout too | the layout shared; `playback/` its controls, `live/` the start form, message box, stop and prompt |

## Settled by the owner (2026-12-30)

1. **After a stop or a restart the page waits**, with a *Go on* button beside
   the message box. Not going on by itself, which spends with nobody watching.
   Kept small: its value is a trip taken up another day.
2. **The start form takes a track file from the computer** and keeps it in
   `private/tracks/`, which git ignores; it lists the tracks there and in
   `example/`.
3. **A long command shows what is running and for how long**, and discovery each
   kind as it is found. No percentage and no time left: neither is known.

4. **The folders are tidied and a smoke run goes through the backend** (tasks 2
   and 6), each smoke run on the owner's go.

## Tasks

- [x] **1. The live probe.** § *What the probe showed*.
- [x] **2. The folders**, moved with no change in behaviour (*Where the code
  goes*). The client's three files in `web/client/src/runs/` (`address.ts`,
  `RunPicker.tsx`, `useAddress.ts`) were never committed: `.gitignore`'s `runs/`
  covers them, while the tracked `App.tsx` imports them, so a fresh clone and
  CI cannot build the client. *Done when* the web tests pass as before and the
  client builds from a clean checkout.
  *Built 2026-12-30*: `library/` on both sides (`runs.py` and `recording.py` on
  the server), the page's layout in `layout/RunPanes.tsx`, D-111's list of
  folders. `live/` and `session/` come with the tasks that fill them. A clone of
  `b074584` failed to compile on the three files; no version moved.
- [x] **3. The core's part.** `Run.write_json` and `write_text` write a
  temporary file and rename it. `planner_session` in the manifest (model,
  `create_run`, `new-run`, the launcher, `run-layout.md`). `ends_turn` in the
  export, and both of a stop's markers kept out of the rider's words. A patch
  version. *Done when* unit tests show a reader never sees a partial document,
  a launched run names its session, an unlaunched one holds null, and the
  scenarios' replays differ in nothing but the new manifest field.
  *Built 2026-12-30, 1.0.1.* Readers of the dialogue's rows (grep over `src/`,
  `scripts/`, `tests/`, `web/server`): the rider model, the graders and the
  trials take `role` and `text` and ignore the new key; `render.py`,
  `transcript_stats.py` and `turn_labels.py` read the rider's words through the
  export, so a stop's marker leaves their counts too. The export matches a run
  by its own id, no longer by its folder's name, and leaves a line the session
  is still writing.
- [x] **4. An open run in the library.** Runs in progress listed beside the
  closed ones; the session by its name, else by time; the conversation from the
  transcript, else from the dialogue, the debug view then off with its reason;
  rule 5's state. *Done when* server tests cut a replayed run and its written
  transcript at several points, and each cut shows what the closed run shows at
  that moment.
  *Built 2026-12-30.* On the 11 recorded runs with a transcript, nothing of the
  stored dialogue is missing and only the planner's words after the close are
  added. Decided while building: an open run is listed only where it names its
  session, so the old unfinished ones stay out; a closed run's conversation
  goes to the rider's next message, not to the closing turn's end; a run is
  read again when one of its files grows. An open run whose last turn has no
  end says so: whether the planner still works is known only to task 5's
  `session/`, which gives rule 5's state its name.
- [x] **5. `session/`.** One planner per run over the SDK client, in one task of
  its own: start, message, stop, prompt, resume. The SDK is a dependency of
  `web/server` only. Until `new-run` has made the run, the conversation is
  addressed by its session, and a restart in those seconds loses it: the page
  says so and the rider starts again. *Done when* tests against a stand-in
  client cover rule 4's four cases, a turn the planner starts itself, a stop, a
  prompt answered and refused, and a resume whose denied paths leave out its
  own files.
  *Built 2026-12-30.* `launch.py` (the options), `planner.py` (one connection),
  `sessions.py` (the rules), and the routes: start, state, message, stop,
  prompt, events. D-119 and D-120 are new, D-115 also refuses another host's
  page. Tests against a stand-in in the probe's message order; each of 11 rules
  broken by hand failed a test. The real CLI connected with these options, no
  message sent: **no turn has been run live through `session/`**. Decided while
  building: every live address is the session's id, before the run and after, and
  the run's answer names it; a question's number is counted over the whole
  session; the state holds the chat until there is a run; `text` carries the
  message whole, so a page that missed a part lacks nothing; the planner is left
  when its run closes. Readers of `denied` and `launch_settings` (grep over
  `src/`, `scripts/`, `tests/`, `web/`): the launcher and its tests, unchanged
  without a resumed id. The web UI is 0.1.1; the core did not move.
  A run still open in a terminal is not taken up from the page (owner,
  2026-12-30): a message is refused while another process holds the session, by
  the harness's `~/.claude/sessions/<pid>.json`, undocumented (`elsewhere.py`),
  and the state says `elsewhere`, for task 7 to show. Seen on the real CLI: a
  session started through the SDK is listed while it lives and gone after.
- [x] **6. The smoke run through the backend.** `smoke_run.py` gets an option
  that holds the conversation with the server, as the page does (start, stream,
  messages with their question's id), in place of the SDK client. The scenarios,
  the rider model and the grading stay: they read the run's documents. The
  server runs from the run's fresh worktree, given the paths the smoke run
  denies beyond the launcher's, and is restarted once on the way. It checks the
  same properties and labels, never an identical plan: two live runs differ.
  Today's way stays, for the skill in the terminal. It does not test the
  browser. *Done when* the conversation step is tested offline against a
  stand-in server, and one run of `multi-day-short` on recorded discovery closes
  with its properties and labels reported (on the owner's go).
  *Built 2026-12-30.* From a trial worktree,
  `uv run --group trials python scripts/testing/smoke_run.py
  tests/fixtures/smoke/multi-day-short --network recorded --web`. `smoke_web.py`
  is the page's side, `smoke_server.py` starts the rider's app with the smoke
  run's `Setup`, so the rider's command gets no option for a test; `converse`
  keeps one loop over the two ways to talk. Tested against the real app with a
  stand-in planner: a prompt, a restart, a turn the planner starts, and a message
  refused because it wrote meanwhile. Decided while building: the words are read
  from the transcript and the page's newest message is checked against it after
  each turn; a refused message is dropped and the rider model asked again; the
  restart falls between turns, so a turn cut by one is the closing run's to show.
  Readers of `launch_settings` and `converse` (grep over `scripts/`, `tests/`,
  `web/`): the launcher, `session/launch.py`, `run_once`. No version moved: a
  rider's session is as it was.
  *The live run*, `20261230T104914Z-multi-day-short` (2026-12-30): closed in
  636 s on 6 rider messages, about $3.95 (estimated); 12 of 12 labels, 9
  properties passed and the tenth skipped. The server was restarted once and the
  run went on, the planner started 4 turns of its own, 495 text events came, and
  the page's newest message was the transcript's after every turn. Beside the run
  of 2026-12-23 on the same recordings, held by the SDK client: 95 turns against
  98, 72.6k output tokens against 74.0k, 636 s against 649. No permission prompt
  and no refused message came up live: the tests alone show those. It is marked
  `unreliable`: two Wikipedia lookups by position, for places this planner chose
  as day 1's extra sights, had no recorded answer (D-100, a hole in the
  recordings), and it went on with other places.
- [x] **7. The page.** The command starts with no run to show, which `cli.py`
  refuses today. The start form, the message box, text as it is written,
  stop and *Go on*, the prompt, the stream picked up again after a reload. The
  playback controls stay for closed runs. *Done when* client tests show each,
  and a refused message keeps its text.
  *Built 2026-12-30.* `live/` in the client: the start form, `useLive` (the
  stream, and the state asked for when told), the message box, the prompt. On
  the server `library/tracks.py` with its two routes, a run's newest state, and
  `Live.closed`; D-121 is new. The web UI is 0.1.2, the core did not move.
  Driven in Chrome against the real app with the tests' stand-in planner: a
  track added, a trip started, text streamed, a prompt, a stop, a server restart
  with a message half written, a reload, *Go on*, the close, the playback. **No
  live planner has been run through the page.** Decided while building: a live
  trip's address is its session's (`#session/<id>`) or its run's; the page asks
  for the session before the run, so a question not shown is never answered; a
  run just made is asked for once more before a failure is said, since it cannot
  be read until the transcript names it; the chat stays where the reader has
  scrolled until a new message; the background line is the session's, not the
  documents', by which a worker lost at a stop is out for good (task 8 has it to
  refine); the page is told too when a terminal takes or leaves the session; a
  closed trip stays until *Play it back*; the run opened first is the newest at
  each page load, not at the server's start; the streams end when the server is
  stopped, which otherwise printed an error for each page.
  `RunInfo.session` moved to the run list's entries. Readers (grep for
  `create_app`, `RunInfo`, `session`, `opened` over `web/`, `scripts/testing`,
  `tests/`): no reader of `RunInfo.session`; `smoke_server.py` and the tests
  that passed an empty `opened` changed.
  *Seen, not built*: a session cleared in the terminal goes on under another id,
  and the page then follows the one the run names.
  *The first live planner behind the page*, `20261230T112847Z-multi-day-short` (2026-12-30,
  driven by the owner): 2 days, from the request to an accepted plan, `complete`,
  the closing words shown after the close. 9 rider messages, all taken; 5 turns
  the planner started itself. 107 planner turns, 110.1k output tokens, about $4.96
  (estimated), 41 min of which 24 idle, a median of 91 s from a rider message to
  the text that ends the next turn. Not shown by it: a stop, *Go on*, a restart and
  a permission prompt, which task 11's run has still to show. Owner: «overall
  experience is real good», «UI in current form functional to plan a trip».
- [x] **7a. The route in step with the chat** (owner, 2026-12-30, from the run
  above: «in multiple cases map and profile are ahead of planner messages, or
  completely out of sync»). D-117 draws the newest choice as soon as its document
  is written and says nothing of when, and the message presenting it ends the turn.
  - *Ahead of the message*: six times, by 28 to 102 s. Day 2's two stops were drawn
    at 252 s under *Days and nights chosen* and first put to the rider at 1187 s.
    While a turn runs, the route stays as it was at the last message that ended
    one, and moves with the next. A day not yet discussed is called a draft.
  - *Another night than the one recommended*: from 65 to 239 s the map drew
    Żmigródek, the starting split, while the message at 87 s offered three areas
    and recommended Żmigród. Before a choice, every area offered is marked and
    none is drawn as the night.

  *Done when* D-117 is rewritten with both rules, and server tests
  (`test_view.py`) cut a run at every moment between two messages, with a choice
  written before its message, and find the earlier message's route each time; and
  one before the choice finds every offered area and no night. A script that lists
  when each route was drawn against the message presenting it, done by hand for
  this run, is built only if the tests do not replace it.
  *Built 2026-12-30.* `view/route.py` reads what the run held at the planner's
  last ended turn; `MapView` gains `offered` and `drafts`, its stage `proposed`
  becomes `offered`, and the starting split's dashed days are gone with it. The web
  UI is 0.1.3, the core did not move. Decided while building:
  - *A day has been discussed* once a message holds the day's own line (`Day N` and
    its km), which `day_view` writes. On the five runs from 0.78.0 on
    it finds the same first message for each day as the table under it does, and a day with no stops has no table. The research plan was 5 min later.
  - *After a stop* and *in playback* the rule is the same one, with no case added.
  - *Offered* is the outline's nights with the area before and after each, and the
    splits asked for, not `areas`, which holds all 21 of the route. On the three
    runs from 0.78.0 on that had a night to choose it is what the messages offered. With no day
    count stated it is every count's: 8 and 16 areas on the two runs before.
  - Neighbouring areas' names go to either side of the route: one hid another.

  Replayed over the 12 recorded runs that open, the owner's run gives: three areas
  and no night at 86 s, day 1 discussed at 353 s, day 2 a draft until 1186 s. Looked
  at in Chrome at the first two, without tiles. *Left as the rule gives it*: a message
  that ends a turn without presenting the choice still moves the route (290 s, «The
  background fetch is still running», 64 s before day 1's stops are told), its days
  drawn as drafts. Tests: a choice cut at every point before its message, an outline
  with no pin (no scenario holds one, so it is made and checked against
  `StageProposal`), and drafts from the core's own `day_view`. The script is not
  built: the tests replace it. Readers (grep for `map_view`, `MapView`,
  `proposed`, `stage` over `web/`, `scripts/`, `tests/`): `state.py`,
  `RoutePane.tsx`, `TripMap.tsx`, and their tests. **Not seen live.**
  *Seen, not built*: `Live.test.tsx`, «a trip that closes keeps its last words»,
  fails now and then on a loaded machine, on the commit before this task too (1 run
  in 15; none of 5 idle).
- [x] **8. Progress.** The running command from the planner's call; discovery's
  kinds from its events, in `view/`, so playback shows them as well; background
  work on its own line while it is the rider's turn, saying that the planner goes on
  by itself when that returns: in task 7's live run a turn ended on «The background
  fetch is still running», and the page said *Your turn* for 64 s with nothing to
  answer. *Done when* a server test on a run cut between two queries names the
  kinds found and no other, and a client test shows the line at the rider's turn
  with background work out, and not without.
  *Built 2026-12-30.* The background line names the command, searching or reading
  about the places, in the rider's words, and the search the kinds found so far
  (`view/search.py`, `State.search`); at the rider's turn with work out the turn line
  says that the planner also goes on by itself. The web UI is 0.1.4, the core did not
  move. Scope agreed with the owner (2026-12-30):
  - *Background work only*, no timer on a foreground command: over all recorded runs
    only `find-places-along-route` (to 336 s), `prefetch-references` (92 s) and
    `save-research-plan` (15 s) took over 3 s, and task 7's live run sent the first
    two to the background.
  - *Playback shows the search and the workers*, not `prefetch-references`, whose one
    event comes at its end. No playback step is added for a kind, so a step's address
    stays: a search is seen at the steps that fall inside it, and in the run of
    2026-12-26 the one step that does comes before its first find.
  - *A task lost is out no longer*: the harness queues a notification with its status
    (`killed`, `stopped`, `failed`) and its call's id, seen in the probe's transcript
    for a stop's worker and a restart's command. A worker's call names its brief.

  Decided while building: a kind counts once the route's last part is answered, with
  something found and that part not failed; the search
  runs from its first query's document, written before the query is sent. Tried on the 12 recorded runs that open,
  one with failed queries: none shows a search after its end. *Left*: in the run of
  2026-12-12 a day 2 worker stays out to the end, as before this task, its result
  having been filed under another research plan. Readers (grep for `Background`,
  `background`, `researching`, `commands`, `State(` over `web/`, `scripts/`,
  `tests/`): `smoke_web.py` reads whether any work is out and its descriptions, as a
  set, and is unchanged. **Not seen live.**
- [x] **9. The measures.** `transcript_stats.py`, `turn_labels.py` and
  `session_cost.py` move into `debug/`, the scripts calling them there; the
  debug view shows a message's cost, as an estimate. `transcript_stats.py`
  already times each reply: it gains the median and the count over a minute,
  the first proposal apart. *Done when* the scripts print what they printed
  before on a written transcript, and the median is tested.
  *Built 2026-12-30.* The three modules are in `debug/`, on the standard library
  alone; the scripts of the same names stay in `scripts/measure/` as their commands,
  found by path, so the core's checks run them with no web UI installed, and a script
  that loads one by path gets the module. Over three recorded runs every mode of the
  three prints what it printed, but for the added line and JSON key of the waits. The
  web UI is 0.1.5, the core did not move. Decided while building:
  - *A wait* is from the rider's message to the end of the next turn that ends, as the
    replies table has it. The median and the count over a minute take the messages sent
    after the first proposal was put; a message with no answer is not counted.
  - *The first proposal* is the time from the request to the end of the turn that put
    it, with the rider's own part in it stated. The runs of 2026-12-30, 12-26 and 12-21:
    median 96, 69 and 64 s, 5 of 7, 3 of 6 and 12 of 20 over a minute, the first
    proposal after 87, 220 and 82 s.
  - *A message's cost* is its planner turns' alone, and the line says so: research
    workers are not in it (on the run of 2026-12-30, $0.06 beside $4.90). A turn whose
    model has no price makes it unknown.

  Readers (grep for `measure/`, `transcript_stats`, `turn_labels`, `session_cost`, `_script(`
  over `web/`, `scripts/`, `tests/`, `docs/`, `.claude/`): the benchmark, the two trials and
  the smoke run load the scripts by path; only `smoke_run.py`'s loader changed, to take the
  module as the others do. Every command in the documents keeps its path. **Not seen live.**
- [x] **9a. The shared scripts as a package** (owner, 2026-12-30, from task 9).
  45 files load a script by its path, 10 scripts and 35 test files, the scripts
  through copies of one loader that had come to differ. After task 9 the paths also
  run in a ring: `scripts/measure/` finds the web UI's `debug/`, whose
  `library/conversation.py` finds `scripts/runtime/`.
  - *The package*: a third member of the uv workspace, `tools/`, imported as
    `gpx_to_trip_tools`, on the core and the standard library alone. The root project
    has it in its `dev` group, the web UI among its dependencies; the core never
    imports it.
  - *First what the web UI shares*: `export_dialogue`, `planner_session` and the three
    measures, which leave `debug/`. No `sys.path` line is left in `web/server/src`, and
    the debug view only arranges what the measures return.
  - *Then what the scripts share*: `run_stats`, `run_benchmark`, `grade_run`,
    `replay_scenario`, `probes`, and what `smoke_run.py` and `planner_trial.py` take
    from the trials. What needs a package the core lacks (`time-machine`, the trials'
    agent framework) is imported where it is used, or stays a script.
  - *The commands stay*: each file in `scripts/` that a document, the launcher or the
    skill names keeps its path, as a few lines that call the package. A script nothing
    imports is not moved.
  - *Loading by path stays* where another version's code is meant:
    `replay_versions.py` and `sweep.py`.

  To check first: `scripts/runtime/` is started by `uv run python` in
  `plan_trip.sh` and the skill, so an installed package is found, but an install
  with `--no-dev` would lack it; that the planner's sandbox and read rules
  (`planner_session.py`) let `export_dialogue` import it; that a trial worktree
  imports its own copy, not the main checkout's; and every constant that counts
  parent folders to the repository's root. D-111 is rewritten with it. The web UI
  takes a patch, the core none.

  *Done when* no script or test loads a shared module by path but the two above; every
  command in the documents runs from its old path; the three measures print what they
  printed before on a recorded run; and both CI jobs pass from a fresh `uv sync`.
  *Built 2026-12-30.* `tools/` holds 19 modules, 18 of them with their command left in
  `scripts/` (`smoke_web` never had one). D-111 is rewritten; the web UI is 0.1.6, the
  core did not move, and the package's own version never does. Decided while building:
  - *Whole modules moved*, not the parts others take: `planner_trial` and `worker_trial`
    for `smoke_run.py`, `pages` and `dev_page` for `render.py`, `record_responses` for
    `dry_run.py`, `extract_scenario` for two tests of something else. A script that only
    its own test loads stays a script, loaded by path there.
  - *Only the path is still set by hand*: `replay_versions.py` and `sweep.py` put another
    version's core first, in a process of its own, and import the harness after it (seen:
    an older core with today's `replay_scenario`). `state_summary.py` reads the core of
    its own checkout, as before. `tests/repo/test_architecture.py` allows these three.
  - *`time-machine`* is imported where the replay sets the clock.

  Checked: an install with `--no-dev` lacks the package, as the task said, and
  `docs/development/index.md` says that a planning session needs the development
  dependencies; neither the sandbox nor a trial hides `tools/`, and `export_dialogue.py`
  starts with no network in a read-only system; a clone imports its own copy. The restart
  summary's digest is new, but the recorded trials were already on an older one. Every
  mode of the three measures and 57 calls of the commands print what they printed,
  but for temporary paths and a byte count that differs between any two runs.

  *Found*: CI's core job failed before this task from a fresh sync: a test in
  `test_smoke_run.py` needed `anyio`, which only the web UI or the trials' group
  installs. It has a stand-in now. Readers (grep for `_script(`, `spec_from_file_location`,
  `sys.path`, `sys.modules[`, `scripts/<folder>/<name>` over `scripts/`, `tests/`, `web/`,
  `docs/`, `.claude/`): the documents that name a command keep it, those that name a
  module's code name the package. **Not seen live**, neither a planner nor a trial.
- [x] **10. The documents.** New `D-` entries for rules 1, 4, 5 and 6; D-97 and
  D-113 rewritten; `ui.md`, README.md and QuickStart.md; testing § 11's
  versions. *Done when* the repository's checks pass.
  *Built 2026-12-30.* The new entries came with their tasks: rule 1 is D-113, rule 4
  D-119, rules 5 and 6 D-120 (D-121, the start form, besides); each was read again
  against the code, and none was missing. Rewritten: D-97, with the reading of a
  transcript as the one every reader takes, and what of a session it lacks; D-113, its
  rule back to 12 lines or fewer, the live additions in its *Detail*. README.md and
  QuickStart.md say how to plan on the page, `ui.md` names the message's cost. Decided
  while building: the probe's findings go into testing § 11, since this file leaves with
  the slice and D-120 rests on them; its older figures keep their versions, and only the
  rider's messages in the transcript were looked at again on the newer CLI, on the run
  of 2026-12-30. No version moved.
- [x] **11. The closing run**, driven by the owner: § *Done when*, line by line.
  *Made 2026-12-30*, `20261230T144124Z-multi-day`: three days on `example/multi-day.gpx`,
  `complete`, validation 23 of 23, «ok, good enough approved». Line by line:
  - *Planned on the page, every wish in it or named*: planned and accepted; the two
    sights the rider accepted for the Szczawnica walk are in the request and not in the
    report (slice 17).
  - *Restarted once*: cut at 14:44:35, taken up by *Go on* 14 s later in the same
    session, the cut answer given.
  - *Plays back the same*: all 98 steps load on the server, with the 13 rider messages,
    the closing words and the report; not looked at in a browser.
  - *The terminal's `/plan-trip`*: works. `20261230T154923Z-single-day`, driven by the owner
    through `plan_trip.sh`, went from the request to a closed run, «lgtm, approved»; the
    manifest names its session, and the page's server plays it back.

  13 rider messages, 165 planner turns, 143.4k output tokens, about $6.67 (estimated),
  47 min of which 23 idle, a median wait of 82 s, 7 of 9 over a minute. A message:
  12.7 turns and $0.51, against 11.6 and $0.39 in v2.md's *Today*. No permission prompt
  was seen, and discovery came from the cache, so its kinds were not shown live. Owner:
  «restart worked», «improvement in UI comparing to previous run are making noticable
  difference». Its findings are in v2.md, slices 16, 17 and 22.

  From the two runs' reviews, deleted once triaged:

  | | On the page, three days | In the terminal, one day |
  |---|---:|---:|
  | Rider messages, planner turns | 13, 165 | 6, 62 |
  | Output tokens | 143.4k | 52.8k |
  | Cost: planner, workers (estimated) | $6.55, $0.12 | $2.28, $0.08 |
  | Wall time, of it idle | 47 min, 23 | 24 min, 15 |
  | Median wait | 82 s | 53 s |
  | Context, first call and largest | 44.9k, 362.9k | 52.6k, 213.3k |
  | Failed calls: planner, workers | 12, 1 | 2, 0 |
  | Workers | 6 | 2 |

  - *On the page* the context was summarised once, at 33 min (v3.md § *What can leave the
    planner's context mid-run*), and 9 of the 12 failed calls came after it. The 12: seven
    `--field` paths that do not exist, three arguments the command lacks (`query-places
    --limit`, `schema --run` twice), two documents of the wrong shape (`save-request`,
    `save-research-plan`). Each was tried again; none reached the rider.
  - *In the terminal* the first call is 7.6k larger; part of it is the list of skills,
    12.7 KB against 0.4 KB, since the page offers `plan-trip` alone. Validation 22 of
    23, one warning: seven stops rest on leads. The food worker settled no shop's hours.
  - *Tasks a run read*: 3 to 5, 7a, 9 and 9a met; 7 met but for the drawings (11a); 8 met
    but for discovery's kinds, the search coming from the cache.
- [x] **11a. The report's drawings on the page** (owner, from the run above: «report in
  UI didn't show maps and profiles»). Firefox sends `Origin: null` for an image in a
  sandboxed frame, and the check of a request's page answered 403; Chrome sends none,
  and the page had been driven in Chrome alone.
  *Built 2026-12-30.* The check is asked only of a request that changes something;
  D-115 is reworded. The web UI is 0.1.7, the core did not move. Readers (grep for
  `Origin`, `D-115` over `web/`, `docs/`, `tests/`): the two server test files. Tests:
  a drawing asked for with `Origin: null` is given, a stop with it is refused.

**Versions**: patch by default (owner, 2026-12-30), for each package a task
changes: the web UI has its own version, raised by tasks 5, 7, 7a, 8, 9, 9a and 11a (owner,
2026-12-30). Only task 3 changes the core, so it alone moves that one, to
1.0.1, though a new manifest field is a minor by self-review.md's rule: it is
optional and refuses nothing. Scripts and documents move none. A later task that
finds it must change the core bumps a patch of its own.

Order: 2, 3, 4, 5, 6, then 7, 7a and 8. 9 can go anywhere, 9a after it and before
11, so the closing run is made on the moved code. 10 goes with each.

## What it deliberately leaves out

- Any change to what the planner does: slice 16.
- Clicks that answer a question: V3.
- Hosting, accounts, an API key.

## Beside the slice

Poland's 2027 holidays and trading days in the shipped local facts, which hold
2026 only, come in a few days and hold nothing up (owner, 2026-12-30). Until
then a ride date in 2027 has unknown shop days.
