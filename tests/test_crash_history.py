from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from bike_safety_ca.model.crash_history import (
    fit_history_model,
    fit_shape,
    fit_street_model,
    forecast,
    gamma_blend,
    rank_score,
    respread,
    same_street_mean,
    shrink_to_street_mean,
    street_blend_score,
    street_length_average,
    top_capture,
    top_share,
)


def test_same_street_mean_leaves_out_the_intersection_itself() -> None:
    values = pd.Series([4.0, 2.0, 0.0, 6.0], index=[1, 2, 3, 4])
    streets = {1: {"MAIN"}, 2: {"MAIN", "OAK"}, 3: {"MAIN"}, 4: {"OAK"}}
    mean = same_street_mean(values, streets)
    assert mean[1] == pytest.approx((2 + 0) / 2)
    assert mean[3] == pytest.approx((4 + 2) / 2)
    # on two streets: the mean of the others on Main plus the mean of the others on Oak
    assert mean[2] == pytest.approx((4 + 0) / 2 + 6)
    assert mean[4] == pytest.approx(2)


def test_same_street_mean_is_zero_without_neighbours() -> None:
    values = pd.Series([3.0, 5.0], index=[1, 2])
    mean = same_street_mean(values, {1: {"LONELY"}, 2: set()})
    assert mean.tolist() == [0.0, 0.0]


def _synthetic(n_streets: int = 300, per_street: int = 12) -> tuple[pd.Series, pd.Series, dict]:
    rng = np.random.default_rng(11)
    street = np.repeat(np.arange(n_streets), per_street)
    hazard = np.repeat(rng.lognormal(0, 0.8, n_streets), per_street)  # shared along a street
    car = rng.poisson(3 * hazard * rng.lognormal(0, 0.5, street.size))
    bike = rng.poisson(0.15 * hazard * (1 + car) ** 0.5)
    index = pd.RangeIndex(street.size)
    streets = {i: {f"S{s}"} for i, s in zip(index, street, strict=True)}
    return pd.Series(bike, index=index), pd.Series(car, index=index), streets


def test_fit_finds_that_car_crashes_and_the_street_both_matter() -> None:
    bike, car, streets = _synthetic()
    fit = fit_history_model(bike, car, streets)
    assert set(fit["powers"].index) == {"car", "street_bike", "street_car"}
    assert fit["powers"]["car"] > 0.2
    assert fit["powers"]["street_bike"] > 0.2
    assert fit["k"] > 0
    sites = fit["sites"]
    # the blend sits between the prediction and the intersection's own count
    low, high = (
        sites[["observed", "predicted"]].min(axis=1),
        sites[["observed", "predicted"]].max(axis=1),
    )
    assert ((sites.eb >= low - 1e-9) & (sites.eb <= high + 1e-9)).all()


def test_fit_recovers_a_street_effect_better_than_the_count_alone() -> None:
    # The later crashes are drawn from the observed street means, so this
    # checks that the fit picks up a street effect put there by hand.  The
    # made-up city in test_synthetic_holdout.py tests prediction from true rates.
    bike, car, streets = _synthetic()
    rng = np.random.default_rng(12)
    later = pd.Series(
        rng.poisson(bike.groupby(pd.Series(streets).map(min)).transform("mean")), index=bike.index
    )
    fitted = rank_score(fit_history_model(bike, car, streets)["sites"].eb, later)
    assert fitted > rank_score(bike.astype(float), later)
    assert fitted > 0.6


def test_rank_score_counts_ties_as_half() -> None:
    later = pd.Series([1, 0, 0, 1])
    assert rank_score(pd.Series([4.0, 1.0, 2.0, 3.0]), later) == pytest.approx(1.0)
    assert rank_score(pd.Series([1.0, 4.0, 3.0, 2.0]), later) == pytest.approx(0.0)
    # one of the four hit/miss pairs is in the right order
    assert rank_score(pd.Series([1.0, 4.0, 3.0, 3.5]), later) == pytest.approx(0.25)
    assert rank_score(pd.Series([1.0, 1.0, 1.0, 1.0]), later) == pytest.approx(0.5)
    assert np.isnan(rank_score(pd.Series([1.0, 2.0]), pd.Series([0, 0])))


def test_top_share_splits_places_among_ties_at_the_cut() -> None:
    score = pd.Series([5.0, 3.0, 3.0, 1.0])
    later = pd.Series([2, 4, 0, 9])
    assert top_share(score, later, 1) == pytest.approx(2)
    # one place left for two tied sites: half of their four crashes
    assert top_share(score, later, 2) == pytest.approx(2 + 4 / 2)
    assert top_share(score, later, 3) == pytest.approx(6)


def test_shrink_to_street_mean_includes_the_intersection_and_averages_its_streets() -> None:
    values = pd.Series([4.0, 2.0, 0.0, 6.0, 5.0], index=[1, 2, 3, 4, 5])
    streets = {1: {"MAIN"}, 2: {"MAIN", "OAK"}, 3: {"MAIN"}, 4: {"OAK"}, 5: set()}
    # Main averages (4 + 2 + 0) / 3 = 2 and Oak (2 + 6) / 2 = 4
    shrunk = shrink_to_street_mean(values, streets, weight=1.0)
    assert shrunk[1] == pytest.approx((4 + 2) / 2)
    assert shrunk[2] == pytest.approx((2 + (2 + 4) / 2) / 2)
    assert shrunk[4] == pytest.approx((6 + 4) / 2)
    assert shrunk[5] == pytest.approx(5.0)  # no named street: unchanged
    assert shrink_to_street_mean(values, streets, weight=0.0).tolist() == values.tolist()
    heavy = shrink_to_street_mean(values, streets, weight=3.0)
    assert heavy[1] == pytest.approx((4 + 3 * 2) / 4)


def test_street_blend_score_multiplies_the_two_blended_counts() -> None:
    bike = pd.Series([1.0, 0.0, 0.0], index=[1, 2, 3])
    car = pd.Series([3.0, 3.0, 0.0], index=[1, 2, 3])
    streets = {1: {"MAIN"}, 2: {"MAIN"}, 3: {"ELM"}}
    score = street_blend_score(bike, car, streets, bike_weight=1.0, car_weight=0.5)
    assert score[1] == pytest.approx((1 + (1 + 0.5) / 2) * (1 + 3))
    # no bike crash of its own, but it shares a street with one
    assert score[2] == pytest.approx((1 + 0.5 / 2) * (1 + 3))
    assert score[3] == pytest.approx(1.0)
    assert score[1] > score[2] > score[3]


def test_street_length_average_pulls_toward_the_typical_street_of_that_length() -> None:
    values = pd.Series([4.0, 2.0, 0.0, 6.0, 0.0, 2.0, 9.0], index=[1, 2, 3, 4, 5, 6, 7])
    streets = {
        1: {"MAIN"},
        2: {"MAIN", "OAK"},
        3: {"MAIN"},
        4: {"OAK"},
        5: {"ELM"},
        6: {"ELM"},
        7: set(),
    }
    # two street lengths, so the fitted power law passes through both group averages:
    # three-corner streets average 2 per corner, two-corner streets (8 + 2) / 4 = 2.5
    long, short = 2.0, 2.5
    average = street_length_average(values, streets, pseudo=1.0)
    assert average[1] == pytest.approx((2 + 0 + long) / 3)
    assert average[4] == pytest.approx((2 + short) / 2)
    assert average[5] == pytest.approx((2 + short) / 2)
    # on two streets: the sum of the two averages
    assert average[2] == pytest.approx((4 + 0 + long) / 3 + (6 + short) / 2)
    # no named street: the power law carried down to a one-corner street
    power = np.log(long / short) / np.log(3 / 2)
    assert average[7] == pytest.approx(short * 2**-power)
    # a strong pull leaves only the street's length
    heavy = street_length_average(values, streets, pseudo=1e9)
    assert heavy[[1, 3]].tolist() == pytest.approx([long, long], rel=1e-6)
    assert heavy[[4, 5, 6]].tolist() == pytest.approx([short] * 3, rel=1e-6)


def test_gamma_blend_is_a_weighted_average_of_count_and_mean() -> None:
    count, mean = pd.Series([0.0, 3.0, 3.0]), pd.Series([2.0, 2.0, 0.5])
    blend = gamma_blend(count, mean, shape=1.0)
    # shape 1: (1 + count) * mean / (1 + mean)
    assert blend.tolist() == pytest.approx([2 / 3, 8 / 3, 4 / 3])
    weight = 1.0 / (1.0 + mean)
    assert blend.tolist() == pytest.approx((weight * mean + (1 - weight) * count).tolist())
    # a large shape means little spread in rates, so the mean wins
    assert gamma_blend(count, mean, shape=1e6).tolist() == pytest.approx(mean.tolist(), rel=1e-4)


def test_fit_shape_recovers_the_spread_of_rates() -> None:
    rng = np.random.default_rng(5)
    mean = pd.Series(np.full(20000, 2.0))
    count = pd.Series(rng.poisson(rng.gamma(1.5, 2.0 / 1.5, mean.size)))
    assert fit_shape(count, mean) == pytest.approx(1.5, rel=0.15)


def test_street_model_finds_both_terms_and_beats_the_count_alone() -> None:
    bike, car, streets = _synthetic()
    fit = fit_street_model(bike, car, streets)
    assert set(fit["powers"].index) == {"street_bike", "car"}
    assert (fit["powers"] > 0.2).all()
    assert 0.5 <= fit["spread_power"] <= 2.5
    assert fit["alpha"] > 0 and fit["car_shape"] > 0
    sites = fit["sites"]
    low = sites[["observed", "predicted"]].min(axis=1)
    high = sites[["observed", "predicted"]].max(axis=1)
    assert ((sites.eb >= low - 1e-9) & (sites.eb <= high + 1e-9)).all()
    rng = np.random.default_rng(12)
    later = pd.Series(
        rng.poisson(bike.groupby(pd.Series(streets).map(min)).transform("mean")), index=bike.index
    )
    assert rank_score(sites.eb, later) > rank_score(bike.astype(float), later)


def test_street_model_with_a_fixed_spread_power() -> None:
    bike, car, streets = _synthetic()
    free = fit_street_model(bike, car, streets)
    fixed = fit_street_model(bike, car, streets, spread_power=1.0)
    assert fixed["spread_power"] == 1.0
    # power 1: every corner's own count gets the same weight, alpha / (1 + alpha)
    sites, weight = fixed["sites"], fixed["alpha"] / (1 + fixed["alpha"])
    blend = (1 - weight) * sites.predicted + weight * sites.observed
    assert sites.eb.tolist() == pytest.approx(blend.tolist())
    # the fitted power cannot fit worse; it costs one more parameter
    assert free["aic"] <= fixed["aic"] + 2 + 1e-6


def test_forecast_mean_scales_with_the_period_and_variance_exceeds_it() -> None:
    sites = pd.DataFrame(
        {"observed": [0.0, 2.0], "predicted": [0.5, 1.0], "prior_shape": [1.0, 1.0]}
    )
    one = forecast(sites)
    # shape 1: the mean is (1 + observed) / (1 / predicted + 1)
    assert one["mean"].tolist() == pytest.approx([1 / 3, 3 / 2])
    assert one.variance.tolist() == pytest.approx([1 / 3 + 1 / 9, 3 / 2 + 3 / 4])
    half = forecast(sites, ratio=0.5)
    assert half["mean"].tolist() == pytest.approx((one["mean"] / 2).tolist())
    assert (half.variance > half["mean"]).all()


def test_top_share_of_more_sites_than_exist_is_every_later_crash() -> None:
    score = pd.Series([3.0, 1.0, 2.0])
    later = pd.Series([1, 0, 4])
    assert top_share(score, later, 100) == pytest.approx(5)


@pytest.mark.filterwarnings("ignore::RuntimeWarning")
@pytest.mark.filterwarnings("ignore::statsmodels.tools.sm_exceptions.ConvergenceWarning")
@pytest.mark.filterwarnings("ignore::statsmodels.tools.sm_exceptions.HessianInversionWarning")
def test_the_scores_do_not_depend_on_the_order_street_names_are_read_in() -> None:
    """Street names are held in sets, whose order follows Python's hash seed.

    A sum of three or more street averages depends, in its last digits, on the
    order they are added in, so each intersection here is on three streets.
    """
    from bike_safety_ca.model.crash_history import (
        rank_intersections,
        same_street_mean,
        street_blend_score,
    )

    rng = np.random.default_rng(7)
    sites = pd.RangeIndex(600)
    # Made-up network: every intersection on one of 40 avenues, 35 streets and 30 lanes.
    names = {
        site: [f"Avenue {site % 40}", f"Street {site % 35}", f"Lane {site % 30}"] for site in sites
    }
    car = pd.Series(rng.poisson(3 + (sites % 40) / 4), index=sites)
    bike = pd.Series(rng.poisson(0.2 + car / 10), index=sites)

    def scores(streets: dict[int, list[str]]) -> list[bytes]:
        ranked = rank_intersections(bike, car, streets)
        assert ranked["method"] == "street-length model"  # fitted, not the fallback
        return [
            street_blend_score(bike, car, streets).to_numpy().tobytes(),
            ranked["score"].to_numpy().tobytes(),
            same_street_mean(car.astype(float), streets).to_numpy().tobytes(),
        ]

    forwards = scores(names)
    backwards = scores({site: roads[::-1] for site, roads in names.items()})
    rotated = scores({site: roads[1:] + roads[:1] for site, roads in names.items()})
    assert forwards == backwards == rotated


def _one_street() -> tuple[pd.Series, pd.Series, dict]:
    """120 corners on one street: the first optimiser start fails here, the second converges."""
    rng = np.random.default_rng(7)
    bike, car = pd.Series(rng.poisson(1, 120)), pd.Series(rng.poisson(3, 120))
    return bike, car, {site: {"S"} for site in bike.index}


@pytest.mark.filterwarnings("ignore::RuntimeWarning")
@pytest.mark.filterwarnings("ignore::statsmodels.tools.sm_exceptions.SingularMatrixWarning")
def test_a_failed_start_does_not_discard_one_that_converged() -> None:
    bike, car, streets = _one_street()
    fit = fit_street_model(bike, car, streets, spread_power=0.5 + (3 - np.sqrt(5.0)))
    assert np.isfinite(fit["sites"].eb).all()
    # Every corner is on the one street, so the likelihood is nearly flat in the
    # fitted terms and where the search stops depends on the machine: -148.877
    # here, -149.219 on the CI runner under Python 3.12.  The fit that used to be
    # discarded is what is tested, not that value, so the tolerance covers both.
    assert fit["log_likelihood"] == pytest.approx(-148.877, abs=0.5)


@pytest.mark.parametrize(
    ("attempts", "kept"),
    [
        ([(False, np.nan), (True, 9.0)], 9.0),  # a failed start with no value
        ([(False, 3.0), (True, 9.0)], 9.0),  # a failed start that stopped lower
        ([(True, 9.0), (True, 4.0)], 4.0),  # both converged: the lower one
        ([(True, np.inf), (True, 9.0)], 9.0),
        ([(False, 3.0), (False, np.nan)], None),  # neither usable: the fit fails
    ],
)
def test_the_fit_is_chosen_among_the_starts_that_converged(
    monkeypatch: pytest.MonkeyPatch, attempts: list[tuple[bool, float]], kept: float | None
) -> None:
    from types import SimpleNamespace

    from bike_safety_ca.model import crash_history

    queue = iter(attempts)

    def stub(loss: object, start: np.ndarray, **_: object) -> SimpleNamespace:
        success, value = next(queue)
        return SimpleNamespace(success=success, fun=value, x=np.zeros(len(start)))

    monkeypatch.setattr(crash_history, "minimize", stub)
    count, design = np.ones(4), np.ones((4, 1))
    if kept is None:
        with pytest.raises(RuntimeError, match="did not converge"):
            crash_history._fit_spread(count, design, 1.5)
    else:
        assert crash_history._fit_spread(count, design, 1.5)[2] == -kept


def test_a_pair_of_bounds_holds_the_fitted_spread_power_between_them() -> None:
    bike, car, streets = _synthetic()
    free = fit_street_model(bike, car, streets)
    low, high = free["spread_power"] + 0.2, free["spread_power"] + 0.6
    held = fit_street_model(bike, car, streets, spread_power=(low, high))
    # The free fit's power lies below the bounds, so the held one stops near the lower.
    assert low <= held["spread_power"] <= high
    assert held["spread_power"] - low < 0.05
    # It is still counted as a fitted parameter, and it cannot fit better than the free one.
    fixed = fit_street_model(bike, car, streets, spread_power=held["spread_power"])
    assert held["aic"] == pytest.approx(fixed["aic"] + 2)
    assert held["aic"] >= free["aic"] - 1e-6


def test_top_capture_is_the_mean_share_over_every_budget_up_to_the_ceiling() -> None:
    score = pd.Series([9.0, 7.0, 5.0, 3.0, 1.0])
    later = pd.Series([4, 0, 3, 2, 1])
    # budgets 1, 2, 3 capture 4, 4 and 7 of the 10 later crashes
    assert top_capture(score, later, 3) == pytest.approx((4 + 4 + 7) / 3 / 10)
    # the same as weights 3/3, 2/3, 1/3 on the first three places
    assert top_capture(score, later, 3) == pytest.approx((4 * 3 + 0 * 2 + 3 * 1) / 3 / 10)
    for ceiling in (1, 2, 4, 5):
        by_budget = [top_share(score, later, k) for k in range(1, ceiling + 1)]
        assert top_capture(score, later, ceiling) == pytest.approx(np.mean(by_budget) / 10)
    # a ceiling past the last site is the last site
    assert top_capture(score, later, 50) == top_capture(score, later, 5)


def test_top_capture_shares_places_among_ties() -> None:
    score = pd.Series([5.0, 3.0, 3.0, 3.0, 1.0, 1.0])
    later = pd.Series([2, 6, 0, 0, 4, 0])
    # each of the three tied sites stands for 2 crashes: budgets 1, 2, 3 capture 2, 4, 6
    assert top_capture(score, later, 3) == pytest.approx((2 + 4 + 6) / 3 / 12)
    for ceiling in range(1, 7):
        by_budget = [top_share(score, later, k) for k in range(1, ceiling + 1)]
        assert top_capture(score, later, ceiling) == pytest.approx(np.mean(by_budget) / 12)
    # the order the tied sites arrive in does not matter
    shuffled = [3, 1, 5, 0, 2, 4]
    assert top_capture(score[shuffled], later[shuffled], 3) == pytest.approx(1 / 3)


def test_top_capture_of_a_list_that_says_nothing_is_the_random_value() -> None:
    later = pd.Series([0, 3, 0, 1, 0, 0, 2, 0, 0, 0] * 20)
    flat = pd.Series(1.0, index=later.index)
    assert top_capture(flat, later, 10) == pytest.approx((10 + 1) / (2 * 200))


def test_top_capture_is_not_a_number_without_later_crashes_or_places() -> None:
    score = pd.Series([2.0, 1.0])
    assert np.isnan(top_capture(score, pd.Series([0, 0]), 1))
    assert np.isnan(top_capture(score, pd.Series([1, 0]), 0))
    assert np.isnan(top_capture(pd.Series([], dtype=float), pd.Series([], dtype=float), 3))


def test_the_chance_of_being_above_the_background_follows_the_count() -> None:
    from bike_safety_ca.model.crash_history import chance_above, unusual

    sites = pd.DataFrame(
        {"observed": [0.0, 1.0, 5.0], "predicted": [1.0, 1.0, 1.0], "prior_shape": [2.0, 2.0, 2.0]}
    )
    chance = chance_above(sites)
    # A gamma rate with shape 2 + count and rate 3: above 1 with the chance that a
    # Poisson count of mean 3 is at most 1 + count.
    assert chance.round(4).tolist() == [0.1991, 0.4232, 0.9665]
    # Two or more on record and a 90% chance: the one crash does not count, however sure.
    listed = unusual(pd.Series([0, 1, 5, 2]), pd.Series([0.2, 0.99, 0.97, 0.89]))
    assert listed.tolist() == [False, False, True, False]


def test_respread_keeps_the_expectation_and_refits_only_alpha() -> None:
    # Made-up corners whose rates spread around their means with power 1.4, alpha 0.5.
    rng = np.random.default_rng(14)
    mean = pd.Series(rng.gamma(0.6, 1.0, 40000) + 0.02)
    shape = mean**0.6 / 0.5
    count = pd.Series(rng.poisson(rng.gamma(shape, mean / shape)))
    fit = {
        "sites": pd.DataFrame(
            {"observed": count, "predicted": mean, "prior_shape": mean, "eb": mean}
        ),
        "spread_power": 1.0,
        "alpha": 1.0,
        "log_likelihood": -1.0,
    }
    out = respread(fit, 1.4)
    assert out["spread_power"] == 1.4 and out["alpha"] == pytest.approx(0.5, rel=0.1)
    assert out["sites"].predicted.equals(mean) and out["mean_log_likelihood"] == -1.0
    # The AIC belongs to the expectation's fit: kept as ``mean_aic``, none for the refit.
    assert out["aic"] is None and out["mean_aic"] is None  # the made-up fit had none
    assert respread(fit | {"aic": 12.5}, 1.4)["mean_aic"] == 12.5
    sites = out["sites"]
    assert np.allclose(sites.prior_shape, mean**0.6 / out["alpha"])
    assert np.allclose(sites.eb, gamma_blend(count, mean, sites.prior_shape))
    assert fit["alpha"] == 1.0  # the fit given is left as it was


def _roads_town() -> tuple[pd.Series, pd.Series, dict, pd.DataFrame]:
    """A made-up town where small-road corners get a third of the crashes their cars suggest."""
    rng = np.random.default_rng(11)
    sites = pd.RangeIndex(1200)
    streets = {
        i: {f"Avenue {i % 40}"} if i % 6 == 0 else {f"Avenue {i % 40}", f"Street {i % 37}"}
        for i in sites
    }
    # At random, so that no avenue's own average already says how big its roads are.
    classes = ["Local", "Collector", "Arterial", "Major arterial"]
    major = pd.Series(rng.choice(classes, len(sites)), index=sites)
    minor = pd.Series("Local", index=sites)
    roads = pd.DataFrame({"major": major, "minor": minor}, index=sites)
    car = pd.Series(rng.poisson(4, len(sites)), index=sites)
    rate = 0.9 * np.where(major.eq("Local"), 1 / 3, 1.0)
    bike = pd.Series(rng.poisson(rng.gamma(2, rate / 2)), index=sites)
    return bike, car, streets, roads


def test_road_terms_mark_each_corner_by_its_roads() -> None:
    from bike_safety_ca.model.crash_history import road_terms

    index = pd.Index(["a", "b", "c", "d", "e"])
    bike = pd.Series(10, index=index)
    roads = pd.DataFrame(
        {
            "major": ["Local", "Collector", "Arterial", "Major arterial", "Arterial"],
            "minor": ["Local", "Local", "Local", "Collector", "Arterial"],
        },
        index=index,
    )
    streets = {"a": {"A", "B"}, "b": {"A", "B"}, "c": {"A"}, "d": {"A", "B"}, "e": {"A", "B"}}
    # The roads may come in any order: they are matched by intersection.
    terms = road_terms(bike, streets, roads.iloc[::-1])
    assert list(terms.index) == list(index)
    marked = {c: list(terms.index[terms[c].eq(1)]) for c in terms}
    # "e", two arterials and two names, is marked by none: the others are measured from it.
    assert marked == {
        "both_local": ["a"],
        "collector": ["b"],
        "major_arterial": ["d"],
        "one_street": ["c"],
    }


def test_a_road_column_with_too_few_crashes_on_either_side_is_left_out() -> None:
    from bike_safety_ca.model.crash_history import ROAD_CRASHES, road_terms

    roads = pd.DataFrame(
        {"major": ["Local", "Collector", "Arterial"], "minor": ["Local", "Local", "Local"]}
    )
    streets = {i: {"A", "B"} for i in range(3)}
    bike = pd.Series([ROAD_CRASHES, ROAD_CRASHES - 1, 50])
    assert list(road_terms(bike, streets, roads)) == ["both_local"]
    # A corner with no street name counts with those that have one: no more than one name.
    arterials = roads.assign(major="Arterial")
    names = {0: set(), 1: {"A"}, 2: {"A", "B"}}
    unnamed = road_terms(pd.Series([1, 4, 8]), names, arterials)
    assert unnamed.one_street.tolist() == [1, 1, 0]
    assert road_terms(pd.Series([0, 4, 8]), names, arterials).empty
    # Enough at the marked corners, too few at all the others together.
    assert road_terms(pd.Series([50, 2, 2]), streets, roads).empty


def test_road_size_lowers_the_background_of_small_road_corners() -> None:
    from bike_safety_ca.model.crash_history import rank_intersections

    bike, car, streets, roads = _roads_town()
    small = roads.major.eq("Local")
    plain = rank_intersections(bike, car, streets)
    sized = rank_intersections(bike, car, streets, roads=roads)
    assert plain["fit"] is not None and sized["fit"] is not None
    # Made with a third of the others' rate; the fit finds it within chance.
    assert np.exp(sized["fit"]["powers"]["both_local"]) == pytest.approx(1 / 3, abs=0.08)
    before, after = plain["fit"]["sites"].predicted, sized["fit"]["sites"].predicted
    recorded = bike[small].sum()
    assert after[small].sum() == pytest.approx(recorded, rel=0.05)
    assert before[small].sum() > 1.5 * recorded


def test_roads_that_mark_nothing_leave_the_ranking_as_it_was() -> None:
    from bike_safety_ca.model.crash_history import rank_intersections

    bike, car, streets, roads = _roads_town()
    named = {i: {*names, f"Lane {i % 30}"} for i, names in streets.items()}
    same = roads.assign(major="Arterial")
    plain = rank_intersections(bike, car, named)
    sized = rank_intersections(bike, car, named, roads=same)
    pd.testing.assert_series_equal(plain["score"], sized["score"])
