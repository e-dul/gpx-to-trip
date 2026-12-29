"""The prefetch's network, replaced for the command-line tests."""

from __future__ import annotations

import pytest
from helpers.cli_helpers import GEOSEARCH, SUMMARY

from gpx_to_trip.prefetch import fetch as prefetch_module


@pytest.fixture
def offline_fetch(monkeypatch):
    calls: list[str] = []

    def transport(url, timeout):
        calls.append(url)
        if "list=geosearch" in url:
            return 200, "application/json", GEOSEARCH
        return 200, "application/json", SUMMARY

    monkeypatch.setattr(prefetch_module, "http_get", transport)
    monkeypatch.setattr(prefetch_module, "MIN_INTERVAL_S", 0.0)
    return calls


@pytest.fixture
def no_network(monkeypatch):
    def refused(*args, **kwargs):
        raise AssertionError("a request was sent")

    monkeypatch.setattr(prefetch_module.urllib.request, "urlopen", refused)
    monkeypatch.setattr(prefetch_module, "MIN_INTERVAL_S", 0.0)
