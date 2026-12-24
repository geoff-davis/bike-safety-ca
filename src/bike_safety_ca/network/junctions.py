"""``crash_corners.junctions`` for California: its street names and its crash columns.

The rules for finding intersections and placing crashes are all in the package.  This
module supplies California's naming rules (``names.CALIFORNIA``) and reads the merged
crash tables, translated by ``crashes.california.reported_place``.
"""

from __future__ import annotations

from functools import partial

import geopandas as gpd
import pandas as pd
from shapely.geometry.base import BaseGeometry

from bike_safety_ca.crashes.california import reported_place
from bike_safety_ca.network.names import CALIFORNIA
from crash_corners import junctions as core
from crash_corners.junctions import EDGE_REACH_M, HIGHWAY_RANK, count_at, osm_control

__all__ = [
    "EDGE_REACH_M",
    "HIGHWAY_RANK",
    "assign_crashes",
    "assign_in_area",
    "build_junctions",
    "count_at",
    "one_name_each",
    "osm_control",
    "partners",
    "road_key",
    "road_lanes",
    "street_key",
]

road_key = CALIFORNIA.road_key
street_key = CALIFORNIA.street_key
one_name_each = CALIFORNIA.one_name_each
partners = partial(core.partners, names=CALIFORNIA)
road_lanes = partial(core.road_lanes, names=CALIFORNIA)
build_junctions = partial(core.build_junctions, names=CALIFORNIA)


def _with_site(crashes: gpd.GeoDataFrame, hits: pd.DataFrame) -> pd.DataFrame:
    """The merged table's own columns for the crashes placed, with their ``site``."""
    return crashes.set_index("merged_id").loc[hits.index].assign(site=hits.site)


def assign_crashes(
    crashes: gpd.GeoDataFrame, points: gpd.GeoSeries, streets: pd.Series, check_names: bool = True
) -> pd.DataFrame:
    """The package's ``assign_crashes`` on merged crashes, by ``merged_id``."""
    place = reported_place(crashes)
    return _with_site(
        crashes, core.assign_crashes(place, points, streets, check_names, names=CALIFORNIA)
    )


def assign_in_area(
    crashes: gpd.GeoDataFrame,
    points: gpd.GeoSeries,
    streets: pd.Series,
    ways: gpd.GeoDataFrame,
    area: BaseGeometry,
    check_names: bool = True,
    max_cluster_m: float | None = None,
) -> pd.DataFrame:
    """The package's ``assign_in_area`` on merged crashes, by ``merged_id``."""
    place = reported_place(crashes)
    hits = core.assign_in_area(
        place, points, streets, ways, area, check_names, max_cluster_m, names=CALIFORNIA
    )
    return _with_site(crashes, hits)
