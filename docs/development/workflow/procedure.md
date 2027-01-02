# The procedure

One day first, then over several days (§ *Over several days*).

# One day

Part of [the planning workflow as diagrams](index.md), whose notation it
uses; [skill.md](skill.md) is the other half, meant to be read beside it.

Drawn from procedure 1.9v (docs/trip-planning/procedure/), 2026-12-10, and
updated with its changes the same day (§1's opening, §4.1's two rounds, §5's
research per topic, §6's questions) and on 2026-12-11 (§7 beside §8 on the
saved plan, a change it finds proposed to the rider, the restaging bound
gone; D-103, D-108). It matches procedure 1.11v: slice 13's check against
the skill (2026-12-29) changed no step's flow drawn here.

## Overview

One node per step, and every point where the rider meets the run.

```mermaid
flowchart TB
  subgraph RIDER["Rider"]
    direction TB
    X0[/"the track and the request, in their words"/]
    X1[/"§1 the opening, not waiting for discovery: what the planner can use · read back and the gaps ASKED, one thing each, where something is open, else one line · what discovery leaves out, once it returns"/]
    X2[/"§2 ASK the track is unusable, or not the trip described"/]
    X31[/"§3.1 ASK a name not resolved, plausible candidates as options"/]
    X4[/"§4 ASK no variant meets every hard limit"/]
    X41a[/"§4.1 first round, the sights: each day's stops, sights research's selection, a rider's stop's place or length, the room and the fill, dusk told"/]
    X41b[/"§4.1 second round, while sights research runs: the meal, the supplies gaps and an only shop, services research's selection, what research does not decide"/]
    X5b[/"§5 after the merge: contradictions, a reduced visit with both forms, the fill's proposal, added places, the floors, a boundary research undermined"/]
    X6[/"§6 ASK an only shop left to no stop, a visit longer than its break, a detour longer than its stop"/]
    X78[/"§7 or §8 ASK a change proposed, its yes a correction · TELL a conflict or a partial result"/]
    X9[/"the saved plan presented with the checks' outcome and §7's judgement: accept, correct, or abandon"/]
    X10[/"§10 ASK which stops to keep, before the selection"/]
  end

  subgraph RUN["Planner, running each step: its judgement and code's calculations"]
    direction TB
    S0["open the run"]
    S1["§1 establish the request"]
    S2["§2 inspect the route"]
    S3a["§3 discover, first part: what the nights are chosen from"]
    S3b["§3 discover, second part: nature and rest, and kinds the request asks for"]
    S31["§3.1 resolve what the rider named"]
    S4["§4 propose stages, choose a variant"]
    F["§5's first stages: cut, order, prefetch"]
    S41a["§4.1 first round"]
    S5s["§5 sights research"]
    S41b["§4.1 second round"]
    S5v["§5 services research"]
    S5m["§5 merge"]
    S6["§6 assemble the schedule"]
    S7["§7 review the trip as a whole"]
    SV["§9 save a plan version"]
    S8["§8 validate"]
    S9["§9 report"]
    S10["§10 handle the correction"]
    C(["close the run"])
  end

  X0 --> S0
  S0 --> S1 & S2 & S3a
  S1 & S3a --> S3b
  S1 & S2 & S3a --> S31
  S3b -->|"before any break"| S4
  S31 --> S4 --> F --> S41a --> S5s --> S5m
  S41a --> S41b --> S5v --> S5m
  S5m --> S6 --> SV --> S7 & S8
  S7 & S8 --> S9

  S1 -.-> X1 -.-> S1
  S2 -.-> X2 -.-> S1
  S31 -.-> X31 -.-> S31
  S4 -.-> X4 -.->|"a new request version"| S4
  S41a -.-> X41a -.->|"a stop line changed: proposed again"| S4
  S41b -.-> X41b -.->|"a stop line changed: proposed again"| S4
  S5m -.-> X5b
  X5b -.->|"a yes: request lines, proposed again"| S4
  X5b -.->|"no change"| S6
  S6 -.-> X6
  X6 -.->|"a longer visit: a request line"| S4
  S8 -.->|"revised within the constraints"| S6
  S7 & S8 -.-> X78
  X78 -.->|"a yes: a correction"| S10
  S9 -.-> X9
  X9 -->|"accept or abandon"| C
  X9 -->|"a correction"| S10
  S10 -.-> X10 -.-> S4
  S10 -.->|"re-enter at the earliest step the change affects"| S1
```

## §0–§3.1: the request, the route and the places

§2 and §3's first pass read nothing the rider wrote, so they start with the
track, before §1. The pass has two parts: the nights are shown from the first,
and breaks wait for the second. What only some trips need waits on the request
(D-84).

```mermaid
flowchart TB
  subgraph R["Rider"]
    R0[/"track and request"/]
    R1[/"the opening, not waiting for discovery: what helps · the read-back and the critical gaps ASKED, one thing each, or one line where nothing is open · what discovery left out, once it returns"/]
    R2[/"ASK the track is unusable or not the trip"/]
    R3[/"ASK where a name is, or which candidate"/]
  end
  subgraph A["Planner"]
    A0["open the run; start §2 and §3's first pass beside §1"]
    A1["read the words: preference or hard, the kinds of place, the gaps"]
    A1g{"a gap critical?"}
    A1a["carry a labelled assumption"]
    A2{"track usable, and the trip described?"}
    A3{"pass enough, or run again?"}
    A31["read each named stop: place, position, kind, purpose, the places to see during it"]
    A31r{"matched, doubtful or none?"}
    A31u["record it unresolved, by name"]
  end
  subgraph C["Code"]
    C0["open the run"]
    C1["read and save the request: dates, start times"]
    C2["measure the track: length, climbing, profile, findings"]
    C3a["discover the first part: stays, towns, food, shops, sights"]
    C3b["discover the second part, and the request's kinds"]
    C31["match the readings against the pass"]
    C31l["look up a named place the pass lacks, by its name alone"]
  end

  R0 --> A0 --> C0
  A0 --> C2 & C3a & A1
  A1 --> A1g
  A1g -->|"yes"| R1
  A1g -->|"no"| A1a
  R1 -.-> A1
  A1a --> C1
  C2 --> A2
  A2 -->|"no"| R2
  R2 -.-> A1
  C1 & C3a --> C3b
  C3a --> A3
  A3 -->|"again"| C3b
  A3 -->|"enough"| A31
  A2 -->|"yes"| A31
  A31 --> C31 --> A31r
  A31r -->|"doubtful"| R3
  A31r -->|"a named place, none matched"| C31l
  C31l -->|"found"| C31
  C31l -->|"several, or none"| R3
  R3 -.->|"completes the request"| A1
  A31r -->|"too uncertain"| A31u
  A31r -->|"matched"| N(["§4"])
  A31u --> N
```

## §4–§4.1: the variants, the choice and the two rounds

The choice between variants is the planner's, recorded with its reason and what
each other variant gives up; it is not put to the rider (D-59). Code orders
the variants, those meeting every hard limit first. Research's first stages
(D-78: cut, order, prefetch) run before §4.1, which shows their result. Each
round's answers that change a stop line make §4 propose again before the
research the round bears on.

```mermaid
flowchart TB
  subgraph R["Rider"]
    R4[/"ASK no variant meets every hard limit, the closest as figures"/]
    R41a[/"first round: each day's stops, then sights research's selection, a town's sights where time is wanted and none named, a rider's stop, what is at a rest stop, the room and the fill, dusk told"/]
    R41b[/"second round: the meal's place and length, the supplies gaps, an only shop, services research's selection, what research does not decide"/]
  end
  subgraph A["Planner"]
    A4["read the profile against the variants' boundaries"]
    A4c{"a variant meets every hard limit?"}
    A4s["choose the variant, with its reason and what the others give up; state the buffer as the rider's to change"]
    A41a["propose the sights' selection in the rider's terms, the fill where their words name it"]
    A41w["read the answer into the request"]
    A41r{"an answer changed a stop line?"}
    A41b["propose the services' selection on the day as it now stands"]
  end
  subgraph C["Code"]
    C4["day counts, variants ordered, each day's load and stops, every hard limit checked"]
    C4s["record the selection"]
    CF["per topic: cut, order, prefetch the references"]
    C41["the room, the readings, what a draft of stops costs"]
    CR["a request version"]
    S5s(["§5 sights research"])
    S5v(["§5 services research"])
  end

  C4 --> A4 --> A4c
  A4c -->|"none"| R4
  R4 -.-> A41w
  R4 -.->|"the split kept, in their words: a partial result"| A4s
  A4c -->|"yes"| A4s --> C4s --> CF --> C41 --> A41a --> R41a
  R41a -.-> A41w
  R41b -.-> A41w
  A41w --> CR --> A41r
  A41r -->|"yes, or a changed limit: proposed again, ranked again"| C4
  A41r -->|"no, after the first round"| S5s
  S5s --> A41b --> R41b
  A41r -->|"no, after the second round"| S5v
```

## §5: research

Each topic is researched once, after its round; the longest research, the
sights', starts first.

```mermaid
sequenceDiagram
  actor Rider
  participant Planner
  participant Code
  participant Sights as Sights worker
  participant Services as Services worker

  Planner->>Code: the sights' research plan, from the first round
  Code-->>Planner: the sights' budget, a cap per candidate, the brief
  par the sights researched while the rider answers
    Planner->>Sights: the sights brief
  and
    Planner->>Rider: ASK the second round, and what does not depend on research (D-98)
    Rider-->>Planner: the meal, the services, fallback lengths, open choices
  end
  Planner->>Code: the services' research plan, on the day the second round left
  Code-->>Planner: the services' budget, what the sights' plan left of the cap, the brief
  Planner->>Services: the services brief
  Sights-->>Planner: a result, its sources and spend
  Services-->>Planner: a result, its sources and spend
  Note over Planner,Rider: back while a question is open: recorded, told at the head of the next message (D-98)
  Planner->>Code: each result through the boundary, then one merge
  Code-->>Planner: the merged candidates, joined on the discovered place
  opt a contradiction, a reduced visit, a day to fill, an added place unplaced, a floor, a boundary undermined
    Planner->>Rider: one message, each with its figures from code
    Rider-->>Planner: yes or no per item
    Note over Planner,Code: a yes is request lines, a request version, and §4 proposes again
  end
```

## §6–§9: the schedule, the review, validation and the report

§7 and §8 both read the saved plan and may run together; the rider hears the
plan, the checks' outcome and the judgement in one message (D-108). A change
either finds beyond a revision within the constraints is proposed to the
rider, and their yes is a correction (§10, D-103); there is no restaging
loop of the agent's own and no bound to count.

```mermaid
flowchart TB
  subgraph R["Rider"]
    R6[/"ASK an only shop left to no stop, a visit longer than its break, a detour longer than its stop"/]
    R78[/"ASK a change proposed, its yes a correction · TELL a conflict, or a partial result naming its gaps"/]
    R9[/"the saved plan, the checks' outcome, §7's judgement, the report"/]
  end
  subgraph A["Planner"]
    A6["keep, decline, settle or move each break, with the reason; the day's judgement"]
    A6q{"a question for the rider?"}
    A6r["read the answer"]
    A7{"§7: a sound trip? (on code's figures, D-108)"}
    A8{"§8: a check failed"}
    A9["write what no saved document holds"]
    A9p["present the plan"]
  end
  subgraph C["Code"]
    C6["recompute the variant: durations, totals, finish times"]
    CV["save a plan version"]
    C8["the checks and the verdict"]
    C9["the report from the plan and the run's documents, the exports"]
  end

  A6 --> C6 --> A6q
  A6q -->|"yes"| R6
  R6 -.-> A6r
  A6r -->|"a longer visit: a request line"| P4(["§4"])
  A6r -->|"kept or undone"| A6
  A6q -->|"no"| CV
  CV --> A7 & C8
  A7 -->|"nothing to change, said so"| A9
  A7 -->|"a change: proposed"| R78
  C8 -->|"pass"| C9 --> A9 --> A9p --> R9
  C8 -->|"fail"| A8
  A8 -->|"revise within the constraints"| A6
  A8 -->|"a constraint or a pinned day end must change"| R78
  R78 -.->|"a yes"| P10(["§10"])
```

## §10: a correction

```mermaid
sequenceDiagram
  actor Rider
  participant Planner
  participant Code

  Rider->>Planner: a change to the saved plan
  Planner->>Planner: what it means, which steps it touches, how far back to re-enter
  Planner->>Code: the amended request, a new version
  Planner->>Code: re-enter at the earliest step affected, carrying forward the rest
  Code-->>Planner: the new proposal compared with the last saved plan, stop by stop
  opt a place lost or out of reach, or a rider's stop with other minutes
    Planner->>Rider: ASK which stops to keep, the alternatives with them
    Note over Planner,Rider: the question ends the turn, the selection waits
    Rider-->>Planner: their choice
  end
  Planner->>Code: the selection, then §6 to §9 again
  Code-->>Planner: a new plan version, the previous one kept, revalidated
  Planner->>Rider: TELL what changed, what was kept, what the change exposed
```

## What waits on each answer

Smaller groups of questions and work going on beside a question rest on this: for each
question, the work that cannot start before the answer, and the work that does
not depend on it. Read from the steps' *Takes*.

| Question | Waits on the answer | Goes on meanwhile |
| --- | --- | --- |
| §1 a critical gap | §3's pass for the request's kinds, §3.1, everything after | §2, §3's first pass |
| §2 the track unusable or not the trip | everything | nothing that spends: §3's first pass is cheap and bounded |
| §3.1 a name not resolved | §4 for that stop; a stop carried unresolved does not wait | §3's further passes |
| §4 no variant meets the hard limits | the selection, and all after it | nothing: every later step reads a variant |
| §4.1 first round, the sights | the sights' research plan | the prefetch, before it is sent |
| §4.1 second round, the meal and the services | the services' research plan | sights research |
| §5 what research does not decide | §6 for the items it names | sights research (D-98), asked with the second round |
| §5 after the merge, the floors among it | §6 for the days it names; a yes, §4 | nothing the procedure names |
| §6 an only shop, a longer visit, a detour longer than its stop | the save of that day | the other days' adjustment |
| §10 which stops to keep | the selection | nothing: the question ends the turn |

# Over several days

Drawn from the procedure's rules for several days, 2026-12-11 (D-103 to
D-109). Not built yet: the code and the skill follow.
What a step does on one day is the drawing above; this one shows what
changes over several days.

## Overview

The outline and the pin once for the trip, then each day in order, then the
trip judged and validated once.

```mermaid
flowchart TB
  subgraph RIDER["Rider"]
    direction TB
    Y1[/"§1 the opening: a day count, how firm; a limit tied to one day; asked where a day is named and unclear; the daily time frame asked, a question of its own, where none is stated"/]
    Y4[/"§4 the outline: a starting split, per night the nearest other area either side with its facts, one recommended · with no fixed count, a line per count first"/]
    Y4p[/"the rider pins each night, or moves one: recomputed and shown again"/]
    Y41[/"day N: §4.1's two rounds; a trip's answer covers later days, told not asked"/]
    Y5[/"day N: what its research found"/]
    YW[/"a pinned day end would move: ASK the ways out inside the day (an unstated buffer first, the rider's stops' minutes, the limit last), another split among them, a night just kept last"/]
    Y78[/"the plan, the checks' outcome, the judgement across the days: accept, correct; a change proposed"/]
    Y10[/"a correction: read back once, which days it reaches · a changed day count: each day's own values read back, kept or dropped"/]
  end

  subgraph RUN["Planner and code"]
    direction TB
    T1["§1 establish the request: a day's own limits (D-105), the count's firmness (D-103)"]
    T23["§2, §3, §3.1 once for the whole route; the overnight kind fetched"]
    T4o["§4 the outline from the overnight areas (D-104)"]
    T4p["the pins recorded: the rider's locked day ends, a request version"]
    T4d["§4 the days between the pinned ends"]
    TF["every day's cut, order and prefetch (D-106)"]
    subgraph DAY["each day, in order (D-106); a request about a later day answered in its turn"]
      direction TB
      D41["§4.1 the rounds; a day with no deadline asked its time frame, its planned end a starting figure"]
      D5["§5 the day's research, a cap per day, joined into the trip's research (D-109)"]
      D6["§6 the day's schedule: a stop on the day and part the plan read (D-107)"]
    end
    TV["§9 save"]
    T78["§7 code's figures and the judgement (D-108) · §8 the checks"]
    T9["§9 the report"]
    T10["§10 the days the change reaches, under the pins"]
  end

  T1 --> T23 --> T4o
  T1 -.-> Y1 -.-> T1
  T4o -.-> Y4 -.-> Y4p
  Y4p -.->|"a day end moved"| T4o
  Y4p -.->|"pinned"| T4p --> T4d --> TF --> D41 --> D5 --> D6
  D41 -.-> Y41 -.-> D41
  D5 -.-> Y5 -.-> D6
  D41 & D6 -.->|"a day cannot hold it"| YW
  YW -.->|"a way inside the day"| D41
  YW -.->|"another split: pins released and set in the rider's words"| T4o
  D6 -->|"the next day"| D41
  D6 -->|"the last day"| TV --> T78 --> T9 -.-> Y78
  T78 -.->|"a pinned end would move"| YW
  Y78 -.->|"a correction, or a proposed change accepted"| Y10 -.-> T10
  T10 -->|"one day's change: that day"| D41
  T10 -->|"the pace: every day under the pins"| T4d
  T10 -->|"the frame: the count, the track"| T4o
```

## Where a pinned day end would move

Every point whose result would move a day end the rider pinned. Each is put
to the rider (D-103), never applied.

| Step | What would move it | Ways out besides another split |
| --- | --- | --- |
| §4.1 | a fill or an added stop the day cannot hold | fewer minutes; the stop on another day; declined |
| §5 | research finds the area without what a night needs | told and kept; another split as a correction |
| §6 | a visit asking for more than its break | its reduced form; another stop shortened |
| §7 | the trip badly spread | proposed, never applied |
| §8 | a hard limit failing on a day | a constraint the rider changes; a partial result |
| §10 | a later start, an added stop, a limit stated late | as §4.1 and §6; another split last where the rider kept the night |

## What waits on each answer, over several days

| Question | Waits on the answer | Goes on meanwhile |
| --- | --- | --- |
| §1 a day count, a day's limit | §4's outline | §2, §3's passes |
| §4 the pin | every day's rounds, research and schedule | nothing that a day end decides; §3's passes for kinds asked late |
| day N's first round | day N's sights research | every day's cut, order and prefetch; day N−1's services research, joined into the trip's |
| day N's second round | day N's services research | day N's sights research |
| what day N's research found | day N's schedule | day N+1's prefetch and ranking |
| a pinned end would move | the day it would move, and those after it where another split is taken | the days before it |
| §7's proposed change | the correction it would be | nothing: the plan stands until the rider answers |
