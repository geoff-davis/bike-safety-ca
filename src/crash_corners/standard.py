"""The standard crash table: one layout for crash records, wherever they come from.

Each place's importer translates its own codes to these two tables, so that code
reading them need not know which state or country the records are from.  This module
knows nothing of any one place.

``crashes_standard`` has one row per crash report, with a point (empty when the report
could not be placed) and the columns of ``CRASH_COLUMNS``.  ``parties_standard`` has one
row per person or vehicle in a crash, with the columns of ``PARTY_COLUMNS``; a place that
records only one code for the whole crash has no parties and writes the table empty.

A table always has every column of these; ``CRASH_OPTIONAL`` lists the few a place may add.
Those in ``CRASH_NEEDED`` and ``PARTY_NEEDED`` are filled
in every row; the rest are missing where the record does not say, never guessed.  Columns
with a fixed set of values (``CRASH_VALUES``, ``PARTY_VALUES``) hold those words alone.
``check`` holds a pair of tables to this.
"""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

from crash_corners import ADULT, CAR, CHILD, UNKNOWN_AGE
from crash_corners.io import crs_tag, write_dual, write_table

CRASHES, PARTIES = "crashes_standard", "parties_standard"

# The worst injury in the crash, most serious first.  ``injury`` is for records that say
# only that someone was hurt; ``none`` is property damage alone.
FATAL, SERIOUS, MINOR, POSSIBLE, INJURY, NONE = SEVERITIES = (
    "fatal",
    "serious",
    "minor",
    "possible",
    "injury",
    "none",
)
BICYCLE, PEDESTRIAN, CAR_OR_TRUCK, MOTORCYCLE, OTHER_KIND = KINDS = (
    "bicycle",
    "pedestrian",
    "car or truck",
    "motorcycle",
    "bus or other",
)
CRASH_TYPES = (
    "head-on",
    "sideswipe",
    "rear end",
    "broadside",
    "hit object",
    "overturned",
    "vehicle and pedestrian",
    "other",
)
LIGHT = ("daylight", "dusk or dawn", "dark, lit", "dark, unlit", "dark, lights out")
# What a party was doing just before the crash.
MOVEMENTS = (
    "stopped",
    "straight",
    "ran off road",
    "right turn",
    "left turn",
    "U-turn",
    "backing",
    "slowing",
    "passing",
    "changing lanes",
    "parking",
    "entering traffic",
    "unsafe turn",
    "crossed into opposing lane",
    "parked",
    "merging",
    "wrong way",
    "other",
)

# Column to pandas type.
CRASH_COLUMNS = {
    "crash_id": "string",
    "year": "Int64",  # missing only for a report with no date at all
    "date": "datetime64[ns]",  # missing where the record gives no exact day
    "month": "Int64",
    "hour": "Int64",  # 0 to 23
    "severity": "string",
    "bicycle": "boolean",  # a bicycle was involved
    "pedestrian": "boolean",
    "duplicate_of": "string",  # the ``crash_id`` kept, when this is a second report of it
    "at_intersection": "boolean",  # the report says so; not worked out from the point
    "street": "string",  # as reported, in the place's own spelling
    "cross_street": "string",
    # The crash happened this far from its point, in a direction the report leaves out.
    "off_point_m": "Float64",
    "crash_type": "string",
    "light": "string",
    "cause": "string",  # in the place's own words
    "municipality": "string",
    "source": "string",
}
# Columns a place's table may add, all text in the place's own words; most tables lack them.
CRASH_OPTIONAL = {
    "type_label": "string",  # the kind of crash, where the place has its own list of kinds
    "spot": "string",  # the part of the road, such as a crossing or a cycle path
    "control": "string",  # what controlled the traffic there
    # The compass word that places the crash from its cross street, as in "50 feet east of
    # 5th Street": N, S, E or W.  It is said of the crash's own street.
    "placed_toward": "string",
}
PARTY_COLUMNS = {
    "crash_id": "string",
    "party": "string",  # the party's number in its crash
    "kind": "string",
    # An exact age is given twice; a record of age bands gives the band's two ends.
    "age_min": "Int64",
    "age_max": "Int64",
    "movement": "string",
    "heading": "Float64",  # degrees clockwise from north, as reported
    "at_fault": "boolean",
}
# A column a place's party table may add.
PARTY_OPTIONAL = {
    "street": "string",  # the street the report says this party was on, in the place's own spelling
}
CRASH_NEEDED = ("crash_id", "severity", "bicycle", "pedestrian")
PARTY_NEEDED = ("crash_id", "kind")
CRASH_VALUES = {"severity": SEVERITIES, "crash_type": CRASH_TYPES, "light": LIGHT}
PARTY_VALUES = {"kind": KINDS, "movement": MOVEMENTS}
RANGES = {"month": (1, 12), "hour": (0, 23)}


def _problems(
    table: pd.DataFrame,
    columns: dict[str, str],
    needed: tuple[str, ...],
    values: dict[str, tuple[str, ...]],
) -> list[str]:
    absent = [c for c in columns if c not in table.columns]
    if absent:
        return [f"no column {', '.join(absent)}"]
    found = [
        f"{column} is {table[column].dtype}, not {kind}"
        for column, kind in columns.items()
        if str(table[column].dtype) != kind
    ]
    found += [
        f"{column} is missing in {int(table[column].isna().sum())} rows"
        for column in needed
        if table[column].isna().any()
    ]
    for column, allowed in values.items():
        given = table[column].dropna()
        strange = sorted(set(given[~given.isin(allowed)].astype(str)))
        if strange:
            found.append(f"{column} has {', '.join(map(repr, strange[:5]))}")
    return found


def check(crashes: gpd.GeoDataFrame, parties: pd.DataFrame) -> None:
    """Raise ``ValueError``, naming every problem, unless the tables are as described."""
    added = {name: kind for name, kind in CRASH_OPTIONAL.items() if name in crashes}
    found = _problems(crashes, CRASH_COLUMNS | added, CRASH_NEEDED, CRASH_VALUES)
    if not found:
        for column, (low, high) in RANGES.items():
            wrong = ~crashes[column].dropna().between(low, high)
            if wrong.any():
                found.append(f"{column} is outside {low} to {high} in {int(wrong.sum())} rows")
        ids = crashes.crash_id
        if ids.duplicated().any():
            found.append(f"crash_id is repeated in {int(ids.duplicated().sum())} rows")
        kept = set(ids[crashes.duplicate_of.isna()])
        astray = ~crashes.duplicate_of.dropna().isin(kept)
        if astray.any():
            found.append(f"duplicate_of names no kept crash in {int(astray.sum())} rows")
    if crashes.crs is None:
        found.append("the points have no coordinate system")
    added = {name: kind for name, kind in PARTY_OPTIONAL.items() if name in parties}
    of_parties = _problems(parties, PARTY_COLUMNS | added, PARTY_NEEDED, PARTY_VALUES)
    if not of_parties:
        turned = ~parties.heading.dropna().between(0, 360, inclusive="left")
        if turned.any():
            of_parties.append(f"heading is outside 0 to 360 in {int(turned.sum())} rows")
        one_end = parties.age_min.isna() != parties.age_max.isna()
        if one_end.any() or (parties.age_min > parties.age_max).any():
            of_parties.append("age_min and age_max do not make a range")
    problems = [f"crashes: {p}" for p in found] + [f"parties: {p}" for p in of_parties]
    if problems:
        raise ValueError("not a standard crash table: " + "; ".join(problems))


def write(crashes: gpd.GeoDataFrame, parties: pd.DataFrame, out: Path, crs: str) -> None:
    """Check the two tables and write them to ``out``, the crashes in degrees and in ``crs``."""
    check(crashes, parties)
    write_dual(crashes, out, CRASHES, crs)
    write_table(parties, out, PARTIES)


def read(folder: Path, crs: str) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """The tables ``write`` put in ``folder``, with the crashes in ``crs``."""
    crashes = gpd.read_parquet(folder / f"{CRASHES}_{crs_tag(crs)}.parquet")
    return crashes, pd.read_parquet(folder / f"{PARTIES}.parquet")


def groups(crashes: gpd.GeoDataFrame, parties: pd.DataFrame, child_max_age: int = 18) -> pd.Series:
    """The ranking's group for each crash it counts, by ``crash_id``.

    Second reports, crashes without injury and crashes
    without a point are left out; a bike crash is a child's when any cyclist is known to
    be ``child_max_age`` or under, an adult's when one is known to be older; and a crash
    with neither a cyclist nor a pedestrian is motor vehicles only.  Pedestrian crashes
    with no cyclist are left out.
    """
    shapes = crashes.geometry.to_numpy()
    placed = shapely.is_geometry(shapes) & ~shapely.is_empty(shapes)
    counted = crashes[placed & crashes.duplicate_of.isna() & crashes.severity.ne(NONE)]
    riders = parties[parties.kind.eq(BICYCLE)]
    child = set(riders.crash_id[riders.age_max.le(child_max_age).fillna(False)])
    adult = set(riders.crash_id[riders.age_min.gt(child_max_age).fillna(False)])
    bicycle = counted.bicycle.astype(bool)
    group = pd.Series(pd.NA, index=counted.index, dtype="string")
    group[~bicycle & ~counted.pedestrian.astype(bool)] = CAR
    group[bicycle] = UNKNOWN_AGE
    group[bicycle & counted.crash_id.isin(adult)] = ADULT
    group[bicycle & counted.crash_id.isin(child)] = CHILD
    return pd.Series(group.to_numpy(), index=counted.crash_id, name="group").dropna()
