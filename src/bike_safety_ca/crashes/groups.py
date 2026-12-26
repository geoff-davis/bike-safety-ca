"""Sort injury crashes into the groups the ranking uses.

A crash is a child bike crash if any cyclist in it is at or under the
child age, an adult bike crash if a cyclist is older than that, and a
bike crash of unrecorded age if it involved a bicycle but no cyclist's age
is known.  A cyclist is anyone on a bicycle (``rides``), and a crash involved a
bicycle if the report says so or lists a party coded as a cyclist.  All three
count toward "all cyclists"; only the first counts as a child crash, so child
figures cover known ages only.  A crash with no cyclist or pedestrian is
motor-vehicle-only.  Everything else (pedestrian crashes) is
"Other" and is not used.
"""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyarrow.parquet as pq  # type: ignore[import-untyped]
import shapely
from shapely.geometry.base import BaseGeometry

from crash_corners import ADULT, CAR, CHILD, UNKNOWN_AGE
from crash_corners.io import crs_tag

OTHER = "Other"
BICYCLE = "4"  # PARTY_TYPE code
PEDESTRIAN = "2"  # PARTY_TYPE code
BICYCLE_VEHICLE = "L"  # STWD_VEHICLE_TYPE code
# How sure the location is, and the injury severity (for ``checks.sensitivity.by_severity``).
OPTIONAL = ["offset_direction_missing", "reported_offset_m", "COLLISION_SEVERITY"]
MAX_AGE = 100  # larger values are placeholders for an unknown age
COLUMNS = [
    "merged_id",
    "year",
    "injury_crash",
    "bike_involved",
    "ped_involved",
    "possible_duplicate_of",
    "INTERSECTION",
    "DISTANCE",
    "PRIMARY_RD",
    "SECONDARY_RD",
    "geometry",
]


def rides(party_type: str, vehicle: str) -> bool:
    """Whether a party was on a bicycle: coded as a cyclist, or coded as something else
    (a driver, say) with a bicycle as the vehicle.  The one rule for the groups, the
    summaries, the map and the standard table."""
    return party_type.strip() == BICYCLE or vehicle.strip() == BICYCLE_VEHICLE


def riders(parties: pd.DataFrame) -> pd.Series:
    """``rides`` for each row of a party table; by party type alone where the table has
    no vehicle types."""
    types = parties.PARTY_TYPE.astype("string").fillna("")
    vehicles = pd.Series("", index=parties.index, dtype="string")
    if "STWD_VEHICLE_TYPE" in parties:
        vehicles = parties.STWD_VEHICLE_TYPE.astype("string").fillna("")
    found = [rides(t, v) for t, v in zip(types, vehicles, strict=True)]
    return pd.Series(found, index=parties.index, dtype=bool)


def walkers(parties: pd.DataFrame) -> pd.Series:
    """Whether each party is a pedestrian."""
    return parties.PARTY_TYPE.astype("string").str.strip().eq(PEDESTRIAN).fillna(False).astype(bool)


def with_bicycle(crashes: pd.DataFrame, parties: pd.DataFrame) -> pd.Series:
    """Whether each crash involved a bicycle: its report says so, or lists a coded cyclist.
    A bicycle as some other party's vehicle is not enough: in a crash reported as having
    none, that is more often a parked bicycle or a slip."""
    coded = parties.PARTY_TYPE.astype("string").str.strip().eq(BICYCLE).fillna(False)
    listed = crashes.merged_id.isin(parties.CASE_ID[coded])
    return crashes.bike_involved.astype(bool) | listed


def group_crashes(
    crashes: gpd.GeoDataFrame,
    parties: pd.DataFrame,
    child_max_age: int = 18,
    area: BaseGeometry | None = None,
    walking: bool = False,
) -> gpd.GeoDataFrame:
    """Located injury crashes, one row each, with a ``group`` column.

    ``crashes`` is the merged crash table and ``parties`` the merged party
    table (``CASE_ID`` holding the crash's ``merged_id``).  Possible duplicate
    reports, crashes without injury and crashes without a location are dropped,
    as are crashes outside ``area`` when one is given.  With ``walking`` the
    child, adult and unknown-age groups are pedestrian crashes, by the pedestrian's age;
    a bicycle crash with no pedestrian is then "Other".
    """
    kept = crashes[crashes.possible_duplicate_of.isna() & crashes.injury_crash.astype(bool)]
    shapes = kept.geometry.to_numpy()
    kept = kept[shapely.is_geometry(shapes) & ~shapely.is_empty(shapes)].copy()
    if area is not None:
        kept = kept[kept.geometry.within(area)].copy()

    age = pd.to_numeric(parties.PARTY_AGE, errors="coerce")
    age = age.where(age.between(0, MAX_AGE))
    person = walkers(parties) if walking else riders(parties)
    child = set(parties.CASE_ID[person & age.le(child_max_age)])
    adult = set(parties.CASE_ID[person & age.gt(child_max_age)])

    bicycle = with_bicycle(kept, parties)
    kept["group"] = OTHER
    kept.loc[~bicycle & ~kept.ped_involved.astype(bool), "group"] = CAR
    about = kept.ped_involved.astype(bool) if walking else bicycle
    kept.loc[about, "group"] = UNKNOWN_AGE
    kept.loc[about & kept.merged_id.isin(adult), "group"] = ADULT
    kept.loc[about & kept.merged_id.isin(child), "group"] = CHILD
    return kept


def load(
    folder: Path,
    crs: str,
    child_max_age: int = 18,
    area: BaseGeometry | None = None,
    walking: bool = False,
) -> gpd.GeoDataFrame:
    """Read the crash tables written by ``python -m bike_safety_ca.crashes`` and group them."""
    path = folder / f"crashes_merged_{crs_tag(crs)}.parquet"
    # Tables built before these columns existed, or without centerlines, lack them.
    extra = [name for name in OPTIONAL if name in pq.read_schema(path).names]
    crashes = gpd.read_parquet(path, columns=[*COLUMNS, *extra])
    people = folder / "parties_merged.parquet"
    named = ["CASE_ID", "PARTY_TYPE", "PARTY_AGE", "STWD_VEHICLE_TYPE"]
    parties = pd.read_parquet(
        people, columns=[name for name in named if name in pq.read_schema(people).names]
    )
    return group_crashes(crashes, parties, child_max_age, area, walking)
