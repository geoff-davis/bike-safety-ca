"""Crash movement map: each bike crash with an arrow per party.

The arrow shows the direction of travel the officer recorded, turned to the
bearing of the nearest street, and the movement before the crash; its colour
is the kind of road user.  The page is a single HTML file with a built-in
street map, so it opens from disk without a web server.

The detail grows with the zoom: intersections sized by their crash count,
then one dot per crash, then a collision diagram at each intersection, with
each party's path drawn in its own lane up to where they met.  A side panel lists
the crashes in view, their repeated patterns and the streets they are on, and "Print this view"
prints the map at its current zoom with those tables.

It shows individual police records (month, hour, streets, movements, fault and
the cyclist's age band) and carries the records' credits.

The crashes and parties are in the standard layout (``crash_corners.standard``), which each
place's importer makes; nothing here reads a place's own codes.  ``places.Place`` holds what
the page says of the records, and ``keys`` the page's short keys for the standard words.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
from collections import Counter
from collections.abc import Callable, Sequence
from functools import partial
from importlib import resources
from pathlib import Path
from typing import Any, cast

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from shapely.geometry import LineString, MultiLineString, Point, box
from shapely.geometry.base import BaseGeometry
from shapely.ops import linemerge
from shapely.strtree import STRtree

from bike_safety_ca import links
from bike_safety_ca.checks import change_files, reporting
from bike_safety_ca.config import Config
from bike_safety_ca.report import codes, diagram, keys
from bike_safety_ca.report import events as local
from bike_safety_ca.report import walking as foot
from bike_safety_ca.report import words as wording
from bike_safety_ca.report.crashes import OFF_ROAD, cyclists
from bike_safety_ca.report.places import CALIFORNIA, RECORDS, Place
from bike_safety_ca.report.street_choice import Chooser
from crash_corners import ADULT, CHILD, junctions, standard
from crash_corners.io import CRS_WGS84
from crash_corners.junctions import assign_crashes
from crash_corners.names import StreetKeys, StreetNames

# Characters that could end a <script> block or open an HTML comment inside one,
# and the two line separators JavaScript treats as line ends, as JSON escapes.
SCRIPT_SAFE = {
    "<": "\\u003c",
    ">": "\\u003e",
    "&": "\\u0026",
    "\u2028": "\\u2028",
    "\u2029": "\\u2029",
}
SNAP_WITHIN_DEG = 50.0
# (banner, map credit) for the made-up demo city.
SYNTHETIC_NOTICE = (
    "Synthetic data. Every crash here is made up and placed on real streets; none is a real crash.",
    "crashes: made up by bike_safety_ca.demo, not real records",
)
SYNTHETIC_SHORT = "Crashes: made up, not real records."
MOTOR = (codes.CAR, codes.MOTORCYCLE, codes.OTHER)
STREET_CLASSES = {
    "M": "motorway|trunk|primary|secondary",
    "T": "tertiary",
    "L": "residential|unclassified|living_street",
    "S": "service",
}

# Collision diagrams draw each street at its width: lanes of LANE_M, plus a bike lane,
# shoulder or parking beyond the last lane.  Ways with no lanes tag get a typical count.
LANE_M = 3.3
EDGE_M = {"M": 2.0, "T": 2.0, "L": 2.5, "S": 0.5}
TYPICAL_LANES = {"M": 4, "T": 2, "L": 2, "S": 2}
LEG_STUB_M = 10.0  # a street reaching less than this past a corner does not leave it that way
LEG_LOOK_M = 25.0  # a street's direction at a point: toward where it is this far along
# Naming a corridor as the map does (street_names): the compass word dropped from a mapped name,
# and the share of the corridor's mapped length one name needs when the map has several.
COMPASS_PREFIX = r"^(North|South|East|West|N|S|E|W)\.? (?=\S)"
NAME_SHARE = 0.9


def half_widths(roads: gpd.GeoDataFrame, names: StreetKeys = CALIFORNIA.names) -> pd.Series:
    """Half the width of each road in metres, kerb to centre line, from its lanes and class.

    A road mapped as two one-way ways counts the lanes of both
    (``junctions.road_lanes``).  ``roads`` holds only street classes.
    """
    highway = roads.highway.astype(str)
    kind = pd.Series("S", index=roads.index)
    for key in reversed(list(STREET_CLASSES)):  # the first class that matches wins
        kind[highway.str.contains(STREET_CLASSES[key])] = key
    tagged = (
        junctions.road_lanes(roads, names=names)
        if "lanes" in roads
        else pd.Series(np.nan, roads.index)
    )
    lanes = tagged.fillna(kind.map(TYPICAL_LANES)).clip(lower=1)
    return lanes * LANE_M / 2 + kind.map(EDGE_M)


class Bearings:
    """Bearings of the streets near a point, both ways along each, and their widths.

    Footpaths and other ways that are not streets are left out, so a crash is
    not turned to the bearing of a path beside the road.
    """

    def __init__(self, streets: gpd.GeoDataFrame, rules: StreetKeys = CALIFORNIA.names) -> None:
        roads = streets[streets.highway.astype(str).str.contains("|".join(STREET_CLASSES.values()))]
        self.rules = rules
        self.geoms = roads.geometry.to_numpy()
        self.half = half_widths(roads, rules).to_numpy(dtype=float) if len(roads) else np.array([])
        self.tree = STRtree(self.geoms)
        # Each named street joined into whole lines, so a street mapped as several short ways
        # still leaves a corner; unnamed ways stand alone.
        names = (
            roads["name"] if "name" in roads else pd.Series(None, index=roads.index, dtype=object)
        )
        self.names = names.to_numpy()
        joined: list[Any] = []
        joined_names: list[str | None] = []
        joined_half: list[float] = []
        for i, (geometry, name) in enumerate(zip(self.geoms, self.names, strict=True)):
            if not isinstance(name, str):
                joined.append(geometry)
                joined_names.append(None)
                joined_half.append(float(self.half[i]))
        for name, group in roads.groupby(names, sort=True):
            for part in shapely.get_parts(shapely.line_merge(shapely.union_all(group.geometry))):
                joined.append(part)
                joined_names.append(str(name))
                joined_half.append(float("nan"))
        self.joined = np.array(joined, dtype=object)
        self.joined_names = joined_names
        self.joined_half = joined_half
        self.joined_tree = STRtree(self.joined)

    def legs(self, point: Point, radius: float = 35.0) -> list[list[float]]:
        """``[bearing, half width]`` for each way a street leaves ``point``.

        A street that ends at ``point`` (within ``LEG_STUB_M``) leaves it one
        way only, so at a T or an offset junction there is no leg where no
        street goes.
        """
        return [
            list(leg) for leg in sorted({(b, half) for b, half, _ in self._legs(point, radius)})
        ]

    def leg_streets(self, point: Point, radius: float = 35.0) -> dict[float, str | None]:
        """The street each leg in ``legs(point)`` is part of, by the leg's bearing: its key
        (``street_of``), or None for a way with no name and for a bearing that two streets
        of different names share."""
        found: dict[float, set[str]] = {}
        for b, _, name in self._legs(point, radius):
            found.setdefault(b, set()).add(street_of(name, self.rules) if name else "")
        return {b: (min(keys) or None) if len(keys) == 1 else None for b, keys in found.items()}

    def names_at(self, point: Point, radius: float = 35.0) -> dict[str, list[str]]:
        """The names the map writes for the streets near ``point``, by their key, which drops a
        common ending (``street_of``)."""
        found: dict[str, list[str]] = {}
        for i in sorted(self.tree.query(point, predicate="dwithin", distance=radius)):
            if isinstance(self.names[i], str):
                written = found.setdefault(street_of(self.names[i], self.rules), [])
                if self.names[i] not in written:
                    written.append(self.names[i])
        return found

    def near_streets(self, point: Point, radius: float = 35.0) -> list[tuple[float, str | None]]:
        """``near(point)`` with the street each bearing runs along (its key, None if unnamed)."""
        found: list[tuple[float, str | None]] = []
        for ahead, behind, i, _, _ in self._near(point, radius):
            name = self.names[i]
            key = (street_of(name, self.rules) or None) if isinstance(name, str) else None
            found += [(ahead, key), (behind, key)]
        return found

    def _legs(self, point: Point, radius: float) -> list[tuple[float, float, str | None]]:
        """Each way a street leaves ``point``: bearing, half width and the street's name."""
        found = []
        ways_here = self.tree.query(point, predicate="dwithin", distance=radius)
        for ahead, behind, j, before, after in self._near(point, radius, joined=True):
            name = self.joined_names[j]
            half = (  # a named street is as wide as its widest way here
                max(
                    float(self.half[i])
                    for i in ways_here
                    if isinstance(self.names[i], str) and self.names[i] == name
                )
                if name is not None
                else self.joined_half[j]
            )
            ways = ([ahead] if after > LEG_STUB_M else []) + (
                [behind] if before > LEG_STUB_M else []
            )
            found += [(round(b, 1), round(half, 1), name) for b in ways]
        return found

    def near(self, point: Point, radius: float = 35.0) -> list[float]:
        found = []
        for ahead, behind, _, _, _ in self._near(point, radius):
            found += [ahead, behind]
        return found

    def _near(
        self, point: Point, radius: float, joined: bool = False
    ) -> list[tuple[float, float, int, float, float]]:
        """For each street within ``radius`` of ``point``: the bearing from where it
        passes closest to a point ``LEG_LOOK_M`` along it, each way (a street that
        bends just past a corner takes the way it goes, not its first few metres),
        its row, and its length before and after the closest point.  With
        ``joined``, the streets are the whole named lines rather than single ways."""
        found = []
        tree, geoms = (self.joined_tree, self.joined) if joined else (self.tree, self.geoms)
        for i in tree.query(point, predicate="dwithin", distance=radius):
            line = geoms[i]
            pos = float(line.project(point))
            before, after = pos, float(line.length) - pos
            ring = bool(line.is_ring)
            if ring:  # a closed street goes on both ways past its seam
                before = after = float(line.length)
            at = line.interpolate(pos)

            def toward(d: float, line: Any = line, at: Any = at, ring: bool = ring) -> float | None:
                size = float(line.length)
                q = line.interpolate(d % size if ring else min(max(d, 0.0), size))
                east, north = q.x - at.x, q.y - at.y
                return float(np.degrees(np.arctan2(east, north)) % 360) if east or north else None

            ahead, behind = toward(pos + LEG_LOOK_M), toward(pos - LEG_LOOK_M)
            if ahead is None and behind is None:
                continue
            ahead = ahead if ahead is not None else (behind + 180) % 360  # type: ignore[operator]
            behind = behind if behind is not None else (ahead + 180) % 360
            found.append((ahead, behind, int(i), before, after))
        return found


def snap(nominal: float, candidates: list[float]) -> tuple[float, bool]:
    """The street bearing closest to a compass direction, if one is within 50 degrees."""
    if not candidates:
        return nominal, False
    off = [abs((b - nominal + 180) % 360 - 180) for b in candidates]
    k = int(np.argmin(off))
    return (candidates[k], True) if off[k] <= SNAP_WITHIN_DEG else (nominal, False)


def party_entry(
    party: Any,
    street_bearings: list[float],
    child_max_age: int,
    compass_points: int = 4,
    about: str = codes.BICYCLE,
    off_road: bool = False,
    chosen: tuple[float | None, str] = (None, ""),
) -> dict[str, Any]:
    """One row of the standard party table as the page holds it.  ``about`` is the kind of
    party the map's crashes are grouped by, the only kind whose age is given.  ``off_road``:
    the crash's record puts its pedestrian off the road; a pedestrian's entry then has ``e``
    (see ``diagram.lane``), which no other entry has.  ``chosen``: the direction of travel
    ``street_choice.Chooser`` settled on and how, in place of the nearest street's; an entry
    whose street the report does not name, and is not the nearest, has ``u``: how it was chosen."""
    direction, bearing, along_street, worked_out = "", None, False, ""
    if pd.notna(party.heading):
        heading = float(party.heading)
        direction = keys.compass(heading, compass_points)
        turned, along_street = snap(heading, street_bearings)
        if chosen[0] is not None:
            if chosen[1] != "report" and chosen[0] != turned:
                worked_out = chosen[1]
            turned, along_street = chosen[0], True
        bearing = round(turned, 1)
    band = ""
    # The same ages as the crash's group, so the pop-up and the filter agree.
    if party.kind == about and pd.notna(party.age_max):
        if party.age_max <= child_max_age:
            band = f"{child_max_age} or under"
        elif party.age_min > child_max_age:
            band = "adult"
    entry = {
        "k": party.kind,
        "b": bearing,
        "d": direction,
        "m": keys.NOT_STATED if pd.isna(party.movement) else keys.MOVEMENT[party.movement],
        "f": bool(pd.notna(party.at_fault) and party.at_fault),
        "a": band,
        # False: no mapped street runs that way, so the arrow is the bare compass direction.
        "s": bool(along_street),
    }
    if off_road and party.kind == codes.PEDESTRIAN:
        entry["e"] = True  # drawn at the street's edge, not in a lane
    if worked_out:
        entry["u"] = worked_out  # the report does not name the street: the pop-up says so
    return entry


def wrong_side_coded(cited: bool, parties: list[dict[str, Any]]) -> tuple[bool, bool]:
    """Whether the record codes a cyclist as riding on the wrong side, and whether it
    cites the wrong side with the party unclear.  Marks each such cyclist (``wr``).
    ``cited``: the recorded cause is wrong-side riding or driving.

    The cause "Wrong side of road" belongs to the party at fault, so it counts
    against a cyclist only when that cyclist is recorded at fault; another cyclist in the crash is not marked.  A cyclist's own
    movement "travelling wrong way" always counts.  A wrong-side cause with no
    such cyclist, because another party is at fault or because no party is
    marked, is the second value: wrong side cited, party unclear.  The
    movement "crossed into opposing lane" is neither.
    """
    coded = False
    for p in parties:
        if p["k"] != codes.BICYCLE:
            continue
        if cited and p["f"]:
            p["wr"] = True
        coded = coded or p["m"] == "Q" or bool(p.get("wr"))
    return coded, cited and not coded


def wrong_side(row: dict[str, Any]) -> str:
    """The one wrong-side category a crash is counted in, or empty.

    ``"coded"``: a cyclist's wrong-side riding is coded; ``"unclear"``: wrong
    side cited, party unclear; ``"suggested"``: neither, and the movements
    suggest it or meet only with the cyclist against traffic.  The page's
    ``side`` gives the same answer.
    """
    if row["wc"]:
        return "coded"
    if row["wu"]:
        return "unclear"
    return "suggested" if row["ws"] or row.get("fit") == "against" else ""


def street_of(raw: str, names: StreetKeys) -> str:
    """The key of the street a name belongs to: its corridor where the naming rules have
    corridors (``StreetNames``), else its street key."""
    return names.corridor(raw) if isinstance(names, StreetNames) else names.street_key(raw)


def as_written(name: str, names: StreetKeys) -> str:
    """A reported street name for display: a police report's capitals are put in title case."""
    return name.title() if isinstance(names, StreetNames) or name.isupper() else name


def street_names(streets: gpd.GeoDataFrame, names: StreetKeys = CALIFORNIA.names) -> dict[str, str]:
    """The map's name for each corridor, such as "Foothill" to "Foothill Boulevard".

    A leading compass word aside, where the rules drop one (``StreetNames``).  Where the mapped streets give a corridor two
    names (an avenue and a drive of one name), it takes the one with nearly
    all the mapped length (``NAME_SHARE``), and otherwise keeps its short name.
    """
    if "name" not in streets:
        return {}
    named = streets[streets["name"].notna()]
    full = named["name"].astype(str).str.strip()
    if isinstance(names, StreetNames):
        full = full.str.replace(COMPASS_PREFIX, "", regex=True)
    length = named.geometry.length.groupby(full.to_numpy()).sum()
    found: dict[str, dict[str, float]] = {}
    for name, metres in length.items():
        key = street_of(str(name), names)
        if key:
            found.setdefault(key, {})[str(name)] = float(metres)
    kept = {}
    for key, lengths in found.items():
        most = max(sorted(lengths), key=lambda name: lengths[name])
        if len(lengths) == 1 or lengths[most] >= NAME_SHARE * sum(lengths.values()):
            kept[key] = most
    return kept


ALONG_WITHIN = 300  # tenths of a degree: the diagram too reads headings this near as one street


def _angle(party: dict[str, Any], other: dict[str, Any], placed: bool = False) -> int:
    """How far clockwise ``party`` was heading from ``other``: 0, 90, 180 or 270.

    From the four compass letters where the record gives those.  With eight, two directions
    can be 45 degrees apart, and the streets the two were turned to settle it.  Exactly 45
    counts as along the same line, whichever side it is on, so that a crash and its mirror
    image, or the two parties the other way round, are read alike.

    ``placed``: the parties' streets were settled one by one (``street_choice``), so their
    bearings say more than the letters.  Two parties the report has heading north and east
    may be on one diagonal street, going the same way.
    """
    if placed:
        off = (round(party["b"] * 10) - round(other["b"] * 10)) % 3600
        if min(off, 3600 - off) <= ALONG_WITHIN:
            return 0
        if abs(off - 1800) <= ALONG_WITHIN:
            return 180
        return 90 if off < 1800 else 270
    if {party["d"], other["d"]} <= set(codes.BEARINGS):
        return int(codes.BEARINGS[party["d"]] - codes.BEARINGS[other["d"]]) % 360
    # In whole tenths of a degree, as the bearings are kept: 64.4 - 19.4 is a hair over 45.
    off = (round(party["b"] * 10) - round(other["b"] * 10)) % 3600
    if min(off, 3600 - off) <= 450:
        return 0
    if abs(off - 1800) <= 450:
        return 180
    return 90 if off < 1800 else 270


# The same readings where traffic keeps left: each is its mirror image.
ON_LEFT = {
    "cyclist turned right across a car going the same way": "cyclist turned left across a car going the same way",
    "car turning right met a cyclist coming from its right": "car turning left met a cyclist coming from its left",
    "car turning right met an oncoming cyclist": "car turning left met an oncoming cyclist",
    "car turning left met a cyclist going the same way": "car turning right met a cyclist going the same way",
}


def wrong_side_pattern(
    parties: list[dict[str, Any]], on_left: bool = False, placed: bool = False
) -> str:
    """Movements that suggest the cyclist rode against traffic or on the sidewalk.

    Only for a crash with two parties, one cyclist and one motor vehicle, with both
    directions recorded.  With anyone else in the crash (a pedestrian, say) the pair's
    movements do not show that the cyclist's own side meets nobody, so nothing is suggested.
    ``placed`` is as in ``_angle``.
    """
    if on_left:
        letter = {
            "N": "N",
            "E": "W",
            "S": "S",
            "W": "E",
            "NE": "NW",
            "NW": "NE",
            "SE": "SW",
            "SW": "SE",
        }
        seen, _ = diagram.mirrored(parties, [])
        return ON_LEFT.get(
            wrong_side_pattern([p | {"d": letter.get(p["d"], "")} for p in seen], placed=placed), ""
        )
    bikes = [p for p in parties if p["k"] == codes.BICYCLE]
    motors = [p for p in parties if p["k"] in MOTOR]
    pair = len(parties) == 2 and len(bikes) == 1 and len(motors) == 1
    if not (pair and bikes[0]["d"] and motors[0]["d"]):
        return ""
    bike, motor = bikes[0], motors[0]
    turn = _angle(bike, motor, placed)
    if bike["m"] == "D" and motor["m"] == "B" and turn == 0:
        return "cyclist turned right across a car going the same way"
    if motor["m"] == "D" and bike["m"] == "B" and turn == 270:
        return "car turning right met a cyclist coming from its right"
    if motor["m"] == "D" and bike["m"] == "B" and turn == 180:
        return "car turning right met an oncoming cyclist"
    if motor["m"] == "E" and bike["m"] == "B" and turn == 0:
        return "car turning left met a cyclist going the same way"
    return ""


# How the other party was travelling, from its heading less the cyclist's.
# The end of a pattern with only the cyclist; the page lists these on their own.
NO_OTHER = "; no other party"
RELATION = {
    0: "same direction",
    90: "from the cyclist's left",
    180: "opposite direction",
    270: "from the cyclist's right",
}


def pattern(parties: list[dict[str, Any]], placed: bool = False) -> str:
    """The crash's pattern: the cyclist's direction and movement and the other party's.

    For example "cyclist going straight; car or truck right turn, same
    direction".  It is relative, so the same conflict on two approaches, or
    along a street in both directions, is one pattern; the compass direction
    stays in the crash's own entry (see ``approach``).  Crashes with the same
    pattern are the repeats an engineer looks for.  Empty unless there is one
    cyclist.  ``placed`` is as in ``_angle``.
    """
    bikes = [p for p in parties if p["k"] == codes.BICYCLE]
    if len(bikes) != 1:
        return ""
    bike = bikes[0]
    who = "cyclist" if bike["d"] else "cyclist, direction not stated,"
    head = f"{who} {codes.MOVES[bike['m']]}"
    others = [p for p in parties if p is not bike]
    if not others:
        return head + NO_OTHER
    if len(others) > 1:
        return f"{head}; {len(others)} other parties"
    other = others[0]
    relation = "direction not stated"
    if bike["d"] and other["d"]:
        relation = RELATION[_angle(other, bike, placed)]
    return f"{head}; {other['k']} {codes.MOVES[other['m']]}, {relation}"


def approach(parties: list[dict[str, Any]]) -> str:
    """The one cyclist's compass direction of travel, such as "northbound", or empty."""
    bikes = [p for p in parties if p["k"] == codes.BICYCLE]
    return codes.TRAVEL[bikes[0]["d"]] if len(bikes) == 1 and bikes[0]["d"] else ""


def _text(value: Any) -> str:
    return "" if pd.isna(value) else str(value)


def _dates(crashes: pd.DataFrame) -> pd.Series:
    """Each crash's date; the first of its month where the record gives no day."""
    dates = pd.to_datetime(crashes["date"])
    if "month" not in crashes or "year" not in crashes:
        return dates
    parts = pd.DataFrame({"year": crashes["year"], "month": crashes["month"], "day": 1})
    whole = parts.dropna().astype("int64")
    first = pd.to_datetime(whole, errors="coerce").reindex(crashes.index)
    return dates.fillna(first)


def in_order(parties: pd.DataFrame) -> pd.DataFrame:
    """A crash's parties by number.  The numbers are text, so 10 comes before 2: it matters
    only to a crash with ten parties or more (one in the site's cities)."""
    return parties.sort_values("party")


def _recorded(entry: dict[str, Any], location: Place) -> dict[str, Any]:
    """A party's entry without what the place is said not to record, though its table has it."""
    if "directions" not in location.records:
        entry |= {"b": None, "d": "", "m": keys.NOT_STATED, "s": False}
    if "fault" not in location.records:
        entry["f"] = False
    if "ages" not in location.records:
        entry["a"] = ""
    return entry


def _severity(recorded: Any) -> str:
    """The map's key for a crash's severity in the standard table; "" for none it knows."""
    return keys.SEVERITY.get(recorded, keys.INJURED if recorded == standard.INJURY else "")


def city_crashes(crashes: gpd.GeoDataFrame, view: BaseGeometry | None) -> gpd.GeoDataFrame:
    """The city's own of the ``crashes`` inside the outline, for its totals on its page and
    on its map: those recorded in the city, in the part (``view``) the map shows. One
    recorded there and placed beyond that is likely another town's, and no reader could
    find it."""
    ours = crashes[crashes.in_city]
    return ours if view is None else ours[ours.geometry.within(view)]


def in_town(crashes: pd.DataFrame) -> dict[str, int]:
    """How many of the city's ``crashes`` there are of each severity: what its page on the
    site counts: those placed inside the outline and the part the map shows. The map also
    draws some placed just outside the outline (``at_edge``)."""
    return dict(sorted(Counter(_severity(s) for s in crashes.severity).items()))


def crash_rows(
    crashes: gpd.GeoDataFrame,
    parties: pd.DataFrame,
    streets: gpd.GeoDataFrame,
    child_max_age: int,
    sites: pd.Series | None = None,
    site_legs: dict[int, list[list[float]]] | None = None,
    location: Place = CALIFORNIA,
    about: str = codes.BICYCLE,
    chooser: Chooser | None = None,
    site_points: gpd.GeoSeries | None = None,
) -> list[dict[str, Any]]:
    """One entry per bike crash, with its parties, for the page.  On the walking map the
    crashes are pedestrian ones and ``about`` is the pedestrian (``party_entry``).

    ``crashes`` has the standard crash table's columns and the map's own
    (``report.crashes.MAP_COLUMNS``), ``parties`` the standard party table's.
    ``sites`` gives the intersection each crash was placed at, by
    ``crash_id`` (see ``place``); crashes not in it are mid-block.
    ``site_legs`` gives the streets at each intersection (``place``'s ``w``);
    without it a crash placed at one has no stored ``fit`` (see ``diagram``);
    a crash placed there has its parties turned to those streets, as its
    collision diagram is drawn on them, rather than to streets near the
    reported point.

    A crash whose ``walker_off_road`` column (``report.crashes.OFF_ROAD``, where the table
    has it) is true has its pedestrians marked as off the road (``party_entry``).

    ``chooser`` picks the street each party was on (``street_choice.Chooser``); at an
    intersection it needs ``site_points``, the intersections' points by id.  Where it settles
    nothing, and without it, a party is on the street nearest their compass word.

    For a place without directions (``Place.records``), ``pk``, the pattern crashes are
    grouped by, is the kind of crash, and no arrow or wrong-side reading is worked out.
    """
    crashes = cyclists(crashes)
    directed, aged = "directions" in location.records, "ages" in location.records
    names = location.names
    when = _dates(crashes)
    if crashes.year.isna().any():
        raise ValueError(
            f"{int(crashes.year.isna().sum())} crashes have no year, which the map's filter needs:"
            " leave them out first, as report.crashes.from_standard does"
        )
    by_crash = dict(iter(parties.groupby("crash_id")))
    bearings = Bearings(streets, names)
    mapped = street_names(streets, names)
    where = crashes.geometry.to_crs(CRS_WGS84)
    rows = []
    records: list[Any] = list(crashes.itertuples())
    for i, crash in enumerate(records):
        found = by_crash.get(crash.crash_id)
        entries = []
        settled = False  # someone's street was settled by the chooser, not the nearest taken
        site = sites.get(crash.crash_id) if sites is not None else None
        legs = (site_legs or {}).get(int(site)) if site is not None and pd.notna(site) else None
        if found is not None:
            # A party travelling one way comes from the leg the other way.
            near = [(b + 180) % 360 for b, _ in legs] if legs else bearings.near(crash.geometry)
            # The record's word for where the pedestrian was is the crash's, not a party's.
            off_road = bool(getattr(crash, OFF_ROAD, False))
            choose: Callable[[Any], tuple[float | None, str]] | None = None
            if chooser is not None:
                if not legs:
                    ways = bearings.near_streets(crash.geometry)
                    choose = partial(
                        chooser.choose, crash, ways, None, bearings.names_at(crash.geometry)
                    )
                elif site_points is not None:
                    middle = cast(Point, site_points.loc[int(cast(Any, site))])
                    at = bearings.leg_streets(middle)
                    ways = [((b + 180) % 360, name) for b, name in at.items()]
                    choose = partial(chooser.choose, crash, ways, middle, bearings.names_at(middle))
            people = list(in_order(found).itertuples())
            chosen = [choose(p) if choose is not None else (None, "") for p in people]
            settled = any(way is not None for way, _ in chosen)
            entries = [
                party_entry(p, near, child_max_age, location.compass_points, about, off_road, way)
                for p, way in zip(people, chosen, strict=True)
            ]
            entries = [_recorded(entry, location) for entry in entries]
        cause = _text(crash.cause) if "cause" in location.records else ""
        # A cause is laid to the party at fault, so it says nothing where fault is not recorded.
        cited = "fault" in location.records and cause in location.wrong_side_causes
        coded, unclear = wrong_side_coded(cited, entries) if directed else (False, False)
        roads = [_text(crash.street), _text(crash.cross_street)]
        placed = site is not None and pd.notna(site)
        kind = _text(getattr(crash, "type_label", None)) or _text(crash.crash_type)
        severity = _severity(crash.severity)
        day = when.iloc[i]
        row: dict[str, Any] = {
            # Not for a crash that cites the wrong side with the party unclear: nothing then
            # puts the cyclist against traffic, and the crash is not counted as suggested too.
            "ws": "" if unclear else wrong_side_pattern(entries, location.drives_on_left, settled),
            "wc": bool(coded),
            "wu": bool(unclear),
            "lat": round(float(where.y.iloc[i]), 6),
            "lon": round(float(where.x.iloc[i]), 6),
            "y": int(crash.year),
            "ym": str(int(crash.year)) if pd.isna(day) else day.strftime("%b %Y"),
            "h": None if pd.isna(crash.hour) else int(crash.hour),
            # As the map names the street where it has one name for it, else as reported.
            "st": " / ".join(
                mapped.get(street_of(s, names), as_written(s, names)) for s in roads if s
            ),
            "cause": cause or codes.OTHER_CAUSE,
            "coll": kind or "not stated",
            "child": aged and crash.group == CHILD,
            "adult": aged and crash.group == ADULT,
            "com": "commute" in location.records and bool(crash.commute),
            "la": bool(crash.in_city),
            # Outside the city's outline, shown because its intersection is inside
            # (``report map`` marks these); the city's summary leaves it out.
            "eg": bool(crash.at_edge),
            # Placed at the corner because the report gave a distance and no direction.
            "ap": bool(pd.notna(crash.off_point_m)),
            "p": entries,
            "sv": severity if severity in location.severity else "",
            "lt": keys.LIGHT.get(_text(crash.light), ""),
            "pk": pattern(entries, settled) if directed else kind,
            "pd": approach(entries) if directed else "",
            # The streets the crash counts for: both at an intersection, else the one it was on
            # (a report names the nearest cross street for a mid-block crash too).
            "cs": sorted(
                {
                    mapped.get(c, c if isinstance(names, StreetNames) else as_written(s, names))
                    for s in (roads if placed else roads[:1])
                    if (c := street_of(s, names))
                }
            ),
            "si": None if site is None or pd.isna(site) else int(site),
        }
        for key, column in (("sp", "spot"), ("ct", "control")):
            said = _text(getattr(crash, column, None))
            if said and column in location.records:
                row[key] = said
        if (
            row["si"] is None and entries and directed
        ):  # a corner's streets are on its site entry (place)
            row["w"] = bearings.legs(crash.geometry)
        # How the movements fit the diagram's streets; the page reads it rather than working it out.
        # Left out for a corner whose streets were not given, so nothing is stored on the wrong widths.
        if not directed:
            row["fit"] = None
        elif row["si"] is None or legs is not None:
            row["fit"] = diagram.fit(
                entries,
                legs or row.get("w") or [],
                bool(row["ws"]),
                not (coded or unclear),
                location.drives_on_left,
            )
        row["k"] = crash_key(crash.crash_id)
        rows.append(row)
    return _unique_keys(rows)


def crash_key(crash_id: Any) -> str:
    """A short key for one crash, for the page's address (``crash=``).

    Made from the crash's id in the standard table, so the same crash keeps its key when the
    page is built again from newer records; a hash, so the address carries no
    report number.  Twelve hex digits (48 bits): a key from one build is then
    as good as never another crash's in a later one, which a check on one page
    alone (``_unique_keys``) could not promise.
    """
    return hashlib.sha1(str(crash_id).encode()).hexdigest()[:KEY_LENGTH]


KEY_LENGTH = 12


def _unique_keys(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Leave no two crashes on a page with one key: a key met twice is given to
    neither, so an address never opens the wrong crash."""
    seen = Counter(r["k"] for r in rows)
    for r in rows:
        if seen[r["k"]] > 1:
            r["k"] = ""
    return rows


def place(
    crashes: gpd.GeoDataFrame,
    streets: gpd.GeoDataFrame,
    area: BaseGeometry,
    names: StreetKeys = CALIFORNIA.names,
) -> tuple[pd.Series, list[dict[str, Any]]]:
    """The intersection each bike crash happened at, and those intersections.

    Uses the same intersections and rules as the hold-out check
    (``junctions.build_junctions`` and ``junctions.assign_crashes``).  Returns
    the intersection id by ``crash_id`` (mid-block crashes are left out), and
    an entry for each intersection with a crash: id, position, street names and
    the streets meeting there (``Bearings.legs``).
    """
    at, entries, _ = _placed(crashes, streets, area, names)
    return at, entries


def _placed(
    crashes: gpd.GeoDataFrame,
    streets: gpd.GeoDataFrame,
    area: BaseGeometry,
    names: StreetKeys,
) -> tuple[pd.Series, list[dict[str, Any]], gpd.GeoSeries | None]:
    """``place``, with the intersections' points by id in the streets' own coordinates."""
    sites, at_site = junctions.build_junctions(streets, area, names=names)
    if sites.empty:
        return pd.Series(dtype="int64"), [], None
    hits = assign_crashes(cyclists(crashes), sites.geometry, at_site, names=names)
    used = sites.loc[sorted(set(hits.site))]
    where = used.geometry.to_crs(CRS_WGS84)
    bearings = Bearings(streets, names)
    entries = [
        {
            "i": int(i),
            "lat": round(float(lat), 6),
            "lon": round(float(lon), 6),
            "n": name,
            "w": bearings.legs(cast(Point, point)),
        }
        for i, lat, lon, name, point in zip(
            used.index, where.y, where.x, used.name, used.geometry, strict=True
        )
    ]
    return hits.site.astype("int64"), entries, used.geometry


STEP = 100_000  # street points are kept to 1/100,000 of a degree, about a metre


def encode_lines(lines: list[tuple[Any, Any]]) -> list[list[int]]:
    """Street lines, each given as (latitudes, longitudes), as lists of whole numbers.

    Every point is written as the step from the point before it, in 1/``STEP``
    of a degree, and a line's first point as the step from where the line
    before it ended (the first line's from 0, 0).  So most numbers are small.
    Inside a line, a point that rounds onto the one before it is dropped.  The
    page reads the lines back with ``streetLines``.
    """
    encoded: list[list[int]] = []
    last = np.zeros(2, dtype=np.int64)
    for lat, lon in lines:
        grid = np.column_stack([np.round(np.asarray(lat) * STEP), np.round(np.asarray(lon) * STEP)])
        grid = grid.astype(np.int64)
        steps = np.diff(grid, axis=0)
        steps = steps[(steps != 0).any(axis=1)]
        encoded.append([int(v) for v in np.vstack([grid[:1] - last, steps]).ravel()])
        last = grid[-1]
    return encoded


def basemap(
    streets: gpd.GeoDataFrame, bounds: tuple[float, float, float, float]
) -> tuple[dict[str, list[Any]], list[list[Any]]]:
    """Street lines by class (as ``encode_lines`` writes them) and street-name labels.

    Lines of one class that meet end to end, with no other line at the join,
    are drawn as one line: the same picture in fewer lines.
    """
    west, south, east, north = bounds
    streets = streets[streets.intersects(box(west - 400, south - 400, east + 400, north + 400))]
    to_degrees = Transformer.from_crs(streets.crs, CRS_WGS84, always_xy=True)
    highway = streets.highway.astype(str)
    kind = pd.Series("P", index=streets.index)
    for key, pattern in reversed(list(STREET_CLASSES.items())):
        kind[highway.str.contains(pattern)] = key
    pieces: dict[str, list[LineString]] = {key: [] for key in "MTLSP"}
    labels: dict[tuple[str, int, int], tuple[float, list[Any]]] = {}
    for line, name, key in zip(streets.geometry.simplify(1.5), streets.name, kind, strict=True):
        pieces[key].append(cast(LineString, line))
        if not (isinstance(name, str) and name and key != "P" and line.length > 40):
            continue
        middle = line.interpolate(0.5, normalized=True)
        cell = (name, int(middle.x // 300), int(middle.y // 300))
        if cell in labels and line.length <= labels[cell][0]:
            continue
        a, b = line.interpolate(0.4, normalized=True), line.interpolate(0.6, normalized=True)
        angle = (np.degrees(np.arctan2(b.x - a.x, b.y - a.y))) % 180 - 90
        mid_lon, mid_lat = to_degrees.transform(middle.x, middle.y)
        labels[cell] = (
            line.length,
            [name, round(mid_lat, 5), round(mid_lon, 5), round(float(angle), 1), key],
        )
    lines: dict[str, list[Any]] = {}
    for key, found in pieces.items():
        joined = linemerge(MultiLineString(found)) if found else MultiLineString()
        degrees = []
        for line in getattr(joined, "geoms", [joined]):
            xy = np.asarray(line.coords)
            lon, lat = to_degrees.transform(xy[:, 0], xy[:, 1])
            degrees.append((lat, lon))
        lines[key] = encode_lines(degrees)
    return lines, [entry for _, entry in labels.values()]


def clipped(streets: gpd.GeoDataFrame, view: BaseGeometry) -> gpd.GeoDataFrame:
    """The parts of ``streets`` inside ``view``, as single lines, for drawing."""
    inside = streets.clip(gpd.GeoSeries([view], crs=streets.crs)).explode(index_parts=False)
    return inside[inside.geom_type == "LineString"]


def _with_shared(
    corners: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    directed: bool = True,
    walking: bool = False,
) -> list[dict[str, Any]]:
    """Listed corners, each with what its crashes share, if anything (``p``, see ``shared``),
    and that as a clause for its pop-up's sentence (``m``). A map with no directions
    recorded has no clause: its pop-up gives the kind of crash as it stands."""
    said = foot.clause if walking else conflict_clause if directed else None
    out = []
    for corner in corners:
        common = shared(rows, corner.get("si"), directed)
        if common is None:
            out.append(corner)
        else:
            out.append(corner | {"p": common} | ({"m": said(common[2])} if said else {}))
    return out


# What a corner's crashes share when the cyclist was alone.
ALONE_SHARED = "no other party, such as a fall or hitting an object"


def conflict(pattern: str) -> str:
    """The conflict in a crash's pattern (see ``pattern``), for what a corner's crashes share.

    Coarser than the pattern: the other party and its movement, without which way it
    came from, so a car turning right across a cyclist is one conflict whichever
    approach the report gives it ("car or truck right turn"). Reported directions are
    coarse, and on a street at an angle the same conflict would otherwise be split.
    Going straight, the way it came is kept, as "same direction", "opposite direction"
    or "crossing" (from either side), since those are different crashes; with no
    direction stated it is left off. The cyclist's movement is named only when it was not going straight ("cyclist left
    turn; car or truck going straight"). A crash with no other party is
    ``ALONE_SHARED``. Empty when there is nothing to share: no pattern, more than one
    other party, or the cyclist's or the other party's movement not stated.
    """
    if not pattern:
        return ""
    if pattern.endswith(NO_OTHER):
        return ALONE_SHARED
    head, _, other = pattern.partition("; ")
    if other.endswith(" other parties"):
        return ""
    other, _, relation = other.rpartition(", ") if ", " in other else (other, "", "")
    if other.endswith(" " + codes.MOVES["-"]):
        return ""
    if other.endswith(" " + codes.MOVES["B"]) and relation in RELATION.values():
        # Going straight, the way it came is the conflict: from behind, head-on or across.
        other += ", crossing" if relation.startswith("from") else f", {relation}"
    move = head.removeprefix("cyclist").removeprefix(", direction not stated,").strip()
    if move == codes.MOVES["-"]:
        return ""
    if move == codes.MOVES["B"]:
        return other
    return f"cyclist {move}; {other}"


# A conflict as a clause of its own, for a report's sentences ("In 5 of them, a car or
# truck was turning left."): the other party with its article, and each movement as a verb.
ALONE_CLAUSE = "no other person or vehicle was involved, such as a fall or hitting an object"
PARTY_WORDS = {
    codes.BICYCLE: "another cyclist",
    codes.PEDESTRIAN: "a pedestrian",
    codes.CAR: "a car or truck",
    codes.MOTORCYCLE: "a motorcycle",
    codes.OTHER: "a bus or other vehicle",
}
MOVE_WORDS = {
    "A": "was stopped",
    "B": "was going straight",
    "C": "ran off the road",
    "D": "was turning right",
    "E": "was turning left",
    "F": "was making a U-turn",
    "G": "was backing up",
    "H": "was slowing or stopping",
    "I": "was passing",
    "J": "was changing lanes",
    "K": "was parking",
    "L": "was entering traffic",
    "M": "was making an unsafe turn",
    "N": "crossed into the opposing lane",
    "O": "was parked",
    "P": "was merging",
    "Q": "was traveling the wrong way",
    "R": "was making another kind of movement",
}
WAY_WORDS = {
    "same direction": " in the same direction",
    "opposite direction": " in the opposite direction",
    "crossing": " across the cyclist's path",
}


def _moving(words: str) -> str:
    """A movement in ``conflict``'s words ("left turn") as a verb ("was turning left");
    "" when it is not one of the movements."""
    return next((MOVE_WORDS[k] for k, v in codes.MOVES.items() if v == words and k != "-"), "")


def conflict_clause(conflict: str) -> str:
    """A conflict (``conflict``) as a clause a sentence can end with: "a car or truck was
    turning left", "the cyclist was turning left and a car or truck was going straight",
    "no other person or vehicle was involved, such as a fall or hitting an object". The
    conflict's own words stay the key everywhere else. Words that are not a conflict's
    are given as they are, after "the crash was of this kind:"."""
    if conflict == ALONE_SHARED:
        return ALONE_CLAUSE
    head, _, other = conflict.rpartition("; ")
    rider = _moving(head.removeprefix("cyclist ")) if head.startswith("cyclist ") else ""
    other, _, way = other.partition(", ")
    for party, words in PARTY_WORDS.items():
        moving = _moving(other.removeprefix(party + " ")) if other.startswith(party + " ") else ""
        if moving and (rider or not head) and (not way or way in WAY_WORDS):
            said = f"{words} {moving}{WAY_WORDS.get(way, '')}"
            if rider:
                return f"the cyclist {rider} and {said}"
            # With only the other party named, a direction says whose it is set against.
            against = {"same direction": " as the cyclist", "opposite direction": " to the cyclist"}
            return said + against.get(way, "")
    return f"the crash was of this kind: {conflict}"


# Two going straight whose recorded headings are at a right angle. That is a crossing street at
# an intersection, but between corners it can be a driveway, so only a corner's own lines say
# "on cross streets" (``AT_CORNER``; the crash map's pop-up swaps the same words).
RIGHT_ANGLE = "whose paths crossed at a right angle"
AT_CORNER = "on cross streets"
CAME = {  # the other party in a crash at a right angle: named, then named again
    codes.CAR: ("a driver", "the driver"),
    codes.BICYCLE: ("another cyclist", "the other cyclist"),
    codes.MOTORCYCLE: ("a motorcyclist", "the motorcyclist"),
}


def plain_at_corner(kind: str) -> str:
    """``plain`` for a line about one intersection's crashes, where the paths that crossed
    were on its two streets."""
    return plain(kind).replace(RIGHT_ANGLE, AT_CORNER)


def plain(kind: str) -> str:
    """A crash's pattern (``pattern``) or conflict (``conflict``) as the pages show it, a
    plain clause: "a car or truck was turning right in the same direction as the cyclist",
    "the cyclist was turning left and no other person or vehicle was involved". For display
    only: the pattern itself stays the key that groups, filters and shared links use."""
    if not kind or kind == ALONE_SHARED:
        return kind
    head, _, other = kind.rpartition("; ")
    unsaid = codes.MOVES["-"]
    lost = head.startswith("cyclist, direction not stated,")
    move = head.removeprefix("cyclist, direction not stated,").removeprefix("cyclist").strip()
    rider = f"the cyclist {_moving(move)}" if _moving(move) else ""
    if head and not rider and move != unsaid:
        return kind
    notes = ["the cyclist's movement not stated"] if head and not rider else []
    if lost:
        notes.append("the cyclist's direction not stated")
    if other == NO_OTHER.removeprefix("; "):
        said = "no other person or vehicle was involved"
    elif other.endswith(" other parties"):
        said = f"{other.removesuffix(' other parties')} other people or vehicles were involved"
    else:
        other, _, way = other.partition(", ")
        party = next((p for p in PARTY_WORDS if other.startswith(p + " ")), None)
        if party is None:
            return kind
        moving = other.removeprefix(party + " ")
        if not _moving(moving) and moving != unsaid:
            return kind
        said = f"{PARTY_WORDS[party]} {_moving(moving) or 'was involved'}"
        if moving == unsaid:
            notes.append("its movement not stated")
        if way == "direction not stated":
            if not lost:
                notes.append("its direction not stated")
        elif (
            way.startswith("from the cyclist's")
            and party in CAME
            and move == moving == codes.MOVES["B"]
            and not notes
        ):
            who, again = CAME[party]
            return f"a cyclist and {who} {RIGHT_ANGLE} were both going straight; {again} came {way}"
        elif way.startswith("from the cyclist's"):
            said += f", coming {way}"
        elif way in WAY_WORDS:
            against = {"same direction": " as the cyclist", "opposite direction": " to the cyclist"}
            said += WAY_WORDS[way] + ("" if rider else against.get(way, ""))
        elif way:
            return kind
    joined = f"{rider} and {said}" if rider else said
    return f"{joined} ({'; '.join(notes)})" if notes else joined


# How a list of kinds of crash shortens a kind's sentence (``plain``) or, on a walking map, its
# words. The rest of the page keeps the whole of it.
_BRIEFLY = (
    (r"^the cyclist was going straight and (?:an? )?", ""),
    (r"^the cyclist was (.+?) and (?:an? )?", r"cyclist \1; "),
    (r"no other person or vehicle was involved", "no other party"),
    (r"^the cyclist's movement", "cyclist's movement"),
    (r"^an? ", ""),
    (r"\((?:the )?(cyclist's|its) (direction|movement) not stated\)$", r"\1 \2 not stated"),
    (r" (its|cyclist's) (direction|movement) not stated$", r", \1 \2 not stated"),
    (r"\b(?:was|were) (?:making (?:an? )?)?", ""),
    (r" in the (same|opposite) direction\b", r", \1 direction"),
    (r", coming from ", ", from "),
    (r"\bother people or vehicles involved", "other people or vehicles"),
    (r"^driver making another or unstated movement", "driver's movement other or unstated"),
    (r"pedestrian in a crosswalk at an intersection$", "pedestrian in intersection crosswalk"),
    (r"pedestrian in a crosswalk away from an intersection$", "pedestrian in mid-block crosswalk"),
    (r"pedestrian in the road or on its shoulder$", "pedestrian in road or shoulder"),
)


def brief(kind: str) -> str:
    """A kind of crash in about eight words, for a list where its sentence (``plain``) is too
    long to scan. A cyclist going straight is not named, which the list says above it. Two
    whose paths crossed at a right angle keep the whole sentence: which way each came is the
    kind, and its wording was settled as it is."""
    said = plain(kind)
    if RIGHT_ANGLE in said:
        return said
    for pattern, words in _BRIEFLY:
        said = re.sub(pattern, words, said)
    return said


def shared(rows: list[dict[str, Any]], site: int | None, directed: bool = True) -> list[Any] | None:
    """What the bike crashes at one intersection on the map have most in common.

    ``[how many share it, the corner's crashes on the map, the conflict]`` for the
    conflict (see ``conflict``) that most of them share, if two or more do; ties go to
    the conflict first by name, so the answer does not depend on the order of the
    records. Crashes with no other party share that, and are counted like any
    conflict. ``None`` if no two share one, or the corner's intersection is not known
    (``site`` is ``None``).  With no directions recorded (``directed`` false) it is the kind
    of crash that is shared, which is then the row's pattern as it stands.
    """
    if site is None:
        return None
    here = [row for row in rows if row.get("si") == site]
    kinds = [row.get("pk") or "" for row in here]
    found = Counter(c for pk in kinds if (c := conflict(pk) if directed else pk))
    if not found:
        return None
    common, count = min(found.items(), key=lambda item: (-item[1], item[0]))
    return [count, len(here), common] if count > 1 else None


def records_to(crashes: pd.DataFrame) -> str:
    """The last month the injury crashes cover, as "September 2026"; "" with none.

    All the crashes read for the map, car crashes too: they are many, so their last
    month is close to the end of the records.
    """
    if not len(crashes) or "date" not in crashes:
        return ""
    last = _dates(crashes).max()
    return "" if pd.isna(last) else f"{last:%B %Y}"


# A full year whose injury crashes in the city (of every kind) are under this share of the
# city's usual year is marked as reading low.  Falls that big are far beyond chance at a
# city's count of crashes, and ``checks.reporting.city_drops`` misses one that recovers
# (Los Altos 2023-24, Santa Clara 2021, Santa Rosa 2021).
LOW_SHARE = 0.6
# The usual year is the median of at least this many full years outside the place's low months.
LOW_YEARS = 3


def _month(when: pd.Timestamp) -> str:
    return f"{when:%Y-%m}"


def timeline(
    crashes: pd.DataFrame,
    drops: pd.DataFrame | None,
    first_year: int,
    location: Place = CALIFORNIA,
) -> dict[str, Any] | None:
    """What every corner's timeline of bike crashes is drawn against (#242).

    ``crashes`` is every injury crash in the city (``date``, and ``source`` where the table
    has it), ``drops`` ``checks.reporting.city_drops``'s table.  Returns the months the
    records span, from January of ``first_year`` to the last crash's month (``a``, ``b``,
    as YYYY-MM), and the city-wide spans in which counts read low for reasons that are not
    the corner's (``s``: [from, to, kind] with months as YYYY-MM):

    - ``covid``: the place's ``low_months``.
    - ``drop`` or ``stop``: a department's lasting fall in reports, or its stop, from when
      ``city_drops`` places it to the end of the records, or to the end of a gap's last
      year (``until_year``); none that starts after them.
    - ``low``: full years under ``LOW_SHARE`` of the usual year, joined when consecutive,
      outside those months and any drop or stop.
    - ``ccrs``: the latest months, which the place's ``slower_source`` has not caught up with:
      reports are still coming in.

    None with no crash to date.  The page draws these and claims nothing about a trend.
    """
    dates = _dates(crashes) if len(crashes) else pd.Series(dtype="datetime64[ns]")
    if dates.isna().all():
        return None
    start, end = pd.Timestamp(f"{first_year}-01-01"), dates.max()
    a, b = _month(start), _month(end)
    spans: list[list[str]] = []
    low_from, low_to, why = location.low_months or ("", "", "")
    if why and low_from <= b and low_to >= a:
        spans.append([max(low_from, a), min(low_to, b), why])
    for row in (drops if drops is not None else pd.DataFrame()).to_dict("records"):
        to = str(row.get("to_month") or "")
        if re.fullmatch(r"\d{4}-\d{2}", to):
            # The year judged ends in ``to``: the stop came by its first month.
            begins = _month(pd.Timestamp(f"{to}-01") - pd.DateOffset(months=11))
            kind = "stop" if float(row["after"]) == 0 else "drop"
        else:
            begins, kind = f"{int(row['from_year'])}-01", "drop"
        # A gap that ended (``until_year``) is shaded to its last year, not to the end.
        until = reporting._year(row.get("until_year"))
        ends = min(b, f"{until}-12") if until is not None else b
        if begins <= ends:
            spans.append([max(begins, a), ends, kind])
    fell = [(s[0], s[1]) for s in spans if s[2] in ("drop", "stop")]
    year = dates.dt.year
    # A year is full when it ends before the records do, or the records reach December.
    full = list(range(first_year, end.year + (end.month == 12)))
    counts = year.value_counts().reindex(full, fill_value=0)
    set_aside = range(int(low_from[:4]), int(low_to[:4]) + 1) if why else range(0)
    usual_years = [
        y
        for y in full
        if y not in set_aside and not any(f"{y}-12" >= f and f"{y}-01" <= t for f, t in fell)
    ]
    low: list[int] = []
    if len(usual_years) >= LOW_YEARS:
        usual = float(counts[usual_years].median())
        low = [y for y in usual_years if counts[y] < LOW_SHARE * usual]
    for y in low:
        if spans and spans[-1][2] == "low" and spans[-1][1] == f"{y - 1}-12":
            spans[-1][1] = f"{y}-12"
        else:
            spans.append([f"{y}-01", f"{y}-12", "low"])
    if "source" in crashes and location.slower_source is not None:
        slower, only_other = location.slower_source
        early = dates[crashes["source"].astype("string").eq(slower).fillna(False).to_numpy()]
        early = early.dropna()  # an undated row says nothing of when its source ends (CT-05)
        if len(early) and _month(early.max()) < b:
            after = _month(early.max() + pd.offsets.MonthBegin(1))
            spans.append([after, b, only_other])
    # A department's fall is placed from the wider reporting table, which can run past the
    # city's own records: a span that starts after them is not on this axis (CT-03).
    return {"a": a, "b": b, "s": [s for s in spans if s[0] <= s[1]]}


# How far the city line may stray from the outline, in the streets' metres: well under a
# street's width at the zoom where a line can be told from the street beside it.
LINE_TOLERANCE_M = 3.0


def rings(outline: BaseGeometry | None, crs: Any) -> list[list[float]]:
    """The outline's rings in degrees, each as ``[lat, lon, lat, lon, ...]`` to 5 places.

    Simplified by ``LINE_TOLERANCE_M``; holes are kept, since a hole (land of another
    city inside this one) is outside the city too.  Empty without an outline.
    """
    if outline is None or outline.is_empty:
        return []
    shape = gpd.GeoSeries([outline.simplify(LINE_TOLERANCE_M)], crs=crs).to_crs(CRS_WGS84)
    found = []
    for poly in getattr(shape.iloc[0], "geoms", [shape.iloc[0]]):
        if poly.geom_type != "Polygon":
            continue
        for ring in [poly.exterior, *poly.interiors]:
            found.append([round(v, 5) for x, y in ring.coords for v in (y, x)])
    return found


FATAL = keys.SEVERITY[standard.FATAL]
# The kinds of party the page has a color for, as it writes them.
ROAD_USERS = ("bicycle", "car or truck", "motorcycle", "pedestrian", "bus or other")


def for_place(
    template: str,
    location: Place,
    own: bool = False,
    switch: bool = False,
    walking: bool = False,
    usual: bool = False,
) -> str:
    """The page's template with only the parts for what ``location`` records.

    ``/*?fault*/ ... /*/fault*/`` is kept for a place that records fault, and
    ``/*!fault*/ ... /*/fault*/`` for one that does not; the marks themselves go.  A mark
    inside another of a different name is read in its turn.  ``feet``,
    ``injured`` (a severity for a degree not known), ``worst`` (how badly people were hurt),
    ``deaths`` (that someone died, and nothing of other injuries) and ``cited`` (a cause
    against a party at fault) are marked the same way, as are ``calm``, fewer marks on a phone,
    ``left``, traffic keeping left, ``eight``, directions in eight compass points,
    ``trial``, a place still being tried out, and ``trialpage``, one with a page about that,
    ``own``, a page in a language other than English, and ``langs``, one of several.
    ``switch`` is a map with another beside it, for biking or walking, and ``walking`` the
    one of the two about people on foot (``report.walking``).  ``usual`` is a map whose
    streets were chosen with a ``street_choice.Chooser``.
    """
    has = {name: name in location.records for name in RECORDS} | {
        "feet": location.feet,
        "calm": location.calm,
        "left": location.drives_on_left,
        "eight": location.compass_points == 8,
        "own": own,
        "langs": len(location.languages) > 1,
        "switch": switch,
        "trial": location.experimental,
        "trialpage": bool(location.experimental_page),
        "walking": walking,
        "usual": usual,
        "injured": keys.INJURED in location.severity,
        "worst": bool(set(location.severity) - {FATAL}),
        "deaths": set(location.severity) == {FATAL},
        "cited": {"fault", "cause"} <= location.records,
    }
    for name, there in has.items():
        for sign, kept in (("?", there), ("!", not there)):
            part = re.compile(rf"/\*{re.escape(sign)}{name}\*/(.*?)/\*/{name}\*/", re.DOTALL)
            template = part.sub(r"\1" if kept else "", template)
    left = re.search(r"/\*[?!/][a-z]+\*/", template)
    if left:
        raise ValueError(f"the map template has a mark with no pair: {left[0]}")
    return template


def page(
    rows: list[dict[str, Any]],
    lines: dict[str, list[Any]],
    labels: list[list[Any]],
    config: Config,
    centre: tuple[float, float],
    sites: list[dict[str, Any]] | None = None,
    offline: bool = False,
    ranked: list[dict[str, Any]] | None = None,
    circles: dict[str, Any] | None = None,
    unusual: dict[str, Any] | None = None,
    changed: list[dict[str, Any]] | None = None,
    view_label: str = "whole area",
    margin_m: float | None = None,
    records_to: str = "",
    warnings: list[str] | None = None,
    city_line: list[list[float]] | None = None,
    line_is_city: bool = True,
    marks: dict[str, Any] | None = None,
    events: list[list[Any]] | None = None,
    events_from: dict[str, Any] | None = None,
    study: list[dict[str, Any]] | None = None,
    study_how: dict[str, bool] | None = None,
    kinds: list[dict[str, Any]] | None = None,
    location: Place = CALIFORNIA,
    walking: bool = False,
    other: dict[str, Any] | None = None,
    notes: Sequence[str] = (),
    town: dict[str, int] | None = None,
    usual: bool = False,
) -> str:
    """Fill the page template.

    ``offline`` builds the map library into the page instead of loading it
    from the internet.  Only the demo city has a banner, saying its crashes
    are made up.  ``margin_m``, where the shown area is the city and a margin, opens
    the map on that area, with marks drawn beyond ``city_line`` faded.
    ``view_label`` is the area menu's name for everything shown, and
    ``records_to`` the last month the records cover, said with their credit.
    ``warnings`` are lasting falls in police reporting, shown under the year filter.
    Each corner of ``unusual`` gains what its crashes on the map share (``p``, see
    ``shared``), for its pop-up and its row here and for the city's page on the site.
    ``changed`` marks the stand-out corners with a listed change (``report.changed``).
    ``city_line`` is the outline's rings (see ``rings``), drawn as the city line, or as
    the edge of the area the map covers where ``line_is_city`` is false.
    ``marks`` is what each listed corner's timeline is drawn against (``timeline``), and
    ``events`` the changes at listed corners drawn on it (``events.attach``);
    ``events_from`` says which street change lists they were read from
    (``change_files.record``), for the site build's check.
    ``study`` is the streets to study (``study_streets.lines``), drawn as their own view;
    ``study_how`` says which of their figures are the model's (``study_streets.method``);
    ``kinds`` the corners where one kind of crash stands out (``kinds.for_map``).
    ``location`` says whose records these are.  ``walking`` words the page for pedestrian
    crashes, and ``other``, the corners on the other map's lists (``walking.both``), adds the
    switch between the two.  ``town`` is the city's own crashes by severity
    (``in_town``), for the city's page on the site.
    """

    def compact(value: Any) -> str:
        # Inside a <script> block: text from a crash report or a street name
        # must not be able to close the block or start a comment.
        text = json.dumps(value, separators=(",", ":"))
        for mark, safe in SCRIPT_SAFE.items():
            text = text.replace(mark, safe)
        return text

    template = resources.files("bike_safety_ca.report").joinpath("movement_map.html").read_text()
    directed = "directions" in location.records
    ranked = _with_shared(ranked or [], rows, directed, walking)
    warn, credit = SYNTHETIC_NOTICE if config.synthetic else ("", location.credit)
    fills = {
        "/*WARN*/": f'<div class="warn">{html.escape(warn)}</div>' if warn else "",
        "/*CREDIT*/": html.escape(credit),
        "/*SHORT*/": html.escape(SYNTHETIC_SHORT if config.synthetic else location.short_credit),
        "/*REPORTING*/": compact([*notes, *(warnings or [])]),
        "/*NOTES*/": str(len(notes)),
        "/*TOWN*/": compact(town),
        "/*TIMELINE*/": compact(marks),
        "/*EVENTS*/": compact(events or []),
        "/*EVENTS_FROM*/": compact(events_from),
        "/*TO*/": html.escape(f", records to {records_to}") if records_to and not warn else "",
        "/*REPO*/": links.REPO,
        "/*MODEL_DOC*/": links.MODEL_DOC,
        "/*CRASH_DOC*/": links.CRASH_DOC,
        "/*SITES*/": compact(sites or []),
        "/*RANKED*/": compact(ranked),
        "/*STUDY*/": compact(study or []),
        "/*STUDYHOW*/": compact(study_how),
        "/*KINDS*/": compact(kinds or []),
        "/*CIRCLES*/": compact(circles or {"y": "", "c": []}),
        "/*CHANGED*/": compact(changed or []),
        "/*UNUSUAL*/": compact(
            unusual | {"c": _with_shared(unusual.get("c", []), rows, directed, walking)}
            if unusual
            else {"y": "", "c": []}
        ),
        "/*OTHER*/": compact(other or {}),
        "/*SEVERITY*/": compact(location.severity),
        "/*SEVTIPS*/": compact(location.severity_tips),
        "/*LIGHT*/": compact(codes.LIGHTING),
        "/*DARK*/": compact(list(codes.DARK)),
        "/*STREETS*/": compact(lines),
        "/*LABELS*/": compact(labels),
        "/*CITYLINE*/": compact(city_line or []),
        "/*LINE_IS_CITY*/": "true" if line_is_city else "false",
        "/*DATA*/": compact(rows),
        "/*CROSS*/": compact([RIGHT_ANGLE, AT_CORNER]),
        "/*BRIEF*/": compact(
            {
                key: said
                for key in sorted({str(row.get("pk") or "") for row in rows})
                if (said := brief(key)) != plain(key)
            }
        ),
        "/*SAID*/": compact(
            {
                key: plain(key)
                for key in sorted(
                    {str(row.get("pk") or "") for row in rows}
                    | {conflict(str(row.get("pk") or "")) for row in rows}
                    | {str(k.get("k") or "") for k in kinds or []}
                )
                if plain(key) != key
            }
            if directed
            else {}
        ),
        "/*MOVE*/": compact(codes.MOVES),
        "/*CENTRE*/": compact([round(centre[0], 4), round(centre[1], 4)]),
        "/*CITY*/": html.escape(config.city),
        "/*AREA*/": html.escape(view_label),
        "/*TRIALPAGE*/": html.escape(location.experimental_page),
        "/*MARGIN*/": json.dumps(margin_m),
        "/*CHILD*/": html.escape(f"{config.child_max_age} or under"),
    }

    def filled(code: str) -> str:
        language = None if code == wording.ENGLISH else wording.load(code)
        own = language is not None
        text = for_place(template, location, own, other is not None, walking, usual)
        mine = dict(fills)
        if walking:
            mine["/*MODEL_DOC*/"] = links.WALKING_DOC
            text = foot.reword(text)
            # The model's sentences too; not the records or the city's own words.
            for mark in (
                "/*RANKED*/",
                "/*UNUSUAL*/",
                "/*CIRCLES*/",
                "/*CHANGED*/",
            ):
                mine[mark] = foot.reword(mine[mark])
            told = [foot.reword(text) for text in warnings or []]
            mine["/*REPORTING*/"] = compact([*notes, *told])
        if language is not None:
            text = wording.translated(text, language)
        if len(location.languages) > 1:
            say = wording.Data(location.words.get(code, {}), language)
            kinds_said = sorted({str(row["pk"]) for row in rows if row.get("pk")})
            mine |= {
                "/*KINDWORDS*/": compact(say.each(kinds_said)),
                "/*KINDKEYS*/": compact(kinds_said),
                "/*LANGS*/": wording.buttons(location.languages, code),
            }
            if language is not None:
                mine |= {
                    "/*DATA*/": compact([say.row(row) for row in rows]),
                    "/*UNUSUAL*/": compact(say.kinds(json.loads(fills["/*UNUSUAL*/"]))),
                    "/*RANKED*/": compact(say.ranked(ranked)),
                    "/*REPORTING*/": compact(
                        [say.sentence(text) for text in [*notes, *(warnings or [])]]
                    ),
                    "/*EVENTS*/": compact([say.event(event) for event in events or []]),
                    "/*CHANGED*/": compact([say.changed(corner) for corner in changed or []]),
                    "/*KINDS*/": compact([{**k, "k": say(str(k["k"]))} for k in kinds or []]),
                    "/*CIRCLES*/": compact(say.circles(circles or {"y": "", "c": []})),
                    "/*SEVERITY*/": compact({k: say(v) for k, v in location.severity.items()}),
                    "/*SEVTIPS*/": compact({k: say(v) for k, v in location.severity_tips.items()}),
                    "/*LIGHT*/": compact({k: say(v) for k, v in codes.LIGHTING.items()}),
                    "/*MONTHS*/": compact(language.months),
                    "/*ROADUSERS*/": compact({k: say(k) for k in ROAD_USERS}),
                    "/*HOUR*/": compact(language.hour),
                    "/*CREDIT*/": html.escape(say(credit)),
                    "/*SHORT*/": html.escape(say(html.unescape(fills["/*SHORT*/"]))),
                    "/*WARN*/": f'<div class="warn">{html.escape(say(warn))}</div>' if warn else "",
                    "/*TO*/": html.escape(language.records_to(records_to))
                    if fills["/*TO*/"]
                    else "",
                    "/*CITY*/": html.escape(say(config.city)),
                    "/*AREA*/": html.escape(say(view_label)),
                    "/*CHILD*/": html.escape(language.child.format(age=config.child_max_age)),
                }
                say.done()
        # One pass, so a mark inside a street name or record is not filled in turn.
        text = re.sub("|".join(map(re.escape, mine)), lambda m: mine[m.group(0)], text)
        return inline_leaflet(text) if offline else text

    if len(location.languages) == 1:
        return filled(location.languages[0])
    return wording.together({code: filled(code) for code in location.languages}, config.city)


LEAFLET_CSS = '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">'
LEAFLET_JS = (
    '<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>'
)


def inline_leaflet(html_text: str) -> str:
    """Replace the page's links to Leaflet with the copy in ``report/vendor``."""
    vendor = resources.files("bike_safety_ca.report").joinpath("vendor")
    css = vendor.joinpath("leaflet.css").read_text()
    js = vendor.joinpath("leaflet.js").read_text()
    for tag in (LEAFLET_CSS, LEAFLET_JS):
        if html_text.count(tag) != 1:
            raise ValueError(f"the map template does not link Leaflet as expected: {tag}")
    if "</style" in css.lower() or "</script" in js.lower():
        raise ValueError("the vendored Leaflet would close its own block")
    html_text = html_text.replace(LEAFLET_CSS, f"<style>{css}</style>", 1)
    return html_text.replace(LEAFLET_JS, f"<script>{js}</script>", 1)


def _kinds(
    rows: list[dict[str, Any]],
    sites: list[dict[str, Any]],
    corners: pd.DataFrame | None,
    years: tuple[int, int] | None,
) -> list[dict[str, Any]] | None:
    """The corners where one kind of crash stands out (``kinds.for_map``), or None
    without the ranking's corners."""
    if corners is None:
        return None
    from bike_safety_ca.report import kinds  # it reads this module's conflicts

    return kinds.for_map(rows, sites, corners, years)


def build(
    crashes: gpd.GeoDataFrame,
    parties: pd.DataFrame,
    streets: gpd.GeoDataFrame,
    config: Config,
    out: Path,
    centre_on: gpd.GeoSeries | None = None,
    area: BaseGeometry | None = None,
    offline: bool = False,
    ranked: list[dict[str, Any]] | None = None,
    circles: dict[str, Any] | None = None,
    unusual: dict[str, Any] | None = None,
    changed: list[dict[str, Any]] | None = None,
    study: list[dict[str, Any]] | None = None,
    study_how: dict[str, bool] | None = None,
    kind_corners: pd.DataFrame | None = None,
    kind_years: tuple[int, int] | None = None,
    view: BaseGeometry | None = None,
    view_label: str = "whole area",
    margin_m: float | None = None,
    warnings: list[str] | None = None,
    line: BaseGeometry | None = None,
    line_is_city: bool = True,
    drops: pd.DataFrame | None = None,
    change_lists: Sequence[Path] = (),
    decided: Sequence[Path] = (),
    decide: Callable[[list[dict[str, Any]]], tuple[dict[str, Any] | None, list[dict[str, Any]]]]
    | None = None,
    location: Place = CALIFORNIA,
    walking: bool = False,
    other: dict[str, Any] | None = None,
    chooser: Chooser | None = None,
) -> Path:
    """Write the map of ``crashes`` to ``out``.

    ``crashes`` and ``parties`` are the standard tables, the crashes with the map's own
    columns too (``report.crashes.MAP_COLUMNS``; ``crashes.california.map_tables`` makes both
    for California), and ``location`` says whose records they are.

    With ``area``, crashes are placed at the intersections in it and drawn as
    collision diagrams when zoomed in; ``streets`` then needs the columns
    ``junctions.build_junctions`` reads.  Without it every crash is drawn
    where it was recorded.

    With ``view`` (in the streets' coordinates), only the crashes inside it are
    shown and only the streets inside it drawn; ``view_label`` names it in the
    map's area menu.  Intersections and street names still come from all of
    ``streets``, so a crash at the edge keeps its corner.

    ``line`` (in the streets' coordinates; ``area`` if not given) is drawn with the streets
    beyond it faded: the city limit, or, with ``line_is_city`` false, the edge of a custom
    area with no city limit, which the key then names as such.

    ``kind_years`` is the ranking's years: the corners where a kind of crash stands out
    are judged from the crashes in them.

    ``decide``, given the map's bike crashes as the page holds them, gives the stand-out
    list and the changed-corner marks to draw in place of ``unusual`` and ``changed``
    (``report.corner_states``, which the report step writes from the same crashes).

    ``drops`` (``checks.reporting.city_drops``) are shaded on each listed corner's timeline,
    and the dated changes in ``change_lists`` (the city's street change lists,
    ``checks.change_files``) and in the config's ``timeline_events`` drawn on the timeline
    of the corner each is at.  ``walking`` and ``other`` are ``page``'s.

    ``decided`` is, for a city with a walking map, both maps' changed-corner files, which
    the page records so that the site build can tell a map drawn before they were made
    again.
    """
    if walking:
        location = foot.place(location)
    # The rule reads four compass words, and is of use only where a party's direction is shown.
    if location.compass_points != 4 or "directions" not in location.records:
        chooser = None
    # The records' last month is read from every crash in the area, before the view keeps
    # the city and its margin, as the city's page counts it (the area's summary): not the
    # city's last crash, which can be months before the records end, and not one outside
    # the area kept only for its corner inside (``at_edge``), which no summary counts.
    town = crashes[~crashes.at_edge]
    ends = records_to(town)
    # The timelines' city-wide marks are the city's alone, as its reporting warnings are.
    town = town[town.in_city]
    marks = timeline(town, drops, config.first_year, location)
    # The changes at corners (#252), each at the listed corner it is at: the city's street
    # change lists, read once so that the record is of what is drawn, and any file of its own.
    listed = [*(ranked or []), *((unusual or {}).get("c") or [])]
    corners = [(k["lat"], k["lon"]) for k in listed]
    box = (config.latitude, config.longitude)
    entries = change_files.items(change_lists)
    answers = change_files.walking_answers(local.city_id(config.city)) if walking else None
    events = local.attach(
        local.on_lists(
            entries if answers is None else foot.changes(entries, change_files.counted(answers)),
            change_lists,
            config.city,
            *box,
        ),
        corners,
        within=local.LIST_M,
        tell=False,
    )
    own = config.walking_events if walking else config.timeline_events
    about = codes.PEDESTRIAN if walking else codes.BICYCLE
    if own is not None and own not in [path.resolve() for path in change_lists]:
        events += local.attach(local.load(own, *box, config.city), corners)
        events.sort(key=lambda e: (e[2], e[3] or ""))
    events_from = change_files.record(change_lists, entries, local.city_id(config.city), answers)
    if decided:
        events_from[change_files.DECIDED] = change_files.decided(decided)
    if view is not None:
        crashes = crashes[crashes.geometry.within(view)]
    bike = cyclists(crashes)
    at: pd.Series | None = None
    sites: list[dict[str, Any]] = []
    points: gpd.GeoSeries | None = None
    if area is not None and len(bike):
        at, sites, points = _placed(bike, streets, area, location.names)
    legs = {s["i"]: s["w"] for s in sites}
    rows = (
        crash_rows(
            bike,
            parties,
            streets,
            config.child_max_age,
            at,
            legs,
            location,
            about,
            chooser,
            points,
        )
        if len(bike)
        else []
    )
    if location.named_by_corner:
        corner = {s["i"]: s["n"] for s in sites}
        for row in rows:
            row["st"] = row["st"] or corner.get(row["si"], "")
    # The corners' standing (``report.corner_states``) is decided from these crashes, as
    # the map holds them: which stand-out corners rest on too few crashes, and so where
    # each is on the list, and the changed corners' marks.
    if decide is not None:
        unusual, changed = decide(rows)
    if study is not None:
        from bike_safety_ca.report import study_streets  # it reads this module

        study = study_streets.on_map(study, bike.crash_id.tolist())
    # With no bike crash to show, the map is the streets alone.
    extent = bike if len(bike) else streets
    west, south, east, north = (float(v) for v in extent.total_bounds)
    drawn = streets if view is None else clipped(streets, view)
    lines, labels = basemap(drawn, (west, south, east, north))
    middle = (centre_on if centre_on is not None else extent.geometry).to_crs(CRS_WGS84).union_all()
    html = page(
        rows,
        lines,
        labels,
        config,
        (middle.centroid.y, middle.centroid.x),
        sites,
        offline=offline,
        ranked=ranked,
        unusual=unusual,
        changed=changed,
        circles=circles,
        view_label=view_label,
        margin_m=margin_m,
        records_to=ends,
        warnings=warnings,
        city_line=rings(line if line is not None else area, streets.crs),
        line_is_city=line_is_city,
        marks=marks,
        events=events,
        events_from=events_from,
        study=study,
        study_how=study_how,
        # A kind that stands out is a conflict, read from the directions.
        kinds=_kinds(rows, sites, kind_corners, kind_years)
        if "directions" in location.records
        else None,
        location=location,
        walking=walking,
        other=other,
        usual=chooser is not None,
        notes=config.walking_notes if walking else (),
        town=in_town(cyclists(city_crashes(town, view))),
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    return out
