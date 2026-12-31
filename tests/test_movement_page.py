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
import math
import re
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path
from typing import Any
from urllib.parse import quote

import geopandas as gpd
import merged_records
import pandas as pd
import pytest
from shapely.geometry import LineString, Point

from bike_safety_ca import config as settings
from bike_safety_ca import links
from bike_safety_ca.report import codes, movement
from bike_safety_ca.report import crashes as crash_table
from bike_safety_ca.report.crashes import NOT_IN_ROAD, describe
from bike_safety_ca.report.movement import conflict_clause, plain
from bike_safety_ca.report.places import CALIFORNIA
from crash_corners import ADULT


def up(kind: str) -> str:
    """A pattern as a list shows it: its plain words, the first letter a capital."""
    said = plain(kind)
    return said[:1].upper() + said[1:]


NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

CONFIG = settings.load(Path("config/los_altos.yaml"))
HOOK = "cyclist going straight; car or truck right turn, same direction"
ALONE = "cyclist going straight" + movement.NO_OTHER
# What a corner of right hooks shares (movement.conflict).
RIGHT_TURN = "car or truck right turn"

# A stand-in for the browser and Leaflet: enough for the page's script to run and be read back.
BROWSER = r"""
const T_={groups:[],ids:{},doc:{}};
T_.el=id=>({id,value:"",checked:false,textContent:"",_h:"",_kids:{},_rows:{},listeners:{},style:{},dataset:{},
  classList:{_on:{},add(c){this._on[c]=true;},remove(c){delete this._on[c];},toggle(c,on){if(on)this.add(c);else this.remove(c);},contains(c){return !!this._on[c];}},
  offsetWidth:0,offsetHeight:0,rect:null, // a test gives an element its place on the screen
  attrs:{},setAttribute(k,v){this.attrs[k]=String(v);},getAttribute(k){return k in this.attrs?this.attrs[k]:null;},removeAttribute(k){delete this.attrs[k];},
  inside:null,contains(e){return !!e&&e.inside===this;},focus(){T_.focused=this;this.fire("focus");}, // the one element with the focus: document.activeElement
  blur(){if(T_.focused===this)T_.focused=null;this.fire("blur");},select(){this.selected=true;},
  getBoundingClientRect(){return this.rect||{left:0,top:0,right:0,bottom:0,width:0,height:0};},
  get innerHTML(){return this._h;},set innerHTML(v){this._h=String(v);this._kids={};this._rows={};
    if(/<option/.test(this._h))this.options=[...this._h.matchAll(/<option value="([^"]*)"[^>]*>([^<]*)/g)].map(m=>({value:m[1],text:m[2]}));},
  get selectedOptions(){return this._sel||(this.options||[]).filter(o=>o.value===this.value);},set selectedOptions(v){this._sel=v;},
  addEventListener(t,f){(this.listeners[t]=this.listeners[t]||[]).push(f);},
  insertAdjacentHTML(where,h){this._h+=h;},
  fire(t,e){(this.listeners[t]||[]).slice().forEach(f=>f(e||{}));},
  querySelector(sel){return this._kids[sel]=this._kids[sel]||Object.assign(T_.el(sel),{inside:this});},
  querySelectorAll(sel){ // table rows or list items of one class, with their data-k; or ("[data-f]") whatever has a key to be found again by, with its data-f
    if(sel==="details.sec"){if(!this._rows[sel]){const out=[],re=/<details class="sec" data-sec="([^"]*)"( open)?>/g;let m; // the collapsed sections, with their id and whether open
      while((m=re.exec(this._h))){const e=T_.el(sel);e.dataset.sec=m[1];e.open=!!m[2];out.push(e);}this._rows[sel]=out;}return this._rows[sel];}
    if(!this._rows[sel]){const out=[],keyed=sel==="[data-f]",re=keyed?/ data-f="([^"]*)"/g:new RegExp('<(?:tr|li) class="'+sel.slice(1)+'[^"]*" data-k="([^"]*)"',"g");let m;
      while((m=re.exec(this._h))){const e=T_.el(sel);e.inside=this;e.dataset[keyed?"f":"k"]=m[1].replace(/&quot;/g,'"').replace(/&lt;/g,"<").replace(/&gt;/g,">").replace(/&amp;/g,"&");out.push(e);}
      this._rows[sel]=out;}
    return this._rows[sel];}});
for(const id of ["morepats","morealone","morecr","widen","warnmore","allrk","allun","aboutrk","aboutun","lyr","lyrbox","who","area","y0","y1","com","cause","mv","ws","dk","view","rkw","print","count","panel","pkey","pfilters","ptitleh","psite","ppats","pwarn","pwhere","map","filters","title","ftog","reset",
  "find","q","fbox","fsay","hits","link","lkb","linked","linkf","here","fon","fonsay","allhere","tip","seg","v-crashes","v-risk","v-unusual","yrs","yrsay","yrgo","more","moretog","morebox","skipmap","said",
  "fend","fsum","freset","fdone"])T_.ids[id]=T_.el(id);
T_.ids.who.value="all";T_.ids.area.value="all";
globalThis.document={documentElement:{},body:T_.el("body"),title:"",get activeElement(){return T_.focused||null;},
  querySelectorAll(){return [];}, // the tooltip script; hover is not run here
  querySelector(s){return (T_.meta||{})[s]||null;}, // the head's tags a test sets in T_.meta, by selector
  addEventListener(t,f){(T_.doc[t]=T_.doc[t]||[]).push(f);}, // what the page listens for on the whole document: a click on a pop-up's link is one
  getElementById(id){if(T_.ids[id])return T_.ids[id]; // anything else is inside the panel
    const p=T_.ids.panel;return p._h.includes('id="'+id+'"')?p.querySelector("#"+id):null;}};
globalThis.getComputedStyle=()=>({getPropertyValue:n=>n}); // a colour is its variable's name
// The address: the page replaces it (T_.url is what it last wrote, from the path on), and reads it only as it opens.
globalThis.location={hash:"",search:"",pathname:"/map.html",get href(){return "https://maps.example"+(T_.url||this.pathname+this.search+this.hash);}};
globalThis.history={replaceState(a,b,u){T_.url=u;}};globalThis.innerHeight=900;globalThis.innerWidth=1200;
T_.win={};globalThis.addEventListener=(t,f)=>{(T_.win[t]=T_.win[t]||[]).push(f);}; // what the page listens for on the window: a browser's own print is one
globalThis.scrollX=0;globalThis.scrollY=0;globalThis.scrollTo=(x,y)=>{globalThis.scrollX=x;globalThis.scrollY=y;}; // how far the page is scrolled
// A pop-up as Leaflet keeps one: it lays itself out (update) when it opens and whenever its place or its
// contents are set while it is open, and each time, if autoPan is on, it may move the map to fit (counted in pans).
// The page may put a way of its own in place of one of Leaflet's (L.Popup.include): `lay` is Leaflet's own laying out.
T_.over={};
T_.pop=(content,o)=>({isPop:true,content,options:{autoPan:true,offset:[0,7],...(o||{})},open:false,at:null,pans:0,said:"",source:null,_el:null,
  get _map(){return this.open?T_.map:null;},get _source(){return this.source;},
  setLatLng(ll){this.at=ll;if(this.open)this.fit();return this;},getLatLng(){return this.at;},
  setContent(c){this.content=c;if(this.open)this.update();return this;},getContent(){return this.content;},
  getElement(){return this._el=this._el||Object.assign(T_.el("popup"),{offsetWidth:T_.popSize[0],offsetHeight:T_.popSize[1]});},
  fit(){if(this.options.autoPan)this.pans++;},
  lay(){this.said=typeof this.content==="function"?this.content(this.source||this):this.content;this.fit();},
  update(){(T_.over.update||this.lay).call(this);},
  // As Leaflet does, the map says when a pop-up opens and when one closes.
  openOn(m){if(m._popup&&m._popup!==this)m.closePopup();m._popup=this;this.open=true;this.update();m.fire("popupopen",{popup:this});return this;}});
T_.popSize=[300,150]; // an open pop-up's width and height on the screen
// A mark closes the pop-up bound to it when it leaves the map (see clearLayers), unless the pop-up was unbound first.
T_.mark=(kind,at,o)=>({kind,at,o:o||{},
  bindPopup(f,po){if(f&&f.isPop){Object.assign(f.options,po||{});f.source=this;this._pop=f;}else{this.popup=f;this._pop=T_.pop(f,po);this._pop.source=this;}return this;},
  unbindPopup(){this._pop=null;return this;},getPopup(){return this._pop;},isPopupOpen(){return !!this._pop&&this._pop.open;},
  openPopup(){const p=this._pop;p.source=this;p.at=this.at;p.openOn(T_.map);return this;},getLatLng(){return this.at;},getRadius(){return this.o.radius;},on(){return this;},
  getElement(){return this._e=this._e||T_.el(kind);}, // what Tab reaches, for a mark that takes the focus
  addTo(g){if(g&&g._items){g._items.push(this);this._g=g;}return this;},setStyle(s){Object.assign(this.o,s);return this;},setRadius(r){this.o.radius=r;return this;},
  bringToBack(){this.back=(T_.backs=(T_.backs||0)+1);const i=this._g?this._g._items:[],n=i.indexOf(this);if(n>=0)i.unshift(...i.splice(n,1));return this;}}); // the last put to the back is the lowest
T_.credits=T_.el("credits");
T_.map={_z:14,_b:{s:34.0,w:-118.1,n:34.1,e:-118.0},_size:{x:1000,y:600},_on:{},_popup:null,options:{zoomSnap:1},
  fitBounds(){return this;}, // a framing leaves the stand-in's window where it is, unless a test says otherwise
  closePopup(p){p=p||this._popup;if(p&&p.open){p.open=false;this.fire("popupclose",{popup:p});}return this;},
  setView(c,z){if(z!==undefined){const s=this.options.zoomSnap;this._z=s?Math.round(z/s)*s:z;}return this;}, // to the map's step of zoom, as Leaflet rounds it
  on(t,f){for(const k of t.split(" "))(this._on[k]=this._on[k]||[]).push(f);return this;},
  fire(t,e){(this._on[t]||[]).slice().forEach(f=>f(e||{}));},
  getZoom(){return this._z;},getCenter(){const b=this._b;return {lat:(b.s+b.n)/2,lng:(b.w+b.e)/2};},getSize(){return this._size;},
  getBounds(){const mk=(s,w,n,e)=>({contains:([la,lo])=>la>=s&&la<=n&&lo>=w&&lo<=e,pad:f=>mk(s-(n-s)*f,w-(e-w)*f,n+(n-s)*f,e+(e-w)*f)});
    const b=this._b;return mk(b.s,b.w,b.n,b.e);},
  latLngToContainerPoint(ll){const [la,lo]=Array.isArray(ll)?ll:[ll.lat,ll.lng],b=this._b,z=this._size;
    const pt=(x,y)=>({x,y,add:([dx,dy])=>pt(x+(dx||0),y+(dy||0))});
    return pt((lo-b.w)/(b.e-b.w)*z.x,(b.n-la)/(b.n-b.s)*z.y);},
  containerPointToLatLng(p){const b=this._b,z=this._size;return {lat:b.n-p.y/z.y*(b.n-b.s),lng:b.w+p.x/z.x*(b.e-b.w)};},
  attributionControl:{addAttribution(){},getContainer(){return T_.credits;}},createPane(){return {style:{}};},getPane(){return null;},hasLayer(l){return l&&l===T_.osm?l.on:true;},invalidateSize(){}}; // of the layers, only the OpenStreetMap background (T_.osm) is ever off
T_.control=()=>({_c:T_.el("control"),addTo(m){if(this.onAdd)this._c=this.onAdd(m);return this;},getContainer(){return this._c;}});
globalThis.window={print(){},L:{map:(id,o)=>{T_.map.options={zoomSnap:1,...o};return T_.map;},svg:()=>({}),polyline:(ll,o)=>T_.mark("line",ll,o),polygon:(ll,o)=>T_.mark("line",ll,o),tileLayer:()=>(T_.osm={on:false,addTo(){this.on=true;return this;},remove(){this.on=false;return this;}}),divIcon:o=>o,
  layerGroup(){const g={_items:[],addTo(){this.on=true;return this;},remove(){this.on=false;return this;},getLayers(){return this._items;},
    removeLayer(x){this._items=this._items.filter(y=>y!==x);return this;},
    clearLayers(){for(const x of this._items)if(x._pop&&x._pop.open){x._pop.open=false;T_.map.fire("popupclose",{popup:x._pop});}this._items=[];}};T_.groups.push(g);return g;},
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
// A click on the "See this intersection's crashes" of a pop-up for the corner at (la, lo).
T_.see=(la,lo)=>T_.doc.click.forEach(f=>f({preventDefault(){},target:{closest:q=>q==="a[data-see]"?{dataset:{see:la+","+lo}}:null}}));
"""
# Each menu of the page offers the choices that the template gives it.
BROWSER += "".join(
    f"T_.ids.{menu}.options={json.dumps([{'value': v, 'text': t} for v, t in re.findall(r'<option value="([^"]*)"[^>]*>([^<]*)', body)])};"
    for menu, body in re.findall(
        r'<select id="(\w+)">(.*?)</select>',
        (Path(movement.__file__).parent / "movement_map.html").read_text(),
    )
)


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
        [NODE or "node", "-"],  # the script on its standard input
        input="\n".join([BROWSER, script, scenario]),
        capture_output=True,
        text=True,
        check=False,
    )
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout)


LEVELS = {"city": 14, "neighborhood": 15, "intersection": 18}


def test_the_view_names_in_the_crash_count_line_are_in_us_spelling() -> None:
    # The count line names the view ("... · neighborhood view · zoom in ..."), #315.
    assert 'LEVEL=["city","neighborhood","intersection"]' in TEMPLATE
    assert "neighbourhood" not in TEMPLATE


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
    assert count.startswith("6 bike crashes match the filters")
    assert "3 of the 6 crashes that match the filters are in view." in panel
    assert "Main Street" in panel and "Far Road" not in panel
    assert drawn == 6  # the margin still draws the three just outside; it only is not counted


def test_a_single_crash_reads_as_one() -> None:
    found = _run([_crash()], "console.log(JSON.stringify([T_.count(),T_.panel()]));")
    assert found[0].startswith("1 bike crash matches the filters")
    # The redesign splits the count: intersections · mid-block, on a line of its own.
    assert (
        "1 of the 1 crash that matches the filters is in view. 0 at 0 intersections · 1 mid-block"
        in found[1]
    )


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


def _records(
    crashes: list[tuple[str, list[tuple[Any, ...]]]], off_road: list[bool] | None = None
) -> list[dict[str, Any]]:
    """Map rows for made-up crashes on Oak Avenue, each ``(cause code, parties)``.

    ``off_road``: for each crash, whether its record says the pedestrian was not in the road.
    """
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
    if off_road is not None:
        detail["PED_ACTION"] = [NOT_IN_ROAD if off else "E" for off in off_road]
    described = describe(table, detail, CONFIG)
    points, people = merged_records.tables(described, parties)
    if off_road is not None:  # as the report step does for the bike map
        marks = crash_table.off_road(described)
        assert marks is not None
        points[crash_table.OFF_ROAD] = marks.to_numpy(bool)
    return movement.crash_rows(points, people, STREETS, CONFIG.child_max_age)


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
    assert "Side of road: wrong side cited, but not against the cyclist." in found["popup"][0]
    assert "wrong-side or sidewalk riding" not in found["popup"][0]
    # The same movements with another cause are suggested by the movements, drawn dotted.
    (other,) = _records([(UNSAFE_SPEED, [cyclist, DRIVER_TURNING])])
    assert other["ws"] and movement.wrong_side(other) == "suggested"


@pytest.mark.parametrize("walking", ["N", "S"], ids=["the same way", "toward the cyclist"])
def test_a_pedestrian_not_in_the_road_is_said_so_and_suggests_no_wrong_side(walking: str) -> None:
    # Cyclist northbound, pedestrian walking along the same street.  Marked as the report
    # step marks them (``report.crashes.off_road``), the pedestrian is beside the cyclist
    # whichever way they walk: the movements fit and no wrong-side riding is suggested.
    walker = ("2", "N", walking, "B", "N")

    def rows(off_road: bool) -> list[dict[str, Any]]:
        (row,) = _records([(UNSAFE_SPEED, [CYCLIST_NORTH, walker])], off_road=[off_road])
        return [row]

    (row,) = rows(True)
    assert [(p["k"], p.get("e", False)) for p in row["p"]] == [
        ("bicycle", False),
        ("pedestrian", True),
    ]
    assert (row["fit"], row["ws"], movement.wrong_side(row)) == ("fits", "", "")
    found = _run([row], DRAWN)
    assert found["sides"] == [[1]] and found["side"] == [""]
    said = found["popup"][0]
    assert "going straight, not in the road" in said
    assert "Pedestrian drawn at the street's edge: the report says the pedestrian was not" in said
    assert "so they are drawn on the cyclist's side" in said
    assert "traffic going their way" not in said
    # In the road, the pop-up says neither, and a pedestrian walking toward the cyclist
    # still reads as an oncoming party would.
    (inside,) = rows(False)
    assert all("e" not in p for p in inside["p"])
    assert inside["fit"] == ("fits" if walking == "N" else "against")
    said = _run([inside], DRAWN)["popup"][0]
    assert "not in the road" not in said and "street's edge" not in said


@pytest.mark.parametrize("walking", ["E", "W"])
def test_a_pedestrian_not_in_the_road_who_crosses_is_not_said_to_be_on_the_cyclist_s_side(
    walking: str,
) -> None:
    # Cyclist northbound, pedestrian walking across the cyclist's street.  They are drawn
    # beside the cross street on the side traffic going their way keeps to, and the pop-up
    # says that: it said "on the cyclist's side" for every pedestrian off the road.
    walker = ("2", "N", walking, "B", "N")
    (row,) = _records([(UNSAFE_SPEED, [CYCLIST_NORTH, walker])], off_road=[True])
    assert [p.get("e", False) for p in row["p"]] == [False, True]
    assert row["fit"] == "fits"
    said = _run([row], DRAWN)["popup"][0]
    assert "going straight, not in the road" in said
    assert "Pedestrian drawn at the street's edge: the report says the pedestrian was not" in said
    assert "so they are drawn on the side that traffic going their way keeps to" in said
    assert "cyclist's side" not in said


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
    assert "ide of road:" not in found["popup"][0]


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
    assert "oncoming traffic" not in found["popup"][0]


def test_three_cited_crashes_on_a_street_are_three_unclear_and_no_riding() -> None:
    rows = _records([(WRONG_SIDE, [CYCLIST_NORTH, DRIVER_TURNING])] * 3)
    found = _run(rows, DRAWN)
    assert found["sides"] == [[1]] * 3
    # The main table has no wrong-side columns: they are in the section under it (#99).
    assert "Serious or fatal 3 Oak Avenue 0 0" in found["panel"]
    assert (
        "Side of road, by street Street Report: wrong side Facing traffic Cited, not the cyclist"
        " Oak Avenue 0 0 3"
    ) in found["panel"]
    assert "3 3 Wrong side cited, but not against the cyclist." in found["panel"]  # in view, all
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
    assert found[0].startswith("1 bike crash matches the filters")
    assert "No other party recorded: 1" in found[1]


def test_headings_follow_the_configs_child_age() -> None:
    rows = [_crash(child=True, adult=False) for _ in range(3)]
    config = replace(CONFIG, child_max_age=16)
    panel = _run(rows, "console.log(JSON.stringify(T_.panel()));", config)
    assert "Street 16 or under Serious or fatal" in panel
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
    assert f"Picked pattern: {plain(HOOK)}. 1 in view." in found["panel"]
    assert "Show every crash" in found["panel"]
    assert found["cleared"] == 0
    assert found["again"] == 4 and found["filtered"] == 0  # a new filter drops the picked pattern


def test_picking_a_pattern_or_dropping_it_is_said_once() -> None:
    rows = [_crash(), _crash(lat=34.09)] + [_crash(pk="other")]
    said = "T_.ids.said.textContent"
    found = _run(
        rows,
        f"const out={{opened:{said}}};T_.view(15);out.drawn={said};"
        f"T_.pick({json.dumps(HOOK)});out.picked={said};T_.ids.said.textContent='';"
        f"T_.view(15,{{s:34.0,w:-118.1,n:34.07,e:-118.0}});out.moved={said};"
        f"document.getElementById('unpick').fire('click');out.dropped={said};"
        "T_.view(15,{s:34.0,w:-118.1,n:34.1,e:-118.0});"
        f"T_.pick({json.dumps(HOOK)});T_.set('who','adult');out.filtered={said};"
        "console.log(JSON.stringify(out));",
    )
    assert found["opened"] == "" and found["drawn"] == ""  # nothing picked: nothing to say
    assert (
        found["picked"]
        == f"Picked pattern: {plain(HOOK)}. 2 in view. Other crashes are drawn faint."
    )
    assert found["moved"] == ""  # the same pattern still picked: not said again as the map moves
    assert found["dropped"] == "Every crash is drawn again."
    assert found["filtered"] == "Every crash is drawn again."  # a new filter drops it


@pytest.mark.parametrize("on_phone", [False, True], ids=["wide", "phone"])
def test_the_skip_link_takes_the_focus_past_the_map_to_the_lists(on_phone: bool) -> None:
    raise_on_phone = (
        "window.matchMedia=globalThis.matchMedia=()=>({matches:true});" if on_phone else ""
    )
    found = _run(
        [_crash()],
        f"{raise_on_phone}let stopped=false;"
        "T_.ids.skipmap.fire('click',{preventDefault(){stopped=true;}});const p=T_.ids.panel,out={"
        "stopped,focused:document.activeElement===p,outlined:p.classList.contains('skipped'),"
        "raised:document.body.classList.contains('sheet-up')};"
        "p.blur();out.after=p.classList.contains('skipped');console.log(JSON.stringify(out));",
    )
    assert found == {
        "stopped": True,  # the address is not changed
        "focused": True,
        "outlined": True,
        "raised": on_phone,  # on a phone the lists are a sheet, raised to show them
        "after": False,  # the outline goes with the focus
    }


@pytest.mark.parametrize("cover", ["filters", "key"])
def test_on_a_phone_the_skip_link_first_puts_away_what_hides_the_lists(cover: str) -> None:
    # Filters open take the sheet off the screen (body.filtering); the open key makes it inert.
    open_it = (
        "T_.ids.ftog.click=()=>T_.ids.ftog.fire('click');T_.ids.ftog.click();"
        if cover == "filters"
        else "const k=lg.getContainer().querySelector('details');k.open=true;T_.ids.panel.inert=true;"
    )
    found = _run(
        [_crash()],
        "window.matchMedia=globalThis.matchMedia=()=>({matches:true});"
        f"{open_it}T_.ids.skipmap.fire('click',{{preventDefault(){{}}}});const p=T_.ids.panel;"
        "console.log(JSON.stringify({focused:document.activeElement===p,inert:!!p.inert,"
        "filtering:document.body.classList.contains('filtering'),"
        "filters:T_.ids.filters.classList.contains('open'),"
        "key:!!lg.getContainer().querySelector('details').open,"
        "raised:document.body.classList.contains('sheet-up')}));",
    )
    assert found == {
        "focused": True,
        "inert": False,
        "filtering": False,
        "filters": False,
        "key": False,
        "raised": True,
    }


def test_a_pattern_kept_from_the_address_is_said_only_in_the_view_it_changes() -> None:
    # A shared address can carry a pattern into the risky intersections, which do not draw it.
    rows = [_crash(), _crash(lat=34.051)]
    found = _node(
        f"location.search={json.dumps('?view=risk&pattern=' + HOOK.replace(' ', '%20'))};"
        "const g_=window.L.layerGroup;"
        "window.L.layerGroup=()=>Object.assign(g_(),{remove(){return this;}});",
        _page_script(
            rows, ranked=[{"r": 1, "c": 1, "n": "A / B", "lat": 34.05, "lon": -118.05, "w": "why"}]
        ),
        "const out={risk:T_.ids.said.textContent,view:shown()};T_.set('view','crashes');"
        "out.crashes=T_.ids.said.textContent;console.log(JSON.stringify(out));",
    )
    assert found["view"] == "risk" and found["risk"] == ""
    assert found["crashes"].startswith(f"Picked pattern: {plain(HOOK)}.")


def test_the_map_and_the_lists_are_named_and_the_skip_link_comes_before_the_map() -> None:
    page = movement.page([_crash()], {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05), [])
    main = page[page.index("<main>") : page.index("</main>")]
    assert main.index('<a href="#panel" id="skipmap"') < main.index('<div id="map"')
    assert re.search(r'<div id="map" role="region" aria-label="Map\. [^"]+"', main)
    assert '<aside id="panel" aria-label="Lists">' in main
    assert '<div id="said" class="vh" role="status" data-hi=""></div>' in page
    # Off paper: the link is a screen thing only.
    assert 'id="skipmap" class="screen"' in main


def test_the_key_lists_only_what_is_drawn_at_each_zoom() -> None:
    rows = [_crash(child=True, adult=False)]
    found = _run(
        rows,
        "const out={};for(const z of [14,16,18]){T_.view(z);out[z]={key:T_.key(),line:T_.line(),"
        "ring:T_.crashes().map(x=>x.o.color)};}console.log(JSON.stringify(out));",
    )
    city, near, corner = found["14"], found["16"], found["18"]
    for level in (city, near):
        assert "cyclist 18 or under" in level["key"] and "ring: after dark" not in level["key"]
        assert level["line"] == ""
        # A child's outline has its own colour: not the bicycle red, which reads as a serious injury.
        assert level["ring"] == ["--child"]
    assert "1 and 10 crashes" in city["key"] and "1 and 10 crashes" in near["key"]
    assert "Circles are intersections" in city["key"] and "with the count on it" not in city["key"]
    said = "Dots are intersections, sized by their crashes, with the count on each."
    single = "Dots with no number are single crashes; the smallest are away from an intersection."
    assert f"{said} {single}" in near["key"]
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
    # The first four kinds of crash, and a button for the other thirteen.
    assert "and 13 more" in panel


def test_what_a_streets_crashes_have_in_common_has_a_row_of_its_own() -> None:
    page = _run(
        [_crash() for _ in range(3)], "console.log(JSON.stringify(T_.ids.panel.innerHTML));"
    )
    assert f'<tr class="sub"><td></td><td colspan="3">{plain(HOOK)} (3; 3 sideswipe)' in page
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
        [NODE or "node", "-"],  # the script on its standard input
        input="\n".join([BROWSER, setup, script, scenario]),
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
    [
        (1200, 900, True),
        (390, 900, False),
        (1200, 700, False),
        (820, 1180, False),
        (1000, 1300, False),
        (1024, 1366, True),
    ],
    ids=["tall and wide", "narrow", "short", "upright tablet", "at the limit", "large tablet"],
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
        [NODE or "node", "-"],  # the script on its standard input
        input="\n".join([BROWSER, size, script, scenario]),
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
                "o": 3,
                "t": 0.4,
                "w": "3 bike crashes recorded, where a similar intersection would usually have about 0.4.",
            },
            {"c": 2, "si": 8, "n": "C / D", "lat": 34.06, "lon": -118.04, "x": 0.3, "v": False}
            | {
                "o": 2,
                "t": 0.03,
                "w": "2 bike crashes recorded, where a similar intersection would usually have about 0.3.",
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
        "this.framed=[!T_.ids.filters.classList.contains('yo'),T_.sized.length];return this;};"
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
        [NODE or "node", "-"],  # the script on its standard input
        input="\n".join([BROWSER, setup, script, scenario]),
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
        '<option value="unusual">more crashes than similar intersections</option>'
    )
    assert seen["opened"]["shown"]
    # Chosen, it is the one layer on the map, with a circle for each corner: the bigger
    # for the more extra crashes, the darker for the surer.
    assert seen["layers"] == [0, 0, 1]
    # The first in the list is drawn last, on top.
    (second, small, light, other), (first, big, dark, popup) = seen["circles"]
    assert (first, second) == ([34.05, -118.05], [34.06, -118.04])
    # Redesign: never under 13.5px so two digits fit inside, up to 24px; the second, a
    # quarter of the first's extra crashes, is at the floor (it was 8 of 16 before).
    assert big == 24 and small == 13.5 and dark != light
    # A corner's pop-up gives its record in the page's words, what its crashes on the map
    # share if two or more share a pattern with another party, and its place among the
    # risky intersections if it has one; and it leads to the crashes themselves.
    # (It gave these in one run of sentences before the card.)
    assert popup.startswith(
        "A / B Stand-out, #1 of 2 Rank 1 of 2 3 bike crashes since 2019. None serious or fatal."
        " This corner 3 Similar corners less than 1"
        f" Most common: {conflict_clause(RIGHT_TURN)} (3 of 3). See the 3 crashes"
    )
    assert "About these numbers 3 bike crashes recorded, where a similar intersection" in popup
    assert (
        other.startswith("C / D Stand-out, #2 of 2 Rank 2 of 2 ")
        and "Also on the Risky list, #1 of" in other
    )
    # The panel lists them in the list's order, and the key says what the circles mean.
    assert "More crashes than similar intersections: 2" in seen["panel"]
    assert "Each has more bike crashes than a similar intersection" in seen["panel"]
    # What the circles are and how the list was made is folded under it (``about``).
    assert "How this list is made" in seen["panel"]
    assert "more bike crashes on record in 2019–2024" not in seen["panel"]
    # Redesign: No. · Corner · Recorded · Typical; what the crashes share is in the pop-up.
    assert seen["panel"].index("1 , hard to explain by chance A / B 3 0.4") < seen["panel"].index(
        "2 C / D 2 under 0.1"
    )
    # What a circle is, with its caution, is said once, at the head of the list; it used
    # to be in the key as well, so the key was expected to hold "not a finding".
    assert "hard to explain by chance" in seen["key"] and "not a finding" not in seen["key"]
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
    assert shown and count.startswith("5 bike crashes match the filters")
    # The printed line gives the count and the filters (redesign 17); the date is in the
    # paper's foot. The zoom and the background, which meant nothing on paper, are not on it.
    assert printed.startswith("5 bike crashes recorded by police · ")
    assert "cyclists of all ages" in printed and "printed " not in printed
    assert "zoom" not in printed and "background" not in printed
    # Back on the recorded crashes they return, and the line counts crashes again.
    assert again == [shown, count, printed, sized]
    # The header is shorter without the filters and the map taller.  The map is told to
    # measure itself once the header has its new form, before anything is drawn in it.
    # (The stand-in map then says it has moved, as Leaflet does: were that to start a
    # second drawing inside the first, this page would not have run to its end.)
    assert sized == [shown, count]
    # #224: the sentence above the map says what the years do; the count line
    # no longer says it a second time.
    note = ""
    assert TEMPLATE.count("The years choose which recorded crashes are drawn.") == 1
    for view, line in (
        ("risk", "the model's top 1 intersection listed"),
        ("unusual", "2 intersections with more crashes than similar ones"),
    ):
        [(shown, count, printed, sized)] = bar[view]
        assert shown and count == line + note and sized == [shown, count]
        # A print of the view names no filter either: none had a part in it, so the
        # line is empty (redesign 17 moved the date to the foot).
        assert printed == ""


def test_what_a_corner_s_crashes_share_is_worked_out_when_the_page_is_made() -> None:
    left = "cyclist left turn; car or truck going straight"
    rows = (
        [_crash(si=7, pk=HOOK) for _ in range(3)]
        + [_crash(si=7, pk=left), _crash(si=7, pk=ALONE), _crash(si=7, pk=ALONE)]
        + [_crash(si=8, pk=HOOK), _crash(si=8, pk=left), _crash(si=None, pk=HOOK)]
        + [_crash(si=9, pk=left), _crash(si=9, pk=HOOK), _crash(si=9, pk=left)]
        + [_crash(si=9, pk=HOOK), _crash(si=5, pk=ALONE), _crash(si=5, pk=ALONE)]
    )
    # Three of the six at the first corner are right hooks, named by the conflict.
    assert movement.shared(rows, 7) == [3, 6, RIGHT_TURN]
    # No two alike; no crash there at all.
    assert movement.shared(rows, 8) is None and movement.shared(rows, 4) is None
    # Two crashes of a cyclist alone are something the corner's crashes share: such a
    # corner can have a fall hazard (tracks, a kerb).  Until 2026-12 they were left
    # out, and this corner had nothing shared.
    assert movement.shared(rows, 5) == [2, 2, movement.ALONE_SHARED]
    # A tie goes to the conflict first by name, whatever the order of the records.
    assert movement.shared(rows, 9) == [2, 4, RIGHT_TURN]
    assert movement.shared(list(reversed(rows)), 9) == [2, 4, RIGHT_TURN]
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
        {"c": 1, "si": 7, "n": "A / B", "p": [3, 6, RIGHT_TURN], "m": conflict_clause(RIGHT_TURN)},
        {"c": 2, "si": 8, "n": "C / D"},
    ]
    assert "p" not in corners["c"][0]  # the caller's corners are left as they were


def test_a_conflict_is_one_whichever_way_the_report_says_the_other_party_came() -> None:
    # Right hooks reported from the cyclist's left and in the same direction are one
    # conflict: on a street at an angle the coarse reported directions split them, and
    # the corner showed only the larger half.
    rows = [
        _crash(si=1, pk=HOOK),
        _crash(si=1, pk="cyclist going straight; car or truck right turn, from the cyclist's left"),
        _crash(si=1, pk="cyclist going straight; car or truck going straight, same direction"),
    ]
    assert movement.shared(rows, 1) == [2, 3, RIGHT_TURN]
    conflict = movement.conflict
    # Going straight, the way the other party came stays: from behind, head-on and
    # across are different crashes.  From either side is one, "crossing".
    straight = "cyclist going straight; car or truck going straight, "
    assert conflict(straight + "same direction") == "car or truck going straight, same direction"
    assert conflict(straight + "opposite direction") == (
        "car or truck going straight, opposite direction"
    )
    assert conflict(straight + "from the cyclist's left") == "car or truck going straight, crossing"
    assert conflict(straight + "from the cyclist's right") == conflict(
        straight + "from the cyclist's left"
    )
    assert conflict(straight + "direction not stated") == "car or truck going straight"
    # The cyclist's movement is named when it was not going straight, and a cyclist
    # with no direction stated is the same cyclist.
    assert conflict("cyclist left turn; car or truck going straight, opposite direction") == (
        "cyclist left turn; car or truck going straight, opposite direction"
    )
    assert (
        conflict(
            "cyclist, direction not stated, going straight; car or truck right turn, "
            "direction not stated"
        )
        == RIGHT_TURN
    )
    assert conflict("cyclist, direction not stated, left turn" + movement.NO_OTHER) == (
        movement.ALONE_SHARED
    )
    # A pattern written without the way the other party came keeps the party.
    assert conflict("cyclist left turn; car or truck going straight") == (
        "cyclist left turn; car or truck going straight"
    )
    # Nothing to share: no pattern, several other parties, or a movement not stated.
    assert conflict("") == ""
    assert conflict("cyclist going straight; 2 other parties") == ""
    assert conflict("cyclist going straight; car or truck not stated, same direction") == ""
    # Nor with the cyclist's movement not stated: the crash shows no conflict with a
    # straight cyclist, so it does not join one (round 1 of the review, CP-001).
    unstated = "cyclist not stated; car or truck right turn, same direction"
    assert conflict(unstated) == ""
    assert movement.shared([_crash(si=2, pk=HOOK), _crash(si=2, pk=unstated)], 2) is None


def test_a_print_of_the_corners_with_unusually_many_crashes_explains_them_once() -> None:
    # On paper the key under the map says what the circles are; the same words at the head
    # of the list are for the screen, where the key may be closed.
    template = (Path(movement.__file__).parent / "movement_map.html").read_text()
    # The other layers shown with a model view are named after its key (mkAlso).
    assert (
        '$("pkey").innerHTML=risk()?RISKKEY+gk+mkAlso():odd()?`<div>${STANDDEF}</div><div>${UNNOTE}</div>`+gk+mkAlso()'
        in template
    )
    assert '<div class="note screen">${UNNOTE}</div>`)}${kindsTable()}`' in template
    assert template.count('<div class="note">${UNNOTE}</div>') == 0


def test_the_address_can_open_the_map_on_the_corners_with_unusually_many_crashes() -> None:
    # ?view=unusual opens on them, framed on them and no closer than the neighborhood.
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


def _page_script(
    rows: list[dict[str, Any]], labels: list[list[Any]] | None = None, **kw: Any
) -> str:
    page = movement.page(
        rows, {key: [] for key in "MTLSP"}, labels or [], CONFIG, (34.05, -118.05), **kw
    )
    return page[page.rindex("<script>") + len("<script>") : page.rindex("</script>")]


def _node(*parts: str) -> Any:
    """Run the stand-in browser and ``parts`` in node; the last prints one JSON value."""
    out = subprocess.run(
        [NODE or "node", "-"],  # the script on its standard input
        input="\n".join([BROWSER, *parts]),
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
    # Zoomed in, a mid-block crash's dot becomes its diagram, and its pop-up goes with it.
    # A corner's own pop-up closes, since a corner has no mark among the diagrams.
    found = _node(
        _page_script([_crash(34.0504, -118.0503, si=7), AWAY], sites=[CORNER]),
        "T_.view(15);const one=layer.getLayers().find(m=>m.of===DATA[1]);one.openPopup();"
        "const p=one.getPopup(),from=p.at.slice();T_.view(18);"
        "const out={open:p.open,from,to:p.at,kind:[one.kind,p.source.kind],"
        "said:T_.text(p.said)};"
        "T_.view(15);const its=layer.getLayers().find(m=>m.of===SITE[7]);its.openPopup();"
        "const q=its.getPopup();out.corner=T_.text(q.said);T_.view(18);out.gone=!q.open;"
        "console.log(JSON.stringify(out));",
    )
    assert found["open"] and found["kind"] == ["circle", "marker"]
    assert found["from"] == found["to"] == [34.03, -118.07]
    assert found["said"].startswith("Main Street Mar 2022, 8 am")
    assert found["corner"].startswith("A / B 1 bike crash, 2022") and found["gone"]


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
    assert found["3"]["said"].startswith("Mid / Way 1 bike crash, 2022")
    # The map was not moved, and a later drawing leaves the pop-up open.
    assert found["moved"] == 0 and found["after"]


def test_a_control_a_pop_up_lies_under_is_put_away_until_it_is_clear() -> None:
    # #224: on a phone a pop-up spans the map, and one above its corner lay under the
    # zoom buttons, which hid its first line.  The map is not moved for it (a pan
    # could take the corner out of a short map); the control it covers is put away
    # instead, out of sight and of the Tab order, and checked again whenever the
    # pop-up opens, closes, is placed or the map moves.
    assert ".leaflet-control.covered{visibility:hidden}" in TEMPLATE
    assert (
        'map.on("popupopen",e=>{openPop=e.popup;uncover();})'
        '.on("popupclose",e=>{if(e.popup===openPop)openPop=null;uncover();})'
        '.on("moveend zoomend resize",uncover);' in TEMPLATE
    )
    assert "uncover();return p;}" in TEMPLATE  # after fitPop places a pop-up
    # CL-03: a control holding the focus stays (Enter on Zoom out could otherwise hide
    # the button and drop the focus); it is checked again when the focus moves.
    assert "!c.contains(document.activeElement)" in TEMPLATE
    assert 'document.addEventListener("focusin",uncover);' in TEMPLATE
    assert "map.getSize().x<=760" in TEMPLATE[TEMPLATE.index("const uncover=") :][:200]
    # The page runs with it in the stand-in, where nothing is laid out.
    _node(_page_script([AWAY]), "T_.map.fire('moveend');console.log('{}');")


def test_a_pop_up_is_no_wider_than_a_narrow_map() -> None:
    # A full pop-up is 380 pixels of text and its frame: wider than a phone's map.
    found = _node(
        "T_.map._size={x:390,y:506};",
        _page_script([AWAY]),
        # A pop-up is sized when it is laid out, for the map as it then is: read once open.
        "console.log(JSON.stringify(T_.crashes().map(m=>m.openPopup().getPopup().options)));",
    )
    # On a phone-sized map a pop-up takes at most 45% of its height, 228 of 506 px, frame and
    # tip included (48 px), and scrolls inside, so the corner stays in view (site review 3,
    # MR3-01); 446 px before.
    assert [(o["maxWidth"], o["maxHeight"]) for o in found] == [(330, 180)]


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
    assert "padding" not in options and found["paper"] == {"tl": [24, 24], "br": [24, 24]}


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
        f'target:{{closest:q=>q==="tr[data-{row}]"||q==="[data-{row}]"?{{dataset:{{{row}:"1"}}}}:null}}}}));'
        "const p=T_.map._popup,out={open:p.open,said:T_.text(p.said),"
        "size:[p.options.maxWidth,p.options.maxHeight]};"
        # And every other mark with a pop-up, in whichever view it is drawn.
        "out.all=T_.groups.flatMap(g=>g._items).filter(m=>m.getPopup&&m.getPopup())"
        ".map(m=>{const o=m.openPopup().getPopup().options;return [o.maxWidth,o.maxHeight];});"
        "console.log(JSON.stringify(out));",
    )
    assert found["open"] and ("C / D" if view == "risk" else "A / B") in found["said"]
    # 60 pixels less than the map each way: the pop-up's frame, its tip and a little air.
    # 45% of a 420 px phone map, 189 px, less the 48 px frame and tip (site review 3,
    # MR3-01), not the map's height less 60.
    assert found["size"] == [260, 141]
    assert len(found["all"]) >= 2 and all(size == [260, 141] for size in found["all"])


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
        f'target:{{closest:q=>q==="tr[data-{row}]"||q==="[data-{row}]"?{{dataset:{{{row}:"1"}}}}:null}}}}));'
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
        # The address is written whole, from the path on: its place is what follows the "#".
        + "T_.wrote=[];history.replaceState=(a,b,u)=>{T_.wrote.push(u);"
        "location.hash=u.slice(u.indexOf('#'));};"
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
    # (Each address written was compared with the place alone, which was all an address
    # held.  It now says what is shown as well, before the place: compared whole, so that
    # a print is seen to change neither.)
    shown = "?view=risk" if start == "risk" else ""
    assert all(written == f"/map.html{shown}{found['before'][1]}" for written in found["wrote"])
    if start in ("risk", "framed"):
        # The risky intersections are framed anew for the paper, as they were before; and
        # since #302 so is the city's own opening view, on every crash the filters keep.
        assert found["fits"] == 2 and found["during"][0] == 11
    else:
        assert found["fits"] == 0 and found["during"][0] == zoom


# What follows is the crash map on phones and by keyboard.
# The page as California has it: the template also marks what other places leave out.
TEMPLATE = movement.for_place(
    (Path(movement.__file__).parent / "movement_map.html").read_text(), CALIFORNIA
)
# The styles of a screen up to 760 pixels wide.
PHONE = TEMPLATE.partition("@media (max-width:760px){")[2].partition("body.printing #credits")[0]
# The stand-in's layer groups have remove() of their own now (the marks take layers off the map);
# kept for the tests written with it.
LAYERS = ""
RANKED = [
    {"r": 1, "c": 1, "n": "C / D", "lat": 34.06, "lon": -118.04, "o": 2, "e": 1.4, "w": "why"}
]
ODD = {"c": 1, "si": 7, "n": "A / B", "lat": 34.05, "lon": -118.05, "x": 1.2, "v": True}
UNUSUAL = {"y": "2019–2024", "c": [ODD | {"o": 3, "t": 0.4, "w": "3 bike crashes recorded."}]}
# A click on a row of a list, by a pointer (detail 1) or by Enter or Space on its button (0).
ROW = (
    "const row=(kind,id,detail)=>T_.ids.panel.listeners.click.forEach(f=>f({detail,"
    "preventDefault(){},target:{closest:q=>q==='tr[data-'+kind+']'||q==='[data-'+kind+']'?{dataset:{[kind]:String(id)}}:null}}));"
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
        "b.attrs['aria-expanded']||'false',b.innerHTML.replace(/<[^>]*>/g,''),b.hidden,f.hidden];const out=[is()];"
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
    # Of the filters only the years act on the model's views (#593), and the button names them.
    assert risk[2] == "Years" and risk[3:] == [False, False]
    button = '<button id="ftog" type="button" aria-expanded="false" aria-controls="filters">'
    assert button in TEMPLATE
    assert "#ftog{display:inline-block}#filters:not(.open){display:none}" in PHONE
    assert "#ftog,#credits,.cs{display:none}" in TEMPLATE.replace(
        PHONE, ""
    )  # the paper has no button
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
    assert "OpenStreetMap contributors (ODbL)" in whole and html.escape(CALIFORNIA.credit) in whole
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
        ("", 2024, "The From year is missing.", "first"),
        (2021, "", "The To year is missing.", "last"),
        ("abc", 2024, "The From year is not a number.", "first"),
        ("2020.5", 2024, "From year 2020.5 is not a whole year.", "first"),
    ],
    ids=["reversed", "both outside", "before", "after", "no first", "no last", "no number", "part"],
)
def test_years_that_the_fields_would_not_pass_say_why(
    first: Any, last: Any, reason: str, faulty: str
) -> None:
    # Reversed years gave "0 bike crashes match the filters" and a panel reading "0 of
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
    assert opened[0].startswith("5 bike crashes match") and opened[2:] == [["false", "false"], 5]
    count, panel, invalid, drawn = wrong
    assert count == f"{reason} The records run from 2020 to 2024."
    assert (
        panel
        == f'No crashes to show {count} "Reset filters", under More filters, puts every filter back.'
    )
    assert invalid == [str(faulty != "last").lower(), str(faulty != "first").lower()]
    assert drawn == 0
    assert right[0].startswith("3 bike crashes match") and right[2:] == [["false", "false"], 3]
    assert "In view 3 of the 3 crashes" in right[1]
    # Each year field has a name of its own (its label reads "Years ... to ..." since the redesign).
    assert '<input type="number" id="y0" aria-label="From year">' in TEMPLATE
    assert '<input type="number" id="y1" aria-label="To year">' in TEMPLATE


def test_the_age_and_year_filters_say_what_the_records_leave_out() -> None:
    # Unknown ages and the partial latest year were explained in the guide only, not
    # where the filters are.
    rows = [
        _crash(y=2023, ym="Nov 2023"),
        _crash(y=2024, ym="Feb 2024", child=True, adult=False),
        _crash(y=2024, ym="Mar 2024", adult=False),  # no age recorded
        _crash(y=2024, ym="Jan 2024", adult=False),
    ]
    age, years = _node(_page_script(rows), "console.log(JSON.stringify([TIPS.age,TIPS.years]));")
    assert age.startswith("A crash whose report gives no age for the cyclist counts under all")
    assert age.endswith(" 2 of the 4 crashes on this map have no age recorded.")
    # The latest month on record, by date and not by the order of the rows or the text.
    assert years.startswith("The crashes on record run to Mar 2024. The latest year is partial")
    # Beside the fields they explain, outside their labels.
    bar = TEMPLATE[TEMPLATE.index("<header>") : TEMPLATE.index("</header>")]
    assert re.search(r'id="who">.*?</select></label><button[^>]*data-term="age"', bar)
    assert (
        '<input type="number" id="y1" aria-label="To year"></label><button type="button" class="def"'
        in bar
    )


def test_reset_filters_puts_every_filter_back() -> None:
    rows = [*YEARS, _crash(pk="other")]
    found = _node(
        _page_script(rows),
        "const ids=['who','area','y0','y1','mv','ws'],is=()=>[ids.map(i=>String(T_.ids[i].value)),"
        "[T_.ids.com.checked,T_.ids.dk.checked],T_.count(),T_.ids.ftog.innerHTML.replace(/<[^>]*>/g,''),"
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
    assert back[2].startswith("6 bike crashes match")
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
    # A pattern's button holds its count, its words and a bar (redesign).
    assert (
        f'{button}" data-f="k:{hook}" aria-pressed="false"><span class="pn">3</span><span>{up(movement.brief(hook))}'
        in found["city"]
    )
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
    assert f'by chance</span></td><td>{button} go" data-f="un:1">A / B<' in found["unusual"]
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
    if zoom == 15:  # its corner's dot
        assert found["at"] == [34.05, -118.05]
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


def test_a_keyboard_pop_up_closed_by_a_change_of_size_gives_the_focus_to_the_map() -> None:
    # A window made shorter can put the pop-up's corner off the map, and the pop-up
    # closes: with the focus in it, the focus fell to the top of the page.  It went to
    # the pop-up's row, and to the list once that row had gone.  Expectation changed
    # (review, S-1): it goes to the map.  A pop-up that the page closes by itself, not
    # the reader, leaves the reader at the map, whose keys go on working; its row would
    # scroll the page to itself, and a search field would bring up a phone's keyboard.
    rows = [_crash(s["lat"], s["lon"], si=s["i"]) for s in EDGES]
    found = _node(
        _page_script(rows, sites=EDGES),
        ROW,
        "row('si',1,0);const p=T_.map._popup,out={read:T_.focused.inside===p.getElement()};"
        "const b=T_.map._b,lat=p.at[0];T_.map._b={...b,n:lat-(lat-b.s)/2};"
        "T_.map._size={x:1000,y:300};T_.map.fire('resize');"
        "out.closed=!p.open;out.map=T_.focused===T_.ids.map;"
        "T_.map.fire('moveend');out.still=T_.focused===T_.ids.map;"
        "console.log(JSON.stringify(out));",
    )
    assert found["read"] and found["closed"] and found["map"] and found["still"]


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
        'L_.marker([la,lo],{pane:"labels",interactive:false,keyboard:false,icon:L_.divIcon({className:"sl"'
        in TEMPLATE
    )


def test_the_view_buttons_say_what_each_view_shows_and_that_the_filters_are_for_crashes() -> None:
    # #100: nothing beside the view buttons said what the two model views were, or that
    # the filters choose among recorded crashes only.
    say = "console.log(JSON.stringify(TIPS.views));"
    both = _node(_page_script([AWAY], ranked=RANKED, unusual=UNUSUAL), say)
    assert both.startswith("Recorded crashes: each bike crash police reported, narrowed by")
    assert "Risky intersections: where the crash model estimates the most bike crashes" in both
    assert (
        "More crashes than similar intersections (“Stand-out” for short): more bike crashes on"
        in both
    )
    assert both.endswith("The filters apply to recorded crashes only.")
    # A view the city does not have is not described. The Risky button is always in the
    # switch, even with stand-out corners and no top list (--top 0), so it is described too.
    ranked = _node(_page_script([AWAY], ranked=RANKED), say)
    assert "Risky intersections" in ranked and "More crashes than similar" not in ranked
    odd = _node(_page_script([AWAY], unusual=UNUSUAL), say)
    assert "More crashes than similar intersections" in odd and "Risky intersections" in odd
    assert 'id="v-risk" data-v="risk"' in TEMPLATE  # the button that is not optional
    # The button is inside the view switch, so it is hidden with it where there is none.
    rkw = TEMPLATE[TEMPLATE.index('<span id="rkw"') : TEMPLATE.index('<span class="f" id="yf"')]
    assert 'data-term="views" aria-label="What each view shows"' in rkw


def test_a_tip_too_tall_for_either_side_of_its_term_stays_on_the_screen() -> None:
    # CH-001: the views tip is long. In a 256px-tall window it fit neither below nor above
    # its button, and was put above at y=-118, mostly off the screen.
    line = next(x for x in TEMPLATE.splitlines() if x.startswith("function tipTop("))
    cases = [
        ({"top": 60, "bottom": 80}, 50, 800),  # fits below
        ({"top": 700, "bottom": 720}, 171, 800),  # fits above only
        ({"top": 60, "bottom": 80}, 171, 256),  # fits neither: CH-001
        ({"top": 60, "bottom": 80}, 300, 256),  # taller than the window
    ]
    say = f"console.log(JSON.stringify({json.dumps(cases)}.map(c=>tipTop(c[0],c[1],c[2]))));"
    assert _node(line, say) == [86, 523, 77, 8]
    # The tip takes no clicks, so one laid over its own term hides nothing it needs.
    assert "pointer-events:none" in TEMPLATE[TEMPLATE.index("#tip{") :].split("}")[0]


def test_the_key_s_diagram_help_links_to_the_worked_example() -> None:
    # #100: the key explained the diagrams' marks but led nowhere for a whole crash read
    # from its report to its drawing.
    assert '<a href="/*CRASH_DOC*/#a-worked-example"' in TEMPLATE
    howto = TEMPLATE[TEMPLATE.index('id="howtobox"') : TEMPLATE.index('d.querySelector("#howto")')]
    assert "/*CRASH_DOC*/#a-worked-example" in howto
    page = movement.page([AWAY], {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05))
    assert "/*CRASH_DOC*/" not in page
    assert f'href="{links.CRASH_DOC}#a-worked-example"' in page
    # The section is there to link to.
    methods = (Path(__file__).parents[1] / "site/methods/crashes.md").read_text()
    assert "\n## A worked example\n" in methods


def test_a_definition_has_a_button_of_its_own_outside_the_filter_s_label() -> None:
    # The underlined terms were inside their filters' labels, so a tap on "school commute
    # hours" to read what it means ticked the box, and one on "Other party" went to the menu.
    bar = TEMPLATE[TEMPLATE.index("<header>") : TEMPLATE.index("</header>")]
    labels = re.findall(r"<label[^>]*>.*?</label>", bar, re.S)
    assert len(labels) == 10 and not any("data-term" in label for label in labels)
    terms = re.findall(
        r'<(\w+) type="button" class="def" data-term="(\w+)" aria-label="([^"]+)">', bar
    )
    assert [(tag, term) for tag, term, _ in terms] == [
        ("button", "views"),  # beside the view buttons (#100), first in the bar
        ("button", "age"),
        ("button", "years"),
        ("button", "commute"),
        ("button", "cause"),
        ("button", "other"),
        ("button", "wrong"),
        ("button", "dark"),
    ]
    assert bar.count("data-term") == 8
    # The filter is still named by its words, and the button by the term it explains.
    assert '<label><input type="checkbox" id="com"> school commute hours only</label>' in bar
    assert '<label for="mv">Other party</label>' in bar and '<select id="mv">' in bar
    assert terms[3][2] == "What school commute hours means"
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
    # The key's "Key" line, a pop-up's cross, its "See this corner's crashes" and its "Zoom in
    # to its collision diagrams" keep their size, with 44 pixels to tap: a taller pop-up would
    # not fit a phone's map.
    assert (
        '.leaflet-popup-content a:is([data-see],[data-zoom])::after{content:"";position:absolute;'
        "inset:-14px 0}" in PHONE
    )
    assert '.legend summary::after{content:"";position:absolute;inset:-13px -8px}' in PHONE
    assert 'a.leaflet-popup-close-button::after{content:"";position:absolute;inset:-10px}' in PHONE
    # The choice of background is a button there, and on any map too narrow for the open box, which opens it.
    assert "collapsed:innerWidth<=760||map.getSize().x<500}" in TEMPLATE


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
        "everyOne=true;const nums=g=>g._items.map(m=>[m.kind,m.at,m.o.icon.html.replace(/<[^>]+>/g,''),m.o.interactive,"
        "m.o.icon.html.includes('class=\"nin\"')?'in':'pill']);"
        "const out={crashes:[rkNums._items.length,unNums._items.length]};"
        "T_.set('view','risk');out.risk=nums(rkNums);"
        "T_.view(17,{s:34.055,w:-118.045,n:34.065,e:-118.035});out.close=nums(rkNums);"
        "T_.set('view','unusual');T_.view(14,{s:34.0,w:-118.1,n:34.1,e:-118.0});out.odd=nums(unNums);"
        "out.circles=[rkLayer._items.length,unLayer._items.length];console.log(JSON.stringify(out));",
    )
    assert found["crashes"] == [0, 0]
    # Inside a circle of 15px or more, in a pill beside a smaller one (redesign); a number
    # takes no click.  Corners 1 and 3 are three pixels apart: one pill for the two, at
    # the first, where the third's number would have covered the first's.
    assert found["risk"] == [
        ["marker", [34.06, -118.04], "1, 3", False, "pill"],
        ["marker", [34.07, -118.03], "2", False, "pill"],
    ]
    # Closer in they are 30 pixels apart, and each has its own: 1 inside its 16px circle,
    # 2 and 3 (no estimate, a 6px outline) in pills.
    assert found["close"] == [
        ["marker", [34.06, -118.04], "1", False, "in"],
        ["marker", [34.07, -118.03], "2", False, "pill"],
        ["marker", [34.0605, -118.0403], "3", False, "pill"],
    ]
    # At this zoom the circles are too small for all of the first 50 to be numbered: 20
    # are.  They are 11px apart, closer than a number is tall,
    # so alternate ones go in pills (MP-004) and are placed after those inside.
    assert sorted(int(n[2]) for n in found["odd"]) == list(range(1, 21))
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
        "out.push([document.title,T_.ids.title.innerHTML]);}"
        "T_.ids.who.selectedOptions=[{text:'all ages'}];T_.ids.area.selectedOptions=[{text:'city'}];"
        "T_.set('view','risk');toPrint();out.push(T_.ids.ptitleh.textContent);"
        "console.log(JSON.stringify(out));",
    )
    titles = [
        "Bike crashes, Los Altos",
        "Risky intersections from the crash model, Los Altos",
        "More crashes than similar intersections, Los Altos",
    ]
    assert [tab for tab, _heading in found[:4]] == [*titles, titles[0]]
    # The heading is the city, so that nothing after it moves; the view's name is kept for a
    # phone and a screen reader.
    for (_tab, heading), title in zip(found[:4], [*titles, titles[0]], strict=True):
        view = title.removesuffix("Los Altos")
        assert (
            heading
            == f'<span class="tv">{view}</span>Los Altos<span class="tm">, bike crashes</span>'
        )
    assert found[4] == titles[1]  # the printed heading says the same
    page = movement.page([AWAY], {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05), [])
    assert "<title>Bike crashes, Los Altos</title>" in page
    # On a wide screen the heading is the city, in every view: the rest is for a phone and a
    # screen reader (.tv), and a page with no Biking and Walking switch says which it is (.tm).
    assert (
        '<h1 id="title"><span class="tv">Bike crashes, </span>Los Altos'
        '<span class="tm">, bike crashes</span></h1>' in page
    )
    assert "Crash Movement Map" not in page and "Crash movement map" not in page


def test_a_map_published_on_the_site_keeps_the_site_s_name_in_its_tab() -> None:
    """PM-01 (Codex, page-meta round 1): every redraw names the site after the title in
    the tab, while the heading on the page says only what is shown."""
    script = _page_script([AWAY], ranked=RANKED, unusual=UNUSUAL)
    found = _node(
        LAYERS,
        "T_.meta={'meta[name=\"crash-map-site\"]':{content:'Example site'}};",
        script,
        "const out=[[document.title,T_.ids.title.innerHTML]];"
        "for(const v of ['risk','crashes']){T_.set('view',v);"
        "out.push([document.title,T_.ids.title.innerHTML]);}"
        "console.log(JSON.stringify(out));",
    )
    assert [tab for tab, _heading in found] == [
        "Bike crashes, Los Altos | Example site",
        "Risky intersections from the crash model, Los Altos | Example site",
        "Bike crashes, Los Altos | Example site",
    ]
    assert not any("Example site" in heading for _tab, heading in found)


def test_a_pop_up_beside_the_key_steps_clear_of_it() -> None:
    """How far a pop-up steps sideways, its tip still on its mark, and how far the map slides
    for the rest; nothing where the two do not meet or there is no room beside the key."""
    box = "({left:l,right:l+W,top:t,bottom:t+150,width:W})"
    found = _node(
        _page_script([AWAY]),
        f"const stepOf=(l,t,W,edge)=>pastKey({box},{{left:10,right:250,top:180,bottom:700}},edge,190);"
        "console.log(JSON.stringify([stepOf(200,200,400,880),stepOf(20,200,400,880),"
        "stepOf(200,10,400,880),stepOf(260,200,400,880),stepOf(200,200,400,600)]))",
    )
    assert found == [[58, 0], [190, 48], None, None, None]


def test_a_pop_up_opened_from_the_list_leaves_the_map_where_it_is() -> None:
    """It was placed beside the panels as it opened; a slide would change the list under the
    pointer. One opened from its mark still steps clear."""
    moved = _node(
        _page_script([AWAY]),
        "L_.point=o=>o;const box=(l,r)=>({left:l,right:r,top:200,bottom:350,width:r-l});let went=[];"
        "globalThis.innerWidth=1280;byId('map').getBoundingClientRect=()=>box(0,900);"
        "lg.getContainer=()=>({getBoundingClientRect:()=>box(10,250)});map.panBy=by=>went.push(by);"
        "const pop=spot=>{const el={offsetWidth:400,querySelector:q=>q.includes('wrapper')"
        "?{getBoundingClientRect:()=>box(20,420)}:{style:{}}};"
        "return {spot,options:{offset:{x:0,y:7}},getElement:()=>el,update(){}};};"
        "const out=[];for(const spot of [undefined,{lat:1,lon:1}]){went=[];openPop=pop(spot);"
        "clearKey(openPop);out.push([went.length,openPop.off0!==undefined]);}"
        "console.log(JSON.stringify(out))",
    )
    assert moved == [[1, True], [0, False]]


def test_the_header_holds_still_from_view_to_view() -> None:
    # The count's room does not depend on its words, and Filters is as wide as Years.
    assert "@media screen and (min-width:761px){#count{flex:1 1 40em;" in TEMPLATE
    assert "(max-width:760px){#count{min-height:3em}}" in TEMPLATE
    assert "#ftog::after{content:attr(data-b)}" in TEMPLATE
    assert "@media screen and (min-width:481px){.tv{position:absolute;width:1px;" in TEMPLATE
    script = _page_script([AWAY], ranked=RANKED, unusual=UNUSUAL)
    panels = _node(
        script,
        "const out=[T_.ids.ftog.dataset];for(const v of ['crashes','risk','unusual']){T_.set('view',v);"
        "out.push(T_.ids.panel.innerHTML);}console.log(JSON.stringify(out));",
    )
    assert panels.pop(0) == {"a": "Filters", "b": "Years"}  # as wide as the wider of the two
    # Each view's name heads its panel.
    heads = [re.sub("<[^>]*>", "", panel[: panel.index("</h2>")]) for panel in panels]
    assert heads[0] == "Recorded crashes"
    # Not in the class that hides text for screen readers alone, which a phone still needs.
    assert '<h2 class="vname">' in panels[0] and ".tm,.vname{display:none}" in TEMPLATE
    assert heads[1].startswith("Risky intersections")
    assert heads[2].startswith("More crashes than similar intersections")


def test_the_page_has_one_link_colour_and_headings_of_readable_size() -> None:
    styles = TEMPLATE[: TEMPLATE.index("</style>")]
    assert "--link:#1a5fb4}" in styles and TEMPLATE.count("1a5fb4") == 1
    # Links in the page and on the map (Leaflet has a blue of its own), and the lists' buttons.
    assert "a,.leaflet-container a{color:var(--link)}" in styles
    assert "#panel button.go{color:var(--link);text-decoration:underline}" in styles
    # On paper the "Streets in view" headings are 12 pixels, 9 points: redesign 17 puts
    # nothing on paper below 9 points (they were 11.5).
    paper = "#panel table.st th{font-size:12px}"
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
        "T_.set('view','risk');T_.ids.aboutrk.onclick();"
        "console.log(JSON.stringify([T_.key(),T_.panel()]));",
    )
    key, panel = found
    assert "Expected bike crashes per 10 years" in key and "Outlined and numbered: the top" in key
    assert "comparing intersections" not in key and "Each circle" not in key
    assert panel.count("A rate for comparing intersections, not a forecast.") == 1
    assert panel.count("Tested on later years, the model's order picked out") == 1


# What follows is the address of what is on the screen, the way from a corner of the
# model to its crashes, and the search for a street or an intersection.
#
# As in Leaflet, the map goes where it is put or framed and then says that it has moved.
# The stand-in's window then reaches a twentieth of a degree each way from its middle at
# zoom 12.5, and half as far for each step closer; a framing ends at zoom 12.5 about the
# middle of the places it was given.  T_.went lists each move: where the map was put and
# how close, or how many places it was framed on.
MOVES = (
    "T_.went=[];const s_=T_.map.setView;"
    "T_.about=(la,lo)=>{const d=.05*2**(12.5-T_.map._z);T_.map._b={s:la-d,w:lo-d,n:la+d,e:lo+d};};"
    "T_.moved=m=>{m.fire('zoomend');m.fire('moveend');return m;};"
    "T_.map.setView=function(c,z,o){s_.call(this,c,z,o);"
    "const [la,lo]=Array.isArray(c)?c:[c.lat,c.lng];T_.about(la,lo);"
    "T_.went.push(['put',[+la.toFixed(5),+lo.toFixed(5)],this._z]);return T_.moved(this);};"
    "T_.map.fitBounds=function(pts){const mid=k=>pts.reduce((t,p)=>t+p[k],0)/pts.length;"
    "this._z=12.5;T_.about(mid(0),mid(1));T_.went.push(['fit',pts.length]);return T_.moved(this);};"
)
# The page as a reader finds it: its address, what is shown, the filters, where the map
# is, the open pop-up's words, the line about filters at a corner, and the crashes that
# are drawn, each as a mark of its own or several drawn as one (by their place in the page's data).
READ = (
    "const page_=()=>{const c=T_.map.getCenter(),p=T_.map._popup;return {url:T_.url,view:shown(),"
    "count:T_.count(),ftog:T_.ids.ftog.innerHTML.replace(/<[^>]*>/g,''),filters:FILTERS.map(asIs),hi,zoom:T_.map.getZoom(),"
    "centre:[+c.lat.toFixed(5),+c.lng.toFixed(5)],went:T_.went.slice(),"
    "pop:p&&p.open?T_.text(p.said):'',fon:T_.ids.fon.hidden?'':T_.ids.fonsay.textContent,"
    "drawn:T_.crashes().flatMap(m=>m.rs||[m.of]).map(r=>DATA.indexOf(r)).filter(i=>i>=0).sort()};};"
)
# Two crashes at the corner A / B, the one corner with unusually many; one at C / D, the
# model's first corner, outside the city; two away from any corner.  The model's second
# corner, E / F, has no crash, and its third is a few feet from its first.
NEAR = {"i": 8, "lat": 34.06, "lon": -118.04, "n": "C / D", "w": []}
TOP = [
    *RANKED,
    {"r": 2, "c": 2, "n": "E / F", "lat": 34.07, "lon": -118.03, "w": "why not"},
    {"r": 3, "c": 3, "n": "G / H", "lat": 34.06001, "lon": -118.04001, "w": "nearly"},
]
ESTIMATES = {"y": "2019–2023", "u": "per 10 years", "c": [[34.06, -118.04, 4.0, "C / D"]]}
PLACE_ROWS = [
    *AT_CORNER,
    _crash(34.06, -118.04, si=8, la=False, y=2020, pk="other"),
    AWAY,
    _crash(34.031, -118.071, y=2024),
]
HOOKED = "cyclist%20going%20straight%3B%20car%20or%20truck%20right%20turn,%20same%20direction"


def _places_page(
    search: str = "", where: str = "", first: str = "", rows: list[dict[str, Any]] | None = None
) -> tuple[str, str]:
    """The page of ``PLACE_ROWS`` (or of ``rows``) opened at an address: ``search`` before
    the "#" and ``where`` after it.  The Area filter starts on the city, as in a browser."""
    return (
        f"location.search={json.dumps(search)};location.hash={json.dumps(where)};"
        f"T_.ids.area.value='la';{MOVES}{LAYERS}{first}",
        _page_script(
            rows or PLACE_ROWS, sites=[CORNER, NEAR], ranked=TOP, circles=ESTIMATES, unusual=UNUSUAL
        ),
    )


def _places(
    search: str = "", where: str = "", then: str = "", rows: list[dict[str, Any]] | None = None
) -> Any:
    """That page, read back (see ``READ``) once ``then`` has run; ``then`` may add to ``out``,
    and may use the search (see ``FOUND``)."""
    return _node(
        *_places_page(search, where, rows=rows),
        f"{ROW}{READ}{FOUND}const out={{}};{then};console.log(JSON.stringify({{...page_(),...out}}));",
    )


def _reopened(
    state: dict[str, Any], then: str = "", rows: list[dict[str, Any]] | None = None
) -> Any:
    """A fresh tab at the address that the page had in ``state`` (one ``page_()``)."""
    search, _, where = state["url"].removeprefix("/map.html").partition("#")
    return _places(search, "#" + where, then, rows)


# What a reader sees of the page (see READ): all but the moves that brought the map there.
SEEN = ("url", "view", "count", "ftog", "filters", "hi", "zoom", "centre", "pop", "fon", "drawn")


def test_the_address_says_what_the_page_shows() -> None:
    # The address held only where the map was.  A view chosen with "Show", a filter and
    # a picked pattern were lost when the address was sent or the page opened again.
    found = _places(
        then="const urls=out.urls=[T_.url];const say=()=>urls.push(T_.url);"
        "T_.set('view','risk');say();T_.set('view','unusual');say();T_.set('view','crashes');say();"
        "T_.set('who','adult');T_.set('area','all');T_.set('y0','2021');T_.set('y1','2023');"
        "T_.set('com',true);T_.set('mv','turn');T_.set('ws','either');T_.set('dk',true);say();"
        "T_.ids.reset.fire('click');say();"
        # A year that the page would not take back is left out; the other filter is kept.
        "T_.set('y0','1900');T_.set('mv','straight');say();T_.ids.reset.fire('click');"
        f"T_.pick({json.dumps(HOOK)});say();T_.ids.reset.fire('click');"
    )
    plain, risk, unusual, crashes, filtered, reset, year, pattern = found["urls"]
    # As the page opens, and whenever all is as it opens, the address has only the place.
    assert re.fullmatch(r"/map\.html#34\.\d{5},-118\.\d{5},12\.5", plain)
    assert crashes == plain and reset == plain and found["url"] == plain
    assert risk.startswith("/map.html?view=risk#") and unusual.startswith("/map.html?view=unusual#")
    assert filtered == (
        "/map.html?who=adult&area=all&y0=2021&y1=2023&com=1&mv=turn&ws=either&dk=1"
        + plain.removeprefix("/map.html")
    )
    assert year == "/map.html?mv=straight" + plain.removeprefix("/map.html")
    assert pattern == f"/map.html?pattern={HOOKED}" + plain.removeprefix("/map.html")
    # Replaced, never added to: Back still leaves the page.
    assert "replaceState" in TEMPLATE and "pushState" not in TEMPLATE


def test_the_cause_filter_lists_the_causes_on_record_and_shows_only_the_one_chosen() -> None:
    # The recorded cause was in each crash's pop-up alone: "which corners have drivers who
    # did not yield to people walking?" could not be asked of the map.
    yielding = codes.CAUSES["10"]
    assert yielding == "Did not yield to a pedestrian"
    rows = [
        _crash(34.031, -118.071, cause=codes.OTHER_CAUSE),
        _crash(34.032, -118.072, cause=codes.OTHER_CAUSE),
        _crash(34.033, -118.073, cause=codes.OTHER_CAUSE),
        _crash(34.034, -118.074, cause="Unsafe speed"),
        _crash(34.035, -118.075, cause=yielding),
        _crash(34.036, -118.076, cause=yielding),
    ]
    found = _places(
        rows=rows,
        then='out.menu=T_.ids.cause.innerHTML.match(/value="[^"]*"/g);'
        f"T_.set('cause',{json.dumps(yielding)});out.one=page_();"
        "for(const i of ['who','area','cause'])T_.ids[i].selectedOptions=[{text:T_.ids[i].value}];"
        "out.said=filters();"
        "T_.ids.reset.fire('click');",
    )
    # The commonest first, and those with no known cause last however many they are.
    assert found["menu"] == [
        'value=""',
        f'value="{yielding}"',
        'value="Unsafe speed"',
        f'value="{codes.OTHER_CAUSE}"',
    ]
    one = found["one"]
    assert one["count"].startswith("2 ") and one["drawn"] == [4, 5]
    assert one["ftog"] == "Filters (1 set)" and f"cause: {yielding}" in found["said"]
    assert one["url"].startswith("/map.html?cause=Did%20not%20yield%20to%20a%20pedestrian#")
    assert found["count"].startswith("6 ") and "cause=" not in found["url"]
    # A link sent with it opens on the same crashes.
    assert _reopened(one, rows=rows)["drawn"] == [4, 5]


KEYED = [{**r, "k": f"k{i}"} for i, r in enumerate(PLACE_ROWS)]


def test_an_open_crash_and_the_background_are_named_in_the_address() -> None:
    # A link sent with one crash's pop-up open (its collision diagram) opened on its corner
    # with no pop-up, and one sent on the OpenStreetMap background opened on the built-in
    # streets.  Each is now in the address: crash= with the crash's key, and bg=osm.
    found = _places(
        rows=KEYED,
        then="const urls=out.urls=[];const say=()=>urls.push(T_.url.split('#')[0]);"
        "layer.getLayers().find(m=>m.of===DATA[3]).openPopup();say();T_.map.closePopup();say();"
        "T_.osm.on=true;T_.map.fire('baselayerchange');say();"
        # A corner's pop-up is the corner's, not a crash's.
        "layer.getLayers().find(m=>m.of===SITE[7]).openPopup();say();",
    )
    assert found["urls"] == [
        "/map.html?crash=k3",
        "/map.html",
        "/map.html?bg=osm",
        "/map.html?corner=34.05000,-118.05000&open=1&bg=osm",
    ]


def test_the_page_opens_on_the_crash_and_background_its_address_names() -> None:
    found = _places("?crash=k3&bg=osm", rows=KEYED)
    assert found["url"].startswith("/map.html?crash=k3&bg=osm#")
    assert found["zoom"] == 18  # close enough for its collision diagram
    assert found["pop"]  # the crash's pop-up is open
    # A framing given that does not draw the crash's own mark (at zoom 14 a crash at a corner
    # is only part of the corner's circle) gives way to one close on it, and the pop-up opens.
    found = _places("?crash=k0", "#34.05000,-118.05000,14", rows=KEYED)
    assert found["zoom"] == 18 and found["pop"] and "crash=k0" in found["url"]
    # A framing given that does not hold the crash (a window narrower than the sharer's):
    # a mark drawn in the margin beyond it is not on the screen, so the map goes to it.
    # (Here the stand-in's window is the sharer's narrow one, and moves where the map is put.)
    narrow = (
        "T_.map._b={s:34.06,w:-118.04,n:34.08,e:-118.02};const sv=T_.map.setView;"
        "T_.map.setView=function(c,z){const [la,lo]=Array.isArray(c)?c:[c.lat,c.lng];"
        "this._b={s:la-.01,w:lo-.01,n:la+.01,e:lo+.01};return sv.call(this,c,z);};"
    )
    found = _node(
        *_places_page("?crash=k3", "#34.07000,-118.03000,14", first=narrow, rows=KEYED),
        f"{ROW}{READ}{FOUND}console.log(JSON.stringify(page_()));",
    )
    assert found["zoom"] == 18 and found["pop"] and "crash=k3" in found["url"]
    # A collision diagram is drawn set off from its corner (k0's, east of it here).  With
    # the window moved so that the corner is 5 px inside its east edge, the corner is on the
    # screen and the crash is not: that is no mark on the screen, and the map would go to it.
    seen = _node(
        *_places_page("?crash=k0", rows=KEYED),
        "const r=DATA[0],b=T_.map._b,w=b.e-b.w;"
        "T_.map._b={s:b.s,n:b.n,e:-118.05+5*w/T_.map._size.x,w:-118.05+5*w/T_.map._size.x-w};"
        "console.log(JSON.stringify({ox:r.ox,mark:!!layer.getLayers().find(m=>m.of===r),"
        "corner:T_.map.getBounds().contains(where(r)),seen:!!pickMark()}));",
    )
    assert seen["ox"] > 5 and seen["mark"] and seen["corner"] and not seen["seen"]
    # A window so narrow that, centred on the corner, the crash's diagram is beyond it: the
    # map is centred on the crash as drawn, and its pop-up opens.
    tiny = narrow + "T_.map._size={x:30,y:600};"
    found = _node(
        *_places_page("?crash=k0", first=tiny, rows=KEYED),
        f"{ROW}{READ}{FOUND}console.log(JSON.stringify({{...page_(),cx:T_.map.getCenter().lng}}));",
    )
    assert found["zoom"] == 18 and found["pop"] and "crash=k0" in found["url"]
    assert found["cx"] > -118.05  # east of the corner, where k0's diagram is drawn
    # One away from a corner has its own dot at that zoom: the framing given is kept.
    found = _places("?crash=k3", "#34.04000,-118.06000,14", rows=KEYED)
    assert found["zoom"] == 14 and found["pop"] and "crash=k3" in found["url"]
    # A key that no crash has, or a crash the address's filters leave out, opens nothing.
    for asked in ("?crash=nope", "?crash=k3&y0=2024"):
        found = _places(asked, rows=KEYED)
        assert "crash=" not in found["url"] and found["pop"] == ""


def test_the_page_opens_as_its_address_says() -> None:
    asked = "?who=adult&area=all&y0=2021&y1=2023&com=1&mv=turn&ws=either&dk=1"
    found = _places(asked)
    assert found["filters"] == ["adult", "all", "2021", "2023", True, "", "turn", "either", True]
    assert found["ftog"] == "Filters (8 set)" and found["url"].startswith(f"/map.html{asked}#")
    assert found["count"].startswith("0 bike crashes match the filters")
    # The pattern, with a view.
    found = _places(f"?view=risk&pattern={HOOKED}")
    assert found["view"] == "risk" and found["hi"] == HOOK
    assert found["url"].startswith(f"/map.html?view=risk&pattern={HOOKED}#")
    # What the page does not know is passed over, and what it does know is kept: a view
    # it has not, a choice no menu offers, a year outside the records and one that is no
    # number, a box given anything but 1, a pattern no crash has, a corner not on the map.
    found = _places(
        "?view=nowhere&who=elder&area=mars&y0=1900&y1=soon&com=yes&mv=fly&ws=either&dk=0"
        "&pattern=none&corner=1,2"
    )
    assert found["view"] == "crashes" and found["hi"] == "" and found["pop"] == ""
    assert found["filters"] == ["all", "la", "2020", "2024", False, "", "", "either", False]
    assert found["ftog"] == "Filters (1 set)"
    assert re.fullmatch(r"/map\.html\?ws=either#34\.\d{5},-118\.\d{5},12\.5", found["url"])
    assert found["went"][-1] == ["fit", 4]  # framed on the city's four crashes, as with no address


def test_an_open_corner_s_pop_up_is_named_in_the_address() -> None:
    found = _places(
        then="const urls=out.urls=[];const say=()=>urls.push(T_.url.split('#')[0]);"
        # The first row of each list of the model's corners, and its pop-up closed again.
        "T_.set('view','risk');row('rk',1,1);say();T_.map.closePopup();say();"
        "T_.set('view','unusual');row('un',1,1);say();T_.map.closePopup();say();"
        # An intersection's row, among the recorded crashes, and its pop-up closed; its
        # circle; then one crash's own pop-up.
        "T_.set('view','crashes');row('si',7,1);say();T_.map.closePopup();say();"
        "layer.getLayers().find(m=>m.of===SITE[7]).openPopup();say();"
        "layer.getLayers().find(m=>m.of===DATA[3]).openPopup();say();"
    )
    # (Among the recorded crashes the address had the corner alone, as it has for a place
    # come to for its crashes, whose pop-up is not open: a fresh tab could not tell the
    # two apart.  An open pop-up there is now said with open=1, and goes with the pop-up.)
    assert found["urls"] == [
        "/map.html?view=risk&corner=34.06000,-118.04000",
        "/map.html?view=risk",
        "/map.html?view=unusual&corner=34.05000,-118.05000",
        "/map.html?view=unusual",
        "/map.html?corner=34.05000,-118.05000&open=1",
        "/map.html",
        "/map.html?corner=34.05000,-118.05000&open=1",
        "/map.html",
    ]


HERE = "corner=34.05000,-118.05000"


@pytest.mark.parametrize(
    ("asked", "where", "at", "says", "written"),
    [
        # A corner of each view of the model is the corner whose pop-up is open: the map
        # on it with its surroundings.  The site's pages of a city link its corners so.
        (
            "?view=risk&corner=34.06,-118.04",
            "",
            [34.06, -118.04, 16],
            "C / D Risky, #1 of 3 Rank 1 of 3 1 bike crash since 2019.",
            "?view=risk&corner=34.06000,-118.04000",
        ),
        (
            "?view=unusual&corner=34.05,-118.05",
            "",
            [34.05, -118.05, 16],
            "A / B Stand-out, #1 of 1 Rank 1 of 1 2 bike crashes since 2019.",
            f"?view=unusual&{HERE}",
        ),
        # A ranked corner with no estimate and no crash; and one a few feet from another.
        (
            "?view=risk&corner=34.07,-118.03",
            "",
            [34.07, -118.03, 16],
            "E / F Risky, #2 of 3 Rank 2 of 3 No bike crash at this intersection is on this map.",
            "?view=risk&corner=34.07000,-118.03000",
        ),
        (
            "?view=risk&corner=34.06001,-118.04001",
            "",
            [34.06001, -118.04001, 16],
            "G / H Risky, #3 of 3 Rank 3 of 3",
            "?view=risk&corner=34.06001,-118.04001",
        ),
        # With a place of its own, the address keeps it, and the pop-up is opened there.
        # A view of the model's corners needs no open=1, and writes none.
        (
            "?view=risk&corner=34.06,-118.04&open=1",
            "#34.058,-118.042,15",
            [34.058, -118.042, 15],
            "C / D Risky, #1 of 3 Rank 1 of 3",
            "?view=risk&corner=34.06000,-118.04000",
        ),
        # Among the recorded crashes a corner alone is a place come to for its crashes:
        # close enough for the collision diagrams, and no pop-up at any zoom.  The Area
        # filter would have hidden the first corner's one crash.
        (
            "?corner=34.06,-118.04",
            "",
            [34.06, -118.04, 18],
            "",
            "?area=all&corner=34.06000,-118.04000",
        ),
        ("?corner=34.05,-118.05", "", [34.05, -118.05, 18], "", f"?{HERE}"),
        ("?corner=34.05,-118.05", "#34.05,-118.05,16", [34.05, -118.05, 16], "", f"?{HERE}"),
        ("?corner=34.05,-118.05", "#34.05,-118.05,14", [34.05, -118.05, 14], "", f"?{HERE}"),
        # With open=1 it is the corner whose pop-up is open: among its surroundings where
        # the address gives no place, and wherever intersections are drawn as circles.
        (
            "?corner=34.05,-118.05&open=1",
            "",
            [34.05, -118.05, 16],
            "A / B 2 bike crashes, 2022",
            f"?{HERE}&open=1",
        ),
        # Among the collision diagrams a corner has no pop-up, and the address lets the
        # corner go.  (This case expected the pop-up open at zoom 17, as the page then kept
        # one opened from a list or by the search while a circle's closed there.  A fresh
        # tab cannot know which of the two it had been, so the second review round's
        # cases went on differently in it; every corner's pop-up now closes there.)
        ("?corner=34.05,-118.05&open=1", "#34.05,-118.05,17", [34.05, -118.05, 17], "", ""),
        (
            "?corner=34.05,-118.05&open=1",
            "#34.05,-118.05,14",
            [34.05, -118.05, 14],
            "A / B 2 bike crashes, 2022",
            f"?{HERE}&open=1",
        ),
        # A place that leaves the pop-up's corner out of the window, as one written in a
        # wider window may in a narrower: the map is put on the corner, no closer.
        (
            "?corner=34.05,-118.05&open=1",
            "#34.3,-118.3,15",
            [34.05, -118.05, 15],
            "A / B 2 bike crashes, 2022",
            f"?{HERE}&open=1",
        ),
        # The pop-up's corner is not a place come to: Area is left as it is, and where
        # that hides the corner's only crash the pop-up says so.
        (
            "?corner=34.06,-118.04&open=1",
            "",
            [34.06, -118.04, 16],
            "C / D No bike crash here matches the filters.",
            "?corner=34.06000,-118.04000&open=1",
        ),
    ],
)
def test_a_corner_in_the_address_opens_the_map_on_it(
    asked: str, where: str, at: list[float], says: str, written: str
) -> None:
    # (A corner among the recorded crashes used to open its pop-up wherever the zoom drew
    # intersections as circles, and never closer: a guess from the zoom, which a page
    # opened from its own address got wrong both ways.  The address now says which.)
    found = _places(asked, where, "out.again=[refit(),refitOdd()]")
    assert found["centre"] + [found["zoom"]] == at
    assert found["pop"].startswith(says) and bool(found["pop"]) == bool(says)
    assert found["url"] == f"/map.html{written}#{at[0]:.5f},{at[1]:.5f},{at[2]}"
    # The map was put there, not framed on the view's corners first; a print keeps it.
    assert all(move[0] == "put" for move in found["went"]) and found["again"] == [False, False]
    if at[2] == 18:  # the corner's crashes, each drawn as a diagram
        assert found["drawn"] == ([2] if "34.06" in asked else [0, 1])


def test_a_fresh_tab_has_the_pop_up_only_if_the_page_it_came_from_had() -> None:
    # An intersection's pop-up, opened from the list and kept open while the reader zooms
    # in to its surroundings, and gone among the diagrams; and a corner come to for its
    # crashes, seen from further out.  (The pop-up was read at zoom 17 here, where it
    # stayed open; it now closes there, as a circle's does, and is read at zoom 16.)
    there = _places(
        then="row('si',7,1);T_.map.setView([34.05,-118.05],16);out.popup=page_();"
        "T_.map.setView([34.05,-118.05],17);out.diagrams=page_();"
        "T_.set('view','risk');row('rk',1,1);T_.see(34.06,-118.04);"
        "T_.map.setView([34.06,-118.04],16);out.seen=page_();",
    )
    states = ((there["popup"], True), (there["diagrams"], False), (there["seen"], False))
    assert "corner" not in there["diagrams"]["url"] and HERE not in there["seen"]["url"]
    for state, popup in states:
        assert bool(state["pop"]) is popup and ("open=1" in state["url"]) is popup
        search, _, where = state["url"].removeprefix("/map.html").partition("#")
        again = _places(search, "#" + where)
        for key in ("url", "view", "zoom", "centre", "pop", "filters", "fon"):
            assert again[key] == state[key], key


# Ways to a corner among the recorded crashes.  COME: a filter on, and the corner A / B
# come to for its crashes ("See this corner's crashes").  The others open the pop-up of
# A / B: from the list of intersections, from its circle, by the search.
COME = "T_.set('who','adult');T_.see(34.05,-118.05);"
LISTED = "row('si',7,1);"
CIRCLED = (
    "T_.map.setView([34.05,-118.05],16);layer.getLayers().find(m=>m.of===SITE[7]).openPopup();"
)
SEARCHED = "T_.type('a / b');T_.take(0);"
THERE = "corner=34.06000,-118.04000"


def test_printing_leaves_the_corner_in_hand_as_it_was() -> None:
    # Paper's window is not the screen's: laid out for printing, the map may leave a
    # corner out that the screen had in view.  A corner come to and an open pop-up are
    # kept through it, and the address after printing is the address before.
    found = _places(
        then="T_.ids.who.selectedOptions=[{text:'adults'}];T_.ids.area.selectedOptions=[{text:'city'}];"
        "const small=()=>{T_.about(34.05,-118.0585);T_.moved(T_.map);};"  # A / B just out, to the east
        f"{COME}out.come=T_.url;toPrint();small();fromPrint();out.after=[T_.url,T_.ids.fon.hidden];"
        f"{SEARCHED}out.open=T_.url;const p=T_.map._popup;toPrint();small();out.paper=p.open;"
        "fromPrint();out.back=[T_.url,T_.map._popup===p,p.open];",
    )
    assert found["come"].startswith(f"/map.html?who=adult&{HERE}#")
    assert found["after"] == [found["come"], False]
    assert found["open"].startswith(f"/map.html?who=adult&{HERE}&open=1#")
    assert found["paper"] and found["back"] == [found["open"], True, True]


# The stand-in's map as paper has it.  Laid out for printing (the body has the class
# "printing"), the window holds less about the same middle; Leaflet, told of the new
# size, says that the map has moved and changed size.  T_.aside puts the corner or crash
# at (la, lo) near the window's edge: on the screen, off the paper and beyond the margin
# that paper's marks are drawn in.  T_.print is the two ways to print, each running
# `paper` while the page is laid out for it: the browser's own, when the window says
# before and after; and the page's button, which calls the browser's a moment later.
PAPER = (
    "T_.ids.who.selectedOptions=[{text:'all ages'}];T_.ids.area.selectedOptions=[{text:'city'}];"
    "T_.about=(la,lo)=>{const d=.05*2**(12.5-T_.map._z)*(T_.paper?.4:1);"
    "T_.map._b={s:la-d,w:lo-d,n:la+d,e:lo+d};};"
    "T_.map.invalidateSize=function(){const on=document.body.classList.contains('printing');"
    "if(on===!!T_.paper)return this;T_.paper=on;this._size=on?{x:977,y:526}:{x:1000,y:600};"
    "const c=this.getCenter();T_.about(c.lat,c.lng);this.fire('moveend');this.fire('resize');"
    "return this;};"
    "T_.aside=(la,lo)=>{const d=.034*2**(12.5-T_.map._z);T_.about(la-d,lo-d);T_.moved(T_.map);};"
    "const say_=k=>T_.win[k].forEach(f=>f());"
    "T_.print={events(paper){say_('beforeprint');paper();say_('afterprint');},"
    "button(paper){const t_=globalThis.setTimeout;let later;globalThis.setTimeout=f=>{later=f;};"
    "window.print=()=>{say_('beforeprint');paper();say_('afterprint');};"
    "T_.ids.print.fire('click');globalThis.setTimeout=t_;later();}};"
)
AWAY_AT = "T_.map.setView([34.03,-118.07],{});"
ITS_MARK = "layer.getLayers().find(m=>m.of===DATA[3]).openPopup();"
# Each way to a pop-up or to a corner come to: the address it starts from, the steps, the
# place of the corner or crash, how the pop-up begins ("" where there is none) and what
# the address says of the corner ("" for one crash's pop-up and for a pop-up that says
# the view has nothing at a corner: neither is in the address).
PRINTED = {
    "a listed corner": ("", "", LISTED, (34.05, -118.05), "A / B 2 bike", f"{HERE}&open=1#"),
    "a circle": ("", "", CIRCLED, (34.05, -118.05), "A / B 2 bike", f"{HERE}&open=1#"),
    "a found corner": ("", "", SEARCHED, (34.05, -118.05), "A / B 2 bike", f"{HERE}&open=1#"),
    "a crash's row": ("", "", AWAY_AT.format(16) + "row('cr',3,1);", (34.03, -118.07), "Main", ""),
    "a crash's dot": ("", "", AWAY_AT.format(16) + ITS_MARK, (34.03, -118.07), "Main", ""),
    "a diagram": ("", "", AWAY_AT.format(18) + ITS_MARK, (34.03, -118.07), "Main", ""),
    "a corner come to": ("", "", COME, (34.05, -118.05), "", f"who=adult&{HERE}#"),
    "a risky corner's row": (
        "?view=risk",
        "",
        "row('rk',1,1);",
        (34.06, -118.04),
        "C / D Risky, #1 of 3 Rank 1 of 3",
        THERE,
    ),
    "a risky corner in the address": (
        "?view=risk&corner=34.06,-118.04",
        "#34.062,-118.042,16",
        "",
        (34.06, -118.04),
        "C / D Risky, #1 of 3 Rank 1 of 3",
        THERE,
    ),
    "a corner the risky view has not": (
        "?view=risk",
        "",
        SEARCHED,
        (34.05, -118.05),
        "A / B The model shows no circle",
        "",
    ),
    "an unusual corner's row": (
        "?view=unusual",
        "",
        "row('un',1,1);",
        (34.05, -118.05),
        "A / B Stand-out, #1 of 1 Rank 1 of 1",
        HERE,
    ),
    "a risky corner's row, at a place": (
        "?view=risk",
        "#34.06,-118.04,15",
        "row('rk',1,1);",
        (34.06, -118.04),
        "C / D Risky, #1 of 3 Rank 1 of 3",
        THERE,
    ),
    "an unusual corner's row, at a place": (
        "?view=unusual",
        "#34.05,-118.05,15",
        "row('un',1,1);",
        (34.05, -118.05),
        "A / B Stand-out, #1 of 1 Rank 1 of 1",
        HERE,
    ),
}


@pytest.mark.parametrize("how", ["events", "button"])
@pytest.mark.parametrize("way", PRINTED)
def test_printing_leaves_the_screen_and_the_address_exactly_as_they_were(
    way: str, how: str
) -> None:
    # (Review, ML-06.)  Printing narrowed the map, and the change of size closed a pop-up
    # placed by hand whose corner the paper's window left out; a circle's, a dot's or a
    # diagram's pop-up closed too where the paper did not reach its mark.  Paper shows no
    # pop-up, but the screen came back without the pop-up and the address without its
    # corner.  Whichever the pop-up and however it was opened, and for the browser's own
    # print as for the page's button: nothing closes or is written while the page is
    # laid out for printing, and afterwards the page is as it was, with the same pop-up,
    # the focus where it was, and the page and its lists scrolled as far as they were
    # (the layout for paper put both back at the top).
    # (The model's own circles, which no drawing replaces, kept their pop-ups before too.)
    search, where, steps, (la, lo), begins, named = PRINTED[way]
    found = _places(
        search,
        where,
        f"{PAPER}{steps}T_.aside({la},{lo});const p=T_.map._popup,seen=T_.focused;"
        "T_.ids.panel.scrollTop=120;scrollTo(0,60);"
        f"out.was=page_();out.on=T_.map.getBounds().contains([{la},{lo}]);"
        f"T_.print.{how}(()=>{{out.paper=[!!T_.paper,T_.map._size.x,"
        f"T_.map.getBounds().contains([{la},{lo}]),!!p&&p.open,T_.url===out.was.url];"
        "T_.ids.panel.scrollTop=0;scrollTo(0,0);});"
        "out.now=page_();out.same=[T_.map._popup===p,T_.focused===seen,!!T_.paper,T_.map._size.x];"
        "out.scrolled=[scrollX,scrollY,T_.ids.panel.scrollTop];",
    )
    assert found["on"] and found["was"]["pop"].startswith(begins)
    assert bool(found["was"]["pop"]) == bool(begins)
    assert named in found["was"]["url"] and ("corner=" in found["was"]["url"]) == bool(named)
    # On paper: a narrower map without the corner, unless the print frames the map anew
    # on the view's listed corners (a view of the model's corners opened with no place
    # in its address); the pop-up still open, the address unwritten.
    framed = search.startswith("?view=") and not where
    assert found["paper"] == [True, 977, framed, bool(begins), True]
    assert {k: found["now"][k] for k in SEEN} == {k: found["was"][k] for k in SEEN}
    assert found["same"] == [True, True, False, 1000]
    assert found["scrolled"] == [0, 60, 120]


@pytest.mark.parametrize("how", ["events", "button"])
def test_printing_gives_the_focus_back_to_the_row_or_the_diagram_that_had_it(how: str) -> None:
    # Paper's lists are of paper's window, and its diagrams too: a row or a diagram with
    # the focus may not be there, and the focus goes to the list or to the map.  Back on
    # the screen it stayed there.  It returns to the row, or to the diagram, it was on.
    found = _places(
        then=f"{PAPER}keyed('si:7').focus();T_.aside(34.05,-118.05);"
        "const has=()=>T_.focused===T_.ids.panel?'the list':T_.focused===T_.ids.map?'the map'"
        ":T_.focused.dataset.f||T_.focused.id;out.row=[has()];"
        f"T_.print.{how}(()=>out.row.push(has()));out.row.push(has(),T_.focused.inside===T_.ids.panel);"
        "T_.map.setView([34.03,-118.07],18);const of=m=>m.of===DATA[3],on=()=>"
        "T_.focused===T_.ids.map?'the map':T_.focused===layer.getLayers().find(of).getElement();"
        "layer.getLayers().find(of).getElement().focus();T_.aside(34.03,-118.07);out.diagram=[on()];"
        f"T_.print.{how}(()=>out.diagram.push(on()));out.diagram.push(on());",
    )
    assert found["row"] == ["si:7", "the list", "si:7", True]
    assert found["diagram"] == [True, "the map", True]


@pytest.mark.parametrize(
    ("way", "corner", "popup"),
    [
        (COME, HERE, False),
        (LISTED, HERE, True),
        (CIRCLED, HERE, True),
        (SEARCHED, HERE, True),
        (COME + SEARCHED, HERE, True),
        (COME + CIRCLED, HERE, True),
        (COME + "T_.map.setView([34.05,-118.05],14);" + LISTED, HERE, True),
        (COME + "T_.type('c / d');T_.take(0);", THERE, True),
    ],
    ids=["come to", "listed", "circled", "searched", "come to and searched"]
    + ["come to and circled", "come to and listed", "come to and another searched"],
)
def test_the_page_has_one_corner_at_most_as_its_address_has(
    way: str, corner: str, popup: bool
) -> None:
    # (Review, ML-01.)  A corner come to for its crashes and an open pop-up could both be
    # in hand, but the address names one corner.  With a filter on, after "See this
    # corner's crashes" and then the same intersection's pop-up, a fresh tab had the
    # pop-up without the header's words about the filter and "Show every crash here", and
    # closing the pop-up left the corner in one address and not in the other.
    # A corner's pop-up now puts the corner come to out of mind on the page too.
    steps = (
        "out.at=page_();T_.set('who','child');out.filtered=page_();"
        "T_.map.closePopup();out.closed=page_();T_.set('who','all');out.all=page_();"
    )
    found = _places(then=way + steps)
    at = found["at"]
    assert corner in at["url"] and ("&open=1#" in at["url"]) is popup and bool(at["pop"]) is popup
    if popup:  # the header says nothing of a corner come to, and with the pop-up the corner goes
        assert at["fon"] == "" and found["filtered"]["fon"] == ""
        assert "corner" not in found["closed"]["url"] and found["closed"]["fon"] == ""
    else:  # the corner come to stays, with the header's words while a filter is on
        assert (
            at["fon"] == found["filtered"]["fon"] == "1 filter is on: crashes here may be hidden."
        )
        assert corner in found["all"]["url"] and found["all"]["fon"] == ""
    # A fresh tab at the address is as the page was, and goes on as the page did: after a
    # change of filter, the pop-up closed, and another change of filter.
    again = _reopened(at, steps)
    for moment in ("at", "filtered", "closed", "all"):
        fresh = _reopened(found[moment])
        for key in SEEN:
            assert again[moment][key] == found[moment][key], (moment, key)
            assert fresh[key] == found[moment][key], (moment, key)


# Three crashes at the corner A / B: an adult's in 2022, a child's in 2023 and, outside
# the city, an adult's in 2024; and one crash away from any corner.
MIXED = [
    _crash(si=7),
    _crash(si=7, child=True, adult=False, y=2023, ym="Jun 2023"),
    _crash(si=7, la=False, y=2024, ym="Jan 2024"),
    AWAY,
]
# Changes of what is shown, and what the pop-up of A / B says after each ("": closed).
CHANGES = [
    ("", "A / B 2 bike crashes, 2022–2023"),
    ("T_.set('area','all');", "A / B 3 bike crashes, 2022–2024"),
    (f"T_.pick({json.dumps(HOOK)});", "A / B 3 bike crashes, 2022–2024"),
    ("T_.set('who','child');", "A / B 1 bike crash, 2023"),
    ("T_.set('y1','2022');", "A / B No bike crash here matches the filters."),
    ("T_.ids.reset.fire('click');", "A / B 2 bike crashes, 2022–2023"),
    ("T_.set('y0','2023');", "A / B 1 bike crash, 2023"),
    (
        "T_.set('y1','2022');",
        "",
    ),  # From year after To year: no crash is shown, and the header says why
    ("T_.ids.reset.fire('click');", ""),
]


@pytest.mark.parametrize(
    ("way", "asked"),
    [(LISTED, ""), (CIRCLED, ""), (SEARCHED, ""), ("", "?corner=34.05,-118.05&open=1")],
    ids=["listed", "circled", "searched", "address"],
)
def test_a_corner_s_pop_up_says_what_matches_the_filters_as_they_now_are(
    way: str, asked: str
) -> None:
    # (Review, ML-04.)  A pop-up opened from the list of intersections, by the search or by
    # the address kept the words it opened with: "2 bike crashes" after a change to
    # children only, with none on the map, while a fresh tab at the same address said that
    # no crash matched.  A circle's pop-up closed where no crash matched, and its fresh
    # tab, which is not a circle's, said so instead.  Every corner's pop-up now says what
    # one opened there would: after Area, a picked pattern, a filter, the years, Reset.
    then = "out.said=[];" + "".join(f"{change}out.said.push(page_());" for change, _ in CHANGES)
    found = _places(asked, "#34.05,-118.05,16" if asked else "", way + then, MIXED)
    for (_, says), state in zip(CHANGES, found["said"], strict=True):
        assert state["pop"].startswith(says) and bool(state["pop"]) == bool(says), says
        assert ("&open=1#" in state["url"]) == bool(says)
        fresh = _reopened(state, rows=MIXED)
        for key in SEEN:
            assert fresh[key] == state[key], (says, key)
    assert found["said"][2]["hi"] == HOOK and found["said"][3]["hi"] == ""
    assert found["said"][7]["count"].startswith("From year 2023 is after To year 2022")
    # A year that is no year: no crash is shown and the pop-up closes.  (Such a year is
    # not in the address, so a fresh tab has every year; it has no pop-up either.)
    empty = _places(asked, "#34.05,-118.05,16" if asked else "", way + "T_.set('y0','');", MIXED)
    assert empty["pop"] == "" and empty["count"].startswith("The From year is missing.")
    assert "corner" not in empty["url"] and _reopened(empty, rows=MIXED)["pop"] == ""


@pytest.mark.parametrize(
    ("way", "asked"),
    [(LISTED, ""), (CIRCLED, ""), (SEARCHED, ""), ("", "?corner=34.05,-118.05&open=1")],
    ids=["listed", "circled", "searched", "address"],
)
@pytest.mark.parametrize("leave", ["[34.05,-118.05],17", "[34.3,-118.3],16"], ids=["in", "away"])
def test_a_corner_s_pop_up_closes_among_the_diagrams_and_when_its_corner_leaves_the_window(
    way: str, asked: str, leave: str
) -> None:
    # A circle's pop-up closed among the collision diagrams, which show the corner's
    # crashes themselves; one from the list or the search stayed, and stayed open with
    # its corner far off the map, where a fresh tab at its address put it at the map's
    # edge.  Each closes now, the corner leaves the address, and coming back does not
    # open it again: the page is as a fresh tab at each of its addresses.
    then = (
        f"out.open=page_();T_.map.setView({leave});out.left=page_();"
        "T_.map.setView([34.05,-118.05],16);out.back=page_();"
    )
    found = _places(asked, "#34.05,-118.05,16" if asked else "", way + then)
    assert found["open"]["pop"].startswith("A / B 2 bike crashes, 2022")
    assert f"?{HERE}&open=1#" in found["open"]["url"]
    for moment in ("left", "back"):
        assert found[moment]["pop"] == "" and "corner" not in found[moment]["url"], moment
        fresh = _reopened(found[moment])
        for key in SEEN:
            assert fresh[key] == found[moment][key], (moment, key)


@pytest.mark.parametrize(
    ("view", "kind", "corner"),
    [("risk", "rk", "34.06,-118.04"), ("unusual", "un", "34.05,-118.05")],
)
def test_a_model_corner_s_pop_up_closes_when_its_corner_leaves_the_window(
    view: str, kind: str, corner: str
) -> None:
    # The pop-up stayed open with its corner off the map, and the address went on naming
    # the corner: a fresh tab there opened the pop-up and moved the map back to fit it.
    lat, lon = corner.split(",")
    named = f"/map.html?view={view}&corner={lat}000,{lon}000#"
    found = _places(
        f"?view={view}",
        then=f"row('{kind}',1,1);out.open=page_();T_.map.setView([34.3,-118.3],16);"
        f"out.away=page_();T_.map.setView([{corner}],16);out.back=page_();",
    )
    assert found["open"]["pop"] and found["open"]["url"].startswith(named)
    for moment in ("away", "back"):
        assert found[moment]["pop"] == "", moment
        assert found[moment]["url"].startswith(f"/map.html?view={view}#"), moment
    # An address with the corner out of its window, as one written in a wider window may
    # be in a narrower: the map is put on the corner, as close as the address says.
    far = _places(f"?view={view}&corner={corner}", "#34.3,-118.3,15")
    assert far["pop"] == found["open"]["pop"]
    assert far["went"] == [["put", [34.3, -118.3], 15], ["put", [float(lat), float(lon)], 15]]
    assert far["url"] == f"{named}{lat}000,{lon}000,15"
    # With the corner in its window, the pop-up is put where it fits and the map is not
    # moved to fit it: the page stays at its address.  (A link with no place opens the map
    # on the corner.  Leaflet moved the map for its pop-up, once; the card is placed by the
    # page itself, seatCard, and Leaflet's own panning is off.)
    north = round(float(lat) + 0.002, 5)
    near = _places(
        f"?view={view}&corner={corner}", f"#{north},{lon},16", "out.pans=T_.map._popup.pans;"
    )
    assert near["pop"] == found["open"]["pop"] and near["pans"] == 0
    assert near["went"] == [["put", [north, float(lon)], 16]]
    assert near["url"] == f"{named}{north:.5f},{lon}000,16"
    plain = _places(f"?view={view}&corner={corner}", then="out.pans=T_.map._popup.pans;")
    assert plain["pop"] == found["open"]["pop"] and plain["pans"] == 0


def test_a_pop_up_from_a_list_keeps_the_focus_while_it_stays_and_the_map_has_it_when_it_goes() -> (
    None
):
    # A corner's pop-up chosen by keyboard is the same pop-up after a change of filter,
    # with new words and still with the focus and its Escape (which goes back to the
    # list).  A crash's pop-up from the list of crashes stayed open after a filter had
    # taken its crash off the map; it closes, and with the focus in it the focus goes to
    # the map, as at a change of size (expectation changed with that one: review, S-1).
    found = _places(
        then="const words=p=>p.getElement().querySelector('.leaflet-popup-content');"
        "row('si',7,0);const p=T_.map._popup;T_.set('y1','2023');"
        "out.kept=[T_.map._popup===p,p.open,T_.focused===words(p),p.key,T_.text(p.said).slice(0,26)];"
        "T_.set('who','child');out.none=[T_.map._popup===p,T_.focused===words(p),T_.text(p.said)];"
        "p.getElement().onkeydown({key:'Escape',stopPropagation(){}});"
        "out.back=[p.open,T_.focused===T_.ids.panel];T_.ids.reset.fire('click');"
        # The crash away from any corner (the page's fourth), from the list of crashes in view.
        "T_.map.setView([34.03,-118.07],16);row('cr',3,0);const c=T_.map._popup;"
        "T_.set('y1','2023');out.crash=[T_.map._popup===c,c.open,T_.focused===words(c)];"
        "T_.set('who','child');out.gone=[c.open,T_.focused===T_.ids.map,T_.url.includes('who=child')];",
    )
    assert found["kept"] == [True, True, True, "si:7", "A / B 2 bike crashes, 2022"]
    # The corner is on the stand-out list, so its pop-up says so even with none of its crashes
    # matching the filters: the marked corners' pop-ups give what the model's lists say of them.
    assert found["none"] == [
        True,
        True,
        "A / B No bike crash here matches the filters. More crashes than similar intersections, #1 Rank 1 : 3 bike crashes recorded.",
    ]
    assert found["back"] == [False, True]
    assert found["crash"] == [True, True, True] and found["gone"] == [False, True, True]


@pytest.mark.parametrize(
    ("asked", "framed"),
    [
        ("?view=risk&corner=34.5,-118.5", 3),  # no such corner
        ("?view=unusual&corner=34.07,-118.03", 1),  # a ranked corner, not one of this view's
        ("?view=risk&corner=here", 3),
        ("?corner=34.5,-118.5", 4),
    ],
)
def test_a_corner_the_view_has_not_is_passed_over(asked: str, framed: int) -> None:
    found = _places(asked)
    # The rest of the address is kept, and written back without the corner.
    kept = asked.partition("corner")[0].rstrip("?&")
    assert found["pop"] == "" and found["url"].startswith(f"/map.html{kept}#34.")
    assert found["went"][-1] == ["fit", framed]  # framed as the view is without a corner


def test_a_view_chosen_with_show_is_framed_as_its_address_frames_it() -> None:
    # Chosen with "Show", a view was drawn wherever the map happened to be: at San
    # Francisco on a phone, 2 of the 20 ranked corners were in sight.
    found = _places(
        then="const n=T_.went.length;T_.set('view','risk');const ranked=T_.url;"
        # The reader goes to one corner; the recorded crashes are where they were left,
        "T_.map.setView([34.06,-118.04],16);T_.set('view','crashes');const back=T_.url;"
        # and, moved, are there again after another view; a view of the model's corners
        # is framed on them each time it is chosen.
        "T_.map.setView([34.03,-118.07],17);T_.set('view','unusual');T_.set('view','risk');"
        "T_.set('view','crashes');out.moves=T_.went.slice(n);out.urls=[ranked,back];"
    )
    city = found["went"][1]
    assert found["went"][:2] == [["put", [34.05, -118.05], 14], ["fit", 4]] and city == ["fit", 4]
    assert found["moves"] == [
        ["fit", 3],
        ["put", [34.06, -118.04], 16],
        ["put", [34.04025, -118.06025], 12.5],  # the middle of the city's four crashes
        ["put", [34.03, -118.07], 17],
        ["fit", 1],
        ["fit", 3],
        ["put", [34.03, -118.07], 17],
    ]
    assert found["urls"][0].startswith("/map.html?view=risk#")
    assert found["urls"][1] == "/map.html#34.04025,-118.06025,12.5"
    # A place given in the address is for the page as it opens.  Chosen again with
    # "Show", that view is framed on its corners like any other; the recorded crashes,
    # not yet shown, are framed on the city's.  (This expected the view to go back to
    # where it was left, at zoom 18 about one corner: an exception to "each time it is
    # chosen" that the review found, and that is gone.)
    found = _places(
        "?view=risk", "#34.06,-118.04,18", "T_.set('view','crashes');T_.set('view','risk');"
    )
    assert found["went"] == [["put", [34.06, -118.04], 18], ["fit", 4], ["fit", 3]]
    assert found["zoom"] == 12.5 and found["url"].startswith("/map.html?view=risk#")
    found = _places(
        "?view=risk",
        "#34.07,-118.03,15",
        "T_.map.setView([34.06,-118.04],16);T_.set('view','crashes');T_.set('view','risk');",
    )
    assert found["went"] == [
        ["put", [34.07, -118.03], 15],
        ["put", [34.06, -118.04], 16],
        ["fit", 4],
        ["fit", 3],
    ]
    # A place given for the recorded crashes is not the model's corners': they are framed.
    found = _places("", "#34.03,-118.07,15", "T_.set('view','risk');T_.set('view','crashes');")
    assert found["went"] == [
        ["put", [34.03, -118.07], 15],
        ["fit", 3],
        ["put", [34.03, -118.07], 15],
    ]


@pytest.mark.parametrize("view", ["risk", "unusual"])
def test_a_model_corner_leads_to_its_crashes_and_not_to_an_empty_map(view: str) -> None:
    # A risky intersection's pop-up had no way to its crashes.  From a corner with
    # unusually many, the Area filter could leave the reader at a map with no crash, and
    # the address went on saying view=unusual.
    kind, corner, crashes = (
        ("rk", "34.06,-118.04", [2]) if view == "risk" else ("un", "34.05,-118.05", [0, 1])
    )
    found = _places(
        f"?view={view}",
        then=f"T_.set('view','crashes');T_.set('who','child');T_.set('dk',true);T_.set('view','{view}');"
        f"row('{kind}',1,1);out.pop=T_.map._popup.said;T_.see({corner});out.there=page_();"
        # At the crashes, filters chosen again hide them all, which the page says.
        "T_.set('who','child');T_.set('dk',true);out.hid=page_();"
        "out.here=[T_.ids.here.hidden,T_.ids.here.innerHTML];"
        "const n=T_.went.length;T_.ids.allhere.fire('click');out.moved=T_.went.length-n;"
        "out.focus=document.activeElement===T_.ids.map;",
    )
    says = "See the crash" if view == "risk" else "See the 2 crashes"
    assert f'<a href="#" role="button" data-see="{corner}">{says}</a>' in found["pop"]
    # The panel is headed by the corner's name and its crashes (site review 3, M2): the
    # view around it lists other corners' crashes too. The child filter hides some here.
    hidden, said = found["here"]
    assert not hidden
    assert re.fullmatch(
        r"<b>[^<]+</b>: \d+ bike crash(es)? recorded here, 0 shown with the filters on", said
    )
    there = found["there"]
    assert there["view"] == "crashes" and there["pop"] == ""
    assert there["centre"] + [there["zoom"]] == [*map(float, corner.split(",")), 18]
    # Area is widened only where it would hide a crash of the corner. The other filters are
    # put away in the model's view, whose link counts the crashes whatever they were left at:
    # so where they would hide one of those crashes they go back to the start (YF-01).
    area = "all" if view == "risk" else "la"
    assert there["filters"] == ["all", area, "2020", "2024", False, "", "", "", False]
    assert there["fon"] == "" and there["drawn"] == crashes
    # Filters chosen there stay, and the header says that they are on.
    there = found["hid"]
    assert there["filters"] == ["child", area, "2020", "2024", False, "", "", "", True]
    assert there["fon"] == "2 filters are on: crashes here may be hidden." and there["drawn"] == []
    lat, lon = corner.split(",")
    query = f"?who=child{'&area=all' if view == 'risk' else ''}&dk=1&corner={lat}000,{lon}000"
    assert there["url"] == f"/map.html{query}#{lat}000,{lon}000,18"
    # "Show every crash here": the corner's crashes, the map where it was, Area as it was.
    assert found["filters"] == ["all", area, "2020", "2024", False, "", "", "", False]
    assert found["drawn"] == crashes and found["fon"] == "" and found["moved"] == 0
    assert found["focus"] and "who" not in found["url"] and f"corner={lat}000" in found["url"]
    assert (
        '<span id="fon" hidden><span id="fonsay"></span><button id="allhere" type="button">Show every crash here</button></span>'
        in TEMPLATE
    )


def test_a_corner_come_to_for_its_crashes_leaves_the_address_when_it_leaves_the_map() -> None:
    found = _places(
        "?view=risk",
        then="T_.see(34.06,-118.04);T_.set('who','adult');out.at=[T_.url,T_.ids.fon.hidden];"
        "T_.map.setView([34.3,-118.3],18);out.away=[T_.url,T_.ids.fon.hidden];"
        # Back at the corner, it is a place like any other: a fresh tab at the address
        # above would not know that the reader had come to it.
        "T_.map.setView([34.06,-118.04],18);out.back=[T_.url,T_.ids.fon.hidden];"
        # A corner of the model with no crash on the map offers no way to an empty one.
        "T_.set('view','risk');row('rk',2,1);out.none=T_.text(T_.map._popup.said);",
    )
    assert found["at"] == [
        "/map.html?who=adult&area=all&corner=34.06000,-118.04000#34.06000,-118.04000,18",
        False,
    ]
    assert found["away"] == ["/map.html?who=adult&area=all#34.30000,-118.30000,18", True]
    assert found["back"] == ["/map.html?who=adult&area=all#34.06000,-118.04000,18", True]
    assert found["none"] == (
        "E / F Risky, #2 of 3 Rank 2 of 3 No bike crash at this intersection is on this map. About these numbers why not"
        " The estimate is for comparing corners. It is not a forecast or the risk of one trip."
    )


# The clipboard takes what it is given, or refuses; the page's timers wait to be run.
CLIP = (
    "T_.timers=[];globalThis.setTimeout=(f,ms)=>T_.timers.push([f,ms]);globalThis.clearTimeout=()=>{};"
    "Object.defineProperty(globalThis,'navigator',{configurable:true,writable:true,value:{clipboard:{"
    "writeText(u){T_.copied=u;return T_.refuse?Promise.reject(new Error('refused')):Promise.resolve();}}}});"
)


@pytest.mark.parametrize("clipboard", ["granted", "refused", "none"])
def test_copy_link_copies_the_address_and_says_so(clipboard: str) -> None:
    how = {"granted": "", "refused": "T_.refuse=true;", "none": "navigator={};"}[clipboard]
    found = _node(
        *_places_page("?view=risk", first=CLIP + how),
        # A pop-up is open, so the address names its corner.  The clipboard answers later.
        f"{ROW}const l=T_.ids,say=()=>({{said:l.linked.textContent,"
        "field:[!l.linkf.hidden,l.linkf.value,!!l.linkf.selected,document.activeElement===l.linkf]});"
        "row('rk',1,1);l.link.fire('click');setImmediate(()=>{const first=say(),copied=T_.copied,"
        "waits=T_.timers.map(t=>t[1]);T_.timers.forEach(t=>t[0]());const later=l.linked.textContent;"
        "l.linkf.fire('keydown',{key:'Escape'});const escaped=document.activeElement===l.link;"
        "l.linkf.fire('blur');console.log(JSON.stringify({first,copied,waits,later,escaped,"
        "left:say(),href:location.href}));});",
    )
    href = (
        "https://maps.example/map.html?view=risk&corner=34.06000,-118.04000#34.06000,-118.04000,16"
    )
    assert found["href"] == href
    if clipboard == "granted":
        assert found["copied"] == href
        assert found["first"] == {"said": "Link copied", "field": [False, "", False, False]}
        assert found["waits"] == [5000] and found["later"] == ""  # the words go after a while
    else:
        # The address in a field, selected and with the focus, to copy by hand; the
        # words stay as long as the field does, and Escape goes back to the button.
        said = "The browser did not copy the link. Copy it from this field."
        assert found["first"] == {"said": said, "field": [True, href, True, True]}
        assert found["waits"] == [] and found["later"] == said and found["escaped"]
        assert found["left"] == {"said": "", "field": [False, href, True, False]}


def test_the_page_says_that_it_takes_a_corner_in_its_address() -> None:
    # The site copies maps built earlier, which pass a corner over: it links a corner
    # only on a map whose head carries this.
    page = movement.page([AWAY], {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05))
    assert '<meta name="crash-map-links" content="corner">' in page.partition("</head>")[0]


def test_copy_link_is_in_sight_in_every_view_and_not_on_paper() -> None:
    header = TEMPLATE.partition("<header>")[2].partition("</header>")[0]
    filters = header.partition('<span id="filters">')[2].partition('<button id="print"')[0]
    button = (
        '<button id="link" type="button">Copy link<span class="w"> to this view</span></button>'
    )
    # In the header, outside the filters: they are hidden in the two views of the model's
    # corners, and behind their button on a phone.  The words are said to a screen reader.
    assert button in header and button not in filters
    assert '<span id="linked" role="status"></span>' in header
    assert 'aria-label="Link to this view, to copy by hand"' in header
    # A phone has the short name, and 44 pixels to tap as for every button.
    assert "#link .w{display:none}" in PHONE and "button{font-size:16px;min-height:44px}" in PHONE
    assert "#q,#linkf{font-size:16px;min-height:44px}" in PHONE
    # The header is not printed, nor is the address changed by a print (see the print's test).
    assert (
        "header,#credits,.leaflet-control-layers,.leaflet-control-zoom{display:none!important}"
        in TEMPLATE
    )


# The search: two streets called Main Street far apart, a street with no crash, an
# intersection known as a crash's, as a ranked corner and as one with unusually many,
# and two that only the model has.
NAMES = [
    ["Main Street", 34.05, -118.057, 0, "T"],
    ["Main Street", 34.05, -118.05, 0, "T"],
    ["Main Street", 34.05, -118.043, 0, "T"],
    ["Main Street", 34.3, -118.3, 0, "L"],
    ["Oak Road", 34.04, -118.05, 90, "L"],
    ["Élm Avenue", 34.07, -118.05, 0, "L"],
]
CROSS = CORNER | {"n": "Main Street / Oak Road"}
FOUND = (
    "T_.type=t=>{T_.ids.q.value=t;T_.ids.q.fire('input');};"
    "T_.hits=()=>[...T_.ids.hits.innerHTML.matchAll(/<li[^>]*>(.*?)<\\/li>/g)].map(m=>T_.text(m[1]));"
    "T_.keydown=key=>T_.ids.q.fire('keydown',{key,preventDefault(){}});"
    "T_.marked=()=>T_.ids.q.getAttribute('aria-activedescendant');"
    "T_.take=i=>T_.ids.hits.fire('click',{target:{closest:()=>({dataset:{i:String(i)}})}});"
)


def _search(
    then: str, view: str = "", asked: str = "", names: list[list[Any]] | None = None
) -> Any:
    ranked = [
        {"r": 1, "c": 1, "n": "Main Street / Oak Road", "lat": 34.05, "lon": -118.05, "w": "why"},
        {"r": 2, "c": 2, "n": "Elm Avenue / Pine Lane", "lat": 34.07, "lon": -118.03, "w": "so"},
    ]
    circles = {
        "y": "2019–2023",
        "u": "per 10 years",
        "c": [
            [34.05, -118.05, 4.0, "Main Street / Oak Road"],
            [34.08, -118.02, 0.4, "Oak Road / Pine Lane"],
        ],
    }
    unusual = {
        "y": "2019–2024",
        "c": [ODD | {"n": "Main Street / Oak Road", "w": "3 bike crashes."}],
    }
    return _node(
        f"location.search={json.dumps(asked or view and '?view=' + view)};{MOVES}{LAYERS}",
        _page_script(
            [*AT_CORNER, AWAY],
            names or NAMES,
            sites=[CROSS],
            ranked=ranked,
            circles=circles,
            unusual=unusual,
        ),
        f"{READ}{FOUND}const out={{}};{then};console.log(JSON.stringify({{...page_(),...out}}));",
    )


def test_a_street_or_an_intersection_is_found_by_its_name() -> None:
    asked = [
        "main",
        "MAIN ST.",
        "elm ave",
        "oak rd and main",
        "Main & Oak",
        "main st/oak",
        "main and",
        "pine and main",
        "oak",
        "zzz",
        "  ",
    ]
    found = _search(
        f"out.got={{}};for(const t of {json.dumps(asked)}){{T_.type(t);"
        "out.got[t]=[T_.ids.fsay.textContent,T_.hits(),T_.ids.hits.hidden,"
        "T_.ids.q.getAttribute('aria-expanded'),T_.ids.fbox.classList.contains('on')];}"
    )["got"]
    cross = "Main Street / Oak Road intersection"
    # Without case or full stops, and with Street as St: each street of the name, told
    # apart by where it is, and then the intersections on such a street, each once.
    # (The map opens about (34.0433, -118.0567), the middle of the city's crashes: the near
    # street's middle is 0.74 km north and 0.61 km east of that, and the far one's 28 and 22.)
    streets = [
        "Main Street street, 0.6 miles (1.0 km) north-east of the map's middle",
        "Main Street street, 23 miles (36 km) north-west of the map's middle",
    ]
    assert found["main"] == ["3 found.", [*streets, cross], False, "true", True]
    assert found["MAIN ST."] == found["main"] and found["main and"] == found["main"]
    # A street with no crash on it is found, and so is a corner that only the model has.
    assert found["elm ave"][:2] == [
        "2 found.",
        ["Élm Avenue street", "Elm Avenue / Pine Lane intersection"],
    ]
    # The streets come first; of the intersections, one whose name begins with what was typed.
    assert found["oak"][1] == ["Oak Road street", "Oak Road / Pine Lane intersection", cross]
    # Two names find the intersection of the two, however they are joined.
    for two in ("oak rd and main", "Main & Oak", "main st/oak"):
        assert found[two] == ["1 found.", [cross], False, "true", True], two
    # Where the map has no such intersection, it says so and offers the streets.
    assert found["pine and main"][:2] == [
        "No intersection of these streets is among the map's. The streets themselves: 2 found.",
        streets,
    ]
    # No match is said in words, with no list; an empty field says nothing.
    assert found["zzz"] == [
        'No street or intersection on this map matches "zzz".',
        [],
        True,
        "false",
        True,
    ]
    assert found["  "] == ["", [], True, "false", False]


def test_intersections_of_one_name_are_told_apart_by_where_they_are() -> None:
    # A long street meets a ramp or a path of no name at several places, each of them an
    # intersection named for the street alone: four such rows in a list said nothing.
    # (The map opens about (34.04025, -118.06025): the corners are 1.08 km north and 0.94
    # east of that, and 2.19 and 1.86.)
    twins = [CORNER | {"n": "Main Street"}, NEAR | {"n": "Main Street"}]
    found = _node(
        MOVES + LAYERS,
        _page_script(PLACE_ROWS, sites=twins),
        FOUND + "T_.type('main');console.log(JSON.stringify(T_.hits()));",
    )
    assert found == [
        "Main Street intersection, 0.9 miles (1.4 km) north-east of the map's middle",
        "Main Street intersection, 1.8 miles (2.9 km) north-east of the map's middle",
    ]


def test_the_search_is_worked_by_keyboard() -> None:
    found = _search(
        "T_.ids.q.focus();T_.type('main');const marks=out.marks=[T_.marked()];"
        "for(const k of ['ArrowDown','ArrowDown','ArrowUp','ArrowUp'])"
        "{T_.keydown(k);marks.push(T_.marked());}out.chosen=T_.hits()[2];"
        'out.picked=(T_.ids.hits.innerHTML.match(/aria-selected="true"/g)||[]).length;'
        # Enter takes the marked match: the intersection's pop-up opens and has the focus.
        "T_.keydown('Enter');const p=T_.map._popup,box=p.getElement();"
        "out.taken=[T_.ids.q.value,T_.ids.hits.hidden,T_.ids.q.getAttribute('aria-expanded'),T_.marked(),"
        "document.activeElement===box.querySelector('.leaflet-popup-content')];out.there=page_();"
        # Escape in the pop-up closes it and goes back to the field.
        "box.onkeydown({key:'Escape',stopPropagation(){}});"
        "out.back=[p.open,document.activeElement===T_.ids.q];"
        # Enter with no match marked takes the first; Escape puts the list away, then empties the field.
        "T_.type('oak');T_.keydown('Escape');out.shut=[T_.ids.q.value,T_.ids.hits.hidden];"
        "T_.keydown('Escape');out.emptied=T_.ids.q.value;"
        "T_.type('elm');T_.keydown('Enter');out.first=T_.ids.q.value;"
    )
    assert found["marks"] == [None, "hit0", "hit1", "hit0", "hit2"] and found["picked"] == 1
    assert found["chosen"] == "Main Street / Oak Road intersection"
    assert found["taken"] == ["Main Street / Oak Road", True, "false", None, True]
    there = found["there"]
    assert there["centre"] + [there["zoom"]] == [34.05, -118.05, 16]
    assert there["pop"].startswith("Main Street / Oak Road 2 bike crashes, 2022")
    assert "?corner=34.05000,-118.05000&open=1#" in there["url"]
    assert found["back"] == [False, True]
    assert (
        found["shut"] == ["oak", True] and found["emptied"] == "" and found["first"] == "Élm Avenue"
    )
    # The field is a combo box with its list, named for a screen reader.
    for part in (
        '<input id="q" type="text" role="combobox"',
        'aria-label="Find a street or intersection"',
        'aria-controls="hits" aria-autocomplete="list"',
        '<div id="fsay" role="status"></div>',
        '<ul id="hits" role="listbox" aria-label="Streets and intersections found" hidden></ul>',
    ):
        assert part in TEMPLATE, part


# What the search's list is doing: shown or not, as a screen reader hears it, how many
# matches it offers and which is marked.
LIST = (
    "const list=()=>[T_.ids.hits.hidden===false,T_.ids.q.getAttribute('aria-expanded')==='true',"
    "T_.hits().length,T_.marked()];"
)
SHUT = [False, False, 0, None]


def test_the_focus_coming_to_the_search_field_does_not_bring_its_list_back() -> None:
    # (Review, S-1.)  A field that held words listed their matches again whenever the
    # focus came to it.  The focus comes there without the reader: Escape in a pop-up
    # found by keyboard goes back to the field, and the list opened over the map.  The
    # list comes back, with what the field holds, by an arrow key (which marks the first
    # match, or the last), or by a click or a tap in the field; not by the focus alone.
    found = _search(
        f"{LIST}T_.ids.q.focus();T_.type('main / oak');out.typed=list();"
        "T_.keydown('Enter');const p=T_.map._popup;out.taken=[p.open,T_.ids.q.value,...list()];"
        "p.getElement().onkeydown({key:'Escape',stopPropagation(){}});"
        "out.back=[p.open,document.activeElement===T_.ids.q,...list()];"
        "T_.keydown('ArrowDown');out.down=list();T_.keydown('ArrowDown');out.next=T_.marked();"
        "T_.keydown('Escape');out.away=[T_.ids.q.value,...list()];"
        "T_.keydown('ArrowUp');out.up=list();T_.keydown('Escape');"
        "T_.ids.q.fire('click');out.click=list();T_.ids.q.fire('click');out.again=list();"
        "T_.keydown('Escape');T_.ids.link.focus();T_.ids.q.focus();out.tabbed=list();"
        # An empty field has nothing to list, by any of them.
        "T_.type('');T_.keydown('ArrowDown');T_.ids.q.fire('click');out.empty=list();"
    )
    assert found["typed"] == [True, True, 1, None]
    assert found["taken"] == [True, "Main Street / Oak Road", *SHUT]
    assert found["back"] == [False, True, *SHUT]
    # The field holds the intersection's name, which one match answers to.
    assert found["down"] == [True, True, 1, "hit0"] and found["next"] == "hit0"
    assert found["away"] == ["Main Street / Oak Road", *SHUT]
    assert found["up"] == [True, True, 1, "hit0"]
    assert found["click"] == [True, True, 1, None] and found["again"] == found["click"]
    assert found["tabbed"] == SHUT and found["empty"] == SHUT


def test_the_cross_of_a_found_pop_up_taken_with_a_pointer_leaves_the_focus_on_the_map() -> None:
    # A phone's keyboard has an Enter too: a pop-up found with it has the focus, and its
    # cross, tapped, sent the focus back to the search field, which brought the keyboard
    # up again.  Tapped or clicked, the cross leaves the focus on the map; worked by
    # keyboard it goes back to the field, as Escape does.  A row's pop-up goes back to
    # its row either way, as before.
    found = _search(
        f"{ROW}const cross=d=>T_.map._popup.getElement().querySelector('.leaflet-popup-close-button')"
        ".onclick({detail:d}),has=()=>T_.focused===T_.ids.map?'the map':T_.focused.dataset.f"
        "||T_.focused.id,find=()=>{T_.ids.q.focus();T_.type('main / oak');T_.keydown('Enter');};"
        "find();cross(1);out.tapped=has();find();cross(0);out.keyed=has();"
        "T_.map.setView([34.05,-118.05],14);row('si',7,0);cross(1);out.row=has();"
    )
    assert found["tapped"] == "the map" and found["keyed"] == "q" and found["row"] == "si:7"


# Ways for the page itself to close a pop-up found or chosen by keyboard, which has the
# focus: a zoom to the collision diagrams, the corner gone from the window, a year the
# page will not take, a window made too short for the corner.
CLOSERS = {
    "a closer zoom": "T_.view(18);",
    "the corner gone": "T_.map.setView([34.3,-118.3],16);",
    "a year at fault": "T_.set('y0','1800');",
    "a shorter window": (
        "T_.map._b={...T_.map._b,n:34.049};T_.map._size={x:1000,y:300};"
        "T_.map.fire('resize');T_.map.fire('moveend');"  # as Leaflet says, told of a new size
    ),
}


BY_KEYS = {
    "found": ("", "T_.ids.q.focus();T_.type('main / oak');T_.keydown('Enter');"),
    "listed": ("", "T_.map.setView([34.05,-118.05],14);row('si',7,0);"),
    "found among the risky": (
        "risk",
        "T_.ids.q.focus();T_.type('main / oak');T_.keydown('Enter');",
    ),
    "a risky row": ("risk", "row('rk',1,0);"),
    "an unusual row": ("unusual", "row('un',1,0);"),
}


@pytest.mark.parametrize(
    ("chosen", "closer"),
    [
        (chosen, closer)
        for chosen, (view, _) in BY_KEYS.items()
        for closer in CLOSERS
        # The model's corners have no diagrams, and no filters.
        if not (view and closer in ("a closer zoom", "a year at fault"))
    ],
)
def test_a_pop_up_the_page_closes_leaves_the_focus_on_the_map(chosen: str, closer: str) -> None:
    # (Review, S-1.)  A pop-up found by keyboard has the focus.  When the page closed it
    # (the map zoomed in to the diagrams, say), the focus went back to the search field,
    # whose list then opened over the map with every match, and on a phone the keyboard
    # came up; from a row of a list the focus went to the row, and the page scrolled to
    # it; from a model corner's pop-up it fell to the top of the page.  The reader was at
    # the map, so the focus goes there (its keys go on moving and zooming it), the list
    # stays put away, and the field keeps its words.
    view, choose = BY_KEYS[chosen]
    found = _search(
        f"{ROW}{LIST}{choose}const p=T_.map._popup,q=T_.ids.q.value;"
        "out.had=[p.open,T_.focused.inside===p.getElement()];"
        f"{CLOSERS[closer]}out.left=[p.open,T_.focused===T_.ids.map,T_.ids.q.value===q,...list()];",
        view,
    )
    assert found["had"] == [True, True]
    assert found["left"] == [False, True, True, *SHUT]


def test_a_found_street_is_framed_and_named_on_the_map() -> None:
    found = _search(
        "T_.ids.q.focus();T_.type('main');const n=T_.went.length;T_.take(0);"
        "out.moves=T_.went.slice(n);out.names=sFound.getLayers().map(m=>[m.at,m.o.icon.className,T_.text(m.o.icon.html)]);"
        "out.field=[T_.ids.q.value,document.activeElement===T_.ids.q,T_.ids.hits.hidden];"
        # Another thing found takes the names away, and so does emptying the field.
        "T_.type('main');T_.take(1);out.other=sFound.getLayers().map(m=>m.at);"
        "T_.type('');out.gone=sFound.getLayers().length;"
    )
    # Framed on the street's three name points, not the far street's.  The name is
    # written at two of them: the middle one is 70 pixels from the first, and the name is
    # about 110 long.  Taken with the pointer, the field gives up the focus (and a phone
    # its keyboard).
    assert found["moves"] == [["fit", 3]]
    assert found["names"] == [
        [[34.05, -118.057], "sl hl", "Main Street"],
        [[34.05, -118.043], "sl hl", "Main Street"],
    ]
    assert found["field"] == ["Main Street", False, True]
    assert found["other"] == [[34.3, -118.3]] and found["gone"] == 0
    # The names are the screen's: a print has the map without them.
    assert (
        "body.printing .screen,body.printing .hl{display:none}@media print{.screen,.hl{display:none}}"
        in TEMPLATE
    )


@pytest.mark.parametrize(
    ("view", "asked", "at", "says"),
    [
        (
            "",
            "elm and pine",
            [34.07, -118.03, 16],
            "Elm Avenue / Pine Lane No bike crash here matches the filters.",
        ),
        (
            "risk",
            "main / oak",
            [34.05, -118.05, 16],
            "Main Street / Oak Road Risky, #1 of 2 Rank 1 of 2 ",
        ),
        (
            "risk",
            "oak & pine",
            [34.08, -118.02, 16],
            "Oak Road / Pine Lane Not on the Risky list No bike crash at this intersection is on this map. Our estimate: less than 1 bike crash per 10 years.",
        ),
        (
            "unusual",
            "main and oak",
            [34.05, -118.05, 16],
            "Main Street / Oak Road Stand-out, #1 of 1 Rank 1 of 1 ",
        ),
        (
            "unusual",
            "elm and pine",
            [34.07, -118.03, 16],
            "Elm Avenue / Pine Lane Not among the intersections with more crashes than similar ones.",
        ),
    ],
)
def test_a_found_intersection_opens_its_pop_up_in_the_view_shown(
    view: str, asked: str, at: list[float], says: str
) -> None:
    found = _search(
        f"T_.ids.q.focus();T_.type({json.dumps(asked)});T_.take(0);"
        "out.focus=document.activeElement?document.activeElement.id:null;",
        view,
    )
    assert found["view"] == (view or "crashes") and found["centre"] + [found["zoom"]] == at
    assert found["pop"].startswith(says)
    assert found["focus"] is None  # a pointer's choice leaves the focus alone
    if not view:
        # The words are that corner's pop-up, and the address opens them again.
        assert found["url"] == "/map.html?corner=34.07000,-118.03000&open=1#34.07000,-118.03000,16"
        again = _search("", asked="?corner=34.07,-118.03&open=1")
        assert again["pop"] == found["pop"] and again["url"] == found["url"]


def test_on_a_phone_the_search_takes_one_row_and_its_matches_can_be_tapped() -> None:
    header = TEMPLATE.partition("<header>")[2].partition("</header>")[0]
    filters = header.partition('<span id="filters">')[2].partition('<button id="print"')[0]
    assert '<div id="find">' in header and '<div id="find">' not in filters
    # The field and "Copy link" share a row of their own under "Show", "Filters" and
    # "Print", which fill a phone's width: 44 pixels for the field and 4 between rows.
    assert "header{padding:6px 12px;gap:4px 10px}" in PHONE
    assert "#find{flex:1 1 60%;min-width:0}#q{flex:1;width:auto;min-width:0}" in PHONE
    assert "#q,#linkf{font-size:16px;min-height:44px}" in PHONE
    assert "#hits li{min-height:44px;display:flex;align-items:center;font-size:15px}" in PHONE
    # The matches hang under the field, over the map, and are no wider than the screen.
    assert (
        "#fbox,#lkb{position:absolute;z-index:1500;top:100%;margin-top:4px;width:max-content;max-width:min(26em,calc(100vw - 24px))}"
        in TEMPLATE
    )


def test_a_party_whose_path_has_no_length_does_not_stop_the_map_being_drawn() -> None:
    # A path of one point (the crash is where the party's path begins) has no direction
    # for an arrowhead.  Asked for one, the page stopped with an error in the middle of
    # a drawing, and the map zoomed in on such a crash was left without its crashes.
    found = _node(
        _page_script([AWAY]),
        "console.log(JSON.stringify([arrow(DATA[0].p[0],[[5,5]],0,0),"
        "arrow(DATA[0].p[0],[[0,0],[5,5]],0,0).includes('<path')]));",
    )
    assert found == ["", True]


def test_the_phone_sized_controls_stay_off_paper() -> None:
    """The phone rules give each control and list row a 44 px target. A map printed in
    a window under 760 px wide (as the report's PDFs are) matched them too, and spread
    the lists over twice the pages; they belong to screens only."""
    template = (Path(movement.__file__).parent / "movement_map.html").read_text()
    style = template[: template.index("</style>")]
    opening = "@media screen and (max-width:760px){"
    start = style.index(opening) + len(opening)
    depth, end = 1, start
    while depth:
        depth += {"{": 1, "}": -1}.get(style[end], 0)
        end += 1
    phones = style[start:end]
    elsewhere = style[: start - len(opening)] + style[end:]
    # A corner's card has full-size buttons on every screen, in "@media screen" rules too.
    elsewhere = re.sub(r"@media screen[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", elsewhere)
    assert "min-height:44px" in phones and "height:44px" in phones
    assert "44px" not in elsewhere


def test_the_credits_call_the_repository_source_code() -> None:
    """A reader does not know the project's name: the link says what it leads to."""
    page = (Path(movement.__file__).parent / "movement_map.html").read_text()
    assert ">bike-safety-ca</a>" not in page and "Made with" not in page
    assert page.count('href="/*REPO*/"') == 3
    assert ">source code</a>" in page and page.count("Source code: <a") == 2


def test_an_address_from_the_home_page_finds_its_street() -> None:
    read = (
        "out.q=T_.ids.q.value;out.hits=T_.hits();out.hidden=T_.ids.hits.hidden;"
        "out.say=T_.ids.fsay.textContent"
    )
    # One street of just that name: the map goes to it, and the list is put away.
    one = _search(read, asked="?find=oak%20road")
    assert [one["q"], one["hits"], one["hidden"]] == ["Oak Road", [], True]
    # Two streets of the name, far apart: the field lists those two to choose from, not
    # the intersections on them, which typing the name would add.
    two = _search(read, asked="?find=Main+Street")
    assert two["q"] == "Main Street" and not two["hidden"] and two["say"] == "2 found."
    assert [h.split(" street")[0] for h in two["hits"]] == ["Main Street", "Main Street"]
    # No such street: the field says so.
    none = _search(read, asked="?find=Zzz")
    assert none["say"] == 'No street or intersection on this map matches "Zzz".'
    # Without the parameter the field stays empty.
    assert _search(read, asked="?view=crashes")["q"] == ""


def test_an_address_names_a_street_whole_whatever_else_shares_its_words() -> None:
    read = "out.q=T_.ids.q.value;out.hits=T_.hits();out.hidden=T_.ids.hits.hidden"
    # Twelve streets that begin like it would fill the list before it (HS-002); and a
    # street whose name the field would read as two streets meeting.
    many = [[f"Oak Rd {i:02}", 34.0 + i / 100, -118.2, 0, "L"] for i in range(12)]
    names = [*NAMES, *many, ["Main & Oak Road", 34.2, -118.2, 0, "L"]]
    exact = _search(read, asked="?find=Oak%20Road", names=names)
    assert [exact["q"], exact["hits"], exact["hidden"]] == ["Oak Road", [], True]
    both = _search(read, asked="?find=Main%20%26%20Oak%20Road", names=names)
    assert [both["q"], both["hits"], both["hidden"]] == ["Main & Oak Road", [], True]


def test_main_roads_are_named_at_city_zoom_shortened_and_spaced() -> None:
    # Made-up labels: a main road named at three points along it, a next road and a local street.
    labels = [
        ["Main Road", 34.05, -118.05, 0, "M"],
        ["Main Road", 34.0502, -118.0495, 0, "M"],  # a few pixels on: too close to the first
        ["Main Road", 34.05, -117.90, 0, "M"],  # far along the road: named again
        ["Oak Avenue", 34.15, -118.0, 90, "T"],
        ["Elm Street", 33.95, -118.15, 0, "L"],
    ]
    found = _node(
        _page_script([AWAY], labels=labels),
        "{const named=()=>labs.getLayers?labs.getLayers():labs._items;"
        "const see=z=>{T_.view(z,{s:33.9,w:-118.2,n:34.2,e:-117.8});base();"
        "return named().map(m=>m.o.icon.html.replace(/<[^>]+>/g,''));};"
        "console.log(JSON.stringify({z13:see(13),z15:see(15),z17:see(17)}));}",
    )
    assert found["z13"] == ["Main Rd", "Main Rd"]
    assert sorted(found["z15"]) == ["Main Rd", "Main Rd", "Oak Ave"]
    assert "Elm St" in found["z17"]


def test_the_city_line_is_drawn_and_named_in_the_key() -> None:
    ring = [34.0, -118.1, 34.0, -118.0, 34.1, -118.0, 34.1, -118.1, 34.0, -118.1]
    script = _page_script([AWAY], city_line=[ring])
    found = _node(
        script,
        "T_.set('area','la');legend();const k=()=>lg.getContainer().querySelector('.kb').querySelector('.cityk').innerHTML;"
        "const la=k();T_.set('area','all');legend();"
        "console.log(JSON.stringify({la,all:k(),rings:cityRings.length}));",
    )
    assert found["rings"] == 1
    # Only "City boundary": a crash counted for the city may be drawn just beyond it (MR-002).
    assert "City boundary" in found["la"] and "inside" not in found["la"]
    assert "City boundary" in found["all"]
    # With no outline there is no line, and the key says nothing of one.
    none = _node(
        _page_script([AWAY]),
        "legend();console.log(JSON.stringify(lg.getContainer().querySelector('.kb').querySelector('.cityk').innerHTML));",
    )
    assert none == ""


def test_a_report_picture_draws_the_city_line_to_be_read_and_names_its_sides() -> None:
    # The city is the frame's west half (the stand-in's frame is lat 34.0-34.1,
    # lon -118.1 to -118.0); the line runs north-south through the middle.
    ring = [33.9, -118.2, 33.9, -118.05, 34.2, -118.05, 34.2, -118.2, 33.9, -118.2]
    script = _page_script([AWAY], city_line=[ring])
    show = (
        "setTimeout(()=>{const g=T_.groups.find(g=>g._items.some(m=>m.o&&m.o.pane==='cityNames'));"
        "console.log(JSON.stringify({city:CITY,names:g?g._items.map(m=>[m.o.icon.html.replace(/<[^>]+>/g,''),"
        "m.at.lng]):[]}));},0);"
    )
    found = _node("location.search='?line=Elmtown%3BOak%20Town';", script, show)
    side = dict(found["names"])
    assert set(side) == {found["city"], "Elmtown · Oak Town"}
    assert side[found["city"]] < -118.05 < side["Elmtown · Oak Town"]  # each on its own side
    # With no city across known, the city's side alone; with no line= the map is as ever.
    alone = _node("location.search='?line=';", script, show)
    assert [n for n, _ in alone["names"]] == [alone["city"]]
    assert _node(script, show)["names"] == []
    # Out of the frame, no names.
    far = [33.0, -117.0, 33.0, -116.9, 33.1, -116.9, 33.0, -117.0]
    away = _node("location.search='?line=Elmtown';", _page_script([AWAY], city_line=[far]), show)
    assert away["names"] == []


def test_the_outline_becomes_rings_of_lat_lon_holes_kept() -> None:
    from shapely.geometry import Polygon

    square = Polygon(
        [(400000, 3770000), (402000, 3770000), (402000, 3772000), (400000, 3772000)],
        holes=[[(400500, 3770500), (400900, 3770500), (400900, 3770900), (400500, 3770900)]],
    )
    found = movement.rings(square, "EPSG:26911")
    assert len(found) == 2  # the edge and the hole
    lat, lon = found[0][0], found[0][1]
    assert 0 < lat < 90 and -125 < lon < -110  # latitude first, in California's longitudes
    assert found[0][:2] == found[0][-2:]  # each ring is closed
    assert movement.rings(None, "EPSG:26911") == []


def test_turned_names_close_together_are_not_both_drawn() -> None:
    # MR-001: two names at 45 degrees whose centres are 60px apart on both axes overlap
    # along the text; the second is left out.  The stand-in map is 0.4 degrees across.
    step = 0.4 * 60 / 800
    labels = [
        ["Long Diagonal Road", 34.05, -118.05, 45, "M"],
        ["Other Diagonal Road", 34.05 - step, -118.05 + step, 45, "M"],
    ]
    found = _node(
        _page_script([AWAY], labels=labels),
        "{T_.view(13,{s:33.85,w:-118.25,n:34.25,e:-117.85});base();"
        "const items=labs.getLayers?labs.getLayers():labs._items;"
        "console.log(JSON.stringify(items.length));}",
    )
    assert found == 1


def test_an_outline_that_is_not_the_city_limit_is_named_for_what_it_is() -> None:
    # MR-002: a custom report area is the edge of what the map covers, not the city line.
    ring = [34.0, -118.1, 34.0, -118.0, 34.1, -118.0, 34.0, -118.1]
    found = _node(
        _page_script([AWAY], city_line=[ring], line_is_city=False),
        "legend();console.log(JSON.stringify("
        "lg.getContainer().querySelector('.kb').querySelector('.cityk').innerHTML));",
    )
    assert "Edge of the area this map covers" in found and "City boundary" not in found


def test_the_shortened_names_on_the_map_are_found_by_search() -> None:
    # MR-004: "Central Expwy" and "Coast Fwy", as the map shows them, match the full names.
    found = _node(
        _page_script([AWAY]),
        "console.log(JSON.stringify([sWords('Central Expwy').join(' ')===sWords('Central Expressway').join(' '),"
        "sWords('Coast Fwy').join(' ')===sWords('Coast Freeway').join(' ')]));",
    )
    assert found == [True, True]


def test_a_number_beside_a_small_circle_is_a_pill_clear_of_circles_and_other_pills() -> None:
    # Redesign: ranked corners too small for their number get an ink pill with a leader,
    # placed in the first of eight directions and three distances clear of every circle
    # and of the pills already placed.  Here two small ranked corners (no estimate, 6px
    # outlines) sit 25px west of a big unranked circle and 10px apart, so the first
    # choice, to the right, is blocked for both.  (0.1 degree is 1000 by 600 pixels.)
    circles = {"y": "2019–2023", "u": "per 10 years", "c": [[34.06, -118.04, 4.0, "Big / Circle"]]}
    ranked = [
        {"r": 1, "c": 1, "n": "A / B", "lat": 34.06, "lon": -118.0425, "w": "why"},
        {"r": 2, "c": 12, "n": "C / D", "lat": 34.0615, "lon": -118.0425, "w": "why"},
    ]
    found = _node(
        LAYERS,
        _page_script([AWAY], ranked=ranked, circles=circles),
        "T_.set('view','risk');T_.view(14,{s:34.0,w:-118.1,n:34.1,e:-118.0});"
        "const discs=[...rkAt.values()].map(c=>{const p=T_.map.latLngToContainerPoint(c.at);return {x:p.x,y:p.y,r:c.o.radius};});"
        "const pills=rkNums._items.map(m=>{const p=T_.map.latLngToContainerPoint(m.at),h=m.o.icon.html,"
        "n=k=>+h.match(new RegExp(k+':(-?[0-9.]+)px'))[1],l=p.x+n('left'),t=p.y+n('top');"
        "const q=k=>+h.match(new RegExp(k+'=\"(-?[0-9.]+)\"'))[1],ex=p.x+q('x2'),ey=p.y+q('y2'),r=l+n('width'),b=t+18;"
        "return {txt:h.replace(/<[^>]+>/g,''),l,t,r,b,lead:/<line /.test(h),meets:ex>=l&&ex<=r&&ey>=t&&ey<=b,diag:q('y1')!==0&&q('x1')!==0};});"
        "const overC=b=>discs.some(d=>{const x=Math.max(b.l,Math.min(d.x,b.r)),y=Math.max(b.t,Math.min(d.y,b.b));return (x-d.x)**2+(y-d.y)**2<d.r*d.r;});"
        "const overP=pills.some((a,i)=>pills.some((b,j)=>i<j&&a.l<b.r&&a.r>b.l&&a.t<b.b&&a.b>b.t));"
        "console.log(JSON.stringify({txt:pills.map(p=>p.txt),lead:pills.map(p=>p.lead),meets:pills.map(p=>p.meets),diag:pills.some(p=>p.diag),"
        "clear:pills.map(p=>!overC(p)),overP}));",
    )
    assert found["txt"] == ["1", "12"]
    assert found["lead"] == [True, True]
    # Each leader reaches its pill, a diagonal one too (MP-003).
    assert found["meets"] == [True, True] and found["diag"] is True
    assert found["clear"] == [True, True] and found["overP"] is False


def test_the_model_s_colours_follow_the_redesign() -> None:
    # Risk: one blue ramp, pale at half a crash and dark at the city's most; ranked corners
    # outlined in ink at 1.8px, the rest in white at 1.2px; a number inside a dark fill is
    # white.  Unusual: two purples with a white 1.8px edge, over faint grey dots, one for
    # each place a recorded crash is drawn, which take no click.
    circles = {
        "y": "2019–2023",
        "u": "per 10 years",
        "c": [[34.06, -118.04, 4.0, "Top / Corner"], [34.07, -118.03, 0.5, "Low / Corner"]],
    }
    unusual = {
        "y": "2019–2024",
        "c": [
            ODD | {"w": "."},
            ODD | {"c": 2, "lat": 34.06, "lon": -118.04, "x": 0.3, "v": False, "w": "."},
        ],
    }
    rows = [AWAY, _crash(34.03, -118.07, sv="2"), _crash(34.04, -118.06)]
    found = _node(
        LAYERS,
        _page_script(rows, ranked=RANKED, circles=circles, unusual=unusual),
        "T_.set('view','risk');T_.view(17,{s:34.055,w:-118.045,n:34.065,e:-118.035});"
        "const rk=rkLayer._items.map(c=>[c.o.fillColor,c.o.color,c.o.weight]);"
        "const inside=rkNums._items.map(m=>m.o.icon.html).find(h=>h.includes('nin'));"
        "const un=unLayer._items.filter(c=>c.kind==='circle').map(c=>[c.o.fillColor,c.o.color,c.o.weight]);"
        "T_.set('view','unusual');const ctx=unContext._items.map(c=>[c.o.fillOpacity,c.o.interactive,c.o.stroke]);"
        "console.log(JSON.stringify({rk,inside,un,ctx}));",
    )
    # The listed corner is drawn over the others, so last.
    (low_fill, low_edge, low_w), (top_fill, top_edge, top_w) = found["rk"]
    assert top_fill == "rgb(22,62,122)" and (top_edge, top_w) == ("--ink", 1.8)
    assert low_fill == "rgb(195,214,238)" and (low_edge, low_w) == ("#fff", 1.2)
    assert "color:#fff" in found["inside"]
    assert found["un"] == [["#bcb4dd", "#fff", 1.8], ["#54278f", "#fff", 1.8]]
    assert (
        found["ctx"] == [[0.38, False, False]] * 2
    )  # two places: AWAY and the second crash share one


def test_pale_injury_dots_have_a_darker_edge_and_every_crash_dot_is_big_enough() -> None:
    # Redesign: complaint of pain (4) and no injury (0) are pale on the white streets, so
    # their dots have a darker edge; the others a white one.  No dot under 4.5px.
    rows = [
        _crash(34.03, -118.07, sv="4"),
        _crash(34.04, -118.06, sv="2"),
        _crash(34.05, -118.08, sv="0"),
    ]
    found = _node(
        _page_script(rows),
        "T_.view(12,{s:33.9,w:-118.3,n:34.2,e:-117.9});"
        "console.log(JSON.stringify(layer._items.filter(c=>c.kind==='circle').map(c=>[c.o.fillColor,c.o.color,c.o.radius])));",
    )
    assert sorted(found) == sorted(
        [["--sev4", "--sev4-edge", 4.5], ["--sev2", "#fff", 4.5], ["--sev0", "--sev0-edge", 4.5]]
    )


@pytest.mark.parametrize(
    ("lon", "two"),
    [
        # 12px apart: the 2 moves onto the part of its circle still showing, clear of 3.
        (-118.0588, "in"),
        # 5px apart and 2 at its largest (loop 2's MP-002): the crescent of 2 still showing
        # is just wide enough, about 15px out from its centre, away from 3.
        (-118.0595, "in-far"),
        # 2px apart (MP-004's case): only a 7px sliver of 2 shows, too narrow for the
        # digit, so its number goes in a pill (the decision for a circle with no room).
        (-118.05982, "pill"),
    ],
)
def test_unusual_corners_numbers_are_readable_when_corners_are_close(lon: float, two: str) -> None:
    # MP-001: white on the dark purple, ink on the light one.  MP-002 and MP-004: a number
    # sits inside its own circle where that circle shows.  The pale 2, drawn over the
    # one below it in the list, covers the centre of the dark 3.  (0.1 degree is 1000 by 600 pixels.)
    unusual = {
        "y": "2019–2024",
        "c": [
            ODD | {"lat": 34.08, "lon": -118.02, "x": 2.0, "w": "."},
            ODD
            | {
                "c": 3,
                "lat": 34.05,
                "lon": -118.06,
                "x": 2.0 if two == "in-far" else 1.2,
                "v": True,
                "w": ".",
            },
            ODD | {"c": 2, "lat": 34.05007, "lon": lon, "x": 0.3, "v": False, "w": "."},
        ],
    }
    found = _node(
        LAYERS,
        _page_script([AWAY], unusual=unusual),
        "T_.set('view','unusual');T_.view(14,{s:34.0,w:-118.1,n:34.1,e:-118.0});"
        "const disc=n=>{const c=unOf.get(n);return {p:T_.map.latLngToContainerPoint(c.at),r:c.o.radius};};"
        "console.log(JSON.stringify(unNums._items.map(m=>{const h=m.o.icon.html,p=T_.map.latLngToContainerPoint(m.at),"
        "g=k=>+h.match(new RegExp(k+':(-?[0-9.]+)px'))[1],n=+h.replace(/<[^>]+>/g,''),inside=h.includes('class=\"nin\"'),"
        "l=p.x+g('left'),t=p.y+g('top'),b={l,t,r:l+g('width'),b:t+16},"
        "hit=d=>{const x=Math.max(b.l,Math.min(d.p.x,b.r)),y=Math.max(b.t,Math.min(d.p.y,b.b));return (x-d.p.x)**2+(y-d.p.y)**2<d.r*d.r;};"
        "return [n,inside?'in':'pill',inside?h.match(/color:([^;\"]+)/)[1]:null,n===3&&inside?!hit(disc(2)):true];})));",
    )
    found = sorted(found)
    assert found[0] == [1, "in", "#fff", True]
    assert found[1] == [2, "in", "var(--ink)", True]
    assert found[2] == ([3, "pill", None, True] if two == "pill" else [3, "in", "#fff", True])


def test_a_number_finds_the_clear_patch_between_two_circles_drawn_over_its_own() -> None:
    # Loop 2's MP-002, round 2: two pale circles drawn over the dark 3 leave a patch of it
    # clear below and to the left, between any fixed directions; the 3 is found a place
    # there, inside, in white, touching neither.  (0.1 degree is 1000 by 600 pixels.)
    unusual = {
        "y": "2019–2024",
        "c": [
            ODD | {"c": 3, "lat": 34.05, "lon": -118.06, "x": 2.0, "w": "."},
            # The reviewer's corners, at the pixel offsets real zoom 14 gives them (18px left and
            # 17 up; 18 right and 15.5 down), in the stand-in's degrees.
            ODD | {"c": 1, "lat": 34.0528333, "lon": -118.0618, "x": 1.13, "v": False, "w": "."},
            ODD | {"c": 2, "lat": 34.0474167, "lon": -118.0582, "x": 1.0, "v": False, "w": "."},
        ],
    }
    found = _node(
        LAYERS,
        _page_script([AWAY], unusual=unusual),
        "T_.set('view','unusual');T_.view(14,{s:34.0,w:-118.1,n:34.1,e:-118.0});"
        "const disc=n=>{const c=unOf.get(n);return {p:T_.map.latLngToContainerPoint(c.at),r:c.o.radius+0.9};};"
        "const m=unNums._items.find(m=>m.o.icon.html.replace(/<[^>]+>/g,'')==='3'),h=m.o.icon.html,p=T_.map.latLngToContainerPoint(m.at),"
        "g=k=>+h.match(new RegExp(k+':(-?[0-9.]+)px'))[1],l=p.x+g('left'),t=p.y+g('top'),b={l,t,r:l+g('width'),b:t+16},"
        "hit=d=>{const x=Math.max(b.l,Math.min(d.p.x,b.r)),y=Math.max(b.t,Math.min(d.p.y,b.b));return (x-d.p.x)**2+(y-d.p.y)**2<d.r*d.r;};"
        'console.log(JSON.stringify([h.includes(\'class="nin"\'),(h.match(/color:([^;"]+)/)||[])[1],!hit(disc(1))&&!hit(disc(2))]));',
    )
    assert found == [True, "#fff", True]


def test_the_view_switch_is_three_buttons_and_the_filters_say_when_they_do_not_apply() -> None:
    # Redesign: one switch selects the view; the Show menu, out of sight, keeps the
    # view as before.  A button press is a change of view; the pressed button follows
    # the view however it changed.  In the model's views only the years are left of the
    # crash filters, and a sentence says what they do.
    unusual = {"y": "2019–2024", "c": [ODD | {"w": "."}]}
    found = _node(
        LAYERS,
        _page_script([AWAY], ranked=RANKED, unusual=unusual),
        "const press=v=>T_.ids.seg.listeners.click.forEach(f=>f({target:{closest:()=>({dataset:{v}})}}));"
        "const now=()=>[shown(),['crashes','risk','unusual'].map(v=>T_.ids['v-'+v].getAttribute('aria-pressed')),"
        "T_.ids.yrs.hidden,T_.ids.filters.hidden];"
        "const out=[now()];press('risk');out.push(now());T_.set('view','unusual');out.push(now());"
        "press('crashes');out.push(now());console.log(JSON.stringify({out}));",
    )
    assert found["out"] == [
        ["crashes", ["true", "false", "false"], True, False],
        ["risk", ["false", "true", "false"], False, False],
        ["unusual", ["false", "false", "true"], False, False],
        ["crashes", ["true", "false", "false"], True, False],
    ]
    assert 'id="v-unusual"' in TEMPLATE  # its button is added only where the view exists
    assert "#filters.yo>:not(#yf):not(#fend){display:none}" in TEMPLATE


def test_more_filters_hold_the_four_less_used_filters_and_count_those_set() -> None:
    # Redesign: school commute hours, other party, wrong side and after dark go in a
    # More filters menu, its button counting those set; Escape closes it.
    menu = TEMPLATE[TEMPLATE.index('<span id="morebox"') : TEMPLATE.index('<button id="reset"')]
    assert TEMPLATE.index('<button id="reset"') < TEMPLATE.index(
        "</span></span>", TEMPLATE.index('<span id="morebox"')
    )  # Reset ends the menu
    assert all(f'id="{i}"' in menu for i in ("com", "cause", "mv", "ws", "dk"))
    assert 'id="who"' not in menu and 'id="y0"' not in menu
    found = _node(
        _page_script([AWAY]),
        "const out=[T_.ids.moretog.textContent];T_.set('ws','either');T_.set('dk',true);out.push(T_.ids.moretog.textContent);"
        "T_.ids.moretog.fire('click');out.push(T_.ids.morebox.hidden);"
        "T_.doc.keydown.forEach(f=>f({key:'Escape'}));out.push(T_.ids.morebox.hidden);console.log(JSON.stringify(out));",
    )
    assert found == ["More filters", "More filters (2)", False, True]


def test_the_key_is_at_the_bottom_left() -> None:
    assert 'L_.control({position:"bottomleft"})' in TEMPLATE


def test_a_framing_clears_the_key_on_the_left_where_it_now_is() -> None:
    # MC-003: the key moved to the bottom left; a framing keeps in from the left edge by
    # its width and 16 pixels (it is tall and narrow), the credits from the bottom.
    found = _node(
        f"T_.ids.map.rect={_rect(0, 0, 1000, 600)};T_.credits.rect={_rect(700, 580, 1000, 600)};"
        f'window.L.DomUtil.create=()=>Object.assign(T_.el("legend"),{{rect:{_rect(10, 200, 250, 590)}}});',
        _page_script([AWAY]),
        "console.log(JSON.stringify(clear()));",
    )
    assert found == {"tl": [266, 24], "br": [24, 36]}


def test_escape_in_search_leaves_the_focus_in_search() -> None:
    # MC-002: Escape closes More filters; the focus goes back to its button only when it
    # was inside the menu.  (MC-004: the backing Show menu is hidden from screen readers.)
    found = _node(
        _page_script([AWAY]),
        "const escAt=at=>{T_.ids.moretog.fire('click');T_.focused=at;T_.doc.keydown.forEach(f=>f({key:'Escape'}));"
        "return [T_.ids.morebox.hidden,T_.focused===T_.ids.moretog];};"
        "const q=Object.assign(T_.ids.q,{closest:()=>null}),w=Object.assign(T_.ids.ws,{closest:s=>s==='#more'?T_.ids.more:null});"
        "console.log(JSON.stringify([escAt(q),escAt(w)]));",
    )
    assert found == [[True, False], [True, True]]
    assert '<label class="vh" aria-hidden="true">Show <select id="view" tabindex="-1">' in TEMPLATE


def test_more_filters_is_placed_again_when_the_window_changes_size() -> None:
    # MC-001, round 2: narrowed with the menu open, it is moved back inside the window.
    found = _node(_page_script([AWAY]), "console.log(JSON.stringify((T_.win.resize||[]).length));")
    assert found >= 1 and 'addEventListener("resize",placeMore)' in TEMPLATE


def test_more_filters_is_placed_again_when_its_label_changes() -> None:
    # MC-001, round 3: "More filters (1)" can move the button to another row of the bar,
    # and the open menu with it, so the menu is placed again; an unchanged label does not.
    found = _node(
        _page_script([AWAY]),
        "let n=0;placeMore=()=>{n++;};const out=[];T_.set('ws','either');out.push(n);"
        "T_.set('dk',true);out.push(n);T_.set('y0',2019);out.push(n);console.log(JSON.stringify(out));",
    )
    assert found == [1, 2, 2]


def test_the_repeated_patterns_open_to_the_whole_list_and_back() -> None:
    # Redesign: six patterns, each a button with its count and a bar as long as its share
    # of the largest; "and N more" opens the list, "Show fewer" closes it.
    rows = [_crash(cs=[], pk=f"pattern {i:02d}") for i in range(8) for _ in range(2 + (i == 0) * 2)]
    found = _node(
        _page_script(rows),
        "const f=()=>T_.focused&&(T_.focused.dataset.f||T_.focused.id);"
        "const out=[T_.panel()];T_.ids.morepats.onclick();out.push(T_.panel(),f());"
        "T_.ids.morepats.onclick();out.push(T_.panel(),f(),T_.ids.panel.innerHTML);console.log(JSON.stringify(out));",
    )
    few, every, opened, again, closed, markup = found
    # Opened, the focus goes to the first new row, so Tab goes on through the new rows
    # (MPNL-001); closed, it stays on the button.
    assert opened == "k:pattern 04" and closed == "morepats"
    assert "Pattern 03" in few and "Pattern 04" not in few and "and 4 more" in few
    assert "Pattern 07" in every and "Show fewer" in every and "and 4 more" not in every
    assert again == few
    assert 'style="width:100%"' in markup and 'style="width:50%"' in markup  # 4 crashes, then 2


def test_the_bars_are_in_proportion_and_a_lone_movement_is_listed() -> None:
    # MPNL-003: no floor on a bar's length, 2 against 100 is 2%.  MPNL-002: with no other
    # party, a movement seen once is listed too, not only counted.
    rows = [_crash(cs=[], pk="pattern a") for _ in range(100)] + [_crash(cs=[], pk="pattern b")] * 2
    markup = _node(_page_script(rows), "console.log(JSON.stringify(T_.ids.panel.innerHTML));")
    assert 'style="width:100%"' in markup and 'style="width:2%"' in markup
    solo = _crash(cs=[], pk="cyclist fell; no other party")
    panel = _node(_page_script([solo]), "console.log(JSON.stringify(T_.panel()));")
    assert (
        "No other party recorded: 1" in panel
        and "cyclist fell" in panel
        and "one crash each" not in panel
    )


def test_the_police_reporting_warning_is_at_the_top_of_the_panel_in_every_view() -> None:
    # Redesign: the warning moved from a band above the map to the top of the side panel,
    # its first sentence in bold and the rest behind "Read more"; on paper all of it.
    notes = ["Police reporting appears to have changed by late 2025. Far fewer reports since."]
    found = _node(
        LAYERS,
        _page_script([AWAY], ranked=RANKED, unusual=UNUSUAL, warnings=notes),
        "const out=[T_.ids.panel.innerHTML];T_.ids.warnmore.onclick();out.push(T_.ids.panel.innerHTML);"
        "T_.set('view','risk');out.push(T_.ids.panel.innerHTML);"
        "inPrint=true;T_.set('view','crashes');out.push(T_.ids.panel.innerHTML);console.log(JSON.stringify(out));",
    )
    short, full, risky, paper = found
    head = '<div class="callout" role="note"><p><b>⚠ Police reporting appears to have changed by late 2025.</b>'
    assert all(page.startswith(head) for page in found)
    assert "Far fewer" not in short and ">Read more</button>" in short
    assert "Far fewer reports since." in full and ">Show less</button>" in full
    assert "Far fewer reports since." in risky  # still open in the risky view
    assert (
        "Far fewer reports since." in paper
        and "Read more" not in paper
        and "Show less" not in paper
    )


def test_the_corner_tables_show_ten_rows_then_all_of_them() -> None:
    # Redesign: Rank · Corner · Recorded · Expected, the top ten and "Show all 12", which
    # gives the focus to the eleventh row; the unusual corners likewise. On paper, every row.
    ranked = [
        {
            "r": i,
            "c": i,
            "n": f"K{i} / L",
            "lat": 34.05 + i / 1000,
            "lon": -118.05,
            "o": 13 - i,
            "e": None if i == 12 else round(3 - i / 4, 1),
            "w": "why",
        }
        for i in range(1, 13)
    ]
    corners = {
        "y": "2019–2024",
        "c": [
            ODD
            | {
                "c": i,
                "n": f"U{i} / V",
                "lat": 34.05 + i / 1000,
                "x": 2 - i / 10,
                "v": i < 3,
                "o": 14 - i,
                "t": 0.03 if i == 11 else 0.5,
            }
            for i in range(1, 12)
        ],
    }
    found = _node(
        LAYERS,
        _page_script([AWAY], ranked=ranked, unusual=corners),
        "const f=()=>T_.focused&&(T_.focused.dataset.f||T_.focused.id),out=[];"
        "T_.set('view','risk');out.push(T_.panel());T_.ids.allrk.onclick();out.push(T_.panel(),f());"
        "T_.ids.allrk.onclick();out.push(T_.panel(),f());"
        "T_.set('view','unusual');out.push(T_.panel(),T_.ids.panel.innerHTML);T_.ids.allun.onclick();out.push(f());"
        "inPrint=true;T_.set('view','risk');out.push(T_.panel());console.log(JSON.stringify(out));",
    )
    few, every, opened, again, closed, unusual, markup, unopened, paper = found
    assert "Rank Intersection Recorded Expected" in few
    assert (
        "K10 / L 3 0.5" in few
        and "K11 / L" not in few
        and "Show all 12 on the map and in the list" in few
    )
    assert "K12 / L 1 –" in every and "Show only the top 10" in every  # no estimate: a dash
    assert opened == "rk:11" and closed == "allrk" and again == few
    assert "No. Intersection Recorded Similar intersection" in unusual and "U11 / V" not in unusual
    assert "top 10 of 11 intersections" in unusual and unopened == "un:11"
    # The badge is the circle's colour: dark purple with a white number, light with ink.
    assert '<span class="badge" style="background:#54278f;color:#fff">1</span>' in markup
    assert '<span class="badge" style="background:#bcb4dd;color:var(--ink)">3</span>' in markup
    assert (
        "K10 / L" in paper
        and "and 2 more, on the map." in paper
        and "Show all" not in paper
        and "Show only" not in paper
    )
    # What the list is and how it was made is folded under it; the line over it stays.
    assert "Where our crash model expects the most bike crashes" in few
    assert "How this list is made" in few and "Tested on later years" not in few
    assert few.index("K10 / L") < few.index("How this list is made")


def test_the_corner_tables_fit_a_phone_and_agree_with_the_pop_ups() -> None:
    # MTBL-001: the rank in the wider area goes under the city's rank, not in a column of
    # its own, and the tables scroll inside the panel at worst.  MTBL-002: 0.0499 is
    # "under 0.1", as the pop-up says.  MTBL-003: past the 50 numbered on the map the
    # button says the list stops there.
    ranked = [RANKED[0] | {"r": 11}]
    corners = {
        "y": "2019–2024",
        "c": [
            ODD
            | {
                "c": i,
                "n": f"U{i}",
                "lat": 34.05 + i / 1000,
                "x": 3 - i / 100,
                "o": 2,
                "t": 0.0499 if i == 1 else 0.5,
            }
            for i in range(1, 52)
        ],
    }
    found = _node(
        LAYERS,
        _page_script([AWAY], ranked=ranked, unusual=corners),
        "const out=[];T_.set('view','risk');out.push(T_.ids.panel.innerHTML);"
        "T_.set('view','unusual');out.push(T_.panel());console.log(JSON.stringify(out));",
    )
    risk, unusual = found
    assert '<div class="tw"><table>' in risk and "Rank in area" not in risk
    assert '<td class="n">1<span class="sub">#11 in the wider area</span></td>' in risk
    assert "U1 2 under 0.1" in unusual
    assert "Show all 51 on the map and the top 50 in the list" in unusual


def test_roads_are_lighter_at_collision_diagram_zoom() -> None:
    # Redesign section 12: at intersection zoom (level 2) local streets and arterials are
    # paler, so the diagrams and street names read on top of a wide road.
    assert 'const SW_NEAR={S:"#e1e5e7",L:"#e1e5e7",T:"#cdd3d7",M:"#cdd3d7"};' in TEMPLATE
    assert "color:level()===2&&SW_NEAR[k]||SW[k][1]" in TEMPLATE


def test_diagram_arrows_are_wider_with_a_white_casing() -> None:
    # About 1.5px wider than before (3 and 2.4), with 2.5px of white on each side; the
    # injury dot at the arrowhead carries the same casing.
    assert 'w=p.k==="bicycle"?4.5:3.9' in TEMPLATE
    assert 'stroke="#fff" stroke-width="${w+5}"' in TEMPLATE
    assert (
        'dot=`<circle r="4.2" fill="${sevc(r.sv)}" stroke="#fff" stroke-width="2.5"/>`' in TEMPLATE
    )


def test_the_diagram_key_is_compact_with_the_glyphs_behind_a_button() -> None:
    # Who was moving and the worst injury in rows, the marks' pictures, and the movement glyphs
    # and long explanation behind "How to read a diagram", which are printed.
    for text in (
        "<b>Who was moving</b>",
        "Worst injury, at the arrowhead",
        '"<b>Marks on a diagram</b>"+`<div class="marks">',
        'id="howto" aria-expanded="false" aria-controls="howtobox">How to read a diagram</button>',
        '<div class="howto" id="howtobox" hidden>',
        ".legend.near .kb{max-width:330px;",
        # On paper (body.printing, so the side column can be measured before printing).
        "body.printing #pkey .howto{display:block!important}body.printing #pkey .lk{display:none}",
        # There the long list has every mark, so the short one is not printed too.
        "body.printing #pkey .marks:has(~.howto){display:none}",
    ):
        assert text in TEMPLATE, text
    howto = TEMPLATE.index('id="howtobox"')
    assert TEMPLATE.index("going straight</div>") > howto
    assert TEMPLATE.index("Each road user is drawn keeping right") > howto


def test_the_printed_key_drops_the_diagram_keys_ids() -> None:
    # The printed key is a copy of the key's body: without the button's ids, which
    # would otherwise appear twice on the page.
    assert '.innerHTML.replace(/ id="howto(box)?"/g,"")' in TEMPLATE


def test_fallback_diagram_arrows_match_the_planned_ones() -> None:
    # MZ-01: a party drawn from its direction alone (paths that do not meet, or another
    # party's direction missing) has the same widths and white casing as arrow().
    start = TEMPLATE.index("function glyph(p,i,n)")
    body = TEMPLATE[start : TEMPLATE.index("\n}\n", start)]
    assert 'w=p.k==="bicycle"?4.5:3.9' in body
    assert body.count('stroke="#fff" stroke-width="${w+5}"') == 2
    assert "w+2.5" not in TEMPLATE


def test_only_the_diagram_key_is_widened() -> None:
    # MZ-02: the wide key class follows the current view and zoom before any branch
    # returns, so a model key opened from diagram zoom keeps its usual width.
    body = TEMPLATE[TEMPLATE.index("function legendBody()") :]
    toggle = body.index('box.classList.toggle("near",lv===2);')
    assert toggle < body.index('if(lv==="risk")') < body.index('if(lv==="unusual")')
    assert 'classList.add("near")' not in TEMPLATE
    assert 'classList.remove("near")' not in TEMPLATE


def test_openstreetmap_tiles_are_lighter_and_carry_their_own_street_names() -> None:
    # Redesign section 13: the tiles are pale grey, so the markers stand out; the veil
    # outside the city line is stronger over them, and our street names are left off
    # (the tiles have their own).
    assert ".leaflet-tile-pane{filter:grayscale(1) brightness(1.1) contrast(.7)}" in TEMPLATE
    # Raised a step from the redesign's 55% and 40% when the owner asked for the city line
    # to read more clearly beside the marked corners.
    assert "fillOpacity:map.hasLayer(osm)?.6:.5" in TEMPLATE
    assert "labs.clearLayers();if(!map.hasLayer(builtin))return;" in TEMPLATE


def test_the_two_years_wrap_as_one() -> None:
    # "Years 2014" and "to 2025" were split across the toolbar's rows at 1100 px.
    assert (
        '<span class="f" id="yf"><label>Years <input type="number" id="y0" aria-label="From year"></label>'
        '<label>to <input type="number" id="y1" aria-label="To year"></label>' in TEMPLATE
    )


def test_an_intersection_circle_has_a_ring_when_a_young_cyclist_was_in_its_crashes() -> None:
    # Redesign 8.2: zoomed out, an intersection's crashes are one circle, and the outline
    # that marks a cyclist 18 or under on a dot was lost. A ring in the child colour just
    # outside the circle says so, and in the neighborhood view, whose dots are intersections too.
    rows = [_crash(si=7, child=True, adult=False), _crash(si=7), _crash(34.03, -118.07, si=None)]
    found = _node(
        _page_script(rows, sites=[CORNER]),
        "const rings=()=>T_.groups.flatMap(g=>g._items).filter(x=>x.kind==='circle'&&x.o.color==='--child'&&x.o.fill===false)"
        ".map(x=>({at:x.at,r:x.o.radius,click:x.o.interactive}));const out={};"
        "T_.view(14);out.city=rings();out.key=T_.key();T_.view(16);out.near=rings();T_.view(13);out.far=rings();"
        "console.log(JSON.stringify(out));",
    )
    assert len(found["city"]) == 1
    ring = found["city"][0]
    assert ring["at"] == [34.05, -118.05] and ring["click"] is False
    (near,) = found["near"]
    assert near["at"] == ring["at"] and near["r"] == ring["r"] and near["click"] is False
    # Below zoom 14 it is thinner, so closer to the dot.
    assert ring["r"] - found["far"][0]["r"] == pytest.approx(1)
    # #311: the ring means at least one qualifying crash, said so.
    assert "ring: at least one of its crashes involved a cyclist 18 or under" in found["key"]
    assert "outlined dot: cyclist 18 or under (a crash away from an intersection)" in found["key"]


def test_an_intersection_with_no_young_cyclist_has_no_ring() -> None:
    found = _node(
        _page_script([_crash(si=7), _crash(si=7)], sites=[CORNER]),
        "T_.view(14);console.log(JSON.stringify(T_.groups.flatMap(g=>g._items)"
        ".filter(x=>x.o.color==='--child').length));",
    )
    assert found == 0


SIZED = [
    *[_crash(34.0504, -118.0503, si=7, sv=sv) for sv in ("4", "2", "3")],
    _crash(34.0602, -118.0601, si=8, sv="4"),
    _crash(34.0702, -118.0701, si=9, sv="4"),
    _crash(34.0702, -118.0701, si=9, sv="0"),
    AWAY,
]
SIZED_SITES = [
    CORNER,
    {"i": 8, "lat": 34.06, "lon": -118.06, "n": "C / D", "w": []},
    {"i": 9, "lat": 34.07, "lon": -118.07, "n": "E / F", "w": []},
]


def test_the_neighborhood_view_draws_one_sized_dot_for_each_intersection() -> None:
    # A corner's crashes are one dot at the corner, filled with the worst injury's colour as
    # zoomed out, with the count on it. A mid-block crash keeps its dot.
    found = _node(
        _page_script(SIZED, sites=SIZED_SITES),
        "const out={};for(const z of [14,15,16,17]){T_.view(z);const all=layer.getLayers();out[z]={"
        "dots:all.filter(m=>m.of&&m.kind==='circle').map(m=>[m.at,m.o.radius,m.o.fillColor,m.o.fillOpacity]),"
        "counts:all.filter(m=>(m.o.icon||{}).className&&m.o.icon.className.startsWith('ct'))"
        ".map(m=>[m.at,m.o.icon.html,m.o.icon.className]),"
        "diagrams:all.filter(m=>m.of&&m.kind==='marker').map(m=>(m.rs||[m.of]).length)};}"
        "out.radius=[1,2,3].map(radius);console.log(JSON.stringify(out));",
    )
    # A few crashes: the dots are full size at both zooms (see the tests of a crowded map).
    one, two, three = found["radius"]
    for zoom in ("15", "16"):
        near = found[zoom]
        assert near["dots"] == [  # the biggest first, the mid-block crash last
            [[34.05, -118.05], pytest.approx(three), "--sev2", 0.85],
            [[34.07, -118.07], pytest.approx(two), "--sev4", 0.85],
            [[34.06, -118.06], pytest.approx(one), "--sev4", 0.85],
            [[34.03, -118.07], 4.5, "--sev4", 0.95],
        ]
        # White on a dark colour, dark on a light one; no number on a single crash.
        assert near["counts"] == [[[34.05, -118.05], "3", "ct w"], [[34.07, -118.07], "2", "ct"]]
        assert near["diagrams"] == []
    # The city view keeps its circles, without counts; closer in there are only diagrams.
    # Crashes at one intersection whose reports give the same movements are one drawing
    # with their count (this used to be a mark for each of the seven, fanned out).
    assert sorted(d[1] for d in found["14"]["dots"]) == [
        4.5,
        *(pytest.approx(r) for r in found["radius"]),
    ]
    assert found["14"]["counts"] == found["17"]["counts"] == found["17"]["dots"] == []
    assert sorted(found["17"]["diagrams"]) == [1, 1, 2, 3] and len(SIZED) == 7


def _grid(
    side: int, each: int, gap: float = 0.001
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """A square of ``side`` by ``side`` corners, ``gap`` degrees apart, with ``each`` crashes at one."""
    sites = [
        {
            "i": i,
            "lat": 34.05 + gap * (i // side),
            "lon": -118.05 + gap * (i % side),
            "n": f"C{i}",
            "w": [],
        }
        for i in range(side * side)
    ]
    return [_crash(si=s["i"]) for s in sites for _ in range(each)], sites


def _shares(rows: list[dict[str, Any]], sites: list[dict[str, Any]], then: str = "") -> list[float]:
    return _node(
        _page_script(rows, sites=sites),
        "const out=()=>[12,13,14,15,16].map(z=>dotK(z));"
        + then
        + "console.log(JSON.stringify(out()));",
    )


def test_dots_are_smaller_where_a_city_s_crashes_are_crowded() -> None:
    # The denser the map, the smaller its dots, down to a least size at each zoom; a map with
    # few crashes has them full size.
    least = [0.3, 0.39, 0.53, 0.71, 0.97]
    dense, middling, sparse = (
        _shares(*_grid(20, 9, 0.0005)),
        _shares(*_grid(9, 2, 0.002)),
        _shares(*_grid(3, 1, 0.02)),
    )
    assert dense == least
    assert all(d <= m <= s for d, m, s in zip(dense, middling, sparse, strict=True))
    assert dense[1] < middling[1] < sparse[1] and sparse[2:] == [1, 1, 1]


def test_the_dots_share_is_the_crowding_rule() -> None:
    # One 1 km square with four corners of 100 crashes (34 px at full size): their dots' area is
    # held to 0.35 of the square up to zoom 14.5 and to 0.17 above.
    rows, sites = _grid(2, 100, 0.0001)
    area = 4 * math.pi * 34**2
    pixels = 256 * 2**12 / (360 * 111.32 * math.cos(math.radians(34.05)))
    found = _node(
        _page_script(rows, sites=sites),
        "console.log(JSON.stringify([CROWD,...[14,14.5,14.75].map(z=>dotK(z))]));",
    )
    assert found[0] == pytest.approx(area)
    for zoom, k in zip((14, 14.5, 14.75), found[1:], strict=True):
        share = 0.35 if zoom <= 14.5 else 0.17
        assert k == pytest.approx(
            min(1, math.sqrt(share / area) * pixels * 2 ** (zoom - 12)), rel=1e-3
        )
    assert max(found[1:]) < 1  # neither limit holds here


def test_the_dots_size_keeps_through_filters_and_moves() -> None:
    rows, sites = _grid(9, 3)
    rows += [_crash(si=0, y=2016)]
    still = _shares(rows, sites)
    moved = _shares(
        rows,
        sites,
        "T_.ids.y0.value='2019';draw();T_.map.setView([34.2,-118.3],14);T_.map.getSize=()=>({x:390,y:700});draw();",
    )
    assert moved == still


def test_a_crowded_map_counts_only_the_dots_its_numbers_fit_in() -> None:
    # A dot has its count where it is 8 px or more; the key says from how many crashes that is.
    rows, sites = _grid(20, 9, 0.0005)
    rows = (
        [r for r in rows if r["si"] > 1]
        + [_crash(si=0) for _ in range(5)]
        + [_crash(si=1) for _ in range(6)]
    )
    found = _node(
        _page_script(rows, sites=sites),
        "const out=[];for(const z of [14,14.25,15,16]){T_.view(z);const got=layer.getLayers()"
        ".filter(m=>(m.o.icon||{}).className&&m.o.icon.className.startsWith('ct')).map(m=>+m.o.icon.html);"
        "out.push([[...new Set(got)].sort(),z>14?COUNTS():0,T_.key()]);}console.log(JSON.stringify(out));",
    )
    city, far, near, close = found
    assert (
        city[0] == [] and "A small dot may also be one crash away from an intersection." in city[2]
    )
    assert [far[0], far[1]] == [[], 14]  # 0.53 of full size
    assert [near[0], near[1]] == [[6, 9], 6]  # 0.71
    assert [close[0], close[1]] == [[5, 6, 9], 3]  # 0.97
    said = re.sub(r" ([;.])", r"\1", near[2])
    assert "Dots are intersections, sized by their crashes; the smallest are crashes away" in said
    assert "Those with 6 or more crashes show the count; click a dot for the others." in said
    assert "Those with 3 or more crashes" in close[2]


def test_the_key_s_sample_dots_are_the_size_drawn_at_each_zoom() -> None:
    # The level is the same at 12 and 14, and at 15 and 16, so the key is drawn again on the zoom.
    rows, sites = _grid(20, 9, 0.0005)
    found = _node(
        _page_script(rows, sites=sites),
        "const out=[];for(const z of [12,14,14.5,15,16,15,12]){T_.view(z);const h=lg.getContainer().querySelector('.kb').innerHTML;"
        "out.push([[1,10].every(n=>h.includes('r=\"'+dotR(n).toFixed(1)+'\"')),dotR(1)/7,h.includes('>10</text>')]);}"
        "console.log(JSON.stringify(out));",
    )
    assert all(f[0] for f in found)
    assert [f[1] for f in found] == pytest.approx([0.3, 0.53, 0.53, 0.71, 0.97, 0.71, 0.3])
    assert [f[2] for f in found] == [False, False, False, True, True, True, False]


def test_the_city_key_does_not_tell_small_dots_apart() -> None:
    # DBC-01: at the least size a corner of one crash and a crash away from one round to the same
    # 2 px, so the key may not say that the smallest dots are the second kind.
    rows, sites = _grid(20, 9, 0.0005)
    rows = [r for r in rows if r["si"]] + [_crash(si=0), AWAY]
    found = _node(
        _page_script(rows, sites=sites),
        "T_.view(12);console.log(JSON.stringify([Math.round(dotR(1)),Math.round(midR({})),T_.key()]));",
    )
    assert found[:2] == [2, 2]
    assert "A small dot may also be one crash away from an intersection." in found[2]
    assert "mallest" not in found[2]


def test_a_touch_beside_a_small_dot_opens_the_nearest() -> None:
    # Within 8 px of its middle, by touch only, and never in the diagrams, which are large.
    found = _node(
        _page_script(SIZED, sites=SIZED_SITES),
        "const out=[],tap=(dx,type)=>{T_.map._popup=null;let got=null;for(const m of layer.getLayers())if(m.of)m.openPopup=()=>{got=m.of.n;};"
        "const p=T_.map.latLngToContainerPoint([34.07,-118.07]);"
        "T_.map._on.click.forEach(f=>f({containerPoint:{x:p.x+dx,y:p.y},originalEvent:{pointerType:type}}));out.push(got);};"
        "T_.view(13);tap(7,'touch');tap(9,'touch');tap(7,'mouse');T_.view(18);tap(0,'touch');console.log(JSON.stringify(out));",
    )
    assert found == ["E / F", None, None, None]


def test_a_dimmed_dot_s_count_is_dark() -> None:
    # White on a faint fill cannot be read.
    found = _node(
        _page_script([*SIZED[:3], {**AWAY, "pk": "other"}], sites=SIZED_SITES),
        "T_.view(16);hi='other';draw();const all=layer.getLayers();"
        "console.log(JSON.stringify([all.find(m=>m.of===SITE[7]).o.fillOpacity,"
        "all.find(m=>m.o.icon).o.icon.className]));",
    )
    assert found == [0.2, "ct"]


def test_the_model_views_recorded_crashes_keep_their_size_whatever_the_zoom() -> None:
    # They are made once, at the zoom at which they are first shown.
    def dots(zoom: int) -> Any:
        return _node(
            _page_script(SIZED, sites=SIZED_SITES),
            f"T_.view({zoom});makeOv();console.log(JSON.stringify(ovCrash.getLayers().map(m=>m.o.radius)));",
        )

    assert dots(14) == dots(15) and dots(14)


def test_a_shared_crash_at_a_corner_opens_in_the_neighborhood_view() -> None:
    # The crash is in its corner's dot, with no mark of its own: its pop-up opens at the
    # corner, at the zoom of the address, which goes on naming it. Closer in, it moves to
    # the crash's diagram, and back at the neighborhood view it is at the corner again.
    rows = [_crash(34.0504, -118.0503, si=7, k="one"), _crash(si=7, k="two"), AWAY]
    found = _node(
        "location.search='?crash=one';location.hash='#34.05,-118.05,15';",
        _page_script(rows, sites=[CORNER]),
        "const is=()=>{const p=T_.map._popup;return {zoom:T_.map.getZoom(),open:!!p&&p.open,at:p.at,"
        "said:T_.text(String(p.said)),named:(T_.url||'').includes('crash=one')};},out=[is()];"
        "T_.view(18);const q=drawnAt(DATA[0]);out.push(is());T_.view(15);out.push(is());"
        "console.log(JSON.stringify({out,q:[q.lat,q.lng===undefined?q.lon:q.lng]}));",
    )
    first, near, back = found["out"]
    for state in (first, near, back):
        assert state["open"] and state["named"] and state["said"].startswith("Main Street Mar 2022")
    assert [s["zoom"] for s in found["out"]] == [15, 18, 15]
    assert first["at"] == back["at"] == [34.05, -118.05]
    assert near["at"] == pytest.approx(found["q"])


def test_a_crash_s_pop_up_reaches_its_diagram_when_the_map_changes_size_too() -> None:
    # On a phone the header grows or shrinks with the zoom, and the map with it: a pop-up
    # laid out again for the new size was left at the corner instead of the diagram.
    found = _node(
        "location.search='?crash=one';location.hash='#34.05,-118.05,15';",
        _page_script([_crash(34.0504, -118.0503, si=7, k="one"), AWAY], sites=[CORNER]),
        "let told=0;T_.map.invalidateSize=function(){if(!told++)this.fire('resize');};"
        "T_.view(18);const p=T_.map._popup,q=drawnAt(DATA[0]);"
        "console.log(JSON.stringify([told>0,p.open,p.at,[q.lat,q.lon]]));",
    )
    assert found[0] and found[1]
    assert found[2] == pytest.approx(found[3]) and found[2] != [34.05, -118.05]


def test_a_shared_crash_s_pop_up_follows_its_diagram_when_a_filter_moves_it() -> None:
    # Two drawings that would lie on one another are set side by side; without the other
    # (a rear end here, so not drawn as one with it), a diagram is at its own crash point.
    rows = [_crash(si=7, k="one", y=2021, coll="rear end"), _crash(si=7, k="two")]
    found = _node(
        "location.search='?crash=two';location.hash='#34.05,-118.05,15';",
        _page_script(rows, sites=[CORNER]),
        "const at2=()=>{const q=drawnAt(DATA[1]);return [q.lat,q.lon];};T_.view(18);"
        "const was=at2(),p=T_.map._popup;T_.set('y0','2022');"
        "console.log(JSON.stringify({was,now:at2(),open:p.open,at:p.at}));",
    )
    assert found["open"] and found["now"] != pytest.approx(found["was"], abs=1e-6)
    assert found["at"] == pytest.approx(found["now"])


def test_a_diagram_s_pop_up_stays_open_at_its_corner_s_dot() -> None:
    found = _node(
        _page_script([_crash(34.0504, -118.0503, si=7), AWAY], sites=[CORNER]),
        "T_.view(18);layer.getLayers().find(m=>m.of===DATA[0]).openPopup();T_.view(15);"
        "const p=T_.map._popup;console.log(JSON.stringify([p.open,p.at,T_.text(p.said)]));",
    )
    assert found[0] and found[1] == [34.05, -118.05] and found[2].startswith("Main Street")


def test_marks_go_round_a_corner_s_sized_dot() -> None:
    # A stand-out corner's rings and a still-watched corner's ring clear the dot of a corner
    # of many crashes at both neighborhood zooms (the level is the same, the dots are not), and sit close
    # round a small one.
    many = [_crash(si=7) for _ in range(40)]
    changed = [
        {
            "lat": s["lat"],
            "lon": s["lon"],
            "n": s["n"],
            "s": "watching",
            "m": "2025-08",
            "t": "New.",
        }
        for s in SIZED_SITES[:2]
    ]
    stands = {"c": 1, "n": "E / F", "lat": 34.07, "lon": -118.07, "w": "why", "x": 1.2, "v": True}
    found = _node(
        _page_script(
            [*many, *SIZED[3:]],
            sites=SIZED_SITES,
            unusual={"y": "2019–2024", "c": [stands]},
            changed=changed,
        ),
        "const out={};for(const z of [15,16]){T_.view(z);const drawn=layer.getLayers().filter(m=>m.of&&SITE[m.of.i]===m.of);"
        "for(const m of mkLayer.getLayers().filter(m=>m.kind==='circle'&&m.o.interactive===false)){"
        "const d=drawn.find(d=>at(...d.at)===at(...m.at));(out[SITE[d.of.i].n]=out[SITE[d.of.i].n]||[]).push(m.o.radius-d.o.radius);}}"
        "const inModel=(byId('view').value='unusual',chRingR(1,false,CHW[0]));"
        "console.log(JSON.stringify({out,inModel}));",
    )
    for gaps in found["out"].values():
        assert min(gaps) == pytest.approx(5)
        assert gaps[: len(gaps) // 2] == pytest.approx(gaps[len(gaps) // 2 :])
    assert set(found["out"]) == {"A / B", "C / D", "E / F"}
    assert found["inModel"] == 13  # small dots under a model's circles, as before


def _diagram_panel(rows: list[dict[str, Any]], then: str = "") -> dict[str, Any]:
    """The side panel at collision-diagram zoom (18), and after ``then``."""
    return _node(
        _page_script(rows, sites=[CORNER]),
        ROW,
        "const out={};T_.view(18);out.near=T_.ids.panel.innerHTML;"
        + then
        + "out.after=T_.ids.panel.innerHTML;console.log(JSON.stringify(out));",
    )


def test_at_diagram_zoom_the_crashes_come_first_then_collapsed_sections() -> None:
    # Redesign section 12: the in-view count; the crashes in view as rows (injury dot,
    # date and injury, the pattern below), each opening its crash; then "Repeated
    # patterns", "Streets in view" and "Diagram check", collapsed, in that order.
    rows = [
        _crash(si=7, y=2019, ym="Dec 2019", h=11),
        _crash(si=7, y=2022, ym="Mar 2022", h=17, sv="2", lt="C"),
        _crash(si=7, y=2022, ym="Mar 2022", h=8),
        _crash(si=7, y=2021, ym="Sep 2021", h=9, pk="other"),
    ]
    panel = _diagram_panel(rows)["near"]
    order = [
        panel.index("<h2>In view</h2>"),
        panel.index("<h2>Crashes in view</h2>"),
        panel.index('<details class="sec" data-sec="secpat">'),
        panel.index('<details class="sec" data-sec="secst">'),
    ]
    assert order == sorted(order)
    assert "<table><tr><th>When</th>" not in panel  # the crash table is one zoom out
    assert '<summary data-f="sec:secpat"><h2>Repeated patterns (1)</h2></summary>' in panel
    assert "<details" in panel and " open>" not in panel  # all collapsed
    # Newest first: 5 pm before 8 am on the same month.
    first = panel.index('<li class="crow"')
    assert panel.index("Mar 2022, 5 pm</b>", first) < panel.index("Mar 2022, 8 am</b>", first)
    assert panel.index("Mar 2022, 8 am</b>", first) < panel.index("Sep 2021, 9 am</b>", first)
    assert panel.index("Sep 2021, 9 am</b>", first) < panel.index("Dec 2019, 11 am</b>", first)
    assert (
        '<li class="crow" data-cr="1"><button type="button" class="rb go" data-f="cr:1">'
        '<span class="l1"><span class="sevdot"'
    ) in panel
    assert "<b>Mar 2022, 5 pm</b> · Serious injury · after dark</span>" in panel
    assert (
        f'<span class="l2">{html.escape(plain(HOOK)[0].upper() + plain(HOOK)[1:])}</span>' in panel
    )


def test_at_diagram_zoom_five_crashes_show_then_the_rest_on_request() -> None:
    rows = [_crash(si=7, y=2010 + i, ym=f"Mar {2010 + i}") for i in range(8)]
    found = _diagram_panel(rows, "T_.ids.morecr.onclick();")
    assert found["near"].count('<li class="crow"') == 5
    assert 'id="morecr" data-f="morecr" aria-expanded="false">and 3 more</button>' in found["near"]
    assert found["after"].count('<li class="crow"') == 8
    assert 'aria-expanded="true">Show fewer</button>' in found["after"]


def test_a_section_opened_at_diagram_zoom_stays_open_when_the_panel_is_redrawn() -> None:
    found = _diagram_panel(
        [*AT_CORNER, _crash(si=7)],
        "const d=T_.ids.panel.querySelectorAll('details.sec')[0];d.open=true;d.ontoggle();"
        "T_.view(18);",
    )
    assert '<details class="sec" data-sec="secpat" open>' in found["after"]


def test_an_hour_not_stated_sorts_within_its_own_month() -> None:
    # MPZ-01: a crash in January with no hour sorted as the last hour of December.
    rows = [
        _crash(si=7, y=2024, ym="Dec 2024", h=23),
        _crash(si=7, y=2025, ym="Jan 2025", h=None),
    ]
    panel = _diagram_panel(rows)["near"]
    assert panel.index("<b>Jan 2025, hour not stated</b>") < panel.index("<b>Dec 2024, 11 pm</b>")


def test_a_section_opened_for_paper_is_not_kept_open_after_printing() -> None:
    # MPZ-02: on paper every section is drawn open; the browser fires their toggle
    # events after printing, which recorded them as opened by the reader.
    found = _diagram_panel(
        [*AT_CORNER, _crash(si=7)],
        "inPrint=true;T_.view(18);out.paper=T_.ids.panel.innerHTML;"
        "const ds=T_.ids.panel.querySelectorAll('details.sec');inPrint=false;"
        "for(const d of ds){d.dataset.print='1';d.ontoggle();}T_.view(18);",
    )
    assert '<details class="sec" data-sec="secpat" data-print="1" open>' in found["paper"]
    assert " open>" not in found["after"]


def test_on_a_phone_the_view_buttons_say_one_word_and_share_a_row() -> None:
    # Redesign section 14: below 480 px the three view buttons say "Crashes", "Risky"
    # and "Unusual" (only the shown words name the button), and with Filters and Print
    # they fit one row down to 320 px.
    for full, short in (
        ("Recorded crashes", "Crashes"),
        ("Risky intersections", "Risky"),
    ):
        assert f'<span class="lg">{full}</span><span class="sh">{short}</span></button>' in TEMPLATE
    assert ">Stand-out</button>" in TEMPLATE  # short enough to be the same on both
    assert "#seg .sh{display:none}" in TEMPLATE
    phone = TEMPLATE[TEMPLATE.index("@media screen and (max-width:480px){") :]
    assert phone.index("#seg .lg{display:none}#seg .sh{display:inline}") < phone.index("}}")
    assert "@media screen and (max-width:380px){" in TEMPLATE
    # MPH-01: a filter set made "Filters (1 set)" wide enough to push Print off the
    # row. On a phone the button says "Filters (1)", and Print moves to the end of the
    # Filters panel (MPH-02): shown, and reachable, whenever the panel is open.
    # The model views have only the years behind the button (yo), and there Print stays in the row.
    assert ':"Filters"+(set?` (${set}<span class="fx"> set</span>)`:"");' in TEMPLATE
    assert (
        "#ftog .fx{display:none}#print{order:1}"
        "#filters:not(.open):not([hidden]):not(.yo)~#print{display:none}\n" in phone
    )
    # #224: in the model views Print sat alone on a row under the search field. It
    # comes after Copy link, before the count line, and the field gives up room for
    # both; on the narrowest phones the field has a row and the two buttons the next.
    assert (
        "#filters[hidden]~#find{flex-basis:13em}"
        "#filters[hidden]~#count,#filters[hidden]~#here,#filters[hidden]~#fon{order:2}" in phone
    )
    assert "#filters[hidden]~#find{flex-basis:100%}}" in TEMPLATE


# A made-up city for redesign 8.1: a square from 34.04 to 34.06 north and -118.06 to
# -118.04 east, as ``rings`` writes it ([lat, lon, ...], closed).
SQUARE = [34.04, -118.06, 34.06, -118.06, 34.06, -118.04, 34.04, -118.04, 34.04, -118.06]


def _margin_page(rows: list[dict[str, Any]], **kw: Any) -> str:
    return _page_script(rows, city_line=[SQUARE], margin_m=300, **kw)


def test_a_map_with_a_margin_opens_on_the_city() -> None:
    # Site review 3 (H2): a map with a margin opens on the city, as every city's map does,
    # so its count is the city page's; the margin is the area menu's second choice. The
    # menu opens on its first option, and nothing at load moves it to the margin.
    page = movement.page(
        [_crash(34.05, -118.05)], {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05),
        city_line=[SQUARE], margin_m=300,
    )  # fmt: skip
    assert '<select id="area"><option value="la">' in page
    assert 'if(MARGIN)$("area").value="all"' not in page
    assert "const MARGIN=300;" in page


def test_the_years_panel_counts_the_city_s_crashes_in_every_view() -> None:
    # The model views draw the crashes just beyond the line too, but their count said
    # "of 3" where the Crashes view counts 2: both count the city's, and the count says so.
    rows = [
        _crash(34.05, -118.05, la=False),
        _crash(34.07, -118.05),
        _crash(34.08, -118.05, y=2019),
    ]
    found = _node(
        _margin_page(rows),
        "T_.ids.area.options=[{value:'la',text:'Springfield'},{value:'all',text:'the wider area'}];"
        "T_.set('area','la');const out={crashes:T_.ids.fsum.textContent};"
        "for(const v of ['risk','unusual']){T_.set('view',v);out[v]=T_.ids.fsum.textContent;}"
        "T_.set('y0','2020');out.later=T_.ids.fsum.textContent;"
        "T_.set('area','all');out.wider=T_.ids.fsum.textContent;console.log(JSON.stringify(out));",
    )
    assert found["crashes"] == "2 crashes match"
    assert found["risk"] == found["unusual"] == "2 of 2 crashes in Springfield"
    assert found["later"] == "1 of 2 crashes in Springfield"
    assert found["wider"] == "2 of 3 crashes in the wider area"  # the wider area, when it is chosen


def test_the_key_stands_on_credits_that_reach_its_corner() -> None:
    # On an upright tablet the credits wrap across the map and covered the closed key.
    # The corner is lifted by their height, and the open key is shorter by the scale bar;
    # credits kept to the right, and a narrow page (whose styles do it), leave it be.
    found = _node(
        _page_script([AWAY]),
        "const k=lg.getContainer(),foot={style:{},classList:{toggle(){}},children:[k,{offsetHeight:20}]},out=[];k.parentNode=foot;"
        f"T_.ids.map.rect={_rect(0, 100, 460, 1000)};bg.getContainer().rect={_rect(300, 110, 450, 170)};"
        "for(const [width,left] of [[820,0],[1600,500],[700,0]]){innerWidth=width;"
        f"T_.credits.rect={_rect(0, 920, 460, 1000)};T_.credits.rect.left=left;T_.map.fire('resize');"
        "out.push([foot.style.bottom,k.querySelector('.kb').style.maxHeight]);}"
        "console.log(JSON.stringify(out));",
    )
    assert found == [["80px", "656px"], ["", "686px"], ["", "686px"]]
    assert "body.printing .leaflet-bottom.leaflet-left{bottom:0!important}" in TEMPLATE


def test_a_map_with_a_margin_fades_crashes_beyond_the_line() -> None:
    # With the margin chosen (the harness opens every page on "all"): a mark drawn beyond
    # the city line is at half strength with a dashed outline,
    # whatever city the report names (MA-01): here one named for a neighbour is drawn
    # inside the line, and one named for the city beyond it.
    rows = [_crash(34.05, -118.05, la=False), _crash(34.07, -118.05)]
    found = _node(
        _margin_page(rows),
        "T_.view(15,{s:34.0,w:-118.1,n:34.1,e:-118.0});"
        "console.log(JSON.stringify({area:T_.ids.area.value,"
        "dots:T_.crashes().map(x=>[x.at[0],x.o.fillOpacity,x.o.dashArray]),panel:T_.panel()}));",
    )
    assert found["area"] == "all"
    assert sorted(found["dots"]) == [[34.05, 0.95, None], [34.07, 0.5, "3 2"]]
    assert "1 beyond the city boundary, faded" in found["panel"]


def test_at_the_city_view_a_crash_at_a_corner_goes_by_its_circle() -> None:
    # At the city view a crash at an intersection is drawn as part of the corner's
    # circle: the circle is faded when the corner is beyond the line, and the panel's
    # count follows the circle, not the crash's own point (MA-04).
    show = (
        "T_.view(13,{s:34.0,w:-118.1,n:34.1,e:-118.0});"
        "console.log(JSON.stringify({c:T_.crashes().map(x=>[x.o.fillOpacity,x.o.dashArray]),"
        "p:T_.panel()}));"
    )
    inside = _node(_margin_page([_crash(34.07, -118.05, si=7)], sites=[CORNER]), show)
    assert inside["c"] == [[0.85, None]] and "beyond the city boundary" not in inside["p"]
    far = {**CORNER, "lat": 34.07}
    outside = _node(_margin_page([_crash(34.05, -118.05, si=7)], sites=[far]), show)
    assert outside["c"] == [[0.45, "3 2"]] and "1 beyond the city boundary, faded" in outside["p"]


def test_a_diagram_is_faded_by_where_it_is_drawn() -> None:
    # MA-01: at diagram zoom a crash at an intersection is drawn by its corner, so its
    # own recorded point does not decide.
    show = (
        "T_.view(17,{s:34.049,w:-118.051,n:34.051,e:-118.049});"
        "console.log(JSON.stringify(T_.crashes().map(x=>x.o.opacity)));"
    )
    assert _node(_margin_page([_crash(34.07, -118.05, si=7)], sites=[CORNER]), show) == [1]
    far = {**CORNER, "lat": 34.0605}
    found = _node(
        _margin_page([_crash(34.05, -118.05, si=7)], sites=[far]),
        "T_.view(17,{s:34.0595,w:-118.051,n:34.0615,e:-118.049});"
        "console.log(JSON.stringify(T_.crashes().map(x=>x.o.opacity)));",
    )
    # 0.75, not 0.5 (Geoff, 2026-12-08): at half strength the thin arrows washed out.
    assert found == [0.75]


@pytest.mark.parametrize(
    "lat, lon",
    [(34.04, -118.05), (34.06, -118.05), (34.05, -118.06), (34.05, -118.04), (34.06, -118.04)],
    ids=["south", "north", "west", "east", "corner"],
)
def test_a_crash_on_the_city_line_is_inside_on_every_side(lat: float, lon: float) -> None:
    # MA-05: on the line is inside, whichever side; a step of about a metre out is beyond.
    show = (
        "T_.view(15,{s:34.0,w:-118.1,n:34.1,e:-118.0});"
        "console.log(JSON.stringify(T_.crashes().map(x=>x.o.fillOpacity)));"
    )
    assert _node(_margin_page([_crash(lat, lon)]), show) == [0.95]
    out_lat = lat + (0.00001 if lat == 34.06 else -0.00001 if lat == 34.04 else 0)
    out_lon = lon + (0.00001 if lon == -118.04 else -0.00001 if lon == -118.06 else 0)
    assert _node(_margin_page([_crash(out_lat, out_lon)]), show) == [0.5]


def test_a_circle_and_the_panel_agree_on_a_corner_just_beyond_the_line() -> None:
    # MA-04: a corner a hair beyond the line, closer than a pixel at the city view, is
    # faded, and its two crashes are counted as faded, both tested at the corner itself.
    # Leaflet rounds a point to whole pixels, as the stub does not: here it does, so a
    # point read back from the screen would land on the line.
    near = {**CORNER, "lat": 34.05, "lon": -118.039999}
    found = _node(
        _margin_page(
            [_crash(34.05, -118.05, si=7), _crash(34.05, -118.05, si=7, pk="o")], sites=[near]
        ),
        "{const f=T_.map.latLngToContainerPoint.bind(T_.map),"
        "pt=(x,y)=>({x,y,add:([dx,dy])=>pt(x+(dx||0),y+(dy||0))});"
        "T_.map.latLngToContainerPoint=ll=>{const q=f(ll);return pt(Math.round(q.x),Math.round(q.y));};}"
        "T_.view(14,{s:34.0,w:-118.1,n:34.1,e:-118.0});"
        "console.log(JSON.stringify({c:T_.crashes().map(x=>[x.o.fillOpacity,x.o.dashArray]),"
        "p:T_.panel()}));",
    )
    assert found["c"] == [[0.45, "3 2"]]
    assert "2 beyond the city boundary, faded" in found["p"]


def test_with_the_city_alone_the_panel_offers_the_margins_crashes() -> None:
    rows = [_crash(34.05, -118.05), _crash(34.07, -118.05, la=False)]
    found = _node(
        _margin_page(rows),
        "T_.view(15,{s:34.0,w:-118.1,n:34.1,e:-118.0});T_.set('area','la');"
        "const out={city:T_.ids.panel.innerHTML,n:T_.crashes().length};T_.ids.widen.onclick();"
        "out.area=T_.ids.area.value;out.n2=T_.crashes().length;console.log(JSON.stringify(out));",
    )
    # The button, and the space before it, are screen-only (#228): paper keeps the count.
    assert (
        '<br>1 more within about 980 feet (300 m) of the city boundary.<span class="screen"> <button'
        in found["city"]
    )
    assert 'id="widen" data-f="widen">Show them</button>' in found["city"]
    assert found["n"] == 1 and found["area"] == "all" and found["n2"] == 2


def test_the_offer_counts_margin_crashes_where_the_wider_choice_draws_them() -> None:
    # MA-02: at the city view a crash at an intersection is drawn at the corner, so the
    # offer counts it when the corner is in view though its own point is not, and not
    # the other way round.
    view = "T_.view(13,{s:34.04,w:-118.06,n:34.06,e:-118.04});T_.set('area','la');"
    say = "console.log(JSON.stringify(T_.ids.panel.innerHTML.includes('more within about 980 feet (300 m)')));"
    corner_in = _crash(34.09, -118.09, si=7, la=False)
    assert _node(_margin_page([corner_in], sites=[CORNER]), view + say) is True
    far = {**CORNER, "lat": 34.09, "lon": -118.09}
    point_in = _crash(34.05, -118.05, si=7, la=False)
    assert _node(_margin_page([point_in], sites=[far]), view + say) is False


@pytest.mark.parametrize("first", ["margin", "city"])
def test_at_diagram_zoom_the_offer_matches_what_show_them_adds(first: str) -> None:
    # MA-02: diagrams at one corner fan out in the order the crashes come, so the offer
    # lays them out as the wider choice will, in its order. With the window's edge
    # passed across the corner in small steps, the offer says each time how many crashes
    # in the margin clicking Show them brings into view, as drawn then. (Not the change
    # in the In view count: the city's diagram can move over to make room, out of view.)
    margin, city = _crash(si=7, la=False), _crash(si=7, pk="other")
    rows = [margin, city] if first == "margin" else [city, margin]
    found = _node(
        _margin_page(rows, sites=[CORNER]),
        "{const said=[],added=[],sz=T_.map.getSize(),inWin=r=>{const q=drawnPx(r);"
        "return q.x>=0&&q.y>=0&&q.x<=sz.x&&q.y<=sz.y;};"
        "for(let k=-12;k<=12;k++){const d=k*0.00001;"
        "for(const b of [{s:34.0495,w:-118.0510,n:34.0505,e:-118.05+d},{s:34.0495,w:-118.05+d,n:34.0505,e:-118.0490}]){"
        "T_.set('area','la');T_.view(17,b);const h=T_.ids.panel.innerHTML;"
        "said.push((/<br>(\\d+) more within/.exec(h)||[0,0])[1]*1);"
        "T_.set('area','all');T_.view(17,b);added.push(DATA.filter(r=>!r.la&&inWin(r)).length);}}"
        "console.log(JSON.stringify({said,added}));}",
    )
    assert found["said"] == found["added"]
    assert 1 in found["said"] and 0 in found["said"]


def test_a_map_without_a_margin_opens_on_the_city() -> None:
    # No margin: the page leaves the area menu as the HTML has it (the city first), and
    # nothing is faded or said about the city line. (The stub's menu starts at "all"
    # whatever the HTML says, so the opening choice is read from the page itself.)
    rows = [_crash(34.05, -118.05), _crash(34.07, -118.05, la=False)]
    assert "const MARGIN=null;" in _page_script(rows, city_line=[SQUARE])
    assert "const MARGIN=300;" in _margin_page(rows)
    found = _node(
        _page_script(rows, city_line=[SQUARE]),
        "T_.view(15,{s:34.0,w:-118.1,n:34.1,e:-118.0});"
        "console.log(JSON.stringify([T_.crashes().map(x=>x.o.fillOpacity),"
        "T_.ids.panel.innerHTML.includes('city boundary')]));",
    )
    assert found == [[0.95, 0.95], False]


def test_the_key_says_the_margins_crashes_are_faded_in_the_crash_view_only() -> None:
    # MA-03: the two model views draw no faded crashes, so their keys say "City boundary".
    assert (
        'if(MARGIN&&$("area").value==="all"&&typeof lv==="number")return `<div>${sw}City boundary: '
        "crashes beyond it, within ${FEET(MARGIN)}, are faded</div>`;" in TEMPLATE
    )
    assert 'k.innerHTML=cityKey(shown()==="crashes"?level():shown());' in TEMPLATE


def test_on_a_phone_the_key_is_a_button_that_opens_a_sheet() -> None:
    # Redesign section 14: below 480 px the closed key is a "Key" button over the map's
    # bottom left, and the open key a sheet across the bottom of the screen, with a
    # close button (a 44 px target, kept to the screen rules) that hands the focus back
    # to "Key". Its corner of the map is lifted over the credits in the other corner.
    assert (
        '<summary>Key</summary><button type="button" class="kx" aria-label="Close the key">'
        "&times;</button>" in TEMPLATE
    )
    assert 'det.addEventListener("toggle",up);up();' in TEMPLATE
    assert 'd.parentNode.classList.toggle("keyup",det.open)' in TEMPLATE
    assert '{det.open=false;det.querySelector("summary").focus();}' in TEMPLATE
    style = TEMPLATE[: TEMPLATE.index("</style>")]
    sheet = style[style.index(".legend:not(.open){border-radius:20px") :]
    sheet = sheet[: sheet.index("}}") + 2]
    assert ".legend.open{position:fixed;left:0;right:0;bottom:0;" in sheet
    # MKS-01: the closed key's one-line strip (the movement colours, at diagram zoom)
    # would stretch the button; on a phone it waits in the sheet.
    assert ".legend:not(.open) .k1{display:none}" in sheet
    assert ".leaflet-bottom.keyup{z-index:1050}" in sheet
    assert style.rindex("@media screen and (max-width:480px){", 0, style.index(sheet)) > 0
    assert ".legend .kx{display:none}" in style


def test_on_a_phone_under_the_sites_bar_the_maps_title_is_for_screen_readers_only() -> None:
    # Redesign section 14: on the site, a phone's 52 px bar names the map and the city,
    # so below 480 px the map's own heading leaves the screen. It is hidden visually,
    # not with display:none, so the page keeps its h1 for screen readers. A map
    # without the bar (opened on its own) keeps its heading in view.
    rule = (
        "#site-bar~header #title{position:absolute;width:1px;height:1px;overflow:hidden;"
        "clip:rect(0 0 0 0);white-space:nowrap}"
    )
    # (The page has a second block of the same width: the rule's own is the last one opened before it.)
    phone = "@media screen and (max-width:480px){"
    assert (
        "}}" not in TEMPLATE[TEMPLATE.rindex(phone, 0, TEMPLATE.index(rule)) : TEMPLATE.index(rule)]
    )
    # The bar is named once more, to leave with the header while the map has the whole screen.
    assert TEMPLATE.count("#site-bar") == 2
    assert "body.maxed:not(.printing) :is(header,#site-bar,.bwmode>b){display:none" in TEMPLATE


def test_on_a_phone_the_panel_is_a_sheet_over_the_maps_foot() -> None:
    # Redesign section 14: below 480 px the panel is a sheet with a 170 px peek under
    # the map, which ends where the sheet begins (so the key and the credits stay over
    # the map). Its handle, a button outside the panel (which each drawing rewrites),
    # raises it to the full height under the controls and lowers it again, by a tap,
    # Enter or a drag; Escape lowers it. Every rule waits while the page is laid out
    # for printing, which sizes the map itself.
    assert (
        '<button type="button" id="grab" aria-controls="panel" aria-expanded="false" '
        'aria-label="Show the lists"><span id="gline" aria-hidden="true"></span></button>'
        '<button type="button" id="gmin" aria-label="Make the list smaller"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button><aside id="panel" aria-label="Lists"></aside><div id="card" role="region" aria-label="Intersection">'
        in TEMPLATE
    )
    style = TEMPLATE[: TEMPLATE.index("</style>")]
    block = style[style.index("body:not(.printing){height:100vh;") :]
    block = block[: block.index("}}") + 2]
    assert style.rindex("@media screen and (max-width:480px){", 0, style.index(block)) > 0
    for rule in (
        "body:not(.printing) #map{position:absolute;left:0;right:0;top:0;bottom:var(--peek);",
        "body:not(.printing) #panel{position:absolute;left:0;right:0;bottom:0;height:var(--peek);",
        "body.sheet-up:not(.printing) #panel{height:100%;overflow:auto;",
        "body:not(.printing):not(.sheet-up) #credits{display:none}",
        # The page no longer scrolls, so a long open Filters panel scrolls itself.
        "body:not(.printing) #filters.open{max-height:45vh;max-height:45dvh;overflow-y:auto;",
    ):
        assert rule in block
    assert "#grab{display:none}#panel{width:400px;" in style
    # A row that finds something on the map lowers the sheet; the map's "Data credits"
    # raises it, the credits being at its foot.
    assert (
        'const toMap=()=>{const was=document.body.classList.contains("sheet-up");sheet(false);'
        in TEMPLATE
    )
    # MPS-05: lowering it, the focus goes from the list to the map.
    assert (
        'if(was&&phone()&&byId("panel").contains(document.activeElement))'
        'byId("map").focus({preventScroll:true});' in TEMPLATE
    )
    assert "e.preventDefault();sheet(true); // on a phone the credits" in TEMPLATE
    assert 'g.addEventListener("click",e=>{if(e.detail===0)step(' in TEMPLATE
    assert (
        'if(e.key==="Escape"&&document.body.classList.contains("sheet-up"))lay(false);' in TEMPLATE
    )
    # MPS-01, MPS-05: Tab into the lowered sheet raises it; focus the page puts back
    # (a drawing, a pop-up closing) does not, and the peek is kept at its head.
    assert 'if(e.key==="Tab"){tabbed=true;setTimeout(()=>{tabbed=false;},0);}},true);' in TEMPLATE
    assert (
        "if(tabbed)sheet(true);else requestAnimationFrame(()=>{if(!document.body.classList"
        '.contains("sheet-up"))pl.scrollTop=0;});' in TEMPLATE
    )
    # MPS-06: the sheet steps aside only while Filters is open and shown: the model
    # views hide Filters, and their lists stay reachable.
    assert (
        'document.body.classList.toggle("filtering",!$("filters").hidden&&'
        '$("filters").classList.contains("open"));' in TEMPLATE
    )
    # MPS-02: the handle's 44 px target lies inside the sheet, clear of the map's credits.
    assert "bottom:calc(var(--peek) - var(--g));height:var(--g);" in block
    assert "padding-top:40px;" in block and "#grab{--g:44px}" in style
    # MPS-04: with Filters open the sheet steps aside, leaving the filters reachable.
    assert "body.filtering:not(.printing){--peek:0px}" in block
    assert (
        'document.body.classList.toggle("filtering",open);if(phone()||maxed){if(open)sheet(false);}'
        "else draw();" in TEMPLATE
    )
    # MPS-03: the map is told when its box changes with no window resize.
    assert (
        "if(inPrint||sizing||!phone()&&!maxed)return;map.invalidateSize({animate:false});draw();})"
        '.observe(byId("map"));' in TEMPLATE
    )
    # MPS-07: a pop-up closed by Escape or its cross sends the focus back to its row; on
    # a phone with the sheet lowered, the sheet is raised first so the row is in sight.
    assert (
        'if(el&&!still&&phone()&&!document.body.classList.contains("sheet-up"))sheet(true);\n'
        "  if(el)el.focus({preventScroll:still});" in TEMPLATE
    )
    # MPS-08: a redraw's focus restore (refocus(key, true)) never raises the sheet, so a
    # sheet dragged down after a pop-up closed stays down.
    assert "if(was||key)refocus(key,true)" in TEMPLATE
    # MPS-09: lowering the sheet by its handle with the focus in the lists moves the
    # focus to the handle, in sight, not left on a row below the peek.
    # A tap goes one place up, or down from the full height (see the test of the third place).
    assert "if(!moved){step(was?-1:1);return;}" in TEMPLATE
    assert 'sheet(up);if(had)byId("grab").focus({preventScroll:true});};' in TEMPLATE
    # MPS-10: on a phone the open key lowers the list's sheet and makes it, its handle
    # and the map's credits inert, so the keyboard cannot reach what the key covers.
    assert "const modal=det.open&&phone();if(modal)sheet(false);" in TEMPLATE
    assert (
        'for(const el of [byId("panel"),byId("grab"),byId("gmin"),map.attributionControl&&'
        "map.attributionControl.getContainer()])if(el)el.inert=modal;};" in TEMPLATE
    )
    # MPS-11: crossing the phone width with the key open runs the same sync.
    assert 'const mq=matchMedia("(max-width:480px)");if(mq.addEventListener)' in TEMPLATE
    assert 'mq.addEventListener("change",up);' in TEMPLATE


def test_printed_the_first_page_is_one_sheet_as_in_the_redesign() -> None:
    # Redesign section 17: Letter landscape with half-inch margins; the title with the
    # site's name over a 2 px rule; one line of the count and the filters; the map at two
    # thirds of the width beside the key and the five most repeated patterns; a foot with
    # the warning, what the records miss, a short credit, this view's address and the date.
    # The full sources, then the lists, follow from a new page.
    assert "@page{size:letter landscape;margin:.5in}" in TEMPLATE
    assert (
        '<div id="ptitle"><div class="ph"><h1 id="ptitleh">Bike crashes, /*CITY*/</h1>'
        '<span id="psite" hidden>bikesafetyca.org</span></div><div id="pfilters"></div></div>'
        in TEMPLATE
    )
    assert "border-bottom:2px solid #111" in TEMPLATE
    # The skip link before the map is a screen thing only (class "screen"), not on paper.
    assert re.search(
        r'<main><a href="#panel" id="skipmap" class="screen">[^<]*</a><div id="map"[^>]*></div>'
        r'<div id="pside"><div id="pkey"></div><div id="ppats"></div></div><div id="pfoot">'
        r'<p id="pwarn"></p><p>/\*SHORT\*/ All sources are on page 2\.</p>',
        TEMPLATE,
    )
    # Geoff (2026-12-08): the full sources, long, start page 2, ahead of the lists; the
    # sheet's foot keeps a short credit, so a lone sheet still names the records.
    assert '<p id="pwhere"></p></div><div id="pcred"><p><b>Sources.</b> Streets' in TEMPLATE
    assert "#pcred{break-before:page}" in TEMPLATE
    assert "body.printing main{display:grid;grid-template-columns:6.5in 3.25in;" in TEMPLATE
    assert "body.printing #map{width:6.5in;height:4.85in;flex:none;border:1px solid #111}" in (
        TEMPLATE
    )
    assert "#panel{grid-column:1/-1;width:auto;" in TEMPLATE
    assert '$("psite").hidden=!byId("site-bar");' in TEMPLATE
    assert "pats.slice(0,5)" in TEMPLATE and 'pats.length&&shown()==="crashes"?' in TEMPLATE
    # The caveat leaves the key's copy for the foot.
    assert '.replace(/<div[^>]*>Police reports miss[^<]*<\\/div>/,"");' in TEMPLATE
    # Greyscale: on paper every severity dot has a dark outline.
    assert 'radius:R,color:inPrint?"#111":edge(worst(rs))' in TEMPLATE
    assert 'color:r.child?css("--child"):inPrint?"#111":edge(r.sv)' in TEMPLATE
    # The screen's view fits on the smaller paper map: the same centre, zoomed out.
    assert "Math.min(0,Math.log2(Math.min(now.width/was.width,now.height/was.height)))" in (
        TEMPLATE
    )
    # MPR-01: the key is copied after the paper's zoom is set, so it explains that level.
    i = TEMPLATE.index("function toPrint(")
    body = TEMPLATE[i : TEMPLATE.index("function fromPrint(")]
    assert body.index("place(saved[0],saved[1]+dz);}draw();") < body.index("legend();const gk=")
    # MPR-02: a side column taller than the map gives up the diagrams' how-to, then the
    # pattern table, so the foot stays on the first sheet.
    assert 'if(h)h.remove();}if(tall())$("ppats").innerHTML="";}' in body
    # The lists after the sheet give their first 10 rows each (Geoff, 2026-12-08: a big
    # city's full lists would run to many pages), and say how many more the map has.
    assert "const PRINTN=10," in TEMPLATE
    for capped in (
        "return inPrint?list.slice(0,PRINTN):",
        "(inPrint?ps.slice(0,PRINTN):all?ps:",
        "streets=busy.slice(0,inPrint?PRINTN:12);",
        ".slice(0,inPrint?PRINTN:40);",
        "list.slice(0,inPrint?PRINTN:all?list.length:CROWS)",
        "cap=inPrint?PRINTN:400;",
    ):
        assert capped in TEMPLATE, capped
    assert "body.printing #pside{display:block;width:3.25in;" in TEMPLATE
    # MPR-03: the streets' omission note counts from the rows shown (10 on paper, 12 on screen).
    assert "busy.length>streets.length?" in TEMPLATE
    assert 'street${busy.length-streets.length===1?"":"s"}' in TEMPLATE
    # MPR-02 (loop 2): the limit is the room left on the sheet, not the map's height:
    # 7.5 in less the title, the foot and their margins, so content that fits is kept.
    assert "return th>0&&fh>0?h>720-th-6-fh-8-4:h>mh;};" in TEMPLATE
    assert "body.printing #pfoot{display:block;" in TEMPLATE
    assert "body.printing #ptitle{width:10in}" in TEMPLATE


def test_a_crash_beyond_the_city_line_says_so_in_its_pop_up() -> None:
    # Its fade is easy to miss, so a crash drawn beyond the line says where it is. It is
    # not called uncounted: the area's margin includes it in the map's counts. CITY is
    # HTML-escaped when the page is filled (MB-01), so it is not escaped again here.
    assert (
        'const out=outside(r)?`<div class="meta"><b>Outside the ${CITY} city boundary</b>, '
        'within ${FEET(MARGIN)} of it.</div>`:"";' in TEMPLATE
    )
    assert '<h3>${esc(r.st||"Location not named")}</h3>${out}' in TEMPLATE


def test_the_outside_note_escapes_the_city_name_once() -> None:
    # MB-01: a city name with "&" reaches the pop-up as "&amp;", shown as "&", not as
    # "&amp;amp;", which shows a literal "&amp;".
    script = _margin_page([_crash(34.07, -118.05)])
    filled = f'CITY="{html.escape(CONFIG.city)}"'
    assert script.count(filled) == 1
    script = script.replace(filled, 'CITY="Example &amp; Junction"')
    found = _node(script, "console.log(JSON.stringify(popup(DATA[0])));")
    assert "Outside the Example &amp; Junction city boundary" in found
    assert "&amp;amp;" not in found


def test_the_printed_short_credit_follows_the_records() -> None:
    # PC-01: the sheet's short credit names TIMS and CCRS for real records, and says the
    # demo city's crashes are made up, as its full credit on page 2 does.
    def foot(config: settings.Config) -> str:
        page = movement.page([], {key: [] for key in "MTLSP"}, [], config, (34.05, -118.05))
        return page[page.index('<div id="pfoot">') : page.index('<div id="pcred">')]

    real = foot(CONFIG)
    assert "Crash records: TIMS and CCRS. All sources are on page 2." in real
    made_up = foot(replace(CONFIG, synthetic=True))
    assert "Crashes: made up, not real records. All sources are on page 2." in made_up
    assert "TIMS" not in made_up and "CCRS" not in made_up


def test_the_map_is_positioned_whatever_layout_it_started_in() -> None:
    # Leaflet makes the map positioned only if it starts static. On a phone it starts
    # absolute, so printed (or turned wider) it fell back to static, and its layers, key
    # and scale were placed against the page: a pale box over the sheet's title, dots above
    # the map's frame and the scale under the foot.
    assert "#map{flex:1;min-height:300px;background:var(--ground);position:relative}" in TEMPLATE


def test_the_phone_sheet_peeks_at_the_count_then_the_warning_in_one_line() -> None:
    # Redesign section 14: the lowered sheet shows the headline count, then the data warning
    # in one line. The count's block is drawn first on a phone (it follows the warning in
    # the markup, which a desktop keeps); its heading is hidden from sight while lowered.
    assert '`<div class="ivb"><h2>In view</h2><p class="iv">' in TEMPLATE
    assert "body:not(.printing) #panel .ivb{order:-1}" in TEMPLATE
    assert "body:not(.printing):not(.sheet-up) #panel .ivb h2{position:absolute;" in TEMPLATE
    assert (
        "body:not(.printing):not(.sheet-up) #panel .callout p{flex:1;min-width:0;"
        "white-space:nowrap;overflow:hidden;text-overflow:ellipsis}" in TEMPLATE
    )
    # MPK-02: while lowered, the count is one line and its breakdown (with the margin's
    # "Show them") waits for the raised sheet, so "Read more" stays in the peek at 320 px.
    assert (
        "body:not(.printing):not(.sheet-up) #panel .ivb .iv{white-space:nowrap;overflow:hidden;"
        "text-overflow:ellipsis}body:not(.printing):not(.sheet-up) #panel .ivb .split{display:none}"
        in TEMPLATE
    )
    # MPK-01: "Read more" in the lowered sheet also raises it, so the warning is in sight.
    # Lowering the sheet, or entering the phone layout lowered, closes the warning again, so
    # the peek never says "Show less".
    assert (
        'shut=()=>{if(mq.matches&&!document.body.classList.contains("sheet-up")&&open.has("warnmore")){open.delete("warnmore");draw();}}'
        in TEMPLATE
    )
    assert 'if(!up&&phone()&&open.has("warnmore")){open.delete("warnmore");draw();}}' in TEMPLATE
    assert (
        'const raise=phone()&&!document.body.classList.contains("sheet-up")&&'
        '!open.has("warnmore");f();if(raise)lay(true);' in TEMPLATE
    )


def test_the_lowered_phone_sheet_says_the_warning_s_meaning_whole() -> None:
    # #305: cut to one line at 390 px the first sentence read "Police reporting appears
    # to have cha…". Lowered, the sheet now shows a short line that fits whole and wraps,
    # with Read more for the dates and agencies; raised, on a desktop or on paper, the
    # warning's own sentences show and the short line is hidden.
    assert ".callout p.wshort{display:none}" in TEMPLATE
    assert (
        "body:not(.printing):not(.sheet-up) #panel .callout p.wshort{display:block;"
        "white-space:normal;overflow:visible}body:not(.printing):not(.sheet-up) #panel"
        " .callout p:not(.wshort){display:none}" in TEMPLATE
    )
    found = _node(
        _page_script(
            [_crash()], warnings=["Police reporting appears to have changed by late 2025. More."]
        ),
        "const lowered=T_.ids.panel.innerHTML;open.add('warnmore');draw();"
        "console.log(JSON.stringify({shut:lowered,opened:T_.ids.panel.innerHTML}));",
    )
    # The lowered sheet's one line is short and whole (RC-01: the full caution was cut off
    # in the 170 px sheet), and says counts are a floor, not incomplete as a fact.
    short = (
        '<p class="wshort"><b>⚠ Some police reports appear to be missing, so real numbers are'
        " probably higher.</b></p>"
    )
    assert short in found["shut"] and "changed by late 2025." in found["shut"]
    assert 'id="warnmore"' in found["shut"]
    assert short not in found["opened"] and "More." in found["opened"]


def test_on_a_phone_the_open_filters_end_in_a_summary_reset_and_done() -> None:
    # #310: at 390 px Copy link took a row of its own and open filters left a strip of
    # map. Copy link now shares the Filters row; the open filters end in a foot pinned as
    # they scroll, with how many crashes match, Reset filters and Done; the count line
    # under the bar is left to screen readers while they are open. Done (or Escape once
    # More filters is shut) puts them away as set, the focus back on Filters.
    assert "#find{flex:1 1 0;min-width:0}#lk{flex:none}" in TEMPLATE
    assert "body:not(.printing) #filters.open #fend{display:flex;position:sticky;bottom:0;" in (
        TEMPLATE
    )
    assert "#morebox #reset{display:none}" in TEMPLATE and "\n#fend{display:none}" in TEMPLATE
    found = _run(
        [_crash(), _crash(y=2019)],
        "window.matchMedia=globalThis.matchMedia=()=>({matches:true});"
        "T_.ids.ftog.click=()=>T_.ids.ftog.fire('click');T_.ids.reset.click=()=>T_.ids.reset.fire('click');"
        "T_.ids.fdone.click=()=>T_.ids.fdone.fire('click');"
        "T_.ids.ftog.click();const out={open:T_.ids.filters.classList.contains('open'),"
        "sum:T_.ids.fsum.textContent};T_.set('y0','2020');out.one=T_.ids.fsum.textContent;"
        "T_.ids.fdone.click();out.done={open:T_.ids.filters.classList.contains('open'),"
        "filtering:document.body.classList.contains('filtering'),"
        "focus:document.activeElement===T_.ids.ftog,y0:T_.ids.y0.value,label:T_.ids.ftog.innerHTML};"
        "T_.ids.ftog.click();T_.ids.freset.fire('click');out.reset=[T_.ids.y0.value,T_.ids.fsum.textContent];"
        "T_.ids.morebox.hidden=true;T_.ids.filters.fire('keydown',{key:'Escape'});out.esc=T_.ids.filters.classList.contains('open');"
        "console.log(JSON.stringify(out));",
    )
    assert found["open"] and found["sum"] == "2 crashes match"
    assert found["one"] == "1 crash matches"
    assert found["done"]["open"] is False and found["done"]["filtering"] is False
    assert found["done"]["focus"] and found["done"]["y0"] == "2020"  # kept as set
    assert found["done"]["label"].startswith("Filters (1")
    assert found["reset"][1] == "2 crashes match" and found["reset"][0] != "2020"
    assert found["esc"] is False


def test_a_label_of_several_numbers_says_what_it_is() -> None:
    # #311: "4, 9" beside one circle was hard to read. The keys of the ranked and stand-out
    # views say that such corners are too close to label apart, the zoom advice for the
    # screen only. A title on the label would never show (MK-02: the labels let the pointer
    # through, and a phone has no hover), so there is none. The worst injury is one row in
    # the city key, and the open phone key leaves half the map.
    assert (
        "GROUPED" not in TEMPLATE
        and ' title="' not in TEMPLATE[TEMPLATE.index("const beside=[];") :][:2000]
    )
    # MK-01: a print with a grouped label carries the key's line too, in both model views.
    assert 'const gk=lg.getContainer().classList.contains("grouped")?GROUPKEY:"";' in TEMPLATE
    assert (
        "risk()?RISKKEY+gk+mkAlso():odd()?`<div>${STANDDEF}</div><div>${UNNOTE}</div>`+gk+mkAlso()"
        in TEMPLATE
    )
    assert '(RANKED.length>1?GROUPKEY:"")' in TEMPLATE
    assert '(UNUSUAL.c.length>1?GROUPKEY:"")' in TEMPLATE
    assert 'tip("<b>Worst injury</b>",TIPS.worst)+`<div class="row">' in TEMPLATE
    assert "max-height:45vh!important;max-height:45dvh!important" in TEMPLATE
    # The key's line shows only while a grouped label is drawn, on screen and on paper.
    assert ".legend .grp{display:none}.legend.grouped .grp{display:block}" in TEMPLATE
    assert 'lg.getContainer().classList.toggle("grouped",beside.some(s=>s.ns.length>1))' in TEMPLATE


def test_the_view_buttons_stay_on_one_row_between_phone_and_desktop() -> None:
    # Between 481 and 800 px the three view buttons wrapped, and at 680 to 760 px the search
    # box squeezed them into a column: up to 800 px they keep their width on one row, and up
    # to 640 px they take the phone's short labels.
    assert (
        "@media screen and (max-width:800px){#rkw{flex:none}#rkw .seg{flex-wrap:nowrap}"
        "#rkw .seg button{white-space:nowrap}}" in TEMPLATE
    )
    assert (
        "@media screen and (max-width:640px){#seg .lg{display:none}#seg .sh{display:inline}}"
        in (TEMPLATE)
    )


def test_the_stand_out_corners_are_named_as_geoff_chose() -> None:
    # #132, and "intersections" for "corners" since: the full name in headings, the key and
    # the printed title; "More than similar" on the view's button, and "Unusual" on a phone,
    # where the full name does not fit; the link goes to the write-up's heading of that name
    # (the write-up keeps the two older ids alive).
    assert "return `<b>More crashes than similar intersections</b>`+" in TEMPLATE
    assert 'data-v="unusual" aria-pressed="false">Stand-out</button>' in TEMPLATE
    assert 'unusual:"More crashes than similar intersections, "' in TEMPLATE
    assert TEMPLATE.count("/*MODEL_DOC*/#56-more-crashes-than-similar-intersections") == 2


@pytest.mark.parametrize(
    ("parties", "at_fault"),
    [
        ([CYCLIST_NORTH, ("1", "Y", "N", "D", "A")], "2. car or truck"),
        ([("4", "Y", "N", "B", "L"), ("1", "N", "S", "D", "A")], "1. bicycle"),
    ],
)
def test_a_crash_s_pop_up_leads_with_what_happened_then_what_the_police_recorded(
    parties: list[tuple[str, ...]], at_fault: str
) -> None:
    # When, where, the worst injury and every party's movement come first; then fault and cause,
    # labelled as the officer's, whichever party is at fault; and the drawing is said to be a
    # sketch (#99).
    found = _run(_records([(UNSAFE_SPEED, parties)]), DRAWN)
    text = found["popup"][0]
    assert text.count("At fault") == 1, text
    order = [
        "Worst injury",
        "1. bicycle",
        "2. car or truck",
        "At fault in the officer's view",
        f": {at_fault}.",
        "Collision type:",
        "Cause recorded by police",
        "The collision diagram is a sketch from the reported directions and movements",
    ]
    places = [text.find(words) for words in order]
    assert -1 not in places and places == sorted(places), text
    assert "cause coded" not in text


def test_a_pop_up_names_a_crash_s_wrong_side_category_as_the_filter_does() -> None:
    # Made-up crashes, one or more in each category, and one in none (see the test above
    # that the page and Python agree on the category).
    rows = _records(
        [
            (WRONG_SIDE, [CYCLIST_NORTH, DRIVER_TURNING]),
            (WRONG_SIDE, [("4", "Y", "N", "B", "L"), DRIVER_TURNING]),
            (UNSAFE_SPEED, [("4", "N", "N", "Q", "L"), DRIVER_TURNING]),
            (UNSAFE_SPEED, [CYCLIST_NORTH, DRIVER_TURNING]),
            (UNSAFE_SPEED, [CYCLIST_NORTH, ("1", "Y", "S", "B", "A")]),
            (UNSAFE_SPEED, [CYCLIST_NORTH, ("1", "Y", "N", "D", "A")]),
        ]
    )
    found = _run(rows, DRAWN)
    page = movement.page([_crash()], {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05), [])
    filter_says = {
        "coded": "wrong side, from the police report",
        "suggested": "facing traffic, from the directions only",
        "unclear": "wrong side cited, but not against the cyclist",
    }
    for value, words in [("coded", filter_says["coded"]), ("inf", filter_says["suggested"])]:
        assert f'<option value="{value}">{words}</option>' in page
    assert f'<option value="unclear">{filter_says["unclear"]}</option>' in page
    for side, text in zip(found["side"], found["popup"], strict=True):
        named = [k for k, words in filter_says.items() if f"Side of road: {words}." in text]
        assert named == ([side] if side in ("coded", "unclear") else []), text
    # A side worked out from the directions says only how the crash is drawn, and why.
    unsaid = "The report does not say which side of the road the cyclist was on, and a direction on it may be wrong."
    popup = [text.replace(" ,", ",") for text in found["popup"]]  # a comma after bold type
    drawn = "Drawn riding toward oncoming traffic, from the directions in the police report:"
    assert f"{drawn} car turning right met an oncoming cyclist. {unsaid}" in popup[3]
    dotted = drawn.replace(" traffic,", " traffic (dotted),")
    assert f"{dotted} the paths meet only that way. {unsaid}" in popup[4]
    # The streets table splits them the same way: 2 coded, 2 suggested, 1 cited.
    assert "Cited, not the cyclist Oak Avenue 2 2 1" in found["panel"]


def test_an_intersection_s_pop_up_zooms_straight_to_its_collision_diagrams() -> None:
    rows = [_crash(), _crash()]
    found = _run(
        rows,
        "T_.view(14);const s={n:'Elm Street and Oak Avenue',lat:34.05,lon:-118.05},far=sitePopup(s,DATA);"
        "T_.view(17);"
        "const near=sitePopup(s,DATA);T_.view(14);"
        "T_.doc.click.forEach(f=>f({preventDefault(){},target:{closest:q=>q==='a[data-zoom]'?"
        "{dataset:{zoom:s.lat+','+s.lon}}:null}}));"
        "console.log(JSON.stringify({far,near,zoom:map.getZoom(),at:[s.lat,s.lon]}));",
    )
    assert f'data-zoom="{found["at"][0]},{found["at"][1]}"' in found["far"]
    assert "Zoom in to its collision diagrams" in found["far"]
    assert "data-zoom" not in found["near"]  # already at the diagrams
    assert found["zoom"] == 17
    # The open desktop key reaches 250px into the map and is drawn over pop-ups: the link ends
    # at the right of a pop-up at least 300px wide, so some of it is always clear of the key.
    assert '<div class="meta zoom">' in found["far"]
    assert ".pop .zoom{text-align:right}" in TEMPLATE
    assert ".leaflet-popup-content:has(a[data-zoom]){min-width:min(300px," in TEMPLATE
    assert ".legend .kb{max-width:220px}" in TEMPLATE  # the key's width that the 300px allows for


def test_counts_carry_thousands_separators_as_the_city_pages_do() -> None:
    # #229: the map wrote "1672 bike crashes match", the city page 1,672.
    found = _node(
        _page_script([AWAY]), "console.log(JSON.stringify([crashes(1672),crashes(1),num(15416)]));"
    )
    assert found == ["1,672 crashes", "1 crash", "15,416"]
    assert ":bad||`${num(n)} bike crash" in TEMPLATE
    assert '<p class="iv"><b>${num(rows.length)}</b> of the' in TEMPLATE
    # Every crash count the map writes reads the same way, on screen and on paper.
    for shown in (
        "${num(none)} of the ${num(DATA.length)} crashes on this map",
        '<span class="pn">${num(n)}</span>',
        "${num(rows.length-mid)} at ${num(ns)} intersection",
        "${num(mid)} mid-block",
        "${num(out)} beyond the city boundary",
        "${num(more)} more within",
        "const t=[`${num(n)} bike crash",
        '<h2>Most repeated patterns</h2><table>${pats.slice(0,5).map(([k,n])=>`<tr><td class="n">${num(n)}',
        "${num(rows.filter(r=>r.pk===hi).length)} in view",
        "`${d} ${num(c)}`",
        '<td class="n">${num(f(rows))}</td><td class="n">${num(f(all))}</td>',
        "No other party recorded: ${num(na)}</h2>",
        "and ${num(more)} more",
        "` (${num(pats.length)})`",
        "`Streets in view (${num(busy.length)})`",
        "and ${num(list.length-cap)} more",
        "and ${num(ns-top.length)} more",
        "and ${num(busy.length-streets.length)} more",
        "and ${num(n)} more, on the map.",
        "`${SMOST} of ${num(n)} shown",
        "`${num(n)} found.`",
        "`${num(same.length)} found.`",
    ):
        assert shown in TEMPLATE, shown
    # The picked pattern says its count the same way on screen and to a screen reader.
    assert TEMPLATE.count("${num(rows.filter(r=>r.pk===hi).length)} in view") == 2
    assert "${rows.filter(r=>r.pk===hi).length}" not in TEMPLATE
    # Defined before the first line that runs it at load (the age definition).
    assert TEMPLATE.index("const num=") < TEMPLATE.index("${num(none)}")


def test_screen_only_instructions_stay_off_paper() -> None:
    # #228: a print-out kept "Click a circle ..." and "Zoom in for ..." from the screen.
    assert '<div class="note screen">Click a pattern to pick out its crashes.</div>' in TEMPLATE
    assert (
        TEMPLATE.count('<span class="screen">Zoom in for ${tip("collision diagrams"') == 3
    )  # the city key, and the neighborhood key's two wordings
    assert (
        '<span class="screen">Click a circle for the intersection\'s streets and its estimate.'
        in TEMPLATE
    )
    assert '<span class="screen">Click a circle for the intersection\'s record.' in TEMPLATE
    assert "@media print{.screen,.hl{display:none}}" in TEMPLATE
    # The panel's actions and directions too; what they act on stays on paper.
    for marked in (
        '<span class="screen"> <button type="button" class="lk" id="widen"',
        '<span class="screen"><br><button id="unpick" type="button">Show every crash</button></span>',
        '<div class="note screen">Choose a crash to pick out its diagram on the map.</div>',
        '<span class="screen"> "Reset filters", under More filters, puts every filter back.</span>',
    ):
        assert marked in TEMPLATE, marked


def test_a_renamed_corner_is_one_search_entry_with_its_site_and_circle() -> None:
    # NN-01: a crash site recorded as Oak Road and the model's circle at the same corner,
    # renamed "Oak Road near Elm Street" for readers, are one intersection found by either name.
    circles = {
        "y": "2019–2023",
        "u": "per 10 years",
        "c": [[34.05, -118.05, 2.0, "Oak Road near Elm Street", "Oak Road"]],
    }
    sites = [{"i": 7, "n": "Oak Road", "lat": 34.05, "lon": -118.05}]
    found = _node(
        _page_script([AWAY], circles=circles, sites=sites),
        "const xs=sIndex().corners;"
        "console.log(JSON.stringify({xs:xs.map(e=>[e.n,e.si,!!e.risk]),"
        "elm:sSearch('elm').out.filter(x=>x.k==='x').length,oak:sSearch('oak').out.filter(x=>x.k==='x').length}));",
    )
    assert found["xs"] == [["Oak Road near Elm Street", 7, True]]
    assert found["elm"] == 1 and found["oak"] == 1


def test_a_reader_name_is_not_a_street_of_a_pair_in_search() -> None:
    # NN-04: "Oak Road near Elm Street" 33 m from Oak Road / Elm Street is not found as
    # an intersection of the two streets; only the real one is.
    circles = {
        "y": "2019–2023",
        "u": "per 10 years",
        "c": [
            [34.05, -118.05, 2.0, "Oak Road near Elm Street", "Oak Road"],
            [34.0503, -118.05, 2.0, "Oak Road / Elm Street"],
        ],
    }
    found = _node(
        _page_script([AWAY], circles=circles),
        "console.log(JSON.stringify(sSearch('Oak Road and Elm Street').out.map(x=>x.n)));",
    )
    assert found == ["Oak Road / Elm Street"]


def test_a_reader_name_typed_whole_is_found_in_search() -> None:
    # NN-05: the full reader name, as the field holds it after a pick, finds that corner
    # though it has "at" in it. NN-04: "Big Expressway at Cross Avenue" asks for the
    # intersection of the two streets, and finds it alone.
    circles = {
        "y": "2019–2023",
        "u": "per 10 years",
        "c": [
            [
                34.05,
                -118.05,
                2.0,
                "Big Expressway at the Cross Avenue exit, near Side Road",
                "Big Expressway",
            ],
            [34.06, -118.05, 2.0, "Big Expressway / Cross Avenue"],
        ],
    }
    found = _node(
        _page_script([AWAY], circles=circles),
        "console.log(JSON.stringify(['Big Expressway at the Cross Avenue exit, near Side Road',"
        "'Big Expressway at Cross Avenue'].map(t=>sSearch(t).out.map(x=>x.n))));",
    )
    name = "Big Expressway at the Cross Avenue exit, near Side Road"
    assert found == [[name], ["Big Expressway / Cross Avenue"]]


def test_each_layer_joins_the_nearest_corner_of_its_street() -> None:
    # NN-06: two Oak Road corners 69 m apart, crash sites in one order and the ranking's
    # circles in the other: each reader name joins the crash site at its own place.
    circles = {
        "y": "2019–2023",
        "u": "per 10 years",
        "c": [
            [34.05, -118.04925, 2.0, "Oak Road near Birch Street", "Oak Road"],
            [34.05, -118.05, 2.0, "Oak Road near Elm Street", "Oak Road"],
        ],
    }
    sites = [
        {"i": 1, "n": "Oak Road", "lat": 34.05, "lon": -118.05},
        {"i": 2, "n": "Oak Road", "lat": 34.05, "lon": -118.04925},
    ]
    found = _node(
        _page_script([AWAY], circles=circles, sites=sites),
        "console.log(JSON.stringify(sIndex().corners.map(e=>[e.n,e.si]).sort()));",
    )
    assert found == [["Oak Road near Birch Street", 2], ["Oak Road near Elm Street", 1]]


def test_a_corner_with_no_crash_site_keeps_its_own_place() -> None:
    # NN-06: of two Oak Road corners 69 m apart only the Elm Street one has a crash
    # site; the Birch Street corner does not take it, whichever comes first.
    circles = {
        "y": "2019–2023",
        "u": "per 10 years",
        "c": [
            [34.05, -118.04925, 2.0, "Oak Road near Birch Street", "Oak Road"],
            [34.05, -118.05, 2.0, "Oak Road near Elm Street", "Oak Road"],
        ],
    }
    sites = [{"i": 1, "n": "Oak Road", "lat": 34.05, "lon": -118.05}]
    found = _node(
        _page_script([AWAY], circles=circles, sites=sites),
        "console.log(JSON.stringify(sIndex().corners.map(e=>[e.n,e.si??null,e.lo]).sort()));",
    )
    assert found == [
        ["Oak Road near Birch Street", None, -118.04925],
        ["Oak Road near Elm Street", 1, -118.05],
    ]


def test_a_renamed_corner_never_takes_a_crash_site_without_a_marker() -> None:
    # NN-06: Oak Road near Birch Street has a circle and no crash; the Elm Street corner
    # 69 m away has a crash site and no marker in the ranking's layers. The Birch corner
    # keeps its place; the crash site stays its own intersection.
    circles = {
        "y": "2019–2023",
        "u": "per 10 years",
        "c": [[34.05, -118.04925, 2.0, "Oak Road near Birch Street", "Oak Road"]],
    }
    sites = [{"i": 1, "n": "Oak Road", "lat": 34.05, "lon": -118.05}]
    found = _node(
        _page_script([AWAY], circles=circles, sites=sites),
        "console.log(JSON.stringify(sIndex().corners.map(e=>[e.n,e.si??null,e.lo]).sort()));",
    )
    assert sorted(found, key=str) == sorted(
        [["Oak Road", 1, -118.05], ["Oak Road near Birch Street", None, -118.04925]], key=str
    )


def test_a_circle_never_joins_a_corner_renamed_in_a_later_layer() -> None:
    # NN-06: Oak Road near Elm Street is a stand-out corner with a crash site and no risk
    # marker; an unrenamed Oak Road circle 69 m away does not join it before the
    # stand-out layer names it.
    circles = {
        "y": "2019–2023",
        "u": "per 10 years",
        "c": [[34.05, -118.04925, 2.0, "Oak Road"]],
    }
    sites = [{"i": 1, "n": "Oak Road", "lat": 34.05, "lon": -118.05}]
    unusual = {
        "y": "2019–2023",
        "c": [
            {"c": 1, "n": "Oak Road near Elm Street", "s": "Oak Road", "lat": 34.05, "lon": -118.05}
        ],
    }
    found = _node(
        _page_script([AWAY], circles=circles, sites=sites, unusual=unusual),
        "console.log(JSON.stringify(sIndex().corners.map(e=>[e.n,e.si??null,!!e.risk,!!e.unusual])));",
    )
    assert sorted(found, key=str) == sorted(
        [["Oak Road near Elm Street", 1, False, True], ["Oak Road", None, True, False]], key=str
    )


def test_an_old_link_to_a_crash_beyond_the_line_shows_the_margin() -> None:
    # CLN-03: links copied when margin maps opened on the whole area carry no area; a crash
    # they name beyond the line, still in the margin, switches the menu to the margin.
    # Seen in headless Chrome: plain load "la", ?crash=<beyond> "all", ?area=la&crash= "la".
    page = _margin_page([_crash(34.0605, -118.05, la=False, k="c2")])
    assert (
        'if(shown()==="crashes"&&ASK.get("crash")&&!ASK.has("area")&&$("area").value==="la"'
        '&&DATA.some(r=>r.k===ASK.get("crash")&&!r.la))$("area").value="all";'
    ) in page


def test_a_printed_corner_framing_names_its_corner_in_the_title() -> None:
    # Geoff, 2026-12-11: on a printed corner map the street names may be cut off, so
    # the paper's title says which corner it is; a page opened without it is unchanged.
    script = _page_script([AWAY])
    place = "#3 · Elm Street / Oak Avenue"
    found = _node(
        LAYERS,
        f"location.search={json.dumps('?place=' + quote(place))};",
        script,
        "T_.ids.who.selectedOptions=[{text:'all ages'}];T_.ids.area.selectedOptions=[{text:'city'}];"
        "toPrint();console.log(JSON.stringify(T_.ids.ptitleh.textContent));",
    )
    assert found == f"Bike crashes, Los Altos · {place}"
    plain = _node(
        LAYERS,
        script,
        "T_.ids.who.selectedOptions=[{text:'all ages'}];T_.ids.area.selectedOptions=[{text:'city'}];"
        "toPrint();console.log(JSON.stringify(T_.ids.ptitleh.textContent));",
    )
    assert plain == "Bike crashes, Los Altos"


def test_a_corner_framing_asks_for_its_title_with_its_rank(tmp_path: Path) -> None:
    from bike_safety_ca import config as settings
    from bike_safety_ca.report.__main__ import framing_url

    page = tmp_path / "map.html"
    page.write_text('const SITES=[{"n":"Elm Street / Oak Avenue","lat":34.1,"lon":-118.1}];')
    ranked = settings.Print(name="corner-3", at="Elm Street / Oak Avenue", zoom=18)
    url = framing_url(ranked, page)
    assert "?place=%233+%C2%B7+Elm+Street+%2F+Oak+Avenue#34.10000,-118.10000,18" in url
    other = settings.Print(name="downtown", at="Elm Street / Oak Avenue", zoom=18, view="risk")
    assert "?view=risk&place=Elm+Street+%2F+Oak+Avenue#" in framing_url(other, page)
    assert "?" not in framing_url(settings.Print(name="city"), page)
    # A ranked framing is placed and titled from the city report's places.
    places: list[dict[str, Any]] = [{"n": "A / B", "points": [(34.2, -118.2)]}]
    places.append({"n": "C Street & D", "points": [(34.3, -118.3)]})
    top = settings.Print(name="corner-2", zoom=18, rank=2)
    assert framing_url(top, page, places).endswith(
        "?place=%232+%C2%B7+C+Street+%26+D#34.30000,-118.30000,18"
    )
    # A place of several corners is framed on all of them: centred, and zoomed out to fit.
    places.append({"n": "Long Road", "points": [(34.0, -118.0), (34.0, -118.02)]})
    wide = framing_url(settings.Print(name="corner-3", zoom=18, rank=3), page, places)
    assert wide.endswith("#34.00000,-118.01000,14.5")
    # A place with a crash beyond the city line opens the map on the city and its margin.
    places[0]["wide"] = True
    first = framing_url(settings.Print(name="corner-1", zoom=18, rank=1), page, places)
    assert "?area=all&place=%231" in first


def test_corner_prints_follow_the_city_reports_places(tmp_path: Path) -> None:
    from bike_safety_ca import config as settings
    from bike_safety_ca.report.__main__ import fit, print_places

    facts = tmp_path / "facts.json"
    beyond = {"lat": 34.1, "lon": -118.1, "crashes_beyond_line": True}
    entries = [
        {"place": 2, "name": "Oak Road", "corners": [{"lat": 34.1, "lon": -118.1}, beyond]},
        {"place": 1, "name": "Elm / Ash", "corners": [{"lat": 34.0, "lon": -118.0}]},
    ]
    facts.write_text(json.dumps({"city": {"id": "town", "name": "Town"}, "entries": entries}))
    framings = (settings.Print(name="corner-1", zoom=18, rank=1),)
    assert print_places(framings, facts, "Town") == [
        {"n": "Elm / Ash", "points": [(34.0, -118.0)], "wide": False},
        {"n": "Oak Road", "points": [(34.1, -118.1), (34.1, -118.1)], "wide": True},
    ]
    with pytest.raises(ValueError, match="for 'Town', not 'Elsewhere'"):
        print_places(framings, facts, "Elsewhere")
    assert print_places(framings, None, "Town") is None  # no facts: left as they are
    # TP-09: facts that are not whole are refused before any print is changed; an empty
    # list of entries is a report with no places.
    city = {"id": "town", "name": "Town"}
    bad = [
        {"city": city},
        {"city": city, "entries": [dict(entries[1], corners=[]), entries[0]]},
        {"city": city, "entries": [dict(entries[1], place=3), entries[0]]},
        {"city": city, "entries": [entries[1], dict(entries[0], corners=[{"lat": 34.1}])]},
    ]
    for held in bad:
        facts.write_text(json.dumps(held))
        with pytest.raises(ValueError, match="entries|corners|numbered|position"):
            print_places(framings, facts, "Town")
    facts.write_text(json.dumps({"city": city, "entries": []}))
    assert print_places(framings, facts, "Town") == []
    assert print_places((), facts, "Town") is None  # no ranked framing: not read
    assert fit([(34.0, -118.0)], 18) == ((34.0, -118.0), 18)


def test_a_ranked_framing_past_the_rankings_end_is_left_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from bike_safety_ca import config as settings
    from bike_safety_ca.hospital import pdf as printer
    from bike_safety_ca.report.__main__ import print_framings

    page = tmp_path / "map.html"
    page.write_text("const SITES=[];")
    (tmp_path / "corner-2.pdf").write_text("stale")  # from a run when the list was longer
    printed: list[str] = []

    def fake(url: str, out: Path, wait_ms: int) -> Path:
        printed.append(url)
        return out

    monkeypatch.setattr(printer, "print_url", fake)
    framings = (
        settings.Print(name="corner-1", zoom=18, rank=1),
        settings.Print(name="corner-2", zoom=18, rank=2),
    )
    corners = [{"n": "A / B", "points": [(34.2, -118.2)]}]
    # A framing that cannot be placed stops the run before the folder is changed.
    lost = settings.Print(name="lost", at="Nowhere / Road", zoom=18)
    with pytest.raises(ValueError, match="no intersections on the map are named"):
        print_framings((*framings, lost), page, tmp_path, corners, True)
    assert (tmp_path / "corner-2.pdf").exists() and not printed
    written = print_framings(framings, page, tmp_path, corners, True)
    assert written == [tmp_path / "corner-1.pdf"] and len(printed) == 1
    assert not (tmp_path / "corner-2.pdf").exists()
    # The place each corner print shows is recorded beside it, for the site.
    assert json.loads((tmp_path / "printed_places.json").read_text()) == {"corner-1.pdf": "A / B"}
    # A record cut short is read as none and written afresh.
    (tmp_path / "printed_places.json").write_text('{"corner-1.pdf": "A')
    assert print_framings(framings[:1], page, tmp_path, corners, True) == [
        tmp_path / "corner-1.pdf"
    ]
    assert json.loads((tmp_path / "printed_places.json").read_text()) == {"corner-1.pdf": "A / B"}
    # A risk framing needs the map's own risk view, whatever corners the prints have.
    risky = (settings.Print(name="corner-1", zoom=18, view="risk", rank=1),)
    with pytest.raises(ValueError, match="needs ranked corners"):
        print_framings(risky, page, tmp_path, corners, False)
    # Without the report's facts the ranked prints, and the record, are left as they are.
    assert print_framings(framings, page, tmp_path, None, False) == []
    assert json.loads((tmp_path / "printed_places.json").read_text()) == {"corner-1.pdf": "A / B"}
    assert print_framings(framings, page, tmp_path, [], False) == []  # no places: none
    assert json.loads((tmp_path / "printed_places.json").read_text()) == {}


def test_stand_out_corners_are_marked_over_the_crashes_and_the_choice_is_kept() -> None:
    """Over the recorded crashes the stand-out corners are ringed as the page opens and the
    risky intersections are not; the rings and frames carry no numbers and the panel stays
    about the crashes; the address keeps a choice that differs from the opening one."""
    found = _node(
        LAYERS,
        _page_script([AWAY, _crash()], ranked=RANKED, unusual=UNUSUAL),
        "const text=()=>T_.ids.panel.innerHTML.replace(/<[^>]*>/g,' ').replace(/\\s+/g,' ');"
        "const n=()=>mkLayer._items.length;"
        "const out={start:[[...marked],n(),text().includes('Marked corners'),(T_.url||'').includes('marks=')]};"
        "marked.add('risk');draw();"
        "out.both=[(T_.url||'').includes('marks=risk,unusual'),n()];"
        "marked.clear();draw();"
        "out.none=[(T_.url||'').includes('marks=none'),n()];"
        "console.log(JSON.stringify(out));",
    )
    # A ring is a white band and two thin purple rings; a frame a white casing and a blue line.
    assert found["start"] == [["unusual"], 3, False, False]
    assert found["both"] == [True, 5]
    assert found["none"] == [True, 0]


def test_a_layer_ticked_in_one_view_is_ticked_in_the_others() -> None:
    """A layer ticked over the recorded crashes stays ticked in the other views, and one
    unticked in a model view is unticked over the crashes too; a view's own layer is
    never one of its marks. Each view opens with its own choice until then."""
    found = _node(
        LAYERS,
        _page_script([AWAY, _crash()], ranked=RANKED, unusual=UNUSUAL),
        "const out={};tick('risk',true);draw();out.crashes=[...marked].sort();"
        "showView('unusual');out.odd=[...marked].sort();"
        "showView('risk');out.risk=[...marked].sort();tick('unusual',false);"
        "showView('crashes');out.back=[...marked].sort();"
        "console.log(JSON.stringify(out));",
    )
    assert found["crashes"] == ["risk", "unusual"]
    assert found["odd"] == ["risk"]  # this stand-in city has no kinds or changed corners
    assert found["risk"] == []
    assert found["back"] == ["risk"]


def test_the_address_chooses_the_marks() -> None:
    found = _node(
        LAYERS,
        'location.search="?marks=risk";',
        _page_script([AWAY, _crash()], ranked=RANKED, unusual=UNUSUAL),
        "console.log(JSON.stringify([...marked]));",
    )
    assert found == ["risk"]


def test_each_view_leads_with_its_own_layer_and_can_show_the_others() -> None:
    """The risky and stand-out views open with nothing else shown; the key offers the
    other two layers, the recorded crashes as dots under the circles, and each view keeps
    its own choice. In the stand-out view the crashes replace the faint grey dots."""
    found = _node(
        LAYERS,
        _page_script([AWAY, _crash()], ranked=RANKED, unusual=UNUSUAL),
        "const out={};showView('risk');out.risk=[[...marked],markKey().includes('Recorded crashes'),"
        "markKey().includes('Risky intersections'),ovCrash.on||false];"
        "marked.add('crashes');marked.add('unusual');draw();"
        "out.riskOn=[ovCrash.on,ovCrash._items.length,mkLayer._items.length,(T_.url||'').includes('marks=crashes,unusual')];"
        "showView('unusual');out.odd=[[...marked],ovCrash.on,unContext.on];"
        "marked.add('crashes');marked.add('risk');draw();out.oddOn=[ovCrash.on,unContext.on,mkLayer._items.length];"
        "showView('crashes');out.back=[[...marked],ovCrash.on];showView('risk');out.kept=[...marked].sort();"
        "console.log(JSON.stringify(out));",
    )
    assert found["risk"] == [[], True, False, False]
    # Two places with crashes; the stand-out corner's ring (band and two rings).
    assert found["riskOn"] == [True, 2, 3, True]
    assert found["odd"] == [[], False, True]
    # The risky corner's frame, casing and line.
    assert found["oddOn"] == [True, False, 2]
    assert found["back"] == [["unusual"], False]
    assert found["kept"] == ["crashes", "unusual"]


def test_close_in_a_model_view_draws_the_crashes_as_collision_diagrams() -> None:
    """Issue 380: at collision-diagram zoom the recorded crashes shown in a model's view
    are their collision diagrams, not dots on top of each other, and the key says so.
    A move keeps a diagram's open pop-up; zoomed out they are dots again."""
    found = _node(
        LAYERS,
        _page_script([AWAY, _crash(), _crash()], ranked=RANKED, unusual=UNUSUAL),
        "const out={};showView('risk');marked.add('crashes');"
        "T_.map._b={s:34.045,w:-118.055,n:34.055,e:-118.045};T_.map.setView([34.05,-118.05],17);draw();legend();"
        "out.near=[ovCrash.on||false,ovDia.on,ovDia._items.length,ovDia._items.every(m=>m.o.pane==='ovd'),"
        "markKey().includes('collision diagram')];"
        "const m=ovDia._items[0];m.openPopup();out.says=m._pop.said.includes('<h3>');"
        "T_.map._b={s:34.046,w:-118.054,n:34.056,e:-118.044};draw();out.kept=[ovDia._items.includes(m),m.isPopupOpen()];"
        "T_.map.setView([34.05,-118.05],18);draw();out.rezoom=[ovDia._items.includes(m),ovDia._items.some(x=>x.isPopupOpen())];"
        "T_.map.setView([34.05,-118.05],15);draw();legend();out.far=[ovCrash.on,ovDia.on,ovDia._items.length,"
        "markKey().includes('collision diagram')];"
        "showView('crashes');T_.map.setView([34.05,-118.05],17);draw();out.own=[ovDia.on,layer._items.length>0];"
        "console.log(JSON.stringify(out));",
    )
    # The two crashes at the corner in the window; the one away from it is not drawn.
    assert found["near"] == [False, True, 2, True, True]
    assert found["says"] is True
    assert found["kept"] == [True, True]
    assert found["rezoom"] == [False, True]
    assert found["far"] == [True, False, 0, False]
    assert found["own"] == [False, True]


def test_only_a_diagrams_own_shapes_take_its_click() -> None:
    """CD-01: a diagram's marker box is a square round its crash point, so boxes overlap at
    a busy corner. Leaflet lets an interactive marker's whole box take the pointer; here
    only the drawn shapes (.hit) do, so a click opens the crash drawn under it."""
    css = (Path(movement.__file__).parent / "movement_map.html").read_text()
    assert ".cr.leaflet-interactive{pointer-events:none}" in css
    assert ".cr .hit{pointer-events:all" in css


def test_a_marks_white_band_takes_the_click() -> None:
    """Over the recorded crashes a stand-out ring's and a risky frame's pop-up is bound to
    its white band or casing, the widest part, and the thin coloured lines take no click."""
    found = _node(
        LAYERS,
        _page_script([AWAY, _crash()], ranked=RANKED, unusual=UNUSUAL),
        "marked.add('risk');draw();"
        "console.log(JSON.stringify(mkLayer._items.map(m=>[m.o.color,m.o.weight,m.o.interactive!==false,!!m._pop])));",
    )
    live = [m for m in found if m[2]]
    assert live and all(m[0] == "#fff" and m[1] >= 6 and m[3] for m in live)
    assert all(not m[3] for m in found if not m[2])


def test_a_popup_with_more_below_says_so_until_scrolled_to_its_end() -> None:
    found = _node(
        LAYERS,
        _page_script([AWAY, _crash()], ranked=RANKED, unusual=UNUSUAL),
        "const cls=new Set(),w={scrollHeight:300,clientHeight:100,scrollTop:0,"
        "parentNode:{classList:{toggle(c,on){if(on)cls.add(c);else cls.delete(c);}}},addEventListener(t,f){this.f=f;}};"
        "const p={getElement:()=>({querySelector:()=>w})},out=[];cue(p);out.push(cls.has('more'));"
        "w.scrollTop=200;w.f();out.push(cls.has('more'));w.scrollTop=0;w.scrollHeight=100;cue(p);out.push(cls.has('more'));"
        "console.log(JSON.stringify(out));",
    )
    assert found == [True, False, False]


def test_a_move_keeps_the_marks_and_a_model_views_paper_names_its_other_layers() -> None:
    """CLV-01: a move at one zoom (a pop-up panning into view) keeps the marks, and so
    their open pop-up; a zoom draws them again. CLV-02: a model view's paper says which
    other layers are shown. CLV-03: the stand-out key names the grey dots only while
    they are drawn."""
    found = _node(
        LAYERS,
        _page_script([AWAY, _crash()], ranked=RANKED, unusual=UNUSUAL),
        "const out={};marked.add('risk');draw();const first=mkLayer._items[1];"
        "T_.map.setView([34.051,-118.049]);draw();out.kept=mkLayer._items[1]===first;"
        "T_.map.setView([34.05,-118.05],15);draw();out.zoomed=mkLayer._items[1]!==first;"
        "showView('risk');marked.add('crashes');draw();onPaper();out.paper=T_.ids.pfilters.innerHTML;"
        "showView('unusual');out.grey=[unusualLegend().includes('for context')];"
        "marked.add('crashes');out.grey.push(unusualLegend().includes('for context'));"
        "console.log(JSON.stringify(out));",
    )
    assert found["kept"] is True
    assert found["zoomed"] is True
    assert found["paper"] == "also shown: recorded crashes"
    assert found["grey"] == [True, False]


def test_the_layers_menu_by_the_tabs_and_the_crashes_panel_lead_to_the_other_layers() -> None:
    """The Layers menu next to the view tabs offers the same choice as the key; the crashes
    panel says how many ringed corners are in view and leads to their list; a phone rings
    10 at the city view."""
    many = {
        "y": "2019–2024",
        "c": [
            ODD
            | {
                "c": i + 1,
                "si": 100 + i,
                "n": f"Street {i} / Avenue {i}",
                "lat": 34.01 + i * 0.003,
                "x": 30 - i,
                "o": 9,
                "t": 2.0,
                "w": "9 bike crashes recorded.",
            }
            for i in range(25)
        ],
    }
    found = _node(
        LAYERS,
        _page_script([AWAY, _crash()], ranked=RANKED, unusual=many),
        "const many_=UNUSUAL.c;const out={menu:[T_.ids.lyrbox.innerHTML.includes('data-mk=\"risk\"'),T_.ids.lyrbox.innerHTML.includes('Also show')]};"
        "out.note=T_.ids.panel.innerHTML.includes('20 intersections with more crashes than similar ones are ringed in view');"
        "$('toodd').onclick();out.went=shown();showView('crashes');"
        "T_.map._size={x:390,y:700};draw();out.phone=markedCorners().length;"
        # CLM-01: crossing the phone width at one zoom says the new cap in the key and the menu.
        "out.said=[T_.ids.lyrbox.innerHTML.includes('top 10 of 25'),markKey().includes('top 10 of 25')];"
        # CLM-02: a risky corner beyond the cap keeps its frame and gets no ring, nor a count.
        "RANKED.push({...RANKED[0],c:99,lat:many_[10].lat,lon:many_[10].lon});rankAt.set(at(many_[10].lat,many_[10].lon),RANKED[RANKED.length-1]);"
        "marked.add('risk');draw();out.rings=mkLayer._items.filter(m=>m.o&&m.o.radius&&m.o.color==='#54278f'&&m.o.weight<3).length/2;"
        "out.note=T_.ids.panel.innerHTML.includes('10 intersections with more crashes than similar ones are ringed');"
        "console.log(JSON.stringify(out));",
    )
    assert found["menu"] == [True, False]
    assert found["note"] is True
    assert found["went"] == "unusual"
    assert found["phone"] == 10
    assert found["said"] == [True, True]
    assert found["rings"] == 10
    assert found["note"] is True


def test_the_address_chooses_a_model_views_layers() -> None:
    found = _node(
        LAYERS,
        'location.search="?view=unusual&marks=crashes,unusual";',
        _page_script([AWAY, _crash()], ranked=RANKED, unusual=UNUSUAL),
        "console.log(JSON.stringify([shown(),[...marked]]));",
    )
    assert found == ["unusual", ["crashes"]]


def test_a_big_city_marks_its_top_stand_out_corners_at_the_city_view() -> None:
    """With more stand-out corners than MKCAP, the city view rings the MKCAP with the most
    extra crashes and the key says so; the neighborhood view rings them all."""
    many = {
        "y": "2019–2024",
        "c": [
            ODD
            | {
                "c": i + 1,
                "si": 100 + i,
                "n": f"Street {i} / Avenue {i}",
                "lat": 34.01 + i * 0.003,
                "x": 30 - i,
                "o": 9,
                "t": 2.0,
                "w": "9 bike crashes recorded.",
            }
            for i in range(25)
        ],
    }
    found = _node(
        LAYERS,
        _page_script([AWAY, _crash()], ranked=RANKED, unusual=many),
        "const out={city:[markedCorners().length,markKey().includes('top 20 of 25 at this zoom')]};"
        # CLV-04: the label says what a tick would draw, ticked or not, in a model view too.
        "showView('risk');"
        "out.risk=markKey().includes('top 20 of 25 at this zoom');showView('crashes');"
        "T_.map.setView([34.05,-118.05],15);draw();"
        "out.near=[markedCorners().length,markKey().includes('top 20')];"
        "console.log(JSON.stringify(out));",
    )
    assert found["city"] == [20, True]
    assert found["risk"] is True
    assert found["near"] == [25, False]


def test_a_corner_with_crashes_on_both_sides_of_the_line_is_not_said_beyond_it() -> None:
    """CMM-02: a city crash hidden by a filter and a margin crash at one corner; the
    corner's pop-up must not say that its crashes are beyond the city line."""
    both = [_crash(si=7), _crash(si=7, la=False, child=True, adult=False), AWAY]
    away = [_crash(si=7, la=False), AWAY]
    out = [
        _node(
            LAYERS,
            _margin_page(rows, sites=[CORNER], ranked=RANKED, unusual=UNUSUAL),
            "T_.set('area','la');T_.set('who','child');"
            "console.log(JSON.stringify(cornerSays(at(34.05,-118.05)).includes('beyond the city boundary')));",
        )
        for rows in (both, away)
    ]
    assert out == [False, True]


def test_the_filters_never_resize_a_mark() -> None:
    """CMM-01: a mark is sized by every crash at its corner, not by those the filters keep."""
    found = _node(
        LAYERS,
        _page_script([*AT_CORNER, AWAY], sites=[CORNER], ranked=RANKED, unusual=UNUSUAL),
        "T_.map.setView([34.05,-118.05],14);const r=()=>mkLayer._items.map(m=>m.o&&m.o.radius).filter(Boolean);"
        "const a=r();T_.set('who','child');console.log(JSON.stringify([a,r()]));",
    )
    assert found[0] and found[0] == found[1]


def test_a_corner_on_the_city_line_is_tagged_in_the_lists_and_pop_ups() -> None:
    """A corner on the city line carries the short tag the city pages give it, in the
    printed lists and the pop-ups alike; a corner inside the city carries none."""
    marks = [
        {"r": 1, "c": 1, "n": "A / B", "lat": 34.05, "lon": -118.05, "o": 3, "e": 1.0}
        | {"w": "why", "l": ["West & Co"]},
        {"r": 2, "c": 2, "n": "C / D", "lat": 34.06, "lon": -118.04, "o": 2, "e": 0.5, "w": "why"},
    ]
    corners = {
        "y": "2019–2024",
        "c": [
            {"c": 1, "si": 7, "n": "E / F", "lat": 34.07, "lon": -118.03, "x": 1.2, "v": True}
            | {"o": 3, "t": 0.4, "w": "stands out", "l": []},
        ],
    }
    # A circle beyond the listed corners, on the line too: its pop-up is tagged as well.
    circles = {"y": "2019–2024", "u": "per 10 years", "c": [[34.08, -118.02, 0.6, "G / H"]]}
    circles["l"] = [[34.08, -118.02, ["Oakton"]]]
    out = _node(
        _page_script([_crash(si=7)], ranked=marks, unusual=corners, circles=circles),
        'const t=s=>(s.match(/<span class="tag line">[^<]*<\\/span>/g)||[]);'
        "console.log(JSON.stringify({rank:t(rankTable()),un:t(unusualTable()),"
        "risk:[t(riskPop('A / B',0,RANKED[0],34.05,-118.05)),"
        "t(riskPop('C / D',0,RANKED[1],34.06,-118.04)),t(riskPop('G / H',0.6,undefined,34.08,-118.02))],"
        "pop:t(unPop(UNUSUAL.c[0]))}));",
    )
    west = '<span class="tag line">On the boundary with West &amp; Co</span>'
    alone = '<span class="tag line">On the city boundary</span>'  # no city named across it
    oakton = '<span class="tag line">On the boundary with Oakton</span>'
    assert out == {"rank": [west], "un": [alone], "risk": [[west], [], [oakton]], "pop": [alone]}


def test_report_checks_the_facts_before_writing_anything(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # TP-10: facts that are not whole stop `report` before the map or any PDF is written.
    import sys

    import yaml

    from bike_safety_ca.network import area as outlines
    from bike_safety_ca.report import __main__ as report

    config = tmp_path / "alder.yaml"
    settings = {
        "city": "Alder",
        "county": "Made Up",
        "crash_source": "tims+ccrs",
        "first_year": 2014,
        "child_max_age": 15,
        "holdout_windows": [[2018, 2019, 2022], [2022, 2023, None]],
        "crs": "EPSG:26910",
        "ccrs_county_code": 99,
        "ccrs_cities": ["Alder"],
        "latitude": [36.9, 37.1],
        "longitude": [-122.1, -121.9],
        "prints": [{"top": 1}],
    }
    config.write_text(yaml.safe_dump(settings))
    facts = tmp_path / "facts.json"
    facts.write_text(json.dumps({"city": {"id": "alder", "name": "Alder"}}))

    def wrote(*args: object, **kwargs: object) -> None:
        raise AssertionError("the run went on past the facts")

    monkeypatch.setattr(outlines, "chosen", wrote)
    argv = ["report", "--config", str(config), "--facts", str(facts), "--pdf"]
    monkeypatch.setattr(sys, "argv", [*argv, "--out", str(tmp_path / "out")])
    with pytest.raises(ValueError, match="no list of entries"):
        report.main()
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("start", ["opened", "moved", "address"])
def test_a_citywide_print_is_framed_on_every_crash_and_a_crop_says_so(start: str) -> None:
    # #302: a long, thin city (made up), its crashes at both ends and one in the middle.
    # Printed as it opened (the city framing), the paper is framed again on every crash
    # the filters keep. Printed after the reader moved the map, or from an address that
    # gave a framing, the crop is kept and the title's line says how many it shows.
    rows = [_crash(34.0, -118.05), _crash(34.1, -118.05), _crash(34.2, -118.05)]
    found = _node(
        ('location.hash="#34.10000,-118.05000,15";' if start == "address" else "")
        # A framing puts the window on the points' box, as Leaflet's fitBounds does.
        + "T_.map.fits=[];T_.map.fitBounds=function(p,o){this.fits.push([p.length,o.maxZoom||0]);"
        "const la=p.map(x=>x[0]),lo=p.map(x=>x[1]);this._b={s:Math.min(...la),n:Math.max(...la),"
        "w:Math.min(...lo)-.01,e:Math.max(...lo)+.01};return this;};",
        _page_script(rows),
        "T_.ids.who.selectedOptions=[{text:'all ages'}];T_.ids.area.selectedOptions=[{text:'city'}];"
        + ("T_.view(15,{s:34.09,n:34.11,w:-118.1,e:-118.0});" if start != "opened" else "")
        + "const opened=T_.map.fits.length;"
        # The paper's window when the page is first laid out for print, before any framing:
        # the middle of the city. Told its size again later, the map keeps its window.
        "let laid=0;T_.map.invalidateSize=function(){"
        "if(!laid++)this._b={s:34.09,n:34.11,w:-118.1,e:-118.0};return this;};"
        "toPrint();const fits=T_.map.fits.slice(opened),said=T_.text(T_.ids.pfilters.innerHTML);"
        "fromPrint();console.log(JSON.stringify({fits,said}));",
    )
    if start == "opened":
        assert found["fits"] == [[3, 14]]
        assert "The map shows" not in found["said"]
    else:
        assert found["fits"] == []
        assert "The map shows 1 of these 3 crashes ; the rest lie outside it." in found["said"]


def test_a_city_with_no_crash_inside_its_limit_prints_every_crash_it_shows() -> None:
    # CPF-01: no crash inside the limit, so the map opens unframed where it starts; both
    # crashes lie in the margin, at opposite ends. Printed untouched, the paper is
    # framed on both, and no crop is claimed.
    rows = [_crash(34.0, -118.05, la=False), _crash(34.2, -118.05, la=False)]
    found = _node(
        "T_.map.fits=[];T_.map.fitBounds=function(p,o){this.fits.push([p.length,o.maxZoom||0]);"
        "const la=p.map(x=>x[0]),lo=p.map(x=>x[1]);this._b={s:Math.min(...la),n:Math.max(...la),"
        "w:Math.min(...lo)-.01,e:Math.max(...lo)+.01};return this;};",
        _page_script(rows),
        "T_.ids.who.selectedOptions=[{text:'all ages'}];T_.ids.area.selectedOptions=[{text:'all'}];"
        "const opened=T_.map.fits.length;"
        "let laid=0;T_.map.invalidateSize=function(){"
        "if(!laid++)this._b={s:34.09,n:34.11,w:-118.1,e:-118.0};return this;};"
        "toPrint();const fits=T_.map.fits.slice(opened),said=T_.text(T_.ids.pfilters.innerHTML);"
        "fromPrint();console.log(JSON.stringify({opened,fits,said}));",
    )
    assert found["opened"] == 0 and found["fits"] == [[2, 14]]
    assert "The map shows" not in found["said"]


def test_the_rankings_say_what_they_answer_and_why_their_figures_differ_in_years() -> None:
    # #308: 3 crashes recorded over 2015-2026 beside "about 3.6 expected per 10 years" read
    # as a contradiction, and "Risky" and "Stand-out" alone did not say how the two lists
    # differ. The lists, keys and view help define both in one line each; where both
    # figures stand together the map says the years differ, and by how much.
    say = "console.log(JSON.stringify({b:BASES(),y:YRS}));"
    twelve = {"y": "2015–2026", "u": "per 10 years", "c": [], "l": []}
    found = _node(_page_script([AWAY], ranked=RANKED, circles=twelve), say)
    assert found["y"] == 12
    assert found["b"] == (
        "Don't compare a recorded count and an estimate directly. Recorded covers 12 years,"
        " and the estimate covers 10."
    )
    ten = {"y": "2015–2024", "u": "per 10 years", "c": [], "l": []}
    assert _node(_page_script([AWAY], ranked=RANKED, circles=ten), say)["b"] == ""
    # The estimate and the count, side by side in the list's foot and the printed key.
    assert 'Expected: ${esc(PER)}, as in the circles and the pop-ups.${BASES()?" "+BASES():""}' in (
        TEMPLATE
    )
    assert '(BASES()?`<div>${BASES()}</div>`:"")+circleKey()' in TEMPLATE
    # One definition each, the same in the list, the printed key and the view help.
    assert "const RISKKEY=`<div>${RISKDEF}</div>" in TEMPLATE
    assert '<div class="note screen">${STANDDEF}</div>' in TEMPLATE
    assert "odd()?`<div>${STANDDEF}</div><div>${UNNOTE}</div>`" in TEMPLATE
    assert "not a per-trip risk or a forecast" in TEMPLATE
    # A ranked corner's card gives its wider-area rank and every sentence of why it ranks.
    assert "in the wider area.`" in TEMPLATE
    # (A line each under the rank before; the corner's card keeps them in its fold.)
    assert '(k.wl||[k.w]).map(esc).join(" ")' in TEMPLATE


# A street to study, in two parts, as study_streets.lines gives it.
STREET = {
    "n": 1,
    "name": "Main Street",
    "km": 1.2,
    "mi": 0.7,
    "past": 4,
    "exp": 3.1,
    "btw": 1.5,
    "l": [[[34.05, -118.06], [34.05, -118.05]], [[34.05, -118.05], [34.05, -118.03]]],
}


def _streets_page(
    asked: str, study: list[dict[str, Any]], how: dict[str, bool] | None = None
) -> Any:
    """The page with ``study`` streets, opened at ``asked``, read back: when it opened,
    then with the streets drawn over the recorded crashes and taken off again."""
    return _node(
        f'location.search="{asked}";T_.map.fits=[];'
        "T_.map.fitBounds=function(b,o){this.fits.push([b.length,o.maxZoom||0]);return this;};"
        "const g_=window.L.layerGroup;"
        "window.L.layerGroup=()=>Object.assign(g_(),{on:0,remove(){this.on=0;return this;},"
        "addTo(){this.on=1;return this;}});",
        _page_script([AWAY], ranked=RANKED, study=study, study_how=how),
        "const opened={view:shown(),fits:T_.map.fits.slice(),menu:T_.ids.view.innerHTML,"
        "layers:[layer.on,rkLayer.on,unLayer.on,stLayer.on,stMark.on],panel:T_.panel(),"
        "key:T_.key(),title:document.title,ok:MKOK('streets'),"
        "tip:stHit.length?T_.text(stHit[0].popup):''};"
        "T_.set('view','risk');marked.add('streets');drawMarks();const over=stMark.on;"
        "const menu=markKey(true),also=alsoShown();marked.delete('streets');drawMarks();"
        # Chosen again from another view, the streets are framed, not the city's crashes.
        "T_.map.fits=[];T_.set('view','streets');const back=T_.map.fits.slice();"
        "console.log(JSON.stringify({opened,over,off:stMark.on,menu,also,back,"
        "lines:stLayer._items.length,names:stNames._items.map(m=>m.o.icon.html),"
        "marks:stMark._items.length}))",
    )


def test_a_streets_name_and_the_maps_own_labels_never_share_a_place() -> None:
    # The map's own labels stand all over the view, level and turned: those a listed street's
    # name covers are taken off and the rest stay; they come back when the name has gone. A
    # street that was searched for keeps its name: the listed street's goes elsewhere.
    seen = _node(
        'location.search="?view=streets";',
        _page_script([AWAY], study=[STREET]),
        # A label: its middle, its size as written and its turn; its rect is the box around it.
        "{const lab=(x,y,w,h,a)=>{const r=a*Math.PI/180,c=Math.abs(Math.cos(r)),s=Math.abs(Math.sin(r)),"
        "W=w*c+h*s,H=w*s+h*c;return {x,y,offsetWidth:w,offsetHeight:h,"
        "style:{display:'',transform:a?`translate(-50%,-50%) rotate(${a}deg)`:''},"
        "getBoundingClientRect:()=>({left:x-W/2,right:x+W/2,top:y-H/2,bottom:y+H/2,width:W,height:H})};};"
        "const M=T_.ids.map,z=T_.map.getSize();M.getBoundingClientRect=()=>({left:0,top:0});"
        "let labs=[],found=[];T_.map.getPane=n=>n==='labels'?{querySelectorAll:q=>q==='span'?labs:[]}:null;"
        "M.querySelectorAll=q=>q==='.sl.hl>span'?found:[];"
        "const box=()=>{const m=stNames._items[0],p=T_.map.latLngToContainerPoint(m.at),[w,h]=m.o.icon.iconSize;"
        "return [p.x-w/2,p.y-h/2,p.x+w/2,p.y+h/2];};"
        # Whether a label's text meets the box, by points 1 px apart along the text.
        "const meets=(b,l)=>{const r=+((/rotate\\((.*)deg/.exec(l.style.transform)||[0,0])[1])*Math.PI/180;"
        "for(let i=-l.offsetWidth/2;i<=l.offsetWidth/2;i++)for(let j=-l.offsetHeight/2;j<=l.offsetHeight/2;j++){"
        "const x=l.x+i*Math.cos(r)-j*Math.sin(r),y=l.y+i*Math.sin(r)+j*Math.cos(r);"
        "if(x>b[0]&&x<b[2]&&y>b[1]&&y<b[3])return true;}return false;};"
        "for(let x=20,n=0;x<z.x;x+=45)for(let y=10;y<z.y;y+=30)labs.push(lab(x,y,40,14,[0,45,-60,90][n++%4]));"
        "stName();const b=box(),off=labs.filter(l=>l.style.display==='none');"
        "const kept=labs.filter(l=>l.style.display!=='none'&&meets(b,l)).length,far=off.filter(l=>"
        "!meets([b[0]-3,b[1]-3,b[2]+3,b[3]+3],l)).length;"
        "const all=labs;labs=[];stName();const back=all.filter(l=>l.style.display==='none').length;"
        "const was=box();found=[lab((was[0]+was[2])/2,(was[1]+was[3])/2,60,14,20)];stName();const now=box();"
        "const seen={all:all.length,off:off.length,kept,far,back,"
        "clear:!meets(now,found[0]),shown:found[0].style.display==='',names:stNames._items.length};"
        # After a jump the map moves its own marks last, so the names are placed once more.
        "labs=all;found=[];T_.map.fire('viewreset');setTimeout(()=>console.log(JSON.stringify("
        "{...seen,jump:labs.filter(l=>l.style.display==='none').length})),5);}",
    )
    assert 0 < seen["off"] < seen["all"] / 2
    assert seen["kept"] == 0 and seen["far"] == 0 and seen["back"] == 0
    assert seen["clear"] and seen["shown"] and seen["names"] == 1
    assert seen["jump"] == seen["off"]


def test_the_streets_to_study_have_a_view_of_their_own() -> None:
    # ?view=streets opens on them, framed on every point of their lines, with their table.
    seen = _streets_page("?view=streets", [STREET])
    opened = seen["opened"]
    assert opened["view"] == "streets" and opened["ok"]
    assert opened["menu"].endswith('<option value="streets">streets to study</option>')
    assert opened["layers"] == [0, 0, 0, 1, 0] and opened["fits"] == [[4, 15]]
    assert "Streets to study: 1" in opened["panel"] and "Main Street" in opened["panel"]
    assert opened["title"].startswith("Streets to study, ")
    # The street is a white edge, its color and the line that takes the click, with one number
    # and name; drawn over another view it is lines alone, and the Layers menu offers them.
    assert seen["lines"] == 3 and seen["marks"] == 2
    [name] = seen["names"]
    assert "<span>1</span>" in name and "Main St<" in name
    assert seen["over"] == 1 and seen["off"] == 0
    assert (
        'data-mk="streets"' in seen["menu"]
        and "Streets to study: the model's top 1" in seen["menu"]
    )
    # Drawn over another view, a print names them (SM-04); chosen again, the view is
    # framed on them, not on the city's crashes (SM-01).
    assert seen["also"] == "also shown: streets to study (1)"
    assert seen["back"] == [[4, 15]]
    # The view's key is the lines' own, not the crash key (SM-02).
    assert "Streets to study" in opened["key"] and "Worst injury" not in opened["key"]


def _shaded(asked: str = "?view=streets", more: str = "null", **street: Any) -> Any:
    """Main Street with two crashes at its west end and one at its east, and one crash on no
    listed street, in the streets' own view; read at zooms 14, 14.5 and 17."""
    west, east, off = (34.05, -118.0599), (34.05, -118.0301), (34.07, -118.05)
    rows = [_crash(*west), _crash(*off, sv="1"), _crash(*west, sv="2"), _crash(*east)]
    return _node(
        f'location.search="{asked}";T_.map.options.zoomSnap=0;',
        _page_script(rows, study=[STREET | {"past": 3} | street], study_how=None),
        "const look=z=>{T_.view(z);drawMarks();legendLevel=-1;legend();return {"
        "dots:stDotsOf&&stDots.on!==0&&stSee()&&level()<2?"
        "stDotsOf.map(([m,o,on])=>[on,o.n,o.sv,m.o.radius,m.o.fillColor]):[],"
        "diagrams:ovOf.size,key:T_.key(),layers:T_.text(markKey(true)),paper:T_.text(mkAlso()),also:alsoShown()};};"
        "const zs={};for(const z of [14,14.5,17])zs[z]=look(z);"
        "console.log(JSON.stringify({at:zs,max:STMAX,pieces:stPieces.map(s=>s.map(p=>[p.c,p.l])),"
        f"ends:[stShade(0),stShade(STMAX)],wide:[11,12,13.5,16,18].map(stWide),more:{more}}}))",
    )


def test_each_street_is_shaded_by_its_own_crashes_nearby() -> None:
    seen = _shaded(c=[0, 2, 3])
    [pieces] = seen["pieces"]
    # Two crashes at the west end, one at the east, none between; the crash on no listed
    # street is in no figure.
    assert seen["max"] == 2 and [c for c, _ in pieces] == [2, 0, 0, 1]
    assert pieces[0][1][0] == [34.05, -118.06] and pieces[-1][1][-1] == [34.05, -118.03]
    # Each run of one figure ends where the next begins (2 m into it, so no white shows).
    for (_, a), (_, b) in zip(pieces, pieces[1:], strict=False):
        assert 0 <= (a[-1][1] - b[0][1]) * 92_000 < 2.5
    assert seen["ends"] == ["rgb(169,208,221)", "rgb(8,56,76)"]
    assert seen["wide"] == [3.2, 3.2, 4.75, 11, 14]
    assert (
        "Darker: more bike crashes on the street within about 660 feet (200 m)"
        in (seen["at"]["14"]["key"])
    )


def test_the_streets_view_draws_the_crashes_once_close_enough() -> None:
    at = _shaded(c=[0, 2, 3])["at"]
    # Zoomed out: none, and the key, the box and a print's words all say so.
    assert at["14"]["dots"] == [] and at["14"]["diagrams"] == 0
    assert "Zoom in to see each crash on these streets" in at["14"]["key"]
    assert "drawn once you zoom in" in at["14"]["layers"]
    assert "recorded crashes" not in at["14"]["also"] and at["14"]["paper"] == ""
    # From 14.5, those on the street in colour (3 in all, its count on record), the rest gray.
    dots = at["14.5"]["dots"]
    assert sum(n for on, n, *_ in dots if on) == 3
    [(_, n, _, small, gray)] = [d for d in dots if not d[0]]
    assert n == 1 and gray == "#7d868d" and small < min(d[3] for d in dots if d[0])
    assert "crashes away from these streets" in at["14.5"]["key"]
    assert "gray away from these streets" in at["14.5"]["layers"]
    assert "recorded crashes" in at["14.5"]["also"] and at["14.5"]["paper"]
    # At the diagrams' zoom every crash is its diagram, as before.
    assert at["17"]["dots"] == [] and "every one on this map" in at["17"]["layers"]


def test_a_street_with_no_match_is_drawn_plain_and_the_key_says_so() -> None:
    seen = _shaded()
    assert seen["max"] == 0 and seen["pieces"] == []
    assert "Not shaded" in seen["at"]["14"]["key"] and "Darker" not in seen["at"]["14"]["key"]
    # No crash is gray: none is known to be off the street.
    assert all(on for on, *_ in seen["at"]["14.5"]["dots"])
    assert "gray" not in seen["at"]["14.5"]["key"] + seen["at"]["14.5"]["layers"]


def test_the_streets_view_s_dots_of_other_years_do_not_come_back_with_the_layer() -> None:
    # YF-02: a dot of a year left out is taken from the group, not only off the map.
    rows = [_crash(34.03 + i / 100, -118.05) | {"y": y} for i, y in enumerate((2020, 2023))]
    found = _node(
        'location.search="?view=streets";T_.map.options.zoomSnap=0;',
        _page_script(rows, study=[STREET | {"past": 0, "c": []}]),
        "const n=()=>stDots._items.filter(m=>m.kind==='circle').length,out=[];"
        "T_.view(14.5);drawMarks();out.push(n());T_.set('y0','2023');drawMarks();out.push(n());"
        "marked.delete('crashes');drawMarks();marked.add('crashes');drawMarks();out.push(n(),stDotsOf.length);"
        "console.log(JSON.stringify(out));",
    )
    assert found == [2, 1, 1, 1]


def test_every_crash_is_drawn_in_the_streets_view_on_a_crowded_map() -> None:
    # SS-01: 1,400 crashes close together give small dots, and none is left out where
    # the box says every one is drawn: a gray dot is never under 1.35 px.
    rows = [_crash(34.0 + i // 28 * 2e-4, -118.05 + i % 28 * 2e-4) for i in range(1400)]
    small, drawn = _node(
        'location.search="?view=streets";T_.map.options.zoomSnap=0;',
        _page_script(rows, study=[STREET | {"past": 0, "c": []}]),
        "T_.view(14.5);drawMarks();const on=stDots._items.filter(m=>stDotsOf.some(x=>x[0]===m));"
        "console.log(JSON.stringify([Math.min(...on.map(m=>m.o.radius)),new Set(on).size]))",
    )
    assert small == 1.35 and drawn == 1400


def test_the_map_s_own_label_of_a_listed_street_stays_away_when_the_background_changes() -> None:
    # SS-02: the labels are written again, so the listed streets' are hidden again; in another
    # view they are shown.
    seen = _node(
        'location.search="?view=streets";',
        _page_script([AWAY], study=[STREET]),
        "const e={style:{},textContent:'West Main St'},f={style:{},textContent:'Main Rd'};"
        "T_.map.getPane=n=>n==='labels'?{querySelectorAll:q=>q==='.sl'?[e,f]:[]}:null;"
        "T_.map.fire('baselayerchange');const a=[e.style.display,f.style.display];"
        "T_.set('view','crashes');T_.map.fire('baselayerchange');"
        "console.log(JSON.stringify([a,e.style.display]))",
    )
    assert seen == [["none", ""], ""]


def test_a_street_s_name_is_shortened_as_on_a_street_sign() -> None:
    said = _shaded(
        c=[0, 2, 3],
        more="['Martin Luther King Junior Way','Market Street','Bayshore Boulevard',"
        "'Central Expressway','El Camino Real','Fremont Avenue','Page Mill Road'].map(stShort)",
    )["more"]
    assert said == ["M L King Jr Way", "Market St", "Bayshore Blvd", "Central Expwy"] + [
        "El Camino Real",
        "Fremont Ave",
        "Page Mill Rd",
    ]


def test_a_street_s_miles_are_the_report_s_not_worked_from_the_rounded_km() -> None:
    # MWP-01: Elm Road is 1.36 km, 0.8 miles in the city's report. The map holds the km
    # rounded to a tenth (1.4) and worked the miles from that, which made 0.9; it now
    # shows the miles it is given (study_streets.lines), and the km to a tenth beside.
    elm = {**STREET, "name": "Elm Road", "km": 1.4, "mi": 0.8}
    whole = {**STREET, "n": 2, "name": "Oak Road", "km": 2.0, "mi": 1.3}  # 2.04 km
    opened = _streets_page("?view=streets", [elm, whole])["opened"]
    assert "on record over 0.8 miles (1.4 km); the street model" in opened["tip"]
    assert "1 Elm Road 0.8 (1.4) 4 " in opened["panel"]
    assert "2 Oak Road 1.3 (2.0) 4 " in opened["panel"]
    assert "0.9" not in opened["panel"] + opened["tip"]


def test_a_distance_in_feet_is_rounded_alike_on_the_map_and_in_its_area_label() -> None:
    # MWP-02: both helpers had a floor of 10 feet, so no margin read "about 10 feet (0 m)"
    # and 1 m read "about 10 feet (1 m)". No distance is now "0 feet (0 m)", one under half
    # a foot "less than 1 foot", and a short one is rounded to the foot (under 10 feet)
    # or to 5 feet (under 100).
    from bike_safety_ca.report.__main__ import _feet

    metres = [0, 0.01, 0.1, 0.2, 1, 3, 20, 30, 150, 300, 400]
    say = f"console.log(JSON.stringify({json.dumps(metres)}.map(FEET)));"
    found = _node(_page_script([AWAY]), say)
    assert found == [
        "0 feet (0 m)",
        "less than 1 foot (0.01 m)",
        "less than 1 foot (0.1 m)",
        "about 1 foot (0.2 m)",
        "about 3 feet (1 m)",
        "about 10 feet (3 m)",
        "about 65 feet (20 m)",
        "about 100 feet (30 m)",
        "about 490 feet (150 m)",
        "about 980 feet (300 m)",
        "about 1,300 feet (400 m)",
    ]
    assert found == [_feet(m) for m in metres]
    # A margin of 0 draws no crash beyond the city, so nothing on the page says "within".
    none = _node(
        _page_script([_crash(34.09, -118.09, la=False)], city_line=[SQUARE], margin_m=0),
        "T_.set('area','all');"
        "console.log(JSON.stringify([T_.ids.panel.innerHTML,T_.key()].join(' ')));",
    )
    assert "within" not in none and "feet" not in none


@pytest.mark.parametrize(
    ("how", "said", "column"),
    [
        ({"corners": True, "between": True}, "where we estimate the most bike crashes", "Expected"),
        (
            {"corners": False, "between": True},
            "figures at intersections are the bike crashes",
            "Street model",
        ),
        (
            {"corners": False, "between": False},
            "with the most recorded bike crashes",
            "Street model",
        ),
        (None, "fitted or recorded counts was not given", "Street model"),
    ],
    ids=["fitted", "partly recorded", "recorded", "not said"],
)
def test_the_streets_figures_are_called_estimates_only_where_the_model_fitted_them(
    how: dict[str, bool] | None, said: str, column: str
) -> None:
    # Where the city has too few crashes to fit a part, its figure is the recorded count,
    # and the map says so as the city's report does (SM-03, SCR-03).
    opened = _streets_page("?view=streets", [STREET], how)["opened"]
    assert (
        said in opened["panel"] and f"On record {column} Between intersections" in opened["panel"]
    )
    fitted = how == {"corners": True, "between": True}
    assert ("estimates" in opened["panel"]) is fitted
    assert ("gives it about 3.1, about 1.5" in opened["tip"]) is fitted


def test_a_map_without_streets_to_study_neither_offers_nor_draws_them() -> None:
    seen = _streets_page("?view=streets", [])
    assert seen["opened"]["view"] == "crashes" and not seen["opened"]["ok"]
    assert "streets" not in seen["opened"]["menu"] and 'data-mk="streets"' not in seen["menu"]
    assert seen["lines"] == 0


# One kind of crash standing out at the stand-out corner A / B: its first two crashes.
KIND = {
    "c": 1,
    "si": 7,
    "n": "A / B",
    "lat": 34.05,
    "lon": -118.05,
    "k": "car or truck right turn",
    "x": 2,
    "of": 2,
    "sh": 0.104,
    "pc": 10,
    "y": "2019–2024",
    "ix": [0, 1],
}


def _kinds_page(asked: str, found: list[dict[str, Any]]) -> Any:
    return _node(
        f'location.search="{asked}";T_.map.closePopup=function(){{}};',
        _page_script([*AT_CORNER, AWAY], sites=[CORNER], unusual=UNUSUAL, kinds=found),
        "const opened={view:shown(),marks:[...marked],panel:T_.panel(),ok:MKOK('kinds'),"
        "pop:T_.text(unPop(UNUSUAL.c[0])),menu:markKey(true),also:alsoShown()};"
        "let picked=null;if(KINDS.length){seeKind(1);picked={view:shown(),n:hk.size,"
        "faded:DATA.map(faded),panel:T_.panel()};}"
        # A pattern picked after the kind takes its place, and the kind a pattern's (KM-01).
        "let sw_=null;if(KINDS.length){hi='other';hk=null;seeKind(1);sw_={kind:[hi,hk.size]};}"
        # A filter that would hide the kind's crashes is put back to the start (KM-02).
        "let widened=null;if(KINDS.length){T_.set('view','unusual');T_.set('y0',2030);"
        "seeKind(1);widened=[DATA.filter(r=>hk.has(r)&&keep(r)).length,T_.ids.y0.value];}"
        "T_.set('view','risk');"
        "console.log(JSON.stringify({opened,picked,swap:sw_,widened,after:hk}))",
    )


def test_a_kind_of_crash_that_stands_out_is_marked_and_picks_out_its_crashes() -> None:
    seen = _kinds_page("?view=unusual", [KIND])
    opened = seen["opened"]
    # In the stand-out view the diamonds are on, the list is under the corners', and the
    # corner's pop-up says what stands out there.
    assert opened["view"] == "unusual" and opened["ok"] and "kinds" in opened["marks"]
    assert "One kind of crash is unusually common: 1" in opened["panel"]
    assert (
        "a car or truck was turning right. That is 2 of its 2 bike crashes in 2019–2024 whose"
        " movements are recorded" in opened["pop"]
    )
    assert "10% are of this kind" in opened["pop"]
    assert 'data-mk="kinds"' in opened["menu"]
    assert opened["also"] == "also shown: one kind of crash unusually common (1)"
    # Its crashes are picked out at the corner, the others drawn faint, until the view changes.
    picked = seen["picked"]
    assert picked["view"] == "crashes" and picked["n"] == 2
    assert picked["faded"] == [False, False, True]
    assert "Picked: a car or truck was turning right, at A / B" in picked["panel"]
    assert seen["after"] is None
    # One pick at a time: choosing the kind drops a picked pattern.
    assert seen["swap"]["kind"] == ["", 2]
    template = (Path(movement.__file__).parent / "movement_map.html").read_text()
    assert 'hi=hi===tr.dataset.k?"":tr.dataset.k;hk=null;' in template  # and a pattern the kind
    # A filter that hid the kind's crashes is put back, so the pick is never empty.
    assert seen["widened"][0] == 2


def test_a_map_with_no_kind_standing_out_neither_lists_nor_offers_one() -> None:
    opened = _kinds_page("?view=unusual", [])["opened"]
    assert not opened["ok"] and "kinds" not in opened["marks"]
    assert "One kind of crash" not in opened["panel"] and 'data-mk="kinds"' not in opened["menu"]


def test_changed_corners_get_a_tick_or_a_dashed_ring_and_say_why() -> None:
    corners = {
        "y": "2019–2024",
        "c": [
            {"c": 1, "n": "A / B", "lat": 34.05, "lon": -118.05, "w": "why", "x": 1.2, "v": True}
        ],
    }
    changed = [
        {
            "lat": 34.05,
            "lon": -118.05,
            "n": "A / B",
            "s": "noted",
            "m": "2022-05",
            "t": "Changed: paint.",
        },
        {
            "lat": 34.06,
            "lon": -118.06,
            "n": "C / D",
            "s": "watching",
            "m": "2025-08",
            "t": "Too soon.",
        },
    ]
    found = _node(
        _page_script([AWAY], unusual=corners, changed=changed),
        "console.log(JSON.stringify({on:[...marked],key:markKey(),pop:unPop(UNUSUAL.c[0]),"
        "watch:chPop(CHW[0]),table:unusualTable()}))",
    )
    assert "changed" in found["on"]  # on as the page opens
    assert "Changed corners, still watching (1)" in found["key"]
    assert "<b>Changed:</b> paint.</p>" in found["pop"]
    assert "Changed corner, still watching" in found["watch"] and "Too soon." in found["watch"]
    assert "· changed 2022" in found["table"] and "not in this list: C / D" in found["table"]


def test_a_rank_with_no_estimate_gives_the_rank_alone() -> None:
    says = "console.log(JSON.stringify(modelSays(at(RANKED[0].lat,RANKED[0].lon))))"
    given = _node(_page_script([AWAY], ranked=[{**RANKED[0], "e": 2.0}]), says)
    assert "Our estimate for this intersection: about 2.0 bike crashes" in given
    none = _node(_page_script([AWAY], ranked=[{**RANKED[0], "e": None}]), says)
    # "#1" to the eye, "Rank 1" to a screen reader.
    rank = '<span aria-hidden="true">#1</span><span class="vh">Rank 1</span>'
    assert f"Risky intersection, {rank}." in none and "estimate" not in none


def test_a_change_of_years_keeps_the_buttons_the_site_added_to_an_open_card() -> None:
    """The years rewrite a card's crash buttons; the route studies' (``site/route_links.py``,
    class ``rl``) beside them stay, once each, also when no crash is left there."""
    found = _node(
        LAYERS,
        _page_script([AWAY | {"y": 2021}], ranked=RANKED),
        "const box=(key,rl)=>({dataset:{go:key},all:rl,set innerHTML(h){this.own=h;this.all=[];},"
        "querySelectorAll(){return this.all;},append(...a){this.all.push(...a);}});"
        "const key=(w=>at(w[0],w[1]))(where(DATA[0])),g=[box(key,['route']),box('0.00000,0.00000',['a','b']),box(key,[])];"
        "T_.ids.seg.listeners.click.forEach(f=>f({target:{closest:()=>({dataset:{v:'risk'}})}}));"
        "document.querySelectorAll=q=>q==='[data-go]'?g:[];yrSay();yrSay();"
        "console.log(JSON.stringify(g.map(b=>[b.own===yrGo(b.dataset.go),b.all])));",
    )
    assert found == [[True, ["route"]], [True, ["a", "b"]], [True, []]]


def test_a_changed_corner_on_the_risky_list_says_what_was_changed() -> None:
    """A risky corner being watched or cleared (``s`` "risky") says what was changed and
    when in its pop-ups, the risky circle's and its crashes'; it gets no grey ring and is
    not counted among the changed corners still watching."""
    changed = [
        {"lat": 34.06, "lon": -118.04, "n": "C / D", "s": "risky", "m": "2021-03"}
        | {"t": "Changed: Signal upgrade, March 2021."},
    ]
    found = _node(
        _page_script([AWAY], ranked=RANKED, changed=changed),
        "const k=RANKED[0],key=at(k.lat,k.lon);"
        "console.log(JSON.stringify({pop:riskPop(k.n,0,k,k.lat,k.lon),says:modelSays(key),"
        "other:modelSays(at(34.05,-118.05)),watch:CHW.length,ok:MKOK('changed')}))",
    )
    assert "Changed: Signal upgrade, March 2021." in found["pop"]
    assert "Changed: Signal upgrade, March 2021." in found["says"]
    assert "Changed:" not in found["other"]
    assert found["watch"] == 0 and found["ok"] is False


def _model(side: int = 20, listed: int = 30, unusual: int = 30, gap: float = 0.0005) -> str:
    """A page of modelled corners, a square of ``side`` each way: the first of them listed."""
    at = [
        {"lat": 34.05 + gap * (i // side), "lon": -118.05 + gap * (i % side), "n": f"C{i}"}
        for i in range(side * side)
    ]
    return _page_script(
        [AWAY],
        ranked=[{"r": i + 1, "c": i + 1, "w": "why", **at[i]} for i in range(listed)],
        # The listed ones have the higher estimates; the last few have hardly any.
        circles={
            "y": "2019–2023",
            "u": "per 10 years",
            "c": [
                [
                    c["lat"],
                    c["lon"],
                    8.0 if i < listed else 0.02 if i > side * side - 5 else 2.0,
                    c["n"],
                ]
                for i, c in enumerate(at)
            ],
        },
        unusual={
            "y": "",
            "c": [ODD | {"c": i + 1, "x": 60 - i, "w": ".", **at[i]} for i in range(unusual)],
        },
    )


def _model_share(places: list[tuple[float, float, float]], cover: float, zoom: float) -> float:
    """The rule in full: ``cover`` of the 1 km square of the circle at the 75th percentile."""
    lat = sum(p[0] for p in places) / len(places)
    km = 111.32 * math.cos(math.radians(lat))
    squares: dict[tuple[int, int], list[float]] = {}
    for la, lo, r in places:
        squares.setdefault((math.floor(la * 111.32), math.floor(lo * km)), []).append(
            math.pi * r * r
        )
    left = 0.75 * len(places)
    for square in sorted(squares.values(), key=sum):
        left -= len(square)
        if left <= 0:
            return min(1, math.sqrt(cover / sum(square)) * 256 * 2**zoom / (360 * km))
    raise AssertionError


def test_the_model_s_circles_are_sized_by_how_crowded_they_are() -> None:
    # Risky covers a quarter of its crowded square, Stand-out 0.14, down to a least share of
    # 0.35 and 0.40 of full size.
    found = _node(
        _model(side=9, listed=20, unusual=21, gap=0.003),
        "const full={risk:CIRCLES.c.map(c=>[c[0],c[1],rr(c[2])]),unusual:UNUSUAL.c.map(k=>[k.lat,k.lon,ur(k.x)])},out={full,k:{}};"
        "for(const v of ['risk','unusual']){T_.set('view',v);out.k[v]=[12,13,14,15,16].map(z=>{T_.view(z);return modelK();});}"
        "console.log(JSON.stringify(out));",
    )
    for view, cover, least in (("risk", 0.25, 0.35), ("unusual", 0.14, 0.4)):
        want = [max(least, _model_share(found["full"][view], cover, z)) for z in range(12, 17)]
        assert found["k"][view] == pytest.approx(want)
        assert want[0] < want[-1] == 1  # the case says something
    # A list of 20 or fewer has room at full size at every zoom; with 21 it does not.
    for n, first in ((20, 1), (21, 0.4)):
        assert _node(
            _model(unusual=n),
            "T_.set('view','unusual');T_.view(12);console.log(JSON.stringify([modelK()]));",
        ) == [first]


def test_the_model_s_circles_as_drawn_at_each_zoom() -> None:
    script = _model()
    found = _node(
        script,
        "everyOne=true;const at0=(m,i)=>[...m.values()].find(c=>c.corner===at(34.05,-118.05+.0005*i)),"
        "o=c=>[c.o.radius,c.o.weight,c.o.fillOpacity],out={};"
        "const say=()=>({k:modelK(),listed:o(rkAt.get(at(34.05,-118.05))),pale:o(rkAt.get(at(CIRCLES.c[40][0],CIRCLES.c[40][1]))),"
        "least:o(rkAt.get(at(CIRCLES.c[399][0],CIRCLES.c[399][1]))),"
        "odd:o(unOf.get(1)),grey:(unContext.getLayers()[0]||{o:{}}).o.radius,rr:[rr(8),rr(2),rr(.02),ur(60)],"
        "key:lg.getContainer().querySelector('.kb').innerHTML});"
        "for(const v of ['risk','unusual']){T_.set('view',v);T_.view(12);out[v+12]=say();T_.view(18);out[v+18]=say();"
        "T_.view(12);toPrint();out[v+'paper']=say();fromPrint();out[v+'back']=say();}"
        "console.log(JSON.stringify(out));",
    )
    big, pale, least, odd = found["risk12"]["rr"]
    far = found["risk12"]
    assert far["k"] == 0.35
    # Never under 5 px for a listed corner or 1.1 for another; the pale ones lightly edged.
    assert far["listed"] == [pytest.approx(max(5, 0.35 * big)), 1.8, 0.95]
    assert far["pale"] == [pytest.approx(0.35 * pale), 0.4, 0.7]
    assert far["least"] == [1.1, 0.4, 0.7] and 0.35 * least < 1.1
    near = found["risk18"]
    assert [near["k"], near["listed"], near["pale"]] == [1, [big, 1.8, 0.95], [pale, 1.2, 0.85]]
    far, near = found["unusual12"], found["unusual18"]
    assert [far["k"], far["odd"], far["grey"]] == [
        0.4,
        [pytest.approx(0.4 * odd), 1, 0.95],
        pytest.approx(1.2),
    ]
    assert [near["k"], near["odd"], near["grey"]] == [1, [odd, 1.8, 0.95], 3]
    # Paper has them all at full size, and the screen gets its own size back after it.
    for view in ("risk", "unusual"):
        for what in ("k", "listed", "pale", "least", "odd", "grey"):
            if what in {"risk": ("odd", "grey"), "unusual": ("listed", "pale", "least")}[view]:
                continue
            assert found[view + "paper"][what] == found[view + "18"][what], (view, what)
            assert found[view + "back"][what] == found[view + "12"][what], (view, what)
    # The key's samples are the size drawn: 8 a listed or a pale corner's, 60 the top excess.
    assert f'r="{odd * 0.4:.4f}'[:-1] in found["unusual12"]["key"]
    assert f'r="{odd:g}"' in found["unusual18"]["key"]


def test_a_listed_corner_is_drawn_over_the_others_and_the_first_on_top() -> None:
    found = _node(
        _model(),
        "const n=g=>g._items.filter(c=>c.corner).map(c=>(rankAt.get(c.corner)||{c:0}).c);"
        "console.log(JSON.stringify([n(rkLayer),n(unLayer),[...rkAt.keys()].length]));",
    )
    risky, odd, circles = found
    assert circles == 400
    assert risky == [0] * 370 + list(range(30, 0, -1))
    assert odd == list(range(30, 0, -1))


def test_a_report_s_picture_sizes_its_circles_as_the_map_does() -> None:
    # The picture at the top of a report: the map's own sizes and rule (a short list at
    # full size), but every one of the report's places numbered, however small the circles.
    ask = (
        "T_.set('view','unusual');console.log(JSON.stringify([12,14,18].map(z=>{T_.view(z);"
        "return [modelK(),unOf.get(1).getRadius(),unNums._items.map(m=>m.o.icon.html.replace(/<[^>]+>/g,'')).sort()];})));"
    )
    for corners, small in ((30, True), (20, False)):
        page = _model(unusual=corners)
        # Places 1 to 14 of the report, which are not the first of the site's list.
        names = {i: f"P{i}" for i in range(5, 19)}
        marks = [[34.05, -118.05 + 0.0005 * i, name] for i, name in names.items()]
        report = f"window.REPORT_MARKS={json.dumps(marks)};\n"
        site, picture = _node(page, ask), _node(report, page, ask)
        assert [x[:2] for x in picture] == [x[:2] for x in site], corners
        assert (picture[0][0] < 0.5) is small
        for _, _, numbers in picture:
            assert numbers == sorted(names.values())


def test_a_listed_corner_with_no_estimate_keeps_its_place_in_the_order() -> None:
    circles = {"y": "", "u": "per 10 years", "c": [[34.06, -118.04, 4.0, "C / D"]]}
    ranked = [
        {"r": 1, "c": 1, "n": "A / B", "lat": 34.0601, "lon": -118.04, "w": "why"},
        {"r": 2, "c": 2, "n": "C / D", "lat": 34.06, "lon": -118.04, "w": "why"},
    ]
    found = _node(
        _page_script([AWAY], ranked=ranked, circles=circles),
        "console.log(JSON.stringify(rkLayer._items.filter(c=>c.corner).map(c=>[rankAt.get(c.corner).c,c.o.fill])));",
    )
    assert found == [[2, None], [1, False]]  # the first, an outline, on top


def test_fewer_numbers_are_on_the_map_where_the_circles_are_small() -> None:
    # The first 10 while the circles are under half size, the first 20 while under 0.85.
    found = _node(
        _model(side=30, listed=60, unusual=60),
        "everyOne=true;const nums=g=>g._items.flatMap(m=>m.o.icon.html.replace(/<[^>]+>/g,'').split(',').map(Number)).sort((a,b)=>a-b),out={};"
        "for(const v of ['risk','unusual']){T_.set('view',v);out[v]=[];for(let z=12;z<=18;z+=.25){T_.view(z);"
        "out[v].push([modelK(),nums(v==='risk'?rkNums:unNums),T_.key()]);}}console.log(JSON.stringify(out));",
    )
    for view, most in (("risk", 60), ("unusual", 50)):  # Stand-out never numbers over 50
        seen = set()
        for k, numbers, key in found[view]:
            first = 10 if k < 0.5 else 20 if k < 0.85 else most
            assert numbers == list(range(1, first + 1)), (view, k)
            assert (f"The first {first} are numbered; zoom in for more numbers." in key) == (
                first < most
            )
            if view == "risk":
                assert ("Outlined and numbered: the top 60, as in the list" in key) == (
                    first == most
                )
            seen.add(first)
        assert seen == {10, 20, most}


def test_a_corner_picked_from_the_list_has_its_number_while_its_pop_up_is_open() -> None:
    found = _node(
        _model(),
        "const has=(g,n)=>g._items.some(m=>m.o.icon.html.replace(/<[^>]+>/g,'').split(', ').includes(String(n))),out=[];"
        "T_.set('view','risk');T_.view(12);out.push(has(rkNums,25));circleOf.get(25).openPopup();out.push(has(rkNums,25));"
        "T_.map.closePopup();setTimeout(()=>{out.push(has(rkNums,25));T_.set('view','unusual');T_.view(12);"
        "out.push(has(unNums,28));unOf.get(28).openPopup();out.push(has(unNums,28));console.log(JSON.stringify(out));},5);",
    )
    assert found == [False, True, False, False, True]


def test_two_listed_corners_at_one_place_each_have_a_circle() -> None:
    # Their points differ in the sixth decimal, and a place is known by five.
    at = [(34.050001, -118.05), (34.050002, -118.05)]
    listed = [{"n": f"C{i}", "lat": la, "lon": lo, "w": "why"} for i, (la, lo) in enumerate(at, 1)]
    found = _node(
        _page_script(
            [AWAY],
            ranked=[{"r": i, "c": i, **k} for i, k in enumerate(listed, 1)],
            circles={"y": "", "u": "per 10 years", "c": [[*p, 8.0, "C"] for p in at]},
            unusual={"y": "", "c": [ODD | {"c": i, **k} for i, k in enumerate(listed, 1)]},
        ),
        "T_.set('view','risk');T_.view(12);const o=[1,2].map(n=>[circleOf.get(n).at,circleOf.get(n).o.radius===riskR(8,true),T_.text(circleOf.get(n).popup())]);"
        "T_.set('view','unusual');T_.view(12);"
        "console.log(JSON.stringify([o,rkLayer._items.filter(c=>c.corner).length,unLayer._items.filter(c=>c.corner).length,rkAt.get(at(34.05,-118.05))===circleOf.get(1)]));",
    )
    circles, risky, odd, first = found
    assert [c[:2] for c in circles] == [[list(p), True] for p in at]
    assert ["#1 of 2" in circles[0][2], "#2 of 2" in circles[1][2]] == [True, True]
    assert (risky, odd, first) == (2, 2, True)


def test_the_open_corner_past_the_fiftieth_has_its_number_too() -> None:
    found = _node(
        _model(unusual=60),
        "const has=n=>unNums._items.some(m=>m.o.icon.html.replace(/<[^>]+>/g,'')===String(n)),out=[];"
        "T_.set('view','unusual');T_.view(18);out.push(modelK(),has(50),has(55));unOf.get(55).openPopup();out.push(has(55));"
        "T_.map.closePopup();setTimeout(()=>{out.push(has(50),has(55));console.log(JSON.stringify(out));},5);",
    )
    assert found == [1, True, False, True, True, False]


# What a page may not say of a side worked out from the directions: a likelihood, or a judgment.
JUDGED = re.compile(
    r"probabl|likely|suggest|appears|wrong[ -]side|wrong way|against traffic|fault", re.I
)


def test_a_side_worked_out_from_the_directions_is_never_called_likely_or_wrong() -> None:
    # Nobody at fault, so that the word can come only from this line: a turn that puts the
    # cyclist there, paths that meet only there, the same with someone on foot, and a turn
    # whose paths do not meet as reported, which is not drawn there.
    driver = ("1", "N", "S", "D", "A")
    rows = _records(
        [
            (UNSAFE_SPEED, [CYCLIST_NORTH[:1] + ("N",) + CYCLIST_NORTH[2:], driver]),
            (
                UNSAFE_SPEED,
                [CYCLIST_NORTH[:1] + ("N",) + CYCLIST_NORTH[2:], ("1", "N", "S", "B", "A")],
            ),
        ]
    )
    assert [movement.wrong_side(r) for r in rows] == ["suggested"] * 2
    walker = json.loads(json.dumps(rows[1]))
    walker["p"][1]["k"] = "pedestrian"
    found = _run([*rows, walker, {**rows[0], "fit": "nomeet"}], DRAWN)
    turn, dotted, walked, apart = found["popup"]
    for text in found["popup"]:
        assert not JUDGED.search(text), text
        assert "The report does not say which side of the road the cyclist" in text
    for text in (turn, dotted, walked):
        assert text.count("Drawn riding toward oncoming traffic") == 1, text
    assert "the cyclist or the pedestrian was on" in walked
    # Paths that do not meet are not drawn that way, so the pop-up does not say they are.
    assert "Drawn riding" not in apart and "Facing traffic, from the directions only:" in apart


def test_no_word_on_the_page_calls_a_worked_out_side_likely() -> None:
    page = movement.page([_crash()], {key: [] for key in "MTLSP"}, [], CONFIG, (34.05, -118.05), [])
    for text in ("probably riding", "directions suggest", "suggested by the movements."):
        assert text not in page, text
    # The key and its box say how the dotted cyclist is drawn.
    assert page.count("otted cyclist: drawn riding toward oncoming traffic") == 1
    assert "cyclist facing traffic, from the directions only" in page  # as the filter says it


def test_the_filters_wait_behind_their_button_at_every_width() -> None:
    # #593: the room is the map's. Closed until asked for, the button bold while something is
    # set, and the years' sentence in sight while it has something to say.
    css = TEMPLATE.split("<body>")[0]
    assert "@media screen{#ftog{display:inline-block}" in css
    assert "#filters:not(.open),#filters:not(.open)~#yrs:not(.on){display:none}" in css
    found = _node(
        LAYERS,
        _page_script([AWAY | {"y": y} for y in (2019, 2021, 2023)], ranked=RANKED),
        "const f=T_.ids.filters,b=T_.ids.ftog,out=[],say=()=>out.push([f.classList.contains('open'),b.classList.contains('on'),"
        "b.innerHTML.replace(/<[^>]*>/g,''),T_.ids.yrs.hidden,T_.ids.yrs.classList.contains('on')]);"
        "const esc_=()=>f.fire('keydown',{key:'Escape'});T_.ids.fdone.click=()=>T_.ids.fdone.fire('click');b.click=()=>b.fire('click');"
        "say();T_.set('dk',true);say();T_.set('dk',false);T_.set('view','risk');say();marked.add('crashes');T_.set('y0','2021');say();"
        "T_.set('y0','x');say();b.fire('click');$('morebox').hidden=false;esc_();say();$('morebox').hidden=true;esc_();say();"
        "out.push(document.activeElement===b);console.log(JSON.stringify(out));",
    )
    start, dark, risk, cut, bad, more, away, focus = found
    assert start == [False, False, "Filters", True, False]
    assert dark[:3] == [False, True, "Filters (1 set)"]
    assert risk == [False, False, "Years", False, False]
    assert cut == [False, True, "Years (2021–2023)", False, True]
    # A wrong year is said though the filters are put away.
    assert bad[0] is False and bad[4] is True
    # Escape puts More filters away first (its own listener), then the filters, on any screen.
    assert more[0] is True and away[0] is False and focus is True


def test_a_card_s_link_opens_the_crashes_it_counts() -> None:
    # YF-01: "See the 2 crashes from 2020–2022" with the dark filter left on, which hides them
    # all; "See all 4 crashes" with none in the years. Both open what they say.
    rows = [AWAY | {"y": y, "dk": False} for y in (2019, 2021, 2021, 2023)]
    click = (
        'const follow=()=>{const key=(w=>at(w[0],w[1]))(where(DATA[0])),h=yrGo(key),d={see:h.match(/data-see="([^"]*)/)[1]};'
        "if(h.includes('data-every'))d.every='1';"
        "T_.doc.click.forEach(f=>f({preventDefault(){},target:{closest:q=>q==='a[data-see]'?{dataset:d}:null}}));"
        "return [h.replace(/<[^>]*>/g,'|').replace(/\\|+/g,'|').split('|').at(-2),shown(),DATA.filter(keep).length,T_.ids.dk.checked,T_.ids.y0.value];};"
    )
    found = _node(
        LAYERS,
        _page_script(rows, ranked=RANKED),
        click + "T_.set('dk',true);T_.set('view','risk');"
        "T_.set('y0','2020');T_.set('y1','2022');const out=[follow()];"
        "T_.set('dk',true);T_.set('view','risk');T_.set('y0','2022');out.push(follow());"
        # Left as they are where they hide none of the crashes counted.
        "T_.set('cause','');T_.set('who','adult');T_.set('view','risk');out.push([follow()[2],T_.ids.who.value]);"
        "console.log(JSON.stringify(out));",
    )
    assert found[0] == ["See the 2 crashes from 2020–2022", "crashes", 2, False, "2020"]
    assert found[1][:4] == ["See all 4 crashes", "crashes", 4, False]
    assert found[2] == [4, "adult"]


def test_the_years_choose_the_crashes_drawn_in_the_model_s_views() -> None:
    # #593: the years act on the recorded crashes drawn there and on nothing else; no other
    # filter does, whatever was left in it.
    rows = [AWAY | {"y": y, "dk": False} for y in (2019, 2021, 2021, 2023)]
    rows.append(_crash(34.04, -118.06) | {"y": 2018, "dk": False})
    unusual = {"y": "2019–2024", "c": [ODD | {"w": "."}]}
    found = _node(
        LAYERS,
        _page_script(rows, ranked=RANKED, unusual=unusual),
        "const press=v=>T_.ids.seg.listeners.click.forEach(f=>f({target:{closest:()=>({dataset:{v}})}}));"
        "const key=(w=>at(w[0],w[1]))(where(DATA[0])),now=()=>({say:T_.ids.yrsay.textContent,go:T_.ids.yrgo.hidden?'':T_.ids.yrgo.textContent,"
        "n:yrRows().length,card:yrGo(key).replace(/<[^>]*>/g,'|').replace(/\\|+/g,'|'),all:yrGo(key).includes('data-every'),key:yrLayer(),"
        "of:DATA.length,made:ovMade,ranked:RANKED.length});"
        "T_.ids.dk.checked=true;press('risk');const out={off:now()};T_.ids.yrgo.fire('click');out.on=now();"
        "T_.set('y0','2020');T_.set('y1','2022');out.cut=now();T_.set('y0','2022');out.none=now();T_.set('y0','x');out.bad=now();"
        "T_.ids.yrgo.fire('click');out.back=now();T_.set('y0','2021');press('unusual');out.odd=now();"
        # The stand-out view's gray dots are recorded crashes too: they follow the years, and the sentence counts them as drawn.
        "const gray=()=>({...now(),dots:unContext._items.length,shown:unContext.on,paper:(onPaper(),T_.ids.pfilters.innerHTML)});"
        "marked.clear();draw();out.gray=gray();yrBack();out.grayAll=gray();"
        "T_.set('y0','2022');T_.set('y1','2022');out.grayNone=gray();press('crashes');out.hidden=T_.ids.yrs.hidden;"
        "console.log(JSON.stringify(out));",
    )
    off, on, cut, none, bad = (found[k] for k in ("off", "on", "cut", "none", "bad"))
    assert (
        off["say"].startswith("The years act on recorded crashes, which are not shown")
        and off["go"] == "Show them"
    )
    assert (on["n"], on["go"], on["card"]) == (5, "", "|See the 4 crashes|")
    assert on["say"].startswith("The years choose which") and "every one on this map" in on["key"]
    assert cut["say"] == "Crashes drawn: 2020–2022 only. Ranks, rings and lists stay the same."
    assert (cut["n"], cut["go"], cut["made"], cut["key"]) == (
        *(2, "Every year", "2020-2022"),
        "Recorded crashes (2020–2022 only)",
    )
    # The card counts what its link opens, and with none of its crashes in the years the link puts every year back.
    assert (
        cut["card"] == "|2 of 4 crashes here are from 2020–2022.|See the 2 crashes from 2020–2022|"
        and not cut["all"]
    )
    assert (
        none["card"] == "|None of the 4 crashes here is from 2022.|See all 4 crashes|"
        and none["all"]
    )
    # A wrong year is said, not left as an empty map.
    assert (
        bad["n"] == 0
        and bad["say"].endswith("No recorded crash is drawn.")
        and "not a number" in bad["say"]
    )
    assert found["back"] == on and (found["odd"]["n"], found["hidden"]) == (3, True)
    gray = found["gray"]
    assert gray["shown"] and gray["dots"] == 1 and gray["go"] == "Every year"
    assert gray["say"].startswith("Crashes drawn: 2021–2023 only.")
    assert gray["paper"] == "crashes drawn: 2021–2023 only"
    assert (found["grayAll"]["dots"], found["grayNone"]["dots"]) == (2, 0)
    assert {found[k]["ranked"] for k in ("off", "cut", "bad")} == {len(RANKED)}


def test_a_tick_opens_its_own_corner_and_paper_explains_it() -> None:
    corners = {
        "y": "2019–2024",
        "c": [
            ODD | {"c": 1, "n": "Own / V", "o": 6, "t": 0.5},
            ODD | {"c": 2, "si": 8, "n": "Near / V", "lat": 34.0502, "x": 3.0, "o": 9, "t": 0.5},
        ],
    }
    changed = [
        {
            "n": "Own / V",
            "lat": 34.05,
            "lon": -118.05,
            "s": "noted",
            "m": "2022-05",
            "t": "Changed: a signal.",
        }
    ]
    script = _page_script([AWAY], unusual=corners, changed=changed)
    assert "/*?switch*/" not in script and "HERE6" in script
    # The ticks lie over the rings of the corners round them, which would take the tap.
    assert 'L_.marker(ll,{pane:"marks",zIndexOffset:1e5,' in script
    opened, key, six = _node(
        LAYERS,
        script,
        "T_.set('view','unusual');for(const v of [...marked])marked.delete(v);{const out=[];"
        "for(const [k,c] of unAt){c._map=map;c.openPopup=()=>out.push(k);c.getLatLng=()=>k===at(34.05,-118.05)?"
        "{lat:0,lng:0}:{lat:1,lng:1};c.getRadius=()=>k===at(34.05,-118.05)?5:40;}"
        "const px=map.latLngToContainerPoint;map.latLngToContainerPoint=ll=>ll.lat===0?{x:0,y:0}:"
        "ll.lat===1?{x:10,y:10}:ll.lat===2?{x:4,y:4}:{x:20,y:4};"
        # Two ticks 16 px apart: the room of either can lie over the other, so each is tapped by way of
        # its neighbor's marker; then a tap beside both.
        "const A=at(34.05,-118.05),B=at(34.0502,-118.05);ticks.length=0;"
        "ticks.push([A,{lat:2,lng:2}],[B,{lat:3,lng:3}]);const tap=(x,y,key)=>"
        "tickOpen({originalEvent:{x,y},containerPoint:{x:4,y:4}},CHANGED[0],key);map.mouseEventToContainerPoint=e=>e;tap(4,4,B);tap(20,4,A);tap(12,14,A);"
        "map.latLngToContainerPoint=px;inPrint=true;"
        "console.log(JSON.stringify([out,mkAlso(),SIX.get(at(34.05,-118.05))]));}",
    )
    assert opened == ["34.05000,-118.05000", "34.05020,-118.05000", "34.05020,-118.05000"]
    # The tick is explained on paper with nothing else drawn over the view.
    assert "A street change is on record" in key
    # A map without the biking and walking switch knows its corners to six decimals too.
    assert six == "34.050000,-118.050000"


def test_every_short_kind_of_crash_is_its_own() -> None:
    moves = ["going straight", "left turn", "right turn", "traveling wrong way", "entering traffic"]
    ways = [
        "same direction",
        "opposite direction",
        "from the cyclist's left",
        "from the cyclist's right",
        "direction not stated",
    ]
    kinds = [
        f"cyclist{lost} {rider}; {other}"
        for rider in [*moves, "not stated"]
        for lost in ("", ", direction not stated,")
        for other in [
            "no other party",
            "2 other parties",
            *(
                f"{p} {m}, {w}"
                for p in movement.PARTY_WORDS
                for m in [*moves, "parked"]
                for w in ways
            ),
        ]
    ]
    who = ["driver turning left", "driver making another or unstated movement", "vehicle stopped"]
    where = [
        "in a crosswalk at an intersection",
        "in a crosswalk away from an intersection",
        "crossing outside a crosswalk",
        "in the road or on its shoulder",
        "not in the road",
        "action not stated",
    ]
    kinds += [f"{a}; pedestrian {b}" for a in who for b in where]
    # Two kinds may share their short words only where their whole sentence is one too.
    held: dict[str, str] = {}
    for kind in kinds:
        assert held.setdefault(movement.brief(kind), movement.plain(kind)) == movement.plain(kind)
    turn = "cyclist going straight; car or truck right turn, same direction"
    assert movement.brief(turn) == "car or truck turning right, same direction"
    assert movement.brief("driver turning left; pedestrian in a crosswalk at an intersection") == (
        "driver turning left; pedestrian in intersection crosswalk"
    )
    # The wording settled for two whose paths crossed at a right angle is kept whole.
    cross = "cyclist going straight; car or truck going straight, from the cyclist's left"
    assert movement.brief(cross) == movement.plain(cross)


def test_the_crashes_panel_opens_on_the_city_and_its_busiest_corners() -> None:
    found = _node(
        _page_script([*AT_CORNER, _crash(si=7, sv="1"), AWAY], sites=[CORNER]),
        "const a=T_.panel(),n=DATA.length;console.log(JSON.stringify([a,citySays(DATA),"
        "citySays([]),share(0,3),share(3,3),share(1,3),share(1,1)]))",
    )
    panel, says, nothing, none, every, third, one = found
    assert "4</b> bike crashes recorded" in says and "<b>1</b> fatal" in says and nothing == ""
    # Its class is its own: ``cs`` is the phone's short credits, hidden on a wider screen.
    assert says.startswith('<p class="citysum">')
    assert not re.search(r"[.]citysum[^{}]*[{]display:none", TEMPLATE)
    assert panel.index("bike crashes recorded") < panel.index("In view")
    assert panel.index("In view") < panel.index("Intersections with the most crashes in view")
    assert "not a list of the most dangerous" in panel and "Fatal: 1" in panel
    assert none == "None were at an intersection." and every == "All were at an intersection."
    assert third == "About 33% were at an intersection." and one == "It was at an intersection."


def test_the_opening_sentence_counts_the_city_as_its_page_does() -> None:
    # One of these is drawn just past the city's line, which the city's page leaves out.
    rows = [_crash(si=1), _crash(si=2, sv="1"), {**_crash(si=3, sv="1"), "eg": True}]
    says, city, wide = _node(
        _page_script(rows, sites=[CORNER]),
        "const v=x=>{$('area').value=x;return citySays(DATA);};"
        "console.log(JSON.stringify([v('la'),(DATA[2].eg=false,v('la')),(DATA[2].eg=true,v('all'))]))",
    )
    assert "<b>2</b> bike crashes recorded" in says and "<b>1</b> fatal" in says
    assert says.endswith("The map also shows 1 just outside the city.</p>")
    assert "<b>3</b> bike crashes recorded" in city and "just outside" not in city
    assert "<b>3</b> bike crashes recorded" in wide and "just outside" not in wide
    # With only such a crash left, the city has none, and the one drawn is still accounted for.
    only = _node(
        _page_script([{**_crash(si=1), "eg": True}], sites=[CORNER]),
        "$('area').value='la';console.log(JSON.stringify(citySays(DATA)))",
    )
    assert "no bike crashes recorded" in only and "The map also shows 1 just outside" in only
    assert "at an intersection" not in only


@pytest.mark.parametrize(("zoom", "short"), [(12, True), (19, False)])
def test_a_repeated_kind_is_said_in_full_among_the_diagrams(zoom: int, short: bool) -> None:
    panel = _run(
        [_crash(lon=-118.05), _crash(lon=-118.0501)],
        f"T_.view({zoom});console.log(JSON.stringify(T_.panel()));",
    )
    title = "Most common kinds of crash" if short else "Repeated patterns"
    repeated = panel[panel.index(title) :].split("Crashes in view")[0]
    assert ("Car or truck turning right, same direction" in repeated) is short
    assert ("unless it says otherwise" in repeated) is short
