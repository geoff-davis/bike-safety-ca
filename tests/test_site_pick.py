"""The home page's two menus of cities and "Use my location" (site/pick.js), run in node with
made-up square cities and a stand-in page."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from importlib import resources
from pathlib import Path
from typing import Any

import pytest

from bike_safety_ca.site import build as site
from bike_safety_ca.site import route_popups

NODE = shutil.which("node")
SCRIPT = Path(str(resources.files("bike_safety_ca.site").joinpath("pick.js")))
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")


def _box(south: float, west: float, north: float, east: float) -> list[float]:
    return [south, west, south, east, north, east, north, west, south, west]


# West and East share the line at -121.95. West has a hole with an island of its own in it,
# and a second part to the north; each hundredth of a degree is about a kilometer.
LINES = {
    "west": [
        _box(37.0, -122.05, 37.1, -121.95),
        _box(37.02, -122.03, 37.05, -122.0),
        _box(37.03, -122.02, 37.04, -122.01),
        _box(37.2, -122.05, 37.22, -122.03),
    ],
    "east": [_box(37.0, -121.95, 37.1, -121.85)],
}


def _node(script: str) -> Any:
    ran = subprocess.run([NODE or "node", "-"], input=script, capture_output=True, text=True)
    assert ran.returncode == 0, ran.stderr
    return json.loads(ran.stdout)


HELD = {"cities": LINES, "state": site.CALIFORNIA}


@pytest.mark.parametrize(
    ("at", "accuracy", "said"),
    [
        ((37.07, -122.0), 20, {"city": "west", "near": []}),
        ((37.07, -121.9), 20, {"city": "east", "near": []}),
        ((37.21, -122.04), 20, {"city": "west", "near": []}),  # its second part
        ((37.045, -122.005), 20, {"offer": "west", "touch": False}),  # the hole
        ((37.035, -122.015), 20, {"city": "west", "near": []}),  # the island in the hole
        # 45 m from the other city: near, however sure; 890 m: only within the stated accuracy.
        ((37.07, -121.9505), 5, {"city": "west", "near": ["east"]}),
        ((37.07, -121.96), 20, {"city": "west", "near": []}),
        ((37.07, -121.96), 950, {"city": "west", "near": ["east"]}),
        ((37.07, -121.96), 3000, {"vague": True}),
        ((37.07, -121.9), 1500, {"city": "east", "near": []}),  # its whole circle is inside
        ((37.07, -121.9), None, {"vague": True}),  # no accuracy given
        ((37.07, -121.8495), 20, {"offer": "east", "touch": True}),  # just outside the line
        ((37.07, -121.84), 950, {"offer": "east", "touch": True}),  # its circle reaches the line
        ((37.3352, -121.8811), 20, {"away": False}),  # San Jose, 16 miles from these squares
        ((37.21, -121.9), 20, {"offer": "west", "touch": False}),  # 7 miles off
        ((37.0058, -121.5683), 20, {"away": False}),  # Gilroy
        ((38.5816, -121.4944), 20, {"away": False}),  # Sacramento
        ((34.0522, -118.2437), 20, {"away": False}),  # Los Angeles
        ((38.9399, -119.9772), 20, {"away": False}),  # South Lake Tahoe
        ((38.9624, -119.9399), 20, {"away": False}),  # Stateline, just over the Nevada line
        ((33.3428, -118.3270), 20, {"away": False}),  # Avalon, on Catalina
        ((39.5296, -119.8138), 20, {"away": True}),  # Reno
        ((39.5296, -119.8138), 30000, {"away": False}),  # so roughly it could be California
        ((45.5152, -122.6784), 20, {"away": True}),  # Portland
        ((33.4484, -112.0740), 20, {"away": True}),  # Phoenix
        ((51.5074, -0.1278), 20, {"away": True}),  # London
        ((-33.8688, 151.2093), 20, {"away": True}),  # Sydney
    ],
)
def test_a_location_is_placed(
    at: tuple[float, float], accuracy: float | None, said: dict[str, Any]
) -> None:
    out = _node(
        f"const {{place}}=require({json.dumps(str(SCRIPT))});"
        f"console.log(JSON.stringify(place({json.dumps(HELD)},{at[0]},{at[1]},"
        f"{'NaN' if accuracy is None else accuracy})));"
    )
    assert out == said


# A page with the parts pick.js reads: both menus, one task with a figure and one with none
# to show, and what it was asked to fetch, listen to and open.
PAGE = """
const fs=require("fs"),vm=require("vm");
function el(o={}){return Object.assign({textContent:"",hidden:false,dataset:{},on:{},attrs:{},
  addEventListener(k,f){this.on[k]=f},setAttribute(k,v){this.attrs[k]=v},
  getAttribute(k){return this.attrs[k]},focus(){this.focused=true},
  kids:[],appendChild(k){this.kids.push(k)}},o)}
const options=()=>[["","Choose a city"],["west","West"],["east","East"]].map(([id,name])=>
  el({textContent:name,dataset:id?{city:id}:{},value:id&&id+"/index.html"}));
const menu=()=>{const m=el({options:options(),selectedIndex:0});
  Object.defineProperty(m,"value",{get(){return m.options[m.selectedIndex].value}});return m};
const top_=menu(),low=menu();top_.form=el();
const label=el({textContent:"Pick a city"}),overview=el({hidden:true}),notes=[el(),el()];
const bar=el({hidden:true,querySelector:q=>q==="label"?label:overview});
const card=(task,href,plain)=>{const go=el(),link=el({textContent:"All",parentNode:go,attrs:{href},
  dataset:plain?{plain:""}:{}}),says=el({textContent:"About "+task}),figure=el();
  const second=el({parentNode:el({hidden:true})});
  return {dataset:{task},go,link,says,figure,second,querySelector:q=>q==="[data-second] a"?second:q===".go a"?link:q===".answer b"?figure:says}};
const cards=[card("crashes","#cities",true),card("hospital","#hospital",false)];
const answers={};for(const id of ["west","east"])answers[id]=[
  {s:"crashes",n:id==="west"?"12":"7",t:"crashes",h:id+"/crash-map.html",a:"Open",
    ...(id==="west"?{h2:id+"/crash-map-walking.html",a2:"Open walking"}:{})},
  {s:"hospital",n:"",t:"injuries",h:"",a:""}];
const buttons=[el({hidden:true}),el({hidden:true})],asked=[],located=[],timers=[];
const ids={"pick-city":top_,"task-city":low,"task-pick":bar,
  "hospital":el(),"city-answers":el({textContent:JSON.stringify(answers)})};
const win={isSecureContext:true,on:{},addEventListener(k,f){this.on[k]=f}};
const box={window:win,location:{href:""},isFinite,Math,JSON,Object,Infinity,Error,
  setTimeout:f=>timers.push(f),
  navigator:{geolocation:{getCurrentPosition:(ok,no,how)=>located.push({ok,no,how})}},
  fetch:async u=>{asked.push(u);return {ok:true,json:async()=>LINES}},
  document:{getElementById:i=>ids[i],createElement:()=>el(),createTextNode:w=>el({textContent:w}),querySelectorAll:q=>q===".located"?notes:q==="[data-task]"?cards:buttons}};
const run=()=>vm.runInNewContext(fs.readFileSync(SCRIPT,"utf8"),box);
const pick=(m,k)=>{m.selectedIndex=k;m.on.change()};
const settle=()=>new Promise(r=>setTimeout(r,5));
const fix=(lat,lon,accuracy)=>({coords:{latitude:lat,longitude:lon,accuracy}});
const state=()=>({menus:[top_.value,low.value],label:label.textContent,
  overview:overview.hidden?"":overview.textContent+" "+overview.attrs.href,
  figure:cards[0].figure.textContent,says:cards[0].says.textContent,
  link:cards[0].go.hidden?"":cards[0].link.attrs.href,
  hospital:cards[1].go.hidden?"":cards[1].link.attrs.href,notes:notes.map(n=>n.textContent)});
"""


def _page(steps: str) -> Any:
    return _node(
        f"const LINES={json.dumps(HELD)},SCRIPT={json.dumps(str(SCRIPT))};{PAGE}"
        f"(async()=>{{const out=[];{steps};console.log(JSON.stringify(out))}})();"
    )


START = {
    "menus": ["", ""],
    "label": "Pick a city",
    "overview": "",
    "figure": "",
    "says": "About crashes",
    "link": "",  # not to the table of every city
    "hospital": "#hospital",
    "notes": ["", ""],
}
WEST = {
    "menus": ["west/index.html", "west/index.html"],
    "label": "Showing",
    "overview": "See the West overview west/index.html",
    "figure": "12",
    "says": "crashes",
    "link": "west/crash-map.html",
    "hospital": "",
    "notes": ["", ""],
}


def test_both_menus_show_one_city_and_fill_the_tasks() -> None:
    out = _page(
        "run();out.push(state(),bar.hidden,asked.length+located.length);"
        "pick(low,1);out.push(state());pick(top_,2);out.push(state().menus);"
        "pick(low,0);out.push(state());"
        # Come back to, with the browser having put only one menu's choice back.
        "low.selectedIndex=1;win.on.pageshow();out.push(state());"
        "low.selectedIndex=0;win.on.pageshow();out.push(state().menus);"
        "top_.form.on.submit({preventDefault(){}});out.push(box.location.href);"
    )
    east = ["east/index.html"] * 2
    assert out == [START, False, 0, WEST, east, START, WEST, WEST["menus"], "west/index.html"]


def test_a_task_gets_a_second_link_only_where_the_city_has_a_walking_map() -> None:
    out = _page(
        "const c=cards[0].second,see=()=>out.push([c.parentNode.hidden,c.textContent,c.attrs.href]);"
        "run();see();pick(low,1);see();out.push(cards[1].second.parentNode.hidden);"
        "pick(low,2);see();pick(low,0);see();"
    )
    west = "west/crash-map-walking.html"
    # Hidden again for a city without one, and with no city picked.
    assert out[0] == [True, ""] + [None]
    assert out[1:3] == [[False, "Open walking", west], True]
    assert [shown[0] for shown in out[3:]] == [True, True]


def test_a_location_fills_both_menus_and_opens_nothing() -> None:
    out = _page(
        "run();out.push(buttons.map(b=>b.hidden));buttons[1].on.click();"
        "out.push(notes.map(n=>n.textContent),asked,located[0].how.timeout>0);"
        "located[0].ok(fix(37.07,-122,20));await settle();out.push(state());"
        "buttons[0].on.click();located[1].ok(fix(37.07,-121.9505,5));await settle();"
        "out.push(state().notes,box.location.href,asked);"
    )
    near = "Filled in from your location. You are close to East, so change it if that is wrong."
    assert out == [
        [False, False],
        ["", "Finding your city…"],
        ["city-lines.json", "city-lines.json"],  # the file alone, with no location in it
        True,
        WEST | {"notes": ["", "Filled in from your location."]},
        [near, ""],
        "",
        ["city-lines.json", "city-lines.json"],
    ]


@pytest.mark.parametrize(
    ("answer", "said"),
    [
        ("located[0].ok(fix(37.07,-121.96,3000))", "too rough to tell"),
        ("located[0].ok(fix(37.07,-121.8495,20))", "close to East, but not clearly inside it."),
        ("located[0].ok(fix(37.07,-121.8,20))", "The nearest city it covers is East."),
        ("located[0].ok(fix(38.58,-121.49,20))", "covers 2 Bay Area cities so far"),
        ("located[0].ok(fix(45.5,-122.7,20))", "covers California cities only"),
        ("located[0].no({code:1})", "did not share your location"),
        ("located[0].no({code:2})", "could not be found"),
        ("located[0].no({code:3})", "took too long"),
        ("timers[0]()", "Still finding your city"),
    ],
)
def test_a_location_that_names_no_city_leaves_the_menus_alone(answer: str, said: str) -> None:
    out = _page(
        f"run();pick(top_,1);buttons[0].on.click();{answer};await settle();out.push(state())"
    )
    note, other = out[0].pop("notes")
    assert said in note and not other
    assert out[0] == {k: v for k, v in WEST.items() if k != "notes"}


def test_the_nearest_city_is_offered_and_filled_only_on_a_press() -> None:
    out = _page(
        "run();buttons[1].on.click();located[0].ok(fix(37.07,-121.8,20));await settle();"
        "const b=notes[1].kids[1];out.push(state().menus,b.textContent,b.type);b.on.click();"
        "out.push(state().menus,state().notes,low.focused,box.location.href)"
    )
    east = ["east/index.html"] * 2
    assert out == [["", ""], "Show East", "button", east, ["", ""], True, ""]


def test_only_a_place_in_california_is_pointed_at_the_hospital_figures() -> None:
    out = _page(
        "run();buttons[0].on.click();located[0].ok(fix(38.58,-121.49,20));await settle();"
        "out.push(notes[0].kids[1].attrs.href);notes[0].kids=[];"
        "buttons[0].on.click();located[1].ok(fix(45.5,-122.7,20));await settle();"
        "out.push(notes[0].kids.length)"
    )
    assert out == ["#hospital", 0]


def test_city_lines_that_do_not_load_are_said() -> None:
    out = _page(
        "box.fetch=async()=>({ok:false});run();buttons[0].on.click();"
        "located[0].ok(fix(37.07,-122,20));await settle();out.push(state().notes[0])"
    )
    assert out == ["The city lines did not load. Try again, or pick a city from the menu."]


def test_a_city_picked_by_hand_outlasts_a_late_location() -> None:
    out = _page(
        "run();buttons[0].on.click();pick(low,2);located[0].ok(fix(37.07,-122,20));"
        "await settle();timers[0]();out.push(state().menus,state().notes)"
    )
    assert out == [["east/index.html"] * 2, ["", ""]]


@pytest.mark.parametrize(
    "without", ["win.isSecureContext=false", "delete box.navigator.geolocation"]
)
def test_no_location_button_where_the_browser_cannot_answer(without: str) -> None:
    out = _page(f"{without};run();out.push(buttons.map(b=>b.hidden),bar.hidden)")
    assert out == [[True, True], False]


def test_the_city_lines_are_the_crash_maps_own(tmp_path: Path) -> None:
    ring = [36.912345, -122.1, 36.912345, -121.9, 37.1, -121.9]
    text = f"const LINE_IS_CITY=true,CITYLINE={json.dumps([ring])};"
    assert route_popups.city_rings(text) == [ring]
    # A map framed on some other area gives no city line.
    assert route_popups.city_rings(text.replace("true", "false")) == []
    assert route_popups.city_rings("no map") == []
    (tmp_path / "crash-map.html").write_text(text)
    city = site.City.__new__(site.City)
    object.__setattr__(city, "id", "west")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(site, "found", lambda city, name: tmp_path / name)
        assert site.city_lines([city])["cities"] == {"west": [[round(v, 4) for v in ring]]}


def test_the_script_keeps_the_location_to_itself() -> None:
    code = re.sub(r"//.*", "", SCRIPT.read_text())
    assert not re.search(r"localStorage|sessionStorage|cookie|console|sendBeacon|XMLHttp", code)
    assert re.findall(r"fetch\(([^)]*)\)", code) == ['"city-lines.json"']


def test_the_menus_are_left_off_paper() -> None:
    # The print rule has to follow every rule that lays the menus out, being no stronger.
    css = Path(str(resources.files("bike_safety_ca.site").joinpath("style.css"))).read_text()
    hidden = css.index("@media print { form.pick, div.pick, p.located { display: none; } }")
    for menu in ("form.pick", "div.pick"):
        laid = [m.start() for m in re.finditer(rf"^{menu} {{[^}}]*display: flex", css, re.M)]
        assert laid and max(laid) < hidden
