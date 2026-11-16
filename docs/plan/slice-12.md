# Slice 12 — the demo: a run viewer and the recording

**Status: not started, and not designed yet.** A placeholder (owner,
2026-11-16) so the commitment survives the session that made it. Its place in
the sequence is PLAN.md § Slice order's; PLAN.md § Planning the next slice
names the registers to read and the shape this file takes once it is designed.

## Why it is a slice

PLAN.md milestone 6 is untouched: nothing renders a run on a map, and no
recording shows the workflow running. A plan is a route, places along it and
the gaps between them, which read off a map in a second and off JSON slowly —
so the viewer serves development as much as the demo.

## What it would hold

- **The static run viewer** (PLAN.md § 6.1): one page reading a run's saved
  artifacts and manifest, importing nothing from `src/`, writing nothing; the
  searched corridor and the service gaps drawn explicitly, unmeasured
  elevation shown as unknown; OpenStreetMap attribution and the tile
  provider's policy respected; a check that a closed run holds what the
  viewer expects.
- **The recording** (PLAN.md § 6.2): a public-safe scenario from request to
  report, the viewer beside the terminal, a correction if it stays readable,
  edited playback labelled, the GIF and a static example report in the README.
- **Its input is milestone 5's scenario**: the V1 run with a correction and an
  honest partial result. A demo of a single-day run would show less than the
  project does once slices 10 and 11 are built.

## Not decided

Whether the viewer is built earlier, as a development aid, and only the
recording waits for 10 and 11. What tile provider, given that tile requests
disclose roughly where the route is (§ 6.1). Its *Done when*, which needs a
request-level outcome: at least, the recorded run's report shows what the
rider asked for, or names it as not served.
