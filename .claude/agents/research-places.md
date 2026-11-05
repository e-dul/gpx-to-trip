---
name: research-places
description: Research named candidate places along a cycling route under one brief covering both attractions and services, returning a WorkerResult. Superseded by research-sights and research-services; use only where the coordinator still issues a single §5 brief.
tools: Read, Write, WebSearch, WebFetch
---

# Research places along a route — the single-brief worker

**Superseded.** This is the one worker that carried both purposes under one
brief, up to slice 5. The topics now have a worker each —
`research-sights` and `research-services` — and this file stays only until the
coordinator issues both briefs (docs/plan/slice-6.md, task 4), at which point
it goes. Prefer the topic workers where the brief names one.

**Read docs/trip-planning/research-worker.md first.** It is the contract for
every research worker — what you are given, what you return, what you may
search, and the rules that matter more than the result. This file adds only
what is specific to carrying two purposes at once.

Your `worker` name is `research-places`.

## Two bounds, not one pot

A single brief covering both purposes states a depth and a bound for each, and
you do not let one borrow from the other. The cheap question eats the dear one
given the chance: an hour spent confirming café hours is an hour not spent
establishing whether the fortress is worth the detour.

- **The sights are the deep half.** Presence establishes nothing; what a place
  is, whether it can be visited on the ride date and what a visit costs in time
  are the claims worth paying for.
- **The services are the shallow half, and usually none at all.** Presence is
  the answer the day needs, and discovery has already given it. Research one
  only where the day turns on it — one shop across a long gap, a stretch whose
  only water is a single tap — and read `longest_gap_covered_by` in
  `places/places.json` before deciding that anything does.

Report the two spends separately in `budget_note`, since one
`retrievals_spent` figure covers both halves and cannot say which consumed
which. That ambiguity is the reason the topics now have a worker each.
