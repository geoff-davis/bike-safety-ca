"""The streets to study: the streets the corridor model (``checks.corridors``) expects
the most bike crashes on in a city, at corners and between them.

The city's report lists them (``actions.facts.streets_to_study``) and its crash map
draws them (``lines``); both read the same table, in the same order, under the same
names, so the map and the report agree.
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
from shapely import line_merge
from shapely.geometry.base import BaseGeometry

from bike_safety_ca.network.names import corridor
from bike_safety_ca.report import movement, ranking

TOP = 5  # the streets a report lists and its map draws
TOP_RECORDED = 10  # the streets the walking map draws, by crashes on record alone
TABLE = Path("corridors") / "corridor_forecast_cyclists_city.csv"
SIMPLIFY_M = 5.0  # drawn lines are simplified to within this of the street
KM_PER_MILE = 1.609344


def table(folder: Path, n: int = TOP) -> pd.DataFrame:
    """The city's ``n`` streets the model expects the most bike crashes on, most first,
    from ``folder`` (the city's output folder); empty when it has no such table."""
    path = folder / TABLE
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, index_col=0).head(n)


def method(folder: Path) -> dict[str, bool] | None:
    """Whether the table's figures for all cyclists are the model's, at corners and
    between them: either part falls back to recorded crashes where the city has too
    few to fit it (``corridor_forecast_methods.csv`` beside the table; SCR-03). None
    without the file."""
    path = folder / TABLE.parent / "corridor_forecast_methods.csv"
    if not path.exists():
        return None
    found = pd.read_csv(path).fillna("")
    row = found[~found.outcome.astype(str).str.contains("or under")].iloc[0]
    return {
        "corners": str(row["at corners"]) != "past crashes",
        "between": str(row["between corners"]) != "past crashes",
    }


def label(name: object) -> str:
    """The table's tidied name for a street without its city: "Mary (Sunnyvale)" is
    the city's piece of Mary."""
    return re.sub(r"\s*\([^)]*\)$", "", str(name))


def full_names(ranked: Path) -> Counter[tuple[str, str]]:
    """How often the ranking (``intersection_ranking.csv``) writes each street in full,
    by its tidied name: ``(tidied, full)`` counts."""
    full: Counter[tuple[str, str]] = Counter()
    if ranked.exists():
        for streets in pd.read_csv(ranked).streets.dropna().astype(str):
            for one in ranking.named(streets).split(" / "):
                # "South Mary Avenue" is one end of Mary Avenue: the street by its name.
                one = re.sub(movement.COMPASS_PREFIX, "", one)
                full[(corridor(one), one)] += 1
    return full


def full_name(name: str, full: Counter[tuple[str, str]]) -> str:
    """``name`` written out ("Mary Avenue") when it is a tidied name the ranking has a
    full one for, else as it is."""
    found = [(n, one) for (short, one), n in full.items() if short == name and one != name]
    return max(found)[1] if found else name


def matched(data: Mapping[str, Any], names: Sequence[str]) -> dict[str, list[Any]]:
    """The bike crashes (their ids) the street model counts on each of ``names``, by the
    model's own match (``data``, from ``checks.corridors.load``): those at the street's
    corners, and those at no corner whose report names the street. A crash at a corner of
    two of the streets is on both, as in the table's counts."""
    from bike_safety_ca.checks.corridors import CYCLISTS

    crashes, at = data["crashes"], data["at"]
    crashes = crashes[crashes.group.isin(CYCLISTS)]
    cornered = crashes.index.isin(at.index)
    out = {}
    for name in names:
        here = at.index[at.isin(set(data["corners"].get(name, ())))]
        on = crashes.index.isin(here) | (~cornered & crashes.corridor.eq(name))
        out[name] = crashes.merged_id[on].tolist()
    return out


def recorded(
    data: Mapping[str, Any], city: str | None, n: int = TOP_RECORDED
) -> tuple[pd.DataFrame, dict[str, list[Any]]]:
    """The ``n`` streets with the most crashes on record, most first, and each one's crashes
    (``matched``): counts alone, with no estimate, as for the walking map. ``data`` is from
    ``checks.corridors.load``; with ``city`` a street is its piece in the city. A street with
    no crash is left out; of two with as many, the shorter comes first."""
    streets = data["areas"].get(city, data["km"].index)
    crashes = matched(data, [str(name) for name in streets])
    rows = pd.DataFrame(
        {
            "km": data["km"].reindex(streets),
            "past crashes": [len(crashes[str(name)]) for name in streets],
        },
        index=streets,
    )
    rows = rows[rows["past crashes"] > 0].assign(name=lambda t: t.index.astype(str))
    rows = rows.sort_values(["past crashes", "km", "name"], ascending=[False, True, True]).head(n)
    return rows[["km", "past crashes"]], {str(name): crashes[str(name)] for name in rows.index}


def on_map(study: list[dict[str, Any]], ids: Sequence[Any]) -> list[dict[str, Any]]:
    """``study`` (``lines``) for the page: each street's crashes as places in the map's own
    crashes (``c``), whose ids are ``ids``, in place of their ids. The map shades the streets
    by them, so they are given only where every street's are all on the map and as many as
    the table's count; otherwise no street has them, and the map draws the streets plain."""
    place = {crash: i for i, crash in enumerate(ids)}
    found = [[place[k] for k in s.get("ids") or () if k in place] for s in study]
    out = [{k: v for k, v in s.items() if k != "ids"} for s in study]
    off = [
        f"{s['name']} ({len(c)} of {s['past']})"
        for s, c in zip(study, found, strict=True)
        if "ids" not in s or len(c) != s["past"]
    ]
    if off:
        logging.warning(
            "streets to study drawn without shading: the crashes matched to a street are"
            " not its count on record: %s",
            ", ".join(off),
        )
        return out
    return [{**s, "c": sorted(c)} for s, c in zip(out, found, strict=True)]


def lines(
    rows: pd.DataFrame,
    ways: gpd.GeoDataFrame,
    area: BaseGeometry,
    full: Counter[tuple[str, str]],
    crashes: Mapping[str, list[Any]] | None = None,
) -> list[dict[str, Any]]:
    """Each street of ``rows`` (``table``) for the crash map: its number, full name, km,
    crashes on record, the crashes the model gives it and those between corners, and
    its lines inside ``area`` (the city: its piece the table counts) as (lat, lon)
    points. ``ways`` are the street lines the model read, in a metric system; a street
    none of them carries inside ``area`` is left out. ``crashes`` (``matched``) are the ids
    of each street's crashes, kept as ``ids`` for ``on_map``."""
    from bike_safety_ca.checks.corridors import street_labels
    from bike_safety_ca.network.junctions import street_key

    named = ways[ways["name"].notna()]
    labels = street_labels(named["name"])
    keys = named["name"].map(lambda n: labels.get(street_key(n), ""))
    out = []
    for place, (name, row) in enumerate(rows.iterrows(), start=1):
        short = label(name)
        shape = named[keys == short].geometry.intersection(area).union_all()
        if shape.is_empty:
            continue
        # Joined where one way ends and the next begins, so a wide line has no gap at the join.
        if shape.geom_type == "MultiLineString":
            shape = line_merge(shape)
        shape = gpd.GeoSeries([shape.simplify(SIMPLIFY_M)], crs=ways.crs).to_crs(4326).iloc[0]
        parts = getattr(shape, "geoms", [shape])
        drawn = [
            [[round(y, 5), round(x, 5)] for x, y in part.coords]
            for part in parts
            if part.geom_type == "LineString" and len(part.coords) > 1
        ]
        if not drawn:
            continue
        out.append(
            {
                "n": place,
                "name": full_name(short, full),
                "km": round(float(row["km"]), 1),
                # Miles from the length itself, as the city's report gives them, not from
                # the rounded km: 1.36 km is 0.8 miles, and the 1.4 km shown would be 0.9.
                "mi": round(float(row["km"]) / KM_PER_MILE, 1),
                "past": int(row["past crashes"]),
                # The model's figures, where the table has them (``recorded`` has none).
                **(
                    {
                        "exp": round(float(row["expected"]), 1),
                        "btw": round(float(row["between corners"]), 1),
                    }
                    if "expected" in row
                    else {"pm": round(row["past crashes"] / (float(row["km"]) / KM_PER_MILE))}
                ),
                "l": drawn,
                **({"ids": crashes[str(name)]} if crashes is not None else {}),
            }
        )
    return out
