"""The test suite keeps the layout docs/development/testing/index.md § 10 describes.

One test module per package module: a module tested only through the CLI has
logic no test reaches directly, which is how `research` and `cli.support` went
untested on their own for a while. A `constants` module holds no logic (D-102),
so it needs none until something there is worth asserting.
"""

from __future__ import annotations

from helpers.paths import REPO_ROOT

PACKAGE = REPO_ROOT / "src" / "gpx_to_trip"
TESTS = REPO_ROOT / "tests"


def _expected_test_file(module: str):
    """``utils.geo`` → ``unit/test_utils_geo.py``; ``cli.places`` → ``cli/test_cli_places.py``."""
    folder = "cli" if module.startswith("cli.") else "unit"
    return TESTS / folder / f"test_{module.replace('.', '_')}.py"


def _unit(path) -> str:
    """The module a test file answers for. ``models`` is one: its submodules are
    the contracts split by topic, re-exported whole, and tested as one."""
    name = ".".join(path.relative_to(PACKAGE).with_suffix("").parts)
    return "models" if name.startswith("models.") else name


def test_every_package_module_has_its_own_test_file():
    modules = sorted(
        {
            _unit(path)
            for path in PACKAGE.rglob("*.py")
            if path.stem != "__init__" and path.relative_to(PACKAGE).parts[0] != "constants"
        }
    )
    missing = [
        str(_expected_test_file(module).relative_to(REPO_ROOT))
        for module in modules
        if not _expected_test_file(module).exists()
    ]
    assert not missing, f"Package modules without their own test file: {missing}"


def test_no_test_file_sits_directly_in_tests():
    # A file at the top level would escape the `repo` marker and the folder
    # that says what kind of test it is.
    flat = sorted(path.name for path in TESTS.glob("test_*.py"))
    assert not flat, f"Test files outside a kind folder: {flat}"
