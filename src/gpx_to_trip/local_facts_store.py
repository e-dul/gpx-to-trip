"""The store of local facts as package data: reading it, and a proposal's way into it (D-101).

One file per country, ``data/local-facts/<CC>.json``, read with
``importlib.resources`` so an installed package reads the same files as a
checkout. Nothing in a run writes it (D-06d). The extraction's facts reach it
in two steps: ``label`` sets each proposed fact against the store -- new,
held, or a conflict -- and ``write_proposal`` writes them for review, outside
the package; ``merge`` then adds the new ones, refusing while any conflicts,
and ``write_store`` writes the checkout's file. The one module that reads or
writes these files.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from dataclasses import dataclass
from functools import cache
from importlib import resources
from pathlib import Path
from typing import Any, Literal

from gpx_to_trip.models.country_facts import CountryFacts, DateList, TradingBan, YearFacts
from gpx_to_trip.output import dumps

__all__ = [
    "DEFAULT_PROPOSALS_DIR",
    "STORE",
    "Label",
    "label",
    "load",
    "merge",
    "read_json",
    "store_countries",
    "store_file",
    "unquoted",
    "write_proposal",
    "write_store",
]

# Where the store is, inside the package.
STORE = "data/local-facts"


def store_countries() -> list[str]:
    """The countries the store holds a file for."""
    folder = resources.files("gpx_to_trip").joinpath(STORE)
    if not folder.is_dir():
        return []
    return sorted(p.name[:-5] for p in folder.iterdir() if p.name.endswith(".json"))


@cache
def load(country: str) -> CountryFacts | None:
    """The country's file of the store, or None where it holds none."""
    path = resources.files("gpx_to_trip").joinpath(STORE, f"{country}.json")
    if not path.is_file():
        return None
    return CountryFacts.model_validate(json.loads(path.read_text(encoding="utf-8")))


# Where save-local-facts writes a proposal by default: beside `runs/`, in the
# directory a command starts from, never in the package: a proposal is no data
# any run reads (D-101).
DEFAULT_PROPOSALS_DIR = "local-facts-proposals"

Status = Literal["new", "held", "conflict"]


@dataclass(frozen=True)
class Label:
    """What one proposed fact is against the store: new, already held, or a conflict, and why."""

    path: str
    status: Status
    reason: str

    def to_dict(self) -> dict[str, str]:
        return {"path": self.path, "status": self.status, "reason": self.reason}


def unquoted(proposal: CountryFacts) -> list[str]:
    """The proposed facts whose source carries no words of the page: a reviewer cannot check them."""
    missing = []
    rule = proposal.rules.trading_ban
    if rule is not None and not (rule.source.quote or "").strip():
        missing.append("rules.trading_ban")
    for year, held in proposal.years.items():
        for kind, dates in _lists(held):
            for fact in dates.dates:
                if not (fact.source.quote or "").strip():
                    missing.append(f"years.{year}.{kind}.{fact.date}")
            if (
                dates.complete_source is not None
                and not (dates.complete_source.quote or "").strip()
            ):
                missing.append(f"years.{year}.{kind}.complete")
    for brand, chain in proposal.chains.items():
        for fact in chain.facts:
            if not (fact.source.quote or "").strip():
                missing.append(f"chains.{brand}: {fact.statement}")
    return missing


def _lists(year: YearFacts) -> list[tuple[str, DateList]]:
    return [
        (kind, held)
        for kind in ("public_holidays", "trading_sundays", "early_closing")
        if (held := getattr(year, kind)) is not None
    ]


def label(proposal: CountryFacts, store: CountryFacts | None) -> list[Label]:
    """Each proposed fact against the store (D-101).

    - **The trading rule**: new where none is held, held where the same tags,
      days and exceptions are, else a conflict.
    - **A date**: held where the list holds it under the same name (or either
      names none), a conflict under another name; absent, new, unless the held
      list is complete, whose page says it is not one: a conflict.
    - **A list made complete**: every held date must be on it, else a
      conflict; held where the held list is complete already, else new.
    - **A chain**: a fact new unless the same statement from the same page is
      held; a different ``brand_wikidata`` from the held one is a conflict.

    Never a replacement: a conflict is the owner's to settle.
    """
    out: list[Label] = []
    rule, held_rule = proposal.rules.trading_ban, store.rules.trading_ban if store else None
    if rule is not None:
        if held_rule is None:
            out.append(
                Label(
                    "rules.trading_ban",
                    "new",
                    f"{proposal.country}'s trading ban ({_rule_words(rule)}). The store holds no "
                    "trading rule for it yet; merging adds this one.",
                )
            )
        elif _same_rule(rule, held_rule):
            out.append(
                Label(
                    "rules.trading_ban",
                    "held",
                    f"{proposal.country}'s trading ban ({_rule_words(rule)}). The store already "
                    "holds the same rule; merging skips it.",
                )
            )
        else:
            out.append(
                Label(
                    "rules.trading_ban",
                    "conflict",
                    f"The proposed trading ban ({_rule_words(rule)}) differs from the one the "
                    f"store holds ({_rule_words(held_rule)}, from {held_rule.source.url}). "
                    "Settle which is right; the merge refuses until then.",
                )
            )
    for year, proposed in proposal.years.items():
        held_year = store.years.get(year) if store else None
        for kind, dates in _lists(proposed):
            held = getattr(held_year, kind) if held_year is not None else None
            out += _label_list(f"years.{year}.{kind}", dates, held)
    for brand, chain in proposal.chains.items():
        held_chain = store.chains.get(brand) if store else None
        where = f"chains.{brand}"
        if chain.brand_wikidata is not None:
            held_id = held_chain.brand_wikidata if held_chain else None
            if held_id is None:
                out.append(
                    Label(
                        f"{where}.brand_wikidata",
                        "new",
                        f"{brand} is identified as Wikidata {chain.brand_wikidata}, as OSM maps "
                        "it. The store has no id for it yet; merging adds it.",
                    )
                )
            elif held_id == chain.brand_wikidata:
                out.append(
                    Label(
                        f"{where}.brand_wikidata",
                        "held",
                        f"{brand} is already identified as Wikidata {held_id}; merging skips it.",
                    )
                )
            else:
                out.append(
                    Label(
                        f"{where}.brand_wikidata",
                        "conflict",
                        f"The store identifies {brand} as Wikidata {held_id}, not "
                        f"{chain.brand_wikidata}: two chains, or one id wrong. Settle it; the "
                        "merge refuses until then.",
                    )
                )
        held_facts = {
            (f.statement, str(f.source.url)) for f in (held_chain.facts if held_chain else [])
        }
        for fact in chain.facts:
            same = (fact.statement, str(fact.source.url)) in held_facts
            out.append(
                Label(
                    f"{where}: {fact.statement}",
                    "held" if same else "new",
                    (
                        f"The store already holds this about {brand}, from the same page; "
                        "merging skips it."
                        if same
                        else f"A lead about every {brand} shop, from {fact.source.url}. The "
                        "store does not hold it; merging adds it."
                    ),
                )
            )
    return out


def _same_rule(one: TradingBan, other: TradingBan) -> bool:
    return (set(one.covers), set(one.days), list(one.exceptions)) == (
        set(other.covers),
        set(other.days),
        list(other.exceptions),
    )


_KIND_WORDS = {
    "public_holidays": "public holidays",
    "trading_sundays": "trading Sundays",
    "early_closing": "early closings",
}


def _day(day: dt.date) -> str:
    return day.strftime("%a %d %b %Y").replace(" 0", " ")


def _named(name: str | None) -> str:
    return f" ({name})" if name else ""


def _rule_words(rule: TradingBan) -> str:
    days = ", and on ".join(
        {"sunday": "Sundays other than trading Sundays", "public_holiday": "public holidays"}[d]
        for d in rule.days
    )
    return f"closes {', '.join(rule.covers)} on {days}"


def _label_list(where: str, proposed: DateList, held: DateList | None) -> list[Label]:
    _, year, kind = where.split(".")
    what = f"{year} {_KIND_WORDS[kind]}"
    out: list[Label] = []
    by_date = {fact.date: fact for fact in held.dates} if held else {}
    for fact in proposed.dates:
        path = f"{where}.{fact.date}"
        known = by_date.get(fact.date)
        if known is not None:
            if fact.name and known.name and fact.name != known.name:
                out.append(
                    Label(
                        path,
                        "conflict",
                        f"{_day(fact.date)} is in the store's {what} as {known.name!r}; the "
                        f"proposal names it {fact.name!r}. Settle the name; the merge refuses "
                        "until then.",
                    )
                )
            else:
                out.append(
                    Label(
                        path,
                        "held",
                        f"{_day(fact.date)}{_named(fact.name)} is already in the store's {what}; "
                        "merging skips it.",
                    )
                )
        elif held is not None and held.complete:
            page = held.complete_source.url if held.complete_source else "its page"
            out.append(
                Label(
                    path,
                    "conflict",
                    f"{_day(fact.date)}{_named(fact.name)} is not in the store's {what}, and "
                    f"that list is the whole year's ({page}), which says it is not one. Check "
                    "both pages; the merge refuses until it is settled.",
                )
            )
        else:
            out.append(
                Label(
                    path,
                    "new",
                    f"{_day(fact.date)}{_named(fact.name)}: not yet in the store's {what}; "
                    "merging adds it.",
                )
            )
    if proposed.complete:
        missing = sorted(set(by_date) - {fact.date for fact in proposed.dates})
        path = f"{where}.complete"
        if missing:
            out.append(
                Label(
                    path,
                    "conflict",
                    f"The proposal gives its {what} as the whole year's, yet leaves out "
                    + ", ".join(_day(day) for day in missing)
                    + ", which the store holds. Check both pages; the merge refuses until it is "
                    "settled.",
                )
            )
        elif held is not None and held.complete:
            out.append(
                Label(
                    path,
                    "held",
                    f"The store's {what} is already the whole year's; merging changes nothing.",
                )
            )
        else:
            out.append(
                Label(
                    path,
                    "new",
                    f"The page lists every one of the {what}, so a date not on it is known "
                    "not to be one. Merging marks the list complete.",
                )
            )
    return out


def merge(proposal: CountryFacts, store: CountryFacts | None) -> CountryFacts:
    """The store with the proposal's new facts added; a ValueError where any fact conflicts."""
    labels = label(proposal, store)
    conflicts = [entry for entry in labels if entry.status == "conflict"]
    if conflicts:
        raise ValueError(
            "the proposal conflicts with the store at "
            + ", ".join(entry.path for entry in conflicts)
        )
    merged = (
        store.model_dump(mode="json")
        if store is not None
        else {"country": proposal.country, "rules": {}, "years": {}, "chains": {}}
    )
    if proposal.rules.trading_ban is not None and merged["rules"].get("trading_ban") is None:
        merged["rules"]["trading_ban"] = proposal.rules.trading_ban.model_dump(mode="json")
    for year, proposed in proposal.years.items():
        into = merged["years"].setdefault(year, {})
        for kind, dates in _lists(proposed):
            held = into.get(kind) or {"dates": [], "complete": False, "complete_source": None}
            have = {fact["date"] for fact in held["dates"]}
            held["dates"] += [
                fact.model_dump(mode="json")
                for fact in dates.dates
                if fact.date.isoformat() not in have
            ]
            held["dates"].sort(key=lambda fact: fact["date"])
            if dates.complete and not held["complete"]:
                held["complete"] = True
                held["complete_source"] = dates.complete_source.model_dump(mode="json")
            into[kind] = held
    for brand, chain in proposal.chains.items():
        held = merged["chains"].setdefault(brand, {"brand_wikidata": None, "facts": []})
        if held.get("brand_wikidata") is None and chain.brand_wikidata is not None:
            held["brand_wikidata"] = chain.brand_wikidata
        have = {(fact["statement"], fact["source"]["url"]) for fact in held["facts"]}
        held["facts"] += [
            fact.model_dump(mode="json")
            for fact in chain.facts
            if (fact.statement, str(fact.source.url)) not in have
        ]
    return CountryFacts.model_validate(merged)


def write_proposal(document: dict[str, Any], country: str, directory: str | Path) -> Path:
    """The proposal at ``<directory>/<CC>-<NNN>.json``, numbered after the ones already there."""
    folder = Path(directory)
    folder.mkdir(parents=True, exist_ok=True)
    taken = [
        int(p.stem.rsplit("-", 1)[1])
        for p in folder.glob(f"{country}-*.json")
        if p.stem.rsplit("-", 1)[1].isdigit()
    ]
    path = folder / f"{country}-{max(taken, default=0) + 1:03d}.json"
    path.write_text(dumps(document) + "\n", encoding="utf-8")
    return path


def read_json(path: str | Path) -> Any:
    """A draft or a proposal, as JSON."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def store_file(country: str) -> Path | None:
    """Where the country's file of the store is written, or None where this is no checkout.

    The store is package data: only a checkout's copy may change, never an
    installed package's (D-101).
    """
    folder = Path(str(resources.files("gpx_to_trip"))) / STORE
    package = folder.parent.parent
    if "site-packages" in package.parts or not os.access(package, os.W_OK):
        return None
    return folder / f"{country}.json"


def write_store(facts: CountryFacts) -> Path:
    """Write the country's file of the store; a ValueError where this is no checkout."""
    path = store_file(facts.country)
    if path is None:
        raise ValueError("the store of local facts is changed in a checkout only")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        dumps(facts.model_dump(mode="json", exclude_none=True)) + "\n", encoding="utf-8"
    )
    load.cache_clear()
    return path
