"""The nights' steps as one ordinary function, for the engines that replay code.

An engine supplies two things and nothing else: ``do`` runs a named step and
remembers its result, ``ask`` puts a question and waits for the rider, for days
if need be. Both engines run this function again from its first line after a
pause or a crash, so everything that reads or writes goes through ``do``.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

# The next version of this code, for a run paused under the last one: one step more.
CHANGED = "PROTOTYPE_CHANGED"


def choose_nights(do: Callable[..., Any], ask: Callable[[dict[str, Any]], dict[str, Any]]) -> None:
    if os.environ.get(CHANGED):
        do("added_later")
    do("propose", None)
    escalated: dict[str, Any] = {}
    while True:
        answer = ask({**do("question"), **escalated})
        if answer["kind"] == "message":
            answer = do("map_message", answer)
        if answer["kind"] == "escalate":
            escalated = {"escalated": answer["why"]}
            continue
        escalated = {}
        do("record_answer", answer)
        if answer["kind"] == "split":
            do("propose", answer["draft"])
            continue
        do("save_request", answer["draft"])
        do("resolve")
        do("propose", None)
        do("select")
        return
