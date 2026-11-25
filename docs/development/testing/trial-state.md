# Testing: a trial starts from declared state

How a trial declares its state and controls its dependencies. A section of the
[testing approach](index.md), cited by its number.

## 5. A trial starts from declared state

```text
fresh workspace and session
    → fixed request, track and evidence
    → controlled dependencies
    → execution
    → checks against the final state and artifacts
    → the trace kept
```

What a trial controls:

- the files, the run state, the conversation history and the memory;
- the external evidence, as recorded responses, and the cache switched off;
- the date, the time zone, the configuration and the budgets;
- network access, and what happens on a fixture miss.

**The fixture is recorded transport, not the cache** (owner, 2026-11-22). It is
served in place of HTTP, below the cache, so retry, confirmation and parsing
run; it does not expire and can hold a failure, which the cache by design
cannot (D-20). A miss is an error: never a fallback to the live service, never
"nothing found", since it is a hole in the fixture and not evidence about the
route. It is `GPX_TO_TRIP_RECORDINGS` (D-100): a miss is `recording_missing`.

A test never writes into a shared fixture. A fresh temporary directory (pytest's
`tmp_path`) is enough isolation for the file system; containers are not needed.
Isolation removes the environment's variation. It does not make a model
deterministic, but it does tell the model's own variance apart from effects of
shared state.

The date matters as much as the files. `example/single-day-tests/scenario-1.json`,
deleted on 2026-11-25, carried a hand-written instruction to reset a stale
`start_date` before replay, and named `evaluate-day`, a command removed in
0.2.0. A scenario kept as prose and not run goes stale this way, and nothing
fails when it does; a scenario in `tests/fixtures/scenarios/` runs on every
change, and every request in it gives its date absolutely.
