# SELF-REVIEW CHECKLIST

Run this before reporting a change as done. AGENTS.md states the rules; this is
the pass that catches where they were missed.

- [ ] `uv run pytest` passes and `uv run ruff check .` is clean — actually run,
      not assumed.
- [ ] Tests added or updated for the changed behavior, with no assertion
      weakened to make a check pass.
- [ ] New dependencies declared in pyproject.toml.
- [ ] Unknowns reported as unknown; no value defaulted to zero, no figure,
      time, or source invented.
- [ ] The response envelope still holds: a `Result`, with `status` and
      `exit_code` derived from the issues rather than passed in.
- [ ] Module dependency direction intact (docs/development.md § The package);
      nothing in the package calls a model or depends on a harness.
- [ ] Documentation still describes what the code does, and a settled question
      is recorded in docs/specification.md.
- [ ] A rule is stated at one layer and cited from the others, not restated
      (docs/development.md § The documentation layers). A new acceptance
      criterion is a step's *Done when*, not prose somewhere downstream.
- [ ] Report what was run, what it returned, and what is left unverified.
