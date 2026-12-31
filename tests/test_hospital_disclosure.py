"""Whether a printed page gives away a hidden count, on made-up figures."""

import pandas as pd
import pytest

from bike_safety_ca.hospital import disclosure
from bike_safety_ca.hospital.disclosure import NOT_LESS, Link, Table


def _table(*rows: tuple[str, str, float | None]) -> Table:
    """Cells of (age, sex, count); a count of None is hidden."""
    cells = pd.DataFrame(
        [
            {"age": a, "sex": s, "low": n or 1, "high": n or 10, "hidden": n is None}
            for a, s, n in rows
        ]
    )
    return Table(cells, ["age", "sex"])


SEXES = _table(("young", "Female", None), ("young", "Male", 40), ("old", "Female", 30))
LINK = [Link("total", "sexes", ["age"])]


def test_an_exact_total_beside_the_other_part_gives_a_hidden_count_away() -> None:
    total = _table(("young", "", 45), ("old", "", 30))
    assert disclosure.narrowed({"total": total, "sexes": SEXES}, LINK) == {"sexes": 1}
    assert disclosure.narrowed({"sexes": SEXES}, LINK) == {}
    with pytest.raises(ValueError, match="narrow 1 hidden counts"):
        disclosure.refuse({"sexes": 1})


def test_fewer_than_five_possible_values_is_too_few() -> None:
    link = [Link("sexes", "total", ["age"], NOT_LESS)]
    for total, cells in ((46, 0), (47, 1)):  # at least 6, so 6 to 10; at least 7, so 7 to 10
        tables = {"total": _table(("young", "", total), ("old", "", 30)), "sexes": SEXES}
        assert sum(disclosure.narrowed(tables, link).values()) == cells


def test_a_sum_over_ages_says_less_than_each_age() -> None:
    rows = [("young", "Female", None), ("old", "Female", None), ("young", "Male", 40)]
    cells = _table(*rows, ("old", "Male", 30)).cells
    total = _table(("young", "", 45), ("old", "", 35))
    for by, narrow in ((["age", "sex"], {"sexes": 2}), (["sex"], {})):
        assert disclosure.narrowed({"total": total, "sexes": Table(cells, by)}, LINK) == narrow


def test_two_hidden_counts_are_narrowed_only_by_an_extreme_sum() -> None:
    both = _table(("young", "Female", None), ("young", "Male", None))
    for total, cells in ((11, 0), (18, 2)):
        tables = {"total": _table(("young", "", total)), "sexes": both}
        assert sum(disclosure.narrowed(tables, LINK).values()) == cells


def test_tables_that_contradict_each_other_are_refused() -> None:
    with pytest.raises(ValueError, match="contradict"):
        disclosure.narrowed({"total": _table(("young", "", 90)), "sexes": SEXES}, LINK)


def _yearly(*rows: tuple[int, bool, bool, int | None]) -> Table:
    """Injuries as (year, e-bike, vehicle, count); a count of None is hidden."""
    return Table(
        pd.DataFrame(
            [
                {"year": y, "ebike": e, "vehicle": v, "low": n or 1, "high": n or 10}
                | {"hidden": n is None, "period": "report"}
                for y, e, v, n in rows
            ]
        ),
        ["year", "period", "ebike", "vehicle"],
    )


def _visits(*rows: tuple[int, str, int | None]) -> Table:
    """Visits as (year, age, count); a count of None is hidden."""
    return Table(
        pd.DataFrame(
            [
                {"year": y, "broad": a, "low": n or 1, "high": n or 10}
                | {"hidden": n is None, "period": "report"}
                for y, a, n in rows
            ]
        ),
        ["year", "period", "broad"],
    )


def test_one_years_visits_are_a_floor_that_another_years_injuries_cannot_hide() -> None:
    # 2023: 30 e-bike injuries and a hidden ordinary-bike count, beside 37 visits.
    coded = _yearly(
        (2023, True, True, 30), (2023, False, True, None),
        (2024, True, True, 40), (2024, False, True, 30),
    )  # fmt: skip
    tables = {"trend_bike_cause_mech_year": coded}
    tables["trend_total_year_age"] = _visits((2023, "old", 37), (2024, "old", 50))
    assert disclosure.narrowed(tables, disclosure.LINKS) == {"trend_bike_cause_mech_year": 1}
    tables["trend_total_year_age"] = _visits((2023, "old", 31), (2024, "old", 50))
    assert disclosure.narrowed(tables, disclosure.LINKS) == {}


def _marked(rows: list[dict], by: list[str]) -> Table:
    cells = pd.DataFrame(rows).assign(period="report")
    cells["hidden"] = cells.n.isna()
    cells["low"], cells["high"] = cells.n.fillna(1), cells.n.fillna(10)
    return Table(cells.drop(columns="n"), by)


def test_each_sexs_visits_bind_its_own_injuries() -> None:
    """Pooled, the men's injuries hide that the women's visits need every hidden case."""
    ages, sexes, kinds = ("young", "old"), {"Female": (20, None), "Male": (40, 30)}, (True, False)
    tables = {
        "total_age_groups": _marked([{"age": a, "n": 60} for a in ages], ["age"]),
        "total_age_sex": _marked(
            [{"age": a, "sex": s, "n": n} for a in ages for s, (n, _) in sexes.items()],
            ["age", "sex"],
        ),
        "bike_mech_age_sex": _marked(
            [{"age": a, "sex": s, "vehicle": v, "n": n}
             for a in ages for s, (_, n) in sexes.items() for v in kinds],
            ["age", "vehicle"],
        ),
        "bike_cause_mech_age": _marked(
            [{"age": a, "ebike": False, "vehicle": v, "n": 40} for a in ages for v in kinds],
            ["age", "ebike", "vehicle"],
        ),
        "bike_cause_mech_sex": _marked(
            [{"sex": s, "ebike": False, "vehicle": v, "n": n}
             for s, n in (("Female", 20), ("Male", 60)) for v in kinds],
            ["sex", "ebike", "vehicle"],
        ),
    }  # fmt: skip
    assert disclosure.narrowed(tables, disclosure.LINKS) == {"bike_mech_age_sex": 4}
    del tables["total_age_sex"]  # the report without its section by age and sex
    assert disclosure.narrowed(tables, disclosure.LINKS) == {}


@pytest.mark.parametrize(("traffic", "other", "cells"), [(37, 30, 1), (31, 30, 0), (20, 14, 1)])
def test_visits_are_at_least_each_kind_and_at_most_both(
    traffic: int, other: int, cells: int
) -> None:
    kinds = _yearly((2023, False, True, traffic), (2023, False, False, other))
    kinds = Table(kinds.cells.drop(columns="ebike"), ["year", "period", "vehicle"])
    visits = _visits((2023, "young", None), (2023, "old", 30))
    tables = {"bike yearly": kinds, "trend_total_year_age": visits}
    found = disclosure.narrowed(tables, disclosure.WALKING)
    assert sum(found.values()) == cells


@pytest.mark.parametrize(("traffic", "cells"), [(47, 1), (41, 0)])
def test_visits_at_an_age_are_at_least_its_traffic_injuries(traffic: int, cells: int) -> None:
    kinds = pd.DataFrame({"age": "young", "vehicle": [True, False], "low": [traffic, 20]})
    kinds = kinds.assign(high=kinds.low, hidden=False)
    sexes = SEXES.cells[SEXES.cells.age.eq("young")].assign(broad="young", period="report")
    tables = {
        "bike_mech_age_sex": Table(kinds, ["age", "vehicle"]),
        "total_age_sex": Table(sexes, ["age", "sex", "broad", "period"]),
    }
    links = [link for link in disclosure.LINKS if "sex" not in link.by]  # kinds has none
    assert sum(disclosure.narrowed(tables, links).values()) == cells
