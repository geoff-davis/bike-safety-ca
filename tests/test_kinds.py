"""Corners where one kind of crash stands out, as the crash map marks them (made-up crashes)."""

from __future__ import annotations

import pandas as pd

from bike_safety_ca.report import kinds, movement

# A right hook (a car turning right across a cyclist going straight), and a fall.
HOOK = "cyclist going straight; car or truck right turn, from the cyclist's left"
FALL = "cyclist going straight" + movement.NO_OTHER


def _crash(site: int, pk: str, year: int = 2020) -> dict[str, object]:
    return {"si": site, "pk": pk, "y": year}


# Corner 1: five falls of six. Corners 2 to 21: a mix with few falls.
ROWS = [_crash(1, FALL) for _ in range(5)] + [_crash(1, HOOK)]
for site in range(2, 22):
    ROWS += [_crash(site, HOOK), _crash(site, HOOK), _crash(site, HOOK)]
ROWS += [_crash(2, FALL), _crash(1, FALL, year=2010), _crash(99, FALL)]
SITES = [{"i": i, "lat": 34.0 + i / 1000, "lon": -118.0} for i in range(1, 22)]
TABLE = pd.DataFrame(
    {
        "intersection": list(range(1, 22)),
        "latitude": [34.0 + i / 1000 for i in range(1, 22)],
        "longitude": [-118.0] * 21,
        "streets": [f"A Street / {i} Avenue" for i in range(1, 22)],
        "rank": list(range(1, 22)),
    }
)


def test_the_map_marks_the_corner_where_one_kind_stands_out() -> None:
    [found] = kinds.for_map(ROWS, SITES, TABLE, (2015, 2024))
    assert {k: found[k] for k in ("c", "si", "x", "of")} == {"c": 1, "si": 1, "x": 5, "of": 6}
    assert found["k"] == movement.conflict(FALL) and found["n"].startswith("A Street")
    # The others' share: the one fall in their 61 crashes.
    assert found["sh"] == round(1 / 61, 3)
    # Shown as the report shows it: rounded once from the share itself, not from the
    # three-place share (1/68 is 1%, where 0.015 would give 2%: KM-04); with the years.
    assert found["pc"] == round(100 / 61) and found["y"] == "2015–2024"
    # The crashes counted, by their place in the map's rows: the 2010 fall is outside
    # the years, and the fall at corner 2 is another corner's.
    assert found["ix"] == [0, 1, 2, 3, 4]


def test_a_corner_whose_map_intersection_is_elsewhere_is_not_counted() -> None:
    # The map's intersection 1 is 200 m from the ranked corner: another build's numbering.
    moved = [s | {"lat": s["lat"] + 0.002} if s["i"] == 1 else s for s in SITES]
    assert kinds.for_map(ROWS, moved, TABLE, (2015, 2024)) == []


def test_the_tallies_keep_a_corner_whose_crashes_have_no_kind() -> None:
    found = kinds.tallies([_crash(5, ""), _crash(5, HOOK), _crash(6, HOOK)], [5], None)
    assert found == {5: [movement.conflict(HOOK)]}
    assert kinds.tallies([_crash(5, "")], [5], None) == {5: []}


def test_a_ranking_with_no_placed_corners_marks_nothing() -> None:
    assert kinds.for_map(ROWS, SITES, pd.DataFrame(), None) == []
    assert kinds.for_map(ROWS, SITES, TABLE.drop(columns="latitude"), None) == []
