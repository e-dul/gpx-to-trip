# Prototype: the variant choice as a graph

An exploration, kept on the branch `prototypes_v2` and never merged, of how
the planning procedure could run without a model choosing each command. It runs the steps around choosing the nights over
a recorded run, five times over the same nodes (`nodes.py`):

| `--runner` | File | What it is |
|---|---|---|
| `loop` | `loop_runner.py` | a plain Python loop; the position is read from the run's documents |
| `graph` | `graph_runner.py` | LangGraph's graph API |
| `functional` | `functional_runner.py` | LangGraph's Functional API over `procedure.py` |
| `dbos` | `dbos_runner.py` | one long DBOS workflow over `procedure.py`, waiting for the rider |
| `dbos-turns` | `dbos_turns.py` | one short DBOS workflow per rider turn, around the loop |

`parallel.py` runs three paid calls at once on each engine and counts what a
crash makes it pay again. `research.py` does the same for research workers of
many turns, on Pydantic AI and LangChain. What they showed is docs/plan/slice-14.md, § Built,
task 2.

**Its way of calling the package is the wrong one, on purpose.** Each node runs
a command line in-process and reads the printed JSON back, because no command
has a typed entry yet. Do not copy it: a real graph calls typed functions.

One node is a model's: it maps the rider's free text to the nights it chooses,
or escalates (`mapper.py`); code checks its answer and writes the documents.
`deciders.py` holds the ways to ask one: the Agent SDK, Pydantic AI and
LangChain, and a model on this computer through Ollama by either library
(`--decider ollama` or `langchain-ollama`, with `--model qwen3.5:4b` and
Ollama's server running).

Nothing here is part of the package. The environment is its own, and no
request is sent. A model is called by `model_spike.py --live` alone, which
needs the owner's go; the tests use a stand-in.

```bash
cd prototypes/graph
uv sync
uv run pytest
uv run python spike.py start    --runner graph --scenario multi-day-alt --work work/a
uv run python spike.py answer 0 --runner graph --scenario multi-day-alt --work work/a
uv run python spike.py compare  --scenario multi-day-alt --work work/a
```

`model_spike.py --prompts DIR` writes what the model would be sent. `--work`
takes a new folder per run. `spike.py --help` lists the rest;
`work/a/trace.jsonl` holds one line per node run. The tests take about two
minutes on 16 threads and leave the DBOS runners out: `-k dbos` runs those.
