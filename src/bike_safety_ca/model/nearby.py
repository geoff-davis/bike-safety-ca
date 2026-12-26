"""What is near each corner: shops, services and bus stops, for the walking model.

``python -m bike_safety_ca.model.nearby --config <file> --extract <region>.osm.pbf``
reads a regional OpenStreetMap extract (as ``bike_safety_ca.network --extract`` does) and
writes ``nearby.parquet`` beside the city's built tables, one row per intersection:

* ``stops``: log(1 + bus stops within ``STOP_M``)
* ``places``: log(1 + shops and services within ``PLACE_M``)
* ``x``, ``y``: the intersection, so that a table made for other corners is refused

Police records say where walkers were hit and nothing says how many people walk there.
These two stand in for that, in part (docs/walking_model.md).  The distances, the list of
services and the use of the logarithm were fixed before the model was tested on the final
cities; changing any of them needs a new test.

OpenStreetMap data is (c) OpenStreetMap contributors under the ODbL 1.0.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from bike_safety_ca import config as settings
from bike_safety_ca.config import Config
from bike_safety_ca.network import junctions
from bike_safety_ca.network.area import chosen
from bike_safety_ca.network.streets import COLUMNS as STREET_COLUMNS
from bike_safety_ca.network.streets import path as street_path
from crash_corners.io import CRS_WGS84, read_shapes

FILE = "nearby.parquet"
STOP_M = 100.0
PLACE_M = 200.0
MARGIN_DEG = 0.02  # about 2 km around the corners, well past both distances
# The amenities counted beside every shop: places people walk to and between.
SERVICES = frozenset(
    "restaurant cafe fast_food bar pub bank pharmacy cinema theatre library post_office "
    "marketplace community_centre place_of_worship clinic doctors dentist hospital "
    "social_facility food_court ice_cream nightclub".split()
)
TERMS = ["stops", "places"]


class NearbyError(ValueError):
    """A table of what is nearby that cannot be made or used; the message says why."""


def read_extract(pbf: Path, box: tuple[float, ...]) -> tuple[gpd.GeoSeries, gpd.GeoSeries]:
    """The bus stops, and the shops and services, in ``box`` (degrees) of an extract.

    A shop drawn as a building outline counts at a point inside it.
    """
    points = gpd.read_file(
        pbf,
        layer="points",
        bbox=box,
        where="highway = 'bus_stop' OR other_tags LIKE '%\"shop\"=>%' "
        "OR other_tags LIKE '%\"amenity\"=>%'",
        columns=["highway", "other_tags"],
    )
    outlines = gpd.read_file(
        pbf,
        layer="multipolygons",
        bbox=box,
        where="shop IS NOT NULL OR amenity IS NOT NULL",
        columns=["amenity", "shop"],
    )

    def tag(key: str) -> pd.Series:
        return points.other_tags.astype("string").str.extract(rf'"{key}"=>"([^"]*)"')[0]

    drawn = outlines[outlines.amenity.isin(SERVICES) | outlines.shop.notna()].geometry
    marked = points[tag("amenity").isin(SERVICES) | tag("shop").notna()].geometry
    return (
        points[points.highway.eq("bus_stop")].geometry,
        gpd.GeoSeries(pd.concat([marked, drawn.representative_point()]), crs=CRS_WGS84),
    )


def count_within(corners: gpd.GeoSeries, things: gpd.GeoSeries, metres: float) -> np.ndarray:
    """How many ``things`` are within ``metres`` of each corner, both in metres."""
    if things.empty:
        return np.zeros(len(corners), dtype=int)
    tree = cKDTree(np.c_[things.x, things.y])
    found = tree.query_ball_point(np.c_[corners.x, corners.y], metres, return_length=True)
    return np.asarray(found, dtype=int)


def measure(corners: gpd.GeoSeries, stops: gpd.GeoSeries, places: gpd.GeoSeries) -> pd.DataFrame:
    """The table for ``corners`` (in metres), from stops and places in any coordinates."""
    assert corners.crs is not None
    near = {
        "stops": count_within(corners, stops.to_crs(corners.crs), STOP_M),
        "places": count_within(corners, places.to_crs(corners.crs), PLACE_M),
    }
    return pd.DataFrame(
        {"x": corners.x, "y": corners.y} | {name: np.log1p(n) for name, n in near.items()},
        index=corners.index,
    )


def read(path: Path, corners: gpd.GeoSeries) -> pd.DataFrame:
    """The model's columns (``TERMS``) for ``corners``, from a table ``measure`` made of them."""
    if not path.exists():
        raise NearbyError(
            f"no table of what is nearby: {path} (made by "
            "`python -m bike_safety_ca.model.nearby --config <file> --extract <region>.osm.pbf`)"
        )
    table = pd.read_parquet(path)
    here = np.c_[corners.x, corners.y]
    if not table.index.equals(corners.index) or not np.allclose(
        table[["x", "y"]], here, rtol=0, atol=0.01
    ):
        raise NearbyError(f"{path}: made for other intersections than these; make it again")
    return table[TERMS].astype(float)


def build(config: Config, processed: Path, pbf: Path, area: Path | None = None) -> pd.DataFrame:
    """The table for a built city's intersections, the ones ``model.ranking`` ranks."""
    outline = chosen(config, processed / "boundaries", area)["area"]
    ways = street_path(processed / "network", config.crs)
    for name, path in {"area outline": outline, "street table": ways, "extract": pbf}.items():
        if path is None or not path.exists():
            raise NearbyError(f"{name} not found: {path}")
    assert outline is not None
    lines = gpd.read_parquet(ways, columns=STREET_COLUMNS)
    limits = read_shapes(outline).to_crs(config.crs).union_all()
    corners = junctions.build_junctions(lines, limits, None)[0].geometry
    west, south, east, north = corners.to_crs(CRS_WGS84).total_bounds
    box = (west - MARGIN_DEG, south - MARGIN_DEG, east + MARGIN_DEG, north + MARGIN_DEG)
    stops, places = read_extract(pbf, box)
    # A city with none of either is an extract of somewhere else, not a city without shops.
    if stops.empty or places.empty:
        raise NearbyError(f"{pbf}: no bus stops, or no shops, around {config.city}")
    return measure(corners, stops, places)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="city settings (YAML)")
    parser.add_argument("--extract", type=Path, required=True, help="regional .osm.pbf file")
    parser.add_argument("--processed", type=Path, default=Path("data/processed"))
    parser.add_argument("--area", type=Path, help="your own outline of the area")
    parser.add_argument("--out", type=Path, help=f"default: {FILE} in the --processed folder")
    args = parser.parse_args()
    out = args.out or args.processed / FILE
    try:
        table = build(settings.load(args.config), args.processed, args.extract, args.area)
    except NearbyError as error:
        raise SystemExit(f"error: {error}") from None
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(out)
    print(
        f"wrote {out}: {len(table):,} intersections, {int(table.stops.gt(0).sum()):,} with a "
        f"bus stop within {STOP_M:g} m, {int(table.places.gt(0).sum()):,} with a shop or "
        f"service within {PLACE_M:g} m"
    )


if __name__ == "__main__":
    main()
