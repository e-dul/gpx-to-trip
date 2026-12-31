# Running the front ends

How to start each thing a person looks at, and what it needs. Why the web UI is
built as it is: [specification/web-ui.md](../specification/web-ui.md). Installing
uv and the package: [QuickStart.md](../../QuickStart.md). Commands are run
from the repository root.

| Front end | Shows | Start |
|---|---|---|
| The planner in the terminal | a live planning session | `scripts/runtime/plan_trip.sh`, then `/plan-trip` and the trip |
| The rider page | a report version, in the browser | open `runs/<run-id>/report/report-v<N>.html` |
| The dev page | a run's intermediate data, step by step | `uv run python scripts/inspect/dev_page.py runs/<run-id>`, then open `runs/<run-id>-dev.html` |
| The web UI | a trip planned live, and closed runs played back: chat, route, reports, the planner's turns | below |

The first calls a model, and so does the web UI once a trip is started or
answered in it. The rider page and the dev page are files with
no server.

## The web UI

It is in `web/`: a Python server and a React client. It needs Node 18.19 or
newer beside uv. Planning a trip in it needs what the terminal's launcher does:
Claude Code logged in, and its sandbox (README.md § Quick start).

**Build the client**, once and after each change to it:

```bash
npm --prefix web/client ci
npm --prefix web/client run build
```

**Start it**, then open <http://127.0.0.1:8710>; Ctrl+C stops it:

```bash
uv run --package gpx-to-trip-web gpx-to-trip-web                 # the newest run, or the start form
uv run --package gpx-to-trip-web gpx-to-trip-web <run-id>        # that run first
```

**Plan a trip**: *Plan a new trip* in the header, or the page itself where there
is no run yet. Choose a track or add a GPX file, which is kept in
`private/tracks/`, write what you want, and start. Then:

| In a live trip | Does |
|---|---|
| Enter, or *Send* | sends the message; Shift+Enter starts a new line |
| *Stop* | cuts the planner's turn; research workers out are lost, a background command goes on |
| *Go on* | takes up a turn cut by a stop, a failure or a server restart |
| *Allow once*, *Refuse* | answers a permission prompt; the planner waits for it |

The route moves with the planner's messages, never ahead of them. Before a
choice it marks the areas offered for the night; a day drawn dashed, *(draft)*
on its button, is one the planner has not discussed with you yet.

The day the conversation is about opens by itself, with its stops as a table
under the height profile. Another day you pick stays open until the conversation
moves to another day, or to the whole trip.

Work the planner has sent to the background is listed above the turn line, the
search for places with the kinds found so far. You can answer meanwhile; the
planner also goes on by itself when the work is done.

A message the planner has overtaken is refused and stays in the box, under the
newer question. The page can be closed or reloaded and the server restarted: the
trip goes on at your next message, and nothing runs before it. Only a trip whose
planner has not opened its run yet, in the first seconds, is lost by a restart.
A trip open in a terminal is followed here and answered there.

The list in the header switches to another run in `runs/`, newest first: one in
progress is followed live, a closed one played back. Listed are the runs that
name their session, and older ones with a dialogue (`dialogue.jsonl`). The
session that planned a run is found by itself, among the Claude Code
transcripts on this machine. Where it is gone, the run is shown from its
dialogue, without the planner's turns; a run closed before 1.0.1 is then greyed
out, with the reason.

| Option | For |
|---|---|
| a folder in place of the run's id | a run kept outside `runs/`, listed with the others |
| `--transcript <session>.jsonl` | the transcript is not found, or is kept elsewhere |
| `--port 8711` | the port is taken |
| `--no-tiles` | the map without OpenStreetMap's background, so looking at a run sends nothing; planning still does (README.md § What is shared with external services) |

| In a closed run | Does |
|---|---|
| Left, Right | one step back or forward |
| Shift+Left, Shift+Right | the message before or after |
| Space | play or pause |
| *What the planner did*, under a rider message | its turns, calls, tokens and time, and the planner's cost, an estimate; a turn's number opens it whole. In a live trip too |
| the browser's Back | the run shown before |
| `#<run-id>/62` at the end of the address | that run at that step, to come back to or keep in a note; for two runs side by side, two tabs |

**Work on the client** with reloading: start the server as above, then
`npm --prefix web/client run dev` and open the address it prints. After a
change to what the server returns, `npm --prefix web/client run types` writes
the client's types again.

**Test it.** The tests replay a tracked scenario, so they need no run of
yours. With the client built, one starts the command itself.

```bash
npm --prefix web/client test
uv run --package gpx-to-trip-web pytest web/server
WEB_RUN=<absolute run folder> WEB_TRANSCRIPT=<session>.jsonl uv run --package gpx-to-trip-web pytest web/server   # against a recorded run as well
```

**When it does not start or show:**

- *The run is not listed*: it names no session and has no `dialogue.jsonl`.
  Another run has to be used.
- *`The track only: another version wrote this run's days`*: the run is older
  than the shape its days are stored in now (the runs before 0.78.0 tried so
  far). The chat, the reports and the debug view still show.
- *The planner did not start*: the reason follows it, the sandbox missing or
  Claude Code not logged in among them.
- *A change does not show*: build the client again and reload; a change to a
  Python file needs the server started again.
- *The map has no background*: the *Map background* box is remembered per
  browser; tiles also need a connection.
