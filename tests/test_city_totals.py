"""The totals a city's report has beside the crash maps. Every record here is made up."""

import json
from pathlib import Path
from typing import Any

import pandas as pd

from bike_safety_ca.checks import city_totals


def _crash(id: str, **given: Any) -> dict[str, Any]:
    return {"merged_id": id, "CITY": "HERE", "year": 2020, "collision_hour": 8, "HIT_AND_RUN": "N",
            "COLLISION_SEVERITY": "3", "injury_crash": True, "duplicate_of": None,
            "bike_involved": False, "ped_involved": True, **given}  # fmt: skip


def _driver(id: str, age: str, fault: str = "N", kind: str = "1") -> dict[str, Any]:
    return {"CASE_ID": id, "PARTY_TYPE": kind, "AT_FAULT": fault, "PARTY_AGE": age}


def _totals(crashes: list[dict[str, Any]], parties: list[dict[str, Any]]) -> dict[str, Any]:
    return city_totals.totals(pd.DataFrame(crashes), pd.DataFrame(parties), "Here", (2015, 2025), 1)


def test_hit_and_runs_are_of_the_city_s_injury_crashes_in_its_years() -> None:
    rows = [
        _crash("a", HIT_AND_RUN="F", COLLISION_SEVERITY="1"),
        _crash("b", HIT_AND_RUN="M"),
        _crash("c"),
        _crash("d", HIT_AND_RUN=None),  # not on record
        _crash("e", HIT_AND_RUN="F", CITY="THERE"),
        _crash("f", HIT_AND_RUN="F", year=2026),
        _crash("g", HIT_AND_RUN="F", injury_crash=False),
        _crash("h", HIT_AND_RUN="F", duplicate_of="a"),
        _crash("i", bike_involved=True, ped_involved=False),
    ]
    found = _totals(rows, [_driver("a", "40")])
    assert found["walk"]["hit_run"] == {"has": 2, "total": 3}
    assert found["walk"]["hit_run_serious"] == {"has": 1, "total": 1}
    assert found["bike"]["hit_run"] == {"has": 0, "total": 1}


def test_older_drivers_are_beside_the_others_at_the_same_hours() -> None:
    car = {"ped_involved": False}
    rows = [_crash("a"), _crash("b"), _crash("m1", **car), _crash("m2", **car),
            _crash("n1", collision_hour=22, **car), _crash("three", **car)]  # fmt: skip
    parties = [
        _driver("a", "70", "Y"), _driver("b", "998"), _driver("a", "80", kind="2"),
        _driver("m1", "66"), _driver("m1", "30", "Y"), _driver("m2", "40"), _driver("m2", "90", "Y"),
        _driver("n1", "90"), _driver("n1", "90", "Y"),  # at night: no crash to compare
        *[_driver("three", "90")] * 3,
    ]  # fmt: skip
    older = _totals(rows, parties)["walk"]["older"]
    assert older == {"has": 1, "matched": 1, "known": 1, "drivers": 2, "usual": 0.5}


def test_a_driver_at_hours_with_no_other_drivers_is_not_compared() -> None:
    car = {"ped_involved": False}
    rows = [_crash("a"), _crash("b", collision_hour=20), _crash("m1", **car)]
    parties = [_driver("a", "30"), _driver("b", "80"), _driver("m1", "30"), _driver("m1", "40", "Y")]  # fmt: skip
    older = _totals(rows, parties)["walk"]["older"]
    assert older == {"has": 0, "matched": 1, "known": 2, "drivers": 2, "usual": 0.0}


def test_the_crash_tables_a_folder_was_made_from() -> None:
    for folder in (
        "oakland_border_dedup_share_watch_2026-12-26",
        "oakland_border_dedup_r3_watch_x",
    ):
        assert city_totals.processed(Path("output") / folder) == "oakland_border_dedup"


def test_the_committed_totals_hold_counts_only() -> None:
    held = json.loads(Path("site/city_totals.json").read_text())
    assert held
    for modes in held.values():
        assert set(modes) == {"bike", "walk"}
        for mode in modes.values():
            assert set(mode) == {"hit_run", "hit_run_serious", "older"}
