"""Deterministic tools for turning a GPX track into a cycling trip plan.

This package holds the calculation, validation, and export logic. It does not
depend on an LLM or an agent harness; agents invoke it through the command line
interface in :mod:`gpx_to_trip.cli`.

The version is the installed package's, so ``pyproject.toml`` is its one
source (``scripts/repo/bump_version.py`` sets it).
"""

from importlib.metadata import version

__version__ = version("gpx-to-trip")

# What the two network modules, ``overpass`` and ``prefetch``, identify
# themselves as (D-11, D-80): the project's name and version and a contact
# address, the project's own and public by intent. Wikimedia counts a client
# whose User-Agent carries no contact as unidentified, 10 requests a minute,
# and refused six of one call's summaries for it (2026-12-05).
CONTACT = "gpx.to.trip.planner@gmail.com"
USER_AGENT = f"gpx-to-trip/{__version__} ({CONTACT})"
