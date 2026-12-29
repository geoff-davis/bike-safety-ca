"""Write ``site/signals.json``: whether each corner with a page has a traffic signal, for what
the page says is worth looking at (``why_here.controls``).

    python -m bike_safety_ca.site.signals --root <folder with output/> --osm <osm.json> \\
        --second <second.json> --sources <sources.json>

``osm.json`` is the street map's signals (Overpass: every node tagged
``highway=traffic_signals`` around the cities). ``second.json`` is a second look at each
corner, by city and name: ``{"state": "signal" | "none" | "unsure", "source": "list" |
"imagery" | "list and imagery"}``, from the city's own list where there is one, else from
aerial pictures. "none" from a list needs an aerial picture to agree: of the 90 corners whose
pages would have said there is no signal (2026-12-29), 12 looked signalled or could not be
seen, though the map and the list had none.
``sources.json`` says where each city's second look came from, with the ``credit`` its pages
give; its ``no_none`` lists the cities whose check was too poor to say a corner has no signal.

A corner has no signal only where all of them say so: the street map lacks many signals in some
cities, and a city's list leaves out those the state or a neighbour runs. A corner the two
differ on is written as "unsure", and its page takes neither for a fact; one that neither
settles is left out, and its page says what it did before.
"""

import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import geopandas as gpd

from bike_safety_ca.report import corner_clues
from bike_safety_ca.site import build, corner_pages
from bike_safety_ca.site.why_here import SIGNALS, SIGNS

UTM = 26910  # metres, for the Bay Area
CLEAR_M = 60  # no signal this near a corner: a nearer one may be its own, drawn off its middle
# Lights that do not run an intersection: ramp meters, flashers, crossings away from one.
OTHER = {"ramp_meter", "blinker", "emergency", "pedestrian_crossing", "hawk"}


def on_map(metres: Sequence[float]) -> str:
    """What the street map says of a corner with signals at these distances."""
    if corner_clues.signal_there(metres):
        return "signal"
    return "unsure" if any(m <= CLEAR_M for m in metres) else "none"


def settle(
    mapped: str,
    second: Mapping[str, Any] | None,
    none: bool = True,
    doubtful: bool = False,
    has_list: bool = True,
) -> str | None:
    """A corner's state from the two sources, "unsure" where they differ and None where they
    do not settle it. ``none``: whether the city's second look is good enough to say there is
    no signal. ``doubtful``: whether the street map's signal there has been doubted, so that
    it needs the second look to agree. ``has_list``: whether the city has its own list, which
    "none" then needs beside the picture."""
    state = second["state"] if second else "unsure"
    if state == "signal":
        # A city lists its own signals, which the map can lack; a picture alone is not enough.
        listed = second is not None and second["source"] == "list"
        return "signal" if listed or mapped != "none" else "unsure"
    if state == "none":
        if mapped == "signal":
            return "unsure"
        seen = second["source"] if second else ""
        shown = seen == "list and imagery" or (seen == "imagery" and not has_list)
        return "none" if mapped == "none" and none and shown else None
    return "signal" if mapped == "signal" and not doubtful else None


def _signals(osm: Path) -> gpd.GeoSeries:
    nodes = [
        node
        for node in json.loads(osm.read_text())["elements"]
        if "traffic_signals" in (node["tags"].get("highway") or "")
        and node["tags"].get("traffic_signals") not in OTHER
    ]
    points = gpd.points_from_xy([n["lon"] for n in nodes], [n["lat"] for n in nodes])
    return gpd.GeoSeries(points, crs=4326).to_crs(UTM)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="where output/ paths start")
    for name in ("osm", "second", "sources"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    signals = _signals(args.osm)
    second, sources = (json.loads(p.read_text()) for p in (args.second, args.sources))
    site = build.load(Path("site/cities.yaml"), args.root)
    doubtful = json.loads(SIGNS.read_text())["doubtful"]
    held: dict[str, dict[str, str]] = {}
    for city in site.cities:
        corners = corner_pages.every(site, city, build.on_foot(city))
        points = gpd.GeoSeries(
            gpd.points_from_xy([c["lon"] for c in corners], [c["lat"] for c in corners]), crs=4326
        ).to_crs(UTM)
        for corner, point in zip(corners, points, strict=True):
            metres = signals.distance(point)
            near = metres[metres <= CLEAR_M]
            state = settle(
                on_map(list(near)),
                second.get(city.id, {}).get(corner["name"]),
                city.id not in sources.get("no_none", []),
                corner["name"] in doubtful.get(city.id, {}),
                "credit" in sources["cities"][city.id],
            )
            if state:
                held.setdefault(city.id, {})[corner["name"]] = state
    text = json.dumps({"sources": sources, "corners": held}, indent=1, sort_keys=True)
    SIGNALS.write_text(text + "\n")


if __name__ == "__main__":
    main()
