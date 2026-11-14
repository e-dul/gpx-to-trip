# Slice 7g — development checks, document budgets, and the first consolidation

**Status: created 2026-11-11 from the project owner's review of the
development flow.** Runs after docs/plan/slice-7e.md and beside slice 7's build
half (PLAN.md § Slice order). Its tasks change no product behaviour, so any of
them may be taken between 7e's tracks; task 7 waits for 7e to close.

The high-impact, low-cost half was done on 2026-11-11 and is not repeated
here: the retired-id index (docs/specification.md § 10) and
`tests/test_documentation.py`, retired assumptions and D-22's old body deleted,
docs/documentation.md § *How a document stays current* (finding lifecycle,
slice closing, rule admission), three self-review items, PLAN.md § Next action
cut to the active slice, and the external review triaged into
docs/plan/slice-7f.md and deleted.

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
119, QuickStart.md 1342 / 155. The largest `D-` entries are D-36 (107 lines),
D-40 (101) and D-32 (83), mostly design that docs/documentation.md test 5 puts
in docs/development.md.

**Baseline for task 7**, after the 2026-11-11 batch: 18 556 lines of Markdown
across the root, `docs/` and `.claude/`; 15 555 lines in `src/gpx_to_trip/`.

## The tasks

In the order that makes each next one safe.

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
      docs/plan/slice-8a.md's, with its fix.
- [ ] **3. A generated state summary.** A script writes
      `docs/generated/state.md` from the code: modules with line counts, the
      import graph, the model list with each pair of models sharing most of
      their field names, the `validate` checks, and the subcommands. Not a
      failing test: field overlap is sometimes legitimate (`Candidate` and
      `MergedCandidate`). It replaces the hand-kept inventories in
      docs/development.md, and it is what an external review is given.
- [ ] **4. A review input contract**, once task 3 exists: an external review
      is given the code at a named commit and the generated summary, never a
      hand-written dossier, and its findings are checked against the current
      code before they are triaged. The 2026-11-08 review was two days stale
      when it was read, because it was written from
      docs/plan/slice-7a-map-dossier.md. One paragraph in
      docs/documentation.md § How a document stays current.
- [ ] **5. Document and module budgets.** `tests/test_doc_budget.py`, a soft
      fail with its exceptions listed in the test: a `D-` entry about 40
      lines, a slice file about 250, PLAN.md § Orientation and § Next action
      together about 120, a module about 800. A module over budget triggers a
      responsibility review (review STR-01), not an automatic split. The
      figures are tuned on the first run, and each listed exception says why.
- [x] **6. A slice's *Done when* holds a request-level outcome** — done
      2026-11-11: the rule is in PLAN.md § Planning the next slice, and 7e's
      *Done when* gained *the closing plan answers its request*.
- [ ] **7. The consolidation pass**, after 7e closes, with a net-negative line
      count against the baseline above as its acceptance:
  - [ ] the oversized `D-` entries cut to decision, reason and rejected
        alternatives, their design moving to docs/development.md;
  - [ ] the files of slices closed before the slice-closing rule (4, 5, 6,
        6a, 7c, 7d, 7a and 7e — 7e's run read 2026-11-14) emptied by that rule and
        deleted, with docs/plan/pass-1.md, docs/plan/pass-2.md,
        docs/plan/slice-7a-map.md, docs/plan/slice-7a-map-dossier.md and
        docs/plan/slice-x.md going the same way once each finding they hold
        has a home. **The project owner decides this before it starts:**
        these files are also the only narrative of how the plan got here;
  - [ ] **the planning load trimmed**, the cut docs/plan/slice-7a.md task 5
        deferred until the procedure was mapped onto the skill (assigned
        2026-11-13). Its baseline is docs/plan/slice-7e.md task 19's
        re-measurement by 7a's method — SKILL.md, procedure.md and vision.md
        § Non-negotiables, the specification excluded: 107,691 bytes,
        ≈ 26.9k tokens (SKILL.md 39,147, procedure.md 67,191). Where 7a found
        the weight still applies: the restatements of `D-` rules in both
        documents (cite the id, docs/documentation.md's third test), and
        procedure prose for steps the skill does not run, now §7 alone. Task
        9's generated command sections shrink the skill's half; this is the
        procedure's half, and no §9 obligation may be lost in the cut — the
        acceptance 7a set (its task 8). Re-measured after, by the same method.
        **First target, §9** (owner, 2026-11-13): the report's sections and
        what each carries are code's — `report.SECTIONS`, the header, the
        refine section (D-16, task 18) — so §9 states the obligation once and
        cites the template, rather than the procedure being edited each time
        the report changes.
  - [ ] the cadence written into PLAN.md § Planning the next slice: a
        consolidation slice after every two or three feature slices.
- [ ] **8. Plan files form a queue**, once task 7 has cleared the old ones: a
      slice file cites specification ids, code, and only its predecessor's
      § What it hands the slices after it. Counted by a test; on 2026-11-11
      slice files cited up to 15 other plan files each (7a 15, 7e 14, 8a 11).
- [ ] **9. SKILL.md's command sections generated from the CLI's `--help`**,
      after 7e changes the commands, so the skill holds only the mapping from
      procedure step to command. SKILL.md and procedure.md are 1945 lines read
      together (review OTH-02).

- [ ] **10. The handlers 7e did not rewrite take the shape**, and once they
      do, the `cli_*` modules become a `gpx_to_trip/cli/` package
      (docs/plan/engineering.md § *The `cli_*` modules become a package*). The
      shape is the one
      docs/development.md § cli states, after 7e closes. **Re-measured then,
      not taken from this list:** 7e's redesign moves the duplication in ways
      not predictable from 2026-11-11's code, and this task follows what is
      there. On that date:
  - handlers over 100 lines outside 7e's scope: `find-places` (200),
    `save-worker-result` (168), `merge-research` (115), `save-plan` (110);
  - checks in the CLI layer: `cli_plan._worker_result_issues` (107 lines) and
    `_candidate_reference_issues` (75), which belong with `research` or
    `validate`;
  - **R7, the core does no file input or output** outside `runs`, `gpx_io` and
    `overpass_cache`, added to `tests/test_architecture.py`. Its violations
    then: `stops.py:381` and `:406`, which read a places document and find its
    sources by renaming the file, and `research.py:530`, which is
    docs/plan/slice-8a.md's;
  - a handler budget of about 60 lines, in task 5's test.

## Deliberately not here

- **A type checker.** pyright in strict mode would catch an `Optional` read
  as a number, but the cases found so far were guarded, and a new dev
  dependency needs a demonstrated need. The trigger: a second unknown-as-zero
  defect ships.
- **More prose rules.** A proposed rule passes docs/documentation.md's
  admission test or is not added.
- **Product fixes.** The review's findings are in 7e and 7f.

## Done when

- `uv run pytest` runs the documentation, architecture and budget tests, and
  each fails on the defect it exists for (shown once by a deliberate
  violation, as the citation test was on 2026-11-11).
- `docs/generated/state.md` is produced by one command and docs/development.md
  holds no inventory that the summary also holds.
- Task 7's line count is below the baseline, with no assertion weakened and no
  `D-` id left unresolved.
