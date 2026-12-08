"""What the prefetch reads of a page: its readable text and links (D-80)."""

from __future__ import annotations


def test_a_website_is_kept_as_its_readable_text_and_links():
    from gpx_to_trip.prefetch_page import page_text

    page = (
        "<html><head><title>T</title><style>p{}</style><script>var x=1</script></head>"
        '<body><nav><a href="/menu">Menu</a></nav><h1>Gospoda</h1>'
        "<table><tr><td>Sobota</td><td>12-21</td></tr>"
        "<tr><td>Niedziela</td><td>12-21</td></tr></table>"
        '<p>Napisz: <a href="mailto:a@b.pl">mail</a> lub <a href="https://x.pl/k">kontakt</a></p>'
        "</body></html>"
    )

    text = page_text(page, "https://gospoda.pl/o-nas/")

    assert text.splitlines() == [
        "[Menu](https://gospoda.pl/menu)",
        "Gospoda",
        "Sobota | 12-21",
        "Niedziela | 12-21",
        "Napisz: mail lub [kontakt](https://x.pl/k)",
    ]
    assert "var x" not in text and "p{}" not in text


def test_the_readable_text_is_bounded():
    from gpx_to_trip.constants.network import MAX_TEXT_CHARS
    from gpx_to_trip.prefetch_page import page_text

    text = page_text("".join(f"<p>line {i}</p>" for i in range(20_000)), "https://e.pl")

    assert len(text) <= MAX_TEXT_CHARS + 40
    assert text.endswith("[cut: the page continues]")
