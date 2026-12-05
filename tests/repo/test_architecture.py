"""The package's import rules, asserted rather than described.

docs/development/architecture.md § The package lists today's edges; this file holds the
rules those edges follow, each for a reason the edge list cannot state, and
holds the table's order to the graph. A new import that keeps to them needs no
change here, unless it reaches down the table, which then is reordered. One that breaks one is a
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


def _name(path: Path) -> str:
    """The module's dotted name inside the package: ``geo``, ``cli.support``, ``cli``."""
    parts = path.relative_to(PACKAGE).with_suffix("").parts
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts) or "__init__"


def _imports(path: Path) -> tuple[set[str], set[str]]:
    """The dotted package names and the top-level external modules ``path`` imports.

    A name may be a module or something a module defines; ``_graph`` keeps the
    longest prefix that is a module.
    """
    relative = path.relative_to(PACKAGE).with_suffix("").parts
    package = list(relative[:-1])
    internal: set[str] = set()
    external: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top, _, rest = alias.name.partition(".")
                if top == NAME:
                    internal.add(rest)
                else:
                    external.add(top)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base, module = package[: len(package) - (node.level - 1)], node.module
            elif node.module and node.module.partition(".")[0] == NAME:
                base, module = [], node.module.partition(".")[2] or None
            else:
                if node.module:
                    external.add(node.module.partition(".")[0])
                continue
            target = [*base, *module.split(".")] if module else base
            internal.update(".".join([*target, alias.name]) for alias in node.names)
    return internal, external


def _module_of(name: str, modules: set[str]) -> str | None:
    parts = name.split(".")
    for end in range(len(parts), 0, -1):
        if (candidate := ".".join(parts[:end])) in modules:
            return candidate
    return None


PATHS = {_name(path): path for path in sorted(PACKAGE.rglob("*.py"))}


def _graph() -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    raw: dict[str, set[str]] = {}
    external: dict[str, set[str]] = {}
    for name, path in PATHS.items():
        raw[name], external[name] = _imports(path)
    modules = set(raw)
    graph = {
        module: {
            found for name in names if (found := _module_of(name, modules)) not in (None, module)
        }
        for module, names in raw.items()
    }
    return graph, external


GRAPH, EXTERNAL = _graph()
CLI = {module for module in GRAPH if module == "cli" or module.startswith("cli.")}
GROUPS = CLI - {"cli", "cli.app", "cli.support", "cli.prefetching"}
CORE = set(GRAPH) - CLI


def test_the_graph_is_read():
    """The parser sees the package, so an empty graph cannot pass the rest."""
    assert {"geo", "models", "runs", "cli.app", "cli.support"} <= set(GRAPH)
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
    """A group imports `cli.support` and the core, never another group, `cli` or `cli.app`; only `cli` re-exports `main`."""
    assert GRAPH["cli.support"] <= CORE
    # The prefetch as the run records it: shared by the two commands that go
    # online for it, and imported by no other group (D-80).
    assert GRAPH["cli.prefetching"] <= CORE | {"cli.support"}
    importers = {module for module, deps in GRAPH.items() if "cli.prefetching" in deps}
    assert importers == {"cli.prefetch", "cli.research_plan"}
    for group in GROUPS:
        assert not GRAPH[group] & (GROUPS | {"cli", "cli.app"}), group
    importers_of_app = {module for module, deps in GRAPH.items() if "cli.app" in deps} - {"cli"}
    assert not importers_of_app


def test_only_overpass_and_prefetch_touch_the_network():
    """The rest of the package, and the test suite, run without a connection.

    Two network modules, each fetching what OpenStreetMap holds -- discovery's
    queries, and the prefetch's fetch of a place's own tagged references (D-80) --
    each imported by one command group and neither through the other.
    """
    users = {module for module, deps in EXTERNAL.items() if deps & NETWORK}
    # ``prefetch_geosearch`` builds and reads the search, ``prefetch_page`` resolves
    # links and ``prefetch_pace`` reads a URL's host (``urllib.parse``): none opens
    # a connection, which only ``overpass`` and ``prefetch`` do (``urllib.request``).
    assert users == {
        "overpass",
        "prefetch",
        "prefetch_geosearch",
        "prefetch_pace",
        "prefetch_page",
        "recorded",
    }
    opening = {m for m in PATHS if "urllib.request" in _network_imports(PATHS[m])}
    assert opening == {"overpass", "prefetch"}
    # The replay of recorded responses raises a server's errors and opens no
    # connection (D-100): ``urllib.error`` is the one network name it imports.
    assert _network_imports(PATHS["recorded"]) == {"urllib.error"}
    importers = {module for module, deps in GRAPH.items() if "overpass" in deps}
    assert importers <= {"cli.places", "overpass_cache"}
    importers = {module for module, deps in GRAPH.items() if "prefetch" in deps}
    assert importers <= {"cli.prefetch", "cli.prefetching", "prefetch_records"}
    importers = {module for module, deps in GRAPH.items() if "prefetch_geosearch" in deps}
    assert importers <= {"cli.prefetching", "prefetch", "prefetch_records"}


def _network_imports(path: Path) -> set[str]:
    """The dotted names of the network modules ``path`` imports."""
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names if a.name.partition(".")[0] in NETWORK}
        elif (
            isinstance(node, ast.ImportFrom)
            and not node.level
            and node.module
            and node.module.partition(".")[0] in NETWORK
        ):
            names.add(node.module)
    return names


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
    the directory: it assigns the numbers the rows record. ``local_facts_store``
    lists the package's own store of local facts, no run's (D-101).
    """
    listing = {
        module: calls
        for module in CORE - {"runs", "local_facts_store"}
        if (calls := _listings(PATHS[module]))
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
FILE_MODULES = {"runs", "gpx_io", "overpass_cache", "recorded", "local_facts_store"}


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
    writes a track, ``overpass_cache`` keeps the cache, ``recorded`` reads a
    test's recordings (D-100), and ``local_facts_store`` reads the package's store of
    local facts (D-101). A core module that
    opened a document itself would also decide which one it reads, which is the
    run's to resolve (D-43).
    """
    touching = {
        module: calls for module in CORE - FILE_MODULES if (calls := _file_calls(PATHS[module]))
    }
    assert not touching


def test_the_models_submodules_run_one_way():
    """``models.base`` imports no sibling, and no submodule imports the package.

    The package re-exports every submodule, so a submodule importing it would
    be a cycle through ``models``; ``test_no_import_cycle`` holds the rest.
    """
    submodules = {module for module in GRAPH if module.startswith("models.")}
    assert "models.base" in submodules
    assert not GRAPH["models.base"] & submodules
    assert not {module for module in submodules if "models" in GRAPH[module]}


ARCHITECTURE = REPO_ROOT / "docs" / "development" / "architecture.md"


def _row(module: str) -> str:
    """The table row a module is listed under: a submodule under its package, a group under ``cli.<group>``."""
    if module.startswith("models."):
        return "models"
    if module in GROUPS:
        return "cli.<group>"
    return module


def test_the_package_table_lists_each_module_below_what_it_imports():
    """The table in architecture.md § The package is an order of the import graph, and complete.

    The document says each module depends only on those above it; this holds
    it, so an import that reaches down the table is a reordering of the table.
    """
    text = ARCHITECTURE.read_text(encoding="utf-8")
    section = text.split("## The package", 1)[1].split("\n## ", 1)[0]
    rows = [line.split("`")[1] for line in section.splitlines() if line.startswith("| `")]
    position = {row: index for index, row in enumerate(rows)}
    listed = {_row(module) for module in GRAPH} - {"cli", "__init__"}
    assert listed == set(position), listed ^ set(position)
    upward = sorted(
        f"{module} -> {dependency}"
        for module in GRAPH
        if _row(module) in position
        for dependency in GRAPH[module]
        if _row(dependency) in position
        and _row(dependency) != _row(module)
        and position[_row(dependency)] > position[_row(module)]
    )
    assert not upward
