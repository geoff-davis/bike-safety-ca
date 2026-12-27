"""Write ``site/street_signs.json``: the traffic signals and stop signs the street map
(OpenStreetMap, as the city's route studies read it) shows at each stand-out corner a city
page lists, for biking and for walking.

    uv run python -m bike_safety_ca.site.street_signs --root <folder with output/>

Run it again when a city's list or route study changes: it adds to what is there, and a
corner whose signal is gone from the street map is taken out by hand. A corner under "doubtful" (kept by
hand, with the reason) is one where the map was looked at and is not to be relied on; the
page then says nothing that depends on it. Cities without a route study have no entry, and
their pages say nothing of signals either.
"""

import argparse
import json
from pathlib import Path

import geopandas as gpd

from bike_safety_ca.report import corner_clues, ranking
from bike_safety_ca.site import build
from bike_safety_ca.site.why_here import SIGNS

UTM = 26910  # metres, for the Bay Area
NEAR_M = 45


def control(nodes: gpd.GeoDataFrame, lat: float, lon: float) -> str:
    """ "signal", "stops" or "" for the corner at a place, from a study's nodes in metres."""
    at = gpd.GeoSeries(gpd.points_from_xy([lon], [lat]), crs=4326).to_crs(UTM).iloc[0]
    near = nodes.iloc[nodes.sindex.query(at.buffer(NEAR_M))]
    metres = near.distance(at)
    kind = near.control.fillna("").astype(str)
    signals = [round(m) for m in metres[kind.str.startswith("signal")]]
    stops = [round(m) for m in metres[kind == "stop"]]
    if corner_clues.signal_there(signals):
        return "signal"
    return "stops" if corner_clues.stops_there(stops, signals) else ""


def for_city(city: build.City) -> dict[str, str]:
    """Each listed corner's control, by its name, from the first route study to show one."""
    out: dict[str, str] = {}
    listed = [
        (ranking.label(row), row.latitude, row.longitude)
        for table in build.standout_page(city)
        if table is not None
        for _, row in build.numbered(table)
    ]
    walking = build.on_foot(city)
    for part in build.walking_shown(walking) if walking else ():
        listed += [(c.name, c.lat, c.lon) for c in part]
    for folder in getattr(city, "routes", None) or ():
        file = Path(folder).parent / "nodes.parquet"
        if not file.exists():
            continue
        nodes = gpd.read_parquet(file).to_crs(UTM)
        for name, lat, lon in listed:
            out[name] = out.get(name) or control(nodes, lat, lon)
    return {name: kind for name, kind in out.items() if kind}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("site/cities.yaml"))
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=SIGNS)
    args = parser.parse_args(argv)
    held = json.loads(args.out.read_text()) if args.out.exists() else {}
    site = build.load(args.config, args.root)
    corners = dict(held.get("corners", {}))
    for city in site.cities:
        corners[city.id] = corners.get(city.id, {}) | for_city(city)
    held = {
        "doubtful": held.get("doubtful", {}),
        "corners": {city: found for city, found in sorted(corners.items()) if found},
    }
    args.out.write_text(json.dumps(held, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
