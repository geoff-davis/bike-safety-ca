"""The crash map's match of a listed corner to its crashes, run as the page runs it."""

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

PAGE = Path(__file__).parents[1] / "src/bike_safety_ca/report/movement_map.html"
NODE = shutil.which("node")


def _lines(page: str) -> str:
    """The page's own code: from the rounded place (``at``) to the crashes at one."""
    start = page.index("const at=(la,lo)=>")
    end = page.index("\n// A model corner's pop-up leads to its recorded crashes.", start)
    where = re.search(r"^const where=.*$", page, re.M)
    came = re.search(r"const CK=(\(v=>\{.*?\}\))\(", page)
    assert where and came
    return f"{where[0]}\n{page[start:end]}\nconst read={came[1]};"


def _ran(data: dict[str, Any], ask: str) -> Any:
    given = "".join(f"const {name}={json.dumps(value)};" for name, value in data.items())
    script = f"{given}const SITE={{}};for(const s of SITES)SITE[s.i]=s;\n{_lines(PAGE.read_text())}\nconsole.log(JSON.stringify({ask}));"
    out = subprocess.run([NODE or "node", "-"], input=script, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def _crash(si: int | None, lat: float = 34.1, lon: float = -117.7) -> dict[str, Any]:
    return {"si": si, "lat": lat, "lon": lon}


LISTED = {"n": "Alder / Birch", "lat": 34.1, "lon": -117.264546}
LISTS: dict[str, Any] = {
    "CHANGED": [],
    "KINDS": [],
    "EVENTS": [],
    "RANKED": [],
    "UNUSUAL": {"c": []},
    "CIRCLES": {"c": []},
}


@pytest.mark.skipif(NODE is None, reason="needs node")
@pytest.mark.parametrize(
    "lists",
    [
        {"UNUSUAL": {"c": [LISTED | {"si": 7}]}},
        {"RANKED": [LISTED | {"si": 7}]},
        {"CIRCLES": {"c": [[LISTED["lat"], LISTED["lon"], 1]]}},
    ],
)
def test_a_corner_whose_place_rounds_otherwise_has_its_crashes(lists: dict[str, Any]) -> None:
    # The corner and its intersection are one millionth of a degree apart: ...26455 and ...26454.
    sites = [{"i": 7, "lat": 34.1, "lon": -117.264544}, {"i": 8, "lat": 34.2, "lon": -117.3}]
    data = LISTS | lists | {"SITES": sites, "DATA": [_crash(7), _crash(7), _crash(8)]}
    key = "34.10000,-117.26455"
    assert _ran(data, f'crashesAt("{key}").length') == 2
    # A link copied with the intersection's own key, before, still names the corner.
    assert _ran(data, "read([34.1,-117.26454])") == key
    assert _ran(data, "read([34.2,-117.3])") == "34.20000,-117.30000"
    assert _ran(data, 'read(["x"])') == ""


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_crash_at_the_same_place_but_not_the_intersections_is_not_its() -> None:
    sites = [{"i": 7, "lat": 34.1, "lon": -117.7}]
    extra = _crash(None, 34.1, -117.700001)
    far = _crash(None, 34.3, -117.9)
    lists = LISTS | {"UNUSUAL": {"c": [{"n": "A / B", "lat": 34.1, "lon": -117.7, "si": 7}]}}
    data = lists | {"SITES": sites, "DATA": [_crash(7), _crash(7), _crash(7), extra, far]}
    assert _ran(data, 'crashesAt("34.10000,-117.70000").length') == 3
    assert _ran(data, 'crashesAt("34.30000,-117.90000").length') == 1  # no intersection there


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_two_intersections_at_one_rounded_place_keep_the_listed_corners() -> None:
    sites = [{"i": 6, "lat": 34.1, "lon": -117.700002}, {"i": 7, "lat": 34.1, "lon": -117.7}]
    lists = LISTS | {"UNUSUAL": {"c": [{"n": "A / B", "lat": 34.1, "lon": -117.7, "si": 7}]}}
    data = lists | {"SITES": sites, "DATA": [_crash(6), _crash(7), _crash(7)]}
    assert _ran(data, 'crashesAt("34.10000,-117.70000").length') == 2


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_listed_corner_with_no_crash_has_none() -> None:
    # SITES has the intersections with a crash alone, so this corner's is not there.
    lists = LISTS | {"RANKED": [{"n": "A / B", "lat": 34.1, "lon": -117.7, "si": 7}]}
    data = lists | {"SITES": [], "DATA": [_crash(None)]}
    assert _ran(data, "RANKED.map(k=>crashesAt(at(k.lat,k.lon)).length)") == [0]


@pytest.mark.skipif(NODE is None, reason="needs node")
@pytest.mark.parametrize("second", [-117.7, -117.700002])
def test_two_listed_corners_at_one_rounded_place_each_have_their_own(second: float) -> None:
    ranked = [
        {"n": "A / B", "lat": 34.1, "lon": -117.700002, "si": 6},
        {"n": "A / C", "lat": 34.1, "lon": second, "si": 7},
    ]
    lists = LISTS | {
        "RANKED": ranked,
        "UNUSUAL": {"c": [dict(ranked[1])]},
        "KINDS": [dict(ranked[1])],
        "CIRCLES": {"c": [[k["lat"], k["lon"], 1, k["n"]] for k in ranked]},
    }
    sites = [{"i": k["si"], "lat": k["lat"], "lon": k["lon"]} for k in ranked]
    data = lists | {"SITES": sites, "DATA": [_crash(6), _crash(7), _crash(7)]}
    count = "crashesAt(at(k.lat,k.lon)).length"
    assert _ran(data, f"RANKED.map(k=>{count})") == [1, 2]
    assert _ran(data, f"[...UNUSUAL.c,...KINDS].map(k=>{count})") == [2, 2]
    assert _ran(data, "CIRCLES.c.map(c=>[c[3],crashesAt(at(c[0],c[1])).length])") == [
        ["A / B", 1],
        ["A / C", 2],
    ]
    # The key both had still opens the first in the list.
    assert _ran(data, "crashesAt(read([34.1,-117.7])).length") == 1


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_moved_corner_does_not_take_a_neighbours_place() -> None:
    ranked = [
        {"n": "A / B", "lat": 34.1, "lon": -117.700002, "si": 6},
        {"n": "A / C", "lat": 34.1, "lon": -117.7, "si": 7},
    ]
    sites = [{"i": k["si"], "lat": k["lat"], "lon": k["lon"]} for k in ranked]
    sites.append({"i": 8, "lat": 34.1, "lon": -117.69999})
    lists = LISTS | {"RANKED": ranked, "CHANGED": [{"lat": 34.1, "lon": -117.69998}]}
    data = lists | {"SITES": sites, "DATA": [_crash(6), _crash(7), _crash(7), _crash(8)]}
    assert _ran(data, "RANKED.map(k=>crashesAt(at(k.lat,k.lon)).length)") == [1, 2]
    assert _ran(data, "crashesAt(read([34.1,-117.69999])).map(r=>r.si)") == [8]
    assert _ran(data, "MOVED") == [["34.10000,-117.69997", "34.10000,-117.70000"]]


@pytest.mark.skipif(NODE is None, reason="needs node")
@pytest.mark.parametrize(("drawn", "site"), [("A / B", 6), ("A / C", 7)])
def test_a_circle_stays_with_the_corner_it_names(drawn: str, site: int) -> None:
    # Two corners at the very same place, and an estimate drawn for one of them.
    ranked = [
        {"n": n, "lat": 34.1, "lon": -117.7, "si": i} for n, i in (("A / B", 6), ("A / C", 7))
    ]
    sites = [{"i": k["si"], "lat": k["lat"], "lon": k["lon"]} for k in ranked]
    event = [34.1, -117.7, "2020-01", None, "Bike lane"]
    lists = LISTS | {
        "RANKED": ranked,
        "CIRCLES": {"c": [[34.1, -117.7, 1, drawn]]},
        "EVENTS": [event],
    }
    data = lists | {"SITES": sites, "DATA": [_crash(6), _crash(7)]}
    assert _ran(data, "crashesAt(at(...CIRCLES.c[0].slice(0,2))).map(r=>r.si)") == [site]
    # A dated change at the place stays with both.
    assert _ran(data, "RANKED.map(k=>EV.get(at(k.lat,k.lon)).length)") == [1, 1]
