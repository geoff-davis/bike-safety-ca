"""A report as a finished PDF (``--pdf`` on the report commands).

Each report's text comes from its own module as Markdown.  Here it is laid out
as a page, the charts are put in where the text marks them, and Chrome prints
it.  Needs Google Chrome or Chromium installed.

Every page carries the credit the EpiCenter agreement asks for.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from html import escape
from pathlib import Path

import markdown as md

CREDIT = "Source: California Department of Public Health, EpiCenter – California Injury Data Online"
BROWSERS = ("google-chrome", "chromium", "chromium-browser")


def chrome_env(home: str) -> dict[str, str]:
    """The environment for a headless Chrome whose profile and temp files go in ``home``.

    With no session bus, Chrome never asks the desktop portal for settings: the portal
    otherwise keeps every request a short-lived Chrome abandons, and grows without
    bound over many prints and screenshots. Its temp files go in ``home`` rather than
    /tmp, so they are removed with it.
    """
    return {**os.environ, "TMPDIR": home, "DBUS_SESSION_BUS_ADDRESS": "disabled:"}


# The site's look (``site/style.css``): its type, Public Sans, then the device's own
# interface font, and its colours: ink, muted text, rules, the green accent and its
# pale ground.
FONT = '"Public Sans", system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
INK, MUTED, LINE, ACCENT, SOFT = "#14202b", "#55636e", "#d0d7d4", "#17643a", "#eef3ee"
# The font file the site serves, which the printed copy loads from here.
FONT_FILE = Path(__file__).resolve().parent.parent / "site" / "fonts" / "public-sans-latin.woff2"

STYLE = (
    """
@page {
  size: Letter; margin: 15mm 19mm 16mm;
  @bottom-left { content: "%(credit)s"; font: 7.5pt %(font)s; color: %(muted)s; }
  @bottom-right { content: "Page " counter(page) " of " counter(pages);
                  font: 7.5pt %(font)s; color: %(muted)s; white-space: nowrap; }
}
body { font: 10pt/1.45 %(font)s; color: %(ink)s; margin: 0; }
h1 { font-size: 21pt; line-height: 1.15; letter-spacing: -0.02em; margin: 0 0 8pt; padding-top: 8pt;
     border-top: 3pt solid %(accent)s; }
h2 { font-size: 13.5pt; line-height: 1.2; letter-spacing: -0.01em; margin: 14pt 0 4pt;
     break-after: avoid; }
h3 { font-size: 10.5pt; margin: 8pt 0 3pt; break-after: avoid; }
p, ul, ol { margin: 0 0 6pt; }
ul, ol { padding-left: 16pt; break-inside: avoid; } li { margin-bottom: 3pt; break-inside: avoid; }
p { orphans: 3; widows: 3; }
a { color: %(accent)s; }
.box { background: %(soft)s; border: 0.75pt solid %(line)s; border-radius: 4pt;
       padding: 9pt 14pt 3pt; margin: 10pt 0 10pt; break-inside: avoid; }
.box h2 { margin-top: 0; font-size: 11.5pt; }
table { border-collapse: collapse; width: 100%%; font-size: 9pt; margin: 4pt 0 10pt;
        font-variant-numeric: tabular-nums; break-inside: avoid; }
th, td { border-bottom: 0.5pt solid %(line)s; padding: 2pt 6pt; text-align: right; }
th { font-size: 8.5pt; font-weight: 600; color: %(muted)s;
     border-bottom: 1pt solid %(ink)s; vertical-align: bottom; }
th:first-child, td:first-child { text-align: left; padding-left: 0; font-weight: 600;
                                 white-space: nowrap; }
/* A short tag after a name, as the site's ("City line · Westfield"). */
.tag { display: inline-block; font-size: 7.5pt; font-weight: 400; color: %(ink)s;
       border: 0.5pt solid currentColor; border-radius: 6pt; padding: 0 4pt; margin-left: 2pt; }
figure { margin: 4pt 0 6pt; break-inside: avoid; }
.keep { break-inside: avoid; }
/* A table too long for one page (LONG) runs on from where it starts, a row never split,
   its head repeated over each page's part, rather than all going to the next page. */
table.long, .keep:has(table.long) { break-inside: auto; }
table.long tr { break-inside: avoid; }
table.long thead { display: table-header-group; }
table + p { break-before: avoid; }
figure svg { display: block; width: 74%%; height: auto; }
figcaption { margin-top: 4pt; color: %(muted)s; }
blockquote { margin: 6pt 0 10pt; padding: 7pt 12pt; background: %(soft)s;
             border-left: 3pt solid %(line)s; break-inside: avoid; }
blockquote p { margin: 0 0 3pt; }
em { color: %(muted)s; font-style: normal; font-size: 9pt; }
.appendix { border-top: 1pt solid %(ink)s; margin-top: 26pt; }
.appendix + h2 { margin-top: 12pt; }
code { font-size: 9pt; }
"""  # noqa: UP031 - the CSS is full of braces, which str.format would need doubled
    % {
        "credit": CREDIT,
        "font": FONT,
        "ink": INK,
        "muted": MUTED,
        "line": LINE,
        "accent": ACCENT,
        "soft": SOFT,
    }
)

# A table with more rows than this may run over a page break (``table.long``).
LONG = 15

# What stays on one page where it fits: a chart or table with the headings over it, a chart
# with the headings and the one paragraph or list between them, a table with its chart above
# and its note below, and any heading with the paragraph or list under it.  So a table is not
# carried over leaving its chart behind, and no heading ends a page.


def _block(tag: str) -> str:
    """One element, never running on past its own closing tag to a later one; its opening
    tag may carry attributes, as an appendix table's heading carries the id a chart's note
    links to."""
    return rf"<{tag}(?:\s[^>]*)?>(?:(?!</{tag}>).)*</{tag}>"


_HEADS = rf"(?:{_block('h2')}\s*|{_block('h3')}\s*)"
_TABLE = rf"{_block('table')}(?:\s*{_block('p')})?"
_LIST = rf"(?:{_block('ul')}|{_block('blockquote')})"
_FIGURE = rf"{_block('figure')}(?:\s*{_TABLE})?"
KEPT = re.compile(
    rf"{_HEADS}+(?:{_block('p')}|{_block('ul')})\s*{_FIGURE}"
    rf"|{_HEADS}*(?:{_block('figure')}(?:\s*{_TABLE})?|{_TABLE}|{_block('p')}\s*{_LIST})"
    rf"|{_HEADS}+(?:{_block('p')}|{_block('ul')})",
    re.S,
)


def page(text: str, charts: dict[str, str], credit: str = CREDIT) -> str:
    """A report's Markdown as one HTML page, with its charts in place.

    ``credit`` is the source line at the foot of each printed page: the hospital
    data's unless the report is drawn from something else.

    The page has a head, for when it is opened and not printed: its first heading
    as its title, and a viewport so that a phone lays it out at the phone's own
    width. Neither changes the printed pages.
    """
    if '"' in credit or "\\" in credit:
        raise ValueError("a footer credit cannot hold a quote or a backslash")
    style = STYLE.replace(f'content: "{CREDIT}"', f'content: "{credit}"', 1)
    body = md.markdown(text, extensions=["tables", "sane_lists"])
    for name, svg in charts.items():
        marker = f"<!-- chart: {name} -->"
        if marker not in body:
            raise ValueError(f"the text has no place for the {name} chart")
        body = body.replace(marker, f"<figure>{svg}</figure>")
    # The note under a chart belongs to it, so the two stay on one page.
    body = re.sub(
        r"</figure>\s*<p>(.*?)</p>", r"<figcaption>\1</figcaption></figure>", body, flags=re.S
    )
    body = KEPT.sub(r'<div class="keep">\g<0></div>', body)
    body = re.sub(
        _block("table"),
        lambda m: (
            m.group(0).replace("<table>", '<table class="long">', 1)
            if m.group(0).count("<tr") > LONG + 1
            else m.group(0)
        ),
        body,
        flags=re.S,
    )
    if "<!-- chart:" in body:
        raise ValueError("the text asks for a chart that was not supplied")
    for marker, tag in (
        ("<!-- box -->", '<div class="box">'),
        ("<!-- /box -->", "</div>"),
        ("<!-- appendix -->", '<div class="appendix"></div>'),
    ):
        body = body.replace(marker, tag)
    heading = re.search(r"<h1>(.*?)</h1>", body, re.S)
    title = re.sub(r"<[^>]+>", "", heading.group(1)).strip() if heading else "Report"
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{title}</title><style>{style}</style></head><body>{body}</body></html>"
    )


def write(name: str, text: str, charts: dict[str, str], out: Path, credit: str = CREDIT) -> Path:
    """Print the report to ``<name>.pdf`` in ``out``, keeping the page it printed beside it
    as ``<name>.html``: the public site shows that page."""
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{name}.pdf"
    source = out / f"{name}.html"
    kept = page(text, charts, credit)
    source.write_text(kept)
    # The printed copy loads the site's font from this checkout; the kept page does not
    # name a local file, since the site shows it and gives it the font itself. The copy
    # is printed from elsewhere, so a base keeps ``out`` as where anything the page
    # names by a relative address (a picture beside it) is found, as for the kept page.
    with tempfile.TemporaryDirectory() as tmp:
        printed = Path(tmp) / f"{name}.html"
        printed.write_text(kept.replace("<style>", _print_head(out), 1))
        print_url(printed.as_uri(), target)
    return target


def _print_head(out: Path) -> str:
    """What the printed copy adds before the page's style: ``out`` as the base for
    relative addresses, and the site's font from its file here."""
    return f'<base href="{escape(out.resolve().as_uri(), quote=True)}/">' + _font_face()


def _font_face() -> str:
    """The site's font, from its file here, for a page Chrome prints."""
    return (
        '<style>@font-face { font-family: "Public Sans"; font-style: normal; '
        f'font-weight: 400 700; src: url("{FONT_FILE.as_uri()}") format("woff2"); }}</style>'
        "<style>"
    )


def print_url(url: str, target: Path, wait_ms: int = 0) -> Path:
    """Print a page to ``target`` with headless Chrome.

    ``wait_ms`` gives a page that draws itself with scripts, such as the crash map, time to
    finish first.  Each print gets a fresh browser profile: one Chrome locks a profile, so a
    shared one fails when another Chrome is running.
    """
    browser = next((found for b in BROWSERS if (found := shutil.which(b))), None)
    if browser is None:
        raise RuntimeError("printing a PDF needs Google Chrome or Chromium")
    with tempfile.TemporaryDirectory(prefix="chrome-", ignore_cleanup_errors=True) as home:
        subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                f"--user-data-dir={home}/profile",
                "--no-pdf-header-footer",
                *([f"--virtual-time-budget={wait_ms}"] if wait_ms else []),
                f"--print-to-pdf={target}",
                url,
            ],
            check=True,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=300,
            env=chrome_env(home),
        )
    return target
