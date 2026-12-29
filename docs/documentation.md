# The documentation layers

Which document a rule belongs in, and how one cites another instead of
restating it. This file governs the documents; it says nothing about the code,
which is [development/](development/index.md).

Four documents describe behaviour, and they are layers rather than topics. A
reader who cannot tell which one answers a question is reading the symptom of a
rule stated in the wrong place.

| Layer | Answers | Unit | Changes when |
|---|---|---|---|
| [vision.md](vision.md) | what this is for, and what makes a plan good | a non-negotiable | the product's purpose does |
| [specification/](specification/index.md) | what is committed, and why that way rather than another | `R-`, `A-`, `D-`, an open question | a decision is accepted or revised, or an assumption is confirmed |
| [trip-planning/procedure/](trip-planning/procedure/index.md) | who decides what, in which order | a step, with its contract lines | a requirement changes |
| `.claude/skills/plan-trip/SKILL.md` | what to run here, today | a command | the CLI or the active slice does |

Vision outranks all of them; the specification records what was settled;
the procedure binds any agent executing a plan whatever the harness; the skill
binds this harness and this slice. Where the skill and the procedure disagree,
the procedure wins and the skill is wrong — the skill says so itself. What
the procedure lets a harness shape (procedure § How to read a step) is no
disagreement, and a better way the skill finds that would serve any harness
is not kept in the skill: it is moved into the procedure. Where
the specification or docs/development/ disagree with the procedure, the
procedure is the newer statement and they are the ones to change.

A layer split by topic is a directory: an `index.md` holding what every topic
reads and a table from each id or topic to its file, then one file per topic,
so a reader opens the topic a change needs. The specification is the first
(`docs/specification/`). Its decisions are cited by bare id, never by file, so
an entry moves without breaking a citation;
`tests/repo/test_specification_index.py` keeps the index and the files in step.
The procedure is the second (`docs/trip-planning/procedure/`), on the same
topics. Its steps are cited as `procedure §n` or by the index, never by
file, so a step moves without breaking a citation;
`tests/repo/test_procedure_index.py` keeps the step table and the files in
step, and fails on a path to a topic file anywhere else.

## What belongs where

Six tests, applied per sentence rather than per section.

1. **Harness.** Still true with another framework, or with no CLI at all? It
   belongs to the procedure. Does it name a subcommand, a flag, an exit code,
   an issue code, or a path inside a run? It belongs to the skill. A *model*
   field name is the exception and sits either side: the models are in the
   package rather than the harness, so a document may name one where the
   shared data contract is its actual subject — trip-planning/source-records.md
   does, and every research worker reads it. Naming one to explain a rule whose
   subject is the rule is still a leak.
2. **Slice.** Does it describe intended behaviour whatever is built? Procedure.
   Does it say what runs *today*, or refuse something because it is not built
   yet? Skill, or PLAN.md.
3. **Rationale.** The reason a rule is that rule, and the alternative not
   taken, is written once as a `D-` entry. The procedure and the skill cite the
   id; neither re-argues it. Naming an invariant in the local vocabulary is
   fine — mapping `found: null` onto §3's *unknown* is a mapping, not a second
   argument — but a paragraph that could stand as the decision's Reason is in
   the wrong file.
4. **Acceptance.** Every procedure step carries a **Done when** line: what
   must be observably true once the step is over, stated so that it holds
   whatever tools ran it. It is not a restatement of that step's *Gives* — one
   says what information the step produces, the other what must be true of it,
   including the negative conditions no output shows on its own. The skill's
   own *Done when* is the projection of those onto this run directory and
   these artifacts, and adds no obligation of its own.
5. **Constraint.** The specification constrains; it does not design and does
   not inventory. A sentence that only describes the structure as it currently
   stands belongs in docs/development/ or in PLAN.md, because nothing fails when
   it drifts.
6. **Reader.** Two documents describe the same deterministic layer and are
   separated by who is reading, not by topic.
   The caller's half is the CLI's own help, with
   [development/tools.md](development/tools.md) for the envelope: how to
   invoke a subcommand, what comes back, what an exit code means, and the
   semantics a caller cannot act without.
   [development/](development/index.md) is for the maintainer: which module owns a
   calculation, which way the imports run, why an `except` clause is ordered as
   it is. A sentence true of the behaviour whoever reads it — what makes a
   given check a `fail` rather than a `warn` — is neither, and belongs to a
   `D-` entry or a procedure step that both then cite.

An unsettled question is not resolved in passing by whichever document met it
first. It goes to the plan, where the work that settles it waits: the active
slice, docs/plan/engineering.md, or docs/plan/future/ by version; an
assumption still open is its *Provisional* status in docs/specification/index.md
§5. The specification keeps no open questions (§6). A runtime document says
nothing in the question's place, which is what stops a procedure step
inventing an answer to keep its own prose tidy.

## Which way a citation runs

Both directions exist and neither is a cycle:

- procedure and skill cite `R-`, `A-` and `D-` ids — *this is settled, and here
  is the record*.
- the specification cites `procedure §n` — *this is the requirement the
  decision answers to*.

Authority flows one way and justification the other. Neither restates the
other's body.

Two documents sit outside the layers. [trip-planning/lessons.md](trip-planning/lessons.md)
is observation, and takes effect only where the lesson says it must land — a
check in `validate`, a step in the procedure, or open. A lesson that lands
leaves it, its id retired in specification/index.md § 10. [plan/](plan/) is the
working record: a slice file, an engineering note, a future version. Both are
deleted or promoted rather than maintained in parallel, by the steps below.

## How a document stays current

**A layer document states the rule as it stands.** A correction rewrites the
entry in place and deletes what it corrects; git is the history. No layer
carries a superseded rule, a spent assumption, or a sentence about what used to
be true. A rejected alternative is different and stays, in a line: it is part
of why the rule is this one. An id is never reused: a retired entry is deleted
and leaves one row in docs/specification/index.md § 10, which
`tests/repo/test_documentation.py` resolves every citation against.

**A decision entry has one structure.** Each `D-` entry is, in order:
`**Rule.**` the decision as it stands, in the present tense, in at most
twelve lines, an amended rule restated and never appended to; `**Why.**` its
reasons and evidence, the owner's words where they are the reason;
`**Rejected.**` where an alternative was turned down, a rule this one
replaced included; `**Rests on.**` the ids the rule needs to hold, or
`None.`, a mention elsewhere in the text being no dependency; `**Detail.**`
where applying it needs cases, figures or vocabularies. The build record
(versions, slices, "built as") is git's. Evidence names the route it was
measured on, never a town or a landmark. `tests/repo/test_specification_structure.py`
checks the structure and that what the entries rest on forms no loop. An
`R-` requirement is a statement and keeps its own form.

**An amendment rewrites the entries it touches.** A rule change lists the
`D-` entries it touches, each with its cases today and after, and rewrites
each so its *Rule* states one rule as it now stands, never given another
dated paragraph: a case the new rule covers is deleted and its evidence moves
to *Why*; a new exception carries the sentence saying why no common rule
covers it. `scripts/repo/decision_counts.py` counts the entries before and
after, and the task's as-built record holds both. Entries had grown by a
dated paragraph per amendment (D-86, D-88, D-107), so a reader rebuilt the
rule from its history; tried and kept (owner, 2026-12-23).

**A finding lives in one place.** A review or pass finding is recorded once,
as a task in the slice that fixes it, or in plan/future/ under its version, carrying its
source's id. The review or pass document is input: it is deleted once each
finding has a home, and no finding cites it onward. A run review gets no row
of its own in plan/history.md: the file of the slice it reviews names the
commit that holds its text, and that slice's row there carries it. A finding
is closed by the test or `validate` check that would have caught it, or by the
`D-` entry that makes it judgement.

**A review reads the code, not a description of it.** An external review is
given the code at a named commit and the snapshot `scripts/repo/state_summary.py`
generates from that commit, never a hand-written dossier. Each finding is
checked against the current code before it is triaged, because the commit it
was made on may have moved. The 2026-11-08 review was two days stale when it
was read: it was written from a dossier rather than from the code.

**A slice closes by emptying its file.** While it is open, one file holds its
design and its working log; there is no separate log file, and
`tests/repo/test_doc_budget.py` warns when the file passes `SLICE_LINES`. At
close the measurements a decision rests on move into that `D-` entry's Reason,
in a few lines; an observation goes to lessons.md as a lesson, where it lands;
what is left goes to the next slice or to plan/future/; what the slice did is
one row in plan/history.md, naming the commit that holds its text; then the
slice file is deleted. Until then the slice file is where a measurement lives,
because a run directory is not tracked.

**A register is triaged by marks, and the agent checks before it moves.**
The owner marks each item: `[DONE?]`, a version (`[V2]`, `[V3]`), `[DROP]`,
or the slice it goes to; `[V2?]`-style marks are the agent's recommendation
where the owner set none, and `[NOTE: …]` stays where it was written until
reviewed. Each `[DONE?]` is checked against the code: a built item is deleted
on the owner's word, a partly built one rewritten to what is left, an open
one keeps a line "checked <date>: …" naming what was read. A decision stays
in the triaged document until the owner names its destination. A move is
checked at both ends — gone from the source, present at the destination —
and rewrites every citation of the moved section in the same change, except
plan/history.md, whose rows record what each commit held. An entry that has
outgrown one decision is split at its paragraphs into lettered ids
(`D-80a`), each listed in specification/index.md §9, rather than cut.

**A rule is added only if it earns its place.** It answers an observed failure
and cites it; it states a criterion, not an intent ("a new type names the
invariant", not "check for duplicates first"); its result is visible in a
diff, a test or a document, so a reviewer can reject a change without it; and
it replaces text rather than sitting beside it. A rule that fails these is
noise in every session that loads it.
