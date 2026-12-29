# Source records

The shared data contract for a source: what a record holds and how its fields
are used. Read by the coordinator (procedure §3, §5, §9) and by every research
worker (docs/trip-planning/research-worker.md), so it is stated here once and
cited from both.

Record, where applicable:

- Stable source identifier.
- Title and publisher or provider.
- URL or dataset/service reference.
- Retrieval time.
- Applicable date or period.
- Claim or planning role.
- Status: used, conflicting, superseded, or inconclusive.
- Tier: official, crowd_sourced, editorial, or derived.
- The original a derived record restates.
- Limitations and verification gaps.

Record every source consulted, not only those supporting the final selection.
Do not invent facts, sources, citations, or verification results.

## How the fields are meant to be used

One record per retrieval, not per claim. `claim` says what planning role that
retrieval served; which day or stop rests on it is the `source_ids` list on
that stop or overnight area. Splitting one page into a record per claim
inflates the register and makes independent sources impossible to count.
The report groups the records: a row per distinct source (its address and
title) that a place in the plan rests on, with each time the run read it,
and every other record counted by where it was read and by tier.

`status` and `tier` answer different questions, and conflating them loses both.
`status` is what this plan did with the source: a superseded record is still an
official one, and only a `used` one verifies a claim (D-29). `tier` is what kind of source it is: the operator's or
authority's own publication (official), a crowd-sourced dataset such as
OpenStreetMap (crowd_sourced), a publication reporting on it (editorial), or a
restatement of another source (derived). A tool that knows its own tier sets
it — every record from §3 is crowd_sourced by construction. A tier nobody
established stays unknown; it is not inferred from a domain name.

A derived record names the original it restates. This is the rule that makes
"multiple summaries of one original source are not independent confirmation"
checkable rather than merely stated: without the link, three restatements of
one trip report look like three sources agreeing.

Neither field is a credibility score, and no record carries one. A report
states the tier beside the claim and lets the reader weigh it; a number would
be invented confidence, which is the failure this register exists to prevent.

`retrieved_at` is when we looked; the period the information applies to is
`applies_to`. A fact whose validity period could not be established leaves
`applies_to` empty rather than borrowing the retrieval date.

A search that found nothing is not a source. It belongs in the worker result's
failed research, where it stays distinguishable from a source that was found
and said nothing useful.

A retrieval timestamp does not prove freshness. Multiple summaries of one
original source are not independent confirmation. Disclose when an original
source could not be inspected.

“Nothing suitable was found” does not mean “nothing exists.”
