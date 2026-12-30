# Run review — `20261230T112847Z-multi-day-short`

**Triaged by the owner on 2026-12-30, every new finding moved to its home**:
slice-15.md tasks 7a (issues 1, 2) and 8 (5); future/v2.md slices 16 (7, 8), 17
(6) and 22 (3); engineering.md § *Two stops of one kind on a day* (4);
future/v3.md § *The page after V2, and voice* (a message while the planner works).
This file is deleted once a commit holds it.

## 1. The run

- **Run:** `20261230T112847Z-multi-day-short`, driven by the owner on the web
  UI's page: the first live planner behind it.
- **Route:** `example/multi-day-short.gpx`, 152.6 km, 89 m of climbing, Odolanów
  to Głogów.
- **Package:** 1.0.1, source commit `47553f9` with uncommitted changes (the page).
- **Models:** planner `claude-sonnet-5-6` at high; three workers
  `claude-haiku-5-5` at medium.
- **Outcome:** `complete`, plan v1 accepted, 22 of 23 checks (the warning is
  leads). Graders: 9 pass, 1 skip.
- **The rider asked:** 2 days on the first weekend of June 2027 at 20 km/h, from
  9:00 and 9:30, the castle park in Żmigród, time outside rather than guided
  tours, small stops welcome.

## 2. Observed issues

Times are seconds from the rider's first message.

1. **The map runs ahead of the conversation** (owner's feedback). The page draws
   the newest choice as soon as its document is written, and the message that
   presents it comes at the end of the turn:

   | Drawn | What | Its message | Ahead |
   |---:|---|---:|---:|
   | 252 | day 1's stops | 354 | 102 s |
   | 580 | the three sights | 635 | 55 s |
   | 870 | day 1 changed | 898 | 28 s |
   | 1138 | viewpoints, the town | 1187 | 49 s |
   | 1480 | day 2's stops | 1541 | 61 s |
   | 1862 | the saved plan | 1893 | 31 s |

   Day 2 is the worst case: its two stops were on the map from 252, under *Days
   and nights chosen*, and were first put to the rider at 1187, 15 min later.
   *New*; D-117 draws the newest choice and says nothing of when. *Recommended*:
   while a turn runs, the route stays as it was at the last message that ended
   one, and moves with the next. No document is needed for it. A day not yet
   discussed is called a draft. Slice 16's *Every day's draft on the page* needs
   the same distinction. [triage: 15]
2. **The map drew another night than the planner recommended** (found while
   checking 1). From 65 to 239 it showed the split at Żmigródek, the starting
   split; the message at 87 offered three areas and recommended Żmigród. No
   document holds the recommendation: it is in the chat alone. *New.*
   *Recommended*: before a choice, every area offered is marked and none drawn
   as the night. [triage: 15]
3. **A rest the rider turned down came back elsewhere, three times.** The church
   rest (km 19, 18.8 min of detour) was dropped at 792; the proposal then added
   another of 30 min at km 19, and the planner moved the rider's snack to a
   viewpoint at km 16 to be rid of it, telling the rider that the nicer bird tower
   would bring it back. Day 2 got a rest of 28 min nobody asked for, and dropping
   that left one of 1 min, until the planner turned rests off. *Held* in subject:
   future/v2.md § *What a day's stop time may contain* (slice 22). *New*: a rest
   declined is not kept declined. [triage: 22]
4. **Two rows with one label cost a turn.** «drop archaeological site»: day 2 held
   Grodzisko Kędzie and Grodzisko Lechitów-Sądowel, both «(archaeological
   site)». The planner guessed right and said so, and the rider wrote once more.
   No fault in the code; the reading was stated as it should be. *New*, small.
   [triage: engineering.md, watched]
5. **«Your turn» with nothing to answer.** The rider answered at 215. The turn
   ended at 290 with «The background fetch is still running», and the questions
   came at 354: 139 s after the answer, 64 of them shown as the rider's turn.
   The wait was for day 1's prefetch (58 s) and day 2's beside it. *Held* in
   part: slice-15.md task 8, background work on its own line while it is the
   rider's turn. *New*: that line should say the planner goes on by itself.
   [triage: 15, task 8]
6. **What research found for the must-see stop is not at the stop.** The rider's
   line resolved to the park; the findings (park and ruins free, tower paid, 1.5
   to 2 hours) are on the palace ruins inside it, a record of its own. The report
   says of the park «Researched for this date: nothing found», states the access
   only among its open questions, and the 1.5 to 2 hours nowhere. The rider chose
   40 min against them. *Held* in part: slice 17, a cluster offered as an area.
   *New*: a finding on a place inside the rider's stop. [triage: 17]
7. **Riding time differs by a minute inside the report**: day 2 is 3 h 53 min in
   *The trip as a whole* and 3 h 54 min in its own section. The trip's figures
   round hours to two decimals before the minutes are worked out. *New.*
   [triage: 16]
8. **«1 places to stay mapped»**, in every day table of the chat and in the
   report. *New.* [triage: 16]
9. **Research gave little for its wait.** Day 1's sights worker spent 12 of 12
   retrievals and had findings for one place of five; no Sunday hours were found
   for any shop or restaurant of day 2. *Held*: slice 17's research pilot; the
   Sunday's trading day is slice-15.md § *Beside the slice*.
10. **The waits are longer than V2's baseline**: median 91 s from a rider message
    to the text that ends the next turn, against 50 s. The planner cost $0.54 a
    rider message against $0.39, and took 11.9 turns against 11.6. One short run:
    its fixed start and close are spread over 9 messages, not 13 to 21. *Held*:
    slices 16, 19 and 20.

## 3. Coverage of the slice

Slice 15, still open: tasks 1 to 7 are built.

| Task | What in this run shows it | Outcome |
|---|---|---|
| 3. The core's part | the manifest names the session; `ends_turn` in the dialogue; no document read half written | met |
| 4. An open run in the library | the run followed on the page from its session | met |
| 5. `session/` | 9 rider messages, all taken; 5 turns the planner started itself; the session left after the close | met |
| 5. Stop, a cut turn, a refused message | the transcript holds no stop; a refusal or a prompt leaves no trace in it | not exercised, or not known |
| 7. The page | request to accepted plan on the page, with the closing words after the close | met |
| 7. The route beside the chat | issues 1 and 2 | partial |
| 8. Progress, 9. Measures | not built | not exercised |
| *Done when*: a 3-day trip, one restart | 2 days; a restart leaves no trace | not exercised: the closing run |

## 4. The owner's feedback

- «so nice to see map and profile, also navigating between days or full trip give
  much better understanding of plan»
- «show split to early, before I got proposition to choose from, but it's minor
  thing - in multiple cases map and profile are ahead of planner messages, or
  completely out of sync»: issues 1 and 2.
- «overall experience is real good also considering debug features, it helps to
  understand what really happens, improvement is huge»
- «days are no longer running in parallel? - not that it's required, I would
  prioritize to sped up planning before making that part parallel». Nothing in the
  rules changed. Days are asked in order (D-106); ranking and prefetch ran for
  both at once, at 256 to 260. What differs is the research: in
  `20261226T201739Z-multi-day-short`, on the same track, day 2's plan followed
  day 1's by 90 s and all four workers overlapped. Here day 1 took four answers
  and delegated no food worker, so day 2's research began at 1525, 15 min after
  day 1's. The priority, speed first, is V2's order already (slices 16, 19, 20).
- «current progress indication is ok, what are planned improvements?»: slice-15.md
  task 8, the running command and for how long, discovery's kinds as each is
  found, background work on its own line at the rider's turn. No percentage and
  no time left, since neither is known.
- «why I can't send message to planer when it's not my trun?»: D-119. The planner
  may be about to ask something else, and a message sent then would be read as
  its answer. The box takes text meanwhile, and *Stop* gives the turn back, at the
  price of the research under way. The probe showed that the harness can take a
  message into a running turn, so a *say it now* is possible beside the rule.
  *New*: whether to offer it; it needs a probe of what the planner does with one
  mid-command. [triage: V3, a proposition]
- «UI in current form functional to plan a trip, later improvement will make that
  even better»

## 5. Transcript stats

Beside it, the last run on this track a slice file holds, the smoke run
`20261230T104914Z-multi-day-short` (slice-15.md task 6; a model as the rider).

| | This run | Smoke run |
|---|---:|---:|
| Planner turns | 107 | 95 |
| Rider messages | 9 | 6 |
| First context, peak | 45.7k, 365.7k | — |
| Output tokens | 110.1k | 72.6k |
| Cache read | 18.84M | — |
| Wall time | 41 min 16 s | 10 min 36 s |
| — model, tools, idle | 16 min 9 s, 1 min 17 s, 23 min 50 s | — |
| Cost, estimated | $4.96 (planner $4.90) | $3.95 |

- **Turns by label**: running commands 49%, relaying 23%, mapping 16%, judgement
  7%, research 5%.
- **Workers**: 42 turns, 58.2k output, $0.06. Sights of day 1: 16 turns, 15.4k
  output, 2 min 16 s, 12 retrievals. Day 2: sights 212 s and services 72 s, side
  by side.
- **Largest results**: `rank-candidates` for both days 16.3 KB, `resolve-stops`
  14.1 and 13.8 KB, `settle-stop` 11.9 KB, `validate-plan` 11.0 KB.

## 6. Errors during execution

| Call | Error | Ended |
|---|---|---|
| `query-break --break d2-rest-1.00h` | `break_not_found`; it names the break there is, `d2-rest-1.36h` | a guessed id; not retried, the rest was put to the rider. As designed |
| services worker, `affamato.pl` | the address does not exist | went on with other places |

The prefetch had 12 failed fetches and 24 requests refused by a server, 7 of its
31 geosearches among the failures, and none accepted. *Held*: slice 17, the
review of the geosearch.

## 7. Missing tools

- **A worker's result read whole from its file**, two of them, 15.9 KB, beside
  `query-research`, which was called for the same day. *Held* in subject: slice
  16, responses that need no cutting down.
- **`schema` called 11 times**, 5 s of commands and a planner turn for most.
  *Held*: slice 16.
- **For the review**: when each map state was drawn against the message that
  presents it, a scratch script over `view/` (once here). It would replace a
  reading by eye after each page change. [triage: 15, task 7a]

## 8. Where a test could have caught it

- **Issue 7**: L0, `tests/unit/test_report_trip.py`,
  `test_a_days_riding_reads_the_same_in_the_trip_table`, a strict expected
  failure. The missed case is a riding time whose two-decimal hours fall in
  another minute.
- **Issue 8**: L0, `tests/unit/test_report_markdown.py`,
  `test_one_place_to_stay_is_singular`, a strict
  expected failure. The one test of this row holds 15 places.
- **Issues 1 and 2** are what D-117 says, not a fault against it, so they get
  their tests with the rule's change: `test_view.py`, at every moment between two
  messages, the route is the earlier message's. Task 7's tests held a transcript
  with one choice before one message, so nothing could run ahead.
- **Issues 3 to 6** are choices of a rule or of the planner, not code faults.
