"""Changed corners on the crash map (``report.changed``), with made-up corners."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, cast

from bike_safety_ca.report import changed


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


def _standouts() -> dict[str, Any]:
    return {
        "y": "2015–2026",
        "c": [
            {"c": 1, "n": "A / B", "lat": 37.0, "lon": -122.0},
            {"c": 2, "n": "C / D", "lat": 37.01, "lon": -122.0},
            {"c": 3, "n": "E / F", "lat": 37.02, "lon": -122.0},
        ],
    }


def test_watched_corners_leave_the_list_and_the_rest_move_up() -> None:
    rows = [
        _row([37.0001, -122.0], "watching", "fewer"),  # about 11 m from A / B
        _row([37.02, -122.0], "noted", "no_lower", word="no clear change", since=5),
        _row([37.5, -122.0], "watching", "too_soon"),  # at no stand-out corner
    ]
    kept, marks = changed.split(_standouts(), rows)
    assert kept is not None
    assert [(c["c"], c["n"]) for c in kept["c"]] == [(1, "C / D"), (2, "E / F")]
    assert [(m["n"], m["s"], m["m"]) for m in marks] == [
        ("A / B", "watching", "2022-05"),
        ("E / F", "noted", "2022-05"),
    ]
    assert "Fewer so far" in marks[0]["t"] and "not called fixed" in marks[0]["t"]
    assert "expect" not in marks[1]["t"]  # the rough test's other months are not said


def test_notes_say_too_soon_and_floors() -> None:
    soon = changed.note(_row([0, 0], "watching", "too_soon", month="2025-08"))
    assert "Too soon to tell; check again from August 2027" in soon
    floor = changed.note(_row([0, 0], "noted", "no_lower", flagged_since=[2024]))
    assert "at least 0.2 since" in floor
    share = changed.note(
        _row([0, 0], "watching", "fewer", by_share=True, word="no clear change")
        | {"rate": {"before": {"share": 20.0}, "since": {"share": 8.0}}}
    )
    assert (
        "Share of the police's bike crashes in the city, which decides: 2% before, 0.8% since."
        in share
    )
    assert "Lower share so far, but too few crashes to tell." in share
    assert "Fewer" not in share
    assert "a year" not in share
    paint = _row(
        [0, 0],
        "noted",
        "paint_only",
        changes=[{"month": "2022-05", "label": "Green paint", "note_only": "paint_only"}],
    )
    assert "Green paint, May 2022 (paint only)" in changed.note(paint)


def test_no_file_or_no_rows_changes_nothing(tmp_path: Path) -> None:
    assert changed.load(tmp_path / changed.FILE) == []
    (tmp_path / changed.FILE).write_text(json.dumps({"corners": [_row([], "noted", "x")]}))
    assert changed.load(tmp_path / changed.FILE) == []  # no place: left out
    assert changed.split(_standouts(), []) == (_standouts(), [])
    assert changed.split(None, [_row([37.0, -122.0], "watching", "fewer")]) == (None, [])


def test_the_site_list_leaves_out_watched_corners(tmp_path: Path, monkeypatch: Any) -> None:
    import types

    import pandas as pd

    from bike_safety_ca.report import ranking
    from bike_safety_ca.site import build

    (tmp_path / "ranking").mkdir()
    (tmp_path / "ranking" / "intersection_ranking.csv").write_text("made up\n")
    table = pd.DataFrame({"latitude": [37.0, 37.01], "longitude": [-122.0, -122.0]})
    monkeypatch.setattr(ranking, "unusual", lambda path: table)
    city = cast(build.City, types.SimpleNamespace(folder=tmp_path))
    every = build.unusual(city)
    assert every is not None and len(every) == 2  # no file: nothing changes
    rows = [_row([37.0, -122.0], "watching", "too_soon"), _row([37.01, -122.0], "noted", "x")]
    (tmp_path / changed.FILE).write_text(json.dumps({"corners": rows}))
    kept = build.unusual(city)
    assert kept is not None and kept.latitude.tolist() == [37.01]
    every = build.unusual(city, watched=True)
    assert every is not None and len(every) == 2


def test_the_printed_list_and_the_road_notes_number_as_the_map_does(
    tmp_path: Path, monkeypatch: Any
) -> None:
    # CS-05: the stand-out list ``report`` writes and the site's lookups by number use the
    # list without watched corners, so number 1 is the map's number 1.
    import types

    import pandas as pd

    from bike_safety_ca.report import ranking
    from bike_safety_ca.site import build

    table = pd.DataFrame(
        {
            "latitude": [37.0, float("nan"), 37.02],
            "longitude": [-122.0, -122.0, -122.0],
            "name": ["A / B", "C / D", "E / F"],
            "street_keys": ["a", "b", "c"],
        }
    )
    rows = [_row([37.0, -122.0], "watching", "fewer"), _row([37.02, -122.0], "noted", "x")]
    left = changed.unwatched(table, rows)
    assert left is not None and left.name.tolist() == ["C / D", "E / F"]
    assert changed.unwatched(table, []) is table and changed.unwatched(None, rows) is None

    (tmp_path / "ranking").mkdir()
    (tmp_path / "ranking" / "intersection_ranking.csv").write_text("made up\n")
    (tmp_path / changed.FILE).write_text(json.dumps({"corners": rows}))
    monkeypatch.setattr(build, "_ranked", lambda path: (table, table))
    monkeypatch.setattr(ranking, "label", lambda row: row["name"])
    monkeypatch.setattr(build, "road_owner", lambda keys: f"owner {keys}")
    city = cast(build.City, types.SimpleNamespace(folder=tmp_path))
    assert "owner b" in build.road_note(city, "unusual", 1, "C / D")
    assert build.road_note(city, "unusual", 1, "A / B") == ""
    assert "owner a" in build.road_note(city, "risk", 1, "A / B")


def test_a_list_emptied_by_watched_corners_says_so(monkeypatch: Any) -> None:
    # CS-06: a city whose every qualifying corner is a changed one still being watched
    # does not read as a city with none.
    import pandas as pd

    from bike_safety_ca.site import build

    full = pd.DataFrame({"latitude": [37.0], "longitude": [-122.0]})
    for name, value in {
        "map_shared": {},
        "map_holds": False,
        "map_places": {"unusual": {}},
        "ranked_years": None,
        "shows_unusual": False,
    }.items():
        monkeypatch.setattr(build, name, lambda city, value=value: value)
    monkeypatch.setattr(build, "unusual", lambda city, watched=False: full if watched else full[:0])
    page = build._unusual(cast(build.Site, None), cast(build.City, None))
    assert "changed by the city lately" in page and "No intersection in the city" not in page
    monkeypatch.setattr(build, "unusual", lambda city, watched=False: full[:0])
    page = build._unusual(cast(build.Site, None), cast(build.City, None))
    assert "No intersection in the city has more crashes" in page


def test_an_earlier_change_is_told_as_history() -> None:
    old = {
        "month": "2017-12",
        "before": {"per_year": 1.5},
        "since": {"per_year": 0.4},
    }
    row = _row([0, 0], "watching", "too_soon", month="2025-08", history=[old])
    text = changed.note(row)
    assert "Too soon to tell" in text
    assert "Before the December 2017 change, about 1.5 bike crashes a year;" in text
    assert "from it until August 2025, about 0.4." in text
    assert changed.history([{"month": "2017-12", "before": {}, "since": {}}], "2025-08") == ""


def test_a_note_without_rates_keeps_the_standing_but_says_no_figures() -> None:
    # CC-08: a corner page with its own crash history gives the standing only.
    earlier = [{"month": "2019-03", "before": {"per_year": 2.0}, "since": {"per_year": 1.0}}]
    row = _row([0, 0], "watching", "fewer", history=earlier)
    full = changed.note(row)
    assert "Bike crashes a year" in full and "Before the March 2019 change" in full
    brief = changed.note(row, rates=False)
    assert brief.startswith("Changed, still watching: Protected bike lane on Elm Street")
    assert brief.endswith("Off the ranked list for now; not called fixed.")
    assert "a year" not in brief and "Before the" not in brief and "  " not in brief
    # No direction either: the ranking's months and the page's history can disagree.
    assert "Fewer" not in brief and "Lower" not in brief
    shared = changed.note(row | {"by_share": True, "word": "no clear change"}, rates=False)
    assert "Lower" not in shared and "share" not in shared
    soon = changed.note(_row([0, 0], "watching", "too_soon", month="2025-08"), rates=False)
    assert "Too soon to tell; check again from August 2027." in soon
    noted = changed.note(_row([0, 0], "noted", "no_lower"), rates=False)
    assert noted == "Changed: Protected bike lane on Elm Street, May 2022."


def test_an_unmeasured_change_says_so_plainly_and_stays_listed() -> None:
    # Years of short police reporting left out can leave too few months since to measure.
    row = _row([0, 0], "noted", "unmeasured")
    for said in (changed.note(row), changed.note(row, rates=False)):
        assert "Too little usable police record before or since the change to tell" in said
        assert "it stays on the list." in said and "  " not in said
    assert "Too little" not in changed.note(_row([0, 0], "noted", "no_lower"), rates=False)


def test_a_share_shows_crashes_a_year_beside_it_for_reference():
    row = _row([0, 0], "watching", "fewer", by_share=True, word="fewer") | {
        "rate": {
            "before": {"share": 20.0, "per_year": 3.0},
            "since": {"share": 8.0, "per_year": 1.5},
        }
    }
    shown = changed.note(row)
    assert "which decides: 2% before, 0.8% since." in shown
    assert "Bike crashes a year over the months used, for reference: 3 before, 1.5 since." in shown


def test_a_share_the_rule_did_not_compare_is_not_said_to_decide():
    rate = {"before": {"share": 83.0, "per_year": 2.0}, "since": {"share": 42.0, "per_year": 1.0}}
    paint = _row([0, 0], "noted", "paint_only", by_share=True) | {"rate": rate}
    assert "which decides" not in changed.note(paint)
    lower = _row([0, 0], "watching", "fewer", by_share=True, word="fewer") | {"rate": rate}
    assert "which decides" in changed.note(lower)
