# Slice 19a — small fixes and stabilization

**Status: draft, collecting (opened by the owner, 2027-01-02).** It runs after slice 19 and
before slice 20. It holds the small fixes slice 18's triage places here, and may take what
slice 19 finds. Nothing is designed.

**To pick up:** nothing until slice 19 closes. Then read § *The fixes*: each holds its whole
context, and slice 19 may have changed the code it names, so check that first.

## What it is for

Small faults of the core that are worth mending and belong to no feature slice. They wait here
so that slice 18 changes almost no behaviour and slice 19, the largest unknown in V2, carries
nothing beside its own work. They come before slice 20, whose live page stands on the same
request and the same steps.

An item enters on the owner's word, with its context in full: what happens, an example, the
code, the evidence, the options and the recommendation.

## The fixes

| # | Fix | Size | From |
|---|---|---|---|
| 1 | A value the rider stated is not cleared without their words | S to M | slice 16's build |
| 2 | `to_send` does not ask for a choice that cannot be made yet | S | slice 16's build |
| 3 | A cluster is told with its width on the ground | S | slice 17's closing run |
| 4 | A research worker gets the town the addresses give beside the nearest settlement | S | slice 17's build |

### 1. A value the rider stated is not cleared without their words

- **What happens.** Each value of a request says whose it is, and an assumption may not replace
  one the rider gave (`request_assumption_over_rider`, D-42). Clearing the value first goes
  round that. An amendment that sets a stated value to null needs no account, and the next
  version may assume a value there, or a day may assume one in the same version.
- **Example.** The rider says «25 min buffer». One amendment clears `limits.buffer_minutes` with
  no words; the next assumes 10. Both are saved with no issue, and the rider's 25 is gone.
- **The code** (at `95030a08`). `amend_record` in `request/versions.py`: «a cleared value needs
  nothing». `assumption_issues` in the same file skips a cleared value: «a value the rider
  cleared is not theirs any more, and may be assumed».
  `test_a_value_the_rider_gave_up_may_be_assumed_and_a_days_null_restores_the_trips` in
  `tests/unit/test_request_versions.py` holds today's behaviour, and clears with no words.
- **Evidence.** Never seen in a run. The recorded requests were read in order, run by run
  (2027-01-02): 176 versions read, none clears a value the rider gave and none later assumes
  one. 39 older versions no longer read.
- **Options.** (a) Clearing a value that `stated` or `derived` accounts for needs the rider's
  words, as changing one does; once given up in their words, it may be assumed as today.
  (b) Leave it.
- **Recommended, and agreed by the owner:** (a). It closes the one way round a rule about trust.
- **For the design.** The cases to sweep: the value's account (stated, derived, assumed), the
  trip's or a day's, cleared alone or with an assumption in the same amendment. A day given null
  restores the trip's value and is the repair `request_assumption_over_rider` itself names, so an
  assumed day value must still clear freely. Where a cleared value's words are kept, since the
  accounts today name only values that stand. A new refusal is a minor version. Touches D-42
  and D-105.

### 2. `to_send` does not ask for a choice that cannot be made yet

- **What happens.** `apply-change` (D-122) stops at the first step that cannot go on and names in
  `to_send` the parts of the draft still to send. Where it stops at choosing the variant it
  always names `selection`, also while the nights of a multi-day trip are not pinned. Then there
  is no variant to choose: the rider pins the nights first.
- **Example.** The first change of `20270102T082147Z-multi-day-alt`: «Stopped at select-variant: no
  variant has been chosen yet. Still to send: selection», beside the issue `split_to_pin`.
- **The code** (at `95030a08`). `_to_send` in `steps/change.py` adds `selection` whenever the step
  that stopped is `select-variant`. SKILL.md, *A change of the request is one call*, tells the
  planner to send only what `to_send` names, and then that the nights may be the rider's to pin.
- **Evidence.** Two of the five stopped changes on record, the first change in each of the two
  runs that used the call on that track. Neither planner was misled: both went on with the
  rider's nights. The cost is a response that contradicts its own issue.
- **Options.** (a) `to_send` names what the run waits for: the nights where they are unpinned,
  the choice where there is one to make. (b) The wording of the message alone. (c) Leave it.
- **Recommended, and agreed by the owner:** mend it. (a) is the rule to try first.
- **For the design.** Slice 19 writes the next step as a function over a run's documents, which
  answers the same question. If it exists by then, `to_send` reads it, and there is no second rule.

### 3. A cluster is told with its width on the ground

- **What happens.** A cluster is a group of sights close together on the ground (D-78a), but it is told by the
  kilometres at which the track passes it. Where the track winds round the group, those
  kilometres make it look far larger than it is.
- **Example.** «38 places, km 92–107» on day 2 of `multi-day-alt` was read as too long for an hour. Its places
  are at most 2.3 km apart. The skill has the planner say «close together, km … to …», which
  here contradicts itself.
- **The code** (at `95030a08`). `DenseArea` in `models/stops.py` holds `from_km`, `to_km`, `sights` and
  `offset_m`, and no width; `dense_area` in `ranking/order.py` fills it. The wording is SKILL.md's
  first round, *Suggest time there too*.
- **Evidence.** Today's rule applied again to the newest recorded ranking of each of 24 days
  (2027-01-02): 116 clusters, 10 of them over 5 km of track, on two tracks. Five different long
  ones, measured on the ground:

  | Track, kilometres | Places | Along the track | Widest on the ground |
  |---|---:|---:|---:|
  | `multi-day-alt`, 92–107 | 36 to 38 | 14.4 km | 2.3 km |
  | route 1, 16–23 | 26 | 6.8 km | 2.2 km |
  | `multi-day-alt`, 20–26 | 8 | 6.5 km | 1.7 km |
  | `multi-day`, 36–41 | 17 | 4.8 km | 2.6 km |
  | `multi-day`, 52–56 | 14 | 4.7 km | 1.8 km |

- **Options.** (a) The width on the ground told beside the kilometres. (b) A limit on a cluster's
  length along the track. (c) Leave it.
- **Recommended, and agreed by the owner:** (a), the rule for a cluster unchanged. (b) was turned
  down with D-78a, as it splits a large historic centre.
- **For the design.** Whether the width is always told or only where the two differ. `DenseArea` is also
  the place of a stop, so a new field reaches stored documents; a figure computed for the
  response alone does not. Where the track passes a group more than once, which kilometre the
  rider turns off at is `ref`'s already.

### 4. A research worker gets the town the addresses give beside the nearest settlement

- **What happens.** A brief gives each place a `near`: the settlement mapped nearest to it, as a word to
  search by. Often that is a hamlet no page about the place names.
- **Example.** Niedzica castle («Zamek Dunajec») is given «Zamek (hamlet), 0.2 km», where the addresses
  around it say Niedzica; Czchów castle «Grodzisko (hamlet), 0.3 km», where they say Czchów;
  Kraków's old town «Rząska (village), 8.3 km».
- **The code** (at `95030a08`). `_near` in `brief.py`, by `settlements.nearest`. The town by addresses is
  `settlements.majority_town` (D-83). The worker's contract names `near` in
  docs/trip-planning/research-worker.md.
- **Evidence.** The briefs from 2026-12-21 on, each place once a run (2027-01-02): 194 places, 132 with
  an address of their own or within 500 m, and in 45 of those (34%) the addresses name another
  place than `near` does. The addresses are not always better: Červený kláštor, in Slovakia,
  is given the Polish village across the river, and its `near` was right. What a search
  lost by it was not measured.
- **Options.** (a) Both names, where they differ. (b) The addresses' town in place of `near`. (c) Leave it.
- **Recommended, and agreed by the owner:** (a), since neither is always right.
- **For the design.** How many addresses, and how near, make a town: the count above took the commonest
  within 500 m, where D-83 asks for at least two and no tie. Whether a worker with two names
  spends more searches: a worker trial (testing § 7) shows it, on the owner's go.

## What it deliberately leaves out

- Anything a feature slice already holds: slice 20's faults of the live page, slice 22's breaks
  and stop time
- What the triage sent to V3: a visit's upper figure, one measure of a dense area, a search for
  articles by area (docs/plan/future/v3.md § *Three findings from slice 17's build*)
- Development tools: a slice builds one when it needs it (docs/plan/future/v2.md § *By topic*)

## Done when

A first draft, completed at the design:

- Each fix has the test that would have caught it, and a replay of all scenarios against the
  slice's first commit shows only the differences the fixes claimed
- In a closed run the values the rider stated stand in the plan's request, or were changed in
  their own words (1)
- A change that stops with the nights unpinned asks for the nights and for nothing else (2)
- The group at km 92–107 of `multi-day-alt` is offered with its width on the ground (3)
- In a brief on `multi-day`'s track, Niedzica castle carries both «Zamek» and «Niedzica» (4)

Which run shows 1 and 2 live, a smoke run or the owner's, is for the design and needs their go.
