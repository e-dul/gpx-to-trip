"""A run's pages at set widths and in print: screenshots to read, a PDF, and what overflows.

    uv run --with pillow python scripts/inspect/pages.py runs/<run> [--all] [--out DIR]

A development script for checking the stylesheets by eye, never a test: it
needs a browser (Google Chrome or Chromium, headless). The pages are the
run's newest rider page, `report/report-v<N>.html` (every version with
`--all`), and its dev page, `runs/<run-id>-dev.html` beside the run, where
`scripts/inspect/dev_page.py` wrote one. For each page, into `--out`
(default: a new temporary folder), nothing written into the run:

- **screenshots** at 375 px, and the dev page at 1200 px too: the whole page,
  its blank end trimmed, cut into parts of at most 1,600 px high, named
  `<page>-<width>-<part>.png`, to read one at a time;
- **what overflows** at each width: every element whose box runs past the
  window's right edge, and apart from them the boxes that scroll their
  content in place (a wide table), measured in the page (a copy of it with a script
  added, its links resolved against the original's folder), so a wide table
  or an unbroken link is named by its tag and text rather than found in
  pixels;
- **print**: `<page>.pdf` as Chrome prints it to A4, and its page count.

Pillow is not a project dependency: run through `uv run --with pillow`.
Each result's path and the overflows are printed. Exit codes: 0 every page
rendered and none overflows; 3 one overflows; 1 not rendered, the reason on
stderr.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EXIT_OK, EXIT_FAILED, EXIT_OVERFLOW = 0, 1, 3
NARROW, WIDE = 375, 1200
# Tall enough for the longest page seen (the dev page, about 30,000 px at
# 375); the blank below the page is trimmed.
TALL = 40000
PART = 1600
BROWSERS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
_REPORT = re.compile(r"^report-v(?P<version>\d+)\.html$")

# Added to a copy of the page: every element past the window's right edge,
# apart from those inside a box that scrolls or clips them (a wide table
# scrolling in place, as the rider page's stylesheet means it to), which are
# listed by that box; written where --dump-dom returns it.
MEASURE = """<script>
window.addEventListener("load", () => {
  const width = document.documentElement.clientWidth;
  const past = (el) => el.getBoundingClientRect().right > width + 0.5;
  const scroller = (el) => {
    for (let up = el.parentElement; up; up = up.parentElement) {
      if (["auto", "scroll", "hidden"].includes(getComputedStyle(up).overflowX)) return up;
    }
    return null;
  };
  const label = (el) => ({tag: el.tagName.toLowerCase(), right: Math.round(el.getBoundingClientRect().right),
                          text: (el.textContent || "").trim().replace(/\\s+/g, " ").slice(0, 80)});
  const out = [], scrolls = new Set();
  for (const el of document.body.querySelectorAll("*")) {
    if (!el.getBoundingClientRect().width || !past(el)) continue;
    const box = scroller(el);
    if (box) { scrolls.add(box); continue; }
    if (el.parentElement && past(el.parentElement)) continue;
    out.push(label(el));
  }
  const pre = document.createElement("pre");
  pre.id = "pages-overflow";
  pre.textContent = JSON.stringify({width, out, scrolls: [...scrolls].map(label)});
  document.body.appendChild(pre);
});
</script>"""
_RESULT = re.compile(r'<pre id="pages-overflow">(.*?)</pre>', re.DOTALL)


def browser() -> str:
    """The first headless-capable browser on the path."""
    for name in BROWSERS:
        found = shutil.which(name)
        if found:
            return found
    raise ValueError(f"no browser found: install one of {', '.join(BROWSERS)}")


def pages(run: Path, every: bool = False) -> list[Path]:
    """The newest rider page (every one with ``every``) and the dev page where there is one."""
    reports = sorted(
        (int(m["version"]), p)
        for p in (run / "report").glob("report-v*.html")
        if (m := _REPORT.match(p.name))
    )
    chosen = [p for _, p in (reports if every else reports[-1:])]
    dev = run.with_name(f"{run.name}-dev.html")
    return chosen + ([dev] if dev.is_file() else [])


def widths(page: Path) -> list[int]:
    return [NARROW, WIDE] if page.name.endswith("-dev.html") else [NARROW]


def _chrome(chrome: str, *arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", *arguments],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )


def overflow(chrome: str, page: Path, width: int, out: Path) -> dict:
    """The elements past the right edge at ``width``, measured in a copy of the page."""
    text = page.read_text(encoding="utf-8")
    base = f'<base href="{html.escape(page.parent.resolve().as_uri())}/">'
    text = text.replace("<head>", f"<head>{base}", 1).replace("</body>", f"{MEASURE}</body>", 1)
    copy = out / f"{page.stem}-measured.html"
    copy.write_text(text, encoding="utf-8")
    done = _chrome(
        chrome,
        f"--window-size={width},900",
        "--virtual-time-budget=5000",
        "--dump-dom",
        copy.as_uri(),
    )
    copy.unlink()
    found = _RESULT.search(done.stdout)
    if not found:
        raise ValueError(f"{page.name}: the page's measure did not run")
    return json.loads(html.unescape(found.group(1)))


def screenshot(chrome: str, page: Path, width: int, out: Path) -> list[Path]:
    """The page at ``width``, its blank end trimmed, cut into parts."""
    from PIL import Image, ImageChops

    whole = out / f"{page.stem}-{width}.png"
    _chrome(
        chrome,
        f"--window-size={width},{TALL}",
        "--virtual-time-budget=5000",
        f"--screenshot={whole}",
        page.resolve().as_uri(),
    )
    with Image.open(whole) as image:
        image = image.convert("RGB")
        blank = Image.new("RGB", image.size, image.getpixel((width - 1, image.height - 1)))
        box = ImageChops.difference(image, blank).getbbox()
        height = box[3] if box else image.height
        parts = []
        for number, top in enumerate(range(0, height, PART), start=1):
            part = out / f"{page.stem}-{width}-{number}.png"
            image.crop((0, top, width, min(top + PART, height))).save(part)
            parts.append(part)
    whole.unlink()
    return parts


def printed(chrome: str, page: Path, out: Path) -> tuple[Path, int]:
    """The page printed to PDF, and its page count."""
    pdf = out / f"{page.stem}.pdf"
    _chrome(
        chrome,
        "--no-pdf-header-footer",
        "--virtual-time-budget=5000",
        f"--print-to-pdf={pdf}",
        page.resolve().as_uri(),
    )
    count = len(re.findall(rb"/Type\s*/Page(?!s)", pdf.read_bytes()))
    return pdf, count


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path, help="The run's folder.")
    parser.add_argument("--all", action="store_true", help="Every rider page, not the newest.")
    parser.add_argument("--out", type=Path, default=None, help="Where the results go.")
    args = parser.parse_args(argv)
    try:
        chrome = browser()
        found = pages(args.run, args.all)
        if not found:
            raise ValueError(f"no rider page or dev page for {args.run}")
        out = args.out or Path(tempfile.mkdtemp(prefix="pages-"))
        out.mkdir(parents=True, exist_ok=True)
        overflowing = False
        for page in found:
            print(f"## {page}")
            for width in widths(page):
                measured = overflow(chrome, page, width, out)
                for part in screenshot(chrome, page, width, out):
                    print(part)
                past, scrolls = measured["out"], measured["scrolls"]
                overflowing = overflowing or bool(past)
                print(
                    f"{width} px: {len(past) or 'nothing'} past the edge; "
                    f"{len(scrolls)} box(es) scrolling in place"
                )
                for element in past:
                    print(f"  past: <{element['tag']}> to {element['right']} px: {element['text']}")
            pdf, count = printed(chrome, page, out)
            print(f"{pdf}: {count} page(s)")
    except ImportError:
        print("pages: Pillow is missing; run through `uv run --with pillow`", file=sys.stderr)
        return EXIT_FAILED
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"pages: {error}", file=sys.stderr)
        return EXIT_FAILED
    return EXIT_OVERFLOW if overflowing else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
