"""The dev page's HTML pieces: text escaped unless already HTML, an unknown shown as a dash."""

from __future__ import annotations

from gpx_to_trip.report.dev_html import Html, code, gap_text, km_span, table, value_text


def test_a_cell_is_escaped_and_its_lines_broken():
    page = table(["name"], [["<b>Café</b>\nsecond"]])

    assert "<td>&lt;b&gt;Café&lt;/b&gt;<br>second</td>" in page
    assert "<th>name</th>" in page


def test_a_cell_written_as_html_passes_as_written():
    page = table(["link"], [[Html('<span title="x">a</span>')]])

    assert '<td><span title="x">a</span></td>' in page


def test_a_table_with_no_rows_says_none():
    assert table(["a"], []) == '<p class="note">None.</p>\n'


def test_a_code_span_is_escaped():
    assert code("a<b>.json") == "<code>a&lt;b&gt;.json</code>"


def test_an_unknown_value_is_a_dash_never_zero():
    assert value_text(None) == "—"
    assert value_text(0) == "0"
    assert value_text(12.345) == "12.3"
    assert km_span(None, 5.0) == "—"
    assert gap_text(None) == "—"


def test_a_gap_reads_as_its_stretch_and_length():
    assert gap_text({"from_km": 87.3, "to_km": 117.6, "length_km": 30.3}) == (
        "km 87.3–117.6 (30.3 km)"
    )
