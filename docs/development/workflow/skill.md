# The skill

Part of [the planning workflow as diagrams](index.md), whose notation it
uses; [procedure.md](procedure.md) is the other half, meant to be read beside it.

# One day

Drawn from .claude/skills/plan-trip/SKILL.md at package 1.5.2, 2026-12-31. A
change of the request is one `apply-change`, which saves it, resolves and settles
the stops, proposes, selects and ranks, each only where it is due (D-122).
Each action names the procedure step it serves; a command is in `code`. The
notes the planner appends at each step (`append-note`) are left out.

## Overview

The skill's steps 0–10, with the commands each runs.

```mermaid
flowchart TB
  subgraph RIDER["Rider"]
    direction TB
    Y0[/"the track and a sentence"/]
    Y1[/"§1 the draft read back and two or three gaps ASKED, one thing each, while discovery runs, or one line where nothing is open · what the planner can use; what discovery left out in the next message"/]
    Y2[/"§2 ASK the track not the trip described"/]
    Y31[/"§3.1 ASK where a name is, or which of several candidates"/]
    Y4[/"§4 ASK no variant meets the hard limits"/]
    Y41a[/"§4.1 first round: each day's stops, sights research's selection, a rider's stop's place or length, a rest stop told, the room and the fill, dusk told"/]
    Y41b[/"§4.1 second round, in the message delegating the sights: the meal, the services' selection, an only shop, what research does not decide"/]
    Y5b[/"§5 one message after the merge: contradictions, a reduced visit with both forms, the fill priced, added places, sourced durations, the floors"/]
    Y6[/"§6 ASK an only shop removed, a visit longer than its break, a detour longer than its stop"/]
    Y8[/"§8 ASK a constraint a check cannot pass without · TELL a partial result"/]
    Y10[/"§10 ASK accept the saved plan? · TELL what a correction changed"/]
    Y10q[/"§10 ASK which planned stops to keep, before the selection"/]
  end

  subgraph RUN["Planner, running each step's commands"]
    direction TB
    K0["0 · new-run"]
    K1["1 §1 · draft the record, read it back · save-request"]
    K2["2 §2 · inspect-route"]
    K3a["3 §3 · find-places-along-route --first-group, in the background"]
    K3b["3 §3 · find-places-along-route again, in the background: natural, rest, extra kinds"]
    K3e["3 §3 · prefetch-references --early, in the background"]
    K31["3.1 §3.1 · apply-change: the readings, a line settled; it proposes the stages · look-up-place: a named place the pass lacks"]
    K4["4 §4 · apply-change: the pinned nights; then the selection and the days to rank"]
    K5a["5a §5 · prefetch-references, the picks and the alternatives at once, the first round prepared meanwhile"]
    K41a["4.1 §4.1 first round · fit-stops · apply-change: the answers, the day ranked again"]
    K5s["5a, 5b §5 · save-research-plan for the sights · research-sights"]
    K41b["4.1 §4.1 second round · apply-change: the answers"]
    K5v["5a, 5b §5 · save-research-plan for the services · research-services"]
    K5m["5c §5 · save-worker-result per result · merge-research once · query-research"]
    K6["6 §6 · adjust-variant · query-break"]
    K7["7 §9 · save-plan with a judgement per day"]
    K8["8 §8 · validate-plan"]
    K9["9 §9 · export-days · the report's prose · save-report --prose"]
    K10["10 §10 · export_dialogue.py · close-run"]
  end

  Y0 --> K0
  K0 --> K1 & K2 & K3a
  K1 & K3a --> K3b
  K2 & K3a --> K31
  K3b -->|"before any break"| K4
  K3b & K31 -->|"the whole map search in, an outline or a single day"| K3e
  K3e -.->|"its answers, kept beside the runs"| K5a
  K31 --> K4 --> K5a --> K41a --> K5s --> K5m
  K5s --> K41b --> K5v --> K5m
  K5m --> K6 --> K7 --> K8 --> K9 --> Y10

  K1 -.-> Y1 -.->|"save-request --amend"| K1
  K2 -.-> Y2 -.-> K1
  K31 -.-> Y31 -.->|"a line settled"| K31
  K4 -.-> Y4 -.->|"a new request version"| K1
  K41a -.-> Y41a -.->|"answers"| K41a
  K41a -.->|"the call stopped for a choice"| K4

  K41b -.-> Y41b -.->|"answers"| K41b
  K41b -.->|"the call stopped for a choice"| K4

  K5m -.-> Y5b
  Y5b -.->|"a yes: apply-change"| K31
  Y5b -.->|"no change"| K6
  K6 -.-> Y6
  Y6 -.->|"a longer visit: a request line, apply-change"| K31
  K8 -.->|"exit 3: fix, save, validate again"| K7
  K8 -.->|"exit 3 a constraint must change, or still failing"| Y8
  Y10 -->|"accept, or abandon"| K10
  Y10 -->|"a change"| K1
  K4 -.->|"after a correction, the call stopped before the selection"| Y10q
  Y10q -.-> K4
```

## Steps 0–3.1: the request, the route and the places

Step 0 starts steps 2 and 3 before the request is read; discovery runs in the
background, the first group and then the rest (D-84), while the rider reads, and the opening never waits for it: it is
sent as text of its own once the request is saved, and where it asks nothing the
nights follow in the same turn. They need the first group only; breaks wait for
the rest. A ride said to be one day is one search.

```mermaid
flowchart TB
  subgraph R["Rider"]
    R0[/"the track and a sentence"/]
    R1[/"§1 the draft read back and the gaps ASKED, one thing each, while discovery runs, or one line where nothing is open · what the planner can use; what discovery left out in the next message"/]
    R2[/"§2 ASK the track not the trip described"/]
    R3[/"§3.1 ASK where a name is, or which candidate"/]
  end
  subgraph P["Planner"]
    P0["take the track, open the run"]
    P0s["start steps 2 and 3, draft the request meanwhile"]
    P1["§1 draft the request record: each value's words, assumed or open"]
    P1s{"§1 saved, or refused?"}
    P2{"§2 length and start-to-end distance against the request?"}
    P3["§3 read both responses · what discovery left out, for the next message"]
    P3e{"§3 a category empty or failed?"}
    P3s["§3 read the server's status: busy makes it unknown"]
    P31["§3.1 write the readings: name, settlement, km only where given, kind, minutes, the rider's word, the places to see during it"]
    P31r{"§3.1 unresolved?"}
    P31c["§3.1 record the rider's choice"]
    P31p["§3.1 a preference: into the request's interests"]
  end
  subgraph K["Commands"]
    K0["new-run"]
    K2["§2 inspect-route"]
    K3a["§3 find-places-along-route --first-group, background"]
    K1["§1 save-request"]
    K3b["§3 find-places-along-route, background: the rest, and what a version adds"]
    K31["§3.1 apply-change: the readings"]
    K31s["§3.1 apply-change: a line settled"]
    K31l["§3.1 look-up-place: the name alone, once the second search is in"]
  end

  R0 --> P0 --> K0 --> P0s
  P0s --> K2 & K3a & P1
  P1 --> R1
  R1 -.-> P1s
  P1s -->|"save"| K1
  K1 -->|"refused: ask, never invent the quote"| P1
  K1 -->|"extra kinds"| K3b
  K3a --> K3b
  K2 --> P2
  P2 -->|"a mismatch"| R2
  R2 -.-> P1s
  K2 & K3a --> P3 --> P3e
  P3e -->|"yes"| P3s --> P31
  P3e -->|"no"| P31
  K1 --> P31
  P31 --> K31 --> P31r
  P31r -->|"clearly one"| K31s
  P31r -->|"several plausible"| R3
  P31r -->|"a named place, none matched"| K31l
  K31l -->|"found: read again"| K31
  K31l -->|"several, or none"| R3
  R3 -.-> P31c --> K31s
  P31r -->|"names no place"| P31p
  P31p -->|"a new request version, then read again"| K1
  P31r -->|"all resolved"| N(["step 4"])
  K31s --> N
```

## Steps 4, 5a and 4.1: the variants, the ranking and the two rounds

The skill runs research's ranking and prefetch (step 5a) between choosing the
variant and the first round, the procedure's order. The first round waits for
the prefetch, whose first lines it shows; the readings and `fit-stops` are
prepared while it runs.

```mermaid
flowchart TB
  subgraph R["Rider"]
    R4[/"§4 ASK no variant meets the hard limits, the closest miss"/]
    R41a[/"§4.1 first round: each day's stops, sights research's selection with first lines, a cluster's places to pick from or time there, a sightseeing town's places where none is named, a rider's stop's place or length, a rest stop told, the room priced, dusk told"/]
    R41b[/"§4.1 second round: the meal, the services' selection, an only shop, what research does not decide"/]
  end
  subgraph P["Planner"]
    P4x["§4 take the conflict to the rider, the closest miss"]
    P4["§4 read each day from the response: clock times, issues, the buffer stated as the rider's to change"]
    P4s["§4 choose: the variant, the reason, what each other gives up"]
    P41a["§4.1 the sights' selection from the ranking, the fill where the rider's words name it"]
    P41w["§4.1 read the answer into an amendment"]
    P41r{"§4.1 the call stopped for a choice?"}
    P41b["§4.1 the services' selection on the day as it now stands"]
  end
  subgraph K["Commands"]
    K4["§4 apply-change: request, stops, proposal"]
    K4x{"exit 3?"}
    K4s["§4 apply-change: selection, rank_days"]
    K5f["§5 prefetch-references --part picks, and --part alternatives beside it, background"]
    K5q["§4.1 query-ranking again, both parts ended"]
    K41f["§4.1 fit-stops"]
        K41s["§4.1 apply-change: amendment, readings, settled, rank_days"]

    S5s(["step 5: the sights' plan and worker"])
    S5v(["step 5: the services' plan and worker"])
  end

  K4 --> K4x
  K4x -->|"yes"| P4x --> R4
  R4 -.-> P41w
  R4 -.->|"the split kept, in their words: over_limit_accepted"| P4s
  K4x -->|"no"| P4 --> P4s --> K4s --> K5f
  K4s --> K41f
  K5f & K41f --> P41a --> K5q --> R41a
  R41a -.-> P41w
  R41b -.-> P41w
  P41w --> K41s --> P41r
  P41r -->|"yes: other nights, a limit broken"| K4x

  P41r -->|"no, after the first round"| S5s
  S5s -->|"on the ranking the answers' call made"| P41b --> R41b
  P41r -->|"no, after the second round"| S5v
```

## Step 5: research

```mermaid
sequenceDiagram
  actor Rider
  participant Planner
  participant Commands
  participant Sights as research-sights
  participant Services as research-services

  Planner->>Commands: save-research-plan, the sights' topic alone
  Commands-->>Planner: the sights' quota from the day's cap, the brief
  par one message delegates the sights and asks the second round
    Planner->>Sights: the brief's path, nothing else
  and
    Planner->>Rider: ASK the meal, the services, what does not depend on research, then end the turn
    Rider-->>Planner: their answers
  end
  Sights-->>Commands: a result in the inbox
  Planner->>Commands: save-worker-result for the sights
  Note over Planner,Rider: back while the question is open: saved, told at the head of the next message
  Planner->>Commands: apply-change: the answers, the day ranked as it now stands
  Planner->>Commands: save-research-plan, the services' topic alone
  Commands-->>Planner: what the sights' plan left of the day's cap, the brief
  Planner->>Services: the brief's path, nothing else
  Services-->>Commands: a result in the inbox
  Planner->>Commands: save-worker-result for the services, then merge-research once
  Commands-->>Planner: one candidate per place, named from the merge
  opt a contradiction, a reduced visit, a day to fill, an added place unplaced, a sourced duration, a floor
    Planner->>Commands: fit-stops for the fill
    Planner->>Rider: one message, phrased so that ok is an answer
    Rider-->>Planner: yes or no per item
    Note over Planner,Commands: a yes is one apply-change
  end
```

## Steps 6–9: the adjustment, the save, validation and the report

§7 runs on `validate-plan`'s figures (0.63.1, D-108): the planner judges
the days as a sequence, and the rider hears the plan, the checks' outcome and
the judgement in one message.

```mermaid
flowchart TB
  subgraph R["Rider"]
    R6[/"§6 ASK an only shop removed, a visit longer than its break, a detour longer than its stop"/]
    R9[/"the plan, the checks and §7's judgement in one message, each day's end in one sentence; a partial result named as one"/]
  end
  subgraph P["Planner"]
    P6["§6 the adjustment draft: decline, settle or move each break, with the reason"]
    P6q{"§6 a question in the response's issues?"}
    P6r["§6 read the answer"]
    P7["§9 the plan's draft and one judgement per day: the area named (none on the last), why the day ends there"]
    P8["§8 fix the plan, never a check"]
    P7r["§7 judge the trip on the verdict's figures; a change found proposed, never applied"]
    P9["§9 write the report's prose: intro, decisions, judgement, left out"]
    P9p["§10 present the plan"]
  end
  subgraph K["Commands"]
    K6["§6 adjust-variant"]
    K6q["§6 query-break"]
    K7["§9 save-plan"]
    K8{"§8 validate-plan"}
    K9["§9 export-days · save-report"]
  end

  P6 --> K6 --> P6q
  K6q -.-> P6
  P6q -->|"yes"| R6
  R6 -.-> P6r
  P6r -->|"a longer visit: a request line, apply-change"| P4(["step 4"])
  P6r -->|"undo, or kept"| P6
  P6q -->|"no"| P7 --> K7 --> K8
  K8 -->|"exit 3"| P8 --> K7
  P8 -->|"a constraint must change, or still failing: a partial result"| P9p
  K8 -->|"exit 0"| P7r --> K9 --> P9 --> P9p --> R9
```

## Step 10: a correction, and the close

```mermaid
sequenceDiagram
  actor Rider
  participant Planner
  participant Commands

  Planner->>Rider: ASK accept the saved plan?
  alt a change
    Rider->>Planner: the change
    Planner->>Commands: apply-change: the amendment, its readings
    Commands-->>Planner: the days against the last saved plan's stops, the choice repeated or left to the planner
    opt a planned place re-applicable or out of reach, a stop's minutes changed
      Planner->>Rider: ASK which planned stops to keep, the break's options and a stop of their own among them
      Note over Planner,Rider: the question ends the turn
      Rider-->>Planner: their choice
    end
    Planner->>Commands: a selection where the call stopped, then adjust-variant, a kept place as a settle
    Planner->>Commands: save-plan, validate-plan, export-days, save-report
    Planner->>Rider: TELL what changed, what was kept, what it exposed, then ASK accept again
  else accepted, or abandoned
    Rider->>Planner: acceptance of the last saved plan, a partial result included
    Planner->>Commands: export_dialogue.py, then close-run
  end
```

## Work that goes on while the rider answers

What the skill runs in the background, against procedure.md's
§ *What waits on each answer*.

| While the rider | The skill runs | The procedure asks for |
| --- | --- | --- |
| reads the request back (§1) | `inspect-route`, `find-places-along-route`'s first pass | the same: §2 and §3 beside §1 |
| weighs the nights (§4) | `prefetch-references --early`: day 1's likely sights without a link, searched for | none: the harness's own (D-80c) |
| waits for §4.1's first round | `prefetch-references`: the picks, then the readings and `fit-stops` prepared while the alternatives are searched for | the prefetch before the round |
| answers §4.1's second round and what research does not decide | the sights worker | the same (§5, D-98) |

# Over several days

Drawn from .claude/skills/plan-trip/SKILL.md at package 0.63.0, 2026-12-14,
after the day loop (D-106) was written into it, its commands as of 1.5.2; the procedure's multi-day
form is [procedure.md](procedure.md) § *Over several days*, D-103 to D-109.
A command is in `code`; a behaviour the code still lacks is tagged **[Gn]**,
listed under § *What the code lacks*.

## Overview

The outline and the pin once, then each day in order, its workers running
while the rider answers about the next day, then the trip saved, judged and
validated once.

```mermaid
flowchart TB
  subgraph RIDER["Rider"]
    direction TB
    Y1[/"1 the opening: the count and how firm, a day's own limit, the daily time frame where none is stated, its own question, the gaps"/]
    Y4[/"2 the outline: a starting split, per night the nearest other area either side with its facts, one recommended · no count stated: the counts first, in a line each"/]
    Y4p[/"the rider pins each night, or names another area"/]
    YD[/"each day: its rounds, then what its research found, one day per message (§ Messages)"/]
    YW[/"a pinned night would move: ASK the ways out, an unstated buffer first, another split last"/]
    Y9[/"the plan, the checks, the judgement across the days, a change proposed · ASK accept?"/]
  end

  subgraph RUN["Planner, running each step's commands"]
    direction TB
    K0["0 · new-run"]
    K1["1 §1 · save-request: a day's own limits"]
    K23["2, 3 §2, §3 · inspect-route · find-places-along-route, first group then the rest"]
    K31["3.1 §3.1 · apply-change: the readings, a locked day end read as a day and an area"]
    K4o["4 §4 · the same call: the outline · propose-stages --splits for a split the rider weighs"]
    K4p["4 §4 · apply-change: the pins as locked lines, quoting the rider, and the split between them · apply-change: the selection, every day ranked"]
    K5a["5a §5 · prefetch-references --day N, both parts, every day"]
    subgraph DAY["day N, in order: day 1 first, named after the pin; a request about a later day answered in its own turn"]
      direction TB
      D41["4.1 §4.1 · fit-stops · apply-change: a trip's answer applied to later days, ranked again only for the days it reaches · a day with no deadline: its time frame its own question, day_end_time a starting figure, never stored"]
      D5["5 §5 · save-research-plan for day N · research-sights, then research-services, briefed for what the trip's research lacks · merge-research: the trip's research, a day still being researched named · query-research --day N"]
      D6["6 §6 · adjust-variant for day N, the earlier days' adjustments kept: the evening at its area, half the overnight detour"]
    end
    K7["7 §9 · save-plan, a judgement per day"]
    K78["8 §7 code's figures across the days and the judgement · §8 validate-plan: each pin a boundary"]
    K9["9 §9 · export-days · save-report"]
    K10["10 §10 · the days the change reaches, under the pins, said by apply-change · close-run"]
  end

  Y1 -.-> K1
  K0 --> K1 & K23
  K1 & K23 --> K31 --> K4o -.-> Y4 -.-> Y4p
  Y4p -.->|"a night moved"| K4o
  Y4p -.->|"pinned"| K4p --> K5a --> D41 --> D5 --> D6
  D41 & D5 -.-> YD -.-> D41
  D6 -->|"the next day"| D41
  D41 & D6 -.->|"a day cannot hold it"| YW
  YW -.->|"a way inside the day"| D41
  YW -.->|"another split"| K4o
  D6 -->|"the last day"| K7 --> K78 --> K9 -.-> Y9
  K78 -.->|"a pinned night would move"| YW
  Y9 -.->|"a correction, or a proposed change accepted"| K10
  K10 -->|"one day"| D41
  K10 -->|"the pace"| K4p
  K10 -->|"the count, the track"| K4o
```

## Messages: three days, one day per message

The skill's form (owner, 2026-12-14: one day per message; D-106), to be
measured on the closing run, which broke the order (day 2 first, for the
rider's shortlist; owner, 2026-12-15: a request about a later day is
answered in that day's turn). A message is about one day: its first round,
its second round with its sights worker delegated, then what its research
found where that asks something; findings that ask nothing are one line at
the head of the next message. A result that returns while a question is open is
saved and waits for the answer (D-98). A day's services worker runs while the rider
answers the next day's first round, so the rider waits on a worker only
after the last day's second round. Two messages a day before the plan, and
a third where a day's research asks something.

```mermaid
sequenceDiagram
  actor Rider
  participant Planner
  participant Commands
  participant Sights as research-sights
  participant Services as research-services

  Planner->>Rider: 1 the opening, the gaps ASKED
  Rider-->>Planner: answers
  Planner->>Commands: save-request, then apply-change with the readings: the outline
  Planner->>Rider: 2 the outline, one split recommended
  Rider-->>Planner: the pins
  Planner->>Commands: apply-change: the pins; apply-change: the selection, days 1, 2, 3 ranked
  Planner->>Commands: prefetch-references --day 1, 2, 3, the picks and the alternatives of each
  Planner->>Rider: 3 day 1, first round
  Rider-->>Planner: answers
  par
    Planner->>Sights: day 1's brief
  and
    Planner->>Rider: 4 day 1, second round
    Rider-->>Planner: answers
  end
  par
    Planner->>Services: day 1's brief
  and
    Planner->>Rider: 5 day 2, first round: what the trip's answers gave it told, the rest asked
    Rider-->>Planner: answers
  end
  Planner->>Commands: save-worker-result, merge-research: day 1's results into the trip's research
  Planner->>Rider: 6 what day 1's research found, where it asks something (else a line at the head of 7)
  Rider-->>Planner: answers
  Planner->>Commands: adjust-variant for day 1
  par
    Planner->>Sights: day 2's brief
  and
    Planner->>Rider: 7 day 2, second round
    Rider-->>Planner: answers
  end
  Note over Planner,Rider: day 3 the same way: its first round while day 2's services run, day 2's findings, day 3's second round
  Planner->>Services: day 3's brief
  Planner->>Commands: merge-research, adjust-variant for day 3
  Planner->>Rider: what day 3's research found, where it asks something
  Planner->>Commands: save-plan, validate-plan (the figures across the days), export-days, save-report
  Planner->>Rider: the plan, the checks, the judgement · ASK accept?
```

## What the skill may shape, and what it may not

Procedure § How to read a step, *What a harness may shape*.

| The skill's to shape | Fixed by the procedure |
| --- | --- |
| One day per message, what another day's research found that asks nothing a line at the head of the next (owner, 2026-12-14) | The rider pins the split (D-103); the planner recommends, never picks |
| A round with nothing left to ask told inside the next message | The days in order, each day's two rounds before its research (D-106) |
| Every day's ranking and prefetch run at once after the pin; one day's workers beside another's | A topic asked across every day in one message (rejected, D-106) |
| Whether the outline and a derived count's question go in one message or two | A pinned night moved only by the rider; a change §7 or §8 finds proposed, never applied (D-103) |
| How each day's figures are shown: a table, a sentence per day | §7 beside §8, shown with the plan (D-108) |
| Three days of stops in one message: not taken, since a day's round asks about its own stops when its research is next | A correction recomputing only the days it reaches (D-103) |

## What the code lacks

Each gap is a planned change to the code. G1, G2 and G11 are built and G3 settled (2026-12-12), G4 and G8 built (2026-12-13), G5, G6, G7 and G12 built (2026-12-14), G9 built (0.63.1), G10 built (0.63.2, 0.63.3): the rows say so.

| Gap | The step | Today | Needed |
| --- | --- | --- | --- |
| G1 | §4 the outline | *Built (2026-12-12):* each offered count's starting split, per night the nearest other area either side with both days' loads; up to three splits the rider names (`--splits`); the full assessment only once every night is pinned | — (D-104) |
| G2 | §3.1, §4 the pin | *Built (2026-12-12):* a locked "Day 2 ends in X" read as a day's end, resolved to an area or a position; the split computed between the pinned ends; a pinned day over a hard limit returned flagged, never moved | — (D-103) |
| G3 | §4 `select-variant` | *Settled (2026-12-12):* with every night pinned there is one split; `select-variant` records the choice between it and its area-based copy, the pins reached through the proposal's row | — (D-59) |
| G4 | §1 `save-request` | *Built (2026-12-13):* every limit with a day's value overriding the trip's, in `day_terms` | — (D-105) |
| G5 | §5a | *Built (2026-12-14):* `rank-candidates`, `prefetch-references`, `query-ranking` and `query-research` by `--day`, each day's rankings their own series; called once per day after the pin; *built (2026-12-22):* `rank-candidates` and `query-ranking` take `--day` repeated, each day still its own ranking, after four runs ranked their days in bursts of 6 to 9 calls | — |
| G6 | §5 `save-research-plan` | *Built (2026-12-14):* a plan per day, each reading its day's ranking and held to its day's cap; a result saved against the brief it names | — (MD-3, MD-4) |
| G7 | §5 `merge-research` | *Built (2026-12-14):* the trip's one store: each merge joins every saved result and names each plan with a topic still being answered (D-71, amended 2026-12-15); a dated claim merged per date; `adjust-variant` holds back only the open day | — (D-71, D-109) |
| G8 | §6 `fit-stops`, `adjust-variant` | *Built (2026-12-13):* a stop in the area a day ends in placed as its evening, its part of the day from the rider's words, else the area, else the kilometre; the overnight detour half on each day | — (D-107, MD-8) |
| G9 | §7 | no figures across days; the skill excludes §7 | per day the load against its start, interests and stops kept, where it ends; on one day too (D-108). *Built (0.63.1):* in `validate-plan`, recorded with the verdict and laid out in the report |
| G10 | §10 | a correction proposes the whole trip again | the days the change reaches recomputed under the pins, the rest kept, each stop naming the date and plan version its research was done for (D-109); a stop on a new date read again against its schedule from. *Built (0.63.2):* `propose-stages` returns `reach`, the fields changed, the days they reach, the days that differ and those kept; the pins keep the rest. *Built (0.63.3):* the report marks each researched stop with the date and research plan its research was done for, a schedule read for a new date, and names the days a revised plan changed |
| G11 | §8 `validate-plan` | *Built (2026-12-12):* `pins_are_boundaries`, each pinned night the plan's boundary, or reported | — (MD-6's test) |
| G12 | §5 `rank-candidates`, `save-research-plan`, the briefs | *Built (2026-12-14):* a place's day as D-107 reads it, a place in a night's area ranked on the arriving day and briefed once for both dates; a claim settled for one date asked again for another; a schedule asked for, kept with `hours` and read again for another date (worker trials run) | — (D-109) |
