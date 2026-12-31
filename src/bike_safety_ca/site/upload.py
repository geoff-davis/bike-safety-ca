"""Make the copy of a site build that is uploaded, with nothing in it to wait for twice.

    python -m bike_safety_ca.site.upload output/site output/site_upload

A build names every page by its file (``los-altos/index.html``), so it opens from any
plain web server. Cloudflare Pages serves that page at ``los-altos/`` and answers the
file's name with a redirect, which costs a reader a round trip on each link. And it has
browsers ask again, on every page, whether the style sheet and scripts have changed.
In the copy:

- a link to a page of the site names the address it is served at (``build.page_path``),
  so no link is redirected;
- each file of ``KEPT`` is also there under a name made from its contents, which the
  pages use, and which ``_headers`` lets browsers keep. A changed file has a new name.

The build itself is left as it was. ``make preview`` and ``make publish`` upload the copy.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import re
import shutil
from collections.abc import Mapping, Set
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bike_safety_ca.site import build, route_popups

# The files most pages share, in the order they are named: a style sheet after the
# files it names. The rest (pictures, maps, data) keep one name and are asked for again.
KEPT = (
    "fonts/public-sans-latin.woff2",
    "favicon.svg",
    "style.css",
    "leaflet/leaflet.css",
    "leaflet/leaflet.js",
    build.SEARCH_SCRIPT,
    build.HOME_SCRIPT,
    build.PICK_SCRIPT,
    build.CITY_SCRIPT,
)
KEEP = "Cache-Control: public, max-age=31536000, immutable"  # a year
MAX_RULES = 100  # Cloudflare Pages reads no more rules than this in ``_headers``
# A relative address of a page or a shared file, up to its end or its ``?`` or ``#``.
TO = r"""(?P<to>(?:[\w.-]+/)*[\w-]+\.(?:html|css|js|svg|woff2))(?=["'?#\\)]|$)"""
# Where a page holds addresses: a script, a style or a tag. The text between is never read.
MARKUP = re.compile(
    r"""<(?P<block>script|style)\b.*?</(?P=block)\s*>|<[a-z](?:"[^"]*"|'[^']*'|[^>"'])*>""",
    re.DOTALL | re.IGNORECASE,
)
IN_TAG = re.compile(r"""(?P<open>(?<![\w-])(?:href|src|value)\s*=\s*["'])""" + TO)
IN_STYLE = re.compile(r"""(?P<open>url\(["']?)""" + TO)
# In a script, any quoted address (the quotes may be escaped, ``\\"``), but no name shown
# to a reader: those are matched first, with no ``to``, and left.
IN_SCRIPT = re.compile(
    r"""\b(?:name|label|title|text)"?\s*:\s*"[^"\\]*"|(?P<open>["'])""" + TO,
)
AN_ADDRESS = re.compile("(?P<open>^)" + TO)
# The JSON files' addresses: by the place in each entry of a list of the search box's file
# (``build.search_index``), and by name in the crash maps' files for the route maps (``route_popups``).
SEARCH_ADDRESSES = {"cities": 1, "counties": 1, "places": 3, "corners": 2, "streets": 1}
POPUP_ADDRESSES = ("crash_map", "link", "page")


@dataclass(frozen=True)
class Links:
    """What to make of the addresses in a file whose links start in ``folder``: one of
    ``pages`` becomes the address it is served at, and a file in ``names`` (path in the
    site) has its new name. A name that is neither is left."""

    folder: str
    pages: Set[str]
    names: Mapping[str, str]

    def _new(self, found: re.Match[str]) -> str:
        to = found["to"]
        if to is None:
            return found[0]
        file = posixpath.normpath(posixpath.join(self.folder, to))
        if file in self.names:
            to = posixpath.join(posixpath.dirname(to), self.names[file])
        elif file in self.pages:
            to = build.page_path(to) or "./"  # the folder's own page: "" would be this one
        return found["open"] + to

    def style(self, text: str) -> str:
        return IN_STYLE.sub(self._new, text)

    def page(self, text: str) -> str:
        def part(found: re.Match[str]) -> str:
            block = (found["block"] or "").lower()
            held = {"script": IN_SCRIPT, "style": IN_STYLE}.get(block, IN_TAG)
            return held.sub(self._new, found[0])

        return MARKUP.sub(part, text)

    def address(self, text: str) -> str:
        return AN_ADDRESS.sub(self._new, text)

    def search(self, text: str) -> str:
        lists = json.loads(text)
        for name, at in SEARCH_ADDRESSES.items():
            for entry in lists.get(name, []):
                entry[at] = self.address(entry[at])
        return _json(lists)

    def popups(self, text: str) -> str:
        def short(held: dict[str, Any]) -> dict[str, Any]:
            return {
                k: self.address(v) if k in POPUP_ADDRESSES and isinstance(v, str) else v
                for k, v in held.items()
            }

        return _json(json.loads(text, object_hook=short))


def _json(held: Any) -> str:
    return json.dumps(held, ensure_ascii=False, separators=(",", ":"))


def _keep(out: Path) -> dict[str, str]:
    """Copy each file of ``KEPT`` to a name made from its contents: that name (without
    its folder) by the file's path."""
    names: dict[str, str] = {}
    for rel in KEPT:
        path = out / rel
        if not path.is_file():
            continue
        held = path.read_bytes()
        if path.suffix == ".css":  # so that a new font gives its style sheet a new name
            links = Links(posixpath.dirname(rel), frozenset(), names)
            held = links.style(held.decode("utf-8")).encode("utf-8")
        names[rel] = f"{path.stem}.{hashlib.sha256(held).hexdigest()[:12]}{path.suffix}"
        (path.parent / names[rel]).write_bytes(held)
    return names


def prepare(site: Path, out: Path) -> None:
    """Write the copy of the build ``site`` to upload to ``out``, replacing an earlier one."""
    site, out = site.resolve(), out.resolve()
    if site.is_relative_to(out) or out.is_relative_to(site):
        raise ValueError(f"{out} and {site} must be two folders, neither inside the other")
    build.empty(out)
    shutil.copytree(site, out, dirs_exist_ok=True)
    pages = {
        path.relative_to(out).as_posix() for path in out.rglob("*.html") if path.name != "404.html"
    }
    names = _keep(out)
    for path in out.rglob("*.html"):
        text = path.read_text(encoding="utf-8")
        folder = "." if build.ROOT_BASE in text else path.parent.relative_to(out).as_posix()
        path.write_text(Links(folder, pages, names).page(text), encoding="utf-8")
    search = out / build.SEARCH_INDEX
    if search.is_file():
        text = search.read_text(encoding="utf-8")
        search.write_text(Links(".", pages, names).search(text), encoding="utf-8")
    for file in (*route_popups.FILES.values(), route_popups.LISTS_FILE):
        for path in out.rglob(file):
            links = Links(path.parent.relative_to(out).as_posix(), pages, names)
            path.write_text(links.popups(path.read_text(encoding="utf-8")), encoding="utf-8")
    headers = out / build.HEADERS
    rules = headers.read_text(encoding="utf-8") if headers.is_file() else ""
    rules += "".join(
        f"/{posixpath.join(posixpath.dirname(rel), new)}\n  {KEEP}\n" for rel, new in names.items()
    )
    if sum(line.startswith("/") for line in rules.splitlines()) > MAX_RULES:
        raise ValueError(f"{headers} has over {MAX_RULES} rules, more than Cloudflare Pages reads")
    headers.write_text(rules, encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path, help="the build, which is left as it is")
    parser.add_argument("out", type=Path, help="the copy to upload")
    given = parser.parse_args(argv)
    if not (given.site / "index.html").is_file():
        raise SystemExit(f"{given.site} is not a site build: it has no index.html")
    prepare(given.site, given.out)


if __name__ == "__main__":
    main()
