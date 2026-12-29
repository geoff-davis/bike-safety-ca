"""Rank a built city's intersections: ``python -m bike_safety_ca.model --config ...``.

Reads the street table and outlines (``python -m bike_safety_ca.network``) and
the crash tables (``python -m bike_safety_ca.crashes``), ranks every
intersection from all years of crashes, and writes
``intersection_ranking.csv`` and ``intersection_ranking.geojson``.  The files
give crash counts for single corners, so they go to ``output/``, which is
git-ignored.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from bike_safety_ca import config as settings
from bike_safety_ca.download import census
from bike_safety_ca.model import nearby, ranking
from crash_corners import crash_history


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="city settings (YAML)")
    parser.add_argument("--crashes", type=Path, default=Path("data/processed/crashes"))
    parser.add_argument("--processed", type=Path, default=Path("data/processed"))
    parser.add_argument("--area", type=Path, help="your own outline of the area")
    parser.add_argument(
        "--boundaries",
        type=Path,
        default=Path("data/raw/boundaries"),
        help="the Census place outlines, to name the city across the line at a boundary corner",
    )
    parser.add_argument(
        "--no-neighbours",
        action="store_true",
        help="rank without the place outlines: no city across the line is named",
    )
    parser.add_argument("--out", type=Path, default=Path("output/ranking"))
    parser.add_argument(
        "--children",
        action="store_true",
        help=f"rank from child bike crashes only; refused under {crash_history.MIN_CRASHES} of them",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="with --children or --walking: rank even with too few crashes",
    )
    parser.add_argument(
        "--walking",
        action="store_true",
        help="rank by pedestrian crashes, in a city whose settings have walking: true",
    )
    parser.add_argument(
        "--nearby",
        type=Path,
        help=f"with --walking: the table python -m bike_safety_ca.model.nearby made "
        f"(default: {nearby.FILE} in the --processed folder)",
    )
    parser.add_argument("--top", type=int, metavar="N", help="write only the N highest-ranked")
    args = parser.parse_args()
    if args.top is not None and args.top < 1:
        parser.error("--top must be 1 or more")
    if args.nearby and not args.walking:
        parser.error("--nearby goes with --walking")
    config = settings.load(args.config)
    places = args.boundaries / f"{census.names()['places']}.zip"
    try:
        found = ranking.inputs(config, args.crashes, args.processed, args.area)
        assert found["ways"] is not None and found["area"] is not None
        named = places.exists() and not args.no_neighbours
        if not places.exists():
            # A note here was missed on 2026-12-21, and 22 cities lost the names.
            missing = f"no {places}: corners on the city line would have no neighbour's name"
            if found["city_limit"] is not None and not args.no_neighbours:
                raise SystemExit(
                    f"error: {missing}. Give their folder with --boundaries, or pass"
                    " --no-neighbours to go without."
                )
            print(f"note: {missing}")
        elif not named:
            print("note: --no-neighbours: corners on the city line get no neighbour's name")
        table, summary = ranking.rank(
            config,
            args.crashes,
            found["ways"],
            found["area"],
            found["city_limit"],
            args.children,
            args.force,
            places if named else None,
            args.walking,
            (args.nearby or args.processed / nearby.FILE) if args.walking else None,
        )
    except ranking.RankingError as error:
        raise SystemExit(f"error: {error}") from None
    print(f"Intersection ranking ({config.city}, {summary['outcome']})")
    print(ranking.describe(summary))
    for path in ranking.write(table, args.out, args.children, args.top, args.walking).values():
        print(f"wrote {path}")
    print("These files give crash counts for single corners: read them before passing them on.")


if __name__ == "__main__":
    main()
