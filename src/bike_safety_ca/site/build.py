"""Build the public site from the outputs already made (``python -m bike_safety_ca.site``).

``site/cities.yaml`` names the cities, their counties and the output folders
each page is made from.  The build copies only the files it knows by name (a
city's crash map and PDFs, the hospital reports' pages and PDFs, and the files
a walkbike-routes export lists), never whole folders, so no table or log from
``output/`` reaches the site.  It then checks the result: every link on the
pages it wrote leads to a file in the site, no file is over Cloudflare Pages'
25 MB limit, and each page carries the credits for the data it shows.

Every link is relative, so the site works from any address, including a
preview URL or a folder opened from disk.  The one exception is the "page not
found" page, which a host serves at whatever address was asked for: its links
start from the site's root.

Until ``cities.yaml`` says ``public: true`` the site carries a ``_headers``
file (read by Cloudflare Pages) that tells search engines to index none of it,
the copied maps and PDFs included.
"""

from __future__ import annotations

import argparse
import dataclasses
import functools
import html
import json
import logging
import math
import posixpath
import re
import shutil
import statistics
import subprocess
import tempfile
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from html.parser import HTMLParser
from importlib import resources
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from typing import Any, NamedTuple, TypeGuard
from urllib.parse import quote, unquote

import markdown as md
import pandas as pd
import yaml

from bike_safety_ca import links
from bike_safety_ca.checks import change_files, reporting, rough_change
from bike_safety_ca.config import PRINTED_PLACES, Print, prints_of
from bike_safety_ca.hospital import charts, combined, pdf
from bike_safety_ca.model import few_crashes
from bike_safety_ca.report import changed, corner_states, movement, ranking
from bike_safety_ca.report.corner_clues import Source
from bike_safety_ca.report.movement import SCRIPT_SAFE
from bike_safety_ca.report.places import CALIFORNIA as RECORDS
from bike_safety_ca.site import (
    change_tips,
    city_streets,
    corner_links,
    experimental,
    forwarding,
    layout,
    list_notes,
    pattern_places,
    patterns,
    route_links,
    route_popups,
    share,
    top_maps,
    walking_corners,
    what_helps,
    why_here,
)
from bike_safety_ca.site.layout import ROOT_BASE, Layout
from bike_safety_ca.site.walking_corners import Corner
from crash_corners import crash_history

MAX_BYTES = 25 * 1024 * 1024  # Cloudflare Pages' limit for one file
MARKER = ".bike-safety-site"  # marks a folder this build made, so it may be replaced
# Cloudflare Pages reads this file and sends the header with every file, so a site
# shown to a few people before launch stays out of search results.  Crawling is
# not blocked (robots.txt allows it): a crawler has to fetch a page to see the header.
HEADERS = "_headers"
# With the site's address: the list of its pages for search engines, and the file
# that tells crawlers they may fetch everything and where that list is.
SITEMAP, ROBOTS = "sitemap.xml", "robots.txt"
CHANGES = "config/streets/changes.yaml"  # beside site/, in the repository
NARRATIVES = "output/reports"
LOCAL_FACILITIES = "config/streets/local_facilities.yaml"  # local reports, beside it
REDIRECTS = "_redirects"  # Cloudflare Pages: old addresses sent on to new ones
# The guide to using the site: its Markdown beside ``cities.yaml``, and its page.
GUIDE, GUIDE_PAGE = "how-to.md", "how-to/index.html"
CRASH_GUIDE = "check-a-street-or-intersection"  # the guide's section on the crash map
# The folder of pictures the guide and the method pages show (``site/images``), copied
# to the same place in the site; a page one folder down names one ``../images/...``.
IMAGES = "images"
# The folders that stay at the top of the site, whatever ``place:`` says.
TOP_FOLDERS = frozenset(
    {"methods", "how-to", "credits", "deck", "experimental", "fonts", "leaflet", IMAGES}
)
# The corner pages the published site has had (``<city>/corner/<streets>``, one a line,
# beside ``cities.yaml``): one whose corner has left its city's lists keeps its page
# (``corner_pages.kept``), as its address may have been shared.
PUBLISHED_CORNERS = "published-corners.txt"
PICTURES = {".png", ".jpg", ".jpeg", ".svg", ".webp"}
NO_INDEX = "/*\n  X-Robots-Tag: noindex\n"
ADDRESS = re.compile(r"https://[a-z0-9-]+(\.[a-z0-9-]+)+")  # a site's address: no path, no /
HEAD = re.compile(r"<head(\s[^>]*)?>", re.IGNORECASE)
HTML = re.compile(r"<html(\s[^>]*)?>", re.IGNORECASE)
OG_TITLE = '<meta property="og:title"'  # as share_tags writes it
CANONICAL = re.compile(r"""rel\s*=\s*["']?canonical""", re.IGNORECASE)
# The site's mark, its simpler drawing for 32 px and under (favicon.svg: the browser tab
# and the bar) and their renderings, copied to the site's root. Browsers ask for
# /favicon.ico and phones for /apple-touch-icon.png by themselves, so the copied
# maps and reports, which the build does not rewrite, show the icon too.
ICONS = ("logo.svg", "favicon.svg", "favicon.ico", "apple-touch-icon.png")
# The site's type, Public Sans (SIL Open Font License), served with its licence.
FONTS = ("fonts/public-sans-latin.woff2", "fonts/public-sans-LICENSE.txt")
FONT_CREDIT = "Type: Public Sans (SIL Open Font License)."
# The name at the left of every page's bar, with the site's mark.
WORDMARK = forwarding.NAME
# The site's colour for links, buttons and the rule under the bar (style.css: --accent).
ACCENT = "#17643a"
# Without Public Sans (a page opened offline, or before the font loads), the device's
# own interface font. A map page's own text keeps the map's font (a route map asks for
# Public Sans itself); the site's bar on it loads Public Sans (see add_bar).
SYSTEM_STACK = 'system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif'
FONT_STACK = f'"Public Sans",{SYSTEM_STACK}'
EMAIL = change_tips.EMAIL
# A small picture for each kind of content, keyed by the id of its section on a city
# page. Drawn on a 24-unit square in the line style of the mark's bicycle; the
# hospital cross is solid, so that it reads as a cross and not as a plus sign, and
# takes the site's colour (a red cross on white is the Red Cross's own emblem).
ICONS_BY_SECTION = {
    "crashes": (
        '<path d="M12 21.5s-6.5-5.6-6.5-10.7a6.5 6.5 0 1 1 13 0c0 5.1-6.5 10.7-6.5 10.7z"/>'
        '<circle cx="12" cy="10.6" r="2.2"/>'
    ),
    "model": (
        '<path d="M9 2.5V9H2.5M15 2.5V9h6.5M9 21.5V15H2.5M15 21.5V15h6.5"/>'
        '<circle cx="12" cy="12" r="1.3" fill="currentColor"/>'
    ),
    # A line that climbs: more crashes than similar intersections.
    "unusual": '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    # A person walking.
    "walking": (
        '<circle cx="13" cy="4" r="1.8"/><path d="M13 8.5l-3 1.2-1.8 3.3M13 8.5l-1.4 6 3.2 3 1'
        ' 4.5M11.6 14.5l-1.4 3.6-2.7 3.4M13 8.5l2.2 3 2.8 1.1"/>'
    ),
    "routes": (
        '<circle cx="5.5" cy="18.5" r="2.2"/><circle cx="18.5" cy="5.5" r="2.2"/>'
        '<path d="M8 18.5h6.5a3.25 3.25 0 0 0 0-6.5h-5a3.25 3.25 0 0 1 0-6.5H16"/>'
    ),
    "hospital": (
        '<path d="M9.2 3.6h5.6v5.6h5.6v5.6h-5.6v5.6H9.2v-5.6H3.6V9.2h5.6z"'
        ' fill="currentColor" stroke-width="1.6"/>'
    ),
}
# A county with more cities than this lists them in two columns on the home page, with
# pictures alone on their links and no line of crash counts.
MANY_CITIES = 6
# The small pictures of a city's maps on the home page, by the section of the city's
# page they open: the file's size in pixels (twice the size it is shown at) and the
# browser window the map is photographed in.
SMALL_MAP = (144, 108)
SMALL_WINDOW = "600,450"
# The picture of a map on a city's page: the map alone, three wide to two high, the
# same shape on a phone and on a desktop, so nothing is cropped on either.
CITY_MAP = (900, 600)
CITY_WINDOW = "900,600"
SMALL_NAMES = {"crashes": "Crash map", "routes": "Walking and cycling routes"}
# Hides everything on a map page but the map, for its small picture. The crash map and
# the routes maps both draw with Leaflet, which gives the map and its buttons these
# classes.
MAP_ALONE = (
    "<style>.leaflet-container{position:fixed!important;inset:0!important;"
    "width:100vw!important;height:100vh!important;z-index:2147483647!important}"
    ".leaflet-control-container{display:none!important}</style>"
)
HEAD_END = re.compile(r"</head\s*>", re.IGNORECASE)
ROUTES_VERSION = 1  # the walkbike-routes export format this build reads
CRASH_CREDIT = RECORDS.credit[0].upper() + RECORDS.credit[1:] + "."
OSM_CREDIT = "Streets © OpenStreetMap contributors (ODbL)."
# Where the walking estimate is used, which counts shops and bus stops nearby.
OSM_WALKING = "Streets, shops and bus stops © OpenStreetMap contributors (ODbL)."
HOSPITAL_CREDIT = pdf.CREDIT + "."
CODE = "https://github.com/geoff-davis/bike-safety-ca"


def _draw_all(n: int) -> str:
    """For a link that says it shows ``n`` corners on the crash map, which opens on its top 10."""
    return "&amp;all=1" if n > 10 else ""


# The site's own hosts, as they are now and before (``forwarding``).
OWN_HOSTS = (forwarding.NEW_HOST, f"www.{forwarding.NEW_HOST}", *forwarding.OLD_HOSTS)


def away(scope: str) -> str:
    """The CSS rule that marks each link under ``scope`` that leaves the site with an
    arrow, read out as words. CSS cannot read a link's host, so the site's own address
    is matched from the start of the link, its old one too. style.css carries the same rule; this one
    is for the pages that do not load it: the reports and the maps with the site's bar."""
    # The address alone, or followed by a path, a query or a fragment.
    own = "".join(
        f':not([href="{site}"])' + "".join(f':not([href^="{site}{c}"])' for c in "/?#")
        for site in (f"{s}://{h}" for h in OWN_HOSTS for s in ("https", "http"))
    )
    return (
        f'{scope} a[href^="http"]{own}::after{{content:"\\2009\\2197";'
        'content:"\\2009\\2197" / " (another site)";font-size:.85em}'
    )


ROUTES_CODE = "https://github.com/geoff-davis/walkbike-routes"
TOP = 5  # corners listed on a city page
# How far a city page's folds under its two tables reach (Geoff, 2026-12-19):
# the risky list to the rank the crash map and the printed list stop at, the stand-out
# list to the crash map's tenth, however many a big city has.
RISKY_FOLD = 20
STANDOUT_FOLD = 10


def _plain(why: str) -> str:
    """A routes study's reasons without its scoring points, such as " (+2)"."""
    return re.sub(r" \(\+\d+\)", "", why)


BUSIEST = re.compile(
    r"among the busiest (\d+)% of streets for car trips to the destination"
    r" \(such as school drop-off\)"
)


def _route_words(why: str, study: dict[str, Any]) -> str:
    """A routes study's reasons (``_plain``) as the city page says them. What the map lacks
    is said to be unrecorded, not absent. A study with a city's own list of sidewalks
    does not say its gaps are the map's; only a study of schools alone has car trips that
    are all school drop-off."""
    own = any(str(c).startswith("Local sidewalks:") for c in study.get("credits", []))
    recorded = "on record" if own else "recorded on the map"
    said = _plain(why).replace("no known sidewalk", f"no sidewalk {recorded} (check on site)")
    said = said.replace(
        "crosswalk unknown (none on the map)", "no crosswalk recorded on the map (check on site)"
    )
    if _noun(study) == "schools":
        said = BUSIEST.sub(r"in the top \1% of streets for school drop-off traffic", said)
    return said


# A routes study's priority places by mode, in this order; others follow by name.
MODES = {"walk": "Walking", "bike": "Biking"}
SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")


@dataclass(frozen=True)
class County:
    id: str
    name: str
    hospital: Path | None  # report stem: <stem>.html and <stem>.pdf


@dataclass(frozen=True)
class City:
    id: str
    name: str
    county: str
    folder: Path  # a bike-safety-ca output folder
    files: str  # the prefix of its map and PDFs, e.g. los-altos
    summary: str  # the prefix of its summary tables, e.g. los_altos
    routes: tuple[Path, ...] = ()  # walkbike-routes exports, each a folder with site.json
    # The map framings its config lists; None when it names no config (then found by name).
    prints: tuple[Print, ...] | None = None
    # Whether the build may write its printable report of priority corners
    # (``<city>/report/``); written only when the build is asked for reports.
    report: bool = False
    # True: its briefing's table leaves out where the city's plan names each place, while
    # a person checks the plan's pages against their sources.
    hold_brief_details: bool = False


@dataclass(frozen=True)
class Share:
    title: str
    description: str
    image: str = ""  # under site/images, such as images/share.png
    alt: str = ""


@dataclass(frozen=True)
class Site:
    title: str
    intro: str
    state_reports: tuple[Path, ...]
    counties: dict[str, County]
    cities: tuple[City, ...]
    contact: str = ""
    public: bool = False  # False: the build tells search engines to index nothing
    # True: the reports on priority corners say they are drafts and ask for comments.
    reports_draft: bool = False
    # The address the site is published at, such as ``https://example.org``. With one,
    # every page names its own address there, so the copies of the site at other
    # names (``www``, ``pages.dev``) are not listed as separate pages.
    url: str = ""
    # The folder the pages about places are under (``place:``, such as ``ca``; ``layout``).
    place: str = ""
    # The folder of method pages (``site/methods/*.md``), if there is one.
    methods: Path | None = None
    # The guide to using the site (``site/how-to.md``), if there is one.
    guide: Path | None = None
    # The Experimental page's words (``site/experimental.yaml``), if there are any.
    experimental: Path | None = None
    # Where the ``output/`` paths of ``site/experimental.yaml`` start (``--root``).
    root: Path = Path(".")
    # The folder of pictures those pages show (``site/images``), if there is one.
    images: Path | None = None
    # The known street redesigns (``config/streets/changes.yaml``) the city reports note.
    changes: Path | None = None
    # Local reports of what OpenStreetMap does not yet show (``LOCAL_FACILITIES``).
    local: Path | None = None
    # The city reports' written passages (``output/reports/<city>/narrative.json``),
    # read only when written from the same facts; and the repository they belong to,
    # for its plan sources (``actions/narrative.py``).
    narratives: Path | None = None
    repo: Path | None = None
    # The saved plan items (``data/plans/<city>_plan_items.json``), under --root like the
    # other data, where ``plan_items extract --root`` writes them.
    plans: Path | None = None
    # What a link to the home page shows when shared (``share:`` in cities.yaml): its
    # title, description and picture (under ``site/images``), as Open Graph and Twitter
    # card tags. The picture needs ``url``: a card names it by its whole address.
    share: Share | None = None
    # The corner pages' addresses the published site has had (``PUBLISHED_CORNERS``).
    published: frozenset[str] = frozenset()
    built: str = field(default_factory=lambda: date.today().strftime("%B %Y"))

    @property
    def layout(self) -> Layout:
        return Layout(self.place, frozenset(c.id for c in self.cities))

    def whole(self, rel: str) -> str:
        """The whole address of what the build writes at ``rel``; its path without ``url``."""
        return f"{self.url}/{self.layout.at(rel)}".lstrip("/")

    def shown(self, rel: str) -> str:
        """The address of what the build writes at ``rel`` as print shows it, or "" without
        ``url``."""
        whole = self.whole(rel).removesuffix("index.html")
        return re.sub(r"^https?://", "", whole) if self.url else ""


def _share(path: Path, raw: object) -> Share | None:
    """The home page's share card from ``share:`` in ``cities.yaml``, if it has one."""
    if raw is None:
        return None
    if not isinstance(raw, dict) or set(raw) - {"title", "description", "image", "alt"}:
        raise ValueError(f"{path}: share takes title, description, image and alt")
    for key in ("title", "description", "image", "alt"):
        if not isinstance(raw.get(key, ""), str):
            raise ValueError(f"{path}: share: {key} must be text")
    if not raw.get("title") or not raw.get("description"):
        raise ValueError(f"{path}: share needs a title and a description")
    image = raw.get("image", "")
    if image:
        if not image.startswith(IMAGES + "/") or ".." in image.split("/"):
            raise ValueError(f"{path}: share: image must be under {IMAGES}/, not {image!r}")
        # Only a picture the build copies (PICTURES), and one a card can show (not SVG).
        if Path(image).suffix.lower() not in PICTURES - {".svg"}:
            raise ValueError(
                f"{path}: share: image must be a PNG, JPEG or WebP picture, not {image!r}"
            )
        if not (path.parent / image).is_file():
            raise ValueError(f"{path}: share: no picture at {path.parent / image}")
        if not raw.get("alt"):
            raise ValueError(f"{path}: share: a picture needs alt text")
    return Share(raw["title"], raw["description"], image, raw.get("alt", ""))


def share_tags(site: Site, title: str | None = None, description: str = "") -> str:
    """A page's Open Graph and Twitter card tags: what a shared link to it shows. With
    no ``title`` they are the home page's, from ``share:``; another page gives its own
    title and description, and shows the home page's picture. The picture is named by
    its whole address under ``url``, as the cards require, so without ``url`` the card
    has no picture. The page's own address (``og:url``) is added with its canonical
    link (``add_addresses``), where the page's address is known."""
    s = site.share
    if s is None:
        return ""
    if title is None:
        title, description = s.title, s.description
    meta = [("property", "og:type", "website"), ("property", "og:site_name", site.title)]
    meta.append(("property", "og:title", title))
    if description:
        meta.append(("property", "og:description", description))
    pic = bool(s.image and site.url)
    if pic:
        meta += [
            ("property", "og:image", f"{site.url}/{quote(s.image)}"),  # a # or space in its name
            ("property", "og:image:alt", s.alt),
            ("name", "twitter:image:alt", s.alt),
        ]
    meta += [
        ("name", "twitter:card", "summary_large_image" if pic else "summary"),
        ("name", "twitter:title", title),
    ]
    if description:
        meta.append(("name", "twitter:description", description))
    return "".join(f'<meta {k}="{n}" content="{e(v)}">' for k, n, v in meta)


def website_data(site: Site) -> str:
    """What the site is, for search engines: a schema.org ``WebSite`` in JSON-LD, with
    its name, address and description. ``<`` is escaped, so no text closes the script."""
    data = {"@context": "https://schema.org", "@type": "WebSite", "name": site.title}
    if site.url:
        data["url"] = site.url + "/"
    if site.share:
        data["description"] = site.share.description
    text = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{text}</script>'


def _icons(up: str, icon: bool = True) -> str:
    """The site's icon (unless ``icon`` is false: a page that names its own), the one a
    phone keeps on its home screen, and the colour a browser may give its bar."""
    return (
        (f'<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">' if icon else "")
        + f'<link rel="apple-touch-icon" href="{up}apple-touch-icon.png">'
        f'<meta name="theme-color" content="{ACCENT}">'
    )


def load(path: Path, root: Path) -> Site:
    """Read ``cities.yaml``; output paths in it are relative to ``root``."""
    raw = yaml.safe_load(path.read_text())
    counties = {
        c["id"]: County(c["id"], c["name"], root / c["hospital"] if c.get("hospital") else None)
        for c in raw.get("counties", [])
    }
    cities = tuple(
        City(
            id=c["id"],
            name=c["name"],
            county=c["county"],
            folder=root / c["folder"],
            files=c["files"],
            summary=c["summary"],
            routes=tuple(root / r for r in c.get("routes", [])),
            # The city config is in this repository: relative to cities.yaml, not --root.
            prints=prints_of(path.parent / c["config"]) if c.get("config") else None,
            report=_switch(path, c, "report"),
            hold_brief_details=_switch(path, c, "hold_brief_details"),
        )
        for c in raw["cities"]
    )
    for key in ("public", "reports_draft"):
        if not isinstance(raw.get(key, False), bool):
            raise ValueError(f"{path}: {key} must be true or false, not {raw[key]!r}")
    url = raw.get("url", "")
    if not isinstance(url, str) or (url and not ADDRESS.fullmatch(url)):
        raise ValueError(
            f"{path}: url must be the site's address, like https://example.org with no"
            f" path or closing /, not {url!r}"
        )
    share = _share(path, raw.get("share"))
    for item_id in [*counties, *(c.id for c in cities)]:
        if not SLUG.fullmatch(item_id):
            raise ValueError(
                f"{path}: id must be lower-case letters, digits and -, not {item_id!r}"
            )
    if len({c.id for c in cities}) != len(cities):
        raise ValueError(f"{path}: two cities share an id")
    place = raw.get("place") or ""
    if wrong := layout.problem(place, {c.id for c in cities}, TOP_FOLDERS):
        raise ValueError(f"{path}: {wrong}")
    for city in cities:
        if city.county not in counties:
            raise ValueError(f"{path}: {city.name}: county {city.county!r} is not listed")
        if not city.folder.is_dir():
            raise ValueError(f"{path}: {city.name}: no output folder {city.folder}")
        for framing in city.prints or ():
            if framing.name in {*RESERVED, "predicted-risk"}:
                raise ValueError(
                    f"{path}: {city.name}: its config's framing {framing.name!r} has the name"
                    " the site gives the risk map, the intersection list or the map of"
                    f" {ranking.UNUSUAL.lower()}"
                )
    return Site(
        title=raw["title"],
        intro=raw["intro"],
        state_reports=tuple(root / r for r in raw.get("state_reports", [])),
        counties=counties,
        cities=cities,
        # A blank ``contact:`` is YAML's null: no address, so the draft notices still
        # show, without one to write to (RD-01).
        contact=str(raw.get("contact") or ""),
        public=raw.get("public", False),
        reports_draft=raw.get("reports_draft", False),
        url=url,
        place=place,
        share=share,
        methods=path.parent / "methods" if (path.parent / "methods").is_dir() else None,
        guide=path.parent / GUIDE if (path.parent / GUIDE).is_file() else None,
        experimental=(
            path.parent / experimental.SOURCE
            if (path.parent / experimental.SOURCE).is_file()
            else None
        ),
        root=root,
        images=path.parent / IMAGES if (path.parent / IMAGES).is_dir() else None,
        changes=path.parent.parent / CHANGES if (path.parent.parent / CHANGES).is_file() else None,
        local=(
            path.parent.parent / LOCAL_FACILITIES
            if (path.parent.parent / LOCAL_FACILITIES).is_file()
            else None
        ),
        narratives=root / NARRATIVES if (root / NARRATIVES).is_dir() else None,
        repo=path.parent.parent,
        plans=root / "data" / "plans",
        published=_published_here(path, cities),
    )


def _published_here(path: Path, cities: tuple[City, ...]) -> frozenset[str]:
    """``published_corners`` beside ``path``, each of a city the site shows: a page of a
    city left out of the config, or of a mistyped one, would be gone (KC-01)."""
    found = published_corners(path.parent / PUBLISHED_CORNERS)
    shown = {city.id for city in cities}
    missing = sorted({a.split("/", 1)[0] for a in found} - shown)
    if missing:
        raise ValueError(
            f"{path.parent / PUBLISHED_CORNERS}: corner pages of {', '.join(missing)}, which"
            f" {path.name} does not show; their pages would be gone"
        )
    return found


def published_corners(path: Path) -> frozenset[str]:
    """The corner page addresses in ``path`` (``PUBLISHED_CORNERS``), none without the file: one
    a line, ``<city>/corner/<streets>``; blank lines and ``#`` notes are skipped."""
    if not path.is_file():
        return frozenset()
    found = set()
    for number, raw in enumerate(path.read_text().splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split("/")
        if (
            len(parts) != 3
            or parts[1] != "corner"
            or not SLUG.fullmatch(parts[0])
            or _slug(parts[2]) != parts[2]
            or not parts[2]
        ):
            raise ValueError(f"{path}:{number}: not a corner page address: {line!r}")
        found.add(line)
    return frozenset(found)


def _switch(path: Path, item: Mapping[str, Any], key: str) -> bool:
    value = item.get(key, False)
    if not isinstance(value, bool):
        raise ValueError(f"{path}: {item.get('name')}: {key} must be true or false, not {value!r}")
    return value


# --- what a city page shows -------------------------------------------------


@dataclass
class Glance:
    years: tuple[int, int] | None = None
    cyclist: int = 0
    child: int = 0
    child_label: str = ""
    to: str = ""  # the last month the records cover, as "September 2026"; "" if not known
    # The records hold only part of that month (``records_partial``): "into" it, as the
    # reports say, not "to" or "through".
    partial: bool = False


def records_to(city: City) -> str:
    """The last month the city's crash records cover (``summary.records``), in words.

    The area's and the city's tables come from one download; the later is taken, since a
    small city's last crash can be months before the records end.
    """
    last = _records_end(city)
    if not last:
        return ""
    year, month = (int(v) for v in last.split("-"))
    return f"{date(year, month, 1):%B %Y}"


def _records_end(city: City) -> str:
    """``records_to``'s month as YYYY-MM; "" if not known."""
    found = []
    for prefix in ("area", city.summary):
        table = city.folder / "summary" / f"{prefix}_records.csv"
        if table.exists():
            last = str(pd.read_csv(table, dtype=str).get("last", pd.Series([""])).iloc[0])
            if re.fullmatch(r"\d{4}-\d{2}", last):
                found.append(last)
    return max(found, default="")


def records_partial(city: City) -> bool:
    """True when the records' last month (``records_to``) was not over when they were
    tabled: the table was written in that same month, so it holds only part of it."""
    last = _records_end(city)
    for prefix in ("area", city.summary):
        table = city.folder / "summary" / f"{prefix}_records.csv"
        if not last or not table.exists():
            continue
        # Only a table that reaches that month says whether it was over: one ending
        # earlier was written about another month (CPT-01).
        ends = str(pd.read_csv(table, dtype=str).get("last", pd.Series([""])).iloc[0])
        written = datetime.fromtimestamp(table.stat().st_mtime)
        if ends == last and f"{written:%Y-%m}" == last:
            return True
    return False


# A route study's priority places are crossings and streets, told apart by the letter their
# tag starts with. They need different fixes and are scored on different points, so each
# kind is listed apart, in the study's own order (Geoff, 2026-12-30).
ROUTE_KINDS = {"C": "Crossings", "S": "Streets"}
SHOWN = 3  # of each kind, for each mode; what a route map shows as it opens


def top_route_places(entries: Iterable[Mapping[str, Any]], mode: str) -> dict[str, list[Any]]:
    """The priority places of a route study shown for ``mode``, wherever the site shows only
    the first few: by kind (``ROUTE_KINDS``), the first ``SHOWN`` of each. A kind with fewer
    gives those alone, never made up from the other, and one with none is left out. A place
    whose tag names no kind goes under "", last."""
    kinds: dict[str, list[Any]] = {name: [] for name in (*ROUTE_KINDS.values(), "")}
    for place in entries:
        if str(place.get("mode", "")) == mode:
            kind = kinds[ROUTE_KINDS.get(str(place.get("tag") or "")[:1], "")]
            if len(kind) < SHOWN:
                kind.append(place)
    return {name: places for name, places in kinds.items() if places}


def _priorities(
    entries: list[dict],
    study: dict[str, Any] | None = None,
    crashes: Callable[[dict[str, Any]], str] = lambda place: "",
) -> list[tuple[str, str, int]]:
    """Each mode's first priority places (``top_route_places``) as (mode name, its lists,
    how many places are in them).

    The export orders one list by mode, worst first within each.  Walking and
    cycling are scored on different factors, so each mode is listed apart and
    never ranked against the other.  A school study's place says how many students the
    model sends through it (``_students``), under its reason or the reason its list shares,
    then the change the study found would help there and the ``crashes`` on record.
    """
    modes = sorted(
        {str(p.get("mode", "")) for p in entries},
        key=lambda m: (list(MODES).index(m) if m in MODES else len(MODES), m),
    )
    found = []
    for mode in modes:
        kinds = top_route_places(entries, mode)
        lists = "".join(
            (f"<h4>{e(kind)}</h4>" if kind else "") + _priority_list(chosen, study or {}, crashes)
            for kind, chosen in kinds.items()
        )
        n = sum(map(len, kinds.values()))
        found.append((MODES.get(mode, mode.capitalize() or "Other"), lists, n))
    return found


def _priority_list(
    chosen: list[dict[str, Any]], study: dict[str, Any], crashes: Callable[[dict[str, Any]], str]
) -> str:
    """One kind's priority places for one mode, in order (``_priorities``)."""
    reasons = [_route_words(str(p.get("why", "")), study) for p in chosen]
    shared = reasons[0] if len(chosen) > 1 and len(set(reasons)) == 1 else ""
    counts = [_students(p, study) for p in chosen]
    items = "".join(
        f"<li><b>{_on_the_route_map(p, study)}</b>"
        + ("" if shared or not why else f'<span class="sub">{e(why[:1].upper() + why[1:])}</span>')
        + (f'<span class="sub people">{e(n[:1].upper() + n[1:])}</span>' if n else "")
        + _under(_found_to_help(p, study))
        + _under(crashes(p))
        + "</li>"
        for p, why, n in zip(chosen, reasons, counts, strict=True)
    )
    said = f'<p class="sub">Each for the same reason: {e(shared)}</p>' if shared else ""
    return f"{said}<ol>{items}</ol>"


def _found_to_help(place: dict[str, Any], study: dict[str, Any]) -> str:
    return list_notes.found_to_help(place, study, _noun(study) == "schools")


def _priority_crashes(city: City) -> Callable[[dict[str, Any]], str]:
    """For a study's priority crossing, the line on its crashes on record in its own way of
    getting about, by the city's maps, in the years its intersections are ranked on."""
    sites, years = _sites(city), ranked_years(city)
    counted: dict[bool, Counter[int]] = {}
    for walking, name in ((False, "crash-map.html"), (True, WALKING_MAP)):
        page = found(city, name)
        rows = walking_corners.held(page.read_text(), "DATA") if page is not None else None
        counted[walking] = Counter(
            c["si"]
            for c in rows or []
            if c.get("si") is not None
            and years is not None
            and years[0] <= int(c.get("y") or 0) <= years[1]
        )

    def said(place: dict[str, Any]) -> str:
        walking = place.get("mode") == "walk"
        site = list_notes.site_of(place, sites)
        if site is None:  # 0 is an intersection's number too
            return ""
        return list_notes.crashes_here(counted[walking][site], years, walking)

    return said


def _on_the_route_map(place: dict[str, Any], study: dict[str, Any]) -> str:
    """A priority place's name, opening its study's route map there; the plain name where
    the export does not say where it is, or the study has no name to find its map by."""
    name = e(str(place.get("where", "")))
    to = (
        route_links.place_href(f"routes-{_slug(study['study'])}", place)
        if study.get("study")
        else ""
    )
    return f'<a href="{e(to)}">{name}</a>' if to else name


def _students(place: dict[str, Any], study: dict[str, Any]) -> str:
    """How many students a school study's model sends through a priority place, in the
    place's mode, as the crash map's pop-ups say it (``route_links.count``), or "". Schools
    add up, since each has its own students. Another kind of study gives no figure: its
    model has everyone near a station or a downtown go there, so its figures read as far
    more people than do."""
    if _noun(study) != "schools":
        return ""
    return route_links.count(float(place.get("people") or 0))


# What the figures beside a school study's priorities are, said once for the study.
STUDENTS_NOTE = (
    '<p class="sub counts">Student numbers are potential trips from the route model, not counts'
    " of real people or forecasts.</p>"
)


def glance(city: City) -> Glance:
    """Police-recorded bike crashes in the city, from its ``summary`` table."""
    table = city.folder / "summary" / f"{city.summary}_crashes_by_year.csv"
    if not table.exists():
        return Glance()
    found = pd.read_csv(table)
    years = pd.to_numeric(found.year, errors="coerce").dropna().astype(int)
    totals = found[found.year.astype(str) == "All years"]
    if totals.empty or years.empty:
        return Glance()
    cyclist_cols = [c for c in found.columns if str(c).startswith("Cyclist")]
    child_col = next((c for c in cyclist_cols if "or under" in str(c)), None)
    row = totals.iloc[0]
    return Glance(
        years=(int(years.min()), int(years.max())),
        cyclist=int(sum(int(row[c]) for c in cyclist_cols)),
        child=int(row[child_col]) if child_col else 0,
        child_label=str(child_col).removeprefix("Cyclist ") if child_col else "",
        to=records_to(city),
        partial=records_partial(city),
    )


def corners(city: City, n: int = TOP) -> list[dict[str, Any]]:
    """The city's top corners as the crash map lists them, if it has a ranking."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    if not path.exists():
        return []
    return ranking.markers(_top(city, n), ranking.period(path, None))


def _top(city: City, n: int = TOP) -> pd.DataFrame:
    """The ranking's first ``n`` corners on the city's risky list (its corner states')."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    held = states(city)
    assert held is not None
    return corner_states.risky_rows(_table(path), held).head(n).reset_index(drop=True)


def _table(path: Path) -> pd.DataFrame:
    """A ranking as ``ranking.read`` gives it, read once while the file stays as it was:
    every city page and the region page look at every other city's lists, and a ranking
    rewritten at the same path is read again (CLN-02). Not to be changed in place."""
    found = path.stat()
    return _read_table(path, found.st_mtime_ns, found.st_size)


@functools.lru_cache(maxsize=64)
def _read_table(path: Path, _mtime: int, _size: int) -> pd.DataFrame:
    """``_table``'s reading, kept for the path as last modified."""
    return ranking.read(path)


# A corner on two cities' lists is the same corner where they put it within this many
# degrees of each other (about 10 m), whatever each calls it.
SAME_CORNER = 1e-4


def _listed(
    city: City, deep: bool = False
) -> dict[str, list[tuple[int, str, list[str], tuple[float, float]]]]:
    """The city's top ``TOP`` corners in each view (``risk``, ``unusual``), in order: each
    corner's name, the cities across the line from it (``[""]`` for a corner on the line
    whose neighbour is not known, ``[]`` for one inside the city) and where it is
    (latitude, longitude; NaN where the ranking does not say). With ``deep``, the rows of
    the city page's folds too (``risky_reach``, ``standout_page``)."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    if not path.exists():
        return {"risk": [], "unusual": []}
    if deep:
        shown, folded = standout_page(city)
        both = None if shown is None else pd.concat([shown, folded]).sort_values("listed")
        top, odd = _top(city, risky_reach(city)), both
    else:
        top, odd = _top(city), first_listed(unusual(city))

    def across(row: pd.Series) -> list[str]:
        if str(row.get("on_city_line", "")).lower() != "true":
            return []
        shared = row.get("shared_with")
        return [c for c in shared.split("; ") if c] if isinstance(shared, str) else [""]

    def at(row: pd.Series) -> tuple[float, float]:
        where = pd.to_numeric(
            pd.Series([row.get("latitude"), row.get("longitude")]), errors="coerce"
        )
        return float(where[0]), float(where[1])

    def rows(
        table: pd.DataFrame | None,
    ) -> list[tuple[int, str, list[str], tuple[float, float]]]:
        if table is None:
            return []
        return [(n, ranking.label(row), across(row), at(row)) for n, row in numbered(table)]

    return {"risk": rows(top), "unusual": rows(odd)}


def _same_corner(
    listed: list[tuple[int, str, list[str], tuple[float, float]]], lat: float, lon: float
) -> int | None:
    """Which of a list's corners (its number, from 1) is the one at ``lat``, ``lon``: the
    nearest within ``SAME_CORNER``, and only if no other is as near (CLN-01): two
    junctions a few metres apart can both be in reach, and list order must not choose."""
    near = sorted(
        (math.hypot(la - lat, lo - lon), i)
        for i, _, _, (la, lo) in listed
        if abs(la - lat) <= SAME_CORNER and abs(lo - lon) <= SAME_CORNER
    )
    if not near or (len(near) > 1 and near[1][0] - near[0][0] <= 1e-7):
        return None
    return near[0][1]


def line_note(site: Site, city: City, view: str, number: int, name: str) -> str:
    """Under a corner on the city line, the city across it, and the corner's rank in that
    city's list of the same kind where it is in that city's top ``TOP`` too, as a tag:
    "On the boundary with Mountain View (#2 there)".  A corner can top two cities' lists, since each
    counts the crashes on its line whichever police filed them; without this a reader of
    one city's page sees a corner they think of as the neighbour's, unexplained.  The
    corner is the ``number``-th of the city's list, so two corners of one name keep their
    own notes; it is found in the neighbour's list by where it is, and without a place no
    rank is given (CLN-01).  Nothing for a corner inside the city, or where the list's
    ``number``-th corner is not ``name``. A corner in the city page's folds
    has its note too; the neighbour's rank is still from its first ``TOP``."""
    held = {n: (named, sides, at) for n, named, sides, at in _listed(city, deep=True)[view]}
    if number not in held or held[number][0] != name or not held[number][1]:
        return ""
    _, sides, at = held[number]
    return _line_tag(site, city, sides, at, lambda other: _listed(other)[view])


def walking_line_note(site: Site, city: City, corner: Corner) -> str:
    """``line_note`` for a corner of the walking list, from its map: the rank there is the
    neighbour's walking list's."""
    if corner.across is None:
        return ""

    def listed(other: City) -> list[tuple[int, str, list[str], tuple[float, float]]]:
        foot = on_foot(other)
        corners = foot.corners[:TOP] if foot else ()
        return [(c.number, c.name, list(c.across or ()), (c.lat, c.lon)) for c in corners]

    return _line_tag(site, city, corner.across, (corner.lat, corner.lon), listed)


def _line_tag(
    site: Site,
    city: City,
    sides: Sequence[str],
    at: tuple[float, float],
    theirs: Callable[[City], list[tuple[int, str, list[str], tuple[float, float]]]],
) -> str:
    """The tag of ``line_note``: the cities across (``sides``) from the corner ``at``, each
    with the corner's rank in its own list (``theirs``) where it is there."""
    lat, lon = at
    others = {c.name: c for c in site.cities if c.id != city.id}
    named = []
    for across in sides:
        if not across:
            continue
        other = others.get(across)
        listed = theirs(other) if other is not None else []
        rank = _same_corner(listed, lat, lon)
        there = f" (#{rank} there)" if rank is not None else ""
        named.append(f"{e(across)}{there}")
    # A short tag, in the city reports' words, not a sentence.
    return f' <span class="tag line">{ranking.boundary_words(named)}</span>'


# Roads the city does not run, by street key (``junctions.street_key``): state routes are
# keyed "RT <number>" (El Camino Real is RT 82), and a few state routes and Santa Clara
# County's expressways keep their own names.
STATE_ROUTE = re.compile(r"RT \d+")
STATE_NAMED = frozenset({"BAYFRONT EXPRESSWAY"})  # State Route 84
COUNTY_EXPRESSWAYS = frozenset(
    f"{name} EXPRESSWAY"
    for name in (
        "ALMADEN",
        "CAPITOL",
        "CENTRAL",
        "FOOTHILL",
        "LAWRENCE",
        "MONTAGUE",
        "OREGON",
        "SAN TOMAS",
    )
)


def road_owner(keys: str) -> str:
    """Who else runs a road at a corner, from its ranking's ``street_keys`` ("; " between
    keys): "On a state highway", "On a county expressway", both, or "" (review 3, M6).
    City staff want to know who owns the road before they act."""
    parts = [k.strip() for k in keys.split(";")]
    kinds = []
    if any(STATE_ROUTE.fullmatch(k) or k in STATE_NAMED for k in parts):
        kinds.append("a state highway")
    if any(k in COUNTY_EXPRESSWAYS for k in parts):
        kinds.append("a county expressway")
    return f"On {' and '.join(kinds)}" if kinds else ""


def road_note(city: City, view: str, number: int, name: str) -> str:
    """Under a corner, ``road_owner``'s note for the ``number``-th corner of the city's list
    (``risk`` or ``unusual``); nothing where that corner is not ``name`` or has no note."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    if not path.exists():
        return ""
    # Numbered as the city's page numbers them: without changed corners still watched,
    # and with those resting on too few crashes last (``unusual``).
    reach = risky_reach(city)
    table = _top(city, reach) if view == "risk" else unusual(city)
    # A stand-out corner's number is its place on the crash map's whole list (``listed``,
    # ``numbered``). A risky
    # corner's is its rank, to the end of the city page's fold.
    if table is None or not 1 <= number <= (
        min(reach, len(table)) if view == "risk" else len(table)
    ):
        return ""
    row = table.iloc[number - 1]
    if ranking.label(row) != name:
        return ""
    keys = row.get("street_keys")
    owner = road_owner(keys) if isinstance(keys, str) else ""
    return f'<span class="sub">{owner}</span>' if owner else ""


def risky_change(city: City, number: int, name: str) -> str:
    """The dated change note of the ``number``-th corner of the city's risky list, if it
    is ``name`` and is still watched or cleared after a change: it keeps its risky rank
    and says what was changed and when (Geoff, 2026-12-19), from the city's corner
    states (``States.risky_note``), to the end of the city page's fold
    (``risky_reach``). Nothing for any other corner."""
    held = states(city)
    reach = risky_reach(city)
    if held is None or not 1 <= number <= reach:
        return ""
    top = _top(city, reach)
    if number > len(top) or ranking.label(top.iloc[number - 1]) != name:
        return ""
    return held.risky_note(top.iloc[number - 1]["rank"]) or ""


def _risky_change_html(city: City, number: int, name: str) -> str:
    """``risky_change`` as a line under the corner's name."""
    note = risky_change(city, number, name)
    return f'<span class="sub change-note">{e(note)}</span>' if note else ""


def _drops(city: City) -> pd.DataFrame | None:
    """The city's table of falls in police reporting (``report`` writes it), if any."""
    path = city.folder / "summary" / f"{city.summary}_reporting.csv"
    return pd.read_csv(path, dtype={"reporting_agency": str}) if path.exists() else None


def _short_said(city: City) -> str | None:
    """``checks.reporting.short_caution`` from the city's short years table (``report``
    writes it), if it has one and it flags a year."""
    if getattr(city, "folder", None) is None:
        return None
    path = city.folder / "summary" / f"{city.summary}_reporting_years.csv"
    return reporting.short_caution(pd.read_csv(path), city.name) if path.exists() else None


def reporting_notes(city: City) -> list[str]:
    """The detail of lasting falls in police reporting for the city (``report`` writes the
    table); none without the table. Where the yearly check flagged years, which
    ``reporting_caution`` names, only the department and its counts
    (``checks.reporting.drop_details``), so no page gives the city two spans; else the
    falls check's own warnings (``drop_notes``)."""
    drops = _drops(city)
    if drops is None:
        return []
    if _short_said(city):
        return reporting.drop_details(drops, city.name)
    return reporting.drop_notes(drops, city.name)


def reporting_caution(city: City) -> str | None:
    """The one sentence on the city's police reporting (``checks.reporting.short_caution``
    from the short years table, else ``caution`` from the falls table) that
    every page with its crash figures carries; None when the reporting check found no fall
    or the city has no report folder."""
    if getattr(city, "folder", None) is None:
        return None
    said = _short_said(city)
    if said:
        return said
    drops = _drops(city)
    return None if drops is None else reporting.caution(drops, city.name)


# Beside a figure of a city whose police reports appear to run short (site review
# 2026-12-21): the city's page says which years, and how many.
MISSING = "some reports missing"


def missing_mark(city: City) -> str:
    """``MISSING`` as a small mark after a city's crash figure or its name, where the city
    page carries ``reporting_caution``; "" elsewhere."""
    said = reporting_caution(city)
    return f' <span class="sub missing" title="{e(said)}">{MISSING}</span>' if said else ""


def caution_block(city: City) -> str:
    """``reporting_caution`` as a page's note, in the city page's reporting style."""
    said = reporting_caution(city)
    return (
        f'<div class="reporting"><p class="why">{WARN_ICON}<span>{e(said)}</span></p></div>'
        if said
        else ""
    )


def with_caution(body: str, city: City) -> str:
    """``body`` with ``caution_block`` after its first heading (at the top with none)."""
    block = caution_block(city)
    if not block:
        return body
    at = body.find("</h1>")
    return body[: at + 5] + block + body[at + 5 :] if at >= 0 else block + body


def reports_stopped(city: City) -> bool:
    """Whether the page's date line points out a department that stopped filing
    (``reporting.stopped``, #191)."""
    drops = _drops(city)
    return drops is not None and reporting.stopped(drops, _records_end(city))


def chart_to(city: City, to: str) -> str:
    """The month the yearly chart's records run to, in words: the page's ``records_to``
    (``to``), or the later month to which the reporting check read the records where it
    found a department that filed nothing (#340). The page's month is the last crash
    recorded in the area, which comes early when a department stops filing: the chart
    then does not call that year part of one."""
    drops = _drops(city)
    if drops is None or not reporting.stopped(drops, _records_end(city)):
        return to
    months = drops.to_month.astype("string").fillna("")
    stop = months.str.fullmatch(r"\d{4}-\d{2}") & pd.to_numeric(drops.after, errors="coerce").eq(0)
    year, month = (int(v) for v in str(months[stop].max()).split("-"))
    return f"{date(year, month, 1):%B %Y}"


def by_year(city: City) -> list[tuple[int, int]]:
    """The city's police-recorded injury crashes of every kind in each year, from its
    ``summary`` table: what a change in police reporting shows in. None without it."""
    table = city.folder / "summary" / f"{city.summary}_crashes_by_year.csv"
    if not table.exists():
        return []
    found = pd.read_csv(table)
    found = found[pd.to_numeric(found.year, errors="coerce").notna()]
    kinds = [c for c in found.columns if c != "year"]
    return [(int(row["year"]), int(sum(int(row[c]) for c in kinds))) for _, row in found.iterrows()]


def years_chart(city: City, to: str = "") -> str:
    """A small bar chart of the city's injury crashes by year, so a change in reporting
    can be seen beside the note that tells of it. ``to`` is the last month the records
    cover ("November 2026"): the last year's bar is then said to be part of a year."""
    found = dict(by_year(city))
    # A year with no crash has no row in the summary: every year from the first to the
    # last the records cover is shown, a missing one as zero.
    end = int(to.split()[-1]) if re.fullmatch(r"[A-Z][a-z]+ \d{4}", to) else None
    if not found:
        return ""
    # The summary's first year starts the chart; the records' end can only extend it.
    first, last_row = min(found), max(found)
    counts = [(y, found.get(y, 0)) for y in range(first, max(last_row, end or 0) + 1)]
    if len(counts) < 2:
        return ""
    top = max(n for _, n in counts) or 1
    width, height, gap = 36, 90, 8
    last = counts[-1][0]
    # A year the records end inside is part of one; December ends it, unless the records
    # hold only part of it (``records_partial``). Its bar is marked where it stands, and
    # the month the records reach is said under the bars, so a short last bar is not read
    # as a fall in crashes (#309).
    inside = bool(to) and to == records_to(city) and records_partial(city)
    part = end == last and (inside or not to.startswith("December"))
    star = {last: "*"} if part else {}
    bars = []
    for i, (year, n) in enumerate(counts):
        x, h = i * (width + gap), round(height * n / top)
        bars.append(
            f'<rect x="{x}" y="{18 + height - h}" width="{width}" height="{h}"/>'
            f'<text x="{x + width / 2}" y="{14 + height - h}">{n}</text>'
            f'<text x="{x + width / 2}" y="{height + 34}">{year}{star.get(year, "")}</text>'
        )
    span = len(counts) * (width + gap) - gap
    # Every injury crash, not only bike crashes: a gap in an agency's reporting shows in
    # all of its reports, and a reader beside the page's bike count is told which (#220).
    # Said above the bars, so what is counted is known before the first count (#309).
    said = f"Police-reported injury crashes involving all road users in {city.name}, by year"
    within = f"{last} (January {'into' if inside else 'to'} {to.split()[0]})" if part else ""
    words = ", ".join(f"{within or year if year == last else year}: {n}" for year, n in counts)
    # A phone's column is too narrow for the bars side by side at a size their figures
    # read at: there the same counts are a bar per line, the year and the count beside
    # it, which fits any width. Only one of the two is shown, so it is read once.
    rows = (
        f'<ol class="years-list" aria-label="{e(said)}">'
        + "".join(
            f'<li><span class="y">{year}{star.get(year, "")}</span><span class="bar">'
            f'<span style="width:{100 * n / top:.0f}%"></span></span>'
            f'<span class="n">{n}</span></li>'
            for year, n in counts
        )
        + "</ol>"
    )
    note = (
        f'<p class="part">*{last} is part of a year: the records run'
        f" {'into' if inside else 'through'}"
        f" {e(to)}.</p>"
        if part
        else ""
    )
    return (
        f'<figure class="years"><figcaption>{e(said)}</figcaption>'
        f'<svg viewBox="0 0 {span} {height + 40}" width="{span}"'
        f' height="{height + 40}" role="img" aria-label="{e(said)}. {e(words)}.">'
        f"{''.join(bars)}</svg>{rows}{note}</figure>"
    )


def estimated(city: City) -> bool:
    """Whether the city's ranking gives expected counts (``ranking.has_estimates``)."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    return path.exists() and ranking.has_estimates(pd.read_csv(path))


def _any_watching(table: pd.DataFrame | None) -> bool:
    """Whether any corner in ``table`` (``unusual``'s) is a changed one still being
    watched (not cleared), as the city's corner states say."""
    if table is None or table.empty or "change_state" not in table:
        return False
    return bool(table.change_state.eq("watching").any())


def map_crashes(city: City) -> list[dict[str, Any]] | None:
    """The bike crashes the city's crash map holds, as much of each as says where, when
    and how serious (``si``, ``y``, ``sv``); ``None`` without a map that holds them."""
    page = found(city, "crash-map.html")
    if page is None:
        return None
    held = page.stat()
    return _read_crashes(page, held.st_mtime_ns, held.st_size)


@functools.lru_cache(maxsize=64)
def _read_crashes(page: Path, _mtime: int, _size: int) -> list[dict[str, Any]] | None:
    """``map_crashes``'s reading, kept for the page as last modified."""
    crashes = ranking.held_crashes(page.read_text())
    if crashes is None:
        return None
    return [{k: c.get(k) for k in ("si", "y", "sv")} for c in crashes]


_STATES: dict[tuple[Any, ...], corner_states.States] = {}


def _route_inputs(studies: list[dict[str, Any]]) -> tuple[tuple[str, int | None, int | None], ...]:
    """Each file the route studies' use at corners is read from (``facts.route_use``):
    its path, modification time and size, or none where it is missing."""
    from bike_safety_ca.actions import facts  # it imports this module

    files: list[Path] = []
    for study in studies:
        folder = Path(study["_folder"])
        files += [folder / "site.json", folder.parent / "manifest.json"]
        runs = facts.first_runs(study)
        for dest in study.get("destinations", []):
            for mode in ("walk", "bike"):
                if mode in runs:
                    files.append(folder.parent / str(dest.get("id")) / runs[mode] / "flows.parquet")
    found: list[tuple[str, int | None, int | None]] = []
    for file in files:
        try:
            held = file.stat()
        except OSError:
            found.append((str(file), None, None))
        else:
            found.append((str(file), held.st_mtime_ns, held.st_size))
    return tuple(found)


def _stamp(path: Path | None) -> tuple[str, int, int] | None:
    try:
        held = path.stat() if path is not None else None
    except OSError:
        return None
    return (str(path), held.st_mtime_ns, held.st_size) if held is not None else None


def states(city: City) -> corner_states.States | None:
    """The city's corner states (``report.corner_states``): which corners stand out and
    where each is on that list, which rest on too few crashes, which are kept for their
    school routes, what a listed change does to each, and the risky list's order. Every
    page reads them here. Those the report step wrote beside the ranking, checked to be
    from the city's change file and route studies; for a folder made before the report
    step wrote them, decided here by the same rule, from the crash map's crashes.
    ``None`` without a ranking."""
    folder = getattr(city, "folder", None)  # a stand-in city may have none
    if folder is None:
        return None
    path = folder / "ranking" / "intersection_ranking.csv"
    if not path.exists():
        return None
    changes = city.folder / changed.FILE
    routes = tuple(getattr(city, "routes", None) or ())
    held = corner_states.load(path)
    if held is not None:
        corner_states.check_inputs(
            held, corner_states.path_for(path), changes, corner_states.route_names(routes)
        )
        # States written with no crash map to read (a summary-only run) do not know the
        # corners' serious crashes, which order the few-crash corners. Beside a map that
        # holds them they would list those corners otherwise than the map: stop (SL-05).
        if held.has_standouts and not held.severity and map_crashes(city) is not None:
            raise corner_states.StaleStates(
                f"{corner_states.path_for(path)} was written with no crash map's crashes,"
                f" but {found(city, 'crash-map.html')} holds them: remake the report folder"
            )
        return held
    # Keyed on what the states are decided from, so a ranking, map, change file or
    # route study written again at the same path is read again (SK-03).
    key = (
        _stamp(path),
        _stamp(found(city, "crash-map.html")),
        _stamp(changes),
        _stamp(corner_states.notes_path(path)),
        _route_inputs(route_studies(city)) if routes else (),
    )
    if key not in _STATES:
        _STATES[key] = corner_states.States(
            corner_states.decide(
                path,
                crashes=map_crashes(city),
                years=ranked_years(city),
                changes=changed.load(changes),
                school=lambda points: _school_students(city, points),
                changes_digest=corner_states.digest(changes),
                routes=corner_states.route_names(routes),
            )
        )
    return _STATES[key]


# By place (latitude, longitude): ``why_here.school``'s line for walking (True) and biking.
Schooled = Mapping[tuple[float, float], Mapping[bool, str]]
NO_SCHOOLS: Schooled = MappingProxyType({})


def _schooled(city: City, points: Iterable[tuple[float, float]]) -> Schooled:
    """The lines on the students a school day on modeled routes to school through each of
    ``points``: those on foot and those by bike apart, never added up, since a study sends
    the same students once each way. Nothing in a city without a route study."""
    from bike_safety_ca.actions import facts  # it imports this module

    spots = list(dict.fromkeys(points))
    if not spots or not tuple(getattr(city, "routes", None) or ()):
        return {}
    uses = facts.route_use(route_studies(city), spots)
    return {
        spot: {
            walking: why_here.school(use.people(mode, schools_only=True), walking)
            for walking, mode in ((True, "walk"), (False, "bike"))
        }
        for spot, use in zip(spots, uses, strict=True)
    }


def _school_note(held: Schooled, lat: Any, lon: Any, walking: bool) -> str:
    """One place's line from ``_schooled``; "" without one."""
    return held.get((float(lat), float(lon)), {}).get(walking, "")


def _listed_points(city: City) -> list[tuple[float, float]]:
    """Where every intersection in the city page's lists is."""
    odd, foot = unusual(city), on_foot(city)
    points = [(r.latitude, r.longitude) for _, r in odd.iterrows()] if odd is not None else []
    points += [(c.get("lat"), c.get("lon")) for c in corners(city, risky_reach(city))]
    if foot:
        points += [(c.lat, c.lon) for c in foot.corners[:STANDOUT_FOLD]]
        points += [(c.lat, c.lon) for c in foot.risky]
    return [(float(la), float(lo)) for la, lo in points if on_earth(la) and on_earth(lo)]


def _school_students(city: City, points: list[tuple[int, float, float]]) -> dict[int, int]:
    """For ``states`` decided here: the students a school day on the city's route
    studies' modeled routes through each weak corner (``points``: intersection and
    place), for those heavily used by children; none for a city without a route study."""
    if not tuple(getattr(city, "routes", None) or ()):
        return {}
    return dict(corner_states.schools_from(route_studies(city))(points))


def school_kept(city: City) -> dict[int, int]:
    """By intersection, the students a school day on modeled routes to school through
    each stand-out corner resting on too few crashes that is heavily used by children
    (``facts.heavy_school``, from the city's route studies as its report reads them),
    as the city's corner states hold them: such a corner may fill the city page's
    remaining top rows, after every stronger corner (Geoff, 2026-12-18). Nothing for a
    city without a route study."""
    held = states(city)
    return held.school() if held is not None else {}


def unusual(city: City, watched: bool = False) -> pd.DataFrame | None:
    """The city's corners with unusually many crashes, as its corner states list them
    (``corner_states.listing_rows``); ``None`` if its ranking cannot say. A changed
    corner still being watched or cleared (``report.changed``) is left out, as the crash
    map leaves it out of its list, unless ``watched``. Those resting on too few crashes
    come after the others, marked ``weak``, as the crash map lists them."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    held = states(city)
    if held is None or not path.exists():
        return None
    return corner_states.listing_rows(_table(path), held, watched)


# How a crash map holds the corners with unusually many crashes that it can show
# (``UNUSUAL`` in ``report/movement_map.html``), when it holds at least one. A map
# made before it had that view holds none.
MAP_UNUSUAL = re.compile(r'\bconst\s+UNUSUAL\s*=\s*\{\s*"y"\s*:\s*"[^"]*"\s*,\s*"c"\s*:\s*\[\s*\{')


MAP_CORNERS = ranking.MAP_CORNERS


def first_listed(table: pd.DataFrame | None, n: int = TOP) -> pd.DataFrame | None:
    """The first ``n`` of ``unusual``'s corners a page lists: never one resting on too
    few crashes (``weak``), as the printed report keeps those out of its numbered places
    (Geoff, 2026-12-18), unless heavily used on routes to school (``school_kept``): such
    a corner may fill the rows left after every stronger one. The others stay on the
    crash map's full list, at its end. The shared order (``corner_states.ORDER``) puts
    those kept for school routes before the other weak ones, so these are the list's
    first numbers, with no gap."""
    if table is None:
        return None
    if "weak" not in table:
        return table.head(n)
    kept = ~table.weak.astype(bool)
    if "school_trips" in table:
        kept |= table.school_trips.fillna(0).astype(int) > 0
    return table[kept].head(n)


def numbered(table: pd.DataFrame) -> list[tuple[int, pd.Series]]:
    """``first_listed``'s rows with their numbers on the crash map's list (``listed``,
    from the city's corner states), so a page, its links and its lookups number a corner
    as the map does; a table without them is numbered from 1."""
    out = []
    for i, (_, row) in enumerate(table.iterrows(), start=1):
        listed = row.get("listed")
        out.append((int(listed) if listed is not None and not pd.isna(listed) else i, row))
    return out


def risky_reach(city: City) -> int:
    """How far down the risky list the city page goes, its "Show more" fold included:
    ``RISKY_FOLD``, or fewer where the crash map shows fewer (the corner states'
    ``risky_top``), never fewer than ``TOP``."""
    held = states(city)
    if held is None:
        return TOP
    return max(TOP, min(RISKY_FOLD, int(held.data.get("risky_top") or RISKY_FOLD)))


def standout_page(city: City) -> tuple[pd.DataFrame | None, pd.DataFrame | None]:
    """The stand-out corners the city page lists: those in its table (``first_listed``)
    and those under its "Show more" fold, the rest of the crash map's first
    ``STANDOUT_FOLD`` (by ``listed``, the map's number), in the map's order: a corner on
    too few crashes the table leaves out is there, with the same words as on the map.
    A table left empty (every corner on too few crashes, none kept for school routes)
    still has the fold, so the page holds the map's first numbers. ``None`` twice when the
    ranking cannot say."""
    odd = unusual(city)
    if odd is None:
        return None, None
    shown = first_listed(odd)
    assert shown is not None
    numbers = pd.Series([n for n, _ in numbered(odd)], index=odd.index)
    folded = odd[(numbers <= STANDOUT_FOLD) & ~odd.index.isin(shown.index)]
    return shown, folded


def watching(city: City) -> list[dict[str, Any]]:
    """The city's stand-out corners still watched after a change (not cleared), from its
    corner states, in the crash map's list order: the corners its dashed rings mark."""
    held = states(city)
    if held is None:
        return []
    return [
        c for c in held.listing(watched=True) if (c.get("change") or {}).get("state") == "watching"
    ]


# Where a crash map's page holds the corners where one kind of crash stands out
# (``report.kinds``), as ``report/movement_map.html`` has them.
MAP_KINDS = re.compile(r"\bconst\s+KINDS\s*=\s*")
MAP_STUDY = re.compile(r"\bconst\s+STUDY\s*=\s*")


def _map_list(city: City, start: re.Pattern[str]) -> list[dict[str, Any]]:
    """A list the city's crash map holds (``MAP_KINDS``, ``MAP_STUDY``); none for a map
    made before it held one, or one that cannot be read."""
    page = found(city, "crash-map.html")
    text = page.read_text() if page is not None else ""
    at = start.search(text)
    if at is None:
        return []
    try:
        held = json.JSONDecoder().raw_decode(text, at.end())[0]
    except ValueError:
        return []
    return [c for c in held if isinstance(c, dict)] if isinstance(held, list) else []


def kind_corners(site: Site, city: City, up: str = "") -> list[what_helps.Corner]:
    """The corners the city's crash map marks where one kind of crash is unusually common
    (its "kinds" marks, from the report's own test), if that kind points to a change: each counted
    as its own page counts and linking to that page, else to the crash map; ``up`` goes
    before each address."""
    marks = [m for m in _map_list(city, MAP_KINDS) if {"n", "k", "lat", "lon"} <= set(m)]
    if not marks:
        return []
    from bike_safety_ca.site import corner_history, corner_pages

    data = corner_pages.held(city, site)
    pages = corner_pages.by_place(city, site, on_foot(city))
    controls = why_here.controls(city.id)
    out: list[what_helps.Corner] = []
    for mark in marks:
        spot = {"lat": mark["lat"], "lon": mark["lon"]}
        rows = corner_pages._within(corner_history.crashes(data, spot), ranked_years(city))
        page = corner_pages.href_at(pages, mark["n"], mark["lat"], mark["lon"])
        found = what_helps.corner(
            mark["n"],
            up + (page or f"crash-map.html?corner={mark['lat']},{mark['lon']}"),
            mark["k"],
            rows,
            controls.get(mark["n"], ""),
        )
        if found is not None:
            out.append(found._replace(at=(float(mark["lat"]), float(mark["lon"]))))
    return out


def study_streets_top(city: City, n: int = 3) -> list[str]:
    """The first ``n`` streets to study (``report.study_streets``' table in the city's
    folder), each named as the crash map and the report name it; none without the
    table."""
    from bike_safety_ca.report import study_streets

    table = study_streets.table(city.folder, n)
    if table.empty:
        return []
    full = study_streets.full_names(city.folder / "ranking" / "intersection_ranking.csv")
    return [study_streets.full_name(study_streets.label(name), full) for name in table.index]


def as_listed(city: City, held: Any) -> Any:
    """A crash map's stand-out corners (its ``UNUSUAL``) as the site lists them: in the
    order of the city's corner states, those resting on too few crashes last, every
    corner numbered again (``corner_states.map_lists``). A map made before the map put
    them last, or before its list came from the states, is then numbered as the city
    page numbers it, and one made since is as it was. Anything not in the form the map
    writes, or a city whose corners' crashes the states did not read (no map crashes:
    ``States.severity``), is left as it is."""
    found = states(city)
    if found is None or not found.severity:
        return held
    if not isinstance(held, dict) or not isinstance(held.get("c"), list):
        return held
    if not all(isinstance(c, dict) for c in held["c"]):
        return held
    try:
        return corner_states.map_lists(found, held, (), ranked_years(city))[0]
    except KeyError, TypeError, ValueError:
        return held


def _held_map(text: str) -> tuple[Any, int, int] | None:
    """A crash map's ``UNUSUAL`` and where it is in the page's text; ``None`` without one
    that reads."""
    at = MAP_CORNERS.search(text)
    if at is None:
        return None
    try:
        held, end = json.JSONDecoder().raw_decode(text, at.end())
    except ValueError:
        return None
    return held, at.end(), end


def _map_unusual(city: City) -> list[dict[str, Any]]:
    """The crash map's corners with unusually many crashes, as the site lists them
    (``as_listed``); none for a map made before it held them or a page that cannot be
    read."""
    page = found(city, "crash-map.html")
    read = _held_map(page.read_text()) if page is not None else None
    held = as_listed(city, read[0]) if read is not None else None
    corners = held.get("c") if isinstance(held, dict) else None
    return [c for c in corners if isinstance(c, dict)] if isinstance(corners, list) else []


def relist_map(page: Path, city: City) -> None:
    """Write the copy of the city's crash map at ``page`` with its stand-out corners as
    the site lists them (``as_listed``), so a map made before weak corners went last
    numbers them as the city page, its links and the corner pages do."""
    text = page.read_text()
    read = _held_map(text)
    if read is None:
        return
    held, start, end = read
    listed = as_listed(city, held)
    if listed == held:
        return
    written = json.dumps(listed, separators=(",", ":"))
    for mark, safe in SCRIPT_SAFE.items():
        written = written.replace(mark, safe)
    page.write_text(text[:start] + written + text[end:])


def map_spots(city: City) -> dict[tuple[int, str], int]:
    """The intersection number (``si``, as the map's crashes have it) of each corner with
    unusually many crashes the city's crash map holds, by its number in the list and its
    streets. The two together are the key, so a map made from another ranking than the
    page's gives a corner nothing, not another's; a corner missing here may still be on
    the map under another number."""
    return {
        (c["c"], c["n"]): c["si"]
        for c in _map_unusual(city)
        if type(c.get("c")) is int and type(c.get("si")) is int and isinstance(c.get("n"), str)
    }


MAP_RANKED = re.compile(r"\bconst\s+RANKED\s*=\s*")


class _Links(HTMLParser):
    """Whether a crash map says that its address can name a corner to open
    (``corner=``): ``<meta name="crash-map-links" content="corner">`` in its head, as
    ``report/movement_map.html`` has it. A map made before it could holds the same
    lists of corners, and ignores the name. Read as a browser reads the page, so the
    same words in a comment or a script, or after the head, declare nothing."""

    def __init__(self, text: str) -> None:
        super().__init__()
        self.corner = False
        self._head = True
        self.feed(text)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "body":
            self._head = False
        held = dict(attrs)
        if (
            self._head
            and tag == "meta"
            and (held.get("name") or "").lower() == "crash-map-links"
            and "corner" in (held.get("content") or "").lower().split()
        ):
            self.corner = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "head":
            self._head = False


def on_earth(value: object) -> TypeGuard[float]:
    """Whether ``value`` is a number that can be a latitude or a longitude (so not NaN
    either), which is what ``as_the_map`` can write."""
    return isinstance(value, int | float) and not isinstance(value, bool) and abs(value) <= 180


def as_the_map(value: float) -> str:
    """A latitude or longitude as the crash map's page writes it when it keys a corner
    by its place: JavaScript's ``value.toFixed(5)``, which rounds the number's exact
    value and sends a tie away from zero. Python's own ``f"{value:.5f}"`` sends a tie
    to the even digit, so 34.015625 would be written ...62 where the map has ...63,
    and the map would not know the corner."""
    return str(Decimal(value + 0.0).quantize(Decimal("0.00001"), rounding=ROUND_HALF_UP))


def map_places(city: City) -> dict[str, dict[tuple[int, str], str]]:
    """Where the city's crash map holds each corner it lists, for a link that opens the
    map at that corner: by the map's view (``risk``, ``unusual``), then by the corner's
    number in that list and its streets, the place as the map's address names it
    (``corner=`` in ``report/movement_map.html``: latitude and longitude to five places).

    The place is the map's own, and the number and the streets together are the key, so
    a map made from another ranking than the page's, or before it listed corners, gives
    a corner no link and never another corner's. A map made before its address could
    name a corner (``_Links``) gives none either: it would open on the whole list.
    """
    page = found(city, "crash-map.html")
    text = page.read_text() if page is not None else ""
    if not _Links(text).corner:
        return {"risk": {}, "unusual": {}}

    def held(start: re.Pattern[str]) -> Any:
        at = start.search(text)
        if at is None:
            return None
        try:
            return json.JSONDecoder().raw_decode(text, at.end())[0]
        except ValueError:
            return None

    def places(corners: Any) -> dict[tuple[int, str], str]:
        out: dict[tuple[int, str], str] = {}
        for corner in corners if isinstance(corners, list) else []:
            if not isinstance(corner, dict):
                continue
            number, streets = corner.get("c"), corner.get("n")
            where = [
                as_the_map(value)
                for value in (corner.get("lat"), corner.get("lon"))
                if on_earth(value)
            ]
            if (
                isinstance(number, int)
                and not isinstance(number, bool)
                and isinstance(streets, str)
                and len(where) == 2
            ):
                out[(number, streets)] = ",".join(where)
        return out

    unusual_held = as_listed(city, held(MAP_CORNERS))
    return {
        "risk": places(held(MAP_RANKED)),
        "unusual": places(unusual_held.get("c") if isinstance(unusual_held, dict) else None),
    }


def _on_the_map(name: str, view: str, place: str | None) -> str:
    """A listed corner's name: a link that opens the crash map at that corner, in the
    view that lists it, when the map holds the corner (``map_places``)."""
    if place is None:
        return e(name)
    return (
        f'<a href="crash-map.html?view={view}&amp;corner={place}"'
        f' title="Open this intersection on the crash map">{e(name)}</a>'
    )


NAMES_OPEN = ". An intersection's name opens it on the map."


def shows_unusual(city: City) -> bool:
    """Whether the city's crash map can show its corners with unusually many crashes."""
    page = found(city, "crash-map.html")
    return page is not None and MAP_UNUSUAL.search(page.read_text()) is not None


def study_street(city: City, name: str) -> str | None:
    """The street ``name`` as the crash map's streets to study name it, where that view has
    it (a corner's name can say which end: "West Homestead Road"), else ``None``."""

    def plain(street: object) -> str:
        return re.sub(movement.COMPASS_PREFIX, "", str(street)).casefold()

    for s in _map_list(city, MAP_STUDY):
        if plain(s.get("name")) == plain(name):
            return str(s["name"])
    return None


def street_line(row: Any) -> str:
    """The line under a corner's name saying that crashes are high along its street too
    (``corner_states.street_line``); nothing for a corner without that note."""
    note = row.get("street")
    if not isinstance(note, dict):
        return ""
    return f'<span class="sub street-line">{e(corner_states.street_line(note))}</span>'


def school_line(row: Any, biking: str) -> str:
    """The line of a corner resting on too few crashes kept on a page for its use
    on routes to school (``school_kept``): ``biking``, its line on students biking through,
    or where it was kept for those walking, that; nothing for any other corner."""
    students = ranking.school_trips(row)
    return biking or why_here.school(students, True) if students else ""


def _biking(heading: str, walking: bool) -> str:
    """A biking list's heading, which says so only beside a walking one."""
    return f"Biking: {heading[0].lower()}{heading[1:]}" if walking else heading


def _unusual(
    site: Site,
    city: City,
    pictured: bool = False,
    walking: bool = False,
    others: Mapping[tuple[str, int], str] = MappingProxyType({}),
    schooled: Schooled = NO_SCHOOLS,
) -> str:
    """The city page's section of corners with unusually many crashes, a section of its
    own (``id="unusual"``) listed among the page's sections, if the ranking has a stand-out
    test; nothing if it has none.

    The section opens with one sentence of what the listed corners have on record against
    what similar intersections would usually have (``listed_finding``), ahead of its
    definition. The first ``TOP`` are listed, each with its record against its background
    and whether that could be chance; one on another of the page's lists too
    says so where ``others`` has its note (``_other_lists``). The rest of the crash map's first ``STANDOUT_FOLD`` follow under a closed
    "Show more" fold, numbered as the map numbers them (``standout_page``).
    Each corner says why it is here, and what is worth looking at where its crashes share
    something that points to it (``why_here``). A link leads to all of them
    on the crash map, if the map was made with that view. Then the crash map's other views
    of the city's streets and corners, each under its own heading (``_other_views``), and
    the corners the city has changed and is still watching (``_watching``). The caller
    adds the way back to the list of sections. ``walking``: a walking list is beside it.
    """
    corners = unusual(city)
    if corners is None:
        # No stand-out test to show: the page puts the crash map's other views, which stand
        # on their own inputs, under the risky intersections.
        return ""
    # Emptied by moving every qualifying corner to "Changed, still watching" (CS-06)?
    held = unusual(city, watched=True) if corners.empty else None
    watched_all = held is not None and not held.empty
    # Some of them still watched (dashed rings on the map), or every one cleared after its
    # watching years (no mark at all: WR-02).
    still_watched = watched_all and _any_watching(held)
    places = map_places(city)["unusual"]
    # The city's corner pages by place, read only where a folded row or a watched corner
    # needs them.
    pages = functools.cache(lambda: corner_pages.by_place(city, site, on_foot(city)))
    years = ranked_years(city)
    period = f"in {years[0]}–{years[1]}" if years else "on record"

    page = found(city, "crash-map.html")
    shared = why_here.patterns(page.read_text(), years) if page is not None else {}
    spots = map_spots(city)
    controls = why_here.controls(getattr(city, "id", ""))

    changed = _map_changes(city)

    def because(key: tuple[int, str], row: pd.Series, tags: str) -> str:
        """ "Why here": the count against similar corners, then what its crashes share and
        the students biking through; and "Worth looking at", only where there is a clue,
        and never from too few crashes."""
        weak = ranking._weak(row)
        at = shared.get(spots[key], []) if key in spots else []
        why = why_here.count(
            int(row.observed_bike_crashes),
            ranking._count_of(row, "severe"),
            ranking._count_of(row, "fatal"),
            ranking.typical(row),
        )
        # The section's opening says it once for the corners with too few crashes.
        if not weak and ranking.chance(row) == ranking.MAYBE_CHANCE:
            why += f" {ranking.MAYBE_CHANCE}."
        school = _school_note(schooled, row.latitude, row.longitude, False)
        school = school_line(row, school) or school
        why = " ".join(x for x in (why, why_here.why(at), school) if x)
        look = [] if weak else why_here.look(at, controls.get(key[1], ""))
        return f'<td class="why">{WHY}{e(why)}{_look_html(look)}{tags}</td>'

    def row_html(number: int, row: pd.Series, folded: bool) -> str:
        streets = ranking.label(row)
        key = (number, streets)
        also = others.get(("unusual", number), "")
        also += line_note(site, city, "unusual", number, streets)
        also += road_note(city, "unusual", number, streets)
        also += _changed_html(changed.get(_spot(row.latitude, row.longitude), ""))
        # A folded row has a page only where it has one already (Geoff, 2026-12-19).
        also += (
            corner_pages.link_at(pages(), streets, row.get("latitude"), row.get("longitude"))
            if folded
            else corner_pages.link(city, "unusual", number, streets)
        )
        return (
            f'<tr><td class="n">{number}</td>'
            f"<td>{_on_the_map(streets, 'unusual', places.get(key))}</td>"
            + because(key, row, _tags(also, street_line(row)))
            + "</tr>"
        )

    shown, folded = standout_page(city)
    assert shown is not None and folded is not None
    rows = [row_html(number, row, False) for number, row in numbered(shown)]
    fold_rows = [row_html(number, row, True) for number, row in numbered(folded)]
    # Resting on too few crashes and on neither the table nor the fold: not kept for
    # school routes, or kept but with no row left for it (``first_listed``), and past the
    # crash map's first ``STANDOUT_FOLD``.
    for_school = sum(1 for _, row in shown.iterrows() if ranking.school_trips(row))
    weak_folded = sum(1 for _, row in folded.iterrows() if ranking._weak(row))
    few = sum(1 for _, row in corners.iterrows() if ranking._weak(row)) - for_school - weak_folded
    on_page = len(rows) + len(fold_rows)
    # The shared list's numbers (``listed``): the table holds its first ones and the fold
    # the next, with no gap, so a corner has one number on the page, the map, its printed
    # list and its own page.
    head = '<tr><th class="n">Rank</th><th>Intersection</th><th>Why here</th></tr>'
    fold = (
        _fold(
            _ranks(len(rows) + 1, on_page),
            f'<div class="wide"><table class="corners"><thead>{head}</thead>'
            f"<tbody>{''.join(fold_rows)}</tbody></table></div>",
        )
        if fold_rows
        else ""
    )
    listed = (
        f'<div class="wide"><table class="corners"><thead>{head}</thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>"
        if rows
        else "<p>Every intersection that met this test has only"
        f" {few_crashes.FEW} bike crashes, so none is in the table."
        "</p>"
        if fold_rows
        else (
            "<p>Every intersection that met this test has been changed by the city, so none is"
            " listed here; the crash map shows the ones still being watched as changed"
            " corners.</p>"
            if still_watched
            else "<p>Every intersection that met this test has only"
            f" {few_crashes.FEW} bike crashes, so"
            " none is listed here. They are on the crash map.</p>"
            if few
            else "<p>Every intersection that met this test has been changed by the city, and"
            " none has had enough bike crashes since its change to stand out again, so none"
            " is listed here.</p>"
            if watched_all
            else "<p>No intersection in the city has more crashes than similar intersections by"
            " this test.</p>"
        )
    )
    see = ""
    if (rows or fold_rows or few) and shows_unusual(city):
        every = "all " + str(len(corners)) if len(corners) > on_page else "these intersections"
        opens = NAMES_OPEN if "<td><a " in listed + fold else "."
        see = f'<a href="crash-map.html?view=unusual{_draw_all(len(corners))}">See {every} on the map</a>{opens} '
    more = _table_order(corners, len(rows))
    if few:
        # Left out of the table, resting on too few crashes (``few_crashes.weak``); the
        # crash map lists them last, and the city reports after their other places.
        more += (
            f" {_few_left(few, bool(rows or fold_rows))} only {few_crashes.FEW} bike crashes."
            f" {'It is' if few == 1 else 'They are'} at the end of the list"
            " on the crash map."
        )
        # Pages they had when they were among the first listed are kept, as their
        # addresses may have been shared, and linked from here; one in the fold has its
        # link there.
        in_fold = {
            corner_pages._key(ranking.label(row), round(lat, 6), round(lon, 6))
            for _, row in folded.iterrows()
            if on_earth(lat := float(row.latitude)) and on_earth(lon := float(row.longitude))
        }
        weak_pages = [
            c
            for c in corner_pages.weak_pages(city)
            if corner_pages._key(c["name"], c["lat"], c["lon"]) not in in_fold
        ]
        if weak_pages:
            more += (
                " Their pages: "
                + "; ".join(
                    f'<a href="{corner_pages.FOLDER}/{c["slug"]}/index.html">{e(c["name"])}</a>'
                    for c in weak_pages
                )
                + "."
            )
    finding = listed_finding(corners) if rows or fold_rows else ""
    pinned = [
        top_maps.Place(
            number,
            ranking.label(row),
            float(row.latitude),
            float(row.longitude),
            _map_address("unusual", places.get((number, ranking.label(row)))),
        )
        for number, row in numbered(shown)
        if on_earth(float(row.latitude)) and on_earth(float(row.longitude))
    ]
    return _top_list(
        "unusual",
        f'<h2 id="unusual" title="{e(ranking.UNUSUAL_HINT)}">'
        f"{_icon('unusual', 22)}{e(_biking(ranking.UNUSUAL, walking))}</h2>"
        + (f'<p class="what">{e(standing(corners))}</p>' if finding else "")
        + _next_steps(
            city,
            [
                (number, ranking.label(row), row.latitude, row.longitude, "")
                for table in (shown, folded)
                for number, row in numbered(table)
            ],
            changed,
        ),
        top_maps.html(
            pinned if pictured else [],
            TOP_PICTURES["unusual"],
            f"Map of {city.name} with the {_first(len(pinned))} on this list numbered",
        ),
        listed,
        fold,
        f'<p class="sub">{see}{more.strip()}</p>' if see or more else "",
        _how_listed(
            site,
            f"{ranking.STANDOUT_DEF} It takes {crash_history.UNUSUAL_CRASHES} or more bike"
            f" crashes {period}, and at least a {crash_history.UNUSUAL_CHANCE:.0%} chance of being"
            " above what is usual. More people riding there than its streets suggest can also"
            " put an intersection here.",
            ranking.UNUSUAL_TESTED,
            "risky-intersections",
        ),
    )


# The pictures the pins of a city page's two lists are drawn on (``top_maps``).
TOP_PICTURES = {
    "unusual": "top-stand-out.webp",
    "model": "top-risky.webp",
    "walking": "top-walking.webp",
    "model-walking": "top-walking-risky.webp",
}


def _first(n: int) -> str:
    return "one intersection" if n == 1 else f"first {n} intersections"


def _map_address(view: str, place: str | None) -> str:
    """The crash map's address at a listed corner, as ``_on_the_map`` links it."""
    return f"crash-map.html?view={view}&corner={place}" if place else ""


def _top_list(
    name: str, head: str, pinned: str, listed: str, fold: str, notes: str, how: str
) -> str:
    """One of a city page's two lists: its heading, its map beside its first rows, the
    rest folded, and how it is worked out under a fold of its own. ``style.css`` stacks
    each row here at every width, since the table has half the page."""
    return (
        f'<section class="toplist" id="list-{name}" aria-labelledby="{name}">{head}'
        f'<div class="beside{"" if pinned else " alone"}">{pinned}<div class="rows">{listed}</div></div>'
        f'{fold}{notes}<details class="fold how"><summary>How this is worked out</summary>'
        f"{how}</details></section>"
    )


ENGINEER = "What to change at an intersection is for an engineer who has looked at it."


def _how_listed(site: Site, definition: str, tested: str, method: str, words: str = "") -> str:
    """How a list is worked out, for its fold: what it is, how it did in a test, and the
    method page with the rest. ``words``: what the terms in its rows mean."""
    link = _how_link(site, method, "The full method", "../")
    return (
        f"{_definition(definition)}<p>{e(tested, quote=False)}</p>"
        + (f'<p class="caveat">{e(words, quote=False)}</p>' if words else "")
        + (f'<p class="how">{link}</p>' if link else "")
    )


def on_foot(city: City) -> walking_corners.Walking | None:
    """The city's pedestrian crashes, where the site publishes its walking map."""
    page = found(city, WALKING_MAP)
    if page is None:
        return None
    now = page.stat()
    return _read_on_foot(page, now.st_mtime_ns, now.st_size)


@functools.lru_cache(maxsize=4)
def _read_on_foot(page: Path, _mtime: int, _size: int) -> walking_corners.Walking:
    """``on_foot``'s reading, kept for the map as last modified."""
    return walking_corners.read(page.read_text())


def walking_shown(held: walking_corners.Walking) -> tuple[list[Corner], list[Corner]]:
    """The walking list's table and its fold, as the biking list has them: the table leaves
    out the corners with too few crashes, which the map lists last."""
    table = [c for c in held.corners[:TOP] if not c.few]
    return table, list(held.corners[len(table) : STANDOUT_FOLD])


def walking_places(city: City) -> list[top_maps.Place]:
    """The walking list's first rows, for the picture its pins are drawn on."""
    held = on_foot(city)
    return [
        top_maps.Place(c.number, c.name, c.lat, c.lon, _walking_address(c))
        for c in (walking_shown(held)[0] if held else [])
    ]


def _walking_address(corner: Corner | walking_corners.Risky, view: str = "unusual") -> str:
    """The walking map's address at a corner of its list in ``view``."""
    # To six places, as the map holds it: two listed corners can share the first five.
    place = f"{corner.lat:.6f},{corner.lon:.6f}"
    return f"{WALKING_MAP}?view={view}&corner={place}"


IN_BOTH = "a crash between a cyclist and a person walking is in both counts"
STREET_CHANGED = "A street change is on record here: the map says what and when."


def _walking_heading(held: walking_corners.Walking) -> str:
    return "more crashes than similar intersections" if held.ranked else "crashes on the map"


def _walking_list(
    site: Site,
    city: City,
    held: walking_corners.Walking,
    pictured: bool,
    told: Collection[str | None] = (),
    pages: Callable[[], corner_pages.Pages] = dict,
    others: Mapping[tuple[str, int], str] = MappingProxyType({}),
    schooled: Schooled = NO_SCHOOLS,
) -> str:
    """The city page's list of intersections with more pedestrian crashes than similar ones
    (``id="walking"``), in the biking list's form. The names open the walking map: a
    link under one opens its own page (``corner_pages.walking_only``), and those past the
    fold with a page are linked together below it. What the map tells its reader first is said here
    too, except what the page has already ``told``. ``others``: as in ``_unusual``."""
    heading = f'<h2 id="walking">{_icon("walking", 22)}Walking: {{}}</h2>'
    see = f'<a href="{WALKING_MAP}">Open the walking map</a>'
    first = " ".join(e(n) for n in held.notes if n not in told)
    if not held.ranked:
        return (
            '<section class="toplist" id="list-walking" aria-labelledby="walking">'
            + heading.format(_walking_heading(held))
            # The map's own note gives the numbers: said alone where there is one.
            + (
                ""
                if "too few pedestrian crashes" in first
                else f"<p>{e(city.name)} has too few pedestrian crashes at intersections to say"
                " which of them stand out. The map shows every crash, and the streets.</p>"
            )
            + (f"<p>{first}</p>" if first else "")
            + f"<p>{see}</p>"
            "</section>"
        )
    controls = why_here.controls(getattr(city, "id", ""))
    table, folded = walking_shown(held)

    def row(c: Corner) -> str:
        why = why_here.count(c.crashes, c.fatal + c.serious, c.fatal, c.usual, "pedestrian")
        shares = why_here.why(c.shared, say=walking_corners.SAY)
        why = " ".join(x for x in (why, shares, _school_note(schooled, c.lat, c.lon, True)) if x)
        look = walking_corners.look(c, controls.get(c.name, ""))
        also = others.get(("walking", c.number), "") + walking_line_note(site, city, c)
        also += _under(_owner_at(city, c.lat, c.lon))
        also += _changed_html(c.change or (STREET_CHANGED if c.changed else ""))
        also += corner_pages.link_at(pages(), c.name, c.lat, c.lon)
        return (
            f'<tr><td class="n">{c.number}</td><td><a href="{e(_walking_address(c))}"'
            f' title="Open this intersection on the walking map">{e(c.name)}</a></td>'
            f'<td class="why">{WHY}{e(why)}{_look_html(look)}{_tags(also)}</td></tr>'
        )

    def rows(corners: list[Corner]) -> str:
        return (
            '<div class="wide"><table class="corners"><thead><tr><th class="n">Rank</th>'
            "<th>Intersection</th><th>Why here</th></tr></thead>"
            f"<tbody>{''.join(row(c) for c in corners)}</tbody></table></div>"
        )

    listed = (
        rows(table)
        if table
        else "<p>Every intersection that met this test has only"
        f" {few_crashes.FEW} pedestrian crashes, so none is in the table.</p>"
        if held.corners
        else "<p>No intersection in the city has more pedestrian crashes than similar"
        " intersections by this test.</p>"
    )
    fold = _fold(_ranks(folded[0].number, folded[-1].number), rows(folded)) if folded else ""
    more = [
        f'<li><a href="{to}">#{c.number} {e(c.name)}</a>{walking_line_note(site, city, c)}</li>'
        for c in held.corners[len(table) + len(folded) :]
        if (to := corner_pages.href_at(pages(), c.name, c.lat, c.lon))
    ]
    if more:
        fold += (
            '<details class="sub more-pages"><summary>Pages for'
            f" {_other(len(more))} on this list</summary><ul>{''.join(more)}</ul></details>"
        )
    n = len(held.corners)
    few = sum(c.few for c in held.corners)
    if few and few == n:
        evidence = (
            f" {'It has' if n == 1 else 'Each has'} only {few_crashes.FEW} pedestrian crashes,"
            " too few to be sure."
        )
    elif few:
        evidence = (
            f" Of the {n:,} on this list, {few:,} {'has' if few == 1 else 'have'} only"
            f" {few_crashes.FEW} pedestrian crashes, too few to be sure."
        )
    else:
        evidence = ""
    assert held.years is not None
    every = f"all {n:,}" if n > len(table) + len(folded) else "these intersections"
    return _top_list(
        "walking",
        heading.format(_walking_heading(held))
        + (f'<p class="what">{what}</p>' if (what := f"{evidence} {first}".strip()) else "")
        + _next_steps(
            city,
            [
                (c.number, c.name, c.lat, c.lon, c.change or (STREET_CHANGED if c.changed else ""))
                for c in [*table, *folded]
            ],
        ),
        top_maps.html(
            walking_places(city) if pictured else [],
            TOP_PICTURES["walking"],
            f"Map of {city.name} with the {_first(len(table))} on this list numbered",
        ),
        listed,
        fold,
        f'<p class="sub"><a href="{WALKING_MAP}?view=unusual{_draw_all(n)}">See {every} on the walking map</a>'
        f"{NAMES_OPEN}</p>"
        if held.corners
        else f'<p class="sub">{see}</p>',
        _how_listed(
            site,
            "Stand-out intersections: more pedestrian crashes on record than a similar"
            f" intersection would usually have. It takes {crash_history.UNUSUAL_CRASHES} or more"
            f" pedestrian crashes in {held.years[0]}–{held.years[1]}, and at least a"
            f" {crash_history.UNUSUAL_CHANCE:.0%} chance of being above what is usual. More people"
            " walking there than its surroundings suggest can also put an intersection here.",
            WALKING_RESULT,
            "walking-intersections",
        ),
    )


# ``docs/walking_model.md``, "Stand-outs": 192 later crashes against 78 at similar corners.
WALKING_RESULT = (
    "In a test on later years in other California cities, intersections picked this way went"
    " on to have about 2.5 times the pedestrian crashes of similar intersections (between 2.2"
    " and 2.8 times, allowing for chance)."
)


def _other(n: int) -> str:
    return "one more intersection" if n == 1 else f"{n:,} more intersections"


WHY = '<b class="why-label">Why here:</b> '


def _tags(*notes: str) -> str:
    """The notes on an intersection (its other lists, the city line, who runs the road, a
    change, its page) as one line under its reasons."""
    said = "".join(notes).strip()
    return f'<span class="tags">{said}</span>' if said else ""


def _look_html(look: Sequence[tuple[str, Source | None]]) -> str:
    """ "Worth looking at" under a corner's reasons; nothing without a clue."""
    if not look:
        return ""
    ways = "; ".join(
        e(what) + (f' (<a href="{e(src.url)}">{e(src.short)}</a>)' if src else "")
        for what, src in look
    )
    return f'<span class="look"><b>Worth looking at:</b> {ways}.</span>'


def worth_looking(city: City, walking: bool) -> dict[str, dict[str, str]]:
    """What a crash map's cards say is worth looking at, for each list of the map, by the
    corner's place to six decimals: what the rows of the city page's lists say, from the same
    crashes by the same rules (``why_here.look``, ``walking_corners.look``)."""
    controls = why_here.controls(getattr(city, "id", ""))
    said: dict[str, dict[str, str]] = {"unusual": {}, "risk": {}}

    def put(view: str, lat: Any, lon: Any, look: Sequence[tuple[str, Source | None]]) -> None:
        if look and on_earth(lat) and on_earth(lon):
            line = _look_html(look).replace("<a ", '<a target="_blank" rel="noopener" ')
            said[view][f"{lat:.6f},{lon:.6f}"] = line

    if walking:
        foot = on_foot(city)
        if foot is None:
            return said
        for c in foot.corners:
            put("unusual", c.lat, c.lon, walking_corners.look(c, controls.get(c.name, "")))
        for r in foot.risky:
            put("risk", r.lat, r.lon, walking_corners.look(r, controls.get(r.name, "")))
        return said
    page = found(city, "crash-map.html")
    if page is None:
        return said
    text = page.read_text()
    shared = why_here.patterns(text, ranked_years(city))
    unusual = walking_corners.held(text, "UNUSUAL")
    odd = unusual.get("c") if isinstance(unusual, dict) else None
    for k in (k for k in odd or [] if isinstance(k, dict)):
        at = [] if k.get("f") else shared.get(k.get("si", -1), [])
        put(
            "unusual",
            k.get("lat"),
            k.get("lon"),
            why_here.look(at, controls.get(k.get("n", ""), "")),
        )
    for k in (k for k in walking_corners.held(text, "RANKED") or [] if isinstance(k, dict)):
        at = [p for p in shared.get(k.get("si", -1), []) if p.crashes == k.get("o")]
        put("risk", k.get("lat"), k.get("lon"), why_here.look(at, controls.get(k.get("n", ""), "")))
    return said


def walking_leads(city: City) -> bool:
    """Whether the city's lists start with walking: more of its pedestrian crashes than of
    its bike ones killed or seriously hurt someone, by the figures at the top of its page
    (each its own map's)."""
    walked, page = on_foot(city), found(city, "crash-map.html")
    if walked is None:
        return False
    _, fatal, serious = walking_corners.severities(page.read_text()) if page else (0, 0, 0)
    return walked.fatal + walked.serious > fatal + serious


NTH = (
    "first",
    "second",
    "third",
    "fourth",
    "fifth",
    "sixth",
    "seventh",
    "eighth",
    "ninth",
    "tenth",
)


def _nth(n: int) -> str:
    """A place in a list, in words to ten: "third", "12th"."""
    if n <= len(NTH):
        return NTH[n - 1]
    end = "th" if n % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{end}"


def _list_order(walking_first: bool) -> tuple[str, ...]:
    """The order of a city page's lists of intersections, everywhere the page has them: the
    stand-outs, then the risky ones, each for biking and then walking, or the other way with
    ``walking_first`` (``walking_leads``). Change it here to move a list."""
    if walking_first:
        return "walking", "unusual", "model-walking", "model"
    return "unusual", "walking", "model", "model-walking"


def _other_lists(city: City, walking_first: bool) -> dict[tuple[str, int], str]:
    """The note under an intersection that is on more than one of the page's lists, by its
    list and number there: "Also second for walking and first on the risky list." It is said
    once, in the first list whose table shows the intersection, or else the first fold that has
    it."""
    walked = on_foot(city)
    lists: dict[str, tuple[list[Any], list[Any]]] = {}
    page = standout_page(city)
    if any(held is not None for held in page):
        shown, folded = (
            [(n, ranking.label(row), row.latitude, row.longitude) for n, row in numbered(held)]
            if held is not None
            else []
            for held in page
        )
        lists["unusual"] = shown, folded
    if walked:
        shown, folded = (
            [(c.number, c.name, c.lat, c.lon) for c in held] for held in walking_shown(walked)
        )
        lists["walking"] = shown, folded
    risky = [(c["c"], c["n"], c.get("lat"), c.get("lon")) for c in corners(city, risky_reach(city))]
    lists["model"] = risky[:TOP], risky[TOP:]
    if walked and walked.risky:
        on_foot_risky = [(c.number, c.name, c.lat, c.lon) for c in walked.risky[:RISKY_FOLD]]
        lists["model-walking"] = on_foot_risky[:TOP], on_foot_risky[TOP:]
    lists = {name: lists[name] for name in _list_order(walking_first) if name in lists}

    from bike_safety_ca.site import corner_pages

    on: dict[Any, list[tuple[bool, str, int]]] = {}  # each place's lists, in the page's order
    for view, (shown, folded) in lists.items():
        for held in (shown, folded):
            for number, name, lat, lon in held:
                if on_earth(lat) and on_earth(lon):
                    key = corner_pages._key(name, round(float(lat), 6), round(float(lon), 6))
                    on.setdefault(key, []).append((held is folded, view, number))
    said = {
        "unusual": '{} for <a href="#unusual">biking</a>',
        "walking": '{} for <a href="#walking">walking</a>',
        "model": '{} on the <a href="#model">'
        + ("biking risky list</a>" if "model-walking" in lists else "risky list</a>"),
        "model-walking": '{} on the <a href="#model-walking">walking risky list</a>',
    }
    notes = {}
    for places in on.values():
        _, view, number = first = min(places, key=lambda p: p[0])
        rest = [said[v].format(_nth(n)) for _, v, n in places if (_, v, n) != first]
        if rest:
            notes[view, number] = f'<span class="sub">Also {_sentence(rest)}.</span>'
    return notes


class RiskyRow(NamedTuple):
    """One row of a risky list, biking or walking: the intersection's name, linked, what
    the model expects there, why it is here, and the notes on it (``_tags``)."""

    number: int
    cell: str
    expected: str
    why: str = ""
    tags: str = ""


def _risky_rows(rows: Sequence[RiskyRow], unit: str, expects: bool) -> str:
    """The table of a risky list."""
    return (
        '<div class="wide"><table class="corners"><thead><tr><th class="n">Rank</th>'
        "<th>Intersection</th>"
        + (f'<th class="n">Expected {unit}</th>' if expects else "")
        + "<th>Why here</th></tr></thead><tbody>"
        + "".join(
            f'<tr><td class="n">{row.number}</td><td>{row.cell}</td>'
            # "about" kept with its number on a narrow screen (site review 3).
            + (f'<td class="n">{row.expected.replace(" ", "&nbsp;")}</td>' if expects else "")
            + f'<td class="why">{row.why}{row.tags}</td></tr>'
            for row in rows
        )
        + "</tbody></table></div>"
    )


def _risky_why(
    words: str,
    folded: bool,
    years: tuple[int, int] | None,
    kind: str,
    shares: str,
    school: str,
    look: Sequence[tuple[str, Source | None]],
) -> str:
    """ "Why here" for a row of a risky list, in the stand-out rows' form: the roads and the
    crashes on record (``words``, the model's note; in the fold the count in its place), what the
    crashes share, the students, and what is worth looking at where that points to something."""
    said = _model_saw(words)
    if folded:
        n = _counted(words)[0]
        many = "No" if n == "0" else n
        when = f" in {years[0]}–{years[1]}" if years else " on record"
        said = f"{many} {kind} crash{'' if n == '1' else 'es'}{when}." if n else ""
    why = " ".join(x for x in (said, shares, school) if x)
    return (f"{WHY}{e(why)}" if why else "") + _look_html(look)


def _unsuggested(site: Site) -> str:
    """``why_here.UNSUGGESTED``, its police reports linked to how to ask about them."""
    said = e(why_here.UNSUGGESTED)
    if street_data(site) is None:
        return said
    link = f'<a href="../{STREET_DATA_PAGE}#{ASK_FOR_REPORTS}">police reports</a>'
    return said.replace("police reports", link, 1)


# The heading of the street data page that says how to ask about the reports at a place.
ASK_FOR_REPORTS = "how-to-ask-about-police-reports"


def _spot(lat: Any, lon: Any) -> tuple[float, float]:
    return round(float(lat), 6), round(float(lon), 6)


MAP_CHANGED = re.compile(r"\bconst\s+CHANGED\s*=\s*")


def _map_changes(city: City) -> dict[tuple[float, float], str]:
    """The dated notes on street changes the city's crash map has, by where they are."""
    return _changes_on(_map_list(city, MAP_CHANGED))


def _changes_on(marks: Iterable[Mapping[str, Any]]) -> dict[tuple[float, float], str]:
    """A map's own ``CHANGED`` marks as their notes by where they are."""
    return {
        _spot(c["lat"], c["lon"]): str(c.get("t") or "")
        for c in marks
        if on_earth(c.get("lat")) and on_earth(c.get("lon"))
    }


def _changed_html(note: str) -> str:
    """A dated change note as a line under an intersection's name."""
    return f'<span class="sub change-note">{e(note)}</span>' if note else ""


def _owner_at(city: City, lat: Any, lon: Any) -> str:
    """``road_owner``'s note for the intersection at a place, by the city's ranking, which
    has the roads' keys; "" where it has none there, or two."""
    folder = getattr(city, "folder", None)
    if folder is None or not (on_earth(lat) and on_earth(lon)):
        return ""
    path = folder / "ranking" / "intersection_ranking.csv"
    if not path.exists():
        return ""
    table = _table(path)
    if not {"latitude", "longitude", "street_keys"} <= set(table.columns):
        return ""
    near = (table["latitude"] - lat).abs().lt(1e-6) & (table["longitude"] - lon).abs().lt(1e-6)
    keys = table.loc[near, "street_keys"].tolist()
    return road_owner(keys[0]) if len(keys) == 1 and isinstance(keys[0], str) else ""


def _next_steps(
    city: City,
    rows: Sequence[tuple[int, str, Any, Any, str]],
    changes: Mapping[tuple[float, float], str] = MappingProxyType({}),
) -> str:
    """Under a list's opening: the first intersection with no street change yet, and who
    decides on the roads the city does not run. Each row is its number, name, place and
    change note, or the note is among ``changes``."""
    held = [
        list_notes.Row(
            number,
            name,
            bool(change or (on_earth(lat) and on_earth(lon) and changes.get(_spot(lat, lon)))),
            _owner_at(city, lat, lon),
        )
        for number, name, lat, lon, change in rows
    ]
    lines = list_notes.first_unchanged(held), list_notes.who_decides(held)
    return "".join(f'<p class="sub next">{e(line)}</p>' for line in lines if line)


def _risky_list(
    name: str,
    heading: str,
    what: str,
    pinned: str,
    rows: Sequence[RiskyRow],
    unit: str,
    see: str,
    how: str,
    steps: str,
) -> str:
    """A city page's list of risky intersections, for biking (``_risky``) or walking
    (``_walking_risky``): the first ``TOP``, and the rest folded (Geoff, 2026-12-19).
    ``steps``: what ``_next_steps`` has for it."""
    expects = any(row.expected for row in rows)
    shown, folded = rows[:TOP], rows[TOP:]
    return _top_list(
        name,
        f'<h2 id="{name}">{_icon("model", 22)}{heading}</h2><p class="what">{what}</p>{steps}',
        pinned,
        _risky_rows(shown, unit, expects),
        _fold(_ranks(TOP + 1, folded[-1].number), _risky_rows(folded, unit, expects))
        if folded
        else "",
        f'<p class="sub">{see}</p>',
        how,
    )


def _under(line: str) -> str:
    """A line under a name in a list; nothing for none."""
    return f'<span class="sub">{e(line)}</span>' if line else ""


def _risky(
    site: Site,
    city: City,
    pictured: bool,
    walking: bool,
    others: Mapping[tuple[str, int], str] = MappingProxyType({}),
    schooled: Schooled = NO_SCHOOLS,
) -> str:
    """The city page's list of risky intersections for biking (``id="model"``)."""
    from bike_safety_ca.site import corner_pages  # it imports this module

    held = corners(city, risky_reach(city))
    places = map_places(city)["risk"]
    pages = functools.cache(lambda: corner_pages.by_place(city, site, on_foot(city)))
    years = ranked_years(city)
    page = found(city, "crash-map.html")
    shared = why_here.patterns(page.read_text(), years) if page is not None else {}
    controls = why_here.controls(getattr(city, "id", ""))
    changed = _map_changes(city)

    def change_at(corner: dict[str, Any]) -> str:
        return risky_change(city, corner["c"], corner["n"]) or (
            changed.get(_spot(corner["lat"], corner["lon"]), "")
            if on_earth(corner.get("lat")) and on_earth(corner.get("lon"))
            else ""
        )

    def row(at: int, corner: dict[str, Any]) -> RiskyRow:
        folded = at >= TOP
        number, streets = corner["c"], corner["n"]
        # Only where the map holds just the crashes the list counts there.
        same = [p for p in shared.get(corner.get("si", -1), []) if p.crashes == corner.get("o")]
        look = why_here.look(same, controls.get(streets, ""))
        return RiskyRow(
            number,
            _on_the_map(streets, "risk", places.get((number, streets))),
            _counted(corner["w"])[1],
            _risky_why(
                corner["w"],
                folded,
                years,
                "bike",
                why_here.why(same),
                _school_note(schooled, corner["lat"], corner["lon"], False),
                look,
            ),
            _tags(
                others.get(("model", number), "")
                + line_note(site, city, "risk", number, streets)
                + road_note(city, "risk", number, streets)
                + _changed_html(change_at(corner))
                # A folded row has a page only where it has one already (Geoff, 2026-12-19).
                + (
                    corner_pages.link_at(pages(), streets, corner["lat"], corner["lon"])
                    if folded
                    else corner_pages.link(city, "risk", number, streets)
                )
            ),
        )

    rows = [row(at, c) for at, c in enumerate(held)]
    fitted = estimated(city)
    unit = ranking.unit(ranked_years(city))
    pinned = [
        dataclasses.replace(p, href=_map_address("risk", places.get((p.number, p.name))))
        for p in risky_places(city)
    ]
    return _risky_list(
        "model",
        _biking("Risky intersections", walking),
        "Where the crash model "
        + ("estimates the most bike crashes" if fitted else "ranks highest")
        + ".",
        top_maps.html(
            pinned if pictured else [],
            TOP_PICTURES["model"],
            f"Map of {city.name} with the {_first(len(pinned))} on this list numbered",
        ),
        rows,
        unit,
        '<a href="crash-map.html?view=risk">See the risky intersections on the map</a>.'
        + (
            f" {NAMES_OPEN.removeprefix('. ')}"
            if any(r.cell.startswith("<a ") for r in rows)
            else ""
        ),
        _how_listed(
            site,
            (
                f"{ranking.RISKY_DEF} In order of bike crashes expected {unit}"
                + (f", from the records of {years[0]}–{years[1]}." if years else ".")
                if fitted
                else ranking.RISKY_BLEND_DEF
            )
            + (f" {ABOVE_COUNT}" if any(ranking.ABOVE_COUNT in c["w"] for c in held[:TOP]) else ""),
            f"{ranking.TESTED} {ENGINEER}",
            "risky-intersections",
            ranking.ROADS_GLOSS,
        ),
        _next_steps(city, [(c["c"], c["n"], c["lat"], c["lon"], change_at(c)) for c in held]),
    )


def _walking_risky(
    site: Site,
    city: City,
    held: walking_corners.Walking,
    pictured: bool,
    pages: Callable[[], corner_pages.Pages],
    others: Mapping[tuple[str, int], str] = MappingProxyType({}),
    schooled: Schooled = NO_SCHOOLS,
) -> str:
    """The city page's list of risky intersections for walking (``id="model-walking"``), as
    the walking map lists them, in the biking list's form."""
    from bike_safety_ca.site import corner_pages  # it imports this module

    listed = held.risky[:RISKY_FOLD]
    controls = why_here.controls(getattr(city, "id", ""))

    def theirs(other: City) -> list[tuple[int, str, list[str], tuple[float, float]]]:
        foot = on_foot(other)
        return [(c.number, c.name, [], (c.lat, c.lon)) for c in (foot.risky[:TOP] if foot else ())]

    def row(at: int, c: walking_corners.Risky) -> RiskyRow:
        across = _across(city, c)
        look = walking_corners.look(c, controls.get(c.name, ""))
        return RiskyRow(
            c.number,
            f'<a href="{e(_walking_address(c, "risk"))}"'
            f' title="Open this intersection on the walking map">{e(c.name)}</a>',
            _counted(c.words)[1],
            _risky_why(
                c.words,
                at >= TOP,
                held.years,
                "pedestrian",
                why_here.why(c.shared, say=walking_corners.SAY),
                _school_note(schooled, c.lat, c.lon, True),
                look,
            ),
            _tags(
                others.get(("model-walking", c.number), "")
                + ("" if across is None else _line_tag(site, city, across, (c.lat, c.lon), theirs))
                + _under(_owner_at(city, c.lat, c.lon))
                + _changed_html(c.change)
                + corner_pages.link_at(pages(), c.name, c.lat, c.lon)
            ),
        )

    rows = [row(at, c) for at, c in enumerate(listed)]
    unit = ranking.unit(held.years)
    return _risky_list(
        "model-walking",
        "Walking: risky intersections",
        WALKING_RISKY_WHAT,
        top_maps.html(
            walking_risky_places(city) if pictured else [],
            TOP_PICTURES["model-walking"],
            f"Map of {city.name} with the {_first(min(TOP, len(rows)))} on this list numbered",
        ),
        rows,
        unit,
        f'<a href="{WALKING_MAP}?view=risk">See the risky intersections on the walking map</a>'
        f"{NAMES_OPEN}",
        _how_listed(
            site,
            "Risky intersections: where the walking crash model estimates the most pedestrian"
            " crashes, from each intersection's streets, crash records and the shops and bus"
            " stops nearby, so busy intersections come first. An estimate for comparing"
            " intersections, not a per-trip risk or a forecast. It can be higher than the"
            " recorded count, because it also uses the car crashes, the roads and the places"
            " nearby.",
            f"{WALKING_TESTED} {ENGINEER}",
            "walking-intersections",
        ),
        _next_steps(city, [(c.number, c.name, c.lat, c.lon, c.change) for c in listed]),
    )


# What the walking risky list says it is, under its heading.
WALKING_RISKY_WHAT = "Where the walking crash model expects the most people walking to be hit."
# ``docs/walking_model.md``, "Finding risky corners": 31.6% of later crashes against 25.0%.
WALKING_TESTED = (
    "Tested on later years in other California cities, the intersections at the top of this"
    " order went on to have more of the pedestrian crashes than the intersections with the most"
    " pedestrian crashes in the past."
)


def _across(city: City, corner: walking_corners.Risky) -> tuple[str, ...] | None:
    """The cities across the city line from an intersection of the walking risky list, by the
    biking ranking's row for the same intersection, which has every one of them; ``None``
    for one inside the city, or not found there."""
    if corner.site is None:
        return None
    path = city.folder / "ranking" / "intersection_ranking.csv"
    if not path.exists():
        return None
    table = _table(path)
    rows = table[table["intersection"] == corner.site] if "intersection" in table else table[:0]
    if len(rows) != 1 or str(rows.iloc[0].get("on_city_line", "")).lower() != "true":
        return None
    shared = rows.iloc[0].get("shared_with")
    return tuple(c for c in shared.split("; ") if c) if isinstance(shared, str) else ()


# What every row of an intersection list has, and a list with no row does not.
ROW = '<td class="why">'


def _lists_lead(site: Site, lists: str) -> str:
    """What holds for every one of a city page's ``lists``, said once above them; nothing
    where none has an intersection."""
    rows = lists.count(ROW)
    if not rows:
        return ""
    unsuggested = rows > lists.count('<span class="look">')
    return (
        '<p class="what lists-lead">Places to look first, not findings that an intersection is'
        f" unsafe.{' ' + _unsuggested(site) if unsuggested else ''}</p>"
    )


def _top_lists(
    site: Site,
    standout: str,
    risky: str,
    empty: bool,
    walking: str = "",
    walking_first: bool = False,
    risky_walking: str = "",
) -> str:
    """The lists at the top of a city page, with the switch between them (``city.js``
    shows it; without the script, and in print, every list shows): the stand-outs, for biking
    and then walking, or the other way with ``walking_first``, then the risky ones in the same
    order. A biking
    stand-out list with nothing on it is one line in its place, not a choice in the switch."""
    alone = empty and not risky_walking  # the only biking list with something on it
    named = {
        "unusual": ("Biking: stand\u2011out" if walking else "Stand-out", standout),
        "walking": ("Walking: stand\u2011out" if risky_walking else "Walking", walking),
        "model": (("Biking" if alone else "Biking: risky") if walking else "Risky", risky),
        "model-walking": ("Walking: risky", risky_walking),
    }
    lists = [(name, *named[name]) for name in _list_order(walking_first)]
    said = "".join(held for _, _, held in lists)
    lead = _lists_lead(site, said)
    choices = [c for c in lists if c[2] and not (empty and c[0] == "unusual")]
    if len(choices) < 2:
        return f'<div class="toplists">{lead}{said}</div>'
    buttons = "".join(
        f'<button type="button" data-list="{name}" aria-pressed="{"false" if i else "true"}">'
        f"{label}</button>"
        for i, (name, label, _) in enumerate(choices)
    )
    return (
        f'<div class="toplists" data-switch>{lead}'
        '<div class="seg" role="group" aria-label="Which intersections to show" hidden>'
        f"{buttons}</div>{said}</div>"
        f'<script src="../{CITY_SCRIPT}" defer></script>'
    )


def standout_places(city: City) -> list[top_maps.Place]:
    """The stand-out list's first rows, for the picture its pins are drawn on."""
    shown, _ = standout_page(city) if unusual(city) is not None else (None, None)
    return [
        top_maps.Place(number, ranking.label(row), float(row.latitude), float(row.longitude))
        for number, row in (numbered(shown) if shown is not None else [])
        if on_earth(float(row.latitude)) and on_earth(float(row.longitude))
    ]


def risky_places(city: City) -> list[top_maps.Place]:
    """The risky list's first rows, for the picture its pins are drawn on."""
    return [
        top_maps.Place(c["c"], c["n"], float(c["lat"]), float(c["lon"]))
        for c in corners(city)
        if on_earth(c.get("lat")) and on_earth(c.get("lon"))
    ]


def walking_risky_places(city: City) -> list[top_maps.Place]:
    """The walking risky list's first rows, for the picture its pins are drawn on."""
    held = on_foot(city)
    return [
        top_maps.Place(c.number, c.name, c.lat, c.lon, _walking_address(c, "risk"))
        for c in (held.risky[:TOP] if held else ())
    ]


def _few_left(few: int, others: bool) -> str:
    """The start of the note on the intersections with too few crashes to be sure that are
    not on the page; "another" only beside ones that are."""
    if few == 1:
        return "Another intersection has" if others else "One intersection has"
    return f"{'Another ' if others else ''}{few} intersections have"


def _table_order(corners: pd.DataFrame, shown: int) -> str:
    """What the note under the stand-out table says of its rows: how many of the list it
    shows, and the list's order (``corner_states.ORDER``), only as far as it is true of
    this city's list."""
    if not shown:
        return ""
    n = len(corners)
    few = [bool(ranking.school_trips(row)) for _, row in corners.iterrows() if ranking._weak(row)]
    said = f" The table shows the first {shown} of {n}." if n > shown else ""
    schools = "the ones on busy school routes"
    if not few:
        return said + (" Those with the most extra crashes come first." if n > 1 else "")
    if len(few) == n:
        return said + (f" It starts with {schools}." if any(few) and not all(few) else "")
    said += (
        f" Intersections with more than {few_crashes.FEW} crashes come first. Those with only"
        f" {few_crashes.FEW} come after"
    )
    return said + (f", starting with {schools}." if any(few) and not all(few) else ".")


def listed_finding(corners: pd.DataFrame) -> str:
    """The finding above the stand-out table: what the held-out test found of corners
    picked this way (``ranking.UNUSUAL_RESULT``), then how many of ``corners``
    (``unusual``'s) rest on enough crashes and how many on too few to be sure. The city's
    own crashes are not set against the usual count as a total: the corners were picked
    for high counts, so that total is bound to look high. Nothing without a corner."""
    if corners.empty:
        return ""
    return f"{ranking.UNUSUAL_RESULT}. {standing(corners)}"


def standing(corners: pd.DataFrame) -> str:
    """How many of a stand-out list's ``corners`` rest on enough crashes and how many on
    too few to be sure: the part of ``listed_finding`` about this city."""
    n, few = len(corners), int(corners.weak.sum())
    only, enough = f"only {few_crashes.FEW} bike crashes", few_crashes.FEW + 1
    one, more = "too few to be sure it stands out.", "too few to be sure they stand out."
    every = "Both" if n == 2 else f"All {n:,}"
    if n == 1:
        here = " The one intersection on this list has had " + (
            f"{only}, {one}" if few else f"at least {enough} bike crashes."
        )
    elif few == n:
        here = f" {every} intersections on this list have had {only} each, {more}"
    elif few:
        here = f" The evidence is stronger at {n - few:,} of these {n:,} intersections. The other"
        here += (
            f" {few:,} have had {only} each, {more}" if few > 1 else f" one has had {only}, {one}"
        )
    else:
        here = f" {every} intersections on this list have had at least {enough} bike crashes."
    return here.strip()


def _watching(city: City, pages: Callable[[], corner_pages.Pages]) -> str:
    """The city's stand-out corners still watched after a change (``watching``), from its
    corner states: each one's name (its page where it has one), its dated change note,
    "Still seeing crashes" where that applies and the dated serious-crash line where one
    exists; no crash counts, no before and after, no word on how the change has gone
    (``docs/changed_corners.md``). The first ``TOP`` shown, the rest under a closed fold;
    nothing for a city with none."""
    found = watching(city)
    if not found:
        return ""

    def item(corner: dict[str, Any]) -> str:
        row = corner["change"]
        to = corner_pages.href_at(pages(), corner["name"], corner.get("lat"), corner.get("lon"))
        name = f'<a href="{to}">{e(corner["name"])}</a>' if to else e(corner["name"])
        lines = [e(changed.short(row))]
        if row.get("still_seeing"):
            lines.append("<strong>Still seeing crashes.</strong>")
        if serious := changed.serious(row):
            lines.append(e(serious))
        return f"<li>{name}" + "".join(f'<span class="sub">{x}</span>' for x in lines) + "</li>"

    items = [item(c) for c in found]
    span = (
        _years_words(int(row_years))
        if (row_years := found[0]["change"].get("watch_years"))
        else "a few years"
    )
    flagged = any(c["change"].get("still_seeing") for c in found)
    return (
        '<h2 id="watching">Changed, still watching</h2>'
        # Well below the list it is about, so it names it.
        "<p>These intersections had more crashes than similar ones, and the city has since"
        f" changed them. We leave each one off the list for {span}, then judge it only on"
        " crashes since the change. Crashes at one intersection rise and fall by chance, so"
        " we don't give before-and-after counts."
        + (
            " “Still seeing crashes” means there have already been enough since the change to"
            " put it back on the list."
            if flagged
            else ""
        )
        + "</p>"
        + f'<ul class="watching">{"".join(items[:TOP])}</ul>'
        + (
            _fold(
                f"Show {len(items) - TOP} more", f'<ul class="watching">{"".join(items[TOP:])}</ul>'
            )
            if len(items) > TOP
            else ""
        )
    )


def tell_root(site: Site, root: str) -> str | None:
    """``root``, for ``change_tips``' link to the street data page; None without that page."""
    return root if street_data(site) else None


def _has_changes(site: Site, city: City) -> bool:
    """Whether a street change list names the city."""
    return bool(site.repo and change_files.of(city.name, site.repo / "config" / "streets"))


def _city_address(site: Site, city: City) -> str:
    return site.whole(f"{city.id}/index.html")


def _tell(site: Site, city: City) -> str:
    """The city's line asking for a change made or planned (``change_tips``), and, where
    no street change list names the city, that we have none for it yet."""
    before = "" if _has_changes(site, city) else change_tips.NO_LIST
    page = _city_address(site, city)
    return change_tips.line(site.contact, city.name, page, tell_root(site, "../"), before)


def _asks(site: Site) -> str:
    """Three things a resident can ask the city for, for the places at the top of its lists."""
    reports = "collision reports"
    if street_data(site) is not None:
        reports = f'<a href="../{STREET_DATA_PAGE}#{ASK_FOR_REPORTS}">{reports}</a>'
    return (
        f'<p id="asks"><strong>Ask the city for</strong> the {reports} for the top places on these'
        " lists, a staff visit, and a place in its next safety plan or grant list.</p>"
    )


def check_changes(site: Site, city: City, where: str, told: bool = False) -> str:
    """The words of the step before a meeting (``change_tips.check``) for this city.
    ``told``: the page has already said that we have no list of its changes."""
    # The lists' own years, which a ranking may start later than the crash summary's.
    years = ranked_years(city) or glance(city).years
    return change_tips.check(
        years[0] if years else None, told or _has_changes(site, city), site.contact, where
    )


def _years_words(n: int) -> str:
    """A watch's length as the site says it: "four years"."""
    words = {1: "one year", 2: "two years", 3: "three years", 4: "four years", 5: "five years"}
    return words.get(n, f"{n} years")


def _sites(city: City) -> dict[int, city_streets.Site]:
    """The city's intersections by the number its maps give them, from its ranking."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    table = _table(path) if path.exists() else pd.DataFrame()
    if not {"intersection", "streets", "latitude", "longitude"} <= set(table.columns):
        return {}
    return {
        int(si): city_streets.Site(str(streets), float(lat), float(lon))
        for si, streets, lat, lon in zip(
            table["intersection"],
            table["streets"],
            table["latitude"],
            table["longitude"],
            strict=True,
        )
        if on_earth(lat) and on_earth(lon)
    }


def _street_dates(site: Site, city: City) -> Callable[[str], str]:
    """For a street's name, when it was last changed by the city's lists of street changes
    (``changes_on``), in words; "" for no change on record."""
    from bike_safety_ca.actions import changes_on

    lists = change_files.of(city.name, site.repo / change_files.STREETS) if site.repo else []
    made = changes_on.pieces(x for x in change_files.items(lists) if x.get("city") == city.id)

    def said(street: str) -> str:
        months = [str(c["month"]) for c in changes_on.on(street, made)]
        dated = max((m for m in months if re.fullmatch(r"\d{4}-\d{2}", m)), default="")
        if not dated:
            return ""
        year, month = map(int, dated.split("-"))
        return f"part of it changed by {date(year, month, 1):%B %Y}"

    return said


def _where(site: Site, city: City) -> what_helps.Where:
    """For a pattern under "What could help", the streets or intersections with the most of
    its crashes (``pattern_places``), by the city's maps, in the years the pattern is
    counted in. A street's link opens the map's streets view without a filter: none of the
    map's filters counts just what a pattern does (how badly people were hurt has none, and
    "turning" is left turns, right turns and U-turns)."""
    from bike_safety_ca.site import corner_pages

    sites, years = _sites(city), ranked_years(city)
    dated = _street_dates(site, city)
    pages = corner_pages.by_place(city, site, on_foot(city))
    held: dict[bool, tuple[list[Any], list[pattern_places.Place], list[pattern_places.Place]]] = {}
    for walking, name in ((False, "crash-map.html"), (True, WALKING_MAP)):
        page = found(city, name)
        text = page.read_text() if page is not None else ""
        crashes = walking_corners.held(text, "DATA") or []
        # Each map's own notes: a change can matter for one way of getting about alone.
        changed = _changes_on(walking_corners.held(text, "CHANGED") or [])
        study = [
            s for s in walking_corners.held(text, "STUDY") or [] if isinstance(s.get("c"), list)
        ]
        names = [str(s["name"]) for s in study]
        streets = [
            pattern_places.Place(
                n, frozenset(s["c"]), f"{name}?view=streets&find={quote(n)}", dated(n)
            )
            for n, s in zip(names, study, strict=True)
        ]
        at: dict[int, set[int]] = {}
        for i, crash in enumerate(crashes):
            if crash.get("si") in sites:
                at.setdefault(crash["si"], set()).add(i)
        corners = [
            pattern_places.Place(
                (spot := sites[si]).streets,
                frozenset(here),
                corner_pages.href_at(pages, spot.streets, spot.lat, spot.lon)
                or f"{name}?corner={spot.lat:.6f},{spot.lon:.6f}",
                changed.get(_spot(spot.lat, spot.lon), ""),
            )
            for si, here in at.items()
        ]
        held[walking] = crashes, streets, corners

    def said(key: patterns.Key, walking: bool) -> str:
        crashes, streets, corners = held[walking]
        return pattern_places.said(
            streets, corners, pattern_places.matching(crashes, years, key, walking)
        )

    return said


def _streets_section(anchor: str, heading: str, intro: str, items: Sequence[str], see: str) -> str:
    return (
        f'<h2 id="{anchor}">{heading}</h2><p>{intro}</p>'
        f'<ol class="streets">{"".join(f"<li>{item}</li>" for item in items)}</ol>{see}'
    )


def _street_link(page: str, name: str, names: list[str]) -> str:
    """The street's name, opening a map's streets view at it where the map surely has that
    street (its search goes straight to one of exactly the name given)."""
    there = map_name(name, names)
    if there is None:
        return e(name)
    return f'<a href="{page}?view=streets&amp;find={quote(there)}">{e(name)}</a>'


def _other_views(city: City, walking: bool = False, walking_first: bool = False) -> str:
    """The crash maps' other views of the city, each a section of its own
    and only where the city has any: the first three streets to study for biking and, with
    ``walking``, those with the most recorded pedestrian crashes, each with the crashes on
    record there and where along it they were (``city_streets``). ``walking_first`` as in
    ``_top_lists``."""
    views = [_biking_streets(city, walking), _walking_streets(city) if walking else ""]
    if walking_first:
        views.reverse()
    return (BACK if all(views) else "").join(views)


def _biking_streets(city: City, walking: bool) -> str:
    """The biking streets to study (``id="streets"``)."""
    from bike_safety_ca.report import study_streets

    streets = study_streets_top(city)
    if not streets:
        return ""
    # Where both parts of the street model fell back, the streets are in order of the
    # crashes recorded there, and that is said (``study_streets.method``).
    how = study_streets.method(city.folder)
    counted = bool(how and not how["corners"] and not how["between"])
    past = study_streets.table(city.folder, len(streets))
    counts = past["past crashes"].astype(int).tolist() if "past crashes" in past else []
    crash_map = found(city, "crash-map.html")
    page = crash_map.read_text() if crash_map else ""
    drawn = city_streets.read(page, False, _sites(city))
    shown = bool(_map_list(city, MAP_STUDY))
    names = map_streets(page) if shown else []
    # The map's own line on a street, only where it has the street with the same count.
    details = {(s.name, s.crashes): s for s in drawn}

    def item(place: int, name: str) -> str:
        link = _street_link("crash-map.html", name, names)
        if not counts:
            return link
        n = counts[place]
        if there := details.get((name, n)):
            return f"{link}: {there.said(False)}{there.detail()}"
        return f"{link}: {n:,} bike crash{'' if n == 1 else 'es'}"

    one = len(streets) == 1
    lead = f"The {'street' if one else f'{len(streets)} streets'} "
    if counted:
        intro = f"{lead}with the most recorded bike crashes{_over(ranked_years(city))}."
    else:
        # Only where neither part of the order rests on past crashes alone.
        intro = (
            f"{lead}where we expect the most bike crashes."
            if how and all(how.values())
            else f"{lead}to look at first for bike crashes."
        )
        if counts:
            intro += (
                f" The number beside {'it' if one else 'each'} is the crashes police recorded"
                f" there{_over(ranked_years(city))}."
            )
            if counts != sorted(counts, reverse=True):
                intro += (
                    " Our estimate also uses a street's length and its car crashes, so a street"
                    " can come before one with more bike crashes."
                )
    return _streets_section(
        "streets",
        _biking("Streets to study", walking),
        intro,
        [item(i, s) for i, s in enumerate(streets)],
        '<p><a href="crash-map.html?view=streets">See the streets to study on the crash map</a>.</p>'
        if shown
        else "",
    )


def _over(years: tuple[int, int] | None) -> str:
    return f" from {years[0]} to {years[1]}" if years else ""


def _walking_streets(city: City) -> str:
    """The streets with the most recorded pedestrian crashes, the walking map's first
    three (``id="walking-streets"``): no model orders them (``study_streets.recorded``)."""
    walking_map = found(city, WALKING_MAP)
    page = walking_map.read_text() if walking_map else ""
    streets = city_streets.read(page, True, _sites(city))[:3]
    if not streets:
        return ""
    names = map_streets(page)
    # Every crash the map has, whether or not its intersections can be ranked.
    years = [int(c["y"]) for c in walking_corners.held(page, "DATA") if c.get("y")]
    return _streets_section(
        "walking-streets",
        "Walking: streets to study",
        f"The {'street' if len(streets) == 1 else f'{len(streets)} streets'} with the most"
        f" recorded pedestrian crashes{_over((min(years), max(years)) if years else None)}. Long,"
        " busy streets tend to come first. This is a count of police reports, not an estimate"
        " of risk.",
        [
            f"{_street_link(WALKING_MAP, s.name, names)}: {s.said(True)}{s.detail()}"
            for s in streets
        ],
        f'<p><a href="{WALKING_MAP}?view=streets">See these streets on the walking map</a>.</p>',
    )


def ranked_years(city: City) -> tuple[int, int] | None:
    """The years of crashes the city's ranking was built from, if it records them.

    Not the crash summary's years: a ranking may stop earlier than the latest records.
    """
    path = city.folder / "ranking" / "intersection_ranking.csv"
    return ranking.period(path, None) if path.exists() else None


def route_studies(city: City) -> list[dict[str, Any]]:
    """The walkbike-routes exports for the city that may be published."""
    return route_studies_in(city.routes)


def study_links(folder: Path, city: City) -> list[dict[str, Any]]:
    """The city's route studies as the crash map's pop-ups link to them
    (``route_links.table``): the city page's name for each, its folder on the site beside
    the crash map in ``folder``, and the layers its route map starts with."""
    found = []
    for study in route_studies(city):
        slug = f"routes-{_slug(study['study'])}"
        page = folder / slug / "map.html"
        found.append(
            {
                "study": study,
                "label": study["study"],
                "folder": slug,
                "export": str(study["_folder"]),
                "start": route_links.start_layers(page.read_text() if page.exists() else ""),
                "schools": _noun(study) == "schools",
            }
        )
    return found


def route_studies_in(folders: Iterable[Path]) -> list[dict[str, Any]]:
    """The walkbike-routes exports in ``folders`` (``route_studies``), each checked to be
    one this build reads and of real data."""
    found = []
    for folder in folders:
        meta = json.loads((folder / "site.json").read_text())
        if meta.get("version") != ROUTES_VERSION:
            raise ValueError(
                f"{folder}/site.json: format version {meta.get('version')!r}; this build reads"
                f" version {ROUTES_VERSION}"
            )
        if meta.get("synthetic"):
            raise ValueError(f"{folder}/site.json: a study of made-up data is not published")
        found.append({**meta, "_folder": folder})
    return found


# --- page pieces ------------------------------------------------------------

e = html.escape


def _links(
    up: str, guide: bool = False, part: str = "", at_index: bool = False, section: str = ""
) -> str:
    """The links on the right of every page's bar; ``guide`` when the site has a guide
    to using it, opened at ``section`` when one is given.

    ``part`` ("guide", "credits" or "methods") is the part of the site the page is in:
    its link is marked as the current one, as the page itself when ``at_index`` says
    the page is the one the link opens.
    """

    def mark(name: str) -> str:
        if name != part:
            return ""
        return ' aria-current="page"' if at_index else ' aria-current="true"'

    return (
        (
            f'<a href="{up}{GUIDE_PAGE}{"#" + section if section else ""}"{mark("guide")}>'
            "How to use</a>"
            if guide
            else ""
        )
        + f'<a href="{up}credits/index.html"{mark("credits")}>Credits</a>'
        f'<a href="{up}methods/index.html"{mark("methods")}>Methods</a>'
        f'<a href="{CODE}">Source code</a>'
    )


Trail = Sequence[tuple[str, str | None]]


def _crumbs(up: str, trail: Trail = (), marked: bool = True) -> str:
    """Where a page sits: Home, then each step (label, link from this page), the last unlinked.

    Home carries the site's mark when ``marked``; a page whose bar has the wordmark
    leaves it out. Its size and place are set here and not in a stylesheet, because the
    bar is also put into pages that have their own styles.
    """
    steps = [("Home", f"{up}index.html"), *trail]
    mark = (
        (
            f'<img src="{up}favicon.svg" alt="" width="20" height="20"'
            ' style="vertical-align:-4px;margin-right:.35rem">'
        )
        if marked
        else ""
    )
    items = [
        f'<a href="{href}">{mark if i == 0 else ""}{e(label)}</a>'
        if href and i < len(steps) - 1
        else f"<b>{mark if i == 0 else ''}{e(label)}</b>"
        for i, (label, href) in enumerate(steps)
    ]
    return '<nav class="crumbs" aria-label="Breadcrumb">' + " › ".join(items) + "</nav>"


def _wordmark(up: str) -> str:
    """The site's mark and name at the left of a page's bar, a link to the home page."""
    return (
        f'<a class="wordmark" href="{up}index.html"><img src="{up}favicon.svg" alt=""'
        f' width="24" height="24">{e(WORDMARK)}</a>'
    )


def _bar(up: str, trail: Trail, links: str) -> str:
    """A page's bar: the wordmark and the site's links, then where the page sits as a
    line of its own under the bar, so a long trail never pushes the links onto a second
    row. The home page, with nowhere to sit, has no such line."""
    crumbs = f'<div class="crumbs">{_crumbs(up, trail, marked=False)}</div>' if trail else ""
    return (
        f'<header>{_wordmark(up)}<nav class="site">{links}</nav>{share.SLOT}{_menu(links)}'
        f"</header>{crumbs}"
    )


def _menu(links: str, button: str = "Menu") -> str:
    """The site's links again, behind a Menu button (``button``, its contents): a phone
    shows this in place of the row of links (spec v2, section 14), a wider screen hides
    it. It closes when the keyboard leaves it, or on Escape, so it never covers what has
    the focus next."""
    leave = "if(!this.contains(event.relatedTarget))this.open=false"
    escape = "if(event.key==='Escape'&&this.open){this.open=false;this.firstChild.focus()}"
    return (
        f'<details class="menu" onfocusout="{e(leave)}" onkeydown="{e(escape)}">'
        f"<summary>{button}</summary>"
        f'<nav class="site-menu" aria-label="Site">{links}</nav></details>'
    )


TABLE_CORNERS = re.compile(r'<table class="corners"><thead>(.*?)</thead><tbody>(.*?)</tbody>', re.S)


def _labelled(page: str) -> str:
    """Each cell of a table of corners after the first two (rank, corner) marked with
    its column's heading, so a phone, which shows each row as a short stack, can say
    what each figure is ("Recorded 3 · Expected about 3.6")."""

    def label(found: re.Match[str]) -> str:
        heads = [
            html.unescape(re.sub(r"<[^>]+>", "", h)).strip()
            for h in re.findall(r"<th[^>]*>(.*?)</th>", found.group(1), re.S)
        ]

        def row(r: re.Match[str]) -> str:
            cells = iter(heads)

            def cell(c: re.Match[str]) -> str:
                name = next(cells, "")
                return f'{c.group(1)} data-label="{e(name)}"' if name else c.group(1)

            return re.sub(r"(<td\b[^>]*)(?=>)", cell, r.group(0))

        body = re.sub(r"<tr>.*?</tr>", row, found.group(2), flags=re.S)
        return f'<table class="corners"><thead>{found.group(1)}</thead><tbody>{body}</tbody>'

    return TABLE_CORNERS.sub(label, page)


# Before a warning, a triangle with a mark in it; it says nothing aloud, the words do.
WARN_ICON = (
    '<svg class="warn-ic" width="18" height="18" viewBox="0 0 24 24" fill="none"'
    ' stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
    ' aria-hidden="true"><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9'
    'a2 2 0 0 0-3.4 0z"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>'
)


def _icon(section: str, size: int = 18) -> str:
    """The picture for a kind of content, to go before its name; it says nothing aloud."""
    return (
        f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none"'
        ' stroke="currentColor" stroke-width="2" stroke-linecap="round"'
        f' stroke-linejoin="round" aria-hidden="true">{ICONS_BY_SECTION[section]}</svg>'
    )


def _hint(section: str, city: City) -> str:
    """A sentence on what a kind of content is, shown when the pointer rests on its link
    or picture; ready to go in a ``title``. It adds to the link's name and never stands
    in for it: a touch screen does not show it."""
    look = glance(city)
    years = f", {look.years[0]}–{look.years[1]}" if look.years else ""
    hints = {
        "hospital": "How many people are hurt walking and biking in the county, from hospital and"
        " police records",
        "crashes": f"Every police-recorded bike crash in {city.name}{years}, on a map"
        " you can filter",
        "on_foot": f"Every police-recorded pedestrian crash in {city.name}{years}, on a map"
        " you can filter",
        "model": "The intersections where the crash model expects the most bike crashes",
        "unusual": ranking.UNUSUAL_HINT,
        "walking": "Intersections with more pedestrian crashes on record than a similar"
        " intersection would usually have",
        "routes": "Likely walking and cycling routes to schools and other places, and where"
        " they meet traffic",
    }
    return e(hints[section])


def _contact(contact: str) -> str:
    """The footer's last words: an email address becomes a link to write to it."""
    if not contact:
        return ""
    if EMAIL.fullmatch(contact):
        return f' Questions or corrections: <a href="mailto:{e(contact)}">{e(contact)}</a>.'
    return " " + e(contact)


# The message "Request a city" opens, for the sender to edit. Only the first question needs
# an answer: a city's maps are made from public records (``docs/adding_a_city.md``). The
# second is what we most want to know (Geoff, 2026-12-31).
CITY_REQUEST = """Which California city would you like added?

Who would use the maps to push for safer walking and biking, and how? (It could be you.)


The rest is optional, but helps:

What is your role (city staff, school, advocate, resident)?

Is there a deadline, such as a plan update or a grant?

Which schools, stations or streets matter most?

Links to the city's walking, biking or safety plan, and to finished projects with their dates:

Could you check a draft, or suggest someone who could?
"""


def _request_city(contact: str) -> str:
    """The home page's line on asking for a city that is not listed, under the table of
    cities. Empty when the site's ``contact`` is not an email address to write to."""
    if not EMAIL.fullmatch(contact):
        return ""
    # An email's lines end in CR LF, in a link's body too (RFC 6068).
    message = quote(CITY_REQUEST.replace("\n", "\r\n"), safe="")
    href = f"mailto:{contact}?subject={quote('Request a city')}&body={message}"
    return (
        f'<p id="request-a-city">Don’t see your city? <a href="{e(href)}">Request a city</a>'
        " by email. It can be anywhere in California. Its name is all we need to start, but what"
        " helps most is knowing who would use the maps to push for safer walking and biking, and"
        " how. Which places matter most and links to any plans help too. We add cities"
        " as time allows, so we can’t promise a date.</p>"
    )


def _described(body: str, limit: int = 160) -> str:
    """A page's description for a search result or a shared link: its first paragraph
    as plain text, cut at a word within ``limit`` characters. Empty when the page has
    no paragraph."""
    found = re.search(r"<p\b[^>]*>(.*?)</p>", body, re.S)
    if found is None:
        return ""
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", "", found.group(1))).split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]  # room for the mark that says it goes on
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(",;:") + "…"


def _foot(site: Site, up: str) -> str:
    """The words at the foot of every page: when it was built, and where its sources are."""
    return (
        f"Built {e(site.built)} from public records. "
        f'<a href="{up}credits/index.html">Credits</a>.'
        f"{_contact(site.contact)}"
    )


def shell(
    site: Site,
    title: str,
    body: str,
    depth: int,
    trail: Trail = (),
    part: str = "",
    kind: str = "",
    home: bool = False,
    described: str = "",
) -> str:
    """A whole page; ``depth`` is how many folders below the site root it sits.
    ``home``: the home page, which carries the share card's own tags (see
    ``share_tags``) and says what the site is to search engines (``website_data``).
    ``kind`` is a class for its ``<main>`` ("page": a text page with a rail).

    Its title in the browser names the site after the page, and its description is the
    page's first paragraph, or ``described`` where given. ``part`` is the part of the site it is in, for the bar (see
    ``_links``); a page whose trail has one step is that part's own page.
    """
    up = "../" * depth
    named = title if title == site.title else f"{title} | {site.title}"
    if home and site.share:
        described = site.share.description
    described = described or _described(body)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{e(named)}</title>"
        + (f'<meta name="description" content="{e(described)}">' if described else "")
        + (share_tags(site) if home else share_tags(site, title, described))
        + (website_data(site) if home else "")
        + _icons(up)
        + f'<link rel="stylesheet" href="{up}style.css"></head><body>{SKIP}'
        + _bar(up, trail, _links(up, bool(site.guide), part, len(trail) == 1))
        + (f'<main id="main" class="{kind}">' if kind else '<main id="main">')
        + f"{body}</main>"
        f"<footer>{_foot(site, up)}</footer>"
        "</body></html>"
    )


def _size(path: Path) -> str:
    """A file's size as a reader wants it before a download: 640 KB, 5.3 MB."""
    size = path.stat().st_size
    return f"{size / 1e6:.1f} MB" if size >= 1e6 else f"{max(1, round(size / 1e3)):,} KB"


def _on_map(city: City, look: Glance, on_map: int | None, at_edge: int | None) -> str:
    """What the crash map counts, when it holds more of the city's crashes than the
    summary, and as much of the reason as the map itself establishes.

    The map also shows a crash the police recorded in the city at an intersection on
    its line, when the crash itself is placed just outside the outline (``shown`` in
    ``report``); ``at_edge`` is how many such crashes the map marks. When they account
    for the whole difference the page says the map adds them. When they account for
    part of it, or the map does not mark them (one written before it did, or made from
    newer tables than the summary), the page gives the map's total and only what is
    counted, and no reason for the rest.
    """
    if on_map is None or on_map <= look.cyclist:
        return ""
    if not at_edge:
        return f" The map shows {on_map:,}."
    where = (
        f"recorded in {e(city.name)} at"
        f" {'an intersection' if at_edge == 1 else 'intersections'} on the city boundary, placed"
        " just outside it."
    )
    if look.cyclist + at_edge == on_map:
        return f" The map shows {on_map:,}: it adds {at_edge:,} {where}"
    return f" The map shows {on_map:,}, {at_edge:,} of them {where}"


def cite(site: Site, city: City, look: Glance) -> str:
    """A credit line for a city's page, ready to paste: the records, their months and
    the site."""
    span = f" {look.years[0]} to {look.to or look.years[1]}" if look.years else ""
    where = f", {re.sub(r'^https?://', '', site.url).rstrip('/')}" if site.url else ""
    both = found(city, WALKING_MAP) is not None
    return (
        f"{'Walking and biking' if both else 'Bike'} crashes in {city.name}{where}, from crash records{span} in TIMS (SafeTREC, UC "
        "Berkeley) and CCRS (California Highway Patrol)."
    )


def _sentence(items: list[str]) -> str:
    """Items as a sentence's list: "a", "a and b", "a, b and c"."""
    return " and ".join([", ".join(items[:-1]), items[-1]] if len(items) > 2 else items)


# Under each section the city page's list of sections links to: the way back to that list,
# for a phone, where the page is long (#313). Hidden on a wide screen and in print.
BACK = '<p class="to-sections"><a href="#sections">Back to the list of sections</a></p>'


def _young(look: Glance, period: str) -> tuple[str, str]:
    """The card for crashes involving a young cyclist: how many of how many, and the share
    where it means something (#313). No share of no crashes, nor of a count it exceeds."""
    label = f"involved a cyclist {e(look.child_label)}, {period}"
    if look.cyclist <= 0 or not 0 <= look.child <= look.cyclist:
        return f"{look.child:,}", label
    share = round(100 * look.child / look.cyclist)
    return f"{look.child:,} of {look.cyclist:,}", f"(about {share}%) {label}"


def _kind(address: str, size: str) -> str:
    """What a report's link opens: a PDF and its size, or a page to print."""
    if address.endswith(".pdf"):
        return f"PDF, {size}" if size else "PDF"
    return "web page, prints from your browser"


def _reports_box(
    briefing: str,
    briefing_size: str,
    residents: str,
    draft: str | None = None,
    findings: str = "",
) -> str:
    """A city page's reports on its priority corners, near the top where they are seen
    (not folded into the meeting list): the two-page briefing, the full report and, where
    the city has one, the residents' version, each with what it is for. ``draft``: while
    the reports are drafts, the address to send comments to (as ``city_report.draft_note``)."""
    items = [
        f'<li><a href="{e(briefing)}">Two-page briefing</a>'
        f' <span class="sub">{_kind(briefing, briefing_size)}</span>'
        "<br>The places to start, on two pages to print and hand out.</li>"
        if briefing
        else "",
        f'<li><a href="{e(findings)}">Slides</a>'
        "<br>The same findings as a short slide deck, to show at a meeting.</li>"
        if findings
        else "",
        '<li><a href="report/index.html">Full report</a>'
        "<br>Each place to start in detail, with its crashes, the city's plans for it and"
        " suggested next steps.</li>",
        f'<li><a href="{e(residents)}">For residents</a>'
        "<br>The places to raise with the city, who to bring them to and what to bring.</li>"
        if residents
        else "",
    ]
    from bike_safety_ca.site import city_report

    note, label = "", ""
    if draft is not None:
        note = f"<p>These are drafts for comment. Tell us what is unclear, missing or wrong.{city_report.write_to(draft)}</p>"
        label = ' <span class="draft">Draft</span>'
    return (
        '<section class="reports" aria-labelledby="reports">'
        f'<h2 id="reports">Reports on where to start{label}</h2>'
        f"{note}<ul>{''.join(items)}</ul></section>"
    )


def _more(*links: str) -> str:
    """Secondary links in one muted row; nothing when every link is missing."""
    present = [link for link in links if link]
    return f'<p class="more">{"".join(present)}</p>' if present else ""


def _ranks(first: int, last: int) -> str:
    """What the button of a fold says: the ranks under it."""
    return f"Show ranks {first} to {last}" if last > first else f"Show rank {first}"


def _fold(summary: str, body: str) -> str:
    """A closed "Show more" fold under a list on a city page (Geoff, 2026-12-19). Printed
    open, its summary left off the paper (``style.css``: ``details.fold``)."""
    return f'<details class="fold"><summary>{e(summary, quote=False)}</summary>{body}</details>'


# ``ranking.ABOVE_COUNT``, said once for the list instead of at each intersection.
ABOVE_COUNT = (
    "An estimate can be higher than the recorded count over the same years, because it also uses"
    " the car crashes at the intersection, the size of the roads and the bike crashes along"
    " its streets."
)


def _model_saw(why: str) -> str:
    """The roads and the crashes on record in a corner's note from the model (``why``),
    without the estimate, which has a column of its own."""
    return why.split(" Our estimate for this intersection:")[0]


def _counted(why: str) -> tuple[str, str]:
    """A corner's recorded and expected bike crashes, from the model's note (``why``)."""
    seen = re.search(r"(\d+) (?:bike|pedestrian) crash(?:es)?", why)
    expected = re.search(r"(about [\d.]+|under 0\.1) (?:bike|pedestrian) crashes", why)
    return (seen.group(1) if seen else "", expected.group(1) if expected else "")


def _study_to(study: dict[str, Any]) -> str:
    """Where a study's routes go, in a few words."""
    return {"schools": "to these schools", "stations": "to these stations"}.get(
        _noun(study), "to places around town"
    )


def _trip_lengths(study: dict[str, Any]) -> str:
    """The longest trips a study's priorities count, for each way of travel it lists: that
    of its first full-length run (``facts.first_runs``)."""
    from bike_safety_ca.actions import facts  # it imports this module

    listed = {p.get("mode") for p in study.get("priority") or ()}
    if not listed or "_folder" not in study:
        return ""
    runs = {str(r.get("id")): r for r in facts._map_runs(facts.map_data(study))}
    caps = {
        mode: cap
        for mode, id_ in facts.first_runs(study).items()
        if mode in listed and (cap := (runs.get(id_, {}).get("summary") or {}).get("time_cap_min"))
    }
    if not caps:
        return ""
    if len(set(caps.values())) == 1 and listed == {*caps}:
        longest = f"trips of up to {next(iter(caps.values())):g} minutes"
    else:
        words = {"walk": "walking", "bike": "cycling"}
        longest = _sentence(
            [f"{words[m]} trips of up to {cap:g} minutes" for m, cap in caps.items()]
        )
    return f", counting {longest}"


def _study(
    study: dict[str, Any],
    thumbs: Collection[str],
    crashes: Callable[[dict[str, Any]], str] = lambda place: "",
    noted: bool = True,
) -> str:
    """One route study as a card: its map's preview beside its title and links, its
    priorities by mode in two columns. ``noted``: whether it says what its student numbers
    are (``STUDENTS_NOTE``), which a page says once."""
    slug = e(_slug(study["study"]))
    label = ' <span class="draft">Draft</span>' if study.get("draft") else ""
    preview = (
        f'<a class="map routes" href="routes-{slug}/map.html"><img src="routes-{slug}/map.webp"'
        f' width="{CITY_MAP[0]}" height="{CITY_MAP[1]}"'
        f' alt="The routes map for {e(study["study"])}" loading="lazy"></a>'
        if _slug(study["study"]) in thumbs
        else ""
    )
    lists = "".join(
        f"<details open><summary>Priority places for {e(name.lower())} ({n})</summary>{items}</details>"
        for name, items, n in _priorities(list(study.get("priority", [])), study, crashes)
    )
    return (
        f'<section class="study"><div class="top">{preview}<div class="about">'
        f"<h3>{e(study['study'])}{label}</h3>"
        f"<p>Likely walking and cycling routes {_study_to(study)}, and the streets and"
        f" crossings to look at first{_trip_lengths(study) if lists else ''}.</p>"
        + _route_links(study, slug)
        + "</div></div>"
        + (STUDENTS_NOTE if noted and 'class="sub people"' in lists else "")
        + (f'<div class="lists">{lists}</div>' if lists else "")
        + "</section>"
    )


def _studies(
    studies: Sequence[dict[str, Any]],
    thumbs: Collection[str],
    crashes: Callable[[dict[str, Any]], str],
) -> str:
    """A city's route studies, with ``STUDENTS_NOTE`` in the first that has student numbers."""
    cards = ""
    for study in studies:
        cards += _study(study, thumbs, crashes, STUDENTS_NOTE not in cards)
    return cards


def _study_sources(studies: Sequence[dict[str, Any]]) -> str:
    """The sources of a city's route studies, folded: each once, however many use it."""
    credits = dict.fromkeys(str(c) for study in studies for c in study.get("credits", []))
    if not credits:
        return ""
    return (
        f'<details class="sources"><summary>Sources for {_these(len(studies), "study", "studies")}'
        f' ({len(credits)})</summary><ul class="credit">'
        + "".join(f"<li>{e(c)}</li>" for c in credits)
        + "</ul></details>"
    )


def _these(n: int, one: str, many: str) -> str:
    return f"this {one}" if n == 1 else f"these {many}"


@functools.lru_cache(maxsize=128)
def _city_counts(
    page: Path, years: tuple[int, int] | None, walking: bool, _mtime: int, _size: int
) -> patterns.City:
    from bike_safety_ca.site import corner_history, corner_pages  # they import this module

    rows = corner_history.map_data(page.read_text(), ("DATA",)).get("DATA") or []
    return patterns.city(corner_pages._within(rows, years), walking)


def city_patterns(site: Site) -> dict[str, dict[bool, patterns.City]]:
    """Every city's crash patterns, biking and walking, in the years its corners are ranked
    on; nothing for a site of too few cities to compare one with the others."""
    if len(site.cities) <= patterns.CITIES:
        return {}
    held: dict[str, dict[bool, patterns.City]] = {}
    for city in site.cities:
        for walking, name in ((False, "crash-map.html"), (True, WALKING_MAP)):
            page = found(city, name)
            if page is not None:
                now = page.stat()
                held.setdefault(city.id, {})[walking] = _city_counts(
                    page, ranked_years(city), walking, now.st_mtime_ns, now.st_size
                )
    return held


def city_page(
    site: Site,
    city: City,
    has_thumb: bool,
    route_thumbs: Collection[str] = (),
    on_map: int | None = None,
    at_edge: int | None = None,
    report: bool = False,
    briefing: str = "",
    residents: str = "",
    briefing_size: str = "",
    findings: str = "",
    slides: int = 0,
    cover: str = "",
    pictures: Collection[str] = (),
) -> str:
    """A city's page: what could help, then its lists of intersections (``pictures``: which
    of them, "unusual", "walking" and "model", the build made a map for), then the crash map. ``report``: the build wrote its printable report, ``briefing``
    the address of its two-page briefing beside it (#303) and ``briefing_size`` the size of
    its PDF, and ``residents`` the address of its residents' version, where the build
    wrote one; ``findings`` the address of its findings as slides (``findings_deck``),
    where the build wrote them. ``slides`` is the number of slides in the city's deck (none: no card for
    it) and ``cover`` the picture on its cover, from the city's folder. ``on_map`` is the number of
    the city's bike crashes its crash map holds, and ``at_edge`` how many of those it
    marks as outside the city's outline, when they are known (``map_count``,
    ``map_at_edge``)."""
    county = site.counties[city.county]
    look = glance(city)
    top = corners(city)
    studies = route_studies(city)
    period = f"{look.years[0]}–{look.years[1]}" if look.years else ""
    upto = f", records {'into' if look.partial else 'to'} {look.to}" if look.to else ""
    # Records that end before a department's year without reports say, where the end is
    # given, that it stopped (a fact, not the cause of the end), linking to the warning.
    if upto and reports_stopped(city):
        upto += ' (<a href="#reporting">one police agency stopped reporting</a>)'
    dates = (f"Crash data {period}{upto} · " if period else "") + f"built {e(site.built)}"
    # The page's totals in a sentence, so the intersections start on the first screen
    # (Geoff, 2026-12-22).
    walked = on_foot(city)
    walking_first = walking_leads(city)
    lead = f"Where cyclists are hurt in {e(city.name)}."
    if look.years:
        first, last = look.years
        over = f"in {first}" if first == last else f"from {first} to {last}"
        lead = (
            f"Police recorded <b>{look.cyclist:,}</b> bike injury"
            f" crash{'' if look.cyclist == 1 else 'es'} {over}"
            f"{_how_bad_biking(city, look.cyclist) if walked else ''}."
        )
        if look.child_label:
            lead += f" <b>{look.child:,}</b> involved a cyclist {e(look.child_label)}."
    parts = [
        f"<h1>{e(city.name)}</h1>",
        f'<p class="lead">{lead}</p>',
        _walking_total(walked, look.years) if walked else "",
        f'<p class="sub">{e(county.name)} · {dates}'
        + (f" · {IN_BOTH}" if walked and walked.crashes and look.years else "")
        + "</p>",
    ]
    notes = reporting_notes(city)
    said = reporting_caution(city)
    # Never folded, and ahead of the lists: the detail and the yearly counts are below.
    if notes or said:
        parts.append(
            f'<p class="short-reports">{WARN_ICON}<span>Some police reports appear to be missing,'
            ' so these counts may be low. <a href="#reporting">See which years</a></span></p>'
        )
    # The city's slide deck (``site/deck.py``) as a card with its cover, ahead
    # of the lists: the best first thing to show a newcomer, and it was easy to miss under
    # them (Geoff, 2026-12-28).
    if slides:
        parts.append(
            deck_card(
                "deck/index.html",
                f"A quick tour, in {slides} slides",
                # What the deck is for, not what is on each slide: a deck leaves out a slide
                # it has no figures for. An introduction to the tools, not the city's findings.
                f"What this site's {'walking and biking maps' if walked else 'maps'} show for"
                f" {city.name}, and how to use them. Good for"
                " introducing the site to someone.",
                cover,
            )
        )
    # The links to the page's sections go here once its lists are known, then the lists.
    lists_at = len(parts)
    # The briefing as a button under the lists, where the build printed one (#313). The crash map's
    # buttons are in its own section only: here they were the same button twice.
    if report and briefing:
        parts.append(
            '<p class="buttons lead-actions">'
            f'<a class="button quiet" href="{e(briefing)}">Print the two-page briefing</a></p>'
        )
    if report:
        parts.append(
            _reports_box(
                briefing,
                briefing_size,
                residents,
                site.contact if site.reports_draft else None,
                findings,
            )
        )
    # The two lists go to the top of the page once they are made (``lists_at``).
    others = _other_lists(city, walking_first)
    schooled = _schooled(city, _listed_points(city))
    standout = (
        _unusual(site, city, "unusual" in pictures, walked is not None, others, schooled)
        if top
        else ""
    )
    walking = (
        _walking_list(
            site,
            city,
            walked,
            "walking" in pictures,
            {said, *notes},
            functools.cache(lambda: corner_pages.by_place(city, site, walked)),
            others,
            schooled,
        )
        if walked
        else ""
    )
    risky_walking = (
        _walking_risky(
            site,
            city,
            walked,
            "model-walking" in pictures,
            functools.cache(lambda: corner_pages.by_place(city, site, walked)),
            others,
            schooled,
        )
        if walked and walked.risky
        else ""
    )
    downloads = pdfs(city)
    # A change in police reporting: a quiet note under the map's way in, with the yearly
    # counts beside it so the change can be seen, not a warning over the whole section.
    # Why the chart is there comes first, then the counts, then the agency's detail (#309).
    # A fall in reported crashes is not said to be a fall in crashes.
    # With no yearly table there is no chart: then the line says what the change means
    # without pointing to one, and the agency's detail follows as before (RC-01).
    # The block shows with the caution alone too: the years check can flag years no
    # department's lasting fall explains (RW-01).
    chart = years_chart(city, chart_to(city, look.to)) if notes or said else ""
    reporting_note = (
        '<div class="reporting" id="reporting">'
        f'<p class="why">{WARN_ICON}<span>'
        # The site's one sentence on the reporting leads (``reporting_caution``), so the
        # page gives one message; the check's detail follows it.
        + (
            e(said)
            if said
            else ("This chart is here because police" if chart else "Police")
            + f" reporting in {e(city.name)} appears to have changed."
        )
        + (
            ""  # the warning says it itself
            if said
            else (" Fewer crashes in these counts" if chart else " Fewer recorded crashes")
            + " can mean fewer reports, not safer streets."
        )
        + "</span></p>"
        + chart
        + "".join(f'<p class="detail">{e(note)}</p>' for note in notes)
        + "</div>"
        if notes or said
        else ""
    )
    # Folded: the warning itself is at the top of the page, never folded, and its link
    # opens this (``city.js``; browsers open a fold for a link into it too).
    if reporting_note:
        reporting_note = _fold("Which years have missing reports", reporting_note)
    preview = (
        f'<a class="map" href="crash-map.html"><img src="crash-map.webp"'
        f' width="{CITY_MAP[0]}" height="{CITY_MAP[1]}" alt="The crash map" loading="lazy"></a>'
        if has_thumb
        else ""
    )
    watched = (
        _watching(city, functools.cache(lambda: corner_pages.by_place(city, site, walked)))
        if standout
        else ""
    )
    parts.append(
        f'<h2 id="crashes">{_icon("crashes", 22)}Crash map</h2>'
        + f'<div class="pair">{preview}<div class="about">'
        f"<p>Every injury crash involving a cyclist{' or a person walking' if walked else ''}"
        " that police recorded. Filter by age, year, time of day and how the crash happened,"
        " and zoom in for collision diagrams.</p>"
        # Named as on the home page (``_answers``): one map for each, where there are two.
        '<p class="buttons map-buttons"><a class="button" href="crash-map.html">Open the'
        f" {'biking' if walked else 'crash'} map</a>"
        + (f'<a class="button" href="{WALKING_MAP}">Open the walking map</a>' if walked else "")
        + "</p>"
        + '<ul class="more">'
        + "".join(
            f"<li>{link}</li>"
            for link in (
                '<a href="#prints">Printable biking maps and lists (PDF)</a>' if downloads else "",
                _how_link(site, "crashes", "How the crash map is made", "../"),
                _guide_link(site, CRASH_GUIDE, "Guide: checking a street or intersection", "../"),
            )
            if link
        )
        + "</ul></div></div>"
        # What the count covers, and what police reports leave out.
        + (
            f'<p class="sub">{_on_map(city, look, on_map, at_edge).strip()}'
            + (" " if _on_map(city, look, on_map, at_edge) else "")
            + "Police reports miss most falls and many crashes with no car involved.</p>"
            if look.years
            else ""
        )
        + reporting_note
        # Where to tell us of a change: with the changed corners, where there are any.
        + ("" if watched else _tell(site, city))
        + BACK
    )
    # The crash map's other views stand on their own inputs, ranked corners or not.
    if views := _other_views(city, walked is not None, walking_first):
        parts.append(views + BACK)
    if top:
        risky = _risky(site, city, "model" in pictures, bool(walking), others, schooled)
        listed_any = standout and any(len(x) for x in standout_page(city) if x is not None)
        lists = _top_lists(
            site, standout, risky, not listed_any, walking, walking_first, risky_walking
        )
    elif walking:
        lists = _top_lists(site, "", "", False, walking, risky_walking=risky_walking)
    else:
        lists = ""
    # What to do about the crashes, then the lists of where they are.
    help = what_helps.section(
        city_patterns(site),
        city.id,
        city.name,
        kind_corners(site, city),
        walking_first,
        _where(site, city),
    )
    parts.insert(lists_at, (help and help + BACK) + lists)

    if studies:
        kinds = _study_kinds(studies)
        to = [
            {"schools": "a school", "stations": "a station"}.get(k, "places around town")
            for k in kinds
        ]
        draft = (
            " A study marked draft is not final: its maps show potential trips, not counts of"
            " people, and its lists may change."
            if any(study.get("draft") for study in studies)
            else ""
        )
        crashes_at = _priority_crashes(city)
        parts.append(
            f'<h2 id="routes">{_icon("routes", 22)}Walking and cycling routes</h2>'
            f"<p>Where people would walk or cycle to {' or '.join(to)}, and where those routes"
            f" meet traffic.{draft}</p>"
            + _studies(studies, route_thumbs, crashes_at)
            + _study_sources(studies)
            + _more(
                _how_link(site, "routes", "How the route maps are made", "../"),
                # The guide's walkthrough is for a school study; a city with only
                # stations has none to point to.
                _guide_link(
                    site,
                    "look-at-routes-to-a-school",
                    "Guide: looking at routes to a school",
                    "../",
                )
                if "schools" in kinds
                else "",
                f'<a href="../{MAPS_GUIDE}">How to use the route maps</a>'
                if route_guide(site)
                else "",
            )
            + BACK
        )
    # A city with no route study has no routes section at all (#89).

    # The corners the city has already changed come after the places still to look at.
    if watched:
        parts.append(watched + _tell(site, city) + BACK)

    # County figures, which link away from the page, come after the city's own.
    parts.append(
        '<section class="callout"><div>'
        f'<h2 id="hospital">{_icon("hospital", 22)}Walking and biking injuries across the county</h2>'
        "<p>How many people are hurt walking and biking, from hospital and police records, for"
        f" {e(county.name) + ' as a whole and for California' if county.hospital else 'California'}."
        " Most hospital figures count people by where they live, and police figures by where"
        " the crash happened. Don’t add these figures to the counts above.</p>"
        + _more(
            _how_link(site, "hospital", "How these figures are made", "../"),
            _guide_link(
                site,
                "find-walking-and-biking-injury-figures",
                "Guide: finding injury figures",
                "../",
            ),
        )
        + '</div><p class="buttons">'
        + (
            f'<a class="button quiet" href="../county/{county.id}/index.html">{e(county.name)}</a>'
            if county.hospital
            else ""
        )
        + '<a class="button quiet" href="../state/index.html">California, statewide</a>'
        "</p></section>" + BACK
    )
    # The reports first where the city has them, then the maps and lists.
    reports = (
        [
            f'<li><a href="{e(briefing)}">Two-page briefing on where to start</a>'
            f' <span class="sub">{_kind(briefing, briefing_size)}</span></li>'
            if briefing
            else "",
            '<li><a href="report/index.html">Full report on where to start</a>'
            ' <span class="sub">web page, prints from your browser</span></li>',
        ]
        if report
        else []
    )
    # What a council member or an advocate takes to a meeting, together in one section: what
    # to print, the message to city staff (``share.fill``), the guide's advice and the line
    # to paste (#228, #313; one section since Geoff, 2026-12-28).
    links = "".join(reports) + "".join(
        f'<li><a href="{name}">{e(_pdf_label(name, city))}</a>'
        f' <span class="sub">PDF, {_size(source)}</span></li>'
        for name, source in downloads.items()
    )
    parts.append(
        '<h2 id="meeting">Take it to a meeting</h2>'
        f"<p>{check_changes(site, city, 'on these lists', any(change_tips.NO_LIST in p for p in parts))}</p>"
        + change_tips.button(
            site.contact, city.name, _city_address(site, city), tell_root(site, "../")
        )
        + (_asks(site) if ROW in lists else "")
        + (
            f'<h3 id="prints">Printable {"reports, " if report else ""}biking maps and lists</h3>'
            f'<ul class="prints">{links}</ul>'
            if links
            else ""
        )
        + share.STAFF_SLOT
        + _more(
            _guide_link(site, "taking-it-to-a-meeting", "The guide's tips for a meeting", "../")
        )
        + '<h3 id="cite">Credit this page</h3>'
        "<p>Where you use its figures or maps, a line to paste:</p>"
        f'<p class="cite">{e(cite(site, city, look))}</p>' + BACK
    )
    streets = OSM_WALKING if walked else OSM_CREDIT
    parts.append(f'<p class="credit">{e(CRASH_CREDIT)} {e(streets)}</p>')
    body = "".join(parts)
    # The switch between the lists brings the script; a page without one still needs it for
    # the links into the fold.
    if 'id="reporting"' in body and CITY_SCRIPT not in body:
        parts.append(f'<script src="../{CITY_SCRIPT}" defer></script>')
    parts.insert(lists_at, _on_this_page(body, city.name))
    # The page's first words are its bike crashes: one with a walking map too says both in
    # its title and description.
    both = found(city, WALKING_MAP) is not None
    return shell(
        site,
        f"{city.name}: biking and walking crashes" if both else city.name,
        _labelled("".join(parts)),
        depth=1,
        trail=[(city.name, None)],
        described=f"Where people biking and walking are hurt in {city.name}, from police"
        " records: crash maps, and the intersections to look at first."
        if both
        else "",
    )


# The city page's sections in the groups of its contents line, by heading.
GROUPS = (
    ("What could help", ("what-could-help",)),
    (
        "Where to look",
        (
            "unusual",
            "walking",
            "model",
            "model-walking",
            "reports",
            "crashes",
            "streets",
            "walking-streets",
            "routes",
        ),
    ),
    ("Background", ("watching", "hospital", "meeting")),
)


# A long heading's name in the contents line, in the heading's own words.
SHORTER = (
    (" than similar intersections", ""),
    (": risky intersections", ": risky"),
    (": streets to study", ": streets"),
    ("Walking and cycling routes", "Routes"),
    ("Changed, still watching", "Changed"),
    ("Walking and biking injuries across the county", "County figures"),
)


def _short(heading: str) -> str:
    for long, short in SHORTER:
        heading = heading.replace(long, short)
    return heading


def _on_this_page(body: str, city: str) -> str:
    """The city page's contents line: links to its sections in three groups, each named in its
    heading's words (``_short``) and in the page's order. A group whose one section has the group's own name
    is that link alone."""
    headings = {
        id_: (at.start(), re.sub(r"<[^>]+>", "", at[2]).strip().removesuffix(f" in {e(city)}"))
        for at in re.finditer(r'<h2\b[^>]*?\bid="([^"]+)"[^>]*>(.*?)</h2>', body, re.S)
        if (id_ := at[1])
    }
    rows = []
    for group, sections in GROUPS:
        here = sorted((*headings[x], x) for x in sections if x in headings)
        if not here:
            continue
        links = " ".join(f'<a href="#{id_}">{_short(name)}</a>' for _, name, id_ in here)
        alone = [name for _, name, _ in here] == [group]
        rows.append(f"<div>{'' if alone else f'<span>{group}:</span> '}{links}</div>")
    return f'<nav class="on-page" id="sections" aria-label="On this page">{"".join(rows)}</nav>'


def _how_bad_biking(city: City, total: int) -> str:
    """The fatal and serious ones of the city's bike crashes, said as the walking total says
    them, where its crash map has the same crashes as the ``total``."""
    page = found(city, "crash-map.html")
    held, fatal, serious = walking_corners.severities(page.read_text()) if page else (0, 0, 0)
    return walking_corners.how_bad(fatal, serious) if held == total else ""


def _walking_total(held: walking_corners.Walking, years: tuple[int, int] | None) -> str:
    """The city's pedestrian crashes, under its bike ones: never added to them, as a crash
    between a cyclist and a person walking is in both counts (``IN_BOTH``). ``years``: the
    records', where the bike total has given them."""
    if held.crashes is None:
        return ""
    said = f"<b>{held.crashes:,}</b>" if held.crashes else "no"
    span = held.years
    # The bike total has just said the records' years.
    over = f" from {span[0]} to {span[1]}" if span and not years else ""
    return (
        f'<p class="lead">{"They" if years else "Police"} recorded {said}'
        f" pedestrian injury crash{'' if held.crashes == 1 else 'es'}{over}"
        f"{walking_corners.how_bad(held.fatal, held.serious)}.</p>"
    )


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# A city's files as ``report map`` names them, by the name the site publishes them under
# (after the city's prefix).  A folder may also hold them already prefixed, as in
# ``los-altos-crash-map.html``; either is found.
NATIVE = {
    "crash-map.html": "crash_movement_map.html",
    "crash-map-walking.html": "walking_map.html",
    "city.pdf": "city.pdf",
    "risky-intersections.pdf": "predicted_risk.pdf",
    "top-corners.pdf": "top_corners.pdf",
    "unusual-corners.pdf": "unusual_corners.pdf",
    "unusual-corners-list.pdf": "unusual_list.pdf",
}
# Names the site published a file under before, by its name now: the old address is
# sent on to the new (``redirects``), and a folder may still hold a copy under it.
# "Predicted risk" went in December 2026: the model gives a rate, not a forecast.
FORMER = {"risky-intersections.pdf": "predicted-risk.pdf"}
# The names a city's prints are published under, after the city's prefix, where they are
# not the names ``report`` gives them: each says what the file is (December 2026). The
# old address of each is sent on to the new one (``redirects``).
PUBLISHED = {
    "city.pdf": "crash-map.pdf",
    "risky-intersections.pdf": "risky-intersections-map.pdf",
    "top-corners.pdf": "risky-intersections-list.pdf",
    "unusual-corners.pdf": "stand-out-corners-map.pdf",
    "unusual-corners-list.pdf": "stand-out-corners-list.pdf",
}
_INTERNAL = {published: name for name, published in PUBLISHED.items()}
# The names the site gives the risk map, the corner list and the unusual corners' map.
RESERVED = {"risky-intersections", "top-corners", "unusual-corners", "unusual-corners-list"} | {
    name.removesuffix(".pdf") for name in PUBLISHED.values()
}
CORNER = re.compile(r"corner-(\d+)\.pdf")


def found(city: City, name: str) -> Path | None:
    """The file in the city's folder published as ``<files>-<name>``, if there is one."""
    candidates = [city.folder / f"{city.files}-{name}", city.folder / NATIVE.get(name, name)]
    if name in FORMER:
        candidates.append(city.folder / f"{city.files}-{FORMER[name]}")
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def pdfs(city: City) -> dict[str, Path]:
    """The city's print versions: the name each is published under, and its file.

    With the city's config, its framings in the order it lists them; without, the
    opening view and any ``corner-N``.  Then the risk map, the top-corners list and the
    map of the corners with unusually many crashes.
    """
    ranked: set[str] = set()
    if city.prints is not None:
        # A ranked corner print ({top: N}) only as `report` writes it (its own name),
        # never a copy under the city's prefix, which no later print run replaces.
        framings = [f"{p.name}.pdf" for p in city.prints]
        ranked = {f"{p.name}.pdf" for p in city.prints if p.rank}
    else:
        corners = set()
        for path in city.folder.glob("*corner-*.pdf"):
            match = CORNER.fullmatch(path.name.removeprefix(f"{city.files}-"))
            if match:
                corners.add(int(match.group(1)))
        framings = ["city.pdf", *(f"corner-{n}.pdf" for n in sorted(corners))]
    names = [
        *framings,
        "risky-intersections.pdf",
        "top-corners.pdf",
        "unusual-corners.pdf",
        "unusual-corners-list.pdf",
    ]
    return {
        f"{city.files}-{PUBLISHED.get(name, name)}": source
        for name in names
        if (source := _ranked_print(city, name) if name in ranked else found(city, name))
        is not None
    }


def _ranked_print(city: City, name: str) -> Path | None:
    """A ranked corner print ({top: N}) under the name ``report`` gives it. A print run
    removes the print of a place the report no longer lists, so the file there is the
    rank's; one made before the config asked for ``{top: N}`` (a hand-placed
    ``corner-k``) is served until the next print run replaces it. A copy under the
    city's prefix is not: no print run replaces or removes it."""
    source = city.folder / name
    return source if source.is_file() else None


def redirects(site: Site, out: Path | None = None) -> str:
    """Cloudflare's ``_redirects``: each file's former address sent on to its own, for
    the files this build publishes. With ``out``, the built site, only to a file that
    is there: a briefing is printed only where a browser can print it."""
    from bike_safety_ca.site import city_report

    lines = []
    for city in site.cities:
        published = pdfs(city)
        for name, now in PUBLISHED.items():
            if f"{city.files}-{now}" in published:
                for old in (name, *([FORMER[name]] if name in FORMER else [])):
                    lines.append(f"/{city.id}/{city.files}-{old} /{city.id}/{city.files}-{now} 301")
        if city.report:
            lines.append(
                f"/{city.id}/report/{city_report.BRIEFING_PDF}"
                f" /{city.id}/report/{briefing_pdf(city)} 301"
            )
    for county in site.counties.values():
        if county.hospital and any(c.county == county.id for c in site.cities):
            lines.append(
                f"/county/{county.id}/report.pdf /county/{county.id}/{county_pdf(county)} 301"
            )
    if out is not None:
        lines = [line for line in lines if (out / line.split()[1].lstrip("/")).is_file()]
    return "".join(f"{line}\n" for line in lines)


def briefing_pdf(city: City) -> str:
    """The name of a city's printed briefing (in its ``report`` folder): the city's
    prefix, so a saved copy says which city it is for."""
    return f"{city.files}-briefing.pdf"


def county_pdf(county: County) -> str:
    """The name of a county's printed hospital report, which says whose and what it is."""
    return f"{county.id}-county-bike-injuries.pdf"


def _printed_place(source: Path | None) -> str | None:
    """The place a ``{top: N}`` corner print shows, as ``report`` recorded it beside the
    print (``PRINTED_PLACES``), by the print's own file name; ``None`` when not recorded."""
    if source is None:
        return None
    record = source.parent / PRINTED_PLACES
    try:
        places = json.loads(record.read_text()) if record.is_file() else {}
    except ValueError:
        return None
    place = places.get(source.name) if isinstance(places, dict) else None
    return place if isinstance(place, str) and place else None


def _pdf_label(published: str, city: City) -> str:
    name = published.removeprefix(f"{city.files}-")
    name = _INTERNAL.get(name, name).removesuffix(".pdf")
    fixed = {
        "risky-intersections": "Risky intersections map",
        "top-corners": "Risky intersections list",
        "unusual-corners": f"{ranking.UNUSUAL}: map",
        "unusual-corners-list": f"{ranking.UNUSUAL}: list",
    }
    if name in fixed:
        return fixed[name]
    framing = next((p for p in city.prints or () if p.name == name), None)
    risk = ", risky intersections" if framing and framing.view == "risk" else ""
    # A framing at a corner is named by its place, whatever its file is called.
    if framing and framing.at:
        return f"Map of {framing.at}{risk}"
    # One of the report's top places ({top: N}): named by the place it was printed at,
    # as the run that printed it recorded beside it; a print from before the record is
    # named as a saved framing is, below.
    if framing and framing.rank:
        place = _printed_place(_ranked_print(city, f"{name}.pdf"))
        if place:
            return f"Map of {place}{risk}"
    if name == "city":
        return f"Map of the opening view{risk}" if risk else "Crash map"
    if CORNER.fullmatch(f"{name}.pdf"):
        # A saved framing, not the current rank.
        return f"Map of intersection view {name.removeprefix('corner-')}{risk}"
    return f"Map: {re.sub(r'[-_]+', ' ', name).lower()}{risk}"


def _on_foot_count(foot: walking_corners.Walking) -> str:
    """How many pedestrian crashes, in words: "3,154 pedestrian crashes"."""
    return f"{foot.crashes or 0:,} pedestrian crash{'' if foot.crashes == 1 else 'es'}"


def _door(city: City, section: str) -> str:
    """Where a city's badge or small picture on the home page leads: the crash map
    itself for the crash map's, and that part of the city's page for the others, which
    have more than one map or a list to choose from."""
    if section == "crashes":
        return f"{city.id}/crash-map.html"
    if section == "on_foot":
        return f"{city.id}/{WALKING_MAP}"
    return f"{city.id}/index.html#{section}"


# The home page's search: its script (in this package) and the index the build writes.
SEARCH_SCRIPT = "search.js"
SEARCH_INDEX = "search.json"
# Where a crash map page keeps the street names it writes on the map
# (report/movement_map.html): one entry per label, the name first.
MAP_LABELS = re.compile(r"\bLABELS\s*=\s*")


COMPASS = ("north", "south", "east", "west")


def map_streets(text: str) -> list[str]:
    """The street names a crash map page writes on its streets, each once, in order;
    none when the page has no such table."""
    found = MAP_LABELS.search(text)
    if not found:
        return []
    try:
        labels, _ = json.JSONDecoder().raw_decode(text, found.end())
    except ValueError:
        return []
    names = {str(x[0]) for x in labels if isinstance(x, list) and x and x[0]}
    return sorted(names, key=str.casefold)


def map_name(name: str, names: list[str]) -> str | None:
    """The one of a crash map's street ``names`` that is the street ``name``: the same
    name, or the same after a compass word when only one is ("West El Camino Real" for
    "El Camino Real"). None when the map has no such name, or has the street in parts
    ("North" and "South"), where a link to one part would leave the other out."""
    want = name.casefold()
    if want in {n.casefold() for n in names}:
        return name
    parts = [n for n in names if n.casefold() in {f"{way} {want}" for way in COMPASS}]
    return parts[0] if len(parts) == 1 else None


def search_index(site: Site, out: Path) -> dict[str, list[Any]]:
    """What the home page's search looks through, from the site written to ``out``.

    ``cities``: name and page. ``places``: each destination of a route study (a school,
    say), its kind, its city and its map: its own map when the study has one for it,
    else the study's. ``streets``: for each city, its crash map, the street names
    written on that map and, for each name, the bike crashes recorded at the city's
    ranked corners on that street (``street_crashes``), which order names that match
    alike; the search opens the map with the name to find (``?find=``).
    ``counties``: each county with a hospital report page, its name and that page.
    ``corners``: each corner a city page lists (risky, then stand-out) that its crash map
    holds, its streets, its city and the map opened at it (#307).
    """
    cities, places, streets, ranked = [], [], [], []
    counties = [
        [county.name, f"county/{county.id}/index.html"]
        for county in site.counties.values()
        if county.hospital and any(c.county == county.id for c in site.cities)
    ]
    for city in site.cities:
        cities.append([city.name, f"{city.id}/index.html"])
        # Only the corners the city page lists, by their number and streets together,
        # as the page links them (SEARCH-02): risky first, each name once.
        odd = unusual(city)
        shown = {
            "risk": {(c["c"], c["n"]) for c in corners(city)},
            "unusual": set()
            if odd is None
            else {
                (i, ranking.label(row))
                for i, row in numbered(first_listed(odd))  # type: ignore[arg-type]
            },
        }
        held: set[str] = set()
        for view, listed in map_places(city).items():
            for (number, name), place in listed.items():
                if (number, name) in shown.get(view, set()) and name not in held:
                    held.add(name)
                    where = f"{city.id}/crash-map.html?view={view}&corner={place}"
                    # A risky corner still watched or cleared says what was changed, and when.
                    note = risky_change(city, number, name) if view == "risk" else ""
                    ranked.append([name, city.name, where] + ([note] if note else []))
        for study in route_studies(city):
            slug = _slug(str(study["study"]))
            # destination_maps keeps the export's order of the destinations it has
            # maps for: matched to them by id, as two may share a name.
            files = study.get("files", {}).get("destinations") or {}
            maps = destination_maps(study)
            mapped = [d["id"] for d in study.get("destinations", []) if d.get("id") in files]
            own = {id_: page for id_, (_, _, page) in zip(mapped, maps, strict=False)}
            for d in study.get("destinations", []):
                name = str(d.get("name") or d["id"])
                where = f"{city.id}/routes-{slug}/{own.get(d.get('id'), 'map.html')}"
                places.append([name, str(d.get("kind") or "destination"), city.name, where])
        page = out / city.id / "crash-map.html"
        names = map_streets(page.read_text()) if page.is_file() else []
        if names:
            counts = street_crashes(city)
            crashes = [counts.get(n.casefold(), 0) for n in names]
            streets.append([city.name, f"{city.id}/crash-map.html", names, crashes])
    return {
        "cities": cities,
        "counties": counties,
        "places": places,
        "corners": ranked,
        "streets": streets,
    }


def street_crashes(city: City) -> dict[str, int]:
    """Bike crashes recorded at the city's ranked corners, summed for each street that
    meets there, by its name in lower case; empty without a ranking.  A street with more
    crashes is listed first among names the search matches alike (site review 3: typed
    "Castro", Mountain View's Castro Street before a quiet Castro Avenue elsewhere)."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    if not path.is_file():
        return {}
    table = pd.read_csv(path, usecols=["streets", "observed_bike_crashes"])
    counts: dict[str, int] = {}
    for names, crashes in zip(table.streets, table.observed_bike_crashes, strict=True):
        if not isinstance(names, str) or pd.isna(crashes):
            continue
        for name in {n.strip().casefold() for n in names.split(" / ") if n.strip()}:
            counts[name] = counts.get(name, 0) + int(crashes)
    return counts


def _figure(number: str, label: str) -> str:
    """One of the home page's headline figures: the number, then what it counts."""
    return f'<div class="figure"><b>{number}</b><span>{label}</span></div>'


def _city_row(
    city: City, most: int = 0, foot: walking_corners.Walking | None = None, both: bool = False
) -> str:
    """A city's row in the home page's index: its name, its recorded bike crashes (with
    a bar beside them, its length the count's share of ``most``, the most of any city)
    and their years, then a link to each of its maps, or a dash where there is none,
    which says why on hover and to a screen reader. ``both``: the table has pedestrian
    crashes too, this city's being ``foot`` (None: no walking map)."""
    look = glance(city)
    years = f"{look.years[0]}–{look.years[1]}" if look.years else ""
    ranked = (city.folder / "ranking" / "intersection_ranking.csv").exists()

    def door(label: str, section: str) -> str:
        return f'<a href="{_door(city, section)}" title="{_hint(section, city)}">{label}</a>'

    def none(words: str) -> str:
        return (
            f'<span class="sub none" title="{words}"><span aria-hidden="true">–</span>'
            f'<span class="vh">{words}</span></span>'
        )

    bar = (
        f'<span class="bar" style="width:{max(BAR_EM * look.cyclist / most, 0.15):.2f}em"'
        ' aria-hidden="true"></span>'
        if most and look.years
        else ""
    )
    if both:
        walked = (
            f"{foot.crashes:,}{missing_mark(city)}"
            if foot and foot.crashes is not None
            else none("No walking map yet")
        )
        maps = " · ".join(
            [door("Biking", "crashes"), *([door("Walking", "on_foot")] if foot else [])]
        )
        listed = "model" if unusual(city) is None else "unusual"
        named = [door("Biking", listed)] if ranked else []
        named += [door("Walking", "walking")] if foot and foot.ranked else []
        lists = " · ".join(named) or none("Intersections not yet ranked")
    else:
        maps = door("Map", "crashes")
        lists = door("Intersections", "model") if ranked else none("Intersections not yet ranked")
    cells = [
        f'<th scope="row"><a href="{city.id}/index.html">{e(city.name)}</a></th>',
        f'<td class="n">{look.cyclist:,}{bar}{missing_mark(city)}</td>'
        if look.years
        else '<td class="n"></td>',
        *([f'<td class="n">{walked}</td>'] if both else []),
        f'<td class="sub">{years}</td>',
        f"<td>{maps}</td>",
        f"<td>{lists}</td>",
        f"<td>{door('Routes', 'routes') if city.routes else none('No routes yet')}</td>",
    ]
    return f"<tr>{''.join(cells)}</tr>"


def _county_group(name: str, rows: Sequence[str], columns: int = 6) -> str:
    """A county's rows in the home page's index: its own row group, headed by its name and
    how many of its cities are listed (the count left off on a phone, where the heading is
    a small label), then a row for each of its cities. Its hospital figures are in the
    section after the index, as they count the county's residents and not its cities."""
    many = f"{len(rows)} {'city' if len(rows) == 1 else 'cities'}"
    head = (
        f'<tr class="county"><th colspan="{columns}" scope="rowgroup"><h3>{e(name)}'
        f' <span class="sub count">· {many}</span></h3></th></tr>'
    )
    return f"<tbody>{head}{''.join(rows)}</tbody>"


def _cities_intro(shown: Sequence[City], both: bool = False) -> str:
    """What the home page's index of cities holds, counted at build time: how many cities,
    and which of them have ranked intersections and walking and cycling routes. ``both``: some
    have a walking map too."""
    n = len(shown)
    ranked = sum((c.folder / "ranking" / "intersection_ranking.csv").exists() for c in shown)
    routed = sum(bool(c.routes) for c in shown)

    def some(k: int, what: str) -> str:
        if k == n:
            return what
        return f"for {k} {'city' if k == 1 else 'cities'}, {what}"

    parts = ["its crash maps" if both else "its crash map"]
    if ranked:
        parts.append(some(ranked, "intersections to look at" if both else "risky intersections"))
    if routed:
        parts.append(some(routed, "walking and cycling routes"))
    # "and, for 11 cities, walking and cycling routes": the comma closes the aside.
    last = ("and, " if parts[-1].startswith("for ") else "and ") + parts[-1]
    joined = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " " + last
    lead = f"{n} {'city' if n == 1 else 'cities'}, grouped by county." if n else ""
    kinds = "Bike and pedestrian" if both else "Bike"
    counted = f" {IN_BOTH[0].upper()}{IN_BOTH[1:]}." if both else ""
    return f"{lead} {kinds} injury crashes police recorded in each city, with {joined}.{counted}"


def _hospital_section(counties: Sequence[County]) -> str:
    """The home page's way to the hospital and police figures, after the index of cities: what they
    are, why they are by county and not by city, and a link for the state, then for each
    county listed that has a report. ``id="hospital"``, where links to #hospital lead."""
    pills = [("California", "state/index.html")] + [
        (k.name, f"county/{k.id}/index.html") for k in counties if k.hospital
    ]
    links = "".join(f'<li><a class="pill" href="{href}">{e(name)}</a></li>' for name, href in pills)
    return (
        '<section class="hospital" aria-labelledby="hospital">'
        f'<h2 id="hospital">{_icon("hospital", 22)}Walking and biking injuries by county</h2>'
        "<p>How many people are hurt walking and biking, from hospital and police records."
        " Hospital figures are by county and statewide, not by city. Most count people by"
        " where they live. Police figures count people by where the crash happened.</p>"
        f'<ul class="pills">{links}</ul></section>'
    )


# The home page's four common tasks (#306), in the guide's words: its section, the
# task, and what it is for.
HOME_TASKS = (
    (
        "check-a-street-or-intersection",
        "Check a street or intersection",
        "See every crash police recorded there, and how each happened.",
    ),
    (
        "find-intersections-to-investigate",
        "Find intersections to investigate",
        "The intersections with more crashes than similar ones, and those the crash model"
        " ranks highest.",
    ),
    (
        "look-at-routes-to-a-school",
        "Look at walking and cycling routes",
        "Where people would walk or cycle to a school or a station, and where those routes"
        " meet traffic.",
    ),
    (
        "find-walking-and-biking-injury-figures",
        "Find walking and biking injury figures",
        "How many people are hurt walking and biking, from hospital and police records, by"
        " county and statewide.",
    ),
)


# Each task's picture on the home page (24 by 24, drawn in lines): a road, a crossing, a
# route between two places, and a first-aid cross.
TASK_ICONS = {
    "check-a-street-or-intersection": '<path d="M9 3 5 21M15 3l4 18M12 5v2M12 11v2M12 17v2"/>',
    "find-intersections-to-investigate": '<path d="M12 3v18M3 12h18"/><circle cx="12" cy="12" r="4"/>',
    "look-at-routes-to-a-school": '<circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="6" r="2.5"/>'
    '<path d="M8.5 18H15a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h6.5"/>',
    "find-walking-and-biking-injury-figures": '<rect x="4" y="4" width="16" height="16" rx="3"/>'
    '<path d="M12 8v8M8 12h8"/>',
}


def _task(
    section: str, figure: str, says: str, to: str, label: str, walk: str = "", walks: str = ""
) -> dict[str, str]:
    """One of a city's four answers on the home page: its figure (may be empty), what the
    figure is, where it leads (``to`` empty: nowhere), and the same for walking (``walk``,
    under the words ``walks``)."""
    out = {"s": section, "n": figure, "t": says, "h": to, "a": label}
    return out | {"h2": walk, "a2": walks} if walk else out


def _answers(
    site: Site, city: City, foot: walking_corners.Walking | None = None
) -> list[dict[str, str]]:
    """What the home page says of a city once it is picked, one for each of ``HOME_TASKS``.
    ``foot``: its pedestrian crashes, where it has a walking map (``on_foot``)."""
    look, county = glance(city), site.counties[city.county]
    crashes, listed, routes, hospital = (section for section, *_ in HOME_TASKS)
    over = f"{look.years[0]}–{look.years[1]}" if look.years else ""
    missing = f" ({MISSING})" if reporting_caution(city) else ""
    walked = f" and {_on_foot_count(foot)}" if foot and foot.crashes is not None else ""
    out = [
        _task(
            crashes,
            f"{look.cyclist:,}" if look.years else "",
            f"bike crash{'' if look.cyclist == 1 else 'es'}{walked} recorded by police,"
            f" {over}{missing}"
            if look.years
            else "Every bike crash police recorded, on a map",
            _door(city, "crashes"),
            "Open the biking map" if foot else "Open the crash map",
            _door(city, "on_foot") if foot else "",
            "Open the walking map",
        )
    ]
    ranked = bool(corners(city))
    odd = unusual(city) if ranked else None
    listing = _door(city, "walking") if foot and foot.ranked else ""
    on_foot_list = sum(not c.few for c in foot.corners) if foot and foot.ranked else 0
    if odd is None:
        says = "The intersections the crash model ranks highest" if ranked else ""
        # The walking list does not wait for the biking one.
        if listing:
            says += (
                f"{' for biking, and' if ranked else ''} {on_foot_list:,}"
                f" intersection{'' if on_foot_list == 1 else 's'} for walking with stronger"
                " evidence of more crashes than similar ones"
            )
        out.append(
            _task(
                listed,
                "",
                says,
                _door(city, "model"),
                "See the risky intersections",
                listing,
                "See the walking list",
            )
            if ranked
            else _task(listed, "", says.strip(), listing, "See the walking list")
            if listing
            else _task(listed, "", f"No list of intersections for {city.name} yet", "", "")
        )
    else:
        few = int(odd.weak.sum()) if len(odd) else 0
        strong = len(odd) - few
        many = f"intersection{'' if strong == 1 else 's'}"
        if foot and foot.ranked:
            many += f" for biking and {on_foot_list:,} for walking"
        elif foot:
            many += " for biking"
        says = f"{many} with stronger evidence of more crashes than similar ones"
        if few:
            says += (
                f". {'For biking, ' if foot else ''}{few:,} more on only {few_crashes.FEW} crashes"
            )
        if foot and not foot.ranked:
            says += ". Too few pedestrian crashes for a walking list"
        out.append(
            _task(
                listed,
                f"{strong:,}",
                says,
                _door(city, "unusual"),
                "See the biking list" if listing else "See the intersections",
                listing,
                "See the walking list",
            )
        )
    kinds = _study_kinds(route_studies(city))
    if kinds:
        to = " and ".join(
            {"schools": "to school", "stations": "to stations"}.get(k, "around town") for k in kinds
        )
        out.append(
            _task(
                routes,
                "",
                f"Likely walking and cycling routes {to}",
                _door(city, "routes"),
                "See the routes",
            )
        )
    else:
        out.append(_task(routes, "", f"No route study for {city.name} yet", "", ""))
    where = (
        (f"county/{county.id}/index.html", county.name)
        if county.hospital
        else ("state/index.html", "California")
    )
    out.append(
        _task(
            hospital,
            "",
            "Walking and biking injuries across the county, not a city total",
            where[0],
            f"See {where[1]}",
        )
    )
    return out


def _finding(shown: Sequence[City], also: bool = False) -> str:
    """One real finding, as an example of what the site holds: of the intersections first
    on each city's stand-out list, the one with the most crashes, where the record is
    hard to explain by chance (``ranking.UNLIKELY_CHANCE``) and no police reports appear to be missing. Worked out at each build. ``also``: a walking one is beside it
    (``_walking_finding``), so it says it is about biking."""
    best: tuple[int, City, int, pd.Series] | None = None
    for city in shown:
        odd = unusual(city) if corners(city) else None
        if odd is None or odd.empty or reporting_caution(city):
            continue
        number, row = numbered(odd.head(1))[0]
        seen = int(row.observed_bike_crashes)
        sure = not row.weak and float(row.chance_above_background) >= ranking.VERY_LIKELY
        if sure and (best is None or seen > best[0]):
            best = (seen, city, number, row)
    if best is None:
        return ""
    seen, city, number, row = best
    name, years = ranking.label(row), ranked_years(city)
    to = corner_pages.href(city, "unusual", number, name)
    place = f"{city.id}/{to}" if to else _door(city, "unusual")
    over = f" in {years[0]}–{years[1]}" if years else ""
    return (
        f'<p class="example"><b>{"Biking, for" if also else "For"} example:</b> police recorded'
        f" {seen:,} bike crashes at {e(name)} in {e(city.name)}{over}. A similar intersection"
        f" would have {e(ranking.typical(row))}."
        f' <a href="{e(place)}">See what happened there</a></p>'
    )


def _walking_finding(
    site: Site, shown: Sequence[City], feet: Mapping[str, walking_corners.Walking | None]
) -> str:
    """The walking example beside ``_finding``'s, chosen the same way from the first
    intersection on each city's walking list; one with a street change on record is
    passed over, since its count spans the change."""
    best: tuple[City, walking_corners.Walking, Corner] | None = None
    for city in shown:
        held = feet.get(city.id)
        if held is None or not held.years or not held.corners or reporting_caution(city):
            continue
        top = held.corners[0]
        sure = top.beyond_chance and not top.few and not top.changed
        if sure and (best is None or top.crashes > best[2].crashes):
            best = (city, held, top)
    if best is None:
        return ""
    city, held, top = best
    assert held.years is not None
    to = corner_pages.href_at(
        corner_pages.by_place(city, site, held), top.name, top.lat, top.lon
    ) or _walking_address(top)
    return (
        '<p class="example"><b>Walking, for example:</b> police recorded'
        f" {top.crashes:,} pedestrian crashes at {e(top.name)} in {e(city.name)} in"
        f" {held.years[0]}–{held.years[1]}. Similar intersections average {e(top.usual)}."
        f' <a href="{e(f"{city.id}/{to}")}">See what happened there</a></p>'
    )


# "Use my location", beside each menu of cities: shown by pick.js where the browser can
# answer, with a line under it for what came of it.
LOCATE = (
    '<button type="button" class="locate" hidden><svg width="18" height="18" viewBox="0 0 24 24"'
    ' fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="6"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/></svg>'
    "<span>Use my location</span></button>"
)
LOCATED = '<p class="sub located" role="status"></p>'


def _city_options(shown: Sequence[City]) -> str:
    """The choices of the home page's two menus of cities, the same in both."""
    return '<option value="">Choose a city</option>' + "".join(
        f'<option value="{c.id}/index.html" data-city="{c.id}">{e(c.name)}</option>'
        for c in sorted(shown, key=lambda c: c.name)
    )


def _city_menu(shown: Sequence[City]) -> str:
    """The home page's menu of cities under its search: the short way to a city's own page
    (Geoff, 2026-12-23). With no script its button leads to the table of cities."""
    if not shown:
        return ""
    return (
        '<form class="pick" action="#cities"><label for="pick-city">Or pick a city</label>'
        f'<select id="pick-city">{_city_options(shown)}</select>'
        f'<button type="submit">See city overview</button><div>{LOCATE}</div></form>{LOCATED}'
    )


# California's outline, roughly, as ``[lat, lon, lat, lon, ...]``: the two straight lines on
# the north and east, the Colorado River, the border with Mexico, and a line out at sea past
# the islands. pick.js allows it 5 miles, so it only tells who is clearly out of the state.
CALIFORNIA = (
    *(42.0, -124.4, 42.0, -120.0, 39.0, -120.0, 35.0, -114.63, 34.87, -114.63, 34.71, -114.49),
    *(34.45, -114.38, 34.29, -114.14, 34.17, -114.25, 34.08, -114.43, 33.93, -114.53),
    *(33.6, -114.53, 33.41, -114.72, 33.03, -114.68, 33.03, -114.47, 32.72, -114.72),
    *(32.53, -117.13, 32.53, -118.6, 33.2, -119.7, 33.9, -120.6, 34.6, -120.8, 35.6, -121.4),
    *(36.6, -122.1, 37.5, -122.7, 37.7, -123.1, 38.9, -123.9, 40.4, -124.5, 42.0, -124.4),
)


def city_lines(shown: Sequence[City]) -> dict[str, Any]:
    """For pick.js to find which city a visitor is in: each city's line as its crash map draws
    it, to 4 decimals (about 10 m), and the state's. The browser asks for the file only on a
    press."""
    lines = {}
    for city in shown:
        page = found(city, "crash-map.html")
        rings = route_popups.city_rings(page.read_text()) if page else []
        if rings:
            lines[city.id] = [[round(v, 4) for v in ring] for ring in rings]
    return {"cities": lines, "state": CALIFORNIA}


def _home_tasks(
    site: Site,
    shown: Sequence[City],
    counties: Sequence[County],
    feet: Mapping[str, walking_corners.Walking | None],
) -> str:
    """The home page's four common tasks under a second menu of cities (Geoff, 2026-12-23).
    A city picked, in either menu, fills each task with its figure and its link (pick.js).
    With no script there is no second menu, and each task links to where every city has it."""
    if not shown:
        return ""
    hospital = any(k.hospital for k in counties)
    held = json.dumps({c.id: _answers(site, c, feet.get(c.id)) for c in shown}).replace(
        "</", "<\\/"
    )
    cards = []
    for section, title, what in HOME_TASKS:
        at_hospital = section == HOME_TASKS[3][0]
        if at_hospital and not hospital and not site.state_reports:
            continue
        # The table of cities is the same for three tasks, so once a city can be picked
        # here, the script drops those links: they lead to no task (Geoff, 2026-12-23).
        go = (
            '<p class="go"><a href="#hospital">All counties</a></p>'
            if at_hospital
            else '<p class="go"><a href="#cities" data-plain>All cities</a></p>'
        )
        how = (
            f'<p class="sub"><a href="{GUIDE_PAGE}#{section}">How, step by step</a></p>'
            if _in_guide(site, section)
            else ""
        )
        cards.append(
            f'<section class="task" data-task="{section}">'
            '<div class="task-ic"><svg width="22" height="22" viewBox="0 0 24 24" fill="none"'
            ' stroke="currentColor" stroke-width="2" stroke-linecap="round"'
            f' stroke-linejoin="round" aria-hidden="true">{TASK_ICONS[section]}</svg></div>'
            f'<h3>{e(title)}</h3><p class="answer"><b></b> <span>{e(what)}</span></p>'
            f'{go}<p class="go" data-second hidden><a href="#cities"></a></p>{how}</section>'
        )
    also = (
        '<p class="also">Or compare <a href="region/index.html">cities side by side</a></p>'
        if len(shown) > 1
        else ""
    )
    walking = _walking_finding(site, shown, feet)
    biking = _finding(shown, bool(walking))
    examples = f'<div class="examples">{biking}{walking}</div>' if walking else biking
    return (
        '<h2 id="tasks">What you can find here</h2>'
        '<div class="pick" id="task-pick" hidden>'
        '<label for="task-city">Pick a city to see its figures and links</label>'
        f'<select id="task-city">{_city_options(shown)}</select>{LOCATE}'
        f'<a class="overview" href="#cities" hidden></a></div>{LOCATED}'
        f'<div class="tasks">{"".join(cards)}</div>{examples}{also}'
        f'<script type="application/json" id="city-answers">{held}</script>'
        f'<script src="{PICK_SCRIPT}" defer></script>'
    )


def _ends(shown: Sequence[City]) -> list[int]:
    """The years the cities' crash records end in, earliest first, each once."""
    return sorted({span[1] for span in (glance(c).years for c in shown) if span})


def _in_brief(shown: Sequence[City]) -> str:
    """The home page's fine print under its figures, one line: how far the records run,
    and that most hospital figures count residents. The table's note says it in full."""
    ends = _ends(shown)
    if not ends:
        return ""
    if len(ends) == 1:
        run = f"Records run to {ends[0]}"
    elif len(ends) == 2:
        run = f"Records run to {ends[0]} or {ends[1]} by city"
    else:
        run = f"Records run to between {ends[0]} and {ends[-1]} by city"
    return (
        f'<p class="sub coverage">{run}; most hospital figures count each county\'s residents.'
        ' <a href="#cities">More</a></p>'
    )


def _coverage(shown: Sequence[City], walked: int = 0) -> str:
    """What the home page's headline total covers (#306): police records of crashes in
    the cities listed, whose latest year differs from city to city; most hospital figures
    count a county's residents instead. Said in full above the table of cities.
    ``walked``: how many have pedestrian counts, too; with only some, there is no total."""
    ends = _ends(shown)
    if not ends:
        return ""
    every = walked == len(shown)
    some = (
        f" {walked} of the {len(shown)} cities also {'has' if walked == 1 else 'have'} a count of"
        " pedestrian crashes, so there is no total of those."
        if walked and not every
        else ""
    )
    last = (
        f" The latest records are from {ends[0]}."
        if len(ends) == 1
        else f" The latest records differ by city, from {ends[0]} to {ends[-1]}, and"
        " each city's years are given with it."
    )
    return (
        f" The crash {'totals count bike and pedestrian' if every else 'total counts bike'}"
        " injury crashes police recorded"
        f" at places in the cities listed.{some}{last} Most hospital figures count each"
        " county's residents, wherever they were hurt. The county pages also count people"
        " treated at the county's hospitals, wherever they live."
    )


# The longest bar beside a city's crashes in the home page's table, in em: the city with
# the most crashes.
BAR_EM = 5.0
# The home page's map and the rest of its script, and the map library the site copies
# beside it (from report/vendor, the crash map's own copy).
HOME_SCRIPT = "home.js"
CITY_SCRIPT = "city.js"
# Its two menus of cities, and the city lines "Use my location" asks for.
PICK_SCRIPT = "pick.js"
CITY_LINES = "city-lines.json"
LEAFLET = ("leaflet.js", "leaflet.css", "LEAFLET_LICENSE")
SEARCH_ICON = (
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"'
    ' stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5"'
    ' r="6.5"/><path d="m15.5 15.5 5 5"/></svg>'
)


def city_point(city: City) -> tuple[float, float] | None:
    """Where the city's dot goes on the home page's map: the middle (median latitude
    and longitude) of the crashes its crash map marks as in the city. None when the map
    holds no crash it can place."""
    page = found(city, "crash-map.html")
    rows = _map_rows(page.read_text()) if page else None
    placed = [
        (float(row["lat"]), float(row["lon"]))
        for row in rows or []
        if row.get("la") and on_earth(row.get("lat")) and on_earth(row.get("lon"))
    ]
    if not placed:
        return None
    return (
        round(statistics.median(p[0] for p in placed), 4),
        round(statistics.median(p[1] for p in placed), 4),
    )


def _bay_map(shown: Sequence[City], feet: Mapping[str, walking_corners.Walking | None]) -> str:
    """The home page's map: a dot for each city with crash records, sized by its crashes
    (bike and pedestrian ones together, ``t``, where every city on it has both; one between
    a cyclist and a person walking is in both, which the note under the map says), that
    opens the city's page (home.js draws it). "" when no city can be placed."""
    dots: list[dict[str, Any]] = []
    for city in shown:
        look, point = glance(city), city_point(city)
        if point and look.years:
            dot = {
                "name": city.name,
                "n": look.cyclist,
                "ll": point,
                "href": f"{city.id}/index.html",
            }
            foot = feet.get(city.id)
            if foot and foot.crashes is not None:
                dot["w"] = foot.crashes
            dots.append(dot)
    if not dots:
        return ""
    if all("w" in dot for dot in dots):
        dots = [dot | {"t": dot["n"] + dot["w"]} for dot in dots]
    data = json.dumps(dots).replace("</", "<\\/")
    return (
        '<link rel="stylesheet" href="leaflet/leaflet.css">'
        '<div id="bay" class="bay-map" role="region" aria-label="Map of the cities"></div>'
        f'<script type="application/json" id="bay-dots">{data}</script>'
        '<script src="leaflet/leaflet.js" defer></script>'
    )


# A slide deck's slides, and the first picture on its cover (``site/deck.py``).
SLIDE = re.compile(r'<section class="slide[ "]')
COVER_PICTURE = re.compile(r'<img src="([^"]+)"')


def deck_shape(html: str) -> tuple[int, str]:
    """How many slides a deck page holds, and the address of the first picture on its
    cover slide as the deck gives it ("" where the cover has none)."""
    slides = [m.start() for m in SLIDE.finditer(html)]
    if not slides:
        return 0, ""
    cover = html[slides[0] : slides[1] if len(slides) > 1 else len(html)]
    found = COVER_PICTURE.search(cover)
    return len(slides), found.group(1) if found else ""


def deck_card(href: str, title: str, says: str, picture: str = "") -> str:
    """A slide deck offered as a card with a small picture of its cover: on a city's page
    ahead of its lists, on the home page beside its figures. The whole card is the link."""
    cover = (
        f'<span class="cover"><img src="{e(picture)}" alt="" loading="lazy"></span>'
        if picture
        else '<span class="cover"></span>'
    )
    return (
        f'<a class="deck-card" href="{e(href)}">{cover}<span class="words">'
        f'<b>{e(title)}</b><span class="says">{e(says)}</span>'
        '<span class="go">View slides <span aria-hidden="true">→</span></span></span></a>'
    )


# The kinds of street a search example leaves off a name: "Shattuck and Ashby" finds the
# corner of Shattuck Avenue and Ashby Avenue.
STREET_KINDS = frozenset(
    "street avenue boulevard road way drive lane place court parkway expressway".split()
)


def _example(shown: Sequence[City]) -> str:
    """What the search box suggests: the city with the most crashes, and a ranked corner
    where just two streets meet, as a person would type it: the shortest such of the
    first city, most crashes first, that has one, so that it fits the box."""
    if not shown:
        return ""
    cities = sorted(shown, key=lambda c: -glance(c).cyclist)
    for city in cities:
        pairs = []
        for corner in corners(city):
            streets = str(corner["n"]).split(" / ")
            if len(streets) == 2:
                short = [
                    " ".join(w for w in s.split() if w.casefold() not in STREET_KINDS) or s
                    for s in streets
                ]
                pairs.append(f"{short[0]} and {short[1]}")
        if pairs:
            return f"Try {cities[0].name}, or {min(pairs, key=len)}"
    return f"Try {cities[0].name}"


def home_page(site: Site, slides: int = 0, cover: str = "") -> str:
    """The home page: what the site is, a search, three figures, then every city in one
    table, grouped by county, then the hospital figures, by county and statewide.
    ``slides``: how many slides the site's own deck has (none: no card for it), and
    ``cover`` the address of the picture on its cover, from the site's root."""
    shown = [c for c in site.cities if any(c.county == k for k in site.counties)]
    # Their pedestrian crashes, from the walking maps, as the cities' own pages count them.
    feet = {c.id: on_foot(c) for c in shown}
    walked = [f.crashes for f in feet.values() if f is not None and f.crashes is not None]
    both = bool(walked)
    looks = [glance(c) for c in site.cities]
    total = sum(look.cyclist for look in looks if look.years)
    first = min((look.years[0] for look in looks if look.years), default=None)
    counties = [k for k in site.counties.values() if any(c.county == k.id for c in shown)]
    hero = [f"<h1>{e(site.title)}</h1>", f'<p class="lead">{e(site.intro)}</p>']
    if site.guide:
        hero.append(
            f'<p class="how sub">Start with <a href="{GUIDE_PAGE}">How to use this site</a>,'
            " which goes through what each page shows and how to get from a school or a"
            " street you care about to the places worth a closer look.</p>"
        )
    example = _example(shown)
    hero.append(
        '<form class="find" role="search" action="#">'
        '<label for="find">Find a city, county, school, street or intersection</label>'
        f'<div class="box">{SEARCH_ICON}'
        '<input id="find" type="search" autocomplete="off" spellcheck="false"'
        + (f' placeholder="{e(example)}"' if example else "")
        + ' aria-controls="found" aria-describedby="findsay"></div>'
        '<p id="findsay" class="sub" aria-live="polite"></p><ul id="found"></ul></form>'
        f'<script src="{SEARCH_SCRIPT}" defer></script>'
    )
    hero.append(_city_menu(shown))
    if site.experimental:
        # Said by the menu, where someone from elsewhere finds their city isn't listed
        # (Geoff, 2026-12-31). It offers maps only once one of them can be opened.
        ready = any(m.get("link") for m in experimental.read(site.experimental)["maps"])
        hero.append(
            '<p id="experimental" class="sub">This site covers the San Francisco Bay Area for now.'
            f' We’re also exploring other places: <a href="{experimental.PAGE}">see'
            f" {'our experimental maps' if ready else 'where, and how you can help'}</a>.</p>"
        )
    # What the site is, its search and its menu of cities on the left; at a desktop width the
    # map of the cities and the figures sit beside them rather than under them (#315).
    bay = _bay_map(shown, feet)
    hero = [
        '<div class="opening"><div class="intro">' + "".join(hero) + "</div>"
        '<div class="at-a-glance">'
        # The site's own slide deck (``deck.site_page``), for a newcomer or for showing
        # the site to someone: ahead of the map on a phone, under the figures on a wider
        # screen (``style.css``).
        + (
            deck_card(
                "deck/index.html",
                f"New here? Take a quick tour in {slides} slides",
                f"How the site's {'walking and biking maps' if both else 'maps'} and tools work,"
                " with examples from its cities.",
                cover,
            )
            if slides
            else ""
        )
        + bay
        + '<div class="figures">'
        + _figure(f"{len(shown):,}", "cities" if len(shown) != 1 else "city")
        + (
            ""
            if both
            else _figure(f"{len(counties):,}", "counties" if len(counties) != 1 else "county")
        )
        + _figure(
            f"{total:,}",
            f"bike crashes{'' if both else ' recorded'}{f' since {first}' if first else ''}",
        )
        # A total of some of the cities would be taken for all of them.
        + (
            _figure(f"{sum(walked):,}", f"pedestrian crashes{f' since {first}' if first else ''}")
            if both and len(walked) == len(shown)
            else ""
        )
        + "</div>"
        + (
            '<p class="sub dotnote">Each dot is a city, sized by its bike'
            + (f" and pedestrian crashes together ({IN_BOTH})" if '"t": ' in bay else " crashes")
            + ". Pick one to open it.</p>"
            if bay
            else ""
        )
        + _in_brief(shown)
        + "</div></div>"
    ]
    hero.append(_home_tasks(site, shown, counties, feet))
    most = max((glance(c).cyclist for c in shown), default=0)
    groups = [
        _county_group(
            county.name,
            [_city_row(c, most, feet[c.id], both) for c in shown if c.county == county.id],
            7 if both else 6,
        )
        for county in counties
    ]
    # What the crash counts cover, in full (the line under the figures links here).
    note = _coverage(shown, len(walked)).strip()
    index = (
        '<div class="cities-head"><h2 id="cities">Cities</h2>'
        '<a class="to-hospital wide-only" href="#hospital">Injury figures by county'
        ' <span aria-hidden="true">↓</span></a></div>'
        f'<p class="sub">{_cities_intro(shown, both)}</p>'
        '<p class="to-hospital phone-only"><a href="#hospital">Looking for injury figures?'
        " They’re by county, below.</a></p>"
        f'<div class="wide"><table class="index{" both" if both else ""}"><thead><tr>'
        '<th scope="col">City</th>'
        '<th scope="col" class="n">Bike crashes</th>'
        + ('<th scope="col" class="n">Pedestrian crashes</th>' if both else "")
        + '<th scope="col">Years</th>'
        f'<th scope="col">Crash map{"s" if both else ""}</th>'
        f'<th scope="col">{"Intersections" if both else "Risky intersections"}</th>'
        '<th scope="col">Walking and cycling routes</th></tr></thead>'
        f"{''.join(groups)}</table></div>"
        + (f'<p class="sub coverage-note">{note}</p>' if note else "")
        + (
            "<p>To compare the cities' top intersections, see"
            f' <a href="region/index.html">{REGION_TITLE.lower()}</a>.</p>'
            if len(shown) > 1
            else ""
        )
        + _request_city(site.contact)
        + _hospital_section(counties)
    )
    # Why the site picks the places it does, and why to trust it (``methods/approach.md``).
    why = _how_link(site, "approach", "How we pick places, and why", "")
    why = f" {why}." if why else ""
    about = (
        '<h2 id="about">About</h2><p>Made from public records. The code is open:'
        f' <a href="{CODE}">crash maps, the crash model and the hospital reports</a>, and'
        f' <a href="{ROUTES_CODE}">walking and cycling routes</a>.'
        f"{why}"
        ' <a href="methods/index.html">How it is all made</a>.'
        ' <a href="credits/index.html">Credits</a>.</p>'
    )
    body = (
        f'<section class="hero">{"".join(hero)}</section>{index}{about}'
        f'<script src="{HOME_SCRIPT}" defer></script>'
    )
    return shell(site, site.title, body, depth=0, home=True)


def missing_page(site: Site) -> str:
    """The page a host shows for an address the site lacks.

    It is served at the address asked for, at any depth, so ``<base>`` starts
    its links from the site's root rather than from that address.
    """
    body = (
        "<h1>Page not found</h1>"
        "<p>Nothing is at this address. A map or report may have moved when the site was"
        ' rebuilt. Start again from the <a href="index.html">list of cities</a>.</p>'
    )
    text = shell(site, "Page not found", body, 0, [("Page not found", None)])
    # Under the root base "#main" would mean the home page, not this one: the error
    # page's skip link moves the focus to its content itself and stays on the page (#316).
    return text.replace("<head>", "<head>" + ROOT_BASE, 1).replace(SKIP, SKIP_HERE, 1)


def _injuries(place: str) -> str:
    """The title for a place's hospital figures, county or state alike."""
    return f"Bike injuries treated in hospital, {place}"


def _county_title(county: County) -> str:
    """The title of a county's hospital page: what its report covers, bike injuries alone or
    walking and biking (``hospital.combined``)."""
    if county.hospital and _title(county.hospital).startswith(f"{combined.TITLE}: "):
        return f"{combined.TITLE}, {county.name}"
    return _injuries(county.name)


def _state_title(site: Site) -> str:
    """The title of the state's hospital pages, as ``_county_title``."""
    if any(_title(p).startswith(f"{combined.TITLE}: ") for p in site.state_reports):
        return f"{combined.TITLE}, California"
    return _injuries("California")


# How many of each city's corners the regional page lists in each column.
REGION_TOP = 3
REGION_TITLE = "Cities side by side"


def _definition(text: str) -> str:
    """A ranking's one-line definition (``ranking.RISKY_DEF``), its name in bold."""
    name, _, rest = text.partition(": ")
    return f'<p class="def"><b>{e(name, quote=False)}:</b> {e(rest, quote=False)}</p>'


def region_page(site: Site) -> str:
    """Each city's top risky intersections and stand-out corners side by side (#228),
    for a reader comparing places across the region. The crash model is fitted city by
    city, so its figures are not put in one order: each city keeps its own list, and a
    corner the city's crash map holds opens there (``map_places``, as on the city page)."""

    def column(city: City, view: str, rows: list[tuple[int, str, str]]) -> str:
        if not rows:
            return '<p class="sub">None listed.</p>'
        places = map_places(city)[view]
        items = []
        for number, name, said in rows:
            place = places.get((number, name))
            note = line_note(site, city, view, number, name) + road_note(city, view, number, name)
            if view == "risk":
                note += _risky_change_html(city, number, name)
            # A corner on too few crashes kept for its school routes says so, as on every
            # other page.
            if said:
                note += f'<span class="sub">{e(said)}</span>'
            # Numbered as the crash map numbers it (``listed``).
            items.append(
                f'<li value="{number}"><a href="../{city.id}/crash-map.html?view={view}'
                f'&amp;corner={place}">{e(name)}</a>{note}</li>'
                if place is not None
                else f'<li value="{number}">{e(name)}{note}</li>'
            )
        return "<ol>" + "".join(items) + "</ol>"

    cards = []
    blended: list[str] = []  # cities whose risky list is the hand-built blend's order
    listed = [c for c in site.cities if any(c.county == k for k in site.counties)]
    for city in sorted(listed, key=lambda c: c.name):
        risky = [(c["c"], c["n"], "") for c in corners(city, REGION_TOP)]
        odd = unusual(city)
        stand = (
            [
                (number, ranking.label(row), ranking.chance(row) if ranking._weak(row) else "")
                for number, row in numbered(first_listed(odd, REGION_TOP))  # type: ignore[arg-type]
            ]
            if odd is not None
            else []
        )
        if not risky and not stand:
            continue
        if risky and not estimated(city):
            blended.append(city.name)
        cards.append(
            f'<section class="region-city"><h2><a href="../{city.id}/index.html">{e(city.name)}</a>'
            f'{missing_mark(city)}</h2><div class="region-cols"><div><h3>Risky intersections</h3>'
            f"{column(city, 'risk', risky)}</div><div><h3>{e(ranking.UNUSUAL)}</h3>"
            f"{column(city, 'unusual', stand)}</div></div></section>"
        )
    body = (
        f"<h1>{REGION_TITLE}</h1>"
        f'<p class="lead">Each city\'s top {REGION_TOP} risky intersections, and its top'
        f" {REGION_TOP} with more crashes than similar intersections, side by side. Each list"
        " is the city's own, as its page has it, so the page does not rank one city's"
        " intersections against another's. Places worth a closer look, not verdicts."
        '<span class="screen"> A linked name opens the intersection on its city\'s crash'
        " map.</span></p>"
        + _definition(ranking.RISKY_DEF)
        + _definition(ranking.STANDOUT_DEF)
        + (
            f'<p class="sub">In {e(_sentence(blended), quote=False)}, the crash model could not be'
            " fitted, so the risky intersections are put in order by a hand-built blend of"
            " their crash records. That gives an order, not an estimate.</p>"
            if blended
            else ""
        )
        + "".join(cards)
        + f'<p class="credit">{e(CRASH_CREDIT)} {e(OSM_CREDIT)}</p>'
    )
    return shell(site, REGION_TITLE, body, depth=1, trail=[(REGION_TITLE, None)])


def state_page(site: Site) -> str:
    items = "".join(
        f'<li><a href="{p.name}.html">{e(_title(p))}</a> (<a href="{p.name}.pdf">PDF</a>)</li>'
        for p in site.state_reports
    )
    title = _state_title(site)
    what = (
        "Bike injuries" if title == _injuries("California") else "People hurt walking and biking,"
    )
    body = (
        f"<h1>{e(title)}</h1><p>{what} treated in emergency"
        " departments and admitted"
        f" to hospital, statewide.</p>{_headline(site.state_reports)}<ul>{items}</ul>"
    )
    counties = [k for k in site.counties.values() if k.hospital]
    if counties:
        body += (
            "<h2>By county</h2><ul>"
            + "".join(
                f'<li><a href="../county/{k.id}/index.html">{e(_county_title(k))}</a></li>'
                for k in sorted(counties, key=lambda k: k.name)
            )
            + "</ul>"
        )
    body += f"<p class='credit'>{e(HOSPITAL_CREDIT)}</p>"
    body += _how(site, "hospital", "How these figures are made", "../")
    return shell(site, title, body, depth=1, trail=[(title, None)])


def _county_cities(site: Site, county: str) -> str:
    """Links from a county's hospital page to the site's pages for its cities (#226)."""
    links = "".join(
        f'<li><a href="../../{c.id}/index.html">{e(c.name)}</a></li>'
        for c in sorted(site.cities, key=lambda c: c.name)
        if c.county == county
    )
    return f'<p class="rail-head">City pages in this county</p><ul class="cities">{links}</ul>'


def _headline(stems: Sequence[Path]) -> str:
    """The state page's headline figures: the findings that open the first report's
    first section (its bold-led bullets), with a link to read on (#226).  Empty when
    the report has none, so the page is then the list of reports alone."""
    if not stems or not stems[0].with_suffix(".md").exists():
        return ""
    text = stems[0].with_suffix(".md").read_text()
    first = re.search(r"^## .+?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    found = re.findall(r"^- (\*\*.+)$", first.group(1), re.M) if first else []
    if not found:
        return ""
    items = _render("\n".join(f"- {line}" for line in found))
    return (
        f'<div class="headline"><h2>Headline figures</h2>{items}'
        f'<p><a href="{stems[0].name}.html">Read the full report</a></p></div>'
    )


def _title(stem: Path) -> str:
    """A report's first heading."""
    text = stem.with_suffix(".md").read_text() if stem.with_suffix(".md").exists() else ""
    found = re.search(r"^# (.+)$", text, re.M)
    return found.group(1) if found else stem.name.replace("_", " ")


# --- method pages -----------------------------------------------------------


def _anchor(value: str) -> str:
    """A heading's id as GitHub makes it: lower case, punctuation dropped, spaces to
    hyphens."""
    return re.sub(r"[^\w\- ]", "", value.strip().lower()).replace(" ", "-")


def _ids(body: str) -> str:
    """Give each heading GitHub's id, so a link to a section of a page's GitHub copy
    finds the same section here. A repeated id takes -1, -2 and so on, skipping any
    already used, even by a heading whose own text ends that way (as github-slugger
    does)."""
    used: dict[str, int] = {}

    def heading(found: re.Match[str]) -> str:
        text = html.unescape(re.sub(r"<[^>]+>", "", found.group(2)))
        base = result = _anchor(text)
        while result in used:
            used[base] += 1
            result = f"{base}-{used[base]}"
        used[result] = 0
        return f'<h{found.group(1)} id="{e(result)}">{found.group(2)}</h{found.group(1)}>'

    return re.sub(r"<h([1-6])>(.*?)</h\1>", heading, body, flags=re.S)


def _render(text: str) -> str:
    """Markdown as HTML, with any raw HTML in it shown as text, not run, each heading
    given its GitHub id, and each table in a box of its own (``wide`` in the
    stylesheet), so one too wide for a phone scrolls sideways without the page."""
    converter = md.Markdown(extensions=["tables", "sane_lists"])
    converter.preprocessors.deregister("html_block")
    converter.inlinePatterns.deregister("html")
    body = converter.convert(text)
    # Raw HTML is escaped above, so these tags are the tables extension's own.
    body = body.replace("<table>", '<div class="wide"><table>').replace(
        "</table>", "</table></div>"
    )
    return _legacy_ids(_ids(body))


# A heading's former ids, by its id now: a link made before it was renamed still lands
# on it. Each is an empty element of its own just before the heading.
LEGACY_IDS = {
    "more-crashes-than-similar-intersections": (
        "more-crashes-than-similar-corners",
        "corners-with-unusually-many-crashes",
    ),
    "intersections-on-the-city-boundary": ("corners-on-the-city-line",),
    "what-a-city-can-do": ("what-a-city-can-publish",),
    "2-send-us-your-finished-projects": ("send-us-your-finished-projects",),
    "find-walking-and-biking-injury-figures": ("find-bicycle-injury-figures",),
}


def _legacy_ids(body: str) -> str:
    """``body`` with each renamed heading's former ids (``LEGACY_IDS``) kept before it."""
    for now, before in LEGACY_IDS.items():
        found = re.search(rf'<h[1-6] id="{re.escape(now)}"', body)
        if found and not any(f'id="{old}"' in body for old in before):
            kept = "".join(f'<span id="{old}"></span>' for old in before)
            body = body[: found.start()] + kept + body[found.start() :]
    return body


# How many sections a page has before it gets a list of them at its head.
CONTENTS_FROM = 4
SECTION = re.compile(r'<h2 id="([^"]+)">(.*?)</h2>', re.S)
# A link's opening tag, its closing tag, or a picture, with the picture's address.
LINK_OR_PICTURE = re.compile(r'<a\b[^>]*>|</a>|<img\b[^>]*\bsrc="([^"]+)"[^>]*>')


def _sized(picture: str, src: str, here: str, pictures: Mapping[str, Path]) -> str:
    """A picture's tag with its width and height, so the page keeps its place as
    pictures load.

    ``here`` is the page's folder in the built site and ``pictures`` every picture the
    build publishes, by its path there, so the size is read from the very file the
    address opens. A picture the build does not publish, a vector picture, one that
    already gives a size or cannot be read, and one whose EXIF says to turn or flip it
    are left as they are: browsers apply that orientation to some formats and not
    others (Chrome turns a JPEG but not a WebP), so no one size is right for both."""
    if re.search(r"\s(width|height)=", picture) or "://" in src or src.startswith("/"):
        return picture
    address = unquote(html.unescape(src).split("#")[0].split("?")[0])
    file = pictures.get(posixpath.normpath(posixpath.join(here, address)))
    if file is None or file.suffix.lower() == ".svg":
        return picture
    from PIL import Image

    try:
        with Image.open(file) as found:
            width, height = found.size
            if found.getexif().get(0x0112, 1) != 1:  # 0x0112: Orientation; 1 is as stored
                return picture
    except OSError:  # not a picture Pillow can read
        return picture
    return re.sub(r"<img\b", f'<img width="{width}" height="{height}"', picture, count=1)


def _enlargeable(
    body: str, here: str | None = None, pictures: Mapping[str, Path] | None = None
) -> str:
    """Each picture as a link to its own file, unless it is already inside a link,
    whatever else that link holds; with its size when the page's folder and the
    published pictures (see ``_sized``) are given."""
    inside = 0

    def tag(found: re.Match[str]) -> str:
        nonlocal inside
        text = found.group(0)
        if text == "</a>":
            inside = max(0, inside - 1)
        elif text.startswith("<a"):
            inside += 1
        else:
            if here is not None and pictures:
                text = _sized(text, found.group(1), here, pictures)
            if not inside:
                return f'<a class="enlarge" href="{found.group(1)}">{text}</a>'
        return text

    return LINK_OR_PICTURE.sub(tag, body)


def _reading(body: str, here: str | None = None, pictures: Mapping[str, Path] | None = None) -> str:
    """A rendered Markdown page made easier to read through.

    Each picture becomes a link to its own file, so a screenshot too small to read on
    a phone can be opened and enlarged; one already in a link is left alone. Given
    ``here``, the page's folder in the built site, and the pictures the build
    publishes (``published_pictures``), each picture also gets its width and height. A page of ``CONTENTS_FROM`` sections
    or more gets a list of them under its title (and whatever introduces it, up to the
    first section), and a link back to it at its foot.
    """
    body = _enlargeable(body, here, pictures)
    sections = SECTION.findall(body)
    if len(sections) < CONTENTS_FROM:
        return body
    items = "".join(
        f'<li><a href="#{anchor}">{re.sub(r"<[^>]+>", "", name)}</a></li>'
        for anchor, name in sections
    )
    # An id no heading of the page has: a section may itself be called "On this page".
    label = "on-this-page"
    while f'id="{label}"' in body:
        label += "-list"
    contents = (
        f'<nav class="contents" aria-labelledby="{label}">'
        f'<div id="{label}" class="label">On this page</div><ul>{items}</ul></nav>'
    )
    first = SECTION.search(body)
    assert first is not None
    back = f'<p class="how back"><a href="#{label}">Back to the list of sections</a></p>'
    return body[: first.start()] + contents + body[first.start() :] + back


def _heading(text: str, otherwise: str) -> str:
    """A Markdown page's ``#`` title."""
    found = re.search(r"^# (.+)$", text, re.M)
    return found.group(1).strip() if found else otherwise


# walkbike-routes links its method pages and its guide to using the maps on GitHub;
# on the site they go to the copies here.
ROUTES_DOC = re.compile(
    r"https://github\.com/geoff-davis/walkbike-routes/blob/[^/]+/docs/methods/([\w-]+)\.md"
)
ROUTES_GUIDE = re.compile(
    r"https://github\.com/geoff-davis/walkbike-routes/blob/[^/]+/docs/using-the-maps\.md"
)
# Where the site publishes walkbike-routes' guide to using the maps; its pictures sit
# beside it at the addresses the guide names (``images/guide/...``).
MAPS_GUIDE = "how-to/maps.html"


def _routes_page(stem: str) -> str:
    return "routes.html" if stem == "index" else f"routes-{_slug(stem)}.html"


def route_methods(site: Site) -> list[tuple[str, str, Path]]:
    """walkbike-routes' method pages, from the newest export that has them:
    (page on the site, title, Markdown file)."""
    studies = [
        s for c in site.cities for s in route_studies(c) if s.get("files", {}).get("methods")
    ]
    if not studies:
        return []
    newest = max(studies, key=lambda s: str(s.get("built", "")))
    found = []
    for key, item in newest["files"]["methods"].items():
        source = _export_file(newest, str(item["file"]), f"method page {key!r}", {".md"})
        found.append(
            (_routes_page(source.stem), str(item.get("title") or key), newest["_folder"] / source)
        )
    # The overview first.
    return sorted(found, key=lambda f: f[0] != "routes.html")


def _export_file(study: dict[str, Any], name: str, what: str, kinds: Collection[str]) -> Path:
    """A file an export names, refused unless it is inside the export and of a kind
    the site publishes."""
    source = Path(name)
    if source.is_absolute() or ".." in source.parts or source.suffix.lower() not in kinds:
        raise ValueError(f"{study['_folder']}/site.json: {what} is not a page in the export")
    return source


def route_guide(site: Site) -> tuple[str, Path, list[Path]] | None:
    """walkbike-routes' guide to using the maps, from the newest export that has it:
    (title, Markdown file, its pictures, relative to the export).

    An export says only the day it was built. Of several built the same day, the one
    written last is the newest, by its ``site.json``'s time on disk; otherwise a guide
    of the morning would be shown though an export of the afternoon brought a later one.
    """
    studies = [s for c in site.cities for s in route_studies(c) if s.get("files", {}).get("guide")]
    if not studies:
        return None

    def age(study: dict[str, Any]) -> tuple[str, float]:
        written = study["_folder"] / "site.json"
        return str(study.get("built", "")), written.stat().st_mtime if written.exists() else 0.0

    newest = max(studies, key=age)
    item = newest["files"]["guide"]
    source = _export_file(newest, str(item["file"]), "the guide", {".md"})
    images = [
        _export_file(newest, str(i), f"the guide's picture {i!r}", PICTURES)
        for i in item.get("images", [])
    ]
    title = str(item.get("title") or "How to use the route maps")
    return title, newest["_folder"] / source, [newest["_folder"] / i for i in images]


def _folder(page: str) -> str:
    """A page's folder in the built site, from its path there ("" at the root)."""
    return posixpath.dirname(page)


def _site_pictures(site: Site) -> dict[str, Path]:
    """The site's own pictures (``site/images``): path in the built site to file."""
    if not site.images:
        return {}
    return {
        posixpath.join(IMAGES, source.relative_to(site.images).as_posix()): source
        for source in sorted(site.images.rglob("*"))
        if source.is_file() and source.suffix.lower() in PICTURES
    }


def _guide_pictures(site: Site) -> dict[str, Path]:
    """The route maps guide's pictures, beside its page at the addresses the guide
    names: path in the built site to file."""
    found = route_guide(site)
    if not found:
        return {}
    _, source, images = found
    return {
        posixpath.join(_folder(MAPS_GUIDE), image.relative_to(source.parent).as_posix()): image
        for image in images
    }


def published_pictures(site: Site) -> dict[str, Path]:
    """Every picture the build copies into the site, by its path there: what a page's
    picture address opens. A guide picture at the same path as one of the site's own
    replaces it, as its copy is written later."""
    return {**_site_pictures(site), **_guide_pictures(site)}


def localise(site: Site, text: str, here: str) -> str:
    """Point walkbike-routes' links to its method pages and its guide at the site's
    copies, when the site has them, written from the folder ``here`` (relative to the
    site's root); links to anything else stay on GitHub."""
    local = {Path(str(f)).stem for _, _, f in route_methods(site)}

    def page(target: str) -> str:
        return posixpath.relpath(target, here or ".")

    text = ROUTES_DOC.sub(
        lambda m: (
            page(f"methods/{_routes_page(m.group(1))}") if m.group(1) in local else m.group(0)
        ),
        text,
    )
    if route_guide(site):
        text = ROUTES_GUIDE.sub(lambda m: page(MAPS_GUIDE), text)
    return text


def methods(site: Site) -> dict[str, tuple[str, str]]:
    """Every method page: name (its file without ``.html``) to (title, Markdown)."""
    found: dict[str, tuple[str, str]] = {}
    if site.methods:
        for source in sorted(site.methods.glob("*.md")):
            text = source.read_text()
            found[source.stem] = (_heading(text, source.stem), text)
    for page_name, title, source in route_methods(site):
        found[page_name.removesuffix(".html")] = (
            title,
            localise(site, source.read_text(), "methods"),
        )
    return found


def _how_link(site: Site, name: str, label: str, up: str) -> str:
    """A link to a method page, when the site has it."""
    return f'<a href="{up}methods/{name}.html">{e(label)}</a>' if name in methods(site) else ""


def _how(site: Site, name: str, label: str, up: str) -> str:
    """A link to a method page in a paragraph of its own, when the site has it."""
    link = _how_link(site, name, label, up)
    return f'<p class="how">{link}</p>' if link else ""


def _in_guide(site: Site, section: str) -> bool:
    """Whether the site guide has ``section``: one of the heading ids its page is
    published with, however the heading is written."""
    return site.guide is not None and section in re.findall(
        r'<h[1-6] id="([^"]+)"', _render(site.guide.read_text())
    )


def _guide_link(site: Site, section: str, label: str, up: str) -> str:
    """A link to a section of the site guide, when the guide has that section."""
    if not _in_guide(site, section):
        return ""
    return f'<a href="{up}{GUIDE_PAGE}#{section}">{e(label)}</a>'


def _text(body: str) -> str:
    """A text page's body beside its rail (spec v2, section 16): "On this page" links
    to its sections when it has two or more. A screen too narrow for the rail keeps
    the list under the title that ``_reading`` gives a long page instead."""
    sections = [(a, re.sub(r"<[^>]+>", "", n)) for a, n in SECTION.findall(body)]
    rail = _rail(sections) if len(sections) > 1 else ""
    # The rail first, so the keyboard reaches its links before the text's; the
    # style sheet places it on the right.
    return f'{rail}<div class="text">{body}</div>'


# A list of tasks as the guide writes them: a line ending in a colon, then items
# that each start with a bold link to a section and a colon.
TASKS = re.compile(
    r"<p>([^<]+):</p>\s*<ul>((?:\s*<li><strong><a [^>]+>.*?</a>:</strong>.*?</li>)+)\s*</ul>", re.S
)
TASK = re.compile(r'<li><strong><a href="([^"]+)">(.*?)</a>:</strong>\s*(.*?)</li>', re.S)


def _tasks(body: str) -> str:
    """The guide's first list of tasks as cards in two columns: each task a link with
    what it is for under it."""

    def cards(found: re.Match[str]) -> str:
        tasks = TASK.findall(found.group(2))
        # Only a list whose every item is a plain link and words: one with a titled
        # link, or a second link in its words, is left as it is.
        if len(tasks) != found.group(2).count("<li>") or any("<a" in said for *_, said in tasks):
            return found.group(0)
        items = "".join(
            f'<li><a class="task" href="{href}"><span class="name">{name}</span>'
            f'<span class="for">{said[:1].upper() + said[1:]}</span></a></li>'
            for href, name, said in tasks
        )
        return f'<h2 class="tasks">{found.group(1)}</h2><ul class="tasks">{items}</ul>'

    return TASKS.sub(cards, body, count=1)


def methods_index(site: Site) -> str:
    pages = methods(site)
    ours: list[str] = [
        n
        for n in (
            "approach",
            "crashes",
            "risky-intersections",
            "walking-intersections",
            "hospital",
        )
        if n in pages
    ]
    ours += [n for n in pages if n not in ours and not n.startswith("routes")]
    routes = [n for n in pages if n.startswith("routes")]
    items = "".join(f'<li><a href="{n}.html">{e(pages[n][0])}</a></li>' for n in ours)
    body = (
        "<h1>Methods</h1><p>How each part of the site is made, step by step. Each page ends"
        " with links to the full technical write-up.</p>"
        + (f"<ul>{items}</ul>" if items else "<p>None written yet.</p>")
    )
    if routes:
        # The overview, then its parts under it.
        parts = "".join(
            f'<li><a href="{n}.html">{e(pages[n][0])}</a></li>' for n in routes if n != "routes"
        )
        items = (
            f'<li><a href="routes.html">{e(pages["routes"][0])}</a>'
            + (f"<ul>{parts}</ul>" if parts else "")
            + "</li>"
            if "routes" in routes
            else parts
        )
        body += (
            "<h2>Walking and cycling routes</h2><p>The route maps are made with the"
            f' walkbike-routes model, whose <a href="{ROUTES_CODE}">source code</a> is public.</p>'
            f"<ul>{items}</ul>"
        )
    return shell(
        site,
        "Methods",
        _text(body),
        depth=1,
        trail=[("Methods", None)],
        part="methods",
        kind="page",
    )


def _route_steps(pages: Mapping[str, tuple[str, str]], name: str) -> tuple[Trail, str]:
    """For a part of the routes method (``routes-…``): the breadcrumb through the
    overview, and links at its foot to the overview and the parts before and after."""
    title = pages[name][0]
    trail: list[tuple[str, str | None]] = [("Methods", "index.html")]
    parts = [n for n in pages if n.startswith("routes-")]
    if name not in parts or "routes" not in pages:
        return [*trail, (title, None)], ""
    trail += [(pages["routes"][0], "routes.html"), (title, None)]
    at = parts.index(name)
    steps = [f'<a href="routes.html">Overview: {e(pages["routes"][0])}</a>']
    if at > 0:
        steps.append(f'<a href="{parts[at - 1]}.html">Previous: {e(pages[parts[at - 1]][0])}</a>')
    if at + 1 < len(parts):
        steps.append(f'<a href="{parts[at + 1]}.html">Next: {e(pages[parts[at + 1]][0])}</a>')
    return trail, f'<nav class="steps" aria-label="Parts of this method">{"".join(steps)}</nav>'


SIBLING = re.compile(r'href="([\w-]+)\.md(#[^"]*)?"')


def _sibling_links(body: str, pages: Mapping[str, tuple[str, str]]) -> str:
    """A method page's links to another (``risky-intersections.md``), written so they
    work where the Markdown is read on GitHub, as the site's page of that name. A
    file the site has no page for is left as it is."""
    return SIBLING.sub(lambda m: f'href="{m[1]}.html{m[2] or ""}"' if m[1] in pages else m[0], body)


def method_page(site: Site, name: str) -> str:
    pages = methods(site)
    title, text = pages[name]
    trail, steps = _route_steps(pages, name)
    return shell(
        site,
        title,
        _text(
            _reading(_sibling_links(_render(text), pages), "methods", published_pictures(site))
            + steps
        ),
        depth=1,
        trail=trail,
        part="methods",
        kind="page",
    )


def guide_page(site: Site) -> str:
    """The guide to using the site, from ``site/how-to.md``."""
    assert site.guide is not None
    text = change_tips.guide(localise(site, site.guide.read_text(), "how-to"), site.contact)
    if street_data(site) is None:  # no page to send the guide's task to
        text = re.sub(
            rf"^.*\]\({re.escape(_leaf(STREET_DATA_PAGE))}[)#].*\n?", "", text, flags=re.M
        )
    title = _heading(text, "How to use this site")
    return shell(
        site,
        title,
        _text(_reading(_tasks(_render(text)), _folder(GUIDE_PAGE), published_pictures(site))),
        depth=1,
        trail=[(title, None)],
        part="guide",
        kind="page",
    )


def experimental_page(site: Site) -> str:
    """The draft maps of places outside California and what they need (``experimental.py``)."""
    assert site.experimental is not None
    return shell(
        site,
        experimental.TITLE,
        experimental.body(experimental.read(site.experimental), site.contact),
        depth=1,
        trail=[(experimental.TITLE, None)],
    )


def maps_guide_page(site: Site) -> str:
    """walkbike-routes' guide to using the route maps, under the site's own guide when
    there is one."""
    found = route_guide(site)
    assert found is not None
    title, source, _ = found
    trail: list[tuple[str, str | None]] = [(title, None)]
    if site.guide:
        own = _heading(site.guide.read_text(), "How to use this site")
        trail.insert(0, (own, "index.html"))
    body = (
        _reading(
            _render(localise(site, source.read_text(), "how-to")),
            _folder(MAPS_GUIDE),
            published_pictures(site),
        )
        + '<p class="how">The route maps are made with the walkbike-routes model, whose'
        + f' <a href="{ROUTES_CODE}">source code</a> is public.</p>'
    )
    return shell(site, title, _text(body), depth=1, trail=trail, part="guide", kind="page")


# For city staff and advocates: the data the site is made from, and how a city can
# open its own and help keep OpenStreetMap current. Its Markdown sits beside the
# guide's, and its page under the guide's.
STREET_DATA, STREET_DATA_PAGE = "street-data.md", "how-to/street-data.html"


def street_data(site: Site) -> Path | None:
    """The street data page's Markdown (``site/street-data.md``), when the site has a
    guide to put it under and the file is there."""
    if site.guide is None:
        return None
    source = site.guide.with_name(STREET_DATA)
    return source if source.is_file() else None


METHOD_LINK = re.compile(r'<a href="\.\./methods/([\w-]+)\.html(?:#[^"]*)?">(.*?)</a>', re.S)


def _leaf(page: str) -> str:
    """A page's file name, as a page in the same folder links it."""
    return page.rsplit("/", 1)[-1]


def _known_methods(site: Site, body: str) -> str:
    """A page one folder down with its links to method pages the site lacks left as
    plain words, so a build without them has no link to a missing file."""
    pages = methods(site)
    return METHOD_LINK.sub(lambda m: m[0] if m[1] in pages else m[2], body)


def street_data_page(site: Site) -> str:
    """The page on the site's data and how a city can help with it, under the guide."""
    source = street_data(site)
    assert source is not None and site.guide is not None
    text = source.read_text()
    title = _heading(text, "Street data")
    own = _heading(site.guide.read_text(), "How to use this site")
    return shell(
        site,
        title,
        _text(
            _reading(
                _known_methods(site, _render(text)),
                _folder(STREET_DATA_PAGE),
                published_pictures(site),
            )
        ),
        depth=1,
        trail=[(own, "index.html"), (title, None)],
        part="guide",
        kind="page",
    )


# Where to find each of the site's own sources, shown beside its credit.
SOURCE_LINKS: dict[str, tuple[tuple[str, str], ...]] = {
    CRASH_CREDIT: (
        ("TIMS", "https://tims.berkeley.edu/"),
        ("CCRS", "https://data.ca.gov/dataset/ccrs"),
    ),
    OSM_CREDIT: (("OpenStreetMap copyright", "https://www.openstreetmap.org/copyright"),),
    OSM_WALKING: (("OpenStreetMap copyright", "https://www.openstreetmap.org/copyright"),),
    HOSPITAL_CREDIT: (("EpiCenter", "https://skylab4.cdph.ca.gov/epicenter/"),),
    "Map library: Leaflet (BSD license).": (("Leaflet", "https://leafletjs.com/"),),
    FONT_CREDIT: (("Public Sans", "https://github.com/uswds/public-sans"),),
}


def _credit(text: str) -> str:
    """One credit as a list item, with links to the source where the site knows them."""
    links = ", ".join(f'<a href="{e(u)}">{e(n)}</a>' for n, u in SOURCE_LINKS.get(text, ()))
    return f"<li>{e(text)}{f' ({links})' if links else ''}</li>"


def credits_page(site: Site) -> str:
    """The site's sources: its own, the sources every routes study shares, then each
    study's own, folded away. A city's page lists its studies' sources in full."""
    studies = [(city, study) for city in site.cities for study in route_studies(city)]
    lists = [[str(c) for c in study.get("credits", [])] for _, study in studies]
    # With one study there is nothing to share: its sources are all its own.
    shared = (
        [c for c in dict.fromkeys(lists[0]) if all(c in rest for rest in lists[1:])]
        if lists[1:]
        else []
    )

    # Each count says it is the study's own and what it comes to with the shared ones,
    # so a study's count here does not seem to disagree with its city's page (#228), which
    # counts each source once over all its studies.
    def counted(extra: list[str], credits: list[str]) -> str:
        mine = f"{len(extra)} source{'s' if len(extra) > 1 else ''}"
        total = len(dict.fromkeys(credits))
        return f"{mine} of its own, {total} in all" if shared else mine

    own = "".join(
        f"<details><summary>{e(city.name)}: {e(str(study['study']))}"
        f" ({counted(extra, credits)})</summary><ul>{''.join(_credit(c) for c in extra)}</ul></details>"
        for (city, study), credits in zip(studies, lists, strict=True)
        if (extra := [c for c in dict.fromkeys(credits) if c not in shared])
    )
    # A study with no sources beyond the shared ones is named, so it is not missed.
    only = [
        f"{city.name}: {study['study']}"
        for (city, study), credits in zip(studies, lists, strict=True)
        if credits and all(c in shared for c in credits)
    ]
    # (When every study has only the shared ones, the list of them says it all.)
    alone = (
        f'<p class="sub">Only the shared sources: {e("; ".join(only))}.</p>' if only and own else ""
    )

    routes = (
        (
            "<h2>Walking and cycling routes</h2>"
            + (
                "<p>Every routes study uses these:</p><ul>"
                + "".join(_credit(c) for c in shared)
                + "</ul>"
                + ("<p>Each study also uses its own:</p>" if own else "")
                if shared
                else "<p>Each study's sources:</p>"
            )
            + own
            + alone
        )
        if studies
        else ""
    )
    items = [
        CRASH_CREDIT,
        OSM_WALKING if any(found(c, WALKING_MAP) for c in site.cities) else OSM_CREDIT,
        HOSPITAL_CREDIT,
        "Map library: Leaflet (BSD license).",
        FONT_CREDIT,
    ]
    body = (
        "<h1>Credits</h1><p>Where the site's records, maps and code come from.</p>"
        "<h2>Crash maps, the crash model and the hospital figures</h2><ul>"
        + "".join(_credit(i) for i in items)
        + "</ul>"
        + (
            f'<p class="how"><a href="../{STREET_DATA_PAGE}">How a city can share its street'
            " data and help keep OpenStreetMap current</a></p>"
            if street_data(site)
            else ""
        )
        + routes
        + "<p>All data are used as provided by their sources, without warranty. The"
        f' code is at <a href="{CODE}">github.com/geoff-davis/bike-safety-ca</a> and'
        f' <a href="{ROUTES_CODE}">github.com/geoff-davis/walkbike-routes</a>.</p>'
    )
    return shell(
        site,
        "Credits",
        _text(body),
        depth=1,
        trail=[("Credits", None)],
        part="credits",
        kind="page",
    )


# On screen a report takes the site's type and header rule (style.css); printed, it
# keeps its own, so the PDF and a printout of the page match.
#
# A report's charts are drawn 640 wide and printed at 74% of the page's width. On
# screen they take the whole column. Where the column is too narrow to read them
# (a screen under 36rem), a chart of two panels gives way to its panels one under
# the other, and a chart of one panel keeps a width it can be read at and scrolls
# sideways in its own box, as a table too wide for the column does (its figures
# kept whole, not broken over lines): the page itself never scrolls sideways. A
# box with more to one side has a shadow at that edge (its backgrounds: two white
# covers that move with what is in the box, over two shadows that stay at its
# edges).
# The first thing a keyboard reaches on a page (#316): a link past the bar and the
# trail to the page's own content, shown only while it has the focus.
SKIP = '<a class="skip" href="#main">Skip to content</a>'
# The same on a page under a root base (the 404 page), where "#main" would lead to the
# home page: the link focuses the page's own <main> and does not follow its address.
SKIP_HERE = (
    '<a class="skip" href="#main" onclick="var m=document.getElementById(\'main\');'
    'm.tabIndex=-1;m.focus();m.scrollIntoView();return false">Skip to content</a>'
)
# Kept off the page until it has the focus; never printed (style.css carries the same).
SKIP_CSS = (
    ".skip{position:absolute;left:-10000px;top:0;z-index:10;background:#fff;color:#17643a;"
    "padding:.5rem .75rem;border:2px solid #17643a;border-radius:4px}"
    ".skip:focus{left:1rem;top:.5rem}@media print{.skip{display:none}}"
)
SCREEN = (
    "<style>.panels{display:none}@media screen{"
    f"body{{font:16px/1.5 {FONT_STACK};color:#14202b;max-width:1080px;margin:0 auto;"
    "padding:0 24px 2rem}"
    ".site-nav{display:flex;flex-wrap:wrap;gap:.3rem 1rem;justify-content:space-between;"
    f"align-items:center;border-bottom:3px solid {ACCENT};margin:0 -24px;padding:.3rem 24px}}"
    ".site-nav nav.site{display:flex;flex-wrap:wrap;gap:0 1.25rem}"
    ".site-nav nav.site a{display:inline-flex;align-items:center;min-height:44px}"
    ".wordmark{display:inline-flex;align-items:center;gap:.5rem;min-height:44px;font-weight:700;"
    "font-size:18px;color:#14202b!important;text-decoration:none}"
    ".site-crumbs{font-size:14px;color:#55636e;padding:.6rem 0 0}"
    f"a{{color:{ACCENT}}}a:hover{{color:#0f4a2a}}"
    "h1{font-size:44px;line-height:1.1;letter-spacing:-.02em;margin:1.5rem 0 .4rem;"
    "padding-top:0;border-top:0}"
    "h2{font-size:28px;line-height:1.2;letter-spacing:-.01em;margin:3rem 0 .5rem}"
    "h3{font-size:21px;line-height:1.3;margin:1.6rem 0 .3rem}"
    "main :where(p,ul,ol){max-width:42em}figure,.chart{max-width:50rem}"
    "table{font-size:.9rem;font-variant-numeric:tabular-nums}"
    "th{font-size:13px;font-weight:600;color:#55636e}"
    "em,code{font-size:.9rem}"
    ".menu{display:none}main.report{padding-top:.25rem}main.report>.text{min-width:0}.rail.in-text{display:none}"
    "main.report h1{font-size:40px;margin:1rem 0 0}"
    "p.place{font-size:20px;color:#55636e;margin:.4rem 0 0}"
    ".findings{margin:1.25rem 0 0;border-top:3px solid #17643a;padding-top:.25rem}"
    ".findings h2.findings-head{margin:.4rem 0 .3rem;font-size:20px}"
    ".findings .scope{margin:.2rem 0 .5rem}.findings ul{margin:.2rem 0;padding-left:1.2rem}"
    ".findings li{margin:.35rem 0}"
    ".share{margin:1.5rem 0 0;background:#eef3ee;border:1px solid #d0d7d4;border-radius:6px;"
    "padding:14px 16px;max-width:46em}"
    "dl.about{margin:1.5rem 0;display:grid;grid-template-columns:90px minmax(0,1fr);"
    "gap:10px 16px;max-width:46em;font-size:15px}dl.about dt{font-weight:700}"
    "dl.about dd{margin:0}"
    "main.report .text :where(p,ul,ol){max-width:44em}"
    "main.report figure,main.report .chart{max-width:760px}"
    "figcaption{font-size:14px;color:#55636e;max-width:52em}"
    ".rail{min-width:0;font-size:14px}"
    ".rail .rail-head{font-weight:700;margin:1rem 0 .3rem}"
    ".rail ul{list-style:none;margin:0;padding:0}.rail li{padding:3px 0}"
    ".rail a.pdf-link{display:inline-flex;align-items:center;justify-content:center;"
    f"min-height:44px;padding:0 16px;margin-top:14px;background:{ACCENT};color:#fff;"
    "border-radius:6px;font-weight:600;text-decoration:none}"
    ".rail a.pdf-link:hover{background:#0f4a2a;color:#fff}"
    ".rail a.how{display:block;padding:8px 0}"
    "figure{margin:1rem 0}figure svg{width:100%}"
    ".chart,.wide{overflow-x:auto;background:"
    "linear-gradient(90deg,#fff 30%,#fff0) 0 0/2.5rem 100% no-repeat local,"
    "linear-gradient(270deg,#fff 30%,#fff0) 100% 0/2.5rem 100% no-repeat local,"
    "radial-gradient(farthest-side at 0 50%,#0003,#0000) 0 0/.8rem 100% no-repeat scroll,"
    "radial-gradient(farthest-side at 100% 50%,#0003,#0000) 100% 0/.8rem 100% no-repeat scroll}"
    ".panels p{color:#55636e;font-size:13px;margin:0 0 .5rem}"
    ".site-foot{color:#55636e;font-size:14px;border-top:1px solid #d0d7d4;margin-top:3rem;"
    "padding-top:.8rem}" + away("") + "}"
    "@media screen and (min-width:641px){main.report{display:grid;"
    "grid-template-columns:minmax(0,1fr) 220px;gap:40px;align-items:start}"
    "main.report>.text{grid-area:1/1}main.report>.rail{grid-area:1/2;"
    "border-left:1px solid #d0d7d4;padding-left:24px;position:sticky;top:1rem;"
    # A rail taller than the window (a county's city links, #226) scrolls in itself.
    "max-height:calc(100vh - 2rem);overflow-y:auto}}"
    "@media screen and (max-width:640px){body{padding:0 16px 2rem}"
    ".site-nav{margin:0 -16px;padding:.3rem 16px}.site-nav nav.site{gap:0 .9rem;font-size:15px}"
    "h1,main.report h1{font-size:34px}h2{font-size:24px}"
    "main.report>aside.rail{display:none}main.report .rail.in-text{display:block;"
    "border:1px solid #d0d7d4;border-radius:6px;padding:.4rem 1rem .8rem;margin:1.5rem 0}}"
    # After the 640px rules, so a phone's values win.
    "@media screen and (max-width:480px){body{padding:0 20px 2rem}"
    ".site-nav{margin:0 -20px;padding:0 20px;min-height:56px;flex-wrap:nowrap;position:relative}"
    ".site-nav nav.site{display:none}.menu{display:block}"
    ".menu summary{list-style:none;cursor:pointer;min-height:44px;display:flex;"
    "align-items:center;padding:0 12px;border:1px solid #d0d7d4;border-radius:6px;font-weight:600}"
    ".menu summary::-webkit-details-marker{display:none}"
    ".menu[open] .site-menu{position:absolute;left:0;right:0;top:100%;background:#fff;"
    "border-bottom:1px solid #d0d7d4;padding:.25rem 20px .75rem;display:flex;flex-direction:column;"
    "z-index:10}.menu .site-menu a{min-height:44px;display:flex;align-items:center}"
    "main.report h1{font-size:32px}p.place{font-size:17px}}"
    "@media screen and (max-width:36rem){.chart svg{min-width:34rem}.chart.split{display:none}"
    ".panels{display:block}.panels svg{margin-bottom:1rem}"
    ".wide td{white-space:nowrap}}"
    "@media print{.site-nav,.site-crumbs,.site-nav-how{display:none}"
    ".rail,.site-foot,.findings{display:none}"
    ".wide+p{break-before:avoid}}</style>"
)


def _font_face(up: str) -> str:
    """The site's type for a page that does not load style.css, from ``up``."""
    return (
        "<style>@font-face{font-family:'Public Sans';font-style:normal;font-weight:400 700;"
        f"font-display:swap;src:url({up}{FONTS[0]}) format('woff2')}}</style>"
    )


# Said over a chart's panels where they are one under the other, if the note under
# the chart, written for the printed page, calls them the left one and the right one.
# A report printed since #312 names each panel by its title instead.
STACKED = "On a screen this narrow the chart's panels are one under the other, the left one first."
# A report page as ``pdf.page`` writes it: its style, then the report. One stored
# before ``pdf.page`` wrote a head has neither ``<head>`` nor ``<body>`` tags.
REPORT = re.compile(
    r"<style>(.*?)</style>(?:\s*</head>\s*<body>)?(.*?)(?:</body>\s*)?</html>\s*$", re.S
)
CHART = re.compile(r"<figure>(<svg\b.*?</svg>)(.*?</figure>)", re.S)
SIDES = re.compile(r"\b(?:Left|Right):|\bon the (?:left|right)\b")  # not "are left out"
TABLE = re.compile(r"<table\b[^>]*>.*?</table>", re.S)  # also pdf.page's table.long


def _for_screen(body: str) -> str:
    """A report's text with each chart and table in a box of its own, which ``SCREEN``
    lets scroll sideways, and after a chart of several panels the same chart as one
    picture per panel (``charts.panels``), which a narrow screen shows in its place."""

    def chart(found: re.Match[str]) -> str:
        whole, rest = found.groups()
        parts = charts.panels(whole)
        if not parts:
            return f'<figure><div class="chart">{whole}</div>{rest}'
        said = f"<p>{STACKED}</p>" if SIDES.search(rest) else ""
        return (
            f'<figure><div class="chart split">{whole}</div>'
            f'<div class="panels">{said}{"".join(parts)}</div>{rest}'
        )

    return TABLE.sub(r'<div class="wide">\g<0></div>', CHART.sub(chart, body))


SHARE = re.compile(r"<p><strong>Before you share this:\s*(.*?)</strong></p>", re.S)
ABOUT = re.compile(
    r"<p><strong>Purpose\.</strong>\s*(.*?)</p>\s*<p><strong>Source\.</strong>\s*(.*?)</p>", re.S
)
H2 = re.compile(r"<h2>(.*?)</h2>", re.S)


def _heading_id(text: str) -> str:
    """An id for a heading: its words, lower case, joined by hyphens."""
    return re.sub(r"[^a-z0-9]+", "-", html.unescape(re.sub(r"<[^>]+>", "", text)).lower()).strip(
        "-"
    )


# Marks a report that opens with its own summary (``hospital.combined``).
OWN_LEAD = re.compile(r"<!-- lead -->")


def _rail(sections: list[tuple[str, str]], after: str = "") -> str:
    """A page's right rail: "On this page" links to its ``sections`` (id, label), then
    ``after`` (a download button, a link to the method). A narrow screen puts it
    under the page's text."""
    links = "".join(f'<li><a href="#{e(id_)}">{label}</a></li>' for id_, label in sections)
    return (
        '<aside class="rail" aria-label="On this page">'
        + (f'<p class="rail-head">On this page</p><ul>{links}</ul>' if sections else "")
        + after
        + "</aside>"
    )


def _sections(body: str, topic: str = "") -> tuple[str, list[tuple[str, str]]]:
    """``body`` with an id on each ``<h2>``, and the (id, label) of each for the rail;
    a heading that starts with the page's ``topic`` is labelled by the rest of it
    ("Bike injuries treated in hospital, by age": "By age")."""
    found: list[tuple[str, str]] = []

    def mark(match: re.Match[str]) -> str:
        text = match.group(1)
        id_ = _heading_id(text) or f"part-{len(found) + 1}"
        while any(id_ == seen for seen, _ in found):
            id_ += "-2"
        label = text
        if topic and text.startswith(topic + ", "):
            rest = text[len(topic) + 2 :]
            label = rest[:1].upper() + rest[1:]
        found.append((id_, label))
        return f'<h2 id="{id_}">{text}</h2>'

    return H2.sub(mark, body), found


# A section of a hospital report and the first of its findings, the list after its heading.
FINDING = re.compile(r'<h2 id="([^"]+)">((?:(?!</?h2).)*)</h2>\s*<ul>\s*<li>(.*?)</li>', re.S)
# Where a report's findings end: its limits and appendices.
NOT_FINDINGS = ("Limits", "Appendix")


def _report_lead(body: str, place: str, printed: str) -> str:
    """What a hospital report's page says under its title (#312), before its notes on
    sharing and its source: who and when it counts, what its rates and shares are of, the
    first finding of each section, linked to it, and the PDF."""
    where, _, years = place.rpartition(", ")
    scope = (
        f'<p class="scope">Bike injuries of people who live in {where}, treated in an'
        f" emergency department or admitted to hospital, {years}. Rates are per 100,000"
        " residents a year, and the share admitted is of the injuries treated.</p>"
        if where and years
        else ""
    )
    # Only the sections before the first limits or appendix, whatever follows them.
    end = re.search(r'<h2 id="[^"]+">(?:' + "|".join(NOT_FINDINGS) + ")", body)
    before = body[: end.start()] if end else body
    points = [
        f'<li>{first} <a href="#{id_}">{heading}</a></li>'
        for id_, heading, first in FINDING.findall(before)
    ]
    found = f'<ul class="lead-points">{"".join(points)}</ul>' if points else ""
    return (
        f'<section class="findings"><h2 class="findings-head">Key findings</h2>{scope}{found}'
        f'<p><a class="pdf-link" href="{e(printed)}">Download this report (PDF)</a></p></section>'
    )


def report_page(
    site: Site, stem: Path, depth: int, printed: str, trail: Trail = (), cities: str = ""
) -> str:
    """A hospital report's own page: the page the report printed, with what the site's
    other pages have (a title, the icon, the bar, the footer) and, under its heading, a
    link to its PDF, which sits beside the page as ``printed``.

    The page is laid out for the screen it is read on (``SCREEN``); none of what is
    added here is printed, so a printout is still the report alone.

    A report printed before ``pdf.write`` kept its page has only its Markdown:
    the page is then made from that, with a pointer to the PDF for each chart.
    """
    if stem.with_suffix(".html").exists():
        text = stem.with_suffix(".html").read_text()
    else:
        note = f"*This chart is in the [PDF]({printed}).*"
        text = pdf.page(
            re.sub(r"<!-- chart: [\w-]+ -->", note, stem.with_suffix(".md").read_text()), {}
        )
    found = REPORT.search(text)
    if found is None:
        raise ValueError(f"{stem}.html is not a report page as pdf.page writes it")
    style, body = found.groups()
    up = "../" * depth
    heading = re.search(r"<h1>(.*?)</h1>", body, re.S)
    name = (
        html.unescape(re.sub(r"<[^>]+>", "", heading.group(1))).strip() if heading else _title(stem)
    )
    body = _for_screen(body)
    # On the screen the heading is the topic, with the place and years under it; the
    # caution before sharing is a box; the purpose and source are a list of terms.
    topic = under = ""
    if heading:
        whole = heading.group(1).strip()
        topic, colon, place = whole.partition(": ")
        if colon:
            body = body.replace(
                heading.group(0), f'<h1>{topic}</h1><p class="place">{place}</p>', 1
            )
            under = place
        else:
            topic = ""
    body = SHARE.sub(
        r'<div class="share"><strong>Before you share this:</strong> \1</div>', body, count=1
    )
    body = ABOUT.sub(
        r'<dl class="about"><dt>Purpose</dt><dd>\1</dd><dt>Source</dt><dd>\2</dd></dl>',
        body,
        count=1,
    )
    body, sections = _sections(body, topic)
    own = OWN_LEAD.search(body)  # a report that opens with its own summary keeps it
    if own:
        link = f'<p><a class="pdf-link" href="{e(printed)}">Download this report (PDF)</a></p>'
        first_h2 = re.search(r"<h2 id=", body)
        at = first_h2.start() if first_h2 else len(body)
        body = body[:at] + link + body[at:]
    elif under:  # the findings and the PDF under the title (#312)
        line = f'<p class="place">{under}</p>'
        body = body.replace(line, line + _report_lead(body, under, printed), 1)
    how = (  # the site's method page, not part of the printed report
        f'<a class="how" href="{up}methods/hospital.html">How these figures are made</a>'
        if "hospital" in methods(site)
        else ""
    )
    rail = _rail(
        sections,
        f'<a class="pdf-link" href="{e(printed)}">Download this report (PDF)</a>{how}{cities}',
    )
    # A phone has no room for the rail beside the text: the same links stand before
    # the first section instead, where they come in reading and keyboard order, and
    # the rail is hidden.
    in_text = (
        rail.replace('<aside class="rail"', '<nav class="rail in-text"', 1).removesuffix("</aside>")
        + "</nav>"
    )
    first = re.search(r"<h2 id=", body)
    body = body[: first.start()] + in_text + body[first.start() :] if first else body + in_text
    # The summary, where the report opens with one, says more than the place under the title.
    described = _described(body[own.end() :] if (own := OWN_LEAD.search(body)) else body)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{e(name)} | {e(site.title)}</title>"
        + (f'<meta name="description" content="{e(described)}">' if described else "")
        + share_tags(site, name, described)
        + f'<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">'
        f"<style>{style}</style><style>{SKIP_CSS}</style>{SCREEN}{_font_face(up)}</head>"
        f"<body>{SKIP}"
        f'<header class="site-nav">{_wordmark(up)}'
        f'<nav class="site">{_links(up, bool(site.guide))}</nav>{share.SLOT}'
        f"{_menu(_links(up, bool(site.guide)))}</header>"
        f'<div class="site-crumbs">{_crumbs(up, trail, marked=False)}</div>'
        f'<main id="main" class="report">{rail}<div class="text">{body}</div></main>'
        f'<footer class="site-foot">{_foot(site, up)}</footer>'
        "</body></html>"
    )


# --- building and checking --------------------------------------------------


def can_print() -> bool:
    """A briefing can be printed and its pages counted here: Chrome or Chromium to print
    it, and ``pdftotext`` (``plan_items.pdf_pages``) to count them. Without either, the
    city's page and the report offer the briefing's page, which prints the same."""
    return any(shutil.which(b) for b in pdf.BROWSERS) and shutil.which("pdftotext") is not None


BRIEF_PAGES = 2  # the briefing's promise on the city's page (#303)


def print_briefing(page: Path, name: str = "") -> Path:
    """Print a city's two-page briefing beside its page, with as many of its optional
    parts (``city_report.FILL``) as fit: all of them if they fit, else each in turn,
    kept if the briefing with it and those kept before still prints on two pages; then
    its newer labels (``city_report.LABELS``) where there is still room. The labels never
    take a part's room: a briefing keeps every part it would keep without them. They
    come back in the reverse of the order they give way (road tags first), up to the first that does not fit, so one goes only once every one
    before it in that order has gone. A briefing past two pages without any stops the
    build, since the city's page and the report promise two (#303). ``name`` is the
    print's file name (``briefing_pdf``).
    """
    from bike_safety_ca.plan_items import pdf_pages
    from bike_safety_ca.site import city_report

    text = page.read_text()
    found = city_report.filled(text)
    labels = [label for label in city_report.LABELS if label in found]
    parts = [part for part in found if part not in labels and part != city_report.LATE]
    best: tuple[str, bytes] | None = None  # the last page that fitted, and its print

    def fits(kept: list[str]) -> tuple[bool, Path, int]:
        """Whether the briefing prints on two pages with the parts ``kept``."""
        nonlocal best
        shown = text
        for part in found:
            if part not in kept:
                shown = city_report.unfill(shown, part)
        # What stands in for a part or label kept is dropped (``city_report.instead``).
        shown = city_report.settle(shown)
        page.write_text(shown)
        target = pdf.print_url(
            page.resolve().as_uri(), page.with_name(name or city_report.BRIEFING_PDF)
        )
        pages = len(pdf_pages(target))
        if pages <= BRIEF_PAGES:
            best = (shown, target.read_bytes())
        return pages <= BRIEF_PAGES, target, pages

    late = city_report.LATE

    def with_late(held: list[str]) -> list[str]:
        """What could help stands in for what the listed intersections' crashes share."""
        return [part for part in held if part != city_report.REPLACED] + [late]

    everything = with_late([p for p in found if p != late]) if late in found else found
    ok, target, pages = fits(everything)
    if ok:
        return target
    # Each part in turn, in its order (``city_report.FILL``: the band's map, the risky
    # list, and so on), kept if it fits with those kept before; then the labels, in the
    # room left.
    ok, target, pages = fits([])
    if not ok:
        raise SystemExit(f"{target}: the briefing prints on {pages} pages, not {BRIEF_PAGES}")
    kept: list[str] = []
    for part in parts:
        if fits([*kept, part])[0]:
            kept.append(part)
    order = labels[::-1]
    if late in found:  # after the road tags and the change notes
        order.insert(sum(x in ("roads", "changes") for x in order), late)
    for label in order:
        more = with_late(kept) if label == late else [*kept, label]
        if fits(more)[0]:
            kept = more
        elif label != late:
            break
    # BF-01: the page and print last measured to fit, not a reprint, which could differ.
    assert best is not None
    page.write_text(best[0])
    target.write_bytes(best[1])
    return target


def thumbnail(
    page: Path, target: Path, view: str = "", size: str = "1000,640", scale: int = 1
) -> bool:
    """A screenshot of a map, at ``view`` ("#lat,lon,zoom" for the crash map) or its
    opening view, in a ``size`` ("width,height") window, with ``scale`` picture points to
    each of the window's; False when no browser is installed."""
    browser = next((found for b in pdf.BROWSERS if (found := shutil.which(b))), None)
    if browser is None:
        return False
    with tempfile.TemporaryDirectory(prefix="chrome-", ignore_cleanup_errors=True) as home:
        subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                f"--user-data-dir={home}/profile",
                f"--window-size={size}",
                f"--force-device-scale-factor={scale}",
                "--hide-scrollbars",
                "--virtual-time-budget=8000",
                f"--screenshot={target}",
                page.resolve().as_uri() + view,
            ],
            check=True,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=300,
            env=pdf.chrome_env(home),
        )
    return target.exists()


def small_map(
    page: Path,
    target: Path,
    view: str = "",
    window: str = SMALL_WINDOW,
    size: tuple[int, int] = SMALL_MAP,
    extra: str = "",
    scale: int = 1,
) -> bool:
    """A picture of the map on ``page`` with nothing else of the page in it (no
    controls, lists or credits): a small one for the home page, or with ``window`` and
    ``size`` (``CITY_WINDOW``, ``CITY_MAP``) the one on a city's page. A WebP file, a
    small part of the size of a screenshot. False when no browser is installed or the
    text is not a page (no ``<head>`` and no ``<html>`` tag). ``extra``: more for the
    copy's head, such as a report's own numbers (``report_marks``). ``scale``: as in
    ``thumbnail``, for a small window shown larger.

    The browser photographs a copy of the page in which all but the map is hidden; the
    copy sits beside the page, so that anything the page loads from its folder is
    found, and is removed afterwards."""
    from PIL import Image

    text = page.read_text()
    # At the end of the head, or else straight after the opening tag of the page.
    head, opening = HEAD_END.search(text), HTML.search(text)
    if head is None and opening is None:
        return False
    at = head.start() if head else opening.end() if opening else 0
    alone = page.with_name(f".{page.stem}-alone.html")
    try:
        alone.write_text(text[:at] + MAP_ALONE + extra + text[at:])
        with tempfile.TemporaryDirectory() as folder:
            shot = Path(folder) / "map.png"
            if not thumbnail(alone, shot, view, size=window, scale=scale):
                return False
            with Image.open(shot) as picture:
                picture.convert("RGB").resize(size, Image.Resampling.LANCZOS).save(
                    target, "WEBP", quality=75
                )
    finally:
        alone.unlink(missing_ok=True)
    return True


def report_marks(held: Mapping[str, Any]) -> str:
    """The script that has the crash map's stand-out view number only a report's own
    places, for the picture at the top of the report: each corner of a listed place by
    the place's number (every corner of a corridor, and those on too few crashes to be
    sure, which the reports number among the others); the site's other stand-out corners
    are drawn without one (Geoff, 2026-12-19). The map reads ``window.REPORT_MARKS``
    before its own script runs."""
    from bike_safety_ca.site import city_report

    marks = [
        [c["lat"], c["lon"], str(x["place"])]
        # More than this do not read at the picture's size (Geoff, 2026-12-22).
        for x in held["entries"][: city_report.BAND_PLACES]
        for c in x["corners"]
    ]
    return f"<script>window.REPORT_MARKS={json.dumps(marks)};</script>"


def report_picture(page: Path, target: Path, held: Mapping[str, Any]) -> bool:
    """The picture at the top of a report (``small_map``), from the city's crash map."""
    from bike_safety_ca.site import city_report

    return small_map(
        page,
        target,
        # The stand-out corners and the changed ones still watched, without the other
        # marks the view opens with, so the caption can say what each mark is.
        view="?view=unusual&all=1&marks=changed",
        window=",".join(map(str, city_report.BAND_SIZE)),
        size=city_report.BAND_SIZE,
        extra=report_marks(held),
    )


# The site's bar on a map page it copies, kept off printouts. The map pages are a
# column layout whose map fills what is left, so a bar at the top takes its own height.
BAR_STYLE = (
    "<style>#site-bar{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.2rem 1rem;"
    f"padding:5px 16px;font:14px/1.4 {FONT_STACK};background:#fff;"
    f"border-bottom:3px solid {ACCENT}}}#site-bar a{{color:{ACCENT}}}#site-bar nav.site{{display:flex;"
    "gap:1rem}@media print{#site-bar{display:none}}body.printing #site-bar{display:none}"
    + away("#site-bar")
    + "</style>"
)


# On a phone (spec v2, section 14) the bar is the map's header instead, 52px high: a back
# arrow to the step before the map, the map's title with its place below, and the site's
# links behind a menu button. The map's own title row gives way to it (the map's job).
# Every rule is under #site-bar, because the map page has its own styles and not the
# site's; the menu opens over the map, above Leaflet's panes and controls, and above a
# route map's own header (z-index 1100), which comes after the bar and would cover it.
ICON = (
    '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 22 22" fill="none"'
    ' stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="{}"></path></svg>'
)
BACK_ICON, MENU_ICON = ICON.format("M13 5l-6 6 6 6"), ICON.format("M3 6h16M3 11h16M3 16h16")
MAP_HEADER_STYLE = (
    "<style>#site-bar .map-head,#site-bar .menu{display:none}"
    "@media (max-width:480px){#site-bar{height:52px;box-sizing:border-box;flex-wrap:nowrap;"
    "align-items:center;gap:4px;padding:0 4px 0 8px;position:relative;z-index:1200}"
    "#site-bar nav.crumbs,#site-bar nav.site{display:none}"
    "#site-bar .map-head{display:flex;align-items:center;gap:4px;flex:1 1 0;min-width:0}"
    "#site-bar .map-head a.back,#site-bar .menu summary{width:44px;height:44px;flex:none;"
    "display:inline-flex;align-items:center;justify-content:center;color:#14202b}"
    "#site-bar .map-head p{margin:0;min-width:0;font-size:16px;font-weight:700;line-height:1.2;"
    "white-space:nowrap;overflow:hidden;text-overflow:ellipsis}"
    "#site-bar .map-head p span{display:block;font-size:12px;font-weight:400;color:#55636e;"
    "overflow:hidden;text-overflow:ellipsis}"
    "#site-bar .menu{display:block}#site-bar .menu summary{list-style:none;cursor:pointer}"
    "#site-bar .menu summary::-webkit-details-marker{display:none}"
    "#site-bar .visually-hidden{position:absolute;width:1px;height:1px;overflow:hidden;"
    "clip:rect(0 0 0 0);white-space:nowrap}"
    "#site-bar .menu[open] .site-menu{position:absolute;left:0;right:0;top:100%;"
    f"display:flex;flex-direction:column;background:#fff;border-bottom:3px solid {ACCENT};"
    "box-shadow:0 6px 12px rgba(0,0,0,.12)}"
    "#site-bar .site-menu a{padding:12px 20px;font-size:16px;border-top:1px solid #d0d7d4}}"
    "</style>"
)


def _map_head(trail: Trail, links: str) -> str:
    """The bar's phone form (``MAP_HEADER_STYLE``): back to the step before the map, the
    map's title (the trail's last step) with the city below it, and the menu."""
    title = trail[-1][0] if trail else ""
    back_label, back = (trail[-2][0], trail[-2][1]) if len(trail) > 1 else ("Home", None)
    place = trail[0][0] if len(trail) > 1 else ""
    city = f"<span>{e(place)}</span>" if place else ""
    arrow = (
        f'<a class="back" href="{e(back)}" aria-label="Back to {e(back_label)}">{BACK_ICON}</a>'
        if back
        else ""
    )
    menu = _menu(links, f'{MENU_ICON}<span class="visually-hidden">Menu</span>')
    return f'<div class="map-head">{arrow}<p>{e(title)}{city}</p></div>{menu}'


SLOT = '<div id="site-bar"></div>'


def _coordinate(value: Any) -> TypeGuard[float]:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _covers(crash_map: Path) -> list[list[float]] | None:
    """The south-west and north-east corners of the crashes a crash map holds; ``None``
    where its table of crashes cannot be read."""
    rows = [
        row
        for row in _map_rows(crash_map.read_text()) or []
        if _coordinate(row.get("lat")) and _coordinate(row.get("lon"))
    ]
    if not rows:
        return None
    lats, lons = [row["lat"] for row in rows], [row["lon"] for row in rows]
    return [[min(lats), min(lons)], [max(lats), max(lons)]]


def host_links(crash_map: Path, address: str, city: str, modes: bool = False) -> str:
    """The block of links a walkbike-routes map reads from the site's bar to link its
    places to the city's crash map (walkbike-routes docs/site-export.md, "Links to a
    crash map"): ``address`` is the crash map's address from the route map, and
    ``covers`` the corners of the crashes the map holds, left out when its table of
    crashes cannot be read. The crash map opens on a ``#lat,lng,zoom`` view, which the
    route map fills in for each place. ``popups`` is the address of the crash map's
    pop-ups for the route map's crash layers (``route_popups``), when there are some;
    ``popups_by_mode``, ``covers_by_mode`` and ``lists`` add the walking map's.
    With ``modes``, for a city with a walking map, the addresses hold ``{mode}``, which a
    route map fills in with "biking" or "walking", if it can (``fills_mode``)."""
    at = "#{mode}" if modes else ""
    entry: dict[str, Any] = {
        "area": address + at,
        "place": address + (at + "," if modes else "#") + "{lat},{lng},{zoom}",
        "label": f"{city} crash map",
    }
    if covers := _covers(crash_map):
        entry["covers"] = covers
    # The crash map's pop-ups for the route map's crash layers, beside the crash map
    # (``route_popups``), when the build has written them.
    if crash_map.with_name(route_popups.FILE).is_file():
        entry["popups"] = posixpath.join(posixpath.dirname(address), route_popups.FILE)
    # The same by the way of getting about, and the short lists, which route maps made
    # before them pass over (plans/route-map-popups.md).
    here = {
        mode: crash_map.with_name(name)
        for mode, name in route_popups.FILES.items()
        if crash_map.with_name(name).is_file()
    }
    if here:
        entry["popups_by_mode"] = {
            mode: posixpath.join(posixpath.dirname(address), path.name)
            for mode, path in here.items()
        }
        entry["covers_by_mode"] = {
            mode: covers
            for mode in here
            if (covers := _covers(crash_map.with_name(route_popups.MAPS[mode])))
        }
    if crash_map.with_name(route_popups.LISTS_FILE).is_file():
        entry["lists"] = posixpath.join(posixpath.dirname(address), route_popups.LISTS_FILE)
    # Nothing in the block, a city's name included, can close the script tag.
    text = json.dumps({"crash_map": entry}).replace("</", "<\\/")
    return f'<script type="application/json" id="host-links">{text}</script>'


def crash_links(address: str, city: str) -> str:
    """A route map's link to its city's crash map at ``address`` (the one its
    ``host_links`` name), for the bar: first among the site's links, so first in a
    phone's menu (issue #314). The bar has no button of its own for it (Geoff,
    2026-12-21: not needed once the route map's crash pop-ups link to the crash map)."""
    return f'<a class="crash-map" href="{e(address)}">{e(city)} crash map</a>'


def add_bar(
    page: Path,
    up: str,
    trail: Trail,
    insert: bool = False,
    guide: bool = False,
    section: str = "",
    extra: str = "",
    crash_map: str = "",
) -> None:
    """Put the site's bar (breadcrumbs, then the site's links) at the top of a map page;
    ``guide`` when the site has a guide to using it, its link opening at ``section``
    when one is given. ``extra`` goes at the end of the bar (a route map's
    ``host_links``). ``crash_map`` is the link ``crash_links`` makes, for a route map: it
    goes before the site's links.

    A walkbike-routes map leaves an empty ``<div id="site-bar"></div>`` for it and
    lays out around it; the bar goes inside. A page without one gets the bar after
    ``<body>`` only when ``insert`` says its layout makes room (the crash map does);
    otherwise, like an export written before the slot, it is left as it is.
    """
    text = page.read_text()
    links = crash_map + _links(up, guide, section=section)
    inner = (
        f"{BAR_STYLE}{_font_face(up)}{MAP_HEADER_STYLE}{_crumbs(up, trail)}"
        f'<nav class="site">{links}</nav>'
        # On a phone the control sits beside the menu, at the right of the map's bar.
        + _map_head(trail, links).replace(
            '<details class="menu"', share.SLOT + '<details class="menu"', 1
        )
        + extra
    )
    if text.count(SLOT) == 1:
        text = text.replace(SLOT, f'<div id="site-bar">{inner}</div>', 1)
    elif SLOT in text:
        raise ValueError(f"{page}: more than one slot for the site's bar")
    elif insert:
        if text.count("<body>") != 1:
            raise ValueError(f"{page}: no single <body> tag to put the site's bar after")
        text = text.replace("<body>", f'<body><div id="site-bar">{inner}</div>', 1)
    else:
        return
    page.write_text(text)


# The site's own page on the crash model, and its section on the unusual corners: the
# crash map's links to the model's write-up (``links.MODEL_DOC``, on GitHub) go there.
# Each is (the link on the map, the section's id on the site's page, or None for the page).
MODEL_PAGE = "risky-intersections"
# The section was renamed twice (#132, then "intersections" for "corners" in December
# 2026); the write-up keeps an anchor with each old id, so the link of a map made before
# either renaming and the one a map makes now all go there.
MODEL_LINKS = [
    (
        f'href="{links.MODEL_DOC}#56-more-crashes-than-similar-intersections"',
        "more-crashes-than-similar-intersections",
    ),
    (
        f'href="{links.MODEL_DOC}#56-more-crashes-than-similar-corners"',
        "more-crashes-than-similar-intersections",
    ),
    (
        f'href="{links.MODEL_DOC}#56-corners-with-unusually-many-crashes"',
        "more-crashes-than-similar-intersections",
    ),
    (f'href="{links.MODEL_DOC}"', None),
]


def local_model_links(page: Path, up: str, source: str) -> None:
    """Point a crash map's links to the model's technical write-up at the site's
    page on it, which a reader who is not a statistician can follow; that page
    links on to the write-up.  ``source`` is that page's Markdown: a link to a
    section that the page, as published, has no heading id for keeps going to
    the write-up (the ids are read from the page as rendered, as for the guide)."""
    _local_links(page, up, MODEL_PAGE, MODEL_LINKS, source)


# The site's page on how the crash map is made, and the crash map's links to its source
# on GitHub (``links.CRASH_DOC``): the key's link to the worked example, from a crash's
# report to its diagram.
CRASH_PAGE = "crashes"
CRASH_LINKS = [
    (f'href="{links.CRASH_DOC}#a-worked-example"', "a-worked-example"),
    (f'href="{links.CRASH_DOC}"', None),
]


def local_crash_links(page: Path, up: str, source: str) -> None:
    """Point a crash map's links to the crash map's method page on GitHub at the
    site's copy of that page, as ``local_model_links`` does for the model's."""
    _local_links(page, up, CRASH_PAGE, CRASH_LINKS, source)


def _local_links(
    page: Path, up: str, name: str, pairs: Sequence[tuple[str, str | None]], source: str
) -> None:
    """Replace each link in ``pairs`` (the link on the map, the section's id on the
    site's page ``name``, or None for the page) with one to the site's page, if the
    page as rendered from ``source`` has that section."""
    text = page.read_text()
    ids = set(re.findall(r'<h[1-6] id="([^"]+)"', _render(source)))
    for old, section in pairs:
        if section is None or section in ids:
            to = f"methods/{name}.html" + (f"#{section}" if section else "")
            text = text.replace(old, f'href="{up}{to}"')
    page.write_text(text)


class _Head(HTMLParser):
    """A page's head, read as a browser reads it: where it ends (``end``, the place of
    its ``</head>`` in the text, or ``None`` for a page with none), whether it names
    an icon (``icon``: a ``<link>`` whose ``rel`` has the word ``icon``, as in "icon" or
    "shortcut icon"), where its ``<title>``'s text is (``title``: its start and end in the
    text, or ``None``) and whether it has a ``<meta name="description">``
    (``described``).

    A pattern over the text would take a ``</head>`` written in one of the head's
    scripts for its end, and a link in a comment or a script, or the word in another
    attribute or in a name such as ``stylesheet`` or ``apple-touch-icon``, for an icon;
    so too a title or a description written in a script or a comment.
    """

    def __init__(self, text: str) -> None:
        super().__init__()
        self.end: int | None = None
        self.icon = False
        self.title: tuple[int, int] | None = None
        self.described = False
        self._title_from: int | None = None
        self._lines = [0]
        for line in text.split("\n")[:-1]:
            self._lines.append(self._lines[-1] + len(line) + 1)
        self.feed(text)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.end is not None:
            return
        named = dict(attrs)
        if tag == "link" and "icon" in (named.get("rel") or "").lower().split():
            self.icon = True
        elif tag == "meta" and (named.get("name") or "").strip().lower() == "description":
            self.described = True
        elif tag == "title" and self.title is None and self._title_from is None:
            self._title_from = self._at() + len(self.get_starttag_text() or "")

    def _at(self) -> int:
        line, column = self.getpos()
        return self._lines[line - 1] + column

    def handle_endtag(self, tag: str) -> None:
        if tag == "title" and self._title_from is not None and self.title is None:
            self.title = (self._title_from, self._at())
        if tag == "head" and self.end is None:
            self.end = self._at()


# What makes a copied route map look and behave as part of the site. Its links take
# the site's colour, where the page leaves them the browser's blue and purple; the
# map's own buttons and tabs, which the page colours itself, keep theirs. A link the
# page opens in a new tab stays in this one when it leads to a page of the site (the
# guide, the methods), so that Back returns to the map; one that leaves the site still
# opens its own tab. The page draws its links as it goes, so the tab is settled at
# the click, not once on loading.
MAP_DRESS = (
    "<style>a,.leaflet-container .leaflet-control-attribution a,"
    f".leaflet-container .leaflet-popup-content a{{color:{ACCENT}}}</style>"
    '<script>document.addEventListener("click",function(e){'
    'var a=e.target&&e.target.closest?e.target.closest("a[target=_blank]"):null;'
    'if(a&&a.origin===location.origin)a.removeAttribute("target");},true);</script>'
)


# What a shared link to a route map says about it.
ROUTE_MAP_DESCRIPTION = (
    "A map of walking and biking routes and how stressful their streets are, from the"
    " walkbike-routes model."
)


def _site_head(text: str, head: _Head, site: Site, up: str, described: str) -> str:
    """A copied map's page with the site's name after its title, and where its head
    ends a description unless it has one, share tags (``share_tags``) and the site's
    icons (``_icons``; the icon itself only if it names none)."""
    if head.end is None:
        return text
    span = head.title
    title = html.unescape(text[span[0] : span[1]]).strip() if span else ""
    tags = "" if head.described else f'<meta name="description" content="{e(described)}">'
    if title:
        tags += share_tags(site, title, "" if head.described else described)
    text = text[: head.end] + tags + _icons(up, not head.icon) + text[head.end :]
    if span and title and not title.endswith(f" | {site.title}"):
        text = text[: span[0]] + e(f"{title} | {site.title}") + text[span[1] :]
    return text


def dress_map(page: Path, up: str, site: Site | None = None) -> None:
    """Make a copied route map look and behave as part of the site (``MAP_DRESS``), and
    give it the site's icon if it names none. They go at the end of the page's head,
    after its own styles; a page with no head is left as it is. With ``site``, it is
    named, described and given share tags as a page of the site (``_site_head``)."""
    text = page.read_text()
    head = _Head(text)
    if head.end is None:
        return
    text = text[: head.end] + MAP_DRESS + text[head.end :]
    if site is None:
        icon = "" if head.icon else f'<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">'
        text = text[: head.end] + icon + text[head.end :]
    else:
        text = _site_head(text, head, site, up, ROUTE_MAP_DESCRIPTION)
    page.write_text(text)


# The crash map's links take the site's colour once it is published; on its own (a
# report's map) it keeps its blue.
# The meta tag that gives the crash map the site's name for its tab (movement_map.html).
CRASH_MAP_SITE = "crash-map-site"
CRASH_MAP_DRESS = f"<style>:root{{--link:{ACCENT}}}</style>"


def dress_crash_map(
    page: Path,
    site: Site,
    city: str,
    crashes: str = "bike",
    up: str = "../",
    records: str = "the TIMS and CCRS crash records",
) -> None:
    """Make a published crash map of ``city`` a page of the site: the site's name after
    its title, a description and share tags (``share_tags``), the site's icons and the
    site's link colour (``CRASH_MAP_DRESS``), at the end of its head after its own
    styles. ``up`` leads to the site's root. A page with no head is left as it is."""
    text = page.read_text()
    head = _Head(text)
    if head.end is None:
        return
    described = f"A map of the {crashes} crashes police recorded in {city}, from {records}."
    # The map names the site after its own title in the browser's tab, as it redraws.
    named = f'<meta name="{CRASH_MAP_SITE}" content="{e(site.title)}">'
    text = text[: head.end] + named + CRASH_MAP_DRESS + text[head.end :]
    page.write_text(_site_head(text, head, site, up, described))


def add_experimental_maps(site: Site, out: Path) -> None:
    """Copy each experimental place's two maps (``experimental.held``) into the site, with
    the site's bar and tags. They are outside the Bay Area, so they carry the site's name
    alone, without the area its title names or its picture of an intersection there."""
    assert site.experimental is not None
    plain = replace(
        site, title=forwarding.NAME, share=site.share and replace(site.share, image="", alt="")
    )
    for entry in experimental.held(site.experimental):
        for crashes, name in experimental.MAPS.items():
            page = out / experimental.place(entry) / name
            source = experimental.source(site.root, entry, name)
            experimental.check_header(source)
            _copy(source, page)
            trail: list[tuple[str, str | None]] = [
                (experimental.TITLE, "../index.html"),
                (entry["name"], None),
            ]
            add_bar(page, "../../", trail, insert=True, guide=bool(site.guide))
            records = "public crash records. An early draft that nobody local has fully checked"
            dress_crash_map(page, plain, entry["name"], crashes, "../../", records)
            if crashes == "bike" and MODEL_PAGE in methods(site):
                local_model_links(page, "../../", methods(site)[MODEL_PAGE][1])
            if crashes == "bike" and CRASH_PAGE in methods(site):
                local_crash_links(page, "../../", methods(site)[CRASH_PAGE][1])


MAP_DATA_BLOCK = re.compile(r'<script id="map-data">\s*const D=')


def retarget_map(site: Site, page: Path, here: str, names: Mapping[str, str]) -> None:
    """Point a copied route map's own links at the site: its guide and method links
    (``docs`` in its data block) at the site's copies, and its Destination menu
    (``pages[].href``) at the names the site gives the study's maps. ``names`` is
    the export's file name to the site's, for every map of the study published.

    A map without a data block, written before it had one, is left as it is.
    """
    text = page.read_text()
    found = MAP_DATA_BLOCK.search(text)
    if found is None:
        return
    data, end = json.JSONDecoder().raw_decode(text, found.end())
    if not isinstance(data, dict):
        raise ValueError(f"{page}: the map's data block is not an object")
    docs = data.get("docs")
    if isinstance(docs, dict):
        data["docs"] = {
            k: localise(site, v, here) if isinstance(v, str) else v for k, v in docs.items()
        }
    for entry in data.get("pages") or []:
        href = entry.get("href")
        if href is None:  # the page itself
            continue
        if href not in names:
            raise ValueError(f"{page}: its Destination menu opens {href!r}, which the site lacks")
        entry["href"] = names[href]
    # As in any script: "</" written so that no string in it can end the block.
    block = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page.write_text(text[: found.end()] + block + text[end:])


def destination_maps(study: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Each destination's own map in a routes export: (name, file in the export, file on the site).

    The export lists them as ``files.destinations``, destination id to file; only ids
    it also names under ``destinations`` are shown, in that order. A study of one
    destination has none: its joint map is already that destination's.
    """
    files = study.get("files", {}).get("destinations") or {}
    if len(study.get("destinations", [])) < 2:
        return []

    def site_name(id_: str) -> str:
        # Never the joint map's name or a folder's index page.
        slug = _slug(id_)
        return f"destination-{slug}.html" if slug in ("map", "index") else f"{slug}.html"

    maps = [
        (str(d.get("name") or d["id"]), Path(str(files[d["id"]])).name, site_name(str(d["id"])))
        for d in study.get("destinations", [])
        if d.get("id") in files
    ]
    # Two ids that come to one name (Elm_School and elm-school, or map and
    # destination-map) would have one map copied over the other.
    taken: dict[str, str] = {}
    for name, _, page_name in maps:
        if page_name in taken:
            raise ValueError(
                f"{study.get('_folder', 'a routes export')}/site.json: {taken[page_name]!r} and"
                f" {name!r} would both be published as {page_name}"
            )
        taken[page_name] = name
    return maps


# What a study's links call its destinations when they are all of one kind.
PLURALS = {"school": "schools", "station": "stations"}


def _noun(study: dict[str, Any]) -> str:
    """What a study's destinations are, for its links: schools, stations, or
    destinations when they are of several kinds or another kind."""
    kinds = {d.get("kind") for d in study.get("destinations", [])}
    only = kinds.pop() if len(kinds) == 1 else None
    return PLURALS.get(str(only), "destinations")


def _study_kinds(studies: Sequence[dict[str, Any]]) -> list[str]:
    """The kinds of trip a city's studies cover, in a fixed order: "schools",
    "stations", then "other" for any study of another or of mixed kinds."""
    nouns = {_noun(study) for study in studies}
    kinds = [n for n in ("schools", "stations") if n in nouns]
    return kinds + (["other"] if nouns - {"schools", "stations"} else [])


def _route_links(study: dict[str, Any], slug: str) -> str:
    """The study's map link, then its destinations' own maps when it has them."""
    maps = destination_maps(study)
    button = f'<p><a class="button" href="routes-{slug}/map.html">Open the route map</a></p>'
    if not maps:
        return button
    noun = _noun(study)
    items = "".join(
        f'<li><a href="routes-{slug}/{page}">{e(name)}</a></li>'
        for name, _, page in sorted(maps, key=lambda m: m[0].casefold())
    )
    return (
        button + f"<details><summary>Routes to each of the {noun} ({len(maps)})</summary>"
        f'<ul class="places">{items}</ul></details>'
    )


# The walking map, beside the crash map it is switched to and from (``report.walking``).
WALKING_MAP: str = route_popups.WALKING_MAP


def fills_mode(page: Path) -> bool:
    """Whether a route map fills ``{mode}`` in: exports before the Biking and Walking switch
    leave it in the address, and the crash map then opens away from the place asked for."""
    return page.is_file() and r"\{mode\}" in page.read_text()


def walking_map(city: City, folder: Path) -> bool:
    """Copy the city's walking map, if it has one, beside its published crash map.  The two
    are published together: one with a switch to a page that is not there is refused."""
    source = found(city, WALKING_MAP)
    switched = 'const BWHERE="biking"' in (folder / "crash-map.html").read_text()
    if switched != (source is not None):
        raise ValueError(
            f"{city.name}: the crash map {'has' if switched else 'lacks'} the switch to a walking"
            f" map, and the walking map is {'there' if source else 'missing'}: draw both again"
            " (report map with --other-ranking, and with --walking)"
        )
    if source is not None:
        if 'const BWHERE="walking"' not in source.read_text():
            raise ValueError(
                f"{city.name}: the walking map lacks the switch back to the crash map: draw it"
                " again (report map --walking, with --other-ranking)"
            )
        _copy(source, folder / WALKING_MAP)
    return switched


def _copy(source: Path, target: Path) -> None:
    if not source.is_file():
        raise ValueError(f"missing file for the site: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def page_path(rel: str) -> str:
    """The path Cloudflare Pages serves the file ``rel`` at: it drops ``.html``, and serves
    a folder's ``index.html`` at the folder (asking for either name redirects there)."""
    path = rel.removesuffix(".html")
    if path == "index" or path.endswith("/index"):
        path = path.removesuffix("index")
    return path


def address(url: str, rel: str) -> str:
    """Where Cloudflare Pages serves the file ``rel`` (``page_path``) of the site at ``url``."""
    return f"{url}/{quote(page_path(rel))}"


def sitemap(out: Path, url: str) -> str:
    """The site's pages for search engines (sitemaps.org): each page's address, as
    ``add_addresses`` names it, but not the page for a missing address or a report's."""
    pages = sorted(
        address(url, rel)
        for rel in (page.relative_to(out).as_posix() for page in out.rglob("*.html"))
        if rel != "404.html" and not private_page(rel)
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{e(page)}</loc></url>\n" for page in pages)
        + "</urlset>\n"
    )


def private_page(rel: str) -> bool:
    """Whether the page at ``rel`` is a city's report (``<city>/report/``, wherever the
    city's folder is: the report, the
    residents' version, the briefing and the slides). Reports are made for a local build
    only and are never on the public site, so no page gives an address there for one."""
    return "report" in PurePosixPath(rel).parts[1:-1]


def add_addresses(out: Path, url: str) -> None:
    """Give every page a ``<link rel="canonical">`` naming its address under ``url``,
    and a page with share tags (``share_tags``) its ``og:url``.

    The link goes first in the page's head, or straight after ``<html>`` on a page
    that leaves the head's tags out, where a browser still reads it as part of the
    head.  The page for a missing address is served at any address, so it gets none, and
    a report has no address on the site (``private_page``).
    """
    for page in sorted(out.rglob("*.html")):
        rel = page.relative_to(out).as_posix()
        if rel == "404.html" or private_page(rel):
            continue
        text = page.read_text()
        if CANONICAL.search(text):
            raise ValueError(f"{rel} already names a canonical address")
        tag = HEAD.search(text) or HTML.search(text)
        if tag is None:
            raise ValueError(f"{rel} has no <head> or <html> tag to put its address after")
        link = f'<link rel="canonical" href="{e(address(url, rel))}">'
        if OG_TITLE in text:  # a page with share tags names its own address in them too
            link += f'<meta property="og:url" content="{e(address(url, rel))}">'
        page.write_text(text[: tag.end()] + link + text[tag.end() :])


def _told(said: str, text: str, subject: str = "") -> str:
    """The page with ``said`` in its head as its message to city staff, if any."""
    tag = share.letter_tag(said, subject)
    return text.replace("</head>", tag + "</head>", 1) if said else text


def add_share(out: Path, url: str) -> None:
    """Put the share control (``share``) in every page that leaves a slot for it, with
    the page's address under ``url`` for its QR code. The page for a missing address is
    served at any address, so it gets no control, and a report has no public address to
    share (``private_page``), so it gets none either."""
    for page in sorted(out.rglob("*.html")):
        rel = page.relative_to(out).as_posix()
        text = page.read_text()
        # A page may hold the on-page link to the message to city staff alone (ET-02).
        if share.SLOT not in text and share.STAFF_SLOT not in text:
            continue
        if rel == "404.html" or private_page(rel):
            filled = text.replace(share.SLOT, "").replace(share.STAFF_SLOT, "")
        else:
            filled = share.fill(text, address(url, rel) if url else "")
        page.write_text(filled)


def empty(out: Path) -> None:
    """Empty ``out`` for a new build, refusing a folder this build did not make."""
    if out.exists() and any(out.iterdir()):
        if not (out / MARKER).exists():
            raise ValueError(f"{out} has files the site build did not make; choose an empty folder")
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / MARKER).write_text("made by python -m bike_safety_ca.site\n")


def city_report_page(
    site: Site, city: City, out: Path, thumbnails: bool
) -> tuple[str, dict[str, str]]:
    """The city's printable report (``site/city_report.py``) from its facts, with a
    picture of the crash map at each listed place. Taken before the map is dressed for
    the site, so the pictures show the map alone. With it, the residents' version and
    its counts (``site/advocate_report.py``) by their names in the report's folder, for
    a city ``config/reports/advocate.yaml`` lists."""
    from bike_safety_ca.actions import changes_on, report_edits
    from bike_safety_ca.actions import facts as action_facts
    from bike_safety_ca.actions import narrative as nv
    from bike_safety_ca.site import advocate_report, city_report, findings_deck

    held = action_facts.facts(
        city,
        changes=action_facts.street_changes(site.changes, city.id),
        local=action_facts.local_facilities(site.local, city.id),
    )
    held["plan_lines"] = plan_lines(site, city, held)
    more = patterns.totals(site.repo / patterns.TOTALS) if site.repo else {}
    held["compared"] = patterns.report(city_patterns(site), more, city.id, city.name)
    # Whole addresses, as the reports' other links are: copies of them are passed on.
    held["site_folder"] = site.layout.at(city.id)  # where the reports' links find the city
    corners = kind_corners(site, city, f"{city_report.SITE}/{held['site_folder']}/")
    numbers = {x["id"]: x.get("place") for x in held["entries"]}  # a place can hold two of them
    places: dict[what_helps.Place, str] = {
        (k["name"], (float(k["lat"]), float(k["lon"]))): str(place)
        for k in held.get("crash_kinds") or []
        if (place := numbers.get(k.get("entry")))
    }
    told = city_patterns(site), city.id, city.name
    held["helps"] = {
        "staff": what_helps.report(*told, corners, places, table=bool(held["compared"])),
        "residents": what_helps.report(*told, corners, places, residents=True),
        "briefing": what_helps.briefing(*told),
    }
    # Every list the city's changed corners come from, not ``changes.yaml`` alone.
    if site.repo:
        lists = change_files.of(city.name, site.repo / change_files.STREETS)
        changes_on.attach(held, [x for x in change_files.items(lists) if x.get("city") == city.id])
    # A plan not yet adopted (``draft: true`` in plan_sources.yaml) is called a draft in
    # all three reports, whether or not saved items of its edition were matched: an
    # unverified edition is never taken as adopted.
    listed = nv.plan_sources(site.repo / nv.PLAN_SOURCES, city.id) if site.repo else None
    held["plan_draft"] = bool((listed or {}).get("draft"))
    held["plan_name"] = (listed or {}).get("name")
    pictures = {}
    (out / city.id / "report").mkdir(parents=True, exist_ok=True)
    for entry in held["entries"]:
        first = entry["corners"][0]
        name = f"{entry['id'].replace('.', '-')}.webp"
        if thumbnails and small_map(
            out / city.id / "crash-map.html",
            out / city.id / "report" / name,
            # With the margin where a crash counted there is beyond the city line, so
            # the picture shows every crash the report counts (#1 Homestead Road), and
            # the city line drawn to be read there, its sides named.
            view=city_report.picture(entry) + city_report.view(first["lat"], first["lon"]),
            window=city_report.WINDOW,
            size=city_report.PICTURE,
        ):
            pictures[entry["id"]] = name
    # A browser that took some pictures and not others leaves a gap in the printed
    # report; no pictures at all means no browser, and the report goes without them.
    missing = [x["name"] for x in held["entries"] if x["id"] not in pictures]
    if pictures and missing:
        raise SystemExit(f"{city.name} report: no picture of {'; '.join(missing)}")
    # The title band's map: the city's stand-out corners, as the crash map shows them,
    # numbered as the report numbers its places. A map made before it could (no
    # ``REPORT_MARKS``) would number the site's list under the report's key: none then.
    crash_map = out / city.id / "crash-map.html"
    banded = crash_map.exists() and "REPORT_MARKS" in crash_map.read_text()
    if not banded and pictures:
        print(
            f"{city.name} report: no map at the top; rebuild its crash map to number the report's places"
        )
    if (
        pictures
        and banded
        and report_picture(
            out / city.id / "crash-map.html",
            out / city.id / "report" / "stand-out-map.webp",
            held,
        )
    ):
        pictures[city_report.BAND_MAP] = "stand-out-map.webp"
    credits = [CRASH_CREDIT, OSM_CREDIT]
    # The two-page briefing beside the report (#303): printed to a PDF where a browser
    # is at hand (``print_briefing``), else offered as the page that prints to it.
    printing = thumbnails and can_print()
    # While the reports are drafts, each asks for comments at the site's address.
    draft = site.contact if site.reports_draft else None
    edits = (
        report_edits.load(held, (site.narratives or site.repo / NARRATIVES) / city.id, site.repo)
        if site.repo
        else None
    )
    # One reporting caution on every report, the city page's sentence; the department's
    # detail is on the city's page. The briefing says it in its own short line, as it
    # always has, so its two pages keep every part they had (the full reports carry it
    # in its block, ``with_caution``).
    caution = reporting_caution(city)
    brief_body = city_report.briefing(
        held,
        site.built,
        credits,
        edits,
        [caution] if caution else [],
        draft=draft,
        pictures=pictures,
        details=not city.hold_brief_details,
        links=SOURCE_LINKS,
    )
    if not printing:  # no print to fit it to: the briefing as it always fits
        brief_body = city_report.plain(brief_body)
    brief = shell(
        site,
        f"{city.name}: two-page briefing",
        brief_body,
        depth=2,
        trail=[(city.name, "../index.html"), ("Report", "index.html"), ("Briefing", None)],
        kind="report",
    )
    body = city_report.body(
        held,
        site.built,
        pictures,
        has_routes=bool(route_studies(city)),
        # The crash and street credits; the routes studies' many sources are on
        # the city's page, which the report names, so the two pages print in full.
        credits=credits,
        # The edits apply with or without the writer's passages.
        narrative=edits,
        briefing_link=briefing_pdf(city) if printing else city_report.BRIEFING,
        draft=draft,
        links=SOURCE_LINKS,
    )
    staff = shell(
        site,
        f"{city.name}: places to start",
        with_caution(body, city),
        depth=2,
        trail=[(city.name, "../index.html"), ("Report", None)],
        kind="report",
    )
    # The same findings as slides (``site/findings_deck.py``), each of the first places
    # with its crashes drawn as collision diagrams, where a browser takes the pictures.
    slides_folder = out / city.id / "report" / findings_deck.FOLDER
    diagrams: dict[str, str] = {}
    for entry in findings_deck.shown(held) if pictures else []:
        name = findings_deck.DIAGRAM.format(entry["id"].replace(".", "-"))
        slides_folder.mkdir(parents=True, exist_ok=True)
        if small_map(
            out / city.id / "crash-map.html",
            slides_folder / name,
            view=findings_deck.diagram_view(entry),
            window=findings_deck.DIAGRAM_WINDOW,
            size=findings_deck.DIAGRAM_SIZE,
        ):
            diagrams[entry["id"]] = name
    slides = findings_deck.page(
        site,
        held,
        pictures,
        diagrams,
        briefing_pdf(city) if printing else city_report.BRIEFING,
        credits,
        draft=draft is not None,
        links=SOURCE_LINKS,
        caution=reporting_caution(city),
        said=findings_deck.keys(
            out / city.id / "crash-map.html",
            [x for x in findings_deck.shown(held) if x["id"] in diagrams],
        ),
    )
    slides_page = f"{findings_deck.FOLDER}/index.html"
    who = (
        advocate_report.contacts(site.repo / advocate_report.CONTACTS, city.id)
        if site.repo
        else None
    )
    if not who or site.repo is None:
        return staff, {city_report.BRIEFING: brief, slides_page: slides}
    folder = (site.narratives or site.repo / NARRATIVES) / city.id
    # PL-05: with the plan's saved items, the residents' report names the same places
    # and pages as each entry's plan line; the older plan check only without them.
    plans, source = (
        lined_plans(held["plan_lines"])
        if held.get("plan_lines")
        else (
            advocate_report.plan_refs(held, folder, site.repo),
            nv.plan_sources(site.repo / nv.PLAN_SOURCES, city.id),
        )
    )
    if source and held.get("plan_draft"):
        source = {**source, "draft": True}
    advocate = advocate_report.body(
        held,
        site.built,
        who,
        pictures,
        plans=plans,
        plan_source=source,
        credits=credits,
        draft=draft,
        links=SOURCE_LINKS,
        check=advocate_report.check(
            check_changes(site, city, "in this report"),
            site.contact,
            city.name,
            _city_address(site, city),
            # A whole address, as the report's other links have: copies of it are passed on.
            tell_root(site, f"{site.url}/" if site.url else "../../"),
        ),
    )
    return staff, {
        city_report.BRIEFING: brief,
        slides_page: slides,
        advocate_report.PAGE: shell(
            site,
            f"{city.name}: places to raise",
            with_caution(advocate, city),
            depth=2,
            trail=[(city.name, "../index.html"), ("For residents", None)],
            kind="report",
        ),
        advocate_report.COUNTS: advocate_report.counts_csv(held, CRASH_CREDIT),
    }


def lined_plans(
    lines: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], dict[str, Any] | None]:
    """The places the plan lines name, by id, each with the first page of its items, and
    the plan's name and address: what the residents' report's plan step lists."""
    plan = lines["plan"]
    source = {"name": plan.get("plan"), "url": plan.get("url")} if plan.get("plan") else None
    pages = {
        k: [int(m["page"]) for m in items if m.get("page")] for k, items in lines["entries"].items()
    }
    plans: dict[str, dict[str, Any]] = {
        key: {"page": min(found)} for key, found in pages.items() if found
    }
    # An item from a plan's project table has no page: its row (table and ID) is given.
    for key, items in lines["entries"].items():
        rows = [str(m["row"]) for m in items if m.get("row")]
        if key not in plans and rows:
            plans[key] = {"row": rows[0]}
    return plans, source


def plan_lines(site: Site, city: City, held: dict[str, Any]) -> dict[str, Any] | None:
    """What the city's own plan names at each listed place, from the plan's saved items
    (``plan_items``) and the confirmations in ``config/plans/plan_confirm.yaml``; None
    without saved items or a ranking."""
    import json

    import pandas as pd
    import yaml

    from bike_safety_ca import plan_items

    # PL-03: the items are data, under --root; the confirmations are config, beside
    # cities.yaml.
    if not site.plans:
        return None
    items = site.plans / f"{city.id.replace('-', '_')}_plan_items.json"
    ranking = city.folder / "ranking" / "intersection_ranking.csv"
    if not items.exists() or not ranking.exists():
        return None
    plan = json.loads(items.read_text())
    if plan.get("city") != city.id:
        raise SystemExit(f"{items} holds items for {plan.get('city')!r}, not {city.id!r}")
    sure = site.repo / "config" / "plans" / "plan_confirm.yaml" if site.repo else None
    confirm = (
        (yaml.safe_load(sure.read_text()) or {}).get(city.id, []) if sure and sure.exists() else []
    )
    fixes = site.repo / plan_items.CORRECTIONS if site.repo else None
    if fixes and fixes.exists():
        given = (yaml.safe_load(fixes.read_text()) or {}).get(city.id) or []
        plan["items"] = plan_items.corrected(plan["items"], given)
    found = plan_items.match(held, pd.read_csv(ranking), plan)
    lines = plan_items.report_lines(found, confirm)
    lines["plan"]["page_links"] = False
    # The plan's url as plan_sources.yaml gives it now (the saved items keep the one of
    # their extraction), and whether it opens the PDF itself, so page links name a page;
    # a source naming another edition of the plan leaves the saved url, without pages.
    listed = site.repo / plan_items.SOURCES if site.repo else None
    saved = lines["plan"]
    for source in (yaml.safe_load(listed.read_text()) or []) if listed and listed.exists() else []:
        # PL-04: only for the edition the items were read from, whose pages they give: the
        # same title is not enough (a revision can keep it), so the source must name the
        # PDF they were read from, still holding the bytes they were read from. That
        # edition is then cited by its title as plan_sources.yaml gives it now (a plan
        # adopted as drafted drops "draft" from its title without being read again).
        if source.get("city") == city.id and _same_pdf(
            site.plans.parent.parent, source.get("pdf"), saved
        ):
            saved["plan"] = source.get("name") or saved.get("plan")
            saved["url"] = source.get("url") or saved.get("url")
            saved["page_links"] = bool(source.get("page_links"))
    return lines


def _same_pdf(root: Path, pdf: object, saved: dict[str, Any]) -> bool:
    """Whether ``pdf`` (a plan source's path, under ``root``) is the file the saved items
    were extracted from: the same path, and still the bytes whose SHA-256 they record."""
    from bike_safety_ca import plan_items

    if not pdf or str(pdf) != saved.get("pdf") or not saved.get("pdf_sha256"):
        return False
    path = root / str(pdf)
    return path.is_file() and plan_items.sha256(path) == saved["pdf_sha256"]


def check_change_lists(site: Site) -> None:
    """Stop when a city's folder was not made from its street-change lists as they
    are now (``checks.change_files``), naming every such city: its changed corners would be
    ranked as if nothing had been done there. So does a crash map whose timelines were
    made from other lists. A map drawn before timelines were made from the lists only gets
    a warning: it says too little, nothing wrong, until it is next drawn."""
    folder = site.repo / change_files.STREETS if site.repo is not None else None
    # A config outside the repository has no lists (the repository's own file is tested for).
    if folder is None or not (folder / change_files.MAPPING).is_file():
        return
    lists = change_files.load(folder)
    wrong = [
        f"{city.name}: {city.folder / changed.FILE} {why}"
        for city in site.cities
        if (
            why := change_files.problem(city.folder / changed.FILE, city.id, lists.get(city.id, []))
        )
    ]
    for city in site.cities:
        drawn = found(city, "crash-map.html")
        if drawn is None:
            continue
        why = change_files.map_problem(drawn.read_text(), city.id, lists.get(city.id, []))
        if why and why.startswith(change_files.UNMARKED):
            logging.warning("%s: %s %s", city.name, drawn, why)
        elif why:
            wrong.append(f"{city.name}: {drawn} {why}")
        # The walking map has its own changed corners, by which changes count for people
        # walking; one with no ranking lists no corners to move.
        on_foot = found(city, WALKING_MAP)
        if on_foot is None:
            continue
        files, answers = lists.get(city.id, []), change_files.walking_answers(city.id, folder)
        if (city.folder / rough_change.WALKING_RANKING).is_file():
            made = city.folder / changed.WALKING_FILE
            if why := change_files.problem(made, city.id, files, answers):
                wrong.append(f"{city.name}: {made} {why}")
        if why := change_files.map_problem(on_foot.read_text(), city.id, files, answers):
            wrong.append(f"{city.name}: {on_foot} {why}")
        # Each of the two maps marks the other's list as well as its own.
        made_from = [city.folder / name for name in (changed.FILE, changed.WALKING_FILE)]
        for page in (drawn, on_foot):
            if why := change_files.decided_problem(page.read_text(), made_from):
                wrong.append(f"{city.name}: {page} {why}")
    if wrong:
        raise ValueError(
            "street changes: run checks.rough_change (with --walking too for a walking map), then the report step, again for\n  "
            + "\n  ".join(wrong)
        )


def build(site: Site, out: Path, thumbnails: bool = True, reports: bool = False) -> list[Path]:
    """Write the site to ``out`` and check it; returns the pages written. With
    ``reports``, also each city's printable report where cities.yaml switches it on."""
    _STATES.clear()  # one build's: the next reads the route studies again (SK-03)
    check_change_lists(site)
    empty(out)
    written: list[Path] = []

    def page(path: str, text: str) -> None:
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        written.append(target)

    for name in ("style.css", SEARCH_SCRIPT, HOME_SCRIPT, PICK_SCRIPT, CITY_SCRIPT, *ICONS, *FONTS):
        _copy(Path(str(resources.files("bike_safety_ca.site").joinpath(name))), out / name)
    vendor = resources.files("bike_safety_ca.report").joinpath("vendor")
    for name in LEAFLET:
        _copy(Path(str(vendor.joinpath(name))), out / "leaflet" / name)
    for address, source in _site_pictures(site).items():
        _copy(source, out / address)
    from bike_safety_ca.site import deck  # it imports this module

    decks: list[deck.CityDeck] = []  # each city's deck, for the site's own
    sketched: set[tuple[str, str]] = set()  # the corners the decks before have sketched
    pictured: dict[str, set[str]] = {}  # which of each city's two lists has its map
    shapes: dict[str, tuple[int, str]] = {}  # each city's deck: slides, cover picture
    for city in site.cities:
        crash_map = found(city, "crash-map.html")
        if crash_map is None:
            raise ValueError(f"{city.name}: no crash map in {city.folder}")
        _copy(crash_map, out / city.id / "crash-map.html")
        relist_map(out / city.id / "crash-map.html", city)
        walks = walking_map(city, out / city.id)
        if route_studies(city):  # the pop-ups its route maps' crash layers show
            route_popups.write(out / city.id / "crash-map.html")
            if walks:
                route_popups.write(out / city.id / WALKING_MAP, "walking")
        for name, source in pdfs(city).items():
            _copy(source, out / city.id / name)
        for study in route_studies(city):
            folder, target = study["_folder"], out / city.id / f"routes-{_slug(study['study'])}"
            files = study.get("files", {})
            if "map" not in files:
                raise ValueError(f"{folder}/site.json: names no map")
            for key in ("map", "report"):
                if key in files:
                    name = Path(files[key]).name  # never a path out of the export folder
                    _copy(folder / name, target / ("map.html" if key == "map" else "report.html"))
            for _, name, page_name in destination_maps(study):
                _copy(folder / name, target / page_name)
        # The picture on the city's page shows the map alone. The
        # crash map's is what the map opens on: all the city's crashes, whatever the
        # shape of the window, where a framing chosen for another shape could cut some.
        thumb = thumbnails and small_map(
            out / city.id / "crash-map.html",
            out / city.id / "crash-map.webp",
            window=CITY_WINDOW,
            size=CITY_MAP,
        )
        pictured[city.id] = {
            name
            for name, listed, drawn_on in (
                ("unusual", standout_places, "crash-map.html"),
                ("model", risky_places, "crash-map.html"),
                ("walking", walking_places, WALKING_MAP),
                ("model-walking", walking_risky_places, WALKING_MAP),
            )
            if thumb
            and (framed := top_maps.frame(listed(city)))
            and small_map(
                out / city.id / drawn_on,
                out / city.id / TOP_PICTURES[name],
                view=framed.view,
                window=top_maps.WINDOW,
                size=top_maps.SIZE,
            )
        }
        routes = {
            slug
            for slug in (_slug(s["study"]) for s in route_studies(city))
            if thumbnails
            and small_map(
                out / city.id / f"routes-{slug}" / "map.html",
                out / city.id / f"routes-{slug}" / "map.webp",
                window=CITY_WINDOW,
                size=CITY_MAP,
            )
        }
        # The city's slide deck (``site/deck.py``), its pictures taken before the map is
        # dressed for the site, so they show the map alone.

        shown = deck.facts(site, city, (out / city.id / "crash-map.html").read_text())
        on_foot_map = out / city.id / WALKING_MAP
        if walks:
            deck.add_walking(shown, site, city, on_foot_map.read_text())
        taken = set()
        if thumbnails:
            deck.pick_sketch(shown, out / city.id / "crash-map.html", sketched)
            taken = deck.pictures(
                out / city.id / "crash-map.html", out / city.id / deck.FOLDER, shown
            )
            views = deck.walking_views(shown)
            taken |= deck.pictures(on_foot_map, out / city.id / deck.FOLDER, shown, views)
        taken |= {deck.CRASH_SHOT} if thumb else set()
        taken |= {deck.ROUTES_SHOT + slug for slug in routes}
        if walks and shown.study and shown.study.slug in routes:
            on_routes = out / city.id / f"routes-{shown.study.slug}" / "map.html"
            views = deck.route_views(on_routes)
            taken |= deck.pictures(on_routes, out / city.id / deck.FOLDER, shown, views)
        slides = deck.page(site, city, shown, sorted(taken))
        page(f"{city.id}/{deck.FOLDER}/index.html", slides)
        count, cover = deck_shape(slides)
        # With no stand-out map on the deck's cover, the card shows the crash map's.
        shapes[city.id] = (
            count,
            (f"{deck.FOLDER}/{cover}" if cover else ("crash-map.webp" if thumb else "")),
        )
        decks.append(deck.CityDeck(city, shown, frozenset(taken)))
        report: str | None = None
        extra: dict[str, str] = {}
        if reports and city.report:
            report, extra = city_report_page(site, city, out, thumbnails)
        # After the previews, so they show the map alone.
        add_bar(
            out / city.id / "crash-map.html",
            "../",
            [(city.name, "index.html"), ("Crash map", None)],
            insert=True,
            guide=bool(site.guide),
            # The guide's walkthrough of the crash map, when it has one.
            section=CRASH_GUIDE if _in_guide(site, CRASH_GUIDE) else "",
        )
        dress_crash_map(out / city.id / "crash-map.html", site, city.name)
        if MODEL_PAGE in methods(site):
            local_model_links(out / city.id / "crash-map.html", "../", methods(site)[MODEL_PAGE][1])
        if CRASH_PAGE in methods(site):
            local_crash_links(out / city.id / "crash-map.html", "../", methods(site)[CRASH_PAGE][1])
        # The crash map's pop-ups link to the route studies with routes through the corner.
        route_links.add(out / city.id / "crash-map.html", study_links(out / city.id, city))
        rules = tell_root(site, "../")
        change_tips.add(out / city.id / "crash-map.html", site.contact, city.name, rules)
        # And its corners' pop-ups to the corners' own pages, on both maps.
        own_pages = corner_links.table(
            corner_pages.every(site, city, on_foot(city)), corner_pages.FOLDER
        )
        corner_links.add(out / city.id / "crash-map.html", own_pages, worth_looking(city, False))
        if walks:
            add_bar(
                out / city.id / WALKING_MAP,
                "../",
                [(city.name, "index.html"), ("Crash map", None)],
                insert=True,
                guide=bool(site.guide),
                # The guide's walkthrough of the crash map, when it has one.
                section=CRASH_GUIDE if _in_guide(site, CRASH_GUIDE) else "",
            )
            dress_crash_map(out / city.id / WALKING_MAP, site, city.name, "pedestrian")
            route_links.add(out / city.id / WALKING_MAP, study_links(out / city.id, city))
            change_tips.add(out / city.id / WALKING_MAP, site.contact, city.name, rules)
            corner_links.add(out / city.id / WALKING_MAP, own_pages, worth_looking(city, True))
        if route_studies(city):  # the listed corners its route maps read as they open
            route_popups.write_lists(out / city.id, own_pages)
        for study in route_studies(city):
            folder = out / city.id / f"routes-{_slug(study['study'])}"
            home = (city.name, "../index.html")
            maps = destination_maps(study)
            # What the map calls itself in its heading (``map_name``, added within version 1);
            # for an older export, a name of the site's own.
            joint = str(
                study.get("map_name")
                or (f"Routes to all {_noun(study)}" if maps else study["study"])
            )
            # Every city has a crash map (checked above), so its route maps link to it.
            crashes = host_links(
                out / city.id / "crash-map.html",
                "../crash-map.html",
                city.name,
                modes=(out / city.id / WALKING_MAP).is_file() and fills_mode(folder / "map.html"),
            )
            # The same crash map, a link of its own in the bar of every map of the study.
            to_crashes = crash_links("../crash-map.html", city.name)
            add_bar(
                folder / "map.html",
                "../../",
                [home, (joint, None)],
                guide=bool(site.guide),
                extra=crashes,
                crash_map=to_crashes,
            )
            for name, _, page_name in maps:
                add_bar(
                    folder / page_name,
                    "../../",
                    [home, (joint, "map.html"), (name, None)],
                    guide=bool(site.guide),
                    extra=crashes,
                    crash_map=to_crashes,
                )
            names = {Path(study["files"]["map"]).name: "map.html"}
            names.update({source: page_name for _, source, page_name in maps})
            for page_name in names.values():
                retarget_map(site, folder / page_name, folder.relative_to(out).as_posix(), names)
                dress_map(folder / page_name, "../../", site)
        if report is not None:
            page(f"{city.id}/report/index.html", report)
            for name, text in extra.items():
                if name.endswith(".html"):
                    page(f"{city.id}/report/{name}", text)
                else:  # a download beside the pages, not a page to check
                    (out / city.id / "report" / name).write_text(text, encoding="utf-8")
        # The briefing's PDF beside it, where a browser can print it; else its page,
        # which prints the same.
        from bike_safety_ca.site import city_report

        briefing = ""
        if report is not None and (out / city.id / "report" / city_report.BRIEFING).is_file():
            briefing = f"report/{city_report.BRIEFING}"
            if thumbnails and can_print():
                print_briefing(out / city.id / briefing, briefing_pdf(city))
                briefing = f"report/{briefing_pdf(city)}"
        # The residents' version, where the city has one (config/reports/advocate.yaml).
        from bike_safety_ca.site import advocate_report

        residents = ""
        if report is not None and (out / city.id / "report" / advocate_report.PAGE).is_file():
            residents = f"report/{advocate_report.PAGE}"
        # The findings as slides, where the report's build wrote them.
        from bike_safety_ca.site import findings_deck

        slid = f"report/{findings_deck.FOLDER}/index.html"
        findings = slid if report is not None and (out / city.id / slid).is_file() else ""
        printed = out / city.id / briefing
        briefing_size = _size(printed) if briefing.endswith(".pdf") and printed.is_file() else ""
        crash_map = out / city.id / "crash-map.html"
        map_text = crash_map.read_text() if crash_map.is_file() else ""
        # What the Share menu's message to city staff says (``share.letter``).
        subject, told = share.city_letter(
            city.name,
            comparison=shows_unusual(city),
            schools="schools" in _study_kinds(route_studies(city)),
        )
        page(
            f"{city.id}/index.html",
            _told(
                told,
                city_page(
                    site,
                    city,
                    thumb,
                    routes,
                    map_count(map_text),
                    map_at_edge(map_text),
                    report=report is not None,
                    briefing=briefing,
                    residents=residents,
                    briefing_size=briefing_size,
                    findings=findings,
                    slides=shapes[city.id][0],
                    cover=shapes[city.id][1],
                    pictures=pictured[city.id],
                ),
                subject,
            ),
        )
        for path, text in corner_pages.pages(site, city).items():
            page(f"{city.id}/{path}", text)
    for county in site.counties.values():
        if county.hospital and any(c.county == county.id for c in site.cities):
            page(
                f"county/{county.id}/index.html",
                report_page(
                    site,
                    county.hospital,
                    depth=2,
                    printed=county_pdf(county),
                    trail=[(_county_title(county), None)],
                    cities=_county_cities(site, county.id),
                ),
            )
            _copy(
                county.hospital.with_suffix(".pdf"), out / "county" / county.id / county_pdf(county)
            )
    for stem in site.state_reports:
        page(
            f"state/{stem.name}.html",
            report_page(
                site,
                stem,
                depth=1,
                printed=f"{stem.name}.pdf",
                trail=[(_state_title(site), "index.html"), (_title(stem), None)],
            ),
        )
        _copy(stem.with_suffix(".pdf"), out / "state" / f"{stem.name}.pdf")
    page("state/index.html", state_page(site))
    page("region/index.html", region_page(site))
    page("credits/index.html", credits_page(site))
    if site.guide:
        page(GUIDE_PAGE, guide_page(site))
    if site.experimental:
        page(experimental.PAGE, experimental_page(site))
        add_experimental_maps(site, out)
    if route_guide(site):
        page(MAPS_GUIDE, maps_guide_page(site))
        for address, image in _guide_pictures(site).items():
            _copy(image, out / address)
    if street_data(site):
        page(STREET_DATA_PAGE, street_data_page(site))
    # Always written: every page's bar links it.
    page("methods/index.html", methods_index(site))
    for name in methods(site):
        page(f"methods/{name}.html", method_page(site, name))
    whole = deck.site_page(site, decks)
    page(f"{deck.SITE_FOLDER}/index.html", whole)
    count, cover = deck_shape(whole)
    # The deck's pictures are addressed from its folder, one down from the site's root.
    page(
        "index.html",
        home_page(site, count, posixpath.normpath(f"{deck.SITE_FOLDER}/{cover}") if cover else ""),
    )
    (out / SEARCH_INDEX).write_text(
        json.dumps(search_index(site, out), ensure_ascii=False, separators=(",", ":"))
    )
    (out / CITY_LINES).write_text(json.dumps(city_lines(site.cities), separators=(",", ":")))
    page("404.html", missing_page(site))
    if not site.public:
        (out / HEADERS).write_text(NO_INDEX)
    moved = site.layout.redirects(redirects(site, out))
    if site.experimental:
        moved += experimental.redirects(site.experimental)
    if moved:
        (out / REDIRECTS).write_text(moved)
    # All is written: from here on, each file is where the site has it.
    site.layout.move(out)
    written = [out / site.layout.at(path.relative_to(out).as_posix()) for path in written]
    add_share(out, site.url)
    if site.url:  # last, so that the copied maps and reports are in place
        add_addresses(out, site.url)
        (out / SITEMAP).write_text(sitemap(out, site.url))
        (out / ROBOTS).write_text(f"User-agent: *\nAllow: /\n\nSitemap: {site.url}/{SITEMAP}\n")
    problems = check(out, written, site)
    if problems:
        raise ValueError("the site failed its checks:\n" + "\n".join(problems))
    return written


LINK = re.compile(r"""(?:href|src)\s*=\s*(["'])([^"'#?]*)[^"']*\1""")
# Where a crash map page keeps its table of crashes (report/movement_map.html).
MAP_DATA = re.compile(r"\b(?:const|let|var)\s+DATA\s*=\s*")
# How far a crash map's count of its city's bike crashes may be from the city's
# summary before the build stops: this many crashes, or this share of the summary's
# count if that is more. The map also holds the few crashes recorded just outside the
# city's outline at an intersection inside it, which the summary leaves out.
MAP_SLACK = (10, 0.05)


def _map_rows(text: str) -> list[dict[str, Any]] | None:
    """A crash map page's table of crashes; None when the page holds none that can be
    read (a page from some other source)."""
    found = MAP_DATA.search(text)
    if found is None:
        return None
    try:
        rows, _ = json.JSONDecoder().raw_decode(text, found.end())
    except ValueError:
        return None
    if not isinstance(rows, list):
        return None
    return [row for row in rows if isinstance(row, dict)]


def map_count(text: str) -> int | None:
    """The bike crashes a crash map page marks as in its city; None when its table
    of crashes cannot be read."""
    rows = _map_rows(text)
    return None if rows is None else sum(1 for row in rows if row.get("la"))


def map_at_edge(text: str) -> int | None:
    """Of the crashes a crash map page marks as in its city, how many it marks as
    outside the city's outline (``eg``: shown because their intersection is inside).
    None when the table cannot be read or was written before crashes were marked."""
    rows = _map_rows(text)
    if rows is None or not any("eg" in row for row in rows):
        return None
    return sum(1 for row in rows if row.get("la") and row.get("eg"))


def map_matches(city: City, text: str) -> str | None:
    """What is wrong when a city's crash map and its summary count different crashes.

    A map built from another area's tables still names the city and still opens: it
    happens when ``report map`` is run without the city's own ``--processed`` and
    ``--crashes``. Its count of the city's crashes then differs from the summary's."""
    look, count = glance(city), map_count(text)
    if count is None or not look.years:
        return None
    crashes, share = MAP_SLACK
    if abs(count - look.cyclist) <= max(crashes, share * look.cyclist) and (
        count or not look.cyclist
    ):
        return None
    return (
        f"{city.id}/crash-map.html holds {count:,} bike crashes in {city.name} but the"
        f" city's summary counts {look.cyclist:,}: was the map built from the city's own"
        " tables (report map --processed ... --crashes ...)?"
    )


def check(out: Path, pages: list[Path], site: Site) -> list[str]:
    """What is wrong with the built site, if anything."""
    problems = []
    root = out.resolve()
    for path in out.rglob("*"):
        if path.is_file() and path.stat().st_size > MAX_BYTES:
            problems.append(f"{path.relative_to(out)} is over 25 MB")
    for city in site.cities:
        crash_map = out / site.layout.at(city.id) / "crash-map.html"
        mismatch = map_matches(city, crash_map.read_text()) if crash_map.is_file() else None
        if mismatch:
            problems.append(mismatch)
    for path in pages:
        text = path.read_text()
        start = root if ROOT_BASE in text else path.parent
        for _, target in LINK.findall(text.replace(ROOT_BASE, "")):
            if not target or re.match(r"[a-z]+:", target):
                continue
            resolved = (start / html.unescape(target)).resolve()
            if not resolved.is_relative_to(root):
                problems.append(f"{path.relative_to(out)} links outside the site: {target}")
            elif not resolved.is_file():
                problems.append(f"{path.relative_to(out)} links to a missing file: {target}")
        # An address in words (a deck's print shows them) is not a link: the move leaves it.
        if site.url and (wrong := site.layout.unplaced(text, site.url)):
            problems.append(f"{path.relative_to(out)} gives an address without its folder: {wrong}")
        rel = site.layout.written(path.relative_to(out).as_posix())
        if (
            rel.split("/")[0] in {c.id for c in site.cities}
            and html.escape(CRASH_CREDIT) not in text
        ):
            problems.append(f"{rel} shows crash figures without the TIMS and CCRS credit")
        if rel.startswith(("county/", "state/")) and pdf.CREDIT not in text:
            problems.append(f"{rel} shows hospital figures without the CDPH credit")
        # A city page shows each routes study's sources in full.
        for city in site.cities:
            if rel != f"{city.id}/index.html":
                continue
            for study in route_studies(city):
                for credit in study.get("credits", []):
                    if html.escape(forwarding.renamed(str(credit))) not in text:
                        problems.append(f"{rel} lacks a routes study credit: {credit}")
    return problems


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("site/cities.yaml"))
    parser.add_argument("--root", type=Path, default=Path("."), help="where output/ paths start")
    parser.add_argument("--out", type=Path, default=Path("output/site"))
    parser.add_argument("--no-thumbnails", action="store_true", help="skip the map screenshots")
    parser.add_argument(
        "--reports",
        action="store_true",
        help="also write the printable city reports cities.yaml switches on (local builds)",
    )
    args = parser.parse_args(argv)
    site = load(args.config, args.root)
    pages = build(site, args.out, thumbnails=not args.no_thumbnails, reports=args.reports)
    print(f"wrote {len(pages)} pages to {args.out}")
    if not site.public:
        print(f"not public: search engines are told not to index it ({HEADERS})")


# Corner pages read the city's lists through this module, so they are imported last.
from bike_safety_ca.site import corner_pages  # noqa: E402
