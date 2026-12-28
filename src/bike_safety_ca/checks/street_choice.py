"""Street choice check: is each party drawn on the street the officer wrote?

A report gives a party a compass word, and the crash map has to put them on one of the
streets at the intersection.  Some state records (CCRS) also name the street each party
was on.  This check hides that street, chooses one for the party two ways, and counts how
often each choice is the officer's:

- ``today``: the street whose leg is nearest the word (``movement.snap``);
- ``new``: the street the usual-direction rule picks (``report.street_choice``), with
  every vote from the party's own crash left out of the evidence, else today's.

Scored are the parties with a four-point word and an officer's street that is one of the
intersection's named streets, in crashes placed at an intersection: the map's own crashes
(``map``), and every crash in the tables inside the area, whoever was in it (``all``),
since the rule does not look at who the party is.

The marks, fixed before the first run on real records:

- M1: in every city with at least 200 people scored, more are right with the new choice;
- M2: pooled, and in every city with at least 200 people moved, at least 8 of 10 people
  moved land on the officer's street and at most 1 in 10 is moved off it;
- M3: no city with at least 30 people scored has fewer right with the new choice.

Run it for one or more cities, each with tables that carry the party's street::

    python -m bike_safety_ca.checks.street_choice \\
        --city oakland config/oakland.yaml data/processed/oakland data/processed/oakland/crashes

Figures are counts only; nothing is written unless ``--out`` names a folder for the table.
"""

from __future__ import annotations

import argparse
import json
import logging
from functools import partial
from pathlib import Path
from typing import Any, cast

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry

from bike_safety_ca.config import Config
from bike_safety_ca.config import load as load_config
from bike_safety_ca.crashes import california
from bike_safety_ca.network import area as outlines
from bike_safety_ca.network import junctions as merged_junctions
from bike_safety_ca.network import streets as street_table
from bike_safety_ca.report import crashes as crash_table
from bike_safety_ca.report import movement, street_choice
from bike_safety_ca.report.places import CALIFORNIA
from bike_safety_ca.report.street_choice import HIGHWAY_PATROL, NO_AGENCY
from bike_safety_ca.report.street_match import same_street
from crash_corners import junctions, standard
from crash_corners.io import read_shapes

log = logging.getLogger(__name__)

SQUARE_WITHIN_DEG = 20.0  # an intersection whose streets are all this near the compass
ENOUGH_SCORED, ENOUGH_MOVED, FEW_SCORED = 200, 200, 30
COUNTS = (
    "scored",
    "right_today",
    "right_new",
    "habit_decides",
    "habit_right",
    "moved",
    "moved_onto",
    "moved_off",
    "crashes",
    "crashes_wrong_today",
    "crashes_wrong_new",
)


def scored(
    sites: pd.Series,
    points: gpd.GeoSeries,
    people: pd.DataFrame,
    bearings: movement.Bearings,
    habits: street_choice.Habits,
    agency: dict[str, str] | None = None,
) -> pd.DataFrame:
    """One row for each party scored: the officer's street (``truth``), today's and the new
    choice, whether the habit rule decided, and what the tallies split by.

    ``sites`` is the intersection of each crash by ``crash_id``, ``points`` the
    intersections' points, ``people`` the standard party table with ``street``.
    """
    names = CALIFORNIA.names
    rows = []
    legs_at: dict[int, list[tuple[float, str | None]]] = {}
    mapped_at: dict[int, dict[str, list[str]]] = {}
    held = people[
        people.crash_id.isin(sites.index) & people.heading.map(street_choice.axis).notna()
    ]
    records: list[Any] = list(held.itertuples())
    for party in records:
        site = int(sites[party.crash_id])
        if site not in legs_at:
            # A party travelling one way comes in on the leg the other way.  In the map's own
            # order (``Bearings.legs``), which settles a tie between two streets.
            mapped_at[site] = bearings.names_at(cast(Point, points.loc[site]))
            legs_at[site] = [
                ((b + 180) % 360, name)
                for b, name in sorted(
                    bearings.leg_streets(cast(Point, points.loc[site])).items(),
                    key=lambda leg: leg[0],
                )
            ]
        legs = legs_at[site]
        there = [name for _, name in legs]
        truth = same_street(
            party.street, street_choice.key_of(party.street, names), there, names, mapped_at[site]
        )
        if not truth:
            continue
        street = dict(legs)
        heading = float(party.heading)
        turned, along = movement.snap(heading, [way for way, _ in legs])
        today = street[turned] if along else None
        here = cast(Point, points.loc[site])
        own = partial(habits.habit, x=here.x, y=here.y, without=str(party.crash_id))
        # With ``agency``, a street's habit is the habit of the agency that wrote this report:
        # the votes are keyed by agency and street (``city``), and no other agency's are read.
        wrote = None if agency is None else agency.get(str(party.crash_id), NO_AGENCY)
        habit = own if wrote is None else (lambda name, w=wrote, o=own: o(f"{w}|{name}"))
        doing = None if pd.isna(party.movement) else str(party.movement)
        way, how, on = street_choice.settled(heading, legs, "", habit, doing)
        new = on if way is not None else today
        slant = max(min(b % 90, 90 - b % 90) for b, _ in legs)
        rows.append(
            {
                "crash_id": party.crash_id,
                "kind": "cyclists" if party.kind == standard.BICYCLE else "others",
                "shape": "square" if slant <= SQUARE_WITHIN_DEG else "diagonal",
                "truth": truth,
                "today": today,
                "new": new,
                "decided": how == "habit",
                "agency": wrote or "",
            }
        )
    return pd.DataFrame(
        rows, columns=["crash_id", "kind", "shape", "truth", "today", "new", "decided", "agency"]
    )


def tally(rows: pd.DataFrame) -> dict[str, int]:
    """The counts of ``COUNTS`` for a set of scored parties.  A party is on a wrong street
    when it is put on a named street other than the officer's."""
    today, new = rows.today.fillna(""), rows.new.fillna("")
    moved = today.ne(new)
    wrong_today = today.ne("") & today.ne(rows.truth)
    wrong_new = new.ne("") & new.ne(rows.truth)
    return {
        "scored": len(rows),
        "right_today": int(today.eq(rows.truth).sum()),
        "right_new": int(new.eq(rows.truth).sum()),
        "habit_decides": int(rows.decided.sum()),
        "habit_right": int((rows.decided & new.eq(rows.truth)).sum()),
        "moved": int(moved.sum()),
        "moved_onto": int((moved & new.eq(rows.truth)).sum()),
        "moved_off": int((moved & today.eq(rows.truth)).sum()),
        "crashes": int(rows.crash_id.nunique()),
        "crashes_wrong_today": int(rows.crash_id[wrong_today].nunique()),
        "crashes_wrong_new": int(rows.crash_id[wrong_new].nunique()),
    }


def table(rows: pd.DataFrame) -> pd.DataFrame:
    """``tally`` for everyone, cyclists and others, each for every intersection and for the
    square and the diagonal ones."""
    out = {}
    for kind in ("everyone", "cyclists", "others"):
        of_kind = rows if kind == "everyone" else rows[rows.kind.eq(kind)]
        for shape in ("every intersection", "square", "diagonal"):
            part = of_kind if shape == "every intersection" else of_kind[of_kind["shape"].eq(shape)]
            out[(kind, shape)] = tally(part)
    return pd.DataFrame(out).T[list(COUNTS)]


def mid_block(
    crashes: gpd.GeoDataFrame, people: pd.DataFrame, bearings: movement.Bearings
) -> dict[str, int]:
    """Away from intersections: of the parties with a four-point word in ``crashes`` whose
    own street is one of the streets near the point, how many are drawn along it today
    and with the new choice."""
    names = CALIFORNIA.names
    by_crash = dict(
        iter(people[people.heading.map(street_choice.axis).notna()].groupby("crash_id"))
    )
    found = {"parties": 0, "street_not_near": 0, "along_today": 0, "along_new": 0}
    rows: list[Any] = list(crashes.itertuples())
    for crash in rows:
        parties = by_crash.get(crash.crash_id)
        if parties is None:
            continue
        ways = bearings.near_streets(crash.geometry)
        own = same_street(
            crash.street,
            street_choice.key_of(crash.street, names),
            [name for _, name in ways],
            names,
            bearings.names_at(crash.geometry),
        )
        if not own:
            found["street_not_near"] += len(parties)
            continue
        for heading in parties.heading.astype(float):
            apart = [street_choice.off(way, heading) for way, _ in ways]
            k = min(range(len(ways)), key=apart.__getitem__)
            today = ways[k][1] if apart[k] <= movement.SNAP_WITHIN_DEG else None
            new = own if street_choice.mid_block(heading, ways, [own]) is not None else today
            found["parties"] += 1
            found["along_today"] += today == own
            found["along_new"] += new == own
    return found


def city(
    config: Config, processed: Path, crash_folder: Path, by_agency: bool = False
) -> dict[str, Any]:
    """The check for one city: the scored parties of the map's crashes and of every crash
    in the tables, the mid-block counts, and what the evidence was."""
    chosen = outlines.chosen(config, processed / "boundaries", None)
    assert chosen["area"] is not None
    outline: BaseGeometry = read_shapes(chosen["area"]).to_crs(config.crs).union_all()
    # A pooled area's map shows only the city and a margin around it (``map_margin_m``), as
    # ``report map`` cuts it: the check is of that part.  The votes still come from the
    # whole table.
    shows: BaseGeometry | None = None
    if config.map_margin_m is not None and chosen["city_limit"] is not None:
        limit = read_shapes(chosen["city_limit"]).to_crs(config.crs).union_all()
        shows = limit.buffer(config.map_margin_m)
    ways = gpd.read_parquet(street_table.path(processed / "network", config.crs))
    names = CALIFORNIA.names
    crashes, people = standard.read(crash_folder, config.crs)
    if "street" not in people:
        raise SystemExit(
            f"{crash_folder} has no street for any party: merge the crash tables again, or "
            "add it with the crash step's streets command"
        )
    evidence = street_choice.votes(crashes, people, names)
    agency: dict[str, str] | None = None
    if by_agency:
        agency = street_choice.reporting(crash_folder, config.crs)
        evidence = street_choice.by_agency(evidence, agency)
    habits = street_choice.Habits(evidence)
    bearings = movement.Bearings(ways, names)
    # The map's crashes, read as the report step reads them.
    nearby = crash_table.load(crash_folder, config, outline.buffer(merged_junctions.EDGE_REACH_M))
    sites, at_site = junctions.build_junctions(ways, outline, names=names)
    at_edge = merged_junctions.assign_in_area(
        crash_table.cyclists(nearby), sites.geometry, at_site, ways, outline
    ).index
    inside = nearby.geometry.within(outline)
    shown = nearby[inside | nearby.merged_id.isin(at_edge)].assign(at_edge=~inside)
    merged_parties = pd.read_parquet(crash_folder / "parties_merged.parquet")
    points, map_people = california.map_tables(shown, merged_parties)
    on_map = crash_table.cyclists(points)
    if shows is not None:
        on_map = on_map[on_map.geometry.within(shows)]
    placed = junctions.assign_crashes(on_map, sites.geometry, at_site, names=names).site
    of_map = scored(placed.astype("int64"), sites.geometry, map_people, bearings, habits, agency)
    # Every crash in the tables inside the area, once, whoever was in it.
    whole = crashes[crashes.geometry.within(outline)]
    if shows is not None:
        whole = whole[whole.geometry.within(shows)]
    if "duplicate_of" in whole:
        whole = whole[whole.duplicate_of.isna()]
    everywhere = junctions.assign_crashes(whole, sites.geometry, at_site, names=names).site
    of_all = scored(everywhere.astype("int64"), sites.geometry, people, bearings, habits, agency)
    map_ids = set(on_map.crash_id)
    with_street = people.crash_id.isin(map_ids) & people.street.notna()
    return {
        "map": of_map,
        "all": of_all,
        "mid_block": mid_block(on_map[~on_map.crash_id.isin(placed.index)], map_people, bearings),
        "evidence": {
            "people_scored_with_no_agency": int(of_all.agency.eq(NO_AGENCY).sum()),
            "by_agency": {
                which: {
                    "Highway Patrol": tally(rows[rows.agency.eq(HIGHWAY_PATROL)]),
                    "police and sheriffs": tally(rows[~rows.agency.eq(HIGHWAY_PATROL)]),
                }
                for which, rows in (("map", of_map), ("all", of_all))
            }
            if by_agency
            else {},
            "judged_inside": "the city and its map margin" if shows is not None else "the area",
            "crashes_in_tables": len(crashes),
            "votes": len(evidence),
            "streets_with_votes": int(evidence.street.nunique()),
            "map_crashes": len(on_map),
            "map_crashes_at_intersections": len(placed),
            "map_parties": int(people.crash_id.isin(map_ids).sum()),
            "map_parties_with_a_street": int(with_street.sum()),
        },
    }


def marks(by_city: dict[str, pd.DataFrame]) -> dict[str, dict[str, Any]]:
    """Each mark, passed or not, with the cities it was judged on.  ``by_city`` is each
    city's scored parties (``scored``)."""
    counts = {name: tally(rows) for name, rows in by_city.items()}
    pooled = tally(pd.concat(list(by_city.values())))
    m1 = {n: c for n, c in counts.items() if c["scored"] >= ENOUGH_SCORED}
    m2 = {n: c for n, c in counts.items() if c["moved"] >= ENOUGH_MOVED} | {"pooled": pooled}
    m3 = {n: c for n, c in counts.items() if c["scored"] >= FEW_SCORED}

    def lands(c: dict[str, int]) -> bool:
        return c["moved"] == 0 or (
            c["moved_onto"] >= 0.8 * c["moved"] and c["moved_off"] <= 0.1 * c["moved"]
        )

    return {
        "M1": {
            "pass": all(c["right_new"] > c["right_today"] for c in m1.values()),
            "cities": sorted(m1),
            "fails": sorted(n for n, c in m1.items() if c["right_new"] <= c["right_today"]),
        },
        "M2": {
            "pass": all(lands(c) for c in m2.values()),
            "cities": sorted(m2),
            "fails": sorted(n for n, c in m2.items() if not lands(c)),
        },
        "M3": {
            "pass": all(c["right_new"] >= c["right_today"] for c in m3.values()),
            "cities": sorted(m3),
            "fails": sorted(n for n, c in m3.items() if c["right_new"] < c["right_today"]),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--city",
        nargs=4,
        action="append",
        required=True,
        metavar=("NAME", "CONFIG", "PROCESSED", "CRASHES"),
        help="a city: its name, settings, processed folder and crash tables (repeat)",
    )
    parser.add_argument(
        "--widen",
        nargs="*",
        default=[],
        help="cities judged on every crash in the tables, not on the map's alone",
    )
    parser.add_argument("--out", type=Path, help="a folder for the tables (CSV and JSON)")
    parser.add_argument(
        "--by-agency",
        action="store_true",
        help="learn each street's usual direction per reporting agency, and use an agency's "
        "habit only for its own reports",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    pd.set_option("display.width", 250)
    found = {}
    for name, config, processed, crash_folder in args.city:
        found[name] = city(
            load_config(Path(config)), Path(processed), Path(crash_folder), args.by_agency
        )
    judged = {
        name: result["all" if name in args.widen else "map"] for name, result in found.items()
    }
    tables = {}
    for name, result in found.items():
        for which in ("map", "all"):
            tables[f"{name} ({which})"] = table(result[which])
            print(f"\n== {name}: {which} crashes\n{tables[f'{name} ({which})'].to_string()}")
        print(f"mid-block: {result['mid_block']}\nevidence: {result['evidence']}")
    pooled = pd.concat(list(judged.values()))
    tables["pooled (as judged)"] = table(pooled)
    print(f"\n== pooled, each city as judged\n{tables['pooled (as judged)'].to_string()}")
    verdict = marks(judged)
    for mark, result in verdict.items():
        print(f"{mark}: {'pass' if result['pass'] else 'FAIL'} {result}")
    if args.out is not None:
        args.out.mkdir(parents=True, exist_ok=True)
        pd.concat(tables, names=["set", "who", "intersections"]).to_csv(
            args.out / "street_choice.csv"
        )
        record = {
            "marks": verdict,
            "judged_on": {n: "all" if n in args.widen else "map" for n in found},
            "mid_block": {n: r["mid_block"] for n, r in found.items()},
            "evidence": {n: r["evidence"] for n, r in found.items()},
        }
        (args.out / "street_choice.json").write_text(json.dumps(record, indent=1))


if __name__ == "__main__":
    main()
