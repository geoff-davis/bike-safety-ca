"""The walking ranking: what is near each corner, and pedestrian crashes in place of bike ones."""

from __future__ import annotations

import hashlib
import os
import sys
from dataclasses import replace
from functools import partial
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from pyproj import Transformer
from shapely.geometry import Point

from bike_safety_ca import config, demo
from bike_safety_ca.model import __main__ as command
from bike_safety_ca.model import nearby, ranking

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = config.load(ROOT / "config" / "demo_claremont.yaml")
WALKING = replace(SETTINGS, walking=True)
X0, Y0 = 430_000.0, 3_773_000.0
CORNERS = gpd.GeoSeries(
    [Point(X0, Y0), Point(X0 + 1000, Y0)], index=["A / B", "A / C"], crs=SETTINGS.crs
)


def _extract(folder: Path) -> Path:
    """A made-up OpenStreetMap file round the first corner, as XML (GDAL reads either form)."""
    back = Transformer.from_crs(SETTINGS.crs, 4326, always_xy=True)
    nodes: list[str] = []

    def node(x: float, y: float, **tags: str) -> int:
        lon, lat = back.transform(X0 + x, Y0 + y)
        inner = "".join(f'<tag k="{k}" v="{v}"/>' for k, v in tags.items())
        nodes.append(f'<node id="{len(nodes) + 1}" lat="{lat}" lon="{lon}">{inner}</node>')
        return len(nodes)

    node(95, 0, highway="bus_stop")
    node(105, 0, highway="bus_stop")  # too far
    node(0, 50, highway="traffic_signals")  # not a stop
    node(0, 190, shop="bakery")
    node(0, -190, amenity="cafe")
    node(0, 210, shop="books")  # too far
    node(10, 10, amenity="bench")  # not somewhere people walk to
    # A supermarket drawn as a building, its middle 150 m away.
    ring = [node(x, y) for x, y in [(-160, -10), (-140, -10), (-140, 10), (-160, 10)]]
    way = "".join(f'<nd ref="{ref}"/>' for ref in [*ring, ring[0]])
    path = folder / "town.osm"
    path.write_text(
        f'<osm version="0.6">{"".join(nodes)}<way id="1">{way}'
        '<tag k="building" v="yes"/><tag k="shop" v="supermarket"/></way></osm>'
    )
    return path


def test_stops_and_places_are_counted_within_their_distances(tmp_path: Path) -> None:
    west, south, east, north = CORNERS.to_crs(4326).total_bounds
    box = (west - 0.02, south - 0.02, east + 0.02, north + 0.02)
    stops, places = nearby.read_extract(_extract(tmp_path), box)
    assert len(stops) == 2 and len(places) == 4
    table = nearby.measure(CORNERS, stops, places)
    assert np.expm1(table.stops).round(9).tolist() == [1, 0]
    assert np.expm1(table.places).round(9).tolist() == [3, 0]


def test_a_table_made_for_other_corners_is_refused(tmp_path: Path) -> None:
    path = tmp_path / nearby.FILE
    with pytest.raises(nearby.NearbyError, match="no table of what is nearby"):
        nearby.read(path, CORNERS)
    none = gpd.GeoSeries([], crs=4326)
    nearby.measure(CORNERS, none, none).to_parquet(path)
    assert nearby.read(path, CORNERS).eq(0).all(axis=None)
    with pytest.raises(nearby.NearbyError, match="other intersections"):
        nearby.read(path, gpd.GeoSeries(CORNERS.translate(5)))
    with pytest.raises(nearby.NearbyError, match="other intersections"):
        nearby.read(path, gpd.GeoSeries(CORNERS.iloc[::-1]))


@pytest.fixture(scope="module")
def walked(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """The demo city with its made-up riders on foot instead, and a made-up nearby table."""
    folder = tmp_path_factory.mktemp("walked")
    crash_folder = demo.build(SETTINGS, folder)["crashes"].parent
    processed = crash_folder.parent
    file = next(crash_folder.glob("crashes_merged_*.parquet"))
    crashes = gpd.read_parquet(file)
    crashes["ped_involved"] = crashes.bike_involved.astype(bool)
    crashes["bike_involved"] = False
    crashes.to_parquet(file)
    people = crash_folder / "parties_merged.parquet"
    parties = pd.read_parquet(people)
    rider = parties.PARTY_TYPE.astype("string").str.strip().eq("4")
    parties.loc[rider, "PARTY_TYPE"] = "2"
    if "STWD_VEHICLE_TYPE" in parties:
        parties.loc[rider, "STWD_VEHICLE_TYPE"] = None
    parties.to_parquet(people)
    found = ranking.inputs(WALKING, crash_folder, processed)
    assert found["ways"] is not None and found["area"] is not None
    from bike_safety_ca.checks.holdout import placed
    from crash_corners.io import read_shapes

    outline = read_shapes(found["area"]).to_crs(SETTINGS.crs).union_all()
    sites, _, hits = placed(WALKING, crash_folder, found["ways"], outline, walking=True)
    made = pd.DataFrame({"x": sites.geometry.x, "y": sites.geometry.y}, index=sites.index)
    rng = np.random.default_rng(3)
    made["stops"], made["places"] = np.log1p(rng.poisson(1.0, (2, len(sites))))
    made.to_parquet(processed / nearby.FILE)
    return {
        "crashes": crash_folder,
        "processed": processed,
        "ways": found["ways"],
        "area": found["area"],
        "nearby": processed / nearby.FILE,
    }


def test_the_walking_ranking_counts_pedestrians_and_uses_what_is_nearby(
    walked: dict[str, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    where = (walked["crashes"], walked["ways"], walked["area"])
    table, summary = ranking.rank(WALKING, *where, walking=True, nearby=walked["nearby"])
    assert summary["method"] == "street-length model" and summary["bike_crashes"] > 100
    assert ranking.describe(summary).startswith(
        f"Method: street-length model, fitted on {summary['bike_crashes']:,} pedestrian crashes"
    )
    # A corner is on the city line by the same rule for walking as for biking.
    limit = tmp_path / "limit.geojson"
    held = gpd.read_file(walked["area"]) if walked["area"].suffix != ".parquet" else None
    outline = gpd.read_parquet(walked["area"]) if held is None else held
    outline.to_crs(SETTINGS.crs).buffer(-150).to_crs(4326).to_file(limit)
    marked = [
        ranking.rank(WALKING, *where, city_limit=limit, walking=kind, nearby=near)[0]
        for kind, near in ((True, walked["nearby"]), (False, None))
    ]
    on_line = [t.set_index("intersection").sort_index().on_city_line for t in marked]
    assert on_line[0].any() and not on_line[0].all() and on_line[0].equals(on_line[1])
    # The same crashes with nothing nearby anywhere: the counts hold, the estimates move.
    flat = tmp_path / "flat.parquet"
    pd.read_parquet(walked["nearby"]).assign(stops=0.0, places=0.0).to_parquet(flat)
    plain, _ = ranking.rank(WALKING, *where, walking=True, nearby=flat)
    a, b = (t.set_index("intersection").sort_index() for t in (table, plain))
    assert a.observed_bike_crashes.equals(b.observed_bike_crashes)
    assert not np.allclose(a.background_bike_crashes, b.background_bike_crashes)
    # The command writes files of its own, whose columns do not say "bike".
    settings = tmp_path / "walking.yaml"
    text = (ROOT / "config" / "demo_claremont.yaml").read_text()
    settings.write_text(text + "\nwalking: true\n")
    monkeypatch.setattr(command.settings, "load", lambda _: WALKING)
    argv = [
        "model",
        "--no-neighbours",
        "--config",
        settings,
        "--processed",
        walked["processed"],
        "--walking",
    ]
    argv += ["--crashes", walked["crashes"], "--out", tmp_path / "out"]
    monkeypatch.setattr(sys, "argv", [str(a) for a in argv])
    command.main()
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == [
        "intersection_ranking_walking.csv",
        "intersection_ranking_walking.geojson",
    ]
    written = pd.read_csv(tmp_path / "out" / "intersection_ranking_walking.csv")
    assert not [name for name in written if "bike" in str(name)]
    assert written.observed_pedestrian_crashes.sum() == summary["bike_crashes"]


def test_a_walking_ranking_is_refused_where_it_was_not_asked_for_or_tested(
    walked: dict[str, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    where = (walked["crashes"], walked["ways"], walked["area"])
    near = walked["nearby"]
    with pytest.raises(ranking.RankingError, match="lack walking: true"):
        ranking.rank(SETTINGS, *where, walking=True, nearby=near)
    with pytest.raises(ranking.RankingError, match="children alone"):
        ranking.rank(WALKING, *where, children=True, walking=True, nearby=near)
    with pytest.raises(ranking.RankingError, match="needs the table"):
        ranking.rank(WALKING, *where, walking=True)
    with pytest.raises(ranking.RankingError, match="needs the table"):
        ranking.rank(WALKING, *where, nearby=near)
    with pytest.raises(ranking.RankingError, match="no table of what is nearby"):
        ranking.rank(WALKING, *where, walking=True, nearby=tmp_path / "none.parquet")
    # The same tables hold no bike crash now, so too few of anything else are refused too.
    monkeypatch.setattr(ranking.crash_history, "MIN_CRASHES", 10**6)
    with pytest.raises(ranking.RankingError, match="too few for a walking ranking"):
        ranking.rank(WALKING, *where, walking=True, nearby=near)
    # Built anyway, by the blend: the file and the terminal say why, of pedestrians.
    few = partial(ranking.crash_history.rank_intersections, min_crashes=10**6)
    monkeypatch.setattr(ranking.crash_history, "rank_intersections", few)
    table, summary = ranking.rank(WALKING, *where, force=True, walking=True, nearby=near)
    count = summary["bike_crashes"]
    (why,) = set(table.fallback_reason)
    assert why.startswith(f"{count:,} pedestrian crashes, fewer than ") and "bike" not in why
    assert "bike" not in ranking.describe(summary)


def test_a_city_has_no_walking_ranking_unless_its_settings_say_so() -> None:
    """The cities on the site have one (``test_walking_settings.py``)."""
    assert not SETTINGS.walking


# --- the validated Oakland lists, on a machine that has the records ----------------------------

DATA = Path(os.environ.get("BIKE_SAFETY_DATA", ROOT / "data")) / "processed/oakland_border_dedup"
# Fingerprints of the tables the lists were validated on, and of the lists themselves.  New
# crash records change the lists, and then there is nothing to compare: the test is skipped.
TABLES: dict[str, str] = {
    "boundaries/area_26910.parquet": "1f28556c748d032e",
    "boundaries/city_limit_26910.parquet": "a572e7555059f50b",
    "crashes/crashes_merged_26910.parquet": "464b6379d1c48207",
    "crashes/parties_merged.parquet": "45b75374aaead11c",
    "nearby.parquet": "a994e16f255a2a81",
    "network/streets_26910.parquet": "8adc67b844910b2a",
}
LISTS: dict[str, str] = {"stand-outs": "55458e61e0c9f3f8", "top 20": "349c5bf06e4597ad"}


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def _names(table: pd.DataFrame) -> str:
    rows = zip(table["intersection"], table["streets"], strict=True)
    return _digest("\n".join(f"{number} {streets}" for number, streets in rows).encode())


def test_oaklands_walking_lists_are_the_validated_ones() -> None:
    if not all((DATA / name).is_file() for name in TABLES):  # every file the ranking reads
        pytest.skip("needs Oakland's crash tables (BIKE_SAFETY_DATA=<data folder>)")
    if any(_digest((DATA / name).read_bytes()) != seen for name, seen in TABLES.items()):
        pytest.skip("Oakland's tables are not the ones the lists were validated on")
    settings = config.load(ROOT / "config" / "oakland.yaml")
    found = ranking.inputs(settings, DATA / "crashes", DATA)
    assert found["ways"] is not None and found["area"] is not None
    table, _ = ranking.rank(
        settings,
        DATA / "crashes",
        found["ways"],
        found["area"],
        found["city_limit"],
        walking=True,
        nearby=DATA / nearby.FILE,
    )
    unusual = table[table.unusual.fillna(False).astype(bool)]
    assert len(unusual) == 123
    assert {"stand-outs": _names(unusual), "top 20": _names(table.head(20))} == LISTS
