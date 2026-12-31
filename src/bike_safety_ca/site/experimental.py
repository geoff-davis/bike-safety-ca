"""The Experimental page (``/experimental/``): the draft maps of places outside California,
what each needs to be more polished, and good candidates for new ones.

Its words are in ``site/experimental.yaml``, plain text. A map is linked only once its entry
has a ``link`` (a page elsewhere) or a ``folder`` (its two maps, which the build copies to
``experimental/<name>/``), so the page can be public before the maps are.
"""

from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import yaml

from bike_safety_ca.site import change_tips

SOURCE = "experimental.yaml"
PAGE = "experimental/index.html"
TITLE = "Experimental maps"
# A place's two maps, by who was hit. They link to each other by these names.
MAPS = {"bike": "crash-map.html", "pedestrian": "crash-map-walking.html"}
# What a map needs, in the page's order: the entry's key and its heading.
NEEDS = (
    ("rights", "Permission"),
    ("data", "Better records"),
    ("words", "Words"),
    ("local", "Local knowledge"),
)
KEYS = {
    "rights": ({"place", "ask", "about", "want"}, set()),
    "maps": ({"name", "crashes", "years"}, {"link", "folder", *(k for k, _ in NEEDS)}),
    "shared": ({"name", "words"}, set()),
    "candidates": ({"name", "why", "need"}, set()),
    "promising": ({"name", "why"}, set()),
    "leads": ({"where", "places"}, set()),
}
# The maps the first two rights questions hold back.
FINNISH = {"Helsinki", "Oulu"}
LINK = re.compile(r"https://[^\s\"'<>]+|(?!/)(?!\.)[\w./-]+/")

ANSWER = """{place}

Which question are you answering, or what looks wrong?

Your answer:

A link to a source, if there is one (if not, a photo helps):
"""
SUGGEST = """Which city, and in which country or state?

Who would use the maps to push for safer walking and biking, and how? (It could be you.)

The rest is optional, but helps:

A link to the area's crash records, if you know of one:

Links to any walking, biking or safety plan, and to finished projects with their dates:

Could you check a draft, or suggest someone who could?
"""


def read(path: Path) -> dict[str, list[dict[str, Any]]]:
    """The page's words, with each entry's keys checked."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or set(raw) != set(KEYS):
        raise ValueError(f"{path}: takes {', '.join(KEYS)}")
    for part, (needed, allowed) in KEYS.items():
        for entry in raw[part]:
            keys = set(entry)
            if needed - keys or keys - needed - allowed:
                raise ValueError(f"{path}: {part}: {entry.get('name') or entry} has the wrong keys")
            for key in keys & {k for k, _ in NEEDS}:
                if not isinstance(entry[key], list) or not all(
                    isinstance(line, str) for line in entry[key]
                ):
                    raise ValueError(f"{path}: {entry['name']}: {key} is not a list of sentences")
        for entry in raw[part]:
            if "link" in entry and not LINK.fullmatch(str(entry["link"])):
                raise ValueError(f"{path}: {entry['name']}: link {entry['link']!r}")
            if "folder" in entry:
                if "link" in entry:
                    raise ValueError(f"{path}: {entry['name']}: takes a link or a folder, not both")
                entry["link"] = f"{place(entry)}/"
    return raw


def place(entry: dict[str, Any]) -> str:
    """Where a map with a ``folder`` is on the site."""
    slug = re.sub(r"[^a-z0-9]+", "-", str(entry["name"]).lower()).strip("-")
    return f"{PAGE.rsplit('/', 1)[0]}/{slug}"


def held(path: Path) -> list[dict[str, Any]]:
    """The maps this site holds itself: the entries with a ``folder``."""
    return [entry for entry in read(path)["maps"] if "folder" in entry]


def source(root: Path, entry: dict[str, Any], name: str) -> Path:
    """The file of a map with a ``folder``, which is under ``root`` and nowhere else, so that
    a mistyped folder cannot put some other file on the site."""
    file = (root / entry["folder"] / name).resolve()
    if Path(entry["folder"]).is_absolute() or not file.is_relative_to(root.resolve()):
        raise ValueError(f"{entry['name']}: the folder {entry['folder']} is not under {root}")
    return file


class _Header(HTMLParser):
    """The words a reader sees in a map's experimental header, the ``div`` that
    ``report/movement_map.html`` writes: one hidden or restyled is another element. What a
    comment, a script or a template holds is not shown, wherever it is, and not counted."""

    UNSEEN = frozenset({"script", "style", "template", "noscript"})

    def __init__(self) -> None:
        super().__init__()
        self.unseen, self.depth, self.words = 0, 0, ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.UNSEEN:
            self.unseen += 1
        elif tag == "div" and not self.unseen:
            if self.depth or dict(attrs) == {"class": "trial", "role": "note"}:
                self.depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in self.UNSEEN:
            self.unseen = max(0, self.unseen - 1)
        elif tag == "div" and self.depth and not self.unseen:
            self.depth -= 1

    def handle_data(self, data: str) -> None:
        if self.depth and not self.unseen:
            self.words += data


def check_header(file: Path) -> None:
    """Stop at a map whose readers would not see that it is experimental, and at one in
    several languages (``report.words.together``): its pages are in a script, which writes
    them over this one, so the site's bar and tags would not be on them."""
    text = file.read_text(encoding="utf-8")
    if "window.MAPLANG=" in text and "document.write(pages[" in text:
        raise ValueError(f"{file}: the site cannot hold a map in several languages yet")
    header = _Header()
    header.feed(text)
    if "Experimental map" not in header.words:
        raise ValueError(f"{file} has no experimental header")


def redirects(path: Path) -> str:
    """Cloudflare's lines that open a place's bike map at its folder's own address."""
    return "".join(
        f"/{place(m)}{end} /{place(m)}/{MAPS['bike'].removesuffix('.html')} 302\n"
        for m in held(path)
        for end in ("", "/")
    )


def _needs(entry: dict[str, Any]) -> str:
    return "".join(
        f"<h4>{heading}</h4>{_list(entry[key])}"
        for key, heading in NEEDS
        if key != "local" and entry.get(key)
    ) + (
        _folded(entry["local"], f"for people who know {entry['name']}") if "local" in entry else ""
    )


def _list(lines: list[str]) -> str:
    return f"<ul>{''.join(f'<li>{html.escape(line)}</li>' for line in lines)}</ul>"


def _folded(lines: list[str], whom: str) -> str:
    """Questions only a few readers can answer, closed until asked for."""
    count = f"{len(lines)} question{'' if len(lines) == 1 else 's'}"
    return f"<details><summary>{count} {html.escape(whom)}</summary>{_list(lines)}</details>"


def _right(entry: dict[str, Any], contact: str) -> str:
    e = html.escape
    answer = _write(contact, entry["place"], "Answer this", "Data rights: {place}", ANSWER)
    return (
        f"<li><h3>{e(entry['ask'])}</h3><p>{e(entry['about'])}</p><p>{e(entry['want'])}"
        + (f" {answer}" if answer else "")
        + "</p></li>"
    )


def _write(contact: str, place: str, words: str, subject: str, body: str) -> str:
    """A link that begins an email, or "" where the site has no address to write to."""
    if not change_tips.EMAIL.fullmatch(contact):
        return ""
    link = html.escape(change_tips.href(contact, place, "", subject, body))
    return f'<a href="{link}">{html.escape(words)}</a>'


def _map(entry: dict[str, Any], contact: str, up: str) -> str:
    e = html.escape
    link = str(entry.get("link", ""))
    # A page of this site is named as a file, as every link here is, so the checks can find it.
    file = MAPS["bike"] if "folder" in entry else "index.html"
    href = link if link.startswith("https://") else f"{up}{link}{file}"
    opened = (
        f'<p class="open"><a class="button" href="{e(href)}">Open the {e(entry["name"])} map</a></p>'
        if link
        else '<p class="open">This map isn’t public yet.</p>'
    )
    badge = "Experimental" if link else "Coming later"
    answer = _write(
        contact, entry["name"], f"Help with {entry['name']}", "Experimental map: {place}", ANSWER
    )
    return (
        f'<section class="trial"><h3>{e(entry["name"])} <span class="badge">{badge}</span></h3>'
        f"<p>{e(entry['crashes'])}, {e(entry['years'])}.</p>{opened}{_needs(entry)}"
        + (f"<p>{answer}</p>" if answer else "")
        + "</section>"
    )


def _shared(entry: dict[str, Any], contact: str) -> str:
    answer = _write(contact, entry["name"], "Help with these", "Experimental map: {place}", ANSWER)
    return (
        f'<section class="trial across"><h3>{html.escape(entry["name"])}</h3>'
        + _folded(entry["words"], "for people who speak the language")
        + (f"<p>{answer}</p>" if answer else "")
        + "</section>"
    )


def card(words: dict[str, list[dict[str, Any]]]) -> str:
    """The home page's card for the page, named after the maps a reader can open. With none
    yet it offers only the page. The whole card is the link."""
    public = [str(entry["name"]) for entry in words["maps"] if entry.get("link")]
    names = " and ".join(filter(None, [", ".join(public[:-1]), *public[-1:]]))
    title = f"{TITLE}: {names}" if public else "We’re exploring other places"
    go = (
        f"See the experimental map{'' if len(public) == 1 else 's'}"
        if public
        else ("See where, and how you can help")
    )
    return (
        f'<a class="elsewhere" id="experimental" href="{PAGE}"><b>{html.escape(title)}</b>'
        "<span>This site covers the San Francisco Bay Area for now, but we’re trying our maps"
        f' in other places too.</span><span class="go">{go}'
        ' <span aria-hidden="true">→</span></span></a>'
    )


def body(words: dict[str, list[dict[str, Any]]], contact: str, up: str = "../") -> str:
    """The page between the site's bar and its footer. ``up`` leads to the site's root."""
    e = html.escape
    public = [entry["name"] for entry in words["maps"] if entry.get("link")]
    finnish = FINNISH & set(public)
    suggest = _write(contact, "", "Suggest a city", "Suggest a city", SUGGEST)
    return (
        f"<h1>{TITLE}</h1>"
        '<p class="lead">We’re trying our crash maps in places outside California. These are early'
        " drafts, and nobody local has fully checked them. <b>Please don’t use one on its own to"
        " choose projects.</b></p>"
        "<p>If you know one of these cities, a few minutes of your time would make its map better."
        ' You can also <a href="#rights">answer a question about data rights</a> or see'
        ' <a href="#candidates">which places might come next</a>.</p>'
        '<h2 id="maps">The maps, and what each one needs</h2>'
        + ("" if public else "<p>None of the maps is public yet.</p>")
        + f'<div class="trials">{"".join(_map(m, contact, up) for m in words["maps"])}'
        f"{''.join(_shared(s, contact) for s in words['shared'])}</div>"
        "<p>When a map is public, please also open an intersection you know. Are the street names right?"
        " Are the crashes in the right place? Is anything missing? We read each message and look for"
        " a public source before we change a map. We don’t publish who sent it.</p>"
        "<h3>When a map stops being experimental</h3><p>All three of these have to be true:</p>"
        "<ul><li>We’ve confirmed that its records may be used this way.</li>"
        "<li>Our method has been tested on the city’s own crashes.</li>"
        "<li>Someone local has checked the map.</li></ul>"
        '<h2 id="rights">Can you answer a question about data rights?</h2>'
        "<p>These hold us back more than anything else."
        + ("" if finnish else " The first two are why the Finnish maps aren’t public.")
        + " A link to a rule, a license or an official answer helps most.</p>"
        f'<ol class="rights">{"".join(_right(q, contact) for q in words["rights"])}</ol>'
        '<h2 id="candidates">Good candidates for new maps</h2>'
        "<p>We’ve opened the crash records for these places and tried our method on them. For each,"
        " we hid some of the crashes, then asked whether our estimates found the intersections"
        " where they happened better than counting past crashes does. The strongest candidates come"
        " first.</p>"
        '<div class="wide"><table class="candidates"><thead><tr><th scope="col">Place</th>'
        '<th scope="col">Why it’s a good candidate</th><th scope="col">What we’d need</th></tr></thead><tbody>'
        + "".join(
            f'<tr><th scope="row">{e(c["name"])}</th><td>{e(c["why"])}</td><td>{e(c["need"])}</td></tr>'
            for c in words["candidates"]
        )
        + "</tbody></table></div>"
        "<h3>Promising, but not tried</h3>"
        "<p>We’ve read what these files are said to contain but haven’t opened them.</p><ul>"
        + "".join(f"<li><b>{e(p['name'])}.</b> {e(p['why'])}</li>" for p in words["promising"])
        + "</ul><h3>Other places that may have records</h3>"
        "<p>This list isn’t complete, and we haven’t checked that the records are available, good"
        " enough or free to use.</p><ul>"
        + "".join(f"<li><b>{e(p['where'])}:</b> {e(p['places'])}.</li>" for p in words["leads"])
        + '</ul><h2 id="new">What a new city needs</h2>'
        "<p><b>Most of all, someone who will use it.</b> A map helps when a person who cares about"
        " the city takes it to the people who decide what gets built. That could be a resident, an"
        " advocacy group, a school or someone on the city’s staff. They can also tell us what has"
        " changed and check a draft.</p>"
        "<p><b>Then, crash records.</b> In California the same state records cover every city."
        " Anywhere else, we need:</p><ul>"
        "<li>one record for each crash, with its location, its date, how badly people were hurt,"
        " and whether someone walking or biking was involved;</li>"
        "<li>crashes that involved only cars too, because they help us estimate how busy each"
        " street is;</li>"
        "<li>at least 100 bike crashes at intersections, which usually means several years of"
        " records;</li>"
        "<li>permission to publish maps made from the records, such as an open license.</li></ul>"
        "<p>It also helps if the records say which way each person was going, so we can draw how"
        " each crash happened. Please don’t send us crash records. A link to where they’re published"
        " is enough.</p>"
        + (
            f"<p>{suggest}, whether or not it’s listed here, and tell us who would use the map. We add cities as time allows, so we"
            " can’t promise a date.</p>"
            if suggest
            else ""
        )
    )
