# Tools manual

For developers: the response every command returns, and how a command is
built. The CLI is the reference for the commands themselves, read on demand:

```bash
uv run gpx-to-trip --help                         # the commands by planning step, and what they share
uv run gpx-to-trip <command> --help               # its arguments
uv run gpx-to-trip <command> --help --verbose     # and what it reads, writes and implements
```

`--help --verbose` gives each command's **Reads** (a run document defaults
to the run's newest, and the flag that names another is given), **Writes**
(inside the run) and **Decisions**, the ids whose entries say what the
command does and why (docs/specification/index.md §9 lists them). They live
with the parser (`cli.parsing.add_command`), so a command cannot be added
without them. The top-level help names the commands that use the network.

## The response

Every command prints one JSON object to stdout, in the same shape whatever you
called and whether or not it succeeded:

```json
{
  "status": "ok | warning | error",
  "command": "inspect-route",
  "run_id": "20261031T192249Z-multi-day",
  "message": "Velo Dunajec: 180.9 km, 874 m ascent, 4400 points. (1 warning)",
  "data": { "...": "the command's own result" },
  "issues": [
    { "code": "large_point_gaps", "severity": "warning", "message": "...", "detail": {} }
  ]
}
```

- `status` is derived from the gravest issue: `error` beats `warning` beats
  `ok`. It is never set by hand, so it cannot disagree with `issues`.
- `issues` holds anything needing attention, with a severity of `info`,
  `warning`, or `error`. An `info` issue leaves the status `ok`.
- `message` is a one-line human summary, with a count appended when something
  needs attention.
- `data` is `null` when the call could not be carried out. Inside it, one
  name for one thing across commands: a list of places is `places`; a count
  sits under `counts`, never named like a list (`counts.listed`, not
  `listed`); a place is named by its `ref` (`node/123`), with `osm_type` and
  `osm_id` beside it where the document it comes from stores them
  (`models.base.with_refs`). A planner guesses a key from the last response
  that held it. A filter a planner loops over takes several values instead
  (`--name` on the three queries, a place matching any), and a command
  asked for several days lists each under `days`, one shape for one day or
  several (`rank-candidates`, `query-ranking`; each day still its own
  ranking).
- `run_id` is the run this call was recorded in, read from that run's
  `manifest.json` rather than from the `--run` path you typed, and `null` where
  the call named no run. Every response that names a document names it by a
  path; without this a reader who did not make the call cannot say which run
  the path belongs to. A `--run` pointing at something that is not a run
  leaves it `null` and says so in `issues`.
- `command` is the subcommand you called, named the same way on every path —
  including a usage error. A call naming no valid subcommand reports
  `gpx-to-trip`, since there is none to name.
- Repeated detail inside `issues` is capped at twenty items alongside a total
  count, and anything left out is marked `<key>_truncated`.

Exit codes:

| Code | Meaning |
|---|---|
| `0` | status `ok` or `warning` |
| `1` | the call could not be carried out: bad arguments, input, or I/O |
| `3` | the checks ran and did not pass |

Both failures report `status: "error"`; the exit code and the issue's `code`
say which kind. Codes are stable identifiers — `invalid_gpx`, `invalid_plan`,
`not_found`, `target_exists`, `io_error`, `invalid_input`,
`invalid_arguments`, `recording_missing` — so you never branch on an exception name.

Bad arguments come back in this same envelope, not as argparse's usual plain
text. The exceptions are `--help` and `--version`, which are argparse's own
output.

### The short view

With no `--field`, `data` is the command's short view: what the next step
reads, with `omitted` listing by path what it left out (D-02e). A record of a
document the call read (`places_read`, `ranking_read`, `merged_read`,
`request_record`, `stop_candidates`), at the top or in each of `days`, is
that document's path, and a path
inside the run is relative to it. `--field` reads the whole data, the omitted
paths included, and a key the view adds (`checks_passed`, `considered_count`)
through `cli.short.widened`. A command's own cut is its `Shape` in `cli.short.SHAPES`;
a command with none prints its data whole but for those two. A `Shape` keeps
what callers go on to ask for: a field left out costs a turn, one too many some
bytes.

### Reading one figure: `--field`

Every subcommand takes `--field <path>`, repeatable. It narrows `data` to the
paths you name and changes nothing else — `status`, `command`, `message` and
`issues` are all still there, so a warning cannot be projected away (D-02e), and
`run_id` still says which run the call was in:

```bash
uv run gpx-to-trip inspect-route example/single-day.gpx \
  --field distance_km --field ascent_m
```

```json
{
  "status": "ok",
  "command": "inspect-route",
  "run_id": null,
  "message": "Bardo-Swidnica: 64.7 km, 838 m ascent, 13 m/km, 2189 points.",
  "data": { "distance_km": 64.65071032188085, "ascent_m": 837.7200000000003 },
  "issues": [{ "code": "no_point_times", "severity": "info", "message": "..." }]
}
```

- A path is **relative to `data`** and dotted, with list indexes as steps:
  `segment_point_counts.0`, `start.lat`. The key in the
  response is the path as you wrote it.
- `*` takes **every item of a list**, and the list comes back as **rows**,
  one object an item, at every `*` level and for one path as for several:
  `places.*.name` and `places.*.at_km` give `"places": [{"name": …,
  "at_km": …}, …]`; `topics.*.topic` with `topics.*.places.*.name` gives
  `"topics": [{"topic": …, "places": [{"name": …}]}]`. A path ending in `*`
  is the list whole; a path under another path named is in that one's value.
- An item **lacking** a path leaves it out of its row (absent, never `null`),
  and a `field_absent` info counts, per path, the items that lacked it. A
  path no item holds is `field_unknown`.
- A path that does not resolve is an **error** — `field_unknown`, exit `1`,
  `data: null` — and the message lists the fields available at the step that
  failed. A mistyped path never comes back as a figure the response does not
  carry. The call has already run, and may have written a document, so the
  error keeps the call's own message, after "The call itself ran (status)",
  and its issues beside `field_unknown`: an error that dropped them was read
  as a failed write and the write was made again. A path naming an envelope
  key (`message`, `issues`, `status`, `command`, `run_id`) says that key is
  in every response.
- A call that carries no data, a refusal, is returned **unprojected**, its own
  code and exit status kept: there is nothing to narrow, and a `field_unknown`
  in its place sent a caller retrying paths instead of reading why it was
  refused.
- It is **read-only**, and the event log records **what the caller got**:
  the status, exit and issue codes of the response printed, a
  `field_unknown` included, with the call's own message and response size.


### Recording a run

Pass `--run` to any command to record the call in the run's `events.jsonl`:

```bash
uv run gpx-to-trip inspect-route example/multi-day.gpx --run runs/20261031T192249Z-multi-day
```

Each event holds the command, its arguments, how long it took, how large the
response was, the status, and any issue codes — so a finished run shows what
planning actually did, not only what it produced. A call that ran several
commands' steps lists them in `steps`; a reader asking which commands a run made
goes through `runs.performed`, one measuring calls reads the events (D-122). Omit `--run` and the call
simply goes unrecorded. A `--run` that is not a run directory gives you a
`run_log_unwritable` warning, not a failed call.


### Inputs taken from outside the run

Every command that reads a run document reports one that came from elsewhere:

- `input_outside_the_run`, an **error** that writes nothing, for a document
  only a tool writes — a schedule, a bins table, a places pass, a plan, a day.
  Such a document is addressable in the run it was written into, so one from
  elsewhere would leave this run recording figures read from a document it
  cannot show.
- `input_not_in_the_run`, a **warning**, for everything else — a draft or a
  judgement you wrote by hand. Whether such a path is durable is
  yours to judge; the run records that it is not its own.


## How a command is built

Argparse subcommands, one handler each. A handler returns a `Result`; `main`
records the call, narrows the response if the caller passed `--field`, and
serialises it with `cli.parsing.emit`, returning the `exit_code`. Handlers
never choose an exit code themselves.

`cli.app` holds only what belongs to no one command: `main`, the event-log record every call goes through, and a
`_build_parser` that asks each `cli.<group>` module to register its own
subcommands. A group module owns its parsers, its handlers, and the prose of
its responses; `cli.parsing` holds the parser every group builds on --
`emit`, `JsonArgumentParser`, `add_command`, the shared options
(`add_run_option`, `add_places_option`, `add_bin_km_option`,
`add_ascent_threshold_option`), and the `--field` projection
(`add_field_option`, `project`) -- `cli.support` the small pieces groups share, and
`steps.reading` what a handler reads a run through. They are separate so a
group can use them without importing the module that imports it.

Eight commands are thin: `save-request`, `resolve-stops`, `save-stop-candidates`,
`settle-stop`, `propose-stages`, `select-variant`, `rank-candidates` and
`apply-change`, which runs the others' functions in order (D-122). The
handler reads the agent's draft and calls a function of `steps/`, which reads the
run, calls the core, writes the document and returns the `Result` (D-102).

What is *not* in a group module is any rule. A handler parses its arguments,
resolves its inputs through `runs`, calls the one core function that owns the
command's concern, and wraps what comes back in the envelope. The core function
takes values rather than paths or argument namespaces, and returns a value
whose `to_dict` is the response's data. So these belong in the core, not in the
handler: arithmetic, a policy derived from arguments (a threshold, a count), a
check that produces an `Issue`, and the rounding and ratios a decision is made
on (D-34). A figure or a verdict produced at the command line is one no test
can reach except through argparse, and one a second command has to copy.

#### How a command takes the agent's judgement

One pattern, in three variants. The agent writes judgement as a draft against a
schema `schema --model` publishes; the command fills in what the run measured,
refuses what it cannot account for, and writes a document the run names
(D-43 to D-45); a consumer reads the newest through `runs` and records which it
read. A new command takes one of the three and cites it rather than restating
it.

| Variant | The agent writes | The command | Writes | Today |
|---|---|---|---|---|
| **Save** | the whole draft | checks it and refuses a value nothing accounts for; fills nothing in | a revision, `-v<N>` | `save-request`; `save-report`'s prose, with the report written from it |
| **Save and fill** | a draft naming references | resolves each reference against the run — a name and a position come from the discovery pass, never from the draft — and refuses one the run never produced | a revision, or a numbered call where each answers a different question (D-44) | `save-plan`, `save-research-plan`, `save-worker-result` |
| **Compute, then revise** | the readings the computation takes | computes the outcome; the agent changes it through a save command, which revises the outcome and fills a place from the pass | `-v1`, then each revision `-v<N>` | `resolve-stops` → `save-stop-candidates` or `settle-stop` (D-55) |

**A revision equal to the current one is not written** (D-44). Where a
call's document, less its own `version` and `created_at`, and its inputs,
less the version it revises, equal the current version's, nothing is
written and no row is added. The response names the current version: its
`path` and `version`, "Unchanged: <path> is current, so nothing was
written" where it would say "Written to", and `revision_unchanged` (info)
with the path. So a call made again to read another part of its response
costs no version. Equal content over moved inputs is written, so each row
names what its document answers. `Run.write_revision` holds the rule; a
command that puts its version inside the document reports the version
returned, never the one it computed.

**A draft carries the agent's judgement, never the documents it was made
from.** A run document a command reads — the request record, a discovery
pass, the version a revision supersedes — is named by a flag whose default is
the run's newest of that kind, resolved through `run_inputs.document_read`, refused
when it comes from outside the run where `runs._TOOL_WRITTEN_ROLES` says so,
and recorded in the row's `derived_from` and in the response. A path written
inside the draft would be a second statement of which version was read, and
the one nothing resolves. `apply-change` takes several commands' drafts in one,
each part its command's own type and checked by its step's code, and names a stop
line by its words, since a line the same draft adds has no id yet.

**A revision runs the check its creation ran**, through the same core
function: a save path with a weaker check is a way round the rule the compute
path enforces. In the compute-then-revise variant that is the structural check,
not the computation: a revision records the choice the computation exists to
refuse to make.

`schema` is the one subcommand that answers a question about the interface
rather than about a trip. It takes no `--run`, for the same reason `--help` and
`--version` do not: it describes the tool instead of doing planning work, so
there is nothing about a run to record. Its `--model` uses `choices=sorted(MODELS)`,
which makes an unknown name an argparse failure and so already an
`invalid_arguments` response — no code of its own.
It answers an outline of the model by the document's own paths (`outline`),
one line a field, and keeps the JSON Schema in its data out of the short view,
for `--field models.<name>.schema…` (D-92). `--model` repeats: `models` holds
each model by its name, a single one too.

`refusals.shape_problems` words a pydantic `ValidationError` for whoever wrote
the document: each field by its path, what was wrong and the value given or its
length, without pydantic's own text (D-92). A command refusing a draft itself
uses it through `refusals.unread`.

`refusals.attempted` translates exceptions into `Result.input_error` with a stable
code, for `main` and for each step `apply-change` runs:

| Exception | Code |
|---|---|
| `GpxError` | `invalid_gpx` |
| `types.result.Refusal` | its own `code`: a core function refusing an input it was handed |
| pydantic `ValidationError` | `invalid_plan` |
| `FileNotFoundError` | `not_found` |
| `FileExistsError` | `target_exists` |
| `recorded.RecordingMissing` | `recording_missing`: a test's recordings hold no answer, and nothing was sent (D-100) |
| other `OSError` | `io_error` |
| other `ValueError` | `invalid_input` |
| argparse failure | `invalid_arguments` |

Order matters in that `except` chain. `GpxError`, `Refusal` and pydantic's
`ValidationError` all subclass `ValueError`, and the file errors subclass
`OSError`, so the specific cases must come first.

Catching `OSError` rather than only the two file errors keeps D-02's envelope
intact for a caller parsing stdout: an unwritable export directory would
otherwise escape as a traceback, printing no JSON.

`JsonArgumentParser` overrides `error()` so a usage error also comes back in
the envelope. Argparse would otherwise print plain text to stderr and exit 2,
which is neither the documented contract nor parseable. Subparsers inherit the
class automatically, since `add_subparsers` defaults to `type(self)`.
`--help` and `--version` remain argparse's own output. Arguments a subcommand
leaves over are rejected by the top-level parser, which knows no subcommand, so
`main` parses with `parse_known_args` and refuses them under the subcommand's
name.

`--field` is added in `_build_parser`, once, by walking
`subparsers.choices` after every group has registered. It is a property of the
envelope rather than of any command's arguments (D-02e), so a new subcommand
gets it by existing and no group module can forget it or word it differently.

`run_id` is set in `main`, after `_record_call` and from the manifest the run
itself holds — never from the `--run` path, which is a path and not an identity
(D-46). One place, so no handler can forget it, and a result rebuilt on a log
failure cannot lose it. A `--run` that is not a run leaves it `null`: the call
already reports the fault, and a guessed id would be worse than none.

`_viewed` makes the response the caller gets (the short view or `--field`'s
projection) before `_record_call`, which takes from it the status, exit and
issue codes and from the call its message and `response_bytes`. A run then
records what the tool did and what its caller was told: a projection refused
after the call ran is `error`, exit 1, in the log as on the screen, with the
path refused as `refused_path`, from `FieldPathError.path` (D-02e). A
path that does not resolve replaces the response with a `field_unknown` input
error, which is why `project` raises instead of returning `None` -- an absent
figure and a figure that is unknown are different answers, and the option
exists to stop them being confused.

`_record_call` appends the event for every call after the handler returns, so
one place covers the calls that failed as well as those that worked. Argparse
failures are the gap: they are rejected before the arguments are parsed, so no
run is known. `--run` is optional on the calculation tools and required where
the run is the subject of the call. A log that cannot be written becomes a
`run_log_unwritable` warning rather than a failure, because a side record must
not be able to discard a usable result.

`duration_ms` is measured around the handler, so it excludes interpreter
startup — roughly the same again per call, as the agent pays it.

Handler conventions:

- Pop the issue list out of the payload (`data.pop("findings")`,
  `data.pop("violations")`) so the same list is not maintained twice.
- Write a `message` that states the actual outcome, with the figures in it.
  It is the first and sometimes only thing a model reads.

No subcommand assumes a default start time. Omitting it is an argparse error
rather than a filled-in value (R-03, D-04).

### Adding a command

The logic goes in the module that owns the concern ([adding-a-tool.md](adding-a-tool.md),
steps 1 and 2); the command around it:

1. Add a `_add_*` parser and a `_handle_*` function in the `cli.<group>`
   module the command belongs to, and name the parser in that module's
   `add_subcommands`. `add_command` takes its line and its manual: `reads`,
   `writes` and `decisions`. The handler returns `Result.ok` or
   `Result.from_issues`; the status and exit code follow from the issues, so
   there is no exit code to choose. In `cli.app`, the command joins its
   planning step in `COMMAND_GROUPS`; the CLI refuses to start otherwise.
2. Expose parameters that change results as flags, and echo them in the
   output. Do not declare a flag that already exists on other commands for the
   same thing: a common option belongs in `cli.parsing` with one call site per
   command, as `--run` and `--places` have (the command passing in what is
   its own: why it reads the option, a default of its own), or is registered
   for every subcommand in `_build_parser`, as `--field` is. `--field` needs nothing from a new
   command -- a reader can project any `data` it returns. Where most of its
   `data` is not what the next step reads, give it a `Shape` in
   `cli.short.SHAPES`.
3. If the natural output is long, write the full data as a run artifact and
   return a bounded summary with its path, as `inspect-route` does with the
   elevation profile (D-02d). The response is sized for a model's context; the
   file is sized for the next tool. Say in the response when no file was
   written. Truncate only unordered collections -- cutting ordered data such as
   a profile deletes the end of the route instead of shortening a list.
4. Test the logic directly and the subcommand through `main`, asserting the
   envelope rather than a bare payload.
