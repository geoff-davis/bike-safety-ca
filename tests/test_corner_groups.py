"""How the crash map groups an intersection's crashes among the collision diagrams.

Crashes with the same reported movements are one drawing with a count, a busy intersection
shows only the drawings that repeat most, and an intersection waits as a numbered circle until
the zoom has room.  The rules are JavaScript in the map template, so these tests pull the
functions out of it and run them with node, on made-up crashes.  They skip where node is
missing.
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import replace
from importlib.resources import files
from typing import Any

import pytest
from test_movement_diagram import NODE, _script, bike, car, walker

from bike_safety_ca.report import movement
from bike_safety_ca.report.places import CALIFORNIA, Place

pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

GROUPING = (
    "heavy",
    "badge",
    "hurt",
    "alike",
    "drawings",
    "opensAt",
    "repeats",
    "sideBySide",
    "cornerGroups",
    "seat",
)
NO_DIRECTIONS = replace(CALIFORNIA, records=CALIFORNIA.records - {"directions"})


def _grouping(place: Place = CALIFORNIA) -> str:
    """The page's grouping functions with what they stand on; a crash is as new as its year."""
    page = movement.for_place(
        (files("bike_safety_ca.report") / "movement_map.html").read_text(), place
    )
    parts = [_script(place), "const when=r=>r.y;"]
    for name in ("DIRECTED", "FOLD"):
        parts.append(re.search(rf"^const {name}=.*$", page, re.M).group(0))  # type: ignore[union-attr]
    for name in GROUPING:
        block = re.search(
            rf"^function {name}\(.*?(?=^(?:function |const |let |//))", page, re.M | re.S
        )
        assert block is not None, name
        parts.append(block.group(0))
    return "\n".join(parts)


def _run(rows: list[dict[str, Any]], probe: str, place: Place = CALIFORNIA) -> Any:
    """``probe`` prints one JSON value about ``rs``, the made-up crashes."""
    out = subprocess.run(
        [NODE or "node", "-e", f"{_grouping(place)}\nconst rs={json.dumps(rows)};{probe}"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout)


def _crash(parties: list[dict[str, Any]], **record: Any) -> dict[str, Any]:
    row = {"p": parties, "wc": False, "wu": False, "ws": "", "sv": "4", "y": 2020, "pk": "a"}
    return {**row, "coll": "broadside", **record}


def hook(bearing: float = 0, **record: Any) -> dict[str, Any]:
    """A right hook: a car turning right across a cyclist going the same way."""
    return _crash([bike("B", bearing), car("D", bearing)], **record)


def _different(n: int) -> list[dict[str, Any]]:
    """``n`` crashes (12 at most) that are each drawn in its own way."""
    rows = []
    for b in (0, 90, 180, 270):
        rows.append(hook(b))
        rows.append(_crash([bike("B", b), car("E", (b + 180) % 360)]))
        rows.append(_crash([bike("B", b), car("B", (b + 90) % 360)]))
    return rows[:n]


SORTED = (
    "const d=drawings(rs,1,r=>!!r.pin),ix=r=>rs.indexOf(r);console.log(JSON.stringify({"
    "ds:d.ds.map(x=>x.map(ix)),folded:d.folded.map(x=>x.map(ix)),aside:d.aside.map(ix),"
    "unmet:[...d.unmet].map(ix)}));"
)


def test_crashes_with_the_same_reported_movements_are_one_drawing() -> None:
    # Three right hooks northbound, in other years and with other injuries, and one
    # eastbound.  The three are one drawing: the worst injury first, then the newest.
    rows = [hook(y=2019), hook(sv="2", y=2016), hook(y=2022), hook(90)]
    found = _run(rows, SORTED)
    assert found["ds"] == [[1, 2, 0], [3]]
    assert found["folded"] == [] and found["aside"] == []


def test_a_pedestrian_off_the_road_is_not_one_drawing_with_one_in_it() -> None:
    # The same headings and movements, drawn differently: at the street's edge, or in a lane.
    def with_walker(off_road: bool, **record: Any) -> dict[str, Any]:
        return _crash([bike("B", 0), walker("B", 0, off_road)], **record)

    rows = [with_walker(True), with_walker(False), with_walker(True, y=2012, sv="2")]
    found = _run(rows, "console.log(JSON.stringify(rs.map(alike)))")
    assert found[0] != found[1] and found[0] == found[2]
    assert _run(rows, SORTED)["ds"] == [[2, 0], [1]]


def test_a_drawing_is_the_directions_movements_kinds_and_sides() -> None:
    base = hook()
    others = [
        hook(90),  # another heading
        _crash([bike("B", 0), car("B", 0)]),  # another movement
        _crash([bike("B", 0), {**car("D", 0), "k": "motorcycle"}]),  # another kind of road user
        _crash([bike("B", 0), {**car("D", 0), "wr": True}]),  # a party on the wrong side
        hook(ws="car turning right met an oncoming cyclist"),  # wrong side suggested
    ]
    same = [hook(sv="1"), hook(y=2001), hook(pk="other words"), hook(lt="C")]
    found = _run([base, *others, *same], "console.log(JSON.stringify(rs.map(alike)))")
    assert len(set(found[: len(others) + 1])) == len(others) + 1
    assert set(found[len(others) + 1 :]) == {found[0]}
    # Who is at fault tells two rear ends apart (it decides who is drawn behind), and
    # nothing else.
    rear = [
        _crash([bike("B", 0), {**car("B", 0), "f": True}], coll="rear end"),
        _crash([{**bike("B", 0), "f": True}, car("B", 0)], coll="rear end"),
        _crash([bike("B", 0), {**car("D", 0), "f": True}]),
    ]
    found = _run([*rear, base], "console.log(JSON.stringify(rs.map(alike)))")
    assert found[0] != found[1] and found[2] == found[3]


def test_a_busy_intersection_draws_only_what_repeats() -> None:
    # Six different drawings are all drawn, repeated or not.
    six = _different(6)
    assert len(_run([*six, hook()], SORTED)["ds"]) == 6
    # A seventh, with one of them repeated: the repeated one alone is drawn.
    seven = [*_different(7), hook()]
    found = _run(seven, SORTED)
    assert found["ds"] == [[0, 7]] and sorted(i for d in found["folded"] for i in d) == [
        *range(1, 7)
    ]
    # With no repeat there is nothing to pick out: all of them are drawn.
    found = _run(_different(9), SORTED)
    assert len(found["ds"]) == 9 and found["folded"] == []
    # Five repeating drawings at most, the commonest first.
    many = [r for r in _different(8) for _ in range(2)] + [hook(), hook(90)]
    found = _run(many, SORTED)
    assert [len(d) for d in found["ds"]] == [3, 3, 2, 2, 2]
    assert [len(d) for d in found["folded"]] == [2, 2, 2]


def test_a_picked_crash_is_never_folded_away() -> None:
    rows = [*_different(7), hook()]
    rows[4]["pin"] = True  # the reader picked its pattern, or its kind
    found = _run(rows, SORTED)
    assert found["ds"] == [[0, 7], [4]]
    # Picked among drawings that do not repeat, it is still set apart from the rest.
    rows = _different(9)
    rows[2]["pin"] = True
    found = _run(rows, SORTED)
    assert found["ds"] == [[2]] and len(found["folded"]) == 8


def test_a_crash_that_cannot_be_drawn_is_set_aside() -> None:
    rows = [
        hook(),
        _crash([bike("B", None), car("D", 0)]),  # no direction for the cyclist
        _crash([car("B", 0), car("D", 0)]),  # no cyclist among the parties
        hook(fit="nomeet"),  # the reported movements do not meet
    ]
    found = _run(rows, SORTED)
    assert found["ds"] == [[0]] and found["aside"] == [1, 2, 3] and found["unmet"] == [3]


OPENS = "console.log(JSON.stringify(opensAt(rs,1)))"


@pytest.mark.parametrize(
    ("rows", "zoom"),
    [
        (_different(3), 17),
        ([*_different(2), _crash([bike("B", None), car("D", 0)])], 17),  # two and a count
        (_different(4), 18),
        ([*_different(5), _crash([bike("B", None), car("D", 0)])], 18),
        ([*_different(6), _crash([bike("B", None), car("D", 0)])], 19),
        (_different(12), 19),
        ([*_different(12), hook()], 17),  # busy, with a repeat: one drawing and a count
        ([hook() for _ in range(40)], 17),  # forty alike are one drawing
    ],
)
def test_an_intersection_opens_at_the_first_zoom_with_room(
    rows: list[dict[str, Any]], zoom: int
) -> None:
    assert _run(rows, OPENS) == zoom


def test_more_drawings_than_any_zoom_has_room_for_wait_for_the_closest() -> None:
    # Fifteen drawings, none repeated: built from twelve headings a few degrees apart.
    rows = [hook(b) for b in range(0, 360, 24)]
    assert len(_run(rows, SORTED)["ds"]) == 15
    assert _run(rows, OPENS) == 20


GROUPS = (
    "const gs=cornerGroups(rs,1,ROOM_,46,r=>!!r.pin,SHOWN_),ix=r=>rs.indexOf(r);"
    "console.log(JSON.stringify({gs:gs.map(g=>({t:g.t,n:g.n,x:g.x,y:g.y,once:g.once,"
    "rs:g.rs.map(ix)})),of:rs.map(r=>[r.g?gs.indexOf(r.g):-1,r.ox,r.oy,!!r.plan,!!r.nomeet])}));"
)


def _groups(rows: list[dict[str, Any]], room: float = 99, shown: bool = False) -> Any:
    probe = GROUPS.replace("ROOM_", str(room)).replace("SHOWN_", json.dumps(shown))
    return _run(rows, probe)


def test_an_intersection_with_room_is_its_drawings_and_a_count_of_the_rest() -> None:
    rows = [hook(), hook(), hook(90), _crash([bike("B", None), car("D", 0)]), hook(fit="nomeet")]
    found = _groups(rows)
    kinds = [(g["t"], g["n"], g["rs"]) for g in found["gs"]]
    assert kinds == [("d", 2, [0, 1]), ("d", 1, [2]), ("m", 2, [3, 4])]
    # Each crash knows its group and where its mark is: a drawing's at its crash point,
    # the count's in the middle of the intersection.
    first, second, count = found["gs"]
    assert found["of"][0][:3] == found["of"][1][:3] == [0, first["x"], first["y"]]
    assert found["of"][2][:3] == [1, second["x"], second["y"]]
    assert found["of"][3][:3] == found["of"][4][:3] == [2, 0, 0]
    assert (count["x"], count["y"], count["once"]) == (0, 0, 0)
    assert [row[3:] for row in found["of"]] == [
        [True, False],
        [True, False],
        [True, False],
        [False, False],
        [False, True],
    ]


def test_an_intersection_without_room_is_one_numbered_circle() -> None:
    rows = _different(4)
    found = _groups(rows, room=3)
    assert [(g["t"], g["n"]) for g in found["gs"]] == [("c", 4)]
    assert all(row[:3] == [0, 0, 0] for row in found["of"])
    assert [g["t"] for g in _groups(rows, room=4)["gs"]] == ["d"] * 4
    # The count of the crashes not drawn takes a place too.
    rows = [*_different(3), _crash([bike("B", None), car("D", 0)])]
    assert [g["t"] for g in _groups(rows, room=3)["gs"]] == ["c"]
    assert [g["t"] for g in _groups(rows, room=4)["gs"]] == ["d", "d", "d", "m"]


def test_the_folded_drawings_are_counted_and_shown_faint_when_asked() -> None:
    rows = [*_different(7), hook()]
    found = _groups(rows)
    assert [(g["t"], g["n"]) for g in found["gs"]] == [("d", 2), ("m", 6)]
    assert found["gs"][1]["once"] == 6
    # Asked for, each folded drawing is drawn at its own crash point, and its crash's
    # pop-up opens there; the crash still belongs to the count.
    shown = _groups(rows, shown=True)
    assert [g["t"] for g in shown["gs"]] == ["d", "m", *["f"] * 6]
    for g in shown["gs"][2:]:
        (i,) = g["rs"]
        assert shown["of"][i][:3] == [1, g["x"], g["y"]]
    assert any((g["x"], g["y"]) != (0, 0) for g in shown["gs"][2:])


def test_drawings_that_would_lie_on_one_another_are_set_side_by_side() -> None:
    # A right hook and the same paths with a motorcycle: two drawings at one crash point.
    alone = _groups([hook()])["gs"][0]
    both = _groups([hook(), hook(), _crash([bike("B", 0), {**car("D", 0), "k": "motorcycle"}])])
    two, one = both["gs"]
    assert (two["n"], one["n"]) == (2, 1)
    apart = ((two["x"] - one["x"]) ** 2 + (two["y"] - one["y"]) ** 2) ** 0.5
    assert apart >= 12  # the dots do not touch (6 and about 8.4 pixels, and 2 between)
    # The drawing of fewer crashes gives way more; one with no other is at its crash point.
    moved = [((g["x"] - alone["x"]) ** 2 + (g["y"] - alone["y"]) ** 2) ** 0.5 for g in (two, one)]
    assert moved[0] < moved[1]
    point = (
        "const q=plan(rs[0],1,false);console.log(JSON.stringify([Math.round(q.x),Math.round(q.y)]))"
    )
    assert _run([hook()], point) == [alone["x"], alone["y"]]


def test_the_count_in_the_middle_keeps_its_place() -> None:
    # A drawing whose dot would lie on the count moves; the count does not.
    rows = [_crash([bike("B", 0), car("B", 90)]), _crash([bike("B", None), car("D", 0)])]
    found = _groups(rows)
    drawing, count = found["gs"]
    assert (count["x"], count["y"]) == (0, 0)
    assert (drawing["x"] ** 2 + drawing["y"] ** 2) ** 0.5 >= 12


def test_a_map_with_no_directions_counts_the_crashes_and_what_repeats() -> None:
    kinds = ["left", "left", "left", "right", "right", "other", "", ""]
    rows = [_crash([bike("B", None), car("D", None)], pk=kind) for kind in kinds]
    probe = (
        "const gs=cornerGroups(rs,1,99,46,()=>false,false);"
        "console.log(JSON.stringify(gs.map(g=>[g.t,g.n,g.says])))"
    )
    found = _run(rows, probe, NO_DIRECTIONS)
    assert found == [["c", 8, {"c": [["left", 3], ["right", 2]], "rest": 3}]]
    # One crash keeps its own dot.
    assert _run(rows[:1], probe, NO_DIRECTIONS) == []
    # Three kinds at most are written, the commonest first.
    many = [k for k, n in (("a", 2), ("b", 5), ("c", 3), ("d", 4)) for _ in range(n)]
    rows = [_crash([bike("B", None), car("D", None)], pk=kind) for kind in many]
    assert _run(rows, probe, NO_DIRECTIONS)[0][2] == {
        "c": [["b", 5], ["d", 4], ["c", 3]],
        "rest": 2,
    }
    # A map with directions draws them and writes nothing.
    assert _run([hook(), hook()], probe)[0][2] is None


SEATED = "seat(rs,TAKEN_);console.log(JSON.stringify(rs.map(c=>c.at)))"


def test_an_intersection_s_lines_are_written_where_they_cover_nothing() -> None:
    def corner(si: int, x: float, n: int) -> dict[str, Any]:
        return {"si": si, "x": x, "y": 0, "r": 10, "w": 100, "h": 32, "n": n}

    def seated(corners: list[dict[str, Any]], taken: list[list[int]]) -> Any:
        return _run(corners, SEATED.replace("TAKEN_", json.dumps(taken)))

    # To the right of the circle, clear of it.
    assert seated([corner(1, 0, 2)], []) == [{"dx": 15, "dy": -16}]
    # Something in the way there: to the left, then below, then above; then not at all.
    right, left, below = [20, -5, 60, 5], [-60, -5, -20, 5], [-5, 20, 5, 40]
    assert seated([corner(1, 0, 2)], [right]) == [{"dx": -115, "dy": -16}]
    assert seated([corner(1, 0, 2)], [right, left]) == [{"dx": -50, "dy": 15}]
    assert seated([corner(1, 0, 2)], [right, left, below]) == [{"dx": -50, "dy": -47}]
    assert seated([corner(1, 0, 2)], [right, left, below, [-5, -40, 5, -20]]) == [None]
    # The busier intersection chooses first, and the other's lines keep off its lines.
    found = seated([corner(1, 0, 2), corner(2, 60, 9)], [])
    assert found == [{"dx": -115, "dy": -16}, {"dx": 15, "dy": -16}]
