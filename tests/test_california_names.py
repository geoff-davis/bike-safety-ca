"""California's street names and crash columns, as the shared package is given them."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point

from bike_safety_ca.network import junctions
from bike_safety_ca.network.names import CALIFORNIA
from crash_corners.names import ENGLISH

# Made-up spellings and the keys the code gave before the rules were shared
# (77f9471): ``road_key``, ``street_key`` and ``corridor``.
KEYS = {
    "N MAPLE AVE": ("MAPLE", "MAPLE AVENUE", "Maple"),
    "ST. A ST": ("SAINT A", "SAINT A STREET", "Saint A"),
    "MAPLE BL": ("MAPLE", "MAPLE BOULEVARD", "Maple"),
    "MAPLE EXPR": ("MAPLE", "MAPLE EXPRESSWAY", "Maple"),
    "MAPLE EX": ("MAPLE", "MAPLE EXPRESSWAY", "Maple Ex"),
    "EL CAMINO REAL": ("RT 82", "RT 82", "El Camino Real"),
    "El Camino Real": ("RT 82", "RT 82", "El Camino Real"),
    "ECR": ("ECR", "ECR", "El Camino Real"),
    "SR-82": ("RT 82", "RT 82", "El Camino Real"),
    "RT 82 S/B": ("RT 82", "RT 82", "El Camino Real"),
    "US 101 SOUTHBOUND": ("RT 101", "RT 101", "Us 101 Southbound"),
    "I-280": ("RT 280", "RT 280", "I 280"),
    "HWY 9": ("RT 9", "RT 9", "Hwy 9"),
    "STATE ROUTE 85": ("RT 85", "RT 85", "State Route 85"),
    "INTERSTATE 5": ("RT 5", "RT 5", "Interstate 5"),
    "O'HARA DR N": ("O HARA", "O HARA DRIVE", "O Hara Dr N"),
    "CAÑADA ST": ("CA ADA", "CA ADA STREET", "Ca Ada"),
    "COURT ST": ("COURT", "COURT STREET", "Court"),
    "N 1ST ST": ("1ST", "1ST STREET", "1st"),
    "1ST AVE": ("1ST", "1ST AVENUE", "1st"),
    "MAPLE & OAK": ("MAPLE AND OAK", "MAPLE AND OAK", "Maple Oak"),
    "W. B ST": ("B", "B STREET", "B"),
    "ST MAPLE LN": ("SAINT MAPLE", "SAINT MAPLE LANE", "Saint Maple Lane"),
    "MAPLE (RAMP)": ("MAPLE", "MAPLE", "Maple Ramp"),
    "NORTH CIR": ("NORTH", "NORTH CIRCLE", "North Circle"),
    "N/B": ("", "", "B"),
    "ST": ("", "", "St"),
    "": ("", "", ""),
}


def test_the_rules_give_the_keys_they_gave_before_they_were_shared() -> None:
    for name, keys in KEYS.items():
        got = CALIFORNIA.road_key(name), CALIFORNIA.street_key(name), CALIFORNIA.corridor(name)
        assert got == keys, name


def test_only_california_s_rules_know_its_highways() -> None:
    assert CALIFORNIA.street_key("El Camino Real") == CALIFORNIA.street_key("RT 82")
    assert ENGLISH.street_key("El Camino Real") == "EL CAMINO REAL"


def test_merged_crashes_are_placed_by_their_own_columns() -> None:
    points = gpd.GeoSeries([Point(0, 0), Point(60, 0)], index=[1, 2], crs="EPSG:26910")
    streets = pd.Series({1: {"MAPLE STREET", "OAK STREET"}, 2: {"RT 82", "OAK STREET"}})
    crashes = gpd.GeoDataFrame(
        {
            "merged_id": ["coded", "feet", "far", "close", "unplaced"],
            "PRIMARY_RD": ["EL CAMINO REAL"] * 4 + ["MAPLE ST"],
            "SECONDARY_RD": ["OAK ST"] * 5,
            "INTERSECTION": [" Y ", "N", "N", "N", "Y"],
            "DISTANCE": [0, 50, 51, 900, 400],
            "offset_direction_missing": [False, False, False, False, True],
            "reported_offset_m": [None, None, None, None, 121.9],
        },
        geometry=[Point(x, 0) for x in (0, 5, -36, 58, 0)],
        crs="EPSG:26910",
    )
    hits = junctions.assign_crashes(crashes, points, streets)
    # The name match reaches 100 m; a crash neither coded nor near is at no corner, nor is
    # one put at the corner though it happened 121.9 m along the street.
    assert hits.site.to_dict() == {"coded": 2, "feet": 2, "close": 2}
    assert list(hits.columns) == [*crashes.columns.drop("merged_id"), "site"]


@pytest.mark.parametrize("flag", [True, 1, 1.0, "True"])
@pytest.mark.parametrize("kind", ["float64", "Float64"])
def test_a_crash_put_at_a_corner_is_judged_by_its_distance(flag: object, kind: str) -> None:
    points = gpd.GeoSeries([Point(0, 0)], index=[1], crs="EPSG:26910")
    crashes = gpd.GeoDataFrame(
        {
            "merged_id": ["far", "close", "no distance"],
            "PRIMARY_RD": ["MAPLE ST"] * 3,
            "SECONDARY_RD": ["OAK ST"] * 3,
            "INTERSECTION": ["Y"] * 3,
            "DISTANCE": [0, 0, 0],
            "offset_direction_missing": [flag] * 3,
            "reported_offset_m": pd.Series([80.0, 20.0, None], dtype=kind),
        },
        geometry=[Point(0, 0)] * 3,
        crs="EPSG:26910",
    )
    streets = pd.Series({1: {"MAPLE STREET", "OAK STREET"}})
    ways = gpd.GeoDataFrame({"osm_id": []}, geometry=[], crs="EPSG:26910")
    # With no distance there is nothing to rule the corner out, whatever type the column has.
    kept = {"close": 1, "no distance": 1}
    assert junctions.assign_crashes(crashes, points, streets).site.to_dict() == kept
    area = Point(0, 0).buffer(50)
    assert junctions.assign_in_area(crashes, points, streets, ways, area).site.to_dict() == kept
