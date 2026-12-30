"""The dated changes on record on the streets a report names (made-up streets)."""

from __future__ import annotations

from typing import Any

import pytest

from bike_safety_ca.actions import changes_on as C
from bike_safety_ca.site import city_report


def _item(streets: list[str], label: str, month: str = "2024-05", **more: Any) -> dict[str, Any]:
    at = more.pop("at", [37.0, -122.0])
    change = {"month": month, "cutoff": "confirmed", "label": label, "source": "https://x.org/a"}
    return {"city": "town", "streets": streets, "at": at, "changes": [change | more]}


def _on(street: str, *items: dict[str, Any]) -> list[str]:
    return [c["label"] for c in C.on(street, C.pieces(items))]


ELM = "Elm Street (1st Avenue to Oak Road): bike lanes with plastic posts"


def test_a_change_on_part_of_a_street_says_which_part_with_its_date_and_source() -> None:
    held: dict[str, Any] = {"streets_to_study": [{"name": "Elm Street"}, {"name": "Oak Road"}]}
    C.attach(held, [_item(["Elm St", "Oak Road"], ELM + ".")])
    elm, oak = held["streets_to_study"]
    assert elm["changes"] == [{"month": "2024-05", "label": ELM, "source": "https://x.org/a"}]
    # Oak Road is only where the change ends.
    assert "changes" not in oak and city_report._street_changes(oak) == ""
    said = city_report._street_changes(elm)
    assert "<strong>Street change on record.</strong> Elm Street (1st Avenue to Oak Road)" in said
    assert 'posts, May 2024 <a href="https://x.org/a">Source</a>.</p>' in said


def test_paint_only_is_said_and_a_planned_change_is_not_told() -> None:
    held: dict[str, Any] = {"streets_to_study": [{"name": "Elm Street"}]}
    C.attach(held, [_item(["Elm Street"], ELM, note_only="paint_only")])
    assert "May 2024 (paint only)" in city_report._street_changes(held["streets_to_study"][0])
    assert _on("Elm Street", _item(["Elm Street"], ELM, cutoff="planned")) == []
    # Where a project ends is of one intersection, not of the street.
    assert "note_only" not in C.pieces([_item(["Elm Street"], ELM, note_only="ends_here")])[0]


@pytest.mark.parametrize(
    ("street", "streets", "label", "told"),
    [
        # A street is changed where the label is about it, not where it names an end.
        ("Oak Road", ["Elm Street", "Oak Road"], "Elm Street pilot, Oak Road to Bay Road", False),
        ("Elm Street", ["Elm Street"], "Elm Street pilot, Oak Road to Bay Road: narrower", True),
        ("Bay Road", ["Bay Road"], "The state repaved Elm Street from Oak Road to Bay Road", False),
        # Both streets of an intersection the label is "at".
        ("Oak Road", ["Elm Street", "Oak Road"], "Elm Street at Oak Road: an all-way stop", True),
        # One street's name inside another's.
        ("Broadway", ["Broadway", "Elm Street"], "Broadway Terrace (Elm to Oak): lanes", False),
        ("Park Avenue", ["Park Avenue"], "Grand Park Avenue (1st to Park Avenue): lanes", False),
        ("Park Avenue", ["Park Avenue"], "The city repaved Park Avenue", True),
        # Several streets listed between slashes, each with its own extent.
        ("Oak Road", ["Oak Road"], "Elm Street (1st to 2nd) / Oak Road (1st / 2nd): x", True),
        ("Bay Road", ["Bay Road"], "Elm Street / Oak Road (Elm Street to Bay Road): x", False),
        ("Bay Road", ["Bay Road"], "Elm Street/Oak Blvd/Bay Road (1st to 2nd).", True),
        ("Bay Road", ["Bay Road"], "Elm Street pilot, Oak Road/Bay Road to 1st Street", False),
        ("Bay Road", ["Bay Road"], "The state repaved Elm Street from Oak Road/Bay Road", False),
        # A middle initial the list leaves out.
        ("Ann B Lee Drive", ["Ann B Lee Drive"], "Ann Lee Drive (1st to 2nd): lanes", True),
        # The city's name has a compass point and the list's does not.
        ("South Elm Street", ["South Elm Street"], "Elm Street (1st to 2nd): lanes", True),
        ("West Elm Street", ["Elm Street"], "Elm Street (1st to 2nd): lanes", False),
        ("West Elm Street", ["West Elm Street", "Elm Street"], "Elm Street (1st to 2nd): x", False),
        ("Elm Street", ["West Elm Street"], "Elm Street (1st to 2nd): lanes", True),
    ],
)
def test_which_street_a_label_is_about(
    street: str, streets: list[str], label: str, told: bool
) -> None:
    assert bool(_on(street, _item(streets, label))) is told


def test_each_change_is_given_once_newest_first() -> None:
    both = f"{ELM} + Oak Road (Elm Street to Bay Road): repaved"
    items = [
        _item(["Elm Street", "Oak Road"], both),
        _item(["Elm Street", "2nd Avenue"], ELM),
        _item(["Elm Street", "Pine Way"], "Elm Street (Pine to Fir): a pilot", "2025-01"),
        _item(["Elm Street", "Fir Way"], "Elm Street (Pine to Fir): a pilot", "2025-01"),
        # The same stretch in the same month, noted at one intersection in other words.
        _item(["Elm Street", "Fir Way"], "Elm Street (Pine to Fir) it ends here", "2025-01"),
    ]
    assert _on("Elm Street", *items) == ["Elm Street (Pine to Fir): a pilot", ELM]
    assert _on("Oak Road", *items) == ["Oak Road (Elm Street to Bay Road): repaved"]


def test_a_label_with_no_street_or_no_words_for_the_change() -> None:
    signal = _item(["Elm Street", "Oak Road"], "The county put in longer signal arms")
    assert _on("Oak Road", signal) == [
        "At Elm Street and Oak Road: The county put in longer signal arms"
    ]
    bare = _item(["Elm Street"], "Elm Street (1st to 3rd).", kind="protected_bike_lane")
    assert _on("Elm Street", bare) == ["Elm Street (1st to 3rd): protected bike lanes"]
    other = _item(["Elm Street"], "Elm Street (1st to 3rd).", kind="other")
    assert _on("Elm Street", other) == ["Elm Street (1st to 3rd): a street change"]


def test_a_route_finding_tells_only_a_change_beside_it() -> None:
    near = {"where": "South Elm Street: 1st Avenue to 2nd Avenue", "lat": 37.001, "lon": -122.0}
    far = near | {"lat": 37.01}
    # The list says South Elm Street, and the study Elm Street, of one place.
    cross = {"where": "Elm Street and Oak Road", "lat": 37.0, "lon": -122.0}
    end = {"where": "Bay Road: Oak Road to Elm Street", "lat": 37.0, "lon": -122.0}
    barrier = {"label": "South Elm Street (3 sections) (0.4 mi)", "lat": 37.0, "lon": -122.0}
    held = {"route_findings": {"places": [near, far, cross, end], "barriers": [barrier]}}
    C.attach(held, [_item(["South Elm Street", "Oak Road"], "Elm Street (1st to Oak): lanes")])
    assert ["changes" in x for x in (near, far, cross, end, barrier)] == [
        True,
        False,
        True,
        False,
        True,
    ]


def test_a_long_history_folds_after_the_newest() -> None:
    changes = [{"month": f"20{y}-01", "label": f"Work {y}"} for y in (25, 24, 23, 22, 21)]
    said = city_report._street_changes({"changes": changes})
    assert "Street changes on record." in said and "2 earlier changes on record" in said
    assert said.index("Work 23") < said.index("<details") < said.index("Work 22")


@pytest.mark.parametrize(
    ("where", "streets"),
    [
        ("Burke Road: Main Street to Oak Road (and 1 more stretch nearby)", ["Burke Road"]),
        ("Crossing of Bay Road near Elm Avenue", ["Bay Road"]),
        ("Elm Drive, South Oak Road and Bay Street", ["Elm Drive", "South Oak Road", "Bay Street"]),
    ],
)
def test_the_streets_a_place_is_on(where: str, streets: list[str]) -> None:
    assert C.streets_of(where) == streets


def test_a_crossing_found_for_both_modes_keeps_the_changes_beside_either() -> None:
    walk: dict[str, Any] = {
        "study": "S",
        "kind": "crossing",
        "mode": "walk",
        "run": "w",
        "tag": "C1",
    }
    walk |= {"where": "Elm Street and Oak Road", "why": "", "lat": 37.0002, "lon": -122.0}
    bike = walk | {"mode": "bike", "run": "b", "lat": 37.0}
    old, new = ({"month": f"20{y}-01", "label": f"Work {y}"} for y in (20, 24))
    for first, second in ((bike, walk), (walk, bike)):
        both = [first | {"changes": [old]}, second | {"changes": [new, old]}]
        (merged,) = city_report._merged(both)
        assert merged["changes"] == [new, old]
        (merged,) = city_report._merged([dict(first), second | {"changes": [new]}])
        assert merged["changes"] == [new]
