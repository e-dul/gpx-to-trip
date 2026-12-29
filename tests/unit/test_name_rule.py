"""The name rule: whether a title names the place a name names (D-80, D-78)."""

from __future__ import annotations

import pytest

from gpx_to_trip.constants.stops import DEFAULT_PICKS
from gpx_to_trip.name_rule import name_match, picks_reach


@pytest.mark.parametrize(
    ("name", "title", "verdict"),
    [
        # The sweep of 2026-12-04: the right articles.
        ("Przełęcz Wilcza", "Przełęcz Wilcza", None),
        ("Pałac Pieszyce", "Zamek w Pieszycach", None),
        ("Pałac w Suchej Wielkiej", "Pałac w Suchej Wielkiej", None),
        ('Fort "Ostróg"', "Ostróg (góra)", None),
        ("Pałac Kisslingów w Czachowie", "Pałac w Czachowie", None),
        # The wrong ones, and a castle that is not the tower's.
        ("Wiszący wiadukt", "Przełęcz Srebrna", "no_shared_word"),
        (
            "Lapidarium",
            "Kościół Świętych Apostołów Piotra i Pawła w Srebrnej Górze",
            "no_shared_word",
        ),
        ("Baszta", "Zamek w Żmigrodzie", "no_shared_word"),
        # A town shared is not enough where both say which place they are.
        ("Kościół Pokoju w Świdnicy", "Kościół św. Antoniego w Świdnicy", "no_shared_word"),
        (
            "Stara synagoga w Świdnicy",
            "Zespół poklasztorny urszulanek w Świdnicy",
            "no_shared_word",
        ),
        ("Pałac Nowizna", "Kościół Najświętszego Serca Pana Jezusa w Nowiźnie", "no_shared_word"),
        # A town-only match needs a kind in common.
        ("Dwór w Kaszycach Milickich", "Kaszyce Milickie", "no_shared_word"),
        # A parish's and a settlement's article are never a sight's.
        ("Kościół Pokoju w Świdnicy", "Parafia św. Antoniego z Padwy w Świdnicy", "parish"),
        ("Pałac w Skarszynie", "Skarszyn (gmina)", "settlement"),
        ("Grodzisko Szarzyna", "Szarzyna", "settlement"),
    ],
)
def test_the_name_rule_takes_an_article_only_by_a_word_of_the_name(name, title, verdict):
    assert name_match(name, title) == verdict


def test_the_picks_are_the_quota_or_the_default_budgets():
    assert picks_reach(5) == 5
    assert picks_reach(None) == DEFAULT_PICKS
