"""The standard crash table, and California's records written in it."""

from __future__ import annotations

import ast
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point

from bike_safety_ca import CAR, config, demo
from bike_safety_ca.crashes import california, groups, standard
from bike_safety_ca.report import codes, movement

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = config.load(ROOT / "config" / "demo_claremont.yaml")


def _merged(**changed: list[object]) -> gpd.GeoDataFrame:
    """Three merged reports: a serious bike crash, one of unknown degree, one with no injury."""
    columns: dict[str, list[object]] = {
        "merged_id": ["a", "b", "c"],
        "year": [2024, 2024, 2025],
        "collision_date": ["2024-05-01", "2024-06-02", "2025-01-03"],
        "collision_hour": [8, None, 23],
        "injury_crash": [True, True, False],
        "COLLISION_SEVERITY": ["2", None, "0"],
        "bike_involved": [True, False, False],
        "ped_involved": [False, False, False],
        "possible_duplicate_of": [None, None, None],
        "INTERSECTION": ["N", "Y", "N"],
        "DISTANCE": [50, 400, 51],
        "PRIMARY_RD": ["MAIN ST", " OAK AV ", ""],
        "SECONDARY_RD": ["OAK AV", None, "ELM ST"],
        "TYPE_OF_COLLISION": ["D", "-", "C"],
        "LIGHTING": ["A", "C", None],
        "PCF_VIOL_CATEGORY": ["09", "00", None],
        "offset_direction_missing": [False, True, False],
        "reported_offset_m": [15.2, 121.9, None],
    }
    points = [Point(0, 0), Point(10, 0), None]
    return gpd.GeoDataFrame({**columns, **changed}, geometry=points, crs=26910)  # type: ignore[arg-type]


PARTIES = pd.DataFrame(
    [
        ("a", "1", "4", "12", "N", "B", "L", "N"),
        ("a", "2", "1", "998", "E", "D", "A", "Y"),
        ("a", "3", "3", None, "-", "A", "A", None),
        ("b", "1", "1", "40", "W", "-", "-", "N"),
    ],
    columns=[
        "CASE_ID",
        "PARTY_NUMBER",
        "PARTY_TYPE",
        "PARTY_AGE",
        "DIR_OF_TRAVEL",
        "MOVE_PRE_ACC",
        "STWD_VEHICLE_TYPE",
        "AT_FAULT",
    ],
)


def test_california_s_codes_become_the_standard_words() -> None:
    crashes, parties = california.standard_tables(_merged(), PARTIES)
    standard.check(crashes, parties)
    assert crashes.severity.tolist() == ["serious", "injury", "none"]
    assert crashes.at_intersection.tolist() == [True, True, False]  # 50 ft, coded so, 51 ft
    assert crashes.crash_type.fillna("").tolist() == ["broadside", "", "rear end"]
    assert crashes.light.fillna("").tolist() == ["daylight", "dark, lit", ""]
    assert crashes.street.fillna("").tolist() == ["MAIN ST", "OAK AV", ""]
    assert crashes.cause.fillna("").tolist() == [codes.CAUSES["09"], "", ""]
    # Only the crash put at the corner for want of a direction is off its point.
    assert crashes.off_point_m.fillna(-1).tolist() == [-1, 121.9, -1]
    assert crashes.month.tolist() == [5, 6, 1]
    assert parties.kind.tolist() == ["bicycle", "car or truck", "car or truck", "car or truck"]
    assert parties.movement.fillna("").tolist() == ["straight", "right turn", "parked", ""]
    assert parties.heading.fillna(-1).tolist() == [0, 90, -1, 270]
    assert parties.age_min.fillna(-1).tolist() == [12, -1, -1, 40]
    assert parties.at_fault.fillna(False).tolist() == [False, True, False, False]


def test_a_report_with_no_date_is_kept() -> None:
    crashes, parties = california.standard_tables(
        _merged(year=[None, 2024, 2025], collision_date=[None, "2024-06-02", "2025-01-03"]), PARTIES
    )
    standard.check(crashes, parties)
    assert crashes[["year", "date", "month"]].isna().all(axis=1).tolist() == [True, False, False]


def test_every_stated_code_has_its_own_word() -> None:
    for told, words in (
        (codes.MOVES, california.MOVEMENT),
        (codes.COLLISIONS, california.CRASH_TYPE),
        (codes.LIGHTING, california.LIGHT),
        (codes.SEVERITY, california.SEVERITY | {"0": standard.NONE}),
    ):
        assert set(words) == set(told) - {"-"}
        assert len(set(words.values())) == len(words)
    # The words follow the codes' order, so a list put out of order would show here.
    assert california.MOVEMENT["Q"] == "wrong way" and california.MOVEMENT["E"] == "left turn"
    assert california.CRASH_TYPE["G"] == codes.COLLISIONS["G"]


def test_a_party_s_kind_is_the_one_the_map_draws() -> None:
    pairs = [(p, v) for p in "12345-" for v in [*codes.VEHICLES, "-"]]
    pairs += [(f" {p} ", f" {v} ") for p, v in pairs]  # codes padded with blanks
    parties = pd.DataFrame(pairs, columns=["PARTY_TYPE", "STWD_VEHICLE_TYPE"])
    assert california._kinds(parties).tolist() == [movement.party_kind(*p) for p in pairs]


def test_the_demo_city_s_groups_are_the_same_from_either_table(tmp_path: Path) -> None:
    folder = demo.build(SETTINGS, tmp_path)["crashes"].parent
    done = california.build(folder, SETTINGS)
    assert done["differ"] == 0
    assert done["counted"] > 100
    assert standard.groups(*standard.read(folder, SETTINGS.crs)).nunique() > 1


def test_a_changed_group_is_counted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = demo.build(SETTINGS, tmp_path)["crashes"].parent
    plain = standard.groups
    monkeypatch.setattr(standard, "groups", lambda *a: plain(*a).iloc[1:].replace(CAR, "x"))
    assert california.build(folder, SETTINGS)["differ"] > 1


def test_a_rider_not_coded_as_a_cyclist_counts_the_same_in_every_table() -> None:
    # Made up: a rider of 40, and one of 10 coded as another kind of party.
    parties = PARTIES[PARTIES.CASE_ID.eq("a")].iloc[:2].copy()
    parties["PARTY_TYPE"], parties["PARTY_AGE"] = ["4", "6"], ["40", "10"]
    parties["STWD_VEHICLE_TYPE"] = "L"
    crashes, people = california.standard_tables(_merged(), parties)
    assert people.kind.tolist() == ["bicycle", "bicycle"]
    assert people.age_max.tolist() == [40, 10]
    told = groups.group_crashes(_merged(), parties).set_index("merged_id").group
    assert standard.groups(crashes, people)["a"] == told["a"] == "Cyclist 18 or under"


@pytest.mark.parametrize("coded", ["4", "1", "3"])
@pytest.mark.parametrize("flag", [True, False])
@pytest.mark.parametrize("age", ["12", "18", "18.4", "35", "998"])
def test_the_group_is_the_ranking_s_at_the_cutoff_and_when_the_flag_disagrees(
    coded: str, flag: bool, age: str
) -> None:
    parties = PARTIES[PARTIES.CASE_ID.eq("a")].iloc[:1].assign(PARTY_AGE=age, PARTY_TYPE=coded)
    merged = _merged(bike_involved=[flag, False, False])
    told = groups.group_crashes(merged, parties).set_index("merged_id").group
    assert standard.groups(*california.standard_tables(merged, parties))["a"] == told["a"]


def test_an_age_band_is_a_child_s_only_when_all_of_it_is() -> None:
    crashes, parties = california.standard_tables(_merged(), PARTIES)
    rider = parties.kind.eq("bicycle")
    for low, high, group in ((13, 15, "Cyclist 18 or under"), (19, 24, "Cyclist over 18")):
        parties.loc[rider, ["age_min", "age_max"]] = low, high
        assert standard.groups(crashes, parties)["a"] == group
    parties.loc[rider, ["age_min", "age_max"]] = 16, 20  # either side of 18
    assert standard.groups(crashes, parties)["a"] == "Cyclist, age not recorded"
    assert "c" not in standard.groups(crashes, parties)  # no injury


@pytest.mark.parametrize(
    ("column", "value", "said"),
    [
        ("severity", "bad", "severity has 'bad'"),
        ("crash_id", "b", "crash_id is repeated"),
        ("duplicate_of", "z", "duplicate_of names no kept crash"),
        ("hour", 24, "hour is outside 0 to 23"),
        ("bicycle", pd.NA, "bicycle is missing in 1 rows"),
    ],
)
def test_a_table_that_breaks_the_rules_is_refused(column: str, value: object, said: str) -> None:
    crashes, parties = california.standard_tables(_merged(), PARTIES)
    first = pd.Series([value, *crashes[column].tolist()[1:]], index=crashes.index, dtype=object)
    crashes[column] = first.convert_dtypes()
    with pytest.raises(ValueError, match=said):
        standard.check(crashes, parties)


def test_a_missing_column_or_a_wrong_heading_is_refused() -> None:
    crashes, parties = california.standard_tables(_merged(), PARTIES)
    with pytest.raises(ValueError, match="crashes: no column light"):
        standard.check(crashes.drop(columns="light"), parties)
    with pytest.raises(ValueError, match="parties: heading is outside"):
        standard.check(crashes, parties.assign(heading=parties.heading.fillna(360)))


def test_the_standard_table_knows_no_one_place() -> None:
    """The layout is to be shared by other places: it may use only what is general."""
    tree = ast.parse(Path(standard.__file__).read_text())
    used = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    ours = {m for m in used if m and m.startswith("bike_safety_ca")}
    assert ours == {"bike_safety_ca", "bike_safety_ca.io"}
