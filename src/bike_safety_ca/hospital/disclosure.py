"""Whether a hospital page gives away a count its source hides.

EpiCenter hides counts under 11, and a page enters each as 1 to 10.  Two tables that count
the same people can still give one away together: an exact total beside every part but the
hidden one.  ``narrowed`` looks for that.  It takes a reader who knows

- every figure a page prints, exactly and not as rounded, wherever it is: in a table, a
  sentence, a chart, a chart's label or spoken description, or the PDF;
- which cells are hidden, and which tables count the same people;

and finds the least and the most each hidden count can then be.  At least ``LEAST`` values
must be left.  A page that fails prints less detail, and keeps its totals exact.  Only how
many cells fail is ever returned: not which, and not what they hold.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

SAME, NOT_LESS = "same", "not less"


LEAST = 5
"""How many values a hidden count must still be able to have."""


@dataclass(frozen=True)
class Table:
    """The cells behind some printed figures: ``low``, ``high`` and ``hidden``.  ``by`` names
    the columns whose every combination the page is taken to print: the sum of its published
    cells, and how many are hidden.  A row with ``printed`` false is not on it at all."""

    cells: pd.DataFrame
    by: list[str]


@dataclass(frozen=True)
class Link:
    """Two tables' sums agree (``SAME``), or the first's is not less, for each value of ``by``.
    ``only`` takes just the second's rows with one mechanism; a blank value is left out."""

    first: str
    second: str
    by: list[str] = field(default_factory=list)
    kind: str = SAME
    only: bool | None = None


def _terms(table: Table, split: list[str]) -> tuple[pd.DataFrame, list[tuple[np.ndarray, float]]]:
    """A table's unknowns, by the columns of ``split`` that links use, and what the page says
    of them: a hidden cell is 1 to 10; published ones are known only as each printed sum."""
    c = table.cells.reset_index(drop=True).astype({"low": float, "high": float})
    hidden = c.hidden.astype(bool)
    absent = ~c.printed.astype(bool) if "printed" in c else pd.Series(False, index=c.index)
    parts = [c[hidden].assign(low=1.0, high=10.0, target=True)]
    # A published count is 11 or more, or none.
    gone = c[absent & ~hidden]
    parts.append(gone.assign(low=gone.low.clip(upper=11), high=np.inf, target=False))
    known = c[~hidden & ~absent].assign(whole=0)
    by = ["whole", *table.by]
    whole: Any = known.groupby(by).low.sum()
    keep = [*by, *(col for col in split if col in c and col not in by)]
    fine = known.groupby(keep).low.sum().reset_index(name="sum")
    alone = fine.groupby(by)["sum"].transform("size").eq(1)
    fine["low"], fine["high"] = (
        fine["sum"].where(alone, fine["sum"].clip(upper=11)),
        fine["sum"].where(alone, np.inf),
    )
    parts.append(fine.drop(columns="sum").assign(target=False))
    at = pd.concat(parts, ignore_index=True)
    sums = []
    for group, rows in at[at.whole.notna()].groupby(by) if len(known) else []:
        if len(rows) > 1:
            sums.append((rows.index.to_numpy(), float(whole[group])))
    return at, sums


def narrowed(tables: dict[str, Table], links: Iterable[Link], least: int = LEAST) -> dict[str, int]:
    """How many hidden cells of each table can be narrowed to fewer than ``least`` values."""
    links = [link for link in links if {link.first, link.second} <= set(tables)]
    split = sorted({c for link in links for c in link.by} | {"vehicle"})
    terms, sums = {}, {}
    for name, table in tables.items():
        terms[name], sums[name] = _terms(table, split)
    start, at = {}, 0
    for name, t in terms.items():
        start[name], at = at, at + len(t)
    if not at:
        return {}
    low = np.concatenate([t.low.to_numpy(float) for t in terms.values()])
    high = np.concatenate([t.high.to_numpy(float) for t in terms.values()])
    rows, bottom, top = [], [], []
    for name, said in sums.items():
        for members, whole in said:
            row = np.zeros(at)
            row[start[name] + members] = 1
            rows.append(row)
            bottom.append(whole)
            top.append(whole)
    for link in links:
        groups: dict[object, np.ndarray] = {}
        for name, sign in ((link.first, 1.0), (link.second, -1.0)):
            t = terms[name]
            keys = t[link.by].itertuples(index=False, name=None) if link.by else [()] * len(t)
            for i, key in enumerate(keys):
                if "" in key:
                    continue
                if sign < 0 and link.only is not None and t.vehicle[i] != link.only:
                    continue
                groups.setdefault(key, np.zeros(at))[start[name] + i] = sign
        for row in groups.values():
            rows.append(row)
            bottom.append(0.0)
            top.append(0.0 if link.kind == SAME else np.inf)
    given = [LinearConstraint(np.array(rows), bottom, top)] if rows else []

    def end(cell: int, sign: float) -> float:
        """The least (``sign`` 1) or most (-1) a cell can be."""
        aim = np.zeros(at)
        aim[cell] = sign
        found = milp(aim, constraints=given, bounds=Bounds(low, high), integrality=np.ones(at))
        if found.status == 2:
            raise ValueError("the tables contradict each other, so hidden counts cannot be checked")
        if found.status != 0:
            raise RuntimeError("the check on hidden counts did not finish")
        return round(float(found.x[cell]))

    count = {}
    for name, t in terms.items():
        cells = [start[name] + int(i) for i in np.flatnonzero(t.target.to_numpy(bool))]
        count[name] = sum(end(i, -1) - end(i, 1) + 1 < least for i in cells)
    return {name: n for name, n in count.items() if n}


def refuse(found: dict[str, int]) -> None:
    """Stop a report that would give hidden counts away, saying only how many."""
    if found:
        raise ValueError(
            f"the report would let a reader narrow {sum(found.values())} hidden counts"
        )


# --- the bike report's tables, and which of them count the same people ----------------------

PROFILE = {
    "total_age_groups": ["age"],
    "total_age_sex": ["age", "sex"],
    "bike_mech_age_sex": ["age", "vehicle"],
    "bike_cause_mech_age": ["age", "ebike", "vehicle"],
    "bike_cause_mech_sex": ["sex", "ebike", "vehicle"],
    "trend_total_year_age": ["year", "broad"],
    "trend_bike_cause_mech_year": ["year", "ebike", "vehicle"],
}
"""Each table's printed split."""

LINKS = [
    # Visits, each counted once.
    Link("total_age_groups", "total_age_sex", ["age"]),
    Link("trend_total_year_age", "total_age_groups", ["period", "broad"]),
    Link("trend_total_year_age", "total_age_sex", ["period", "broad"]),
    # A visit coded under two mechanisms, or two causes, is counted under each.
    Link("bike_mech_age_sex", "total_age_groups", ["age"], NOT_LESS),
    Link("bike_mech_age_sex", "total_age_sex", ["age"], NOT_LESS),
    Link("bike_cause_mech_age", "bike_mech_age_sex", ["age", "vehicle"], NOT_LESS),
    Link("bike_cause_mech_sex", "bike_mech_age_sex", ["vehicle"], NOT_LESS),
    Link("bike_cause_mech_age", "bike_cause_mech_sex", ["ebike", "vehicle"]),
    Link("trend_bike_cause_mech_year", "bike_cause_mech_age", ["period", "ebike", "vehicle"]),
    Link("trend_bike_cause_mech_year", "bike_cause_mech_sex", ["period", "ebike", "vehicle"]),
    Link("trend_bike_cause_mech_year", "trend_total_year_age", ["year"], NOT_LESS),
    # The same holds of each sex, wherever the page or a reader can tell them apart.
    Link("bike_mech_age_sex", "total_age_sex", ["age", "sex"], NOT_LESS),
    Link("bike_cause_mech_sex", "bike_mech_age_sex", ["sex", "vehicle"], NOT_LESS),
    *(Link("total_age_sex", "bike_mech_age_sex", ["age", "sex"], NOT_LESS, v)
      for v in (True, False)),
    # A visit counts once under any one mechanism, so each is at most the visits.
    *(Link(t, "bike_mech_age_sex", ["age"], NOT_LESS, v)
      for t in ("total_age_groups", "total_age_sex") for v in (True, False)),
]  # fmt: skip

# The walking report's own tables, beside the bike report's.
WALKING = [
    Link("ped yearly", "ped by age"),
    Link("ped yearly", "ped by race"),
    Link("ped by age", "ped by race"),
    Link("bike yearly", "bike_mech_age_sex", ["period", "vehicle"]),
    Link("bike yearly", "trend_total_year_age", ["year"], NOT_LESS),
    *(Link("trend_total_year_age", "bike yearly", ["year"], NOT_LESS, v) for v in (True, False)),
    Link("trend_bike_cause_mech_year", "bike yearly", ["year", "vehicle"], NOT_LESS),
]
