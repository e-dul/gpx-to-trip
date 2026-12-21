"""Text from the agent and from sources escaped so Markdown shows it as written (§9)."""

from __future__ import annotations

import pytest

from gpx_to_trip.report.escaping import inline, prose


@pytest.mark.parametrize(
    ("text", "shown"),
    [
        ("Example | Castle", "Example \\| Castle"),
        ("*bold* and _it_", "\\*bold\\* and \\_it\\_"),
        ("<script>x</script>", "\\<script\\>x\\</script\\>"),
        ("[a](b) `c` ~d~ & e", "\\[a\\](b) \\`c\\` \\~d\\~ & e"),
        ("Bistro&Food, &amp; &#38;", "Bistro&Food, \\&amp; \\&\\#38;"),
        ("a\\b", "a\\\\b"),
        ("two\nlines   and  spaces", "two lines and spaces"),
        ("Zamek Dunajec, 09:00–19:00", "Zamek Dunajec, 09:00–19:00"),
    ],
)
def test_inline_escapes_what_opens_markup_and_keeps_one_line(text, shown):
    assert inline(text) == shown


def test_a_line_that_would_open_a_block_is_escaped_at_its_start():
    assert prose("# Title\n> quote\n+ plus\n2) two\n10. ten\n===") == [
        "\\# Title",
        "\\> quote",
        "\\+ plus",
        "2\\) two",
        "10\\. ten",
        "\\===",
    ]


def test_list_items_and_paragraphs_are_kept():
    assert prose("  First paragraph.\n- an item\n* another\n\n\n  Second.  ") == [
        "First paragraph.",
        "- an item",
        "- another",
        "",
        "Second.",
    ]
