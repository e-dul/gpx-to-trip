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
| The web UI (prototype) | a closed run stepped through: chat, route, reports, the planner's turns | below |

Only the first calls a model. The rider page and the dev page are files with
no server.

## The web UI, played back from a closed run

It is in `prototypes/page/`, with an environment of its own; prototypes are
kept on the branch `prototypes_v2`, so check that the folder is there. It
needs a run closed with its dialogue (`dialogue.jsonl`) and the transcript of
the session that planned it.

**Find the transcript.** The run's first message has the same time in both:

```bash
RUN=runs/<run-id>
AT=$(head -1 $RUN/dialogue.jsonl | grep -o '"ts": *"[^"]*"' | cut -d'"' -f4)
grep -lF "\"timestamp\":\"$AT\"" ~/.claude/projects/<project>/*.jsonl
```

`<project>` is the repository's absolute path with every `/` replaced by `-`.

**Start it**, with the path found:

```bash
uv run --project prototypes/page python prototypes/page/app.py $RUN --transcript <session>.jsonl
```

Then open <http://127.0.0.1:8710>, and stop it with Ctrl+C.

| Option | For |
|---|---|
| `--port 8711` | the port is taken, or a second run beside the first |
| `--no-tiles` | the map without OpenStreetMap's background: nothing leaves the machine |

| In the web UI | Does |
|---|---|
| Left, Right | one step back or forward |
| Shift+Left, Shift+Right | the message before or after |
| Space | play or pause |
| *What the planner did*, under a rider message | its turns, calls, tokens and time; a turn's number opens it whole |
| `#62` at the end of the address | that step, to come back to or share in a note |

**Test it:** the first line needs no run; the second also checks it
against a recorded one.

```bash
cd prototypes/page
uv run pytest
PAGE_RUN=<absolute run folder> PAGE_TRANSCRIPT=<session>.jsonl uv run pytest
```

**When it does not start or show:**

- *No `dialogue.jsonl`*: the run was closed without its dialogue. Another run
  has to be used.
- *The page is empty or old after a change to its files*: reload it; a change
  to a Python file needs the server started again.
- *The map has no background*: the *Map background* box is remembered per
  browser; tiles also need a connection.
