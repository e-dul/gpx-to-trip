# The planning workflow as diagrams

How a planning run goes, drawn twice: the procedure (who decides what, in
which order, whatever the harness) and the skill (what runs here today, and
over several days what it is to run). The
diagrams are read for development, never by a planning run. They are drawn from
the documents' text, not from a run, and a change to a procedure step or to the
skill changes its diagram in the same commit.

Each document holds one day and several days, each in four kinds of drawing:

| Kind | Shows | Drawn |
| --- | --- | --- |
| The overview, a flowchart in lanes | every step, who acts, where the rider is asked, where a step returns to an earlier one | for one day and for several |
| A sequence diagram | work that runs beside the rider: the workers, the messages and what each waits on | where a step runs work beside the rider |
| A table | what waits on each answer; over several days, where a pinned day end would move, what the skill may shape, what the code lacks | where a question is about order or ownership rather than flow |
| A flowchart per group of steps | each step's decisions and returns | for one day only; over several days the overview and the tables carry the change |

When the procedure or the skill changes a step, read the other for the same
step, then change the drawings that show it in the same commit (the
development self-review's step). A new drawing is added where a question
about the flow was settled with one, not ahead of it.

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
