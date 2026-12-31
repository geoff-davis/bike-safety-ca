"""What could help in a city: which patterns are said, in what order, and the words. Every
crash here is made up."""

import re
from typing import Any

from bike_safety_ca.report import codes, movement
from bike_safety_ca.site import patterns, violations, what_helps
from bike_safety_ca.site.patterns import City, Counts, Key

DOOR = (codes.DOOR, violations.DRIVER)
TURN = (codes.CAUSES["08"], violations.DRIVER)
YIELD = (codes.CAUSES["10"], violations.DRIVER)
WRONG = (codes.CAUSES["05"], violations.CYCLIST)


def _city(all: dict[Key, int], bad: dict[Key, int] | None = None) -> City:
    held = []
    for has in (all, bad or {}):
        counts = Counts()
        counts.has.update(has)
        for of in ("moving", "light", "driver", "all", "involved"):
            counts.of[of] = 100
        held.append(counts)
    return City(*held)


def _cities(here: City, usual: City, walking: bool = False) -> dict[str, dict[bool, City]]:
    return {f"c{n}": {walking: usual} for n in range(6)} | {"here": {walking: here}}


def _keys(here: City, usual: City, walking: bool = False) -> list[Key]:
    return [x.found.key for x in what_helps.choose(_cities(here, usual, walking), "here", walking)]


def test_the_pattern_in_the_most_serious_crashes_is_first_and_ties_go_to_the_most_crashes() -> None:
    usual = _city({DOOR: 3, "right": 20, WRONG: 5})
    here = _city({DOOR: 20, "right": 50, WRONG: 25}, {DOOR: 9, "right": 4, WRONG: 4})
    assert _keys(here, usual) == [DOOR, "right", WRONG]


def test_a_large_part_of_the_crashes_is_said_where_it_is_typical_too() -> None:
    same = _city({"turn": 46}, {"dark": 40, "straight": 39})
    assert _keys(same, same, walking=True) == ["dark", "turn"]
    # A violation as common everywhere is not: the lines on how drivers moved answer it.
    same = _city({YIELD: 60}, {YIELD: 50})
    assert _keys(same, same, walking=True) == []


def test_what_sets_a_city_apart_comes_before_what_is_only_common() -> None:
    usual = _city({DOOR: 3, WRONG: 5}, {"dark": 45, "straight": 50})
    here = _city({DOOR: 20, WRONG: 25}, {"dark": 45, "straight": 50, DOOR: 1, WRONG: 2})
    assert _keys(here, usual) == [WRONG, DOOR, "straight"]


def test_patterns_with_one_answer_make_one_line() -> None:
    usual = _city({"right": 20, "turn": 40, TURN: 10})
    assert _keys(_city({"right": 50, "turn": 60, TURN: 40}), usual) == ["right"]
    assert _keys(_city({"right": 20, "turn": 45, TURN: 40}), usual) == [TURN]
    assert _keys(_city({"left": 60, "turn": 70}), _city({"left": 20, "turn": 40})) == ["left"]


def test_a_large_part_of_few_crashes_is_said_from_the_same_share() -> None:
    few = _city({"right": 8, "turn": 8}, {"dark": 9})
    for counts in few:
        counts.of["moving"] = counts.of["light"] = 20
    assert _keys(few, few) == ["dark", "right"]
    few.all.has["right"] = few.all.has["turn"] = 7
    assert _keys(few, few) == ["dark"]


def test_a_violation_that_sets_the_city_apart_is_kept_over_typical_right_turns() -> None:
    usual = _city({"right": 40, "turn": 40, TURN: 5})
    assert _keys(_city({"right": 40, "turn": 40, TURN: 30}), usual) == [TURN]
    # Both set it apart, or neither: right turns say it.
    assert _keys(_city({"right": 70, "turn": 70, TURN: 30}), usual) == ["right"]
    assert _keys(usual, usual) == ["right"]


def test_the_action_comes_first_and_the_evidence_after() -> None:
    here = _city({WRONG: 30, "right": 41}, {"dark": 57})
    usual = _city({WRONG: 10, "right": 20}, {"dark": 57})
    said = what_helps.section(_cities(here, usual), "here", "A & B")
    assert said.count("<h2") == 1 and "What could help in A &amp; B</h2>" in said
    assert (
        "<li><strong>Separate cyclists from right-turning drivers.</strong> A driver was turning"
        " right in 41% of bike crashes. In a typical city here it is 20%. (<a href=" in said
    )
    assert (
        "It was dark in 57 of the 100 bike crashes that killed or seriously hurt someone (57%)."
        " (<a href="
    ) in said
    assert "No figure for a typical city means the pattern is common here" in said
    assert "Police recorded the cyclist riding on the wrong side of the road in 30%" in said
    assert "Riding on the wrong side can point to streets without a safe bike lane" in said
    assert "the police officer’s judgment" in said and "other 6 cities" in said
    assert "Walking" not in said
    # The addresses of the two sections it replaced still lead to it.
    assert 'id="patterns"' in said and 'id="kinds"' in said


def test_another_citys_figure_is_given_only_where_the_pattern_stands_out() -> None:
    def said(here: patterns.City, usual: patterns.City) -> dict[Any, str]:
        lines = what_helps.choose(_cities(here, usual, True), "here", True)
        return {x.found.key: x.evidence(True) for x in lines}

    # Under the typical share, over it but not clearly, and the same: none is compared.
    here = _city({"turn": 45}, {"straight": 62, "dark": 50})
    usual = _city({"turn": 50}, {"straight": 60, "dark": 50})
    assert said(here, usual) == {
        "straight": "A driver was going straight in 62 of the 100 pedestrian crashes that killed"
        " or seriously hurt someone (62%).",
        "dark": "It was dark in 50 of the 100 pedestrian crashes that killed or seriously hurt"
        " someone (50%).",
        "turn": "A driver was turning left or right in 45% of pedestrian crashes (45 of the 100).",
    }
    # A report that does not say is in neither figure, and the line says so.
    for counts in here:
        counts.of["all"] = 103
    assert said(here, usual) == {
        "straight": "A driver was going straight in 62 of the 100 pedestrian crashes that killed"
        " or seriously hurt someone (62%), where the report says how the driver was moving.",
        "dark": "It was dark in 50 of the 100 pedestrian crashes that killed or seriously hurt"
        " someone (50%), where the report says how light it was.",
        "turn": "A driver was turning left or right in 45% of pedestrian crashes (45 of the 100"
        " where the report says how the driver was moving).",
    }
    # Clearly more common than elsewhere: compared, and "most" only over half.
    here = _city({"turn": 80}, {"straight": 90, "dark": 50})
    usual = _city({"turn": 40}, {"straight": 50, "dark": 20})
    assert said(here, usual) == {
        "straight": "A driver was going straight in most of the pedestrian crashes that killed or"
        " seriously hurt someone (90%). In a typical city here it is 50%.",
        "dark": "It was dark in 50% of the pedestrian crashes that killed or seriously hurt"
        " someone. In a typical city here it is 20%.",
        "turn": "A driver was turning left or right in 80% of pedestrian crashes. In a typical"
        " city here it is 40%.",
    }
    # With every line compared, the fold has no word on lines that are not.
    assert "A line with no figure" not in what_helps.section(
        _cities(here, usual, True), "here", "Here"
    )


def test_no_section_with_nothing_to_say() -> None:
    dull = _city({"left": 20}, {"dark": 20})
    assert what_helps.section(_cities(dull, dull), "here", "Here") == ""
    assert what_helps.section({}, "here", "Here") == ""


def test_every_pattern_said_of_a_city_has_one_answer() -> None:
    for ways in (what_helps.BIKING, what_helps.WALKING):
        keys = [key for way in ways for key in way.keys]
        assert len(keys) == len(set(keys))
        assert {"left", "right", "turn", "straight", "dark"} <= set(keys)
        told = [key for key in keys if isinstance(key, tuple)]
        assert set(told) <= set(violations.WORDS)
    biking = {key for way in what_helps.BIKING for key in way.keys}
    assert set(violations.WORDS) - biking == {YIELD}  # not compared in bike crashes


def _at(*kinds: str) -> list[dict[str, Any]]:
    return [{"pk": kind} for kind in kinds]


def test_an_intersection_is_counted_as_its_own_page_counts() -> None:
    left = "cyclist going straight; car or truck left turn"
    # A crash whose movements make no kind of their own still has one on record.
    rows = _at(left, left, left, "cyclist movement not stated; car or truck right turn")
    said = what_helps.corner("First / Birch", "x.html", "car or truck left turn", rows)
    assert said is not None and (said.has, said.known) == (3, 4)
    assert said.evidence() == (
        "A driver was turning left in 3 of the 4 bike crashes with a movement on record."
    )
    page = what_helps.section({}, "here", "Here", [said])
    assert "One intersection with a pattern of its own" in page and "How we compare" not in page
    assert '<a href="x.html">First / Birch</a>.</strong> A driver was turning left' in page
    assert "2 intersections with a pattern of their own" in what_helps.section(
        {}, "here", "Here", [said, said]
    )


def test_falls_point_to_the_pavement_and_a_kind_with_no_answer_is_not_said() -> None:
    fell = "cyclist going straight; no other party"
    said = what_helps.corner("A / B", "x", movement.ALONE_SHARED, _at(fell, fell))
    assert said is not None and "rail tracks" in said.look
    assert said.evidence() == "No other person or vehicle was involved in all 2 bike crashes."
    assert what_helps.corner("A / B", "x", "car or truck parked", _at(fell)) is None
    assert patterns.WHO[False] == "bike"


RIGHT_TURN = "car or truck right turn"
TURNED = f"cyclist going straight; {RIGHT_TURN}, same direction"


def _said() -> tuple[dict[str, dict[bool, City]], str, str]:
    here = _city({"right": 40, "dark": 45, DOOR: 30}, {"right": 20, "dark": 45, DOOR: 5})
    usual = _city({"right": 10, "dark": 20, DOOR: 5}, {"right": 5, "dark": 20, DOOR: 1})
    return _cities(here, usual), "here", "Here"


def test_a_report_says_what_the_city_s_page_says_and_points_to_its_table() -> None:
    corner = what_helps.corner("Elm / Main", "https://x.org/elm", RIGHT_TURN, _at(*[TURNED] * 6))
    assert corner is not None
    page = what_helps.section(*_said(), [corner])
    corner = corner._replace(at=(37.1, -122.1))
    places: dict[what_helps.Place, str] = {("Elm / Main", (37.1, -122.1)): "3"}
    staff = what_helps.report(*_said(), [corner], places, table=True)
    # Another of the same name, somewhere else, is not the place listed (RH-02).
    other = corner._replace(at=(37.2, -122.2))
    assert what_helps.report(*_said(), [corner, other], places).count("(place 3)") == 1
    lines = re.findall(r"<li>.*?</li>", page.split("<details")[0].replace("’", "'"))
    assert len(lines) == 4
    assert lines == re.findall(r"<li>.*?</li>", staff.replace(" (place 3)", ""))
    assert '<a href="https://x.org/elm">Elm / Main</a> (place 3).' in staff
    table = patterns.report(_said()[0], {}, "here", "Here")
    assert f'href="#{patterns.TABLE}"' in staff and f'id="{patterns.TABLE}"' in table
    # The residents' report has no table to point to.
    own = what_helps.report(*_said(), [corner], residents=True)
    # Nor has a report without one, such as of the first few cities (RH-03).
    assert patterns.TABLE not in what_helps.report(*_said(), [corner])
    assert what_helps.LEAD_RESIDENTS in own and patterns.TABLE not in own
    assert "’" not in staff + own


def test_the_briefing_has_the_first_line_of_each_way_of_getting_about() -> None:
    said = what_helps.briefing(*_said())
    first = what_helps.choose(*_said()[:2], False)[0]
    assert said.count("<li>") == 1 and "<strong>Biking: " in said
    assert first.action[1:] in said and "safercorners.org" in said
    # A line common everywhere has no typical city's figure, so what one is goes unsaid.
    common = what_helps.briefing(
        _cities(_city({"right": 45}), _city({"right": 45})), "here", "Here"
    )
    assert "<strong>Biking: " in common and "typical city" not in common


def test_a_biking_report_has_biking_first_whatever_leads_the_page() -> None:
    cities, *_ = _said()
    both = {id: {False: ways[False], True: ways[False]} for id, ways in cities.items()}
    page = what_helps.section(both, "here", "Here", walking_first=True)
    assert page.index("<h3>Walking") < page.index("<h3>Biking")
    for said in (
        what_helps.report(both, "here", "Here"),
        what_helps.briefing(both, "here", "Here"),
    ):
        assert -1 < said.index("Biking") < said.index("Walking")


def test_no_section_in_a_report_with_nothing_to_say() -> None:
    same = _city({"right": 10})
    held = (_cities(same, same), "here", "Here")
    assert what_helps.report(*held) == what_helps.briefing(*held) == ""


def test_an_intersection_s_total_is_of_the_crashes_it_names() -> None:
    fell = "cyclist going straight; no other party"
    # Two cyclists are on record, though their crash makes no pattern.
    two = {"pk": "", "p": [{"k": codes.BICYCLE}, {"k": codes.BICYCLE}]}
    said = what_helps.corner("A / B", "x", movement.ALONE_SHARED, [*_at(*[fell] * 4), two])
    assert said is not None and said.evidence() == (
        "No other person or vehicle was involved in 4 of the 5 bike crashes."
    )
    crossed = "cyclist going straight; car or truck going straight, from the cyclist's right"
    unsaid = "cyclist going straight; car or truck going straight, direction not stated"
    kind, rows = "car or truck going straight, crossing", _at(*[crossed] * 4, unsaid)
    said = what_helps.corner("A / B", "x", kind, rows)
    assert said is not None and said.evidence() == (
        "A driver went straight through from the cross street in all 4 bike crashes where the"
        " report shows whether one did."
    )
    # A turn or a stop shows it, with a direction on record or not.
    known = "cyclist going straight; car or truck left turn, from the cyclist's left"
    turned = "cyclist going straight; car or truck left turn, direction not stated"
    stood = "cyclist going straight; car or truck stopped, direction not stated"
    said = what_helps.corner("A / B", "x", kind, [*rows, *_at(turned, stood, known)])
    assert said is not None and said.evidence() == (
        "A driver went straight through from the cross street in 4 of the 7 bike crashes where the"
        " report shows whether one did."
    )
