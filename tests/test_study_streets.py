"""The streets to study, as the crash map draws them (made-up streets)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import LineString, box

from bike_safety_ca.report import study_streets

# California Albers (metres): two pieces of Main Street, one of Oak Avenue, an unnamed way.
WAYS = gpd.GeoDataFrame(
    {"name": ["Main Street", "Main Street", "Oak Avenue", None]},
    geometry=[
        LineString([(0, 0), (500, 0), (1000, 1)]),
        LineString([(0, 2000), (800, 2000)]),
        LineString([(5000, 0), (5000, 900)]),
        LineString([(0, 0), (0, 900)]),
    ],
    crs=3310,
)
ROWS = pd.DataFrame(
    {
        "km": [2.04, 1.0, 0.9],
        "past crashes": [7, 3, 2],
        "expected": [5.26, 2.0, 1.1],
        "between corners": [2.04, 0.5, 0.4],
    },
    index=["Main (Town)", "Elm (Town)", "Oak (Town)"],
)


def test_each_street_is_drawn_inside_the_city_under_its_full_name() -> None:
    area = box(-10, -10, 900, 2100)  # cuts Main Street's first piece; Oak Avenue lies outside
    full = Counter({("Main", "Main Street"): 3, ("Main", "Main St"): 1})
    [main] = study_streets.lines(ROWS, WAYS, area, full)
    # Its number is its place in the table, kept when a street before or after it is
    # left out (Elm has no line, Oak none inside the city), so the map and report agree.
    assert {k: main[k] for k in ("n", "name", "km", "mi", "past", "exp", "btw")} == {
        "n": 1,
        "name": "Main Street",
        "km": 2.0,
        "mi": 1.3,  # 2.04 km; the 2.0 km shown would make 1.2
        "past": 7,
        "exp": 5.3,
        "btw": 2.0,
    }
    # Two parts, as (lat, lon) points, the first cut at the city's edge.
    first, second = main["l"]
    expected = gpd.GeoSeries(
        [LineString([(0, 0), (900, 0)]).simplify(study_streets.SIMPLIFY_M)], crs=3310
    ).to_crs(4326)
    lon, lat = expected.iloc[0].coords[0]
    assert len(main["l"]) == 2
    assert [round(lat, 5), round(lon, 5)] in first + second
    assert all(-90 < p[0] < 90 and -180 < p[1] < 180 for part in main["l"] for p in part)


def test_a_street_s_miles_come_from_its_length_before_the_km_are_rounded() -> None:
    # MWP-01: 1.36 km is 0.8 miles, as the city's report says (facts.miles); the map
    # worked its miles from the 1.4 km it shows, which made 0.9.
    from bike_safety_ca.actions import facts

    rows = ROWS.head(1).assign(km=1.36)
    [main] = study_streets.lines(rows, WAYS, box(-10, -10, 900, 2100), Counter())
    assert (main["km"], main["mi"]) == (1.4, 0.8)
    assert facts.miles(1.36) == "0.8 miles" and facts.miles(main["km"]) == "0.9 miles"
    assert facts.KM_PER_MILE == study_streets.KM_PER_MILE


def test_a_street_keeps_its_name_when_the_ranking_has_no_fuller_one() -> None:
    assert study_streets.full_name("Main", Counter()) == "Main"
    assert study_streets.label("Mary (Sunnyvale)") == "Mary"
    [main] = study_streets.lines(ROWS.head(1), WAYS, box(-10, -10, 900, 2100), Counter())
    assert main["name"] == "Main"


def test_the_method_says_which_figures_the_model_fitted(tmp_path: Path) -> None:
    assert study_streets.method(tmp_path) is None  # no file: not said
    (tmp_path / "corridors").mkdir()
    pd.DataFrame(
        {
            "outcome": ["bike crashes, cyclists 17 or under", "bike crashes, all cyclists"],
            "at corners": ["fitted", "past crashes"],
            "between corners": ["past crashes", "fitted"],
        }
    ).to_csv(tmp_path / "corridors" / "corridor_forecast_methods.csv", index=False)
    # The children's row is passed over; all cyclists' corners fell back on the record.
    assert study_streets.method(tmp_path) == {"corners": False, "between": True}


def test_a_street_s_crashes_are_those_the_street_model_counts_on_it() -> None:
    crashes = pd.DataFrame(
        {
            "merged_id": ["a", "b", "c", "d", "e"],
            "group": ["adult", "child", "adult", "adult", "car"],
            "corridor": ["Oak (Town)", "Main (Town)", "Main (Town)", "", "Main (Town)"],
        }
    )
    from bike_safety_ca.checks.corridors import CYCLISTS

    names = dict(zip(["adult", "child"], CYCLISTS, strict=False))
    crashes["group"] = crashes.group.replace(names)
    crashes.index = pd.Index(crashes.merged_id, name=None)
    # a is at the corner of Main and Oak, c at a corner of neither though its report names
    # Main, b between corners on Main, d on no street known, e a car crash.
    data: dict[str, Any] = {
        "crashes": crashes,
        "at": pd.Series({"a": 1, "c": 9}),
        "corners": {"Main (Town)": [1, 2], "Oak (Town)": [1]},
    }
    assert study_streets.matched(data, ["Main (Town)", "Oak (Town)", "Elm (Town)"]) == {
        "Main (Town)": ["a", "b"],
        "Oak (Town)": ["a"],
        "Elm (Town)": [],
    }


def test_the_map_has_the_crashes_only_when_they_add_up(caplog: pytest.LogCaptureFixture) -> None:
    main = {"name": "Main", "past": 2, "ids": ["b", "a"]}
    oak = {"name": "Oak", "past": 1, "ids": ["a"]}
    assert study_streets.on_map([main, oak], ["x", "a", "b"]) == [
        {"name": "Main", "past": 2, "c": [1, 2]},
        {"name": "Oak", "past": 1, "c": [1]},
    ]
    assert not caplog.records
    # One of Main's is not on the map: no street is shaded, and the log says which failed.
    plain = [{"name": "Main", "past": 2}, {"name": "Oak", "past": 1}]
    assert study_streets.on_map([main, oak], ["a"]) == plain
    assert "Main (1 of 2)" in caplog.text and "Oak" not in caplog.text
    assert study_streets.on_map(plain, ["a", "b"]) == plain  # no match was given


def test_the_walking_map_s_streets_are_the_ones_with_the_most_crashes_on_record() -> None:
    from crash_corners import CYCLISTS

    kinds = [CYCLISTS[0]] * 5
    crashes = pd.DataFrame(
        {
            "merged_id": ["a", "b", "c", "d", "e"],
            "group": kinds,
            "corridor": ["Oak (Town)", "Oak (Town)", "Main (Town)", "Oak (elsewhere)", ""],
        }
    )
    data = {
        "crashes": crashes,
        "at": pd.Series({0: 7}),  # "a", at the corner of Oak and Main
        "corners": {"Oak (Town)": [7], "Main (Town)": [7]},
        "km": pd.Series({"Elm (Town)": 9.0, "Main (Town)": 1.0, "Oak (Town)": 3.0, "Oak (elsewhere)": 1.0}),
        "areas": {"Town": pd.Index(["Elm (Town)", "Main (Town)", "Oak (Town)"])},
    }  # fmt: skip
    rows, ids = study_streets.recorded(data, "Town")
    # As many on both: the shorter first. None on Elm, and the piece outside is not the city's.
    assert list(rows.index) == ["Main (Town)", "Oak (Town)"]
    assert ids == {"Main (Town)": ["a", "c"], "Oak (Town)": ["a", "b"]}
    assert [len(ids[n]) for n in rows.index] == list(rows["past crashes"])
    assert list(study_streets.recorded(data, "Town", 1)[0].index) == ["Main (Town)"]
