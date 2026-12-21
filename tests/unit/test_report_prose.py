"""The agent's prose as plain text: markup out on ingest, its structure read once."""

from __future__ import annotations

import pytest

from gpx_to_trip.report.prose import plain, plain_line, prose_blocks
from gpx_to_trip.types.report import ProseBlock


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        ("**Day 2** is the _longest_ on purpose.", "Day 2 is the longest on purpose."),
        ("See `Zamek Dunajec`, ~~closed~~ open.", "See Zamek Dunajec, closed open."),
        ("The [castle](https://example.org) page", "The castle (https://example.org) page"),
        ("## Why three days", "Why three days"),
        ("> a quote", "a quote"),
        ("snake_case and 5 * 3 * 2 stay", "snake_case and 5 * 3 * 2 stay"),
        ("*a* and __b__", "a and b"),
    ],
)
def test_markup_goes_and_every_word_stays(text, kept):
    assert plain(text) == kept


def test_the_structure_stays_and_the_spacing_is_made_one():
    text = "\r\n# Intro\r\nFirst line.  \r\n\tSecond line.\n\n\n\n---\n* one\n+ two\n1) first"

    assert plain(text) == "Intro\nFirst line.\nSecond line.\n\n- one\n- two\n1. first"


def test_plain_text_is_left_as_it_is():
    text = "Three days, not two.\n\nDay 2 is the longest:\n- the castle\n- the lake"

    assert plain(text) == text


def test_a_left_out_line_loses_its_own_marker():
    assert plain_line("- **The chapel**: a steep\nclimb.") == "The chapel: a steep climb."


def test_blocks_split_where_the_kind_changes():
    text = "Before the list:\n- a\n- b\nafter it.\n\n2. second\n3. third"

    assert prose_blocks(text) == (
        ProseBlock("paragraph", ("Before the list:",)),
        ProseBlock("bullets", ("a", "b")),
        ProseBlock("paragraph", ("after it.",)),
        ProseBlock("numbered", ("second", "third"), 2),
    )
