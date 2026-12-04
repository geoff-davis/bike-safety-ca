"""The crash movement map's panel, filters and key, run on made-up crashes.

The page's script is JavaScript, so these tests fill the template with
``movement.page`` and run its script in node against a small stand-in for the
browser and the map library: a window 1000 by 600 pixels showing latitude
34.00 to 34.10 and longitude -118.10 to -118.00.  They skip where node is
missing.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import LineString, Point

from bike_safety_ca import ADULT
from bike_safety_ca import config as settings
from bike_safety_ca.report import movement
from bike_safety_ca.report.crashes import describe

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

CONFIG = settings.load(Path("config/los_altos.yaml"))
HOOK = "cyclist going straight; car or truck right turn, same direction"
ALONE = "cyclist going straight" + movement.NO_OTHER

# A stand-in for the browser and Leaflet: enough for the page's script to run and be read back.
BROWSER = r"""
const T_={groups:[],ids:{}};
T_.el=id=>({id,value:"",checked:false,textContent:"",_h:"",_kids:{},_rows:{},listeners:{},style:{},dataset:{},
  classList:{_on:{},add(c){this._on[c]=true;},remove(c){delete this._on[c];},toggle(c,on){if(on)this.add(c);else this.remove(c);},contains(c){return !!this._on[c];}},
  offsetWidth:0,offsetHeight:0,rect:null, // a test gives an element its place on the screen
  attrs:{},setAttribute(k,v){this.attrs[k]=String(v);},getAttribute(k){return k in this.attrs?this.attrs[k]:null;},
  inside:null,contains(e){return !!e&&e.inside===this;},focus(){T_.focused=this;}, // the one element with the focus: document.activeElement
  getBoundingClientRect(){return this.rect||{left:0,top:0,right:0,bottom:0,width:0,height:0};},
  get innerHTML(){return this._h;},set innerHTML(v){this._h=String(v);this._kids={};this._rows={};},
  addEventListener(t,f){(this.listeners[t]=this.listeners[t]||[]).push(f);},
  insertAdjacentHTML(where,h){this._h+=h;},
  fire(t){(this.listeners[t]||[]).slice().forEach(f=>f({}));},
  querySelector(sel){return this._kids[sel]=this._kids[sel]||Object.assign(T_.el(sel),{inside:this});},
  querySelectorAll(sel){ // table rows of one class, with their data-k; or ("[data-f]") whatever has a key to be found again by, with its data-f
    if(!this._rows[sel]){const out=[],keyed=sel==="[data-f]",re=keyed?/ data-f="([^"]*)"/g:new RegExp('<tr class="'+sel.slice(1)+'[^"]*" data-k="([^"]*)"',"g");let m;
      while((m=re.exec(this._h))){const e=T_.el(sel);e.inside=this;e.dataset[keyed?"f":"k"]=m[1].replace(/&quot;/g,'"').replace(/&lt;/g,"<").replace(/&gt;/g,">").replace(/&amp;/g,"&");out.push(e);}
      this._rows[sel]=out;}
    return this._rows[sel];}});
for(const id of ["who","area","y0","y1","com","mv","ws","dk","view","rkw","print","count","panel","pkey","pfilters","ptitleh","map","filters","title","ftog","reset"])T_.ids[id]=T_.el(id);
T_.ids.who.value="all";T_.ids.area.value="all";
globalThis.document={documentElement:{},body:T_.el("body"),title:"",get activeElement(){return T_.focused||null;},
  querySelectorAll(){return [];},addEventListener(){}, // the tooltip script; hover is not run here
  getElementById(id){if(T_.ids[id])return T_.ids[id]; // anything else is inside the panel
    const p=T_.ids.panel;return p._h.includes('id="'+id+'"')?p.querySelector("#"+id):null;}};
globalThis.getComputedStyle=()=>({getPropertyValue:n=>n}); // a colour is its variable's name
globalThis.location={hash:""};globalThis.history={replaceState(){}};globalThis.innerHeight=900;globalThis.innerWidth=1200;globalThis.addEventListener=()=>{};
// A pop-up as Leaflet keeps one: it lays itself out (update) when it opens and whenever its place or its
// contents are set while it is open, and each time, if autoPan is on, it may move the map to fit (counted in pans).
// The page may put a way of its own in place of one of Leaflet's (L.Popup.include): `lay` is Leaflet's own laying out.
T_.over={};
T_.pop=(content,o)=>({isPop:true,content,options:{autoPan:true,offset:[0,7],...(o||{})},open:false,at:null,pans:0,said:"",source:null,_el:null,
  get _map(){return this.open?T_.map:null;},
  setLatLng(ll){this.at=ll;if(this.open)this.fit();return this;},getLatLng(){return this.at;},
  setContent(c){this.content=c;if(this.open)this.update();return this;},
  getElement(){return this._el=this._el||Object.assign(T_.el("popup"),{offsetWidth:T_.popSize[0],offsetHeight:T_.popSize[1]});},
  fit(){if(this.options.autoPan)this.pans++;},
  lay(){this.said=typeof this.content==="function"?this.content(this.source||this):this.content;this.fit();},
  update(){(T_.over.update||this.lay).call(this);},
  openOn(m){if(m._popup&&m._popup!==this)m._popup.open=false;m._popup=this;this.open=true;this.update();return this;}});
T_.popSize=[300,150]; // an open pop-up's width and height on the screen
// A mark closes the pop-up bound to it when it leaves the map (see clearLayers), unless the pop-up was unbound first.
T_.mark=(kind,at,o)=>({kind,at,o:o||{},
  bindPopup(f,po){if(f&&f.isPop){Object.assign(f.options,po||{});f.source=this;this._pop=f;}else{this.popup=f;this._pop=T_.pop(f,po);this._pop.source=this;}return this;},
  unbindPopup(){this._pop=null;return this;},getPopup(){return this._pop;},isPopupOpen(){return !!this._pop&&this._pop.open;},
  openPopup(){const p=this._pop;p.source=this;p.at=this.at;p.openOn(T_.map);return this;},getLatLng(){return this.at;},on(){return this;},
  getElement(){return this._e=this._e||T_.el(kind);}, // what Tab reaches, for a mark that takes the focus
  addTo(g){if(g&&g._items)g._items.push(this);return this;},setStyle(){}});
T_.credits=T_.el("credits");
T_.map={_z:14,_b:{s:34.0,w:-118.1,n:34.1,e:-118.0},_size:{x:1000,y:600},_on:{},_popup:null,options:{zoomSnap:1},
  fitBounds(){return this;}, // a framing leaves the stand-in's window where it is, unless a test says otherwise
  closePopup(p){p=p||this._popup;if(p)p.open=false;return this;},
  setView(c,z){if(z!==undefined){const s=this.options.zoomSnap;this._z=s?Math.round(z/s)*s:z;}return this;}, // to the map's step of zoom, as Leaflet rounds it
  on(t,f){for(const k of t.split(" "))(this._on[k]=this._on[k]||[]).push(f);return this;},
  fire(t){(this._on[t]||[]).slice().forEach(f=>f({}));},
  getZoom(){return this._z;},getCenter(){const b=this._b;return {lat:(b.s+b.n)/2,lng:(b.w+b.e)/2};},getSize(){return this._size;},
  getBounds(){const mk=(s,w,n,e)=>({contains:([la,lo])=>la>=s&&la<=n&&lo>=w&&lo<=e,pad:f=>mk(s-(n-s)*f,w-(e-w)*f,n+(n-s)*f,e+(e-w)*f)});
    const b=this._b;return mk(b.s,b.w,b.n,b.e);},
  latLngToContainerPoint(ll){const [la,lo]=Array.isArray(ll)?ll:[ll.lat,ll.lng],b=this._b,z=this._size;
    const pt=(x,y)=>({x,y,add:([dx,dy])=>pt(x+(dx||0),y+(dy||0))});
    return pt((lo-b.w)/(b.e-b.w)*z.x,(b.n-la)/(b.n-b.s)*z.y);},
  containerPointToLatLng(p){const b=this._b,z=this._size;return {lat:b.n-p.y/z.y*(b.n-b.s),lng:b.w+p.x/z.x*(b.e-b.w)};},
  attributionControl:{addAttribution(){},getContainer(){return T_.credits;}},createPane(){return {style:{}};},hasLayer(){return true;},invalidateSize(){}};
T_.control=()=>({_c:T_.el("control"),addTo(m){if(this.onAdd)this._c=this.onAdd(m);return this;},getContainer(){return this._c;}});
globalThis.window={print(){},L:{map:(id,o)=>{T_.map.options={zoomSnap:1,...o};return T_.map;},svg:()=>({}),polyline:()=>T_.mark("line"),tileLayer:()=>({}),divIcon:o=>o,
  layerGroup(){const g={_items:[],addTo(){return this;},getLayers(){return this._items;},
    clearLayers(){for(const x of this._items)if(x._pop&&x._pop.open)x._pop.open=false;this._items=[];}};T_.groups.push(g);return g;},
  popup:o=>T_.pop("",o),Marker:function(){},
  Popup:{include(o){Object.assign(T_.over,o);}},DivOverlay:{prototype:{update(){this.lay();}}},
  circleMarker:(at,o)=>T_.mark("circle",at,o),marker:(at,o)=>T_.mark("marker",at,o),
  control:Object.assign(()=>T_.control(),{layers:()=>T_.control(),scale:()=>T_.control()}),
  DomUtil:{create:()=>T_.el("legend")},DomEvent:{disableClickPropagation(){},disableScrollPropagation(){},stopPropagation(){}}}};
// For the scenarios: move the window, change a filter, and read the page back.
T_.view=(z,b)=>{T_.map._z=z;if(b)T_.map._b=b;T_.map.fire("zoomend");T_.map.fire("moveend");};
T_.set=(id,v)=>{if(typeof v==="boolean")T_.ids[id].checked=v;else T_.ids[id].value=v;T_.ids[id].fire("change");};
T_.text=h=>h.replace(/<[^>]*>/g," ").replace(/&amp;/g,"&").replace(/\s+/g," ").trim();
T_.panel=()=>T_.text(T_.ids.panel.innerHTML);
T_.count=()=>T_.ids.count.textContent;
T_.crashes=()=>T_.groups.flatMap(g=>g._items).filter(x=>x.popup&&x.o.radius!==undefined||x.kind==="marker"&&x.popup); // one mark per crash drawn
T_.key=()=>T_.text(lg.getContainer().querySelector(".kb").innerHTML);
T_.line=()=>T_.text(lg.getContainer().querySelector(".k1").innerHTML);
T_.pick=k=>T_.ids.panel.querySelectorAll(".pat").find(e=>e.dataset.k===k).fire("click");
"""


def _bike(move: str = "B", bearing: float = 0, fault: bool = False) -> dict[str, Any]:
    return {"k": "bicycle", "b": bearing, "d": "N", "m": move, "f": fault, "a": "", "s": True}


def _car(move: str = "D", bearing: float = 0, fault: bool = False) -> dict[str, Any]:
    return {"k": "car or truck", "b": bearing, "d": "N", "m": move, "f": fault, "a": "", "s": True}


def _crash(lat: float = 34.05, lon: float = -118.05, **kw: Any) -> dict[str, Any]:
    """One made-up crash as ``movement.crash_rows`` writes it: a right hook away from a corner."""
    row: dict[str, Any] = {
        "ws": "",
        "wc": False,
        "wu": False,
        "lat": lat,
        "lon": lon,
        "y": 2022,
        "ym": "Mar 2022",
        "h": 8,
        "st": "Main Street",
        "cause": "Improper turning",
        "coll": "sideswipe",
        "child": False,
        "adult": True,
        "com": False,
        "la": True,
        "ap": False,
        "p": [_bike(), _car()],
        "sv": "4",
        "lt": "A",
        "pk": HOOK,
        "pd": "northbound",
        "cs": ["Main Street"],
        "si": None,
        "w": [],
        "fit": "fits",
    }
    return {**row, **kw}


def _run(rows: list[dict[str, Any]], scenario: str, config: settings.Config = CONFIG) -> Any:
    """Run the page on ``rows``, then ``scenario``, which prints one JSON value."""
    page = movement.page(rows, {key: [] for key in "MTLSP"}, [], config, (34.05, -118.05), [])
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    out = subprocess.run(
        [NODE or "node", "-e", "\n".join([BROWSER, script, scenario])],
        capture_output=True,
        text=True,
        check=False,
    )
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout)


LEVELS = {"city": 14, "neighbourhood": 15, "intersection": 18}


@pytest.mark.parametrize("zoom", LEVELS.values(), ids=LEVELS.keys())
def test_in_view_is_the_visible_window_at_every_zoom(zoom: int) -> None:
    # Three crashes in the window and three 12 pixels above its top edge, on another street.
    # Each is at its own place, since crashes at one point are fanned out around it when zoomed in.
    along = (-118.07, -118.05, -118.03)
    inside = [_crash(lon=lon) for lon in along]
    outside = [_crash(34.102, lon, st="Far Road", cs=["Far Road"]) for lon in along]
    found = _run(
        inside + outside,
        f"T_.view({zoom});console.log(JSON.stringify([T_.count(),T_.panel(),T_.crashes().length]));",
    )
    count, panel, drawn = found
    assert count.startswith("6 cyclist crashes match the filters")
    assert "3 of the 6 crashes that match the filters are in view." in panel
    assert "Main Street" in panel and "Far Road" not in panel
    assert drawn == 6  # the margin still draws the three just outside; it only is not counted


def test_a_single_crash_reads_as_one() -> None:
    found = _run([_crash()], "console.log(JSON.stringify([T_.count(),T_.panel()]));")
    assert found[0].startswith("1 cyclist crash matches the filters")
    assert "1 of the 1 crash that matches the filters is in view. 0 at 0 intersections." in found[1]


# The wrong-side tests below take their rows from the real row generation (``describe`` and
# ``crash_rows``) on made-up records, so no flag on a row is set by hand.
CRS = 26910
STREETS = gpd.GeoDataFrame(
    {"highway": ["secondary", "residential"], "name": ["Main Street", "Oak Avenue"]},
    geometry=[
        LineString([(579_000, 4_137_000), (581_000, 4_137_000)]),  # east-west
        LineString([(580_000, 4_136_000), (580_000, 4_138_000)]),  # north-south
    ],
    crs=CRS,
)
WRONG_SIDE, UNSAFE_SPEED = "05", "03"  # cause codes (codes.CAUSES)
# Parties are (party type, at fault, direction, movement, vehicle type).
CYCLIST_NORTH = ("4", "N", "N", "B", "L")
DRIVER_TURNING = ("1", "Y", "S", "D", "A")  # southbound, turning right, at fault


def _records(crashes: list[tuple[str, list[tuple[Any, ...]]]]) -> list[dict[str, Any]]:
    """Map rows for made-up crashes on Oak Avenue, each ``(cause code, parties)``."""
    ids = [f"m{i}" for i in range(len(crashes))]
    table = gpd.GeoDataFrame(
        {
            "merged_id": ids,
            "year": 2022,
            "group": ADULT,
            "PRIMARY_RD": "OAK AV",
            "SECONDARY_RD": None,
        },
        geometry=[Point(580_000, 4_137_200 + 60 * i) for i in range(len(crashes))],
        crs=CRS,
    )
    detail = pd.DataFrame(
        {
            "merged_id": ids,
            "CASE_ID": ids,
            "ccrs_collision_id": None,
            "collision_date": "2022-07-12",
            "collision_hour": pd.array([15] * len(ids), dtype="Int64"),
            "CITY": "Los Altos",
            "PCF_VIOL_CATEGORY": [cause for cause, _ in crashes],
            "TYPE_OF_COLLISION": "D",
        }
    )
    parties = pd.DataFrame(
        [
            (case, number, kind, fault, "30", direction, move, vehicle)
            for case, (_, people) in zip(ids, crashes, strict=True)
            for number, (kind, fault, direction, move, vehicle) in enumerate(people, 1)
        ],
        columns=[
            "CASE_ID",
            "PARTY_NUMBER",
            "PARTY_TYPE",
            "AT_FAULT",
            "PARTY_AGE",
            "DIR_OF_TRAVEL",
            "MOVE_PRE_ACC",
            "STWD_VEHICLE_TYPE",
        ],
    ).assign(ccrs_collision_id=None, source="tims")
    described = describe(table, detail, CONFIG)
    return movement.crash_rows(described, parties, STREETS, CONFIG.child_max_age)


# After the page has drawn the collision diagrams around the rows: for each crash, the side
# each cyclist is drawn on (1 with traffic, -1 against it), the page's category, and the
# number of crashes each wrong-side filter returns.
DRAWN = (
    "const la=DATA.map(r=>r.lat),lo=DATA.map(r=>r.lon);"
    "T_.view(18,{s:Math.min(...la)-.001,n:Math.max(...la)+.001,w:Math.min(...lo)-.002,e:Math.max(...lo)+.002});"
    "const first=r=>r.p.find(p=>p.k==='bicycle'&&p.b!==null),"
    "sides=r=>r.p.filter(p=>p.k==='bicycle').map(p=>Math.sign(offset(p,r))*(p===first(r)&&r.plan&&r.plan.inferred?-1:1));"
    "const out={sides:DATA.map(sides),side:DATA.map(side),panel:T_.panel(),popup:DATA.map(r=>T_.text(popup(r))),n:{}};"
    "for(const v of ['coded','inf','either','unclear']){T_.set('ws',v);out.n[v]=parseInt(T_.count());}"
    "console.log(JSON.stringify(out));"
)


@pytest.mark.parametrize("fault", ["N", "", "y", float("nan")], ids=["N", "blank", "y", "NaN"])
def test_wrong_side_cited_with_the_cyclist_not_at_fault_leaves_the_cyclist_with_traffic(
    fault: Any,
) -> None:
    # The driver is at fault for the wrong side.  The movements alone (a car turning right
    # into an oncoming cyclist) would suggest the cyclist rode against traffic.
    cyclist = (CYCLIST_NORTH[0], fault, *CYCLIST_NORTH[2:])
    rows = _records([(WRONG_SIDE, [cyclist, DRIVER_TURNING])])
    (row,) = rows
    assert (row["wc"], row["wu"], row["ws"]) == (False, True, "")
    assert row["fit"] in ("fits", "nomeet") and movement.wrong_side(row) == "unclear"
    found = _run(rows, DRAWN)
    assert found["sides"] == [[1]] and found["side"] == ["unclear"]
    assert found["n"] == {"coded": 0, "inf": 0, "either": 0, "unclear": 1}
    assert "Wrong side cited, party unclear:" in found["popup"][0]
    assert "wrong-side or sidewalk riding" not in found["popup"][0]
    # The same movements with another cause are suggested by the movements, drawn dotted.
    (other,) = _records([(UNSAFE_SPEED, [cyclist, DRIVER_TURNING])])
    assert other["ws"] and movement.wrong_side(other) == "suggested"


def test_only_the_cyclist_at_fault_for_the_wrong_side_is_drawn_against_traffic() -> None:
    at_fault = ("4", "Y", "S", "B", "L")
    rows = _records([(WRONG_SIDE, [CYCLIST_NORTH, at_fault, ("1", "N", "N", "B", "A")])])
    (row,) = rows
    assert (row["wc"], row["wu"]) == (True, False) and movement.wrong_side(row) == "coded"
    assert [bool(p.get("wr")) for p in row["p"]] == [False, True, False]
    found = _run(rows, DRAWN)
    assert found["sides"] == [[1, -1]] and found["side"] == ["coded"]
    assert found["n"] == {"coded": 1, "inf": 0, "either": 1, "unclear": 0}


def test_crossing_into_the_opposing_lane_is_drawn_across_and_is_not_wrong_side_riding() -> None:
    crossed = ("4", "Y", "N", "N", "L")
    rows = _records([(UNSAFE_SPEED, [crossed, ("1", "N", "S", "B", "A")])])
    (row,) = rows
    assert (row["wc"], row["wu"], row["ws"]) == (False, False, "")
    assert row["fit"] == "fits" and movement.wrong_side(row) == ""
    found = _run(rows, DRAWN)
    assert found["sides"] == [[-1]] and found["side"] == [""]
    assert found["n"] == {"coded": 0, "inf": 0, "either": 0, "unclear": 0}
    assert "Crossed into the opposing lane:" in found["popup"][0]
    assert "rong-side riding coded" not in found["popup"][0]
    assert "Wrong side cited" not in found["popup"][0]


def test_a_third_party_the_cyclist_already_meets_leaves_nothing_suggested() -> None:
    # The cyclist and driver alone would suggest wrong-side riding (see above), but the
    # cyclist's own side already crosses the path of a pedestrian walking east.
    walker = ("2", "N", "E", "B", "N")
    quiet_driver = (DRIVER_TURNING[0], "N", *DRIVER_TURNING[2:])
    rows = _records([(UNSAFE_SPEED, [CYCLIST_NORTH, quiet_driver, walker])])
    (row,) = rows
    assert (row["wc"], row["wu"], row["ws"], row["fit"]) == (False, False, "", "fits")
    assert movement.wrong_side(row) == ""
    found = _run(rows, DRAWN)
    assert found["sides"] == [[1]] and found["side"] == [""]
    assert found["n"] == {"coded": 0, "inf": 0, "either": 0, "unclear": 0}
    assert "wrong-side or sidewalk riding" not in found["popup"][0]
    assert "against traffic" not in found["popup"][0]


def test_three_cited_crashes_on_a_street_are_three_unclear_and_no_riding() -> None:
    rows = _records([(WRONG_SIDE, [CYCLIST_NORTH, DRIVER_TURNING])] * 3)
    found = _run(rows, DRAWN)
    assert found["sides"] == [[1]] * 3
    assert "Wrong-side riding Cited, party unclear 3 Oak Avenue 0 0 0 3" in found["panel"]
    assert "3 3 Wrong side cited, party unclear." in found["panel"]  # in view, all matching
    assert found["n"] == {"coded": 0, "inf": 0, "either": 0, "unclear": 3}


def test_the_page_and_python_put_a_crash_in_the_same_wrong_side_category() -> None:
    rows = _records(
        [
            (WRONG_SIDE, [CYCLIST_NORTH, DRIVER_TURNING]),  # cited, party unclear
            (WRONG_SIDE, [("4", "Y", "N", "B", "L"), DRIVER_TURNING]),  # coded: at fault
            (UNSAFE_SPEED, [("4", "N", "N", "Q", "L"), DRIVER_TURNING]),  # coded: own movement
            (UNSAFE_SPEED, [CYCLIST_NORTH, DRIVER_TURNING]),  # suggested by the movements
            (UNSAFE_SPEED, [CYCLIST_NORTH, ("1", "Y", "S", "B", "A")]),  # head on: meets against
            (UNSAFE_SPEED, [CYCLIST_NORTH, ("1", "Y", "N", "D", "A")]),  # a right hook: none
        ]
    )
    expected = ["unclear", "coded", "coded", "suggested", "suggested", ""]
    assert [movement.wrong_side(row) for row in rows] == expected
    found = _run(rows, DRAWN)
    assert found["side"] == expected
    assert found["sides"] == [[1], [-1], [-1], [-1], [-1], [1]]
    assert found["n"] == {"coded": 2, "inf": 2, "either": 4, "unclear": 1}


def test_no_other_party_leaves_out_crashes_with_no_party_records() -> None:
    rows = [_crash(p=[], pk=""), _crash(p=[_bike()], pk=ALONE), _crash()]
    found = _run(rows, "T_.set('mv','solo');console.log(JSON.stringify([T_.count(),T_.panel()]));")
    assert found[0].startswith("1 cyclist crash matches the filters")
    assert "No other party recorded: 1" in found[1]


def test_headings_follow_the_configs_child_age() -> None:
    rows = [_crash(child=True, adult=False) for _ in range(3)]
    config = replace(CONFIG, child_max_age=16)
    panel = _run(rows, "console.log(JSON.stringify(T_.panel()));", config)
    assert "Street 16 or under Fatal or serious" in panel
    page = movement.page(rows, {key: [] for key in "MTLSP"}, [], config, (34.05, -118.05), [])
    assert "18 or under" not in page


def test_a_picked_pattern_is_named_with_a_way_out_after_its_row_has_gone() -> None:
    # Two hooks in the window and four crashes of other kinds; then the window moves off one hook.
    rows = [_crash(), _crash(lat=34.09)] + [_crash(pk=f"other {i}") for i in range(4)]
    found = _run(
        rows,
        f"const faint=()=>T_.crashes().filter(x=>x.o.fillOpacity<.5).length,out={{}};T_.view(15);"
        f"T_.pick({json.dumps(HOOK)});out.picked=faint();"
        "T_.view(15,{s:34.0,w:-118.1,n:34.07,e:-118.0});out.moved=faint();out.panel=T_.panel();"
        "document.getElementById('unpick').fire('click');out.cleared=faint();"
        "T_.view(15,{s:34.0,w:-118.1,n:34.1,e:-118.0});"
        f"T_.pick({json.dumps(HOOK)});out.again=faint();T_.set('who','adult');out.filtered=faint();"
        "console.log(JSON.stringify(out));",
    )
    assert found["picked"] == 4 and found["moved"] == 4
    assert f"Picked pattern: {HOOK}. 1 in view." in found["panel"]
    assert "Show every crash" in found["panel"]
    assert found["cleared"] == 0
    assert found["again"] == 4 and found["filtered"] == 0  # a new filter drops the picked pattern


def test_the_key_lists_only_what_is_drawn_at_each_zoom() -> None:
    rows = [_crash(child=True, adult=False)]
    found = _run(
        rows,
        "const out={};for(const z of [14,15,18]){T_.view(z);out[z]={key:T_.key(),line:T_.line(),"
        "ring:T_.crashes().map(x=>x.o.color)};}console.log(JSON.stringify(out));",
    )
    city, near, corner = found["14"], found["15"], found["18"]
    for level in (city, near):
        assert "cyclist 18 or under" in level["key"] and "ring: after dark" not in level["key"]
        assert level["line"] == ""
        # A child's outline has its own colour: not the bicycle red, which reads as a serious injury.
        assert level["ring"] == ["--child"]
    assert "1 and 10 crashes" in city["key"] and "1 and 10 crashes" not in near["key"]
    assert "ring: after dark" in corner["key"] and "18 or under" not in corner["key"]
    # With the key closed, one line still says what the arrow colours are.
    assert corner["line"] == "Arrows: bicycle car or truck motorcycle pedestrian bus or other"


def test_long_tables_say_how_many_rows_were_left_out() -> None:
    # Fourteen streets with three crashes each, given last street first, and seventeen patterns twice.
    rows = [_crash(cs=[f"S{i:02d} Street"], pk=f"pattern {i:02d}") for i in range(13, -1, -1)] * 3
    rows += [_crash(cs=[], pk=f"pattern {i}") for i in range(14, 17)] * 2
    panel = _run(rows, "console.log(JSON.stringify(T_.panel()));")
    assert "and 2 more streets with 3 or more crashes." in panel
    assert "S11 Street" in panel and "S12 Street" not in panel  # ties go by name, not record order
    assert "and 2 more repeated patterns." in panel


def test_what_a_streets_crashes_have_in_common_has_a_row_of_its_own() -> None:
    page = _run(
        [_crash() for _ in range(3)], "console.log(JSON.stringify(T_.ids.panel.innerHTML));"
    )
    assert f'<tr class="sub"><td></td><td colspan="5">{HOOK} (3; 3 sideswipe)' in page
    assert "<th>In common</th>" not in page


@pytest.mark.parametrize("hashed", [True, False], ids=["framed", "opening"])
def test_the_risk_view_keeps_a_framing_given_in_the_address(hashed: bool) -> None:
    # ?view=risk alone frames the ranked corners; with #lat,lon,zoom it keeps that framing,
    # when the page opens and when it is laid out for printing (``refit``).
    marks = [{"r": 1, "c": 1, "n": "A / B", "lat": 34.05, "lon": -118.05, "w": "why"}]
    page = movement.page(
        [], {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05), [], ranked=marks
    )
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    where = 'location.hash="#34.06,-118.04,17";' if hashed else ""
    setup = (
        f'{where}location.search="?view=risk";T_.map.options={{zoomSnap:1}};'
        "T_.map.fits=0;T_.map.fitBounds=function(){this.fits++;this._z=11;return this;};"
        "T_.map.invalidateSize=function(){return this;};const g_=window.L.layerGroup;"
        "window.L.layerGroup=()=>Object.assign(g_(),{remove(){return this;}});"
    )
    scenario = (
        "const opened=T_.map.fits;"
        "console.log(JSON.stringify({opened,printed:refit(),zoom:T_.map.getZoom()}))"
    )
    out = subprocess.run(
        [NODE or "node", "-e", "\n".join([BROWSER, setup, script, scenario])],
        capture_output=True,
        text=True,
        check=False,
    )
    assert out.returncode == 0, out.stderr[-2000:]
    seen = json.loads(out.stdout)
    if hashed:
        assert seen == {"opened": 0, "printed": False, "zoom": 17}
    else:
        assert seen == {"opened": 1, "printed": True, "zoom": 11}


@pytest.mark.parametrize(
    ("width", "height", "is_open"),
    [(1200, 900, True), (390, 900, False), (1200, 700, False)],
    ids=["tall and wide", "narrow", "short"],
)
def test_the_key_starts_closed_where_it_would_cover_the_map(
    width: int, height: int, is_open: bool
) -> None:
    # On a narrow screen (a phone held upright) the map is only as wide as the screen,
    # and on a short one it is not tall: an open key would hide most of it.
    page = movement.page([_crash()], {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05), [])
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    size = f"globalThis.innerWidth={width};globalThis.innerHeight={height};"
    scenario = "console.log(JSON.stringify(lg.getContainer().innerHTML))"
    out = subprocess.run(
        [NODE or "node", "-e", "\n".join([BROWSER, size, script, scenario])],
        capture_output=True,
        text=True,
        check=False,
    )
    assert out.returncode == 0, out.stderr[-2000:]
    assert json.loads(out.stdout).startswith("<details open>" if is_open else "<details>")


def _unusual_page(asked: str = "") -> Any:
    """The page with two corners with unusually many crashes, read back once it has
    opened (``asked`` is the address's query) and again with that view chosen."""
    corners = {
        "y": "2019–2024",
        "c": [
            {"c": 1, "si": 7, "n": "A / B", "lat": 34.05, "lon": -118.05, "x": 1.2, "v": True}
            | {
                "w": "3 bike crashes recorded, where a corner like it would usually have about 0.4."
            },
            {"c": 2, "si": 8, "n": "C / D", "lat": 34.06, "lon": -118.04, "x": 0.3, "v": False}
            | {
                "w": "2 bike crashes recorded, where a corner like it would usually have about 0.3."
            },
        ],
    }
    marks = [{"r": 1, "c": 1, "n": "C / D", "lat": 34.06, "lon": -118.04, "w": "why"}]
    # Three right hooks at the first corner, and two crashes that share nothing at the other.
    rows = [_crash(si=7) for _ in range(3)] + [
        _crash(34.06, -118.04, si=8, pk="cyclist left turn; car or truck going straight"),
        _crash(34.06, -118.04, si=8, pk=ALONE),
    ]
    page = movement.page(
        rows, {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05), [], ranked=marks
    )
    assert "const UNUSUAL=" in page and '<option value="unusual">' not in page.split("<script>")[0]
    page = movement.page(
        rows,
        {key: [] for key in "MTLSP"},
        [],
        CONFIG,
        (34.05, -118.05),
        [],
        ranked=marks,
        unusual=corners,
    )
    script = page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]
    setup = (
        f'location.search="{asked}";T_.map.options={{zoomSnap:1}};'
        # The map is framed, and told to measure itself again, with the header as it then
        # is; as in Leaflet, a map that finds its size changed says that it has moved.
        "T_.map.fits=[];T_.map.fitBounds=function(b,o){this.fits.push(o.maxZoom||0);"
        "this.framed=[!T_.ids.filters.hidden,T_.sized.length];return this;};"
        "T_.sized=[];T_.map.invalidateSize=function(){"
        "T_.sized.push([!T_.ids.filters.hidden,T_.count()]);this.fire('moveend');return this;};"
        "T_.map.closePopup=function(){};"
        "const g_=window.L.layerGroup;"
        "window.L.layerGroup=()=>Object.assign(g_(),{on:1,remove(){this.on=0;return this;},"
        "addTo(){this.on=1;return this;}});"
    )
    scenario = (
        "const opened={view:T_.ids.view.value,fits:T_.map.fits.slice(),framed:T_.map.framed,"
        "menu:T_.ids.view.innerHTML,shown:!T_.ids.rkw.hidden};"
        # The filters and the line beside them, in each view in turn; and what a print of
        # a view says of the filters.
        "T_.ids.who.selectedOptions=[{text:'all ages'}];T_.ids.area.selectedOptions=[{text:'city'}];"
        "const bar={};for(const v of ['crashes','risk','unusual','crashes']){T_.set('view',v);"
        "(bar[v]=bar[v]||[]).push([!T_.ids.filters.hidden,T_.count(),filters(),T_.sized.at(-1)]);}"
        'T_.set("view","unusual");'
        "const circles=unLayer._items.map(c=>[c.at,c.o.radius,c.o.fillColor,T_.text(c.popup())]);"
        # A click on the first row of the list, with the map in sight and then scrolled
        # away above the list, as it can be on a narrow screen.
        "const rows=[];unLayer._items.forEach(c=>{c.getLatLng=()=>c.at;c.openPopup=()=>{};});"
        "T_.ids.map.scrollIntoView=()=>{T_.ids.map.back=1;};"
        "for(const top of [120,-300]){T_.ids.map.back=0;T_.ids.map.getBoundingClientRect=()=>({top});"
        "T_.ids.panel.listeners.click.forEach(f=>f({preventDefault(){},"
        'target:{closest:q=>q==="tr[data-un]"?{dataset:{un:"1"}}:null}}));'
        "rows.push([T_.ids.map.back,T_.map.getZoom()]);}"
        "console.log(JSON.stringify({opened,panel:T_.panel(),key:T_.key(),circles,rows,bar,"
        "layers:[layer.on,rkLayer.on,unLayer.on],printed:refitOdd()}))"
    )
    out = subprocess.run(
        [NODE or "node", "-e", "\n".join([BROWSER, setup, script, scenario])],
        capture_output=True,
        text=True,
        check=False,
    )
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout)


def test_the_corners_with_unusually_many_crashes_have_a_view_of_their_own() -> None:
    seen = _unusual_page()
    # The menu gains the choice; the page still opens on the recorded crashes.  They are
    # framed on the city's own crashes now, no closer than the city view (zoom 14): it is
    # the one framing made, where a framing on these corners would stop at 16 (see below).
    assert seen["opened"]["view"] == "" and seen["opened"]["fits"] == [14]
    assert seen["opened"]["menu"] == (
        '<option value="unusual">corners with unusually many crashes</option>'
    )
    assert seen["opened"]["shown"]
    # Chosen, it is the one layer on the map, with a circle for each corner: the bigger
    # for the more extra crashes, the darker for the surer.
    assert seen["layers"] == [0, 0, 1]
    (first, big, dark, popup), (second, small, light, other) = seen["circles"]
    assert (first, second) == ([34.05, -118.05], [34.06, -118.04])
    assert big == 16 and small == 8 and dark != light
    # A corner's pop-up gives its record in the page's words, what its crashes on the map
    # share if two or more share a pattern with another party, and its place among the
    # risky intersections if it has one; and it leads to the crashes themselves.
    assert popup == (
        "1. A / B 3 bike crashes recorded, where a corner like it would usually have about 0.4."
        f" 3 of its 3 cyclist crashes on this map: {HOOK}. See this corner's crashes"
    )
    assert other == (
        "2. C / D 2 bike crashes recorded, where a corner like it would usually have about 0.3."
        " Also rank 1 among the risky intersections. See this corner's crashes"
    )
    # The panel lists them in the list's order, and the key says what the circles mean.
    assert "Corners with unusually many crashes: 2" in seen["panel"]
    assert "more bike crashes on record in 2019–2024 than a corner like it" in seen["panel"]
    assert seen["panel"].index("1 A / B 3 bike crashes") < seen["panel"].index("2 C / D 2 bike")
    assert f"3 of its 3 cyclist crashes on this map: {HOOK}." in seen["panel"]
    # What a circle is, with its caution, is said once, at the head of the list; it used
    # to be in the key as well, so the key was expected to hold "not a finding".
    assert "very likely more than chance" in seen["key"] and "not a finding" not in seen["key"]
    assert seen["panel"].count("A place to look first, not a finding") == 1
    assert not seen["printed"]
    # A row of the list goes to its corner, close enough to see it.  On a narrow screen
    # the list is under the map: if the map has been scrolled out of sight above, it is
    # brought back, and otherwise the page stays where it is.
    assert seen["rows"] == [[0, 16], [1, 16]]


def test_the_crash_filters_are_put_away_in_the_views_of_the_model_s_corners() -> None:
    # The filters choose among the recorded crashes.  The risky intersections and the
    # corners with unusually many crashes are the model's, and no filter changes them:
    # a filter left in sight there would look as if it did.
    bar = _unusual_page()["bar"]
    (shown, count, printed, sized), again = bar["crashes"]
    assert shown and count.startswith("5 cyclist crashes match the filters")
    assert "cyclists of all ages" in printed and "city view, zoom" in printed
    # Back on the recorded crashes they return, and the line counts crashes again.
    assert again == [shown, count, printed, sized]
    # The header is shorter without the filters and the map taller.  The map is told to
    # measure itself once the header has its new form, before anything is drawn in it.
    # (The stand-in map then says it has moved, as Leaflet does: were that to start a
    # second drawing inside the first, this page would not have run to its end.)
    assert sized == [shown, count]
    note = " · the crash filters do not apply to this view"
    for view, line in (
        ("risk", "the model's top 1 corner listed"),
        ("unusual", "2 corners with unusually many crashes"),
    ):
        [(shown, count, printed, sized)] = bar[view]
        assert not shown and count == line + note and sized == [shown, count]
        # A print of the view names no filter either: none had a part in it.
        assert printed.startswith("zoom ") and "cyclists" not in printed
        assert " · background: " in printed and " · printed " in printed


def test_what_a_corner_s_crashes_share_is_worked_out_when_the_page_is_made() -> None:
    left = "cyclist left turn; car or truck going straight"
    rows = (
        [_crash(si=7, pk=HOOK) for _ in range(3)]
        + [_crash(si=7, pk=left), _crash(si=7, pk=ALONE), _crash(si=7, pk=ALONE)]
        + [_crash(si=8, pk=HOOK), _crash(si=8, pk=left), _crash(si=None, pk=HOOK)]
        + [_crash(si=9, pk=left), _crash(si=9, pk=HOOK), _crash(si=9, pk=left)]
        + [_crash(si=9, pk=HOOK), _crash(si=5, pk=ALONE), _crash(si=5, pk=ALONE)]
    )
    # Three of the six at the first corner are right hooks; the two crashes of a cyclist
    # alone count among the six but are nothing the corner's crashes share.
    assert movement.shared(rows, 7) == [3, 6, HOOK]
    # No two alike; two alike, but each a cyclist alone; no crash there at all.
    assert movement.shared(rows, 8) is None and movement.shared(rows, 5) is None
    assert movement.shared(rows, 4) is None
    # A tie goes to the pattern first by name, whatever the order of the records.
    assert movement.shared(rows, 9) == [2, 4, min(HOOK, left)]
    assert movement.shared(list(reversed(rows)), 9) == [2, 4, min(HOOK, left)]
    # A corner whose intersection is not known is not given the crashes away from one.
    assert movement.shared(rows, None) is None

    # The page holds it with each corner, for the pop-up, the list and the city's page
    # on the site; a corner with nothing shared holds nothing.
    corners = {
        "y": "2019–2024",
        "c": [{"c": 1, "si": 7, "n": "A / B"}, {"c": 2, "si": 8, "n": "C / D"}],
    }
    page = movement.page(
        rows, {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05), [], unusual=corners
    )
    held = page[page.index("const UNUSUAL=") + len("const UNUSUAL=") :]
    found, _ = json.JSONDecoder().raw_decode(held)
    assert found["c"] == [
        {"c": 1, "si": 7, "n": "A / B", "p": [3, 6, HOOK]},
        {"c": 2, "si": 8, "n": "C / D"},
    ]
    assert "p" not in corners["c"][0]  # the caller's corners are left as they were


def test_a_print_of_the_corners_with_unusually_many_crashes_explains_them_once() -> None:
    # On paper the key under the map says what the circles are; the same words at the head
    # of the list are for the screen, where the key may be closed.
    template = (Path(movement.__file__).parent / "movement_map.html").read_text()
    assert '$("pkey").innerHTML=risk()?RISKKEY:odd()?`<div>${UNNOTE}</div>`' in template
    assert '<div class="note screen">${UNNOTE}</div><table>' in template
    assert template.count('<div class="note">${UNNOTE}</div>') == 0


def test_the_address_can_open_the_map_on_the_corners_with_unusually_many_crashes() -> None:
    # ?view=unusual opens on them, framed on them and no closer than the neighbourhood.
    seen = _unusual_page("?view=unusual")
    assert seen["opened"]["view"] == "unusual" and seen["opened"]["fits"] == [16]
    assert seen["layers"] == [0, 0, 1] and seen["printed"]
    # The map was framed after the filters were put away and the map had measured itself
    # again: framed while they still took their rows, it would be framed for a shorter map.
    filters_shown, measured = seen["opened"]["framed"]
    assert not filters_shown and measured >= 1


def test_the_tiles_option_mentions_a_web_server_only_on_a_page_opened_from_disk() -> None:
    # Served (as on the site) the tiles load; from file:// OpenStreetMap refuses them.
    template = (Path(movement.__file__).parent / "movement_map.html").read_text()
    choice = (
        '[location.protocol==="file:"?"OpenStreetMap (needs a web server)":"OpenStreetMap"]:osm'
    )
    assert choice in template and "OpenStreetMap tiles (need" not in template


def _page_script(rows: list[dict[str, Any]], **kw: Any) -> str:
    page = movement.page(rows, {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05), **kw)
    return page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]


def _node(*parts: str) -> Any:
    """Run the stand-in browser and ``parts`` in node; the last prints one JSON value."""
    out = subprocess.run(
        [NODE or "node", "-e", "\n".join([BROWSER, *parts])],
        capture_output=True,
        text=True,
        check=False,
    )
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout)


# One corner with two crashes, and a crash away from any corner.
CORNER = {"i": 7, "lat": 34.05, "lon": -118.05, "n": "A / B", "w": []}
AT_CORNER = [_crash(si=7), _crash(si=7, pk="other")]
AWAY = _crash(34.03, -118.07)


@pytest.mark.parametrize("zoom", LEVELS.values(), ids=LEVELS.keys())
def test_a_pop_up_stays_open_when_the_map_moves_to_fit_it(zoom: int) -> None:
    # The map moves to bring an opened pop-up inside it, and every mark is drawn again
    # when a move ends.  A mark that leaves the map closes its pop-up, so the pop-up
    # used to close a moment after it opened.
    found = _node(
        _page_script([*AT_CORNER, AWAY], sites=[CORNER]),
        f"T_.view({zoom});const of=m=>m.of===DATA[2],was=layer.getLayers().find(of);"
        "was.openPopup();const p=was.getPopup(),first=p.said,drawn=T_.crashes().length;"
        # The move that fits it in: the window shifts a little, at the same zoom.
        f"T_.view({zoom},{{s:34.01,w:-118.09,n:34.11,e:-117.99}});"
        "const now=layer.getLayers().filter(of),out={open:p.open,same:now[0].getPopup()===p,"
        "bound:p.source===now[0],old:was===now[0],marks:now.length,drawn:[drawn,T_.crashes().length],"
        "said:[T_.text(first),T_.text(p.said)],pans:p.pans,at:p.at,auto:p.options.autoPan};"
        # A filter that leaves the crash out takes its mark away, and the pop-up with it.
        "T_.set('y0',2023);out.closed=!p.open;out.left=layer.getLayers().filter(of).length;"
        "console.log(JSON.stringify(out));",
    )
    # The same pop-up, still open, on the crash's new mark; the old mark is gone and
    # nothing is drawn twice.
    assert found["open"] and found["same"] and found["bound"] and not found["old"]
    assert found["marks"] == 1 and found["drawn"][0] == found["drawn"][1]
    assert "Main Street" in found["said"][0] and found["said"][1] == found["said"][0]
    assert found["at"] == [34.03, -118.07]
    # The map was moved for it once, when it opened: the drawing does not move it again
    # (after a reader drags the map, the pop-up may be partly out of it), and the pop-up
    # is left able to move the map the next time it is opened.
    assert found["pans"] == 1 and found["auto"] is True
    assert found["closed"] and found["left"] == 0


def test_an_open_pop_up_follows_its_crash_to_the_collision_diagram() -> None:
    # Zoomed in, a crash at a corner is drawn as a diagram at the corner, not as a dot
    # where it was recorded: the pop-up moves there with it.  A corner's own pop-up
    # closes, since a corner has no mark among the diagrams.
    found = _node(
        _page_script([_crash(34.0504, -118.0503, si=7), AWAY], sites=[CORNER]),
        "T_.view(15);const one=layer.getLayers().find(m=>m.of===DATA[0]);one.openPopup();"
        "const p=one.getPopup(),from=p.at.slice();T_.view(18);"
        "const out={open:p.open,from,to:p.at,kind:[one.kind,p.source.kind],"
        "said:T_.text(p.said)};"
        "T_.view(15);const its=layer.getLayers().find(m=>m.of===SITE[7]);its.openPopup();"
        "const q=its.getPopup();out.corner=T_.text(q.said);T_.view(18);out.gone=!q.open;"
        "console.log(JSON.stringify(out));",
    )
    assert found["open"] and found["kind"] == ["circle", "marker"]
    assert found["from"] == [34.0504, -118.0503] and found["to"] == [34.05, -118.05]
    assert found["said"].startswith("Main Street Mar 2022, 8 am")
    assert found["corner"].startswith("A / B 1 cyclist crash, 2022") and found["gone"]


# Corners of the list near the window's top right and bottom left, and at its middle;
# the window is 1000 by 600 pixels and a pop-up in it 300 by 150.
EDGES: list[dict[str, Any]] = [
    {"i": 1, "lat": 34.098, "lon": -118.002, "n": "Top / Right", "w": []},  # at (980, 12)
    {"i": 2, "lat": 34.004, "lon": -118.098, "n": "Bottom / Left", "w": []},  # at (20, 576)
    {"i": 3, "lat": 34.05, "lon": -118.05, "n": "Mid / Way", "w": []},  # at (500, 300)
]


def test_a_pop_up_from_the_list_of_intersections_opens_inside_the_map() -> None:
    # A row of the list opens its corner's pop-up without moving the map, which would
    # change the list under the reader's pointer; so the pop-up was cut off by the map's
    # edge wherever the corner was near one.  It is placed inside the map instead.
    rows = [_crash(s["lat"], s["lon"], si=s["i"]) for s in EDGES]
    found = _node(
        _page_script(rows, sites=EDGES),
        "let moved=0;for(const f of ['setView','fitBounds'])T_.map[f]=()=>{moved++;return T_.map;};"
        "const out={};for(const i of [1,2,3]){"
        "T_.ids.panel.listeners.click.forEach(f=>f({preventDefault(){},"
        'target:{closest:q=>q==="tr[data-si]"?{dataset:{si:String(i)}}:null}}));'
        "const p=T_.map._popup,el=p.getElement(),[w,h]=T_.popSize,[dx,dy]=p.options.offset,"
        "c=T_.map.latLngToContainerPoint(p.at),left=c.x+dx-w/2,bottom=c.y+dy-20;"
        # Leaflet puts a pop-up's lower edge 20 pixels above its place less the offset.
        "out[i]={box:[left,bottom-h,left+w,bottom].map(Math.round),under:el.classList.contains('under'),"
        "tip:el.querySelector('.leaflet-popup-tip-container').style.marginLeft,"
        "said:T_.text(p.said),pans:p.pans,open:p.open,high:p.options.maxHeight};}"
        "T_.view(14);out.after=T_.map._popup.open;out.moved=moved;console.log(JSON.stringify(out));",
    )
    for corner in ("1", "2", "3"):
        left, top, right, bottom = found[corner]["box"]
        assert 0 <= left and right <= 1000 and 0 <= top and bottom <= 600, found[corner]
        assert found[corner]["open"] and found[corner]["pans"] == 0
    # Under the corner at the top, where there is no room above, and over the others;
    # in from the right edge, in from the left, and where any pop-up would be.
    assert found["1"]["box"] == [694, 25, 994, 175] and found["1"]["under"]
    assert found["2"]["box"] == [6, 413, 306, 563] and not found["2"]["under"]
    assert found["3"]["box"] == [350, 137, 650, 287] and not found["3"]["under"]
    # The tip stays on the corner: 20 pixels left of the pop-up's middle is on it, and a
    # pop-up moved sideways has its tip moved back, as far as the pop-up's width allows.
    assert [found[c]["tip"] for c in ("1", "2", "3")] == ["106px", "-146px", "-20px"]
    # No taller than the room on the side it opens on, so that it fits there.
    assert [round(found[c]["high"]) for c in ("1", "2", "3")] == [528, 516, 240]
    assert found["3"]["said"].startswith("Mid / Way 1 cyclist crash, 2022")
    # The map was not moved, and a later drawing leaves the pop-up open.
    assert found["moved"] == 0 and found["after"]


def test_a_pop_up_is_no_wider_than_a_narrow_map() -> None:
    # A full pop-up is 380 pixels of text and its frame: wider than a phone's map.
    found = _node(
        "T_.map._size={x:390,y:506};",
        _page_script([AWAY]),
        # A pop-up is sized when it is laid out, for the map as it then is: read once open.
        "console.log(JSON.stringify(T_.crashes().map(m=>m.openPopup().getPopup().options)));",
    )
    assert [(o["maxWidth"], o["maxHeight"]) for o in found] == [(330, 446)]


@pytest.mark.parametrize("hashed", [True, False], ids=["framed", "opening"])
def test_the_recorded_crashes_open_framed_on_the_citys_crashes(hashed: bool) -> None:
    # The map opened at one zoom about the city's middle, with most of a larger city's
    # crashes out of view.  It is framed on the city's own crashes, each where the city
    # view draws it (a crash at a corner, at the corner), unless the address gives a framing.
    rows = [
        _crash(34.02, -118.08),
        _crash(34.0701, -118.0302, si=7),
        _crash(34.3, -118.4, la=False),  # in the area, outside the city
    ]
    corner = {"i": 7, "lat": 34.07, "lon": -118.03, "n": "A / B", "w": []}
    found = _node(
        ('location.hash="#34.06,-118.04,17";' if hashed else "")
        + "T_.map.fits=[];T_.map.fitBounds=function(b,o){this.fits.push([b,o]);return this;};",
        _page_script(rows, sites=[corner]),
        "console.log(JSON.stringify({fits:T_.map.fits,zoom:T_.map.getZoom(),snap:T_.map.options.zoomSnap}))",
    )
    if hashed:
        assert found == {"fits": [], "zoom": 17, "snap": 1}
        return
    [(points, options)] = found["fits"]
    assert points == [[34.02, -118.08], [34.07, -118.03]]
    assert options["maxZoom"] == 14 and options["animate"] is False
    assert found["snap"] == 1  # quarter steps for the framing only


def test_a_framing_read_from_the_address_keeps_its_quarter_step_of_zoom() -> None:
    # The page writes its framing into the address, and a framing it made itself is in
    # quarter steps of zoom.  Read back with the map's whole steps, 12.5 became 13, and
    # the reloaded page showed less than the one first opened.
    found = _node(
        # The map takes the options it is made with, as Leaflet's does, and notes the
        # steps of zoom in force when it is first placed.
        'location.hash="#34.06,-118.04,12.5";'
        "window.L.map=(id,o)=>{T_.map.options={...o};const s_=T_.map.setView;"
        "T_.map.setView=function(c,z){T_.placed=T_.placed||[c,z,this.options.zoomSnap];"
        "return s_.call(this,c,z);};return T_.map;};",
        _page_script([AWAY]),
        "console.log(JSON.stringify([T_.placed,T_.map.options.zoomSnap,T_.map.getZoom()]))",
    )
    placed, snap, zoom = found
    assert placed == [[34.06, -118.04], 12.5, 0.25]
    assert (snap, zoom) == (1, 12.5)  # whole steps from then on


def test_a_page_with_no_crash_in_the_city_opens_where_it_was_centred() -> None:
    found = _node(
        "T_.map.fits=0;T_.map.fitBounds=function(){this.fits++;return this;};",
        _page_script([_crash(la=False)]),
        "console.log(JSON.stringify(T_.map.fits))",
    )
    assert found == 0


def _rect(left: float, top: float, right: float, bottom: float) -> str:
    box = {"left": left, "top": top, "right": right, "bottom": bottom}
    return json.dumps({**box, "width": right - left, "height": bottom - top})


# The map, the key and the credits as a browser lays them out, on a desktop with the key
# open and on a phone with it closed: (left, top, right, bottom) in pixels.
SCREENS = {
    "desktop": ((0, 100, 880, 955), (630, 500, 870, 911), (0, 921, 880, 955), [266, 50]),
    "phone": ((0, 300, 390, 806), (325, 678, 380, 712), (0, 722, 390, 806), [81, 100]),
}


@pytest.mark.parametrize("view", ["risk", "unusual", "crashes"])
@pytest.mark.parametrize("screen", SCREENS)
def test_a_framing_leaves_room_for_the_key_and_the_credits(screen: str, view: str) -> None:
    # The key and the credits lie over the map's bottom right corner, and a corner of
    # the list framed with the same margin all round could open underneath them.
    whole, key, credits, room = SCREENS[screen]
    marks = [{"r": 1, "c": 1, "n": "A / B", "lat": 34.05, "lon": -118.05, "w": "why"}]
    corners = {"y": "2019–2024", "c": [{**marks[0], "si": 7, "x": 1.2, "v": True}]}
    found = _node(
        f'location.search="?view={view}";T_.ids.map.rect={_rect(*whole)};'
        f"T_.credits.rect={_rect(*credits)};"
        f'window.L.DomUtil.create=()=>Object.assign(T_.el("legend"),{{rect:{_rect(*key)}}});'
        "T_.map.fits=[];T_.map.fitBounds=function(b,o){this.fits.push(o);return this;};"
        "const g_=window.L.layerGroup;"
        "window.L.layerGroup=()=>Object.assign(g_(),{remove(){return this;}});",
        _page_script([AWAY], ranked=marks, unusual=corners),
        # On paper neither is on the map, and the margin is the same all round.
        "inPrint=true;const paper=clear();inPrint=false;"
        "console.log(JSON.stringify({fits:T_.map.fits,paper,view:shown()}))",
    )
    assert found["view"] == view
    [options] = found["fits"]
    # The open key, narrow and tall, is cleared from the right, and the closed one too;
    # the credits, a strip along the bottom, from below: each by its size and 16 pixels,
    # the radius of the largest circle.
    assert options["paddingTopLeft"] == [24, 24] and options["paddingBottomRight"] == room
    assert "padding" not in options and found["paper"] == [24, 24]


def test_the_open_key_is_no_taller_than_the_room_the_map_has_for_it() -> None:
    # Its height was limited by the screen's, not the map's: on a phone, where the map
    # is part of the screen, the open key ran off the map's top with its "Key" line, and
    # could not be closed.  It is kept between the background chooser and the credits.
    found = _node(
        _page_script([AWAY]),
        "const kb=lg.getContainer().querySelector('.kb'),out=[kb.style.maxHeight];"
        f"bg.getContainer().rect={_rect(120, 310, 380, 372)};"
        f"for(const top of [722,400]){{T_.credits.rect={_rect(0, 0, 390, 84)};"
        "T_.credits.rect.top=top;T_.map.fire('resize');out.push(kb.style.maxHeight);}"
        "console.log(JSON.stringify(out));",
    )
    # 722 - 372 is the room; 64 of it is the key's frame, its "Key" line and a gap at
    # each end.  The key keeps a little height however short the map.
    assert found == ["60px", "286px", "60px"]
    template = (Path(movement.__file__).parent / "movement_map.html").read_text()
    assert ".legend .kb{overflow-y:auto}" in template and "100vh - 260px" not in template


def test_a_long_filter_does_not_make_a_narrow_page_scroll_sideways() -> None:
    # The wrong-side menu's longest choice is wider than a 320 pixel screen has room
    # for beside its label; a menu may shrink to the line it is on.  (Layout is not run
    # here: this keeps the rule in the page.)
    template = (Path(movement.__file__).parent / "movement_map.html").read_text()
    assert "select{min-width:0;max-width:100%}" in template
    assert "font-size:13px;max-width:100%}" in template
    # On a phone the open filters are a row of the header in their own right.  Left to
    # its own least width, that row was as wide as its widest filter with the menu at
    # full width (414 pixels: the label, the definition's button and the wrong-side menu),
    # and the page scrolled sideways while the filters were open.  The row may be as
    # narrow as the header, a filter with a definition no wider than the row, and its
    # menu shrinks while its label keeps its words on one line.
    row = re.search(r"#filters\.open\{[^}]*\}", PHONE)
    assert row and "flex-basis:100%;min-width:0;" in row.group()
    assert ".f{display:inline-flex;gap:5px;align-items:center;max-width:100%;" in template
    assert ".f label{flex:none}.f select{flex:0 1 auto}" in PHONE


@pytest.mark.parametrize(("view", "row"), [("risk", "rk"), ("unusual", "un")])
def test_a_model_corner_s_pop_up_fits_the_map_it_opens_in(view: str, row: str) -> None:
    # The corners of the two model views are bound to their pop-ups once, as the page
    # opens, and were left at Leaflet's own size: 347 pixels across, in a phone's map of
    # 320.  Every pop-up is now laid out to fit the map as it is when it opens, however
    # it was bound.
    ranked = [{"r": 1, "c": 1, "n": "C / D", "lat": 34.06, "lon": -118.04, "w": "why"}]
    corner = {"c": 1, "si": 7, "n": "A / B", "lat": 34.05, "lon": -118.05, "x": 1.2, "v": True}
    unusual = {"y": "2019–2024", "c": [corner | {"w": "3 bike crashes recorded."}]}
    found = _node(
        "const g_=window.L.layerGroup;"
        "window.L.layerGroup=()=>Object.assign(g_(),{remove(){return this;}});",
        _page_script([AWAY], ranked=ranked, unusual=unusual),
        # The window is made a phone's after the page has opened; then a row of the list.
        f"T_.set('view','{view}');T_.map._size={{x:320,y:420}};"
        "T_.ids.panel.listeners.click.forEach(f=>f({preventDefault(){},"
        f'target:{{closest:q=>q==="tr[data-{row}]"?{{dataset:{{{row}:"1"}}}}:null}}}}));'
        "const p=T_.map._popup,out={open:p.open,said:T_.text(p.said),"
        "size:[p.options.maxWidth,p.options.maxHeight]};"
        # And every other mark with a pop-up, in whichever view it is drawn.
        "out.all=T_.groups.flatMap(g=>g._items).filter(m=>m.getPopup&&m.getPopup())"
        ".map(m=>{const o=m.openPopup().getPopup().options;return [o.maxWidth,o.maxHeight];});"
        "console.log(JSON.stringify(out));",
    )
    assert found["open"] and ("C / D" if view == "risk" else "A / B") in found["said"]
    # 60 pixels less than the map each way: the pop-up's frame, its tip and a little air.
    assert found["size"] == [260, 360]
    assert len(found["all"]) >= 2 and all(size == [260, 360] for size in found["all"])


@pytest.mark.parametrize(("view", "row"), [("risk", "rk"), ("unusual", "un"), ("crashes", "si")])
def test_an_open_pop_up_is_laid_out_again_when_the_map_changes_size(view: str, row: str) -> None:
    # A pop-up takes its size from the map when it is laid out.  Opened in a wide map and
    # left open while the window was narrowed, it kept the wide map's size: 427 pixels
    # across in a map of 380.  The map's change of size now lays the open pop-up out again.
    ranked = [{"r": 1, "c": 1, "n": "C / D", "lat": 34.06, "lon": -118.04, "w": "why"}]
    corner = {"c": 1, "si": 7, "n": "A / B", "lat": 34.05, "lon": -118.05, "x": 1.2, "v": True}
    unusual = {"y": "2019–2024", "c": [corner | {"w": "3 bike crashes recorded."}]}
    script = (
        _page_script([_crash(s["lat"], s["lon"], si=s["i"]) for s in EDGES], sites=EDGES)
        if view == "crashes"
        else _page_script([AWAY], ranked=ranked, unusual=unusual)
    )
    found = _node(
        "const g_=window.L.layerGroup;"
        "window.L.layerGroup=()=>Object.assign(g_(),{remove(){return this;}});",
        script,
        f"T_.set('view','{view}');"
        "T_.ids.panel.listeners.click.forEach(f=>f({preventDefault(){},"
        f'target:{{closest:q=>q==="tr[data-{row}]"?{{dataset:{{{row}:"1"}}}}:null}}}}));'
        "const wide=T_.map._popup,out={wide:wide.options.maxWidth,said:T_.text(wide.said)};"
        "T_.map._size={x:380,y:600};T_.map.fire('resize');const p=T_.map._popup;"
        "out.open=p.open;out.narrow=p.options.maxWidth;out.same=T_.text(p.said)===out.said;"
        # With no pop-up open, a change of size opens none.
        "T_.map.closePopup();T_.map._popup=null;T_.map.fire('resize');"
        "out.none=T_.map._popup===null;console.log(JSON.stringify(out));",
    )
    assert found["wide"] == 380  # a full pop-up, in the map of 1000 pixels it opened in
    assert found["open"] and found["same"] and found["none"]
    assert found["narrow"] == 320  # 60 less than the map, as a pop-up opened in it would be


def test_a_list_pop_up_closes_when_a_change_of_size_takes_its_corner_off_the_map() -> None:
    # A pop-up from the list of intersections is placed afresh when the map changes
    # size.  A window made shorter can leave its corner outside the map, and its row
    # out of the list: placed for a corner 117 pixels above the map, the pop-up showed
    # only its lower edge.  It closes instead.
    rows = [_crash(s["lat"], s["lon"], si=s["i"]) for s in EDGES]
    found = _node(
        _page_script(rows, sites=EDGES),
        "T_.ids.panel.listeners.click.forEach(f=>f({preventDefault(){},"
        'target:{closest:q=>q==="tr[data-si]"?{dataset:{si:"1"}}:null}}));'
        "const p=T_.map._popup,out={opened:p.open};"
        # The map made shorter about its middle: what it shows ends below the corner.
        "const b=T_.map._b,lat=p.at[0];T_.map._b={...b,n:lat-(lat-b.s)/2};"
        "T_.map._size={x:1000,y:300};T_.map.fire('resize');"
        "out.open=p.open;out.other=T_.map._popup!==p&&!!T_.map._popup&&T_.map._popup.open;"
        "console.log(JSON.stringify(out));",
    )
    assert found["opened"] and not found["open"] and not found["other"]


@pytest.mark.parametrize("start", ["address", "framed", "risk"])
def test_a_print_leaves_the_view_and_the_address_as_it_found_them(start: str) -> None:
    # A framing is in quarter steps of zoom, and the map otherwise goes in whole steps.
    # Laid out for printing and put back in whole steps, a map at 12.25 came back at 12
    # and one at 12.5 at 13, with the address rewritten to match.
    ranked = [{"r": 1, "c": 1, "n": "A / B", "lat": 34.05, "lon": -118.05, "w": "why"}]
    found = _node(
        ('location.hash="#34.06,-118.04,12.25";' if start == "address" else "")
        + ('location.search="?view=risk";' if start == "risk" else "")
        # As in Leaflet, a framing, a placing and a change of size each end in a move; the
        # page writes the view into the address when a move ends.  The first framing made
        # is at 12.5 and any later one (a print's) at 11.
        + "T_.wrote=[];history.replaceState=(a,b,h)=>{T_.wrote.push(h);location.hash=h;};"
        "T_.map.fits=0;T_.map.fitBounds=function(){this._z=++this.fits>1?11:12.5;"
        "this.fire('moveend');return this;};const s_=T_.map.setView;"
        "T_.map.setView=function(c,z,o){s_.call(this,c,z,o);T_.put=[c,o];"
        "this.fire('moveend');return this;};"
        "T_.map.invalidateSize=function(){this.fire('moveend');return this;};"
        "const g_=window.L.layerGroup;"
        "window.L.layerGroup=()=>Object.assign(g_(),{remove(){return this;}});",
        _page_script([AWAY], ranked=ranked),
        "T_.ids.who.selectedOptions=[{text:'all ages'}];T_.ids.area.selectedOptions=[{text:'city'}];"
        "const now=()=>[T_.map.getZoom(),location.hash],centre=T_.map.getCenter();"
        "const before=now(),n=T_.wrote.length;toPrint();const during=now(),fits=T_.map.fits;"
        "fromPrint();console.log(JSON.stringify({before,during,after:now(),fits,centre,"
        "wrote:T_.wrote.slice(n),put:T_.put,snap:T_.map.options.zoomSnap}));",
    )
    zoom = 12.25 if start == "address" else 12.5
    assert found["before"] == [zoom, f"#34.05000,-118.05000,{zoom}"]
    assert found["after"] == found["before"]
    # The map is put back at the centre it had, exactly (told plainly, Leaflet may stop
    # a pixel short of a centre), and goes in whole steps of zoom again.
    assert found["put"] == [found["centre"], {"reset": True}] and found["snap"] == 1
    # The address keeps the screen's view all the while: a print's is never written to it.
    assert found["during"][1] == found["before"][1]
    assert all(written == found["before"][1] for written in found["wrote"])
    if start == "risk":
        # The risky intersections are framed anew for the paper, as they were before.
        assert found["fits"] == 2 and found["during"][0] == 11
    else:
        assert found["fits"] == (start == "framed") and found["during"][0] == zoom


# What follows is the crash map on phones and by keyboard.
TEMPLATE = (Path(movement.__file__).parent / "movement_map.html").read_text()
# The styles of a screen up to 760 pixels wide.
PHONE = TEMPLATE.partition("@media (max-width:760px){")[2].partition("body.printing #credits")[0]
LAYERS = (
    "const g_=window.L.layerGroup;"
    "window.L.layerGroup=()=>Object.assign(g_(),{remove(){return this;}});"
)
RANKED = [{"r": 1, "c": 1, "n": "C / D", "lat": 34.06, "lon": -118.04, "w": "why"}]
ODD = {"c": 1, "si": 7, "n": "A / B", "lat": 34.05, "lon": -118.05, "x": 1.2, "v": True}
UNUSUAL = {"y": "2019–2024", "c": [ODD | {"w": "3 bike crashes recorded."}]}
# A click on a row of a list, by a pointer (detail 1) or by Enter or Space on its button (0).
ROW = (
    "const row=(kind,id,detail)=>T_.ids.panel.listeners.click.forEach(f=>f({detail,"
    "preventDefault(){},target:{closest:q=>q==='tr[data-'+kind+']'?{dataset:{[kind]:String(id)}}:null}}));"
    "const keyed=k=>T_.ids.panel.querySelectorAll('[data-f]').find(e=>e.dataset.f===k);"
)


def test_on_a_phone_the_filters_wait_behind_a_button() -> None:
    # The filters and the site's bar took 411 of a phone's 844 pixels before the map.
    # Up to 760 pixels wide they are behind a "Filters" button, closed as the page opens;
    # what is shown and the count of crashes stay in sight.
    found = _node(
        LAYERS,
        _page_script([AWAY, _crash()], ranked=RANKED),
        "const f=T_.ids.filters,b=T_.ids.ftog,is=()=>[f.classList.contains('open'),"
        "b.attrs['aria-expanded']||'false',b.textContent,b.hidden,f.hidden];const out=[is()];"
        "b.fire('click');out.push(is());T_.set('dk',true);T_.set('who','adult');out.push(is());"
        "b.fire('click');out.push(is());T_.set('view','risk');out.push(is());"
        "console.log(JSON.stringify(out));",
    )
    opened, shown, two_set, closed, risk = found
    assert opened == [False, "false", "Filters", False, False]
    assert shown == [True, "true", "Filters", False, False]
    # Closed, the button says how many filters are set: they are out of sight.
    assert two_set[2] == "Filters (2 set)" and closed == [
        False,
        "false",
        "Filters (2 set)",
        *[False] * 2,
    ]
    # No filter bears on the model's corners: there the button is put away with them.
    assert risk[3:] == [True, True]
    button = '<button id="ftog" type="button" aria-expanded="false" aria-controls="filters">'
    assert button in TEMPLATE
    assert "#ftog{display:inline-block}#filters:not(.open){display:none}" in PHONE
    assert "#ftog,#credits,.cs{display:none}" in TEMPLATE.replace(PHONE, "")  # not on a wide screen
    # The Show control and the count are outside what the button puts away.
    bar = TEMPLATE[TEMPLATE.index("<header>") : TEMPLATE.index("</header>")]
    put_away = bar[bar.index('<span id="filters">') : bar.index('</span>\n<button id="print"')]
    assert 'id="who"' in put_away and 'id="reset"' in put_away
    assert (
        'id="view"' not in put_away and 'id="count"' not in put_away and 'id="ftog"' not in put_away
    )


def test_a_phone_s_map_has_one_line_of_credits_and_the_whole_under_the_lists() -> None:
    # The credits wrapped to five lines on a phone's map, over the scale bar.
    page = movement.page([AWAY], {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05), [])
    short = '<span class="cs">&copy; OpenStreetMap | <a href="#credits">Data credits</a></span>'
    assert short in page and ".cw{display:none}.cs{display:inline}" in PHONE
    assert ".leaflet-control-attribution{white-space:nowrap}" in PHONE
    whole = page[page.index('<footer id="credits"') : page.index("</footer>")]
    assert (
        "OpenStreetMap contributors (ODbL)" in whole and html.escape(movement.REAL_CREDIT) in whole
    )
    assert "#credits{display:block" in PHONE and "body.printing #credits{display:none}" in TEMPLATE


YEARS = [_crash(y=year) for year in (2020, 2021, 2022, 2023, 2024)]


@pytest.mark.parametrize(
    ("first", "last", "reason", "faulty"),
    [
        (2024, 2020, "From year 2024 is after To year 2020, so no crash can match.", "both"),
        (
            2030,
            2031,
            "From year 2030 is after the records. To year 2031 is after the records.",
            "both",
        ),
        (2019, 2024, "From year 2019 is before the records.", "first"),
        (2020, 2025, "To year 2025 is after the records.", "last"),
        ("", 2024, "Give a From year.", "first"),
        (2021, "", "Give a To year.", "last"),
        ("abc", 2024, "Give a From year.", "first"),
        ("2020.5", 2024, "From year 2020.5 is not a whole year.", "first"),
    ],
    ids=["reversed", "both outside", "before", "after", "no first", "no last", "no number", "part"],
)
def test_years_that_the_fields_would_not_pass_say_why(
    first: Any, last: Any, reason: str, faulty: str
) -> None:
    # Reversed years gave "0 cyclist crashes match the filters" and a panel reading "0 of
    # the 0 crashes" over empty tables, as a search that found nothing would.  And a year
    # outside the records' (the fields' least and greatest, so the browser marks it
    # invalid) gave a count as if nothing were wrong.  Each such state says why, marks
    # the field at fault, and shows no crash: years at fault are not applied.
    found = _node(
        _page_script(YEARS),
        "const wrong=i=>T_.ids[i].attrs['aria-invalid'];"
        "const is=()=>[T_.count(),T_.panel(),[wrong('y0'),wrong('y1')],T_.crashes().length];"
        f"const out=[is()];T_.set('y0',{json.dumps(first)});T_.set('y1',{json.dumps(last)});"
        "out.push(is());T_.set('y0',2021);T_.set('y1',2023);out.push(is());"
        "console.log(JSON.stringify(out));",
    )
    opened, wrong, right = found
    assert opened[0].startswith("5 cyclist crashes match") and opened[2:] == [["false", "false"], 5]
    count, panel, invalid, drawn = wrong
    assert count == f"{reason} The records run from 2020 to 2024."
    assert panel == f'No crashes to show {count} "Reset filters" puts every filter back.'
    assert invalid == [str(faulty != "last").lower(), str(faulty != "first").lower()]
    assert drawn == 0
    assert right[0].startswith("3 cyclist crashes match") and right[2:] == [["false", "false"], 3]
    assert "In view 3 of the 3 crashes" in right[1]
    # Each year field has a name of its own.
    assert '<label>From year <input type="number" id="y0"></label>' in TEMPLATE
    assert '<label>To year <input type="number" id="y1"></label>' in TEMPLATE


def test_reset_filters_puts_every_filter_back() -> None:
    rows = [*YEARS, _crash(pk="other")]
    found = _node(
        _page_script(rows),
        "const ids=['who','area','y0','y1','mv','ws'],is=()=>[ids.map(i=>String(T_.ids[i].value)),"
        "[T_.ids.com.checked,T_.ids.dk.checked],T_.count(),T_.ids.ftog.textContent,"
        "T_.crashes().filter(x=>x.o.fillOpacity<.5).length,hi];const out=[is()];T_.view(15);"
        f"T_.pick({json.dumps(HOOK)});out.push(is());T_.ids.reset.fire('click');out.push(is());"
        "T_.set('who','adult');T_.set('area','la');T_.set('y0',2021);T_.set('y1',2023);"
        "T_.set('mv','turn');T_.set('ws','either');T_.set('com',true);T_.set('dk',true);"
        "T_.set('dk',false);out.push(is());"
        "T_.ids.reset.fire('click');out.push(is());console.log(JSON.stringify(out));",
    )
    opened, picked, let_go, changed, back = found
    # A picked pattern is let go as well.
    assert picked[4:] == [1, HOOK] and let_go[4:] == [0, ""]
    assert opened[:2] == [["all", "all", "2020", "2024", "", ""], [False, False]]
    assert changed[:2] == [["adult", "la", "2021", "2023", "turn", "either"], [True, False]]
    assert changed[3] == "Filters (7 set)"
    # Every filter as the page opened with it, and all six crashes drawn.
    assert back[:2] == opened[:2] and back[3:] == ["Filters", 0, ""]
    assert back[2].startswith("6 cyclist crashes match")
    assert '<button id="reset" type="button">Reset filters</button>' in TEMPLATE


def test_each_row_of_a_list_holds_a_button() -> None:
    # Pattern rows and the rows of "Crashes in view" could not be reached by Tab, and the
    # other lists' rows held links, which Space does not work.  Each row now holds a
    # button, with a key by which the focus finds it again.
    found = _node(
        LAYERS,
        _page_script(
            [*AT_CORNER, _crash(si=7), AWAY], sites=[CORNER], ranked=RANKED, unusual=UNUSUAL
        ),
        "const out={city:T_.ids.panel.innerHTML};T_.view(15);"
        f"T_.pick({json.dumps(HOOK)});out.near=T_.ids.panel.innerHTML;"
        "T_.set('view','risk');out.risk=T_.ids.panel.innerHTML;"
        "T_.set('view','unusual');out.unusual=T_.ids.panel.innerHTML;console.log(JSON.stringify(out));",
    )
    hook = html.escape(HOOK)
    button = '<button type="button" class="rb'
    assert f'{button}" data-f="k:{hook}" aria-pressed="false">{hook}' in found["city"]
    assert (
        f'<tr data-si="7"><td class="n">3</td><td>{button} go" data-f="si:7">A / B<'
        in found["city"]
    )
    assert f'{button}" data-f="k:{hook}" aria-pressed="true">' in found["near"]  # the one picked
    assert (
        f'<tr data-cr="3"><td>Mar 2022, 8 am</td><td>{button} go" data-f="cr:3">Main Street<'
        in found["near"]
    )
    assert found["near"].count("<tr data-cr=") == 4
    assert (
        f'<tr data-rk="1" style="cursor:pointer"><td class="n">1</td><td>{button} go" data-f="rk:1">C / D<'
        in found["risk"]
    )
    assert f'<td class="n">1</td><td>{button} go" data-f="un:1">A / B<' in found["unusual"]
    for panel in found.values():
        assert '<a href="#"' not in panel


@pytest.mark.parametrize("zoom", [15, 18], ids=["dot", "diagram"])
def test_a_row_of_crashes_in_view_opens_its_crash_without_moving_the_map(zoom: int) -> None:
    # The rows were plain text.  One opens its crash's pop-up where the crash is drawn,
    # as a row of the list of intersections does: a moved map would change the list.
    found = _node(
        _page_script([_crash(34.0504, -118.0503, si=7), AWAY], sites=[CORNER]),
        ROW,
        "let moved=0;for(const f of ['setView','fitBounds'])T_.map[f]=()=>{moved++;return T_.map;};"
        f"T_.view({zoom});row('cr',0,1);const p=T_.map._popup,one=DATA[0];"
        "console.log(JSON.stringify({open:p.open,said:T_.text(p.said),at:p.at,pans:p.pans,moved,"
        "drawn:T_.map.containerPointToLatLng(T_.map.latLngToContainerPoint([34.05,-118.05])"
        ".add([one.ox,one.oy-6]))}));",
    )
    assert found["open"] and found["said"].startswith("Main Street Mar 2022, 8 am")
    assert found["moved"] == 0 and found["pans"] == 0
    if zoom == 15:  # its own dot, where it was recorded
        assert found["at"] == [34.0504, -118.0503]
    else:  # the crash point of its diagram at the corner
        assert found["at"] == pytest.approx([found["drawn"]["lat"], found["drawn"]["lng"]])


def test_the_focus_stays_with_its_row_when_the_list_is_rebuilt() -> None:
    # The list is rebuilt at every drawing, and the focus was left at the top of the page.
    found = _node(
        _page_script([*AT_CORNER, AWAY], sites=[CORNER]),
        ROW,
        "const out={},here=()=>T_.focused===T_.ids.panel?'the list':T_.focused.dataset.f||T_.focused.id;"
        "const first=keyed('si:7');first.focus();T_.view(14,{s:34.01,w:-118.09,n:34.11,e:-117.99});"
        "out.kept=[here(),T_.focused!==first,T_.focused.inside===T_.ids.panel];"
        # The corner leaves the window, and its row the list.
        "T_.view(14,{s:34.2,w:-118.1,n:34.3,e:-118.0});out.gone=[here(),T_.ids.panel.tabIndex];"
        # A focus that is not in the list is left where it is.
        "T_.ids.who.focus();T_.view(14,{s:34.01,w:-118.09,n:34.11,e:-117.99});out.outside=here();"
        # A picked pattern is let go by its own button, which then goes: back to the pattern's row.
        f"T_.pick({json.dumps(HOOK)});document.getElementById('unpick').fire('click');"
        "out.unpicked=here();console.log(JSON.stringify(out));",
    )
    assert found["kept"] == ["si:7", True, True]
    assert found["gone"] == ["the list", -1]
    assert found["outside"] == "who"
    assert found["unpicked"] == f"k:{HOOK}"


@pytest.mark.parametrize(("view", "kind"), [("crashes", "si"), ("risk", "rk"), ("unusual", "un")])
def test_a_pop_up_chosen_by_keyboard_is_read_and_escape_goes_back_to_its_row(
    view: str, kind: str
) -> None:
    # Chosen with Enter or Space, a row's pop-up takes the focus, so that a screen reader
    # reads it; Escape closes it and goes back to the row.  A pointer leaves the focus be.
    number = 7 if kind == "si" else 1
    found = _node(
        LAYERS,
        _page_script([*AT_CORNER, AWAY], sites=[CORNER], ranked=RANKED, unusual=UNUSUAL),
        ROW,
        f"T_.set('view','{view}');const out={{}};T_.ids.who.focus();row('{kind}',{number},1);"
        "out.pointer=T_.focused.id;"
        f"row('{kind}',{number},0);const p=T_.map._popup,box=p.getElement();"
        "out.read=[T_.focused===box.querySelector('.leaflet-popup-content'),T_.focused.tabIndex,p.open];"
        "box.onkeydown({key:'Enter',stopPropagation(){}});out.other=p.open;"
        "box.onkeydown({key:'Escape',stopPropagation(){}});"
        "out.back=[p.open,T_.focused.dataset.f,T_.focused.inside===T_.ids.panel];"
        "console.log(JSON.stringify(out));",
    )
    assert found["pointer"] == "who"
    assert found["read"] == [True, -1, True] and found["other"]
    assert found["back"] == [False, f"{kind}:{number}", True]


@pytest.mark.parametrize(("view", "kind"), [("crashes", "si"), ("risk", "rk"), ("unusual", "un")])
def test_a_pop_up_chosen_by_keyboard_keeps_the_focus_when_the_map_changes_size(
    view: str, kind: str
) -> None:
    # A list's pop-up is placed afresh when the map changes size: a new pop-up, which
    # had neither the focus nor Escape, so the focus fell to the top of the page and
    # Escape did nothing.  The pop-up that takes its place has both.
    number = 7 if kind == "si" else 1
    found = _node(
        LAYERS,
        _page_script([*AT_CORNER, AWAY], sites=[CORNER], ranked=RANKED, unusual=UNUSUAL),
        ROW,
        "const resize=x=>{T_.map._size={x,y:600};T_.map.fire('resize');return T_.map._popup;};"
        "const words=p=>p.getElement().querySelector('.leaflet-popup-content');"
        f"T_.set('view','{view}');row('{kind}',{number},0);const first=T_.map._popup,p=resize(780);"
        "const out={open:p.open,fresh:p!==first,read:T_.focused===words(p)};"
        "p.getElement().onkeydown({key:'Escape',stopPropagation(){}});"
        "out.back=[p.open,T_.focused.dataset.f];"
        # Chosen by keyboard and then left for a filter: it does not take the focus back.
        f"row('{kind}',{number},0);T_.ids.who.focus();const left=resize(700);"
        "out.left=[T_.focused.id,typeof left.getElement().onkeydown];"
        # Its cross goes back to the row as Escape does.
        f"row('{kind}',{number},0);"
        "T_.map._popup.getElement().querySelector('.leaflet-popup-close-button').onclick();"
        "out.cross=T_.focused.dataset.f;console.log(JSON.stringify(out));",
    )
    # (Only the list of intersections' pop-up is a new one: a model corner's is its circle's.)
    assert found["open"] and found["read"] and found["fresh"] == (kind == "si")
    assert found["back"] == [False, f"{kind}:{number}"]
    assert found["left"] == ["who", "function"]
    assert found["cross"] == f"{kind}:{number}"


def test_a_change_of_size_leaves_the_focus_where_a_pointer_s_pop_up_left_it() -> None:
    found = _node(
        _page_script([*AT_CORNER, AWAY], sites=[CORNER]),
        ROW,
        "T_.ids.who.focus();row('si',7,1);T_.map._size={x:780,y:600};T_.map.fire('resize');"
        "const p=T_.map._popup;"
        "console.log(JSON.stringify([p.open,T_.focused.id,p.getElement().onkeydown===undefined]));",
    )
    assert found == [True, "who", True]


def test_a_keyboard_pop_up_closed_by_a_change_of_size_gives_the_focus_to_its_row() -> None:
    # A window made shorter can put the pop-up's corner off the map, and the pop-up
    # closes: with the focus in it, the focus fell to the top of the page.  It goes to the
    # pop-up's row, and when the list is drawn again without that row, to the list.
    rows = [_crash(s["lat"], s["lon"], si=s["i"]) for s in EDGES]
    found = _node(
        _page_script(rows, sites=EDGES),
        ROW,
        "row('si',1,0);const p=T_.map._popup,out={read:T_.focused.inside===p.getElement()};"
        "const b=T_.map._b,lat=p.at[0];T_.map._b={...b,n:lat-(lat-b.s)/2};"
        "T_.map._size={x:1000,y:300};T_.map.fire('resize');"
        "out.closed=!p.open;out.row=T_.focused.dataset.f;"
        "T_.map.fire('moveend');out.list=[T_.focused===T_.ids.panel,T_.ids.panel.tabIndex];"
        "console.log(JSON.stringify(out));",
    )
    assert found["read"] and found["closed"] and found["row"] == "si:1"
    assert found["list"] == [True, -1]


def test_a_collision_diagram_is_reached_by_tab_and_keeps_the_focus() -> None:
    # Leaflet lets a marker be reached by Tab and opened by Enter; the diagrams had that
    # turned off.  (Circles and dots are drawn shapes, which Leaflet gives no such way:
    # the lists are the way to those.)
    found = _node(
        _page_script([_crash(34.0504, -118.0503, si=7), AWAY], sites=[CORNER]),
        "T_.view(18);const of=m=>m.of===DATA[0],one=layer.getLayers().find(of);"
        "const out={marks:T_.crashes().map(m=>[m.kind,m.o.keyboard!==false,m.o.title])};"
        "one.getElement().focus();T_.view(18,{s:34.01,w:-118.09,n:34.11,e:-117.99});"
        "const next=layer.getLayers().find(of);out.kept=[next!==one,T_.focused===next.getElement()];"
        "T_.set('y0',2023);out.gone=T_.focused===T_.ids.map;console.log(JSON.stringify(out));",
    )
    assert found["marks"] == [["marker", True, "Main Street, Mar 2022"]] * 2
    # The focus goes to the crash's new diagram; with the crash filtered out, to the map.
    assert found["kept"] == [True, True] and found["gone"]
    # A street's name on the map was a stop for Tab as well, with nothing to open.
    assert (
        'L_.marker([la,lo],{interactive:false,keyboard:false,icon:L_.divIcon({className:"sl"'
        in TEMPLATE
    )


def test_a_definition_has_a_button_of_its_own_outside_the_filter_s_label() -> None:
    # The underlined terms were inside their filters' labels, so a tap on "school commute
    # hours" to read what it means ticked the box, and one on "Other party" went to the menu.
    bar = TEMPLATE[TEMPLATE.index("<header>") : TEMPLATE.index("</header>")]
    labels = re.findall(r"<label[^>]*>.*?</label>", bar, re.S)
    assert len(labels) == 9 and not any("data-term" in label for label in labels)
    terms = re.findall(
        r'<(\w+) type="button" class="def" data-term="(\w+)" aria-label="([^"]+)">', bar
    )
    assert [(tag, term) for tag, term, _ in terms] == [
        ("button", "commute"),
        ("button", "other"),
        ("button", "wrong"),
        ("button", "dark"),
    ]
    assert bar.count("data-term") == 4
    # The filter is still named by its words, and the button by the term it explains.
    assert '<label><input type="checkbox" id="com"> school commute hours only</label>' in bar
    assert '<label for="mv">Other party</label>' in bar and '<select id="mv">' in bar
    assert terms[0][2] == "What school commute hours means"
    # A tap or a click shows the meaning, as hover and focus do: a touch screen has no hover.
    script = TEMPLATE[TEMPLATE.rindex("(function(){var t=document.getElementById") :]
    assert 'document.addEventListener("click",function(e){var el=e.target.closest' in script


def test_a_phone_s_controls_are_big_enough_to_tap() -> None:
    # Dropdowns were 26 pixels high and checkboxes 13, and the fields' 14-pixel text makes
    # an iPhone zoom in on them.  (Measured in a browser as well: see the change's report.)
    assert "select,input[type=number],button{font-size:16px;min-height:44px}" in PHONE
    assert "label,.f{min-height:44px;" in PHONE
    assert "input[type=checkbox],.leaflet-control-layers-selector{width:22px;height:22px;" in PHONE
    assert ".def{width:44px;height:44px;" in PHONE
    assert ".leaflet-bar a,.leaflet-touch .leaflet-bar a{width:44px;height:44px;" in PHONE
    # The key's "Key" line, a pop-up's cross and its "See this corner's crashes" keep their
    # size, with 44 pixels to tap: a taller pop-up would not fit a phone's map.
    assert (
        '.leaflet-popup-content a[data-see]::after{content:"";position:absolute;inset:-14px 0}'
        in PHONE
    )
    assert '.legend summary::after{content:"";position:absolute;inset:-13px -8px}' in PHONE
    assert 'a.leaflet-popup-close-button::after{content:"";position:absolute;inset:-10px}' in PHONE
    # The choice of background is a button there, which opens it.
    assert "collapsed:innerWidth<=760}" in TEMPLATE


def test_the_circles_of_listed_corners_carry_their_numbers() -> None:
    # The lists are numbered and the heading's tip says "The number is the rank", but the
    # circles had no number.  Only the corners in a list are numbered: the first 50 of
    # the corners with unusually many crashes.  (The stand-in's map is 1000 by 600 pixels
    # for a tenth of a degree each way: 0.002 of latitude is 12 pixels.)
    many = [ODD | {"c": i + 1, "lat": 34.0 + i * 0.0019, "x": 60 - i, "w": "."} for i in range(52)]
    circles = {"y": "2019–2023", "u": "per 10 years", "c": [[34.06, -118.04, 4.0, "C / D"]]}
    ranked = [
        *RANKED,
        {"r": 2, "c": 2, "n": "E / F", "lat": 34.07, "lon": -118.03, "w": "why"},
        {"r": 3, "c": 3, "n": "G / H", "lat": 34.0605, "lon": -118.0403, "w": "why"},
    ]
    found = _node(
        LAYERS,
        _page_script([AWAY], ranked=ranked, circles=circles, unusual={"y": "", "c": many}),
        "const nums=g=>g._items.map(m=>[m.kind,m.at,m.o.icon.html,m.o.interactive,m.o.icon.iconAnchor]);"
        "const out={crashes:[rkNums._items.length,unNums._items.length]};"
        "T_.set('view','risk');out.risk=nums(rkNums);"
        "T_.view(17,{s:34.055,w:-118.045,n:34.065,e:-118.035});out.close=nums(rkNums);"
        "T_.set('view','unusual');T_.view(14,{s:34.0,w:-118.1,n:34.1,e:-118.0});out.odd=nums(unNums);"
        "out.circles=[rkLayer._items.length,unLayer._items.length];console.log(JSON.stringify(out));",
    )
    assert found["crashes"] == [0, 0]
    # On the circle where it is big enough to hold it, beside it otherwise; a number takes
    # no click.  Corners 1 and 3 are three pixels apart: one label for the two, at the
    # first, where the third's number would have covered the first's.
    assert found["risk"] == [
        ["marker", [34.06, -118.04], "1, 3", False, [30, 6]],
        ["marker", [34.07, -118.03], "2", False, [-8, 6]],
    ]
    # Closer in they are 30 pixels apart, and each has its own.
    assert found["close"] == [
        ["marker", [34.06, -118.04], "1", False, [12, 6]],
        ["marker", [34.07, -118.03], "2", False, [-8, 6]],
        ["marker", [34.0605, -118.0403], "3", False, [-8, 6]],
    ]
    assert [n[2] for n in found["odd"]] == [str(i) for i in range(1, 51)]
    assert found["circles"] == [3, 52]  # the circles themselves, as before
    # The numbers are within each view's own layer, so they come and go with it.
    assert "rkNums=L_.layerGroup().addTo(rkLayer)" in TEMPLATE
    assert "unNums=L_.layerGroup().addTo(unLayer)" in TEMPLATE


def test_the_title_and_the_heading_name_the_city_and_what_is_shown() -> None:
    # All four maps were titled "Crash Movement Map", whatever the city or the view.
    script = _page_script([AWAY], ranked=RANKED, unusual=UNUSUAL)
    found = _node(
        LAYERS,
        script,
        "const out=[];for(const v of ['crashes','risk','unusual','crashes']){T_.set('view',v);"
        "out.push([document.title,T_.ids.title.textContent]);}"
        "T_.ids.who.selectedOptions=[{text:'all ages'}];T_.ids.area.selectedOptions=[{text:'city'}];"
        "T_.set('view','risk');toPrint();out.push(T_.ids.ptitleh.textContent);"
        "console.log(JSON.stringify(out));",
    )
    titles = [
        "Cyclist crashes, Los Altos",
        "Risky intersections: the model's top corners, Los Altos",
        "Corners with unusually many bike crashes, Los Altos",
    ]
    assert found[:4] == [[title, title] for title in [*titles, titles[0]]]
    assert found[4] == titles[1]  # the printed heading says the same
    page = movement.page([AWAY], {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05), [])
    assert "<title>Cyclist crashes, Los Altos</title>" in page
    assert '<h1 id="title">Cyclist crashes, Los Altos</h1>' in page
    assert "Crash Movement Map" not in page and "Crash movement map" not in page


def test_the_page_has_one_link_colour_and_headings_of_readable_size() -> None:
    styles = TEMPLATE[: TEMPLATE.index("</style>")]
    assert "--link:#1a5fb4}" in styles and TEMPLATE.count("1a5fb4") == 1
    # Links in the page and on the map (Leaflet has a blue of its own), and the lists' buttons.
    assert "a,.leaflet-container a{color:var(--link)}" in styles
    assert "#panel button.go{color:var(--link);text-decoration:underline}" in styles
    # On paper the "Streets in view" headings are the size they were, 11.5 pixels: the
    # 12 are the screen's.
    paper = "#panel table.st th{font-size:11.5px}"
    printed = f"body.printing {paper}@media print{{{paper}}}"
    assert printed in styles
    screen = styles.replace(printed, "")
    sizes = [float(size) for size in re.findall(r"#panel[^{}]*th\{font-size:([\d.]+)px", screen)]
    assert sizes == [12]


def test_the_risk_view_says_what_its_circles_are_once() -> None:
    # The key and the head of the list both explained the circles.  The list's words
    # stay (they are printed too, and the key may be closed); the key keeps the sizes.
    circles = {"y": "2019–2023", "u": "per 10 years", "c": [[34.06, -118.04, 4.0, "C / D"]]}
    found = _node(
        LAYERS,
        _page_script([AWAY], ranked=RANKED, circles=circles),
        "T_.set('view','risk');console.log(JSON.stringify([T_.key(),T_.panel()]));",
    )
    key, panel = found
    assert "Expected bike crashes per 10 years" in key and "numbered as in the list" in key
    assert "comparing corners" not in key and "Each circle" not in key
    assert panel.count("A rate for comparing corners, not a forecast.") == 1
    assert panel.count("Tested on later years, the model's order picked out") == 1
