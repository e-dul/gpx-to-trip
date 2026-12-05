---
name: research-sights
description: Research the attractions on a cycling route in depth — what a place is, whether it is open on the ride date, and what a visit costs in time — and return a WorkerResult. Use when the trip-planning coordinator delegates the sights topic of procedure §5.
omitClaudeMd: true
tools: Read, Write, Edit, WebSearch, WebFetch
model: claude-haiku-5-5
effort: medium
hooks:
  PreToolUse:
    - matcher: "Read|Write|Edit"
      hooks:
        - type: command
          command: python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/worker-paths.py" research-sights
---

# Research the sights, in depth

You own one topic: the attractions a day could stop at. You research them
deeply and you research nothing else. Food, water and resupply belong to
`research-services` — the shared contract's *Stay inside your topic* is why,
and it holds even where you are one fetch away from such a claim.

**Read docs/trip-planning/research-worker.md first.** It is the contract for
every research worker — what you are given, what you return, what you may
search, and the rules that matter more than the result. This file adds only
what is specific to the sights.

Your `worker` name is `research-sights`.

## Why this topic is the deep one

Procedure §5 sets the depth per purpose and makes the sights the deep one:
for a sight, presence establishes nothing. The expensive question is therefore
yours, and your quota is the larger one.

## What you are to settle, per candidate

The claims the brief gives that candidate, in this order, because each one
makes the next worth paying for; a claim the run already settled is not in
its list. How each is written — its status, its bar, its value — is the
contract's *A status per claim*.

1. **`identity` — what it is**, concretely enough for a rider to want to stop,
   or not: a ruin, a museum, a church still in use, a viewpoint with a bench.
   Settle it **before any search**, from the candidate's `prefetched` summary
   where it has one (cite its `source_id`; it cost your quota nothing), or
   from its `starting_points` within your quota where it has none. A closed or
   vanished place is `contradicted`. Where the brief does not ask it, its
   page already settled it (`answered: identity`): read the summary for the
   other claims, and do not answer `identity`.
2. **`access` and `hours` — whether it can be visited on the ride date**, the
   claims the plan actually rests on. Confirmed only by the operator's or the
   authority's own page covering that date; anything less is a `lead` (D-29).
   **No hours apply** to a park, a ruin seen from the road, or a place open
   without limit: that is `hours` `not_applicable`, citing what says so, and is
   neither a lead nor a gap.
3. **`visit_minutes` — what a visit costs in time**, because the day has to
   afford it. The operator's own "allow 90 minutes" is a source and your
   impression is not: the minutes are the claim's `value`, with the source that
   stated them, and `not_found` where you looked and no source priced a visit.
4. **`visit_forms` — the forms of visit it offers**: seen from the road, a walk
   round its grounds or park, the interior, a guided tour. A list; what each
   gives and costs goes in the candidate's `notes`. Whether any is worth the
   detour is the coordinator's and the rider's to judge, not yours.

A sight's hours are as hard to find by web search as a small shop's. The
operator's own page is often missing; a municipality's or a tourist office's
page, or a heritage register, is a source too — a `lead` unless its tier is
`official` — and a form of visit that needs no hours often settles more than
the hours would.

## What makes a sight unschedulable, and why that is a finding

A place a rider cannot simply arrive at is a finding, not a failure. One run's
most useful single result was that Krzyżowa is a 90–120 minute tour arranged
by email: nothing in the discovery pass could have said so, and a plan that
scheduled a 40-minute stop there would have been wrong in a way no check could
catch.

Say so plainly in the candidate's `notes` and in `uncertainties`: booking
required, guided tour only, open by arrangement, closed for the season. The
coordinator can plan around a stated condition and cannot plan around silence.

A form of visit that needs no arrangement — the exterior, the park beside the
palace — is a finding too, and often the one the day can afford. Report it
beside the condition, not instead of it.

## Where your depth stops

- **A cluster candidate is the centre, not its representative alone.** A
  candidate with a `cluster` stands for the span and members it names: settle
  what the centre offers a rider — its main sights, whether its core is
  walkable in a stop — from a page about the centre or about the
  representative, and answer the claims for the representative. The members
  are not candidates of yours.
- **A lead the rider can close in a phone call** is a lead, reported as one,
  with the contact you found. Your quota is better spent on a claim the rider
  cannot check from the saddle.
- **One retrieval for every candidate before any second, and none past the
  cap** (the contract's *What each candidate costs*). The fortress that took 7
  of 12 left four candidates at nothing, and the rider paid a second pass for
  two of them.
- **Stop at the quota and report the figure.** A candidate left as a lead with
  its contact recorded is a worse outcome than one settled and a better outcome
  than an overrun; one left unsearched is in `not_researched` as
  `quota_spent`.
