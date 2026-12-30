"""The streets a city page lists for each way of getting about (made-up data)."""

import json
from typing import Any

import pytest

from bike_safety_ca.report import keys
from bike_safety_ca.site import city_streets
from bike_safety_ca.site.city_streets import Site

WAYS = {
    "left": keys.MOVEMENT["left turn"],
    "right": keys.MOVEMENT["right turn"],
    "straight": keys.MOVEMENT["straight"],
    "backing": keys.MOVEMENT["backing"],
}
SITES = {
    1: Site("1st Street / Main Street", 37.0, -122.00),
    2: Site("2nd Street / Main Street", 37.0, -122.01),
    3: Site("3rd Street / West Main Street", 37.0, -122.02),
}


def _crash(si: int | None, way: str, walking: bool = False) -> dict[str, Any]:
    who = "pedestrian" if walking else "bicycle"
    party = {"k": "car or truck", "f": True, "m": WAYS[way]}
    kind = {
        "left": "turning left",
        "right": "turning right",
        "straight": "going straight",
        "backing": "backing up",
    }[way]
    return {
        "si": si,
        "la": True,
        "p": [party, {"k": who}],
        "coll": f"driver {kind}; pedestrian in a crosswalk",
    }


def _page(crashes: list[dict[str, Any]], past: int | None = None) -> str:
    street = {"n": 1, "name": "Main Street", "mi": 1.4, "past": past or len(crashes)}
    street["c"] = list(range(len(crashes)))
    return f"const DATA={json.dumps(crashes)};const STUDY={json.dumps([street])};"


def test_a_street_says_where_its_crashes_are_and_what_is_common() -> None:
    crashes = [_crash(si, "right") for si in (2, 1, 3, 3)] + [_crash(None, "left")] * 2
    (street,) = city_streets.read(_page(crashes), False, SITES)
    assert street.said(False) == "6 bike crashes, 2 of them between intersections"
    # West to east, by the farthest two, and the street itself is not its own cross street.
    assert street.ends == ("3rd Street", "1st Street")
    assert street.detail() == (
        '<span class="sub">1.4 miles in the city, with crashes from 3rd Street to 1st Street.'
        " Most common: a driver turning right, in 4 of the 6 crashes with one driver where"
        " the report says how the driver was moving.</span>"
    )


def test_a_street_with_no_clear_kind_or_ends_does_not_say_them() -> None:
    crashes = [_crash(1, "right")] * 3 + [_crash(1, "straight")] * 3
    (street,) = city_streets.read(_page(crashes), False, SITES)
    assert street.kind == "" and street.ends is None and street.between == 0
    assert street.said(False) == "6 bike crashes"
    assert street.detail() == '<span class="sub">1.4 miles in the city.</span>'


@pytest.mark.parametrize("walking", [False, True])
@pytest.mark.parametrize(
    ("left", "right", "straight", "said"),
    [
        (4, 6, 0, "a driver turning right"),
        (6, 4, 0, "a driver turning left"),
        (5, 5, 0, "a driver turning left or right"),
        (3, 3, 4, "a driver turning left or right"),
        (4, 2, 4, "a driver turning left or right"),
        (4, 3, 3, "a driver turning left"),
        (1, 2, 6, "a driver going straight"),
        (3, 2, 5, ""),
        (1, 1, 0, ""),
    ],
)
def test_the_most_common_way_is_named_only_where_it_is(
    walking: bool, left: int, right: int, straight: int, said: str
) -> None:
    crashes = [
        _crash(1, way, walking)
        for way, n in (("left", left), ("right", right), ("straight", straight))
        for _ in range(n)
    ]
    (street,) = city_streets.read(_page(crashes), walking, SITES)
    assert street.kind == said
    assert street.known == (len(crashes) if said else 0)


@pytest.mark.parametrize("walking", [False, True])
@pytest.mark.parametrize(
    ("left", "right", "straight", "backing", "said"),
    [
        (4, 0, 0, 6, ""),
        (4, 0, 0, 4, ""),
        (6, 0, 0, 4, "a driver turning left"),
        (4, 2, 0, 4, "a driver turning left or right"),
        (0, 0, 4, 5, ""),
        (0, 0, 5, 4, "a driver going straight"),
    ],
)
def test_other_movements_can_be_the_most_common(
    walking: bool, left: int, right: int, straight: int, backing: int, said: str
) -> None:
    ways = {"left": left, "right": right, "straight": straight, "backing": backing}
    crashes = [_crash(1, way, walking) for way, n in ways.items() for _ in range(n)]
    (street,) = city_streets.read(_page(crashes), walking, SITES)
    assert street.kind == said


def test_a_map_whose_streets_do_not_say_their_crashes_gives_none() -> None:
    assert city_streets.read(_page([{"si": 1}], past=3), False, SITES) == []
    assert city_streets.read("", False, SITES) == []
