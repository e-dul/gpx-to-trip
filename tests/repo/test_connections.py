"""No development script opens a connection of its own (D-80b).

A script's requests to an open service go through the package's two network
modules, whose user agent, timeouts and retries they then carry; a script of
ours with its own pace is what cut the owner off Wikipedia (2026-12-30). What a
string holds, such as a sandbox probe's program, is not read.
"""

from __future__ import annotations

import ast

import pytest
from helpers.paths import REPO_ROOT

OPENERS = {
    "aiohttp", "ftplib", "http.client", "httpx", "requests", "socket", "urllib.request", "urllib3",
}  # fmt: skip
# It asks the web UI's own server, started by it on this machine.
LOOPBACK = {"tools/src/gpx_to_trip_tools/smoke_web.py"}
FILES = sorted(
    path for folder in ("scripts", "tools/src") for path in (REPO_ROOT / folder).rglob("*.py")
)


def openers(source: str) -> set[str]:
    """The modules ``source`` imports, or reaches through ``urllib``, that open a connection."""
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module, *(f"{node.module}.{alias.name}" for alias in node.names)]
        elif isinstance(node, ast.Attribute) and node.attr == "urlopen":
            names = ["urllib.request"]
        else:
            continue
        found |= {o for o in OPENERS for name in names if name == o or name.startswith(f"{o}.")}
    return found


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_a_script_opens_no_connection_of_its_own(path):
    name = path.relative_to(REPO_ROOT).as_posix()
    found = openers(path.read_text("utf-8"))
    assert bool(found) == (name in LOOPBACK), f"{name} uses {found}: ask through `asking.Asker`"


@pytest.mark.parametrize(
    "source",
    [
        "import urllib.request",
        "from urllib import request",
        "from urllib.request import urlopen",
        "import requests",
        "from http import client",
        "overpass.urllib.request.urlopen('x')",
    ],
)
def test_each_way_to_open_one_is_seen(source):
    assert openers(source)


def test_reading_an_error_or_an_address_is_no_connection():
    assert not openers("import urllib.error, urllib.parse\nfrom http import HTTPStatus")
