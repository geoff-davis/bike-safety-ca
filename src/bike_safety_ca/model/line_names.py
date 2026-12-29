"""Name the cities across the line in rankings already made, without fitting them again.

    python -m bike_safety_ca.model.line_names --config config/<city>.yaml \\
        --ranking <folder>/ranking --boundaries data/raw/boundaries --out <new folder>

For a ranking made with no Census place outlines at hand, whose corners on the city line
name no neighbour. Only ``shared_with`` is written, by the rule of ``ranking.neighbours``;
every other value is copied as it is, into a new folder.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import Point, shape

from bike_safety_ca import config as settings
from bike_safety_ca.config import Config
from bike_safety_ca.download import census
from bike_safety_ca.model import ranking
from crash_corners.io import CRS_WGS84


def name(source: Path, target: Path, config: Config, places: Path) -> tuple[int, int]:
    """Write ``source`` (a ranking's CSV, its GeoJSON beside it if there is one) into the
    folder ``target`` with its neighbours named: how many corners are on the line, and how
    many of them have a name.

    A corner's place is the GeoJSON's, as the ranking had it. The CSV's rounded degrees stand
    in where there is no GeoJSON (or it lacks the corner): they can miss a city right at the
    30 m limit."""
    with source.open(newline="") as file:
        reader = csv.DictReader(file)
        columns, rows = list(reader.fieldnames or []), list(reader)
    line = [r for r in rows if r["on_city_line"].lower() == "true"]
    shapes = source.with_suffix(".geojson")
    held = json.loads(shapes.read_text()) if shapes.exists() else {"features": []}
    exact = {str(f["properties"]["intersection"]): f.get("geometry") for f in held["features"]}
    where = [
        shape(at)
        if (at := exact.get(r["intersection"]))
        else Point(float(r["longitude"]), float(r["latitude"]))
        for r in line
    ]
    sites = gpd.GeoDataFrame(geometry=where, crs=CRS_WGS84).to_crs(config.crs)
    named = ranking.neighbours(sites, places, config.city)
    for n, row in enumerate(line):
        row["shared_with"] = str(named.get(n, ""))
    out = target / source.name
    for path in (out, target / shapes.name):
        if path.exists():
            raise FileExistsError(f"{path} is already there: give a new folder")
    target.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as file:
        writer = csv.DictWriter(file, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    if shapes.exists():
        said = {r["intersection"]: r["shared_with"] for r in line}
        for feature in held["features"]:
            corner = str(feature["properties"]["intersection"])
            if corner in said:
                feature["properties"]["shared_with"] = said[corner]
        (target / shapes.name).write_text(json.dumps(held, ensure_ascii=False))
    return len(line), sum(bool(r["shared_with"]) for r in line)


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--config", type=Path, required=True, help="city settings (YAML)")
    parser.add_argument("--ranking", type=Path, required=True, help="the folder of its rankings")
    parser.add_argument("--boundaries", type=Path, default=Path("data/raw/boundaries"))
    parser.add_argument("--out", type=Path, required=True, help="a new folder")
    args = parser.parse_args()
    places = args.boundaries / f"{census.names()['places']}.zip"
    if not places.exists():
        raise SystemExit(f"error: no {places}")
    config = settings.load(args.config)
    files = sorted(args.ranking.glob("intersection_ranking*.csv"))
    if not files:
        raise SystemExit(f"error: no intersection_ranking*.csv in {args.ranking}")
    for file in files:
        try:
            line, named = name(file, args.out, config, places)
        except FileExistsError as error:
            raise SystemExit(f"error: {error}") from None
        print(f"{file.name}: {named} of {line} corners on the city line have a neighbour's name")


if __name__ == "__main__":
    main()
