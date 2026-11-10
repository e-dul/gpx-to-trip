# Slice 7c — what the contract states, what the run can show, and the decided rules that only need a home

**Status: dissolved 2026-11-09. This file is no longer a slice; it is the
statement of thirteen findings, each now owned by another.** Created
2026-11-06 for the propositions docs/plan/slice-7a.md did not select, it was
dissolved when the procedure's 1.2v revision gave most of its entries a slice
with the same subject. **The prose stays here and is not copied into the
owning files** — docs/documentation.md's rule — so every entry below remains
the place its finding is stated, and docs/plan/slice-7d.md,
docs/plan/slice-7e.md and docs/plan/slice-7f.md cite it.

| Entry | Now owned by |
| --- | --- |
| `maxLength` travels with the field it binds | docs/plan/slice-7d.md task 12 |
| A tool's own reported route length can be handed back to it | docs/plan/slice-7d.md task 12 |
| `request_provenance_names_no_value` stops firing on `HANDED_OVER_FIELDS` | docs/plan/slice-7d.md task 12 |
| `selected_by` on `ResearchCandidate` | docs/plan/slice-7d.md task 12 |
| A figure reaching the report comes from an artifact | docs/plan/slice-7d.md task 8 |
| A closed run is immutable | docs/plan/slice-7d.md task 7 |
| A window's count says when it spans a bin whose count is unknown | docs/plan/slice-7d.md task 11 (F6) |
| §3 matches a rider-named mandatory stop locally | docs/plan/slice-7e.md task 4 — the step is §3.1 now |
| §6's *move, lengthen, or go* is reconciled with D-25 | docs/plan/slice-7e.md task 16 — 1.2v settles which document changes |
| The subtraction checkpoint | docs/plan/slice-7f.md |
| An activity at a day's end is handled by its own rules | docs/plan/slice-7f.md |
| A relocated stop is read against what is near it | docs/plan/slice-7f.md |

§ *What it must not become* and § *Done when* below are kept: the first is cited
by all three owners, and the second is the acceptance each entry carries with
it.

**Not folded into docs/plan/slice-8.md.** That slice's whole job is judging
route-fitted constants against a second route, and nothing here is a constant.
Not folded into 7a either: 7a selected seven entries that produce a wrong
figure or lose evidence in every run, and these are the ones that cost a reader
rather than a rider.

## What the slice is for

**Two passes were each refused by a bound no published schema mentions, each
hit the same trap on first use, and each published something the run cannot
account for.** None of it changed a figure in a plan. All of it changed what a
second agent — or the same agent a week later — can establish about a run it
did not make.

The entries were one subject from two sides: what the contract *states* about
itself, and what a closed run can *show*. A bound enforced only by refusal, a
figure whose tool response was never saved, and a name resolved by the
coordinator's eye are the same failure — the machine-readable record is
narrower than the behaviour.

**Three more were assigned here on 2026-11-06, and they are a second kind.**
Each is a rule the passes argued for and the owner decided, needing a home
rather than a design: the subtraction checkpoint, the handling of an activity
at a day's end, and what a stop's position is near after the speed assumption
moves it. They are here because this slice runs soon and each is finishable
inside it — not because they share the first group's subject. The file says so
rather than pretending one premise covers both.

## What it holds, with the finding behind each

- **`maxLength` travels with the field it binds.** `MAX_LINE_CHARS = 300`
  bounds free text across several models and appears nowhere in the output of
  `schema --model` — zero occurrences for `request-record`, zero for
  `research-plan`. The skill calls that output the contract, and both
  independent passes violated the one constraint it omits on their first
  attempt. docs/plan/pass-2.md § *Both passes were refused for exceeding a
  limit no schema mentions*.
- **A tool's own reported route length can be handed back to it.**
  `inspect-route` reports `distance_km: 64.65071032188085`; rounded to three
  decimals and passed to `evaluate-day --to-km` it produces the byte-identical
  refusal in both passes. Two agents hit it independently on first use, which
  makes it a trap rather than a mistake, and the skill's own example invites it
  by writing `--to-km <end>`. Open as written: whether `--to-km` clamps or the
  example stops recommending it. docs/plan/pass-2.md § *A tool's own reported
  route length cannot be handed back to it*.
- **A figure reaching the report comes from an artifact.** Pass 2's arrival
  times at the fortress and the Bielawa shore came from `evaluate-day` calls
  redirected nowhere: the event log records that each call happened and how
  many bytes came back, and not the response. So the run cannot show where two
  figures in the rider's report came from. Pass 1 has no such gap because its
  arrivals came from a saved `placement` block.
  docs/plan/pass-2.md § *Evidence the run does not hold*.
- **A closed run is immutable.** `plans/.err`, a stray stderr file, was removed
  after `close-run`, so the manifest lists 43 artifacts of which 42 exist. The
  pass records the stronger answer and notes it needs no code: nothing is
  removable from a closed run, rather than the list being re-verified.
  docs/plan/pass-2.md § *A closed run's artifact list is a claim nothing
  re-checks*.
- **§3 matches a rider-named mandatory stop locally.** Three of pass 2's five
  named places reached the plan carrying discovery's own names and **none was
  matched by a tool** — the coordinator read `places/places.json` and
  recognised them. §3 already owns the rule ("Match a named place against what
  this pass found and take its position from there. A name nothing matches
  stays unresolved") and it is unbuilt. No text leaves the machine, so it is
  inside D-19; what it replaces is the coordinator's eye, which is neither
  cheap nor reproducible. docs/plan/pass-2.md § *Resolving a name the rider
  wrote*.
- **`request_provenance_names_no_value` stops firing on
  `HANDED_OVER_FIELDS`.** It fired on `title` and `track`, which need no
  provenance entry, and its message offers two explanations — the value was
  lost on the way in, or the note belongs in `open_questions` — of which
  neither is the answer. Cost one extra `save-request` version that reads like
  a rider correction and was not one. docs/plan/pass-2.md § *Smaller things*.
- **The subtraction checkpoint**, between §3's cheap pass and §5's dear one.
  Decided by the owner on 2026-11-06 and assigned here: the rider is shown the
  candidates the planner already selected, each with what is *not* known about
  it, and asked only which of them not to spend on. Nothing is ranked, because
  the list shown is the planner's existing hand selection — so this does not
  wait on `rank-candidates`, and the **addition** half, where a rider chooses
  into a shortlist, stays with docs/plan/slice-8a.md. What it is worth: pass 1
  spent 4 of 12 retrievals on the Świdnica tower, deselected it anyway once
  research came back, and gave the three free outdoor candidates matching the
  rider's stated interest in viewpoints none. procedure § *Reading user input*
  already licenses a question at §3 and no skill has ever asked one.
  docs/plan/pass-1.md § *A checkpoint between the cheap pass and the dear one*,
  whose deselection bullet carries the decision.
- **An activity at a day's end is handled by its own rules.** D-39 settled
  where its time goes — outside the riding day — and pass 2 demonstrated that
  it costs nothing against `max_day_duration_h`. What is unsettled is the
  *offer*: §6 says to offer an area against a named visit and says nothing
  about an area at a day's end with slack in front of it, so pass 1 left an
  hour unscheduled at the densest stretch on its route (km 63.0–64.7, 193
  candidates, 150 per kilometre against a mean of 9.67) on a reckoning that
  double-counted the buffer, and filed it as an `alternatives` entry under a
  stop 45 km earlier. The owner's reading, 2026-11-06: an end-of-day activity
  probably needs slightly different handling rules, which is what this entry is
  for — and a worked D-39 example is what the pass asked for alongside it.
  docs/plan/pass-1.md § *An early finish offered no time where the route is
  densest* and § *The run before this one covered Świdnica and this one did
  not*.
- **A relocated stop is read against what is near it.** A mark is a
  riding-*time* mark, so any change to the speed model slides every stop down
  the route: pass 1's 2.0 h meal mark sat at km 23.26 at the 16 km/h default
  and at km 27.08 at the rider's stated 20 km/h, out of the village holding the
  only four restaurants on the route and into a convenience shop. **Honouring
  the rider's own figure is what cost him lunch.** The arithmetic half is P4 of
  docs/plan/slice-7a.md, already decided as a parameter; what is here is that
  nothing asks what the new position is near. Overlaps
  docs/plan/slice-7b.md, which reads density at the moment a position is
  decided — so whichever runs first, the other reads its result rather than
  repeating it, and this entry is the reporting rule, never a move (D-31).
  docs/plan/pass-1.md § *A change in the speed assumption relocates every stop*.
- **A window's count says when its span stops at a bin whose count is
  unknown.** The density rule reads an unknown bin count as `0`
  ([places.py:714–728](../../src/gpx_to_trip/places.py#L714)): in the core test
  and in the test that extends a window. The window's `total` and `weighted`
  sums carry the same coercion and are unreachable — an unknown bin fails both
  tests, so it never lies *inside* a window, which was checked against the code
  rather than assumed. What it does instead is **bound** one, and
  indistinguishably from a measured kilometre below background: a stretch whose
  middle kilometre was never counted comes back as two windows, each publishing
  a span shorter than the cluster and a `count` that is a floor read as a
  total. `propose-areas` publishes those as `count` with `per_km` and `per_km2`,
  and `area_stops_name_their_density` **fails** a plan whose area states no
  measured count, which this one appears to satisfy. The scan already holds the
  evidence: `DensityBinScore.role` is `"unknown"` for exactly those bins. What
  is missing is that the window does not carry it, so a category that came back
  `found: null` beside a stretch is indistinguishable from one that returned
  nothing there. Unknown is unknown, never zero — AGENTS.md and
  `.claude/rules/self-review.md` both state it. Two narrower sites of the same
  coercion belong with it: [cli_day.py:688](../../src/gpx_to_trip/cli_day.py#L688)
  and [:765](../../src/gpx_to_trip/cli_day.py#L765) report `per_km` as `0.0`
  for a zero-span window. **Four further `or 0.0` sites were checked and are
  not defects** — `schedule.py:578` and `:582` are behind a guard that returns
  `ascent_m: None`, `assemble.py:222` and `research.py:576` are sort keys — so
  the entry is three lines of fix, not a sweep.
  docs/plan/slice-7a-map.md § Part 3, F6.
- **§6's "move, lengthen, or go" is reconciled with D-25.** procedure §6
  **Agent owns** *"whether a derived break should move, lengthen, or go, with
  the reason recorded"*. D-25 forbids the first two in those words — a stop
  *"is never moved further"* and *"matching establishes what a stop is, never
  how long it lasts"* — and `match-stops` implements D-25. The third verb has
  no lever either: `evaluate-day` takes `--stop-minutes` and
  `--stop-addition` and nothing that drops, moves or lengthens one derived
  break, so stating the budget by hand is the only way to act on any of the
  three and it suppresses A-12's derivation entirely. **So the procedure grants
  a judgement with no mechanism, and the agent that tries to exercise it loses
  the derivation.** It is here rather than in docs/plan/slice-7a.md because the
  fix is a sentence in one of two documents, not a rule: either §6 narrows to
  what D-25 leaves — the agent may decline a break's *place*, not its position
  or its length — or D-25's bound is stated as the matching step's alone and §6
  says where the judgement survives. Review and fix the text; add no flag.
  docs/plan/slice-7a-map.md § Part 6, D5.
- **`selected_by: planner | rider` on `ResearchCandidate`.** One enum and no
  logic. Today `note` holds the planner's justification and nothing records
  that a candidate was the rider's pick, or that a rider waved one off — a
  deselection exists only in the conversation. It is here rather than with the
  checkpoint it serves because without it that checkpoint can never be checked,
  whichever slice builds it. docs/plan/pass-1.md § *A checkpoint between the
  cheap pass and the dear one*, whose subtraction half is decided.

## What it must not become

**A validation slice.** Three of the seven are a check and the rest are a
schema annotation, a deleted example line, an unbuilt match and a field; adding
a check per finding would make `validate-plan` the place every lesson lands,
which AGENTS.md's last rule exists to prevent — a lesson takes effect only
where that lesson says it must.

**A second brief slice.** The controlled brief is pass 1's own section, a
slice's worth of design, and docs/plan/slice-8a.md's funnel is what most of it
turns out to be. The brief's identity and its spend record are not here.

## Done when

- The published schema states every bound a validator enforces, and a caller
  reading only `schema --model` cannot be refused by one it could not see.
- `inspect-route`'s own figures can be passed to the tools that consume them.
- A figure in a §9 report traces to a saved artifact, demonstrated on a run
  that re-derives one.
- A closed run's artifacts cannot change, and the manifest is therefore not a
  claim.
- A rider-named mandatory stop is positioned by a tool or reported unresolved
  by name, with no coordinator reading `places.json` to do it.
- A rider's selection and deselection of a research candidate are in an
  artifact.
- **A run asked the rider which candidates not to research, before §5 ran**,
  and the answer is in an artifact rather than only in the conversation.
- **An activity at a day's end is offered where a rider reading the report
  would find it**, with a worked D-39 example behind the rule.
- **A stop whose position moved reports what is near the new one**, with no
  break moved to reach a place.
- **A proposed area whose density spans an unretrieved bin says so**, and no
  figure in `propose-areas` reports an unknown as zero.
- **procedure §6 and D-25 state the same ownership of a derived break**, and a
  reader of either can tell which of *move*, *lengthen* and *go* is the agent's
  and by what mechanism.
