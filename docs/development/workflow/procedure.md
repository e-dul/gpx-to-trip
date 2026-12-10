# The procedure, one day

Part of [the planning workflow as diagrams](index.md), whose notation it
uses; [skill.md](skill.md) is the other half, meant to be read beside it.

Drawn from procedure 1.9v (docs/trip-planning/procedure/), 2026-12-10.

## Overview

One node per step, and every point where the rider meets the run.

```mermaid
flowchart TB
  subgraph RIDER["Rider"]
    direction TB
    X0[/"the track and the request, in their words"/]
    X1[/"§1 TELL what the planner can use and what discovery leaves out · ASK the critical gaps"/]
    X2[/"§2 ASK the track is unusable, or not the trip described"/]
    X31[/"§3.1 ASK a name not resolved, plausible candidates as options"/]
    X4[/"§4 ASK no variant meets every hard limit"/]
    X41[/"§4.1 one exchange: each day's stops, then research's selection, the readings, the room, the floors"/]
    X5a[/"§5 ASK while the workers run: what research does not decide"/]
    X5b[/"§5 after the merge: contradictions, the fill's proposal, added places, a boundary research undermined"/]
    X6[/"§6 ASK an only shop left to no stop, a visit longer than its break, a reduced visit no source priced"/]
    X78[/"§7 or §8 TELL a conflict or a partial result"/]
    X9[/"the saved plan presented: accept, correct, or abandon"/]
    X10[/"§10 ASK which stops to keep, before the selection"/]
  end

  subgraph RUN["The run"]
    direction TB
    S0["open the run"]
    S1["§1 establish the request"]
    S2["§2 inspect the route"]
    S3a["§3 discover: kinds every day rests on"]
    S3b["§3 discover: kinds the request asks for"]
    S31["§3.1 resolve what the rider named"]
    S4["§4 propose stages, choose a variant"]
    F["§5's first stages: cut, order, prefetch"]
    S41["§4.1 ask the rider before research"]
    S5["§5 research: plan, briefs, workers, merge"]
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
  S1 --> S3b
  S1 & S2 & S3a & S3b --> S31
  S31 --> S4 --> F --> S41 --> S5 --> S6 --> S7 --> SV --> S8 --> S9

  S1 -.-> X1 -.-> S1
  S2 -.-> X2 -.-> S1
  S31 -.-> X31 -.-> S31
  S4 -.-> X4 -.->|"a new request version"| S4
  S41 -.-> X41 -.->|"a request version or a note"| S5
  S5 -.-> X5a -.-> S5
  S5 -.-> X5b
  X5b -.->|"a yes: request lines, proposed again"| S4
  X5b -.->|"no change"| S6
  S6 -.-> X6
  X6 -.->|"a longer visit: a request line"| S4
  S7 -.->|"another candidate set, once"| S4
  S8 -.->|"revised within the constraints"| S6
  S8 -.->|"restaged, once"| S4
  S7 & S8 -.-> X78
  S9 -.-> X9
  X9 -->|"accept or abandon"| C
  X9 -->|"a correction"| S10
  S10 -.-> X10 -.-> S4
  S10 -.->|"re-enter at the earliest step the change affects"| S1
```

## §0–§3.1: the request, the route and the places

§2 and §3's first pass read nothing the rider wrote, so they start with the
track, beside §1. §3's pass for kinds only some trips need waits on the
request (D-84).

```mermaid
flowchart TB
  subgraph R["Rider"]
    R0[/"track and request"/]
    R1[/"TELL what helps, what discovery left out · ASK the critical gaps"/]
    R2[/"ASK the track is unusable or not the trip"/]
    R3[/"ASK where a name is, or which candidate"/]
  end
  subgraph A["Planner"]
    A1["read the words: preference or hard, the kinds of place, the gaps"]
    A1g{"a gap critical?"}
    A1a["carry a labelled assumption"]
    A2{"track usable, and the trip described?"}
    A3{"pass enough, or run again?"}
    A31["read each named stop: place, position, kind, purpose"]
    A31r{"matched, doubtful or none?"}
    A31u["record it unresolved, by name"]
  end
  subgraph C["Code"]
    C0["open the run"]
    C1["read and save the request: dates, start times"]
    C2["measure the track: length, climbing, profile, findings"]
    C3a["discover the first pass"]
    C3b["discover the request's kinds"]
    C31["match the readings against the pass"]
  end

  R0 --> C0
  C0 --> A1 & C2 & C3a
  A1 --> A1g
  A1g -->|"yes"| R1
  A1g -->|"no"| A1a
  R1 -.-> A1
  A1a --> C1
  C2 --> A2
  A2 -->|"no"| R2
  R2 -.-> A1
  C1 --> C3b
  C3a & C3b --> A3
  A3 -->|"again"| C3b
  A3 -->|"enough"| A31
  A2 -->|"yes"| A31
  A31 --> C31 --> A31r
  A31r -->|"doubtful or none"| R3
  R3 -.->|"completes the request"| C1
  A31r -->|"too uncertain"| A31u
  A31r -->|"matched"| N(["§4"])
  A31u --> N
```

## §4–§4.1: the variants, the choice and the one exchange

The choice between variants is the planner's, recorded with its reason and what
each other variant gives up; it is not put to the rider (D-59). Research's
first stages (D-78: cut, order, prefetch) run before §4.1, which shows their
result.

```mermaid
flowchart TB
  subgraph R["Rider"]
    R4[/"ASK no variant meets every hard limit, the closest as figures"/]
    R41[/"one exchange: each day's stops, then what research spends on, the readings, the room, the floors"/]
  end
  subgraph A["Planner"]
    A4["order the variants, read the profile against their boundaries"]
    A4c{"a variant meets every hard limit?"}
    A4s["choose the variant, with its reason and what the others give up"]
    A41["propose the selection in the rider's terms, the fill where their words name it"]
    A41r["read the answer into the request"]
  end
  subgraph C["Code"]
    C4["day counts, variants, each day's load and stops, every hard limit checked"]
    C4s["record the selection"]
    CF["per topic: cut, order, prefetch the references"]
    C41["the room, the floors, the readings, what a draft of stops costs"]
    CR["a request version"]
  end

  C4 --> A4 --> A4c
  A4c -->|"none"| R4
  R4 -.->|"the rider's decision"| CR
  CR -.->|"proposed again"| C4
  A4c -->|"yes"| A4s --> C4s --> CF --> C41 --> A41 --> R41
  R41 -.-> A41r --> CR
  A41r -->|"kept as it was: a note"| N(["§5"])
  CR --> N
```

The one exchange (§4.1's *Done when*) holds, in this order: each selected
day's stops, then the selection research would spend on (both topics), every
reading the proposal lists (a stop whose place does not serve its purpose, a
meal in a food gap, a stretch's only shop), every day whose room is put to the
rider, every day below a floor (its breaks asked, its food told), and a day
ending after dusk (told).

## §5: research

```mermaid
sequenceDiagram
  actor Rider
  participant Planner
  participant Code
  participant Sights as Sights worker
  participant Services as Services worker

  Planner->>Code: the research plan, from the selection §4.1 agreed
  Code-->>Planner: the budget per topic, a cap per candidate, a brief per topic
  Note over Code: a topic with no candidates gets no brief, its outcome recorded
  par both briefs in one step
    Planner->>Sights: the sights brief
  and
    Planner->>Services: the services brief
  and
    Planner->>Rider: ASK what does not depend on research (D-98)
    Rider-->>Planner: fallback lengths, the spread of stops, open choices
  end
  Sights-->>Planner: a result, its sources and spend
  Services-->>Planner: a result, its sources and spend
  Planner->>Code: each result through the boundary, then the merge
  Code-->>Planner: the merged candidates, joined on the discovered place
  opt a contradiction, a day to fill, an added place unplaced, a boundary undermined
    Planner->>Rider: one message, each with its figures from code
    Rider-->>Planner: yes or no per item
    Note over Planner,Code: a yes is request lines, a request version, and §4 proposes again
  end
```

## §6–§9: the schedule, the review, validation and the report

The one revision loop: §7 and §8 may each send planning back to §4 once (§7's
bound); past that, a partial result with the conflict stated.

```mermaid
flowchart TB
  subgraph R["Rider"]
    R6[/"ASK an only shop left to no stop, a visit longer than its break, a reduced visit no source priced"/]
    R78[/"TELL a conflict, or a partial result naming its gaps"/]
    R9[/"the saved plan, the report"/]
  end
  subgraph A["Planner"]
    A6["keep, decline, settle or move each break, with the reason"]
    A7{"§7: a sound trip?"}
    A8{"§8: a check failed"}
    A9["what the report foregrounds"]
  end
  subgraph C["Code"]
    C6["recompute the variant: durations, totals, finish times"]
    CV["save a plan version"]
    C8["the checks and the verdict"]
    C9["the report's template and the exports"]
  end

  A6 --> C6
  C6 -.-> R6
  R6 -.->|"a longer visit: a request line"| P4(["§4"])
  C6 --> A7
  A7 -->|"accept"| CV
  A7 -->|"another candidate set, once"| P4
  A7 -->|"stop"| R78
  CV --> C8
  C8 -->|"pass"| A9 --> C9 --> R9
  C8 -->|"fail"| A8
  A8 -->|"revise within the constraints"| A6
  A8 -->|"restage, once"| P4
  A8 -->|"a constraint must change"| R78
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

A1's smaller groups and work going on beside a question rest on this: for each
question, the work that cannot start before the answer, and the work that does
not depend on it. Read from the steps' *Takes*.

| Question | Waits on the answer | Goes on meanwhile |
| --- | --- | --- |
| §1 a critical gap | §3's pass for the request's kinds, §3.1, everything after | §2, §3's first pass |
| §2 the track unusable or not the trip | everything | nothing that spends: §3's first pass is cheap and bounded |
| §3.1 a name not resolved | §4 for that stop; a stop carried unresolved does not wait | §3's further passes |
| §4 no variant meets the hard limits | the selection, and all after it | nothing: every later step reads a variant |
| §4.1 the one exchange | §5's research plan | nothing the procedure names; the funnel's first stages ran before it |
| §5 what research does not decide | §6 for the items it names | the workers (D-98: asked while they run) |
| §5 after the merge | §6 for the days it names; a yes, §4 | nothing the procedure names |
| §6 an only shop, a longer visit, an unpriced reduced visit | the save of that day | the other days' adjustment |
| §10 which stops to keep | the selection | nothing: the question ends the turn |

## Seen while drawing, for A4

- **§4.1 is one exchange by its *Done when*.** Every question of the step is
  asked together, before any research, so the rider meets them at once: the
  pattern the owner names in A1 ("asks me about 3-4 things at same time").
  Whether they can be split, and what could go on meanwhile, is the
  procedure's to answer: the table above says nothing does today.
- **Save before validate is the procedure's own order.** §9's *Takes* says a
  version is saved before §8 can validate it; the procedure numbers the steps
  §8 then §9, and the skill numbers them save (7) then validate (8). A
  difference of numbering, not of order.
- **§5's first stages run before §4.1.** The cut, the order and the prefetch
  (D-78) are research's, and §4.1 takes their result; the step table lists §5
  after §4.1.
- **§7 sits between §6 and the save**, and the skill runs none of it; with it
  the loop back to §4 is bounded once from §7 and once from §8.
- **A §5 or §6 yes goes back to §4.** A request line with its minutes makes §4
  propose again (procedure §5 and §6; the skill's 5c and 6 run the stop
  resolution, the proposal and the selection again). The owner, 2026-12-10:
  "stages after research are outdated imho", not yet analysed. To settle in
  A4: whether a line agreed after research reaches the day as an adjustment
  of the selected variant (§6) rather than a new proposal, and what that
  costs D-85 (a line's minutes enter the day once, from the request). Open
  either way: whether a new selection is then the rider's to see or the
  planner's to keep.
