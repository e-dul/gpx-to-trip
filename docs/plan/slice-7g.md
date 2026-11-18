# Slice 7g — development checks, document budgets, and the first consolidation

**Status: closed 2026-11-14.** Every task done; 7.3's target set at 100 KB by
the owner, and the trimming toward a smaller load carried to
docs/plan/slice-8c.md with this file's own removal. Started when slice 7e
closed. Created
2026-11-11 from the project owner's review of the development flow; reviewed
by the owner 2026-11-14, which set the decisions below. Its tasks change no
product behaviour. The code-structure work it once held (task 10) is
docs/plan/engineering.md § *The handlers take the shape*, built by
docs/plan/slice-8c.md.

The high-impact, low-cost half was done on 2026-11-11 and is not repeated
here: the retired-id index (docs/specification.md § 10) and
`tests/test_documentation.py`, retired assumptions and D-22's old body deleted,
docs/documentation.md § *How a document stays current* (finding lifecycle,
slice closing, rule admission), three self-review items, PLAN.md § Next action
cut to the active slice, and the external review triaged into
slice 7f (docs/plan/history.md) and deleted.

## What it is for

**Rules held in prose decay the way the product's did.** The 2026-11-08
external review found that obligations resting on coordinator instructions are
where the product fails; the development rules have the same shape. *Unknown is
never zero* was a rule when the density defect shipped, the dependency table in
docs/development.md drifted from the imports, and docs/documentation.md said
plan files are deleted or promoted while every one of them stayed. A rule here
becomes a test, a generated file, or a budget, or it is not added.

**Documents grow by appending corrections.** Measured from git history on
2026-11-11, lines added against deleted: docs/specification.md 2438 / 225,
docs/trip-planning/procedure.md 1313 / 201, docs/plan/engineering.md 1763 /
119, QuickStart.md 1342 / 155. On 2026-11-14, 21 of 73 `D-`/`A-` entries were
over 40 lines, the largest D-40 (104), D-36 (94) and D-32 (83).

**How lines are counted**, the one method every figure here uses:
`git ls-files -co --exclude-standard '*.md' | grep -E '^(docs/|\.claude/|[^/]+\.md$)' | xargs wc -l`
for Markdown, and the same over `src/gpx_to_trip/*.py` for code. On
2026-11-14: 20,715 lines of Markdown, 18,254 of code. The 2026-11-11 figure
(18,556) was taken by an unrecorded method and is not compared against.

## Decisions (owner, 2026-11-14)

- **Closed slice files are emptied, then deleted**, with a one-line history
  index left behind — slice, date closed, closing commit, the `D-` entries it
  produced — in docs/plan/history.md. Git holds the full text.
- **Task 7's baseline is re-measured when task 7 starts**, by the method
  above, and the key documents carry their own targets so that deleting old
  plan files cannot make the cut look done.
- **Budgets warn, never fail.** An exception list grows into a list of ignored
  files; a warning stays visible, and a threshold is adjusted once enough runs
  show where it should be.
- **The state summary is not tracked.** A command generates it on demand, as a
  snapshot of one commit, when a review or a session needs it.
- **A `D-` entry keeps decision, reason and rejected alternatives, and its
  detail**: the budget is about 60 lines and a warning, not a cut; only text
  another layer already states is removed. Git holds earlier text.
- **SKILL.md keeps its rules**; only the command and flag lines are
  generated, and the effect on its size is measured.

## The tasks

In the order that makes each next one safe: 5 → 3 → 4 → 7.1 → 7.2 → 8 → 9 →
7.3 → 7.4. Budgets first, so every cut has a number; the skill's generated
sections before the load cut, so the cut measures what is left.

- [x] **1. A marker test for the layer documents** — done 2026-11-11:
      `tests/test_documentation.py` fails on a retired entry's status
      (`**Superseded`, a `Spent` or `Overtaken` table cell, strikethrough) and
      on *used to*, *formerly* and *previously* in the nine layer documents.
      The domain words (a source's `superseded` status, a version that
      `supersedes` another, retrievals `spent`) do not match, and the seven
      sentences that did were rewritten in the present tense rather than
      allowlisted.
- [x] **2. An architecture test** — done 2026-11-11, as rules rather than an
      edge list, so a legitimate new import needs no edit:
      `tests/test_architecture.py` asserts no cycle, no CLI import from the
      core, no group importing another group or `cli`, the network in
      `overpass` alone, `geo` standing alone, and no model or harness import.
      Each was shown to fail on a deliberate violation. The sixth rule — a run
      document is resolved only through `runs` — does not hold today
      (`research.latest_merged_candidates` globs the run directory) and is
      slice 8a (docs/plan/history.md)'s, with its fix.
- [x] **3. A generated state summary, on demand** — done 2026-11-14:
      `scripts/state_summary.py`, output in the gitignored `docs/generated/`;
      docs/development.md lost its dependency column and its check list. One command — a script
      under `scripts/`, not a package subcommand — writes a snapshot of the
      current commit to an untracked path (gitignored): modules with line
      counts, the import graph, the model list with each pair of models
      sharing most of their field names, the `validate` checks, and the
      subcommands. Field overlap is reported, not failed on (`Candidate` and
      `MergedCandidate` legitimately share fields). docs/development.md drops
      the hand-kept inventories the snapshot holds and names the command
      instead.
- [x] **4. A review input contract** — done 2026-11-14, in
      docs/documentation.md § How a document stays current., once task 3 exists: an external review
      is given the code at a named commit and the snapshot generated from it,
      never a hand-written dossier, and its findings are checked against the
      current code before they are triaged. The 2026-11-08 review was two days
      stale when it was read, because it was written from
      the slice-7a map dossier. One paragraph in
      docs/documentation.md § How a document stays current.
- [x] **5. Document and module budgets, as warnings** — done 2026-11-14:
      `tests/test_doc_budget.py`, 59 warnings on its first run, each check
      shown by a test of its own to find an item over budget.
      `tests/test_doc_budget.py` emits a warning per item over its budget and
      never fails: a `D-` entry about 60 lines (40 until 2026-11-14), a slice file about 250,
      PLAN.md § Orientation and § Next action together about 120, a module
      about 800, a CLI handler about 60. **The key documents that grow** —
      docs/specification.md, docs/trip-planning/procedure.md,
      `.claude/skills/plan-trip/SKILL.md`, docs/plan/engineering.md,
      docs/development.md, PLAN.md — each carry a size budget too, set from
      their size when task 7 starts. A module over budget triggers a
      responsibility review (review STR-01), not an automatic split.
      Thresholds are adjusted after the warnings have been read over a few
      sessions; each adjustment is a one-line diff in the test.
- [x] **6. A slice's *Done when* holds a request-level outcome** — done
      2026-11-11: the rule is in PLAN.md § Planning the next slice, and 7e's
      *Done when* gained *the closing plan answers its request*.
- [x] **7. The consolidation pass.** Baseline re-measured at its start by the
      method above and written here; acceptance is per sub-task. **Baseline,
      2026-11-14**: 20,827 lines of Markdown, 18,254 of code; key documents
      specification.md 2,682, procedure.md 1,086, SKILL.md 717,
      engineering.md 1,839, development.md 967, PLAN.md 812 — the figures in
      `tests/test_doc_budget.py`.
      **After, 2026-11-14**: 12,485 lines of Markdown (−8,342), 18,254 of
      code; specification.md 2,672, procedure.md 1,067, SKILL.md 637,
      engineering.md 1,839, development.md 965, PLAN.md 820 (over its 812 by
      the consolidation cadence and the findings paragraph; warned). Package
      0.2.3.
  - [x] **7.1 The oversized `D-` entries reviewed** — done 2026-11-14. A
        first pass cut 22 entries to about 40 lines; the owner then set
        **detail over compaction**: the budget is about 60 lines, the 22
        entries were restored, and only text another layer already states was
        cut — D-40's module placement (docs/development.md § The package) and
        D-36's history of two retired fields, now one rejected line. Seven
        entries stay over 60 (D-40 93, D-36 92, D-32 83, D-27 66, D-31 66,
        D-23 62, D-29 61), each warning read and kept for the measurements its
        decision rests on.
  - [x] **7.2 Closed slice files emptied and deleted** — done 2026-11-14:
        slices 4, 5, 6, 6a, 7c, 7d, 7a and 7e, passes 1 and 2, the slice-7a
        map and its dossier, and slice x — 13 files, about 8,300 lines — each
        with its line in docs/plan/history.md, the full text at `2a69747`. None held an open
        item; slice x's checkboxes were the entries it had distributed. Moved
        before deleting: the evidence behind slice 7f's (docs/plan/history.md) three
        decided rules (from 7c), and pass 1's deferred *plan opens as a
        recommendation* (to docs/plan/future.md). The decisions they rest on are
        in their `D-` entries, kept whole by 7.1. Every path citing a deleted
        file names the slice and points at docs/plan/history.md.
  - [x] **7.3 The planning load trimmed**, after task 9 — **done
        2026-11-14** against the owner's 100 KB target (below). Baseline:
        slice 7e task 19's re-measurement by 7a's method —
        SKILL.md, procedure.md and vision.md § Non-negotiables, the
        specification excluded: 107,691 bytes, ≈ 26.9k tokens. **Target:
        SKILL.md and procedure.md together at or under 100 KB** (owner,
        2026-11-14; 70 KB at first; 102,499 bytes when the task started). Where the weight is: the restatements of `D-` rules in
        both documents (cite the id, docs/documentation.md's third test), and
        procedure prose for steps the skill does not run, now §7 alone.
        **First target, §9** (owner, 2026-11-13): the report's sections and
        what each carries are code's — `report.SECTIONS`, the header, the
        refine section (D-16) — so §9 states the obligation once and cites the
        template. No §9 obligation may be lost (slice 7a task 8's
        acceptance), checked against the closing run's report. **Also in
        scope:** the ~13 KB of development instructions — CLAUDE.md,
        AGENTS.md, both `.claude/rules/` files, the owner's memory index —
        that load into the coordinator's session although planning needs none
        of them (the workers drop them with `omitClaudeMd`). Find a way for the
        planning entry point not to load them, or record why it cannot.
        Re-measured after, by the same method.
        **Done 2026-11-14**: procedure §9 states its obligations and cites
        `report.SECTIONS` for what each section carries; SKILL step 5 drops
        what the tools already enforce and cites their `D-` entries; one stale
        flag reference fixed (task 9). SKILL.md 38,122 → 33,059 bytes,
        procedure.md 64,377 → 63,476: **96,535 bytes, within the 100 KB
        target.** 70 KB would have meant compacting procedure §6 (14 KB) and §4
        (8 KB), the contract text itself, against the owner's *detail over
        compaction*; further trimming is docs/plan/slice-8c.md's.
        **The development instructions cannot be kept out today**: the
        coordinator is the interactive session, Claude Code loads the project
        CLAUDE.md and its `@` imports into every session in the repository, a
        skill cannot unload context, and a subagent — which can drop them with
        `omitClaudeMd` — cannot hold the conversation with the rider. Removing
        them would mean moving the development instructions out of the
        auto-loaded CLAUDE.md, which changes every development session and is
        the owner's call.
  - [x] **7.4 The cadence written into PLAN.md § Planning the next slice** —
        done 2026-11-14: a consolidation slice after every two or three feature
        slices, 8c the next.
- [x] **8. Plan files form a queue** — done 2026-11-14. A slice file cites
      specification ids, code, the registers (engineering.md, future.md,
      history.md) and only its predecessor. `tests/test_doc_budget.py` warns on
      a slice citing more than one other slice — six do today (7, 7b, 7f, 7g,
      8a, 8b), against up to 15 on 2026-11-11 — and
      `tests/test_documentation.py` fails on any path to a plan file that no
      longer exists, shown once on a synthetic path.
- [x] **9. SKILL.md's command lines checked against the CLI** — done
      2026-11-14, as a check rather than generation. Generating the lines from
      `--help` would have dropped what the hand-written ones carry — the
      run-relative paths and the `--phase` each step uses are rules — and
      saved nothing: the skill holds 22 command lines in 717. So
      `tests/test_skill_commands.py` reads every `uv run gpx-to-trip` line in
      SKILL.md against the parsers (subcommand, required options, positional
      count, known flags) and every flag its prose names. It found one stale
      reference on its first run, "every later `--gpx`", which no command has.
      SKILL.md's size is unchanged by this task (717 lines, 38,122 bytes); the
      cut is 7.3's.

## Deliberately not here

- **A type checker.** pyright in strict mode would catch an `Optional` read
  as a number, but the cases found so far were guarded, and a new dev
  dependency needs a demonstrated need. The trigger: a second unknown-as-zero
  defect ships.
- **More prose rules.** A proposed rule passes docs/documentation.md's
  admission test or is not added.
- **Product fixes.** The review's findings are in 7f and the closing run's in
  docs/plan/engineering.md.
- **Code structure and engineering.md's triage** — the handlers' shape, the
  `cli_*` package, the `models` split, done items cleared from
  engineering.md. docs/plan/slice-8c.md, before slice 9.

## Done when

- `uv run pytest` runs the documentation and architecture tests, each shown
  once to fail on the defect it exists for, and the budget test, shown once to
  warn on an item over budget.
- One command produces the state snapshot, and docs/development.md holds no
  inventory the snapshot also holds.
- 7.1 and 7.2: no `D-` entry over its budget without its warning read and
  answered, every listed slice file deleted with its line in
  docs/plan/history.md, no assertion weakened and no `D-` id unresolved.
- 7.3: SKILL.md and procedure.md together at or under 100 KB by 7a's method,
  with no §9 obligation lost, and the development instructions either kept
  out of the planning session or recorded as unavoidable.
- Task 8's citation test passes, and task 9's check reads every command line
  in SKILL.md against the CLI.
- The key documents' sizes are recorded at the start and the end of the
  slice, by the method above.
