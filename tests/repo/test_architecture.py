"""The package's import rules, asserted rather than described.

docs/development/architecture.md § The package lists today's edges; this file holds the
rules those edges follow, each for a reason the edge list cannot state. A new
import that keeps to them needs no change here. One that breaks one is a
design change, and is argued in a `D-` entry before the rule is edited.
"""

from __future__ import annotations

import ast
from pathlib import Path

from helpers.paths import REPO_ROOT

PACKAGE = REPO_ROOT / "src" / "gpx_to_trip"
NAME = "gpx_to_trip"

NETWORK = {"urllib", "http", "socket", "ssl", "requests", "httpx", "aiohttp", "urllib3"}
MODEL_OR_HARNESS = {"anthropic", "claude_agent_sdk", "claude_code_sdk", "openai", "langchain"}


def _imports(path: Path) -> tuple[set[str], set[str]]:
    """The package modules and the top-level external modules ``path`` imports."""
    internal: set[str] = set()
    external: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top, _, rest = alias.name.partition(".")
                if top == NAME:
                    internal.add(rest.partition(".")[0] or "__init__")
                else:
                    external.add(top)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                if node.module:
                    internal.add(node.module.partition(".")[0])
                else:
                    internal.update(alias.name for alias in node.names)
            elif node.module:
                top, _, rest = node.module.partition(".")
                if top != NAME:
                    external.add(top)
                elif rest:
                    internal.add(rest.partition(".")[0])
                else:
                    # `from gpx_to_trip import places` names the module in the alias.
                    internal.update(alias.name for alias in node.names)
    return internal, external


def _graph() -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    internal: dict[str, set[str]] = {}
    external: dict[str, set[str]] = {}
    for path in sorted(PACKAGE.glob("*.py")):
        internal[path.stem], external[path.stem] = _imports(path)
    modules = set(internal)
    return {module: deps & modules for module, deps in internal.items()}, external


GRAPH, EXTERNAL = _graph()
GROUPS = {module for module in GRAPH if module.startswith("cli_") and module != "cli_support"}
CORE = {module for module in GRAPH if not module.startswith("cli")}


def test_the_graph_is_read():
    """The parser sees the package, so an empty graph cannot pass the rest."""
    assert {"geo", "models", "runs", "cli", "cli_support"} <= set(GRAPH)
    assert GROUPS
    assert "geo" in GRAPH["survey"]


def test_no_import_cycle():
    """Each module depends only on those below it (docs/development/architecture.md § The package)."""
    state: dict[str, str] = {}

    def visit(module: str, trail: list[str]) -> None:
        state[module] = "open"
        for dependency in sorted(GRAPH[module]):
            if state.get(dependency) == "open":
                cycle = trail[trail.index(dependency) :] + [dependency]
                raise AssertionError(f"import cycle: {' -> '.join(cycle)}")
            if dependency not in state:
                visit(dependency, trail + [dependency])
        state[module] = "done"

    for module in sorted(GRAPH):
        if module not in state:
            visit(module, [module])


def test_the_deterministic_layer_does_not_import_the_cli():
    """The core runs without the command line (docs/specification/index.md § 4.1)."""
    leaks = {module: GRAPH[module] - CORE for module in CORE if GRAPH[module] - CORE}
    assert not leaks


def test_the_cli_is_a_layer_and_not_a_level():
    """A group imports `cli_support` and the core, never another group or `cli`."""
    assert GRAPH["cli_support"] <= CORE
    for group in GROUPS:
        assert not GRAPH[group] & (GROUPS | {"cli"}), group
    importers_of_cli = {module for module, deps in GRAPH.items() if "cli" in deps}
    assert not importers_of_cli


def test_only_overpass_and_prefetch_touch_the_network():
    """The rest of the package, and the test suite, run without a connection.

    Two network modules, each fetching what OpenStreetMap holds -- discovery's
    queries, and the prefetch's fetch of a place's own tagged references (D-80) --
    each imported by one command group and neither through the other.
    """
    users = {module for module, deps in EXTERNAL.items() if deps & NETWORK}
    assert users == {"overpass", "prefetch"}
    importers = {module for module, deps in GRAPH.items() if "overpass" in deps}
    assert importers <= {"cli_places", "overpass_cache"}
    importers = {module for module, deps in GRAPH.items() if "prefetch" in deps}
    assert importers <= {"cli_research"}


def test_geo_stands_alone():
    """The arithmetic stays cross-checkable against an independent implementation."""
    assert not GRAPH["geo"]
    assert not EXTERNAL["geo"] & {"gpxpy", "pydantic"}


def test_nothing_in_the_package_calls_a_model_or_depends_on_a_harness():
    """AGENTS.md § Code boundaries: core logic is usable without an LLM."""
    users = {module: deps & MODEL_OR_HARNESS for module, deps in EXTERNAL.items()}
    assert not {module: deps for module, deps in users.items() if deps}


LISTINGS = {"glob", "rglob", "iterdir", "listdir", "scandir", "walk"}


def _listings(path: Path) -> set[str]:
    """The directory-listing calls ``path`` makes, by method or function name."""
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call):
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
            if name in LISTINGS:
                found.add(name)
    return found


def test_only_runs_lists_a_run_directory():
    """A core module finds a run's documents through its manifest rows, not a glob (D-22).

    A second *newest* beside ``Run.latest_document`` is how an agent's draft in
    ``workers/`` was once counted as a research plan. ``runs`` alone may list
    the directory: it assigns the numbers the rows record.
    """
    listing = {
        module: calls
        for module in CORE - {"runs"}
        if (calls := _listings(PACKAGE / f"{module}.py"))
    }
    assert not listing


FILE_IO = {
    "open",
    "read_text",
    "write_text",
    "read_bytes",
    "write_bytes",
    "unlink",
    "mkdir",
    "rename",
    "touch",
    "rmdir",
    "rmtree",
    "copy",
    "copyfile",
    "copy2",
    "copytree",
    "move",
}
FILE_MODULES = {"runs", "gpx_io", "overpass_cache"}


def _file_calls(path: Path) -> set[str]:
    """The file-reading and file-writing calls ``path`` makes, by method or function name."""
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call):
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
            if name in FILE_IO:
                found.add(name)
    return found


def test_only_runs_gpx_io_and_the_cache_read_or_write_files():
    """The core computes on what it is handed; the command line reads the documents.

    ``runs`` names, writes and records a run's documents, ``gpx_io`` reads and
    writes a track, and ``overpass_cache`` keeps the cache. A core module that
    opened a document itself would also decide which one it reads, which is the
    run's to resolve (D-43).
    """
    touching = {
        module: calls
        for module in CORE - FILE_MODULES
        if (calls := _file_calls(PACKAGE / f"{module}.py"))
    }
    assert not touching
