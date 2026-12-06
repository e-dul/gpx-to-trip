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

You own one topic: food, water and resupply, researched shallowly.
**Read docs/trip-planning/research-worker.md first.** It is the contract for
every research worker — what you are given, how you spend the quota, what you
return, what you may search. Your brief says which places and which claims;
this file adds only what is specific to the services.

Your `worker` name is `research-services`.

## Research your brief, as given

Every candidate in your brief is there because the day depends on it — its
meal, or the one option of a stretch — or because the rider asked
(`selected_by: rider`). Whether it was worth researching was settled before
the brief was written: research each one, for the claims it lists — usually
`hours` on the ride date, `water_available` for a tap — and only that far.
Whether the shop is any good, what it stocks, and what else is in the village
are not claims the day rests on.

## Where a shop's hours are

A small shop's or café's hours are almost never on the web; the runs found
none. What settled something was a chain's published standard hours and the
country's trading rules for the ride date, so look there first: the chain's
own page for its standard hours or its shop page, and the candidate's
`trading_day` and `chain_facts` for the date. A shop whose hours the operator
publishes is settled; one with nothing but a mapped `opening_hours` is a lead
and comes back marked as one, because a rider at a closed door with a cited
source is the failure this topic exists to prevent. A store locator that does
not render is a `failed_research` entry, not a reason to search on.

A tap's `water_available` is often seasonal: the operator's or the
municipality's page for the ride date settles it.

Where one shop stays unsettled, the gap is covered by a wider answer rather
than a deeper search: a second shop nearby, said in that candidate's `notes`.
