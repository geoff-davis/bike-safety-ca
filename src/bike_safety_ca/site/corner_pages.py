"""A page for each corner a city page lists, at a short address of its own
(``<city>/corner/<streets>/``): the address someone sends a council member, and what its
share card hangs on.

The page says only what the city page and the crash map already say about the corner:
its ranks, its counts and what the model saw, with a link that opens it on the crash
map, then the crash history the map's pop-up shows (``corner_history``): the timeline
of its bike crashes, the changes recorded there, and what the crashes have in common.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from html import escape as e
from pathlib import Path
from typing import Any

import pandas as pd

from bike_safety_ca.report import changed, ranking
from bike_safety_ca.site import build, corner_history

FOLDER = "corner"


def complete_to(city: Any) -> str | None:
    """The last month the city's records are complete in ("YYYY-MM"), from the changed
    corners' screen (``checks.rough_change``'s ``records_through``), or None without it."""
    folder = getattr(city, "folder", None)
    if folder is None:
        return None
    try:
        path = Path(folder) / "rough_change.json"
        value = json.loads(path.read_text()).get("records_through")
    except OSError, ValueError, AttributeError:
        return None
    return (
        value if isinstance(value, str) and re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", value) else None
    )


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
    odd = build.unusual(city, watched=True)
    years = build.ranked_years(city)
    # Changed corners (issue 414), as the crash map numbers them: one still being watched
    # keeps a page but no number, and the corners below it move up.
    folder = getattr(city, "folder", None)  # a stand-in city may have none
    states = changed.load(folder / changed.FILE) if folder is not None else []
    if odd is not None:
        number = 0
        for _, row in odd.iterrows():
            if number >= build.TOP:
                break
            where = pd.Series([row.get("latitude"), row.get("longitude")])
            lat, lon = (float(x) for x in pd.to_numeric(where, errors="coerce"))
            if not (math.isfinite(lat) and math.isfinite(lon)):
                continue
            # Placed as the crash map places the risky list's corners (``ranking.markers``),
            # so a corner on both lists is one corner (CP-03).
            lat, lon = round(lat, 6), round(lon, 6)
            name = ranking.label(row)
            state = changed.at(states, lat, lon)
            watched = state is not None and state.get("state") == "watching"
            corner = found.setdefault(_key(name, lat, lon), {"name": name, "lat": lat, "lon": lon})
            if not watched:
                number += 1
                corner["unusual"] = number
            if state is not None and state.get("state") in ("noted", "watching"):
                corner["change"] = changed.note(state)
                corner["change_brief"] = changed.note(state, rates=False).strip()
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


def held(city: build.City, site: build.Site | None = None) -> dict[str, Any]:
    """What the city's crash map embeds for the corner pages' crash history, nothing
    without a map; with the site, the changes its dated street change lists give the
    city as well (``corner_history.listed_changes``), so a change on a list shows on the
    page before the map is made again."""
    found = build.found(city, "crash-map.html")
    data = corner_history.map_data(found.read_text()) if found is not None else {}
    if data and site is not None and site.repo is not None:
        listed = corner_history.listed_changes(site.repo / "config" / "streets", city.name)
        data["EVENTS"] = corner_history.merged(data.get("EVENTS") or [], listed)
    return data


def page(
    site: build.Site, city: build.City, corner: dict[str, Any], data: dict[str, Any] | None = None
) -> str:
    """One corner's page: what the lists say, then its place on each list, with the
    notes the city page gives it there, then its crash history from the crash map
    (``data``, ``held``'s, read here when not given)."""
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

    # The map opens on the corner's recorded crashes, close enough for their collision
    # diagrams, as "See this intersection's crashes" leaves it (Geoff, 2026-12-16: "let's
    # make them visible"): what the lists say is on this page already. The corner is
    # named by its place in whichever list's view holds it, the risky list's first (CP-02).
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
    place = places[pinned[0]].get((corner[pinned[0]], corner["name"])) if pinned else None
    at = f"{corner['lat']:.5f},{corner['lon']:.5f}"
    # The corner alone, no framing: a corner come to unframed is shown with the crashes
    # beyond the city line too, where it has some (CD-02). With no pin, the map opens
    # close on the place, naming no corner. The crash history's link goes there too.
    opens = f"?corner={place}" if place else f"#{at},18"
    crash_map = f"../../crash-map.html{opens}"
    story = corner_history.section(
        held(city, site) if data is None else data, corner, crash_map, complete_to(city)
    )
    # With the crash history on the page, the change note says where the corner stands
    # but not the ranking's rates or direction: those count the change's own month as
    # since, the history leaves it out, and two sets of figures would disagree (CC-08).
    change = corner.get("change_brief" if story else "change") or corner.get("change")
    body = (
        f"<h1>{e(corner['name'])}</h1>"
        f'<p class="lead">{e(said[0])}</p>'
        + "".join(f"<p>{e(more)}</p>" for more in said[1:])
        + (f'<p class="change-note">{e(change)}</p>' if change else "")
        + build.caution_block(city)
        + f'<ul class="corner-facts">{"".join(ranks)}</ul>'
        + f'<p><a class="button" href="{e(crash_map)}">Open on the crash map</a></p>'
        + "<p>A rank marks a place worth a closer look, not a finding. What is wrong at an"
        " intersection, and what to change, is for an engineer who has looked at it.</p>"
        + story
        + f'<p><a href="../../index.html">More about {e(city.name)}</a></p>'
        f'<p class="sub">{e(build.CRASH_CREDIT)}</p>'
    )
    trail = [(city.name, "../../index.html"), (corner["name"], None)]
    # No message to city staff here, only on the city page: one about a single corner can
    # read as a complaint (Geoff, 2026-12-17).
    return build.shell(site, f"{corner['name']}, {city.name}", body, depth=3, trail=trail)


def pages(site: build.Site, city: build.City) -> dict[str, str]:
    """The city's corner pages, by their path under the city's folder."""
    data = held(city, site)
    return {
        f"{FOLDER}/{corner['slug']}/index.html": page(site, city, corner, data)
        for corner in listed(city)
    }
