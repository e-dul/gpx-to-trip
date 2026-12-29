"""The User-Agent: the contact is the environment's, never the code's (D-80)."""

from __future__ import annotations

import pytest

from gpx_to_trip import __version__
from gpx_to_trip.constants.network import CONTACT_ENVIRONMENT
from gpx_to_trip.utils.network import user_agent


@pytest.mark.parametrize(
    ("contact", "expected"),
    [
        (None, f"gpx-to-trip/{__version__}"),
        ("  ", f"gpx-to-trip/{__version__}"),
        (" someone@example.org ", f"gpx-to-trip/{__version__} (someone@example.org)"),
    ],
)
def test_the_contact_is_the_environments_and_none_where_it_is_unset(monkeypatch, contact, expected):
    if contact is None:
        monkeypatch.delenv(CONTACT_ENVIRONMENT, raising=False)
    else:
        monkeypatch.setenv(CONTACT_ENVIRONMENT, contact)
    assert user_agent() == expected
