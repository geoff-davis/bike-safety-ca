"""A rough before/after screen for changed corners.  ``python -m bike_safety_ca.checks.rough_change``.

Each corner is compared only with itself. Given all of its bike crashes over the
record, ``N``, the number that fall after the change is, if nothing changed,
beta-binomial: ``N`` draws with chance ``p``, where ``p`` is the after period's share
of the corner's expected crashes. Every month the records cover counts for one
share, weighted by its police agency's bike crashes per month across the city that
year, so a citywide rise or fall moves the share with it. The corner's own level
cancels out, and nothing is assumed about how corners compare with each other.

The beta part allows the corner's crashes to swing from year to year more than
chance alone (a negative binomial in time). Its size, the intraclass correlation
``rho``, is estimated by moments from the corners with no recorded change, each
taken as a Dirichlet-multinomial spread of its crashes over the years. Reusing that
``rho`` for a before/after split is an approximation: merging whole years keeps it,
but leaving months out and counting only the crashes in the months kept (``N`` is
those alone) changes it somewhat. A city with fewer than ``MIN_SCATTER`` such corners,
or an estimate outside 0 to ``MAX_SCATTER``, uses ``DEFAULT_SCATTER`` instead.

Months are left out as in ``checks.corner_change``:
- every crash in a flagged agency-year (``before_after.flags`` and
  ``past_changes.between_falls``), whoever reported it, before anything is counted;
  then the corner agency's flagged years, and any month its agency recorded no bike
  crash in that year, from the corner's months and crashes alike;
- the month of the change and ``GAP_MONTHS`` after it;
- the latest month, still filling in, and before it any run of months where the
  city's injury crashes on record fall under ``THIN`` of their level a year before
  (``before_after.complete_through``): police file late, and in December 2026 Oakland's and
  Cupertino's records thinned out from mid-2026 that way;
- the ``DROP`` months before the change, because corners are often fixed after a
  bad run.

Which corners are listed is set by ``watch`` (below): the words and the city line are
figures for checks, and no page shows them.

A corner reads "fewer" or "more" when a count that far from the expected one would
happen less than ``TAIL`` of the time with no change (each side). A change under
``TOO_SOON`` months old reads "too soon". Corners need about 6 bike crashes before a
change for "fewer" to be possible at all. On made-up change dates at unchanged
corners, about 4% of corners were flagged, evenly split. At corners picked after a
bad run, about 4% read "fewer" with the 12 months left out, 6% without. So this is a
screen, not a verdict.

The city line adds up every changed corner old enough to read: crashes since against
expected, and the range of that ratio to expect with no change: 1 plus or minus 1.645
standard deviations of the summed beta-binomial counts over the expected total (a
normal approximation, with corners taken as independent, cut off at 0). A ratio
outside it is worth a look; its coverage is not calibrated.

Output is counts and words per corner, never individual records.
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Iterable, Mapping, Sequence
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from bike_safety_ca.checks.before_after import (
    GAP_MONTHS,
    RADIUS_M,
    complete_through,
    flagged_years,
    month_number,
    month_of,
    month_text,
    reporting_assessed,
)
from bike_safety_ca.checks.corner_change import unflagged

TAIL = 0.05  # each side: 10% two-sided
DROP = 12  # months before the change left out
TOO_SOON = 24  # months after a change before it gets a word
MIN_SINCE = 12  # months since the change left to measure, once flagged years are out
MIN_SCATTER = 150  # unchanged corners with 2+ bike crashes, to estimate rho for the city
DEFAULT_SCATTER = 0.0075  # rho pooled over six Bay Area cities, December 2026
MAX_SCATTER = 0.5  # an estimate above this is taken as a failed estimate
Z90 = 1.645
FILE = "rough_change.json"

FEWER, MORE, UNCLEAR, SOON, NONE = "fewer", "more", "no clear change", "too soon", "nothing to test"

# Where a listed corner stands, before the watching rule (issue 414, 2026-12-17): a
# change under ``TOO_SOON`` months old took the corner off the ranked list as too soon to
# tell; an older one did too when its figure since was lower than before by more than
# the margin (``LOWER_MARGIN``, 10%), with at least ``MIN_SINCE`` usable months since. ``standing``
# still works this out, kept as ``share_state``; ``watch`` sets the list now. A change
# marked ``note_only`` (paint alone, or a project that only ends at the corner) never
# takes the corner off.
NOTED, WATCHING = "noted", "watching"


def per_year(
    crash_months: np.ndarray,
    months: np.ndarray,
    month: int,
    agency_months: np.ndarray | None = None,
    own_agency: np.ndarray | None = None,
) -> dict[str, Any]:
    """Bike crashes and observed months before and since ``month`` (the change's own
    month counts as since), crashes a year in each, and, given the months of the
    agency's bike crashes, the corner's share of them per 1,000; months already without
    the left-out ones, and no months dropped around the change."""
    found: dict[str, Any] = {}
    for label, before in (("before", True), ("since", False)):

        def inside(m: np.ndarray, before: bool = before) -> np.ndarray:
            return np.isin(m, months) & ((m < month) if before else (m >= month))

        n, span = int(inside(crash_months).sum()), int(inside(months).sum())
        found[label] = {
            "crashes": n,
            "months": span,
            "per_year": round(12 * n / span, 2) if span else None,
        }
        if agency_months is not None:
            # The share's top is the corner's crashes the same agency reported (CS-02).
            mine = n if own_agency is None else int(inside(own_agency).sum())
            city = int(inside(agency_months).sum())
            found[label] |= {
                "agency_crashes": mine,
                "city": city,
                "share": round(1000 * mine / city, 1) if city else None,
            }
    return found


# How much lower a corner's figure since its change must be than before for it to leave
# the list: 10%, so a call does not turn on a hair (a 10.3 vs 10.2 per 1,000 share, from
# one crash before and one since) or on which month the records end.
LOWER_MARGIN = 0.10


def check_margin(margin: float) -> float:
    """``margin`` if it is a finite fraction from 0 up to (not including) 1; else an error."""
    if not (math.isfinite(margin) and 0 <= margin < 1):
        raise ValueError(f"margin must be a fraction from 0 up to 1, not {margin}")
    return margin


def standing(
    changes: Sequence[Mapping[str, Any]],
    rate: Mapping[str, Any],
    age: int,
    by_share: bool = False,
    margin: float = LOWER_MARGIN,
) -> tuple[str, str]:
    """``(state, reason)`` for a corner with confirmed ``changes``; ``rate`` from
    ``per_year`` at the change that sets its clock, ``age`` months since that change.
    ``by_share`` (every city's setting, issue 414) judges by the corner's share of the
    agency's bike crashes, which a fall in reporting on every street alike leaves alone;
    without it, by bike crashes a year.  "Lower" means lower by more than ``margin`` of
    the before figure: one a hair lower (one crash before and one since, the city's
    total a little higher) stays, the cautious side, which hides nothing.  Fewer than ``MIN_SINCE``
    months left since, once flagged years are out, cannot be judged: the corner stays,
    with its note."""
    counted = [c for c in changes if not c.get("note_only")]
    if not counted:
        return NOTED, str(changes[0]["note_only"])
    if age < TOO_SOON:
        return WATCHING, "too_soon"
    if rate["since"]["months"] < MIN_SINCE:
        return NOTED, "unmeasured"
    # Counts over their denominators, compared by cross-multiplying: rounded rates can tie
    # where the counts differ (CS-01).
    base, top = ("city", "agency_crashes") if by_share else ("months", "crashes")
    before, since = rate["before"], rate["since"]
    if not before.get(base) or not since.get(base) or top not in before:
        return NOTED, "unmeasured"
    # Exact: the margin as a decimal fraction, the counts as integers, so a fall of exactly
    # the margin is not "more than" it (SE-05).
    keep = 1 - Fraction(str(check_margin(margin)))
    fewer = Fraction(since[top]) * before[base] < keep * before[top] * since[base]
    return (WATCHING, "fewer") if fewer else (NOTED, "no_lower")


def agency_rates(
    months: pd.Series, agencies: pd.Series, start: int, last: int
) -> dict[tuple[str, int], float]:
    """Bike crashes per month for each (agency, year), over the months ``start`` to
    ``last`` (months since January 2000) that fall in that year."""
    rates: dict[tuple[str, int], float] = {}
    frame = pd.DataFrame({"month": months.to_numpy(int), "agency": agencies.astype(str).to_numpy()})
    frame = frame[frame.month.between(start, last)]
    counts = frame.groupby([frame.agency, frame.month // 12]).size()
    for year in range(start // 12, last // 12 + 1):
        observed = min(last, year * 12 + 11) - max(start, year * 12) + 1
        for agency in frame.agency.unique():
            rates[(str(agency), year + 2000)] = float(counts.get((agency, year), 0)) / observed
    return rates


def kept(agency: str, start: int, last: int, flagged: Iterable[tuple[str, int]]) -> np.ndarray:
    """The months the agency's reporting is not flagged in."""
    bad = {y for a, y in flagged if a == agency}
    return np.array([m for m in range(start, last + 1) if m // 12 + 2000 not in bad], dtype=int)


def split(
    crash_months: np.ndarray,
    months: np.ndarray,
    weights: np.ndarray,
    month: int,
    drop: int = DROP,
) -> tuple[int, int, float | None, int, int]:
    """Crashes since the change, crashes in both periods, the since-period's share of
    expected crashes (None when either period has no weight), and the months before
    and since.  ``crash_months`` and ``months`` are already without left-out months."""
    if drop < 0:
        raise ValueError("drop must be 0 or more months")
    before = months < month - drop
    since = months >= month + 1 + GAP_MONTHS
    wb, ws = float(weights[before].sum()), float(weights[since].sum())
    n_before = int((crash_months < month - drop).sum())
    n_since = int((crash_months >= month + 1 + GAP_MONTHS).sum())
    share = ws / (wb + ws) if wb > 0 and ws > 0 else None
    return n_since, n_before + n_since, share, int(before.sum()), int(since.sum())


def probabilities(n: int, p: float, rho: float) -> np.ndarray:
    """The beta-binomial distribution of 0..n (the binomial when ``rho`` is 0)."""
    if not (math.isfinite(rho) and 0 <= rho < 1) or not 0 < p < 1:
        raise ValueError(f"need 0 <= rho < 1 and 0 < p < 1, not rho {rho}, p {p}")
    # Built up from the ratio of each count's chance to the one before, in logs:
    # P(k+1)/P(k) = (n-k)/(k+1) * (k+a)/(n-k-1+b), which tends to the binomial's
    # (n-k)/(k+1) * p/(1-p) as rho goes to 0.  Differences of log-beta values would
    # lose all precision for a tiny rho.
    k = np.arange(n)
    if rho <= 0:
        odds = np.full(n, math.log(p) - math.log1p(-p))
    else:
        s = (1 - rho) / rho
        a, b = p * s, (1 - p) * s
        odds = np.log(k + a) - np.log(n - k - 1 + b)
    steps = np.log(n - k) - np.log(k + 1) + odds
    log = np.concatenate([[0.0], np.cumsum(steps)])
    log -= log.max()
    pmf = np.exp(log)
    return np.asarray(pmf / pmf.sum())


def tails(y: int, n: int, p: float, rho: float) -> tuple[float, float]:
    """The chances of a count as low as ``y`` and as high, with no change."""
    pmf = probabilities(n, p, rho)
    return float(pmf[: y + 1].sum()), float(pmf[y:].sum())


def word(y: int, n: int, p: float, rho: float) -> str:
    low, high = tails(y, n, p, rho)
    return FEWER if low < TAIL else MORE if high < TAIL else UNCLEAR


def scatter(corners: Iterable[tuple[np.ndarray, np.ndarray, np.ndarray]]) -> tuple[float, int]:
    """``rho`` by moments, and how many corners it came from.  Each corner: its crash
    months, its kept months and their weights.  Corners with fewer than 2 crashes add
    nothing.  Under a Dirichlet-multinomial over years, Pearson's X2 for a corner with
    N crashes over K years has mean (K - 1)(1 + (N - 1) rho)."""
    top = bottom = 0.0
    used = 0
    for crash_months, months, weights in corners:
        total = len(crash_months)
        if total < 2:
            continue
        years = months // 12
        unique = np.unique(years)
        share = np.array([weights[years == y].sum() for y in unique])
        if share.sum() <= 0:
            continue
        share = share / share.sum()
        counts = np.array([(crash_months // 12 == y).sum() for y in unique])
        live = share > 0
        k = int(live.sum())
        if k < 2:
            continue
        expected = total * share[live]
        top += float(((counts[live] - expected) ** 2 / expected).sum()) - (k - 1)
        bottom += (k - 1) * (total - 1)
        used += 1
    return (max(top / bottom, 0.0) if bottom else float("nan")), used


def city_line(rows: Sequence[Mapping[str, Any]], rho: float) -> dict[str, Any]:
    """Crashes since against expected over the corners with a word (not too soon)."""
    use = [r for r in rows if r["word"] in (FEWER, MORE, UNCLEAR)]
    observed = sum(r["since"] for r in use)
    expected = sum(r["total"] * r["share"] for r in use)
    variance = sum(
        r["total"] * r["share"] * (1 - r["share"]) * (1 + (r["total"] - 1) * rho) for r in use
    )
    line: dict[str, Any] = {
        "corners": len(use),
        "since": observed,
        "expected": round(expected, 1),
    }
    if expected > 0:
        spread = Z90 * math.sqrt(variance) / expected
        line |= {
            "ratio": round(observed / expected, 2),
            "no_change_range90": [round(max(0.0, 1 - spread), 2), round(1 + spread, 2)],
        }
    return line


WATCH_YEARS = 4  # years a changed corner is watched before it is ranked again (Geoff, 2026-12-18)
CLEARED = "cleared"  # past its watching years, its record since does not stand out: unlisted


def listed_since(observed: int, background: float, shape: float) -> bool:
    """Whether a record since a change passes the list's own test
    (``crash_history.unusual``): ``observed`` bike crashes against ``background``, the
    ranking's background for the corner scaled to the months since, with its prior
    ``shape``."""
    from bike_safety_ca.model import crash_history

    if not (background > 0 and shape > 0):
        return False
    sites = pd.DataFrame(
        {"predicted": [background], "prior_shape": [shape], "observed": [observed]}
    )
    chance = crash_history.chance_above(sites)
    return bool(crash_history.unusual(sites.observed, chance).iloc[0])


RANKING = Path("ranking") / "intersection_ranking.csv"
NEAR_M = 30.0  # a ranked intersection this near a changed site is that site (as report.changed)  # in the city's output folder


def ranking_fit(path: Path) -> dict[tuple[float, float], tuple[float, float, float]]:
    """Each ranked intersection's background bike crashes, prior shape and spread power
    ``p`` over the ranking's years, by its
    (latitude, longitude), from the ranking table at ``path``; empty without it. The
    ranking numbers its intersections apart from ``corner_change.load``'s sites, so a
    site is matched to it by place (``by_site``). The table does not keep the shape, so
    it is recovered from the blend the table does keep: ``expected`` is the gamma blend
    of ``observed`` and ``background`` with weight ``k = background ** (2 - p) / alpha``,
    so each corner whose blend moved gives an estimate of ``alpha``, and their median is
    used (the chances it gives match the table's own to 0.002, December 2026)."""
    if not path.exists():
        return {}
    rk = pd.read_csv(path)
    bg = rk.background_bike_crashes.astype(float)
    eb = rk.expected_bike_crashes.astype(float)
    ob = rk.observed_bike_crashes.astype(float)
    power = float(rk.spread_power.iloc[0]) if len(rk) else 1.0
    moved = ((ob - eb).abs() > 0.05) & (bg > 0) & ((eb / bg - 1).abs() > 1e-9)
    if not moved.any():
        return {}
    k = (ob[moved] - eb[moved]) / (eb[moved] / bg[moved] - 1)
    alpha = float(np.median(bg[moved] ** (2 - power) / k))
    if not (math.isfinite(alpha) and alpha > 0):
        return {}
    shape = bg ** (2 - power) / alpha
    return {
        (float(lat), float(lon)): (float(b), float(s), power)
        for lat, lon, b, s in zip(rk.latitude, rk.longitude, bg, shape, strict=True)
        if b > 0 and math.isfinite(s) and s > 0 and math.isfinite(lat) and math.isfinite(lon)
    }


def by_site(
    fit: Mapping[tuple[float, float], tuple[float, float, float]],
    places: Mapping[Any, tuple[float, float]],
    to_xy: Any,
    radius: float = NEAR_M,
) -> dict[Any, tuple[float, float, float]]:
    """``fit`` for each site in ``places`` (site -> projected (x, y)): the ranked
    intersection nearest the site's own place, within ``radius`` m, with ties broken by
    latitude then longitude so the table's order never decides (WR-06); a site with
    none that near is left out. ``to_xy(lat, lon)`` projects a ranked intersection."""
    if not fit or not places:
        return {}
    keys = sorted(fit)
    xy = np.array([to_xy(lat, lon) for lat, lon in keys], dtype=float).reshape(-1, 2)
    found: dict[Any, tuple[float, float, float]] = {}
    for site, (x, y) in places.items():
        gap = np.hypot(xy[:, 0] - x, xy[:, 1] - y)
        best = int(np.argmin(gap))  # the first of equal gaps, in sorted (lat, lon) order
        if gap[best] <= radius:
            found[site] = fit[keys[best]]
    return found


def watch(
    changes: Sequence[Mapping[str, Any]],
    age: int,
    since: tuple[int, float, float] | None,
    watch_months: int = 12 * WATCH_YEARS,
) -> tuple[str, str, bool]:
    """``(state, reason, still_seeing)`` under the watching rule (Geoff, 2026-12-18).
    A note-only change keeps the corner listed with its note. A physical change under
    ``watch_months`` old puts it on the watching list, flagged as still seeing crashes
    when its record since passes the list's test; once that old, the same test on the
    record since decides whether it is listed again or not at all. ``since`` is the
    corner's (crashes, background, shape) over the usable months since the change, or
    None without a ranking or a usable month."""
    if watch_months < 0:
        raise ValueError(f"watch_months must be 0 or more, not {watch_months}")
    counted = [c for c in changes if not c.get("note_only")]
    if not counted:
        return NOTED, str(changes[0]["note_only"]), False
    passes = since is not None and listed_since(*since)
    if age < watch_months:
        return WATCHING, "watch_years", passes
    if since is None:
        return WATCHING, "no_record", False
    return (NOTED, "listed_since", False) if passes else (CLEARED, "not_since", False)


def study(
    events: pd.DataFrame,
    changed: Sequence[Mapping[str, Any]],
    unchanged: Iterable[Any],
    start: int,
    last: int,
    flagged: set[tuple[str, int]],
    drop: int = DROP,
    rho: float | None = None,
    by_share: bool = False,
    margin: float = LOWER_MARGIN,
    ranking: Mapping[Any, tuple[float, float, float]] | None = None,
    watch_months: int = 12 * WATCH_YEARS,
) -> dict[str, Any]:
    """Each changed corner's counts and word, the city line, and ``rho``.

    ``ranking``, by site: the ranking's background bike crashes over its years and the
    prior shape, for the watching rule (``watch``), which then sets ``state`` and
    ``reason``; the share test's verdict is kept as ``share_state`` and
    ``share_reason``, a tool's figures that no page shows.

    ``events``: placed crashes with ``site``, ``month``, ``agency`` and ``bike``
    (``corner_change.load``); ``changed``: corners as ``past_changes.corners`` gives
    them, judged from their latest confirmed physical change (the first change when
    every one is note-only), with each earlier physical one in ``history``; ``unchanged``: the sites with no
    recorded change, planned or built, to estimate ``rho`` from, unless ``rho`` is
    given.  Without ``ranking``, ``state`` and ``reason`` follow ``standing``, by
    share of its agency's bike crashes when ``by_share``."""
    if drop < 0:
        raise ValueError("drop must be 0 or more months")
    if watch_months < 0:
        raise ValueError(f"watch_months must be 0 or more, not {watch_months}")
    if rho is not None and not (math.isfinite(rho) and 0 <= rho < 1):
        raise ValueError(f"rho must be at least 0 and below 1, not {rho}")
    bike = unflagged(events[events.bike & events.month.between(start, last)], flagged)
    rates = agency_rates(bike.month, bike.agency, start, last)
    city_agency = (
        str(bike.agency.astype(str).value_counts().sort_index().idxmax()) if len(bike) else ""
    )
    by_site = dict(iter(bike.groupby("site")))
    # Serious bike crashes on record at each site, in any year: the dated line is a fact
    # of the record, not a count to test, so flagged and late years stay in (WR-01).
    worst = (
        events[events.bike & events.serious.astype(bool)]
        if "serious" in events
        else events.iloc[:0]
    )
    serious_months = {site: g.month.to_numpy(int) for site, g in worst.groupby("site")}
    by_agency = {str(a): g.month.to_numpy(int) for a, g in bike.groupby(bike.agency.astype(str))}

    def series(site: Any) -> tuple[np.ndarray, np.ndarray, np.ndarray, str]:
        own = by_site.get(site)
        agency = (
            str(own.agency.astype(str).value_counts().sort_index().idxmax())
            if own is not None and len(own)
            else city_agency
        )
        months = kept(agency, start, last, flagged)
        weights = np.array([rates.get((agency, m // 12 + 2000), 0.0) for m in months])
        # A month the agency recorded nothing in that year has no expected share: its
        # crashes cannot be weighed against it, so they are left out with it.
        months, weights = months[weights > 0], weights[weights > 0]
        crashes = own.month.to_numpy(int) if own is not None else np.array([], dtype=int)
        crashes = crashes[np.isin(crashes, months)]
        return crashes, months, weights, agency

    if rho is None:
        rho, used = scatter(series(site)[:3] for site in unchanged if site in by_site)
        source = "estimated"
        if used < MIN_SCATTER:
            source = f"default (only {used} unchanged corners with 2+ bike crashes)"
            rho = DEFAULT_SCATTER
        elif not (math.isfinite(rho) and 0 <= rho <= MAX_SCATTER):
            source = f"default (estimate {rho} out of range)"
            rho = DEFAULT_SCATTER
    else:
        used, source = 0, "given"
    rows = []
    for corner in changed:
        # The latest confirmed physical change sets the clock (paint-only and ends-here
        # changes do not); an earlier one is kept as history, with bike crashes a year
        # before it and from it until the latest (Geoff's default, 2026-12-17).
        # With only note-only changes, the first of them dates the corner, as before (CS-10).
        physical = [
            month_number(str(c["month"])) for c in corner["changes"] if not c.get("note_only")
        ]
        month = (
            max(physical)
            if physical
            else min(month_number(str(c["month"])) for c in corner["changes"])
        )
        crashes, months, weights, agency = series(corner["site"])
        until = months < month
        history = [
            {"month": month_text(m0)}
            | {
                side: {k: v for k, v in r.items() if k in ("crashes", "months", "per_year")}
                for side, r in per_year(crashes[crashes < month], months[until], m0).items()
            }
            for m0 in sorted(set(physical) - {month})
        ]
        own = by_site.get(corner["site"])
        same = (
            own[own.agency.astype(str) == agency].month.to_numpy(int)
            if own is not None
            else np.array([], dtype=int)
        )
        rate = per_year(crashes, months, month, by_agency.get(agency), same)
        state, reason = standing(corner["changes"], rate, last - month, by_share, margin)
        share_state, share_reason, still = state, reason, False
        if ranking is not None:
            after = months > month + GAP_MONTHS
            fit = ranking.get(corner["site"])
            whole = float(weights.sum())
            # The list's own test on the months since: the background scaled to them by
            # the agency's share of bike crashes in them, and the prior shape the ranking
            # gives a background that size (``background ** (2 - p) / alpha``), as it
            # would for any corner with that record.
            part = float(weights[after].sum()) / whole if whole > 0 else 0.0
            since_bits = (
                (
                    int((crashes > month + GAP_MONTHS).sum()),
                    fit[0] * part,
                    fit[1] * part ** (2 - fit[2]),
                )
                if fit is not None and after.any() and part > 0
                else None
            )
            state, reason, still = watch(corner["changes"], last - month, since_bits, watch_months)
        # A fatal or severe-injury bike crash since the change gets a dated line of its
        # own, whatever the counts say (Geoff, 2026-12-18); not the "still seeing" flag.
        serious = sorted(
            {int(m) // 12 + 2000 for m in serious_months.get(corner["site"], []) if m > month}
        )
        found = split(crashes, months, weights, month, drop)
        bad = sorted(y for a, y in flagged if a == agency and y >= month // 12 + 2000)
        row: dict[str, Any] = {
            "site": corner["site"],
            "name": corner["name"],
            "month": month_text(month),
            "history": history,
            "changes": list(corner["changes"]),
            "rate": rate,
            "state": state,
            "reason": reason,
            "still_seeing": still,
            "serious_years": serious,
            "watch_years": watch_months // 12 if ranking is not None else None,
            "share_state": share_state,
            "share_reason": share_reason,
            "by_share": by_share,
            "margin": margin,
            "flagged_since": bad,
        }
        since, total, share, before_months, since_months = found
        row |= {
            "since": since,
            "total": total,
            "months_before": before_months,
            "months_since": since_months,
        }
        # Too few months left to measure since the change (flagged reporting years out):
        # nothing to test, though old enough for a word; the counts stay shown.
        thin = last - month >= TOO_SOON and since_months < MIN_SINCE
        if share is None or total == 0 or thin:
            rows.append(row | {"word": NONE, "share": None, "expected": None})
            continue
        low, high = tails(since, total, share, rho)
        row |= {
            "share": share,
            "expected": round(total * share, 1),
            "chance_this_low": round(low, 4),
            "chance_this_high": round(high, 4),
            "word": SOON if last - month < TOO_SOON else word(since, total, share, rho),
        }
        rows.append(row)
    return {
        "scatter": round(rho, 4),
        "scatter_from": source,
        "scatter_corners": used,
        "drop_months": drop,
        "corners": rows,
        "city": city_line(rows, rho),
    }


def main(argv: Sequence[str] | None = None) -> None:
    import yaml
    from pyproj import Transformer

    from bike_safety_ca.checks.corner_change import load, nearest_site
    from bike_safety_ca.checks.past_changes import corners, start_month
    from bike_safety_ca.config import load as load_config
    from bike_safety_ca.io import crs_tag

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="city settings (YAML)")
    parser.add_argument("--processed", type=Path, required=True, help="the city's built folder")
    parser.add_argument(
        "--changes", type=Path, nargs="+", default=[Path("config/streets/changes.yaml")]
    )
    parser.add_argument("--out", type=Path, required=True, help="the city's output folder")
    parser.add_argument("--drop", type=int, default=DROP, help="months before the change left out")
    parser.add_argument(
        "--watch-years",
        type=int,
        default=WATCH_YEARS,
        help="years a changed corner is watched before it is ranked again on its record since",
    )
    parser.add_argument("--scatter", type=float, help="use this rho instead of estimating it")
    parser.add_argument(
        "--keep-flagged",
        action="store_true",
        help="keep years of flagged police reporting: the agency's own yearly bike crashes"
        " weigh each month, so a fall that hits every street alike cancels (used for Los"
        " Altos, whose remaining reports look evenly spread, December 2026)",
    )
    parser.add_argument(
        "--margin",
        type=float,
        default=LOWER_MARGIN,
        help="how much lower, as a fraction of the before figure, a changed corner's"
        " figure since must be in the old share comparison (share_state, for checks;"
        f" it does not set the list) (default {LOWER_MARGIN})",
    )
    parser.add_argument(
        "--by-rate",
        action="store_true",
        help="in the old share comparison (share_state, for checks; it does not set the"
        " list), use bike crashes a year, not the share of the police agency's bike"
        " crashes (the city's judge_by_share)",
    )
    parser.add_argument(
        "--area-crashes",
        type=Path,
        help="the crash folder whose table, with the neighbouring cities, the flagged"
        " reporting years are judged from: the one the report's caution reads (default: the"
        " city's own, which a city-only table cannot judge)",
    )
    args = parser.parse_args(argv)
    try:
        check_margin(args.margin)
    except ValueError as error:
        parser.error(str(error))
    if args.drop < 0:
        parser.error("--drop must be 0 or more")
    if args.watch_years < 1:
        parser.error("--watch-years must be 1 or more")
    if args.scatter is not None and not (math.isfinite(args.scatter) and 0 <= args.scatter < 1):
        parser.error("--scatter must be at least 0 and below 1")
    config = load_config(args.config)
    sites, _, events = load(config, args.processed)
    marked = flagged_years(
        args.area_crashes or args.processed / "crashes", config, keep=args.keep_flagged
    )
    to_xy = Transformer.from_crs("EPSG:4326", config.crs, always_xy=True)

    def site_at(lat: float, lon: float) -> Any:
        return nearest_site(sites.geometry, *to_xy.transform(lon, lat))

    slug = config.city.lower().replace(" ", "-")
    items = [item for path in args.changes for item in (yaml.safe_load(path.read_text()) or [])]
    changed, missed = corners(items, slug, site_at)
    near_any = {
        site_at(*(float(x) for x in item["at"]))
        for item in items
        if item.get("city") == slug and "at" in item
    }
    table = pd.read_parquet(
        args.processed / "crashes" / f"crashes_merged_{crs_tag(config.crs)}.parquet",
        columns=["collision_date", "injury_crash", "possible_duplicate_of"],
    )
    dates = pd.to_datetime(table.collision_date)
    start = start_month(dates.min(), config.first_year)
    latest = (dates.max().year - 2000) * 12 + dates.max().month - 2  # latest month left out
    injury = table.injury_crash.astype(bool) & table.possible_duplicate_of.isna()
    last = complete_through(month_of(dates[injury]), latest)
    found = study(
        events,
        changed,
        [s for s in sites.index if s not in near_any],
        start,
        last,
        marked,
        args.drop,
        args.scatter,
        by_share=config.judge_by_share and not args.by_rate,
        margin=args.margin,
        ranking=by_site(
            ranking_fit(args.out / RANKING),
            {
                c["site"]: (float(sites.geometry[c["site"]].x), float(sites.geometry[c["site"]].y))
                for c in changed
            },
            lambda lat, lon: to_xy.transform(lon, lat),
        ),
        watch_months=12 * args.watch_years,
    )
    to_ll = Transformer.from_crs(config.crs, "EPSG:4326", always_xy=True)
    for row in found["corners"]:
        # Where the intersection is, for the reports and the map to find the corner by.
        point = sites.geometry[row.pop("site")]
        lon, lat = to_ll.transform(point.x, point.y)
        row["at"] = [round(float(lat), 6), round(float(lon), 6)]
    found["changes_not_placed"] = missed
    found["records_through"] = month_text(last)
    found["months_still_filling"] = latest - last
    found["radius_m"] = RADIUS_M
    found["reporting"] = reporting_assessed(config, keep=args.keep_flagged)
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / FILE
    target.write_text(json.dumps(found, indent=1, ensure_ascii=False, allow_nan=False) + "\n")
    line = found["city"]
    print(
        f"{len(changed)} changed corners; rho {found['scatter']} ({found['scatter_from']}); "
        f"city line: {line['since']} since, {line['expected']} expected; wrote {target}"
    )


if __name__ == "__main__":
    main()
