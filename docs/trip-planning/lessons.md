# Planning lessons

What real planning runs have taught about producing a good plan, as opposed
to a valid one, and has not yet landed anywhere else.

A lesson arrives here by being noticed during a run, recorded with
`append-note --phase lesson`, and then promoted into this file by a person.
Promotion is deliberate: a run's notes are one observation, and an observation
is not yet a rule.

Each lesson says where it has to end up to take effect:

- **A check**, when it can be decided from the plan's own data: a
  deterministic check in `validate`, which the specification records.
- **A procedure step**, when it needs judgement: a step in
  docs/trip-planning/procedure/index.md the agent has to carry out.
- **Open**, when neither is settled yet.

**A lesson leaves this file when it lands.** What it established moves into
the entry or step it landed in, and its id is retired in
docs/specification/index.md § 10, naming that entry. What stays here is what
no other layer states: a lesson still open, or a finding several decisions
rest on. A step or an entry that rests on a lesson cites it where it
applies, as procedure §6 and the research worker cite L-08.

Runtime preference memory — inferring preferences from feedback and carrying
them between trips — is a separate, deferred capability (V2). Until it
exists, this file is how a lesson survives a run.

## L-08 — A mapped opening time is a lead; a mapped website is worth its weight

A crowd-sourced description of what a place *is* ages well; a crowd-sourced
statement of when it is *open* does not.

Measured across two runs of route 1 with the same 20-minute, 12-retrieval
budget:

- **`website` paid.** The addresses OpenStreetMap carried let the worker
  fetch operators directly instead of searching for them. That saved about
  three lookups, its whole surplus. It also settled Fort Ostróg, which an
  earlier run had failed on, from the operator's own site rather than from an
  undated blog.
- **`opening_hours` did not.** Both values had to be verified anyway, and
  both were misleading:
  - Kościół Pokoju's covered April to October, while the real November hours
    are 09:00–16:30.
  - The cathedral's contradicted the parish's own page.

Where it landed:

- **Procedure §5:** a brief hands a discovered contact over as a starting
  point and a discovered opening time as a claim to verify, and the operator's
  version wins a disagreement.
- **The placement step (D-40):** a candidate whose mapped hours say it is
  shut on arrival orders behind an open one and is warned about. It is half a
  weight and a warning, never a veto, because both values measured were
  misleading.

It stays here because D-29, D-40, A-19 and the research contract all rest on
it. It is also the distinction a research cache would have to be built on: a
cache keys on the claim, not the page.
