from __future__ import annotations

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point, box

from bike_safety_ca.crashes.groups import OTHER, group_crashes
from crash_corners import ADULT, CAR, CHILD, UNKNOWN_AGE


def _crashes() -> gpd.GeoDataFrame:
    rows = [
        # id, injury, bike, ped, duplicate of, point
        ("child", True, True, False, None, Point(0, 0)),
        ("adult", True, True, False, None, Point(1, 0)),
        ("both", True, True, False, None, Point(2, 0)),
        ("unknown-age", True, True, False, None, Point(3, 0)),
        ("cars", True, False, False, None, Point(4, 0)),
        ("walker", True, False, True, None, Point(5, 0)),
        ("no-injury", False, False, False, None, Point(6, 0)),
        ("duplicate", True, False, False, "cars", Point(7, 0)),
        ("unlocated", True, False, False, None, None),
        ("empty", True, False, False, None, Point()),
        ("far", True, False, False, None, Point(500, 0)),
    ]
    return gpd.GeoDataFrame(
        {
            "merged_id": [r[0] for r in rows],
            "injury_crash": [r[1] for r in rows],
            "bike_involved": [r[2] for r in rows],
            "ped_involved": [r[3] for r in rows],
            "possible_duplicate_of": [r[4] for r in rows],
        },
        geometry=gpd.GeoSeries([r[5] for r in rows]),  # type: ignore[arg-type]
        crs=26910,
    )


PARTIES = pd.DataFrame(
    [
        ("child", "4", "12"),
        ("child", "1", "40"),
        ("adult", " 4 ", "19"),
        ("both", "4", "18"),
        ("both", "4", "50"),
        ("unknown-age", "4", "998"),
        ("cars", "1", "16"),
        ("walker", "2", "9"),
    ],
    columns=["CASE_ID", "PARTY_TYPE", "PARTY_AGE"],
)


def test_groups_follow_the_youngest_cyclist() -> None:
    out = group_crashes(_crashes(), PARTIES, area=box(-10, -10, 10, 10))
    assert out.set_index("merged_id").group.to_dict() == {
        "child": CHILD,
        "adult": ADULT,
        "both": CHILD,
        "unknown-age": UNKNOWN_AGE,
        "cars": CAR,
        "walker": OTHER,
    }


def test_walking_groups_follow_the_youngest_pedestrian() -> None:
    crashes = _crashes()
    # A bicycle hit someone on foot: a pedestrian crash too, grouped by the pedestrian.
    crashes.loc[crashes.merged_id.eq("adult"), "ped_involved"] = True
    parties = pd.concat([PARTIES, pd.DataFrame([("adult", " 2 ", "70")], columns=PARTIES.columns)])
    out = group_crashes(crashes, parties, area=box(-10, -10, 10, 10), walking=True)
    assert out.set_index("merged_id").group.to_dict() == {
        "child": OTHER,
        "adult": ADULT,
        "both": OTHER,
        "unknown-age": OTHER,
        "cars": CAR,
        "walker": CHILD,
    }
    # A pedestrian crash whose pedestrian has no usable age is still one.
    nobody = parties[~parties.PARTY_TYPE.str.strip().eq("2")]
    found = group_crashes(crashes, nobody, walking=True).set_index("merged_id").group
    assert found["walker"] == found["adult"] == UNKNOWN_AGE


def _grouped(party_type: str, vehicle: str, age: str, flag: bool) -> str:
    """The group of one crash with this party, its report saying a bicycle was in it or not."""
    crashes = _crashes()
    crashes = crashes[crashes.merged_id.eq("child")].assign(bike_involved=flag)
    parties = pd.DataFrame(
        [("child", party_type, vehicle, age)],
        columns=["CASE_ID", "PARTY_TYPE", "STWD_VEHICLE_TYPE", "PARTY_AGE"],
    )
    return str(group_crashes(crashes, parties).group.iloc[0])


def test_a_rider_coded_as_a_driver_counts_by_age() -> None:
    assert _grouped("1", " L ", "15", True) == CHILD
    assert _grouped("1", "L", "30", True) == ADULT
    assert _grouped("1", "A", "15", True) == UNKNOWN_AGE  # a driver of 15 is not a cyclist


def test_a_crash_reported_without_a_bicycle_keeps_its_group() -> None:
    # A bicycle as another party's vehicle does not make it a bike crash; a coded cyclist does.
    assert _grouped("3", "L", "15", False) == CAR
    assert _grouped("4", "-", "15", False) == CHILD
    assert _grouped("4", "-", "998", False) == UNKNOWN_AGE


def test_a_negative_age_is_not_a_child() -> None:
    parties = pd.DataFrame([("child", "4", "-1")], columns=["CASE_ID", "PARTY_TYPE", "PARTY_AGE"])
    out = group_crashes(_crashes(), parties).set_index("merged_id")
    assert out.group["child"] == UNKNOWN_AGE


def test_the_child_age_comes_from_the_caller() -> None:
    out = group_crashes(_crashes(), PARTIES, child_max_age=17).set_index("merged_id")
    assert out.group["both"] == ADULT
    assert "far" in out.index
