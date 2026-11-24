# Testing: fixtures and their maintenance

What a fixture holds, and how it changes. A section of the [testing
approach](index.md), cited by its number.

## 8. Fixtures and their maintenance

Four things are kept apart, so that each changes on its own:

- the inputs and the initial state;
- the frozen external evidence;
- the expected properties and the grading rules;
- the trial's metadata: model, instruction revision, `tool_version`,
  configuration.

Separate a change of representation from a change of meaning:

| Change | Treatment |
|---|---|
| A field renamed, or a unit converted | Mechanical |
| A new field whose value can be derived | Derived and validated |
| Missing information that needs judgement | Reviewed by hand; no value is invented |
| Updated external evidence | A reviewed revision of the evidence snapshot |
| A changed requirement | A reviewed change to the expectation |
| A different model output | Not, by itself, a reason to change an expectation |

Versioned JSON, git and schema validation are enough for a file-based project.
A migration framework is not
([Alembic cookbook](https://alembic.sqlalchemy.org/en/latest/cookbook.html)
separates schema migration from data work). D-48 holds for runs: no run is
migrated. An L1 fixture is a script from a run's saved revisions plus the raw
responses, edited by hand when an input's shape changes (owner, 2026-11-22),
and scrubbed of personal data, contact addresses included, before a commit.

A routine test never rewrites a fixture or an expected result. A fixture kept
to test an old format stays unchanged. Refreshing evidence, migrating a fixture
and updating an expectation are separate reviewed changes, never one commit.
