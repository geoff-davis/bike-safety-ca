"""The streets a city page lists for biking and for walking, read from the city's two crash
maps: how many crashes each has, how many of them were between intersections, where along it
they were, and the most common way a driver was moving where one is clear.

A street's crashes are those its map gives it (``STUDY`` in ``report/movement_map.html``),
so the page and the map cannot differ.
"""

import math
import re
from collections.abc import Mapping, Sequence
from html import escape as e
from typing import Any, NamedTuple

from bike_safety_ca.report import corner_clues, movement
from bike_safety_ca.site import patterns, walking_corners


class Site(NamedTuple):
    """An intersection: its streets, as the city's ranking writes them, and its place."""

    streets: str
    lat: float
    lon: float


class Street(NamedTuple):
    number: int
    name: str
    miles: float
    crashes: int
    between: int  # of them, those at no intersection
    ends: tuple[str, str] | None  # the cross streets of the first and last with a crash
    kind: str  # the most common way the driver was moving; "" where none is clear
    has: int = 0
    known: int = 0  # the crashes with one driver whose report says how the driver was moving

    def detail(self) -> str:
        """The line under the street's name."""
        said = [f"{self.miles:,.1f} mile{'' if self.miles == 1 else 's'} in the city"]
        if self.ends:
            said[0] += f", with crashes from {self.ends[0]} to {self.ends[1]}"
        if self.kind:
            said.append(
                f"Most common: {self.kind}, in {self.has:,} of the {self.known:,} crashes with"
                " one driver where the report says how the driver was moving"
            )
        return f'<span class="sub">{e(". ".join(said), quote=False)}.</span>'

    def said(self, walking: bool) -> str:
        """ "57 bike crashes, 7 of them between intersections"."""
        one = "pedestrian" if walking else "bike"
        said = f"{self.crashes:,} {one} crash{'' if self.crashes == 1 else 'es'}"
        return f"{said}, {self.between:,} of them between intersections" if self.between else said


def plain(name: str) -> str:
    return re.sub(movement.COMPASS_PREFIX, "", name).casefold()


def _cross(site: Site, street: str) -> str:
    """The first other street at an intersection of ``street``."""
    names = [n.strip() for n in site.streets.split(" / ")]
    return next((n for n in names if n and plain(n) != plain(street)), "")


def ends(street: str, sites: Sequence[Site]) -> tuple[str, str] | None:
    """The cross streets at the two of ``sites`` that are farthest apart, the northern or
    western one first; an intersection that names no cross street is passed over. ``None``
    where they do not tell two places apart."""
    sites = [s for s in sites if _cross(s, street)]
    if len(sites) < 2:
        return None

    def apart(a: Site, b: Site) -> float:
        return math.hypot(a.lat - b.lat, (a.lon - b.lon) * math.cos(math.radians(a.lat)))

    first, last = max(
        ((a, b) for i, a in enumerate(sites) for b in sites[i + 1 :]), key=lambda p: apart(*p)
    )
    wide = abs(first.lon - last.lon) * math.cos(math.radians(first.lat))
    along = (lambda s: s.lon) if wide > abs(first.lat - last.lat) else (lambda s: -s.lat)
    first, last = sorted((first, last), key=along)
    named = _cross(first, street), _cross(last, street)
    return named if plain(named[0]) != plain(named[1]) else None


def _kind(crashes: Sequence[Mapping[str, Any]], walking: bool) -> tuple[str, int, int]:
    """The most common way the driver was moving, how many crashes had it, and of how many;
    ("", 0, 0) where none is clear. Counted as the city's own patterns are
    (``patterns.count``), so every way is a share of the same crashes. A turn one way is
    named only where it is more common than the other way and than going straight; else
    turning either way, where that is more common than going straight. Nothing is named that
    is not above every other known movement taken together. Going straight is not
    named: it is what most drivers do, and points to nothing to look at."""
    held = patterns.count(crashes, walking)
    total = held.of["moving"]
    left, right, straight, turn = (held.has[k] for k in ("left", "right", "straight", "turn"))
    # Backing up, changing lanes and the like, taken together: a way no more common than all
    # of them is not called the most common.
    most = max(straight, total - turn - straight)
    found = ""
    if turn > most:
        one = "left" if left > right else "right"
        clear = left != right and held.has[one] > most
        found = one if clear and corner_clues.enough(held.has[one], total) else "turn"
    if not found or not corner_clues.enough(held.has[found], total):
        return "", 0, 0
    return f"a driver {patterns.MOVES[found]}", held.has[found], total


def read(page: str, walking: bool, sites: Mapping[int, Site]) -> list[Street]:
    """The streets a crash map lists, in its order; ``sites``: the city's intersections by
    the number the map gives them. None for a map that does not say which crashes are each
    street's."""
    crashes = walking_corners.held(page, "DATA") or []
    out = []
    for s in walking_corners.held(page, "STUDY") or []:
        if not isinstance(s.get("c"), list) or len(s["c"]) != s.get("past"):
            return []
        own = [crashes[i] for i in s["c"]]
        at = {c["si"] for c in own if c.get("si") is not None}
        out.append(
            Street(
                s["n"],
                s["name"],
                float(s["mi"]),
                len(own),
                sum(c.get("si") is None for c in own),
                ends(s["name"], [sites[i] for i in sorted(at) if i in sites]),
                *_kind(own, walking),
            )
        )
    return out
