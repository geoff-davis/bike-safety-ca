"""The further parts of a corner's page (``site.corner_parts``), on made-up data."""

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pandas as pd
import pytest

from bike_safety_ca import plan_items
from bike_safety_ca.report.corner_clues import Shared
from bike_safety_ca.site import build, corner_pages
from bike_safety_ca.site import corner_parts as parts

PLAN = {"plan": "Exampleton Bike Plan (2019)", "url": "https://example.org/p.pdf"}


def _item(**given: object) -> dict[str, object]:
    base = {
        "id": "1", "type": "bike", "kind": "segment", "street": "Elm St", "cross_a": "1st St",
        "cross_b": "9th St", "priority": "Yes", "page": 12, "row": "", "status": "",
        "project": "", "table": "Table 3: Prioritized Project List", "quote": "Elm",
    }  # fmt: skip
    return {**base, **given}


def _lines(at: list | None = None, street: list | None = None) -> dict[str, object]:
    return {"plan": PLAN, "entries": {"c": at or []}, "street": {"c": street or []}}


@pytest.mark.parametrize(
    ("table", "asks"),
    [
        ("Table 3: Prioritized Project List", True),
        ("ALL TIER 2 PROJECTS", True),
        ("OUTREACH-COMPLEX TIER 1", True),
        ("Appendix A: Bikeway Recommendations", True),
        ("Table 10: Near-Term Bicycle Projects", True),
        ("Table 15: Complete Street Corridor Studies", True),
        ("Elm Street Bicycle Boulevard", True),
        ("2.6 Notable Projects Built Since 2017 - Elm Street Bicycle Boulevard", False),
        ("Top 10 Challenging Routes as Indicated by Community Input", False),
        ("Areas that are barriers or gaps (red dots)", False),
        ("Sample of What We Heard (District 1 Open House)", False),
        ("Table 5. Network – Completed Projects", False),
        ("2.6 Notable Projects Built Since 2017 - Elm Street", False),
        ("Webmap Summaries: Bicycle Recommendations", False),
        ("", False),
    ],
)
def test_only_a_plan_s_own_lists_are_what_it_asks_for(table: str, asks: bool) -> None:
    assert plan_items.proposed(_item(table=table)) is asks
    assert bool(parts.planned(_lines([_item(table=table)]), "c")) is asks


def test_a_plan_item_is_said_to_be_built_only_where_a_listed_change_is_it() -> None:
    item = _item(project="Class II Bicycle Lane", row="projects, ID 7")
    event: dict[str, Any] = {"start": 2020 * 12 + 3, "label": "Elm St (1st St to 5th St): bike lanes (Class II)",
             "source": "https://example.org/built"}  # fmt: skip
    built = parts.planned(_lines([item]), "c", [event])
    assert "Done here, Apr 2020:" in built and "https://example.org/built" in built
    assert "haven’t checked" not in built
    for other in (
        {**event, "label": event["label"].replace("Class II", "Class IV")},
        {**event, "label": event["label"].replace("Elm", "Oak")},
        {**event, "start": 2017 * 12},  # before the plan
        {**event, "source": ""},
    ):
        said = parts.planned(_lines([item]), "c", [other])
        assert "Done here" not in said
        assert "We haven’t checked whether this has been built." in said
    both = parts.planned(_lines([_item(street="Oak St"), item]), "c", [event])
    assert both.index("Done here") < both.index("Oak St")
    assert "whether the rest has been built" in both


def test_a_plan_that_only_names_the_street_is_left_out() -> None:
    assert parts.planned(_lines(street=[_item(cross_a="", cross_b="")]), "c") == ""
    assert parts.planned(None, "c") == "" == parts.planned(_lines(), "c")


def test_a_share_is_well_above_the_city_s_only_past_luck() -> None:
    above = parts.well_above(
        {"a": (9, 10, 200, 1000), "b": (4, 10, 350, 1000), "c": (3, 7, 400, 1000)}
    )
    assert above == {"a"}
    assert parts.well_above({}) == set()
    # One other crash without it says little about the city: no certainty from a share of 0.
    assert parts.well_above({"a": (3, 3, 0, 1)}) == set()
    # A pattern looked at and not shown still counts toward how many were looked at.
    alone = {"a": (3, 3, 400, 1000)}
    assert parts.well_above(alone) == {"a"}
    assert parts.well_above({**alone, "b": (1, 3, 400, 1000)}) == set()
    said = parts.common(
        [Shared("dark", 9, 10, 10), Shared("signal", 4, 9, 10)],
        "bike", "Exampleton", {"dark": 0.2, "signal": 0.35}, {"dark"},
    )  # fmt: skip
    assert (
        "After dark: 9 of 10. <strong>Well above Exampleton’s other intersections (20%).</strong>"
        in said
    )
    assert "4 of 9 where that is on record. At Exampleton’s other intersections it is 35%." in said


def test_the_city_s_share_leaves_the_corner_out() -> None:
    assert parts.elsewhere({"dark": (30, 110)}, {"dark": (10, 10)}, "dark") == (20, 100)
    assert parts.elsewhere({"dark": (10, 10)}, {"dark": (10, 10)}, "dark") == (0, 0)


def _row(**given: object) -> pd.Series:
    base = {
        "observed_bike_crashes": 9, "background_bike_crashes": 2.04, "expected_bike_crashes": 5.51,
        "car_crashes": 40, "major": "primary", "minor": "residential",
    }  # fmt: skip
    return pd.Series({**base, **given})


def test_the_estimate_stands_beside_the_count_and_the_average() -> None:
    said = parts.compared(_row(), "walk", (2015, 2026), "HOW")
    assert "Pedestrian crashes, 2015–2026" in said and "<td>9</td>" in said
    assert "<td>about 2.0</td>" in said and "<td>about 5.5</td>" in said
    assert "shops and bus stops" in said and "<p>HOW</p>" in said
    assert "shops" not in parts.compared(_row(), "bike", (2015, 2026))
    few = parts.compared(_row(observed_bike_crashes=1), "bike", (2015, 2026))
    assert "It is not below the count" in few and "bad luck" not in few
    assert parts.compared(_row(expected_bike_crashes=float("nan")), "bike", (2015, 2026)) == ""
    assert parts.compared(None, "bike", (2015, 2026)) == ""


def test_routes_link_to_each_study_that_reaches_the_corner() -> None:
    use = SimpleNamespace(
        destinations={("/s", "school"): {"walk": 197.0, "bike": 145.0}},
        people=lambda mode, schools_only: {"walk": 197.0, "bike": 145.0}[mode],
        priority=[{"study": "Schools", "mode": "bike", "why": "x"}],
    )
    studies = [{"export": "/s", "folder": "routes-schools", "label": "Schools"},
               {"export": "/t", "folder": "routes-rail", "label": "Rail"}]  # fmt: skip
    said = parts.routes(use, studies, {"lat": 37.5, "lon": -122.25})
    assert "up to about 200 if they walk, or 140 if they bike" in said
    assert "../../routes-schools/map.html#walking,37.50000,-122.25000,17" in said
    assert "routes-rail" not in said and "to look at first for biking" in said
    assert parts.routes(SimpleNamespace(destinations={}), studies, {}) == ""


def test_nearby_corners_share_a_street_and_are_within_a_mile() -> None:
    here = {"name": "Elm Street / 1st Street", "slug": "a", "lat": 37.5, "lon": -122.0}
    others = [
        {"name": "Elm Street / 2nd Street", "slug": "b", "lat": 37.505, "lon": -122.0},
        {"name": "Oak Street / 2nd Street", "slug": "c", "lat": 37.501, "lon": -122.0},
        {"name": "Elm Street / 99th Street", "slug": "d", "lat": 37.6, "lon": -122.0},
    ]
    said = parts.along(here, [here, *others])
    assert '<a href="../b/index.html">' in said and said.count("<li>") == 1


def test_the_small_map_marks_the_corner_and_its_neighbours() -> None:
    corner = {"name": "Elm <St", "lat": 37.5, "lon": -122.0}
    streets = {"M": [[3750000, -12200000, 10, 10], [1000000, 0, 5, 5]]}
    near = {"lat": 37.501, "lon": -122.0}
    labels = [["Elm St", 37.5012, -122.002, 0, "M"], ["Far St", 38.5, -122.0, 0, "M"]]
    said = parts.around(streets, labels, corner, [near, {"lat": 38, "lon": -122}], "x?a=1&b")
    assert said.count('class="other"') == 1 and 'class="here"' in said
    assert "Elm &lt;St" in said and "Far St" not in said and 'href="x?a=1&amp;b"' in said


def test_only_crashes_whose_paths_meet_are_drawn() -> None:
    svg = '<svg width="9"><circle class="hit" r="15" fill="none"/><path d="M0,0"/></svg>'
    drawn = {
        "k": 8.0,
        "w": [[0, 5], [90, 5]],
        "g": [[5, 5, True, False, svg], [9, 9, False, True, svg]],
    }
    said = parts.diagrams(drawn, (2015, 2024))
    assert "Crashes of 2015–2024." in said
    assert said.count("<svg") == 1 and 'class="hit"' not in said
    assert "1 more is not drawn" in said
    assert parts.diagrams({**drawn, "g": [[9, 9, False, True, svg]]}, (2015, 2024)) == ""


def test_grouped_drawings_say_what_a_number_is_and_what_is_left_out() -> None:
    svg = '<svg width="9"><circle class="hit" r="15" fill="none"/><path d="M0,0"/></svg>'
    drawn = {
        "k": 8.0,
        "w": [[0, 5], [90, 5]],
        "drawn": 23,
        "once": 16,
        "aside": 4,
        "many": True,
        "marks": [[0, 0, svg], [5, 5, svg], [-40, 300, svg]],
    }
    said = parts.diagrams(drawn, (2015, 2024))
    assert said.count('<path d="M0,0"/>') == 3 and 'class="hit"' not in said
    assert 'aria-label="23 bike crashes drawn where the reported paths met"' in said
    assert 'transform="translate(-40,300)"' in said and 'viewBox="-230 -230 460 640"' in said
    assert (
        "A number on a dot is that many crashes with the same reported movements, drawn once"
        " with heavier arrows. Crashes of 2015–2024." in said
    )
    assert (
        "16 more are left out to keep the drawing readable, as a busy intersection shows only the"
        " drawings that repeat most: the crash map lists them. 4 more are not drawn, because"
        in said
    )
    # Every crash drawn singly, and none left out: no more is said than before.
    plain = parts.diagrams(
        {**drawn, "drawn": 2, "once": 0, "aside": 0, "many": False}, (2015, 2024)
    )
    assert "A number on a dot" not in plain and "left out" not in plain
    assert "not drawn" not in plain
    one = parts.diagrams({**drawn, "once": 1, "aside": 1}, (2015, 2024))
    assert "1 more is left out to keep the drawing readable, as a busy" in one
    assert "1 more is not drawn" in one
    # Nothing drawn (the map has the intersection as a circle, or no crash can be drawn).
    assert parts.diagrams({**drawn, "marks": [], "drawn": 0}, (2015, 2024)) == ""


@pytest.mark.parametrize("first", ["plan_items", "actions.facts", "site.corner_parts"])
def test_the_page_parts_load_whichever_module_is_first(first: str) -> None:
    subprocess.run([sys.executable, "-c", f"import bike_safety_ca.{first}"], check=True)


def _crash(site: int | None, year: int, light: str, coll: str = "") -> dict[str, Any]:
    return {"si": site, "y": year, "lt": light, "la": 1, "lat": 0.0, "lon": 0.0, "coll": coll}


def _map(rows: list[dict[str, Any]]) -> dict[str, Any]:
    sites = [{"i": 0, "lat": 37.1, "lon": -122.1}, {"i": 1, "lat": 37.2, "lon": -122.2}]
    return {"DATA": rows, "SITES": sites, "TIMELINE": {"a": "2010-01"}}


def test_a_corner_is_compared_with_other_corners_in_its_list_s_own_years(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = [_crash(0, 2020, "C") for _ in range(3)] + [_crash(1, 2020, "C") for _ in range(3)]
    away = [_crash(None, 2020, "A") for _ in range(27)]  # not at an intersection
    early = [_crash(1, 2011, "A") for _ in range(9)]  # before the list's years
    late = [_crash(0, 2025, "A", "driver going straight") for _ in range(5)]
    foot = SimpleNamespace(years=(2015, 2024))
    data = _map([*rows, *away, *early, *late])
    about = corner_pages.Known(data, data, foot)  # type: ignore[arg-type]
    monkeypatch.setattr(build, "ranked_years", lambda city: (2015, 2024))
    monkeypatch.setattr(build, "plan_lines", lambda *_: None)
    monkeypatch.setattr(build, "found", lambda *_: None)
    city: Any = SimpleNamespace(id="made-up", name="Made-up", folder=tmp_path, routes=())
    corner = {"name": "A / B", "slug": "a-b", "lat": 37.1, "lon": -122.1}
    held = corner_pages.more(cast(Any, None), city, about, [corner])
    for mode in ("bike", "walk"):
        spot = (mode, (37.1, -122.1))
        assert held.usual[spot]["dark"] == 1.0  # all 3 at the only other intersection
        assert "dark" not in held.above.get(spot, set())
        assert len(corner_pages._counted(about, corner, mode, city)) == 3
