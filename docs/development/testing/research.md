# Testing: workers apart from the planner

How the research workers and the planner are tested apart. A section of the
[testing approach](index.md), cited by its number.

## 7. Research: workers apart from the planner

| Area | How it is tested |
|---|---|
| External adapters (Overpass, the prefetch) | Real parsing code against recorded response bodies, through the `transport` parameter every external call takes (§10). No HTTP-recording library is needed. |
| Research workers | A real model on a controlled brief (§ 2, L2b) |
| The planner | A real model with saved worker results in place of research (§ 5, *The planner evaluation*) |
| A few integration cases | The planner and the workers together, live (§ 13) |

Recording a worker's whole exchange would test a historical trace, not how the
worker behaves now. HTTP replay also breaks on legitimate variation: a model
words its queries differently each run, and an unmatched request fails in
replay-only mode ([vcrpy usage](https://vcrpy.readthedocs.io/en/latest/usage.html)).

**Not built: a fixture-backed fake for variable research** (out of slice 9's
scope: a worker's web calls do not replay well, and a saved or authored
worker result stands in its place). What it would be is kept here. **Variable
research is answered by a fixture-backed fake, not by sequential stubs.** A stub that returns A on the first call and B on the second encodes one
call order. A fake takes a structured request (the candidate, the claim, the
route interval, the date) and answers from a small frozen dataset:

| Situation | The fake's answer |
|---|---|
| A request the dataset covers | The matching findings |
| A covered scope with nothing in it | An explicit empty or inconclusive result |
| A valid request outside the dataset's coverage | A fixture-coverage error |
| An invalid request | A refusal; the test judges how the planner handles it |
| Repeated requests past the spend | The research budget, enforced |

A fixture-coverage error is not proof that the planner failed, and it is never
turned into "no results" evidence. A test asserts the coverage it needs and how
the findings were used, not the exact calls, unless a call is itself a
requirement.

Contract drift is caught by validating real and fake results against the same
`WorkerResult` contract, by keeping realistic partial and error results in the
dataset, and by keeping a few real handoff tests.

### The worker benchmark, live

One research worker on a real model, given a fixed brief, over k trials and
compared with the last set (L2b, slice 9 task 7). It measures what the run
benchmark measures over recorded traces (§ 4, *The run benchmark*, the
`/workers` rows), on a brief that does not change between the sets compared.

```bash
cd T/repo && uv run --group trials python scripts/testing/worker_trial.py tests/fixtures/workers/<case> [--trials N] [--pages-from DIR] [--stand-ins] [--write-baseline]
uv run python scripts/testing/worker_trial.py tests/fixtures/workers/<case> --set T/results/worker-<case>-<stamp>.json [--write-baseline]
```

- **The cases.** Two briefs per worker, because they measure two different
  things. An *empty* brief (`sights-empty`, `services-empty`), the worker's
  brief with nothing in it, measures the fixed cost of its definition and the
  contract: what it reads before it stops, whether it reads the schema, its
  tokens. It needs no web, so its spread is the model's alone. A *constant*
  brief (`sights-constant`, `services-constant`), route 1's own, measures
  research behaviour: spend order and cap, off-brief queries, the writing
  turn. What it found is judged against the seed labels (S-7 for the
  sights, S-11 for the services), reported as k of n with no threshold,
  since the web varies. A *url-only* brief (`sights-url-only`) is the
  constant brief with its prefetched websites taken out and their addresses
  left as starting points, as the next brief version: the website arm of the
  prefetch's format test, read beside `sights-constant` on the same pages
  (slice 9b's T4). A website that answered a claim cannot be taken out
  without the brief asking more, so such a brief is refused.
- **A case** is an L2b `scenario.json` (§ 8): its `state` a script cut at a
  step (`cut: step`, `script`, `until`) and the brief taken there
  (`brief: {worker, kind}`, `kind` `empty`, `constant` or `url-only`); each
  label carries a `judge` that reads the worker's own file.
  `source_for_claim` holds when the candidate's claim is `confirmed` by a
  source on a host known independently, the worker's own or a prefetched page
  cited by its id (S-7: the fortress's `hours` on `forty.pl`; S-15: Kościół
  Pokoju's `access` on `kosciolpokoju.pl`, whose homepage the full-text arm
  carries and the url-only arm names).
  `ride_date_named` holds when a claim, note or uncertainty names the ride
  date's weekday or its trading status; the date alone is not enough, since
  «hours on 2026-11-28 not settled» says the hours were not found.
  `condition_stated` holds when the candidate's notes or claims state a
  condition on a visit, booking or a guided tour only, in English or Polish
  (S-12: Krzyżowa's palace, a tour arranged ahead in route 1's run).
  `contact_for_lead` holds when the candidate's claim is not `confirmed` and
  its notes carry a phone number or an email, and is not judged where the
  claim is confirmed (S-13: the fortress's `hours`). The turn order is not
  labelled: S-14 read it from `retrieved_at`, which a worker with no clock
  makes up, and was dropped with the save's own order check (slice 9b,
  item 4). All are proxies a model grader would replace (§ 4). Not labelled yet: a
  mapped opening time the operator contradicts, both cited, which needs a
  case whose mapped hours are known to be wrong, and a grader.
- **The state** is the case's script replayed to its step by the code under
  test, so the brief is what that code writes from fixed inputs. A brief that
  moves with the code shows as a different `brief` digest. The prefetch's
  answers are the scenario's authored stand-ins (D-100), whose summaries and
  pages say only that they are not kept, so a worker reading them reads
  nothing; the runner gives each stand-in the body of the same URL from a
  recorded run where one kept it (`workers/prefetch/`), the scenario's own
  run first, then the source checkout's `runs/` and any `--pages-from`
  folder, newest first (slice 9b, item 1). Only the bodies change: the
  attempts and their times stay the stand-in's, so the replay makes the same
  requests, and the pages, third parties', are read where they are and never
  copied into a fixture. A page no run kept stays a stand-in. How many of
  each is the trial's `pages` version, so a set on stand-ins and a set on
  pages are not compared as alike; `--stand-ins` keeps them all. The empty
  brief is the worker's newest brief copied as the next version, with no
  candidates and a quota of zero, and listed in the manifest so the path hook
  allows its write.
- **The session.** The Agent SDK (§ 11), project settings only, the
  worker's tools and `Agent`, no skill listed. The main session is told to delegate the brief
  and nothing else, as the skill delegates; it runs on Sonnet at high, the
  smoke run's planner setting (owner, 2026-12-07), since on Opus, the launcher's
  default then, its handover was 20–45% of a constant trial's cost and over 90% of an
  empty one's. The worker's model is its definition's. Read deny rules keep the session
  out of every transcript folder, every session's scratch, the source
  repository and `T/results`. The worker's own path hook (D-91) limits it to
  its run and the two shared documents, and no Bash runs, so the sandbox of
  § 12 is not needed.
- **What it records**, per trial: the run benchmark's `/workers/<agent>`
  figures (its trace from the session's transcript, with any prefetched URL
  the worker fetched again, `prefetched_fetched`); § 4's properties on
  the run (most skip, since a worker trial has no plan); the labels; the
  time; the cost as the SDK billed it, the worker's share apart; and the
  versions it ran under: the package, the commit, the worker's model, the
  main session's model and effort,
  Claude Code and the SDK, and digests of the instructions (the worker's
  definition, `research-worker.md`, `source-records.md`), the contract and the
  brief. The runner, not the model, saves the result with
  `save-worker-result`, so the save's codes are the command's.
- **The time.** The wall time is the SDK's, from the query to its result.
  The worker's span comes from the `SubagentStart` and `SubagentStop` hooks,
  and each tool call's time from its `PreToolUse` and `PostToolUse` (or
  `PostToolUseFailure`) hooks. A call with no result is timed as unknown.
  Each turn's model time, and the worker's model, tool and idle split, come
  from the transcript. The SDK hands over a worker's messages in bursts, so
  their arrival times no turn: by it, the first trial's first turn took
  0.14 s. Nothing is graded on time, since the web and the API vary.
- **The comparison.** Each measure's spread (min / median / max, with the
  number of trials that have it) beside the baseline's; how many trials read
  the schema, fetched a prefetched page again, or had a `confirmed` saved as
  a `lead` (`below_bar`, the intake's `worker_claim_below_bar`); of the
  hours answered, how many carry a schedule and how many of those the tool
  cannot read (D-109); the save
  codes and off-brief words seen; the labels as k of n, an unjudged trial
  not among the n;
  and which versions differ. Nothing fails. A different model or instruction
  digest means the sets compare different things: such a set becomes the new
  baseline once it is reviewed (§ 8).
- **When it is run again.** On a change to a worker's definition, to
  `research-worker.md` or `source-records.md`, to the WorkerResult contract or
  its example, to the code that writes a brief, or to the workers' model,
  each time before and after the change. The empty cases go first: they are
  cheap and show a change to the fixed cost on its own.
- **Reading a difference.** Three trials give a wide spread: route 1's
  sights output ran from 30.8k to 42.4k. A figure has moved when the new set's
  median is outside the baseline's min–max. Inside it, the set says nothing
  either way; run more trials (`--trials`) before concluding. For a constant
  case, the web changes between sets, so run the *before* set on the same day
  as the *after* set (both from worktrees, one per commit) rather than
  comparing with a baseline weeks old. A label's k of n moves with the web as
  much as with the worker; read it beside the trials' own results.
- **What a failure means.** Nothing fails. A measure outside the
  baseline's spread, a refused save or a new save code says the worker's
  definition, the contract, the brief or the model moved it: the table below
  says which to read first. A label missed in k of n says as much about the
  web that day as about the worker.
- **What each kind of change should move**, the measure to read first:

  | Change | Cases | Measure |
  |---|---|---|
  | the fixed load: `research-worker.md`, `source-records.md`, a worker's definition | both empty | `peak_context_tokens`, `output_tokens` |
  | how a result is written (each fact once, fewer fields) | both constant | `writing_turn_output_tokens`, `output_tokens` |
  | the contract or its example (an enum, a field's type) | the constant cases | `refused_saves`, `save_codes`, `schema_read` |
  | what the brief shows or the path hook allows | the constant cases | `refused_calls` and `refused` |
  | spend order, the cap, the quota | the constant cases | `save_codes` (`worker_not_breadth_first`), `web_calls`, `retrievals_spent` |
  | the workers' model | all four | every measure; a new baseline |

  The coordinator's own load is not measured here: in a trial it only
  delegates. A change to the planner's environment is the run benchmark's
  (§ 4) and the planner evaluation's (§ 5).
- **The trial directory.** T is a directory of its own, outside the scratch
  folders, with a worktree of the commit under test at `T/repo`. The runner
  refuses the source checkout. Each trial's run moves to `T/results/runs/`
  afterwards, so the next trial does not see it.

  ```bash
  T=~/gpx-trial-workers
  git worktree add --detach $T/repo HEAD && (cd $T/repo && uv sync)
  # an uncommitted change under test: copy its files in, the same paths
  git diff --name-only | xargs -I{} cp {} $T/repo/{}
  # ... run the cases; then
  git worktree remove --force $T/repo
  ```

  A worktree holds the commit only, so an uncommitted change is copied in,
  new files included (`git status --short` lists them). The trial's
  `versions` then name the commit it was copied onto with `dirty` true where
  `src/`, `docs/` or `.claude/` changed: say in the record which files were
  copied. The *before* set runs in a worktree of the commit
  without the change.

- **The quotes.** A worker reads a fetched page through a summary, so a line it
  quotes may not be the page's. `uv run python scripts/measure/quote_check.py
  T/results` lists the pages it would ask for and, with `--send`, places each
  quote in the page's own text, only in what the worker read, nowhere, or
  unknown where the page cannot be read. Run it the day of the set. Given a
  run's folder in place of `T/results`, it reads that run's workers from the
  session its manifest names, and keeps the pages in `runs/<run id>-quotes/`.
- **Worked example.** The first set (2026-11-26, three trials each, workers
  on `claude-haiku-5-5`): the empty briefs at 15k peak context and 1.5k to
  2.2k output, four turns, no schema read; `sights-constant` S-7 0 of 3, one
  trial finding the operator's visiting rules and keeping the hours a `lead`
  where a portal disagreed, two reaching only its home page, the judge
  reading each claim correctly. `tests/scripts/test_worker_trial.py` builds each
  state and stands route 1's recorded sights result in for the worker's. It
  reproduces the recorded run's figures (5 sources over 12 retrievals) and
  S-7 met.
  With the operator's page removed, S-7 is missed.
- **Adding a case.** A folder under `tests/fixtures/workers/` with its
  `scenario.json`: a state cut where the brief is written, the brief's
  worker and kind, and a label with a judge where the brief has a known
  answer. Run it with `--write-baseline` and review the set.
