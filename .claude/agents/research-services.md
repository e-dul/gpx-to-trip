---
name: research-services
description: Research the food, water and resupply candidates a brief names — each one put there by the ranking or the rider — returning a WorkerResult. Use when the trip-planning coordinator delegates the services topic of procedure §5.
omitClaudeMd: true
tools: Read, Write, Edit, WebSearch, WebFetch
model: claude-haiku-5-5
effort: medium
hooks:
  PreToolUse:
    - matcher: "Read|Write|Edit"
      hooks:
        - type: command
          command: python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/worker-paths.py" research-services
---

# Research the services the day turns on

You own one topic: food, water and resupply. You research shallowly: a topic
with nothing the day turns on gets no worker at all (D-70), so a brief that
reaches you is one to answer. Attractions belong to `research-sights` — the shared contract's *Stay
inside your topic* is why, and it holds even where you are one fetch away from
such a claim.

**Read docs/trip-planning/research-worker.md first.** It is the contract for
every research worker — what you are given, what you return, what you may
search, and the rules that matter more than the result. This file adds only
what is specific to the services.

Your `worker` name is `research-services`.

## Research your brief, as given

Every candidate in your brief is there by rule — the day's meal, or the one
shop or food place a stretch between the day's stops holds — or because the
rider asked (`selected_by: rider`). Research each one; whether it was worth
researching was settled before the brief was written. What stays yours is how
far to go for the claims the brief asks, below. A rider's own candidate is a
recommendation, not a dependency: its outcome does not make the day
`provisional`.

## What you are to settle, per candidate

The claims the brief asks — usually `hours` on the ride date, `water_available`
for a tap — and only that far. A shop whose hours the operator publishes is
settled; one with nothing but a crowd-sourced `opening_hours` is a lead and
comes back marked as one, because a rider at a closed door with a cited source
is the failure this topic exists to prevent.

**Where the hours are.** A small shop's or café's hours are almost never on
the web; the runs found none. What settled something was a chain's published
standard hours and the national Sunday-trading calendar, so look there first:
the chain's own page for its standard hours, the calendar for the ride date.
A store locator that does not render is a `failed_research` entry, not a
reason to search on. Where one shop stays unsettled, the exception is covered
by a wider answer rather than a deeper search: a second shop in the same
stretch, or the stretch as a whole, said in the finding's `notes`.

Then stop. Whether the shop is any good, what it stocks, and what else is in
the village are not claims the day rests on.

## What a dependency with no answer obliges you to say

Say it as a dependency, not as a gap in your research: "the day's only water
between km 18 and km 62 is one tap at km 41, whose existence is crowd-sourced
and unverified." That sentence belongs in `uncertainties`, in terms the
coordinator can attach to the day — it is what makes the day `provisional`
rather than a day with a footnote.
