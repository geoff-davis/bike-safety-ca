"""The template's opening paragraph of a city report (made-up city)."""

from __future__ import annotations

import copy
from typing import Any

from bike_safety_ca.site import city_report as c


def n(value: float) -> dict[str, Any]:
    return {"value": value, "text": f"{value:g}"}


def made_up(corners: int = 3, kids: int = 2, watch: int = 2) -> dict[str, Any]:
    numbers: dict[str, Any] = {
        "city.listed_bike_crashes": n(12),
        "city.listed_severe_crashes": n(2),
        "city.first_year": {"value": 2015, "text": "2015"},
        "city.last_year": {"value": 2026, "text": "2026"},
        "patterns.total_crashes": n(12),
        "pattern.1.crashes": n(4),
        "pattern.2.crashes": n(8),
        "pattern.3.crashes": n(12),
    }
    entries = []
    for i in range(1, corners + 1):
        numbers[f"corner.{i}.typical_crashes"] = n(0.5)
        entries.append(
            {
                "id": f"corner.{i}",
                "kind": "corner",
                "name": f"Elm Road / Oak Street {i}",
                "figures": {"typical_crashes": f"corner.{i}.typical_crashes"},
                "routes": {"kid_route": i <= kids, "heavy_children": i <= kids},
            }
        )
    return {
        "city": {"id": "testville", "name": "Testville"},
        "records_through": "Nov 2026",
        "years": "2015–2026",
        "entries": entries,
        "watch": [{"id": f"watch.{i}", "place": i} for i in range(1, watch + 1)],
        "patterns": [
            {
                "id": "pattern.1",
                "kind": "hour",
                "label": "3 to 7 pm",
                "crashes": "pattern.1.crashes",
            },
            {
                "id": "pattern.2",
                "kind": "type",
                "label": "broadside crash",
                "crashes": "pattern.2.crashes",
            },
            {
                "id": "pattern.3",
                "kind": "severity",
                "label": "serious or fatal injury",
                "crashes": "pattern.3.crashes",
            },
        ],
        "numbers": numbers,
    }


def summary(facts: dict[str, Any]) -> str:
    return c._summary(c.Facts(facts))


def test_the_opening_says_what_the_corners_are_and_why_they_matter() -> None:
    assert summary(made_up()) == (
        "These 3 corners stand out in Testville: they had 12 police-recorded bike crashes"
        " in 2015–Nov 2026, 2 of them serious or fatal. Three typical corners like these"
        " would see about 1.5 bike crashes in total over the same years. Two of the corners (Elm Road / Oak Street 1 and Elm Road / Oak"
        " Street 2) have high estimated school travel, each with an estimated 50 or more students a"
        " school day on modeled walking or cycling routes to school. Eight of the 12 crashes"
        " were broadside crashes. The report also names 2 places to watch, on weaker"
        " evidence."
    )


def test_the_opening_leaves_out_what_is_not_there() -> None:
    facts = made_up(kids=0, watch=0)
    facts["patterns"][1]["crashes"] = "pattern.1.crashes"  # no pattern stands out
    text = summary(facts)
    assert (
        "school" not in text
        and "children" not in text
        and "watch" not in text
        and "crashes were" not in text
    )
    assert text.endswith("in total over the same years.")


def test_the_opening_for_one_corner_and_for_all_on_children_s_routes() -> None:
    one = summary(made_up(corners=1, kids=1, watch=1))
    assert one.startswith("This corner stands out in Testville: it had 12")
    assert (
        "A typical corner like this would see about 0.5 over the same years. It has high estimated"
        " school travel, with an estimated 50 or more students a school day on modeled walking"
        " or cycling routes to school." in one
    )
    assert "names 1 place to watch" in one
    assert "Both corners have high estimated school travel, each with" in summary(
        made_up(corners=2, kids=2)
    )
    assert "One of the corners, Elm Road / Oak Street 1, has high estimated school travel" in (
        summary(made_up(kids=1))
    )


def test_no_serious_crashes_and_a_majority_pattern() -> None:
    facts = copy.deepcopy(made_up())
    facts["numbers"]["city.listed_severe_crashes"] = n(0)
    facts["numbers"]["pattern.1.crashes"] = n(7)
    facts["numbers"]["pattern.2.crashes"] = n(6)
    text = summary(facts)
    assert "none of them serious or fatal" in text
    assert "Seven of the 12 crashes happened from 3 to 7 pm." in text
    facts["numbers"]["pattern.1.crashes"] = n(11)
    facts["numbers"]["patterns.total_crashes"] = n(20)
    assert "Of the 20 crashes, 11 happened from 3 to 7 pm." in summary(facts)


def test_heavily_used_by_children_is_fifty_modelled_school_trips_a_day() -> None:
    from bike_safety_ca.actions import facts as F

    def use(walk: float, bike: float) -> F.RouteUse:
        key = ("study", "school-1")
        return F.RouteUse(
            destinations={key: {"walk": walk, "bike": bike}, ("study", "shop"): {"walk": 500}},
            names={key: "Elm School", ("study", "shop"): "Downtown"},
            schools={key},
        )

    numbers = F.Numbers()
    busy = F._school_facts(numbers, "watch.1", [use(20, 50)])
    assert busy["heavy_children"] and numbers.held["watch.1.school_trips"]["value"] == 50
    assert busy["school_mode"] == "cycling"
    # Trips to other places do not count: 500 to downtown, 49 to school.
    quiet = F._school_facts(numbers, "watch.2", [use(20, 49)])
    assert quiet["kid_route"] and not quiet["heavy_children"] and "school_trips" not in quiet
    # The modes model the same students, so they are never added: 30 walking and 30
    # cycling is 30 students, not 60 (Geoff, 2026-12-14).
    both = F._school_facts(numbers, "watch.3", [use(30, 30)])
    assert not both["heavy_children"]


def test_next_steps_cover_route_findings_places_to_watch_and_riskiest_corners() -> None:
    from bike_safety_ca.actions import facts as F

    entry: dict[str, Any] = {"id": "corner.1", "kind": "corner", "routes": {"kid_route": True}}
    entry |= {"_severe": False, "shared_conflict": False}
    watch = [
        {"id": "watch.1", "place": 1, "routes": {"heavy_children": False}},
        {"id": "watch.2", "place": 2, "routes": {"heavy_children": True}},
    ]
    found = {"places": [{"kind": "crossing"}]}
    made = {s["step"]: s["for"] for s in F.steps([entry], watch, found, [{"id": "risk.1"}])}
    assert made["srts_funding"] == ["corner.1"]  # still any modeled school route
    assert made["walk_audit"] == ["route_findings"] and made["risk_review"] == ["modelled_risk"]
    assert made["watch_recheck"] == ["watch"] and made["watch_visit"] == ["watch.2"]
    held = made_up()
    held["next_steps"] = [
        {"id": f"step.{k}", "step": k, "text": F.STEPS[k], "for": v} for k, v in made.items()
    ]
    page = c._steps(c.Facts(held), {"corner.1": "1"})
    assert "(place to watch 2)" in page and "(the model&#x27;s riskiest corners)" in page
    assert "(places to watch)" in page and "(the route studies&#x27; findings)" in page
    # No route findings, places to watch or riskiest corners: none of those steps.
    plain = {s["step"] for s in F.steps([entry])}
    assert plain == {"srts_funding", "plan_check"}


def test_a_crossing_found_for_walking_and_for_cycling_is_given_once() -> None:
    def crossing(mode: str, lon: float, where: str = "Pepper Drive and Elm Road") -> Any:
        return {
            "study": "Downtown",
            "mode": mode,
            "kind": "crossing",
            "where": where,
            "why": "crossing Elm Road: 4 or more lanes to cross (+1)"
            + ("; no marked crosswalk (+1)" if mode == "walk" else ""),
            "lat": 37.0,
            "lon": lon,
            "people": f"{mode}.people",
        }

    other = {"study": "Downtown", "mode": "walk", "kind": "street", "where": "Elm Road"}
    places = [
        crossing("walk", -122.0),
        other,
        crossing("bike", -122.0001, "Elm Road and Pepper Drive"),
    ]
    merged = c._merged(places)
    assert len(merged) == 2 and merged[0]["mode"] == "both"
    assert merged[0]["modes"] == {"walk": "walk.people", "bike": "bike.people"}
    assert (
        merged[0]["why"].count("4 or more lanes") == 1 and "no marked crosswalk" in merged[0]["why"]
    )
    held = made_up()
    held["numbers"] |= {"walk.people": n(40), "bike.people": n(25)}
    said = c._people(c.Facts(held), merged[0])
    assert said == (
        " It is on about 40 people's modeled walking routes and about 25 people's"
        " modeled cycling routes."
    )
    # Far apart, or another study's: kept apart.
    far = crossing("bike", -122.01)
    far["where"] = "Elm Road and Oak Street"
    assert len(c._merged([crossing("walk", -122.0), far])) == 2


def test_a_corner_heavily_used_by_children_names_the_map_with_most_of_its_school_trips() -> None:
    from bike_safety_ca.actions import facts as F

    big, small = ("/s/schools", "elm"), ("/s/downtown", "oak")
    use = F.RouteUse(
        destinations={big: {"walk": 40, "bike": 25}, small: {"walk": 30}},
        names={big: "Elm School", small: "Oak School"},
        schools={big, small},
        studies={
            "/s/schools": {
                "study": "Town schools",
                "runs": {"walk": "walk-child", "bike": "bike-kid"},
            },
            "/s/downtown": {"study": "Downtown", "runs": {"walk": "walk-adult"}},
        },
    )
    numbers = F.Numbers()
    out = F._school_facts(numbers, "watch.1", [use], [(37.4, -122.1)])
    # 40 walking trips on the schools study beat 30 on downtown and 25 cycling.
    assert out["school_map"] == {
        "study": "Town schools",
        "run": "walk-child",
        "lat": 37.4,
        "lon": -122.1,
    }
    # Without the corner's place, no map is named; nor below the heavy-use line.
    assert "school_map" not in F._school_facts(numbers, "watch.2", [use])
    light = F.RouteUse(
        destinations={big: {"walk": 10}}, schools={big}, studies=use.studies, names=use.names
    )
    assert "school_map" not in F._school_facts(numbers, "watch.3", [light], [(37.4, -122.1)])


def test_school_trips_are_the_mode_with_more_never_the_two_added() -> None:
    """The school count is the larger mode's, each mode rounded on its own, and a
    corridor's comes from one corner (Geoff, 2026-12-14: the modes model the same
    students)."""
    from bike_safety_ca.actions import facts as F

    def use(walk: float, bike: float) -> F.RouteUse:
        key = ("study", "school-1")
        destinations = {key: {"walk": walk, "bike": bike}}
        return F.RouteUse(destinations=destinations, names={key: "Elm School"}, schools={key})

    numbers = F.Numbers()
    one = use(17.6, 215.6)
    out = F._school_facts(numbers, "corner.1", [one])
    assert numbers.held["corner.1.school_walk_trips"]["value"] == 18
    assert numbers.held["corner.1.school_bike_trips"]["value"] == 216
    assert numbers.held["corner.1.school_trips"]["value"] == 216 == round(one.kid_people)
    assert out["school_mode"] == "cycling"
    # A corridor: one corner walks most, the other cycles most. Its school count is the
    # corner with the most in one mode, not the largest of each mode put together.
    walker, cyclist = use(70, 10), use(15, 60)
    F._school_facts(numbers, "corner.2", [walker, cyclist])
    assert numbers.held["corner.2.school_trips"]["value"] == 70
    assert numbers.held["corner.2.school_bike_trips"]["value"] == 10
    # A mode under SHOWN_TRIPS a day is not counted (a family or two's routes).
    F._school_facts(numbers, "corner.3", [use(F.SHOWN_TRIPS - 1, 60)])
    assert "corner.3.school_walk_trips" not in numbers.held
    assert numbers.held["corner.3.school_trips"]["value"] == 60
    # A tie goes to walking.
    assert F._school_facts(F.Numbers(), "corner.4", [use(60, 60)])["school_mode"] == "walking"
    # TC-05: the cutoff comes before rounding, in a corridor's corner table as in the
    # corner's own school facts: 9.9 is not shown, 10 is.
    import pandas as pd

    row = pd.Series({"observed_bike_crashes": 1, "background_bike_crashes": 0.5})
    for people, shown in ((F.SHOWN_TRIPS - 0.1, False), (float(F.SHOWN_TRIPS), True)):
        corner = F.Corner(row, [], use(people, 0.0))
        ids = F._one_corner(F.Numbers(), "c", corner)
        assert ("school_trips" in ids) is shown
        out = F._school_facts(F.Numbers(), "c", [use(people, 0.0)])
        assert ("school_walk_trips" in out) is shown


def test_the_school_map_is_the_counted_mode_s() -> None:
    """TC-03: the badge's map shows the mode its count is from, not another mode that has
    more in one study."""
    from bike_safety_ca.actions import facts as F

    a, b = ("/s/a", "elm"), ("/s/b", "oak")
    use = F.RouteUse(
        destinations={a: {"walk": 30, "bike": 49}, b: {"walk": 30}},
        names={a: "Elm School", b: "Oak School"},
        schools={a, b},
        studies={
            "/s/a": {"study": "Elm", "runs": {"walk": "w1", "bike": "b1"}},
            "/s/b": {"study": "Oak", "runs": {"walk": "w2"}},
        },
    )
    out = F._school_facts(F.Numbers(), "corner.1", [use], [(1.0, 2.0)])
    assert out["school_mode"] == "walking" and out["heavy_children"]  # 60 walking
    assert out["school_map"]["run"] in ("w1", "w2")


def test_a_corner_s_trips_never_add_modes_or_overlapping_destinations() -> None:
    """Geoff, 2026-12-14: a corner's trips are the most people on routes to one
    destination in one mode; destinations add up only within a ``nearest`` group, where
    each home goes to one member."""
    from bike_safety_ca.actions import facts as F

    a, b, c, school = ("/s/x", "a"), ("/s/x", "b"), ("/s/x", "c"), ("/s/y", "elm")
    use = F.RouteUse(
        destinations={
            a: {"walk": 300, "bike": 200},
            b: {"walk": 250},
            c: {"bike": 400},
            school: {"walk": 500, "bike": 100},
        },
        names={a: "Alpha", b: "Beta", c: "Gamma", school: "Elm School"},
        kinds={a: "station", b: "station", c: "station", school: "school"},
    )
    # Without groups: the single largest, Elm School walking, not 1,750 in all.
    assert use.busiest() == (500, "walk", [school])
    assert use.demand == 500
    # Alpha and Beta share their homes' nearest station: 300 + 250 walking.
    use.groups = {a: "rail", b: "rail"}
    assert use.busiest() == (550, "walk", [a, b])
    top = F.busiest_trips([F.RouteUse(), use])
    assert (top.people, top.mode, top.names, top.kinds, top.corner) == (
        550,
        "walk",
        ("Alpha", "Beta"),
        ("station",),
        1,
    )
    # A group is one study's: the same name in another study is another group.
    use.groups[school] = "rail"
    assert use.busiest()[0] == 550
    assert F.busiest_trips([]) == F.Busiest() and F.RouteUse().busiest() == (0.0, "", [])
    numbers = F.Numbers()
    facts = F._trips_facts(numbers, "corner.1", top)
    assert facts["trips_mode"] == "walking" and facts["trips_to"] == ["Alpha", "Beta"]
    assert numbers.held["corner.1.trips"]["value"] == 550
    assert "2 destinations" in numbers.held["corner.1.trips"]["unit"]
    # TC-04: a group's count is not said to be one destination's, in the writer's slot
    # words as in the rule for places to watch.
    from bike_safety_ca.actions import narrative_slots

    words = dict(narrative_slots.LABELS)
    assert "nearest-of group" in words[r"\.trips$"][1]
    assert "nearest-of group" in words[r"heavy_use_trips$"][1]


def test_trips_in_all_name_only_the_destinations_studied() -> None:
    """CR-02: "other destinations" only where a study covers some."""
    held = made_up(corners=1, kids=0)
    held["numbers"]["corner.1.trips"] = n(233)
    entry = held["entries"][0] | {"trips": "corner.1.trips", "destination_kinds": ["school"]}
    line = c._routes(c.Facts(held), entry)
    assert "on modeled routes to schools (modeled" in line and "other" not in line
    entry["destination_kinds"] = ["downtown", "other", "school"]
    line = c._routes(c.Facts(held), entry)
    assert "to downtown, other destinations and schools" in line


def test_a_partial_last_month_is_said_wherever_the_years_are() -> None:
    """CR-14: "into Dec 2026" in the masthead, and "part of Dec 2026" in each count."""
    held = made_up()
    held["records_through"] = "Dec 2026"
    assert c._years(c.Facts(held)) == "2015–Dec 2026"
    held["records_partial"] = True
    assert c._years(c.Facts(held)) == "2015–part of Dec 2026"
    # Records that end before the last year's own months stay as the year alone.
    held["records_through"] = "Nov 2025"
    assert c._years(c.Facts(held)) == "2015–2026"


def test_a_corridor_s_trips_school_map_and_destinations_come_from_one_corner() -> None:
    """RRF-01, RRF-02: the trips in all and the kinds named come from the busiest corner,
    and the school badge's map from the corner its count is from."""
    from bike_safety_ca.actions import facts as F

    elm, pine, station = ("/s/a", "elm"), ("/s/b", "pine"), ("/s/c", "station")
    first = F.RouteUse(
        destinations={elm: {"walk": 60, "bike": 20}},
        names={elm: "Elm School"},
        kinds={elm: "school"},
        schools={elm},
        studies={"/s/a": {"study": "Elm schools", "runs": {"walk": "w1", "bike": "b1"}}},
    )
    second = F.RouteUse(
        destinations={pine: {"bike": 49}, station: {"walk": 10}},
        names={pine: "Pine School", station: "Station"},
        kinds={pine: "school", station: "station"},
        schools={pine},
        studies={"/s/b": {"study": "Pine schools", "runs": {"bike": "b2"}}},
    )
    top = F.busiest_trips([first, second])
    # Elm's 60 walking beats Pine's 49 cycling and 10 walking: no corner adds its modes.
    assert (top.people, top.kinds, top.corner) == (60, ("school",), 0)
    out = F._school_facts(F.Numbers(), "corner.1", [first, second], [(1.0, 2.0), (3.0, 4.0)])
    # The count is the first corner's 60; its map is that corner's study, not Pine's.
    assert out["school_map"] == {"study": "Elm schools", "run": "w1", "lat": 1.0, "lon": 2.0}


def test_a_corridor_names_the_corner_each_count_is_from() -> None:
    """RRF-03: when a corridor's school trips and its trips in all come from different
    corners, each count names its own corner, so they do not read as one tally."""
    from bike_safety_ca.actions import facts as F

    elm, station = ("/s/a", "elm"), ("/s/c", "station")
    school = F.RouteUse(
        destinations={elm: {"walk": 60, "bike": 20}},
        names={elm: "Elm School"},
        kinds={elm: "school"},
        schools={elm},
    )
    busy = F.RouteUse(
        destinations={station: {"walk": 100}},
        names={station: "Station"},
        kinds={station: "station"},
    )
    numbers = F.Numbers()
    routes = F._school_facts(numbers, "corner.1", [school, busy], (), ["A St / 1st", "A St / 2nd"])
    assert routes["school_corner"] == "A St / 1st"
    top = F.busiest_trips([school, busy])
    assert (top.people, top.kinds, top.corner) == (100, ("station",), 1)
    held = made_up(corners=1, kids=0)
    held["numbers"] |= numbers.held
    held["numbers"]["corner.1.trips"] = n(100)
    entry = held["entries"][0] | {
        "kind": "corridor",
        "trips": "corner.1.trips",
        "destination_kinds": list(top.kinds),
        "trips_mode": "walking",
        "trips_to": ["Station"],
        "trips_corner": "A St / 2nd",
        "routes": routes | {"schools": ["Elm School"]},
    }
    line = c._routes(c.Facts(held), entry)
    assert "60 students a school day on modeled walking routes to school at A St / 1st" in line
    assert "people's modeled walking routes to Station pass through A St / 2nd each day" in line
    # One corner alone names none.
    alone = F._school_facts(F.Numbers(), "corner.2", [school], (), ["A St / 1st"])
    assert "school_corner" not in alone


def test_the_list_says_how_it_is_ordered_and_who_is_a_child() -> None:
    """CR-11: the order and the severity point are said where the list starts, and the
    child age only where the facts carry it; CR-15: the rounding note."""
    held = made_up()
    said = c.order(c.Facts(held))
    assert "extra bike crashes (recorded minus typical), plus one for each serious" in said
    assert "fewer crashes can come before one with more" in said and "child" not in said
    held["child_max_age"] = 18
    assert c.order(c.Facts(held)).endswith(" A child cyclist is one aged 18 or under.")
    assert "added before rounding" in c._rounded_note()


def test_the_child_age_is_the_one_the_crash_map_was_drawn_with(tmp_path) -> None:
    """RW-02: the age comes from the map holding the counts, not the config as it is now."""
    from bike_safety_ca.actions import facts as F

    page = tmp_path / "crash-map.html"
    page.write_text('<select id="who"><option value="child">16 or under</option></select>')
    assert F.map_child_age(page) == 16
    page.write_text("<p>no age filter</p>")
    assert F.map_child_age(page) is None
    assert F.map_child_age(None) is None


def test_a_corridor_is_placed_by_its_highest_ranked_corner() -> None:
    """RW-01: said only where a group of corners is listed."""
    held = made_up()
    assert "highest-ranked corner" not in c.order(c.Facts(held))
    held["entries"][1]["kind"] = "corridor"
    assert "placed by its highest-ranked corner." in c.order(c.Facts(held))


def test_residents_route_rule_promises_no_modelled_changes() -> None:
    """CR-10: the residents' version leaves the studies' changes out, so its rule does not
    promise them."""
    from bike_safety_ca.site import advocate_report as A

    held = made_up() | {
        "route_findings": {"rule": "... and the change of each kind ...", "places": []}
    }
    out = A.residents_facts(held)
    assert out["route_findings"]["rule"] == A.RESIDENTS_RULE
    assert "change of each kind" not in A.RESIDENTS_RULE
    assert held["route_findings"]["rule"].startswith("...")  # the staff facts are left as they are


def test_a_crossing_of_a_street_is_not_said_twice() -> None:
    """CR-10: "Crossing of Bush Street" reads "a hard crossing of Bush Street"."""
    facts = c.Facts(made_up())
    place = {"kind": "crossing", "mode": "walk", "where": "Crossing of Bush Street", "why": ""}
    line = c._place(facts, place)
    assert "a hard crossing of Bush Street" in line and "Crossing of" not in line
    other = c._place(facts, {**place, "where": "Main St / Oak Ave"})
    assert "a hard crossing at Main St / Oak Ave" in other


def test_a_modelled_change_at_a_crossing_is_at_the_crossing() -> None:
    """CR-10: a change at "Crossing of Arastradero Road" is "at the crossing of" it."""
    held = made_up()
    held["numbers"]["b.helped"] = n(40)
    barrier = {
        "key": "k",
        "rank": 1,
        "mode": "bike",
        "treatment": "signal or crossing beacon",
        "label": "Crossing of Arastradero Road near Clemo Avenue",
        "along": True,
        "helped": "b.helped",
    }
    line = c._barrier(c.Facts(held), barrier)
    assert "beacon at the crossing of Arastradero Road near Clemo Avenue" in line
    assert "on Crossing" not in line
    along = c._barrier(c.Facts(held), {**barrier, "label": "Oak Street"})
    assert "beacon on Oak Street" in along


def test_a_trip_count_under_the_floor_is_not_given() -> None:
    """Fewer than SHOWN_TRIPS modeled trips a day is a family or two's routes: no count
    is given for it, in all or at a route study's place (Geoff, 2026-12-14)."""
    from bike_safety_ca.actions import facts as F

    held = made_up(corners=1, kids=0)
    held["numbers"]["corner.1.trips"] = n(F.SHOWN_TRIPS - 1)
    entry = held["entries"][0] | {"trips": "corner.1.trips", "destination_kinds": ["school"]}
    assert "trips in all" not in c._routes(c.Facts(held), entry)
    held["numbers"]["corner.1.trips"] = n(F.SHOWN_TRIPS)
    assert "trips in all" in c._routes(c.Facts(held), entry)
    held["numbers"]["p.people"] = n(F.SHOWN_TRIPS - 1)
    held["numbers"]["p.walk"] = n(F.SHOWN_TRIPS - 1)
    held["numbers"]["p.bike"] = n(F.SHOWN_TRIPS + 5)
    facts = c.Facts(held)
    assert c._people(facts, {"people": "p.people"}) == ""
    said = c._people(facts, {"modes": {"walk": "p.walk", "bike": "p.bike"}})
    assert "cycling" in said and "walking" not in said


def test_one_listed_corner_has_no_shared_patterns_and_its_crashes_are_at_it() -> None:
    """With a single corner, "shared" patterns restate its own crashes, and the headline
    says its crashes are "at it" (Geoff, 2026-12-14: San Mateo)."""
    held = made_up(corners=1, kids=0)
    held["patterns"] = [{"label": "broadside", "corners": "p.c", "crashes": "p.n", "share": "p.s"}]
    held["numbers"] |= {
        "p.c": n(1),
        "p.n": n(2),
        "p.s": n(50),
        "patterns.total_crashes": n(4),
        "city.listed": n(1),
        "city.listed_places": n(1),
        "city.listed_bike_crashes": n(4),
    }
    facts = c.Facts(held)
    assert c._patterns(facts) == ""
    assert "bike crashes at it<" in c._headline(facts)
    held["numbers"] |= {"city.listed": n(2), "city.listed_places": n(2)}
    facts = c.Facts(held)
    assert "What the crashes at" in c._patterns(facts)
    assert "bike crashes at them<" in c._headline(facts)


def test_the_plan_check_names_the_citys_plan() -> None:
    """The plan-check step names the city's own plan, a draft said as one (Geoff,
    2026-12-14: not every plan is an active transportation plan)."""
    from bike_safety_ca.actions import facts as F

    held = made_up(corners=1, kids=0)
    held["next_steps"] = [
        {"id": "step.plan_check", "step": "plan_check", "text": F.STEPS["plan_check"], "for": []}
    ]
    assert "adopted active transportation plan" in c._steps(c.Facts(held), {})
    held["plan_name"] = "Town Bicycle Master Plan (2020)"
    said = c._steps(c.Facts(held), {})
    assert "plan, the Town Bicycle Master Plan (2020), and its capital" in said
    held["plan_draft"] = True
    said = c._steps(c.Facts(held), {})
    assert "Plan (2020), a draft, and its capital" in said and "been adopted" in said
    held["plan_name"] = "Town Plan (draft, 2026)"
    assert "(draft, 2026) and its capital" in c._steps(c.Facts(held), {})


def test_a_walking_finding_on_a_cycling_projects_street_says_so() -> None:
    """A plan item for the other mode only is the plan's project on the street, not a
    match for the finding (Geoff, 2026-12-14)."""
    held = made_up(corners=1, kids=0)
    held["plan_lines"] = {
        "plan": {"plan": "Town Plan", "url": "https://example.org/p.pdf", "page_links": True},
        "entries": {"r1": [{"street": "Elm St", "type": "bike", "page": 3, "id": "B1"}]},
    }
    facts = c.Facts(held)
    assert "(Near a cycling project in the city's plan:" in c._plan_note(facts, ["r1"], "walk")
    assert "on this street" not in c._plan_note(facts, ["r1"], "walk")
    assert "(In the city's plan" in c._plan_note(facts, ["r1"], "bike")
    held["plan_lines"]["entries"]["r1"].append(
        {"street": "Elm St", "type": "walk", "page": 4, "id": "W1"}
    )
    assert "(In the city's plan" in c._plan_note(c.Facts(held), ["r1"], "walk")
