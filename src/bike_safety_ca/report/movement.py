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
the cyclist's age band) and carries the TIMS and CCRS credits.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
from collections import Counter
from collections.abc import Callable, Sequence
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
from bike_safety_ca.crashes.groups import MAX_AGE, rides
from bike_safety_ca.network import junctions
from bike_safety_ca.network.names import corridor
from bike_safety_ca.report import codes, diagram
from bike_safety_ca.report import events as local
from bike_safety_ca.report.crashes import cyclists
from crash_corners import ADULT, CHILD
from crash_corners.io import CRS_WGS84

PARTY_COLUMNS = [
    "CASE_ID",
    "ccrs_collision_id",
    "PARTY_NUMBER",
    "PARTY_TYPE",
    "AT_FAULT",
    "PARTY_AGE",
    "DIR_OF_TRAVEL",
    "MOVE_PRE_ACC",
    "STWD_VEHICLE_TYPE",
    "source",
]
# Characters that could end a <script> block or open an HTML comment inside one,
# and the two line separators JavaScript treats as line ends, as JSON escapes.
SCRIPT_SAFE = {
    "<": "\\u003c",
    ">": "\\u003e",
    "&": "\\u0026",
    "\u2028": "\\u2028",
    "\u2029": "\\u2029",
}
PEDESTRIAN_PARTY, DRIVER_PARTY, PARKED_PARTY = "2", "1", "3"
SNAP_WITHIN_DEG = 50.0
# The map credit for real records; they carry no banner.
REAL_CREDIT = (
    "crash records: Transportation Injury Mapping System (TIMS), Safe Transportation Research"
    " and Education Center, University of California, Berkeley; and California Crash"
    " Reporting System (CCRS), California Highway Patrol, via data.ca.gov"
)
# The printed sheet's short credit; the full credit starts the printout's page 2.
REAL_SHORT = "Crash records: TIMS and CCRS."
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


def half_widths(roads: gpd.GeoDataFrame) -> pd.Series:
    """Half the width of each road in metres, kerb to centre line, from its lanes and class.

    A road mapped as two one-way ways counts the lanes of both
    (``junctions.road_lanes``).  ``roads`` holds only street classes.
    """
    highway = roads.highway.astype(str)
    kind = pd.Series("S", index=roads.index)
    for key in reversed(list(STREET_CLASSES)):  # the first class that matches wins
        kind[highway.str.contains(STREET_CLASSES[key])] = key
    tagged = junctions.road_lanes(roads) if "lanes" in roads else pd.Series(np.nan, roads.index)
    lanes = tagged.fillna(kind.map(TYPICAL_LANES)).clip(lower=1)
    return lanes * LANE_M / 2 + kind.map(EDGE_M)


class Bearings:
    """Bearings of the streets near a point, both ways along each, and their widths.

    Footpaths and other ways that are not streets are left out, so a crash is
    not turned to the bearing of a path beside the road.
    """

    def __init__(self, streets: gpd.GeoDataFrame) -> None:
        roads = streets[streets.highway.astype(str).str.contains("|".join(STREET_CLASSES.values()))]
        self.geoms = roads.geometry.to_numpy()
        self.half = half_widths(roads).to_numpy(dtype=float) if len(roads) else np.array([])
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
        found = set()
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
            for b in ways:
                found.add((round(b, 1), round(half, 1)))
        return [list(leg) for leg in sorted(found)]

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


def party_kind(party_type: str, vehicle: str) -> str:
    party_type, vehicle = party_type.strip(), vehicle.strip()
    if rides(party_type, vehicle):
        return codes.BICYCLE
    if party_type == PEDESTRIAN_PARTY or vehicle == "N":
        return codes.PEDESTRIAN
    return codes.VEHICLES.get(vehicle, codes.CAR if party_type == DRIVER_PARTY else codes.OTHER)


def party_entry(party: Any, street_bearings: list[float], child_max_age: int) -> dict[str, Any]:
    kind = party_kind(str(party.PARTY_TYPE), str(party.STWD_VEHICLE_TYPE))
    direction = str(party.DIR_OF_TRAVEL)
    bearing, along_street = None, False
    if direction in codes.BEARINGS:
        turned, along_street = snap(codes.BEARINGS[direction], street_bearings)
        bearing = round(turned, 1)
    move = str(party.MOVE_PRE_ACC)
    move = "O" if str(party.PARTY_TYPE) == PARKED_PARTY else move if move in codes.MOVES else "-"
    age = pd.to_numeric(party.PARTY_AGE, errors="coerce")
    band = ""
    # The same ages as the crash's group (crashes.groups.load), so the pop-up and the filter agree.
    if kind == codes.BICYCLE and pd.notna(age) and 0 <= age <= MAX_AGE:
        band = f"{child_max_age} or under" if age <= child_max_age else "adult"
    return {
        "k": kind,
        "b": bearing,
        "d": direction if direction in codes.BEARINGS else "",
        "m": move,
        "f": str(party.AT_FAULT) == "Y",
        "a": band,
        # False: no mapped street runs that way, so the arrow is the bare compass direction.
        "s": bool(along_street),
    }


def wrong_side_coded(cause: str, parties: list[dict[str, Any]]) -> tuple[bool, bool]:
    """Whether the record codes a cyclist as riding on the wrong side, and whether it
    cites the wrong side with the party unclear.  Marks each such cyclist (``wr``).

    The cause "Wrong side of road" belongs to the party at fault, so it counts
    against a cyclist only when that cyclist is at fault (``AT_FAULT`` is
    exactly "Y"); another cyclist in the crash is not marked.  A cyclist's own
    movement "travelling wrong way" always counts.  A wrong-side cause with no
    such cyclist, because another party is at fault or because no party is
    marked, is the second value: wrong side cited, party unclear.  The
    movement "crossed into opposing lane" is neither.
    """
    cited = "wrong side" in cause.lower()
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


def street_names(streets: gpd.GeoDataFrame) -> dict[str, str]:
    """The map's name for each corridor, such as "Foothill" to "Foothill Boulevard".

    A leading compass word aside.  Where the mapped streets give a corridor two
    names (an avenue and a drive of one name), it takes the one with nearly
    all the mapped length (``NAME_SHARE``), and otherwise keeps its short name.
    """
    if "name" not in streets:
        return {}
    named = streets[streets["name"].notna()]
    full = named["name"].astype(str).str.strip().str.replace(COMPASS_PREFIX, "", regex=True)
    length = named.geometry.length.groupby(full.to_numpy()).sum()
    found: dict[str, dict[str, float]] = {}
    for name, metres in length.items():
        key = corridor(str(name))
        if key:
            found.setdefault(key, {})[str(name)] = float(metres)
    names = {}
    for key, lengths in found.items():
        most = max(sorted(lengths), key=lambda name: lengths[name])
        if len(lengths) == 1 or lengths[most] >= NAME_SHARE * sum(lengths.values()):
            names[key] = most
    return names


def wrong_side_pattern(parties: list[dict[str, Any]]) -> str:
    """Movements that suggest the cyclist rode against traffic or on the sidewalk.

    Only for a crash with two parties, one cyclist and one motor vehicle, with both
    directions recorded.  With anyone else in the crash (a pedestrian, say) the pair's
    movements do not show that the cyclist's own side meets nobody, so nothing is suggested.
    """
    bikes = [p for p in parties if p["k"] == codes.BICYCLE]
    motors = [p for p in parties if p["k"] in MOTOR]
    pair = len(parties) == 2 and len(bikes) == 1 and len(motors) == 1
    if not (pair and bikes[0]["d"] and motors[0]["d"]):
        return ""
    bike, motor = bikes[0], motors[0]
    turn = (codes.BEARINGS[bike["d"]] - codes.BEARINGS[motor["d"]]) % 360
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


def pattern(parties: list[dict[str, Any]]) -> str:
    """The crash's pattern: the cyclist's direction and movement and the other party's.

    For example "cyclist going straight; car or truck right turn, same
    direction".  It is relative, so the same conflict on two approaches, or
    along a street in both directions, is one pattern; the compass direction
    stays in the crash's own entry (see ``approach``).  Crashes with the same
    pattern are the repeats an engineer looks for.  Empty unless there is one
    cyclist.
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
        turn = int(codes.BEARINGS[other["d"]] - codes.BEARINGS[bike["d"]]) % 360
        relation = RELATION[turn]
    return f"{head}; {other['k']} {codes.MOVES[other['m']]}, {relation}"


def approach(parties: list[dict[str, Any]]) -> str:
    """The one cyclist's compass direction of travel, such as "northbound", or empty."""
    bikes = [p for p in parties if p["k"] == codes.BICYCLE]
    return codes.TRAVEL[bikes[0]["d"]] if len(bikes) == 1 and bikes[0]["d"] else ""


def _code(value: Any) -> str:
    return "" if value is None or value is pd.NA or value != value else str(value).strip()  # noqa: PLR0124


def crash_rows(
    crashes: gpd.GeoDataFrame,
    parties: pd.DataFrame,
    streets: gpd.GeoDataFrame,
    child_max_age: int,
    sites: pd.Series | None = None,
    site_legs: dict[int, list[list[float]]] | None = None,
) -> list[dict[str, Any]]:
    """One entry per bike crash, with its parties, for the page.

    ``sites`` gives the intersection each crash was placed at, by
    ``merged_id`` (see ``place``); crashes not in it are mid-block.
    ``site_legs`` gives the streets at each intersection (``place``'s ``w``);
    without it a crash placed at one has no stored ``fit`` (see ``diagram``);
    a crash placed there has its parties turned to those streets, as its
    collision diagram is drawn on them, rather than to streets near the
    reported point.
    """
    crashes = cyclists(crashes)
    tims = parties[parties.source.eq("tims")]
    ccrs = parties[parties.source.eq("ccrs")].dropna(subset="ccrs_collision_id")
    by_case = dict(iter(tims.groupby(tims.CASE_ID.astype("string"))))
    by_ccrs = dict(iter(ccrs.groupby(ccrs.ccrs_collision_id.astype("string"))))
    bearings = Bearings(streets)
    mapped = street_names(streets)
    where = crashes.geometry.to_crs(CRS_WGS84)
    rows = []
    records: list[Any] = list(crashes.itertuples())
    for i, crash in enumerate(records):
        found = by_case.get(str(crash.CASE_ID)) if pd.notna(crash.CASE_ID) else None
        if found is None and pd.notna(crash.ccrs_collision_id):
            found = by_ccrs.get(str(crash.ccrs_collision_id))
        if found is None:
            found = by_case.get(str(crash.merged_id))
        entries = []
        site = sites.get(crash.merged_id) if sites is not None else None
        legs = (site_legs or {}).get(int(site)) if site is not None and pd.notna(site) else None
        if found is not None:
            # A party travelling one way comes from the leg the other way.
            near = [(b + 180) % 360 for b, _ in legs] if legs else bearings.near(crash.geometry)
            entries = [
                party_entry(p, near, child_max_age)
                for p in found.sort_values("PARTY_NUMBER").itertuples()
            ]
        coded, unclear = wrong_side_coded(crash.cause, entries)
        roads = [
            "" if s in ("None", "nan", "<NA>") else s
            for s in (str(crash.PRIMARY_RD), str(crash.SECONDARY_RD))
        ]
        placed = site is not None and pd.notna(site)
        severity = _code(getattr(crash, "COLLISION_SEVERITY", None))
        light = _code(getattr(crash, "LIGHTING", None))
        row = {
            # Not for a crash that cites the wrong side with the party unclear: nothing then
            # puts the cyclist against traffic, and the crash is not counted as suggested too.
            "ws": "" if unclear else wrong_side_pattern(entries),
            "wc": bool(coded),
            "wu": bool(unclear),
            "lat": round(float(where.y.iloc[i]), 6),
            "lon": round(float(where.x.iloc[i]), 6),
            "y": int(crash.year),
            "ym": crash.date.strftime("%b %Y"),
            "h": None if pd.isna(crash.hour) else int(crash.hour),
            # As the map names the street where it has one name for it, else as reported.
            "st": " / ".join(mapped.get(corridor(s), s.title()) for s in roads if s),
            "cause": crash.cause,
            "coll": codes.COLLISIONS.get(str(crash.TYPE_OF_COLLISION), "not stated"),
            "child": crash.group == CHILD,
            "adult": crash.group == ADULT,
            "com": bool(crash.commute),
            "la": bool(crash.in_city),
            # Outside the city's outline, shown because its intersection is inside
            # (``report map`` marks these); the city's summary leaves it out.
            "eg": bool(getattr(crash, "at_edge", False)),
            # Placed at the corner because the report gave a distance and no direction.
            "ap": getattr(crash, "offset_direction_missing", False) is True,
            "p": entries,
            "sv": severity if severity in codes.SEVERITY else "",
            "lt": light if light in codes.LIGHTING else "",
            "pk": pattern(entries),
            "pd": approach(entries),
            # The streets the crash counts for: both at an intersection, else the one it was on
            # (a report names the nearest cross street for a mid-block crash too).
            "cs": sorted(
                {mapped.get(c, c) for c in map(corridor, roads if placed else roads[:1]) if c}
            ),
            "si": None if site is None or pd.isna(site) else int(site),
        }
        if row["si"] is None and entries:  # a corner's streets are on its site entry (place)
            row["w"] = bearings.legs(crash.geometry)
        # How the movements fit the diagram's streets; the page reads it rather than working it out.
        # Left out for a corner whose streets were not given, so nothing is stored on the wrong widths.
        if row["si"] is None or legs is not None:
            row["fit"] = diagram.fit(
                entries, legs or row.get("w") or [], bool(row["ws"]), not (coded or unclear)
            )
        row["k"] = crash_key(crash.merged_id)
        rows.append(row)
    return _unique_keys(rows)


def crash_key(merged_id: Any) -> str:
    """A short key for one crash, for the page's address (``crash=``).

    Made from the crash's merged id, so the same crash keeps its key when the
    page is built again from newer records; a hash, so the address carries no
    report number.  Twelve hex digits (48 bits): a key from one build is then
    as good as never another crash's in a later one, which a check on one page
    alone (``_unique_keys``) could not promise.
    """
    return hashlib.sha1(str(merged_id).encode()).hexdigest()[:KEY_LENGTH]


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
    crashes: gpd.GeoDataFrame, streets: gpd.GeoDataFrame, area: BaseGeometry
) -> tuple[pd.Series, list[dict[str, Any]]]:
    """The intersection each bike crash happened at, and those intersections.

    Uses the same intersections and rules as the hold-out check
    (``junctions.build_junctions`` and ``junctions.assign_crashes``).  Returns
    the intersection id by ``merged_id`` (mid-block crashes are left out), and
    an entry for each intersection with a crash: id, position, street names and
    the streets meeting there (``Bearings.legs``).
    """
    sites, names = junctions.build_junctions(streets, area)
    if sites.empty:
        return pd.Series(dtype="int64"), []
    hits = junctions.assign_crashes(cyclists(crashes), sites.geometry, names)
    used = sites.loc[sorted(set(hits.site))]
    where = used.geometry.to_crs(CRS_WGS84)
    bearings = Bearings(streets)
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
    return hits.site.astype("int64"), entries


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


def _with_shared(unusual: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The corners with unusually many crashes, each with what its crashes share, if anything."""
    corners = []
    for corner in unusual.get("c", []):
        common = shared(rows, corner.get("si"))
        corners.append(corner if common is None else corner | {"p": common})
    return unusual | {"c": corners}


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
        elif way.startswith("from the cyclist's"):
            said += f", coming {way}"
        elif way in WAY_WORDS:
            against = {"same direction": " as the cyclist", "opposite direction": " to the cyclist"}
            said += WAY_WORDS[way] + ("" if rider else against.get(way, ""))
        elif way:
            return kind
    joined = f"{rider} and {said}" if rider else said
    return f"{joined} ({'; '.join(notes)})" if notes else joined


def shared(rows: list[dict[str, Any]], site: int | None) -> list[Any] | None:
    """What the bike crashes at one intersection on the map have most in common.

    ``[how many share it, the corner's crashes on the map, the conflict]`` for the
    conflict (see ``conflict``) that most of them share, if two or more do; ties go to
    the conflict first by name, so the answer does not depend on the order of the
    records. Crashes with no other party share that, and are counted like any
    conflict. ``None`` if no two share one, or the corner's intersection is not known
    (``site`` is ``None``).
    """
    if site is None:
        return None
    here = [row for row in rows if row.get("si") == site]
    found = Counter(c for row in here if (c := conflict(row.get("pk") or "")))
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
    last = pd.to_datetime(crashes.date).max()
    return "" if pd.isna(last) else f"{last:%B %Y}"


# The months COVID-19 cut travel in California, shaded on every corner's timeline: from the
# state's stay-at-home order (19 March 2020) to the end of 2021, when bike crashes in every
# site city were still about a third below 2019's (plans/crash-timeline-242.md, Findings).
COVID = ("2020-03", "2021-12")
# A full year whose injury crashes in the city (of every kind) are under this share of the
# city's usual year is marked as reading low.  Falls that big are far beyond chance at a
# city's count of crashes, and ``checks.reporting.city_drops`` misses one that recovers
# (Los Altos 2023-24, Santa Clara 2021, Santa Rosa 2021).
LOW_SHARE = 0.6
# The usual year is the median of at least this many full years outside the COVID months.
LOW_YEARS = 3


def _month(when: pd.Timestamp) -> str:
    return f"{when:%Y-%m}"


def timeline(
    crashes: pd.DataFrame, drops: pd.DataFrame | None, first_year: int
) -> dict[str, Any] | None:
    """What every corner's timeline of bike crashes is drawn against (#242).

    ``crashes`` is every injury crash in the city (``date``, and ``source`` where the table
    has it), ``drops`` ``checks.reporting.city_drops``'s table.  Returns the months the
    records span, from January of ``first_year`` to the last crash's month (``a``, ``b``,
    as YYYY-MM), and the city-wide spans in which counts read low for reasons that are not
    the corner's (``s``: [from, to, kind] with months as YYYY-MM):

    - ``covid``: ``COVID``.
    - ``drop`` or ``stop``: a department's lasting fall in reports, or its stop, from when
      ``city_drops`` places it to the end of the records, or to the end of a gap's last
      year (``until_year``); none that starts after them.
    - ``low``: full years under ``LOW_SHARE`` of the usual year, joined when consecutive,
      outside the COVID months and any drop or stop.
    - ``ccrs``: the latest months, recorded only in CCRS: TIMS has not caught up with them,
      and reports are still coming in.

    None with no crash to date.  The page draws these and claims nothing about a trend.
    """
    dates = pd.to_datetime(crashes["date"]) if len(crashes) else pd.Series(dtype="datetime64[ns]")
    if dates.isna().all():
        return None
    start, end = pd.Timestamp(f"{first_year}-01-01"), dates.max()
    a, b = _month(start), _month(end)
    spans: list[list[str]] = []
    if COVID[0] <= b and COVID[1] >= a:
        spans.append([max(COVID[0], a), min(COVID[1], b), "covid"])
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
    covid = range(int(COVID[0][:4]), int(COVID[1][:4]) + 1)
    usual_years = [
        y
        for y in full
        if y not in covid and not any(f"{y}-12" >= f and f"{y}-01" <= t for f, t in fell)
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
    if "source" in crashes:
        tims = dates[crashes["source"].astype("string").eq("tims").fillna(False).to_numpy()]
        tims = tims.dropna()  # an undated TIMS row says nothing of when TIMS ends (CT-05)
        if len(tims) and _month(tims.max()) < b:
            after = _month(tims.max() + pd.offsets.MonthBegin(1))
            spans.append([after, b, "ccrs"])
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
    """

    def compact(value: Any) -> str:
        # Inside a <script> block: text from a crash report or a street name
        # must not be able to close the block or start a comment.
        text = json.dumps(value, separators=(",", ":"))
        for mark, safe in SCRIPT_SAFE.items():
            text = text.replace(mark, safe)
        return text

    template = resources.files("bike_safety_ca.report").joinpath("movement_map.html").read_text()
    warn, credit = SYNTHETIC_NOTICE if config.synthetic else ("", REAL_CREDIT)
    fills = {
        "/*WARN*/": f'<div class="warn">{html.escape(warn)}</div>' if warn else "",
        "/*CREDIT*/": html.escape(credit),
        "/*SHORT*/": html.escape(SYNTHETIC_SHORT if config.synthetic else REAL_SHORT),
        "/*REPORTING*/": compact(warnings or []),
        "/*TIMELINE*/": compact(marks),
        "/*EVENTS*/": compact(events or []),
        "/*EVENTS_FROM*/": compact(events_from),
        "/*TO*/": html.escape(f", records to {records_to}") if records_to and not warn else "",
        "/*REPO*/": links.REPO,
        "/*MODEL_DOC*/": links.MODEL_DOC,
        "/*CRASH_DOC*/": links.CRASH_DOC,
        "/*SITES*/": compact(sites or []),
        "/*RANKED*/": compact(ranked or []),
        "/*STUDY*/": compact(study or []),
        "/*STUDYHOW*/": compact(study_how),
        "/*KINDS*/": compact(kinds or []),
        "/*CIRCLES*/": compact(circles or {"y": "", "c": []}),
        "/*CHANGED*/": compact(changed or []),
        "/*UNUSUAL*/": compact(_with_shared(unusual, rows) if unusual else {"y": "", "c": []}),
        "/*SEVERITY*/": compact(codes.SEVERITY),
        "/*LIGHT*/": compact(codes.LIGHTING),
        "/*DARK*/": compact(list(codes.DARK)),
        "/*STREETS*/": compact(lines),
        "/*LABELS*/": compact(labels),
        "/*CITYLINE*/": compact(city_line or []),
        "/*LINE_IS_CITY*/": "true" if line_is_city else "false",
        "/*DATA*/": compact(rows),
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
        ),
        "/*MOVE*/": compact(codes.MOVES),
        "/*CENTRE*/": compact([round(centre[0], 4), round(centre[1], 4)]),
        "/*CITY*/": html.escape(config.city),
        "/*AREA*/": html.escape(view_label),
        "/*MARGIN*/": json.dumps(margin_m),
        "/*CHILD*/": html.escape(f"{config.child_max_age} or under"),
    }
    # One pass, so a mark inside a street name or record is not filled in turn.
    filled = re.sub("|".join(map(re.escape, fills)), lambda m: fills[m.group(0)], template)
    return inline_leaflet(filled) if offline else filled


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
    decide: Callable[[list[dict[str, Any]]], tuple[dict[str, Any] | None, list[dict[str, Any]]]]
    | None = None,
) -> Path:
    """Write the map of ``crashes`` (as loaded by ``report.crashes.load``) to ``out``.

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
    of the corner each is at.
    """
    # The records' last month is read from every crash in the area, before the view keeps
    # the city and its margin, as the city's page counts it (the area's summary): not the
    # city's last crash, which can be months before the records end, and not one outside
    # the area kept only for its corner inside (``at_edge``), which no summary counts.
    edge = crashes["at_edge"].fillna(False).astype(bool) if "at_edge" in crashes else None
    ends = records_to(crashes if edge is None else crashes[~edge])
    # The timelines' city-wide marks are the city's alone, as its reporting warnings are.
    town = crashes if edge is None else crashes[~edge]
    if "in_city" in town:
        town = town[town.in_city.fillna(False).astype(bool)]
    marks = timeline(town, drops, config.first_year)
    # The changes at corners (#252), each at the listed corner it is at: the city's street
    # change lists, read once so that the record is of what is drawn, and any file of its own.
    listed = [*(ranked or []), *((unusual or {}).get("c") or [])]
    corners = [(k["lat"], k["lon"]) for k in listed]
    box = (config.latitude, config.longitude)
    entries = change_files.items(change_lists)
    events = local.attach(
        local.on_lists(entries, change_lists, config.city, *box),
        corners,
        within=local.LIST_M,
        tell=False,
    )
    own = config.timeline_events
    if own is not None and own not in [path.resolve() for path in change_lists]:
        events += local.attach(local.load(own, *box, config.city), corners)
        events.sort(key=lambda e: (e[2], e[3] or ""))
    events_from = change_files.record(change_lists, entries, local.city_id(config.city))
    if view is not None:
        crashes = crashes[crashes.geometry.within(view)]
    bike = cyclists(crashes)
    at: pd.Series | None = None
    sites: list[dict[str, Any]] = []
    if area is not None and len(bike):
        at, sites = place(bike, streets, area)
    legs = {s["i"]: s["w"] for s in sites}
    rows = crash_rows(bike, parties, streets, config.child_max_age, at, legs) if len(bike) else []
    # The corners' standing (``report.corner_states``) is decided from these crashes, as
    # the map holds them: which stand-out corners rest on too few crashes, and so where
    # each is on the list, and the changed corners' marks.
    if decide is not None:
        unusual, changed = decide(rows)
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
        kinds=_kinds(rows, sites, kind_corners, kind_years),
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    return out
