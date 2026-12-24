"""The crash map's functions for tests whose made-up records are in California's merged layout.

Each takes the crashes ``report.crashes.describe`` gives and a merged party table, puts them
in the standard layout as the report step does (``california.map_tables``) and calls
``report.movement``.  Columns such a test leaves out are filled with what every crash the
report step loads has: someone hurt, and no other report of it.
"""

from __future__ import annotations

from typing import Any

import geopandas as gpd
import pandas as pd

from bike_safety_ca.crashes import california
from bike_safety_ca.report import movement
from crash_corners import CYCLISTS


def tables(
    crashes: gpd.GeoDataFrame, parties: pd.DataFrame
) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    usual: dict[str, Any] = {
        "injury_crash": True,
        "possible_duplicate_of": None,
        "bike_involved": crashes.group.isin(CYCLISTS),
        "ped_involved": False,
    }
    whole = crashes.assign(**{k: v for k, v in usual.items() if k not in crashes})
    return california.map_tables(whole, parties)


def crash_rows(
    crashes: gpd.GeoDataFrame, parties: pd.DataFrame, *args: Any, **kwargs: Any
) -> list[dict[str, Any]]:
    return movement.crash_rows(*tables(crashes, parties), *args, **kwargs)


def build(crashes: gpd.GeoDataFrame, parties: pd.DataFrame, *args: Any, **kwargs: Any) -> Any:
    return movement.build(*tables(crashes, parties), *args, **kwargs)


def place(crashes: gpd.GeoDataFrame, *args: Any) -> tuple[pd.Series, list[dict[str, Any]]]:
    nobody = pd.DataFrame(columns=["CASE_ID", "PARTY_TYPE", "PARTY_NUMBER"], dtype="string")
    return movement.place(tables(crashes, nobody)[0], *args)


def party_entry(party: pd.Series, *args: Any) -> dict[str, Any]:
    row = pd.DataFrame([party]).assign(CASE_ID="a", PARTY_NUMBER="1")
    return movement.party_entry(california.party_table(row).iloc[0], *args)
