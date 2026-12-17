"""Write a snapshot of the package's state at the current commit, or print a view of it.

    uv run python scripts/repo/state_summary.py [--out PATH]
    uv run python scripts/repo/state_summary.py --modules
    uv run python scripts/repo/state_summary.py --definitions MODULE

The snapshot is generated, never tracked (owner, 2026-11-14): it is
what an external review or a session is given instead of a hand-kept
inventory, and it is as current as the commit it names. It holds the modules
with their line counts, the import graph inside the package, the pydantic
models with the pair of each sharing the most field names, the checks
`validate-plan` runs, and the subcommands.

`--modules` and `--definitions` print to stdout and write nothing: the first
is the dependency table, sorted by fan-out then lines (where a module holding
more than one responsibility is likeliest), the second one module's top-level
definitions with what each uses of the others (where a split can be cut).
Fan-in counts the package modules importing a module and fan-out those it
imports, `__init__` modules left out of both; `tests/repo/test_architecture.py`
has a graph of its own that counts them, so its figures differ by one per
package.

Field overlap is reported, not judged: two models sharing fields is sometimes
the design (`Candidate` and `MergedCandidate`).
"""

from __future__ import annotations

import argparse
import ast
import importlib
import inspect
import subprocess
import sys
from datetime import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "src" / "gpx_to_trip"
DEFAULT_OUT = ROOT / "docs" / "generated" / "state.md"


def _commit() -> str:
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--", "src"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return f"{sha} (src/ has uncommitted changes)" if dirty else sha


def _modules() -> list[Path]:
    return sorted(path for path in PACKAGE.rglob("*.py") if path.name != "__init__.py")


def _name(path: Path) -> str:
    """The module's dotted name inside the package: ``geo``, ``cli.support``."""
    return ".".join(path.relative_to(PACKAGE).with_suffix("").parts)


def _imports(path: Path, names: set[str]) -> list[str]:
    """The package modules ``path`` imports, by dotted module name."""
    package = list(path.relative_to(PACKAGE).parts[:-1])
    targets: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom):
            if node.level:
                base, module = package[: len(package) - (node.level - 1)], node.module
            elif node.module and node.module.split(".")[0] == "gpx_to_trip":
                base, module = [], node.module.partition(".")[2] or None
            else:
                continue
            prefix = [*base, *module.split(".")] if module else base
            targets |= {".".join([*prefix, alias.name]) for alias in node.names}
        elif isinstance(node, ast.Import):
            targets |= {
                alias.name.partition(".")[2]
                for alias in node.names
                if alias.name.startswith("gpx_to_trip.")
            }
    found = set()
    for target in targets:
        parts = target.split(".")
        for end in range(len(parts), 0, -1):
            if (candidate := ".".join(parts[:end])) in names:
                found.add(candidate)
                break
    return sorted(found - {_name(path)})


def _module_rows() -> list[tuple[str, int, int, int, list[str]]]:
    """Each module: name, lines, fan-in, fan-out, the package modules it imports."""
    modules = _modules()
    names = {_name(path) for path in modules}
    imports = {_name(path): _imports(path, names) for path in modules}
    fan_in = dict.fromkeys(names, 0)
    for targets in imports.values():
        for target in targets:
            fan_in[target] += 1
    return [
        (
            name := _name(path),
            len(path.read_text(encoding="utf-8").splitlines()),
            fan_in[name],
            len(imports[name]),
            imports[name],
        )
        for path in modules
    ]


def modules_table() -> str:
    rows = sorted(_module_rows(), key=lambda row: (-row[3], -row[1], row[0]))
    width = max((len(row[0]) for row in rows), default=0)
    lines = [f"{'module':{width}}  lines  fan-in  fan-out"]
    lines += [f"{n:{width}}  {size:5}  {i:6}  {o:7}" for n, size, i, o, _ in rows]
    lines.append(f"{len(rows)} modules, {sum(row[1] for row in rows)} lines")
    return "\n".join(lines)


def _defined(node: ast.stmt) -> list[str]:
    """The module-level names a statement defines, imports excluded."""
    if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
        return [node.name]
    if isinstance(node, ast.Assign):
        return [
            n.id for target in node.targets for n in ast.walk(target) if isinstance(n, ast.Name)
        ]
    if isinstance(node, ast.AnnAssign | ast.AugAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]
    if isinstance(node, ast.TypeAlias) and isinstance(node.name, ast.Name):
        return [node.name.id]
    return []


def definition_map(module: str) -> str:
    """Each top-level definition of ``module``: line, length, the module's own names it uses."""
    name = module.removesuffix(".py").replace("/", ".")
    name = name.removeprefix("src.").removeprefix("gpx_to_trip.")
    path = PACKAGE / Path(*name.split(".")).with_suffix(".py")
    if not path.is_file():
        raise SystemExit(f"no module {name} at {path}")
    nodes = [(node, _defined(node)) for node in ast.parse(path.read_text(encoding="utf-8")).body]
    nodes = [(node, names) for node, names in nodes if names]
    own = {n for _, names in nodes for n in names}
    lines = [" line  lines  definition  <- uses"]
    for node, names in nodes:
        first = min([node.lineno, *(d.lineno for d in getattr(node, "decorator_list", []))])
        read = {
            n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
        }
        uses = sorted((read & own) - set(names))
        row = f"{first:5}  {node.end_lineno - first + 1:5}  {', '.join(names)}"
        lines.append(f"{row}  <- {', '.join(uses)}" if uses else row)
    return "\n".join(lines)


def _models() -> list[tuple[str, str, set[str]]]:
    """Every pydantic model defined in the package: module, class, field names."""
    from pydantic import BaseModel

    found = []
    for path in _modules():
        module = importlib.import_module(f"gpx_to_trip.{_name(path)}")
        for name, value in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(value, BaseModel)
                and value is not BaseModel
                and value.__module__ == module.__name__
            ):
                found.append((_name(path), name, set(value.model_fields)))
    return found


def _checks() -> list[str]:
    """The check codes `validate_plan` reports, from running it on an empty plan."""
    from gpx_to_trip.models.plan import Plan
    from gpx_to_trip.models.request import TripRequest
    from gpx_to_trip.validate import validate_plan

    request = TripRequest(title="snapshot", track="none.gpx", default_start_time=time(9, 0))
    report = validate_plan(Plan(title="snapshot", request=request))
    return [check.code for check in report.checks]


def _subcommands() -> list[tuple[str, str]]:
    from gpx_to_trip.cli import app as cli

    parser = cli._build_parser()
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            helps = {choice.dest: choice.help for choice in action._choices_actions}
            return [(name, helps.get(name) or "") for name in action.choices]
    return []


def render() -> str:
    sys.path.insert(0, str(ROOT / "src"))
    lines = [
        "# Package state",
        "",
        f"Generated by `uv run python scripts/repo/state_summary.py` at commit {_commit()}.",
        "A snapshot, not a tracked document: regenerate it rather than edit it.",
        "",
        "## Modules",
        "",
        "| Module | Lines | Fan-in | Fan-out | Imports from the package |",
        "|---|---:|---:|---:|---|",
    ]
    total = 0
    for name, count, fan_in, fan_out, targets in _module_rows():
        total += count
        imports = ", ".join(f"`{target}`" for target in targets) or "nothing"
        lines.append(f"| `{name}` | {count} | {fan_in} | {fan_out} | {imports} |")
    lines += [f"| **total** | **{total}** | | | |", ""]

    models = _models()
    lines += [
        "## Models",
        "",
        "Each pydantic model with the one sharing the most field names, where any do.",
        "",
        "| Model | Module | Fields | Closest | Shared |",
        "|---|---|---:|---|---:|",
    ]
    for module, name, fields in sorted(models, key=lambda row: (row[0], row[1])):
        best = max(
            ((other, len(fields & theirs)) for _, other, theirs in models if other != name),
            key=lambda pair: pair[1],
            default=("", 0),
        )
        closest = f"`{best[0]}`" if best[1] else "—"
        lines.append(f"| `{name}` | `{module}` | {len(fields)} | {closest} | {best[1]} |")
    lines.append("")

    lines += ["## Checks `validate-plan` runs", ""]
    lines += [f"- `{code}`" for code in _checks()]
    lines.append("")

    lines += ["## Subcommands", ""]
    lines += [f"- `{name}` — {text}" if text else f"- `{name}`" for name, text in _subcommands()]
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    view = parser.add_mutually_exclusive_group()
    view.add_argument(
        "--modules", action="store_true", help="Print the dependency table; write nothing."
    )
    view.add_argument(
        "--definitions", metavar="MODULE", help="Print one module's definition map; write nothing."
    )
    args = parser.parse_args()
    if args.modules or args.definitions:
        print(modules_table() if args.modules else definition_map(args.definitions))
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(), encoding="utf-8")
    print(args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
