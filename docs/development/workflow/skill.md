# The skill, one day

Part of [the planning workflow as diagrams](index.md), whose notation it
uses; [procedure.md](procedure.md) is the other half, meant to be read beside it.

Drawn from .claude/skills/plan-trip/SKILL.md at package 0.57.0, 2026-12-10.
Each action names the procedure step it serves; a command is in `code`. The
notes the planner appends at each step (`append-note`) are left out.

## Overview

The skill's steps 0–10, with the commands each runs.

```mermaid
flowchart TB
  subgraph RIDER["Rider"]
    direction TB
    Y0[/"the track and a sentence"/]
    Y1[/"§1 the draft read back, every field: theirs, assumed or open · ASK two or three gaps"/]
    Y31[/"§3.1 ASK where a name is, or which of several candidates"/]
    Y4[/"§4 ASK no variant meets the hard limits"/]
    Y41[/"§4.1 one message: each day's stops, then research's selection, the readings, the room, the floors"/]
    Y5a[/"§5 ASK in the delegating message: what research does not decide"/]
    Y5b[/"§5 one message after the merge: contradictions, the fill priced, added places, sourced durations"/]
    Y6[/"§6 ASK an only shop removed, a visit longer than its break, a detour longer than its stop"/]
    Y10[/"§10 ASK accept the saved plan?"/]
    Y10q[/"§10 ASK which planned stops to keep, before the selection"/]
  end

  subgraph RUN["The run"]
    direction TB
    K0["0 · new-run"]
    K1["1 §1 · draft the record, read it back · save-request"]
    K2["2 §2 · inspect-route"]
    K3a["3 §3 · find-places-along-route, first pass, in the background"]
    K3b["3 §3 · find-places-along-route again: overnight, extra kinds"]
    K31["3.1 §3.1 · readings · resolve-stops · settle-stop"]
    K4["4 §4 · propose-stages · select-variant"]
    K5a["5a §5 · rank-candidates · prefetch-references in the background"]
    K41["4.1 §4.1 · fit-stops for a day with room · save-request --amend"]
    K5p["5a §5 · save-research-plan"]
    K5w["5b §5 · both workers in one message"]
    K5m["5c §5 · save-worker-result · merge-research · query-research"]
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
  K31 --> K4 --> K5a --> K41 --> K5p --> K5w --> K5m --> K6 --> K7 --> K8 --> K9 --> Y10

  K1 -.-> Y1 -.->|"save-request --amend"| K1
  K31 -.-> Y31 -.->|"settle-stop"| K31
  K4 -.-> Y4 -.->|"a new request version"| K1
  K41 -.-> Y41 -.->|"answers"| K41
  K41 -.->|"a stop picked or a meal named: resolve, propose, select again"| K31
  K5w -.-> Y5a -.-> K5m
  K5m -.-> Y5b
  Y5b -.->|"a yes: save-request, then resolve, propose, select again"| K31
  Y5b -.->|"no change"| K6
  K6 -.-> Y6
  Y6 -.->|"a longer visit: a request line, resolve, propose, select again"| K31
  K8 -.->|"exit 3: fix, save, validate again"| K7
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
    R1[/"§1 the draft read back · ASK the gaps that matter"/]
    R3[/"§3.1 ASK where a name is, or which candidate"/]
  end
  subgraph P["Planner"]
    P1["§1 draft the request record: each value's words, assumed or open"]
    P1s{"§1 saved, or refused?"}
    P3["§3 read both responses · say what discovery left out, in one line"]
    P3e{"§3 a category empty or failed?"}
    P3s["§3 read the server's status: busy makes it unknown"]
    P31["§3.1 write the readings: name, settlement, km only where given, kind, minutes"]
    P31r{"§3.1 unresolved?"}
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

  R0 --> K0
  K0 --> K2 & K3a & P1
  P1 --> R1
  R1 -.-> P1s
  P1s -->|"save"| K1
  K1 -->|"refused: ask, never invent the quote"| R1
  K1 -->|"multi-day or extra kinds"| K3b
  K2 & K3a & K3b --> P3 --> P3e
  P3e -->|"yes"| P3s --> P31
  P3e -->|"no"| P31
  K1 --> P31
  P31 --> K31 --> P31r
  P31r -->|"clearly one"| K31s
  P31r -->|"several plausible, or none"| R3
  R3 -.-> K31s
  P31r -->|"names no place"| P31p
  P31p -->|"a new request version, then read again"| K1
  P31r -->|"all resolved"| N(["step 4"])
  K31s --> N
```

## Steps 4, 5a and 4.1: the variants, the ranking and the one message

The skill runs research's ranking and prefetch (step 5a) between choosing the
variant and asking the rider, the procedure's order. The prefetch runs in the
background while the message is written.

```mermaid
flowchart TB
  subgraph R["Rider"]
    R4[/"§4 ASK no variant meets the hard limits, the closest miss"/]
    R41[/"§4.1 one message: each day's stops with arrivals, then research's selection with first lines, the readings, the room priced, the floors, dusk told"/]
  end
  subgraph P["Planner"]
    P4["§4 read each day from the response: clock times, issues, the buffer stated as the rider's to change"]
    P4s["§4 choose: the variant, the reason, what each other gives up"]
    P41["§4.1 the selection from the ranking, the fill where the rider's words name it"]
    P41a{"§4.1 what the answers change"}
  end
  subgraph K["Commands"]
    K4["§4 propose-stages"]
    K4x{"exit 3?"}
    K4s["§4 select-variant"]
    K5r["§5 rank-candidates, per day"]
    K5f["§5 prefetch-references, background"]
    K5q["§5 query-ranking"]
    K41f["§4.1 fit-stops"]
    K41s["§4.1 save-request --amend"]
    K31["§3.1 resolve-stops, or settle-stop"]
  end

  K4 --> K4x
  K4x -->|"yes"| R4
  R4 -.->|"a changed limit or day count"| K41s
  K4x -->|"no"| P4 --> P4s --> K4s --> K5r --> K5f
  K5r --> K5q
  K5f & K5q --> P41
  P41 --> K41f --> R41
  R41 -.-> P41a
  P41a -->|"declined or added places, a fill, a meal length"| K41s
  P41a -->|"a stop's place picked, a meal named"| K31
  K31 --> K4
  P41a -->|"kept as it is: a note"| N(["step 5a's research plan"])
  K41s -->|"a new rank"| K5r
  K41s --> N
```

## Step 5: research

```mermaid
sequenceDiagram
  actor Rider
  participant Planner
  participant Commands
  participant Sights as research-sights
  participant Services as research-services

  Planner->>Commands: save-research-plan, from the ranking's order
  Commands-->>Planner: the budget, a brief per topic, not_delegated for a topic with no candidates
  par one message delegates and asks
    Planner->>Sights: the brief's path, nothing else
  and
    Planner->>Services: the brief's path, nothing else
  and
    Planner->>Rider: ASK what does not depend on research, then end the turn
    Rider-->>Planner: fallback lengths, the spread of stops, open choices
  end
  Sights-->>Commands: a result in the inbox
  Services-->>Commands: a result in the inbox
  loop each result
    Planner->>Commands: save-worker-result
    Commands-->>Planner: the repairs it made, or a refusal to repair in a new file
  end
  Planner->>Commands: merge-research, then query-research
  Commands-->>Planner: one candidate per place, named from the merge
  opt a contradiction, a day to fill, an added place unplaced, a sourced duration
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
    R9[/"the plan presented, each day's end in one sentence"/]
  end
  subgraph P["Planner"]
    P6["§6 the adjustment draft: decline, settle or move each break, with the reason"]
    P7["§9 the plan's draft and one judgement per day: the area named, why the day ends there"]
    P8["§8 fix the plan, never a check"]
    P9["§9 write the two TO WRITE markers in the report"]
  end
  subgraph K["Commands"]
    K6["§6 adjust-variant"]
    K6q["§6 query-break"]
    K7["§9 save-plan"]
    K8{"§8 validate-plan"}
    K9["§9 export-days · save-report"]
  end

  P6 --> K6
  K6q -.-> P6
  K6 -.-> R6
  R6 -.->|"a longer visit: a request line, resolve, propose, select again"| P4(["step 4"])
  R6 -.->|"undo, or kept"| P6
  K6 --> P7 --> K7 --> K8
  K8 -->|"exit 3"| P8 --> K7
  K8 -->|"exit 0"| K9 --> P9 --> R9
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
    Planner->>Rider: the new version, then ASK accept again
  else accepted, or abandoned
    Rider->>Planner: acceptance of the last saved plan
    Planner->>Commands: export_dialogue.py, then close-run
  end
```

## Work that goes on while the rider answers

What the skill runs in the background, against procedure.md's
§ *What waits on each answer*.

| While the rider | The skill runs | The procedure asks for |
| --- | --- | --- |
| reads the request back (§1) | `inspect-route`, `find-places-along-route`'s first pass | the same: §2 and §3 beside §1 |
| answers §4.1's message | `prefetch-references` (5a: "ask §4.1's question meanwhile") | nothing |
| answers what research does not decide (§5) | both workers | the same (D-98) |

## Seen while drawing the skill, for A4

- **The prefetch runs in the background while §4.1 is asked, and §4.1 shows
  its result.** 5a says "ask §4.1's question meanwhile"; 4.1 shows each
  candidate's prefetched first line, which `query-ranking` carries "once the
  prefetch is done". One of the two is wrong, or the message waits for the
  prefetch.
- **§4.1's answers can send the skill back to §3.1 and §4.** A stop's place
  picked (`settle-stop`, then `propose-stages`) or a meal named
  (`resolve-stops`, `propose-stages`) re-proposes before research; the
  procedure's §4.1 sends its answers to §5 and says nothing of a new
  proposal, nor of the variant chosen again.
- **The skill's step 1 does not name what the planner can use.** Procedure
  §1's *Done when*: "the rider has been told once what the planner can use";
  the skill reads the draft back and asks two or three gaps.
- **No bound on §8's loop.** The procedure bounds restaging (once from §7,
  once from §8); the skill's exit 3 is "fix the plan and validate again",
  with no restaging and no bound, and no partial result.
- **§7 is not run**, as the skill says (§ *What this skill does not do*):
  the per-day judgement at the save names each day's area and why it ends
  there, the trip as a sequence is judged nowhere.
- **The skill numbers save (7) before validate (8)**, the procedure's own
  order (A2: a difference of numbering only).
