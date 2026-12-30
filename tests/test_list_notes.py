"""The next steps over a city page's lists and under a route study's places (made-up data)."""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from bike_safety_ca.site import build, list_notes
from bike_safety_ca.site.city_streets import Site
from bike_safety_ca.site.list_notes import Row


def _rows(*changed: bool) -> list[Row]:
    return [Row(i, f"{i}th Street / Main Street", c) for i, c in enumerate(changed, start=1)]


@pytest.mark.parametrize(
    ("changed", "said"),
    [
        ((), ""),
        ((False, True), ""),
        (
            (True, False, True),
            "The first on this list already has a street change on record. The first without"
            " one is number 2, 2th Street / Main Street.",
        ),
        (
            (True, True, False),
            "The first 2 on this list already have a street change on record. The first"
            " without one is number 3, 3th Street / Main Street.",
        ),
        ((True, True), "Every intersection shown here has a street change on record."),
    ],
)
def test_the_first_not_yet_changed_is_named(changed: tuple[bool, ...], said: str) -> None:
    assert list_notes.first_unchanged(_rows(*changed)) == said


def test_who_decides_is_said_for_the_rows_the_city_does_not_run() -> None:
    owners = ["", "On a state highway", "On a county expressway"]
    owners += ["On a state highway and a county expressway"]
    rows = [Row(i, "A / B", False, o) for i, o in enumerate(owners, start=1)]
    assert list_notes.who_decides(rows) == (
        "Numbers 2 and 4 are on a state highway, where Caltrans decides on changes."
        " Numbers 3 and 4 are on a county expressway, where Santa Clara County decides."
    )
    assert list_notes.who_decides(rows[:2]) == (
        "Number 2 is on a state highway, where Caltrans decides on changes."
    )
    assert list_notes.who_decides(rows[:1]) == ""


PLACE = {"mode": "walk", "tag": "C1", "where": "1st Street and Main Street", "at": [37.0, -122.0]}


def _change(**but: Any) -> dict[str, Any]:
    held = {"mode": "walk", "change": "signal", "where": PLACE["where"], "people_helped": 176}
    return held | but


def _found(changes: list[dict[str, Any]], students: bool = True, places: int = 1) -> str:
    study = {"priority": [PLACE] * places, "changes": changes}
    return list_notes.found_to_help(PLACE, study, students)


def test_a_change_the_study_tried_at_the_very_place_is_said() -> None:
    said = (
        "A signal or crossing beacon here would help about 180 students, by the study's estimate."
    )
    assert _found([_change()]) == said
    # Another kind of study's figures are not of people one could count.
    assert _found([_change()], students=False) == (
        "A signal or crossing beacon here would help, by the study's estimate."
    )


@pytest.mark.parametrize(
    "change",
    [{"mode": "bike"}, {"where": "2nd Street and Main Street"}, {"people_helped": 0},
     {"people_helped": None}, {"change": "tunnel"}],
)  # fmt: skip
def test_a_change_that_is_not_surely_of_the_place_is_not_said(change: dict[str, Any]) -> None:
    assert _found([_change(**change)]) == ""


def test_a_name_that_could_be_two_places_says_nothing() -> None:
    assert _found([_change()], places=2) == ""
    assert _found([_change(), _change(people_helped=90)]) == ""
    assert _found([_change(), _change(change="crosswalk")]) == ""


SITES = {
    7: Site("1st Street / West Main Street", 37.0, -122.0),
    8: Site("2nd Street / Main Street", 37.001, -122.0),
}


@pytest.mark.parametrize(
    ("place", "site"),
    [
        ({}, 7),
        ({"tag": "S1"}, None),  # a stretch of street
        ({"where": "1st Street and Oak Street"}, None),
        ({"where": "Main Street"}, None),
        ({"where": "1st Street and West Main Street"}, 7),
        ({"where": "1st Street and East Main Street"}, None),
        ({"where": "Crossing of Main Street near 1st Street"}, None),
        ({"at": [37.0005, -122.0]}, None),  # more than 40 m from either
        ({"at": None}, None),
    ],
)
def test_a_crossing_is_an_intersection_only_where_that_is_certain(
    place: dict[str, Any], site: int | None
) -> None:
    assert list_notes.site_of(PLACE | place, SITES) == site
    assert list_notes.site_of(PLACE | place, {}) is None


def test_the_crashes_at_a_priority() -> None:
    assert list_notes.crashes_here(1, (2015, 2026), True) == (
        "1 pedestrian crash on record here in 2015–2026."
    )
    assert list_notes.crashes_here(3, (2015, 2026), False) == (
        "3 bike crashes on record here in 2015–2026."
    )
    assert list_notes.crashes_here(0, (2015, 2026), False) == ""
    assert list_notes.crashes_here(3, None, False) == ""


def test_a_list_sends_readers_to_the_steps_for_police_reports() -> None:
    config = Path("site/cities.yaml")
    held = SimpleNamespace(guide=config.with_name("how-to.md"))
    link = f'<a href="../how-to/street-data.html#{build.ASK_FOR_REPORTS}">police reports</a>'
    assert link in build._unsuggested(cast(Any, held))
    source = build.street_data(cast(Any, held))
    assert source is not None
    assert f'id="{build.ASK_FOR_REPORTS}"' in build._render(source.read_text())
    assert "<a" not in build._unsuggested(cast(Any, SimpleNamespace(guide=None)))


def test_a_priority_says_what_would_help_and_its_crashes() -> None:
    place = PLACE | {"why": "busy", "people": 195}
    study = {"destinations": [{"kind": "school"}], "priority": [place], "changes": [_change()]}
    ((_, items, n),) = build._priorities([place], study, lambda p: "3 crashes here.")
    assert n == 1 and "A signal or crossing beacon here would help" in items
    assert items.index("would help") < items.index("3 crashes here.")


def test_the_crashes_at_a_priority_come_from_its_own_map(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    held = [{"si": 0, "y": 2020}, {"si": 0, "y": 2014}, {"si": 1, "y": 2020}]
    (tmp_path / build.WALKING_MAP).write_text(f"<script>const DATA={json.dumps(held)};</script>")
    monkeypatch.setattr(build, "_sites", lambda city: {0: SITES[7], 1: SITES[8]})
    monkeypatch.setattr(build, "ranked_years", lambda city: (2015, 2026))
    monkeypatch.setattr(
        build, "found", lambda city, name: p if (p := tmp_path / name).exists() else None
    )
    said = build._priority_crashes(cast(Any, None))
    # The first intersection's number is 0.
    assert said(PLACE) == "1 pedestrian crash on record here in 2015–2026."
    assert said(PLACE | {"mode": "bike"}) == "" and said(PLACE | {"tag": "S1"}) == ""
