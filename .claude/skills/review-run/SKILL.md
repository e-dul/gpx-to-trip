---
name: review-run
description: Review a closed planning run for development — its outcome, the issues it showed checked against the slice files, the owner's feedback, the transcript's figures, the calls that failed, and the tools that were missing — and write the review for the owner's triage. Development only; started by the owner or a slice's closing-run step, never by a /plan-trip run.
---

# Review a run

A planning run is evidence for the next slice. This skill writes down what a
run showed, in the same sections every time, so that no review depends on
the owner asking for each part. It judges nothing the procedure decides: a
finding is something the run showed, not a rule.

Invoke `/dev` first: its commands, rules and memory apply. Never commit.

## Inputs

- **The run**, `runs/<run>`, closed. Work on a scratch copy
  (`cp -r runs/<run> <scratchpad>/`): a closed run refuses every command,
  reads included, and a tool may write beside what it reads.
- **The session's transcript**: the `.jsonl` under
  `~/.claude/projects/<project>/` that names the run id (`grep -l <run-id>`),
  `<project>` the repository's path with every `/` a `-`. The owner may
  name it. A run with none (a replay) skips the transcript's sections and
  says so.

What each file of a run holds is docs/trip-planning/run-layout.md. Read a
script's `--help` before its first call.

## Steps

1. **Collect**, each once, into the scratchpad:
   - `uv run python scripts/measure/run_stats.py <copy>`
   - `uv run python scripts/measure/transcript_stats.py <transcript> --run <run-id>`
   - `uv run python scripts/testing/grade_run.py <copy>`
   - the run's `notes.md` (its `lesson` notes first) and `dialogue.jsonl`,
     the rider's messages read in full;
   - the last `report-v<N>.md`, read as the rider reads it; its day
     timelines are the plan's days and stops, so no script prints them.
2. **Check each issue against the plan.** Search `docs/plan/slice-*.md`,
   docs/plan/engineering.md and docs/plan/future/ for it. An issue held
   there is *held*, with the file and section; anything else is *new*.
   Never re-open a decision a slice file records as made.
3. **Write the review** to `docs/plan/review-<run-id>.md`, in the sections
   below. It is input to triage (docs/documentation.md § A finding lives in
   one place): once each finding has its home, the file is deleted.
4. **Report** to the owner the new findings, one line each with the slice
   proposed, and the path of the review.

## The review

In this order, each section present even when empty ("none").

1. **The run**: its id, route, package version (`manifest.json`), the
   planner's and the workers' model and effort, the outcome (`status`, the
   plan version accepted), and one line on what the rider asked.
2. **Observed issues**: what went wrong or cost the rider a turn — from the
   dialogue (a correction, a question the rider had to ask twice, a
   challenge), the report (a line a rider cannot tell apart from another,
   a figure that reads wrong), the graders' `fail` and `warn`, the `lesson`
   notes. Each:
   what happened, with a quote or a figure; *held* (where) or *new*.
3. **Coverage of the slice**: the slice the run closes — the active one's
   file, or for a closed slice its text at the commit docs/plan/history.md
   names. One row per task or batch whose outcome a run can show: what it
   built, what in this run reads it (a call, a document, a figure, a line of
   the dialogue), and the outcome — *met*, *not met*, *partial* or *not
   exercised*. A task that says its effect is unproven until a live run
   (AGENTS.md § Working approach) has its claim checked here. A *not met* or
   *partial* row is also an issue in § 2.
4. **The owner's feedback**: left empty for the owner, as
   `- ` lines. Read it before the review is closed; a point there that is
   not yet an issue becomes one.
5. **Transcript stats**: the figures, copied from the scripts and not
   recomputed: turns, first and peak context, output tokens, cache read,
   wall time split into model, tools and idle; per worker the same with its
   retrievals; the largest results. Beside each, the last reviewed run's
   figure where a slice file holds it.
6. **Errors during execution**: every failed call from `transcript_stats`'
   *Failed calls* and `run_stats`' *Refused calls*: the call, its error, and
   whether it was retried and how it ended. A refusal that worked as
   designed says so; one that cost a retry for a reason a tool could have
   prevented is an issue.
7. **Missing tools**: where the planner worked around a missing command (a
   file read or a search where a `query-*` command answers, a script over a
   run document, which `transcript_stats --scripts` lists and counts, a figure worked out by hand, a loop in `run_stats`'
   *Repeated calls*), and what the owner or this review did by hand that a
   script could do. Each with how often, and what the tool would replace. A
   figure from the planner's script that reached the rider, the plan or the
   report is an issue of the run, not a candidate: a script may inform a
   judgement, never supply a figure.
8. **Where a test could have caught it**: for each new finding a code
   fault (not a planner's choice or a missing tool), the lowest level that
   reproduces it (testing § 2, § 3) and the case design could have set:
   a reader the grep missed, a sweep column for an input the rule ignored,
   or a dry-run case for a shape no scenario held (AGENTS.md § Working
   approach). Each such fault is added as a strict expected failure at that
   level before the review is reported (testing § 3, *A fault a live run
   finds*), and the review names the test.

**Each new finding** ends with `[triage: <slice>]`, the slice proposed for
it by PLAN.md § Slice order and the slices' scope; `[triage: ?]` where none
fits. The owner marks it; the agent moves it (docs/documentation.md § A
register is triaged by marks).

More sections come only when a review shows one is needed.
