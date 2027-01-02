"""What a request to another server names itself as: the User-Agent (D-80)."""

from __future__ import annotations

import os

from gpx_to_trip import __version__
from gpx_to_trip.constants.network import CONTACT_ENVIRONMENT


def contact() -> str:
    """The contact the environment sets, read at each call; empty where it is unset or blank."""
    return os.environ.get(CONTACT_ENVIRONMENT, "").strip()


def user_agent() -> str:
    """The project and version, and the contact where one is set."""
    name = f"gpx-to-trip/{__version__}"
    return f"{name} ({contact()})" if contact() else name
