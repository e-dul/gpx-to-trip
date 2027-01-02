"""Whether the lines a worker quoted stand in the pages it cites: a set of worker trials or a run, read after it.

    uv run python scripts/measure/quote_check.py T/results                # counts the pages it would ask for, sends nothing
    uv run python scripts/measure/quote_check.py T/results --send [--json]
    uv run python scripts/measure/quote_check.py runs/RUN [--send] [--json]

A worker reads a fetched page through a summary, so a line it quotes may be the
summary's wording. T is a trial directory (testing § 7), its set already run by
`worker_trial.py`; each trial's sources are read from its kept run, and the
summaries from its session's transcript. A folder with a `manifest.json` is a
run: its workers' results are found by its briefs, and its transcript by the
session its manifest names. A quote is what stands between « and »
in a source's `claim` or `limitations`. Each is looked for in:

- **the page's own text**: the run's text file for a page the brief prefetched,
  else the page asked for again now and stripped as the prefetch strips it,
  but whole, where the prefetch cuts a long one;
- **what the worker read**: the fetch's summary, or the search results naming
  the page where it never fetched it.

and is then `page` (in the page's own text), `summary` (only in what the worker
read), `nowhere`, or `unknown`: the page did not answer, is no HTML, or was cut
or misread before the quote was found. Run it the same day as the set, since a
page changes. Only words and figures are compared, in order: case, accents,
punctuation and dashes are left out, since a worker may write Polish without its
accents, so «9.00–17.00» matches "9:00 - 17:00". An ellipsis
splits a quote, and every part must be found.

Whether a quoted line *settles* its claim is not judged: each is printed beside
its source for a reader. `settled` counts the trial's own source records that an
answered claim cites, and how many of them carry a quote.

Pages are asked for through `asking.Asker`, once each, and kept in
`T/results/pages`, or beside a run in `runs/RUN-quotes/`, since a closed run is
not written into; so the same command asks only for what is left.

Exit codes: 0 printed; 1 the folder holds no trial, a trial's files are
missing, or a run names no session or its transcript is gone; 2 pages left
without an answer.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.error
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from gpx_to_trip.constants.network import MAX_BODY_BYTES
from gpx_to_trip.prefetch.page import page_text
from gpx_to_trip.runs import open_run
from gpx_to_trip.utils.text import fold
from gpx_to_trip_tools.asking import Asker, Stopped, Unanswered, contact_note
from gpx_to_trip_tools.run_benchmark import _page
from gpx_to_trip_tools.transcript_stats import _entries, _text, _uses
from gpx_to_trip_tools.worker_trial import PROJECTS, _project_folder

QUOTE = re.compile(r"«([^»]+)»")
ELLIPSIS = re.compile(r"\[?(?:…|\.{3})\]?")
LINK = re.compile(r"\[([^\]]*)\]\([^)\s]*\)|<https?://[^>]*>")
CUT = "[cut: the page continues]"
ANSWERED = ("confirmed", "lead", "contradicted", "not_applicable")
VERDICTS = ("page", "summary", "nowhere", "unknown")


@dataclass
class Cited:
    """One source record a worker wrote, with what it read of the page."""

    trial: str
    id: str
    url: str | None
    settles: bool
    quotes: list[str]
    # How the worker read it: `prefetched`, `fetch`, `search`, or None where no call names it.
    read: str | None
    seen: str = ""
    text_file: Path | None = None
    found: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Page:
    """A page's own text; ``whole`` is False where a quote missing from it proves nothing."""

    text: str
    whole: bool


def words(text: str) -> str:
    """The text's words and figures in order, case, accents and punctuation dropped, padded by spaces."""
    plain = fold(LINK.sub(lambda m: m[1] or " ", text))
    return f" {' '.join(re.findall(r'[^\W_]+', plain))} "


def holds(text: str, quote: str) -> bool:
    """Every part of ``quote``, split at an ellipsis, stands in ``text``."""
    parts = [w for part in ELLIPSIS.split(quote) if (w := words(part)).strip()]
    inside = words(text)
    return bool(parts) and all(part in inside for part in parts)


def verdict(quote: str, page: Page | None, seen: str) -> str:
    if page and holds(page.text, quote):
        return "page"
    if page is None or not page.whole:
        return "unknown"
    return "summary" if holds(seen, quote) else "nowhere"


def calls_read(transcript: Path, brief: str) -> tuple[dict[str, str], list[str]]:
    """What the brief's worker was given: each fetched page's summaries, and the search results."""
    fetched: dict[str, str] = {}
    searches: list[str] = []
    for path in sorted((transcript.with_suffix("") / "subagents").glob("agent-*.jsonl")):
        if brief not in path.read_text(encoding="utf-8"):
            continue
        uses: dict[str, dict] = {}
        for _, entry in _entries(path):
            uses |= {u["id"]: u for u in _uses(entry)}
            content = (entry.get("message") or {}).get("content")
            for block in content if isinstance(content, list) else []:
                if not isinstance(block, dict) or block.get("type") != "tool_result":
                    continue
                use = uses.get(str(block.get("tool_use_id"))) or {}
                said = _text(block.get("content"))
                if use.get("name") == "WebFetch":
                    key = _page(str(use["input"].get("url")))
                    fetched[key] = f"{fetched.get(key, '')}\n{said}"
                elif use.get("name") == "WebSearch":
                    searches.append(said)
    return fetched, searches


def cited_in(result: dict, brief: dict, run: Path, trial: str, read: tuple) -> list[Cited]:
    """Each source the worker wrote, with its quotes and what the worker read of it."""
    fetched, searches = read
    settling = {
        i
        for c in result.get("candidates") or []
        for claim in (c.get("claims") or {}).values()
        if claim.get("status") in ANSWERED
        for i in claim.get("source_ids") or []
    }
    texts = {
        p.get("source_id"): run / p["text"]
        for c in brief.get("candidates") or []
        for p in c.get("prefetched") or []
        if p.get("text")
    }
    out = []
    for source in result.get("sources") or []:
        url = source.get("url")
        said = " ".join(str(source.get(k) or "") for k in ("claim", "limitations"))
        cited = Cited(trial, source["id"], url, source["id"] in settling, QUOTE.findall(said), None)
        naming = [s for s in searches if url and url in s]
        if source["id"] in texts:
            cited.read, cited.text_file = "prefetched", texts[source["id"]]
        elif url and _page(url) in fetched:
            cited.read, cited.seen = "fetch", fetched[_page(url)]
        elif naming:
            cited.read, cited.seen = "search", "\n".join(naming)
        out.append(cited)
    return out


def trials_in(results: Path, projects: Path = PROJECTS) -> list[Cited]:
    """Every source of every trial in ``results``; a ValueError where there is none to read."""
    records = sorted(results.glob("worker-*-trial-*.json"))
    if not records:
        raise ValueError(f"{results} holds no worker trial")
    out = []
    for path in records:
        record = json.loads(path.read_text(encoding="utf-8"))
        kept = list((results / "runs").glob(f"*-{record['trial']}-{record['run']}"))
        folder = projects / _project_folder(results.resolve().parent / "repo")
        transcript = folder / f"{record['session']}.jsonl"
        if len(kept) != 1 or not transcript.is_file():
            raise ValueError(f"{path.name}: its run or its transcript is missing")
        brief = json.loads((kept[0] / record["brief"]).read_text(encoding="utf-8"))
        inbox = kept[0] / "workers" / "inbox" / Path(brief["output_path"]).name
        if not inbox.is_file():
            print(f"{path.stem}: the worker wrote no result", file=sys.stderr)
            continue
        result = json.loads(inbox.read_text(encoding="utf-8"))
        read = calls_read(transcript, record["brief"])
        out += cited_in(result, brief, kept[0], path.stem.removeprefix("worker-"), read)
    return out


def run_sources(run: Path, projects: Path = PROJECTS) -> list[Cited]:
    """Every source of every worker of a run; a ValueError where they cannot be read.

    The session is looked for in every project's folder, since a run may have
    been planned from another checkout.
    """
    session = json.loads((run / "manifest.json").read_text(encoding="utf-8")).get("planner_session")
    if not session:
        raise ValueError(f"{run.name}: its manifest names no session")
    transcript = next(iter(projects.glob(f"*/{session}.jsonl")), None)
    if transcript is None:
        raise ValueError(f"{run.name}: the transcript of its session {session} is gone")
    out = []
    for row in open_run(run).documents("brief"):
        brief = json.loads((run / row["path"]).read_text(encoding="utf-8"))
        worker = Path(brief["output_path"]).stem
        inbox = run / "workers" / "inbox" / Path(brief["output_path"]).name
        if not inbox.is_file():
            print(f"{worker}: the worker wrote no result", file=sys.stderr)
            continue
        result = json.loads(inbox.read_text(encoding="utf-8"))
        # Named with its run: a session may hold two, each with such a brief.
        read = calls_read(transcript, f"{run.name}/{row['path']}")
        out += cited_in(result, brief, run, worker, read)
    return out


def page_path(pages: Path, url: str) -> Path:
    return pages / f"{hashlib.sha256(url.encode()).hexdigest()[:16]}.json"


def ask(url: str, asker: Asker) -> dict[str, Any] | None:
    """The page's answer as it is kept, an HTTP error included; None where none came."""
    try:
        status, kind, body = asker.page(url)
    except urllib.error.HTTPError as error:
        status, kind, body = error.code, "", ""
    except Stopped:
        raise
    except (Unanswered, OSError, ValueError) as error:
        print(f"quote_check: {url}: {error}", file=sys.stderr)
        return None
    return {"url": url, "status": status, "content_type": kind, "body": body}


def own_text(source: Cited, pages: Path) -> Page | None:
    """The page's own text; None where there is none to compare with."""
    if source.text_file is not None:
        if not source.text_file.is_file():
            return None
        text = source.text_file.read_text(encoding="utf-8")
        return Page(text, CUT not in text)
    path = page_path(pages, source.url) if source.url else None
    if path is None or not path.is_file():
        return None
    kept = json.loads(path.read_text(encoding="utf-8"))
    if kept["status"] >= 400 or "html" not in kept["content_type"]:
        return None
    text = page_text(kept["body"], kept["url"], limit=None)
    misread = not text.strip() or "\ufffd" in text
    return Page(text, not misread and len(kept["body"]) < MAX_BODY_BYTES)


def report(sources: list[Cited]) -> str:
    """The counts per case, then every quote with its source."""
    lines = [
        "| Case | Sources | Settling a claim | of them quoted | Quotes | "
        + " | ".join(VERDICTS)
        + " |",
        "|---|---|---|---|---|" + "---|" * len(VERDICTS),
    ]
    cases: dict[str, list[Cited]] = {}
    for source in sources:
        # A trial's case is its name less its number; a run's worker is its own case.
        cases.setdefault(source.trial.partition("-trial-")[0], []).append(source)
    for case, held in cases.items():
        settling = [s for s in held if s.settles]
        count = Counter(v for s in held for v in s.found.values())
        row = [
            case,
            len(held),
            len(settling),
            sum(bool(s.quotes) for s in settling),
            sum(count.values()),
            *(count[v] for v in VERDICTS),
        ]
        lines.append("| " + " | ".join(map(str, row)) + " |")
    for source in sources:
        lines += ["", f"{source.trial} {source.id} ({source.read or 'no call names it'})"]
        lines.append(f"  {source.url}")
        lines += [f"  {v}: «{q}»" for q, v in source.found.items()] or ["  no quote"]
    return "\n".join(lines)


def main(argv: list[str], asker: Asker | None = None, projects: Path = PROJECTS) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument(
        "results", type=Path, help="A trial directory's results folder, or a run's folder."
    )
    parser.add_argument("--send", action="store_true", help="Ask for the pages not yet kept.")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    is_run = (args.results / "manifest.json").is_file()
    try:
        sources = (run_sources if is_run else trials_in)(args.results, projects)
    except (OSError, ValueError, KeyError) as error:
        print(f"quote_check: {error}", file=sys.stderr)
        return 1
    folder = args.results.resolve()
    pages = folder.with_name(f"{folder.name}-quotes") if is_run else folder / "pages"
    wanted = dict.fromkeys(s.url for s in sources if s.quotes and s.url and not s.text_file)
    left = [url for url in wanted if not page_path(pages, url).exists()]
    if left and not args.send:
        print(f"{len(left)} pages to ask for{contact_note()}")
        print("\n".join(f"- {url}" for url in left))
        print("Nothing sent. --send sends them.")
        return 0
    if left:
        asker = asker or Asker()
        pages.mkdir(exist_ok=True)
        for url in left:
            try:
                answer = ask(url, asker)
            except Stopped as stop:
                print(f"quote_check: stopped: {stop}", file=sys.stderr)
                break
            if answer is not None:
                page_path(pages, url).write_text(json.dumps(answer, ensure_ascii=False), "utf-8")
    for source in sources:
        page = own_text(source, pages)
        source.found = {q: verdict(q, page, source.seen) for q in source.quotes}
    if args.json:
        print(json.dumps([asdict(s) for s in sources], ensure_ascii=False, default=str))
    else:
        print(report(sources))
    return 2 if any(not page_path(pages, url).exists() for url in left) else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
