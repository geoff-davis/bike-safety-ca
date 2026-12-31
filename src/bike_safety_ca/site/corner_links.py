"""The crash maps' links to the corners' own pages: "See this corner's page" (Geoff,
2026-12-30: "the corner pop-ups should have links to corner pages").

A pop-up of an intersection on a published crash map, the biking one or the walking one,
gets the link where that intersection has a page: a listed corner's card, its crashes'
pop-up, a changed corner's. One page covers both ways of getting about, so both maps link
to it. The site build writes the addresses into the published copy, from the list the
pages themselves are made from (``corner_pages.every``); the maps' template knows nothing
of them, so a map drawn on its own, as a report's is, has no link, and a page that comes
or goes needs no map drawn again.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any

SAY = "See this corner’s page"
LABEL = "See the page for {name}"

# A map stands for a corner by its place to five decimals (``at``), and where two corners
# share that it moves one, with the place each had to six decimals in ``SIX``. The table
# has all six, so that the link is that corner's and no neighbour's. The crashes'
# intersection can be off by one in the last decimal, hence the small allowance.
#
# The corner is the card's, the pop-up's or its mark's own, or that of its link to the
# intersection's crashes (``see``). A diamond's pop-up (``kindPop``) names its corner by its
# number among ``KINDS``, and a changed corner with no crash on this map (``chPop``) only by
# where its ring is: both say what they are in a ``.pm``. The map moves a diamond
# with its corner's circle, but a ring gives the place the corner had (``own``). A single crash has none, and no link. The link comes
# after a card's buttons, or last in any other pop-up, each time the words are drawn.
HOOK = (
    "<style>.cpg a{display:inline-flex;align-items:center;min-height:44px;font-weight:600}"
    ".card .cpg{margin:-4px 0 4px}.cpg{margin:2px 0 0}@media print{.cpg{display:none}}</style>"
    "<script>(()=>{const T=%s,F={},near=(p,q,d)=>Math.abs(p[0]-q[0])<d&&Math.abs(p[1]-q[1])<d,"
    "nums=k=>k.split(',').map(Number),five=k=>nums(k).map(x=>x.toFixed(5)).join();"
    "for(const k in T.at){const f=five(k);F[f]=f in F?null:k;}"
    "const find=(key,own)=>{const p=nums(key),k5=five(key),six=!own&&typeof SIX!=='undefined'&&SIX.get(k5),"
    "k=own?p.map(x=>x.toFixed(6)).join():six;if(k&&T.at[k])return T.at[k];"
    "const f=F[k5];return f&&near(nums(f),six?nums(six):p,own||six?2.5e-6:6e-6)?T.at[f]:'';},"
    "keyOf=(p,n)=>{const s=p._source,o=s&&s.of,c=n.querySelector('.card'),a=n.querySelector('a[data-see]'),"
    "d=n.querySelector('a[data-kind]'),k=d&&typeof KINDS!=='undefined'&&KINDS.find(k=>k.c===+d.dataset.kind),"
    "w=n.querySelector('.pm')&&s&&s.getLatLng&&s.getLatLng();"
    "return c?c.dataset.card:p.options.corner||s&&s.corner||"
    "(o&&typeof SITE!=='undefined'&&SITE[o.i]===o?at(o.lat,o.lon):a?a.dataset.see:k?k.lat+','+k.lon:w?w.lat+','+w.lng:'');},"
    "put=p=>{const n=p._contentNode;return n?[worth(n),link(p,n)].some(Boolean):false;},"
    # What is worth looking at, on a listed corner's card, for the list the card is of.
    "worth=n=>{const c=n.querySelector('.card'),w=c&&n.querySelector('.cwhere'),l=w&&/^\\s*(Stand-out|Risky),/.exec(w.textContent),"
    "six=l&&typeof SIX!=='undefined'&&SIX.get(c.dataset.card),h=six&&(T.look[l[1]==='Risky'?'risk':'unusual']||{})[six];"
    "if(!h||n.querySelector('.wl'))return false;const q=document.createElement('p'),stu=n.querySelector('.stu'),"
    "most=[...c.children].find(x=>x.tagName==='P'&&/^Most common:/.test(x.textContent));"
    "q.className='wl';q.innerHTML=h;if(most)most.after(q);else if(stu)stu.before(q);else c.append(q);return true;},"
    "link=(p,n)=>{if(n.querySelector('.cpg'))return false;const key=keyOf(p,n),to=key&&find(key,!!n.querySelector('.pm')&&!n.querySelector('a[data-kind]'));if(!to)return false;"
    "const l=document.createElement('div'),a=document.createElement('a'),go=n.querySelector('.card .go'),"
    "name=(n.querySelector('.cn')||n.querySelector('b')||{}).textContent;"
    "l.className='cpg';a.href=to;a.textContent=T.say;if(name)a.setAttribute('aria-label',T.label.replace('{name}',()=>name));"
    "l.append(a);if(go)go.after(l);else n.append(l);return true;},"
    # The pop-up is laid out again once its opening is done, as it is now a line taller.
    "see=p=>{if(!p._cpg){p._cpg=1;p.on('contentupdate',()=>put(p));}"
    "if(put(p))setTimeout(()=>{try{if(p._map)p.update();}catch(e){}});};"
    "map.on('popupopen',e=>see(e.popup));if(map._popup&&map._popup._map)see(map._popup);})();</script>"
)


def table(corners: Iterable[Mapping[str, Any]], folder: str) -> dict[str, str]:
    """Each corner's page (``folder``/its ``slug``), by its place to six decimals. The first
    of two at one place keeps it, as for the city page's links (``corner_pages.by_place``)."""
    found: dict[str, str] = {}
    for corner in corners:
        place = f"{corner['lat']:.6f},{corner['lon']:.6f}"
        found.setdefault(place, f"{folder}/{corner['slug']}/index.html")
    return found


def add(
    crash_map: Path,
    pages: Mapping[str, str],
    look: Mapping[str, Mapping[str, str]] = MappingProxyType({}),
) -> int:
    """Give a published crash map the links to ``pages`` (``table``); returns how many it
    holds. ``look``: for each of the map's lists ("unusual", "risk"), what the city page says
    is worth looking at (HTML) by a corner's place to six decimals (``build.worth_looking``),
    a line on its card. The page is left as it was for a city with none, or a map drawn before the cards."""
    text = crash_map.read_text()
    if not (pages or any(look.values())) or "function cornerCard(" not in text:
        return 0
    end = text.rfind("</body>")
    if end < 0:
        raise ValueError(f"{crash_map}: no </body> to add the corner pages' links before")
    # "</" would end the script early, wherever a name brought it.
    held = json.dumps(
        {"say": SAY, "label": LABEL, "at": pages, "look": {k: dict(v) for k, v in look.items()}},
        ensure_ascii=False,
    )
    crash_map.write_text(text[:end] + HOOK % held.replace("</", "<\\/") + text[end:])
    return len(pages)
