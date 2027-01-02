# Slice 18 — consolidation, and the page on `main`

**Status: A to D closed by their replay (2027-01-02); of E, 19 and 20 built.** 25 items: A's eight, B's three, 11, D's six,
19 and 20 done, 12 dropped; 21 is run again on the last commit. The scope is
the owner's of 2026-12-30 and -31 (docs/plan/future/v2.md § *The slices*), filled in from the
registers, from measurements at `95030a08` (core 1.11.1, web UI 0.1.11) and from the triage.

**To pick up:** the owner's go for 22, the push with its pull request (§ *Design*, E); before the
push, 21 again on the last commit. Then 23 and 24, each on a go of its own.
Read § *What it holds*, § *Settled by the owner* and § *Built*.

## What it is for

Slices 15 to 17 added a page, a layer of steps and a new way to find places. This slice
brings the code, the documents and the development tools back into shape before slice 19
builds on them, then puts the page on `main`, where a person can try the planner with
README.md alone.

It has two parts, in this order. **The consolidation** (A to D) changes no product
behaviour but for the one small item of C. **The page on `main`** (E) publishes what the
consolidation leaves. E comes last, so what is published is what was checked.

## What it holds

The headings are v2.md's unless a file is named. *Edge* is where the item stops in this slice.

**A. Development tools**

Taken where the work was done by hand in two slices, or three times in one, or where the
owner's triage placed the item here. The rest stay in v2.md (§ *What it deliberately leaves
out*).

| # | Item | What improves | Edge | Detail |
|---|---|---|---|---|
| 1 | `replay_versions.py` replays several scenarios at a time | the check every task runs: 2 min 47 s today, 58 s in the prototype | a timing comparison stays one at a time | docs/plan/engineering.md § *Two development tools for comparing versions* |
| 2 | The replay's message of the prefetch's seconds no longer read as a difference | 1 is usable: a loaded machine makes «0.1 s» against «0.0 s», and the test that two replays agree fails | the comparison, never the message | § *From slice 17's closing run*, its last «seen while building» |
| 3 | Replay differences grouped by path and counted over all scenarios | a change's effect read in one table, not in 16 lists | | § *From slice 16's build*; § *From slice 12b's build* |
| 4 | One reader over every recorded run: each document of a kind read through today's model, with a check or a count over it | a rule tried on all recorded runs before it is built; the days ranked again under another order, and the hills counted among the first sights, are its first two uses | reads only, sends nothing | § *From slice 16's build*; § *From slice 17's closing run* |
| 5 | A copy of a recorded run rewound to before one of its calls, to go on from with a changed draft, the network off | trying a change on real data, done by scratch script in three of slice 17's tasks | | § *From slice 17's closing run* |
| 6 | `quote_check.py` on a run, not only on a trial's results | the lines a worker quoted checked after a real trip | pages still asked for only with `--send` | the same |
| 7 | The scripts a session ran, counted and sorted by use, in `transcript_stats.py` | each run review counts the planner's Python calls by hand | | § *From slice 16's build* |
| 25 | The smoke label `milicz-item-tied` asks for the palace, not for any item that names Milicz | a correct item, «no shop is mapped near the route until Milicz», no longer fails the run, as it did in 3 of 15 kept smoke runs | the scenario's label alone; added by the triage | `tests/fixtures/smoke/multi-day-short/scenario.json` |

**B. Code structure**

| # | Item | What improves | Edge |
|---|---|---|---|
| 8 | The three modules over 800 lines reviewed for what they hold: `resolve.py` 898, `cli/places.py` 876, `dev/page.py` 806 | one responsibility a module | a review first, not an automatic split |
| 9 | The package's shape checked as in slices 10b and 12a: families at the root, what `cli/` holds beside `steps/`, fan-out, duplicate types | slice 19 moves more handlers onto `steps/`, so its shape is settled first | no handler moved for its own sake |
| 10 | The cause of the slower replay found (§ *What is already known*) | `resolve-stops`, `rank-candidates` and `save-report` are on the rider's wait | mended here only where no document changes; otherwise a finding |

**C. One small change of behaviour**, placed here by the owner's triage

| # | Item | What improves | Edge |
|---|---|---|---|
| 11 | `settle_place_ambiguous` names what its caller can write: `--category` on the command line, a `category` key in an `apply-change` draft | the planner repairs the draft at the first try | the wording alone |
| ~~12~~ | ~~Several `--at-km` in one `query-places` call~~ | dropped by the owner once designed (2027-01-02), § *Design*, C | |

**D. Documents**

| # | Item | What improves | Edge |
|---|---|---|---|
| 13 | `plan-trip/SKILL.md` and the procedure read once for what is obsolete or contradicts another step, a command's help or the specification | the planner follows one instruction, not two | maintenance, not trimming: no target length, and the two files stay over their budgets (1,338 lines of 1,200, 303 of 300) with that reason |
| 14 | The 16 specification entries over 75 lines, each cut or kept with its reason | | rewritten where it restates another layer, by docs/documentation.md's rule |
| 15 | What slice 14's prototypes found and no longer serves leaves docs/plan/ | | § *What is already known* says what still serves slices 19 to 21 |
| 16 | docs/plan/engineering.md emptied of what is built: *Requests throttled to respect the open services*, and *Two development tools* once 1 is built. *Proof that a change has its intended effect* moved to where it says it lands, since slice 17 used it | one place for each rule | the query coverage and size tool of that note goes to v2.md, not built |
| 17 | The findings of slices 15 to 17 with no slice yet, triaged: placed, moved to V3 or dropped | slice 19 starts from a list that is true | done 2027-01-02, § *The triage* |
| 18 | The load re-measured against slice 12a's close | | |

**E. The page on `main`** (owner, 2026-12-31), in the order that makes each next step safe

| # | Step | Edge |
|---|---|---|
| 19 | The client test that fails now and then mended: `Live.test.tsx`, «a trip that closes keeps its last words», 1 run in 15 on a loaded machine | first, since step 22 rests on CI |
| 20 | README.md: the page first and marked experimental, the terminal second; the limitations, which speak of 1.0.0, brought up to date; a note on setting up Claude (v2.md lists its points, to be read again in Claude Code's documentation when written). QuickStart.md and docs/development/ui.md agree with it | the GIF and the example report stay as they are until slice 24 |
| 21 | The publication check over `v1.0.0..` the branch, every commit included: keys, private tracks, personal data, the owner's words in fixtures, the licences of what the client ships | before the push: a pushed commit is published |
| 22 | The branch pushed, a pull request to `main` opened, CI green on it | on the owner's go |
| 23 | One real trip from a clean clone of the branch, by README.md alone | on the owner's go, best by someone else on another computer |
| 24 | The pull request merged into `main` as one commit, and a 1.x tag | on the owner's go |

## Done when

The consolidation, by PLAN.md's rule for one:

- The load re-measured against slice 12a's figures: the planning load,
  `research-worker.md`, the development default and the package, each growth named with its
  reason
- One replay of all scenarios against `95030a08` shows no difference but those item 11
  claimed; the suite, the web UI's tests and the lint pass
- Each budget warning of § *What is already known* gone, or kept with its reason here
- Each tool of A used once on a recorded run, and the parallel replay gives the same
  differences as the serial one on all 16 scenarios

The page on `main`:

- A person with a clean clone and README.md alone plans a trip on the page, and ends with a
  closed run whose report serves what they asked for or names it as not served. The trip is
  on the pull request's branch, before the merge; what it shows is mended on that branch
- Every finding of the publication check is mended or accepted by the owner before the push
- CI is green on the pull request when it is merged

## What is already known

Measured on 2027-01-02 at `95030a08`, before any change.

**The load** (bytes ÷ 1000), against slice 12a's close. The last column of figures is item 18's, measured once D was
built; the notes' first figure is the growth up to `95030a08`:

| Figure | 12a | `95030a08` | After D | |
|---|---:|---:|---:|---|
| `SKILL.md` | 73.3 | 82.4 | 82.2 | +9.1: 1.4 by slice 15's close, 0.6 in slice 16, 7.1 in slice 17 |
| The procedure | 88.0 | 92.1 | 91.9 | +4.1 |
| Planning load, the two together | 161.3 | 174.4 | 174.0 | +13.1 (8%) |
| `research-worker.md` | 16.5 | 16.9 | 16.9 | +0.4 |
| Development default, without a slice's head | 29.7 | 32.5 | 33.4 | +2.8, most of it the `dev` skill's list of commands; then +0.9 in this slice, half the new tools' commands (A), half AGENTS.md's rule on a change's claim (16) |
| `src/gpx_to_trip`, files and lines | 167, 50,896 | 184, 55,880 | 188, 55,990 | +17, +4,984; then the family `resolve/` (B) |

`SKILL.md` grew most in § 3.1, what the rider named (+2.5), in the section on a change being one
call (2.0, new), § 3, discovery (+1.6), and the first round before research (+0.9).

**The budget warnings: 21, against 11 at slice 12a's close.** Two documents, three modules
(items 8 and 13) and 16 specification entries, against 10: D-83 (118 lines), D-11 (101), D-74
(93), D-57 and D-96 (90), D-42, D-68 and D-101 (89), D-71 (87), D-02e (86), D-20 (85), D-16
(83), D-85 (81), D-14a, D-60 and D-109 (77).

**The replay is slower than at slice 16's close.** All 16 scenarios, one pass a side, so a
first reading that the design repeats:

| Command | `a971ffa` | Now | |
|---|---:|---:|---:|
| `resolve-stops` | 6.93 s | 12.19 s | +76% |
| `rank-candidates` | 3.56 s | 5.87 s | +65% |
| `save-report` | 3.76 s | 5.92 s | +57% |
| `fit-stops` | 7.03 s | 8.11 s | +15% |
| `propose-stages` | 13.90 s | 15.19 s | +9% |
| The whole replay | 56.5 s | 70.7 s | +25% |

These are sums over the scenarios. What one call costs a rider was not measured. Slice 12a
found the same code to vary by at most 3.5% for most commands.

**The prototypes' findings** (docs/plan/future/research/v2-exploration.md). Still needed: § 1, which the
targets rest on; § 2, the reasons for plain Python with Pydantic AI, until slice 19 writes
them into the specification; § 3, for slices 20 and 21; *What none of this shows*. No longer
needed: § 4, the page played back, which slice 15 built. `router-cascade.md` is read by
direction.md and by one line of § 3. The branch `prototypes_v2` is not touched.

**The branch.** `wip_v2` is 59 commits ahead of `main` and none behind, so a pull request has no
conflict. This clone knows no remote
branch of it, and v2.md says it was not pushed, so CI has not run on it. Git's `v1.0.0..`
range holds 465 changed files. README.md names neither `socat` nor the AppArmor profile; the
profile is in testing § 12. `gh` is not installed here, so CI's result
is read on GitHub.

**The publication check has a model**: slice 13's, its text at `4ab0571`, task 7. It ran `gitleaks`
over the whole history and grouped the findings for the owner (T-1 to T-5). Already decided
there: the commits' author address and the user name in fixture paths stay.

## Design

### A. Development tools (2027-01-02)

None touches `src/`, so no version moves and no `D-` entry changes. The build order is 2, 1, 3, 25, 4,
5, 6, 7: the replay first, since every later task is checked with it. Each premise below was
tried in a scratch script at `95030a08`; the figures are from there.

**2. The seconds a message states are no difference.** (S)

- *Rule.* A replay's comparison drops the seconds a command says it took, as it drops the clock's fields.
- *How.* `_normalised` in `replay_scenario.py` already rewrites the report's «written … on» time by a pattern.
  The same for the two messages that state a duration: the prefetch's «… candidates in 0.1 s»
  (`cli/prefetching.py`) and discovery's «… queried (3 s)» (`cli/places.py`). A search of `src/` found no
  third. Only these two wordings, so a duration that is a result is still compared.
- *Done when.* A unit test: two messages that differ in those seconds alone are equal, and two that
  differ in their count are not.

**1. Several scenarios at a time.** (S)

- *Rule.* A replay for differences runs in parallel; `--repeat`, which is for time, runs one at a time.
  So there is no `--jobs` option: nobody would choose it otherwise.
- *How.* One process a scenario and a version, where today one process replays all scenarios of a version.
  Six at most, and no more than half the machine's processors, the longest scenarios first.
  Results are printed in scenario order with one exit code. Without `--repeat` the time table is
  left out, since times under load mislead; testing § 6 already calls one replay's times noise.
- *Tried.* The working tree against itself, 16 scenarios:

  | How | Time |
  |---|---:|
  | As today, one after another | 167 s |
  | Six at a time, a process a scenario | 85 s |
  | Six at a time, a process a scenario and version, longest first | 58 s |
  | Eight at a time, the same | 56 s |

  The bound is `multi-day-alt`, 45 to 57 s by itself, so more jobs gain nothing. A process takes about
  90 MB. No false difference appeared, all 16 held.
- *Edge.* The two sides' work folders have names of one length: `save-research-plan` states a brief's size in
  bytes, and a brief holds absolute paths, so «now» against «proto» showed 6 to 10 bytes' difference.
- *Done when.* On all 16 scenarios against `a971ffa` the parallel report equals the serial one, times
  apart; `tests/scripts/test_replay_versions.py` has a case where one worker fails and the others
  are still reported.

**3. Differences grouped.** (S to M)

- *Rule.* The report opens with one table over all scenarios: a row a changed path, list positions dropped,
  with the kinds of document it is in, how many lines, how many scenarios, and one example. The
  lists per scenario follow only with `--full`, and in `--json` always.
- *Tried.* On the real replay against `a971ffa`: 40,010 lines in 854 documents and responses are 257 rows by
  kind and path, and 91 by the key that changed. The table groups by the key and names the kinds.
- *Dropped from the item:* the filter for given strings. `--expect` already takes lines out by pattern,
  and the table shows what is left, so a second filter has no case of its own.
- *Done when.* A test over a made-up result with one path changed in two scenarios; the slice's closing
  replay is read from the table alone.

**25. The palace's label.** (S)

- *Rule.* `milicz-item-tied` asks that each day 1 item about the palace is tied to a stop: the judge's `text`
  becomes `palace`. The judge already matches the item's own words, the stop's name and the
  request line the stop answers.
- *Tried* on the 18 kept runs of `multi-day-short`, the judge called with each word:

  | Word | 15 smoke runs held | The 3 that fail wrongly today |
  |---|---:|---|
  | `Milicz`, today | 11 | fail: «no shop is mapped … until Milicz», tied to no stop |
  | `palace` | 14 | held |
  | `palace in Milicz` | 14 | held, but it loses a driven run whose line words it otherwise |

  The fifteenth, of 2026-12-17, holds no such item under any word.
- *Done when.* The judge gives those results from the scenario file, and a unit test holds an untied item
  about the palace as failed, so the label still catches what it is for.

**4. One reader over the recorded runs.** (M)

- *Rule.* A module gives each document of a kind from every run, read through today's model, or the reason
  it does not read. What does not read is counted and never skipped in silence.
- *How.* `recorded_runs` in `tools/`, with `scripts/measure/recorded_runs.py` over it. Plain, it prints per kind how
  many read and why the rest do not. `--rankings` prints, for each run's newest ranking of each
  day, its first sights by kind and its clusters with their places, kilometres and width on the
  ground, as recorded and as today's code orders them. A one-off check imports the module; there is no
  little language for checks.
- *Model changes.* None. The map from a row's kind to its model (`stages` to `stage-proposal`, and the like)
  lives in the module.
- *Tried.* 59 runs in 2.4 s. Read, and not read: `request-record` 176 and 39, `stages` 110 and 121, `plan` 18 and
  54, `ranking` 85 and 69, `selection` 185 and 0, `worker-result` 95 and 0. The clusters were
  worked out this way in the triage (24 days, 116 clusters). The days ordered again were not
  tried here; slice 17 did it by a scratch script that first gave the recorded lists back.
- *Done when.* With the code unchanged, a ranking written by today's version comes back in its recorded
  order; a test has one run that reads, one that does not; and the two first uses, the days ranked
  again and the hills counted, each run once.

**5. A copy rewound to before a call.** (S to M)

- *Rule.* `open_copy.py --before SEQ` gives the copy as the run was before that call of its event log: later
  rows, their files and later events are gone from the copy. The original is only read.
- *Why not as the item said.* A copy of a whole run holds its later documents, and a command reads the newest,
  so the last steps cannot simply be run again on it. Once rewound, a changed draft and the command
  itself are all it takes, so no script of steps is needed.
- *How.* A row belongs to a call by time: written at or after the call's start, its end less its duration. The
  tool prints the setting that turns the network off, `GPX_TO_TRIP_RECORDINGS` naming an empty folder (D-100).
- *Tried* on `20270102T082147Z-multi-day-alt`: rewound before each of 14 `apply-change` calls and the recorded draft
  run again offline, all 14 ended at exit 0 and wrote 88 documents, none different from the run's.
- *Edge.* Notes, drafts and the workers' inbox stay as at the run's end. A run from before the rows had a file of
  their own (`documents.jsonl`) is refused with that reason. Calls that ran at the same time
  may be cut apart; the tool names a call that was still running at the cut.
- *Done when.* A test rewinds a replayed scenario before one of its calls, runs the call again and finds the
  same documents.

**6. The quotes of a run.** (S)

- *Rule.* `quote_check.py` takes a trial's results or a run's folder; a folder with a `manifest.json` is a run.
- *How.* The run's transcript is found by the session its manifest names, its workers' results by its briefs. The
  comparison and `--send` stay as they are. The pages are kept beside the run, in
  `runs/<run id>-quotes/`, since a closed run is not written into.
- *Tried* on slice 17's closing run, nothing sent: the transcript found, 7 briefs read, 15 sources, 9 quotes, 6
  pages to ask for.
- *Edge.* A run whose manifest names no session, or whose transcript is gone, is refused with the reason.
- *Done when.* A test over a small made-up run; then once on that closing run with `--send`, 6 requests, on the
  owner's go.

**7. A session's scripts counted.** (S)

- *Rule.* `transcript_stats.py --scripts` lists each shell call that runs Python or `jq`, once a call, with one use, the
  first that fits: a script of the repository; *writes a draft*; *cuts a response down*; *reads a run
  document*; *other*. Counts first, then the calls.
- *How.* Beside `--reads`, on what it already works out: which paths a call writes, and which were saved from a
  command.
- *Tried.* The calls of the last two driven runs listed: 24 and 13, of which one each is the dialogue's export,
  so 23 and 12, the counts both run reviews reached by hand. In the first most write a draft; in the
  second most cut down a saved response of `apply-change`.
- *Done when.* Those two counts come from the command; a test has one call of each use.

**With them:** testing § 6 for 1, 3 and 5, testing § 7 for 6, and the `dev` skill's list of commands, each line
changed in place of a second one, since the list is most of what the development default grew by.

*Needs the owner's go when built:* the 6 page requests of 6. Nothing else sends or costs anything.

### B. Code structure (2027-01-02)

No document, response or message changes, so no `D-` entry does. The build order is 10, 8, 9: the slowdown
first, a small change that the moves would otherwise hide in the diff. Each task is checked by
`replay_versions.py` over all 16 scenarios with no difference.

**10. Why the three commands are slower, and the mend.** (S)

- *Cause.* Since slice 17 a group of sights is called by the town it is in. To find that town, `label_group`
  (`settlements.py`) measures the distance from every settlement, and where none fits from every
  address, of the whole route to every sight of the group. `sights_around` (`ranking/cut.py`) does so for
  every group of the route, each time one stop's group is asked for, and then keeps one. On
  `multi-day` that is 4.6 million distances against 0.6 million.
- *Rule.* A place too far north or south to be within reach of any of the group's sights is left out before a
  distance is measured, and a group asked for by one of its sights is the only one named.
- *How.* A latitude band in `label_group`, the group's own widened by the reach and rounded outwards; and
  `_named_clusters` told which sight it is asked about. Nothing is kept between calls, so there is no
  cache to go stale.
- *Tried* in a scratch copy: all 16 scenarios held, and no document differed. The two largest scenarios
  together, each version run twice beside the others:

  | | Slice 16's close | Now | With the mend |
  |---|---:|---:|---:|
  | `resolve-stops` | 6.1, 6.5 s | 9.5, 10.2 s | 7.0, 7.2 s |
  | `rank-candidates` | 2.8, 3.3 s | 5.6, 5.8 s | 3.7, 4.0 s |
  | `save-report` | 2.9, 3.0 s | 4.6, 5.2 s | 3.4, 3.7 s |
  | All commands | 39.1, 43.6 s | 47.8, 52.1 s | 42.3, 46.1 s |

  For a rider it is small: the slowest single `resolve-stops` goes from 1.2 s to 0.6 s.
- *Edge.* What is left over slice 16 is the groups themselves being found once more per stop, which is what
  slice 17 added. It is not mended: under a second a command.
- *Done when.* A unit test finds the same town for a group with settlements and addresses inside, at and
  beyond the reach; the replay shows no difference; the table is measured again.

**8. The three modules over 800 lines.** (M)

- *`resolve.py` (898) is split.* It holds four things: the request's lines read, the checks, the resolving, and a
  decision carried or revised. With `resolve_match.py` and `pins.py`, which serve it, it becomes the family
  `resolve/`:

  | Module | Holds | Lines |
  |---|---|---:|
  | `resolve.lines` | the stop lines, a draft's readings and their repairs | 133 |
  | `resolve.match` | `resolve_match` as it is | 503 |
  | `resolve.pins` | `pins` as it is | 206 |
  | `resolve.checks` | the structural checks a creation and a revision both run | 194 |
  | `resolve.revise` | a decision carried to a new version, settled or revised | 358 |
  | `resolve.stops` | `resolve_stops`, and the dense area or the places inside a stop | 270 |

  `_line_issues` and `_carry_decisions` are then used across modules, so they lose the underscore.
- *`cli/places.py` (876) gives its wording away.* The six functions that word the pass's outcome go to
  `steps/places.py`, which already writes the pass; `steps/request.py` words its own message in the same way. It
  leaves 755 and 380 lines. The search itself stays: it prints its progress, and slice 19 decides whether
  `find-places-along-route` becomes a step.
- *`dev/page.py` (806) stays whole.* It is one function a section, with one reader and nothing else in it. Six lines
  over is no reason to split it; its budget warning stays. The next section added to it takes
  *Research* and *Rankings* out first.
- *Tried* in a scratch copy with `move_definitions.py`: the import order holds with no cycle, and 2,381 unit
  and 639 command tests pass. Two architecture tests fail, as they should, until the family is in
  `FAMILIES` and its rows are in architecture.md.
- *Edge.* Definitions move; none is rewritten. The test files follow their modules, as the tool does it.
- *Done when.* Those two modules are under 800 lines, the whole suite passes, and the replay shows no
  difference.

**9. The package's shape.** (S)

Read on 2027-01-02 against the rules of slices 10b and 12a. One change, and the rest recorded so that it is
not looked for again.

| Question | Found | Done |
|---|---|---|
| Families of three or more at the root | `resolve`, `resolve_match` and `pins` | the family of 8; the root goes from 36 modules to 33 |
| The modules about places at the root (`place_rules`, `survey`, `discovery`, `lookup`, `overpass`, `settlements`) | not one family: `place_rules` is read by 18 modules and `settlements` by 8, most of them outside discovery | stay |
| What `cli/` holds beside `steps/` | parsing, the run's reads and writes, the response; its dataclasses are a handler's gathered reads | stays; slice 19 moves a handler when a step needs it |
| Fan-out | the highest are `cli.deliverables` 28, `report.content` 25, `day.stops` 24, `cli.app` 24 (`cli.deliverables` was 25 in slice 12a) | stays: each gathers a whole document or day |
| Duplicate record types | none in 247 classes; the nearest pairs are a stored model and its in-memory record, or spans that share `from_km` and `to_km` | none |
| Duplicate functions | `_researched` in `cli/adjust.py` and `steps/reading.py` read the same merge with the same refusal | one, public in `steps/reading.py` |

- *Done when.* The table of architecture.md and `FAMILIES` name the new modules, one `_researched` is left, and the
  closing step reads the same questions once more.

*Needs the owner's go when built:* nothing. All of it runs offline.

### C. One small change of behaviour (2027-01-02)

It changes what a command says, not what a run stores. Built after B, which moves `settled_outcome`. A patch version,
1.11.2: no option is added.

**11. The refusal names both ways to answer it.** (S)

- *What happened.* One refusal in all recorded runs, `20261231T123411Z-multi-day-alt`: «node/226153423 is in the
  pass as attraction, natural; name one with --category», said to an `apply-change` draft, which has no such
  option.
- *Rule.* One sentence, true for both callers: «node/226153423 is in the pass as attraction, natural. Give the
  category with the place: `--category` on `settle-stop`, or `category` beside `place` in the draft's
  `settled` line.»
- *Why not the caller's own wording.* It would pass the caller's name through three functions to choose between
  two half-sentences.
- *How.* The text in `settled_outcome` alone; the code `settle_place_ambiguous` stays.
- *Edge.* The other messages that name an option were read. The two beside it, `settle_category_without_place` and
  `settle_place_invalid`, cannot reach a draft, whose model refuses both first. The one in
  `propose-stages`, «Name one with --places», can, where a run holds route bins and no pass; no run has
  shown it, so it stays.
- *Done when.* The unit test of the refusal finds both ways in the message, and a test of `apply-change`
  refuses such a draft, then takes it with the key added.

**12. Several points in one `query-places` call: dropped** (owner, 2027-01-02).

- *Why.* From slice 19 on, code runs the steps and calls the core function behind `query-places` once a point, where
  a loop costs nothing and the code knows which answer is whose. The option would serve only a trip
  planned in the terminal.
- *What it would have saved.* In all recorded runs 20 of 355 calls were in such loops, in 2 of 27 runs. Each loop was one
  shell command, so no turn of the planner. On five loops one grouped answer was 3 to 47% smaller than the
  separate ones.
- *As designed, for whoever reopens it.* `--within-km` once for all points or once for each, since two of the closing
  run's four loops had a reach for each; the answer grouped by point (`data.points`), so that a point with
  nothing near it is seen and a narrowed `--field` cannot lose the point; one point answered as today.
- *What is kept of it.* The planner looks up shelters and food round a list of kilometres by hand: an input for slice
  19's steps to prepare (docs/plan/future/v2.md, slice 19).

*Needs the owner's go when built:* nothing. All of it runs offline.

### D. Documents (2027-01-02)

Texts only, but for one line of help and three comments in `src/` (13, finding 9). The build order is 16, 15, 13, 14,
18: the two removals first, the reading next, the measurement last. 17 is done.

**16. docs/plan/engineering.md emptied of what is built.** (S)

| Note | Goes | Why |
|---|---|---|
| *Observability and reuse* | deleted | it only points to two sections v3.md holds |
| *Proof that a change has its intended effect* | testing § 6, AGENTS.md § *Working approach*, PLAN.md § *Slices*, the `review-run` skill, as the note itself names | slice 17 worked by it: the claim before the build, one replay at the close with every task's claims |
| its `--expect-file` | v2.md § 8, as a candidate | not built, and `--expect` can be repeated |
| *Two development tools*, the parallel replay | deleted once A's item 1 is built | testing § 6 then says it |
| *Two development tools*, a run's queries against the short views | v2.md, in its entry of § *From slice 16's build* | the entry points to the note for how it works |
| *Two stops of one kind on a day* | stays | watched, seen once |
| *Requests throttled to respect the open services* | deleted | its rules are in D-11 and D-80b, the incident and the refusal of a cap with them |

- *Edge.* The proof rule lands in at most three sentences a place, the reason once, in testing § 6.
- *Done when.* One note is left, no document points to a deleted one (`tests/repo`), and
  `rewrite_coverage.py` lists what was lost, each line read.

**15. What slice 14's prototypes found.** (S)

- *Goes.* `v2-exploration.md` § 4, the page played back, and its row in *Short answers*: slice 15 built the page. The text
  stays in git.
- *Stays.* § 1, which V2's targets rest on; § 2, until slice 19 writes the choice of framework as an entry; § 3, for
  slices 20 and 21; *What none of this shows*; and `router-cascade.md`, which direction.md reads.
- *Done when.* The sections are numbered as before, so the three citations of § 1, § 2 and § 3 hold.

**13. `SKILL.md` and the procedure read for what is obsolete or contradicts.** (S)

Done at the design: both read whole, against each other, the commands' help, the specification and the
code. A script looked up every command, option, issue code and field path they name: none is dead. What the
reading found:

| # | Where | Says | But | Mend |
|---|---|---|---|---|
| 1 | `SKILL.md` step 8, `research_answered` | a topic is owed by «each worker's newest brief of its day» | D-71 and the code since 2026-12-24: every brief no later one replaces. A planner would pass over an unanswered earlier one | «each brief no later one replaced» |
| 2 | `SKILL.md` step 4, `no_split_meets_hard_limits` | buffer, a limit, the day count, a night moved | the message itself, procedure §4 and D-60: buffer, the rider's own stops' minutes, the limit last; or another split or day count | the message's order, by pointing to it |
| 3 | `SKILL.md` § *A change of the request*, and the field's help in `request-change` | `rank_days` names the days whose research comes next, «those being discussed» | step 4.1: the first choice names every day | every day with the first choice, later the days an answer changed |
| 4 | `SKILL.md` step 3 | «A second search is its own pass»: note which pass the plan was built from | since D-84 each ordinary run searches in two parts and holds two passes, and each document records the one it read. «Second search» also names the second part, a few lines above | the point deleted |
| 5 | `SKILL.md` § *Done when* | `workers/` holds «the research plan, one validated result per topic» | a plan a topic and a day | «each day's research plans, one saved result for each topic» |
| 6 | Procedure, *Reading user input* | «Only the third creates a version», and two paragraphs on «another version of the record» for all three | both are meant: a plan version, a request version | «creates a plan version» |
| 7 | The same, its last sentence on what input does | where a constraint applies along the route is open, «see index.md §6» | §6 has kept no open question since 2026-12-07 | the clause deleted |
| 8 | Procedure §4, §5 | «a candidate set per variant, which is what §7 and §8 call them»; «the recommended set's days» | §7 and §8 say split or variant | «variant» throughout |
| 9 | Help of `query-places --at-km`; comments in `stops/match.py`, `stops/placement.py`, `models/stages.py` | ranked by D-31's reach cost | D-31 was retired for D-86 on 2026-11-19 | D-86 |
| 10 | Procedure §7 and §9, and D-109's last point | a stop names research done for an earlier plan version | D-109's rule (2026-12-21) and the report: the date alone, the plan being the run's data | the date alone |
| 11 | docs/development/index.md | an entry is warned of past 70 lines | the test's figure is 75 | the figure left out, the constant named |

- *Rule.* Each is mended by replacing words in place. Nothing else of the two files is rewritten, and both stay over their
  budget with the owner's reason.
- *Effect on the planner.* 1 to 5 change what it reads. None changes a step, so no live trial is asked for; the effect is
  unproven until step 23's trip, which reads for 1 to 3.
- *Done when.* Each row's old words are gone from every place that said them, `tests/repo` passes, and the replay shows
  no difference: no scenario reads a help text.

**14. The 16 entries over 75 lines.** (M)

- *Rule.* As docs/development/index.md has it: an entry keeps its measurements, and loses only what another layer, or its own
  *Rule*, already states. One that holds several decisions is split into lettered ids, as D-80 was.
- *Each read at the design.* The new lengths are estimates.

  | Entry | Lines | Verdict | |
  |---|---:|---|---|
  | D-83 | 118 | split in three | the label stays; a first lettered entry for a town a line names, by its node or its addresses; a second for the places to see during a stop and time in a dense area. Each under 75 |
  | D-109 | 77 | cut, about 60 | four points of *Detail* repeat the *Rule*; finding 10 of item 13 |
  | D-20 | 85 | cut, about 70 | the points on failures, hits, expiry and damaged entries say the *Rule* again |
  | D-85 | 81 | cut, about 72 | three paragraphs argue against the retired D-63; one line of it is a rejected alternative |
  | D-60 | 77 | cut, about 72 | *decline* and the buffer's order, said in the *Rule* and by D-74 |
  | D-101 | 89 | cut, about 75 | points 1, 3 and 4 repeat the *Rule* |
  | D-11 | 101 | cut, kept over, about 92 | «What it must never imply» repeats the *Rule*, D-04 and D-49; the rest is measurement |
  | D-74 | 93 | cut, kept over, about 86 | the margin is told three times |
  | D-57 | 90 | cut, kept over, about 85 | the flagged split is told twice |
  | D-42, D-71 | 89, 87 | cut, kept over, about 82 each | an observation that is no longer a reason; the merge's rule told twice |
  | D-96 | 90 | kept | its cases are the rule: what is repaired, what is refused |
  | D-68 | 89 | kept | each *Why* is a run that failed; slice 22 reopens it |
  | D-02e | 86 | kept | the reasons for the response's shape, all measured |
  | D-16 | 83 | kept | the report's sections, approved one by one |
  | D-14a | 77 | kept | the owner's approved wording, quoted |

- *D-83's citations.* About 130 places cite it. The ones in the specification, the procedure and `SKILL.md` move to the letter that
  holds their rule; those in code and tests stay, and D-83's *Rule* names the two others in one sentence, so each
  still leads to its rule.
- *Edge.* No rule changes. Where a cut shows two statements that differ, it stops and goes to the owner.
- *Done when.* 10 entries are over 75 lines, not 16, each with its reason in this table; for each
  changed entry `rewrite_coverage.py` lists no lost quote, number or id but those read and meant.

**18. The load measured again.** (S)

- *How.* The same files and the same unit as the table of § *What is already known*, once D is built, against slice 12a's close and
  against `95030a08`.
- *Expected.* `SKILL.md` and the procedure nearly as today, 82.4 and 92.1, since they are not trimmed; the development default
  lower only where A changes a line in place of adding one.
- *Edge.* No target. A growth gets its reason, not a cut.
- *Done when.* The table has the third column, and each budget warning left is named with its reason.

*Needs the owner's go when built:* nothing. All of it runs offline.

### E. The page on `main` (2027-01-02)

Built after A to D are closed by their replay, in the order of the numbers. No planning behaviour changes, so no
core version moves for it.

**19. The client test that fails now and then.** (S)

- *Cause.* The page asks for the list of runs again once a trip's run is first shown. On a loaded machine the test marks the
  run closed before that request is sent. The list then says closed, the page goes straight to playback, and the
  test finds the slider it says must not be there yet.
- *Not a fault of the page.* For a rider it needs a run that closes within moments of first being shown, and
  the page then opens that closed run.
- *Rule.* The test waits until the list was asked for twice, then closes the run. No timeout is raised, no retry added.
- *Tried* on two processors shared by six processes, 180 repeats each: 3 failures as it is, none with the wait.
- *Done when.* 360 repeats under the same load pass, and the client's tests pass. Level: the client's tests.

**20. README.md, with QuickStart.md and docs/development/ui.md.** (M)

- *Read against what is there.* README.md already holds most of it, so this moves and mends, and adds one short part.

  | Point | In README.md today | Change |
  |---|---|---|
  | The page | § *Quick start*, last, as «In the browser instead» | first, marked experimental, with its build and start commands; what to do on it in one line |
  | The terminal | first | second, its launcher paragraph kept |
  | Node | named under the page only | among the needs, «for the page» |
  | Contact address | explained in full, set before the launcher | kept; set in the same block that starts the page |
  | Signing in | «logged in», «billed to your account» | the new part, below |
  | The sandbox | bubblewrap on Linux | `socat` beside it, with the install command; the AppArmor profile by link to Claude Code's page; macOS needs nothing; Windows through WSL 2 only |
  | What has been tried | tested in Poland | and developed and tested on Linux only |
  | The demo | a terminal session | one clause says so, since the page now comes first; GIF, report and figures stay until slice 24 |
  | § *Limitations* | «What 1.0.0 does not do» | «What it does not do», so no version goes stale |
  | The same, maps | «no basemap, nothing interactive» | said of the report's maps; the page's map moves and has a background |
  | § *Why this exists* | «about 3,800 offline tests» | counted again at the tag: 4,490 today, and 105 of the page. The run counts are dated and stay |
  | § *What is shared* | the tile server, `--no-tiles` and the look-up by name | nothing |

- *Signing in, what the part says.* Claude Code needs a paid plan or a Console account; the free plan has none. Each person
  signs in with their own. `claude auth status` shows which is used: a line `apiKeySource` means an API key.
  A key in `ANTHROPIC_API_KEY` goes before a subscription, and trips are then billed to it. The terminal asks once before it
  uses the key; **the page does not ask**, so `unset ANTHROPIC_API_KEY` before starting it to use the subscription.
- *Sources.* Claude Code's pages on authentication, setup, sandboxing and its setup, read 2027-01-02; `claude auth status` tried
  on 2.1.358 with and without a key set. v2.md's note said «approved», which holds for the terminal only.
  That the page does not ask is inferred: the documentation says it of `claude -p`, and the page's
  session is not interactive either. Step 20 checks it once, on the owner's go: a session started as the
  page does, with a false key. A refused key proves it, and costs nothing; otherwise one short answer is paid.
- *The other two files.* QuickStart.md: the page named first, «1.0.0» out of its last section. ui.md: the page first in
  its table, and its needs by link to README.md, not repeated.
- *Edge.* No rewrite of § *How it works*, § *What a run writes* or the sources. No setup script, and the page gets no new check of
  the sign-in.
- *Done when.* Each row is done, each command of § *Quick start* was run as written in a clean clone, and `tests/repo` passes.

**21. The publication check.** (S)

- *How.* As slice 13's: `gitleaks` over `v1.0.0..` the branch, patterns over the added lines, the new fixtures read for
  the owner's words, the client's licences. Run again on the last commit before the push.
- *Tried* at `41f8f109`, 59 commits:

  | Looked for | Found |
  |---|---|
  | Keys and tokens | none, by `gitleaks` and by pattern |
  | E-mail addresses, home paths | one placeholder; no path. The commits' author address is as accepted in slice 13 |
  | Tracks | no GPX file added |
  | The owner's words in fixtures | none in the changed scenario inputs: notes of the planner and the workers |
  | Recordings | Wikipedia answers are stand-ins but for one search result; the rest are OpenStreetMap data on the example tracks |
  | The client | Leaflet (BSD-2), React (MIT). The built client is not tracked, so none of their code is published |

- *Edge.* What slice 13 accepted is not asked again. The plan files quote the owner's decisions, as those on `main` do.
- *Done when.* The table is filled in for the last commit, and each finding is mended or accepted by the owner.

**22. The push, the pull request, and CI.** (S)

- *How.* First CI's own steps in a clean clone here; then the branch is pushed and a pull request to `main` opened, on the owner's go. Both
  the opening and CI's result are on GitHub, `gh` not being installed.
- *Tried* at `41f8f109`, in clean clones on Node 18.19: lint clean, 4,488 tests passed and 2 skipped in 2 min 49 s; the client's
  types, 32 tests and build; 69 server tests passed and 4 skipped. So no surprise is expected.
- *Done when.* Both jobs are green on the pull request.

**23. One real trip from a clean clone.** (M)

- *Who and where.* Best someone else, on a computer that never held the project. They get the repository's
  address and the branch's name, and nothing more. Without such a person: the owner, in a fresh Ubuntu 24.04 virtual machine.
  A clean clone on this computer does not count, since sign-in, sandbox and contact are set up here already.
- *The trip.* The example track and README.md's request, so nothing private is sent. The cost falls on the account that signs
  in: about $6 and 22 minutes in the demo's run, and that is said before they start.
- *What is read.* Where README.md stopped them or had to be explained; the run folder, if they agree to send it: closed, and its
  report serves the request or names what it does not; findings 1 to 3 of item 13.
- *A fault found.* What stops a person is mended on the branch. The rest goes to slice 19a.
- *Done when.* As § *Done when*, and what was read is recorded here.

**24. The merge, and the tag.** (S)

- *How* (owner, 2027-01-02). The pull request is merged as one commit, after the trip and with CI green. That commit gets the
  tag, the core's version then: `v1.11.2` if C is the last change to it.
- *Edge.* `wip_v2` is kept: the plan files cite its commits, which are not in `main`'s history after such a merge. The next
  slice starts on a new branch from `main`. No GitHub release.
- *Done when.* The tag is on the merge commit, and GitHub's front page shows the new README.md.

*Needs the owner's go when built:* the push with its pull request, the trip, and the merge with its tag.

### One slice or two (2027-01-02)

Looked at again with the whole design done, as § *Settled by the owner*, 4 asks. **One slice (owner, 2027-01-02).** Of the 23 items
left to build, 5 are M (4, 8, 14, 20, and 23, the trip), and the rest are S or a little over. Nothing in A to D waits for E, or needs a live run.
The line between them is kept inside the slice: A to D end with the replay of all scenarios, and E starts from
that commit. If nobody can do the trip soon, E alone waits and slice 19 can start, since it builds on B and not on E.

## Built

### A. Development tools (2027-01-02)

Nothing a run records changed, so no version moved. Against `95030a08`'s code the replay shows no
difference in any of the 16 scenarios, and every one holds.

| # | Shown by |
|---|---|
| 2 | The two wordings alone; a unit test for each, and one that another duration is still compared |
| 1 | Against `a971ffa` the parallel report equals the serial one on all 16 scenarios, times apart: 40,010 lines. About a minute; the serial one took 200 s |
| 3 | Those lines are 90 rows |
| 25 | 14 of the 15 smoke runs hold, the one of 2026-12-17 not, as designed |
| 4 | 59 runs; the counts are the design's. The closing run's three days, ranked by today's code, come back whole as recorded. Its two first uses, run once: of 40 newest days 21 read and 20 are ranked again, 3 as recorded, the other 17 from before the clusters changed; `natural=peak` is 24 of their first sights as recorded, 23 today |
| 5 | The closing run rewound before each of its 16 `apply-change` calls and the recorded draft run again offline: 93 documents, none different |
| 6 | The closing run's 15 sources and 9 quotes, its 6 pages asked for once each (owner's go, 2027-01-02), all answered: 8 quotes in the page's own text, 1 nowhere (below) |
| 7 | 24 and 13 calls, one of each the dialogue's export, as both reviews counted by hand. 17 of the first write a draft, 10 of the second cut a response down |

*Decided while building* (the owner may overrule):

- `--repeat 1` is the serial replay with its times; without `--repeat` no time is printed.
- The longest scenarios are told by their scripts' number of steps, so no list of them is kept.
- The comparison looks for a run's name before replacing it. It took 36 s of the parallel
  replay's 91 on `HEAD`, and takes 6.
- A rewound copy also loses what a command wrote beside a document and no row names: a report's
  page and drawings, an export's tracks.
- A script the planner saved and then ran is read by its own text, or 7 calls of the first
  session would be *other*.

*Found by 6's requests and mended* (owner, 2027-01-02). At first 3 of the 9 quotes were placed, 1 was
*nowhere* and 5 *unknown*, though read by hand all 9 are on their pages:

- The comparison kept accents, and a worker had written Polish without them (gov.pl, Góra
  Zborów). It now uses `fold`, the package's one rule for comparing text.
- A kept page was cut at the prefetch's 20,000 characters, and the 5 on slaskie.travel stand past
  them. It is now read whole, by a `limit` on `page_text` whose default leaves the prefetch as it was:
  A's only change in `src/`.

Now 8 are placed. The ninth, on Smoleń castle, is *nowhere*: the worker corrected the page's
misspelling «poddanu», so it is not the page's wording.

*Tool candidates:* none.

### B. Code structure (2027-01-02)

No version moved: against `67cd922d` the replay shows no difference in any document or response of the
16 scenarios, and every one holds.

| # | Shown by |
|---|---|
| 10 | The band in `label_group`, and `sights_around` naming only the group that holds the sight it is asked about. A unit test compares the town with the one the distances alone give, for a node and for addresses, inside, near, at and beyond the reach, north and south; with the band 0.1% too narrow it fails. Times below |
| 8 | `resolve/` with the six modules designed, 133 to 503 lines as moved; `cli/places.py` 755. `dev/page.py` stays at 806 with its warning |
| 9 | The root goes from 36 modules to 33; `FAMILIES` and architecture.md name the family. One reader of the merged research is left, `researched_sources` in `steps/reading.py`, which `query-break` now uses |

The two largest scenarios together, in seconds, medians of 2 rounds (`multi-day-alt` against `67cd922d` of 3):

| | Slice 16's close | Before | With the mend |
|---|---:|---:|---:|
| `resolve-stops` | 6.5 | 10.5 | 7.8 |
| `rank-candidates` | 3.2 | 5.4 | 4.0 |
| `save-report` | 3.3 | 5.7 | 4.1 |
| All commands | 48.8 | 56.1 | 53.2 |

*Readers looked for:* `label_group`, `_named_clusters` and `sights_around` over the whole repository: the
first has one caller, and `sights_around`'s three callers pass a sight or a town, never both. The moved
modules' old names: none left in `src/`, `tests/`, `tools/`, `scripts/` or the documents that
describe the code.

*Decided while building* (the owner may overrule):

- `test_resolve.py`'s cases are split over the family's modules by what each exercises, since the suite asks for
  a test file a module; the same cases run, and their builders are in `tests/helpers/resolve_helpers.py`.

*Seen and not built:* v2.md and v3.md each name `resolve.py` once, in a note of their own.

*Tool candidates:* a test file split by the module each case exercises, done by a scratch script (once).

### C. One small change of behaviour (2027-01-02)

Core 1.11.2, a patch: one message's text. **11.** `settle_place_ambiguous` says both ways to give the category, as
designed. Shown by the unit test of the refusal, and by one of `apply_change`: a place held under two
categories is refused with nothing written, then taken with the key added.

- *Readers looked for:* `settle_place_ambiguous` and «name one with» over `src/`, `tests/`, `tools/`, `scripts/`,
  `web/`, the skill and the documents: the message's own line, its test, and v2.md's note that asked for it. Nothing
  reads the text.
- *The replay* against `436822ec`: no difference in the 16 scenarios, none of which holds this refusal. So
  the closing replay shows none from it either.

*Tool candidates:* none.

### D. Documents (2027-01-02)

No version moved: three comments and two help texts are all that changed in `src/`, and the replay against `3ec165cb`
shows no difference in the 16 scenarios. The suite passes (4,550).

| # | Shown by |
|---|---|
| 16 | engineering.md holds one note, *Two stops of one kind on a day*. The rule on a change's claim is in testing § 6, AGENTS.md, PLAN.md and `review-run`; `--expect-file` and how the query tool would work are in v2.md § 8 |
| 15 | § 4 and its row are gone; § 1 to § 3 keep their numbers |
| 13 | The eleven rows mended, each old wording searched for and gone from `src/`, the skill, the procedure and the specification. 1 also stood in testing § 4, whose grader already read it right; 10 in D-103's restaging point, the procedure's §7 reasons and workflow/skill.md |
| 14 | 10 entries over 75 lines, the ones the design names (7 over the budget as raised, below). In the specification, `rewrite_coverage.py` finds no code span, number or id lost, and one quote, which only lost its capital |
| 18 | The third column of § *What is already known*'s table |

The lengths, in lines as the budget counts them:

| Entry | Before | Estimated | Now |
|---|---:|---:|---:|
| D-83 | 118 | under 75 each | 57, with D-83a 37 and D-83b 54 |
| D-109 | 77 | 60 | 69 |
| D-20, D-85, D-60, D-101 | 85, 81, 77, 89 | 70, 72, 72, 75 | 75 each |
| D-11, D-74, D-57 | 101, 93, 90 | 92, 86, 85 | 93, 90, 88 |
| D-42, D-71 | 89, 87 | 82 each | 85, 86 |

**The budget warnings left: 13**, against 21, under the budgets D was designed for. `SKILL.md` (1,335 lines of 1,200) and the
procedure's research.md (303 of 300) stay by the owner's word, `dev/page.py` (806) by B's review, and the ten entries
for the reasons in § *Design*, D, 14: D-11, D-74, D-57, D-42 and D-71 cut and kept over, D-96, D-68, D-02e, D-16 and
D-14a kept. The owner then raised the budgets (2027-01-02): an entry to 85 lines, `SKILL.md` to 1,500,
docs/trip-planning/ to 350. Under them 8 are left: `dev/page.py`, D-11, D-74, D-57, D-71, D-96, D-68 and D-02e.

**The module budget** (owner, 2027-01-02) is 750 lines, and the web UI's server is read under it too. The server has none
over, its longest 288. In `src/` it put three more modules over, and the two B had not read were reviewed:

- `overpass.py` (766) held two things, and is split: the text of the queries, which touches no network, is
  `overpass_query.py` (243), and sending them stays (534). Every definition moved unchanged, and its 53 tests
  are split the same way. The importers' lines brought `cli/places.py` from 755 to 747.
- `runs.py` (764) stays for slice 23 (docs/plan/future/v2.md): it is one class of 477 lines, and its one separable part would
  make a family of three with 83 readers.

So 9 warnings are left: `dev/page.py`, `runs.py` and the seven entries. `tools/` stays outside the check; a note for slice 23 asks whether it should
(docs/plan/future/v2.md).

*Decided while building* (the owner may overrule):

- D-60 keeps the order of the ways out (the buffer, the rider's own stops' minutes, the limit). The design took it as said in
  the *Rule* and by D-74; neither says it, and the procedure cites D-60 for it.
- The help of `query-places --at-km` says what the code does, not only the new id: the quickest to reach stay where the
  list is cut, and of two with one detour the nearest.
- One measurement of the deleted note on requests stood nowhere else, and is now a rejected alternative of D-80c: leaving ponds
  out of the article search would save no wasted search.
- docs/development/architecture.md cites D-83b where it holds the rule, beside the documents the design names.

*The split of `overpass.py`, checked:* the replay shows no difference in the 16 scenarios. The suite run beside that replay had one
failure, in `test_shared_pace.py`, «the planner's searches go before the background's that are not sent», which reads
the clock; alone it passed 10 times of 10.

*Seen and not built:* v2.md § 8 still lists the tools A built and the refusal C mended. They leave it on the owner's word,
at the slice's close.

*Unproven until a live run:* rows 1 to 5 of item 13 change what the planner reads. Step 23's trip reads for 1 to 3.

*Tool candidates:* a list item or paragraph of a document rewrapped after an edit, by a scratch script (about 25 times).

### The close of A to D (2027-01-02)

Against `95030a08`, at `2078707b`: no document or response differs in the 16 scenarios, and every one holds. The suite passes
(4,550), with the web UI's server (69, and 4 skipped), its client (32, and its types) and the lint. The load is in
§ *What is already known*, and the 9 budget warnings left are in D above, each with its reason.

### E. The page on `main` (2027-01-02)

No version moved: a test and three documents.

| # | Shown by |
|---|---|
| 19 | The test waits until the list of runs was asked for twice. 360 repeats passed, as two groups of six processes, each group on two processors |
| 20 | Each row of the design's table done. In a clean clone with the changes applied, the commands of § *Quick start* ran as written: the install, the client's build, the page with the six example tracks, and the terminal's launcher up to Claude Code's question whether to trust the folder. `tests/repo` passes (749). The false-key check is dropped (below) |
| 21 | A first pass at `2078707b`, 64 commits: `gitleaks` finds nothing; by pattern over the 61,624 added lines no key and no home path, and one address, the placeholder `someone@example.org`; no track, image or private file added; since `41f8f109` the one changed fixture is item 25's label. To be run again on the last commit |

*Read again in Claude Code's documentation (2027-01-02):* the free plan has no access; a key goes before a subscription; an interactive
session asks once, and «in non-interactive mode (`-p`), the key is always used when present». It does not document the
`apiKeySource` line, which the design saw by trying it.

*Decided while building* (the owner may overrule):

- README.md's `uv sync` stays in the part both ways share, and each way sets the contact in its own block.
- «About 4,500» tests, and 105 of the page; counted again at the tag.
- README.md says that Claude Code asks whether to trust the folder, as it stands on *No, exit*. The design had no row for it.

*Found by CI's steps in a clean clone of `5d2defaf`, and mended:* `test_prefetch_parts.py` expected an early prefetch to answer
`ok`, which it does only where `GPX_TO_TRIP_CONTACT` is set, as in the owner's shell and not in CI. The test now sets its own.
CI's steps are run here without that variable from now on.

*Settled by the owner (2027-01-02):* README.md's part on signing in is shorter than designed. It links to Claude Code's manual for
setting up a login or a key, and keeps one warning, that the page uses a key already set without asking. `claude auth status` is
left out. The false-key check is dropped: the manual says it of `-p`, and that the page's session counts as such stays inferred.

*Added on the owner's word (2027-01-02):* README.md gives the commands for Ubuntu's AppArmor restriction, where the design had a
link: the profile first, and `sysctl` only where that is not enough, as in Claude Code's manual. On the owner's Ubuntu 24.04 the
restriction is on and bubblewrap starts with the same profile.

*Unproven until the trip:* a trip started on the page in a clone nobody has trusted yet. No trip was started there.

*Tool candidates:* none.

## The triage

Item 17, with the owner, in two batches by subject. Each finding is checked against the code
first, then put with what happened, the options and a recommendation. V2 takes one only where
the owner calls it critical, or slice 19a where it is small and worth mending; the rest go to V3
or are dropped. Their text before it is
v2.md at `95030a08`.

**Batch 1, request, page and tests: decided (owner, 2027-01-02).** Checked against the code and the
recorded runs; none was critical.

| Finding | What the check showed | Decided |
|---|---|---|
| A stated value can be cleared without the rider's words, then assumed | in none of 176 recorded request versions | slice 19a, its fix 1 |
| A choice of variant taken again leaves an earlier `adjust-variant` behind | three plans saved so, the last on 2026-11-30; `save-plan` says it (D-89) | dropped |
| `to_send` names `selection` with the nights unpinned | 2 of 5 stopped changes; neither planner was misled | slice 19a, its fix 2 |
| The page may open a day on a sentence that only starts with it | 1 of 113 matches, and about that day | dropped |
| A session cleared in the terminal goes on under another id | no run has shown it | dropped |
| The smoke label `milicz-item-tied` fails a correct checklist item | 3 of 15 kept smoke runs, two of slice 17's among them | this slice, item 25 |

**Batch 2, places and research: decided (owner, 2027-01-02).**

| Finding | What the check showed | Decided |
|---|---|---|
| A cluster too long for an hour: 38 places over 15 km | 2.3 km wide on the ground; the track winds round it | slice 19a, its fix 3: the width told |
| A worker's brief names the nearest map point, not the town the addresses give | another name in 45 of 132 places with addresses near | slice 19a, its fix 4: both names |
| A visit's length has no upper figure | one place among 85 visit claims | V3 |
| The spare-time fill still reads the older density windows | no harm found; the windows also give a town's extent | V3 |
| A search for articles by area | 3 of 5 requests refused, one match at least wrong | V3 |

*Done:* each has the destination the owner named, gone from v2.md and present there
(docs/plan/slice-19a.md; docs/plan/future/v3.md § *Three findings from slice 17's build*). The lists' two
flaky tests are items 2 and 19.

## Settled by the owner (2027-01-02)

1. **The two small changes of behaviour stay** (11, 12): one is minor, the other an update of a
   query tool that changes no planning result. The closing replay may show their differences
   and no others. *Since then 12 is dropped, § Design, C.*
2. **`SKILL.md` is not trimmed** (13). It is read for obsolete or contradicting text only. So no
   smoke run is planned for it: `rewrite_coverage.py` lists what a changed passage lost, and
   step 23's trip is the live look.
3. **The findings with no slice are triaged here**, as a task of their own (17). The small ones
   worth mending go to slice 19a, opened for them, and not to slice 19.
4. **One slice, the page on `main` included**, confirmed by the owner with the whole design done (2027-01-02).
5. **A prefetch goes on asking again for a page that failed** (D-80a unchanged). The evidence, kept
   for whoever reopens it: a timeout recovers, a definite answer never did. Carrying the
   definite answers would save about three short requests a run and change no plan or report.

Read over the 26 recorded runs that hold prefetches (2027-01-02), by what the first try of an address said:

| First failure | Addresses tried again in their run | Later tries | Addresses that answered later |
|---|---:|---:|---:|
| The Wikidata entry has no Polish article | 41 | 55 | 0 |
| A website says 404, page gone | 10 | 18 | 0 |
| A website says 403, forbidden | 5 | 14 | 0 |
| The website's name is not found | 7 | 9 | 0 |
| The connection timed out | 4 | 4 | 4 |

So the reason holds for timeouts and not for a definite answer. In slice 17's closing run:
`www.skarzycemiro.republika.pl` (404) and a `www.zamki.pl` page (403) six times each, Wikidata's
Q136785685 three times.

## Open, for the owner

Nothing.

## What it deliberately leaves out

- **Any other change to what a rider sees.** The faults of slice 17's closing run placed in
  slices 20 and 22 stay there
- **The prefetch's repeated tries** (§ *Settled by the owner*, 5)
- **The typed entries and the steps in code**: slice 19
- **The GIF, the example report and 2.0.0**: slice 24, which then checks only what is new
- **A version hosted for others.** It would need its own way to sign in (v2.md, this slice)
- **Tool candidates needed in one slice only, once or twice**: the query coverage and size
  tool, drawings compared, a proposal under two versions, which text reached the planner, the
  page's table against each message's, `look_up.py` by partial name, stand-in pages written in one
  go, a live answer turned into a recording, screenshots side by side, and four from slices 12a and 12b
  (a plan draft from a saved plan, an old run's reports, `dry_run.py --steps`, Overpass sending
  times). They stay in v2.md, for the slice that needs one
