# Slice 13 — the recording, and the publication check

**Status: not started, and not designed yet; scope agreed in outline (owner,
2026-11-22).** Split from slice 12 the same day. PLAN.md § V1 scope is the
scope and § Slice order its place.

## Why it is a slice

PLAN.md § 6.2 is untouched: no recording shows the workflow running. It needs
what the slices before it build, a multi-day run with a correction (slice 10),
the report (slice 11) and the rider page (slice 12, closed 2026-12-24:
docs/plan/history.md; D-16).

## What it would hold

- **The recording** (PLAN.md § 6.2): a public-safe scenario from request to
  report, with delegation and validation visible, the rider page beside the
  terminal and a brief correction, edited playback labelled.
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

## What it deliberately leaves out

- A failed call and a partial result in the recording (owner, 2026-11-22).
  Exercising them is slice 9 task 3a.

## Not decided

Saved from the scope discussion (owner, 2026-11-22), each with its starting
point.

| Id | Question | Starting point |
|---|---|---|
| RC-1 | Is the recording live or replayed? | A live run, with edited playback labelled. |
| RC-2 | Where is the example report, and may it quote the rider? | Under `example/`, since `runs/` is untracked; any of the owner's words approved by them before the commit, as slice 9's Q-5 proposes for fixtures. |
| RC-3 | Does "keep the overnight area" hold (MD-6)? | Decided in slice 10 (D-103): the night the rider pins is the day's boundary, or the conflict is put to the rider. |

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

Its *Done when*, to be refined: the recorded run's report shows what the rider
asked for or names it as not served, the correction is a new version with the
lock kept or the conflict shown, a visitor finds the GIF and the example
report from the README, and milestone 7's check is done.
