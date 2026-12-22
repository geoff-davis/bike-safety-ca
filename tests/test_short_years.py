"""Years a city's police reports run short of its neighbours' trend, from made-up tables."""

import pandas as pd

from bike_safety_ca.checks.reporting import (
    SHORT_COLUMNS,
    department_short_years,
    short_caution,
    short_years,
)

YEARS = list(range(2015, 2027))


def _table(cities: dict[str, dict[int, int]], chp: dict[str, dict[int, int]] | None = None):
    """Crash rows: ``cities`` maps a city to its police's reports by year (default 100 a
    year), its agency 1234; ``chp`` the Highway Patrol's (9123) in a city by year."""
    rows = []
    for city, counts in cities.items():
        for year in YEARS:
            rows += [(city, year, "1234")] * counts.get(year, 100)
    for city, counts in (chp or {}).items():
        for year in YEARS:
            rows += [(city, year, "9123")] * counts.get(year, 0)
    frame = pd.DataFrame(rows, columns=["CITY", "year", "reporting_agency"])
    frame["collision_date"] = pd.to_datetime(frame.year.astype(str) + "-06-01")
    return frame


def _found(table, city="Testville"):
    found = short_years(table, city)
    return {
        int(year): (str(tier), round(float(level), 2))
        for year, level, tier in zip(found.year, found.level, found.tier, strict=True)
    }


def test_a_gap_against_steady_neighbours_is_short():
    table = _table({"Testville": {2024: 30, 2025: 50}, "Aville": {}, "Btown": {}, "Cburg": {}})
    assert _found(table) == {2024: ("short", 0.3), 2025: ("short", 0.5)}


def test_a_year_everyone_falls_is_not_short():
    # 2020: every city's police file half as many; the trend takes it.
    fall = {2020: 50}
    table = _table({"Testville": fall, "Aville": fall, "Btown": fall})
    assert _found(table) == {}


def test_one_neighbours_own_gap_does_not_move_the_trend():
    table = _table({"Testville": {}, "Aville": {2023: 0, 2024: 0}, "Btown": {}, "Cburg": {}})
    assert _found(table) == {}


def test_a_neighbours_own_short_year_does_not_lower_the_bar():
    # 2025: Aville's police filed nothing.  With it in, the median of four (0, 0.6, 1, 1)
    # is 0.8 and Testville's 55 is 0.69 of that; without it, the trend is 1 and 55 is short.
    table = _table(
        {
            "Testville": {2025: 55},
            "Aville": {2025: 0},
            "Btown": {},
            "Cburg": {2025: 60},
            "Dville": {},
        }
    )
    assert _found(table) == {2025: ("short", 0.55)}


def test_a_dip_beside_a_gap_is_partly_short_unless_the_highway_patrol_fell_too():
    cities = {"Testville": {2021: 75, 2022: 20, 2023: 20}, "Aville": {}, "Btown": {}}
    steady = {"Testville": dict.fromkeys(YEARS, 40)}
    assert _found(_table(cities, steady)) == {
        2021: ("part", 0.75),
        2022: ("short", 0.2),
        2023: ("short", 0.2),
    }
    patrol = {"Testville": {**dict.fromkeys(YEARS, 40), 2021: 30}}
    assert 2021 not in _found(_table(cities, patrol))
    # Too few Highway Patrol reports to tell fewer trips from fewer reports: no part year,
    # with none at all or with a handful that fell further (RW-03).
    assert 2021 not in _found(_table(cities))
    few = {"Testville": {**dict.fromkeys(YEARS, 10), 2021: 0}}
    assert 2021 not in _found(_table(cities, few))


def test_a_highway_patrol_fall_exactly_the_margin_apart_is_not_alike():
    # 2021 at 0.8 of usual, the Highway Patrol at 0.95: 0.15 apart, so not alike (RW-03).
    cities = {"Testville": {**dict.fromkeys(YEARS, 200), 2021: 160, 2022: 40}}
    cities |= {"Aville": {}, "Btown": {}}
    patrol = {"Testville": {**dict.fromkeys(YEARS, 100), 2021: 95}}
    assert _found(_table(cities, patrol)) == {2021: ("part", 0.8), 2022: ("short", 0.2)}


def test_base_years_before_the_table_starts_are_not_counted_as_none():
    # The table starts in 2017; peers filed 30 that year and 100 after (RW-02).
    table = _table({"Testville": {}, "Aville": {2017: 30}, "Btown": {2017: 30}})
    assert _found(table[table.year >= 2017]) == {}


def test_a_lone_dip_is_not_flagged():
    table = _table({"Testville": {2018: 75}, "Aville": {}, "Btown": {}})
    assert _found(table) == {}


def test_reports_under_another_code_still_count_for_the_city():
    table = _table({"Testville": {2024: 30}, "Aville": {}, "Btown": {}})
    moved = table[(table.CITY == "Testville") & (table.year == 2024)].head(70).copy()
    moved["reporting_agency"] = "5678"  # a neighbour's department filing for the city
    assert _found(pd.concat([table, moved])) == {}


def test_too_few_reports_or_neighbours_is_empty():
    assert _found(_table({"Testville": dict.fromkeys(YEARS, 5), "Aville": {}, "Btown": {}})) == {}
    assert _found(_table({"Testville": {2024: 0}, "Aville": {}})) == {}


def _years(rows):
    return pd.DataFrame(rows, columns=SHORT_COLUMNS)


def test_caution_names_each_run_with_its_amount_and_partly_short_years():
    text = short_caution(
        _years(
            [
                (2015, 0.03, "short"),
                (2016, 0.06, "short"),
                (2021, 0.61, "part"),
                (2022, 0.43, "short"),
            ]
        ),
        "Testville",
    )
    assert text == (
        "Some police reports appear to be missing. For 2015 to 2016, the state records may"
        " lack nearly all of the Testville police's crash reports; for 2022, half or more;"
        " and some reports for 2021 appear to be missing too. The real number of crashes in"
        " those years is probably higher than shown, and a drop does not mean the streets got safer."
    )


def test_caution_with_partly_short_years_alone_and_none():
    assert short_caution(_years([]), "Testville") is None
    for level, amount in ((0.55, "nearly half"), (0.5, "half or more")):
        said = short_caution(_years([(2021, level, "short")]), "Testville")
        assert said is not None and f"may lack {amount} of the Testville police's" in said
    assert short_caution(_years([(2021, 0.7, "part")]), "Testville") == (
        "Some police reports for 2021 appear to be missing from the state records. The real"
        " number of crashes in that year is probably higher than shown, and a drop does not mean the streets got safer."
    )


def test_the_site_prefers_the_short_years_table(tmp_path):
    from types import SimpleNamespace

    from bike_safety_ca.site.build import reporting_caution

    (tmp_path / "summary").mkdir()
    city = SimpleNamespace(folder=tmp_path, summary="testville", name="Testville")
    assert reporting_caution(city) is None  # type: ignore[arg-type]
    _years([(2024, 0.3, "short")]).to_csv(
        tmp_path / "summary" / "testville_reporting_years.csv", index=False
    )
    said = reporting_caution(city)  # type: ignore[arg-type]
    assert said is not None and said.startswith(
        "Some police reports appear to be missing. For 2024, the state records may lack half"
    )


def test_a_level_exactly_at_a_cutoff_is_not_under_it():
    # Short: expected exactly 100 in 2024; 60 is at the cutoff, 59 under it (RW-05).
    def short(count: int) -> dict:
        peers = {2024: 25, **{y: 39 for y in YEARS if y != 2024}}
        cities = {"Testville": {**dict.fromkeys(YEARS, 156), 2024: count}}
        return _found(_table(cities | {"Aville": peers, "Btown": peers}))

    assert short(60) == {} and short(61) == {}
    assert short(59) == {2024: ("short", 0.59)}

    # Part: 338 in 2024 is exactly 0.85 of expected (208 x 65/34), beside a short 2025.
    def part(count: int) -> dict:
        peers = {**dict.fromkeys(YEARS, 34), 2024: 65}
        cities = {"Testville": {**dict.fromkeys(YEARS, 208), 2024: count, 2025: 0}}
        patrol = {"Testville": {**dict.fromkeys(YEARS, 40), 2024: 100}}
        return _found(_table(cities | {"Aville": peers, "Btown": peers}, patrol))

    assert part(338) == {2025: ("short", 0.0)}
    assert part(330)[2024] == ("part", 0.83)


def _spread(table):
    """The same rows with their dates spread over the year's months (the 15th)."""
    month = table.groupby(["CITY", "year", "reporting_agency"]).cumcount() % 12 + 1
    table["collision_date"] = pd.to_datetime({"year": table.year, "month": month, "day": 15})
    table["injury_crash"] = True
    return table


def test_the_last_year_counts_its_complete_months_against_the_same_months():
    # Records end in mid-July 2026: Testville's police filed at their usual pace through
    # June, the neighbours likewise.  Not short, though 2026 holds half a year's reports.
    names = ("Testville", "Aville", "Btown", "Cburg")
    table = _spread(_table({name: dict.fromkeys(YEARS, 240) for name in names}))
    table = table[table.collision_date.lt("2026-07-16")]
    assert _found(table) == {}
    # Half its usual pace in those months is short, judged on the reports themselves.
    mine = table.CITY.eq("Testville") & table.year.eq(2026)
    table = table.drop(table.index[mine][::2])
    assert _found(table) == {2026: ("short", 0.5)}


def test_a_fall_inside_the_base_years_is_not_flagged():
    # 2018 sets part of Testville's usual level: a change of level, not a gap.
    table = _table({"Testville": {2018: 20}, "Aville": {}, "Btown": {}, "Cburg": {}})
    assert _found(table) == {}


def test_a_city_policed_by_contract_takes_the_sheriffs_reports_in_it():
    table = _table({"Aville": {}, "Btown": {}, "Cburg": {}})
    sheriff = _table({"Testville": {2024: 30}})
    sheriff["reporting_agency"] = "4300"
    elsewhere = _table({"Dtown": {}})
    elsewhere["reporting_agency"] = "4300"
    both = pd.concat([table, sheriff, elsewhere], ignore_index=True)
    assert _found(both) == {2024: ("short", 0.3)}


def test_every_department_gets_its_short_years_once():
    cities = {"Testville": {2024: 30}, "Aville": {}, "Btown": {}, "Cburg": {}}
    table = _table(cities)
    table["reporting_agency"] = table.CITY.map(
        {"Testville": "4305", "Aville": "4306", "Btown": "4307", "Cburg": "4308"}
    )
    patrol = _table({"Aville": {2023: 10}})
    patrol["reporting_agency"] = "9330"
    found = department_short_years(pd.concat([table, patrol], ignore_index=True))
    assert sorted(zip(found.reporting_agency, found.year, found.tier, strict=True)) == [
        ("4305", 2024, "short"),
        ("9330", 2023, "short"),
    ]


def test_records_ending_in_january_leave_the_year_before_whole():
    # The latest month (January 2026) is never complete: 2026 drops out, 2025 counts in full.
    names = ("Testville", "Aville", "Btown", "Cburg")
    table = _spread(_table({name: dict.fromkeys(YEARS, 240) for name in names}))
    table = table[table.collision_date.lt("2026-01-20")]
    assert _found(table) == {}
    mine = table.CITY.eq("Testville") & table.year.eq(2025)
    assert _found(table.drop(table.index[mine][::2])) == {2025: ("short", 0.5)}


def test_a_partial_year_is_judged_on_its_own_few_reports():
    # Through January: Testville's usual January is 20 and it filed 10.  Half as many, but
    # 10 against 20 comes about 1% of the time, not under it; scaled to a year it would not.
    names = ("Testville", "Aville", "Btown", "Cburg")
    table = _spread(_table({name: dict.fromkeys(YEARS, 240) for name in names}))
    table = table[table.collision_date.lt("2026-02-20")]
    mine = table.CITY.eq("Testville") & table.year.eq(2026) & table.collision_date.dt.month.eq(1)
    assert _found(table.drop(table.index[mine][::2])) == {}


def test_a_low_base_year_is_not_the_short_year_beside_a_dip():
    patrol = {"Testville": dict.fromkeys(YEARS, 100)}
    table = _table({"Testville": {2019: 20, 2020: 75}, "Aville": {}, "Btown": {}}, patrol)
    assert _found(table) == {}


def test_a_later_gap_does_not_make_a_city_look_policed_by_contract():
    table = _table({"Testville": {2024: 0}, "Aville": {}, "Btown": {}, "Cburg": {}})
    sheriff = _table({"Testville": {}})
    sheriff["reporting_agency"] = "4300"
    assert _found(pd.concat([table, sheriff], ignore_index=True)) == {2024: ("short", 0.0)}


def _config(flagged="leave_out"):
    from types import SimpleNamespace

    return SimpleNamespace(
        crs="EPSG:3310", first_year=2015, flagged_years=flagged, city="Testville"
    )


def test_flagged_years_stops_when_the_table_cannot_judge(monkeypatch, tmp_path):
    import pytest

    from bike_safety_ca.checks import before_after, reporting

    # One city under three police codes: departments enough, but no neighbour to compare.
    table = _table({"Testville": {2024: 30}})
    table["reporting_agency"] = ["4301", "4302", "4303"] * (len(table) // 3) + ["4301"] * (
        len(table) % 3
    )
    monkeypatch.setattr(reporting, "load", lambda *a, **k: table)
    with pytest.raises(SystemExit, match="fewer than two neighbouring cities"):
        before_after.flagged_years(tmp_path, _config())


def test_flagged_years_kept_by_the_city_are_none_in_every_tool(monkeypatch, tmp_path):
    from bike_safety_ca.checks import before_after, reporting

    def refuse(*a, **k):
        raise AssertionError("keep needs no table")

    monkeypatch.setattr(reporting, "load", refuse)
    assert before_after.flagged_years(tmp_path, _config("keep")) == set()
    # rough_change's --keep-flagged likewise, whatever the city's setting (SYP-08).
    assert before_after.flagged_years(tmp_path, _config(), keep=True) == set()


def test_no_part_year_without_a_highway_patrol_level_to_compare():
    # Records end mid-July 2026; the Highway Patrol files only in June, so its January to
    # June base is all June and some years' same months hold none.  2025 is short; 2026's
    # dip beside it needs a Highway Patrol level that held up, and has none for the months.
    names = ("Testville", "Aville", "Btown")
    table = _spread(_table({name: dict.fromkeys(YEARS, 240) for name in names}))
    mine = table.CITY.eq("Testville") & table.year.eq(2025)
    table = table.drop(table.index[mine][: 240 - 24])
    patrol = _table({}, {"Testville": dict.fromkeys(YEARS, 50)})
    patrol["collision_date"] = pd.to_datetime(patrol.year.astype(str) + "-08-01")
    patrol["injury_crash"] = True
    both = pd.concat([table, patrol], ignore_index=True)
    both = both[both.collision_date.lt("2026-07-16")]
    dip = both.CITY.eq("Testville") & both.year.eq(2026) & both.reporting_agency.eq("1234")
    both = both.drop(both.index[dip][: int(dip.sum() * 0.3)])
    assert _found(both) == {2025: ("short", 0.1)}


def test_the_tools_say_when_reporting_years_were_not_assessed():
    from bike_safety_ca.checks.before_after import reporting_assessed

    assert reporting_assessed(_config("keep")) == "not assessed (flagged years kept)"
    assert reporting_assessed(_config(), keep=True) == "not assessed (flagged years kept)"
    assert reporting_assessed(_config()) == "flagged years left out"


def test_los_angeles_keeps_its_flagged_years():
    from pathlib import Path

    from bike_safety_ca.config import load

    config = load(Path("config/held_back/selection/los_angeles.yaml"))
    assert config.flagged_years == "keep"
