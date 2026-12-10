"""What OpenStreetMap shows already at a report's corners: signals, crosswalks, bike lanes.

A report must never imply a corner lacks a crosswalk or bike lane that is there.
This cuts the few OpenStreetMap features that say so from a regional extract
(such as Geofabrik's ``norcal-latest.osm.pbf``) into ``osm_facilities.json`` in
the city's output folder, with the map's date; the facts (``facts.py``) read it
when it is there and give each listed corner and place to watch what is mapped
within ``NEAR_M`` metres.

Kept: nodes tagged as traffic signals, stop or yield signs, or crossings, and
ways tagged as bike paths, footway crossings, or with a ``cycleway`` tag. The map
is volunteers' work: it can be incomplete or out of date, and a report says so.

Needs the optional ``osmium`` package: ``uv sync --extra extract``.
OpenStreetMap data is (c) OpenStreetMap contributors under the ODbL 1.0.
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from shapely import LineString, Point, prepare
from shapely import box as rectangle

FILE = "osm_facilities.json"
NEAR_M = 30.0  # mapped this close to a corner counts as at it
SIGNAL_M = 35.0  # as ``network.junctions.osm_control`` takes a signal
PAD_DEG = 0.002  # around the corners, so a feature just outside the outermost is kept
LANE_KEYS = ("cycleway", "cycleway:left", "cycleway:right", "cycleway:both")
LANES = {"lane", "track", "buffered_lane", "opposite_lane", "opposite_track"}
SHARED = {"shared_lane"}
MARKED = {"marked", "zebra", "uncontrolled"}  # "uncontrolled" is a marked crossing in OSM
NODE_HIGHWAYS = {"traffic_signals", "stop", "give_way", "crossing"}

Box = tuple[float, float, float, float]  # west, south, east, north


# Roads a crosswalk can cross, named in the cut's ``on`` (not paths or footways).
ROADS = frozenset(
    (
        "motorway",
        "trunk",
        "primary",
        "secondary",
        "tertiary",
        "unclassified",
        "residential",
        "motorway_link",
        "trunk_link",
        "primary_link",
        "secondary_link",
        "tertiary_link",
        "living_street",
        "service",
    )
)


def _kept_node(tags: Mapping[str, str]) -> bool:
    return tags.get("highway") in NODE_HIGHWAYS or "crossing" in tags


def _crossing_way(tags: Mapping[str, str]) -> bool:
    """A footway or bike crossing mapped as a way across the road."""
    return tags.get("footway") == "crossing" or tags.get("cycleway") == "crossing"


def _kept_way(tags: Mapping[str, str]) -> bool:
    return (
        tags.get("highway") == "cycleway"
        or _crossing_way(tags)
        or any(tags.get(k) in LANES | SHARED for k in LANE_KEYS)
    )


def extract(pbf: Path, boxes: Mapping[str, Box]) -> dict[str, dict[str, Any]]:
    """The kept features in each named box, read from ``pbf`` in one pass."""
    try:
        import osmium
    except ImportError as error:
        raise RuntimeError(
            "reading an extract needs the osmium package: uv sync --extra extract"
        ) from error

    reader = osmium.io.Reader(str(pbf), osmium.osm.osm_entity_bits.NOTHING)
    header = reader.header()
    reader.close()
    base = header.get("osmosis_replication_timestamp") or header.get("timestamp") or ""
    if not base:
        raise ValueError(f"{pbf} gives no date in its header: a report must say how old the map is")
    covered = header.box()
    if covered.valid():
        low, high = covered.bottom_left, covered.top_right
        for name, (west, south, east, north) in boxes.items():
            if not (
                low.lon <= west and low.lat <= south and east <= high.lon and north <= high.lat
            ):
                raise ValueError(f"{name}: its box reaches outside the extract {pbf}")
    found: dict[str, dict[str, Any]] = {
        name: {
            "as_of": base[:10],
            "source": f"{pbf.name} (OpenStreetMap extract)",
            "box": list(box),
            "nodes": [],
            "ways": [],
        }
        for name, box in boxes.items()
    }

    def inside(lon: float, lat: float) -> list[str]:
        return [n for n, (w, s, e, no) in boxes.items() if w <= lon <= e and s <= lat <= no]

    areas = {name: rectangle(*box) for name, box in boxes.items()}
    for area in areas.values():
        prepare(area)

    def crossed(points: list[tuple[float, float]]) -> list[str]:
        """The boxes a way's line touches: a vertex inside, or a segment across."""
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        line = LineString(points) if len(points) > 1 else Point(points[0])
        return [
            n
            for n, (w, s, e, no) in boxes.items()
            if not (max(xs) < w or min(xs) > e or max(ys) < s or min(ys) > no)
            and areas[n].intersects(line)
        ]

    # Which named roads each kept crossing lies on, so a report can tell a crosswalk
    # across the road a route crosses from one across the side street (``crosswalk_on``).
    kept: dict[int, list[dict[str, Any]]] = {}
    crossing_refs: list[tuple[dict[str, Any], list[int]]] = []
    roads: dict[int, set[str]] = {}
    for item in osmium.FileProcessor(str(pbf)).with_locations():
        if isinstance(item, osmium.osm.Way) and item.tags.get("highway") in ROADS:
            road = item.tags.get("name")
            if road:
                try:
                    if crossed([(node.lon, node.lat) for node in item.nodes]):
                        for node in item.nodes:
                            roads.setdefault(node.ref, set()).add(road)
                except osmium.InvalidLocationError:
                    pass
        if isinstance(item, osmium.osm.Node):
            if not len(item.tags):
                continue
            tags = dict(item.tags)
            if not _kept_node(tags):
                continue
            lon, lat = item.location.lon, item.location.lat
            for name in inside(lon, lat):
                entry = {"id": item.id, "lat": lat, "lon": lon, "tags": tags}
                found[name]["nodes"].append(entry)
                kept.setdefault(item.id, []).append(entry)
        elif isinstance(item, osmium.osm.Way):
            tags = dict(item.tags)
            if not _kept_way(tags):
                continue
            try:
                points = [(node.lon, node.lat) for node in item.nodes]
            except osmium.InvalidLocationError:
                continue
            if not points:
                continue
            for name in crossed(points):
                entry = {"id": item.id, "coords": points, "tags": tags}
                found[name]["ways"].append(entry)
                if _crossing_way(tags):
                    crossing_refs.append((entry, [node.ref for node in item.nodes]))
    for node_id, entries in kept.items():
        for entry in entries:
            entry["on"] = sorted(roads.get(node_id, ()))
    for entry, refs in crossing_refs:
        entry["on"] = sorted(set().union(*(roads.get(r, set()) for r in refs)))
    return found


def crosswalk_on(held: Mapping[str, Any], lat: float, lon: float, road: str) -> bool | None:
    """Whether a marked crosswalk across ``road`` is mapped within ``SIGNAL_M`` of
    (lat, lon), a junction's own reach (a crosswalk on the side street does not count).
    None when the cut does not cover the point or predates the ``on`` record."""
    if "box" not in held or not covers(held, lat, lon):
        return None
    xy = _Local(lat, lon)
    corner = Point(0.0, 0.0)
    told = False
    for node in held.get("nodes", []):
        tags = node["tags"]
        if not (tags.get("highway") == "crossing" or "crossing" in tags) or "on" not in node:
            continue
        told = True
        if (
            road in node["on"]
            and marked(tags) is True
            and corner.distance(Point(xy(node["lon"], node["lat"]))) <= SIGNAL_M
        ):
            return True
    for way in held.get("ways", []):
        if not _crossing_way(way["tags"]) or "on" not in way:
            continue
        told = True
        if road in way["on"] and marked(way["tags"]) is True:
            coords = [xy(x, y) for x, y in way["coords"]]
            line = LineString(coords) if len(coords) > 1 else Point(coords[0])
            if line.distance(corner) <= SIGNAL_M:
                return True
    return False if told else None


def box_around(points: Sequence[tuple[float, float]], pad: float = PAD_DEG) -> Box:
    """The box (west, south, east, north) around (lat, lon) points, padded."""
    lats, lons = [p[0] for p in points], [p[1] for p in points]
    return (min(lons) - pad, min(lats) - pad, max(lons) + pad, max(lats) + pad)


def load(folder: Path) -> dict[str, Any] | None:
    path = folder / FILE
    if not path.exists():
        return None
    held: dict[str, Any] = json.loads(path.read_text())
    if not held.get("as_of"):
        raise ValueError(f"{path} gives no date for its map: cut it again")
    return held


def marked(tags: Mapping[str, str]) -> bool | None:
    """Whether a crossing is marked: True, False, or None when the map does not say."""
    markings = tags.get("crossing:markings")
    if markings:
        return markings != "no"
    kinds = set(tags.get("crossing", "").split(";"))
    if kinds & MARKED:
        return True
    if "unmarked" in kinds:
        return False
    return None


class _Local:
    """Metres east and north of a corner, near enough for distances of tens of metres."""

    def __init__(self, lat: float, lon: float) -> None:
        self.lat, self.lon = lat, lon
        self.kx = 111_320.0 * math.cos(math.radians(lat))

    def __call__(self, lon: float, lat: float) -> tuple[float, float]:
        return ((lon - self.lon) * self.kx, (lat - self.lat) * 110_540.0)


def covers(held: Mapping[str, Any], lat: float, lon: float) -> bool:
    """Whether the cut's box holds everything within ``SIGNAL_M`` of the corner."""
    west, south, east, north = held["box"]
    dlat = SIGNAL_M / 110_540.0
    dlon = SIGNAL_M / (111_320.0 * math.cos(math.radians(lat)))
    return west <= lon - dlon and east >= lon + dlon and south <= lat - dlat and north >= lat + dlat


def near_crossings(
    held: Mapping[str, Any], lat: float, lon: float, reach: float
) -> list[tuple[Mapping[str, Any], list[str]]]:
    """Each crossing mapped within ``reach`` metres of (lat, lon), node or way, as its
    tags and the names of the roads it crosses (empty where the cut did not record them)."""
    xy = _Local(lat, lon)
    corner = Point(0.0, 0.0)
    found: list[tuple[Mapping[str, Any], list[str]]] = []
    for node in held.get("nodes", []):
        tags = node["tags"]
        if tags.get("highway") == "crossing" or "crossing" in tags:
            if corner.distance(Point(xy(node["lon"], node["lat"]))) <= reach:
                found.append((tags, list(node.get("on") or [])))
    for way in held.get("ways", []):
        if _crossing_way(way["tags"]):
            coords = [xy(x, y) for x, y in way["coords"]]
            line = LineString(coords) if len(coords) > 1 else Point(coords[0])
            if line.distance(corner) <= reach:
                found.append((way["tags"], list(way.get("on") or [])))
    return found


# A crossing's flashing beacons: OpenStreetMap's ``flashing_lights``, any value but
# "no"; "button" is pushed to flash (an RRFB). A local report's beacons are push-button.
NO_BEACONS = {"beacon_crossings": "", "beacon_button": False, "beacon_source": ""}


def signalled(tags: Mapping[str, str]) -> bool:
    """Whether a node or crossing is at a traffic signal."""
    return (
        tags.get("highway") == "traffic_signals"
        or "traffic_signals" in {x.strip() for x in tags.get("crossing", "").split(";")}
        or tags.get("crossing:signals") == "yes"
    )


def signal_at(held: Mapping[str, Any], lat: float, lon: float) -> bool:
    """Whether a traffic signal is mapped within ``SIGNAL_M`` of (lat, lon): a signal node,
    or a crossing node or way tagged as signalled (a way's signal covers the crossing node
    it shares, which may carry no signal tag of its own)."""
    xy = _Local(lat, lon)
    corner = Point(0.0, 0.0)
    nodes = any(
        signalled(n["tags"]) and corner.distance(Point(xy(n["lon"], n["lat"]))) <= SIGNAL_M
        for n in held.get("nodes", [])
    )
    return nodes or any(signalled(t) for t, _ in near_crossings(held, lat, lon, SIGNAL_M))


def beacons(
    held: Mapping[str, Any],
    near: Sequence[tuple[Mapping[str, Any], Sequence[str]]],
    signal: bool = False,
) -> dict[str, Any]:
    """Whether a marked crossing in ``near`` (``near_crossings``) has flashing beacons:
    ``beacon_crossings`` "osm" where OpenStreetMap tags them, "local" where a local report
    names the road it crosses (``held["local"]``, see ``facts.local_facilities``), else
    ""; ``beacon_button`` whether they are pushed to flash; ``beacon_source`` the local
    report's source. A local report covers only uncontrolled crosswalks: never one at a
    traffic signal (``signal``, or the crossing's own tags)."""
    marked_near = [(t, on) for t, on in near if marked(t) is True]
    lights = [t.get("flashing_lights", "no") for t, _ in marked_near]
    lights = [x for x in lights if x != "no"]
    if lights:
        return {**NO_BEACONS, "beacon_crossings": "osm", "beacon_button": "button" in lights}
    uncontrolled = [] if signal else [(t, on) for t, on in marked_near if not signalled(t)]
    for x in held.get("local", []):
        road = str(x.get("road") or "").strip()
        if x.get("facility") == "beacons" and road:
            if any(road in name for _, on in uncontrolled for name in on):
                source = str(x["source"]).strip()
                return {"beacon_crossings": "local", "beacon_button": True, "beacon_source": source}
    return dict(NO_BEACONS)


def beacons_on(
    held: Mapping[str, Any], lat: float, lon: float, roads: Sequence[str]
) -> dict[str, Any]:
    """``beacons`` for the marked crossings across any of ``roads`` within ``SIGNAL_M``,
    the reach ``crosswalk_on`` checks."""
    near = [(t, on) for t, on in near_crossings(held, lat, lon, SIGNAL_M) if set(on) & set(roads)]
    return beacons(held, near, signal_at(held, lat, lon))


def at(held: Mapping[str, Any], lat: float, lon: float) -> dict[str, Any] | None:
    """What is mapped at the corner (lat, lon): see the module notes. None when the cut
    does not cover the corner, so that nothing is said about it."""
    if not covers(held, lat, lon):
        return None
    xy = _Local(lat, lon)
    corner = Point(0.0, 0.0)
    nodes = []
    for node in held.get("nodes", []):
        d = corner.distance(Point(xy(node["lon"], node["lat"])))
        nodes.append((d, node["tags"]))
    near = [t for d, t in nodes if d <= NEAR_M]
    stops = [t for t in near if t.get("highway") == "stop"]
    crossings = [t for t in near if t.get("highway") == "crossing" or "crossing" in t]
    lanes: set[str] = set()
    shared: set[str] = set()
    paths: set[str] = set()
    unnamed_lanes = False
    for way in held.get("ways", []):
        coords = [xy(x, y) for x, y in way["coords"]]
        line = LineString(coords) if len(coords) > 1 else Point(coords[0])
        if line.distance(corner) > NEAR_M:
            continue
        tags = way["tags"]
        values = {tags.get(k) for k in LANE_KEYS}
        if _crossing_way(tags):
            crossings.append(tags)
        elif tags.get("highway") == "cycleway":
            paths.add(tags.get("name", ""))
        elif values & LANES:
            if tags.get("name"):
                lanes.add(tags["name"])
            else:
                unnamed_lanes = True
        elif tags.get("name") and values & SHARED:
            shared.add(tags["name"])
    return {
        "signal": any(
            d <= SIGNAL_M
            and (t.get("highway") == "traffic_signals" or t.get("crossing") == "traffic_signals")
            for d, t in nodes
        ),
        "all_way_stop": any(t.get("stop") == "all" for t in stops)
        or (len(stops) >= 3 and not any(t.get("stop") == "minor" for t in stops)),
        # Counts would mislead: one crosswalk is often mapped as several crossings.
        "marked_crossings": any(marked(t) is True for t in crossings),
        "signal_crossings": any(
            marked(t) is None and "traffic_signals" in t.get("crossing", "") for t in crossings
        ),
        **beacons(held, near_crossings(held, lat, lon, NEAR_M), signal_at(held, lat, lon)),
        "bike_lanes": sorted(lanes),
        "unnamed_bike_lanes": unnamed_lanes,
        "shared_lanes": sorted(shared - lanes),
        "bike_paths": sorted(p for p in paths if p) + (["unnamed"] if "" in paths else []),
    }


def main(argv: list[str] | None = None) -> None:
    from bike_safety_ca.actions import facts
    from bike_safety_ca.site import build

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cities", nargs="+", help="city ids from cities.yaml, e.g. los-altos")
    parser.add_argument("--extract", type=Path, required=True, help="a regional .osm.pbf")
    parser.add_argument("--config", type=Path, default=Path("site/cities.yaml"))
    parser.add_argument("--root", type=Path, default=Path("."), help="where output/ paths start")
    args = parser.parse_args(argv)
    site = build.load(args.config, args.root)
    by_id = {c.id: c for c in site.cities}
    for wanted in args.cities:
        if wanted not in by_id:
            parser.error(f"no city {wanted!r} in {args.config}")
    boxes = {}
    for wanted in args.cities:
        found, _ = facts.candidates(by_id[wanted])
        boxes[wanted] = box_around([(float(c.row.latitude), float(c.row.longitude)) for c in found])
    for name, held in extract(args.extract, boxes).items():
        target = by_id[name].folder / FILE
        target.write_text(json.dumps(held) + "\n")
        print(f"wrote {target}: {len(held['nodes'])} nodes, {len(held['ways'])} ways")


if __name__ == "__main__":
    main()
