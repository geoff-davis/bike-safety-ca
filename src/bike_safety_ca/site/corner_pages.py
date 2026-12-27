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
from collections import Counter
from html import escape as e
from typing import Any
from urllib.parse import quote

import pandas as pd

from bike_safety_ca.report import changed, corner_states, ranking
from bike_safety_ca.site import build, change_tips, corner_history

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
    table = ranking.top(path, 10**9, build.states(city))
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
    risky = build.corners(city)
    # The same rows of the ranking, in the same order, for what each estimate is based on.
    rows = [row for _, row in build._top(city).iterrows()] if risky else []
    for corner, row in zip(risky, rows, strict=True):
        lat, lon = corner["lat"], corner["lon"]
        if not (build.on_earth(lat) and build.on_earth(lon)):
            continue
        found[_key(corner["n"], lat, lon)] = {
            "name": corner["n"],
            "lat": lat,
            "lon": lon,
            "risk": corner["c"],
            "why": ranking.basis(row, build.ranked_years(city)),
        }
        # Still watched or cleared after a change: it keeps its risky rank and says what
        # was changed and when (Geoff, 2026-12-19). A stand-out note below takes its place.
        note = build.risky_change(city, corner["c"], corner["n"])
        if note:
            found[_key(corner["n"], lat, lon)]["change"] = note
    odd = build.unusual(city, watched=True)
    years = build.ranked_years(city)
    # Changed corners (issue 414), as the crash map numbers them (the city's corner
    # states): one still being watched keeps a page but no number, and the corners below
    # it move up.
    if odd is not None:
        kept_pages = _paged_before(odd)
        number = 0
        for at_, row in odd.iterrows():
            # Those resting on too few crashes come last and are not on the city page's
            # list (``build.first_listed``): one gets no number, but keeps the page it had
            # when the list put it among the first ``TOP`` (its address may have been
            # shared), and that page, or one it has from the risky list, says it has too
            # few crashes to be sure. One heavily used on routes to school may fill the
            # rows left after the stronger ones (``build.school_kept``), numbered there.
            school = ranking.school_trips(row)
            weak = row.get("weak") in (True,) and not (school and number < build.TOP)
            if number >= build.TOP and not weak:
                continue
            where = pd.Series([row.get("latitude"), row.get("longitude")])
            lat, lon = (float(x) for x in pd.to_numeric(where, errors="coerce"))
            if not (math.isfinite(lat) and math.isfinite(lon)):
                continue
            # Placed as the crash map places the risky list's corners (``ranking.markers``),
            # so a corner on both lists is one corner (CP-03).
            lat, lon = round(lat, 6), round(lon, 6)
            name = ranking.label(row)
            state = row.get("change") if isinstance(row.get("change"), dict) else None
            # Cleared (past its watching years, its record since not standing out): off
            # the list altogether, as the crash map has it (``corner_states``), so it is
            # no list corner here. A page it had stays, as the kept page (``kept``).
            if state is not None and state.get("state") == "cleared":
                continue
            if weak:
                key = _key(name, lat, lon)
                if key in found or at_ in kept_pages:
                    corner = found.setdefault(key, {"name": name, "lat": lat, "lon": lon})
                    corner["stands_out"] = ranking.stands_out(row, years)
                    corner["weak"] = True
                    # A changed corner keeps its note, as it would on the list (FW-02);
                    # one still watched is off the list the weak links follow.
                    if state is not None and state.get("state") in ("noted", "watching"):
                        corner["change"] = changed.note(state)
                    if state is not None and state.get("state") in changed.UNLISTED:
                        corner["off_list"] = True
                    if school:
                        corner["school"] = ranking.school_words(school)
                continue
            # Still being watched: off the numbered list (``corner_states``).
            watched = state is not None and state.get("state") in changed.UNLISTED
            corner = found.setdefault(_key(name, lat, lon), {"name": name, "lat": lat, "lon": lon})
            if not watched:
                number += 1  # rows taken, for the cap of TOP
                # Its number on the shared list (``listed``), as every page gives it
                # (``build.numbered``).
                listed = row.get("listed")
                corner["unusual"] = (
                    int(listed) if listed is not None and not pd.isna(listed) else number
                )
            if state is not None and state.get("state") in ("noted", "watching"):
                corner["change"] = changed.note(state)
            corner["stands_out"] = ranking.stands_out(row, years)
            if school:
                corner["school"] = ranking.school_words(school)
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


def _paged_before(odd: pd.DataFrame) -> set[Any]:
    """The rows of the stand-out table (``build.unusual``'s, watched corners in it) that
    had a page before corners resting on too few crashes went last (2026-12-18): every
    row the list visited, in its own order (the table's index, the most extra crashes
    first), until it had numbered ``build.TOP``. A watched or cleared corner it passed on
    the way had a page with no number (FW-01); only numbered rows count to the cut."""
    found: set[Any] = set()
    number = 0
    for at_, row in odd.sort_index().iterrows():
        if number >= build.TOP:
            break
        where = pd.to_numeric(
            pd.Series([row.get("latitude"), row.get("longitude")]), errors="coerce"
        )
        lat, lon = (float(x) for x in where)
        if not (math.isfinite(lat) and math.isfinite(lon)):
            continue
        found.add(at_)
        if row.get("change_state") not in changed.UNLISTED:
            number += 1
    return found


def weak_pages(city: build.City) -> list[dict[str, Any]]:
    """The corners with a page that rest on too few crashes and are on no list the city
    page shows: listed last on the crash map, linked from under the city page's list. A
    changed corner watched or cleared is not among them: it is off that list."""
    return [c for c in listed(city) if c.get("weak") and "risk" not in c and not c.get("off_list")]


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


Pages = dict[tuple[str, float, float], str]


def by_place(city: build.City, site: build.Site | None = None) -> Pages:
    """From the city page, the address of each page the city's corners have, by the
    corner (its streets and place, ``_key``): whichever list gave it one, then the pages
    kept from the published site (``kept``, with ``site``). For the rows of the city
    page's "Show more" folds and its changed corners, which get no page of their own
    (Geoff, 2026-12-19): read once for the page."""
    on_lists = listed(city)
    found: Pages = {}
    for corner in [*on_lists, *(kept(site, city, on_lists) if site is not None else [])]:
        found.setdefault(
            _key(corner["name"], corner["lat"], corner["lon"]),
            f"{FOLDER}/{corner['slug']}/index.html",
        )
    return found


def href_at(pages: Pages, name: str, lat: Any, lon: Any) -> str:
    """The address of the page of the corner named ``name`` at (``lat``, ``lon``) among
    ``pages`` (``by_place``'s); "" where it has none."""
    if not (build.on_earth(lat) and build.on_earth(lon)):
        return ""
    return pages.get(_key(name, round(float(lat), 6), round(float(lon), 6)), "")


def link_at(pages: Pages, name: str, lat: Any, lon: Any) -> str:
    """``href_at`` as the city page's link under a corner's name; "" without a page."""
    to = href_at(pages, name, lat, lon)
    return f' <a class="sub corner-page" href="{to}">Page for this intersection</a>' if to else ""


def _street_note(city: build.City, corner: dict[str, Any]) -> str:
    """The note on a street with many bike crashes between intersections near the corner,
    where the city's corner states give it one; it links to the street in the crash map's
    streets to study where that view has it."""
    held = build.states(city)
    near = build.SAME_CORNER
    for c in held.standouts() if held is not None else ():
        note = c.get("street")
        if note and abs(c["lat"] - corner["lat"]) <= near and abs(c["lon"] - corner["lon"]) <= near:
            first, second = corner_states.street_words(note)
            study = build.study_street(city, note["name"])
            see = (
                f' <a href="../../crash-map.html?view=streets&amp;find={quote(study)}">See'
                f" {e(note['name'])} in Streets to study</a>"
                if study
                else ""
            )
            return f'<div class="street-note"><p>{e(first)}</p><p>{e(second)}{see}</p></div>'
    return ""


def _said(corner: dict[str, Any]) -> list[str]:
    """What the lists say about the corner, in plain words: the stand-out comparison
    first, where the corner has one, since it reads without the model; the first is
    also the page's description and its share card's."""
    said = [str(corner["stands_out"])] if "stands_out" in corner else []
    if "school" in corner:
        said.append(str(corner["school"]))
    if "why" in corner:
        said.append(str(corner["why"]))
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
    story = corner_history.section(held(city, site) if data is None else data, corner, crash_map)
    change = corner.get("change")
    body = (
        f"<h1>{e(corner['name'])}</h1>"
        f'<p class="lead">{e(said[0])}</p>'
        + "".join(f"<p>{e(more)}</p>" for more in said[1:])
        + (f'<p class="change-note">{e(change)}</p>' if change else "")
        + _tell(site, city, corner)
        + build.caution_block(city)
        + f'<ul class="corner-facts">{"".join(ranks)}</ul>'
        + _street_note(city, corner)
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


def _slugs(city: build.City) -> dict[str, dict[str, Any]]:
    """Every corner of the city's ranking by the address ``listed`` would give it (before
    any ``-2``): its streets, and where other corners share them, a tag for its place.
    Each is found by its streets with its place tag too, as a page published while
    another corner shared its streets has that address (KC-02). An address without the
    tag whose streets are now shared names no one corner, so it is not here. A corner
    whose streets have no names, or with no place, has none. The corners in the city
    (``ranking.top``'s) come first: another of their streets beyond the city line does
    not take their address."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    if not path.exists():
        return {}
    shared = _shared(city)
    unnamed = ranking.label(pd.Series(dtype=object))
    now: dict[str, dict[str, Any]] = {}
    tagged: dict[str, dict[str, Any]] = {}
    rows = pd.concat(
        [ranking.top(path, 10**9, build.states(city)), ranking.read(path)], ignore_index=True
    )
    for _, row in rows.iterrows():
        name = ranking.label(row)
        where = pd.to_numeric(
            pd.Series([row.get("latitude"), row.get("longitude")]), errors="coerce"
        )
        lat, lon = (float(x) for x in where)
        if name == unnamed or not (math.isfinite(lat) and math.isfinite(lon)):
            continue
        lat, lon = round(lat, 6), round(lon, 6)
        corner = {"name": name, "lat": lat, "lon": lon, "rank": row.get("rank")}
        base = _base(name)
        tag = f"{base}-{_at(lat, lon)}"
        now.setdefault(tag if base in shared else base, corner)
        tagged.setdefault(tag, corner)
    return {**tagged, **now}


def kept(
    site: build.Site, city: build.City, on_lists: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """The corners whose page the published site has had (``site.published``) that are
    on none of the city's lists now (``on_lists``, ``listed``'s): each keeps its page at
    the same address, as it may have been shared. A corner now listed under another
    address is that listed corner, its page shown at the old address too. One the
    city's ranking cannot find stops the build: its page would be gone."""
    prefix = f"{city.id}/{FOLDER}/"
    wanted = sorted(a.removeprefix(prefix) for a in site.published if a.startswith(prefix))
    have = {c["slug"] for c in on_lists}
    wanted = [slug for slug in wanted if slug not in have]
    if not wanted:
        return []
    by_key = {_key(c["name"], c["lat"], c["lon"]): c for c in on_lists}
    ranked = _slugs(city)
    states = build.states(city)
    out = []
    for slug in wanted:
        found = ranked.get(slug)
        if found is None:
            raise ValueError(
                f"{city.name}: the published corner page {prefix}{slug} is not a corner of"
                f" the ranking in {city.folder}; its page would be gone"
            )
        now = by_key.get(_key(found["name"], found["lat"], found["lon"]))
        if now is not None:
            out.append({**now, "slug": slug})
            continue
        corner = {k: v for k, v in found.items() if k != "rank"} | {"slug": slug, "kept": True}
        state = states.change(found.get("rank")) if states is not None else None
        if state is not None and state.get("state") in ("noted", "watching"):
            corner["change"] = changed.note(state)
        out.append(corner)
    return out


def _places(city: build.City) -> list[tuple[float, float]]:
    """Where each corner of the city's ranking is, to the 6 places the map and the
    corner pages keep, for ``on_map`` to tell close corners apart."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    if not path.exists():
        return []
    rows = pd.read_csv(path, usecols=["latitude", "longitude"])
    return [
        (round(float(la), 6), round(float(lo), 6))
        for la, lo in zip(rows["latitude"], rows["longitude"], strict=True)
        if math.isfinite(la) and math.isfinite(lo)
    ]


def on_map(
    city: build.City, lat: float, lon: float, name: str | None = None
) -> dict[str, tuple[int, int]]:
    """Where the city's crash map still lists the corner at (``lat``, ``lon``), beyond
    the first ``build.TOP`` the city page lists: by list (``risk``, the map's risky
    intersections; ``unusual``, its corners with more crashes than similar ones, as the
    site numbers them), the corner's number and how many the list holds. Nothing for a
    corner on neither, or a city with no map. An entry within ``build.SAME_CORNER`` is
    the corner's only if no other corner of the ranking (``_places``) is nearer to it,
    and it is not named for another corner than ``name`` (when given): a corner that has
    left a list never takes a close neighbour's number there, even one of the same
    name."""
    page = build.found(city, "crash-map.html")
    if page is None:
        return {}
    text = page.read_text()
    risky: Any = None
    if (start := build.MAP_RANKED.search(text)) is not None:
        try:
            risky = json.JSONDecoder().raw_decode(text, start.end())[0]
        except ValueError:
            risky = None
    places: list[tuple[float, float]] | None = None
    found: dict[str, tuple[int, int]] = {}
    for view, corners in (
        ("risk", risky if isinstance(risky, list) else []),
        ("unusual", build._map_unusual(city)),
    ):
        for corner in corners:
            number, la, lo = (corner.get(k) for k in ("c", "lat", "lon"))
            if not (isinstance(number, int) and build.on_earth(la) and build.on_earth(lo)):
                continue
            if name is not None and corner.get("n") not in (None, name):
                continue
            if not (abs(la - lat) <= build.SAME_CORNER and abs(lo - lon) <= build.SAME_CORNER):
                continue
            if places is None:
                places = _places(city)
            gap = math.hypot(la - lat, lo - lon)
            # Nearer by more than rounding (about 0.2 m) is another corner's entry.
            if any(math.hypot(la - a, lo - b) < gap - 2e-6 for a, b in places):
                continue
            found[view] = (number, len(corners))
            break
    return found


def _rank_at(city: build.City, lat: float, lon: float) -> int | None:
    """The rank of the one corner of the city's ranking at (``lat``, ``lon``), placed to
    the 6 places the corner pages keep; ``None`` for none or more than one."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    if not path.exists():
        return None
    table = build._table(path)
    here = (table.latitude.round(6) == lat) & (table.longitude.round(6) == lon)
    ranks = table.loc[here, "rank"].tolist()
    return int(ranks[0]) if len(ranks) == 1 else None


def _where_listed(city: build.City, corner: dict[str, Any]) -> dict[str, tuple[int, int]]:
    """Where the crash map lists a kept corner: from the corner states the report step
    wrote with the map (``States.on_map``, as they say how many risky corners the map
    shows), when they know its rank; else read from the map itself (``on_map``)."""
    path = city.folder / "ranking" / "intersection_ranking.csv"
    written = corner_states.path_for(path).exists()
    states = build.states(city) if written else None
    rank = _rank_at(city, corner["lat"], corner["lon"]) if states is not None else None
    if states is not None and rank is not None:
        return states.on_map(rank)
    return on_map(city, corner["lat"], corner["lon"], corner.get("name"))


def _still_listed(city: build.City, corner: dict[str, Any]) -> str:
    """The kept page's lead: that the corner is on neither list only when that is so,
    and otherwise which of the crash map's lists still holds it, with its number."""
    where = _where_listed(city, corner)
    if not where:
        return (
            f"This intersection is no longer on {e(city.name)}'s lists: it is not listed as"
            " a risky intersection, or as having more crashes than similar intersections."
        )
    words = {
        "risk": ("risky intersection", "s"),
        "unusual": ("intersection", "s with more crashes than similar ones"),
    }
    said = " and ".join(
        f"#{number} of the {total} {''.join(words[view])}"
        if total != 1
        else f"the only {words[view][0]}{words[view][1][1:]}"
        for view, (number, total) in where.items()
    )
    lead = f"This is {said} on the {e(city.name)} crash map."
    if "unusual" not in where:
        lead += " It is not on the list of intersections with more crashes than similar ones."
    return lead


def _tell(site: build.Site, city: build.City, corner: dict[str, Any]) -> str:
    """The line asking for a change made or planned at the corner (``change_tips``)."""
    at = f"{city.id}/{FOLDER}/{corner['slug']}/index.html"
    return change_tips.line(
        site.contact,
        f"{corner['name']}, {city.name}",
        f"{site.url or ''}/{at}".lstrip("/"),
        build.tell_root(site, "../../../"),
    )


def kept_page(
    site: build.Site, city: build.City, corner: dict[str, Any], data: dict[str, Any] | None = None
) -> str:
    """The page a corner keeps once it has left the city's lists (``kept``): a plain
    note that it is no longer listed there, and where the crash map still lists it
    (``on_map``), any change note, and its crash history from the crash map (``data``,
    ``held``'s, read here when not given); nothing on how sure a list was of it."""
    at = f"{corner['lat']:.5f},{corner['lon']:.5f}"
    crash_map = f"../../crash-map.html#{at},18"
    story = corner_history.section(held(city, site) if data is None else data, corner, crash_map)
    change = corner.get("change")
    body = (
        f"<h1>{e(corner['name'])}</h1>"
        f'<p class="lead">{_still_listed(city, corner)}</p>'
        "<p>It was on a list when this page was made. The lists change as new crash"
        " records come in and as the way intersections are compared is updated. The page"
        " stays here because its address may have been shared.</p>"
        + (f'<p class="change-note">{e(change)}</p>' if change else "")
        + _tell(site, city, corner)
        + build.caution_block(city)
        + _street_note(city, corner)
        + f'<p><a class="button" href="{e(crash_map)}">Open on the crash map</a></p>'
        + story
        + f'<p><a href="../../index.html">More about {e(city.name)}</a></p>'
        f'<p class="sub">{e(build.CRASH_CREDIT)}</p>'
    )
    trail = [(city.name, "../../index.html"), (corner["name"], None)]
    return build.shell(site, f"{corner['name']}, {city.name}", body, depth=3, trail=trail)


def pages(site: build.Site, city: build.City) -> dict[str, str]:
    """The city's corner pages, by their path under the city's folder: one for each
    corner on its lists (``listed``), and the pages kept for those that have left them
    (``kept``)."""
    data = held(city, site)
    on_lists = listed(city)
    return {
        f"{FOLDER}/{corner['slug']}/index.html": (
            kept_page(site, city, corner, data)
            if corner.get("kept")
            else page(site, city, corner, data)
        )
        for corner in [*on_lists, *kept(site, city, on_lists)]
    }
