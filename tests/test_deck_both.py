"""The decks of a city with a walking map (site/deck_both.py), on made-up figures."""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path
from typing import Any

import pytest
from test_deck import MAP, _site

from bike_safety_ca.report import movement
from bike_safety_ca.report.corner_clues import Shared
from bike_safety_ca.site import build as site
from bike_safety_ca.site import corner_pages, deck, deck_both, walking_corners

SAID = (
    '<ul class="corner-facts"><li><a href="x">#1</a></li></ul><h3>What the crashes have in'
    " common</h3>"
)
SHOTS = [
    deck.STAND_OUT,
    deck.RISKY,
    deck.DIAGRAMS,
    deck.CRASH_SHOT,
    deck.WALK_ALL,
    deck.WALK_STAND_OUT,
    deck.WALK_RISKY,
    deck.ROUTES_SHOT + "exampleton-schools",
    deck.ROUTES_WALK,
    deck.ROUTES_BIKE,
]


def foot(n: int, name: str, at: float, shared: tuple[Any, ...] = (), few: bool = False) -> Any:
    return walking_corners.Corner(
        n, name, 37 + at, -122 - at, 18 - n, 0, 1, "w", "about 4.6", few, True, shared
    )


def left(has: int, known: int, crashes: int, key: str = "left") -> Shared:
    return Shared(key, has, known, crashes)


def city_facts(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    corners: tuple[Any, ...],
    above: set[str] | None = None,
    ranked: bool = True,
    routes: bool = True,
) -> tuple[site.Site, deck.Facts]:
    """A city's facts, its corner pages answering with ``SAID`` for both sides."""
    s = _site(tmp_path)
    bikes = [dataclasses.replace(c, boundary=False) for c in deck.held_corners(MAP)]
    found = deck.Facts(
        "Exampleton",
        cyclist=300,
        fatal=1,
        serious=20,
        child=100,
        child_label="18 or under",
        risky=7,
        ranked_years=(2015, 2024),
        corners=bikes,
        close=bikes[1],
        alike=bikes[0],
        opens_corner=True,
        study=deck.Study("exampleton-schools", "schools", 9, 40, "cycling") if routes else None,
    )
    walking = walking_corners.Walking((2015, 2024) if ranked else None, 400, 2, 1, corners)
    monkeypatch.setattr(site, "on_foot", lambda city: walking)
    # The counts reach further back than the lists do.
    looked = site.Glance(years=(2013, 2024), cyclist=300)
    monkeypatch.setattr(site, "glance", lambda city: looked)
    pages = {
        (c.name, c.lat, c.lon): {"name": c.name, "lat": c.lat, "lon": c.lon, "slug": f"p{n}"}
        for n, c in enumerate([*corners, *bikes])
    }
    spots = [("walk", corner_pages._spot(p)) for p in pages.values()]
    about = corner_pages.Known(
        {},
        {},
        more=corner_pages.More(
            usual={spot: {"left": 0.31, "dark": 0.4} for spot in spots},
            above={spot: above or set() for spot in spots},
        ),
    )
    words = corner_pages.Words(SAID, "beside", "how")
    monkeypatch.setattr(corner_pages, "walk_words", lambda *a: words)
    monkeypatch.setattr(corner_pages, "bike_words", lambda *a: words)
    deck.add_walking(
        found,
        s,
        s.cities[0],
        "const RANKED=[{},{}];" if ranked else "",
        (about, list(pages.values())),
    )
    return s, found


def labels(slides: list[str]) -> list[str]:
    return [m[1] for s in slides if (m := re.search(r'aria-label="([^"]*)"', s))]


def slide(slides: list[str], label: str) -> str:
    return next(s for s in slides if deck._labelled(s, label))


def test_a_deck_shows_walking_beside_biking(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Oak / Main is on both lists; First / Oak alone has a pattern above the usual.
    oak = foot(1, "Oak Avenue / Main Street", 0.001, (left(5, 9, 17, "dark"),))
    other = foot(2, "First Street / Oak Avenue", 0.01, (left(7, 13, 16),))
    s, found = city_facts(monkeypatch, tmp_path, (oak, other), {"left", "dark"})
    slides = deck.slides(s, s.cities[0], found, SHOTS)
    assert labels(slides) == [
        "Cover",
        "The crash maps",
        "Stand-out corners",
        "One corner up close",
        "How the crashes happened",
        "Risky corners",
        "Routes",
        "Use it to",
    ]
    for each in slides:
        assert each.count("<div") == each.count("</div>") and each.count("</section>") == 1
    text = "".join(slides)
    # Walking and biking are never added, and fatal and serious are said apart.
    crashes = slide(slides, "The crash maps")
    assert '<p class="big">400</p>' in crashes and '<p class="big">300</p>' in crashes
    assert "2 were fatal and 1 was serious" in crashes and "1 was fatal and 20 were" in crashes
    assert "700" not in text and crashes.count("crashes since 2013") == 2
    # Whole numbers in the bars, all on one scale: 17 is the longest.
    bars = slide(slides, "Stand-out corners")
    assert "<b>17</b> recorded" in bars and "<b>5</b> usual" in bars
    assert "about 4.6" not in bars and "width:100.0%" in bars and bars.count("100.0%") == 1
    # The corner page's own words, less its links, under one heading for the two sides.
    close = slide(slides, "One corner up close")
    assert close.count(re.sub(r"</?a\b[^>]*>", "", SAID)) == 2 and 'href="x"' not in close
    assert "A page for each top corner: Oak Avenue / Main Street" in close
    # Never when the crashes happened: the pattern shown is the other corner's.
    how = slide(slides, "How the crashes happened")
    assert "First Street / Oak Avenue" in how and "7 of 13" in how
    assert "<b>54%</b> here" in how and "<b>31%</b>" in how and "corner/p1/" in how
    # The sketches are drawn, and open, with the crashes just past the city line.
    assert deck.views(found)[deck.DIAGRAMS][0].startswith("?area=all#")
    assert "crash-map.html?area=all#" in how
    # Each route picture opens its own mode.
    routes = slide(slides, "Routes")
    assert "map.html#walking" in routes and "map.html#biking" in routes
    assert "3 questions" in slides[-1] and "17 pedestrian crashes where about 5" in slides[-1]
    page = deck.page(s, s.cities[0], found, SHOTS)
    assert "private" not in page and "report" not in re.sub(
        r"Police reports|police reports", "", text
    )
    assert "walking and biking maps" in page


def test_a_share_is_compared_only_where_the_corner_page_says_well_above(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    corners = (foot(1, "First Street / Oak Avenue", 0.01, (left(7, 13, 16),)),)
    s, found = city_facts(monkeypatch, tmp_path, corners)
    assert found.walk_shared is None
    how = slide(deck.slides(s, s.cities[0], found, SHOTS), "How the crashes happened")
    assert "54%" not in how and "Walking" not in how and "two lone" in how


def test_a_city_with_no_walking_ranking_says_so(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    s, found = city_facts(monkeypatch, tmp_path, (), ranked=False, routes=False)
    assert set(deck.walking_views(found)) == {deck.WALK_ALL}
    taken = [x for x in SHOTS if x not in (deck.WALK_STAND_OUT, deck.WALK_RISKY)]
    slides = deck.slides(s, s.cities[0], found, taken)
    for label in ("Stand-out corners", "Risky corners"):
        assert "Exampleton has too few pedestrian crashes" in slide(slides, label)
    close = slide(slides, "One corner up close")
    assert "Walking" not in close and close.count('class="paper"') == 1
    # The questions are the biking ones, and the third is not of routes it lacks.
    assert "Routes" not in labels(slides)
    assert "bike crashes where about 1 is usual" in slides[-1] and "Who is at risk?" in slides[-1]


def test_few_walking_corners_give_fewer_bars_and_two_pages(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    corners = (
        foot(1, "First Street / Oak Avenue", 0.01),
        foot(2, "Too Few Street / Oak Avenue", 0.02, few=True),
    )
    s, found = city_facts(monkeypatch, tmp_path, corners)
    slides = deck.slides(s, s.cities[0], found, SHOTS)
    bars = slide(slides, "Stand-out corners")
    walk, bike = bars.split('class="mode b"')
    assert walk.count('class="pair"') == 1 and bike.count('class="pair"') == 3
    assert "Too Few" not in "".join(slides)
    close = slide(slides, "One corner up close")
    assert "A page for each top corner<" in close and close.count("Open this page") == 2


def test_a_corner_page_that_says_what_its_crashes_share_is_shown_first(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Oak is first on both lists, but only Ash's page says more than its figures.
    corners = (
        foot(1, "Oak Avenue / Main Street", 0.001),
        foot(2, "Ash Lane / First Street", 0.002),
    )
    s, found = city_facts(monkeypatch, tmp_path, corners)
    assert found.up_close and found.up_close.walk
    assert found.up_close.one and found.up_close.walk[0].startswith("Oak")
    pages = [{"name": c.name, "lat": c.lat, "lon": c.lon, "slug": c.name[:3]} for c in corners]

    def words(site_: Any, city: Any, page: dict[str, Any], *rest: Any) -> corner_pages.Words:
        return corner_pages.Words(SAID if page["slug"] == "Ash" else "<p>5</p>", "", "")

    monkeypatch.setattr(corner_pages, "walk_words", words)
    monkeypatch.setattr(corner_pages, "bike_words", words)
    deck.add_walking(found, s, s.cities[0], "", (corner_pages.Known({}, {}), pages))
    assert found.up_close.one and found.up_close.walk[0].startswith("Ash")


def test_a_route_map_of_one_mode_is_not_called_walking_or_biking(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    s, found = city_facts(monkeypatch, tmp_path, (foot(1, "First Street / Oak Avenue", 0.01),))
    for mode in ("walk", "bike"):
        page = tmp_path / f"{mode}.html"
        page.write_text(f'runs=[{{"id":"a","mode":"{mode}"}}];' + r"/\{mode\}/")
        taken = [x for x in SHOTS if x not in (deck.ROUTES_WALK, deck.ROUTES_BIKE)]
        slides = deck.slides(s, s.cities[0], found, [*taken, *deck.route_views(page)])
        routes = slide(slides, "Routes")
        assert "<h2>Routes to 9 schools</h2>" in routes and 'alt="Routes to schools' in routes
        assert not re.search("walking|biking", routes, re.I)
        card = next(m[0] for m in deck.CARD.finditer(slides[-1]) if m[1] == "3")
        assert "Routes to 9 schools" in card and not re.search("walking|biking", card, re.I)


def test_each_list_s_bars_are_dated_by_its_own_years(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    s, found = city_facts(monkeypatch, tmp_path, (foot(1, "First Street / Oak Avenue", 0.01),))

    def bars() -> str:
        return slide(deck.slides(s, s.cities[0], found, SHOTS), "Stand-out corners")

    assert "Top corners, 2015–2024, against" in bars()
    found.ranked_years = (2019, 2023)
    assert "Top corners (walking 2015–2024, biking 2019–2023) against" in bars()
    found.walk_corners = []  # only the biking bars are left to date
    assert "Top corners, 2019–2023, against" in bars()


def test_fatal_and_serious_are_said_only_where_the_map_holds_the_same_crashes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    s, _ = city_facts(monkeypatch, tmp_path, ())
    for name, value in (("ranked_years", None), ("unusual", None)):
        monkeypatch.setattr(site, name, lambda city, value=value: value)
    monkeypatch.setattr(site, "route_studies", lambda city: [])
    same = deck.facts(s, s.cities[0], 'const TOWN={"1":2,"2":8,"3":290};')
    other = deck.facts(s, s.cities[0], 'const TOWN={"1":2,"2":8,"3":300};')
    assert (same.cyclist, same.fatal, same.serious) == (300, 2, 8)
    assert (other.cyclist, other.fatal, other.serious) == (300, 0, 0)
    assert "were fatal" not in deck_both.bad("bike", 300, 0, 0, " since 2015")


def test_a_usual_count_is_a_whole_number_and_never_nought() -> None:
    assert [deck_both.whole(x) for x in (0.2, 0.5, 1.4, 2.5, 4.6)] == [
        "under 1",
        "1",
        "1",
        "3",
        "5",
    ]


def test_the_site_s_deck_mixes_walking_and_biking(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    oak = foot(1, "Oak Avenue / Main Street", 0.001, (left(7, 9, 17),))
    s, found = city_facts(monkeypatch, tmp_path, (oak,), {"left"})
    slides = deck.site_slides(s, [deck.CityDeck(s.cities[0], found, frozenset(SHOTS))])
    assert labels(slides) == [
        "Cover",
        "The cities",
        "The crash maps",
        "Stand-out corners",
        "One corner up close",
        "Risky corners",
        "Routes",
        "Use it to",
    ]
    assert "Exampleton, walking" in slides[0]
    assert "a walking map and a biking map" in slides[1]
    assert '<b class="big">400</b>' in slides[1] and '<b class="big">300</b>' in slides[1]
    assert deck.WALK_ALL in slides[1] and "in both counts" in slides[1]
    assert all("Example: Exampleton" in x for x in slides[2:-1])
    assert "3 questions" in slides[-1] and "shops and bus stops ©" in slides[-1]


def test_a_route_map_is_pictured_in_each_mode_only_where_it_opens_in_both(tmp_path: Path) -> None:
    page = tmp_path / "map.html"
    runs = '[{"id":"a","mode":"walk"},{"id":"b","mode":"bike"}]'
    page.write_text(rf"runs={runs};x.replace(/\{{mode\}}/,m)")
    assert deck.route_views(page) == {
        deck.ROUTES_WALK: ("#walking", deck.WINDOW),
        deck.ROUTES_BIKE: ("#biking", deck.WINDOW),
    }
    page.write_text(rf"runs={runs}")  # an export before the switch
    assert deck.route_views(page) == {}
    page.write_text(r'runs=[{"mode":"bike"}];/\{mode\}/')
    assert deck.route_views(page) == {}
    assert deck.route_views(tmp_path / "none.html") == {}


RIGHT = "cyclist going straight; car or truck right turn, same direction"
LEFT = "cyclist going straight; car or truck left turn, opposite direction"


@pytest.mark.parametrize(
    ("grouped", "drawn", "shown"),
    [
        (True, [[RIGHT, RIGHT], [RIGHT]], True),
        (True, [[RIGHT, RIGHT, LEFT], [RIGHT]], True),  # a drawing of two kinds
        (True, [[RIGHT, RIGHT]], False),  # two of the four that share it: the rest are counted
        (True, [[RIGHT], [RIGHT], [RIGHT], [RIGHT]], False),  # drawn, but nothing repeats
        (True, [[LEFT, LEFT, LEFT]], False),
        (True, [], False),  # still a numbered circle
        (False, [[RIGHT], [RIGHT], [RIGHT], [LEFT]], True),  # a map that draws each by itself
        (False, [[RIGHT], [RIGHT], [LEFT]], False),
    ],
)
def test_a_corner_is_sketched_only_where_the_map_draws_its_pattern(
    grouped: bool, drawn: list[list[str]], shown: bool
) -> None:
    pattern = (4, 7, movement.conflict(RIGHT))
    corner = deck.Corner(1, "A / B", 37.1, -122.1, 7, 2.0, pattern)
    assert deck.pattern_drawn(corner, {"grouped": grouped, "drawn": drawn}) is shown


def sketchable(n: int, line: bool = False) -> deck.Corner:
    pattern = (4, 7, movement.conflict(RIGHT))
    return deck.Corner(n, f"Street {n} / Main", 37 + n / 10, -122.1, 7, 2.0, pattern, line)


def held_at(n: int, drawn: list[list[str]], worst: str = "3344") -> dict[Any, Any]:
    every = [[RIGHT, sv] for sv in worst] + [[LEFT, "1"]] * 3
    left = sum(map(len, drawn)) < len(every)
    lines = {"onward": True, "straight": False, "box": left}
    return {(37 + n / 10, -122.1): {"grouped": True, "drawn": drawn, "all": every} | lines}


FITS = [[RIGHT] * 4]
CROWDED = [[RIGHT] * 4, [LEFT], [LEFT], [LEFT]]


def picked(
    monkeypatch: pytest.MonkeyPatch,
    corners: list[deck.Corner],
    held: dict[Any, Any],
    taken: set[tuple[str, str]] | None = None,
) -> deck.Facts:
    def kinds(page: Path, spots: list[Any], zoom: int) -> dict[Any, Any]:
        assert zoom == deck.DIAGRAM_ZOOM
        return {s: held[s] for s in spots if s in held}

    monkeypatch.setattr(deck.corner_drawings, "kinds", kinds)
    found = deck.Facts("Exampleton", alike=corners[0], could_sketch=corners)
    deck.pick_sketch(found, Path("crash-map.html"), taken)
    return found


def test_the_first_corner_whose_pattern_is_drawn_is_sketched_or_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    corners = [sketchable(n) for n in (1, 2, 3)]
    short = held_at(1, [[RIGHT, RIGHT]])  # the map says nothing of the second
    assert picked(monkeypatch, corners, short | held_at(3, FITS)).alike is corners[2]
    none = picked(monkeypatch, corners, short)
    assert none.alike is None and deck.DIAGRAMS not in deck.views(none)
    # One with few drawings comes before a crowded one, which is still better than none.
    both = held_at(1, CROWDED) | held_at(2, FITS)
    assert picked(monkeypatch, corners, both).alike is corners[1]
    assert picked(monkeypatch, corners, held_at(1, CROWDED)).alike is corners[0]
    # Falls say less of a street's design than a conflict does, however plainly drawn.
    fall = "cyclist going straight" + movement.NO_OTHER
    falls = dataclasses.replace(corners[1], pattern=(4, 4, movement.conflict(fall)))
    both = held_at(1, CROWDED) | held_at(2, [[fall] * 4])
    assert picked(monkeypatch, [corners[0], falls], both).alike is corners[0]


def test_a_corner_on_the_city_line_is_sketched_last_and_not_in_two_decks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    corners = [sketchable(1, True), sketchable(2, True), sketchable(3)]
    held = held_at(1, FITS) | held_at(2, FITS) | held_at(3, CROWDED)
    assert picked(monkeypatch, corners, held).alike is corners[2]
    taken: set[tuple[str, str]] = set()
    assert picked(monkeypatch, corners[:2], held, taken).alike is corners[0]
    assert picked(monkeypatch, corners[:2], held, taken).alike is corners[1]
    # The same corner again where the second city has no other.
    assert picked(monkeypatch, corners[:1], held, taken).alike is corners[0]


def test_a_corner_on_the_line_is_known_with_no_neighbour_named() -> None:
    held = MAP.replace('"l": ["Nextown"]', '"l": []', 1)
    assert held != MAP and deck.held_corners(held)[0].boundary


def test_the_sketch_says_the_worst_injuries_its_marks_and_the_city_line(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    s, found = city_facts(monkeypatch, tmp_path, (foot(1, "First Street / Oak Avenue", 0.01),))
    # The fatal crashes are of another kind than the one shared, so are not said of it.
    seen = picked(monkeypatch, [sketchable(1, True)], held_at(1, FITS, "1224"))
    found.alike, found.sketch = seen.alike, seen.sketch
    assert seen.sketch == deck.Sketch(1, 2, True, True, True, False)
    both = "".join(deck.slides(s, s.cities[0], found, SHOTS))
    found.foot = None
    alone = "".join(deck.slides(s, s.cities[0], found, SHOTS))
    for text in (both, alone):
        assert "a car or truck was turning right: 1 was fatal and 2 were serious</p>" in text
        assert deck.ON_LINE in text
        assert "Numbered circle: similar crashes drawn once" in text
        assert "Dashed box: crashes not drawn. Dashed line: the rest of a turn." in text
        assert "look straight" not in text
    seen = picked(monkeypatch, [sketchable(1)], held_at(1, FITS))
    found.alike, found.sketch = seen.alike, deck.Sketch(0, 0, False, False)
    text = "".join(deck.slides(s, s.cities[0], found, SHOTS))
    assert "turning right</p>" in text and deck.ON_LINE not in text
    assert "Numbered circle" not in text and "Dashed" not in text
    # Said only where a turn on the picture has nothing else to show it.
    found.sketch = deck.Sketch(0, 0, False, False, straight=True)
    text = "".join(deck.slides(s, s.cities[0], found, SHOTS))
    assert "Arrows end at the crash, so a turn can look straight." in text


def test_the_city_line_note_names_the_cities_across_it(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    held = deck.held_corners(MAP)[0]
    assert (held.boundary, held.across) == (True, ("Nextown",))
    s, found = city_facts(monkeypatch, tmp_path, (foot(1, "First Street / Oak Avenue", 0.01),))
    corner = dataclasses.replace(sketchable(1, True), across=("Nextown",))
    seen = picked(monkeypatch, [corner], held_at(1, FITS))
    found.alike, found.sketch = seen.alike, seen.sketch
    text = "".join(deck.slides(s, s.cities[0], found, SHOTS))
    said = "On the city line with Nextown, so a fix may need both cities."
    assert text.count(said) >= 2 and deck.ON_LINE not in text  # the slide, and its closing card
    assert "with A &amp; B, C and D, so a fix may need all" in deck.on_line(
        True, ("A & B", "C", "D")
    )
    found.alike = dataclasses.replace(corner, across=("East <Valley>",))
    text = "".join(deck.slides(s, s.cities[0], found, SHOTS))
    assert "East <Valley>" not in text and text.count("with East &lt;Valley&gt;, so") >= 2
    assert deck.on_line(False, ("Nextown",)) == deck.line_said(False, ("Nextown",)) == ""


@pytest.mark.parametrize("line", [True, False])
@pytest.mark.parametrize("walks", [True, False])
def test_a_closing_card_naming_a_corner_on_the_line_says_so(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, walks: bool, line: bool
) -> None:
    s, found = city_facts(monkeypatch, tmp_path, ())
    found.close = found.alike = sketchable(1, line)
    if not walks:
        found.foot = None
    # No picture was taken, so the cards alone name the corner; the site's deck reuses them.
    closing = deck.CARD.finditer("".join(deck.slides(s, s.cities[0], found, [])))
    named = [m[0] for m in closing if "Street 1 / Main" in m[0]]
    assert len(named) == 2 and all((deck.ON_LINE in card) is line for card in named)
    site_deck = deck.site_slides(s, [deck.CityDeck(s.cities[0], found, frozenset({deck.CORNER}))])
    reused = [m[0] for m in deck.CARD.finditer("".join(site_deck)) if "Street 1 / Main" in m[0]]
    assert reused and all((deck.ON_LINE in card) is line for card in reused)


def test_walking_corners_on_the_line_come_last_and_say_so(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    line = dataclasses.replace(foot(1, "Line / Main", 0.01, (left(9, 10, 17),)), across=())
    own = foot(2, "Own / Main", 0.02, (left(9, 10, 16),))
    for corners, name, noted in (
        ((line, own), "Own / Main", False),
        ((line,), "Line / Main", True),
    ):
        s, found = city_facts(monkeypatch, tmp_path, corners, {"left"})
        assert found.walk_shared and found.walk_shared.corner.name == name
        assert found.up_close and found.up_close.walk and found.up_close.walk[0] == name
        assert found.up_close.walk_line is noted
        out = deck.slides(s, s.cities[0], found, [])
        card = next(m[0] for m in deck.CARD.finditer("".join(out)) if "Which corners" in m[0])
        assert name in card and (deck.ON_LINE in card) is noted
        for label in ("One corner up close", "How the crashes happened"):
            slide = next(x for x in out if deck._labelled(x, label))
            assert name in slide and (deck.ON_LINE in slide) is noted


def test_a_small_usual_count_is_not_about_under_one() -> None:
    assert [deck.about(x) for x in ("under 1", "under 0.1", "4")] == [
        "under 1",
        "under 0.1",
        "about 4",
    ]


@pytest.mark.parametrize("walks", [True, False])
def test_with_no_corner_to_sketch_the_walking_half_is_shown_or_no_slide(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, walks: bool
) -> None:
    shares = (left(7, 13, 14),) if walks else ()
    s, found = city_facts(
        monkeypatch, tmp_path, (foot(1, "First Street / Oak Avenue", 0.01, shares),), {"left"}
    )
    found.alike = None
    text = "".join(deck.slides(s, s.cities[0], found, SHOTS))
    assert ("How the crashes happened" in text) is walks
    assert "sketches" not in text and deck.DIAGRAMS not in text


def test_a_biking_only_deck_sketches_the_crashes_past_the_city_line_too() -> None:
    # ``pick_sketch`` counts every crash at the corner, so the picture and its link have the
    # margin's as well, which the map otherwise opens without (DSC-01).
    corner = deck.Corner(1, "A / B", 37.1, -122.1, 4, 1.0, (4, 4, movement.conflict(RIGHT)))
    found = deck.Facts("Exampleton", corners=[corner], alike=corner)
    assert found.foot is None
    assert deck.views(found)[deck.DIAGRAMS][0] == "?area=all#37.10000,-122.10000,19"
