"""Has police reporting changed?  ``python -m bike_safety_ca.checks.reporting --config ...``.

A ranking built from police reports treats a fall in reports as a fall in
crashes.  Departments change records systems, stop filing some kinds of
report, or file under another agency's code, and California's move from
SWITRS to CCRS is a time when this is likely.  Run this before trusting any
comparison across years or across cities.

For each reporting agency and year it counts injury crashes, bike injury
crashes, and the share of injury crashes found only in CCRS (not in the TIMS
export).  A year is flagged when the agency's count is far below or far above
its own typical year, and the other agencies did not move the same way (the
rule in ``crashes.tims.agency_reporting_gaps``).  So a moderate region-wide
fall such as 2020 is not flagged, though a collapse shared by every agency
is, and one agency's change is never flagged against another.  A flag is a "fall" or "rise" (under 0.4 of the typical year, or
over 2.5 times it) or a "possible" one that is worth a look (under 0.6, or
over 1.67 times).  Bike crashes are too few at the other agencies to show a
shared fall, so the region's injury crashes can also excuse one as shared,
never add a mark.  An unfinished last year, whose latest months are thin as
reports arrive late, is marked only for a "fall", and a rise in the years
before a collapse is judged again against the level before it, which can only
weaken or clear it.

Two more pictures show what changed.  Reports per quarter by report format
show when each agency moved to CCRS and whether its volume held up afterwards.
Injury crashes per year by severity show a change in how injuries are graded,
which moves crashes between severities without changing the total.

A table of lasting changes of level (``level_steps``) lists each agency whose
yearly count settles at a new level, in all injury crashes or at one
severity, with the year and the level before and after.  It catches what the
yearly flags miss: a step smaller than their lines, and a department that
stops filing its least serious crashes, or grades them differently, while
its total holds.  A gap that opens and closes again may have no row there;
the yearly flags show it.

It writes the tables as CSV and one picture per measure, a small chart per
agency, to ``output/reporting/``.

A flag is a prompt to ask the department, not proof: real crashes can fall
too.  All figures are totals per agency and year.
"""

from __future__ import annotations

import argparse
import logging
import math
import re
from pathlib import Path
from typing import Any

import pandas as pd

from bike_safety_ca import config as settings
from bike_safety_ca.crashes.tims import (
    FALL,
    FULL_YEAR,
    POSSIBLE_FALL,
    POSSIBLE_RISE,
    RISE,
    agency_reporting_gaps,
)
from bike_safety_ca.io import crs_tag

COLUMNS = [
    "merged_id",
    "CASE_ID",
    "COLLISION_SEVERITY",
    "year",
    "collision_date",
    "reporting_agency",
    "CITY",
    "source",
    "injury_crash",
    "bike_involved",
    "possible_duplicate_of",
]
MEASURES = {
    "injury_crashes": ("Injury crashes reported per year", 20.0),
    "cyclist_injury_crashes": ("Bike injury crashes reported per year", 8.0),
}
CCRS_ONLY = "ccrs_only_share"
FORMAT, SEVERITY = "reports_by_format", "injury_crashes_by_severity"
# Report formats.  TIMS does not document this: it is read from the style of
# the case number.  Reports that local police file through CCRS carry an
# eight-digit number starting with 8; earlier ones have seven digits, and the
# Highway Patrol's own numbers (eight digits starting with 9) predate CCRS.
# These are conventions inferred from the numbers, not a documented field: a
# number in none of the known styles is shown as "not recognised", never
# counted as the earlier format.
EARLIER, CCRS_FORMAT, CCRS_ALONE, UNRECOGNISED = (
    "Earlier format (SWITRS), inferred",
    "CCRS format, inferred",
    "In CCRS only, not in the TIMS export",
    "Case number style not recognised",
)
FORMAT_COLOURS = {
    EARLIER: "#0072b2",
    CCRS_FORMAT: "#e69f00",
    CCRS_ALONE: "#f3d48a",
    UNRECOGNISED: "#999999",
}
# COLLISION_SEVERITY codes, least severe first, on one hue from light to dark.
SEVERITIES = {
    "4": "Complaint of pain",
    "3": "Visible injury",
    "2": "Serious injury",
    "1": "Fatal",
}
NO_SEVERITY = "Not recorded"
# A lasting step in an agency's yearly counts (``level_step``): the new level under
# 0.6 of the old or over 1.67 times it, three years or more on each side, and a
# level of 20 a year on the higher side.
STEP_RATIO, STEP_YEARS, STEP_LEVEL = 0.6, 3, 20.0
STEPS, ALL_INJURY = "level_steps", "All injury crashes"
FEWER, MORE, REGRADED = "fewer reports", "more reports", "regraded"
# A step at one severity is called regrading when the other severities change the
# opposite way by between this share of it and the inverse (a half to twice).
REGRADED_SHARE = 0.5
# ...and only when that severity is a fifth or more of the agency's injury crashes at
# its higher level, in the same years: beside a much larger group, the group's own drift decides the share.
REGRADED_BAND = 0.2
SEVERITY_COLOURS = dict(
    zip(SEVERITIES.values(), ["#c6dbef", "#6baed6", "#2171b5", "#08306b"], strict=True)
) | {NO_SEVERITY: "#c4c4c4"}
# The check of minor-injury recording (``minor_injury_change``): the two least
# severe grades, per year, in a later period against an earlier one.  2020 is in neither.
MINOR = ("3", "4")
MINOR_BEFORE, MINOR_AFTER = (2016, 2019), (2021, 2024)
MINOR_FALL, MINOR_RISE = 0.5, 1.5
# Not judged when more than this share of a period's injury crashes has no severity.
MINOR_UNGRADED = 0.1
CHANGED, STEADY, NOT_ASSESSABLE = "flagged", "not flagged", "not assessable"
LINE, FLAG, INK, MUTED, GRID = "#2f6fb5", "#b3261e", "#1f2328", "#6b7280", "#e5e7eb"


def load(
    folder: Path,
    crs: str,
    first_year: int,
    unknown: bool = False,
    columns: list[str] | None = None,
) -> pd.DataFrame:
    """Injury crashes, possible duplicate reports removed, located or not.

    Reports with no agency are left out unless ``unknown``: ``city_drops`` counts them
    in a city's total."""
    path = folder / f"crashes_merged_{crs_tag(crs)}.parquet"
    crashes = pd.read_parquet(path, columns=columns or COLUMNS)
    kept = crashes[
        crashes.possible_duplicate_of.isna()
        & crashes.injury_crash.astype(bool)
        & crashes.year.ge(first_year)
    ].copy()
    kept["year"] = kept.year.astype(int)
    kept["reporting_agency"] = kept.reporting_agency.astype("string").fillna("").str.strip()
    return kept if unknown else kept[kept.reporting_agency.ne("")]


def agency_names(crashes: pd.DataFrame) -> pd.Series:
    """A label per agency code: the code and the city most of its reports name."""
    city = crashes.CITY.astype("string").str.title().fillna("no city")
    top = city.groupby(crashes.reporting_agency).agg(lambda s: s.value_counts().index[0])
    return top.index.to_series() + " · mostly " + top


def all_years(crashes: pd.DataFrame) -> list[int]:
    """Every year from the first crash to the last; empty for an empty table."""
    if crashes.year.notna().sum() == 0:
        return []
    return list(range(int(crashes.year.min()), int(crashes.year.max()) + 1))


def yearly(crashes: pd.DataFrame, years: list[int] | None = None) -> pd.DataFrame:
    """Crashes per agency (rows) and year (columns), every year present.

    ``years`` sets the columns, so that a subset with no crashes in some
    years (or none at all) still lines up with the full table."""
    years = all_years(crashes) if years is None else years
    table = pd.crosstab(crashes.reporting_agency, crashes.year)
    return table.reindex(columns=years, fill_value=0)


def flags(
    crashes: pd.DataFrame,
    min_baseline: float,
    span: tuple[int, int] | None = None,
    records_to: pd.Timestamp | None = None,
    region_from: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """The agency-years whose count is far from the agency's typical year, either way.

    ``change`` says which: a "fall" or "rise", or a "possible" one that is
    worth a look.  ``span`` is the first and last year of the whole record,
    and ``records_to`` its last crash date, when ``crashes`` is a subset of it.
    ``region_from`` is the region's move to excuse against (see
    ``agency_reporting_gaps``).
    """
    found = judged(crashes, min_baseline, span, records_to, region_from)
    kept = found.loc[found.change.ne("")]
    return kept.drop(columns="reporting_gap").reset_index(drop=True)


def judged(
    crashes: pd.DataFrame,
    min_baseline: float,
    span: tuple[int, int] | None = None,
    records_to: pd.Timestamp | None = None,
    region_from: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Every agency-year as ``agency_reporting_gaps`` judges it, marked or not."""
    return agency_reporting_gaps(
        crashes.assign(JURIS=crashes.reporting_agency),
        min_baseline=min_baseline,
        span=span,
        records_to=records_to,
        region_from=region_from,
    )


def region_moves(judgement: pd.DataFrame) -> pd.DataFrame:
    """The region's move per agency (rows) and year (columns) from ``judged``'s table."""
    return judgement.pivot(index="reporting_agency", columns="year", values="region_ratio")


def ccrs_only_share(crashes: pd.DataFrame) -> pd.DataFrame:
    """Share of each agency-year's injury crashes that are in CCRS but not the TIMS export.

    Blank where the agency reported fewer than 10 injury crashes that year.
    """
    total = yearly(crashes)
    only = yearly(crashes[crashes.source.eq("ccrs")], all_years(crashes))
    only = only.reindex(total.index, fill_value=0)
    return (only / total.where(total.ge(10))).round(3)


def report_format(crashes: pd.DataFrame) -> pd.Series:
    """Each report's format, read from the style of its TIMS case number (see above)."""
    case = crashes.CASE_ID.astype("string").fillna("").str.strip()
    out = pd.Series(UNRECOGNISED, index=crashes.index)
    # Made-up records from ``bike_safety_ca.demo`` carry a "SYN-" prefix.
    out[case.str.fullmatch(r"(?:SYN-)?(?:\d{7}|9\d{7})")] = EARLIER
    out[case.str.fullmatch(r"(?:SYN-)?8\d{7}")] = CCRS_FORMAT
    out[crashes.source.eq("ccrs")] = CCRS_ALONE
    return out


def by_format(crashes: pd.DataFrame) -> pd.DataFrame:
    """Injury crash reports per agency and quarter in each format.

    Starts two years before the first CCRS-format report.  Empty when the
    tables hold no TIMS export, since the format cannot then be told.
    """
    kind = report_format(crashes)
    if not crashes.source.eq("tims").any() or not kind.eq(CCRS_FORMAT).any():
        return pd.DataFrame(columns=list(FORMAT_COLOURS))
    quarter = pd.to_datetime(crashes.collision_date).dt.to_period("Q")
    start = quarter[kind.eq(CCRS_FORMAT)].min() - 8
    keep = quarter.ge(start)
    table = pd.crosstab([crashes.reporting_agency[keep], quarter[keep]], kind[keep])
    agencies = list(table.index.get_level_values(0).unique())
    quarters = list(pd.period_range(start, quarter.max(), freq="Q"))
    full = pd.MultiIndex.from_tuples(
        [(a, q) for a in agencies for q in quarters], names=["reporting_agency", "quarter"]
    )
    return table.reindex(index=full, columns=list(FORMAT_COLOURS), fill_value=0)


def by_severity(crashes: pd.DataFrame) -> pd.DataFrame:
    """Injury crashes per agency and year at each severity.

    A crash with no usable severity is counted as "Not recorded", so each
    row adds up to the agency's injury crashes that year.
    """
    severity = crashes.COLLISION_SEVERITY.astype("string").str.strip().map(SEVERITIES)
    severity = severity.fillna(NO_SEVERITY)
    known = crashes.year.notna()
    table = pd.crosstab([crashes.reporting_agency[known], crashes.year[known]], severity[known])
    agencies = list(table.index.get_level_values(0).unique())
    full = pd.MultiIndex.from_tuples(
        [(a, y) for a in agencies for y in all_years(crashes)], names=["reporting_agency", "year"]
    )
    table = table.reindex(index=full, columns=list(SEVERITY_COLOURS), fill_value=0)
    return table if table[NO_SEVERITY].any() else table.drop(columns=NO_SEVERITY)


def minor_injury_change(
    crashes: pd.DataFrame,
    before: tuple[int, int] = MINOR_BEFORE,
    after: tuple[int, int] = MINOR_AFTER,
) -> dict[str, Any]:
    """Has the recording of minor-injury crashes changed between two periods?

    ``crashes`` is an area's injury crashes (``year``, ``COLLISION_SEVERITY``),
    every agency together.  ``ratio`` is the minor-injury crashes per year
    (visible injury and complaint of pain) in ``after`` over the same in
    ``before``, both ends of a period included.  ``verdict`` is ``CHANGED``
    when the ratio is under ``MINOR_FALL`` or over ``MINOR_RISE``, and
    ``STEADY`` otherwise.  It is ``NOT_ASSESSABLE``, with a ``reason``, when
    a year of either period has no injury crash at all, when more than
    ``MINOR_UNGRADED`` of a period's injury crashes have no severity, or when
    the earlier period has no minor-injury crash: none of those is a
    measured zero.

    A flag is a change in the count, whatever its cause: fewer crashes,
    fewer reports and a change of grading all look the same here.  A total
    can also hide one agency's change behind another's.
    """
    severity = crashes.COLLISION_SEVERITY.astype("string").str.strip()
    graded, minor = severity.isin(list(SEVERITIES)), severity.isin(list(MINOR))
    found: dict[str, Any] = {"ratio": float("nan"), "verdict": NOT_ASSESSABLE, "reason": ""}
    reasons = []
    for name, (first, last) in (("before", before), ("after", after)):
        within = crashes.year.between(first, last)
        years = last - first + 1
        found[f"minor per year {name}"] = int((minor & within).sum()) / years
        found[f"ungraded share {name}"] = (
            float((~graded & within).sum() / within.sum()) if within.any() else float("nan")
        )
        empty = sorted(set(range(first, last + 1)) - set(crashes.year[within].astype(int)))
        if empty:
            reasons.append(f"no injury crash in {', '.join(map(str, empty))}")
        elif found[f"ungraded share {name}"] > MINOR_UNGRADED:
            reasons.append(f"severity not recorded for many crashes in {first}-{last}")
    if not reasons and not found["minor per year before"] > 0:
        reasons.append(f"no minor-injury crash in {before[0]}-{before[1]}")
    if reasons:
        return found | {"reason": "; ".join(reasons)}
    ratio = found["minor per year after"] / found["minor per year before"]
    changed = ratio < MINOR_FALL or ratio > MINOR_RISE
    return found | {"ratio": ratio, "verdict": CHANGED if changed else STEADY}


def level_step(
    counts: pd.Series,
    ratio: float = STEP_RATIO,
    min_years: int = STEP_YEARS,
    min_level: float = STEP_LEVEL,
) -> tuple[int, float, float] | None:
    """A lasting change of level in yearly counts: (first year of the new level, before, after).

    The years are split in two at every point that leaves ``min_years`` on
    each side.  A split counts when the smaller side's median is under
    ``ratio`` times the larger's, the larger is at least ``min_level``, and at
    most one year lies on the wrong side of the midpoint between the two
    levels (their geometric mean, or half the larger where the smaller is
    zero), and that year is not one of the two at the split.  Of the splits that count, the one with the fewest years out of
    place wins, then the largest change.  None when no split counts.

    One step at most is reported, and a gap that opens and closes again may
    show as one of its two steps or as none: the year-by-year flags are for
    that.
    """
    best: tuple[int, float, int, float, float] | None = None
    for i in range(min_years, len(counts) - min_years + 1):
        early, late = counts.iloc[:i], counts.iloc[i:]
        before, after = float(early.median()), float(late.median())
        low, high = min(before, after), max(before, after)
        if high < min_level or low >= ratio * high:
            continue
        middle = math.sqrt(low * high) if low else high / 2
        fell = after < before
        # A year exactly at the midpoint is on neither side, so never out of place.
        wrong_early = early.lt(middle) if fell else early.gt(middle)
        wrong_late = late.gt(middle) if fell else late.lt(middle)
        misplaced = int(wrong_early.sum() + wrong_late.sum())
        # A year out of place right at the split means the split belongs elsewhere.
        if misplaced > 1 or wrong_early.iloc[-1] or wrong_late.iloc[0]:
            continue
        size = math.log((high + 1) / (low + 1))
        if best is None or (misplaced, -size) < (best[0], -best[1]):
            best = (misplaced, size, int(counts.index[i]), before, after)
    return None if best is None else best[2:]


def level_steps(crashes: pd.DataFrame) -> pd.DataFrame:
    """Lasting changes of level per agency: in all injury crashes and at each severity.

    One row per agency and measure that has a step (see ``level_step``), over
    the finished years.  For a step at one severity, ``other_before`` and
    ``other_after`` are the agency's typical yearly crashes at every other
    severity on each side of it, and ``moved`` is the share of the change
    that they took up in the opposite direction.  ``kind`` reads that share:
    "regraded" from a half to twice the change (the crashes are still
    reported, at another severity) where this severity is a fifth or more of
    the agency's injury crashes, otherwise "fewer reports" or "more
    reports": under a half the others did not take it up, and over twice they
    changed by far more than this severity did, for some other reason.  A step in all
    injury crashes is always one of the last two.
    """
    columns = [
        "reporting_agency", "measure", "from_year", "before", "after", "ratio",
        "other_before", "other_after", "moved", "kind",
    ]  # fmt: skip
    years = all_years(crashes)
    if years and last_year_ends(crashes) is not None:
        years = years[:-1]
    severity = crashes.COLLISION_SEVERITY.astype("string").str.strip().map(SEVERITIES)
    rows = []
    if not years:
        return pd.DataFrame(columns=columns)
    for agency, mine in crashes.groupby("reporting_agency"):
        total = mine.year.value_counts().reindex(years, fill_value=0)
        band = severity.loc[mine.index]
        bands = {
            name: mine.year[band.eq(name)].value_counts().reindex(years, fill_value=0)
            for name in SEVERITIES.values()
        }
        for measure, counts in {ALL_INJURY: total, **bands}.items():
            step = level_step(counts)
            if step is None:
                continue
            year, before, after = step
            row: dict[str, object] = {
                "reporting_agency": agency,
                "measure": measure,
                "from_year": year,
                "before": before,
                "after": after,
                "ratio": round(after / before, 3) if before else float("nan"),
                "kind": FEWER if after < before else MORE,
            }
            if measure != ALL_INJURY:
                other = total - counts
                was = float(other[other.index < year].median())
                now = float(other[other.index >= year].median())
                moved = (now - was) / (before - after)
                row |= {"other_before": was, "other_after": now, "moved": round(moved, 2)}
                high, beside = (before, was) if before > after else (after, now)
                sizeable = high >= REGRADED_BAND * (high + beside)
                if sizeable and REGRADED_SHARE <= moved <= 1 / REGRADED_SHARE:
                    row["kind"] = REGRADED
            rows.append(row)
    return pd.DataFrame(rows, columns=columns)


# A department's lasting fall is told on the city's pages when it files at least this
# share of the city's injury crashes (Geoff's choice, 2026-12-06).
DROP_SHARE = 0.2
# What ``city_drops`` reads: no severity, which older merged tables may lack.
DROP_FIELDS = [
    "year", "collision_date", "reporting_agency", "CITY", "possible_duplicate_of", "injury_crash",
]  # fmt: skip
# A recent stop: in the last year of records a department files under this share of its
# usual yearly reports in the city.  Far below the step's ratio, since the latest months
# are always short of reports that come in late.
STOP_RATIO = 0.25
# ``to_month`` (YYYY-MM) is set for a recent stop, whose ``after`` is the reports in the
# year of records to that month; blank for a step from ``from_year``.  ``until_year`` is
# the last year of a step's lower level where the department's reports came back after
# it (a gap: Palo Alto 2023-2025); blank where the step lasts to the end of the records.
# For a recent stop still filing some whose count in the 12 calendar months to the city's
# own last month does not agree with the area's year, both are kept (RW-01, RW-02):
# ``after`` and ``to_month`` stay the area's, which decided it is a stop and whether it is
# a complete one, ``to_date`` (YYYY-MM-DD) is the day the area's year ends on, and
# ``city_after`` and ``city_month`` (YYYY-MM) are the city's calendar count and its last
# month.  All three are blank otherwise.
DROP_COLUMNS = [
    "reporting_agency", "share", "from_year", "before", "after", "to_month", "until_year",
    "to_date", "city_after", "city_month",
]  # fmt: skip
# The departments named in the warnings, by the code the records give them.  Codes from
# 9000 are California Highway Patrol area offices; any other code not listed here is
# named by its code alone.
AGENCIES = {
    "0101": "Alameda Police Department",
    "0106": "Hayward Police Department",
    "4300": "Santa Clara County Sheriff's Office",
    "4305": "Los Altos Police Department",
    "4312": "Palo Alto Police Department",
    "4314": "Santa Clara Police Department",
    "4905": "Santa Rosa Police Department",
}


def _agency_who(code: object, city: str) -> tuple[str, str, str]:
    """A department as the warnings' subject, plainly: its name ("Los Altos police"), the
    word that joins what it filed ("who" for police, "which" for an office), and where it
    filed, said only for a department that is not named for ``city``."""
    code = str(code).strip()
    name = AGENCIES.get(code, "")
    if name.endswith(" Police Department"):
        place = name.removesuffix(" Police Department")
        return f"{place} police", "who", "" if place == city else f" in {city}"
    if name:
        return f"the {name}", "which", f" in {city}"
    if re.fullmatch(r"9\d{3}", code):
        return "the California Highway Patrol", "which", f" in {city}"
    return f"one police agency (code {code})", "which", f" in {city}"


def city_drops(crashes: pd.DataFrame, city: str, share: float = DROP_SHARE) -> pd.DataFrame:
    """Lasting falls in the injury crash reports a department files in a city.

    ``crashes`` is ``load``'s table for the area, reports with no agency kept
    (``unknown``): they count in the city's total, though no department is named for
    them.  A department counts when it files at least ``share`` of the injury crashes
    naming ``city``.  Its yearly reports in the city are taken over every finished year
    of the area's records, so a stop to nothing is seen, and a fall is a ``level_step``
    down.  Only reports in the city are counted: a department's fall elsewhere is not
    the city's.
    """
    named = crashes.CITY.astype("string").str.upper().eq(city.upper()).fillna(False)
    mine = crashes[named]
    years = all_years(crashes)
    if years and last_year_ends(crashes) is not None:
        years = years[:-1]
    if mine.empty or not years:
        return pd.DataFrame(columns=DROP_COLUMNS)
    known = mine[mine.reporting_agency.astype("string").fillna("").ne("")]
    shares = known.reporting_agency.value_counts() / len(mine)
    rows = []
    for agency in shares.index[shares.ge(share)]:
        counts = known.year[known.reporting_agency.eq(agency)].value_counts()
        step = level_step(counts.reindex(years, fill_value=0))
        if step is not None and step[2] < step[1]:
            rows.append(
                [agency, round(float(shares[agency]), 3), *_gap(step, counts, crashes), "", "", ""]
            )
            continue
        stop = recent_stop(known[known.reporting_agency.eq(agency)], mine, crashes)
        if stop is not None:
            rows.append([agency, round(float(shares[agency]), 3), *stop[:4], "", *stop[4:]])
    return pd.DataFrame(rows, columns=DROP_COLUMNS)


def _gap(
    step: tuple[int, float, float], counts: pd.Series, crashes: pd.DataFrame
) -> tuple[int, float, float, str, str]:
    """A fall ``level_step`` found, and whether the department's reports came back after it.

    ``counts`` is the department's yearly reports in the city, ``crashes`` the area's.  The
    years from the step to the last of the records are read, the last one scaled up to a
    full year when the records end partway through it.  Where the latest of them are back
    above the midpoint between the two levels (as ``level_step`` draws it), the lower level
    ended with the year before them: its median over those years is the new ``after`` and
    that year the ``until_year``.  Otherwise the step lasts: (from_year, before, after,
    "", "").  ``level_step`` allows one year out of place, so a single year back at the
    end of the finished years shows as a step, not a gap, without this.
    """
    first, before, after = step
    last = pd.to_datetime(crashes.collision_date).max()
    years = list(range(first, int(last.year) + 1)) if not pd.isna(last) else []
    level = counts.reindex(years, fill_value=0).astype(float)
    if years and last_year_ends(crashes) is not None:
        level.iloc[-1] *= 365 / max(int(last.day_of_year), 1)
    middle = math.sqrt(after * before) if after else before / 2
    back = 0
    while back < len(level) - 1 and level.iloc[-1 - back] > middle:
        back += 1
    if back == 0:
        return first, before, after, "", ""
    low = level.iloc[: len(level) - back]
    if low.gt(middle).any():
        # The years before the return are not all low: no single gap to name.
        return first, before, after, "", ""
    # Counted years only: the scaled-up last year is never among the low ones.
    gap = counts.reindex(low.index, fill_value=0)
    return first, before, float(gap.median()), "", str(int(low.index[-1]))


def recent_stop(
    agency: pd.DataFrame, city: pd.DataFrame, crashes: pd.DataFrame
) -> tuple[int, float, float, str, str, float | str, str] | None:
    """A department that has stopped, or nearly, in the last year of the records.

    ``agency`` is its reports in the city, ``city`` every report naming the city (any
    department, or none), ``crashes`` the area's, whose last crash date ends the year
    looked at.  The usual level is the median of yearly reports over the full years
    before that year's first day, at least ``STEP_YEARS`` of them; the department's must
    be at least ``STEP_LEVEL`` a year.  It is a stop when the department files under
    ``STOP_RATIO`` of its usual level in that year and the city's other reports have not
    taken up half of the fall: a change of the department filing is not a stop.  A stop
    the yearly steps cannot see yet, since they need ``STEP_YEARS`` years after it: (the
    year of that year's first day, usual level, reports in that year, its last month as
    YYYY-MM, then ``to_date``, ``city_after`` and ``city_month`` as ``DROP_COLUMNS`` says).
    None when there is no stop.
    """
    last = pd.to_datetime(crashes.collision_date).max()
    if pd.isna(last):
        return None
    found = _stop_to(last, agency, city, crashes)
    if found is None:
        return None
    # The warning names 12 calendar months: those to the city's own last record, the month
    # the city's page says its records run to (Santa Clara: records to November, a
    # neighbour's to December), with the department's reports in them counted again, even
    # when the area's records end in the same month (RW-01).  The area's year decides
    # whether it is a stop and whether any reports remain (#191).  Where the calendar count
    # agrees with it (still some, still under STOP_RATIO of the usual level) it is told in
    # place of the area's.  Where it does not, both are kept, each with the days it covers
    # (RW-01, RW-02).  None in the area's year is none in the calendar months to its last
    # month too, which lie inside it.
    usual, recent = found[1], found[2]
    mine = pd.to_datetime(city.collision_date).max()
    if recent > 0 and not pd.isna(mine):
        ends = mine.to_period("M").to_timestamp(how="end")
        starts = (ends - pd.DateOffset(months=11)).to_period("M").to_timestamp()
        when = pd.to_datetime(agency.collision_date)
        calendar = int((when.ge(starts) & when.le(ends)).sum())
        if 0 < calendar < STOP_RATIO * usual:
            return found[0], usual, float(calendar), f"{mine:%Y-%m}", "", "", ""
        return *found, f"{last:%Y-%m-%d}", float(calendar), f"{mine:%Y-%m}"
    return *found, "", "", ""


def _stop_to(
    last: pd.Timestamp, agency: pd.DataFrame, city: pd.DataFrame, crashes: pd.DataFrame
) -> tuple[int, float, float, str] | None:
    """``recent_stop``'s judgement of the year of records that ends on ``last``, the area's
    last crash date."""
    begins = (last - pd.DateOffset(years=1)) + pd.Timedelta(days=1)
    years = all_years(crashes)
    earlier = range(years[0] if years else begins.year, begins.year)
    if len(earlier) < STEP_YEARS:
        return None

    def level(rows: pd.DataFrame) -> tuple[float, int]:
        usual = float(rows.year.value_counts().reindex(earlier, fill_value=0).median())
        return usual, int(pd.to_datetime(rows.collision_date).ge(begins).sum())

    usual, recent = level(agency)
    if usual < STEP_LEVEL or recent >= STOP_RATIO * usual:
        return None
    rest_usual, rest_recent = level(city.drop(index=agency.index))
    if rest_recent - rest_usual >= (usual - recent) / 2:
        return None
    return begins.year, usual, float(recent), f"{last:%Y-%m}"


def _around(month: pd.Timestamp) -> str:
    """Roughly when a month falls, as a reader would say it: "early 2026", "late 2025"."""
    return f"{('early', 'mid', 'late')[(month.month - 1) // 4]} {month.year}"


def drop_details(drops: pd.DataFrame, city: str) -> list[str]:
    """For each fall ``city_drops`` found, only which department's reports fell and its
    counts: what follows the caution when the yearly check (``short_years``) flagged
    years, and so sets the years every page names.

    The two checks read different things: ``short_years`` judges each year against the
    area's trend, ``city_drops`` a step in one department's counts, from the first year
    of its window (a fall that came "by" then may have come well before) to the year its
    counts rose again (which can still be short of the trend). Said side by side, they
    could give a city two spans (say "2020 to 2024" and "fallen in 2021–2023, picked up
    again in 2024"), so where the yearly check has years the fall check's own words on when are
    left out and its counts stay, each with the years or months they cover."""
    out = []
    for row in drops.to_dict("records"):
        before, after = float(row["before"]), float(row["after"])
        named, which, there = _agency_who(row["reporting_agency"], city)
        who = (
            f"{named[:1].upper()}{named[1:]}, {which} filed {float(row['share']):.0%} of the"
            " city's crash reports,"
        )
        was = f"Before that {'they' if which == 'who' else 'it'} filed about {before:,.0f} a year."
        until = _year(row.get("until_year"))
        to = str(row.get("to_month") or "")
        if until is not None:
            start = int(row["from_year"])
            span = f"from {start} to {until}" if until > start else f"in {start}"
            out.append(f"{who} filed about {after:,.0f} a year{there} {span}. {was}")
        elif re.fullmatch(r"\d{4}-\d{2}", to):
            month = pd.Timestamp(f"{to}-01")
            day, mine = str(row.get("to_date") or ""), str(row.get("city_month") or "")
            if after == 0:
                out.append(f"{who} filed none{there} in the 12 months to {month:%B %Y}. {was}")
            elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) and re.fullmatch(r"\d{4}-\d{2}", mine):
                count = float(row["city_after"])
                held = "none" if count == 0 else f"{count:,.0f}"
                out.append(
                    f"{who} filed {after:,.0f}{there} in the year to"
                    f" {pd.Timestamp(day):%B %-d, %Y}, and {held} in the 12 months"
                    f" to {pd.Timestamp(f'{mine}-01'):%B %Y}. {was}"
                )
            else:
                out.append(
                    f"{who} filed {after:,.0f}{there} in the 12 months to {month:%B %Y}. {was}"
                )
        else:
            out.append(
                f"{who} {'have' if which == 'who' else 'has'} filed about {after:,.0f} a"
                f" year{there} since {int(row['from_year'])}. {was}"
            )
    return out


def notes(drops: pd.DataFrame | None, years: pd.DataFrame | None, city: str) -> list[str]:
    """The one caution every page with the city's crash figures carries, then the
    check's detail: ``short_caution`` from the yearly table ``years`` with
    ``drop_details`` when that table flagged a year (its years are the ones said), else
    ``caution`` with ``drop_notes`` from the falls table ``drops``. Either table may be
    missing (``None``); nothing when neither found anything."""
    said = short_caution(years, city) if years is not None else None
    if said:
        return [said] + ([] if drops is None else drop_details(drops, city))
    if drops is None:
        return []
    fell = caution(drops, city)
    return ([fell] if fell else []) + drop_notes(drops, city)


def drop_notes(drops: pd.DataFrame, city: str) -> list[str]:
    """The warning for each fall ``city_drops`` found, in plain words.

    It leads with what a reader needs: reporting appears to have changed, roughly when,
    and so years across the change compare with care.  Then the counts, then which
    department's reports fell, last and in brackets.  That crashes went unreported is a
    possibility, since a real fall in crashes would look the same.  The department is
    named by its code, and by name where ``AGENCIES`` knows it: where a crash happened does
    not say who reported it.  A gap that ended (``until_year``) names its years and says
    the reports came back, so the years after it are read as they are.  Where the yearly
    check flagged years, ``drop_details`` is said in its place (``notes``).
    """
    notes = []
    for row in drops.to_dict("records"):
        before, after = float(row["before"]), float(row["after"])
        named, which, _ = _agency_who(row["reporting_agency"], city)
        named = re.sub(r"^one police agency \((.*)\)$", r"the one with \1", named)
        who = (
            f" (The agency is {'the ' if which == 'who' else ''}{named}, {which} filed"
            f" {float(row['share']):.0%} of the city's reports.)"
        )
        until = _year(row.get("until_year"))
        if until is not None:
            span = f"{int(row['from_year'])}–{until}"
            notes.append(
                f"Police reporting appears to have fallen in {span}. Fewer crash reports in"
                f" {city} came from one police agency in those years: about {after:,.0f} a"
                f" year, against about {before:,.0f} a year before. Its reports picked up"
                f" again in {until + 1}. Counts for {span} may be lower than the real number"
                " of crashes, so take care comparing them with other years." + who
            )
            continue
        to = str(row.get("to_month") or "")
        if re.fullmatch(r"\d{4}-\d{2}", to):
            month = pd.Timestamp(f"{to}-01")
            # The year of records the stop is seen in starts eleven months before its last.
            # Only that year is judged, so the change came by then, perhaps well before.
            begins = month - pd.DateOffset(months=11)
            if after == 0:
                # None at all (#191): the agency has stopped filing. Only its reports are
                # missing, and the first sentence, all a collapsed warning shows, says so.
                notes.append(
                    "One police agency appears to have stopped filing crash reports in"
                    f" {city} by {_around(begins)}. It has filed none there in the 12 months"
                    f" to {month:%B %Y}, against about {before:,.0f} a year before."
                    " Crashes it would have recorded are missing, so recent years read low." + who
                )
                continue
            day, mine = str(row.get("to_date") or ""), str(row.get("city_month") or "")
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) and re.fullmatch(r"\d{4}-\d{2}", mine):
                # The area's year and the city's calendar months disagree (RW-01, RW-02):
                # the first is why it is a warning, the second what the city's own months
                # hold, told plainly and without "since then".
                ended = pd.Timestamp(day)
                began = ended - pd.DateOffset(years=1) + pd.Timedelta(days=1)
                count = float(row["city_after"])
                held = "none" if count == 0 else f"{count:,.0f}"
                notes.append(
                    f"Police reporting appears to have changed by {_around(began)}. One"
                    f" police agency filed {after:,.0f} crash report{'' if after == 1 else 's'} in {city} in the year"
                    f" to {ended:%-d %B %Y}, against about {before:,.0f} a year before. In the"
                    f" 12 months to {pd.Timestamp(f'{mine}-01'):%B %Y} it filed {held} there."
                    " Recent counts may be lower than the real number of crashes, so take"
                    " care comparing years across the change." + who
                )
                continue
            notes.append(
                f"Police reporting appears to have changed by {_around(begins)}. Far"
                f" fewer crash reports in {city} have come from one police agency since then:"
                f" {after:,.0f} in the 12 months to {month:%B %Y}, against about {before:,.0f}"
                " a year before. Recent counts may be lower than the real number of crashes,"
                " so take care comparing years across the change." + who
            )
            continue
        notes.append(
            f"Police reporting appears to have changed around {int(row['from_year'])}. Fewer"
            f" crash reports in {city} have come from one police agency since then: about"
            f" {after:,.0f} a year, against about {before:,.0f} a year before. Later counts"
            " may be lower than the real number of crashes, so take care comparing years"
            " across the change." + who
        )
    return notes


def _year(value: object) -> int | None:
    """A year written in a drops table (``until_year``), or None where it is blank."""
    text = "" if value is None or (isinstance(value, float) and math.isnan(value)) else str(value)
    match = re.fullmatch(r"(\d{4})(?:\.0)?", text.strip())
    return int(match.group(1)) if match else None


def _number(value: object) -> float | None:
    """A table cell as a number; None when it is blank or not one."""
    try:
        number = float(str(value))
    except ValueError:
        return None
    return None if math.isnan(number) else number


# Short years: each year's police reports in a city against its neighbours' trend, as a
# share of the two, compared with that share in years of normal reporting (#414 follow-up,
# Geoff 2026-12-17).  The city's own police are every department but the Highway Patrol
# (codes from 9000) and the county sheriff (a county's code ending in 00), so a city whose
# reports move to another code (Los Altos under 4312 in later records) is still one city.
SHORT_BASE = range(2015, 2020)  # years before the pandemic and the state's 2023 switch
SHORT_CUT = 0.6  # under this share of its usual share: short, its counts a floor
PART_CUT = 0.85  # under this, next to a short year and not shared by the Highway Patrol: partly
SHORT_P = 0.01  # a year this unlikely or less, at the usual share, to have so few
SHORT_LEVEL = 20.0  # the city's police must usually file at least this many a year
CHP_ALIKE = 0.15  # the Highway Patrol fell within this of the city's: traffic, not reports
TINY = 1e-9  # floating-point slack: a level exactly at a cutoff is not under it (RW-05)
SHORT_COLUMNS = ["year", "level", "tier"]
OUTSIDE = r"9\d{3}|\d{2}00"


def _complete_months(crashes: pd.DataFrame) -> int:
    """How many months of the table's last year count: those before the latest month (cut
    off mid-month) and before the months still filling in with late reports
    (``before_after.complete_through``, judged from the injury crashes).  0 when none do."""
    from bike_safety_ca.checks.before_after import complete_through, month_of

    dates = pd.to_datetime(crashes.collision_date)
    injury = pd.Series(True, index=crashes.index)
    if "injury_crash" in crashes:
        injury &= crashes.injury_crash.fillna(False).astype(bool)
    if "possible_duplicate_of" in crashes:
        injury &= crashes.possible_duplicate_of.isna()
    end = complete_through(month_of(dates[injury]), int(month_of(dates).max()) - 1)
    return max(0, end - (int(crashes.year.max()) - 2000) * 12 + 1)


def _peer_trend(counts: pd.DataFrame, usual: pd.DataFrame) -> pd.Series:
    """The area's trend for each year: the median of the peers' reports against their own
    usual levels, leaving out a peer's own short years (under ``SHORT_CUT`` of the first
    median and at most ``SHORT_P`` likely at it), so a peer whose police filed short does
    not lower the bar for the city.  A year every peer was short in keeps the first median.
    """
    from scipy.stats import poisson

    ratio = counts / usual.where(usual > 0)  # ``usual``: each peer's usual level, by year
    first = ratio.median()
    expected = usual * first
    odds = pd.DataFrame(poisson.cdf(counts, expected), index=counts.index, columns=counts.columns)
    short = ratio.lt(first * (SHORT_CUT - TINY)) & odds.le(SHORT_P)
    return ratio.mask(short).median().fillna(first)


def short_years(crashes: pd.DataFrame, city: str, by_agency: bool = False) -> pd.DataFrame:
    """Years the city's police reports run short of its neighbours' trend.

    With ``by_agency``, ``city`` is a department's code instead, and the department's
    reports anywhere in the table are judged against every other department's, the
    Highway Patrol's and the sheriff's included, by the same rule, with no ``part`` year
    (``department_short_years``).

    ``crashes`` is ``load``'s table for the area (with ``unknown`` reports).  A city's own
    police reports are every department's but the Highway Patrol's and the sheriff's
    (``OUTSIDE``).  Its usual level is their median over ``SHORT_BASE``; each neighbouring
    city in the table filing at least ``SHORT_LEVEL`` a year then is a peer, and the
    area's trend for a year is the median of the peers' reports against their own usual
    levels, so one peer's own gap or a table that covers a peer only in part does not move
    it, with each peer's own short years left out (``_peer_trend``).  ``level`` is the
    city's reports against its usual level times that trend (1 = as usual), from the reports as filed.
    A year is ``short`` when its level is under ``SHORT_CUT`` and a count so low would come at most ``SHORT_P`` of the time (Poisson) at the trend.  It is ``part``
    (partly short) when its level is under ``PART_CUT`` at the same odds, a neighbouring
    year is short, and the Highway Patrol's reports in the city did not fall alike (a
    fall in both is fewer trips, as in 2020).  The last year counts only its complete
    months (``_complete_months``), each city's against the same months of its base years.
    Only the years the table covers count, base years included; a base year is never
    flagged, since a fall inside the years that set the usual level is a change of level,
    not a gap.  A city with too few reports of its own police (policed by contract) takes
    the sheriff's reports in the city as its own.  With fewer than ``SHORT_LEVEL``
    Highway Patrol reports a year in the city, no year is ``part``: there are too few to tell fewer trips from fewer reports.  Empty
    with too few base years or reports, or fewer than two peers.
    """
    from scipy.stats import poisson

    def unjudged(why: str) -> pd.DataFrame:
        """No years, and why the city could not be judged (``attrs["unjudged"]``)."""
        none = pd.DataFrame(columns=SHORT_COLUMNS)
        none.attrs["unjudged"] = why
        return none

    if crashes.empty:
        return unjudged("no crash records")
    agency = crashes.reporting_agency.astype("string").fillna("")
    named = crashes.CITY.astype("string").str.upper().fillna("")
    police = agency.ne("") & ~agency.str.fullmatch(OUTSIDE).fillna(False)
    if by_agency:
        named, police = agency.str.upper(), agency.ne("")
    # Only the years the table covers: a base year before its first would count as none.
    years = list(range(max(SHORT_BASE[0], int(crashes.year.min())), int(crashes.year.max()) + 1))
    base = [y for y in SHORT_BASE if y in years]
    if len(base) < STEP_YEARS:
        return unjudged("too few base years")
    if not by_agency:
        # A city policed by contract (too few reports of its own police in the base years,
        # which a later gap cannot change): the sheriff's reports in the city are its own.
        own = police & named.eq(city.upper()) & crashes.year.isin(base)
        if own.sum() < SHORT_LEVEL * len(base):
            sheriff = agency.str.fullmatch(r"\d{2}00").fillna(False) & named.eq(city.upper())
            police = police | sheriff
    # The table's last calendar year counts only its complete months (``_complete_months``),
    # against the same months of the base years: late filing leaves the latest months thin.
    last_year = int(crashes.year.max())
    through = _complete_months(crashes)
    if through == 0:
        years = [y for y in years if y != last_year]
    if len(years) <= len(base):
        return unjudged("no year after the base years")
    partial = 0 < through < 12
    moy = pd.to_datetime(crashes.collision_date).dt.month
    kept = crashes.year.lt(last_year) | moy.le(through)

    def tally(rows: pd.Series, by: pd.Series, columns: list[int]) -> pd.DataFrame:
        return (
            crashes[rows]
            .groupby([by[rows], "year"])
            .size()
            .unstack(fill_value=0)
            .reindex(columns=columns, fill_value=0)
            .astype(float)
        )

    mask = police & named.ne("") & kept
    counts = tally(mask, named, years)  # reports as filed, never scaled
    usual = counts[base].median(axis=1)
    # Each year's usual level: the base median, the last year's over the same months only.
    usual_by_year = pd.DataFrame(dict.fromkeys(years, usual))
    if partial:
        same = police & named.ne("") & moy.le(through)
        usual_by_year[last_year] = tally(same, named, base).reindex(counts.index).median(axis=1)
    if city.upper() not in counts.index or usual[city.upper()] < SHORT_LEVEL:
        return unjudged("too few reports of its own police in the base years")
    peers = usual.index[usual.ge(SHORT_LEVEL) & usual.index.to_series().ne(city.upper())]
    if len(peers) < 2:
        return unjudged("fewer than two neighbouring cities to compare with")
    trend = _peer_trend(counts.loc[peers], usual_by_year.loc[peers])
    mine = pd.Series(counts.loc[city.upper()], index=years, dtype=float)
    expected = pd.Series(usual_by_year.loc[city.upper()] * trend, index=years, dtype=float)
    level = mine / expected.where(expected.gt(0))  # NaN where the same months held none
    unlikely = pd.Series(
        [bool(expected[y] > 0 and poisson.cdf(mine[y], expected[y]) <= SHORT_P) for y in years],
        index=years,
    )
    # A base year is never flagged, nor counts as the short year beside another (SYP-03).
    short = level.lt(SHORT_CUT - TINY) & unlikely & ~level.index.isin(base)
    patrol = named.eq(city.upper()) & agency.str.fullmatch(r"9\d{3}").fillna(False)
    chp = crashes.year[patrol & kept].value_counts().reindex(years, fill_value=0).astype(float)
    chp_usual = float(chp[base].median())
    chp_base = pd.Series(chp_usual, index=years)
    if partial:
        same_months = crashes.year[patrol & moy.le(through)].value_counts()
        chp_base[last_year] = float(same_months.reindex(base, fill_value=0).median())
    # Too few Highway Patrol reports to tell fewer trips from fewer reports: no part year.
    chp_level = (
        chp / (chp_base * trend).where(chp_base > 0)
        if chp_usual >= SHORT_LEVEL and not by_agency
        else None
    )
    rows = []
    for year in years:
        if year in base:
            continue  # a fall inside the base years is a change of level, not a gap
        if short[year]:
            rows.append([year, round(float(level[year]), 3), "short"])
            continue
        beside = any(bool(short.get(y, False)) for y in (year - 1, year + 1))
        # A hair's tolerance, so a fall exactly CHP_ALIKE apart is not alike (RW-03).
        # Part only on a Highway Patrol level that held up: one missing (no reports in
        # the same months of the base years) is no evidence that trips did not fall (SYP-07).
        alike = chp_level is None or not chp_level[year] >= level[year] + CHP_ALIKE - TINY
        if beside and unlikely[year] and level[year] < PART_CUT - TINY and not alike:
            rows.append([year, round(float(level[year]), 3), "part"])
    return pd.DataFrame(rows, columns=SHORT_COLUMNS)


DEPARTMENT_COLUMNS = ["reporting_agency", "year", "level", "tier"]


def department_short_years(crashes: pd.DataFrame) -> pd.DataFrame:
    """Every department's short years in the area's table: the one set of flagged years
    the caution and the before/after tools read (``before_after.flagged_years``).

    A city police department (any code but ``OUTSIDE``) takes its city's ``short_years``,
    ``part`` years included, the city being where most of its reports are; the Highway
    Patrol and the sheriffs are judged as departments (``short_years`` ``by_agency``).
    """
    if crashes.empty:
        return pd.DataFrame(columns=DEPARTMENT_COLUMNS)
    agency = crashes.reporting_agency.astype("string").fillna("")
    named = crashes.CITY.astype("string").str.upper().fillna("")
    frames = []
    for code in sorted(set(agency[agency.ne("")])):
        if re.fullmatch(OUTSIDE, code):
            found = short_years(crashes, code, by_agency=True)
        else:
            home = named[agency.eq(code) & named.ne("")]
            if home.empty:
                continue
            found = short_years(crashes, str(home.mode().iloc[0]))
        if not found.empty:
            frames.append(found.assign(reporting_agency=code)[DEPARTMENT_COLUMNS])
    if not frames:
        return pd.DataFrame(columns=DEPARTMENT_COLUMNS)
    return pd.concat(frames, ignore_index=True)


def _year_runs(years: list[int]) -> list[list[int]]:
    """Years in runs of consecutive ones: [2021, 2022, 2023, 2026] -> [[2021, 2022, 2023], [2026]]."""
    runs: list[list[int]] = []
    for year in sorted(years):
        if runs and year == runs[-1][-1] + 1:
            runs[-1].append(year)
        else:
            runs.append([year])
    return runs


def _run(run: list[int]) -> str:
    """A run of years as a reader says it: "2024 to 2026", "2022"."""
    return f"{run[0]} to {run[-1]}" if len(run) > 1 else str(run[0])


def _and_list(items: list[str]) -> str:
    """ "a", "a and b", "a, b and c"."""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def short_caution(years: pd.DataFrame, city: str) -> str | None:
    """``caution`` from ``short_years``'s table; None when it holds no year.

    Each run of short years says how much may be missing, in coarse words from its
    median level: "nearly all" under 0.1, "half or more" up to 0.5, "nearly
    half" above it (every short year is under ``SHORT_CUT``).  The first run gives the whole phrase, later ones the
    amount alone.  Partly short years are named after them.  Reports are said to appear
    missing, never to be missing as a fact (#414 wording)."""
    if years.empty:
        return None
    tier = years.tier.astype(str)
    level = dict(zip(years.year.astype(int), pd.to_numeric(years.level), strict=True))
    short = _year_runs([int(y) for y in years.year[tier.eq("short")]])
    part = _year_runs([int(y) for y in years.year[tier.eq("part")]])
    clauses = []
    for i, run in enumerate(short):
        median = float(pd.Series([level[y] for y in run]).median())
        amount = (
            "nearly all" if median < 0.1 else "half or more" if median <= 0.5 else "nearly half"
        )
        clauses.append(
            f"For {_run(run)}, the state records may lack {amount} of the {city} police's crash"
            " reports"
            if i == 0
            else f"for {_run(run)}, {amount}"
        )
    partly = _and_list([_run(run) for run in part]) if part else ""
    many = len(years) > 1
    if not clauses:
        return (
            f"Some police reports for {partly} appear to be missing from the state records."
            f" {_higher(many)}"
        )
    # Later runs are short phrases of their own, so semicolons keep them apart.
    said = "; ".join(clauses)
    if partly:
        joined = ", and" if len(clauses) == 1 else "; and"
        said += f"{joined} some reports for {partly} appear to be missing too"
    return f"{MISSING_LEAD} {said}. {_higher(many)}"


# The warning's first sentence, all the crash map shows until "Read more" is pressed.
MISSING_LEAD = "Some police reports appear to be missing."


def _higher(many: bool) -> str:
    """What missing reports mean for the counts, for one year or for more than one."""
    return (
        f"The real number of crashes in {'those years' if many else 'that year'} is probably"
        " higher than shown, and a drop does not mean the streets got safer."
    )


def caution(drops: pd.DataFrame, city: str) -> str | None:
    """The warning every page with the city's crash figures carries when
    ``city_drops`` found a fall in its police reporting; None when it found none.

    It names the years ("For 2023 to 2025" for a fall that ended, "Since 2025" for one
    that has not) and how much of one agency's reports appear to be missing, from the
    table's levels before and after, in coarse words: the levels are not adjusted for
    the area's own trend, so a finer figure would claim more than they show.
    Reports are said to appear missing, never to be missing as a fact (#414 wording)."""
    clauses: list[str] = []
    many = False
    for row in drops.to_dict("records"):
        start = _year(row.get("from_year"))
        until = _year(row.get("until_year"))
        if start is None:
            to = str(row.get("to_month") or "")
            if not re.fullmatch(r"\d{4}-\d{2}", to):
                continue
            start = (pd.Timestamp(f"{to}-01") - pd.DateOffset(months=11)).year
        if until is None:
            span = f"since {start}"
        else:
            span = f"for {start} to {until}" if until > start else f"for {start}"
        before, after = _number(row.get("before")), _number(row.get("after"))
        gone = 1 - after / before if before and before > 0 and after is not None else None
        if gone is None:
            amount = "some"
        elif after == 0:
            amount = "all"
        elif gone >= 0.9:
            amount = "nearly all"
        elif gone >= 0.5:
            amount = "half or more"
        elif gone >= 0.4:
            amount = "nearly half"
        else:
            amount = "some"
        clause = (
            f"{span}, the state records may lack {amount} of one police agency's crash reports"
            f" in {city}"
        )
        if clause not in clauses:
            clauses.append(clause)
        many = many or until is None or until > start
    if not clauses:
        return None
    said = "; ".join(clauses)
    many = many or len(clauses) > 1
    return f"{MISSING_LEAD} {said[:1].upper()}{said[1:]}. {_higher(many)}"


def stopped(drops: pd.DataFrame, records_end: str) -> bool:
    """Whether to point out a stopped department beside the city's records-end month.

    ``drops`` is ``city_drops``'s table and ``records_end`` (YYYY-MM) the last month of the
    city's records.  It holds when a department filed nothing in the year of records to
    its ``to_month`` and the city's records end before that month.  It places a note; it
    does not show why the records end there, so the note says only that one department
    stopped (AR-01).  A department that stops while the records run to the stop's last
    month gets no note there; the warning still says its reports are missing.
    """
    if drops.empty or "to_month" not in drops or not re.fullmatch(r"\d{4}-\d{2}", records_end):
        return False
    to = drops.to_month.astype("string").fillna("")
    stop = to.str.fullmatch(r"\d{4}-\d{2}") & pd.to_numeric(drops.after, errors="coerce").eq(0)
    return bool((stop & to.gt(records_end)).any())


def last_year_ends(crashes: pd.DataFrame) -> str | None:
    """The last crash date, if the final year is unfinished by the flagging rule's measure."""
    last = pd.to_datetime(crashes.collision_date).max()
    return None if last.day_of_year / 365 >= FULL_YEAR else f"{last.year} runs to {last:%-d %b}"


def diagnose(crashes: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Every table: counts and flags per measure, and the CCRS-only share."""
    subsets = {
        "injury_crashes": crashes,
        "cyclist_injury_crashes": crashes[crashes.bike_involved.astype(bool)],
    }
    found: dict[str, pd.DataFrame] = {}
    everything = yearly(crashes)
    for name, (_, min_baseline) in MEASURES.items():
        found[name] = yearly(subsets[name], all_years(crashes)).reindex(
            everything.index, fill_value=0
        )
        years = all_years(crashes)
        span = (years[0], years[-1]) if years else None
        ends = (
            pd.to_datetime(crashes.collision_date, errors="coerce").max() if len(crashes) else None
        )
        # Bike crashes are too few at the other agencies to show a shared fall, such
        # as 2020's: their all injury crashes can also excuse a move as the region's.
        region = None
        if name != "injury_crashes":
            whole = judged(crashes, MEASURES["injury_crashes"][1], span, ends)
            region = region_moves(whole) if len(whole) else None
        found[f"{name}_flags"] = flags(subsets[name], min_baseline, span, ends, region)
    found[CCRS_ONLY] = ccrs_only_share(crashes)
    found[FORMAT] = by_format(crashes)
    found[SEVERITY] = by_severity(crashes)
    found[STEPS] = level_steps(crashes)
    return found


def busiest(table: pd.DataFrame, least: float = 10.0) -> pd.Index:
    """Agencies with at least ``least`` crashes in a typical year, largest first."""
    typical = table.median(axis=1)
    return typical[typical.ge(least)].sort_values(ascending=False).index


def _spans(years: pd.Series) -> str:
    """Years as text, runs joined: 2022, 2023, 2024, 2026 -> "2022–2024, 2026"."""
    runs: list[list[int]] = []
    for year in sorted(int(y) for y in years):
        if runs and year == runs[-1][-1] + 1:
            runs[-1].append(year)
        else:
            runs.append([year])
    return ", ".join(str(r[0]) if len(r) == 1 else f"{r[0]}–{r[-1]}" for r in runs)


def _kinds(marked: pd.DataFrame) -> list[tuple[str, pd.DataFrame]]:
    """The flagged rows of one agency by kind of change, the certain kinds first."""
    kinds = [FALL, RISE, POSSIBLE_FALL, POSSIBLE_RISE]
    return [
        (kind, marked[marked.change.eq(kind)]) for kind in kinds if marked.change.eq(kind).any()
    ]


def ring(axis: Any, marked: pd.DataFrame) -> None:
    """Ring the flagged years: a solid ring for a fall or rise, a dotted one for a possible one."""
    for sure, style in ((True, "solid"), (False, "dotted")):
        some = marked[marked.change.isin([FALL, RISE]) == sure]
        if len(some):
            axis.scatter(
                some.year, some.crashes, s=120, facecolors="none", edgecolors=FLAG,
                linewidths=1.8, linestyles=style, clip_on=False, zorder=3,
            )  # fmt: skip


def _charted(order: pd.Index, present: pd.Index, panels: int) -> list[Any]:
    """The agencies to draw: the busy ones in ``order``, or every agency if none is busy."""
    agencies = [a for a in order if a in present] or list(present)
    return agencies[:panels]


def _nothing_to_chart(title: str, out: Path) -> Path:
    """A picture that says there is nothing to draw, so every run writes the same files."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure = plt.figure(figsize=(8, 2))
    figure.suptitle(title, fontsize=13, color=INK, x=0.02, ha="left", fontweight="bold")
    figure.text(0.02, 0.35, "No crashes of this kind in the tables.", fontsize=10, color=MUTED)
    out.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(out, dpi=150, facecolor="white")
    plt.close(figure)
    return out


def plot(
    table: pd.DataFrame,
    flagged: pd.DataFrame,
    names: pd.Series,
    title: str,
    out: Path,
    note: str | None = None,
    share: bool = False,
    order: pd.Index | None = None,
    panels: int = 12,
) -> Path:
    """One small chart per agency, largest first; flagged years ringed and listed.

    Agencies with fewer than ten crashes in a typical year are left out of the
    picture (they are in the CSV).
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if order is None:
        order = busiest(table)
    agencies = _charted(order, table.index, panels)
    if not agencies:
        return _nothing_to_chart(title, out)
    columns = min(3, len(agencies))
    rows = math.ceil(len(agencies) / columns)
    figure, axes = plt.subplots(
        rows, columns, figsize=(4.2 * columns, 2.6 * rows + 0.9), squeeze=False, sharex=True
    )
    years = list(table.columns)
    for axis, agency in zip(axes.flat, agencies, strict=False):
        series = table.loc[agency]
        axis.plot(years, series, color=LINE, linewidth=2, marker="o", markersize=3.5)
        top = 1.0 if share else max(float(series.max()), 1.0) * 1.25
        axis.set_ylim(0, top)
        marked = flagged[flagged.reporting_agency.eq(agency)]
        if len(marked):
            ring(axis, marked)
            lines = [f"{kind.capitalize()}: {_spans(rows.year)}" for kind, rows in _kinds(marked)]
            axis.text(
                0.98, 0.95,
                "\n".join([*lines, f"typical year {marked.baseline.iloc[0]:.0f}"]),
                transform=axis.transAxes, ha="right", va="top", fontsize=8, color=INK,
            )  # fmt: skip
        axis.set_title(names.get(agency, agency), fontsize=10, color=INK, loc="left")
        axis.grid(axis="y", color=GRID, linewidth=0.8)
        axis.set_axisbelow(True)
        axis.tick_params(colors=MUTED, labelsize=8, length=0)
        for side in ("top", "right", "left"):
            axis.spines[side].set_visible(False)
        axis.spines["bottom"].set_color(GRID)
        axis.set_xticks(years[::2])
        if share:
            axis.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    for axis in list(axes.flat)[len(agencies) :]:
        axis.set_visible(False)
    figure.suptitle(title, fontsize=13, color=INK, x=0.01, ha="left", fontweight="bold")
    if share:
        footer = (
            "A rise in the last years is expected where the TIMS export stops earlier than CCRS;"
            " a rise in one agency alone is worth asking about."
        )
    else:
        footer = (
            "Each chart has its own scale, from zero. Ringed years are far below or above the"
            " agency's typical year and not explained by the other agencies' change; a dotted"
            " ring is a smaller move, worth a look."
        )
        if len(table) == 1:
            footer = (
                "Ringed years are far below or above this agency's typical year; a dotted ring"
                " is a smaller move, worth a look. With one agency there is nothing to compare"
                " against, so a real change in crashes looks the same, and no ring does not"
                " show that reporting was steady."
            )
    if note:
        footer += f" {note}."
    figure.text(0.01, 0.005, footer, fontsize=8, color=MUTED, ha="left", va="bottom", wrap=True)
    figure.tight_layout(rect=(0, 0.035, 1, 0.97))
    out.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(out, dpi=150, facecolor="white")
    plt.close(figure)
    return out


def plot_stacked(
    table: pd.DataFrame,
    colours: dict[str, str],
    names: pd.Series,
    title: str,
    out: Path,
    footer: str,
    order: pd.Index,
    panels: int = 12,
) -> Path:
    """One small stacked-bar chart per agency; ``table`` is indexed by agency and period."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    colours = {label: c for label, c in colours.items() if label in table.columns}
    agencies = _charted(order, table.index.get_level_values(0).unique(), panels)
    if not agencies:
        return _nothing_to_chart(title, out)
    columns = min(3, len(agencies))
    rows = math.ceil(len(agencies) / columns)
    figure, axes = plt.subplots(
        rows, columns, figsize=(4.4 * columns, 2.5 * rows + 1.3), squeeze=False, sharex=True
    )
    periods = table.index.get_level_values(1).unique()
    quarterly = isinstance(periods[0], pd.Period)
    spots = range(len(periods))
    for axis, agency in zip(axes.flat, agencies, strict=False):
        part = table.loc[agency]
        base = pd.Series(0.0, index=part.index)
        for label, colour in colours.items():
            axis.bar(
                spots, part[label], bottom=base, color=colour, width=0.82,
                edgecolor="white", linewidth=0.6,
            )  # fmt: skip
            base = base + part[label]
        axis.set_ylim(0, max(float(base.max()), 1.0) * 1.12)
        axis.set_title(names.get(agency, agency), fontsize=10, color=INK, loc="left")
        axis.grid(axis="y", color=GRID, linewidth=0.8)
        axis.set_axisbelow(True)
        axis.tick_params(colors=MUTED, labelsize=8, length=0)
        for side in ("top", "right", "left"):
            axis.spines[side].set_visible(False)
        axis.spines["bottom"].set_color(GRID)
        if quarterly:
            starts = [i for i, p in enumerate(periods) if p.quarter == 1]
            axis.set_xticks(starts, [str(periods[i].year) for i in starts])
        else:
            axis.set_xticks(list(spots)[::2], [str(p) for p in periods[::2]])
    for axis in list(axes.flat)[len(agencies) :]:
        axis.set_visible(False)
    figure.suptitle(title, fontsize=13, color=INK, x=0.01, ha="left", fontweight="bold")
    figure.legend(
        handles=[Patch(facecolor=c, label=label) for label, c in colours.items()],
        loc="upper left", bbox_to_anchor=(0.005, 0.955), ncols=len(colours), frameon=False,
        fontsize=9, labelcolor=INK,
    )  # fmt: skip
    figure.text(0.01, 0.005, footer, fontsize=8, color=MUTED, ha="left", va="bottom", wrap=True)
    figure.tight_layout(rect=(0, 0.035, 1, 0.92))
    out.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(out, dpi=150, facecolor="white")
    plt.close(figure)
    return out


SYNTHETIC = " · SYNTHETIC DATA, not real crashes"


def write(crashes: pd.DataFrame, out: Path, synthetic: bool = False) -> list[Path]:
    """Write every table and picture to ``out``; ``synthetic`` labels each picture."""
    out.mkdir(parents=True, exist_ok=True)
    found = diagnose(crashes)
    names = agency_names(crashes)
    note = last_year_ends(crashes)
    mark = SYNTHETIC if synthetic else ""
    order = busiest(found["injury_crashes"])
    written = []
    for name, table in found.items():
        path = out / f"{name}.csv"
        flat = name.endswith("_flags") or name == STEPS  # one row per finding, no index
        table.rename(index=names.to_dict()).to_csv(path, index=not flat)
        written.append(path)
    partial = f" {note}." if note else ""
    if len(found[FORMAT]):
        written.append(
            plot_stacked(
                found[FORMAT],
                FORMAT_COLOURS,
                names,
                "Injury crash reports per quarter, by report format" + mark,
                out / f"{FORMAT}.png",
                "Each chart has its own scale. Format is read from the style of the case number."
                " Look for volume that does not carry over when an agency changes format."
                " The latest quarters are still filling in." + partial,
                order,
            )  # fmt: skip
        )
    written.append(
        plot_stacked(
            found[SEVERITY],
            SEVERITY_COLOURS,
            names,
            "Injury crashes per year, by severity" + mark,
            out / f"{SEVERITY}.png",
            "Each chart has its own scale. A shift between severities with a steady total"
            " points to a change in how injuries are graded." + partial,
            order,
        )  # fmt: skip
    )
    for name, (title, _) in MEASURES.items():
        written.append(
            plot(
                found[name],
                found[f"{name}_flags"],
                names,
                title + mark,
                out / f"{name}.png",
                note,
                order=order,
            )  # fmt: skip
        )
    none = found["injury_crashes_flags"].iloc[0:0]
    written.append(
        plot(
            found[CCRS_ONLY],
            none,
            names,
            "Share of injury crashes found only in CCRS, not in the TIMS export" + mark,
            out / f"{CCRS_ONLY}.png",
            note,
            share=True,
            order=order,
        )  # fmt: skip
    )
    return written


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--crashes", type=Path, default=Path("data/processed/crashes"))
    parser.add_argument("--out", type=Path, default=Path("output/reporting"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    config = settings.load(args.config)
    crashes = load(args.crashes, config.crs, config.first_year)
    names = agency_names(crashes)
    for name, (title, _) in MEASURES.items():
        found = diagnose(crashes)[f"{name}_flags"]
        found = found.assign(reporting_agency=found.reporting_agency.map(names))
        print(f"\n{title}: flagged agency-years")
        print(found.to_string(index=False) if len(found) else "none")
    steps = level_steps(crashes)
    steps = steps.assign(reporting_agency=steps.reporting_agency.map(names))
    print("\nLasting changes of level, in all injury crashes and by severity")
    print(steps.to_string(index=False) if len(steps) else "none")
    change = minor_injury_change(crashes)
    print(
        f"\nMinor-injury crashes per year, {MINOR_AFTER[0]}-{MINOR_AFTER[1]} over "
        f"{MINOR_BEFORE[0]}-{MINOR_BEFORE[1]}: {change['ratio']:.2f}, {change['verdict']}"
        + (f" ({change['reason']})" if change["reason"] else "")
    )
    for path in write(crashes, args.out, config.synthetic):
        logging.info("wrote %s", path)


if __name__ == "__main__":
    main()
