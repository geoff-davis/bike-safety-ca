"""A page for each corner a city page lists, at a short address of its own
(``<city>/corner/<streets>/``): the address someone sends a council member, and what its
share card hangs on.

The page says only what the city page and the crash map already say about the corner:
its ranks, its counts and what the model saw, with a link that opens it on the crash
map. No crash record is on it.
"""

from __future__ import annotations

import hashlib
import math
from collections import Counter
from html import escape as e
from typing import Any

import pandas as pd

from bike_safety_ca.report import ranking
from bike_safety_ca.site import build, share

FOLDER = "corner"


def _key(name: str, lat: float, lon: float) -> tuple[str, float, float]:
    """One corner whichever list holds it: its streets and where it is, to about 10 m."""
    return name, round(lat, 4), round(lon, 4)


def _base(name: str) -> str:
    """A corner's address before any place tag: its streets, as letters and digits."""
    return build._slug(name) or "corner"


def _shared(city: build.City) -> set[str]:
    """The addresses (``_base``) that more than one corner anywhere in the city's ranking
    would take, not only on its lists, however their streets are spelled: such a
    corner's address always carries its place, so it stays the same corner's however the
    ranks move and whichever of them is listed (CP-01)."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    if not path.exists():
        return set()
    table = ranking.top(path, 10**9)
    bases = Counter(_base(ranking.label(row)) for _, row in table.iterrows())
    return {base for base, count in bases.items() if count > 1}


def _at(lat: float, lon: float) -> str:
    """A short, lasting tag for a place, to about 10 m: six hex digits of its hash."""
    return hashlib.sha1(f"{lat:.4f},{lon:.4f}".encode()).hexdigest()[:6]


def listed(city: build.City) -> list[dict[str, Any]]:
    """Each corner on the city's two lists (``risk``, ``unusual``; ``build.TOP`` each)
    once, risky intersections first: its streets (``name``), place, number in each list
    that holds it, the words each list gives it, and its address (``slug``), unique in
    the city: its streets, and where other corners share them, a tag for its place. A corner the ranking does not place, or whose streets have no names, gets
    no page."""
    found: dict[tuple[str, float, float], dict[str, Any]] = {}
    for corner in build.corners(city):
        lat, lon = corner["lat"], corner["lon"]
        if not (build.on_earth(lat) and build.on_earth(lon)):
            continue
        found[_key(corner["n"], lat, lon)] = {
            "name": corner["n"],
            "lat": lat,
            "lon": lon,
            "risk": corner["c"],
            "why": corner["w"],
        }
    odd = build.unusual(city)
    years = build.ranked_years(city)
    if odd is not None:
        for number, (_, row) in enumerate(odd.head(build.TOP).iterrows(), start=1):
            where = pd.Series([row.get("latitude"), row.get("longitude")])
            lat, lon = (float(x) for x in pd.to_numeric(where, errors="coerce"))
            if not (math.isfinite(lat) and math.isfinite(lon)):
                continue
            # Placed as the crash map places the risky list's corners (``ranking.markers``),
            # so a corner on both lists is one corner (CP-03).
            lat, lon = round(lat, 6), round(lon, 6)
            name = ranking.label(row)
            corner = found.setdefault(_key(name, lat, lon), {"name": name, "lat": lat, "lon": lon})
            corner["unusual"] = number
            corner["stands_out"] = ranking.stands_out(row, years)
    # A corner whose streets have no names gets no page: "unnamed" says nothing to share.
    kept = [c for c in found.values() if c["name"] != ranking.label(pd.Series(dtype=object))]
    shared = _shared(city)
    taken: set[str] = set()
    for corner in kept:
        base = _base(corner["name"])
        if base in shared:
            base += "-" + _at(corner["lat"], corner["lon"])
        slug, n = base, 1
        while slug in taken:
            n += 1
            slug = f"{base}-{n}"
        taken.add(slug)
        corner["slug"] = slug
    return kept


def href(city: build.City, view: str, number: int, name: str) -> str:
    """From the city page, the address of the page for the ``number``-th corner of a list
    (``risk`` or ``unusual``), if it is ``name``; "" where there is none."""
    for corner in listed(city):
        if corner.get(view) == number and corner["name"] == name:
            return f"{FOLDER}/{corner['slug']}/index.html"
    return ""


def link(city: build.City, view: str, number: int, name: str) -> str:
    """The city page's link to a listed corner's page, under its name; "" without one."""
    to = href(city, view, number, name)
    return f' <a class="sub corner-page" href="{to}">Page for this intersection</a>' if to else ""


def _said(corner: dict[str, Any]) -> list[str]:
    """What the lists say about the corner, in plain words: the stand-out comparison
    first, where the corner has one, since it reads without the model; the first is
    also the page's description and its share card's."""
    said = [str(corner["stands_out"])] if "stands_out" in corner else []
    if "why" in corner:
        said.append(f"What the crash model saw: {corner['why']}")
    return said


def city_letter(city: build.City) -> str:
    """What a city page's message to city staff says (``share.letter``): up to three of
    its listed corners, the stand-out ones first (their comparison reads without the
    model), each with the words its page leads with; "" where it lists none."""
    found = listed(city)
    chosen = sorted((c for c in found if "unusual" in c), key=lambda c: int(c["unusual"]))
    chosen += sorted((c for c in found if "unusual" not in c), key=lambda c: int(c["risk"]))
    if not chosen:
        return ""
    lines = "\n".join(f"- {c['name']}: {_said(c)[0]}" for c in chosen[:3])
    return (
        f"The bike safety page for {city.name} lists intersections worth a closer look."
        f" Among them:\n\n{lines}"
    )


def page(site: build.Site, city: build.City, corner: dict[str, Any]) -> str:
    """One corner's page: what the lists say, then its place on each list, with the
    notes the city page gives it there."""
    places = build.map_places(city)
    ranks = []
    for view, words in (
        ("risk", "Risky intersection"),
        ("unusual", "More crashes than similar intersections"),
    ):
        if view not in corner:
            continue
        note = build.line_note(site, city, view, corner[view], corner["name"])
        note += build.road_note(city, view, corner[view], corner["name"])
        ranks.append(f"<li><strong>{words} #{corner[view]}</strong> in {e(city.name)}{note}</li>")
    said = _said(corner)

    # The map opens on the corner's pop-up in whichever list's view holds it, the risky
    # list's first (CP-02).
    def here(pin: str | None) -> bool:
        # A pin of the corner's number and streets that is somewhere else is another
        # corner's, from a map made before the ranks moved (CP-02).
        try:
            lat, lon = (float(x) for x in (pin or "").split(","))
        except ValueError:
            return False
        near = build.SAME_CORNER
        return abs(lat - corner["lat"]) <= near and abs(lon - corner["lon"]) <= near

    pinned = [
        v
        for v in ("risk", "unusual")
        if v in corner and here(places[v].get((corner[v], corner["name"])))
    ]
    view = pinned[0] if pinned else "risk" if "risk" in corner else "unusual"
    place = places[view].get((corner[view], corner["name"])) if pinned else None
    at = f"{corner['lat']:.5f},{corner['lon']:.5f}"
    opens = f"view={view}&amp;corner={place}" if place else f"view={view}"
    body = (
        f"<h1>{e(corner['name'])}</h1>"
        f'<p class="lead">{e(said[0])}</p>'
        + "".join(f"<p>{e(more)}</p>" for more in said[1:])
        + f'<ul class="corner-facts">{"".join(ranks)}</ul>'
        + f'<p><a class="button" href="../../crash-map.html?{opens}#{at},18">'
        "Open on the crash map</a></p>"
        f"{share.STAFF_SLOT}"
        "<p>A rank marks a place worth a closer look, not a finding. What is wrong at an"
        " intersection, and what to change, is for an engineer who has looked at it.</p>"
        f'<p><a href="../../index.html">More about {e(city.name)}</a></p>'
        f'<p class="sub">{e(build.CRASH_CREDIT)}</p>'
    )
    trail = [(city.name, "../../index.html"), (corner["name"], None)]
    made = build.shell(site, f"{corner['name']}, {city.name}", body, depth=3, trail=trail)
    # What the Share menu's message to city staff says (``share.letter``).
    said_here = f"The intersection of {corner['name']} in {city.name}: {said[0]}"
    return made.replace("</head>", share.letter_tag(said_here) + "</head>", 1)


def pages(site: build.Site, city: build.City) -> dict[str, str]:
    """The city's corner pages, by their path under the city's folder."""
    return {
        f"{FOLDER}/{corner['slug']}/index.html": page(site, city, corner) for corner in listed(city)
    }
