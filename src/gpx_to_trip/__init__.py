"""Deterministic tools for turning a GPX track into a cycling trip plan.

This package holds the calculation, validation, and export logic. It does not
depend on an LLM or an agent harness; agents invoke it through the command line
interface in :mod:`gpx_to_trip.cli`.

The version is the installed package's, so ``pyproject.toml`` is its one
source (``scripts/repo/bump_version.py`` sets it).
"""

from importlib.metadata import version

__version__ = version("gpx-to-trip")
