"""Where the crash movement map puts a crash in its collision diagram (made-up movements).

The placement code is JavaScript in the map template, so these tests pull the
functions out of it and run them with node.  They skip where node is missing.
"""

from __future__ import annotations

import dataclasses
import itertools
import json
import math
import re
import shutil
import subprocess
from importlib.resources import files

import pytest

from bike_safety_ca.report import diagram, keys, movement
from bike_safety_ca.report.places import CALIFORNIA, RECORDS, Place

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

FUNCTIONS = (
    "legs",
    "half",
    "lane",
    "against",
    "offset",
    "route",
    "cut",
    "meet",
    "rearer",
    "short",
    "trail",
    "plan",
    "fit",
    "side",
    "counted",
    "street",
)


def _script(place: Place = CALIFORNIA) -> str:
    page = movement.for_place(
        (files("bike_safety_ca.report") / "movement_map.html").read_text(), place
    )
    parts = [re.search(r"^const TURN=.*$", page, re.M).group(0)]  # type: ignore[union-attr]
    parts.append(re.search(r"^const KERB=.*$", page, re.M).group(0))  # type: ignore[union-attr]
    parts.append(re.search(r"^const SOLO=.*$", page, re.M).group(0))  # type: ignore[union-attr]
    parts.append(re.search(r"^const ROAD=.*$", page, re.M).group(0))  # type: ignore[union-attr]
    names = [*FUNCTIONS, *(["planRight"] if place.drives_on_left else [])]
    if "directions" in place.records:
        names += ["onto", "onward"]
    for name in names:
        start = page.index(f"\nfunction {name}(") + 1
        end = page.index("\nfunction ", start)
        parts.append(page[start:end])
    return "\n".join(["const scale=()=>1,SITE={},inWords=k=>k;", *parts])


def _place(parties: list[dict], script: str = "", **record: object) -> dict:
    """The plan for one crash: ``fit`` is fits, against or nomeet."""
    crash = {"p": parties, "wc": False, "ws": "", **record}
    probe = (
        f"const r={json.dumps(crash)},q=plan(r);"
        "console.log(JSON.stringify(q.nomeet?{fit:'nomeet'}:"
        "{fit:q.inferred?'against':'fits',x:q.x,y:q.y}));"
    )
    out = subprocess.run(
        [NODE or "node", "-e", (script or _script()) + "\n" + probe],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(out.stdout)


def bike(move: str, bearing: float | None) -> dict:
    return {"k": "bicycle", "m": move, "b": bearing}


def car(move: str, bearing: float | None) -> dict:
    return {"k": "car or truck", "m": move, "b": bearing}


def walker(move: str, bearing: float | None, off_road: bool = False) -> dict:
    """A pedestrian; ``off_road``: the record says they were not in the road."""
    entry = {"k": "pedestrian", "m": move, "b": bearing}
    return {**entry, "e": True} if off_road else entry


def test_right_hook_meets_with_both_keeping_right():
    assert _place([bike("B", 0), car("D", 0)])["fit"] == "fits"


def test_right_turn_onto_the_cyclists_street_puts_the_cyclist_against_traffic():
    # Car westbound turning right (north); cyclist southbound.  Keeping right the
    # car turns into the far lanes and the paths never cross.
    placed = _place([bike("B", 180), car("D", 270)])
    assert placed["fit"] == "against"
    assert placed["x"] > 0 > placed["y"]  # the north-east corner, where the car turns


def test_cyclist_already_coded_wrong_side_is_not_inferred():
    assert _place([{**bike("B", 180), "wr": True}, car("D", 270)], wc=True)["fit"] == "fits"


def test_side_by_side_paths_meet():
    assert _place([bike("B", 90), car("B", 90)])["fit"] == "fits"


def test_head_on_puts_the_cyclist_against_traffic():
    assert _place([bike("B", 0), car("B", 180)])["fit"] == "against"


def test_movements_that_never_meet_get_no_crash_point():
    # Cyclist eastbound past a car stopped on the north approach, facing south.
    assert _place([bike("B", 90), car("A", 180)]) == {"fit": "nomeet"}


def test_cyclist_alone_stops_on_the_approach():
    assert _place([bike("B", 90)])["fit"] == "fits"


def test_a_narrow_street_puts_the_crash_near_its_centre():
    # Right hook on a residential corner (half widths 5.8 m) and on the default 10 m.
    narrow = [[0, 5.8], [90, 5.8], [180, 5.8], [270, 5.8]]
    near = _place([bike("B", 0), car("D", 0)], w=narrow)
    far = _place([bike("B", 0), car("D", 0)])
    assert near["fit"] == far["fit"] == "fits"
    assert abs(near["x"]) < 5 < abs(far["x"])  # metres east of the centre line


def test_side_by_side_on_a_wide_road_meets():
    # Cyclist changing lanes beside a car on a six-lane road: different lanes, same half.
    wide = [[0, 11.9], [90, 5.8], [180, 11.9], [270, 5.8]]
    assert _place([bike("J", 0), car("B", 0)], w=wide)["fit"] == "fits"


def test_a_wide_left_turn_beside_the_cyclist_meets():
    # Car turns left onto the cyclist's street and ends up beside them.
    assert _place([bike("B", 270), car("E", 0)])["fit"] == "fits"


def test_a_stopped_car_on_the_cross_street_is_not_side_by_side():
    # Close-ish on a wide road, but at right angles: no crash point made up.
    wide = [[0, 11.9], [90, 11.9], [180, 11.9], [270, 11.9]]
    assert _place([bike("B", 90), car("A", 180)], w=wide) == {"fit": "nomeet"}


def test_a_party_that_never_meets_does_not_hide_one_that_crosses():
    # A car stopped on the north approach, and a northbound car that crosses the cyclist.
    assert _place([bike("B", 90), car("A", 180), car("B", 0)])["fit"] == "fits"


def test_head_on_on_a_narrow_road_is_not_side_by_side():
    narrow = [[0, 3.8], [90, 3.8], [180, 3.8], [270, 3.8]]
    assert _place([bike("B", 0), car("B", 180)], w=narrow)["fit"] == "against"


def test_a_turn_leaves_along_the_real_street_at_a_skewed_corner():
    skewed = [[0, 5.8], [70, 5.8], [180, 5.8], [250, 5.8]]
    probe = (
        f"const W={json.dumps(skewed)},p={json.dumps(car('D', 0))},A=route(p,lane(p.k,p.m,5.8),1,W),"
        "[a,b]=A.slice(-2);console.log(JSON.stringify((Math.atan2(b[0]-a[0],a[1]-b[1])*180/Math.PI+360)%360));"
    )
    out = subprocess.run(
        [NODE or "node", "-e", _script() + "\n" + probe], capture_output=True, text=True, check=True
    )
    assert json.loads(out.stdout) == pytest.approx(70, abs=0.5)


def test_drawn_cyclist_keeps_a_gap_and_the_sorting_is_kept():
    crash = {"p": [bike("B", 0), car("D", 0)], "wc": False, "ws": ""}
    probe = (
        f"const r={json.dumps(crash)},bk=r.p[0],sorted=plan(r,2),drawn=plan(r,2,false);"
        "console.log(JSON.stringify([drawn.paths.get(bk)[0][0]-sorted.paths.get(bk)[0][0],drawn.inferred]));"
    )
    out = subprocess.run(
        [NODE or "node", "-e", _script() + "\n" + probe], capture_output=True, text=True, check=True
    )
    assert json.loads(out.stdout) == [pytest.approx(4), False]


@pytest.mark.parametrize("move", ["B", "E"])
def test_same_way_traffic_is_drawn_just_beside_the_cyclist(move):
    crash = {"p": [bike(move, 0), car(move, 0)], "wc": False, "ws": ""}
    probe = (
        f"const r={json.dumps(crash)},q=plan(r,4,false),[b,c]=r.p.map(p=>q.paths.get(p)[0][0]);"
        "console.log(JSON.stringify(b-c));"
    )
    out = subprocess.run(
        [NODE or "node", "-e", _script() + "\n" + probe], capture_output=True, text=True, check=True
    )
    assert json.loads(out.stdout) == pytest.approx(9)  # BESIDE + GAP pixels, not lanes apart


@pytest.mark.parametrize("zoom", [1, 2, 4, 8])
@pytest.mark.parametrize("half", [5.8, 10, 14])
def test_a_parked_car_is_drawn_between_the_cyclist_and_the_kerb(zoom, half):
    crash = {"p": [bike("B", 0), car("O", 0)], "wc": False, "ws": "", "w": [[0, half], [180, half]]}
    probe = (
        f"const r={json.dumps(crash)},q=plan(r,{zoom},false);"
        "console.log(JSON.stringify(r.p.map(p=>q.paths.get(p)[0][0])));"
    )
    out = subprocess.run(
        [NODE or "node", "-e", _script() + "\n" + probe], capture_output=True, text=True, check=True
    )
    cyclist, door = json.loads(out.stdout)
    assert door - cyclist >= 9 - 1e-6  # BESIDE + GAP pixels, as between any two going the same way


@pytest.mark.parametrize("street", [0, 15, 90, 217, 285])
@pytest.mark.parametrize("skew", [0, 10, -10, 20, 30, -30, 150, 170, 180, 190, 205, 210])
def test_a_parked_car_clears_the_cyclist_where_the_street_bends(street, skew):
    # PAC-01: the street bends, so the two headings are not along one line.  Whichever side
    # the cyclist is drawn on, a car parked on it ends beyond them, seen from their heading.
    # PAC-02: up to and with 30 degrees, on every bearing.
    parked = car("O", (street + skew) % 360)
    legs = [[(street + 180) % 360, 10], [(street + skew + 180) % 360, 10]]
    crash = {"p": [bike("B", street), parked], "wc": False, "ws": "", "w": legs}
    against = 90 < skew < 270
    probe = (
        f"const r={json.dumps(crash)},was=plan(r),out=[was.nomeet?null:was.inferred];"
        f"for(const k of [1,4.2,8]){{const q=plan(r,k,{json.dumps(against)}),[b,c]=r.p.map(p=>q.paths.get(p)),"
        "e=b[b.length-1],a=c[c.length-1];out.push([a[0]-e[0],a[1]-e[1]]);}"
        "console.log(JSON.stringify(out));"
    )
    out = subprocess.run(
        [NODE or "node", "-e", _script() + "\n" + probe], capture_output=True, text=True, check=True
    )
    inferred, *gaps = json.loads(out.stdout)
    if skew not in (
        30,
        -30,
        150,
        210,
    ):  # there the sorting, which the drawing leaves alone, may go either way
        assert inferred is against
    across = math.radians(street)
    for x, y in gaps:
        beyond = (x * math.cos(across) + y * math.sin(across)) * (-1 if against else 1)
        assert beyond >= 9 - 1e-6


def test_drawn_spacing_is_kept_through_a_turn():
    # Default 10 m half widths at 4 px a metre: the cyclist at 8.5 m + GAP, the car beside it.
    probe = (
        f"const b={json.dumps(bike('E', 0))},c={json.dumps(car('E', 0))},crash={{p:[b,c],wc:false,ws:''}},"
        "q=plan(crash,4,false),B=q.paths.get(b),C=q.paths.get(c),"
        "rb=route(b,9.5,4,[],1),rc=route(c,7.25,4,[],0,7.25),[x,y]=[rb.slice(-1)[0],rc.slice(-1)[0]];"
        "console.log(JSON.stringify([Math.hypot(x[0]-y[0],x[1]-y[1]),Math.hypot(B[0][0]-C[0][0],B[0][1]-C[0][1])]));"
    )
    out = subprocess.run(
        [NODE or "node", "-e", _script() + "\n" + probe], capture_output=True, text=True, check=True
    )
    exit_gap, approach_gap = json.loads(out.stdout)
    assert exit_gap == pytest.approx(9, abs=0.5) and approach_gap == pytest.approx(9, abs=0.5)


def _drawn(parties: list[dict], k: float = 4, **record: object) -> dict:
    """Drawn paths (screen pixels) for one crash, cyclist keeping right: tip and length of each."""
    crash = {"p": parties, "wc": False, "ws": "", **record}
    probe = (
        f"const r={json.dumps(crash)},q=plan(r,{k},false),len=A=>A.slice(1).reduce((s,b,i)=>"
        "s+Math.hypot(b[0]-A[i][0],b[1]-A[i][1]),0);"
        "console.log(JSON.stringify({x:q.x,y:q.y,p:r.p.map(p=>{const A=q.paths.get(p);"
        "return {tip:A[A.length-1],len:len(A)};})}));"
    )
    out = subprocess.run(
        [NODE or "node", "-e", _script() + "\n" + probe], capture_output=True, text=True, check=True
    )
    return json.loads(out.stdout)


@pytest.mark.parametrize("move", ["L", "K", "J"])
def test_a_car_moving_across_meets_the_cyclist_where_it_crosses(move):
    # Entering traffic from the kerb, pulling in to park, or changing lanes toward the kerb, beside a
    # cyclist going straight the same way.  Before, the car was drawn a lane away (22 px at 4 px a
    # metre) and the crash point was only their nearest approach.
    placed = _place([bike("B", 0), car(move, 0)])
    drawn = _drawn([bike("B", 0), car(move, 0)])
    (bx, by), (cx, cy) = drawn["p"][0]["tip"], drawn["p"][1]["tip"]
    assert placed["fit"] == "fits"
    assert placed["y"] > 10  # metres south of the centre: on the approach, where it moved across
    assert abs(bx - cx) + abs(by - cy) < 2  # both arrows end where the paths cross


def test_in_a_rear_end_the_party_at_fault_stops_short():
    hit = {**car("B", 0), "f": False}
    behind = {**bike("B", 0), "f": True}
    drawn = _drawn([behind, hit], coll="rear end")
    assert drawn["p"][0]["tip"][1] - drawn["p"][1]["tip"][1] == pytest.approx(7, abs=0.5)


def test_in_a_rear_end_a_slowing_car_is_ahead():
    drawn = _drawn([bike("B", 0), car("H", 0)], coll="rear end")
    assert drawn["p"][0]["tip"][1] - drawn["p"][1]["tip"][1] == pytest.approx(7, abs=0.5)


def test_without_a_rear_end_both_arrows_reach_the_crash():
    drawn = _drawn([bike("B", 0), car("H", 0)], coll="sideswipe")
    assert drawn["p"][0]["tip"][1] == pytest.approx(drawn["p"][1]["tip"][1], abs=0.5)


def test_a_car_pulls_out_across_a_cyclist_riding_against_traffic_on_its_side():
    # Southbound cyclist coded wrong side, northbound car entering traffic from the same kerb.
    narrow = [[0, 5.8], [90, 5.8], [180, 5.8], [270, 5.8]]
    drawn = _drawn([{**bike("B", 180), "wr": True}, car("L", 0)], k=1, wc=True, w=narrow)
    (bx, by), (cx, cy) = drawn["p"][0]["tip"], drawn["p"][1]["tip"]
    assert abs(bx - cx) + abs(by - cy) < 0.5  # the car's pull-out reaches the drawn cyclist


def test_a_pedestrian_off_the_road_walks_just_outside_the_street_s_edge():
    # In the road, a pedestrian going straight has the lane any other party has; off it,
    # half a metre outside the edge of the street, whatever its width.
    assert diagram.lane("pedestrian", "B", 5.8) == pytest.approx(1.9)
    assert diagram.lane("pedestrian", "B", 5.8, True) == pytest.approx(6.3)
    assert diagram.lane("pedestrian", "B", 11.9, True) == pytest.approx(12.4)
    # Only a pedestrian is ever off the road: the record's word is about them.
    assert diagram.lane("car or truck", "B", 5.8, True) == diagram.lane("car or truck", "B", 5.8)
    assert diagram.lane("bicycle", "B", 5.8, True) == diagram.lane("bicycle", "B", 5.8)
    assert not diagram.off_road({**car("B", 0), "e": True})
    assert diagram.off_road(walker("B", 0, True)) and not diagram.off_road(walker("B", 0))


@pytest.mark.parametrize("walking", [0, 180], ids=["the same way", "toward the cyclist"])
def test_a_pedestrian_off_the_road_does_not_put_the_cyclist_against_traffic(walking):
    # A pedestrian in the road walking toward the cyclist meets them only with the cyclist on
    # the other side, as an oncoming car would.  One off the road has no side to keep to: the
    # cyclist keeps right and the pedestrian is beside them, so nothing is suggested.
    off = [bike("B", 0), walker("B", walking, True)]
    assert diagram.fit(off, [], False) == "fits"
    assert _place(off)["fit"] == "fits"
    in_road = [bike("B", 0), walker("B", walking)]
    assert diagram.fit(in_road, [], False) == ("fits" if walking == 0 else "against")


@pytest.mark.parametrize("zoom", [1, 2, 4, 8])
@pytest.mark.parametrize("walking", [0, 180], ids=["the same way", "toward the cyclist"])
@pytest.mark.parametrize("half", [5.8, 11.9])
def test_a_pedestrian_off_the_road_is_drawn_outside_the_cyclist_on_the_cyclist_s_side(
    zoom, walking, half
):
    # Northbound cyclist, keeping right: east of the centre line (x > 0).  The pedestrian is
    # drawn east of the cyclist whichever way they walk, clear of the cyclist's arrow at every
    # zoom (GAP + BESIDE pixels at least) and never inside the street's edge.
    legs = [[b, half] for b in (0, 90, 180, 270)]
    drawn = _drawn([bike("B", 0), walker("B", walking, True)], k=zoom, w=legs)
    (bx, _), (px, _) = drawn["p"][0]["tip"], drawn["p"][1]["tip"]
    assert bx > 0
    assert px - bx >= 9 - 1e-6
    assert px >= (half + 0.5) * zoom - 1e-6
    # In the road, the same pedestrian is drawn in a lane, inside the cyclist.
    inside = _drawn([bike("B", 0), walker("B", 0)], k=zoom, w=legs)
    assert 0 < inside["p"][1]["tip"][0] < inside["p"][0]["tip"][0]


@pytest.mark.parametrize("zoom", [1, 2, 4, 8])
@pytest.mark.parametrize("walking", [160, 200, 20, 340])
def test_a_pedestrian_off_the_road_stays_clear_of_the_cyclist_where_the_street_bends(zoom, walking):
    # The street bends at the intersection: the cyclist heads north and the pedestrian is on
    # its other leg, 20 degrees off the cyclist's line, walking toward them (160, 200) or the
    # same way (20, 340).  Still along the cyclist's street, and the movements fit.  Drawn at
    # their own heading, the pedestrian's arrow ran into the cyclist's (tips under half a
    # pixel apart at 4 pixels a metre); they are drawn parallel to the cyclist, outside them.
    leg = walking if walking in (160, 200) else (walking + 180) % 360
    legs = [[b, 10] for b in (0, leg, 90, 270)]
    parties = [bike("B", 0), walker("B", walking, True)]
    assert diagram.fit(parties, legs, False) == "fits"
    drawn = _drawn(parties, k=zoom, w=legs)
    (bx, _), (px, _) = drawn["p"][0]["tip"], drawn["p"][1]["tip"]
    assert bx > 0
    assert px - bx >= 9 - 1e-6
    assert px >= 10.5 * zoom - 1e-6


def test_a_pedestrian_off_the_road_is_drawn_beside_a_cyclist_coded_on_the_wrong_side():
    # Southbound cyclist coded on the wrong side: drawn east of the centre line, against
    # traffic.  The pedestrian off the road is put on that side too, outside the cyclist.
    parties = [{**bike("B", 180), "wr": True}, walker("B", 0, True)]
    assert diagram.fit(parties, [], False, infer=False) == "fits"
    drawn = _drawn(parties, wc=True)
    (bx, _), (px, _) = drawn["p"][0]["tip"], drawn["p"][1]["tip"]
    assert px - bx >= 9 - 1e-6 and bx > 0


def test_a_pedestrian_off_the_road_crossing_the_cyclist_s_street_keeps_their_own_side():
    # Walking east across a northbound cyclist's street: beside the cross street, on their
    # own right (south of it), and the paths cross where the cyclist reaches them.
    parties = [bike("B", 0), walker("B", 90, True)]
    placed = _place(parties)
    assert placed["fit"] == "fits" and diagram.fit(parties, [], False) == "fits"
    assert placed["y"] == pytest.approx(10.5)  # ROAD + half a metre south of the centre


# The page's sorting and diagram.fit must agree: the map shows the stored value.
PARITY = [
    ([bike("B", 0), car("D", 0)], {}),
    ([bike("B", 180), car("D", 270)], {}),
    ([{**bike("B", 180), "wr": True}, car("D", 270)], {"wc": True}),
    # Wrong side cited, party unclear: nobody is put against traffic to make the paths meet.
    ([bike("B", 180), car("D", 270)], {"wu": True}),
    ([bike("B", 0), car("B", 180)], {"wu": True}),
    # Two cyclists, the second coded: the first is not moved by the code, nor by inference.
    ([bike("B", 180), {**bike("B", 0), "wr": True}, car("D", 270)], {"wc": True}),
    # A third party the cyclist's own side already meets: nothing is suggested, nobody moved.
    ([bike("B", 0), car("D", 180), {"k": "pedestrian", "m": "B", "b": 90}], {}),
    # Crossed into the opposing lane: drawn across by its own movement.
    ([bike("N", 0), car("B", 180)], {}),
    ([bike("B", 90), car("B", 90)], {}),
    ([bike("B", 0), car("B", 180)], {}),
    ([bike("B", 90), car("A", 180)], {}),
    ([bike("B", 90)], {}),
    ([bike("J", 0), car("B", 0)], {"w": [[0, 11.9], [90, 5.8], [180, 11.9], [270, 5.8]]}),
    ([bike("B", 270), car("E", 0)], {}),
    ([bike("B", 90), car("A", 180)], {"w": [[0, 11.9], [90, 11.9], [180, 11.9], [270, 11.9]]}),
    ([bike("B", 90), car("A", 180), car("B", 0)], {}),
    ([bike("B", 0), car("B", 180)], {"w": [[0, 3.8], [90, 3.8], [180, 3.8], [270, 3.8]]}),
    ([bike("B", 0), car("L", 0)], {}),
    ([bike("B", 0), car("K", 0)], {}),
    ([bike("B", 0), car("J", 0)], {}),
    (
        [{**bike("B", 180), "wr": True}, car("L", 0)],
        {"wc": True, "w": [[0, 5.8], [90, 5.8], [180, 5.8], [270, 5.8]]},
    ),
    ([bike("B", 0), car("F", 90)], {"w": [[14.7, 5.8], [89, 5.8], [178.1, 3.8], [269.5, 5.8]]}),
    ([bike("E", 0), car("D", 180)], {"ws": "cyclist turning left from the right"}),
    ([bike("D", 90), car("M", 0), car("B", 270)], {"w": [[0, 8.5], [90, 5.8], [270, 5.8]]}),
    ([car("B", 0)], {}),
    # Paths that end exactly on one another, or tie, on several compass bearings.
    ([bike("J", 0), car("E", 0)], {}),
    ([bike("J", 270), car("E", 270)], {}),
    ([bike("D", 200), car("L", 200)], {}),
    ([bike("J", 45), car("L", 45)], {}),
    ([bike("J", 45), car("K", 225)], {}),
    ([bike("P", 200), car("F", 200)], {}),
    # A pedestrian in the road, and one the record puts off it, on several bearings.
    ([bike("B", 0), walker("B", 0)], {}),
    ([bike("B", 0), walker("B", 180)], {}),
    ([bike("B", 0), walker("B", 0, True)], {}),
    ([bike("B", 0), walker("B", 180, True)], {}),
    ([bike("B", 0), walker("B", 180, True)], {"w": [[0, 5.8], [90, 5.8], [180, 5.8], [270, 5.8]]}),
    ([bike("B", 0), walker("B", 90, True)], {}),
    ([bike("B", 0), walker("B", 270, True)], {}),
    ([bike("B", 33), walker("B", 213, True)], {}),
    ([bike("B", 0), walker("B", 200, True)], {}),
    ([bike("B", 0), walker("B", 220, True)], {}),
    ([bike("D", 0), walker("B", 0, True)], {}),
    ([bike("E", 0), walker("B", 180, True)], {}),
    ([{**bike("B", 180), "wr": True}, walker("B", 0, True)], {"wc": True}),
    ([bike("B", 0), walker("B", 180, True)], {"wu": True}),
    ([bike("B", 0), car("D", 0), walker("B", 180, True)], {}),
    ([bike("B", 180), car("D", 270), walker("B", 0, True)], {}),
    ([bike("B", 0), walker("A", 0, True)], {}),
    ([bike("B", 90), walker("B", 0, True), walker("B", 270, True)], {}),
]


def _onward(
    parties: list[dict],
    k: float = 4,
    count: int = 1,
    script: str = "",
    **record: object,
) -> dict:
    """The dashed line past the crash for each party, in pixels, and where the crash is.
    ``count``: how many crashes alike the drawing stands for."""
    crash = {"p": parties, "wc": False, "ws": "", **record}
    probe = (
        f"const r={json.dumps(crash)},q=plan(r,{k},false),n={count},R=n>1?6+2.4*Math.sqrt(n):0;"
        "console.log(JSON.stringify({x:q.x,y:q.y,R,p:r.p.map(p=>{"
        "const A=q.paths.get(p),seen=trail(short(A,R&&R-3.5),TRAIL);"
        "return {tip:A[A.length-1],line:onward(q.after.get(p),seen,R,q.x,q.y)};})}));"
    )
    out = subprocess.run(
        [NODE or "node", "-e", (script or _script()) + "\n" + probe],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(out.stdout)


def _heading(line: list[list[float]]) -> float:
    """The compass direction a line ends in."""
    (ax, ay), (bx, by) = line[-2:]
    return math.degrees(math.atan2(bx - ax, ay - by)) % 360


# A cyclist from the left meets a car that has barely begun its right turn.
EARLY = [bike("B", 90), car("D", 0)]


def test_a_right_turn_cut_early_goes_on_past_the_crash():
    drawn = _onward(EARLY)
    line = drawn["p"][1]["line"]
    assert line[0] == pytest.approx(drawn["p"][1]["tip"])
    assert _heading(line) == pytest.approx(90, abs=1)  # on the street turned into
    assert math.dist(line[-2], line[-1]) >= 15  # and some of that street
    assert drawn["p"][0]["line"] == []  # the cyclist goes straight


def test_a_turn_the_arrow_shows_has_no_line():
    # An oncoming cyclist is met near the end of a left turn.
    drawn = _onward([bike("B", 180), car("E", 0)])
    assert drawn["p"][1]["line"] == []


def test_a_cyclist_alone_in_a_turn_has_the_line():
    drawn = _onward([bike("E", 0)])
    line = drawn["p"][0]["line"]
    assert line[0] == pytest.approx(drawn["p"][0]["tip"])
    assert _heading(line) == pytest.approx(270, abs=1)


@pytest.mark.parametrize("k", [1.05, 2, 4, 8])
@pytest.mark.parametrize("count", [2, 11, 40])
@pytest.mark.parametrize(
    ("parties", "who"),
    [
        ([bike("D", 0)], 0),
        ([bike("E", 0)], 0),
        ([bike("F", 0)], 0),
        # The count is over the cyclist's end, and the car's line starts beside it.
        ([bike("D", 0), car("D", 0)], 1),
    ],
)
def test_the_line_comes_clear_of_a_count(parties, who, count, k):
    drawn = _onward(parties, k, count)
    line, crash = drawn["p"][who]["line"], (drawn["x"], drawn["y"])
    assert line
    points = [
        (a[0] + i / 100 * (b[0] - a[0]), a[1] + i / 100 * (b[1] - a[1]), math.dist(a, b) / 100)
        for a, b in itertools.pairwise(line)
        for i in range(100)
    ]
    clear = sum(step for x, y, step in points if math.dist((x, y), crash) > drawn["R"])
    assert clear >= 23  # FREE, less a pixel's rounding


def test_the_line_starts_where_a_rear_enders_arrow_ends():
    # The cyclist ran into the car ahead in the approach to a right turn.
    drawn = _onward([bike("D", 0) | {"f": True}, car("B", 0)], coll="rear end")
    assert drawn["p"][0]["line"][0] == pytest.approx(drawn["p"][0]["tip"])


def test_a_map_that_keeps_left_mirrors_the_line():
    left = _script(dataclasses.replace(CALIFORNIA, drives_on_left=True))
    right = _onward(EARLY)["p"][1]["line"]
    mirrored = _onward([bike("B", 270), car("E", 0)], script=left)["p"][1]["line"]
    assert [[-x, y] for x, y in mirrored] == [pytest.approx(q) for q in right]


def test_a_map_without_directions_has_no_line():
    page = (files("bike_safety_ca.report") / "movement_map.html").read_text()
    plain = movement.for_place(
        page, dataclasses.replace(CALIFORNIA, records=RECORDS - {"directions"})
    )
    assert "onward" in movement.for_place(page, CALIFORNIA)
    for word in ("onward", "onto(", "after.", "rest of a turn"):
        assert word not in plain


@pytest.mark.parametrize(("parties", "record"), PARITY)
def test_the_page_and_python_sort_crashes_alike(parties, record):
    crash = {"wc": False, "wu": False, "ws": "", **record}
    on_page = _place(parties, **crash) if any(p["k"] == "bicycle" for p in parties) else None
    infer = not (crash["wc"] or crash["wu"])
    stored = diagram.fit(parties, crash.get("w", []), bool(crash["ws"]), infer)
    assert stored == (on_page["fit"] if on_page else None)


def test_the_streets_table_counts_wrong_side_riding_and_pairs_patterns_with_collision_type():
    def crash(**kw: object) -> dict:
        return {
            "p": [bike("B", 0), car("D", 0)],
            "wc": False,
            "wu": False,
            "ws": "",
            "pk": "hook",
            "coll": "sideswipe",
            "cause": "Unsafe speed",
            "sv": "4",
            "child": False,
            **kw,
        }

    rows = [
        crash(),
        crash(sv="2", child=True),
        crash(wc=True),  # coded for the cyclist
        crash(wu=True),  # wrong side cited, the cyclist not at fault: not wrong-side riding
        crash(wu=True, fit="against"),  # and not suggested either, whatever is stored
        crash(ws="car turning right met an oncoming cyclist"),  # suggested by the movements
        crash(fit="against"),  # the only way the movements meet
        crash(coll="rear end"),  # still the same pattern
        crash(pk="cyclist going straight; no other party", coll="hit object"),
        crash(pk="other", coll="broadside"),
        crash(pk="other", coll="broadside"),
    ]
    probe = f"console.log(JSON.stringify(street({json.dumps(rows)})));"
    out = subprocess.run(
        [NODE or "node", "-e", _script() + "\n" + probe], capture_output=True, text=True, check=True
    )
    assert json.loads(out.stdout) == {
        "child": 1,
        "serious": 1,
        # The three wrong-side categories counted apart (#99): the 3 wrong-side riding
        # crashes are 1 coded and 2 suggested.
        "coded": 1,
        "suggested": 2,
        "unclear": 2,
        "common": "hook (8; 7 sideswipe); Unsafe speed (11)",
    }


def test_a_lane_change_beside_a_left_turn_sorts_the_same_on_every_bearing():
    # The cyclist's path bends where it is nearest the car's.  Before, the bend counted as part
    # of the straight run on some bearings and of the slanted one on others.
    found = {b: _place([bike("J", b), car("E", b)])["fit"] for b in (0, 90, 200, 270)}
    assert set(found.values()) == {"fits"}


# Where traffic keeps left.  The page's plan and diagram.fit both work on the mirrored crash.
LEFT = Place(
    credit="crash records: made up",
    short_credit="Crash records: made up.",
    records=RECORDS - {"fault", "cause", "commute"},
    drives_on_left=True,
    compass_points=8,
)


def _on_left(parties: list[dict], **record: object) -> dict:
    return _place(parties, _script(LEFT), **record)


@pytest.mark.parametrize("move", ["E", "D"])
def test_keeping_left_the_kerb_side_turn_is_the_left_one(move):
    # A left turn across a cyclist going the same way, on the south-west corner; a right turn
    # in front of an oncoming cyclist.  Each needs nobody on the wrong side.
    placed = _on_left([bike("B", 0), car(move, 0 if move == "E" else 180)])
    assert placed["fit"] == "fits"
    assert placed["x"] < 0  # a northbound cyclist keeps to the west side


def test_keeping_left_a_right_turn_onto_the_cyclists_side_puts_the_cyclist_against_traffic():
    # The mirror image of the westbound car turning right above.
    placed = _on_left([bike("B", 180), car("E", 90)])
    assert placed["fit"] == "against"
    assert placed["x"] < 0 and placed["y"] < 0


@pytest.mark.parametrize(("parties", "record"), PARITY)
def test_keeping_left_the_page_and_python_sort_crashes_alike(parties, record):
    crash = {"wc": False, "wu": False, "ws": "", **record}
    legs = crash.get("w", [])
    infer = not (crash["wc"] or crash["wu"])
    stored = diagram.fit(parties, legs, bool(crash["ws"]), infer, on_left=True)
    if any(p["k"] == "bicycle" for p in parties):
        assert stored == _on_left(parties, **crash)["fit"]
    # A crash and its mirror image are the same crash, each where traffic keeps its side.
    seen, turned = diagram.mirrored(parties, legs)
    assert diagram.fit(seen, turned, bool(crash["ws"]), infer) == stored


def _facing(party: dict, points: int) -> dict:
    return party | {"d": keys.compass(party["b"], points)}


@pytest.mark.parametrize(
    ("cyclist", "driver", "suggested"),
    [
        # The usual crashes where traffic keeps left suggest nothing.
        (bike("B", 0), car("E", 0), ""),
        (bike("B", 0), car("D", 180), ""),
        # Their opposites do.
        (bike("B", 0), car("D", 0), "car turning right met a cyclist going the same way"),
        (bike("B", 0), car("E", 180), "car turning left met an oncoming cyclist"),
        (bike("B", 90), car("E", 0), "car turning left met a cyclist coming from its left"),
        (
            bike("E", 0),
            car("B", 0),
            "cyclist turned left across a car going the same way",
        ),
    ],
)
@pytest.mark.parametrize("turned", [0, 45])
def test_what_suggests_the_wrong_side_where_traffic_keeps_left(cyclist, driver, suggested, turned):
    pair = [_facing(p | {"b": (p["b"] + turned) % 360}, 8) for p in (cyclist, driver)]
    assert movement.wrong_side_pattern(pair, on_left=True) == suggested


def test_eight_compass_points() -> None:
    assert [keys.compass(b, 8) for b in (0, 45, 100, 225, 337, 338)] == [
        "N",
        "NE",
        "E",
        "SW",
        "NW",
        "N",
    ]
    # The two were turned to one street, so they went the same way though the letters differ.
    pair = [bike("B", 60) | {"d": "NE"}, car("E", 60) | {"d": "E"}]
    assert movement.pattern(pair).endswith("same direction")


@pytest.mark.parametrize(
    ("bearing", "relation"),
    [(45, 0), (315, 0), (46, 90), (314, 270), (135, 180), (225, 180), (134, 90), (226, 270)],
)
@pytest.mark.parametrize("street", [0, 19.4, 0.1, 77.7, 333.3])
def test_eight_points_read_the_same_from_either_side(
    bearing: int, relation: int, street: float
) -> None:
    # One plain letter and one between, exactly 45 degrees apart or one degree to either side,
    # on streets whose bearings do not subtract exactly.
    one = car("B", round((street + bearing) % 360, 1)) | {"d": "NE"}
    other = bike("B", street) | {"d": "N"}
    assert movement._angle(one, other) == relation
    assert movement._angle(other, one) == -relation % 360
    seen, _ = diagram.mirrored([one, other], [])
    assert movement._angle(seen[0], seen[1]) == -relation % 360


def test_a_crash_and_its_mirror_image_suggest_the_same() -> None:
    names = {**movement.ON_LEFT, "": ""}
    for b, c, tilt in itertools.product(range(0, 360, 45), range(0, 360, 45), (0, 19.4, 12.3)):
        for m, n in (("B", "D"), ("B", "E"), ("D", "B"), ("E", "B")):
            pair = [bike(m, round((b + tilt) % 360, 1)), car(n, round((c + tilt) % 360, 1))]
            seen, _ = diagram.mirrored(pair, [])
            left = movement.wrong_side_pattern([_facing(p, 8) for p in pair], on_left=True)
            assert left == names[movement.wrong_side_pattern([_facing(p, 8) for p in seen])]


def test_nobody_with_a_direction_suggests_nothing_where_traffic_keeps_left() -> None:
    lost = car("E", None) | {"d": ""}
    pair = [bike("B", 0) | {"d": "N"}, lost]
    assert movement.wrong_side_pattern(pair, on_left=True) == ""
    assert movement.pattern(pair).endswith("direction not stated")
    assert _on_left([bike("B", 0), car("E", None)])["fit"] == "fits"


def test_a_u_turn_symbol_turns_away_from_the_side_traffic_keeps_to() -> None:
    page = (files("bike_safety_ca.report") / "movement_map.html").read_text()
    shape = {"right": "A5 5 0 0 0 -10,10", "left": "A5 5 0 0 1 10,10"}
    for place, own, other in ((CALIFORNIA, "right", "left"), (LEFT, "left", "right")):
        text = movement.for_place(page, place)
        assert shape[own] in text and shape[other] not in text
