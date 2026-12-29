"""The base of what the routes return."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class Shown(BaseModel):
    """A field with a default is always sent, so the client's generated type requires it."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)
