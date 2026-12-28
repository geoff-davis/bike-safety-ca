"""The usual-direction rule for a party's street (``report.street_choice``), on made-up records."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import LineString, Point, box
from test_movement_page import CONFIG

from bike_safety_ca.report import crashes as crash_tables
from bike_safety_ca.report import movement
from bike_safety_ca.report import street_choice as choice
from bike_safety_ca.report.places import CALIFORNIA
from crash_corners import UNKNOWN_AGE, standard

NAMES = CALIFORNIA.names
MARKET, SEVENTH = choice.key_of("MARKET ST", NAMES), choice.key_of("7TH ST", NAMES)
# A diagonal intersection: Market runs to the northeast (45), 7th to the southeast (135).
# Legs are directions of travel into it, each with its street.
LEGS = [(45.0, MARKET), (225.0, MARKET), (135.0, SEVENTH), (315.0, SEVENTH)]


def _evidence(rows: list[tuple[str, bool, float, float, str]]) -> choice.Habits:
    return choice.Habits(pd.DataFrame(rows, columns=["street", "ns", "x", "y", "crash_id"]))


def _said(street: str, ns: bool, n: int, x: float = 0.0, tag: str = "") -> list:
    return [(street, ns, x, 0.0, f"{street}{tag}{ns}{i}") for i in range(n)]


def test_a_streets_habit_is_read_nearby_first_and_then_over_the_whole_table():
    """A street that bends is called east and west in one part of town and north and south
    in another: the votes within 800 m decide where they lean clearly."""
    habits = _evidence(_said("m", False, 6) + _said("m", True, 30, x=5000.0, tag="far"))
    assert habits.habit("m", 0.0, 0.0) == choice.EAST_WEST
    assert habits.habit("m", 5000.0, 0.0) == choice.NORTH_SOUTH
    # Between the two no vote is near, so every vote for the street is counted.
    assert habits.habit("m", 2500.0, 0.0) == choice.NORTH_SOUTH
    assert habits.habit("other", 0.0, 0.0) is None
    # One vote is not a habit: (1 - 0) / sqrt(2) is under 1.2; three to none is over it.
    assert _evidence(_said("m", True, 1)).habit("m", 0.0, 0.0) is None
    assert _evidence(_said("m", True, 3)).habit("m", 0.0, 0.0) == choice.NORTH_SOUTH
    assert _evidence(_said("m", True, 5) + _said("m", False, 4)).habit("m", 0.0, 0.0) is None
    # The test hides a party's own crash: without it the three votes are two.
    three = _evidence(_said("m", True, 3))
    assert three.habit("m", 0.0, 0.0, without="mTrue0") is None
    assert three.habit("m", 0.0, 0.0) == choice.NORTH_SOUTH


def test_the_street_at_an_intersection_is_the_one_whose_habit_has_the_word():
    habit = {MARKET: choice.EAST_WEST, SEVENTH: choice.NORTH_SOUTH}.get
    # North on 7th Street: its leg toward 315 is nearer north than the one toward 135.
    assert choice.at_corner(0.0, LEGS, "", habit) == (315.0, "habit")
    assert choice.at_corner(90.0, LEGS, "", habit) == (45.0, "habit")
    assert choice.at_corner(270.0, LEGS, "", habit) == (225.0, "habit")
    # The street the report gives the party comes first, whatever the habits say.
    assert choice.at_corner(0.0, LEGS, MARKET, habit) == (45.0, "report")
    # A street in the report that is not one of the streets there decides nothing.
    assert choice.at_corner(0.0, LEGS, choice.key_of("OAK ST", NAMES), habit) == (315.0, "habit")
    # Both streets called north and south, or neither known: nothing is chosen.
    assert choice.at_corner(0.0, LEGS, "", lambda street: choice.NORTH_SOUTH) == (None, "")
    assert choice.at_corner(0.0, LEGS, "", lambda street: None) == (None, "")
    # A heading that is not one of the four compass points is left to the nearest street.
    assert choice.at_corner(45.0, LEGS, MARKET, habit) == (None, "")


def test_of_two_streets_the_one_never_called_that_is_ruled_out():
    """Market is east and west and 7th has no habit known: a party heading north was on 7th."""
    only_market = {MARKET: choice.EAST_WEST}.get
    assert choice.at_corner(0.0, LEGS, "", only_market) == (315.0, "habit")
    assert choice.at_corner(90.0, LEGS, "", only_market) == (45.0, "habit")
    # With a third street there, ruling one out does not say which of the others.
    third = [*LEGS, (0.0, "c")]
    assert choice.at_corner(0.0, third, "", only_market) == (None, "")
    assert choice.by_habit(choice.NORTH_SOUTH, [MARKET, SEVENTH, "c"], only_market) is None


def test_a_party_is_put_on_a_leg_only_within_75_degrees_of_their_word():
    """A street at 60 degrees called north and south is 60 from north; one nearly square
    to the word is refused, and the choice falls to the next step."""
    assert choice.leg("a", [(60.0, "a"), (240.0, "a")], 0.0) == 60.0
    assert choice.leg("a", [(80.0, "a"), (260.0, "a")], 0.0) is None
    assert choice.leg("a", [(75.0, "a")], 0.0) == 75.0
    # A T junction: the report's street has the one leg, and it is the wrong way round.
    tee = [(180.0, "stem"), (90.0, "bar"), (270.0, "bar")]
    habit = {"bar": choice.EAST_WEST, "stem": choice.NORTH_SOUTH}.get
    assert choice.at_corner(180.0, tee, "stem", habit) == (180.0, "report")
    assert choice.at_corner(0.0, tee, "stem", habit) == (None, "")  # no leg heads north
    assert choice.at_corner(0.0, tee, "bar", habit) == (None, "")  # 90 from either leg of the bar


def test_away_from_intersections_a_party_goes_along_their_own_street_then_the_crashes():
    ways = [(40.0, "a"), (220.0, "a"), (130.0, "b"), (310.0, "b")]
    # Today's rule would take north to "b" (50 from 310) as readily as to "a" (40).
    assert choice.mid_block(0.0, ways, ["", "b"]) == 310.0
    assert choice.mid_block(0.0, ways, ["a", "b"]) == 40.0
    assert choice.mid_block(180.0, ways, ["far away", "a"]) == 220.0
    assert choice.mid_block(0.0, ways, ["", "far away"]) is None
    assert choice.mid_block(0.0, [(80.0, "a"), (260.0, "a")], ["a"]) is None
    assert choice.mid_block(45.0, ways, ["a"]) is None
    # Their own street has no way within 75 degrees: the crash's street is tried next.
    skew = [(90.0, "a"), (270.0, "a"), (60.0, "b"), (240.0, "b"), (5.0, "c")]
    assert choice.mid_block(0.0, skew, ["a", "b"]) == 60.0


def test_votes_come_from_mid_block_parties_placing_words_and_named_streets():
    crashes = gpd.GeoDataFrame(
        {
            "crash_id": ["mid", "corner", "nowhere"],
            "street": ["MARKET ST", "7TH ST", "MARKET ST"],
            "at_intersection": [False, True, False],
            "placed_toward": ["E", None, "W"],
        },
        geometry=gpd.points_from_xy([10.0, 30.0, float("nan")], [20.0, 40.0, float("nan")]),
        crs="EPSG:26910",
    )
    parties = pd.DataFrame(
        {
            "crash_id": ["mid", "mid", "mid", "corner", "corner", "corner", "nowhere"],
            "heading": [90.0, 270.0, 45.0, 0.0, 90.0, None, 270.0],
            "street": ["MARKET ST", "7TH ST", None, "7TH ST", None, "MARKET ST", None],
        }
    )
    found = choice.votes(crashes, parties, NAMES)
    said = sorted(zip(found.crash_id, found.street, found.ns, strict=True))
    assert said == sorted(
        [
            ("mid", MARKET, False),  # the placing word, once for the crash
            ("mid", MARKET, False),  # party 1 along the crash's street: once, though named too
            ("mid", MARKET, False),  # party 2 along the crash's street
            ("mid", SEVENTH, False),  # and on the street the report gives them
            ("corner", SEVENTH, True),  # at an intersection only a named street votes
            ("nowhere", MARKET, False),  # its placing word
            ("nowhere", MARKET, False),  # and its party, with no point
        ]
    )
    # Without the party's street in the table the other two kinds of vote stand.
    assert len(choice.votes(crashes, parties.drop(columns="street"), NAMES)) == 5
    # A second report of the crash at the corner has no vote.
    twice = crashes.assign(duplicate_of=pd.Series([None, "mid", None], dtype="string"))
    assert "corner" not in set(choice.votes(twice, parties, NAMES).crash_id)
    habits = choice.Habits(found)
    assert habits.habit(MARKET, 10.0, 20.0) == choice.EAST_WEST


def _scored(rows: Sequence[tuple[str, str, str | None, str | None, bool]]) -> pd.DataFrame:
    frame = pd.DataFrame(rows, columns=["crash_id", "truth", "today", "new", "decided"])
    return frame.assign(kind="cyclists", shape="diagonal")


def test_the_checks_tally_and_marks():
    """The counts the street choice check reports, and its three marks."""
    from bike_safety_ca.checks import street_choice as check

    rows = _scored(
        [
            ("1", "a", "a", "a", True),  # right both ways
            ("1", "b", "a", "b", True),  # moved onto the officer's street
            ("2", "a", "a", "b", True),  # moved off it
            ("3", "a", None, "a", True),  # on no named street today
            ("4", "a", "b", "b", False),  # wrong both ways, the habit undecided
        ]
    )
    assert check.tally(rows) == {
        "scored": 5,
        "right_today": 2,
        "right_new": 3,
        "habit_decides": 4,
        "habit_right": 3,
        "moved": 3,
        "moved_onto": 2,
        "moved_off": 1,
        "crashes": 4,
        "crashes_wrong_today": 2,
        "crashes_wrong_new": 2,
    }
    table = check.table(rows)
    assert table.T.to_dict()[("cyclists", "diagonal")] == check.tally(rows)
    assert table.scored.to_dict()[("others", "every intersection")] == 0
    assert table.scored.to_dict()[("everyone", "square")] == 0

    better = _scored([(str(i), "a", "b", "a", True) for i in range(200)])
    worse = _scored([(f"w{i}", "a", "a", "b", True) for i in range(30)])
    same = _scored(
        [(f"s{i}", "a", "a", "a", False) for i in range(29)] + [("s", "a", "a", "b", True)]
    )
    passed = check.marks({"better": better, "small": same.iloc[:29]})
    assert [passed[m]["pass"] for m in ("M1", "M2", "M3")] == [True, True, True]
    assert passed["M1"]["cities"] == ["better"] and passed["M2"]["cities"] == ["better", "pooled"]
    failed = check.marks({"better": better, "worse": worse})
    # Thirty people scored are enough for M3 and too few for M1; pooled, 30 of 230 moved off.
    assert [failed[m]["pass"] for m in ("M1", "M2", "M3")] == [True, False, False]
    assert failed["M2"]["fails"] == ["pooled"] and failed["M3"]["fails"] == ["worse"]
    # A city under 30 scored is judged by no mark of its own.
    assert check.marks({"better": better, "few": same})["M3"]["cities"] == ["better", "few"]
    assert check.marks({"better": better, "few": same.iloc[:29]})["M3"]["cities"] == ["better"]


X, Y = 551_000.0, 4_180_000.0
OAKLAND, SHERIFF = "0109", "0100"


def _diagonal() -> gpd.GeoDataFrame:
    """Market running to the northeast and 7th to the northwest, crossing at (X, Y); and
    Pine, running to the northeast far to the south, with Oak passing over it nearly east."""

    def way(i: int, name: str, nodes: list[int], points: list[tuple[float, float]]) -> dict:
        return {
            "osm_id": i,
            "highway": "secondary",
            "name": name,
            "lanes": None,
            "oneway": None,
            "node_ids": json.dumps(nodes),
            "geometry": LineString([(X + x, Y + y) for x, y in points]),
        }

    return gpd.GeoDataFrame(
        [
            way(1, "Market Street", [1, 2, 3], [(-200, -200), (0, 0), (200, 200)]),
            way(2, "7th Street", [4, 2, 5], [(200, -204), (0, 0), (-200, 204)]),
            way(3, "Pine Street", [6, 7], [(-200, -1204), (200, -796)]),
            way(4, "Oak Street", [8, 9], [(-200, -1040), (200, -1005)]),
        ],
        crs="EPSG:26910",
    )


def _made_up(said: str | None = None) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """One crash at the corner and one on Pine, both of a cyclist heading north and a driver
    heading east; and, for the habits, three mid-block crashes on each of the two streets
    by each of two agencies, which use opposite words for them."""
    crashes = [("corner", "7TH ST", True, 0.0, 0.0), ("pine", "PINE ST", False, 0.0, -1000.0)]
    people = [
        (name, number, kind, heading, said if number == "1" and name == "corner" else None)
        for name in ("corner", "pine")
        for number, kind, heading in (("1", "bicycle", 0.0), ("2", "car or truck", 90.0))
    ]
    for agency, market, seventh in ((OAKLAND, 90.0, 0.0), (SHERIFF, 0.0, 90.0)):
        for i in range(3):
            for street, word, x in (("MARKET ST", market, 150.0), ("7TH ST", seventh, -150.0)):
                name = f"{agency}{street}{i}"
                crashes.append((name, street, False, x, 150.0))
                people.append((name, "1", "car or truck", word, None))
    table = pd.DataFrame(crashes, columns=["crash_id", "street", "at_intersection", "x", "y"])
    table = table.assign(year=2020, severity="injury", pedestrian=False)
    table["bicycle"] = table.crash_id.isin(["corner", "pine"])
    points = gpd.points_from_xy(X + table.x, Y + table.y)
    table = table.reindex(columns=[*standard.CRASH_COLUMNS, *standard.CRASH_OPTIONAL])
    types = standard.CRASH_COLUMNS | standard.CRASH_OPTIONAL
    parties = pd.DataFrame(people, columns=["crash_id", "party", "kind", "heading", "street"])
    columns = standard.PARTY_COLUMNS | {"street": "string"}
    return (
        gpd.GeoDataFrame(table.astype(types), geometry=points, crs="EPSG:26910"),
        parties.reindex(columns=list(columns)).astype(columns),
    )


def _rows(agency: str | None, said: str | None = None) -> dict[str, dict[str, Any]]:
    """The map's rows for the two bike crashes, reported by ``agency`` (None: no chooser)."""
    crashes, parties = _made_up(said)
    chooser = None
    if agency is not None:
        wrote = {str(c): str(c)[:4] for c in crashes.crash_id} | {"corner": agency, "pine": agency}
        chooser = choice.Chooser(choice.votes(crashes, parties, NAMES), wrote, NAMES)
    bike = crashes[crashes.crash_id.isin(["corner", "pine"])]
    bike = bike.assign(group=UNKNOWN_AGE, commute=False, in_city=True, at_edge=False)
    streets = _diagonal()
    area = box(X - 300, Y - 1300, X + 300, Y + 300)
    at, sites, points = movement._placed(bike, streets, area, NAMES)
    legs = {s["i"]: s["w"] for s in sites}
    rows = movement.crash_rows(
        bike, parties, streets, 18, at, legs, chooser=chooser, site_points=points
    )
    return dict(zip(bike.crash_id, rows, strict=True))


def _of(row: dict[str, Any]) -> list[tuple[float, bool]]:
    return [(p["b"], "u" in p) for p in row["p"]]


def test_the_map_puts_each_party_on_the_street_their_agency_means():
    """North is 45 from Market and 44 from 7th, so today a cyclist heading north is on 7th and
    a driver heading east on Market.  One agency calls the streets by those words, the other the
    other way round, and each is read by its own habit."""
    before = _rows(None)["corner"]
    assert [round(b) for b, _ in _of(before)] == [316, 45]
    same = _rows(OAKLAND)["corner"]
    assert same == before  # the same streets as the nearest, and so no note
    turned = _rows(SHERIFF)["corner"]
    assert [(round(b), u) for b, u in _of(turned)] == [(45, True), (136, True)]
    # An agency with nothing on record keeps the nearest street: no other agency's habit.
    assert _rows("0199")["corner"] == before


@pytest.mark.parametrize("agency", [OAKLAND, SHERIFF])
@pytest.mark.parametrize("off_m", [0.0, 12.0])
def test_the_check_reads_the_street_the_map_draws(agency: str, off_m: float):
    """The habit is read around the intersection, not the crash's own point, and a tie between
    two streets goes the same way in both.  Market's near votes are 796 m from the corner."""
    from bike_safety_ca.checks import street_choice as check

    crashes, parties = _made_up()
    streets = _diagonal().iloc[:2]
    # 7th exactly square to Market, so that every word is 45 degrees from both.
    square = LineString([(X + 200, Y - 200), (X, Y), (X - 200, Y + 200)])
    streets = streets.set_geometry([streets.geometry.iloc[0], square], crs=streets.crs)
    kept = crashes.crash_id.eq("corner") | crashes.crash_id.str.contains("MARKET")
    crashes = crashes[kept].reset_index(drop=True)
    corner = crashes.crash_id.eq("corner")
    near = crashes.crash_id.str.startswith(SHERIFF)
    x = pd.Series(X + 3000.0, index=crashes.index).mask(near, X - 796.0).mask(corner, X + off_m)
    crashes = crashes.set_geometry(gpd.points_from_xy(x, [Y] * len(x)), crs=crashes.crs)
    wrote = {str(c): SHERIFF for c in crashes.crash_id}  # one agency: near and far votes clash
    wrote["corner"] = SHERIFF if agency == SHERIFF else "0199"  # one with no habit at all
    evidence = choice.votes(crashes, parties, NAMES)
    bearings = movement.Bearings(streets, NAMES)
    points = gpd.GeoSeries([Point(X, Y)], index=[7], crs=crashes.crs)
    for said in ("MARKET ST", "7TH ST"):
        people = parties[parties.crash_id.eq("corner")].assign(street=said)
        scored = check.scored(
            pd.Series({"corner": 7}),
            points,
            people,
            bearings,
            choice.Habits(choice.by_agency(evidence, wrote)),
            wrote,
        )
        rows = movement.crash_rows(
            crashes[corner].assign(group=UNKNOWN_AGE, commute=False, in_city=True, at_edge=False),
            people.assign(street=None),
            streets,
            18,
            pd.Series({"corner": 7}),
            {7: bearings.legs(Point(X, Y))},
            chooser=choice.Chooser(evidence, wrote, NAMES),
            site_points=points,
        )
        street = {(b + 180) % 360: name for b, name in bearings.leg_streets(Point(X, Y)).items()}
        assert [street[p["b"]] for p in rows[0]["p"]] == scored.new.tolist()
        if agency == SHERIFF:
            assert scored.new.tolist() == [MARKET, SEVENTH]


def test_the_street_in_the_report_is_used_without_a_note():
    said = _rows(SHERIFF, said="7TH ST")["corner"]
    assert [(round(b), u) for b, u in _of(said)] == [(316, False), (136, True)]
    # On Market, as the driver is: they were going the same way, and the pattern says so.
    together = _rows(OAKLAND, said="MARKET ST")["corner"]
    assert _of(together) == [(45.0, False), (45.0, False)]
    assert together["pk"].endswith("same direction")
    assert not _rows(None)["corner"]["pk"].endswith("same direction")


def test_the_angle_between_two_parties_is_read_from_their_streets():
    def at(b: float, letter: str = "N") -> dict[str, Any]:
        return {"b": b, "d": letter}

    assert movement._angle(at(45.0, "E"), at(45.0)) == 90  # by the words, crossing
    assert movement._angle(at(45.0, "E"), at(45.0), placed=True) == 0
    assert movement._angle(at(225.0, "W"), at(45.0), placed=True) == 180
    assert movement._angle(at(20.0), at(350.0), placed=True) == 0  # a street that bends 30
    assert movement._angle(at(30.1), at(359.9), placed=True) == 90
    assert movement._angle(at(359.9), at(30.1), placed=True) == 270


def test_away_from_intersections_the_map_uses_the_crashes_street():
    """The crash was on Pine.  Oak, 20 m off, is nearer to east, and today's rule takes it."""
    assert [round(b) for b, _ in _of(_rows(None)["pine"])] == [44, 85]
    assert [(round(b), u) for b, u in _of(_rows(OAKLAND)["pine"])] == [(44, False), (44, False)]


def test_every_highway_patrol_office_is_one_agency():
    codes = pd.Series(["9320", " 9010 ", "0109", None, ""])
    assert choice.agencies(codes).tolist() == ["CHP", "CHP", "0109", "none", "none"]


def test_the_chooser_is_made_from_tables_that_have_the_partys_street(tmp_path: Path):
    crashes, parties = _made_up()
    assert choice.chooser(tmp_path, "EPSG:26910", NAMES) is None  # no standard tables
    standard.write(crashes, parties.drop(columns="street"), tmp_path, "EPSG:26910")
    assert choice.chooser(tmp_path, "EPSG:26910", NAMES) is None  # made before the column was kept
    standard.write(crashes, parties, tmp_path, "EPSG:26910")
    merged = pd.DataFrame({"merged_id": crashes.crash_id, "reporting_agency": OAKLAND})
    merged.to_parquet(tmp_path / "crashes_merged_26910.parquet")
    made = choice.chooser(tmp_path, "EPSG:26910", NAMES)
    assert made is not None
    assert made.agency["corner"] == OAKLAND


@pytest.mark.parametrize("points, walking", [(4, False), (8, False), (4, True)])
def test_only_a_page_with_the_rule_says_a_street_was_worked_out(
    tmp_path: Path, points: int, walking: bool
):
    """The page of a place with eight compass points, and the walking map, which shows no
    directions, are the same with a chooser as without."""
    crashes, parties = _made_up()
    wrote = {str(c): str(c)[:4] for c in crashes.crash_id} | {"corner": SHERIFF}
    chooser = choice.Chooser(choice.votes(crashes, parties, NAMES), wrote, NAMES)
    place = replace(CALIFORNIA, compass_points=points)

    def page(chooser: choice.Chooser | None) -> str:
        out = tmp_path / "map.html"
        movement.build(
            crash_tables.from_standard(crashes, parties, 18),
            parties,
            _diagonal(),
            CONFIG,
            out,
            area=box(X - 300, Y - 1300, X + 300, Y + 300),
            location=place,
            walking=walking,
            chooser=chooser,
        )
        return out.read_text()

    with_rule, without = page(chooser), page(None)
    assert "Street worked out" not in without
    assert ("turned to the nearest street" in without) is not walking
    applies = points == 4 and not walking
    assert (with_rule == without) is not applies
    if applies:
        assert "Street worked out, and may be wrong:" in with_rule
        assert "turned to the nearest street" not in with_rule


def _settled(heading: float, legs: list, habit: dict, doing: str | None = "straight") -> tuple:
    return choice.settled(heading, legs, "", habit.get, doing)


def test_a_party_stays_on_the_street_the_habits_pick_though_it_ends_there():
    """Elm runs only north from Oak, so its one way in is south.  Oak is east and west."""
    legs = [(190.0, "Elm"), (80.0, "Oak"), (260.0, "Oak"), (5.0, None)]
    habit = {"Elm": choice.NORTH_SOUTH, "Oak": choice.EAST_WEST}
    assert _settled(0.0, legs, habit) == (10.0, "ended", "Elm")  # out of the intersection
    assert _settled(180.0, legs, habit) == (190.0, "habit", "Elm")
    assert _settled(0.0, legs, habit, "backing") == (10.0, "ended", "Elm")  # whatever they did
    # The report names the street that ends: the same way along it, and no note is due.
    assert choice.settled(0.0, legs, "Elm", habit.get, None) == (10.0, "report", "Elm")
    # The street the report names comes first.
    assert choice.settled(90.0, legs, "Oak", habit.get, None) == (80.0, "report", "Oak")


def test_a_named_street_is_taken_before_an_unnamed_way():
    legs = [(20.0, "Elm"), (200.0, "Elm"), (90.0, "Oak"), (270.0, "Oak"), (5.0, None)]
    assert _settled(0.0, legs, {}) == (20.0, "named", "Elm")
    assert _settled(0.0, legs, {}, None) == (20.0, "named", "Elm")
    for doing in ("entering traffic", "backing", "parking"):  # perhaps out of a driveway
        assert _settled(0.0, legs, {}, doing) == (None, "", None)
    # The nearest has a name: left to the caller, as before.
    assert _settled(180.0, legs, {}) == (None, "", None)
    # No way within 50 degrees, one within 75; then none within 75.
    assert _settled(0.0, [(60.0, "Elm")], {}) == (60.0, "named", "Elm")
    assert _settled(0.0, [(80.0, "Elm"), (5.0, None)], {}) == (None, "", None)
    assert _settled(0.0, [], {}) == (None, "", None)


def test_a_tie_between_streets_does_not_depend_on_their_order():
    legs = [(60.0, "Elm"), (300.0, "Oak")]
    for given in (legs, legs[::-1]):
        assert _settled(0.0, given, {}) == (300.0, "named", "Oak")
    # The same tie from the map's own legs, in the map's order and in the check's.
    rays = [
        LineString([(X, Y), (X + 200 * np.sin(np.radians(b)), Y + 200 * np.cos(np.radians(b)))])
        for b in (120, 240)
    ]
    streets = gpd.GeoDataFrame(
        {"name": ["Market Street", "7th Street"], "highway": "residential"},
        geometry=rays, crs=_diagonal().crs,
    )  # fmt: skip
    out = movement.Bearings(streets, NAMES).leg_streets(Point(X, Y))
    ways = [((b + 180) % 360, name) for b, name in out.items()]
    sorted_ways = [((b + 180) % 360, out[b]) for b in sorted(out)]
    assert _settled(0.0, ways, {}) == _settled(0.0, sorted_ways, {}) == (300.0, "named", MARKET)


def test_the_nearest_street_is_taken_as_near_as_the_map_takes_it():
    from bike_safety_ca.report import movement

    assert movement.SNAP_WITHIN_DEG == choice.NEAREST_WITHIN_DEG
    assert choice.FROM_A_DRIVEWAY <= set(standard.MOVEMENTS)


def test_the_pop_up_says_how_each_street_was_chosen():
    """An entry whose street the report does not name keeps how it was chosen, and the pop-up
    gives that reason, by the road user's number."""
    from test_movement_page import _node, _page_script

    party = pd.Series(
        {"kind": "car or truck", "heading": 0.0, "movement": "straight", "at_fault": False,
         "age_min": None, "age_max": None}
    )  # fmt: skip

    def entry(way: float, how: str) -> dict[str, Any]:
        return movement.party_entry(party, [0.0, 90.0], 18, chosen=(way, how))

    assert "u" not in entry(20.0, "report")
    assert "u" not in entry(0.0, "ended")  # the nearest street all the same: no note
    row = _rows(OAKLAND)["corner"]
    row["p"] = [entry(20.0, "ended"), entry(30.0, "named"), entry(40.0, "habit"), entry(9, "habit")]
    script = _page_script([row], sites=[], usual=True)
    said = _node(script, "console.log(JSON.stringify(popup(DATA[0])));")
    notes = said.split("Street worked out, and may be wrong:</b> ")[1:]
    assert [n.split(". The report")[0] for n in notes] == [
        "3. car or truck and 4. car or truck",
        "1. car or truck",
        "2. car or truck",
    ]
    assert "not the one nearest it on the map" in notes[0]
    assert "may end here or be one-way" in notes[1]
    assert "nearest street with a name" in notes[2]


def test_the_map_keeps_a_party_on_a_street_that_ends():
    """The chooser with a report's own spelling, and with a street that has no way in."""
    ways = [(180.0, "ELM"), (100.0, "OAK"), (280.0, "OAK"), (5.0, None)]
    votes = pd.DataFrame(
        [
            (s, ns, 0.0, 0.0, f"{s}{i}")
            for s, ns in (("ELM", True), ("OAK", False))
            for i in range(5)
        ],
        columns=["street", "ns", "x", "y", "crash_id"],
    )
    wrote = {str(c): OAKLAND for c in votes.crash_id} | {"new": OAKLAND}
    crash = pd.Series({"crash_id": "new", "street": "OAK ST"})

    def choose(street: str | None, doing: str | None, habits: bool = True) -> tuple:
        party = pd.Series({"heading": 0.0, "street": street, "movement": doing})
        evidence = votes if habits else votes[:0]
        return choice.Chooser(evidence, wrote, NAMES).choose(crash, ways, Point(0, 0), {}, party)

    assert choose(None, "straight") == (0.0, "ended")
    assert choose(None, None, habits=False) == (None, "")  # Oak is 80 from north, Elm 180
    ways = [(180.0, "ELM"), (60.0, "OAK"), (240.0, "OAK"), (5.0, None)]
    assert choose(None, None, habits=False) == (60.0, "named")
    assert choose(None, "backing", habits=False) == (None, "")
    ways = [(180.0, "ELM"), (60.0, "3RD"), (5.0, None)]
    assert choose("THIRD ST", "backing", habits=False) == (60.0, "report")
