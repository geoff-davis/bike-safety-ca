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


def _write(folder: Path, street: dict[str, str], own: dict[str, Any]) -> tuple[Path, Path]:
    files = folder / "signals.json", folder / "signal_lists.json"
    files[0].write_text(json.dumps({"corners": {"here": street}}))
    files[1].write_text(json.dumps(own))
    return files


def test_the_files_are_put_together_as_a_page_is_written(tmp_path: Path) -> None:
    signs = tmp_path / "signs.json"
    old = dict.fromkeys("acdeh", "signal") | {"b": "stops", "i": "stops"}
    signs.write_text(json.dumps({"corners": {"here": old}, "doubtful": {"here": {"d": "why"}}}))
    street = {"a": "signal", "b": "none", "c": "signal", "d": "signal", "f": "none", "g": "none"}
    street |= {"h": "signal", "i": "near", "j": "signal"}
    listed = {"b": "none", "c": "none", "d": "near", "f": "signal", "g": "none", "i": "none"}
    own: dict[str, Any] = {"cities": {"here": {}}, "corners": {"here": listed}}
    own["leave_out"] = {"here": ["h", "j"]}
    said = {
        "a": "signal",  # only the street map
        "b": "stops",
        # c: they differ, so nothing is said
        # d: the map was doubtful there, and the list does not settle it
        "e": "signal",
        "f": "signal",  # only the list
        # h, j: left out by hand
        "i": "stops",
    }
    assert why_here.controls("here", signs, *_write(tmp_path, street, own)) == said
    own["cities"]["here"]["complete"] = True
    said |= {"b": "none+stops", "g": "none"}
    assert why_here.controls("here", signs, *_write(tmp_path, street, own)) == said


def test_a_city_with_no_list_never_says_there_is_no_signal(tmp_path: Path) -> None:
    files = _write(tmp_path, {"a": "none", "b": "signal", "c": "near"}, {"leave_out": {}})
    assert why_here.controls("here", tmp_path / "no.json", *files) == {"b": "signal"}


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


@pytest.mark.parametrize(
    ("mapped", "listed", "doubtful", "complete", "state"),
    [
        ("none", "none", False, True, "none"),
        ("none", "none", False, False, ""),  # the list is not known to be good enough
        ("none", "", False, True, ""),  # one source is not enough
        ("none", "near", False, True, ""),
        ("near", "none", False, True, ""),
        ("none", "signal", False, False, "signal"),  # the map lacks it
        ("signal", "none", False, True, "unsure"),  # a neighbour's or the state's
        ("signal", "", False, False, "signal"),
        ("signal", "near", False, False, "signal"),
        ("signal", "near", True, False, ""),  # a doubted signal needs the list
        ("signal", "signal", True, False, "signal"),
    ],
)
def test_what_the_two_sources_settle(
    mapped: str, listed: str, doubtful: bool, complete: bool, state: str
) -> None:
    assert why_here.settle(mapped, listed, doubtful, complete) == state


def test_the_credit_names_the_list_we_use(tmp_path: Path) -> None:
    path = tmp_path / "lists.json"
    path.write_text(json.dumps({"cities": {"here": {"credit": "City of Here"}}}))
    assert why_here.signal_credit("here", path).endswith("(ODbL); City of Here.")
    assert why_here.signal_credit("there", path).endswith("contributors (ODbL).")


def test_the_credit_links_to_the_license() -> None:
    said = corner_pages._licensed("Signals: © OpenStreetMap contributors (ODbL); A & B.")
    assert '<a href="https://www.openstreetmap.org/copyright">OpenStreetMap' in said
    assert '(<a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL</a>); A &amp; B.' in said


def test_the_files_in_use_stay_apart_and_say_their_terms() -> None:
    street, own = (json.loads(p.read_text()) for p in (why_here.SIGNALS, why_here.SIGNAL_LISTS))
    assert "Open Database License" in street["license"]["notice"]
    assert set(street) == {"license", "source", "corners"}
    assert own["cities"].keys() == own["corners"].keys()
    assert all(c["terms"] and c["credit"] and c["url"] for c in own["cities"].values())
    for city, names in own["leave_out"].items():
        assert set(names) <= street["corners"][city].keys()
        for other in street["corners"]:  # the next city can have a page for it too
            assert "signal" not in {why_here.controls(other).get(name) for name in names}, city


def test_a_signal_near_but_not_at_the_corner_settles_nothing() -> None:
    assert signals.on_map([]) == "none"
    assert signals.on_map([4]) == signals.on_map([12, 14, 15, 80]) == "signal"
    assert signals.on_map([25]) == signals.on_map([59]) == "near"
    assert [signals.on_list([m]) for m in (30, 31, 61)] == ["signal", "near", "none"]
    assert signals.on_list([26, 90], poles=True) == "near"
    assert signals.on_list([]) == "none"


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
