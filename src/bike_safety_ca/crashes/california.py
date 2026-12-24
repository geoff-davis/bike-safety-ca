"""California's importer for the standard crash table: TIMS and CCRS codes to its words.

``standard_tables`` translates the merged tables ``merge.build`` makes; nothing about a
crash is worked out here.  ``build`` does it for a folder of merged tables, and says how
the ranking's groups made from the two compare:

    python -m bike_safety_ca.crashes standard --config config/<city>.yaml --out <folder>
"""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from bike_safety_ca import CAR, CYCLISTS
from bike_safety_ca.config import Config
from bike_safety_ca.crashes import groups, standard
from bike_safety_ca.io import crs_tag
from bike_safety_ca.report import codes

# COLLISION_SEVERITY.
SEVERITY = {
    "1": standard.FATAL,
    "2": standard.SERIOUS,
    "3": standard.MINOR,
    "4": standard.POSSIBLE,
}
# TYPE_OF_COLLISION, LIGHTING and MOVE_PRE_ACC: the codes run in the words' order.
CRASH_TYPE = dict(zip("ABCDEFGH", standard.CRASH_TYPES, strict=True))
LIGHT = dict(zip("ABCDE", standard.LIGHT, strict=True))
MOVEMENT = dict(zip("ABCDEFGHIJKLMNOPQR", standard.MOVEMENTS, strict=True))
# PARTY_TYPE; the vehicle type (STWD_VEHICLE_TYPE) settles the rest.
DRIVER, PEDESTRIAN, PARKED, CYCLIST = "1", "2", "3", "4"
# A report within this many feet of the cross street is at the intersection
# (``network.junctions.assign_crashes``).
AT_CORNER_FT = 50


def _code(table: pd.DataFrame, column: str) -> pd.Series:
    """A column of codes without padding; all missing when the table lacks the column."""
    if column not in table:
        return pd.Series(pd.NA, index=table.index, dtype="string")
    return table[column].astype("string").str.strip()


def _words(table: pd.DataFrame, column: str) -> pd.Series:
    text = _code(table, column)
    return text.mask(text.eq(""))


def _numbers(table: pd.DataFrame, column: str) -> pd.Series:
    if column not in table:
        return pd.Series(pd.NA, index=table.index, dtype="Float64")
    return pd.to_numeric(table[column], errors="coerce").astype("Float64")


def _kinds(parties: pd.DataFrame) -> pd.Series:
    """Each party's kind, as ``report.movement.party_kind`` has it."""
    party, vehicle = _code(parties, "PARTY_TYPE"), _code(parties, "STWD_VEHICLE_TYPE")
    kind = vehicle.map(codes.VEHICLES).astype("string")
    kind = kind.mask(kind.isna() & party.eq(DRIVER).fillna(False), standard.CAR_OR_TRUCK)
    kind = kind.fillna(standard.OTHER_KIND)
    walking = party.eq(PEDESTRIAN).fillna(False) | vehicle.eq("N").fillna(False)
    riding = party.eq(CYCLIST).fillna(False) | vehicle.eq("L").fillna(False)
    return kind.mask(walking, standard.PEDESTRIAN).mask(riding, standard.BICYCLE)


def standard_tables(
    crashes: gpd.GeoDataFrame, parties: pd.DataFrame
) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """The merged crash and party tables in the standard layout."""
    date = pd.to_datetime(crashes.collision_date)
    hurt = crashes.injury_crash.astype(bool)
    severity = _code(crashes, "COLLISION_SEVERITY").map(SEVERITY).astype("string")
    feet = _numbers(crashes, "DISTANCE")
    unplaced = _code(crashes, "offset_direction_missing").str.lower().eq("true").fillna(False)
    table = pd.DataFrame(
        {
            "crash_id": crashes.merged_id,
            "year": crashes.year,
            "date": date,
            "month": date.dt.month,
            "hour": crashes.collision_hour,
            # Someone was hurt and the degree is not known: "injury", not "none".
            "severity": severity.fillna(standard.INJURY).where(hurt, standard.NONE),
            "bicycle": crashes.bike_involved,
            "pedestrian": crashes.ped_involved,
            "duplicate_of": crashes.possible_duplicate_of,
            "at_intersection": _code(crashes, "INTERSECTION").eq("Y").fillna(False)
            | feet.between(0, AT_CORNER_FT).fillna(False),
            "street": _words(crashes, "PRIMARY_RD"),
            "cross_street": _words(crashes, "SECONDARY_RD"),
            "off_point_m": _numbers(crashes, "reported_offset_m").where(unplaced),
            "crash_type": _code(crashes, "TYPE_OF_COLLISION").map(CRASH_TYPE),
            "light": _code(crashes, "LIGHTING").map(LIGHT),
            "cause": _code(crashes, "PCF_VIOL_CATEGORY").map(codes.CAUSES),
            "municipality": _words(crashes, "CITY"),
            "source": _words(crashes, "source"),
        },
        index=crashes.index,
    ).astype(standard.CRASH_COLUMNS)
    age = _numbers(parties, "PARTY_AGE")
    # Ages are whole years.  Were one not, it is rounded up: 18.4 is over 18 to the ranking.
    age = np.ceil(age.where(age.between(0, groups.MAX_AGE).fillna(False)))
    # A few people on a bicycle are not coded as cyclists.  The map draws them as bicycles
    # (``report.movement.party_kind``), but the ranking takes ages from coded cyclists alone
    # (``crashes.groups``), so their ages are left out here to keep its groups the same.
    kind = _kinds(parties)
    age = age.mask(
        kind.eq(standard.BICYCLE) & ~_code(parties, "PARTY_TYPE").eq(CYCLIST).fillna(False)
    )
    fault = _code(parties, "AT_FAULT").map({"Y": True, "N": False})
    parked = _code(parties, "PARTY_TYPE").eq(PARKED).fillna(False)
    people = pd.DataFrame(
        {
            "crash_id": parties.CASE_ID,
            "party": _words(parties, "PARTY_NUMBER"),
            "kind": kind,
            "age_min": age,
            "age_max": age,
            "movement": _code(parties, "MOVE_PRE_ACC")
            .map(MOVEMENT)
            .astype("string")
            .mask(parked, "parked"),
            "heading": _code(parties, "DIR_OF_TRAVEL").map(codes.BEARINGS),
            "at_fault": fault,
        },
        index=parties.index,
    ).astype(standard.PARTY_COLUMNS)
    points = gpd.GeoDataFrame(table, geometry=crashes.geometry, crs=crashes.crs)
    return points.reset_index(drop=True), people.reset_index(drop=True)


def build(folder: Path, config: Config) -> dict[str, int]:
    """Write the standard tables beside the merged ones in ``folder``.

    Returns the crashes, and those whose group for the ranking differs between the two
    pairs of tables (``differ``; 0 when nothing the ranking counts is lost).
    """
    merged = gpd.read_parquet(folder / f"crashes_merged_{crs_tag(config.crs)}.parquet")
    parties = pd.read_parquet(folder / "parties_merged.parquet")
    crashes, people = standard_tables(merged, parties)
    standard.write(crashes, people, folder, config.crs)
    now = groups.group_crashes(merged, parties, config.child_max_age).set_index("merged_id").group
    now = now[now.isin([*CYCLISTS, CAR])]
    crashes, people = standard.read(folder, config.crs)
    then = standard.groups(crashes, people, config.child_max_age)
    both = pd.concat(
        [now.rename("merged").astype("string"), then.rename("standard").astype("string")], axis=1
    )
    differ = both.merged.fillna("").ne(both.standard.fillna(""))
    return {"crashes": len(crashes), "counted": len(both), "differ": int(differ.sum())}
