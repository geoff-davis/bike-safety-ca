"""The held-out check of the corners with unusually many crashes, on made-up figures."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import pytest

from bike_safety_ca import ADULT
from bike_safety_ca.checks import unusual_final as check
from bike_safety_ca.model import crash_history


def _party(number: int, vehicle: str, direction: str, move: str) -> dict[str, Any]:
    return {
        "CASE_ID": 1,
        "PARTY_NUMBER": number,
        "PARTY_TYPE": "1",
        "STWD_VEHICLE_TYPE": vehicle,
        "DIR_OF_TRAVEL": direction,
        "MOVE_PRE_ACC": move,
        "AT_FAULT": "N",
        "PARTY_AGE": 30,
    }


def test_groups_read_the_chance_as_the_ranking_file_rounds_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Python's round gives 0.8999 for the second; pandas, as the file is written, 0.9.
    chance = pd.Series([0.89996, 0.8999499999999999, 0.89994, 0.95])
    monkeypatch.setattr(crash_history, "chance_above", lambda sites: chance)
    sites = pd.DataFrame({"observed": [2, 2, 2, 1]})
    found = check.groups(sites)
    assert found[check.LISTED].tolist() == [True, True, False, False]
    assert found[check.ONE].tolist() == [False, False, False, True]
    assert found[check.OTHER].tolist() == [False, False, True, False]


def test_a_crash_is_usable_with_two_parties_and_their_movements_recorded() -> None:
    bike, car = _party(1, "L", "N", "B"), _party(2, "A", "N", "D")
    usable = check.usable_pattern(pd.DataFrame([bike, car]))
    assert usable.startswith("cyclist going straight;") and "right turn" in usable
    # Not usable: a movement not stated or "other", a missing direction, one party,
    # three parties, or no cyclist.
    for parties in (
        [bike, {**car, "MOVE_PRE_ACC": "-"}],
        [bike, {**car, "MOVE_PRE_ACC": "R"}],
        [{**bike, "DIR_OF_TRAVEL": ""}, car],
        [bike],
        [bike, car, _party(3, "A", "S", "B")],
        [{**bike, "STWD_VEHICLE_TYPE": "A"}, car],
        # A parked party with no recorded movement: the map shows it as parked.
        [bike, {**car, "PARTY_TYPE": "3", "MOVE_PRE_ACC": "-"}],
    ):
        assert check.usable_pattern(pd.DataFrame(parties)) == ""


def test_shuffles_keep_each_corners_crashes_and_count_matches() -> None:
    rng = np.random.default_rng(0)
    sites = np.array([1, 1, 2, 3])
    # One kind of crash only: every shuffle matches as the record does.
    same = np.array(["x"] * 4)
    assert check.shuffle_matches(sites, same, {1: {"x"}}, rng, 50) == (2, 2.0, 2)
    # The listed corner's two later crashes repeat its early kind; the city's other
    # crashes are another kind, so shuffles match less often.
    mixed = np.array(["x", "x", "y", "y"])
    matched, expected, denominator = check.shuffle_matches(sites, mixed, {1: {"x"}}, rng, 2000)
    assert (matched, denominator) == (2, 2) and expected == pytest.approx(1.0, abs=0.1)
    # No included corner: nothing to count.
    assert check.shuffle_matches(sites, mixed, {}, rng, 10) == (0, 0.0, 0)


def test_pooled_ratios_divide_sums_and_say_when_they_cannot() -> None:
    rng = np.random.default_rng(0)
    table = pd.DataFrame({"top": [3.0, 1.0], "bottom": [1.0, 3.0]}, index=["a", "b"])
    units = pd.Series(["u", "v"], index=table.index)
    figure = check.pooled(table, "top", "bottom", units, rng)
    assert figure["value"] == 1.0 and figure["scorable"]  # 4 / 4, not the mean of 3 and 1/3
    assert figure["low"] <= 1.0 <= figure["high"]
    empty = check.pooled(table.assign(bottom=0.0), "top", "bottom", units, rng)
    assert empty == {"value": None, "low": None, "high": None, "left out": 0, "scorable": False}
    # A unit with no denominator is drawn alone in about a quarter of two-unit redraws.
    half = check.pooled(table.assign(bottom=[1.0, 0.0]), "top", "bottom", units, rng)
    assert half["left out"] > 0.2 * check.DRAWS and not half["scorable"]


def _scored_city(listed_later: int, listed_background: float) -> dict[str, Any]:
    row: dict[str, Any] = {"status": "scored"}
    for name in (check.LISTED, check.ONE, check.OTHER):
        row |= {
            f"{name}: corners": 2,
            f"{name}: recorded later": listed_later,
            f"{name}: from background": listed_background,
            f"{name}: from model": float(listed_later),
        }
    return (
        row
        | {
            "serious: recorded later": 1,
            "serious: from background": 0.5,
            "B listed: matches": 2,
            "B listed: expected": 1.0,
            "B listed: denominator": 3,
            "B other: matches": 1,
            "B other: expected": 1.0,
            "B other: denominator": 3,
            "usable early": 4,
            "usable later": 3,
        }
        | {
            f"band {band}: {what}": 1.0
            for band in check.BAND_NAMES
            for what in ("recorded later", "from background", "from model")
        }
    )


def test_the_criteria_pass_on_a_clear_excess_and_need_thirty_cities() -> None:
    rng = np.random.default_rng(0)
    cities = {f"c{i}": _scored_city(6, 2.0) for i in range(30)}
    table = pd.DataFrame.from_dict(cities, orient="index")
    units = pd.Series(table.index, index=table.index)
    found = check.criteria(table, units, rng)
    assert found["verdicts"] == {
        "A1": "pass",
        "A2": "pass",
        "A3": "pass",
        "B1": "pass",
        "C1": "pass",
    }
    assert found["A1 listed, recorded later / from background"]["value"] == 3.0
    # A city whose fit failed is left out, and 29 are too few.
    table.loc["c0", "status"] = "fit failed: no car crashes"
    few = check.criteria(table, units, rng)
    assert few["verdict"] == "unscorable: fewer than 30 cities"
    # What is reported without criteria is reported all the same.
    assert few["reported"]["B other, pooled difference"]["value"] == 0.0
    assert few["reported"]["A bands"]["over 4"]["recorded later"] == 29.0


def test_a_planned_city_without_inputs_or_a_unit_stops_the_run() -> None:
    assert check.unready(["a", "b"], ["a", "b"], {}, {"a": "u", "b": "u"}) == ""
    said = check.unready(["a", "b"], ["a"], {"b": "no crash table"}, {"a": "u"})
    assert "missing {'b': 'no crash table'}" in said and "no unit ['b']" in said


def test_no_excess_fails_and_too_few_eligible_cities_cannot_be_scored() -> None:
    rng = np.random.default_rng(0)
    cities = {f"c{i}": _scored_city(2, 2.0) for i in range(30)}
    table = pd.DataFrame.from_dict(cities, orient="index")
    units = pd.Series(table.index, index=table.index)
    verdicts = check.criteria(table, units, rng)["verdicts"]
    assert verdicts["A1"] == "fail" and verdicts["A3"] == "fail"
    # Under 2 later crashes from background at the listed corners: no city is eligible.
    verdicts = check.criteria(table.assign(**{"listed: from background": 1.0}), units, rng)[
        "verdicts"
    ]
    assert verdicts["A3"] == "unscorable"


def test_the_predictive_draws_centre_on_their_own_figures() -> None:
    rng = np.random.default_rng(0)
    corners = pd.DataFrame(
        {
            "shape": [3.0, 5.0],
            "rate": [1.5, 1.25],
            "prior shape": [1.0, 1.0],
            "background": [1.0, 4.0],
            "k": [1.0, 1.0],
            "b": [0.5, 0.5],
            "later": [2, 4],
        }
    )
    found = check.predictive([corners], rng)
    low, middle, high = found["model draws: 5th, 50th, 95th"]
    assert low < middle < high and middle == pytest.approx(2.0 + 4.0, abs=1.0)  # 3/1.5 + 5/1.25
    assert found["background draws: 5th, 50th, 95th"][1] < middle
    assert found["recorded later"] == 6 and found["share above background later"] == 1.0
    assert check.predictive([], rng) == {"scorable": False}


def test_a_city_contributes_its_groups_serious_crashes_and_patterns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Three corners: corner 1 has two early crashes of one kind and two later of the
    # same kind; corners 2 and 3 have one early crash each.
    hits = pd.DataFrame(
        {
            "site": [1, 1, 2, 3, 1, 1, 2],
            "year": [2018, 2019, 2019, 2019, 2022, 2023, 2023],
            "group": [ADULT] * 7,
            "COLLISION_SEVERITY": ["4", "4", "4", "4", "2", "4", "4"],
        },
        index=pd.Index([str(i) for i in range(7)], name="merged_id"),
    )
    table = pd.DataFrame(
        {
            "observed": [2, 1, 1],
            "predicted": [0.5, 1.0, 1.0],
            "eb": [1.5, 1.0, 0.8],
            "prior_shape": [1.0, 1.0, 1.0],
        },
        index=[1, 2, 3],
    )
    monkeypatch.setattr(
        crash_history,
        "rank_intersections",
        lambda *args, **kwargs: {"fit": {"sites": table}, "reason": None},
    )
    monkeypatch.setattr(
        crash_history, "chance_above", lambda sites: pd.Series([0.95, 0.5, 0.5], index=sites.index)
    )
    labels = pd.Series(
        ["p", "p", "q", "", "p", "p", "q"], index=[str(i) for i in range(7)], dtype="string"
    )
    parts = check.city_parts(hits, [1, 2, 3], {}, labels, np.random.default_rng(0))
    assert parts["status"] == "scored" and parts["later crashes"] == 3
    assert parts["listed: corners"] == 1 and parts["listed: recorded later"] == 2
    # Later total 3 spread by the backgrounds (0.5 of 2.5) and by the estimates (1.5 of 3.3).
    assert parts["listed: from background"] == pytest.approx(3 * 0.5 / 2.5)
    assert parts["listed: from model"] == pytest.approx(3 * 1.5 / 3.3)
    assert parts["serious: recorded later"] == 1
    assert parts["serious: from background"] == pytest.approx(1 * 0.5 / 2.5)
    assert parts["usable early"] == 3 and parts["usable later"] == 3
    assert (parts["B listed: matches"], parts["B listed: denominator"]) == (2, 2)
    assert len(parts["D"]) == 1 and parts["D"]["later"].tolist() == [2]


def test_a_city_whose_fit_fails_says_why(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        crash_history,
        "rank_intersections",
        lambda *args, **kwargs: {"fit": None, "reason": "the fit did not converge"},
    )
    hits = pd.DataFrame(
        {
            "site": [1] * 120,
            "year": [2019] * 120,
            "group": [ADULT] * 120,
            "COLLISION_SEVERITY": ["4"] * 120,
        }
    )
    parts = check.city_parts(hits, [1], {}, pd.Series(dtype="string"), np.random.default_rng(0))
    assert parts == {"training crashes": 120, "status": "fit failed: the fit did not converge"}


def test_units_must_agree_and_no_city_fits_is_unscorable() -> None:
    named = pd.DataFrame({"city": ["a", "a", "b", "c", "c"], "unit": ["u", "u", " ", "v", "w"]})
    units, clash = check.read_units(named)
    assert units["a"] == "u" and "b" not in units  # a blank unit is none
    assert clash == "cities with more than one unit: ['c']"
    assert "no unit ['b']" in check.unready(["a", "b"], ["a", "b"], {}, units)
    # Every city too small or failed: no group columns at all, and nothing to score.
    table = pd.DataFrame.from_dict(
        {"a": {"training crashes": 50, "status": "too few crashes"}}, orient="index"
    )
    found = check.criteria(table, pd.Series({"a": "u"}), np.random.default_rng(0))
    assert found == {"scored cities": 0, "verdict": "unscorable: fewer than 30 cities"}
