"""The decks of a city with a walking map (site/deck_both.py), on made-up figures."""

from __future__ import annotations

import dataclasses
import html
import re
from pathlib import Path
from typing import Any

import pytest
from test_deck import MAP, _site

from bike_safety_ca.report import movement
from bike_safety_ca.report.corner_clues import Shared
from bike_safety_ca.site import build as site
from bike_safety_ca.site import (
    corner_pages,
    corner_parts,
    deck,
    deck_both,
    patterns,
    walking_corners,
    what_helps,
)

LEFT_WALK = corner_pages.Point(
    "left", "The driver was turning left", 7, 13, 16, "how drivers turn left", 0.31
)
LEFT_BIKE = corner_pages.Point(
    "left", "The other vehicle was turning left", 3, 5, 6, "sight lines near the corner"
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
    leads: bool = True,
    caution: str | None = None,
    helps: dict[bool, list[what_helps.Line]] | None = None,
) -> tuple[site.Site, deck.Facts]:
    """A city's facts, its corner pages answering with a point each for walking and biking."""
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
    on_foot = corner_pages.Words("said", points=(LEFT_WALK,))
    by_bike = corner_pages.Words("said", points=(LEFT_BIKE,))
    monkeypatch.setattr(corner_pages, "walk_words", lambda *a: on_foot)
    monkeypatch.setattr(corner_pages, "bike_words", lambda *a: by_bike)
    monkeypatch.setattr(site, "walking_leads", lambda city: leads)
    monkeypatch.setattr(site, "reporting_caution", lambda city: caution)
    monkeypatch.setattr(
        what_helps, "choose", lambda cities, id, walking: (helps or {}).get(walking, [])
    )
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
        "Stand-out intersections",
        "Intersections up close",
        "Risky intersections",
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
    bars = slide(slides, "Stand-out intersections")
    assert "<b>17</b> recorded" in bars and "<b>5</b> usual" in bars
    assert "about 4.6" not in bars and "width:100.0%" in bars and bars.count("100.0%") == 1
    # One slide for the corner on both lists, in its own page's figures.
    close = slide(slides, "Intersections up close")
    assert "Up close: Oak Avenue / Main Street" in close and close.count("Open its page") == 1
    assert '<p class="big">17</p><p class="what">pedestrian crashes, where about 5 is' in close
    assert "turning left: 7 of 13 where that is on record." in close
    assert (
        "<b>54%</b> turning left here" in close
        and "<b>31%</b> at Exampleton’s other intersections" in close
    )
    assert "Sight lines near the intersection." in close
    # No picture bears the biking words out, so its share is drawn.
    assert deck.DIAGRAMS not in close and "<b>60%</b> turning left<" in close
    # Each bar follows the words it draws, and comes before what to look at.
    assert (
        re.findall(r"In common|bars share|Worth looking at", close)
        == [
            "In common",
            "bars share",
            "Worth looking at",
        ]
        * 2
    )
    # Each route picture opens its own mode.
    routes = slide(slides, "Routes")
    assert "map.html#walking" in routes and "map.html#biking" in routes
    assert "3 questions" in slides[-1] and "17 pedestrian crashes where about 5" in slides[-1]
    page = deck.page(s, s.cities[0], found, SHOTS)
    assert "private" not in page and "report" not in re.sub(
        r"Police reports|police reports", "", text
    )
    assert "walking and biking maps" in page


def test_a_bar_names_what_it_counts_for_every_pattern() -> None:
    for words in corner_parts.WORDS.values():
        for key, label in words.items():
            point = corner_pages.Point(key, label, 12, 20, 24, "sight lines")
            bar = deck_both.common_bars(point, "Exampleton")
            assert f"<b>60%</b> {deck_both.COUNTED[key]}</span>" in bar
            # In the words of the line above it, but for its first few.
            assert deck_both.COUNTED[key].split()[-1].lower() in label.lower()


def test_a_city_with_no_walking_ranking_says_so(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    s, found = city_facts(monkeypatch, tmp_path, (), ranked=False, routes=False)
    assert set(deck.walking_views(found)) == {deck.WALK_ALL}
    taken = [x for x in SHOTS if x not in (deck.WALK_STAND_OUT, deck.WALK_RISKY)]
    slides = deck.slides(s, s.cities[0], found, taken)
    for label in ("Stand-out intersections", "Risky intersections"):
        assert "Exampleton has too few pedestrian crashes" in slide(slides, label)
    close = slide(slides, "Intersections up close")
    assert "Walking" not in close and "two close lone" in close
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
    bars = slide(slides, "Stand-out intersections")
    walk, bike = bars.split('class="mode b"')
    assert walk.count('class="pair"') == 1 and bike.count('class="pair"') == 3
    assert "Too Few" not in "".join(slides)
    close = slide(slides, "Intersections up close")
    assert "Two intersections up close" in close and close.count("Open its page") == 2


def test_only_corners_with_something_to_look_at_are_shown_up_close(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    # Oak is first on both lists, but only Ash's page has something worth looking at.
    corners = (
        foot(1, "Oak Avenue / Main Street", 0.001),
        foot(2, "Ash Lane / First Street", 0.002),
    )
    s, found = city_facts(monkeypatch, tmp_path, corners)
    assert found.up_close and found.up_close.one and found.up_close.walk
    assert found.up_close.walk.name.startswith("Oak")
    pages = [{"name": c.name, "lat": c.lat, "lon": c.lon, "slug": c.name[:3]} for c in corners]
    weak = dataclasses.replace(LEFT_WALK, has=5)  # fewer than half: only where no other will do

    def words(site_: Any, city: Any, page: dict[str, Any], *rest: Any) -> corner_pages.Words:
        return corner_pages.Words("said", points=said[page["slug"]])

    monkeypatch.setattr(corner_pages, "walk_words", words)
    monkeypatch.setattr(corner_pages, "bike_words", words)
    read = (corner_pages.Known({}, {}), pages)
    said: dict[str, tuple[corner_pages.Point, ...]] = {"Ash": (LEFT_WALK,)}
    for oaks, name in (((), "Ash"), ((weak,), "Ash"), ((LEFT_WALK,), "Oak")):
        said["Oak"] = oaks
        deck.add_walking(found, s, s.cities[0], "", read)
        assert found.up_close.one and found.up_close.walk
        assert found.up_close.walk.name.startswith(name)


def line(action: str, share: float) -> what_helps.Line:
    one = patterns.Found("dark", int(share * 100), 100, share, 0.2, 0.01)
    return what_helps.Line(action, one, None, 9, True, 100)


W1, W2, W3 = line("Walk 1", 0.6), line("Walk 2", 0.5), line("Walk 3", 0.4)
B1, B2 = line("Bike 1", 0.3), line("Bike 2", 0.2)


@pytest.mark.parametrize(
    ("walk", "bike", "leads", "shown"),
    [
        ([W1, W2, W3], [B1, B2], True, "W1 W2 B1"),
        ([W1, W2, W3], [B1, B2], False, "B1 B2 W1"),
        ([W1, W2, W3], [B1], False, "B1 W1 W2"),
        ([W1], [B1, B2], True, "W1 B1 B2"),
        ([W1], [B1], True, "W1 B1"),
        ([], [B1, B2], True, "B1 B2"),
        ([], [], True, ""),
    ],
)
def test_what_could_help_has_both_ways_the_one_that_leads_first(
    walk: Any, bike: Any, leads: bool, shown: str
) -> None:
    said = deck.pick_helps(walk, bike, leads)
    assert " ".join(f"{x.action[0]}{x.action[-1]}" for _, x in said) == shown
    assert all(walking is (x.action[0] == "W") for walking, x in said)


def test_what_could_help_is_said_as_the_city_page_says_it_or_left_out(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    oak = foot(1, "Oak Avenue / Main Street", 0.001)
    s, found = city_facts(monkeypatch, tmp_path, (oak,), helps={True: [W1, W2], False: [B1]})
    slides = deck.slides(s, s.cities[0], found, SHOTS)
    assert labels(slides)[2:5] == [
        "Stand-out intersections",
        "What could help",
        "Intersections up close",
    ]
    helped = slide(slides, "What could help")
    assert "What could help in Exampleton" in helped
    for walking, x in ((True, W1), (True, W2), (False, B1)):
        assert html.escape(x.evidence(walking)) in helped and x.action in helped
        share = x.found.share
        assert f'<p class="big">{share:.0%}</p>' in helped and f"width:{share:.1%}" in helped
    assert "../index.html#what-could-help" in helped
    assert "example.org/exampleton/#what-could-help" in helped
    card = next(m[0] for m in deck.CARD.finditer(slides[-1]) if "What could help?" in m[0])
    assert "Walk 1. " in card and "What do the crashes" not in slides[-1]
    # With nothing that could help, no slide, and the question of what they have in common.
    s, found = city_facts(monkeypatch, tmp_path, (oak,))
    slides = deck.slides(s, s.cities[0], found, SHOTS)
    assert "What could help" not in "".join(slides)
    assert "What do the crashes have in common?" in slides[-1] and "7 of 13" in slides[-1]


def test_the_way_of_getting_about_that_leads_is_first_on_every_slide(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    corners = (foot(1, "First Street / Oak Avenue", 0.01),)
    helps = {True: [W1], False: [B1, B2]}
    for leads in (True, False):
        s, found = city_facts(monkeypatch, tmp_path, corners, leads=leads, helps=helps)
        slides = deck.slides(s, s.cities[0], found, SHOTS)
        for each in slides[1:-1]:
            assert (each.index('class="mode w"') < each.index('class="mode b"')) is leads
        assert (slides[0].index(", walking<") < slides[0].index(", biking<")) is leads
        first = [m[0] for m in deck.CARD.finditer(slides[-1])]
        said = ("Exampleton, walking<", "Walk 1") if leads else ("Exampleton, biking<", "Bike 1")
        assert said[0] in first[0] and said[0] in first[1] and said[1] in first[1]


def test_missing_police_reports_are_said_once_beside_the_counts(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    said = "Some police reports appear to be missing."
    oak = (foot(1, "Oak Avenue / Main Street", 0.001),)
    s, found = city_facts(monkeypatch, tmp_path, oak, caution=said)
    slides = deck.slides(s, s.cities[0], found, SHOTS)
    assert f'<p class="caution">{said}</p>' in slide(slides, "The crash maps")
    assert "".join(slides).count(said) == 1
    s, found = city_facts(monkeypatch, tmp_path, oak)
    assert "caution" not in "".join(deck.slides(s, s.cities[0], found, SHOTS))


def test_a_deck_says_intersection_one_count_for_each_and_has_nine_slides_at_most(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    oak = foot(1, "Oak Avenue / Main Street", 0.001)
    s, found = city_facts(monkeypatch, tmp_path, (oak,), helps={True: [W1, W2], False: [B1]})
    found.hospital = deck.Hospital(
        "Example County", "2023–2024", (20.0, 20.0), (("0–9", 10.0, 10.0), ("10–17", 40.0, 40.0))
    )
    slides = deck.slides(s, s.cities[0], found, SHOTS)
    assert len(slides) == 9 and labels(slides)[-2] == "Bike injuries treated in hospital"
    whole = deck.site_page(s, [deck.CityDeck(s.cities[0], found, frozenset(SHOTS))])
    assert whole.count('<section class="slide') == 10
    for page in (deck.page(s, s.cities[0], found, SHOTS), whole):
        body = re.sub(r"<(style|script)\b.*?</\1>", "", page, flags=re.S)
        read = re.findall(r'(?:alt|aria-label|content)="([^"]*)"', body)
        words = " ".join([re.sub(r"<[^>]*>", " ", body), *read])
        assert not re.search(r"(?<!/)(?<!safer)corner", words, re.I)
        assert "private" not in page
    # 17 pedestrian crashes at Oak / Main in the bars, up close and on the last slide.
    for each in (slides[2], slides[4], slides[-1]):
        assert re.search(r">17<|: 17 pedestrian", each)
    bikes = {c.name: c.recorded for c in found.corners}["Oak Avenue / Main Street"]
    assert f'<p class="big">{bikes}</p><p class="what">bike crash' in slides[4]
    assert f"<b>{bikes}</b> recorded" in slides[2]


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
        return slide(deck.slides(s, s.cities[0], found, SHOTS), "Stand-out intersections")

    assert "Top intersections, 2015–2024, against" in bars()
    found.ranked_years = (2019, 2023)
    assert "Top intersections (walking 2015–2024, biking 2019–2023) against" in bars()
    found.walk_corners = []  # only the biking bars are left to date
    assert "Top intersections, 2019–2023, against" in bars()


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
        "Stand-out intersections",
        "Intersections up close",
        "Risky intersections",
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


def side_of(corner: deck.Corner, key: str = "right", has: int = 4) -> deck.Side:
    point = corner_pages.Point(key, "The other vehicle was turning right", has, 7, 7, "lanes")
    page = f"corner/{corner.number}/index.html"
    return deck.Side(corner.name, page, 7, 2.0, point, corner.boundary, corner.across, corner)


def looked(
    monkeypatch: pytest.MonkeyPatch,
    found: deck.Facts,
    closes: list[deck.UpClose],
    held: dict[Any, Any],
    taken: set[tuple[str, str]] | None = None,
) -> deck.UpClose | None:
    monkeypatch.setattr(
        deck.corner_drawings,
        "kinds",
        lambda page, spots, zoom: {s: held[s] for s in spots if s in held},
    )
    found.closes, found.up_close = closes, closes[0]
    deck.pick_sketch(found, Path("crash-map.html"), taken)
    return found.up_close


def test_the_corner_sketched_is_the_one_the_words_are_of(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    s, found = city_facts(monkeypatch, tmp_path, ())
    walk = dataclasses.replace(side_of(sketchable(2)), corner=None)
    corners = [sketchable(n) for n in (1, 2, 3)]
    closes = [deck.UpClose(walk, side_of(c)) for c in corners]
    # The first with a picture that bears its words out; one on both lists before the others.
    assert looked(monkeypatch, found, closes, held_at(3, FITS)) is closes[2]
    assert found.alike is corners[2]
    every = held_at(1, FITS) | held_at(2, FITS) | held_at(3, FITS)
    assert closes[1].one and looked(monkeypatch, found, closes, every) is closes[1]
    text = slide(deck.slides(s, s.cities[0], found, SHOTS), "Intersections up close")
    assert "Up close: Street 2 / Main" in text and "Collision diagrams at Street 2" in text
    assert "crash-map.html?area=all#" in text
    # With no such picture, the first close look keeps its words, and has bars alone.
    few, many = held_at(1, [[RIGHT, RIGHT]]), held_at(1, [[RIGHT]] * 8)
    for held in ({}, few, many):
        assert looked(monkeypatch, found, closes[:1], held) is closes[0] and found.alike is None
    other = [deck.UpClose(None, side_of(corners[0], "dark"))]  # the words are of the dark
    assert looked(monkeypatch, found, other, held_at(1, FITS)) and found.alike is None
    text = "".join(deck.slides(s, s.cities[0], found, SHOTS))
    assert "sketches" not in text and deck.DIAGRAMS not in text
    # Not the corner on the city line that another deck shows, where there is another.
    lines = [deck.UpClose(None, side_of(sketchable(n, True))) for n in (1, 2)]
    taken: set[tuple[str, str]] = set()
    assert looked(monkeypatch, found, lines, every, taken) is lines[0]
    assert looked(monkeypatch, found, lines, every, taken) is lines[1]


def test_the_close_look_says_the_sketch_s_marks_and_the_city_line(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    s, found = city_facts(monkeypatch, tmp_path, ())
    corner = dataclasses.replace(sketchable(1, True), across=("East <Valley>",))
    looked(monkeypatch, found, [deck.UpClose(None, side_of(corner))], held_at(1, FITS))
    text = slide(deck.slides(s, s.cities[0], found, SHOTS), "Intersections up close")
    assert "On the city line with East &lt;Valley&gt;, so a fix may need both cities." in text
    assert "Numbered circle: similar crashes drawn once" in text
    assert "Dashed box: crashes not drawn. Dashed line: the rest of a turn." in text
    assert "look straight" not in text
    # Said only where a turn on the picture has nothing else to show it.
    found.sketch = deck.Sketch(0, 0, False, False, straight=True)
    text = slide(deck.slides(s, s.cities[0], found, SHOTS), "Intersections up close")
    assert "Arrows end at the crash, so a turn can look straight." in text
    assert "Numbered circle" not in text and "Dashed" not in text


def test_the_city_line_note_names_the_cities_across_it() -> None:
    held = deck.held_corners(MAP)[0]
    assert (held.boundary, held.across) == (True, ("Nextown",))
    assert "with A &amp; B, C and D, so a fix may need all" in deck.on_line(
        True, ("A & B", "C", "D")
    )
    assert deck.on_line(True, ()) == f'<p class="line">{deck.ON_LINE}</p>'
    assert deck.on_line(False, ("Nextown",)) == deck.line_said(False, ("Nextown",)) == ""


@pytest.mark.parametrize("line", [True, False])
@pytest.mark.parametrize("walks", [True, False])
def test_a_closing_card_naming_a_corner_on_the_line_says_so(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, walks: bool, line: bool
) -> None:
    s, found = city_facts(monkeypatch, tmp_path, ())
    found.close = found.alike = sketchable(1, line)
    found.corners = [found.close]
    found.up_close = deck.UpClose(None, side_of(found.close))
    if not walks:
        found.foot = None
    # No picture was taken, so the cards alone name the corner; the site's deck reuses them.
    closing = deck.CARD.finditer("".join(deck.slides(s, s.cities[0], found, [])))
    named = [m[0] for m in closing if "Street 1 / Main" in m[0]]
    assert len(named) == 2 and all((deck.ON_LINE in card) is line for card in named)
    site_deck = deck.site_slides(s, [deck.CityDeck(s.cities[0], found, frozenset({deck.CORNER}))])
    reused = [m[0] for m in deck.CARD.finditer("".join(site_deck)) if "Street 1 / Main" in m[0]]
    assert reused and all((deck.ON_LINE in card) is line for card in reused)


def first_answer(slides: list[str]) -> str:
    """The intersection the last slide says to look at first, which has to be one of those
    whose bars the same deck shows."""
    card = next(m[0] for m in deck.CARD.finditer(slides[-1]) if m[1] == "1")
    said = re.search(r'<p class="say">(.*?): \d+ ', card)
    assert said is not None
    assert f'<p class="where">{said[1]}</p>' in slide(slides, "Stand-out intersections")
    return said[1]


@pytest.mark.parametrize("leads", ["walking", "biking", "biking alone"])
@pytest.mark.parametrize(
    ("line", "answer"),
    [
        # The only one inside the city is past those shown, so the first shown is named.
        ((True, True, True, False), 1),
        ((True, True, False, False), 3),
        ((False, True, True, True), 1),
        ((True,), 1),
    ],
)
def test_the_intersection_to_look_at_first_is_on_the_stand_out_slide(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    leads: str,
    line: tuple[bool, ...],
    answer: int,
) -> None:
    corners = tuple(
        dataclasses.replace(foot(n, f"Walk {n} / Main", n / 100), across=() if on else None)
        for n, on in enumerate(line, 1)
    )
    s, found = city_facts(monkeypatch, tmp_path, corners, leads=leads == "walking")
    found.corners = [sketchable(n, on) for n, on in enumerate(line, 1)]
    if leads == "biking alone":
        found.foot = None
    name = f"{'Walk' if leads == 'walking' else 'Street'} {answer} / Main"
    slides = deck.slides(s, s.cities[0], found, SHOTS)
    assert first_answer(slides) == name
    assert (deck.ON_LINE in slides[-1].split('data-q="2"')[0]) is line[answer - 1]


def test_the_answer_s_bars_are_shown_where_the_ranking_is_missing(tmp_path: Path) -> None:
    """DF-01: the map alone gives the bars, so a deck never names one it does not show."""
    s = _site(tmp_path)
    found = deck.facts(s, s.cities[0], MAP)
    assert found.corners and site.unusual(s.cities[0]) is None and found.foot is None
    slides = deck.slides(s, s.cities[0], found, [])
    assert first_answer(slides) in {c.name for c in found.corners[: deck.SHOWN]}
    whole = deck.site_slides(s, [deck.CityDeck(s.cities[0], found, frozenset({deck.CORNER}))])
    assert first_answer(whole) == first_answer(slides)


def test_the_site_s_deck_answers_with_an_intersection_it_lists(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Its answer comes from the city whose bars it shows, whichever cities it knows."""
    s, found = city_facts(monkeypatch, tmp_path, (foot(1, "Berkeley 1 / Main", 0.01),))
    _, other = city_facts(monkeypatch, tmp_path, (foot(1, "Frisco 1 / Main", 0.02),))
    city = s.cities[0]
    decks = [
        deck.CityDeck(dataclasses.replace(city, id=id), facts, frozenset(SHOTS))
        for id, facts in (("san-francisco", other), ("oakland", other), ("berkeley", found))
    ]
    s = dataclasses.replace(s, cities=tuple(d.city for d in decks))
    assert first_answer(deck.site_slides(s, decks)) == "Berkeley 1 / Main"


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
        assert found.up_close and found.up_close.walk and found.up_close.walk.name == name
        assert found.up_close.walk.boundary is noted
        out = deck.slides(s, s.cities[0], found, [])
        card = next(m[0] for m in deck.CARD.finditer("".join(out)) if "Which intersections" in m[0])
        assert name in card and (deck.ON_LINE in card) is noted
        close = slide(out, "Intersections up close")
        assert name in close and (deck.ON_LINE in close) is noted


def test_a_small_usual_count_is_not_about_under_one() -> None:
    assert [deck.about(x) for x in ("under 1", "under 0.1", "4")] == [
        "under 1",
        "under 0.1",
        "about 4",
    ]


def test_a_biking_only_deck_sketches_the_crashes_past_the_city_line_too() -> None:
    # ``pick_sketch`` counts every crash at the corner, so the picture and its link have the
    # margin's as well, which the map otherwise opens without (DSC-01).
    corner = deck.Corner(1, "A / B", 37.1, -122.1, 4, 1.0, (4, 4, movement.conflict(RIGHT)))
    found = deck.Facts("Exampleton", corners=[corner], alike=corner)
    assert found.foot is None
    assert deck.views(found)[deck.DIAGRAMS][0] == "?area=all#37.10000,-122.10000,19"


def test_print_names_the_folder_places_are_in(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """SCM-01: the address print shows is words, which no later step changes."""
    corners = (foot(1, "Oak Avenue / Main Street", 0.001, (left(5, 9, 17, "dark"),)),)
    s, found = city_facts(monkeypatch, tmp_path, corners, {"left", "dark"})
    top, under = (
        re.findall(
            r'<span class="url">([^<]*)',
            "".join(deck.slides(dataclasses.replace(s, place=p), s.cities[0], found, SHOTS)),
        )
        for p in ("", "ca")
    )
    assert any(x.startswith("example.org/exampleton/crash-map-walking.html") for x in top)
    assert under == [x.replace("example.org/", "example.org/ca/", 1) for x in top]
