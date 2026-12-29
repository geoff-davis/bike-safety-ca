"""The most common violation said on a corner's page: which one, when, and in what words.
Every crash here is made up."""

import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pandas as pd
import pytest

from bike_safety_ca.report import codes
from bike_safety_ca.report.corner_clues import Shared
from bike_safety_ca.site import build, corner_pages, corner_parts, violations
from bike_safety_ca.site.violations import CYCLIST, DRIVER, Violation

TURN, SPEED, SIGNAL = codes.CAUSES["08"], codes.CAUSES["03"], codes.CAUSES["12"]
RIDER, CAR = codes.BICYCLE, codes.CAR


def _crash(cause: str, *fault: str, kinds: tuple[str, ...] = (RIDER, CAR)) -> dict[str, Any]:
    return {"cause": cause, "p": [{"k": k, "f": k in fault} for k in kinds]}


def _tally(**groups: int) -> Counter[violations.Group]:
    """Counts by a short name: ``turn_driver=4``; ``x`` fills up with crashes in no group."""
    causes = {"turn": TURN, "speed": SPEED, "signal": SIGNAL, "x": "", "hazard": codes.OTHER_HAZARD,
              "other": codes.OTHER_CAUSE, "away": codes.CAUSES["18"], "door": codes.DOOR}  # fmt: skip
    return Counter({
        (causes[name.partition("_")[0]], name.partition("_")[2]): n for name, n in groups.items()
    })  # fmt: skip


CITY = _tally(turn_driver=170, speed_cyclist=50, x=780)


def test_a_crash_is_grouped_by_its_cause_and_the_one_side_at_fault() -> None:
    assert violations.group(_crash(TURN, CAR)) == (TURN, DRIVER)
    assert violations.group(_crash(TURN, RIDER)) == (TURN, CYCLIST)
    assert violations.group(_crash(TURN)) == (TURN, "")  # nobody at fault
    assert violations.group(_crash(TURN, CAR, RIDER)) == (TURN, "")  # both
    for kind in (codes.MOTORCYCLE, codes.OTHER):
        assert violations.group(_crash(TURN, kind, kinds=(RIDER, kind))) == (TURN, DRIVER)
    # No driver, or no cyclist: not a crash this counts.
    for kinds in ((RIDER,), (RIDER, RIDER), (RIDER, codes.PEDESTRIAN), (CAR, codes.PEDESTRIAN)):
        assert violations.group(_crash(TURN, kinds[0], kinds=kinds)) is None
    # A pedestrian at fault is neither side.
    three = (RIDER, CAR, codes.PEDESTRIAN)
    assert violations.group(_crash(TURN, codes.PEDESTRIAN, kinds=three)) == (TURN, "")


def test_a_parked_car_is_a_driver_only_when_it_is_at_fault() -> None:
    def parked(cause: str, *fault: str) -> dict[str, Any]:
        crash = _crash(cause, *fault)
        crash["p"][1]["m"] = violations.PARKED
        return crash

    # A cyclist who rode into an empty parked car: nobody was driving.
    assert violations.group(parked(SPEED, RIDER)) is None
    assert violations.group(parked(SPEED)) is None
    # Someone in it opened a door.
    assert violations.group(parked(codes.DOOR, CAR)) == (codes.DOOR, DRIVER)
    # Another car was being driven.
    crash = parked(SPEED, RIDER)
    crash["p"].append({"k": CAR, "f": False, "m": "B"})
    assert violations.group(crash) == (SPEED, CYCLIST)


def test_a_violation_needs_four_crashes() -> None:
    assert violations.commonest(_tally(turn_driver=3), CITY) is None  # by chance under 1%
    found = violations.commonest(_tally(turn_driver=4, x=1), CITY)
    assert found == Violation(TURN, DRIVER, 4, 5, 0.17)


def test_a_violation_needs_a_chance_under_one_percent() -> None:
    # At a share of 17%: 4 of 6 by luck 0.9% of the time, 4 of 7 1.9%.
    assert violations.commonest(_tally(turn_driver=4, x=2), CITY) is not None
    assert violations.commonest(_tally(turn_driver=4, x=3), CITY) is None


def test_a_driver_and_a_cyclist_are_counted_apart_and_on_the_same_terms() -> None:
    assert violations.commonest(_tally(turn_driver=3, turn_cyclist=3), CITY) is None
    others = _tally(speed_driver=70, speed_cyclist=70, x=860)
    for side in (DRIVER, CYCLIST):
        found = violations.commonest(_tally(**{f"speed_{side}": 5, "x": 2}), others)
        assert found == Violation(SPEED, side, 5, 7, 0.07)


def test_the_largest_group_is_said_when_several_pass() -> None:
    found = violations.commonest(_tally(speed_cyclist=5, turn_driver=8, x=1), CITY)
    assert found is not None and (found.cause, found.has) == (TURN, 8)
    # The largest does not pass: the next that does is said.
    found = violations.commonest(_tally(turn_driver=6, speed_cyclist=5, x=9), CITY)
    assert found is not None and (found.cause, found.has) == (SPEED, 5)


@pytest.mark.parametrize("group", ["hazard_driver", "other_driver", "away_driver", "turn_", "x_driver", "door_cyclist"])  # fmt: skip
def test_no_violation_is_said_of_an_unknown_cause_or_of_nobody(group: str) -> None:
    assert violations.commonest(_tally(**{group: 9}), CITY) is None


def test_little_elsewhere_is_no_certainty() -> None:
    assert violations.commonest(_tally(turn_driver=4), Counter()) is None
    assert violations.commonest(_tally(turn_driver=4), _tally(x=1)) is None
    found = violations.commonest(_tally(turn_driver=4), _tally(x=200))
    assert found is not None and found.share == 0


def test_every_cause_has_words_or_is_known_to_name_no_violation() -> None:
    silent = {codes.OTHER_HAZARD, codes.CAUSES["18"]}
    said = {cause for cause, _ in violations.WORDS}
    assert said == {*codes.CAUSES.values(), codes.DOOR} - silent
    for (cause, side), words in violations.WORDS.items():
        assert side in words and "{" not in words
        assert (cause, CYCLIST) in violations.WORDS or cause == codes.DOOR


def test_the_line_says_who_and_the_city_s_share() -> None:
    said = corner_parts.common([], "bike", "Exampleton", {}, set(), Violation(TURN, DRIVER, 27, 40, 0.17))  # fmt: skip
    assert (
        "<li>Police recorded an improper turn by the driver in 27 of 40 crashes with a driver."
        " At Exampleton’s other intersections it is 17%.</li>"
    ) in said
    said = corner_parts.common([], "bike", "Exampleton", {}, set(), Violation(codes.DOOR, DRIVER, 4, 4, 0.004))  # fmt: skip
    assert (
        "Police recorded a driver or passenger opening a door into the cyclist’s path"
        " in all 4 crashes with a driver. At Exampleton’s other intersections it is under 1%."
    ) in said


def test_running_a_light_is_said_once() -> None:
    found = [Shared("signal", 9, 10, 10), Shared("dark", 5, 10, 10)]
    ran = Violation(SIGNAL, CYCLIST, 8, 10, 0.11)
    said = corner_parts.common(found, "bike", "X", {}, set(), ran)
    assert "Someone ran a light" not in said and "After dark" in said
    assert (
        "Police recorded the cyclist running a light or stop sign in 8 of 10 crashes with a driver."
        in said
    )
    # Another violation leaves the line; so does none.
    for other in (Violation(TURN, DRIVER, 5, 10, 0.1), None):
        assert "Someone ran a light" in corner_parts.common(found, "bike", "X", {}, set(), other)


def test_a_note_is_said_of_its_own_corner_and_violation_alone(tmp_path: Path) -> None:
    held = tmp_path / "notes.json"
    note = {"cause": TURN, "side": DRIVER, "says": "Turns are banned.", "source": "City", "url": "https://example.org/a?b&c"}  # fmt: skip
    held.write_text(json.dumps({"x": {"A / B": note}}))
    turn = Violation(TURN, DRIVER, 4, 5, 0.1)
    assert violations.note("x", "A / B", turn, held) == (
        ' Turns are banned. (<a href="https://example.org/a?b&amp;c">City</a>)'
    )
    for city, corner, found in (
        ("y", "A / B", turn),
        ("x", "A / C", turn),
        ("x", "A / B", turn._replace(side=CYCLIST)),
        ("x", "A / B", turn._replace(cause=SPEED)),
    ):
        assert violations.note(city, corner, found, held) == ""
    assert violations.note("x", "A / B", turn, tmp_path / "none.json") == ""


def test_the_notes_kept_name_a_violation_that_can_be_said_and_a_source() -> None:
    for corners in json.loads(violations.NOTES.read_text()).values():
        for note in corners.values():
            assert (note["cause"], note["side"]) in violations.WORDS
            assert note["says"].endswith(".") and note["source"]
            assert note["url"].startswith("https://")


def test_a_corner_is_compared_with_the_others_in_its_list_s_years(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def at(site: int, year: int, *crash: str) -> dict[str, Any]:
        return {**_crash(*crash), "si": site, "y": year, "la": 1, "lat": 0.0, "lon": 0.0}

    rows = [at(0, 2020, TURN, CAR) for _ in range(4)]
    rows += [at(0, 2012, TURN, CAR) for _ in range(5)]  # before the list's years
    rows += [at(1, 2020, "", CAR) for _ in range(18)] + [at(1, 2020, TURN, CAR) for _ in range(2)]
    sites = [{"i": 0, "lat": 37.1, "lon": -122.1}, {"i": 1, "lat": 37.2, "lon": -122.2}]
    data = {"DATA": rows, "SITES": sites, "TIMELINE": {"a": "2010-01", "b": "2026-01", "s": []}}
    about = corner_pages.Known(data, {})
    monkeypatch.setattr(build, "ranked_years", lambda city: (2015, 2024))
    monkeypatch.setattr(build, "plan_lines", lambda *_: None)
    monkeypatch.setattr(build, "found", lambda *_: None)
    city: Any = SimpleNamespace(id="made-up", name="Made-up", folder=tmp_path, routes=())
    corner = {"name": "A / B", "slug": "a-b", "lat": 37.1, "lon": -122.1}
    held = corner_pages.more(cast(Any, None), city, about, [corner])
    assert held.violations == {(37.1, -122.1): Violation(TURN, DRIVER, 4, 4, 0.1)}


def test_a_page_off_the_biking_lists_says_its_violation(monkeypatch: pytest.MonkeyPatch) -> None:
    spot = (37.1, -122.1)
    found = corner_pages.More(violations={spot: Violation(TURN, DRIVER, 4, 5, 0.1)})
    monkeypatch.setattr(corner_pages, "bike_words", lambda *_: None)
    monkeypatch.setattr(corner_pages, "_bike_opens", lambda *_: "map")
    monkeypatch.setattr(corner_pages, "_where_listed", lambda *_: {})
    city: Any = SimpleNamespace(id="made-up", name="Made-up")
    corner = {"name": "A / B", "slug": "a-b", "lat": 37.1, "lon": -122.1}
    said = [
        corner_pages._bike_side(cast(Any, None), city, corner, corner_pages.Known({}, {}, more=m), [])
        for m in (found, corner_pages.More(), None)
    ]  # fmt: skip
    assert (
        "Police recorded an improper turn by the driver in 4 of 5 crashes with a driver." in said[0]
    )
    assert not any("have in common" in page for page in said[1:])


def test_a_door_is_a_cause_of_its_own_where_the_record_gives_the_section() -> None:
    sections = ["22517", "VC 22517A", "22517 CVC", "22109", None, "122517", "22517"]
    table = pd.DataFrame(
        {"PCF_VIOL_CATEGORY": ["17"] * 6 + ["00"], "PCF_VIOLATION": sections}, dtype="string"
    )
    hazard = codes.OTHER_HAZARD
    assert codes.causes(table).tolist() == [codes.DOOR] * 3 + [hazard] * 3 + [codes.DOOR]
    # Tables without the section keep the broad cause.
    assert codes.causes(table.drop(columns="PCF_VIOLATION")).tolist()[:6] == [hazard] * 6
    # Nor does a table need the category.
    bare = codes.causes(table.drop(columns="PCF_VIOL_CATEGORY"))
    assert bare.dropna().tolist() == [codes.DOOR] * 4 and list(bare.index) == list(table.index)
    assert codes.causes(pd.DataFrame(index=[5, 6])).isna().all()
