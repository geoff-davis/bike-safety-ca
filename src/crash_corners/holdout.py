"""Hold-out check: how well do rankings built on early crashes find later ones?

Each ranking uses only crashes up to a cut-off year and is scored on the bike
crashes after it.  All figures are counts per ranking, not individual records.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any

import pandas as pd

from crash_corners import CAR, CHILD, CYCLISTS
from crash_corners.crash_history import (
    MIN_CRASHES,
    fit_history_model,
    rank_intersections,
    rank_score,
    street_blend_score,
    top_share,
)

Window = tuple[int, int, int | None]
Streets = Mapping[Any, Collection[str]]
Rankings = Callable[[pd.Series, pd.Series], Mapping[str, pd.Series]]

WINDOWS: tuple[Window, ...] = ((2018, 2019, 2022), (2020, 2021, 2022), (2022, 2023, None))
OUTCOMES = {"All cyclists": CYCLISTS, "Cyclists 18 or under": [CHILD]}
TOPS = (25, 50, 100)
# Fewer later crashes than this and a rank score says little: its uncertainty is
# roughly 0.09 either way at 10 crashes and 0.05 at 30.
MIN_LATER = 30


MODEL = "Street-length model"
EARLIER_MODEL = "Crash history with same-street averages"
# For an outcome that is part of all cyclists (children): the all-cyclist model's
# ranking, scored on that outcome's later crashes.
ALL_CYCLISTS = "All-cyclist ranking"
log = logging.getLogger(__name__)


def rankings(
    early: pd.Series, car: pd.Series, streets: Streets, roads: pd.DataFrame | None = None
) -> tuple[dict[str, pd.Series], str]:
    """Score per intersection for each ranking, from crashes in the training years.

    Also says which method ``rank_intersections`` used for the model's row.
    """
    ranked = rank_intersections(early, car, streets, roads=roads)
    scores = {
        "Past bike crashes": early.astype(float),
        "Bike + car crashes, added": (early + car).astype(float),
        "Bike x car crashes, blended with street averages": street_blend_score(early, car, streets),
    }
    try:
        scores[EARLIER_MODEL] = fit_history_model(early, car, streets)["sites"].eb
    except Exception as error:  # noqa: BLE001 - too few crashes to fit; the row is left out
        log.warning("%s not fitted, row left out: %s", EARLIER_MODEL, error)
    scores[MODEL] = ranked["score"]
    return scores, ranked["method"]


def holdout(
    crashes: pd.DataFrame,
    sites: pd.Index,
    streets: Streets,
    windows: Sequence[Window] = WINDOWS,
    areas: Mapping[str, pd.Index] | None = None,
    extra: Rankings | None = None,
    min_later: int = MIN_LATER,
    roads: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """One row per window, outcome, area and ranking.

    ``crashes`` has one row per crash already placed at an intersection, with
    columns ``site``, ``year`` and ``group``.  ``areas`` names subsets of
    ``sites`` to score separately.  The ``method`` column shows where the
    street-length model's row fell back to the hand-built blend for want of
    crashes, and ``training crashes`` is the number of the outcome's crashes
    the rankings were built from.  ``extra`` may add rankings from another
    model: it is given the early bike and car counts per intersection.
    ``roads`` has each site's road classes, which the ranking's model uses.

    An outcome that is only some cyclists also gets an "All-cyclist ranking"
    row: the model fitted to every bike crash, scored on that outcome's
    later crashes.  Where the outcome has few crashes of its own this is the
    ranking to use, and the row shows what is given up or gained by it.

    Where an area has fewer than ``min_later`` later crashes of an outcome, the
    row keeps the count and its rank score and found-in-top figures are left
    empty: a score on a handful of crashes is close to those crashes' own ranks.
    """
    areas = {"All intersections": sites, **(areas or {})}

    def count(groups: list[str], first: int, last: int | None) -> pd.Series:
        years = crashes.year.ge(first) if last is None else crashes.year.between(first, last)
        chosen = crashes[crashes.group.isin(groups) & years]
        return chosen.groupby("site").size().reindex(sites, fill_value=0)

    rows = []
    for train_to, test_from, test_to in windows:
        car = count([CAR], 0, train_to)
        everyone = rankings(count(CYCLISTS, 0, train_to), car, streets, roads)
        for outcome, groups in OUTCOMES.items():
            early, later = count(groups, 0, train_to), count(groups, test_from, test_to)
            whole = set(groups) == set(CYCLISTS)
            scores, method = everyone if whole else rankings(early, car, streets, roads)
            scores = dict(scores)
            if extra is not None:
                scores.update(extra(early, car))
            methods = {MODEL: method}
            if not whole:
                scores[ALL_CYCLISTS], methods[ALL_CYCLISTS] = everyone[0][MODEL], everyone[1]
            for area, index in areas.items():
                target = later.reindex(index)
                enough = int(target.sum()) >= min_later
                for name, score in scores.items():
                    score = score.reindex(index)
                    rows.append(
                        {
                            "trained through": train_to,
                            "tested on": f"{test_from}–{test_to or 'latest'}",
                            "outcome": outcome,
                            "area": area,
                            "ranking": name,
                            "method": methods.get(name, name),
                            "training crashes": int(early.sum()),
                            "later crashes": int(target.sum()),
                            "rank score": round(rank_score(score, target), 3)
                            if enough
                            else float("nan"),
                            **{
                                f"found in top {k}": round(top_share(score, target, k), 1)
                                if enough
                                else float("nan")
                                for k in TOPS
                            },
                        }
                    )
    return pd.DataFrame(rows)


def _cell(score: float, count: int, min_later: int) -> str:
    if pd.notna(score):
        return f"{score:.3f}"
    # Enough crashes and still no score: every intersection had one, so nothing to compare.
    return f"too few ({count})" if count < min_later else "no score"


def wide(table: pd.DataFrame, min_later: int = MIN_LATER) -> pd.DataFrame:
    """Rank scores as text, one row per ranking and one column per test period.

    A period with too few later crashes to score shows the count instead, and
    the mean is over the scored periods only.  ``min_later`` is the floor the
    table was made with.
    """
    keys = ["area", "outcome", "ranking"]
    cells = [
        _cell(score, count, min_later)
        for score, count in zip(table["rank score"], table["later crashes"])
    ]
    out = table.assign(cell=cells).pivot_table(
        index=keys, columns="tested on", values="cell", aggfunc="first", sort=False
    )
    mean = table.groupby(keys, sort=False)["rank score"].mean()
    out["mean"] = [f"{m:.3f}" if pd.notna(m) else "none scored" for m in mean.reindex(out.index)]
    return out


def report(table: pd.DataFrame, min_later: int = MIN_LATER) -> str:
    """``wide`` as printed text."""
    return str(wide(table, min_later).to_string())


def notes(table: pd.DataFrame) -> list[str]:
    """What to say under the report where a ranking had too few crashes to be fitted."""
    blend = table[(table.ranking == MODEL) & (table.method != "street-length model")]
    partial = set(table.outcome[table.ranking == ALL_CYCLISTS])
    lines = []
    for _, row in blend.drop_duplicates(["trained through", "outcome"]).iterrows():
        where = f"{row.outcome}, trained through {row['trained through']}"
        if row["training crashes"] >= MIN_CRASHES:
            # Enough crashes, but the fit failed: the blend stands in, with no other advice.
            lines.append(f"the model could not be fitted, so the blend was used: {where}")
            continue
        line = f"too few crashes to fit: {where} ({row['training crashes']} crashes)"
        if row.outcome in partial:
            line += f"; rank this group by the {ALL_CYCLISTS.lower()} instead"
        lines.append(line)
    return lines
