"""Write what is known of a traffic signal at each corner with a page, for what the page says
is worth looking at (``why_here.controls``), in two files that stay apart:

- ``site/signals.json``: what the street map alone says. OpenStreetMap's license, the ODbL,
  covers the file, and it says so.
- ``site/signal_lists.json``: what a city's own list alone says, where its terms let us use
  it. Where each list came from, its terms and its credit are written there by hand, as is
  ``leave_out``: the corners that are to say nothing. Only its ``corners`` are written here.

    python -m bike_safety_ca.site.signals --root <folder with output/> --osm <osm.json> \\
        --lists <folder>

``osm.json`` is the street map's signals (Overpass: every node tagged
``highway=traffic_signals`` around the cities). ``<folder>`` has a ``<city>.json`` for each city
with a list: the ``[longitude, latitude]`` of each of its working signals, or signal poles.
"""

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

import geopandas as gpd

from bike_safety_ca.report import corner_clues
from bike_safety_ca.site import build, corner_pages
from bike_safety_ca.site.why_here import SIGNAL_LISTS, SIGNALS

UTM = 26910  # metres, for the Bay Area
CLEAR_M = 60  # no signal this near a corner: a nearer one may be its own, drawn off its middle
LIST_M = 30  # a city's list has one point for a signal, about its middle
POLE_M = 25  # or one for each pole
# Lights that do not run an intersection: ramp meters, flashers, crossings away from one.
OTHER = {"ramp_meter", "blinker", "emergency", "pedestrian_crossing", "hawk"}


def on_map(metres: Sequence[float]) -> str:
    """What the street map says of a corner with signals at these distances."""
    if corner_clues.signal_there(metres):
        return "signal"
    return "near" if any(m <= CLEAR_M for m in metres) else "none"


def on_list(metres: Sequence[float], poles: bool = False) -> str:
    """What a city's list says of a corner with its signals, or ``poles``, at these distances."""
    if any(m <= (POLE_M if poles else LIST_M) for m in metres):
        return "signal"
    return "near" if any(m <= CLEAR_M for m in metres) else "none"


def _points(at: Sequence[Sequence[float]]) -> gpd.GeoSeries:
    """Longitudes and latitudes, in metres."""
    points = gpd.points_from_xy([p[0] for p in at], [p[1] for p in at])
    return gpd.GeoSeries(points, crs=4326).to_crs(UTM)


def _mapped(osm: Path) -> gpd.GeoSeries:
    nodes = json.loads(osm.read_text())["elements"]
    return _points(
        [
            (node["lon"], node["lat"])
            for node in nodes
            if "traffic_signals" in (node["tags"].get("highway") or "")
            and node["tags"].get("traffic_signals") not in OTHER
        ]
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="where output/ paths start")
    for name in ("osm", "lists"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    mapped = _mapped(args.osm)
    held, lists = (json.loads(p.read_text()) for p in (SIGNALS, SIGNAL_LISTS))
    held["corners"], lists["corners"] = {}, {}
    site = build.load(Path("site/cities.yaml"), args.root)
    for city in site.cities:
        corners = corner_pages.every(site, city, build.on_foot(city))
        points = _points([(c["lon"], c["lat"]) for c in corners])
        names = [c["name"] for c in corners]
        held["corners"][city.id] = {
            name: on_map(list(mapped.distance(p))) for name, p in zip(names, points, strict=True)
        }
        if source := lists["cities"].get(city.id):
            listed = _points(json.loads((args.lists / f"{city.id}.json").read_text()))
            poles = bool(source.get("poles"))
            lists["corners"][city.id] = {
                name: on_list(list(listed.distance(p)), poles)
                for name, p in zip(names, points, strict=True)
            }
    for path, data in ((SIGNALS, held), (SIGNAL_LISTS, lists)):
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
