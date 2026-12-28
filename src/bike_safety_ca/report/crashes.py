"""The bike crashes the summaries and the map are drawn from."""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyarrow.parquet as pq  # type: ignore[import-untyped]
from shapely.geometry.base import BaseGeometry

from bike_safety_ca.config import Config
from bike_safety_ca.crashes import groups
from bike_safety_ca.report.codes import CAUSES, OTHER_CAUSE
from crash_corners import CYCLISTS, standard
from crash_corners.io import crs_tag

DETAIL = [
    "merged_id",
    "CASE_ID",
    "ccrs_collision_id",
    "collision_date",
    "collision_hour",
    "CITY",
    "PCF_VIOL_CATEGORY",
    "TYPE_OF_COLLISION",
]
# Read when present: tables built before they were kept lack them.  ``source`` (tims or
# ccrs) places the latest months that only CCRS has yet (``movement.timeline``).
OPTIONAL_DETAIL = ["LIGHTING", "source", "PED_ACTION"]


# What the map needs of a crash beyond the standard table's columns: the ranking's group, and
# whether it was in school-commute hours, is in the city, or lies outside the area shown and
# is there for its intersection's sake.
MAP_COLUMNS = ["group", "commute", "in_city", "at_edge"]
# A column the map reads when its crashes have it (``movement.crash_rows``): the record puts
# the crash's pedestrian off the road, so the diagram draws them at the street's edge.
OFF_ROAD = "walker_off_road"
NOT_IN_ROAD = "F"  # SWITRS PED_ACTION, "not in the road" in ``walking.ACTION``

Day = tuple[int, int]


def school_commute(
    date: pd.Series, hour: pd.Series, summer_break: tuple[Day, Day] = ((6, 8), (8, 14))
) -> pd.Series:
    """Weekdays outside the summer break, 7-8 am or 2-4 pm: a rough school-commute flag.

    ``summer_break`` is its first and last day as (month, day), from the
    config; other holidays are not known and count as school days.
    """
    when = date.dt.month * 100 + date.dt.day
    (m0, d0), (m1, d1) = summer_break
    summer = when.between(m0 * 100 + d0, m1 * 100 + d1)
    return date.dt.day_of_week.lt(5) & ~summer & (hour.between(7, 8) | hour.between(14, 16))


def describe(crashes: gpd.GeoDataFrame, detail: pd.DataFrame, config: Config) -> gpd.GeoDataFrame:
    """Add date, hour, cause, commute and in-city columns to grouped crashes."""
    out = crashes.join(detail.drop_duplicates("merged_id").set_index("merged_id"), on="merged_id")
    out["date"] = pd.to_datetime(out.collision_date)
    out["hour"] = pd.to_numeric(out.collision_hour, errors="coerce").astype(float)
    out["cause"] = (
        out.PCF_VIOL_CATEGORY.astype("string").str.strip().map(CAUSES).fillna(OTHER_CAUSE)
    )
    out["commute"] = school_commute(out.date, out.hour, config.summer_break)
    out["in_city"] = out.CITY.astype("string").str.upper().eq(config.city.upper()).fillna(False)
    return out


def load(
    folder: Path, config: Config, area: BaseGeometry | None, walking: bool = False
) -> gpd.GeoDataFrame:
    """Located injury crashes in ``area`` with their group and the columns above."""
    crashes = groups.load(folder, config.crs, config.child_max_age, area, walking)
    crashes = crashes[crashes.year.ge(config.first_year)]
    path = folder / f"crashes_merged_{crs_tag(config.crs)}.parquet"
    extra = [name for name in OPTIONAL_DETAIL if name in pq.read_schema(path).names]
    detail = pd.read_parquet(path, columns=[*DETAIL, *extra])
    return describe(crashes, detail, config)


def off_road(crashes: pd.DataFrame) -> pd.Series | None:
    """For each crash, whether its record puts the pedestrian off the road (``OFF_ROAD``).

    ``None`` for a table built before the pedestrian's action was kept: nothing is then
    known of any pedestrian's place, and the map draws them as it did.
    """
    if "PED_ACTION" not in crashes:
        return None
    return (
        crashes.PED_ACTION.astype("string").str.strip().eq(NOT_IN_ROAD).fillna(False).astype(bool)
    )


def cyclists(crashes: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    return crashes[crashes.group.isin(CYCLISTS)]


def from_standard(
    crashes: gpd.GeoDataFrame,
    parties: pd.DataFrame,
    child_max_age: int,
    city: BaseGeometry | None = None,
) -> gpd.GeoDataFrame:
    """A place's standard crash table with the map's own columns (``MAP_COLUMNS``).

    For a place whose importer writes the standard tables and nothing else.  Kept are the
    crashes the ranking counts (``standard.groups``): someone hurt, with a point, no second
    report.  A crash with no year is left out too, since the map shows crashes by year; compare
    the lengths to say how many.  ``city``, in the crashes' coordinates, marks those in it (all, if not given);
    no crash is marked as in school-commute hours, which such a table does not say.
    """
    group = standard.groups(crashes, parties, child_max_age)
    kept = crashes[crashes.crash_id.isin(group.index) & crashes.year.notna()]
    return kept.assign(
        group=kept.crash_id.map(group),
        commute=False,
        in_city=True if city is None else kept.geometry.intersects(city),
        at_edge=False,
    ).reset_index(drop=True)
