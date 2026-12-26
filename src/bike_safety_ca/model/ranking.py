"""The intersection ranking for a built city, written as a CSV and a GeoJSON file.

``rank`` reads the crash and street tables the other commands build, places
each crash at an intersection as the hold-out check does, and ranks every
intersection from all years of crashes with ``rank_intersections``.  The files
give crash counts for single corners: read "Crash records" in ``docs/guide.md``
before passing them on.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd

from bike_safety_ca.checks.holdout import placed
from bike_safety_ca.config import Config
from bike_safety_ca.model import nearby as nearby_table
from bike_safety_ca.network import junctions
from bike_safety_ca.network.area import chosen as chosen_outlines
from bike_safety_ca.network.area import incorporated
from bike_safety_ca.network.streets import path as street_path
from crash_corners import CAR, CHILD, CYCLISTS, age_label, crash_history
from crash_corners.io import CRS_WGS84, crs_tag, read_shapes

STEM = "intersection_ranking"
# A corner this close to the city limit is on the city line.  A boundary street's
# corners fall either side of the Census's simplified limit by chance (El Camino Real
# between Los Altos and Mountain View runs 8 to 32 m inside Los Altos's), so such a
# corner counts for the city whichever side it falls.  The neighbour's own ranking
# lists it only if its area reaches across the line.
LINE_M = 30.0
COLUMNS = [
    "rank",
    "intersection",
    "streets",
    "street_keys",
    "major",
    "minor",
    "in_city",
    "on_city_line",
    "shared_with",
    "score",
    "expected_bike_crashes",
    "background_bike_crashes",
    "chance_above_background",
    "observed_bike_crashes",
    "car_crashes",
    "unusual",
    "unusual_very_likely",
    "method",
    "spread_power",
    "fallback_reason",
    "first_year",
    "last_year",
    "longitude",
    "latitude",
]

# What a walking ranking's file calls the columns counted in pedestrian crashes.
WALKING_COLUMNS = {name: name.replace("bike", "pedestrian") for name in COLUMNS if "bike" in name}


class RankingError(ValueError):
    """A ranking that cannot be made as asked; the message says what to do."""


def inputs(
    config: Config, crash_folder: Path, processed: Path, area: Path | None = None
) -> dict[str, Path | None]:
    """The files the ranking reads, checked to be there.

    ``processed`` holds the ``boundaries`` and ``network`` folders written by
    ``python -m bike_safety_ca.network``.  The outlines are chosen as the other
    commands choose them: ``area`` if given, else the config's, else the built
    ones.
    """
    outlines = chosen_outlines(config, processed / "boundaries", area)
    network = "python -m bike_safety_ca.network --config <file>"
    crashes = "python -m bike_safety_ca.crashes --config <file>"
    needed = {
        "area outline": (outlines["area"], network),
        "street table": (street_path(processed / "network", config.crs), network),
        "crash table": (crash_folder / f"crashes_merged_{crs_tag(config.crs)}.parquet", crashes),
        "party table": (crash_folder / "parties_merged.parquet", crashes),
    }
    missing = [
        f"{name} not found: {path} (made by `{command}`)"
        for name, (path, command) in needed.items()
        if path is None or not path.exists()
    ]
    limit = outlines["city_limit"]
    if limit is not None and not limit.exists():
        missing.append(f"city limit not found: {limit} (made by `{network}`)")
    if missing:
        raise RankingError("; ".join(missing))
    return {
        "area": outlines["area"],
        "city_limit": limit,
        "ways": needed["street table"][0],
        "crashes": crash_folder,
    }


def neighbours(sites: gpd.GeoDataFrame, places: Path, city: str) -> pd.Series:
    """For each corner, the other cities within ``LINE_M`` of it, as "A; B"; absent if none."""
    assert sites.crs is not None
    cities = incorporated(gpd.read_file(places)).to_crs(sites.crs)
    other = ~cities.NAME.str.upper().eq(city.upper())
    reach = gpd.GeoDataFrame(geometry=sites.geometry.buffer(LINE_M), crs=sites.crs)
    near = gpd.sjoin(reach, cities.loc[other, ["NAME", "geometry"]], predicate="intersects")
    return near.groupby(level=0).NAME.agg(lambda names: "; ".join(sorted(set(names))))


def rank(
    config: Config,
    crash_folder: Path,
    ways: Path,
    area: Path,
    city_limit: Path | None = None,
    children: bool = False,
    force: bool = False,
    places: Path | None = None,
    walking: bool = False,
    nearby: Path | None = None,
) -> tuple[gpd.GeoDataFrame, dict[str, Any]]:
    """Every intersection in ``area``, best rank first, and how the ranking was made.

    The table has ``COLUMNS`` and point geometry in longitude and latitude.
    ``streets`` is the intersection's mapped street names (the first three) and
    ``street_keys`` every street that meets there, as ``junctions.road_key``
    names it.
    ``score`` is what the rank follows.  ``expected_bike_crashes`` is the
    model's estimate of the recorded crashes over the years of crashes used
    (``first_year`` to ``last_year``, the same in every row), not a rate per
    year or a forecast.  It is empty when the hand-built blend was used, whose
    score only orders intersections.
    ``background_bike_crashes`` is the model's figure before the corner's own bike
    crashes are used: what its streets' bike record and its car crashes give, over the
    same years.  ``chance_above_background`` is the chance that the corner's own rate is
    above that (``crash_history.chance_above``).  Both are empty for the blend.
    ``in_city`` is empty without a city limit.  ``on_city_line`` marks a corner within
    ``LINE_M`` of the limit, inside or out, and ``shared_with`` names the other cities
    within ``LINE_M`` of it, from the Census ``places`` outlines (empty without them).

    With ``children`` the ranking is built from child bike crashes only.
    Under ``crash_history.MIN_CRASHES`` of them (the number below which
    ``rank_intersections`` does not fit the model) that is refused, since the all-cyclist
    ranking finds later child crashes better there; ``force`` builds it anyway.

    With ``walking`` it is built from pedestrian crashes, and ``nearby``, the table of
    shops and bus stops ``model.nearby`` makes, is part of the model (docs/walking_model.md).
    The columns keep their names here, "bike" standing for the crashes ranked; ``write``
    names them for pedestrians.  Under the same floor it is refused, as for children.

    The second value holds ``method``, ``reason`` (why the blend was used, else
    ``None``), ``outcome`` and the ``bike_crashes`` and ``car_crashes`` counted
    at the ``intersections``.
    """
    if walking and not config.walking:
        raise RankingError(f"{config.city} has no walking ranking: its settings lack walking: true")
    if walking and children:
        raise RankingError("a walking ranking of children alone has not been tested")
    if walking != (nearby is not None):
        raise RankingError("a walking ranking needs the table of what is nearby, and only it does")
    outline = read_shapes(area).to_crs(config.crs).union_all()
    sites, streets, hits = placed(config, crash_folder, ways, outline, walking=walking)
    groups = [CHILD] if children else CYCLISTS
    outcome = (
        "pedestrians of any age"
        if walking
        else age_label("cyclists 18 or under" if children else "all cyclists", config.child_max_age)
    )
    bike = junctions.count_at(hits[hits.group.isin(groups)], sites.index)
    car = junctions.count_at(hits[hits.group.eq(CAR)], sites.index)
    total = int(bike.sum())
    floor = crash_history.MIN_CRASHES  # the model's own floor, not a second number
    if children and total < floor and not force:
        raise RankingError(
            f"{total} crashes of {outcome} at intersections, fewer than {floor}: too few "
            "for a ranking of their own. Use the all-cyclist ranking (leave out --children), "
            "fit on a wider area, or pass --force to build it anyway."
        )
    if walking and total < floor and not force:
        raise RankingError(
            f"{total} pedestrian crashes at intersections, fewer than {floor}: too few for a "
            "walking ranking. Pass --force to build it anyway."
        )
    more = None
    if nearby is not None:
        try:
            more = nearby_table.read(nearby, sites.geometry)
        except nearby_table.NearbyError as error:
            raise RankingError(str(error)) from None
    ranked = crash_history.rank_intersections(
        bike,
        car,
        streets.to_dict(),
        roads=sites[["major", "minor"]],
        more=more,
    )
    reason = ranked["reason"]
    if walking and reason:  # the model says "bike crashes" of whatever it was given
        reason = reason.replace("bike crash", "pedestrian crash")
    # Every placed crash dates the period, so a child ranking has the same years as the other.
    used = hits.year
    fit = ranked["fit"]
    points = sites.geometry.to_crs(CRS_WGS84)
    inside: pd.Series = pd.Series(pd.NA, index=sites.index, dtype="boolean")
    on_line: pd.Series = pd.Series(pd.NA, index=sites.index, dtype="boolean")
    shared: pd.Series = pd.Series("", index=sites.index, dtype="string")
    if city_limit is not None:
        limit = read_shapes(city_limit).to_crs(config.crs).union_all()
        inside = sites.geometry.within(limit).astype("boolean")
        on_line = (sites.geometry.distance(limit.boundary) <= LINE_M).astype("boolean")
        if places is not None:
            near = neighbours(sites[on_line.to_numpy(dtype=bool)], places, config.city)
            shared = near.reindex(sites.index).fillna("").astype("string")
    table = pd.DataFrame(
        {
            "intersection": sites.index,
            # Processed before one_name_each, a corner can still name a street twice.
            "streets": sites.name.map(junctions.one_name_each),
            "street_keys": streets.map(lambda keys: "; ".join(sorted(keys))),
            "major": sites.major,
            "minor": sites.minor,
            "in_city": inside,
            "on_city_line": on_line,
            "shared_with": shared,
            "score": ranked["score"],
            "expected_bike_crashes": fit["sites"].eb if fit is not None else float("nan"),
            "background_bike_crashes": (
                fit["sites"].predicted if fit is not None else float("nan")
            ),
            "chance_above_background": (
                crash_history.chance_above(fit["sites"]) if fit is not None else float("nan")
            ),
            "observed_bike_crashes": bike,
            "car_crashes": car,
            "method": ranked["method"],
            "spread_power": fit["spread_power"] if fit is not None else float("nan"),
            "fallback_reason": reason or "",
            "first_year": int(used.min()) if len(used) else pd.NA,
            "last_year": int(used.max()) if len(used) else pd.NA,
            "longitude": points.x.round(6),
            "latitude": points.y.round(6),
        },
        index=sites.index,
    )
    # Sort first, round after: rounding must not reorder close scores.
    table = table.sort_values("score", ascending=False, kind="stable")
    table = table.round(
        {
            "score": 4,
            "expected_bike_crashes": 4,
            "background_bike_crashes": 4,
            "chance_above_background": 4,
        }
    )
    table.insert(0, "rank", range(1, len(table) + 1))
    table["unusual"], table["unusual_very_likely"] = flags(table)
    summary = {
        "method": ranked["method"],
        "reason": reason,
        "outcome": outcome,
        "crashes": "pedestrian" if walking else "bike",
        "bike_crashes": total,
        "car_crashes": int(car.sum()),
        "intersections": len(table),
    }
    ranking = gpd.GeoDataFrame(
        table[COLUMNS].reset_index(drop=True),
        geometry=list(points.reindex(table.index)),
        crs=CRS_WGS84,
    )
    return ranking, summary


def flags(table: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Whether each corner is one the city page and crash map list as having unusually
    many crashes, and whether it is very likely above its background.

    ``crash_history.unusual``'s rule, read from the rounded chance the file records, so
    a reader of the file gets the same corners as ``report.ranking.unusual``.  With a
    city limit, only the city's corners and those on its line can be listed.  Both are
    empty (``NA``) for the blend, which has no background.
    """
    chance = pd.to_numeric(table.chance_above_background, errors="coerce")
    seen = pd.to_numeric(table.observed_bike_crashes, errors="coerce")
    listed = crash_history.unusual(seen, chance)
    if table.in_city.notna().any():
        listed &= table.in_city.fillna(False).astype(bool) | table.on_city_line.fillna(
            False
        ).astype(bool)
    listed = listed.astype("boolean")
    sure = (listed & chance.ge(crash_history.VERY_LIKELY)).astype("boolean")
    if chance.isna().all():
        empty = pd.Series(pd.NA, index=table.index, dtype="boolean")
        return empty, empty.copy()
    return listed, sure


def describe(summary: dict[str, Any]) -> str:
    """One line for the terminal: the method used and the crashes it was built from."""
    built_from = (
        f"{summary['bike_crashes']:,} {summary['crashes']} crashes ({summary['outcome']}) and "
        f"{summary['car_crashes']:,} motor-vehicle-only crashes at "
        f"{summary['intersections']:,} intersections"
    )
    if summary["reason"] is None:
        return f"Method: {summary['method']}, fitted on {built_from}."
    return (
        f"Method: {summary['method']} ({summary['reason']}), nothing fitted; ranked from "
        f"{built_from}. The score only puts the intersections in order."
    )


def write(
    ranking: gpd.GeoDataFrame,
    out: Path,
    children: bool = False,
    top: int | None = None,
    walking: bool = False,
) -> dict[str, Path]:
    """Write the ranking, or its ``top`` highest-ranked rows, as a CSV and a GeoJSON file.

    A walking ranking has files of its own, whose columns say "pedestrian" for "bike".
    """
    if top is not None:
        ranking = ranking.head(top)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{STEM}_children" if children else STEM
    if walking:
        stem = f"{STEM}_walking"
        ranking = ranking.rename(columns=WALKING_COLUMNS)
    written = {"csv": out / f"{stem}.csv", "geojson": out / f"{stem}.geojson"}
    pd.DataFrame(ranking.drop(columns="geometry")).to_csv(written["csv"], index=False)
    ranking.to_file(written["geojson"], driver="GeoJSON")
    return written
