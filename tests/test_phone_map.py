"""The crash map on a small screen: the whole-screen button, the sheet's smallest place, the tray
of seldom used buttons, and the second borders of a map with a biking and walking switch."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from typing import Any

import pytest
from test_movement_page import CONFIG, NODE, TEMPLATE, _crash, _node, _page_script

from bike_safety_ca.report import movement
from bike_safety_ca.report.places import CALIFORNIA

pytestmark = pytest.mark.skipif(NODE is None, reason="needs node")

# A phone (or a wide screen), with this visit's own memory, and the parts that the page looks up.
SCREEN = """
const T_kept=KEPT;globalThis.sessionStorage={getItem:k=>k in T_kept?T_kept[k]:null,setItem(k,v){T_kept[k]=String(v);},removeItem(k){delete T_kept[k];}};
globalThis.matchMedia=globalThis.window.matchMedia=q=>({matches:WIDTH<=+(/max-width:(\\d+)px/.exec(q)||[0,1e9])[1],addEventListener(){}});
globalThis.innerWidth=WIDTH;for(const id of ["grab","gmin","tools","gline","card"])T_.ids[id]=T_.el(id);T_.ids.map.appendChild=()=>{};
const T_on=()=>["tools","sheet-up","sheet-min","maxed"].filter(c=>document.body.classList.contains(c)).join(" ");
const T_key=k=>(T_.doc.keydown||[]).slice().forEach(f=>f({key:k,preventDefault(){}}));
const T_made=[],T_was=window.L.DomUtil.create;window.L.DomUtil.create=(...a)=>{const e=T_was(...a);T_made.push(e);return e;};
"""


def _phone(steps: str, width: int = 390, kept: dict[str, str] | None = None, at: str = "") -> Any:
    """What each step leaves of the page's state: ``say()`` in the steps adds a line."""
    screen = SCREEN.replace("KEPT", json.dumps(kept or {})).replace("WIDTH", str(width))
    return _node(
        screen,
        f"location.search={json.dumps(at)};",
        _page_script([_crash()]),
        "const out=[],say=x=>out.push(x===undefined?T_on():x),g=T_.ids.grab,"
        "tap=()=>g.fire('click',{detail:0}),key=k=>g.fire('keydown',{key:k,preventDefault(){}});"
        f"say();{steps}console.log(JSON.stringify([out,T_kept]));",
    )


def test_the_filters_button_leaves_the_list_where_it_is_beside_the_map() -> None:
    # On a wide screen the panel is no sheet: opening or closing the filters keeps its place,
    # and the map is told its new height at once. On a phone the sheet steps down, to its top.
    press = (
        "T_.ids.panel.scrollTop=400;let told=0;T_.map.invalidateSize=()=>{told++;return T_.map;};"
        "for(let i=0;i<2;i++){told=0;T_.ids.ftog.fire('click');"
        "say([T_.ids.filters.classList.contains('open'),T_.ids.panel.scrollTop,told>0]);}"
    )
    assert _phone(press, width=1280)[0][1:] == [[True, 400, True], [False, 400, True]]
    assert [row[:2] for row in _phone(press)[0][1:]] == [[True, 0], [False, 0]]


def test_search_copy_link_and_print_wait_behind_one_button() -> None:
    press = "T_.ids.tools.fire('click');say();say(T_.ids.tools.attrs['aria-expanded']);"
    said, kept = _phone(press + press)
    assert said == ["", "tools", "true", "", "false"]
    assert kept == {}  # closed again: nothing to remember
    # Opened, it stays so for the visit; an address that looks for a street opens it too.
    assert _phone("", kept={"maptools": "1"})[0] == ["tools"]
    assert _phone("", at="?find=Oak")[0] == ["tools"]
    # What it holds is out of sight, and out of the keyboard's way, only on a small screen.
    small = TEMPLATE[TEMPLATE.index("/*! Small screens: ") :]
    small = small[: small.index("@media print")]
    assert "body:not(.printing):not(.tools) :is(#find,#lk,#print,#rkw>.def){display:none" in small
    assert "#tools,#gmin,.mxc,#gline{display:none}" in TEMPLATE
    assert re.search(r'<button id="tools"[^>]*aria-label="Search, copy link and print"', TEMPLATE)


def test_the_sheet_has_a_smallest_place_and_steps_through_all_three() -> None:
    # The button makes the list smaller; a press of the handle, or the up arrow, goes one place up.
    said, kept = _phone("T_.ids.gmin.fire('click');say();tap();say();tap();say();tap();say();")
    assert said == ["", "sheet-min", "", "sheet-up", ""]
    assert kept == {}
    said, kept = _phone(
        "key('ArrowDown');say();key('ArrowDown');say();key('ArrowUp');say();key('ArrowUp');say();"
        "key('ArrowDown');say();key('ArrowDown');say();"
    )
    assert said == ["", "sheet-min", "sheet-min", "", "sheet-up", "", "sheet-min"]
    assert kept == {"mapsheet": "min"}
    # The next map of the visit opens as this one was left.
    assert _phone("", kept=kept)[0] == ["sheet-min"]


def test_the_smallest_sheet_never_keeps_the_focus_in_its_hidden_rows() -> None:
    said, _ = _phone(
        "const row=T_.el('row');row.inside=T_.ids.panel;T_.focused=row;T_.ids.gmin.fire('click');"
        "say();say(document.activeElement.id);say(T_.ids.gline.textContent===T_.count()&&T_.count()!=='');"
    )
    assert said == ["", "sheet-min", "grab", True]
    assert "body.sheet-min:not(.sheet-up):not(.printing) #panel>*{visibility:hidden}" in TEMPLATE


def test_a_button_gives_the_map_the_whole_screen_and_puts_all_back() -> None:
    press = "mx.getContainer().querySelector('button').fire('click');"
    script = _phone_control(press + "say();say(press_());" + press + "say();say(press_());")
    assert script == [["", "sheet-min maxed", "true", "", "false"], {}]
    # Escape leaves it as well, and a sheet that was at its smallest is so again.
    kept = {"mapsheet": "min"}
    said, after = _phone_control(press + "say();T_key('Escape');say();", kept=kept)
    assert said == ["sheet-min", "sheet-min maxed", "sheet-min"] and after == kept
    # The lists are still a press away on the whole-screen map, and leave with it as they were.
    said, after = _phone_control(press + "tap();say();tap();say();T_key('Escape');say();")
    assert said[1:3] == ["maxed", "sheet-up maxed"] and "maxed" in said[3] and after == {"mapfull": "1"}  # fmt: skip
    # Kept for the visit, but never on a wide screen, nor over a search that the address asks for.
    assert _phone("", kept={"mapfull": "1"})[0] == ["sheet-min maxed"]
    assert _phone("", kept={"mapfull": "1"}, width=1200)[0] == [""]
    assert _phone("", kept={"mapfull": "1"}, at="?find=Oak")[0] == ["tools"]


def test_the_whole_screen_does_not_move_the_map_from_under_an_open_pop_up() -> None:
    # The map lays out an open pop-up as it takes its new size. Put back on its middle after that, it
    # left the card of a shared link to a crash cut off at the top.
    said, _ = _phone_control(
        "let nsize=0,nmove=0;const inv=map.invalidateSize;map.setView=map.panTo=map.panBy=()=>{if(nsize)nmove++;return map;};"
        "map.invalidateSize=o=>{nsize++;if(o&&o.pan===false)nmove++;return inv&&inv.call(map,o);};"
        "mx.getContainer().querySelector('button').fire('click');say([nsize>0,nmove]);"
    )
    assert said == ["", [True, 0]]


def test_escape_puts_away_the_raised_sheet_or_the_key_before_the_whole_screen() -> None:
    press = "mx.getContainer().querySelector('button').fire('click');"
    # With the focus on a row, not on the handle: the document hears the key.
    said, _ = _phone_control(
        press + "tap();tap();say();T_key('Escape');say();T_key('Escape');say();"
    )
    assert said[1:] == ["sheet-up maxed", "maxed", ""]
    said, _ = _phone_control(
        press + "{const k=T_.el('details'),had=lg.getContainer().querySelector;k.open=true;"
        "lg.getContainer().querySelector=q=>q==='details[open]'?(k.open?k:null):had(q);"
        "T_key('Escape');say(k.open);say();T_key('Escape');say();}"
    )
    assert said[1:] == [False, "sheet-min maxed", ""]


def test_the_whole_screen_leaves_the_sheets_own_place_alone() -> None:
    press = "mx.getContainer().querySelector('button').fire('click');"
    # At its handle before; pulled up on the whole-screen map; at its handle again after, as is remembered.
    kept = {"mapsheet": "min"}
    said, after = _phone_control(press + "tap();say();T_key('Escape');say();", kept=kept)
    assert said == ["sheet-min", "maxed", "sheet-min"] and after == kept
    # At the peek before, and so after, though it was put down to its handle in between.
    said, after = _phone_control(press + "tap();key('ArrowDown');say();T_key('Escape');say();")
    assert said == ["", "sheet-min maxed", ""] and after == {}


def test_the_open_key_keeps_the_keyboard_from_the_sheets_small_button() -> None:
    opened = re.search(r"const modal=det\.open&&phone\(\).*?el\.inert=modal", TEMPLATE, re.S)
    closed = re.search(r"if\(k&&k\.open\)\{k\.open=false;.*?el\.inert=false", TEMPLATE, re.S)
    assert opened and 'byId("gmin")' in opened[0]
    assert closed and 'byId("gmin")' in closed[0]


def _phone_control(steps: str, kept: dict[str, str] | None = None) -> Any:
    """As ``_phone``, with the whole-screen button, which the page makes itself, at hand as ``mx``."""
    find = (
        "const mx={getContainer:()=>T_made.find(e=>e._h.includes('Full screen'))},"
        "press_=()=>mx.getContainer().querySelector('button').attrs['aria-pressed'];"
        # The stand-in finds whatever it is asked for: here no part of the key is open.
        "{const k=lg.getContainer(),was=k.querySelector;"
        "k.querySelector=q=>q==='details[open]'?null:was.call(k,q);}"
    )
    return _phone(find + steps, kept=kept)


def _whole_screen_words(steps: str, switch: bool) -> Any:
    """What the whole-screen map says it shows: ``note()`` in the steps adds it, and what is shown."""
    corner = {"lat": 34.05, "lon": -118.05}
    page = movement.page(
        [_crash(si=7), _crash(si=7, pk="other")], {k: [] for k in "MTLSP"}, [], CONFIG, (34.05, -118.05),
        ranked=[{"r": 1, "c": 1, "n": "A / B", "w": "why", **corner}],
        unusual={"y": "2015 to 2025", "c": [{"c": 1, "si": 7, "n": "A / B", "x": 3.0, "v": True, "o": 4, "t": 1.0, "w": "why", **corner}]},
        sites=[{"i": 7, "n": "A / B", "w": [], **corner}],
        other={"risk": [], "unusual": []} if switch else None,
    )  # fmt: skip
    # The two parts of the page that the words are taken from: the switch's side in use, and the view's button.
    parts = """
T_.meta={'#bwsw a[aria-current]':T_.el('a'),'#bwsw a[aria-current] span':T_.el('span'),'.bwp':T_.el('i')};T_.ids.bwboth=T_.el('b');
T_.meta['#bwsw a[aria-current] span'].textContent='Biking';
Object.getPrototypeOf(T_.el('i')).remove=()=>{};T_.map.attributionControl={options:{},setPrefix(){},addAttribution(){},getContainer:()=>T_.el('credits')};
for(const [v,n] of [["crashes","Recorded crashes"],["risk","Risky"],["unusual","Stand-out"]]){
  const b=T_.ids["v-"+v]=T_.el("v-"+v);b.textContent=n;b.dataset={v};b.querySelector=()=>null;}
"""
    return _node(
        SCREEN.replace("KEPT", '{"mapfull":"1"}').replace("WIDTH", "390"),
        parts,
        page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")],
        "const out=[],note=()=>out.push([T_made.find(e=>e.id==='mxsay').textContent,shown()]);"
        "const button=v=>$('seg').fire('click',{target:{closest:()=>T_.ids['v-'+v]}});"
        # "See the 2 crashes" on a corner's card.
        "const card=()=>T_.doc.click.forEach(f=>f({preventDefault(){},target:{"
        "closest:q=>q==='a[data-see]'?{dataset:{see:'34.05,-118.05'}}:null}}));"
        f"if(!maxed)throw Error('not the whole screen');note();{steps}console.log(JSON.stringify(out));",
    )


@pytest.mark.parametrize("switch", [False, True])
def test_the_whole_screen_names_the_view_however_it_was_changed(switch: bool) -> None:
    # A corner's "See the 2 crashes" went from the stand-out list to the crashes, under the words
    # "Biking: Stand-out" until the whole screen was left and entered again.
    changes = {
        "button('unusual');": "unusual",
        "card();": "crashes",
        "byId('view').value='risk';byId('view').fire('change');": "risk",
        "showView('unusual');": "unusual",  # "See the list" over the crashes
        "button('crashes');": "crashes",
    }
    names = {"crashes": "Recorded crashes", "risk": "Risky", "unusual": "Stand-out"}
    steps = "button('crashes');note();" + "".join(f"{step}note();" for step in changes)
    said = _whole_screen_words(steps, switch)
    side = "Biking: " if switch else ""
    assert [view for _, view in said[1:]] == ["crashes", *changes.values()]
    assert [words for words, _ in said] == [side + names[view] for _, view in said]


def test_the_whole_screens_words_are_hidden_on_a_wide_screen() -> None:
    # They are written with every change of view, at every width, so they are hidden by a rule
    # outside every media query, and shown only by one for a small screen.
    styles = TEMPLATE[: TEMPLATE.index("</style>")]
    outside = re.sub(r"@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", styles)
    said = re.findall(r"([^{}]*#mxsay[^{}]*)\{([^{}]*)\}", outside)
    assert said and all("display:none" in rule for _, rule in said)


# Marks that say when they join and leave a group, as Leaflet's do, and join it once.
EVENTS = """
{const mark=T_.mark;T_.mark=(...a)=>{const m=mark(...a),add=m.addTo,h=Object.create(null);m.on=(t,f)=>{(h[t]=h[t]||[]).push(f);return m;};
  m.said_=t=>(h[t]||[]).forEach(f=>f());m.addTo=function(g){if(g&&g._items&&g._items.includes(this))return this;add.call(this,g);this.said_("add");return this;};return m;};
 const group=window.L.layerGroup;window.L.layerGroup=(...a)=>{const g=group(...a),off=g.removeLayer;
  g.removeLayer=function(x){const had=this._items.includes(x);off.call(this,x);if(had&&x.said_)x.said_("remove");return this;};return g;};}
T_.meta={'#bwsw a[aria-current]':T_.el('a'),'.bwp':T_.el('i')};T_.ids.bwboth=T_.el('b');Object.getPrototypeOf(T_.el('i')).remove=()=>{};
"""


@pytest.mark.parametrize("calm", [True, False])
@pytest.mark.parametrize("width", [390, 1200])
@pytest.mark.parametrize("view", ["risk", "unusual"])
def test_a_second_border_is_drawn_only_round_its_own_circle(
    calm: bool, width: int, view: str
) -> None:
    # On a map that draws the first 10 of a list at first, the corners on both maps' lists had
    # their second border with no circle in it: an empty ring for each one after the tenth.
    spread = [{"lat": 34.05, "lon": -118.09 + 0.002 * i} for i in range(16)]
    ranked = [{"r": i + 1, "c": i + 1, "n": f"C{i}", "w": "why", **spread[i]} for i in range(16)]
    odd: list[dict[str, Any]] = [
        {
            "c": i + 1,
            "si": None,
            "n": f"C{i}",
            "x": 3.0,
            "v": True,
            "o": 4,
            "t": 1.0,
            "w": "why",
            **spread[i],
        }
        for i in range(16)
    ]
    names = [f"{spread[i]['lat']:.6f},{spread[i]['lon']:.6f}" for i in (0, 3, 11, 14)]
    page = movement.page(
        [_crash()], {k: [] for k in "MTLSP"}, [], CONFIG, (34.05, -118.05), ranked=ranked,
        unusual={"y": "2015 to 2025", "c": odd}, other={"risk": names, "unusual": names},
        location=replace(CALIFORNIA, calm=calm),
    )  # fmt: skip
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    other = "unusual" if view == "risk" else "risk"
    found = _node(
        EVENTS,
        f"T_.map._size={{x:{width},y:600}};",
        script,
        f"byId('view').value='{view}';swap();T_.view(14);draw();bwTick();"
        "const out=[],T_see=()=>{const g=risk()?rkLayer:unLayer,on=g.getLayers(),has=x=>on.includes(x),both=BWBOTH[shown()];"
        "out.push([(risk()?rkAll:unAll).filter(has).length,both.filter(x=>has(x.c)).length,"
        "both.filter(x=>has(x.ring)&&!has(x.c)).length,both.filter(x=>has(x.c)&&!has(x.ring)).length]);};"
        "T_see();bwFlip();T_see();bwFlip();T_see();"
        # "Both" left on, over to the other list and back: each list's own shared circles.
        f"bwFlip();byId('view').value='{other}';swap();draw();bwTick();T_see();"
        f"byId('view').value='{view}';swap();draw();bwTick();T_see();bwFlip();"
        "if(typeof everyOne!=='undefined'){everyOne=true;draw();}T_see();console.log(JSON.stringify(out));",
    )
    # Circles drawn, those on both lists, borders with no circle, circles without their border.
    first_ten = calm and width == 390
    at_first = [10, 2, 0, 0] if first_ten else [16, 4, 0, 0]
    with_both = [12, 4, 0, 0] if first_ten else [16, 4, 0, 0]
    assert found == [at_first, with_both, at_first, with_both, with_both, [16, 4, 0, 0]]


def test_long_view_names_give_up_the_room_beside_them_and_not_their_letters() -> None:
    """Finnish has "Odotettua enemmän" for Stand-out: the row kept its length and the last view was cut at the edge."""
    phone = next(
        b
        for b in TEMPLATE.split("@media screen and (max-width:480px){")
        if "The views fit in one row" in b
    )
    assert "#rkw,#rkw #seg{max-width:100%;box-sizing:border-box}" in phone
    assert (
        '#rkw #seg button::before,#rkw #seg button::after{content:"";width:8px;flex:0 1 auto}'
        in phone
    )
