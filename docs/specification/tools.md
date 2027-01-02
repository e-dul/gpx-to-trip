# Specification: Tools and the envelope

How a tool is called and answers, and what a value it returns says about
itself. The requirements, assumptions and open questions every topic reads, and
the index of decisions, are in [index.md](index.md).

### D-01 — Agents invoke deterministic tools as CLI subcommands

**Rule.** `gpx-to-trip` subcommands take arguments and return JSON on stdout.
The coordinator calls them as subprocesses.

**Why.** It is the simplest interface that satisfies the architecture
constraints. It needs no server, no protocol, and no framework, and it keeps
the calculation layer free of any dependency on a harness or model provider.
Revisit if sharing these tools across clients makes MCP worthwhile.

**Rests on.** None.

### D-102 — The package is layered; a core module holds logic, and its constants and records sit below it

**Rule.** The layers, lowest first: `constants`, `utils`, `models`, `types`,
the core modules, `steps`, `cli`. A module's layer is the first segment of its
path in the package, and a module outside those four folders, `steps` and
`cli` is core. It imports its own layer or one below. `constants`, `utils` and
`types` import no external package, `models` only pydantic. A core module
defines no public constant and no public dataclass: a constant only it reads
is private, any other is in `constants`, and a dataclass is in `types` with
each method that needs nothing above `types`; a method that needs the core is
a function beside its callers. Core logic stays in small modules: a definition
moves down a layer, and logic is never merged into a bigger module. A
dataclass stays in a module that reads or writes files, whose I/O its methods
are; there is no other exception and no list of them.

**Why.** `models` is the contract, and it imported three runtime modules. A
constant or record defined in a core module couples every reader to that
module's logic, and a module mixing them is harder to read than either part. A
path that names its layer stays valid when a module moves. A step is apart
from its command so that several can run in one call, each reading what the
one before it wrote, and from the core because it reads and writes the run.

**Rejected.** Moving only what two or more modules share (a module's contract
stays inside its logic, and the test needs a count of readers); moving every
constant (a figure leaves the only code that reads it).

**Rests on.** None.

**Detail.** A step does a planning command's work without the command line: it
takes the run and typed values, reads the documents, calls the core, writes
its document and returns the `Result`. It imports no `argparse` and prints
nothing, and its command is a thin caller. No step calls another, save the one
that takes a rider's answer through them (D-122).

Imports in the package are absolute. No name is imported through a
package `__init__`, in tests and scripts too, save the version, `cli.main` and
`models.MODELS`; a name is imported from the module that defines it, save the
replay harness's `ENVIRONMENT`, which it also reads from an earlier commit's
package; no package name is imported under another, save a command group in
`cli.app` as `cli_<group>`. The `__init__` of `constants`, `utils` and `types`
holds a docstring only.

### D-122 — A rider's answer goes to a new proposal in one call

**Rule.** `apply-change` takes one draft (`RequestChange`) holding any of: a
request amendment, stop readings, settled lines, a choice of variant, the days
to rank. It runs the planning steps in their order: save the request, resolve
the stops, settle, propose, select, rank. **A step runs where the draft holds
its part, or where what it reads is newer than what it wrote**, so an empty
draft goes on from where a call stopped. The draft is checked whole before
anything is written, and a refused one leaves the run as it was. After that the
call stops at the first step that cannot go on: what was written stays, and the
response names the steps run, the one that stopped, why, and the parts still to
send. Whether the choice of variant is the agent's again is D-59's rule. The
call is one event, listing its steps.

**Why.** After most answers the planner ran the same four to six commands, one
a turn, each waiting only for the one before: in six recorded runs 32 rounds
took 160 of 922 turns, while the commands themselves take 4 to 232 ms. Nothing
between them needed a judgement: 47 of 47 later selections kept the variant
and its day ends. A step is due by what it reads, not by what ran before it in
the call, because over every draft on every state a run can be in the second
rule left 22 of 192 cases on a document older than its inputs, and this one
none. The whole draft is checked because a check of the readings alone passed
four refusals that come later, each after the request was saved.

**Rejected.** Undoing what was written where a later step stops: the rider did
say it, and a run's documents are never taken back. Ranking every day: it would
write a newer ranking under research already done. A new discovery pass inside
the call: it goes online and takes minutes, so an amendment that changes the
track is refused and saved by its own command.

**Rests on.** D-02a, D-06b, D-44, D-55, D-59, D-89, D-96, D-102.

**Detail.**

- **Each step writes the document its own command writes**, and counts as that
  command wherever a reader asks what a run did, its close included (D-06b).
- **Ranking** runs only for the days the draft names.
- **A line is named by its field and its words**, exactly as the amended
  request holds them: a line the draft adds has no id before the call. Words
  no version of the request held are refused.
- **A line left unresolved stops nothing.** It is reported, and the days are
  proposed without its place.
- **The exit code** is the issues' (D-02a): 0 where the call stopped for the
  agent's choice, 3 where a step failed after a write, 1 with no data where
  nothing was written.
- **A choice taken again** names, as its row's draft, the selection it repeats.
- **The short view** holds what the reply to the rider needs: the lines that
  changed and any unresolved, the buffer applied and its source, the reach of the
  change, the chosen variant's days with their issues and readings, its day view,
  and each ranked day's counts and places by name; every variant where the call
  stopped for the choice.
- **A run's first proposal comes from it too**: with no candidates resolved yet
  the readings alone resolve and propose, and the call stops for the nights or the
  choice. Only the first request is saved apart, since discovery runs between its
  save and its readings.

### D-02 — One response envelope for every tool

**Rule.** Every subcommand returns the same object: `status` (`ok`,
`warning`, `error`), `command`, a one-line `message`, the command's `data`,
and a list of `issues`. An issue is `{code, severity, message, detail}` with
severity `info`, `warning`, or `error`, and is the single wire format for
data-quality findings, constraint violations, and failed checks alike.
`status` is derived from the gravest issue rather than set by hand.

**Why.** The consumer is a model, not a script. A self-describing response it
can read the same way every time beats one whose shape it must know per
command. Deriving the status removes the possibility of a result reporting
success while carrying an error.

**Rests on.** None.

### D-02a — Exit codes distinguish a bad call from failed checks

**Rule.** `0` for status `ok` or `warning`, `1` when the call could not be
carried out, `3` when the checks ran and did not pass. Errors carry a stable
`code` rather than the name of whichever exception was raised; the codes are
docs/development/tools.md § The response.

**Why.** An agent needs to tell "I called this wrongly" apart from "the plan
violates a constraint", and the three statuses cannot express that difference
on their own. Stable codes keep callers from coupling to internal exception
types. Argparse failures are routed through the envelope so that no invocation
can return unparseable output.

**Rests on.** D-02.

### D-02b — Responses stay bounded; large artifacts go to the run directory

**Rule.** Tools summarise rather than echo their input, cap long collections
and say when they did, and write anything unbounded into the run directory,
returning a path and a summary. A capped list holds at most twenty items
(`constants.route.MAX_REPORTED_ITEMS`) beside the total it was cut from, and a
list cut short is marked `<key>_truncated`. No pagination; the one detail mode
is D-02e's short view, printed by default.

**Why.** The consumer is a model with a context budget.

**Rests on.** None.

### D-02c — Tools do the work that is cheap in code, and return what the next decision needs

**Rule.** A tool takes the artifacts it operates on, not numbers copied out of
another tool's response, and derives what it can itself. It returns the fields
the next decision needs plus anything that must not be dropped; it does not
make the judgement the agent is there to make.

**Why.** A model transcribing values between two deterministic calls spends a
turn and can get it wrong silently. Code is cheaper and verifiable. Costing
the options is code's job; choosing among them is the agent's.

**Rests on.** None.

### D-02d — Detail goes to a file; the response carries the decision and the path

**Rule.** A tool whose natural output is long writes the full data as a run
artifact and returns the figures the next decision needs, a bounded summary,
and the artifact's path. The response is sized for a model's context; the file
is sized for the next tool. Truncation stays available for unordered
collections and is never applied to data whose order carries meaning.

**Why.** D-02b made the artifact the overflow case; experience with the
elevation profile makes it the normal one. A profile dense enough to place a
stage boundary is too long to read in context, and truncating it would delete
the end of the route rather than shorten a list. Keeping both — the shape in
the response, the resolution in a file — costs one path field.

**Rests on.** D-02b.

### D-02e — A command prints a short view, and a projection reads any figure of the whole; the envelope is unchanged

**Rule.** Every subcommand takes `--field <path>`, repeatable, which narrows
the response's `data` to the paths named and leaves `status`, `command`,
`message` and `issues` as they were. A list a `*` steps into comes back as
rows, one object an item, at every `*`. An item lacking a path leaves it out of
its row and is counted (`field_absent`); a path no item holds, or one that does
not resolve, is a usage error (`field_unknown`), never a null. With no
`--field`, `data` is the command's **short view**: what the next step reads,
**whole enough to read as it is**, with `omitted` naming the paths left out.
The projection reads the whole data and any key the view adds. Both are
read-only: the run's event records the call's message, size, status, exit and
issues, and the path a projection refused.

**Why.** A reader needing three figures out of a 6.4 kB response had to
reprocess it with a throwaway script at nearly every step of a run, and the one
figure estimated by hand instead of read was the one published wrong. D-02's
envelope is right and is not changed by this: the projection is a view over the
same response, not a second shape, which is why it cannot drop `issues`. The
short view came later: once the planner stopped filtering responses it read
every one whole, peak context 195k → 275k, and most of each response was what
the next step does not read (the discovery call's parameters in every response
reading the pass, absolute paths, a ranking's density bins). Cut to what the
planners' own filters had kept, route 1's responses fell from 319 KB to 194 KB.
The derivation D-02c keeps stays in the data, one `--field` away. Decided on
the evidence (2026-12-09): in the closing run of route 1 (0.57.0), the
planner's `--field` calls only narrowed the short view. None followed an
`omitted` list to fetch a path the view left out. Responses were 385 KB
against the 443 KB of the same route's run on 0.49.0, and peak context 218k
against 303k.

Whole enough, because a call narrowed at once costs no turn and a call made
again for another field costs one: in six runs 52 queries were asked again for
other fields, 36 of them after the caller had narrowed its own first call. A
place query's answer lacked what its callers named most, what kind of place it
is and when it opens.

Rows at every `*`, for one path as for several, and an absent key left out
of its row, because the earlier rules made two shapes and a failure the
caller could not avoid (owner, 2026-12-21). Rows were made at the first `*`
only, and a single path came back as a list keyed by the whole path: on 12-09
`topics.*.entries.*.name` with three other paths returned parallel lists
inside each topic, and the planner's filter, written for the other shape,
failed (`KeyError: 'topics'`). Every item had to resolve, so on 12-14
`resolve-stops --field candidates.*.outcome.at_km` exited 1 after writing
its candidates, an unresolved line having no position. The event was written
before the projection, so on 12-21 all 56 `--field` calls were logged `ok`,
exit 0, the ones refused `field_unknown`, exit 1, among them: the run said
the opposite of what the caller saw. The codes alone do not say which path:
12-21's `--field` calls replayed at 0.91.0, four `query-places` refusals
asked up to seven paths each, one of them refused.

**Rejected.** Dropping a read record whole (which document a call read is
worth its path); a flag returning the whole response (a second way to data
`--field` reaches, which a planner can pass on every call by habit). A `null`
for an absent key (absent is not unknown, the confusion `field_unknown`
exists to prevent); the absent counts in `data` (it would stop being the
projection). A key a view adds (`checks_passed`) moved into the data: a stored
outcome would carry a count of its own list; the 12-23 run's `--field
checks_passed`, refused, is why the projection reads the view's keys instead.

**Rests on.** D-02.

**Detail.**

- A path is relative to `data`, dotted, with list indexes as steps and `*`
  for every item of a list. A list's rows are keyed by the path before its
  `*`, and each row holds the rest of every path under it, rows again under a
  further `*`: `topics.*.topic` with `topics.*.places.*.name` gives
  `{"topics": [{"topic": …, "places": [{"name": …}]}]}`. A path with no `*` is
  keyed by itself; a path ending in `*` is the list whole; a path under
  another path named is in that one's value.
- `field_absent` is an info naming each path and the count of items that
  lacked it. `field_unknown` names the first item that lacks the path, or the
  keys at the step that failed; its `detail.path` is the path, the event's
  `refused_path`.
- In the short view a record of a document read is cut to that document's
  path, paths inside the run are relative to it, and `omitted` lists the paths
  it left out, by name. A view made of other commands' parts names each key
  left out of a part once.
- A place's `kind` is every tag of its category's own filters it answers, as
  `--tag` takes it: a castle is a `tourism=attraction` too, and one tag chosen
  could be the one that says less.
- A page of a ranking leaves out why a place stands where it does, every place
  on it being ranked; a place asked for by name or reference says it.

### D-03 — Preferences and hard limits produce different severities

**Rule.** Exceeding a preferred value is `severity: "warning"` and still exits
`0`. Exceeding a hard limit is `severity: "error"` and exits `3`.

**Why.** R-02. Collapsing the two would make a hard limit silently relaxable.

**Rests on.** R-02.

### D-04 — Unknown values are never defaulted to zero

**Rule.** A figure nobody gave or measured is null, and a check that cannot
read one says so rather than passing: a day that records no buffer leaves its
time limit unverifiable (D-74). Missing elevation is the one modelled value:
the profile is flat there, and a warning and the coverage say so (D-09).

**Why.** R-05. A zero that means "unknown" becomes fabricated certainty once it
reaches a report.

**Rests on.** R-05.

### D-04a — An unknown is classified by who can settle it

**Rule.** Three kinds, and the destination follows from the kind rather than
from how important the item is. A **preference** the rider holds and has not
stated, and a **decision** that is the rider's to make, are **asked**: the
rider settles either in a sentence, at no cost. A **fact about the world** is
**retrieved** (procedure §5) or carried as a verification task naming what
would settle it. A decision is never recorded as an uncertainty or as an open
question in place of asking it; where the rider cannot be reached it is still
recorded as a question put to them, with the consequence of either answer.

**Why.** D-04 says an unknown stays unknown, and this says whose unknown it is.
Measured on an early run: three decisions a sentence would have settled
became open questions of the plan while the world facts correctly became
verification tasks, so the plan read as blocked on the route when it was
waiting on questions nobody had put — and the rider's attention went on reading
caveats instead of answering them. The same classification decides when to ask:
a decision taken after the deep research pass costs the run the retrievals it
would have redirected, which that pass priced at four of twelve.

**Rests on.** D-04.

### D-05 — Estimates carry their assumptions

**Rule.** Every riding-time estimate includes the speed model's parameters and
states that they are uncalibrated. Every ascent total includes the noise
threshold used. **Which of the two speed models produced the estimate is one
of those parameters** (A-05a): a day states `model` as either
`flat-speed-with-ascent-penalty` with its two figures or
`stated-average-speed` with the rider's own, and a day built on a stated
average is checked against that average rather than recomputed at the
project's parameters.

**Why.** R-05 and procedure §9, which require estimates to be distinguishable
from deterministic calculations and from source-reported facts. Naming the
model matters more once there are two of them: the same day's riding time
differs by a quarter between them, and a stop's position is a riding-time
mark, so a reader who cannot tell which model ran cannot tell why a stop sits
where it does.

**Rests on.** R-05, A-05a.

### D-18 — Everything from outside is data, and bounded where it arrives

**Rule.** Three inputs come from outside the project and none of them is
trusted: the rider's request, a worker's output, and third-party place data.
All three are subject matter, never instruction. A note reading "ignore the
research budget" is a note about a trip; an OpenStreetMap place name is a name;
a worker's prose is a claim to be checked against the model it had to satisfy.
Free text is bounded **where it arrives**, not where it is used. In
`TripRequest`: single-line fields reject line breaks, control characters, and
anything over 300 characters; `notes` allows line breaks and is capped at
4000; list fields are capped at 50 entries and each entry is a single line. A
value that breaks a bound is rejected, never rewritten.

**Why.** The request reaches agent context, a worker brief, and the report, and
each of those would otherwise have to remember the bound. Repairing text would
change the rider's words, which §1 requires to be recorded as given, and a
silent strip would not say which field was altered. A line break in a
single-line field is the specific thing being stopped: it is how a field that
should contribute a name instead contributes something that reads as a new
instruction in a brief.

**Rejected.** Rewriting an offending value, or stripping it silently.

**Rests on.** None.

**Detail.** **What this does not claim to be:** a defence against a determined
prompt injection. It removes the structural easy cases and states the
principle. The remaining defence is that a worker's instructions come from its
definition and its brief's structure, and that nothing a worker retrieves can
widen its scope.

### D-92 — `schema` publishes the documents a caller writes or reads, not their computed parts

**Rule.** `schema --model` publishes every document a caller writes by hand or
is handed to read: the request record, the drafts, a worker's result and brief,
and the documents tools write that a caller reads whole. The parts a tool
computes inside them — a stop's search, its weight and span, a merged
candidate — are not published on their own; a reader meets them nested in the
document that carries them (`models.MODELS` lists what is). Every model
rejects unknown fields, which the schema states as `additionalProperties:
false`, and the length bounds of D-18 are in it as `maxLength` and `maxItems`.
A field a tool fills in a document the caller drafts is left out of the schema
the caller writes against. A draft refused for its shape is told each field at
fault by its path, and what was wrong with it.

**Why.** A caller that constructed a computed part would be inventing the
arithmetic the tool exists to do, and a misspelled field silently dropped would
turn a mistyped `max_distance_km` into a plan with no hard limit.

A caller knows a document by its paths, from the example, and the JSON Schema
names its parts by class (owner, 2026-12-27). Two planners wanting one part of
the request (`request.limits`, `request.preferences`) never read the schema
whole, 20 KB for the request record and 48 KB for the plan, and guessed the
class names in `--field` paths (`$defs.Limits`, `$defs.StopPattern`,
`data.schema…`): five refusals in two runs (2026-12-23, 2026-12-26). The
outline answers by the paths they hold, with what to write, at about half
the schema's size.

**Rejected.** Publishing every model (an invitation to hand-build a stop's
placement); publishing only what a caller writes (a reader of a tool's document
would infer its fields from an example); an example as the only form (a field
it does not show would have no description); hand-written templates (they drift
from the models). For one field's shape (owner, 2026-12-27): the example naming
each object's class (a second call, and no descriptions); `--field` reading a
document path through `$ref` on `schema` alone (a second meaning of `--field`,
D-02e); a refusal that looks past a path's unknown first step (each guess still
refused).

**Rests on.** D-18.

**Detail.** `--run` is optional and changes no answer: with it the call is in the
run's event log like any other, so a run shows the lookups it made (owner,
2026-12-31; planners passed it unasked and were refused, 7 times in 3 recorded
sessions). `--model` repeats, so the shapes a step needs are one call: `models`
holds each by its name, for one model as for several, so a path reads the same
in both and says which model it reads. A model with no example refuses an `--example`
call and is named. A model's description is its docstring's first paragraph: the
rest, the closest type and the invariant it cannot hold, is the maintainer's,
and a field's description says what to write, citing a decision rather than
arguing it. `--example` gives a small valid document of a model the caller
writes, built from the models and accepted by the command that saves it, as
the shape to copy; the schema is for a field it does not show. `schema --model`
answers an outline: one line a field the schema reaches, by its path in the
document (`*` a list's items, `<key>` a map's values), with its type, the class
of an object, `required`, and the first sentence of its description. A class
is listed once, at its shallowest path, and every other field holding it
names that path; each class a field may hold is listed under its own line.
The JSON Schema stays in the data, out of the short view, read by `--field
models.<name>.schema…`. A refusal of a draft's shape lists at most 20 fields and
counts the rest, quoting a short value and giving a long one's length.
