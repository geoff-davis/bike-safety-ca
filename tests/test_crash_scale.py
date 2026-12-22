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
    # Every figure names itself on a phone, where the headings are hidden.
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
    page = cr.places_table(facts, entries)
    assert "proposed projects, ID 0, 1 and 2</a> and 1 more" in page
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
