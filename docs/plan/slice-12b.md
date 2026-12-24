# Slice 12b — stabilization and improvements, the second round

**Status: not started; tasks proposed (2026-12-24), not designed.** Split
from slice 12a (owner, 2026-12-24) to keep slices small: 12a holds the
consolidation, which changes no behaviour, and this slice the rows that
change what a command or the report does, with the closing run. Its place
in the sequence is PLAN.md § Slice order's: after slice 12a, before slice
13.

**To pick up:** after 12a closes, design § *Tasks* against the code then,
with the rows 12a's register triage adds (§ *The items as found*, *From
slice 12a*); then task 1.

## Why it is a slice

Slices 11a and 12 left fixes and small improvements that change a command, a
stored document or the report: one of them decided (the agent's decisions as
a list), the others found in 11a's closing smoke run and its review. A
consolidation changes no behaviour (PLAN.md § Planning the next slice), so
they are built here, after 12a, under one replay whose differences are
named, as 11a did. The slice ends in a run, so the package slice 13 records
has been seen by a rider and a model after its last change.

## Tasks (proposed 2026-12-24)

In the order that makes each next one safe: the local fixes first, then the
new command and the stored shape the closing run's planner will use, the
design last among the code, and the run after every change. Each row's text
is in § *The items as found*, by its name; each task's design lists its
cases at the level that shows them (design.md item 15) and is built under
one replay whose differences are named, as 11a did.

| # | Task | Kind (AGENTS.md § Working approach) | Shown by |
|---|---|---|---|
| 1 | `validate-plan --field checks_passed` refused | a local fix | L0: the key the short view shows is accepted by `--field` |
| 2 | `schema --help` gives no example path | a local fix | L0: the help names a `$defs` path that resolves |
| 3 | `query-request`: a request's stop lines and locks with their ids | a new command (docs/development/adding-a-tool.md) | L0 on a fixture's request record; the skill points to it |
| 4 | The agent's decisions as a list, an item a decision, each capped | a stored document's shape and what the rider sees (decided, owner, 2026-12-23) | the row's *Done when*: L0, the example refused as one item and accepted as its 8, an old string read as one item; L1, a dry-run case carrying a list through `save-report` to the MD, the rider page and the graders |
| 5 | The requests' contact, set by the user | privacy; README and D-11 or D-80 with it | L0: with the variable unset, no request's User-Agent carries a contact; set, it carries the variable's value |
| 6 | A worker result checked against another day's plan | a rule: designed first, the owner decides what is refused | L0 on the 12-23 case (a result with no brief, the newest plan another day's) |
| 7 | What 12a's register triage sends here | by each row | by each row |
| 8 | The closing run (§ *Not decided*) | a run | § *Done when*; its review with the `review-run` skill, which answers *the planner read package source* and carries the two closing checks |

## What it deliberately leaves out

- The structure, the documents' budgets and the development tools: slice
  12a.
- *What is current* and a what-if on one day: slice 12a's § *Not decided*
  holds their placement.
- The recording and the publication check: slice 13. A fault the closing
  run finds is fixed here, before the recording, not in it.

## Done when

To refine at design. Outcomes about the request, observable in the closed
closing run (PLAN.md § Planning the next slice):

- The report's *Decisions and trade-offs* is a list, one decision an item,
  none over the item's cap; the rider page shows it as a list (task 4).
- Each wish the plan holds only as an assumption is named in *Decisions
  and trade-offs* as not served (SKILL.md step 9).
- The meal's place is the rider's pick, asked before its services research.

And at the levels below the run:

- Each task's own outcome, at the level its row in § *Tasks* names.
- `uv run pytest` passes; `replay_versions.py --ref <the slice's first
  commit>` shows no difference but those each task names with `--expect`.

## Not decided

- Each task's design, its cases and its *Done when*'s test (design.md item
  15), and task 6's rule (the owner's).
- **The closing run.** Proposed (2026-12-24): an extended smoke run, as
  11a's (`20261223T170138Z-multi-day-short`, $3.44), started only on the
  owner's go, as every costly validation run is, and reviewed with the
  `review-run` skill. It carries the two closing checks, the agent's split
  of its decisions into items, and *the planner read package source*'s
  question: what answer a command's response lacked. A driven run is the
  alternative, at the owner's time rather than its cost.

## For other slices

| Row | To | State |
|---|---|---|
| What the closing run finds that only the recording can show | slice 13 | at the review |

## The items as found

What each task rests on, as it was placed here, with its evidence.

### Moved from slice 12a (owner, 2026-12-24)

Rows slice 12a held from slices 11a and 12; 11a's text, with the tasks and
runs named here, is at the commit docs/plan/history.md gives.

- **The agent's decisions as a list, an item a decision, each capped**
  (owner, 2026-12-23, decided; found at slice 12 task 2's look at the
  rider page).
  - *The problem.* *Decisions and trade-offs* reads as one block of about
    200 words on `multi-day-alt`'s rider page and in its MD. Nothing is
    stripped: the agent wrote it as one paragraph. In both runs holding a
    prose file (`20261221T143734Z-multi-day-alt`,
    `20261223T082700Z-multi-day-alt`) `intro`, `decisions` and `judgement`
    hold no line break; `report-prose-v3.json` equals the agent's
    `report-prose.json`. The skill's step 9 says paragraphs, line breaks
    and `- ` lists are kept (`.claude/skills/plan-trip/SKILL.md`, «Write
    plain text: paragraphs, line breaks …»), never asks for them, and
    neither run used them. `left_out`, the one section stored as a list
    (`capped_lines(LEFT_OUT_LINES)`, 8 lines), is the one the report shows
    as a list.
  - *The example* (12-23 run, report v3, 1,270 characters, under today's
    `DECISIONS_CHARS = 1300`, about 200 words at D-16's 6.5 characters a
    word), splitting on its own topics with no word changed into 8 items of
    15–45 words: the nights pinned to the recommended split; the finish
    time a hard limit for the whole day; the 19 km/h average and the
    shortened buffers; castle stops as looks from outside; the climb rule
    as chosen; lunch on days 1 and 3 as positions, the day 3 meal at its
    earlier length; lunch on day 2 at Podzamcze and the shop stop after it;
    the Okiennik read as the rock named, Lewiatan the planner's choice.
  - *Options weighed.* (1) `decisions` a list of strings, as `left_out`:
    code lays it out as a list in every view; a stored document's shape
    changes (minor version). (2) A skill line asking for a `- ` list: no
    code, and rests on the agent following one more line, where both runs
    ignored the option already stated. (3) Leave it. A list alone fixes the
    layout, not the split: a string, or a one-item list, holds the block as
    one item. A cap of 200 words an item would still take the example
    whole, being today's whole-section cap.
  - *Decided (owner):* option 1, an item suggested at about 60 words
    (≈390 characters, in the schema's description and example and the
    skill's line) and refused over 100 words (650 characters), so the
    example cannot stand as one item: a refused item is sent again split,
    never cut (D-16). *Recommended, to confirm at design:* at most 10
    items, so the section keeps a total as `left_out` does; a prose file
    written before reads a string `decisions` as one item, not refused,
    so replays and recorded runs still render.
  - *What it touches* (grep for `decisions` over `src/`, `scripts/`,
    `tests/helpers/`, the skill, docs/trip-planning/, 2026-12-23):
    `models/report.py` (`ReportProse.decisions`, `capped_text(DECISIONS_CHARS)`),
    `constants/result.py` (`DECISIONS_CHARS`), `cli/deliverables.py`
    (`_read_prose`: `decisions` made plain as text, to be made plain per
    line as `left_out`; the response's `prose.written`),
    `report/document.py` (`prose(text.decisions)`, to lay out a list),
    `scripts/testing/planner_trial.py` (`PROSE_SECTIONS`, a
    `report_prose` judge's sections and caps), the skill's step 9 and
    `schema --model report-prose --example`, D-16's caps (*Why*: «the why
    160–415 words»). `intro` and `judgement` are single blocks too and are
    not part of this item.
  - *Done when* (to set at design): L0, the example refused as one item
    and accepted as its 8; an old string read as one item. L1, a dry-run
    case carrying a list through `save-report` to the MD, the rider page
    and the graders. The agent's split is seen in the next driven run.


- **`query-request`: a request's stop lines and locks with their ids.**
  `query-request [--version N]` would return the newest request record, each
  line as `{line, candidate_id, field, day}`, with `--field` over it, read
  alone and never re-checked (docs/development/adding-a-tool.md). On 12-23
  the planner read `request-record-v7/v10/v11/v12.json` with python four
  times and called `resolve-stops` with a made-up reading to list the ids;
  11a's closing smoke run read `request-record-v6.json` once for `day_terms`.
  11a pointed the planner at `save-request`'s `stop_lines` instead. A new
  command, not a fix (owner, 2026-12-23).
- **The requests' contact, set by the user.** `constants/network.CONTACT`
  is the project's planner address, fixed in code, and `USER_AGENT` sends
  it to Overpass (`overpass.py`) and to every page `prefetch.fetch` reads
  (Wikipedia's among them, where a User-Agent without a contact is
  throttled, D-11, D-80). To build at V1's pre-release cleanup: the contact
  read from an environment variable alone, the planner address removed from
  the code; unset, the User-Agent carries no contact, so a user of the
  package never sends the planner address. The owner's own development
  environment sets it. README names the variable and why to set it: without
  a contact Wikimedia counts the client as unidentified (10 requests a
  minute). Its decision (D-11 or D-80) says so. The owner (2026-12-23): «use
  planner email conditionally, when V1 pre release cleanup happens make it
  contact email in readme and set via env to OSM and Wiki requests»; «when
  it's unset is unset, so if someone uses this package doesn't use my
  planner email. Then my local dev env get this set».
- **Two closing checks for this slice's driven run.** 11a closed on a smoke
  run whose rider left food to the planner and stated no wish the plan
  could hold only as an assumption, so two of its checks are left here: the
  meal's place is the rider's pick before its services research (met in the
  12-23 driven run), and the report's *Decisions and trade-offs* names each
  wish held only as an assumption as not served (SKILL.md step 9; slice 11
  checked it offline only).
- **A worker result checked against another day's plan.** In 11a's closing
  smoke run (`20261223T170138Z-multi-day-short`, now the scenario
  `multi-day-short`) two day 1 sights plans were in flight; the second's
  brief replaced the first's (MD-3), so the first result was refused
  `worker_brief_mismatch`. The planner saved a python copy with `brief`
  null, which is checked against the run's newest plan
  (`cli/worker_results._read_review_inputs`), day 2's: its claims dated 6
  June, not 5, its retrievals counted twice, nothing said. A second copy
  named brief v2. To design: a result with no brief refused or warned where
  the newest plan is another day's or topic's; and a way for a result whose
  brief a later plan replaced to be saved. Kin: *a repair changes only what
  its refusal named* (12-11), dropped at 11a's triage as not seen since.
- **`validate-plan --field checks_passed` refused.** The short view adds
  `checks_passed` (`cli/short._failing_checks`); `--field` reads the full
  data, which lacks it, so a key the response shows is refused
  `field_unknown` (the same run, seq 84; one retry).
- **The planner read package source.** The same run read
  `src/gpx_to_trip/worker/review.py` and `request/review.py` (after the
  brief refusal, and to write an amendment) and `docs/vision.md`. A planning
  run reads commands' responses: find what answer it lacked there.
- **`schema --help` gives no example path.** Three `schema --field` tries
  into `$defs` failed before one resolved (the same run);
  `cli/parsing.FIELD_EXAMPLES` holds `propose-stages` and `query-stages`
  only.

### From slice 12a

What 12a's register triage finds that changes behaviour, added at its close.
