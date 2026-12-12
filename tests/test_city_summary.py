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
        " Street 2) have high estimated school travel, each with an estimated 50 or more walking and"
        " cycling trips to school a school day on modelled routes. Eight of the 12 crashes"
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
        " school travel, with an estimated 50 or more walking and cycling trips to school a"
        " school day on modelled routes." in one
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
    busy = F._school_facts(numbers, "watch.1", [use(20, 30)])
    assert busy["heavy_children"] and numbers.held["watch.1.school_trips"]["value"] == 50
    # Trips to other places do not count: 500 to downtown, 49 to school.
    quiet = F._school_facts(numbers, "watch.2", [use(20, 29)])
    assert quiet["kid_route"] and not quiet["heavy_children"] and "school_trips" not in quiet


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
    assert made["srts_funding"] == ["corner.1"]  # still any modelled school route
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
        " It is on about 40 people's modelled walking routes and about 25 people's"
        " modelled cycling routes."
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
