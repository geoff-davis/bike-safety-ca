"""Did one corner's bike crashes change after a street change?  ``python -m bike_safety_ca.checks.corner_change``.

An empirical Bayes before/after study of single intersections (Hauer,
*Observational Before-After Studies in Road Safety*, 1997; the Highway Safety
Manual's Part B method).  The comparison-group study in ``checks.before_after``
compares a corner with its own past.  When a corner is picked after a bad
stretch, its count can fall even without a project (regression to the mean).  Here the count expected after the
change, had nothing changed, starts from a blend of two things:

- what corners like it have: the rankings' own model
  (``crash_history.fit_street_model``, spread power 1), fitted to the bike
  crashes of the before period.  It predicts a corner from the bike crashes at
  the other intersections on its streets and from car crashes.  The corner's
  own count is left out of that street sum, though the corner is still one of
  the observations the model is fitted to (ordinary empirical Bayes);
- the corner's own bike crashes before the change.

The blend is carried into the after period by the trend: the bike crashes the
same agency recorded at every other intersection after the change, over those
before.  That also carries the difference in the lengths of the two periods.
The crashes since the change are then compared with that expected count.

Reporting changes are handled as in ``checks.before_after``: injury crashes
only; every crash in an agency-year marked as a certain fall or rise in
reporting is left out, whoever reported it; the police agency that reported most
of the corner's bike crashes in its two periods sets the trend, and the months
counted (its flagged years are left out of both periods); the month of the
change and the month after it count in neither period; the latest month, still
filling in, is left out.  The corner's own count and the model take every
agency's crashes: the model needs every intersection's, and at nearly every
corner one agency reports nearly all of them.

Only changes a source confirms as built count (``cutoff: confirmed`` in the
changes file).  A planned change is a note on the corner, nothing more.

Each corner gets one label, by a plain rule (a change is skipped, with the
reason, when its agency recorded fewer than ``MIN_TREND`` bike crashes at its
other intersections before it):

- "too soon to tell" while fewer than ``TOO_SOON`` months of records follow the
  change, and, with no estimate given, when no month follows it or the agency
  recorded fewer than ``MIN_TREND`` bike crashes elsewhere since;
- otherwise "fewer than expected since the change" when a count as low as the
  one recorded would happen fewer than 1 time in 40 with no change, "more than
  expected" when a count as high would, and "no clear change yet" in between.

The 1-in-40 chance is worked out by simulation, from the uncertainty in the
corner's own rate (its blend), in the trend, and in the count itself.  The
model is taken as known once fitted (a plug-in estimate).  The range given is
the middle 95% of counts expected with no change.  ``--placebo`` is a rough check
at corners picked by their crashes alone; it does not check the change list, so
it is no known no-change sample, and the labels' error rate is not known.  The pooled figure takes the changes with
an estimate and at least ``TOO_SOON`` months since.  A methods review found the
labels unfit for reports and the pooled figure dependent on how corners were
picked (``docs/change_evaluation_method.md``): use both for screening only.

Output is counts and labels per corner, never individual records.
"""

from __future__ import annotations

import argparse
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from bike_safety_ca.checks.before_after import (
    GAP_MONTHS,
    MIN_BEFORE,
    RADIUS_M,
    complete_through,
    flagged_years,
    month_number,
    month_text,
    pooled,
    reporting_assessed,
)
from crash_corners.crash_history import fit_street_model

TOO_SOON = 36  # months of records after a change before a corner gets a verdict
MIN_TREND = 20  # bike crashes elsewhere in each period, to carry the trend
TAIL = 0.025  # a count this unlikely, either way, with no change gets a label
DRAWS = 200_000
SEED = 414

FEWER = "fewer than expected since the change"
UNCLEAR = "no clear change yet"
MORE = "more than expected"
SOON = "too soon to tell"


@dataclass(frozen=True)
class Change:
    """A confirmed change at one intersection (``site``), from ``month``; ``until``, a
    later confirmed change there, ends its after period."""

    name: str
    site: Any
    month: int  # months since January 2000
    until: int | None = None


def changes_from_file(
    items: Sequence[Mapping[str, Any]], city: str
) -> list[tuple[str, int, int | None, tuple[float, float]]]:
    """The changes file's confirmed changes with ``at`` for one city (slug): name,
    month, the next confirmed change's month (or None), and the corner."""
    found = []
    for item in items:
        if item.get("city") != city or "at" not in item:
            continue
        confirmed = [c for c in item.get("changes", []) if c.get("cutoff") == "confirmed"]
        lat, lon = item["at"]
        for n, change in enumerate(confirmed):
            following = confirmed[n + 1]["month"] if n + 1 < len(confirmed) else None
            found.append(
                (
                    f"{' / '.join(item['streets'])}: {change.get('map_label', '')}".strip(),
                    month_number(str(change["month"])),
                    month_number(str(following)) if following else None,
                    (float(lat), float(lon)),
                )
            )
    return found


def kept_months(agency: str, first: int, last: int, flagged: set[tuple[str, int]]) -> list[int]:
    return [m for m in range(first, last + 1) if (agency, m // 12 + 2000) not in flagged]


def unflagged(events: pd.DataFrame, flagged: set[tuple[str, int]]) -> pd.DataFrame:
    """The crashes whose own agency-year is not marked as a reporting fall or rise."""
    years = events.month // 12 + 2000
    keep = [(str(a), int(y)) not in flagged for a, y in zip(events.agency, years, strict=True)]
    return events[np.asarray(keep, dtype=bool)]


def counted(months: pd.Series, change: Change, last: int) -> pd.Series:
    """Months in the change's before or after period (the gap months in neither)."""
    end = last if change.until is None else min(last, change.until - 1)
    return months.lt(change.month) | months.between(change.month + 1 + GAP_MONTHS, end)


def main_agency(events: pd.DataFrame, change: Change, last: int) -> str:
    """The agency that reported most of the corner's bike crashes in its two periods,
    else most of the city's in those months; a tie goes to the first code in order.
    ``events`` are already without flagged agency-years.  Raises ``ValueError`` when
    there is no bike crash to go by."""
    bike = events[events.bike & counted(events.month, change, last)]
    own = bike[bike.site.eq(change.site)]
    pool = own if not own.empty else bike
    if pool.empty:
        raise ValueError("no bike crashes in the periods to choose an agency by")
    return str(pool.agency.astype(str).value_counts().sort_index().idxmax())


def verdict(
    after: int,
    background: float,
    before: int,
    shape: float,
    ref_before: int,
    ref_after: int,
    months_after: int,
    too_soon: int = TOO_SOON,
    draws: int = DRAWS,
    seed: int = SEED,
) -> dict[str, Any]:
    """The expected count since the change with no change, its range, and the label.

    ``background``: the model's count for the before period; ``before``: the
    corner's own; ``shape``: the model's gamma shape at the corner.  ``ref_before`` and
    ``ref_after``: the other intersections' bike crashes in the two periods (the
    trend).  The corner's own rate is gamma with shape ``shape + before`` and mean
    the blend (Hauer's posterior); the trend's two counts are gamma with Jeffreys'
    prior; the count since is Poisson given both.  With no months since, or fewer
    than ``MIN_TREND`` crashes elsewhere since, nothing is estimated and the label is
    "too soon to tell".  ``ref_before`` is at least ``MIN_TREND`` (``study`` skips
    the change otherwise), so the trend's moments are finite.
    """
    blend = background * (shape + before) / (shape + background)
    naive = before * ref_after / ref_before if ref_before else float("nan")
    if months_after == 0 or ref_after < MIN_TREND:
        # No time since, or too little elsewhere to carry the trend: nothing to infer.
        return {
            "after": after,
            "expected": float("nan"),
            "variance": float("nan"),
            "range_low": None,
            "range_high": None,
            "chance_this_low": float("nan"),
            "chance_this_high": float("nan"),
            "label": SOON,
            "blend": blend,
            "naive_expected": naive,
            "estimated": False,
        }
    rng = np.random.default_rng(seed)
    rate = rng.gamma(shape + before, blend / (shape + before), draws)
    trend = rng.gamma(ref_after + 0.5, 1.0, draws) / rng.gamma(ref_before + 0.5, 1.0, draws)
    mean = rate * trend
    counts = rng.poisson(mean)
    low_chance = float(np.mean(counts <= after))
    high_chance = float(np.mean(counts >= after))
    if months_after < too_soon:
        label = SOON
    elif low_chance < TAIL:
        label = FEWER
    elif high_chance < TAIL:
        label = MORE
    else:
        label = UNCLEAR
    low, high = np.quantile(counts, [TAIL, 1 - TAIL])
    return {
        "after": after,
        "expected": float(mean.mean()),
        "variance": float(mean.var()),
        "range_low": int(low),
        "range_high": int(high),
        "chance_this_low": low_chance,
        "chance_this_high": high_chance,
        "label": label,
        "blend": blend,
        "naive_expected": naive,
        "estimated": True,
    }


def study(
    events: pd.DataFrame,
    sites: pd.Index,
    streets: Mapping[Any, Collection[str]],
    change: Change,
    last: int,
    flagged: set[tuple[str, int]],
    agency: str,
    too_soon: int = TOO_SOON,
    background: tuple[pd.Series, pd.Series] | None = None,
    comparison: pd.Index | None = None,
) -> tuple[dict[str, Any] | None, tuple[pd.Series, pd.Series] | None]:
    """One change's counts and label (None when the before period is too short), and
    the model fit used (predicted counts and shapes), to reuse for another change with
    the same agency and month.

    ``events`` has one row per placed injury crash: ``site``, ``month``, ``agency``
    and ``bike`` (a bike crash, else a car-only crash), without flagged agency-years
    (``unflagged``); ``sites``: every intersection.  ``agency`` (``main_agency``) sets
    the months counted and the trend.  ``background`` reuses a fit already made for
    this agency and before period.  ``comparison``: the intersections whose bike
    crashes set the trend (default every intersection); the corner itself never
    does.  Raises ``ValueError`` when fewer than
    ``MIN_TREND`` bike crashes elsewhere set the trend before the change.
    """
    first = int(events.month.min())
    end = last if change.until is None else min(last, change.until - 1)
    before_months = kept_months(agency, first, min(change.month - 1, last), flagged)
    after_months = kept_months(agency, change.month + 1 + GAP_MONTHS, end, flagged)
    if len(before_months) < MIN_BEFORE:
        return None, background
    bike, car = events[events.bike], events[~events.bike]
    same = bike[bike.agency.astype(str).eq(agency)]

    def count(frame: pd.DataFrame, months: list[int]) -> pd.Series:
        chosen = frame[frame.month.isin(months)]
        return chosen.groupby("site").size().reindex(sites, fill_value=0)

    bike_before, bike_after = count(bike, before_months), count(bike, after_months)
    # The trend: the agency's own bike crashes at every other intersection, so a change
    # in that agency's reporting moves the expected count with it.  Other changed
    # corners stay in: leaving out corners picked for their crashes before would leave
    # corners picked for having few, whose later crashes rise back toward the usual.
    group = sites if comparison is None else sites.intersection(comparison)
    others = group[group != change.site]
    trend_before = int(count(same, before_months)[others].sum())
    trend_after = int(count(same, after_months)[others].sum())
    if trend_before < MIN_TREND:
        raise ValueError(f"fewer than {MIN_TREND} bike crashes elsewhere before the change")
    if background is None:
        fit = fit_street_model(bike_before, count(car, before_months), streets, spread_power=1.0)
        background = (fit["sites"].predicted, fit["sites"].prior_shape)
    predicted, shape = background
    result = verdict(
        after=int(bike_after[change.site]),
        background=float(predicted[change.site]),
        before=int(bike_before[change.site]),
        shape=float(shape[change.site]),
        ref_before=trend_before,
        ref_after=trend_after,
        months_after=len(after_months),
        too_soon=too_soon,
    )
    return {
        "place": change.name,
        "month": month_text(change.month),
        "agency": agency,
        "months_before": len(before_months),
        "months_after": len(after_months),
        "before": int(bike_before[change.site]),
        "background_before": float(predicted[change.site]),
        "shape": float(shape[change.site]),
    } | result, background


def run(
    events: pd.DataFrame,
    sites: pd.Index,
    streets: Mapping[Any, Collection[str]],
    changes: Sequence[Change],
    flagged: set[tuple[str, int]],
    too_soon: int = TOO_SOON,
    comparison: pd.Index | None = None,
) -> tuple[pd.DataFrame, dict[str, float], list[str]]:
    """Each change's row, the pooled index over them (``before_after.pooled``, from
    the expected counts here, over the rows with an estimate and at least
    ``too_soon`` months since: the rows that get a label), and the changes
    skipped.  Crashes in a flagged agency-year are left out first, whoever reported
    them.  Changes with the same agency and month share one model fit.
    ``comparison`` as in ``study``."""
    last = complete_through(events.month, int(events.month.max()) - 1) if not events.empty else 0
    events = unflagged(events[events.month <= last], flagged)
    if events.empty:
        return pd.DataFrame(), pooled([]), [c.name for c in changes]
    rows, skipped = [], []
    fits: dict[tuple[str, int], tuple[pd.Series, pd.Series]] = {}
    for change in changes:
        try:
            agency = main_agency(events, change, last)
            key = (agency, change.month)
            row, fit = study(
                events,
                sites,
                streets,
                change,
                last,
                flagged,
                agency,
                too_soon,
                fits.get(key),
                comparison,
            )
        except (RuntimeError, ValueError, np.linalg.LinAlgError) as error:
            skipped.append(f"{change.name} ({error})")
            continue
        if fit is not None:
            fits[key] = fit
        if row is None:
            skipped.append(f"{change.name} (fewer than {MIN_BEFORE} months before)")
        else:
            rows.append(row)
    full = (r for r in rows if r["estimated"] and r["months_after"] >= too_soon)
    return pd.DataFrame(rows), pooled(full), skipped


def placebo(
    events: pd.DataFrame,
    sites: pd.Index,
    month: int,
    top: int,
    flagged: Collection[tuple[str, int]] = (),
) -> list[Change]:
    """A pretend change at ``month`` at the ``top`` intersections with the most bike
    crashes before it: corners picked for their record, as a list picks them, where
    nothing is known to have changed.  Nearly all should read "no clear change yet".
    Corners are ranked by the crashes ``run`` counts (``flagged`` as given there)."""
    # The crashes ``run`` counts: without flagged agency-years or the latest months.
    last = complete_through(events.month, int(events.month.max()) - 1) if not events.empty else 0
    counted = unflagged(events[events.month <= last], set(flagged))
    bike = counted[counted.bike & counted.month.lt(month)]
    counts = bike.groupby("site").size().reindex(sites, fill_value=0)
    ordered = sorted(counts.index, key=lambda s: (-counts[s], str(s)))
    return [Change(f"pretend change at intersection {s}", s, month) for s in ordered[:top]]


def nearest_site(points: Any, x: float, y: float, radius: float = RADIUS_M) -> Any | None:
    """The intersection nearest a projected point, if one is within ``radius`` m."""
    gap = np.hypot(points.x.to_numpy() - x, points.y.to_numpy() - y)
    if not len(gap) or gap.min() > radius:
        return None
    return points.index[int(np.argmin(gap))]


def load(
    config: Any, folder: Path, walking: bool = False
) -> tuple[Any, dict[Any, Any], pd.DataFrame]:
    """A city's intersections, their street names, and its placed injury crashes with
    ``site``, ``month``, ``agency``, ``bike`` and ``serious`` (fatal or severe injury,
    ``evaluation.WORST_CODES``) (``holdout.placed``). With ``walking``, ``bike`` marks the
    pedestrian crashes instead."""
    from bike_safety_ca.checks.evaluation import WORST_CODES
    from bike_safety_ca.checks.holdout import placed
    from bike_safety_ca.network import area as outlines
    from bike_safety_ca.network.streets import path as street_path
    from crash_corners import CAR, CYCLISTS
    from crash_corners.io import crs_tag, read_shapes

    area = outlines.chosen(config, folder / "boundaries")["area"]
    if area is None:
        raise SystemExit("no area outline: build the boundaries first")
    outline = read_shapes(area).to_crs(config.crs).union_all()
    crash_folder = folder / "crashes"
    sites, streets, hits = placed(
        config,
        crash_folder,
        street_path(folder / "network", config.crs),
        outline,
        walking=walking,
    )
    table = pd.read_parquet(
        crash_folder / f"crashes_merged_{crs_tag(config.crs)}.parquet",
        columns=["merged_id", "year", "collision_date", "reporting_agency", "COLLISION_SEVERITY"],
    ).set_index("merged_id")
    found = table.loc[hits.index]  # placed crashes are labelled by merged_id
    if not (found.year.to_numpy() == hits.year.to_numpy()).all():
        raise SystemExit("placed crashes do not line up with the crash table")
    when = pd.to_datetime(found.collision_date)
    events = pd.DataFrame(
        {
            "site": hits.site.to_numpy(),
            "month": ((when.dt.year - 2000) * 12 + when.dt.month - 1).to_numpy(int),
            "agency": found.reporting_agency.astype(str).to_numpy(),
            "bike": hits.group.isin(CYCLISTS).to_numpy(),
            "serious": found.COLLISION_SEVERITY.astype("string")
            .str.strip()
            .isin(list(WORST_CODES))
            .to_numpy(bool),
        }
    )
    keep = hits.group.isin([*CYCLISTS, CAR]).to_numpy()
    return sites, streets.to_dict(), events[keep].reset_index(drop=True)


def main(argv: Sequence[str] | None = None) -> None:
    import yaml
    from pyproj import Transformer

    from bike_safety_ca.config import load as load_config

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="city settings (YAML)")
    parser.add_argument("--processed", type=Path, required=True, help="the city's built folder")
    parser.add_argument("--changes", type=Path, default=Path("config/streets/changes.yaml"))
    parser.add_argument(
        "--placebo",
        metavar="YYYY-MM",
        help="also study a pretend change in this month at the corners with most crashes before",
    )
    parser.add_argument("--placebo-top", type=int, default=50)
    parser.add_argument("--too-soon", type=int, default=TOO_SOON, help="months (default 36)")
    parser.add_argument("--out", type=Path, help="CSV of the per-corner rows")
    parser.add_argument(
        "--area-crashes",
        type=Path,
        help="the crash folder whose table, with the neighbouring cities, the flagged"
        " reporting years are judged from: the one the report's caution reads (default: the"
        " city's own, which a city-only table cannot judge)",
    )
    args = parser.parse_args(argv)
    config = load_config(args.config)
    sites, streets, events = load(config, args.processed)
    to_xy = Transformer.from_crs("EPSG:4326", config.crs, always_xy=True)
    points = sites.geometry
    changes: list[Change] = []
    if args.changes.exists():
        slug = config.city.lower().replace(" ", "-")
        for name, month, until, (lat, lon) in changes_from_file(
            yaml.safe_load(args.changes.read_text()) or [], slug
        ):
            x, y = to_xy.transform(lon, lat)
            site = nearest_site(points, x, y)
            if site is None:
                print(f"no intersection within {RADIUS_M:.0f} m: {name}")
            else:
                changes.append(Change(name, site, month, until))
    marked = flagged_years(args.area_crashes or args.processed / "crashes", config)
    print(f"reporting years: {reporting_assessed(config)}")
    sets = {"changes": changes}
    if args.placebo:
        sets["pretend changes"] = placebo(
            events, sites.index, month_number(args.placebo), args.placebo_top, marked
        )
    tables_out = []
    for kind, chosen in sets.items():
        if not chosen:
            continue
        table, total, skipped = run(events, sites.index, streets, chosen, marked, args.too_soon)
        print(f"== {kind}")
        for r in table.to_dict("records"):
            head = (
                f"{r['place']} [{r['month']}, agency {r['agency']}]: before {r['before']} over"
                f" {r['months_before']} months (corners like it: {r['background_before']:.1f});"
                f" since {r['after']} over {r['months_after']} months"
            )
            if not r["estimated"]:
                print(f"{head}, too little since to estimate: {r['label']}")
                continue
            print(
                f"{head}, expected {r['expected']:.1f} (usual range {r['range_low']} to"
                f" {r['range_high']}; from its own past alone {r['naive_expected']:.1f}):"
                f" {r['label']}"
            )
        for name in skipped:
            print(f"skipped: {name}")
        if not table.empty:
            labels = table.label.value_counts().to_dict()
            print(f"labels: {labels}")
        if "index" in total:
            print(
                f"pooled over {total['places']}: since {total['after']} vs expected"
                f" {total['expected']:.1f}; index {total['index']:.2f}"
                + (f" (95% {total['low']:.2f} to {total['high']:.2f})" if "low" in total else "")
            )
        tables_out.append(table.assign(kind=kind))
    print("Crash data: TIMS (SafeTREC, UC Berkeley) and CCRS (California Highway Patrol).")
    if args.out and tables_out:
        pd.concat(tables_out).to_csv(args.out, index=False)


if __name__ == "__main__":
    main()
