"""Retake the pictures in site/how-to.md and the README's of the demo map: made-up crashes.

    uv run --locked python scripts/guide_screenshots.py [--routes SITE]

Needs Chrome or Chromium. It builds the demo city's tables, its ranking, its crash
map and a one-city site in a temporary folder, and photographs them into
``site/images/how-to/``. No crash record is read: the demo invents every crash, the
map says so in a band across its top, and the pictures of the city's page carry the
same words. Run it again after the city page or the crash map changes, look at the
pictures, check the corner and the figures the guide quotes from them (printed at
the end), and commit them.

The README's two pictures (``docs/images/``) are of the demo map committed in
``docs/demo/``: rebuild that first when the map has changed (``docs/demo/README.md``).

The route maps are walkbike-routes' and have no demo here, so their two pictures are
of a published route page (a decision in #72): with ``--routes``, the school page
``ROUTE_PAGE`` of a site already built with the real config. Without it they are left
as they are.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import pandas as pd
from PIL import Image, ImageChops

from bike_safety_ca.report import ranking
from bike_safety_ca.site import build as site

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "demo_claremont.yaml"
IMAGES = ROOT / "site" / "images" / "how-to"
# The README's pictures, and the map they are of: the whole city, and one corner close up.
README_IMAGES = ROOT / "docs" / "images"
README_MAP = ROOT / "docs" / "demo" / "crash_movement_map.html"
README_CORNER = "#34.12873,-117.70672,19"

# The one-city site the pictures are taken from. Its summary tables carry the name of
# the demo's real street map; the page is headed "Demo city".
SITE = """\
title: Bike safety in a demo city
intro: A demo city with real streets and made-up crashes.
counties:
  - {id: demo-county, name: Demo County}
cities:
  - {id: demo, name: Demo city, county: demo-county, folder: out, files: demo, summary: claremont}
"""
# Said in the pictures of the city's page; the crash map has its own band.
MADE_UP = "Demo city: real streets, made-up crashes. No crash, count or rank here is real."
# What the demo's crash map says of itself. Without it nothing is photographed.
SYNTHETIC = "Synthetic data"

# Window widths: the crash map, and a page of the site (its column is 50rem wide).
WIDE, PAGE = 1100, 860
# How much of the crash map's window its bars take at that width: the site's bar, the
# band saying the crashes are made up, and the two rows of controls.
BARS = 172

# Runs once the page has drawn.
RUN = "window.addEventListener('load',()=>setTimeout(()=>{%s},1500));"
# A pop-up is photographed whole, not part-way through fading in.
STILL = ".leaflet-popup{opacity:1!important;transition:none!important}"
# A page of the site with only the parts of <main> from one of its blocks to another, under
# the words that its crashes are made up.
PART = """
const main=document.querySelector("main"),kids=[...main.children];
const at=what=>kids.findIndex(k=>k.matches(what));
const first=%(first)s,last=%(last)s;
kids.forEach((k,i)=>{if(i<first||i>=last)k.remove();});
document.querySelector("footer").remove();
const note=document.createElement("p");note.textContent=%(words)s;
note.style.cssText="background:#fdf0c4;padding:.4rem .8rem;font-weight:700;font-size:.9rem";
main.prepend(note);
"""
# The crash map: open the pop-up of the intersection's circle nearest a place (``of`` is
# what a mark on the map stands for). With no such circle the picture is of these words and
# no map, so that a pop-up lost to a change in the map is not missed.
POPUP = """
let best=null,far=1e9;
map.eachLayer(l=>{if(l.of&&l.getLatLng&&l.getPopup&&l.getPopup()){
const d=map.distance(l.getLatLng(),[%(lat)s,%(lon)s]);if(d<far){far=d;best=l;}}});
if(best)best.openPopup();else document.body.textContent="No circle with a pop-up here.";
"""
# The crash map with only the map under its bars, for a close look at one corner.
# A window this narrow gets the page's narrow layout, where the map is part of a screen
# tall and the page scrolls: the map is given the rest of the window instead.
CLOSE = (
    'document.querySelector("header").style.display="none";'
    'document.getElementById("panel").style.display="none";'
    'const m_=document.getElementById("map");'
    # In the window's own unit: Chrome lays the page out again, taller, for the picture.
    'm_.style.height="calc(100vh - "+m_.getBoundingClientRect().top+"px)";map.invalidateSize();'
)
# The crash map without its choice of background, which lies over the map on a wide screen
# and, in a page opened from a file as here, has a note that the site's visitors never see.
CLEAR = 'document.querySelector(".leaflet-control-layers").style.display="none";'
# The crash map: a box round the three view buttons.
BOX = (
    'document.getElementById("seg").style.cssText+=";outline:3px solid #c0392b;outline-offset:3px";'
)


# The route pictures: one school's page of a published route study, under a built site.
ROUTE_PAGE = Path("berkeley") / "routes-berkeley-schools" / "berkeley-high.html"
# The route page: a box round the layer the guide names, and, for the second picture,
# that layer ticked so that the map and the panel show its places.
ROUTE_LAYER = 'const c_=document.getElementById("showexposure");'
# The layers' panel opens from its Layers button (closed at first since walkbike-routes'
# bsc#223), so the first picture opens it before boxing the layer.
ROUTE_BOX = ROUTE_LAYER + (
    'if(!document.querySelector(".lbox").classList.contains("open"))'
    'document.getElementById("laybtn").click();'
    'c_.closest("label").style.cssText+=";outline:3px solid #c0392b;outline-offset:2px";'
)
# With the layer on, the map is shown clear of the layers box and the key, and the
# panel beside it starts at its lists of places along streets and at crossings.
ROUTE_ON = ROUTE_LAYER + (
    "if(!c_.checked)c_.click();"
    'document.querySelector(".lbox").style.display="none";'
    'document.querySelectorAll("#map details").forEach(d=>{d.open=false;});'
    'const p_=document.getElementById("panel"),l_=document.getElementById("lists");'
    "p_.scrollTop+=l_.getBoundingClientRect().top-p_.getBoundingClientRect().top;"
)


def run(module: str, *args: object) -> None:
    """One of the package's commands, as the command line runs it."""
    subprocess.run(
        [sys.executable, "-m", f"bike_safety_ca.{module}", *(str(a) for a in args)],
        check=True,
        cwd=ROOT,
        capture_output=True,
    )


def walking_config(work: Path) -> Path:
    """The demo city's settings with walking on, which adds made-up pedestrian crashes."""
    path = work / "demo.yaml"
    text = CONFIG.read_text().replace("../demo/", f"{ROOT}/demo/")
    path.write_text(f"{text}\nwalking: true\n")
    return path


def part(first: str, last: str) -> str:
    return PART % {"first": first, "last": last, "words": json.dumps(MADE_UP)}


def shot(
    page: Path,
    name: str,
    size: tuple[int, int],
    view: str = "",
    script: str = "",
    trim: bool = False,
    folder: Path | None = None,
) -> None:
    """Photograph ``page`` at ``view`` after ``script`` has run in it; ``trim`` cuts the
    white below the last thing on a page."""
    copy = page.with_name(f".{page.stem}-shot.html")  # beside the page, so its files are found
    before, end, after = page.read_text().rpartition("</body>")
    copy.write_text(f"{before}<style>{STILL}</style><script>{RUN % script}</script>{end}{after}")
    target = (folder or IMAGES) / f"{name}.png"
    try:
        if not site.thumbnail(copy, target, view, f"{size[0]},{size[1]}"):
            raise SystemExit("no Chrome or Chromium found")
    finally:
        copy.unlink()
    picture = Image.open(target).convert("RGB")
    if trim:
        white = Image.new("RGB", picture.size, "white")
        box = ImageChops.difference(picture, white).getbbox()
        if box:
            picture = picture.crop((0, 0, picture.width, min(picture.height, box[3] + 16)))
    picture.quantize(256).save(target, optimize=True)
    print(f"wrote {target.relative_to(ROOT)} ({picture.width}x{picture.height})")


def example(table: Path, crash_map: str) -> tuple[pd.Series, str, int]:
    """The guide's corner: of the corners with unusually many crashes that the city's
    page lists, the one where the most crashes share a collision pattern; with that
    pattern and how many crashes share it."""
    listed = ranking.unusual(table)
    found = site.MAP_DATA.search(crash_map)
    if listed is None or listed.empty or found is None:
        raise SystemExit("the demo city has no corner with unusually many crashes to show")
    rows, _ = json.JSONDecoder().raw_decode(crash_map, found.end())
    best: tuple[pd.Series, str, int] | None = None
    for _, corner in listed.head(site.TOP).iterrows():
        patterns = Counter(r["pk"] for r in rows if r.get("si") == int(corner.intersection))
        if patterns:
            pattern, count = patterns.most_common(1)[0]
            if best is None or count > best[2]:
                best = (corner, pattern, count)
    if best is None:
        raise SystemExit("none of the listed corners has a crash on the map")
    return best


def route_pictures(built: Path) -> None:
    """The route map pictures, from ``ROUTE_PAGE`` under the built site ``built``."""
    page = built / ROUTE_PAGE
    if not page.is_file():
        raise SystemExit(f"no route page at {page}: build the site with the real config first")
    shot(page, "route-layers", (WIDE, 800), "", ROUTE_BOX)
    shot(page, "route-danger", (WIDE, 800), "", ROUTE_ON)


def readme_pictures() -> None:
    """The README's pictures of the committed demo map."""
    if SYNTHETIC not in README_MAP.read_text():
        raise SystemExit(f"{README_MAP} does not say its crashes are made up")
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / README_MAP.name
        page.write_text(README_MAP.read_text())
        shot(page, "demo_crash_map", (1400, 900), folder=README_IMAGES)
        shot(page, "demo_collision_diagram", (1400, 820), README_CORNER, folder=README_IMAGES)


def site_pictures(www: Path, table: Path) -> None:
    """The guide's pictures of the demo city's pages in the built site ``www``."""
    city, crash_map = www / "demo" / "index.html", www / "demo" / "crash-map.html"
    text = crash_map.read_text()
    if SYNTHETIC not in text:
        raise SystemExit("the crash map does not say its crashes are made up")
    corner, pattern, count = example(table, text)
    lat, lon = float(corner.latitude), float(corner.longitude)

    IMAGES.mkdir(parents=True, exist_ok=True)
    # The page's first screen, cut under the second row of its list; then its block of the
    # two lists alone.
    lists = 'at(".toplists")'
    shot(city, "city-page", (PAGE, 1560), script=part("0", f"{lists}+1"))
    shot(city, "two-lists", (PAGE, 2000), script=part(lists, f"{lists}+1"), trim=True)
    shot(crash_map, "crash-map", (WIDE, 800), script=CLEAR)
    # The corner sits below the middle, so that its pop-up is all in the picture.
    popup = POPUP % {"lat": lat, "lon": lon}
    shot(crash_map, "corner", (WIDE, 640), f"#{lat + 0.0007:.5f},{lon:.5f},16", popup)
    # Narrower than the guide's column, so the diagrams are shown at their full size;
    # the corner sits clear of the map's own boxes at the top and the bottom.
    shot(crash_map, "diagrams", (560, 540), f"#{lat - 0.00006:.5f},{lon + 0.00012:.5f},19", CLOSE)
    # The controls as the page opens: the filters wait behind their button.
    shot(crash_map, "show-controls", (WIDE, BARS), "", BOX)
    shot(crash_map, "risk", (WIDE, 800), "?view=risk", CLEAR)
    # The corner's number in the list is its number on the map (``unOf`` in the page).
    opened = f"unOf.get({int(corner.name) + 1}).openPopup();"
    # The corner sits below the middle, so that its pop-up is all in the picture.
    shot(
        crash_map,
        "unusual",
        (WIDE, 800),
        f"?view=unusual#{lat - 0.004:.5f},{lon:.5f},13",
        opened,
    )

    print(f"\nThe guide's corner: {corner.streets}")
    print(f"  on the page: {ranking.stands_out(corner)}")
    print(f"  on the map: {count} of its crashes are: {pattern}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--routes", type=Path, help="a site built with the real config")
    routes = parser.parse_args().routes
    if routes:
        route_pictures(routes)
    readme_pictures()
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        tables, out = work / "data" / "processed", work / "out"
        table = out / "ranking" / "intersection_ranking.csv"
        on_foot = out / "ranking" / "intersection_ranking_walking.csv"
        config = walking_config(work)
        places = ("--config", config, "--crashes", tables / "crashes", "--processed", tables)
        run("demo", "--config", config, "--out", work / "data")
        run("model", *places, "--no-neighbours", "--out", out / "ranking")
        run("model", *places, "--no-neighbours", "--walking", "--out", out / "ranking")
        # Before the maps: the biking one's Streets to study comes from this table.
        run("checks.corridors", *places, "--out", out / "corridors")
        run("report", *places, "--out", out, "--ranking", table, "--other-ranking", on_foot)
        run(
            *("report", "map", "--walking", *places, "--out", out),
            *("--ranking", on_foot, "--other-ranking", table),
        )
        (work / "cities.yaml").write_text(SITE)
        # A stand-in guide, so that the pages' bar has its "How to use" link.
        (work / "how-to.md").write_text("# How to use this site\n")
        www = work / "www"
        site.build(site.load(work / "cities.yaml", work), www)
        site_pictures(www, table)


if __name__ == "__main__":
    main()
