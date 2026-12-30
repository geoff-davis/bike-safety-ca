"""The reports' crash counts on one scale, and the table of places they open with
(Geoff, 2026-12-22). Every record here is made up."""

import re
import shutil
import subprocess
import tempfile
from importlib import resources
from pathlib import Path
from typing import Any

import pytest

from bike_safety_ca.hospital import pdf
from bike_safety_ca.site import build, crash_scale
from bike_safety_ca.site import city_report as cr


def _corner(n: int, crashes: int, severe: int = 0, **more: Any) -> dict[str, Any]:
    figures = {
        "bike_crashes": f"n.{crashes}",
        "injury_crashes": f"n.{crashes}",
        "severe_crashes": f"n.{severe}",
        "child_crashes": "n.0",
        "typical_crashes": "n.2",
    }
    spot = {"name": f"Elm Street / {n}th Street", "lat": 37.0, "lon": -122.0, "figures": figures}
    return {
        "id": f"corner.{n}",
        "place": n,
        "kind": "corner",
        "name": spot["name"],
        "corners": [spot],
        "figures": figures,
        "next_steps": [],
    } | more


def _facts(entries: list[dict[str, Any]], **more: Any) -> cr.Facts:
    numbers = {f"n.{n}": {"value": n, "text": str(n)} for n in range(100)}
    city = {"name": "Town", "slug": "town", "id": "town"}
    return cr.Facts({"city": city, "entries": entries, "numbers": numbers} | more)


def test_a_report_has_dots_to_20_crashes_and_bars_past_it() -> None:
    assert crash_scale.scale([3, 20]).dots
    assert not crash_scale.scale([3, 21]).dots
    dots = crash_scale.picture(5, 2, 1.0, crash_scale.scale([5]))
    # A dot a crash, the serious ones first; the similar figure is in words only.
    assert dots.count("<i") == 5 and dots.index('<i class="s">') < dots.index("<i>")
    assert dots.count('class="s"') == 2 and "cbars" not in dots
    # Bars share the scale of the report's largest intersection.
    bars = crash_scale.picture(10, 5, 4.0, crash_scale.scale([40, 10]))
    assert [float(x) for x in re.findall(r"width:([\d.]+)%", bars)] == [12.5, 12.5, 10.0]
    # Hidden from a screen reader: the words beside it give the counts.
    assert 'aria-hidden="true"' in dots and 'aria-hidden="true"' in bars


def test_a_report_never_mixes_dots_and_bars_and_a_group_does_not_set_the_scale() -> None:
    parts = [_corner(7, 15), _corner(8, 14, 1)]
    group = _corner(2, 29, 1) | {
        "kind": "corridor",
        "name": "Elm Street",
        "corners": [x["corners"][0] for x in parts],
    }
    small = _facts([_corner(1, 3), group])
    page = cr.places_table(small, small.held["entries"])
    # 29 crashes at two intersections, neither past 20: dots, a row for each.
    assert page.count("cdots") == 3 and "cbars" not in page
    assert "<b>29</b> bike crashes, " in page and "at 2 intersections" in page
    assert '<b class="sev">1 serious or fatal</b>' in page
    big = _facts([_corner(1, 43, 2), _corner(3, 2)])
    page = cr.places_table(big, big.held["entries"])
    assert page.count("cbars") == 2 and "cdots" not in page


STEPS = [
    # Each place's steps, and the one the table gives first.
    (["plan_check", "walk_audit", "severe_crash_review"], "severe_crash_review"),
    (["safety_study", "pattern_review"], "pattern_review"),
    (["srts_funding", "safety_study"], "safety_study"),
    (["few_recheck", "srts_funding"], "srts_funding"),
    (["risk_review", "city_line", "few_recheck"], "few_recheck"),
    (["city_line", "plan_check"], "plan_check"),
]


@pytest.mark.parametrize(("given", "first"), STEPS)
def test_the_first_step_follows_a_fixed_order(given: list[str], first: str) -> None:
    held = [{"step": s, "for": ["corner.1"]} for s in given]
    facts = _facts([_corner(1, 3)], next_steps=held)
    assert cr.first_step(facts, facts.held["entries"][0]) == (first, cr.FIRST_STEPS[first])


def test_the_table_holds_25_places_and_the_map_numbers_ten() -> None:
    entries = [_corner(n, 4) for n in range(1, 26)]
    steps = [{"step": "safety_study", "for": [x["id"] for x in entries]}]
    facts = _facts(entries, next_steps=steps)
    page = cr.places_table(facts, entries)
    assert page.count("<tr>") == 26 and 'href="#corner.25"' in page
    # The report's cards say the rest (students, plan, next step), so its table does not.
    assert page.count("data-label=") == 25
    # Every figure names itself on a phone, where the headings are hidden.
    page = cr.places_table(facts, entries, detail=False)
    assert page.count('data-label="Crashes"') == 25 and page.count('data-label="First step"') == 25
    # A column with nothing in it is left out.
    assert "City plan" not in page and "Students" not in page
    marks = re.findall(r'"(\d+)"\]', build.report_marks(facts.held))
    assert marks == [str(n) for n in range(1, 11)]


def test_the_plan_column_says_each_project_table_once() -> None:
    plan = {"plan": "Made-up Plan", "url": "https://example.org/p"}
    spot = {"type": "bike", "street": "Elm Street", "cross_a": "", "cross_b": "", "page": None}
    rows = [spot | {"id": str(n), "row": f"proposed projects, ID {n}"} for n in range(4)]
    lines = {"plan": plan, "entries": {"corner.1": rows, "corner.2": []}, "street": {}}
    entries = [_corner(1, 4), _corner(2, 4)]
    facts = _facts(entries, plan_lines=lines)
    page = cr.places_table(facts, entries, detail=False)
    assert "proposed projects, ID 0</a> and 3 more" in page  # the briefing has room for one
    assert "Not named" in page
    # Held back while a city's plan pages are checked.
    assert "City plan" not in cr.places_table(facts, entries, detail=False, plans=False)


# Each layout's bars in CSS pixels per crash, at the page's own width.
MEASURE = """<script>addEventListener("load", () => {
  const of = (at) => [...document.querySelectorAll(at + " .cbars > span:first-child")].map((row) =>
    [...row.children].reduce((sum, bar) => sum + bar.getBoundingClientRect().width, 0).toFixed(1));
  const wide = document.documentElement.scrollWidth > innerWidth;
  document.title = "bars " + [of("table.places"), of("div.crashes")].join(" / ") + " wide " + wide;
})</script>"""


@pytest.mark.skipif(not build.can_print(), reason="needs Chrome")
@pytest.mark.parametrize("look", ["desktop", "phone", "print"])
def test_a_crash_is_as_long_in_every_layout(tmp_path: Path, look: str) -> None:
    # RSS-01: the opening table, a single place and a group's rows, with the same records.
    parts = [_corner(7, 10), _corner(8, 21, 1)]
    group = _corner(2, 31, 1) | {
        "kind": "corridor",
        "name": "Elm Street",
        "corners": [x["corners"][0] for x in parts],
    }
    entries = [_corner(1, 21, 2), group]
    facts = _facts(entries)
    css = (resources.files("bike_safety_ca.site") / "style.css").read_text()
    if look == "print":  # the print rules, which a page's own script can only see on screen
        css = css.replace("@media print", "@media screen")
    shown = cr.places_table(facts, entries) + "".join(cr._bars(facts, x) for x in entries)
    page = tmp_path / "page.html"
    page.write_text(
        '<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        f'<title></title><style>{css}</style><main class="report">{shown}</main>{MEASURE}'
    )
    # Chrome's window is never narrower than 500 px, which has the phone's rules.
    size = {"desktop": "1100,900", "phone": "500,900", "print": "720,900"}[look]
    browser = next(path for b in pdf.BROWSERS if (path := shutil.which(b)))
    with tempfile.TemporaryDirectory(prefix="chrome-", ignore_cleanup_errors=True) as home:
        dom = subprocess.run(
            [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                f"--user-data-dir={home}/profile",
                f"--window-size={size}",
                "--dump-dom",
                page.as_uri(),
            ],
            check=True,
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,
            timeout=120,
            env=pdf.chrome_env(home),
        ).stdout
    found = re.search(r"<title>bars (.*?) / (.*?) wide (\w+)</title>", dom)
    assert found, dom[:300]
    table, listed = ([float(x) for x in part.split(",")] for part in found.groups()[:2])
    assert sorted(table) == pytest.approx(sorted(listed), abs=0.3)
    longest = max(table)
    assert longest > 100 and sorted(table) == pytest.approx(
        [longest * 10 / 21, longest, longest], abs=0.3
    )
    assert found[3] == "false"  # nothing past the page's edge


def test_a_place_keeps_its_caution_in_view_and_folds_the_rest() -> None:
    # The phone page was 22,000 px long: what is not needed to weigh a place is a fold,
    # which paper prints open (``details.how``), and nothing is dropped.
    plan = {"plan": "Made-up Plan", "url": "https://example.org/p"}
    item = {"type": "bike", "street": "Elm Street", "cross_a": "", "cross_b": "", "page": 7}
    lines = {"plan": plan, "entries": {"corner.1": [item | {"id": "a"}]}, "street": {}}
    few = {"few": "Only 2 crashes: too few to be sure.", "severe_said": "One was serious."}
    entry = _corner(1, 2, 1, street_notes=[{"text": "A made-up note.", "source": "https://n.org"}])
    entry["corners"] = [entry["corners"][0] | few]
    routes = {
        "heavy_children": True,
        "school_trips": "n.90",
        "school_walk_trips": "n.90",
        "schools": ["Fir School"],
    }
    held = [{"step": "severe_crash_review", "for": ["corner.1"]}]
    facts = _facts([entry | {"routes": routes}], plan_lines=lines, next_steps=held)
    shown = cr._entry(facts, facts.held["entries"][0], {})
    view, fold = shown.split('<details class="how more">')
    assert "too few to be sure" in view and "One was serious" in view
    assert "busy school route" in view and "page 7" in view and "Review the police" in view
    assert (
        "A made-up note." in fold
        and "estimated routes to Fir" in fold
        and "In the city's plan" in fold
    )
    assert "too few" not in fold
    css = (resources.files("bike_safety_ca.site") / "style.css").read_text()
    assert ".report details.how::details-content { content-visibility: visible; }" in css


def test_the_briefings_table_is_short_with_a_key() -> None:
    entries = [_corner(1, 4, 1), _corner(2, 4)]
    steps = [
        {"step": "severe_crash_review", "for": ["corner.1"]},
        {"step": "safety_study", "for": ["corner.1", "corner.2"]},
    ]
    facts = _facts(entries, next_steps=steps)
    page = cr.places_table(facts, entries, detail=False)
    assert ">Crash reports</td>" in page and ">Safety study</td>" in page
    key = page[page.index("places-key") :]
    assert "<b>Crash reports</b>: review the police reports of its serious or fatal crashes" in key
    assert "<b>Safety study</b>: ask for a traffic safety study" in key
    assert "Walk audit" not in key  # only the steps the table uses
    assert set(cr.SHORT_STEPS) == set(cr.FIRST_STEPS)


def _stepped(starts: int, places: int) -> cr.Facts:
    """``places`` corners, the first ``starts`` of them with a serious crash to review; the
    first also needs a safety study, the last a walk audit."""
    ids = [f"corner.{n}" for n in range(1, places + 1)]
    steps = [
        {"step": "severe_crash_review", "for": ids[:starts]},
        {"step": "safety_study", "for": ids[:1]},
        {"step": "walk_audit", "for": ids[-1:]},
    ]
    return _facts([_corner(n, 4, 1) for n in range(1, places + 1)], next_steps=steps)


def test_a_first_step_most_places_share_is_said_once() -> None:
    facts = _stepped(3, 5)
    entries = facts.held["entries"]
    said = "At 3 of the 5 places below, the first step is to review the police reports"
    for detail in (True, False):
        page = cr.places_table(facts, entries, detail=detail)
        assert page.count(said) == 1 and page.index(said) < page.index("<table")
        assert ('data-label="Next step"' in page) == (not detail) and "First step" not in page
        assert ("each entry shows what to do next" in page) == detail
    page = cr.places_table(facts, entries, detail=False)
    # The two with no other step keep it, the first shows its study.
    assert page.count(">Crash reports</td>") == 2
    assert page.count(">Safety study</td>") == 1
    assert page.count(">Walk audit</td>") == 1
    for x in (*entries[:3], entries[4]):  # the fourth was given no step
        shown = cr._entry(facts, x, {})
        assert "Next step" in shown and "First step" not in shown
        assert cr.shown_step(facts, x)[1] in shown
    # The briefing's shorter list counts its own rows, by the whole report's rule.
    assert "At every place below" in cr.places_table(facts, entries[:2], detail=False)
    assert "shared-step" not in cr.places_table(facts, entries[3:], detail=False)


@pytest.mark.parametrize(("starts", "places"), [(2, 4), (1, 1), (0, 3)])
def test_a_first_step_half_or_fewer_share_stays_in_the_table(starts: int, places: int) -> None:
    facts = _stepped(starts, places)
    page = cr.places_table(facts, facts.held["entries"], detail=False)
    assert "shared-step" not in page and "Next step" not in page
    assert page.count(">Crash reports</td>") == starts


def test_only_the_police_reports_are_said_once() -> None:
    """Most places sharing another step keep it (Los Altos and Safe Routes to School)."""
    entries = [_corner(n, 4) for n in (1, 2, 3)]
    ids = [x["id"] for x in entries]
    steps = [{"step": "srts_funding", "for": ids}, {"step": "few_recheck", "for": ids}]
    page = cr.places_table(_facts(entries, next_steps=steps), entries, detail=False)
    assert "shared-step" not in page
    assert page.count(">Safe Routes</td>") == 3


@pytest.mark.parametrize("kids", [(1, 1, 1), (3, 0, 0), (0, 0, 3)])
def test_a_third_of_the_crashes_with_a_child_is_said_wherever_they_were(
    kids: tuple[int, ...],
) -> None:
    # RO-01: exactly a third counts, spread over the places or all at one of them.
    entries = [_corner(n, 3) for n in (1, 2, 3)]
    for entry, n in zip(entries, kids, strict=True):
        entry["figures"]["child_crashes"] = f"n.{n}"
    said = "<p>A child was cycling in 3 of the 9 bike crashes at these intersections (33%).</p>"
    assert cr.children_said(_facts(entries)) == said
    entries[1]["figures"]["bike_crashes"] = "n.4"
    assert cr.children_said(_facts(entries)) == ""
    assert cr.children_said(_facts([])) == ""


def test_the_line_on_children_names_the_places_for_the_schools_team() -> None:
    # RO-02: the residents' report has no steps, and a long one here is counted.
    entries = [_corner(n, 3) for n in range(1, 6)]
    for entry in entries:
        entry["figures"]["child_crashes"] = "n.2"
    steps = [{"step": "pattern_review", "for": ["corner.1"]}]
    for ids, said in (
        (["corner.2"], "Place 2 is on an estimated busy school route: bring it to"),
        (["corner.1", "corner.3"], "Places 1 and 3 are on estimated busy school routes: bring"),
        ([f"corner.{n}" for n in (1, 3, 4, 5)], "Places 1 and 3 to 5 are on"),
    ):
        held = [*steps, {"step": "srts_funding", "for": ids}]
        assert said in cr.children_said(_facts(entries, next_steps=held))
    assert "School team" not in cr.children_said(_facts(entries, next_steps=steps))
