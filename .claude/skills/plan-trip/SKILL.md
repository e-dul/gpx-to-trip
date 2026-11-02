---
name: plan-trip
description: Plan a cycling trip from a GPX track and a request file, producing a validated plan, daily GPX exports, and a report inside a recorded run directory. Use when asked to plan a trip from a GPX track, or to run /plan-trip.
---

# Plan a trip

This is the **spine**: one request, one track, one validated plan, one report,
all inside a run directory that shows what happened. It walks procedure steps
§1, §2, §6, §8, and §9 only.

Read docs/trip-planning/procedure.md before starting. It is the contract; this
file says which part of it runs today and with which commands. Where the two
disagree, the procedure wins and this file is wrong.

Read docs/vision.md § Non-negotiables. They are not negotiable here either.

## What this skill does not do

Not in this slice. Do not improvise them:

- **§3 discover places, §5 research** — no delegation, no research worker, no
  `find-places-along-route` call. No stop is added to the plan, because no
  evidence has been gathered to back one. An empty `stops` list is honest; an
  invented stop is not.
- **§4 propose stages** — nothing chooses stage boundaries. Detour costing is
  an open question (docs/specification.md §6). For a multi-day request, ask
  the user where the days end rather than choosing.
- **§7 review the trip as a whole** — needs a delegated audit pass.
- **§10 corrections** — one pass only.

If the request needs any of these, say so plainly and plan what is left.

## Commands

Every call takes `--run <run dir>`, so the run records it. A call without it
goes unrecorded and did not happen as far as the run is concerned.

Prefix each with `uv run`. If `uv` is missing,
`export PATH="$HOME/.local/bin:$PATH"`.

### 0. Open the run

```bash
uv run gpx-to-trip new-run --request <request.json> --track <track.gpx>
```

Take the run directory from `data.path` and use it for every later call. Do
this first: a call made before the run exists cannot be recorded into it.

### 1. Establish the request — §1

No tool loads a request. Read the file yourself and check it against
`uv run gpx-to-trip schema --model trip-request`. Every model rejects unknown
fields, so a misspelled limit is an error and not a silently dropped value.

- Carry the request into the plan exactly as given. Do not fill a field the
  file left unset.
- Distinguish preferred from max limits. Never restate one as the other.
- No start date means tomorrow, labelled as an assumption (A-11). Record it in
  the plan's `assumptions`, not only in the notes.
- A gap you cannot resolve is a question to the user or a labelled assumption.
  It is never a value you supply.

Note what the request left open:

```bash
uv run gpx-to-trip append-note --run <run> --phase request --text "..."
```

### 2. Inspect the route — §2

```bash
uv run gpx-to-trip inspect-route <track.gpx> --run <run>
```

The full-resolution profile is written inside the run; put its path in the
plan's `route_summary_path`. Read the response's `issues`: missing elevation,
recording gaps, and absent timestamps change what the plan can claim. An
unmeasured stretch reports unknown ascent, never zero (D-04).

If the route total already breaks a hard limit, that is a contradiction
between stated constraints and measured data. Report it; do not plan around it
(R-02).

### 3. Assemble the schedule — §6

One call per riding day. Pass the track and the span, not figures copied from
step 2 (D-02c):

```bash
uv run gpx-to-trip evaluate-day --run <run> --day 1 --start-time 09:00 \
  --gpx <track.gpx> --from-km 0 --to-km <end> \
  --preferred-distance-km <p> --max-distance-km <m> --max-duration-h <h>
```

- `--start-time` is required and has no default. A missing start time is
  clarified or carried as a labelled assumption (R-03).
- Pass only the limits the request actually states. Omit the rest.
- Do not pass `--stop-minutes` unless the request states a stop budget.
  Omitted, one stop budget is derived from the day's riding and climbing and
  placed along the track, the meal taking its share of it rather than adding to
  it (A-12, D-14); passing a figure suppresses the derivation. A derived break
  is a position, not a place — nothing has been looked up there. Carry
  `derived: true` on each stop into the plan, which is what tells
  `claims_have_sources` a calculation apart from a researched claim.
- Keep the whole response: it carries the speed model's and the rest rule's
  parameters, and an estimate travels with the assumptions that produced it
  (D-05).

### 4. Save the plan

Draft the plan as JSON, then save it through the tool:

```bash
uv run gpx-to-trip save-plan <draft.json> --run <run>
```

It validates against the `Plan` model and writes `plans/plan-v<N>.json` in the
run, assigning the version. Required: `title` and `request`. Each day in `days`
needs `day`, `start_km`, `end_km`, `distance_km`, and a `start_time` to be
valid. Put each `evaluate-day` response in that day's `schedule`, and its
derived stops in that day's `stops`.

Assemble the draft from the saved tool responses — read their JSON and copy the
values across. Do not retype a figure. A number you typed from memory is a
fabrication whatever its source felt like, and neither `save-plan` nor
`validate-plan` can catch it: one checks the structure, the other checks the
plan against itself, so a consistently wrong figure passes both.

### 5. Validate — §8

```bash
uv run gpx-to-trip validate-plan <run>/plans/plan-v<N>.json --run <run>
```

Exit `3` means the checks ran and did not pass: fix the plan and validate
again. Exit `1` means the call itself failed. Never relax a hard limit or edit
a check to get to `0` (R-02).

Record the outcome:

```bash
uv run gpx-to-trip append-note --run <run> --phase validation --text "..."
```

### 6. Export and report — §9

```bash
uv run gpx-to-trip export-days <track.gpx> --boundaries-km "<interior cuts>" \
  --out-dir <run>/exports --run <run>
```

`--boundaries-km` excludes the start and the end, so a one-day trip passes an
empty string. Boundaries snap to recorded track points, so exported distances
differ slightly from those requested (D-07).

Write `<run>/report.md`. It carries, and these are not yours to shorten or
leave out:

- The experimental-use notice, verbatim from procedure.md § Required notice.
- The source register. Empty in this slice, and it says so: no research was
  done, so nothing in the plan rests on an external source.
- The preparation and verification checklist.
- Every assumption and open question, including the ones this slice created by
  skipping §3–§5 and §7.

Label each statement by where its value came from — source-reported,
calculated, estimated, model recommendation, unverified, or user-supplied
(§9). An estimate presented as a measurement is the failure this whole project
exists to avoid.

### 7. Close the run

```bash
uv run gpx-to-trip close-run --run <run> --status complete
```

`complete` means the spine ran end to end. Use `abandoned` otherwise, and say
in a note where it stopped. A run that stopped halfway and one that finished
both leave artifacts; only you know which happened.

## Done when

- `<run>/manifest.json` has `status: "complete"`.
- `<run>/events.jsonl` holds the `inspect-route`, `evaluate-day`, `save-plan`,
  `validate-plan`, and `export-days` calls.
- `<run>/notes.md` says why the plan looks the way it does, and what is
  unresolved.
- `<run>/plans/plan-v<N>.json` validates at exit `0`.
- `<run>/exports/` holds one GPX per riding day.
- `<run>/report.md` carries the notice, the register, and the checklist.
- Anything a run taught about plan quality is a `lesson` note. It stays in the
  run until a person promotes it into docs/trip-planning/lessons.md.

## Report to the user

What the plan says, what it assumed, what it skipped, and the run directory.
The run directory is the deliverable — a reader who was not in the
conversation has to be able to tell from it what happened.
