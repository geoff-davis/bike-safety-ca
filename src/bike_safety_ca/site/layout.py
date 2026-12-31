"""Where each page of the site is: the one place that decides it.

The build writes every page as if places were at the top (``oakland/index.html``). With
``place: ca`` in ``cities.yaml``, ``Layout.move`` then puts the folders about places (each
city's, and ``county``, ``region`` and ``state``) under ``ca/`` and rewrites the links that
cross between them and the rest of the site. Two pages that move together keep the links
between them. Whole addresses are written with ``Layout.at``.
"""

from __future__ import annotations

import posixpath
import re
from collections.abc import Set
from dataclasses import dataclass
from pathlib import Path

from bike_safety_ca.site import forwarding

SECTIONS = ("county", "region", "state")  # the folders about places that are not a city's
ROOT_BASE = '<base href="/">'  # on a page: its links start from the site's root
# The rest of a link in a page, a script, a style or a JSON file, up to what may end it.
_REST = r"""[^\s"'<>()\\#?]*(?=["')\\#?])"""


@dataclass(frozen=True)
class Layout:
    """The folder places are under ("" for the top of the site), and the cities' folders."""

    place: str
    cities: frozenset[str]

    def moves(self, rel: str) -> bool:
        """Whether the file or folder the build writes at ``rel`` is about a place."""
        first = rel.split("/", 1)[0]
        return bool(self.place) and (first in SECTIONS or first in self.cities)

    def at(self, rel: str) -> str:
        """The path in the site of what the build writes at ``rel``."""
        return f"{self.place}/{rel}" if self.moves(rel) else rel

    def written(self, rel: str) -> str:
        """The path the build wrote the site's file ``rel`` at: ``at``, undone."""
        return rel.removeprefix(f"{self.place}/") if self.place else rel

    def links(self, text: str, folder: str) -> str:
        """``text`` with its links right for the new layout. ``folder`` is where the build
        wrote it, or "" for a page whose links start from the site's root."""
        if self.moves(folder):  # only a link up can leave the places
            crossing = r"""(?<=["'(])(?:\.\./)+""" + _REST
        else:
            names = "|".join(map(re.escape, sorted({*self.cities, *SECTIONS})))
            crossing = rf"""(?<=["'(])(?:\.\./)*(?:{names})/""" + _REST

        def new(found: re.Match[str]) -> str:
            to = found[0]
            target = posixpath.normpath(posixpath.join(folder, to))
            if target.startswith("..") or self.moves(target) == self.moves(folder):
                return to
            moved = posixpath.relpath(self.at(target), self.at(folder) or ".")
            return moved + ("/" if to.endswith("/") else "")

        return re.sub(crossing, new, text)

    def unplaced(self, text: str, url: str) -> str:
        """An address in ``text`` of a place at the top of the site at ``url``, or ""."""
        if not self.place:
            return ""
        names = "|".join(map(re.escape, sorted({*self.cities, *SECTIONS})))
        host = re.escape(re.sub(r"^https?://", "", url))
        found = re.search(rf"{host}/(?:{names})(?:/|(?![\w-]))", text)
        return found[0] if found else ""

    def redirects(self, lines: str) -> str:
        """Cloudflare's ``_redirects`` for the new layout. The place folder has no page of its
        own yet, so it is sent to the home page, for now (302)."""
        if not self.place:
            return lines
        moved = "".join(
            " ".join(f"/{self.at(p[1:])}" if p.startswith("/") else p for p in line.split()) + "\n"
            for line in lines.splitlines()
        )
        return f"/{self.place} / 302\n/{self.place}/ / 302\n" + moved

    def move(self, out: Path) -> None:
        """Put the build in ``out`` in its new layout, under the site's name as it is now."""
        for path in sorted(p for p in out.rglob("*") if p.suffix in (".html", ".json")):
            held = path.read_text(encoding="utf-8")
            text = forwarding.renamed(held)
            if self.place:
                folder = posixpath.dirname(path.relative_to(out).as_posix())
                text = self.links(text, "" if ROOT_BASE in text else folder)
            if text != held:
                path.write_text(text, encoding="utf-8")
        if self.place:
            (out / self.place).mkdir()  # never there yet: no page is written under it
            for held_in in sorted(p for p in out.iterdir() if p.is_dir()):
                if self.moves(held_in.name):
                    held_in.rename(out / self.place / held_in.name)


def problem(place: object, cities: Set[str], top: Set[str]) -> str:
    """What is wrong with ``place:`` and the folders under it, or "". ``top`` is the folders
    that stay at the top. A place whose name starts like one of them would have its old
    address forwarded as if it stayed too (``forwarding.stays``)."""
    if not isinstance(place, str) or (place and not re.fullmatch(r"[a-z0-9-]+", place)):
        return f"place must be one folder's name, like ca, not {place!r}"
    if not place:
        return ""
    if place in {*cities, *top, *SECTIONS}:
        return f"place: {place!r} is another folder of the site"
    for name in sorted(cities):
        if name in {*top, *SECTIONS} or forwarding.stays(f"/{name}"):
            return f"the id {name!r} starts like a page at the top of the site"
    return ""
