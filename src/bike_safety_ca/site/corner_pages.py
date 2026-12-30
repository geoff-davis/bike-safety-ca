"""A page for each corner a city page or its walking map lists, at a short address of its
own (``<city>/corner/<streets>/``): the address someone sends a council member, and what
its share card hangs on.

One page covers both ways of getting about: a biking part and, where the city has a
walking map, a walking part (Geoff, 2026-12-27). Each says only what the city page and
that map already say about the corner: its ranks, its counts, what its crashes share and
what is worth looking at, the timeline the map's pop-up shows (``corner_history``), and a
link that opens the corner on the map. The street changes recorded there come once, after
both. A corner on the walking list alone has a page too, unless it rests on too few
crashes; it takes the address a biking corner there would have, so the two never clash
and a corner that moves from one list to the other keeps its page.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from html import escape as e
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pandas as pd

from bike_safety_ca.report import changed, corner_clues, corner_states, ranking
from bike_safety_ca.site import (
    build,
    change_tips,
    corner_drawings,
    corner_history,
    corner_parts,
    violations,
    walking_corners,
    why_here,
)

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
                    corner["weak"] = corner["few"] = True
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
            corner["few"] = ranking._weak(row)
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


def _key_of(corner: dict[str, Any]) -> tuple[str, float, float]:
    return _key(corner["name"], corner["lat"], corner["lon"])


def _walker(foot: walking_corners.Walking | None) -> dict[Any, walking_corners.Corner]:
    """The corners of the walking map's list, by place (``_key``)."""
    return {
        _key(c.name, round(c.lat, 6), round(c.lon, 6)): c for c in (foot.corners if foot else ())
    }


def walking_only(
    site: build.Site | None,
    city: build.City,
    on_lists: list[dict[str, Any]],
    foot: walking_corners.Walking | None,
) -> list[dict[str, Any]]:
    """The corners on the walking map's list that are on neither biking list
    (``on_lists``), in its order: each gets a page, at the address its place in the biking
    ranking gives it (``_slugs``). One with too few crashes keeps only its link to the map,
    unless the published site has had its page."""
    have = {_key_of(c) for c in on_lists}
    wanted = {key: c for key, c in _walker(foot).items() if key not in have}
    unnamed = ranking.label(pd.Series(dtype=object))
    if not wanted:
        return []
    ranked = _slugs(city)
    # The address without a place tag comes later in ``_slugs``, so it wins.
    address = {_key_of(c): slug for slug, c in ranked.items()}
    prefix = f"{city.id}/{FOLDER}/"
    had = {
        _key_of(ranked[slug])
        for a in (site.published if site is not None else ())
        if a.startswith(prefix) and (slug := a.removeprefix(prefix)) in ranked
    }
    states = build.states(city)
    taken = {c["slug"] for c in on_lists}
    found = []
    for key, c in wanted.items():
        if c.name == unnamed or (c.few and key not in had):
            continue
        lat, lon = round(c.lat, 6), round(c.lon, 6)
        slug = address.get(key, f"{_base(c.name)}-{_at(lat, lon)}")
        if slug in taken:
            slug = f"{_base(c.name)}-{_at(lat, lon)}"
        taken.add(slug)
        corner: dict[str, Any] = {"name": c.name, "lat": lat, "lon": lon, "slug": slug}
        rank = ranked.get(slug, {}).get("rank")
        state = states.change(rank) if states is not None and rank is not None else None
        if state is not None and state.get("state") in ("noted", "watching"):
            corner["change"] = changed.note(state)
        found.append(corner)
    return found


def every(
    site: build.Site | None, city: build.City, foot: walking_corners.Walking | None
) -> list[dict[str, Any]]:
    """Every corner of the city with a page: those on the biking lists (``listed``), those
    on the walking list alone (``walking_only``), then, with ``site``, those whose
    published page is kept (``kept``)."""
    on_lists = listed(city)
    on_lists += walking_only(site, city, on_lists, foot)
    return [*on_lists, *(kept(site, city, on_lists) if site is not None else [])]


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


def by_place(
    city: build.City,
    site: build.Site | None = None,
    foot: walking_corners.Walking | None = None,
) -> Pages:
    """From the city page, the address of each page the city's corners have, by the
    corner (its streets and place, ``_key``): whichever list gave it one, the walking one
    too with ``foot``, then the pages kept from the published site (``kept``, with
    ``site``). For the walking list's rows, and the rows of the city
    page's "Show more" folds and its changed corners, which get no page of their own
    (Geoff, 2026-12-19): read once for the page."""
    found: Pages = {}
    for corner in every(site, city, foot):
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


KIND = {"bike": "bike", "walk": "pedestrian"}
MAP = {"bike": "biking", "walk": "walking"}
FILE = {"bike": "crash-map.html", "walk": build.WALKING_MAP}


def held(city: build.City, site: build.Site | None = None, mode: str = "bike") -> dict[str, Any]:
    """What the city's crash map (or, for ``walk``, its walking map) embeds for the corner
    pages' crash history, nothing without a map; with the site, the changes its dated
    street change lists give the city as well (``corner_history.listed_changes``), so a
    change on a list shows on the page before the map is made again."""
    found = build.found(city, FILE[mode])
    data = corner_history.map_data(found.read_text()) if found is not None else {}
    if data and site is not None and site.repo is not None:
        listed = corner_history.listed_changes(site.repo / "config" / "streets", city.name)
        data["EVENTS"] = corner_history.merged(data.get("EVENTS") or [], listed)
    return data


@dataclass(frozen=True)
class Known:
    """What every corner page of a city is written from, read once: its two maps' crashes
    and changes (``held``), its walking map's list, and the students biking through each
    corner on their way to school, by place (``_key``)."""

    bike: dict[str, Any]
    walk: dict[str, Any]
    foot: walking_corners.Walking | None = None
    students: dict[tuple[str, float, float], int] = field(default_factory=dict)
    more: More | None = None

    def of(self, mode: str) -> dict[str, Any]:
        return self.walk if mode == "walk" else self.bike


@dataclass(frozen=True)
class More:
    """What the further parts of a city's corner pages are written from (``corner_parts``),
    read once for all of them: by place (``_key``) unless said."""

    corners: list[dict[str, Any]] = field(default_factory=list)  # every page's
    rows: dict[str, dict[Any, pd.Series]] = field(default_factory=dict)  # mode -> its ranking
    usual: dict[tuple[str, Any], dict[str, float]] = field(default_factory=dict)
    above: dict[tuple[str, Any], set[str]] = field(default_factory=dict)
    plan: dict[str, Any] | None = None  # by the corner's address
    uses: dict[Any, Any] = field(default_factory=dict)
    studies: list[dict[str, Any]] = field(default_factory=list)
    streets: dict[str, Any] = field(default_factory=dict)
    labels: list[list[Any]] = field(default_factory=list)
    drawings: dict[Any, str] = field(default_factory=dict)  # its crashes' diagrams
    violations: dict[Any, violations.Violation] = field(default_factory=dict)  # biking's


def _spot(corner: Any) -> tuple[float, float]:
    return round(float(corner["lat"]), 6), round(float(corner["lon"]), 6)


def _counted(about: Known, corner: dict[str, Any], mode: str, city: build.City) -> list[Any]:
    """The corner's crashes its pattern is of: those in its list's years."""
    data = about.of(mode)
    rows = corner_history.crashes(data, corner) if _drawn(data) else []
    return _within(rows, _years(about, mode, city))


def _years(about: Known, mode: str, city: build.City) -> tuple[int, int] | None:
    """The years a list's crashes are of: the biking ranking's, or the walking list's own."""
    if mode == "bike":
        return build.ranked_years(city)
    return about.foot.years if about.foot is not None else None


def _within(rows: list[Any], years: tuple[int, int] | None) -> list[Any]:
    if years is None:
        return rows
    return [r for r in rows if years[0] <= int(r.get("y") or 0) <= years[1]]


def _placed(rows: list[Any]) -> list[Any]:
    """The crashes at an intersection, that count: the city's others are compared with."""
    return [r for r in rows if r.get("la") and not r.get("eg") and r.get("si") is not None]


def more(site: build.Site, city: build.City, about: Known, corners: list[dict[str, Any]]) -> More:
    """``More`` for a city's pages."""
    from bike_safety_ca.actions import facts  # it imports the site build

    rows: dict[str, dict[Any, pd.Series]] = {}
    usual: dict[tuple[str, Any], dict[str, float]] = {}
    above: dict[tuple[str, Any], set[str]] = {}
    broken: dict[Any, violations.Violation] = {}
    for mode, name in (("bike", "intersection_ranking.csv"), ("walk", WALKING_RANKING)):
        path = city.folder / "ranking" / name
        if path.exists():
            table = build._table(path)
            rows[mode] = {
                (round(float(r.latitude), 6), round(float(r.longitude), 6)): r
                for _, r in table.iterrows()
            }
        walking = mode == "walk"
        inside = _placed(_within(about.of(mode).get("DATA") or [], _years(about, mode, city)))
        whole = corner_parts.tally(inside, walking)
        causes = violations.tally(inside)
        tests: dict[Any, tuple[int, int, int, int]] = {}
        for corner in corners:
            counted = _counted(about, corner, mode, city)
            here = corner_parts.tally(_placed(counted), walking)
            spot = (mode, _spot(corner))
            if not walking and (
                most := violations.commonest(
                    violations.tally(counted), causes - violations.tally(_placed(counted))
                )
            ):
                broken[_spot(corner)] = most
            usual[spot] = {}
            # Every pattern with enough crashes to be shown, not only those that are.
            for key, (has, known_) in corner_parts.tally(counted, walking).items():
                others, total = corner_parts.elsewhere(whole, here, key)
                if known_ >= corner_clues.LEAST and total:
                    usual[spot][key] = others / total
                    # Going straight has its own rule (``_straight``), and as a further test
                    # here it would raise the bar for every other pattern.
                    if key != "straight":
                        tests[(*spot, key)] = (has, known_, others, total)
        for m, spot_, key in corner_parts.well_above(tests):
            above.setdefault((m, spot_), set()).add(key)
    places = [{"id": c["slug"], **{k: c[k] for k in ("name", "lat", "lon")}} for c in corners]
    plan = build.plan_lines(
        site, city, {"city": {"id": city.id, "name": city.name}, "watch": places}
    )
    uses: dict[Any, Any] = {}
    studies: list[dict[str, Any]] = []
    if tuple(getattr(city, "routes", None) or ()):
        studies = build.study_links(city.folder, city)
        points = [(c["lat"], c["lon"]) for c in corners]
        found_ = facts.route_use(build.route_studies(city), points)
        uses = {_spot(c): use for c, use in zip(corners, found_, strict=True)}
    page = build.found(city, FILE["bike"])
    drawn = corner_history.map_data(page.read_text(), ("STREETS", "LABELS")) if page else {}
    years = build.ranked_years(city)
    drawings: dict[Any, str] = {}
    if page and years is not None:
        with_crashes = [_spot(c) for c in corners if _counted(about, c, "bike", city)]
        found_at = corner_drawings.drawn(page, with_crashes, years)
        drawings = {spot: corner_parts.diagrams(seen, years) for spot, seen in found_at.items()}
    return More(
        corners, rows, usual, above, plan, uses, studies,
        drawn.get("STREETS") or {}, drawn.get("LABELS") or [], drawings, broken,
    )  # fmt: skip


def _violation(
    city: build.City, corner: dict[str, Any], held_: More | None
) -> tuple[violations.Violation | None, str]:
    """The corner's most common violation, if one is said, and what is said of it there."""
    found = held_.violations.get(_spot(corner)) if held_ is not None else None
    return found, violations.note(city.id, corner["name"], found) if found is not None else ""


def _said_more(
    site: build.Site,
    city: build.City,
    about: Known,
    corner: dict[str, Any],
    mode: str,
    found: Any,
    signal: str = "",
) -> tuple[str, str, str]:
    """A side's further parts: what its crashes share, the estimate, how they happened."""
    held_ = about.more
    if held_ is None:
        return "", "", ""
    spot = _spot(corner)
    # The city's shares and the count are of the same crashes the page's list counts.
    common = corner_parts.common(
        found,
        mode,
        city.name,
        held_.usual.get((mode, spot), {}),
        held_.above.get((mode, spot), set()),
        *(_violation(city, corner, held_) if mode == "bike" else (None, "")),
        signal,
    )
    years = _years(about, mode, city)
    beside = corner_parts.compared(
        held_.rows.get(mode, {}).get(spot),
        mode,
        years,
        build._how_link(site, corner_parts.HOW[mode], "How we work this out", "../../../"),
    )
    rows = _counted(about, corner, mode, city)
    how = corner_parts.movements(rows) if mode == "walk" else held_.drawings.get(spot, "")
    return common, beside, how


def known(site: build.Site, city: build.City) -> Known:
    foot = build.on_foot(city)
    return Known(held(city, site), held(city, site, "walk") if foot is not None else {}, foot)


def _students(city: build.City, corners: list[dict[str, Any]]) -> dict[Any, int]:
    from bike_safety_ca.actions import facts  # it imports the site build

    if not corners or not tuple(getattr(city, "routes", None) or ()):
        return {}
    uses = facts.route_use(build.route_studies(city), [(c["lat"], c["lon"]) for c in corners])
    return {
        _key_of(c): round(use.people("bike", schools_only=True))
        for c, use in zip(corners, uses, strict=True)
    }


def _drawn(data: dict[str, Any]) -> bool:
    """Whether a map gives its crashes, their places and its months: without them a page
    would say there are none (CH-02)."""
    return (
        isinstance(data.get("DATA"), list)
        and isinstance(data.get("TIMELINE"), dict)
        and isinstance(data.get("SITES"), list)
    )


def _events(about: Known, corner: dict[str, Any]) -> list[dict[str, Any]]:
    """The street changes either map has at the corner, each once, in date order."""
    found: dict[tuple[int, str], dict[str, Any]] = {}
    for data in (about.bike, about.walk):
        if _drawn(data):
            for change in corner_history.changes(data, corner):
                found.setdefault((change["start"], change["label"]), change)
    return [found[key] for key in sorted(found)]


def _bike_ranks(site: build.Site, city: build.City, corner: dict[str, Any]) -> str:
    """The corner's place on each biking list, with the notes the city page gives it there."""
    ranks = []
    for view, words in (
        ("unusual", "More crashes than similar intersections"),
        ("risk", "Risky intersection"),
    ):
        if view not in corner:
            continue
        note = build.line_note(site, city, view, corner[view], corner["name"])
        if road := build.road_note(city, view, corner[view], corner["name"]):
            note += f" · {road}"  # it runs on from the city's name
        ranks.append(f"<li><strong>{words} #{corner[view]}</strong> in {e(city.name)}{note}</li>")
    return f'<ul class="corner-facts">{"".join(ranks)}</ul>' if ranks else ""


def _bike_opens(city: build.City, corner: dict[str, Any]) -> str:
    """The crash map's address at the corner, from its page.

    The map opens on the corner's recorded crashes, close enough for their collision
    diagrams, as "See this intersection's crashes" leaves it (Geoff, 2026-12-16: "let's
    make them visible"): what the lists say is on this page already. The corner is named
    by its place in whichever list's view holds it, the risky list's first (CP-02)."""
    places = build.map_places(city)

    def here(pin: str | None) -> bool:
        # A pin of the corner's number and streets that is somewhere else is another
        # corner's, from a map made before the ranks moved (CP-02).
        try:
            lat, lon = (float(x) for x in (pin or "").split(","))
        except ValueError:
            return False
        near = build.SAME_CORNER
        return abs(lat - corner["lat"]) <= near and abs(lon - corner["lon"]) <= near

    pins = [places[v].get((corner[v], corner["name"])) for v in ("risk", "unusual") if v in corner]
    place = next((p for p in pins if here(p)), None)
    # The corner alone, no framing: a corner come to unframed is shown with the crashes
    # beyond the city line too, where it has some (CD-02). With no pin, the map opens
    # close on the place, naming no corner.
    return f"../../crash-map.html{f'?corner={place}' if place else _near_place(corner)}"


def _near_place(corner: dict[str, Any]) -> str:
    return f"#{corner['lat']:.5f},{corner['lon']:.5f},18"


def _clues(why: str, look: list[tuple[str, corner_clues.Source | None]]) -> str:
    """What the corner's crashes share and what is worth looking at, as the city page says
    them; "" with neither."""
    ways = "; ".join(
        e(what) + (f' (<a href="{e(src.url)}">{e(src.short)}</a>)' if src else "")
        for what, src in look
    )
    out = f"<dt>Why here</dt><dd>{e(why)}</dd>" if why else ""
    if ways:
        out += f"<dt>Worth looking at</dt><dd>{ways[0].upper()}{ways[1:]}.</dd>"
    return f'<dl class="clues">{out}</dl>' if out else ""


def _side(
    mode: str,
    about: Known,
    corner: dict[str, Any],
    events: list[dict[str, Any]],
    opens: str,
    before: str,
    after: str = "",
    how: str = "",
) -> str:
    """One way of getting about on the corner's page: what its lists say (``before``), its
    crashes on a timeline, and the map. A corner with no crash of the kind says so."""
    data = about.of(mode)
    drawn = _drawn(data)
    rows = corner_history.crashes(data, corner) if drawn else []
    picture = corner_history.picture(rows, data["TIMELINE"], events, KIND[mode]) if rows else ""
    if picture:
        picture = (
            f'<figure class="corner-history">{picture}'
            f"{corner_history.key(rows, data['TIMELINE'])}</figure>"
        )
    none = "" if rows or not drawn else f"<p>No {KIND[mode]} crash is on record here.</p>"
    # No count here: a list counts its own years, the map every crash it draws.
    label = f"{'See its crashes' if rows else 'Open'} on the {MAP[mode]} map"
    return (
        f'<section class="corner-side"><h2>{MAP[mode].capitalize()}</h2>{before}{none}{after}'
        f'{picture}{how}<p><a class="button" href="{e(opens)}">{label}</a></p></section>'
    )


def _so_far(about: Known, corner: dict[str, Any], mode: str) -> str:
    """The count of a corner's crashes, for a page whose list does not say it."""
    data = about.of(mode)
    rows = corner_history.crashes(data, corner) if _drawn(data) else []
    if not rows:
        return ""
    worst = Counter(str(row.get("sv")) for row in rows)
    bad = walking_corners.how_bad(worst["1"], worst["2"])
    since = str(data["TIMELINE"].get("a"))[:4]
    kind = f"{KIND[mode]} crash{'' if len(rows) == 1 else 'es'}"
    return f"<p>{len(rows):,} {kind} on record since {since}{bad}.</p>"


@dataclass(frozen=True)
class Point:
    """Something a corner's crashes share that has a "Worth looking at" of its own, as the
    page says both: for the slide decks, which have room for one."""

    key: str
    label: str
    has: int
    known: int
    crashes: int
    look: str
    # Its share at the city's other intersections, only where the page says "well above" it.
    elsewhere: float | None = None


def _points(
    about: Known,
    corner: dict[str, Any],
    mode: str,
    patterns: list[corner_clues.Shared],
    look: Callable[[str], tuple[str, corner_clues.Source | None] | None],
    violation: violations.Violation | None = None,
) -> tuple[Point, ...]:
    """The ``patterns`` the page gives a way to look at, in its order, but for the one its
    line on the most common ``violation`` replaces (``corner_parts.common``)."""
    held_, spot = about.more, (mode, _spot(corner))
    usual = held_.usual.get(spot, {}) if held_ is not None else {}
    above = held_.above.get(spot, set()) if held_ is not None else set()
    return tuple(
        Point(
            p.key,
            corner_parts.WORDS[mode][p.key],
            p.has,
            p.known,
            p.crashes,
            way[0],
            usual.get(p.key) if p.key in above else None,
        )
        for p in patterns
        if (way := look(p.key))
        and not (p.key == "signal" and violation and violation.cause == violations.SIGNALS)
    )


@dataclass(frozen=True)
class Words:
    """What a corner's page says of one way of getting about, in the page's own HTML, and
    the ``points`` of it a slide has room for."""

    said: str  # its places on the lists, its record, what its crashes share, what to look at
    beside: str = ""  # the comparison with similar intersections and our estimate
    how: str = ""  # how its crashes happened
    points: tuple[Point, ...] = ()


def bike_words(
    site: build.Site, city: build.City, corner: dict[str, Any], about: Known
) -> Words | None:
    """The biking words of a corner on a biking list; None for any other."""
    said = _said(corner)
    if not said:
        return None
    years = build.ranked_years(city)
    rows = corner_history.crashes(about.bike, corner) if _drawn(about.bike) else []
    if years is not None:
        rows = [r for r in rows if years[0] <= int(r.get("y") or 0) <= years[1]]
    shared = corner_clues.shared(rows)
    control = why_here.controls(getattr(city, "id", "")).get(corner["name"], "")
    before = _bike_ranks(site, city, corner) + f'<p class="big">{e(said[0])}</p>'
    look = [] if corner.get("few") else why_here.look(shared, control)
    keys = [] if corner.get("few") else [p.key for p in corner_clues.strongest(shared)]
    signal = corner_clues.signal_said(keys, control, walking=False)
    common, beside, how = _said_more(site, city, about, corner, "bike", shared, signal)
    # The comparison has its own account of the estimate.
    told = {str(corner.get("why"))} if beside else set()
    before += "".join(f"<p>{e(line)}</p>" for line in said[1:] if line not in told)
    before += common + _clues("" if common else why_here.why(shared), look)
    points = _points(
        about,
        corner,
        "bike",
        [] if corner.get("few") else corner_clues.strongest(shared),
        lambda key: corner_clues.look(key, control),
        _violation(city, corner, about.more)[0],
    )
    return Words(before, beside, how, points)


STRAIGHT_OVER = 1.25


def _straight(about: Known, corner: dict[str, Any], city: build.City) -> list[corner_clues.Shared]:
    """That the driver was going straight in the corner's pedestrian crashes: as common there
    as any pattern the page shows, and ``STRAIGHT_OVER`` times its share at the city's other
    intersections, as it is about half of the crashes everywhere."""
    usual = about.more.usual.get(("walk", _spot(corner)), {}) if about.more is not None else {}
    if "straight" not in usual:
        return []
    rows = _counted(about, corner, "walk", city)
    has, known_ = corner_parts.tally(rows, True).get("straight", (0, 0))
    if not corner_clues.enough(has, known_):
        return []
    if has / known_ < STRAIGHT_OVER * usual["straight"] - 1e-9:  # exactly that is enough
        return []
    return [corner_clues.Shared("straight", has, known_, len(rows))]


def walk_words(
    site: build.Site,
    city: build.City,
    corner: dict[str, Any],
    listed: walking_corners.Corner,
    about: Known,
) -> Words:
    """The walking words of a corner on the walking list (``listed``, its entry there)."""
    control = why_here.controls(getattr(city, "id", "")).get(listed.name, "")
    straight = [] if listed.few else _straight(about, corner, city)
    shown = [*listed.shared, *straight]
    keys = [] if listed.few else [p.key for p in corner_clues.strongest(listed.shared)]
    keys += [p.key for p in straight]
    signal = corner_clues.signal_said(keys, control, walking=True)
    common, beside, how = _said_more(site, city, about, corner, "walk", shown, signal)
    look = walking_corners.look(listed, control)
    look += [way for p in straight if (way := corner_clues.walking_look(p.key, control))]
    before = (
        '<ul class="corner-facts"><li><strong>More pedestrian crashes than similar'
        f" intersections #{listed.number}</strong> in {e(city.name)}"
        f"{build.walking_line_note(site, city, listed)}</li></ul>"
        f'<p class="big">{e(listed.words)}</p>'
        + common
        + _clues(
            "" if common else why_here.why(listed.shared, say=walking_corners.SAY),
            look,
        )
    )
    points = _points(
        about,
        corner,
        "walk",
        [] if listed.few else [*corner_clues.strongest(listed.shared), *straight],
        lambda key: corner_clues.walking_look(key, control),
    )
    return Words(before, beside, how, points)


def _bike_side(
    site: build.Site,
    city: build.City,
    corner: dict[str, Any],
    about: Known,
    events: list[dict[str, Any]],
) -> str:
    words = bike_words(site, city, corner, about)
    opens = _bike_opens(city, corner)
    if words is None:
        where = ""
        if not corner.get("kept"):
            listed = _where_listed(city, corner)
            where = f"It is not on {e(city.name)}'s biking lists."
            where = f"<p>{_still_listed(city, corner) if listed else where}</p>"
        how = about.more.drawings.get(_spot(corner), "") if about.more else ""
        # What its crashes share is said of a listed corner alone, but a violation this far
        # above the city's share is worth saying on any page.
        broken = _violation(city, corner, about.more)
        said_ = _so_far(about, corner, "bike") + where
        said_ += corner_parts.common([], "bike", city.name, {}, set(), *broken)
        return _side("bike", about, corner, events, opens, said_, how=how)
    return _side("bike", about, corner, events, opens, words.said + words.beside, how=words.how)


def _walk_side(
    site: build.Site,
    city: build.City,
    corner: dict[str, Any],
    listed: walking_corners.Corner | None,
    about: Known,
    events: list[dict[str, Any]],
) -> str:
    assert about.foot is not None
    # What the map tells its reader first, except what the page's own caution covers, as on
    # the city page.
    told = {build.reporting_caution(city), *build.reporting_notes(city)}
    notes = "".join(f'<p class="sub">{e(n)}</p>' for n in about.foot.notes if n not in told)
    if listed is None:
        why = (
            f"It is not on {e(city.name)}'s list of intersections with more pedestrian crashes"
            " than similar ones."
            if about.foot.ranked
            else f"{e(city.name)} has too few pedestrian crashes at intersections to say which"
            " of them stand out."
        )
        before = _so_far(about, corner, "walk") + f"<p>{why}</p>"
        opens = f"../../{build.WALKING_MAP}{_near_place(corner)}"
        return _side("walk", about, corner, events, opens, before, notes)
    words = walk_words(site, city, corner, listed, about)
    opens = f"../../{build._walking_address(listed)}"
    return _side("walk", about, corner, events, opens, words.said + words.beside, notes, words.how)


def _lead(city: build.City, corner: dict[str, Any], walk: walking_corners.Corner | None) -> str:
    """The page's first sentence, and its description: the lists the corner is on."""
    on = []
    if "unusual" in corner:
        on.append(
            f"#{corner['unusual']} among intersections with more bike crashes than similar ones"
        )
    if "risk" in corner:
        on.append(f"#{corner['risk']} among risky intersections for biking")
    if walk is not None:
        on.append(
            f"#{walk.number} among intersections with more pedestrian crashes than similar ones"
        )
    if not on:
        return ""
    several = f"{', '.join(on[:-1])} and {on[-1]}" if len(on) > 1 else on[0]
    return f"In {city.name}, this intersection is {several}."


def _licensed(credit: str) -> str:
    """A credit, escaped, with links to who made the street map and to its license."""
    linked = (
        '<a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'
        ' (<a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL</a>)'
    )
    return e(credit).replace("OpenStreetMap contributors (ODbL)", linked)


def page(
    site: build.Site, city: build.City, corner: dict[str, Any], about: Known | None = None
) -> str:
    """One corner's page: the lists it is on, then a biking part and a walking part, then
    the street changes recorded there (``about``, ``known``'s, read here when not given).
    A corner kept from the published site after leaving every list (``kept``) says so
    first. In a city with no walking map the page has the biking part alone."""
    about = known(site, city) if about is None else about
    walk = _walker(about.foot).get(_key_of(corner))
    events = _events(about, corner)
    caution = build.caution_block(city)
    if corner.get("kept"):
        lead = _still_listed(city, corner)
        opening = (
            f'<p class="lead">{lead}</p>'
            "<p>It was on a list when this page was made. The lists change as new crash"
            " records come in and as the way intersections are compared is updated. The page"
            " stays here because its address may have been shared.</p>"
        )
    else:
        # A corner with no number (too few crashes, or still watched) leads with its record.
        opening = f'<p class="lead">{e(_lead(city, corner, walk) or _said(corner)[0])}</p>'
    change = corner.get("change")
    sides = [_bike_side(site, city, corner, about, events)]
    if about.foot is not None:
        side = _walk_side(site, city, corner, walk, about, events)
        # The list that has the corner comes first.
        first = walk is not None and not _said(corner)
        sides = [side, *sides] if first else [*sides, side]
    students = about.students.get(_key_of(corner), 0)
    held_ = about.more
    osm = (
        f" {build.OSM_CREDIT if about.foot is None else build.OSM_WALKING}"
        if about.foot is not None or (held_ is not None and held_.streets)
        else ""
    )
    if any(said in s for said in corner_clues.SIGNAL_SAID.values() for s in sides):
        osm += f" {why_here.signal_credit(city.id)}"
    plan = routes = near = ""
    if held_ is not None:
        plan = corner_parts.planned(held_.plan, corner["slug"], events)
        routes = corner_parts.routes(held_.uses.get(_spot(corner)), held_.studies, corner)
        others = [c for c in held_.corners if c["slug"] != corner["slug"]]
        opens = _bike_opens(city, corner)
        near = (
            corner_parts.around(held_.streets, held_.labels, corner, others, opens)
            if held_.streets
            else ""
        ) + corner_parts.along(corner, others)
        near = f"<h2>Around this intersection</h2>{near}" if near else ""
    body = (
        f"<h1>{e(corner['name'])}</h1>"
        + opening
        + (f'<p class="change-note">{e(change)}</p>' if change else "")
        + change_tips.jump(site.contact)
        + caution
        + "".join(sides)
        + (
            '<p class="sub">A crash between a cyclist and a person walking is in both counts,'
            " so don't add them together.</p>"
            if about.foot is not None
            else ""
        )
        + (
            f"<p>On routes to schools, an estimated {students:,} students a day bike through.</p>"
            if students >= why_here.STUDENTS and "school" not in corner and not routes
            else ""
        )
        + plan
        + corner_history.changes_section(events)
        + _tell(site, city, corner)
        + routes
        + near
        + _street_note(city, corner)
        + "<p>A rank marks a place worth a closer look, not a finding. What is wrong at an"
        " intersection, and what to change, is for an engineer who has looked at it.</p>"
        + f'<p><a href="../../index.html">More about {e(city.name)}</a></p>'
        f'<p class="sub">{e(build.CRASH_CREDIT)}{_licensed(osm)}</p>'
    )
    trail = [(city.name, "../../index.html"), (corner["name"], None)]
    about_ = "walking and biking crashes" if _said(corner) else "pedestrian crashes"
    title = f"{corner['name']}, {city.name}" + (f": {about_}" if walk is not None else "")
    # No message to city staff here, only on the city page: one about a single corner can
    # read as a complaint (Geoff, 2026-12-17).
    # For a search result or a shared link: the record itself, where one list has the corner.
    record = str(corner.get("stands_out", "")) if walk is None else ""
    if walk is not None and not _said(corner):
        record = walk.words
    return build.shell(site, title, body, depth=3, trail=trail, described=record)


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
    # Read once while the files it comes from stay as they were: a city's page and its
    # corners' pages all ask.
    files = (path, path.with_name(WALKING_RANKING), corner_states.path_for(path))
    stamp = (
        city.id,
        *((str(f), f.stat().st_mtime_ns, f.stat().st_size) for f in files if f.exists()),
    )
    if stamp not in _SLUGS:
        _SLUGS.clear()
        _SLUGS[stamp] = _read_slugs(city, path)
    return _SLUGS[stamp]


WALKING_RANKING = "intersection_ranking_walking.csv"
_SLUGS: dict[tuple[Any, ...], dict[str, dict[str, Any]]] = {}  # the last city's


def _read_slugs(city: build.City, path: Path) -> dict[str, dict[str, Any]]:
    """``_slugs``'s reading of the ranking at ``path``. Not to be changed in place."""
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
    # A corner of the walking ranking that the biking one lacks, by its place tag, so the
    # page it had is found once it leaves the walking list too.
    on_foot = path.with_name(WALKING_RANKING)
    if on_foot.exists():
        known = {_key_of(c) for c in tagged.values()}
        for _, row in build._table(on_foot).iterrows():
            name, lat, lon = ranking.label(row), float(row.latitude), float(row.longitude)
            if name == unnamed or not (math.isfinite(lat) and math.isfinite(lon)):
                continue
            lat, lon = round(lat, 6), round(lon, 6)
            if _key(name, lat, lon) not in known:
                tagged.setdefault(
                    f"{_base(name)}-{_at(lat, lon)}", {"name": name, "lat": lat, "lon": lon}
                )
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
    """The box asking for an update about the corner (``change_tips``)."""
    at = f"{city.id}/{FOLDER}/{corner['slug']}/index.html"
    return change_tips.box(
        site.contact,
        f"{corner['name']}, {city.name}",
        f"{site.url or ''}/{at}".lstrip("/"),
        build.tell_root(site, "../../../"),
    )


def read(site: build.Site, city: build.City) -> tuple[Known, list[dict[str, Any]]]:
    """What the city's corner pages are written from, and the corners with one: read once,
    for the pages and for the slide deck."""
    about = known(site, city)
    corners = every(site, city, about.foot)
    about = replace(about, students=_students(city, corners), more=more(site, city, about, corners))
    return about, corners


def pages(site: build.Site, city: build.City) -> dict[str, str]:
    """The city's corner pages (``every``), by their path under the city's folder."""
    about, corners = read(site, city)
    return {
        f"{FOLDER}/{corner['slug']}/index.html": page(site, city, corner, about)
        for corner in corners
    }
