# The planning workflow as diagrams

How a planning run goes, drawn twice: the procedure (who decides what, in
which order, whatever the harness) and the skill (what runs here today). The
diagrams are read for development, never by a planning run. They are drawn from
the documents' text, not from a run, and a change to a procedure step or to the
skill changes its diagram in the same commit.

Drawn in slice 9f (docs/plan/slice-9f.md): A2 the procedure on one day, A3 the
skill on one day; the multi-day forms follow from its B and C.

Notation, in every diagram:

- a parallelogram is a message to or from the rider; **ASK** expects an
  answer, **TELL** does not;
- a solid arrow is the order of work, a dotted arrow a message or a return
  into an earlier step;
- lanes are who acts: the rider, the planner (the procedure's agent, the
  coordinator that delegates to workers), code, the research workers.
  The planner stands between the rider and code: it reads each answer and
  runs the code, and code reaches the rider only through it. In an overview,
  a step node is the planner running that step.

| Document | Holds |
| --- | --- |
| [procedure.md](procedure.md) | the procedure: who decides what, in which order, and where the rider is asked, with no command |
| [skill.md](skill.md) | the skill: the commands each step runs, the workers, the messages, each action tagged with its procedure step |

The two are drawn to the same sections, so a step reads across: open them side
by side.
