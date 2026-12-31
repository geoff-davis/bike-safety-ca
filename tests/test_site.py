"""The public site's build, on made-up outputs (no real records)."""

from __future__ import annotations

import html
import json
import os
import random
import re
import shutil
import subprocess
import types
from collections.abc import Callable, Sequence
from importlib import resources
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

import pandas as pd
import pytest
import yaml

from bike_safety_ca.hospital import charts, pdf
from bike_safety_ca.report import ranking
from bike_safety_ca.site import build as site
from bike_safety_ca.site import city_report, findings_deck, share

CONFIG = """
title: Bike safety in Exampleton
intro: Made-up figures for a test.
state_reports: [out/hospital/hospital_profile_california]
counties:
  - {id: example, name: Example County, hospital: out/hospital/hospital_example}
  - {id: other, name: Other County}
cities:
  - {id: exampleton, name: Exampleton, county: example, folder: out/exampleton,
     files: exampleton, summary: exampleton, routes: [routes/exampleton/site],
     config: exampleton.yaml}
  - {id: plainville, name: Plainville, county: other, folder: out/plainville,
     files: plainville, summary: plainville}
"""

ROUTES = {
    "version": 1,
    "study": "Exampleton schools",
    "city": "Exampleton",
    "draft": True,
    "synthetic": False,
    "priority": [
        {"where": "Elm Street / Oak Avenue", "why": "busy crossing", "people": 120, "mode": "walk"}
    ],
    "credits": ["Exampleton Public Works, sidewalks"],
    "files": {"map": "map.html"},
}


def _home(up: str) -> str:
    """The Home step of a page's bar, with the site's mark, from a page ``up`` below the root."""
    return (
        f'<img src="{up}favicon.svg" alt="" width="20" height="20"'
        ' style="vertical-align:-4px;margin-right:.35rem">Home'
    )


def _outputs(root: Path, routes: dict[str, object] | None = None) -> Path:
    """Made-up output folders for two cities, a county report and a state report."""
    for city in ("exampleton", "plainville"):
        folder = root / "out" / city
        (folder / "summary").mkdir(parents=True)
        if city == "exampleton":  # files renamed with the city's prefix
            (folder / f"{city}-crash-map.html").write_text("<html><body>map</body></html>")
            for name in ("city", "corner-1", "old_town", "night", "corner-9"):
                (folder / f"{city}-{name}.pdf").write_bytes(b"%PDF-1.4")
        else:  # files as `report map --pdf` names them
            (folder / "crash_movement_map.html").write_text("<html><body>map</body></html>")
            for name in (
                "city",
                "predicted_risk",
                "unusual_corners",
                "unusual_list",
                "corner-1",
                "corner-12",
            ):
                (folder / f"{name}.pdf").write_bytes(b"%PDF-1.4")
            (folder / "top_corners.html").write_text("not for the site")
        (folder / "model.log").write_text("not for the site")
        pd.DataFrame(
            {
                "year": ["2020", "2021", "All years"],
                "Cyclist 18 or under": [1, 2, 3],
                "Cyclist over 18": [4, 5, 9],
                "Cyclist, age not recorded": [0, 1, 1],
                "Motor vehicles only": [10, 10, 20],
            }
        ).to_csv(folder / "summary" / f"{city}_crashes_by_year.csv", index=False)
    ranked = root / "out" / "exampleton" / "ranking"
    ranked.mkdir()
    pd.DataFrame(
        {
            "rank": [3, 1],
            "streets": ["Elm Street / Main Street", "Oak Avenue / Main Street"],
            "latitude": [37.0, 37.001],
            "longitude": [-122.0, -122.001],
            "in_city": [True, True],
            "major": ["Arterial", "Arterial"],
            "minor": ["Local", "Collector"],
            "observed_bike_crashes": [2, 3],
            "car_crashes": [5, 6],
            "expected_bike_crashes": [1.5, 2.5],
        }
    ).to_csv(ranked / "intersection_ranking.csv", index=False)
    hospital = root / "out" / "hospital"
    hospital.mkdir()
    (hospital / "hospital_example.md").write_text("# Example County\n\n<!-- chart: yearly -->\n")
    (hospital / "hospital_example.pdf").write_bytes(b"%PDF-1.4")
    (hospital / "hospital_profile_california.html").write_text(
        pdf.page("# California profile\n", {})
    )
    (hospital / "hospital_profile_california.md").write_text("# California profile\n")
    (hospital / "hospital_profile_california.pdf").write_bytes(b"%PDF-1.4")
    export = root / "routes" / "exampleton" / "site"
    export.mkdir(parents=True)
    (export / "site.json").write_text(json.dumps(routes or ROUTES))
    (export / "map.html").write_text("<html>routes</html>")
    (export / "homes.parquet").write_bytes(b"never copied")
    # Only the framings are read from a city's config; corner-9 is not listed, so not
    # published.
    (root / "exampleton.yaml").write_text(
        "city: Exampleton\nprints:\n  - name: city\n"
        "  - {name: corner-1, at: Elm Street / Oak Avenue, zoom: 18}\n"
        "  - {name: old_town, centre: [37.0, -122.0], zoom: 15}\n"
        "  - {name: night, view: risk}\n"
    )
    config = root / "cities.yaml"
    config.write_text(CONFIG)
    return config


def test_the_site_has_a_page_per_city_and_copies_only_named_files(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    built = site.build(site.load(config, tmp_path), out, thumbnails=False)
    files = {p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()}
    assert files == {
        ".bike-safety-site",
        "_headers",  # the site is not public unless cities.yaml says so
        "_redirects",  # the risk map's former address
        "404.html",
        "style.css",
        "search.js",  # the home page's search, and its index
        "city.js",  # the switch between a city page's two lists
        "home.js",  # the home page's map
        "pick.js",  # its menus of cities, and the city lines "Use my location" reads
        "city-lines.json",
        "leaflet/leaflet.js",  # the map library the home page's map draws with
        "leaflet/leaflet.css",
        "leaflet/LEAFLET_LICENSE",
        "search.json",
        "logo.svg",  # the site's mark, and its two renderings for browsers and phones
        "favicon.svg",
        "favicon.ico",
        "apple-touch-icon.png",
        "fonts/public-sans-latin.woff2",  # the site's type, with its licence
        "fonts/public-sans-LICENSE.txt",
        "index.html",
        "credits/index.html",
        "methods/index.html",
        "region/index.html",
        "state/index.html",
        "state/hospital_profile_california.html",
        "state/hospital_profile_california.pdf",
        "county/example/index.html",
        "county/example/example-county-bike-injuries.pdf",
        "exampleton/index.html",
        # A page for each listed corner (corner_pages).
        "exampleton/corner/oak-avenue-main-street/index.html",
        "exampleton/corner/elm-street-main-street/index.html",
        "exampleton/deck/index.html",  # the city's slide deck (site/deck.py)
        "exampleton/crash-map.html",
        "exampleton/exampleton-crash-map.pdf",
        "exampleton/exampleton-corner-1.pdf",
        "exampleton/exampleton-old_town.pdf",
        "exampleton/exampleton-night.pdf",
        "exampleton/routes-exampleton-schools/map.html",
        "plainville/index.html",
        "plainville/deck/index.html",
        "deck/index.html",
        "plainville/crash-map.html",
        "plainville/plainville-crash-map.pdf",
        "plainville/plainville-risky-intersections-map.pdf",
        "plainville/plainville-stand-out-corners-map.pdf",
        "plainville/plainville-stand-out-corners-list.pdf",
        "plainville/plainville-corner-1.pdf",
        "plainville/plainville-corner-12.pdf",
    }  # no logs, tables or parquet files
    assert 'href="deck/index.html"' in (out / "index.html").read_text()
    assert len(built) == 15  # the seven city, county and state pages, the cities side by side,
    # methods, 404.html, each city's slide deck and the site's, and Exampleton's two corner pages
    # Each print's former address goes on to the name that says what it is (December
    # 2026); the risk map was also published as "predicted risk" before that.
    assert (out / "_redirects").read_text() == (
        "/exampleton/exampleton-city.pdf /exampleton/exampleton-crash-map.pdf 301\n"
        "/plainville/plainville-city.pdf /plainville/plainville-crash-map.pdf 301\n"
        "/plainville/plainville-risky-intersections.pdf"
        " /plainville/plainville-risky-intersections-map.pdf 301\n"
        "/plainville/plainville-predicted-risk.pdf"
        " /plainville/plainville-risky-intersections-map.pdf 301\n"
        "/plainville/plainville-unusual-corners.pdf"
        " /plainville/plainville-stand-out-corners-map.pdf 301\n"
        "/plainville/plainville-unusual-corners-list.pdf"
        " /plainville/plainville-stand-out-corners-list.pdf 301\n"
        "/county/example/report.pdf /county/example/example-county-bike-injuries.pdf 301\n"
    )
    city = (out / "exampleton" / "index.html").read_text()
    # The city's figures in one sentence under the title (Geoff, 2026-12-22).
    assert (
        '<p class="lead">Police recorded <b>13</b> bike injury crashes from 2020 to 2021.'
        " <b>3</b> involved a cyclist 18 or under.</p>"
    ) in city
    # The crash map's button is in its own section alone, not a second time above the list
    # of sections; the briefing's is there only where one is built.
    assert "lead-actions" not in city
    assert city.count("Open the crash map</a>") == 1
    assert city.index('<h2 id="crashes">') < city.index('<p class="buttons map-buttons">')
    # Under each section below the list of sections, the way back to it (#313), styled by
    # a class of its own: a reading page's "back" link keeps its own rules (CA-01).
    assert city.count(site.BACK) == 4 and 'class="to-sections"' in site.BACK
    style = (Path(site.__file__).parent / "style.css").read_text()
    assert "\np.to-sections { display: none; }" in style
    # The reading pages' own rule is the only one for p.back, as before.
    assert style.count("p.back") == style.count("main.page:has(> .rail) p.back") == 1
    for section, after in (("crashes", "routes"), ("routes", "hospital")):
        body = city[city.index(f'<h2 id="{section}">') : city.index(f'<h2 id="{after}">')]
        assert body.count(site.BACK) == 1
    # Corners in the ranking's order, numbered as the city's own ranks.
    assert city.index("Oak Avenue / Main Street") < city.index("Elm Street / Main Street")
    # The top corner leads the model section's table, not the summary; full reasons
    # are folded.
    assert "Highest predicted risk" not in city
    assert (
        '<tbody><tr><td class="n" data-label="Rank">1</td><td data-label="Intersection">Oak Avenue / Main Street'
        "</td>" in city
    )
    assert (
        '<td class="why" data-label="Why here"><b class="why-label">Why here:</b> A main road'
        " meets a connecting street. Recorded in the years used: 3 bike crashes and 6 car-only"
        ' crashes.<span class="tags"><a class="sub corner-page"'
        ' href="corner/oak-avenue-main-street/index.html">Page for this intersection</a></span>'
        "</td>" in city
    )
    # What the model saw is said in the list, once, and the road words under it (#227).
    assert "and why</h3>" not in city
    assert f'<p class="caveat">{ranking.ROADS_GLOSS}</p>' in city
    assert city.count(ranking.ROADS_GLOSS) == 1
    assert f'<h2 id="model">{site._icon("model", 22)}Risky intersections</h2>' in city
    assert "predicted risk" not in city
    # The city's own sections come first, its list of intersections before them all; the
    # county hospital figures, which link away from the page, after them (the UX review of
    # 2026-12-06 moved them down).
    order = ["model", "crashes", "routes", "hospital"]
    at = [city.index(f'<h2 id="{section}">') for section in order]
    assert at == sorted(at)
    nav = city.index('<nav class="on-page" id="sections"')
    assert city.index('class="deck-card"') < nav < at[0]  # both ahead of the lists
    buttons = city[nav : city.index("</nav>", nav)]
    assert re.findall(r'href="#([^"]+)"', buttons) == [
        "model",
        "crashes",
        "routes",
        "hospital",
        "meeting",
    ]
    assert "Ranked corner" not in city  # saved framings are named by place
    assert "Elm Street / Oak Avenue" in city and '<span class="draft">Draft</span>' in city
    assert "Sources for this study" in city and "Exampleton Public Works, sidewalks" in city
    # What to take to a meeting is one section, last: what to print, then how to credit.
    meeting = city[city.index('<h2 id="meeting">Take it to a meeting</h2>') :]
    assert "briefing" not in meeting and "report/index.html" not in meeting  # none built
    assert city.index('<h2 id="hospital"') < city.index('<h2 id="meeting"')
    assert meeting.index('<h3 id="prints">') < meeting.index('<h3 id="cite">Credit this page</h3>')
    credits = (out / "credits" / "index.html").read_text()
    assert (
        "<summary>Exampleton: Exampleton schools (1 source)</summary><ul>"
        "<li>Exampleton Public Works, sidewalks</li>" in credits
    )
    # The site's own sources link to where they are published.
    assert '<a href="https://data.ca.gov/dataset/ccrs">CCRS</a>' in credits
    assert site.CRASH_CREDIT in city
    # Links to the page's sections, each to a heading that is there.
    for section in ("crashes", "routes", "hospital", "meeting", "prints"):
        assert f'href="#{section}"' in city and f'id="{section}"' in city
    # What "draft" means is said once, where the studies start.
    assert city.count("A study marked draft is not final") == 1
    # The config's framings, in its order, labelled from it.
    assert city.index("exampleton-crash-map.pdf") < city.index("exampleton-old_town.pdf")
    # Named by place, not rank, and with its size, under a heading of its own.
    assert re.search(
        r'>Map of Elm Street / Oak Avenue</a> <span class="sub">PDF, [\d,.]+ (KB|MB)</span>', city
    )
    assert '<h3 id="prints">Printable biking maps and lists</h3><ul class="prints">' in city
    assert "Map: old town" in city and "Map: night, risky intersections" in city
    plain = (out / "plainville" / "index.html").read_text()
    # A city with no route study has no routes section, button or clause in its lead.
    assert "Not yet mapped" not in plain and 'id="routes"' not in plain
    # Nor a box saying it is not yet studied, nor any word of routes (#89).
    assert "not yet studied" not in plain.lower() and "nostudy" not in plain
    assert "Walking and cycling routes" not in plain and "route map" not in plain.lower()
    assert 'href="#routes"' not in plain and "walk and bike to school" not in plain
    # Exampleton's one study names no kind of destination, so its routes section
    # says around town and not to school (#195).
    assert (
        "Where people would walk or cycle to places around town" in city
        and "bike to school" not in city
    )
    assert "Where risk is highest" not in plain
    # Corner sheets in number order, under the names the site publishes.
    assert plain.index("plainville-corner-1.pdf") < plain.index("plainville-corner-12.pdf")
    assert "Risky intersections map" in plain
    assert (
        '<a href="plainville-stand-out-corners-map.pdf">More crashes than similar intersections: map</a>'
        ' <span class="sub">PDF, '
    ) in plain
    # Site review 3: these intersections have a printed list, as the risky ones do. The
    # files keep the names they were published under.
    assert (
        '<a href="plainville-stand-out-corners-list.pdf">More crashes than similar intersections: list</a>'
    ) in plain
    assert "county/other" not in plain  # a county with no hospital report gets no link
    home = (out / "index.html").read_text()
    county = (out / "county" / "example" / "index.html").read_text()
    assert home.index("Example County") < home.index("Other County")
    # One table: a heading row for each county, with how many cities it has, then a
    # row for each of its cities. The crash map's link opens the map itself; the others
    # open the matching part of the city's page. Each says what it is on hover.
    assert home.count('<table class="index">') == 1
    # Each county is its own row group, so its heading's scope covers its cities alone.
    # Its hospital figures are not in it (they count residents, not a city's crashes).
    assert home.count('<tbody><tr class="county">') == 2
    assert '<h3>Example County <span class="sub count">· 1 city</span></h3>' in home
    table = home[home.index('<table class="index">') : home.index("</table>")]
    assert "hospital" not in table.lower()
    assert (
        '<td><a href="exampleton/index.html#routes" title="Likely walking and cycling routes'
        ' to schools and other places, and where they meet traffic">Routes</a></td>'
    ) in home
    assert (
        '<td><a href="exampleton/index.html#model" title="The intersections where the crash'
        ' model expects the most bike crashes">Intersections</a></td>'
    ) in home
    assert (
        '<td><a href="exampleton/crash-map.html" title="Every police-recorded bike crash in'
        ' Exampleton, 2020–2021, on a map you can filter">Map</a></td>'
    ) in home
    assert 'href="plainville/index.html#model"' not in home  # no ranking
    plain_row = home[home.index('<a href="plainville/index.html">') :]
    plain_row = plain_row[: plain_row.index("</tr>")]
    # A dash that says what it stands for on hover and to a screen reader; said in full
    # on a phone, where the column headings are not shown (#225).
    for words in ("Intersections not yet ranked", "No routes yet"):
        assert (
            f'<span class="sub none" title="{words}"><span aria-hidden="true">–</span>'
            f'<span class="vh">{words}</span></span>'
        ) in plain_row
    # The index's heading and what it holds, counted, with the way to the hospital
    # figures (one link for a wide screen, one for a phone).
    assert '<h2 id="cities">Cities</h2>' in home and "Cities and counties" not in home
    assert (
        "2 cities, grouped by county. Bike injury crashes police recorded in each city, with"
        " its crash map, for 1 city, risky intersections and, for 1 city, walking and"
        " cycling routes."
    ) in home
    assert home.count('href="#hospital"') == 3  # the picker's fourth answer too
    hospital = home[home.index('<section class="hospital"') : home.index('<h2 id="about">')]
    assert '<h2 id="hospital">' in hospital and "not by city." in hospital
    # California first, then each county with a report; Other County has none.
    assert hospital.index('<a class="pill" href="state/index.html">California</a>') < (
        hospital.index('<a class="pill" href="county/example/index.html">Example County</a>')
    )
    assert "county/other" not in hospital
    assert (
        home.index('<h3>Example County <span class="sub count">')
        # The city's row in the table (the tasks above link its page too, #306).
        < home.index('<th scope="row"><a href="exampleton/index.html">')
        < home.index('<h3>Other County <span class="sub count">')
        < home.index('<section class="hospital"')
    )
    # The headline figures, counted at build time.
    assert '<div class="figure"><b>2</b><span>cities</span></div>' in home
    assert '<div class="figure"><b>2</b><span>counties</span></div>' in home
    assert "<span>bike crashes recorded since 20" in home
    state = (out / "state" / "index.html").read_text()
    assert "<h1>Bike injuries treated in hospital, California</h1>" in state
    assert "county/other" not in home
    assert "https://github.com/geoff-davis/walkbike-routes" in home
    # Every page carries the site navigation; it is left off printouts.
    for page in (home, city, county):
        assert (
            'Methods</a><a href="https://github.com/geoff-davis/bike-safety-ca">Source code' in page
        )
    # The bar: the wordmark, a link home with the site's mark, then the site's links.
    for page, up in ((home, ""), (city, "../")):
        assert (
            page.count(
                f'<header><a class="wordmark" href="{up}index.html"><img src="{up}favicon.svg" alt=""'
                ' width="24" height="24">Safer Corners</a><nav class="site">'
            )
            == 1
        )
    # Breadcrumbs, a line under the bar: Home, then where the page sits, the last step
    # unlinked. The home page has none.
    assert 'class="crumbs"' not in home
    assert (
        '</header><div class="crumbs"><nav class="crumbs" aria-label="Breadcrumb">'
        '<a href="../index.html">Home</a> › <b>Exampleton</b></nav></div><main id="main">' in city
    )
    # The hospital figures have one name, on the home page's link and in the bar.
    assert (
        '<a href="../../index.html">Home</a>'
        " › <b>Bike injuries treated in hospital, Example County</b>" in county
    )
    assert (
        '<a href="index.html">Bike injuries treated in hospital, California</a>'
        " › <b>California profile</b>"
        in (out / "state" / "hospital_profile_california.html").read_text()
    )
    assert "<b>Bike injuries treated in hospital, California</b></nav>" in state
    # The crash map gets the bar at the top of its page, off printouts, the map kept.
    crash = (out / "exampleton" / "crash-map.html").read_text()
    assert crash.startswith('<html><body><div id="site-bar"><style>#site-bar{')
    assert crash.endswith("</nav></details></div>map</body></html>")
    # On a phone the bar is the map's header: back to the city, the map's title with the
    # city below it, and the site's links behind a menu button (spec v2, section 14).
    assert (
        '<div class="map-head"><a class="back" href="index.html" aria-label="Back to Exampleton">'
        in crash
    )
    assert "<p>Crash map<span>Exampleton</span></p></div>" in crash
    assert crash.count('<span class="visually-hidden">Menu</span></summary>') == 1
    assert "@media (max-width:480px){#site-bar{height:52px;box-sizing:border-box;" in crash
    assert "#site-bar .map-head,#site-bar .menu{display:none}" in crash
    assert (
        f'<a href="../index.html">{_home("../")}</a> › <a href="index.html">Exampleton</a>'
        " › <b>Crash map</b>" in crash
    )
    assert "@media print{#site-bar{display:none}}" in crash and "Source code</a>" in crash
    # Every page marks a link that leaves the site, its own stylesheet or not.
    assert site.away("").strip() in (out / "style.css").read_text()
    assert site.away("#site-bar") in crash and site.away("") in county
    # The site's own address is matched from the start, not anywhere in the link.
    rule = site.away("")
    assert "*=" not in rule
    for start in (
        "https://safercorners.org",
        "https://www.safercorners.org",
        "http://safercorners.org",
        "https://bikesafetyca.org",  # its name until the move: links to it come here
        "http://www.bikesafetyca.org",
    ):
        assert f':not([href="{start}"])' in rule
        assert all(f':not([href^="{start}{c}"])' in rule for c in "/?#")
    assert "header, div.crumbs, nav.on-page { display: none; }" in (out / "style.css").read_text()
    # A report with only its Markdown points to its PDF for the chart.
    assert (
        '<em>This chart is in the <a href="example-county-bike-injuries.pdf">PDF</a>.</em>'
        in county
    )
    assert pdf.CREDIT in county


def test_hospital_pages_lead_with_figures_and_link_to_their_cities(tmp_path: Path) -> None:
    """#226: the state page was a list of links, and a county's page did not lead to
    the site's pages for its cities."""
    config = _outputs(tmp_path)
    (tmp_path / "out" / "hospital" / "hospital_profile_california.md").write_text(
        "# Bike injuries treated in hospital: California, 2023–2024\n\n**Purpose.** x\n\n"
        "## By age\n\n- **Highest at ages 10–14:** 200 per 100,000.\n- Not a finding.\n"
        "- **Admitted most at 85+:** 29%.\n\n## By sex\n\n- **Not this one:** 3 times.\n"
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    state = (out / "state" / "index.html").read_text()
    assert "Bicycle" not in state[: state.index("<ul>")]
    lead = state[state.index("Headline figures") : state.index("Read the full report")]
    assert "<strong>Highest at ages 10–14:</strong> 200 per 100,000." in lead
    assert "<strong>Admitted most at 85+:</strong> 29%." in lead
    assert "Not a finding" not in lead and "Not this one" not in lead
    assert '<a href="hospital_profile_california.html">Read the full report</a>' in state
    county = (out / "county" / "example" / "index.html").read_text()
    cities = county[county.index("City pages in this county") :]
    assert '<a href="../../exampleton/index.html">Exampleton</a>' in cities
    assert "plainville" not in cities  # another county's city
    # A report with no findings to lead with leaves the page as it was.
    assert site._headline([tmp_path / "missing"]) == ""


def test_local_reports_are_read_without_a_street_changes_file(tmp_path: Path) -> None:
    """RWB-03: the local reports file is found beside site/ whether or not the optional
    street changes file is there, as the facts export finds it."""
    config = _outputs(tmp_path)
    assert site.load(config, tmp_path).local is None
    local = config.parent.parent / "config" / "streets" / "local_facilities.yaml"
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text("[]\n")
    loaded = site.load(config, tmp_path)
    assert loaded.changes is None and loaded.local == local


def test_search_engines_are_kept_out_until_the_site_is_public(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    assert not site.load(config, tmp_path).public
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    # One rule for every path, in the form Cloudflare Pages reads.
    assert (out / "_headers").read_text() == "/*\n  X-Robots-Tag: noindex\n"
    config.write_text(CONFIG + "public: true\n")
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    assert not (out / "_headers").exists()
    config.write_text(CONFIG + "public: soon\n")
    with pytest.raises(ValueError, match="public must be true or false, not 'soon'"):
        site.load(config, tmp_path)


def test_each_page_names_its_address_under_the_site_s_own(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    assert not any("canonical" in p.read_text() for p in out.rglob("*.html"))  # no url: none

    config.write_text(CONFIG + "url: https://example.org\n")
    site.build(site.load(config, tmp_path), out, thumbnails=False)

    def link(path: str) -> str:
        return f'<link rel="canonical" href="https://example.org/{path}">'

    # As Cloudflare Pages serves them: a folder for its index.html, and no ".html".
    assert link("") in (out / "index.html").read_text()
    assert link("exampleton/") in (out / "exampleton" / "index.html").read_text()
    assert link("methods/") in (out / "methods" / "index.html").read_text()
    # A copied map with no <head> tag: straight after <html>, so still in the head.
    crash_map = (out / "exampleton" / "crash-map.html").read_text()
    assert crash_map.startswith("<html>" + link("exampleton/crash-map") + "<body>")
    assert (
        (out / "exampleton" / "routes-exampleton-schools" / "map.html")
        .read_text()
        .startswith("<html>" + link("exampleton/routes-exampleton-schools/map"))
    )
    # A hospital report page: first in the head the build gives it.
    report = (out / "state" / "hospital_profile_california.html").read_text()
    assert "<head>" + link("state/hospital_profile_california") + "<meta" in report
    # The page for a missing address is served at every address: it names none.
    assert "canonical" not in (out / "404.html").read_text()
    for page in out.rglob("*.html"):
        if page.name != "404.html":
            assert page.read_text().count('rel="canonical"') == 1, page

    # A page that already names an address would end with two, which is read as none.
    (tmp_path / "out" / "exampleton" / "exampleton-crash-map.html").write_text(
        '<html><head><link rel="canonical" href="https://elsewhere.example/"></head>'
        "<body>map</body></html>"
    )
    with pytest.raises(ValueError, match="crash-map.html already names a canonical address"):
        site.build(site.load(config, tmp_path), out, thumbnails=False)


@pytest.mark.parametrize(
    "url",
    [
        "https://example.org/",
        "https://example.org/bikes",
        "http://example.org",
        "example.org",
        "true",
    ],
)
def test_a_site_address_with_a_path_or_without_https_is_refused(tmp_path: Path, url: str) -> None:
    config = _outputs(tmp_path)
    config.write_text(CONFIG + f"url: {url}\n")
    with pytest.raises(ValueError, match="url must be the site's address"):
        site.load(config, tmp_path)


SHARE = (
    "share:\n  title: Example share title\n  description: Where to fix streets & corners first.\n"
    "  image: images/share.png\n  alt: A made-up card\n"
)


def test_the_home_page_carries_its_share_card(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    (config.parent / "images").mkdir(exist_ok=True)
    (config.parent / "images" / "share.png").write_bytes(b"png")
    config.write_text(CONFIG + "url: https://example.org\n" + SHARE)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    home = (out / "index.html").read_text()
    assert '<meta name="description" content="Where to fix streets &amp; corners first.">' in home
    assert '<meta property="og:title" content="Example share title">' in home
    assert '<meta property="og:image" content="https://example.org/images/share.png">' in home
    assert '<meta property="og:url" content="https://example.org/">' in home
    assert '<meta name="twitter:card" content="summary_large_image">' in home
    assert (out / "images" / "share.png").read_bytes() == b"png"
    assert '"@type": "WebSite", "name": "' in home and '"url": "https://example.org/"' in home
    # Another page's card has its own title, description and address, and the picture.
    city = (out / "exampleton" / "index.html").read_text()
    assert '<meta property="og:title" content="Exampleton">' in city
    assert '<meta property="og:url" content="https://example.org/exampleton/">' in city
    assert '<meta property="og:image" content="https://example.org/images/share.png">' in city
    assert "Example share title" not in city and "application/ld+json" not in city
    described = re.search(r'<meta name="description" content="([^"]*)">', city)
    assert described and f'<meta property="og:description" content="{described[1]}">' in city
    for page in (home, city):
        assert '<link rel="apple-touch-icon" href="' in page
        assert '<meta name="theme-color" content="#17643a">' in page
    # Search engines get the list of pages and leave to fetch them; not the 404 page.
    pages = (out / "sitemap.xml").read_text()
    assert "<loc>https://example.org/</loc>" in pages
    assert "<loc>https://example.org/exampleton/crash-map</loc>" in pages
    assert "404" not in pages
    assert (out / "robots.txt").read_text() == (
        "User-agent: *\nAllow: /\n\nSitemap: https://example.org/sitemap.xml\n"
    )


def test_a_share_picture_s_address_is_the_one_its_copy_is_served_at(tmp_path: Path) -> None:
    """SC-01: a name with a # or a space is written as its address escapes it."""
    config = _outputs(tmp_path)
    (config.parent / "images").mkdir(exist_ok=True)
    (config.parent / "images" / "share #1.png").write_bytes(b"png")
    config.write_text(
        CONFIG + "url: https://example.org\n"
        'share:\n  title: T\n  description: D\n  image: "images/share #1.png"\n  alt: A\n'
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    home = (out / "index.html").read_text()
    assert 'content="https://example.org/images/share%20%231.png"' in home
    assert (out / "images" / "share #1.png").read_bytes() == b"png"


def test_a_share_card_without_the_site_address_has_no_picture(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    (config.parent / "images").mkdir(exist_ok=True)
    (config.parent / "images" / "share.png").write_bytes(b"png")
    config.write_text(CONFIG + SHARE)
    tags = site.share_tags(site.load(config, tmp_path))
    assert "og:image" not in tags and "og:url" not in tags
    assert '<meta name="twitter:card" content="summary">' in tags


def test_a_site_without_its_address_has_no_sitemap(tmp_path: Path) -> None:
    out = tmp_path / "site"
    site.build(site.load(_outputs(tmp_path), tmp_path), out, thumbnails=False)
    assert not (out / "sitemap.xml").exists() and not (out / "robots.txt").exists()


def test_a_route_map_is_named_described_and_shared_as_a_page_of_the_site(
    tmp_path: Path,
) -> None:
    shared = site.Site(
        "Example site",
        "",
        (),
        {},
        (),
        share=site.Share("T", "D", "images/s.png", "A"),
        url="https://x.org",
    )
    page = tmp_path / "map.html"
    page.write_text("<html><head><title>Oak School · route map</title></head><body></body></html>")
    site.dress_map(page, "../../", shared)
    text = page.read_text()
    assert "<title>Oak School · route map | Example site</title>" in text
    assert '<meta property="og:title" content="Oak School · route map">' in text
    assert f'<meta name="description" content="{site.ROUTE_MAP_DESCRIPTION}">' in text
    assert '<link rel="icon" href="../../favicon.svg"' in text
    # A map that describes itself keeps its own description, and its card says nothing.
    page.write_text(
        '<html><head><title>M</title><meta name="description" content="Own words."></head></html>'
    )
    site.dress_map(page, "../../", shared)
    text = page.read_text()
    assert text.count('name="description"') == 1 and "og:description" not in text


def test_a_map_s_title_and_description_are_read_as_a_browser_reads_them(
    tmp_path: Path,
) -> None:
    """PM-02 (Codex, page-meta round 1): not from a script or a comment, and a title
    with attributes is still the title."""
    shared = site.Site(
        "Example site",
        "",
        (),
        {},
        (),
        share=site.Share("T", "D", "images/s.png", "A"),
        url="https://x.org",
    )
    page = tmp_path / "map.html"
    page.write_text(
        '<html><head><script>const s="<title>Sample</title>";</script>'
        '<!-- <meta name="description" content="Old"> -->'
        '<title lang="en">Oak &amp; Elm</title></head><body></body></html>'
    )
    site.dress_map(page, "../../", shared)
    text = page.read_text()
    assert 'const s="<title>Sample</title>";' in text
    assert '<title lang="en">Oak &amp; Elm | Example site</title>' in text
    assert '<meta property="og:title" content="Oak &amp; Elm">' in text
    assert f'<meta name="description" content="{site.ROUTE_MAP_DESCRIPTION}">' in text
    # The crash map names the site for its own script, which retitles the tab.
    crashes = tmp_path / "crash-map.html"
    crashes.write_text("<html><head><title>Bike crashes, C</title></head><body></body></html>")
    site.dress_crash_map(crashes, shared, "C")
    assert '<meta name="crash-map-site" content="Example site">' in crashes.read_text()


def test_website_data_cannot_close_its_script() -> None:
    data = site.website_data(site.Site("A </script> site", "", (), {}, ()))
    assert "</script>" not in data.removesuffix("</script>")


def test_a_crash_map_title_is_escaped_with_the_site_name(tmp_path: Path) -> None:
    page = tmp_path / "crash-map.html"
    page.write_text("<html><head><title>Bike crashes, A &amp; B</title></head><body></body></html>")
    site.dress_crash_map(page, site.Site("Example site", "", (), {}, ()), "A & B")
    text = page.read_text()
    assert "<title>Bike crashes, A &amp; B | Example site</title>" in text
    assert '<meta property="og:title"' not in text  # no share card configured
    assert 'content="A map of the bike crashes police recorded in A &amp; B' in text
    shared = site.Site(
        "Example site",
        "",
        (),
        {},
        (),
        share=site.Share("T", "D", "images/s.png", "A"),
        url="https://x.org",
    )
    page.write_text("<html><head><title>Bike crashes, C</title></head><body></body></html>")
    site.dress_crash_map(page, shared, "C")
    text = page.read_text()
    assert '<meta property="og:title" content="Bike crashes, C">' in text
    assert '<meta property="og:image" content="https://x.org/images/s.png">' in text
    assert text.count('<meta name="description"') == 1 and text.count('rel="icon"') == 1


@pytest.mark.parametrize(
    ("block", "said"),
    [
        ("share:\n  title: T\n", "needs a title and a description"),
        ("share:\n  title: T\n  description: D\n  image: ../x.png\n  alt: A\n", "must be under"),
        (
            "share:\n  title: T\n  description: D\n  image: images/none.png\n  alt: A\n",
            "no picture",
        ),
        ("share:\n  title: T\n  description: D\n  colour: red\n", "takes title"),
        ("share:\n  title: T\n  description: D\n  image: images/s.gif\n  alt: A\n", "PNG, JPEG"),
        ("share:\n  title: T\n  description: D\n  image: images/s.svg\n  alt: A\n", "PNG, JPEG"),
    ],
)
def test_a_share_card_that_cannot_work_is_refused(tmp_path: Path, block: str, said: str) -> None:
    config = _outputs(tmp_path)
    config.write_text(CONFIG + block)
    with pytest.raises(ValueError, match=said):
        site.load(config, tmp_path)


def test_a_page_s_address_is_the_one_cloudflare_serves_it_at() -> None:
    assert site.address("https://example.org", "index.html") == "https://example.org/"
    assert site.address("https://example.org", "a/index.html") == "https://example.org/a/"
    assert site.address("https://example.org", "a/b.html") == "https://example.org/a/b"
    # Only a file named index.html is its folder's page.
    assert site.address("https://example.org", "a/reindex.html") == "https://example.org/a/reindex"
    assert site.address("https://example.org", "a/b c.html") == "https://example.org/a/b%20c"


def test_each_kind_of_content_has_its_picture_wherever_it_is_named(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    names = {
        "hospital": "Walking and biking injuries across the county",
        "crashes": "Crash map",
        "model": "Risky intersections",
        "routes": "Walking and cycling routes",
    }
    for section, name in names.items():
        # On the section's heading.
        assert f'<h2 id="{section}">{site._icon(section, 22)}{name}</h2>' in city
    # A picture beside its own name: hidden from a screen reader, in the page's colour.
    for section in names:
        icon = site._icon(section)
        assert icon.startswith('<svg class="ic" width="18" height="18" ') and "aria-hidden" in icon
        assert "red" not in icon and "#" not in icon
    # The hospital cross is solid, so it is not read as a plus sign.
    assert 'fill="currentColor"' in site.ICONS_BY_SECTION["hospital"]
    assert "svg.ic { color: var(--accent);" in (out / "style.css").read_text()


def _browser(monkeypatch: pytest.MonkeyPatch, seen: list[tuple[str, str, str, str]]) -> None:
    """Stands in for the browser: a plain picture of the window's size, and a note of the
    page it was shown (name and text), the view and the window."""
    from PIL import Image

    def shot(
        page: Path, target: Path, view: str = "", size: str = "1000,640", scale: int = 1
    ) -> bool:
        seen.append((page.name, page.read_text(), view, size))
        width, height = (int(n) * scale for n in size.split(","))
        Image.new("RGB", (width, height), "white").save(target)
        return True

    monkeypatch.setattr(site, "thumbnail", shot)


def test_a_small_picture_is_of_the_map_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from PIL import Image

    seen: list[tuple[str, str, str, str]] = []
    _browser(monkeypatch, seen)
    page = tmp_path / "map.html"
    text = "<html><head><title>t</title></head><body>map</body></html>"
    page.write_text(text)
    small = tmp_path / "small.webp"
    assert site.small_map(page, small, "#1,2,3")
    with Image.open(small) as picture:
        assert (picture.format, picture.size) == ("WEBP", (144, 108))  # shown at half that
    # The browser saw a copy beside the page with all but the map hidden, at the view
    # asked for, in a window of the picture's shape; the page itself is as it was.
    name, shown, view, window = seen[0]
    assert (name, view, window) == (".map-alone.html", "#1,2,3", "600,450")
    assert shown == text.replace("</head>", site.MAP_ALONE + "</head>")
    assert ".leaflet-control-container{display:none!important}" in site.MAP_ALONE
    assert page.read_text() == text and not (tmp_path / name).exists()
    # A page with no head: the style goes straight after its opening tag.
    page.write_text("<html lang='en'>routes</html>")
    assert site.small_map(page, small)
    assert seen[1][1] == "<html lang='en'>" + site.MAP_ALONE + "routes</html>"
    # Not a page at all, or no browser: no picture, and nothing left behind.
    small.unlink()
    page.write_text("just text")
    assert not site.small_map(page, small) and len(seen) == 2
    page.write_text(text)
    monkeypatch.setattr(site, "thumbnail", lambda *_, **__: False)
    assert not site.small_map(page, small)
    assert sorted(f.name for f in tmp_path.iterdir()) == ["map.html"]


def test_a_city_page_shows_its_maps_alone_in_small_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The pictures on a city's page are of the map and nothing else of its page (no
    controls that look live, no lists), three wide to two high on any screen, and WebP
    files with their size given, so the page does not jump as they load."""
    from PIL import Image

    config = _outputs(tmp_path)
    out = tmp_path / "site"
    seen: list[tuple[str, str, str, str]] = []
    _browser(monkeypatch, seen)
    site.build(site.load(config, tmp_path), out)
    city = (out / "exampleton" / "index.html").read_text()
    assert (
        '<a class="map" href="crash-map.html"><img src="crash-map.webp" width="900"'
        ' height="600" alt="The crash map" loading="lazy"></a>'
    ) in city
    assert (
        '<a class="map routes" href="routes-exampleton-schools/map.html">'
        '<img src="routes-exampleton-schools/map.webp" width="900" height="600"'
        ' alt="The routes map for Exampleton schools" loading="lazy"></a>'
    ) in city
    # Each picture is the link, beside what the map is and a button to open it.
    assert '<a class="button" href="crash-map.html">Open the crash map</a>' in city
    assert (
        '<a class="button" href="routes-exampleton-schools/map.html">Open the route map</a>'
    ) in city
    for file in ("crash-map.webp", "routes-exampleton-schools/map.webp"):
        with Image.open(out / "exampleton" / file) as picture:
            assert picture.format == "WEBP" and picture.size == (900, 600)
    # No screenshot of a whole page is left beside either map.
    assert not list((out / "exampleton").rglob("*.png"))
    # Each is the map alone in a window of the picture's shape. The crash map's is what
    # the map opens on, with no framing chosen for a window of another shape.
    large = [(name, text, view) for name, text, view, size in seen if size == "900,600"]
    assert sorted(name for name, _, _ in large) == [
        *[".crash-map-alone.html"] * 3,
        ".map-alone.html",
    ], large
    assert all(site.MAP_ALONE in text for _, text, _ in large)
    # The ranked city has a map for its one list, framed on its first rows and with no
    # marks of the map's own, for the pins (``top_maps``).
    framed = [view for _, _, view in large if view]
    assert len(framed) == 1 and all(v.startswith("?view=crashes&marks=#") for v in framed)
    # The page shows the whole picture: the old crop to 320 pixels high is gone.
    style = (out / "style.css").read_text()
    assert "a.map img { display: block; width: 100%; height: auto;" in style
    assert "max-height: 320px" not in style and "object-position" not in style
    # With no browser the page links the map in words, and there is no picture.
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    plain = (out / "exampleton" / "index.html").read_text()
    assert '<a class="button" href="crash-map.html">Open the crash map</a>' in plain
    assert '<a class="map"' not in plain
    assert "map.webp" not in plain and not list(out.rglob("*.webp"))


def test_pages_carry_the_site_s_icon_and_a_link_to_write_to(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    assert '<link rel="icon" href="../favicon.svg" type="image/svg+xml">' in city
    # No contact: none shown (the share control's email link names no address).
    assert "mailto:" not in city.replace("mailto:?", "") and city.count("</footer>") == 1
    # At the root, where a browser looks for an icon on a page that names none.
    assert (out / "logo.svg").read_text().startswith("<svg ")
    assert (out / "favicon.ico").read_bytes()[:4] == b"\x00\x00\x01\x00"
    assert (out / "apple-touch-icon.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    config.write_text(CONFIG + "contact: info@example.org\n")
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    for page in ("index.html", "exampleton/index.html", "credits/index.html"):
        assert (
            ' Questions or corrections: <a href="mailto:info@example.org">info@example.org</a>.'
            "</footer>"
        ) in (out / page).read_text()
    # The home page alone also takes requests for a city, in a message to edit.
    home = (out / "index.html").read_text()
    found = re.search(r'<p id="request-a-city">.*?<a href="([^"]+)">Request a city</a>', home)
    assert found is not None
    address, _, query = html.unescape(found.group(1)).partition("?")
    assert address == "mailto:info@example.org"
    fields = parse_qs(query, strict_parsing=True)
    assert fields["subject"] == ["Request a city"]
    assert fields["body"] == [site.CITY_REQUEST.replace("\n", "\r\n")]
    assert home.index('id="request-a-city"') < home.index('id="hospital"')
    assert 'id="request-a-city"' not in (out / "exampleton" / "index.html").read_text()
    # Anything else is shown as the words it is.
    config.write_text(CONFIG + "contact: Made by A & B, of Exampleton\n")
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    home = (out / "index.html").read_text()
    assert " Made by A &amp; B, of Exampleton</footer>" in home
    assert 'id="request-a-city"' not in home
    assert "mailto:" not in home.replace("mailto:?", "")  # the share control names no one


def _stored(page: str) -> str:
    """A report page as one stored before ``pdf.page`` wrote a head: its style, then
    the report, with no ``<head>`` or ``<body>`` tags."""
    found = re.search(r"(<style>.*?</style>)</head><body>(.*)</body></html>$", page, re.S)
    assert found is not None
    return f'<!doctype html><html lang="en"><meta charset="utf-8">{found.group(1)}{found.group(2)}</html>'


def _report() -> str:
    """A made-up report page: two charts of two panels, a chart of one and a table."""
    ages = ["10-14", "65+"]

    def frame(values: list[float]) -> pd.DataFrame:
        return pd.DataFrame(
            {"low": values, "high": values, "ci_low": values, "ci_high": values},
            index=pd.Index(ages),
        )

    def figure(low: float, high: float) -> str:
        return f"{low:.0f}"

    one = [("all", "All riders", charts.FIRST)]
    treated = ("Treated", {"all": frame([40.0, 90.0])}, figure, False)
    admitted = ("Admitted", {"all": frame([4.0, 30.0])}, figure, False)
    text = (
        "# Bicycle injuries: California & beyond, 2023–2024\n\n"
        "**Before you share this: tell CDPH.**\n\n## By age\n\n<!-- chart: both -->\n\n"
        "*Left: treated. Right: admitted.*\n\n<!-- chart: again -->\n\n*The same, none left out.*\n\n"
        "<!-- chart: one -->\n\n"
        "| Age | Visits |\n|---|---:|\n| 10–14 | 40 to 45 |\n\n*A note.*\n"
    )
    both = charts.ranged([treated, admitted], one)
    return pdf.page(text, {"both": both, "again": both, "one": charts.ranged([treated], one)})


@pytest.mark.parametrize("kept", [_stored, str], ids=["stored without a head", "with a head"])
def test_a_hospital_report_is_a_page_of_the_site_laid_out_for_the_screen(
    tmp_path: Path, kept: Callable[[str], str]
) -> None:
    config = _outputs(tmp_path)
    config.write_text(CONFIG + "contact: info@example.org\n")
    stem = tmp_path / "out" / "hospital" / "hospital_profile_california"
    stem.with_suffix(".html").write_text(kept(_report()))
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    report = (out / "state" / "hospital_profile_california.html").read_text()
    # What the site's other pages have: a head a phone lays out at its own width, the
    # report's heading and the site's name as the title, and the icon.
    assert report.startswith(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Bicycle injuries: California &amp; beyond, 2023–2024 | Bike safety in Exampleton"
        '</title><meta name="description" content="'
    )
    # What a search result or a shared link shows of it: its first paragraph.
    assert re.search(r'<meta name="description" content="[^"]{20,}">', report)
    assert '<link rel="icon" href="../favicon.svg" type="image/svg+xml"><style>' in report
    # The bar, then the report as the page's main part, then the site's footer.
    assert (
        '</head><body><a class="skip" href="#main">Skip to content</a><header class="site-nav">'
        '<a class="wordmark" href="../index.html">' in report
    )
    assert '</nav></details></header><div class="site-crumbs"><nav class="crumbs"' in report
    assert report.count('<main id="main" class="report">') == report.count("</main>") == 1
    assert (
        report.index('</div><main id="main" class="report"><aside class="rail"')
        < report.index("<h1>")
        < report.index("A note.")
        < report.index('</main><footer class="site-foot">Built ')
    )
    assert (
        '<a href="../credits/index.html">Credits</a>. Questions or corrections:'
        ' <a href="mailto:info@example.org">info@example.org</a>.</footer></body></html>'
    ) in report
    # The heading is the topic with the place and years under it. A rail after the
    # text links to each section and to the PDF beside the page (spec v2, section 15).
    assert '<h1>Bicycle injuries</h1><p class="place">California &amp; beyond, 2023–2024</p>' in (
        report
    )
    # The rail comes first, so the keyboard reaches it before the text (RTX-003).
    assert (
        '<main id="main" class="report"><aside class="rail" aria-label="On this page"><p' in report
    )
    assert (
        '<a class="pdf-link" href="hospital_profile_california.pdf">Download this'
        ' report (PDF)</a></aside><div class="text"><h1>'
    ) in report
    assert (out / "state" / "hospital_profile_california.pdf").is_file()
    # A copy of the rail's links stands before the first section, for a phone (RTX-003).
    assert report.count('<nav class="rail in-text" aria-label="On this page">') == 1
    assert report.index('<nav class="rail in-text"') < report.index("<h2 id=")
    # The notice on reuse is a box, and the source credit stays.
    assert (
        '<div class="share"><strong>Before you share this:</strong> tell CDPH.</div>' in report
        and pdf.CREDIT in report
    )
    # A chart of two panels is followed by one chart per panel, for a narrow screen; a
    # chart of one panel and a table each sit in a box that can scroll sideways.
    assert '<figure><div class="chart split"><svg viewBox="0 0 640 ' in report
    assert f'</svg></div><div class="panels"><p>{site.STACKED}</p><svg viewBox="0 0 362 ' in report
    assert "</svg></div><figcaption><em>Left: treated. Right: admitted.</em>" in report
    # Only a chart whose note speaks of left and right says which panel comes first.
    assert report.count(site.STACKED) == 1
    assert '</svg></div><div class="panels"><svg viewBox="0 0 362 ' in report
    assert "</svg></div><figcaption><em>The same, none left out.</em></figcaption>" in report
    # Two whole charts with two panels each, and the chart of one panel (in the page's
    # main part: the bar's share control has a picture of its own).
    assert (
        report.split("<main", 1)[1].count("<svg") == 7 and report.count('<div class="chart">') == 1
    )
    assert report.count(">Treated<") == 5 and report.count(">Admitted<") == 4
    assert '<div class="wide"><table>' in report and report.count("</table></div>") == 1
    # The same page whichever way the report was stored.
    stem.with_suffix(".html").write_text(_report())
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    assert (out / "state" / "hospital_profile_california.html").read_text() == report
    # A report with only its Markdown gets the same, with its PDF under its own name.
    county = (out / "county" / "example" / "index.html").read_text()
    assert "<title>Example County | Bike safety in Exampleton</title>" in county
    assert (
        '<a class="pdf-link" href="example-county-bike-injuries.pdf">Download this report (PDF)</a>'
        in county
    )
    assert '<link rel="icon" href="../../favicon.svg" type="image/svg+xml">' in county


def test_a_report_page_leads_with_its_scope_and_findings() -> None:
    # #312: who and when, what the rates are of, the first finding of each section, linked,
    # and the PDF, under the title; limits and appendices are not findings.
    body = (
        '<h1>Bike injuries</h1><p class="place">Example County, 2023–2024</p>'
        '<h2 id="by-age">By age</h2><ul><li>Teens were hurt <b>most</b>.</li><li>Not this.</li></ul>'
        '<h2 id="e-bikes">E-bikes</h2><p>No list here.</p>'
        '<h2 id="trends">Trends</h2>\n<ul>\n<li>Visits rose.</li></ul>'
        '<h2 id="limits">Limits</h2><ul><li>Not a finding.</li></ul>'
    )
    lead = site._report_lead(body, "Example County, 2023–2024", "report.pdf")
    assert lead.startswith('<section class="findings"><h2 class="findings-head">Key findings</h2>')
    assert (
        '<p class="scope">Bike injuries of people who live in Example County, treated in an'
        " emergency department or admitted to hospital, 2023–2024. Rates are per 100,000"
        " residents a year, and the share admitted is of the injuries treated.</p>"
    ) in lead
    assert re.findall(r"<li>(.*?)</li>", lead) == [
        'Teens were hurt <b>most</b>. <a href="#by-age">By age</a>',
        'Visits rose. <a href="#trends">Trends</a>',
    ]
    assert '<a class="pdf-link" href="report.pdf">Download this report (PDF)</a>' in lead
    # The findings stop at the first limits or appendix, whatever follows its heading.
    for after in ("<p>Prose.</p>", "<table><tr><td>1</td></tr></table>"):
        for stop in ("Limits", "Appendix: tables"):
            later = (
                body.split('<h2 id="limits">')[0]
                + f'<h2 id="stop">{stop}</h2>{after}'
                + '<h2 id="sources">Sources</h2><ul><li>A citation.</li></ul>'
            )
            assert "citation" not in site._report_lead(later, "Example County, 2023–2024", "r.pdf")
    # A place line with no years says nothing of scope.
    assert "scope" not in site._report_lead(body, "Example County", "report.pdf")


def test_what_a_report_page_gains_for_the_screen_is_kept_off_a_printout() -> None:
    """The report's own style is the PDF's, so a printout of the page matches the PDF
    only if every rule the site adds is for the screen, or hides what the site added."""
    assert site.SCREEN.startswith("<style>") and site.SCREEN.endswith("</style>")
    block = r"\{(?:[^{}]|\{[^{}]*\})*\}"
    screen = re.findall(rf"@media screen[^{{]*{block}", site.SCREEN)
    assert len(screen) == 5
    rest = site.SCREEN
    for rules in screen:
        rest = rest.replace(rules, "")
    assert rest == (
        "<style>.panels{display:none}"
        "@media print{.site-nav,.site-crumbs,.site-nav-how{display:none}"
        # The key findings under the title (#312) are the site's, not the report's.
        ".rail,.site-foot,.findings{display:none}"
        ".wide+p{break-before:avoid}}</style>"
    )
    wide, railed, phone, small, narrow = screen
    # A phone's header holds the site's links behind a Menu button (spec v2, section 14).
    assert small.startswith("@media screen and (max-width:480px){")
    assert ".site-nav nav.site{display:none}.menu{display:block}" in small
    # Wider than a phone, a report's rail is a column of its own on the right (RTX-002).
    assert railed.startswith("@media screen and (min-width:641px){main.report{display:grid;")
    # On a phone it is hidden, and its copy before the first section shown (RTX-003).
    assert "main.report>aside.rail{display:none}main.report .rail.in-text{display:block;" in phone
    # A phone takes the site's narrower gutters and headings.
    assert phone.startswith("@media screen and (max-width:640px){body{padding:0 16px 2rem}")
    # On screen a chart takes the column's width, not the 74% it is printed at.
    assert "figure svg { display: block; width: 74%; height: auto; }" in pdf.STYLE
    assert "figure svg{width:100%}" in wide and ".chart,.wide{overflow-x:auto;" in wide
    # On a narrow screen the panels replace the chart they were taken from, and a chart
    # of one panel keeps a width it can be read at.
    assert narrow.startswith("@media screen and (max-width:36rem){")
    assert ".chart.split{display:none}.panels{display:block}" in narrow
    assert ".chart svg{min-width:34rem}" in narrow


def test_a_page_that_is_not_a_report_is_refused(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    stem = tmp_path / "out" / "hospital" / "hospital_profile_california"
    stem.with_suffix(".html").write_text("<html><body>not a report</body></html>")
    with pytest.raises(ValueError, match="is not a report page as pdf.page writes it"):
        site.build(site.load(config, tmp_path), tmp_path / "site", thumbnails=False)


def test_the_page_for_a_missing_address_links_from_the_site_s_root(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    built = site.build(site.load(config, tmp_path), out, thumbnails=False)
    missing = (out / "404.html").read_text()
    assert out / "404.html" in built  # so its links are checked with the others
    # Served at any address: <base>, before any link, starts them all at the root.
    assert missing.index('<base href="/">') < missing.index("href=", missing.index("<base") + 6)
    assert '<link rel="stylesheet" href="style.css">' in missing
    assert '<a href="index.html">list of cities</a>' in missing
    assert "<h1>Page not found</h1>" in missing and "<b>Page not found</b>" in missing
    assert "<title>Page not found | " in missing  # titled as every other page is


def test_a_rebuild_replaces_only_a_folder_the_build_made(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    loaded = site.load(config, tmp_path)
    out = tmp_path / "site"
    site.build(loaded, out, thumbnails=False)
    site.build(loaded, out, thumbnails=False)  # its own folder: replaced
    other = tmp_path / "elsewhere"
    other.mkdir()
    (other / "keep.txt").write_text("mine")
    with pytest.raises(ValueError, match="did not make"):
        site.build(loaded, other, thumbnails=False)
    assert (other / "keep.txt").read_text() == "mine"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"version": 2}, "format version 2"),
        ({"synthetic": True}, "made-up data"),
        ({"files": {}}, "names no map"),
    ],
)
def test_a_routes_export_the_build_cannot_trust_stops_it(
    tmp_path: Path, change: dict[str, object], message: str
) -> None:
    config = _outputs(tmp_path, {**ROUTES, **change})
    with pytest.raises(ValueError, match=message):
        site.build(site.load(config, tmp_path), tmp_path / "site", thumbnails=False)


def test_a_route_map_s_breadcrumb_names_it_as_the_map_does(tmp_path: Path) -> None:
    # An export from 2026-12-08e on gives the name the map calls itself (map_name); an older
    # one is named by the site (the test above). The bar loads the site's font from the site.
    routes = {
        **ROUTES,
        "map_name": "All schools",
        "destinations": [
            {"id": "elm", "name": "Elm Elementary", "kind": "school"},
            {"id": "oak", "name": "Oak Middle", "kind": "school"},
        ],
        "files": {"map": "map.html", "destinations": {"elm": "elm.html"}},
    }
    config = _outputs(tmp_path, routes)
    export = tmp_path / "routes" / "exampleton" / "site"
    (export / "elm.html").write_text('<html><body><div id="site-bar"></div>elm</body></html>')
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    folder = out / "exampleton" / "routes-exampleton-schools"
    elm = (folder / "elm.html").read_text()
    assert '<a href="map.html">All schools</a> › <b>Elm Elementary</b>' in elm
    assert 'aria-label="Back to All schools"' in elm
    assert "Routes to all" not in elm
    assert "src:url(../../fonts/public-sans-latin.woff2)" in elm
    assert 'font:14px/1.4 "Public Sans",' in elm


def test_a_study_links_each_destination_s_own_map(tmp_path: Path) -> None:
    routes = {
        **ROUTES,
        "destinations": [
            {"id": "elm", "name": "Elm Elementary", "kind": "school"},
            {"id": "oak", "name": "Oak Middle", "kind": "school"},
            {"id": "pine", "name": "Pine High", "kind": "school"},  # no map of its own
        ],
        # A path is cut to its file name, so nothing outside the export is copied.
        "files": {"map": "map.html", "destinations": {"elm": "elm.html", "oak": "../oak.html"}},
    }
    config = _outputs(tmp_path, routes)
    export = tmp_path / "routes" / "exampleton" / "site"
    (export / "elm.html").write_text('<html><body><div id="site-bar"></div>elm</body></html>')
    (export / "oak.html").write_text("<html><body>oak</body></html>")  # written before the slot
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    folder = out / "exampleton" / "routes-exampleton-schools"
    # The bar fills a map's slot; a map without one is copied unchanged.
    elm = (folder / "elm.html").read_text()
    assert elm.startswith('<html><body><div id="site-bar"><style>') and elm.count('site-bar"') == 1
    assert (
        f'<a href="../../index.html">{_home("../../")}</a> › <a href="../index.html">Exampleton</a> › '
        '<a href="map.html">Routes to all schools</a> › <b>Elm Elementary</b>'
    ) in elm
    # A school's map goes back to the map of all the routes on a phone; the city is below.
    assert '<a class="back" href="map.html" aria-label="Back to Routes to all schools">' in elm
    assert "<p>Elm Elementary<span>Exampleton</span></p>" in elm
    assert (folder / "oak.html").read_text() == "<html><body>oak</body></html>"
    city = (out / "exampleton" / "index.html").read_text()
    # The map of all the routes is the study's button; each school's map is folded away.
    assert (
        '<a class="button" href="routes-exampleton-schools/map.html">Open the route map</a></p>'
        "<details><summary>Routes to each of the schools (2)</summary>"
    ) in city
    assert city.index("Elm Elementary") < city.index("Oak Middle")
    assert '<a href="routes-exampleton-schools/oak.html">Oak Middle</a>' in city
    assert "Pine High" not in city


def test_a_study_of_one_destination_links_only_its_map() -> None:
    study = {
        **ROUTES,
        "destinations": [{"id": "downtown", "name": "Downtown", "kind": "downtown"}],
        "files": {"map": "map.html", "destinations": {"downtown": "downtown.html"}},
    }
    assert site.destination_maps(study) == []


def test_a_study_s_destinations_are_listed_by_name() -> None:
    """The export lists its destinations in its own order (by id, by kind, or as the
    study found them); a reader looks a school up by name."""
    names = ["Pine High", "almond Elementary", "Oak Middle"]
    study = {
        **ROUTES,
        "destinations": [{"id": f"d{i}", "name": n, "kind": "school"} for i, n in enumerate(names)],
        "files": {"map": "map.html", "destinations": {f"d{i}": f"d{i}.html" for i in range(3)}},
    }
    links = site._route_links(study, "schools")
    assert links.index("almond Elementary") < links.index("Oak Middle") < links.index("Pine High")


def test_method_pages_are_built_linked_and_kept_from_running_html(tmp_path: Path) -> None:
    gh = "https://github.com/geoff-davis/walkbike-routes/blob/main/docs/methods"
    routes = {
        **ROUTES,
        "built": "2026-12-02",
        "files": {
            "map": "map.html",
            "methods": {
                "index": {"file": "methods/index.md", "title": "How the route maps are made"},
                "risk": {"file": "methods/risk.md", "title": "Where routes meet risk"},
            },
        },
    }
    config = _outputs(tmp_path, routes)
    export = tmp_path / "routes" / "exampleton" / "site"
    (export / "methods").mkdir()
    (export / "methods" / "index.md").write_text(
        f"# How the route maps are made\n\nSee [risk]({gh}/risk.md#points) and"
        f" [setup]({gh}/adapting.md), and [again]({gh}/risk.md#points-2).\n"
    )
    (export / "methods" / "risk.md").write_text(
        "# Where routes meet risk\n\n## Points\n\nPoints.\n\n## Watch, and why (2026)\n\n"
        "## Points-1\n\n## Points\n\n## Points\n"
    )
    (tmp_path / "methods").mkdir()
    (tmp_path / "methods" / "hospital.md").write_text("# How the hospital figures are made\n")
    (tmp_path / "methods" / "crashes.md").write_text(
        "# How the crash map is made\n\n1. Step one.\n\n<script>alert(1)</script>\n\n"
        "| a | b |\n|---|---|\n| 1 | 2 |\n"
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    page = (out / "methods" / "crashes.html").read_text()
    assert (
        '<h1 id="how-the-crash-map-is-made">How the crash map is made</h1>' in page
        and "<table>" in page
    )
    assert "<script>alert" not in page and "&lt;script&gt;" in page
    assert '<a href="index.html">Methods</a> › <b>How the crash map is made</b>' in page
    # walkbike's pages: the overview at routes.html, links between them made local,
    # a link to a page not shipped left on GitHub.
    overview = (out / "methods" / "routes.html").read_text()
    assert 'href="routes-risk.html#points-2"' in overview
    assert 'href="routes-risk.html#points"' in overview and f'href="{gh}/adapting.md"' in overview
    # M-1 (Codex, methods round 1): the anchor must exist on the page it points to.
    # Headings get GitHub's ids, so a section link from GitHub lands here too.
    risk = (out / "methods" / "routes-risk.html").read_text()
    assert '<h2 id="points">Points</h2>' in risk
    assert 'id="watch-and-why-2026"' in risk
    # Repeats numbered as GitHub numbers them, skipping an id a heading already took.
    ids = re.findall(r'<h2 id="([^"]+)">', risk)
    assert ids == ["points", "watch-and-why-2026", "points-1", "points-2", "points-3"]
    # Every rewritten link's target is on the page it points to.
    for page_name, anchor in re.findall(r'href="(routes[\w-]*\.html)#([^"]+)"', overview):
        assert f'id="{anchor}"' in (out / "methods" / page_name).read_text()
    index = (out / "methods" / "index.html").read_text()
    assert index.index("crashes.html") < index.index("routes.html") < index.index("routes-risk")
    # Linked from the bar, the city page's sections that have a page, and the front page.
    city = (out / "exampleton" / "index.html").read_text()
    assert 'href="../methods/index.html">Methods</a>' in city
    assert '<a href="../methods/crashes.html">How the crash map is made</a>' in city
    assert '<a href="../methods/routes.html">How the route maps are made</a>' in city
    # The injury pages link their method page; the link is left off printouts.
    county = (out / "county" / "example" / "index.html").read_text()
    assert (
        '<a class="how" href="../../methods/hospital.html">How these figures are made</a>'
        '<p class="rail-head">City pages in this county</p>' in county  # then its cities (#226)
    )
    # HP1208-01: with the city links the rail can be taller than the window, so it
    # scrolls in itself rather than leaving links below the window.
    assert "position:sticky;top:1rem;max-height:calc(100vh - 2rem);overflow-y:auto}}" in county
    assert ".rail,.site-foot,.findings{display:none}" in county
    assert 'href="../methods/hospital.html"' in (out / "state" / "index.html").read_text()
    assert 'href="methods/index.html">How it is all made' in (out / "index.html").read_text()


def test_a_method_page_outside_the_export_is_refused(tmp_path: Path) -> None:
    routes = {**ROUTES, "files": {"map": "map.html", "methods": {"x": {"file": "../x.md"}}}}
    config = _outputs(tmp_path, routes)
    with pytest.raises(ValueError, match="not a page in the export"):
        site.build(site.load(config, tmp_path), tmp_path / "site", thumbnails=False)


def test_a_map_page_without_one_body_tag_is_refused(tmp_path: Path) -> None:
    page = tmp_path / "map.html"
    page.write_text("<html>map</html>")
    with pytest.raises(ValueError, match="no single <body>"):
        site.add_bar(page, "../", [("Crash map", None)], insert=True)
    page.write_text('<body><div id="site-bar"></div><div id="site-bar"></div></body>')
    with pytest.raises(ValueError, match="more than one slot"):
        site.add_bar(page, "../", [("Crash map", None)])


def test_the_check_finds_broken_links_and_missing_credits(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    loaded = site.load(config, tmp_path)
    out = tmp_path / "site"
    pages = site.build(loaded, out, thumbnails=False)
    city = out / "exampleton" / "index.html"
    text = city.read_text().replace(site.CRASH_CREDIT, "")
    text = text.replace("crash-map.html", "missing.html", 1)
    # A file that exists, but outside the site, and a link in single quotes.
    text += "<a href=\"../../cities.yaml\">x</a><img src='nowhere.png'>"
    city.write_text(text)
    text = (out / "exampleton" / "index.html").read_text()
    (out / "exampleton" / "index.html").write_text(
        text.replace("Exampleton Public Works, sidewalks", "")
    )
    (out / "county" / "example" / "index.html").write_text("<p>no credit</p>")
    problems = site.check(out, pages, loaded)
    assert any("missing file: missing.html" in p for p in problems)
    assert any("links outside the site: ../../cities.yaml" in p for p in problems)
    assert any("missing file: nowhere.png" in p for p in problems)
    assert any("exampleton/index.html shows crash figures" in p for p in problems)
    assert any("county/example/index.html shows hospital figures" in p for p in problems)
    assert any("lacks a routes study credit: Exampleton Public Works" in p for p in problems)


def test_a_city_in_an_unlisted_county_is_refused(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    config.write_text(CONFIG.replace("county: other", "county: nowhere"))
    with pytest.raises(ValueError, match="county 'nowhere' is not listed"):
        site.load(config, tmp_path)


def test_a_framing_named_like_the_risk_map_is_refused(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    (tmp_path / "exampleton.yaml").write_text("prints:\n  - name: top-corners\n")
    with pytest.raises(ValueError, match="framing 'top-corners'"):
        site.load(config, tmp_path)
    (tmp_path / "exampleton.yaml").write_text("prints:\n  - name: stand-out-corners-map\n")
    with pytest.raises(ValueError, match="framing 'stand-out-corners-map'"):
        site.load(config, tmp_path)


@pytest.mark.parametrize("framings", ["prints: []\n", "city: Exampleton\n"])
def test_a_config_without_framings_publishes_none_of_the_leftovers(
    tmp_path: Path, framings: str
) -> None:
    config = _outputs(tmp_path)
    (tmp_path / "exampleton.yaml").write_text(framings)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    # The folder still holds city, corner and other framings; the config lists none.
    assert not list((out / "exampleton").glob("*.pdf"))
    assert "Print versions" not in (out / "exampleton" / "index.html").read_text()


@pytest.mark.parametrize(
    ("view", "label"),
    [("crashes", "Crash map"), ("risk", "Map of the opening view, risky intersections")],
)
def test_the_opening_view_is_labelled_by_its_view(tmp_path: Path, view: str, label: str) -> None:
    config = _outputs(tmp_path)
    (tmp_path / "exampleton.yaml").write_text(f"prints:\n  - {{name: city, view: {view}}}\n")
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    assert f">{label}</a>" in (out / "exampleton" / "index.html").read_text()


@pytest.mark.parametrize(
    ("view", "label"),
    [
        ("crashes", "Map of Elm Street / Oak Avenue"),
        ("risk", "Map of Elm Street / Oak Avenue, risky intersections"),
    ],
)
def test_a_framing_at_a_corner_is_named_by_its_place_whatever_its_file(
    tmp_path: Path, view: str, label: str
) -> None:
    """The file called ``city`` is usually the opening view, but a config can set it
    at a corner: the label follows the framing, not the file's name."""
    config = _outputs(tmp_path)
    (tmp_path / "exampleton.yaml").write_text(
        f"prints:\n  - {{name: city, view: {view}, at: Elm Street / Oak Avenue, zoom: 18}}\n"
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    page = (out / "exampleton" / "index.html").read_text()
    assert f">{label}</a>" in page
    assert ">Crash map</a> <span" not in page and "(map" not in page


def test_a_top_corner_print_is_named_by_its_printed_place(tmp_path: Path) -> None:
    """A ``{top: N}`` print is named by the place it was printed at; a rank with no print
    in the folder (corner-2 here) is not listed."""
    config = _outputs(tmp_path)
    (tmp_path / "exampleton.yaml").write_text("prints:\n  - {top: 2}\n")
    folder = tmp_path / "out" / "exampleton"
    out = tmp_path / "site"

    def built() -> str:
        shutil.rmtree(out, ignore_errors=True)
        site.build(site.load(config, tmp_path), out, thumbnails=False)
        return (out / "exampleton" / "index.html").read_text()

    # TP-07: the fixture's prefixed exampleton-corner-1.pdf is a copy no print run
    # replaces or removes, so it is not served as a ranked print, recorded or not.
    (folder / "printed_places.json").write_text('{"exampleton-corner-1.pdf": "Birch Street"}')
    page = built()
    assert "corner-1" not in page and "Birch Street" not in page
    # TP-08: a corner-1.pdf printed before the config asked for {top: N} stays published,
    # named as a saved framing, until the next print run replaces it.
    (folder / "corner-1.pdf").write_bytes(b"%PDF-1.4")
    page = built()
    assert "exampleton-corner-1.pdf" in page and ">Map of intersection view 1</a>" in page
    # Named by the place recorded beside the print by the run that printed it.
    (folder / "printed_places.json").write_text('{"corner-1.pdf": "Birch Street / Pine Road"}')
    page = built()
    assert ">Map of Birch Street / Pine Road</a>" in page and "corner-2" not in page


def test_a_study_names_its_places_as_the_route_maps_do() -> None:
    places = [{"where": f"{m} St", "why": "w", "mode": m} for m in ("walk", "bike")]
    study = {"study": "Demo schools", "destinations": [], "priority": places}
    page = site._study(study, ())
    assert "<summary>Priority places for walking (1)</summary>" in page
    assert "<summary>Priority places for biking (1)</summary>" in page
    assert "Walking priorities" not in page and "Biking priorities" not in page


def _tagged(mode: str, *tags: str) -> list[dict[str, Any]]:
    return [{"where": f"{mode} {t}", "why": f"why {t}", "mode": mode, "tag": t} for t in tags]


def test_routes_list_crossings_and_streets_apart_for_each_way_of_getting_about() -> None:
    # The export puts every walking place before any cycling one, each worst first with the
    # two kinds mixed; each kind keeps that order.
    entries = _tagged("walk", "S1", "C1", "C2", "C3", "C4", "S2")
    entries += _tagged("bike", "S1", "S2", "S3", "S4", "S5")
    found = site._priorities(entries)
    # Two streets for walking: no crossing takes the third's place.
    assert [(name, n) for name, _, n in found] == [("Walking", 5), ("Biking", 3)]
    walking, cycling = (items for _, items, _ in found)
    assert re.findall(r"<h4>(.*?)</h4>|<b>(.*?)</b>", walking) == [
        ("Crossings", ""),
        ("", "walk C1"),
        ("", "walk C2"),
        ("", "walk C3"),
        ("Streets", ""),
        ("", "walk S1"),
        ("", "walk S2"),
    ]
    assert walking.count("<ol>") == 2 and "bike" not in walking
    # A kind with nothing under it has no heading.
    assert re.findall(r"<b>(.*?)</b>", cycling) == ["bike S1", "bike S2", "bike S3"]
    assert "Crossings" not in cycling and "Show" not in walking + cycling
    page = site._study({"study": "Demo schools", "destinations": [], "priority": entries}, ())
    assert "Priority places for walking (5)" in page and "for biking (3)" in page


def test_the_shared_rule_leaves_an_unmarked_place_in_a_list_of_its_own() -> None:
    entries = [*_tagged("bike", "C1", "X1"), {"mode": "bike", "where": "old"}]
    kinds = site.top_route_places(entries, "bike")
    assert {k: [p["where"] for p in v] for k, v in kinds.items()} == {
        "Crossings": ["bike C1"],
        "": ["bike X1", "old"],
    }
    assert site.top_route_places(entries, "walk") == {}
    assert site._priorities([]) == []


def test_model_section_dates_its_estimates_by_the_ranking_not_the_summary(
    tmp_path: Path,
) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    # A ranking that records no years: no dates claimed for it.
    assert "bike crashes expected over the years used." in city and "at the rate of" not in city

    # The summary runs 2020–2021; a ranking built on 2019–2020 is dated by its own years.
    ranked = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    table = pd.read_csv(ranked).assign(first_year=2019, last_year=2020)
    table.to_csv(ranked, index=False)
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    assert "Crash data 2020–2021" in city
    assert "from the records of 2019–2020." in city and "in 2020–2021." not in city


def test_a_crash_map_that_counts_other_crashes_than_the_summary_stops_the_build(
    tmp_path: Path,
) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    source = tmp_path / "out" / "exampleton" / "exampleton-crash-map.html"

    def crash_map(inside: int, outside: int = 2) -> None:
        """A map page holding ``inside`` crashes in the city and ``outside`` beyond it."""
        rows = [{"la": True}] * inside + [{"la": False}] * outside
        source.write_text(
            f"<html><body><script>const DATA={json.dumps(rows)};</script></body></html>"
        )

    def problem() -> str:
        with pytest.raises(ValueError) as stopped:
            site.build(site.load(config, tmp_path), out, thumbnails=False)
        return str(stopped.value)

    # The made-up summary counts 13 bike crashes in Exampleton (3 + 9 + 1).
    assert site.glance(site.load(config, tmp_path).cities[0]).cyclist == 13
    # The same count, or a few more or fewer (crashes at the outline's edge): built.
    for close in (13, 16, 5, 23):
        crash_map(close)
        site.build(site.load(config, tmp_path), out, thumbnails=False)
    # Another area's crashes: none of them in the city, or far too many.
    crash_map(0, outside=40)
    assert (
        "exampleton/crash-map.html holds 0 bike crashes in Exampleton but the city's"
        " summary counts 13: was the map built from the city's own tables" in problem()
    )
    crash_map(24)
    assert "holds 24 bike crashes in Exampleton but the city's summary counts 13" in problem()
    # For a larger city the allowance is a twentieth of the summary's count.
    summary = tmp_path / "out" / "exampleton" / "summary" / "exampleton_crashes_by_year.csv"
    table = pd.read_csv(summary)
    table.loc[table.year == "All years", "Cyclist over 18"] = 996  # 1,000 in all
    table.to_csv(summary, index=False)
    for close in (950, 1050):
        crash_map(close)
        site.build(site.load(config, tmp_path), out, thumbnails=False)
    crash_map(949)
    assert "holds 949 bike crashes in Exampleton but the city's summary counts 1,000" in problem()
    # A page with no table of crashes to read, or no summary to compare with: not judged.
    assert site.map_count("<html><body>map</body></html>") is None
    assert site.map_count("<script>const DATA={broken</script>") is None
    assert site.map_count("<script>const DATA={};</script>") is None
    summary.unlink()
    crash_map(0)
    site.build(site.load(config, tmp_path), out, thumbnails=False)


def test_a_corner_is_written_as_the_crash_map_writes_it() -> None:
    """The map keys a corner by ``lat.toFixed(5)+","+lon.toFixed(5)``, and a link names
    the corner by that key, so the site must round as JavaScript does. They differ at
    an exact tie, which Python's own formatting sends to the even digit: 34.015625 is
    held exactly, the map writes 34.01563, and ``f"{34.015625:.5f}"`` is 34.01562, a
    corner the map does not have."""
    assert f"{34.015625:.5f}" == "34.01562"  # what the site wrote before
    for value, written in (
        (34.015625, "34.01563"),
        (-118.046875, "-118.04688"),
        (0.000005, "0.00001"),  # held a little above the tie
        (1.005, "1.00500"),
        (37, "37.00000"),
        (-0.0, "0.00000"),
        (-0.000001, "-0.00000"),
    ):
        assert site.as_the_map(value) == written

    node = shutil.which("node")
    if node is None:
        return
    rng = random.Random(7)
    values = [34.015625, -118.046875, 37.39577, -122.10196, 0.5**7, -(0.5**9), 179.999995]
    values += [
        whole + sixtyfourths / 64 for whole in (-122, -1, 0, 37) for sixtyfourths in range(64)
    ]
    values += [rng.uniform(-180, 180) for _ in range(500)]
    values += [round(rng.uniform(-180, 180), 5) + 0.000005 for _ in range(500)]
    script = f"console.log(JSON.stringify({json.dumps(values)}.map(v => v.toFixed(5))))"
    by_the_map = json.loads(
        subprocess.run([node, "-e", script], capture_output=True, text=True, check=True).stdout
    )
    assert [site.as_the_map(value) for value in values] == by_the_map


def test_the_cities_side_by_side_page_lists_each_city_s_own_top_corners(tmp_path: Path) -> None:
    """The regional page (#228) lists each city's top corners under its own name, linked
    to the city and, where its crash map holds the corner, to that corner on the map;
    it does not rank one city's intersections against another's."""
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    crash_map = tmp_path / "out" / "exampleton" / "exampleton-crash-map.html"
    oak = {"r": 1, "c": 1, "n": "Oak Avenue / Main Street", "lat": 37.001, "lon": -122.001}
    crash_map.write_text(
        '<html><head><meta name="crash-map-links" content="corner"></head><body>map<script>'
        f"const RANKED={json.dumps([oak])};const CIRCLES={{}};"
        'const UNUSUAL={"y": "2019–2020", "c": []};</script></body></html>'
    )
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    region = (out / "region" / "index.html").read_text()
    assert '<h2><a href="../exampleton/index.html">Exampleton</a></h2>' in region
    assert (
        '<li value="1"><a href="../exampleton/crash-map.html?view=risk&amp;'
        'corner=37.00100,-122.00100">Oak Avenue / Main Street</a></li>'
    ) in region
    # The second corner is not on the map under its number and streets: named, not linked.
    assert '<li value="2">Elm Street / Main Street</li>' in region
    assert "does not rank one city's intersections against another's" in region
    # The two rankings defined as on the city page, the guide and the map (#308).
    assert '</span></p><p class="def"><b>Risky intersections:</b> where the crash' in region
    assert (
        '<p class="def"><b>More crashes than similar intersections (“Stand-out” for short):</b> more bike crashes on record'
        in region
    )
    assert "hand-built blend" not in region  # every list here is the fitted model's
    assert "TIMS" in region
    # The home page leads there from under the table of cities and its note on what the
    # crash counts cover.
    home = (out / "index.html").read_text()
    under = home[home.index("</table></div>") :]
    assert under.index('<p class="sub coverage-note">') < under.index(
        "</p><p>To compare the cities' top intersections, see"
    )
    assert '<a href="region/index.html">cities side by side</a>.</p>' in home


def test_a_listed_corner_opens_the_crash_map_at_that_corner(tmp_path: Path) -> None:
    """Each corner a city's page lists is a link to that corner on the crash map, in the
    view that lists it, when the map holds the corner under the same number and streets."""
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    ranked = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    pd.read_csv(ranked).assign(
        background_bike_crashes=[0.2, 2.4],
        # 3 on record: 2 would be too few to be sure, even with no crash map (SL-02).
        observed_bike_crashes=[3, 3],
        chance_above_background=[0.96, 0.6],
        first_year=2019,
        last_year=2020,
    ).to_csv(ranked, index=False)
    crash_map = tmp_path / "out" / "exampleton" / "exampleton-crash-map.html"

    links = '<meta name="crash-map-links" content="corner">'

    def page(ranked_held: object, unusual_held: object, marker: str = links) -> str:
        crash_map.write_text(
            f"<html><head>{marker}</head><body>map<script>"
            f"const RANKED={json.dumps(ranked_held)};const CIRCLES={{}};"
            f"const UNUSUAL={json.dumps(unusual_held)};</script></body></html>"
        )
        site.build(site.load(config, tmp_path), out, thumbnails=False)
        return (out / "exampleton" / "index.html").read_text()

    oak = {"r": 1, "c": 1, "n": "Oak Avenue / Main Street", "lat": 37.001, "lon": -122.001}
    elm = {"r": 3, "c": 2, "n": "Elm Street / Main Street", "lat": 37.0, "lon": -122.0}
    stands = {"c": 1, "n": "Elm Street / Main Street", "lat": 37.0, "lon": -122.0}
    city = page([oak, elm], {"y": "2019–2020", "c": [stands]})
    title = ' title="Open this intersection on the crash map"'
    to_oak = (
        f'<a href="crash-map.html?view=risk&amp;corner=37.00100,-122.00100"{title}>'
        "Oak Avenue / Main Street</a>"
    )
    to_elm = (
        f'<a href="crash-map.html?view=risk&amp;corner=37.00000,-122.00000"{title}>'
        "Elm Street / Main Street</a>"
    )
    # Each with a link to its own page (corner_pages).
    page_of = (
        '<a class="sub corner-page" href="corner/{}/index.html">Page for this intersection</a>'
    )
    oak_page = page_of.format("oak-avenue-main-street")
    elm_page = page_of.format("elm-street-main-street")
    # In the list, with the roads and crashes the model saw, and the page says so.
    saw = r"Why here:</b> A main road meets [^<]*: \d bike crashes and \d car-only crashes\."
    for rank, to, own in ((1, to_oak, oak_page), (2, to_elm, elm_page)):
        assert re.search(
            f'<tr><td class="n" data-label="Rank">{rank}</td><td data-label="Intersection">'
            f"{re.escape(to)}</td>(?:(?!</tr>).)*{saw}(?:(?!</tr>).)*{re.escape(own)}",
            city,
        )
    assert "risky intersections on the map</a>. An intersection's name opens it on the map." in city
    # The corners with unusually many crashes open the map's view of those.
    assert (
        f'<td data-label="Intersection"><a href="crash-map.html?view=unusual&amp;corner=37.00000,-122.00000"{title}>'
        "Elm Street / Main Street</a>"
    ) in city
    assert (
        "See these intersections on the map</a>. An intersection's name opens it on the map. "
        in city
    )
    assert site.map_places(site.load(config, tmp_path).cities[0]) == {
        "risk": {
            (1, "Oak Avenue / Main Street"): "37.00100,-122.00100",
            (2, "Elm Street / Main Street"): "37.00000,-122.00000",
        },
        "unusual": {(1, "Elm Street / Main Street"): "37.00000,-122.00000"},
    }

    # A map made before its address could name a corner holds the same corners and
    # would ignore the name, opening on the whole list: no link, and no promise of one.
    declared = '<meta name="crash-map-links" content="corner">'
    for before in (
        "",
        '<meta name="crash-map-links" content="view">',
        '<meta name="crash-map-links" content="corners">',
        '<meta name="other" content="corner">',
        f"<!-- {declared} -->",
        f"<script>const was = '{declared}';</script>",
        f"<title>{declared}</title>",
    ):
        old = page([oak, elm], {"y": "2019–2020", "c": [stands]}, marker=before)
        assert "corner=" not in old and "name opens it" not in old
        assert re.search(
            '<tr><td class="n" data-label="Rank">1</td><td data-label="Intersection">'
            f"Oak Avenue / Main Street</td>(?:(?!</tr>).)*{saw}(?:(?!</tr>).)*{re.escape(oak_page)}",
            old,
        )
        assert "See these intersections on the map</a>." in old
    assert site.map_places(site.load(config, tmp_path).cities[0]) == {"risk": {}, "unusual": {}}

    # A place held at an exact tie is named as the map's own key has it (rounded away
    # from zero), not as Python would round it: the map would not know the other.
    tie = {"r": 1, "c": 1, "n": "Oak Avenue / Main Street", "lat": 34.015625, "lon": -118.046875}
    tied = page([tie], {"y": "", "c": []})
    assert "view=risk&amp;corner=34.01563,-118.04688" in tied
    assert "34.01562" not in tied and "118.04687" not in tied
    # A place that is not on the earth is no place: the name is plain text.
    for nowhere in (float("nan"), float("inf"), 1e30, 181):
        lost = page([{**oak, "lat": nowhere}], {"y": "", "c": []})
        assert "corner=" not in lost

    # However the element is written, and among other words of its content.
    for written in (
        "<META NAME='crash-map-links' CONTENT='corner'>",
        "<meta content=corner name=crash-map-links>",
        '<meta name="crash-map-links" content="view corner">',
    ):
        assert "view=risk&amp;corner=" in page([oak], {"y": "", "c": []}, marker=written)

    # A map made from another ranking: a corner under another number or other streets
    # is not this one, so the name is plain text and nothing promises a link.
    moved = page(
        [{**oak, "c": 2}, {**elm, "n": "Elm Street / Pine Street"}],
        {"y": "2019–2020", "c": [{**stands, "c": 4}]},
    )
    assert "corner=" not in moved and "name opens it" not in moved
    assert re.search(
        '<tr><td class="n" data-label="Rank">1</td><td data-label="Intersection">'
        f"Oak Avenue / Main Street</td>(?:(?!</tr>).)*{saw}(?:(?!</tr>).)*{re.escape(oak_page)}",
        moved,
    )
    assert "See the risky intersections on the map</a>" in moved
    # A map that says nothing usable about where a corner is gives no link either.
    for where in ({}, {"lat": "37.0", "lon": -122.0}, {"lat": True, "lon": 1}, {"lat": None}):
        bare = {key: value for key, value in oak.items() if key not in ("lat", "lon")}
        assert "corner=" not in page([{**bare, **where}], {"y": "", "c": []})
    assert "corner=" not in page("not a list", ["not", "a", "dict"])
    crash_map.write_text("<html><body>map<script>const RANKED=[{broken</script></body></html>")
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    assert "corner=" not in (out / "exampleton" / "index.html").read_text()


def test_the_rankings_are_defined_alike_on_the_pages_the_guide_and_the_map() -> None:
    # #308: one definition of each ranking wherever they are named.
    page = Path(str(resources.files("bike_safety_ca.report").joinpath("movement_map.html")))
    text = page.read_text()
    assert f'const RISKDEF="{ranking.RISKY_DEF}";' in text
    assert f'const STANDDEF="{ranking.STANDOUT_DEF}";' in text
    guide = (Path(__file__).parent.parent / "site" / "how-to.md").read_text()
    for definition in (ranking.RISKY_DEF, ranking.STANDOUT_DEF):
        name, _, rest = definition.partition(": ")
        assert f"- **{name}**: {rest}" in guide


def test_a_city_page_lists_the_corners_with_unusually_many_crashes(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    # A ranking with no background has no such list, and no card for it. Its years are
    # not recorded, so its estimates are over the years used, not per 10 years (RC-001).
    first = (out / "exampleton" / "index.html").read_text()
    assert "similar intersections" not in first and "stand-out" not in first.lower()
    assert "of bike crashes expected over the years used." in first

    ranked = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    table = pd.read_csv(ranked).assign(
        background_bike_crashes=[0.2, 2.4],
        # 3 on record: 2 would be too few to be sure, even with no crash map (SL-02).
        observed_bike_crashes=[3, 3],
        chance_above_background=[0.96, 0.6],
        first_year=2019,
        last_year=2020,
    )
    table.to_csv(ranked, index=False)
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    assert '<h2 id="unusual" title="Intersections with more bike crashes on record than' in city
    assert "In order of bike crashes expected per 10 years" in city
    assert '<th class="n">Expected per 10 years</th>' in city
    assert ">More crashes than similar intersections</h2>" in city
    # The page's wording changed with #308: each list opens on the one-line definition the
    # region page, the guide and the crash map share, and the stand-out list's years follow.
    assert (
        "It takes 2 or more bike crashes in 2019–2020, and at least a 90% chance of being above"
        in city
    )
    for text in (ranking.RISKY_DEF, ranking.STANDOUT_DEF):
        name, _, rest = text.partition(": ")
        assert f'<p class="def"><b>{name}:</b> {html.escape(rest, quote=False)} ' in city
    # Each list's method is folded after its rows (Geoff, 2026-12-22).
    risky = city[city.index('<h2 id="model"') :]
    assert risky.index('<th class="n">Rank</th>') < risky.index("How this is worked out")
    assert risky.index("How this is worked out") < risky.index("<b>Risky intersections:</b>")
    assert city.index(
        "<b>More crashes than similar intersections (“Stand-out” for short):</b>"
    ) > city.index('<h2 id="unusual"')
    # The counts cover two years and the estimates ten, so a row says its count's years, and
    # the count has no column beside the estimate's.
    risky = city[city.index('<h2 id="model"') :].split("</table>")[0]
    assert (
        risky.count("Recorded in 2019–2020: 3 bike crashes") == 2 and "Recorded</th>" not in risky
    )
    # Elm Street has 3 on record against 0.2; Oak Avenue, the top corner, is not sure enough.
    # With no crash map to read, its row still says why it is listed.
    assert (
        '<tbody><tr><td class="n" data-label="Rank">1</td><td data-label="Intersection">Elm Street / Main Street</td>'
        '<td class="why" data-label="Why here"><b class="why-label">Why here:</b> 3 bike crashes, where similar corners average about 0.2.'
        '<span class="tags"><span class="sub">Also second on the <a href="#model">risky list</a>.</span> <a class="sub corner-page" href="corner/elm-street-main-street/index.html">Page for this intersection</a></span></td></tr></tbody>'
    ) in city
    assert "Worth looking at:" not in city and "Where nothing is suggested, start" in city
    assert "It takes 2 or more bike crashes" in city
    assert "are listed, of" not in city
    # A crash map made before it could show these corners is not linked for them, nor is
    # one that holds none; one that holds them is.
    link = '<a href="crash-map.html?view=unusual">See these intersections on the map</a>'
    assert link not in city
    crash_map = tmp_path / "out" / "exampleton" / "exampleton-crash-map.html"
    for held, linked in (('{"y":"","c":[]}', False), ('{"y":"2019–2020","c":[{"c":1}]}', True)):
        crash_map.write_text(f"<html><body>map<script>const UNUSUAL={held};</script></body></html>")
        site.build(site.load(config, tmp_path), out, thumbnails=False)
        assert (link in (out / "exampleton" / "index.html").read_text()) is linked

    # A map whose crashes at a corner share something gives the corner's row that, and
    # what is worth looking at because of it.
    turning = "cyclist going straight; car or truck right turn, same direction"
    crashes: list[dict[str, object]] = [{"si": 3, "y": 2020, "pk": turning}] * 3 + [
        {"si": 9, "y": 2020, "pk": turning}
    ] * 3

    city_s = [{"si": None, "y": 2020, "sv": "4", "la": True}] * 13  # the city's own count

    def with_corner(corner: dict[str, object], shown: Sequence[dict[str, object]]) -> str:
        listed = json.dumps({"y": "2019–2020", "c": [corner]})
        crash_map.write_text(
            f"<html><body>map<script>const UNUSUAL={listed};const DATA={json.dumps([*shown, *city_s])};"
            "</script></body></html>"
        )
        site.build(site.load(config, tmp_path), out, thumbnails=False)
        return (out / "exampleton" / "index.html").read_text()

    elm: dict[str, object] = {"c": 1, "si": 3, "n": "Elm Street / Main Street"}
    said = "The other vehicle was turning right in all 3."
    found = with_corner(elm, crashes)
    assert f"where similar corners average about 0.2. {said}" in found
    assert "<b>Worth looking at:</b> separating cyclists from right-turning drivers (<a" in found
    standouts = found[found.index('id="unusual"') : found.index('id="model"')]
    assert "Where nothing is suggested" not in standouts
    # Two crashes alike are too few: the row keeps its count alone. A map whose list is
    # numbered otherwise is read as the site lists it (``as_listed``), so it says the same.
    page = with_corner(elm, [{"si": 3, "y": 2020, "pk": turning}] * 2)
    assert 'where similar corners average about 0.2.<span class="tags">' in page
    assert "turning right" not in page and "<b>Worth looking at:</b>" not in page
    assert "Where nothing is suggested" in page
    assert said in with_corner(elm | {"c": 2}, crashes)
    # A corner of streets without names is "unnamed" in the page's table of risky
    # intersections, in their table of reasons and among these corners, as on the map,
    # so it still finds its pattern there; it is never "nan".
    names: list[str | None] = [None, "Oak Avenue / Main Street"]
    table.assign(streets=pd.Series(names, dtype=object)).to_csv(ranked, index=False)
    page = with_corner(elm | {"n": "unnamed"}, crashes)
    assert said in page
    assert '<td data-label="Intersection">unnamed</td>' in page
    assert 'Also second on the <a href="#model">risky list</a>.</span>' in page
    # In the risky list too (its cells labelled for a phone).
    assert said in page
    assert page.count('<td data-label="Intersection">unnamed') == 2
    assert page.count("unnamed") == 2 and not re.search(r"\bnan\b", page)

    table.assign(chance_above_background=[0.5, 0.6]).to_csv(ranked, index=False)
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    assert (
        "No intersection in the city has more crashes than similar intersections by this test."
        in city
    )
    # A list with no corner in it keeps its place and says so, with no switch to press.
    assert "data-switch" not in city
    assert city.index('<h2 id="unusual"') < city.index('<h2 id="model"')
    # A column of young cyclists that counts none is a figure all the same: zero (RC-002).
    # With no such column nothing is said of them.
    summary = tmp_path / "out" / "exampleton" / "summary" / "exampleton_crashes_by_year.csv"
    counts = pd.read_csv(summary)
    counts.assign(**{"Cyclist 18 or under": 0}).to_csv(summary, index=False)
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    assert " <b>0</b> involved a cyclist 18 or under.</p>" in city
    counts.drop(columns="Cyclist 18 or under").to_csv(summary, index=False)
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    assert "involved a cyclist" not in (out / "exampleton" / "index.html").read_text()


def test_a_guide_to_the_site_has_its_page_and_a_link_on_every_page(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    # Without the guide's file there is no page, and no link to one.
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    assert not (out / "how-to").exists()
    assert all("how-to/" not in page.read_text() for page in out.rglob("*.html"))

    # A route map as walkbike-routes writes it now, with the place for the site's bar.
    route_map = tmp_path / "routes" / "exampleton" / "site" / "map.html"
    route_map.write_text(f"<html><body>{site.SLOT}routes</body></html>")
    (tmp_path / "how-to.md").write_text(
        "# Finding your way\n\nStart from the [list of cities](../index.html).\n\n"
        "| Part | Shows |\n| --- | --- |\n| Crash map | crashes |\n"
    )
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    guide = (out / "how-to" / "index.html").read_text()
    # Its own heading is its title and its place in the bar; its Markdown is rendered.
    assert "<title>Finding your way | " in guide and "<h1" in guide  # page, then the site
    assert "Home</a> › <b>Finding your way</b></nav>" in guide
    assert '<a href="../index.html">list of cities</a>' in guide and "<table>" in guide
    # Every page's bar links it, from wherever the page sits: the city pages, the crash
    # map, a route map, the hospital reports and the page for an address the site lacks.
    assert (out / "exampleton" / "routes-exampleton-schools" / "map.html").is_file()
    # A city's slide deck has no bar: its slides fill the window, with a link back to
    # the city's page beside the slide buttons (site/deck.py).
    pages = sorted(p for p in out.rglob("*.html") if p.parent.name != "deck")
    assert len(pages) > 9
    for page in pages:
        up = "../" * (len(page.relative_to(out).parts) - 1)
        # On the guide's pages the link is marked: as the page itself on the guide's own.
        where = page.relative_to(out).as_posix()
        here = ""
        if where.startswith("how-to/"):
            here = (
                ' aria-current="page"' if where == "how-to/index.html" else ' aria-current="true"'
            )
        # A route map's bar has its city's crash map first (issue #314), then the guide.
        crashes = (
            '<a class="crash-map" href="../crash-map.html">Exampleton crash map</a>'
            if "/routes-" in where
            else ""
        )
        assert (
            f'<nav class="site">{crashes}<a href="{up}how-to/index.html"{here}>How to use</a>'
            in page.read_text()
        ), page
    # The home page says what it is for, under its opening words.
    home = (out / "index.html").read_text()
    assert 'Start with <a href="how-to/index.html">How to use this site</a>, which' in home
    assert home.index("Start with <a") < home.index("<h2")


def test_the_street_data_page_sits_under_the_guide_and_the_credits_link_it(
    tmp_path: Path,
) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    (tmp_path / "street-data.md").write_text("# Street data\n\nShare yours.\n")
    # With no guide to put it under, there is no page and no link to one.
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    assert not (out / "how-to").exists()
    assert "street-data" not in (out / "credits" / "index.html").read_text()

    (tmp_path / "how-to.md").write_text("# Finding your way\n\nStart here.\n")
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    page = (out / "how-to" / "street-data.html").read_text()
    assert "<title>Street data | " in page and "<p>Share yours.</p>" in page
    assert '<a href="index.html">Finding your way</a> › <b>Street data</b></nav>' in page
    # The bar marks the guide as the part of the site it is in, not as the page itself.
    assert '<a href="../how-to/index.html" aria-current="true">How to use</a>' in page
    credits = (out / "credits" / "index.html").read_text()
    assert '<a href="../how-to/street-data.html">How a city can share' in credits

    # Without its file, no page and no link, guide or not: not even the guide's card
    # for it, which the guide's Markdown carries.
    (tmp_path / "how-to.md").write_text(
        "# Finding your way\n\nPick what you came to do:\n\n"
        "- **[Check a street](#check-a-street):** what has happened there.\n"
        "- **[Improve the street data](street-data.html):** share a city's data.\n\n"
        "## Check a street\n\nOpen the map.\n"
    )
    (tmp_path / "street-data.md").unlink()
    loaded = site.load(config, tmp_path)
    pages = site.build(loaded, out, thumbnails=False)
    assert not (out / "how-to" / "street-data.html").exists()
    assert "street-data" not in (out / "credits" / "index.html").read_text()
    guide = (out / "how-to" / "index.html").read_text()
    assert "street-data" not in guide and "Check a street</span>" in guide
    assert site.check(out, pages, loaded) == []

    # A link to a method page the site lacks is left as words; one it has stays a link.
    (tmp_path / "street-data.md").write_text(
        "# Street data\n\nSee [the crash map method](../methods/crashes.html) and"
        " [the hospital method](../methods/hospital.html#counts).\n"
    )
    (tmp_path / "methods").mkdir()
    (tmp_path / "methods" / "crashes.md").write_text("# How the crash map is made\n")
    loaded = site.load(config, tmp_path)
    pages = site.build(loaded, out, thumbnails=False)
    page = (out / "how-to" / "street-data.html").read_text()
    assert '<a href="../methods/crashes.html">the crash map method</a>' in page
    assert " the hospital method." in page and "methods/hospital" not in page
    assert '<a class="task" href="street-data.html">' in (out / "how-to" / "index.html").read_text()
    assert site.check(out, pages, loaded) == []


def test_the_street_data_page_names_the_site_s_contact_and_crash_credits() -> None:
    """The page asks cities to write in: it must give the address the site's foot gives,
    credit the crash records as the site does, and be linked from the guide."""
    folder = Path(__file__).parents[1] / "site"
    text = (folder / site.STREET_DATA).read_text()
    contact = yaml.safe_load((folder / "cities.yaml").read_text())["contact"]
    assert contact and f"mailto:{contact}" in text
    assert site.CRASH_CREDIT in text
    assert "](street-data.html)" in (folder / site.GUIDE).read_text()


def test_the_street_data_page_keeps_its_older_links_working() -> None:
    """Its sections were renamed and put in a new order: links to them must still land."""
    page = site._render((Path(__file__).parents[1] / "site" / site.STREET_DATA).read_text())
    ids = re.findall(r'\bid="([^"]+)"', page)
    assert len(ids) == len(set(ids))
    for old in (
        "what-this-site-is-made-from",
        "why-it-matters-a-crosswalk-that-was-mapped",
        "what-a-city-can-publish",
        "send-us-your-finished-projects",
        "licensing-let-openstreetmap-use-it",
        "how-to-fix-openstreetmap",
        "tags-for-crossings",
        "tags-for-bike-lanes",
        "finding-work-and-finding-people",
        "tell-us",
    ):
        assert old in ids, old
    assert set(re.findall(r'href="#([^"]+)"', page)) <= set(ids)


def test_phones_show_each_city_s_years_on_a_line_of_their_own() -> None:
    """Phones hid the years, so a city whose records end early looked current (#225).
    They lead the line under the name, before the links."""
    style = (Path(site.__file__).parent / "style.css").read_text()
    row = "table.index tbody tr:not(.county) > "
    # No rule of its own, so nothing hides it.
    assert row + ":nth-child(3)" not in style
    # The name and crashes come first, the line break (the row's ::after) third, and
    # the years then the links, in their own order, after it.
    assert (
        'table.index tbody tr:not(.county)::after { content: ""; order: 3; flex-basis: 100%; }'
        in style
    )
    assert row + ":nth-child(1) { order: 1;" in style
    assert row + ":nth-child(2) { order: 2;" in style
    cells = style[style.index(row + "* {") :]
    assert "order: 4;" in cells[: cells.index("}")]


def test_a_narrow_screen_keeps_a_table_s_headings_and_scrolls_it_in_its_own_box() -> None:
    """Stacking the cells hid the row of headings, so a row of figures said nothing
    about what each one was. A table keeps its columns and scrolls sideways itself."""
    style = (Path(site.__file__).parent / "style.css").read_text()
    assert ".wide { overflow-x: auto; }" in style
    narrow = style[style.index("@media (max-width: 640px)") :]
    narrow = narrow[: narrow.index("@media print")]
    # A phone hides no task's description (it is the city's answer now), and never a table's cells or its headings
    # (the home page's counties no longer fold). The words for a phone alone are hidden
    # at every width but a phone's, by a rule that falls in this stretch of the sheet.
    hidden = [line.split("{")[0].strip() for line in narrow.splitlines() if "display: none" in line]
    # A slide deck's card drops its line under the title.
    assert sorted(hidden) == sorted([".phone-only", "a.deck-card .says"])
    assert "td, th { display: block; }" not in style
    assert site._render("| a | b |\n| --- | --- |\n| 1 | 2 |").startswith(
        '<div class="wide"><table>'
    )
    assert site._render("`<table>`") == "<p><code>&lt;table&gt;</code></p>"


def test_running_text_is_narrower_than_the_column_and_a_path_can_break() -> None:
    style = (Path(site.__file__).parent / "style.css").read_text()
    # In :where(), which weighs nothing, so that the rule for a paragraph or list with a
    # picture, below, outweighs it: those keep the column.
    cap = "main :where(p, ul:not([class]), ol:not([class]), dl, blockquote) { max-width: 42em;"
    assert cap in style
    assert "main :is(p, ul, ol):has(img) { max-width: none; }" in style
    assert "code { overflow-wrap: anywhere; }" in style


def test_the_city_page_says_why_its_map_counts_a_few_more_crashes(tmp_path: Path) -> None:
    """The summary counts the crashes inside the city's outline; the map also shows
    those recorded in the city at a corner on its line, and marks them. The page gives
    that reason only when the marked crashes account for the whole difference; the
    map's higher total is given either way."""
    city = site.City("exampleton", "Exampleton", "x", tmp_path, "exampleton", "exampleton")
    look = site.Glance(years=(2015, 2026), cyclist=484)
    assert site._on_map(city, look, 489, 5) == (
        " The map shows 489: it adds 5 recorded in Exampleton at intersections on the city"
        " boundary, placed just outside it."
    )
    assert "it adds 1 recorded in Exampleton at an intersection on" in site._on_map(
        city, look, 485, 1
    )
    # Nothing when the map's count is not known, agrees, or is lower.
    assert site._on_map(city, look, None, None) == "" and site._on_map(city, look, 484, 0) == ""
    assert site._on_map(city, look, 480, 5) == ""
    # The map's total alone when it is higher and the map marks no crash outside the
    # outline: a map written before crashes were marked, or one made from newer tables
    # than the summary, with two more crashes mid-block.
    assert site._on_map(city, look, 489, None) == " The map shows 489."
    assert site._on_map(city, look, 486, 0) == " The map shows 486."
    # Three more and one of them at the edge: the total, and only what is counted.
    assert site._on_map(city, look, 487, 1) == (
        " The map shows 487, 1 of them recorded in Exampleton at an intersection on the city"
        " boundary, placed just outside it."
    )


def test_the_site_counts_the_crashes_a_map_marks_as_outside_the_outline() -> None:
    def page(rows: list[dict[str, Any]]) -> str:
        return f"<script>const DATA = {json.dumps(rows)};</script>"

    marked = [
        {"la": True, "eg": False},
        {"la": True, "eg": True},
        {"la": False, "eg": True},  # outside, and recorded in another city: not the city's
        {"la": True, "eg": True},
    ]
    assert site.map_count(page(marked)) == 3 and site.map_at_edge(page(marked)) == 2
    assert site.map_at_edge(page([{"la": True, "eg": False}])) == 0
    # A map written before crashes were marked, or a page with no table: not known.
    assert site.map_at_edge(page([{"la": True}, {"la": False}])) is None
    assert site.map_at_edge("<p>no table</p>") is None and site.map_count("<p>none</p>") is None


def test_a_download_s_size_is_given_in_kb_or_mb(tmp_path: Path) -> None:
    small, large = tmp_path / "a.pdf", tmp_path / "b.pdf"
    small.write_bytes(b"x" * 60_400)
    large.write_bytes(b"x" * 5_340_000)
    assert site._size(small) == "60 KB" and site._size(large) == "5.3 MB"
    (tmp_path / "c.pdf").write_bytes(b"x")
    assert site._size(tmp_path / "c.pdf") == "1 KB"


def test_a_report_s_stacked_panels_take_the_column_s_width() -> None:
    """A cap on their width left them narrower than the column on screens between a
    phone's width and the width at which the whole chart is shown."""
    narrow = site.SCREEN[site.SCREEN.index("@media screen and (max-width:36rem)") :]
    assert "figure svg{width:100%}" in site.SCREEN
    assert ".panels svg{margin-bottom:1rem}" in narrow and "max-width:26rem" not in site.SCREEN


def test_a_page_s_title_names_the_site_and_its_description_is_its_first_paragraph() -> None:
    made = site.Site("Bike safety in Exampleton", "", (), {}, ())
    page = site.shell(made, "Methods", "<h1>Methods</h1><p>How <b>each</b> part &amp; why.</p>", 1)
    assert "<title>Methods | Bike safety in Exampleton</title>" in page
    assert '<meta name="description" content="How each part &amp; why.">' in page
    # The home page's title is the site's name already; a page with no paragraph has
    # no description.
    home = site.shell(made, made.title, "<h1>x</h1>", 0)
    assert "<title>Bike safety in Exampleton</title>" in home and "description" not in home
    # A long first paragraph is cut at a word.
    long = site._described("<p>" + "word " * 60 + "</p>")
    assert len(long) <= 160 and long.endswith("word…")
    # Also when there is no space to cut at.
    assert site._described("<p>" + "x" * 400 + "</p>") == "x" * 159 + "…"
    # A page whose title only contains the site's name still names the site after it,
    # and the page for an unknown address is titled like the others.
    part = site.shell(made, "Bike safety in Exampleton: methods", "", 1)
    assert "<title>Bike safety in Exampleton: methods | Bike safety in Exampleton</title>" in part


def test_a_route_map_is_dressed_as_the_site(tmp_path: Path) -> None:
    """A route map copied from walkbike-routes takes the site's icon and link colour, and
    its links to the site's own pages stay in the same tab."""
    page = tmp_path / "map.html"
    own = "<style>a.tab{color:#333}</style>"
    page.write_text(f"<html><head><title>Routes</title>{own}</head><body>map</body></html>")
    site.dress_map(page, "../../")
    text = page.read_text()
    icon = '<link rel="icon" href="../../favicon.svg" type="image/svg+xml">'
    # At the end of the head, after the page's own styles, and nowhere else.
    assert text == (
        f"<html><head><title>Routes</title>{own}{icon}{site.MAP_DRESS}</head>"
        "<body>map</body></html>"
    )
    # Links take the site's colour, in the page, the map's credit and its pop-ups; the
    # map's zoom buttons, which Leaflet draws as links, are not among them.
    assert "<style>a,.leaflet-container .leaflet-control-attribution a," in site.MAP_DRESS
    assert ".leaflet-container .leaflet-popup-content a{color:#17643a}</style>" in site.MAP_DRESS
    assert ".leaflet-bar" not in site.MAP_DRESS and ".leaflet-container a{" not in site.MAP_DRESS
    # A link the page opens in a new tab stays in this one only when it leads to the
    # site's own pages, decided at the click, since the page draws its links as it goes.
    assert 'closest("a[target=_blank]")' in site.MAP_DRESS
    assert 'if(a&&a.origin===location.origin)a.removeAttribute("target")' in site.MAP_DRESS
    assert 'addEventListener("click",' in site.MAP_DRESS and ",true);</script>" in site.MAP_DRESS

    # A page that names an icon of its own keeps it and gets no second one.
    for named in (
        '<link rel="icon" href="x.svg">',
        "<link href=x.ico rel='shortcut icon'>",
        '<LINK REL="ICON" href="x.png">',
        "<link rel=icon href=x.svg>",
    ):
        page.write_text(f"<html><head>{named}</head><body>map</body></html>")
        site.dress_map(page, "../../")
        assert page.read_text() == (
            f"<html><head>{named}{site.MAP_DRESS}</head><body>map</body></html>"
        )
    # Not an icon: the word in another attribute, quoted or not, or inside another
    # name; a link in a comment or in a script; and one in the body does not count.
    for other in (
        '<link rel="stylesheet" href="icon.css">',
        "<link rel=stylesheet href=icon.css>",
        "<link rel=stylesheet href=a.css title=icon>",
        '<link rel="apple-touch-icon" href="x.png">',
        '<link rel="mask-icon" href="x.svg">',
        '<!-- <link rel="icon" href="x.svg"> -->',
        """<script>const tag = '<link rel="icon" href="x.svg">';</script>""",
        "<link rel>",
    ):
        page.write_text(
            f'<html><head>{other}</head><body><link rel="icon" href="x.svg"></body></html>'
        )
        site.dress_map(page, "../")
        assert (
            f'{other}<link rel="icon" href="../favicon.svg" type="image/svg+xml"><style>a,'
            in page.read_text()
        ), other
    # The head's end is the tag that ends it, not the same letters in one of its
    # scripts, styles or comments, on whatever line: put there, the dressing would cut
    # the script in two and stop the map from starting.
    for inside in (
        """<script>const end = "</head>";\nstart();</script>""",
        "<script>\n// </head>\n</script>\n<title>Routes</title>",
        "<!-- </head> -->\n<style>a::after{content:'</head>'}</style>",
        "<title>Routes</title>",
    ):
        for close in ("</head>", "</HEAD >", "</head\n>"):
            start = f"<!doctype html>\n<html><head>\n{inside}\n  "
            rest = f"{close}<body>map</body></html>"
            page.write_text(start + rest)
            site.dress_map(page, "../../")
            assert page.read_text() == start + icon + site.MAP_DRESS + rest, (inside, close)
    # A page with no head, or whose only "</head>" is inside a script, is left as it is.
    for bare in ("<html><body>map</body></html>", "<html><script>'</head>'</script></html>"):
        page.write_text(bare)
        site.dress_map(page, "../../")
        assert page.read_text() == bare


def test_every_map_of_a_route_study_is_dressed(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    export = tmp_path / "routes" / "exampleton" / "site"
    assert (export / "map.html").is_file()
    (export / "map.html").write_text(
        "<html><head><title>Routes</title></head>"
        '<body><div id="site-bar"></div>routes</body></html>'
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    text = (out / "exampleton" / "routes-exampleton-schools" / "map.html").read_text()
    assert text.count(site.MAP_DRESS) == 1 and text.index(site.MAP_DRESS) < text.index("</head>")
    assert '<link rel="icon" href="../../favicon.svg" type="image/svg+xml">' in text
    assert (out / "logo.svg").is_file() and '<div id="site-bar"><style>' in text
    # The crash map has its own link colour and opens nothing in a new tab: not dressed.
    assert site.MAP_DRESS not in (out / "exampleton" / "crash-map.html").read_text()


def _host_links(text: str) -> dict[str, Any] | None:
    """The block of links a route map's bar holds for walkbike-routes, read as JSON."""
    found = re.search(r'<script type="application/json" id="host-links">(.*?)</script>', text)
    return None if found is None else json.loads(found.group(1))


def test_a_route_map_links_its_places_to_the_city_s_crash_map(tmp_path: Path) -> None:
    # walkbike-routes docs/site-export.md, "Links to a crash map": the route map reads a
    # block of links from the site's bar; a crossing or street opens the crash map there.
    config = _outputs(tmp_path)
    crashes = tmp_path / "out" / "exampleton" / "exampleton-crash-map.html"
    rows = [
        {"lat": 37.01, "lon": -122.03, "la": True},
        {"lat": 36.99, "lon": -122.01, "la": False},
        {"lat": True, "lon": 5},  # not a place: left out of the corners
    ]
    rows += [{"lat": 37.0, "lon": -122.02, "la": True}] * 12  # the summary's 13 crashes
    crashes.write_text(f"<html><body><script>const DATA={json.dumps(rows)};</script></body></html>")
    export = tmp_path / "routes" / "exampleton" / "site"
    (export / "map.html").write_text('<html><body><div id="site-bar"></div>routes</body></html>')
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    text = (out / "exampleton" / "routes-exampleton-schools" / "map.html").read_text()
    links = _host_links(text)
    assert links == {
        "crash_map": {
            "area": "../crash-map.html",
            "place": "../crash-map.html#{lat},{lng},{zoom}",
            "label": "Exampleton crash map",
            "covers": [[36.99, -122.03], [37.01, -122.01]],
        }
    }
    # Inside the bar, once; the crash map's own bar has none.
    bar = text.index('<div id="site-bar">')
    assert bar < text.index('id="host-links"') < text.index("</div>routes")
    assert text.count('id="host-links"') == 1
    assert 'id="host-links"' not in (out / "exampleton" / "crash-map.html").read_text()


def test_every_route_map_s_bar_links_the_city_s_crash_map(tmp_path: Path) -> None:
    # The route map's own links to the crash map sit low in its panel or in pop-ups that
    # start hidden; the bar holds one any width shows (issue #314): first among the
    # site's links, so first in a phone's menu. The phone's bar has no button for it.
    routes = {
        **ROUTES,
        "destinations": [
            {"id": "elm", "name": "Elm Elementary", "kind": "school"},
            {"id": "oak", "name": "Oak Middle", "kind": "school"},
        ],
        "files": {"map": "map.html", "destinations": {"elm": "elm.html"}},
    }
    config = _outputs(tmp_path, routes)
    export = tmp_path / "routes" / "exampleton" / "site"
    for name in ("map.html", "elm.html"):
        (export / name).write_text('<html><body><div id="site-bar"></div>routes</body></html>')
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    folder = out / "exampleton" / "routes-exampleton-schools"
    for name in ("map.html", "elm.html"):
        text = (folder / name).read_text()
        first = '<a class="crash-map" href="../crash-map.html">Exampleton crash map</a>'
        assert f'<nav class="site">{first}<a href="../../credits/index.html">' in text
        assert f'<nav class="site-menu" aria-label="Site">{first}<a href=' in text
        assert "crash-pill" not in text and ">Crash map</a>" not in text
        # The link is to the same crash map as the route map's own (host_links).
        links = _host_links(text)
        assert links is not None and links["crash_map"]["area"] == "../crash-map.html"
        assert (folder / "../crash-map.html").is_file()
    # The crash map's own bar does not link to itself.
    crash = (out / "exampleton" / "crash-map.html").read_text()
    assert 'class="crash-map"' not in crash and 'class="crash-pill"' not in crash


def test_the_bar_crash_map_link_is_escaped_and_has_no_phone_button(tmp_path: Path) -> None:
    style = site.MAP_HEADER_STYLE
    phone = style.index("@media (max-width:480px)")
    assert "crash-pill" not in style
    # A phone's bar, and its open menu, stay above a route map's own header (z-index 1100).
    assert "position:relative;z-index:1200}" in style[phone:]
    page = tmp_path / "map.html"
    page.write_text('<html><body><div id="site-bar"></div></body></html>')
    site.add_bar(page, "../../", [("A & B", None)], crash_map=site.crash_links("../c.html", "A&B"))
    text = page.read_text()
    assert '<a class="crash-map" href="../c.html">A&amp;B crash map</a>' in text
    assert text.count("crash map</a>") == 2  # the row of links and the phone's menu
    # Without crash_map (a crash map's own bar, other pages) there is neither link.
    page.write_text('<html><body><div id="site-bar"></div></body></html>')
    site.add_bar(page, "../../", [("A", None)])
    bare = page.read_text()
    assert 'class="crash-map"' not in bare and 'class="crash-pill"' not in bare


def test_host_links_cannot_close_their_script_and_need_no_table(tmp_path: Path) -> None:
    page = tmp_path / "crash-map.html"
    page.write_text("<html><body>a map from some other source</body></html>")
    block = site.host_links(page, "../crash-map.html", "Name</script><b>")
    assert block.count("</") == 1 and block.endswith("</script>")
    links = _host_links(block)
    assert links is not None
    # Without a table of crashes to read, no corners: every place links to its own spot.
    assert links["crash_map"]["label"] == "Name</script><b> crash map"
    assert "covers" not in links["crash_map"]


def test_a_route_map_finds_its_crash_map_s_pop_ups(tmp_path: Path) -> None:
    # The crash map's pop-ups for the route map's crash layers (site/route_popups.py) are
    # written beside the crash map of a city with route maps, which find them through
    # their block of links; a city with none gets no file.
    config = _outputs(tmp_path)
    rows = [{"si": None, "lat": 37.0, "lon": -122.02, "la": True, "y": 2020}] * 13  # the summary's
    lists = (
        f'const DATA={json.dumps(rows)};const CIRCLES={{"y":"","c":[]}};'
        'const UNUSUAL={"y":"","c":[]};const SITES=[];'
    )
    for page in ("exampleton/exampleton-crash-map.html", "plainville/crash_movement_map.html"):
        (tmp_path / "out" / page).write_text(f"<html><body><script>{lists}</script></body></html>")
    export = tmp_path / "routes" / "exampleton" / "site"
    (export / "map.html").write_text('<html><body><div id="site-bar"></div>routes</body></html>')
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    text = (out / "exampleton" / "routes-exampleton-schools" / "map.html").read_text()
    links = _host_links(text)
    assert links is not None and links["crash_map"]["popups"] == "../crash-map-popups.json"
    made = json.loads((out / "exampleton" / "crash-map-popups.json").read_text())
    assert made["format"] == 1 and made["standout"] == made["risky"] == []
    assert len(made["crashes"]) == 13
    assert not (out / "plainville" / "crash-map-popups.json").exists()
    # And the short lists, written before the block of links that names them.
    assert links["crash_map"]["lists"] == "../crash-map-lists.json"
    short = json.loads((out / "exampleton" / "crash-map-lists.json").read_text())
    assert short["biking"]["standout"] == short["walking"]["risky"] == []
    assert not (out / "plainville" / "crash-map-lists.json").exists()


def test_the_bar_marks_the_part_of_the_site_a_page_is_in() -> None:
    made = site.Site("Bike safety in Exampleton", "", (), {}, ())
    index = site.shell(made, "Methods", "", 1, [("Methods", None)], part="methods")
    assert '<a href="../methods/index.html" aria-current="page">Methods</a>' in index
    inner = site.shell(
        made, "A method", "", 1, [("Methods", "index.html"), ("A method", None)], part="methods"
    )
    assert '<a href="../methods/index.html" aria-current="true">Methods</a>' in inner
    # Once in the bar and once in the phone's menu, which repeats the bar's links.
    assert inner.count("aria-current") == 2
    assert "aria-current" not in site.shell(made, "A city", "", 1, [("A city", None)])


def test_a_published_picture_gives_its_size_as_a_browser_shows_it(tmp_path: Path) -> None:
    from PIL import Image

    Image.new("RGB", (120, 80)).save(tmp_path / "map.png")
    Image.new("RGB", (460, 170)).save(tmp_path / "other.png")
    Image.new("RGB", (30, 20)).save(tmp_path / "a&b.png")
    (tmp_path / "map.svg").write_text("<svg/>")
    # Photos whose EXIF says to turn them a quarter turn: browsers turn a JPEG but not
    # a WebP, so neither is given a size.
    turned = Image.new("RGB", (480, 240))
    exif = turned.getexif()
    exif[0x0112] = 6
    for name in ("turned.jpg", "turned.webp"):
        turned.save(tmp_path / name, exif=exif)
    as_stored = Image.new("RGB", (480, 240))
    exif = as_stored.getexif()
    exif[0x0112] = 1
    as_stored.save(tmp_path / "upright.webp", exif=exif)
    published = {
        "images/map.png": tmp_path / "map.png",
        "images/map.svg": tmp_path / "map.svg",
        "images/turned.jpg": tmp_path / "turned.jpg",
        "images/turned.webp": tmp_path / "turned.webp",
        "images/upright.webp": tmp_path / "upright.webp",
        "images/a&b.png": tmp_path / "a&b.png",
        "how-to/images/guide/x.png": tmp_path / "other.png",
    }

    def read(body: str) -> str:
        return site._reading(body, "how-to", published)

    shown = read('<p><img alt="A map" src="../images/map.png" /></p>')
    assert '<img width="120" height="80" alt="A map" src="../images/map.png" />' in shown
    assert shown.startswith('<p><a class="enlarge" href="../images/map.png">')
    for name in ("turned.jpg", "turned.webp"):
        assert "width=" not in read(f'<img alt="A" src="../images/{name}" />')
    assert '<img width="480" height="240"' in read('<img alt="A" src="../images/upright.webp" />')
    # The address as the page writes it: escaped for HTML, or for a URL.
    assert '<img width="30" height="20"' in read('<img alt="A" src="../images/a&amp;b.png" />')
    assert '<img width="30" height="20"' in read('<img alt="A" src="../images/a%26b.png" />')
    # The size comes from the file the address opens in the built site: images/guide/x.png
    # beside the page, not a file of that name anywhere else.
    assert '<img width="460" height="170"' in read('<img alt="A" src="images/guide/x.png" />')
    assert "width=" not in read('<img alt="A" src="../images/guide/x.png" />')
    # Inside a link it is sized too, but not linked again.
    linked = read('<a href="x.html"><img alt="A" src="../images/map.png" /></a>')
    assert (
        linked
        == '<a href="x.html"><img width="120" height="80" alt="A" src="../images/map.png" /></a>'
    )
    # Left as they are: a picture the build does not publish, a vector picture, one
    # that gives a size, one elsewhere on the web, and any picture when the page's
    # folder and the published pictures are not given.
    for src, kept in (
        ("../images/none.png", '<img alt="A" src="../images/none.png" />'),
        ("../images/map.svg", '<img alt="A" src="../images/map.svg" />'),
        ("../images/map.png", '<img alt="A" src="../images/map.png" width="50" />'),
        ("https://example.org/map.png", '<img alt="A" src="https://example.org/map.png" />'),
    ):
        assert read(kept) == f'<a class="enlarge" href="{src}">{kept}</a>'
    assert "width=" not in site._reading('<img alt="A" src="../images/map.png" />')


def test_the_published_pictures_are_the_ones_the_build_copies(tmp_path: Path) -> None:
    from PIL import Image

    images = tmp_path / "site" / "images"
    (images / "how-to").mkdir(parents=True)
    Image.new("RGB", (10, 10)).save(images / "how-to" / "a.png")
    (images / "notes.txt").write_text("not a picture")
    made = site.Site("T", "", (), {}, (), images=images)
    assert site.published_pictures(made) == {"images/how-to/a.png": images / "how-to" / "a.png"}
    assert site.published_pictures(site.Site("T", "", (), {}, ())) == {}


def test_a_long_page_lists_its_sections_and_its_pictures_open_at_full_size() -> None:
    sections = "".join(f'<h2 id="s{n}">Part <code>{n}</code></h2><p>text</p>' for n in range(4))
    page = site._reading(f'<h1 id="t">Title</h1><p>Lead.</p>{sections}')
    # The list sits after the title and what introduces the page, before the first section.
    assert (
        page.index("<p>Lead.</p>")
        < page.index('<nav class="contents"')
        < page.index('<h2 id="s0">')
    )
    assert page.count('<li><a href="#s') == 4 and '<li><a href="#s2">Part 2</a></li>' in page
    assert page.endswith(
        '<p class="how back"><a href="#on-this-page">Back to the list of sections</a></p>'
    )
    # Its label is not a paragraph, so it is never taken for the page's description.
    assert site._described(site._reading(f'<h1 id="t">Title</h1>{sections}')) == "text"
    # Three sections are few enough to see at a glance.
    short = "".join(f'<h2 id="s{n}">Part {n}</h2>' for n in range(3))
    assert "contents" not in site._reading(f"<h1>T</h1>{short}")
    # A picture opens its own file; one already in a link is left as it is.
    shown = site._reading('<p><img alt="A map" src="images/map.png" /></p>')
    assert (
        shown
        == '<p><a class="enlarge" href="images/map.png"><img alt="A map" src="images/map.png" /></a></p>'
    )
    for linked in (
        '<p><a href="x.html"><img alt="A map" src="images/map.png" /></a></p>',
        '<p><a href="x.html">See <b>this</b> <img alt="A map" src="images/map.png" /> map</a></p>',
    ):
        assert site._reading(linked) == linked
    after = '<p><a href="x.html">x</a> <img alt="A map" src="m.png" /></p>'
    assert '</a> <a class="enlarge" href="m.png"><img' in site._reading(after)
    # A section may itself be called "On this page": the list's own id steps aside.
    own = '<h2 id="on-this-page">On this page</h2>' + sections
    clash = site._reading(f"<h1>T</h1>{own}")
    assert clash.count('id="on-this-page"') == 1 and 'id="on-this-page-list"' in clash
    assert clash.endswith('<a href="#on-this-page-list">Back to the list of sections</a></p>')
    # The linked picture keeps to the column on a phone.
    style = (Path(site.__file__).parent / "style.css").read_text()
    assert "a.enlarge > img { max-width: 100%; height: auto;" in style


def test_a_part_of_the_routes_method_leads_back_to_its_overview_and_on() -> None:
    pages = {
        "crashes": ("How the crash map is made", ""),
        "routes": ("How the route maps are made", ""),
        "routes-data": ("The data", ""),
        "routes-risk": ("Risk points", ""),
        "routes-barriers": ("Barriers", ""),
    }
    trail, steps = site._route_steps(pages, "routes-risk")
    assert trail == [
        ("Methods", "index.html"),
        ("How the route maps are made", "routes.html"),
        ("Risk points", None),
    ]
    assert (
        steps.index("Overview: How the route maps are made")
        < steps.index('<a href="routes-data.html">Previous: The data</a>')
        < steps.index('<a href="routes-barriers.html">Next: Barriers</a>')
    )
    # The first part has no previous one, the last no next; the overview and a page of
    # another method get the plain breadcrumb and no steps.
    assert "Previous" not in site._route_steps(pages, "routes-data")[1]
    assert "Next" not in site._route_steps(pages, "routes-barriers")[1]
    for name in ("routes", "crashes"):
        assert site._route_steps(pages, name) == (
            [("Methods", "index.html"), (pages[name][0], None)],
            "",
        )


def test_the_pictures_a_page_shows_are_copied_with_the_site(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    pictures = tmp_path / "images" / "how-to"
    pictures.mkdir(parents=True)
    (pictures / "crash-map.png").write_bytes(b"a picture")
    (pictures / "notes.txt").write_text("not a picture")
    guide = tmp_path / "how-to.md"
    guide.write_text("# Guide\n\n![The crash map](../images/how-to/crash-map.png)\n")
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    # The picture is at the place the guide, one folder down, names; other files stay behind.
    assert (out / "images" / "how-to" / "crash-map.png").read_bytes() == b"a picture"
    assert not (out / "images" / "how-to" / "notes.txt").exists()
    page = (out / "how-to" / "index.html").read_text()
    assert '<img alt="The crash map" src="../images/how-to/crash-map.png"' in page
    assert "main p > img { max-width: 100%;" in (out / "style.css").read_text()

    # A picture the folder lacks stops the build.
    guide.write_text("# Guide\n\n![Another](../images/how-to/missing.png)\n")
    with pytest.raises(ValueError, match="missing.png"):
        site.build(site.load(config, tmp_path), out, thumbnails=False)


WB = "https://github.com/geoff-davis/walkbike-routes/blob/main/docs"


def _route_map(data: dict[str, object]) -> str:
    """A route map page as walkbike-routes writes it: the bar's slot, then the data block."""
    return (
        f'<html><body>{site.SLOT}<script id="map-data">\nconst D={json.dumps(data)};'
        'const CREDITS=["Streets: OpenStreetMap"];const CREDIT_LINE="OSM";\n</script>'
        '<script id="map-code">show(D)</script></body></html>'
    )


def _map_data(page: Path) -> dict[str, Any]:
    text = page.read_text()
    start = text.index("const D=") + len("const D=")
    data, _ = json.JSONDecoder().raw_decode(text, start)
    return data


def _guide_study(tmp_path: Path) -> Path:
    """An export with the guide, a method page and two destinations with their own maps."""
    routes = {
        **ROUTES,
        "built": "2026-12-03",
        "destinations": [
            {"id": "Elm_School", "name": "Elm Elementary", "kind": "school"},
            {"id": "map", "name": "Map Middle", "kind": "school"},
        ],
        "files": {
            "map": "map.html",
            "destinations": {"Elm_School": "Elm_School.html", "map": "destination.map.html"},
            "methods": {"risk": {"file": "methods/risk.md", "title": "Where routes meet risk"}},
            "guide": {
                "file": "using-the-maps.md",
                "title": "How to use the route maps",
                "images": ["images/guide/barriers.png"],
            },
        },
    }
    config = _outputs(tmp_path, routes)
    export = tmp_path / "routes" / "exampleton" / "site"
    (export / "methods").mkdir()
    (export / "methods" / "risk.md").write_text("# Where routes meet risk\n\n## Points\n")
    (export / "images" / "guide").mkdir(parents=True)
    (export / "images" / "guide" / "barriers.png").write_bytes(b"a picture")
    (export / "using-the-maps.md").write_text(
        "# How to use the route maps\n\n![The barrier list](images/guide/barriers.png)\n\n"
        f"See [points]({WB}/methods/risk.md#points) and [setup]({WB}/adapting.md).\n"
    )
    menu = [
        {"name": "All schools", "href": "map.html"},
        {"name": "Elm Elementary", "href": "Elm_School.html"},
        {"name": "Map Middle", "href": "destination.map.html"},
    ]
    docs = {
        "guide": f"{WB}/using-the-maps.md",
        "risk": f"{WB}/methods/risk.md#points",
        "forecast": "https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/x.md",
    }
    for name, current in (
        ("map.html", "map.html"),
        ("Elm_School.html", "Elm_School.html"),
        ("destination.map.html", "destination.map.html"),
    ):
        pages = [{**m, "href": None if m["href"] == current else m["href"]} for m in menu]
        note = "Ends </script> here" if name == "map.html" else "plain"
        (export / name).write_text(_route_map({"docs": docs, "pages": pages, "note": note}))
    return config


def test_the_guide_comes_from_the_export_written_last(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # An export gives the day it was built and no time.  Two built the same day tied,
    # and the first listed won: the site kept the morning's guide after an export of
    # the afternoon brought a later one.  The one written last now wins a tie.
    def export(name: str, built: str, written: int) -> dict[str, Any]:
        folder = tmp_path / name
        folder.mkdir()
        (folder / "using-the-maps.md").write_text(f"# The guide of {name}\n")
        (folder / "site.json").write_text("{}")
        os.utime(folder / "site.json", (written, written))
        guide = {"file": "using-the-maps.md", "title": name}
        return {"_folder": folder, "built": built, "files": {"guide": guide}}

    morning = export("morning", "2026-12-04", 1_000)
    afternoon = export("afternoon", "2026-12-04", 2_000)
    yesterday = export("yesterday", "2026-12-03", 3_000)  # copied since, so written last
    made = types.SimpleNamespace(cities=[object()])
    for studies in ([morning, afternoon, yesterday], [yesterday, afternoon, morning]):
        monkeypatch.setattr(site, "route_studies", lambda city, found=studies: found)
        guide = site.route_guide(made)  # type: ignore[arg-type]
        assert guide is not None and guide[0] == "afternoon"
        assert guide[1] == tmp_path / "afternoon" / "using-the-maps.md"


def test_the_maps_guide_is_a_site_page_and_the_maps_link_it(tmp_path: Path) -> None:
    config = _guide_study(tmp_path)
    (tmp_path / "how-to.md").write_text(
        f"# Finding your way\n\nThe maps have [their own guide]({WB}/using-the-maps.md).\n"
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    # The guide: rendered under the site's own, its picture beside it at the address
    # it names, its link to a shipped method page made local, others left on GitHub.
    guide = (out / "how-to" / "maps.html").read_text()
    assert "<b>How to use the route maps</b>" in guide
    assert '<a href="index.html">Finding your way</a> › ' in guide
    assert 'src="images/guide/barriers.png"' in guide
    assert (out / "how-to" / "images" / "guide" / "barriers.png").read_bytes() == b"a picture"
    assert 'href="../methods/routes-risk.html#points"' in guide
    assert f'href="{WB}/adapting.md"' in guide
    # The site's own guide and the city page link it.
    assert 'href="maps.html">their own guide' in (out / "how-to" / "index.html").read_text()
    city = (out / "exampleton" / "index.html").read_text()
    assert '<a href="../how-to/maps.html">How to use the route maps</a>' in city
    # Each map's links: the guide and method pages at the site's copies, from the map's
    # folder; a link to something the site lacks left as it is.
    folder = out / "exampleton" / "routes-exampleton-schools"
    joint = _map_data(folder / "map.html")
    assert joint["docs"] == {
        "guide": "../../how-to/maps.html",
        "risk": "../../methods/routes-risk.html#points",
        "forecast": "https://github.com/geoff-davis/bike-safety-ca/blob/main/docs/x.md",
    }
    # The Destination menu opens the names the site gives the maps; an id that would
    # take the joint map's name gets its own.
    assert [p["href"] for p in joint["pages"]] == [
        None,
        "elm-school.html",
        "destination-map.html",
    ]
    elm = _map_data(folder / "elm-school.html")
    assert [p["href"] for p in elm["pages"]] == [
        "map.html",
        None,
        "destination-map.html",
    ]
    assert (folder / "destination-map.html").is_file()
    # Written back so that no string can end the script block; the bar is untouched. The
    # third script end is the bar's share control, the fourth its block of links to the
    # crash map.
    text = (folder / "map.html").read_text()
    assert "Ends <\\/script> here" in text and text.count("</script>") == 4
    assert text.count('id="host-links"') == 1
    assert text.count('<div id="site-bar"><style>') == 1


def test_a_destination_menu_link_the_site_lacks_stops_the_build(tmp_path: Path) -> None:
    config = _guide_study(tmp_path)
    page = tmp_path / "routes" / "exampleton" / "site" / "map.html"
    page.write_text(_route_map({"pages": [{"name": "Gone", "href": "gone.html"}]}))
    with pytest.raises(ValueError, match="gone.html"):
        site.build(site.load(config, tmp_path), tmp_path / "site", thumbnails=False)


@pytest.mark.parametrize("change", [{"file": "../using-the-maps.md"}, {"images": ["/etc/x.png"]}])
def test_a_guide_outside_the_export_is_refused(tmp_path: Path, change: dict[str, object]) -> None:
    config = _guide_study(tmp_path)
    folder = tmp_path / "routes" / "exampleton" / "site"
    study = json.loads((folder / "site.json").read_text())
    study["files"]["guide"].update(change)
    (folder / "site.json").write_text(json.dumps(study))
    with pytest.raises(ValueError, match="not a page in the export"):
        site.build(site.load(config, tmp_path), tmp_path / "site", thumbnails=False)


def test_a_map_with_crash_layers_is_published_with_their_credits(tmp_path: Path) -> None:
    credit = "Recorded crashes: bike crashes in police reports (California SWITRS)"
    routes = {
        **ROUTES,
        "crash_layers": ["forecast", "recorded"],
        "credits": ["Exampleton Public Works, sidewalks", credit],
    }
    config = _outputs(tmp_path, routes)
    export = tmp_path / "routes" / "exampleton" / "site"
    (export / "map.html").write_text(_route_map({"crashes": [[37.0, -122.0, 2024]]}))
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    published = out / "exampleton" / "routes-exampleton-schools" / "map.html"
    assert _map_data(published) == {"crashes": [[37.0, -122.0, 2024]]}
    assert f"<li>{credit}</li>" in (out / "credits" / "index.html").read_text()


@pytest.mark.parametrize(
    "ids",
    [("map", "destination-map"), ("index", "destination-index"), ("Elm_School", "elm-school")],
)
def test_two_destinations_published_under_one_name_stop_the_build(ids: tuple[str, str]) -> None:
    """RG-1 (Codex, route-guide round 1): one map must never be copied over another."""
    study = {
        **ROUTES,
        "destinations": [{"id": i, "name": i.upper(), "kind": "school"} for i in ids],
        "files": {"map": "map.html", "destinations": {i: f"{i}.html" for i in ids}},
    }
    with pytest.raises(ValueError, match="would both be published as"):
        site.destination_maps(study)


@pytest.mark.parametrize(
    ("kinds", "noun"),
    [
        (["school", "school"], "schools"),
        (["station", "station"], "stations"),
        (["station", "school"], "destinations"),
        (["library", "library"], "destinations"),
        ([None, None], "destinations"),
    ],
)
def test_a_study_s_links_name_its_destinations_by_their_kind(
    kinds: list[str | None], noun: str
) -> None:
    study = {**ROUTES, "destinations": [{"id": f"d{i}", "kind": k} for i, k in enumerate(kinds)]}
    assert site._noun(study) == noun


def test_the_credits_page_lists_sources_the_studies_share_once(tmp_path: Path) -> None:
    shared, local = "Streets: OpenStreetMap", "Exampleton Public Works, sidewalks"
    # The first study names the shared source twice; it is still listed once.
    config = _outputs(tmp_path, {**ROUTES, "credits": [shared, local, shared]})
    second = tmp_path / "routes" / "exampleton" / "stations"
    second.mkdir(parents=True)
    stations = {**ROUTES, "study": "Exampleton stations", "credits": [shared, "Rail map"]}
    (second / "site.json").write_text(json.dumps(stations))
    (second / "map.html").write_text("<html>routes</html>")
    text = config.read_text()
    assert text.count("routes: [routes/exampleton/site]") == 1
    config.write_text(
        text.replace(
            "routes: [routes/exampleton/site]",
            "routes: [routes/exampleton/site, routes/exampleton/stations]",
        )
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    credits = (out / "credits" / "index.html").read_text()
    assert credits.count(f"<li>{shared}</li>") == 1
    assert "Every routes study uses these:</p><ul><li>Streets: OpenStreetMap</li></ul>" in credits
    # Each count is the study's own, with the total its city's page gives (#228).
    assert (
        f"Exampleton schools (1 source of its own, 2 in all)</summary><ul><li>{local}</li>"
        in credits
    )
    assert (
        "Exampleton stations (1 source of its own, 2 in all)</summary><ul><li>Rail map</li>"
        in credits
    )
    assert "Only the shared sources" not in credits
    # A city's page still lists its studies' sources in full, each once.
    city = (out / "exampleton" / "index.html").read_text()
    assert city.count(f"<li>{shared}</li>") == 1 and local in city and "Rail map" in city
    assert "<summary>Sources for these studies (3)</summary>" in city
    # A study with only the shared sources is named, not left out.
    stations["credits"] = [shared]
    (second / "site.json").write_text(json.dumps(stations))
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    credits = (out / "credits" / "index.html").read_text()
    assert '<p class="sub">Only the shared sources: Exampleton: Exampleton stations.</p>' in credits
    assert "Exampleton stations (" not in credits


def test_studies_with_the_same_sources_have_no_list_of_their_own(tmp_path: Path) -> None:
    config = _outputs(tmp_path, {**ROUTES, "credits": ["Streets: OpenStreetMap"]})
    second = tmp_path / "routes" / "exampleton" / "stations"
    second.mkdir(parents=True)
    stations = {**ROUTES, "study": "Exampleton stations", "credits": ["Streets: OpenStreetMap"]}
    (second / "site.json").write_text(json.dumps(stations))
    (second / "map.html").write_text("<html>routes</html>")
    config.write_text(
        config.read_text().replace(
            "routes: [routes/exampleton/site]",
            "routes: [routes/exampleton/site, routes/exampleton/stations]",
        )
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    credits = (out / "credits" / "index.html").read_text()
    assert "Every routes study uses these:" in credits
    assert "uses its own" not in credits and "<details>" not in credits


def test_a_city_page_links_the_guide_sections_it_has(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    # A guide with the sections the city page points to.
    # Headings as Markdown allows them: emphasis inside, closing hashes, underlined.
    (tmp_path / "how-to.md").write_text(
        "# Using the site\n\n## Check a street _or_ intersection ##\n\nZoom in.\n\n"
        "Find walking and biking injury figures\n---\n\nOpen the county.\n\n"
        "## Find intersections to investigate\n\nOpen the list.\n\n"
        "## Look at routes to a school\n\nPick a school.\n"
    )
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    guide = (out / "how-to" / "index.html").read_text()
    for section in (
        "check-a-street-or-intersection",
        "find-walking-and-biking-injury-figures",
    ):
        assert f'href="../how-to/index.html#{section}"' in city
        assert f'id="{section}"' in guide  # the link lands on the heading
    # Each in its own section of the page.
    # The crash map's bar opens the guide at its walkthrough of the map.
    crash_map = (out / "exampleton" / "crash-map.html").read_text()
    assert (
        '<nav class="site"><a href="../how-to/index.html#check-a-street-or-intersection">'
        "How to use</a>" in crash_map
    )
    # The school walkthrough only beside a study of schools: not one of stations, nor
    # one whose destinations are not given.
    assert "#look-at-routes-to-a-school" not in city
    for kind, linked in (("school", True), ("station", False)):
        place = [{"id": "elm", "name": "Elm", "kind": kind}]
        export = tmp_path / "routes" / "exampleton" / "site" / "site.json"
        export.write_text(json.dumps({**ROUTES, "destinations": place}))
        site.build(site.load(config, tmp_path), out, thumbnails=False)
        page = (out / "exampleton" / "index.html").read_text()
        assert ('href="../how-to/index.html#look-at-routes-to-a-school"' in page) is linked
    # A section the guide lacks is not linked; the crash map's bar opens the guide's top.
    (tmp_path / "how-to.md").write_text("# Using the site\n\n## Something else\n")
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    assert "how-to/index.html#" not in (out / "exampleton" / "index.html").read_text()
    crash_map = (out / "exampleton" / "crash-map.html").read_text()
    assert '<nav class="site"><a href="../how-to/index.html">How to use</a>' in crash_map
    # With no guide, no link.
    (tmp_path / "how-to.md").unlink()
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    assert "how-to/index.html#" not in (out / "exampleton" / "index.html").read_text()


def test_pages_name_what_the_code_does_not_the_project(tmp_path: Path) -> None:
    """Readers do not know the repositories' names: links say what the code makes."""
    out = tmp_path / "site"
    site.build(site.load(_outputs(tmp_path), tmp_path), out, thumbnails=False)
    for page in out.rglob("*.html"):
        text = page.read_text()
        assert ">bike-safety-ca</a>" not in text and ">walkbike-routes</a>" not in text, page
        assert "walkbike-routes project" not in text, page


def test_the_crash_map_s_worked_example_link_goes_to_the_site_s_methods_page(
    tmp_path: Path,
) -> None:
    # #100: the key's link to the worked example names the method page's source on
    # GitHub; on the site it opens the site's own page at that section.
    from bike_safety_ca import links

    page = tmp_path / "crash-map.html"
    page.write_text(
        f'<a href="{links.CRASH_DOC}#a-worked-example">A worked example</a>'
        f'<a href="{links.CRASH_DOC}">How the map is made</a>'
    )
    methods = (Path(__file__).parents[1] / "site/methods/crashes.md").read_text()
    site.local_crash_links(page, "../", methods)
    text = page.read_text()
    assert links.CRASH_DOC not in text
    assert 'href="../methods/crashes.html#a-worked-example"' in text
    assert 'href="../methods/crashes.html"' in text
    # A page without the section keeps the link to GitHub, where it still goes somewhere.
    page.write_text(f'<a href="{links.CRASH_DOC}#a-worked-example">A worked example</a>')
    site.local_crash_links(page, "../", "# How the crash map is made\n\n## Limits\n")
    assert f'href="{links.CRASH_DOC}#a-worked-example"' in page.read_text()


def test_a_method_page_s_link_to_another_works_on_github_and_on_the_site() -> None:
    # CH-003: crashes.md linked to risky-intersections.html, which the site has but the
    # repository does not, so the link was broken where the Markdown is read on GitHub.
    folder = Path(__file__).parents[1] / "site/methods"
    named = re.findall(r"\]\(([\w-]+\.(?:md|html))[#)]", (folder / "crashes.md").read_text())
    # The city-line paragraph links its section there too (site review 3, M4).
    assert set(named) == {"risky-intersections.md", "walking-intersections.md"}
    assert all((folder / n).is_file() for n in named)
    pages = {"crashes": ("", ""), "risky-intersections": ("", "")}
    body = (
        '<a href="risky-intersections.md">a</a><a href="crashes.md#limits">b</a>'
        '<a href="elsewhere.md">c</a><a href="https://example.org/risky-intersections.md">d</a>'
    )
    assert site._sibling_links(body, pages) == (
        '<a href="risky-intersections.html">a</a><a href="crashes.html#limits">b</a>'
        # A file the site has no page for, and a link to anywhere else, are kept.
        '<a href="elsewhere.md">c</a><a href="https://example.org/risky-intersections.md">d</a>'
    )


def test_the_crash_map_s_model_links_go_to_the_site_s_methods_page(tmp_path: Path) -> None:
    # "How the model works" opened the technical write-up on GitHub; on the site it opens
    # the plain-language methods page, which links on to the write-up.
    from bike_safety_ca import links

    page = tmp_path / "crash-map.html"
    new = "#56-more-crashes-than-similar-intersections"
    older, old = "#56-more-crashes-than-similar-corners", "#56-corners-with-unusually-many-crashes"
    page.write_text(
        f'<a href="{links.MODEL_DOC}">How the model works</a>'
        f'<a href="{links.MODEL_DOC}{new}">How these intersections</a>'
        # A map made before either renaming of the section (#132, then "intersections" for
        # "corners") links to the heading it had then.
        f'<a href="{links.MODEL_DOC}{older}">How these corners</a>'
        f'<a href="{links.MODEL_DOC}{old}">How these corners</a>'
    )
    before = page.read_text()
    methods = (Path(__file__).parents[1] / "site/methods/risky-intersections.md").read_text()
    site.local_model_links(page, "../", methods)
    text = page.read_text()
    assert links.MODEL_DOC not in text
    assert 'href="../methods/risky-intersections.html"' in text
    there = 'href="../methods/risky-intersections.html#more-crashes-than-similar-intersections"'
    assert text.count(there) == 3
    # Links to the section's old id, on the site and in the write-up, still find it.
    from html.parser import HTMLParser

    class Ids(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.found: list[tuple[str, str]] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            self.found += [(tag, v or "") for k, v in attrs if k == "id"]

    ids = Ids()
    ids.feed(site._render(methods))
    old_ids = ("corners-with-unusually-many-crashes", "more-crashes-than-similar-corners")
    held = [tag for tag, id_ in ids.found if id_ in old_ids]
    assert held == ["span", "span"]
    assert ("h2", "more-crashes-than-similar-intersections") in ids.found
    # Raw HTML in a page's Markdown is still shown as text, not made an element.
    assert "&lt;a id=" in site._render(
        '<a id="x"></a>\n\n## More crashes than similar intersections\n'
    )
    write_up = (Path(__file__).parents[1] / "docs/forecasting_model.md").read_text()
    assert '<a id="56-corners-with-unusually-many-crashes"></a>' in write_up
    assert '<a id="56-more-crashes-than-similar-corners"></a>' in write_up
    assert "### 5.6 More crashes than similar intersections\n" in write_up
    # A methods page without the section: that link keeps going to the write-up's,
    # rather than to a place on the page that is not there.
    for source in (
        "# Ranking\n\n## The idea\n",
        # A bare "##" before the words is an empty heading, not this section.
        "# Ranking\n\n##\nMore crashes than similar intersections\n",
    ):
        page.write_text(before)
        site.local_model_links(page, "../", source)
        text = page.read_text()
        assert 'href="../methods/risky-intersections.html"' in text
        assert f'href="{links.MODEL_DOC}{new}"' in text and f'href="{links.MODEL_DOC}{old}"' in text
    # The heading written another way, with the same id once published, is found.
    for source in (
        "# Ranking\n\nMore crashes than similar intersections\n-----\n",
        "# Ranking\n\n## More crashes than *similar* intersections\n",
    ):
        page.write_text(before)
        site.local_model_links(page, "../", source)
        assert links.MODEL_DOC not in page.read_text()


def test_a_city_page_says_where_the_records_end_and_how_to_credit_it(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton" / "summary"
    # The area's records run later than the city's last crash: the later month is shown.
    for prefix, last in (("area", "2021-09"), ("exampleton", "2021-06")):
        pd.DataFrame({"span": ["all"], "first": ["2020-01"], "last": [last]}).to_csv(
            folder / f"{prefix}_records.csv", index=False
        )
    out = tmp_path / "site"
    built = site.load(config, tmp_path)
    site.build(built, out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    assert "Crash data 2020–2021, records to September 2021 · built" in city
    # The line to paste has a section of its own (#228), not "To credit this page:".
    assert '<p class="cite">Bike crashes in Exampleton' in city
    assert "from crash records 2020 to September 2021 in TIMS" in city
    # With no table of months the page says only the years, and credits by year.
    plain = (out / "plainville" / "index.html").read_text()
    assert "records to" not in plain and "from crash records 2020 to 2021 in TIMS" in plain


def test_the_injury_figures_task_keeps_its_old_link() -> None:
    """Its heading now says walking too; people may have the address it had before."""
    page = site._render(Path("site/how-to.md").read_text())
    assert (
        '<span id="find-bicycle-injury-figures"></span>'
        '<h2 id="find-walking-and-biking-injury-figures">' in page
    )
    assert page.count('href="#find-walking-and-biking-injury-figures"') == 1


def test_the_model_text_fits_what_the_ranking_gives(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    ranked = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    table = pd.read_csv(ranked)
    # An older ranking with a background but no years: the unusual corners' counts are
    # not set against a figure per 10 years, since the risky list has none.
    undated = table.drop(columns=["first_year", "last_year"], errors="ignore").assign(
        background_bike_crashes=[0.2, 2.4], chance_above_background=[0.96, 0.6]
    )
    undated.to_csv(ranked, index=False)
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    assert ">More crashes than similar intersections</h2>" in city
    assert "not the risky intersections' figure" not in city
    # The hospital figures follow the crash counts, and say so.
    assert (
        "</svg>Walking and biking injuries across the county</h2><p>How many people are hurt"
        " walking and biking, from hospital and police records, for Example County as a whole"
        " and for California. Most hospital figures count people by where they live, and"
        " police figures by where the crash happened. Don’t add these figures to the counts"
        " above.</p>" in city
    )
    # The hand-built blend gives no expected count, and the page promises none.
    table.assign(expected_bike_crashes=float("nan")).to_csv(ranked, index=False)
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    assert "expected per 10 years at a corner like it" not in city
    # Nor does the list's definition call it an estimate (#308), here or across the region.
    assert "<b>Risky intersections:</b> here the crash model could not be fitted" in city
    assert "the crash model estimates the most bike crashes" not in city
    assert "The crash counts cover" not in city
    region = (out / "region" / "index.html").read_text()
    assert (
        '<p class="sub">In Exampleton, the crash model could not be fitted, so the risky'
        " intersections are put in order by a hand-built blend of their crash records"
    ) in region


def test_a_crash_map_s_street_names_are_read_once_each_in_order() -> None:
    page = (
        "<script>const STREETS={},LABELS="
        '[["oak Avenue",34.1,-118.1,0],["Elm Street",34.1,-118.2,1.5],["oak Avenue",34.2,-118.1,0],'
        '["",34.3,-118.3,0]];</script>'
    )
    assert site.map_streets(page) == ["Elm Street", "oak Avenue"]
    assert site.map_streets("<html>no table</html>") == []
    assert site.map_streets("const LABELS=[[broken") == []


def test_the_home_page_starts_with_four_tasks(tmp_path: Path) -> None:
    # #306: each task reaches where it starts without scanning the table of cities.
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    home = (out / "index.html").read_text()
    tasks = home[home.index('<h2 id="tasks">') : home.index('<h2 id="cities">')]
    titles = re.findall(r"<h3>([^<]+)</h3>", tasks)
    assert titles == [title for _, title, _ in site.HOME_TASKS]
    assert 'Or compare <a href="region/index.html">cities side by side</a>' in tasks
    # Each task has its picture; a menu of cities, up under the search and before the map
    # (Geoff, 2026-12-23), opens a city's page and, with no script, leads to the table of
    # cities. A second one over the tasks fills them (pick.js), and is hidden without it.
    assert tasks.count('<div class="task-ic"><svg ') == 4
    assert home.count('<form class="pick" action="#cities">') == 1
    assert '<div class="pick" id="task-pick" hidden><label for="task-city">' in tasks
    menus = re.findall(r'<select id="([^"]+)">(.*?)</select>', home)
    assert [name for name, _ in menus] == ["pick-city", "task-city"]
    assert menus[0][1] == menus[1][1]  # pick.js keeps them on the same choice
    assert home.count('<button type="button" class="locate" hidden>') == 2
    assert home.count('<p class="sub located" role="status"></p>') == 2
    intro = home[home.index('<div class="intro">') : home.index('<div class="at-a-glance">')]
    assert intro.index('id="find"') < intro.index('<form class="pick"')
    assert '<label for="pick-city">Or pick a city</label><select id="pick-city">' in intro
    assert '<button type="submit">See city overview</button>' in intro
    for city in ("exampleton", "plainville"):
        assert f'<option value="{city}/index.html"' in intro
    assert tasks.count('<a href="#cities" data-plain>All cities</a>') == 3
    assert '<a href="#hospital">All counties</a>' in tasks
    for _, _, what in site.HOME_TASKS:
        assert f'<p class="answer"><b></b> <span>{what}</span></p>' in tasks
    # Every city has a crash map; only Exampleton is ranked and has a route study.
    kept = re.search(r'id="city-answers">(.*?)</script>', tasks)
    assert kept
    held = json.loads(kept.group(1))
    assert set(held) == {"exampleton", "plainville"}
    to = {name: [a["h"] for a in answers] for name, answers in held.items()}
    assert to["exampleton"][0] == "exampleton/crash-map.html"
    assert to["plainville"][0] == "plainville/crash-map.html"
    assert to["exampleton"][1].startswith("exampleton/index.html#")
    assert to["exampleton"][2] == "exampleton/index.html#routes"
    page = (out / "exampleton" / "index.html").read_text()
    for link in to["exampleton"][1:3]:
        assert f'id="{link.split("#")[1]}"' in page
    # What a city lacks is said, with no link.
    assert to["plainville"][1:3] == ["", ""]
    assert held["plainville"][2]["t"] == "No route study for Plainville yet"
    # Each task leads to its part of the guide when the guide has one.
    for section, _, _ in site.HOME_TASKS:
        assert (f'href="how-to/index.html#{section}"' in tasks) == site._in_guide(
            site.load(config, tmp_path), section
        )
    # Between the figures and the table: the search stays first.
    assert home.index('<form class="find"') < home.index('<div class="tasks">')
    # What the headline total covers, in one line under the figures, and in full over the
    # table of cities.
    assert (
        '<p class="sub coverage">Records run to 2021; most hospital figures count each county\'s'
        ' residents. <a href="#cities">More</a></p>'
    ) in home
    table = home[home.index('<h2 id="cities">') :]
    assert "The crash total counts bike injury crashes police" in table
    assert (
        "Most hospital figures count each county's residents, wherever they were hurt. The county"
        " pages also count people treated at the county's hospitals, wherever they live." in table
    )


def test_the_home_page_figures_stand_beside_its_opening_at_a_desktop_width(
    tmp_path: Path,
) -> None:
    # #315: the opening (title, lead, guide line, search) and the figures are two blocks of
    # one row, so at a desktop width the figures fill the right half instead of a gap.
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    home = (out / "index.html").read_text()
    opening = home[home.index('<div class="opening">') : home.index('<h2 id="tasks">')]
    intro = opening[: opening.index('<div class="at-a-glance">')]
    assert '<div class="intro"><h1>' in intro and '<form class="find"' in intro
    side = opening[opening.index('<div class="at-a-glance">') :]
    assert '<div class="figures">' in side
    assert '<p class="sub coverage">' in side
    css = (out / "style.css").read_text()
    wide = css[css.index("@media (min-width: 860px) {\n  div.opening") :]
    assert "grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr)" in wide[: wide.index("\n}")]
    # The site's other "glance" box (a city's) keeps its own look.
    assert ".glance {" in css and "div.glance" not in css


def test_a_draft_study_and_a_reporting_warning_share_one_caution_look() -> None:
    # #315: the draft label takes the warning box's yellow, edge and ink, and the reporting
    # note under a city's crash map its edge and triangle color.
    css = (Path(site.__file__).parent / "style.css").read_text()

    def rule(selector: str) -> str:
        start = css.index(selector + " {")
        return css[start : css.index("}", start)]

    draft, warn = rule(".draft"), rule(".warn")
    for part in ("background: #fdf6e0", "color: #4d3a00", "border: 1px solid #e3c766"):
        assert part in draft and part in warn
    assert "border-left: 3px solid #e3c766" in rule("div.reporting")
    assert "color: #8a6a00" in rule("div.reporting svg.warn-ic")


def test_a_city_with_missing_reports_has_a_mark_beside_its_count(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    city = site.City("a", "Exampleton", "example", tmp_path, "a", "a")
    look = types.SimpleNamespace(years=(2015, 2024), cyclist=521)
    monkeypatch.setattr(site, "glance", lambda _: look)
    assert "missing" not in site._city_row(city, 521)
    monkeypatch.setattr(site, "reporting_caution", lambda _: "Reports for 2023 appear short.")
    row = site._city_row(city, 521)
    assert '<span class="sub missing" title="Reports for 2023 appear short.">' in row
    assert row.index("521") < row.index("some reports missing") < row.index("2015–2024")


def test_the_home_page_says_when_cities_records_end_in_different_years() -> None:
    def city(name: str, end: int) -> types.SimpleNamespace:
        return types.SimpleNamespace(name=name, years=(2015, end))

    looks = {"a": city("A", 2025), "b": city("B", 2026)}
    original = site.glance
    try:
        site.glance = lambda c: looks[c.id]  # type: ignore[assignment,return-value]
        made = [types.SimpleNamespace(id="a"), types.SimpleNamespace(id="b")]
        assert "differ by city, from 2025 to 2026" in site._coverage(made)  # type: ignore[arg-type]
        assert "The latest records are from 2025." in site._coverage(made[:1])  # type: ignore[arg-type]
    finally:
        site.glance = original


def test_the_home_page_searches_cities_schools_and_the_streets_on_each_map(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    routes = {
        **ROUTES,
        "destinations": [
            {"id": "elm", "name": "Elm Elementary", "kind": "school"},
            {"id": "oak", "name": "Oak Middle", "kind": "school"},
            {"id": "pine", "name": "Pine High"},  # no map of its own, and no kind
        ],
        "files": {"map": "map.html", "destinations": {"elm": "elm.html", "oak": "oak.html"}},
    }
    config = _outputs(tmp_path, routes)
    export = tmp_path / "routes" / "exampleton" / "site"
    for name in ("elm", "oak"):
        (export / f"{name}.html").write_text(f"<html><body>{name}</body></html>")
    (tmp_path / "out" / "exampleton" / "exampleton-crash-map.html").write_text(
        '<html><body><script>const LABELS=[["Main Street",34.1,-118.1,0],'
        '["Ash Lane",34.1,-118.2,0]];</script></body></html>'
    )
    # The corners the map holds, risky first, a corner in both lists once (#307).
    real = site.map_places
    # Only those the page lists, by number and streets together (SEARCH-02): a corner on
    # the map alone, or another name at a listed number, is left out.
    held = {
        "risk": {
            (1, "Oak Avenue / Main Street"): "34.1,-118.1",
            (2, "Elm Street / Main Street"): "34.2,-118.2",
            (2, "Birch Road / Main Street"): "34.4,-118.4",
            (6, "Sixth Street / Main Street"): "34.3,-118.3",
        },
        "unusual": {(1, "Oak Avenue / Main Street"): "34.1,-118.1"},
    }
    monkeypatch.setattr(
        site, "map_places", lambda city: held if city.id == "exampleton" else real(city)
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    index = json.loads((out / "search.json").read_text())
    assert index["corners"] == [
        [
            "Oak Avenue / Main Street",
            "Exampleton",
            "exampleton/crash-map.html?view=risk&corner=34.1,-118.1",
        ],
        [
            "Elm Street / Main Street",
            "Exampleton",
            "exampleton/crash-map.html?view=risk&corner=34.2,-118.2",
        ],
    ]
    # Counties with a hospital page, which the site writes for a county with a city.
    loaded = site.load(config, tmp_path)
    assert index["counties"] == [
        [k.name, f"county/{k.id}/index.html"]
        for k in loaded.counties.values()
        if k.hospital and any(c.county == k.id for c in loaded.cities)
    ]
    for name, page in index["counties"]:
        assert (out / page).is_file(), name
    assert index["cities"] == [
        ["Exampleton", "exampleton/index.html"],
        ["Plainville", "plainville/index.html"],
    ]
    study = "exampleton/routes-exampleton-schools"
    assert index["places"] == [
        ["Elm Elementary", "school", "Exampleton", f"{study}/elm.html"],
        ["Oak Middle", "school", "Exampleton", f"{study}/oak.html"],
        ["Pine High", "destination", "Exampleton", f"{study}/map.html"],
    ]
    # Plainville's map has no street names, so it has no entry.  Each name carries the
    # bike crashes at its ranked corners: the fixture's ranking has 5 on Main Street.
    assert index["streets"] == [
        ["Exampleton", "exampleton/crash-map.html", ["Ash Lane", "Main Street"], [0, 5]]
    ]
    home = (out / "index.html").read_text()
    assert '<label for="find">Find a city, county, school, street or intersection</label>' in home
    assert '<script src="search.js" defer></script>' in home
    assert (out / "search.js").read_text().startswith("// The home page's search")


def test_search_matches_destinations_to_their_maps_by_id_not_name(tmp_path: Path) -> None:
    routes = {
        **ROUTES,
        "destinations": [
            {"id": "pine-n", "name": "Pine School", "kind": "school"},
            {"id": "pine-s", "name": "Pine School", "kind": "school"},
            {"id": "pine-w", "name": "Pine School", "kind": "school"},  # the study's map
        ],
        "files": {"map": "map.html", "destinations": {"pine-n": "n.html", "pine-s": "s.html"}},
    }
    config = _outputs(tmp_path, routes)
    export = tmp_path / "routes" / "exampleton" / "site"
    for name in ("n", "s"):
        (export / f"{name}.html").write_text(f"<html><body>{name}</body></html>")
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    places = json.loads((out / "search.json").read_text())["places"]
    study = "exampleton/routes-exampleton-schools"
    assert [p[3] for p in places] == [
        f"{study}/pine-n.html",
        f"{study}/pine-s.html",
        f"{study}/map.html",
    ]


# The home page's search script in node, with a stand-in page: the field, its form, the
# status line and the list; fetch answers when released.
SEARCH_PAGE = """
function el(){return {textContent:"",kids:[],on:{},focus(){globalThis.focused=this;if(this.on.focus)this.on.focus();},
  addEventListener(n,f){this.on[n]=f;},appendChild(c){this.kids.push(c);},
  querySelector(){const li=this.kids[0];return li?li.kids[0]:null;}};}
const box=el(),list=el(),say=el(),form=el();box.form=form;box.value="";
Object.defineProperty(list,"textContent",{set(){this.kids=[];},get(){return "";}});
globalThis.document={getElementById:id=>({find:box,found:list,findsay:say})[id],
  createElement:()=>el()};
globalThis.location={href:"index.html"};
let release;
globalThis.fetch=()=>new Promise(r=>{release=()=>r({ok:true,json:()=>INDEX});});
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_enter_while_the_search_loads_opens_the_first_match_when_it_comes() -> None:
    index = {
        "cities": [["Exampleton", "exampleton/index.html"]],
        "places": [["Elm School", "school", "Exampleton", "exampleton/routes-x/elm.html"]],
        "streets": [["Exampleton", "exampleton/crash-map.html", ["Elm Street"]]],
    }
    script = (Path(site.__file__).parent / "search.js").read_text()
    run = (
        f"const INDEX={json.dumps(index)};{SEARCH_PAGE}{script}"
        "box.on.focus();box.value='elm';box.on.input();"
        "form.on.submit({preventDefault(){}});"
        "const waiting=[say.textContent,location.href];release();"
        "setTimeout(()=>console.log(JSON.stringify({waiting,href:location.href,"
        "say:say.textContent,found:list.kids.filter(li=>li.className!=='cover').length})),0);"
    )
    out = subprocess.run(
        [shutil.which("node") or "node", "-"], input=run, capture_output=True, text=True
    )
    assert out.returncode == 0, out.stderr[-2000:]
    got = json.loads(out.stdout)
    # Before the index comes the page says it is loading and stays put; then the school,
    # first of the two matches, opens.
    assert got["waiting"] == ["Loading the search…", "index.html"]
    assert got["href"] == "exampleton/routes-x/elm.html"
    assert got["say"] == "2 matches." and got["found"] == 2


def _search_run(index: dict[str, Any], steps: str) -> Any:
    script = (Path(site.__file__).parent / "search.js").read_text()
    run = f"const INDEX={json.dumps(index)};{SEARCH_PAGE}{script}{steps}"
    out = subprocess.run(
        [shutil.which("node") or "node", "-"], input=run, capture_output=True, text=True
    )
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout)


SUBMIT = "form.on.submit({preventDefault(){}});"
REPORT = (
    "setTimeout(()=>console.log(JSON.stringify({href:location.href,say:say.textContent,"
    "found:list.kids.filter(li=>li.className!=='cover').map(li=>li.kids[0].href),"
    "cover:list.kids.some(li=>li.className==='cover')})),0);"
)


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_search_lists_the_name_as_typed_before_others_that_start_alike() -> None:
    # Alphabetically Market Avenue and Market Drive come first; typed "market street",
    # the street of that name leads (#221).
    index = {
        "cities": [],
        "places": [],
        "streets": [
            ["Aton", "aton/crash-map.html", ["Market Avenue", "Market Drive"]],
            ["Beeton", "beeton/crash-map.html", ["Market Street", "Market Street East"]],
        ],
    }
    got = _search_run(
        index, "box.on.focus();box.value='market street';box.on.input();release();" + REPORT
    )
    names = [h.split("#")[0] for h in got["found"]]
    assert names[0].startswith("beeton/") and len(names) == 4
    assert got["say"] == "4 matches."


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_streets_that_match_alike_are_listed_by_their_crashes() -> None:
    # Alphabetically Castro Avenue comes first; Castro Street has more crashes at its
    # ranked corners, so it leads (site review 3).  An index without counts still works.
    index = {
        "cities": [],
        "places": [],
        "streets": [
            ["Aton", "aton/crash-map.html", ["Castro Avenue"], [1]],
            ["Beeton", "beeton/crash-map.html", ["Castro Street"], [40]],
            ["Ceeton", "ceeton/crash-map.html", ["Castro Court"]],
        ],
    }
    got = _search_run(index, "box.on.focus();box.value='castro';box.on.input();release();" + REPORT)
    assert [h.split("/")[0] for h in got["found"]] == ["beeton", "aton", "ceeton"]


def test_street_crashes_sum_each_street_s_ranked_corners(tmp_path: Path) -> None:
    folder = tmp_path / "ranking"
    folder.mkdir()
    pd.DataFrame(
        {
            "streets": ["Castro Street / Elm Street", "Castro Street / Oak Road", None],
            "observed_bike_crashes": [3, 4, 9],
        }
    ).to_csv(folder / "intersection_ranking.csv", index=False)
    city: Any = types.SimpleNamespace(folder=tmp_path)
    assert site.street_crashes(city) == {"castro street": 7, "elm street": 3, "oak road": 4}
    assert site.street_crashes(types.SimpleNamespace(folder=tmp_path / "none")) == {}  # type: ignore[arg-type]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_an_enter_waiting_for_the_search_is_dropped_when_the_field_changes() -> None:
    index = {
        "cities": [["Oakton", "oakton/index.html"]],
        "places": [["Elm School", "school", "Oakton", "oakton/routes-x/elm.html"]],
        "streets": [],
    }
    # Enter on "elm", then "oak" typed before the index comes: nothing opens (HS-004).
    edited = _search_run(
        index,
        f"box.on.focus();box.value='elm';{SUBMIT}box.value='oak';box.on.input();release();{REPORT}",
    )
    # The list is for "oak": the city, then its school (found by its city's name).
    assert edited["href"] == "index.html"
    assert edited["found"] == ["oakton/index.html", "oakton/routes-x/elm.html"]
    # Enter on an empty field opens nothing, even once the index has come.
    empty = _search_run(index, f"box.on.focus();{SUBMIT}release();{REPORT}")
    assert empty["href"] == "index.html"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_a_name_found_in_many_cities_is_narrowed_by_the_city_s_name() -> None:
    towns = [f"Town {i:02}" for i in range(1, 14)]
    index = {
        "cities": [],
        "places": [],
        "streets": [[t, f"t{i}/crash-map.html", ["Main Street"]] for i, t in enumerate(towns)],
    }
    steps = (
        "box.on.focus();release();setTimeout(()=>{box.value=%s;box.on.input();" + REPORT + "},0);"
    )
    many = _search_run(index, steps % "'main street'")
    assert len(many["found"]) == 12 and "add the city's name" in many["say"]
    one = _search_run(index, steps % "'main street town 13'")
    assert one["found"] == ["t12/crash-map.html?find=Main%20Street"] and one["say"] == "1 match."


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_a_name_in_another_script_is_found_and_breaks_nothing() -> None:
    index = {
        "cities": [],
        "places": [],
        "streets": [["Exampleton", "e/crash-map.html", ["Oak Road", "北門"]]],
    }
    steps = (
        "box.on.focus();release();setTimeout(()=>{box.value=%s;box.on.input();" + REPORT + "},0);"
    )
    # Found by the city: both streets, where a name of no a-z words broke the order (HS-007).
    both = _search_run(index, steps % "'exampleton'")
    assert both["say"] == "2 matches." and len(both["found"]) == 2
    one = _search_run(index, steps % "'北門'")
    assert one["found"] == ["e/crash-map.html?find=%E5%8C%97%E9%96%80"]


def test_a_city_page_warns_of_a_lasting_fall_in_police_reports(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    folder = tmp_path / "out" / "exampleton" / "summary"
    pd.DataFrame(
        {
            "reporting_agency": ["0042"],
            "share": [0.7],
            "from_year": [2021],
            "before": [120.0],
            "after": [9.0],
        }
    ).to_csv(folder / "exampleton_reporting.csv", index=False)
    # A table with no falls says nothing.
    pd.DataFrame(columns=["reporting_agency", "from_year", "before", "after"]).to_csv(
        tmp_path / "out" / "plainville" / "summary" / "plainville_reporting.csv", index=False
    )
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    why = (
        # The site's one sentence on the reporting leads (checks.reporting.caution): 120 a
        # year to 9 is a fall of over 90%, so "nearly all".
        f'<div class="reporting" id="reporting"><p class="why">{site.WARN_ICON}<span>Some police reports'
        " appear to be missing. Since 2021, the state records may lack nearly all of one police"
        " agency&#x27;s crash reports in Exampleton. The real number of crashes in those years"
        " is probably higher than shown, and a drop does not mean the streets got"
        " safer.</span></p>"
        '<figure class="years"><figcaption>Police-reported injury crashes involving all road'
        " users in Exampleton, by year</figcaption><svg"
    )
    warning = (
        '<p class="detail">Police reporting appears to have changed around'
        " 2021. Fewer crash reports in Exampleton have come from one police agency since then:"
        " about 9 a year, against about 120 a year before."
    )
    # Why the chart is shown, then what it counts, before the first count; the agency's
    # detail under the bars (#309).
    assert why in city and warning in city
    # And in a short line above the lists, never in a fold, with a link to all that.
    short = city.index('<p class="short-reports">')
    assert (
        short < city.index('class="toplists"')
        and "<details" not in city[city.index("<h1>") : short]
    )
    assert '<a href="#reporting">See which years</a>' in city
    assert '<details class="fold"><summary>Which years have missing reports</summary>' + why in city
    assert city.index(why) < city.index("</figure>") < city.index(warning)
    # A quiet note under the crash map's way in (issue #148), not a warning over it.
    assert city.index("Open the crash map</a>") < city.index(why)
    assert city.index("Open the crash map</a>") < city.index(warning)
    assert 'class="warn"' not in city
    assert "2020: 15, 2021: 18." in city
    assert 'class="reporting"' not in (out / "plainville" / "index.html").read_text()
    # Short years with no department's lasting fall still give the block, with the
    # caution and no agency detail (RW-01).
    pd.DataFrame({"year": [2022], "level": [0.2], "tier": ["short"]}).to_csv(
        tmp_path / "out" / "plainville" / "summary" / "plainville_reporting_years.csv", index=False
    )
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    plain = (out / "plainville" / "index.html").read_text()
    assert (
        f'<div class="reporting" id="reporting"><p class="why">{site.WARN_ICON}<span>Some police reports'
        " appear to be missing. For 2022, the state records may lack half or more of the"
        " Plainville police&#x27;s crash reports. The real number of crashes in that year"
    ) in plain
    assert 'class="detail"' not in plain
    # With no yearly table, no chart: the line does not point to one, and the agency's
    # detail is still there (RC-01).
    (folder / "exampleton_crashes_by_year.csv").unlink()
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    assert "Why this chart" not in city and '<figure class="years">' not in city
    assert (
        f'<p class="why">{site.WARN_ICON}<span>Some police reports appear to be missing.'
        " Since 2021, the state records may lack nearly all of one police agency&#x27;s crash"
        " reports in Exampleton. The real number of crashes in those years is probably higher"
        " than shown, and a drop does not mean the streets got safer.</span></p>"
        '<p class="detail">Police reporting appears to have changed around 2021.'
    ) in city


def test_a_city_page_whose_police_stopped_filing_says_so_where_its_records_end(
    tmp_path: Path,
) -> None:
    # #191: the records end early because a department stopped filing; the date line says
    # so beside the end month and points to the warning. A stop while other departments file
    # to its last month does not (AR-01): the records do not end early, only its reports
    # are missing, which the warning says.
    config = _outputs(tmp_path)
    for name, last in (("exampleton", "2021-03"), ("plainville", "2021-12")):
        folder = tmp_path / "out" / name / "summary"
        pd.DataFrame({"span": ["all"], "first": ["2020-01"], "last": [last]}).to_csv(
            folder / f"{name}_records.csv", index=False
        )
        pd.DataFrame(
            {
                "reporting_agency": ["0042"],
                "share": [0.8],
                "from_year": [2021],
                "before": [120.0],
                "after": [0.0],
                "to_month": ["2021-12"],
            }
        ).to_csv(folder / f"{name}_reporting.csv", index=False)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    assert (
        'records to March 2021 (<a href="#reporting">one police agency stopped reporting</a>)'
        " · built" in city
    )
    # The link is into a fold, which the script opens, with a switch between lists or not.
    assert city.index("<summary>Which years have missing reports") < city.index('id="reporting"')
    assert city.count(f'<script src="../{site.CITY_SCRIPT}" defer>') == 1
    assert (
        "One police agency appears to have stopped filing crash reports in Exampleton by early"
        " 2021." in city
    )
    # The yearly chart runs to the month the check read the records to, not the area's
    # last crash, so 2021 is not called part of a year through March (#340).
    assert "is part of a year" not in city and "January to March" not in city
    exampleton, plainville = site.load(config, tmp_path).cities[:2]
    assert site.chart_to(exampleton, "March 2021") == "December 2021"
    assert site.chart_to(plainville, "December 2021") == "December 2021"
    plain = (out / "plainville" / "index.html").read_text()
    assert "records to December 2021 · built" in plain and "stopped reporting" not in plain
    assert "data-switch" not in plain
    assert plain.count(f'<script src="../{site.CITY_SCRIPT}" defer>') == 1
    assert (
        "One police agency appears to have stopped filing crash reports in Plainville by early"
        " 2021." in plain
    )


def test_a_published_crash_map_takes_the_site_s_link_colour(tmp_path: Path) -> None:
    """RT-002 (Codex, restyle-tokens round 1): the map's own links, not only its bar."""
    page = tmp_path / "crash-map.html"
    page.write_text("<html><head><style>:root{--link:#1a5fb4}</style></head><body></body></html>")
    site.dress_crash_map(page, site.Site("Example site", "", (), {}, ()), "Exampleton")
    text = page.read_text()
    assert (
        text.index("--link:#1a5fb4") < text.index(":root{--link:#17643a}") < text.index("</head>")
    )
    headless = tmp_path / "bare.html"
    headless.write_text("<p>no head</p>")
    site.dress_crash_map(headless, site.Site("Example site", "", (), {}, ()), "Exampleton")
    assert headless.read_text() == "<p>no head</p>"


def test_table_headings_keep_their_capitals() -> None:
    """RT-003 (Codex, restyle-tokens round 1)."""
    style = (Path(site.__file__).parent / "style.css").read_text()
    assert "th { font-size: 13px; font-weight: 600; text-transform: uppercase;" in style


def test_the_home_index_fits_a_printed_page() -> None:
    """RH-003 (Codex, restyle-home round 1): on screen the index keeps its width and
    scrolls; on paper it fits the page and wraps, so no column is cut off."""
    style = (Path(site.__file__).parent / "style.css").read_text()
    printing = style[style.index("@media print {") :]
    printing = printing[: printing.index("\n}")]
    assert ".wide { overflow: visible; }" in printing
    assert "table.index { min-width: 0; }" in printing


def test_a_reason_every_priority_shares_is_said_once() -> None:
    """Spec v2, 8.4: when every entry in a mode's list has the same reason, it is said
    once above the list, not under each place; otherwise each place has its own."""
    same = [
        {"mode": "bike", "where": f"Made-up Street {n}", "why": "High traffic stress (+2)"}
        for n in (1, 2, 3)
    ]
    [(name, items, n)] = site._priorities(same)
    assert (name, n) == ("Biking", 3)
    assert items.startswith('<p class="sub">Each for the same reason: High traffic stress</p>')
    assert items.count("High traffic stress") == 1
    mixed = [*same[:2], {"mode": "bike", "where": "Made-up Lane", "why": "No sidewalk"}]
    [(_, items, _)] = site._priorities(mixed)
    assert "same reason" not in items
    assert '<li><b>Made-up Lane</b><span class="sub">No sidewalk</span></li>' in items


def _study_of(kinds: dict[str, str], places: list[dict]) -> dict:
    """A made-up study: destination name -> kind, and its priority places."""
    return {
        "study": "Example study",
        "destinations": [
            {"id": name.lower(), "name": name, "kind": kind} for name, kind in kinds.items()
        ],
        "priority": places,
    }


def _bike_place(tag: str, people: int, why: str = "High traffic stress (+2)") -> dict:
    return {"mode": "bike", "tag": tag, "where": f"Street {tag}", "why": why, "people": people}


def test_each_priority_says_how_many_students_use_it() -> None:
    places = [_bike_place("S1", 124), _bike_place("S2", 9), _bike_place("S3", 60)]
    study = _study_of({"Oak": "school", "Elm": "school"}, places)
    [(_, items, _)] = site._priorities(places, study)
    # One shared reason is said once; each place still has its own number, 10 or more.
    assert items.count("High traffic stress") == 1
    assert (
        '<b>Street S1</b><span class="sub people">Up to about 120 students a school day</span>'
        in items
    )
    assert "<li><b>Street S2</b></li>" in items and "about 60 students" in items
    places[2]["why"] = "No sidewalk"
    [(_, items, _)] = site._priorities(places, study)
    assert (
        '<span class="sub">No sidewalk</span><span class="sub people">Up to about 60 students a'
        " school day</span></li>" in items
    )
    card = site._study(study, ())
    assert card.count("not counts of real people or forecasts") == 1
    for place in places:
        place["people"] = 3
    assert "not counts of real people" not in site._study(study, ())


def test_only_a_school_study_gives_a_figure() -> None:
    """The model has everyone near a station or a downtown go there, so its figures would
    read as far more people than do."""
    places = [_bike_place("S1", 20500), _bike_place("S2", 120)]
    for kinds in (
        {"Red": "station"},
        {"Main Street": "downtown"},
        {"Oak": "school", "Red": "station"},
    ):
        study = _study_of(kinds, places)
        [(_, items, _)] = site._priorities(places, study)
        assert "<li><b>Street S1</b></li>" in items and "a day" not in items
        assert "not counts of real people" not in site._study(study, ())


def test_a_study_s_priorities_fit_a_narrow_screen() -> None:
    """RC-004 (Codex, restyle-city round 1): the grids of tasks and of priorities never
    ask for more width than they have, so nothing is cut off at the card's edge."""
    style = (Path(site.__file__).parent / "style.css").read_text()
    assert "minmax(min(18rem, 100%), 1fr)" in style and "minmax(18rem" not in style
    assert "minmax(min(13.5rem, 100%), 1fr)" in style and "minmax(13.5rem" not in style


def test_the_hospital_box_starts_its_heading_and_buttons_on_one_line() -> None:
    """The heading and the buttons beside it both start at the box's padding: the
    heading's usual top margin would leave the buttons above it."""
    style = (Path(site.__file__).parent / "style.css").read_text()
    assert "section.callout h2 { margin-top: 0; }" in style
    assert "flex-direction: column; gap: .6rem; margin: 0; }" in style


def test_the_yearly_chart_shows_years_with_no_crash_and_marks_only_a_part_year(
    tmp_path: Path,
) -> None:
    """RN-002 and RN-003 (Codex, reporting-note round 1): a year with no crash has no row
    in the summary but is shown as zero, through the last year the records cover; that
    year is said to be part of one only when the records end before December."""
    config = _outputs(tmp_path)
    city = site.load(config, tmp_path).cities[0]
    summary = city.folder / "summary" / f"{city.summary}_crashes_by_year.csv"
    pd.DataFrame({"year": ["2020", "2021", "2023", "All years"], "Other": [3, 4, 5, 12]}).to_csv(
        summary, index=False
    )
    chart = site.years_chart(city, "October 2025")
    assert "2020: 3, 2021: 4, 2022: 0, 2023: 5, 2024: 0, 2025 (January to October): 0." in chart
    # The part year is marked on its bar and its line, and said under the bars (#309).
    assert ">2025*</text>" in chart and '<span class="y">2025*</span>' in chart
    assert (
        '<p class="part">*2025 is part of a year: the records run through October 2025.</p>'
        in chart
    )
    # For a phone the same counts as a bar per line, the longest the full width (RP-004).
    assert '<ol class="years-list" aria-label="Police-reported injury crashes' in chart
    assert (
        '<li><span class="y">2023</span><span class="bar"><span style="width:100%"></span>'
        '</span><span class="n">5</span></li>'
    ) in chart
    assert '<li><span class="y">2022</span><span class="bar"><span style="width:0%">' in chart
    whole = site.years_chart(city, "December 2025")
    assert "January to" not in whole and "*" not in whole and 'class="part"' not in whole
    assert "2025: 0." in whole
    assert "*" not in site.years_chart(city)  # no month known: no claim
    # Records said to end before the summary's first year add no years before it, and
    # make no claim about the last year (RN-002, round 2).
    early = site.years_chart(city, "October 2018")
    assert "involving all road users in Exampleton, by year. 2020: 3," in early
    assert "2018" not in early and "2019" not in early and "*" not in early


def test_a_text_page_has_a_rail_of_its_sections_and_the_guide_s_tasks_are_cards() -> None:
    """Spec v2, section 16: a text page sits beside a rail linking to its sections
    (from two of them); the guide's list of tasks becomes cards, each task a link with
    what it is for under it."""
    one = site._text('<h1>T</h1><h2 id="a">A</h2>')
    assert one == '<div class="text"><h1>T</h1><h2 id="a">A</h2></div>'
    two = site._text('<h1>T</h1><h2 id="a">A &amp; <em>b</em></h2><h2 id="c">C</h2>')
    assert two.startswith(
        '<aside class="rail" aria-label="On this page"><p class="rail-head">On this'
        ' page</p><ul><li><a href="#a">A &amp; b</a></li><li><a href="#c">C</a></li></ul>'
        '</aside><div class="text"><h1>'
    )
    guide = (
        "<p>Lead.</p><p>Pick what you came to do:</p>\n<ul>\n"
        '<li><strong><a href="#check">Check a street</a>:</strong> what happened there.</li>\n'
        '<li><strong><a href="#meet">Taking it to a meeting</a>:</strong> prints.</li>\n'
        "</ul>\n<p>After.</p>"
    )
    assert site._tasks(guide) == (
        '<p>Lead.</p><h2 class="tasks">Pick what you came to do</h2><ul class="tasks">'
        '<li><a class="task" href="#check"><span class="name">Check a street</span>'
        '<span class="for">What happened there.</span></a></li>'
        '<li><a class="task" href="#meet"><span class="name">Taking it to a meeting</span>'
        '<span class="for">Prints.</span></a></li></ul>\n<p>After.</p>'
    )
    # A list that is not of that form is left alone.
    plain = "<p>Some:</p><ul><li>one</li></ul>"
    assert site._tasks(plain) == plain
    # So is one with an item a card cannot hold whole: a titled link, or a second link
    # in its words (RTX-001).
    titled = guide.replace('href="#meet"', 'href="#meet" title="A hint"')
    assert site._tasks(titled) == titled
    linked = guide.replace("prints.", 'prints, <a href="#x">x</a>.')
    assert site._tasks(linked) == linked


def test_a_phone_gets_a_menu_and_labelled_corners() -> None:
    """Spec v2, section 14: the bar's links again behind a Menu button, and each cell
    of a table of corners marked with its column's heading, so a phone can show each
    row as a short stack ("Recorded 3 · Expected about 3.6")."""
    made = site.Site("Bike safety in Exampleton", "", (), {}, ())
    page = site.shell(made, "A city", "", 1, [("A city", None)])
    assert '<summary>Menu</summary><nav class="site-menu" aria-label="Site">' in page
    # It closes when the focus leaves it or on Escape (RP-002).
    assert (
        '<details class="menu" onfocusout="if(!this.contains(event.relatedTarget))'
        'this.open=false" onkeydown="if(event.key===&#x27;Escape&#x27;&amp;&amp;this.open)'
    ) in page
    assert page.index('<nav class="site">') < page.index("<details class=")
    table = (
        '<table class="corners"><thead><tr><th class="n">Rank</th><th>Intersection</th>'
        '<th class="n">Typical &amp; more</th></tr></thead><tbody>'
        '<tr><td class="n">1</td><td><a href="x">A</a></td><td class="n">3</td></tr>'
        "</tbody></table>"
    )
    assert site._labelled(table) == table.replace(
        '<td class="n">1</td><td><a',
        '<td class="n" data-label="Rank">1</td><td data-label="Intersection"><a',
    ).replace('<td class="n">3</td>', '<td class="n" data-label="Typical &amp; more">3</td>')
    # Any other table is left alone.
    other = "<table><tr><td>1</td></tr></table>"
    assert site._labelled(other) == other


def test_phone_corner_rows_fit_the_column() -> None:
    """On phones a stacked corner row wraps its figures (#193)."""
    css = (resources.files("bike_safety_ca.site") / "style.css").read_text()
    phone = css[css.index("@media (max-width: 480px)") :]
    assert "table.corners tbody td.n { white-space: normal; }" in phone


@pytest.mark.parametrize(
    ("kinds", "trips"),
    [
        (["station", "station"], "a station"),
        (["downtown"], "places around town"),
        (["station", "library"], "places around town"),
    ],
)
def test_a_city_s_page_names_the_trips_its_studies_cover(
    tmp_path: Path, kinds: list[str], trips: str
) -> None:
    # Every city with a study once read "to school and around town", whatever it
    # studied: a city with only a rail-station study among them (#195).
    places = [{"id": f"d{i}", "name": f"Place {i}", "kind": k} for i, k in enumerate(kinds)]
    config = _outputs(tmp_path, {**ROUTES, "destinations": places})
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    city = (out / "exampleton" / "index.html").read_text()
    # The page's lead is its totals now; its section on routes names the trips.
    assert re.search(r'<p class="lead">Police recorded <b>[\d,]+</b> bike injury crash', city)
    assert '<meta name="description" content="Police recorded ' in city
    assert f"<p>Where people would walk or cycle to {trips}, and where" in city


def test_a_city_s_lead_joins_the_kinds_of_its_studies() -> None:
    def study(kind: str) -> dict[str, Any]:
        return {**ROUTES, "destinations": [{"id": "d", "kind": kind}]}

    kinds = site._study_kinds([study("downtown"), study("station"), study("school")])
    assert kinds == ["schools", "stations", "other"]
    assert site._study_kinds([study("school"), study("school")]) == ["schools"]


def test_a_city_page_reads_an_expected_figure_under_a_tenth_from_the_why() -> None:
    # The why says "under 0.1" for a tiny estimate, as the map's table does (REW-01).
    why = "Main roads meet. Recorded in 2015–2024: 0 bike crashes and 3 car-only crashes."
    assert site._counted(why + " Our estimate for this intersection: under 0.1 bike crashes") == (
        "0",
        "under 0.1",
    )
    assert site._counted(why + " Our estimate for this intersection: about 2.6 bike crashes")[
        1
    ] == ("about 2.6")


def test_stand_out_rows_put_each_figure_on_its_own_line_on_a_phone() -> None:
    # #227: four labelled figures ran together into one hard-to-scan sentence.
    style = (Path(site.__file__).parent / "style.css").read_text()
    phone = style[style.index("@media (max-width: 480px)") :]
    assert (
        "table.corners tbody tr:has(> td:nth-child(5)) td:nth-child(n+3) { display: block;" in phone
    )
    assert (
        'tr:has(> td:nth-child(5)) td:nth-child(n+4)::before {\n    content: attr(data-label) ": "; }'
        in phone
    )
    # Every label ends in a colon: "Evidence: Hard to explain by chance".
    assert phone.count('attr(data-label) ": "') == phone.count("attr(data-label)") >= 3


def test_the_city_page_s_links_to_its_sections_wrap_rather_than_scroll() -> None:
    # #229: at 390 px a row that scrolled sideways cut its third link off.
    style = (Path(site.__file__).parent / "style.css").read_text()
    row = style[style.index("nav.on-page div {") :]
    assert "flex-wrap: wrap;" in row[: row.index("}")]
    assert style.count("\n  nav.on-page") == 0  # no other rule for a phone


def test_a_city_report_is_written_only_when_switched_on_and_asked_for(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = _outputs(tmp_path)
    config.write_text(CONFIG.replace("summary: plainville}", "summary: plainville, report: true}"))
    loaded = site.load(config, tmp_path)
    assert [c.report for c in loaded.cities] == [False, True]
    asked: list[str] = []

    def report(
        _site: site.Site, city: site.City, _out: Path, _thumbs: bool
    ) -> tuple[str, dict[str, str]]:
        asked.append(city.id)
        page = f"<html><p>{site.e(site.CRASH_CREDIT)}</p></html>"
        # The residents' version and its counts, written beside the report.
        residents = page.replace("</p>", '</p><a href="corner-counts.csv">counts</a>')
        return page, {"advocate.html": residents, "corner-counts.csv": "place,name\n"}

    monkeypatch.setattr(site, "city_report_page", report)
    out = tmp_path / "site"
    # A build not asked for reports writes none and links to none.
    site.build(loaded, out, thumbnails=False)
    assert asked == [] and not (out / "plainville" / "report").exists()
    assert "report/index.html" not in (out / "plainville" / "index.html").read_text()
    # Asked for, only the city switched on gets one, linked from its page.
    site.build(loaded, out, thumbnails=False, reports=True)
    assert asked == ["plainville"]
    assert (out / "plainville" / "report" / "index.html").is_file()
    assert (out / "plainville" / "report" / "advocate.html").is_file()
    assert (out / "plainville" / "report" / "corner-counts.csv").read_text() == "place,name\n"
    assert not (out / "exampleton" / "report").exists()
    assert 'href="report/index.html"' in (out / "plainville" / "index.html").read_text()
    assert "report/index.html" not in (out / "exampleton" / "index.html").read_text()
    # Its reports in a box near the top, the residents' version with them; the meeting
    # row of sections points to the box, and the printable list starts with the full report.
    city = (out / "plainville" / "index.html").read_text()
    box = city[city.index('<section class="reports"') : city.index("</section>")]
    assert '<a href="report/index.html">Full report</a>' in box
    assert '<a href="report/advocate.html">For residents</a>' in box
    # No slides written (the stand-in report has none), none offered.
    assert "slides" not in box
    assert city.index('id="sections"') < city.index('class="reports"')
    assert city.index('class="reports"') < city.index('<h2 id="crashes"')
    assert '<a href="#reports">' in city
    prints = city[city.index('id="prints"') :]
    assert "Printable reports, biking maps and lists" in prints
    assert prints.index("Full report on where to start") < prints.index(".pdf")
    other = (out / "exampleton" / "index.html").read_text()
    assert "advocate.html" not in other and 'class="reports"' not in other
    assert "Printable biking maps and lists" in other
    # Still kept out of search engines.
    assert (out / "_headers").read_text() == site.NO_INDEX
    # No briefing written, none offered: the city's page names the report alone (#303).
    assert "briefing" not in (out / "plainville" / "index.html").read_text()
    # Not drafts unless the config says so: no draft label or request for comments.
    assert "Draft" not in box and loaded.reports_draft is False


def test_draft_reports_are_labelled_in_the_city_pages_box(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # reports_draft (Geoff, 2026-12-13): the box says the reports are drafts and asks
    # for comments at the site's contact address.
    config = _outputs(tmp_path)
    config.write_text(
        CONFIG.replace("summary: plainville}", "summary: plainville, report: true}")
        + "contact: info@example.org\nreports_draft: true\n"
    )
    loaded = site.load(config, tmp_path)
    assert loaded.reports_draft is True
    page = f"<html><p>{site.e(site.CRASH_CREDIT)}</p></html>"
    monkeypatch.setattr(site, "city_report_page", lambda *_: (page, {"advocate.html": page}))
    out = tmp_path / "site"
    site.build(loaded, out, thumbnails=False, reports=True)
    city = (out / "plainville" / "index.html").read_text()
    box = city[city.index('<section class="reports"') : city.index("</section>")]
    assert '<h2 id="reports">Reports on where to start <span class="draft">Draft</span>' in box
    assert "<p>These are drafts for comment. Tell us what is unclear, missing or wrong." in box
    assert 'Write to <a href="mailto:info@example.org">info@example.org</a>.' in box
    # RD-01: a blank contact line (YAML null) leaves the label, with no address to write to.
    config.write_text(
        CONFIG.replace("summary: plainville}", "summary: plainville, report: true}")
        + "contact:\nreports_draft: true\n"
    )
    blank = site.load(config, tmp_path)
    assert blank.contact == ""
    site.build(blank, out, thumbnails=False, reports=True)
    city = (out / "plainville" / "index.html").read_text()
    box = city[city.index('<section class="reports"') : city.index("</section>")]
    assert '<span class="draft">Draft</span>' in box and "mailto:" not in box
    # RD-02: a quoted "false" is not taken for true.
    config.write_text(CONFIG + 'reports_draft: "false"\n')
    with pytest.raises(ValueError, match="reports_draft must be true or false"):
        site.load(config, tmp_path)


def test_a_city_page_offers_the_two_page_briefing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # #303: the briefing's page where no browser printed it, its PDF where one did; a
    # print past two pages stops the build.
    config = _outputs(tmp_path)
    config.write_text(
        CONFIG.replace("summary: plainville}", "summary: plainville, report: true}").replace(
            "config: exampleton.yaml}", "config: exampleton.yaml, report: true}"
        )
    )
    loaded = site.load(config, tmp_path)
    credit = f"<p>{site.e(site.CRASH_CREDIT)}</p>"

    def report(*_a: object) -> tuple[str, dict[str, str]]:
        return f"<html>{credit}</html>", {"briefing.html": f"<html>{credit}</html>"}

    monkeypatch.setattr(site, "city_report_page", report)
    out = tmp_path / "site"
    site.build(loaded, out, thumbnails=False, reports=True)
    text = (out / "plainville" / "index.html").read_text()
    assert '<a class="button quiet" href="report/briefing.html">Print the two-page briefing' in text
    # The row of sections points to the reports box.
    assert "Print the two-page briefing on its priority" not in text
    assert '<a href="#reports">' in text
    # Its button is right under the lists, as it was, and the row of sections ahead of them.
    city = (out / "exampleton" / "index.html").read_text()
    order = ('id="sections"', 'class="toplists"', "lead-actions", 'class="reports"', 'id="crashes"')
    assert sorted(order, key=city.index) == list(order)
    # No residents' version written, none offered; the briefing's page is in the box
    # and first among the prints, as a page to print.
    assert "advocate.html" not in text
    box = text[text.index('<section class="reports"') : text.index("</section>")]
    assert '<a href="report/briefing.html">Two-page briefing</a>' in box
    prints = text[text.index('id="prints"') :]
    assert prints.index("Two-page briefing on where to start") < prints.index(
        "Full report on where to start"
    )
    printed: list[str] = []

    def fake_print(url: str, target: Path, wait_ms: int = 0) -> Path:
        printed.append(url)
        target.write_text("pdf")
        return target

    monkeypatch.setattr(site, "can_print", lambda: True)
    monkeypatch.setattr(site, "small_map", lambda *_a, **_k: False)
    monkeypatch.setattr(site.pdf, "print_url", fake_print)
    monkeypatch.setattr("bike_safety_ca.plan_items.pdf_pages", lambda _p: ["1", "2"])
    site.build(loaded, out, thumbnails=True, reports=True)
    assert printed[-1].endswith("/plainville/report/briefing.html")
    # Printed, the PDF is offered with its size.
    assert (
        'href="report/plainville-briefing.pdf">Two-page briefing</a> <span class="sub">PDF, 1 KB</span>'
        in (out / "plainville" / "index.html").read_text()
    )
    assert (
        'href="report/plainville-briefing.pdf">Print the two-page briefing'
        in (out / "plainville" / "index.html").read_text()
    )
    # The briefing was printed as report/briefing.pdf: that address goes on to the new name.
    assert (
        "/plainville/report/briefing.pdf /plainville/report/plainville-briefing.pdf 301\n"
        in (out / "_redirects").read_text()
    )
    monkeypatch.setattr("bike_safety_ca.plan_items.pdf_pages", lambda _p: ["1", "2", "3"])
    with pytest.raises(SystemExit, match="prints on 3 pages, not 2"):
        site.build(loaded, out, thumbnails=True, reports=True)
    # Chrome without pdftotext cannot count the pages: no print, the page is offered (TPB-01).
    monkeypatch.undo()
    monkeypatch.setattr(site.shutil, "which", lambda name: None if name == "pdftotext" else name)
    assert not site.can_print()


def test_a_city_report_switch_is_true_or_false(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    config.write_text(
        CONFIG.replace("summary: plainville}", "summary: plainville, report: yes please}")
    )
    with pytest.raises(ValueError, match="report must be true or false"):
        site.load(config, tmp_path)


def test_a_renamed_corner_matches_a_map_that_holds_its_reader_name(tmp_path: Path) -> None:
    # NN-02: a corner of one street is now named by its cross street on the page. A crash
    # map made since holds it by that name and matches; one made before the rename holds
    # it by its streets alone and gives it nothing (rebuild the map), never another's.
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    ranked = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    table = pd.read_csv(ranked)
    elm = table.streets.str.startswith("Elm").to_numpy().nonzero()[0][0]
    other = 1 - elm
    table.loc[elm, "streets"] = "Elm Street"
    table.loc[elm, "latitude"] = float(table.latitude[other]) + 0.0003
    table.loc[elm, "longitude"] = float(table.longitude[other])
    table = table.assign(
        intersection=[1, 2],
        background_bike_crashes=[0.2, 2.4] if elm == 0 else [2.4, 0.2],
        # 3 on record: 2 would be too few to be sure, even with no crash map (SL-02).
        observed_bike_crashes=[3, 3],
        chance_above_background=[0.96, 0.6] if elm == 0 else [0.6, 0.96],
        first_year=2019,
        last_year=2020,
    )
    table.to_csv(ranked, index=False)
    shown = ranking.label(ranking.read(ranked).iloc[elm])
    assert shown.startswith("Elm Street near ")
    crash_map = tmp_path / "out" / "exampleton" / "exampleton-crash-map.html"
    hook = "cyclist going straight; car or truck right turn, same direction"
    here = {"lat": float(table.latitude[elm]), "lon": float(table.longitude[elm])}
    for corner, said in (
        ({"c": 1, "n": shown, "s": "Elm Street"} | here, True),
        ({"c": 1, "n": "Elm Street"} | here, False),
        # Numbered otherwise on the map: the site lists it again by its intersection.
        ({"c": 2, "n": shown, "s": "Elm Street"} | here, True),
    ):
        held = json.dumps({"y": "2019–2020", "c": [corner | {"si": 3}]})
        rest = [{"si": None, "y": 2020, "sv": "4", "la": True}] * 13  # the city's own count
        crashes = json.dumps([*[{"si": 3, "y": 2020, "pk": hook}] * 3, *rest])
        crash_map.write_text(
            f"<html><body>map<script>const UNUSUAL={held};const DATA={crashes};</script></body></html>"
        )
        site.build(site.load(config, tmp_path), out, thumbnails=False)
        page = (out / "exampleton" / "index.html").read_text()
        assert ("The other vehicle was turning right in all 3." in page) is said
        assert html.escape(shown) in page


def _line_ranking(folder: Path, rows: list[tuple[str, int, str, float]]) -> None:
    """A made-up ranking: (streets, bike crashes, the city across the line or "", latitude)."""
    (folder / "ranking").mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {
            "rank": range(1, len(rows) + 1),
            "streets": [r[0] for r in rows],
            "latitude": [r[3] for r in rows],
            "longitude": -122.0,
            "in_city": True,
            "major": "Arterial",
            "minor": "Local",
            "observed_bike_crashes": [r[1] for r in rows],
            "car_crashes": 5,
            "expected_bike_crashes": [float(r[1]) for r in rows],
            "on_city_line": [bool(r[2]) for r in rows],
            "shared_with": [r[2] for r in rows],
        }
    ).to_csv(folder / "ranking" / "intersection_ranking.csv", index=False)


def test_a_corner_on_the_city_line_names_the_city_across_it_and_its_rank_there(
    tmp_path: Path,
) -> None:
    # Site review 3 (H1): a corner on the line can top both cities' lists; each page says
    # so under its name, with its rank in the other city where that city lists it too.
    # A second corner of Alpha's with the same name, inside the city: each keeps its own
    # note (CLN-01).  Beta names the corner on the line otherwise; it is found by place.
    _line_ranking(
        tmp_path / "a",
        [("Elm Street / Line Road", 9, "Beta", 37.0), ("Oak Avenue / Main Street", 5, "", 37.01),
         ("Pine Street / Line Road", 4, "Beta; Gamma", 37.02),
         ("Elm Street / Line Road", 3, "", 37.03)],
    )  # fmt: skip
    beta_rows = [
        ("Ash Street / Main Street", 8, "", 37.05),
        ("Line Road / Elm St", 7, "Alpha", 37.0),
    ]
    _line_ranking(tmp_path / "b", beta_rows)
    cities = tuple(
        site.City(id=i, name=n, county="example", folder=tmp_path / f, files=i, summary=i)
        for i, n, f in (("alpha", "Alpha", "a"), ("beta", "Beta", "b"))
    )
    whole = site.Site(title="t", intro="", state_reports=(), counties={}, cities=cities)
    alpha, beta = cities
    assert site.line_note(whole, alpha, "risk", 1, "Elm Street / Line Road") == (
        ' <span class="tag line">On the boundary with Beta (#2 there)</span>'
    )
    assert site.line_note(whole, alpha, "risk", 4, "Elm Street / Line Road") == ""
    assert site.line_note(whole, beta, "risk", 2, "Line Road / Elm St") == (
        ' <span class="tag line">On the boundary with Alpha (#1 there)</span>'
    )
    # Not on Beta's list; Gamma is not a city on the site.
    assert site.line_note(whole, alpha, "risk", 3, "Pine Street / Line Road") == (
        ' <span class="tag line">On the boundary with Beta and Gamma</span>'
    )
    # Inside the city, or not the list's corner of that number: nothing.
    assert site.line_note(whole, alpha, "risk", 2, "Oak Avenue / Main Street") == ""
    assert site.line_note(whole, alpha, "risk", 2, "Nowhere Lane / Main Street") == ""
    # A different junction 7 m away, first in Beta: the exact one, second, is matched;
    # two equally near give no rank (CLN-01).
    # Each entry carries its number on the list, as the city page numbers it.
    assert (
        site._same_corner(
            [(1, "x", [], (37.00006, -122.0)), (2, "y", [], (37.0, -122.0))], 37.0, -122.0
        )
        == 2
    )
    pair: list[tuple[int, str, list[str], tuple[float, float]]] = [
        (1, "x", [], (37.00005, -122.0)),
        (2, "y", [], (36.99995, -122.0)),
    ]
    assert site._same_corner(pair, 37.0, -122.0) is None
    # Beta's ranking rewritten with the corner first: read again, not kept (CLN-02).
    path = tmp_path / "b" / "ranking" / "intersection_ranking.csv"
    path.unlink()
    _line_ranking(tmp_path / "b", [("Line Road / Elm St", 9, "Alpha", 37.0), beta_rows[0]])
    os.utime(path, ns=(path.stat().st_mtime_ns + 10**9,) * 2)
    assert site.line_note(whole, alpha, "risk", 1, "Elm Street / Line Road") == (
        ' <span class="tag line">On the boundary with Beta (#1 there)</span>'
    )


def test_a_city_report_stops_when_a_listed_corner_has_no_picture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Two corners left without a picture in a printed report: a gap is a stop, not a
    # quiet blank; and no picture is loaded lazily, so the print has every one.
    from bike_safety_ca.actions import facts as action_facts
    from bike_safety_ca.actions import report_edits
    from bike_safety_ca.site import city_report

    config = _outputs(tmp_path)
    config.write_text(CONFIG.replace("summary: plainville}", "summary: plainville, report: true}"))
    loaded = site.load(config, tmp_path)
    city = loaded.cities[1]
    corner = {"lat": 34.0, "lon": -118.0, "name": "A Street / B Street"}
    held = {
        "entries": [
            {"id": f"corner.{i}", "place": i, "name": f"Corner {i}", "corners": [corner]}
            for i in (1, 2)
        ]
    }
    monkeypatch.setattr(action_facts, "facts", lambda *_a, **_k: held)
    monkeypatch.setattr(city_report, "body", lambda *_a, **_k: "<p>report</p>")
    monkeypatch.setattr(city_report, "briefing", lambda *_a, **_k: "<p>briefing</p>")
    # The slides read the full facts; these held facts are the report's stand-ins.
    monkeypatch.setattr(findings_deck, "page", lambda *_a, **_k: "<p>slides</p>")
    monkeypatch.setattr(report_edits, "load", lambda *_a, **_k: None)
    took = iter([True, False])
    monkeypatch.setattr(site, "small_map", lambda *_a, **_k: next(took))
    with pytest.raises(SystemExit, match="no picture of Corner 2"):
        site.city_report_page(loaded, city, tmp_path / "out", True)
    # No browser at all: the report goes without pictures rather than stopping.
    monkeypatch.setattr(site, "small_map", lambda *_a, **_k: False)
    assert "report" in site.city_report_page(loaded, city, tmp_path / "out", True)[0]
    # Every picture taken: the band's map is the stand-out view with the changed corners
    # alone of its marks, numbering only the report's own places (report_marks).
    band: list[dict[str, Any]] = []

    class Taken(Exception):
        pass

    def shoot(_page: Path, target: Path, **said: Any) -> bool:
        if target.name == "stand-out-map.webp":
            band.append(said)
            raise Taken
        return True

    monkeypatch.setattr(site, "small_map", shoot)
    # A crash map made before it could number a report's places: no map at the top.
    page = tmp_path / "out" / city.id / "crash-map.html"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("<html><head></head><body>UNUSUAL</body></html>")
    monkeypatch.setattr(findings_deck, "shown", lambda *_a, **_k: [])
    site.city_report_page(loaded, city, tmp_path / "out", True)
    assert band == []
    page.write_text("<html><head></head><body>window.REPORT_MARKS</body></html>")
    with pytest.raises(Taken):
        site.city_report_page(loaded, city, tmp_path / "out", True)
    assert band[0]["view"] == "?view=unusual&all=1&marks=changed"
    assert band[0]["extra"] == site.report_marks(held)


def test_the_report_map_numbers_only_the_reports_places(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Geoff, 2026-12-19: the picture at the top of a report numbers its own places as
    # the report does, every corner of a corridor by the corridor's number; the map
    # reads the marks before its own script runs. (The places to watch and their W marks
    # are gone, Geoff 2026-12-20: facts from before that still holding them draw none.)
    held = {
        "entries": [
            {"place": 1, "corners": [{"lat": 34.0, "lon": -118.0}]},
            {"place": 2, "corners": [{"lat": 34.1, "lon": -118.1}, {"lat": 34.2, "lon": -118.2}]},
        ],
        "watch": [{"place": 1, "lat": 34.3, "lon": -118.3}],
    }
    script = site.report_marks(held)
    start, end = "<script>window.REPORT_MARKS=", ";</script>"
    assert script.startswith(start) and script.endswith(end)
    assert json.loads(script.removeprefix(start).removesuffix(end)) == [
        [34.0, -118.0, "1"],
        [34.1, -118.1, "2"],
        [34.2, -118.2, "2"],
    ]
    assert site.report_marks({"entries": []}) == f"{start}[]{end}"
    # small_map puts it in the copy's head, after the style that hides all but the map.
    seen: list[tuple[str, str, str, str]] = []
    _browser(monkeypatch, seen)
    page = tmp_path / "map.html"
    page.write_text("<html><head><title>t</title></head><body>map</body></html>")
    assert site.small_map(page, tmp_path / "small.webp", extra=script)
    assert seen[0][1] == page.read_text().replace("</head>", site.MAP_ALONE + script + "</head>")


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_the_map_numbers_a_reports_places_by_its_numbers() -> None:
    # The map's own code: with REPORT_MARKS, only the stand-out corners within about a
    # metre of a report's place are numbered, by its label; without, none is chosen.
    template = Path(
        str(resources.files("bike_safety_ca.report").joinpath("movement_map.html"))
    ).read_text()
    line = re.search(r"const REPORTED=.*?;\n", template)
    assert line is not None
    unusual = {
        "c": [
            {"c": 1, "lat": 34.000004, "lon": -118.0, "x": 3},
            {"c": 2, "lat": 34.1, "lon": -118.1, "x": 2},
            {"c": 3, "lat": 34.2, "lon": -118.2, "x": 1},
        ]
    }
    marks = [[34.0, -118.0, "2"], [34.2, -118.2, "W1"], [35.0, -119.0, "9"]]

    def run(given: str) -> Any:
        code = (
            f"const UNUSUAL={json.dumps(unusual)};const window={{REPORT_MARKS:{given}}};"
            f"{line.group(0)}console.log(JSON.stringify(REPORTED&&REPORTED.map(k=>[k.c,k.x])));"
        )
        done = subprocess.run(
            [shutil.which("node") or "node", "-"],
            input=code,
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(done.stdout)

    assert run(json.dumps(marks)) == [["2", 3], ["W1", 1]]
    assert run("undefined") is None


def test_a_corner_on_a_state_highway_or_county_expressway_says_so(tmp_path: Path) -> None:
    from unittest import mock

    from bike_safety_ca.site import corner_pages

    # Site review 3 (M6): city staff want to know who runs the road before they act.
    assert site.road_owner("ELM STREET; RT 82") == "On a state highway"
    assert site.road_owner("LAWRENCE EXPRESSWAY; OAK AVENUE") == "On a county expressway"
    assert site.road_owner("RT 9; SAN TOMAS EXPRESSWAY") == (
        "On a state highway and a county expressway"
    )
    assert site.road_owner("BAYFRONT EXPRESSWAY; MARSH ROAD") == "On a state highway"
    # A street of another name, or with a route number only in its name, is the city's.
    assert site.road_owner("ELM EXPRESSWAY; RTE ROAD") == ""
    assert site.road_owner("") == ""
    _line_ranking(
        tmp_path / "a",
        [("Elm Street / Lawrence Expressway", 9, "", 37.0), ("Oak Avenue / Main Street", 5, "", 37.01)],
    )  # fmt: skip
    table = pd.read_csv(tmp_path / "a" / "ranking" / "intersection_ranking.csv")
    table["street_keys"] = ["ELM STREET; LAWRENCE EXPRESSWAY", "MAIN STREET; OAK AVENUE"]
    table.to_csv(tmp_path / "a" / "ranking" / "intersection_ranking.csv", index=False)
    alpha = site.City(id="alpha", name="Alpha", county="example", folder=tmp_path / "a",
                      files="alpha", summary="alpha")  # fmt: skip
    note = site.road_note(alpha, "risk", 1, "Elm Street / Lawrence Expressway")
    assert note == '<span class="sub">On a county expressway</span>'
    assert site.road_note(alpha, "risk", 2, "Oak Avenue / Main Street") == ""
    # Another corner's name at that number, or a number past the list: nothing.
    assert site.road_note(alpha, "risk", 1, "Oak Avenue / Main Street") == ""
    assert site.road_note(alpha, "risk", 9, "Elm Street / Lawrence Expressway") == ""
    # On the corner's own page the note follows the city's name, set apart from it; a
    # corner without a note ends at the name.
    with mock.patch.object(corner_pages.build, "line_note", return_value=""):
        lines = [
            corner_pages._bike_ranks(mock.Mock(), alpha, {"risk": n, "name": name})
            for n, name in enumerate(
                ("Elm Street / Lawrence Expressway", "Oak Avenue / Main Street"), 1
            )
        ]
    assert f"</strong> in Alpha · {note}</li>" in lines[0]
    assert "</strong> in Alpha</li>" in lines[1]


def test_the_residents_report_lists_the_places_the_plan_lines_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # PL-05: with the plan's saved items, the residents' report's plan step names the
    # places and pages of the entries' plan lines, not the older plan check.
    from bike_safety_ca.actions import facts as action_facts
    from bike_safety_ca.actions import report_edits
    from bike_safety_ca.site import advocate_report, city_report

    config = _outputs(tmp_path)
    config.write_text(CONFIG.replace("summary: plainville}", "summary: plainville, report: true}"))
    loaded = site.load(config, tmp_path)
    city = loaded.cities[1]
    corner = {"lat": 34.0, "lon": -118.0, "name": "A Street / B Street"}
    held = {
        "entries": [
            {"id": f"corner.{i}", "name": f"Corner {i}", "corners": [corner]} for i in (1, 2)
        ]
    }
    lines = {
        "plan": {"plan": "Town Active Plan", "url": "https://example.org/plan.pdf"},
        "entries": {"corner.1": [], "corner.2": [{"id": "B1", "page": 14}, {"id": "W2"}]},
    }
    monkeypatch.setattr(action_facts, "facts", lambda *_a, **_k: held)
    monkeypatch.setattr(city_report, "body", lambda *_a, **_k: "<p>report</p>")
    monkeypatch.setattr(city_report, "briefing", lambda *_a, **_k: "<p>briefing</p>")
    # The slides read the full facts; these held facts are the report's stand-ins.
    monkeypatch.setattr(findings_deck, "page", lambda *_a, **_k: "<p>slides</p>")
    monkeypatch.setattr(report_edits, "load", lambda *_a, **_k: None)
    monkeypatch.setattr(site, "small_map", lambda *_a, **_k: False)
    monkeypatch.setattr(site, "plan_lines", lambda *_a, **_k: lines)
    monkeypatch.setattr(advocate_report, "contacts", lambda *_a, **_k: {"name": "Town"})

    def stale(*_a: object, **_k: object) -> None:
        raise AssertionError("the plan check is read despite the plan lines")

    monkeypatch.setattr(advocate_report, "plan_refs", stale)
    given: dict[str, Any] = {}

    class Given(Exception):
        pass

    def body(*_a: object, **k: Any) -> str:
        given.update(k)
        raise Given

    monkeypatch.setattr(advocate_report, "body", body)
    with pytest.raises(Given):
        site.city_report_page(loaded, city, tmp_path / "out", True)
    assert given["plans"] == {"corner.2": {"page": 14}}
    assert given["plan_source"] == {
        "name": "Town Active Plan",
        "url": "https://example.org/plan.pdf",
    }


@pytest.mark.parametrize("matched", [True, False])
def test_a_draft_plan_is_called_a_draft_with_or_without_its_matched_items(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, matched: bool
) -> None:
    # RF-01: plan_sources.yaml's draft flag reaches all three reports whether the saved
    # items' edition was matched (plan lines) or not (none saved, or another PDF).
    from bike_safety_ca.actions import facts as action_facts
    from bike_safety_ca.actions import report_edits
    from bike_safety_ca.site import advocate_report, city_report

    config = _outputs(tmp_path)
    config.write_text(CONFIG.replace("summary: plainville}", "summary: plainville, report: true}"))
    loaded = site.load(config, tmp_path)
    city = loaded.cities[1]
    assert loaded.repo is not None
    sources = loaded.repo / "config" / "plans" / "plan_sources.yaml"
    sources.parent.mkdir(parents=True, exist_ok=True)
    sources.write_text(
        f"- {{city: {city.id}, name: Town Plan (draft), url: 'https://example.org/p.pdf',"
        " draft: true}\n"
    )
    held: dict[str, Any] = {"entries": []}
    lines = {"plan": {"plan": "Town Plan (draft)", "url": "https://example.org/p.pdf"}}
    monkeypatch.setattr(action_facts, "facts", lambda *_a, **_k: held)
    monkeypatch.setattr(city_report, "body", lambda *_a, **_k: "<p>report</p>")
    monkeypatch.setattr(city_report, "briefing", lambda *_a, **_k: "<p>briefing</p>")
    # The slides read the full facts; these held facts are the report's stand-ins.
    monkeypatch.setattr(findings_deck, "page", lambda *_a, **_k: "<p>slides</p>")
    monkeypatch.setattr(report_edits, "load", lambda *_a, **_k: None)
    monkeypatch.setattr(site, "small_map", lambda *_a, **_k: False)
    monkeypatch.setattr(
        site, "plan_lines", lambda *_a, **_k: {**lines, "entries": {}} if matched else None
    )
    monkeypatch.setattr(advocate_report, "contacts", lambda *_a, **_k: {"name": "Town"})
    monkeypatch.setattr(advocate_report, "plan_refs", lambda *_a, **_k: {})
    given: dict[str, Any] = {}

    class Given(Exception):
        pass

    def body(*_a: object, **k: Any) -> str:
        given.update(k)
        raise Given

    monkeypatch.setattr(advocate_report, "body", body)
    with pytest.raises(Given):
        site.city_report_page(loaded, city, tmp_path / "out", True)
    assert given["plan_source"]["draft"] is True
    assert held["plan_draft"] is True  # what the report's and briefing's steps read
    assert held["plan_name"] == "Town Plan (draft)"  # named in the plan-check step
    sources.write_text(sources.read_text().replace(", draft: true", ""))
    with pytest.raises(Given):
        site.city_report_page(loaded, city, tmp_path / "out", True)
    assert "draft" not in given["plan_source"] and held["plan_draft"] is False


def test_the_young_cyclists_card_gives_a_share_only_where_it_means_one() -> None:
    """#313: how many of how many, and the share; no share of no crashes, nor of a count
    the young cyclists' exceeds."""
    look = site.Glance(years=(2020, 2021), cyclist=166, child=70, child_label="17 or under")
    assert site._young(look, "2020–2021") == (
        "70 of 166",
        "(about 42%) involved a cyclist 17 or under, 2020–2021",
    )
    none = site.Glance(years=(2020, 2021), cyclist=0, child=0, child_label="17 or under")
    assert site._young(none, "2020–2021") == ("0", "involved a cyclist 17 or under, 2020–2021")
    odd = site.Glance(years=(2020, 2021), cyclist=2, child=3, child_label="17 or under")
    assert site._young(odd, "2020–2021")[0] == "3"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_search_finds_counties_and_corners_and_says_when_a_place_has_no_page() -> None:
    """#307: a county leads to its hospital report; a corner is found however its streets
    are joined; a place with no page is told so after any streets of its name; a long
    list says how many of each kind; the arrow keys and Escape work the list."""
    index: dict[str, list[Any]] = {
        "cities": [["Exampleton", "exampleton/index.html"]],
        "counties": [["Example County", "county/example/index.html"]],
        "places": [],
        "corners": [
            ["Foothill Expressway / Main Street", "Exampleton", "e/crash-map.html?corner=1"]
        ],
        "streets": [
            ["Exampleton", "e/crash-map.html", ["Main Street", "Foothill Expressway"]],
            ["Plainville", "p/crash-map.html", [f"Elm Lane {i}" for i in range(14)]],
        ],
    }

    def typed(text: str, then: str = REPORT) -> Any:
        return _search_run(
            index,
            f"box.on.focus();box.value={json.dumps(text)};box.on.input();release();"
            "setTimeout(()=>{" + then + "},0);",
        )

    county = typed("example county")
    assert county["found"][0] == "county/example/index.html" and not county["cover"]
    for text in ("Foothill & Main", "foothill at main", "Foothill/Main", "foothill and main"):
        assert typed(text)["found"][0] == "e/crash-map.html?corner=1", text
    main = typed("main st")  # a street, and no page by that name: both said
    assert main["found"] == ["e/crash-map.html?corner=1", "e/crash-map.html?find=Main%20Street"]
    assert main["cover"]
    # Words naming a city with a page: no note (#307).
    assert not typed("main exampleton")["cover"]
    many = typed("elm")
    assert many["say"].startswith("14 matches (14 streets); the first 12 are shown.")
    # Down from the field to the first match, on to the next, up again, up to the field;
    # Escape empties the list.
    keys = typed(
        "elm",
        "const a=list.kids.map(li=>li.kids[0]);const k=(t,key)=>t.on.keydown({key,"
        "currentTarget:t,preventDefault(){}});const at=[];"
        "k(box,'ArrowDown');at.push(a.indexOf(focused));k(a[0],'ArrowDown');"
        "at.push(a.indexOf(focused));k(a[1],'ArrowUp');at.push(a.indexOf(focused));"
        "k(a[0],'ArrowUp');at.push(focused===box);k(a[2],'Escape');"
        "at.push(focused===box,list.kids.length);console.log(JSON.stringify(at));",
    )
    assert keys == [0, 1, 0, True, True, 0]
    # The field's focus after Escape does not bring the list back (SEARCH-01).
    after = typed(
        "elm",
        "k=(t,key)=>t.on.keydown({key,currentTarget:t,preventDefault(){}});k(box,'ArrowDown');"
        "k(focused,'Escape');setTimeout(()=>{" + REPORT + "},0);",
    )
    assert after["found"] == [] and after["say"] == "" and not after["cover"]
    # "st" is not a city named in full: the note stays (SEARCH-03); a whole name drops it.
    index["cities"].append(["Stanton", "stanton/index.html"])
    assert typed("main st")["cover"] and not typed("main st stanton")["cover"]


def test_every_site_page_opens_with_a_link_past_the_bar_to_its_content(tmp_path: Path) -> None:
    # A keyboard's first stop on each page is "Skip to content", which lands on the page's
    # <main> (#316): site pages and the hospital report pages alike. The crash map and the
    # route maps are their own pages, with the site's bar put in, and are left out here.
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    pages = [
        p
        for p in out.rglob("*.html")
        if p.name not in ("crash-map.html", "404.html") and "routes-" not in p.parent.name
    ]
    assert out / "state" / "hospital_profile_california.html" in pages
    for page in pages:
        text = page.read_text()
        assert re.search(r'<body><a class="skip" href="#main">Skip to content</a>', text), page
        assert text.count('<main id="main"') == 1, page
    # The error page is served at any missing address under a root base, where "#main"
    # would lead to the home page: its skip link focuses <main> itself and stays put.
    missing = (out / "404.html").read_text()
    assert missing.count('<a class="skip" href="#main" onclick="') == 1
    assert "m.focus();m.scrollIntoView();return false" in missing
    assert missing.count('<main id="main"') == 1
    css = (out / "style.css").read_text()
    assert ".skip:focus" in css and ".skip { display: none; }" in css[css.index("@media print {") :]


def test_the_approach_page_leads_the_methods(tmp_path: Path) -> None:
    folder = tmp_path / "methods"
    folder.mkdir()
    (folder / "approach.md").write_text("# How we pick places, and why\n")
    (folder / "crashes.md").write_text("# How the crash map is made\n")
    loaded = site.Site("Example site", "", (), {}, (), methods=folder)
    index = site.methods_index(loaded)
    assert index.index("approach.html") < index.index("crashes.html")
    assert site._how_link(loaded, "approach", "How we pick places, and why", "") == (
        '<a href="methods/approach.html">How we pick places, and why</a>'
    )


def test_the_approach_page_s_links_and_figures_match_the_methods() -> None:
    """Its links within the methods open pages that are there, and the figures it and
    the reports' short version quote are the ones the model's methods page gives."""
    methods = Path(site.__file__).parents[3] / "site" / "methods"
    text = (methods / "approach.md").read_text()
    for target in re.findall(r"\]\(([a-z-]+\.html)\)", text):
        assert (methods / target.replace(".html", ".md")).is_file(), target
    model = (methods / "risky-intersections.md").read_text()
    for figure in ("29.3%", "21.3%", "28.3%", "41%", "20%", "37 "):
        assert figure in model and figure in text, figure
    assert "37 California cities" in city_report.CHOSEN
    assert city_report.APPROACH.endswith("/methods/approach.html")


def test_the_home_page_maps_each_city_as_a_dot_sized_by_its_crashes(tmp_path: Path) -> None:
    # Home page idea 1: a dot for each city at the middle of the crashes its crash map
    # places in it, with its count and its page, drawn by home.js with the site's copy
    # of Leaflet. A city whose map places no crash has no dot.
    config = _outputs(tmp_path)
    built = site.load(config, tmp_path)
    rows = [{"lat": 37.1, "lon": -122.1, "la": 1}, {"lat": 37.3, "lon": -122.3, "la": 1}]
    page = tmp_path / "out" / "exampleton" / "exampleton-crash-map.html"
    page.write_text(f"<html><body><script>const DATA={json.dumps(rows)};</script></body></html>")
    home = site.home_page(built)
    data = home[home.index('<script type="application/json" id="bay-dots">') :]
    data = data[data.index(">") + 1 : data.index("</script>")]
    exampleton = next(c for c in built.cities if c.id == "exampleton")
    assert json.loads(data) == [
        {
            "name": "Exampleton",
            "n": site.glance(exampleton).cyclist,
            "ll": [37.2, -122.2],
            "href": "exampleton/index.html",
        }
    ]
    assert '<script src="leaflet/leaflet.js" defer></script>' in home
    assert home.index("leaflet/leaflet.js") < home.index('<script src="home.js" defer></script>')
    assert '<p class="sub dotnote">Each dot is a city' in home
    # With no city placed, no map and no note about its dots.
    page.write_text("<html><body>map</body></html>")
    bare = site.home_page(built)
    assert 'id="bay"' not in bare and "dotnote" not in bare
    assert '<script src="home.js" defer></script>' in bare


def test_a_city_s_dot_sits_at_the_middle_of_its_own_crashes(tmp_path: Path) -> None:
    rows = [
        {"lat": 37.0, "lon": -122.0, "la": 1},
        {"lat": 37.2, "lon": -122.4, "la": 1},
        {"lat": 37.1, "lon": -122.1, "la": 1},
        {"lat": 40.0, "lon": -120.0, "la": 0},  # shown on the map, but not in the city
        {"lat": "x", "lon": -122.1, "la": 1},  # cannot be placed
    ]
    (tmp_path / "crash_movement_map.html").write_text(f"const DATA={json.dumps(rows)};")
    city = site.City("t", "T", "x", tmp_path, "t", "t")
    assert site.city_point(city) == (37.1, -122.1)
    (tmp_path / "crash_movement_map.html").write_text("<html>no table</html>")
    assert site.city_point(city) is None


def test_the_search_suggests_a_corner_of_two_streets_without_their_kinds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def city(name: str, crashes: int, corners: list[str]) -> types.SimpleNamespace:
        return types.SimpleNamespace(name=name, n=crashes, corners=corners)

    made = [
        city("Smallton", 10, ["Elm Street / Oak Avenue"]),
        city(
            "Bigton",
            99,
            [
                "A Street / B Street / C Street",
                "Long Name Road / Main Street",
                "First Avenue / Pine Way",
            ],
        ),
    ]
    monkeypatch.setattr(site, "glance", lambda c: site.Glance(years=(2020, 2021), cyclist=c.n))
    monkeypatch.setattr(site, "corners", lambda c, n=site.TOP: [{"n": x} for x in c.corners])
    assert site._example(made) == "Try Bigton, or First and Pine"  # type: ignore[arg-type]
    made[1].corners = ["A Street / B Street / C Street"]
    assert site._example(made) == "Try Bigton, or Elm and Oak"  # type: ignore[arg-type]
    assert site._example(made[1:]) == "Try Bigton"  # type: ignore[arg-type]
    assert site._example([]) == ""


def test_a_deck_shape_is_its_slides_and_its_cover_picture() -> None:
    cover = '<section class="slide cover" aria-label="Cover"><img src="stand-out.webp" alt="">'
    later = '<section class="slide " aria-label="Map"><img src="crash-map.webp" alt="">'
    assert site.deck_shape(cover + later + later) == (3, "stand-out.webp")
    # A cover with no picture gives none, not a later slide's.
    assert site.deck_shape('<section class="slide cover">' + later) == (2, "")
    assert site.deck_shape("<main></main>") == (0, "")


def test_a_deck_card_links_the_deck_with_its_cover() -> None:
    card = site.deck_card("deck/index.html", "A & B in 9 slides", "Why.", "deck/x.webp")
    assert card.startswith('<a class="deck-card" href="deck/index.html">')
    assert '<img src="deck/x.webp" alt=""' in card and "A &amp; B in 9 slides" in card
    assert "<img" not in site.deck_card("deck/index.html", "T", "S")


def test_the_city_page_links_its_deck_and_the_build_writes_it(tmp_path: Path) -> None:
    config = _outputs(tmp_path)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    page = (out / "exampleton" / "index.html").read_text()
    text = (out / "exampleton" / "deck" / "index.html").read_text()
    count = text.count('<section class="slide')
    # A card above the list of sections, before the reports; no longer a meeting link.
    card = re.search(r'<a class="deck-card" href="deck/index\.html">.*?</a>', page)
    assert card and f"A quick tour, in {count} slides" in card.group()
    assert "What this site&#x27;s maps show for Exampleton" in card.group()
    assert "View slides" in card.group() and "<img" not in card.group()  # no pictures taken
    # Plainville's deck has no stand-out slide, so no card promises one (DCARD-01).
    other = (out / "plainville" / "index.html").read_text()
    plain = re.search(r'<a class="deck-card".*?</a>', other)
    assert plain and "stand out" not in plain.group()
    assert card.start() < page.index('<nav class="on-page" id="sections"')
    assert "A short slide deck to show city staff" not in page
    home = (out / "index.html").read_text()
    whole = (out / "deck" / "index.html").read_text().count('<section class="slide')
    assert f"New here? Take a quick tour in {whole} slides" in home
    assert "Showing the site to someone?" not in home
    assert home.index("deck-card") < home.index('id="cities"')
    assert "What the maps show for Exampleton" in text
    assert "A quick tour of " in text  # a tour of the tools, not findings
    assert '<a href="../index.html">Exampleton</a>' in text  # back to the city's page
    # Printed, one slide to a page; with no browser, no pictures.
    assert "@page{size:11in 6.1875in;margin:0}" in text and "break-after:page" in text
    assert "<img" not in text


def test_the_reports_box_offers_the_findings_as_slides_where_they_were_written() -> None:
    box = site._reports_box("report/briefing.html", "", "", findings="report/slides/index.html")
    assert '<a href="report/slides/index.html">Slides</a>' in box
    assert box.index("Two-page briefing") < box.index("Slides") < box.index("Full report")
    assert "Slides" not in site._reports_box("report/briefing.html", "", "")


def test_every_page_of_a_build_has_one_share_control_but_the_missing_page(
    tmp_path: Path,
) -> None:
    config = _outputs(tmp_path)
    config.write_text(CONFIG + "url: https://example.org\n")
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    pages = {p.relative_to(out).as_posix(): p.read_text() for p in out.rglob("*.html")}
    assert pages
    for rel, text in pages.items():
        assert share.SLOT not in text, rel
        # A page with the site's bar or a deck's has the control there; a route map
        # written before it left room for the bar has neither.
        barred = "</header>" in text or 'id="site-bar"' in text or 'class="deck"' in text
        expected = 1 if barred and rel != "404.html" else 0
        assert text.count('<details class="share-it"') == expected, rel
    for rel in ("index.html", "exampleton/crash-map.html", "deck/index.html", "methods/index.html"):
        assert '<details class="share-it"' in pages[rel], rel
    city = pages["exampleton/index.html"]
    assert 'value="https://example.org/exampleton/"' in city
    assert 'aria-label="QR code for this page"' in city


def test_each_listed_corner_has_its_own_page_linked_from_the_city_page(tmp_path: Path) -> None:
    # A page per listed corner, at a short address of its own: what someone sends a
    # council member. It says what the lists say and opens the corner on the crash map.
    config = _outputs(tmp_path)
    ranked = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    pd.read_csv(ranked).assign(
        background_bike_crashes=[0.2, 2.4],
        # 3 on record: 2 would be too few to be sure, even with no crash map (SL-02).
        observed_bike_crashes=[3, 3],
        chance_above_background=[0.96, 0.6],
        first_year=2019,
        last_year=2020,
    ).to_csv(ranked, index=False)
    out = tmp_path / "site"
    site.build(site.load(config, tmp_path), out, thumbnails=False)
    folder = out / "exampleton" / "corner"
    pages = sorted(p.relative_to(folder).as_posix() for p in folder.rglob("index.html"))
    assert pages == ["elm-street-main-street/index.html", "oak-avenue-main-street/index.html"]
    elm = (folder / "elm-street-main-street" / "index.html").read_text()
    # On both lists: one page, both ranks said first, then the stand-out sentence. The
    # sample city has no walking map, so the page has no walking part.
    assert "<h1>Elm Street / Main Street</h1>" in elm
    assert "<strong>Risky intersection #" in elm and "<strong>More crashes than similar" in elm
    # The estimate beside the count, with what it is based on closed under it, said once.
    assert "<summary>What the estimate is based on</summary>" in elm
    assert elm.count("What the estimate is based on") == 1
    # No message to city staff on a corner's page: that is the city page's alone.
    assert "share-letter" not in elm and "share-staff" not in elm
    assert re.search(
        r'<p class="lead">In Exampleton, this intersection is #\d among intersections with more'
        r" bike crashes than similar ones and #\d among risky intersections for biking\.</p>",
        elm,
    )
    assert '<p class="big">3 bike crashes recorded in 2019–2020, where a similar' in elm
    assert "<h2>Biking</h2>" in elm and "<h2>Walking</h2>" not in elm
    assert "<title>Elm Street / Main Street, Exampleton | " in elm
    assert '<meta name="description" content="3 bike crashes recorded' in elm
    # The recorded crashes, close on the corner (this map has no pin for it to name).
    assert 'href="../../crash-map.html#37.00000,-122.00000,18"' in elm
    assert html.escape(site.CRASH_CREDIT) in elm
    city = (out / "exampleton" / "index.html").read_text()
    # The city page's message to city staff says what the page offers and names no
    # corner (Geoff, 2026-12-17); a small link on the page opens it too (for phones).
    told = html.unescape(share.LETTER.search(city).group(1))  # type: ignore[union-attr]
    assert told.startswith("Hello,\n\nI came across safercorners.org, which maps reported")
    assert "Elm Street" not in told and "Exampleton page shows" in told
    assert "A bike safety map of Exampleton that may be useful" in city
    assert '<a class="share-staff-here" href="mailto:?subject=' in city
    assert share.STAFF_SLOT not in city
    # In the risky list and the stand-out one.
    assert city.count('href="corner/elm-street-main-street/index.html"') == 2
    assert 'href="corner/oak-avenue-main-street/index.html"' in city


def test_two_corners_of_one_name_keep_their_own_addresses_whatever_their_ranks() -> None:
    # CP-01: corners that share streets anywhere in the ranking carry a tag for their
    # place, so a saved link names the same corner when the ranks swap.
    import unittest.mock as mock

    from bike_safety_ca.site import corner_pages

    class Town:
        name = "Town"

    a = {"n": "A St / B St", "lat": 37.1, "lon": -122.1, "wl": ["x"]}
    b = {"n": "A St / B St", "lat": 37.2, "lon": -122.2, "wl": ["y"]}

    def slugs(rows: list[dict[str, object]]) -> dict[float, str]:
        ranked = [{**row, "c": i} for i, row in enumerate(rows, start=1)]
        with (
            mock.patch.object(corner_pages.build, "corners", return_value=ranked),
            mock.patch.object(corner_pages.build, "_top", return_value=pd.DataFrame({"a": rows})),
            mock.patch.object(corner_pages.ranking, "basis", return_value="x"),
            mock.patch.object(corner_pages.build, "unusual", return_value=None),
            mock.patch.object(corner_pages.build, "ranked_years", return_value=None),
            mock.patch.object(corner_pages, "_shared", return_value={"a-st-b-st"}),
        ):
            return {c["lat"]: c["slug"] for c in corner_pages.listed(Town())}  # type: ignore[arg-type]

    first, swapped, alone = slugs([a, b]), slugs([b, a]), slugs([b])
    assert first == swapped and alone[37.2] == first[37.2]
    assert first[37.1] != first[37.2] and all(s.startswith("a-st-b-st-") for s in first.values())


def test_a_corner_page_opens_the_map_where_either_list_pins_it() -> None:
    # CP-02: the map holds the corner only as a stand-out; the button opens its pop-up there.
    import unittest.mock as mock

    from bike_safety_ca.site import corner_pages

    class Town:
        id, name = "town", "Town"

    class Site:
        contact, url, guide = "", None, None

        def whole(self, rel: str) -> str:
            return rel

    corner = {
        "name": "Elm St / Main St",
        "lat": 37.0,
        "lon": -122.0,
        "risk": 2,
        "why": "w",
        "unusual": 1,
        "stands_out": "s",
        "slug": "elm",
    }
    held = {"risk": {}, "unusual": {(1, "Elm St / Main St"): "37.00000,-122.00000"}}
    with (
        mock.patch.object(corner_pages.build, "map_places", return_value=held),
        mock.patch.object(corner_pages.build, "line_note", return_value=""),
        mock.patch.object(corner_pages.build, "road_note", return_value=""),
        mock.patch.object(corner_pages.build, "ranked_years", return_value=None),
        mock.patch.object(corner_pages.build, "shell", side_effect=lambda *a, **k: a[2]),
    ):
        none = corner_pages.Known({}, {})
        body = corner_pages.page(Site(), Town(), corner, none)  # type: ignore[arg-type]
        # The slide decks show these same words (``deck.add_walking``).
        words = corner_pages.bike_words(Site(), Town(), corner, none)  # type: ignore[arg-type]
        assert words is not None and "<p" in words.said and words.said in body
        # The recorded crashes' view (no view=), on the corner: its collision diagrams show.
        assert 'crash-map.html?corner=37.00000,-122.00000"' in body
        assert "on record here" not in body  # a map without crashes is not taken for none
        crash = {"ym": "Jun 2016", "sv": "3", "si": None, "lat": 37.0, "lon": -122.0}
        span = {"a": "2015-01", "b": "2024-12"}
        mapped = corner_pages.Known({"DATA": [crash], "TIMELINE": span, "SITES": []}, {})
        body = corner_pages.page(Site(), Town(), corner, mapped)  # type: ignore[arg-type]
        assert body.count('href="../../crash-map.html?corner=37.00000,-122.00000"') == 1
        assert "See its crashes on the biking map" in body
        # A changed corner's page gives what was changed and when, and no crash figures
        # before and since it (Geoff, 2026-12-18).
        from bike_safety_ca.report import changed

        state = {
            "month": "2022-08",
            "changes": [{"month": "2022-08", "label": "Protected bike lane"}],
            "rate": {"before": {"per_year": 2.51}, "since": {"per_year": 2.48}},
            "state": "watching",
            "reason": "fewer",
            "word": "fewer",
            "history": [],
        }
        for shown in (mapped, none):
            now = corner | {"change": changed.note(state)}
            body = corner_pages.page(Site(), Town(), now, shown)  # type: ignore[arg-type]
            assert "Changed, still watching: Protected bike lane, August 2022.</p>" in body
            assert "Fewer so far" not in body and "2.48" not in body
        # A risky pin of the same number and streets somewhere else is another corner's,
        # from a map made before the ranks moved: the stand-out pin is used.
        held["risk"] = {(2, "Elm St / Main St"): "37.10000,-122.00100"}
        body = corner_pages.page(Site(), Town(), corner, none)  # type: ignore[arg-type]
        # The recorded crashes' view (no view=), on the corner: its collision diagrams show.
        assert 'crash-map.html?corner=37.00000,-122.00000"' in body
        # With no pin in the right place, the map opens close on the corner, naming none.
        held["unusual"] = {(1, "Elm St / Main St"): "37.10000,-122.00100"}
        body = corner_pages.page(Site(), Town(), corner, none)  # type: ignore[arg-type]
        assert 'crash-map.html#37.00000,-122.00000,18"' in body
        assert "corner=" not in body


def test_corner_addresses_stay_with_their_corners_when_their_ranks_swap(tmp_path: Path) -> None:
    # CP-01 on a real ranking: two spellings that make one address both take a place
    # tag, and each corner keeps its address when the two swap ranks.
    from bike_safety_ca.site import corner_pages

    config = _outputs(tmp_path)
    ranked = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    table = pd.read_csv(ranked).assign(streets=["A-Street / B Street", "A Street / B Street"])

    def slugs(rows: pd.DataFrame) -> dict[tuple[float, float], str]:
        rows.to_csv(ranked, index=False)
        city = site.load(config, tmp_path).cities[0]
        return {(c["lat"], c["lon"]): c["slug"] for c in corner_pages.listed(city)}

    first = slugs(table)
    moved = ["streets", "latitude", "longitude"]
    swapped = table.copy()
    swapped[moved] = table[moved].iloc[::-1].to_numpy()
    assert len(set(first.values())) == 2
    assert all(s.startswith("a-street-b-street-") for s in first.values())
    assert slugs(swapped) == first


def _kept_town(tmp_path: Path, published: str) -> Path:
    """``_outputs`` with six ranked corners in Exampleton, so the sixth is on no list, and
    the published corner addresses ``published``."""
    config = _outputs(tmp_path)
    ranked = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    streets = ["Elm", "Oak", "Ash", "Fir", "Yew", "Pine"]
    pd.DataFrame(
        {
            "rank": range(1, 7),
            "streets": [f"{s} Street / Main Street" for s in streets],
            "latitude": [37.0 + i / 100 for i in range(6)],
            "longitude": [-122.0 - i / 100 for i in range(6)],
            "in_city": True,
            "major": "Arterial",
            "minor": "Local",
            "observed_bike_crashes": [6, 5, 4, 3, 3, 2],
            "car_crashes": 5,
            "expected_bike_crashes": [3.0, 2.5, 2.0, 1.5, 1.4, 1.0],
        }
    ).to_csv(ranked, index=False)
    (config.parent / site.PUBLISHED_CORNERS).write_text(published)
    return config


def test_a_published_corner_page_is_kept_when_its_corner_leaves_the_lists(
    tmp_path: Path,
) -> None:
    # A corner whose page was published keeps it at the same address once it is on no
    # list: a plain note, its change note, the crash map, and the data credit; no rank
    # and no word on how sure a list is of it.
    from bike_safety_ca.report import changed

    config = _kept_town(
        tmp_path,
        "# published\nexampleton/corner/elm-street-main-street\n"
        "exampleton/corner/pine-street-main-street  # left the lists\n",
    )
    state = {
        "at": [37.05, -122.05],
        "state": "noted",
        "changes": [{"month": "2022-08", "label": "Protected bike lane"}],
    }
    folder = tmp_path / "out" / "exampleton"
    (folder / changed.FILE).write_text(json.dumps({"corners": [state]}))
    loaded = site.load(config, tmp_path)
    assert loaded.published == {
        "exampleton/corner/elm-street-main-street",
        "exampleton/corner/pine-street-main-street",
    }
    out = tmp_path / "site"
    site.build(loaded, out, thumbnails=False)
    corners = out / "exampleton" / "corner"
    # The five listed corners have their usual pages, Pine Street its kept one.
    assert {p.name for p in corners.iterdir()} == {
        f"{s}-street-main-street" for s in ("elm", "oak", "ash", "fir", "yew", "pine")
    }
    listed = (corners / "elm-street-main-street" / "index.html").read_text()
    assert "no longer on" not in listed and "Risky intersection #1" in listed
    kept = (corners / "pine-street-main-street" / "index.html").read_text()
    main = kept[kept.index('<main id="main">') : kept.index("</main>")]
    text = html.unescape(re.sub(r"<[^>]+>", " ", main))
    assert "Pine Street / Main Street" in text
    assert "This intersection is no longer on Exampleton's lists" in text
    assert "Changed: Protected bike lane, August 2022." in text
    assert 'href="../../crash-map.html#37.05000,-122.05000,18"' in kept
    assert site.CRASH_CREDIT in text
    for said in ("#", "Risky intersection", "chance", "too few", "sure", "likely"):
        assert said not in text
    # Sixth on the risky list, it is under the city page's "Show more" there, its kept
    # page linked from its row; nowhere else on the city page (Geoff, 2026-12-19).
    city = (out / "exampleton" / "index.html").read_text()
    assert city.count("pine-street-main-street") == 1
    fold = city[city.index('<details class="fold"><summary>Show rank 6</summary>') :]
    assert "corner/pine-street-main-street/index.html" in fold[: fold.index("</details>")]


def test_a_cleared_corner_is_on_no_list_and_its_published_page_is_a_kept_one(
    tmp_path: Path,
) -> None:
    # A stand-out corner cleared under the watching rule (past its watching years, its
    # record since not standing out) is off the list altogether, as the crash map has
    # it: no list corner, strong or resting on too few crashes, so its page says nothing
    # of how it stood out. A page it had stays at its address as the kept page.
    import types
    import unittest.mock as mock

    from bike_safety_ca.report import changed
    from bike_safety_ca.site import corner_pages

    cleared: dict[str, Any] = {"state": "cleared", "month": "2021-03"}
    cleared["changes"] = [{"month": "2021-03", "label": "Signal upgrade"}]
    states = [cleared | {"at": [37.0, -122.0]}, cleared | {"at": [37.2, -122.2]}]
    (tmp_path / changed.FILE).write_text(json.dumps({"corners": states}))
    city = types.SimpleNamespace(name="Town", id="town", folder=tmp_path)
    odd = pd.DataFrame(
        {
            "streets": [
                "Elm Street / Main Street",
                "Oak Avenue / Main Street",
                "Ash Street / Main Street",
            ],
            "latitude": [37.0, 37.1, 37.2],
            "longitude": [-122.0, -122.1, -122.2],
            "observed_bike_crashes": [4, 3, 2],
            "background_bike_crashes": [1.1, 0.8, 0.3],
            "chance_above_background": [0.95, 0.93, 0.92],
            "weak": [False, False, True],
            # The corner states' change at each (``corner_states.listing_rows``).
            "change": [states[0], None, states[1]],
            "change_state": ["cleared", None, "cleared"],
        }
    )
    elm = {"name": "Elm Street / Main Street", "lat": 37.0, "lon": -122.0}
    with (
        mock.patch.object(corner_pages.build, "corners", return_value=[]),
        mock.patch.object(corner_pages.build, "unusual", return_value=odd),
        mock.patch.object(corner_pages.build, "ranked_years", return_value=None),
        mock.patch.object(corner_pages, "_shared", return_value=set()),
        mock.patch.object(corner_pages, "_slugs", return_value={"elm-street-main-street": elm}),
    ):
        on_lists = corner_pages.listed(city)  # type: ignore[arg-type]
        assert [(c["name"], c.get("unusual")) for c in on_lists] == [
            ("Oak Avenue / Main Street", 1)
        ]
        published = types.SimpleNamespace(published={"town/corner/elm-street-main-street"})
        assert corner_pages.kept(published, city, on_lists) == [  # type: ignore[arg-type]
            elm | {"slug": "elm-street-main-street", "kept": True}
        ]


def test_a_kept_page_says_which_crash_map_list_still_holds_its_corner(tmp_path: Path) -> None:
    # A kept page says the corner is on neither list only when it is on neither of the
    # crash map's: one still among the map's risky intersections (beyond the city page's
    # first five) or its stand-out corners says so, with its number there.
    import types
    import unittest.mock as mock

    from bike_safety_ca.site import corner_pages

    page = tmp_path / "crash-map.html"
    risky = [{"c": n, "n": f"R{n}", "lat": 37.0 + n / 100, "lon": -122.0} for n in range(1, 21)]
    page.write_text(f"<script>const RANKED={json.dumps(risky)};const X=1;</script>")
    odd = [
        {"c": 1, "n": "U1", "lat": 37.5, "lon": -122.5},
        {"c": 2, "n": "U2", "lat": 37.06, "lon": -122.0},
    ]
    city = types.SimpleNamespace(name="Town", folder=tmp_path)
    lead = lambda lat, lon: corner_pages._still_listed(city, {"lat": lat, "lon": lon})  # type: ignore[arg-type]  # noqa: E731
    with (
        mock.patch.object(corner_pages.build, "found", return_value=page),
        mock.patch.object(corner_pages.build, "_map_unusual", return_value=odd[:1]),
    ):
        neither = lead(36.0, -121.0)
        assert "no longer on Town's lists: it is not listed as a risky intersection" in neither
        risk = lead(37.06, -122.00001)
        assert risk == (
            "This is #6 of the 20 risky intersections on the Town crash map. It is not on the"
            " list of intersections with more crashes than similar ones."
        )
        assert "not listed as a risky" not in risk
        assert lead(37.5, -122.5).endswith(
            "This is the only intersection with more crashes than similar ones on the Town"
            " crash map."
        )
    with (
        mock.patch.object(corner_pages.build, "found", return_value=page),
        mock.patch.object(corner_pages.build, "_map_unusual", return_value=odd),
    ):
        assert lead(37.06, -122.0).endswith(
            "This is #6 of the 20 risky intersections and #2 of the 2 intersections with more"
            " crashes than similar ones on the Town crash map."
        )
    with mock.patch.object(corner_pages.build, "found", return_value=None):
        assert "it is not listed as a risky intersection" in lead(37.06, -122.0)


def test_a_kept_page_never_takes_a_close_neighbours_number(tmp_path: Path) -> None:
    # Two corners about 9 m apart, both within SAME_CORNER: each page takes its own
    # entry, and one gone from a list takes nothing there, not its neighbour's number,
    # whether the neighbour has another name or the same one.
    import types
    import unittest.mock as mock

    from bike_safety_ca.site import corner_pages

    first: list[dict[str, Any]] = [
        {"n": f"R{n}", "lat": 37.0 + n / 100, "lon": -121.0} for n in range(1, 6)
    ]
    city = types.SimpleNamespace(name="Exampleton", folder=tmp_path)
    (tmp_path / "ranking").mkdir()

    def where(
        near: dict[str, Any], here: dict[str, Any], odd: list[int], name: str | None
    ) -> dict[str, tuple[int, int]]:
        entries = [*first, near, here]
        pd.DataFrame(
            {"latitude": [c["lat"] for c in entries], "longitude": [c["lon"] for c in entries]}
        ).to_csv(tmp_path / "ranking" / "intersection_ranking.csv", index=False)
        ranked = [c | {"c": n} for n, c in enumerate(entries, 1)]
        standouts = [ranked[n - 1] | {"c": k} for k, n in enumerate(odd, 1)]
        page = tmp_path / "crash-map.html"
        page.write_text(f"<script>const RANKED={json.dumps(ranked)};const X=1;</script>")
        with (
            mock.patch.object(corner_pages.build, "found", return_value=page),
            mock.patch.object(corner_pages.build, "_map_unusual", return_value=standouts),
        ):
            return corner_pages.on_map(city, 37.05, -122.05, name)  # type: ignore[arg-type]

    pine: dict[str, Any] = {"n": "Pine Street / Main Street", "lat": 37.05, "lon": -122.05}
    for neighbour in ("Other Street / Main Street", "Pine Street / Main Street"):
        near: dict[str, Any] = {"n": neighbour, "lat": 37.05008, "lon": -122.05}
        # Both on both lists: its own numbers.
        assert where(near, pine, [6, 7], pine["n"]) == {"risk": (7, 7), "unusual": (2, 2)}
        assert where(near, pine, [6, 7], None) == {"risk": (7, 7), "unusual": (2, 2)}
        # Only the neighbour stands out: Pine is risky #7 and on no stand-out list.
        assert where(near, pine, [6], pine["n"]) == {"risk": (7, 7)}
        assert where(near, pine, [6], None) == {"risk": (7, 7)}
        # Pine gone from both lists (the neighbour's row is still in the ranking).
        others = [c | {"c": n} for n, c in enumerate([*first, near], 1)]
        page = tmp_path / "crash-map.html"
        page.write_text(f"<script>const RANKED={json.dumps(others)};const X=1;</script>")
        with (
            mock.patch.object(corner_pages.build, "found", return_value=page),
            mock.patch.object(corner_pages.build, "_map_unusual", return_value=others),
        ):
            assert corner_pages.on_map(city, 37.05, -122.05, pine["n"]) == {}  # type: ignore[arg-type]


def test_a_published_corner_page_the_ranking_cannot_find_stops_the_build(
    tmp_path: Path,
) -> None:
    # Its page would be gone, so the build says so rather than drop it.
    config = _kept_town(tmp_path, "exampleton/corner/gone-street-main-street\n")
    with pytest.raises(ValueError, match="gone-street-main-street"):
        site.build(site.load(config, tmp_path), tmp_path / "site", thumbnails=False)


def test_published_corner_addresses_are_read_one_a_line(tmp_path: Path) -> None:
    path = tmp_path / site.PUBLISHED_CORNERS
    assert site.published_corners(path) == frozenset()  # no file, none
    path.write_text("\n# a note\na-town/corner/a-st-b-st\n  b-town/corner/c-st  # kept\n")
    assert site.published_corners(path) == {"a-town/corner/a-st-b-st", "b-town/corner/c-st"}
    for bad in ("a-town/a-st-b-st", "a-town/corner/A St", "a-town/corner/", "/corner/a"):
        path.write_text(bad + "\n")
        with pytest.raises(ValueError, match="not a corner page address"):
            site.published_corners(path)


def test_a_published_address_now_listed_under_another_shows_that_corners_page(
    tmp_path: Path,
) -> None:
    # KC-02: a page published while another corner shared its streets has a place tag;
    # once its streets are its own again, it is listed without one, and the tagged
    # address shows its listed page, not a kept one.
    from bike_safety_ca.site import corner_pages

    config = _kept_town(tmp_path, "")
    ranked = tmp_path / "out" / "exampleton" / "ranking" / "intersection_ranking.csv"
    table = pd.read_csv(ranked)
    shared = table.copy()
    shared.loc[5, "streets"] = "Elm Street / Main Street"
    shared.to_csv(ranked, index=False)
    city = site.load(config, tmp_path).cities[0]
    then = {c["slug"] for c in corner_pages.listed(city) if c["lat"] == 37.0}
    assert len(then) == 1 and next(iter(then)).startswith("elm-street-main-street-")
    old = next(iter(then))
    table.to_csv(ranked, index=False)
    (config.parent / site.PUBLISHED_CORNERS).write_text(f"exampleton/corner/{old}\n")
    loaded = site.load(config, tmp_path)
    city = loaded.cities[0]
    on_lists = corner_pages.listed(city)
    elm = next(c for c in on_lists if c["lat"] == 37.0)
    assert elm["slug"] == "elm-street-main-street"
    assert corner_pages.kept(loaded, city, on_lists) == [{**elm, "slug": old}]
    out = tmp_path / "site"
    site.build(loaded, out, thumbnails=False)
    page = (out / "exampleton" / "corner" / old / "index.html").read_text()
    assert "Risky intersection #1" in page and "no longer on" not in page
    # The untagged address of streets that are now shared names no one corner.
    shared.to_csv(ranked, index=False)
    (config.parent / site.PUBLISHED_CORNERS).write_text(
        "exampleton/corner/elm-street-main-street\n"
    )
    loaded = site.load(config, tmp_path)
    with pytest.raises(ValueError, match="elm-street-main-street"):
        corner_pages.kept(loaded, loaded.cities[0], corner_pages.listed(loaded.cities[0]))
    # One already among the lists' addresses is not looked for again.
    assert (
        corner_pages.kept(loaded, loaded.cities[0], [{**elm, "slug": "elm-street-main-street"}])
        == []
    )


def test_published_corner_pages_of_a_city_the_site_does_not_show_stop_the_load(
    tmp_path: Path,
) -> None:
    # KC-01: a city left out of the config, or a mistyped one, would lose its pages.
    config = _kept_town(tmp_path, "missing/corner/a-street-b-street\n")
    with pytest.raises(ValueError, match="corner pages of missing"):
        site.load(config, tmp_path)
    (config.parent / site.PUBLISHED_CORNERS).write_text("Bad Town/corner/a-b\n")
    with pytest.raises(ValueError, match="not a corner page address"):
        site.load(config, tmp_path)


@pytest.mark.parametrize("own", [False, True])
@pytest.mark.parametrize("kind", ["school", "station"])
def test_a_route_study_s_old_and_new_reasons_read_alike(own: bool, kind: str) -> None:
    """An export's own words changed to the site's (walkbike-routes ``Wording``): one made
    before and one made after read the same on the city page."""
    study = {
        "credits": ["Local sidewalks: Made-up list"] if own else [],
        "destinations": [{"id": "a", "kind": kind}],
    }
    traffic = ", on a street with 10,000 to 20,000 vehicles a day (+2); "
    any_trip = (
        "among the busiest 10% of streets for car trips to the destination"
        " (such as school drop-off) (+1); "
    )
    school = "in the top 10% of streets for school drop-off traffic (+1); "
    recorded = "on record" if own else "recorded on the map"
    old = f"no known sidewalk{traffic}{any_trip}crosswalk unknown (none on the map) (+1)"
    new = (
        f"no sidewalk {recorded} (check on site){traffic}"
        f"{school if kind == 'school' else any_trip}"
        "no crosswalk recorded on the map (check on site) (+1)"
    )
    assert site._route_words(old, study) == site._route_words(new, study) == site._plain(new)


def test_a_study_says_how_long_the_trips_its_lists_count_are(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from bike_safety_ca.actions import facts

    def said(walk: float | None, bike: float | None, *modes: str) -> str:
        runs = [
            {"id": "w", "summary": {"time_cap_min": walk}},
            {"id": "b", "summary": {"time_cap_min": bike}},
        ]
        data = {"runs": runs, "start": {"mode": "bike", "limit": 10.0}}
        monkeypatch.setattr(facts, "map_data", lambda study: data)
        monkeypatch.setattr(facts, "first_runs", lambda study: {"walk": "w", "bike": "b"})
        places = [{"mode": m} for m in modes or ("bike", "walk")]
        return site._trip_lengths({"priority": places, "_folder": Path()})

    # The length alone: never what the route map opens on.
    assert said(20.0, 20.0) == ", counting trips of up to 20 minutes"
    assert "counting trips of up to 15 minutes" in said(15.0, 15.0)
    both = "counting walking trips of up to 20 minutes and cycling trips of up to 15 minutes"
    assert both in said(20.0, 15.0)
    # Only the ways of travel that are listed, and only the lengths on record.
    assert "counting trips of up to 15 minutes" in said(20.0, 15.0, "bike")
    assert "counting walking trips of up to 20 minutes" in said(20.0, None)
    assert said(None, None) == ""


def test_the_contents_line_has_three_groups_named_as_the_headings_are() -> None:
    body = (
        '<h2 id="what-could-help">What could help in Oak &amp; Elm</h2>'
        '<h2 id="crashes"><svg></svg>Crash map</h2><h2 id="model">Risky intersections</h2>'
        '<h2 id="meeting">Take it to a meeting</h2>'
    )
    line = site._on_this_page(body, "Oak & Elm")
    assert re.findall(r"<div>(.*?)</div>", line) == [
        '<a href="#what-could-help">What could help</a>',
        '<span>Where to look:</span> <a href="#crashes">Crash map</a>'
        ' <a href="#model">Risky intersections</a>',
        '<span>Background:</span> <a href="#meeting">Take it to a meeting</a>',
    ]
    long = {
        "Walking: more crashes than similar intersections": "Walking: more crashes",
        "Biking: risky intersections": "Biking: risky",
        "Risky intersections": "Risky intersections",  # one way of travel: nothing to shorten
        "Walking and cycling routes": "Routes",
    }
    assert [site._short(x) for x in long] == list(long.values())
