"""The crash maps' links to the corners' own pages (``site/corner_links.py``), from made-up
corners."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from bike_safety_ca.site import corner_links, corner_pages, upload

NODE = shutil.which("node")
A = {"name": "A / B", "lat": 34.05, "lon": -118.05, "slug": "a-b"}
C = {"name": "C / D", "lat": 34.060004, "lon": -118.04, "slug": "c-d"}
CARDS = "<script>function cornerCard(){}</script>"
PAGES = corner_links.table([A, C], corner_pages.FOLDER)

# Just enough of a page and of Leaflet for the script: a pop-up whose words are drawn again
# on each ``contentupdate``, over a small stand-in for the elements it looks up.
STAND_IN = """
const made=[],el=tag=>({tag,kids:[],attrs:{},append(...x){this.kids.push(...x);},setAttribute(k,v){this.attrs[k]=v;}});
global.document={createElement:el};
const at=(la,lo)=>la.toFixed(5)+","+lo.toFixed(5),SITE=[{i:0,lat:34.05,lon:-118.05}],KINDS=[{c:1,lat:34.05,lon:-118.05},{c:2,lat:34.07,lon:-118.05}];
const words=(card,see,name,kind,pm)=>{const n=el("n");n.link=null;n.last=null;
 const go={after(l){n.link=l;n.last="go";}};
 n.append=l=>{n.link=l;n.last="end";};
 n.querySelector=q=>({".cpg":n.link,".card":card?{dataset:{card}}:null,"a[data-see]":see?{dataset:{see}}:null,"a[data-kind]":kind?{dataset:{kind}}:null,".pm":pm||null,
  ".card .go":card?go:null,".cn":card?{textContent:name}:null,"b":{textContent:name}})[q];return n;};
const popup=(o)=>({options:{},_source:o.source,_map:1,_contentNode:words(o.card,o.see,o.name||"A / B",o.kind,o.pm),on(e,f){this.f=f;},update(){this.laid=1;},...(o.corner?{options:{corner:o.corner}}:{})});
const map={on(e,f){this.open=f;}};
const said=p=>{const l=p._contentNode.link;return l?[l.kids[0].href,l.kids[0].textContent,l.kids[0].attrs["aria-label"],p._contentNode.last]:null;};
"""


def _run(tmp_path: Path, then: str, before: str = "", pages: dict[str, str] = PAGES) -> Any:
    page = tmp_path / "crash-map.html"
    page.write_text(f"<html><body>{CARDS}</body></html>")
    assert corner_links.add(page, pages) == len(pages)
    script = page.read_text().split("<script>")[-1].split("</script>")[0]
    assert NODE
    done = subprocess.run(
        [NODE, "-e", STAND_IN + before + script + then], capture_output=True, text=True, check=True
    )
    return json.loads(done.stdout)


@pytest.mark.skipif(NODE is None, reason="needs node")
@pytest.mark.parametrize(
    ("popup", "found"),
    [
        ('{card:"34.05000,-118.05000"}', ["a-b", "go"]),  # a listed corner's card
        ('{corner:"34.06000,-118.04000",name:"C / D"}', ["c-d", "end"]),  # opened by an address
        ("{source:{of:SITE[0]}}", ["a-b", "end"]),  # an intersection's crashes
        ('{see:"34.050000,-118.050000"}', ["a-b", "end"]),  # a changed corner's ring
        ('{kind:"1",pm:1,source:{}}', ["a-b", "end"]),  # one kind of crash: a diamond
        ('{kind:"2",pm:1,source:{}}', None),  # a diamond at a corner with no page
        # A changed corner with no crash on this map, and a crash's own dot at a corner.
        ("{pm:1,source:{getLatLng:()=>({lat:34.05,lng:-118.05})}}", ["a-b", "end"]),
        ("{source:{getLatLng:()=>({lat:34.05,lng:-118.05})}}", None),
        ("{source:{of:{i:0,lat:34.05,lon:-118.05}}}", None),  # one crash there
        ('{card:"34.07000,-118.05000"}', None),  # a corner with no page
        ("{}", None),
    ],
)
def test_a_corner_s_pop_up_links_to_its_page(
    tmp_path: Path, popup: str, found: list[str] | None
) -> None:
    said = _run(
        tmp_path,
        f"const p=popup({popup});map.open({{popup:p}});console.log(JSON.stringify(said(p)));",
    )
    if found is None:
        assert said is None
        return
    slug, where = found
    name = {"a-b": "A / B", "c-d": "C / D"}[slug]
    assert said == [
        f"corner/{slug}/index.html",
        corner_links.SAY,
        f"See the page for {name}",
        where,
    ]


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_the_link_comes_back_when_the_words_are_drawn_again(tmp_path: Path) -> None:
    """The card switched to other words, and a pop-up open before the script ran."""
    said = _run(
        tmp_path,
        'const p=map._popup,first=said(p);p._contentNode=words("34.06000,-118.04000","","C / D");p.f();p.f();'
        "console.log(JSON.stringify([first[0],said(p)[0]]));",
        'map._popup=popup({card:"34.05000,-118.05000"});',
    )
    assert said == ["corner/a-b/index.html", "corner/c-d/index.html"]


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_neighbour_at_the_same_five_decimals_never_gets_the_link(tmp_path: Path) -> None:
    """The map's own six decimals (``SIX``) tell two corners a metre apart from each other;
    an intersection off by one in the last is still the corner."""
    said = _run(
        tmp_path,
        "console.log(JSON.stringify(['34.05000,-118.05000','34.06000,-118.04000','34.06000,-118.03999'].map(card=>{"
        "const p=popup({card});map.open({popup:p});return !!said(p);})));",
        "const SIX=new Map([['34.05000,-118.05000','34.050001,-118.050000'],"
        "['34.06000,-118.04000','34.059996,-118.040000'],['34.06000,-118.03999','34.060004,-118.040000']]);",
    )
    assert said == [True, False, True]


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_ring_or_diamond_at_a_shared_place_links_to_its_own_page(tmp_path: Path) -> None:
    """The map moves a listed corner's circle and diamond off its neighbour's place, but not
    its ring, which gives the place it had; both corners have a page here."""
    first = C | {"name": "G / H", "lat": 34.059996, "slug": "g-h"}
    found = _run(
        tmp_path,
        "const pop=o=>{const p=popup({pm:1,...o});map.open({popup:p});return (said(p)||[''])[0];};"
        "console.log(JSON.stringify([[34.060004,34.059996,34.060001].map(lat=>["
        "pop({source:{getLatLng:()=>({lat,lng:-118.04})}}),pop({see:lat+',-118.04'})]),"
        "[[34.059996,-118.04],[34.060004,-118.03999]].map(([lat,lon])=>"
        "(Object.assign(KINDS[0],{lat,lon}),pop({kind:'1',source:{}}))),"
        "['34.06000,-118.04000','34.06000,-118.03999'].map(card=>pop({card,pm:0}))]));",
        "const SIX=new Map([['34.06000,-118.04000','34.059996,-118.040000'],"
        "['34.06000,-118.03999','34.060004,-118.040000']]);",
        corner_links.table([A, C, first], corner_pages.FOLDER),
    )
    c, g = "corner/c-d/index.html", "corner/g-h/index.html"
    assert found == [[[c, c], [g, g], ["", ""]], [g, c], [g, c]]


def test_a_map_with_no_pages_is_left_alone(tmp_path: Path) -> None:
    page = tmp_path / "crash-map.html"
    for held, pages in ((f"<body>{CARDS}</body>", {}), ("<body>an old map</body>", PAGES)):
        page.write_text(held)
        assert corner_links.add(page, pages) == 0
        assert page.read_text() == held
    page.write_text(CARDS)
    with pytest.raises(ValueError, match="no </body>"):
        corner_links.add(page, PAGES)


def test_the_upload_copy_has_the_short_addresses(tmp_path: Path) -> None:
    page = tmp_path / "crash-map.html"
    page.write_text(f"<html><body>{CARDS}</body></html>")
    corner_links.add(page, PAGES)
    links = upload.Links("town", {"town/corner/a-b/index.html", "town/corner/c-d/index.html"}, {})
    text = links.page(page.read_text())
    assert '"corner/a-b/"' in text and "index.html" not in text


def test_two_corners_at_one_place_keep_the_first() -> None:
    assert corner_links.table([A, A | {"slug": "other"}], "corner") == {
        "34.050000,-118.050000": "corner/a-b/index.html"
    }


@pytest.mark.skipif(NODE is None, reason="needs node")
def test_a_card_says_what_is_worth_looking_at_for_its_own_list(tmp_path: Path) -> None:
    """Under "Most common", or ahead of the students' line with none; once, and drawn again
    with the card; nothing for a corner off the list or with no suggestion; no page needed."""
    page = tmp_path / "crash-map.html"
    page.write_text(f"<html><body>{CARDS}</body></html>")
    place = "34.050000,-118.050000"
    look = {"unusual": {place: "<b>Worth</b> odd"}, "risk": {place: "risky </script>"}}
    assert corner_links.add(page, {}, look) == 0
    assert "risky <\\/script>" in page.read_text()
    script = page.read_text().split("<script>")[-1].split("</script>")[0]
    run = """
    const SIX=new Map([["34.05000,-118.05000","34.050000,-118.050000"]]);
    const card=(tag,most,key="34.05000,-118.05000")=>{const put=[];let wl=null;
      const c={dataset:{card:key},children:[{tagName:"H3",textContent:"Most common: no"},
        ...(most?[{tagName:"P",textContent:"Most common: x",after(q){wl=q;put.push("most",q.innerHTML);}}]:[])]};
      const n={append(){},querySelector:q=>({".card":c,".cwhere":{textContent:tag},".wl":wl,
        ".stu":{before(q){wl=q;put.push("stu",q.innerHTML);}}})[q]||null};
      const p={options:{},_map:1,_contentNode:n,on(e,f){this.f=f;},update(){}};
      map.open({popup:p});p.f();return put;};
    """
    then = """console.log(JSON.stringify([card("Stand-out, #1 of 3",1),card("Risky, #2 of 3",0),
      card("Not on the Risky list",1),card("Stand-out, #1 of 3",1,"34.06000,-118.05000")]));"""
    assert NODE
    done = subprocess.run(
        [NODE, "-e", STAND_IN + run + script + then], capture_output=True, text=True, check=True
    )
    odd, risky, *none = json.loads(done.stdout)
    assert odd == ["most", "<b>Worth</b> odd"] and risky == ["stu", "risky </script>"]
    assert none == [[], []]
