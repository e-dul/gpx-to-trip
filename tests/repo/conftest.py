"""Every test in this folder carries the ``repo`` marker.

These check the repository -- documents, citations, module boundaries, the
skill's commands -- rather than what the package computes, so they can be left
out of a quick run with ``uv run pytest -m "not repo and not network"`` (a
command-line ``-m`` replaces the ``not network`` in ``addopts``). Marking by folder
rather than per file means a new check here is marked without anyone
remembering to.
"""

from __future__ import annotations

from pathlib import Path

import pytest

_HERE = Path(__file__).parent


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    # The hook sees the whole session's items, not only this folder's.
    for item in items:
        if _HERE in item.path.parents:
            item.add_marker(pytest.mark.repo)
