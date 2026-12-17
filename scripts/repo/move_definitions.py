"""Move module-level definitions from one package module to another, and rewrite their imports.

    uv run python scripts/repo/move_definitions.py SOURCE DESTINATION NAME [NAME ...]
        [--dry-run] [--into] [--import-back] [--docstring TEXT]

For a restructuring's per-name moves (D-102): a constant to `constants/`, a
record to `types/`, a function to another core module. SOURCE and DESTINATION
are dotted names under `gpx_to_trip` (`pacing`, `constants.pacing`) or paths
under `src/gpx_to_trip/` (`constants/pacing.py`). DESTINATION is created unless
`--into` says it exists and the names join it; either one not holding is
refused, so a mistyped name cannot merge two modules.

What it does, for every NAME:

- moves the definition's text unchanged: the comment lines directly above it,
  its decorators, its body, appended to DESTINATION (created with a docstring
  where missing: `--docstring`, or a default for `constants` and `types`);
- adds to DESTINATION the imports the moved text uses, copied from SOURCE's;
- rewrites every `from gpx_to_trip.SOURCE import …` in `src`, `tests` and
  `scripts` that names it, splitting a line that also names staying names;
- imports it back into SOURCE where SOURCE still uses it;
- removes `"SOURCE.NAME"` from the layer allowlist (`tests/helpers/layer_allowlist.py`);
- runs `ruff check --fix` and `ruff format` over the files it wrote.

It refuses, writing nothing, where a moved definition uses a name SOURCE
defines and keeps (DESTINATION would import SOURCE back; `--import-back`
allows that, unless SOURCE also still reads a moved name, which would be a
cycle), where a NAME is not defined once at SOURCE's top level, or where an
import it would rewrite holds a comment. It does not touch `SOURCE.NAME` uses through a module import, a
name given as a string (`monkeypatch.setattr(module, "NAME", …)`), a private
rename, or a document: it lists the first two for the session, and a
definition taken from inside a group of lines, whose comment may sit above the
group.

Exit codes: 0 moved (or planned, with --dry-run); 1 refused, the reasons on stderr.
"""

from __future__ import annotations

import argparse
import ast
import builtins
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PACKAGE = "gpx_to_trip"
SEARCHED = ("src", "tests", "scripts")
ALLOWLIST = Path("tests") / "helpers" / "layer_allowlist.py"
DEFAULT_DOCSTRINGS = {
    "constants": "The {stem} figures and vocabularies, with the row shapes their tables need.",
    "types": "The {stem} records: pure data that more than one module passes around.",
}


class Refused(Exception):
    """A move that would break a rule; nothing is written."""


@dataclass
class Plan:
    """Every file's new text, and what the session is left to do by hand."""

    texts: dict[Path, str] = field(default_factory=dict)
    moved: list[str] = field(default_factory=list)
    copied_imports: list[str] = field(default_factory=list)
    rewritten: list[str] = field(default_factory=list)
    reimported: list[str] = field(default_factory=list)
    grouped: list[str] = field(default_factory=list)
    allowlist_removed: list[str] = field(default_factory=list)
    left: list[str] = field(default_factory=list)


# --- names and paths ------------------------------------------------------------------


def dotted(name: str) -> str:
    """``constants/pacing.py``, ``gpx_to_trip.constants.pacing`` or ``constants.pacing`` as the last."""
    name = name.removesuffix(".py").replace("/", ".")
    name = name.removeprefix("src.").removeprefix(f"{PACKAGE}.")
    if not re.fullmatch(r"[a-z_][a-z0-9_]*(\.[a-z_][a-z0-9_]*)*", name):
        raise Refused(f"not a module name: {name}")
    return name


def module_file(root: Path, module: str) -> Path:
    return root / "src" / PACKAGE / Path(*module.split(".")).with_suffix(".py")


# --- reading a module -----------------------------------------------------------------


def bound_names(node: ast.stmt) -> list[str]:
    """The module-level names a statement defines (imports excluded)."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.Assign):
        names = []
        for target in node.targets:
            names += [n.id for n in ast.walk(target) if isinstance(n, ast.Name)]
        return names
    if isinstance(node, (ast.AnnAssign, ast.AugAssign)) and isinstance(node.target, ast.Name):
        return [node.target.id]
    if isinstance(node, ast.TypeAlias) and isinstance(node.name, ast.Name):
        return [node.name.id]
    return []


def import_statements(tree: ast.Module) -> list[ast.Import | ast.ImportFrom]:
    """The module's top-level imports, those under a top-level ``if`` included."""
    found: list[ast.Import | ast.ImportFrom] = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            found.append(node)
        elif isinstance(node, ast.If):
            found += [n for n in node.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    return found


def imported_names(tree: ast.Module) -> dict[str, str]:
    """Each name a top-level import binds, with the one-name import statement that binds it."""
    out: dict[str, str] = {}
    for node in import_statements(tree):
        for alias in node.names:
            spelled = f"{alias.name} as {alias.asname}" if alias.asname else alias.name
            if isinstance(node, ast.Import):
                out[alias.asname or alias.name.partition(".")[0]] = f"import {spelled}"
            elif node.module != "__future__":
                module = "." * node.level + (node.module or "")
                out[alias.asname or alias.name] = f"from {module} import {spelled}"
    return out


def has_future_annotations(tree: ast.Module) -> bool:
    return any(
        isinstance(n, ast.ImportFrom) and n.module == "__future__" for n in import_statements(tree)
    )


def loaded_names(nodes: list[ast.stmt]) -> set[str]:
    """The names ``nodes`` read. A name only assigned, as a record's field is, is not one."""
    return {
        n.id
        for node in nodes
        for n in ast.walk(node)
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)
    }


def block_start(lines: list[str], node: ast.stmt) -> int:
    """The 0-based first line of a definition: its decorators and the comment directly above."""
    first = min([node.lineno, *(d.lineno for d in getattr(node, "decorator_list", []))]) - 1
    while first > 0 and lines[first - 1].lstrip().startswith("#"):
        first -= 1
    return first


def header_end(tree: ast.Module) -> int:
    """The 0-based line after the module's docstring and imports, where an import goes."""
    end = 0
    for node in tree.body:
        is_docstring = (
            node is tree.body[0]
            and isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        )
        if is_docstring or isinstance(node, (ast.Import, ast.ImportFrom)):
            end = node.end_lineno
        else:
            break
    return end


def with_imports(text: str, statements: list[str]) -> str:
    """``text`` with ``statements`` inserted after its header; ruff sorts them afterwards."""
    if not statements:
        return text
    lines = text.splitlines(keepends=True)
    at = header_end(ast.parse(text))
    block = ["\n"] + [f"{s}\n" for s in statements] + ["\n"]
    return "".join(lines[:at] + block + lines[at:])


# --- the plan -------------------------------------------------------------------------


def plan_move(
    root: Path,
    source: str,
    destination: str,
    names: list[str],
    docstring: str | None,
    *,
    into: bool = False,
    import_back: bool = False,
) -> Plan:
    plan = Plan()
    if source == destination:
        raise Refused("SOURCE and DESTINATION are the same module")
    source_file = module_file(root, source)
    if not source_file.is_file():
        raise Refused(f"no module {source} at {source_file}")
    destination_file = module_file(root, destination)
    if destination_file.is_file() and not into:
        raise Refused(f"{destination} exists: pass --into to join it")
    if into and not destination_file.is_file():
        raise Refused(f"{destination} does not exist, and --into says it does")
    text = source_file.read_text(encoding="utf-8")
    tree = ast.parse(text)
    lines = text.splitlines(keepends=True)

    defined: dict[str, list[ast.stmt]] = {}
    for node in tree.body:
        for name in bound_names(node):
            defined.setdefault(name, []).append(node)
    moving = list(dict.fromkeys(names))
    problems = []
    for name in moving:
        nodes = defined.get(name, [])
        if len(nodes) != 1:
            problems.append(f"{source}.{name}: defined {len(nodes)} times at the top level")
        elif set(bound_names(nodes[0])) - set(moving):
            others = ", ".join(sorted(set(bound_names(nodes[0])) - set(moving)))
            problems.append(f"{source}.{name}: its statement also defines {others}")
    if problems:
        raise Refused("\n".join(problems))
    nodes = sorted(
        {id(defined[n][0]): defined[n][0] for n in moving}.values(), key=lambda n: n.lineno
    )

    # What the moved text reads from SOURCE's top level.
    imports = imported_names(tree)
    staying = set(defined) - set(moving)
    used = loaded_names(nodes) - set(dir(builtins))
    leaks = sorted(used & staying)
    if leaks and not import_back:
        raise Refused(
            f"the moved text uses {', '.join(leaks)}, which {source} defines and keeps: "
            f"{destination} would import {source}. Move them together or first."
        )
    destination_module = f"{PACKAGE}.{destination}"
    needed = []
    for name in sorted(used & set(imports)):
        statement = imports[name]
        if not statement.startswith(f"from {destination_module} import "):
            needed.append(statement)
    if leaks:
        needed.append(f"from {PACKAGE}.{source} import {', '.join(leaks)}")
    if has_future_annotations(tree):
        needed.insert(0, "from __future__ import annotations")

    # SOURCE without the blocks, and with what it still reads imported back.
    spans = [(block_start(lines, node), node.end_lineno) for node in nodes]
    for (start, _), node in zip(spans, nodes):
        above = lines[start - 1] if start > 0 else ""
        if above.strip() and not above.lstrip().startswith("#"):
            plan.grouped.append(
                f"{source}:{node.lineno}: {', '.join(bound_names(node))}, from a group "
                "with no blank line above: does the group's comment also describe it?"
            )
    blocks = ["".join(lines[a:b]).rstrip("\n") + "\n" for a, b in spans]
    kept = [line for i, line in enumerate(lines) if not any(a <= i < b for a, b in spans)]
    source_text = "".join(kept)
    still_read = sorted(set(moving) & loaded_names(ast.parse(source_text).body))
    if still_read and leaks:
        raise Refused(
            f"{source} still reads {', '.join(still_read)}, and {destination} would read "
            f"{', '.join(leaks)} from {source}: a cycle"
        )
    if still_read:
        statement = f"from {destination_module} import {', '.join(still_read)}"
        source_text = with_imports(source_text, [statement])
        plan.reimported = [f"{source}: {', '.join(still_read)}"]
    plan.texts[source_file] = source_text

    # DESTINATION with the blocks appended and their imports added.
    if destination_file.is_file():
        destination_text = destination_file.read_text(encoding="utf-8")
        present = set(imported_names(ast.parse(destination_text)).values())
        if has_future_annotations(ast.parse(destination_text)):
            present.add("from __future__ import annotations")
    else:
        layer = destination.partition(".")[0]
        stem = destination.rpartition(".")[2]
        doc = docstring or DEFAULT_DOCSTRINGS.get(layer, "").format(stem=stem)
        if not doc:
            raise Refused(f"{destination} does not exist: give it a --docstring")
        if not (destination_file.parent / "__init__.py").is_file():
            raise Refused(f"{destination_file.parent} is not a package: create it first")
        destination_text, present = f'"""{doc}"""\n', set()
    added = [s for s in needed if s not in present]
    destination_text = with_imports(destination_text, added)
    destination_text = destination_text.rstrip("\n") + "\n\n\n" + "\n".join(blocks)
    plan.texts[destination_file] = destination_text
    plan.copied_imports = added
    plan.moved = [f"{source}.{n} -> {destination}" for n in moving]

    # Every importer of a moved name.
    source_module = f"{PACKAGE}.{source}"
    for folder in SEARCHED:
        for path in sorted((root / folder).rglob("*.py")):
            current = plan.texts.get(path) or path.read_text(encoding="utf-8")
            rewritten = rewrite_importer(path, current, source_module, destination_module, moving)
            if rewritten is not None:
                plan.texts[path] = rewritten
                plan.rewritten.append(str(path.relative_to(root)))
            if path != root / ALLOWLIST:
                plan.left += uses_left(root, path, current, source, moving)

    allowlist = root / ALLOWLIST
    if allowlist.is_file():
        text = allowlist.read_text(encoding="utf-8")
        for name in moving:
            entry = re.compile(rf'^\s*"{re.escape(source)}\.{re.escape(name)}",\n', re.MULTILINE)
            text, count = entry.subn("", text)
            if count:
                plan.allowlist_removed.append(f"{source}.{name}")
        if plan.allowlist_removed:
            plan.texts[allowlist] = text
    return plan


def rewrite_importer(
    path: Path, text: str, source_module: str, destination_module: str, moving: list[str]
) -> str | None:
    """``text`` with each ``from SOURCE import`` naming a moved name split; None where none does."""
    tree = ast.parse(text)
    lines = text.splitlines(keepends=True)
    edits = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.ImportFrom) and node.level == 0):
            continue
        if node.module != source_module or not any(a.name in moving for a in node.names):
            continue
        first, last = node.lineno - 1, node.end_lineno - 1
        span = "".join(lines[first : last + 1])
        indent = lines[first][: node.col_offset]
        tail = lines[last][node.end_col_offset :].strip()
        if "#" in span or tail or lines[first][: node.col_offset].strip():
            raise Refused(f"{path}:{node.lineno}: an import with a comment or a shared line")
        spelled = [f"{a.name} as {a.asname}" if a.asname else a.name for a in node.names]
        stay = [s for s, a in zip(spelled, node.names) if a.name not in moving]
        move = [s for s, a in zip(spelled, node.names) if a.name in moving]
        new = []
        if stay:
            new.append(f"{indent}from {source_module} import {', '.join(stay)}\n")
        new.append(f"{indent}from {destination_module} import {', '.join(move)}\n")
        edits.append((first, last + 1, new))
    if not edits:
        return None
    for first, end, new in sorted(edits, reverse=True):
        lines[first:end] = new
    return "".join(lines)


def uses_left(root: Path, path: Path, text: str, source: str, moving: list[str]) -> list[str]:
    """``SOURCE.NAME`` through a module import, and a moved name given as a string."""
    found = []
    stem = source.rpartition(".")[2]
    where = path.relative_to(root)
    for number, line in enumerate(text.splitlines(), start=1):
        for name in moving:
            if re.search(rf"\b{re.escape(stem)}\.{re.escape(name)}\b", line) or re.search(
                rf"""["']{re.escape(name)}["']""", line
            ):
                found.append(f"{where}:{number}: {line.strip()}")
                break
    return found


# --- writing --------------------------------------------------------------------------


def write(root: Path, plan: Plan, *, ruff: bool) -> None:
    for path, text in plan.texts.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    if ruff:
        files = [str(p) for p in plan.texts]
        for command in (["check", "--fix", "--quiet"], ["format", "--quiet"]):
            done = subprocess.run(
                [sys.executable, "-m", "ruff", *command, *files], cwd=root, check=False
            )
            if done.returncode != 0:
                print(f"move_definitions: ruff {command[0]} reported problems", file=sys.stderr)


def render(plan: Plan, root: Path, *, dry_run: bool) -> str:
    out = ["Planned, nothing written:" if dry_run else "Moved:"]
    out += [f"  {m}" for m in plan.moved]
    sections = (
        ("Imports added to the destination", plan.copied_imports),
        ("Importers rewritten", plan.rewritten),
        ("Imported back into the source", plan.reimported),
        ("Allowlist entries removed", plan.allowlist_removed),
        ("Check by eye", plan.grouped),
        ("Left for the session (module.NAME or the name as a string)", plan.left),
    )
    for title, items in sections:
        if items:
            out.append(f"{title} ({len(items)}):")
            out += [f"  {item}" for item in items]
    files = sorted(str(p.relative_to(root)) for p in plan.texts)
    out.append(f"Files {'to write' if dry_run else 'written'} ({len(files)}): {', '.join(files)}")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("source", help="The module the names are in: pacing, or a path.")
    parser.add_argument("destination", help="Where they go: constants.pacing, or a path.")
    parser.add_argument("names", nargs="+", help="The module-level names to move.")
    parser.add_argument("--dry-run", action="store_true", help="Print the plan; write nothing.")
    parser.add_argument("--docstring", help="A new destination module's docstring.")
    parser.add_argument(
        "--into", action="store_true", help="DESTINATION exists and the names join it."
    )
    parser.add_argument(
        "--import-back", action="store_true", help="Let DESTINATION import what SOURCE keeps."
    )
    parser.add_argument("--no-ruff", action="store_true", help="Skip ruff after writing.")
    parser.add_argument("--root", type=Path, default=REPO, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        source, destination = dotted(args.source), dotted(args.destination)
        plan = plan_move(
            args.root,
            source,
            destination,
            args.names,
            args.docstring,
            into=args.into,
            import_back=args.import_back,
        )
    except (Refused, SyntaxError, OSError) as error:
        print(f"move_definitions: refused, nothing written:\n{error}", file=sys.stderr)
        return 1
    if not args.dry_run:
        write(args.root, plan, ruff=not args.no_ruff)
    print(render(plan, args.root, dry_run=args.dry_run))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
