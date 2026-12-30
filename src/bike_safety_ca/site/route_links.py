"""The crash map's links to the city's route studies (plans/crashmap-route-links.md).

A pop-up on the crash map of a city with route studies (a stand-out corner, a risky
intersection, an intersection's crashes, a changed corner still being watched) gets one
line more: the studies whose modeled routes pass through the corner, each a link that
opens its route map on that corner with the same mark's pop-up open, and beside a school
study's link the estimated students a school day by the reports' own rules (``facts``):
never walking and cycling added together, a count under ``facts.SHOWN_TRIPS`` left out
with the link kept (Geoff, 2026-12-21).

The site build adds the line to the published page; the crash map's template is not
changed. It writes a table, keyed by corner as the crash map keys it, into the page and a
small script that adds the line to a pop-up as it opens. The corners are the ones the
route maps' pop-up file (``route_popups``) holds, so each link names a mark the route map
draws; the file itself is not changed, and the route maps' pop-ups never show the line.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from bike_safety_ca.actions import facts
from bike_safety_ca.site import route_popups

ID = "route-links"
LEAD = "Estimated walking and cycling routes here:"
ZOOM = 17  # the route map opens this close in on the corner
# A pop-up file's lists, the route map's letter for each (``popMarks`` in its page) and
# the layer that draws them: a corner on several lists opens on the first's mark.
LISTS = (("standout", "S", "unusual"), ("risky", "R", "corners"), ("crashes", "C", "crashes"))
# The layers a route map starts with, when its page does not say (walkbike-routes).
START = ("trips", "time", "outline")


def js_number(value: float) -> str:
    """A number as JavaScript writes it: 37, not 37.0; 37.12345 as it is."""
    return str(int(value)) if float(value).is_integer() else repr(float(value))


def marks(popups: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """Each corner in a pop-up file, keyed as the crash map keys it (``route_popups.key``):
    where it is, and the key and layer of its mark on a route map. A route map keys a mark
    by its letter, its place as JavaScript writes the file's numbers, and its turn among
    the list's marks at that place (``placeKeys``). A crash away from an intersection is
    not a corner: its pop-up links to the crash, not to a corner."""
    found: dict[str, dict[str, Any]] = {}
    for name, tag, layer in LISTS:
        seen: dict[str, int] = {}
        for entry in popups.get(name) or []:
            lat, lon = entry["at"]
            spot = f"{js_number(lat)}:{js_number(lon)}"
            turn = seen.get(spot, 0)
            seen[spot] = turn + 1
            if name == "crashes" and "corner=" not in str(entry.get("link", "")):
                continue
            place = route_popups.key(lat, lon)
            found.setdefault(
                place, {"at": (lat, lon), "mark": f"{tag}:{spot}:{turn}", "layer": layer}
            )
    return found


def start_layers(page: str) -> list[str]:
    """The layers a route map's page starts with, by the names its address uses
    (``LAYER_BOX`` and the boxes ticked in its page), in its own order."""
    found = re.search(r"LAYER_BOX\s*=\s*(\{[^}]*\})", page)
    if found is None:
        return list(START)
    pairs = re.findall(r'(\w+)\s*:\s*"(\w+)"', found.group(1))
    ticked = {
        m.group(1)
        for m in re.finditer(r'<input[^>]*\bid="(\w+)"[^>]*>', page)
        if re.search(r"\schecked\b", m.group(0))
    }
    on = [name for name, box in pairs if box in ticked]
    return on or list(START)


def href(folder: str, corner: Mapping[str, Any], start: Sequence[str]) -> str:
    """The route map's address for a corner: centred on it, close in, its mark's pop-up
    open and its layer on beside those the map starts with."""
    lat, lon = corner["at"]
    layers = [*start, corner["layer"]] if corner["layer"] not in start else list(start)
    return (
        f"{folder}/map.html#{js_number(lat)},{js_number(lon)},{ZOOM},,{corner['mark']},"
        + "-".join(layers)
    )


# How a route map's address names a mode (``WORD`` in its page), and how close in it opens
# on a priority place: a stretch of street needs more room than a crossing.
MODE_WORDS = {"walk": "walking", "bike": "biking"}
STRETCH_ZOOM = 15


def place_href(folder: str, place: Mapping[str, Any]) -> str:
    """The route map's address for one of its study's priority places, in the place's own
    mode, with the layer that marks the priority places on; "" where the export gives no mode the map knows or no place."""
    mode, at = MODE_WORDS.get(str(place.get("mode", ""))), place.get("at")
    if mode is None or not isinstance(at, Sequence) or len(at) != 2:
        return ""
    zoom = ZOOM if str(place.get("tag", "")).startswith("C") else STRETCH_ZOOM
    # The export's list is of the mode's run with no limit on trip length, which the map
    # finds from the mode's name alone (``showRun`` in its page); it may start on another.
    return (
        f"{folder}/map.html#{mode},{js_number(at[0])},{js_number(at[1])},{zoom},"
        f"{place['mode']}-,,{'-'.join([*START, 'risk'])}"
    )


def study_use(use: facts.RouteUse, folder: str) -> facts.RouteUse:
    """What one study (its export folder) found at a corner, of what all of them found."""

    def mine(keys: Mapping[tuple[str, str], Any]) -> dict[tuple[str, str], Any]:
        return {k: v for k, v in keys.items() if k[0] == folder}

    return facts.RouteUse(
        destinations=mine(use.destinations),
        names=mine(use.names),
        kinds=mine(use.kinds),
        groups=mine(use.groups),
        schools={k for k in use.schools if k[0] == folder},
    )


# How the site says a school route study's figure: the one place for the crash map's
# pop-ups and the city pages' priorities. "Up to": the model sends every student near a
# school there, less only for how far they are, so a figure is potential, not a forecast.
COUNT = "up to about {n:,} students a school day"


def count(students: float) -> str:
    """A figure as the site says it (``COUNT``), or "" under ``facts.SHOWN_TRIPS``.
    From 100 it is rounded to tens and from 1,000 to hundreds: the model is no finer."""
    if round(students) < facts.SHOWN_TRIPS:
        return ""
    return COUNT.format(n=rounded(students))


def rounded(students: float) -> int:
    """A figure as finely as the model can say it (``count``)."""
    n = round(students)
    return round(n, -2 if n >= 1000 else -1 if n >= 100 else 0)


def button(study: Mapping[str, Any]) -> str:
    """The words on a listed corner's button to a study's routes: "School routes here", or a
    study's own label where it is not of schools ("Downtown routes here")."""
    return "School routes here" if study["schools"] else f"{study['label']} routes here"


def table(
    studies: Sequence[Mapping[str, Any]],
    uses: Sequence[facts.RouteUse],
    corners: Mapping[str, dict[str, Any]],
) -> dict[str, str]:
    """The line for each corner a study has a route through, by the crash map's key.
    ``studies`` are each a study's label, folder on the site, export folder, layers its
    map starts with and whether it is of schools; ``uses`` what all studies found at each
    of ``corners``, in their order."""
    out: dict[str, str] = {}
    for (place, corner), use in zip(corners.items(), uses, strict=True):
        links = []
        for study in studies:
            mine = study_use(use, str(study["export"]))
            if not mine.destinations:
                continue
            # Only a school study has a figure: another's model has everyone nearby go.
            said = count(facts.school_students(mine)) if study["schools"] else ""
            link = (
                f'<a href="{html.escape(href(study["folder"], corner, study["start"]))}"'
                f' data-b="{html.escape(button(study))}">'
                f"{html.escape(str(study['label']))}</a>"
            )
            links.append(link + (f" ({said})" if said else ""))
        if links:
            out[place] = f'<div class="pl rl">{LEAD} {" · ".join(links)}</div>'
    return out


# The crash map's marks drawn over others at a corner (a stand-out ring, a risky square, a
# changed corner's ring) carry no corner of their own, so the published copy tags each
# with its corner's key (``rk``), as the crash map keys it. Each is drawn by one line of
# the crash map's script; a crash map drawn otherwise stops the build.
TAGS = (
    (
        ".bindPopup(()=>unPop(u)).addTo(mkLayer);",
        ".bindPopup(()=>unPop(u)).addTo(mkLayer).rk=at(u.lat,u.lon);",
    ),
    (
        ".bindPopup(()=>riskPop(k.n,0,k,k.lat,k.lon)).addTo(mkLayer);",
        ".bindPopup(()=>riskPop(k.n,0,k,k.lat,k.lon)).addTo(mkLayer).rk=at(k.lat,k.lon);",
    ),
    (
        ".bindPopup(()=>chPop(k)).addTo(mkLayer);",
        ".bindPopup(()=>chPop(k)).addTo(mkLayer).rk=at(k.lat,k.lon);",
    ),
)

# Adds a corner's line to its pop-up each time the pop-up's content is drawn (Leaflet's
# ``contentupdate``): when it opens, and when the crash map gives an open pop-up new words
# (a filter, a redraw that binds it to a new mark) without opening it again. The corner is
# the pop-up's own, its mark's (``corner``, or ``rk`` from ``TAGS``), or the intersection
# of the crashes it is for. Any other pop-up (a single crash, a collision diagram's mark)
# has no corner, wherever it is drawn, and no line.
HOOK = (
    "<script>(()=>{const T=JSON.parse(document.getElementById(%s).textContent),"
    "keyOf=p=>{const s=p._source,o=s&&s.of;"
    'if(p.options.corner)return p.options.corner;if(!s)return "";'
    "if(s.corner)return s.corner;if(s.rk)return s.rk;"
    'return o&&typeof SITE!=="undefined"&&SITE[o.i]===o?o.lat.toFixed(5)+","+o.lon.toFixed(5):"";},'
    "add=p=>{const n=p._contentNode,line=T[keyOf(p)];if(!n||!line||n.querySelector('.rl'))return;"
    # A listed corner's card (``cornerCard``) has a button for each study beside the crashes'
    # own, and the figure in its fold, or on the card where it rests on too few crashes.
    "const card=n.querySelector('.card'),go=card&&card.querySelector('.go');"
    "if(!go){n.insertAdjacentHTML('beforeend',line);return;}"
    "const d=document.createElement('div');d.innerHTML=line;const as=[...d.querySelectorAll('a')],"
    "twin=as.length!==new Set(as.map(a=>a.dataset.b)).size,said=/up to about [\\d,]+ students/.exec(d.textContent);"
    "for(const a of as){a.classList.add('rl');if(twin)a.textContent+=' routes here';"
    "else a.textContent=a.dataset.b;go.append(a);}"
    # A corner kept for its routes already says how many students pass it.
    "const stu=card.querySelector('.stu');if(said&&!stu.firstChild){"
    "const at=card.dataset.few?stu:card.querySelector('.stf'),q=document.createElement('p');"
    "q.textContent=said[0][0].toUpperCase()+said[0].slice(1)+' a school day are estimated to pass here.';"
    "at.append(q);}},"
    # Seen first as it opens: the line is added at once, and the pop-up laid out again
    # once the opening is done (another handler of the opening may have closed it).
    'see=p=>{if(p._rl)return;p._rl=1;p.on("contentupdate",()=>add(p));if(!T[keyOf(p)])return;'
    "add(p);setTimeout(()=>{try{if(p._map)p.update();}catch(e){}});};"
    'map.on("popupopen",e=>see(e.popup));'
    # A pop-up the address opened before this script ran.
    "if(map._popup&&map.hasLayer(map._popup))see(map._popup);})();</script>"
)


def block(lines: Mapping[str, str]) -> str:
    """The table and the script that uses it, for the end of the crash map's body.
    Nothing in the table can close its script block."""
    data = json.dumps(lines, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    data = data.replace("<", "\\u003c")
    return f'<script type="application/json" id="{ID}">{data}</script>' + HOOK % json.dumps(ID)


def add(
    crash_map: Path,
    studies: Sequence[Mapping[str, Any]],
    route_use: Callable[..., list[facts.RouteUse]] | None = None,
) -> int:
    """Add the route studies' links to the pop-ups of the published crash map at
    ``crash_map`` (``table``), read from its pop-up file beside it; returns how many
    corners have a line. ``studies`` are as ``table`` takes them, each with ``study``,
    the study as ``build.route_studies`` reads it. Nothing is added without a study."""
    source = crash_map.with_name(route_popups.FILE)
    if not studies or not source.exists():
        return 0
    popups = json.loads(source.read_text())
    corners = marks(popups)
    find = route_use or facts.route_use  # looked up here: facts imports the site build
    uses = find([s["study"] for s in studies], [c["at"] for c in corners.values()])
    lines = table(studies, uses, corners)
    if not lines:
        return 0
    text = crash_map.read_text()
    for drawn, tagged in TAGS:
        if text.count(drawn) != 1:
            raise ValueError(
                f"{crash_map}: the crash map does not draw its corner marks as this build"
                f" expects ({drawn!r}), so their pop-ups could not link to the route studies"
            )
        text = text.replace(drawn, tagged)
    end = text.rfind("</body>")
    if end < 0:
        raise ValueError(f"{crash_map}: no </body> to add the route links before")
    crash_map.write_text(text[:end] + block(lines) + text[end:])
    return len(lines)
