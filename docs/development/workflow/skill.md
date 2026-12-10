# The skill, one day

Part of [the planning workflow as diagrams](index.md), whose notation it
uses; [procedure.md](procedure.md) is the other half, meant to be read beside it.

Drawn from .claude/skills/plan-trip/SKILL.md at package 0.57.0, 2026-12-10,
and updated with slice 9f's A4 changes the same day.
Each action names the procedure step it serves; a command is in `code`. The
notes the planner appends at each step (`append-note`) are left out.

## Overview

The skill's steps 0–10, with the commands each runs.

```mermaid
flowchart TB
  subgraph RIDER["Rider"]
    direction TB
    Y0[/"the track and a sentence"/]
    Y1[/"§1 the draft read back and two or three gaps ASKED, or one line where nothing is open · what the planner can use, what discovery left out"/]
    Y2[/"§2 ASK the track not the trip described"/]
    Y31[/"§3.1 ASK where a name is, or which of several candidates"/]
    Y4[/"§4 ASK no variant meets the hard limits"/]
    Y41a[/"§4.1 first round: each day's stops, sights research's selection, a rider's stop, a rest stop told, the room and the fill, dusk told"/]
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
    K3a["3 §3 · find-places-along-route, first pass, in the background"]
    K3b["3 §3 · find-places-along-route again: overnight, extra kinds"]
    K31["3.1 §3.1 · readings · resolve-stops · settle-stop"]
    K4["4 §4 · propose-stages · select-variant"]
    K5a["5a §5 · rank-candidates · prefetch-references, the first round prepared meanwhile"]
    K41a["4.1 §4.1 first round · fit-stops · save-request --amend"]
    K5s["5a, 5b §5 · save-research-plan for the sights · research-sights"]
    K41b["4.1 §4.1 second round · rank-candidates again · save-request --amend"]
    K5v["5a, 5b §5 · save-research-plan for the services · research-services"]
    K5m["5c §5 · save-worker-result per result · merge-research once · query-research"]
    K6["6 §6 · adjust-variant · query-break"]
    K7["7 §9 · save-plan with a judgement per day"]
    K8["8 §8 · validate-plan"]
    K9["9 §9 · export-days · save-report · the two TO WRITE markers"]
    K10["10 §10 · export_dialogue.py · close-run"]
  end

  Y0 --> K0
  K0 --> K1 & K2 & K3a
  K1 --> K3b
  K2 & K3a & K3b --> K31
  K31 --> K4 --> K5a --> K41a --> K5s --> K5m
  K5s --> K41b --> K5v --> K5m
  K5m --> K6 --> K7 --> K8 --> K9 --> Y10

  K1 -.-> Y1 -.->|"save-request --amend"| K1
  K2 -.-> Y2 -.-> K1
  K31 -.-> Y31 -.->|"settle-stop"| K31
  K4 -.-> Y4 -.->|"a new request version"| K1
  K41a -.-> Y41a -.->|"answers"| K41a
  K41a -.->|"a stop line changed: resolve, propose, select again"| K31
  K41b -.-> Y41b -.->|"answers"| K41b
  K41b -.->|"a stop line changed: resolve, propose, select again"| K31
  K5m -.-> Y5b
  Y5b -.->|"a yes: save-request, then resolve, propose, select again"| K31
  Y5b -.->|"no change"| K6
  K6 -.-> Y6
  Y6 -.->|"a longer visit: a request line, resolve, propose, select again"| K31
  K8 -.->|"exit 3: fix, save, validate again"| K7
  K8 -.->|"exit 3 a constraint must change, or still failing"| Y8
  Y10 -->|"accept, or abandon"| K10
  Y10 -->|"a change"| K1
  K4 -.->|"after a correction, before select-variant"| Y10q
  Y10q -.-> K4
```

## Steps 0–3.1: the request, the route and the places

Step 0 starts steps 2 and 3 before step 1's read-back; discovery runs in the
background while the rider reads it.

```mermaid
flowchart TB
  subgraph R["Rider"]
    R0[/"the track and a sentence"/]
    R1[/"§1 the draft read back and the gaps ASKED, or one line where nothing is open · what the planner can use, what discovery left out"/]
    R2[/"§2 ASK the track not the trip described"/]
    R3[/"§3.1 ASK where a name is, or which candidate"/]
  end
  subgraph P["Planner"]
    P0["take the track, open the run"]
    P0s["start steps 2 and 3, draft the request meanwhile"]
    P1["§1 draft the request record: each value's words, assumed or open"]
    P1s{"§1 saved, or refused?"}
    P2{"§2 length and start-to-end distance against the request?"}
    P3["§3 read both responses · what discovery left out, for the opening"]
    P3e{"§3 a category empty or failed?"}
    P3s["§3 read the server's status: busy makes it unknown"]
    P31["§3.1 write the readings: name, settlement, km only where given, kind, minutes"]
    P31r{"§3.1 unresolved?"}
    P31c["§3.1 record the rider's choice"]
    P31p["§3.1 a preference: into the request's interests"]
  end
  subgraph K["Commands"]
    K0["new-run"]
    K2["§2 inspect-route"]
    K3a["§3 find-places-along-route, first pass, background"]
    K1["§1 save-request"]
    K3b["§3 find-places-along-route: what the version adds"]
    K31["§3.1 resolve-stops"]
    K31s["§3.1 settle-stop"]
  end

  R0 --> P0 --> K0 --> P0s
  P0s --> K2 & K3a & P1
  P1 --> R1
  R1 -.-> P1s
  P1s -->|"save"| K1
  K1 -->|"refused: ask, never invent the quote"| P1
  K1 -->|"multi-day or extra kinds"| K3b
  K2 --> P2
  P2 -->|"a mismatch"| R2
  R2 -.-> P1s
  K2 & K3a & K3b --> P3 --> P3e
  P3e -->|"yes"| P3s --> P31
  P3e -->|"no"| P31
  K1 --> P31
  P31 --> K31 --> P31r
  P31r -->|"clearly one"| K31s
  P31r -->|"several plausible, or none"| R3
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
    R41a[/"§4.1 first round: each day's stops, sights research's selection with first lines, a rider's stop, a rest stop told, the room priced, dusk told"/]
    R41b[/"§4.1 second round: the meal, the services' selection, an only shop, what research does not decide"/]
  end
  subgraph P["Planner"]
    P4x["§4 take the conflict to the rider, the closest miss"]
    P4["§4 read each day from the response: clock times, issues, the buffer stated as the rider's to change"]
    P4s["§4 choose: the variant, the reason, what each other gives up"]
    P41a["§4.1 the sights' selection from the ranking, the fill where the rider's words name it"]
    P41w["§4.1 read the answer into an amendment"]
    P41r{"§4.1 an answer changed a stop line?"}
    P41b["§4.1 the services' selection on the day as it now stands"]
  end
  subgraph K["Commands"]
    K4["§4 propose-stages"]
    K4x{"exit 3?"}
    K4s["§4 select-variant"]
    K5r["§5 rank-candidates, per day"]
    K5f["§5 prefetch-references, background"]
    K41f["§4.1 fit-stops"]
    K41s["§4.1 save-request --amend"]
    K31["§3.1 resolve-stops, or settle-stop"]
    S5s(["step 5: the sights' plan and worker"])
    S5v(["step 5: the services' plan and worker"])
  end

  K4 --> K4x
  K4x -->|"yes"| P4x --> R4
  R4 -.-> P41w
  K4x -->|"no"| P4 --> P4s --> K4s --> K5r --> K5f
  K5r --> K41f
  K5f & K41f --> P41a --> R41a
  R41a -.-> P41w
  R41b -.-> P41w
  P41w --> K41s --> P41r
  P41r -->|"yes, or a changed limit"| K31 --> K4
  P41r -->|"no, after the first round"| S5s
  S5s --> K5r
  K5r -->|"ranked again for the second round"| P41b --> R41b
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
  Commands-->>Planner: the sights' quota from the run's cap, the brief
  par one message delegates the sights and asks the second round
    Planner->>Sights: the brief's path, nothing else
  and
    Planner->>Rider: ASK the meal, the services, what does not depend on research, then end the turn
    Rider-->>Planner: their answers
  end
  Sights-->>Commands: a result in the inbox
  Planner->>Commands: save-worker-result for the sights
  Planner->>Commands: save-request, then rank-candidates on the day as it now stands
  Planner->>Commands: save-research-plan, the services' topic alone
  Commands-->>Planner: what the sights' plan left of the cap, the brief
  Planner->>Services: the brief's path, nothing else
  Services-->>Commands: a result in the inbox
  Planner->>Commands: save-worker-result for the services, then merge-research once
  Commands-->>Planner: one candidate per place, named from the merge
  opt a contradiction, a reduced visit, a day to fill, an added place unplaced, a sourced duration, a floor
    Planner->>Commands: fit-stops for the fill
    Planner->>Rider: one message, phrased so that ok is an answer
    Rider-->>Planner: yes or no per item
    Note over Planner,Commands: a yes is save-request, then resolve-stops, propose-stages, select-variant again
  end
```

## Steps 6–9: the adjustment, the save, validation and the report

The skill runs no §7: it is excluded ("needs a delegated audit pass"), so the
adjusted variant goes straight to the save.

```mermaid
flowchart TB
  subgraph R["Rider"]
    R6[/"§6 ASK an only shop removed, a visit longer than its break, a detour longer than its stop"/]
    R9[/"the plan presented, each day's end in one sentence; a partial result named as one"/]
  end
  subgraph P["Planner"]
    P6["§6 the adjustment draft: decline, settle or move each break, with the reason"]
    P6q{"§6 a question in the response's issues?"}
    P6r["§6 read the answer"]
    P7["§9 the plan's draft and one judgement per day: the area named, why the day ends there"]
    P8["§8 fix the plan, never a check"]
    P9["§9 write the two TO WRITE markers in the report"]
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
  P6r -->|"a longer visit: a request line, resolve, propose, select again"| P4(["step 4"])
  P6r -->|"undo, or kept"| P6
  P6q -->|"no"| P7 --> K7 --> K8
  K8 -->|"exit 3"| P8 --> K7
  P8 -->|"a constraint must change, or still failing: a partial result"| P9p
  K8 -->|"exit 0"| K9 --> P9 --> P9p --> R9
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
    Planner->>Commands: save-request --amend
    Planner->>Commands: whatever it reaches: resolve-stops, propose-stages
    Commands-->>Planner: each variant's days against the last saved plan's stops
    opt a planned place re-applicable or out of reach, a stop's minutes changed
      Planner->>Rider: ASK which planned stops to keep, the break's options and a stop of their own among them
      Note over Planner,Rider: the question ends the turn
      Rider-->>Planner: their choice
    end
    Planner->>Commands: select-variant, adjust-variant, a kept place as a settle
    Planner->>Commands: save-plan, validate-plan, save-report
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
| waits for §4.1's first round | `prefetch-references`, the readings and `fit-stops` prepared meanwhile | the prefetch before the round |
| answers §4.1's second round and what research does not decide | the sights worker | the same (§5, D-98) |

## Still open after A4

What drawing showed and A4 settled is in the skill now: the prefetch before
§4.1's first round, an answer that changes a stop line proposing again, what
the planner can use in step 1's opening, §8 ending in a conflict for the
rider or a partial result. Open: §7, not run (slice 9f, B2). The skill
numbers save (7) before validate (8), the procedure's own order.
