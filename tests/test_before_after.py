"""Comparison-group before/after (``checks.before_after``), on made-up crashes."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from bike_safety_ca.checks import before_after as ba


def _crashes(
    rows: list[tuple[int, str, float, float, str]], gap: set[int] | None = None
) -> pd.DataFrame:
    """(month, agency, x, y, road) rows; ``gap`` years flagged for agency "A"."""
    gap = gap or set()
    return pd.DataFrame(
        {
            "month": [r[0] for r in rows],
            "agency": [r[1] for r in rows],
            "gap": [r[1] == "A" and 2000 + r[0] // 12 in gap for r in rows],
            "x": [r[2] for r in rows],
            "y": [r[3] for r in rows],
            "road1": [r[4] for r in rows],
            "road2": ["" for _ in rows],
        }
    )


def _city(
    site_before: int, site_after: int, other_before: int, other_after: int, change: int
) -> pd.DataFrame:
    """One crash a month spread over the periods: the place at (0, 0), the rest far away."""
    rows = []
    first, last = ba.month_number("2016-01"), ba.month_number("2024-12")
    before_months = list(range(first, change))
    after_months = list(range(change + 1 + ba.GAP_MONTHS, last + 1))
    for count, months, x in (
        (site_before, before_months, 0.0),
        (site_after, after_months, 0.0),
        (other_before, before_months, 5000.0),
        (other_after, after_months, 5000.0),
    ):
        rows += [(months[i % len(months)], "A", x, 0.0, "main") for i in range(count)]
    rows.append((last + 1, "A", 5000.0, 0.0, "main"))  # the latest, unfinished month
    return _crashes(rows)


def _place(change: int, streets: tuple[str, ...] = ()) -> ba.Place:
    return ba.Place(name="Main", month=change, points=((0.0, 0.0),), streets=streets)


def _same(lat: float, lon: float) -> tuple[float, float]:
    return (lat, lon)


def test_expected_count_follows_the_rest_of_the_city() -> None:
    change = ba.month_number("2020-06")
    table, total, skipped = ba.run(_city(20, 5, 200, 100, change), [_place(change)], _same, set())
    row = table.iloc[0]
    assert (row.before, row.after) == (20, 5)
    assert row.expected == pytest.approx(20 * 100 / 200)
    assert row.variance == pytest.approx(10.0**2 * (1 / 20 + 1 / 200 + 1 / 100))
    assert not skipped
    assert total["index"] == pytest.approx((5 / 10) / (1 + row.variance / 100))
    assert total["low"] < total["index"] < total["high"]


def test_months_of_the_change_count_in_neither_period() -> None:
    change = ba.month_number("2020-06")
    crashes = _city(10, 4, 100, 100, change)
    extra = _crashes([(change, "A", 0.0, 0.0, "main"), (change + 1, "A", 0.0, 0.0, "main")])
    table, _, _ = ba.run(
        pd.concat([crashes, extra], ignore_index=True), [_place(change)], _same, set()
    )
    assert (table.iloc[0].before, table.iloc[0].after) == (10, 4)


def test_flagged_reporting_years_are_left_out_for_place_and_comparison() -> None:
    """A department's reporting fall must not read as a safety gain."""
    change = ba.month_number("2020-06")
    crashes = _city(20, 10, 200, 200, change)
    flagged_year = crashes.month // 12 + 2000 == 2023
    table, _, _ = ba.run(crashes, [_place(change)], _same, {("A", 2023)})
    row = table.iloc[0]
    after_months = range(change + 1 + ba.GAP_MONTHS, ba.month_number("2024-12") + 1)
    assert row.months_after == sum(1 for m in after_months if m // 12 + 2000 != 2023)
    kept = ~flagged_year & (crashes.month > change + ba.GAP_MONTHS)
    at = (crashes.x == 0) & kept & (crashes.month <= ba.month_number("2024-12"))
    assert row.after == int(at.sum())


def test_a_flagged_year_without_crashes_still_counts_as_left_out() -> None:
    """BA-01: the flags come from the agency table, not from the crashes that remain."""
    change = ba.month_number("2022-11")
    crashes = _city(20, 10, 200, 200, change)
    crashes = crashes[crashes.month // 12 + 2000 != 2023]
    table, _, _ = ba.run(crashes, [_place(change)], _same, {("A", 2023)})
    assert table.iloc[0].months_after == 12  # 2024 only, not 2023 as well


def test_flags_are_certain_falls_and_rises() -> None:
    table = pd.DataFrame(
        {
            "reporting_agency": ["0100", "0100", "0100", "0200"],
            "year": [2023, 2024, 2025, 2023],
            "change": ["fall", "possible fall", None, "rise"],
        }
    )
    assert ba.flags(table) == {("0100", 2023), ("0200", 2023)}


def test_crashes_left_out_do_not_choose_the_agency() -> None:
    """BA-02: crashes in the month of the change cannot make another agency the comparison."""
    change = ba.month_number("2020-06")
    crashes = _city(2, 1, 30, 30, change)
    extra = _crashes([(change, "B", 0.0, 0.0, "main")] * 4)
    table, _, _ = ba.run(
        pd.concat([crashes, extra], ignore_index=True), [_place(change)], _same, set()
    )
    assert table.iloc[0].agency == "A"


def test_no_crashes_after_still_gives_an_interval() -> None:
    """BA-03."""
    change = ba.month_number("2020-06")
    _, total, _ = ba.run(_city(1, 0, 30, 30, change), [_place(change)], _same, set())
    assert total["index"] == 0 and "low" not in total and "high" not in total
    _, total, _ = ba.run(_city(1, 1, 30, 30, change), [_place(change)], _same, set())
    variance = 1 + 1 / 30 + 1 / 30
    corr = 1 + variance
    index = 1 / corr
    se = (index**2 * (1 + variance)) ** 0.5 / corr
    assert total["high"] == pytest.approx(index + 1.96 * se)


def test_no_crashes_at_all_skips_every_place() -> None:
    """BA-04."""
    empty = _crashes([])
    table, total, skipped = ba.run(empty, [_place(ba.month_number("2020-06"))], _same, set())
    assert table.empty and skipped == ["Main"] and "index" not in total
    # Only the unfinished latest month: empty once it is dropped.
    latest = _crashes([(ba.month_number("2025-01"), "A", 0.0, 0.0, "main")])
    table, total, skipped = ba.run(latest, [_place(ba.month_number("2020-06"))], _same, set())
    assert table.empty and skipped == ["Main"]


def test_comparison_is_the_same_agency() -> None:
    change = ba.month_number("2020-06")
    crashes = _city(20, 10, 200, 200, change)
    # Another agency's crashes all fall after the change: they must not move the expectation.
    other = _crashes([(change + 30, "B", 5000.0, 0.0, "main")] * 500)
    table, _, _ = ba.run(
        pd.concat([crashes, other], ignore_index=True), [_place(change)], _same, set()
    )
    assert table.iloc[0].agency == "A"
    assert table.iloc[0].expected == pytest.approx(20 * 200 / 200)


def test_a_stretch_counts_only_crashes_naming_its_street() -> None:
    change = ba.month_number("2020-06")
    crashes = _city(20, 10, 200, 200, change)
    crashes.loc[crashes.x == 0, "road1"] = ["main", "side"] * int((crashes.x == 0).sum() / 2)
    stretch = ba.Place(
        name="Main", month=change, points=((-10.0, 0.0), (10.0, 0.0)), streets=("main",)
    )
    table, _, _ = ba.run(crashes, [stretch], _same, set())
    assert table.iloc[0].before + table.iloc[0].after == 15


def test_too_short_an_after_period_is_skipped() -> None:
    change = ba.month_number("2024-06")
    table, total, skipped = ba.run(_city(20, 3, 200, 30, change), [_place(change)], _same, set())
    assert table.empty and skipped == ["Main"]
    assert "index" not in total


def test_places_from_changes_count_confirmed_changes_only() -> None:
    items = [
        {
            "city": "exampleton",
            "streets": ["Main Street", "Oak Avenue"],
            "at": [37.0, -122.0],
            "changes": [
                {"month": "2021-03", "cutoff": "confirmed", "map_label": "Bike lanes"},
                {"month": "2022-08", "cutoff": "planned", "likely_done_by": "2022-12"},
                {"month": "2023-08", "cutoff": "planned"},
                {"month": "2024-05", "cutoff": "confirmed", "map_label": "Signal"},
            ],
        },
        {"city": "elsewhere", "streets": ["X"], "at": [0, 0], "changes": [{"month": "2021-01"}]},
    ]
    found = ba.places_from_changes(items, "exampleton")
    # A planned change is a note only: it is not studied, and the first change's
    # after period runs on to the next confirmed one.
    assert [ba.month_text(p.month) for p in found] == ["2021-03", "2024-05"]
    assert found[0].until == ba.month_number("2024-05")
    assert found[1].until is None
    assert found[0].points == ((37.0, -122.0),)


def test_street_key_drops_type_and_direction_spelling() -> None:
    assert ba.street_key("S. Van Ness Ave") == ba.street_key("South Van Ness Avenue")
    assert ba.street_key("LINCOLN WY") == ba.street_key("Lincoln Way") == "lincoln"


def test_a_later_change_at_the_same_place_ends_the_after_period() -> None:
    items = [
        {
            "city": "exampleton",
            "streets": ["Main Street"],
            "at": [37.0, -122.0],
            "changes": [
                {"month": "2020-06", "cutoff": "confirmed"},
                {"month": "2022-06", "cutoff": "confirmed"},
            ],
        }
    ]
    first, second = ba.places_from_changes(items, "exampleton")
    assert first.until == ba.month_number("2022-06") and second.until is None
    change = ba.month_number("2020-06")
    crashes = _city(20, 10, 200, 200, change)
    place = ba.Place(name="Main", month=change, points=((0.0, 0.0),), until=first.until)
    table, _, _ = ba.run(crashes, [place], _same, set())
    assert table.iloc[0].months_after == first.until - (change + 1 + ba.GAP_MONTHS)


def test_reporting_tables_fall_back_to_county_folders(tmp_path: Path) -> None:
    crashes = tmp_path / "crashes"
    crashes.mkdir()
    for county in ("county_a", "county_b"):
        (tmp_path / county).mkdir()
        (tmp_path / county / "crashes_merged_agency_reporting.csv").write_text("x\n")
    assert [p.parent.name for p in ba.reporting_tables(crashes, tmp_path)] == [
        "county_a",
        "county_b",
    ]
    (crashes / "crashes_merged_agency_reporting.csv").write_text("x\n")
    assert ba.reporting_tables(crashes, tmp_path) == [
        crashes / "crashes_merged_agency_reporting.csv"
    ]


def test_the_last_month_counted_comes_from_every_injury_crash(tmp_path: Path) -> None:
    """The cut is judged from all the city's injury crashes in the table, not from the
    bike crashes the study counts (CS-11): injury crashes thinning at the end move it
    back, and with them whole it is all but the latest month."""
    days, injured = [], []
    for m in range(ba.month_number("2022-01"), ba.month_number("2024-12") + 1):
        n = 50 if m >= ba.month_number("2024-09") else 100
        days += [pd.Timestamp(2000 + m // 12, m % 12 + 1, 3)] * n
        injured += [True] * n
    table = pd.DataFrame(
        {"collision_date": days, "injury_crash": injured, "possible_duplicate_of": None}
    )
    table.to_parquet(tmp_path / "crashes_merged_26910.parquet")
    assert ba.records_through(tmp_path, "EPSG:26910") == ba.month_number("2024-08")
    thin = table.collision_date.ge("2024-09-01")
    full = pd.concat([table, table[thin]])
    full.to_parquet(tmp_path / "crashes_merged_26910.parquet")
    assert ba.records_through(tmp_path, "EPSG:26910") == ba.month_number("2024-11")


def test_run_counts_to_the_month_it_is_given() -> None:
    change = ba.month_number("2020-06")
    city = _city(20, 5, 200, 100, change)
    whole = ba.run(city, [_place(change)], _same, set())[0].iloc[0]
    cut = ba.run(city, [_place(change)], _same, set(), last=ba.month_number("2023-12"))[0].iloc[0]
    assert cut.months_after == whole.months_after - 12


def test_an_empty_crash_table_has_no_month_to_count(tmp_path: Path) -> None:
    empty = pd.DataFrame(
        {
            "collision_date": pd.Series([], dtype="datetime64[ns]"),
            "injury_crash": pd.Series([], dtype=bool),
            "possible_duplicate_of": pd.Series([], dtype=object),
        }
    )
    empty.to_parquet(tmp_path / "crashes_merged_26910.parquet")
    assert ba.records_through(tmp_path, "EPSG:26910") == 0
