"""The crash map of a made-up place whose records say less than California's.

No directions, movements, fault, ages, causes or exact dates: a crash is a dot, and what the
place does not record is left out of the page.  Every crash and street here is invented.
"""

from __future__ import annotations

import json
import re
from dataclasses import replace
from importlib import resources
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import LineString, Point, box
from test_movement_page import CONFIG, NODE, STREET, _crash, _node

from bike_safety_ca.report import crashes as crash_tables
from bike_safety_ca.report import movement
from bike_safety_ca.report.places import CALIFORNIA, RECORDS, Place
from crash_corners import CHILD, UNKNOWN_AGE, standard
from crash_corners.languages import ANY

CRS = "EPSG:32611"
X, Y = 403_089.6, 3_768_197.1  # the middle of the stand-in browser's window
PLACE = Place(
    credit="crash records: the made-up Office of Roads",
    short_credit="Crash records: made up.",
    records=frozenset({"light", "spot", "control"}),
    severity={"1": "fatal", "2": "serious injury", "5": "injury, how bad not stated"},
    names=ANY,
    feet=False,
    drives_on_left=True,
    named_by_corner=True,
)
WANTED = "Turning across a cyclist"


def _streets() -> gpd.GeoDataFrame:
    def way(i: int, name: str, nodes: list[int], points: list[tuple[float, float]]) -> dict:
        line = LineString([(X + x, Y + y) for x, y in points])
        return {
            "osm_id": i,
            "highway": "secondary",
            "name": name,
            "lanes": None,
            "oneway": None,
            "node_ids": json.dumps(nodes),
            "geometry": line,
        }

    return gpd.GeoDataFrame(
        [
            way(1, "Långa gatan", [1, 2, 3], [(-200, 0), (0, 0), (200, 0)]),
            way(2, "Kirkkokatu", [4, 2, 5], [(0, -200), (0, 0), (0, 200)]),
        ],
        crs=CRS,
    )


def _tables() -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """Five crashes: three at the corner, two of one kind; one mid-block; one of cars alone."""
    rows: list[dict[str, Any]] = [
        {"severity": "injury", "month": 6, "type_label": WANTED, "light": "dark, lit"},
        {"severity": "serious", "month": 7, "type_label": WANTED},
        {"severity": "fatal", "month": 8, "crash_type": "head-on", "control": "traffic lights"},
        {"severity": "injury", "street": "Långa gatan", "spot": "cycle path"},
        {"severity": "injury", "month": 11, "bicycle": False},
    ]
    at = [(1, 1), (-1, 2), (2, -1), (-120, 0), (0, 0)]
    table = pd.DataFrame(rows)
    table["crash_id"] = [f"c{i}" for i in range(len(rows))]
    table["year"] = 2019
    table["bicycle"] = table["bicycle"].astype("boolean").fillna(True)
    table["pedestrian"] = False
    table = table.reindex(columns=[*standard.CRASH_COLUMNS, *standard.CRASH_OPTIONAL])
    crashes = gpd.GeoDataFrame(
        table.astype(standard.CRASH_COLUMNS | standard.CRASH_OPTIONAL),
        geometry=[Point(X + x, Y + y) for x, y in at],
        crs=CRS,
    )
    kinds = [(c, k) for c in table.crash_id for k in ("bicycle", "car or truck")]
    parties = (
        pd.DataFrame(kinds, columns=["crash_id", "kind"])
        .reindex(columns=list(standard.PARTY_COLUMNS))
        .astype(standard.PARTY_COLUMNS)
    )
    standard.check(crashes, parties)
    return crashes, parties


def _built(out: Path, place: Place) -> str:
    crashes, parties = _tables()
    config = replace(CONFIG, city="Madeup", first_year=2018)
    movement.build(
        crash_tables.from_standard(crashes, parties, config.child_max_age),
        parties,
        _streets(),
        config,
        out,
        area=box(X - 300, Y - 300, X + 300, Y + 300),
        margin_m=400,
        location=place,
    )
    return out.read_text()


@pytest.fixture(scope="module")
def page(tmp_path_factory: pytest.TempPathFactory) -> str:
    return _built(tmp_path_factory.mktemp("place") / "map.html", PLACE)


def _data(page: str, name: str = "DATA") -> Any:
    found = re.search(rf"const {name}=(.*?);const ", page)
    assert found
    return json.loads(found[1])


def test_the_table_is_what_the_ranking_counts() -> None:
    crashes, parties = _tables()
    kept = crash_tables.from_standard(crashes, parties, 18, box(X - 50, Y - 50, X + 50, Y + 50))
    assert kept.group.tolist()[:4] == [UNKNOWN_AGE] * 4 and len(kept) == 5
    assert kept.in_city.tolist() == [True, True, True, False, True]


def test_a_crash_carries_what_the_place_says_and_no_more(page: str) -> None:
    rows = _data(page)
    assert [r["ym"] for r in rows] == ["Jun 2019", "Jul 2019", "Aug 2019", "2019"]
    assert [r["sv"] for r in rows] == ["5", "2", "1", "5"]
    assert [r["pk"] for r in rows] == [WANTED, WANTED, "head-on", ""]
    assert all(r["fit"] is None and not r["ws"] and "w" not in r for r in rows)
    assert [r["st"] for r in rows] == ["Kirkkokatu / Långa gatan"] * 3 + ["Långa gatan"]
    assert rows[2]["ct"] == "traffic lights" and rows[3]["sp"] == "cycle path"
    assert rows[3]["cs"] == ["Långa gatan"] and len({r["si"] for r in rows[:3]}) == 1
    assert ", records to November 2019" in page and "imperial:false" in page


def test_nothing_on_the_page_speaks_of_what_is_not_recorded(page: str) -> None:
    shown = page[page.index("<header>") : page.index("<script>")]
    for word in (
        "Other party",
        "Wrong side",
        "Side of road",
        "Cyclists <select",
        "school commute hours only",
    ):
        assert word not in shown
    assert not re.search(r"/\*[?!/][a-z]", page)
    assert 'id="howto"' not in page and "Side of road, by street" not in page


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_the_page_runs_at_every_zoom(page: str) -> None:
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    found = _node(
        script,
        "const out={};for(const z of [14,15,18]){T_.view(z);out[z]=[T_.count(),T_.panel(),T_.key()];}"
        "out.pop=DATA.map(r=>T_.text(popup(r)));out.dot=diagram(DATA[0]).html;"
        "console.log(JSON.stringify(out));",
    )
    said = " ".join(" ".join(found[z]) for z in ("14", "15", "18")) + " ".join(found["pop"])
    for word in (
        "diagram",
        "direction",
        "fault",
        "against traffic",
        "oncoming traffic",
        "police:",
        "feet",
        "undefined",
    ):
        assert word not in said, word
    assert "Most common kinds of crash" in found["14"][1] and WANTED in found["14"][1]
    assert "Jun 2019, hour not stated" in found["pop"][0]
    assert "injury, how bad not stated" in found["pop"][0]
    assert "Traffic control: traffic lights." in found["pop"][2]
    assert "Part of the road: cycle path." in found["pop"][3]
    assert "<path" not in found["dot"]


@pytest.mark.skipif(NODE is None, reason="needs node")
@pytest.mark.parametrize("deaths", [True, False])
def test_a_place_may_record_deaths_alone_or_no_severity(tmp_path: Path, deaths: bool) -> None:
    place = replace(PLACE, severity={"1": "fatal"} if deaths else {})
    page = _built(tmp_path / "map.html", place)
    assert [r["sv"] for r in _data(page)] == ["", "", "1" if deaths else "", ""]
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    found = _node(
        script,
        "const out={};for(const z of [14,15,18]){T_.view(z);T_.count();out[z]=T_.panel()+T_.key();}"
        "const here=DATA.filter(r=>r.si!==null);out.pop=DATA.map(r=>T_.text(popup(r)));"
        "out.site=T_.text(sitePopup(SITE[here[0].si],here));out.one=T_.text(sitePopup(SITE[here[0].si],[here[2]]));"
        "out.time=T_.text(timeline(here,TIMELINE,sevc,edge));"
        "out.colors=[sevc(''),sevc('2'),sevc('1')];console.log(JSON.stringify(out));",
    )
    said = json.dumps(found, ensure_ascii=False).lower()
    for word in ("injur", "serious", "worst", "severity", "not recorded", "undefined"):
        assert word not in said, word
    assert (
        ("black dot: someone died here" in found["18"]) == ("someone died" in found["14"]) == deaths
    )
    assert [("Someone died" in pop) for pop in found["pop"]] == [False, False, deaths, False]
    assert ("Someone died in 1 of them" in found["site"]) == deaths
    assert ("Someone died" in found["one"]) == ("Black: someone died" in found["time"]) == deaths
    plain, other, died = found["colors"]
    assert plain == other and (died != plain) == deaths


@pytest.mark.skipif(NODE is None, reason="needs node")
@pytest.mark.parametrize("missing", sorted(RECORDS))
def test_the_page_runs_with_any_one_thing_not_recorded(missing: str) -> None:
    place = replace(CALIFORNIA, records=RECORDS - {missing})
    page = movement.page(
        [_crash(sp="cycle path", ct="lights")],
        {key: [] for key in "MTLSP"},
        [],
        CONFIG,
        (34.05, -118.05),
        location=place,
    )
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    pop = _node(
        script,
        "for(const z of [14,15,18]){T_.view(z);T_.panel();T_.key();}"
        "console.log(JSON.stringify(T_.text(popup(DATA[0]))));",
    )
    said = {
        "directions": "northbound",
        "cause": "Improper turning",
        "spot": "cycle path",
        "control": "lights",
    }
    assert {name: word in pop for name, word in said.items()} == {
        name: name != missing for name in said
    }


@pytest.mark.skipif(NODE is None, reason="needs node")
@pytest.mark.parametrize("calm", [True, False])
def test_a_phone_draws_fewer_marks_zoomed_out(calm: bool) -> None:
    # 100 intersections with one crash and one with two; 100 crashes mid-block, one a death.
    # They are spread over the window, so that a closer look holds fewer of them.
    spread = [{"lat": 34.05, "lon": -118.09 + 0.0008 * i} for i in range(101)]
    sites = [{"i": i, "n": f"Corner {i}", **spread[i]} for i in range(101)]
    rows = [_crash(si=i, sv="", k=f"a{i}", **spread[i]) for i in [*range(101), 100]]
    rows += [_crash(si=None, sv="1" if i == 0 else "", k=f"b{i}", **spread[i]) for i in range(100)]
    rows[-101]["sv"] = "1"  # one of the two at the last corner
    place = replace(PLACE, severity={"1": "fatal"}, calm=calm)
    page = movement.page(
        rows, {k: [] for k in "MTLSP"}, [], CONFIG, (34.05, -118.05), sites, location=place
    )
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    found = _node(
        script,
        "const out=[],sz=T_.map.getSize();for(const [x,z] of [[390,14],[1200,14],[390,15]]){"
        "T_.map._size={...sz,x};T_.view(z);"
        "out.push([layer.getLayers().filter(m=>m.of).length,T_.text(byId('panel').innerHTML)]);}"
        "T_.map._size={...sz,x:390};const upTo=e=>{T_.map._b={...T_.map._b,e};draw();out.push([typeof calmed!=='undefined'&&calmed]);};"
        "T_.view(14);const w=T_.map._b.w;for(const n of [101,70,50,70,101])upTo(w+.01+.0008*n);"
        "const big=layer.getLayers().filter(m=>m.of&&m.of.i===100)[0];"
        "out.push([big.o.fillColor===sevc(''),layer.getLayers().some(m=>m.o.radius===3&&m.o.fillColor===sevc('1'))]);"
        "console.log(JSON.stringify(out));",
    )
    assert found.pop() == [True, True]  # its circle keeps its color, with a black dot in it
    # Judged by the marks in the window, with some room before it switches back.
    assert [c for (c,) in found[3:]] == ([True, True, False, False, True] if calm else [False] * 5)
    found = found[:3]
    drawn = [n for n, _ in found]
    assert drawn[1] == 201 and drawn[2] >= 201  # wide, and closer in: all of them
    assert drawn[0] == (2 if calm else 201)
    said = "Only intersections with 2 or more crashes, and crashes where someone died, are drawn"
    assert [said in text for _, text in found] == [calm, False, False]
    assert all("202" in text for _, text in found)  # the counts are of every crash
    # ML-02: the key says what is left out only while it is, on paper and at any width.
    # ML-03: the recorded crashes under a model's view keep the black dot of a death.
    key = _node(
        script,
        "const sz=T_.map.getSize(),out=[],says=()=>out.push(T_.key().includes('or more crashes, and'));"
        "T_.map._size={...sz,x:390};T_.view(14);says();byId('area').selectedOptions=[{text:'x'}];toPrint();says();fromPrint();says();"
        "T_.map._size={...sz,x:1200};draw();says();makeOv();"
        "const black=ovCrash.getLayers().filter(m=>m.o.fillColor===sevc('1'));"
        "out.push(black.length,black.some(m=>m.o.radius===2.5));console.log(JSON.stringify(out));",
    )
    assert key == [calm, False, calm, False, 2, True]


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_the_top_corners_are_drawn_first_at_every_width() -> None:
    spread = [{"lat": 34.05, "lon": -118.09 + 0.002 * i} for i in range(12)]
    ranked = [{"r": i + 1, "c": i + 1, "n": f"C{i}", "w": "why", **spread[i]} for i in range(12)]
    page = movement.page(
        [_crash(k="a", **spread[0])],
        {k: [] for k in "MTLSP"},
        [],
        CONFIG,
        (34.05, -118.05),
        ranked=ranked,
        location=replace(PLACE),
    )
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    found = _node(
        script,
        "const out=[],sz=T_.map.getSize(),n=()=>[...rkAt.values()].filter(c=>rkLayer.getLayers().includes(c)).length;"
        "byId('view').value='risk';swap();"
        "for(const [x,z] of [[390,14],[1200,14],[390,15],[390,14]]){T_.map._size={...sz,x};T_.view(z);draw();out.push(n());}"
        "T_.ids.allrk.onclick();out.push(n(),state().some(([k])=>k==='all'));"
        "console.log(JSON.stringify(out));",
    )
    assert found == [10, 10, 12, 10, 12, True]  # all of them from the neighborhood view in
    # An address with the twelfth's pop-up open, zoomed out: its circle is there under it.
    held = _node(
        "T_.map._size={x:390,y:600};location.search='?view=risk&corner=34.05000,-118.06800';"
        "location.hash='#34.05,-118.05,14';",
        script,
        "const out=[],n=()=>[...rkAt.values()].filter(c=>rkLayer.getLayers().includes(c)).length;"
        "const has=()=>rkLayer.getLayers().includes(rkAt.get(CK));out.push(HASHED,CAME,level(),n(),has());"
        "draw();out.push(n(),has());"
        # MTT-01: closing it, with nothing else moved, puts its circle away again.
        "T_.map.closePopup();setTimeout(()=>{out.push(n());draw();out.push(n());"
        "console.log(JSON.stringify(out));},5);",
    )
    assert held == [True, True, 0, 11, True, 11, True, 10, 10]
    # MTT-02: All, chosen here, is still in the address among the recorded crashes, which is
    # what the page in the other language is opened with; back here it draws all of them.
    address = _node(
        "T_.map._size={x:390,y:600};location.search='?view=risk&all=1';",
        script,
        "byId('view').value='crashes';swap();draw();"
        "console.log(JSON.stringify(state().map(p=>p.join('=')).join('&')));",
    )
    assert address == "all=1"
    again = _node(
        f"T_.map._size={{x:390,y:600}};location.search='?{address}';",
        script,
        "byId('view').value='risk';swap();T_.view(14);draw();console.log(JSON.stringify("
        "[...rkAt.values()].filter(c=>rkLayer.getLayers().includes(c)).length));",
    )
    assert again == 12


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_one_press_shows_every_corner_and_its_marks_on_map_list_and_paper() -> None:
    spread = [{"lat": 34.05, "lon": -118.09 + 0.002 * i} for i in range(14)]
    odd = [
        {"c": i + 1, "n": f"U{i}", "o": 5, "t": 1.0, "x": 2.0, "v": True, "w": "why", **spread[i]}
        for i in range(12)
    ]
    # One changed corner among the first ten, one after them, and one still watched, on no list.
    changed = [
        {"s": s, "t": "Changed", "m": "2020-01", "n": f"U{i}", **spread[i]}
        for i, s in ((0, "noted"), (11, "noted"), (13, "watching"))
    ]

    def script(n: int) -> str:
        page = movement.page(
            [_crash(k="a", **spread[0])],
            {k: [] for k in "MTLSP"},
            [],
            CONFIG,
            (34.05, -118.05),
            unusual={"y": "2015-2024", "c": odd[:n]},
            changed=changed if n > 11 else [],
            location=PLACE,
        )
        return page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]

    look = (
        "const n=()=>unAll.filter(c=>unLayer.getLayers().includes(c)).length,out=[],"
        "say=()=>out.push([n(),ticks.length,T_.text(byId('panel').innerHTML),T_.text(fewLine()),"
        "T_.text(byId('count').textContent),T_.text(markKey(true))]);"
        "byId('view').value='unusual';swap();T_.view(14);draw();"
    )
    short, every, again, paper = _node(
        script(12),
        look + "say();T_.ids.allun.onclick();say();T_.ids.allun.onclick();say();"
        "inPrint=true;draw();say();console.log(JSON.stringify(out));",
    )
    assert short[:2] == [10, 1] and every[:2] == [12, 2] and again == short
    assert "show the top 10 of 12 intersections" in short[2] and "U11" not in short[2]
    assert "Show all 12 on the map and in the list" in short[2] and "Show all 12" in short[3]
    assert (
        short[4].startswith("top 10 of 12") and "still watching (0 of 1, at the top 10)" in short[5]
    )
    assert "The map shows all 12 intersections" in every[2] and "U11" in every[2]
    assert "Show only the top 10" in every[2] and "Show only the top 10" in every[3]
    assert every[4].startswith("12 intersections") and "still watching (1)" in every[5]
    # Paper has what the screen has, and says how many of how many.
    assert paper[0] == 10 and "show the top 10 of 12 intersections" in paper[2]
    assert "more, on the map" not in paper[2] and "Show all" not in paper[2]
    # MTT-03: zoomed in, every corner is drawn, and on paper too though its map is zoomed out.
    # Where the framing still stands, paper is framed on the first ten and draws those.
    fit = (
        "T_.map.fitBounds=(p,o)=>{T_.map.setView([34.05,-118.05],Math.min(o.maxZoom,14));};"
        "T_.map.latLngToContainerPoint=()=>({x:T_.map.getSize().x/2,y:T_.map.getSize().y/2});"
        "byId('area').selectedOptions=[{text:'x'}];fitOdd();draw();"
        "const go=()=>{say();toPrint();out.push(map.getZoom());say();fromPrint();say();};"
    )
    for zoom, drawn in ((14, 10), (16, 12)):
        screen, at, sheet, after = _node(
            "location.search='?view=unusual';",
            script(12),
            look + fit + f"T_.view({zoom});draw();go();console.log(JSON.stringify(out));",
        )
        assert [screen[0], sheet[0], after[0]] == [drawn] * 3, zoom
        assert at == 14 and after[2] == screen[2]
        assert ("the top 10 of 12" in sheet[2]) == (drawn == 10)
        assert ("and 2 more, on the map." in sheet[2]) == (drawn == 12)
    # Ten or fewer: all of them, with nothing to press.
    ((drawn, _, panel, line, count, _),) = _node(
        script(10), look + "say();console.log(JSON.stringify(out));"
    )
    assert (drawn, line) == (10, "") and "Show" not in panel and count.startswith("10 inter")


def test_without_directions_a_corner_shares_its_kind_of_crash() -> None:
    rows = [{"si": 1, "pk": WANTED}, {"si": 1, "pk": WANTED}, {"si": 1, "pk": ""}]
    assert movement.shared(rows, 1, directed=False) == [2, 3, WANTED]


def _full() -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """The same tables with everything filled in, though the place says it is not recorded."""
    crashes, parties = _tables()
    filled: dict[str, Any] = {"age_min": 9, "age_max": 9, "at_fault": True, "movement": "wrong way"}
    return crashes.assign(cause="Wrong side of road"), parties.assign(**filled).astype(
        standard.PARTY_COLUMNS
    )


def test_what_a_place_does_not_record_stays_out_though_its_table_has_it() -> None:
    crashes, parties = _full()
    drawn = crash_tables.from_standard(crashes, parties, 18).assign(commute=True)
    assert CHILD in set(drawn.group)
    place = replace(PLACE, wrong_side_causes=frozenset({"Wrong side of road"}))
    for row in movement.crash_rows(drawn, parties, _streets(), 18, location=place):
        assert not any(row[k] for k in ("wc", "wu", "ws", "child", "adult", "com"))
        assert row["cause"] != "Wrong side of road"
        assert all((p["m"], p["f"], p["a"]) == ("-", False, "") for p in row["p"])


def test_a_crash_with_no_year_is_left_out_and_not_guessed() -> None:
    crashes, parties = _tables()
    crashes.loc[0, ["year", "month"]] = pd.NA
    standard.check(crashes, parties)
    drawn = crash_tables.from_standard(crashes, parties, 18)
    assert drawn.crash_id.tolist() == ["c1", "c2", "c3", "c4"]
    assert len(movement.crash_rows(drawn, parties, _streets(), 18, location=PLACE)) == 3
    with pytest.raises(ValueError, match="1 crashes have no year"):
        movement.crash_rows(crashes.assign(group=UNKNOWN_AGE), parties, _streets(), 18)


def test_the_key_the_print_line_and_the_search_follow_the_records() -> None:
    def script(place: Place) -> str:
        page = movement.page(
            [_crash()], {k: [] for k in "MTLSP"}, [], CONFIG, (34.05, -118.05), location=place
        )
        return page[page.rindex("<script>") :]

    whole, less = (
        script(CALIFORNIA),
        script(replace(CALIFORNIA, records=RECORDS - {"fault", "ages"}, feet=False)),
    )
    for words in (
        "dot on the tail: at fault",
        '"dot on the tail","at fault"',
        "Cited, not the cyclist",
        "at fault with the cause",
        '"cyclists of all ages"',
        "} miles (${far",
    ):
        assert words in whole and words not in less, words


def test_a_place_cannot_be_drawn_wrongly() -> None:
    with pytest.raises(ValueError, match="4 or 8 compass points"):
        replace(CALIFORNIA, compass_points=16)
    with pytest.raises(ValueError, match="weather"):
        replace(CALIFORNIA, records=RECORDS | {"weather"})
    with pytest.raises(ValueError, match="severity key"):
        replace(CALIFORNIA, severity={"9": "worse"})


def test_a_mark_without_its_pair_is_refused() -> None:
    assert movement.for_place("a/*?fault*/b/*/fault*//*!fault*/c/*/fault*/", CALIFORNIA) == "ab"
    with pytest.raises(ValueError, match="no pair"):
        movement.for_place("a/*?fault*/b", CALIFORNIA)


def test_an_optional_column_must_be_text() -> None:
    crashes, parties = _tables()
    with pytest.raises(ValueError, match="spot"):
        standard.check(crashes.assign(spot=1), parties)


def test_circles_laid_again_under_an_open_pop_up_keep_their_order() -> None:
    # On a phone, All chosen with the fifth's pop-up open: its circle stays, so those drawn
    # under it go to the back, the lowest last.
    spread = [{"lat": 34.05, "lon": -118.09 + 0.002 * i} for i in range(12)]
    ranked = [{"r": i + 1, "c": i + 1, "n": f"C{i}", "w": "why", **spread[i]} for i in range(12)]
    page = movement.page(
        [_crash(k="a", **spread[0])],
        {k: [] for k in "MTLSP"},
        [],
        CONFIG,
        (34.05, -118.05),
        ranked=ranked,
        location=replace(PLACE, calm=True),
    )
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    found = _node(
        script,
        "T_.map._size={x:390,y:600};T_.set('view','risk');T_.view(12);circleOf.get(5).openPopup();draw();"
        "T_.backs=0;for(const c of rkAt.values())c.back=0;everyOne=true;draw();"
        "console.log(JSON.stringify([...rkAt.values()].map(c=>[rankAt.get(c.corner).c,c.back])));",
    )
    assert found == [[n, max(0, n - 5)] for n in range(12, 0, -1)]


@pytest.mark.parametrize("view", ["risk", "unusual"])
def test_a_link_to_a_corner_past_the_first_ten_shows_it_in_its_place(view: str) -> None:
    # On a phone that draws the first ten: the corner named is under them, with its number,
    # from the start; closed, it goes.
    spread = [{"lat": 34.05, "lon": -118.05 + 0.0001 * i, "n": f"C{i}"} for i in range(30)]
    odd = {"b": 3, "e": 0.8, "v": True, "w": "."}
    page = movement.page(
        [_crash(k="a", lat=34.05, lon=-118.05)],
        {k: [] for k in "MTLSP"},
        [],
        CONFIG,
        (34.05, -118.05),
        ranked=[{"r": i + 1, "c": i + 1, "w": "why", **k} for i, k in enumerate(spread)],
        unusual={
            "y": "",
            "c": [{**odd, "c": i + 1, "x": 30 - i, **k} for i, k in enumerate(spread)],
        },
        location=replace(PLACE, calm=True),
    )
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    found = _node(
        "T_.map._size={x:390,y:600};",
        f'location.search="?view={view}&corner=34.05000,-118.04890";'
        'location.hash="#34.05,-118.05,12";',
        script,
        "const g=risk()?rkLayer:unLayer,ns=risk()?rankAt:unBy,order=()=>g._items.filter(c=>c.corner).map(c=>ns.get(c.corner).c),"
        "nums=()=>(risk()?rkNums:unNums)._items.flatMap(m=>m.o.icon.html.replace(/<[^>]+>/g,'').split(',').map(Number)).sort((a,b)=>a-b);"
        "const out=[few(),order(),nums()];T_.map.closePopup();"
        "setTimeout(()=>{out.push(order(),nums());console.log(JSON.stringify(out));},5);",
    )
    first = list(range(1, 11))
    assert found == [True, [12, *first[::-1]], [*first, 12], first[::-1], first]


@pytest.mark.parametrize("view", ["risk", "unusual"])
def test_of_two_corners_at_one_place_only_the_one_opened_is_added_to_the_first_ten(
    view: str,
) -> None:
    # Number 25 is at number 1's place to five decimals. The first ten leave it out until its own
    # pop-up is opened, and 1's pop-up does not bring it.
    spread = [{"lat": 34.05 + 0.0003 * i, "lon": -118.05, "n": f"C{i}"} for i in range(1, 31)]
    spread[24]["lat"] = 34.050301
    odd = {"b": 3, "e": 0.8, "v": True, "w": "."}
    page = movement.page(
        [_crash(k="a", lat=34.05, lon=-118.05)],
        {k: [] for k in "MTLSP"},
        [],
        CONFIG,
        (34.05, -118.05),
        ranked=[{"r": i, "c": i, "w": "why", **k} for i, k in enumerate(spread, 1)],
        unusual={
            "y": "",
            "c": [{**odd, "c": i, "x": 31 - i, **k} for i, k in enumerate(spread, 1)],
        },
        location=replace(PLACE, calm=True),
    )
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    found = _node(
        script,
        f"T_.map._size={{x:390,y:600}};T_.set('view','{view}');T_.view(12);"
        "const g=risk()?rkLayer:unLayer,of=risk()?circleOf:unOf,later=f=>new Promise(r=>setTimeout(()=>{f();r();},5)),out=[],"
        "say=()=>out.push([g._items.filter(c=>c.corner).map(c=>c.rank),"
        "(risk()?rkNums:unNums)._items.flatMap(m=>m.o.icon.html.replace(/<[^>]+>/g,'').split(',').map(Number)).sort((a,b)=>a-b)]);"
        "(async()=>{say();for(const n of [1,25]){reach(of.get(n));of.get(n).openPopup();say();draw();say();T_.map.closePopup();await later(say);}"
        "console.log(JSON.stringify(out));})();",
    )
    first = [list(range(10, 0, -1)), list(range(1, 11))]
    added = [[25, *first[0]], [*first[1], 25]]
    assert found == [first, first, first, first, added, added, first]


def test_an_experimental_place_says_so_over_the_map_and_in_its_titles() -> None:
    template = resources.files("bike_safety_ca.report").joinpath("movement_map.html").read_text()
    plain = movement.for_place(template, CALIFORNIA)
    assert "xperimental" not in plain and "trial" not in plain
    place = replace(CALIFORNIA, experimental=True)
    tried = movement.for_place(template, place)
    assert tried.index('class="trial"') < tried.index("<header>")
    assert "<title>Experimental: bike crashes, " in tried
    assert tried.count('"Experimental: "+titled()') == 2  # the browser's tab and the printed sheet
    assert "What still needs checking" not in tried
    page = movement.page(
        [_crash()],
        {key: [] for key in "MTLSP"},
        [],
        CONFIG,
        (34.05, -118.05),
        location=replace(place, experimental_page="https://example.org/tried?a=1&b=2"),
    )
    assert 'href="https://example.org/tried?a=1&amp;b=2"' in page


def test_a_place_that_records_no_light_says_nothing_of_the_dark() -> None:
    template = resources.files("bike_safety_ca.report").joinpath("movement_map.html").read_text()
    records = RECORDS - {"light", "directions"}
    less = movement.for_place(template, replace(CALIFORNIA, records=records))
    assert '<input type="checkbox" id="dk" hidden disabled>' in less
    for words in ("after dark only</label>", '<th class="n">Dark</th>', "which were after dark"):
        assert words in template and words not in less, words
    # The key of the diagrams, and the list of crashes where injuries are not recorded either.
    drawn = movement.for_place(template, replace(CALIFORNIA, records=RECORDS - {"light"}))
    for words in ('"ring round the dot","after dark"', "ring: after dark"):
        assert words in template and words not in drawn, words
    deaths = replace(CALIFORNIA, records=records, severity={"1": "fatal"})
    assert 'tip("Light",TIPS.light)' not in movement.for_place(template, deaths)


@pytest.mark.skipif(NODE is None, reason="needs node")
@pytest.mark.parametrize(("box_id", "missing"), [("dk", "light"), ("com", "commute")])
def test_an_address_cannot_filter_by_what_the_place_does_not_record(
    box_id: str, missing: str
) -> None:
    def shown(records: frozenset[str], asked: str) -> int:
        page = movement.page(
            [_crash(lt="", com=False)],
            {key: [] for key in "MTLSP"},
            [],
            CONFIG,
            (34.05, -118.05),
            location=replace(CALIFORNIA, records=records),
        )
        script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
        return _node(
            f"location.search='{asked}';",
            script,
            "console.log(JSON.stringify(DATA.filter(r=>keep(r)).length));",
        )

    less = RECORDS - {missing}
    assert [shown(less, asked) for asked in ("", f"?{box_id}=1")] == [1, 1]
    assert shown(RECORDS, f"?{box_id}=1") == 0  # where it is recorded, the filter applies


@pytest.mark.skipif(NODE is None, reason="needs node")
@pytest.mark.parametrize("feet", [True, False])
def test_the_table_of_streets_to_study_is_in_the_places_units(feet: bool) -> None:
    page = movement.page(
        [_crash()],
        {key: [] for key in "MTLSP"},
        [],
        CONFIG,
        (34.05, -118.05),
        study=[STREET],
        location=replace(CALIFORNIA, feet=feet),
    )
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    table = _node(script, "console.log(JSON.stringify(studyTable()));")
    assert ('<th scope="col">Miles (km)</th>' in table) == feet
    assert ('<th scope="col">Km</th>' in table) != feet
    km = f"{STREET['km']:.1f}"
    assert (f"({km})</td>" in table) == feet and (f"<td>{km}</td>" in table) != feet
