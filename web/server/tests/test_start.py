"""The command a person runs starts, and serves the built client and the run."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

import pytest
from fastapi.testclient import TestClient

from gpx_to_trip_web import cli
from gpx_to_trip_web.cli import CLIENT


def test_the_web_ui_starts(replayed_files):
    if not (CLIENT / "index.html").is_file():
        message = "the client is not built: npm --prefix web/client run build"
        pytest.fail(message) if os.environ.get("CI") else pytest.skip(message)
    run, transcript = replayed_files
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    command = [sys.executable, "-m", "gpx_to_trip_web.cli", run, "--transcript", transcript]
    server = subprocess.Popen(
        [*command, "--port", str(port), "--no-tiles"], stderr=subprocess.PIPE, text=True
    )
    try:
        page = _get(server, f"http://127.0.0.1:{port}/")
        assert '<div id="root">' in page
        script = page.split('src="')[1].split('"')[0]
        assert _get(server, f"http://127.0.0.1:{port}{script}")
        assert run.name in _get(server, f"http://127.0.0.1:{port}/api/runs")
    finally:
        server.terminate()
        server.wait(timeout=10)


def test_it_starts_with_no_run_to_show(tmp_path, monkeypatch):
    """The first trip is started in it."""
    (tmp_path / "index.html").write_text("the client", encoding="utf-8")
    monkeypatch.setattr(cli, "CLIENT", tmp_path)
    monkeypatch.setattr(cli, "RUNS", tmp_path / "runs")
    served = []
    monkeypatch.setattr(cli.Server, "run", lambda server: served.append(server.config.app))
    assert cli.main([]) == 0
    client = TestClient(served[0], base_url="http://127.0.0.1")
    listed = client.get("/api/runs").json()
    assert (listed["runs"], listed["opened"]) == ([], None)
    assert cli.main(["no-such-run"]) == 1


def _get(server: subprocess.Popen, address: str) -> str:
    """The answer, waited for while the server starts."""
    for _ in range(150):
        if server.poll() is not None:
            pytest.fail(f"the server stopped: {server.stderr.read()}")
        try:
            with urllib.request.urlopen(address, timeout=5) as answer:
                return answer.read().decode()
        except urllib.error.HTTPError:
            raise
        except OSError:
            time.sleep(0.2)
    pytest.fail(f"no answer from {address} in 30 s")
