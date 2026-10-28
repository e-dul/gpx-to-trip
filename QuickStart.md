# Quick start

Setup and the deterministic tools available today.

Status: these are the route, schedule, validation, and export tools. The
multi-agent planning workflow described in [README.md](README.md) is not
implemented yet, so there is no single command that produces a trip plan.

## Requirements

- Python 3.11 or newer.
- [uv](https://docs.astral.sh/uv/) for dependency management.

Install uv if you do not have it:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

uv installs to `~/.local/bin`. If `uv` is not found afterwards, add it to your
path for the session:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Other installation methods, including Homebrew and pipx, are listed in the
[uv installation guide](https://docs.astral.sh/uv/getting-started/installation/).

## Install

```bash
git clone https://github.com/your-account/gpx-to-trip.git
cd gpx-to-trip
uv sync
```

`uv sync` creates `.venv/` and installs the project with its development
dependencies. It resolves from the committed `uv.lock`, so you get the same
versions these tests were run against. To pick up newer dependencies, run
`uv lock --upgrade`.

## Verify

```bash
uv run pytest
```

All tests run offline against the public-safe tracks in `example/`.

Linting and formatting:

```bash
uv run ruff check .
uv run ruff format .
```

## Commands

Run them through `uv run`, which uses the project environment without you
activating it.

### The response

Every command prints one JSON object to stdout, in the same shape whatever you
called and whether or not it succeeded:

```json
{
  "status": "ok | warning | error",
  "command": "inspect-route",
  "message": "Velo Dunajec: 180.9 km, 874 m ascent, 4400 points. (1 warning)",
  "data": { "...": "the command's own result" },
  "issues": [
    { "code": "large_point_gaps", "severity": "warning", "message": "...", "detail": {} }
  ]
}
```

- `status` is derived from the gravest issue: `error` beats `warning` beats
  `ok`. It is never set by hand, so it cannot disagree with `issues`.
- `issues` holds anything needing attention, with a severity of `info`,
  `warning`, or `error`. An `info` issue leaves the status `ok`.
- `message` is a one-line human summary, with a count appended when something
  needs attention.
- `data` is `null` when the call could not be carried out.

Exit codes:

| Code | Meaning |
|---|---|
| `0` | status `ok` or `warning` |
| `1` | the call could not be carried out: bad arguments, input, or I/O |
| `3` | the checks ran and did not pass |

Both failures report `status: "error"`; the exit code and the issue's `code`
say which kind. Codes are stable identifiers — `invalid_gpx`, `invalid_plan`,
`not_found`, `target_exists`, `io_error`, `invalid_input`,
`invalid_arguments` — so you never branch on an exception name.

Bad arguments come back in this same envelope, not as argparse's usual plain
text. The exceptions are `--help` and `--version`, which are argparse's own
output.

### inspect-route

Summarise a GPX track and report problems with the input data.

```bash
uv run gpx-to-trip inspect-route example/multi-day.gpx
```

Reports distance, ascent and descent, elevation coverage, the bounding box, and
findings such as missing elevation, recording gaps, and absent timestamps.

Total ascent depends on how much elevation noise is filtered out, so the
threshold is a flag and the value used is always reported back:

```bash
uv run gpx-to-trip inspect-route example/multi-day.gpx --ascent-threshold-m 10
```

### evaluate-day

Build the time budget for one riding day and check it against limits.

```bash
uv run gpx-to-trip evaluate-day \
  --day 1 --start-time 11:00 \
  --distance-km 60 --ascent-m 300 \
  --stop-minutes 90 \
  --preferred-distance-km 70 --max-distance-km 90 --max-duration-h 8
```

The day budget is riding time plus stops plus buffer. Riding time is estimated,
never measured: the example tracks carry no point timestamps, so every result
includes the speed model's parameters.

Preferences and hard limits are reported differently. Exceeding
`--preferred-distance-km` gives `status: "warning"` and exits `0`; exceeding
`--max-distance-km` gives `status: "error"` and exits `3`.

Omitting `--ascent-m` means the ascent is unknown. It is not treated as zero,
and the output says the estimate is optimistic as a result.

### export-days

Split a track into one GPX file per riding day.

```bash
uv run gpx-to-trip export-days example/multi-day.gpx \
  --boundaries-km 60,120 --out-dir ./exports
```

Boundaries are cumulative distances where days end, excluding the start and the
end of the track. They snap to the nearest recorded track point, so exported
distances differ slightly from the requested figures; the output reports both.

### validate-plan

Check a saved plan against its own recorded data and constraints.

```bash
uv run gpx-to-trip validate-plan path/to/plan.json
```

Checks that every riding day has an explicit start time, that hard limits are
respected, that distances match their day boundaries, that overnight entries
stay area-based, and that source references resolve.

These checks confirm a plan is consistent with what it records. They do not
confirm that it agrees with reality: nothing here establishes that a route is
rideable or that accommodation exists.

### new-run

Create a timestamped run directory and copy the inputs into it.

```bash
uv run gpx-to-trip new-run --slug velo-dunajec \
  --request example/request.json --track example/multi-day.gpx
```

Produces `runs/<timestamp>-<slug>/` containing `input/`, `exports/`,
`workers/`, and a `manifest.json`. Inputs are copied rather than referenced so
a run stays reproducible after the originals change. `runs/` is git-ignored.

## Example input

`example/request.json` holds the request from the README: the Velo Dunajec
track over three days, 09:00 starts with an 11:00 start on day one, a preferred
70 km per day, and a hard 90 km limit.

The tracks in `example/` are public-safe. Keep personal tracks and requests out
of the repository; `private/` and `*.private.*` are git-ignored for that.

## Using the tools from Python

The package has no dependency on an LLM or an agent harness:

```python
from gpx_to_trip.gpx_io import load_track
from gpx_to_trip.route import inspect_route

summary = inspect_route(load_track("example/multi-day.gpx"))
print(summary.distance_km, summary.ascent_m)
```

## What is not here yet

- Stage boundary proposals. `evaluate-day` scores boundaries you supply; it
  does not choose them. How candidate overnight areas and detour costs are
  generated is still an open question in
  [docs/specification.md](docs/specification.md).
- Attraction, overnight-area, and resupply research.
- Request loading, placing a researched point on the route, saving worker
  results and plan versions, and report rendering. The `TripRequest` and
  `WorkerResult` models exist, but no subcommand exposes them yet.
- The coordinator, research workers, and generated trip reports.

See [PLAN.md](PLAN.md) for the active milestone.
