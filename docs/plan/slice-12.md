# Slice 12 — HTML views: the rider page and the dev page

**Status: not started; scope agreed in outline (owner, 2026-11-22), design a
starting point to refine.** Split from the recording, now slice 13, the same
day. PLAN.md § V1 scope is the scope and § Slice order its place.

## Why it is a slice

PLAN.md § 6.1 is untouched. A plan is a route, places along it and the gaps
between them, which read off a map in a second and off JSON slowly: so the
rider gets a page that is easier to follow than MD, the recording gets
something to show, and development gets a run it can inspect.

## The design, as a starting point

- **The report and the views divide by reader.** What the rider needs to
  decide, ride or verify is report content, on the rider page. How the planner
  got there is the dev page's.
- **The rider page is a second renderer on the report's content core**
  (`report/content.py`, D-16; slice 11, docs/plan/history.md), after the agent's edits are applied. It shares the map SVG, adds
  layout and no content, and never converts or parses the MD.
- **The dev page is a separate file**, never a hidden part of the rider page,
  whose source would then carry ids and paths (§9). It is read-only and is
  written outside the run, so a closed run can be viewed.
- **Both open as a file**: offline, no server, no tiles, no script that
  recomputes a figure. Python owns the content and the geometry.

The prototype's rider page (2026-11-22, scratch, not kept; owner: "starting
point to refine"), top to bottom:

1. the notice, tinted;
2. the summary, the agent's text marked by a side rule;
3. the route as an SVG line on a plain ground, with numbered round markers and
   close stops merged ("1·2");
4. per day a vertical timeline: time, the same number, the stop, then km,
   minutes and a small badge for what is not verified;
5. a card per place, the backups, the checklist with boxes.

## What it would hold

- The rider page and the dev page (PLAN.md § 6.1).
- On the dev page the searched corridor and every service gap. A pass saves
  each category's longest gap and a count only, so the rest are derived by
  the package's own `survey.gaps`, not a second implementation.
- Where elevation was not measured, which the profile counts flat (D-09),
  shown as such, and OpenStreetMap attribution.
- An offline test of both renderers over a fixture run.

## What it deliberately leaves out

- A basemap (tile requests disclose where the route is), interactivity,
  anything that feeds a choice back into planning.
- The recording: slice 13.

## Moved from slice 11a (owner, 2026-12-23)

- **The report shows an off-ride item's detour as «0.0 min»**, to triage.
  A before- or after-ride item carries no detour (D-86), and the day table's
  detour column prints 0.0 for it, as route-2's Żabka row does
  (`report/report-v1.md`: «Żabka *(after the ride)* … 15 | 0.0 min»). A zero
  reads as a measured detour of none, where none is counted by rule.
  Options: (a) a dash where the part is off the ride, as no detour applies;
  (b) leave 0.0. Recommendation: (a). The rider page renders the same row.

## Not decided

Whether the dev page is built earlier, as a development aid: part of the
order, which the owner is still to think about (2026-11-22).

From slice 11's sync (2026-12-18, owner): whether the dev page is built
earlier also touches slice 11. A run review reads a plan's days and stops
through slice 11's timeline (its § *From slice 10b*, "a plan's days and stops
printed for a run review"), so decide it with the order of 11 against 12.

Saved from the scope discussion (owner, 2026-11-22), each with its starting
point.

| Id | Question | Starting point |
|---|---|---|
| HV-1 | What does the rider page refine? | The prototype above, checked at phone width and in print. At 375 px it had no side margin and the map did not fill the width. In print the map took most of the first of two pages. |
| HV-2 | What is on the dev page? | Candidates by category, corridor, gaps, elevation, variants, saved versions, day exports, ids. |

Its *Done when*, to be refined: a closed driven run has a rider page that
shows what the rider asked for, or names it as not served, with the same
content as its MD report, and its dev page renders offline from that run.
