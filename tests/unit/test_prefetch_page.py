"""What the prefetch reads of a page: its readable text and links (D-80)."""

from __future__ import annotations

from gpx_to_trip.prefetch.page import _first_line, _Head


def test_a_website_is_kept_as_its_readable_text_and_links():
    from gpx_to_trip.prefetch.page import page_text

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
    from gpx_to_trip.prefetch.page import page_text

    text = page_text("".join(f"<p>line {i}</p>" for i in range(20_000)), "https://e.pl")

    assert len(text) <= MAX_TEXT_CHARS + 40
    assert text.endswith("[cut: the page continues]")


def test_a_first_line_is_the_extract_unsplit_and_a_long_one_cut_at_a_word():
    """No sentence is split out: a period ends «św.» as often as a sentence."""
    short = "Kościół św. Krzyża – kościół, który stał w Głogowie. Rozebrany w latach 60."
    long = "Ratusz z 2. połowy XIX wieku w Nowym Targu, " * 10

    assert _first_line(short) == short
    cut = _first_line(long)
    assert cut.endswith("…") and len(cut) <= 301
    assert long.startswith(cut[:-1])
    assert cut[-2] != " " and not cut[:-1].endswith(",")


def test_a_pages_title_is_its_own_and_not_its_icons():
    page = (
        "<html><head><title>Barbakan</title></head><body>"
        "<svg><title>Bilety online</title></svg><svg><title>Facebook</title></svg></body></html>"
    )
    head = _Head()

    head.feed(page)

    assert head.title == "Barbakan"


def test_a_page_with_no_title_of_its_own_takes_no_icons():
    head = _Head()

    head.feed("<body><svg><title>Facebook</title></svg><p>Barbakan</p></body>")

    assert head.title is None
