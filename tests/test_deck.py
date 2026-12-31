"""Each city's slide deck (site/deck.py), on made-up figures (no real records)."""

from __future__ import annotations

import dataclasses
import json
import re
from pathlib import Path

import pytest

from bike_safety_ca.hospital import combined
from bike_safety_ca.site import build as site
from bike_safety_ca.site import deck

ELM = {"c": 1, "n": "Elm Street / Main Street", "lat": 37.0, "lon": -122.0, "o": 6, "t": 0.84}
ELM.update({"w": "made up", "l": ["Nextown"], "p": [3, 6, "car or truck left turn"]})
OAK = {"c": 2, "n": "Oak Avenue / Main Street", "lat": 37.001, "lon": -122.001, "o": 5, "t": 1.27}
ASH = {"c": 3, "n": "Ash Lane / First Street", "lat": 37.002, "lon": -122.002, "o": 4, "t": 0.02}
MAP = (
    '<html><head><meta name="crash-map-links" content="corner"></head><body><script>'
    f'const UNUSUAL={{"y":"2015–2024","c":{json.dumps([ELM, OAK, ASH, {"c": "bad"}])}}};'
    f"const RANKED={json.dumps([{'c': n} for n in range(1, 8)])};"
    "</script></body></html>"
)

HOSPITAL = """# Bike injuries treated in hospital: Example County, 2023–2024

Text.

<h3 id="table-totals">Bike injuries treated in hospital, all riders</h3>

| Age | ED visits per 100,000 | Admissions per 100,000 | Both per 100,000 | Share admitted |
|---|---:|---:|---:|---:|
| 0–9 | 80.0 | 1 to 5 | 81.0 to 95.0 | 0 to 6% |
| 10–14 | 240.0 | 6.0 | 246.0 | 2% |
| All ages | 100.0 | 10.3 to 11.1 | 118.1 to 118.9 | 8 to 10% |

*Note.*

<h3 id="table-vehicle">Motor vehicle involved, share of bicycle injuries treated</h3>

| Age | All riders |
|---|---:|
| 0–9 | 12 to 22% |
| 10–14 | 27 to 38.6% |
"""


@pytest.mark.parametrize(
    ("part", "whole", "said"),
    [
        (70, 166, "About 4 in 10"),  # Los Altos, 42%: "1 in 2" overstates it
        (140, 330, "About 4 in 10"),  # Pleasanton, 42%
        (124, 332, "About 4 in 10"),  # Menlo Park, 37%: "1 in 3" understates it
        (96, 330, "About 3 in 10"),  # Fairfield, 29%
        (91, 296, "1 in 3"),  # Cupertino, 31%: close enough
        (67, 244, "1 in 4"),  # San Mateo, 27%
        (98, 437, "1 in 4"),  # Redwood City, 22%
        (199, 5718, "1 in 29"),  # San Francisco
        (28, 100, "1 in 4"),  # just at the margin
        (279, 1000, "1 in 4"),
        (281, 1000, "About 3 in 10"),
        (2, 49, "1 in 24"),
        (45, 100, "1 in 2"),
        (449, 1000, "About 4 in 10"),
        (50, 100, "1 in 2"),
        (48, 100, "1 in 2"),
        (46, 100, "1 in 2"),  # 5 in 10 is no closer
        (51, 100, "51%"),
        (0, 10, ""),
        (3, 0, ""),
    ],
)
def test_a_share_is_one_in_n_only_where_that_is_close(part: int, whole: int, said: str) -> None:
    assert deck._one_in(part, whole) == said


def test_no_share_is_said_more_than_five_points_from_itself() -> None:
    for part in range(1, 501):
        a, b = re.search(r"(\d+) in (\d+)", deck._one_in(part, 1000)).groups()  # type: ignore[union-attr]
        assert abs(int(a) / int(b) - part / 1000) <= 0.05


def test_the_crash_map_s_own_lists_give_the_corners_and_the_count() -> None:
    corners = deck.held_corners(MAP)
    # An entry not in the map's form is left out; the rest keep the map's order.
    assert [c.number for c in corners] == [1, 2, 3]
    # One on too few crashes to be sure is left out too: a slide cannot say so (Geoff,
    # 2026-12-19: every 2-crash corner is said to have too few wherever it is shown).
    few = MAP.replace('"c": 2,', '"c": 2, "f": true,', 1)
    assert few != MAP and [c.number for c in deck.held_corners(few)] == [1, 3]
    assert corners[0].boundary and not corners[1].boundary
    assert corners[0].pattern == (3, 6, "car or truck left turn") and corners[1].pattern is None
    assert deck.ranked_count(MAP) == 7
    assert deck.ranked_count("<html>no lists</html>") == 0
    assert deck.held_corners("<html>no lists</html>") == []


def test_the_pictures_are_taken_of_the_map_alone_at_the_corner_up_close(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from PIL import Image

    seen: list[tuple[str, str]] = []

    def shot(
        page: Path, target: Path, view: str = "", size: str = "1000,640", scale: int = 1
    ) -> bool:
        seen.append((view, size))
        width, height = (int(n) * scale for n in size.split(","))
        Image.new("RGB", (width, height), "white").save(target)
        return True

    monkeypatch.setattr(site, "thumbnail", shot)
    page = tmp_path / "crash-map.html"
    page.write_text(MAP)
    found = deck.Facts("Exampleton", risky=7, corners=deck.held_corners(MAP), opens_corner=True)
    # Up close: the first not on the city line, so its crashes are the city's own.
    found.close = found.alike = found.corners[1]
    taken = deck.pictures(page, tmp_path / "deck", found)
    assert taken == {deck.STAND_OUT, deck.RISKY, deck.CORNER, deck.DIAGRAMS}
    assert sorted(seen) == sorted(
        [
            ("?view=unusual", "1200,800"),
            ("?view=risk", "1200,800"),
            ("?view=unusual&corner=37.00100,-122.00100", "720,560"),
            ("?area=all#37.00100,-122.00100,19", "360,240"),  # shown at twice the size
        ]
    )
    # A map whose address cannot open a corner gives no pop-up picture; no browser, none.
    found.opens_corner = False
    assert deck.CORNER not in deck.views(found)
    monkeypatch.setattr(site, "thumbnail", lambda *_, **__: False)
    assert deck.pictures(page, tmp_path / "deck2", found) == set()


def test_the_crash_pattern_slide_needs_half_the_crashes_to_share_one() -> None:
    _, corner, _ = deck.held_corners(MAP)

    def alike(pattern: tuple[int, int, str] | None) -> bool:
        return deck._alike(dataclasses.replace(corner, pattern=pattern))

    assert alike((3, 6, "car or truck left turn")) and alike((2, 3, "car or truck left turn"))
    assert not alike((2, 5, "car or truck left turn")) and not alike(None)
    # With no such corner there is no picture of one, and no slide or question about it.
    found = deck.Facts("Exampleton", close=corner)
    assert deck.DIAGRAMS not in deck.views(found)


def test_the_county_s_hospital_figures_are_read_from_its_report(tmp_path: Path) -> None:
    (tmp_path / "hospital_example.md").write_text(HOSPITAL)
    county = site.County("example", "Example County", tmp_path / "hospital_example")
    h = deck.hospital(county)
    assert h is not None
    assert (h.county, h.years, h.all_ages) == ("Example County", "2023–2024", (118.1, 118.9))
    assert h.by_age == (("0–9", 81.0, 95.0), ("10–14", 246.0, 246.0))
    assert h.vehicle_most == 39  # the highest end of any age's range
    assert h.county_id == "example"  # its page on the site, county/example/
    # A narrow range is one number; a wide one stays a range.
    assert deck._figure(118.1, 118.9) == "119" and deck._figure(81.0, 95.0) == "81–95"
    # No report, or one without its tables: no slide.
    assert deck.hospital(site.County("x", "X County", None)) is None
    (tmp_path / "bare.md").write_text("# Bike injuries: X County, 2023–2024\n")
    assert deck.hospital(site.County("x", "X County", tmp_path / "bare")) is None


def test_a_walking_and_biking_report_s_rates_keep_their_own_years(tmp_path: Path) -> None:
    """Its title gives the years of its headline figures, and its bicycle rates cover fewer."""
    text = HOSPITAL.replace(
        "# Bike injuries treated in hospital: Example County, 2023–2024\n",
        f"# {combined.TITLE}: Example County, 2022–2024\n",
    )
    county = site.County("example", "Example County", tmp_path / "h")
    said = (
        f"The sections from here to “Limits” are {combined.BIKE_ONLY}2023–2024 except the trends."
    )
    (tmp_path / "h.md").write_text(text.replace("Text.", said))
    h = deck.hospital(county)
    assert h is not None and h.years == "2023–2024"
    shown = "".join(
        deck.slides(_site(tmp_path), _site(tmp_path).cities[0], deck.Facts("X", hospital=h), [])
    )
    assert "Example County, 2023–2024</p>" in shown and "2022–2024" not in shown
    # Without that sentence the years are not known: no slide, rather than the title's years.
    (tmp_path / "h.md").write_text(text)
    assert deck.hospital(county) is None


def test_hospital_figures_as_the_report_writes_them_and_where_it_lacks_some(
    tmp_path: Path,
) -> None:
    """Thousands separators are read; an age the report has no figure for ("none") is
    left off the chart, and then nothing is said of every age group (CD-02)."""
    text = (
        HOSPITAL.replace("| 246.0 |", "| 1,246.0 |")
        .replace("| 0–9 | 80.0 | 1 to 5 | 81.0 to 95.0 |", "| 0–9 | none | none | none |")
        .replace("| 10–14 | 27 to 38.6% |", "| 10–14 | none |")
    )
    (tmp_path / "h.md").write_text(text)
    h = deck.hospital(site.County("example", "Example County", tmp_path / "h"))
    assert h is not None and h.by_age == (("10–14", 1246.0, 1246.0),)
    assert h.vehicle_most is None
    # Every age's share given, but one age missing from the vehicle table: no claim either.
    (tmp_path / "h.md").write_text(HOSPITAL.replace("| 10–14 | 27 to 38.6% |\n", ""))
    h = deck.hospital(site.County("example", "Example County", tmp_path / "h"))
    assert h is not None and h.vehicle_most is None
    # A scale of nothing draws empty bars, not a division by zero.
    # A group without a rate could be the highest: no group is named or drawn darker, and
    # the slide leads with all ages (DC-01).
    gap = HOSPITAL.replace("| All ages |", "| 15–19 | none | none | none | none |\n| All ages |", 1)
    (tmp_path / "h.md").write_text(gap)
    h = deck.hospital(site.County("example", "Example County", tmp_path / "h"))
    assert h is not None and len(h.by_age) == 2 and not h.every_age
    assert deck.most_hurt(h) is None
    shown = "".join(
        deck.slides(_site(tmp_path), _site(tmp_path).cities[0], deck.Facts("X", hospital=h), [])
    )
    assert "Who is hurt on bikes, by age" in shown and "are hurt most" not in shown
    assert 'class="age lit"' not in shown and '<p class="big">119</p>' in shown
    zero = deck.Hospital("X County", "2023–2024", (0.0, 0.0), (("0–9", 0.0, 0.0),))
    assert 'style="width:0.0%"' in deck._ages(zero)


def test_the_age_group_hurt_most_is_named_only_where_it_clearly_is() -> None:
    def h(*ages: tuple[str, float, float]) -> deck.Hospital:
        return deck.Hospital("X County", "2023–2024", (100.0, 110.0), ages)

    clear = h(("0–9", 80, 95), ("10–14", 240, 250), ("15–19", 150, 200))
    assert deck.most_hurt(clear) == ("10–14", 240, 250)
    # Ranges that overlap: no group is clearly highest.
    assert deck.most_hurt(h(("0–9", 80, 245), ("10–14", 240, 250))) is None
    assert deck.most_hurt(h(("0–9", 80, 95))) is None
    # The group named is the one drawn darker.
    chart = deck._ages(clear, "10–14")
    assert (
        chart.count('class="age lit"') == 1 and 'class="age lit"><span class="label">10–14' in chart
    )
    page = "".join(
        deck.slides(
            _site(Path(".")), _site(Path(".")).cities[0], deck.Facts("X", hospital=clear), []
        )
    )
    assert (
        "Ages 10–14 have the highest bike injury rate" in page and '<p class="big">245</p>' in page
    )
    assert "against 100–110 for all ages" in page


def test_every_bar_has_the_same_track_whatever_its_label() -> None:
    """The bars' lengths are shares of one track, with the labels in their own column, so
    a longer label never makes a bar shorter (CD-01)."""
    corners = [
        deck.Corner(1, "A / B", 37.0, -122.0, 10, 1.0),
        deck.Corner(2, "C / D", 37.0, -122.0, 9, 2.5),
        deck.Corner(3, "E / F", 37.0, -122.0, 5, 0.02),
    ]
    bars = deck._bars(corners)
    widths = [float(w) for w in re.findall(r'class="(?:seen|usual)" style="width:([\d.]+)%"', bars)]
    assert widths == [100.0, 10.0, 90.0, 25.0, 50.0, 0.2]
    assert bars.count('<span class="track">') == 6 and bars.count('<span class="label">') == 6
    assert ".bar{display:grid;grid-template-columns:1fr 28cqw;" in deck.STYLE


def test_the_keys_move_slides_only_where_one_slide_shows() -> None:
    """Stacked on a phone, the page scrolls as any page: the script's keys, taps and
    address only act in the one-slide layout, which the style and script share (CD-03)."""
    assert f"matchMedia('{deck.STACKED}')" in deck.SCRIPT
    assert f"@media {deck.STACKED}{{" in deck.STYLE
    assert "if(!one()||ev.altKey" in deck.SCRIPT and "if(one()&&!ev.target" in deck.SCRIPT
    assert "addEventListener('hashchange'" in deck.SCRIPT
    assert "STACKED" not in deck.SCRIPT.replace(deck.STACKED, "")
    # Print keeps the slide layout, whatever paper Chrome tests the queries against.
    assert all(q.startswith("screen and ") for q in deck.STACKED.split(","))


def _site(tmp_path: Path) -> site.Site:
    city = site.City("exampleton", "Exampleton", "example", tmp_path, "exampleton", "exampleton")
    county = site.County("example", "Example County", None)
    return site.Site(
        "Bike safety in Exampleton",
        "Intro.",
        (),
        {"example": county},
        (city,),
        contact="hello@example.org",
        url="https://example.org",
    )


def test_a_deck_shows_only_what_the_city_has_and_never_the_reports(tmp_path: Path) -> None:
    s = _site(tmp_path)
    city = s.cities[0]
    corners = deck.held_corners(MAP)
    full = deck.Facts(
        "Exampleton",
        period="2015 to June 2024",
        cyclist=300,
        child=100,
        child_label="18 or under",
        risky=7,
        ranked_years=(2015, 2024),
        corners=corners,
        close=corners[1],
        alike=corners[0],
        opens_corner=True,
        study=deck.Study("exampleton-schools", "schools", 9, 40, "cycling"),
        hospital=deck.Hospital(
            "Example County", "2023–2024", (118.1, 118.9), (("0–9", 81, 95),), 39, "example"
        ),
    )
    taken = [
        deck.STAND_OUT,
        deck.RISKY,
        deck.CORNER,
        deck.DIAGRAMS,
        deck.CRASH_SHOT,
        deck.ROUTES_SHOT + "exampleton-schools",
    ]
    text = deck.page(s, city, full, taken)
    assert text.count('<section class="slide') == 9
    for said in (
        "What the maps show for Exampleton",
        '<p class="big">300</p>',
        "1 in 3",
        "(100 of 300)",
        "Risky intersections: where the most bike crashes are expected",
        "Stand-out intersections: more bike crashes than similar ones",
        "Click any intersection: Oak Avenue / Main Street",
        "<b>0.8</b> usual",
        "<b>under 0.1</b> usual",
        '<p class="big">5</p>',
        "Routes to schools",
        "streets and crossings to look at first are marked on the cycling routes",
        "Police reports miss many bike injuries",
        '<p class="big">119</p>',
        "at most 39% involved a motor vehicle",
        '<a href="https://example.org/exampleton/">example.org/exampleton/</a>',
        "mailto:hello@example.org",
        site.CRASH_CREDIT.replace("'", "&#x27;"),
        site.HOSPITAL_CREDIT,
        '<img src="../routes-exampleton-schools/map.webp"',
        '<img src="../crash-map.webp"',
    ):
        assert said in text, said
    # The deck does not assume the reports are public.
    assert "briefing" not in text.lower() and "report/" not in text
    # How many corners are ranked or stand out is never said: just the corners.
    assert '<p class="big">7</p>' not in text and "12 " not in text and ">40<" not in text
    # Both corner slides set the two kinds side by side, each lighting its own.
    assert text.count('<div class="kinds">') == 2
    assert text.count('class="kind risky here"') == 1 and text.count('class="kind odd here"') == 1
    # Each picture opens the page it shows, with its address written out for print.
    for href, shown in (
        ("../crash-map.html", "example.org/exampleton/crash-map.html"),
        ("../crash-map.html?view=risk", "example.org/exampleton/crash-map.html?view=risk"),
        ("../crash-map.html?view=unusual", "example.org/exampleton/crash-map.html?view=unusual"),
        (
            "../crash-map.html?view=unusual&amp;corner=37.00100,-122.00100",
            "example.org/exampleton/crash-map.html?view=unusual&amp;corner=37.00100,-122.00100",
        ),
        (
            "../crash-map.html?area=all#37.00000,-122.00000,19",
            "example.org/exampleton/crash-map.html?area=all#37",
        ),
        (
            "../routes-exampleton-schools/map.html",
            "example.org/exampleton/routes-exampleton-schools/map.html",
        ),
        ("../../county/example/index.html", "example.org/county/example/<"),
    ):
        assert f'<a href="{href}">' in text, href
        assert f'<span class="url">{shown}' in text, shown
    # With the places in a folder of their own, print names it: the city's and the county's.
    moved = deck.page(dataclasses.replace(s, place="ca"), city, full, taken)
    printed = re.findall(r'<span class="url">([^<]*)', moved)
    assert printed == [
        x.replace("example.org/", "example.org/ca/", 1)
        for x in re.findall(r'<span class="url">([^<]*)', text)
    ]
    assert ".open a{display:none}" in deck.STYLE and ".open .url{display:inline" in deck.STYLE
    # One age group only: none is said to stand out.
    assert "Who is hurt on bikes, by age" in text and "are hurt most" not in text
    # A city with only its crash counts: the cover, the crash map and the close.
    bare = deck.Facts("Exampleton", period="2015 to 2024", cyclist=40)
    text = deck.page(s, city, bare, [])
    assert text.count('<section class="slide') == 3
    assert "<img" not in text and "Routes to schools" not in text and "hospital" not in text
    assert "school-route figures" not in text


def test_the_site_s_deck_shows_examples_from_different_cities(tmp_path: Path) -> None:
    corners = deck.held_corners(MAP)
    one = site.City("exampleton", "Exampleton", "example", tmp_path, "exampleton", "exampleton")
    two = site.City("plainville", "Plainville", "example", tmp_path, "plainville", "plainville")
    s = site.Site(
        "Bike safety in Exampleton",
        "Intro.",
        (),
        {"example": site.County("example", "Example County", None)},
        (one, two),
        url="https://example.org",
    )
    hospital = deck.Hospital(
        "Example County",
        "2023–2024",
        (118.1, 118.9),
        (("0–9", 81, 95), ("10–14", 240, 250)),
        39,
        "example",
    )

    def facts(name: str) -> deck.Facts:
        return deck.Facts(
            name,
            period="2015 to 2024",
            cyclist=300,
            risky=7,
            ranked_years=(2015, 2024),
            corners=corners,
            close=corners[1],
            alike=corners[0],
            opens_corner=True,
            hospital=hospital,
        )

    every = frozenset({deck.STAND_OUT, deck.RISKY, deck.CORNER, deck.DIAGRAMS, deck.CRASH_SHOT})
    decks = [
        deck.CityDeck(one, facts("Exampleton"), every),
        deck.CityDeck(two, facts("Plainville"), every),
    ]
    picked = deck.examples(s, decks)
    # Each example from a city not used yet while one is left, then any city.
    assert [(label, d.city.id) for label, d, _ in picked] == [
        ("The crash map", "exampleton"),
        ("Risky intersections", "plainville"),
        ("Stand-out intersections", "exampleton"),
        ("One intersection up close", "exampleton"),
        ("Bike injuries treated in hospital", "exampleton"),
    ]
    text = deck.site_page(s, decks)
    assert text.count('<section class="slide') == 2 + len(picked) + 1
    for said in (
        "What the maps show for your city",
        '<b class="big">2</b><span class="what">cities</span>',
        '<b class="big">1</b><span class="what">counties</span>',
        "Example: Exampleton",
        "Example: Plainville",
        "Example: Example County",
        # The city decks' pictures and links, as seen from the site's deck folder.
        '<img src="../plainville/deck/risky.webp"',
        '<a href="../plainville/crash-map.html?view=risk">',
        "example.org/plainville/crash-map.html?view=risk",
        '<a href="../county/example/index.html">',
        '<img src="../exampleton/crash-map.webp"',
        '<a href="../exampleton/index.html">',
        '<a href="https://example.org/">example.org</a>',
        site.CRASH_CREDIT.replace("'", "&#x27;"),
        site.HOSPITAL_CREDIT,
    ):
        assert said in text, said
    assert '<p class="big">7</p>' not in text and "12 " not in text
    # The last slide's cards come from the example cities, each naming its city.
    assert '<a class="thumb" href="../exampleton/crash-map.html?view=unusual">' in text
    assert '<p class="at">Exampleton</p>' in text
    assert "briefing" not in text.lower() and "report/" not in text


def test_the_site_s_deck_counts_cities_with_school_routes_whatever_their_pictures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A city counts once if any of its studies goes to schools, whichever study comes
    first and whether or not its map was pictured (GD-01)."""
    one = site.City("exampleton", "Exampleton", "example", tmp_path, "exampleton", "exampleton")
    two = site.City("plainville", "Plainville", "example", tmp_path, "plainville", "plainville")
    three = site.City("thirdton", "Thirdton", "example", tmp_path, "thirdton", "thirdton")
    s = site.Site(
        "Bike safety",
        "Intro.",
        (),
        {"example": site.County("example", "Example County", None)},
        (one, two, three),
    )
    stations = {"study": "Stations", "destinations": [{"kind": "station"}]}
    schools = {"study": "Schools", "destinations": [{"kind": "school"}, {"kind": "school"}]}
    studies = {"exampleton": [stations, schools], "plainville": [schools], "thirdton": [stations]}
    monkeypatch.setattr(site, "route_studies", lambda city: studies[city.id])
    decks = [deck.CityDeck(c, deck.Facts(c.name), frozenset()) for c in (one, two, three)]
    text = deck.site_page(s, decks)
    assert '<b class="big">2</b><span class="what">with routes to school mapped' in text
    # The tiles keep to three rows however many cities there are (GD-03).
    assert "grid-template-columns:repeat(8,1fr)" in text
    many = [
        deck.CityDeck(
            site.City(f"c{i}", f"C{i}", "example", tmp_path, "c", "c"), deck.Facts("C"), frozenset()
        )
        for i in range(33)
    ]
    monkeypatch.setattr(site, "route_studies", lambda city: [])
    s = dataclasses.replace(s, cities=tuple(d.city for d in many))
    assert "grid-template-columns:repeat(11,1fr)" in deck.site_page(s, many)


def test_a_site_with_no_cities_still_gets_its_deck(tmp_path: Path) -> None:
    """The site's deck is written even when no city's deck is (GD-02)."""
    s = site.Site(
        "Bike safety", "Intro.", (), {"example": site.County("example", "Example County", None)}, ()
    )
    built = site.build(s, tmp_path / "out", thumbnails=False)
    assert tmp_path / "out" / "deck" / "index.html" in built


def test_the_last_slide_asks_three_questions_with_the_city_s_own_answers(tmp_path: Path) -> None:
    s = _site(tmp_path)
    city = s.cities[0]
    corners = deck.held_corners(MAP)
    close = dataclasses.replace(corners[1], pattern=(2, 5, "car or truck right turn"))
    alike = dataclasses.replace(corners[2], pattern=(3, 5, "car or truck right turn"))
    found = deck.Facts(
        "Exampleton",
        period="2015 to 2024",
        cyclist=300,
        child=100,
        child_label="18 or under",
        corners=corners,
        close=close,
        alike=alike,
        opens_corner=True,
        study=deck.Study("exampleton-schools", "schools", 9, 40, "cycling"),
    )
    taken = [deck.STAND_OUT, deck.DIAGRAMS, deck.ROUTES_SHOT + "exampleton-schools"]
    last = deck.slides(s, city, found, taken)[-1]
    assert "3 questions it helps answer for Exampleton" in last
    assert f"{close.name}: {close.recorded} bike crashes where about" in last
    assert f"{alike.name}: 3 of 5, a car or truck was turning right" in last
    assert "1 in 3 bike crashes involved a rider 18 or under" in last
    fewer = dataclasses.replace(found, child=126)
    assert (
        "About 4 in 10 bike crashes involved a rider 18 or under"
        in (deck.slides(s, city, fewer, taken)[-1])
    )
    assert deck.EVIDENCE in last
    # Each picture opens the view it shows.
    assert (
        '<a class="thumb" href="../crash-map.html?view=unusual"><img src="stand-out.webp"' in last
    )
    assert '<a class="thumb" href="../routes-exampleton-schools/map.html">' in last
    # A city without the corner's pictures or a pattern: only the card it has data for.
    bare = deck.Facts("Exampleton", cyclist=300, child=100, child_label="18 or under")
    last = deck.slides(s, city, bare, [])[-1]
    assert (
        "1 question it helps answer for Exampleton" in last
        and "Which intersections first?" not in last
    )
    # Nothing to ask: the slide still says where the evidence goes.
    last = deck.slides(s, city, deck.Facts("Exampleton"), [])[-1]
    assert "Use it as evidence" in last and '<div class="qs">' not in last


def test_the_slide_buttons_draw_their_arrows() -> None:
    """A glyph arrow needs a font with it; a deck copied elsewhere showed blank buttons."""
    page = deck._page(_site(Path(".")), "T", "D", "", "../", "Home")
    assert "&larr;" not in page and "&rarr;" not in page
    assert page.count('<svg width="16" height="16"') == 2


def test_a_card_goes_by_its_data_and_its_picture_only_where_taken(tmp_path: Path) -> None:
    """DQ-01: no pictures still asks every question the data answers; DQ-03: each
    picture is named."""
    s = _site(tmp_path)
    close = dataclasses.replace(
        deck.held_corners(MAP)[1], pattern=(3, 5, "car or truck right turn")
    )
    found = deck.Facts(
        "Exampleton",
        cyclist=300,
        child=100,
        child_label="18 or under",
        close=close,
        alike=close,
        corners=[close],
    )
    last = deck.slides(s, s.cities[0], found, [])[-1]
    assert "3 questions it helps answer" in last and 'class="thumb"' not in last
    last = deck.slides(s, s.cities[0], found, [deck.DIAGRAMS])[-1]
    assert last.count('class="thumb"') == 1 and f'alt="Collision diagrams at {close.name}"' in last


def test_the_site_deck_asks_who_is_at_risk_of_another_example_city(tmp_path: Path) -> None:
    """DQ-02: the routes example has no answer, so the crash map's city gives it."""
    one = site.City("exampleton", "Exampleton", "example", tmp_path, "exampleton", "exampleton")
    two = site.City("plainville", "Plainville", "example", tmp_path, "plainville", "plainville")
    s = site.Site(
        "Bike safety",
        "Intro.",
        (),
        {"example": site.County("example", "Example County", None)},
        (one, two),
    )
    a = deck.Facts(
        "Exampleton", period="2015 to 2024", cyclist=300, child=100, child_label="18 or under"
    )
    b = deck.Facts(
        "Plainville",
        period="2015 to 2024",
        cyclist=50,
        study=deck.Study("plainville-schools", "schools", 4, 10, ""),
    )
    decks = [
        deck.CityDeck(one, a, frozenset({deck.CRASH_SHOT})),
        deck.CityDeck(two, b, frozenset({deck.ROUTES_SHOT + "plainville-schools"})),
    ]
    last = deck.site_slides(s, decks)[-1]
    assert "Who is at risk?" in last and '<p class="at">Exampleton</p>' in last
