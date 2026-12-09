# Slice 11a — stabilization and improvements

**Status: not started, and not designed yet.** A placeholder (owner,
2026-12-09) for the fixes and small improvements that earlier slices find
and do not take. Its place in the sequence is PLAN.md § Slice order's: after
slice 11, before slice 12.

## Why it is a slice

Each slice turns up fixes that are not its own: a check left to the planner
that code could make, a rough edge in a command. Fixing each inside whichever
slice meets it widens that slice. Collected here, they are triaged together
and built under one replay.

## What it would hold

- **An empty discovery category checked against the server by the tool**
  (slice 9c, task 6's tool candidate, 2026-12-09).
  - **The problem.** A public Overpass server at capacity answers HTTP 200
    with no elements and no remark. `find-places-along-route` asks an empty
    category a second time (D-20, `overpass.py`'s `_confirm_empty`), but two
    empty answers can still be a busy server. So SKILL.md § 3 tells the
    planner to open `data.endpoint` with `/interpreter` replaced by
    `/status` and read it: busy, a timeout or a 502 makes the count unknown.
    The owner's note on that bullet (2026-12-03): «are technical details
    relevant here? is service message not clear enough?»
  - **Options.**
    - (a) Leave it to the planner, as now. No new case in code; the skill
      keeps a URL rewrite and a reading of a status page, which no test
      checks and a planner may skip.
    - (b) The tool asks `/status` after a second empty answer, and reports
      the category as unknown (`found: null`, with the status line as the
      reason) where the server says it is busy. Adds one request on the
      empty path only, and a case: a status page that cannot be read leaves
      `found: 0` with a warning naming it. Removes the skill's bullet.
  - **Recommendation: (b).** An unknown read as zero is the one direction
    this project must not be wrong in (R-05), and the check is mechanical.
    It changes what a run records (a category once `found: 0` can come back
    `found: null`), so a minor version, and D-20 amended. To decide at
    design: what `/status` says when busy, read from a real response, and
    whether a cached empty answer is ever written while the server is busy.

- **One turn of a transcript, by number** (run review of
  `20261207T162340Z-single-day`, § 7; moved here by the owner, 2026-12-09).
  - **The problem.** `transcript_stats.py` names a failed call's turn (*Failed
    calls*), but not what the planner said or did
    around it. Finding why the planner searched docs/specification/ for D-14
    at turn 31 took a scratch script over the transcript, printing the text
    and calls before it.
  - **Proposal.** `transcript_stats.py --turn <n>`: that turn's text, its
    calls and their results' first lines, and the turn before. Needed once so
    far; build it when a second review needs it.

## What it deliberately leaves out

- Any change to what a rider is asked or told: those go to the slice that
  owns the topic.

## Done when

To be written when the slice is designed.
