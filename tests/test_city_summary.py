"""The template's opening paragraph of a city report (made-up city)."""

from __future__ import annotations

import copy
from importlib import resources
from pathlib import Path
from typing import Any

from bike_safety_ca.site import city_report as c


def n(value: float) -> dict[str, Any]:
    return {"value": value, "text": f"{value:g}"}


def made_up(corners: int = 3, kids: int = 2, few: int = 0) -> dict[str, Any]:
    """A made-up city's facts: ``corners`` listed intersections, the first ``kids`` on
    busy school routes, the last ``few`` resting on too few crashes to be sure."""
    numbers: dict[str, Any] = {
        "city.listed": n(corners),
        "city.listed_few": n(few),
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
                "corners": [
                    {
                        "name": f"Elm Road / Oak Street {i}",
                        **(
                            {"few": "Only 2 crashes: too few to be sure."}
                            if i > corners - few
                            else {}
                        ),
                    }
                ],
            }
        )
    return {
        "city": {"id": "testville", "name": "Testville"},
        "records_through": "Nov 2026",
        "years": "2015–2026",
        "entries": entries,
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
    # Plain wording (2026-12-14): who recorded what, one idea a sentence, counts in digits.
    # Report-wording pass (2026-12-20): what the list is and what a similar intersection
    # is come first, the model is named with its figure, and no sentence opens on a bare
    # count. The figures are as before.
    assert summary(made_up()) == (
        "This report lists 3 intersections in Testville where police recorded more bike"
        " crashes than at similar intersections. A similar intersection is one with the same"
        " kinds of streets, traffic and surroundings. Police recorded 12 bike crashes at them"
        " from 2015 through Nov 2026. Of those, 2 were serious or fatal. By the site's crash"
        " model, similar intersections would usually have about 1.5 bike crashes in total"
        " over the same years. Of the 3 intersections, 2 are on estimated busy school routes:"
        " Elm Road / Oak Street 1 and Elm Road / Oak Street 2. The walking or cycling routes"
        " to school of an estimated 50 or more students pass through each of them every"
        " school day. These routes are modeled, not counted. Of the 12 bike crashes, 8 were"
        " broadside crashes."
    )
    # Where the page has said what the list is (the residents' opening), the counts lead.
    assert c._summary(c.Facts(made_up()), introduced=True).startswith(
        "Police recorded 12 bike crashes at these 3 intersections in Testville from 2015"
    )


def test_the_opening_says_how_many_rest_on_too_few_crashes() -> None:
    """Geoff, 2026-12-20: the corners on 2 crashes join the numbered places, so the opening
    does not count them as strong evidence: it says how many there are."""
    text = summary(made_up(corners=10, kids=0, few=8))
    assert (
        # Report-wording pass (2026-12-20): not led by a bare count.
        "similar intersections would usually have about 5.0 bike crashes in total over the same"
        " years. At 8 of the 10 intersections, police recorded only 2 bike crashes or fewer"
        " each: too few to be sure. They are listed after the others." in text
    )
    assert "At 1 of the 3 intersections, police recorded only 2 bike crashes or fewer: too few" in (
        summary(made_up(few=1))
    )
    assert "Both intersections had only 2 bike crashes or fewer each" in summary(
        made_up(corners=2, kids=0, few=2)
    )
    assert "It had only 2 bike crashes or fewer: too few to be sure." in summary(
        made_up(corners=1, kids=0, few=1)
    )
    # Where every such corner's count is known and the same, the count itself.
    facts = made_up(corners=3, kids=0, few=2)
    for i in (2, 3):
        facts["entries"][i - 1]["figures"]["bike_crashes"] = f"corner.{i}.bike_crashes"
        facts["numbers"][f"corner.{i}.bike_crashes"] = n(2)
    assert "At 2 of the 3 intersections, police recorded only 2 bike crashes each: too" in (
        summary(facts)
    )
    # A group of intersections takes its best corner's place, so one on too few crashes
    # inside it can come before the others: "listed after the others" is not said then.
    facts["entries"][0]["kind"] = "corridor"
    facts["entries"][0]["corners"].append({"name": "x", "few": "Only 2 crashes."})
    facts["numbers"]["city.listed_few"] = n(3)
    facts["numbers"]["city.listed"] = n(4)
    assert "too few to be sure." in summary(facts) and "after the others" not in summary(facts)


def test_the_opening_leaves_out_what_is_not_there() -> None:
    facts = made_up(kids=0)
    facts["patterns"][1]["crashes"] = "pattern.1.crashes"  # no pattern stands out
    text = summary(facts)
    assert (
        "school" not in text
        and "children" not in text
        and "too few" not in text
        and "bike crashes," not in text
    )
    assert text.endswith("in total over the same years.")


def test_the_opening_for_one_corner_and_for_all_on_children_s_routes() -> None:
    one = summary(made_up(corners=1, kids=1))
    # Report-wording pass (2026-12-20): what the list is first, then its counts.
    assert one.startswith("This report lists one intersection in Testville where police")
    assert "Police recorded 12 bike crashes at it from 2015" in one
    # An estimate below 1 says so before the figure.
    assert (
        "a similar intersection would usually have fewer than 1 (about 0.5) over the same"
        " years. It is on an estimated busy school route. The walking or cycling routes to"
        " school of an estimated 50 or more students pass through it every school day. These"
        " routes are modeled, not counted." in one
    )
    # Review RW-01 (report-wording pass, 2026-12-20): the noun is said, as the sentence
    # before can be about the places with too few crashes ("They are listed after ...").
    assert "Both intersections are on estimated busy school routes. The walking" in summary(
        made_up(corners=2, kids=2)
    )
    assert (
        "One of the 3 intersections, Elm Road / Oak Street 1, is on an estimated busy school"
        " route." in summary(made_up(kids=1))
    )
    mixed = summary(made_up(corners=3, kids=1, few=2))
    assert (
        "They are listed after the others. One of the 3 intersections, Elm Road / Oak Street"
        " 1, is on an estimated busy school route." in mixed
    )


def test_no_serious_crashes_and_a_majority_pattern() -> None:
    facts = copy.deepcopy(made_up())
    facts["numbers"]["city.listed_severe_crashes"] = n(0)
    facts["numbers"]["pattern.1.crashes"] = n(7)
    facts["numbers"]["pattern.2.crashes"] = n(6)
    text = summary(facts)
    assert "None was serious or fatal." in text
    # Digits, never a count in words (the same form whatever the count).
    assert "Of the 12 bike crashes, 7 happened from 3 to 7 pm." in text
    facts["numbers"]["pattern.1.crashes"] = n(11)
    facts["numbers"]["patterns.total_crashes"] = n(20)
    assert "Of the 20 bike crashes, 11 happened from 3 to 7 pm." in summary(facts)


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


def test_next_steps_cover_route_findings_few_crash_places_and_riskiest_corners() -> None:
    from bike_safety_ca.actions import facts as F

    entry: dict[str, Any] = {
        "id": "corner.1",
        "kind": "corner",
        "routes": {"kid_route": True, "heavy_children": True},
    }
    entry |= {"_severe": False, "shared_conflict": False}
    # Places on too few crashes to be sure (Geoff, 2026-12-20: in the main list): looked at
    # again when new records arrive, in place of a safety study; one on a busy school route
    # still goes to the Safe Routes to School team.
    few = [
        {**entry, "id": f"corner.{i}", "corners": [{"few": "Only 2 crashes."}], "routes": r}
        for i, r in ((2, {"heavy_children": False}), (3, {"heavy_children": True}))
    ]
    found = {"places": [{"kind": "crossing"}]}
    made = {s["step"]: s["for"] for s in F.steps([entry, *few], found, [{"id": "risk.1"}])}
    assert made["srts_funding"] == ["corner.1", "corner.3"]
    assert made["few_recheck"] == ["corner.2", "corner.3"] and "safety_study" not in made
    # The Safe Routes to School step is for the places on busy school routes, the ones the
    # opening counts, a group among them; a quieter school route has the safety study.
    quiet = {**entry, "id": "corner.2", "routes": {"kid_route": True, "heavy_children": False}}
    group = {**entry, "id": "corridor.3", "kind": "corridor"}
    some = {s["step"]: s["for"] for s in F.steps([entry, quiet, group])}
    assert some["srts_funding"] == ["corner.1", "corridor.3"]
    assert some["safety_study"] == ["corner.2"] and some["corridor_study"] == ["corridor.3"]
    assert made["walk_audit"] == ["route_findings"] and made["risk_review"] == ["modelled_risk"]
    held = made_up()
    held["next_steps"] = [
        {"id": f"step.{k}", "step": k, "text": F.STEPS[k], "for": v} for k, v in made.items()
    ]
    page = c._steps(c.Facts(held), {"corner.1": "1", "corner.2": "2", "corner.3": "3"})
    # A group of intersections alone on a busy route reads as a place too.
    alone = [{**entry, "id": "corridor.3", "kind": "corridor"}]
    steps = [
        {"id": f"step.{s['step']}", "step": s["step"], "text": s["text"], "for": s["for"]}
        for s in F.steps(alone)
    ]
    grouped = c._steps(c.Facts({**held, "next_steps": steps}), {"corridor.3": "3"})
    assert "<strong>Place 3:</strong> bring this place to the schools" in grouped
    assert "intersection to the schools" not in grouped
    # Each step starts with what it is for: the places by number, or a section by its heading.
    assert (
        "<strong>Places 2 and 3:</strong> look at them again when new crash records arrive."
        " Each rests on too few crashes to be sure." in page
    )
    assert (
        "<strong>Risky intersections, where the model expects the most bike crashes:</strong>"
        " consider them for a safety review" in page
    )
    assert "<strong>Route-study findings:</strong> ask city staff to include" in page
    assert "<strong>Places 1 and 3:</strong> bring these places to the schools" in page
    assert "<strong>All places:</strong> compare the list with" in page
    assert "<h2>Suggested next steps</h2>" in page
    # In the two-page briefing those sections may be cut to fit, so their steps point to
    # the full report; a step for listed places does not.
    brief = c._steps(c.Facts(held), {"corner.1": "1", "corner.2": "2", "corner.3": "3"}, brief=True)
    assert "most bike crashes (in the full report):</strong>" in brief
    assert "<strong>Places 2 and 3:</strong> look at them again" in brief
    assert "<strong>Places 1 and 3:</strong>" in brief and "<strong>All places:</strong>" in brief
    # No route findings, few-crash places or riskiest corners: none of those steps.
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
        " It is on about 40 people's estimated walking routes and about 25 people's"
        " estimated cycling routes."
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
    # words as in the rule for a place's trips.
    from bike_safety_ca.actions import narrative_slots

    words = dict(narrative_slots.LABELS)
    assert "or one group of destinations" in words[r"\.trips$"][1]
    assert "or one group of destinations" in words[r"heavy_use_trips$"][1]


def test_trips_in_all_name_only_the_destinations_studied() -> None:
    """CR-02: "other destinations" only where a study covers some."""
    held = made_up(corners=1, kids=0)
    held["numbers"]["corner.1.trips"] = n(233)
    entry = held["entries"][0] | {"trips": "corner.1.trips", "destination_kinds": ["school"]}
    line = "".join(c._routes(c.Facts(held), entry))
    assert "on estimated routes to schools." in line and "other" not in line
    entry["destination_kinds"] = ["downtown", "other", "school"]
    line = "".join(c._routes(c.Facts(held), entry))
    assert "to downtown, other destinations and schools" in line


def test_a_partial_last_month_is_said_wherever_the_years_are() -> None:
    """CR-14: "into December 2026" in the masthead and wherever the years are given;
    "through" a last month the records hold in full."""
    held = made_up()
    held["records_through"] = "December 2026"
    assert c._years(c.Facts(held)) == "2015 through December 2026"
    held["records_partial"] = True
    assert c._years(c.Facts(held)) == "2015 into December 2026"
    assert c._span(c.Facts(held)) == "from 2015 into December 2026"
    assert c._covers(c.Facts(held)) == "The counts run from 2015 into December 2026."
    # Records that end before the last year's own months stay as the year alone.
    held["records_through"] = "Nov 2025"
    assert c._years(c.Facts(held)) == "2015 through 2026"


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
    line = "".join(c._routes(c.Facts(held), entry))
    assert (
        "The walking routes to school of an estimated 60 students pass through A St / 1st each"
        " school day." in line
    )
    assert "people's estimated walking routes to Station pass through A St / 2nd each day" in line
    # One corner alone names none.
    alone = F._school_facts(F.Numbers(), "corner.2", [school], (), ["A St / 1st"])
    assert "school_corner" not in alone


def test_the_list_says_how_it_is_ordered_and_who_is_a_child() -> None:
    """CR-11: the order and the severity point are said where the list starts, and the
    child age only where the facts carry it; CR-15: the rounding note."""
    held = made_up()
    said = c.order(c.Facts(held))
    assert said == (
        # Short plain sentences, the same points (coordinator, 2026-12-20): the order
        # is the model's extra crashes, not a place's own count.
        "Places are in the same order as on the site. They are ordered by how many more"
        " bike crashes the model expects at each than at a similar intersection, not by"
        " their own count. A serious or fatal crash is noted at its place but does not"
        " move it up."
    )
    held["child_max_age"] = 18
    assert c.order(c.Facts(held)).endswith(
        " \u201cChild cyclist\u201d means a rider aged 18 or under."
    )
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
    assert "highest-ranked" not in c.order(c.Facts(held))
    held["entries"][1]["kind"] = "corridor"
    assert (
        "Some places are a group of intersections along one street. A group takes the rank of"
        " its highest-ranked intersection." in c.order(c.Facts(held))
    )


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
    """CR-10: "Crossing of Bush Street" reads "a difficult crossing of Bush Street"."""
    facts = c.Facts(made_up())
    place = {"kind": "crossing", "mode": "walk", "where": "Crossing of Bush Street", "why": ""}
    line = c._place(facts, place)
    assert "a difficult crossing of Bush Street" in line and "Crossing of" not in line
    other = c._place(facts, {**place, "where": "Main St / Oak Ave"})
    assert "a difficult crossing at Main St / Oak Ave" in other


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
    assert "trips in all" not in "".join(c._routes(c.Facts(held), entry))
    held["numbers"]["corner.1.trips"] = n(F.SHOWN_TRIPS)
    assert "trips in all" in "".join(c._routes(c.Facts(held), entry))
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
        # For the whole list, as the facts make this step (``facts.steps``).
        {
            "id": "step.plan_check",
            "step": "plan_check",
            "text": F.STEPS["plan_check"],
            "for": ["city"],
        }
    ]
    said = c._steps(c.Facts(held), {})
    assert "<strong>All places:</strong> compare the list with the city&#x27;s adopted" in said
    assert "adopted active transportation plan" in said
    held["plan_name"] = "Town Bicycle Master Plan (2020)"
    said = c._steps(c.Facts(held), {})
    # The plan's name in a sentence of its own, so a name's own commas do not run into
    # the step's.
    assert "compare the list with the city&#x27;s plan and with its capital" in said
    assert "covered. The plan is the Town Bicycle Master Plan (2020).</li>" in said
    held["plan_draft"] = True
    said = c._steps(c.Facts(held), {})
    assert "city&#x27;s plan, a draft, and with its capital" in said and "been adopted" in said
    held["plan_name"] = "Town Plan (draft, 2026)"
    said = c._steps(c.Facts(held), {})
    assert (
        "city&#x27;s plan and with its" in said
        and "The plan is the Town Plan (draft, 2026)." in said
    )
    # A plan's own title ahead of what it is takes no "the".
    held["plan_name"] = "Ride Town, Town Bike Plan (2019)"
    held["plan_draft"] = False
    assert "The plan is Ride Town, Town Bike Plan (2019).</li>" in c._steps(c.Facts(held), {})
    # A step with nothing it is for keeps the facts' own words, which read on their own.
    held["next_steps"][0]["for"] = []
    assert "<li>Compare the list with the city&#x27;s adopted" in c._steps(c.Facts(held), {})


def test_a_walking_finding_on_a_cycling_projects_street_says_so() -> None:
    """A plan item for the other mode only is the plan's project on the street, not a
    match for the finding (Geoff, 2026-12-14)."""
    held = made_up(corners=1, kids=0)
    held["plan_lines"] = {
        "plan": {"plan": "Town Plan", "url": "https://example.org/p.pdf", "page_links": True},
        "entries": {"r1": [{"street": "Elm St", "type": "bike", "page": 3, "id": "B1"}]},
    }
    facts = c.Facts(held)
    assert ">Near a cycling project in the city's plan:" in c._plan_note(facts, ["r1"], "walk")
    assert "on this street" not in c._plan_note(facts, ["r1"], "walk")
    assert ">In the city's plan" in c._plan_note(facts, ["r1"], "bike")
    held["plan_lines"]["entries"]["r1"].append(
        {"street": "Elm St", "type": "walk", "page": 4, "id": "W1"}
    )
    assert ">In the city's plan" in c._plan_note(c.Facts(held), ["r1"], "walk")


def test_a_conflict_reads_as_a_clause_of_a_sentence() -> None:
    """A report says a kind of crash as a clause ("In 5 of them, a car or truck was turning
    right."), from the conflict's own words, which stay the key everywhere else."""
    from bike_safety_ca.report.movement import ALONE_SHARED, conflict_clause

    assert conflict_clause("car or truck right turn") == "a car or truck was turning right"
    assert conflict_clause("cyclist left turn; car or truck going straight") == (
        "the cyclist was turning left and a car or truck was going straight"
    )
    # Going straight, the way the other party came is said against the cyclist's.
    assert conflict_clause("car or truck going straight, same direction") == (
        "a car or truck was going straight in the same direction as the cyclist"
    )
    assert conflict_clause("pedestrian going straight, crossing") == (
        "a pedestrian was going straight across the cyclist's path"
    )
    assert conflict_clause("bus or other passing") == "a bus or other vehicle was passing"
    assert conflict_clause(ALONE_SHARED).startswith("no other person or vehicle was involved")
    # Words that are not a conflict's are given as they are, never guessed at.
    assert conflict_clause("something else") == "the crash was of this kind: something else"


def test_estimates_and_distances_as_a_reader_expects_them() -> None:
    """An estimate of 10 or more is a whole number, one below 1 says "fewer than 1" before
    its figure, and distances are in feet and miles."""
    from bike_safety_ca.actions import facts as f

    assert [f.about(v) for v in (0.04, 3.21, 9.94, 9.96, 52.6)] == [
        "under 0.1",
        "about 3.2",
        "about 9.9",
        "about 10",
        "about 53",
    ]
    figures = {"a": (0.44, "about 0.4"), "b": (0.96, "about 1.0"), "c": (52.6, "about 53")}
    figures["d"] = (0.04, "under 0.1")
    facts = c.Facts({"numbers": {k: {"value": v, "text": t} for k, (v, t) in figures.items()}})
    assert c._estimate(facts, "a") == "fewer than 1 (about 0.4)"
    # 0.96 is printed "about 1.0", so it is not called fewer than 1.
    assert c._estimate(facts, "b") == "about 1.0" and c._estimate(facts, "c") == "about 53"
    # The smallest is already a bound.
    assert c._estimate(facts, "d") == "fewer than 0.1"
    # To the nearest 10 feet, then 100, and miles from half a mile (805 m).
    assert [c._feet(m) for m in (1, 30, 113, 400, 805)] == [
        "10 feet",
        "100 feet",
        "370 feet",
        "1,300 feet",
        "0.5 miles",
    ]
    assert f.miles(11.1) == "6.9 miles"


def test_a_plan_is_named_with_the_before_it() -> None:
    assert c._the_name("Berkeley Bicycle Plan (2017)") == "the Berkeley Bicycle Plan (2017)"
    assert c._the_name("The City Plan") == "The City Plan"
    assert c._the_name("city plan", first=True) == "The city plan"


def test_an_estimate_is_rounded_once_for_its_place_its_total_and_its_qualifier() -> None:
    """RPW-04: the words for an estimate are made once, from the estimate as computed,
    and the stored value is that estimate, so a place's line, the total over the places
    and "fewer than 1" cannot disagree. Made-up figures."""
    from bike_safety_ca.actions import facts as f
    from bike_safety_ca.actions import narrative as nv

    # The qualifier reads the words: "about 1.0" is never "fewer than 1 (about 1.0)".
    assert c._small(f.about(0.951)) == "about 1.0"
    assert c._small(f.about(0.949)) == "fewer than 1 (about 0.9)"
    assert c._small("about 11") == "about 11" and c._small("under 0.1") == "fewer than 0.1"
    for typical, words in ((10.54, "about 11"), (11.4999, "about 11"), (0.951, "about 1.0")):
        facts = made_up(corners=1, kids=0)
        # As the facts store it (``facts._corner_figures``): the estimate, unrounded.
        facts["numbers"]["corner.1.typical_crashes"] = {"value": typical, "text": f.about(typical)}
        assert f.about(typical) == words
        total = nv.writer_input(facts, {})["numbers"]["city.listed_typical_crashes"]
        assert total == {"value": typical, "text": words}
        assert f"a similar intersection would usually have {words} over" in summary(facts)
        assert c._estimate(c.Facts(facts), "corner.1.typical_crashes") == words
    # Several places: the sum of the estimates, worded by the same rule.
    facts = made_up(corners=2, kids=0)
    for i, typical in enumerate((10.54, 0.3), 1):
        facts["numbers"][f"corner.{i}.typical_crashes"] = {"value": typical, "text": "x"}
    assert "would usually have about 11 bike crashes in total" in summary(facts)
    # A total below 1 says so, by the number its words show.
    facts["numbers"]["corner.1.typical_crashes"]["value"] = 0.651
    assert "would usually have about 1.0 bike crashes in total" in summary(facts)
    facts["numbers"]["corner.1.typical_crashes"]["value"] = 0.64
    assert "would usually have fewer than 1 (about 0.9) bike crashes in total" in summary(facts)


def test_the_model_s_list_names_the_places_on_both_lists() -> None:
    """Geoff (2026-12-20): no "met that test" jargon. The risky list does not leave out
    the main list's places, so it names those on both by place number, and says when
    none is."""
    names = {"corner.3": "3", "corner.5": "5"}

    def risky(*entries: str | None) -> list[dict[str, object]]:
        return [{"listed": x is not None, "entry": x} for x in entries]

    assert c._also(risky(None, None), names) == "None of the intersections below is on that list."
    assert c._also(risky("corner.3", None), names) == "Place 3 is on both lists."
    both = c._also(risky("corner.3", "corner.5", "corner.3"), names)
    assert both == "Places 3 and 5 are on both lists."
    assert c._also(risky("corner.9"), names) == "1 intersection below is also on that list."
    assert "test" not in c._also(risky("corner.3", "corner.9"), names)


def test_a_long_list_of_school_route_places_is_counted_with_the_first_few() -> None:
    # Report follow-up (2026-12-19): 17 names in one sentence did not read. Up to four are
    # named; more are counted, with the first three named.
    four = summary(made_up(corners=5, kids=4))
    # Report-wording pass (2026-12-20): not led by a bare count.
    assert "Of the 5 intersections, 4 are on estimated busy school routes: Elm Road" in four
    assert "Oak Street 4." in four
    many = summary(made_up(corners=6, kids=5))
    assert (
        "Of the 6 intersections, 5 are on estimated busy school routes, among them Elm Road / Oak"
        " Street 1, Elm Road / Oak Street 2 and Elm Road / Oak Street 3. The walking" in many
    )
    assert "Oak Street 4" not in many


def test_the_full_reports_pages_are_footed_as_a_report() -> None:
    # Report follow-up (2026-12-19): the full and residents' reports' page foot said
    # "bike safety briefing".
    css = Path(str(resources.files("bike_safety_ca.site").joinpath("style.css"))).read_text()
    report = css[css.index("@page report") :]
    report = report[: report.index("}\n")]
    assert "bike safety report" in report and "briefing" not in report


def test_templated_joins_read_for_none_one_and_many() -> None:
    """Report-wording pass (2026-12-20): place numbers in a row as a run, "all 4" and
    "none of the 5" for a plan's count, "the other one" for a group's chance line. Made-up
    figures."""
    assert c._places(["3"]) == "place 3"
    assert c._places(["2", "3"]) == "places 2 and 3"
    assert c._places(["2", "3", "4", "5"]) == "places 2 to 5"
    assert c._places(["1", "3", "4", "5", "8", "10", "11"]) == "places 1, 3 to 5, 8, 10 and 11"
    assert c._places(["5", "3", "4"]) == "places 5, 3 and 4"  # not in order: as given
    what = ("places listed here", "place listed here")
    assert c._of(7, 10, *what) == "7 of the 10 places listed here"
    assert c._of(4, 4, *what) == "all 4 places listed here"
    assert c._of(0, 5, *what) == "none of the 5 places listed here"
    assert c._of(1, 1, *what) == "the one place listed here"
    assert c._of(0, 1, *what) == "no place listed here"

    def group(*very: bool) -> dict[str, Any]:
        corners = [
            {"name": f"Main Street / {i} Street", "very_likely": v} for i, v in enumerate(very)
        ]
        return {"kind": "corridor", "name": "Main Street", "corners": corners}

    assert c._chance(group(True, True, False)) == (
        "At 2 of these intersections, hard to explain by chance."
    )
    assert c._chance(group(True, False, False)) == (
        "At one of these intersections, hard to explain by chance."
    )
    assert c._chance(group(True, True)) == (
        "At each of these intersections, hard to explain by chance."
    )
    # Nothing is claimed about chance where none is sure enough.
    assert c._chance(group(False, False)) == ""


def test_slides_school_note_reads_for_one_some_and_all() -> None:
    """Review RW-03 (report-wording pass, 2026-12-20): the slides' note on busy school
    routes never says "1 of the 1 places", and several places each have the routes pass
    through them. Made-up figures."""
    import re

    from bike_safety_ca.site import findings_deck

    def note(corners: int, kids: int) -> str:
        held = made_up(corners=corners, kids=kids)
        for i, x in enumerate(held["entries"], 1):
            x.setdefault("place", str(i))
        found = re.search(
            r'<p class="note">(.*?)</p>', "".join(findings_deck._places(c.Facts(held), {}))
        )
        assert found
        return re.sub(r"</?b>", "", found.group(1))

    assert note(1, 1).startswith("The one listed place is on an estimated busy school route:")
    assert note(1, 1).endswith("pass through it every school day (modeled, not counted).")
    assert note(2, 2).startswith("Both places are on estimated busy school routes:")
    assert note(3, 3).startswith("All 3 places are on estimated busy school routes:")
    assert note(3, 1).startswith("One of the 3 places is on an estimated busy school route:")
    assert note(3, 2).startswith("2 of the 3 places are on estimated busy school routes:")
    assert "pass through each of them every school day" in note(3, 2)
