"""Years a city's police reports run short of its neighbours' trend, from made-up tables."""

import pandas as pd

from bike_safety_ca.checks.reporting import SHORT_COLUMNS, short_caution, short_years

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
        "Police crash reporting in Testville was flagged as unusual in 2015 to 2016 (nearly"
        " all of the city police's crash reports there appear to be missing from the state"
        " records) and 2022 (perhaps half or more), and partly short in 2021, so crash"
        " counts for those years are at least the numbers shown."
    )


def test_caution_with_partly_short_years_alone_and_none():
    assert short_caution(_years([]), "Testville") is None
    assert short_caution(_years([(2021, 0.7, "part")]), "Testville") == (
        "Police crash reporting in Testville was flagged as unusual: partly short in 2021,"
        " so crash counts for those years are at least the numbers shown."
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
        "Police crash reporting in Testville was flagged as unusual in 2024 (perhaps half"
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
