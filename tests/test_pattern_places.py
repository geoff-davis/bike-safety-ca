"""The streets and intersections named under a line of "What could help" (made-up data)."""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from bike_safety_ca.report import keys
from bike_safety_ca.site import build, corner_pages, pattern_places, patterns, what_helps
from bike_safety_ca.site.city_streets import Site
from bike_safety_ca.site.pattern_places import Place


def _crash(way: str = "left turn", sv: str = "4", y: int = 2020, **but: Any) -> dict[str, Any]:
    car = {"k": "car or truck", "f": True, "m": keys.MOVEMENT[way]}
    return {"la": True, "sv": sv, "y": y, "p": [car, {"k": "bicycle"}], "lt": "A"} | but


def test_the_crashes_are_those_the_lines_own_figure_counts() -> None:
    crashes = [
        _crash(), _crash("right turn"), _crash(y=2014), _crash(eg=True), _crash(la=False),
        _crash("straight"), _crash("straight", sv="2"), _crash(lt="C", sv="1"),
    ]  # fmt: skip
    years = (2015, 2026)

    def of(key: patterns.Key) -> frozenset[int]:
        return pattern_places.matching(crashes, years, key, False)

    assert of("left") == {0, 7} and of("turn") == {0, 1, 7}
    # Going straight and the dark are said of the worst crashes alone.
    assert of("straight") == {6} and of("dark") == {7}
    here = patterns.city([c for c in crashes if c["y"] >= 2015], False)
    for key in ("left", "right", "turn", "straight", "dark"):
        assert len(of(key)) == here.of(key).has[key]


def _place(name: str, *crashes: int, **but: str) -> Place:
    return Place(name, frozenset(crashes), **but)


@pytest.mark.parametrize(
    ("counts", "named"),
    [
        ((9, 7, 6, 5), ["A", "B", "C"]),
        ((9, 7, 5, 5), ["A", "B"]),  # two tie for the last spot
        ((5, 5, 5, 5), []),
        ((5, 5, 5), ["A", "B", "C"]),
        ((9, 4, 4), ["A"]),  # too few
        ((2,), []),
    ],
)
def test_the_places_with_the_most_are_named(counts: tuple[int, ...], named: list[str]) -> None:
    places = [_place("ABCD"[i], *range(n)) for i, n in enumerate(counts)]
    of = frozenset(range(20))
    assert [p.name for p, _ in pattern_places.most(places, of, 5)] == named


def test_streets_are_named_before_intersections_and_a_change_is_dated() -> None:
    of = frozenset(range(10))
    streets = [
        _place("Main Street", *range(6), href="crash-map.html?find=Main&x=1"),
        _place("Oak Avenue", *range(5), change="with a street change on record in May 2021"),
    ]
    corner = _place("1st Street / Main Street", 1, 2, 3)
    assert pattern_places.said(streets, [corner], of) == (
        '<span class="sub where">These include 6 on'
        ' <a href="crash-map.html?find=Main&amp;x=1">Main Street</a>; and 5 on Oak Avenue'
        " (with a street change on record in May 2021).</span>"
    )
    assert pattern_places.said([], [corner], of) == (
        '<span class="sub where">These include 3 at 1st Street / Main Street.</span>'
    )
    # One or two crashes never name a place.
    assert pattern_places.said([], [_place("X / Y", 1, 2)], of) == ""


def test_only_the_citys_page_names_places() -> None:
    """A line's places go on the page; the reports' lines, from the same code, have none."""
    line = what_helps.Line(
        "Light the crosswalks",
        patterns.Found("dark", 6, 10, 0.6, None, 1.0),
        None, 6, False, 10,
    )  # fmt: skip
    held = [(True, [line])]
    asked: list[tuple[patterns.Key, bool]] = []

    def where(key: patterns.Key, walking: bool) -> str:
        asked.append((key, walking))
        return "<i>HERE</i>"

    page = what_helps._parts(held, (), where=where)
    assert asked == [("dark", True)] and "<i>HERE</i></li>" in page
    assert what_helps._parts(held, ()) == page.replace("<i>HERE</i>", "")


def test_a_street_says_when_it_was_last_changed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def change(label: str, month: str, cutoff: str = "confirmed") -> dict[str, str]:
        return {"label": label, "month": month, "cutoff": cutoff}

    items = [
        {
            "city": "sample",
            "streets": ["1st Street", "Main Street"],
            "changes": [
                change("Main Street (1st to 3rd): bike lanes", "2019-04"),
                change("Main Street (1st to 2nd): crosswalks", "2021-05"),
                change("Main Street: signals", "2024-01", "possible"),
            ],
        }
    ]
    monkeypatch.setattr(build.change_files, "of", lambda name, folder: [])
    monkeypatch.setattr(build.change_files, "items", lambda lists: items)
    site, city = SimpleNamespace(repo=tmp_path), SimpleNamespace(id="sample", name="Sample")
    said = build._street_dates(cast(Any, site), cast(Any, city))
    assert said("Main Street") == "part of it changed by May 2021"
    assert said("Oak Avenue") == ""


def test_an_intersection_has_its_own_maps_change_note(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def write(name: str, who: str, **notes: str) -> None:
        dark = [_crash(sv="1", lt="C", si=si) for si in (0, 1) for _ in range(3)]
        for crash in dark:
            crash["p"][1]["k"] = who
        spots = {"a": 37.0, "b": 37.1}
        changed = [{"lat": spots[k], "lon": -122.0, "n": k, "t": t} for k, t in notes.items()]
        (tmp_path / name).write_text(
            f"<script>const DATA={json.dumps(dark)};const CHANGED={json.dumps(changed)};</script>"
        )

    write("crash-map.html", "bicycle", a="Changed: bike lane.")
    write(build.WALKING_MAP, "pedestrian", a="Changed: crosswalk.", b="Changed: signal.")
    monkeypatch.setattr(build, "found", lambda city, name: tmp_path / name)
    sites = {0: Site("A / B", 37.0, -122.0), 1: Site("C / D", 37.1, -122.0)}
    monkeypatch.setattr(build, "_sites", lambda city: sites)
    monkeypatch.setattr(build, "ranked_years", lambda city: (2015, 2026))
    monkeypatch.setattr(build, "on_foot", lambda city: None)
    monkeypatch.setattr(build, "_street_dates", lambda site, city: lambda street: "")
    monkeypatch.setattr(corner_pages, "by_place", lambda *held: {})
    where = build._where(cast(Any, None), cast(Any, None))
    biking, walking = where("dark", False), where("dark", True)
    assert "bike lane" in biking and "crosswalk" not in biking and "signal" not in biking
    assert "crosswalk" in walking and "signal" in walking and "bike lane" not in walking


def test_a_street_opens_the_maps_streets_view_with_no_filter(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    dark = [_crash(sv="1", lt="C", si=0) for _ in range(5)]
    page = tmp_path / "crash-map.html"
    study = [{"name": "Main Street", "c": list(range(5))}]
    page.write_text(
        f"<script>const DATA={json.dumps(dark)};const STUDY={json.dumps(study)};</script>"
    )
    monkeypatch.setattr(
        build, "found", lambda city, name: page if name == "crash-map.html" else None
    )
    monkeypatch.setattr(build, "_sites", lambda city: {})
    monkeypatch.setattr(build, "ranked_years", lambda city: (2015, 2026))
    monkeypatch.setattr(build, "on_foot", lambda city: None)
    monkeypatch.setattr(build, "_street_dates", lambda site, city: lambda street: "")
    monkeypatch.setattr(corner_pages, "by_place", lambda *held: {})
    line = build._where(cast(Any, None), cast(Any, None))("dark", False)
    assert 'href="crash-map.html?view=streets&amp;find=Main%20Street"' in line
    assert "dk=" not in line and "mv=" not in line
