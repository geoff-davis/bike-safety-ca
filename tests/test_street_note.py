"""The note that crashes are high along a stand-out corner's street too. Made-up data."""

import copy
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
from test_corner_states import _site

from bike_safety_ca.model import street_note
from bike_safety_ca.report import corner_states, ranking

NOTE = {"name": "Oak Street", "n": 11, "most": 3, "years": [2015, 2026], "city": "Exampleton"}


def test_crashes_are_counted_on_the_corners_own_streets_within_a_straight_line() -> None:
    places = np.array([[0.0, 0.0], [2000.0, 0.0]])
    named = [["OAK"], ["OAK", "ELM"]]
    crashes = pd.DataFrame({"x": [300.0, 700.0, 0.0, 2000.0], "y": [0.0, 0.0, 10.0, 500.0]}).assign(
        street=["OAK", "OAK", "ELM", "ELM"]
    )
    # The crash on Elm at the first corner is not on its street; Elm's own corner has one near.
    assert street_note.counts(places, named, crashes) == [
        {"OAK": (1, 2)},
        {"OAK": (0, 0), "ELM": (0, 1)},
    ]
    near = street_note.nearby(places, named, crashes)
    first, second = np.exp(-0.6) + np.exp(-1.4), np.exp(-2.6) + np.exp(-1.0)
    raw = np.log1p([first, second])
    assert near == pytest.approx(np.minimum(raw, np.percentile(raw, 99)))


def test_no_crash_between_corners_gives_an_empty_column() -> None:
    empty = pd.DataFrame({"x": [], "y": [], "street": []})
    assert street_note.nearby(np.zeros((2, 2)), [["OAK"], []], empty).tolist() == [0.0, 0.0]


def test_the_street_named_has_twice_the_crashes_of_any_other() -> None:
    assert street_note.busiest({"OAK": (1, 6), "ELM": (3, 3)}) == "OAK"
    assert street_note.busiest({"OAK": (1, 5), "ELM": (3, 3)}) is None
    assert street_note.busiest({"OAK": (1, 1)}) == "OAK"
    assert street_note.busiest({"OAK": (0, 0)}) is None
    assert street_note.busiest({}) is None


def test_nine_in_ten_is_a_count_that_nine_in_ten_do_not_exceed() -> None:
    assert street_note.nine_in_ten([0] * 9 + [7]) == 0
    assert street_note.nine_in_ten([0] * 8 + [4, 7]) == 4
    assert street_note.nine_in_ten([]) == 0


def test_only_crashes_in_the_years_the_note_names_are_counted() -> None:
    # 2015 and 2026 have crashes between corners only; the corners' own run 2016 to 2025.
    year = pd.Series([2015, 2015, 2016, 2025, 2026])
    assert year[street_note.in_years(year, [2016, 2025])].tolist() == [2016, 2025]


def test_a_street_is_named_as_the_corner_names_it() -> None:
    corner = "North Point Street / Powell Street"
    key = street_note.junctions.street_key("North Point Street")
    assert street_note.name_of(key, corner) == "North Point Street"
    assert street_note.name_of("GRAND AVENUE", corner) == "Grand Avenue"


def test_notes_made_from_another_ranking_stop(tmp_path: Path) -> None:
    path = tmp_path / "intersection_ranking.csv"
    path.write_text("rank\n1\n")
    assert corner_states.street_notes(path) == {}
    held = {
        "ranking": {"sha256": corner_states.digest(path)},
        "city": "Exampleton",
        "years": [2015, 2026],
        "nine_in_ten": {"quarter": 1, "half": 3},
        "corners": [{"si": 4, "street": "Oak Street", "quarter": 5, "half": 11}],
    }
    corner_states.notes_path(path).write_text(json.dumps(held))
    assert corner_states.street_notes(path) == {4: NOTE}
    path.write_text("rank\n2\n")
    with pytest.raises(corner_states.StaleStates):
        corner_states.street_notes(path)


def test_the_note_changes_no_list_and_shows_on_the_pages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, plain, city = _site(tmp_path / "plain")
    first = next(c for c in plain.standouts() if c["listed"] == 1)
    off = [c for c in plain.standouts() if c["listed"] is None]
    assert off  # one still watched or cleared: it has no place on the list, so no note
    given = {c["si"]: NOTE for c in (first, *off)}
    monkeypatch.setattr(corner_states, "street_notes", lambda path: given)
    out, noted, _ = _site(tmp_path / "noted")
    # Only the note is new: every place, number, word and corner is as it was.
    without: dict[str, Any] = copy.deepcopy(dict(noted.data))
    held = [c.pop("street") for c in without["corners"] if "street" in c]
    assert held == [NOTE]
    routes = {"routes": None}  # each is its own temporary folder
    assert without | routes == dict(plain.data) | routes
    years = (2015, 2026)
    path = city.folder / "ranking" / "intersection_ranking.csv"
    before, marks = corner_states.map_lists(plain, ranking.standouts(path, years), (), years)
    after, same = corner_states.map_lists(noted, ranking.standouts(path, years), (), years)
    assert before is not None and after is not None and marks == same
    said = [c.pop("sn") for c in after["c"] if "sn" in c]
    assert after == before
    words = corner_states.street_words(NOTE)
    assert said == [["Oak Street", *words]]
    # The city page's line, and the corner page's note.
    assert (out / "index.html").read_text().count(corner_states.street_line(NOTE)) == 1
    pages = [p.read_text() for p in out.glob("corner/*/index.html")]
    assert sum(words[0] in page and words[1] in page for page in pages) == 1
    assert not any("in Streets to study" in page for page in pages)  # not in that view
