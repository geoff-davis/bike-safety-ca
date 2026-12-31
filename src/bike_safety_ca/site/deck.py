"""A short slide deck for each city, for city officials and staff (``<city>/deck/``).

It shows, at a high level and mostly in pictures, what the site offers a city: the crash
map, the risky and stand-out intersections, one stand-out intersection up close, the
routes to school where the city has a route study, and the county's hospital figures. It
does not assume the city's reports are public, so it never names them.

Every figure is read from the build's own data (the city's summary and ranking, the
crash map's own lists, the route study's export, the county's hospital report), and
every picture is taken from the city's maps by the build (``pictures``), never added by
hand. A slide whose figures or pictures the city lacks is left out.

Where the city has its walking map, the slides are those of ``deck_both`` instead: the
same tour with walking beside biking.

The page is plain HTML and CSS: one slide at a time on a wide screen (arrow keys, clicks
or the buttons), every slide one under the other on a phone, and one slide to a page
when printed.
"""

from __future__ import annotations

import html
import json
import posixpath
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any, TypeGuard

from bike_safety_ca.hospital import combined
from bike_safety_ca.report import movement, ranking
from bike_safety_ca.site import (
    build,
    corner_drawings,
    corner_pages,
    share,
    walking_corners,
    what_helps,
)

e = html.escape

FOLDER = "deck"  # under the city's folder: <city>/deck/index.html
# The pictures the build takes for the deck: file name, the crash map's view, and the
# window (also the picture's size). The windows differ from the city page's (900 by 600),
# so the deck's pictures are told apart from those.
WINDOW = (1200, 800)
# Up close, a smaller window, so the pop-up and the collision diagrams fill more of it.
CLOSE_WINDOW = (720, 480)
CLOSE_SCALE = 2  # taken in a window half as wide, so the drawings can be read on a phone
POPUP_WINDOW = (720, 560)  # taller: a pop-up can run long
STAND_OUT = "stand-out.webp"
RISKY = "risky.webp"
CORNER = "corner.webp"
DIAGRAMS = "diagrams.webp"
# The same of the walking map (``build.WALKING_MAP``), where the city has one.
WALK_ALL = "crash-map-walking.webp"
WALK_STAND_OUT = "stand-out-walking.webp"
WALK_RISKY = "risky-walking.webp"
# The deck's own route map in each way of getting there.
ROUTES_WALK = "routes-walking.webp"
ROUTES_BIKE = "routes-biking.webp"
DIAGRAM_ZOOM = 19  # the crash map's zoom where a corner's crashes are its collision diagrams
LOOKED = 10  # corners from the top of each list looked through for the one shown up close
CLEAR = 3  # drawings at a corner whose picture is easy to read; more overlap
READABLE = 7  # drawings at a corner shown beside its words; more cannot be told apart
SHOWN = 3  # stand-out intersections compared in bars
# The city page's own pictures the deck shows, as ``slides`` is told they were taken:
# the crash map's, and each route study's by its slug after this.
CRASH_SHOT = "crash-map"
ROUTES_SHOT = "routes:"


@dataclass(frozen=True)
class Corner:
    """A stand-out intersection as the city's crash map holds it (``ranking.held_unusual``)."""

    number: int
    name: str
    lat: float
    lon: float
    recorded: int
    usual: float
    # How many of its crashes on the map share a conflict, of how many, and the conflict.
    pattern: tuple[int, int, str] | None = None
    boundary: bool = False  # on the city line, shared with a neighbour
    across: tuple[str, ...] = ()  # the cities across it, where the map names them


# Under a corner on the city line, shown only where the city has none inside it to show.
ON_LINE = "On the city line, so a fix may need both cities."


@dataclass(frozen=True)
class Sketch:
    """What a slide says of the picture of a corner's crashes, from the map (``pick_sketch``)."""

    fatal: int  # of the crashes that share the conflict
    serious: int
    many: bool  # a drawing stands for two or more crashes, with their number in a circle
    left_out: bool  # some of the corner's crashes are in a count and not drawn
    onward: bool = False  # a dashed line carries a turn on past the crash
    straight: bool = False  # a turn's arrow looks straight, and has no such line


@dataclass(frozen=True)
class Study:
    slug: str  # the route study's folder on the site: routes-<slug>
    noun: str  # what its destinations are: schools, stations or destinations
    places: int  # how many destinations
    priorities: int  # its priority places on the cycling routes (all modes if none)
    mode: str  # "cycling" when ``priorities`` counts the cycling list alone, else ""


@dataclass(frozen=True)
class Hospital:
    """The county's bike injuries treated in hospital (its report's own tables)."""

    county: str
    years: str  # the years the rates are for, such as 2023–2024
    all_ages: tuple[float, float]  # visits and admissions per 100,000 a year, low and high
    by_age: tuple[tuple[str, float, float], ...]  # age, low, high
    # The most any age group's share with a motor vehicle involved can be, in percent.
    vehicle_most: int | None = None
    county_id: str = ""  # the county's page on the site, county/<id>/
    # Every age group the report lists has a rate in ``by_age``: only then can one be
    # said to be above all the others (DC-01).
    every_age: bool = True


@dataclass
class Facts:
    city: str
    period: str = ""  # the crash records' span in words, such as 2015 to December 2026
    cyclist: int = 0
    child: int = 0
    child_label: str = ""
    risky: int = 0  # intersections the crash map ranks
    ranked_years: tuple[int, int] | None = None
    corners: list[Corner] = field(default_factory=list)
    close: Corner | None = None  # the one shown up close
    alike: Corner | None = None  # the one whose crashes are shown to have something in common
    could_sketch: list[Corner] = field(default_factory=list)  # those it is picked from, in order
    sketch: Sketch | None = None  # of ``alike``, once it is picked
    opens_corner: bool = False  # the crash map's address can open a corner's pop-up
    study: Study | None = None
    hospital: Hospital | None = None
    # Walking, from the city's walking map and its corner pages (``add_walking``).
    foot: walking_corners.Walking | None = None  # None: the city has no walking map
    first: int | None = None  # the year the counts of both begin
    fatal: int = 0  # bike crashes, as the city's page counts them
    serious: int = 0
    walk_risky: int = 0  # intersections the walking map ranks
    walk_corners: list[walking_corners.Corner] = field(default_factory=list)  # surest first
    closes: list[UpClose] = field(default_factory=list)  # what ``up_close`` is picked from
    up_close: UpClose | None = None
    walking_leads: bool = True  # which way of getting about comes first (``build``)
    helps: list[tuple[bool, what_helps.Line]] = field(default_factory=list)  # walking or not
    caution: str = ""  # on the city's police reports, where some appear to be missing


@dataclass(frozen=True)
class Side:
    """A corner shown up close for walking or for biking, in its own page's figures."""

    name: str
    page: str  # its page, from the city's folder
    seen: int
    usual: float
    point: corner_pages.Point  # what its crashes share, and what to look at
    boundary: bool  # on the city line
    across: tuple[str, ...]
    corner: Corner | None = None  # as the crash map holds it: the biking one


@dataclass(frozen=True)
class UpClose:
    """One corner on both lists, or one of each list, or of one list alone."""

    walk: Side | None
    bike: Side | None

    @property
    def one(self) -> bool:
        return bool(self.walk and self.bike and self.walk.page == self.bike.page)


HELPS = 3  # lines of what could help on a slide, of both ways of getting about


def pick_helps(
    walk: Sequence[what_helps.Line], bike: Sequence[what_helps.Line], walking_leads: bool
) -> list[tuple[bool, what_helps.Line]]:
    """The first of each list and, with room, the next of the list that leads, else of the
    other; those of the list that leads first."""
    first, second = (walk, bike) if walking_leads else (bike, walk)
    many = min(len(first), HELPS - min(len(second), 1))
    return [(walking_leads, x) for x in first[:many]] + [
        (not walking_leads, x) for x in second[: HELPS - many]
    ]


def _number(value: object) -> TypeGuard[float]:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _count(value: object) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def _place(name: str, lat: float, lon: float) -> tuple[str, float, float]:
    return name, round(float(lat), 5), round(float(lon), 5)


def usual_of(said: str) -> float:
    """The number in a walking list's "about 4.1"."""
    at = re.search(r"\d+(?:\.\d+)?", said)
    return float(at[0]) if at else 0.0


def add_walking(
    found: Facts,
    site: build.Site,
    city: build.City,
    map_text: str,
    read: tuple[corner_pages.Known, list[dict[str, Any]]] | None = None,
) -> Facts:
    """The walking half of the deck: the walking map's own list and counts, and the corner
    pages' own words (``corner_pages.read``)."""
    foot = build.on_foot(city)
    if foot is None:
        return found
    about, corners = read or corner_pages.read(site, city)
    found.foot = foot
    found.alike = None  # until a picture of it is picked (``pick_sketch``)
    counted = build.glance(city).years  # the span the city's page gives both counts
    found.first = counted[0] if counted else None
    found.walk_risky = ranked_count(map_text)
    found.walk_corners = [c for c in foot.corners if not c.few]
    found.walking_leads = build.walking_leads(city)
    found.caution = build.reporting_caution(city) or ""
    cities = build.city_patterns(site)
    found.helps = pick_helps(
        what_helps.choose(cities, city.id, True),
        what_helps.choose(cities, city.id, False),
        found.walking_leads,
    )
    found.closes = _closes(site, city, found, about, corners)
    found.up_close = found.closes[0] if found.closes else None
    return found


def _half(point: corner_pages.Point) -> bool:
    """At least half of a corner's crashes: fewer is a weak answer to what they have in
    common (``_alike``)."""
    return 2 * point.has >= point.known


def _closes(
    site: build.Site,
    city: build.City,
    found: Facts,
    about: corner_pages.Known,
    corners: Sequence[dict[str, Any]],
) -> list[UpClose]:
    """What could be shown up close, best first: a corner on both lists, then the first of
    each. Only corners whose page has something worth looking at; one on the city line, or
    one where fewer than half of the crashes share it, only where the list has no other."""
    paged = {_place(c["name"], c["lat"], c["lon"]): c for c in corners if not c.get("kept")}

    def side(c: Corner | walking_corners.Corner) -> Side | None:
        page = paged.get(_place(c.name, c.lat, c.lon))
        if page is None:
            return None
        address = f"{corner_pages.FOLDER}/{page['slug']}/index.html"
        if isinstance(c, Corner):
            words = corner_pages.bike_words(site, city, page, about)
            if words is None or not words.points:
                return None
            # Of what its page says, what the picture of its crashes would show.
            drawn = what_helps.TURNS.get(c.pattern[2], ("",))[0] if c.pattern else ""
            points = sorted(words.points, key=lambda p: (not _half(p), p.key != drawn))
            point = points[0]
            return Side(page["name"], address, c.recorded, c.usual, point, c.boundary, c.across, c)
        points = sorted(
            corner_pages.walk_words(site, city, page, c, about).points, key=lambda p: not _half(p)
        )
        if not points:
            return None
        usual = usual_of(c.usual)
        return Side(page["name"], address, c.crashes, usual, points[0], c.boundary, c.across or ())

    def sides(those: Sequence[Corner] | Sequence[walking_corners.Corner]) -> list[Side]:
        held = [s for c in those if (s := side(c)) is not None]
        held = [s for s in held if not s.boundary] or held
        return [s for s in held if _half(s.point)] or held

    walks, bikes = sides(found.walk_corners), sides(found.corners)
    on_foot = {s.page: n for n, s in enumerate(walks)}
    both = sorted(
        (max(n, on_foot[b.page]), n + on_foot[b.page], n)
        for n, b in enumerate(bikes)
        if b.page in on_foot
    )
    first = walks[0] if walks else None
    alone: list[UpClose] = [UpClose(first, b) for b in bikes]
    if first and not bikes:
        alone = [UpClose(first, None)]
    return [UpClose(walks[on_foot[bikes[n].page]], bikes[n]) for *_, n in both] + [
        x for x in alone if not x.one
    ]


def walking_views(found: Facts) -> dict[str, tuple[str, tuple[int, int]]]:
    """``views`` for the walking map."""
    if found.foot is None:
        return {}
    shots = {WALK_ALL: ("", build.CITY_MAP)}
    if found.walk_corners:
        shots[WALK_STAND_OUT] = ("?view=unusual", WINDOW)
    if found.walk_risky:
        shots[WALK_RISKY] = ("?view=risk", WINDOW)
    return shots


def route_views(page: Path) -> dict[str, tuple[str, tuple[int, int]]]:
    """The route map on ``page`` in walking and in biking, where it holds both: its address
    can open it in either."""
    text = page.read_text() if build.fills_mode(page) else ""
    if not all(re.search(rf'"mode": ?"{mode}"', text) for mode in ("walk", "bike")):
        return {}
    return {ROUTES_WALK: ("#walking", WINDOW), ROUTES_BIKE: ("#biking", WINDOW)}


def held_corners(text: str) -> list[Corner]:
    """The stand-out intersections a crash map's page holds, in its order; any entry not
    in the form the map writes is left out, and so is one resting on too few crashes to
    be sure (``f``, ``corner_states``): a slide has no room to say so. One on the city line
    has ``l``, the cities across it, which is an empty list where none is named."""
    found = []
    for c in ranking.held_unusual(text):
        if c.get("f"):
            continue
        number, name, lat, lon, seen, usual = (c.get(k) for k in ("c", "n", "lat", "lon", "o", "t"))
        if not (
            _count(number)
            and isinstance(name, str)
            and build.on_earth(lat)
            and build.on_earth(lon)
            and _count(seen)
            and _number(usual)
        ):
            continue
        p = c.get("p")
        pattern = (
            (int(p[0]), int(p[1]), str(p[2]))
            if isinstance(p, list) and len(p) == 3 and _count(p[0]) and _count(p[1])
            else None
        )
        found.append(
            Corner(
                number,
                name,
                float(lat),
                float(lon),
                seen,
                float(usual),
                pattern,
                "l" in c,
                tuple(x for x in c.get("l") or () if isinstance(x, str) and x),
            )
        )
    return found


def _inside_first[C: (Corner, walking_corners.Corner)](corners: Sequence[C]) -> list[C]:
    """The city's own corners, then those on its line: a deck shows one of those only where
    no other will do, and says so (``ON_LINE``)."""
    return sorted(corners, key=lambda c: c.boundary)


def first_shown[C: (Corner, walking_corners.Corner)](corners: Sequence[C]) -> C | None:
    """The one the closing card names: of those the stand-out slide shows (``SHOWN``), the
    first inside the city, or else the first, on the city line. A card naming one further
    down would answer "which first?" with an intersection the deck never lists."""
    return next(iter(_inside_first(corners[:SHOWN])), None)


def _alike(corner: Corner) -> bool:
    """At least half of the corner's crashes share one conflict (their type and direction):
    fewer is no answer to what its crashes have in common (site review 2026-12-21)."""
    return corner.pattern is not None and 2 * corner.pattern[0] >= corner.pattern[1] > 0


def pattern_drawn(corner: Corner, held: Mapping[str, Any]) -> bool:
    """Whether the crash map's drawings at ``corner`` (``corner_drawings.kinds``) show what
    its crashes share: at least three quarters of the crashes that share it are drawn, and,
    where the map draws crashes alike as one, some drawing of it stands for two or more. The
    slide says the count beside the picture, so a picture without them would not bear it out."""
    if corner.pattern is None:
        return False
    count, _, shared = corner.pattern
    drawings = [
        n for kinds in held["drawn"] if (n := sum(movement.conflict(k) == shared for k in kinds))
    ]  # with none, the first test fails
    return 4 * sum(drawings) >= 3 * count and (not held["grouped"] or max(drawings) > 1)


def pick_sketch(found: Facts, crash_map: Path, taken: set[tuple[str, str]] | None = None) -> None:
    """Take as the corner whose crashes are sketched (``found.alike``) one whose shared pattern
    the map draws (``pattern_drawn``), and what the slide says of its picture. One inside the
    city comes before one on its line, one with few drawings (``CLEAR``) before a crowded one
    or one of falls, then the list's order. A corner on the line that another city's deck has (``taken``, which
    this one's is added to) comes last. With none, the deck has no sketch. With walking, ``_pick_close``."""
    if found.foot is not None:
        return _pick_close(found, crash_map, set() if taken is None else taken)
    could = [
        c
        for line in (False, True)
        for c in [x for x in found.could_sketch if x.boundary is line][:LOOKED]
    ]
    spots = {c: (build.as_the_map(c.lat), build.as_the_map(c.lon)) for c in could}
    held = corner_drawings.kinds(
        crash_map, [(float(lat), float(lon)) for lat, lon in spots.values()], DIAGRAM_ZOOM
    )
    taken = set() if taken is None else taken

    def alone(c: Corner) -> bool:
        return c.pattern is not None and c.pattern[2] == movement.ALONE_SHARED

    fit = [
        (
            c.boundary,
            c.boundary and spots[c] in taken,
            len(drawn["drawn"]) > CLEAR or alone(c),
            n,
            c,
            drawn,
        )
        for n, (c, (lat, lon)) in enumerate(spots.items())
        if (drawn := held.get((float(lat), float(lon)))) and pattern_drawn(c, drawn)
    ]
    found.alike = found.sketch = None
    if not fit:
        return
    *_, corner, drawn = min(fit, key=lambda x: x[:4])
    assert corner.pattern is not None
    shared = [sv for kind, sv in drawn["all"] if movement.conflict(kind) == corner.pattern[2]]
    taken.add(spots[corner])
    found.alike = corner
    found.sketch = marks(drawn, shared.count("1"), shared.count("2"))


def _held(crash_map: Path, corners: Sequence[Corner]) -> dict[Corner, tuple[Any, Any]]:
    """Each corner's place as the map writes it, and the map's drawings there, if any."""
    spots = {c: (build.as_the_map(c.lat), build.as_the_map(c.lon)) for c in corners}
    held = corner_drawings.kinds(
        crash_map, [(float(lat), float(lon)) for lat, lon in spots.values()], DIAGRAM_ZOOM
    )
    return {c: (at, held.get((float(at[0]), float(at[1])))) for c, at in spots.items()}


def said_drawn(side: Side, held: Mapping[str, Any]) -> bool:
    """Whether a picture of the map's drawings at a corner bears out what the slide says its
    crashes share: they show at least three quarters of the crashes said to share it, and
    are few enough to be read (``READABLE``)."""
    if side.corner is None or side.corner.pattern is None:
        return False
    shared = side.corner.pattern[2]
    if what_helps.TURNS.get(shared, ("",))[0] != side.point.key:
        return False
    drawn = sum(movement.conflict(kind) == shared for kinds in held["drawn"] for kind in kinds)
    return 4 * drawn >= 3 * side.point.has and len(held["drawn"]) <= READABLE


def _pick_close(found: Facts, crash_map: Path, taken: set[tuple[str, str]]) -> None:
    """Take as the slide's close look (``found.up_close``) the first whose biking corner has a
    picture that bears its words out (``said_drawn``), and that corner as ``found.alike``: one
    corner on both lists first, then one with few drawings (``CLEAR``), then the list's
    order. A corner on the city line that another city's deck shows comes last. With no
    such picture the slide has its words and bars alone."""
    found.alike = found.sketch = None
    sides = {x.bike.corner: x.bike for x in found.closes if x.bike and x.bike.corner}
    held = _held(crash_map, list(sides)[:LOOKED])
    fit = [
        (c.boundary and at in taken, not close.one, len(drawn["drawn"]) > CLEAR, n, close, c)
        for n, close in enumerate(found.closes)
        if close.bike and (c := close.bike.corner) in held
        for at, drawn in [held[c]]
        if drawn and said_drawn(close.bike, drawn)
    ]
    if not fit:
        return
    *_, found.up_close, corner = min(fit, key=lambda x: x[:4])
    at, drawn = held[corner]
    taken.add(at)
    found.alike, found.sketch = corner, marks(drawn)


def marks(drawn: Mapping[str, Any], fatal: int = 0, serious: int = 0) -> Sketch:
    """What a picture of a corner's crashes shows, from the map's own drawings of them
    (``corner_drawings.kinds``), with the injuries the slide says beside it."""
    return Sketch(
        fatal,
        serious,
        any(len(d) > 1 for d in drawn["drawn"]),
        drawn["box"],
        drawn["onward"],
        drawn["straight"],
    )


def ranked_count(text: str) -> int:
    """How many risky intersections a crash map's page lists (``RANKED``)."""
    at = build.MAP_RANKED.search(text)
    if at is None:
        return 0
    try:
        held, _ = json.JSONDecoder().raw_decode(text, at.end())
    except ValueError:
        return 0
    return len(held) if isinstance(held, list) else 0


def _study(city: build.City) -> Study | None:
    """The city's first route study, with its destinations and priority places."""
    for study in build.route_studies(city):
        places = len(study.get("destinations", []))
        priority = list(study.get("priority", []))
        cycling = [p for p in priority if p.get("mode") == "bike"]
        if not places:
            continue
        return Study(
            build._slug(study["study"]),
            build._noun(study),
            places,
            len(cycling or priority),
            "cycling" if cycling else "",
        )
    return None


ROW = re.compile(r"^\|(.*)\|\s*$")
# A figure as the hospital report writes it (``hospital.profile._span``): a number with
# thousands separators, or a range "low to high", either with a % sign; "none" or anything
# else is a figure the report does not have.
RANGE = re.compile(r"^\s*([\d,]+(?:\.\d+)?)%?(?:\s+to\s+([\d,]+(?:\.\d+)?))?%?\s*$")
TITLE_YEARS = re.compile(r"^#\s.*?,\s*(\d{4}(?:–\d{4})?)\s*$", re.M)
# A report of walking and biking has other years in its title than its bicycle rates cover.
BIKE_YEARS = re.compile(rf"{combined.BIKE_ONLY}(\d{{4}}(?:–\d{{4}})?)")


def _table(text: str, anchor: str) -> list[list[str]]:
    """The rows of the Markdown table under ``<h3 id="anchor">``, without its header."""
    at = text.find(f'<h3 id="{anchor}">')
    if at < 0:
        return []
    rows: list[list[str]] = []
    for line in text[at:].splitlines()[1:]:
        found = ROW.match(line.strip())
        if found is None:
            if rows:
                break
            continue
        rows.append([cell.strip() for cell in found.group(1).split("|")])
    return [r for r in rows[2:] if r]  # the header and the line under it


def _range(cell: str) -> tuple[float, float] | None:
    found = RANGE.match(cell)
    if found is None:
        return None
    low = float(found.group(1).replace(",", ""))
    return low, float((found.group(2) or found.group(1)).replace(",", ""))


def hospital(county: build.County) -> Hospital | None:
    """The county's hospital figures, read from its report (``<stem>.md``): treated per
    100,000 a year by age and in all, and the most any age's share with a motor vehicle
    involved can be. None when the county has no report or its tables are not there."""
    if county.hospital is None:
        return None
    path = county.hospital.with_suffix(".md")
    if not path.is_file():
        return None
    text = path.read_text()
    both_kinds = text.startswith(f"# {combined.TITLE}: ")
    years = (BIKE_YEARS if both_kinds else TITLE_YEARS).search(text)
    ages: list[tuple[str, float, float]] = []
    all_ages = None
    for row in _table(text, "table-totals"):
        if len(row) < 4:
            continue
        both = _range(row[3])
        if both is None:
            continue
        if row[0] == "All ages":
            all_ages = both
        else:
            ages.append((row[0], *both))
    if all_ages is None or not ages or years is None:
        return None
    # Said of every age group only where the report gives every age group's share.
    groups = [row[0] for row in _table(text, "table-totals") if row and row[0] != "All ages"]
    shares = {row[0]: _range(row[1]) for row in _table(text, "table-vehicle") if len(row) > 1}
    known = [shares.get(age) for age in groups]
    most = max(s[1] for s in known if s) if groups and all(known) else None
    return Hospital(
        county.name,
        years.group(1),
        all_ages,
        tuple(ages),
        round(most) if most is not None else None,
        county.id,
        len(ages) == len(groups),
    )


def facts(site: build.Site, city: build.City, map_text: str) -> Facts:
    """What the city's deck shows, from its summary, ranking, crash map and route study
    and its county's hospital report."""
    look = build.glance(city)
    found = Facts(city.name)
    if look.years:
        if build.on_foot(city) is not None:
            # As the city's page has it: said only where the map holds the same crashes.
            held, fatal, serious = walking_corners.severities(map_text)
            if held == look.cyclist:
                found.fatal, found.serious = fatal, serious
        found.period = f"{look.years[0]} to {look.to or look.years[1]}"
        found.cyclist, found.child, found.child_label = look.cyclist, look.child, look.child_label
    found.risky = ranked_count(map_text)
    found.ranked_years = build.ranked_years(city)
    found.corners = held_corners(map_text)
    # Up close: the first that is not on the city line, so its crashes are the city's own.
    order = _inside_first(found.corners)
    found.close = order[0] if order else None
    found.could_sketch = [c for c in order if _alike(c)]
    found.alike = found.could_sketch[0] if found.could_sketch else None
    found.opens_corner = build._Links(map_text).corner
    found.study = _study(city)
    county = site.counties.get(city.county)
    found.hospital = hospital(county) if county and county.hospital else None
    return found


def views(found: Facts) -> dict[str, tuple[str, tuple[int, int]]]:
    """The pictures to take of the crash map: by file name, the map's address options
    and the window."""
    shots = {STAND_OUT: ("?view=unusual", WINDOW)} if found.corners else {}
    if found.risky:
        shots[RISKY] = ("?view=risk", WINDOW)
    # With walking, the corner's own page is shown instead of its pop-up.
    if found.close and found.foot is None:
        lat, lon = build.as_the_map(found.close.lat), build.as_the_map(found.close.lon)
        if found.opens_corner:
            shots[CORNER] = (f"?view=unusual&corner={lat},{lon}", POPUP_WINDOW)
    if found.alike:
        lat, lon = build.as_the_map(found.alike.lat), build.as_the_map(found.alike.lon)
        # With the margin (``area=all``): a corner by the city line can have its crashes past
        # it, which the map opens without. The picture would then show fewer than the slide
        # counts and than ``pick_sketch`` was told are drawn.
        shots[DIAGRAMS] = (f"?area=all#{lat},{lon},{DIAGRAM_ZOOM}", CLOSE_WINDOW)
    return shots


def pictures(
    crash_map: Path,
    folder: Path,
    found: Facts,
    shots: dict[str, tuple[str, tuple[int, int]]] | None = None,
) -> set[str]:
    """Take the deck's pictures of the crash map (``views``) into ``folder``, before the
    map is dressed for the site, so they show the map alone (``shots``: others than
    ``views``, such as ``walking_views`` of the walking map). The names of those taken;
    none without a browser."""
    folder.mkdir(parents=True, exist_ok=True)
    taken = set()
    for name, (view, window) in (views(found) if shots is None else shots).items():
        scale = CLOSE_SCALE if name == DIAGRAMS else 1
        if build.small_map(
            crash_map,
            folder / name,
            view=view,
            window=",".join(str(side // scale) for side in window),
            size=window,
            scale=scale,
        ):
            taken.add(name)
    return taken


# --- the page -----------------------------------------------------------------


def _picture(src: str, size: tuple[int, int], alt: str, to: tuple[str, str] | None = None) -> str:
    """A picture; with ``to`` (``_to``'s link and address) it opens that page of the site,
    and a line under it says so, the address written out in print."""
    img = f'<img src="{e(src)}" width="{size[0]}" height="{size[1]}" alt="{e(alt)}" loading="lazy">'
    if to is None:
        return f"<figure>{img}</figure>"
    return f'<figure><a href="{e(to[0])}">{img}</a>{_open(to)}</figure>'


def _open(to: tuple[str, str], said: str = "Open this map") -> str:
    shown = f'<span class="url">{e(to[1])}</span>' if to[1] else ""
    return f'<p class="open"><a href="{e(to[0])}">{said} →</a>{shown}</p>'


def _thumb(src: str, href: str, alt: str) -> str:
    """A card's small picture, opening the view it shows; ``alt`` names it (DQ-03)."""
    return (
        f'<a class="thumb" href="{e(href)}"><img src="{e(src)}" alt="{e(alt)}" loading="lazy"></a>'
    )


def _slide(body: str, kind: str = "", label: str = "") -> str:
    return (
        f'<section class="slide {kind}" aria-label="{e(label)}">'
        f'<div class="inner">{body}</div></section>'
    )


def _usual(value: float) -> str:
    return "under 0.1" if value < 0.05 else f"{value:.1f}"


def about(usual: str) -> str:
    """A usual count in a sentence: "about 4", but "under 1" as it is."""
    return usual if usual.startswith("under") else f"about {usual}"


def _line(across: Sequence[str] | None) -> str:
    """``ON_LINE``, with the cities across the line where they are named."""
    if not across:
        return ON_LINE
    whose = ", ".join(across[:-1]) + " and " + across[-1] if len(across) > 1 else across[0]
    need = "both cities" if len(across) == 1 else "all of them"
    return f"On the city line with {whose}, so a fix may need {need}."


def on_line(boundary: bool, across: Sequence[str] | None = None) -> str:
    return f'<p class="line">{html.escape(_line(across))}</p>' if boundary else ""


def line_said(boundary: bool, across: Sequence[str] | None = None) -> str:
    """The same at the end of a closing card's words, which can be shown without the slide."""
    return f". {html.escape(_line(across))}" if boundary else ""


def worst(found: Facts) -> str:
    """After what a corner's crashes share, how many of those were fatal and serious."""
    s = found.sketch
    were = (
        [
            f"{n} {'was' if n == 1 else 'were'} {word}"
            for n, word in ((s.fatal, "fatal"), (s.serious, "serious"))
            if n
        ]
        if s
        else []
    )
    return f": {' and '.join(were)}" if were else ""


def key(found: Facts) -> str:
    """The marks in the picture of a corner's crashes, those it has."""
    s, a = found.sketch, found.alike
    return "" if s is None or a is None or a.pattern is None else key_to(s)


def key_to(s: Sketch) -> str:
    """The marks a picture of a corner's crashes has, each explained in a few words."""
    said = ""
    if s.many:
        said += " Numbered circle: similar crashes drawn once, colored by the worst injury."
    if s.left_out:
        said += " Dashed box: crashes not drawn."
    if s.onward:
        said += " Dashed line: the rest of a turn."
    if s.straight:
        said += " Arrows end at the crash, so a turn can look straight."
    return said


# "1 in N" is said of a share this close to it, as a fraction of the whole. The steps from
# 1 in 2 to 1 in 3 and 1 in 4 are wide: 42% is nearest "1 in 2" and well short of a half.
ONE_IN_WITHIN = Fraction(3, 100)


def _one_in(part: int, whole: int) -> str:
    """A share to open a line with: "1 in 3" where that is within ``ONE_IN_WITHIN`` of it,
    otherwise "About 4 in 10" where that is closer, or a percentage where it is over half."""
    if part <= 0 or whole <= 0 or part > whole:
        return ""
    if 2 * part > whole:
        return f"{round(100 * part / whole)}%"
    share = Fraction(part, whole)  # exact, so 28% is within 3 points of a quarter
    n, tenths = round(whole / part), round(10 * share)
    off = abs(share - Fraction(1, n))
    if off > ONE_IN_WITHIN and abs(share - Fraction(tenths, 10)) < off:
        return f"About {tenths} in 10"
    return f"1 in {n}"


def _bars(corners: Sequence[Corner]) -> str:
    """Recorded against usual for each intersection, as paired bars on one scale."""
    top = max(max(c.recorded, c.usual) for c in corners) if corners else 1
    top = top or 1

    def bar(kind: str, value: float, said: str) -> str:
        # Every bar has the same track, its label in a column of its own, so the bars'
        # lengths compare whatever their labels say.
        return (
            f'<div class="bar"><span class="track"><span class="{kind}"'
            f' style="width:{100 * value / top:.1f}%"></span></span>'
            f'<span class="label">{said}</span></div>'
        )

    rows = "".join(
        f'<div class="pair"><p class="where">{e(c.name)}</p>'
        + bar("seen", c.recorded, f"<b>{c.recorded}</b> recorded")
        + bar("usual", c.usual, f"<b>{_usual(c.usual)}</b> usual for a similar one")
        + "</div>"
        for c in corners
    )
    return f'<div class="bars">{rows}</div>'


def most_hurt(h: Hospital) -> tuple[str, float, float] | None:
    """The age group treated at a clearly higher rate than any other: the low end of its
    range above the high end of every other's. None where no group is clearly highest,
    or where the report leaves a group without a rate, which could be higher."""
    if len(h.by_age) < 2 or not h.every_age:
        return None
    top = max(h.by_age, key=lambda a: a[1])
    if all(top[1] > high for age, _, high in h.by_age if age != top[0]):
        return top
    return None


def _kinds(this: str) -> str:
    """The two kinds of corner side by side, each with its mark on the map, ``this`` one
    ("risky" or "odd") lit and the other faded, so either slide tells them apart."""

    def kind(key: str, name: str, said: str, then: str) -> str:
        lit = " here" if key == this else ""
        return (
            f'<div class="kind {key}{lit}"><p class="name"><span class="dot"></span>{name}</p>'
            f'<p class="said">{said}</p><p class="then">{then}</p></div>'
        )

    return (
        '<div class="kinds">'
        + kind(
            "risky",
            "Risky intersections",
            "Expected",
            "Judged by crashes there and along its streets.",
        )
        + kind(
            "odd",
            "Stand-out intersections",
            # "Expected" is the risky list's word alone (``ranking.UNUSUAL``, #132).
            "Stand-out",
            "Intersections with more crashes than similar ones. Something there may be causing them,"
            " or more people may ride there.",
        )
        + "</div>"
    )


def _ages(h: Hospital, lit: str = "") -> str:
    """Treated per 100,000 a year by age, as bars, the all-ages figure marked and the
    ``lit`` age group drawn darker."""
    top = max(high for _, _, high in h.by_age) or 1
    mark = 100 * h.all_ages[0] / top
    rows = "".join(
        f'<div class="age{" lit" if age == lit else ""}"><span class="label">{e(age)}</span>'
        '<span class="track">'
        f'<span class="fill" style="width:{100 * low / top:.1f}%"></span>'
        f'<span class="mark" style="left:{mark:.1f}%"></span></span>'
        f'<span class="value">{_figure(low, high)}</span></div>'
        for age, low, high in h.by_age
    )
    return (
        f'<div class="ages" role="img" aria-label="Bike injuries treated in hospital per'
        f' 100,000 residents a year, by age">{rows}'
        f'<p class="key"><span class="mark"></span> all ages: {_figure(*h.all_ages)}</p></div>'
    )


def _figure(low: float, high: float) -> str:
    """A rate whose hidden counts leave a range: one number where the range is narrow
    (within 5% of it), else the range."""
    if high - low <= 0.05 * high:
        return f"{round((low + high) / 2 + 1e-9):.0f}"
    return f"{low:.0f}–{high:.0f}"


def slides(
    site: build.Site, city: build.City, found: Facts, taken: Sequence[str], base: str = ""
) -> list[str]:
    """The city's slides: walking beside biking where the city has its walking map."""
    if found.foot is None:
        return bike_slides(site, city, found, taken, base)
    from bike_safety_ca.site import deck_both  # it imports this module

    return deck_both.slides(site, city, found, taken, base)


def bike_slides(
    site: build.Site, city: build.City, found: Facts, taken: Sequence[str], base: str = ""
) -> list[str]:
    """The deck's slides, each only where the city has its figures. ``taken`` names the
    pictures the build took: the deck's own by file name, and the city page's
    (``CRASH_SHOT``, ``ROUTES_SHOT`` and a study's slug). ``base`` is the way from the
    page the slides are on to the city's deck folder, for the site's deck (none: the
    city's own deck)."""

    def at(path: str) -> str:
        return posixpath.normpath(base + path) if base else path

    def pic(src: str, *rest: Any) -> str:
        return _picture(at(src), *rest)

    out: list[str] = []
    has = set(taken)
    name = e(city.name)
    host = re.sub(r"^https?://", "", site.url).rstrip("/") if site.url else ""

    def to(rel: str, up: str = "../") -> tuple[str, str]:
        """A page of the site by its path from the city's folder (``up`` from the deck),
        and its address as print shows it (none where the site has no address)."""
        shown = f"{host}/{city.id}/" if up == "../" else f"{host}/"
        return at(up + rel), (shown + rel.removesuffix("index.html")) if host else ""

    seen = views(found)

    def on_map(shot: str) -> tuple[str, str]:
        return to("crash-map.html" + seen[shot][0] if shot in seen else "crash-map.html")

    cover_map = (
        pic(
            STAND_OUT,
            WINDOW,
            f"Map of {city.name} with its stand-out intersections",
            on_map(STAND_OUT),
        )
        if STAND_OUT in has
        else ""
    )
    out.append(
        _slide(
            f'<div class="words"><p class="kicker">{e(tour(site))}</p>'
            f"<h1>What the maps show for {name}</h1>"
            '<p class="sub">Free · built from public crash records</p></div>' + cover_map,
            "cover",
            "Cover",
        )
    )
    if found.cyclist:
        share = _one_in(found.child, found.cyclist)
        young = (
            f'<p class="big second">{e(share)}</p><p class="what">involved a rider'
            f" {e(found.child_label)} ({found.child:,} of {found.cyclist:,})</p>"
            if share and found.child_label
            else ""
        )
        out.append(
            _slide(
                '<div class="words"><h2>Every bike crash police recorded, on one map</h2>'
                f'<p class="big">{found.cyclist:,}</p><p class="what">bike injury crashes in'
                f" {name}, {e(found.period)}</p>{young}"
                '<p class="note">Filter by year, age, time of day and how the crash happened.</p>'
                "</div>"
                + (
                    pic(
                        "../crash-map.webp",
                        build.CITY_MAP,
                        f"The crash map of {city.name}",
                        to("crash-map.html"),
                    )
                    if CRASH_SHOT in has
                    else ""
                ),
                label="The crash map",
            )
        )
    if found.risky and RISKY in has:
        out.append(
            _slide(
                '<div class="words"><h2>Risky intersections: where the most bike crashes are'
                " expected</h2>" + _kinds("risky") + '<p class="note">An estimate from crash'
                " records and the size of the roads, for comparing places. It is not a verdict.</p></div>"
                + pic(
                    RISKY, WINDOW, f"Map of {city.name} with its risky intersections", on_map(RISKY)
                ),
                label="Risky intersections",
            )
        )
    years = found.ranked_years
    over = f", {years[0]}–{years[1]}" if years else ""
    if found.corners:  # what the map marks, whether or not the ranking can say how many
        out.append(
            _slide(
                '<div class="words"><h2>Stand-out intersections: more bike crashes than similar ones</h2>'
                + _kinds("odd")
                + f'<p class="note">Bike crashes recorded{over}, against what a similar intersection'
                " would usually have. Even a quiet intersection can stand out.</p></div>"
                + _bars(found.corners[:SHOWN]),
                label="Stand-out intersections",
            )
        )
    c = found.close
    if c is not None and CORNER in has:
        out.append(
            _slide(
                f'<div class="words"><h2>Click any intersection: {e(c.name)}</h2>'
                f'<p class="big">{c.recorded}</p><p class="what">bike crashes{over}, where a'
                f" similar intersection would usually have {_usual(c.usual)}</p>"
                + on_line(c.boundary, c.across)
                + '<p class="note">Its crashes year by year, colored by the worst injury.</p></div>'
                + pic(CORNER, POPUP_WINDOW, f"The crash map's pop-up for {c.name}", on_map(CORNER)),
                label="One intersection up close",
            )
        )
    a = found.alike
    if a is not None and a.pattern and DIAGRAMS in has:
        shared = (
            f'<p class="big">{a.pattern[0]} of {a.pattern[1]}</p>'
            f'<p class="what">{e(movement.plain_at_corner(a.pattern[2]))}{worst(found)}</p>'
            + on_line(a.boundary, a.across)
        )
        out.append(
            _slide(
                f'<div class="words"><h2>How the crashes at {e(a.name)} happened</h2>{shared}'
                '<p class="note">Zoom in and the map sketches crashes from the police'
                " reports: who was going which way. Sketches, not reconstructions."
                f"{key(found)}</p></div>"
                + pic(DIAGRAMS, CLOSE_WINDOW, f"Collision diagrams at {a.name}", on_map(DIAGRAMS)),
                label="How the crashes happened",
            )
        )
    s = found.study
    route_map = f"../routes-{s.slug}/map.webp" if s else ""
    if s is not None and f"{ROUTES_SHOT}{s.slug}" in has:
        on = f"on the {s.mode} routes" if s.mode else "on the routes"
        out.append(
            _slide(
                f'<div class="words"><h2>Routes to {e(s.noun)}</h2>'
                f'<p class="big">{s.places}</p><p class="what">{e(s.noun)} mapped</p>'
                f'<p class="note">The streets and crossings to look at first are marked {on}.'
                " Modeled trips, not counts of riders.</p></div>"
                + pic(
                    route_map,
                    build.CITY_MAP,
                    f"The route map for {city.name}",
                    to(f"routes-{s.slug}/map.html"),
                ),
                label="Routes",
            )
        )
    h = found.hospital
    if h is not None:
        most = (
            f" In every age group, at most {h.vehicle_most}% involved a motor vehicle."
            if h.vehicle_most is not None and h.vehicle_most < 50
            else ""
        )
        age = most_hurt(h)
        lead = (
            f"<h2>Ages {e(age[0])} have the highest bike injury rate</h2>"
            f'<p class="big">{_figure(age[1], age[2])}</p><p class="what">treated in hospital'
            f" per 100,000 people aged {e(age[0])} a year, against {_figure(*h.all_ages)} for all"
            f" ages, {e(h.county)}, {e(h.years)}</p>"
            if age
            else "<h2>Who is hurt on bikes, by age</h2>"
            f'<p class="big">{_figure(*h.all_ages)}</p><p class="what">bike injuries treated'
            f" in hospital per 100,000 residents a year, {e(h.county)}, {e(h.years)}</p>"
        )
        out.append(
            _slide(
                '<div class="words"><p class="kicker">Police reports miss many bike injuries'
                f"</p>{lead}"
                f'<p class="note">Emergency visits and admissions, by where patients live.{most}'
                " Falls and crashes with no car rarely reach a police report.</p></div>"
                + '<div class="chart">'
                + _ages(h, age[0] if age else "")
                + (
                    _open(
                        to(f"county/{h.county_id}/index.html", "../../"),
                        "Open the county's figures",
                    )
                    if h.county_id
                    else ""
                )
                + "</div>",
                label="Bike injuries treated in hospital",
            )
        )
    cards = []
    # A card goes by its data; its picture only where it was taken (DQ-01).
    c = first_shown(found.corners)
    if c is not None:
        cards.append(
            _card(
                1,
                "Which intersections first?",
                f"{e(c.name)}: {c.recorded} bike crashes where {about(_usual(c.usual))} is usual"
                + line_said(c.boundary, c.across),
                city.name,
                _thumb(
                    at(STAND_OUT), on_map(STAND_OUT)[0], f"Stand-out intersections in {city.name}"
                )
                if STAND_OUT in has
                else "",
            )
        )
    if a is not None and a.pattern:
        cards.append(
            _card(
                2,
                "What do the crashes have in common?",
                f"{e(a.name)}: {a.pattern[0]} of {a.pattern[1]}, {e(movement.plain_at_corner(a.pattern[2]))}"
                + line_said(a.boundary, a.across),
                city.name,
                _thumb(at(DIAGRAMS), on_map(DIAGRAMS)[0], f"Collision diagrams at {a.name}")
                if DIAGRAMS in has
                else "",
            )
        )
    young = _one_in(found.child, found.cyclist) if found.child_label else ""
    age = most_hurt(h) if h is not None else None
    if young or age:
        said = (
            f"{young}{' of' if young.endswith('%') else ''} bike crashes involved a rider"
            f" {e(found.child_label)}"
            if young
            else f"Ages {e(age[0])} have the highest bike injury rate in {e(h.county)}"  # type: ignore[index,union-attr]
        )
        routes = s is not None and f"{ROUTES_SHOT}{s.slug}" in has
        cards.append(
            _card(
                3,
                "Who is at risk?",
                said,
                city.name,
                _thumb(
                    at(route_map),
                    to(f"routes-{s.slug}/map.html")[0],
                    f"Routes to {s.noun} in {city.name}",
                )
                if routes and s is not None
                else "",
            )
        )
    out.append(
        _slide(
            f'<div class="words"><h2>{_asked(len(cards))} for {name}</h2>'
            + _cards(cards)
            + foot(site, city, found, build.reporting_caution(city) or "")
            + "</div>",
            "cover end",
            "Use it to",
        )
    )
    return out


def foot(site: build.Site, city: build.City, found: Facts, caution: str = "") -> str:
    """The end of a city deck's last slide: what it is evidence for, the city's page, and
    the small print."""
    home = f"{site.url}/{city.id}/" if site.url else "../index.html"
    shown = re.sub(r"^https?://", "", home) if site.url else f"The {city.name} page"
    contact = f' · <a href="mailto:{e(site.contact)}">{e(site.contact)}</a>' if site.contact else ""
    osm = build.OSM_CREDIT if found.foot is None else build.OSM_WALKING
    return (
        f'<p class="evidence">{EVIDENCE}</p>'
        f'<p class="link"><a href="{e(home)}">{e(shown)}</a></p>'
        '<p class="small">Free and open source, from public crash records. Police reports'
        " miss many crashes, so use this to decide where to look, not what to build."
        f"{contact}</p>"
        + (f'<p class="small">{e(caution)}</p>' if caution else "")
        + f'<p class="small">{e(build.CRASH_CREDIT)} {e(osm)}'
        + (f" {e(build.HOSPITAL_CREDIT)}" if found.hospital is not None else "")
        + "</p>"
    )


# Where the slides are shown one under the other (a phone, or a window taller than wide):
# the style and the script both go by it, so the keys only move slides where one shows.
# On screen only: Chrome tests a print against its default paper, taller than wide, so
# without "screen" every printed slide took the phone layout.
STACKED = "screen and (max-width:700px),screen and (max-aspect-ratio:1/1)"

STYLE = """
:root{--accent:#17643a;--dark:#0f3f25;--soft:#eef3ee;--fg:#14202b;--muted:#55636e;
--line:#d0d7d4}
*{box-sizing:border-box}
html,body{margin:0;background:#dfe5e1;color:var(--fg);
font-family:"Public Sans",system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
a{color:inherit}
.slide{container-type:inline-size;background:var(--soft);margin:0 auto 16px;
width:min(96vw,calc((100vh - 72px) * 16 / 9));aspect-ratio:16/9;overflow:hidden;
box-shadow:0 2px 10px rgba(0,0,0,.12)}
.inner{display:flex;gap:4cqw;align-items:center;height:100%;padding:5cqw 6cqw}
.words{flex:0 0 38%;min-width:0}
.wide .inner{flex-direction:column;align-items:stretch;justify-content:center;gap:2.5cqw}
.wide .words{flex:none}
figure{flex:1;margin:0;min-width:0}
figure img{display:block;width:100%;height:auto;border-radius:.8cqw;
border:1px solid var(--line);background:#fff}
h1{font-size:4.6cqw;line-height:1.08;margin:0 0 2cqw}
h2{font-size:3cqw;line-height:1.12;margin:0 0 2.4cqw;color:var(--dark)}
.kicker{font-size:1.5cqw;letter-spacing:.06em;text-transform:uppercase;margin:0 0 1.5cqw;
opacity:.85}
.sub{font-size:2cqw;margin:0}
.big{font-size:7cqw;font-weight:700;line-height:1;margin:0;color:var(--accent)}
.big.second{font-size:4.6cqw;margin-top:2cqw}
.what{font-size:1.6cqw;margin:.6cqw 0 0;color:var(--fg)}
.line{font-size:1.4cqw;font-weight:600;margin:.4cqw 0;line-height:1.3}
.note{font-size:1.4cqw;color:var(--muted);margin:2.4cqw 0 0;line-height:1.4}
.cover{background:var(--dark);color:#fff}
.cover h2{color:#fff}
.uses{font-size:2.1cqw;line-height:1.35;padding-left:1.2em;margin:0 0 2.4cqw}
.uses li{margin:.6cqw 0}
.end .words{flex:1}
.link{font-size:2.4cqw;font-weight:700;margin:0 0 2cqw}
.qs{display:grid;grid-template-columns:repeat(3,1fr);gap:1.5cqw;margin:0 0 1.6cqw}
.q{background:#fff;color:var(--fg);border-radius:.8cqw;padding:1cqw;min-width:0}
.q .thumb{display:block;margin:0 0 .8cqw}
.q img{display:block;width:100%;aspect-ratio:16/7;object-fit:cover;border-radius:.5cqw}
.q .ask{font-size:1.7cqw;font-weight:700;color:var(--dark);margin:0 0 .4cqw}
.q .say{font-size:1.25cqw;line-height:1.35;margin:0}
.q .at{display:none;font-size:1cqw;color:var(--muted);margin:.4cqw 0 0;text-transform:uppercase;
letter-spacing:.05em}
.evidence{font-size:1.5cqw;margin:0 0 1.4cqw}
.end h2{margin-bottom:1.6cqw}
.small{font-size:1.15cqw;line-height:1.45;opacity:.85;margin:0 0 .8cqw}
.bars{flex:1;min-width:0;display:flex;flex-direction:column;gap:2cqw}
.kinds{display:grid;grid-template-columns:1fr 1fr;gap:1cqw;margin:0 0 .5cqw}
.kind{background:#fff;border:1px solid var(--line);border-radius:.8cqw;padding:1cqw 1.2cqw;
opacity:.45}
.kind.here{opacity:1;border-color:var(--c);box-shadow:inset 0 .35cqw 0 var(--c)}
.kind.risky{--c:#163e7a}.kind.odd{--c:#54278f}
.kind p{margin:0}
.kind .name{font-size:1.35cqw;font-weight:700;color:var(--c)}
.kind .dot{display:inline-block;width:1.2cqw;height:1.2cqw;border-radius:50%;background:var(--c);
border:.15cqw solid #fff;box-shadow:0 0 0 .1cqw var(--c);margin-right:.5cqw;vertical-align:-.1cqw}
.kind .said{font-size:2cqw;font-weight:700;margin:.4cqw 0}
.kind .then{font-size:1.15cqw;line-height:1.35;color:var(--muted)}
.pair .where{font-size:1.9cqw;font-weight:700;margin:0 0 .6cqw}
.bar{display:grid;grid-template-columns:1fr 28cqw;align-items:center;gap:1.5cqw;
font-size:1.4cqw;margin:.4cqw 0;color:var(--muted)}
.bar .track{display:block;height:2.2cqw}
.bar .seen,.bar .usual{display:block;height:100%;border-radius:.3cqw;min-width:.4cqw}
.bar .seen{background:#54278f}
.bar .usual{background:#a9b6ae}
.bar b{color:var(--fg);font-size:1.7cqw}
.ages,.chart{flex:1;min-width:0}
figure a{display:block}
.open{font-size:1.2cqw;margin:.8cqw 0 0;text-align:right}
.open a{color:var(--accent);font-weight:700;text-decoration:none}
.cover .open a{color:#fff}
.open .url{display:none}
.age{display:grid;grid-template-columns:7cqw 1fr 7cqw;align-items:center;gap:1cqw;
font-size:1.4cqw;margin:.7cqw 0}
.track{position:relative;height:2.2cqw}
.fill{position:absolute;inset:0 auto 0 0;background:#8fb39b;border-radius:.3cqw}
.age.lit .fill{background:var(--accent)}
.age.lit .label,.age.lit .value{font-weight:700;color:var(--dark)}
.ages .mark{position:absolute;top:-.5cqw;bottom:-.5cqw;width:0;border-left:.25cqw dashed var(--dark)}
.key{font-size:1.3cqw;color:var(--muted);margin:1.5cqw 0 0}
.key .mark{position:relative;display:inline-block;height:1.6cqw;vertical-align:middle;margin-right:.6cqw}
nav.deck{display:none}
.on nav.deck{display:flex;justify-content:center;align-items:center;gap:12px;height:56px;
font-size:15px}
nav.deck button{font:inherit;padding:6px 14px;border:1px solid var(--line);background:#fff;
border-radius:6px;cursor:pointer}
nav.deck a{color:var(--accent)}
.on .slide{margin-top:8px}
.on .slide.off{display:none}
@media STACKED{
  .on .slide.off{display:block}
  .on nav.deck>:not(.share-it){display:none}
  .on nav.deck{justify-content:flex-end}
  .slide{width:100%;aspect-ratio:auto;margin:0 0 12px;box-shadow:none}
  .inner{flex-direction:column;align-items:stretch;padding:28px 20px;gap:20px}
  .words{flex:none}
  h1{font-size:30px}h2{font-size:22px}.kicker{font-size:13px}.sub{font-size:16px}
  .big{font-size:48px}.big.second{font-size:34px}.what{font-size:15px}
  .note,.small,.open,.line,.q .say{font-size:13px}.q .ask{font-size:16px}
  .qs{grid-template-columns:1fr}.evidence{font-size:14px}.q .at{font-size:11px}.uses{font-size:17px}.link{font-size:18px}
  .pair .where{font-size:16px}.bar,.age,.key{font-size:13px}.bar b{font-size:15px}
  .bar .track,.track{height:14px}.bar{grid-template-columns:1fr 130px;gap:8px}.age{grid-template-columns:52px 1fr 56px}
  .ages .mark{border-left-width:2px}.key .mark{height:12px}
  .kind .name{font-size:13px}.kind .said{font-size:17px}.kind .then{font-size:12px}
  .kind .dot{width:11px;height:11px}.kind{padding:8px 10px}
}
@page{size:11in 6.1875in;margin:0}
@media print{
  html,body{background:#fff}
  nav.deck{display:none!important}
  .slide,.on .slide,.on .slide.off{display:block;width:11in;height:6.1875in;aspect-ratio:auto;margin:0;
  box-shadow:none;break-after:page;print-color-adjust:exact;-webkit-print-color-adjust:exact}
  .slide:last-child{break-after:auto}
  .open a{display:none}
  .open .url{display:inline;color:var(--muted)}
  .cover .open .url{color:#cfe0d5}
}
"""

# Walking beside biking (``deck_both``).
STYLE += """
.collage{flex:1;display:grid;grid-template-columns:1fr 1fr;gap:1.2cqw;min-width:0}
.collage a{position:relative;display:block;color:#fff;text-decoration:none}
.collage img{display:block;width:100%;height:auto;border-radius:.6cqw;
border:1px solid var(--line);background:#fff}
.collage span{position:absolute;left:.8cqw;bottom:.8cqw;font-size:1.3cqw;font-weight:700;
background:rgba(15,63,37,.85);padding:.2cqw .7cqw;border-radius:.4cqw}
.mode{font-size:1.7cqw;font-weight:700;margin:0 0 .8cqw;padding:.35cqw 1cqw;border-radius:.5cqw;
color:#fff;align-self:flex-start;width:max-content}
.mode.w{background:#7a4208}.mode.b{background:#0f5f59}
.inner:has(.two){gap:1.3cqw;padding:3cqw 5cqw}.inner:has(.two) h2{margin-bottom:0}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:1cqw 4cqw;min-height:0}
.two.lone{grid-template-columns:minmax(0,1fr);max-width:52cqw}
main:has(.mode) .q .at{display:block}.q img{height:auto}
.inner:has(.tiles) .note{margin:0;font-size:1.35cqw}
.inner:has(.from):has(.two){gap:1cqw;padding:2cqw 5cqw}.inner:has(.two) .from{margin-bottom:.5cqw}
.inner:has(.from) .col figure img,.slide .lone .col figure img{aspect-ratio:2/1}
.two~.note{margin:0;font-size:1.35cqw}
.col{display:flex;flex-direction:column;min-width:0}
.col .big{font-size:4.2cqw}.col .what{margin-bottom:1cqw}
.col figure{flex:none}.col figure img{aspect-ratio:16/9;object-fit:cover}
.tall .col figure img{aspect-ratio:3/2}
.col .where,.paper .where{font-size:1.6cqw;font-weight:700;margin:0 0 .5cqw}
.col .bars{flex:none;gap:1.3cqw}.col .track{height:1.8cqw}
.col .bar{grid-template-columns:1fr 11cqw;gap:1cqw;margin:.3cqw 0}
.col .share{margin:2cqw 0 0}.col .share .track{height:3.4cqw}
.col .share .bar{grid-template-columns:1fr 19cqw;margin:1cqw 0;font-size:1.5cqw}
.papers{gap:2cqw}
.paper{background:#fff;border:1px solid var(--line);border-radius:.8cqw;padding:1.4cqw 1.8cqw;
font-size:1.4cqw;line-height:1.35;min-width:0}
.paper p,.paper ul,.paper dl,.paper dd{margin:0 0 .7cqw}.paper ul{padding-left:1.3em}
.paper p.big{font-size:1.6cqw;line-height:1.3;color:var(--fg)}
.paper h3,.paper dt{font-size:1.4cqw;font-weight:700;margin:0 0 .2cqw}
.collage.one{grid-template-columns:1fr;max-width:33cqw;margin-left:auto}
.collage.one img{aspect-ratio:3/2;object-fit:cover}
@media STACKED{
  .inner:has(.two){padding:28px 20px;gap:18px}
  .two,.two.lone{grid-template-columns:minmax(0,1fr);gap:28px;max-width:none}.papers{gap:14px}
  .mode{font-size:16px;padding:4px 12px;border-radius:5px;margin-bottom:10px}
  .col .big{font-size:40px}.col .what{margin-bottom:12px}.two~.note,.inner:has(.tiles) .note{font-size:14px}main:has(.mode) .q .at{font-size:13px}
  .col .where,.paper .where{font-size:16px}.col .bars{gap:14px}
  .col .track{height:14px}.col .bar{grid-template-columns:1fr 104px}
  .col .share .track{height:20px}.col .share .bar{grid-template-columns:1fr 120px;font-size:14px}
  .paper{font-size:14px;padding:14px}.paper p,.paper ul,.paper dl,.paper dd{margin-bottom:8px}
  .paper p.big{font-size:16px}.paper h3,.paper dt{font-size:14px}.collage.one{max-width:none}.collage span{font-size:13px}
}
"""
STYLE = STYLE.replace("STACKED", STACKED)

# The slides of the tours alone, not of a city's findings (``findings_deck``).
TOUR_STYLE = """
.caution{font-size:1.4cqw;line-height:1.35;margin:0;padding:.8cqw 1.2cqw;background:#fff6dc;
border-left:.4cqw solid #b7791f;border-radius:.4cqw}
.inner:has(.caution){gap:1cqw;padding-block:2cqw}.inner:has(.caution) .two{min-height:auto}
.inner:has(.caution) .col figure img{aspect-ratio:2.2/1}
.inner:has(.helps){gap:1.6cqw;padding-block:2cqw}.inner:has(.helps) h2,.inner:has(.helps) .from{margin-bottom:0}
.inner:has(.helps) .open{margin:0}.helps{display:flex;flex-direction:column;gap:1.1cqw}
.help{display:grid;grid-template-columns:17cqw 1fr;gap:2.6cqw;align-items:center;background:#fff;
border:1px solid var(--line);border-radius:.8cqw;padding:1.2cqw 2cqw}
.help .big{font-size:5.4cqw}.help .mode{font-size:1.25cqw;margin:0 0 .5cqw;padding:.2cqw .8cqw}
.help .do{font-size:2.05cqw;line-height:1.2;font-weight:700;margin:0 0 .5cqw;color:var(--dark)}
.help .what{font-size:1.45cqw;line-height:1.35;margin:0}
.part{display:block;height:1.3cqw;margin:.8cqw 0 0;background:#dbe3dd;border-radius:.3cqw;overflow:hidden}
.part i{display:block;height:100%;background:var(--accent)}
.count{display:flex;align-items:center;gap:1.2cqw;margin:0 0 .9cqw}
.count .big{font-size:4.6cqw}.count .what{margin:0;line-height:1.3}
.inner:has(.close){gap:1cqw;padding-block:2cqw}.two.close{min-height:auto}.close .open{margin:.2cqw 0 0}
.slide .close .col figure{margin:0 0 .8cqw}.slide .close .col figure img{aspect-ratio:2.5/1}
.slide .close.lone{grid-template-columns:minmax(0,1fr) minmax(0,1fr);max-width:none;align-items:center}
.slide .close.lone .col figure img{aspect-ratio:3/2}
.close .share{margin:.4cqw 0 1.2cqw}.close .share .bar{grid-template-columns:1fr 22cqw}.close .share .track{background:#dbe3dd;border-radius:.3cqw}.tell{font-size:1.45cqw;line-height:1.35;margin:0 0 .7cqw}
.tell b{color:var(--dark)}
.q .part-of{background:var(--soft);aspect-ratio:16/7;border-radius:.5cqw;padding:1cqw 1.4cqw;
text-decoration:none;color:var(--accent);display:flex;flex-direction:column;justify-content:center}
.part-of strong{font-size:4.6cqw;line-height:1}
@media STACKED{
  .caution,.tell{font-size:14px;margin-bottom:8px}.close .share .bar{grid-template-columns:1fr 160px}.caution{padding:10px 12px;border-left-width:4px}
  .inner:has(.caution),.inner:has(.helps),.inner:has(.close){padding:28px 20px;gap:18px}
  .helps{gap:14px}.help{grid-template-columns:1fr;gap:12px;padding:14px}
  .help .big{font-size:40px}.help .mode{font-size:14px;padding:3px 10px;margin-bottom:8px}
  .help .do{font-size:18px;margin-bottom:6px}.help .what{font-size:14px}.part{height:12px;margin-top:8px}
  .count{gap:12px;margin-bottom:10px}.count .big{font-size:40px}
  .slide .close.lone{grid-template-columns:minmax(0,1fr)}.slide .close .col figure{margin-bottom:12px}
  .slide .close .col figure img,.slide .close.lone .col figure img{aspect-ratio:3/2}
  .part-of strong{font-size:40px}.q .part-of{padding:12px 16px}
}
""".replace("STACKED", STACKED)

# One slide at a time on a wide screen: arrow keys, Page Up and Down, the space bar, a
# click on the slide or the buttons; the address's #n names the slide shown, and a new
# #n shows that slide. Where the slides are stacked (``STACKED``) the page scrolls as any
# page does: the keys, taps and address are left alone, but a #n link
# scrolls to slide n, also when the address already ends in #n (no hashchange fires then).
# Without the script every slide shows, one under the other.
SCRIPT = (
    r"""
(()=>{const s=[...document.querySelectorAll('.slide')],n=document.getElementById('at');let i=0;
const stacked=matchMedia('STACKED'),one=()=>!stacked.matches;
const show=(k,mark=true)=>{i=Math.max(0,Math.min(s.length-1,k));
s.forEach((x,j)=>x.classList.toggle('off',j!==i));n.textContent=(i+1)+' / '+s.length;
if(mark&&one())history.replaceState(null,'','#'+(i+1));};
const asked=()=>(parseInt(location.hash.slice(1),10)||1)-1;
document.body.classList.add('on');
document.getElementById('prev').onclick=()=>show(i-1);document.getElementById('next').onclick=()=>show(i+1);
document.addEventListener('keydown',ev=>{if(!one()||ev.altKey||ev.ctrlKey||ev.metaKey)return;
if(ev.target.closest&&ev.target.closest('.share-it'))return;
const k=ev.key;if(['ArrowRight','PageDown',' '].includes(k))show(i+1);
else if(['ArrowLeft','PageUp'].includes(k))show(i-1);else if(k==='Home')show(0);
else if(k==='End')show(s.length-1);else return;ev.preventDefault();});
s.forEach(x=>x.addEventListener('click',ev=>{if(one()&&!ev.target.closest('a'))show(i+1);}));
const go=()=>{if(one())show(asked(),false);else if(s[asked()])s[asked()].scrollIntoView();};
addEventListener('hashchange',go);
document.addEventListener('click',ev=>{const a=ev.target.closest('a[href^="#"]');
if(a&&/^#\d+$/.test(a.hash)&&a.hash===location.hash){ev.preventDefault();go();}});
stacked.addEventListener('change',()=>{if(one())show(i);});
show(asked(),false);})();
"""
).replace("STACKED", STACKED)


def tour(site: build.Site) -> str:
    """What the decks are: a tour of the site's tools, not a city's findings (Geoff,
    2026-12-16), named by the site's address where it has one."""
    host = re.sub(r"^https?://", "", site.url).rstrip("/") if site.url else ""
    return f"A quick tour of {host or site.title}"


def page(site: build.Site, city: build.City, found: Facts, taken: Sequence[str]) -> str:
    """The city's deck as a page of the site, two folders below its root."""
    title = f"What the maps show for {city.name}"
    maps = "walking and biking maps" if found.foot is not None else "maps"
    described = (
        f"{tour(site)}: what its {maps} show for {city.name} and how to use them, for"
        " introducing the site to someone."
    )
    body = "".join(slides(site, city, found, taken))
    return _page(site, title, described, body, "../../", city.name, TOUR_STYLE)


def arrow(turn: int) -> str:
    """A button's arrow, drawn: a glyph needs a font that has it, and a page copied
    elsewhere may not."""
    return (
        f'<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"'
        f' style="display:block;transform:rotate({turn}deg)"><path d="M2 8h11M9 4l4 4-4 4"'
        ' fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"'
        ' stroke-linejoin="round"/></svg>'
    )


def _card(n: int, ask: str, say: str, city: str, picture: str = "") -> str:
    """A question the site answers, with its picture and its answer from the data;
    ``city`` is shown on the site's deck only. No ``div`` inside: ``_cards`` finds the
    card by its end."""
    return (
        f'<div class="q" data-q="{n}">{picture}<p class="ask">{e(ask)}</p>'
        f'<p class="say">{say}</p><p class="at">{e(city)}</p></div>'
    )


CARD = re.compile(r'<div class="q" data-q="(\d)">.*?</div>', re.S)
QUESTIONS = {1: "1 question", 2: "2 questions", 3: "3 questions"}
EVIDENCE = (
    "Evidence for Safe Routes to School, a Local Roadway Safety Plan, or a grant"
    " application (ATP, HSIP, SS4A)."
)


def _cards(cards: Sequence[str]) -> str:
    return f'<div class="qs">{"".join(cards)}</div>' if cards else ""


def _asked(n: int) -> str:
    return f"{QUESTIONS[n]} it helps answer" if n in QUESTIONS else "Use it as evidence"


def _page(
    site: build.Site, title: str, described: str, body: str, up: str, back: str, style: str = ""
) -> str:
    """A deck as a page of the site, ``up`` below its root; the bar above the slides
    links ``back`` to the page in the folder above."""
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{e(title)} | {e(site.title)}</title>"
        f'<meta name="description" content="{e(described)}">'
        + build.share_tags(site, title, described)
        + build._icons(up)
        + build._font_face(up)
        + f"<style>{STYLE}{style}{build.SKIP_CSS}</style>"
        f"</head><body>{build.SKIP}"
        '<nav class="deck" aria-label="Slides">'
        f'<a href="../index.html">{e(back)}</a>'
        f'<button id="prev" type="button" aria-label="Previous slide">{arrow(180)}</button>'
        '<span id="at" aria-live="polite"></span>'
        f'<button id="next" type="button" aria-label="Next slide">{arrow(0)}</button>'
        f"{share.SLOT}</nav>"
        f'<main id="main">{body}</main>'
        f"<script>{SCRIPT}</script></body></html>"
    )


# The site's own deck (``SITE_FOLDER``/index.html): what the site is, shown with examples
# from the city decks, each from another city where it can be. The cities listed first
# for each example make clear pictures; any other city with that slide will do.
SITE_FOLDER = "deck"
EXAMPLES = (
    ("The crash map", ("oakland", "berkeley", "san-francisco")),
    ("Risky intersections", ("mountain-view", "san-francisco", "fremont")),
    ("Stand-out intersections", ("berkeley", "oakland", "palo-alto")),
    ("One intersection up close", ("san-francisco", "palo-alto", "berkeley")),
    ("Routes", ("palo-alto", "los-altos", "cupertino")),
    ("Bike injuries treated in hospital", ("mountain-view", "berkeley", "san-francisco")),
)
# The same where the site has walking maps: the slides of ``deck_both``.
EXAMPLES_BOTH = (
    ("The crash maps", ("oakland", "berkeley", "san-francisco")),
    ("Stand-out intersections", ("berkeley", "oakland", "palo-alto")),
    ("What could help", ("san-francisco", "oakland", "concord")),
    ("Intersections up close", ("mountain-view", "san-francisco", "oakland")),
    ("Risky intersections", ("fremont", "san-francisco", "mountain-view")),
    ("Routes", ("palo-alto", "berkeley", "cupertino")),
    ("Bike injuries treated in hospital", ("mountain-view", "berkeley", "san-francisco")),
)
STAND_OUTS = "Stand-out intersections"  # the label of the slide of their bars
# The cities whose answers the last slide gives, first those whose maps read best.
ANSWERS = (
    (1, ()),  # the city of the stand-out slide, whose bars it is read against
    (2, ("san-francisco", "oakland", "berkeley")),
    (3, ("palo-alto", "berkeley", "cupertino")),
)
COVERS = ("oakland", "mountain-view", "san-francisco", "berkeley")  # walking, biking, and so on
COLLAGE = 4  # stand-out maps on the cover
TILE_COLUMNS = 8  # the cities' tiles, as many more as keep them to three rows


@dataclass
class CityDeck:
    """A city's deck as the build made it: what it shows and the pictures taken."""

    city: build.City
    found: Facts
    taken: frozenset[str]


def _labelled(slide: str, label: str) -> bool:
    return f'aria-label="{e(label)}"' in slide


def examples(site: build.Site, decks: Sequence[CityDeck]) -> list[tuple[str, CityDeck, str]]:
    """For each example the site's deck shows, the city it comes from and its slide (as
    seen from the site's deck), each from a city not yet used where one has it."""
    made: dict[str, list[str]] = {}

    def slides_of(d: CityDeck) -> list[str]:
        if d.city.id not in made:
            made[d.city.id] = slides(
                site, d.city, d.found, sorted(d.taken), f"../{d.city.id}/{FOLDER}/"
            )
        return made[d.city.id]

    both = [d for d in decks if d.found.foot is not None]
    decks = both or decks
    by_id = {d.city.id: d for d in decks}
    used: set[str] = set()
    out = []
    for label, liked in EXAMPLES_BOTH if both else EXAMPLES:
        order = [by_id[i] for i in liked if i in by_id] + [
            d for d in decks if d.city.id not in liked
        ]
        having = [(d, s) for d in order for s in slides_of(d) if _labelled(s, label)]
        if not having:
            continue
        d, s = next(((d, s) for d, s in having if d.city.id not in used), having[0])
        used.add(d.city.id)
        out.append((label, d, s))
    return out


def _from(slide: str, where: str) -> str:
    """A city's slide marked as an example from ``where``."""
    return slide.replace(
        '<div class="words">', f'<div class="words"><p class="from">Example: {e(where)}</p>', 1
    )


def site_slides(site: build.Site, decks: Sequence[CityDeck]) -> list[str]:
    """The site's deck: a cover of maps from several cities, how many cities it covers,
    an example of each kind of slide from the city decks, and what to use it for."""
    shown = [d for d in decks if d.city.county in site.counties]
    looks = {d.city.id: build.glance(d.city) for d in shown}
    total = sum(look.cyclist for look in looks.values() if look.years)
    first = min((look.years[0] for look in looks.values() if look.years), default=None)
    counties = {d.city.county for d in shown}
    short = sum(1 for d in shown if build.reporting_caution(d.city))
    missing = f"<br>({build.MISSING} in {short} cit{'ies' if short != 1 else 'y'})" if short else ""
    picked = examples(site, shown)
    named = [d for _, d, _ in picked] + list(shown)
    collage = []
    for d in named:
        if STAND_OUT in d.taken and d not in collage:
            collage.append(d)
    # Each picture on the cover: its city, its file and what it is of.
    covers = [(d, STAND_OUT, "") for d in collage[:COLLAGE]]
    feet = [d.found.foot for d in shown if d.found.foot is not None]
    if feet:
        by_id = {d.city.id: d for d in shown}
        order = [by_id[i] for i in COVERS if i in by_id]
        order += [d for d in shown if d not in order]
        covers = []
        for turn in range(COLLAGE):
            shot, mode = ((WALK_STAND_OUT, "walking"), (STAND_OUT, "biking"))[turn % 2]
            used = [d for d, _, _ in covers]
            free = [d for d in order if shot in d.taken and d not in used]
            if free:
                covers.append((free[0], shot, f", {mode}"))
    out = [
        _slide(
            f'<div class="words"><p class="kicker">{e(tour(site))}</p>'
            "<h1>What the maps show for your city</h1>"
            f'<p class="sub">{"Walking and biking · free" if feet else "Free"} · built from public crash records · {len(shown)}'
            f" cit{'ies' if len(shown) != 1 else 'y'} so far</p></div>"
            + (
                '<div class="collage">'
                + "".join(
                    f'<a href="../{d.city.id}/index.html"><img src="../{d.city.id}/{FOLDER}/'
                    f'{shot}" width="{WINDOW[0]}" height="{WINDOW[1]}" alt="Map of'
                    f' {e(d.city.name)} with its stand-out intersections{mode}" loading="lazy">'
                    f"<span>{e(d.city.name)}{mode}</span></a>"
                    for d, shot, mode in covers
                )
                + "</div>"
                if covers
                else ""
            ),
            "cover",
            "Cover",
        )
    ]
    # A city counts once if any of its route studies goes to schools (GD-01).
    with_routes = sum(
        1
        for d in shown
        if any(build._noun(study) == "schools" for study in build.route_studies(d.city))
    )
    # At most three rows of tiles, so the slide holds them as cities are added (GD-03).
    columns = max(TILE_COLUMNS, -(-len(shown) // 3))

    def tile(d: CityDeck) -> str:
        """The city's small map: the walking one where it was taken."""
        return f"{FOLDER}/{WALK_ALL}" if WALK_ALL in d.taken else "crash-map.webp"

    tiles = "".join(
        f'<a href="../{d.city.id}/index.html">'
        + (
            f'<img src="../{d.city.id}/{tile(d)}" width="{build.CITY_MAP[0]}"'
            f' height="{build.CITY_MAP[1]}" alt="" loading="lazy">'
            if CRASH_SHOT in d.taken
            else '<span class="blank"></span>'
        )
        + f"<span>{e(d.city.name)}</span></a>"
        for d in shown
    )
    grid = f'<div class="tiles" style="grid-template-columns:repeat({columns},1fr)">{tiles}</div>'

    def stat(count: str, what: str) -> str:
        return f'<p><b class="big">{count}</b><span class="what">{what}</span></p>'

    since = f" since {first}" if first else ""
    routed = f"with routes to school{'' if feet else ' mapped'}"
    if feet:
        # The home page's own totals (``build.home_page``).
        walked = sum(f.crashes or 0 for f in feet)
        everyone = len(feet) == len(shown)
        head = (
            "Every city has a walking map and a biking map"
            if everyone
            else "Every city has a biking map, and most a walking map"
            if 2 * len(feet) > len(shown)
            else "Every city has a biking map, and some a walking map"
        )
        areas = f"{len(counties)} count{'ies' if len(counties) != 1 else 'y'}"
        stats = (
            stat(f"{len(shown)}", f"cit{'ies' if len(shown) != 1 else 'y'} in {areas}")
            + stat(f"{walked:,}", f"pedestrian crashes{since}")
            + stat(f"{total:,}", f"bike crashes{since}")
        )
        note = (
            ("Pictured: the walking maps. " if everyone else "")
            + "A crash between a cyclist and a person walking is in both counts."
            + (
                f" {build.MISSING[0].upper()}{build.MISSING[1:]} in {short}"
                f" cit{'ies' if short != 1 else 'y'}."
                if short
                else ""
            )
        )
        grid += f'<p class="note">{note}</p>'
    else:
        head = "Every city on the site has its own crash map"
        stats = (
            stat(f"{len(shown)}", "cities")
            + stat(f"{len(counties)}", "counties")
            + stat(f"{total:,}", f"bike crashes recorded{since}{missing}")
        )
    if with_routes:
        stats += stat(f"{with_routes}", routed)
    out.append(
        _slide(
            f'<div class="words"><h2>{head}</h2><div class="stats">{stats}</div></div>{grid}',
            "wide",
            "The cities",
        )
    )
    for label, d, slide in picked:
        where = (
            d.found.hospital.county
            if label == EXAMPLES[-1][0] and d.found.hospital
            else d.city.name
        )
        out.append(_from(slide, where))
    host = re.sub(r"^https?://", "", site.url).rstrip("/") if site.url else ""
    home = f"{site.url}/" if site.url else "../index.html"
    contact = f' · <a href="mailto:{e(site.contact)}">{e(site.contact)}</a>' if site.contact else ""
    hospital = any(label == EXAMPLES[-1][0] for label, _, _ in picked)
    # The corner cards from the city shown up close, the last from the routes' city.
    by_label = {label: d for label, d, _ in picked}
    cards = []
    listed = [by_label[STAND_OUTS]] if STAND_OUTS in by_label else []
    # Each card from the first of its example cities that has it (DQ-02).
    if feet:
        walking = [d for d in shown if d.found.foot is not None]
        sources = []
        for n, liked in ANSWERS:
            best = [x for i in liked for x in walking if x.city.id == i]
            best = listed if n == 1 else best
            sources.append((n, best + [x for x in walking if x not in best]))
    else:
        sources = [
            (n, [by_label[EXAMPLES[i][0]] for i in labels if EXAMPLES[i][0] in by_label])
            for n, labels in ((1, (3,)), (2, (3,)), (3, (4, 0)))
        ]
        sources[0] = (1, listed + sources[0][1])
    for n, having in sources:
        for source in having:
            last = slides(
                site,
                source.city,
                source.found,
                sorted(source.taken),
                f"../{source.city.id}/{FOLDER}/",
            )[-1]
            found = [m.group(0) for m in CARD.finditer(last) if m.group(1) == str(n)]
            if found:
                cards += found
                break
    out.append(
        _slide(
            f'<div class="words"><h2>{_asked(len(cards))}</h2>{_cards(cards)}'
            f'<p class="evidence">{EVIDENCE}</p><p class="link"><a href="{e(home)}">{e(host or "The home page")}</a></p>'
            '<p class="small">Find your city on the home page. Free and open source, from'
            " public crash records. Police reports miss many crashes, so a finding is a"
            f" place to look, not a design.{contact}</p>"
            f'<p class="small">{e(build.CRASH_CREDIT)}'
            f" {e(build.OSM_WALKING if feet else build.OSM_CREDIT)}"
            + (f" {e(build.HOSPITAL_CREDIT)}" if hospital else "")
            + "</p></div>",
            "cover end",
            "Use it to",
        )
    )
    return out


SITE_STYLE = """
.stats{display:flex;gap:4cqw;flex-wrap:wrap}
.tiles img{display:block;width:100%;height:auto;border-radius:.6cqw;
border:1px solid var(--line);background:#fff}
.stats p{margin:0}.stats .big{display:block;font-size:4.6cqw}
.tiles{display:grid;gap:.8cqw 1cqw}
.tiles a{display:block;text-decoration:none;font-size:1.05cqw;line-height:1.2;color:var(--fg)}
.tiles .blank{display:block;aspect-ratio:3/2;border-radius:.6cqw;background:#fff;
border:1px solid var(--line)}
.q .at{display:block}
.from{font-size:1.2cqw;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);
margin:0 0 1cqw}
@media STACKED{
  .tiles a,.from{font-size:13px}.stats .big{font-size:34px}
  .tiles{grid-template-columns:repeat(3,1fr)!important;gap:8px}
}
""".replace("STACKED", STACKED)


def site_page(site: build.Site, decks: Sequence[CityDeck]) -> str:
    """The site's deck as a page of the site, one folder below its root."""
    title = "What the maps show for your city"
    walks = any(d.found.foot is not None for d in decks)
    maps = "walking and biking crash maps" if walks else "crash maps"
    described = (
        f"{tour(site)}: how its {maps}, intersections to look at first, routes to school"
        " and hospital figures work, with examples from its cities."
    )
    return _page(
        site,
        title,
        described,
        "".join(site_slides(site, decks)),
        "../",
        "Home",
        TOUR_STYLE + SITE_STYLE,
    )
