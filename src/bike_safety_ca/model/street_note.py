"""Which stand-out corners sit on a stretch of street with many bike crashes between corners.

A corner stands out against the bike crashes at the other corners on its streets.  Bike
crashes between corners are not counted in that, so on a stretch with many of them a
corner can stand out because the whole stretch has more crashes.  Such a corner keeps its
place on every list; its pages add a note naming the street.  This step decides which
corners get the note and writes ``street_notes.json`` beside the ranking, where
``report.corner_states`` reads it into the city's one list:

    python -m bike_safety_ca.model.street_note --config <file> --ranking <ranking.csv>

A stand-out corner gets the note when all three hold:

1. it would no longer stand out if the bike crashes between corners on its own streets
   nearby were counted in its background (``nearby``; the live ranking does not use this);
2. one of its streets has at least ``TWICE`` as many bike crashes between corners within
   half a mile as any other of its streets;
3. that count is above what nine in ten of the city's corners have on their busiest
   street, within a quarter mile and within half a mile, and is at least ``FEWEST``.

Distances are straight lines.  The counts in 2 and 3 run past the area's edge, so a corner
two cities share has the same counts in both.  The file holds counts only, no records.
"""

from __future__ import annotations

import argparse
import json
import logging
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd

from bike_safety_ca.checks.corridors import _roads, reported_street, streets_by_name
from bike_safety_ca.config import Config
from bike_safety_ca.config import load as load_config
from bike_safety_ca.crashes import groups
from bike_safety_ca.model import ranking
from bike_safety_ca.network import junctions
from bike_safety_ca.network.streets import COLUMNS
from crash_corners import CAR, CYCLISTS, crash_history
from crash_corners.io import read_shapes

QUARTER_M = 402.336  # a quarter of a mile
HALF_M = 804.672
REACH_M = 1500.0  # ``nearby`` counts crashes under this far away,
FADE_M = 500.0  # each less the farther it is: exp(-distance / FADE_M)
CAP = 99  # percentile, among the corners with any, that ``nearby`` is capped at
STREET_M = 35.0  # a crash whose report names no mapped street is on one this near
TWICE = 2.0
FEWEST = 3


def between_corners(
    crashes: gpd.GeoDataFrame, ways: gpd.GeoDataFrame, cornered: set[str]
) -> pd.DataFrame:
    """Each crash's place (``x``, ``y``) and street: the one its report names, where that
    has a corner, else the nearest named road within ``STREET_M``.  Those on neither are
    left out."""
    roads = _roads(ways)
    roads = gpd.GeoDataFrame(
        {"key": roads["name"].map(junctions.street_key)}, geometry=roads.geometry, crs=roads.crs
    )
    roads = roads[roads.key.ne("")]
    near = gpd.sjoin_nearest(crashes[["geometry"]], roads, max_distance=STREET_M)
    near_key = near.key[~near.index.duplicated()].reindex(crashes.index).fillna("")
    names = streets_by_name(ways)
    said = crashes.PRIMARY_RD.map(lambda text: reported_street(text, names))
    street = said.where(said.isin(cornered), near_key.where(near_key.isin(cornered), ""))
    table = pd.DataFrame({"x": crashes.geometry.x, "y": crashes.geometry.y, "street": street})
    return table[table.street.ne("")].reset_index(drop=True)


def _distances(
    places: np.ndarray, named: Sequence[Sequence[str]], crashes: pd.DataFrame
) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """By street: its corners (by position), and how far each is from the street's crashes."""
    on: dict[str, list[int]] = {}
    for i, keys in enumerate(named):
        for key in keys:
            on.setdefault(key, []).append(i)
    out: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for street, part in crashes.groupby("street"):
        at = on.get(str(street))
        if at:
            here = np.array(at, dtype=int)
            across = places[here, None, 0] - part.x.to_numpy(float)[None, :]
            up = places[here, None, 1] - part.y.to_numpy(float)[None, :]
            out[str(street)] = (here, np.hypot(across, up))
    return out


def nearby(places: np.ndarray, named: Sequence[Sequence[str]], crashes: pd.DataFrame) -> np.ndarray:
    """Each corner's bike crashes between corners on its own streets, a nearer one counting
    more: ``log(1 + sum)``, capped at its ``CAP``th percentile among corners with any."""
    total = np.zeros(len(places))
    for here, far in _distances(places, named, crashes).values():
        np.add.at(total, here, np.where(far < REACH_M, np.exp(-far / FADE_M), 0.0).sum(axis=1))
    value = np.log1p(total)
    return np.minimum(value, np.percentile(value[total > 0], CAP)) if (total > 0).any() else value


def counts(
    places: np.ndarray, named: Sequence[Sequence[str]], crashes: pd.DataFrame
) -> list[dict[str, tuple[int, int]]]:
    """For each corner, by street: its bike crashes between corners within a quarter mile
    and within half a mile."""
    out: list[dict[str, tuple[int, int]]] = [dict.fromkeys(keys, (0, 0)) for keys in named]
    for key, (here, far) in _distances(places, named, crashes).items():
        quarter, half = (far <= QUARTER_M).sum(axis=1), (far <= HALF_M).sum(axis=1)
        for i, q, h in zip(here, quarter, half, strict=True):
            out[i][key] = (int(q), int(h))
    return out


def in_years(year: pd.Series, years: Sequence[int]) -> pd.Series:
    """Whether each crash is from the first to the last of ``years``, the years the note names: those
    of the crashes at the corners, so a year with crashes only between corners is left out."""
    return year.between(years[0], years[-1])


def nine_in_ten(values: Sequence[int]) -> int:
    """The smallest count that at least nine in ten of ``values`` do not exceed."""
    return int(np.percentile(np.asarray(values), 90, method="inverted_cdf")) if values else 0


def busiest(streets: Mapping[str, tuple[int, int]]) -> str | None:
    """The street with at least ``TWICE`` as many crashes within half a mile as any other."""
    order = sorted(streets, key=lambda key: (-streets[key][1], key))
    if not order or streets[order[0]][1] == 0:
        return None
    if len(order) > 1 and streets[order[0]][1] < TWICE * streets[order[1]][1]:
        return None
    return order[0]


def name_of(key: str, corner: str) -> str:
    """The street ``key`` as the corner's own name writes it, else the key in title case."""
    for one in corner.split(" / "):
        if junctions.street_key(one) == key:
            return one
    return key.title()


def notes(
    config: Config, crash_folder: Path, ways_path: Path, area: Path, ranking_path: Path
) -> dict[str, Any]:
    """What ``street_notes.json`` holds for the ranking at ``ranking_path``."""
    from bike_safety_ca.report import corner_states  # the report's modules import the model's
    from bike_safety_ca.report import ranking as lists

    outline = read_shapes(area).to_crs(config.crs).union_all()
    sites, streets, hits = ranking.placed(config, crash_folder, ways_path, outline)
    table = lists.read(ranking_path).set_index("intersection")
    if set(table.index) != set(sites.index):
        raise ranking.RankingError(f"{ranking_path} was made from another street table or area")
    bike = junctions.count_at(hits[hits.group.isin(CYCLISTS)], sites.index)
    if not bike.eq(pd.to_numeric(table.observed_bike_crashes).reindex(sites.index)).all():
        raise ranking.RankingError(f"{ranking_path} was made from other crash tables")
    car = junctions.count_at(hits[hits.group.eq(CAR)], sites.index)
    found: dict[str, Any] = {
        "ranking": {"sha256": corner_states.digest(ranking_path)},
        "city": config.city,
        "years": [int(hits.year.min()), int(hits.year.max())] if len(hits) else None,
        "nine_in_ten": None,
        "corners": [],
    }
    odd = lists._unusual_table(table.reset_index())
    if odd is None or odd.empty:
        return found
    ways = gpd.read_parquet(ways_path, columns=COLUMNS)
    # Corners past the edge too: a crash at one of them is not between corners.
    wide = outline.buffer(HALF_M + junctions.EDGE_REACH_M)
    wide_sites, wide_streets = junctions.build_junctions(ways, wide)
    crashes = groups.load(crash_folder, config.crs, config.child_max_age, wide)
    crashes = crashes[crashes.group.isin(CYCLISTS) & in_years(crashes.year, found["years"])]
    at = junctions.assign_in_area(crashes, wide_sites.geometry, wide_streets, ways, wide)
    cornered = {key for keys in (*streets, *wide_streets) for key in keys if key}
    free = crashes[~crashes.merged_id.isin(hits.index)]
    inner = between_corners(free[free.geometry.within(outline)], ways, cornered)
    outer = between_corners(free[~free.merged_id.isin(at.index)], ways, cornered)
    by_site = streets.to_dict()
    named = [crash_history._named(by_site, site) for site in sites.index]
    places = np.column_stack([sites.geometry.x, sites.geometry.y])
    # 1. The background with the crashes between corners counted in.
    terms = crash_history.road_terms(bike, by_site, sites[["major", "minor"]])
    near = pd.Series(nearby(places, named, inner), index=sites.index)
    if not near.any():
        return found
    fit = crash_history.fit_street_model(
        bike, car, by_site, spread_power=crash_history.MEAN_POWER, extra=terms.assign(nearby=near)
    )
    fitted = crash_history.respread(fit, crash_history.SPREAD_POWER)["sites"]
    still = crash_history.unusual(fitted.observed, crash_history.chance_above(fitted).round(4))
    # 2 and 3. The street, against the city's own corners.
    counted = dict(zip(sites.index, counts(places, named, outer), strict=True))
    town = lists._in_city(table.reset_index()).intersection
    quarter, half = (
        nine_in_ten([max((c[i] for c in counted[s].values()), default=0) for s in town])
        for i in (0, 1)
    )
    found["nine_in_ten"] = {"quarter": quarter, "half": half}
    for site in odd.intersection:
        key = busiest(counted[site])
        if still[site] or key is None:
            continue
        q, h = counted[site][key]
        if q > quarter and h > half and h >= FEWEST:
            name = name_of(key, str(table.streets[site]))
            found["corners"].append({"si": int(site), "street": name, "quarter": q, "half": h})
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--ranking", type=Path, required=True, help="intersection_ranking.csv")
    parser.add_argument("--crashes", type=Path, default=Path("data/processed/crashes"))
    parser.add_argument("--processed", type=Path, default=Path("data/processed"))
    parser.add_argument("--area", type=Path, help="your own outline of the area")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    from bike_safety_ca.report import corner_states
    from bike_safety_ca.report import ranking as lists

    config = load_config(args.config)
    try:
        files = ranking.inputs(config, args.crashes, args.processed, args.area)
        assert files["ways"] is not None and files["area"] is not None
        if lists.walks(args.ranking):
            raise ranking.RankingError(f"{args.ranking} ranks by pedestrian crashes")
        found = notes(config, args.crashes, files["ways"], files["area"], args.ranking)
    except ranking.RankingError as error:
        parser.error(str(error))
    path = corner_states.notes_path(args.ranking)
    path.write_text(json.dumps(found, indent=1) + "\n")
    logging.info("wrote %s: %d corners with a street note", path, len(found["corners"]))


if __name__ == "__main__":
    main()
