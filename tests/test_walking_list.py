"""A city page's walking list and totals, read from its walking map (made-up data)."""

import dataclasses
import json
import re
import shutil
import subprocess
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pandas as pd
import pytest
from test_few_crashes import CORNERS, _city, _outputs, _ranking
from test_walking_map import LISTED, _opened
from test_why_here import _Page

from bike_safety_ca.site import build as site
from bike_safety_ca.site import corner_pages, walking_corners, why_here
from bike_safety_ca.site.walking_corners import Corner

NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")
LEFT = "driver turning left; pedestrian in a crosswalk at an intersection"


def _crash(si: int, sv: str = "4", inside: bool = True, y: int = 2020) -> dict[str, Any]:
    return {"si": si, "sv": sv, "la": inside, "y": y, "coll": LEFT, "lt": "A", "cause": ""}


def _corner(number: int, crashes: int, few: bool = False) -> dict[str, Any]:
    held = {
        "c": number,
        "si": number,
        "n": f"{number}th Street / Main Street",
        "lat": 37.1 + number / 1000,
        "lon": -122.1,
        "o": crashes,
        "w": f"{crashes} pedestrian crashes recorded in 2015–2026, where a similar intersection"
        " would usually have about 0.4 over those years. Hard to explain by chance.",
    }
    return held | ({"f": True} if few else {})


def _map(
    corners: list[dict[str, Any]], crashes: list[dict[str, Any]], years: Any = "2015–2026"
) -> str:
    held = {"DATA": crashes, "UNUSUAL": {"y": years, "c": corners}, "CHANGED": []}
    return "<script>" + "".join(f"const {k}={json.dumps(v)};" for k, v in held.items())


class _Sample:
    id = "sample"
    name = "Sampletown"
    routes = ()


CITY: Any = _Sample()


class _Alone:
    cities = (CITY,)
    guide = None  # so no page to link the police reports to
    methods = None
    repo = None


SITE: Any = _Alone()


def _list(page: str) -> str:
    assert (html := site._walking_list(SITE, CITY, walking_corners.read(page), False))
    return html


def test_totals_are_those_inside_the_city_with_fatal_and_serious_apart() -> None:
    crashes = [_crash(1, "1"), _crash(1, "2"), _crash(1, "2"), _crash(2), _crash(2, "1", False)]
    held = walking_corners.read(_map([], crashes))
    assert (held.crashes, held.fatal, held.serious) == (4, 1, 2)
    said = site._walking_total(held, (2015, 2026))
    assert "They recorded <b>4</b> pedestrian injury crashes, 1 fatal and 2 serious." in said
    assert "Police recorded <b>4</b>" in site._walking_total(held, None)
    assert walking_corners.how_bad(0, 0) == ""


def test_a_crash_just_outside_the_outline_is_drawn_but_not_counted() -> None:
    # Mountain View's and San Francisco's maps draw a few crashes recorded just past the
    # outline, for an intersection inside it. They made the map's count differ from the
    # page's, and the page then left out how many were fatal and serious.
    past = {**_crash(1, "2"), "eg": True}
    held = walking_corners.read(_map([], [_crash(1, "1"), _crash(2), past]))
    assert (held.crashes, held.fatal, held.serious) == (2, 1, 0)


def test_the_city_s_totals_are_the_map_s_own_count_where_it_gives_one() -> None:
    # The map also draws crashes just past the outline, so its own count is the one to use.
    drawn = _map([], [_crash(1, "1"), _crash(2)])
    held = walking_corners.read(drawn + 'const TOWN={"":1,"1":1,"2":3,"4":5};')
    assert (held.crashes, held.fatal, held.serious) == (10, 1, 3)
    none = walking_corners.read(drawn + "const TOWN={};")
    assert (none.crashes, none.fatal, none.serious) == (0, 0, 0)
    assert walking_corners.read(drawn + "const TOWN=null;").crashes == 2


def test_no_crashes_is_said_and_unreadable_crashes_are_not_taken_for_none() -> None:
    for none in ([], [_crash(1, inside=False)]):
        held = walking_corners.read(_map([], none, years=0))
        assert held.crashes == 0
        assert "They recorded no pedestrian injury crashes.</p>" in site._walking_total(
            held, (2015, 2026)
        )
    unread = walking_corners.read("<script>const UNUSUAL=null;</script>")
    assert unread.crashes is None and site._walking_total(unread, (2015, 2026)) == ""


def test_what_the_map_says_first_is_said_once() -> None:
    # With a list, with nothing on it, and in a city whose intersections are not ranked.
    for page in (
        _map([_corner(1, 5)], [_crash(1)] * 5),
        _map([], [_crash(1)]),
        _map([], [_crash(1)], years=0),
    ):
        held = walking_corners.read(page + 'const REPORTING=["Few & far.","Told."];')
        part = site._walking_list(SITE, CITY, held, False, {None, "Told."})
        assert part.count("Few &amp; far.") == 1 and "Told." not in part
        silent = site._walking_list(SITE, CITY, held, False, set(held.notes))
        assert "Few" not in silent and not re.search(r"<p[^>]*>\s*</p>", silent)


@needs_node
def test_two_corners_that_share_five_places_open_apart() -> None:
    near: list[dict[str, Any]] = [{**LISTED, "si": n, "c": n, "n": name, "lat": 34.05, "lon": lon}
            for n, name, lon in ((1, "First", -118.05), (2, "Second", -118.049999))]  # fmt: skip
    for corner in near:
        link = site._walking_address(Corner(crashes=2, fatal=0, serious=0, words="", usual="", few=False,
            beyond_chance=False, number=1, name="", lat=corner["lat"], lon=corner["lon"]))  # fmt: skip
        assert _opened(link[link.index("?") :], walk=True, corners=near)["said"].startswith(
            corner["n"]
        )


@needs_node
def test_a_link_to_a_list_with_no_button_leaves_the_chosen_list_showing() -> None:
    """The page's switch (``city.js``) at #unusual, for a city whose biking list is empty."""
    script = (
        """
const el=(id,list)=>({id,hidden:false,dataset:{list},at:{},setAttribute(k,v){this.at[k]=v},
  addEventListener(){},scrollIntoView(){this.seen=true}});
const L={unusual:el("list-unusual"),model:el("list-model"),walking:el("list-walking")};
const B=[el("","model"),el("","walking")],T={"":null};
for(const k in L){L[k].closest=s=>s===".toplist"?L[k]:null;T["list-"+k]=L[k];T[k]={...el(k),closest:s=>s===".toplist"?L[k]:null};}
const bar={hidden:true,querySelectorAll:()=>B};
globalThis.document={querySelector:()=>({querySelector:()=>bar}),addEventListener(){},
  getElementById:id=>T[id]};
globalThis.addEventListener=()=>{};globalThis.location={hash:HASH};
"""
        + (Path(site.__file__).parent / "city.js").read_text()
        + ";console.log(JSON.stringify([L.unusual.hidden,L.model.hidden,L.walking.hidden]))"
    )

    def hidden(address: str) -> list[bool]:
        text = f"const HASH={json.dumps(address)};" + script
        out = subprocess.run([str(NODE), "-"], input=text, capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        return json.loads(out.stdout)

    assert hidden("#unusual") == [False, False, True]
    assert hidden("#walking") == [False, True, False]


@needs_node
def test_a_link_into_a_closed_fold_opens_it() -> None:
    """The warning at the top of a city page links to the years it means, in a fold."""
    script = (
        """
const fold={open:false},at={closest:s=>s==="details:not([open])"&&!fold.open?fold:null,
  scrollIntoView(){this.seen=true}};
globalThis.document={querySelector:()=>null,addEventListener(){},
  getElementById:id=>id==="reporting"?at:null};
globalThis.addEventListener=()=>{};globalThis.location={hash:HASH};
"""
        + (Path(site.__file__).parent / "city.js").read_text()
        + ";console.log(JSON.stringify([fold.open,!!at.seen]))"
    )
    for address, opened in (("#reporting", True), ("#routes", False), ("", False)):
        text = f"const HASH={json.dumps(address)};" + script
        out = subprocess.run([str(NODE), "-"], input=text, capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        assert json.loads(out.stdout) == [opened, opened]


def test_a_corner_says_why_and_counts_only_the_list_s_years() -> None:
    crashes = [_crash(1, "1"), *[_crash(1)] * 4, *[_crash(1, "1", y=2012)] * 3]
    part = _list(_map([_corner(1, 5)], crashes))
    assert "5 pedestrian crashes, 1 fatal, where similar corners average about 0.4." in part
    assert "The driver was turning left in all 5." in part
    assert "how drivers turn left across the crosswalk" in part
    assert "crash-map-walking.html?view=unusual&amp;corner=37.101000,-122.100000" in part
    assert "bike crash" not in part


def test_corners_on_two_crashes_are_folded_and_get_no_suggestion() -> None:
    corners = [_corner(1, 5), _corner(2, 2, few=True), _corner(3, 2, few=True)]
    part = _list(_map(corners, [_crash(1)] * 5 + [_crash(2)] * 2 + [_crash(3)] * 2))
    table, fold = part.split('<details class="fold">')[:2]
    assert table.count("Why here:") == 1 and fold.count("Why here:") == 2
    assert "Show ranks 2 to 3" in fold and "Worth looking at" not in fold
    assert "Of the 3 on this list, 2 have only 2 pedestrian crashes, too few to be sure" in table


def test_a_long_list_is_cut_as_the_biking_one_is() -> None:
    corners = [_corner(n, 5) for n in range(1, 15)]
    part = _list(_map(corners, [_crash(n) for n in range(1, 15) for _ in range(5)]))
    assert part.count("Why here:") == site.STANDOUT_FOLD
    assert "Show ranks 6 to 10" in part and "See all 14 on the walking map" in part


def test_a_city_with_too_few_crashes_says_so_and_ranks_nothing() -> None:
    held = walking_corners.read(_map([], [_crash(1)] * 9, years=0))
    assert not held.ranked
    part = site._walking_list(SITE, CITY, held, False)
    assert "too few pedestrian crashes" in part and "<table" not in part
    assert "crash-map-walking.html" in part
    empty = _list(_map([], [_crash(1)] * 9))
    assert "No intersection in the city has more pedestrian crashes" in empty


def test_a_changed_street_is_said() -> None:
    page = _map([_corner(1, 5)], [_crash(1)] * 5)
    note = {"lat": 37.101, "lon": -122.1, "n": "1th Street / Main Street", "s": "noted", "t": "x"}
    assert site.STREET_CHANGED not in _list(page)
    changed = page.replace("const CHANGED=[]", f"const CHANGED={json.dumps([note])}")
    # Its dated words, or that there is one where the map has none.
    assert '<span class="sub change-note">x</span>' in _list(changed)
    assert site.STREET_CHANGED in _list(changed.replace('"t": "x"', '"t": ""'))
    assert "Every intersection shown here has a street change on record." in _list(changed)


def test_the_switch_offers_only_lists_that_are_there() -> None:
    def buttons(*args: Any) -> list[str]:
        return re.findall(r'data-list="(\w+)"', site._top_lists(SITE, *args))

    assert buttons("S", "R", False) == ["unusual", "model"]
    assert buttons("S", "R", False, "W") == ["unusual", "walking", "model"]
    assert buttons("S", "R", False, "W", True) == ["walking", "unusual", "model"]
    assert buttons("S", "R", True, "W") == ["walking", "model"]
    assert buttons("S", "R", True) == buttons("", "", False, "W") == []
    # The one line of an empty biking list stays, whichever list is chosen.
    assert "S" in site._top_lists(SITE, "S", "R", True, "W").split("</div>")[1]


def test_the_home_page_covers_walking_where_the_cities_have_walking_maps(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton"
    _ranking(CORNERS[:2]).to_csv(folder / "ranking" / "intersection_ranking.csv", index=False)
    built = site.load(config, tmp_path)
    city = next(c for c in built.cities if c.id == "exampleton")
    alone = site.Site(**{**vars(built), "cities": [city]})

    def row(home: str) -> str:
        found = re.search(r'<tr><th scope="row"><a href="exampleton/.*?</tr>', home)
        assert found is not None
        return found[0]

    def tasks(home: str) -> list[dict[str, str]]:
        found = re.search(r'id="city-answers">(.*?)</script>', home, re.S)
        assert found is not None
        answers: list[dict[str, str]] = json.loads(found[1])["exampleton"]
        return answers

    before = site.home_page(alone)
    assert "edestrian crash" not in before and "Walking</a>" not in row(before)
    assert ">Map</a>" in row(before) and "h2" not in tasks(before)[0]

    walking = folder / "exampleton-crash-map-walking.html"
    walking.write_text(_map([_corner(1, 5), _corner(2, 2, few=True)], [_crash(1)] * 5))
    home = site.home_page(alone)
    assert "<b>5</b><span>pedestrian crashes" in home and '<th scope="col" class="n">Pede' in home
    assert '<th colspan="7"' in home and site.IN_BOTH[1:] in home
    assert f'href="exampleton/{site.WALKING_MAP}"' in row(home)
    assert 'href="exampleton/index.html#walking"' in row(home)
    crashes, listed = tasks(home)[:2]
    assert " and 5 pedestrian crashes recorded by police" in crashes["t"]
    assert crashes["h2"] == f"exampleton/{site.WALKING_MAP}"
    assert listed["h2"] == "exampleton/index.html#walking"
    # The dots count both, and the note under the map says which crashes are in both.
    rows = [{"lat": 37.1, "lon": -122.1, "la": 1}]
    (folder / "exampleton-crash-map.html").write_text(
        f"<html><body><script>const DATA={json.dumps(rows)};</script></body></html>"
    )
    home = site.home_page(alone)
    data = re.search(r'id="bay-dots">(.*?)</script>', home, re.S)
    assert data is not None
    [dot] = json.loads(data[1])
    assert dot["w"] == 5 and dot["t"] == dot["n"] + 5
    assert f"sized by its bike and pedestrian crashes together ({site.IN_BOTH}). Pick" in home
    kept = walking.read_text()
    walking.unlink()
    assert "sized by its bike crashes. Pick one" in site.home_page(alone)
    walking.write_text(kept)
    # The one on two crashes is not among those with stronger evidence.
    assert " for biking and 1 for walking with stronger evidence" in listed["t"]

    # Too few to rank: its map, and no list to link to.
    walking.write_text(_map([], [_crash(1)] * 5, years=None))
    few = site.home_page(alone)
    assert f'href="exampleton/{site.WALKING_MAP}"' in row(few) and "#walking" not in row(few)
    assert "h2" not in tasks(few)[1]

    # A total of some of the cities is not given as if it were all of them.
    some = site.home_page(built)
    assert len(built.cities) > 1 and "<span>pedestrian crashes" not in some
    assert "No walking map yet" in some
    assert " count bike and pedestrian" in home and " count bike and pedestrian" not in some
    assert f"1 of the {len(built.cities)} cities also has a count of pedestrian crashes" in some

    # A walking list is offered where there is no biking one.
    walking.write_text(_map([_corner(1, 5)], [_crash(1)] * 5))
    (folder / "ranking" / "intersection_ranking.csv").unlink()
    listed = tasks(site.home_page(alone))[1]
    assert listed["t"].startswith("1 intersection for walking with stronger evidence")
    assert listed["h"] == "exampleton/index.html#walking" and "h2" not in listed


def test_the_home_page_gives_a_walking_example_beside_the_biking_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(site, "reporting_caution", lambda city: None)
    monkeypatch.setattr(corner_pages, "by_place", lambda *_: {})

    def said(corner: dict[str, Any], **changes: Any) -> str:
        held = walking_corners.read(_map([corner], [_crash(1)] * 5))
        assert held is not None and held.corners
        top = dataclasses.replace(held.corners[0], **changes)
        return site._walking_finding(
            SITE, [CITY], {CITY.id: dataclasses.replace(held, corners=(top,))}
        )

    corner = _corner(1, 5)
    one = said(corner, beyond_chance=True, few=False, changed=False)
    assert one.startswith('<p class="example"><b>Walking, for example:</b> police recorded 5 pedes')
    assert "Similar intersections average about" in one and "crash-map-walking.html?" in one
    # Never one that could be chance, has too few crashes, or whose street has changed.
    assert not said(corner, beyond_chance=False, few=False, changed=False)
    assert not said(corner, beyond_chance=True, few=True, changed=False)
    assert not said(corner, beyond_chance=True, few=False, changed=True)
    assert site._walking_finding(SITE, [CITY], {}) == ""
    monkeypatch.setattr(site, "reporting_caution", lambda city: "Some are missing.")
    assert not said(corner, beyond_chance=True, few=False, changed=False)


def test_a_built_city_page_with_and_without_a_walking_map(tmp_path: Path) -> None:
    plain = (_city(tmp_path / "plain", CORNERS[:2]) / "index.html").read_text()
    assert "pedestrian injury" not in plain and "Biking:" not in plain and "Walking:" not in plain

    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton"
    _ranking(CORNERS[:2]).to_csv(folder / "ranking" / "intersection_ranking.csv", index=False)
    rides = [{"si": None, "y": 2020, "sv": "2", "la": True}] * 13
    shell = "<html><head></head><body>map{}<script>const BWHERE={};</script></body></html>"
    (folder / "exampleton-crash-map.html").write_text(
        shell.format(f"<script>const DATA={json.dumps(rides)};</script>", '"biking"')
    )
    (folder / "exampleton-crash-map-walking.html").write_text(
        shell.format(
            _map([_corner(1, 5)], [_crash(1, "1")] + [_crash(1)] * 4) + "</script>", '"walking"'
        )
    )
    site.build(site.load(config, tmp_path), tmp_path / "site", thumbnails=False)
    built = tmp_path / "site" / "exampleton"
    page = (built / "index.html").read_text()
    assert "<b>13</b> bike injury crashes" in page and "13 serious" in page
    assert "They recorded <b>5</b> pedestrian injury crashes, 1 fatal." in page
    assert site.IN_BOTH in page
    assert page.index('id="list-walking"') < page.index('id="list-model"')
    assert "Biking: risky intersections" in page
    assert "walking" in _Page(page).ids
    assert (built / site.WALKING_MAP).is_file()
    # A button for each map, named as on the home page, in the crash map's section alone.
    assert (
        '<p class="buttons map-buttons"><a class="button" href="crash-map.html">Open the'
        f' biking map</a><a class="button" href="{site.WALKING_MAP}">Open the walking map</a></p>'
    ) in page
    assert "a cyclist or a person walking that police recorded" in page
    assert "Open the crash map</a>" not in page and "lead-actions" not in page
    # The walking estimate counts shops and bus stops, so they are credited where it is used.
    credits = (tmp_path / "site" / "credits" / "index.html").read_text()
    assert site.OSM_WALKING in page and "Streets, shops and bus stops ©" in credits
    assert "shops and bus stops ©" not in plain


def _walkers(
    tmp_path: Path,
    walking: list[tuple[int, int, bool]],
    published: str = "",
    line: Mapping[int, list[str]] | None = None,
) -> Path:
    """The built city with corners 1 to 14, the first five on its risky list, and a walking
    list of the corners in ``walking`` (corner, crashes, too few). Those in ``line`` are on
    the city line, with the cities across it."""
    line = line or {}
    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton"
    names = [(n, f"{n}th Street / Main Street", 1, 3 - n / 10, 0.1) for n in range(1, 15)]
    ranked = _ranking(names)
    ranked["on_city_line"] = [n in line for n, *_ in names]
    ranked["shared_with"] = ["; ".join(line.get(n, [])) for n, *_ in names]
    ranked.to_csv(folder / "ranking" / "intersection_ranking.csv", index=False)
    span = {"a": "2015-01", "b": "2026-06"}
    change = [37.013, -122.013, "2021-05", None, "New signal", "https://example.org/s"]
    places = [{"i": n, "lat": 37 + n / 1000, "lon": -122 - n / 1000} for n in range(1, 15)]

    def page(crashes: list[dict[str, Any]], mode: str, corners: str = "") -> str:
        held = {"DATA": crashes, "TIMELINE": span, "EVENTS": [change], "SITES": places}
        said = "".join(f"const {k}={json.dumps(v)};" for k, v in held.items())
        return (
            f"<html><head></head><body>map<script>{said}{corners}const BWHERE="
            f'"{mode}";</script></body></html>'
        )

    rides = [_crash(12) | {"ym": "Mar 2018"}, _crash(1, "2") | {"ym": "Mar 2019"}]
    # Eleven more away from any corner: the sample city's summary counts 13.
    rides += [_crash(0) | {"si": None, "lat": 0.0, "lon": 0.0, "ym": "Mar 2020"}] * 11
    (folder / "exampleton-crash-map.html").write_text(page(rides, "biking"))
    crashes = [_crash(n) | {"ym": "Jun 2020"} for n, count, _ in walking for _ in range(count)]
    listed = [
        _corner(place, count, few)
        | {
            "si": n,
            "n": f"{n}th Street / Main Street",
            "lat": 37 + n / 1000,
            "lon": -122 - n / 1000,
        }
        | ({"l": line[n]} if n in line else {})
        for place, (n, count, few) in enumerate(walking, start=1)
    ]
    held = f"const UNUSUAL={json.dumps({'y': '2015–2026', 'c': listed})};const CHANGED=[];"
    (folder / "exampleton-crash-map-walking.html").write_text(page(crashes, "walking", held))
    (config.parent / site.PUBLISHED_CORNERS).write_text(published)
    site.build(site.load(config, tmp_path), tmp_path / "site", thumbnails=False)
    return tmp_path / "site" / "exampleton"


def test_a_corner_page_covers_walking_and_biking(tmp_path: Path) -> None:
    built = _walkers(tmp_path, [(1, 6, False), (12, 5, False), (13, 4, False), (14, 2, True)])
    pages = {p.parent.name: p.read_text() for p in built.glob("corner/*/index.html")}
    # The five risky corners, and the two walking ones past them; not the one on 2 crashes.
    assert set(pages) == {f"{n}th-street-main-street" for n in (*range(1, 6), 12, 13)}

    both = pages["1th-street-main-street"]
    assert both.index("<h2>Biking</h2>") < both.index("<h2>Walking</h2>")
    assert (
        "In Exampleton, this intersection is #1 among risky intersections for biking and #1"
        " among intersections with more pedestrian crashes than similar ones.</p>"
    ) in both
    assert "<title>1th Street / Main Street, Exampleton: walking and biking crashes | " in both
    assert "Pedestrian crashes at this intersection by year: 2020: 6" in both
    assert "Bike crashes at this intersection by year: 2019: 1" in both
    assert "<li>The driver was turning left: all 6." in both
    assert "is in both counts, so don't add them together" in both

    walk = pages["12th-street-main-street"]
    assert walk.index("<h2>Walking</h2>") < walk.index("<h2>Biking</h2>")
    assert "<title>12th Street / Main Street, Exampleton: pedestrian crashes | " in walk
    assert '<meta name="description" content="5 pedestrian crashes recorded in 2015–2026' in walk
    assert "1 bike crash on record since 2015." in walk
    assert "It is not on Exampleton's biking lists." in walk
    assert 'crash-map-walking.html?view=unusual&amp;corner=37.012000,-122.012000"' in walk
    assert "no longer" not in walk
    assert corner_pages._licensed(site.OSM_WALKING) in walk

    quiet = pages["13th-street-main-street"]
    assert "No bike crash is on record here." in quiet
    assert quiet.count("</strong> New signal") == 1  # on both maps, said once

    biking = pages["2th-street-main-street"]
    assert "<title>2th Street / Main Street, Exampleton | " in biking
    assert "It is not on Exampleton's list of intersections with more pedestrian" in biking

    rows = (built / "index.html").read_text().split('id="list-walking"')[1]
    assert 'href="corner/12th-street-main-street/index.html">Page for this' in rows
    assert "corner/14th-street" not in rows


def test_a_corner_on_the_city_line_says_the_same_for_walking_and_biking(tmp_path: Path) -> None:
    lists = [(1, 6, False), (2, 5, False), (3, 5, False), (12, 4, False)]
    built = _walkers(tmp_path, lists, line={1: [], 2: ["Westfield"], 12: []})
    tag = r'<span class="tag line">([^<]*)</span>'
    said = {1: "On the city boundary", 2: "On the boundary with Westfield", 3: None}
    for n, words in said.items():  # each on both lists
        page = (built / "corner" / f"{n}th-street-main-street" / "index.html").read_text()
        assert re.findall(tag, page) == ([words] * 2 if words else [])
    alone = (built / "corner" / "12th-street-main-street" / "index.html").read_text()
    assert re.findall(tag, alone) == ["On the city boundary"]
    rows = (built / "index.html").read_text().split('id="list-walking"')[1].split("</section>")[0]
    assert re.findall(tag, rows) == [said[1], said[2], "On the city boundary"]


def test_a_neighbour_s_walking_list_gives_the_corner_s_rank_there(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Across:
        id, name = "westfield", "Westfield"

    corner = _corner(1, 9) | {"l": ["Westfield"]}
    held = walking_corners.read(_map([corner], []))
    theirs = walking_corners.read(_map([_corner(4, 9), corner | {"c": 5}], []))

    class Pair:
        cities = (CITY, Across())

    pair: Any = Pair()
    monkeypatch.setattr(site, "on_foot", lambda city: theirs if city.id == "westfield" else held)
    assert "Westfield (#5 there)" in site.walking_line_note(pair, CITY, held.corners[0])


def test_walking_corners_past_the_fold_are_linked_together(tmp_path: Path) -> None:
    built = _walkers(tmp_path, [(n, 20 - n, False) for n in range(1, 13)], line={11: ["Westfield"]})
    page = (built / "index.html").read_text()
    more = page.split("more-pages")[1].split("</details>")[0]
    assert "Pages for 2 more intersections on this list" in more
    assert re.findall(r">#(\d+) ", more) == ["11", "12"]
    on_line, inside = re.findall(r"<li>(.*?)</li>", more)
    assert "On the boundary with Westfield" in on_line and "tag line" not in inside


def test_a_published_walking_page_is_kept(tmp_path: Path) -> None:
    """Off the walking list, or down to too few crashes to get a page of its own."""
    had = "exampleton/corner/12th-street-main-street\nexampleton/corner/14th-street-main-street\n"
    built = _walkers(tmp_path, [(13, 4, False), (14, 2, True)], had)
    gone = (built / "corner" / "12th-street-main-street" / "index.html").read_text()
    assert "This intersection is no longer on Exampleton's lists" in gone
    assert "The page stays here because its address may have been shared." in gone
    assert "No pedestrian crash is on record here." in gone
    few = (built / "corner" / "14th-street-main-street" / "index.html").read_text()
    assert "#2 among intersections with more pedestrian crashes" in few
    assert "no longer" not in few and "Worth looking at" not in few


def test_a_corner_only_the_walking_ranking_has_is_found_once_published(tmp_path: Path) -> None:
    table = _ranking([(20, "Oak Street / Main Street", 1, 1.0, 0.1)])
    folder = tmp_path / "ranking"
    folder.mkdir()
    table.assign(streets="Elm Street / Main Street", latitude=37.5).to_csv(
        folder / "intersection_ranking.csv", index=False
    )
    table.to_csv(folder / "intersection_ranking_walking.csv", index=False)
    city: Any = type("C", (), {"id": "c", "name": "C", "files": "c", "folder": tmp_path})()
    found = corner_pages._slugs(city)
    tag = corner_pages._at(37.02, -122.02)
    assert found[f"oak-street-main-street-{tag}"]["name"] == "Oak Street / Main Street"
    assert found["elm-street-main-street"]["lat"] == 37.5


def test_a_corner_on_more_than_one_list_says_so_once(monkeypatch: pytest.MonkeyPatch) -> None:
    def corner(n: int, name: str, lat: float) -> Any:
        return SimpleNamespace(number=n, name=name, lat=lat, lon=-122.0, few=False)

    # The stand-outs: A and B in the table, C in the fold.
    names = {"A / B": 37.1, "B / C": 37.2, "C / D": 37.3}
    table = pd.DataFrame(
        {"n": [1, 2, 3], "streets": list(names), "latitude": list(names.values())}
    ).assign(longitude=-122.0)
    monkeypatch.setattr(site, "standout_page", lambda city: (table[:2], table[2:]))
    monkeypatch.setattr(site, "numbered", lambda held: [(int(r.n), r) for _, r in held.iterrows()])
    monkeypatch.setattr(site, "risky_reach", lambda city: 20)
    risky = [{"c": 1, "n": "A / B", "lat": 37.1, "lon": -122.0}]
    risky += [{"c": n, "n": f"{n} / X", "lat": 38 + n / 100, "lon": -122.0} for n in range(2, 12)]
    risky.append({"c": 12, "n": "B / C", "lat": 37.2, "lon": -122.0})
    monkeypatch.setattr(site, "corners", lambda city, n=5: risky)
    foot = SimpleNamespace(corners=[corner(1, "C / D", 37.3), corner(2, "A / B", 37.1)], risky=())
    monkeypatch.setattr(site, "on_foot", lambda city: foot)

    def said(walking_first: bool) -> dict[tuple[str, int], str]:
        found = site._other_lists(CITY, walking_first)
        return {at: re.sub("<[^>]+>", "", note) for at, note in found.items()}

    assert said(False) == {
        ("unusual", 1): "Also second for walking and first on the risky list.",
        ("unusual", 2): "Also 12th on the risky list.",
        # In the biking list's fold, but in the walking list's table: said there.
        ("walking", 1): "Also third for biking.",
    }
    assert said(True)["walking", 2] == "Also first for biking and first on the risky list."
    # The same streets somewhere else are another intersection.
    risky[0]["lat"] = 37.4
    assert said(False)["unusual", 1] == "Also second for walking."
    assert [site._nth(n) for n in (10, 11, 21, 22, 113)] == [
        "tenth",
        "11th",
        "21st",
        "22nd",
        "113th",
    ]


def test_the_mode_with_more_fatal_and_serious_crashes_leads(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (page := tmp_path / "map.html").write_text("")
    monkeypatch.setattr(site, "found", lambda city, name: page)
    monkeypatch.setattr(walking_corners, "severities", lambda text: (90, 1, 5))
    for fatal, serious, leads in ((0, 6, False), (3, 4, True), (0, 0, False)):
        foot = SimpleNamespace(fatal=fatal, serious=serious)
        monkeypatch.setattr(site, "on_foot", lambda city, foot=foot: foot)
        assert site.walking_leads(CITY) is leads
    monkeypatch.setattr(site, "on_foot", lambda city: None)
    assert not site.walking_leads(CITY)


def _risky(number: int) -> dict[str, Any]:
    return {
        "c": number,
        "n": f"{number}th Street / Main Street",
        "lat": 37.1 + number / 1000,
        "lon": -122.1,
        "o": 9,
        "w": "Major roads meet. Recorded in 2015–2026: 9 pedestrian crashes and 5 car-only"
        " crashes. Our estimate for this intersection: about 7.5 pedestrian crashes per 10 years.",
    }


def test_the_walking_risky_list_has_the_biking_lists_form() -> None:
    ranked = [_risky(n) for n in range(1, 8)]
    page = _map([], []) + f"const RANKED={json.dumps(ranked)};"
    changed = {k: ranked[1][k] for k in ("lat", "lon", "n")} | {"s": "noted", "t": "Changed: X."}
    page = page.replace("const CHANGED=[]", f"const CHANGED={json.dumps([changed])}")
    held = walking_corners.read(page)
    at = (ranked[0]["lat"], ranked[0]["lon"])
    schooled = {at: {True: "On foot.", False: "By bike."}}
    part = site._walking_risky(SITE, CITY, held, False, dict, {}, schooled)
    first, rest = part.split('<details class="fold">')
    assert first.count("about&nbsp;7.5") == site.TOP and rest.count("about&nbsp;7.5") == 2
    assert "Show ranks 6 to 7" in rest
    # The model's estimate is in its own column, and a mode's own students are said.
    assert "Our estimate" not in part and "9 pedestrian crashes and 5 car-only" in first
    assert "On foot." in first and "By bike." not in part
    assert first.count("Changed: X.") == 1
    # The first is unchanged, so there is no earlier one to pass over.
    assert "The first without one" not in part
    # Below the fifth, the count alone.
    assert rest.count("Why here:</b> 9 pedestrian crashes in 2015–2026.") == 2
    assert "Worth looking at" not in part
    # Said above the lists, for all of them.
    assert why_here.UNSUGGESTED not in part
    assert site._lists_lead(SITE, part).count(why_here.UNSUGGESTED) == 1
    assert site._lists_lead(SITE, "<p>None.</p>") == ""
    assert "view=risk&amp;corner=37.101000,-122.100000" in first
    assert "bike" not in re.sub("<[^>]+>", "", part)


def test_a_risky_row_says_what_its_crashes_share(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(site, "_across", lambda city, corner: None)
    risky = _risky(1) | {"si": 1, "o": 5}
    dark = [_crash(1) | {"lt": "D"}] * 5

    def part(crashes: list[dict[str, Any]]) -> str:
        page = _map([], crashes) + f"const RANKED={json.dumps([risky])};"
        return site._walking_risky(SITE, CITY, walking_corners.read(page), False, dict)

    said = part(dark)
    assert "All 5 were after dark; " in said
    assert "Worth looking at:</b> lighting" in said
    assert why_here.UNSUGGESTED not in said
    # Not from a map whose crashes there are not the ones counted.
    assert "after dark" not in part(dark[:4])


def test_the_risky_lists_go_in_the_stand_outs_order() -> None:
    def order(**more: Any) -> list[str]:
        return re.findall(
            r'data-list="([\w-]+)"', site._top_lists(SITE, "S", "R", False, "W", **more)
        )

    assert order(risky_walking="Q") == ["unusual", "walking", "model", "model-walking"]
    assert order(walking_first=True, risky_walking="Q") == [
        "walking", "unusual", "model-walking", "model",
    ]  # fmt: skip


def test_a_page_with_no_intersection_listed_does_not_ask_about_the_lists(tmp_path: Path) -> None:
    from test_site import _outputs

    held = site.load(_outputs(tmp_path), tmp_path)
    city = next(c for c in held.cities if c.id == "plainville")  # it has no biking ranking
    (city.folder / f"{city.files}-{site.WALKING_MAP}").write_text(
        _map([], [_crash(1)] * 5, years=None)
    )
    page = site.city_page(held, city, False)
    assert "too few pedestrian crashes" in page and '<h2 id="meeting">' in page
    assert 'id="asks"' not in page and "Places to look first" not in page
    ranked = next(c for c in held.cities if c.id == "exampleton")
    assert 'id="asks"' in site.city_page(held, ranked, False)
