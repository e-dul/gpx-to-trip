"""What a request to another server names itself as: the User-Agent (D-80)."""

from __future__ import annotations

import os

from gpx_to_trip import __version__
from gpx_to_trip.constants.network import CONTACT_ENVIRONMENT


def user_agent() -> str:
    """The project and version, and the contact the environment sets, read at each
    request so a test can set it; no contact where it is unset or blank."""
    contact = os.environ.get(CONTACT_ENVIRONMENT, "").strip()
    name = f"gpx-to-trip/{__version__}"
    return f"{name} ({contact})" if contact else name
