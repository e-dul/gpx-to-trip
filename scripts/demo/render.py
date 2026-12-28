"""The recording: a GIF rendered from a run's session transcript and its rider pages.

    uv run python scripts/demo/render.py CUT.json --transcript SESSION.jsonl --run runs/RUN
        [--out GIF] [--frames DIR] [--check]

A development script, never a test. The cut list (JSON) is the edit: each beat
names the transcript events it shows, its caption, how long it is held, and
the rider page beside it (a report version and a phrase it is scrolled to), or
is a card of its own. The script renders exactly that, so a recut is an edit
of the cut list, and costs no model call.

**Events** are read from the main chain of the transcript, in order:

- `command`: the `/plan-trip` call as the rider typed it, the Claude Code
  entry point;
- `skill`: the harness loading the skill that command starts, shown as one line;
- `rider` and `planner`: what each wrote, read as
  `scripts/runtime/export_dialogue.py` reads the dialogue;
- `call`: a tool call of the planner's, by its tool and a one-line summary
  (a shell command without its `export PATH=…;` and `uv run` prefix; an
  `Agent` launch by the worker's type and description).

A cut list's event names `who` and a phrase its text `has`; a phrase matching
no event of that kind, or more than one, is refused, the beat named. A
message is shown whole or by `keep`, the phrases of the lines kept, each run
of lines left out shown as «…». A caption's time is the span of the beat's
events in the transcript, first to last.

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

WIDTH, HEIGHT = 1280, 720
FPS = 10
COLOURS = 128
ELIDED = "«…»"
KINDS = ("command", "skill", "rider", "planner", "call")
SKILL_LOADED = "Base directory for this skill:"
_SKILL_NAME = re.compile(r"/skills/([\w-]+)")
_SHELL_PREFIX = re.compile(r"^(?:export PATH=\S+;\s*)?(?:uv run\s+)?")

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

    Each run of lines left out is one «…» paragraph; rows left out of a table
    are one «…» after it, so the table stays whole.
    """
    if not keep:
        return text.strip()
    lines = text.strip().splitlines()
    missing = [p for p in keep if not any(p in line for line in lines)]
    if missing:
        raise CutError(f"keep phrases in no line: {missing}")
    out: list[str] = []
    gap = owed = False
    for line in lines:
        if not line.strip() and gap:
            continue
        if line.strip() and not any(phrase in line for phrase in keep):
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
.page {{ width: {WIDTH - 680}px; border: 0; background: #fff; }}
.empty {{ width: {WIDTH - 680}px; color: #888; display: flex; align-items: center;
  justify-content: center; padding: 40px; box-sizing: border-box; text-align: center; }}
.card {{ height: {HEIGHT - 26 - 34}px; display: flex; flex-direction: column;
  justify-content: center; padding: 0 120px; color: #eee; font-size: 26px; }}
.card a {{ color: #9cdcfe; }}
.caption {{ height: 34px; line-height: 34px; padding: 0 14px; background: #000;
  color: #fff; font-size: 17px; }}
"""

# Added to a copy of a rider page: scrolled so the first text holding the phrase is at the top.
SCROLL = """<script>
window.addEventListener("load", () => {
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node; (node = walk.nextNode()); ) {
    if (node.textContent.includes(%s)) { node.parentElement.scrollIntoView({block: "start"}); break; }
  }
});
</script>"""


def _event_html(event: Event, shown: str) -> str:
    if event.who in ("command", "skill", "call"):
        body = html.escape(shown)
    else:
        body = _md.render(shown)
    return f'<div class="event {event.who}">{body}</div>'


def page_copy(run: Path, page: dict, roots: set[str], out: Path) -> Path:
    """The rider page of ``page['version']``, scrolled to ``page['at']``, written into ``out``."""
    source = run / "report" / f"report-v{int(page['version'])}.html"
    if not source.is_file():
        raise CutError(f"no rider page {source.name} in the run")
    text = source.read_text(encoding="utf-8")
    words = html.unescape(re.sub(r"<[^>]+>", " ", text))
    at = page.get("at")
    if at and at not in words:
        raise CutError(f"{source.name} holds no {at!r}")
    try:
        redact(words, roots)
    except CutError as refused:
        raise CutError(f"{source.name} {refused}") from None
    base = f'<base href="{html.escape(source.parent.resolve().as_uri())}/">'
    text = text.replace("<head>", f"<head>{base}", 1)
    if at:
        text = text.replace("</body>", SCROLL % json.dumps(at) + "</body>", 1)
    tag = hashlib.sha1(str(at).encode()).hexdigest()[:8]
    copy = out / f"page-v{int(page['version'])}-{tag}.html"
    copy.write_text(text, encoding="utf-8")
    return copy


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
    for beat in beats:
        if beat.card is not None:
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
        numbered += 1
        if beat.page:
            copy = page_copy(run, beat.page, roots, out)
            right = f'<iframe class="page" src="{html.escape(copy.as_uri())}"></iframe>'
        else:
            right = '<div class="empty">The rider page appears once the first plan is saved.</div>'
        caption = caption_text(beat, numbered)
        steps = max(1, len(beat.shown))
        for upto in range(1, steps + 1):
            shown = [_event_html(e, text) for e, text in beat.shown[:upto]]
            path = out / f"frame-{len(written):03}.html"
            path.write_text(frame_html(label, caption, shown, right), encoding="utf-8")
            written.append((path, beat.hold_s / steps))
    return written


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
