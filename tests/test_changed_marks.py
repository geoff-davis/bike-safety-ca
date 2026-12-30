"""Changed corners on the crash map (``report.changed``), with made-up corners."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pandas as pd

from bike_safety_ca.report import changed, corner_states, ranking


def _row(at: list[float], state: str, reason: str, **over: Any) -> dict[str, Any]:
    row = {
        "name": "Elm Street at Oak Avenue",
        "month": "2022-05",
        "changes": [{"month": "2022-05", "label": "Protected bike lane on Elm Street"}],
        "rate": {"before": {"per_year": 1.5}, "since": {"per_year": 0.2}},
        "state": state,
        "reason": reason,
        "word": "fewer",
        "since": 1,
        "flagged_since": [],
        "at": at,
    }
    return row | over


# Made-up corners: (streets, latitude, stands out). A / B, C / D and E / F stand out,
# in that order of extra crashes; G / H and I / J are on the risky list only.
PLACES = [
    ("A / B", 37.0, True),
    ("C / D", 37.01, True),
    ("E / F", 37.02, True),
    ("G / H", 37.1, False),
    ("I / J", 37.2, False),
]


def _ranking(path: Path, places: list[tuple[str, float, bool]] = PLACES) -> Path:
    n = len(places)
    pd.DataFrame(
        {
            "rank": range(1, n + 1),
            "intersection": range(101, 101 + n),
            "streets": [p[0] for p in places],
            "latitude": [p[1] for p in places],
            "longitude": -122.0,
            "in_city": True,
            "major": "Arterial",
            "minor": "Local",
            "observed_bike_crashes": 5,
            "car_crashes": 5,
            "expected_bike_crashes": [3.0 - i / 10 for i in range(n)],
            "background_bike_crashes": 0.2,
            "chance_above_background": [0.99 if p[2] else 0.1 for p in places],
            "street_keys": [p[0].lower() for p in places],
        }
    ).to_csv(path, index=False)
    return path


def _lists(
    tmp_path: Path, rows: list[dict[str, Any]], ranked: bool = True
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    """The crash map's stand-out list and marks, from the corner states decided from
    the made-up ranking and the changed corners ``rows``."""
    path = _ranking(tmp_path / "intersection_ranking.csv")
    states = corner_states.States(corner_states.decide(path, changes=rows))
    standouts = ranking.standouts(path, None, states)
    markers = ranking.markers(ranking.top(path, 20, states)) if ranked else []
    return corner_states.map_lists(states, standouts, markers)


def test_watched_corners_leave_the_list_and_the_rest_move_up(tmp_path: Path) -> None:
    rows = [
        _row([37.0001, -122.0], "watching", "fewer"),  # about 11 m from A / B
        _row([37.02, -122.0], "noted", "no_lower", word="no clear change", since=5),
        _row([37.5, -122.0], "watching", "too_soon"),  # at no stand-out corner
    ]
    kept, marks = _lists(tmp_path, rows, ranked=False)
    assert kept is not None
    assert [(c["c"], c["n"]) for c in kept["c"]] == [(1, "C / D"), (2, "E / F")]
    assert [(m["n"], m["s"], m["m"]) for m in marks] == [
        ("A / B", "watching", "2022-05"),
        ("E / F", "noted", "2022-05"),
    ]
    assert marks[0]["t"] == (
        "Changed, still watching: Protected bike lane on Elm Street, May 2022."
    )
    # Nothing on which list it is off: it keeps its risky rank (2026-12-19).
    assert "ranked list" not in marks[0]["t"]
    assert marks[1]["t"] == "Changed: Protected bike lane on Elm Street, May 2022."


def test_a_watched_or_cleared_corner_on_the_risky_list_gets_its_change_line(
    tmp_path: Path,
) -> None:
    # The risky list is the model's: a change takes no corner off it, so its pop-up says
    # only what was changed and when ("risky"), even where the city has no stand-out list.
    rows = [
        _row([37.0, -122.0], "cleared", "not_since"),
        _row([37.1, -122.0], "watching", "watch_years"),
        _row([37.2, -122.0], "noted", "paint_only"),  # keeps its place: no line
    ]
    kept, marks = _lists(tmp_path, rows)
    assert kept is not None and [c["n"] for c in kept["c"]] == ["C / D", "E / F"]
    risky = [(m["n"], m["t"]) for m in marks if m["s"] == "risky"]
    said = "Changed: Protected bike lane on Elm Street, May 2022."
    assert risky == [("A / B", said), ("G / H", said)]
    assert [m["n"] for m in marks if m["s"] != "risky"] == []  # A / B is cleared: no ring
    path = tmp_path / "intersection_ranking.csv"
    states = corner_states.States(corner_states.decide(path, changes=rows))
    markers = ranking.markers(ranking.top(path, 20, states))
    assert corner_states.map_lists(states, None, markers) == (None, marks)
    plain = corner_states.States(corner_states.decide(path))
    assert corner_states.map_lists(plain, None, markers) == (None, [])
    # The risky list keeps every corner, in its order, whatever was changed.
    assert [m["n"] for m in markers] == [p[0] for p in PLACES]


def test_notes_say_what_was_changed_and_when_and_nothing_of_crashes() -> None:
    # Geoff, 2026-12-18: no counts, rates, shares, history or word on how it has gone.
    share = {"before": {"share": 20.0, "per_year": 3.0}, "since": {"share": 8.0, "per_year": 1.5}}
    earlier = [{"month": "2019-03", "before": {"per_year": 2.0}, "since": {"per_year": 1.0}}]
    for state, reason in (
        ("watching", "too_soon"),
        ("watching", "fewer"),
        ("noted", "no_lower"),
        ("noted", "unmeasured"),
        ("noted", "paint_only"),
    ):
        for extra in ({}, {"by_share": True, "rate": share}, {"history": earlier}):
            said = changed.note(_row([0, 0], state, reason, flagged_since=[2024], **extra))
            assert said.startswith(("Changed: ", "Changed, still watching: "))
            for word in ("before", "since", "a year", "%", "so far", "Too", "fixed", "2019"):
                assert word not in said, (state, reason, word)
    paint = _row(
        [0, 0],
        "noted",
        "paint_only",
        changes=[{"month": "2022-05", "label": "Green paint", "note_only": "paint_only"}],
    )
    assert changed.note(paint) == "Changed: Green paint, May 2022 (paint only)."


def test_a_label_that_names_a_year_is_not_dated_again() -> None:
    # "scheduled to finish Mar 2021, March 2021" said the date twice: a label naming a
    # year keeps it alone, in the stand-out notes and the risky line alike.
    upgrade = [{"month": "2021-03", "label": "Signal upgrade, scheduled to finish Mar 2021"}]
    row = _row([37.0, -122.0], "cleared", "not_since", changes=upgrade)
    assert changed.note(row) == "Changed: Signal upgrade, scheduled to finish Mar 2021."
    watched = changed.note(row | {"state": "watching"})
    assert watched.startswith("Changed, still watching: Signal upgrade, scheduled to finish")
    assert "March 2021" not in watched
    # The risky list's line (``corner_states.States.risky_note``) is the short note.
    assert changed.short(row) == "Changed: Signal upgrade, scheduled to finish Mar 2021."
    # A street named like a month is not a date.
    assert changed.dated("Marsh Road lanes", "May 2022") == "Marsh Road lanes, May 2022"
    assert changed.dated("Route 101 ramp", "May 2022") == "Route 101 ramp, May 2022"


def test_no_file_or_no_rows_changes_nothing(tmp_path: Path) -> None:
    assert changed.load(tmp_path / changed.FILE) == []
    (tmp_path / changed.FILE).write_text(json.dumps({"corners": [_row([], "noted", "x")]}))
    assert changed.load(tmp_path / changed.FILE) == []  # no place: left out
    kept, marks = _lists(tmp_path, [], ranked=False)
    path = tmp_path / "intersection_ranking.csv"
    assert kept == ranking.standouts(path, None) and marks == []


def test_the_site_list_leaves_out_watched_corners(tmp_path: Path, monkeypatch: Any) -> None:
    import types

    from bike_safety_ca.site import build

    (tmp_path / "ranking").mkdir()
    _ranking(tmp_path / "ranking" / "intersection_ranking.csv", PLACES[:2])
    city = cast(build.City, types.SimpleNamespace(folder=tmp_path, files="city"))
    every = build.unusual(city)
    assert every is not None and len(every) == 2  # no file: nothing changes
    rows = [_row([37.0, -122.0], "watching", "too_soon"), _row([37.01, -122.0], "noted", "x")]
    (tmp_path / changed.FILE).write_text(json.dumps({"corners": rows}))
    kept = build.unusual(city)
    assert kept is not None and kept.latitude.tolist() == [37.01]
    every = build.unusual(city, watched=True)
    assert every is not None and len(every) == 2
    assert every.change_state.tolist() == ["watching", "noted"]


def test_the_printed_list_and_the_road_notes_number_as_the_map_does(
    tmp_path: Path, monkeypatch: Any
) -> None:
    # CS-05: the stand-out list ``report`` writes and the site's lookups by number use the
    # list without watched corners, so number 1 is the map's number 1.
    import types

    from bike_safety_ca.site import build

    (tmp_path / "ranking").mkdir()
    _ranking(tmp_path / "ranking" / "intersection_ranking.csv", PLACES[:3])
    rows = [_row([37.0, -122.0], "watching", "fewer"), _row([37.02, -122.0], "noted", "x")]
    (tmp_path / changed.FILE).write_text(json.dumps({"corners": rows}))
    monkeypatch.setattr(build, "road_owner", lambda keys: f"owner {keys}")
    city = cast(build.City, types.SimpleNamespace(folder=tmp_path, files="city"))
    left = build.unusual(city)
    assert left is not None and left.streets.tolist() == ["C / D", "E / F"]
    assert "owner c / d" in build.road_note(city, "unusual", 1, "C / D")
    assert build.road_note(city, "unusual", 1, "A / B") == ""
    assert "owner a / b" in build.road_note(city, "risk", 1, "A / B")


def test_a_list_emptied_by_watched_corners_says_so(monkeypatch: Any, tmp_path: Path) -> None:
    # CS-06: a city whose every qualifying corner is a changed one still being watched
    # does not read as a city with none. WR-02: one whose every corner was cleared after
    # its watching years has no mark on the map, so the page does not point there.
    import types

    import pandas as pd

    from bike_safety_ca.site import build

    full = pd.DataFrame({"latitude": [37.0, 37.01], "longitude": [-122.0, -122.0]})
    empty: dict[str, Any] = {
        "map_spots": {},
        "map_places": {"unusual": {}},
        "ranked_years": None,
        "shows_unusual": False,
    }
    for name, value in empty.items():
        monkeypatch.setattr(build, name, lambda city, value=value: value)
    monkeypatch.setattr(build, "unusual", lambda city, watched=False: full if watched else full[:0])
    city = cast(build.City, types.SimpleNamespace(folder=tmp_path, files="city", name="City"))

    def states(*pairs: str) -> None:
        # The corner states' change state for each corner (``corner_states.listing_rows``).
        held = full.assign(change_state=list(pairs))
        monkeypatch.setattr(
            build, "unusual", lambda city, watched=False: held if watched else held[:0]
        )

    for mix, watched in (
        (("watching", "watching"), True),
        (("cleared", "watching"), True),
        (("cleared", "cleared"), False),
    ):
        states(*mix)
        page = build._unusual(cast(build.Site, SimpleNamespace(methods=None, cities=())), city)
        assert "has been changed by the city" in page and "No intersection in the city" not in page
        assert ("the ones still being watched" in page) is watched, mix
        assert ("none has had enough bike crashes since" in page) is not watched, mix
    monkeypatch.setattr(build, "unusual", lambda city, watched=False: full[:0])
    page = build._unusual(cast(build.Site, SimpleNamespace(methods=None, cities=())), city)
    assert "No intersection in the city has more crashes" in page
