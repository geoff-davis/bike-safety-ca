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

from bike_safety_ca.config import Config
from bike_safety_ca.crashes import groups
from bike_safety_ca.report import codes
from crash_corners import CAR, CYCLISTS, standard
from crash_corners.io import crs_tag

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
DRIVER, PEDESTRIAN, PARKED = "1", "2", "3"
# A report within this many feet of the cross street is at the intersection
# (``reported_place``).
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
    """Each party's kind: its vehicle's, a driver with none stated in a car, and a cyclist
    or pedestrian whatever the vehicle says."""
    party, vehicle = _code(parties, "PARTY_TYPE"), _code(parties, "STWD_VEHICLE_TYPE")
    kind = vehicle.map(codes.VEHICLES).astype("string")
    kind = kind.mask(kind.isna() & party.eq(DRIVER).fillna(False), standard.CAR_OR_TRUCK)
    kind = kind.fillna(standard.OTHER_KIND)
    walking = party.eq(PEDESTRIAN).fillna(False) | vehicle.eq("N").fillna(False)
    return kind.mask(walking, standard.PEDESTRIAN).mask(groups.riders(parties), standard.BICYCLE)


def reported_place(crashes: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """The standard table's columns that say where a crash was, with its points.

    Placing crashes at intersections (``network.junctions``) needs these alone.
    """
    feet = _numbers(crashes, "DISTANCE")
    # A flag, stored as true/false, as 1/0 or as text.
    flag = _code(crashes, "offset_direction_missing").str.lower()
    unplaced = flag.isin(["true", "1", "1.0"])
    return gpd.GeoDataFrame(
        {
            "crash_id": crashes.merged_id,
            "at_intersection": _code(crashes, "INTERSECTION").eq("Y").fillna(False)
            | feet.between(0, AT_CORNER_FT).fillna(False),
            "street": _words(crashes, "PRIMARY_RD"),
            "cross_street": _words(crashes, "SECONDARY_RD"),
            "off_point_m": _numbers(crashes, "reported_offset_m").where(unplaced),
        },
        geometry=crashes.geometry,
    )


def party_table(parties: pd.DataFrame) -> pd.DataFrame:
    """The merged party table in the standard layout, row for row."""
    age = _numbers(parties, "PARTY_AGE")
    # Ages are whole years.  Were one not, it is rounded up: 18.4 is over 18 to the ranking.
    age = np.ceil(age.where(age.between(0, groups.MAX_AGE).fillna(False)))
    fault = _code(parties, "AT_FAULT").map({"Y": True, "N": False})
    parked = _code(parties, "PARTY_TYPE").eq(PARKED).fillna(False)
    # The officer's street for the party: in tables merged since the merge step carried it.
    street = {"street": _words(parties, "PARTY_STREET")} if "PARTY_STREET" in parties else {}
    return pd.DataFrame(
        {
            "crash_id": parties.CASE_ID,
            "party": _words(parties, "PARTY_NUMBER"),
            "kind": _kinds(parties),
            "age_min": age,
            "age_max": age,
            "movement": _code(parties, "MOVE_PRE_ACC")
            .map(MOVEMENT)
            .astype("string")
            .mask(parked, "parked"),
            "heading": _code(parties, "DIR_OF_TRAVEL").map(codes.BEARINGS),
            "at_fault": fault,
            **street,
        },
        index=parties.index,
    ).astype(standard.PARTY_COLUMNS | {name: standard.PARTY_OPTIONAL[name] for name in street})


def standard_tables(
    crashes: gpd.GeoDataFrame, parties: pd.DataFrame
) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """The merged crash and party tables in the standard layout."""
    date = pd.to_datetime(crashes.collision_date)
    hurt = crashes.injury_crash.astype(bool)
    severity = _code(crashes, "COLLISION_SEVERITY").map(SEVERITY).astype("string")
    place = reported_place(crashes)
    table = pd.DataFrame(
        {
            "crash_id": crashes.merged_id,
            "year": crashes.year,
            "date": date,
            "month": date.dt.month,
            "hour": crashes.collision_hour,
            # Someone was hurt and the degree is not known: "injury", not "none".
            "severity": severity.fillna(standard.INJURY).where(hurt, standard.NONE),
            "bicycle": groups.with_bicycle(crashes, parties),
            "pedestrian": crashes.ped_involved,
            "duplicate_of": crashes.possible_duplicate_of,
            **{c: place[c] for c in ("at_intersection", "street", "cross_street", "off_point_m")},
            "crash_type": _code(crashes, "TYPE_OF_COLLISION").map(CRASH_TYPE),
            "light": _code(crashes, "LIGHTING").map(LIGHT),
            "cause": _code(crashes, "PCF_VIOL_CATEGORY").map(codes.CAUSES),
            "municipality": _words(crashes, "CITY"),
            "source": _words(crashes, "source"),
            "placed_toward": _words(crashes, "DIRECTION").where(
                _code(crashes, "DIRECTION").isin(list(codes.BEARINGS))
            ),
        },
        index=crashes.index,
    ).astype(standard.CRASH_COLUMNS | {"placed_toward": "string"})
    people = party_table(parties)
    points = gpd.GeoDataFrame(table, geometry=crashes.geometry, crs=crashes.crs)
    return points.reset_index(drop=True), people.reset_index(drop=True)


def map_tables(
    crashes: gpd.GeoDataFrame, parties: pd.DataFrame
) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """The standard tables the crash map is drawn from, for crashes ``report.crashes.load`` read.

    The crashes keep that table's rows and order, and gain the map's own columns
    (``report.crashes.MAP_COLUMNS``) from it.
    """
    points, people = standard_tables(crashes, parties)
    edge = crashes["at_edge"] if "at_edge" in crashes else pd.Series(False, index=crashes.index)
    own = {
        "group": crashes.group,
        "commute": crashes.commute,
        "in_city": crashes.in_city,
        "at_edge": edge,
    }
    points = points.assign(
        **{
            name: value.to_numpy() if name == "group" else value.fillna(False).to_numpy(bool)
            for name, value in own.items()
        }
    )
    return points, people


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
