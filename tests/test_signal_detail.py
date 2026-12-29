"""What a corner's page says of its traffic signal. Every corner here is made up."""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from bike_safety_ca.report import corner_clues as cc
from bike_safety_ca.site import corner_pages, corner_parts, signals, why_here


@pytest.mark.parametrize(
    ("key", "control", "walking", "says"),
    [
        ("right", "signal", False, "a separate signal phase for bikes and turning drivers"),
        ("right", "none", False, "separating cyclists from right-turning drivers"),
        ("left", "signal", True, "a head start for people walking, or a separate phase"),
        ("left", "none", True, "slower turns, such as a tighter corner"),
        ("turn", "none+stops", True, "slower turns, such as a tighter corner"),
        ("straight", "none", True, "making drivers stop or slow for the crosswalk"),
        ("signal", "none+stops", False, "see the stop signs in time"),
        ("dark", "none", True, "lighting at the crosswalk"),
        ("left", "", True, "how drivers turn left across the crosswalk"),
    ],
)
def test_what_is_worth_looking_at_depends_on_the_signal(
    key: str, control: str, walking: bool, says: str
) -> None:
    found = (cc.walking_look if walking else cc.look)(key, control)
    assert found is not None and says in found[0]


@pytest.mark.parametrize("control", ["", "signal", "stops"])
def test_going_straight_points_to_nothing_without_a_known_lack_of_signal(control: str) -> None:
    assert cc.walking_look("straight", control) is None


def test_the_signal_is_said_only_where_it_changes_a_suggestion() -> None:
    signal, none = cc.SIGNAL_SAID["signal"], cc.SIGNAL_SAID["none"]
    assert cc.signal_said(["dark", "right"], "signal", walking=False) == signal
    assert cc.signal_said(["dark"], "signal", walking=False) == ""
    assert cc.signal_said(["right"], "none", walking=False) == ""  # the same suggestion
    assert cc.signal_said(["straight"], "none+stops", walking=True) == none
    assert cc.signal_said(["left"], "stops", walking=True) == ""  # signs are no proof
    assert cc.signal_said(["left"], "", walking=True) == ""
    assert cc.signal_said([], "signal", walking=True) == ""


def test_the_signal_is_a_line_under_what_the_crashes_share() -> None:
    found = [cc.Shared("left", 5, 8, 8)]
    said = corner_parts.common(found, "walk", "Here", {}, set(), signal=cc.SIGNAL_SAID["none"])
    assert "<li>This intersection has no traffic signal.</li></ul>" in said
    assert corner_parts.common([], "walk", "Here", {}, set(), signal="x") == ""


def test_the_two_files_together(tmp_path: Path) -> None:
    signs, lists = tmp_path / "signs.json", tmp_path / "signals.json"
    old = {"a": "signal", "b": "stops", "c": "signal", "d": "signal", "e": "signal"}
    new = {"b": "none", "c": "none", "d": "none", "f": "signal", "g": "none"}
    old |= {"h": "signal", "i": "stops"}
    signs.write_text(json.dumps({"corners": {"here": old}, "doubtful": {"here": {"d": "why"}}}))
    new |= {"h": "unsure", "i": "unsure"}
    lists.write_text(json.dumps({"corners": {"here": new}}))
    assert why_here.controls("here", signs, lists) == {
        "a": "signal",  # only the street map
        "b": "none+stops",
        # c: they differ, so nothing is said
        "d": "none",  # the map was doubtful there
        "e": "signal",
        "f": "signal",
        "g": "none",
        # h: the lists' own two sources differ
        "i": "stops",
    }


def test_going_straight_is_known_only_where_the_record_says() -> None:
    kinds = ("driver going straight; in a crosswalk", "driver turning left", "driver making another or unstated movement")  # fmt: skip
    assert [cc.walking_flags({"coll": k})["straight"] for k in kinds] == [True, False, None]


@pytest.mark.parametrize(
    "kind", ["vehicle stopped", "vehicle parked", "more than one parked or stopped vehicle"]
)
def test_a_still_vehicle_was_not_going_straight(kind: str) -> None:
    found = cc.walking_flags({"coll": f"{kind}; in a crosswalk"})
    assert found["straight"] is False
    assert found["left"] is found["turn"] is None  # these lines stay as they were
    unknown = ("no motor vehicle recorded", "more than one moving vehicle", "")
    assert [cc.walking_flags({"coll": k})["straight"] for k in unknown] == [None] * 3


def _second(state: str, source: str = "list") -> dict[str, str]:
    return {"state": state, "source": source}


@pytest.mark.parametrize(
    ("mapped", "second", "state"),
    [
        ("none", _second("none", "list and imagery"), "none"),
        ("none", _second("none"), None),  # a list alone is not enough
        ("none", _second("none", "imagery"), None),  # nor a picture where there is a list
        ("none", _second("signal"), "signal"),  # the map lacks it
        ("none", _second("signal", "imagery"), "unsure"),
        ("none", None, None),  # one source is not enough
        ("unsure", _second("none"), None),
        ("unsure", _second("signal", "imagery"), "signal"),
        ("signal", _second("none"), "unsure"),  # a neighbour's or the state's
        ("signal", None, "signal"),
        ("signal", _second("unsure"), "signal"),
    ],
)
def test_no_signal_needs_both_sources(mapped: str, second: Any, state: str | None) -> None:
    assert signals.settle(mapped, second) == state


def test_a_city_with_a_poor_check_never_says_there_is_no_signal() -> None:
    seen = _second("none", "list and imagery")
    assert signals.settle("none", seen, none=False) is None
    assert signals.settle("none", _second("none", "imagery"), none=False, has_list=False) is None


def test_a_city_with_no_list_says_no_signal_from_the_map_and_a_picture() -> None:
    assert signals.settle("none", _second("none", "imagery"), has_list=False) == "none"
    assert signals.settle("none", None, has_list=False) is None
    assert signals.settle("unsure", _second("none", "imagery"), has_list=False) is None


def test_a_doubted_signal_on_the_map_needs_the_second_look() -> None:
    assert signals.settle("signal", None, doubtful=True) is None
    assert signals.settle("signal", _second("unsure"), doubtful=True) is None
    assert signals.settle("signal", _second("signal", "imagery"), doubtful=True) == "signal"


def test_the_credit_names_the_second_source(tmp_path: Path) -> None:
    path = tmp_path / "signals.json"
    path.write_text(json.dumps({"sources": {"cities": {"here": {"credit": "City of Here"}}}}))
    credit = why_here.signal_credit
    assert credit("here", False, path).endswith("(ODbL); City of Here.")
    seen = "; aerial pictures, Esri World Imagery."
    assert credit("here", True, path).endswith("(ODbL); City of Here" + seen)
    assert credit("there", False, path).endswith("(ODbL)" + seen)
    assert credit("there", True, path).endswith("(ODbL)" + seen)


def test_a_signal_near_but_not_at_the_corner_settles_nothing() -> None:
    assert signals.on_map([]) == "none"
    assert signals.on_map([4]) == signals.on_map([12, 14, 15, 80]) == "signal"
    assert signals.on_map([25]) == signals.on_map([59]) == "unsure"


@pytest.mark.parametrize(
    ("straight", "crashes", "usual", "said"),
    [
        (6, 9, 0.47, True),
        (5, 8, 0.50, True),  # exactly 1.25 times
        (3, 5, 0.48, True),  # and where the sum of it rounds
        (5, 9, 0.50, False),  # as common as anywhere
        (2, 2, 0.30, False),  # too few
        (3, 9, 0.10, False),  # not what its crashes share
    ],
)
def test_going_straight_is_said_only_where_it_is_more_common_than_elsewhere(
    monkeypatch: pytest.MonkeyPatch, straight: int, crashes: int, usual: float, said: bool
) -> None:
    rows = [{"coll": "driver going straight"}] * straight
    rows += [{"coll": "driver turning left"}] * (crashes - straight)
    monkeypatch.setattr(corner_pages, "_counted", lambda *_: rows)
    corner = {"name": "A Street / B Street", "lat": 1.0, "lon": 2.0}
    more = corner_pages.More(usual={("walk", corner_pages._spot(corner)): {"straight": usual}})
    city: Any = None
    about: Any = SimpleNamespace(more=more)
    found = corner_pages._straight(about, corner, city)
    assert found == ([cc.Shared("straight", straight, crashes, crashes)] if said else [])
    assert corner_pages._straight(SimpleNamespace(more=None), corner, city) == []  # type: ignore[arg-type]
