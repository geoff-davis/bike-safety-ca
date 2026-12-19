"""The calibration check, on made-up counts only."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bike_safety_ca import CAR, CYCLISTS
from bike_safety_ca.checks import calibration
from bike_safety_ca.checks.calibration import FIRST, SECOND, check, summary
from bike_safety_ca.model import crash_history


def slow(test: Callable[[], None]) -> Callable[[], None]:
    """Four made-up cities fitted twice each: about half a minute."""
    return pytest.mark.slow(pytest.mark.timeout(600)(test))


@slow
def test_the_true_spread_forecasts_listed_corners_right_and_a_power_of_1_over_promises() -> None:
    # The made-up cities' true rates spread with power 1.4.  Fitted at that power,
    # the listed corners' later crashes match the forecast in every group; at a
    # power of 1 (the ranking's until #445) the corners listed on two crashes come in
    # well under it and the busiest over it.  One city's two-crash group is a few dozen to a few
    # hundred corners and moves a lot by chance, so four are added up.
    cities = [calibration.made_up_city(seed=seed) for seed in range(4)]
    true = summary(
        pd.concat([check(a, b, streets, spread_power=1.4) for a, b, streets in cities]),
        "observed",
    )["later / forecast"]
    assert true["all"] == pytest.approx(1.0, abs=0.03)
    assert true["3–4"] == pytest.approx(1.0, abs=0.05)
    assert true["5+"] == pytest.approx(1.0, abs=0.05)
    assert true["2"] == pytest.approx(1.0, abs=0.12)

    at_1 = summary(
        pd.concat([check(a, b, streets, spread_power=1.0) for a, b, streets in cities]),
        "observed",
    )["later / forecast"]
    assert at_1["2"] < 0.85
    assert at_1["2"] < true["2"] - 0.1
    assert at_1["5+"] > 1.04


def _small_city() -> tuple[
    tuple[pd.Series, pd.Series], tuple[pd.Series, pd.Series], dict[int, frozenset[str]]
]:
    return calibration.made_up_city(seed=2, size=60)


def test_nothing_from_the_forecast_half_but_its_total_touches_the_fit() -> None:
    first, second, streets = _small_city()
    rows = check(first, second, streets)
    assert set(rows.direction) == {FIRST, SECOND}

    # The second half's crashes moved between corners, its total kept: the first
    # half's listed corners, backgrounds and forecasts are the same, only the
    # later crashes change.  (The split itself is fixed by the years alone:
    # test_processed_folder checks that through ``city_halves``.)
    rng = np.random.default_rng(5)
    bike_b, car_b = second
    moved = (
        pd.Series(rng.permutation(bike_b.to_numpy()), bike_b.index),
        pd.Series(rng.permutation(car_b.to_numpy()), car_b.index),
    )
    again = check(first, moved, streets)
    before, after = rows[rows.direction == FIRST], again[again.direction == FIRST]
    pd.testing.assert_index_equal(before.index, after.index)
    for column in ("observed", "background", "forecast"):
        pd.testing.assert_series_equal(before[column], after[column])
    assert not before.later.equals(after.later)
    assert after.later.equals(moved[0].reindex(after.index).astype(float))


def test_the_forecast_is_scaled_by_the_other_halfs_total() -> None:
    first, second, streets = _small_city()
    bike_b, car_b = second
    rows = check(first, second, streets)
    doubled = check(first, (bike_b * 2, car_b), streets)
    one, two = rows[rows.direction == FIRST], doubled[doubled.direction == FIRST]
    pd.testing.assert_series_equal(two.forecast, one.forecast * 2)


def test_only_corners_a_list_may_hold_are_followed() -> None:
    first, second, streets = _small_city()
    everyone = check(first, second, streets)
    half = first[0].index[: len(first[0]) // 2]
    some = check(first, second, streets, listable=half)
    assert set(some.index) <= set(half)
    assert len(some) == int(everyone.index.isin(half).sum())


def test_a_half_too_small_to_fit_is_left_out() -> None:
    first, second, streets = _small_city()
    bike = pd.Series(0, first[0].index)
    bike.iloc[:50] = 1  # 50 bike crashes, under the model's floor
    few = (bike, first[1])
    rows = check(few, second, streets)
    assert set(rows.direction) == {SECOND}
    assert rows.attrs["fitted"] == [SECOND]
    none = check(few, few, streets, name="made-up")
    assert none.empty and none.attrs["fitted"] == []
    assert summary(none, "observed").loc["all", "corners"] == 0


def test_groups_follow_crashes_at_listing_and_background_bands() -> None:
    rows = pd.DataFrame(
        {
            "direction": FIRST,
            "observed": [2, 3, 4, 5, 9, 2],
            "background": [0.1, 0.5, 1.0, 2.0, 4.0, 3.99],
            "forecast": [1.0, 2.0, 2.0, 3.0, 6.0, 2.0],
            "later": [0.0, 1.0, 3.0, 3.0, 9.0, 2.0],
        }
    )
    counts = summary(rows, "observed")
    assert counts.index.tolist() == ["2", "3–4", "5+", "all"]
    assert counts.corners.tolist() == [2, 2, 2, 6]
    assert counts.later.tolist() == [2.0, 4.0, 12.0, 18.0]
    assert counts.loc["2", "later / forecast"] == pytest.approx(2 / 3)
    assert counts.loc["all", "later / forecast"] == pytest.approx(18 / 16)

    bands = summary(rows, "background")
    # Each band holds its lower bound, not its upper one.
    assert bands.corners.tolist() == [1, 1, 1, 2, 1, 6]
    assert bands.loc["4 or more", "later"] == 9.0
    assert bands.loc["2–4", "later"] == 5.0
    # A band with no corner shows none, and no ratio.
    empty = summary(rows[rows.background < 1], "background")
    assert empty.loc["4 or more", "corners"] == 0
    assert pd.isna(empty.loc["4 or more", "later / forecast"])


def test_respread_keeps_the_means_and_finds_the_true_alpha() -> None:
    rng = np.random.default_rng(1)
    mean = pd.Series(np.exp(rng.normal(-0.5, 1.0, 40000)))
    shape = mean**0.6 / 0.6  # spread power 1.4, alpha 0.6
    count = pd.Series(rng.poisson(rng.gamma(shape, mean / shape)), dtype=float)
    fit = {
        "sites": pd.DataFrame(
            {"observed": count, "predicted": mean, "prior_shape": mean, "eb": mean}
        ),
        "spread_power": 1.0,
        "alpha": 1.0,
    }
    again = calibration.respread(fit, 1.4)
    assert again["alpha"] == pytest.approx(0.6, rel=0.08)
    assert again["spread_power"] == 1.4
    pd.testing.assert_series_equal(again["sites"].predicted, mean, check_names=False)
    assert again["sites"].prior_shape.to_numpy() == pytest.approx(
        mean.to_numpy() ** 0.6 / again["alpha"]
    )


def test_refit_fits_the_means_at_the_spread_power_too() -> None:
    # Since the ranking fits its means at a power of 1 (#445), --refit has to ask
    # for the single-power fit by name, or it would run the ranking's own fit.
    (bike, car), _, streets = _small_city()
    refit, _ = calibration.fit_half(bike, car, streets, spread_power=1.4, refit=True)
    joint = crash_history.rank_intersections(bike, car, streets, spread_power=1.4, mean_power=None)[
        "fit"
    ]
    own, _ = calibration.fit_half(bike, car, streets)
    assert refit is not None and joint is not None and own is not None
    pd.testing.assert_series_equal(refit["sites"].predicted, joint["sites"].predicted)
    gap = (refit["sites"].predicted - own["sites"].predicted).abs().max()
    assert gap > 0.01


def test_the_processed_folder_is_found_from_the_output_folders_name(tmp_path: Path) -> None:
    processed = tmp_path / "processed"
    for name in ("oakland_border", "los_altos", "palo_alto_placed2"):
        (processed / name).mkdir(parents=True)
    find = calibration.processed_folder
    assert find(Path("output/oakland_border_share_watch_2026-12-18"), processed).name == (
        "oakland_border"
    )
    assert find(Path("output/los_altos_share_watch_2026-12-18"), processed).name == "los_altos"
    assert find(Path("output/palo_alto_placed2_r3"), processed).name == "palo_alto_placed2"
    with pytest.raises(FileNotFoundError):
        find(Path("output/fremont_border_r3_watch_2026-12-18"), processed)


def test_a_fit_that_fails_says_why(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    first, second, streets = _small_city()

    def broken(*args: object, **kwargs: object) -> dict[str, object]:
        return {"fit": None, "reason": "fit failed: did not converge"}

    monkeypatch.setattr(crash_history, "rank_intersections", broken)
    with caplog.at_level(logging.WARNING):
        rows = check(first, second, streets, name="made-up")
    assert rows.empty
    assert "made-up, first half → second: listing half not fitted (fit failed" in caplog.text


def test_a_corner_is_listed_from_the_chance_rounded_as_the_ranking_records_it() -> None:
    # Find the prior shape that puts a corner with three crashes just under 0.90:
    # 0.89996 rounds to 0.9000 in the ranking file, which lists it.
    def chance(shape: float) -> float:
        sites = pd.DataFrame(
            {"observed": [3.0], "predicted": [1.0], "prior_shape": [shape], "eb": [1.0]}
        )
        return float(crash_history.chance_above(sites).iloc[0])

    low, high = 0.01, 100.0  # chance falls as the shape grows
    for _ in range(200):
        middle = (low + high) / 2
        low, high = (middle, high) if chance(middle) > 0.89996 else (low, middle)
    sites = pd.DataFrame(
        {"observed": [3.0, 3.0], "predicted": [1.0, 1.0], "prior_shape": [low, high * 1.05]},
        index=["just under", "under"],
    )
    sites["eb"] = 1.0
    raw = crash_history.chance_above(sites)
    assert 0.89995 <= raw["just under"] < 0.9
    assert raw["under"] < 0.89995
    chosen = calibration.listed(sites, sites.index)
    assert chosen.tolist() == [True, False]
    assert not calibration.listed(sites, ["under"]).any()


def test_count_differences_counts_corners_missing_from_either_table() -> None:
    differ = calibration.count_differences
    same = pd.Series({0: 2, 1: 9})
    assert differ(same, same) == 0
    assert differ(pd.Series({0: 2}), same) == 1  # only the ranking has corner 1
    assert differ(same, pd.Series({0: 2})) == 1  # only the rebuilt counts have it
    assert differ(pd.Series({0: 3, 1: 9}), same) == 1
    assert differ(pd.Series({0: 3, 2: 1}), same) == 3


def test_the_split_is_fixed_by_the_years_alone() -> None:
    index = pd.Index([0, 1])
    hits = pd.DataFrame(
        {
            "site": [0, 0, 1, 1, 1],
            "year": [2015, 2019, 2020, 2024, 2026],
            "group": [CYCLISTS[0], CAR, CYCLISTS[0], CYCLISTS[0], CAR],
        }
    )
    (bike_a, car_a), (bike_b, car_b), middle = calibration.split(hits, index, (2015, 2024))
    assert middle == 2019
    assert bike_a.tolist() == [1, 0] and car_a.tolist() == [1, 0]
    # The 2026 car crash is outside the years and is left out, moving nothing.
    assert bike_b.tolist() == [0, 2] and car_b.tolist() == [0, 0]
    again = calibration.split(hits.iloc[:-1], index, (2015, 2024))
    assert again[2] == middle


def test_the_interval_draws_whole_cities(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = pd.DataFrame(
        {
            "direction": FIRST,
            "observed": [2, 2, 2, 2],
            "background": [0.1, 0.1, 0.1, 0.1],
            "forecast": [1.0, 1.0, 1.0, 1.0],
            "later": [0.0, 0.0, 2.0, 2.0],
            "city": ["a", "a", "b", "b"],
        }
    )
    monkeypatch.setattr(calibration, "MIN_CITIES", 2)
    bounds = calibration.interval(rows, "observed", draws=500)
    # Each draw is two cities: both a (0), both b (2) or one of each (1).
    assert bounds.loc["2", "low"] == 0.0 and bounds.loc["2", "high"] == 2.0
    assert pd.isna(bounds.loc["3–4", "low"])
    # With corners in only one city a group gets no interval.
    alone = calibration.interval(rows[rows.city.eq("a")].assign(city=["a", "a"]), "observed")
    assert pd.isna(alone.loc["2", "low"])
    assert calibration.distinct(rows) == 4
    assert calibration.distinct(pd.concat([rows, rows.assign(direction=SECOND)])) == 4


def test_a_city_with_no_listings_is_still_drawn() -> None:
    rows = pd.DataFrame(
        {
            "direction": FIRST,
            "observed": [2, 2],
            "background": [0.1, 0.1],
            "forecast": [1.0, 1.0],
            "later": [0.0, 2.0],
            "city": ["a", "b"],
        }
    )
    # Drawn from a and b alone, a draw's ratio is 0, 1 or 2.  With c, which listed
    # nothing, each draw picks three cities, and (a, a, b) gives 2 / 3.
    two, _, _ = calibration._draws(rows, "observed", None, 500, 0)
    three, _, _ = calibration._draws(rows, "observed", ["a", "b", "c"], 500, 0)
    assert set(np.unique(two[:, 0])) <= {0.0, 1.0, 2.0}
    assert np.isclose(three[:, 0], 2 / 3).any()
    with pytest.raises(ValueError, match="not in the roster"):
        calibration.interval(rows, "observed", ["a"])
    # The printed report names how many cities each draw uses.
    assert "city-block draws of 3 cities" in calibration.report(rows, ["a", "b", "c"])
