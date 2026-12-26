"""Hold-out check: how well do rankings built on early crashes find later ones?

Each ranking uses only crashes up to a cut-off year and is scored on the bike
crashes after it.  All figures are counts per ranking, not individual records.  The
check itself is ``crash_corners.holdout``; this module runs it on a city's tables.

``python -m bike_safety_ca.checks.holdout --synthetic`` runs the check on the
made-up city and needs no data.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry.base import BaseGeometry

from bike_safety_ca.config import Config
from bike_safety_ca.config import load as load_config
from bike_safety_ca.network.area import chosen as chosen_outlines
from bike_safety_ca.network.streets import path as street_path
from crash_corners import CAR, CYCLISTS, age_label
from crash_corners.holdout import holdout, notes, report
from crash_corners.io import read_shapes


def placed(
    config: Config,
    crash_folder: Path,
    ways: Path,
    outline: BaseGeometry,
    check_names: bool = True,
    max_cluster_m: float | None = None,
    walking: bool = False,
) -> tuple[gpd.GeoDataFrame, pd.Series, pd.DataFrame]:
    """Intersections inside ``outline``, their street names, and the crashes placed at them.

    The two options are passed to ``assign_in_area`` and ``build_junctions``.
    A crash recorded just outside the outline counts at an intersection
    inside it.  With ``walking`` the child, adult and unknown-age groups are pedestrian
    crashes (``groups.group_crashes``).
    """
    from bike_safety_ca.crashes import groups
    from bike_safety_ca.network import junctions
    from bike_safety_ca.network import streets as street_table

    lines = gpd.read_parquet(ways, columns=street_table.COLUMNS)
    sites, streets = junctions.build_junctions(lines, outline, max_cluster_m)
    # Out to the edge reach: a crash at a corner on the outline can be
    # recorded a few metres outside it (see ``assign_in_area``).
    reach = outline.buffer(junctions.EDGE_REACH_M)
    crashes = groups.load(crash_folder, config.crs, config.child_max_age, reach, walking)
    crashes = crashes[crashes.group.isin([*CYCLISTS, CAR]) & crashes.year.ge(config.first_year)]
    hits = junctions.assign_in_area(
        crashes, sites.geometry, streets, lines, outline, check_names, max_cluster_m
    )
    return sites, streets, hits


def city_holdout(
    config: Config, crash_folder: Path, ways: Path, area: Path, city_limit: Path | None = None
) -> pd.DataFrame:
    """Run the check on real crash tables.

    ``ways`` is a GeoParquet of OpenStreetMap streets in the config's
    coordinate system, as written by
    ``python -m bike_safety_ca.network``, ``area`` a polygon file of the
    area the crash tables cover, and ``city_limit`` an optional polygon whose
    intersections are also scored on their own, under the city's name.
    """
    outline = read_shapes(area).to_crs(config.crs).union_all()
    sites, streets, hits = placed(config, crash_folder, ways, outline)
    areas = {}
    if city_limit is not None:
        limit = read_shapes(city_limit).to_crs(config.crs).union_all()
        areas[config.city] = sites.index[sites.geometry.within(limit)]
    return holdout(
        hits,
        sites.index,
        streets.to_dict(),
        config.holdout_windows,
        areas,
        roads=sites[["major", "minor"]],
    )


KEYS = ["trained through", "outcome", "area", "ranking"]


def compare(table: pd.DataFrame, expected: pd.DataFrame) -> str:
    """Empty if ``table`` has the same rows and figures as ``expected``, else what differs."""
    for name, frame in (("the new table", table), ("the saved table", expected)):
        repeats = int(frame.duplicated(KEYS).sum())
        if repeats:
            return f"{name} has {repeats} repeated rows"
    both = table.merge(expected, on=KEYS, how="outer", suffixes=("", " expected"), indicator=True)
    unmatched = int(both["_merge"].ne("both").sum())
    if unmatched:
        return f"{unmatched} rows are in only one of the two tables"
    figures = [
        c
        for c in expected.columns
        if c not in KEYS and c in table and expected[c].dtype.kind in "if"
    ]
    problems = [f"{c} is missing" for c in expected.columns if c not in table]
    for column in expected.columns:
        if column in KEYS or column in figures or column not in table:
            continue
        differs = int((both[column].astype(str) != both[f"{column} expected"].astype(str)).sum())
        if differs:
            problems.append(f"{column} differs in {differs} rows")
    for column in figures:
        got, want = both[column], both[f"{column} expected"]
        missing = int((got.isna() != want.isna()).sum())
        if missing:
            problems.append(f"{column} is missing in one table for {missing} rows")
        gap = (got - want).abs().max()
        if pd.notna(gap) and gap > 1e-9:
            problems.append(f"{column} differs by up to {float(gap):g}")
    return ", ".join(problems)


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
    parser.add_argument("--ways", type=Path, help="street table (default: the one in --processed)")
    parser.add_argument("--area", type=Path, help="your own outline of the area")
    parser.add_argument("--city-limit", type=Path, help="your own outline scored on its own")
    parser.add_argument("--expect", type=Path, help="a saved table the result must match")
    parser.add_argument("--out", type=Path, help="also write the full table to this CSV file")
    args = parser.parse_args()
    if args.synthetic:
        from bike_safety_ca.synthetic import make_city

        city = make_city()
        table = holdout(
            city.crashes,
            city.sites.index,
            city.streets,
            areas={"City": city.sites.index[city.sites.in_city]},
        )
        print("Rank score on later bike crashes (synthetic city)")
    else:
        if not args.config:
            parser.error("give --synthetic or --config")
        config = load_config(args.config)
        outlines = chosen_outlines(config, args.processed / "boundaries", args.area)
        ways = args.ways or street_path(args.processed / "network", config.crs)
        outline, limit = outlines["area"], args.city_limit or outlines["city_limit"]
        assert outline is not None
        table = city_holdout(config, args.crashes, ways, outline, limit)
        table["outcome"] = [age_label(name, config.child_max_age) for name in table.outcome]
        print(f"Rank score on later bike crashes ({config.city})")
    print(report(table))
    for line in notes(table):
        print(line)
    if args.expect:
        differences = compare(table, pd.read_csv(args.expect))
        print(f"\ncompared with {args.expect}: " + (differences or "every figure matches"))
        if differences:
            raise SystemExit(1)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        table.to_csv(args.out, index=False)
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
