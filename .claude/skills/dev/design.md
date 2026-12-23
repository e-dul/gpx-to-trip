# DESIGN AND TRIAGE RULES

Read this before triaging findings, designing a slice's tasks, planning a
build step or asking the owner to decide. `communication-style.md` is how a
message is written; this is how the work around it goes. Levels, their
limits and approvals are PLAN.md § Planning levels and approval; the rules
below are what a session adds to them. Each has its reason, which settles
the case a rule does not name.

## Levels

1. **Triage decides scope, never design.** A how-to-build question is noted
   as open in the building slice, not put to the owner. The owner answers at
   topic level: do not ask them to choose items inside a topic or to place a
   slice in the order. *Why:* a design question asked in a triage is decided
   without the evidence the design stage gathers.
2. **Triage in related batches.** Present 3 to 7 items of one subject per
   message, each short: what happened, the options, a recommendation; end
   with a compact answer line. Record each decision in the triaged file
   before the next batch, and leave it there until the owner ends the triage
   or names a destination. When the owner asks for a topics table, leave
   their column empty and change no classification or order until they have
   filled it. *Why:* one summary of everything cannot be answered, and one
   item per round is too slow.
3. **Other slices are not edited.** Differences and dependencies go as rows
   in an appendix of the slice being worked on, each naming the slice it
   would move to. The rows move when the owner asks, and that request covers
   those rows only. Read another slice fresh before citing it: it moves
   during a session. *Why:* slices are edited in parallel, and a row in the
   wrong file is lost or overwritten.

## Asking and answering

4. **A question is not a go.** "How does X work", "what is the minimal
   change", "how much effort" ask for an explanation or a proposal. Answer,
   offer the action in one line and stop; touch no file, create nothing and
   run nothing that changes state until an explicit instruction. An offer the
   owner replied to with a further question is not a yes. A diff shown as a
   draft in the reply is welcome; the same diff applied is not. *Why:* the
   owner decides when a design lands.
5. **Inside a go, the recommendation decides.** Once a task is approved
   ("go", "follow the recommendations"), an open question where a
   recommendation was given is decided by it, and a documentation-only or
   mechanical change proceeds unasked. Report what was decided, marked, so
   it can be overruled. Stop and ask only where the choice changes what a
   rider sees, what the request or a stored artifact holds, or the agreed
   scope. *Why:* an approval per mechanical step spends the owner's attention
   where it decides nothing.
6. **No sign-off gate of one's own.** Where a decision is not covered by a
   task's *Done when*, proceed under a labelled assumption and record it; the
   owner corrects it after seeing it run. The gates that stay are the
   product's own: asking before changing a locked decision or a stated
   constraint, and before materially changing scope, cost or privacy. A task
   states the command to run, the observable outcome and who decides it
   passed. *Why:* a gate on prose makes the owner's turns an approval of text
   instead of a look at a run.
7. **Decisions are asked as a list in the message, never as the question
   form.** Numbered, each with its recommendation (communication-style.md § 2
   for an item's shape). *Why:* the form hides the options' cases and cannot
   be answered by item.
8. **Plain words first, the id after.** Each item to decide is a sentence a
   reader understands without the slice file, with its scope and
   recommendation; its id (`Q-3`, `S-1`, a `D-` number) is a tag at the end,
   never the subject. The same in a summary that asks for anything. *Why:* a
   sentence made of ids cannot be answered without reopening the file.
9. **A discussion stored for later is stored in full.** The problem, the
   example with its figures, the code reference, the options with the cases
   each adds or removes, the recommendation with its evidence, and what was
   rejected while reviewing: adapt only what refers to the chat. Length is
   not a reason to cut. *Why:* the file is the record once the session ends,
   and a compressed item cannot be decided without redoing the review.

## Design

10. **A bad case in a designed rule is a question about the rule.** When
    cases show a rule misbehaving, raise the rule for the owner to decide:
    no warning or exception per case, no menu of case fixes. Before building
    a rule change, sweep its inputs (every value class by position by
    interacting rule) and stop on a result the design does not answer; write
    the cases as evidence for the question. *Why:* a patch for one case
    leaves its neighbours, and a sweep often shows the neighbour fails alike.
11. **One rule, no exceptions; fewer types and options.** When a design
    needs an exception or a second option, look first for the version
    without it. Count the inputs and cut any that is not a real choice.
    Before adding a model class, grep for one that already means the thing,
    and prefer losing a few fields to prose over a single-use type; this
    holds for private helper types too. The model proposes and the rider's
    input adjusts it: no rule per rider need, and no question about what the
    rider already stated. *Why:* each exception is a case for every reader
    and every later change.
12. **Model changes are named in the build step that makes them.** List the
    key changes to models and types as a line or two each in the step (field
    added, removed, replaced, type reused), and ask only where a rider-visible
    or stored choice is open; otherwise build and let the owner correct. No
    separate shape document with example documents. *Why:* it is read for
    its changes, not its examples.
13. **Code implements the specification and holds none.** A decision above
    the code (what a tool does, and why) is a `D-` entry, new or amended,
    and the code cites its id; a docstring keeps how this function does it.
    Do not drop a citation because the docstring "already says it" when what
    it says is a product decision. When sorting prose out of a document or a
    docstring, sort each item by its level first. *Why:* a specification
    hidden in code stops being the single source.
14. **An amended entry is rewritten as one rule** (on trial until slice
    11a closes; the owner then keeps, changes or drops it). A rule change
    lists the `D-` entries it touches, each with its cases today and
    after. Each amended entry is rewritten so its *Rule* states one rule
    as it now stands, never given another dated paragraph; a case the new
    rule covers is deleted, and its evidence moves to the entry's *Why*. A
    new exception carries the sentence saying why no common rule covers
    it. Count the entries before and after with
    `scripts/repo/decision_counts.py` and record both in the task's
    as-built record. *Why:* entries grew by dated paragraphs and cases
    each amendment added (D-86, D-88, D-107), so a reader rebuilds the
    rule from its history; the counts show whether rewriting shrinks
    them.
15. **A task names the test level that shows it, and its cases go there
    at design.** What each kind of change does before and after building
    is AGENTS.md § Working approach's table: the readers of a new field
    listed, a sweep's column for each input the rule ignores, a dry-run
    case for an input shape no scenario holds. A task's design lists them,
    and its *Done when* names the level (testing § 2) and the test. A
    closing run then finds what only a rider and a model can show. *Why:*
    slice 11a's closing run found three code faults that its tests and
    14 replays could not reach. A dry-run case at design would have shown
    two of them.
