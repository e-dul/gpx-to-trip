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
| The web UI | a run, closed or in progress, stepped through: chat, route, reports, the planner's turns | below |

Only the first calls a model. The rider page and the dev page are files with
no server.

## The web UI

It is in `web/`: a Python server and a React client. It needs Node 18.19 or
newer beside uv, and a run started by `plan_trip.sh`, in progress or closed, or
an earlier one closed with its dialogue (`dialogue.jsonl`).

**Build the client**, once and after each change to it:

```bash
npm --prefix web/client ci
npm --prefix web/client run build
```

**Start it**, then open <http://127.0.0.1:8710>; Ctrl+C stops it:

```bash
uv run --package gpx-to-trip-web gpx-to-trip-web                 # the newest run
uv run --package gpx-to-trip-web gpx-to-trip-web <run-id>        # that run first
```

The list in the header switches to another run in `runs/`, newest first. The
session that planned a run is found by itself, among the Claude Code
transcripts on this machine. Where it is gone, the run is shown from its
dialogue, without the planner's turns; a run closed before 1.0.1 is then greyed
out, with the reason. A run in progress is shown up to now: reload the page for
what came since.

| Option | For |
|---|---|
| a folder in place of the run's id | a run kept outside `runs/`, listed with the others |
| `--transcript <session>.jsonl` | the transcript is not found, or is kept elsewhere |
| `--port 8711` | the port is taken |
| `--no-tiles` | the map without OpenStreetMap's background: nothing leaves the machine |

| In the web UI | Does |
|---|---|
| Left, Right | one step back or forward |
| Shift+Left, Shift+Right | the message before or after |
| Space | play or pause |
| *What the planner did*, under a rider message | its turns, calls, tokens and time; a turn's number opens it whole |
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
- *A change does not show*: build the client again and reload; a change to a
  Python file needs the server started again.
- *The map has no background*: the *Map background* box is remembered per
  browser; tiles also need a connection.
