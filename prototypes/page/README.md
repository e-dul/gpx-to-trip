# Prototype: the planner's web UI, played back from a recorded run

An exploration, kept on the branch `prototypes_v2` and never merged. It opens
a closed run and steps through it: the conversation on the left; the route,
the report's versions and a debug view on the right. No planner, no model,
nothing written into the run.

How to start it, find a run's transcript and test it:
docs/development/ui.md § The web UI, played back from a closed run. Why it is built as it is:
docs/specification/web-ui.md.

| File | What it is |
|---|---|
| `recording.py` | a run read once: messages, commands, documents, each with its time |
| `state.py` | what the page shows at a moment, with no server or browser in it |
| `debug.py` | the planner's turns after a rider message, from `scripts/measure/` |
| `app.py` | the FastAPI layer over them |
| `static/` | the page, plain HTML and JavaScript; `vendor/leaflet` is Leaflet 1.9.4 (BSD-2-Clause) |

Automated checks run with `--no-tiles`: the tile policy forbids headless map
viewing in bulk.
