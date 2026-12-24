"""The shared package stands alone: a made-up town ranked with no other place's code."""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).parents[1]
SOURCE = sorted((ROOT / "src" / "crash_corners").glob("**/*.py"))

TOWN = """
import json, sys
import geopandas as gpd, numpy as np, pandas as pd
from shapely.geometry import LineString, Point, box
from crash_corners import CAR, CYCLISTS, holdout, standard
from crash_corners.crash_history import rank_intersections
from crash_corners.junctions import assign_in_area, build_junctions, count_at
from crash_corners.names import ENGLISH

N, GAP, CRS = 8, 200, "EPSG:3067"
rows, node = [], lambda i, j: 100 * i + j
for i in range(N):
    for across in (True, False):
        at = [(i, j) if across else (j, i) for j in range(N)]
        name = f"Row{chr(65 + i)} Street" if across else f"Col{chr(65 + i)} Avenue"
        rows.append((i + 100 * across, "tertiary" if i == 3 else "residential", name, None,
            json.dumps([node(*p) for p in at]), LineString([(GAP * b, GAP * a) for a, b in at])))
ways = gpd.GeoDataFrame(rows, columns=["osm_id", "highway", "name", "lanes", "node_ids", "geometry"], crs=CRS)
area = box(-50, -50, GAP * N, GAP * N)
sites, streets = build_junctions(ways, area, names=ENGLISH)

rng = np.random.default_rng(0)
n = 1500
a, b = np.where(rng.random(n) < 0.4, 3, rng.integers(0, N, n)), rng.integers(0, N, n)
bike = rng.random(n) < 0.4
crashes = gpd.GeoDataFrame({
    "crash_id": [f"c{i}" for i in range(n)], "year": rng.integers(2015, 2024, n), "severity": "minor",
    "bicycle": bike, "pedestrian": False, "at_intersection": True,
    "street": [f"ROW{chr(65 + i)} ST" for i in a], "cross_street": [f"COL{chr(65 + i)}" for i in b],
}, geometry=[Point(GAP * j + 20, GAP * i) for i, j in zip(a, b)], crs=CRS)
for column, kind in standard.CRASH_COLUMNS.items():
    crashes[column] = (crashes[column] if column in crashes else pd.Series(pd.NA, crashes.index)).astype(kind)
riders = crashes.crash_id[crashes.bicycle.astype(bool)]
parties = pd.DataFrame({"crash_id": riders, "kind": "bicycle", "age_min": 30, "age_max": 30})
for column, kind in standard.PARTY_COLUMNS.items():
    parties[column] = (parties[column] if column in parties else pd.Series(pd.NA, parties.index)).astype(kind)
standard.check(crashes, parties)
group = standard.groups(crashes, parties)
hits = assign_in_area(crashes, sites.geometry, streets, ways, area, names=ENGLISH)
hits["group"] = group
counts = [count_at(hits[hits.group.isin(g)], sites.index) for g in (CYCLISTS, [CAR])]
ranked = rank_intersections(*counts, streets.to_dict(), roads=sites[["major", "minor"]])
table = holdout.holdout(hits, sites.index, streets.to_dict(), [(2020, 2021, None)])
top = sites.name[ranked["score"].nlargest(5).index]
print(json.dumps({
    "corners": len(sites), "placed": len(hits), "method": ranked["method"], "top": list(top),
    "scored": sorted(set(table.ranking)), "foreign": [m for m in sys.modules if m.startswith("bike_safety_ca")],
}))
"""


def test_the_package_imports_nothing_from_outside_and_names_no_one_place() -> None:
    cities = yaml.safe_load((ROOT / "site" / "cities.yaml").read_text())["cities"]
    names = [c["id"].replace("-", " ") for c in cities]
    banned = ["California", "TIMS", "CCRS", "CHP", "SWITRS", "El Camino", *names]
    pattern = re.compile(r"\b(" + "|".join(map(re.escape, banned)) + r")\b", re.IGNORECASE)
    assert len(SOURCE) >= 7
    for path in SOURCE:
        text = path.read_text().replace('ALAMEDA="AL",', "")  # Portuguese for an avenue
        assert not pattern.findall(text.replace("_", " ")), path.name
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.ImportFrom):
                assert node.level == 0 and not (node.module or "").startswith("bike_safety_ca")
            elif isinstance(node, ast.Import):
                assert not any(a.name.startswith("bike_safety_ca") for a in node.names)


def test_a_made_up_town_is_ranked_from_the_standard_table_alone() -> None:
    made = subprocess.run(
        [sys.executable, "-W", "ignore", "-c", TOWN], capture_output=True, text=True, check=False
    )
    assert made.returncode == 0, made.stderr
    got = json.loads(made.stdout)
    assert got["foreign"] == []
    # 8 by 8 streets, less the four corners of the grid, where only two arms meet.
    assert got["corners"] == 60
    assert 1300 < got["placed"] < 1500
    assert got["method"] == "street-length model"
    # Four in ten crashes were put on one street, and the ranking finds it.
    assert all("RowD Street" in name for name in got["top"])
    assert "Street-length model" in got["scored"]
