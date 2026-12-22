"""Expected bike crashes per intersection from crash history and street names alone.

It uses no modelled traffic and no road
features beyond the number of intersections on each named street.  Everything
else is how many bike and car crashes each intersection has had and how many
the other intersections on the same named streets have had.

``rank_intersections`` is the entry point: it uses ``fit_street_model`` and
falls back to ``street_blend_score`` when there are too few crashes to fit.
``fit_street_model`` is the main method; ``docs/forecasting_model.md`` gives
the argument for its form.  ``street_blend_score`` is a score that needs no
fitting, and ``fit_history_model`` an earlier fitted formula kept for
comparison.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.optimize import minimize, minimize_scalar
from scipy.special import gammaln
from scipy.stats import gamma, nbinom, rankdata

from bike_safety_ca.model.empirical_bayes import empirical_bayes

FORMULA = "bike ~ log_car + log_street_bike + log_street_car"
# The range searched when the spread power is fitted with no bounds given.
POWER_BOUNDS = (0.5, 2.5)


def _named(streets: Mapping[Any, Collection[str]], site: Any) -> list[str]:
    """The named streets at ``site``, in name order.

    They are usually held in a set, whose order follows Python's hash seed.
    Read in that order, the sums and the fit differed from run to run in the
    last digits, enough to tip a fit that only just converges.
    """
    return sorted((road for road in streets.get(site, ()) if road), key=str)


def street_length_average(
    values: pd.Series, streets: Mapping[Any, Collection[str]], pseudo: float
) -> pd.Series:
    """Average of ``values`` along each intersection's streets, itself left out.

    Each named road's average is taken over its other intersections plus
    ``pseudo`` imaginary intersections at the average expected for a road with
    that many intersections.  That expectation is a power law in the number of
    intersections, fitted to the road totals by Poisson regression: short
    streets are quieter per corner than long ones, so a short street with no
    record is pulled toward a low figure, not the overall mean.  An
    intersection on several roads gets the sum of their averages; one with no
    named road gets the expectation for a one-intersection road.
    """
    pairs = pd.DataFrame(
        [(site, road) for site in values.index for road in _named(streets, site)],
        columns=["site", "road"],
    )
    pairs["value"] = values.reindex(pairs.site).to_numpy(float)
    by_road = pairs.groupby("road").value
    roads = pd.DataFrame({"total": by_road.sum(), "size": by_road.size()})
    log_size = np.log(roads["size"].to_numpy(float))
    fit = sm.GLM(
        roads.total.to_numpy(),
        sm.add_constant(log_size, has_constant="add"),
        family=sm.families.Poisson(),
        offset=log_size,
    ).fit()
    intercept, power = (float(p) for p in fit.params)
    size = by_road.transform("size")
    typical = np.exp(intercept + power * np.log(size))
    average = (by_road.transform("sum") - pairs.value + pseudo * typical) / (size - 1 + pseudo)
    summed: pd.Series = average.groupby(pairs.site).sum().reindex(values.index)
    return summed.fillna(np.exp(intercept))


def gamma_blend(count: pd.Series, mean: pd.Series, shape: float | pd.Series) -> pd.Series:
    """Expected rate given a count, when rates are gamma-distributed around ``mean``.

    With Poisson counts and gamma rates of the given ``shape`` this is the
    posterior mean ``(shape + count) / (shape / mean + 1)``: a weighted average
    of the count and the mean, with weight ``shape / (shape + mean)`` on the mean.
    """
    return (shape + count) / (shape / mean + 1)


def chance_above(sites: pd.DataFrame) -> pd.Series:
    """The chance that each corner's own rate is above its background.

    ``sites`` is ``fit_street_model``'s table.  The background is ``predicted``: what
    the corner's streets and car crashes give, before its own count is used.  With
    Poisson counts and gamma rates around the background, a corner's rate given its
    count is gamma with shape ``prior_shape + observed`` and rate
    ``prior_shape / predicted + 1`` (its mean is the blend, ``eb``); this is the share
    of that distribution above ``predicted``.  A corner with no crash on record is
    below one half; one with many more than its background is near 1.
    """
    shape = sites.prior_shape + sites.observed
    rate = sites.prior_shape / sites.predicted + 1
    return pd.Series(gamma.sf(sites.predicted, shape, scale=1 / rate), index=sites.index)


# A corner with unusually many crashes: at least this chance that its own rate is above
# its background, and at least this many bike crashes on record.  With one crash on
# record the chance is often high at a quiet corner, but such corners went on to have
# about a third of the crashes the model expected of them; with two or more they went
# on to have about 2.8 times their background (``checks.unusual``, 23 cities).
UNUSUAL_CHANCE = 0.90
UNUSUAL_CRASHES = 2
# A listed corner with at least this chance is "very likely" above its background.
VERY_LIKELY = 0.95


def unusual(observed: pd.Series, chance: pd.Series) -> pd.Series:
    """Whether each corner has unusually many crashes: the rule above."""
    return chance.ge(UNUSUAL_CHANCE) & observed.ge(UNUSUAL_CRASHES)


# A stand-out corner whose standing rests on this many bike crashes or fewer is weak
# evidence: so few crashes can happen by chance. The city page, the crash map and the
# corner pages put it after the others and say it has too few crashes to be sure, and
# the city reports list it after the others too (Geoff, 2026-12-18 and 2026-12-20). A serious or
# fatal crash among them does not make it stronger: in a split-half check, listed
# corners on 2 crashes with one recorded 0.78 of their forecast later, those without
# 0.93 (Geoff, 2026-12-19; docs/calibration_check.md). It is said as its own fact
# (``severe_words``).
FEW = 2
SEVERE = ("1", "2")  # fatal, serious injury (``report.codes.SEVERITY``)


def weak(bike: int, severe: int | None) -> bool:
    """Whether a corner with ``bike`` bike crashes on record, ``severe`` of them serious
    or fatal (``None``: not known), rests on too few crashes to be sure of: ``FEW`` or
    fewer, however serious. ``severe`` is not used by the rule now; it is passed so the
    rule can change here alone."""
    del severe
    return bike <= FEW


def _severe_parts(severe: int, fatal: int, bike: int) -> list[tuple[str, str]]:
    """Each kind of severe crash at a corner and how many of its ``bike`` it was."""
    parts = []
    for n, word in ((fatal, "fatal"), (severe - fatal, "serious")):
        if n > 0:
            if n == bike:
                many = "both" if n == 2 else "it" if n == 1 else "all"
            else:
                many = _NUMBER.get(n, str(n))
            parts.append((many, word))
    return parts


def severe_phrase(severe: int, fatal: int, bike: int) -> str:
    """How many of a corner's ``bike`` crashes were serious or fatal (``severe``, of
    which ``fatal`` fatal), briefly: "none serious or fatal", "one serious", "both
    serious", "one fatal", "one fatal and one serious"."""
    parts = _severe_parts(severe, fatal, bike)
    if not parts:
        return "none serious or fatal"
    return " and ".join(word if many == "it" else f"{many} {word}" for many, word in parts)


def severe_words(severe: int, fatal: int, bike: int) -> str:
    """How many were serious or fatal, as a sentence said after a weak corner's "too few
    to be sure": "One was serious.", "Both were serious.", "One was fatal.", "One was
    fatal and one serious."; nothing when none was."""
    parts = _severe_parts(severe, fatal, bike)
    if not parts:
        return ""
    (many, word), *rest = parts
    verb = "was" if many in ("one", "it") else "were"
    more = "".join(f" and {m} {w}" for m, w in rest)
    return f"{many.capitalize()} {verb} {word}{more}."


_NUMBER = {1: "one", 2: "two", 3: "three", 4: "four"}


def fit_shape(count: pd.Series, mean: pd.Series) -> float:
    """Maximum-likelihood gamma shape for counts that are negative binomial around ``mean``."""

    def loss(log_shape: float) -> float:
        shape = np.exp(log_shape)
        return -float(nbinom.logpmf(count, shape, shape / (shape + mean)).sum())

    return float(np.exp(minimize_scalar(loss, bounds=(-4, 6), method="bounded").x))


def _fit_spread(
    count: np.ndarray, design: np.ndarray, spread_power: float
) -> tuple[np.ndarray, float, float]:
    """Negative binomial fit with variance ``mean + alpha * mean ** spread_power``.

    Returns the coefficients, ``alpha`` and the log-likelihood.
    """

    def loss(theta: np.ndarray) -> float:
        mean = np.exp(np.clip(design @ theta[:-1], -30, 30))
        size = mean ** (2 - spread_power) / np.exp(theta[-1])
        return -float(
            (
                gammaln(count + size)
                - gammaln(size)
                - gammaln(count + 1)
                + size * np.log(size / (size + mean))
                + count * np.log(mean / (size + mean))
            ).sum()
        )

    start = np.zeros(design.shape[1])
    start[0] = np.log(max(float(count.mean()), 1e-9))
    fits = [
        minimize(loss, np.r_[start, np.log(alpha)], method="L-BFGS-B", options={"maxiter": 2000})
        for alpha in (0.5, 2.0)
    ]
    # Only a start that converged to finite values can be the fit: a failed start may
    # stop at a lower value, or at none (NaN, which ``min`` would keep if it came first).
    usable = [
        fit for fit in fits if fit.success and np.isfinite(fit.fun) and np.isfinite(fit.x).all()
    ]
    if not usable:
        raise RuntimeError("street crash model did not converge")
    best = min(usable, key=lambda fit: fit.fun)
    return best.x[:-1], float(np.exp(best.x[-1])), -float(best.fun)


def fit_street_model(
    bike: pd.Series,
    car: pd.Series,
    streets: Mapping[Any, Collection[str]],
    pull: float = 20.0,
    car_pull: float = 1.0,
    spread_power: float | tuple[float, float] | None = None,
    extra: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Fit expected bike crashes to the street's bike record and the corner's car record.

    ``bike`` and ``car`` are crash counts per intersection over the same period.
    The fit is

        expected = c * (street bike average)^b * (blended car crashes)^a

    where the street average comes from ``street_length_average`` with ``pull``
    imaginary intersections, and the car term is the corner's car count blended
    with its street's car average (``car_pull`` imaginary intersections) by
    ``gamma_blend``.  Counts are negative binomial with variance
    ``expected + alpha * expected ** spread_power``; the power is fitted when
    not given (within ``POWER_BOUNDS``), or within the pair of bounds given.  At 2, the textbook case, the weight on a corner's own count,
    ``alpha * expected / (1 + alpha * expected)``, rises with what is expected
    there; at 1 it is ``alpha / (1 + alpha)`` at every corner.  (The rankings fit
    the expectation at 1 and then the spread at ``SPREAD_POWER``: see
    ``respread``.)  Each intersection's own bike count is then blended in with
    ``gamma_blend``.

    ``extra`` adds columns to the fit as they are (not logged), one row per
    intersection, for trying another term such as a 0/1 flag: its fitted
    coefficient multiplies the expectation by ``exp(coefficient)`` where the
    column is 1.

    Returns the per-site table (``observed``, ``predicted``, ``prior_shape``
    and the blend ``eb`` to rank by), the fitted ``powers`` (the coefficients
    of the terms and of any ``extra`` columns), ``spread_power``, ``alpha``,
    ``car_shape``, the AIC and the log-likelihood.  Raises if the fit does not
    converge.
    """
    bike = bike.astype(float)
    car = car.reindex(bike.index).astype(float)
    car_street = street_length_average(car, streets, car_pull)
    car_shape = fit_shape(car, car_street)
    terms = pd.DataFrame(
        {
            "street_bike": np.log(street_length_average(bike, streets, pull)),
            "car": np.log(gamma_blend(car, car_street, car_shape)),
        }
    )
    if extra is not None:
        terms = pd.concat([terms, extra.reindex(bike.index).astype(float)], axis=1)
    count = bike.to_numpy()
    design = np.column_stack([np.ones(len(terms)), terms.to_numpy()])
    fitted_power = spread_power is None or isinstance(spread_power, tuple)
    if spread_power is None or isinstance(spread_power, tuple):
        spread_power = float(
            minimize_scalar(
                lambda power: -_fit_spread(count, design, power)[2],
                bounds=POWER_BOUNDS if spread_power is None else spread_power,
                method="bounded",
                options={"xatol": 0.02},
            ).x
        )
    coefficients, alpha, log_likelihood = _fit_spread(count, design, spread_power)
    predicted = pd.Series(np.exp(design @ coefficients), index=bike.index)
    prior_shape = predicted ** (2 - spread_power) / alpha
    sites = pd.DataFrame(
        {
            "observed": bike,
            "predicted": predicted,
            "prior_shape": prior_shape,
            "eb": gamma_blend(bike, predicted, prior_shape),
        }
    )
    return {
        "sites": sites,
        "powers": pd.Series(coefficients[1:], index=terms.columns),
        "spread_power": spread_power,
        "alpha": alpha,
        "car_shape": car_shape,
        "aic": 2 * (len(coefficients) + 1 + fitted_power) - 2 * log_likelihood,
        "log_likelihood": log_likelihood,
    }


def forecast(sites: pd.DataFrame, ratio: float = 1.0) -> pd.DataFrame:
    """Mean and variance of each intersection's crash count in a later period.

    ``sites`` is the table from ``fit_street_model`` (columns ``observed``,
    ``predicted`` and ``prior_shape``) and ``ratio`` the length of the later
    period relative to the fitting period.  The count is negative binomial.
    Summing ``variance`` over a group of intersections gives the variance of
    their total only as an approximation: it takes the fitted street averages
    and parameters as known and the intersections as independent, and
    intersections on one street share an estimated average, so the true
    spread of a total is somewhat wider.
    """
    posterior_shape = sites.prior_shape + sites.observed
    posterior_rate = sites.prior_shape / sites.predicted + 1
    mean = ratio * posterior_shape / posterior_rate
    return pd.DataFrame(
        {"mean": mean, "variance": mean + ratio**2 * posterior_shape / posterior_rate**2}
    )


def same_street_mean(values: pd.Series, streets: Mapping[Any, Collection[str]]) -> pd.Series:
    """Mean of ``values`` at the other intersections on each intersection's streets.

    ``streets`` gives the named roads meeting at each intersection.  For every
    road the intersection lies on, the mean is taken over the road's other
    intersections; an intersection on several roads gets the sum of those means,
    so a corner of two busy streets borrows from both.  A road with no other
    intersection contributes nothing.
    """
    pairs = pd.DataFrame(
        [(site, road) for site in values.index for road in _named(streets, site)],
        columns=["site", "road"],
    )
    pairs["value"] = values.reindex(pairs.site).to_numpy(float)
    by_road = pairs.groupby("road").value
    others = (by_road.transform("size") - 1).clip(lower=1)
    mean = (by_road.transform("sum") - pairs.value) / others
    return mean.groupby(pairs.site).sum().reindex(values.index, fill_value=0.0)


def fit_history_model(
    bike: pd.Series, car: pd.Series, streets: Mapping[Any, Collection[str]]
) -> dict[str, Any]:
    """Fit expected bike crashes to car crashes and same-street crash averages.

    ``bike`` and ``car`` are crash counts per intersection over the same period.
    The negative binomial fit is

        expected = c * (1 + car)^a * (1 + street bike mean)^b * (1 + street car mean)^d

    and each intersection's own bike count is then blended in by empirical
    Bayes.  Returns the per-site table from ``empirical_bayes`` (rank by
    ``eb``), the fitted ``powers``, the overdispersion ``k`` and the AIC.
    Raises if the fit does not converge.
    """
    car = car.reindex(bike.index).astype(float)
    data = pd.DataFrame(
        {
            "bike": bike,
            "log_car": np.log1p(car),
            "log_street_bike": np.log1p(same_street_mean(bike.astype(float), streets)),
            "log_street_car": np.log1p(same_street_mean(car, streets)),
        }
    )
    poisson = smf.poisson(FORMULA, data=data).fit(disp=0, maxiter=300)
    fit = smf.negativebinomial(FORMULA, data=data).fit(
        start_params=np.r_[poisson.params.to_numpy(), 0.5], method="bfgs", maxiter=2000, disp=0
    )
    if not (poisson.mle_retvals["converged"] and fit.mle_retvals["converged"]):
        raise RuntimeError("crash history model did not converge")
    k = float(fit.params["alpha"])
    return {
        "sites": empirical_bayes(bike.astype(float), fit.predict(data), k),
        "powers": fit.params.drop(["Intercept", "alpha"]).rename(lambda t: t[4:]),
        "k": k,
        "aic": float(fit.aic),
    }


def shrink_to_street_mean(
    values: pd.Series, streets: Mapping[Any, Collection[str]], weight: float
) -> pd.Series:
    """Blend each intersection's value with the average along its streets.

    Each named road's average is taken over all its intersections, this one
    included; an intersection on several roads uses the mean of those averages.
    The result is ``(own + weight * street average) / (1 + weight)``, so a
    weight of 1 gives the two equal say.  An intersection with no named road
    keeps its own value.
    """
    pairs = pd.DataFrame(
        [(site, road) for site in values.index for road in _named(streets, site)],
        columns=["site", "road"],
    )
    pairs["value"] = values.reindex(pairs.site).to_numpy(float)
    road_mean = pairs.groupby("road").value.transform("mean")
    target = road_mean.groupby(pairs.site).mean().reindex(values.index).fillna(values)
    return (values + weight * target) / (1 + weight)


def street_blend_score(
    bike: pd.Series,
    car: pd.Series,
    streets: Mapping[Any, Collection[str]],
    bike_weight: float = 1.0,
    car_weight: float = 0.5,
) -> pd.Series:
    """A ranking score that needs no fitting: (1 + bike crashes) * (1 + car crashes).

    Both counts are first blended with their street averages by
    ``shrink_to_street_mean``.  The score orders intersections; it is not an
    expected number of crashes.  Car crashes are more numerous, so they lean
    less on the street by default.
    """
    car = car.reindex(bike.index).astype(float)
    return (1 + shrink_to_street_mean(bike.astype(float), streets, bike_weight)) * (
        1 + shrink_to_street_mean(car, streets, car_weight)
    )


MIN_CRASHES = 100

# The power the rankings fit their expectation (the background) with.  At 1 the fit gives
# every corner's count the same weight; fitting the power instead changed the hold-out
# results by far less than the margins set beforehand
# (``python -m bike_safety_ca.checks.candidates``), so the backgrounds stay as they were.
MEAN_POWER = 1.0

# The spread power of the rates around that background, the same for every city: the
# prior shape at a corner is ``background ** (2 - SPREAD_POWER) / alpha``, with only
# ``alpha`` fitted per city (``respread``).  At 1 the prior was too wide at quiet
# corners: over the record it expected about 390 corners with a background under 0.25
# to reach two bike crashes where 288 did, and corners listed on two crashes in one half
# of the record went on to about 0.75 of their forecast in the other.  1.4 is the power
# that fits best pooled over the 22 site cities (95% range 1.35 to 1.45; 1.4 and 1.45 on
# each half alone).  Each city's own best power ran from 0.8 to 1.85, but the small
# cities' ranges spanned most of 0.8 to 2, and a power fitted per city forecast the other
# half of the record worse than the pooled one did (December 2026).
SPREAD_POWER = 1.4
ROAD_CRASHES = 5  # bike crashes needed on each side of a road-size column to fit it


def respread(fit: dict[str, Any], spread_power: float) -> dict[str, Any]:
    """``fit_street_model``'s result with its spread refitted at ``spread_power``.

    The expectations (``predicted``) are kept as they are; only ``alpha`` is fitted
    again, by maximum likelihood with variance ``predicted + alpha * predicted **
    spread_power``, and the prior shape and blend follow from it.  The fit's own
    log-likelihood stays as ``mean_log_likelihood`` and its AIC as ``mean_aic``, for tests
    of the expectation's terms; ``aic`` is ``None``.  Raises ``RuntimeError`` when the
    refit does not converge to a finite value.
    """
    sites = fit["sites"]
    count = sites.observed.to_numpy(float)
    mean = sites.predicted.to_numpy(float)

    def loss(log_alpha: float) -> float:
        size = mean ** (2 - spread_power) / np.exp(log_alpha)
        return -float(nbinom.logpmf(count, size, size / (size + mean)).sum())

    best = minimize_scalar(loss, bounds=(-12, 6), method="bounded", options={"xatol": 1e-6})
    if not (best.success and np.isfinite(best.x) and np.isfinite(best.fun)):
        raise RuntimeError(f"the spread refit at power {spread_power} did not converge")
    alpha = float(np.exp(best.x))
    prior_shape = sites.predicted ** (2 - spread_power) / alpha
    return fit | {
        "sites": sites.assign(
            prior_shape=prior_shape, eb=gamma_blend(sites.observed, sites.predicted, prior_shape)
        ),
        "spread_power": spread_power,
        "alpha": alpha,
        "log_likelihood": -float(best.fun),
        "mean_log_likelihood": fit["log_likelihood"],
        # The criterion belongs to the expectation's fit, not to the refitted spread.
        "aic": None,
        "mean_aic": fit.get("aic"),
    }


def road_terms(
    bike: pd.Series, streets: Mapping[Any, Collection[str]], roads: pd.DataFrame
) -> pd.DataFrame:
    """The 0/1 road-size columns the rankings add to the expectation (``extra``).

    ``roads`` has each intersection's bigger and smaller road class (``major`` and
    ``minor``, as ``network.junctions`` names them).  The columns say whether both
    roads are local, whether the bigger is a collector, whether it is a major arterial,
    and whether the corner has no more than one street name (one, or none at all).  An arterial as the bigger road is
    what the others are measured from.  A column is left out where the intersections it
    marks, or all the others, had fewer than ``ROAD_CRASHES`` bike crashes: too few to
    fit it on.
    """
    at = roads.reindex(bike.index)
    names = pd.Series([len({s for s in streets.get(i, ()) if s}) for i in bike.index], bike.index)
    terms = pd.DataFrame(
        {
            "both_local": at.major.eq("Local") & at.minor.eq("Local"),
            "collector": at.major.eq("Collector"),
            "major_arterial": at.major.eq("Major arterial"),
            "one_street": names.le(1),
        }
    )
    enough = [c for c in terms if min(bike[terms[c]].sum(), bike[~terms[c]].sum()) >= ROAD_CRASHES]
    return terms[enough].astype(float)


def rank_intersections(
    bike: pd.Series,
    car: pd.Series,
    streets: Mapping[Any, Collection[str]],
    min_crashes: int = MIN_CRASHES,
    spread_power: float | tuple[float, float] | None = SPREAD_POWER,
    mean_power: float | None = MEAN_POWER,
    roads: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Score every intersection, by the fitted model where there is enough to fit it.

    ``roads`` (``major`` and ``minor`` road class per intersection) adds the road-size
    columns of ``road_terms`` to the expectation, as the rankings do; without it the
    model knows nothing of road size, as before December 2026.

    By default the expectation is fitted at ``mean_power`` and the spread then at
    ``spread_power`` (``respread``), as the rankings are.  With ``mean_power``
    ``None``, ``spread_power`` goes to ``fit_street_model`` for both, as the model
    comparisons use it: a number fixes the power, ``None`` fits it within
    ``POWER_BOUNDS`` and a pair fits it within those bounds.

    With fewer than ``min_crashes`` bike crashes in all, or when the fit fails,
    the score is ``street_blend_score``, which needs no fitting.  On made-up
    cities the fitted model ranks the true rates better above roughly 100 bike
    crashes and the blend does as well or better below about 50; the default
    sits between.

    Returns ``score`` (rank by this), ``method`` ("street-length model" or
    "hand-built blend"), ``reason`` (why the blend was used, else ``None``)
    and ``fit`` (the ``fit_street_model`` result, else ``None``).  The model's
    score is an expected number of crashes; the blend's only orders
    intersections, so ``forecast`` needs ``fit``.
    """
    total = int(bike.sum())
    fit, reason = None, None
    if total < min_crashes:
        reason = f"{total} bike crashes, fewer than {min_crashes}"
    else:
        try:
            extra = None if roads is None else road_terms(bike, streets, roads)
            if extra is not None and extra.empty:
                extra = None
            if mean_power is None:
                fit = fit_street_model(bike, car, streets, spread_power=spread_power, extra=extra)
            else:
                if not isinstance(spread_power, (int, float)):
                    raise TypeError("a spread fitted after the expectation needs a number")
                mean_fit = fit_street_model(
                    bike, car, streets, spread_power=mean_power, extra=extra
                )
                fit = (
                    respread(mean_fit, float(spread_power))
                    if spread_power != mean_power
                    else mean_fit
                )
        except (RuntimeError, ValueError, FloatingPointError) as error:
            fit, reason = None, f"fit failed: {error}"
    if fit is not None and not bool(np.isfinite(fit["sites"].eb).all()):
        fit, reason = None, "fit gave values that are not finite"
    if fit is None:
        return {
            "score": street_blend_score(bike, car, streets),
            "method": "hand-built blend",
            "reason": reason,
            "fit": None,
        }
    return {"score": fit["sites"].eb, "method": "street-length model", "reason": None, "fit": fit}


def rank_score(score: pd.Series, later: pd.Series) -> float:
    """Chance that a site with a later crash outranks one without (0.5 = random).

    This is the area under the ROC curve of ``score`` against ``later > 0``,
    with tied scores counted as half.
    """
    hit = later.reindex(score.index).to_numpy() > 0
    if hit.all() or not hit.any():
        return float("nan")
    ranks = rankdata(score.to_numpy())
    n_hit = int(hit.sum())
    return float((ranks[hit].sum() - n_hit * (n_hit + 1) / 2) / (n_hit * int((~hit).sum())))


def top_share(score: pd.Series, later: pd.Series, k: int) -> float:
    """Later crashes at the ``k`` highest-scoring sites; ties at the cut share the places."""
    ordered = score.sort_values(ascending=False)
    k = min(k, len(ordered))  # an area with fewer than k sites: all of them
    if k < 1:
        return 0.0
    cut = ordered.iloc[k - 1]
    above, tied = ordered[ordered > cut].index, ordered[ordered == cut].index
    later = later.reindex(score.index)
    return float(later[above].sum() + later[tied].sum() * (k - len(above)) / len(tied))


def top_capture(score: pd.Series, later: pd.Series, ceiling: int) -> float:
    """The share of later crashes at the top of the list, averaged over budgets 1 to ``ceiling``.

    The mean over ``k = 1 .. ceiling`` of ``top_share(score, later, k)`` as a
    share of all later crashes: what a list captures when the number of sites
    that can be treated is equally likely to be anything up to ``ceiling``.
    The site in place ``r`` so counts ``(ceiling - r + 1) / ceiling`` times.
    Tied sites share their places, as in ``top_share``, so each stands for
    the mean of its tied block.  A list in random order scores
    ``(ceiling + 1) / (2 * sites)``.  ``ceiling`` is cut to the number of
    sites.  Not a number when there is no later crash or no place to fill.
    """
    later = later.reindex(score.index).fillna(0).astype(float)
    total = float(later.sum())
    ceiling = min(ceiling, len(score))
    if ceiling < 1 or not total > 0:
        return float("nan")
    order = score.sort_values(ascending=False, kind="stable").index
    # every site of a tied block is expected to have the block's mean
    expected = (
        later.groupby(score, dropna=False).transform("mean").reindex(order).to_numpy()[:ceiling]
    )
    weight = np.arange(ceiling, 0, -1) / ceiling
    return float(weight @ expected / total)
