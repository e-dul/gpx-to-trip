"""The test suite keeps the layout docs/development.md § Testing describes.

One test module per package module: a module tested only through the CLI has
logic no test reaches directly, which is how `research` and `cli_support` went
untested on their own until slice 7f.
"""

from __future__ import annotations

from helpers.paths import REPO_ROOT

PACKAGE = REPO_ROOT / "src" / "gpx_to_trip"
TESTS = REPO_ROOT / "tests"


def _expected_test_file(module: str):
    folder = "cli" if module == "cli" or module.startswith("cli_") else "unit"
    return TESTS / folder / f"test_{module}.py"


def test_every_package_module_has_its_own_test_file():
    modules = sorted(path.stem for path in PACKAGE.glob("*.py") if path.stem != "__init__")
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
