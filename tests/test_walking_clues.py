"""What a corner's pedestrian crashes share, and what is worth looking at (``corner_clues``)."""

from bike_safety_ca.report import corner_clues
from bike_safety_ca.report.corner_clues import Shared

LEFT = "driver turning left; pedestrian in a crosswalk at an intersection"
RIGHT = "driver turning right; pedestrian in a crosswalk at an intersection"
AHEAD = "driver going straight; pedestrian in a crosswalk at an intersection"


def _shared(*colls: str) -> list[Shared]:
    return corner_clues.shared([{"coll": c} for c in colls], walking=True)


def test_left_turns_are_said_as_left_turns_and_mixed_turns_as_turns() -> None:
    assert _shared(LEFT, LEFT, LEFT, AHEAD) == [Shared("left", 3, 4, 4)]
    assert _shared(LEFT, RIGHT, RIGHT, AHEAD) == [Shared("turn", 3, 4, 4)]
    assert _shared(AHEAD, AHEAD, AHEAD) == []


def test_an_unstated_movement_is_not_counted_as_known() -> None:
    unstated = "driver movement unstated; pedestrian in a crosswalk at an intersection"
    assert _shared(LEFT, LEFT, LEFT, *[unstated] * 9) == [Shared("left", 3, 3, 12)]


def test_the_bar_is_the_one_for_biking() -> None:
    assert _shared(LEFT, LEFT) == []  # fewer than 3
    assert _shared(*[LEFT] * 3, *[AHEAD] * 5) == []  # under 40%


def test_remedies_name_a_signal_only_where_there_is_one() -> None:
    for key in ("left", "turn"):
        with_signal = corner_clues.walking_look(key, "signal")
        without = corner_clues.walking_look(key)
        assert with_signal and "head start" in with_signal[0] and with_signal[1]
        assert without and "crosswalk" in without[0] and "head start" not in without[0]
        assert without[1] is None
    assert corner_clues.walking_look("child") is None
    assert corner_clues.walking_look("signal", "stops") == corner_clues.look("signal", "stops")
