"""Do corners with unusually many bike crashes go on having more than corners like them?

The ranking's model gives each corner a background: the bike crashes its streets'
record and its car crashes point to, before its own count is used.  A corner with two
or more bike crashes on record and a high chance of being above that background is
listed as having unusually many (``crash_history.unusual``).  This check fits the model
on crashes up to a cut-off year, picks those corners, and compares the bike crashes
recorded at them afterwards with what the background and the model would each give.
Both are scaled so that the whole area's later total is matched, which takes out any
change in the level of crashes.

All figures are sums over groups of corners, not individual records.

``python -m bike_safety_ca.checks.unusual --synthetic`` runs the check on the made-up
city and needs no data.
"""

from __future__ import annotations

import argparse
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from typing import Any

import pandas as pd

from bike_safety_ca import CAR, CYCLISTS
from bike_safety_ca.checks.holdout import WINDOWS, Window, placed
from bike_safety_ca.config import Config
from bike_safety_ca.config import load as load_config
from bike_safety_ca.io import read_shapes
from bike_safety_ca.model import crash_history
from bike_safety_ca.network.area import chosen as chosen_outlines
from bike_safety_ca.network.streets import path as street_path

UNUSUAL = "unusually many"
ONE = "one on record, likely above"
OTHER = "two or more, not unusual"
COLUMNS = [
    "trained through",
    "corners",
    "group",
    "group corners",
    "recorded before",
    "recorded later",
    "later from background",
    "later from model",
]


def groups(sites: pd.DataFrame) -> dict[str, pd.Series]:
    """The corners compared, from ``fit_street_model``'s table: the unusual ones, the
    corners the rule leaves out for having one crash on record, and the other corners
    with two or more."""
    chance = crash_history.chance_above(sites)
    unusual = crash_history.unusual(sites.observed, chance)
    return {
        UNUSUAL: unusual,
        ONE: chance.ge(crash_history.UNUSUAL_CHANCE) & sites.observed.eq(1),
        OTHER: sites.observed.ge(crash_history.UNUSUAL_CRASHES) & ~unusual,
    }


def follow_up(
    crashes: pd.DataFrame,
    sites: Collection[Any],
    streets: Mapping[Any, Collection[str]],
    windows: Sequence[Window] = WINDOWS,
    roads: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """For each window and group of corners: crashes recorded later against two figures.

    ``crashes`` has the columns ``site``, ``year`` and ``group``, as in ``holdout``.
    ``later from background`` is the group's share of the background times the area's
    later bike crashes, and ``later from model`` the same with the model's estimates
    (the background blended with each corner's own count).  A window with too few
    crashes to fit the model, or with no later crash, gives no rows.
    """
    index = pd.Index(sites)

    def count(kinds: list[str], first: int, last: int | None) -> pd.Series:
        years = crashes.year.ge(first) if last is None else crashes.year.between(first, last)
        chosen = crashes[crashes.group.isin(kinds) & years]
        return chosen.groupby("site").size().reindex(index, fill_value=0)

    rows = []
    for train_to, test_from, test_to in windows:
        early, car = count(CYCLISTS, 0, train_to), count([CAR], 0, train_to)
        later = count(CYCLISTS, test_from, test_to)
        fit = crash_history.rank_intersections(early, car, streets, roads=roads)["fit"]
        if fit is None or later.sum() == 0:
            continue
        table = fit["sites"]
        for name, chosen in groups(table).items():
            rows.append(
                {
                    "trained through": train_to,
                    "corners": len(table),
                    "group": name,
                    "group corners": int(chosen.sum()),
                    "recorded before": int(table.observed[chosen].sum()),
                    "recorded later": int(later[chosen].sum()),
                    "later from background": float(
                        table.predicted[chosen].sum() * later.sum() / table.predicted.sum()
                    ),
                    "later from model": float(
                        table.eb[chosen].sum() * later.sum() / table.eb.sum()
                    ),
                }
            )
    return pd.DataFrame(rows, columns=COLUMNS)


def city_follow_up(config: Config, crash_folder: Path, ways: Path, area: Path) -> pd.DataFrame:
    """Run the check on real crash tables, as ``holdout.city_holdout`` does."""
    outline = read_shapes(area).to_crs(config.crs).union_all()
    sites, streets, hits = placed(config, crash_folder, ways, outline)
    windows = config.holdout_windows or WINDOWS
    return follow_up(hits, sites.index, streets.to_dict(), windows, sites[["major", "minor"]])


def report(table: pd.DataFrame) -> str:
    """The groups summed over the windows, with later crashes as a multiple of each figure."""
    if table.empty:
        return "No window had enough crashes to fit the model."
    figures = ["group corners", "recorded later", "later from background", "later from model"]
    total = table.groupby("group", sort=False)[figures].sum()
    total["times background"] = total["recorded later"] / total["later from background"]
    total["times model"] = total["recorded later"] / total["later from model"]
    return total.round(2).to_string()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthetic", action="store_true", help="use the made-up city")
    parser.add_argument("--config", type=Path, help="city settings (YAML)")
    parser.add_argument("--crashes", type=Path, default=Path("data/processed/crashes"))
    parser.add_argument(
        "--processed",
        type=Path,
        default=Path("data/processed"),
        help="folder holding the built boundaries and network folders",
    )
    parser.add_argument("--area", type=Path, help="your own outline of the area")
    parser.add_argument("--out", type=Path, help="also write the full table to this CSV file")
    args = parser.parse_args()
    if args.synthetic:
        from bike_safety_ca.synthetic import make_city

        city = make_city()
        table = follow_up(city.crashes, city.sites.index, city.streets)
        print("Later bike crashes at corners with unusually many (synthetic city)")
    else:
        if not args.config:
            parser.error("give --synthetic or --config")
        config = load_config(args.config)
        outlines = chosen_outlines(config, args.processed / "boundaries", args.area)
        assert outlines["area"] is not None
        ways = street_path(args.processed / "network", config.crs)
        table = city_follow_up(config, args.crashes, ways, outlines["area"])
        print(f"Later bike crashes at corners with unusually many ({config.city})")
    print(report(table))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(args.out, index=False)
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
