"""The biking map's own collision diagrams, for a city's corner pages.

The map draws a corner's crashes with its own script, so the drawings are taken from the
map itself: one run of headless Chrome a city, over a copy of the page in a temporary
folder. Nothing is kept, as they are drawn from crash records and are quick to make again.
"""

import json
import logging
import re
import shutil
import subprocess
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any

from bike_safety_ca.hospital import pdf

Spot = tuple[float, float]

# Every corner asked for, drawn at the map's closest zoom, and the answer alone left on the
# page. A corner the map does not have is left out; one that fails is named, not hidden.
# The map draws a corner's crashes in groups (its ``cornerGroups``): crashes with the same
# reported movements once with their count, and at a busy corner only those that repeat most.
# What it draws is taken as it stands: the arrows, and each drawing's dot or count, with
# how many crashes they stand for and how many are left out. A map drawn before the groups
# has one picture for each crash instead (``g``).
_SCRIPT = """
<script>addEventListener("load",()=>{const out=[],failed=[];
for(const [lat,lon] of __SPOTS__){try{
const s=SITES.find(s=>Math.abs(s.lat-lat)<2e-5&&Math.abs(s.lon-lon)<2e-5);if(!s)continue;
map.setView([lat,lon],20,{animate:false});
const rows=DATA.filter(r=>r.si===s.i&&r.y>=__FROM__&&r.y<=__TO__);if(!rows.length)continue;
layout(rows);
if(typeof cornerMarks==="function"){const gs=GROUPS.get(s.i)||[],m=gs.find(g=>g.t==="m"),shut=gs.some(g=>g.t==="c");
out.push([lat,lon,{k:scale(),w:s.w,drawn:gs.filter(g=>g.t==="d").reduce((n,g)=>n+g.n,0),
once:m?m.once:0,aside:shut?rows.length:m?m.n-m.once:0,many:gs.some(g=>g.t==="d"&&g.n>1),
marks:shut?[]:cornerMarks(s.i,gs).filter(x=>x.t==="a"||x.t==="d").map(x=>{const o=x.m.options.icon.options;
return [o.iconSize[0]/2-o.iconAnchor[0],o.iconSize[1]/2-o.iconAnchor[1],o.html];})}]);}
else out.push([lat,lon,{k:scale(),w:s.w,
g:rows.map(r=>[r.ox||0,r.oy||0,!!r.plan,!!r.nomeet,diagram(r).options.html])}]);
}catch(e){failed.push([lat,lon,String(e)])}}
const said=encodeURIComponent(JSON.stringify({out,failed}));
document.documentElement.innerHTML='<body><pre id="drawn">'+said+'</pre></body>';});</script>
"""
# Which of a corner's crashes the map draws at a zoom, by their patterns (``pk``): one list a
# drawing, and none for those it only counts. A map drawn before the groups draws each crash
# whose paths it could make meet by itself. ``onward``: a turn cut off at the crash goes on as a
# dashed line, 8 pixels of it or more clear of the count and the other arrows. ``straight``: a turn's arrow is drawn too straight to show it (its last
# bend is under the arrowhead, 9 pixels long and growing with the line), and has no line.
_KINDS = """
<script>addEventListener("load",()=>{const out=[],failed=[];
for(const [lat,lon] of __SPOTS__){try{
const s=SITES.find(s=>Math.abs(s.lat-lat)<2e-5&&Math.abs(s.lon-lon)<2e-5);if(!s)continue;
map.setView([lat,lon],__ZOOM__,{animate:false});
const rows=DATA.filter(r=>r.si===s.i);if(!rows.length)continue;
layout(rows);
const grouped=typeof cornerGroups==="function";
const held=grouped?(GROUPS.get(s.i)||[]).filter(g=>g.t==="d"):rows.filter(r=>r.plan&&!r.nomeet).map(r=>({n:1,rs:[r]}));
const cut=(a,n)=>n&&typeof short==="function"?short(a,n):a,size=typeof arrowLen==="function"?arrowLen():0;
let more=false,straight=false;
const bend=a=>{let t=0,was=null;for(let j=1;j<a.length;j++){const w=Math.atan2(a[j][1]-a[j-1][1],a[j][0]-a[j-1][0])*180/Math.PI;
if(was!==null)t+=(w-was+540)%360-180;was=w;}return Math.abs(t);};
const off=([x,y],a)=>{let m=1e9;for(let j=1;j<a.length;j++){const [[u,v],[w,z]]=[a[j-1],a[j]],l=(w-u)**2+(z-v)**2,
k=l?Math.max(0,Math.min(1,((x-u)*(w-u)+(y-v)*(z-v))/l)):0;m=Math.min(m,Math.hypot(x-u-k*(w-u),y-v-k*(z-v)));}return m;};
const clear=(a,over,q,R)=>{let n=0;for(let j=1;j<a.length;j++){const [b,c]=[a[j-1],a[j]],d=Math.hypot(c[0]-b[0],c[1]-b[1]);
for(let i=.5;i<d;i++){const t=[b[0]+i/d*(c[0]-b[0]),b[1]+i/d*(c[1]-b[1])];if(Math.hypot(t[0]-q.x,t[1]-q.y)>R&&over.every(o=>off(t,o)>6))n++;}}return n;};
for(const g of held){const q=g.rs[0].plan,back=g.n>1?badge(g.n)-3.5:0;
if(q&&q.paths)for(const [p,pts] of q.paths){if(!["R","L","U"].includes(TURN[p.m]))continue;
const seen=size?trail(cut(pts,back),size):cut(pts,back);
const rest=q.after?onward(q.after.get(p),seen,back&&badge(g.n),q.x,q.y):[];
if(rest.length>1&&clear(rest,[...q.paths].filter(o=>o[0]!==p).map(o=>o[1]),q,back&&badge(g.n))>=8)more=true;
else if(bend(cut(seen,9*(g.n>1?heavy(g.n):1)**.7))<30)straight=true;}}
const marked=t=>grouped&&(GROUPS.get(s.i)||[]).some(g=>g.t===t);
out.push([lat,lon,{grouped,box:marked("m"),counted:marked("c"),onward:more,straight,all:rows.map(r=>[r.pk||"",r.sv||""]),drawn:held.map(g=>g.rs.map(r=>r.pk||""))}]);
}catch(e){failed.push([lat,lon,String(e)])}}
const said=encodeURIComponent(JSON.stringify({out,failed}));
document.documentElement.innerHTML='<body><pre id="drawn">'+said+'</pre></body>';});</script>
"""
_ANSWER = re.compile(r'<pre id="drawn">([^<]*)</pre>')


def drawn(page: Path, spots: list[Spot], years: tuple[int, int]) -> dict[Spot, dict[str, Any]]:
    """What the map on ``page`` draws at each of ``spots``, for ``corner_parts.diagrams``:
    its crashes in ``years``. Empty, with a warning, when there is no browser or the page
    gives no answer: the corner pages then say the rest without the drawings."""
    script = _SCRIPT.replace("__FROM__", str(int(years[0]))).replace("__TO__", str(int(years[1])))
    return _asked(page, spots, script)


def kinds(page: Path, spots: list[Spot], zoom: int) -> dict[Spot, dict[str, Any]]:
    """Which crashes the map on ``page`` draws at each of ``spots`` at ``zoom``, with every
    year shown: ``drawn``, the crashes' patterns, one list for each drawing; ``grouped``,
    whether the map draws crashes alike as one; ``box``, whether a dashed box counts those it
    leaves out; ``counted``, whether it draws none and shows one circle with their count, as
    at a crowded corner; ``onward``, whether a dashed line carries on a
    turn; ``straight``, whether one looks straight with no such line; and ``all``, each of the
    corner's crashes, drawn or not, as its pattern and its worst injury's code ("1" fatal, "2"
    serious). Empty as ``drawn`` is."""
    return _asked(page, spots, _KINDS.replace("__ZOOM__", str(int(zoom))))


def _asked(page: Path, spots: list[Spot], script: str) -> dict[Spot, dict[str, Any]]:
    """``script``'s answer for each of ``spots``, from a copy of the map on ``page``."""
    text = page.read_text()
    end = text.rfind("</body>")
    if not spots or end < 0 or "function diagram(" not in text:
        return {}
    browser = next((b for name in pdf.BROWSERS if (b := shutil.which(name))), None)
    if browser is None:
        logging.warning("corner pages: no browser, so no crash drawings")
        return {}
    script = script.replace("__SPOTS__", json.dumps([list(s) for s in spots]))
    with tempfile.TemporaryDirectory(prefix="chrome-", ignore_cleanup_errors=True) as home:
        copy = Path(home) / "map.html"
        copy.write_text(text[:end] + script + text[end:])
        try:
            said = subprocess.run(
                [
                    browser,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-first-run",
                    f"--user-data-dir={home}/profile",
                    "--window-size=1000,800",
                    "--virtual-time-budget=8000",
                    "--dump-dom",
                    copy.as_uri(),
                ],
                check=True,
                capture_output=True,
                text=True,
                stdin=subprocess.DEVNULL,
                timeout=300,
                env=pdf.chrome_env(home),
            ).stdout
        except (subprocess.SubprocessError, OSError) as error:
            logging.warning("corner pages: %s not drawn: %s", page.name, error)
            return {}
    answer = _ANSWER.search(said)
    if answer is None:
        logging.warning("corner pages: %s gave no crash drawings", page.name)
        return {}
    held = json.loads(urllib.parse.unquote(answer[1]))
    for lat, lon, why in held["failed"]:
        logging.warning("corner pages: crashes at %s, %s not drawn: %s", lat, lon, why)
    return {(lat, lon): found for lat, lon, found in held["out"]}
