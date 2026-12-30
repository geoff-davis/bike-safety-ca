"""Why each corner on a city page is there, and what is worth looking at (made-up data)."""

from __future__ import annotations

import inspect
import json
import re
from collections.abc import Mapping, Sequence
from html.parser import HTMLParser
from pathlib import Path

import geopandas as gpd
import pytest
from test_few_crashes import CORNERS, _city

from bike_safety_ca.report import corner_clues
from bike_safety_ca.report.corner_clues import Shared
from bike_safety_ca.site import build as site
from bike_safety_ca.site import street_signs, why_here

PK = "cyclist going straight; car or truck "
LEFT = PK + "left turn, opposite direction"
RIGHT = PK + "right turn, same direction"
SAME = PK + "going straight, same direction"
CROSS = PK + "going straight, from the cyclist's left"
RAN = "Traffic signals and signs"


def _keys(crashes: Sequence[Mapping[str, object]]) -> list[str]:
    return [p.key for p in corner_clues.shared(crashes)]


def test_the_rule_the_pages_and_the_reports_share() -> None:
    """The bar and the words Geoff agreed for the city reports. A change here changes both
    the pages and the reports; neither may keep its own."""
    assert (corner_clues.LEAST, corner_clues.SHARE) == (3, 0.40)
    said = {
        (key, control): (corner_clues.look(key, control) or ("",))[0]
        for key in corner_clues.KEYS
        for control in ("", "signal", "stops")
    }
    left = "how drivers turn left across cyclists’ path"
    sight = "sight lines, such as cars parked near the corner"
    for control in ("", "signal", "stops"):
        assert said["dark", control] == "lighting at the intersection"
        # At a signal, its own phase comes first (Geoff, 2026-12-29).
        assert said["right", control].endswith("separating cyclists from right-turning drivers")
        assert ("signal phase" in said["right", control]) is (control == "signal")
        assert said["same", control] == "a separated bike lane"
        assert said["cross", control] == sight
        assert said["child", control] == ""  # who is there, not what to do
    assert said["left", ""] == said["left", "stops"] == left
    assert "bicycle signal" in said["left", "signal"]
    # The signal's timing is suggested only where the street map shows a signal.
    assert "timing" in said["signal", "signal"]
    assert said["signal", ""] == "how easy the light or stop sign is to see"
    assert "stop signs" in said["signal", "stops"]
    # The page's module has no bar, remedy or source of its own.
    page = inspect.getsource(why_here)
    assert "highways.dot.gov" not in page and "0.4" not in page
    assert all(words not in page for words in said.values() if words)


def test_nothing_is_said_below_the_bar() -> None:
    assert _keys([{"pk": LEFT}] * 2) == []  # two crashes never share a pattern
    assert _keys([{"pk": LEFT}] * 3 + [{"pk": RIGHT}] * 2) == ["left"]
    # 3 of 7 is over 40%; 3 of 8 is not. Those that do not say are left out of the share.
    assert _keys([{"lt": "C"}] * 3 + [{"lt": "A"}] * 4) == ["dark"]
    assert _keys([{"lt": "C"}] * 3 + [{"lt": "A"}] * 5) == []
    unsaid: list[dict[str, str | None]] = [{"lt": "-"}, {"lt": None}, {}]
    assert corner_clues.shared([*[{"lt": "C"}] * 3, *[{"lt": "A"}] * 4, *unsaid]) == [
        Shared("dark", 3, 7, 10)
    ]
    # "Other / unknown" holds recorded causes too: it counts against, an empty one does not.
    assert _keys([{"cause": RAN}] * 3 + [{"cause": ""}] * 9) == ["signal"]
    assert _keys([{"cause": RAN}] * 3 + [{"cause": "Other / unknown"}] * 5) == []


def test_each_movement_is_told_apart() -> None:
    for pk, key in ((LEFT, "left"), (RIGHT, "right"), (SAME, "same"), (CROSS, "cross")):
        assert _keys([{"pk": pk}] * 3) == [key]
    assert _keys([{"pk": PK + "parked, same direction"}] * 3) == []
    for unknown in ("no other vehicle", "movement not stated", "other parties, not a vehicle"):
        assert corner_clues.flags({"pk": f"cyclist going straight; {unknown}"})["left"] is None
    # A pedestrian's movement is never "the other vehicle"'s (CW-02).
    walker = "cyclist going straight; pedestrian going straight, same direction"
    assert _keys([{"pk": walker}] * 3) == []
    assert _keys([{"pk": SAME}] * 3 + [{"pk": walker}] * 9) == ["same"]
    # A turn is known though its direction is not (CW-03); going straight, the way is not.
    left, right, ahead = (
        {"pk": f"{PK}{move}, direction not stated"}
        for move in ("left turn", "right turn", "going straight")
    )
    assert corner_clues.shared([left] * 3 + [right] * 5) == [Shared("right", 5, 8, 8)]
    assert corner_clues.flags(ahead) | {"dark": None} == corner_clues.flags({}) | {
        "left": False,
        "right": False,
    }
    # All eight have a movement on record; the way is known in three (CW-05).
    for way, said in (
        (SAME, "The other vehicle was going the same way in all 3 where that is known."),
        (
            CROSS,
            "The other vehicle came from the cyclist’s left or right, across their path, in"
            " all 3 where that is known.",
        ),
    ):
        assert why_here.why(corner_clues.shared([{"pk": way}] * 3 + [ahead] * 5)) == said


def test_only_the_ranking_s_years_are_counted() -> None:
    """CW-01: a row's patterns are of the crashes its count is of, not of every year."""
    held = json.dumps([{"si": 1, "y": y, "lt": "C"} for y in (2015, 2019, 2020, 2020)])
    page = f"<script>const DATA={held};</script>"
    assert why_here.patterns(page, (2019, 2020))[1] == [Shared("dark", 3, 3, 3)]
    assert why_here.patterns(page, (2020, 2020))[1] == []
    assert why_here.patterns(page)[1] == [Shared("dark", 4, 4, 4)]


def test_why_here_says_two_patterns_then_children_and_students() -> None:
    found = [
        Shared("left", 6, 7, 8),
        Shared("signal", 5, 8, 8),
        Shared("dark", 4, 8, 8),
        Shared("child", 4, 8, 8),
    ]
    assert why_here.why(found) == (
        "The other vehicle was turning left in 6 of the 7 with a movement on record; someone"
        " ran a light or stop sign in 5 of the 8; 4 of the 8 involved someone 18 or under."
    )
    # Rounded no finer than the model is, and a mode at a time.
    assert why_here.school(1368, False) == (
        "An estimated 1,400 students a school day would bike through on the way to school."
    )
    assert why_here.school(50, True) == (
        "An estimated 50 students a school day would walk through on the way to school."
    )
    assert "after dark" not in str(why_here.look(found)) and len(why_here.look(found)) == 2
    assert why_here.school(why_here.STUDENTS - 1, False) == ""
    assert why_here.why([]) == "" and why_here.look([]) == []
    assert why_here.count(9, 2, 1, "about 1.7") == (
        "9 bike crashes, 1 fatal, 1 serious, where similar corners average about 1.7."
    )


def test_a_signal_counts_only_where_the_map_is_sure(tmp_path: Path) -> None:
    assert corner_clues.signal_there([5.0]) and corner_clues.signal_there([12, 14, 20])
    assert not corner_clues.signal_there([12, 14]) and not corner_clues.signal_there([])
    assert not corner_clues.signal_there([31, 32, 33])  # the next corner's
    assert corner_clues.stops_there([8, 9, 10], [])
    assert not corner_clues.stops_there([8, 9, 10], [40]) and not corner_clues.stops_there([8], [])
    # The same through a street map's nodes.
    here = gpd.GeoSeries(gpd.points_from_xy([-122.2], [37.8]), crs=4326).to_crs(street_signs.UTM)
    x, y = float(here.x.iloc[0]), float(here.y.iloc[0])
    at = gpd.points_from_xy([x + 12, x - 12, x], [y, y, y + 12])
    nodes = gpd.GeoDataFrame({"control": ["signal", "signal", None]}, geometry=at, crs=26910)
    assert street_signs.control(nodes, 37.8, -122.2) == ""
    for kind, said in (("signal", "signal"), ("stop", "stops")):
        assert street_signs.control(nodes.assign(control=kind), 37.8, -122.2) == said
    # A corner marked doubtful by hand says nothing.
    held = tmp_path / "signs.json"
    both = {"A / B": "signal", "C / D": "stops"}
    held.write_text(json.dumps({"corners": {"x": both}, "doubtful": {"x": {"A / B": "why"}}}))
    assert why_here.controls("x", held) == {"C / D": "stops"}
    assert why_here.controls("y", held) == {} == why_here.controls("x", tmp_path / "none.json")


def test_the_repository_s_signs_are_of_the_expected_form() -> None:
    held = json.loads((Path(__file__).parent.parent / why_here.SIGNS).read_text())
    assert set(held) == {"corners", "doubtful"}
    for city, corners in held["corners"].items():
        assert set(corners.values()) <= {"signal", "stops"}, city
    for city, doubtful in held["doubtful"].items():
        assert set(doubtful) <= set(held["corners"][city]) and all(doubtful.values())


class _Page(HTMLParser):
    def __init__(self, text: str) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.feed(text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        held = dict(attrs)
        self.ids.add(held.get("id") or "")
        if tag == "a" and held.get("href"):
            self.links.append(str(held["href"]))


def _section(folder: Path) -> str:
    page = (folder / "index.html").read_text()
    at = page.find('<h2 id="unusual"')
    return page[at : page.index('<h2 id="crashes"')] if at >= 0 else ""


@pytest.mark.parametrize("listed", [0, 1, 2, 7])
def test_every_listed_corner_says_why_and_every_link_leads_somewhere(
    tmp_path: Path, listed: int
) -> None:
    """A city with no stand-out corner, with one on 2 crashes, with few and with many."""
    # Without one: a corner that is on no list, as its crashes could well be chance.
    corners = CORNERS[:listed] or [(*CORNERS[1][:4], 0.2)]
    folder = _city(tmp_path, corners)
    page = (folder / "index.html").read_text()
    part = _section(folder)
    rows = [r for r in re.findall(r"<tr>(.*?)</tr>", part, re.S) if 'data-label="Rank"' in r]
    stand_out = [r for r in rows if "where similar corners average" in r]
    # The risky rows below them say why in the same form, from the model's own note.
    risky = [r for r in rows if r not in stand_out]
    assert all('<b class="why-label">Why here:</b>' in r for r in rows)
    assert len(stand_out) == listed
    assert part.count("where similar corners average") == listed
    for row in stand_out:
        assert re.search(r"Why here:</b> \d+ bike crash", row)
    # The caution for 2 crashes is said once, and nothing is suggested from them.
    assert part.count("too few to be sure") == (1 if listed else 0)
    few = [r for r in stand_out if "Why here:</b> 2 bike crashes" in r]
    assert not any("Worth looking at" in r or "too few" in r for r in few)
    # The sentence for corners with no suggestion is there exactly when one has none.
    bare = any("Worth looking at:" not in r for r in stand_out + risky)
    assert page.count(why_here.UNSUGGESTED) == bare
    # No heading without its table, no empty cell.
    assert not re.search(r"<td[^>]*>\s*</td>|<p[^>]*>\s*</p>|<tbody>\s*</tbody>", part)
    read = _Page(page)
    for link in read.links:
        if re.match(r"https?:|mailto:", link):
            continue
        path, _, anchor = link.partition("#")
        to = folder / path.split("?")[0]
        to = to / "index.html" if to.is_dir() else to
        assert to.exists(), link
        if anchor and to.suffix == ".html" and "map" not in to.name:
            assert anchor in _Page(to.read_text()).ids, link


def test_students_are_those_going_to_school_in_one_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    import types
    from typing import cast

    from bike_safety_ca.actions import facts

    school, station = ("study", "elm-school"), ("other", "station")
    use = facts.RouteUse(
        destinations={school: {"walk": 300.0, "bike": 61.4}, station: {"bike": 900.0}},
        schools={school},
    )
    monkeypatch.setattr(site, "route_studies", lambda city: [])
    monkeypatch.setattr(facts, "route_use", lambda studies, points: [use for _ in points])
    points = [(37.0, -122.0)]
    city = cast(site.City, types.SimpleNamespace(routes=("study",)))
    assert site._schooled(city, points) == {
        points[0]: {
            True: "An estimated 300 students a school day would walk through on the way to school.",
            False: "An estimated 61 students a school day would bike through on the way to school.",
        }
    }
    plain = cast(site.City, types.SimpleNamespace(routes=()))
    assert site._schooled(plain, points) == {}


def test_a_map_from_another_ranking_gives_a_corner_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """RC-003: a corner is found on the map by its number and its streets together, and an
    entry not of the expected form is passed over."""
    from typing import cast

    elm = {"c": 1, "si": 3, "n": "Elm Street / Main Street"}
    key = (1, "Elm Street / Main Street")
    for entry, spot in (
        (elm, 3),
        (elm | {"c": 2}, None),
        (elm | {"n": "Oak Avenue / Main Street"}, None),
        (elm | {"si": None}, None),
        (elm | {"si": "3"}, None),
        (elm | {"c": True}, None),
        (elm | {"n": None}, None),
        ({}, None),
    ):
        monkeypatch.setattr(site, "_map_unusual", lambda city, entry=entry: [entry])
        assert site.map_spots(cast(site.City, None)).get(key) == spot
