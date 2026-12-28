"""A crash of two going straight at a right angle, in words a reader can picture."""

from pathlib import Path

import pytest

from bike_safety_ca.report import movement

STRAIGHT = "cyclist going straight; {} going straight, from the cyclist's {}"


@pytest.mark.parametrize("side", ["left", "right"])
def test_paths_at_a_right_angle_are_said_as_one_picture(side: str) -> None:
    assert movement.plain(STRAIGHT.format("car or truck", side)) == (
        "a cyclist and a driver whose paths crossed at a right angle were both going straight; "
        f"the driver came from the cyclist's {side}"
    )


def test_another_cyclist_is_not_called_a_driver() -> None:
    said = movement.plain(STRAIGHT.format("bicycle", "right"))
    assert said.startswith("a cyclist and another cyclist whose paths") and "driver" not in said


@pytest.mark.parametrize(
    "kind",
    [
        "cyclist going straight; car or truck right turn, from the cyclist's left",
        "cyclist going straight; car or truck going straight, same direction",
    ],
)
def test_other_kinds_do_not_say_a_right_angle(kind: str) -> None:
    assert movement.RIGHT_ANGLE not in movement.plain(kind)


def test_only_lines_about_one_corner_say_cross_streets() -> None:
    """Between corners the other party may have left a driveway, so the shared words never
    name a cross street; a line about one intersection does."""
    kind = STRAIGHT.format("car or truck", "right")
    assert movement.plain_at_corner(kind) == (
        "a cyclist and a driver on cross streets were both going straight; "
        "the driver came from the cyclist's right"
    )
    same = "cyclist going straight; car or truck going straight, same direction"
    assert movement.plain_at_corner(same) == movement.plain(same)
    # The map's list of kinds and a single crash keep the shared words; an intersection's
    # card, the table of intersections and the pop-up of several crashes drawn as one at an
    # intersection (all of them there, so a line about one intersection) swap them.
    page = (Path(movement.__file__).parent / "movement_map.html").read_text()
    assert page.count("atCorner(inWords(") == 3 and page.count("atCorner(") == 3
    assert "function likePopup(s,rs)" in page and "esc(up(atCorner(inWords(pk))))" in page
