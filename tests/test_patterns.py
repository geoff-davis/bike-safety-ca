"""What is said of a whole city beside the others. Every crash here is made up."""

from pathlib import Path
from typing import Any

import pytest

from bike_safety_ca.report import codes, keys, walking
from bike_safety_ca.site import patterns, violations
from bike_safety_ca.site.patterns import City, Counts

RIDER, CAR, WALKER = codes.BICYCLE, codes.CAR, codes.PEDESTRIAN
TURN = (codes.CAUSES["08"], violations.DRIVER)


def _crash(move: str = "left turn", fault: str = CAR, who: str = RIDER, **given: Any) -> dict[str, Any]:  # fmt: skip
    parties = [{"k": who, "f": fault == who}, {"k": CAR, "f": fault == CAR, "m": keys.MOVEMENT[move]}]  # fmt: skip
    return {"la": 1, "p": parties, "cause": TURN[0], "sv": "3", "lt": "A", **given}


def _counts(key: Any, has: int, total: int = 100) -> Counts:
    found = Counts()
    found.has[key] = has
    for of in ("moving", "light", "driver", "all", "involved"):
        found.of[of] = total
    return found


def _city(key: Any, has: int, total: int = 100) -> City:
    return City(_counts(key, has, total), _counts(key, has, total))


def test_a_driver_s_turn_is_counted_with_one_driver_and_one_person() -> None:
    three = _crash()
    three["p"].append({"k": CAR, "f": False, "m": keys.MOVEMENT["straight"]})
    unsaid = _crash()
    unsaid["p"][1]["m"] = keys.NOT_STATED
    found = patterns.count([_crash(), _crash("right turn"), three, unsaid], walking=False)
    assert (found.of["driver"], found.of["moving"]) == (4, 2)
    assert (found.has["left"], found.has["right"], found.has[TURN]) == (1, 1, 4)


def test_going_straight_and_dark_are_of_the_worst_crashes() -> None:
    rows = [_crash("straight", sv="1", lt="C"), _crash("straight", sv="2"), _crash("straight", lt="C")]  # fmt: skip
    found = patterns.city(rows, walking=False)
    assert (found.of("straight").has["straight"], found.of("straight").of["moving"]) == (2, 2)
    assert (found.of("dark").has["dark"], found.of("dark").of["light"]) == (1, 2)
    assert (found.all.has["straight"], found.of("left")) == (3, found.all)


def test_a_walking_map_says_the_movement_in_the_crash_s_kind() -> None:
    rows = [_crash(who=WALKER, coll=f"{w}; in a crosswalk") for w in
            ("driver turning left", "driver going straight", "driver making another or unstated movement",
             walking.DRIVER["stopped"], walking.DRIVER["backing"])]  # fmt: skip
    found = patterns.count(rows, walking=True)
    assert (found.has["left"], found.of["moving"]) == (1, 4)
    assert not patterns.count([_crash(who=WALKER, fault=WALKER)], walking=True).has[TURN[0], violations.CYCLIST]  # fmt: skip


def test_crashes_outside_the_city_or_with_no_motor_vehicle() -> None:
    alone = {**_crash(), "p": [{"k": RIDER, "f": True}], "lt": "C"}
    parked = {**_crash("parked", fault=RIDER), "lt": "C"}  # nobody driving it
    nobody = {**_crash(), "p": []}  # not on record, so not said to be without a driver
    rows = [_crash(la=0), _crash(eg=True), alone, parked, nobody, _crash()]
    found = patterns.count(rows, walking=False)
    assert (found.of["all"], found.of["driver"]) == (4, 1)
    assert (found.has["no driver"], found.of["involved"]) == (2, 3)
    assert (found.has["dark"], found.of["light"]) == (2, 4)  # with a driver or not


def test_typical_is_the_median_of_enough_cities_with_enough_crashes() -> None:
    cities = [_counts("left", n) for n in (10, 20, 30, 40, 90)]
    assert patterns.typical(cities, "left") == 0.30
    assert patterns.typical([*cities, _counts("left", 19, 19)], "left") == 0.30  # too few
    assert patterns.typical(cities[:4], "left") is None


@pytest.mark.parametrize(
    ("has", "total", "usual", "is_said"),
    [
        (45, 100, 29, True),
        (40, 100, 29, False),  # by luck more than one time in a thousand
        (9, 20, 5, False),  # too few crashes
        (340, 1000, 29, False),  # a fifth more is not enough to matter
        (70, 1000, 3, False),  # nor four points
        (10, 100, 45, False),  # lower than typical
        (250, 1000, 20, True),  # exactly five points and a quarter more
    ],
)
def test_a_line_needs_enough_crashes_no_luck_and_a_gap_that_matters(
    has: int, total: int, usual: int, is_said: bool
) -> None:
    found = patterns.find(_city("left", has, total), [_city("left", usual)] * 6, "left")
    assert found is not None and patterns.over(found) is is_said


def _site(**odd: City) -> dict[str, dict[bool, City]]:
    cities = {f"c{n}": {False: _city("left", 20), True: _city("left", 20)} for n in range(6)}
    return cities | {name: {False: city, True: _city("left", 20)} for name, city in odd.items()}


def _more(known: int = 90, has: int = 38) -> dict[str, Any]:
    run = {"has": 18, "total": 100}
    age = {"has": 18, "known": known, "matched": known, "drivers": 100, "usual": 0.1}
    mode = {"hit_run": run, "hit_run_serious": {"has": 1, "total": 6}, "older": age}
    here = {**mode, "hit_run": {"has": has, "total": 100}}
    return {f"c{n}": {"bike": mode, "walk": mode} for n in range(6)} | {
        "here": {"bike": here, "walk": here}
    }


def test_the_report_sets_a_city_beside_a_typical_one() -> None:
    said = patterns.report(_site(here=_city("left", 60)), _more(), "here", "Here")
    left = '<th scope="row">Driver turning left</th><td class="n">60% <small>(60 of 100)</small></td><td class="n">20%</td>'  # fmt: skip
    assert left in said
    run = '<th scope="row">Hit-and-run</th><td class="n">38% <small>(38 of 100)</small></td><td class="n">18%</td><td class="n">–</td><td class="n">–</td>'  # fmt: skip
    assert said.count(run) == 2  # too few serious ones to say
    assert "20% of the drivers in bike crashes (18 of 90), against 10%" in said


def test_each_compared_table_scrolls_in_a_box_of_its_own_and_prints_whole() -> None:
    """The five columns are wider than a phone, so the box scrolls and the page does not."""
    said = patterns.report(_site(here=_city("left", 60)), {}, "here", "Here")
    assert said.count('<table class="compared">') == 2
    assert said.count('<div class="wide"><table class="compared">') == 2
    assert said.count("</table></div>") == 2
    css = (Path(patterns.__file__).parent / "style.css").read_text()
    assert "\n.wide { overflow-x: auto; }" in css
    assert "@media print { .report .city-compared .wide { overflow: visible; } }" in css


def test_older_drivers_are_said_only_where_most_ages_are_on_record() -> None:
    assert patterns.older(_more(known=74), "here", "Here") == ""
    assert patterns.older(_more(known=75), "here", "Here") != ""
    assert patterns.older({}, "here", "Here") == ""


def test_the_report_lists_the_three_commonest_violations_of_each_side() -> None:
    here = _city("left", 60)
    keys_ = [k for k in violations.WORDS if k[1] == violations.DRIVER][:4]
    for n, key in enumerate(keys_):
        here.all.has[key] = 10 + n
    said = patterns.report(_site(here=here), {}, "here", "Here")
    assert said.count("Violation: ") == 3
    assert violations.WORDS[keys_[0]] not in said and "Hit-and-run" not in said
