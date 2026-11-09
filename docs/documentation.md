# The documentation layers

Which document a rule belongs in, and how one cites another instead of
restating it. This file governs the documents; it says nothing about the code,
which is [development.md](development.md).

Four documents describe behaviour, and they are layers rather than topics. A
reader who cannot tell which one answers a question is reading the symptom of a
rule stated in the wrong place.

| Layer | Answers | Unit | Changes when |
|---|---|---|---|
| [vision.md](vision.md) | what this is for, and what makes a plan good | a non-negotiable | the product's purpose does |
| [specification.md](specification.md) | what is committed, and why that way rather than another | `R-`, `A-`, `D-`, an open question | a decision is accepted or revised, or an assumption is confirmed |
| [trip-planning/procedure.md](trip-planning/procedure.md) | who decides what, in which order | a step, with its contract lines | a requirement changes |
| `.claude/skills/plan-trip/SKILL.md` | what to run here, today | a command | the CLI or the active slice does |

Vision outranks all of them; specification.md §9 records what was settled;
procedure.md binds any agent executing a plan whatever the harness; the skill
binds this harness and this slice. Where the skill and the procedure disagree,
the procedure wins and the skill is wrong — the skill says so itself.

## What belongs where

Six tests, applied per sentence rather than per section.

1. **Harness.** Still true with another framework, or with no CLI at all? It
   belongs to the procedure. Does it name a subcommand, a flag, an exit code,
   an issue code, or a path inside a run? It belongs to the skill. A *model*
   field name is the exception and sits either side: the models are in the
   package rather than the harness, so a document may name one where the
   shared data contract is its actual subject — § Source records does, and
   every research worker reads it. Naming one to explain a rule whose subject
   is the rule is still a leak.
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
   stands belongs in development.md or in PLAN.md, because nothing fails when
   it drifts.
6. **Reader.** Two documents describe the same deterministic layer and are
   separated by who is reading, not by topic. [QuickStart.md](../QuickStart.md)
   is for the caller: how to invoke a subcommand, what comes back, what an exit
   code means, and the semantics a caller cannot act without.
   [development.md](development.md) is for the maintainer: which module owns a
   calculation, which way the imports run, why an `except` clause is ordered as
   it is. A sentence true of the behaviour whoever reads it — what makes a
   given check a `fail` rather than a `warn` — is neither, and belongs to a
   `D-` entry or a procedure step that both then cite.

An unsettled question is not resolved in passing by whichever document met it
first. It goes to specification.md §6, and the other layers discharge it by
citing it — which is what stops a procedure step inventing an answer to keep
its own prose tidy.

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
check in `validate`, a step in the procedure, or open. [plan/](plan/) is the
working record: a slice file, an engineering note, a future version. Both are
deleted or promoted rather than maintained in parallel.
