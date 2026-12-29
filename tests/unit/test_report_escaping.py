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


def test_a_paragraphs_lines_keep_their_breaks_and_a_list_its_items():
    text = "We ride east.\nThe castle first.\n\n- the lake\n* the chapel\n\n3) Stary Sącz\n4. Nowy Sącz"

    assert prose(text) == [
        "We ride east.\\",
        "The castle first.",
        "",
        "- the lake",
        "- the chapel",
        "",
        "3. Stary Sącz",
        "4. Nowy Sącz",
    ]


def test_what_is_left_of_markup_is_escaped_and_a_line_opening_a_block_too():
    assert prose("a <b>tag</b> | pipe\n=== under\n[x] box") == [
        "a \\<b\\>tag\\</b\\> \\| pipe\\",
        "\\=== under\\",
        "\\[x\\] box",
    ]
