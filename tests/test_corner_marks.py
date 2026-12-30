"""An intersection's marks among the collision diagrams, on the crash map page itself.

Crashes alike are one mark with their count, a busy intersection counts the crashes it does
not draw, and an intersection with more drawings than the zoom has room for waits as a
numbered circle.  A map with no directions writes what repeats beside the circle.  The page's
script runs in node against the stand-in browser of ``test_movement_page``, on made-up
crashes; the tests skip where node is missing.
"""

from __future__ import annotations

import re
from dataclasses import replace
from importlib.resources import files
from typing import Any

import pytest
from test_movement_page import (
    AWAY,
    CORNER,
    LAYERS,
    NODE,
    RANKED,
    UNUSUAL,
    _bike,
    _car,
    _crash,
    _node,
    _page_script,
)

from bike_safety_ca.report import movement, walking
from bike_safety_ca.report.places import CALIFORNIA

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

# What a scenario reads back: the marks with a pop-up, the intersection's groups, the open
# pop-up, and a click on one of a pop-up's links.
HELP = (
    "const marks_=()=>T_.crashes().map(m=>({of:m.of===SITE[7]?'corner':DATA.indexOf(m.of),"
    "rs:m.rs?m.rs.map(r=>DATA.indexOf(r)):null,title:m.o.title,icon:m.o.icon.html,"
    'tip:(m.o.icon.html.match(/ data-hover="1" data-tip="([^"]*)"/)||[])[1],'
    'name:(m.o.icon.html.match(/ role="img" aria-label="([^"]*)"/)||[])[1]}));'
    "const groups_=()=>(GROUPS.get(7)||[]).map(g=>g.t+g.n).join(' ');"
    "const said_=()=>{const p=T_.map._popup;return p&&p.open?T_.text(String(p.said)):null;};"
    "const click_=(q,d)=>T_.doc.click.forEach(f=>f({detail:1,preventDefault(){},"
    "target:{closest:s=>s===q?{dataset:d}:null}}));"
    "const lines_=()=>layer.getLayers().filter(m=>m.o.icon&&/^says/.test(m.o.icon.className||''))"
    ".map(m=>({side:m.o.icon.className,at:m.at,says:T_.text(m.o.icon.html.replace(/<\\/div>/g,' | ')),"
    "anchor:m.o.icon.iconAnchor,size:m.o.icon.iconSize}));"
)


def hook(**record: Any) -> dict[str, Any]:
    """A right hook at the intersection."""
    return _crash(si=7, **record)


def other(i: int, **record: Any) -> dict[str, Any]:
    """One of twelve crashes at the intersection that are each drawn in their own way."""
    b = (0, 90, 180, 270)[i % 4]
    parties = (
        [_bike("B", b), _car("E", (b + 180) % 360)],
        [_bike("B", b), _car("B", (b + 90) % 360)],
        [_bike("B", (b + 90) % 360), _car("D", (b + 90) % 360)],
    )[i // 4]
    return _crash(si=7, p=parties, pk=f"kind {i}", k=f"o{i}", **record)


def _page(rows: list[dict[str, Any]], *scenario: str, before: str = "", **kw: Any) -> Any:
    return _node(before, _page_script(rows, sites=[CORNER], **kw), HELP, *scenario)


def test_crashes_alike_are_one_mark_with_their_count() -> None:
    rows = [
        hook(k="a", y=2020, ym="May 2020"),
        hook(k="b", y=2021, ym="Jun 2021", sv="2"),
        hook(k="c"),
        other(0),
        AWAY,
    ]
    found = _page(
        rows,
        "T_.view(18);const out={marks:marks_(),groups:groups_(),count:T_.count()};"
        "layer.getLayers().find(m=>m.many).openPopup();out.like=said_();"
        'out.links=String(T_.map._popup.said).match(/data-one="\\d+"/g);'
        "click_('a[data-one]',{one:'2'});out.one=said_();out.url=T_.url;"
        "const p=T_.map._popup.at,q=drawnAt(DATA[2]);out.at=[p[0]??p.lat,p[1]??p.lng];out.q=[q.lat,q.lon];"
        "console.log(JSON.stringify(out));",
    )
    assert found["groups"] == "d3 d1"
    # Three marks for five crashes; every crash is still counted.
    assert [(m["of"], m["rs"]) for m in found["marks"]] == [(3, None), (1, [1, 2, 0]), (4, None)]
    assert found["count"].startswith("5 bike crashes match the filters")
    # The mark of the three: their count, in the color of the worst injury among them.
    three = found["marks"][1]
    assert three["title"] == "A / B: 3 crashes drawn as one"
    assert 'fill="--sev2"' in three["icon"] and ">3</text>" in three["icon"]
    assert "<text" not in found["marks"][0]["icon"]
    # Its pop-up says why they are one, and leads to each: the newest first.
    assert found["like"].startswith("3 crashes like this A / B, 2020–2022 The cyclist was going")
    assert "so they are drawn once. Choose a crash for its details." in found["like"]
    assert found["like"].endswith("Mar 2022, 8 am Jun 2021, 8 am May 2020, 8 am")
    assert found["links"] == ['data-one="2"', 'data-one="1"', 'data-one="0"']
    # One chosen: its own pop-up, where the three are drawn, and the address names it.
    assert found["one"].startswith("Main Street Mar 2022, 8 am")
    assert "crash=c" in found["url"]
    assert found["at"] == pytest.approx(found["q"])


def test_the_arrows_are_drawn_from_the_middle_of_the_intersection() -> None:
    """The arrows of an intersection's drawings are one small picture at its middle, and each
    dot is placed from the same point.  Left in a line of text, a picture one pixel high sits
    on the line's baseline: Chrome drew every arrow 12 pixels below its dot (seen 2026-12-27).
    So the picture is a block."""
    found = _page(
        [hook(k="a"), hook(k="b"), other(0), AWAY],
        "T_.view(18);console.log(JSON.stringify(layer.getLayers().map(m=>m.o.icon)"
        ".filter(i=>i&&i.iconSize&&i.iconSize[0]===0).map(i=>[i.iconAnchor,i.html.slice(0,48)])));",
    )
    assert found == [[[0, 0], '<svg width="1" height="1" style="display:block">']]


def test_a_busy_intersection_counts_what_it_does_not_draw() -> None:
    rows = [hook(k="a"), hook(k="b"), *[other(i) for i in range(6)], AWAY]
    found = _page(
        rows,
        "T_.view(18);const out={marks:marks_(),groups:groups_(),count:T_.count()};"
        "layer.getLayers().find(m=>m.many&&m.rs.length===6).openPopup();out.more=said_();"
        "click_('a[data-faint]',{faint:'7'});out.shown=groups_();out.then=said_();"
        'out.faint=layer.getLayers().filter(m=>m.o.icon&&/opacity="\\.7"/.test(m.o.icon.html)).length;'
        "click_('a[data-one]',{one:'4'});out.one=said_();"
        "const p=T_.map._popup.at,q=drawnAt(DATA[4]);out.at=[p[0]??p.lat,p[1]??p.lng];out.q=[q.lat,q.lon];"
        "T_.view(15);T_.view(18);out.back=groups_();"
        "console.log(JSON.stringify(out));",
    )
    # Eight crashes in seven drawings, one of them repeated: that one and a count of the rest.
    assert found["groups"] == "d2 m6"
    count = found["marks"][0]
    assert count["rs"] == [2, 3, 4, 5, 6, 7]
    # Under the mouse the count says how many and why, in short, and what a click does, at
    # once and in the box of a term's meaning.  (It was the browser's own title, "A / B: 6
    # more crashes not drawn", which takes a second to show and gave no reason; the pop-up
    # says why in full.)  The mark is named by the intersection and the same words.
    assert "title" not in count
    assert count["tip"] == (
        "6 more crashes here are not drawn, for room: only the diagrams that repeat most "
        "are drawn. Click to list them."
    )
    assert count["name"] == "A / B: " + count["tip"]
    # The other marks keep the browser's title, and no such box.
    assert [("tip" in m, "title" in m) for m in found["marks"][1:]] == [(False, True)] * 2
    assert ">+6</text>" in count["icon"] and "<rect" in count["icon"]  # a dashed box
    assert found["count"].startswith("9 bike crashes match the filters")
    assert found["more"].startswith(
        "6 more crashes here are not drawn 6 left out for room. At a busy intersection only "
        "the diagrams that repeat most are drawn, 5 at most. Show them faintly Choose a crash for its details."
    )
    assert found["more"].count("Mar 2022, 8 am : kind") == 6
    # Asked for, the six are drawn faint; the pop-up stays, with the way back.
    assert found["shown"] == "d2 m6 f1 f1 f1 f1 f1 f1" and found["faint"] == 6
    assert "Hide them again" in found["then"] and "Show them faintly" not in found["then"]
    # One of them chosen from the list: its pop-up at its own faint drawing.
    assert found["one"].startswith("Main Street Mar 2022, 8 am")
    assert found["at"] == pytest.approx(found["q"])
    assert found["q"] != pytest.approx([34.05, -118.05], abs=1e-4)
    # Leaving the diagrams puts the faint drawings away.
    assert found["back"] == "d2 m6"


def test_a_count_of_both_kinds_says_how_many_of_each_under_the_mouse() -> None:
    # Six drawings left out for room and two crashes that cannot be drawn, in one count.
    rows = [
        hook(k="a"),
        hook(k="b"),
        *[other(i) for i in range(6)],
        hook(k="none", p=[_bike("B", None), _car("D", 0)]),  # type: ignore[arg-type]
        hook(k="unmet", fit="nomeet"),
    ]
    found = _page(rows, "T_.view(18);console.log(JSON.stringify({m:marks_(),g:groups_()}));")
    assert found["g"] == "d2 m8"
    assert found["m"][0]["tip"] == (
        "8 more crashes here are not drawn: 6 left out for room, 2 that cannot be drawn. "
        "Click to list them."
    )


def test_a_count_s_words_show_under_the_mouse_and_go_when_its_pop_up_opens() -> None:
    """The page's box for a term's meaning serves a mark too.  A mark's own picture carries
    the words; the mouse over any part of it or the keyboard's focus on the mark shows them.
    A click opens the mark's pop-up, so the words go, and stay away until the mouse has left
    the mark; they go when the map moves under them.  A term's meaning still opens on a
    click, as a touch screen needs."""
    found = _page(
        [hook(k="a"), AWAY],
        "{const box_=T_.ids.tip,fire=(n,e)=>T_.doc[n].forEach(f=>f({type:n,...e}));"
        "const box={dataset:{tip:'Why',hover:'1'},contains(e){return e===part;},"
        "getBoundingClientRect(){return {left:10,top:10,right:30,bottom:30};}};"
        "const part={closest:q=>q==='[data-tip]'?box:null};"
        "const mark={closest:()=>null,keys:true,matches(q){return q===':focus-visible'&&this.keys;},"
        "querySelector:q=>q===':scope>[data-hover]'?box:null};"
        "const term={dataset:{tip:'Meaning'},getBoundingClientRect:box.getBoundingClientRect};"
        "const word={closest:q=>q==='[data-tip]'?term:null};"
        "const out={};const now=()=>box_.hidden?null:box_.textContent;"
        "fire('mouseover',{target:part});out.over=now();"
        "fire('click',{target:part});out.click=now();"
        "fire('mouseout',{target:part,relatedTarget:part});fire('mouseover',{target:part});"
        "out.within=now();"
        "fire('mouseout',{target:part,relatedTarget:null});fire('mouseover',{target:part});"
        "out.back=now();"
        "T_.map._on.zoomstart.filter(f=>/hide\\(\\)/.test(f)).forEach(f=>f());out.moved=now();"
        "fire('focusin',{target:mark});out.focus=now();"
        "T_.map._on.popupopen.filter(f=>/hide\\(\\)/.test(f)).forEach(f=>f());out.opened=now();"
        "mark.keys=false;fire('focusin',{target:mark});out.tapped=now();"
        "fire('focusin',{target:{closest:()=>null,matches:()=>true,querySelector:()=>null}});"
        "out.plain=now();"
        "fire('click',{target:word});out.term=now();fire('click',{target:word});out.shut=now();"
        "console.log(JSON.stringify(out));}",
    )
    assert found == {
        "over": "Why",
        "click": None,
        "within": None,
        "back": "Why",
        "moved": None,
        "focus": "Why",
        "opened": None,
        "tapped": None,  # the focus a tap or the page itself gives a mark shows nothing
        "plain": None,
        "term": "Meaning",
        "shut": None,
    }


def test_crashes_that_cannot_be_drawn_are_one_count_in_the_middle() -> None:
    rows = [
        hook(k="a"),
        hook(k="none", p=[_bike("B", None), _car("D", 0)]),  # type: ignore[arg-type]
        hook(k="unmet", fit="nomeet"),
    ]
    found = _page(
        rows,
        "T_.view(18);const out={marks:marks_(),groups:groups_()};"
        "layer.getLayers().find(m=>m.many).openPopup();out.more=said_();"
        "console.log(JSON.stringify(out));",
    )
    assert found["groups"] == "d1 m2"
    count = found["marks"][0]
    assert count["tip"] == (  # the hover text: see the busy intersection's test
        "2 crashes here cannot be drawn: the report gives no direction for the cyclist, or "
        "the movements do not meet. Click to list them."
    )
    assert ">2</text>" in count["icon"] and "<rect" in count["icon"]
    assert found["more"].startswith(
        "2 crashes here are not drawn 2 cannot be drawn. The report gives no direction for the "
        "cyclist, or the movements as reported do not meet. Choose a crash for its details."
    )
    assert "left out for room" not in found["more"]


def test_one_crash_that_cannot_be_drawn_is_a_count_too() -> None:
    """CDP-03: beside a crash that is drawn, the one crash that cannot be is the dashed box
    with a 1 and its reason, not a dot that reads as a drawing without its arrows.  Its list
    and a shared link still reach the crash."""
    rows = [hook(k="a"), hook(k="unmet", fit="nomeet", y=2021, ym="Jun 2021")]
    found = _page(
        rows,
        "T_.view(18);const out={marks:marks_(),groups:groups_()};"
        "layer.getLayers().find(m=>m.many).openPopup();out.more=said_();"
        'out.links=String(T_.map._popup.said).match(/data-one="\\d+"/g);'
        "click_('a[data-one]',{one:'1'});out.one=said_();out.url=T_.url;"
        "console.log(JSON.stringify(out));",
    )
    assert found["groups"] == "d1 m1"
    count, drawn = found["marks"]
    assert (count["of"], count["rs"], drawn["of"], drawn["rs"]) == (1, [1], 0, None)
    assert count["tip"] == (  # the hover text: see the busy intersection's test
        "1 crash here cannot be drawn: the report gives no direction for the cyclist, or "
        "the movements do not meet. Click for its details."
    )
    assert ">1</text>" in count["icon"] and 'stroke-dasharray="2.5 2"' in count["icon"]
    assert "<rect" not in drawn["icon"] and drawn["title"] == "Main Street, Mar 2022"
    assert found["more"].startswith(
        "1 crash here is not drawn 1 cannot be drawn. The report gives no direction for the "
        "cyclist, or the movements as reported do not meet. Choose a crash for its details."
    )
    assert found["links"] == ['data-one="1"']
    assert found["one"].startswith("Main Street Jun 2021, 8 am") and "crash=unmet" in found["url"]
    assert "the crash is in the count at the middle of the intersection" in found["one"]
    # A link to it opens its own pop-up at the box, in the middle of the intersection.
    link = _page(
        rows,
        "const p=T_.map._popup.at;console.log(JSON.stringify({groups:groups_(),said:said_(),"
        "at:[p[0]??p.lat,p[1]??p.lng],url:T_.url}));",
        before="location.hash='#34.05,-118.05,18';location.search='?crash=unmet';",
    )
    assert link["groups"] == "d1 m1" and link["said"].startswith("Main Street Jun 2021, 8 am")
    # (The pop-up is placed six pixels above the mark, as every crash's is.)
    assert (
        link["at"] == pytest.approx([34.05, -118.05], abs=0.0011) and "crash=unmet" in link["url"]
    )


def test_drawings_left_out_for_room_can_repeat_too() -> None:
    """CDP-02: seven drawings of two crashes each are five drawings and a count of four.
    The four are of drawings that repeat, so the box, its pop-up and the key say they were
    left out for room, and nothing about their being the only ones of their kind."""
    rows = [x for i in range(7) for x in (other(i), other(i) | {"k": f"p{i}"})]
    found = _page(
        rows,
        "T_.view(18);const out={groups:groups_(),box:marks_().find(m=>/not drawn/.test(m.tip))};"
        "layer.getLayers().find(m=>m.many&&m.rs.length===4).openPopup();out.more=said_();"
        "click_('a[data-faint]',{faint:'7'});out.shown=groups_();"
        "console.log(JSON.stringify(out));",
    )
    assert found["groups"] == "d2 d2 d2 d2 d2 m4"
    assert found["box"]["tip"] == (  # the hover text: see the busy intersection's test
        "4 more crashes here are not drawn, for room: only the diagrams that repeat most "
        "are drawn. Click to list them."
    )
    assert ">+4</text>" in found["box"]["icon"]
    assert found["more"].startswith(
        "4 more crashes here are not drawn 4 left out for room. At a busy intersection only "
        "the diagrams that repeat most are drawn, 5 at most. Show them faintly"
    )
    assert "cannot be drawn" not in found["more"]
    assert found["shown"] == "d2 d2 d2 d2 d2 m4 f2 f2"  # shown faintly, each is two crashes
    for said in (found["more"], files(movement).joinpath("movement_map.html").read_text()):
        assert not re.search(r"did not repeat|only the kinds of crash that repeat are", said)


def test_a_models_view_shows_and_hides_the_folded_drawings() -> None:
    """CDP-01: with the recorded crashes on in a view of the model's corners, the diagrams
    are kept from one drawing of the map to the next.  Asking for an intersection's folded
    drawings, putting them away or asking for another intersection's makes them again, and
    the open pop-up goes to the new count with the right way back."""
    rows = [hook(k="a"), hook(k="b"), *[other(i) for i in range(6)], AWAY]
    found = _node(
        LAYERS,
        _page_script(rows, sites=[CORNER], ranked=RANKED, unusual=UNUSUAL),
        HELP,
        "const box_=()=>ovDia._items.find(m=>m.many&&/not drawn/.test(m.o.icon.html)),"
        "open_=()=>ovDia._items.filter(m=>m.isPopupOpen&&m.isPopupOpen()),"
        "now_=()=>{const o=open_(),s=o.length?o[0]._pop.said:'';"
        'return [groups_(),ovDia._items.filter(m=>m.o.icon&&/opacity="\\.7"/.test(m.o.icon.html)).length,'
        "o.length,o[0]===box_(),(T_.text(String(typeof s==='function'?s():s)).match(/Show them faintly|Hide them again/g)||[]).join()];};"
        "const out={};showView('risk');marked.add('crashes');"
        "T_.map._b={s:34.045,w:-118.055,n:34.055,e:-118.045};T_.map.setView([34.05,-118.05],18);draw();"
        "box_().openPopup();out.first=now_();"
        "click_('a[data-faint]',{faint:'7'});out.shown=now_();"
        "draw();out.again=now_();"
        "click_('a[data-faint]',{faint:'7'});out.hidden=now_();"
        "click_('a[data-faint]',{faint:'7'});click_('a[data-faint]',{faint:'8'});out.other=now_();"
        "console.log(JSON.stringify(out));",
    )
    assert found["first"] == ["d2 m6", 0, 1, True, "Show them faintly"]
    assert found["shown"] == ["d2 m6 f1 f1 f1 f1 f1 f1", 6, 1, True, "Hide them again"]
    assert found["again"] == found["shown"]  # drawn again with nothing changed: as it was
    assert found["hidden"] == found["first"]
    assert found["other"] == found["first"]  # another intersection's asked for: these go away


def test_an_intersection_waits_as_a_numbered_circle_until_there_is_room() -> None:
    rows = [other(0), other(1), other(4), other(5), AWAY]
    found = _page(
        rows,
        "T_.view(17);const out={marks:marks_(),groups:groups_(),count:T_.count(),"
        "panel:T_.panel()};"
        "layer.getLayers().find(m=>m.of===SITE[7]).openPopup();out.pop=String(T_.map._popup.said);"
        "out.opens=openZoom(at(34.05,-118.05));click_('a[data-zoom]',{zoom:'34.05,-118.05'});"
        "out.zoom=map.getZoom();T_.view(out.zoom);out.then=groups_();out.drawn=marks_().map(m=>m.of);"
        "T_.view(19);const s=SITE[7];out.near=sitePopup(s,DATA.filter(r=>r.si===7));"
        "console.log(JSON.stringify(out));",
    )
    # Four different drawings, and room for three at this zoom: one circle with the count.
    assert found["groups"] == "c4"
    assert [(m["of"], m["title"]) for m in found["marks"]] == [
        ("corner", "A / B, 4 crashes"),
        (4, "Main Street, Mar 2022"),
    ]
    assert ">4</text>" in found["marks"][0]["icon"]
    # The crashes are counted and listed all the same.
    assert found["count"].startswith("5 bike crashes match the filters")
    assert "4 at 1 intersection · 1 mid-block" in found["panel"]
    # Its pop-up leads to the zoom that draws them, one step in.
    assert "<h3>A / B</h3>" in found["pop"] and "4 bike crashes" in found["pop"]
    assert 'data-zoom="34.05,-118.05">Zoom in to its collision diagrams</a>' in found["pop"]
    assert found["opens"] == found["zoom"] == 18
    assert found["then"] == "d1 d1 d1 d1" and found["drawn"] == [0, 1, 2, 3, 4]
    assert "data-zoom" not in found["near"]  # drawn: nothing closer to lead to


@pytest.mark.parametrize(
    ("drawings", "zoom"),
    [(3, 18), (4, 18), (7, 19), (12, 19)],
    ids=["three", "four", "seven", "twelve"],
)
def test_a_link_to_a_crash_opens_where_its_intersection_is_drawn(drawings: int, zoom: int) -> None:
    # A shared link to a crash, with no framing of its own: the map goes as close as it
    # takes for the intersection's diagrams, never less close than it used to (18).
    rows = [*[other(i) for i in range(drawings)], AWAY]
    found = _page(
        rows,
        "console.log(JSON.stringify({zoom:map.getZoom(),groups:groups_(),said:said_(),url:T_.url,"
        "own:layer.getLayers().some(m=>m.of===DATA[1]&&m.isPopupOpen())}));",
        before="location.search='?crash=o1';",
    )
    assert found["zoom"] == zoom
    assert found["groups"] == " ".join(["d1"] * drawings)
    assert found["own"] and found["said"].startswith("Main Street Mar 2022, 8 am")
    assert "crash=o1" in found["url"]


def test_a_link_to_a_crash_drawn_with_others_or_not_drawn_opens_at_their_mark() -> None:
    rows = [hook(k="a"), hook(k="b"), *[other(i) for i in range(6)], AWAY]
    show = (
        "const p=T_.map._popup.at,q=drawnAt(DATA[N_]);"
        "console.log(JSON.stringify({groups:groups_(),said:said_(),"
        "at:[p[0]??p.lat,p[1]??p.lng],q:[q.lat,q.lon],url:T_.url}));"
    )
    framed = "location.hash='#34.05,-118.05,18';location.search="
    one = _page(rows, show.replace("N_", "1"), before=framed + "'?crash=b';")
    out = _page(rows, show.replace("N_", "5"), before=framed + "'?crash=o3';")
    for found, key in ((one, "b"), (out, "o3")):
        assert found["groups"] == "d2 m6"
        assert found["said"].startswith("Main Street Mar 2022, 8 am")
        assert found["at"] == pytest.approx(found["q"]) and f"crash={key}" in found["url"]
    # The one not drawn is at the count, in the middle of the intersection.
    assert out["q"] == pytest.approx([34.05, -118.05], abs=0.0011)
    assert one["q"] != pytest.approx(out["q"], abs=1e-4)


def test_the_key_says_what_a_number_and_a_dashed_box_are() -> None:
    # In the compact key, each mark's picture and its few words, in sight at once; the
    # reasons are behind "How to read a diagram", with the other glyphs.
    key = _page([hook()], "T_.view(18);console.log(JSON.stringify(T_.key()));")
    assert (
        "Marks on a diagram +4 dashed box: crashes not drawn 3 number on a dot: crashes drawn "
        "as one thin dashed line past the crash: the rest of a turn dashed arrow: backing "
        "dot on the tail: at fault ring round the dot: after dark dotted cyclist: cyclist facing "
        "traffic, from the directions only Arrows show each movement before the crash. "
        "How to read a diagram" in key
    )
    for row in (
        "number on a dot: that many crashes with the same reported directions and movements, "
        "drawn once with heavier arrows",
        "dashed box: crashes not drawn. A + means some were left out for room: an intersection "
        "with more than 6 different diagrams shows only those that repeat most, 5 at most. The "
        "others have no direction recorded for the cyclist, or movements that do not meet",
        "numbered circle with no arrows: an intersection with more diagrams than fit at this "
        "zoom. Zoom in",
    ):
        assert row in key, row


LEFT = "driver turning left; pedestrian in a crosswalk at an intersection"
RIGHT = "driver turning right; pedestrian crossing outside a crosswalk"
ODD = "no motor vehicle recorded; pedestrian action not stated"
NO_DIRECTIONS: dict[str, dict[str, Any]] = {
    "walking": {"location": walking.place(CALIFORNIA), "walking": True},
    "no directions": {"location": replace(CALIFORNIA, records=CALIFORNIA.records - {"directions"})},
}


@pytest.mark.parametrize("kind", NO_DIRECTIONS)
def test_a_map_with_no_directions_writes_what_repeats_beside_the_circle(kind: str) -> None:
    rows = [
        *[hook(pk=LEFT, k=f"l{i}") for i in range(3)],
        *[hook(pk=RIGHT, k=f"r{i}") for i in range(2)],
        hook(pk=ODD, k="odd"),
        hook(pk="", k="none"),
        AWAY,
    ]
    found = _page(
        rows,
        "T_.view(18);const out={marks:marks_(),lines:lines_(),groups:groups_(),key:T_.key()};"
        "layer.getLayers().find(m=>m.of===SITE[7]).openPopup();out.pop=said_();"
        'out.links=String(T_.map._popup.said).match(/data-one="\\d+"/g).length;'
        "click_('a[data-one]',{one:'5'});out.one=said_();out.url=T_.url;"
        "out.raw=layer.getLayers().find(m=>m.o.icon&&/^says/.test(m.o.icon.className||'')).o.icon.html;"
        "T_.view(15);out.far=lines_().length;console.log(JSON.stringify(out));",
        **NO_DIRECTIONS[kind],
    )
    # One circle for the intersection's seven crashes, and a dot for the crash away from it.
    assert found["groups"] == "c7"
    assert [(m["of"], m["title"]) for m in found["marks"]] == [
        ("corner", "A / B, 7 crashes"),
        (7, "Main Street, Mar 2022"),
    ]
    # Beside it, to the right: the kinds that repeat with their counts, and the rest as one.
    (lines,) = found["lines"]
    short = kind == "walking"  # a pedestrian crash's kind is written short
    assert lines["says"] == (
        "3 Left turn, in crosswalk | 2 Right turn, outside crosswalk | +2 more |"
        if short
        else f"3 {LEFT[0].upper()}{LEFT[1:]} | 2 {RIGHT[0].upper()}{RIGHT[1:]} | +2 more |"
    )
    assert lines["side"] == "says" and lines["at"] == [34.05, -118.05]
    # Under the mouse or a tap, the last line says what it counts, in the box of a term's
    # meaning; the lines of kinds say nothing more.
    assert re.findall(r'<div( class="more" data-tip="[^"]*")?>', found["raw"]) == [
        "",
        "",
        ' class="more" data-tip="2 more crashes here, of other kinds. '
        'Click the circle to list them all."',
    ]
    assert lines["anchor"][0] < 0 and lines["size"][1] == 47  # three lines of 15 pixels, and 2
    assert "A numbered circle is an intersection with that many crashes; beside it" in found["key"]
    # The circle's pop-up lists every crash with its kind, and each opens its own.
    assert found["links"] == 7 and "Zoom in" not in found["pop"]
    assert (": No vehicle" if short else ": No motor vehicle recorded") in found["pop"]
    assert found["one"].startswith("Main Street Mar 2022, 8 am") and "crash=odd" in found["url"]
    # Farther out the neighborhood view draws the intersection, with no words.
    assert found["far"] == 0


def test_one_more_crash_beside_a_circle_is_said_as_one() -> None:
    rows = [hook(pk=LEFT, k="a"), hook(pk=LEFT, k="b"), hook(pk=ODD, k="c")]
    found = _page(
        rows,
        "T_.view(18);console.log(JSON.stringify(layer.getLayers().find(m=>m.o.icon&&"
        "/^says/.test(m.o.icon.className||'')).o.icon.html));",
        **NO_DIRECTIONS["walking"],
    )
    assert found.count("<div") == 2 and found.endswith(
        '<div class="more" data-tip="1 more crash here, of another kind. '
        'Click the circle to list them all.">+1 more</div>'
    )


def test_one_kind_of_crash_once_each_has_no_words() -> None:
    rows = [hook(pk=LEFT, k="a"), hook(pk=RIGHT, k="b"), hook(pk=ODD, k="c")]
    found = _page(
        rows,
        "T_.view(18);console.log(JSON.stringify({lines:lines_(),groups:groups_()}));",
        **NO_DIRECTIONS["walking"],
    )
    assert found == {"lines": [], "groups": "c3"}


def test_every_kind_of_pedestrian_crash_has_a_short_form() -> None:
    # ``walking.kinds`` writes a kind as "<driver>; pedestrian <action>".  Each half it can
    # write is in the page's short forms, or the words beside a circle would be the long ones.
    page = movement.for_place(
        (files("bike_safety_ca.report") / "movement_map.html").read_text(),
        walking.place(CALIFORNIA),
        walking=True,
    )
    drove = re.search(r"^const DROVE=(\{.*?\}),$", page, re.M)
    walked = re.search(r"^  WALKED=(\{.*?\});$", page, re.M)
    assert drove is not None and walked is not None
    drivers = {
        *walking.DRIVER.values(),
        "driver making another or unstated movement",
        "more than one moving vehicle",
        "more than one parked or stopped vehicle",
        "no motor vehicle recorded",
    }
    assert set(re.findall(r'"([^"]*)":', drove.group(1))) == drivers
    assert set(re.findall(r'"([^"]*)":', walked.group(1))) == {
        *walking.ACTION.values(),
        "action not stated",
    }
    # Those are every word ``kinds`` writes: the ones it fills in are spelled as here.
    source = (files("bike_safety_ca.report") / "walking.py").read_text()
    for words in drivers - set(walking.DRIVER.values()) | {"action not stated"}:
        assert f'"{words}"' in source, words
