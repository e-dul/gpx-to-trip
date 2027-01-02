"""The package's import rules, asserted rather than described.

docs/development/architecture.md § The package lists today's edges; this file holds the
rules those edges follow, each for a reason the edge list cannot state, and
holds the table's order to the graph. A new import that keeps to them needs no
change here, unless it reaches down the table, which then is reordered. One that breaks one is a
design change, and is argued in a `D-` entry before the rule is edited.

The layer rules (D-102) are the second half. None has a list of exceptions: a
migration that needs one for a while is tracked in its slice.
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

from helpers.paths import REPO_ROOT

PACKAGE = REPO_ROOT / "src" / "gpx_to_trip"
NAME = "gpx_to_trip"

NETWORK = {"urllib", "http", "socket", "ssl", "requests", "httpx", "aiohttp", "urllib3"}
MODEL_OR_HARNESS = {"anthropic", "claude_agent_sdk", "claude_code_sdk", "openai", "langchain"}


def _name(path: Path) -> str:
    """The module's dotted name inside the package: ``utils.geo``, ``cli.support``, ``cli``."""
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
GROUPS = CLI - {"cli", "cli.app", "cli.parsing", "cli.short", "cli.support", "cli.prefetching"}
STEPS = {module for module in GRAPH if module.partition(".")[0] == "steps"}
CORE = set(GRAPH) - CLI - STEPS


def test_the_graph_is_read():
    """The parser sees the package, so an empty graph cannot pass the rest."""
    assert {"utils.geo", "models", "runs", "cli.app", "cli.support"} <= set(GRAPH)
    assert GROUPS
    assert "utils.geo" in GRAPH["survey"]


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


def test_a_step_runs_without_the_command_line():
    """A step parses nothing and prints nothing, so any caller can run it (D-102).

    What the steps share is ``steps.reading``; otherwise only ``steps.change``,
    which runs the others in order (D-122), imports another, and none imports it.
    """
    assert {"steps.reading", "steps.request", "steps.stops", "steps.stages"} <= STEPS
    for module in STEPS:
        assert not GRAPH[module] & CLI, module
        assert "argparse" not in EXTERNAL[module], module
        if module != "steps.change":
            assert not GRAPH[module] & (STEPS - {"steps.reading"}), module
        calls = {
            node.func.id
            for node in ast.walk(_tree(PATHS[module]))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }
        assert "print" not in calls, module


def test_the_cli_is_a_layer_and_not_a_level():
    """A group imports `cli.parsing`, `cli.support`, the steps and the core, never another group, `cli` or `cli.app`; only `cli` re-exports `main`."""
    assert GRAPH["cli.parsing"] <= CORE
    assert GRAPH["cli.support"] <= CORE | STEPS
    # The short view is applied where --field is, by cli.app alone.
    assert not GRAPH["cli.short"] & CLI
    assert {module for module, deps in GRAPH.items() if "cli.short" in deps} == {"cli.app"}
    # The prefetch as the run records it: shared by the two commands that go
    # online for it, and imported by no other group (D-80).
    assert GRAPH["cli.prefetching"] <= CORE | STEPS | {"cli.parsing", "cli.support"}
    importers = {module for module, deps in GRAPH.items() if "cli.prefetching" in deps}
    assert importers == {"cli.prefetch", "cli.research_plan"}
    for group in GROUPS:
        assert not GRAPH[group] & (GROUPS | {"cli", "cli.app"}), group
    importers_of_app = {module for module, deps in GRAPH.items() if "cli.app" in deps} - {"cli"}
    assert not importers_of_app


def test_only_overpass_and_prefetch_touch_the_network():
    """The rest of the package, and the test suite, run without a connection.

    Two network modules: discovery's queries, and the prefetch's fetch of a
    place's own tagged references (D-80). Each is imported by one command group,
    and both by the lookup of a place the rider named (D-123); neither through
    the other.
    """
    users = {module for module, deps in EXTERNAL.items() if deps & NETWORK}
    # ``lookup`` and ``prefetch.geosearch`` build and read a search, ``prefetch.page`` resolves
    # links and ``prefetch.pace`` reads a URL's host (``urllib.parse``): none opens
    # a connection, which only ``overpass`` and ``prefetch.fetch`` do (``urllib.request``).
    assert users == {
        "lookup",
        "overpass",
        "prefetch.fetch",
        "prefetch.geosearch",
        "prefetch.pace",
        "prefetch.page",
        "recorded",
    }
    opening = {m for m in PATHS if "urllib.request" in _network_imports(PATHS[m])}
    assert opening == {"overpass", "prefetch.fetch"}
    # The replay of recorded responses raises a server's errors and opens no
    # connection (D-100): ``urllib.error`` is the one network name it imports.
    assert _network_imports(PATHS["recorded"]) == {"urllib.error"}
    importers = {module for module, deps in GRAPH.items() if "overpass" in deps}
    assert importers <= {"cli.look_up", "cli.places", "response_cache"}
    importers = {module for module, deps in GRAPH.items() if "prefetch.fetch" in deps}
    assert importers <= {"cli.look_up", "cli.prefetch", "cli.prefetching", "prefetch.records"}
    importers = {module for module, deps in GRAPH.items() if "prefetch.geosearch" in deps}
    assert importers <= {"cli.prefetching", "prefetch.fetch", "prefetch.records"}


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
    assert not GRAPH["utils.geo"]
    assert not EXTERNAL["utils.geo"] & {"gpxpy", "pydantic"}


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
FILE_MODULES = {
    "runs",
    "gpx_io",
    "response_cache",
    "recorded",
    "local_facts_store",
    "shared_pace",
}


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
    """The core computes on what it is handed; a step or the command line reads the documents.

    ``runs`` names, writes and records a run's documents, ``gpx_io`` reads and
    writes a track, ``response_cache`` keeps the cache, ``recorded`` reads a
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
LAYERS_ONE_ROW = ("constants", "utils", "models", "types")


def _row(module: str) -> str:
    """The table row a module is listed under: a submodule under its package, a group under ``cli.<group>``."""
    if (package := module.partition(".")[0]) in LAYERS_ONE_ROW:
        return package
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
    listed = {_row(module) for module in GRAPH} - {"cli", "steps", "__init__"} - FAMILIES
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


# The layers (D-102), lowest first: a module imports its own or one before it.
LAYERS = ("constants", "utils", "models", "types", "core", "steps", "cli")
SUBPACKAGES = set(LAYERS) - {"core"}
# The core's families of three or more modules, each a subpackage of the core.
FAMILIES = {
    "checks",
    "day",
    "dev",
    "prefetch",
    "ranking",
    "report",
    "request",
    "research",
    "resolve",
    "stage",
    "stops",
    "worker",
}
EXTERNAL_ALLOWED = {
    "constants": set(sys.stdlib_module_names),
    "utils": set(sys.stdlib_module_names),
    "models": set(sys.stdlib_module_names) | {"pydantic"},
    "types": set(sys.stdlib_module_names),
}
DOCSTRING_ONLY = ("constants", "utils", "types")
# The names a package ``__init__`` may hand out.
FROM_INIT = {f"{NAME}.__version__", f"{NAME}.cli.main", f"{NAME}.models.MODELS"}
DOTTED = {f"{NAME}.{module}" for module in PATHS if module != "__init__"} | {NAME}
PACKAGES = {NAME} | {f"{NAME}.{m}" for m, path in PATHS.items() if path.name == "__init__.py"}


def _layer(module: str) -> str:
    """The module's first path segment where that names a layer, else ``core``."""
    first = module.partition(".")[0]
    return first if first in SUBPACKAGES else "core"


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _check(rule: str, found: set[str]) -> None:
    assert not found, "\n".join([f"{rule}: {len(found)} found", *sorted(found)])


def test_every_module_has_a_layer():
    """A new subpackage is a new layer or a named family of the core, not one silently."""
    folders = {path.relative_to(PACKAGE).parts[0] for path in PACKAGE.rglob("*/**/*.py")}
    assert {"cli", "models"} <= folders == SUBPACKAGES | FAMILIES
    assert not GRAPH["__init__"]


def test_a_module_imports_its_own_layer_or_one_below():
    _check(
        "order",
        {
            f"{module} -> {dependency}"
            for module, dependencies in GRAPH.items()
            if module != "__init__"
            for dependency in dependencies
            if LAYERS.index(_layer(dependency)) > LAYERS.index(_layer(module))
        },
    )


def test_the_lower_layers_import_few_external_modules():
    _check(
        "external",
        {
            f"{module} -> {name}"
            for module, names in EXTERNAL.items()
            if (allowed := EXTERNAL_ALLOWED.get(_layer(module))) is not None
            for name in names - allowed
        },
    )


def test_no_import_in_the_package_is_relative():
    relative = [
        f"{module}:{node.lineno}"
        for module, path in PATHS.items()
        for node in ast.walk(_tree(path))
        if isinstance(node, ast.ImportFrom) and node.level
    ]
    assert not relative


def _through_an_init(path: Path) -> set[str]:
    """The package ``__init__``s ``path`` takes a name through, other than ``FROM_INIT``'s."""
    tree = _tree(path)
    taken: set[tuple[str, str]] = set()
    bound: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module in PACKAGES:
            for alias in node.names:
                taken.add((node.module, alias.name))
                bound[alias.asname or alias.name] = f"{node.module}.{alias.name}"
        elif isinstance(node, ast.Import):
            bound.update({a.asname: a.name for a in node.names if a.asname})
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and (package := bound.get(node.value.id)) in PACKAGES
            and not node.attr.startswith("__")
        ):
            taken.add((package, node.attr))
    return {package for package, name in taken if f"{package}.{name}" not in DOTTED | FROM_INIT}


def test_no_name_is_imported_through_a_package_init():
    """A path names the module that holds the name; tests and scripts too."""
    _check(
        "facade",
        {
            f"{path.relative_to(REPO_ROOT).as_posix()}: {package}"
            for tree in ("src", "tests", "tools", "scripts")
            for path in (REPO_ROOT / tree).rglob("*.py")
            for package in _through_an_init(path)
        },
    )


# The one name taken from a module that only imports it: the replay harness also
# runs an earlier commit's package, where ``recorded`` is what holds it (D-102).
INDIRECT_ALLOWED = {
    "tools/src/gpx_to_trip_tools/replay_scenario.py: gpx_to_trip.recorded.ENVIRONMENT"
}


def _reexports(path: Path) -> set[str]:
    """The names ``path`` binds by importing them from the package, submodules apart."""
    return {
        alias.asname or alias.name
        for node in _tree(path).body
        if isinstance(node, ast.ImportFrom) and (node.module or "").partition(".")[0] == NAME
        for alias in node.names
        if f"{node.module}.{alias.name}" not in DOTTED
    }


REEXPORTS = {
    f"{NAME}.{module}": _reexports(path)
    for module, path in PATHS.items()
    if path.name != "__init__.py"
}


def _indirect(path: Path) -> set[str]:
    """The names ``path`` takes from a module that imported them, as ``module.name``."""
    tree = _tree(path)
    taken: set[tuple[str, str]] = set()
    bound: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                taken.add((node.module or "", alias.name))
                bound[alias.asname or alias.name] = f"{node.module}.{alias.name}"
        elif isinstance(node, ast.Import):
            bound.update({a.asname: a.name for a in node.names if a.asname})
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            taken.add((bound.get(node.value.id, ""), node.attr))
    return {f"{module}.{name}" for module, name in taken if name in REEXPORTS.get(module, ())}


def test_a_name_is_imported_from_the_module_that_defines_it():
    """A moved definition leaves no reader on its old path; tests and scripts too."""
    found = {
        f"{path.relative_to(REPO_ROOT).as_posix()}: {name}"
        for tree in ("src", "tests", "tools", "scripts")
        for path in (REPO_ROOT / tree).rglob("*.py")
        for name in _indirect(path)
    }
    _check("indirect", found - INDIRECT_ALLOWED)


def test_the_new_layers_inits_hold_a_docstring_only():
    for layer in (*DOCSTRING_ONLY, "steps", *sorted(FAMILIES)):
        if not (PACKAGE / layer).is_dir():
            continue
        body = _tree(PACKAGE / layer / "__init__.py").body
        assert len(body) == 1 and isinstance(body[0], ast.Expr), layer
        assert isinstance(getattr(body[0].value, "value", None), str), layer


def _aliases(module: str, path: Path) -> set[str]:
    """The package names ``path`` imports under another name.

    ``cli.app`` may import a group as ``cli_<group>``: the groups share names
    with core modules.
    """
    found = set()
    for node in ast.walk(_tree(path)):
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        base = f"{node.module}." if isinstance(node, ast.ImportFrom) else ""
        for alias in node.names:
            name = base + alias.name
            if not alias.asname or name.partition(".")[0] != NAME:
                continue
            group = name == f"{NAME}.cli.{alias.name}" and name in DOTTED
            if not (module == "cli.app" and group and alias.asname == f"cli_{alias.name}"):
                found.add(f"{module}: {name} as {alias.asname}")
    return found


def test_a_package_name_is_not_aliased():
    _check("alias", {found for module, path in PATHS.items() for found in _aliases(module, path)})


def _public_constants(path: Path) -> set[str]:
    targets = []
    for node in _tree(path).body:
        if isinstance(node, ast.Assign):
            targets += node.targets
        elif isinstance(node, ast.AnnAssign):
            targets.append(node.target)
    return {
        name.id
        for target in targets
        for name in ast.walk(target)
        if isinstance(name, ast.Name) and re.fullmatch(r"[A-Z][A-Z0-9_]*", name.id)
    }


def _public_dataclasses(path: Path) -> set[str]:
    found = set()
    for node in _tree(path).body:
        if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
            for decorator in node.decorator_list:
                target = decorator.func if isinstance(decorator, ast.Call) else decorator
                if getattr(target, "attr", getattr(target, "id", None)) == "dataclass":
                    found.add(node.name)
    return found


def _core_definitions(read) -> set[str]:
    return {
        f"{module}.{name}"
        for module, path in PATHS.items()
        if module != "__init__" and _layer(module) == "core"
        for name in read(path)
    }


def test_a_core_module_defines_no_public_constant():
    """A constant only its module reads is private; a shared one is in ``constants``."""
    _check("constant", _core_definitions(_public_constants))


def test_a_core_module_defines_no_public_dataclass():
    """A dataclass is in ``types``, a method that needs the core a function beside its callers.

    One stays where it is only in a module that reads or writes files, whose
    I/O its methods are: ``runs.Run``, ``recorded.Replay``.
    """
    found = _core_definitions(_public_dataclasses)
    _check("dataclass", {name for name in found if name.rpartition(".")[0] not in FILE_MODULES})


# The scripts that put another version's package first on the path, in a process of its own.
PATH_ALLOWED = {"scripts/testing/replay_versions.py", "scripts/testing/sweep.py"}


def test_no_shared_code_is_found_by_path():
    """What two callers share is imported from `gpx_to_trip_tools` (D-111), never loaded as a file.

    `state_summary.py` reads the core of the checkout it lies in, whatever is installed.
    """
    found = {
        path.relative_to(REPO_ROOT).as_posix()
        for tree in ("scripts", "src", "tools/src", "web/server/src")
        for path in (REPO_ROOT / tree).rglob("*.py")
        if re.search(r"spec_from_file_location|sys\.path\.", path.read_text(encoding="utf-8"))
    }
    assert found == PATH_ALLOWED | {"scripts/repo/state_summary.py"}


def test_the_core_imports_no_other_package_of_the_repository():
    others = re.compile(r"^\s*(?:from|import) gpx_to_trip_(?:tools|web)\b", re.MULTILINE)
    found = {
        path.relative_to(REPO_ROOT).as_posix()
        for path in PACKAGE.rglob("*.py")
        if others.search(path.read_text(encoding="utf-8"))
    }
    assert found == set()
