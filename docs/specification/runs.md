# Specification: Runs and their documents

What a run records, how a document is named and versioned, and when a run is
closed. The requirements and assumptions every topic reads, and
the index of decisions, are in [index.md](index.md).

### D-06 — Run artifacts are saved per run, with inputs copied

**Rule.** Each run is a directory `runs/<timestamp>-<slug>/` containing
`input/`, `exports/`, `workers/`, and `manifest.json`. Inputs are copied into
the run rather than referenced.

**Why.** A-01, and a run must stay reproducible after the original request or
track is edited. `runs/` is excluded from version control.

**Rests on.** A-01.

### D-06a — A run records what happened, not only what it produced

**Rule.** Each run keeps two chronological records beside its artifacts.
`events.jsonl` is machine-written: the CLI appends one event per call into an
open run (D-47), with the arguments, duration, response size, status, and issue
codes, and the steps the call ran where it ran several (D-122). The manifest names the code that produced the run: `tool_version`, and
`source_commit` with `source_dirty` when the run came from a checkout, both
`null` when it did not. `notes.md` is agent-written through `append-note`: why
a candidate was rejected, what is still unresolved. Every subcommand takes an
optional `--run` saying where to record; `new-run` records its own creation. A
log that cannot be written is a warning on the response, never a failed call.

**Why.** The artifacts show the result, not how it was reached, so a
disappointing plan cannot be diagnosed from them. The same events supply the
tool-cost figures needed to decide later whether anything is worth caching, at
no extra cost. Logging is a side record, so it must not be able to turn a
usable result into an error.

**Rests on.** None.

### D-06b — A run is open until it is deliberately closed

**Rule.** `manifest.json` carries `status`: `in_progress` from creation until
`close-run` sets `complete` or `abandoned`. `complete` needs one
`validate-plan` at exit 0 in the run, beside the other required calls, so a
run whose every validation failed is mended or closed `abandoned`. It also
needs the newest export to be of the newest plan version (D-93). `abandoned`
is always open: no check or hook refuses it, and a failed check is a verdict,
never a gate on the close. One trip is planned at a time (A-08), so the run
directory needs no grouping above it, and the timestamp in the run id supplies
the chronology. `new-run` names the run after the track by default.

**Why.** A run that stopped halfway and one that finished both leave artifacts
behind, and only the caller knows which happened. A plan *version* is a
revision inside one run (R-06); a *run* is a separate planning attempt.

**Rests on.** A-08.

### D-06c — Notes are never the source of truth

**Rule.** A note explains; it does not hold state. Anything a plan depends on
is also recorded in the plan, the request, or a worker result, where the
deterministic checks can see it.

**Why.** State that lives only in prose is invisible to validation, which would
make R-02 and R-05 hold on paper while a hard limit or a missing source sits
unchecked in a note.

**Rests on.** R-02, R-05.

### D-06d — A run says where its evidence came from, or it came from here

**Rule.** Everything a plan rests on is in the run that produced it. Evidence
from an earlier run enters a plan only when `manifest.json` names that run in
`derived_from` and every reused claim keeps the retrieval time it originally
had (R-05, D-12). No manifest field names an earlier run, so no run derives:
the planning agent works from the run it opened, and does not read another
run's plans, reports, notes or worker results.

**Why.** D-20's first rule, one level up. A cache hit was never the problem,
because it carries the age of the answer it held; the problem is reuse that
cannot be told apart from fresh work. A run directory is the deliverable, for
a reader who was not in the session, so a plan resting on another run's
researched hours with nothing in the manifest saying so does not merely risk
bias — it misstates its own evidence.

**Rests on.** R-05, D-12.

**Detail.** What crosses between runs is promoted by a person — a lesson in
docs/trip-planning/lessons.md, which procedure §7 reads by design, a decision
here, or a local fact in the package's store (D-101), extracted from a run and
landed as a reviewed diff. All are reviewed; a run directory is not.

Reuse when replanning the same track is wanted, and is deferred rather than
refused. It needs `derived_from` and a freshness policy that is per claim
rather than per retrieval, because one page carries a description that never
changes beside an opening time that changes without notice
(docs/plan/future/v3.md § *Reusing a previous run's worker results*). A real
replanning session should set that policy; inventing one before then would be
speculative.

Unlike D-22, nothing enforces this: no tool can see a file being read. It is
narrow for that reason, and it binds the run whose output is read as a plan. A
probe that reads one tool's response has nothing to reuse.

### D-13 — A plan enters a run through `save-plan`, which assigns the version

**Rule.** `save-plan` validates against the `Plan` model and writes
`plans/plan-v<N>.json` inside the run, where `N` is the next version in that
run. A submitted version is reported as reassigned rather than honoured.

**Why.** R-06 and D-06. A hand-written plan checked only by `validate-plan`,
which checks that a plan agrees with itself, let a figure mistyped between the
tool that measured it and the file that records it pass as a consistent and
confidently wrong plan. Assigning the version where the plan is written is what
stops a revision overwriting the plan it revises.

**Rests on.** R-06, D-06.

**Detail.** What it does not do: saving checks structure, not truth. A plan
that saves cleanly has had nothing verified.

### D-43 — A document a tool writes is named by the run, per call

**Rule.** `Run.write_document` names every document a tool writes:
`<kind>[-<discriminator>]-<NNN><suffix>`, numbered by counting the documents of
that kind already in the run. No command composes a path of its own, so a
second call cannot overwrite the first call's answer, and a tool absorbed later
costs two lines of adoption rather than a rename.

**Why.** The 1.2v revision's one structural demand is that no tool output is
overwritten and every consumer can name what it read. D-22 records the five
places the run held the opposite.

**Rejected.** Parameters in the filename were considered and rejected: they
read well for the one or two a `propose-areas` call distinguishes and become
unreadable at `match-stops`' four. **They go in the document and in its
row instead** (D-45), which is what makes the name disposable.

**Rests on.** D-22.

### D-44 — A number is not a version

**Rule.** `-v<N>` means one document superseded an earlier one — a plan, a day,
a request record, a report. A bare `-<NNN>` means a separate call whose output
supersedes nothing: `areas-cafe-002` answers a different question from `-001`
rather than correcting it. `Run.write_revision` assigns the first,
`write_document` the second. **A revision that would supersede nothing is not
written** (owner, 2026-12-02). Where a call's document and its inputs equal the
current version's, the call answers with the current version and says so
(`revision_unchanged`, info).

**Why.** Two punctuations, two meanings, applied to every document a tool
writes, so a reader needs no per-tool convention to tell a correction from
another call — and a consumer that wants the latest asks the run rather than
deciding which set is current. A version that differs from its predecessor in
nothing breaks that meaning: one run re-proposed a stage proposal three times
to read other fields of it, four versions of one proposal. Over every recorded
run at 2026-12-02, 9 of 321 versions were such copies and 4 more held the same
content over a newer input.

**Rejected.** Comparing content alone would have skipped those 4 too, leaving
rows naming a request the run had replaced; mending the row instead would
overwrite it (D-43).

**Rests on.** D-43, D-45.

**Detail.** The document is compared less its own `version` and `created_at`,
which differ on every call; the inputs are its row's `derived_from`, less the
version it revises. The same content over moved inputs is written, so a row
always names the inputs its document answers, which `plan_inputs_are_current`
(D-56) walks. A report never matches: its text names its own version.

### D-45 — A run carries a row per document

**Rule.** A run's `documents.jsonl` holds one line per document a tool wrote,
appended as the document is written and never rewritten: the path, the kind,
the discriminator, whether it is a call or a version, its number, the call's
parameters, `derived_from`, when it was written, and what it supersedes. The
row is written by the same helper that writes the document, so a writer cannot
record one and forget the other, and the kinds are data in the row rather than
a list in the code — a new kind of document needs no change to the shape.
`manifest.json` describes the run and holds no row. `ManifestDocument`
publishes a line (`schema --model manifest-document`), `RunManifest` the
manifest.

**Why.** This is the price of D-43. With the parameters out of the name,
nothing else can answer *which call produced this*, and the mapping from a
report to a plan version to the documents behind it is read off these rows.
The rows are a log and the manifest a description, written at `new-run` and
`close-run`: held in the manifest, each document written read and rewrote
all of it (110 KB, 252 rows on `20261223T082700Z-multi-day-alt`), and two
processes writing one run could drop each other's row.

**Rests on.** D-43, D-06d.

**Detail.** `derived_from` names documents **inside this run only**. There is
no freshness field and no second relation beside it: D-06d forbids a run
reading another run's output at all, so there is no second consumer to design
for. Cross-run reuse, if it is ever built, adds its own per-claim freshness
record beside this relation rather than inside it. A run written before
0.96.0 holds its rows in the manifest's `documents`; a reader takes those
first, then the file's, so such a run, or a copy of it written into again,
reads whole.

### D-46 — Run identity is `manifest.run_id`; `--run` stays a path

**Rule.** Every response carries `run_id` in the envelope, set from the run's
own manifest whenever the call named a run and `null` otherwise. `--run`
remains a path.

**Why.** Every response that names a document names it by a path, and a path
alone leaves a reader who did not make the call unable to say which run it
belongs to.

**Rejected.** A run id as the `--run` argument: it would need a runs directory
to resolve against, and only `new-run` has one, so accepting an id would put
configuration on every command.

**Rests on.** D-06.

**Detail.** Two consequences are rules of their own: containment is checked
for every command that reads a run document (D-30), and `close-run` refuses
`complete` while a required call has no successful event.

### D-47 — A closed run is immutable at the write

**Rule.** A call whose `--run` names a run with a manifest status other than
`in_progress` is refused as `run_closed` before its command runs, and nothing
is written or logged: no document, event, note or exported track. One check
for every command, reads included, so no command has a case of its own; a
closed run is inspected or validated on a copy reopened. Beneath it,
`Run.write_json` and `write_text` raise `RunClosedError` on a closed run, for a
caller of `Run` outside the command line. The close itself is the last write a
run takes: its `run_closed` event and its own `tool_call` are recorded. So a
run closes only once the rider has accepted the plan (procedure § Working
notes); whether the rider accepted is the agent's judgement: `close-run`
cannot read it.

**Why.** A closed run's artifacts are the record a report was built from, and a
file that changed after the run closed cannot be told from one that did not.
Enforced before the call rather than re-verified by an audit. A guard on the
two document writers alone let 7 of 38 closed runs take events or notes after
their close (checked 2026-11-23). A correction after the close would land in a
new run, which D-06d bars from reading this one's plan, and every decision
R-06 preserves would be lost.

**Rejected.** Answering a read on a closed run and logging nothing (a case at
each unguarded writer, at both logging callers and for the closing call's own
record, where one check before the command has none).

**Rests on.** D-06b, D-06d, R-06.

**Detail.** What the check does not cover: `inspect-route --profile-out`
pointed into a closed run without `--run` names no run and still writes, and a
manifest that cannot be read passes, for the command to report.

### D-48 — No run is migrated; a reader accepts its own compatibility line

**Rule.** A run is written in the layout D-43 to D-45 describe, and a reader
undertakes to read the documents of its own compatibility line, and nothing
older. Before 1.0 the line is the minor version, which semantic versioning lets
break; from 1.0 it is the major. The version that breaks the line drops every
shim that read the older documents, and a field removed inside a line is
either carried by a shim for the rest of that line or is the break. An older
run stays readable as a record; no tool undertakes to take it as input. The
line is held by the shape of the documents, not by a version number: no reader
compares `tool_version`, which identifies the code that wrote a run, and a
document of an older minor version that still has the current shape is read.

**Why.** Shims kept for some older documents while later removals carried none
let a run read in part and fail in part, and nothing said which. The version
names where a break may happen; the shape is what a reader checks:
`propose-stages`, `validate-plan` and `save-report` on 0.24.0 accepted a
0.14.0 run. It is also why the traceability demonstration is an isolated check
over a fixture run built through the helper rather than a replay of an
existing run, and why a replay uses a run recorded inside the current line.

**Rejected.** A compatibility branch in every reader, which every tool added
later would inherit.

**Rests on.** D-43, D-44, D-45.

**Detail.** A shim is a validator that strips a removed field or rewrites a
removed value, a default for a value only an older document lacks, or a schema
description naming an older version.

Inside a line, the patch version marks a change of values alone: a run's
figures or text differ, and its commands, its documents' shapes and its issue
codes are as they were.

### D-94 — A run stores the decisions and what they read; a view is computed when asked

**Rule.** A run document holds what checking and replaying the run needs: each
decision, and the inputs it read. Anything derivable from those is a view,
computed when a step asks for it, as `query-places` and `query-break` compute
theirs. A figure the whole document shares is stored once, at the document's
top, and never copied into each of its days.

**Why.** A copy is one more statement that can disagree with what it copies.
Every reader then has to choose which one to believe. Measured on a recorded
single-day run on route 2, before this change: the stage proposal was 97 KB
(compact), of which 19.9 KB were windows repeated across two variants, plus
1.5 KB of pacing for each day. A 7.8 KB sights brief carried about 3 KB that
no worker reads, and that brief is the only one of these documents a model
reads whole. Stage and ranking documents are read only through a command's
response, so for them a copy costs disk and replay, not context.

**Rejected.** A survey of every data layer before any change: the large layers
are not read by a model, so the survey would decide disk size only. Each day
naming the windows it passes was rejected too, because the overlap with its
kilometres already says which they are.

**Rests on.** None.

**Detail.** Each case:

- **An adjustment stores its list** (D-60). The variant it produces is applied
  again by every command reading it.
- **A trip's pacing is stored once**, as the stage proposal's and the plan's
  `pacing`, not in each day's `schedule.assumptions`. The plan's is the
  proposal's, written by `save-plan`, and `validate-plan` rechecks the days at
  it.
- **The route's density windows are stored once**, as the stage proposal's
  `windows`. A day passes the windows that overlap its kilometres, and keeps
  only its `settlements`, the windows grouped by name.
- **A day's stop additions are its stops**, each the stop that answers a
  rider's line (D-38), and not listed again in the schedule. The assumption
  that explains the budget gives the totals only.
- **A worker's brief names a place by its `ref` alone.** It carries no
  `osm_type` and `osm_id` beside it, no coordinates and no rank, a prefetched
  page's `extract` without its title and first line, and no copy of the
  prefetch's source records: `save-worker-result` reads the records from the
  prefetch the brief names. The brief itself stays stored although derived,
  because a worker has no shell to ask for a view (D-79).
- **A stored ranking, a merge and a stage proposal are read through a
  view**, and none of the views writes. `query-ranking` pages a topic's whole
  order and gives any entry's standing: its rank, its cut, or the cluster
  member that stands for it. `query-research` gives each merged candidate's
  claims, the retrievals spent on it as `merge-research` figures them, and the
  worker results' failures that name it. `query-stages` gives one variant of a
  proposal, or one of its days, as `propose-stages` computed it, read at the
  proposal's pacing against the request and the pass it names;
  `propose-stages` itself prints a row per day (D-02e).

### D-97 — A run keeps its dialogue

**Rule.** `dialogue.jsonl` in the run holds the session's rider and planner
text, one row per text block, `{ts, role, text}`, verbatim, in transcript
order; a planner's row also holds `ends_turn`, whether the planner stopped
there or went on to a call. It is written before `close-run --status complete`,
by a logging tool the skill runs (`scripts/runtime/export_dialogue.py`), and
replaced where it runs again. It is a record, not run data: no command reads it
and no hook runs it. What was said is read from a transcript by this tool's
reading alone, wherever it is needed: the web UI (D-113), the measures, the
trials.

**Why.** A run held tool calls and no conversation. In three recorded runs 0 of
the 17 planner messages the rider answered and 6 of the rider's 18 multi-word
messages were stored whole, and a question and a challenge the plan turned on
were in no file of their runs. An interactive transcript marks the rider's
message `origin: {kind: human}`; a headless one carries no `origin` and names
the session in `entrypoint` (2026-11-24), so the roles are read from either.

**Rejected.** A hook on the close (owner: it runs on every shell call of every
session in the project, to act on one command of a planning run); the skill's
own hooks (they end with its session); copying the transcript (harness-internal,
and most of it tool output the run holds).

**Rests on.** D-47.

**Detail.**

- **Roles:** `rider` is the rider's message, a message queued mid-turn, or the
  reason given with a rejected tool call, in an interactive session and a
  headless one alike (`claude -p`, the Agent SDK), whose transcripts mark the
  rider's message differently. A command's output is never the rider's, even
  where it quotes a rejection. `planner` is the main chain's text.
  `note` is one first row, present where the session began after the run was
  created, marking the dialogue partial.
- **Span:** from the last rider message at or before the session's first
  record naming the run by its own id, to the transcript's end as it stands. The
  planner's words after the close are therefore in the transcript alone. A line
  the session is still writing is not read.
- **Left out:** tool calls and results, thinking, workers, task notifications,
  worker hand-backs, harness blocks and the harness's mark of a stopped turn.
  The event log holds the calls (D-06a).
- **When:** for a session that ended without a close, the same tool run by
  hand: into the run while it is open, beside it as `<run>-dialogue.jsonl` once
  closed (D-47), never replacing that file.
- **A record, not run data:** a grader reads it (D-98's first rule), failing on
  a trial runner's record and warning on a driven run's, which may be partial
  or missing. The web UI shows a run from it where the transcript is gone.
- **Privacy:** the file holds the rider's words whole and what research found,
  contacts included. `runs/` stays untracked, and a dialogue is scrubbed before
  it becomes a fixture.
