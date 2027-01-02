# Slice 18 — consolidation, and the page on `main`

**Status: scope final (owner, 2027-01-02), not designed.** 25 items, item 17 done. The scope is
the owner's of 2026-12-30 and -31 (docs/plan/future/v2.md § *The slices*), filled in from the
registers, from measurements at `95030a08` (core 1.11.1, web UI 0.1.11) and from the triage.

**To pick up:** the design. Read § *What it holds*, § *Settled by the owner*, § *What is already
known* and § *Open, for the design*. Each item's evidence is still where its row names it,
most of it in v2.md, and moves here at the design. No task is designed yet.

## What it is for

Slices 15 to 17 added a page, a layer of steps and a new way to find places. This slice
brings the code, the documents and the development tools back into shape before slice 19
builds on them, then puts the page on `main`, where a person can try the planner with
README.md alone.

It has two parts, in this order. **The consolidation** (A to D) changes no product
behaviour but for the two small items of C. **The page on `main`** (E) publishes what the
consolidation leaves. E comes last, so what is published is what was checked.

## What it holds

The headings are v2.md's unless a file is named. *Edge* is where the item stops in this slice.

**A. Development tools**

Taken where the work was done by hand in two slices, or three times in one, or where the
owner's triage placed the item here. The rest stay in v2.md (§ *What it deliberately leaves
out*).

| # | Item | What improves | Edge | Detail |
|---|---|---|---|---|
| 1 | `replay_versions.py --jobs N`: scenarios replayed several at a time | the check every task runs: 2 min 47 s today, about 90 s by hand six at a time | a timing comparison stays at one job | docs/plan/engineering.md § *Two development tools for comparing versions* |
| 2 | The replay's message of the prefetch's seconds no longer read as a difference | 1 is usable: a loaded machine makes «0.1 s» against «0.0 s», and the test that two replays agree fails | the comparison, never the message | § *From slice 17's closing run*, its last «seen while building» |
| 3 | Replay differences grouped by path and counted over all scenarios, with a filter for those that differ only in given strings | a change's effect read in one table, not in 16 lists | | § *From slice 16's build*; § *From slice 12b's build* |
| 4 | One reader over every recorded run: each document of a kind read through today's model, with a check or a count over it | a rule tried on all recorded runs before it is built; the days ranked again under another order, and the hills counted among the first sights, are its first two uses | reads only, sends nothing | § *From slice 16's build*; § *From slice 17's closing run* |
| 5 | A recorded run's last steps replayed on a copy with changed readings, the network off | trying a change on real data, done by scratch script in three of slice 17's tasks | | § *From slice 17's closing run* |
| 6 | `quote_check.py` on a run, not only on a trial's results | the lines a worker quoted checked after a real trip | pages still asked for only with `--send` | the same |
| 7 | The scripts a session ran, counted and sorted by use, in `transcript_stats.py` | each run review counts the planner's Python calls by hand | | § *From slice 16's build* |
| 25 | The smoke label `milicz-item-tied` asks for the palace, not for any item that names Milicz | a correct item, «no shop is mapped near the route until Milicz», no longer fails the run | the scenario's label alone; added by the triage | `tests/fixtures/smoke/multi-day-short/scenario.json` |

**B. Code structure**

| # | Item | What improves | Edge |
|---|---|---|---|
| 8 | The three modules over 800 lines reviewed for what they hold: `resolve.py` 898, `cli/places.py` 876, `dev/page.py` 806 | one responsibility a module | a review first, not an automatic split |
| 9 | The package's shape checked as in slices 10b and 12a: families at the root, what `cli/` holds beside `steps/`, fan-out, duplicate types | slice 19 moves more handlers onto `steps/`, so its shape is settled first | no handler moved for its own sake |
| 10 | The cause of the slower replay found (§ *What is already known*) | `resolve-stops`, `rank-candidates` and `save-report` are on the rider's wait | mended here only where no document changes; otherwise a finding |

**C. Two small changes of behaviour**, each placed here by the owner's triage

| # | Item | What improves | Edge |
|---|---|---|---|
| 11 | `settle_place_ambiguous` names what its caller can write: `--category` on the command line, a `category` key in an `apply-change` draft | the planner repairs the draft at the first try | the wording alone |
| 12 | Several `--at-km` in one `query-places` call | three loops, of 5, 3 and 3 points, in slice 17's closing run become three calls | how the answer is grouped by point is the design's |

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
| 22 | The branch pushed, CI green on it | the push is on the owner's go |
| 23 | One real trip from a clean clone of the branch, by README.md alone | on the owner's go, best by someone else on another computer |
| 24 | `main` moved to the same commit, and a 1.x tag | on the owner's go |

## Done when

The consolidation, by PLAN.md's rule for one:

- The load re-measured against slice 12a's figures: the planning load,
  `research-worker.md`, the development default and the package, each growth named with its
  reason
- One replay of all scenarios against `95030a08` shows no difference but those items 11 and
  12 claimed; the suite, the web UI's tests and the lint pass
- Each budget warning of § *What is already known* gone, or kept with its reason here
- Each tool of A used once on a recorded run, and `--jobs` gives the same differences as one
  job on all 16 scenarios

The page on `main`:

- A person with a clean clone and README.md alone plans a trip on the page, and ends with a
  closed run whose report serves what they asked for or names it as not served. The trip is
  on the branch's commit, and `main` is then moved to that same commit
- Every finding of the publication check is mended or accepted by the owner before the push
- CI is green on the tagged commit

## What is already known

Measured on 2027-01-02 at `95030a08`, before any change.

**The load** (bytes ÷ 1000), against slice 12a's close:

| Figure | 12a | Now | |
|---|---:|---:|---|
| `SKILL.md` | 73.3 | 82.4 | +9.1: 1.4 by slice 15's close, 0.6 in slice 16, 7.1 in slice 17 |
| The procedure | 88.0 | 92.1 | +4.1 |
| Planning load, the two together | 161.3 | 174.4 | +13.1 (8%) |
| `research-worker.md` | 16.5 | 16.9 | +0.4 |
| Development default, without a slice's head | 29.7 | 32.5 | +2.8, most of it the `dev` skill's list of commands |
| `src/gpx_to_trip`, files and lines | 167, 50,896 | 184, 55,880 | +17, +4,984 |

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

**The branch.** `wip_v2` is 58 commits ahead of `main` and none behind, so `main` can move to
it without a merge commit. This clone knows no remote
branch of it, and v2.md says it was not pushed, so CI has not run on it. Git's `v1.0.0..`
range holds 465 changed files. README.md names neither `socat` nor the AppArmor profile; the
profile is in testing § 12. `gh` is not installed here, so CI's result
is read on GitHub.

**The publication check has a model**: slice 13's, its text at `4ab0571`, task 7. It ran `gitleaks`
over the whole history and grouped the findings for the owner (T-1 to T-5). Already decided
there: the commits' author address and the user name in fixture paths stay.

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
| The smoke label `milicz-item-tied` fails a correct checklist item | one of the three smoke runs before slice 16's change | this slice, item 25 |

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
   and no others.
2. **`SKILL.md` is not trimmed** (13). It is read for obsolete or contradicting text only. So no
   smoke run is planned for it: `rewrite_coverage.py` lists what a changed passage lost, and
   step 23's trip is the live look.
3. **The findings with no slice are triaged here**, as a task of their own (17). The small ones
   worth mending go to slice 19a, opened for them, and not to slice 19.
4. **One slice, the page on `main` included**, looked at again when the whole design is done.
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

## Open, for the design

- How `query-places` groups its answer for several points, and what `--within-km` means then (12)
- Whether the refusal's wording is the caller's, or one sentence true for both (11)
- Whether 4 and 5 are one script or two, and where they stand beside `open_copy.py`
- What made the three commands slower: the clusters and the places inside a stop are the first
  suspects, not checked (10)
- The 1.x number: a repeatable `--at-km` is a change of contract, so a minor version by the
  project's rule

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
