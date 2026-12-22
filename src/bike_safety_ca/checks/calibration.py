"""Calibration check: do listed corners go on to have the crashes the model forecasts?

The record is cut into two halves by year.  The model is fitted on one half only:
its bike and car counts, the street averages made from them, the mean model and
the spread (alpha).  The corners that half lists as having unusually many bike
crashes (``crash_history.unusual``, in the city or on its line) are then followed
into the other half, and their crashes there are set against the forecast
(``crash_history.forecast``).  Then the halves swap roles, and both directions are
added up.

The halves are cut at a fixed year, from declared years that no crash's date can
change: the city config's ``first_year`` and a last year given on the command line
(``--last-year``, or ``--years`` for one city).  Nothing the crash tables hold moves
the cut.  The only figure taken from the forecast half
is its bike total over the whole area, which scales the forecast to the length and
level of that half.  So the check asks where crashes fall, not how many there are in all.

A ratio of later to forecast near 1 means the model's forecasts for listed corners
are right; under 1, the model promises more than comes.  Figures are sums over
groups of corners, by crashes at listing and by background, never single records.

``python -m bike_safety_ca.checks.calibration --synthetic`` runs the check on a
made-up city whose true spread is known, and needs no data.  ``--spread-power``
keeps the model's means and backgrounds and refits only alpha at another power, as
the shared-spread version of the model does; with ``--refit`` the means are refitted
at that power too.
"""

from __future__ import annotations

import argparse
import logging
import re
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from scipy.optimize import minimize_scalar
from scipy.special import gammaln

from bike_safety_ca import CAR, CYCLISTS
from bike_safety_ca.checks.holdout import placed
from bike_safety_ca.config import load as load_config
from bike_safety_ca.io import read_shapes
from bike_safety_ca.model import crash_history, ranking
from bike_safety_ca.network import junctions

log = logging.getLogger(__name__)

Streets = Mapping[Any, Collection[str]]

# Groups of listed corners: by bike crashes at listing, and by background (crashes
# over the half the corner was listed on).
COUNT_GROUPS = (("2", 2, 2), ("3–4", 3, 4), ("5+", 5, None))
BANDS = (("under 0.5", 0.0, 0.5), ("0.5–1", 0.5, 1.0), ("1–2", 1.0, 2.0), ("2–4", 2.0, 4.0))
TOP_BAND = ("4 or more", 4.0)
# The ranking file records the chance to this many decimals and lists corners from
# the rounded figure (``model.ranking.flags``); the check does the same.
CHANCE_DECIMALS = 4
# Draws for the city-block interval, and the fewest cities with corners in a group
# for it to be given: drawn from fewer, it mostly says which city was drawn.
DRAWS = 2000
MIN_CITIES = 5
FIRST, SECOND = "first half → second", "second half → first"
ROW_COLUMNS = ["direction", "observed", "background", "forecast", "later"]


def respread(fit: dict[str, Any], spread_power: float) -> dict[str, Any]:
    """``fit`` with its means kept and only alpha refitted at ``spread_power``.

    The backgrounds (``predicted``) are those of the fit given; alpha is refitted by
    maximum likelihood with them held, and the prior shape and blend follow.
    """
    sites = fit["sites"]
    count, mean = sites.observed.to_numpy(float), sites.predicted.to_numpy(float)

    def loss(log_alpha: float) -> float:
        size = mean ** (2 - spread_power) / np.exp(log_alpha)
        return -float(
            (
                gammaln(count + size)
                - gammaln(size)
                + size * np.log(size / (size + mean))
                + count * np.log(mean / (size + mean))
            ).sum()
        )

    alpha = float(np.exp(minimize_scalar(loss, bounds=(-8, 4), method="bounded").x))
    shape = sites.predicted ** (2 - spread_power) / alpha
    table = sites.assign(
        prior_shape=shape, eb=crash_history.gamma_blend(sites.observed, sites.predicted, shape)
    )
    return {**fit, "sites": table, "spread_power": spread_power, "alpha": alpha}


def fit_half(
    bike: pd.Series,
    car: pd.Series,
    streets: Streets,
    spread_power: float | None = None,
    refit: bool = False,
    min_crashes: int = crash_history.MIN_CRASHES,
    roads: pd.DataFrame | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """The ranking's fit on one half's counts, and why there is none if not.

    With ``spread_power`` the means are kept and alpha refitted at that power
    (``respread``), or with ``refit`` the whole model, means too, is fitted at it
    (``mean_power=None``, as the ranking did before it fitted its means at
    ``crash_history.MEAN_POWER``); without it the fit is the ranking's own. The fit
    is ``None`` with too few crashes or when it fails, and the reason says which.
    ``min_crashes`` is the ranking's floor, lowered only to try the check on a small
    made-up area.  ``roads`` has each corner's road classes, as the ranking is given.
    """
    if refit and spread_power is not None:
        ranked = crash_history.rank_intersections(
            bike,
            car,
            streets,
            min_crashes,
            spread_power=spread_power,
            mean_power=None,
            roads=roads,
        )
        return ranked["fit"], ranked["reason"]
    ranked = crash_history.rank_intersections(bike, car, streets, min_crashes, roads=roads)
    fit = ranked["fit"]
    if fit is None or spread_power is None or spread_power == fit["spread_power"]:
        return fit, ranked["reason"]
    return respread(fit, spread_power), None


def listed(sites: pd.DataFrame, listable: Collection[Any]) -> pd.Series:
    """Which corners of a fit the city's list would hold.

    The ranking's rule on the chance rounded as the ranking file records it, among
    the corners a list may hold.
    """
    chance = crash_history.chance_above(sites).round(CHANCE_DECIMALS)
    chosen = crash_history.unusual(sites.observed, chance)
    return chosen & sites.index.isin(list(listable))


def follow(
    bike: pd.Series,
    car: pd.Series,
    later: pd.Series,
    streets: Streets,
    listable: Collection[Any],
    spread_power: float | None = None,
    refit: bool = False,
    min_crashes: int = crash_history.MIN_CRASHES,
    roads: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame | None, str | None]:
    """Listed corners of one half, with their forecast and their crashes in the other.

    ``bike`` and ``car`` are the listing half's counts per intersection, ``later``
    the other half's bike counts; only ``later``'s total over every corner enters the
    forecast, as a ratio to the listing half's total.  That total holds the listed
    corners' own later crashes too, which pulls the ratios a little toward 1; leaving
    them out would be worse, since the corners not listed are those with few crashes
    in the listing half, and they rise afterwards by chance alone.  ``listable`` are
    the corners a city's list may hold.  One row per listed corner: ``observed`` and
    ``background`` on the listing half, ``forecast`` and
    ``later`` on the other.  ``None`` and the reason when the half cannot be fitted.
    """
    fit, reason = fit_half(bike, car, streets, spread_power, refit, min_crashes, roads)
    if fit is None:
        return None, reason or "no fit"
    sites = fit["sites"]
    chosen_mask = listed(sites, listable)
    if bike.sum() == 0:
        return None, "no bike crashes"
    ratio = float(later.sum()) / float(bike.sum())
    chosen = sites[chosen_mask]
    return pd.DataFrame(
        {
            "observed": chosen.observed,
            "background": chosen.predicted,
            "forecast": crash_history.forecast(chosen, ratio)["mean"],
            "later": later.reindex(chosen.index).astype(float),
        }
    ), None


def check(
    first: tuple[pd.Series, pd.Series],
    second: tuple[pd.Series, pd.Series],
    streets: Streets,
    listable: Collection[Any] | None = None,
    spread_power: float | None = None,
    name: str = "",
    refit: bool = False,
    min_crashes: int = crash_history.MIN_CRASHES,
    roads: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Both directions: each half's listed corners, followed into the other half.

    ``first`` and ``second`` are each half's (bike, car) counts per intersection.
    Each half is fitted on its own counts alone.  ``listable`` defaults to every
    intersection.  A half that cannot be fitted gives no rows, with a warning naming
    ``name`` and the reason.  The directions fitted are in the result's ``attrs["fitted"]``.
    """
    (bike_a, car_a), (bike_b, car_b) = first, second
    listable = bike_a.index if listable is None else listable
    parts = []
    fitted = []
    for direction, bike, car, later in (
        (FIRST, bike_a, car_a, bike_b),
        (SECOND, bike_b, car_b, bike_a),
    ):
        rows, reason = follow(
            bike, car, later, streets, listable, spread_power, refit, min_crashes, roads
        )
        if rows is None:
            log.warning(
                "%s%s: listing half not fitted (%s), left out",
                f"{name}, " if name else "",
                direction,
                reason,
            )
            continue
        fitted.append(direction)
        parts.append(rows.assign(direction=direction))
    result = pd.concat(parts)[ROW_COLUMNS] if parts else _empty()
    result.attrs["fitted"] = fitted
    return result


def _empty() -> pd.DataFrame:
    """No listed corners, with the columns ``check`` gives and their types."""
    numbers = {column: pd.Series(dtype=float) for column in ROW_COLUMNS[1:]}
    return pd.DataFrame({"direction": pd.Series(dtype=object), **numbers})


def _label(rows: pd.DataFrame, column: str) -> pd.Series:
    groups: list[tuple[str, float, float]]
    if column == "observed":
        groups = [(name, low, np.inf if high is None else high) for name, low, high in COUNT_GROUPS]
        value = rows.observed
    else:
        groups = [*BANDS, (TOP_BAND[0], TOP_BAND[1], np.inf)]
        value = rows.background
    labels = pd.Series(pd.NA, index=rows.index, dtype="string")
    for name, low, high in groups:
        # Crashes are whole numbers, bounds inclusive; backgrounds fall in [low, high).
        inside = (
            value.between(low, high) if column == "observed" else value.ge(low) & value.lt(high)
        )
        labels[inside.to_numpy()] = name
    return labels


def summary(rows: pd.DataFrame, by: str) -> pd.DataFrame:
    """Listed corners, later crashes, forecast and their ratio, per group and in all.

    ``by`` is ``"observed"`` (crashes at listing) or ``"background"``.
    """
    order = (
        [g[0] for g in COUNT_GROUPS] if by == "observed" else [*(b[0] for b in BANDS), TOP_BAND[0]]
    )
    numbers = ["observed", "background", "forecast", "later"]
    keyed = rows[numbers].astype(float).assign(group=_label(rows, by))
    table = (
        keyed.groupby("group")
        .agg(corners=("later", "size"), later=("later", "sum"), forecast=("forecast", "sum"))
        .reindex(order)
        .fillna({"corners": 0, "later": 0.0, "forecast": 0.0})
    )
    table.loc["all"] = [len(keyed), keyed.later.sum(), keyed.forecast.sum()]
    table["corners"] = table.corners.astype(int)
    table["later / forecast"] = table.later / table.forecast.where(table.forecast > 0)
    table.index.name = "crashes at listing" if by == "observed" else "background"
    return table


def distinct(rows: pd.DataFrame) -> int:
    """Distinct corners among the rows: a corner listed by both halves counts once."""
    keys = pd.DataFrame({"site": rows.index})
    if "city" in rows:
        keys["city"] = rows.city.to_numpy()
    return int(len(keys.drop_duplicates()))


def interval(
    rows: pd.DataFrame,
    by: str,
    cities: Sequence[str] | None = None,
    draws: int = DRAWS,
    seed: int = 0,
    level: float = 0.95,
) -> pd.DataFrame:
    """A city-block bootstrap interval for each group's later / forecast.

    Cities are drawn with replacement, each with all its rows from both directions,
    so corners of one city and the two directions of one corner stay together.
    ``rows`` needs a ``city`` column.  ``cities`` is every city checked, those with
    no listed corner too: each draw picks that many, a city without listings adding
    nothing to a draw it is picked in.  By default it is the cities in ``rows``.  A
    group with no forecast in a draw is left out of that draw, and a group with
    corners in fewer than ``MIN_CITIES`` cities gets no interval.
    """
    ratios, spread, index = _draws(rows, by, cities, draws, seed)
    tail = (1 - level) / 2 * 100
    bounds = np.full((ratios.shape[1], 2), np.nan)
    for group in range(ratios.shape[1]):
        drawn = ratios[:, group][np.isfinite(ratios[:, group])]
        if len(drawn) and spread[group] >= MIN_CITIES:
            bounds[group] = np.percentile(drawn, [tail, 100 - tail])
    return pd.DataFrame({"low": bounds[:, 0], "high": bounds[:, 1]}, index=index)


def _draws(
    rows: pd.DataFrame, by: str, cities: Sequence[str] | None, draws: int, seed: int
) -> tuple[np.ndarray, np.ndarray, pd.Index]:
    """Each draw's later / forecast per group, how many cities have corners in each
    group, and the groups."""
    rng = np.random.default_rng(seed)
    roster = list(dict.fromkeys(rows.city)) if cities is None else list(cities)
    missing = set(rows.city) - set(roster)
    if missing:
        raise ValueError(f"rows hold cities not in the roster: {sorted(missing)}")
    each = {city: summary(rows[rows.city.eq(city)], by) for city in roster}
    spread = np.sum([table.corners.to_numpy() > 0 for table in each.values()], axis=0)
    # city, group, (later, forecast); a city without listings is a block of zeros
    stacked = np.stack([each[city][["later", "forecast"]].to_numpy() for city in roster])
    picks = rng.integers(0, len(roster), (draws, len(roster)))
    totals = stacked[picks].sum(axis=1)  # draw, group, (later, forecast)
    with np.errstate(invalid="ignore", divide="ignore"):
        ratios = np.where(totals[..., 1] > 0, totals[..., 0] / totals[..., 1], np.nan)
    return ratios, spread, each[roster[0]].index


def tables(rows: pd.DataFrame, by: str, cities: Sequence[str] | None = None) -> pd.DataFrame:
    """``summary``, with the city-block ``interval`` when there are several cities."""
    table = summary(rows, by)
    if cities is not None and len(cities) > 1 and not rows.empty:
        table = table.join(interval(rows, by, cities))
    return table


def report(rows: pd.DataFrame, cities: Sequence[str] | None = None) -> str:
    """Both summaries as printed text; ``cities`` (every city checked) adds intervals."""
    if rows.empty:
        return "No half could be fitted, or no corner was listed."
    blocks = cities is not None and len(cities) > 1
    parts = [
        f"{len(rows)} listings, both directions added, at {distinct(rows)} distinct corners"
        + (
            f"; 95% intervals from {DRAWS} city-block draws of {len(cities)} cities"
            if blocks and cities is not None
            else ""
        )
    ]
    for by in ("observed", "background"):
        table = tables(rows, by, cities)
        parts.append(
            table.round({"forecast": 1, "later / forecast": 2, "low": 2, "high": 2}).to_string()
        )
    return "\n\n".join(parts)


def made_up_city(
    seed: int = 0,
    size: int = 120,
    spread_power: float = 1.4,
    alpha: float = 0.6,
    years: int = 5,
) -> tuple[tuple[pd.Series, pd.Series], tuple[pd.Series, pd.Series], dict[int, frozenset[str]]]:
    """Two halves of crash counts on a made-up grid city with a known spread.

    Each street has its own traffic; a corner's background rate follows its two
    streets' traffic, and its true rate is gamma-distributed around that with
    variance ``alpha * background ** spread_power``.  Both halves are drawn from
    the same true rates, over ``years`` each.  Returns ``(bike, car)`` for each half
    and the streets at each corner.
    """
    rng = np.random.default_rng(seed)
    # Every grid line is broken into streets of 4 to 15 corners, each with its own name.
    names: dict[tuple[str, int], list[str]] = {}
    for kind in ("EW", "NS"):
        for line in range(size):
            run: list[str] = []
            piece = 0
            while len(run) < size:
                run += [f"{kind} {line}-{piece}"] * int(rng.integers(4, 16))
                piece += 1
            names[kind, line] = run[:size]
    every = sorted({n for run in names.values() for n in run})
    traffic = pd.Series(rng.lognormal(0, 1.0, len(every)), every)
    streets: dict[int, frozenset[str]] = {}
    flow = np.empty(size * size)
    for i in range(size):
        for j in range(size):
            site = i * size + j
            pair = (names["EW", i][j], names["NS", j][i])
            streets[site] = frozenset(pair)
            flow[site] = traffic[list(pair)].sum()
    background = 0.04 * years * flow**1.2
    shape = background ** (2 - spread_power) / alpha
    rate = rng.gamma(shape, background / shape)
    car_rate = 0.5 * years * flow * rng.lognormal(0, 0.3, len(flow))
    index = pd.RangeIndex(size * size)

    def half() -> tuple[pd.Series, pd.Series]:
        return pd.Series(rng.poisson(rate), index), pd.Series(rng.poisson(car_rate), index)

    return half(), half(), streets


def split(
    hits: pd.DataFrame, index: pd.Index, years: tuple[int, int]
) -> tuple[tuple[pd.Series, pd.Series], tuple[pd.Series, pd.Series], int]:
    """Bike and car counts per intersection in each half of ``years`` (first, last).

    The cut is fixed by the years alone: the first half runs to the middle year
    ``(first + last) // 2``.  Crashes outside the years are left out.
    """
    first, last = years
    middle = (first + last) // 2

    def counts(chosen: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
        bike = junctions.count_at(chosen[chosen.group.isin(CYCLISTS)], index)
        return bike, junctions.count_at(chosen[chosen.group.eq(CAR)], index)

    return (
        counts(hits[hits.year.between(first, middle)]),
        counts(hits[hits.year.between(middle + 1, last)]),
        middle,
    )


def declared_years(config_path: Path, last_year: int) -> tuple[int, int]:
    """The years to split: the config's declared first year to the last year given."""
    first = load_config(config_path).first_year
    if last_year < first + 1:
        raise ValueError(f"last year {last_year} leaves no second half after {first}")
    return first, last_year


def city_halves(
    config_path: Path,
    processed: Path,
    crash_folder: Path | None = None,
    *,
    years: tuple[int, int],
) -> tuple[
    tuple[pd.Series, pd.Series], tuple[pd.Series, pd.Series], Streets, pd.Index, dict[str, Any]
]:
    """A built city's halves: (bike, car) per intersection for each, as the ranking counts.

    The corners a list may hold are those in the city limit or on its line
    (``ranking.LINE_M``), every corner without a limit.  ``years`` (first, last)
    fixes the record split (``declared_years``); crashes outside them are left out.  The last value
    gives the years of each half, the bike counts over those years and each corner's road
    classes.
    """
    config = load_config(config_path)
    inputs = ranking.inputs(config, crash_folder or processed / "crashes", processed)
    assert inputs["area"] and inputs["ways"] and inputs["crashes"]
    outline = read_shapes(inputs["area"]).to_crs(config.crs).union_all()
    sites, streets, hits = placed(config, inputs["crashes"], inputs["ways"], outline)
    first, last = years
    first_half, second_half, middle = split(hits, sites.index, (first, last))
    listable = sites.index
    if inputs["city_limit"] is not None:
        limit = read_shapes(inputs["city_limit"]).to_crs(config.crs).union_all()
        near = sites.geometry.within(limit) | (
            sites.geometry.distance(limit.boundary) <= ranking.LINE_M
        )
        listable = sites.index[near.to_numpy()]
    info = {"years": (first, middle, last), "bike": first_half[0] + second_half[0]}
    info["roads"] = sites[["major", "minor"]]
    return (
        first_half,
        second_half,
        streets.to_dict(),
        listable,
        info,
    )


def processed_folder(folder: Path, processed: Path) -> Path:
    """The processed folder a built output folder was made from, by its name.

    Output folders are named after their processed folder with suffixes added:
    ``_watch_<date>``, ``_share``, ``_r3`` and the like.  These are taken off until
    a processed folder of that name is found.
    """
    name = re.sub(r"_watch.*$", "", folder.name)
    while True:
        if (processed / name).is_dir():
            return processed / name
        shorter = re.sub(r"_(share|r\d+|\d{4}-\d{2}-\d{2})$", "", name)
        if shorter == name:
            raise FileNotFoundError(f"no processed folder found for {folder} under {processed}")
        name = shorter


def built_ranking(ranking_csv: Path) -> pd.Series:
    """A built ranking's bike count per corner.

    Its ``first_year`` and ``last_year`` are not used: they are the years of the
    earliest and latest crash placed, which a single crash can move.
    """
    table = pd.read_csv(ranking_csv, usecols=["intersection", "observed_bike_crashes"])
    return table.set_index("intersection").observed_bike_crashes


def count_differences(mine: pd.Series, built: pd.Series) -> int:
    """Corners whose bike count differs between two tables, or that only one of them has."""
    both = mine.index.intersection(built.index)
    differ = int((mine[both] != built[both]).sum())
    return (
        differ + mine.index.difference(built.index).size + built.index.difference(mine.index).size
    )


def run_cities(
    cities_file: Path,
    root: Path,
    last_year: int,
    only: Sequence[str] = (),
    spread_power: float | None = None,
    refit: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """The check for each city in the site's list (or those named in ``only``).

    Each city's record is split on its config's first year to ``last_year``.  Returns the
    listed corners' rows with a ``city`` column, and one line per city with its
    halves' years and how many corners' counts differ from its built ranking.
    """
    entries = yaml.safe_load(cities_file.read_text())["cities"]
    rows, cities = [], []
    for entry in entries:
        if only and entry["id"] not in only:
            continue
        folder = root / entry["folder"]
        processed = processed_folder(folder, root / "data" / "processed")
        built = built_ranking(folder / "ranking" / f"{ranking.STEM}.csv")
        config_path = cities_file.parent / entry["config"]
        first, second, streets, listable, info = city_halves(
            config_path, processed, years=declared_years(config_path, last_year)
        )
        found = check(
            first,
            second,
            streets,
            listable,
            spread_power,
            entry["id"],
            refit,
            roads=info["roads"],
        )
        rows.append(found.assign(city=entry["id"]))
        first_year, middle, last_year = info["years"]
        cities.append(
            {
                "city": entry["id"],
                "first half": f"{first_year}–{middle}",
                "second half": f"{middle + 1}–{last_year}",
                "halves fitted": len(found.attrs["fitted"]),
                "listed": len(found),
                "later": float(found.later.sum()),
                "forecast": float(found.forecast.sum()),
                "counts differ from ranking": count_differences(info["bike"], built),
            }
        )
        log.info("%s: %d listed corners", entry["id"], len(found))
    per_city = pd.DataFrame(cities)
    per_city["later / forecast"] = per_city.later / per_city.forecast
    listed = [part for part in rows if len(part)]
    return (pd.concat(listed) if listed else _empty().assign(city="")), per_city


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--synthetic", action="store_true", help="use the made-up city")
    parser.add_argument("--config", type=Path, help="one city's settings (YAML)")
    parser.add_argument("--processed", type=Path, help="that city's processed folder")
    parser.add_argument("--crashes", type=Path, help="its crash tables (default: in --processed)")
    parser.add_argument("--cities", type=Path, help="the site's list of cities (site/cities.yaml)")
    parser.add_argument("--root", type=Path, default=Path("."), help="where output/ and data/ are")
    parser.add_argument("--only", nargs="*", default=[], help="city ids from --cities to run")
    parser.add_argument(
        "--spread-power", type=float, help="keep the means and refit alpha at this power"
    )
    parser.add_argument(
        "--refit", action="store_true", help="with --spread-power, refit the means at it too"
    )
    parser.add_argument(
        "--years", type=int, nargs=2, metavar=("FIRST", "LAST"), help="years to split (one city)"
    )
    parser.add_argument(
        "--last-year",
        type=int,
        help="last year of the record; each city's first is its config's (needed unless --years)",
    )
    parser.add_argument("--out", type=Path, help="folder for the summary tables as CSV files")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    per_city = None
    if args.synthetic:
        first, second, grid = made_up_city()
        rows = check(first, second, grid, spread_power=args.spread_power, refit=args.refit)
        title = "made-up city"
    elif args.cities:
        if args.last_year is None:
            parser.error("--cities needs --last-year")
        rows, per_city = run_cities(
            args.cities, args.root, args.last_year, args.only, args.spread_power, args.refit
        )
        title = ", ".join(args.only) if args.only else f"every city in {args.cities}"
    elif args.config and args.processed:
        if args.years:
            years = (int(args.years[0]), int(args.years[1]))
        elif args.last_year is not None:
            years = declared_years(args.config, args.last_year)
        else:
            parser.error("--config needs --years or --last-year")
        first, second, streets, listable, info = city_halves(
            args.config, args.processed, args.crashes, years=years
        )
        rows = check(
            first,
            second,
            streets,
            listable,
            args.spread_power,
            refit=args.refit,
            roads=info["roads"],
        )
        title = load_config(args.config).city
    else:
        parser.error("give --synthetic, --cities, or --config with --processed")
    power = "the ranking's" if args.spread_power is None else f"{args.spread_power:g}"
    if args.spread_power is not None:
        power += ", means refitted" if args.refit else ", backgrounds kept"
    print(f"Listed corners' later crashes against the forecast ({title}; spread power {power})\n")
    roster = None if per_city is None else per_city.city.tolist()
    print(report(rows, roster))
    if per_city is not None:
        print("\n" + per_city.round({"forecast": 1, "later / forecast": 2}).to_string(index=False))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        for by in ("observed", "background"):
            tables(rows, by, roster).to_csv(args.out / f"by_{by}.csv")
        if per_city is not None:
            per_city.to_csv(args.out / "by_city.csv", index=False)
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
