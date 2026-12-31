"""A statewide profile of bicycle injuries treated in hospital, from tables already saved.

``python -m bike_safety_ca.hospital.profile --tables <folder> --residents <folder>
--out <folder>`` writes it as Markdown and, with ``--pdf``, as a PDF.  It covers
all California residents in 2023–2024, the first full years in which hospital
records could name an electric bicycle, and splits the injuries three ways:

- age and sex, as visits per resident, from unique visits by age group and sex;
- electric or ordinary bicycle, from the injury cause;
- whether a motor vehicle was involved, from EpiCenter's "MVT-Pedal Cyclist"
  mechanism (a collision with a motor vehicle in traffic).  Each cause belongs
  to one mechanism, so the two splits can be crossed.

It adds trends over 2016–2024: rates by year for four broad age groups, and the
motor-vehicle share by year (the e-bike share from 2023, its first full year).

Splits by cause or mechanism count a visit once under each cause it is coded
with (EpiCenter's FAQ), so they are shares of coded injuries, a little above
the visits.  Hidden cells hold 1 to 10, and every figure built on one is a
range; a group joining hidden and published cells is printed as a range too,
since its published part is in the source's own table.  No hidden count is
worked out from others.  The charts add a 95% interval for chance to each
range (Wilson for shares, exact Poisson for rates).

Source of the counts: California Department of Public Health, EpiCenter –
California Injury Data Online.  Residents: U.S. Census Bureau, Population
Estimates Program.
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Any

import pandas as pd
from scipy import stats

from bike_safety_ca import links
from bike_safety_ca.hospital import disclosure, epicenter, population, rates
from bike_safety_ca.hospital import tables as er
from bike_safety_ca.hospital.ebike import EBIKE
from bike_safety_ca.hospital.report import (
    AGE,
    CAUSE,
    CREDIT,
    HIDDEN_COUNTS,
    SHARING,
    STATE_YEARS,
    _ages,
)

SEX = "Sex"
MECH = "Injury Mechanism"
MVT = "Transportation: MVT-Pedal Cyclist"
SEXES = tuple(population.SEXES)  # "Male", "Female": the sexes the Census counts
AGES = list(population.AGE_GROUPS)
# A county's counts are small, and many are hidden: there the youngest and oldest age
# groups are shown joined.  Hidden counts add as ranges, so a joined group's range is exact.
JOINED = {"0-4": "0-9", "5-9": "0-9", "65-84": "65+", "85+": "65+"}
_joining: ContextVar[bool] = ContextVar("joining", default=False)


@contextmanager
def joined_ages(on: bool = True) -> Iterator[None]:
    """Within this block, every figure uses the joined age groups (``JOINED``)."""
    token = _joining.set(on)
    try:
        yield
    finally:
        _joining.reset(token)


_whole: ContextVar[bool] = ContextVar("whole", default=False)


@contextmanager
def whole_trend(on: bool = True) -> Iterator[None]:
    """Within this block, the trends by year are for all ages together."""
    token = _whole.set(on)
    try:
        yield
    finally:
        _whole.reset(token)


def _broad() -> dict[str, str]:
    """The trends' age group for each of the report's."""
    return dict.fromkeys(BROAD, ALL) if _whole.get() else BROAD


def _group(age: str) -> str:
    return JOINED.get(age, age) if _joining.get() else age


def _age_groups() -> list[str]:
    """The age groups shown, youngest first."""
    return list(dict.fromkeys(_group(age) for age in AGES))


OUTCOMES = ("ed", "hosp")
SEX_TABLE = "total_age_sex"
TABLES = tuple(
    f"{outcome}_state_{name}"
    for name in (
        "total_age_groups",
        "total_age_sex",
        "bike_mech_age_sex",
        "bike_cause_mech_age",
        "bike_cause_mech_sex",
    )
    for outcome in OUTCOMES
)
# Read when saved: the report leaves the trends out until they are pulled.
TREND_TABLES = tuple(
    f"{outcome}_state_trend_{name}"
    for name in ("total_year_age", "bike_cause_mech_year")
    for outcome in OUTCOMES
)
ALL = "All ages"
Z = float(stats.norm.ppf(0.975))
FEWEST = 11  # the fewest people a share is given for: of fewer, it says something of each
WIDE = 0.1  # a share whose range is at least this wide settles little
TREND_YEARS = epicenter.YEARS
TRENDS_BY_KIND = "state_trend_bike_cause_mech_year"
EBIKE_CODES = 2023  # the first full year in which a record could name an e-bike
# The trend's broad age groups, from the report's age groups.
BROAD = {
    "0-4": "Under 15",
    "0-9": "Under 15",
    "5-9": "Under 15",
    "10-14": "Under 15",
    "15-19": "15–24",
    "20-24": "15–24",
    "25-44": "25–64",
    "45-64": "25–64",
    "65-84": "65 and over",
    "85+": "65 and over",
    "65+": "65 and over",
}
# The groups the e-bike key points compare, by count and per resident.
TEENS, TEENS_LABEL = ["10-14", "15-19"], "10–19"
ADULTS, ADULTS_LABEL = ["25-44", "45-64"], "25–64"
CHART_NOTE = (
    "Bars: the figure, with a paler end where hidden counts leave a range. Thin lines: a 95% "
    "interval for chance, treating 2023–2024 as one draw of the underlying risk."
)
TABLE_NOTE = "The ranges in the table cover hidden counts only, not chance."
# Each chart's table in the appendix: the id of its heading, and its title (#312).
TABLES_AT = {
    "totals": ("table-totals", "Bike injuries treated in hospital, all riders"),
    "sexes": ("table-sexes", "Bike injuries treated in hospital, by sex"),
    "vehicle": ("table-vehicle", "Motor vehicle involved, share of bicycle injuries treated"),
    "ebike": ("table-ebike", "Electric bicycles, by age"),
    "ebike_sex": ("table-ebike-sex", "Electric bicycles, by sex"),
    "admitted": ("table-admitted", "Share admitted, by age"),
    "trend_ed": ("table-trend-ed", "ED visits per 100,000 residents, by year"),
    "trend_hosp": ("table-trend-hosp", "Admissions per 100,000 residents, by year"),
}


def _table_head(key: str) -> str:
    """An appendix table's heading, with the id its chart's note links to."""
    anchor, title = TABLES_AT[key]
    return f'<h3 id="{anchor}">{title}</h3>'


def _see(*keys: str) -> str:
    """A chart's note: where its figures are as a table, linked, so that a reader who
    cannot see the chart, or cannot read it on a phone, goes straight to them."""
    found = " and ".join(f"[{TABLES_AT[k][1]}](#{TABLES_AT[k][0]})" for k in keys)
    return f"The figures as a table, in the appendix: {found}."


# Said once near the top of each report, before the first range.
RANGES = (
    "Why some figures are ranges: CDPH hides small counts to protect patients' privacy, so a "
    "total that includes a hidden count is shown as the lowest and highest it could be."
)


def cells(folder: Path, name: str) -> pd.DataFrame:
    """One saved table as bounds per cell, with plain columns for age, sex, e-bike and vehicle."""
    saved = er.table(folder, name).drop(columns="kind", errors="ignore")
    keys = [c for c in saved.columns if c != "Count"]
    every = (
        pd.Index(saved[keys[0]], name=keys[0])
        if len(keys) == 1
        else pd.MultiIndex.from_frame(saved[keys])
    )
    found = rates.cells(saved, keys, every).reset_index()
    if AGE in keys:
        found["age"] = found[AGE].map(population.age_group).map(_group)
    if SEX in keys:
        found["sex"] = found[SEX]
    if CAUSE in keys:
        found["ebike"] = found[CAUSE].str.contains(EBIKE, case=False, regex=False)
    if MECH in keys:
        found["vehicle"] = found[MECH].eq(MVT)
    if "Year" in keys:
        found["year"] = found["Year"].astype(int)
    return found


def printed(folder: Path, outcome: str, sexes: bool = True) -> dict[str, disclosure.Table]:
    """The report's tables for one outcome, as ``disclosure`` takes them; without ``sexes``,
    a report that leaves out its section by age and sex."""
    manifest = json.loads((folder / er.MANIFEST).read_text())["files"]
    tables = {}
    for name, by in disclosure.PROFILE.items():
        if f"{outcome}_state_{name}.csv" not in manifest or (name == SEX_TABLE and not sexes):
            continue
        table = cells(folder, f"{outcome}_state_{name}")
        if "age" in table:
            table["broad"] = table.age.map(_broad())
        # The trends' earlier years have no other table to agree with.
        recent = table.year.between(*STATE_YEARS) if "year" in table else True
        table["period"] = pd.Series(recent, index=table.index).map({True: "report", False: ""})
        more = [c for c in ("broad", "period") if c in table and c not in by]
        tables[name] = disclosure.Table(table, [*by, *more])
    return tables


def leaks(folder: Path, sexes: bool = True) -> dict[str, int]:
    """How many of the source's hidden counts the report would let a reader narrow, by table.
    For a county, call it within ``joined_ages``, as its report is written."""
    return {
        f"{outcome} {name}": n
        for outcome in OUTCOMES
        for name, n in disclosure.narrowed(
            printed(folder, outcome, sexes), disclosure.LINKS
        ).items()
    }


def summed(found: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Lowest and highest total, and the number of hidden cells in it, for each group."""
    grouped = found.groupby(by) if by else found.groupby(lambda _: "all")
    total = grouped[["low", "high"]].sum()
    total["hidden"] = grouped.hidden.sum()
    total["cells"] = grouped.size()
    return total


def _span(low: float, high: float, scale: float = 1, places: int = 0, unit: str = "") -> str:
    """A range rounded outwards, so the print never claims more than is known."""
    if math.isnan(low) or math.isnan(high):
        return "none"
    if low == high:  # nothing hidden: an exact figure, rounded as usual
        return f"{low * scale:,.{places}f}{unit}"
    step = 10**places
    one = math.floor(low * scale * step) / step
    two = math.ceil(high * scale * step) / step
    a, b = f"{one:,.{places}f}", f"{two:,.{places}f}"
    return f"{a}{unit}" if a == b else f"{a} to {b}{unit}"


def _point(low: float, high: float, scale: float = 1, places: int = 0, unit: str = "") -> str:
    """One figure for a range, for the opening key points: its middle, rounded as usual, and
    "about" when counts are hidden.  The tables keep the full range."""
    if math.isnan(low) or math.isnan(high):
        return "none"
    text = f"{(low + high) / 2 * scale:,.{places}f}{unit}"
    return text if low == high else f"about {text}"


def _wilson(k: float, n: float) -> tuple[float, float]:
    """The 95% Wilson score interval for ``k`` cases in ``n``."""
    if n <= 0:
        return math.nan, math.nan
    p, c = k / n, Z * Z / n
    centre = (p + c / 2) / (1 + c)
    half = Z * math.sqrt(p * (1 - p) / n + c / (4 * n)) / (1 + c)
    return max(centre - half, 0.0), min(centre + half, 1.0)


def _poisson(low: float, high: float) -> tuple[float, float]:
    """The exact 95% Poisson interval, from the lowest and the highest count."""
    lower = float(stats.chi2.ppf(0.025, 2 * low) / 2) if low > 0 else 0.0
    return lower, float(stats.chi2.ppf(0.975, 2 * high + 2) / 2)


def share_of(part: pd.Series, rest: pd.Series) -> pd.Series:
    """``part`` as a share of ``part`` and ``rest`` together: its range and chance interval.

    The lowest share pairs the fewest cases in the group with the most outside
    it, and its interval's lower end is taken there; the highest the reverse.

    A group that could be under ``FEWEST`` people has no share ("few"), whatever it is:
    0% or 100% of a few people would tell something of every one of them.
    """
    if few := 0 < part["low"] + rest["low"] < FEWEST:
        return pd.Series(
            dict.fromkeys(("low", "high", "ci_low", "ci_high"), math.nan) | {"few": few}
        )
    least, most = part["low"] + rest["high"], part["high"] + rest["low"]
    return pd.Series(
        {
            "low": part["low"] / least if least else math.nan,
            "high": part["high"] / most if most else math.nan,
            "ci_low": _wilson(part["low"], least)[0],
            "ci_high": _wilson(part["high"], most)[1],
            "few": False,
        }
    )


def rate_of(part: pd.Series, people: float) -> pd.Series:
    """Cases per 100,000 a year (``people`` is resident-years), with a chance interval."""
    lower, upper = _poisson(part["low"], part["high"])
    scale = 1e5 / people
    return pd.Series(
        {
            "low": part["low"] * scale,
            "high": part["high"] * scale,
            "ci_low": lower * scale,
            "ci_high": upper * scale,
            "suppressed": bool(part["hidden"] and part["cells"] == 1),
        }
    )


def _percent(low: float, high: float) -> str:
    return _span(low, high, 100, unit="%")


def _drawn(low: float, high: float) -> str:
    """A share as a chart says it, where none may mean no cases or too few."""
    return "not given" if math.isnan(low) else _percent(low, high)


def _per(low: float, high: float) -> str:
    return _span(low, high, places=1)


def _rate_text(figure: pd.Series) -> str:
    text = _per(figure["low"], figure["high"])
    return f"{text} (suppressed)" if figure["suppressed"] else text


def _rate_said(figure: pd.Series) -> str:
    """A rate in a sentence, in whole numbers; the tables keep one decimal."""
    text = _span(figure["low"], figure["high"])
    return f"{text} (suppressed)" if figure["suppressed"] else text


def _rate_point(figure: pd.Series) -> str:
    text = _point(figure["low"], figure["high"])
    return f"{text} (suppressed)" if figure["suppressed"] else text


def _treated(folder: Path, name: str, by: list[str]) -> pd.DataFrame:
    """ED visits plus admissions (a visit admitted at the same hospital is one admission)."""
    both = [summed(cells(folder, f"{outcome}_{name}"), by) for outcome in OUTCOMES]
    return both[0].add(both[1], fill_value=0)


def _row(table: pd.DataFrame, key: str | tuple) -> pd.Series:
    """One group's sums; a group with no row at all had no cases and nothing hidden."""
    if key in table.index:
        found = table.loc[key]
        assert isinstance(found, pd.Series)  # the keys name one group each
        return found
    return pd.Series({"low": 0, "high": 0, "hidden": 0, "cells": 0})


def _frame(figures: Mapping[Any, pd.Series]) -> pd.DataFrame:
    """Figures as rows, in the order given."""
    return pd.DataFrame(dict(figures)).T.infer_objects()


def _at(frame: pd.DataFrame, row: Any) -> pd.Series:
    found = frame.loc[row]
    assert isinstance(found, pd.Series)  # each row label is used once
    return found


def _rates(
    found: dict[str, pd.DataFrame], key: Callable[[str], Any], people: Callable[[str], float]
) -> pd.DataFrame:
    """For each age group, then all ages: ED visits, admissions and both per 100,000 a
    year, and the share of the two that were admissions."""
    rows = {}
    for age in [*_age_groups(), ALL]:
        ed, hosp = (_row(found[o], key(age)) for o in OUTCOMES)
        both = ed[["low", "high", "hidden", "cells"]] + hosp[["low", "high", "hidden", "cells"]]
        figures = {
            "ed": rate_of(ed, people(age)),
            "hosp": rate_of(hosp, people(age)),
            "treated": rate_of(both, people(age)),
            "admitted": share_of(hosp, ed),
        }
        rows[_ages(age)] = pd.concat(figures)
    return _frame(rows)


def _split(table: pd.DataFrame, what: str) -> pd.DataFrame:
    """One figure's columns (low, high, ...) from a table made by ``_rates``."""
    part = table[what]
    assert isinstance(part, pd.DataFrame)
    return part


def _residents(folder: Path, county: str | None, by_sex: bool = False) -> pd.DataFrame:
    """Residents of ``county``, or of all California when None."""
    everyone = population.residents(folder, by_sex=by_sex)
    if county is not None:
        everyone = everyone[everyone.county == county]
    return everyone.assign(age_group=everyone.age_group.map(_group))


def _people(residents: Path, county: str | None = None) -> pd.Series:
    """Resident-years in 2023–2024, by age group."""
    everyone = _residents(residents, county)
    return everyone[everyone.year.between(*STATE_YEARS)].groupby("age_group").residents.sum()


def rates_by_age(folder: Path, residents: Path, county: str | None = None) -> pd.DataFrame:
    """All riders: see ``_rates``.  Unique visits, any sex recorded or none."""
    people = _people(residents, county)
    found = {}
    for outcome in OUTCOMES:
        counted = cells(folder, f"{outcome}_state_total_age_groups")
        by_age = summed(counted, ["age"])
        found[outcome] = pd.concat([by_age, summed(counted, []).rename(index={"all": ALL})])
    return _rates(found, lambda age: age, lambda age: people.sum() if age == ALL else people[age])


def rates_by_age_sex(
    folder: Path, residents: Path, county: str | None = None
) -> dict[str, pd.DataFrame]:
    """By sex (female or male): see ``_rates``."""
    everyone = _residents(residents, county, by_sex=True)
    recent = everyone[everyone.year.between(*STATE_YEARS)]
    people = recent.groupby(["age_group", "sex"]).residents.sum()
    found = {}
    for outcome in OUTCOMES:
        counted = cells(folder, f"{outcome}_state_total_age_sex")
        counted = counted[counted.sex.isin(SEXES)]
        whole = summed(counted, ["sex"])
        whole.index = pd.MultiIndex.from_arrays([[ALL] * len(whole), whole.index])
        found[outcome] = pd.concat([summed(counted, ["age", "sex"]), whole])
    result = {}
    for sex in ("Female", "Male"):
        mine = people.xs(sex, level="sex")

        def key(age: str, sex: str = sex) -> tuple[str, str]:
            return (age, sex)

        def size(age: str, mine: pd.Series = mine) -> float:
            return float(mine.sum() if age == ALL else mine[age])

        result[sex] = _rates(found, key, size)
    return result


def unknown_sex(folder: Path) -> str:
    """How many visits and admissions have no sex recorded as male or female."""
    parts = []
    for outcome, what in (("ed", "emergency department visits"), ("hosp", "admissions")):
        found = cells(folder, f"{outcome}_state_total_age_sex")
        part = _row(summed(found[~found.sex.isin(SEXES)], []), "all")
        parts.append(f"{_span(part['low'], part['high'])} {what}")
    return " and ".join(parts)


def vehicle_by_age(folder: Path) -> pd.DataFrame:
    """Share of coded injuries treated that involved a motor vehicle: rows by age, any sex."""
    treated = _treated(folder, "state_bike_mech_age_sex", ["age", "vehicle"])
    return _frame(
        {
            _ages(age): share_of(_row(treated, (age, True)), _row(treated, (age, False)))
            for age in _age_groups()
        }
    )


def ebike_figures(folder: Path, by: str) -> dict[str, pd.DataFrame]:
    """By age or sex: e-bike share ("share"), and motor-vehicle share for "ebike" and "other"."""
    name = "state_bike_cause_mech_age" if by == "age" else "state_bike_cause_mech_sex"
    treated = _treated(folder, name, [by, "ebike", "vehicle"])
    kinds = _treated(folder, name, [by, "ebike"])
    groups = _age_groups() if by == "age" else ["Female", "Male"]
    labels = {g: _ages(g) if by == "age" else g for g in groups}
    found = {
        "share": _frame(
            {labels[g]: share_of(_row(kinds, (g, True)), _row(kinds, (g, False))) for g in groups}
        )
    }
    for key, ebike in (("ebike", True), ("other", False)):
        found[key] = _frame(
            {
                labels[g]: share_of(
                    _row(treated, (g, ebike, True)), _row(treated, (g, ebike, False))
                )
                for g in groups
            }
        )
    return found


def admitted(folder: Path) -> dict[tuple[bool, bool], pd.DataFrame]:
    """Share of coded injuries treated that were admissions, by (e-bike, motor vehicle).

    Rows by age group, then all ages.
    """
    found = {o: cells(folder, f"{o}_state_bike_cause_mech_age") for o in OUTCOMES}
    by_age = {o: summed(f, ["age", "ebike", "vehicle"]) for o, f in found.items()}
    overall = {o: summed(f, ["ebike", "vehicle"]) for o, f in found.items()}
    result = {}
    for ebike in (True, False):
        for vehicle in (True, False):
            figures = {
                _ages(age): share_of(
                    _row(by_age["hosp"], (age, ebike, vehicle)),
                    _row(by_age["ed"], (age, ebike, vehicle)),
                )
                for age in _age_groups()
            }
            figures[ALL] = share_of(
                _row(overall["hosp"], (ebike, vehicle)), _row(overall["ed"], (ebike, vehicle))
            )
            result[ebike, vehicle] = _frame(figures)
    return result


def _sum(rows: list[pd.Series]) -> pd.Series:
    return sum(rows[1:], rows[0][["low", "high", "hidden", "cells"]])


def ebike_reach(folder: Path, residents: Path, county: str | None = None) -> dict[str, pd.Series]:
    """For ages 10–19 ("teens") and 25–64 ("adults"): e-bike injuries treated per 100,000 a
    year ("<group>_rate") and the group's share of all e-bike injuries treated
    ("<group>_share")."""
    kinds = _treated(folder, "state_bike_cause_mech_age", ["age", "ebike"])
    people = _people(residents, county)
    found = {}
    for name, ages in (("teens", TEENS), ("adults", ADULTS)):
        mine = _sum([_row(kinds, (age, True)) for age in ages])
        rest = _sum([_row(kinds, (age, True)) for age in _age_groups() if age not in ages])
        found[f"{name}_rate"] = rate_of(mine, float(people[ages].sum()))
        found[f"{name}_share"] = share_of(mine, rest)
    return found


def ebike_rates(folder: Path, residents: Path, county: str | None = None) -> pd.DataFrame:
    """E-bike injuries treated per 100,000 a year, rows by age."""
    kinds = _treated(folder, "state_bike_cause_mech_age", ["age", "ebike"])
    people = _people(residents, county)
    return _frame(
        {_ages(age): rate_of(_row(kinds, (age, True)), people[age]) for age in _age_groups()}
    )


def admission_ratio(folder: Path) -> tuple[float, float] | None:
    """E-bike admissions over those expected at ordinary-bike shares for the same ages: the
    lowest and highest the hidden counts allow, rounded outwards to two places.

    None when the hidden counts are too many for the pairing below to give bounds, as in a
    small county: the comparison is then not made.

    As ``ebike.admission_ratio``, from the cause-by-mechanism table this profile reads
    (coded injuries, not visits): expected admissions are, in each age group, e-bike
    injuries treated times the share of ordinary-bike injuries admitted.
    """
    found = {
        o: summed(cells(folder, f"{o}_state_bike_cause_mech_age"), ["age", "ebike"])
        for o in OUTCOMES
    }

    def side(admitted: str, visits: str) -> tuple[list[float], list[float], list[float]]:
        """E-bike admissions, e-bike injuries treated and the ordinary share, by age."""
        # The lowest ratio pairs the fewest e-bike admissions with the most e-bike visits and
        # the highest ordinary share; the highest ratio the reverse.
        other = ("high", "low") if admitted == "low" else ("low", "high")
        hosp, treated, share = [], [], []
        for age in _age_groups():
            e_ed, e_hosp = (_row(found[o], (age, True)) for o in OUTCOMES)
            o_ed, o_hosp = (_row(found[o], (age, False)) for o in OUTCOMES)
            hosp.append(float(e_hosp[admitted]))
            treated.append(float(e_hosp[admitted] + e_ed[visits]))
            ordinary = float(o_hosp[other[0]] + o_ed[other[1]])
            if treated[-1] and not ordinary:
                raise ValueError("an age group with e-bike injuries and no other bicycles")
            share.append(float(o_hosp[other[0]]) / ordinary if ordinary else 0.0)
        return hosp, treated, share

    ends = []
    for admitted, visits in (("low", "high"), ("high", "low")):
        hosp, treated, share = side(admitted, visits)
        ratio = sum(hosp) / sum(t * s for t, s in zip(treated, share, strict=True))
        # More e-bike admissions raise the count and the expected count; the pairing gives
        # true bounds only while the first wins, which is while each share times it is under 1.
        if max(share) * ratio >= 1:
            return None
        ends.append(ratio)
    # Rounded to nine places first, so float noise is not taken outwards as a real excess.
    return math.floor(round(ends[0] * 100, 9)) / 100, math.ceil(round(ends[1] * 100, 9)) / 100


def _pick(
    frame: pd.DataFrame, highest: bool, text: Callable[[pd.Series], str]
) -> tuple[str, str] | None:
    """The groups that could have the highest (or lowest) figure, given every group's range,
    named with their figures as text; None when more than three could, as where most counts
    are hidden.  A group could be highest when its top reaches the highest bottom of any
    group, and lowest when its bottom reaches the lowest top.

    Groups that could each be the end are named in the frame's own order (youngest first,
    by age), each figure with its group, and said to overlap: none is put first as if it
    had won (#312), as where hidden counts leave the youngest ages a wide range.

    None too where a group has too few people for a share: it could be either end."""
    if "few" in frame and frame["few"].astype(bool).any():
        return None
    known = frame.dropna(subset=["low", "high"])
    if known.empty:
        return None
    if highest:
        level = known["high"] >= known["low"].max()
    else:
        level = known["low"] <= known["high"].min()
    tied = [g for g in known.index if level[g]]
    if len(tied) > 3:
        return None
    if len(tied) == 1:
        return str(tied[0]), text(_at(frame, tied[0]))
    wide = _AS_RANGE.get(text, text)  # the overlap shown, not hidden in "about"
    each = [f"{wide(_at(frame, g))} at {g}" for g in tied]
    names = ", ".join(tied[:-1]) + f" and {tied[-1]} ({TIED})"
    return names, ", ".join(each[:-1]) + f" and {each[-1]}"


# Said of groups whose figures overlap, so that any of them could be the highest or lowest.
TIED = "too close to rank"


def _names(picked: tuple[str, str]) -> list[str]:
    """The groups a ``_pick`` names."""
    return picked[0].removesuffix(f" ({TIED})").replace(" and ", ", ").split(", ")


def _ends(
    frame: pd.DataFrame, text: Callable[[pd.Series], str] | None = None
) -> tuple[tuple[str, str] | None, tuple[str, str] | None]:
    """The lowest and the highest group (see ``_pick``), each None when it cannot be named;
    both None when the same group could be either.  Figures as ``text`` puts them, a
    share's range by default."""
    low, high = (_pick(frame, h, text or _share_text) for h in (False, True))
    if low and high and set(_names(low)) & set(_names(high)):
        return None, None
    return low, high


def _admitted_line(share: pd.DataFrame, whole: str) -> str:
    """The share admitted by age: each end that can be named, and the share for all ages,
    each as one figure (``_point``)."""
    least, most = _ends(share, _share_point)
    if least and most:
        return (
            f"- **The share admitted was lowest at ages {least[0]} and highest at {most[0]}:** "
            f"{least[1]} against {most[1]}."
        )
    if least:
        return (
            f"- **The share admitted was lowest at ages {least[0]}:** {least[1]}, against "
            f"{whole} for all ages; no age group clearly had the highest."
        )
    if most:
        return (
            f"- **The share admitted was highest at ages {most[0]}:** {most[1]}, against "
            f"{whole} for all ages; no age group clearly had the lowest."
        )
    return f"- **No age group clearly had the lowest or the highest share admitted:** {whole} for all ages."


def _vehicle_line(vehicle: pd.DataFrame) -> str:
    """How often a motor vehicle was involved, by age: each end that can be named."""
    far, near = _ends(vehicle)
    if near and far:
        return (
            f"- **A motor vehicle was involved most often at ages {near[0]}:** {near[1]} of "
            f"injuries treated. It was involved least often at ages {far[0]}: {far[1]}."
        )
    if near:
        return (
            f"- **A motor vehicle was involved most often at ages {near[0]}:** {near[1]} of "
            "injuries treated. No age group clearly had one involved least often."
        )
    if far:
        return (
            f"- **A motor vehicle was involved least often at ages {far[0]}:** {far[1]} of "
            "injuries treated. No age group clearly had one involved most often."
        )
    return "- **No age group clearly had a motor vehicle involved most or least often.**"


def _middle(frame: pd.DataFrame) -> pd.Series:
    """The middle of each row's range."""
    return (frame["low"] + frame["high"]) / 2


def _times(low: float, high: float) -> str:
    return _span(low, high, places=1)


def admitted_point(ratio: tuple[float, float]) -> str:
    """How often e-bike injuries were admitted against other bicycles', within age."""
    times = _times(*ratio)
    if ratio[0] > 1 or ratio[1] < 1:
        more = "more" if ratio[0] > 1 else "less"
        return (
            f"**E-bike injuries were admitted {more} often: about {times} times as often** as "
            "ordinary-bike injuries to riders of the same ages would be."
        )
    return (
        "**Too few cases to tell whether e-bike injuries were admitted more or less often** "
        "than ordinary-bike injuries to riders of the same ages."
    )


def key_points(
    everyone: pd.DataFrame,
    rates: dict[str, pd.DataFrame],
    vehicle: pd.DataFrame,
    ebikes: dict[str, pd.DataFrame],
    reach: dict[str, pd.Series],
    by_age_rates: pd.DataFrame,
    ratio: tuple[float, float] | None,
) -> dict[str, list[str]]:
    """One or two things to take from each chart, worked out from its figures."""
    treated, share = _split(everyone, "treated"), _split(everyone, "admitted")
    ages = [a for a in treated.index if a != ALL]
    top = _pick(treated.loc[ages], True, _rate_point)
    female, male = (_at(_split(rates[s], "treated"), ALL) for s in ("Female", "Male"))
    by_sex = (male["low"] / female["high"], male["high"] / female["low"])
    used = _pick(ebikes["share"], True, _share_text)
    struck = _pick(by_age_rates, True, _rate_said)
    teens, adults = (reach[f"{g}_share"] for g in ("teens", "adults"))
    if adults["low"] > teens["high"]:
        count = f"By count, ages {ADULTS_LABEL} had more e-bike injuries than ages {TEENS_LABEL}"
    elif teens["low"] > adults["high"]:
        count = f"By count, ages {TEENS_LABEL} had more e-bike injuries than ages {ADULTS_LABEL}"
    else:
        count = f"By count, ages {TEENS_LABEL} and {ADULTS_LABEL} cannot be told apart"
    return {
        "totals": [
            (
                f"- **Injuries treated per resident were highest at ages {top[0]}:** {top[1]}"
                if top
                else "- **No age group clearly had the most injuries treated per resident:**"
            )
            + f" per 100,000 a year, against {_rate_point(_at(treated, ALL))} for all ages.",
            _admitted_line(share.loc[ages], _share_point(_at(share, ALL))),
        ],
        "sexes": [
            f"- **Males were treated at {_times(*by_sex)} times the rate of females**, all ages "
            f"together: {_rate_said(male)} against {_rate_said(female)} per 100,000 a year.",
        ],
        "vehicle": [
            _vehicle_line(vehicle),
        ],
        "ebike": [
            "- **No age group clearly had the largest e-bike share of injuries treated, or the "
            f"most e-bike injuries per resident**; at ages {ADULTS_LABEL}, "
            f"{_rate_said(reach['adults_rate'])} e-bike injuries per 100,000 a year."
            if not used and not struck
            else "- "
            + (
                f"**E-bikes were the largest share of injuries treated at ages {used[0]}** "
                f"({used[1]}), "
                if used
                else "**No age group clearly had the largest e-bike share of injuries treated**; "
            )
            + (
                f"**and e-bike injuries per resident were highest at ages {struck[0]}:** "
                f"{struck[1]} per 100,000 a year, against "
                if struck
                else "**no age group clearly had the most e-bike injuries per resident**, against "
            )
            + f"{_rate_said(reach['adults_rate'])} at ages {ADULTS_LABEL}.",
            f"- **{count}:** ages {ADULTS_LABEL} had {_share_text(adults)} of all e-bike "
            f"injuries treated and ages {TEENS_LABEL} {_share_text(teens)}. A group's count depends on how many people are in it as well "
            "as on their risk.",
        ],
        "admitted": [
            "- **Too few e-bike injuries were counted here to tell whether they were admitted "
            "more or less often** than ordinary-bike injuries to riders of the same ages: too "
            "many of the counts are hidden."
        ]
        if ratio is None
        else [
            f"- {admitted_point(ratio)} "
            "Comparing within age matters, since the share admitted rises and falls with age "
            "and e-bike riders are not spread across ages as other riders are.",
            "- Caveat: an admitted patient's record is fuller than a short emergency visit's, so "
            "an e-bike is probably more often named when the injury is serious. That would make "
            "e-bikes look more serious than they are; the data cannot say by how much.",
        ],
    }


def trend_rates(
    folder: Path, residents: Path, county: str | None = None
) -> dict[str, dict[str, pd.DataFrame]]:
    """Visits and admissions per 100,000 a year, by year, for four broad age groups, or
    for all ages within ``whole_trend``."""
    everyone = _residents(residents, county)
    everyone = everyone.assign(broad=everyone.age_group.map(_broad()))
    people = everyone.groupby(["year", "broad"]).residents.sum()
    years = range(TREND_YEARS[0], TREND_YEARS[1] + 1)
    found: dict[str, dict[str, pd.DataFrame]] = {}
    for outcome in OUTCOMES:
        counted = cells(folder, f"{outcome}_state_trend_total_year_age")
        counted["broad"] = counted.age.map(_broad())
        total = summed(counted, ["year", "broad"])
        found[outcome] = {
            group: _frame(
                {
                    year: rate_of(_row(total, (year, group)), people.loc[(year, group)])
                    for year in years
                }
            )
            for group in dict.fromkeys(_broad().values())
        }
    return found


def trend_kinds(folder: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """By year: share of coded injuries treated with a motor vehicle involved (from the first
    year), and e-bike share (from the first full year of e-bike codes)."""
    treated = _treated(folder, TRENDS_BY_KIND, ["year", "vehicle"])
    kinds = _treated(folder, TRENDS_BY_KIND, ["year", "ebike"])
    years = range(TREND_YEARS[0], TREND_YEARS[1] + 1)
    vehicle = _frame(
        {y: share_of(_row(treated, (y, True)), _row(treated, (y, False))) for y in years}
    )
    ebike = _frame(
        {
            y: share_of(_row(kinds, (y, True)), _row(kinds, (y, False)))
            for y in years
            if y >= EBIKE_CODES
        }
    )
    return vehicle, ebike


def _lines(frames: dict, keys: list, label: Callable[[pd.Series], str]) -> list[str]:
    """Markdown table rows: one per row of the frames, a column per key."""
    first = frames[keys[0]]
    return [
        f"| {row} | " + " | ".join(label(_at(frames[k], row)) for k in keys) + " |"
        for row in first.index
    ]


def _table(columns: list[tuple[pd.DataFrame, Callable[[pd.Series], str]]]) -> list[str]:
    """Markdown table rows: one per row of the first frame, a column per (frame, writer)."""
    return [
        f"| {row} | " + " | ".join(write(_at(frame, row)) for frame, write in columns) + " |"
        for row in columns[0][0].index
    ]


def _share_text(figure: pd.Series) -> str:
    return "too few" if figure.get("few") else _percent(figure["low"], figure["high"])


def _share_point(figure: pd.Series) -> str:
    return "too few" if figure.get("few") else _point(figure["low"], figure["high"], 100, unit="%")


# Groups too close to tell apart are each given as a range, not a point, so the reader
# sees the overlap: a wide range from hidden counts ("0 to 6%") can cover a narrow one.
_AS_RANGE: dict[Callable[[pd.Series], str], Callable[[pd.Series], str]] = {
    _rate_point: _rate_said,
    _share_point: _share_text,
}


def charts(
    everyone: pd.DataFrame,
    rates: dict[str, pd.DataFrame],
    vehicle: pd.DataFrame,
    ebikes: dict[str, pd.DataFrame],
    serious: dict[tuple[bool, bool], pd.DataFrame],
) -> dict[str, str]:
    """The report's charts, as SVG, from the figures its tables print."""
    from bike_safety_ca.hospital import charts as draw

    one = [("all", "All riders", draw.FIRST)]
    sexes = [("Female", "Female", draw.FIRST), ("Male", "Male", draw.SECOND)]
    kinds = [("ebike", "E-bikes", draw.FIRST), ("other", "Other bicycles", draw.SECOND)]
    treated, admitted_share = "Injuries treated per 100,000 a year", "Share admitted"
    return {
        "totals": draw.ranged(
            [
                (treated, {"all": _split(everyone, "treated")}, _per, False),
                (admitted_share, {"all": _split(everyone, "admitted")}, _drawn, True),
            ],
            one,
        ),
        "sexes": draw.ranged(
            [
                (treated, {s: _split(rates[s], "treated") for s in SEXES}, _per, False),
                (
                    admitted_share,
                    {s: _split(rates[s], "admitted") for s in SEXES},
                    _drawn,
                    True,
                ),
            ],
            sexes,
        ),
        "vehicle": draw.ranged([("Motor vehicle involved", {"all": vehicle}, _drawn, True)], one),
        "ebike": draw.ranged(
            [
                ("E-bike share of injuries treated", {"ebike": ebikes["share"]}, _drawn, True),
                (
                    "Motor vehicle involved",
                    {"ebike": ebikes["ebike"], "other": ebikes["other"]},
                    _drawn,
                    True,
                ),
            ],
            kinds,
        ),
        "admitted": draw.ranged(
            [
                (
                    "Admitted: motor vehicle involved",
                    {"ebike": serious[True, True], "other": serious[False, True]},
                    _drawn,
                    True,
                ),
                (
                    "Admitted: no motor vehicle",
                    {"ebike": serious[True, False], "other": serious[False, False]},
                    _drawn,
                    True,
                ),
            ],
            kinds,
        ),
    }


def _change(before: pd.Series, after: pd.Series) -> str:
    """The change from one figure to another as a signed percentage, rounded outwards."""
    if not before["low"] or not before["high"]:
        return "from none"
    low, high = after["low"] / before["high"] - 1, after["high"] / before["low"] - 1
    # Rounded to nine places first, so float noise is not taken outwards.
    one, two = math.floor(round(low * 100, 9)), math.ceil(round(high * 100, 9))
    if low == high:
        one = two = round(low * 100)
    return f"{one:+d}%" if one == two else f"{one:+d} to {two:+d}%"


# A change whose range runs both ways and is at least this wide (percentage points) says
# only that the cases are too few.
WIDE_CHANGE = 100


def _too_wide(before: pd.Series, after: pd.Series) -> bool:
    """Whether the change between two figures' ranges is too wide to show a rise or fall."""
    if not before["low"] or not before["high"]:
        return False
    low, high = after["low"] / before["high"] - 1, after["high"] / before["low"] - 1
    # Rounded as in ``_change``, so float noise does not decide a width of exactly 100.
    return low < 0 < high and round((high - low) * 100, 9) >= WIDE_CHANGE


def _rose(before: pd.Series, after: pd.Series) -> bool | None:
    """True if every figure the ranges allow rose, False if every one fell, else None."""
    if after["low"] > before["high"]:
        return True
    if after["high"] < before["low"]:
        return False
    return None


def ebike_counts(folder: Path) -> dict[bool, pd.DataFrame]:
    """Coded injuries treated by year, for e-bikes (True, from ``EBIKE_CODES``) and others."""
    kinds = _treated(folder, TRENDS_BY_KIND, ["year", "ebike"])
    years = range(EBIKE_CODES, TREND_YEARS[1] + 1)
    return {e: _frame({y: _row(kinds, (y, e)) for y in years}) for e in (True, False)}


def _whole_points(trends: dict[str, dict[str, pd.DataFrame]]) -> dict[str, list[str]]:
    """The key point for the trend in visits and admissions, all ages together."""
    first, last = TREND_YEARS
    (ed,), (hosp,) = (trends[o].values() for o in OUTCOMES)
    a, b = _at(ed, first), _at(ed, last)
    lead = {True: "rose", False: "fell"}.get(_rose(a, b), "show no clear change")  # type: ignore[arg-type]
    return {
        "trend_rates": [
            f"- **Over {first}–{last}, emergency visits per resident {lead}:** {_rate_said(a)} in "
            f"{first}, {_rate_said(b)} in {last} per 100,000, all ages together. Admissions: "
            f"{_rate_said(_at(hosp, first))} in {first}, {_rate_said(_at(hosp, last))} in {last}."
        ]
    }


def _kind_points(vehicle: pd.DataFrame, counts: dict[bool, pd.DataFrame]) -> dict[str, list[str]]:
    """Key points for the trends in motor vehicles and e-bikes."""
    first, last = TREND_YEARS

    def count_text(ebike: bool) -> str:
        a, b = _at(counts[ebike], EBIKE_CODES), _at(counts[ebike], last)
        return (
            f"{_span(a['low'], a['high'])} in {EBIKE_CODES}, {_span(b['low'], b['high'])} in {last}"
        )

    ebike_ends, other_ends = (
        (_at(counts[kind], EBIKE_CODES), _at(counts[kind], last)) for kind in (True, False)
    )
    # The counts by year are in the appendix table either way.
    others = "" if _too_wide(*other_ends) else f"Other bicycles: {_change(*other_ends)}."
    unsure = _too_wide(*ebike_ends)
    said = (
        f"Too few e-bike injuries to tell whether they rose or fell from {EBIKE_CODES} to {last}."
        if unsure
        else f"E-bike injuries treated, {EBIKE_CODES} to {last}: {_change(*ebike_ends)}."
    )
    ebike_change = f"- **{f'{said} {others}'.strip()}** " + (
        "" if unsure else f"E-bikes: {count_text(True)}. "
    )
    start, end = _at(vehicle, first), _at(vehicle, last)
    # A year with no share given could be the lowest, so then none is named.
    gaps = bool(vehicle["low"].isna().any())
    low_year = first if gaps else int(str(_middle(vehicle).idxmin()))
    low = _at(vehicle, low_year)
    # Said only where hidden counts can't turn it round.
    if math.isnan(start["low"]) or math.isnan(end["low"]):
        lowest = (
            f"- **Too few injuries in {first} or {last} to compare the share with a motor vehicle "
            "involved.**"
        )
    elif low_year not in (first, last) and low["high"] < vehicle["low"].drop(low_year).min():
        lowest = (
            f"- **The share with a motor vehicle involved was lowest in {low_year}** "
            f"({_share_text(low)}), against {_share_text(start)} in {first} and "
            f"{_share_text(end)} in {last}."
        )
    else:
        lowest = (
            f"- **The share with a motor vehicle involved** was {_share_text(start)} in {first} "
            f"and {_share_text(end)} in {last}"
            + (
                f", and lower in {low_year} ({_share_text(low)})."
                if low["high"] < min(start["low"], end["low"])
                else "."
            )
        )
    return {
        "trend_vehicle": [
            lowest,
            f"{ebike_change}Other bicycles: {count_text(False)}."
            + (
                ""
                if unsure
                else " Part of a rise in e-bike injuries may be coders taking up the new code."
            ),
        ],
    }


def trend_points(
    trends: dict[str, dict[str, pd.DataFrame]],
    vehicle: pd.DataFrame,
    counts: dict[bool, pd.DataFrame],
) -> dict[str, list[str]]:
    """Key points for the trend charts, worked out from their figures."""
    first, last = TREND_YEARS
    before = EBIKE_CODES - 1  # the last year before e-bike codes were in full use
    ed, hosp = trends["ed"], trends["hosp"]

    def growth(frame: pd.DataFrame, start: int) -> float:
        return float(_middle(frame).loc[last] / _middle(frame).loc[start])

    if len(ed) == 1:
        return _whole_points(trends) | _kind_points(vehicle, counts)
    most = max(ed, key=lambda g: growth(ed[g], first))
    since = sorted(ed, key=lambda g: growth(ed[g], before), reverse=True)

    def rose(group: str, start: int) -> bool | None:
        return _rose(_at(ed[group], start), _at(ed[group], last))

    # The leads say "grew" only of rates that clearly rose; groups are still picked by the
    # middle of each range.
    whole = rose(most, first)
    if whole:
        span_lead = f"emergency visits grew most for ages {most.lower()}"
    elif all(rose(g, first) is False for g in ed):
        span_lead = f"emergency visits fell in every age group, least for ages {most.lower()}"
    else:
        # Said of the chosen group alone: another may have clearly grown by less.
        span_lead = f"the highest change in emergency visits was for ages {most.lower()}"
    pair = f"ages {since[0].lower()} and {since[1].lower()}"
    if rose(since[0], before) and rose(since[1], before):
        recent_lead = f"emergency visits grew most for {pair}"
    else:
        recent_lead = f"the highest changes in emergency visits were for {pair}"

    def ed_text(group: str, start: int) -> str:
        a, b = _at(ed[group], start), _at(ed[group], last)
        return f"{_rate_said(a)} in {start}, {_rate_said(b)} in {last} ({_change(a, b)})"

    return {
        "trend_rates": [
            f"- **Over {first}–{last}, {span_lead}:** "
            f"{ed_text(most, first)} per 100,000. Their admissions: "
            f"{_rate_said(_at(hosp[most], first))} in {first}, "
            f"{_rate_said(_at(hosp[most], last))} in {last}.",
            f"- **From {before} to {last}, {recent_lead}:** {ed_text(since[0], before)} for "
            f"{since[0].lower()}; {ed_text(since[1], before)} for {since[1].lower()}.",
        ],
    } | _kind_points(vehicle, counts)


def unclear(folder: Path) -> set[str]:
    """The sections in which hidden counts leave nothing to tell: "vehicle" (no age stands
    out), "admitted" (e-bikes can't be told from other bicycles) and "trend_vehicle" (nothing
    clearly rose or fell), each only where its ranges are wide."""
    found = set()
    vehicle = vehicle_by_age(folder)
    if _ends(vehicle) == (None, None) and _wide(vehicle):
        found.add("vehicle")
    ratio = admission_ratio(folder)
    if ratio is None or (ratio[0] <= 1 <= ratio[1] and ratio[1] >= 2 * ratio[0]):
        found.add("admitted")
    if not (folder / f"ed_{TRENDS_BY_KIND}.csv").is_file():
        return found
    first, last = TREND_YEARS
    share, counts = trend_kinds(folder)[0], ebike_counts(folder)
    ends = [(_at(share, first), _at(share, last))]
    ends += [(_at(counts[k], EBIKE_CODES), _at(counts[k], last)) for k in (True, False)]
    if share.loc[[first, last], "low"].isna().any():
        return found | {"trend_vehicle"}
    lower = share["high"].min() < min(ends[0][0]["low"], ends[0][1]["low"])
    if not lower and all(_rose(*pair) is None for pair in ends) and _wide(share.loc[[first, last]]):
        found.add("trend_vehicle")
    return found


def _wide(shares: pd.DataFrame) -> bool:
    return bool((shares["high"] - shares["low"]).max() >= WIDE)


def trend_section(
    folder: Path, residents: Path, county: str | None = None
) -> tuple[list[str], list[str], dict[str, str]]:
    """The trends' Markdown (body and appendix tables) and charts."""
    from bike_safety_ca.hospital import charts as draw

    trends = trend_rates(folder, residents, county)
    vehicle_years, ebike_years = trend_kinds(folder)
    points = trend_points(trends, vehicle_years, ebike_counts(folder))
    keys = list(dict.fromkeys(_broad().values()))
    colours = dict(zip(keys, (draw.FIRST, draw.SECOND, draw.THIRD, draw.FOURTH)))
    drawn = {
        "trend_rates": draw.lines(
            [("ED visits per 100,000", trends["ed"]), ("Admissions per 100,000", trends["hosp"])],
            colours,
        ),
    }
    # Without a share for every year there is no line to draw; the table has the rest.
    whole = not vehicle_years["low"].isna().any()
    if whole:
        drawn["trend_vehicle"] = draw.lines(
            [("Motor vehicle involved", {"All ages": vehicle_years})],
            {"All ages": draw.FIRST},
            percent=True,
        )
    body = [
        f"## Trends, {TREND_YEARS[0]}–{TREND_YEARS[1]}",
        "",
        "### Visits and admissions per resident",
        "",
        *points["trend_rates"],
        "",
        "<!-- chart: trend_rates -->",
        "",
        "Visits and admissions per 100,000 residents in each year, each visit counted once. "
        f"{_see('trend_ed', 'trend_hosp')} Bands: a 95% interval for chance. {CREDIT}",
        "",
        "### Motor vehicles and e-bikes",
        "",
        *points["trend_vehicle"],
        "",
        *(["<!-- chart: trend_vehicle -->", ""] if whole else []),
        "Share of injuries treated coded as a collision with a motor vehicle in traffic, by year."
        + (" Band: a 95% interval for chance." if whole else "")
        + f" {CREDIT}",
        "",
        "| Year | Motor vehicle involved | E-bike share of injuries treated |",
        "|---|---:|---:|",
        *(
            f"| {year} | {_share_text(row)} | "
            + (_share_text(_at(ebike_years, year)) if year in ebike_years.index else "—")
            + " |"
            for year, row in vehicle_years.iterrows()
        ),
        "",
        "*E-bike codes start in October 2022, so their share is given from 2023. Two years are "
        "too few for a trend, and a share that grows as coders take up a new code is not "
        f"growth in injuries alone. {TABLE_NOTE}* {CREDIT}",
        "",
    ]
    tables = []
    for outcome in OUTCOMES:
        tables += [
            _table_head(f"trend_{outcome}"),
            "",
            "| Year | " + " | ".join(keys) + " |",
            "|---|" + "---:|" * len(keys),
            *_lines(trends[outcome], keys, _rate_text),
            "",
            f"*Each visit is counted once. {TABLE_NOTE}* {CREDIT}",
            "",
        ]
    return body, tables, drawn


def markdown(
    folder: Path, residents: Path, county: str | None = None, sexes: bool | None = None
) -> tuple[str, dict[str, str]]:
    """The report and its charts: for a ``county``, with the joined age groups.  ``sexes``,
    whether to split by age and sex, is for a caller that checks for hidden counts itself
    (``hospital.combined``); without it the report checks, and decides."""
    with joined_ages(county is not None):
        return _markdown(folder, residents, county, sexes)


def _markdown(
    folder: Path, residents: Path, county: str | None = None, sexes: bool | None = None
) -> tuple[str, dict[str, str]]:
    """The report's Markdown and its charts (SVG), for ``pdf.write``.

    Each section is a chart; the figures behind the charts are tables in the appendix.
    """
    # A county's profile tables carry the state tables' names: check they are that county's.
    er.check_source(folder, None, STATE_YEARS, STATE_YEARS, required=TABLES, state_county=county)
    # The trends come from two later tables; until they are pulled the report leaves them out.
    saved = json.loads((folder / er.MANIFEST).read_text())["files"]
    has_trends = all(f"{name}.csv" in saved for name in TREND_TABLES)
    first, last = STATE_YEARS
    span = f"{first}–{last}"
    everyone = rates_by_age(folder, residents, county)
    rates = rates_by_age_sex(folder, residents, county)
    vehicle = vehicle_by_age(folder)
    by_age, by_sex = ebike_figures(folder, "age"), ebike_figures(folder, "sex")
    serious = admitted(folder)
    # Totals stay exact, so where the split by age and sex would give a hidden count away
    # beside them, the report leaves that split out.
    if sexes is None:
        sexes = not leaks(folder)
        if not sexes:
            disclosure.refuse(leaks(folder, sexes=False))
    drawn = charts(everyone, rates, vehicle, by_age, serious)
    if not sexes:
        del drawn["sexes"]
    if county:
        del drawn["admitted"]
    points = key_points(
        everyone,
        rates,
        vehicle,
        by_age,
        ebike_reach(folder, residents, county),
        ebike_rates(folder, residents, county),
        admission_ratio(folder),
    )
    trend_body: list[str] = []
    trend_tables: list[str] = []
    if has_trends:
        trend_body, trend_tables, trend_charts = trend_section(folder, residents, county)
        drawn |= trend_charts
    ebike_keys = ["share", "ebike", "other"]
    ebike_head = (
        "E-bike share of injuries treated | Motor vehicle involved, e-bikes | "
        "Motor vehicle involved, other bicycles |"
    )
    women, men = (_share_text(_at(by_sex["share"], s)) for s in ("Female", "Male"))
    place = f"{county} County" if county else "California"
    who = f"residents of {place}" if county else "all California residents"
    lines = [
        f"# Bike injuries treated in hospital: {place}, {span}",
        "",
        f"**{SHARING}**",
        "",
        "**Purpose.** To help cities improve local bike safety: who is hurt badly enough to be "
        "treated in hospital, on what kind of bicycle, and how often a motor vehicle was involved.",
        "",
        "**Source.** California Department of Public Health, EpiCenter – California Injury Data "
        f"Online: unintentional injuries to pedal cyclists, {who}, {span}"
        + (f" (trends {TREND_YEARS[0]}–{TREND_YEARS[1]}). " if has_trends else ". ")
        + "Residents: U.S. Census Bureau, Population Estimates Program. Each chart's figures "
        "are tables in the appendix.",
        "",
        f"**{RANGES}**",
        "",
        "## Bike injuries treated in hospital, by age",
        "",
        *points["totals"],
        "",
        "<!-- chart: totals -->",
        "",
        "Unintentional bicycle injuries only. Injuries treated per 100,000 a year: emergency "
        "department visits plus hospital "
        "admissions per 100,000 residents a year, each visit counted once (a visit that ends "
        "in admission counts once, as an admission). Share admitted: the share of those that were "
        f"admissions. {_see('totals')} {CHART_NOTE} {CREDIT}",
        "",
        *(
            [
                "## Bike injuries treated in hospital, by age and sex",
                "",
                *points["sexes"],
                "",
                "<!-- chart: sexes -->",
                "",
                "As above, for women and men. Records with sex other than male or female, or not "
                f"recorded, are left out: {unknown_sex(folder)}. {_see('sexes')} {CHART_NOTE} {CREDIT}",
                "",
            ]
            if sexes
            else []
        ),
        "## How often a motor vehicle was involved, by age",
        "",
        *points["vehicle"],
        "",
        "<!-- chart: vehicle -->",
        "",
        "Share of bicycle injuries treated (emergency department visits plus admissions) coded "
        f"as a collision with a motor vehicle in traffic. {_see('vehicle')} {CHART_NOTE} "
        f"{CREDIT}",
        "",
        "## Electric bicycles, by age",
        "",
        *points["ebike"],
        "",
        "<!-- chart: ebike -->",
        "",
        "E-bike share of injuries treated: of all bicycle injuries treated (emergency department "
        "visits plus admissions), "
        "the share whose cause names an electric bicycle. It is a floor: no code says a "
        "bicycle's kind is unknown, so a record that does not name an electric bicycle counts "
        "as an ordinary one, and the range shown comes from hidden counts only. Motor vehicle "
        "involved: the share coded as a collision with a motor vehicle, for each kind of "
        "bicycle. By sex, "
        f"e-bikes were {women} of injuries treated among women and {men} among men. "
        f"{_see('ebike', 'ebike_sex')} {CHART_NOTE} {CREDIT}",
        "",
        "## How serious: share of injuries treated that were admissions",
        "",
        *points["admitted"],
        "",
        # A county's ages split by bicycle and vehicle leave too few counts for a chart; its
        # figures are in the appendix and the table below.
        *(
            ["<!-- chart: admitted -->", "", f"{_see('admitted')} {CHART_NOTE} {CREDIT}", ""]
            if not county
            else []
        ),
        "| All ages | Motor vehicle involved | No motor vehicle |",
        "|---|---:|---:|",
        *(
            f"| {label} | "
            + " | ".join(_share_text(_at(serious[ebike, v], ALL)) for v in (True, False))
            + " |"
            for ebike, label in ((True, "Electric bicycle"), (False, "Other bicycle"))
        ),
        "",
        f"*{TABLE_NOTE}* {CREDIT}" + (f" {_see('admitted')}" if county else ""),
        "",
        *trend_body,
        "## Limits",
        "",
        "- **Per resident, not per ride.** There is no count of riders or miles, so a group that "
        "rides more will have more injuries per resident.",
        "- **Injuries, not visits, in the splits.** A visit coded under two causes or mechanisms "
        "is counted under each, so the shares are of coded injuries. The rates by age "
        "count each visit once.",
        *(
            []
            if sexes
            else [
                "- **No figures by age and sex.** Beside the exact totals they would let a reader "
                "work out counts that CDPH hides to protect patients' privacy."
            ]
        ),
        "- **Coding.** A record names an e-bike or a motor vehicle only if it was noted; a "
        "change in how fully these are recorded looks like a change in injuries. The e-bike "
        "share is a floor.",
        "- **Seriousness and coding.** An e-bike is probably named more often on the fuller "
        "record of an admitted patient than on a short emergency visit's, which would make "
        "e-bike injuries look more serious than they are.",
        "- **Two kinds of uncertainty.** Ranges cover hidden counts; the charts' intervals add "
        "chance. Neither covers coding.",
        "",
        "<!-- appendix -->",
        "",
        "## Appendix: the figures as tables",
        "",
        _table_head("totals"),
        "",
        "| Age | ED visits per 100,000 | Admissions per 100,000 | Both per 100,000 | "
        "Share admitted |",
        "|---|---:|---:|---:|---:|",
        *_table(
            [
                (_split(everyone, "ed"), _rate_text),
                (_split(everyone, "hosp"), _rate_text),
                (_split(everyone, "treated"), _rate_text),
                (_split(everyone, "admitted"), _share_text),
            ]
        ),
        "",
        '*Rates are per resident a year; each visit is counted once. "Suppressed" marks a '
        f"count the source hides (under 11), entered as 1 to 10. {TABLE_NOTE}* " + CREDIT,
        "",
        *(
            [
                _table_head("sexes"),
                "",
                "| Age | Both per 100,000, female | Both per 100,000, male | Share admitted, female | "
                "Share admitted, male |",
                "|---|---:|---:|---:|---:|",
                *_table(
                    [(_split(rates[s], "treated"), _rate_text) for s in ("Female", "Male")]
                    + [(_split(rates[s], "admitted"), _share_text) for s in ("Female", "Male")]
                ),
                "",
                f"*Records with sex other than male or female, or not recorded, are left out. "
                f"{TABLE_NOTE}* {CREDIT}",
                "",
            ]
            if sexes
            else []
        ),
        _table_head("vehicle"),
        "",
        "| Age | All riders |",
        "|---|---:|",
        *_table([(vehicle, _share_text)]),
        "",
        f"*{TABLE_NOTE}* {CREDIT}",
        "",
        _table_head("ebike"),
        "",
        f"| Age | {ebike_head}",
        "|---|---:|---:|---:|",
        *_lines(by_age, ebike_keys, _share_text),
        "",
        f"*{TABLE_NOTE}* {CREDIT}",
        "",
        _table_head("ebike_sex"),
        "",
        f"| Sex | {ebike_head}",
        "|---|---:|---:|---:|",
        *_lines(by_sex, ebike_keys, _share_text),
        "",
        f"*{TABLE_NOTE}* {CREDIT}",
        "",
        _table_head("admitted"),
        "",
        "| Age | E-bike, motor vehicle | Other, motor vehicle | E-bike, no motor vehicle | "
        "Other, no motor vehicle |",
        "|---|---:|---:|---:|---:|",
        *_lines(serious, [(True, True), (False, True), (True, False), (False, False)], _share_text),
        "",
        f"*{TABLE_NOTE}* {CREDIT}",
        "",
        *trend_tables,
        "## Appendix: how the figures are worked out",
        "",
        "**Treated.** Emergency department visits plus admissions. A visit that ends in "
        "admission at the same hospital is counted once, as an admission. Admissions use the "
        "comprehensive definition (a bicycle-injury code anywhere on the record).",
        "",
        '**Motor vehicle involved.** EpiCenter\'s mechanism "MVT-Pedal Cyclist": a pedal '
        "cyclist hurt in a collision with a motor vehicle in traffic. Falls, collisions with "
        "other cyclists or pedestrians, and crashes off the road are the other mechanism.",
        "",
        "**Electric bicycle.** A cause naming an electric (assisted) bicycle, in use since "
        "October 2022.",
        "",
        "**Shares.** The lowest share pairs the fewest cases in the group with the most outside "
        "it, and the highest the reverse. A group that joins hidden and published counts is "
        "printed as a range: its published part is in the source's own table.",
        "",
        f'**Too few.** A share is not given for a group that could be under {FEWEST} people: "0%" '
        'or "100%" of a few people would say something about each of them.',
        "",
        "**Chance intervals.** For a share, the 95% Wilson score interval; for a rate, the exact "
        "95% Poisson interval for its count. Each is taken at the ends of the range: the lower "
        "limit at the lowest figure, the upper at the highest.",
        "",
        "**Hidden counts.**",
        "",
        *HIDDEN_COUNTS,
        "",
        links.MADE_WITH,
        "",
    ]
    return "\n".join(lines), drawn


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Bicycle injuries treated in hospital, California or one county."
    )
    parser.add_argument(
        "--county",
        choices=population.NAMES,
        metavar="COUNTY",
        help="one county (its tables from the EpiCenter download's --profile); else the state",
    )
    parser.add_argument("--tables", type=Path, required=True, help="an EpiCenter folder")
    parser.add_argument("--residents", type=Path, required=True, help="the Census PEP folder")
    parser.add_argument("--out", type=Path, required=True, help="folder for the report")
    parser.add_argument("--pdf", action="store_true", help="also print a PDF (needs Chrome)")
    args = parser.parse_args(argv)
    text, drawn = markdown(args.tables, args.residents, args.county)
    args.out.mkdir(parents=True, exist_ok=True)
    stem = "hospital_profile_" + (args.county or "california").lower().replace(" ", "_")
    (args.out / f"{stem}.md").write_text(text)
    print(f"wrote {args.out / f'{stem}.md'}")
    if args.pdf:
        from bike_safety_ca.hospital import pdf

        print(f"wrote {pdf.write(stem, text, drawn, args.out)}")


if __name__ == "__main__":
    main()
