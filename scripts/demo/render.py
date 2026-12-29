"""The recording: a GIF rendered from a run's session transcript and its rider pages.

    uv run python scripts/demo/render.py CUT.json --transcript SESSION.jsonl --run runs/RUN
        [--out GIF] [--frames DIR] [--check]

A development script, never a test. The cut list (JSON) is the edit: each beat
names the transcript events it shows, its caption, how long it is held, and
the page beside it, or is a card of its own. The script renders exactly that, so a recut is an edit
of the cut list, and costs no model call.

**Events** are read from the main chain of the transcript, in order:

- `command`: the `/plan-trip` call as the rider typed it, the Claude Code
  entry point;
- `skill`: the harness loading the skill that command starts, shown as one line;
- `rider` and `planner`: what each wrote, read as
  `scripts/runtime/export_dialogue.py` reads the dialogue;
- `call`: a tool call of the planner's, by its tool and a one-line summary
  (a shell command without its `export PATH=…;` (or `&&`) and `uv run` prefix; an
  `Agent` launch by the worker's type and description).

A cut list's event names `who` and a phrase its text `has`; a phrase matching
no event of that kind, or more than one, is refused, the beat named. A
message is shown whole or by `keep`, the phrases of the lines kept, each run
of lines left out shown as «…». A caption's time is the span of the beat's
events in the transcript, first to last.

**The page beside** a beat, under a line naming it, is the rider page of a
report version, or, where the beat names none, the track before planning:
its map and height profile in one line, with no day or stop, named from the
run's first discovery pass as the report's maps are. A page is shown

- `{"version": N}`: at its top;
- `{"version": N, "at": phrase}`: scrolled so the first text holding the
  phrase is at the top;
- `{"split": N}`: not a page but plan version N's days as the report's trip
  map draws them, coloured and named, with no stop: the split before stops;
- `{"version": N, "at": phrase}` on a phrase inside a table: the table's head
  at the top;
- `{"version": N, "through": phrase, "steps": K}`: scrolled from its top in K
  even steps until the section the phrase heads has ended at the pane's foot,
  held `PAUSE_S` where it starts and where it stops.

A beat's `page` is one of these or a list of them, shown in turn: its events
build up beside the first, the rest follow, the beat's time shared among
all. A card may name a page too: the card then fills the left pane.

**Redaction** is one rule over the text a frame shows and the page beside it:
a path under a directory the session ran in (the records' `cwd`) is rewritten
relative to it; then text still holding a home directory, a `/tmp/` path, an
e-mail address or a `GPX_TO_TRIP_*` variable with a value is refused, the
event and the match named, and nothing is rendered. The harness's own records
(the skill's text, the session context, task notifications) are never shown.

**Rendering** writes each frame as an HTML page (the transcript pane on the
left, the rider page in a frame on the right, the label above, the caption
below), screenshots it in headless Chrome at 1280×720, and joins the frames
with ffmpeg into a GIF at 10 fps with a 128-colour palette. `--check` stops
before the browser: it prints each beat's events and caption.

Exit codes: 0 rendered (or checked); 1 not, the reason on stderr.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from markdown_it import MarkdownIt

from gpx_to_trip.models.plan import Plan
from gpx_to_trip.report.map import report_maps, track_profile
from gpx_to_trip.report.profile import profile_svg
from gpx_to_trip.report.svg import map_svg


def _script(path: str):
    """Another script, by its path under `scripts/` without `.py`."""
    name = path.rsplit("/", 1)[-1]
    if name in sys.modules:
        return sys.modules[name]
    file = Path(__file__).resolve().parents[1] / f"{path}.py"
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


export_dialogue = _script("runtime/export_dialogue")
pages = _script("inspect/pages")
dev_page = _script("inspect/dev_page")

WIDTH, HEIGHT = 1280, 720
FPS = 10
COLOURS = 128
ELIDED = "«…»"
# The line above a split's map.
SPLIT_LINE = "The days as the nights split them, before their stops"
# How long a scroll holds where it starts and where it stops.
PAUSE_S = 1.0
KINDS = ("command", "skill", "rider", "planner", "call")
SKILL_LOADED = "Base directory for this skill:"
_SKILL_NAME = re.compile(r"/skills/([\w-]+)")
_SHELL_PREFIX = re.compile(r"^(?:export PATH=\S+\s*(?:;|&&)\s*)?(?:uv run\s+)?")

# What may not reach a frame once the session's own directories are made relative.
REFUSED = {
    "a home directory": re.compile(r"/home/[^\s/]+|/Users/[^\s/]+|/root/|~/"),
    "a /tmp/ path": re.compile(r"/tmp/"),
    "an e-mail address": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    "a variable's value": re.compile(r"GPX_TO_TRIP_\w+\s*=\s*\S+"),
}


class CutError(ValueError):
    """The cut list cannot be rendered as written; the message names where."""


@dataclass(frozen=True)
class Event:
    who: str
    text: str
    at: datetime | None
    index: int


@dataclass
class Beat:
    caption: str
    hold_s: float
    shown: list[tuple[Event, str]] = field(default_factory=list)
    page: dict | None = None
    card: str | None = None

    @property
    def seconds(self) -> float | None:
        """The span of the beat's events in the transcript, first to last."""
        times = [e.at for e, _ in self.shown if e.at is not None]
        return (max(times) - min(times)).total_seconds() if len(times) > 1 else None


def _instant(record: dict) -> datetime | None:
    try:
        return datetime.fromisoformat(str(record["timestamp"]))
    except (KeyError, ValueError):
        return None


def _call_text(use: dict) -> str:
    tool, given = use.get("name", ""), use.get("input") or {}
    if tool == "Bash":
        command = str(given.get("command", "")).strip().splitlines()[0]
        return f"Bash({_SHELL_PREFIX.sub('', command)})"
    if tool == "Agent":
        return f"Agent({given.get('subagent_type', '')}: {given.get('description', '')})"
    summary = given.get("file_path") or given.get("query") or given.get("url")
    return f"{tool}({summary})" if summary else tool


def read(transcript: Path) -> tuple[list[Event], set[str]]:
    """The main chain's events in order, and the directories the session ran in."""
    events: list[Event] = []
    roots: set[str] = set()
    for line in transcript.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        if not isinstance(record, dict) or record.get("isSidechain"):
            continue
        if record.get("cwd"):
            roots.add(str(record["cwd"]).rstrip("/"))
        kind, at = record.get("type"), _instant(record)

        def add(who: str, text: str, at: datetime | None = at) -> None:
            events.append(Event(who, text, at, len(events)))

        if kind == "user" and record.get("isMeta"):
            for text in export_dialogue._blocks((record.get("message") or {}).get("content")):
                if text.startswith(SKILL_LOADED) and (name := _SKILL_NAME.search(text)):
                    add("skill", f"Skill {name[1]} started")
            continue
        if kind == "user":
            raw = "\n".join(export_dialogue._blocks((record.get("message") or {}).get("content")))
            for text in export_dialogue._rider_texts(record):
                if export_dialogue.INVOKED in raw:
                    add("command", f"/plan-trip {text.strip()}")
                else:
                    add("rider", text)
        elif kind == "attachment":
            for text in export_dialogue._rider_texts(record):
                add("rider", text)
        elif kind == "assistant":
            for text in export_dialogue._planner_texts(record):
                add("planner", text)
            content = (record.get("message") or {}).get("content")
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    add("call", _call_text(block))
    return events, roots


def excerpt(text: str, keep: list[str] | None) -> str:
    """The lines holding any of ``keep``, and the blank lines between them.

    A table's row kept brings its header and delimiter rows, so the table is
    drawn and a cut list names only the rows it wants. Each run of lines left
    out is one «…» paragraph; rows left out of a table are one «…» after it,
    so the table stays whole.
    """
    if not keep:
        return text.strip()
    lines = text.strip().splitlines()
    missing = [p for p in keep if not any(p in line for line in lines)]
    if missing:
        raise CutError(f"keep phrases in no line: {missing}")
    kept = [bool(line.strip()) and any(phrase in line for phrase in keep) for line in lines]
    for start, line in enumerate(lines):
        if not line.startswith("|") or (start and lines[start - 1].startswith("|")):
            continue
        end = start
        while end < len(lines) and lines[end].startswith("|"):
            end += 1
        if any(kept[start + 2 : end]):
            kept[start] = kept[start + 1] = True
    out: list[str] = []
    gap = owed = False
    for line, keeping in zip(lines, kept, strict=True):
        if not line.strip() and gap:
            continue
        if line.strip() and not keeping:
            gap = True
            continue
        row = line.startswith("|")
        if gap and row and out[-1:] and out[-1].startswith("|"):
            owed = True
        elif gap or (owed and not row):
            out += ["", ELIDED, ""]
            owed = False
        gap = False
        out.append(line)
    if gap or owed:
        out += ["", ELIDED]
    collapsed: list[str] = []
    for line in out:
        if line == ELIDED and ELIDED in collapsed[-2:]:
            continue
        if line.strip() or (collapsed and collapsed[-1].strip()):
            collapsed.append(line)
    return "\n".join(collapsed).strip()


def redact(text: str, roots: set[str]) -> str:
    """``text`` with the session's directories made relative; refused if more remains."""
    for root in sorted(roots, key=len, reverse=True):
        text = text.replace(f"{root}/", "").replace(root, ".")
    for what, pattern in REFUSED.items():
        if found := pattern.search(text):
            raise CutError(f"holds {what}: {found[0]!r}")
    return text


def select(cut: dict, events: list[Event], roots: set[str]) -> list[Beat]:
    """The cut list's beats with their events resolved, excerpted and redacted."""
    beats = []
    for number, given in enumerate(cut.get("beats") or [], start=1):
        where = f"beat {number} ({given.get('caption') or 'card'})"
        beat = Beat(
            caption=str(given.get("caption") or ""),
            hold_s=float(given.get("hold_s") or 4),
            page=given.get("page"),
            card=given.get("card"),
        )
        if beat.page is not None:
            try:
                views(beat.page)
            except CutError as refused:
                raise CutError(f"{where}: {refused}") from None
        for wanted in given.get("events") or []:
            who, has = wanted.get("who"), wanted.get("has")
            if who not in KINDS:
                raise CutError(f"{where}: no event kind {who!r}; one of {', '.join(KINDS)}")
            found = [e for e in events if e.who == who and (has is None or has in e.text)]
            if len(found) != 1:
                raise CutError(f"{where}: {who} {has!r} matches {len(found)} events, not one")
            try:
                shown = redact(excerpt(found[0].text, wanted.get("keep")), roots)
            except CutError as refused:
                raise CutError(f"{where}: {who} {has!r} {refused}") from None
            beat.shown.append((found[0], shown))
        beat.shown.sort(key=lambda pair: pair[0].index)
        if beat.card:
            try:
                redact(beat.card, roots)
            except CutError as refused:
                raise CutError(f"{where}: the card {refused}") from None
        beats.append(beat)
    if not beats:
        raise CutError("the cut list has no beats")
    return beats


@dataclass(frozen=True)
class View:
    """One position of a rider page: at a phrase, or a step of the way through a section.

    ``split`` instead: not a page, the map and profile of plan ``version``'s
    days with no stop.
    """

    version: int
    at: str | None = None
    through: str | None = None
    step: int = 0
    steps: int = 1
    split: bool = False


def views(page: dict | list) -> list[View]:
    """The positions a beat's page is shown at, in turn; a CutError where one is not known."""
    out: list[View] = []
    for given in page if isinstance(page, list) else [page]:
        if isinstance(given, dict) and set(given) == {"split"}:
            if not isinstance(given["split"], int):
                raise CutError(f"a split names a plan version: {given!r}")
            out.append(View(given["split"], split=True))
            continue
        if not isinstance(given, dict) or not isinstance(given.get("version"), int):
            raise CutError(f"a page is {{'version': N, …}}, not {given!r}")
        at, through, steps = given.get("at"), given.get("through"), given.get("steps")
        if set(given) - {"version", "at", "through", "steps"} or (at and through):
            raise CutError(f"a page names 'at' or 'through' and 'steps', not {given!r}")
        if through is not None:
            if not isinstance(through, str) or not isinstance(steps, int) or steps < 2:
                raise CutError(f"'through' is a phrase with 'steps' of 2 or more: {given!r}")
            out += [View(given["version"], None, through, k, steps) for k in range(steps)]
        elif (at is None or isinstance(at, str)) and steps is None:
            out.append(View(given["version"], at))
        else:
            raise CutError(f"a page's 'at' is one phrase: {given!r}")
    if not out:
        raise CutError("a page list is empty")
    return out


def duration_text(seconds: float) -> str:
    whole = round(seconds)
    if whole < 60:
        return f"{whole} s"
    hours, minutes = divmod(round(whole / 60), 60)
    return f"{hours} h {minutes} min" if hours else f"{minutes} min"


def caption_text(beat: Beat, number: int) -> str:
    seconds = beat.seconds
    timed = f" · {duration_text(seconds)} of the run" if seconds else ""
    return f"{number} · {beat.caption}{timed}"


_md = MarkdownIt("commonmark").enable("table")

CSS = f"""
body {{ margin: 0; width: {WIDTH}px; height: {HEIGHT}px; overflow: hidden;
  font: 15px/1.4 system-ui, sans-serif; background: #111; }}
.label {{ height: 26px; line-height: 26px; padding: 0 14px; background: #333; color: #ddd;
  font-size: 13px; white-space: nowrap; overflow: hidden; }}
.panes {{ display: flex; height: {HEIGHT - 26 - 34}px; }}
.term {{ width: 680px; box-sizing: border-box; padding: 10px 16px; background: #1e1e1e;
  color: #ddd; display: flex; flex-direction: column; justify-content: flex-end;
  overflow: hidden; font: 15px/1.4 ui-monospace, "DejaVu Sans Mono", monospace; }}
.term p {{ margin: 0 0 6px; }}
.term table {{ border-collapse: collapse; font-size: 13px; margin: 4px 0 8px; }}
.term td, .term th {{ border: 1px solid #555; padding: 1px 5px; }}
.event {{ margin-bottom: 10px; }}
.command {{ color: #fff; }} .command::before, .rider::before {{ content: "> "; color: #d78; }}
.rider {{ color: #9cdcfe; }}
.skill, .call {{ color: #999; }} .call::before, .skill::before {{ content: "● "; color: #7c7; }}
.planner::before {{ content: "● "; color: #ddd; }}
.planner > p:first-child, .rider > p:first-child {{ display: inline; }}
.rider > p:not(:first-child), .planner > p:not(:first-child) {{ margin-top: 6px; }}
.side {{ width: {WIDTH - 680}px; display: flex; flex-direction: column; }}
.side .what {{ height: 22px; line-height: 22px; padding: 0 10px; background: #2b2b2b;
  color: #aaa; font-size: 12px; white-space: nowrap; overflow: hidden; }}
.page {{ flex: 1; border: 0; background: #fff; }}
.card {{ height: {HEIGHT - 26 - 34}px; display: flex; flex-direction: column;
  justify-content: center; padding: 0 120px; color: #eee; font-size: 26px; }}
.card a {{ color: #9cdcfe; }}
.term .card {{ height: auto; padding: 0 20px; font: 22px/1.4 system-ui, sans-serif; }}
.caption {{ height: 34px; line-height: 34px; padding: 0 14px; background: #000;
  color: #fff; font-size: 17px; }}
"""

# Added to a copy of a rider page: scrolled so the first text holding the phrase is at the top,
# or the head of the table holding it.
SCROLL = """<script>
window.addEventListener("load", () => {
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node; (node = walk.nextNode()); ) {
    if (node.textContent.includes(%s)) {
      const found = node.parentElement;
      (found.closest("table") || found).scrollIntoView({block: "start"});
      break;
    }
  }
});
</script>"""

# Added instead: scrolled a share of the way from the top to where the phrase's section ends.
SCROLL_THROUGH = """<script>
window.addEventListener("load", () => {
  const phrase = %s, share = %s;
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let head = null;
  for (let node; (node = walk.nextNode()); ) {
    if (node.textContent.includes(phrase)) { head = node.parentElement; break; }
  }
  let next = head && head.nextElementSibling;
  while (next && !(/^H[1-6]$/.test(next.tagName) && next.tagName <= head.tagName)) {
    next = next.nextElementSibling;
  }
  const end = next ? next.offsetTop : document.body.scrollHeight;
  window.scrollTo(0, Math.max(0, end - window.innerHeight) * share);
});
</script>"""


def _event_html(event: Event, shown: str) -> str:
    if event.who in ("command", "skill", "call"):
        body = html.escape(shown)
    else:
        body = _md.render(shown)
    return f'<div class="event {event.who}">{body}</div>'


def page_copy(run: Path, view: View, roots: set[str], out: Path) -> tuple[Path, str]:
    """The rider page at ``view``, written into ``out``; with the line naming it."""
    source = run / "report" / f"report-v{view.version}.html"
    if not source.is_file():
        raise CutError(f"no rider page {source.name} in the run")
    text = source.read_text(encoding="utf-8")
    words = html.unescape(re.sub(r"<[^>]+>", " ", text))
    phrase = view.at or view.through
    if phrase and phrase not in words:
        raise CutError(f"{source.name} holds no {phrase!r}")
    try:
        redact(words, roots)
    except CutError as refused:
        raise CutError(f"{source.name} {refused}") from None
    base = f'<base href="{html.escape(source.parent.resolve().as_uri())}/">'
    text = text.replace("<head>", f"<head>{base}", 1)
    if view.through:
        share = view.step / (view.steps - 1)
        script = SCROLL_THROUGH % (json.dumps(view.through), json.dumps(share))
    elif view.at:
        script = SCROLL % json.dumps(view.at)
    else:
        script = ""
    text = text.replace("</body>", script + "</body>", 1)
    tag = hashlib.sha1(repr(view).encode()).hexdigest()[:8]
    copy = out / f"page-v{view.version}-{tag}.html"
    copy.write_text(text, encoding="utf-8")
    return copy, f"Rider page, version {view.version}"


def track_page(run: Path, out: Path) -> Path:
    """The track before planning: its map and height profile in one line, no day or stop.

    Named as the report's maps are, from the run's first discovery pass, the
    places the planner had before any plan; with none, unnamed.
    """
    _, track, discovery = _run_inputs(run)
    return _drawing(track_profile(track, discovery), "track", out)


def split_page(run: Path, version: int, out: Path) -> Path:
    """The days of plan ``version`` as the report's trip map draws them, with no stop.

    The nights split the track into days, each in its colour and named, as
    the rider agreed them before any stop was planned; named from the run's
    first discovery pass, as the track before it.
    """
    opened, track, discovery = _run_inputs(run)
    path = f"plans/plan-v{version}.json"
    if path not in opened.artifacts():
        raise CutError(f"no {path} in the run")
    plan = Plan.model_validate(opened.read_json(path))
    (trip, *_) = report_maps(plan, (), track, discovery)
    return _drawing(trip, f"split-v{version}", out)


def _run_inputs(run: Path):
    """The run, its track and its first discovery pass (None where it has none)."""
    opened = dev_page.open_run(run.resolve())
    track = dev_page.run_track(opened)
    if not track:
        raise CutError("the run's track cannot be read")
    passes = sorted(
        path for path in opened.artifacts() if re.fullmatch(r"places/places-\d+\.json", path)
    )
    return opened, track, opened.read_json(passes[0]) if passes else None


def _drawing(content, name: str, out: Path) -> Path:
    """A map and its height profile in one pane, the map above."""
    drawn = map_svg(content, "Map") + profile_svg(content, "Height")
    path = out / f"page-{name}.html"
    path.write_text(
        '<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
        "body { margin: 0; padding: 8px; box-sizing: border-box; height: 100vh; background: #fff;"
        " display: flex; flex-direction: column; gap: 8px; }"
        " svg { display: block; width: 100%; min-height: 0; }"
        " svg:first-child { flex: 3; } svg:last-child { flex: 1; }"
        f"</style></head><body>{drawn}</body></html>",
        encoding="utf-8",
    )
    return path


def _side(src: Path, what: str) -> str:
    return (
        f'<div class="side"><div class="what">{html.escape(what)}</div>'
        f'<iframe class="page" src="{html.escape(src.as_uri())}"></iframe></div>'
    )


def frame_html(label: str, caption: str, events_html: list[str], right: str) -> str:
    return (
        f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
        f'<div class="label">{html.escape(label)}</div>'
        f'<div class="panes"><div class="term">{"".join(events_html)}</div>{right}</div>'
        f'<div class="caption">{html.escape(caption)}</div></body></html>'
    )


def frames(
    cut: dict, beats: list[Beat], run: Path, roots: set[str], out: Path
) -> list[tuple[Path, float]]:
    """Each frame's HTML page written into ``out``, with how long it is held."""
    label = str(cut.get("label") or "")
    written: list[tuple[Path, float]] = []
    numbered = 0
    track: Path | None = None

    def write(caption: str, left: list[str], right: str, seconds: float) -> None:
        path = out / f"frame-{len(written):03}.html"
        path.write_text(frame_html(label, caption, left, right), encoding="utf-8")
        written.append((path, seconds))

    for beat in beats:
        if beat.card is not None and beat.page is None:
            page = (
                f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head>'
                f'<body><div class="label">{html.escape(label)}</div>'
                f'<div class="card">{_md.render(beat.card)}</div>'
                f'<div class="caption">{html.escape(beat.caption)}</div></body></html>'
            )
            path = out / f"frame-{len(written):03}.html"
            path.write_text(page, encoding="utf-8")
            written.append((path, beat.hold_s))
            continue
        if beat.page:
            shown_views: list[View | None] = list(views(beat.page))
            sides = [
                _side(split_page(run, view.version, out), SPLIT_LINE)
                if view.split
                else _side(*page_copy(run, view, roots, out))
                for view in shown_views
            ]
        else:
            track = track or track_page(run, out)
            shown_views, sides = [None], [_side(track, "The track as given, before planning")]
        if beat.card is not None:
            caption = beat.caption
            lefts = [[f'<div class="card">{_md.render(beat.card)}</div>']]
        else:
            numbered += 1
            caption = caption_text(beat, numbered)
            shown = [_event_html(e, text) for e, text in beat.shown]
            lefts = [shown[:upto] for upto in range(1, max(1, len(shown)) + 1)]
        # The events build up beside the first view, then the page moves on beside them all.
        steps = [(left, sides[0]) for left in lefts] + [(lefts[-1], side) for side in sides[1:]]
        at = [shown_views[0]] * len(lefts) + shown_views[1:]
        for (left, side), seconds in zip(steps, holds(beat.hold_s, at), strict=True):
            write(caption, left, side, seconds)
    return written


def holds(seconds: float, at: list[View | None]) -> list[float]:
    """How long each frame of a beat is held: a scroll's first and last step ``PAUSE_S``.

    The beat's other frames share the rest evenly; a scroll pauses where it
    starts and stops, so the eye finds the page before it moves and after.
    """
    paused = [
        view is not None and view.through is not None and view.step in (0, view.steps - 1)
        for view in at
    ]
    rest = len(at) - sum(paused)
    left = seconds - PAUSE_S * sum(paused)
    if rest and left <= 0:
        raise CutError(f"a beat of {seconds:g} s leaves no time beside its scroll's pauses")
    return [PAUSE_S if pause else left / rest for pause in paused]


def screenshot(chrome: str, frame: Path) -> Path:
    png = frame.with_suffix(".png")
    pages._chrome(
        chrome,
        f"--window-size={WIDTH},{HEIGHT}",
        "--allow-file-access-from-files",
        "--virtual-time-budget=3000",
        f"--screenshot={png}",
        frame.as_uri(),
    )
    return png


def join(shots: list[tuple[Path, float]], gif: Path) -> None:
    """The screenshots as one GIF, each held its time."""
    listing = gif.parent / f"{gif.stem}-frames.txt"
    lines = []
    for png, seconds in shots:
        lines += [f"file '{png.resolve()}'", f"duration {seconds:.2f}"]
    lines.append(f"file '{shots[-1][0].resolve()}'")
    listing.write_text("\n".join(lines) + "\n", encoding="utf-8")
    palette = (
        f"fps={FPS},split[a][b];[a]palettegen=max_colors={COLOURS}:stats_mode=diff[p];"
        "[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle"
    )
    try:
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(listing),
                "-vf",
                palette,
                str(gif),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=600,
        )
    finally:
        listing.unlink()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("cut", type=Path)
    parser.add_argument("--transcript", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, help="the GIF (default: demo.gif in --frames)")
    parser.add_argument(
        "--frames", type=Path, help="where frames go (default: a new temporary folder)"
    )
    parser.add_argument("--check", action="store_true", help="select and redact only; no browser")
    args = parser.parse_args(argv)
    try:
        cut = json.loads(args.cut.read_text(encoding="utf-8"))
        events, roots = read(args.transcript)
        beats = select(cut, events, roots)
        if args.check:
            for number, beat in enumerate(beats, start=1):
                print(caption_text(beat, number) if beat.card is None else f"card · {beat.caption}")
                for event, shown in beat.shown:
                    print(f"  {event.who}: {shown.splitlines()[0][:100]}")
            return 0
        if shutil.which("ffmpeg") is None:
            raise ValueError("ffmpeg not found")
        chrome = pages.browser()
        out = args.frames or Path(tempfile.mkdtemp(prefix="demo-"))
        out.mkdir(parents=True, exist_ok=True)
        written = frames(cut, beats, args.run, roots, out.resolve())
        shots = [(screenshot(chrome, path), seconds) for path, seconds in written]
        gif = args.out or out / "demo.gif"
        join(shots, gif)
    except (CutError, ValueError, OSError, subprocess.SubprocessError) as failed:
        print(f"not rendered: {failed}", file=sys.stderr)
        return 1
    seconds = sum(s for _, s in written)
    print(f"{gif}: {len(shots)} frames, {seconds:.0f} s, {gif.stat().st_size / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
